# SM-MVP-03 Final Report — Shared Memory 30-day Retention Cleanup

## 1. Base SHA used

```
f8324fc70ec6e8dd9d541f13610eaa4c82ca22a3
```
Branch: `sxag/shared-memory-mvp-03` (branched from `sxag/migration-2026-12-11`).

## 2. Files created or modified

| File | Change |
|---|---|
| `sxag/memory/cleanup.py` | **Created** — full implementation |
| `tests/test_sxag_memory_cleanup.py` | **Created** — 30 test cases |
| `sxag/memory/README.md` | **Modified** — added "Retention et nettoyage" section |

No changes to `handoff.py`, `checkpoint.py`, `validator.py`, `__init__.py`, or any Core/Registry/Harness/Gates component.

## 3. Function signature and CLI usage

### Python API

```python
from sxag.memory.cleanup import run_cleanup, CleanupReport, ChainReport

report: CleanupReport = run_cleanup(
    *,
    memory_root=None,        # None → sxag/memory/handoffs (default)
    repo_root=None,          # None → repo root (default)
    project_id=None,         # None = all projects
    retention_days: int = 30,
    dry_run: bool = True,    # MUST default True — no accidental deletion
    verbose: bool = False,
) -> CleanupReport
```

**Dataclasses:**

```python
@dataclass
class ChainReport:
    task_ref: str
    files: list[Path]
    head_created_at: str
    head_state: str
    action: str   # "deleted" | "skipped_open" | "skipped_recent" |
                  # "skipped_locked" | "skipped_invalid" | "error" |
                  # "dry_run_eligible"
    error: str | None = None

@dataclass
class CleanupReport:
    dry_run: bool
    retention_days: int
    chains: list[ChainReport]
    deleted_count: int
    protected_count: int
    error_count: int
```

### CLI

```bash
# Simulation (default) — no deletion
python3 -m sxag.memory.cleanup --dry-run

# Project-scoped simulation with verbose output
python3 -m sxag.memory.cleanup --project-id sentinelx --dry-run --verbose

# Real deletion — explicit --apply flag required
python3 -m sxag.memory.cleanup --apply

# Custom retention threshold
python3 -m sxag.memory.cleanup --retention-days 60 --dry-run
```

`--apply` is required for any real deletion. `--dry-run` is the default if neither flag is passed.

## 4. Exact test results

### Cleanup tests (new)

```
pytest tests/test_sxag_memory_cleanup.py -v
30 passed in 1.81s
```

Tests TC-01 through TC-20 plus 10 additional edge cases:

| TC | Description | Result |
|---|---|---|
| TC-01 | CLOSED chain > 30 days → deleted | PASS |
| TC-02 | CLOSED chain < 30 days → skipped_recent | PASS |
| TC-03 | OPEN chain > 30 days → skipped_open | PASS |
| TC-04 | dry_run=True → no deletion | PASS |
| TC-05 | Checkpoint stage=END, state=OPEN, old → deleted | PASS |
| TC-06 | Checkpoint stage=STEP → skipped | PASS |
| TC-07 | Multiple projects isolation | PASS |
| TC-08 | Chain of 3 entries, deletion order head→root | PASS |
| TC-09 | Ordinary CLOSED handoff → deleted | PASS |
| TC-10 | .replace.lock present → project skipped | PASS |
| TC-11 | .cp-*.create.lock present → project skipped | PASS |
| TC-12 | Invalid chain (missing supersedes) → skipped_invalid | PASS |
| TC-13 | Symlink not followed, not deleted | PASS |
| TC-14 | retention_days=0 → CLOSED eligible immediately | PASS |
| TC-15 | project_id=None → all projects iterated | PASS |
| TC-16 | memory_root missing → explicit error | PASS |
| TC-17 | OPEN chains still readable after cleanup | PASS |
| TC-18 | Idempotent: second run finds nothing to delete | PASS |
| TC-19 | Interrupted cleanup resumed correctly | PASS |
| TC-20 | No file modified — only deleted | PASS |
| + 10 | Edge cases (default dry_run, field types, stages, etc.) | PASS |

### Non-regression suite

```
pytest tests/test_sxag_memory_handoff.py \
       tests/test_sxag_memory_checkpoints.py \
       tests/test_sxag_memory_checkpoint_concurrency.py \
       tests/test_sxag_memory_handoff_close.py -q
157 passed in 13.15s
```

**Total: 187 passed (157 existing + 30 new), 0 failed.**

## 5. Dry-run output on real data

```
  processing project: sentinelx
============================================================
Shared Memory cleanup — DRY RUN
retention_days: 30
chains examined: 2
deleted: 0  protected: 2  errors: 0
dry_run_eligible: 0 (would be deleted with --apply)
------------------------------------------------------------
NOTE: deleted files remain accessible in Git history.
NOTE: run only when agents are quiescent (no concurrent safety guarantee).
============================================================
  [skipped_recent] CP/SM-MVP-02 | head=2026-12-13T19:04:22Z state=CLOSED/stage=END | files: 0c59bbf3-5865-4265-b2ce-1eb48ad156f2.md, dcec2e27-2a52-4dc2-a132-80b6755fea0d.md, ba53b0e2-1313-4fb6-b242-c7177af79318.md
  [skipped_open] CP/SM-MVP-03 | head=2026-12-13T21:20:31Z state=OPEN/stage=START | files: 7c8026f7-905d-4917-b6d4-9c767969d558.md
```

Interpretation:
- `CP/SM-MVP-02`: stage=END, state=CLOSED — but only ~2 days old → `skipped_recent` (correct, within 30-day window).
- `CP/SM-MVP-03`: the startup checkpoint for this task, stage=START, state=OPEN → `skipped_open` (correct, active chain).

No deletions on real data. The `--apply` flag was not used.

## 6. Reservations

1. **Concurrency**: Full concurrent safety is not guaranteed. The cleanup tool is designed to run when agents are quiescent. The lock detection (`.replace.lock`, `.cp-*.create.lock`) is a best-effort guard only.

2. **TC-12 test construction**: `write_handoff()` validates that a supersedes target exists, so TC-12 bypasses the API to inject a file with a dangling `supersedes` reference directly on the filesystem. This correctly tests the cleanup module's chain reconstruction, but the test helper (`_write_handoff_raw`) manipulates the JSON structure manually.

3. **No `__init__.py` export**: `CleanupReport`, `ChainReport`, and `run_cleanup` are not added to `sxag/memory/__init__.py`. The spec did not request this, and adding them would change the public API surface of the existing module.

4. **Checkpoint `created_at_utc` availability**: The `Checkpoint.created_at_utc` field is inherited from the underlying `Handoff` object. The cleanup module uses this field directly from the handoff layer, which is correct per the data model.

## 7. Verdict

**PASS**

All 30 specified test cases pass. 157 non-regression tests pass. The dry-run on real data works correctly. No existing files modified. Eligibility rules, deletion order (head→root), lock detection, symlink refusal, dry_run default, concurrency warning, and Git note are all implemented and documented.
