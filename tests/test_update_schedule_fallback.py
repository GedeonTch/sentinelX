"""Tests for the conditional Monday 22:00 CAT fallback of the weekly checker.

The primary timer fires Monday 09:00 CAT.  The same timer has a second
OnCalendar at Monday 22:00 CAT; the scheduled check is skipped without any
Git/network call once a valid completion has been persisted for the local ISO
week.  All state, unit and repository directories are temporary; systemd is
never called by these tests.
"""

from __future__ import annotations

import datetime as dt
import json
import os
import uuid
from pathlib import Path
from typing import Any, List

import pytest
from typer.testing import CliRunner

import cli
from core import repository_updater as ru
from core import storage_paths
from core import update_recovery as rec
from core import update_schedule as us


T_0900 = dt.datetime(2027, 1, 4, 7, 0, 5, tzinfo=dt.timezone.utc)
T_2200 = dt.datetime(2027, 1, 4, 20, 0, 5, tzinfo=dt.timezone.utc)
T_1010 = dt.datetime(2027, 1, 4, 8, 10, 0, tzinfo=dt.timezone.utc)


def _git(cwd: Path, *args: str, check: bool = True) -> str:
    import subprocess

    result = subprocess.run(
        ["git", *args], cwd=str(cwd), text=True, capture_output=True, check=False
    )
    if check and result.returncode != 0:
        raise AssertionError(
            f"git {' '.join(args)} failed ({result.returncode}): {result.stderr}"
        )
    return result.stdout


def _configure(path: Path) -> None:
    _git(path, "config", "user.email", "fallback-test@example.invalid")
    _git(path, "config", "user.name", "Fallback Test")
    _git(path, "config", "commit.gpgsign", "false")


def _make_repo(tmp_path: Path) -> tuple[Path, Path]:
    bare = tmp_path / "remote.git"
    _git(tmp_path, "init", "--bare", "--initial-branch", "main", str(bare))
    seed = tmp_path / "seed"
    _git(tmp_path, "init", "--initial-branch", "main", str(seed))
    _configure(seed)
    (seed / "tracked.txt").write_text("initial\n", encoding="utf-8")
    _git(seed, "add", "tracked.txt")
    _git(seed, "commit", "-m", "initial commit")
    _git(seed, "remote", "add", "origin", str(bare))
    _git(seed, "push", "-u", "origin", "main")
    work = tmp_path / "work"
    _git(tmp_path, "clone", str(bare), str(work))
    _configure(work)
    return work, bare


def _remote_commit(tmp_path: Path, bare: Path) -> None:
    clone = tmp_path / f"pusher-{uuid.uuid4().hex[:8]}"
    _git(tmp_path, "clone", str(bare), str(clone))
    _configure(clone)
    (clone / "remote.txt").write_text("remote change\n", encoding="utf-8")
    _git(clone, "add", "remote.txt")
    _git(clone, "commit", "-m", "remote commit")
    _git(clone, "push", "origin", "main")


def _force_network_error(work: Path) -> None:
    _git(
        work,
        "remote",
        "set-url",
        "origin",
        "http://127.0.0.1:1/unreachable.git",
    )


def _restore_remote(work: Path, bare: Path) -> None:
    _git(work, "remote", "set-url", "origin", str(bare))


@pytest.fixture
def isolated_home(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setattr(storage_paths, "resolve_home", lambda: home)
    monkeypatch.setattr(us, "systemd_user_available", lambda **kwargs: False)
    return home


def _state_dir(home: Path) -> Path:
    return home / ".netlab" / "update_check"


def _invoke_scheduled(
    monkeypatch: pytest.MonkeyPatch,
    work: Path,
    moment: dt.datetime,
):
    monkeypatch.setattr(us, "_utc_now", lambda: moment)
    previous = Path.cwd()
    try:
        os.chdir(work)
        return CliRunner().invoke(
            cli.app,
            ["update", "check", "--scheduled"],
            prog_name="netlab",
            color=False,
        )
    finally:
        os.chdir(previous)


def _weekly(state: Path) -> dict:
    return json.loads(
        (state / us.WEEKLY_STATE_FILE_NAME).read_text(encoding="utf-8")
    )


def _forbidden_git(calls: List[List[str]]):
    def spy(cwd: Path, args: Any, **kwargs: Any):
        calls.append(list(args))

    return spy


# ---------------------------------------------------------------------------
# 1. 09:00 success -> 22:00 ignored, even if remote becomes unreachable
# ---------------------------------------------------------------------------


def test_0900_success_makes_2200_fallback_ignored_without_network_call(
    tmp_path: Path,
    isolated_home: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    work, _bare = _make_repo(tmp_path)
    state = _state_dir(isolated_home)

    first = _invoke_scheduled(monkeypatch, work, T_0900)
    assert first.exit_code == 0, first.stdout
    weekly = _weekly(state)
    assert weekly["completed"] is True
    assert weekly["attempts"] == 1
    assert weekly["completed_result"] in us.SUCCESS_STATUSES
    last_check_before = (state / us.STATE_FILE_NAME).read_bytes()

    # The remote is now broken: if 22:00 attempted a check it would fail and
    # touch last_check.json.  The fallback must skip before any Git call.
    _force_network_error(work)
    calls: List[List[str]] = []
    monkeypatch.setattr(ru, "_run_git", _forbidden_git(calls))

    second = _invoke_scheduled(monkeypatch, work, T_2200)
    assert second.exit_code == 0, second.stdout
    assert "IGNORÉE" in second.stdout
    assert calls == []
    assert (state / us.STATE_FILE_NAME).read_bytes() == last_check_before
    weekly_after = _weekly(state)
    assert weekly_after["completed"] is True
    assert weekly_after["attempts"] == 1
    assert weekly_after["skip_reason"] == us.WEEKLY_SKIP_ALREADY_COMPLETED
    assert weekly_after["skipped_at"].startswith("2027-01-04T20:00:05Z")


# ---------------------------------------------------------------------------
# 2. No 09:00 execution -> 22:00 runs the check
# ---------------------------------------------------------------------------


def test_absent_0900_execution_runs_2200_fallback(
    tmp_path: Path,
    isolated_home: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    work, _bare = _make_repo(tmp_path)
    state = _state_dir(isolated_home)

    result = _invoke_scheduled(monkeypatch, work, T_2200)
    assert result.exit_code == 0, result.stdout
    weekly = _weekly(state)
    assert weekly["completed"] is True
    assert weekly["attempts"] == 1
    assert weekly["completed_by"] == "scheduled"
    assert weekly["occurrence_id"] == us.weekly_occurrence_id(T_2200)
    last_check = json.loads(
        (state / us.STATE_FILE_NAME).read_text(encoding="utf-8")
    )
    assert last_check["last_attempt"]["status"] == "UP TO DATE"


# ---------------------------------------------------------------------------
# 3. Network failure at 09:00 -> 22:00 runs and can succeed
# ---------------------------------------------------------------------------


def test_network_failure_at_0900_allows_2200_fallback_to_succeed(
    tmp_path: Path,
    isolated_home: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    work, bare = _make_repo(tmp_path)
    state = _state_dir(isolated_home)
    _force_network_error(work)

    first = _invoke_scheduled(monkeypatch, work, T_0900)
    assert first.exit_code == 1
    assert "NETWORK ERROR" in first.stdout
    weekly = _weekly(state)
    assert weekly["completed"] is False
    assert weekly["attempts"] == 1
    pending = rec.load_retry_state(state)
    assert pending["state"] == rec.RETRY_PENDING

    _restore_remote(work, bare)
    second = _invoke_scheduled(monkeypatch, work, T_2200)
    assert second.exit_code == 0, second.stdout
    weekly = _weekly(state)
    assert weekly["completed"] is True
    assert weekly["attempts"] == 2
    assert rec.load_retry_state(state)["state"] == rec.CHECKED_SUCCESS

    # A duplicate invocation later in the same week is ignored.
    calls: List[List[str]] = []
    monkeypatch.setattr(ru, "_run_git", _forbidden_git(calls))
    duplicate = _invoke_scheduled(monkeypatch, work, T_2200 + dt.timedelta(minutes=5))
    assert duplicate.exit_code == 0
    assert calls == []
    assert _weekly(state)["attempts"] == 2


# ---------------------------------------------------------------------------
# 4. Failure of the 22:00 fallback itself
# ---------------------------------------------------------------------------


def test_2200_fallback_failure_is_recorded_without_false_success(
    tmp_path: Path,
    isolated_home: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    work, _bare = _make_repo(tmp_path)
    state = _state_dir(isolated_home)
    _force_network_error(work)

    first = _invoke_scheduled(monkeypatch, work, T_0900)
    assert first.exit_code == 1
    second = _invoke_scheduled(monkeypatch, work, T_2200)
    assert second.exit_code == 1
    assert "NETWORK ERROR" in second.stdout

    weekly = _weekly(state)
    assert weekly["completed"] is False
    assert weekly["attempts"] == 2
    assert weekly["last_attempt_success"] is False
    assert weekly["last_attempt_result"] == "NETWORK ERROR"
    assert "completed_at" in weekly and weekly["completed_at"] is None
    last_check = json.loads(
        (state / us.STATE_FILE_NAME).read_text(encoding="utf-8")
    )
    assert last_check["last_attempt"]["status"] == "NETWORK ERROR"
    assert "last_success" not in last_check


# ---------------------------------------------------------------------------
# 5. Restart between 09:00 and 22:00 preserves the weekly state
# ---------------------------------------------------------------------------


def test_restart_between_windows_preserves_completion_and_releases_lock(
    tmp_path: Path,
    isolated_home: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    work, _bare = _make_repo(tmp_path)
    state = _state_dir(isolated_home)

    first = _invoke_scheduled(monkeypatch, work, T_0900)
    assert first.exit_code == 0, first.stdout

    # Nothing is cached in memory: a fresh reader obtains completion from disk.
    raw = _weekly(state)
    assert raw["completed"] is True
    assert raw["occurrence_id"] == us.weekly_occurrence_id(T_0900)
    assert us.week_has_valid_completion(now=T_2200, state_dir=state) is True

    # The flock is released when the process ends (no stale lock after boot).
    with rec.retry_lock(state) as acquired:
        assert acquired is True

    # After the simulated restart, the 22:00 trigger still skips.
    calls: List[List[str]] = []
    monkeypatch.setattr(ru, "_run_git", _forbidden_git(calls))
    second = _invoke_scheduled(monkeypatch, work, T_2200)
    assert second.exit_code == 0, second.stdout
    assert calls == []
    assert _weekly(state)["attempts"] == 1


# ---------------------------------------------------------------------------
# 6. No duplicate / no concurrent scheduled check
# ---------------------------------------------------------------------------


def test_concurrent_scheduled_invocation_is_skipped_without_check(
    tmp_path: Path,
    isolated_home: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    work, _bare = _make_repo(tmp_path)
    state = _state_dir(isolated_home)
    state.mkdir(parents=True, mode=0o700)

    calls: List[List[str]] = []
    monkeypatch.setattr(ru, "_run_git", _forbidden_git(calls))
    monkeypatch.setattr(us, "_utc_now", lambda: T_0900)

    with rec.retry_lock(state) as acquired:
        assert acquired is True
        previous = Path.cwd()
        try:
            os.chdir(work)
            result = CliRunner().invoke(
                cli.app,
                ["update", "check", "--scheduled"],
                prog_name="netlab",
                color=False,
            )
        finally:
            os.chdir(previous)
    assert result.exit_code == 0, result.stdout
    assert "déjà en cours" in result.stdout
    assert calls == []
    assert not (state / us.WEEKLY_STATE_FILE_NAME).exists()
    assert not (state / us.STATE_FILE_NAME).exists()


def test_network_recovery_completion_before_2200_skips_fallback(
    tmp_path: Path,
    isolated_home: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    work, bare = _make_repo(tmp_path)
    state = _state_dir(isolated_home)
    _force_network_error(work)

    first = _invoke_scheduled(monkeypatch, work, T_0900)
    assert first.exit_code == 1
    us.save_config(
        us.ScheduleConfig(repository=str(work.resolve())),
        state,
    )

    _restore_remote(work, bare)
    outcome = rec.run_retry_probe(
        state_dir=state,
        unit_dir=isolated_home / "systemd-user",
        connector=lambda host, port, timeout: True,
        now=T_1010,
    )
    assert outcome["outcome"] == "retry_completed"
    assert rec.load_retry_state(state)["state"] == rec.RETRY_COMPLETED
    weekly = _weekly(state)
    assert weekly["completed"] is True
    assert weekly["completed_by"] == "retry"
    assert weekly["attempts"] == 2

    calls: List[List[str]] = []
    monkeypatch.setattr(ru, "_run_git", _forbidden_git(calls))
    second = _invoke_scheduled(monkeypatch, work, T_2200)
    assert second.exit_code == 0, second.stdout
    assert calls == []
    assert _weekly(state)["skip_reason"] == us.WEEKLY_SKIP_ALREADY_COMPLETED
    assert _weekly(state)["attempts"] == 2


def test_fallback_still_runs_after_failed_recovery_attempt(
    tmp_path: Path,
    isolated_home: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    work, bare = _make_repo(tmp_path)
    state = _state_dir(isolated_home)
    _force_network_error(work)

    first = _invoke_scheduled(monkeypatch, work, T_0900)
    assert first.exit_code == 1
    us.save_config(us.ScheduleConfig(repository=str(work.resolve())), state)

    # Recovery is consumed and fails while the remote is still unreachable.
    outcome = rec.run_retry_probe(
        state_dir=state,
        unit_dir=isolated_home / "systemd-user",
        connector=lambda host, port, timeout: True,
        now=T_1010,
    )
    assert outcome["outcome"] == "retry_failed"
    assert rec.load_retry_state(state)["state"] == rec.RETRY_FAILED
    assert _weekly(state)["completed"] is False

    # At 22:00 the fallback is still authorized and succeeds.
    _restore_remote(work, bare)
    second = _invoke_scheduled(monkeypatch, work, T_2200)
    assert second.exit_code == 0, second.stdout
    weekly = _weekly(state)
    assert weekly["completed"] is True
    # 09:00 failed (1) + consumed recovery probe failed (2) + 22:00 fallback (3)
    assert weekly["attempts"] == 3
    assert rec.load_retry_state(state)["state"] in (
        rec.CHECKED_SUCCESS,
        rec.RETRY_COMPLETED,
    )


def test_lightweight_retry_probe_remains_read_only_and_single_attempt(
    tmp_path: Path,
    isolated_home: Path,
) -> None:
    work, _bare = _make_repo(tmp_path)
    state = _state_dir(isolated_home)
    _force_network_error(work)
    result = ru.check_repository(work)
    raw = rec.handle_scheduled_result(result, state_dir=state, now=T_0900)
    assert raw["state"] == rec.RETRY_PENDING
    calls = {"count": 0}
    original = ru.check_repository

    def spy(**kwargs: Any):
        calls["count"] += 1
        return original(**kwargs)

    rec.run_retry_probe(
        state_dir=state,
        connector=lambda host, port, timeout: False,
        check_fn=spy,
        now=T_1010,
    )
    assert calls["count"] == 0
    assert rec.load_retry_state(state)["state"] == rec.RETRY_PENDING
