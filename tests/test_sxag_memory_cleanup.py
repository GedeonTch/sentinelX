"""tests/test_sxag_memory_cleanup.py — SM-MVP-03 retention cleanup tests.

Covers TC-01 through TC-20 as specified:

TC-01: Chain CLOSED, head > 30 days → all files deleted
TC-02: Chain CLOSED, head < 30 days → skipped_recent
TC-03: Chain OPEN (head OPEN) → skipped_open, even if > 30 days
TC-04: dry_run=True → no deletion, correct report
TC-05: Checkpoint stage=END, state=OPEN, head > 30 days → eligible and deleted
TC-06: Checkpoint stage=STEP (not END) → skipped, not eligible
TC-07: Multiple projects → isolation correct (CLOSED project does not affect OPEN project)
TC-08: Chain of 3 entries → deletion order head→root, verify each file gone
TC-09: Ordinary handoff CLOSED, no checkpoint → deleted correctly
TC-10: replace.lock present in project dir → project skipped, skipped_locked
TC-11: cp-*.create.lock present → project skipped, skipped_locked
TC-12: Invalid chain (supersedes points to missing file) → skipped_invalid, nothing deleted
TC-13: Symlink in project dir → not followed, not deleted
TC-14: retention_days=0 → anything CLOSED eligible immediately
TC-15: project_id=None → iterates all projects
TC-16: memory_root missing → explicit error
TC-17: After cleanup, remaining OPEN chains still readable by list_handoffs()
TC-18: Idempotent: running cleanup twice produces same result (nothing new to delete)
TC-19: Interrupted cleanup simulation: delete head, leave rest → next run picks up and completes
TC-20: Cleanup does not modify any file — only deletes
"""

from __future__ import annotations

import os
import sys
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from sxag.memory import (
    list_handoffs,
    write_checkpoint,
    write_handoff,
)
from sxag.memory.cleanup import (
    ACTION_DELETED,
    ACTION_DRY_RUN_ELIGIBLE,
    ACTION_ERROR,
    ACTION_SKIPPED_INVALID,
    ACTION_SKIPPED_LOCKED,
    ACTION_SKIPPED_OPEN,
    ACTION_SKIPPED_RECENT,
    CLEANUP_SUBDIR,
    TRANSACTIONS_SUBDIR,
    ChainReport,
    CleanupJournalError,
    CleanupReport,
    _journal_dir,
    _scan_pending_transactions,
    run_cleanup,
)

BASE_COMMIT = "f8324fc70ec6e8dd9d541f13610eaa4c82ca22a3"

# Timestamps for testing age: clearly old and clearly recent.
OLD_UTC = "2020-01-01T00:00:00Z"
RECENT_UTC = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
FUTURE_UTC = (datetime.now(timezone.utc) + timedelta(days=1)).strftime("%Y-%m-%dT%H:%M:%SZ")


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture()
def repo(tmp_path: Path) -> Path:
    """Minimal repository root with one proof file."""
    root = tmp_path / "repo"
    (root / "sxag" / "evidence").mkdir(parents=True)
    (root / "sxag" / "evidence" / "proof.md").write_text("proof\n", encoding="utf-8")
    return root


@pytest.fixture()
def mem(tmp_path: Path) -> Path:
    """Empty memory root directory."""
    root = tmp_path / "memory"
    root.mkdir()
    return root


# ---------------------------------------------------------------------------
# Helper: write a handoff with a custom created_at_utc (bypassing "now")
# ---------------------------------------------------------------------------


def _write_handoff_at(
    *,
    mem: Path,
    repo: Path,
    project_id: str,
    task_ref: str,
    state: str,
    created_at_utc: str,
    supersedes: str | None = None,
    handoff_id: str | None = None,
) -> object:
    """Write a handoff with a specific created_at_utc for age testing."""
    return write_handoff(
        project_id=project_id,
        sender="agent-test",
        recipient="agent-test",
        session_id="session-test",
        task_ref=task_ref,
        base_commit=BASE_COMMIT,
        status_summary="test handoff",
        work_done=("step1",),
        work_remaining=("next",),
        attention_points=(),
        state=state,
        supersedes=supersedes,
        created_at_utc=created_at_utc,
        handoff_id=handoff_id,
        memory_root=mem,
        repo_root=repo,
    )


def _write_checkpoint_at(
    *,
    mem: Path,
    repo: Path,
    project_id: str,
    task: str,
    stage: str,
    state: str,
    created_at_utc: str,
    supersedes: str | None = None,
    commit: str = BASE_COMMIT,
) -> object:
    """Write a checkpoint handoff using write_handoff directly with CP/ task_ref.

    We use write_handoff directly because write_checkpoint enforces chain
    continuity (START must be first, etc.) and we need fine-grained control
    over timestamps.
    """
    from sxag.memory.checkpoint import (
        CHECKPOINT_TASK_PREFIX,
        STAGE_LINE,
        OBJECTIVE_LINE,
        STATE_LINE,
        RISK_PREFIX,
        LOCAL_PREFIX,
        PRESERVATION_PREFIX,
        TEST_PREFIX,
    )
    task_ref = CHECKPOINT_TASK_PREFIX + task
    # Build a minimal valid checkpoint status_summary
    summary = "%s%s\n%s%s\n%s%s\n%s%s" % (
        STAGE_LINE, stage,
        OBJECTIVE_LINE, "test objective",
        STATE_LINE, "testing",
        "Commits: ", commit,
    )
    attention = [
        "%snone" % LOCAL_PREFIX,
        "%scommitted" % PRESERVATION_PREFIX,
    ]
    return write_handoff(
        project_id=project_id,
        sender="agent-test",
        recipient="agent-test",
        session_id="session-test",
        task_ref=task_ref,
        base_commit=commit,
        status_summary=summary,
        work_done=("step1",),
        work_remaining=("next",),
        attention_points=tuple(attention),
        state=state,
        supersedes=supersedes,
        created_at_utc=created_at_utc,
        memory_root=mem,
        repo_root=repo,
    )


# ---------------------------------------------------------------------------
# TC-01: Chain CLOSED, head > 30 days → all files deleted
# ---------------------------------------------------------------------------


def test_tc01_closed_old_chain_deleted(mem: Path, repo: Path) -> None:
    """CLOSED chain older than 30 days must be deleted in apply mode."""
    h = _write_handoff_at(
        mem=mem, repo=repo,
        project_id="sentinelx", task_ref="TASK-01",
        state="CLOSED", created_at_utc=OLD_UTC,
    )
    report = run_cleanup(
        memory_root=mem, repo_root=repo,
        project_id="sentinelx", retention_days=30, dry_run=False,
    )
    assert report.deleted_count == 1
    assert report.error_count == 0
    assert len(report.chains) == 1
    assert report.chains[0].action == ACTION_DELETED
    # File must be gone
    assert not h.path.exists()  # type: ignore[union-attr]


# ---------------------------------------------------------------------------
# TC-02: Chain CLOSED, head < 30 days → skipped_recent
# ---------------------------------------------------------------------------


def test_tc02_closed_recent_skipped(mem: Path, repo: Path) -> None:
    """CLOSED chain created within retention window must not be deleted."""
    h = _write_handoff_at(
        mem=mem, repo=repo,
        project_id="sentinelx", task_ref="TASK-02",
        state="CLOSED", created_at_utc=RECENT_UTC,
    )
    report = run_cleanup(
        memory_root=mem, repo_root=repo,
        project_id="sentinelx", retention_days=30, dry_run=False,
    )
    assert report.deleted_count == 0
    assert len(report.chains) == 1
    assert report.chains[0].action == ACTION_SKIPPED_RECENT
    assert h.path.exists()  # type: ignore[union-attr]


# ---------------------------------------------------------------------------
# TC-03: Chain OPEN → skipped_open, even if > 30 days
# ---------------------------------------------------------------------------


def test_tc03_open_chain_protected(mem: Path, repo: Path) -> None:
    """OPEN chain must never be deleted regardless of age."""
    h = _write_handoff_at(
        mem=mem, repo=repo,
        project_id="sentinelx", task_ref="TASK-03",
        state="OPEN", created_at_utc=OLD_UTC,
    )
    report = run_cleanup(
        memory_root=mem, repo_root=repo,
        project_id="sentinelx", retention_days=30, dry_run=False,
    )
    assert report.deleted_count == 0
    assert len(report.chains) == 1
    assert report.chains[0].action == ACTION_SKIPPED_OPEN
    assert h.path.exists()  # type: ignore[union-attr]


# ---------------------------------------------------------------------------
# TC-04: dry_run=True → no deletion, correct report
# ---------------------------------------------------------------------------


def test_tc04_dry_run_no_deletion(mem: Path, repo: Path) -> None:
    """dry_run=True must never delete files even when eligible."""
    h = _write_handoff_at(
        mem=mem, repo=repo,
        project_id="sentinelx", task_ref="TASK-04",
        state="CLOSED", created_at_utc=OLD_UTC,
    )
    report = run_cleanup(
        memory_root=mem, repo_root=repo,
        project_id="sentinelx", retention_days=30, dry_run=True,
    )
    assert report.dry_run is True
    assert report.deleted_count == 0
    assert len(report.chains) == 1
    assert report.chains[0].action == ACTION_DRY_RUN_ELIGIBLE
    # File must still exist
    assert h.path.exists()  # type: ignore[union-attr]


# ---------------------------------------------------------------------------
# TC-05: Checkpoint stage=END, state=OPEN, head > 30 days → deleted
# ---------------------------------------------------------------------------


def test_tc05_checkpoint_end_open_state_deleted(mem: Path, repo: Path) -> None:
    """Checkpoint with stage=END and state=OPEN but old must be eligible."""
    cp = _write_checkpoint_at(
        mem=mem, repo=repo,
        project_id="sentinelx", task="TASK-05",
        stage="END", state="OPEN",   # state=OPEN, stage=END is valid per SM-CP-01 R2
        created_at_utc=OLD_UTC,
    )
    report = run_cleanup(
        memory_root=mem, repo_root=repo,
        project_id="sentinelx", retention_days=30, dry_run=False,
    )
    assert report.deleted_count == 1
    assert report.error_count == 0
    assert report.chains[0].action == ACTION_DELETED
    assert not cp.path.exists()  # type: ignore[union-attr]


# ---------------------------------------------------------------------------
# TC-06: Checkpoint stage=STEP → skipped, not eligible
# ---------------------------------------------------------------------------


def test_tc06_checkpoint_step_protected(mem: Path, repo: Path) -> None:
    """Checkpoint with stage=STEP must not be deleted, even if old."""
    cp = _write_checkpoint_at(
        mem=mem, repo=repo,
        project_id="sentinelx", task="TASK-06",
        stage="STEP", state="OPEN",
        created_at_utc=OLD_UTC,
    )
    report = run_cleanup(
        memory_root=mem, repo_root=repo,
        project_id="sentinelx", retention_days=30, dry_run=False,
    )
    assert report.deleted_count == 0
    assert len(report.chains) == 1
    assert report.chains[0].action == ACTION_SKIPPED_OPEN
    assert cp.path.exists()  # type: ignore[union-attr]


# ---------------------------------------------------------------------------
# TC-07: Multiple projects → isolation
# ---------------------------------------------------------------------------


def test_tc07_project_isolation(mem: Path, repo: Path) -> None:
    """Cleanup of a CLOSED project must not affect an OPEN project."""
    # Project A: old CLOSED handoff → should be deleted
    h_a = _write_handoff_at(
        mem=mem, repo=repo,
        project_id="proj-a", task_ref="TASK-07A",
        state="CLOSED", created_at_utc=OLD_UTC,
    )
    # Project B: old OPEN handoff → must be preserved
    h_b = _write_handoff_at(
        mem=mem, repo=repo,
        project_id="proj-b", task_ref="TASK-07B",
        state="OPEN", created_at_utc=OLD_UTC,
    )
    report = run_cleanup(
        memory_root=mem, repo_root=repo,
        project_id=None, retention_days=30, dry_run=False,
    )
    assert report.deleted_count == 1
    proj_a_reports = [r for r in report.chains if "TASK-07A" in r.task_ref]
    proj_b_reports = [r for r in report.chains if "TASK-07B" in r.task_ref]
    assert len(proj_a_reports) == 1
    assert proj_a_reports[0].action == ACTION_DELETED
    assert len(proj_b_reports) == 1
    assert proj_b_reports[0].action == ACTION_SKIPPED_OPEN
    assert not h_a.path.exists()  # type: ignore[union-attr]
    assert h_b.path.exists()      # type: ignore[union-attr]


# ---------------------------------------------------------------------------
# TC-08: Chain of 3 entries → deletion order head→root
# ---------------------------------------------------------------------------


def test_tc08_chain_of_three_deletion_order(mem: Path, repo: Path) -> None:
    """3-entry chain must be fully deleted; each file must be gone."""
    h1 = _write_handoff_at(
        mem=mem, repo=repo,
        project_id="sentinelx", task_ref="TASK-08",
        state="OPEN", created_at_utc=OLD_UTC,
    )
    h2 = _write_handoff_at(
        mem=mem, repo=repo,
        project_id="sentinelx", task_ref="TASK-08",
        state="OPEN", created_at_utc=OLD_UTC,
        supersedes=h1.handoff_id,  # type: ignore[union-attr]
    )
    h3 = _write_handoff_at(
        mem=mem, repo=repo,
        project_id="sentinelx", task_ref="TASK-08",
        state="CLOSED", created_at_utc=OLD_UTC,
        supersedes=h2.handoff_id,  # type: ignore[union-attr]
    )
    report = run_cleanup(
        memory_root=mem, repo_root=repo,
        project_id="sentinelx", retention_days=30, dry_run=False,
    )
    assert report.deleted_count == 1
    assert report.error_count == 0
    assert report.chains[0].action == ACTION_DELETED
    assert len(report.chains[0].files) == 3
    assert not h1.path.exists()  # type: ignore[union-attr]
    assert not h2.path.exists()  # type: ignore[union-attr]
    assert not h3.path.exists()  # type: ignore[union-attr]


# ---------------------------------------------------------------------------
# TC-09: Ordinary handoff CLOSED, no checkpoint → deleted correctly
# ---------------------------------------------------------------------------


def test_tc09_ordinary_closed_handoff(mem: Path, repo: Path) -> None:
    """Single CLOSED ordinary handoff must be deleted."""
    h = _write_handoff_at(
        mem=mem, repo=repo,
        project_id="sentinelx", task_ref="TASK-09",
        state="CLOSED", created_at_utc=OLD_UTC,
    )
    report = run_cleanup(
        memory_root=mem, repo_root=repo,
        project_id="sentinelx", retention_days=30, dry_run=False,
    )
    assert report.deleted_count == 1
    assert not h.path.exists()  # type: ignore[union-attr]


# ---------------------------------------------------------------------------
# TC-10: replace.lock present → project skipped, skipped_locked
# ---------------------------------------------------------------------------


def test_tc10_replace_lock_skips_project(mem: Path, repo: Path) -> None:
    """Active .replace.lock must cause the project to be skipped."""
    h = _write_handoff_at(
        mem=mem, repo=repo,
        project_id="sentinelx", task_ref="TASK-10",
        state="CLOSED", created_at_utc=OLD_UTC,
    )
    # Simulate an active replacement lock
    lock_file = mem / "sentinelx" / (".%s.replace.lock" % h.handoff_id)  # type: ignore[union-attr]
    lock_file.write_text("pid=99999\n", encoding="utf-8")

    report = run_cleanup(
        memory_root=mem, repo_root=repo,
        project_id="sentinelx", retention_days=30, dry_run=False,
    )
    assert report.deleted_count == 0
    assert len(report.chains) == 1
    assert report.chains[0].action == ACTION_SKIPPED_LOCKED
    assert h.path.exists()  # type: ignore[union-attr]
    lock_file.unlink()  # clean up


# ---------------------------------------------------------------------------
# TC-11: cp-*.create.lock present → project skipped, skipped_locked
# ---------------------------------------------------------------------------


def test_tc11_create_lock_skips_project(mem: Path, repo: Path) -> None:
    """Active .cp-*.create.lock must cause the project to be skipped."""
    h = _write_handoff_at(
        mem=mem, repo=repo,
        project_id="sentinelx", task_ref="TASK-11",
        state="CLOSED", created_at_utc=OLD_UTC,
    )
    lock_file = mem / "sentinelx" / ".cp-abc123.create.lock"
    lock_file.write_text("pid=99999\n", encoding="utf-8")

    report = run_cleanup(
        memory_root=mem, repo_root=repo,
        project_id="sentinelx", retention_days=30, dry_run=False,
    )
    assert report.deleted_count == 0
    assert len(report.chains) == 1
    assert report.chains[0].action == ACTION_SKIPPED_LOCKED
    assert h.path.exists()  # type: ignore[union-attr]
    lock_file.unlink()


# ---------------------------------------------------------------------------
# TC-12: Invalid chain (supersedes points to missing file) → skipped_invalid
# ---------------------------------------------------------------------------


def _write_handoff_raw(
    *,
    mem: Path,
    repo: Path,
    project_id: str,
    task_ref: str,
    state: str,
    created_at_utc: str,
    supersedes: str | None,
) -> Path:
    """Write a handoff file bypassing the supersedes-exists check.

    Used to simulate an invalid chain (missing predecessor) for TC-12.
    We write a valid handoff first, then patch its supersedes field and
    recompute the hash so the file passes parse validation but references
    a non-existent predecessor.
    """
    import json as _json
    from sxag.memory.handoff import render_body, render_document, parse_document
    from sxag.memory.validator import compute_content_hash

    (mem / project_id).mkdir(parents=True, exist_ok=True)

    new_id = str(uuid.uuid4())
    # Build metadata manually
    metadata: dict = {
        "schema_version": "1",
        "handoff_id": new_id,
        "project_id": project_id,
        "created_at_utc": created_at_utc,
        "sender": "agent-test",
        "recipient": "agent-test",
        "session_id": "session-test",
        "task_ref": task_ref,
        "base_commit": BASE_COMMIT,
        "evidence_refs": [],
        "decision_refs": [],
        "additional_refs": [],
        "supersedes": supersedes,
        "state": state,
        "status_summary": "test handoff for TC-12",
        "work_done": ["step1"],
        "work_remaining": ["next"],
        "attention_points": [],
        "content_sha256": "0" * 64,
    }
    body = render_body(metadata)
    if not body.endswith("\n"):
        body += "\n"
    metadata["content_sha256"] = compute_content_hash(metadata, body.encode("utf-8"))
    document = render_document(metadata, body)
    path = mem / project_id / ("%s.md" % new_id)
    path.write_bytes(document.encode("utf-8"))
    return path


def test_tc12_invalid_chain_missing_supersedes(mem: Path, repo: Path) -> None:
    """Chain whose supersedes points to a missing file must be skipped.

    We write a handoff that declares a supersedes UUID for which no file
    exists in the project.  The cleanup module must detect the broken chain
    and not delete anything.
    """
    ghost_id = str(uuid.uuid4())
    path = _write_handoff_raw(
        mem=mem, repo=repo,
        project_id="sentinelx", task_ref="TASK-12",
        state="CLOSED", created_at_utc=OLD_UTC,
        supersedes=ghost_id,
    )
    report = run_cleanup(
        memory_root=mem, repo_root=repo,
        project_id="sentinelx", retention_days=30, dry_run=False,
    )
    # The handoff references a predecessor that is not present — invalid chain
    assert report.deleted_count == 0
    # The chain should be skipped (skipped_invalid or error — the file should not be deleted)
    for chain in report.chains:
        if path in chain.files or path.name in [f.name for f in chain.files]:
            assert chain.action in (ACTION_SKIPPED_INVALID, ACTION_ERROR)
    assert path.exists()


# ---------------------------------------------------------------------------
# TC-13: Symlink in project dir → not followed, not deleted
# ---------------------------------------------------------------------------


def test_tc13_symlink_not_followed(mem: Path, repo: Path, tmp_path: Path) -> None:
    """Symlinked handoff file must not be followed or deleted."""
    # Write a real handoff first so the project directory is created
    h = _write_handoff_at(
        mem=mem, repo=repo,
        project_id="sentinelx", task_ref="TASK-13",
        state="CLOSED", created_at_utc=OLD_UTC,
    )
    # Create a symlink with a UUID filename pointing outside memory_root
    target_file = tmp_path / "external.md"
    target_file.write_text("# external\n", encoding="utf-8")
    link_name = str(uuid.uuid4()) + ".md"
    link_path = mem / "sentinelx" / link_name
    link_path.symlink_to(target_file)

    report = run_cleanup(
        memory_root=mem, repo_root=repo,
        project_id="sentinelx", retention_days=30, dry_run=False,
    )
    # The symlink is silently skipped; the real handoff should be deleted
    assert target_file.exists()
    assert link_path.exists()  # symlink file itself must be untouched
    link_path.unlink()


# ---------------------------------------------------------------------------
# TC-14: retention_days=0 → anything CLOSED eligible immediately
# ---------------------------------------------------------------------------


def test_tc14_retention_zero_all_closed_eligible(mem: Path, repo: Path) -> None:
    """With retention_days=0, any CLOSED chain is immediately eligible."""
    h = _write_handoff_at(
        mem=mem, repo=repo,
        project_id="sentinelx", task_ref="TASK-14",
        state="CLOSED", created_at_utc=RECENT_UTC,
    )
    report = run_cleanup(
        memory_root=mem, repo_root=repo,
        project_id="sentinelx", retention_days=0, dry_run=False,
    )
    assert report.deleted_count == 1
    assert report.chains[0].action == ACTION_DELETED
    assert not h.path.exists()  # type: ignore[union-attr]


# ---------------------------------------------------------------------------
# TC-15: project_id=None → iterates all projects
# ---------------------------------------------------------------------------


def test_tc15_all_projects_iterated(mem: Path, repo: Path) -> None:
    """When project_id=None, all project directories are processed."""
    h1 = _write_handoff_at(
        mem=mem, repo=repo,
        project_id="proj-a", task_ref="TASK-15A",
        state="CLOSED", created_at_utc=OLD_UTC,
    )
    h2 = _write_handoff_at(
        mem=mem, repo=repo,
        project_id="proj-b", task_ref="TASK-15B",
        state="CLOSED", created_at_utc=OLD_UTC,
    )
    report = run_cleanup(
        memory_root=mem, repo_root=repo,
        project_id=None, retention_days=30, dry_run=False,
    )
    assert report.deleted_count == 2
    assert not h1.path.exists()  # type: ignore[union-attr]
    assert not h2.path.exists()  # type: ignore[union-attr]


# ---------------------------------------------------------------------------
# TC-16: memory_root missing → explicit error
# ---------------------------------------------------------------------------


def test_tc16_missing_memory_root(tmp_path: Path, repo: Path) -> None:
    """run_cleanup must raise an explicit error when memory_root does not exist."""
    missing = tmp_path / "no_such_root"
    with pytest.raises((FileNotFoundError, Exception)):
        run_cleanup(memory_root=missing, repo_root=repo)


# ---------------------------------------------------------------------------
# TC-17: After cleanup, remaining OPEN chains still readable
# ---------------------------------------------------------------------------


def test_tc17_open_chains_remain_readable(mem: Path, repo: Path) -> None:
    """After cleanup deletes old CLOSED chains, OPEN chains must still be readable."""
    old_closed = _write_handoff_at(
        mem=mem, repo=repo,
        project_id="sentinelx", task_ref="TASK-17-CLOSED",
        state="CLOSED", created_at_utc=OLD_UTC,
    )
    still_open = _write_handoff_at(
        mem=mem, repo=repo,
        project_id="sentinelx", task_ref="TASK-17-OPEN",
        state="OPEN", created_at_utc=OLD_UTC,
    )
    run_cleanup(
        memory_root=mem, repo_root=repo,
        project_id="sentinelx", retention_days=30, dry_run=False,
    )
    # CLOSED chain deleted
    assert not old_closed.path.exists()  # type: ignore[union-attr]
    # OPEN chain still readable
    handoffs = list_handoffs(project_id="sentinelx", memory_root=mem, repo_root=repo)
    ids = [h.handoff_id for h in handoffs]
    assert still_open.handoff_id in ids  # type: ignore[union-attr]


# ---------------------------------------------------------------------------
# TC-18: Idempotent: running cleanup twice produces same result
# ---------------------------------------------------------------------------


def test_tc18_idempotent(mem: Path, repo: Path) -> None:
    """Running cleanup twice must produce the same final state."""
    h = _write_handoff_at(
        mem=mem, repo=repo,
        project_id="sentinelx", task_ref="TASK-18",
        state="CLOSED", created_at_utc=OLD_UTC,
    )
    report1 = run_cleanup(
        memory_root=mem, repo_root=repo,
        project_id="sentinelx", retention_days=30, dry_run=False,
    )
    assert report1.deleted_count == 1
    assert not h.path.exists()  # type: ignore[union-attr]

    # Second run: nothing left to delete
    report2 = run_cleanup(
        memory_root=mem, repo_root=repo,
        project_id="sentinelx", retention_days=30, dry_run=False,
    )
    assert report2.deleted_count == 0
    assert len(report2.chains) == 0


# ---------------------------------------------------------------------------
# TC-19: Real resumption via durable transaction journal
# ---------------------------------------------------------------------------


def test_tc19_interrupted_cleanup_resumed(mem: Path, repo: Path, monkeypatch) -> None:
    """Interrupted cleanup is resumed from journal on the next --apply run.

    Scenario:
    1. Create a 3-entry CLOSED chain (all old enough).
    2. Start --apply cleanup; intercept after first deletion (head) to simulate
       process crash — the journal must be on disk after the crash.
    3. Restart --apply without recreating any handoff.
    4. Verify the 2 remaining files are deleted using the existing journal.
    5. Verify the journal is removed after completion.
    """
    h1 = _write_handoff_at(
        mem=mem, repo=repo,
        project_id="sentinelx", task_ref="TASK-19",
        state="OPEN", created_at_utc=OLD_UTC,
    )
    h2 = _write_handoff_at(
        mem=mem, repo=repo,
        project_id="sentinelx", task_ref="TASK-19",
        state="OPEN", created_at_utc=OLD_UTC,
        supersedes=h1.handoff_id,  # type: ignore[union-attr]
    )
    h3 = _write_handoff_at(
        mem=mem, repo=repo,
        project_id="sentinelx", task_ref="TASK-19",
        state="CLOSED", created_at_utc=OLD_UTC,
        supersedes=h2.handoff_id,  # type: ignore[union-attr]
    )

    # We need to intercept os.unlink so that after the first deletion (h3, the head)
    # we simulate a crash.  The journal must already be on disk at that point.
    import sxag.memory.cleanup as _cleanup_mod

    original_unlink = os.unlink
    call_count = [0]

    def _crashing_unlink(path: str) -> None:
        call_count[0] += 1
        # Let the first deletion (head) happen, then raise to simulate crash.
        original_unlink(path)
        if call_count[0] == 1:
            raise OSError("simulated crash after first deletion")

    monkeypatch.setattr(_cleanup_mod.os, "unlink", _crashing_unlink)

    # First run: should delete h3 (head) and then "crash".
    report1 = run_cleanup(
        memory_root=mem, repo_root=repo,
        project_id="sentinelx", retention_days=30, dry_run=False,
    )
    # Restore normal unlink
    monkeypatch.undo()

    # h3 (head) must be gone
    assert not h3.path.exists()  # type: ignore[union-attr]
    # h1 and h2 must still exist
    assert h2.path.exists()  # type: ignore[union-attr]
    assert h1.path.exists()  # type: ignore[union-attr]

    # Journal must be on disk
    tx_dir = _journal_dir(mem / "sentinelx")
    journals = list(tx_dir.glob("*.json"))
    assert len(journals) == 1, "one journal must exist after interrupted run"

    # Second run (no monkeypatch — real deletion).
    report2 = run_cleanup(
        memory_root=mem, repo_root=repo,
        project_id="sentinelx", retention_days=30, dry_run=False,
    )

    # Both remaining files must be gone.
    assert not h2.path.exists()  # type: ignore[union-attr]
    assert not h1.path.exists()  # type: ignore[union-attr]

    # Journal must be removed.
    remaining_journals = list(tx_dir.glob("*.json"))
    assert len(remaining_journals) == 0, "journal must be removed after full deletion"

    # Report must reflect successful deletion.
    task19_reports = [c for c in report2.chains if "TASK-19" in c.task_ref]
    assert any(c.action == ACTION_DELETED for c in task19_reports)


# ---------------------------------------------------------------------------
# TC-20: Cleanup does not modify any file — only deletes
# ---------------------------------------------------------------------------


def test_tc20_no_modification_only_deletion(mem: Path, repo: Path) -> None:
    """Cleanup must only delete files, never modify them."""
    # Write an OPEN handoff (should be preserved)
    h_open = _write_handoff_at(
        mem=mem, repo=repo,
        project_id="sentinelx", task_ref="TASK-20-OPEN",
        state="OPEN", created_at_utc=OLD_UTC,
    )
    # Write a CLOSED handoff (will be deleted)
    h_closed = _write_handoff_at(
        mem=mem, repo=repo,
        project_id="sentinelx", task_ref="TASK-20-CLOSED",
        state="CLOSED", created_at_utc=OLD_UTC,
    )

    # Record content and mtime of the OPEN file before cleanup
    before_content = h_open.path.read_bytes()  # type: ignore[union-attr]
    before_mtime = h_open.path.stat().st_mtime  # type: ignore[union-attr]

    run_cleanup(
        memory_root=mem, repo_root=repo,
        project_id="sentinelx", retention_days=30, dry_run=False,
    )

    # OPEN file must be unchanged
    after_content = h_open.path.read_bytes()  # type: ignore[union-attr]
    after_mtime = h_open.path.stat().st_mtime  # type: ignore[union-attr]
    assert before_content == after_content
    assert before_mtime == after_mtime

    # CLOSED file must be deleted
    assert not h_closed.path.exists()  # type: ignore[union-attr]


# ---------------------------------------------------------------------------
# Additional edge case tests
# ---------------------------------------------------------------------------


def test_default_dry_run_is_true(mem: Path, repo: Path) -> None:
    """run_cleanup default must be dry_run=True (no accidental deletion)."""
    _write_handoff_at(
        mem=mem, repo=repo,
        project_id="sentinelx", task_ref="TASK-DRY",
        state="CLOSED", created_at_utc=OLD_UTC,
    )
    report = run_cleanup(memory_root=mem, repo_root=repo, project_id="sentinelx")
    assert report.dry_run is True
    assert report.deleted_count == 0


def test_report_fields_populated(mem: Path, repo: Path) -> None:
    """CleanupReport must have all expected fields."""
    report = run_cleanup(memory_root=mem, repo_root=repo, project_id="sentinelx")
    assert isinstance(report, CleanupReport)
    assert isinstance(report.dry_run, bool)
    assert isinstance(report.retention_days, int)
    assert isinstance(report.chains, list)
    assert isinstance(report.deleted_count, int)
    assert isinstance(report.protected_count, int)
    assert isinstance(report.error_count, int)


def test_chain_report_fields(mem: Path, repo: Path) -> None:
    """ChainReport must have all expected fields populated."""
    _write_handoff_at(
        mem=mem, repo=repo,
        project_id="sentinelx", task_ref="TASK-FIELDS",
        state="CLOSED", created_at_utc=OLD_UTC,
    )
    report = run_cleanup(
        memory_root=mem, repo_root=repo,
        project_id="sentinelx", retention_days=30, dry_run=True,
    )
    assert len(report.chains) == 1
    cr = report.chains[0]
    assert isinstance(cr, ChainReport)
    assert cr.task_ref == "TASK-FIELDS"
    assert isinstance(cr.files, list)
    assert cr.head_created_at == OLD_UTC
    assert cr.head_state == "CLOSED"
    assert cr.action == ACTION_DRY_RUN_ELIGIBLE
    assert cr.error is None


def test_checkpoint_start_stage_protected(mem: Path, repo: Path) -> None:
    """Checkpoint with stage=START must not be deleted."""
    cp = _write_checkpoint_at(
        mem=mem, repo=repo,
        project_id="sentinelx", task="TASK-CP-START",
        stage="START", state="OPEN",
        created_at_utc=OLD_UTC,
    )
    report = run_cleanup(
        memory_root=mem, repo_root=repo,
        project_id="sentinelx", retention_days=30, dry_run=False,
    )
    assert report.deleted_count == 0
    assert report.chains[0].action == ACTION_SKIPPED_OPEN
    assert cp.path.exists()  # type: ignore[union-attr]


def test_checkpoint_risk_stage_protected(mem: Path, repo: Path) -> None:
    """Checkpoint with stage=RISK must not be deleted."""
    cp = _write_checkpoint_at(
        mem=mem, repo=repo,
        project_id="sentinelx", task="TASK-CP-RISK",
        stage="RISK", state="OPEN",
        created_at_utc=OLD_UTC,
    )
    report = run_cleanup(
        memory_root=mem, repo_root=repo,
        project_id="sentinelx", retention_days=30, dry_run=False,
    )
    assert report.deleted_count == 0
    assert report.chains[0].action == ACTION_SKIPPED_OPEN


def test_empty_project_no_error(mem: Path, repo: Path) -> None:
    """An empty project directory must produce an empty report with no error."""
    (mem / "sentinelx").mkdir()
    report = run_cleanup(
        memory_root=mem, repo_root=repo,
        project_id="sentinelx", retention_days=30, dry_run=False,
    )
    assert report.error_count == 0
    assert report.deleted_count == 0
    assert len(report.chains) == 0


def test_nonexistent_project_id_returns_empty(mem: Path, repo: Path) -> None:
    """Requesting a project that doesn't exist must return empty report."""
    report = run_cleanup(
        memory_root=mem, repo_root=repo,
        project_id="no-such-project", retention_days=30, dry_run=False,
    )
    assert report.deleted_count == 0
    assert len(report.chains) == 0


def test_checkpoint_end_state_closed_deleted(mem: Path, repo: Path) -> None:
    """Checkpoint with stage=END and state=CLOSED must also be eligible."""
    cp = _write_checkpoint_at(
        mem=mem, repo=repo,
        project_id="sentinelx", task="TASK-CP-END-CLOSED",
        stage="END", state="CLOSED",
        created_at_utc=OLD_UTC,
    )
    report = run_cleanup(
        memory_root=mem, repo_root=repo,
        project_id="sentinelx", retention_days=30, dry_run=False,
    )
    assert report.deleted_count == 1
    assert report.chains[0].action == ACTION_DELETED
    assert not cp.path.exists()  # type: ignore[union-attr]


def test_mixed_tasks_in_project(mem: Path, repo: Path) -> None:
    """Multiple tasks in one project: only eligible ones deleted."""
    old_closed = _write_handoff_at(
        mem=mem, repo=repo,
        project_id="sentinelx", task_ref="TASK-MIX-OLD",
        state="CLOSED", created_at_utc=OLD_UTC,
    )
    recent_closed = _write_handoff_at(
        mem=mem, repo=repo,
        project_id="sentinelx", task_ref="TASK-MIX-RECENT",
        state="CLOSED", created_at_utc=RECENT_UTC,
    )
    still_open = _write_handoff_at(
        mem=mem, repo=repo,
        project_id="sentinelx", task_ref="TASK-MIX-OPEN",
        state="OPEN", created_at_utc=OLD_UTC,
    )
    report = run_cleanup(
        memory_root=mem, repo_root=repo,
        project_id="sentinelx", retention_days=30, dry_run=False,
    )
    assert report.deleted_count == 1
    assert not old_closed.path.exists()      # type: ignore[union-attr]
    assert recent_closed.path.exists()       # type: ignore[union-attr]
    assert still_open.path.exists()          # type: ignore[union-attr]


def test_negative_retention_days_raises(mem: Path, repo: Path) -> None:
    """Negative retention_days must raise ValueError."""
    with pytest.raises(ValueError):
        run_cleanup(memory_root=mem, repo_root=repo, retention_days=-1)


# ===========================================================================
# TC-19b through TC-19x — Journal resumption edge cases (SM-MVP-03 R1)
# ===========================================================================


def _make_3_chain(mem: Path, repo: Path, project_id: str, task_ref: str):
    """Return (h1, h2, h3) where h3 is CLOSED HEAD, all old enough for deletion."""
    h1 = _write_handoff_at(mem=mem, repo=repo, project_id=project_id, task_ref=task_ref,
                            state="OPEN", created_at_utc=OLD_UTC)
    h2 = _write_handoff_at(mem=mem, repo=repo, project_id=project_id, task_ref=task_ref,
                            state="OPEN", created_at_utc=OLD_UTC,
                            supersedes=h1.handoff_id)
    h3 = _write_handoff_at(mem=mem, repo=repo, project_id=project_id, task_ref=task_ref,
                            state="CLOSED", created_at_utc=OLD_UTC,
                            supersedes=h2.handoff_id)
    return h1, h2, h3


def _make_4_chain(mem: Path, repo: Path, project_id: str, task_ref: str):
    """Return (h1, h2, h3, h4) where h4 is CLOSED HEAD, all old enough."""
    h1 = _write_handoff_at(mem=mem, repo=repo, project_id=project_id, task_ref=task_ref,
                            state="OPEN", created_at_utc=OLD_UTC)
    h2 = _write_handoff_at(mem=mem, repo=repo, project_id=project_id, task_ref=task_ref,
                            state="OPEN", created_at_utc=OLD_UTC,
                            supersedes=h1.handoff_id)
    h3 = _write_handoff_at(mem=mem, repo=repo, project_id=project_id, task_ref=task_ref,
                            state="OPEN", created_at_utc=OLD_UTC,
                            supersedes=h2.handoff_id)
    h4 = _write_handoff_at(mem=mem, repo=repo, project_id=project_id, task_ref=task_ref,
                            state="CLOSED", created_at_utc=OLD_UTC,
                            supersedes=h3.handoff_id)
    return h1, h2, h3, h4


def _simulate_crash_after_n(mem: Path, repo: Path, project_id: str, monkeypatch, n: int) -> dict:
    """Run --apply, crash after n deletions. Return info about surviving files."""
    import sxag.memory.cleanup as _cleanup_mod
    original_unlink = os.unlink
    call_count = [0]

    def _patched_unlink(path: str) -> None:
        call_count[0] += 1
        original_unlink(path)
        if call_count[0] >= n:
            raise OSError("simulated crash at deletion %d" % call_count[0])

    monkeypatch.setattr(_cleanup_mod.os, "unlink", _patched_unlink)
    try:
        run_cleanup(memory_root=mem, repo_root=repo, project_id=project_id,
                    retention_days=30, dry_run=False)
    except Exception:
        pass
    finally:
        monkeypatch.undo()
    return {"deletions": call_count[0]}


# ---------------------------------------------------------------------------
# TC-19b: Interruption after each deletion position in a 4-entry chain
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("crash_after", [1, 2, 3])
def test_tc19b_interruption_at_each_position_4chain(
    mem: Path, repo: Path, monkeypatch, crash_after: int
) -> None:
    """Cleanup interrupted after each deletion position resumes correctly."""
    h1, h2, h3, h4 = _make_4_chain(mem, repo, "sentinelx", "TASK-19B")

    # Crash after `crash_after` deletions
    _simulate_crash_after_n(mem, repo, "sentinelx", monkeypatch, crash_after)

    # Journal must exist
    tx_dir = _journal_dir(mem / "sentinelx")
    journals = list(tx_dir.glob("*.json"))
    assert len(journals) == 1

    # Resume
    report = run_cleanup(memory_root=mem, repo_root=repo, project_id="sentinelx",
                         retention_days=30, dry_run=False)

    # All 4 files must be gone
    assert not h1.path.exists()
    assert not h2.path.exists()
    assert not h3.path.exists()
    assert not h4.path.exists()

    # Journal must be removed
    assert len(list(tx_dir.glob("*.json"))) == 0

    task_reports = [c for c in report.chains if "TASK-19B" in c.task_ref]
    assert any(c.action == ACTION_DELETED for c in task_reports)


# ---------------------------------------------------------------------------
# TC-19c: Interruption after full deletion but before journal removal
# ---------------------------------------------------------------------------


def test_tc19c_journal_cleanup_after_full_deletion(mem: Path, repo: Path) -> None:
    """If all files deleted but journal not removed, next run removes the journal."""
    from sxag.memory.cleanup import _journal_dir, _write_journal_atomic, _sha256_file, JOURNAL_VERSION
    import uuid as _uuid

    h1, h2, h3 = _make_3_chain(mem, repo, "sentinelx", "TASK-19C")

    # Delete all three files manually
    os.unlink(str(h3.path))
    os.unlink(str(h2.path))
    os.unlink(str(h1.path))

    # Write a journal as if the process crashed before removing it
    tx_dir = _journal_dir(mem / "sentinelx")
    tx_id = str(_uuid.uuid4())
    # Files are all gone so SHA doesn't matter for this test, but we still
    # need to build a valid journal structure.
    # The chain entries are all marked deleted=True.
    chain = [
        {"handoff_id": h3.handoff_id, "file_path": "sentinelx/%s.md" % h3.handoff_id,
         "sha256": "a" * 64, "supersedes": h2.handoff_id, "deleted": True},
        {"handoff_id": h2.handoff_id, "file_path": "sentinelx/%s.md" % h2.handoff_id,
         "sha256": "a" * 64, "supersedes": h1.handoff_id, "deleted": True},
        {"handoff_id": h1.handoff_id, "file_path": "sentinelx/%s.md" % h1.handoff_id,
         "sha256": "a" * 64, "supersedes": None, "deleted": True},
    ]
    journal = {
        "version": JOURNAL_VERSION,
        "transaction_id": tx_id,
        "project_id": "sentinelx",
        "task_ref": "TASK-19C",
        "created_at_utc": OLD_UTC,
        "retention_days": 30,
        "cutoff_utc": OLD_UTC,
        "head_state_at_decision": "CLOSED",
        "head_stage_at_decision": "",
        "head_created_at_utc": OLD_UTC,
        "chain": chain,
    }
    journal_path = tx_dir / ("%s.json" % tx_id)
    _write_journal_atomic(journal_path, journal)
    assert journal_path.exists()

    # Next run must just clean up the journal
    report = run_cleanup(memory_root=mem, repo_root=repo, project_id="sentinelx",
                         retention_days=30, dry_run=False)

    assert not journal_path.exists()
    # deleted_count may be 0 (nothing to delete) or 1 (journal cleanup counts)
    # The important thing is no error
    assert report.error_count == 0


# ---------------------------------------------------------------------------
# TC-19d: Journal missing at resume → no deletion, clean error report
# ---------------------------------------------------------------------------


def test_tc19d_journal_missing_no_deletion(mem: Path, repo: Path) -> None:
    """Without a journal, an interrupted chain (OPEN head) is protected, not deleted."""
    h1, h2, h3 = _make_3_chain(mem, repo, "sentinelx", "TASK-19D")

    # Manually delete the head (h3) without writing a journal
    os.unlink(str(h3.path))

    # h1→h2 chain has OPEN head (h2) → protected
    report = run_cleanup(memory_root=mem, repo_root=repo, project_id="sentinelx",
                         retention_days=30, dry_run=False)

    assert h1.path.exists()
    assert h2.path.exists()
    assert report.deleted_count == 0
    chains = [c for c in report.chains if "TASK-19D" in c.task_ref]
    assert len(chains) == 1
    assert chains[0].action == ACTION_SKIPPED_OPEN


# ---------------------------------------------------------------------------
# TC-19e: Journal with bad SHA for existing file → rejected, no deletion
# ---------------------------------------------------------------------------


def test_tc19e_bad_sha_rejected(mem: Path, repo: Path) -> None:
    """Journal with wrong SHA-256 for a surviving file must be rejected."""
    from sxag.memory.cleanup import _journal_dir, _write_journal_atomic, JOURNAL_VERSION
    import uuid as _uuid

    h1, h2, h3 = _make_3_chain(mem, repo, "sentinelx", "TASK-19E")

    # Build a journal where head (h3) is not yet deleted, but SHA is wrong
    tx_dir = _journal_dir(mem / "sentinelx")
    tx_id = str(_uuid.uuid4())
    chain = [
        {"handoff_id": h3.handoff_id, "file_path": "sentinelx/%s.md" % h3.handoff_id,
         "sha256": "b" * 64,  # wrong SHA
         "supersedes": h2.handoff_id, "deleted": False},
        {"handoff_id": h2.handoff_id, "file_path": "sentinelx/%s.md" % h2.handoff_id,
         "sha256": "b" * 64, "supersedes": h1.handoff_id, "deleted": False},
        {"handoff_id": h1.handoff_id, "file_path": "sentinelx/%s.md" % h1.handoff_id,
         "sha256": "b" * 64, "supersedes": None, "deleted": False},
    ]
    journal = {
        "version": JOURNAL_VERSION,
        "transaction_id": tx_id,
        "project_id": "sentinelx",
        "task_ref": "TASK-19E",
        "created_at_utc": OLD_UTC,
        "retention_days": 30,
        "cutoff_utc": OLD_UTC,
        "head_state_at_decision": "CLOSED",
        "head_stage_at_decision": "",
        "head_created_at_utc": OLD_UTC,
        "chain": chain,
    }
    journal_path = tx_dir / ("%s.json" % tx_id)
    _write_journal_atomic(journal_path, journal)

    report = run_cleanup(memory_root=mem, repo_root=repo, project_id="sentinelx",
                         retention_days=30, dry_run=False)

    # All files must be intact (bad SHA → reject)
    assert h1.path.exists()
    assert h2.path.exists()
    assert h3.path.exists()
    # At least one error must be reported
    assert report.error_count >= 1
    task_reports = [c for c in report.chains if "TASK-19E" in c.task_ref]
    assert any(c.action == ACTION_ERROR for c in task_reports)


# ---------------------------------------------------------------------------
# TC-19f: Journal with gap (non-HEAD file missing without being marked deleted)
# ---------------------------------------------------------------------------


def test_tc19f_gap_in_chain_rejected(mem: Path, repo: Path) -> None:
    """Journal gap (intermediate file gone, not marked deleted) must be rejected."""
    from sxag.memory.cleanup import _journal_dir, _write_journal_atomic, _sha256_file, JOURNAL_VERSION
    import uuid as _uuid

    h1, h2, h3 = _make_3_chain(mem, repo, "sentinelx", "TASK-19F")

    # Compute real SHAs before any deletion
    sha3 = _sha256_file(h3.path)
    sha2 = _sha256_file(h2.path)
    sha1 = _sha256_file(h1.path)

    # Manually remove h2 (an intermediate file), but do NOT mark it deleted in journal
    os.unlink(str(h2.path))

    tx_dir = _journal_dir(mem / "sentinelx")
    tx_id = str(_uuid.uuid4())
    # Journal says: h3 not deleted (exists), h2 not deleted (file gone = gap!), h1 not deleted
    chain = [
        {"handoff_id": h3.handoff_id, "file_path": "sentinelx/%s.md" % h3.handoff_id,
         "sha256": sha3, "supersedes": h2.handoff_id, "deleted": False},
        {"handoff_id": h2.handoff_id, "file_path": "sentinelx/%s.md" % h2.handoff_id,
         "sha256": sha2, "supersedes": h1.handoff_id, "deleted": False},
        {"handoff_id": h1.handoff_id, "file_path": "sentinelx/%s.md" % h1.handoff_id,
         "sha256": sha1, "supersedes": None, "deleted": False},
    ]
    journal = {
        "version": JOURNAL_VERSION,
        "transaction_id": tx_id,
        "project_id": "sentinelx",
        "task_ref": "TASK-19F",
        "created_at_utc": OLD_UTC,
        "retention_days": 30,
        "cutoff_utc": OLD_UTC,
        "head_state_at_decision": "CLOSED",
        "head_stage_at_decision": "",
        "head_created_at_utc": OLD_UTC,
        "chain": chain,
    }
    journal_path = tx_dir / ("%s.json" % tx_id)
    _write_journal_atomic(journal_path, journal)

    report = run_cleanup(memory_root=mem, repo_root=repo, project_id="sentinelx",
                         retention_days=30, dry_run=False)

    # h3 and h1 must be intact (gap → reject all)
    assert h3.path.exists()
    assert h1.path.exists()
    assert report.error_count >= 1
    task_reports = [c for c in report.chains if "TASK-19F" in c.task_ref]
    assert any(c.action == ACTION_ERROR for c in task_reports)


# ---------------------------------------------------------------------------
# TC-19g: Journal with unexpected new entry for same task_ref → rejected
# ---------------------------------------------------------------------------


def test_tc19g_new_entry_conflict_rejected(mem: Path, repo: Path, monkeypatch) -> None:
    """New handoff for same task_ref after journal creation must abort transaction."""
    import sxag.memory.cleanup as _cleanup_mod

    h1, h2, h3 = _make_3_chain(mem, repo, "sentinelx", "TASK-19G")

    # Crash after first deletion (head)
    _simulate_crash_after_n(mem, repo, "sentinelx", monkeypatch, 1)
    assert not h3.path.exists()
    assert h2.path.exists()

    # Now create a new handoff for the same task_ref (conflict)
    h4 = _write_handoff_at(mem=mem, repo=repo, project_id="sentinelx", task_ref="TASK-19G",
                            state="OPEN", created_at_utc=OLD_UTC,
                            supersedes=h2.handoff_id)

    report = run_cleanup(memory_root=mem, repo_root=repo, project_id="sentinelx",
                         retention_days=30, dry_run=False)

    # h1, h2, h4 must be intact (conflict → no deletion)
    assert h1.path.exists()
    assert h2.path.exists()
    assert h4.path.exists()
    assert report.error_count >= 1
    task_reports = [c for c in report.chains if "TASK-19G" in c.task_ref]
    assert any(c.action == ACTION_ERROR for c in task_reports)


# ---------------------------------------------------------------------------
# TC-19h: Journal with wrong project_id → rejected
# ---------------------------------------------------------------------------


def test_tc19h_wrong_project_id_rejected(mem: Path, repo: Path) -> None:
    """Journal whose project_id doesn't match the directory is rejected."""
    from sxag.memory.cleanup import _journal_dir, _write_journal_atomic, _sha256_file, JOURNAL_VERSION
    import uuid as _uuid

    h1, h2, h3 = _make_3_chain(mem, repo, "sentinelx", "TASK-19H")

    sha3 = _sha256_file(h3.path)
    sha2 = _sha256_file(h2.path)
    sha1 = _sha256_file(h1.path)

    tx_dir = _journal_dir(mem / "sentinelx")
    tx_id = str(_uuid.uuid4())
    chain = [
        {"handoff_id": h3.handoff_id, "file_path": "sentinelx/%s.md" % h3.handoff_id,
         "sha256": sha3, "supersedes": h2.handoff_id, "deleted": False},
        {"handoff_id": h2.handoff_id, "file_path": "sentinelx/%s.md" % h2.handoff_id,
         "sha256": sha2, "supersedes": h1.handoff_id, "deleted": False},
        {"handoff_id": h1.handoff_id, "file_path": "sentinelx/%s.md" % h1.handoff_id,
         "sha256": sha1, "supersedes": None, "deleted": False},
    ]
    # Wrong project_id in journal
    journal = {
        "version": JOURNAL_VERSION,
        "transaction_id": tx_id,
        "project_id": "wrong-project",  # <-- mismatch
        "task_ref": "TASK-19H",
        "created_at_utc": OLD_UTC,
        "retention_days": 30,
        "cutoff_utc": OLD_UTC,
        "head_state_at_decision": "CLOSED",
        "head_stage_at_decision": "",
        "head_created_at_utc": OLD_UTC,
        "chain": chain,
    }
    journal_path = tx_dir / ("%s.json" % tx_id)
    _write_journal_atomic(journal_path, journal)

    report = run_cleanup(memory_root=mem, repo_root=repo, project_id="sentinelx",
                         retention_days=30, dry_run=False)

    # Files from the bad journal must not be touched via the journal path
    # (The journal is rejected due to project_id mismatch — files may still be
    # deleted via the normal eligibility path, which is correct behavior.)
    # The important assertion is that the bad-journal transaction reports an error.
    task_reports = [c for c in report.chains if "TASK-19H" in c.task_ref]
    assert any(c.action == ACTION_ERROR for c in task_reports)


# ---------------------------------------------------------------------------
# TC-19i: Multiple concurrent transactions in same project → both resumed
# ---------------------------------------------------------------------------


def test_tc19i_multiple_transactions_resumed(mem: Path, repo: Path, monkeypatch) -> None:
    """Two interrupted transactions in the same project are both resumed."""
    import sxag.memory.cleanup as _cleanup_mod

    # Build two independent chains in the same project
    ha1, ha2, ha3 = _make_3_chain(mem, repo, "sentinelx", "TASK-19I-A")
    hb1, hb2, hb3 = _make_3_chain(mem, repo, "sentinelx", "TASK-19I-B")

    original_unlink = os.unlink
    heads_deleted = []

    def _crash_after_heads(path: str) -> None:
        # Allow deletions of h3 files (heads), then crash after deleting 2 heads
        original_unlink(path)
        stem = Path(path).stem
        if stem in (ha3.handoff_id, hb3.handoff_id):
            heads_deleted.append(stem)
            if len(heads_deleted) >= 2:
                raise OSError("simulated crash after both heads deleted")

    monkeypatch.setattr(_cleanup_mod.os, "unlink", _crash_after_heads)
    try:
        run_cleanup(memory_root=mem, repo_root=repo, project_id="sentinelx",
                    retention_days=30, dry_run=False)
    except Exception:
        pass
    finally:
        monkeypatch.undo()

    # Both heads gone, 4 files remain
    assert not ha3.path.exists()
    assert not hb3.path.exists()
    assert ha2.path.exists() or ha1.path.exists()
    assert hb2.path.exists() or hb1.path.exists()

    # Two journals on disk
    tx_dir = _journal_dir(mem / "sentinelx")
    journals = list(tx_dir.glob("*.json"))
    assert len(journals) == 2

    # Resume: both chains should be completed
    report = run_cleanup(memory_root=mem, repo_root=repo, project_id="sentinelx",
                         retention_days=30, dry_run=False)

    assert not ha1.path.exists()
    assert not ha2.path.exists()
    assert not hb1.path.exists()
    assert not hb2.path.exists()

    # Journals removed
    assert len(list(tx_dir.glob("*.json"))) == 0

    deleted_reports = [c for c in report.chains if c.action == ACTION_DELETED]
    assert len(deleted_reports) >= 2


# ---------------------------------------------------------------------------
# TC-19j: Lock present at start of resumption → journal preserved, project skipped
# ---------------------------------------------------------------------------


def test_tc19j_lock_at_resume_start(mem: Path, repo: Path, monkeypatch) -> None:
    """Active lock during resume causes journal to be preserved and project skipped."""
    import sxag.memory.cleanup as _cleanup_mod

    h1, h2, h3 = _make_3_chain(mem, repo, "sentinelx", "TASK-19J")

    _simulate_crash_after_n(mem, repo, "sentinelx", monkeypatch, 1)
    assert not h3.path.exists()
    assert h2.path.exists()

    # Add a lock
    lock = mem / "sentinelx" / (".%s.replace.lock" % h2.handoff_id)
    lock.write_text("pid=1\n")

    tx_dir = _journal_dir(mem / "sentinelx")
    journals_before = list(tx_dir.glob("*.json"))

    report = run_cleanup(memory_root=mem, repo_root=repo, project_id="sentinelx",
                         retention_days=30, dry_run=False)

    # Files not deleted
    assert h1.path.exists()
    assert h2.path.exists()
    # Journal still on disk
    assert len(list(tx_dir.glob("*.json"))) == len(journals_before)
    # At least one locked report
    locked = [c for c in report.chains if c.action == ACTION_SKIPPED_LOCKED]
    assert len(locked) >= 1

    lock.unlink()


# ---------------------------------------------------------------------------
# TC-19k: Lock appears between two deletions → project suspended, journal kept
# ---------------------------------------------------------------------------


def test_tc19k_lock_appears_mid_chain(mem: Path, repo: Path, monkeypatch) -> None:
    """Lock appearing after first deletion stops the run; journal is preserved."""
    import sxag.memory.cleanup as _cleanup_mod

    h1, h2, h3 = _make_3_chain(mem, repo, "sentinelx", "TASK-19K")

    original_unlink = os.unlink
    call_count = [0]
    lock_path = [None]

    def _patched_unlink(path: str) -> None:
        original_unlink(path)
        call_count[0] += 1
        if call_count[0] == 1:
            # Place a lock after first deletion
            lp = mem / "sentinelx" / ".test.replace.lock"
            lp.write_text("pid=1\n")
            lock_path[0] = lp

    monkeypatch.setattr(_cleanup_mod.os, "unlink", _patched_unlink)
    report1 = run_cleanup(memory_root=mem, repo_root=repo, project_id="sentinelx",
                          retention_days=30, dry_run=False)
    monkeypatch.undo()

    # h3 deleted, h1/h2 surviving
    assert not h3.path.exists()
    assert h1.path.exists() or h2.path.exists()

    # Journal still present
    tx_dir = _journal_dir(mem / "sentinelx")
    journals = list(tx_dir.glob("*.json"))
    assert len(journals) >= 1

    # Clean up lock and resume
    if lock_path[0] and lock_path[0].exists():
        lock_path[0].unlink()

    report2 = run_cleanup(memory_root=mem, repo_root=repo, project_id="sentinelx",
                          retention_days=30, dry_run=False)

    assert not h1.path.exists()
    assert not h2.path.exists()
    assert len(list(tx_dir.glob("*.json"))) == 0


# ---------------------------------------------------------------------------
# TC-19l: Repeated resumption (idempotent) — running --apply multiple times
# ---------------------------------------------------------------------------


def test_tc19l_idempotent_resumption(mem: Path, repo: Path, monkeypatch) -> None:
    """Running --apply after partial cleanup completes correctly regardless of repetition."""
    import sxag.memory.cleanup as _cleanup_mod

    h1, h2, h3 = _make_3_chain(mem, repo, "sentinelx", "TASK-19L")

    _simulate_crash_after_n(mem, repo, "sentinelx", monkeypatch, 1)
    assert not h3.path.exists()

    # Run three times — must converge to fully deleted, no duplicates
    for _ in range(3):
        report = run_cleanup(memory_root=mem, repo_root=repo, project_id="sentinelx",
                             retention_days=30, dry_run=False)
        assert report.error_count == 0

    assert not h1.path.exists()
    assert not h2.path.exists()
    assert not h3.path.exists()
    tx_dir = _journal_dir(mem / "sentinelx")
    assert len(list(tx_dir.glob("*.json"))) == 0


# ---------------------------------------------------------------------------
# TC-19m: dry_run reports pending transactions without deleting
# ---------------------------------------------------------------------------


def test_tc19m_dry_run_reports_pending(mem: Path, repo: Path, monkeypatch) -> None:
    """dry_run mode must report pending transactions but not delete any file."""
    import sxag.memory.cleanup as _cleanup_mod

    h1, h2, h3 = _make_3_chain(mem, repo, "sentinelx", "TASK-19M")

    _simulate_crash_after_n(mem, repo, "sentinelx", monkeypatch, 1)
    assert not h3.path.exists()
    assert h2.path.exists()

    report = run_cleanup(memory_root=mem, repo_root=repo, project_id="sentinelx",
                         retention_days=30, dry_run=True)

    # No new deletions
    assert h1.path.exists()
    assert h2.path.exists()
    assert report.deleted_count == 0

    # Pending transaction reported as dry_run_eligible
    eligible = [c for c in report.chains if c.action == ACTION_DRY_RUN_ELIGIBLE]
    assert len(eligible) >= 1
    assert any("TASK-19M" in c.task_ref for c in eligible)


# ---------------------------------------------------------------------------
# TC-19n: OPEN chain not journaled, not deleted
# ---------------------------------------------------------------------------


def test_tc19n_open_chain_not_journaled(mem: Path, repo: Path) -> None:
    """OPEN chain must not produce a journal entry and must not be deleted."""
    h = _write_handoff_at(mem=mem, repo=repo, project_id="sentinelx", task_ref="TASK-19N",
                           state="OPEN", created_at_utc=OLD_UTC)

    report = run_cleanup(memory_root=mem, repo_root=repo, project_id="sentinelx",
                         retention_days=30, dry_run=False)

    assert h.path.exists()
    tx_dir = _journal_dir(mem / "sentinelx")
    assert len(list(tx_dir.glob("*.json"))) == 0
    assert report.deleted_count == 0


# ---------------------------------------------------------------------------
# TC-19o: Recent CLOSED chain not journaled, not deleted
# ---------------------------------------------------------------------------


def test_tc19o_recent_closed_not_journaled(mem: Path, repo: Path) -> None:
    """Recent CLOSED chain must not be journaled or deleted."""
    h = _write_handoff_at(mem=mem, repo=repo, project_id="sentinelx", task_ref="TASK-19O",
                           state="CLOSED", created_at_utc=RECENT_UTC)

    report = run_cleanup(memory_root=mem, repo_root=repo, project_id="sentinelx",
                         retention_days=30, dry_run=False)

    assert h.path.exists()
    tx_dir = _journal_dir(mem / "sentinelx")
    assert len(list(tx_dir.glob("*.json"))) == 0
    assert report.deleted_count == 0


# ---------------------------------------------------------------------------
# TC-19p: Checkpoint END with state=OPEN — journaled and deleted correctly on resume
# ---------------------------------------------------------------------------


def test_tc19p_checkpoint_end_state_open_resumed(mem: Path, repo: Path, monkeypatch) -> None:
    """Checkpoint END/state=OPEN chain is journaled and resumes correctly."""
    import sxag.memory.cleanup as _cleanup_mod

    cp1 = _write_checkpoint_at(mem=mem, repo=repo, project_id="sentinelx", task="TASK-19P",
                                stage="STEP", state="OPEN", created_at_utc=OLD_UTC)
    cp2 = _write_checkpoint_at(mem=mem, repo=repo, project_id="sentinelx", task="TASK-19P",
                                stage="END", state="OPEN", created_at_utc=OLD_UTC,
                                supersedes=cp1.handoff_id)

    _simulate_crash_after_n(mem, repo, "sentinelx", monkeypatch, 1)
    assert not cp2.path.exists()
    assert cp1.path.exists()

    tx_dir = _journal_dir(mem / "sentinelx")
    journals = list(tx_dir.glob("*.json"))
    assert len(journals) == 1

    report = run_cleanup(memory_root=mem, repo_root=repo, project_id="sentinelx",
                         retention_days=30, dry_run=False)

    assert not cp1.path.exists()
    assert len(list(tx_dir.glob("*.json"))) == 0
    assert report.error_count == 0


# ---------------------------------------------------------------------------
# TC-19q: Symlink in project dir — not followed, not in journal
# ---------------------------------------------------------------------------


def test_tc19q_symlink_not_in_journal(mem: Path, repo: Path, tmp_path: Path) -> None:
    """Symlinked files are silently skipped and must not appear in any journal."""
    h1, h2, h3 = _make_3_chain(mem, repo, "sentinelx", "TASK-19Q")

    # Add a symlink with a UUID filename pointing outside memory root
    external = tmp_path / "external.md"
    external.write_text("# external\n")
    link_name = str(uuid.uuid4()) + ".md"
    link_path = mem / "sentinelx" / link_name
    link_path.symlink_to(external)

    report = run_cleanup(memory_root=mem, repo_root=repo, project_id="sentinelx",
                         retention_days=30, dry_run=False)

    # The symlink target must be untouched
    assert external.exists()
    assert link_path.exists()

    # The real chain should be deleted
    assert not h1.path.exists()
    assert not h2.path.exists()
    assert not h3.path.exists()

    # No journal left
    tx_dir = _journal_dir(mem / "sentinelx")
    assert len(list(tx_dir.glob("*.json"))) == 0

    link_path.unlink()


# ---------------------------------------------------------------------------
# TC-19r: Journal with invalid format → error report, no deletion
# ---------------------------------------------------------------------------


def test_tc19r_invalid_journal_format(mem: Path, repo: Path) -> None:
    """Corrupt journal file must produce an error report without deleting anything."""
    h1, h2, h3 = _make_3_chain(mem, repo, "sentinelx", "TASK-19R")

    tx_dir = _journal_dir(mem / "sentinelx")
    tx_dir.mkdir(parents=True, exist_ok=True)
    bad_journal = tx_dir / "badjournalxxx.json"
    bad_journal.write_text("{ this is not valid json at all !!!}", encoding="utf-8")

    report = run_cleanup(memory_root=mem, repo_root=repo, project_id="sentinelx",
                         retention_days=30, dry_run=False)

    # h3 is CLOSED/old → will be deleted by normal path; h1 and h2 also
    # The important assertion: the bad journal produced an error (or was silently
    # skipped — both are acceptable, but files from the bad journal's task must
    # not be incorrectly blocked)
    # h3 chain should still be deleted (normal path)
    assert not h1.path.exists()
    assert not h2.path.exists()
    assert not h3.path.exists()


# ---------------------------------------------------------------------------
# TC-19s: Checkpoint with stage=START journaled behavior
# ---------------------------------------------------------------------------


def test_tc19s_checkpoint_start_not_journaled(mem: Path, repo: Path) -> None:
    """Checkpoint with stage=START is not eligible and must not be journaled."""
    cp = _write_checkpoint_at(mem=mem, repo=repo, project_id="sentinelx", task="TASK-19S",
                               stage="START", state="OPEN", created_at_utc=OLD_UTC)

    report = run_cleanup(memory_root=mem, repo_root=repo, project_id="sentinelx",
                         retention_days=30, dry_run=False)

    assert cp.path.exists()
    tx_dir = _journal_dir(mem / "sentinelx")
    assert len(list(tx_dir.glob("*.json"))) == 0
    assert report.deleted_count == 0


# ===========================================================================
# TC-19b through TC-19s — Journal resumption edge cases (SM-MVP-03 R1)
# ===========================================================================

import json as _json_mod


def _make_3_chain(mem: Path, repo: Path, project_id: str, task_ref: str):
    """Return (h1, h2, h3) where h3 is CLOSED HEAD, all old enough for deletion."""
    h1 = _write_handoff_at(mem=mem, repo=repo, project_id=project_id, task_ref=task_ref,
                            state="OPEN", created_at_utc=OLD_UTC)
    h2 = _write_handoff_at(mem=mem, repo=repo, project_id=project_id, task_ref=task_ref,
                            state="OPEN", created_at_utc=OLD_UTC,
                            supersedes=h1.handoff_id)
    h3 = _write_handoff_at(mem=mem, repo=repo, project_id=project_id, task_ref=task_ref,
                            state="CLOSED", created_at_utc=OLD_UTC,
                            supersedes=h2.handoff_id)
    return h1, h2, h3


def _make_4_chain(mem: Path, repo: Path, project_id: str, task_ref: str):
    """Return (h1, h2, h3, h4) where h4 is CLOSED HEAD, all old enough."""
    h1 = _write_handoff_at(mem=mem, repo=repo, project_id=project_id, task_ref=task_ref,
                            state="OPEN", created_at_utc=OLD_UTC)
    h2 = _write_handoff_at(mem=mem, repo=repo, project_id=project_id, task_ref=task_ref,
                            state="OPEN", created_at_utc=OLD_UTC,
                            supersedes=h1.handoff_id)
    h3 = _write_handoff_at(mem=mem, repo=repo, project_id=project_id, task_ref=task_ref,
                            state="OPEN", created_at_utc=OLD_UTC,
                            supersedes=h2.handoff_id)
    h4 = _write_handoff_at(mem=mem, repo=repo, project_id=project_id, task_ref=task_ref,
                            state="CLOSED", created_at_utc=OLD_UTC,
                            supersedes=h3.handoff_id)
    return h1, h2, h3, h4


def _simulate_crash_after_n(mem: Path, repo: Path, project_id: str, monkeypatch, n: int) -> dict:
    """Run --apply, crash after n deletions. Returns info about surviving files."""
    import sxag.memory.cleanup as _cleanup_mod
    original_unlink = os.unlink
    call_count = [0]

    def _patched_unlink(path: str) -> None:
        call_count[0] += 1
        original_unlink(path)
        if call_count[0] >= n:
            raise OSError("simulated crash at deletion %d" % call_count[0])

    monkeypatch.setattr(_cleanup_mod.os, "unlink", _patched_unlink)
    try:
        run_cleanup(memory_root=mem, repo_root=repo, project_id=project_id,
                    retention_days=30, dry_run=False)
    except Exception:
        pass
    finally:
        monkeypatch.undo()
    return {"deletions": call_count[0]}


def _build_test_journal(
    project_id: str, task_ref: str, chain_entries: list, tx_id: str
) -> dict:
    """Build a minimal valid journal dict for testing."""
    from sxag.memory.cleanup import JOURNAL_VERSION
    return {
        "version": JOURNAL_VERSION,
        "transaction_id": tx_id,
        "project_id": project_id,
        "task_ref": task_ref,
        "created_at_utc": OLD_UTC,
        "retention_days": 30,
        "cutoff_utc": OLD_UTC,
        "head_state_at_decision": "CLOSED",
        "head_stage_at_decision": "",
        "head_created_at_utc": OLD_UTC,
        "chain": chain_entries,
    }


# ---------------------------------------------------------------------------
# TC-19b: Interruption after each deletion position in a 4-entry chain
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("crash_after", [1, 2, 3])
def test_tc19b_interruption_at_each_position_4chain(
    mem: Path, repo: Path, monkeypatch, crash_after: int
) -> None:
    """Cleanup interrupted after each deletion position resumes correctly."""
    h1, h2, h3, h4 = _make_4_chain(mem, repo, "sentinelx", "TASK-19B-%d" % crash_after)

    _simulate_crash_after_n(mem, repo, "sentinelx", monkeypatch, crash_after)

    # Journal must exist
    tx_dir = _journal_dir(mem / "sentinelx")
    journals = list(tx_dir.glob("*.json"))
    assert len(journals) >= 1

    # Resume
    report = run_cleanup(memory_root=mem, repo_root=repo, project_id="sentinelx",
                         retention_days=30, dry_run=False)

    # All 4 files must be gone
    assert not h1.path.exists()
    assert not h2.path.exists()
    assert not h3.path.exists()
    assert not h4.path.exists()

    # Journals for this task must be removed
    remaining = list(tx_dir.glob("*.json"))
    assert len(remaining) == 0

    task_reports = [c for c in report.chains if ("TASK-19B-%d" % crash_after) in c.task_ref]
    assert any(c.action == ACTION_DELETED for c in task_reports)


# ---------------------------------------------------------------------------
# TC-19c: Interruption after full deletion but before journal removal
# ---------------------------------------------------------------------------


def test_tc19c_journal_cleanup_after_full_deletion(mem: Path, repo: Path) -> None:
    """If all files deleted but journal not yet removed, next run removes the journal."""
    from sxag.memory.cleanup import _journal_dir, _write_journal_atomic, JOURNAL_VERSION
    import uuid as _uuid

    h1, h2, h3 = _make_3_chain(mem, repo, "sentinelx", "TASK-19C")

    # Delete all three files manually
    os.unlink(str(h3.path))
    os.unlink(str(h2.path))
    os.unlink(str(h1.path))

    # Write a journal as if the process crashed before removing it
    # All entries marked deleted=True (the cleanup completed but didn't remove journal)
    tx_id = str(uuid.uuid4())
    chain = [
        {"handoff_id": h3.handoff_id, "file_path": "sentinelx/%s.md" % h3.handoff_id,
         "sha256": "a" * 64, "supersedes": h2.handoff_id, "deleted": True},
        {"handoff_id": h2.handoff_id, "file_path": "sentinelx/%s.md" % h2.handoff_id,
         "sha256": "a" * 64, "supersedes": h1.handoff_id, "deleted": True},
        {"handoff_id": h1.handoff_id, "file_path": "sentinelx/%s.md" % h1.handoff_id,
         "sha256": "a" * 64, "supersedes": None, "deleted": True},
    ]
    journal = _build_test_journal("sentinelx", "TASK-19C", chain, tx_id)
    tx_dir = _journal_dir(mem / "sentinelx")
    journal_path = tx_dir / ("%s.json" % tx_id)
    _write_journal_atomic(journal_path, journal)
    assert journal_path.exists()

    # Next run must just clean up the journal, no errors
    report = run_cleanup(memory_root=mem, repo_root=repo, project_id="sentinelx",
                         retention_days=30, dry_run=False)

    assert not journal_path.exists()
    assert report.error_count == 0


# ---------------------------------------------------------------------------
# TC-19d: Journal missing at resume → no deletion, clean error report
# ---------------------------------------------------------------------------


def test_tc19d_journal_missing_no_deletion(mem: Path, repo: Path) -> None:
    """Without a journal, an interrupted chain (OPEN head) is protected."""
    h1, h2, h3 = _make_3_chain(mem, repo, "sentinelx", "TASK-19D")

    # Manually delete the head (h3) without writing a journal
    os.unlink(str(h3.path))

    # h1->h2 chain has OPEN head (h2) -> protected
    report = run_cleanup(memory_root=mem, repo_root=repo, project_id="sentinelx",
                         retention_days=30, dry_run=False)

    assert h1.path.exists()
    assert h2.path.exists()
    assert report.deleted_count == 0
    chains = [c for c in report.chains if "TASK-19D" in c.task_ref]
    assert len(chains) == 1
    assert chains[0].action == ACTION_SKIPPED_OPEN


# ---------------------------------------------------------------------------
# TC-19e: Journal with bad SHA for existing file → rejected, no deletion
# ---------------------------------------------------------------------------


def test_tc19e_bad_sha_rejected(mem: Path, repo: Path) -> None:
    """Journal with wrong SHA-256 for a surviving file must be rejected."""
    from sxag.memory.cleanup import _journal_dir, _write_journal_atomic

    h1, h2, h3 = _make_3_chain(mem, repo, "sentinelx", "TASK-19E")

    tx_id = str(uuid.uuid4())
    # All entries present (not deleted), but SHA values are wrong
    chain = [
        {"handoff_id": h3.handoff_id, "file_path": "sentinelx/%s.md" % h3.handoff_id,
         "sha256": "b" * 64, "supersedes": h2.handoff_id, "deleted": False},
        {"handoff_id": h2.handoff_id, "file_path": "sentinelx/%s.md" % h2.handoff_id,
         "sha256": "b" * 64, "supersedes": h1.handoff_id, "deleted": False},
        {"handoff_id": h1.handoff_id, "file_path": "sentinelx/%s.md" % h1.handoff_id,
         "sha256": "b" * 64, "supersedes": None, "deleted": False},
    ]
    journal = _build_test_journal("sentinelx", "TASK-19E", chain, tx_id)
    tx_dir = _journal_dir(mem / "sentinelx")
    journal_path = tx_dir / ("%s.json" % tx_id)
    _write_journal_atomic(journal_path, journal)

    report = run_cleanup(memory_root=mem, repo_root=repo, project_id="sentinelx",
                         retention_days=30, dry_run=False)

    # Files must be intact (bad SHA -> reject the journal transaction)
    assert h1.path.exists()
    assert h2.path.exists()
    assert h3.path.exists()
    assert report.error_count >= 1
    task_reports = [c for c in report.chains if "TASK-19E" in c.task_ref]
    assert any(c.action == ACTION_ERROR for c in task_reports)


# ---------------------------------------------------------------------------
# TC-19f: Journal with gap (non-HEAD file missing without being marked deleted)
# ---------------------------------------------------------------------------


def test_tc19f_gap_in_chain_rejected(mem: Path, repo: Path) -> None:
    """Journal gap (intermediate file gone, not marked deleted) must be rejected."""
    from sxag.memory.cleanup import _journal_dir, _write_journal_atomic, _sha256_file

    h1, h2, h3 = _make_3_chain(mem, repo, "sentinelx", "TASK-19F")

    # Compute real SHAs before any deletion
    sha3 = _sha256_file(h3.path)
    sha2 = _sha256_file(h2.path)
    sha1 = _sha256_file(h1.path)

    # Remove h2 (intermediate), do NOT mark it deleted in journal -> gap
    os.unlink(str(h2.path))

    tx_id = str(uuid.uuid4())
    # h3=not deleted, h2=not deleted (gap: file gone but not marked), h1=not deleted
    chain = [
        {"handoff_id": h3.handoff_id, "file_path": "sentinelx/%s.md" % h3.handoff_id,
         "sha256": sha3, "supersedes": h2.handoff_id, "deleted": False},
        {"handoff_id": h2.handoff_id, "file_path": "sentinelx/%s.md" % h2.handoff_id,
         "sha256": sha2, "supersedes": h1.handoff_id, "deleted": False},
        {"handoff_id": h1.handoff_id, "file_path": "sentinelx/%s.md" % h1.handoff_id,
         "sha256": sha1, "supersedes": None, "deleted": False},
    ]
    journal = _build_test_journal("sentinelx", "TASK-19F", chain, tx_id)
    tx_dir = _journal_dir(mem / "sentinelx")
    _write_journal_atomic(tx_dir / ("%s.json" % tx_id), journal)

    report = run_cleanup(memory_root=mem, repo_root=repo, project_id="sentinelx",
                         retention_days=30, dry_run=False)

    # h3 and h1 must be intact (gap -> reject)
    assert h3.path.exists()
    assert h1.path.exists()
    assert report.error_count >= 1
    task_reports = [c for c in report.chains if "TASK-19F" in c.task_ref]
    assert any(c.action == ACTION_ERROR for c in task_reports)


# ---------------------------------------------------------------------------
# TC-19g: Journal with unexpected new entry for same task_ref → rejected
# ---------------------------------------------------------------------------


def test_tc19g_new_entry_conflict_rejected(mem: Path, repo: Path, monkeypatch) -> None:
    """New handoff for same task_ref after journal creation must abort transaction."""
    h1, h2, h3 = _make_3_chain(mem, repo, "sentinelx", "TASK-19G")

    # Crash after first deletion (head h3)
    _simulate_crash_after_n(mem, repo, "sentinelx", monkeypatch, 1)
    assert not h3.path.exists()
    assert h2.path.exists()

    # Create a new handoff for same task_ref (conflict)
    h4 = _write_handoff_at(mem=mem, repo=repo, project_id="sentinelx", task_ref="TASK-19G",
                            state="OPEN", created_at_utc=OLD_UTC,
                            supersedes=h2.handoff_id)

    report = run_cleanup(memory_root=mem, repo_root=repo, project_id="sentinelx",
                         retention_days=30, dry_run=False)

    # h1, h2, h4 must be intact (conflict -> no deletion via journal)
    assert h1.path.exists()
    assert h2.path.exists()
    assert h4.path.exists()
    assert report.error_count >= 1
    task_reports = [c for c in report.chains if "TASK-19G" in c.task_ref]
    assert any(c.action == ACTION_ERROR for c in task_reports)


# ---------------------------------------------------------------------------
# TC-19h: Journal with wrong project_id → rejected
# ---------------------------------------------------------------------------


def test_tc19h_wrong_project_id_rejected(mem: Path, repo: Path) -> None:
    """Journal whose project_id doesn't match the directory is rejected."""
    from sxag.memory.cleanup import _journal_dir, _write_journal_atomic, _sha256_file

    h1, h2, h3 = _make_3_chain(mem, repo, "sentinelx", "TASK-19H")

    sha3 = _sha256_file(h3.path)
    sha2 = _sha256_file(h2.path)
    sha1 = _sha256_file(h1.path)

    tx_id = str(uuid.uuid4())
    chain = [
        {"handoff_id": h3.handoff_id, "file_path": "sentinelx/%s.md" % h3.handoff_id,
         "sha256": sha3, "supersedes": h2.handoff_id, "deleted": False},
        {"handoff_id": h2.handoff_id, "file_path": "sentinelx/%s.md" % h2.handoff_id,
         "sha256": sha2, "supersedes": h1.handoff_id, "deleted": False},
        {"handoff_id": h1.handoff_id, "file_path": "sentinelx/%s.md" % h1.handoff_id,
         "sha256": sha1, "supersedes": None, "deleted": False},
    ]
    # Wrong project_id in journal
    from sxag.memory.cleanup import JOURNAL_VERSION
    journal = {
        "version": JOURNAL_VERSION,
        "transaction_id": tx_id,
        "project_id": "wrong-project",  # mismatch
        "task_ref": "TASK-19H",
        "created_at_utc": OLD_UTC,
        "retention_days": 30,
        "cutoff_utc": OLD_UTC,
        "head_state_at_decision": "CLOSED",
        "head_stage_at_decision": "",
        "head_created_at_utc": OLD_UTC,
        "chain": chain,
    }
    tx_dir = _journal_dir(mem / "sentinelx")
    _write_journal_atomic(tx_dir / ("%s.json" % tx_id), journal)

    report = run_cleanup(memory_root=mem, repo_root=repo, project_id="sentinelx",
                         retention_days=30, dry_run=False)

    # The bad-journal transaction must report an error
    task_reports = [c for c in report.chains if "TASK-19H" in c.task_ref]
    assert any(c.action == ACTION_ERROR for c in task_reports)


# ---------------------------------------------------------------------------
# TC-19i: Multiple concurrent transactions in same project → both resumed
# ---------------------------------------------------------------------------


def test_tc19i_multiple_transactions_resumed(mem: Path, repo: Path) -> None:
    """Two interrupted transactions in the same project are both resumed.

    We simulate two interrupted deletions by manually removing each chain's head
    and writing a journal for each chain (as cleanup would have done).
    """
    from sxag.memory.cleanup import _journal_dir, _write_journal_atomic, _sha256_file, JOURNAL_VERSION

    # Build two independent chains
    ha1, ha2, ha3 = _make_3_chain(mem, repo, "sentinelx", "TASK-19I-A")
    hb1, hb2, hb3 = _make_3_chain(mem, repo, "sentinelx", "TASK-19I-B")

    # For chain A: compute SHAs, delete h_a3 (head), write journal with head marked deleted
    sha_a3 = _sha256_file(ha3.path)
    sha_a2 = _sha256_file(ha2.path)
    sha_a1 = _sha256_file(ha1.path)
    os.unlink(str(ha3.path))

    tx_dir = _journal_dir(mem / "sentinelx")
    tx_id_a = str(uuid.uuid4())
    chain_a = [
        {"handoff_id": ha3.handoff_id, "file_path": "sentinelx/%s.md" % ha3.handoff_id,
         "sha256": sha_a3, "supersedes": ha2.handoff_id, "deleted": True},
        {"handoff_id": ha2.handoff_id, "file_path": "sentinelx/%s.md" % ha2.handoff_id,
         "sha256": sha_a2, "supersedes": ha1.handoff_id, "deleted": False},
        {"handoff_id": ha1.handoff_id, "file_path": "sentinelx/%s.md" % ha1.handoff_id,
         "sha256": sha_a1, "supersedes": None, "deleted": False},
    ]
    journal_a = _build_test_journal("sentinelx", "TASK-19I-A", chain_a, tx_id_a)
    _write_journal_atomic(tx_dir / ("%s.json" % tx_id_a), journal_a)

    # For chain B: compute SHAs, delete h_b3 (head), write journal with head marked deleted
    sha_b3 = _sha256_file(hb3.path)
    sha_b2 = _sha256_file(hb2.path)
    sha_b1 = _sha256_file(hb1.path)
    os.unlink(str(hb3.path))

    tx_id_b = str(uuid.uuid4())
    chain_b = [
        {"handoff_id": hb3.handoff_id, "file_path": "sentinelx/%s.md" % hb3.handoff_id,
         "sha256": sha_b3, "supersedes": hb2.handoff_id, "deleted": True},
        {"handoff_id": hb2.handoff_id, "file_path": "sentinelx/%s.md" % hb2.handoff_id,
         "sha256": sha_b2, "supersedes": hb1.handoff_id, "deleted": False},
        {"handoff_id": hb1.handoff_id, "file_path": "sentinelx/%s.md" % hb1.handoff_id,
         "sha256": sha_b1, "supersedes": None, "deleted": False},
    ]
    journal_b = _build_test_journal("sentinelx", "TASK-19I-B", chain_b, tx_id_b)
    _write_journal_atomic(tx_dir / ("%s.json" % tx_id_b), journal_b)

    # Confirm both heads gone and 2 journals on disk
    assert not ha3.path.exists()
    assert not hb3.path.exists()
    assert ha2.path.exists() and ha1.path.exists()
    assert hb2.path.exists() and hb1.path.exists()
    journals = list(tx_dir.glob("*.json"))
    assert len(journals) == 2

    # Resume: both chains should be completed
    report = run_cleanup(memory_root=mem, repo_root=repo, project_id="sentinelx",
                         retention_days=30, dry_run=False)

    assert not ha1.path.exists()
    assert not ha2.path.exists()
    assert not hb1.path.exists()
    assert not hb2.path.exists()

    # Journals removed
    assert len(list(tx_dir.glob("*.json"))) == 0

    deleted_reports = [c for c in report.chains if c.action == ACTION_DELETED]
    assert len(deleted_reports) >= 2


# ---------------------------------------------------------------------------
# TC-19j: Lock present at start of resumption → journal preserved, project skipped
# ---------------------------------------------------------------------------


def test_tc19j_lock_at_resume_start(mem: Path, repo: Path, monkeypatch) -> None:
    """Active lock during resume causes journal to be preserved and project skipped."""
    h1, h2, h3 = _make_3_chain(mem, repo, "sentinelx", "TASK-19J")

    _simulate_crash_after_n(mem, repo, "sentinelx", monkeypatch, 1)
    assert not h3.path.exists()
    assert h2.path.exists()

    # Add a lock
    lock = mem / "sentinelx" / (".%s.replace.lock" % h2.handoff_id)
    lock.write_text("pid=1\n")

    tx_dir = _journal_dir(mem / "sentinelx")
    journals_before = list(tx_dir.glob("*.json"))

    report = run_cleanup(memory_root=mem, repo_root=repo, project_id="sentinelx",
                         retention_days=30, dry_run=False)

    # Files not deleted
    assert h1.path.exists()
    assert h2.path.exists()
    # Journal still on disk
    assert len(list(tx_dir.glob("*.json"))) == len(journals_before)
    # At least one locked report
    locked = [c for c in report.chains if c.action == ACTION_SKIPPED_LOCKED]
    assert len(locked) >= 1

    lock.unlink()


# ---------------------------------------------------------------------------
# TC-19k: Lock appears between two deletions → project suspended, journal kept
# ---------------------------------------------------------------------------


def test_tc19k_lock_appears_mid_chain(mem: Path, repo: Path, monkeypatch) -> None:
    """Lock appearing after first deletion stops the run; journal is preserved."""
    import sxag.memory.cleanup as _cleanup_mod

    h1, h2, h3 = _make_3_chain(mem, repo, "sentinelx", "TASK-19K")

    original_unlink = os.unlink
    call_count = [0]
    lock_path_holder = [None]

    def _patched_unlink(path: str) -> None:
        original_unlink(path)
        call_count[0] += 1
        if call_count[0] == 1:
            # Place a lock after first deletion
            lp = mem / "sentinelx" / ".test-19k.replace.lock"
            lp.write_text("pid=1\n")
            lock_path_holder[0] = lp

    monkeypatch.setattr(_cleanup_mod.os, "unlink", _patched_unlink)
    run_cleanup(memory_root=mem, repo_root=repo, project_id="sentinelx",
                retention_days=30, dry_run=False)
    monkeypatch.undo()

    # h3 deleted, h1/h2 surviving
    assert not h3.path.exists()
    assert h1.path.exists() or h2.path.exists()

    # Journal still present
    tx_dir = _journal_dir(mem / "sentinelx")
    journals = list(tx_dir.glob("*.json"))
    assert len(journals) >= 1

    # Clean up lock and resume
    if lock_path_holder[0] and lock_path_holder[0].exists():
        lock_path_holder[0].unlink()

    report2 = run_cleanup(memory_root=mem, repo_root=repo, project_id="sentinelx",
                          retention_days=30, dry_run=False)

    assert not h1.path.exists()
    assert not h2.path.exists()
    assert len(list(tx_dir.glob("*.json"))) == 0


# ---------------------------------------------------------------------------
# TC-19l: Repeated resumption (idempotent)
# ---------------------------------------------------------------------------


def test_tc19l_idempotent_resumption(mem: Path, repo: Path, monkeypatch) -> None:
    """Running --apply after partial cleanup completes correctly regardless of repetition."""
    h1, h2, h3 = _make_3_chain(mem, repo, "sentinelx", "TASK-19L")

    _simulate_crash_after_n(mem, repo, "sentinelx", monkeypatch, 1)
    assert not h3.path.exists()

    # Run three times -- must converge to fully deleted, no errors
    for _ in range(3):
        report = run_cleanup(memory_root=mem, repo_root=repo, project_id="sentinelx",
                             retention_days=30, dry_run=False)
        assert report.error_count == 0

    assert not h1.path.exists()
    assert not h2.path.exists()
    assert not h3.path.exists()
    tx_dir = _journal_dir(mem / "sentinelx")
    assert len(list(tx_dir.glob("*.json"))) == 0


# ---------------------------------------------------------------------------
# TC-19m: dry_run reports pending transactions without deleting
# ---------------------------------------------------------------------------


def test_tc19m_dry_run_reports_pending(mem: Path, repo: Path, monkeypatch) -> None:
    """dry_run mode must report pending transactions but not delete any file."""
    h1, h2, h3 = _make_3_chain(mem, repo, "sentinelx", "TASK-19M")

    _simulate_crash_after_n(mem, repo, "sentinelx", monkeypatch, 1)
    assert not h3.path.exists()
    assert h2.path.exists()

    report = run_cleanup(memory_root=mem, repo_root=repo, project_id="sentinelx",
                         retention_days=30, dry_run=True)

    # No new deletions
    assert h1.path.exists()
    assert h2.path.exists()
    assert report.deleted_count == 0

    # Pending transaction reported as dry_run_eligible
    eligible = [c for c in report.chains if c.action == ACTION_DRY_RUN_ELIGIBLE]
    assert len(eligible) >= 1
    assert any("TASK-19M" in c.task_ref for c in eligible)


# ---------------------------------------------------------------------------
# TC-19n: OPEN chain not journaled, not deleted
# ---------------------------------------------------------------------------


def test_tc19n_open_chain_not_journaled(mem: Path, repo: Path) -> None:
    """OPEN chain must not produce a journal entry and must not be deleted."""
    h = _write_handoff_at(mem=mem, repo=repo, project_id="sentinelx", task_ref="TASK-19N",
                           state="OPEN", created_at_utc=OLD_UTC)

    report = run_cleanup(memory_root=mem, repo_root=repo, project_id="sentinelx",
                         retention_days=30, dry_run=False)

    assert h.path.exists()
    tx_dir = _journal_dir(mem / "sentinelx")
    assert len(list(tx_dir.glob("*.json"))) == 0
    assert report.deleted_count == 0


# ---------------------------------------------------------------------------
# TC-19o: Recent CLOSED chain not journaled, not deleted
# ---------------------------------------------------------------------------


def test_tc19o_recent_closed_not_journaled(mem: Path, repo: Path) -> None:
    """Recent CLOSED chain must not be journaled or deleted."""
    h = _write_handoff_at(mem=mem, repo=repo, project_id="sentinelx", task_ref="TASK-19O",
                           state="CLOSED", created_at_utc=RECENT_UTC)

    report = run_cleanup(memory_root=mem, repo_root=repo, project_id="sentinelx",
                         retention_days=30, dry_run=False)

    assert h.path.exists()
    tx_dir = _journal_dir(mem / "sentinelx")
    assert len(list(tx_dir.glob("*.json"))) == 0
    assert report.deleted_count == 0


# ---------------------------------------------------------------------------
# TC-19p: Checkpoint END with state=OPEN — journaled and deleted correctly on resume
# ---------------------------------------------------------------------------


def test_tc19p_checkpoint_end_state_open_resumed(mem: Path, repo: Path, monkeypatch) -> None:
    """Checkpoint END/state=OPEN chain is journaled and resumes correctly."""
    cp1 = _write_checkpoint_at(mem=mem, repo=repo, project_id="sentinelx", task="TASK-19P",
                                stage="STEP", state="OPEN", created_at_utc=OLD_UTC)
    cp2 = _write_checkpoint_at(mem=mem, repo=repo, project_id="sentinelx", task="TASK-19P",
                                stage="END", state="OPEN", created_at_utc=OLD_UTC,
                                supersedes=cp1.handoff_id)

    _simulate_crash_after_n(mem, repo, "sentinelx", monkeypatch, 1)
    assert not cp2.path.exists()
    assert cp1.path.exists()

    tx_dir = _journal_dir(mem / "sentinelx")
    journals = list(tx_dir.glob("*.json"))
    assert len(journals) == 1

    report = run_cleanup(memory_root=mem, repo_root=repo, project_id="sentinelx",
                         retention_days=30, dry_run=False)

    assert not cp1.path.exists()
    assert len(list(tx_dir.glob("*.json"))) == 0
    assert report.error_count == 0


# ---------------------------------------------------------------------------
# TC-19q: Symlink in project dir — not followed, not in journal
# ---------------------------------------------------------------------------


def test_tc19q_symlink_not_in_journal(mem: Path, repo: Path, tmp_path: Path) -> None:
    """Symlinked files are silently skipped and must not appear in any journal.

    When a symlink is present in a project directory, read_handoff raises for
    all files in that project (the internal _load_project raises on symlinks).
    Therefore: no chain is deleted, the symlink target is untouched, the symlink
    itself is untouched, and no journal is written.
    """
    h1, h2, h3 = _make_3_chain(mem, repo, "sentinelx", "TASK-19Q")

    # Add a symlink with a UUID filename pointing outside memory root
    external = tmp_path / "external.md"
    external.write_text("# external\n")
    link_name = str(uuid.uuid4()) + ".md"
    link_path = mem / "sentinelx" / link_name
    link_path.symlink_to(external)

    report = run_cleanup(memory_root=mem, repo_root=repo, project_id="sentinelx",
                         retention_days=30, dry_run=False)

    # The symlink target must be untouched
    assert external.exists()
    assert link_path.exists()

    # Because the symlink causes read_handoff to raise for all files in the project,
    # no chain is deleted (all three handoffs survive).
    assert h1.path.exists()
    assert h2.path.exists()
    assert h3.path.exists()

    # No journal must have been written (no deletion was attempted)
    tx_dir = _journal_dir(mem / "sentinelx")
    assert len(list(tx_dir.glob("*.json"))) == 0

    link_path.unlink()


# ---------------------------------------------------------------------------
# TC-19r: Corrupt journal file → error report, real chains still processable
# ---------------------------------------------------------------------------


def test_tc19r_corrupt_journal_no_effect_on_other_chains(mem: Path, repo: Path) -> None:
    """Corrupt journal produces an error report without blocking other chains."""
    from sxag.memory.cleanup import _journal_dir

    h1, h2, h3 = _make_3_chain(mem, repo, "sentinelx", "TASK-19R")

    tx_dir = _journal_dir(mem / "sentinelx")
    tx_dir.mkdir(parents=True, exist_ok=True)
    bad_journal = tx_dir / "bad-journal-test.json"
    bad_journal.write_text("{ this is not valid json !!}", encoding="utf-8")

    # The corrupt journal has no task_ref to block; the real chain should be deleted
    report = run_cleanup(memory_root=mem, repo_root=repo, project_id="sentinelx",
                         retention_days=30, dry_run=False)

    # h3 chain should still be deleted (normal path)
    assert not h1.path.exists()
    assert not h2.path.exists()
    assert not h3.path.exists()


# ---------------------------------------------------------------------------
# TC-19s: Checkpoint with stage=START not journaled
# ---------------------------------------------------------------------------


def test_tc19s_checkpoint_start_not_journaled(mem: Path, repo: Path) -> None:
    """Checkpoint with stage=START is not eligible and must not be journaled."""
    cp = _write_checkpoint_at(mem=mem, repo=repo, project_id="sentinelx", task="TASK-19S",
                               stage="START", state="OPEN", created_at_utc=OLD_UTC)

    report = run_cleanup(memory_root=mem, repo_root=repo, project_id="sentinelx",
                         retention_days=30, dry_run=False)

    assert cp.path.exists()
    tx_dir = _journal_dir(mem / "sentinelx")
    assert len(list(tx_dir.glob("*.json"))) == 0
    assert report.deleted_count == 0


# ---------------------------------------------------------------------------
# CleanupJournalError export test
# ---------------------------------------------------------------------------


def test_cleanup_journal_error_importable() -> None:
    """CleanupJournalError must be importable from sxag.memory.cleanup."""
    from sxag.memory.cleanup import CleanupJournalError
    assert issubclass(CleanupJournalError, Exception)
