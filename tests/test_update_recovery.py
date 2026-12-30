"""Tests for the single network-recovery retry of weekly update checks.

All repositories, unit directories and state directories are temporary. The
network is simulated with an injected connector and local Git URLs; systemctl
is replaced by an isolated fake runner. No test touches the real user systemd
units, the real ``~/.netlab`` directory, a real remote or the system crontab.
"""

from __future__ import annotations

import datetime as dt
import json
import os
import stat
import subprocess
import threading
import time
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


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _git(cwd: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(
        ["git", *args],
        cwd=str(cwd),
        text=True,
        capture_output=True,
        check=False,
    )
    if check and result.returncode != 0:
        raise AssertionError(
            f"git {' '.join(args)} failed ({result.returncode}): {result.stderr}"
        )
    return result


def _configure(path: Path) -> None:
    _git(path, "config", "user.email", "recovery-test@example.invalid")
    _git(path, "config", "user.name", "Recovery Test")
    _git(path, "config", "commit.gpgsign", "false")


def _make_repo(tmp_path: Path, branch: str = "main") -> tuple[Path, Path, Path]:
    bare = tmp_path / "remote.git"
    _git(tmp_path, "init", "--bare", "--initial-branch", branch, str(bare))
    seed = tmp_path / "seed"
    _git(tmp_path, "init", "--initial-branch", branch, str(seed))
    _configure(seed)
    (seed / "tracked.txt").write_text("initial\n", encoding="utf-8")
    _git(seed, "add", "tracked.txt")
    _git(seed, "commit", "-m", "initial commit")
    _git(seed, "remote", "add", "origin", str(bare))
    _git(seed, "push", "-u", "origin", branch)
    work = tmp_path / "work"
    _git(tmp_path, "clone", str(bare), str(work))
    _configure(work)
    return work, seed, bare


def _remote_commit(tmp_path: Path, bare: Path, branch: str = "main") -> str:
    clone = tmp_path / f"pusher-{uuid.uuid4().hex[:8]}"
    _git(tmp_path, "clone", str(bare), str(clone))
    _configure(clone)
    _git(clone, "checkout", branch)
    (clone / "remote.txt").write_text("remote change\n", encoding="utf-8")
    _git(clone, "add", "remote.txt")
    _git(clone, "commit", "-m", "remote commit")
    _git(clone, "push", "origin", branch)
    return _git(clone, "rev-parse", "HEAD").stdout.strip()


class FakeSystemctl:
    """Isolated fake ``systemctl --user`` recording every call."""

    def __init__(self, available: bool = True) -> None:
        self.available = available
        self.enabled = False
        self.active = False
        self.calls: List[List[str]] = []

    def __call__(
        self, command: List[str], **kwargs: Any
    ) -> subprocess.CompletedProcess[str]:
        self.calls.append(list(command))

        def cp(rc: int, out: str = "", err: str = "") -> subprocess.CompletedProcess[str]:
            return subprocess.CompletedProcess(list(command), rc, out, err)

        if not self.available:
            return cp(1, "", "Failed to connect to bus")
        args = list(command)[2:]
        if args[:2] == ["show", "--property=Version"]:
            return cp(0, "Version=255.4\n")
        if args and args[0] == "enable":
            self.enabled = True
            self.active = True
            return cp(0)
        if args and args[0] == "disable":
            self.enabled = False
            self.active = False
            return cp(0)
        if args and args[0] == "show":
            return cp(
                0,
                f"ActiveState={'active' if self.active else 'inactive'}\n"
                f"UnitFileState={'enabled' if self.enabled else 'disabled'}\n"
                "NextElapseUSecRealtime=Mon 2027-01-04 09:00:00 CAT\n"
                "LastTriggerUSec=\n",
            )
        return cp(0)

    def enabled_units(self) -> List[str]:
        return [
            call[-1]
            for call in self.calls
            if len(call) >= 4 and call[2] == "enable"
        ]

    def disabled_units(self) -> List[str]:
        return [
            call[-1]
            for call in self.calls
            if len(call) >= 4 and call[2] == "disable"
        ]


@pytest.fixture
def dirs(tmp_path: Path) -> tuple[Path, Path]:
    return tmp_path / "systemd-user", tmp_path / "state"


@pytest.fixture
def isolated_home(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setattr(storage_paths, "resolve_home", lambda: home)
    return home


def _write_config(state: Path, work: Path, remote: str | None = None, branch: str | None = None) -> None:
    us.save_config(
        us.ScheduleConfig(
            repository=str(work.resolve()),
            remote=remote,
            branch=branch,
            created_at="2026-12-30T00:00:00Z",
        ),
        state,
    )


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


def _network_error_result(work: Path) -> ru.UpdateCheckResult:
    return ru.check_repository(work)


def _pending(
    work: Path,
    units: Path,
    state: Path,
    fake: FakeSystemctl,
    moment: dt.datetime,
) -> dict:
    _write_config(state, work)
    result = _network_error_result(work)
    assert result.status is ru.UpdateStatus.NETWORK_ERROR
    return rec.handle_scheduled_result(
        result,
        state_dir=state,
        unit_dir=units,
        runner=fake,
        now=moment,
        executable="/opt/sentinelx/bin/sentinelx-netlab",
    )


T0 = dt.datetime(2027, 1, 4, 7, 0, 5, tzinfo=dt.timezone.utc)
T1 = dt.datetime(2027, 1, 4, 7, 5, 0, tzinfo=dt.timezone.utc)
T2 = dt.datetime(2027, 1, 11, 7, 0, 5, tzinfo=dt.timezone.utc)


def _forbidden_check(*args: Any, **kwargs: Any) -> ru.UpdateCheckResult:
    raise AssertionError("no Git check expected")


# ---------------------------------------------------------------------------
# 1. Internet available at weekly time: one check, no retry
# ---------------------------------------------------------------------------


def test_weekly_success_closes_occurrence_without_retry(
    tmp_path: Path, dirs: tuple[Path, Path]
) -> None:
    units, state = dirs
    work, _seed, _bare = _make_repo(tmp_path)
    fake = FakeSystemctl()
    _write_config(state, work)
    result = ru.check_repository(work)
    saved = rec.handle_scheduled_result(
        result,
        state_dir=state,
        unit_dir=units,
        runner=fake,
        now=T0,
        executable="/opt/sentinelx/bin/sentinelx-netlab",
    )
    assert saved["state"] == rec.CHECKED_SUCCESS
    assert saved["occurrence_id"] == "2027-W01"
    assert saved["attempts"] == 0
    assert saved["retry_consumed"] is False
    assert not (units / rec.RETRY_TIMER_UNIT_NAME).exists()
    assert fake.enabled_units() == []

    outcome = rec.run_retry_probe(
        state_dir=state,
        unit_dir=units,
        runner=fake,
        check_fn=_forbidden_check,
        now=T1,
    )
    assert outcome["outcome"] == "no_pending"
    assert rec.load_retry_state(state)["state"] == rec.CHECKED_SUCCESS


@pytest.mark.parametrize(
    "status",
    [
        ru.UpdateStatus.UP_TO_DATE,
        ru.UpdateStatus.UPDATE_AVAILABLE,
        ru.UpdateStatus.LOCAL_AHEAD,
        ru.UpdateStatus.DIVERGED,
    ],
)
def test_all_success_statuses_do_not_schedule_retry(
    tmp_path: Path, dirs: tuple[Path, Path], status: ru.UpdateStatus
) -> None:
    units, state = dirs
    work, _seed, _bare = _make_repo(tmp_path)
    fake = FakeSystemctl()
    _write_config(state, work)
    result = ru.UpdateCheckResult(
        repository=str(work.resolve()),
        local_branch="main",
        remote="origin",
        remote_branch="main",
        tracking_ref="refs/remotes/origin/main",
        local_sha="a" * 40,
        remote_sha="b" * 40,
        status=status,
        message="ok",
        action="none",
    )
    saved = rec.handle_scheduled_result(
        result,
        state_dir=state,
        unit_dir=units,
        runner=fake,
        now=T0,
        executable="/opt/sentinelx/bin/sentinelx-netlab",
    )
    assert saved["state"] == rec.CHECKED_SUCCESS
    assert saved["initial_check_result"] == status.value
    assert not (units / rec.RETRY_TIMER_UNIT_NAME).exists()
    assert fake.enabled_units() == []


# ---------------------------------------------------------------------------
# 2. Internet unavailable at weekly time: RETRY_PENDING + probe timer
# ---------------------------------------------------------------------------


def test_weekly_network_error_sets_retry_pending_and_starts_probe(
    tmp_path: Path, dirs: tuple[Path, Path]
) -> None:
    units, state = dirs
    work, _seed, _bare = _make_repo(tmp_path)
    _force_network_error(work)
    fake = FakeSystemctl()
    saved = _pending(work, units, state, fake, T0)

    assert saved["state"] == rec.RETRY_PENDING
    assert saved["occurrence_id"] == "2027-W01"
    assert saved["initial_check_at"] == "2027-01-04T07:00:05Z"
    assert saved["initial_check_result"] == "NETWORK ERROR"
    assert saved["network_detected_at"] is None
    assert saved["retry_attempt_at"] is None
    assert saved["retry_result"] is None
    assert saved["retry_consumed"] is False
    assert saved["attempts"] == 0

    service = units / rec.RETRY_SERVICE_UNIT_NAME
    timer = units / rec.RETRY_TIMER_UNIT_NAME
    assert service.is_file() and timer.is_file()
    assert stat.S_IMODE(service.stat().st_mode) == 0o644
    service_text = service.read_text(encoding="utf-8")
    assert "update check --scheduled --retry-probe" in service_text
    timer_text = timer.read_text(encoding="utf-8")
    assert "OnActiveSec=5min" in timer_text
    assert "OnUnitActiveSec=5min" in timer_text
    assert "OnCalendar" not in timer_text
    assert "Daily" not in timer_text
    assert rec.RETRY_TIMER_UNIT_NAME in fake.enabled_units()

    state_path = state / rec.RETRY_STATE_FILE_NAME
    assert stat.S_IMODE(state_path.stat().st_mode) == 0o600
    assert stat.S_IMODE(state.stat().st_mode) == 0o700
    assert rec.load_retry_state(state)["state"] == rec.RETRY_PENDING


def test_weekly_network_error_without_schedule_config_does_not_touch_systemd(
    tmp_path: Path, isolated_home: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    work, _seed, _bare = _make_repo(tmp_path)
    _force_network_error(work)
    state = isolated_home / ".netlab" / "update_check"
    calls: List[List[str]] = []

    def fake_run(args: Any, **kwargs: Any):
        calls.append(list(args))
        return subprocess.CompletedProcess(list(args), 1, "", "no systemd")

    monkeypatch.setattr(us, "_run_systemctl", fake_run)
    result = ru.check_repository(work)
    rec.handle_scheduled_result(result, now=T0)
    assert rec.load_retry_state(state)["state"] == rec.RETRY_PENDING
    assert calls == []


# ---------------------------------------------------------------------------
# 3. Internet back later: exactly one new Git check
# ---------------------------------------------------------------------------


def test_network_restored_runs_exactly_one_retry_check_and_completes(
    tmp_path: Path, dirs: tuple[Path, Path]
) -> None:
    units, state = dirs
    work, _seed, bare = _make_repo(tmp_path)
    _force_network_error(work)
    fake = FakeSystemctl()
    _pending(work, units, state, fake, T0)
    _restore_remote(work, bare)
    _remote_commit(tmp_path, bare)
    head_before = _git(work, "rev-parse", "HEAD").stdout.strip()
    status_before = _git(work, "status", "--porcelain").stdout

    calls = {"count": 0}

    def spy_check(**kwargs: Any) -> ru.UpdateCheckResult:
        calls["count"] += 1
        return ru.check_repository(**kwargs)

    forbidden = {"called": False}
    original_fetch = ru.fetch_repository
    original_apply = ru.apply_repository

    def forbid(*args: Any, **kwargs: Any):
        forbidden["called"] = True
        raise AssertionError("retry must never fetch or apply")

    ru.fetch_repository = forbid  # type: ignore[assignment]
    ru.apply_repository = forbid  # type: ignore[assignment]
    try:
        outcome = rec.run_retry_probe(
            state_dir=state,
            unit_dir=units,
            runner=fake,
            check_fn=spy_check,
            now=T1,
        )
    finally:
        ru.fetch_repository = original_fetch  # type: ignore[assignment]
        ru.apply_repository = original_apply  # type: ignore[assignment]

    assert outcome["outcome"] == "retry_completed"
    assert outcome["retry_result"] == "UPDATE AVAILABLE"
    assert calls["count"] == 1
    assert forbidden["called"] is False

    saved = rec.load_retry_state(state)
    assert saved["state"] == rec.RETRY_COMPLETED
    assert saved["retry_consumed"] is True
    assert saved["attempts"] == 1
    assert saved["network_detected_at"] == "2027-01-04T07:05:00Z"
    assert saved["retry_attempt_at"] == "2027-01-04T07:05:00Z"
    assert saved["retry_result"] == "UPDATE AVAILABLE"
    assert saved["initial_check_result"] == "NETWORK ERROR"

    last_check = json.loads(
        (state / us.STATE_FILE_NAME).read_text(encoding="utf-8")
    )
    assert last_check["last_attempt"]["status"] == "UPDATE AVAILABLE"
    assert last_check["last_success"]["status"] == "UPDATE AVAILABLE"
    assert not (units / rec.RETRY_TIMER_UNIT_NAME).exists()
    assert not (units / rec.RETRY_SERVICE_UNIT_NAME).exists()
    assert rec.RETRY_TIMER_UNIT_NAME in fake.disabled_units()

    # Repository untouched, no fetch/apply.
    assert _git(work, "rev-parse", "HEAD").stdout.strip() == head_before
    assert _git(work, "status", "--porcelain").stdout == status_before
    assert not (work / "remote.txt").exists()

    # A later probe cannot run a second check.
    second = rec.run_retry_probe(
        state_dir=state,
        unit_dir=units,
        runner=fake,
        check_fn=_forbidden_check,
        now=T1 + dt.timedelta(minutes=5),
    )
    assert second["outcome"] == "no_pending"
    assert calls["count"] == 1
    assert rec.load_retry_state(state)["attempts"] == 1


def test_retry_probe_uses_only_ls_remote_git_network_command(
    tmp_path: Path, dirs: tuple[Path, Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    units, state = dirs
    work, _seed, bare = _make_repo(tmp_path)
    _force_network_error(work)
    fake = FakeSystemctl()
    _pending(work, units, state, fake, T0)
    _restore_remote(work, bare)

    commands: List[List[str]] = []
    original = ru._run_git

    def spy(cwd: Path, args: Any, **kwargs: Any):
        commands.append(list(args))
        return original(cwd, args, **kwargs)

    monkeypatch.setattr(ru, "_run_git", spy)
    outcome = rec.run_retry_probe(
        state_dir=state, unit_dir=units, runner=fake, now=T1
    )
    assert outcome["outcome"] == "retry_completed"
    flattened = [" ".join(cmd) for cmd in commands]
    assert any(cmd.startswith("ls-remote") for cmd in flattened)
    for cmd in commands:
        assert cmd[0] not in (
            "fetch",
            "pull",
            "merge",
            "rebase",
            "reset",
            "clean",
            "stash",
            "apply",
            "checkout",
            "switch",
            "commit",
            "push",
        )


# ---------------------------------------------------------------------------
# 4. Two simultaneous reconnection events: no duplicate
# ---------------------------------------------------------------------------


def test_simultaneous_reconnection_events_do_not_duplicate_check(
    tmp_path: Path, dirs: tuple[Path, Path]
) -> None:
    units, state = dirs
    work, _seed, bare = _make_repo(tmp_path)
    _force_network_error(work)
    fake = FakeSystemctl()
    _pending(work, units, state, fake, T0)
    _restore_remote(work, bare)

    entered = threading.Event()
    release = threading.Event()
    calls = {"count": 0}
    lock = threading.Lock()

    def slow_check(**kwargs: Any) -> ru.UpdateCheckResult:
        with lock:
            calls["count"] += 1
        entered.set()
        assert release.wait(timeout=5.0)
        return ru.check_repository(**kwargs)

    results: dict[str, dict] = {}

    def worker(name: str) -> None:
        results[name] = rec.run_retry_probe(
            state_dir=state,
            unit_dir=units,
            runner=fake,
            check_fn=slow_check,
            now=T1,
        )

    first = threading.Thread(target=worker, args=("first",))
    first.start()
    assert entered.wait(timeout=5.0)
    second = threading.Thread(target=worker, args=("second",))
    second.start()
    second.join(timeout=5.0)
    release.set()
    first.join(timeout=5.0)

    assert calls["count"] == 1
    assert results["first"]["outcome"] == "retry_completed"
    assert results["second"]["outcome"] in ("locked", "no_pending")
    assert rec.load_retry_state(state)["state"] == rec.RETRY_COMPLETED
    assert rec.load_retry_state(state)["attempts"] == 1


# ---------------------------------------------------------------------------
# 5. Reboot with a pending retry
# ---------------------------------------------------------------------------


def test_pending_retry_survives_restart_and_timer_resumes(
    tmp_path: Path, dirs: tuple[Path, Path]
) -> None:
    units, state = dirs
    work, _seed, bare = _make_repo(tmp_path)
    _force_network_error(work)
    fake1 = FakeSystemctl()
    _pending(work, units, state, fake1, T0)
    assert (units / rec.RETRY_TIMER_UNIT_NAME).is_file()
    assert rec.load_retry_state(state)["state"] == rec.RETRY_PENDING

    # Simulate reboot: state and enabled timer files persist on disk; a new
    # process reads the state and runs a probe.
    _restore_remote(work, bare)
    fake_after_reboot = FakeSystemctl()
    outcome = rec.run_retry_probe(
        state_dir=state,
        unit_dir=units,
        runner=fake_after_reboot,
        now=T1,
    )
    assert outcome["outcome"] == "retry_completed"
    assert rec.load_retry_state(state)["state"] == rec.RETRY_COMPLETED
    assert not (units / rec.RETRY_TIMER_UNIT_NAME).exists()


def test_retry_units_are_5_minute_probe_without_daily_git_check() -> None:
    timer = rec.render_retry_timer_unit()
    service = rec.render_retry_service_unit(
        "/opt/sentinelx/bin/sentinelx-netlab", Path("/tmp/repo")
    )
    assert "OnActiveSec=5min" in timer
    assert "OnUnitActiveSec=5min" in timer
    assert "OnCalendar" not in timer
    assert "Daily" not in timer
    assert "Hourly" not in timer
    assert "Minutely" not in timer
    assert f"Unit={rec.RETRY_SERVICE_UNIT_NAME}" in timer
    exec_lines = [
        line for line in service.splitlines() if line.startswith("ExecStart=")
    ]
    assert exec_lines == [
        "ExecStart=/opt/sentinelx/bin/sentinelx-netlab update check "
        "--scheduled --retry-probe"
    ]
    lowered = service.lower()
    for token in (
        " fetch",
        " apply",
        " pull",
        " merge",
        " rebase",
        " reset",
        " clean",
        "pip install",
        "pipx",
    ):
        assert token not in lowered
    assert "Type=oneshot" in service


# ---------------------------------------------------------------------------
# 6. Several weeks without Internet: one single grouped retry
# ---------------------------------------------------------------------------


def test_multiple_missed_weeks_are_grouped_into_one_single_retry(
    tmp_path: Path, dirs: tuple[Path, Path]
) -> None:
    units, state = dirs
    work, _seed, bare = _make_repo(tmp_path)
    _force_network_error(work)
    fake = FakeSystemctl()
    first = _pending(work, units, state, fake, T0)
    assert first["occurrence_id"] == "2027-W01"

    # Next weekly check still has no Internet.
    second_result = _network_error_result(work)
    second = rec.handle_scheduled_result(
        second_result,
        state_dir=state,
        unit_dir=units,
        runner=fake,
        now=T2,
        executable="/opt/sentinelx/bin/sentinelx-netlab",
    )
    assert second["state"] == rec.RETRY_PENDING
    assert second["occurrence_id"] == "2027-W01"
    assert second["grouped_occurrences"] == ["2027-W01", "2027-W02"]
    assert second["initial_check_at"] == "2027-01-04T07:00:05Z"
    assert second["attempts"] == 0
    assert second["retry_consumed"] is False
    # Only one pending retry exists.
    assert len(list(state.glob("retry_state.json"))) == 1

    _restore_remote(work, bare)
    calls = {"count": 0}

    def spy_check(**kwargs: Any) -> ru.UpdateCheckResult:
        calls["count"] += 1
        return ru.check_repository(**kwargs)

    outcome = rec.run_retry_probe(
        state_dir=state,
        unit_dir=units,
        runner=fake,
        check_fn=spy_check,
        now=T2 + dt.timedelta(minutes=5),
    )
    assert outcome["outcome"] == "retry_completed"
    assert calls["count"] == 1
    final = rec.load_retry_state(state)
    assert final["attempts"] == 1
    assert final["state"] == rec.RETRY_COMPLETED

    # Further probes never trigger a second retry.
    for _ in range(3):
        extra = rec.run_retry_probe(
            state_dir=state,
            unit_dir=units,
            runner=fake,
            check_fn=_forbidden_check,
          )
        assert extra["outcome"] == "no_pending"
    assert calls["count"] == 1


# ---------------------------------------------------------------------------
# 7. Remote unreachable after connectivity detected: consumed, no new attempt
# ---------------------------------------------------------------------------


def test_remote_unreachable_after_detection_consumes_attempt_without_retry(
    tmp_path: Path, dirs: tuple[Path, Path]
) -> None:
    units, state = dirs
    work, _seed, bare = _make_repo(tmp_path)
    _force_network_error(work)
    fake = FakeSystemctl()
    _pending(work, units, state, fake, T0)

    calls = {"count": 0}

    def spy_check(**kwargs: Any) -> ru.UpdateCheckResult:
        calls["count"] += 1
        return ru.check_repository(**kwargs)

    # Probe says reachable, but the Git remote is still unreachable.
    outcome = rec.run_retry_probe(
        state_dir=state,
        unit_dir=units,
        runner=fake,
        connector=lambda host, port, timeout: True,
        check_fn=spy_check,
        now=T1,
    )
    assert outcome["outcome"] == "retry_failed"
    assert outcome["retry_result"] == "NETWORK ERROR"
    assert calls["count"] == 1
    saved = rec.load_retry_state(state)
    assert saved["state"] == rec.RETRY_FAILED
    assert saved["retry_consumed"] is True
    assert saved["attempts"] == 1
    assert saved["retry_result"] == "NETWORK ERROR"
    assert not (units / rec.RETRY_TIMER_UNIT_NAME).exists()

    # Even if the remote becomes reachable later, no new automatic attempt.
    _restore_remote(work, bare)
    again = rec.run_retry_probe(
        state_dir=state,
        unit_dir=units,
        runner=fake,
        check_fn=_forbidden_check,
        now=T1 + dt.timedelta(minutes=5),
    )
    assert again["outcome"] == "no_pending"
    assert calls["count"] == 1
    assert rec.load_retry_state(state)["state"] == rec.RETRY_FAILED


# ---------------------------------------------------------------------------
# 8. Authentication error: no network retry
# ---------------------------------------------------------------------------


def test_auth_failure_is_classified_safely_and_never_schedules_retry(
    tmp_path: Path, dirs: tuple[Path, Path]
) -> None:
    units, state = dirs
    work, _seed, _bare = _make_repo(tmp_path)
    fake = FakeSystemctl()
    _write_config(state, work)
    assert (
        ru._classify_git_failure(
            "fatal: Authentication failed for 'https://user:SECRET@example.invalid/repo.git'"
        )
        == "auth"
    )
    assert (
        ru._classify_git_failure(
            "git@example.invalid: Permission denied (publickey)."
        )
        == "auth"
    )
    result = ru.UpdateCheckResult(
        repository=str(work.resolve()),
        local_branch="main",
        remote="origin",
        remote_branch="main",
        tracking_ref="refs/remotes/origin/main",
        local_sha="a" * 40,
        remote_sha=None,
        status=ru.UpdateStatus.NETWORK_ERROR,
        message="Remote inaccessible : délai dépassé ou erreur Git/réseau. "
        "Aucun identifiant ni secret n'est affiché.",
        action="Vérifiez la connectivité et la configuration Git, puis réessayez.",
        failure_kind="auth",
    )
    saved = rec.handle_scheduled_result(
        result,
        state_dir=state,
        unit_dir=units,
        runner=fake,
        now=T0,
        executable="/opt/sentinelx/bin/sentinelx-netlab",
    )
    assert saved["state"] == rec.RETRY_EXHAUSTED
    assert saved["resolution"] == "AUTH_ERROR_NO_NETWORK_RETRY"
    assert saved["retry_consumed"] is False
    assert saved["attempts"] == 0
    assert not (units / rec.RETRY_TIMER_UNIT_NAME).exists()
    assert fake.enabled_units() == []

    outcome = rec.run_retry_probe(
        state_dir=state,
        unit_dir=units,
        runner=fake,
        connector=lambda host, port, timeout: True,
        check_fn=_forbidden_check,
        now=T1,
    )
    assert outcome["outcome"] == "no_pending"


# ---------------------------------------------------------------------------
# 9. Schedule disabled: no new check or retry
# ---------------------------------------------------------------------------


def test_disable_schedule_cancels_pending_retry_and_removes_probe(
    tmp_path: Path, dirs: tuple[Path, Path]
) -> None:
    units, state = dirs
    work, _seed, bare = _make_repo(tmp_path)
    fake = FakeSystemctl()
    us.enable_schedule(
        repo_path=work,
        executable="/opt/sentinelx/bin/sentinelx-netlab",
        unit_dir=units,
        state_dir=state,
        runner=fake,
    )
    _force_network_error(work)
    pending = rec.handle_scheduled_result(
        ru.check_repository(work),
        state_dir=state,
        unit_dir=units,
        runner=fake,
        now=T0,
        executable="/opt/sentinelx/bin/sentinelx-netlab",
    )
    assert pending["state"] == rec.RETRY_PENDING
    assert (units / rec.RETRY_TIMER_UNIT_NAME).is_file()

    us.disable_schedule(unit_dir=units, state_dir=state, runner=fake)

    assert not (units / us.TIMER_UNIT_NAME).exists()
    assert not (units / us.SERVICE_UNIT_NAME).exists()
    assert not (units / rec.RETRY_TIMER_UNIT_NAME).exists()
    assert not (units / rec.RETRY_SERVICE_UNIT_NAME).exists()
    assert rec.RETRY_TIMER_UNIT_NAME in fake.disabled_units()
    saved = rec.load_retry_state(state)
    assert saved["state"] == rec.RETRY_EXHAUSTED
    assert saved["resolution"] == "SCHEDULE_DISABLED"
    assert saved["retry_consumed"] is True

    _restore_remote(work, bare)
    outcome = rec.run_retry_probe(
        state_dir=state,
        unit_dir=units,
        runner=fake,
        connector=lambda host, port, timeout: True,
        check_fn=_forbidden_check,
        now=T1,
    )
    assert outcome["outcome"] == "no_pending"
    assert rec.load_retry_state(state)["attempts"] == 0


# ---------------------------------------------------------------------------
# 10. Already consumed retry: no new attempt
# ---------------------------------------------------------------------------


def test_already_consumed_retry_never_runs_again(
    tmp_path: Path, dirs: tuple[Path, Path]
) -> None:
    units, state = dirs
    work, _seed, bare = _make_repo(tmp_path)
    _force_network_error(work)
    fake = FakeSystemctl()
    pending = _pending(work, units, state, fake, T0)
    pending["retry_consumed"] = True
    rec.save_retry_state(pending, state_dir=state, now=T0)

    outcome = rec.run_retry_probe(
        state_dir=state,
        unit_dir=units,
        runner=fake,
        connector=lambda host, port, timeout: True,
        check_fn=_forbidden_check,
        now=T1,
    )
    assert outcome["outcome"] == "consumed"
    assert outcome["retry_state"] == rec.RETRY_EXHAUSTED
    saved = rec.load_retry_state(state)
    assert saved["state"] == rec.RETRY_EXHAUSTED
    assert saved["resolution"] == "RETRY_ALREADY_CONSUMED"
    assert saved["attempts"] == 0

    # A same-occurrence weekly check also cannot create a new pending retry.
    _force_network_error(work)
    again = rec.handle_scheduled_result(
        _network_error_result(work),
        state_dir=state,
        unit_dir=units,
        runner=fake,
        now=T0 + dt.timedelta(hours=1),
        executable="/opt/sentinelx/bin/sentinelx-netlab",
    )
    assert again["state"] == rec.RETRY_EXHAUSTED
    assert again["resolution"] == "RETRY_ALREADY_CONSUMED"
    assert again["attempts"] == 0
    assert not (units / rec.RETRY_TIMER_UNIT_NAME).exists()


# ---------------------------------------------------------------------------
# Network probe details: protocol/port, no Git calls while unreachable
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("url", "host", "port", "scheme"),
    [
        ("https://user:SECRET@example.invalid/org/repo.git", "example.invalid", 443, "https"),
        ("http://example.invalid:8080/repo.git", "example.invalid", 8080, "http"),
        ("ssh://git@example.invalid:2222/org/repo.git", "example.invalid", 2222, "ssh"),
        ("git://example.invalid/repo.git", "example.invalid", 9418, "git"),
        ("git@example.invalid:org/repo.git", "example.invalid", 22, "ssh"),
    ],
)
def test_remote_target_parsing_uses_protocol_and_port_without_credentials(
    url: str, host: str, port: int, scheme: str
) -> None:
    target = rec.parse_remote_target(url)
    assert target is not None
    assert target.kind == "tcp"
    assert target.host == host
    assert target.port == port
    assert target.scheme == scheme
    assert "SECRET" not in repr(target)
    assert "user" not in repr(target)

    seen: List[tuple[str, int, float]] = []

    def connector(h: str, p: int, timeout: float) -> bool:
        seen.append((h, p, timeout))
        return p == port

    assert rec.probe_target_reachable(target, connector=connector) is True
    assert seen[0][0] == host and seen[0][1] == port


def test_local_and_file_remote_targets(tmp_path: Path) -> None:
    local_dir = tmp_path / "local.git"
    local_dir.mkdir()
    for url in (str(local_dir), f"file://{local_dir}"):
        target = rec.parse_remote_target(url)
        assert target is not None
        assert target.kind == "file"
        assert rec.probe_target_reachable(target) is True
    missing = rec.parse_remote_target(str(tmp_path / "missing.git"))
    assert missing is not None
    assert rec.probe_target_reachable(missing) is False
    assert rec.parse_remote_target("ftp://example.invalid/repo.git") is None


def test_unreachable_probe_makes_no_git_call_and_keeps_state_unchanged(
    tmp_path: Path,
    dirs: tuple[Path, Path],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    units, state = dirs
    work, _seed, _bare = _make_repo(tmp_path)
    _git(
        work,
        "remote",
        "set-url",
        "origin",
        "https://user:SECRETTOKEN123@127.0.0.1:9/repo.git",
    )
    fake = FakeSystemctl()
    saved = _pending(work, units, state, fake, T0)
    assert saved["state"] == rec.RETRY_PENDING
    assert saved["attempts"] == 0
    state_bytes = (state / rec.RETRY_STATE_FILE_NAME).read_bytes()

    git_calls: List[List[str]] = []
    original = ru._run_git

    def spy(cwd: Path, args: Any, **kwargs: Any):
        git_calls.append(list(args))
        return original(cwd, args, **kwargs)

    monkeypatch.setattr(ru, "_run_git", spy)
    outcome = rec.run_retry_probe(
        state_dir=state,
        unit_dir=units,
        runner=fake,
        connector=lambda host, port, timeout: False,
        check_fn=_forbidden_check,
        now=T1,
    )
    assert outcome["outcome"] == "unreachable"
    assert not any(call and call[0] == "ls-remote" for call in git_calls)
    assert (state / rec.RETRY_STATE_FILE_NAME).read_bytes() == state_bytes
    assert rec.load_retry_state(state)["attempts"] == 0
    assert rec.load_retry_state(state)["retry_consumed"] is False
    # Local Git calls are limited to configuration/URL resolution, no network.
    for call in git_calls:
        assert call[0] in ("symbolic-ref", "config", "remote")


def test_retry_state_and_units_never_contain_remote_credentials(
    tmp_path: Path, dirs: tuple[Path, Path]
) -> None:
    units, state = dirs
    work, _seed, _bare = _make_repo(tmp_path)
    _git(
        work,
        "remote",
        "set-url",
        "origin",
        "https://user:SECRETTOKEN123@127.0.0.1:1/repo.git",
    )
    fake = FakeSystemctl()
    _pending(work, units, state, fake, T0)
    for path in (
        state / rec.RETRY_STATE_FILE_NAME,
        state / us.STATE_FILE_NAME,
        units / rec.RETRY_SERVICE_UNIT_NAME,
        units / rec.RETRY_TIMER_UNIT_NAME,
    ):
        if path.exists():
            text = path.read_text(encoding="utf-8")
            assert "SECRETTOKEN123" not in text
            assert "https://user:" not in text
    retry_text = (state / rec.RETRY_STATE_FILE_NAME).read_text(encoding="utf-8")
    assert "http://" not in retry_text
    assert "https://" not in retry_text
    assert "sudo" not in retry_text.lower()


def test_disable_without_pending_does_not_touch_retry_systemd(
    tmp_path: Path, dirs: tuple[Path, Path]
) -> None:
    units, state = dirs
    work, _seed, _bare = _make_repo(tmp_path)
    fake = FakeSystemctl()
    us.enable_schedule(
        repo_path=work,
        executable="/opt/sentinelx/bin/sentinelx-netlab",
        unit_dir=units,
        state_dir=state,
        runner=fake,
    )
    status = us.disable_schedule(unit_dir=units, state_dir=state, runner=fake)
    assert not status.enabled
    assert not any(rec.RETRY_TIMER_UNIT_NAME in call for call in fake.calls)
    assert not (state / rec.RETRY_STATE_FILE_NAME).exists()


def test_manual_check_is_preserved_while_retry_is_pending(
    tmp_path: Path,
    dirs: tuple[Path, Path],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    units, state = dirs
    work, _seed, bare = _make_repo(tmp_path)
    _force_network_error(work)
    fake = FakeSystemctl()
    _pending(work, units, state, fake, T1)
    before = (state / rec.RETRY_STATE_FILE_NAME).read_bytes()
    _restore_remote(work, bare)

    monkeypatch.setattr(us, "state_directory", lambda override=None: state)
    monkeypatch.setattr(us, "unit_directory", lambda override=None: units)
    previous = Path.cwd()
    try:
        os.chdir(work)
        result = CliRunner().invoke(
            cli.app, ["update", "check"], prog_name="netlab", color=False
        )
    finally:
        os.chdir(previous)
    assert result.exit_code == 0, result.stdout
    assert "UP TO DATE" in result.stdout
    assert (state / rec.RETRY_STATE_FILE_NAME).read_bytes() == before


def test_cli_scheduled_network_error_records_retry_pending_with_fake_systemd(
    tmp_path: Path,
    dirs: tuple[Path, Path],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    units, state = dirs
    work, _seed, _bare = _make_repo(tmp_path)
    _force_network_error(work)
    _write_config(state, work)
    fake = FakeSystemctl()
    real_run = us._run_systemctl

    def fake_runner(args: Any, **kwargs: Any):
        kwargs.pop("runner", None)
        return real_run(args, runner=fake, **kwargs)

    monkeypatch.setattr(us, "_run_systemctl", fake_runner)
    monkeypatch.setattr(us, "resolve_installed_command", lambda executable=None: "/opt/sentinelx/bin/sentinelx-netlab")
    monkeypatch.setattr(us, "state_directory", lambda override=None: state)
    monkeypatch.setattr(us, "unit_directory", lambda override=None: units)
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
    assert result.exit_code == 1
    assert "NETWORK ERROR" in result.stdout
    assert rec.load_retry_state(state)["state"] == rec.RETRY_PENDING
    assert rec.RETRY_TIMER_UNIT_NAME in fake.enabled_units()

    status_result = CliRunner().invoke(
        cli.app,
        ["update", "schedule", "status"],
        prog_name="netlab",
        color=False,
    )
    assert status_result.exit_code == 0, status_result.stdout
    output = " ".join(status_result.stdout.split())
    assert "Rattrapage réseau" in output
    assert "RETRY_PENDING" in output
    assert "2027-W01" in output or "2026-W53" in output


# ---------------------------------------------------------------------------
# Idempotence of CHECKED_SUCCESS within the same local weekly occurrence
# ---------------------------------------------------------------------------


def _success_result(work: Path) -> ru.UpdateCheckResult:
    result = ru.check_repository(work)
    assert result.status in (
        ru.UpdateStatus.UP_TO_DATE,
        ru.UpdateStatus.UPDATE_AVAILABLE,
        ru.UpdateStatus.LOCAL_AHEAD,
        ru.UpdateStatus.DIVERGED,
    )
    return result


def _handle(
    result: ru.UpdateCheckResult,
    units: Path,
    state: Path,
    fake: FakeSystemctl,
    moment: dt.datetime,
) -> dict:
    return rec.handle_scheduled_result(
        result,
        state_dir=state,
        unit_dir=units,
        runner=fake,
        now=moment,
        executable="/opt/sentinelx/bin/sentinelx-netlab",
    )


def test_checked_success_is_preserved_on_new_successful_invocation(
    tmp_path: Path, dirs: tuple[Path, Path]
) -> None:
    units, state = dirs
    work, _seed, bare = _make_repo(tmp_path)
    fake = FakeSystemctl()
    _write_config(state, work)
    first = _handle(_success_result(work), units, state, fake, T0)
    assert first["state"] == rec.CHECKED_SUCCESS
    assert first["initial_check_result"] == "UP TO DATE"
    state_path = state / rec.RETRY_STATE_FILE_NAME
    before_bytes = state_path.read_bytes()
    before = json.loads(before_bytes)
    assert stat.S_IMODE(state_path.stat().st_mode) == 0o600

    # Same local weekly occurrence, later invocation with another success.
    _remote_commit(tmp_path, bare)
    second = _handle(
        _success_result(work), units, state, fake, T0 + dt.timedelta(hours=2)
    )
    assert second["state"] == rec.CHECKED_SUCCESS
    assert second["occurrence_id"] == before["occurrence_id"]
    assert second["initial_check_at"] == before["initial_check_at"]
    assert second["initial_check_result"] == before["initial_check_result"]
    assert state_path.read_bytes() == before_bytes
    assert stat.S_IMODE(state_path.stat().st_mode) == 0o600
    assert not (units / rec.RETRY_TIMER_UNIT_NAME).exists()
    assert fake.enabled_units() == []


def test_checked_success_is_never_downgraded_by_later_network_error(
    tmp_path: Path, dirs: tuple[Path, Path]
) -> None:
    units, state = dirs
    work, _seed, _bare = _make_repo(tmp_path)
    fake = FakeSystemctl()
    _write_config(state, work)
    first = _handle(_success_result(work), units, state, fake, T0)
    assert first["state"] == rec.CHECKED_SUCCESS
    state_path = state / rec.RETRY_STATE_FILE_NAME
    before_bytes = state_path.read_bytes()
    before = json.loads(before_bytes)

    _force_network_error(work)
    error_result = _network_error_result(work)
    assert error_result.status is ru.UpdateStatus.NETWORK_ERROR
    second = _handle(
        error_result, units, state, fake, T0 + dt.timedelta(hours=1)
    )
    assert second["state"] == rec.CHECKED_SUCCESS
    assert second["occurrence_id"] == before["occurrence_id"]
    assert second["initial_check_at"] == before["initial_check_at"]
    assert second["initial_check_result"] == before["initial_check_result"]
    assert second["attempts"] == 0
    assert second["retry_consumed"] is False
    assert state_path.read_bytes() == before_bytes
    assert not (units / rec.RETRY_TIMER_UNIT_NAME).exists()
    assert not (units / rec.RETRY_SERVICE_UNIT_NAME).exists()
    assert fake.enabled_units() == []

    outcome = rec.run_retry_probe(
        state_dir=state,
        unit_dir=units,
        runner=fake,
        connector=lambda host, port, timeout: True,
        check_fn=_forbidden_check,
        now=T1,
    )
    assert outcome["outcome"] == "no_pending"
    assert rec.load_retry_state(state)["state"] == rec.CHECKED_SUCCESS


def test_multiple_scheduled_invocations_same_occurrence_create_no_duplicate(
    tmp_path: Path, dirs: tuple[Path, Path]
) -> None:
    units, state = dirs
    work, _seed, bare = _make_repo(tmp_path)
    fake = FakeSystemctl()
    _write_config(state, work)
    first = _handle(_success_result(work), units, state, fake, T0)
    assert first["state"] == rec.CHECKED_SUCCESS
    state_path = state / rec.RETRY_STATE_FILE_NAME
    before_bytes = state_path.read_bytes()
    before = json.loads(before_bytes)

    for index in range(4):
        moment = T0 + dt.timedelta(minutes=15 * (index + 1))
        if index % 2 == 0:
            result = _success_result(work)
        else:
            _force_network_error(work)
            result = _network_error_result(work)
            _restore_remote(work, bare)
        current = _handle(result, units, state, fake, moment)
        assert current["state"] == rec.CHECKED_SUCCESS
        assert current["occurrence_id"] == before["occurrence_id"]
        assert state_path.read_bytes() == before_bytes
    assert len(list(state.glob("retry_state.json"))) == 1
    assert json.loads(state_path.read_text(encoding="utf-8"))["attempts"] == 0
    assert not (units / rec.RETRY_TIMER_UNIT_NAME).exists()


def test_new_weekly_occurrence_creates_independent_cycle(
    tmp_path: Path, dirs: tuple[Path, Path]
) -> None:
    units, state = dirs
    work, _seed, bare = _make_repo(tmp_path)
    fake = FakeSystemctl()
    _write_config(state, work)
    week1 = _handle(_success_result(work), units, state, fake, T0)
    assert week1["state"] == rec.CHECKED_SUCCESS
    occ1 = week1["occurrence_id"]

    # Next local weekly occurrence starts an independent cycle.
    _force_network_error(work)
    week2 = _handle(
        _network_error_result(work), units, state, fake, T2
    )
    assert week2["state"] == rec.RETRY_PENDING
    assert week2["occurrence_id"] != occ1
    assert week2["initial_check_at"] == "2027-01-11T07:00:05Z"
    assert week2["initial_check_result"] == "NETWORK ERROR"
    assert (units / rec.RETRY_TIMER_UNIT_NAME).is_file()

    _restore_remote(work, bare)
    calls = {"count": 0}

    def spy_check(**kwargs: Any) -> ru.UpdateCheckResult:
        calls["count"] += 1
        return ru.check_repository(**kwargs)

    outcome = rec.run_retry_probe(
        state_dir=state,
        unit_dir=units,
        runner=fake,
        check_fn=spy_check,
        now=T2 + dt.timedelta(minutes=5),
    )
    assert outcome["outcome"] == "retry_completed"
    assert calls["count"] == 1
    final = rec.load_retry_state(state)
    assert final["occurrence_id"] == week2["occurrence_id"]
    assert final["state"] == rec.RETRY_COMPLETED
    assert final["attempts"] == 1


def test_weekly_occurrence_id_uses_local_timezone_calendar() -> None:
    tz = dt.timezone(dt.timedelta(hours=10))
    # Sunday 13:30 UTC = Sunday 23:30 local -> still previous ISO week.
    assert (
        rec.weekly_occurrence_id(
            dt.datetime(2027, 1, 3, 13, 30, tzinfo=dt.timezone.utc),
            local_tz=tz,
        )
        == "2026-W53"
    )
    # Sunday 23:30 UTC = Monday 09:30 local -> same week as Monday 09:00.
    monday_local = rec.weekly_occurrence_id(
        dt.datetime(2027, 1, 3, 23, 30, tzinfo=dt.timezone.utc),
        local_tz=tz,
    )
    assert monday_local == "2027-W01"
    assert (
        rec.weekly_occurrence_id(
            dt.datetime(2027, 1, 6, 2, 0, tzinfo=dt.timezone.utc),
            local_tz=tz,
        )
        == "2027-W01"
    )
    assert (
        rec.weekly_occurrence_id(
            dt.datetime(2027, 1, 10, 23, 30, tzinfo=dt.timezone.utc),
            local_tz=tz,
        )
        == "2027-W02"
    )


# ---------------------------------------------------------------------------
# Interrupted RETRY_RUNNING recovery without a second attempt
# ---------------------------------------------------------------------------


def _orphan_running_state(
    tmp_path: Path,
    work: Path,
    units: Path,
    state: Path,
    fake: FakeSystemctl,
    moment: dt.datetime = T0,
) -> dict:
    _force_network_error(work)
    pending = _pending(work, units, state, fake, moment)
    running = dict(pending)
    running["state"] = rec.RETRY_RUNNING
    running["retry_consumed"] = True
    running["attempts"] = 1
    running["network_detected_at"] = "2027-01-04T07:05:00Z"
    running["retry_attempt_at"] = "2027-01-04T07:05:00Z"
    rec.save_retry_state(running, state_dir=state, now=T1)
    return running


def test_running_with_lock_held_is_not_normalized(
    tmp_path: Path, dirs: tuple[Path, Path]
) -> None:
    units, state = dirs
    work, _seed, _bare = _make_repo(tmp_path)
    fake = FakeSystemctl()
    _orphan_running_state(tmp_path, work, units, state, fake)
    state_path = state / rec.RETRY_STATE_FILE_NAME
    before_bytes = state_path.read_bytes()

    with rec.retry_lock(state) as acquired:
        assert acquired is True
        outcome = rec.run_retry_probe(
            state_dir=state,
            unit_dir=units,
            runner=fake,
            connector=lambda host, port, timeout: True,
            check_fn=_forbidden_check,
            now=T1 + dt.timedelta(minutes=5),
        )
    assert outcome["outcome"] == "locked"
    assert outcome["retry_state"] == rec.RETRY_RUNNING
    assert state_path.read_bytes() == before_bytes
    saved = json.loads(before_bytes)
    assert saved["state"] == rec.RETRY_RUNNING
    assert saved["retry_consumed"] is True
    assert (units / rec.RETRY_TIMER_UNIT_NAME).is_file()
    assert fake.disabled_units() == []


def test_orphan_running_with_free_lock_is_normalized_to_exhausted(
    tmp_path: Path, dirs: tuple[Path, Path]
) -> None:
    units, state = dirs
    work, _seed, bare = _make_repo(tmp_path)
    fake = FakeSystemctl()
    _orphan_running_state(tmp_path, work, units, state, fake)
    state_path = state / rec.RETRY_STATE_FILE_NAME
    before = json.loads(state_path.read_bytes())
    assert before["state"] == rec.RETRY_RUNNING
    assert before["attempts"] == 1
    _restore_remote(work, bare)

    outcome = rec.run_retry_probe(
        state_dir=state,
        unit_dir=units,
        runner=fake,
        connector=lambda host, port, timeout: True,
        check_fn=_forbidden_check,
        now=T1 + dt.timedelta(minutes=5),
    )
    assert outcome["outcome"] == "interrupted"
    assert outcome["retry_state"] == rec.RETRY_EXHAUSTED
    saved = rec.load_retry_state(state)
    assert saved["state"] == rec.RETRY_EXHAUSTED
    assert saved["retry_consumed"] is True
    assert saved["attempts"] == 1
    assert saved["resolution"] == "RETRY_INTERRUPTED"
    assert saved["interrupted_at"] == "2027-01-04T07:10:00Z"
    assert "interrompue" in saved["interruption_reason"].lower()
    assert saved["last_error"]
    assert stat.S_IMODE(state_path.stat().st_mode) == 0o600
    assert not (units / rec.RETRY_TIMER_UNIT_NAME).exists()
    assert not (units / rec.RETRY_SERVICE_UNIT_NAME).exists()
    assert rec.RETRY_TIMER_UNIT_NAME in fake.disabled_units()


def test_exhausted_after_interruption_never_retries(
    tmp_path: Path, dirs: tuple[Path, Path]
) -> None:
    units, state = dirs
    work, _seed, bare = _make_repo(tmp_path)
    fake = FakeSystemctl()
    _orphan_running_state(tmp_path, work, units, state, fake)
    _restore_remote(work, bare)
    first = rec.run_retry_probe(
        state_dir=state,
        unit_dir=units,
        runner=fake,
        connector=lambda host, port, timeout: True,
        check_fn=_forbidden_check,
        now=T1,
    )
    assert first["outcome"] == "interrupted"
    interrupted = rec.load_retry_state(state)
    assert interrupted["state"] == rec.RETRY_EXHAUSTED
    assert interrupted["resolution"] == "RETRY_INTERRUPTED"

    # Further probes and a same-occurrence weekly failure cannot retry.
    for _ in range(2):
        again = rec.run_retry_probe(
            state_dir=state,
            unit_dir=units,
            runner=fake,
            connector=lambda host, port, timeout: True,
            check_fn=_forbidden_check,
            now=T1 + dt.timedelta(minutes=5),
        )
        assert again["outcome"] == "no_pending"
        assert again["retry_state"] == rec.RETRY_EXHAUSTED

    _force_network_error(work)
    weekly = _handle(
        _network_error_result(work),
        units,
        state,
        fake,
        T0 + dt.timedelta(hours=2),
    )
    assert weekly["state"] == rec.RETRY_EXHAUSTED
    assert weekly["resolution"] == "RETRY_INTERRUPTED"
    assert weekly["interrupted_at"] == interrupted["interrupted_at"]
    assert weekly["attempts"] == 1
    assert not (units / rec.RETRY_TIMER_UNIT_NAME).exists()


def test_interruption_after_consumption_before_git_runs_no_second_attempt(
    tmp_path: Path, dirs: tuple[Path, Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    units, state = dirs
    work, _seed, bare = _make_repo(tmp_path)
    _force_network_error(work)
    fake = FakeSystemctl()
    _pending(work, units, state, fake, T0)
    _restore_remote(work, bare)

    ls_remote_calls: List[List[str]] = []
    original_git = ru._run_git

    def spy_git(cwd: Path, args: Any, **kwargs: Any):
        if args and args[0] == "ls-remote":
            ls_remote_calls.append(list(args))
        return original_git(cwd, args, **kwargs)

    monkeypatch.setattr(ru, "_run_git", spy_git)

    entered = {"count": 0}

    def interrupted_check(**kwargs: Any) -> ru.UpdateCheckResult:
        entered["count"] += 1
        raise KeyboardInterrupt("simulated interruption before Git execution")

    with pytest.raises(KeyboardInterrupt):
        rec.run_retry_probe(
            state_dir=state,
            unit_dir=units,
            runner=fake,
            check_fn=interrupted_check,
            now=T1,
        )

    crashed = rec.load_retry_state(state)
    assert crashed["state"] == rec.RETRY_RUNNING
    assert crashed["retry_consumed"] is True
    assert crashed["attempts"] == 1
    assert crashed["retry_attempt_at"] == "2027-01-04T07:05:00Z"
    assert crashed["retry_result"] is None
    assert ls_remote_calls == []
    assert entered["count"] == 1

    # Next process normalizes the orphan; no Git check is executed again.
    normalized = rec.run_retry_probe(
        state_dir=state,
        unit_dir=units,
        runner=fake,
        connector=lambda host, port, timeout: True,
        check_fn=_forbidden_check,
        now=T1 + dt.timedelta(minutes=5),
    )
    assert normalized["outcome"] == "interrupted"
    saved = rec.load_retry_state(state)
    assert saved["state"] == rec.RETRY_EXHAUSTED
    assert saved["resolution"] == "RETRY_INTERRUPTED"
    assert saved["attempts"] == 1
    assert saved["retry_consumed"] is True
    assert saved["interrupted_at"] == "2027-01-04T07:10:00Z"
    assert ls_remote_calls == []
    assert entered["count"] == 1

    third = rec.run_retry_probe(
        state_dir=state,
        unit_dir=units,
        runner=fake,
        connector=lambda host, port, timeout: True,
        check_fn=_forbidden_check,
        now=T1 + dt.timedelta(minutes=10),
    )
    assert third["outcome"] == "no_pending"
    assert ls_remote_calls == []
    assert entered["count"] == 1


def test_concurrent_normalization_performs_single_transition(
    tmp_path: Path,
    dirs: tuple[Path, Path],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    units, state = dirs
    work, _seed, _bare = _make_repo(tmp_path)
    fake = FakeSystemctl()
    _orphan_running_state(tmp_path, work, units, state, fake)
    real_save = rec.save_retry_state
    saved_states: List[str] = []
    guard = threading.Lock()

    def counting_save(mapping: Any, **kwargs: Any) -> Path:
        with guard:
            saved_states.append(str(mapping.get("state")))
        time.sleep(0.05)
        return real_save(mapping, **kwargs)

    monkeypatch.setattr(rec, "save_retry_state", counting_save)
    barrier = threading.Barrier(2)
    results: dict[str, dict] = {}

    def worker(name: str) -> None:
        barrier.wait(timeout=5.0)
        results[name] = rec.run_retry_probe(
            state_dir=state,
            unit_dir=units,
            runner=fake,
            connector=lambda host, port, timeout: True,
            check_fn=_forbidden_check,
            now=T1,
        )

    threads = [
        threading.Thread(target=worker, args=(name,)) for name in ("a", "b")
    ]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=5.0)

    outcomes = [results[name]["outcome"] for name in ("a", "b")]
    assert outcomes.count("interrupted") == 1
    assert all(outcome in ("interrupted", "locked", "no_pending") for outcome in outcomes)
    assert saved_states == [rec.RETRY_EXHAUSTED]
    saved = rec.load_retry_state(state)
    assert saved["state"] == rec.RETRY_EXHAUSTED
    assert saved["resolution"] == "RETRY_INTERRUPTED"
    assert saved["interrupted_at"] == "2027-01-04T07:05:00Z"
    assert saved["attempts"] == 1
    assert not (units / rec.RETRY_TIMER_UNIT_NAME).exists()
    assert not list(state.glob(f".{rec.RETRY_STATE_FILE_NAME}.*"))


def test_process_restart_after_interruption_no_duplicate_retry(
    tmp_path: Path, dirs: tuple[Path, Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    units, state = dirs
    work, _seed, bare = _make_repo(tmp_path)
    _force_network_error(work)
    fake = FakeSystemctl()
    _pending(work, units, state, fake, T0)
    _restore_remote(work, bare)
    # Persisted state left by a process interrupted after consumption.
    running = dict(rec.load_retry_state(state))
    running["state"] = rec.RETRY_RUNNING
    running["retry_consumed"] = True
    running["attempts"] = 1
    running["retry_attempt_at"] = "2027-01-04T07:05:00Z"
    running["network_detected_at"] = "2027-01-04T07:05:00Z"
    rec.save_retry_state(running, state_dir=state, now=T1)

    ls_remote_calls: List[List[str]] = []
    original_git = ru._run_git

    def spy_git(cwd: Path, args: Any, **kwargs: Any):
        if args and args[0] == "ls-remote":
            ls_remote_calls.append(list(args))
        return original_git(cwd, args, **kwargs)

    monkeypatch.setattr(ru, "_run_git", spy_git)

    # Fresh process instance reads the disk state after restart.
    recovered = rec.run_retry_probe(
        state_dir=state,
        unit_dir=units,
        runner=fake,
        connector=lambda host, port, timeout: True,
        check_fn=_forbidden_check,
        now=T1 + dt.timedelta(minutes=5),
    )
    assert recovered["outcome"] == "interrupted"
    saved_bytes = (state / rec.RETRY_STATE_FILE_NAME).read_bytes()
    for offset in (10, 15, 20):
        again = rec.run_retry_probe(
            state_dir=state,
            unit_dir=units,
            runner=fake,
            connector=lambda host, port, timeout: True,
            check_fn=_forbidden_check,
            now=T1 + dt.timedelta(minutes=offset),
        )
        assert again["outcome"] == "no_pending"
    assert (state / rec.RETRY_STATE_FILE_NAME).read_bytes() == saved_bytes
    assert ls_remote_calls == []
    saved = rec.load_retry_state(state)
    assert saved["state"] == rec.RETRY_EXHAUSTED
    assert saved["resolution"] == "RETRY_INTERRUPTED"
    assert saved["attempts"] == 1
    assert saved["retry_consumed"] is True
