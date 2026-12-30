"""Run one external scanner process and let the caller interrupt it.

Used by the Sentinel Monitor so that a stop request is honoured while an Nmap
process is running. Without a stop predicate the call is exactly the historic
``subprocess.run`` call, so the pipeline and the baseline keep their behaviour.

Contract of ``run_process`` when a predicate is given:

- the process is polled at most every ``POLL_INTERVAL`` seconds;
- ``should_stop()`` returning True raises ``ScanInterrupted`` after the process
  has been stopped: ``terminate()``, then ``kill()`` after ``STOP_GRACE``
  seconds;
- the process is also stopped on any other exception (including Ctrl+C) and on
  timeout, so no child process outlives the call on a normal exit path;
- output goes to temporary files, never to a pipe, so a large XML document
  cannot block the child while the parent polls.

Not covered: if the parent process is killed with SIGKILL, no ``finally`` runs
and the child is not stopped by this module.
"""
from __future__ import annotations

import locale
import os
import signal
import subprocess
import tempfile
import time
from dataclasses import dataclass
from typing import Callable, List, Mapping, Optional, Tuple

from core.platform_runtime import redact_argv, redact_diagnostic
from core.terminal_state import terminal_state_guard

POLL_INTERVAL = 0.1   # seconds between two checks of the stop predicate
STOP_GRACE = 5.0      # seconds between terminate() and kill()


class ScanInterrupted(BaseException):
    """A stop was requested while an external scan was running.

    Derives from BaseException on purpose: the ``except Exception`` blocks that
    turn scan failures into ``None`` or into a degraded result must not catch
    a deliberate interruption.
    """


@dataclass(frozen=True)
class RawNmapResult:
    """Internal result of one local tool process; no public Finding contract.

    ``argv_redacted`` and ``stderr_redacted`` are safe diagnostic projections;
    raw child output is not copied into error messages by this type.
    """

    argv_redacted: Tuple[str, ...]
    returncode: Optional[int]
    stdout: str
    stderr_redacted: str
    timed_out: bool
    cancelled: bool
    launch_error: Optional[str]
    duration: float


def run_process(
    cmd: List[str],
    timeout: float,
    should_stop: Optional[Callable[[], bool]] = None,
    *,
    env: Optional[Mapping[str, str]] = None,
) -> subprocess.CompletedProcess:
    """Run ``cmd`` and return its text output, as ``subprocess.run`` would.

    Raises ``subprocess.TimeoutExpired`` after ``timeout`` seconds, ``OSError``
    (including ``FileNotFoundError``) when the program cannot run,
    ``UnicodeDecodeError`` when the output is not decodable, and
    ``ScanInterrupted`` when ``should_stop`` reports a stop request.
    """
    with terminal_state_guard():
        if should_stop is None:
            # Preserve the historic call shape exactly when no environment override
            # is requested (existing tests and callers rely on the default inherit).
            if env is None:
                return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
            return subprocess.run(
                cmd, capture_output=True, text=True, timeout=timeout, env=dict(env)
            )
        return _run_interruptible(cmd, timeout, should_stop, env=env)


def _run_interruptible(
    cmd: List[str],
    timeout: float,
    should_stop: Callable[[], bool],
    *,
    env: Optional[Mapping[str, str]] = None,
) -> subprocess.CompletedProcess:
    if should_stop():
        raise ScanInterrupted(f"scan interrupted before start: {cmd[0]}")
    with tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as err:
        if env is None:
            proc = subprocess.Popen(
                cmd, stdout=out, stderr=err, start_new_session=True
            )
        else:
            proc = subprocess.Popen(
                cmd, stdout=out, stderr=err, env=dict(env), start_new_session=True
            )
        try:
            deadline = time.monotonic() + timeout
            while True:
                if should_stop():
                    raise ScanInterrupted(f"scan interrupted: {cmd[0]}")
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise subprocess.TimeoutExpired(cmd, timeout)
                try:
                    returncode = proc.wait(timeout=min(POLL_INTERVAL, remaining))
                    break
                except subprocess.TimeoutExpired:
                    continue
        finally:
            if proc.poll() is None:
                _stop_child(proc)
        out.seek(0)
        err.seek(0)
        encoding = locale.getpreferredencoding(False)
        stdout = out.read().decode(encoding)
        stderr = err.read().decode(encoding)
    return subprocess.CompletedProcess(cmd, returncode, stdout, stderr)


def run_process_raw(
    cmd: List[str],
    timeout: float,
    *,
    should_stop: Optional[Callable[[], bool]] = None,
    env: Optional[Mapping[str, str]] = None,
) -> RawNmapResult:
    """Run through the shared process controller and return structured status.

    This is an adapter over :func:`run_process`: it deliberately does not
    duplicate Popen, polling, timeout or child termination. ``ScanInterrupted``
    remains a BaseException and propagates unchanged to its caller.
    """
    started = time.monotonic()
    safe_argv = redact_argv(cmd)
    try:
        completed = run_process(cmd, timeout, should_stop, env=env)
    except ScanInterrupted:
        # Never turn an intentional stop into a normal result or lose its type.
        raise
    except subprocess.TimeoutExpired as exc:
        stdout = _decode_output(exc.stdout)
        stderr = _decode_output(exc.stderr)
        return RawNmapResult(
            argv_redacted=safe_argv, returncode=None, stdout=stdout,
            stderr_redacted=redact_diagnostic(stderr), timed_out=True,
            cancelled=False, launch_error=None, duration=max(0.0, time.monotonic() - started),
        )
    except OSError as exc:
        return RawNmapResult(
            argv_redacted=safe_argv, returncode=None, stdout="", stderr_redacted="",
            timed_out=False, cancelled=False,
            launch_error=type(exc).__name__, duration=max(0.0, time.monotonic() - started),
        )
    return RawNmapResult(
        argv_redacted=safe_argv,
        returncode=completed.returncode,
        stdout=completed.stdout or "",
        stderr_redacted=redact_diagnostic(completed.stderr or ""),
        timed_out=False,
        cancelled=False,
        launch_error=None,
        duration=max(0.0, time.monotonic() - started),
    )


def _decode_output(value: object) -> str:
    """Normalize subprocess timeout output across text/binary Python modes."""
    if value is None:
        return ""
    if isinstance(value, str):
        return value
    if isinstance(value, bytes):
        encoding = locale.getpreferredencoding(False)
        return value.decode(encoding, errors="replace")
    return str(value)


def _stop_child(proc: subprocess.Popen) -> None:
    """Arrête le processus et l'ensemble de son groupe de processus.

    Lorsque le processus lancé est lui-même un élévateur (ex. ``sudo`` qui
    lance nmap), tuer uniquement le processus direct laisserait ses enfants
    (nmap) orphelins et encore en cours d'exécution. ``start_new_session=True``
    place le processus dans son propre groupe ; on tue donc tout le groupe.
    """
    try:
        pgid = os.getpgid(proc.pid)
    except OSError:
        pgid = None
    if pgid is not None:
        try:
            os.killpg(pgid, signal.SIGTERM)
        except OSError:
            pass
        try:
            proc.wait(timeout=STOP_GRACE)
        except subprocess.TimeoutExpired:
            try:
                os.killpg(pgid, signal.SIGKILL)
            except OSError:
                pass
            proc.wait()
    else:
        proc.terminate()
        try:
            proc.wait(timeout=STOP_GRACE)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()
