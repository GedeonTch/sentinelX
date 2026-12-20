#!/usr/bin/env python3
"""sxag/memory/checkpoint_cli.py — point d'entree meme-session des checkpoints.

Ce module ne cree ni format ni stockage nouveaux : il valide une requete JSON
strictement confinee a `.sxag/checkpoint-request.json` dans le depot courant,
puis delegue l'ecriture et la verification a `sxag.memory.checkpoint`.

Commandes prevues pour l'allowlist shell OpenCode :

    python3 -m sxag.memory.checkpoint_cli write .sxag/checkpoint-request.json
    python3 -m sxag.memory.checkpoint_cli verify .sxag/checkpoint-request.json

Le chemin de requete est fixe. Aucun chemin de memoire ou de depot arbitraire
n'est accepte depuis le JSON : la memoire reste `sxag/memory/handoffs` du depot
courant. Aucune dependance hors bibliotheque standard. Python 3.11+.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from .checkpoint import (
    latest_checkpoint,
    list_checkpoints,
    resume_brief,
    write_checkpoint,
)
from .validator import (
    HandoffError,
    HandoffValidationError,
    parse_json_strict,
)

REQUEST_RELATIVE = ".sxag/checkpoint-request.json"
MEMORY_ROOT_RELATIVE = "sxag/memory/handoffs"
MAX_REQUEST_BYTES = 64 * 1024

REQUIRED_FIELDS = (
    "project_id",
    "task",
    "stage",
    "objective",
    "work_state",
    "next_action",
    "sender",
    "recipient",
    "session_id",
)
OPTIONAL_FIELDS = (
    "progress",
    "tests",
    "files",
    "commits",
    "proofs",
    "risks",
    "local_changes",
    "preservation",
    "state",
    "supersedes",
)
ALLOWED_FIELDS = set(REQUIRED_FIELDS) | set(OPTIONAL_FIELDS)


def _string_list(payload: dict[str, Any], field: str, *, required: bool = False) -> list[str]:
    if field not in payload:
        if required:
            raise HandoffValidationError(
                "checkpoint_cli.missing_field", "field %r is required" % field
            )
        return []
    value = payload[field]
    if type(value) is not list:
        raise HandoffValidationError(
            "checkpoint_cli.invalid_type", "field %r must be a JSON array" % field
        )
    for index, item in enumerate(value):
        if type(item) is not str:
            raise HandoffValidationError(
                "checkpoint_cli.invalid_type",
                "field %r item %d must be a string" % (field, index),
            )
    return list(value)


def _tests_list(payload: dict[str, Any]) -> list[tuple[str, str]]:
    if "tests" not in payload:
        return []
    value = payload["tests"]
    if type(value) is not list:
        raise HandoffValidationError(
            "checkpoint_cli.invalid_type", "field 'tests' must be a JSON array"
        )
    tests: list[tuple[str, str]] = []
    for index, item in enumerate(value):
        if (
            type(item) is not list
            or len(item) != 2
            or type(item[0]) is not str
            or type(item[1]) is not str
        ):
            raise HandoffValidationError(
                "checkpoint_cli.invalid_tests",
                "tests[%d] must be a two-item array [command, result]" % index,
            )
        tests.append((item[0], item[1]))
    return tests


def _optional_string(payload: dict[str, Any], field: str, default: str) -> str:
    if field not in payload:
        return default
    value = payload[field]
    if type(value) is not str:
        raise HandoffValidationError(
            "checkpoint_cli.invalid_type", "field %r must be a string" % field
        )
    return value


def _supersedes(payload: dict[str, Any]) -> str | None:
    if "supersedes" not in payload or payload["supersedes"] is None:
        return None
    value = payload["supersedes"]
    if type(value) is not str:
        raise HandoffValidationError(
            "checkpoint_cli.invalid_type", "field 'supersedes' must be null or a string"
        )
    return value


def validate_request(payload: Any) -> dict[str, Any]:
    """Valide strictement la forme de la requete avant tout acces memoire."""
    if type(payload) is not dict:
        raise HandoffValidationError(
            "checkpoint_cli.invalid_request", "request must be a JSON object"
        )
    unknown = sorted(set(payload) - ALLOWED_FIELDS)
    if unknown:
        raise HandoffValidationError(
            "checkpoint_cli.unknown_field",
            "unknown request field(s): %s" % ", ".join(unknown),
        )
    missing = [field for field in REQUIRED_FIELDS if field not in payload]
    if missing:
        raise HandoffValidationError(
            "checkpoint_cli.missing_field",
            "missing request field(s): %s" % ", ".join(missing),
        )
    for field in REQUIRED_FIELDS:
        if type(payload[field]) is not str:
            raise HandoffValidationError(
                "checkpoint_cli.invalid_type", "field %r must be a string" % field
            )
    return {
        "project_id": payload["project_id"],
        "task": payload["task"],
        "stage": payload["stage"],
        "objective": payload["objective"],
        "work_state": payload["work_state"],
        "next_action": payload["next_action"],
        "sender": payload["sender"],
        "recipient": payload["recipient"],
        "session_id": payload["session_id"],
        "progress": _string_list(payload, "progress"),
        "tests": _tests_list(payload),
        "files": _string_list(payload, "files"),
        "commits": _string_list(payload, "commits"),
        "proofs": _string_list(payload, "proofs"),
        "risks": _string_list(payload, "risks"),
        "local_changes": _optional_string(payload, "local_changes", "none"),
        "preservation": _optional_string(payload, "preservation", "none"),
        "state": _optional_string(payload, "state", "OPEN"),
        "supersedes": _supersedes(payload),
    }


def _workspace_paths() -> tuple[Path, Path, Path]:
    """Resout le depot courant, la requete fixe et la memoire existante."""
    try:
        repo_root = Path.cwd().resolve(strict=True)
    except OSError as exc:
        raise HandoffValidationError(
            "checkpoint_cli.invalid_cwd", "current directory is not usable (%s)" % exc
        ) from None
    memory_root = repo_root / MEMORY_ROOT_RELATIVE
    try:
        resolved_memory = memory_root.resolve(strict=True)
    except FileNotFoundError:
        raise HandoffValidationError(
            "checkpoint_cli.memory_root_missing",
            "project memory root %r does not exist" % MEMORY_ROOT_RELATIVE,
        ) from None
    except OSError as exc:
        raise HandoffValidationError(
            "checkpoint_cli.memory_root_invalid",
            "project memory root is not usable (%s)" % exc,
        ) from None
    if resolved_memory != memory_root or not resolved_memory.is_dir():
        raise HandoffValidationError(
            "checkpoint_cli.memory_root_invalid",
            "project memory root must be a real directory inside the repository",
        )
    return repo_root, memory_root, resolved_memory


def _request_file(repo_root: Path, argument: str) -> tuple[Path, Any]:
    if type(argument) is not str or argument != REQUEST_RELATIVE:
        raise HandoffValidationError(
            "checkpoint_cli.invalid_request_path",
            "request path must be exactly %r" % REQUEST_RELATIVE,
        )
    workspace_dir = repo_root / ".sxag"
    request_path = repo_root / REQUEST_RELATIVE
    if workspace_dir.is_symlink():
        raise HandoffValidationError(
            "checkpoint_cli.symlink_refused", ".sxag directory must not be a symbolic link"
        )
    if request_path.is_symlink():
        raise HandoffValidationError(
            "checkpoint_cli.symlink_refused", "request file must not be a symbolic link"
        )
    try:
        resolved_workspace = workspace_dir.resolve(strict=True)
    except FileNotFoundError:
        raise HandoffValidationError(
            "checkpoint_cli.request_missing", "request file %r does not exist" % REQUEST_RELATIVE
        ) from None
    except OSError as exc:
        raise HandoffValidationError(
            "checkpoint_cli.request_unreadable", "request directory is not usable (%s)" % exc
        ) from None
    if resolved_workspace != workspace_dir or not resolved_workspace.is_dir():
        raise HandoffValidationError(
            "checkpoint_cli.request_outside_workspace",
            ".sxag must be a real directory inside the workspace",
        )
    try:
        resolved = request_path.resolve(strict=True)
    except FileNotFoundError:
        raise HandoffValidationError(
            "checkpoint_cli.request_missing", "request file %r does not exist" % REQUEST_RELATIVE
        ) from None
    except OSError as exc:
        raise HandoffValidationError(
            "checkpoint_cli.request_unreadable", "request file is not usable (%s)" % exc
        ) from None
    if resolved != request_path or not resolved.is_file():
        raise HandoffValidationError(
            "checkpoint_cli.request_outside_workspace",
            "request file must resolve inside the workspace .sxag directory",
        )
    try:
        size = resolved.stat().st_size
    except OSError as exc:
        raise HandoffValidationError(
            "checkpoint_cli.request_unreadable", "request file stat failed (%s)" % exc
        ) from None
    if size > MAX_REQUEST_BYTES:
        raise HandoffValidationError(
            "checkpoint_cli.request_too_large",
            "request file exceeds %d bytes" % MAX_REQUEST_BYTES,
        )
    try:
        raw = resolved.read_bytes()
    except OSError as exc:
        raise HandoffValidationError(
            "checkpoint_cli.request_unreadable", "request file read failed (%s)" % exc
        ) from None
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        raise HandoffValidationError(
            "checkpoint_cli.invalid_utf8", "request file is not valid UTF-8"
        ) from None
    return resolved, parse_json_strict(text)


def _relative_to_repo(path: Path, repo_root: Path) -> str:
    try:
        return path.resolve(strict=False).relative_to(repo_root).as_posix()
    except ValueError:
        return str(path)


def _report(checkpoint, repo_root: Path, chain_length: int, *, command: str) -> dict:
    return {
        "status": "OK",
        "command": command,
        "verified": True,
        "handoff_id": checkpoint.handoff_id,
        "task": checkpoint.task,
        "stage": checkpoint.stage,
        "base_commit": checkpoint.base_commit,
        "commits": list(checkpoint.commits),
        "supersedes": checkpoint.supersedes,
        "content_sha256": checkpoint.content_sha256,
        "chain_length": chain_length,
        "path": _relative_to_repo(checkpoint.path, repo_root),
        "resume_brief": resume_brief(checkpoint),
    }


def write_from_request(request_path: str) -> dict:
    repo_root, memory_root, _ = _workspace_paths()
    request_file, payload = _request_file(repo_root, request_path)
    request = validate_request(payload)
    write_checkpoint(
        project_id=request["project_id"],
        task=request["task"],
        stage=request["stage"],
        objective=request["objective"],
        work_state=request["work_state"],
        next_action=request["next_action"],
        sender=request["sender"],
        recipient=request["recipient"],
        session_id=request["session_id"],
        progress=request["progress"],
        tests=request["tests"],
        files=request["files"],
        commits=request["commits"],
        proofs=request["proofs"],
        risks=request["risks"],
        local_changes=request["local_changes"],
        preservation=request["preservation"],
        state=request["state"],
        supersedes=request["supersedes"],
        memory_root=memory_root,
        repo_root=repo_root,
    )
    checkpoint = latest_checkpoint(
        request["task"],
        project_id=request["project_id"],
        memory_root=memory_root,
        repo_root=repo_root,
    )
    if checkpoint is None:
        raise HandoffValidationError(
            "checkpoint_cli.write_not_visible",
            "checkpoint was written but cannot be read back as latest",
        )
    chain = list_checkpoints(
        request["task"],
        project_id=request["project_id"],
        memory_root=memory_root,
        repo_root=repo_root,
    )
    return _report(checkpoint, repo_root, len(chain), command="write")


def _verify_matches(checkpoint, request: dict[str, Any]) -> None:
    expected_values = (
        ("stage", checkpoint.stage, request["stage"]),
        ("objective", checkpoint.objective, request["objective"]),
        ("work_state", checkpoint.work_state, request["work_state"]),
        ("next_action", checkpoint.next_action, request["next_action"]),
        ("sender", checkpoint.sender, request["sender"]),
        ("recipient", checkpoint.recipient, request["recipient"]),
        ("session_id", checkpoint.session_id, request["session_id"]),
        ("progress", list(checkpoint.progress), request["progress"]),
        ("tests", [list(item) for item in checkpoint.tests], [list(item) for item in request["tests"]]),
        ("files", list(checkpoint.files), request["files"]),
        ("proofs", list(checkpoint.proofs), request["proofs"]),
        ("risks", list(checkpoint.risks), request["risks"]),
        ("local_changes", checkpoint.local_changes, request["local_changes"]),
        ("preservation", checkpoint.preservation, request["preservation"]),
        ("state", checkpoint.handoff.state, request["state"]),
    )
    for field, observed, expected in expected_values:
        if observed != expected:
            raise HandoffValidationError(
                "checkpoint_cli.verify_mismatch",
                "latest checkpoint field %r does not match the request" % field,
            )
    if request["commits"]:
        if list(checkpoint.commits) != request["commits"]:
            raise HandoffValidationError(
                "checkpoint_cli.verify_mismatch",
                "latest checkpoint commits do not match the request",
            )
    elif "Commits: " in checkpoint.handoff.status_summary:
        raise HandoffValidationError(
            "checkpoint_cli.verify_mismatch",
            "request declares no commits but latest checkpoint declares commits",
        )
    if request["supersedes"] is None:
        if request["stage"] == "START" and checkpoint.supersedes is not None:
            raise HandoffValidationError(
                "checkpoint_cli.verify_mismatch",
                "START checkpoint must not supersede another checkpoint",
            )
        if request["stage"] != "START" and checkpoint.supersedes is None:
            raise HandoffValidationError(
                "checkpoint_cli.verify_mismatch",
                "non-START checkpoint must supersede the previous checkpoint",
            )
    elif checkpoint.supersedes != request["supersedes"]:
        raise HandoffValidationError(
            "checkpoint_cli.verify_mismatch",
            "latest checkpoint supersedes field does not match the request",
        )


def verify_from_request(request_path: str) -> dict:
    repo_root, memory_root, _ = _workspace_paths()
    _, payload = _request_file(repo_root, request_path)
    request = validate_request(payload)
    chain = list_checkpoints(
        request["task"],
        project_id=request["project_id"],
        memory_root=memory_root,
        repo_root=repo_root,
    )
    if not chain:
        raise HandoffValidationError(
            "checkpoint_cli.verify_missing",
            "no checkpoint exists for the requested task",
        )
    checkpoint = latest_checkpoint(
        request["task"],
        project_id=request["project_id"],
        memory_root=memory_root,
        repo_root=repo_root,
    )
    if checkpoint is None or checkpoint.handoff_id != chain[-1].handoff_id:
        raise HandoffValidationError(
            "checkpoint_cli.verify_inconsistent",
            "latest checkpoint is not the head of the validated chain",
        )
    _verify_matches(checkpoint, request)
    return _report(checkpoint, repo_root, len(chain), command="verify")


def _print(payload: dict) -> None:
    print(json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="SXAG Shared Memory checkpoints depuis une session OpenCode"
    )
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("write", "verify"):
        sub.add_parser(name).add_argument("request")
    args = parser.parse_args(argv)
    try:
        if args.command == "write":
            result = write_from_request(args.request)
        else:
            result = verify_from_request(args.request)
    except (HandoffError, OSError) as exc:
        print(
            json.dumps(
                {
                    "status": "ERROR",
                    "command": args.command,
                    "error": str(exc),
                },
                ensure_ascii=False,
                sort_keys=True,
            ),
            file=sys.stderr,
        )
        return 1
    _print(result)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
