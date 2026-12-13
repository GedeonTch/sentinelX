"""tests/test_sxag_memory_checkpoint_concurrency.py — SM-CP-01 R3.

Le defaut R3 : huit START simultanes creaient plusieurs racines independantes.
Le correctif ajoute un verrou de creation initiale par `project_id + task_ref`.
"""

from __future__ import annotations

import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]

if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from sxag.memory import HandoffValidationError  # noqa: E402
from sxag.memory import checkpoint as checkpoint_module  # noqa: E402
from sxag.memory.checkpoint import (  # noqa: E402
    create_lock_path,
    latest_checkpoint,
    list_checkpoints,
    write_checkpoint,
)

BASE = "6e719a2c81eea813d8f02b56c61d949f9345dafe"
TASK = "SM-CP-01-R3"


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


def _fields(repo: Path, mem: Path, **overrides) -> dict:
    data = {
        "project_id": "sentinelx",
        "task": TASK,
        "stage": "START",
        "objective": "Prove that only one START root can exist.",
        "work_state": "started",
        "next_action": "read the chain",
        "sender": "agent-a",
        "recipient": "agent-b",
        "session_id": "session-2026-12-13",
        "progress": ("read the ticket",),
        "files": ("docs/note.md",),
        "commits": (BASE,),
        "proofs": ("sxag/evidence/proof.md",),
        "local_changes": "none",
        "preservation": "committed",
        "memory_root": mem,
        "repo_root": repo,
    }
    data.update(overrides)
    return data


def _start(repo: Path, mem: Path, **overrides):
    return write_checkpoint(**_fields(repo, mem, **overrides))


def _documents(mem: Path) -> list[Path]:
    return sorted((mem / "sentinelx").glob("*.md"))


def _locks(mem: Path) -> list[Path]:
    return sorted((mem / "sentinelx").glob("*.create.lock"))


def _chain(repo: Path, mem: Path):
    return list_checkpoints(TASK, project_id="sentinelx", memory_root=mem, repo_root=repo)


# ------------------------------------------------------------------ R3-01


def test_r3_01_eight_threads_create_exactly_one_start(repo: Path, mem: Path) -> None:
    def attempt(index: int) -> str:
        try:
            _start(repo, mem, progress=("thread %d" % index,))
            return "ok"
        except HandoffValidationError as exc:
            return exc.code

    with ThreadPoolExecutor(max_workers=8) as pool:
        outcomes = list(pool.map(attempt, range(8)))

    assert outcomes.count("ok") == 1
    assert set(outcomes) - {"ok"} <= {"checkpoint.start_conflict"}
    chain = _chain(repo, mem)
    assert len(chain) == 1
    assert chain[0].supersedes is None
    assert chain[0].superseded_by is None
    assert len(_documents(mem)) == 1
    assert _locks(mem) == []


# ------------------------------------------------------------------ R3-02


CHILD = r"""
import os, sys, time
from pathlib import Path

repo, mem, ready = (Path(value) for value in sys.argv[1:4])
sys.path.insert(0, str(repo))

from sxag.memory import write_checkpoint

ready.mkdir(exist_ok=True)
(ready / ("%d.ready" % os.getpid())).write_text("", encoding="ascii")

deadline = time.monotonic() + 20.0
while len(list(ready.iterdir())) < 8:
    if time.monotonic() > deadline:
        print("ERR barrier.timeout")
        raise SystemExit(0)
    time.sleep(0.01)

try:
    write_checkpoint(
        project_id="sentinelx",
        task="SM-CP-01-R3",
        stage="START",
        objective="Prove that only one START root can exist.",
        work_state="started",
        next_action="read the chain",
        sender="agent-a",
        recipient="agent-b",
        session_id="session-2026-12-13",
        progress=("process %d" % os.getpid(),),
        files=("docs/note.md",),
        commits=("6e719a2c81eea813d8f02b56c61d949f9345dafe",),
        proofs=("sxag/evidence/proof.md",),
        local_changes="none",
        preservation="committed",
        memory_root=mem,
        repo_root=repo,
    )
except Exception as exc:
    code = getattr(exc, "code", type(exc).__name__)
    print("ERR %s" % code)
else:
    print("OK")
"""


def test_r3_02_eight_processes_create_exactly_one_start(
    repo: Path, mem: Path, tmp_path: Path
) -> None:
    ready = tmp_path / "ready"
    env = dict(os.environ)
    env["PYTHONPATH"] = str(REPO)
    processes = [
        subprocess.Popen(
            [sys.executable, "-c", CHILD, str(repo), str(mem), str(ready)],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            env=env,
        )
        for _ in range(8)
    ]
    outputs = []
    for process in processes:
        stdout, stderr = process.communicate(timeout=60)
        assert process.returncode == 0, stderr
        outputs.append(stdout.strip().splitlines()[-1] if stdout.strip() else "")
    assert outputs.count("OK") == 1, outputs
    assert set(outputs) - {"OK"} <= {"ERR checkpoint.start_conflict"}, outputs

    chain = _chain(repo, mem)
    assert len(chain) == 1
    assert chain[0].supersedes is None
    assert len(_documents(mem)) == 1
    assert _locks(mem) == []


# ------------------------------------------------------------------ R3-03


def test_r3_03_second_sequential_start_is_refused(repo: Path, mem: Path) -> None:
    first = _start(repo, mem)
    with pytest.raises(HandoffValidationError) as exc:
        _start(repo, mem)
    assert exc.value.code == "checkpoint.start_conflict"
    assert len(_documents(mem)) == 1
    assert _chain(repo, mem)[0].handoff_id == first.handoff_id


# ------------------------------------------------------------------ R3-04


def test_r3_04_failure_during_creation_releases_the_lock(
    repo: Path, mem: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def explode(**kwargs):
        raise RuntimeError("simulated write failure")

    monkeypatch.setattr(checkpoint_module, "write_handoff", explode)
    with pytest.raises(RuntimeError):
        _start(repo, mem)
    assert _locks(mem) == []
    monkeypatch.undo()

    created = _start(repo, mem)
    assert created.stage == "START"
    assert _locks(mem) == []


# ------------------------------------------------------------------ R3-05


def test_r3_05_busy_lock_is_refused_after_the_wait_limit(
    repo: Path, mem: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = create_lock_path(TASK, project_id="sentinelx", memory_root=mem)
    path.write_text("pid=0\ntask_ref=CP/%s\n" % TASK, encoding="ascii")
    os.chmod(path, 0o600)
    monkeypatch.setattr(checkpoint_module, "CREATE_LOCK_WAIT_SECONDS", 0.2)

    started = time.monotonic()
    with pytest.raises(HandoffValidationError) as exc:
        _start(repo, mem)
    elapsed = time.monotonic() - started

    assert exc.value.code == "checkpoint.start_locked"
    assert elapsed >= 0.2
    assert path.exists()
    assert _documents(mem) == []


# ------------------------------------------------------------------ R3-06


def test_r3_06_stale_lock_is_never_removed_automatically(
    repo: Path, mem: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = create_lock_path(TASK, project_id="sentinelx", memory_root=mem)
    content = "pid=999999\ntask_ref=CP/%s\ncreated_at_utc=2026-01-01T00:00:00Z\n" % TASK
    path.write_text(content, encoding="ascii")
    os.chmod(path, 0o600)
    monkeypatch.setattr(checkpoint_module, "CREATE_LOCK_WAIT_SECONDS", 0.2)

    for _ in range(2):
        with pytest.raises(HandoffValidationError) as exc:
            _start(repo, mem)
        assert exc.value.code == "checkpoint.start_locked"
        assert path.exists()
        assert path.read_text(encoding="ascii") == content


# ------------------------------------------------------------------ R3-07


def test_r3_07_symlink_and_path_traversal_are_still_refused(
    repo: Path, mem: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Le nom du verrou ne contient jamais la tache brute : pas de traversal.
    path = create_lock_path(TASK, project_id="sentinelx", memory_root=mem)
    assert path.parent == (mem / "sentinelx").resolve()
    assert "/" not in path.name and ".." not in path.name
    for bad in ("../escape", "a/b", ".", ".."):
        with pytest.raises(HandoffValidationError) as exc:
            create_lock_path(bad, project_id="sentinelx", memory_root=mem)
        assert exc.value.code == "checkpoint.invalid_task"

    # Un verrou symlink n'est jamais suivi et n'est jamais supprime.
    target = tmp_path / "outside.lock"
    target.write_text("outside\n", encoding="ascii")
    project = mem / "sentinelx"
    link = project / path.name
    if link.exists():
        link.unlink()
    link.symlink_to(target)
    with pytest.raises(HandoffValidationError) as exc:
        _start(repo, mem)
    assert exc.value.code == "path.symlink_refused"
    assert link.is_symlink()
    assert target.read_text(encoding="ascii") == "outside\n"
    assert _documents(mem) == []


# ------------------------------------------------------------------ R3-08


def test_r3_08_step_risk_and_handover_chains_still_work(
    repo: Path, mem: Path
) -> None:
    start = _start(repo, mem)
    step = write_checkpoint(
        **_fields(repo, mem, stage="STEP", progress=("module written",))
    )
    risk = write_checkpoint(
        **_fields(
            repo,
            mem,
            stage="RISK",
            local_changes="1 file modified, not committed",
            preservation="local-only",
            commits=(),
            next_action="commit before any restructure",
        )
    )
    handover = write_checkpoint(
        **_fields(
            repo,
            mem,
            stage="HANDOVER",
            sender="agent-a",
            recipient="agent-c",
            next_action="agent-c resumes the task",
        )
    )

    chain = _chain(repo, mem)
    assert [item.handoff_id for item in chain] == [
        start.handoff_id,
        step.handoff_id,
        risk.handoff_id,
        handover.handoff_id,
    ]
    for previous, following in zip(chain, chain[1:]):
        assert previous.superseded_by == following.handoff_id
    assert latest_checkpoint(
        TASK, project_id="sentinelx", memory_root=mem, repo_root=repo
    ).handoff_id == handover.handoff_id
    assert _locks(mem) == []
