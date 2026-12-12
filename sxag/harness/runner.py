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
import shutil
import sys
import tempfile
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
    "C09 verifie HOME temporaire, umask 022 et tests cibles ; le venv depend de l'invocation.",
)


def _fixture_refs() -> list:
    refs = [TUPLE_FIXTURE]
    for module in controls.MODULES + refusals.MODULES:
        refs.append(module.FIXTURE)
    return refs


def _run_id(refs: list) -> str:
    import hashlib

    payload = json.dumps({ref: fixture_digest(ref) for ref in sorted(refs)}, sort_keys=True)
    return "run-4a-mock-" + hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


def build_document(repo_root: Path | None = None, date: str | None = None) -> dict:
    """Execute le Harness sans ecrire de preuve. Retourne un dict de sortie."""
    repo = Path(repo_root) if repo_root is not None else Path(__file__).resolve().parents[2]
    refs = _fixture_refs()
    run_id = _run_id(refs)
    evidence_ref = "sxag/evidence/lot-4a/" + run_id
    scoped_prefix = "sxag/evidence/lot-4a/" + run_id

    log_lines = ["run_id=%s" % run_id, "evidence_level=MOCK", "suite_version=4a.1"]
    control_rows = []
    refusal_rows = []
    for module in controls.MODULES:
        row, lines = module.run(scoped_prefix)
        control_rows.append(row)
        log_lines.extend(lines)
    for module in refusals.MODULES:
        row, lines = module.run(scoped_prefix)
        refusal_rows.append(row)
        log_lines.extend(lines)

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
    )
    return {
        "document": doc,
        "log": log_lines,
        "fixtures": refs,
        "tuple_ref": tuple_ref(doc["tuple"]),
        "evidence_dir": repo / "sxag/evidence/lot-4a" / run_id,
    }


def run_and_write(repo_root: Path | None = None, out: Path | None = None) -> dict:
    previous_home = os.environ.get("HOME")
    temporary_home = tempfile.mkdtemp(prefix="sxag-harness-home-")
    previous_umask = os.umask(0o022)
    os.environ["HOME"] = temporary_home
    try:
        result = build_document(repo_root=repo_root)
        directory = result["evidence_dir"]
        if out is not None:
            directory = Path(out)
        write_evidence(directory, result["document"], result["log"], result["fixtures"])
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
