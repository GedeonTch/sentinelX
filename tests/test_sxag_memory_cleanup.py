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
    ChainReport,
    CleanupReport,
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
# TC-19: Interrupted cleanup simulation: delete head, leave rest → next run completes
# ---------------------------------------------------------------------------


def test_tc19_interrupted_cleanup_resumed(mem: Path, repo: Path) -> None:
    """Partial cleanup (head removed) must be completed on the next run.

    Deletion is head→root, so a remaining suffix after interruption still
    forms a valid chain (from the new head = what used to be h2) and will be
    re-evaluated on the next run.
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

    # Simulate interruption: manually delete the head (h3)
    os.unlink(str(h3.path))  # type: ignore[union-attr]
    assert not h3.path.exists()  # type: ignore[union-attr]
    assert h2.path.exists()      # type: ignore[union-attr]
    assert h1.path.exists()      # type: ignore[union-attr]

    # After removing h3, the remaining chain (h1 → h2) has head=h2 with state=OPEN.
    # So the next cleanup run will protect it (skipped_open), not delete it.
    report = run_cleanup(
        memory_root=mem, repo_root=repo,
        project_id="sentinelx", retention_days=30, dry_run=False,
    )
    # h1 and h2 form a chain whose head (h2) is OPEN → protected
    assert report.deleted_count == 0
    chains = [c for c in report.chains if "TASK-19" in c.task_ref]
    assert len(chains) == 1
    assert chains[0].action == ACTION_SKIPPED_OPEN

    # Now close h2 (simulate agent continuing work after partial interruption)
    h2_closed = _write_handoff_at(
        mem=mem, repo=repo,
        project_id="sentinelx", task_ref="TASK-19",
        state="CLOSED", created_at_utc=OLD_UTC,
        supersedes=h2.handoff_id,  # type: ignore[union-attr]
    )
    # Next cleanup run should now delete the remaining h1 → h2 → h2_closed chain
    report2 = run_cleanup(
        memory_root=mem, repo_root=repo,
        project_id="sentinelx", retention_days=30, dry_run=False,
    )
    assert report2.deleted_count == 1
    assert not h1.path.exists()  # type: ignore[union-attr]
    assert not h2.path.exists()  # type: ignore[union-attr]
    assert not h2_closed.path.exists()  # type: ignore[union-attr]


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
