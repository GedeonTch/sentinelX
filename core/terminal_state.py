"""POSIX terminal attribute guard for interactive and external operations.

Some child processes (notably ``sudo`` prompting for a password, or a pager)
change the terminal line discipline while they run. If the child is killed on
timeout, interrupted with Ctrl+C, or exits abnormally, the parent shell can
inherit a terminal with echo or canonical input disabled.

``terminal_state_guard`` saves the exact termios attributes of the active
terminal before an operation and restores that snapshot in ``finally``. It:

- never assumes ECHO=True or any other default value: the saved attributes are
  restored verbatim, including unusual local modes and control characters;
- never calls ``stty sane`` and never flushes pending input (``TCSANOW``);
- validates that the captured fd still designates the same terminal device
  before restoring, so a closed or reused fd cannot affect another terminal;
- is a no-op when no terminal is available or on platforms without termios.
"""
from __future__ import annotations

import contextlib
import os
import sys
from dataclasses import dataclass
from typing import Iterator, Optional, Tuple

try:
    import termios
except ImportError:  # pragma: no cover - non-POSIX platforms
    termios = None  # type: ignore[assignment]


@dataclass(frozen=True)
class _TerminalSnapshot:
    fd: int
    attrs: list
    identity: Tuple[int, int, int]
    owned: bool


def _snapshot_fd(fd: int, *, owned: bool) -> Optional[_TerminalSnapshot]:
    if termios is None:
        return None
    try:
        if not os.isatty(fd):
            return None
        attrs = termios.tcgetattr(fd)
        stat_result = os.fstat(fd)
    except (OSError, ValueError, termios.error):
        return None
    return _TerminalSnapshot(
        fd=fd,
        attrs=attrs,
        identity=(
            stat_result.st_dev,
            stat_result.st_ino,
            stat_result.st_rdev,
        ),
        owned=owned,
    )


def _capture_terminal() -> Optional[_TerminalSnapshot]:
    if termios is None:
        return None

    seen: set[int] = set()
    for stream_name in ("stdin", "stdout", "stderr"):
        stream = getattr(sys, stream_name, None)
        try:
            fd = stream.fileno()
        except (AttributeError, OSError, ValueError):
            continue
        if not isinstance(fd, int) or fd < 0 or fd in seen:
            continue
        seen.add(fd)
        snapshot = _snapshot_fd(fd, owned=False)
        if snapshot is not None:
            return snapshot

    # Direct CLI invocations can redirect stdin/stdout while sudo still asks
    # its question on the controlling terminal.
    flags = os.O_RDWR
    flags |= getattr(os, "O_NOCTTY", 0)
    flags |= getattr(os, "O_CLOEXEC", 0)
    try:
        fd = os.open("/dev/tty", flags)
    except OSError:
        return None
    snapshot = _snapshot_fd(fd, owned=True)
    if snapshot is None:
        try:
            os.close(fd)
        except OSError:
            pass
    return snapshot


def _restore_terminal(snapshot: _TerminalSnapshot) -> None:
    if termios is None:
        return
    fd = snapshot.fd
    try:
        if not os.isatty(fd):
            return
        stat_result = os.fstat(fd)
        current_identity = (
            stat_result.st_dev,
            stat_result.st_ino,
            stat_result.st_rdev,
        )
        if current_identity != snapshot.identity:
            return
        termios.tcsetattr(fd, termios.TCSANOW, snapshot.attrs)
    except (OSError, ValueError, termios.error):
        # Cleanup must never mask the original operation result or exception.
        return


@contextlib.contextmanager
def terminal_state_guard() -> Iterator[None]:
    """Save and restore the active terminal attributes around a block."""
    snapshot = _capture_terminal()
    if snapshot is None:
        yield
        return
    try:
        yield
    finally:
        try:
            _restore_terminal(snapshot)
        finally:
            if snapshot.owned:
                try:
                    os.close(snapshot.fd)
                except OSError:
                    pass
