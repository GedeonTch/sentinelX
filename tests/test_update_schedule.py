"""Tests for the weekly read-only repository update check schedule.

All Git repositories, unit directories and state directories are temporary
(under pytest's tmp_path). systemctl is replaced by an isolated fake runner;
no test touches the real user systemd units, the real ``~/.netlab`` directory,
the network or the system crontab.
"""

from __future__ import annotations

import datetime as dt
import json
import os
import stat
import subprocess
import uuid
from pathlib import Path
from typing import Any, List

import pytest
from typer.testing import CliRunner

import cli
from core import repository_updater as ru
from core import storage_paths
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
    _git(path, "config", "user.email", "schedule-test@example.invalid")
    _git(path, "config", "user.name", "Schedule Test")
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

    def __init__(
        self,
        available: bool = True,
        next_elapse: str = "Mon 2027-01-04 09:00:00 CAT",
    ) -> None:
        self.available = available
        self.next_elapse = next_elapse
        self.last_trigger = ""
        self.enabled = False
        self.active = False
        self.calls: List[List[str]] = []

    def __call__(self, command: List[str], **kwargs: Any) -> subprocess.CompletedProcess[str]:
        self.calls.append(list(command))

        def cp(rc: int, out: str = "", err: str = "") -> subprocess.CompletedProcess[str]:
            return subprocess.CompletedProcess(list(command), rc, out, err)

        if not self.available:
            return cp(1, "", "Failed to connect to bus")
        args = list(command)[2:]
        if args[:2] == ["show", "--property=Version"]:
            return cp(0, "Version=255.4\n")
        if args and args[0] == "daemon-reload":
            return cp(0)
        if args and args[0] == "enable":
            self.enabled = True
            self.active = True
            self.last_trigger = "Wed 2026-12-30 09:00:00 CAT"
            return cp(0)
        if args and args[0] == "disable":
            self.enabled = False
            self.active = False
            return cp(0)
        if args and args[0] == "stop":
            self.active = False
            return cp(0)
        if args and args[0] == "show":
            output = (
                f"ActiveState={'active' if self.active else 'inactive'}\n"
                f"UnitFileState={'enabled' if self.enabled else 'disabled'}\n"
                f"NextElapseUSecRealtime={self.next_elapse if self.active else ''}\n"
                f"LastTriggerUSec={self.last_trigger}\n"
            )
            return cp(0, output)
        return cp(0)


def _invoke(*args: str):
    return CliRunner().invoke(cli.app, list(args), prog_name="netlab", color=False)


def _invoke_in(path: Path, *args: str):
    previous = Path.cwd()
    try:
        os.chdir(path)
        return _invoke(*args)
    finally:
        os.chdir(previous)


@pytest.fixture
def dirs(tmp_path: Path) -> tuple[Path, Path]:
    units = tmp_path / "systemd-user"
    state = tmp_path / "state"
    return units, state


@pytest.fixture
def isolated_home(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setattr(storage_paths, "resolve_home", lambda: home)
    return home


# ---------------------------------------------------------------------------
# 1–3. enable / disable / status
# ---------------------------------------------------------------------------


def test_enable_installs_and_enables_weekly_timer(
    tmp_path: Path, dirs: tuple[Path, Path]
) -> None:
    units, state = dirs
    work, _seed, _bare = _make_repo(tmp_path)
    fake = FakeSystemctl()

    status = us.enable_schedule(
        repo_path=work,
        executable="/opt/sentinelx/bin/sentinelx-netlab",
        unit_dir=units,
        state_dir=state,
        runner=fake,
    )

    service = units / us.SERVICE_UNIT_NAME
    timer = units / us.TIMER_UNIT_NAME
    assert service.is_file() and timer.is_file()
    assert stat.S_IMODE(timer.stat().st_mode) == 0o644
    service_text = service.read_text(encoding="utf-8")
    timer_text = timer.read_text(encoding="utf-8")
    assert "ExecStart=/opt/sentinelx/bin/sentinelx-netlab update check --scheduled\n" in service_text
    assert f"WorkingDirectory={work.resolve()}\n" in service_text
    assert "Type=oneshot" in service_text
    assert "OnCalendar=Mon *-*-* 09:00:00" in timer_text
    assert "Persistent=true" in timer_text
    assert "Unit=sentinelx-update-check.service" in timer_text

    assert ["systemctl", "--user", "daemon-reload"] in fake.calls
    assert [
        "systemctl",
        "--user",
        "enable",
        "--now",
        "sentinelx-update-check.timer",
    ] in fake.calls
    assert status.enabled and status.active and status.units_installed
    assert status.unit_files_match is True
    assert status.repository == str(work.resolve())
    assert status.service_command == (
        "/opt/sentinelx/bin/sentinelx-netlab update check --scheduled"
    )
    assert status.next_elapse == "Mon 2027-01-04 09:00:00 CAT"

    config_path = state / us.CONFIG_FILE_NAME
    assert config_path.is_file()
    assert stat.S_IMODE(config_path.stat().st_mode) == 0o600
    assert stat.S_IMODE(state.stat().st_mode) == 0o700
    config = json.loads(config_path.read_text(encoding="utf-8"))
    assert config["repository"] == str(work.resolve())
    assert config["calendar"] == "Mon *-*-* 09:00:00"
    assert config["fallback_calendar"] == "Mon *-*-* 22:00:00"
    assert config["persistent"] is True


def test_disable_removes_units_and_keeps_history(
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
    result = ru.check_repository(work)
    us.record_scheduled_check(result, state_dir=state)
    state_before = (state / us.STATE_FILE_NAME).read_bytes()

    status = us.disable_schedule(unit_dir=units, state_dir=state, runner=fake)

    assert not (units / us.SERVICE_UNIT_NAME).exists()
    assert not (units / us.TIMER_UNIT_NAME).exists()
    assert [
        "systemctl",
        "--user",
        "disable",
        "--now",
        "sentinelx-update-check.timer",
    ] in fake.calls
    assert (state / us.STATE_FILE_NAME).read_bytes() == state_before
    assert (state / us.CONFIG_FILE_NAME).is_file()
    assert not status.enabled and not status.active and not status.units_installed
    assert status.last_success is not None
    assert status.last_success["status"] == "UP TO DATE"


def test_status_reports_timer_and_last_result(
    tmp_path: Path,
    dirs: tuple[Path, Path],
    isolated_home: Path,
    monkeypatch: pytest.MonkeyPatch,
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
    _remote_commit(tmp_path, bare)
    us.record_scheduled_check(
        ru.check_repository(work),
        state_dir=state,
        checked_at=dt.datetime(2027, 1, 4, 9, 0, 5, tzinfo=dt.timezone.utc),
    )

    real_run = us._run_systemctl
    monkeypatch.setattr(us, "unit_directory", lambda override=None: units)
    monkeypatch.setattr(us, "state_directory", lambda override=None: state)
    def fake_runner(args, **kw):
        kw.pop("runner", None)
        return real_run(args, runner=fake, **kw)

    monkeypatch.setattr(us, "_run_systemctl", fake_runner)
    monkeypatch.setattr(
        us, "resolve_installed_command", lambda executable=None: "/opt/sentinelx/bin/sentinelx-netlab"
    )

    result = _invoke("update", "schedule", "status")
    assert result.exit_code == 0, result.stdout
    output = result.stdout
    assert "Vérification hebdomadaire" in output
    assert "Weekly" in output and "Monday 09:00" in output
    assert "Monday 22:00" in output
    assert "Mon *-*-* 09:00:00" in output
    assert "Mon *-*-* 22:00:00" in output
    assert "Secours conditionnel" in output
    assert "Semaine en cours" in output
    assert "Persistent=true" in output
    assert "Mon 2027-01-04 09:00:00 CAT" in output
    assert "2027-01-04T09:00:05Z — UPDATE AVAILABLE" in output
    assert str(work.resolve()) in output
    normalized = " ".join(output.split())
    assert "sentinelx-netlab update check --scheduled" in normalized
    assert "aucun fetch" in normalized


def test_cli_schedule_enable_and_disable(
    tmp_path: Path,
    dirs: tuple[Path, Path],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    units, state = dirs
    work, _seed, _bare = _make_repo(tmp_path)
    fake = FakeSystemctl()
    real_run = us._run_systemctl
    monkeypatch.setattr(us, "unit_directory", lambda override=None: units)
    monkeypatch.setattr(us, "state_directory", lambda override=None: state)
    def fake_runner(args, **kw):
        kw.pop("runner", None)
        return real_run(args, runner=fake, **kw)

    monkeypatch.setattr(us, "_run_systemctl", fake_runner)
    monkeypatch.setattr(
        us, "resolve_installed_command", lambda executable=None: "/opt/sentinelx/bin/sentinelx-netlab"
    )

    enabled = _invoke_in(work, "update", "schedule", "enable")
    assert enabled.exit_code == 0, enabled.stdout
    assert "Timer activé" in enabled.stdout
    assert (units / us.TIMER_UNIT_NAME).is_file()

    disabled = _invoke("update", "schedule", "disable")
    assert disabled.exit_code == 0, disabled.stdout
    assert not (units / us.TIMER_UNIT_NAME).exists()
    assert not (units / us.SERVICE_UNIT_NAME).exists()
    assert fake.enabled is False


# ---------------------------------------------------------------------------
# 4–7. weekly frequency, no daily schedule, next occurrence, catch-up
# ---------------------------------------------------------------------------


def test_timer_frequency_is_exactly_weekly() -> None:
    text = us.render_timer_unit()
    calendar_lines = [
        line for line in text.splitlines() if line.startswith("OnCalendar=")
    ]
    assert calendar_lines == [
        "OnCalendar=Mon *-*-* 09:00:00",
        "OnCalendar=Mon *-*-* 22:00:00",
    ]


def test_no_daily_or_higher_frequency_programming() -> None:
    timer = us.render_timer_unit()
    service = us.render_service_unit(
        "/opt/sentinelx/bin/sentinelx-netlab", Path("/tmp/repo")
    )
    assert "Daily" not in timer
    assert "Hourly" not in timer
    assert "Minutely" not in timer
    assert "OnUnitActiveSec" not in timer
    assert "OnActiveSec" not in timer
    assert "OnBootSec" not in timer
    assert "OnStartupSec" not in timer
    for line in timer.splitlines():
        if line.startswith("OnCalendar="):
            assert line.startswith("OnCalendar=Mon ")
    assert "Type=oneshot" in service
    assert "Restart=" not in service


def test_next_occurrence_is_next_monday_0900() -> None:
    wednesday = dt.datetime(2026, 12, 30, 8, 15)
    assert us.next_occurrence(wednesday) == dt.datetime(2027, 1, 4, 9, 0)
    monday_before = dt.datetime(2027, 1, 4, 8, 59)
    assert us.next_occurrence(monday_before) == dt.datetime(2027, 1, 4, 9, 0)
    monday_exact = dt.datetime(2027, 1, 4, 9, 0)
    assert us.next_occurrence(monday_exact) == dt.datetime(2027, 1, 11, 9, 0)
    sunday_night = dt.datetime(2027, 1, 3, 23, 30)
    assert us.next_occurrence(sunday_night) == dt.datetime(2027, 1, 4, 9, 0)
    assert us.next_fallback_occurrence(monday_before) == dt.datetime(
        2027, 1, 4, 22, 0
    )
    assert us.next_fallback_occurrence(dt.datetime(2027, 1, 4, 22, 0)) == dt.datetime(
        2027, 1, 11, 22, 0
    )
    assert us.FALLBACK_ON_CALENDAR == "Mon *-*-* 22:00:00"


def test_status_exposes_systemd_next_elapse(
    tmp_path: Path, dirs: tuple[Path, Path]
) -> None:
    units, state = dirs
    work, _seed, _bare = _make_repo(tmp_path)
    fake = FakeSystemctl(next_elapse="Mon 2027-01-11 09:00:00 CAT")
    us.enable_schedule(
        repo_path=work,
        executable="/opt/sentinelx/bin/sentinelx-netlab",
        unit_dir=units,
        state_dir=state,
        runner=fake,
    )
    status = us.get_schedule_status(
        unit_dir=units,
        state_dir=state,
        runner=fake,
        executable="/opt/sentinelx/bin/sentinelx-netlab",
    )
    assert status.next_elapse == "Mon 2027-01-11 09:00:00 CAT"
    assert status.calendar == "Mon *-*-* 09:00:00"


def test_persistent_true_enables_catch_up_without_daily_checks() -> None:
    timer = us.render_timer_unit()
    assert "Persistent=true" in timer
    assert "Persistent=false" not in timer
    assert timer.count("OnCalendar=") == 2
    assert "Mon *-*-* 09:00:00" in timer
    assert "Mon *-*-* 22:00:00" in timer


# ---------------------------------------------------------------------------
# 8–12. scheduled check is read-only, safe and keeps history
# ---------------------------------------------------------------------------


def _patch_check_state_home(
    monkeypatch: pytest.MonkeyPatch, isolated_home: Path
) -> Path:
    state_dir = isolated_home / ".netlab" / "update_check"
    return state_dir


def test_scheduled_check_never_runs_fetch_or_apply(
    tmp_path: Path,
    isolated_home: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    work, _seed, bare = _make_repo(tmp_path)
    _remote_commit(tmp_path, bare)
    commands: List[List[str]] = []
    original = ru._run_git

    def spy(cwd: Path, args: Any, **kwargs: Any):
        commands.append(list(args))
        return original(cwd, args, **kwargs)

    def forbidden(*args: Any, **kwargs: Any):
        raise AssertionError("scheduled check must never fetch or apply")

    monkeypatch.setattr(ru, "_run_git", spy)
    monkeypatch.setattr(ru, "fetch_repository", forbidden)
    monkeypatch.setattr(ru, "apply_repository", forbidden)
    state_dir = _patch_check_state_home(monkeypatch, isolated_home)

    result = _invoke_in(work, "update", "check", "--scheduled")
    assert result.exit_code == 0, result.stdout
    assert "UPDATE AVAILABLE" in result.stdout

    flattened = [" ".join(cmd) for cmd in commands]
    subcommands = [cmd[0] for cmd in commands if cmd]
    assert any(cmd.startswith("ls-remote") for cmd in flattened)
    for forbidden_token in (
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
    ):
        assert forbidden_token not in subcommands, flattened

    state = json.loads((state_dir / us.STATE_FILE_NAME).read_text(encoding="utf-8"))
    assert state["last_attempt"]["status"] == "UPDATE AVAILABLE"
    assert state["last_attempt"]["success"] is True
    assert state["last_success"]["status"] == "UPDATE AVAILABLE"


def test_scheduled_check_never_modifies_repository(
    tmp_path: Path,
    isolated_home: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    work, _seed, bare = _make_repo(tmp_path)
    remote_sha = _remote_commit(tmp_path, bare)
    head_before = _git(work, "rev-parse", "HEAD").stdout.strip()
    tracked_before = (work / "tracked.txt").read_bytes()
    status_before = _git(work, "status", "--porcelain").stdout
    forbidden_called = {"apply": False}

    def forbidden_apply(*args: Any, **kwargs: Any):
        forbidden_called["apply"] = True
        raise AssertionError("apply must never run during scheduled check")

    monkeypatch.setattr(ru, "apply_repository", forbidden_apply)
    state_dir = _patch_check_state_home(monkeypatch, isolated_home)

    result = _invoke_in(work, "update", "check", "--scheduled")
    assert result.exit_code == 0, result.stdout
    assert forbidden_called["apply"] is False
    assert _git(work, "rev-parse", "HEAD").stdout.strip() == head_before
    assert _git(work, "rev-parse", "refs/remotes/origin/main").stdout.strip() == head_before
    assert (work / "tracked.txt").read_bytes() == tracked_before
    assert not (work / "remote.txt").exists()
    assert _git(work, "status", "--porcelain").stdout == status_before
    state = json.loads((state_dir / us.STATE_FILE_NAME).read_text(encoding="utf-8"))
    assert state["last_attempt"]["remote_sha"] == remote_sha
    assert state["last_attempt"]["status"] == "UPDATE AVAILABLE"


def test_scheduled_network_error_has_no_credentials_in_logs_or_state(
    tmp_path: Path,
    isolated_home: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    work, _seed, _bare = _make_repo(tmp_path)
    _git(
        work,
        "remote",
        "set-url",
        "origin",
        "https://user:SECRETTOKEN123@127.0.0.1:1/repo.git",
    )
    state_dir = _patch_check_state_home(monkeypatch, isolated_home)

    result = _invoke_in(work, "update", "check", "--scheduled")
    assert result.exit_code == 1
    assert "NETWORK ERROR" in result.stdout
    assert "SECRETTOKEN123" not in result.stdout
    assert "https://user:" not in result.stdout
    raw_state = (state_dir / us.STATE_FILE_NAME).read_text(encoding="utf-8")
    assert "SECRETTOKEN123" not in raw_state
    assert "https://user:" not in raw_state
    state = json.loads(raw_state)
    assert state["last_attempt"]["status"] == "NETWORK ERROR"
    assert state["last_attempt"]["success"] is False
    assert "last_success" not in state
    assert state["last_failure"]["status"] == "NETWORK ERROR"


def test_unreachable_remote_is_recorded_as_network_error(
    tmp_path: Path,
    isolated_home: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    work, _seed, _bare = _make_repo(tmp_path)
    _git(work, "remote", "set-url", "origin", str(tmp_path / "missing.git"))
    state_dir = _patch_check_state_home(monkeypatch, isolated_home)

    result = _invoke_in(work, "update", "check", "--scheduled")
    assert result.exit_code == 1
    assert "NETWORK ERROR" in result.stdout
    state = json.loads((state_dir / us.STATE_FILE_NAME).read_text(encoding="utf-8"))
    assert state["last_attempt"]["status"] == "NETWORK ERROR"
    assert state["last_attempt"]["checked_at"].endswith("Z")


def test_network_error_preserves_last_known_result(
    tmp_path: Path,
    isolated_home: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    work, _seed, _bare = _make_repo(tmp_path)
    state_dir = _patch_check_state_home(monkeypatch, isolated_home)

    monkeypatch.setattr(
        us,
        "_utc_now",
        lambda: dt.datetime(2027, 1, 4, 7, 0, 5, tzinfo=dt.timezone.utc),
    )
    first = _invoke_in(work, "update", "check", "--scheduled")
    assert first.exit_code == 0, first.stdout
    state_after_first = json.loads(
        (state_dir / us.STATE_FILE_NAME).read_text(encoding="utf-8")
    )
    last_success = state_after_first["last_success"]

    # A new local ISO week has no completion yet: the scheduled check runs.
    monkeypatch.setattr(
        us,
        "_utc_now",
        lambda: dt.datetime(2027, 1, 11, 7, 0, 5, tzinfo=dt.timezone.utc),
    )
    _git(work, "remote", "set-url", "origin", str(tmp_path / "missing.git"))
    second = _invoke_in(work, "update", "check", "--scheduled")
    assert second.exit_code == 1
    assert "NETWORK ERROR" in second.stdout

    state = json.loads((state_dir / us.STATE_FILE_NAME).read_text(encoding="utf-8"))
    assert state["last_attempt"]["status"] == "NETWORK ERROR"
    assert state["last_attempt"]["success"] is False
    assert state["last_success"] == last_success
    assert state["last_failure"]["status"] == "NETWORK ERROR"

    status = us.get_schedule_status(state_dir=state_dir, runner=FakeSystemctl())
    assert status.last_attempt is not None
    assert status.last_attempt["status"] == "NETWORK ERROR"
    assert status.last_success is not None
    assert status.last_success["checked_at"] == last_success["checked_at"]
    assert status.last_success["status"] == last_success["status"]


def test_scheduled_check_in_non_git_directory_records_unknown_failure(
    tmp_path: Path,
    isolated_home: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    plain = tmp_path / "not-a-repo"
    plain.mkdir()
    state_dir = _patch_check_state_home(monkeypatch, isolated_home)

    result = _invoke_in(plain, "update", "check", "--scheduled")
    assert result.exit_code == 1
    state = json.loads((state_dir / us.STATE_FILE_NAME).read_text(encoding="utf-8"))
    assert state["last_attempt"]["status"] == "UNKNOWN"
    assert state["last_attempt"]["success"] is False
    assert state["last_failure"]["status"] == "UNKNOWN"


# ---------------------------------------------------------------------------
# 13. no check at SentinelX startup / help / manual check
# ---------------------------------------------------------------------------


def test_no_automatic_check_on_startup_help_or_manual_check(
    tmp_path: Path,
    isolated_home: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    work, _seed, _bare = _make_repo(tmp_path)
    state_dir = isolated_home / ".netlab" / "update_check"

    def forbidden(*args: Any, **kwargs: Any):
        raise AssertionError("no Git command during startup/help")

    monkeypatch.setattr(ru, "_run_git", forbidden)

    assert _invoke("--help").exit_code == 0
    assert _invoke("update", "--help").exit_code == 0
    assert _invoke("update", "check", "--help").exit_code == 0
    assert _invoke("update", "schedule", "--help").exit_code == 0
    assert not state_dir.exists()

    # A manual check never writes the scheduled state either.
    monkeypatch.undo()
    monkeypatch.setattr(storage_paths, "resolve_home", lambda: isolated_home)
    manual = _invoke_in(work, "update", "check")
    assert manual.exit_code == 0, manual.stdout
    assert not state_dir.exists()


# ---------------------------------------------------------------------------
# 14–15. no root, no sudo, complete disable, systemd unavailable, no overwrite
# ---------------------------------------------------------------------------


def test_enable_works_without_root_and_never_calls_sudo(
    tmp_path: Path, dirs: tuple[Path, Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    units, state = dirs
    work, _seed, _bare = _make_repo(tmp_path)
    fake = FakeSystemctl()
    monkeypatch.setattr(storage_paths, "is_effective_root", lambda: False)

    status = us.enable_schedule(
        repo_path=work,
        executable="/opt/sentinelx/bin/sentinelx-netlab",
        unit_dir=units,
        state_dir=state,
        runner=fake,
    )
    assert status.enabled and status.active
    assert all(call[:2] == ["systemctl", "--user"] for call in fake.calls)
    assert all("sudo" not in " ".join(call) for call in fake.calls)
    for path in (
        units / us.SERVICE_UNIT_NAME,
        units / us.TIMER_UNIT_NAME,
        state / us.CONFIG_FILE_NAME,
    ):
        assert "sudo" not in path.read_text(encoding="utf-8").lower()
    assert stat.S_IMODE(state.stat().st_mode) == 0o700
    assert stat.S_IMODE((state / us.CONFIG_FILE_NAME).stat().st_mode) == 0o600


def test_refuses_root_operation(tmp_path: Path, dirs: tuple[Path, Path], monkeypatch: pytest.MonkeyPatch) -> None:
    units, state = dirs
    work, _seed, _bare = _make_repo(tmp_path)
    monkeypatch.setattr(storage_paths, "is_effective_root", lambda: True)
    fake = FakeSystemctl()
    with pytest.raises(us.UpdateScheduleError):
        us.enable_schedule(
            repo_path=work,
            executable="/opt/sentinelx/bin/sentinelx-netlab",
            unit_dir=units,
            state_dir=state,
            runner=fake,
        )
    assert not units.exists()
    assert not state.exists()
    assert fake.calls == []


def test_disable_twice_and_reenable_is_complete(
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
    first = us.disable_schedule(unit_dir=units, state_dir=state, runner=fake)
    assert not first.enabled and not first.units_installed
    second = us.disable_schedule(unit_dir=units, state_dir=state, runner=fake)
    assert not second.enabled and not second.units_installed
    assert not (units / us.TIMER_UNIT_NAME).exists()
    assert not (units / us.SERVICE_UNIT_NAME).exists()

    reenabled = us.enable_schedule(
        repo_path=work,
        executable="/opt/sentinelx/bin/sentinelx-netlab",
        unit_dir=units,
        state_dir=state,
        runner=fake,
    )
    assert reenabled.enabled and reenabled.active


def test_systemd_unavailable_refuses_without_cron_fallback(
    tmp_path: Path, dirs: tuple[Path, Path]
) -> None:
    units, state = dirs
    work, _seed, _bare = _make_repo(tmp_path)
    fake = FakeSystemctl(available=False)

    with pytest.raises(us.UpdateScheduleError) as excinfo:
        us.enable_schedule(
            repo_path=work,
            executable="/opt/sentinelx/bin/sentinelx-netlab",
            unit_dir=units,
            state_dir=state,
            runner=fake,
        )
    assert "systemd --user" in str(excinfo.value)
    assert not units.exists()
    assert not state.exists()
    assert all(call[:2] == ["systemctl", "--user"] for call in fake.calls)
    status = us.get_schedule_status(unit_dir=units, state_dir=state, runner=fake)
    assert status.systemd_available is False
    assert status.enabled is False


def test_enable_refuses_to_overwrite_existing_different_unit(
    tmp_path: Path, dirs: tuple[Path, Path]
) -> None:
    units, state = dirs
    units.mkdir()
    work, _seed, _bare = _make_repo(tmp_path)
    timer = units / us.TIMER_UNIT_NAME
    custom = "[Timer]\nOnCalendar=Mon *-*-* 09:00:00\n# configuration existante\n"
    timer.write_text(custom, encoding="utf-8")
    fake = FakeSystemctl()

    with pytest.raises(us.UpdateScheduleError):
        us.enable_schedule(
            repo_path=work,
            executable="/opt/sentinelx/bin/sentinelx-netlab",
            unit_dir=units,
            state_dir=state,
            runner=fake,
        )
    assert timer.read_text(encoding="utf-8") == custom
    assert not (units / us.SERVICE_UNIT_NAME).exists()
    assert not state.exists()
    assert all("enable" not in call for call in fake.calls)


def test_service_only_runs_read_only_check_and_explicit_selection(
    tmp_path: Path,
) -> None:
    work, _seed, _bare = _make_repo(tmp_path)
    service = us.render_service_unit(
        "/opt/sentinelx/bin/sentinelx-netlab",
        work,
        remote="origin",
        branch="main",
    )
    exec_line = [
        line for line in service.splitlines() if line.startswith("ExecStart=")
    ]
    assert exec_line == [
        "ExecStart=/opt/sentinelx/bin/sentinelx-netlab update check --scheduled "
        "--remote origin --branch main"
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


def test_manual_check_keeps_working_with_schedule_status_available(
    tmp_path: Path, dirs: tuple[Path, Path]
) -> None:
    units, state = dirs
    work, _seed, bare = _make_repo(tmp_path)
    remote_sha = _remote_commit(tmp_path, bare)
    result = _invoke_in(work, "update", "check")
    assert result.exit_code == 0, result.stdout
    assert "UPDATE AVAILABLE" in result.stdout
    assert remote_sha in result.stdout
    assert not state.exists()
