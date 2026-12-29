"""Tests for SENTINELX-REPOSITORY-UPDATE-CHECKER-01.

All Git repositories are temporary local repositories with bare remotes under
pytest's tmp_path. No test touches the user's real workspace or network.
"""

from __future__ import annotations

import subprocess
import uuid
from pathlib import Path
from typing import List, Optional

import pytest
from typer.testing import CliRunner

import cli
from core import repository_updater as ru


def _git(
    cwd: Path,
    *args: str,
    check: bool = True,
) -> subprocess.CompletedProcess[str]:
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
    _git(path, "config", "user.email", "checker-test@example.invalid")
    _git(path, "config", "user.name", "Checker Test")
    _git(path, "config", "commit.gpgsign", "false")


class LocalRepo:
    """Temporary bare remote plus cloned working repository."""

    def __init__(self, tmp_path: Path, branch: str = "main") -> None:
        self.tmp_path = tmp_path
        self.branch = branch
        self.bare = tmp_path / "remote.git"
        _git(tmp_path, "init", "--bare", "--initial-branch", branch, str(self.bare))

        seed = tmp_path / "seed"
        _git(tmp_path, "init", "--initial-branch", branch, str(seed))
        _configure(seed)
        (seed / "tracked.txt").write_text("initial\n", encoding="utf-8")
        _git(seed, "add", "tracked.txt")
        _git(seed, "commit", "-m", "initial commit")
        _git(seed, "remote", "add", "origin", str(self.bare))
        _git(seed, "push", "-u", "origin", branch)

        self.work = tmp_path / "work"
        _git(tmp_path, "clone", str(self.bare), str(self.work))
        _configure(self.work)
        self.seed = seed

    def head(self) -> str:
        return _git(self.work, "rev-parse", "HEAD").stdout.strip()

    def remote_tracking(self) -> str:
        return _git(
            self.work, "rev-parse", f"refs/remotes/origin/{self.branch}"
        ).stdout.strip()

    def commit_local(self, name: str, content: str, message: str = "local commit") -> str:
        (self.work / name).write_text(content, encoding="utf-8")
        _git(self.work, "add", name)
        _git(self.work, "commit", "-m", message)
        return self.head()

    def commit_remote(
        self,
        name: str = "remote.txt",
        content: str = "remote change\n",
        message: str = "remote commit",
    ) -> str:
        clone = self.tmp_path / f"pusher-{uuid.uuid4().hex[:8]}"
        _git(self.tmp_path, "clone", str(self.bare), str(clone))
        _configure(clone)
        _git(clone, "checkout", self.branch)
        (clone / name).write_text(content, encoding="utf-8")
        _git(clone, "add", name)
        _git(clone, "commit", "-m", message)
        _git(clone, "push", "origin", self.branch)
        return _git(clone, "rev-parse", "HEAD").stdout.strip()


@pytest.fixture
def repo(tmp_path: Path) -> LocalRepo:
    return LocalRepo(tmp_path)


def _invoke(*args: str):
    return CliRunner().invoke(cli.app, list(args), prog_name="netlab", color=False)


def _invoke_in(path: Path, *args: str):
    import os

    previous = Path.cwd()
    try:
        os.chdir(path)
        return _invoke(*args)
    finally:
        os.chdir(previous)


# ---------------------------------------------------------------------------
# check statuses (1–8)
# ---------------------------------------------------------------------------


def test_check_up_to_date(repo: LocalRepo) -> None:
    result = ru.check_repository(repo.work)
    assert result.status is ru.UpdateStatus.UP_TO_DATE
    assert result.repository == str(repo.work.resolve())
    assert result.local_branch == "main"
    assert result.remote == "origin"
    assert result.remote_branch == "main"
    assert result.tracking_ref == "refs/remotes/origin/main"
    assert result.local_sha == result.remote_sha == repo.head()
    assert "Aucune action" in result.action


def test_check_update_available_when_remote_has_new_commit(repo: LocalRepo) -> None:
    old_local = repo.head()
    new_remote = repo.commit_remote()
    result = ru.check_repository(repo.work)
    assert result.status is ru.UpdateStatus.UPDATE_AVAILABLE
    assert result.local_sha == old_local
    assert result.remote_sha == new_remote
    assert result.remote_sha != result.local_sha
    assert "fetch" in result.message.lower()
    assert "pas déclarée directement applicable" in result.message
    # check must not fetch the new object or update the tracking ref.
    assert _git(repo.work, "cat-file", "-e", f"{new_remote}^{{commit}}", check=False).returncode != 0
    assert repo.remote_tracking() == old_local


def test_check_local_ahead(repo: LocalRepo) -> None:
    local_new = repo.commit_local("local.txt", "local only\n")
    result = ru.check_repository(repo.work)
    assert result.status is ru.UpdateStatus.LOCAL_AHEAD
    assert result.local_sha == local_new
    assert result.remote_sha != local_new
    assert "avance" in result.message


def test_check_diverged_after_fetch(repo: LocalRepo) -> None:
    repo.commit_local("local.txt", "local branch\n")
    remote_new = repo.commit_remote("remote.txt", "remote branch\n")
    fetched = ru.fetch_repository(repo.work)
    assert fetched.ok is True
    assert fetched.status is ru.UpdateStatus.DIVERGED
    result = ru.check_repository(repo.work)
    assert result.status is ru.UpdateStatus.DIVERGED
    assert result.remote_sha == remote_new
    assert "DIVERGED — Automatic update refused" in result.message


def test_check_no_upstream_and_explicit_selection(repo: LocalRepo) -> None:
    _git(repo.work, "checkout", "-b", "local-only")
    result = ru.check_repository(repo.work)
    assert result.status is ru.UpdateStatus.NO_UPSTREAM
    assert result.remote is None
    assert "--remote" in result.action and "--branch" in result.action

    explicit = ru.check_repository(repo.work, remote="origin", branch=repo.branch)
    assert explicit.status is ru.UpdateStatus.UP_TO_DATE
    assert explicit.remote == "origin"
    assert explicit.remote_branch == repo.branch


def test_check_remote_unreachable(tmp_path: Path, repo: LocalRepo) -> None:
    missing = tmp_path / "does-not-exist.git"
    _git(repo.work, "remote", "set-url", "origin", str(missing))
    result = ru.check_repository(repo.work)
    assert result.status is ru.UpdateStatus.NETWORK_ERROR
    assert result.remote_sha is None
    assert "Remote inaccessible" in result.message


def test_check_remote_branch_missing(repo: LocalRepo) -> None:
    result = ru.check_repository(repo.work, remote="origin", branch="missing-branch")
    assert result.status is ru.UpdateStatus.UNKNOWN
    assert result.remote_sha is None
    assert "introuvable" in result.message
    assert "--branch" in result.action


def test_fetch_remote_branch_missing_refuses_explicitly(repo: LocalRepo) -> None:
    result = ru.fetch_repository(repo.work, remote="origin", branch="missing-branch")
    assert result.ok is False
    assert result.status is ru.UpdateStatus.UNKNOWN
    assert "introuvable" in result.message
    assert repo.head() == repo.remote_tracking()


def test_check_detached_head_refuses_and_does_not_switch_branch(repo: LocalRepo) -> None:
    _git(repo.work, "checkout", "--detach", "HEAD")
    detached_sha = repo.head()
    result = ru.check_repository(repo.work)
    assert result.status is ru.UpdateStatus.UNKNOWN
    assert result.detached is True
    assert result.local_branch is None
    assert result.local_sha == detached_sha
    assert "détachée" in result.message
    assert repo.head() == detached_sha
    assert ru.fetch_repository(repo.work).ok is False
    assert ru.apply_repository(repo.work).applied is False


# ---------------------------------------------------------------------------
# fetch (9–10)
# ---------------------------------------------------------------------------


def test_fetch_updates_tracking_ref_only(repo: LocalRepo) -> None:
    old_head = repo.head()
    new_remote = repo.commit_remote("remote-added.txt", "remote data\n")
    assert repo.remote_tracking() == old_head

    result = ru.fetch_repository(repo.work)
    assert result.ok is True
    assert result.fetched_sha == new_remote
    assert result.local_sha == old_head
    assert result.status is ru.UpdateStatus.UPDATE_AVAILABLE
    assert result.tracking_ref == "refs/remotes/origin/main"
    assert repo.remote_tracking() == new_remote
    # Local HEAD and workspace are untouched.
    assert repo.head() == old_head
    assert not (repo.work / "remote-added.txt").exists()
    assert (repo.work / "tracked.txt").read_text(encoding="utf-8") == "initial\n"
    assert _git(repo.work, "status", "--porcelain").stdout == ""


def test_check_never_executes_fetch(repo: LocalRepo, monkeypatch: pytest.MonkeyPatch) -> None:
    repo.commit_remote()
    calls: List[List[str]] = []
    original = ru._run_git

    def spy(working_directory: Path, args, *, timeout: float = ru.LOCAL_TIMEOUT_SECONDS):
        calls.append(list(args))
        return original(working_directory, args, timeout=timeout)

    monkeypatch.setattr(ru, "_run_git", spy)
    result = ru.check_repository(repo.work)
    assert result.status is ru.UpdateStatus.UPDATE_AVAILABLE
    subcommands = [args[0] for args in calls]
    assert "ls-remote" in subcommands
    assert "fetch" not in subcommands
    assert "pull" not in subcommands
    assert "merge" not in subcommands


def test_fetch_never_runs_merge_rebase_or_checkout(
    repo: LocalRepo, monkeypatch: pytest.MonkeyPatch
) -> None:
    repo.commit_remote()
    calls: List[List[str]] = []
    original = ru._run_git

    def spy(working_directory: Path, args, *, timeout: float = ru.LOCAL_TIMEOUT_SECONDS):
        calls.append(list(args))
        return original(working_directory, args, timeout=timeout)

    monkeypatch.setattr(ru, "_run_git", spy)
    result = ru.fetch_repository(repo.work)
    assert result.ok is True
    subcommands = [args[0] for args in calls]
    assert "fetch" in subcommands
    for forbidden in ("merge", "rebase", "checkout", "reset", "stash", "clean", "pull"):
        assert forbidden not in subcommands


# ---------------------------------------------------------------------------
# apply success and preconditions (11–17)
# ---------------------------------------------------------------------------


def test_apply_fast_forward_success_preserves_untracked_file(repo: LocalRepo) -> None:
    old_head = repo.head()
    new_remote = repo.commit_remote("remote-added.txt", "remote data\n")
    (repo.work / "notes-user.txt").write_text("keep me\n", encoding="utf-8")
    assert ru.fetch_repository(repo.work).ok is True

    result = ru.apply_repository(repo.work)
    assert result.applied is True
    assert result.old_sha == old_head
    assert result.new_sha == new_remote
    assert result.status is ru.UpdateStatus.UP_TO_DATE
    assert repo.head() == new_remote
    assert (repo.work / "remote-added.txt").read_text(encoding="utf-8") == "remote data\n"
    assert (repo.work / "notes-user.txt").read_text(encoding="utf-8") == "keep me\n"
    # Fast-forward: one parent only, no merge commit created.
    parents = _git(repo.work, "rev-list", "--parents", "-n", "1", "HEAD").stdout.split()
    assert len(parents) == 2


def test_apply_refuses_staged_changes(repo: LocalRepo) -> None:
    repo.commit_remote()
    assert ru.fetch_repository(repo.work).ok is True
    old_head = repo.head()
    (repo.work / "tracked.txt").write_text("staged local change\n", encoding="utf-8")
    _git(repo.work, "add", "tracked.txt")

    result = ru.apply_repository(repo.work)
    assert result.applied is False
    assert "staged ou unstaged" in result.reason
    assert "tracked.txt" in result.blocked_files
    assert repo.head() == old_head
    assert (repo.work / "tracked.txt").read_text(encoding="utf-8") == "staged local change\n"
    assert "M  tracked.txt" in _git(repo.work, "status", "--porcelain").stdout


def test_apply_refuses_unstaged_changes(repo: LocalRepo) -> None:
    repo.commit_remote()
    assert ru.fetch_repository(repo.work).ok is True
    old_head = repo.head()
    (repo.work / "tracked.txt").write_text("unstaged local change\n", encoding="utf-8")

    result = ru.apply_repository(repo.work)
    assert result.applied is False
    assert "tracked.txt" in result.blocked_files
    assert repo.head() == old_head
    assert (repo.work / "tracked.txt").read_text(encoding="utf-8") == "unstaged local change\n"
    assert " M tracked.txt" in _git(repo.work, "status", "--porcelain").stdout


def test_apply_refuses_diverged_histories(repo: LocalRepo) -> None:
    local_new = repo.commit_local("local.txt", "local change\n")
    repo.commit_remote("remote.txt", "remote change\n")
    assert ru.fetch_repository(repo.work).ok is True

    result = ru.apply_repository(repo.work)
    assert result.applied is False
    assert result.status is ru.UpdateStatus.DIVERGED
    assert result.reason.startswith("DIVERGED — Automatic update refused")
    assert repo.head() == local_new
    assert (repo.work / "local.txt").read_text(encoding="utf-8") == "local change\n"
    assert _git(repo.work, "status", "--porcelain").stdout == ""


def test_apply_refuses_when_local_ahead(repo: LocalRepo) -> None:
    local_new = repo.commit_local("local.txt", "local only\n")
    result = ru.apply_repository(repo.work)
    assert result.applied is False
    assert result.status is ru.UpdateStatus.LOCAL_AHEAD
    assert repo.head() == local_new
    assert (repo.work / "local.txt").read_text(encoding="utf-8") == "local only\n"


def test_apply_protects_untracked_files_from_overwrite(repo: LocalRepo) -> None:
    repo.commit_remote("new-file.txt", "remote content\n")
    assert ru.fetch_repository(repo.work).ok is True
    old_head = repo.head()
    (repo.work / "new-file.txt").write_text("user content\n", encoding="utf-8")

    result = ru.apply_repository(repo.work)
    assert result.applied is False
    assert "new-file.txt" in result.blocked_files
    assert "non suivis" in result.reason
    assert repo.head() == old_head
    assert (repo.work / "new-file.txt").read_text(encoding="utf-8") == "user content\n"


@pytest.mark.parametrize(
    "marker,label",
    [
        ("MERGE_HEAD", "merge"),
        ("REBASE_HEAD", "rebase"),
        ("CHERRY_PICK_HEAD", "cherry-pick"),
        ("REVERT_HEAD", "revert"),
    ],
)
def test_apply_refuses_operation_in_progress(
    repo: LocalRepo, marker: str, label: str
) -> None:
    repo.commit_remote()
    assert ru.fetch_repository(repo.work).ok is True
    old_head = repo.head()
    marker_path = Path(
        _git(repo.work, "rev-parse", "--git-path", marker).stdout.strip()
    )
    if not marker_path.is_absolute():
        marker_path = repo.work / marker_path
    marker_path.write_text(repo.head() + "\n", encoding="utf-8")

    result = ru.apply_repository(repo.work)
    assert result.applied is False
    assert label in result.reason
    assert repo.head() == old_head
    assert (repo.work / "tracked.txt").read_text(encoding="utf-8") == "initial\n"


def test_apply_refuses_when_remote_ref_not_fetched(repo: LocalRepo) -> None:
    repo.commit_remote()
    old_head = repo.head()
    _git(repo.work, "update-ref", "-d", "refs/remotes/origin/main")

    result = ru.apply_repository(repo.work)
    assert result.applied is False
    assert "netlab update fetch" in result.reason
    assert repo.head() == old_head


def test_apply_refusal_preserves_full_workspace(repo: LocalRepo) -> None:
    repo.commit_remote("remote-added.txt", "remote\n")
    assert ru.fetch_repository(repo.work).ok is True
    old_head = repo.head()
    (repo.work / "tracked.txt").write_text("modified and staged\n", encoding="utf-8")
    _git(repo.work, "add", "tracked.txt")
    (repo.work / "untracked-user.txt").write_text("untracked\n", encoding="utf-8")
    status_before = _git(repo.work, "status", "--porcelain=v1").stdout
    tracked_before = (repo.work / "tracked.txt").read_bytes()
    untracked_before = (repo.work / "untracked-user.txt").read_bytes()

    result = ru.apply_repository(repo.work)
    assert result.applied is False
    assert repo.head() == old_head
    assert _git(repo.work, "status", "--porcelain=v1").stdout == status_before
    assert (repo.work / "tracked.txt").read_bytes() == tracked_before
    assert (repo.work / "untracked-user.txt").read_bytes() == untracked_before
    assert not (repo.work / "remote-added.txt").exists()


def test_apply_never_runs_forbidden_git_operations(
    repo: LocalRepo, monkeypatch: pytest.MonkeyPatch
) -> None:
    repo.commit_remote()
    assert ru.fetch_repository(repo.work).ok is True
    calls: List[List[str]] = []
    original = ru._run_git

    def spy(working_directory: Path, args, *, timeout: float = ru.LOCAL_TIMEOUT_SECONDS):
        calls.append(list(args))
        return original(working_directory, args, timeout=timeout)

    monkeypatch.setattr(ru, "_run_git", spy)
    result = ru.apply_repository(repo.work)
    assert result.applied is True
    subcommands = [args[0] for args in calls]
    for forbidden in ("fetch", "pull", "rebase", "checkout", "reset", "stash", "clean", "push"):
        assert forbidden not in subcommands
    merge_calls = [args for args in calls if args[0] == "merge"]
    assert len(merge_calls) == 1
    assert "--ff-only" in merge_calls[0]
    assert "--no-edit" in merge_calls[0]


def test_apply_already_up_to_date_is_noop(repo: LocalRepo) -> None:
    before = repo.head()
    result = ru.apply_repository(repo.work)
    assert result.applied is False
    assert result.already_up_to_date is True
    assert result.status is ru.UpdateStatus.UP_TO_DATE
    assert repo.head() == before


def test_no_upstream_refuses_fetch_and_apply(repo: LocalRepo) -> None:
    _git(repo.work, "checkout", "-b", "local-only")
    fetch_result = ru.fetch_repository(repo.work)
    assert fetch_result.ok is False
    assert fetch_result.status is ru.UpdateStatus.NO_UPSTREAM
    apply_result = ru.apply_repository(repo.work)
    assert apply_result.applied is False
    assert apply_result.status is ru.UpdateStatus.NO_UPSTREAM


def test_explicit_selection_works_without_upstream(repo: LocalRepo) -> None:
    _git(repo.work, "checkout", "-b", "local-only")
    fetch_result = ru.fetch_repository(repo.work, remote="origin", branch=repo.branch)
    assert fetch_result.ok is True
    assert fetch_result.tracking_ref == f"refs/remotes/origin/{repo.branch}"
    apply_result = ru.apply_repository(repo.work, remote="origin", branch=repo.branch)
    assert apply_result.already_up_to_date is True


# ---------------------------------------------------------------------------
# Secrets and CLI (18 + CLI integration)
# ---------------------------------------------------------------------------


def test_no_secrets_in_check_fetch_or_apply_outputs(
    repo: LocalRepo, monkeypatch: pytest.MonkeyPatch
) -> None:
    secret = "SUPERSECRET_TOKEN_123"
    repo.commit_remote()
    real_run = ru._run_git

    def fake_run(working_directory: Path, args, *, timeout: float = ru.LOCAL_TIMEOUT_SECONDS):
        if args and args[0] == "ls-remote":
            return ru.GitResult(
                returncode=128,
                stdout="",
                stderr=f"fatal: Authentication failed for https://user:{secret}@example.invalid/repo.git",
            )
        return real_run(working_directory, args, timeout=timeout)

    monkeypatch.setattr(ru, "_run_git", fake_run)
    result = _invoke_in(repo.work, "update", "check")
    assert result.exit_code == 1
    output = result.stdout + result.output
    assert "NETWORK ERROR" in output
    assert secret not in output
    assert "user:" not in output

    check_result = ru.check_repository(repo.work)
    assert secret not in check_result.message
    assert secret not in check_result.action
    assert secret not in str(check_result.remote)

    # Configured remote URL with credentials is never printed either.
    monkeypatch.setattr(ru, "_run_git", real_run)
    credentialed_url = f"https://user:{secret}@127.0.0.1:1/repo.git"
    _git(repo.work, "remote", "set-url", "origin", credentialed_url)
    result = _invoke_in(repo.work, "update", "check")
    output = result.stdout + result.output
    assert secret not in output
    assert credentialed_url not in output


def test_cli_check_fields_and_exit_codes(repo: LocalRepo) -> None:
    result = _invoke_in(repo.work, "update", "check")
    assert result.exit_code == 0
    output = result.stdout
    assert "UP TO DATE" in output
    assert "Repository" in output
    assert "Local branch" in output
    assert "Remote" in output
    assert "Remote branch" in output
    assert "Local commit" in output
    assert "Remote commit" in output
    assert "Status" in output
    assert "Action" in output


def test_cli_check_update_available_mentions_fetch(repo: LocalRepo) -> None:
    repo.commit_remote()
    result = _invoke_in(repo.work, "update", "check")
    assert result.exit_code == 0
    output = result.stdout
    assert "UPDATE AVAILABLE" in output
    assert "netlab update fetch" in output
    assert "Local commit" in output
    assert "Remote commit" in output


def test_cli_fetch_then_apply(repo: LocalRepo) -> None:
    new_remote = repo.commit_remote("cli-added.txt", "cli\n")
    check = _invoke_in(repo.work, "update", "check")
    assert "UPDATE AVAILABLE" in check.stdout

    fetched = _invoke_in(repo.work, "update", "fetch")
    assert fetched.exit_code == 0, fetched.output
    assert "FETCH OK" in fetched.stdout
    assert repo.head() != new_remote

    applied = _invoke_in(repo.work, "update", "apply")
    assert applied.exit_code == 0, applied.output
    assert "UPDATE APPLIED" in applied.stdout
    assert repo.head() == new_remote
    assert (repo.work / "cli-added.txt").read_text(encoding="utf-8") == "cli\n"


def test_cli_diverged_apply_refused(repo: LocalRepo) -> None:
    repo.commit_local("local.txt", "local\n")
    repo.commit_remote("remote.txt", "remote\n")
    assert _invoke_in(repo.work, "update", "fetch").exit_code == 0
    result = _invoke_in(repo.work, "update", "apply")
    assert result.exit_code == 1
    assert "DIVERGED — Automatic update refused" in result.stdout


def test_cli_no_upstream_exit_one_and_help(repo: LocalRepo) -> None:
    _git(repo.work, "checkout", "-b", "local-only")
    result = _invoke_in(repo.work, "update", "check")
    assert result.exit_code == 1
    assert "NO UPSTREAM" in result.stdout

    help_result = _invoke("update", "--help")
    assert help_result.exit_code == 0
    assert "Usage: netlab update" in help_result.stdout
    assert "check" in help_result.stdout
    assert "fetch" in help_result.stdout
    assert "apply" in help_result.stdout


def test_cli_not_a_git_repository(tmp_path: Path) -> None:
    not_repo = tmp_path / "plain"
    not_repo.mkdir()
    previous = Path.cwd()
    try:
        import os

        os.chdir(not_repo)
        result = _invoke("update", "check")
    finally:
        os.chdir(previous)
    assert result.exit_code == 1
    assert "pas un dépôt Git" in result.stdout or "not a Git repository" in result.stdout
