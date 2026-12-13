"""tests/test_sxag_memory_handoff_close.py — SM-MVP-02 : fermeture explicite des handoffs.

Couvre les 14 cas obligatoires de SM-MVP-02 et des tests de non-regression
pour write_handoff(), read_handoff() et list_handoffs().
"""

from __future__ import annotations

import subprocess
import sys
import threading
import uuid
from pathlib import Path
from typing import Generator

import pytest

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from sxag.memory import (
    Handoff,
    HandoffNotFoundError,
    HandoffValidationError,
    close_handoff,
    list_handoffs,
    read_handoff,
    write_handoff,
)

BASE_COMMIT = "80837782b9dcf83ab3af9ee79cd5d19119f5f958"


# ------------------------------------------------------------------ fixtures


@pytest.fixture()
def repo(tmp_path: Path) -> Path:
    root = tmp_path / "repo"
    (root / "sxag" / "evidence").mkdir(parents=True)
    (root / "sxag" / "evidence" / "proof.md").write_text("proof\n", encoding="utf-8")
    (root / "docs").mkdir()
    (root / "docs" / "note.md").write_text("note\n", encoding="utf-8")
    return root


@pytest.fixture()
def mem(tmp_path: Path) -> Path:
    root = tmp_path / "memory"
    root.mkdir()
    return root


def _write(repo: Path, mem: Path, **overrides) -> Handoff:
    defaults = {
        "project_id": "sentinelx",
        "sender": "agent-a",
        "recipient": "agent-b",
        "session_id": "session-2026-12-14",
        "task_ref": "SM-MVP-02",
        "base_commit": BASE_COMMIT,
        "status_summary": "Open handoff for SM-MVP-02.",
        "evidence_refs": ("sxag/evidence/proof.md",),
        "decision_refs": ("DEC-02",),
        "created_at_utc": "2026-12-14T10:00:00Z",
    }
    defaults.update(overrides)
    return write_handoff(memory_root=mem, repo_root=repo, **defaults)


def _close(repo: Path, mem: Path, handoff_id: str, **overrides) -> Handoff:
    defaults = {
        "handoff_id": handoff_id,
        "project_id": "sentinelx",
        "sender": "agent-a",
        "recipient": "agent-b",
        "session_id": "session-2026-12-14",
        "base_commit": BASE_COMMIT,
        "reason": "Task completed successfully.",
    }
    defaults.update(overrides)
    return close_handoff(memory_root=mem, repo_root=repo, **defaults)


# ------------------------------------------------------------------ CM-01
# Fermeture reussie d'un handoff OPEN.


def test_cm01_successful_closure(repo: Path, mem: Path) -> None:
    original = _write(repo, mem)
    closed = _close(repo, mem, original.handoff_id)

    assert closed.state == "CLOSED"
    assert closed.supersedes == original.handoff_id
    assert closed.handoff_id != original.handoff_id
    assert closed.path.is_file()


# ------------------------------------------------------------------ CM-02
# Conservation intacte du handoff initial.


def test_cm02_original_handoff_remains_intact(repo: Path, mem: Path) -> None:
    original = _write(repo, mem)
    before_bytes = original.path.read_bytes()

    _close(repo, mem, original.handoff_id)

    assert original.path.read_bytes() == before_bytes


# ------------------------------------------------------------------ CM-03
# Successeur CLOSED present avec le bon champ supersedes.


def test_cm03_closed_successor_has_correct_supersedes(repo: Path, mem: Path) -> None:
    original = _write(repo, mem)
    closed = _close(repo, mem, original.handoff_id)

    # Reread successor from disk to confirm persistence.
    successor = read_handoff(closed.handoff_id, project_id="sentinelx", memory_root=mem, repo_root=repo)
    assert successor.state == "CLOSED"
    assert successor.supersedes == original.handoff_id

    # Original reflects superseded_by.
    reread_original = read_handoff(original.handoff_id, project_id="sentinelx", memory_root=mem, repo_root=repo)
    assert reread_original.superseded_by == closed.handoff_id


# ------------------------------------------------------------------ CM-04
# Refus d'une raison vide.


def test_cm04_empty_reason_refused(repo: Path, mem: Path) -> None:
    original = _write(repo, mem)
    with pytest.raises(HandoffValidationError) as excinfo:
        _close(repo, mem, original.handoff_id, reason="")
    assert excinfo.value.code == "close.empty_reason"
    # Original must remain intact.
    assert original.path.is_file()
    assert read_handoff(original.handoff_id, project_id="sentinelx", memory_root=mem, repo_root=repo).superseded_by is None


# ------------------------------------------------------------------ CM-05
# Refus d'une raison depassant 4 000 caracteres.


def test_cm05_reason_too_long_refused(repo: Path, mem: Path) -> None:
    original = _write(repo, mem)
    long_reason = "x" * 4001
    with pytest.raises(HandoffValidationError) as excinfo:
        _close(repo, mem, original.handoff_id, reason=long_reason)
    assert excinfo.value.code == "close.reason_too_long"


def test_cm05_reason_exactly_4000_accepted(repo: Path, mem: Path) -> None:
    original = _write(repo, mem)
    max_reason = "x" * 4000
    closed = _close(repo, mem, original.handoff_id, reason=max_reason)
    assert closed.state == "CLOSED"


# ------------------------------------------------------------------ CM-06
# Refus d'une raison contenant un saut de ligne.


def test_cm06_newline_in_reason_refused(repo: Path, mem: Path) -> None:
    original = _write(repo, mem)
    with pytest.raises(HandoffValidationError) as excinfo:
        _close(repo, mem, original.handoff_id, reason="line1\nline2")
    assert excinfo.value.code == "close.multiline_reason"


def test_cm06_carriage_return_in_reason_refused(repo: Path, mem: Path) -> None:
    original = _write(repo, mem)
    with pytest.raises(HandoffValidationError) as excinfo:
        _close(repo, mem, original.handoff_id, reason="line1\rline2")
    assert excinfo.value.code == "close.multiline_reason"


# ------------------------------------------------------------------ CM-07
# Refus d'une cible inexistante.


def test_cm07_nonexistent_target_refused(repo: Path, mem: Path) -> None:
    _write(repo, mem)  # Ensure project dir exists.
    nonexistent_id = str(uuid.uuid4())
    with pytest.raises(HandoffNotFoundError):
        _close(repo, mem, nonexistent_id)


# ------------------------------------------------------------------ CM-08
# Refus d'une cible deja remplacee.


def test_cm08_already_replaced_target_refused(repo: Path, mem: Path) -> None:
    original = _write(repo, mem)
    # Replace original with a regular write_handoff (not close).
    replacement = _write(repo, mem, supersedes=original.handoff_id, status_summary="First replacement.")
    original_bytes = original.path.read_bytes()

    with pytest.raises(HandoffValidationError) as excinfo:
        _close(repo, mem, original.handoff_id)
    assert excinfo.value.code == "replacement.conflict"
    # Original must remain intact.
    assert original.path.read_bytes() == original_bytes
    # Only two files must exist.
    assert len(list((mem / "sentinelx").glob("*.md"))) == 2


# ------------------------------------------------------------------ CM-09
# Refus d'un deuxieme successeur (deux fermetures concurrentes du meme handoff).


def test_cm09_second_closure_refused(repo: Path, mem: Path) -> None:
    original = _write(repo, mem)
    _close(repo, mem, original.handoff_id, reason="First closure.")

    with pytest.raises(HandoffValidationError) as excinfo:
        _close(repo, mem, original.handoff_id, reason="Second closure attempt.")
    assert excinfo.value.code == "replacement.conflict"


# ------------------------------------------------------------------ CM-10
# Refus d'un checkpoint CP/.


def test_cm10_checkpoint_task_ref_refused(repo: Path, mem: Path) -> None:
    cp_handoff = _write(repo, mem, task_ref="CP/SM-MVP-02")
    with pytest.raises(HandoffValidationError) as excinfo:
        _close(repo, mem, cp_handoff.handoff_id)
    assert excinfo.value.code == "close.checkpoint_refused"
    # Original must remain intact.
    assert cp_handoff.path.is_file()
    assert read_handoff(cp_handoff.handoff_id, project_id="sentinelx", memory_root=mem, repo_root=repo).superseded_by is None


def test_cm10_checkpoint_prefix_other_task_refused(repo: Path, mem: Path) -> None:
    cp_handoff = _write(repo, mem, task_ref="CP/SOME-OTHER-TASK")
    with pytest.raises(HandoffValidationError) as excinfo:
        _close(repo, mem, cp_handoff.handoff_id)
    assert excinfo.value.code == "close.checkpoint_refused"


# ------------------------------------------------------------------ CM-11
# Refus d'un handoff appartenant a un autre projet.


def test_cm11_cross_project_closure_refused(repo: Path, mem: Path) -> None:
    other_project = _write(repo, mem, project_id="other-project")
    with pytest.raises((HandoffNotFoundError, HandoffValidationError)):
        # Attempting to close a handoff from another project must fail.
        close_handoff(
            handoff_id=other_project.handoff_id,
            project_id="sentinelx",  # wrong project
            sender="agent-a",
            recipient="agent-b",
            session_id="session-2026-12-14",
            base_commit=BASE_COMMIT,
            reason="Cross-project closure attempt.",
            memory_root=mem,
            repo_root=repo,
        )
    # The handoff in its own project must remain intact.
    assert read_handoff(
        other_project.handoff_id, project_id="other-project", memory_root=mem, repo_root=repo
    ).superseded_by is None


# ------------------------------------------------------------------ CM-12
# list_handoffs(..., include_superseded=False) ne montre plus l'ancien handoff.


def test_cm12_list_excludes_original_after_closure(repo: Path, mem: Path) -> None:
    original = _write(repo, mem)
    closed = _close(repo, mem, original.handoff_id)

    open_entries = list_handoffs(
        project_id="sentinelx",
        include_superseded=False,
        memory_root=mem,
        repo_root=repo,
    )
    ids = [e.handoff_id for e in open_entries]
    assert original.handoff_id not in ids
    assert closed.handoff_id in ids


def test_cm12_list_with_include_superseded_true_shows_all(repo: Path, mem: Path) -> None:
    original = _write(repo, mem)
    closed = _close(repo, mem, original.handoff_id)

    all_entries = list_handoffs(
        project_id="sentinelx",
        include_superseded=True,
        memory_root=mem,
        repo_root=repo,
    )
    ids = {e.handoff_id for e in all_entries}
    assert original.handoff_id in ids
    assert closed.handoff_id in ids


# ------------------------------------------------------------------ CM-13
# Comportement concurrent : un seul successeur accepte.


def test_cm13_concurrent_closures_one_winner(repo: Path, mem: Path) -> None:
    original = _write(repo, mem)
    results: list[str] = []
    lock = threading.Lock()

    def attempt_close(index: int) -> None:
        try:
            close_handoff(
                handoff_id=original.handoff_id,
                project_id="sentinelx",
                sender="agent-%d" % index,
                recipient="agent-b",
                session_id="session-%d" % index,
                base_commit=BASE_COMMIT,
                reason="Concurrent closure attempt %d." % index,
                memory_root=mem,
                repo_root=repo,
            )
            with lock:
                results.append("written")
        except (HandoffValidationError, HandoffNotFoundError):
            with lock:
                results.append("rejected")

    threads = [threading.Thread(target=attempt_close, args=(i,)) for i in range(6)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    assert results.count("written") == 1
    assert results.count("rejected") == 5

    # Exactly one successor on disk.
    files = list((mem / "sentinelx").glob("*.md"))
    assert len(files) == 2
    entries = list_handoffs(project_id="sentinelx", memory_root=mem, repo_root=repo)
    successors = [e for e in entries if e.supersedes == original.handoff_id]
    assert len(successors) == 1
    assert successors[0].state == "CLOSED"


# ------------------------------------------------------------------ CM-14
# Integrite SHA du handoff ferme et de son successeur.


def test_cm14_sha_integrity_original_and_successor(repo: Path, mem: Path) -> None:
    from sxag.memory import compute_content_hash, parse_document, verify_content_hash

    original = _write(repo, mem)
    closed = _close(repo, mem, original.handoff_id)

    # Both files must pass hash verification on disk.
    for handoff in (original, closed):
        raw = handoff.path.read_bytes()
        metadata, body = parse_document(raw)
        verify_content_hash(metadata, body.encode("utf-8"))

    # Closed successor hash must match what was stored.
    closed_raw = closed.path.read_bytes()
    metadata_c, body_c = parse_document(closed_raw)
    expected_hash = compute_content_hash(metadata_c, body_c.encode("utf-8"))
    assert metadata_c["content_sha256"] == expected_hash

    # Tampered file must be detected.
    closed.path.write_bytes(closed_raw + b"tampered\n")
    with pytest.raises(Exception):
        read_handoff(closed.handoff_id, project_id="sentinelx", memory_root=mem, repo_root=repo)


# ------------------------------------------------------------------ Non-regression
# write_handoff(), read_handoff(), list_handoffs() — SM-MVP-01 behavior preserved.


def test_nr_write_read_roundtrip_unaffected(repo: Path, mem: Path) -> None:
    handoff = _write(repo, mem)
    loaded = read_handoff(handoff.handoff_id, project_id="sentinelx", memory_root=mem, repo_root=repo)
    assert loaded.handoff_id == handoff.handoff_id
    assert loaded.state == "OPEN"
    assert loaded.supersedes is None
    assert loaded.superseded_by is None


def test_nr_list_handoffs_default_includes_superseded(repo: Path, mem: Path) -> None:
    original = _write(repo, mem)
    closed = _close(repo, mem, original.handoff_id)

    # Default include_superseded=True: both returned.
    all_entries = list_handoffs(project_id="sentinelx", memory_root=mem, repo_root=repo)
    ids = {e.handoff_id for e in all_entries}
    assert original.handoff_id in ids
    assert closed.handoff_id in ids


def test_nr_write_handoff_supersedes_still_works(repo: Path, mem: Path) -> None:
    original = _write(repo, mem)
    replacement = _write(repo, mem, supersedes=original.handoff_id, status_summary="Replacement.")
    assert replacement.supersedes == original.handoff_id
    assert replacement.state == "OPEN"
    reread = read_handoff(original.handoff_id, project_id="sentinelx", memory_root=mem, repo_root=repo)
    assert reread.superseded_by == replacement.handoff_id


def test_nr_read_handoff_not_found_unaffected(repo: Path, mem: Path) -> None:
    _write(repo, mem)
    with pytest.raises(HandoffNotFoundError):
        read_handoff(str(uuid.uuid4()), project_id="sentinelx", memory_root=mem, repo_root=repo)


def test_nr_list_handoffs_state_filter_unaffected(repo: Path, mem: Path) -> None:
    _write(repo, mem, state="OPEN")
    _write(repo, mem, state="CLOSED")
    open_entries = list_handoffs(project_id="sentinelx", state="OPEN", memory_root=mem, repo_root=repo)
    closed_entries = list_handoffs(project_id="sentinelx", state="CLOSED", memory_root=mem, repo_root=repo)
    assert len(open_entries) == 1
    assert len(closed_entries) == 1
    assert open_entries[0].state == "OPEN"
    assert closed_entries[0].state == "CLOSED"


def test_nr_close_preserves_task_ref_in_successor(repo: Path, mem: Path) -> None:
    original = _write(repo, mem, task_ref="TASK-XYZ")
    closed = _close(repo, mem, original.handoff_id)
    assert closed.task_ref == "TASK-XYZ"


def test_nr_close_handoff_exported_from_package() -> None:
    import sxag.memory as pkg
    assert hasattr(pkg, "close_handoff")
    assert callable(pkg.close_handoff)
    assert "close_handoff" in pkg.__all__


# ------------------------------------------------------------------ Multi-process CM-13 variant


_CLOSE_CHILD = r"""
import sys

sys.path.insert(0, sys.argv[1])
from sxag.memory import HandoffNotFoundError, HandoffValidationError, close_handoff

repo, mem, handoff_id, project_id, index = sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5], sys.argv[6]
try:
    close_handoff(
        handoff_id=handoff_id,
        project_id=project_id,
        sender="proc-%s" % index,
        recipient="agent-b",
        session_id="session-%s" % index,
        base_commit="8083778",
        reason="Process closure attempt %s." % index,
        memory_root=mem,
        repo_root=repo,
    )
except (HandoffValidationError, HandoffNotFoundError) as exc:
    code = getattr(exc, "code", "not_found")
    print("rejected:%s" % code)
else:
    print("written")
"""


def test_cm13_concurrent_closures_multiprocess(repo: Path, mem: Path) -> None:
    original = _write(repo, mem)

    processes = [
        subprocess.Popen(
            [
                sys.executable, "-c", _CLOSE_CHILD,
                str(REPO), str(repo), str(mem),
                original.handoff_id, "sentinelx", str(i),
            ],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        for i in range(4)
    ]
    outcomes = []
    for proc in processes:
        out, err = proc.communicate(timeout=120)
        assert proc.returncode == 0, err
        outcomes.append(out.strip())

    written = [o for o in outcomes if o == "written"]
    rejected = [o for o in outcomes if o.startswith("rejected:")]
    assert len(written) == 1
    assert len(rejected) == 3

    files = list((mem / "sentinelx").glob("*.md"))
    assert len(files) == 2
    entries = list_handoffs(project_id="sentinelx", memory_root=mem, repo_root=repo)
    successors = [e for e in entries if e.supersedes == original.handoff_id]
    assert len(successors) == 1
    assert successors[0].state == "CLOSED"
