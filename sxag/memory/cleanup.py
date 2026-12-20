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

RESUMABILITY (SM-MVP-03 R1)
---------------------------
Before deleting any file in a chain, cleanup writes a durable transaction
journal to::

    sxag/memory/handoffs/<project_id>/.cleanup/transactions/<uuid>.json

The journal records every file in the chain (HEAD first, ROOT last), its
SHA-256 at decision time, and a ``deleted`` flag per entry.  After each
successful deletion the journal entry is updated (``deleted: true``), and
after the entire chain is gone the journal file itself is removed.

If the process is interrupted at any point, the journal persists on disk.
On the next ``--apply`` run, cleanup finds the incomplete journal, verifies
each surviving file against its recorded SHA-256, confirms that only the
HEAD-side suffix has already been deleted (no gaps), and resumes deletion
from the first surviving entry.

A chain protected by a journal is never re-evaluated by the normal
eligibility path: the journal's decision supersedes the current-state check.

PATH CONSTRUCTION
-----------------
All file paths are constructed from ``memory_root`` + ``project_id`` +
``handoff_id``.  Arbitrary paths from journal content are never used.

GIT NOTE
--------
This tool performs pure filesystem deletion.  Deleted files remain in Git
history; no git operation is performed.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import tempfile
import uuid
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
    "CleanupJournalError",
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

# Journal
JOURNAL_VERSION = "cleanup-journal-v1"
CLEANUP_SUBDIR = ".cleanup"
TRANSACTIONS_SUBDIR = "transactions"


class CleanupJournalError(Exception):
    """Raised when a transaction journal is invalid, corrupt, or cannot be used safely."""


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
# SHA-256 helpers
# ---------------------------------------------------------------------------


def _sha256_file(path: Path) -> str:
    """Return lowercase hex SHA-256 of the file at path."""
    h = hashlib.sha256()
    with open(str(path), "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


# ---------------------------------------------------------------------------
# Journal helpers
# ---------------------------------------------------------------------------


def _journal_dir(project_path: Path) -> Path:
    return project_path / CLEANUP_SUBDIR / TRANSACTIONS_SUBDIR


def _write_journal_atomic(path: Path, data: dict) -> None:
    """Write *data* to *path* atomically: temp file → fsync → rename → fsync dir."""
    dir_ = path.parent
    dir_.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=str(dir_), suffix=".tmp")
    try:
        with os.fdopen(fd, "w") as f:
            json.dump(data, f, indent=2)
            f.flush()
            os.fsync(f.fileno())
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise
    os.rename(tmp, str(path))
    # fsync the directory so the rename is durable
    dfd = os.open(str(dir_), os.O_RDONLY)
    try:
        os.fsync(dfd)
    finally:
        os.close(dfd)


def _build_journal_with_supersedes(
    *,
    project_id: str,
    task_ref: str,
    retention_days: int,
    cutoff: datetime,
    head_state_str: str,
    head_created_at_str: str,
    ordered_ids: list[str],  # ROOT … HEAD
    chain_paths: dict[str, Path],
    handoffs_by_id: dict,
    memory_root: Path,
) -> dict:
    """Build the journal dict with correct supersedes per entry."""
    deletion_order = list(reversed(ordered_ids))  # HEAD → ROOT
    chain_entries = []
    for hid in deletion_order:
        p = chain_paths[hid]
        h = handoffs_by_id[hid]
        chain_entries.append(
            {
                "handoff_id": hid,
                "file_path": str(p.relative_to(memory_root)),
                "sha256": _sha256_file(p),
                "supersedes": h.supersedes,  # type: ignore[union-attr]
                "deleted": False,
            }
        )

    now_utc = _utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")
    cutoff_str = cutoff.strftime("%Y-%m-%dT%H:%M:%SZ")

    return {
        "version": JOURNAL_VERSION,
        "transaction_id": str(uuid.uuid4()),
        "project_id": project_id,
        "task_ref": task_ref,
        "created_at_utc": now_utc,
        "retention_days": retention_days,
        "cutoff_utc": cutoff_str,
        "head_state_at_decision": head_state_str,
        "head_stage_at_decision": "",
        "head_created_at_utc": head_created_at_str,
        "chain": chain_entries,
    }


def _update_journal_entry_deleted(journal_path: Path, journal_data: dict, handoff_id: str) -> None:
    """Mark the given handoff_id as deleted=True in the journal and fsync."""
    for entry in journal_data["chain"]:
        if entry["handoff_id"] == handoff_id:
            entry["deleted"] = True
            break
    _write_journal_atomic(journal_path, journal_data)


def _remove_journal(journal_path: Path) -> None:
    """Remove the journal file after successful chain deletion."""
    try:
        os.unlink(str(journal_path))
    except FileNotFoundError:
        pass


# ---------------------------------------------------------------------------
# Resumption
# ---------------------------------------------------------------------------

_REQUIRED_JOURNAL_FIELDS = {
    "version", "transaction_id", "project_id", "task_ref",
    "created_at_utc", "retention_days", "cutoff_utc",
    "head_state_at_decision", "head_stage_at_decision", "head_created_at_utc",
    "chain",
}

_REQUIRED_CHAIN_ENTRY_FIELDS = {"handoff_id", "file_path", "sha256", "supersedes", "deleted"}


def _validate_journal_format(data: dict) -> None:
    """Raise CleanupJournalError if any required field is missing or has wrong type."""
    missing = _REQUIRED_JOURNAL_FIELDS - set(data.keys())
    if missing:
        raise CleanupJournalError("journal missing fields: %s" % sorted(missing))
    if data.get("version") != JOURNAL_VERSION:
        raise CleanupJournalError("unknown journal version: %r" % data.get("version"))
    if not isinstance(data.get("transaction_id"), str) or not data["transaction_id"]:
        raise CleanupJournalError("journal transaction_id invalid")
    if not isinstance(data.get("project_id"), str) or not data["project_id"]:
        raise CleanupJournalError("journal project_id invalid")
    if not isinstance(data.get("task_ref"), str) or not data["task_ref"]:
        raise CleanupJournalError("journal task_ref invalid")
    if not isinstance(data.get("chain"), list) or not data["chain"]:
        raise CleanupJournalError("journal chain must be a non-empty list")
    for i, entry in enumerate(data["chain"]):
        missing_e = _REQUIRED_CHAIN_ENTRY_FIELDS - set(entry.keys())
        if missing_e:
            raise CleanupJournalError("chain entry %d missing fields: %s" % (i, sorted(missing_e)))
        if not isinstance(entry.get("handoff_id"), str) or not entry["handoff_id"]:
            raise CleanupJournalError("chain entry %d: handoff_id invalid" % i)
        if not isinstance(entry.get("sha256"), str) or len(entry["sha256"]) != 64:
            raise CleanupJournalError("chain entry %d: sha256 invalid" % i)
        if not isinstance(entry.get("deleted"), bool):
            raise CleanupJournalError("chain entry %d: deleted must be bool" % i)


def _load_journal(journal_path: Path) -> dict:
    """Load and parse a journal file. Raises CleanupJournalError on any problem."""
    try:
        with open(str(journal_path), "r", encoding="utf-8") as f:
            data = json.load(f)
    except FileNotFoundError:
        raise CleanupJournalError("journal file not found: %s" % journal_path)
    except (json.JSONDecodeError, UnicodeDecodeError, ValueError) as exc:
        raise CleanupJournalError("journal file unreadable: %s" % exc)
    if not isinstance(data, dict):
        raise CleanupJournalError("journal root is not an object")
    return data


def _scan_pending_transactions(project_path: Path, project_id: str) -> list[tuple[Path, dict]]:
    """Return (path, data) pairs for all valid-format journal files in this project.

    Invalid files are skipped (reported separately by the caller).
    """
    tx_dir = _journal_dir(project_path)
    if not tx_dir.exists():
        return []
    result = []
    try:
        names = sorted(os.listdir(str(tx_dir)))
    except OSError:
        return []
    for name in names:
        if not name.endswith(".json"):
            continue
        p = tx_dir / name
        if p.is_symlink():
            continue
        try:
            data = _load_journal(p)
            _validate_journal_format(data)
        except CleanupJournalError:
            # Will be reported by caller as an error; skip for now
            result.append((p, {}))
            continue
        result.append((p, data))
    return result


def _validate_and_resume_transaction(
    *,
    journal_path: Path,
    journal_data: dict,
    project_id: str,
    project_path: Path,
    memory_root: Path,
    repo_root: Path,
    verbose: bool,
) -> ChainReport:
    """Validate a pending journal and resume deletion if safe.

    Returns a ChainReport describing what happened (ACTION_DELETED, ACTION_ERROR,
    ACTION_SKIPPED_LOCKED, etc.).
    """
    task_ref = journal_data.get("task_ref", "<unknown>")

    # --- Basic format validation ---
    try:
        _validate_journal_format(journal_data)
    except CleanupJournalError as exc:
        return ChainReport(
            task_ref=task_ref,
            files=[],
            head_created_at="",
            head_state="",
            action=ACTION_ERROR,
            error="journal format invalid: %s" % exc,
        )

    # --- project_id check ---
    if journal_data["project_id"] != project_id:
        return ChainReport(
            task_ref=task_ref,
            files=[],
            head_created_at=journal_data.get("head_created_at_utc", ""),
            head_state=journal_data.get("head_state_at_decision", ""),
            action=ACTION_ERROR,
            error="journal project_id mismatch: expected %r, got %r" % (
                project_id, journal_data["project_id"]
            ),
        )

    chain = journal_data["chain"]  # HEAD first, ROOT last

    # --- Reconstruct file paths from memory_root + project_id + handoff_id ---
    # NEVER use arbitrary file_path from journal content.
    constructed_paths: dict[str, Path] = {}
    for entry in chain:
        hid = entry["handoff_id"]
        constructed_paths[hid] = memory_root / project_id / ("%s.md" % hid)

    # --- Determine which files exist and which are already deleted ---
    existing_ids = [e["handoff_id"] for e in chain if not e["deleted"] and constructed_paths[e["handoff_id"]].exists()]
    missing_ids = [e["handoff_id"] for e in chain if not e["deleted"] and not constructed_paths[e["handoff_id"]].exists()]
    already_deleted_ids = [e["handoff_id"] for e in chain if e["deleted"]]

    # --- Check for gaps: only the HEAD-side prefix may be deleted ---
    # chain is HEAD first, ROOT last.  Valid deletion sequence starts from HEAD.
    # So deleted entries must form a contiguous prefix of the chain list.
    chain_ids_in_order = [e["handoff_id"] for e in chain]

    # Verify: for each index i, if chain[i] is marked deleted, all chain[j] for j < i
    # must also be marked deleted (prefix property).
    # Actually the reverse: deleted entries are the ones that have already been removed.
    # HEAD is first. So deleted = True means already processed.
    # We also need to check: entries marked deleted=False but file missing = gap (bad).
    for i, entry in enumerate(chain):
        hid = entry["handoff_id"]
        file_exists = constructed_paths[hid].exists()
        if entry["deleted"] and file_exists:
            # Journal says deleted but file still exists — journal is inconsistent
            return ChainReport(
                task_ref=task_ref,
                files=[constructed_paths[hid] for hid in chain_ids_in_order],
                head_created_at=journal_data.get("head_created_at_utc", ""),
                head_state=journal_data.get("head_state_at_decision", ""),
                action=ACTION_ERROR,
                error="journal inconsistency: entry %s marked deleted but file still exists" % hid,
            )
        if not entry["deleted"] and not file_exists:
            # File is gone but journal doesn't know about it.
            # This means we deleted without updating the journal, or someone else removed it.
            # This is a gap — reject.
            # Unless all entries *before* this one (HEAD-side) are marked deleted.
            # Check if everything before this index in the chain is already deleted.
            all_before_deleted = all(chain[j]["deleted"] for j in range(i))
            if not all_before_deleted:
                return ChainReport(
                    task_ref=task_ref,
                    files=[constructed_paths[hid] for hid in chain_ids_in_order],
                    head_created_at=journal_data.get("head_created_at_utc", ""),
                    head_state=journal_data.get("head_state_at_decision", ""),
                    action=ACTION_ERROR,
                    error="journal gap: entry %s not marked deleted but file is missing, "
                          "and preceding entries are not all marked deleted" % hid,
                )
            # This is a file that was deleted without journal update — treat as already done.
            # We will update the journal below.

    # --- Check for unexpected new entries under same task_ref ---
    # Scan the project directory for handoff files not in the journal's chain.
    all_chain_ids = set(chain_ids_in_order)
    try:
        for name in sorted(os.listdir(str(project_path))):
            if not _is_handoff_file(name):
                continue
            p = project_path / name
            if p.is_symlink():
                continue
            hid = p.stem
            if hid not in all_chain_ids:
                # This file is not in our journal.  Check if it belongs to same task_ref.
                try:
                    h = read_handoff(hid, project_id=project_id, memory_root=memory_root, repo_root=repo_root)
                    if h.task_ref == task_ref:
                        # New entry for same task_ref — conflict, abort
                        return ChainReport(
                            task_ref=task_ref,
                            files=[constructed_paths[hid2] for hid2 in chain_ids_in_order],
                            head_created_at=journal_data.get("head_created_at_utc", ""),
                            head_state=journal_data.get("head_state_at_decision", ""),
                            action=ACTION_ERROR,
                            error="journal conflict: unexpected new entry %s for task_ref %r "
                                  "— aborting transaction" % (hid, task_ref),
                        )
                except (HandoffValidationError, HandoffNotFoundError):
                    pass  # unreadable file — ignore
    except OSError as exc:
        return ChainReport(
            task_ref=task_ref,
            files=[],
            head_created_at=journal_data.get("head_created_at_utc", ""),
            head_state=journal_data.get("head_state_at_decision", ""),
            action=ACTION_ERROR,
            error="cannot list project directory during resume: %s" % exc,
        )

    # --- Verify SHA-256 of all surviving files ---
    for entry in chain:
        hid = entry["handoff_id"]
        p = constructed_paths[hid]
        if entry["deleted"] or not p.exists():
            continue  # skip already-deleted and confirmed-missing entries
        try:
            actual_sha = _sha256_file(p)
        except OSError as exc:
            return ChainReport(
                task_ref=task_ref,
                files=[constructed_paths[hid2] for hid2 in chain_ids_in_order],
                head_created_at=journal_data.get("head_created_at_utc", ""),
                head_state=journal_data.get("head_state_at_decision", ""),
                action=ACTION_ERROR,
                error="cannot read file %s.md for hash check: %s" % (hid, exc),
            )
        if actual_sha != entry["sha256"]:
            return ChainReport(
                task_ref=task_ref,
                files=[constructed_paths[hid2] for hid2 in chain_ids_in_order],
                head_created_at=journal_data.get("head_created_at_utc", ""),
                head_state=journal_data.get("head_state_at_decision", ""),
                action=ACTION_ERROR,
                error="SHA-256 mismatch for %s.md: journal has %s, file has %s" % (
                    hid, entry["sha256"], actual_sha
                ),
            )

    # --- Check locks before resuming ---
    if _has_active_locks(project_path):
        return ChainReport(
            task_ref=task_ref,
            files=[constructed_paths[hid] for hid in chain_ids_in_order],
            head_created_at=journal_data.get("head_created_at_utc", ""),
            head_state=journal_data.get("head_state_at_decision", ""),
            action=ACTION_SKIPPED_LOCKED,
        )

    # --- Check if already fully deleted (journal not yet removed) ---
    all_gone = all(
        e["deleted"] or not constructed_paths[e["handoff_id"]].exists()
        for e in chain
    )
    if all_gone:
        # Everything deleted; just clean up the journal
        _remove_journal(journal_path)
        return ChainReport(
            task_ref=task_ref,
            files=[constructed_paths[hid] for hid in chain_ids_in_order],
            head_created_at=journal_data.get("head_created_at_utc", ""),
            head_state=journal_data.get("head_state_at_decision", ""),
            action=ACTION_DELETED,
        )

    # --- First, update journal entries for files that are gone but not marked deleted ---
    # (Handles the case where deletion happened without journal update.)
    needs_journal_update = False
    for entry in chain:
        hid = entry["handoff_id"]
        if not entry["deleted"] and not constructed_paths[hid].exists():
            entry["deleted"] = True
            needs_journal_update = True
    if needs_journal_update:
        _write_journal_atomic(journal_path, journal_data)

    # --- Resume deletion ---
    deleted_files: list[Path] = []
    error_msg: Optional[str] = None

    for entry in chain:
        hid = entry["handoff_id"]
        if entry["deleted"]:
            deleted_files.append(constructed_paths[hid])
            continue

        p = constructed_paths[hid]
        if not p.exists():
            # Already gone (handled above) — mark and continue
            entry["deleted"] = True
            deleted_files.append(p)
            continue

        if p.is_symlink():
            error_msg = "symlink encountered during resume deletion: %s" % p.name
            break

        # Confinement check
        try:
            p.resolve().relative_to(memory_root.resolve())
        except ValueError:
            error_msg = "file escapes memory_root during resume: %s" % p
            break

        # Re-check locks before each deletion
        if _has_active_locks(project_path):
            # Suspend project — keep journal
            return ChainReport(
                task_ref=task_ref,
                files=[constructed_paths[hid2] for hid2 in chain_ids_in_order],
                head_created_at=journal_data.get("head_created_at_utc", ""),
                head_state=journal_data.get("head_state_at_decision", ""),
                action=ACTION_SKIPPED_LOCKED,
            )

        try:
            os.unlink(str(p))
            deleted_files.append(p)
            # Update journal entry immediately
            _update_journal_entry_deleted(journal_path, journal_data, hid)
        except OSError as exc:
            error_msg = "deletion failed for %s.md: %s" % (hid, exc)
            break

    if error_msg is not None:
        return ChainReport(
            task_ref=task_ref,
            files=[constructed_paths[hid] for hid in chain_ids_in_order],
            head_created_at=journal_data.get("head_created_at_utc", ""),
            head_state=journal_data.get("head_state_at_decision", ""),
            action=ACTION_ERROR,
            error=error_msg,
        )

    # All deleted — remove journal
    _remove_journal(journal_path)
    return ChainReport(
        task_ref=task_ref,
        files=[constructed_paths[hid] for hid in chain_ids_in_order],
        head_created_at=journal_data.get("head_created_at_utc", ""),
        head_state=journal_data.get("head_state_at_decision", ""),
        action=ACTION_DELETED,
    )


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

    Returns one ChainReport per distinct task_ref found (plus one per resumed
    transaction in --apply mode).
    """
    reports: list[ChainReport] = []

    # --- Step 1 (apply only): resume pending transactions first ---
    if not dry_run:
        pending = _scan_pending_transactions(project_path, project_id)
        # Build a set of task_refs that are being resumed, so we skip them in the
        # normal eligibility path below.
        resumed_task_refs: set[str] = set()

        for jp, jdata in pending:
            if not jdata:
                # Empty dict = journal file failed format validation
                reports.append(
                    ChainReport(
                        task_ref="<journal:%s>" % jp.name,
                        files=[],
                        head_created_at="",
                        head_state="",
                        action=ACTION_ERROR,
                        error="journal file unreadable or invalid format: %s" % jp.name,
                    )
                )
                continue

            report = _validate_and_resume_transaction(
                journal_path=jp,
                journal_data=jdata,
                project_id=project_id,
                project_path=project_path,
                memory_root=memory_root,
                repo_root=repo_root,
                verbose=verbose,
            )
            reports.append(report)
            # Only exclude from normal path if the resume succeeded or is locked/open.
            # On error, we still want to avoid double-processing, so exclude always
            # when task_ref is known.
            task_ref = jdata.get("task_ref", "")
            if task_ref:
                resumed_task_refs.add(task_ref)
    else:
        resumed_task_refs = set()

    # --- Dry-run: also report pending transactions ---
    if dry_run:
        pending = _scan_pending_transactions(project_path, project_id)
        for jp, jdata in pending:
            if not jdata:
                continue
            task_ref = jdata.get("task_ref", "<unknown>")
            if task_ref not in resumed_task_refs:
                reports.append(
                    ChainReport(
                        task_ref=task_ref,
                        files=[],
                        head_created_at=jdata.get("head_created_at_utc", ""),
                        head_state=jdata.get("head_state_at_decision", ""),
                        action=ACTION_DRY_RUN_ELIGIBLE,
                        error="pending transaction (would be resumed with --apply): %s" % jp.name,
                    )
                )
                resumed_task_refs.add(task_ref)

    # --- Check for active locks before the normal path ---
    if _has_active_locks(project_path):
        # Only add a locked report if there are chains not already handled by resume
        # (we still need to report the lock for non-resumed chains).
        reports.append(
            ChainReport(
                task_ref="<project:%s>" % project_id,
                files=[],
                head_created_at="",
                head_state="",
                action=ACTION_SKIPPED_LOCKED,
            )
        )
        return reports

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
        reports.append(
            ChainReport(
                task_ref="<project:%s>" % project_id,
                files=[],
                head_created_at="",
                head_state="",
                action=ACTION_ERROR,
                error="cannot list project directory: %s" % exc,
            )
        )
        return reports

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

    for task_ref, handoffs_by_id in by_task.items():
        # Skip task_refs already handled by resume
        if task_ref in resumed_task_refs:
            continue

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

        head_superseded_by = head.superseded_by  # type: ignore[union-attr]
        if head_superseded_by is not None:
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

        # --- Write journal before any deletion ---
        journal_data = _build_journal_with_supersedes(
            project_id=project_id,
            task_ref=task_ref,
            retention_days=retention_days,
            cutoff=cutoff,
            head_state_str=head_state,
            head_created_at_str=head_created_at_str,
            ordered_ids=ordered,
            chain_paths=chain_paths,
            handoffs_by_id=handoffs_by_id,
            memory_root=memory_root,
        )
        journal_path = _journal_dir(project_path) / ("%s.json" % journal_data["transaction_id"])
        try:
            _write_journal_atomic(journal_path, journal_data)
        except OSError as exc:
            reports.append(
                ChainReport(
                    task_ref=task_ref,
                    files=[chain_paths[hid] for hid in ordered],
                    head_created_at=head_created_at_str,
                    head_state=head_state,
                    action=ACTION_ERROR,
                    error="cannot write transaction journal: %s" % exc,
                )
            )
            continue

        # Real deletion: head → root, updating journal after each file.
        deleted_files: list[Path] = []
        error_msg: Optional[str] = None

        for hid in deletion_order:
            p = chain_paths[hid]
            if p.is_symlink():
                error_msg = "symlink encountered during deletion: %s" % p.name
                break
            # Confinement check.
            try:
                p.resolve().relative_to(memory_root.resolve())
            except ValueError:
                error_msg = "file escapes memory_root: %s" % p
                break
            # Re-check locks before each deletion.
            if _has_active_locks(project_path):
                # Suspend: keep journal, stop processing this chain.
                reports.append(
                    ChainReport(
                        task_ref=task_ref,
                        files=deleted_files + [chain_paths[hid2]
                                               for hid2 in deletion_order
                                               if chain_paths[hid2] not in deleted_files],
                        head_created_at=head_created_at_str,
                        head_state=head_state,
                        action=ACTION_SKIPPED_LOCKED,
                    )
                )
                break  # leave journal on disk; next run will resume
            try:
                os.unlink(str(p))
                deleted_files.append(p)
                _update_journal_entry_deleted(journal_path, journal_data, hid)
            except OSError as exc:
                error_msg = "deletion failed for %s: %s" % (p.name, exc)
                break
        else:
            # Loop completed without break — all files deleted (or lock triggered above)
            # Remove journal only on clean completion (error_msg is None and no break).
            if error_msg is None:
                _remove_journal(journal_path)
                reports.append(
                    ChainReport(
                        task_ref=task_ref,
                        files=deleted_files,
                        head_created_at=head_created_at_str,
                        head_state=head_state,
                        action=ACTION_DELETED,
                    )
                )
            continue

        # We got here because of a `break` in the loop.
        if error_msg is not None:
            reports.append(
                ChainReport(
                    task_ref=task_ref,
                    files=deleted_files + [chain_paths[hid2]
                                           for hid2 in deletion_order
                                           if chain_paths[hid2] not in deleted_files],
                    head_created_at=head_created_at_str,
                    head_state=head_state,
                    action=ACTION_ERROR,
                    error=error_msg,
                )
            )
        # If the break was due to lock, the report was already appended inside the loop.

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

    Resumability (SM-MVP-03 R1): a durable transaction journal is written
    before any deletion.  Interrupted runs resume automatically on the next
    ``--apply`` invocation.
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
