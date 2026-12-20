"""Tests hermetiques du point d'entree CLI des checkpoints Shared Memory.

Le CLI `sxag.memory.checkpoint_cli` ne cree ni format ni stockage : il confine
la requete a `.sxag/checkpoint-request.json` et delegue a
`sxag.memory.checkpoint`.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
TASK = "SXAG-CLI-TEST-01"
PROJECT_ID = "sentinelx"


def _run_git(repo: Path, *arguments: str) -> str:
    completed = subprocess.run(
        ["git", *arguments],
        cwd=repo,
        check=True,
        capture_output=True,
        text=True,
    )
    return completed.stdout.strip()


def _make_project(tmp_path: Path) -> tuple[Path, str]:
    repo = tmp_path / "project"
    repo.mkdir()
    _run_git(repo, "init", "-q")
    _run_git(repo, "config", "user.name", "SXAG Test")
    _run_git(repo, "config", "user.email", "sxag-test@example.invalid")
    (repo / "sxag/memory/handoffs").mkdir(parents=True)
    (repo / ".sxag").mkdir()
    (repo / "README.md").write_text("test project\n", encoding="utf-8")
    _run_git(repo, "add", "README.md", "sxag/memory/handoffs")
    _run_git(repo, "commit", "-q", "-m", "baseline")
    return repo, _run_git(repo, "rev-parse", "HEAD")


def _request(
    commits: list[str],
    *,
    stage: str = "START",
    objective: str = "Verifier le CLI de checkpoint",
    **extra,
) -> dict:
    payload = {
        "project_id": PROJECT_ID,
        "task": TASK,
        "stage": stage,
        "objective": objective,
        "work_state": "checkpoint CLI et stockage existant operationnels",
        "next_action": "continuer la verification",
        "sender": "agent:sxag-test",
        "recipient": "agent:sxag-test-next",
        "session_id": "ses_cli_test",
        "commits": commits,
        "files": ["README.md"],
        "local_changes": "none",
        "preservation": "committed" if commits else "none",
    }
    payload.update(extra)
    return payload


def _write_request(repo: Path, payload: object) -> Path:
    path = repo / ".sxag/checkpoint-request.json"
    if isinstance(payload, str):
        path.write_text(payload, encoding="utf-8")
    else:
        path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return path


def _run_cli(
    repo: Path, command: str, argument: str = ".sxag/checkpoint-request.json"
) -> subprocess.CompletedProcess[str]:
    environment = os.environ.copy()
    environment["PYTHONPATH"] = str(REPO_ROOT)
    return subprocess.run(
        [
            sys.executable,
            "-m",
            "sxag.memory.checkpoint_cli",
            command,
            argument,
        ],
        cwd=repo,
        env=environment,
        capture_output=True,
        text=True,
    )


def test_write_start_then_step_and_verify_reuses_existing_memory(tmp_path):
    repo, head = _make_project(tmp_path)
    _write_request(repo, _request([head]))

    wrote = _run_cli(repo, "write")
    assert wrote.returncode == 0, wrote.stderr
    result = json.loads(wrote.stdout)
    assert result["status"] == "OK"
    assert result["command"] == "write"
    assert result["stage"] == "START"
    assert result["base_commit"] == head
    assert result["commits"] == [head]
    assert result["chain_length"] == 1
    assert result["path"].startswith("sxag/memory/handoffs/%s/" % PROJECT_ID)
    assert result["resume_brief"].startswith("CHECKPOINT ")

    verified = _run_cli(repo, "verify")
    assert verified.returncode == 0, verified.stderr
    verified_result = json.loads(verified.stdout)
    assert verified_result["status"] == "OK"
    assert verified_result["command"] == "verify"
    assert verified_result["handoff_id"] == result["handoff_id"]
    assert verified_result["content_sha256"] == result["content_sha256"]

    # STEP sans nouveau commit : le protocole existant herite du base_commit.
    _write_request(
        repo,
        _request(
            [],
            stage="STEP",
            objective="Etape intermediaire verifiee",
            work_state="etape intermediaire enregistree",
            next_action="enregistrer la suite",
            preservation="none",
            progress=["etape intermediaire"],
            tests=[["pytest -q", "passed"]],
        ),
    )
    stepped = _run_cli(repo, "write")
    assert stepped.returncode == 0, stepped.stderr
    step_result = json.loads(stepped.stdout)
    assert step_result["stage"] == "STEP"
    assert step_result["chain_length"] == 2
    assert step_result["supersedes"] == result["handoff_id"]
    assert step_result["base_commit"] == head
    assert _run_cli(repo, "verify").returncode == 0
    assert (
        len(list((repo / "sxag/memory/handoffs" / PROJECT_ID).glob("*.md"))) == 2
    )

    # Le stockage reste le format handoff existant, lisible par checkpoint.py.
    check = subprocess.run(
        [
            sys.executable,
            "-c",
            (
                "from pathlib import Path;"
                "from sxag.memory.checkpoint import list_checkpoints;"
                "root=Path('sxag/memory/handoffs').resolve();"
                "chain=list_checkpoints(%r,project_id=%r,memory_root=root,repo_root=Path('.').resolve());"
                "print(len(chain), chain[-1].stage, chain[-1].supersedes is not None)"
            )
            % (TASK, PROJECT_ID),
        ],
        cwd=repo,
        env={**os.environ, "PYTHONPATH": str(REPO_ROOT)},
        capture_output=True,
        text=True,
        check=True,
    )
    assert check.stdout.strip() == "2 STEP True"


def test_verify_backs_supersedes_and_detects_mismatch(tmp_path):
    repo, head = _make_project(tmp_path)
    _write_request(repo, _request([head]))
    start = json.loads(_run_cli(repo, "write").stdout)

    payload = _request(
        [],
        stage="STEP",
        objective="Etape avec supersedes explicite",
        preservation="none",
        supersedes=start["handoff_id"],
    )
    _write_request(repo, payload)
    stepped = _run_cli(repo, "write")
    assert stepped.returncode == 0, stepped.stderr
    assert json.loads(stepped.stdout)["supersedes"] == start["handoff_id"]
    assert _run_cli(repo, "verify").returncode == 0

    # Un changement de requete apres ecriture ne doit jamais etre accepte.
    payload["objective"] = "Objectif divergent"
    _write_request(repo, payload)
    mismatch = _run_cli(repo, "verify")
    assert mismatch.returncode == 1
    assert json.loads(mismatch.stderr)["status"] == "ERROR"
    assert "verify_mismatch" in json.loads(mismatch.stderr)["error"] or "mismatch" in json.loads(mismatch.stderr)["error"]


def test_cli_confines_request_path_and_rejects_symlinks(tmp_path):
    repo, head = _make_project(tmp_path)
    _write_request(repo, _request([head]))

    wrong_path = _run_cli(repo, "write", "sxag/memory/handoffs/request.json")
    assert wrong_path.returncode == 1
    assert "invalid_request_path" in wrong_path.stderr

    request = repo / ".sxag/checkpoint-request.json"
    outside = tmp_path / "outside.json"
    outside.write_text(json.dumps(_request([head])), encoding="utf-8")
    request.unlink()
    request.symlink_to(outside)
    symlink_result = _run_cli(repo, "write")
    assert symlink_result.returncode == 1
    assert "symlink_refused" in symlink_result.stderr

    # Un repertoire .sxag symlinke vers l'exterieur est refuse.
    workspace = repo / ".sxag"
    request.unlink()
    workspace.rmdir()
    external_dir = tmp_path / "external-sxag"
    external_dir.mkdir()
    (external_dir / "checkpoint-request.json").write_text(
        json.dumps(_request([head])), encoding="utf-8"
    )
    workspace.symlink_to(external_dir, target_is_directory=True)
    dir_symlink = _run_cli(repo, "write")
    assert dir_symlink.returncode == 1
    assert "symlink_refused" in dir_symlink.stderr


def test_cli_rejects_strict_request_errors_and_missing_memory_root(tmp_path):
    repo, head = _make_project(tmp_path)
    request = _write_request(repo, _request([head]))
    payload = _request([head])
    payload["unexpected"] = "refuse"
    _write_request(repo, payload)
    unknown = _run_cli(repo, "write")
    assert unknown.returncode == 1
    assert "unknown_field" in unknown.stderr

    payload = _request([head])
    del payload["session_id"]
    _write_request(repo, payload)
    missing = _run_cli(repo, "write")
    assert missing.returncode == 1
    assert "missing_field" in missing.stderr

    payload = _request([head])
    payload["tests"] = [["only-command"]]
    _write_request(repo, payload)
    invalid_tests = _run_cli(repo, "write")
    assert invalid_tests.returncode == 1
    assert "invalid_tests" in invalid_tests.stderr

    payload = _request([head])
    payload["progress"] = "not-an-array"
    _write_request(repo, payload)
    invalid_type = _run_cli(repo, "write")
    assert invalid_type.returncode == 1
    assert "invalid_type" in invalid_type.stderr

    _write_request(repo, "{not json")
    malformed = _run_cli(repo, "write")
    assert malformed.returncode == 1

    request.write_text(json.dumps(_request([head])), encoding="utf-8")
    (repo / "sxag/memory/handoffs").rmdir()
    missing_root = _run_cli(repo, "write")
    assert missing_root.returncode == 1
    assert "memory_root_missing" in missing_root.stderr


def test_cli_requires_start_for_later_stage_and_validates_commits(tmp_path):
    repo, head = _make_project(tmp_path)
    _write_request(
        repo,
        _request([], stage="STEP", preservation="none", objective="sans START"),
    )
    missing_start = _run_cli(repo, "write")
    assert missing_start.returncode == 1
    assert "checkpoint.missing_start" in missing_start.stderr

    _write_request(repo, _request([head]))
    assert _run_cli(repo, "write").returncode == 0

    second_start = _run_cli(repo, "write")
    assert second_start.returncode == 1
    assert "checkpoint.start_conflict" in second_start.stderr

    # Le protocole existant refuse un local_change non preserve.
    _write_request(
        repo,
        _request(
            [],
            stage="RISK",
            objective="risque local",
            preservation="none",
            local_changes="modification locale non preservee",
        ),
    )
    risk = _run_cli(repo, "write")
    assert risk.returncode == 1
    assert "inconsistent_preservation" in risk.stderr
