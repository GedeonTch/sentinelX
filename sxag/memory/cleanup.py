"""sxag/memory/cleanup.py — 30-day retention cleanup for Shared Memory (SM-MVP-03).

This module removes old, finished handoff and checkpoint chains from the
Shared Memory filesystem.  It never modifies a file — it only deletes them —
and it never commits, pushes, or rewrites Git history.  Deleted files remain
accessible in Git history.

CONCURRENCY WARNING
-------------------
Full concurrent safety is NOT guaranteed.  The existing write_handoff() and
write_checkpoint() APIs do not share a global lock, so an agent that writes
while cleanup is running could produce an inconsistent state.  Run this tool
only when agents are quiescent.  The lock detection below is a best-effort
guard, not a hard guarantee.

RESUMABILITY
------------
Deletion proceeds from HEAD toward ROOT (most recent file first).  If the
process is interrupted mid-chain, the surviving files still form a valid chain
starting from the new head.  On the next run, cleanup re-evaluates that
remaining chain and continues the deletion if it is still eligible.

GIT NOTE
--------
This tool performs pure filesystem deletion.  Deleted files remain in Git
history; no git operation is performed.
"""

from __future__ import annotations

import argparse
import os
import sys
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Optional

from .checkpoint import CHECKPOINT_TASK_PREFIX, _parse_checkpoint
from .handoff import DEFAULT_MEMORY_ROOT, DEFAULT_REPO_ROOT, _is_handoff_file
from .validator import (
    HandoffNotFoundError,
    HandoffValidationError,
    resolve_memory_root,
    resolve_repo_root,
)

try:
    from .handoff import list_handoffs, read_handoff
    from .checkpoint import list_checkpoints, read_checkpoint
except ImportError:  # pragma: no cover — should never happen in normal use
    raise


__all__ = [
    "ChainReport",
    "CleanupReport",
    "run_cleanup",
]

# Actions recorded in ChainReport.action
ACTION_DELETED = "deleted"
ACTION_SKIPPED_OPEN = "skipped_open"
ACTION_SKIPPED_RECENT = "skipped_recent"
ACTION_SKIPPED_LOCKED = "skipped_locked"
ACTION_SKIPPED_INVALID = "skipped_invalid"
ACTION_ERROR = "error"
ACTION_DRY_RUN_ELIGIBLE = "dry_run_eligible"


@dataclass
class ChainReport:
    """Result for a single handoff/checkpoint chain."""

    task_ref: str
    files: list[Path]
    head_created_at: str
    head_state: str
    action: str  # one of the ACTION_* constants above
    error: Optional[str] = None


@dataclass
class CleanupReport:
    """Aggregate result of a cleanup run."""

    dry_run: bool
    retention_days: int
    chains: list[ChainReport]
    deleted_count: int
    protected_count: int
    error_count: int


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _parse_created_at(value: str) -> Optional[datetime]:
    """Parse an ISO-8601 UTC timestamp produced by write_handoff().

    Returns None when the value cannot be parsed, so the caller can protect
    the chain rather than raise.
    """
    for fmt in ("%Y-%m-%dT%H:%M:%SZ", "%Y-%m-%dT%H:%M:%S+00:00"):
        try:
            return datetime.strptime(value, fmt).replace(tzinfo=timezone.utc)
        except ValueError:
            continue
    return None


def _has_active_locks(project_path: Path) -> bool:
    """Return True if any active lock file exists in the project directory.

    Lock file patterns (from README / handoff.py / checkpoint.py):
    - ``.<uuid>.replace.lock``  — replacement lock from write_handoff()
    - ``.cp-<sha256>.create.lock`` — creation lock from write_checkpoint()
    """
    try:
        for name in os.listdir(project_path):
            if name.endswith(".replace.lock") or name.endswith(".create.lock"):
                return True
    except OSError:
        pass
    return False


def _build_ordered_chain(files_by_id: dict[str, Path], handoffs_by_id: dict) -> Optional[list[str]]:
    """Return chain ordered from ROOT to HEAD, or None if the chain is invalid.

    A valid chain is strictly linear: exactly one root (supersedes=None) and
    each node has at most one successor.
    """
    # Build successor map
    roots = []
    successors: dict[str, str] = {}
    for hid, h in handoffs_by_id.items():
        if h.supersedes is None:
            roots.append(hid)
        else:
            pred = h.supersedes
            if pred in successors:
                # Two documents claim the same predecessor — ambiguous
                return None
            successors[pred] = hid

    if len(roots) != 1:
        return None

    ordered: list[str] = []
    current: Optional[str] = roots[0]
    seen: set[str] = set()
    while current is not None:
        if current in seen:  # cycle
            return None
        if current not in handoffs_by_id:
            # A successor references a file we don't have — broken chain
            return None
        seen.add(current)
        ordered.append(current)
        current = successors.get(current)

    if len(ordered) != len(handoffs_by_id):
        return None  # dangling nodes

    return ordered  # ROOT … HEAD


# ---------------------------------------------------------------------------
# Core logic
# ---------------------------------------------------------------------------


def _process_project(
    project_path: Path,
    project_id: str,
    *,
    memory_root: Path,
    repo_root: Path,
    retention_days: int,
    dry_run: bool,
    verbose: bool,
    cutoff: datetime,
) -> list[ChainReport]:
    """Process all chains in one project directory.

    Returns one ChainReport per distinct task_ref found.
    """
    # Check for active locks before doing anything.
    if _has_active_locks(project_path):
        # We cannot determine which chain is locked, so report one entry
        # for the whole project.
        return [
            ChainReport(
                task_ref="<project:%s>" % project_id,
                files=[],
                head_created_at="",
                head_state="",
                action=ACTION_SKIPPED_LOCKED,
            )
        ]

    # Collect all valid handoff files in this project (symlinks refused).
    files_in_dir: list[Path] = []
    try:
        for name in sorted(os.listdir(project_path)):
            if not _is_handoff_file(name):
                continue
            path = project_path / name
            if path.is_symlink():
                continue  # never follow symlinks; silently skip
            files_in_dir.append(path)
    except OSError as exc:
        return [
            ChainReport(
                task_ref="<project:%s>" % project_id,
                files=[],
                head_created_at="",
                head_state="",
                action=ACTION_ERROR,
                error="cannot list project directory: %s" % exc,
            )
        ]

    # Load all handoffs via the validated API (hash check included).
    all_handoffs: dict[str, object] = {}
    all_paths: dict[str, Path] = {}
    for path in files_in_dir:
        hid = path.stem
        try:
            h = read_handoff(hid, project_id=project_id, memory_root=memory_root, repo_root=repo_root)
            all_handoffs[hid] = h
            all_paths[hid] = path
        except (HandoffValidationError, HandoffNotFoundError):
            # Could not validate — treat as unreadable; do not delete.
            pass

    # Group by task_ref to build per-chain groups.
    by_task: dict[str, dict[str, object]] = {}
    for hid, h in all_handoffs.items():
        tr = h.task_ref  # type: ignore[union-attr]
        by_task.setdefault(tr, {})[hid] = h

    reports: list[ChainReport] = []

    for task_ref, handoffs_by_id in by_task.items():
        chain_paths = {hid: all_paths[hid] for hid in handoffs_by_id}

        # Validate chain linearity.
        ordered = _build_ordered_chain(chain_paths, handoffs_by_id)
        if ordered is None:
            reports.append(
                ChainReport(
                    task_ref=task_ref,
                    files=list(chain_paths.values()),
                    head_created_at="",
                    head_state="",
                    action=ACTION_SKIPPED_INVALID,
                    error="chain is not linear or has missing supersedes references",
                )
            )
            continue

        head_id = ordered[-1]
        head = handoffs_by_id[head_id]
        head_path = chain_paths[head_id]

        # Head must have no successor (i.e. superseded_by is None).
        # (The _with_replacements() logic in list_handoffs already computes
        # superseded_by, but read_handoff also reflects it.)
        head_superseded_by = head.superseded_by  # type: ignore[union-attr]
        if head_superseded_by is not None:
            # This chain head was superseded — it is not a true chain head here.
            # This can happen if our grouping is off; skip to be safe.
            reports.append(
                ChainReport(
                    task_ref=task_ref,
                    files=list(chain_paths.values()),
                    head_created_at=head.created_at_utc,  # type: ignore[union-attr]
                    head_state=head.state,  # type: ignore[union-attr]
                    action=ACTION_SKIPPED_INVALID,
                    error="apparent chain head is itself superseded",
                )
            )
            continue

        head_created_at_str = head.created_at_utc  # type: ignore[union-attr]
        head_state = head.state  # type: ignore[union-attr]

        # Determine eligibility based on chain type.
        if task_ref.startswith(CHECKPOINT_TASK_PREFIX):
            # Checkpoint chain: use read_checkpoint to get the stage.
            try:
                cp = read_checkpoint(head_id, project_id=project_id, memory_root=memory_root, repo_root=repo_root)
                is_eligible_state = cp.stage == "END"
                head_state = "%s/stage=%s" % (cp.handoff.state, cp.stage)
            except (HandoffValidationError, HandoffNotFoundError) as exc:
                reports.append(
                    ChainReport(
                        task_ref=task_ref,
                        files=list(chain_paths.values()),
                        head_created_at=head_created_at_str,
                        head_state=head_state,
                        action=ACTION_SKIPPED_INVALID,
                        error="cannot read checkpoint head: %s" % exc,
                    )
                )
                continue
        else:
            # Ordinary handoff chain: check state == "CLOSED".
            is_eligible_state = head_state == "CLOSED"

        if not is_eligible_state:
            reports.append(
                ChainReport(
                    task_ref=task_ref,
                    files=list(chain_paths.values()),
                    head_created_at=head_created_at_str,
                    head_state=head_state,
                    action=ACTION_SKIPPED_OPEN,
                )
            )
            continue

        # Check age: head.created_at_utc < cutoff.
        head_dt = _parse_created_at(head_created_at_str)
        if head_dt is None:
            reports.append(
                ChainReport(
                    task_ref=task_ref,
                    files=list(chain_paths.values()),
                    head_created_at=head_created_at_str,
                    head_state=head_state,
                    action=ACTION_SKIPPED_INVALID,
                    error="cannot parse head created_at_utc: %r" % head_created_at_str,
                )
            )
            continue

        if head_dt >= cutoff:
            reports.append(
                ChainReport(
                    task_ref=task_ref,
                    files=[chain_paths[hid] for hid in ordered],
                    head_created_at=head_created_at_str,
                    head_state=head_state,
                    action=ACTION_SKIPPED_RECENT,
                )
            )
            continue

        # Chain is eligible for deletion.
        # Order: HEAD first, then toward ROOT (resumability guarantee).
        # If interrupted, the remaining suffix still forms a valid chain.
        deletion_order = list(reversed(ordered))  # HEAD → ROOT

        if dry_run:
            reports.append(
                ChainReport(
                    task_ref=task_ref,
                    files=[chain_paths[hid] for hid in ordered],
                    head_created_at=head_created_at_str,
                    head_state=head_state,
                    action=ACTION_DRY_RUN_ELIGIBLE,
                )
            )
            continue

        # Real deletion: head → root.
        deleted_files: list[Path] = []
        error_msg: Optional[str] = None
        for hid in deletion_order:
            p = chain_paths[hid]
            if p.is_symlink():
                # Refuse symlinks even at deletion time.
                error_msg = "symlink encountered during deletion: %s" % p.name
                break
            # Confirm file is still inside memory_root (confinement check).
            try:
                p.resolve().relative_to(memory_root.resolve())
            except ValueError:
                error_msg = "file escapes memory_root: %s" % p
                break
            try:
                os.unlink(str(p))
                deleted_files.append(p)
            except OSError as exc:
                error_msg = "deletion failed for %s: %s" % (p.name, exc)
                break

        if error_msg is not None:
            reports.append(
                ChainReport(
                    task_ref=task_ref,
                    files=deleted_files + [chain_paths[hid] for hid in deletion_order if chain_paths[hid] not in deleted_files],
                    head_created_at=head_created_at_str,
                    head_state=head_state,
                    action=ACTION_ERROR,
                    error=error_msg,
                )
            )
        else:
            reports.append(
                ChainReport(
                    task_ref=task_ref,
                    files=deleted_files,
                    head_created_at=head_created_at_str,
                    head_state=head_state,
                    action=ACTION_DELETED,
                )
            )

    return reports


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


def run_cleanup(
    *,
    memory_root=None,
    repo_root=None,
    project_id=None,       # None = all projects
    retention_days: int = 30,
    dry_run: bool = True,  # MUST default to True — no accidental deletion
    verbose: bool = False,
) -> CleanupReport:
    """Scan Shared Memory for old, finished chains and optionally delete them.

    Parameters
    ----------
    memory_root:
        Path to the handoffs directory.  Defaults to the standard
        ``sxag/memory/handoffs`` directory.  A custom root must already exist.
    repo_root:
        Path to the repository root.  Defaults to the standard root used by
        write_handoff().
    project_id:
        When given, process only that project.  When None, process every
        project directory found under memory_root.
    retention_days:
        A chain whose head was created before ``now - retention_days`` days is
        a candidate for deletion (subject to state/stage checks).
    dry_run:
        When True (the default), no file is deleted.  The report lists
        eligible chains with action="dry_run_eligible".  Pass dry_run=False
        only after reviewing a dry run.
    verbose:
        When True, print progress to stdout.

    Returns
    -------
    CleanupReport
        Summary with per-chain detail and aggregate counts.

    Notes
    -----
    Deleted files remain in Git history.  This function performs no git
    operation.

    Full concurrent safety is NOT guaranteed.  Run only when agents are
    quiescent.
    """
    if retention_days < 0:
        raise ValueError("retention_days must be >= 0, got %d" % retention_days)

    # Resolve roots.
    if memory_root is None:
        from .handoff import DEFAULT_MEMORY_ROOT as _DMR
        resolved_root = resolve_memory_root(_DMR, create=False)
    else:
        resolved_root = resolve_memory_root(memory_root)

    if repo_root is None:
        resolved_repo = resolve_repo_root(DEFAULT_REPO_ROOT)
    else:
        resolved_repo = resolve_repo_root(repo_root)

    if not resolved_root.exists():
        raise FileNotFoundError("memory_root does not exist: %s" % resolved_root)

    cutoff = _utcnow() - timedelta(days=retention_days)

    # Determine which project directories to process.
    if project_id is not None:
        project_dirs: list[tuple[str, Path]] = []
        candidate = resolved_root / project_id
        if candidate.exists() and not candidate.is_symlink():
            project_dirs.append((project_id, candidate))
        # If the project does not exist, we return an empty report.
    else:
        project_dirs = []
        try:
            for name in sorted(os.listdir(resolved_root)):
                p = resolved_root / name
                if p.is_dir() and not p.is_symlink():
                    project_dirs.append((name, p))
        except OSError as exc:
            raise OSError("cannot list memory_root: %s" % exc) from exc

    all_chains: list[ChainReport] = []

    for pid, pdir in project_dirs:
        if verbose:
            print("  processing project: %s" % pid)
        chain_reports = _process_project(
            pdir,
            pid,
            memory_root=resolved_root,
            repo_root=resolved_repo,
            retention_days=retention_days,
            dry_run=dry_run,
            verbose=verbose,
            cutoff=cutoff,
        )
        all_chains.extend(chain_reports)

    # Aggregate counts.
    deleted_count = sum(1 for r in all_chains if r.action == ACTION_DELETED)
    protected_count = sum(
        1 for r in all_chains
        if r.action in (ACTION_SKIPPED_OPEN, ACTION_SKIPPED_RECENT, ACTION_SKIPPED_LOCKED, ACTION_SKIPPED_INVALID)
    )
    error_count = sum(1 for r in all_chains if r.action == ACTION_ERROR)

    return CleanupReport(
        dry_run=dry_run,
        retention_days=retention_days,
        chains=all_chains,
        deleted_count=deleted_count,
        protected_count=protected_count,
        error_count=error_count,
    )


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def _print_report(report: CleanupReport, verbose: bool) -> None:
    mode = "DRY RUN" if report.dry_run else "APPLY"
    print("=" * 60)
    print("Shared Memory cleanup — %s" % mode)
    print("retention_days: %d" % report.retention_days)
    print("chains examined: %d" % len(report.chains))
    print(
        "deleted: %d  protected: %d  errors: %d"
        % (report.deleted_count, report.protected_count, report.error_count)
    )
    if report.dry_run:
        eligible = sum(1 for r in report.chains if r.action == ACTION_DRY_RUN_ELIGIBLE)
        print("dry_run_eligible: %d (would be deleted with --apply)" % eligible)
    print("-" * 60)
    print("NOTE: deleted files remain accessible in Git history.")
    print("NOTE: run only when agents are quiescent (no concurrent safety guarantee).")
    print("=" * 60)
    if verbose:
        for chain in report.chains:
            files_str = ", ".join(p.name for p in chain.files) if chain.files else "(none)"
            print(
                "  [%s] %s | head=%s state=%s | files: %s%s"
                % (
                    chain.action,
                    chain.task_ref,
                    chain.head_created_at or "?",
                    chain.head_state or "?",
                    files_str,
                    (" | ERROR: %s" % chain.error) if chain.error else "",
                )
            )


def _main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python3 -m sxag.memory.cleanup",
        description=(
            "Shared Memory 30-day retention cleanup (SM-MVP-03).\n"
            "By default runs in dry-run mode — pass --apply for real deletion."
        ),
    )
    mode_group = parser.add_mutually_exclusive_group()
    mode_group.add_argument(
        "--dry-run",
        action="store_true",
        default=False,
        help="simulation mode (default if neither --dry-run nor --apply is given)",
    )
    mode_group.add_argument(
        "--apply",
        action="store_true",
        default=False,
        help="perform real deletion (requires explicit flag)",
    )
    parser.add_argument(
        "--project-id",
        default=None,
        help="process only this project (default: all projects)",
    )
    parser.add_argument(
        "--retention-days",
        type=int,
        default=30,
        help="retention threshold in days (default: 30)",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        default=False,
        help="print per-chain detail",
    )
    args = parser.parse_args(argv)

    # dry_run is True unless --apply is explicitly given.
    dry_run = not args.apply

    try:
        report = run_cleanup(
            project_id=args.project_id,
            retention_days=args.retention_days,
            dry_run=dry_run,
            verbose=args.verbose,
        )
    except (FileNotFoundError, OSError, ValueError) as exc:
        print("ERROR: %s" % exc, file=sys.stderr)
        return 1

    _print_report(report, verbose=args.verbose)
    return 0 if report.error_count == 0 else 1


if __name__ == "__main__":
    sys.exit(_main())
