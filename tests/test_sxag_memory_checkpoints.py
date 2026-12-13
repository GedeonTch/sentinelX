"""tests/test_sxag_memory_checkpoints.py — SM-CP-01 : checkpoints operationnels.

Couvre CP-01 a CP-11. CP-12 (aucune modification du Core, Registry, Harness,
Gates, C8 ou R8) est verifie par l'inventaire Git du rapport.
"""

from __future__ import annotations

import json
import sys
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]

if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from sxag.memory import (  # noqa: E402
    FIELDS,
    HandoffSecretError,
    HandoffValidationError,
    read_handoff,
    write_handoff,
)
from sxag.memory.checkpoint import (  # noqa: E402
    CHECKPOINT_TASK_PREFIX,
    Checkpoint,
    checkpoint_task_ref,
    is_checkpoint,
    latest_checkpoint,
    list_checkpoints,
    read_checkpoint,
    resume_brief,
    write_checkpoint,
    write_handover,
)

BASE = "6e719a2c81eea813d8f02b56c61d949f9345dafe"


@pytest.fixture()
def repo(tmp_path: Path) -> Path:
    root = tmp_path / "repo"
    (root / "sxag" / "evidence").mkdir(parents=True)
    (root / "sxag" / "evidence" / "proof.md").write_text("proof\n", encoding="utf-8")
    (root / "sxag" / "memory").mkdir(parents=True)
    (root / "sxag" / "memory" / "handoff.py").write_text("# module\n", encoding="utf-8")
    (root / "docs").mkdir()
    (root / "docs" / "note.md").write_text("note\n", encoding="utf-8")
    return root


@pytest.fixture()
def mem(tmp_path: Path) -> Path:
    root = tmp_path / "memory"
    root.mkdir()
    return root


def _fields(repo: Path, mem: Path, **overrides) -> dict:
    data = {
        "project_id": "sentinelx",
        "task": "SM-CP-01",
        "stage": "START",
        "objective": "Implement operational checkpoints.",
        "work_state": "started",
        "next_action": "write the checkpoint module",
        "sender": "agent-a",
        "recipient": "agent-b",
        "session_id": "session-2026-12-13",
        "progress": ("read the ticket",),
        "tests": (("pytest -q tests/test_sxag_memory_checkpoints.py", "PASS"),),
        "files": ("sxag/memory/handoff.py", "docs/note.md"),
        "commits": (BASE,),
        "proofs": ("sxag/evidence/proof.md",),
        "risks": ("the replacement lock needs manual recovery",),
        "local_changes": "none",
        "preservation": "committed",
        "memory_root": mem,
        "repo_root": repo,
    }
    data.update(overrides)
    return data


def _cp(repo: Path, mem: Path, **overrides) -> Checkpoint:
    return write_checkpoint(**_fields(repo, mem, **overrides))


def _error_code(exc: pytest.ExceptionInfo) -> str:
    return exc.value.code


def _documents(mem: Path) -> list[Path]:
    return sorted((mem / "sentinelx").glob("*.md"))


# ------------------------------------------------------------------ CP-01


def test_cp01_initial_checkpoint_is_written(repo: Path, mem: Path) -> None:
    checkpoint = _cp(repo, mem)

    assert checkpoint.stage == "START"
    assert checkpoint.task == "SM-CP-01"
    assert checkpoint.supersedes is None
    assert checkpoint.superseded_by is None
    assert checkpoint.objective == "Implement operational checkpoints."
    assert checkpoint.work_state == "started"
    assert checkpoint.next_action == "write the checkpoint module"
    assert checkpoint.progress == ("read the ticket",)
    assert checkpoint.tests == (
        ("pytest -q tests/test_sxag_memory_checkpoints.py", "PASS"),
    )
    assert checkpoint.files == ("sxag/memory/handoff.py", "docs/note.md")
    assert checkpoint.commits == (BASE,)
    assert checkpoint.base_commit == BASE
    assert checkpoint.proofs == ("sxag/evidence/proof.md",)
    assert checkpoint.risks == ("the replacement lock needs manual recovery",)
    assert checkpoint.local_changes == "none"
    assert checkpoint.preservation == "committed"
    assert checkpoint.handoff.task_ref == CHECKPOINT_TASK_PREFIX + "SM-CP-01"
    assert checkpoint.path.is_file()
    assert checkpoint.path.name == checkpoint.handoff_id + ".md"
    assert checkpoint.handoff_id in checkpoint.path.read_text(encoding="utf-8")


def test_cp01_start_requires_an_empty_chain(repo: Path, mem: Path) -> None:
    _cp(repo, mem)
    with pytest.raises(HandoffValidationError) as exc:
        _cp(repo, mem)
    assert _error_code(exc) == "checkpoint.start_conflict"
    assert len(_documents(mem)) == 1


def test_cp01_first_checkpoint_needs_a_commit(repo: Path, mem: Path) -> None:
    with pytest.raises(HandoffValidationError) as exc:
        _cp(repo, mem, commits=(), preservation="none")
    assert _error_code(exc) == "checkpoint.invalid_field"


def test_cp01_non_start_stage_needs_a_chain(repo: Path, mem: Path) -> None:
    with pytest.raises(HandoffValidationError) as exc:
        _cp(repo, mem, stage="STEP")
    assert _error_code(exc) == "checkpoint.missing_start"


# ------------------------------------------------------------------ CP-02


def test_cp02_step_checkpoint_chains_to_the_previous_one(
    repo: Path, mem: Path
) -> None:
    start = _cp(repo, mem)
    step = _cp(repo, mem, stage="STEP", progress=("module written",))

    assert step.supersedes == start.handoff_id
    reloaded = read_checkpoint(start.handoff_id, project_id="sentinelx", memory_root=mem, repo_root=repo)
    assert reloaded.superseded_by == step.handoff_id
    assert len(_documents(mem)) == 2


def test_cp02_explicit_supersedes_must_be_the_head(repo: Path, mem: Path) -> None:
    start = _cp(repo, mem)
    step = _cp(repo, mem, stage="STEP", supersedes=start.handoff_id)
    assert step.supersedes == start.handoff_id

    with pytest.raises(HandoffValidationError) as exc:
        _cp(repo, mem, stage="STEP", supersedes=str(uuid.uuid4()))
    assert _error_code(exc) == "checkpoint.invalid_chain"
    assert len(_documents(mem)) == 2


# ------------------------------------------------------------------ CP-03


def test_cp03_risk_checkpoint_before_a_risky_operation(
    repo: Path, mem: Path
) -> None:
    _cp(repo, mem)
    risky = _cp(
        repo,
        mem,
        stage="RISK",
        work_state="tests half written",
        local_changes="2 files modified, not committed",
        preservation="local-only",
        next_action="commit the work before any restructure",
    )

    assert risky.stage == "RISK"
    assert risky.local_changes == "2 files modified, not committed"
    assert risky.preservation == "local-only"
    brief = resume_brief(risky)
    assert "commit the work before any restructure" in brief
    assert "not in Git" in brief


def test_cp03_invalid_stage_and_preservation_are_refused(
    repo: Path, mem: Path
) -> None:
    with pytest.raises(HandoffValidationError) as exc:
        _cp(repo, mem, stage="BEGIN")
    assert _error_code(exc) == "checkpoint.invalid_stage"

    with pytest.raises(HandoffValidationError) as exc:
        _cp(repo, mem, preservation="maybe")
    assert _error_code(exc) == "checkpoint.invalid_preservation"
    assert len(_documents(mem)) == 0


# ------------------------------------------------------------------ CP-04


def test_cp04_chain_is_linear_and_ordered(repo: Path, mem: Path) -> None:
    start = _cp(repo, mem)
    step = _cp(repo, mem, stage="STEP")
    end = _cp(repo, mem, stage="END", state="CLOSED")

    chain = list_checkpoints(
        "SM-CP-01", project_id="sentinelx", memory_root=mem, repo_root=repo
    )
    assert [item.handoff_id for item in chain] == [
        start.handoff_id,
        step.handoff_id,
        end.handoff_id,
    ]
    assert [item.stage for item in chain] == ["START", "STEP", "END"]
    for previous, following in zip(chain, chain[1:]):
        assert previous.superseded_by == following.handoff_id
    assert chain[-1].superseded_by is None


def test_cp04_previous_checkpoints_are_never_rewritten(
    repo: Path, mem: Path
) -> None:
    start = _cp(repo, mem)
    before = start.path.read_bytes()
    _cp(repo, mem, stage="STEP")

    assert start.path.read_bytes() == before
    stored = read_handoff(
        start.handoff_id, project_id="sentinelx", memory_root=mem, repo_root=repo
    )
    assert stored.content_sha256 == start.content_sha256


# ------------------------------------------------------------------ CP-05


def test_cp05_latest_checkpoint_is_the_head(repo: Path, mem: Path) -> None:
    _cp(repo, mem)
    step = _cp(repo, mem, stage="STEP")
    last = _cp(repo, mem, stage="STEP", next_action="run the full suite")

    latest = latest_checkpoint(
        "SM-CP-01", project_id="sentinelx", memory_root=mem, repo_root=repo
    )
    assert latest is not None
    assert latest.handoff_id == last.handoff_id
    assert latest.handoff_id != step.handoff_id
    assert len(_documents(mem)) == 3


def test_cp05_latest_is_none_without_checkpoints(repo: Path, mem: Path) -> None:
    assert latest_checkpoint(
        "SM-CP-01", project_id="sentinelx", memory_root=mem, repo_root=repo
    ) is None
    assert list_checkpoints(
        "SM-CP-01", project_id="sentinelx", memory_root=mem, repo_root=repo
    ) == []


def test_cp05_checkpoint_chain_is_isolated_per_task(repo: Path, mem: Path) -> None:
    _cp(repo, mem)
    assert latest_checkpoint(
        "OTHER-01", project_id="sentinelx", memory_root=mem, repo_root=repo
    ) is None


# ------------------------------------------------------------------ CP-06


def test_cp06_resume_brief_contains_the_expected_context(
    repo: Path, mem: Path
) -> None:
    checkpoint = _cp(repo, mem, stage="START")
    brief = resume_brief(checkpoint)

    assert checkpoint.handoff_id in brief
    assert "stage=START" in brief
    assert "task=SM-CP-01" in brief
    assert "Implement operational checkpoints." in brief
    assert "started" in brief
    assert "read the ticket" in brief
    assert "pytest -q tests/test_sxag_memory_checkpoints.py => PASS" in brief
    assert "sxag/memory/handoff.py" in brief
    assert BASE in brief
    assert "the replacement lock needs manual recovery" in brief
    assert "preservation: committed" in brief
    assert "write the checkpoint module" in brief


def test_cp06_another_agent_reads_the_same_checkpoint(
    repo: Path, mem: Path
) -> None:
    checkpoint = _cp(repo, mem)
    other = read_checkpoint(
        checkpoint.handoff_id,
        project_id="sentinelx",
        memory_root=mem,
        repo_root=repo,
    )
    assert other == checkpoint
    assert other.content_sha256 == checkpoint.content_sha256


# ------------------------------------------------------------------ CP-07


def test_cp07_handover_names_the_next_agent(repo: Path, mem: Path) -> None:
    _cp(repo, mem)
    fields = _fields(
        repo,
        mem,
        objective="Review the checkpoint module.",
        work_state="checkpoints written",
        next_action="start the independent review",
    )
    for key in ("sender", "recipient", "stage"):
        fields.pop(key)
    handover = write_handover(
        sender="agent-a", recipient="agent-c", **fields
    )

    assert handover.stage == "HANDOVER"
    assert handover.sender == "agent-a"
    assert handover.recipient == "agent-c"
    assert handover.supersedes is not None
    assert "agent-c" in resume_brief(handover)


def test_cp07_handover_requires_a_different_recipient(
    repo: Path, mem: Path
) -> None:
    fields = _fields(repo, mem)
    for key in ("sender", "recipient", "stage"):
        fields.pop(key)
    with pytest.raises(HandoffValidationError) as exc:
        write_handover(sender="agent-a", recipient="agent-a", **fields)
    assert _error_code(exc) == "checkpoint.invalid_recipient"
    assert len(_documents(mem)) == 0


# ------------------------------------------------------------------ CP-08


def test_cp08_local_only_work_is_flagged_as_not_preserved(
    repo: Path, mem: Path
) -> None:
    _cp(repo, mem)
    checkpoint = _cp(
        repo,
        mem,
        stage="STEP",
        local_changes="1 file modified in the workspace",
        preservation="local-only",
    )
    brief = resume_brief(checkpoint)
    assert "not in Git" in brief
    assert "local_changes: 1 file modified in the workspace" in brief


def test_cp08_preservation_must_match_the_declared_state(
    repo: Path, mem: Path
) -> None:
    _cp(repo, mem)

    with pytest.raises(HandoffValidationError) as exc:
        _cp(repo, mem, stage="STEP", local_changes="2 files", preservation="committed")
    assert _error_code(exc) == "checkpoint.inconsistent_preservation"

    with pytest.raises(HandoffValidationError) as exc:
        _cp(repo, mem, stage="STEP", preservation="local-only")
    assert _error_code(exc) == "checkpoint.inconsistent_preservation"

    with pytest.raises(HandoffValidationError) as exc:
        _cp(repo, mem, stage="STEP", commits=(), preservation="committed")
    assert _error_code(exc) == "checkpoint.inconsistent_preservation"

    with pytest.raises(HandoffValidationError) as exc:
        _cp(repo, mem, stage="STEP", preservation="none")
    assert _error_code(exc) == "checkpoint.inconsistent_preservation"
    assert len(_documents(mem)) == 1


def test_cp08_committed_declaration_warns_about_the_remote(
    repo: Path, mem: Path
) -> None:
    checkpoint = _cp(repo, mem, preservation="committed")
    assert "not declared as pushed" in resume_brief(checkpoint)


# ------------------------------------------------------------------ CP-09


def test_cp09_secret_detection_still_applies(repo: Path, mem: Path) -> None:
    with pytest.raises(HandoffSecretError):
        _cp(repo, mem, objective="deploy with ghp_" + "a" * 36)
    assert len(_documents(mem)) == 0


def test_cp09_paths_and_evidence_are_still_validated(
    repo: Path, mem: Path
) -> None:
    with pytest.raises(HandoffValidationError) as exc:
        _cp(repo, mem, files=("../escape.txt",))
    assert exc.value.code.startswith("reference.")

    with pytest.raises(HandoffValidationError) as exc:
        _cp(repo, mem, proofs=("sxag/evidence/missing.md",))
    assert _error_code(exc) == "reference.missing"
    assert len(_documents(mem)) == 0


def test_cp09_checkpoint_uses_only_schema_v1_fields(repo: Path, mem: Path) -> None:
    checkpoint = _cp(repo, mem)
    text = checkpoint.path.read_text(encoding="utf-8")
    begin = "<!-- sentinelx-handoff-v1:begin -->"
    end = "<!-- sentinelx-handoff-v1:end -->"
    payload = text[text.index(begin) + len(begin) : text.index(end)].strip()
    assert set(json.loads(payload)) == set(FIELDS)


def test_cp09_plain_handoff_is_not_a_checkpoint(repo: Path, mem: Path) -> None:
    handoff = write_handoff(
        project_id="sentinelx",
        sender="agent-a",
        recipient="agent-b",
        session_id="session-2026-12-13",
        task_ref="SM-MVP-01",
        base_commit=BASE,
        status_summary="Plain handoff.",
        memory_root=mem,
        repo_root=repo,
    )
    assert is_checkpoint(handoff) is False
    with pytest.raises(HandoffValidationError) as exc:
        read_checkpoint(
            handoff.handoff_id,
            project_id="sentinelx",
            memory_root=mem,
            repo_root=repo,
        )
    assert _error_code(exc) == "checkpoint.invalid_task_ref"


def test_cp09_task_reference_is_validated() -> None:
    assert checkpoint_task_ref("SM-CP-01") == "CP/SM-CP-01"
    for bad in ("", "a/b", "-lead", "x" * 121, "task with space"):
        with pytest.raises(HandoffValidationError) as exc:
            checkpoint_task_ref(bad)
        assert _error_code(exc) == "checkpoint.invalid_task"


# ------------------------------------------------------------------ CP-10


def test_cp10_concurrent_checkpoints_keep_a_single_linear_chain(
    repo: Path, mem: Path
) -> None:
    start = _cp(repo, mem)

    def attempt(index: int) -> str:
        try:
            _cp(
                repo,
                mem,
                stage="STEP",
                progress=("parallel writer %d" % index,),
                next_action="continue %d" % index,
            )
            return "ok"
        except HandoffValidationError as exc:
            return exc.code

    with ThreadPoolExecutor(max_workers=4) as pool:
        outcomes = list(pool.map(attempt, range(4)))

    assert "ok" in outcomes
    failures = [code for code in outcomes if code != "ok"]
    assert set(failures) <= {"replacement.conflict"}

    chain = list_checkpoints(
        "SM-CP-01", project_id="sentinelx", memory_root=mem, repo_root=repo
    )
    assert len(chain) == 1 + outcomes.count("ok")
    assert chain[0].handoff_id == start.handoff_id
    for previous, following in zip(chain, chain[1:]):
        assert previous.superseded_by == following.handoff_id
    assert chain[-1].superseded_by is None
    assert all(path.suffix == ".md" for path in _documents(mem))


def test_cp10_agent_b_resumes_after_agent_a_disappears(
    repo: Path, mem: Path
) -> None:
    start = _cp(repo, mem, stage="START")
    step = _cp(repo, mem, stage="STEP", progress=("module written",))
    risk = _cp(
        repo,
        mem,
        stage="RISK",
        work_state="tests half written",
        local_changes="2 files modified, not committed",
        preservation="local-only",
        next_action="commit the work before any restructure",
    )

    # Agent A stops here: its model is unavailable. Agent B starts from scratch.
    latest = latest_checkpoint(
        "SM-CP-01", project_id="sentinelx", memory_root=mem, repo_root=repo
    )
    assert latest is not None
    assert latest.handoff_id == risk.handoff_id

    brief = resume_brief(latest)
    assert "Implement operational checkpoints." in brief
    assert "commit the work before any restructure" in brief
    assert "2 files modified" in brief
    assert "not in Git" in brief
    assert BASE in brief

    history = list_checkpoints(
        "SM-CP-01", project_id="sentinelx", memory_root=mem, repo_root=repo
    )
    assert [item.handoff_id for item in history] == [
        start.handoff_id,
        step.handoff_id,
        risk.handoff_id,
    ]
    for item in history:
        read_handoff(
            item.handoff_id,
            project_id="sentinelx",
            memory_root=mem,
            repo_root=repo,
        )


# ------------------------------------------------------------------ CP-11


def test_cp11_agents_md_documents_checkpointing() -> None:
    text = (REPO / "AGENTS.md").read_text(encoding="utf-8")
    assert "sxag/memory/README.md" in text
    assert "write_checkpoint" in text
    assert "latest_checkpoint" in text
    assert "resume_brief" in text
    assert "write_handover" in text
    assert "Un checkpoint ne sauvegarde **pas** le code" in text
