"""
tests/test_session_lock.py — SCAN-01 D-13 advisory single-writer lock.

D-13 is delivered for the scan pipeline only: a second scan on the same
session is refused explicitly. VERIFY coverage is intentionally out of scope
here and remains subject to owner arbitration.
"""

import os
from unittest.mock import patch

import pytest

import core.database as db
from cli import PipelineResult, _run_pipeline
from core.session_lock import SessionBusyError, acquire_session_lock, session_lock_path

SESSION = "lock-session"


@pytest.fixture(autouse=True)
def isolated_storage(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "get_db_path", lambda sid: tmp_path / f"{sid}.db")
    db.init_db(SESSION)


def test_lock_path_is_derived_from_the_session_database(tmp_path):
    assert session_lock_path(SESSION) == tmp_path / f"{SESSION}.lock"


def test_a_second_acquisition_is_explicitly_refused():
    first = acquire_session_lock(SESSION)
    try:
        with pytest.raises(SessionBusyError):
            acquire_session_lock(SESSION)
    finally:
        first.release()


def test_release_allows_a_later_acquisition():
    first = acquire_session_lock(SESSION)
    first.release()
    second = acquire_session_lock(SESSION)
    try:
        assert session_lock_path(SESSION).exists()
    finally:
        second.release()
    assert not session_lock_path(SESSION).exists()


def test_release_is_idempotent():
    lock = acquire_session_lock(SESSION)
    lock.release()
    lock.release()  # must not raise


def test_lock_file_records_the_owner_pid():
    lock = acquire_session_lock(SESSION)
    try:
        assert session_lock_path(SESSION).read_text(encoding="ascii") == str(os.getpid())
    finally:
        lock.release()


def test_release_never_removes_a_lock_recreated_by_someone_else():
    lock = acquire_session_lock(SESSION)
    path = session_lock_path(SESSION)
    path.unlink()
    path.write_text("another-owner", encoding="ascii")
    lock.release()
    assert path.exists()
    assert path.read_text(encoding="ascii") == "another-owner"
    path.unlink()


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


def test_pipeline_releases_the_lock_when_it_ends():
    result = PipelineResult()
    with patch("recon.device_fingerprint.fingerprint", return_value=[]):
        _run_pipeline("192.0.2.10", "normal", SESSION, True, result)
    assert result.overall_status != "FAILED"
    assert not session_lock_path(SESSION).exists()
    # A later scan can acquire the same session again.
    lock = acquire_session_lock(SESSION)
    lock.release()
