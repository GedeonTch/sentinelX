#!/usr/bin/env python3
"""sxag/harness/runner.py — Lot 4A : execute les 18 definitions en MOCK.

Le runner :
1. met `HOME` sur un repertoire temporaire et `umask` a 022 (C09) ;
2. execute les 12 controles puis les 6 refus sur fixtures ;
3. construit le RunResult, appelle `validate_run_result()` et la validation
   bidirectionnelle des exceptions ;
4. ecrit les preuves dans `sxag/evidence/lot-4a/<run_id>/`.

Aucun reseau, aucun daemon, aucune activation. `evidence_level = MOCK`.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import subprocess
import shutil
import sys
import tempfile
import uuid
from pathlib import Path

from ..registry.canonical import BlockedError
from . import controls, refusals
from .result import (
    CONTROL_IDS,
    FIXTURES_ROOT,
    REFUSAL_IDS,
    build_run_result,
    fixture_digest,
    load_fixture,
    tuple_ref,
    write_evidence,
)

TUPLE_FIXTURE = "tuples/fixture_tuple_mock_t1.json"
LIMITATIONS = (
    "[MOCK] Toutes les preuves sont MOCK/FIXTURE, jamais FUNCTIONAL.",
    "[NOT RUN] Aucune activation, aucun runtime OpenCode reel.",
    "C06 reste BLOCKED jusqu'a la validation Linux reelle (C8 §7.4).",
    "C09 enregistre HOME temporaire, umask 022, virtualenv actif et pytest cible du meme run.",
)
TARGETED_TESTS = (
    "tests/test_sxag_harness_controls.py",
    "tests/test_sxag_harness_c09.py",
    "tests/test_sxag_harness_refusals.py",
    "tests/test_sxag_harness_runresult.py",
    "tests/test_sxag_registry_catalog.py",
    "tests/test_sxag_registry_governance.py",
)


def _fixture_refs() -> list:
    refs = [
        TUPLE_FIXTURE,
        "exceptions/c03-proof.json",
        "exceptions/c03-review.json",
        "exceptions/c03-owner-approved.json",
    ]
    for module in controls.MODULES + refusals.MODULES:
        refs.append(module.FIXTURE)
    index = 0
    while index < len(refs):
        fixture = load_fixture(refs[index])
        for value in _string_values(fixture):
            if not value.endswith(".json") or value in refs:
                continue
            candidate = FIXTURES_ROOT / value
            if candidate.is_file():
                refs.append(value)
        index += 1
    return refs


def _string_values(value):
    if isinstance(value, dict):
        for nested in value.values():
            yield from _string_values(nested)
    elif isinstance(value, list):
        for nested in value:
            yield from _string_values(nested)
    elif isinstance(value, str):
        yield value


def _run_id() -> str:
    return str(uuid.uuid4())


def build_document(
    repo_root: Path | None = None,
    date: str | None = None,
    *,
    pytest_result: dict | None = None,
    venv_active: bool | None = None,
    role_trace: dict | None = None,
) -> dict:
    """Execute le Harness sans ecrire de preuve. Retourne un dict de sortie."""
    repo = Path(repo_root) if repo_root is not None else Path(__file__).resolve().parents[2]
    refs = _fixture_refs()
    run_id = _run_id()
    evidence_ref = "sxag/evidence/lot-4a/" + run_id
    scoped_prefix = "sxag/evidence/lot-4a/" + run_id

    log_lines = ["run_id=%s" % run_id, "evidence_level=MOCK", "suite_version=4a.1"]
    active_role_trace = role_trace or load_fixture("controls/c11_roles.json")["current_role_trace"]
    control_rows = []
    refusal_rows = []
    for module in controls.MODULES:
        if module.ID == "C09":
            row, lines = module.run(
                scoped_prefix,
                pytest_result=pytest_result,
                venv_active=venv_active,
            )
        elif module.ID == "C11":
            row, lines = module.run(
                scoped_prefix,
                role_trace=active_role_trace,
            )
        else:
            row, lines = module.run(scoped_prefix)
        control_rows.append(row)
        log_lines.extend(lines)
    for module in refusals.MODULES:
        row, lines = module.run(scoped_prefix)
        refusal_rows.append(row)
        log_lines.extend(lines)

    c11_row = next(row for row in control_rows if row["id"] == "C11")
    verified_reviewer = (
        active_role_trace.get("reviewer_ref", "NOT VERIFIED")
        if c11_row["result"] == "PASS"
        else "NOT VERIFIED"
    )
    for row in control_rows + refusal_rows:
        row["reviewer"] = verified_reviewer

    # Chaque reference pointe vers le fichier de preuve reellement ecrit.
    for row in control_rows + refusal_rows:
        row["evidence_ref"] = evidence_ref + "/run-result.json#" + row["id"]

    doc = build_run_result(
        control_rows=control_rows,
        refusal_rows=refusal_rows,
        tuple_doc=load_fixture(TUPLE_FIXTURE),
        capacity="adapter.render:opencode",
        command="python3 -m sxag.harness.runner --repo %s" % repo,
        evidence_ref=evidence_ref,
        limitations=list(LIMITATIONS),
        propagation_state="NONE",
        run_id=run_id,
        date=date or dt.date.today().isoformat(),
        reviewer_ref=verified_reviewer,
    )
    return {
        "document": doc,
        "log": log_lines,
        "fixtures": refs,
        "role_trace": active_role_trace,
        "tuple_ref": tuple_ref(doc["tuple"]),
        "evidence_dir": repo / "sxag/evidence/lot-4a" / run_id,
    }


def run_and_write(repo_root: Path | None = None, out: Path | None = None) -> dict:
    previous_home = os.environ.get("HOME")
    temporary_home = tempfile.mkdtemp(prefix="sxag-harness-home-")
    previous_umask = os.umask(0o022)
    os.environ["HOME"] = temporary_home
    try:
        repo = Path(repo_root) if repo_root is not None else Path(__file__).resolve().parents[2]
        command = [
            sys.executable,
            "-m",
            "pytest",
            "-p",
            "no:cacheprovider",
            "-q",
            *TARGETED_TESTS,
        ]
        env = os.environ.copy()
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        completed = subprocess.run(
            command,
            cwd=repo,
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            check=False,
        )
        pytest_result = {
            "command": " ".join(command),
            "returncode": completed.returncode,
            "output": completed.stdout,
            "home": os.environ["HOME"],
            "umask": os.umask(0o022),
            "virtualenv_active": sys.prefix != sys.base_prefix,
        }
        os.umask(0o022)
        result = build_document(
            repo_root=repo,
            pytest_result=pytest_result,
            venv_active=sys.prefix != sys.base_prefix,
        )
        directory = result["evidence_dir"]
        if out is not None:
            directory = Path(out)
        write_evidence(
            directory,
            result["document"],
            result["log"],
            result["fixtures"],
            role_trace=result["role_trace"],
        )
        result["written_to"] = str(directory)
        return result
    finally:
        os.umask(previous_umask)
        if previous_home is None:
            os.environ.pop("HOME", None)
        else:
            os.environ["HOME"] = previous_home
        shutil.rmtree(temporary_home, ignore_errors=True)


def main(argv: list | None = None) -> int:
    parser = argparse.ArgumentParser(description="SXAG Lot 4A Harness (MOCK)")
    parser.add_argument("--repo", default=None, help="racine du depot")
    parser.add_argument("--out", default=None, help="repertoire de preuve alternatif")
    args = parser.parse_args(argv)
    try:
        result = run_and_write(
            repo_root=Path(args.repo) if args.repo else None,
            out=Path(args.out) if args.out else None,
        )
    except BlockedError as exc:
        print("BLOCKED: %s" % exc, file=sys.stderr)
        return 1
    doc = result["document"]
    summary = {
        "run_id": doc["run_id"],
        "evidence_level": doc["evidence_level"],
        "overall": doc["overall"],
        "controls": {row["id"]: row["result"] for row in doc["controls"]},
        "refusals": {row["id"]: row["control_result"] for row in doc["refusals"]},
        "written_to": result["written_to"],
    }
    print(json.dumps(summary, indent=2, sort_keys=True))
    missing = [cid for cid in CONTROL_IDS if cid not in summary["controls"]]
    missing += [rid for rid in REFUSAL_IDS if rid not in summary["refusals"]]
    return 0 if not missing else 1


if __name__ == "__main__":
    raise SystemExit(main())
