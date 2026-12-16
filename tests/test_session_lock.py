"""
tests/test_session_lock.py — SCAN-01 D-13 advisory single-writer lock.

The lock is a non-blocking Linux/POSIX ``fcntl.flock`` on a stable file derived
from the session database path. It protects both the scan pipeline and VERIFY,
is released on normal and exceptional exits, and survives a ``SIGKILL`` because
the kernel owns the lock. The lock file is intentionally never unlinked.
"""

import select
import subprocess
import sys
import time
from pathlib import Path
from unittest.mock import patch

import pytest
from typer.testing import CliRunner

import core.database as db
import core.session_lock as session_lock_module
from cli import PipelineResult, _run_pipeline, _run_verify, app
from core.finding import Category, Confidence, Evidence, Finding, Severity
from core.session_lock import SessionBusyError, acquire_session_lock, session_lock_path

SESSION = "lock-session"
REPO_ROOT = Path(__file__).resolve().parent.parent
runner = CliRunner()


@pytest.fixture(autouse=True)
def isolated_storage(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "get_db_path", lambda sid: tmp_path / f"{sid}.db")
    db.init_db(SESSION)
    db.save_session(SESSION, target="192.0.2.0/24", profile="normal")
    return tmp_path


def _finding(port=23):
    return Finding(
        session_id=SESSION,
        module="tcp_scan",
        target_ip="192.0.2.10",
        target_port=port,
        target_service="telnet",
        category=Category.SERVICE,
        severity=Severity.HIGH,
        confidence=Confidence.CONFIRMED,
        evidence=Evidence(raw="proof", command="nmap -p 23"),
    )


def test_lock_path_is_derived_from_the_session_database(tmp_path):
    assert session_lock_path(SESSION) == tmp_path / f"{SESSION}.lock"


def test_a_second_acquisition_is_explicitly_refused():
    first = acquire_session_lock(SESSION)
    try:
        with pytest.raises(SessionBusyError):
            acquire_session_lock(SESSION)
    finally:
        first.release()


def test_release_allows_a_later_acquisition_and_keeps_the_lock_file(tmp_path):
    lock_path = session_lock_path(SESSION)
    first = acquire_session_lock(SESSION)
    first.release()
    assert lock_path.exists()

    second = acquire_session_lock(SESSION)
    second.release()
    assert lock_path.exists()


def test_release_is_idempotent():
    lock = acquire_session_lock(SESSION)
    lock.release()
    lock.release()  # must not raise


def test_stale_lock_file_does_not_block_acquisition(tmp_path):
    lock_path = session_lock_path(SESSION)
    lock_path.write_text("stale owner content", encoding="ascii")

    lock = acquire_session_lock(SESSION)
    try:
        assert lock_path.exists()
    finally:
        lock.release()
    assert lock_path.read_text(encoding="ascii") == "stale owner content"


def test_release_never_removes_the_lock_file(tmp_path):
    lock_path = session_lock_path(SESSION)
    lock = acquire_session_lock(SESSION)
    lock.release()
    assert lock_path.exists()


def test_exception_path_releases_the_lock():
    with pytest.raises(RuntimeError):
        with acquire_session_lock(SESSION):
            raise RuntimeError("boom")

    lock = acquire_session_lock(SESSION)
    lock.release()


def test_fcntl_unavailable_is_an_explicit_error_not_a_weaker_lock(monkeypatch, tmp_path):
    monkeypatch.setattr(session_lock_module, "fcntl", None)
    with pytest.raises(RuntimeError, match="fcntl"):
        acquire_session_lock(SESSION)
    assert not session_lock_path(SESSION).exists()


def test_distinct_sessions_are_independent():
    first = acquire_session_lock(SESSION)
    second = acquire_session_lock("other-lock-session")
    try:
        assert first.path != second.path
    finally:
        first.release()
        second.release()


def test_pipeline_refuses_a_second_scan_on_a_busy_session():
    held = acquire_session_lock(SESSION)
    result = PipelineResult()
    try:
        with patch("recon.device_fingerprint.fingerprint") as fingerprint:
            _run_pipeline("192.0.2.10", "normal", SESSION, True, result)
        fingerprint.assert_not_called()
    finally:
        held.release()

    assert result.overall_status == "FAILED"
    session_steps = [s for s in result.steps if s.name == "session"]
    assert session_steps and "SESSION_BUSY" in session_steps[-1].detail


def test_pipeline_releases_the_lock_when_it_ends(tmp_path):
    result = PipelineResult()
    with patch("recon.device_fingerprint.fingerprint", return_value=[]):
        _run_pipeline("192.0.2.10", "normal", SESSION, True, result)
    assert result.overall_status != "FAILED"
    assert session_lock_path(SESSION).exists()
    lock = acquire_session_lock(SESSION)
    lock.release()


def test_verify_refuses_to_run_while_the_scan_lock_is_held():
    db.save_finding(_finding())
    held = acquire_session_lock(SESSION)
    try:
        with patch("cli._verify_control") as control:
            with pytest.raises(SessionBusyError):
                _run_verify(SESSION)
        control.assert_not_called()
    finally:
        held.release()


def test_cli_verify_reports_session_busy_explicitly():
    db.save_finding(_finding())
    held = acquire_session_lock(SESSION)
    try:
        result = runner.invoke(
            app,
            ["findings", "rescan", "--session", SESSION],
            input="y\n",
        )
    finally:
        held.release()

    assert result.exit_code == 1
    assert "SESSION_BUSY" in result.output
    assert db.get_finding_by_id(SESSION, db.get_findings(SESSION)[0].id).status.value == "open"


def test_scan_is_refused_while_verify_holds_the_lock():
    db.save_finding(_finding())
    observations = []

    def control(finding, session):
        result = PipelineResult()
        with patch("recon.device_fingerprint.fingerprint") as fingerprint:
            _run_pipeline("192.0.2.10", "normal", SESSION, True, result)
        fingerprint.assert_not_called()
        observations.append(result)
        return {"state": "FAILED", "findings": [], "detail": "scan busy"}

    with patch("cli._verify_control", side_effect=control):
        outcome = _run_verify(SESSION)

    assert outcome["status"] == "FAILED"
    assert observations and observations[0].overall_status == "FAILED"
    assert any(
        "SESSION_BUSY" in step.detail
        for step in observations[0].steps
        if step.name == "session"
    )
    # VERIFY released its lock even though the control failed.
    lock = acquire_session_lock(SESSION)
    lock.release()


def test_verify_releases_the_lock_after_an_exception():
    db.save_finding(_finding())
    with patch("cli._verify_control", side_effect=RuntimeError("control crashed")):
        with pytest.raises(RuntimeError):
            _run_verify(SESSION)

    lock = acquire_session_lock(SESSION)
    lock.release()


_CHILD_SCRIPT = """
import sys
import time
from pathlib import Path

import core.database as db

db.get_db_path = lambda sid: Path(sys.argv[1]) / (sid + ".db")

from core.session_lock import acquire_session_lock

lock = acquire_session_lock(sys.argv[2])
print("LOCKED", flush=True)
time.sleep(float(sys.argv[3]))
lock.release()
"""


def _start_lock_child(tmp_path, session=SESSION, hold_seconds=30.0):
    proc = subprocess.Popen(
        [
            sys.executable,
            "-c",
            _CHILD_SCRIPT,
            str(tmp_path),
            session,
            str(hold_seconds),
        ],
        cwd=str(REPO_ROOT),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    try:
        ready, _, _ = select.select([proc.stdout], [], [], 10)
        assert ready, "child did not report its lock acquisition"
        line = proc.stdout.readline().strip()
        assert line == "LOCKED", line
    except BaseException:
        proc.kill()
        proc.wait(timeout=5)
        raise
    return proc


def _wait_until_acquirable(session=SESSION, timeout=5.0):
    deadline = time.monotonic() + timeout
    while True:
        try:
            return acquire_session_lock(session)
        except SessionBusyError:
            if time.monotonic() >= deadline:
                raise
            time.sleep(0.05)


def test_interprocess_second_process_is_refused_then_acquires_after_normal_release(tmp_path):
    proc = _start_lock_child(tmp_path, hold_seconds=0.4)
    try:
        with pytest.raises(SessionBusyError):
            acquire_session_lock(SESSION)
        proc.wait(timeout=10)
        lock = _wait_until_acquirable()
        lock.release()
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait(timeout=5)


def test_interprocess_sigkill_releases_the_kernel_lock(tmp_path):
    proc = _start_lock_child(tmp_path, hold_seconds=30.0)
    try:
        with pytest.raises(SessionBusyError):
            acquire_session_lock(SESSION)
        proc.kill()
        proc.wait(timeout=5)
        lock = _wait_until_acquirable()
        try:
            # The stale file is still there; only the kernel lock was released.
            assert session_lock_path(SESSION).exists()
        finally:
            lock.release()
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait(timeout=5)
