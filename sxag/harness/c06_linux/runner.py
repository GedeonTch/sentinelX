#!/usr/bin/env python3
"""sxag/harness/c06_linux/runner.py — CLI du sous-paquet Lot 4B (C06 Linux).

Commandes :

- `preflight` : préconditions de la méthode C8 §7.4 en lecture seule —
  exécutable SANS root (les vérifications exigeant les privilèges, à commencer
  par l'identité root, sont réservées à l'installateur : `sudo python3 -m
  sxag.harness.c06_linux.installer --check`) ;
- `verify-bundle --evidence-dir DIR` : revérifie un bundle de preuves Lot 4B
  (digests sha256 du manifeste, schémas stricts de la preuve et du verdict) ;
- `bridge --proof FILE` : convertit une preuve vérifiée en ligne de contrôle
  RunResult (schéma du harnais Lot 4A).

Python 3.11+.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from .bridge import control_row_from_proof
from .installer import default_repo, preflight_checks
from .proof import ProofError, validate_proof_document, validate_verdict_document


def cmd_preflight(args) -> int:
    repo = Path(args.repo) if args.repo else default_repo()
    results = preflight_checks(repo)
    failed = [item for item in results if not item["ok"]]
    root = os.geteuid() == 0
    print(json.dumps({
        "repo": str(repo),
        "check": "ok" if not failed else "échec",
        "mode": "root" if root else "non-root",
        "note": "preflight en lecture seule, exécutable sans root ; les "
                "vérifications exigeant les privilèges (identité euid, écritures) "
                "sont exécutées par l'installateur : sudo python3 -m "
                "sxag.harness.c06_linux.installer --check",
        "root_commands": {
            "install": "sudo python3 -m sxag.harness.c06_linux.installer",
            "run": "sudo /usr/local/sbin/sxag-c06-run",
            "uninstall": "sudo python3 -m sxag.harness.c06_linux.installer --uninstall",
        },
        "failed": failed,
        "results": results,
    }, indent=2, ensure_ascii=False))
    return 0 if not failed else 3


def cmd_verify_bundle(args) -> int:
    import hashlib

    evidence_dir = Path(args.evidence_dir)
    errors = []
    if not evidence_dir.is_dir():
        print(json.dumps({"verify": "échec", "errors": ["répertoire absent: %s" % evidence_dir]}))
        return 3

    proof_path = evidence_dir / "c06-linux-proof.json"
    verdict_path = evidence_dir / "verdict.json"
    manifest_path = evidence_dir / "manifest.json"
    proof_doc = None
    try:
        with open(proof_path, "r", encoding="utf-8") as handle:
            proof_doc = json.load(handle)
        validate_proof_document(proof_doc)
    except (OSError, ValueError, ProofError) as exc:
        errors.append("preuve: %s" % exc)
    try:
        with open(verdict_path, "r", encoding="utf-8") as handle:
            verdict_doc = json.load(handle)
        validate_verdict_document(verdict_doc)
        if proof_doc is not None and verdict_doc["verdict"] != proof_doc["verdict"]:
            errors.append("verdict.json et la preuve divergent")
    except (OSError, ValueError, ProofError) as exc:
        errors.append("verdict: %s" % exc)

    manifest_files = {}
    try:
        with open(manifest_path, "r", encoding="utf-8") as handle:
            manifest_files = json.load(handle)["files"]
    except (OSError, ValueError, KeyError) as exc:
        errors.append("manifeste: %s" % exc)
    checked = 0
    for relative, expected in sorted(manifest_files.items()):
        path = evidence_dir / relative
        if not path.is_file():
            errors.append("fichier manquant: %s" % relative)
            continue
        actual = hashlib.sha256(path.read_bytes()).hexdigest()
        checked += 1
        if actual != expected:
            errors.append("digest divergent: %s" % relative)

    result = {
        "verify": "ok" if not errors else "échec",
        "evidence_dir": str(evidence_dir),
        "run_id": proof_doc["run_id"] if proof_doc else None,
        "verdict": proof_doc["verdict"] if proof_doc else None,
        "files_checked": checked,
        "errors": errors,
    }
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0 if not errors else 3


def cmd_bridge(args) -> int:
    try:
        with open(args.proof, "r", encoding="utf-8") as handle:
            proof_doc = json.load(handle)
        row = control_row_from_proof(proof_doc)
    except (OSError, ValueError, ProofError) as exc:
        print(json.dumps({"bridge": "échec", "error": str(exc)}))
        return 3
    print(json.dumps(row, indent=2, ensure_ascii=False))
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="python3 -m sxag.harness.c06_linux.runner",
                                     description="CLI du validateur C06 Linux (Lot 4B).")
    sub = parser.add_subparsers(dest="command", required=True)

    p_preflight = sub.add_parser("preflight", help="préconditions C8 §7.4 en lecture seule")
    p_preflight.add_argument("--repo", default=None)
    p_preflight.set_defaults(func=cmd_preflight)

    p_verify = sub.add_parser("verify-bundle", help="revérifier un bundle de preuves Lot 4B")
    p_verify.add_argument("--evidence-dir", required=True)
    p_verify.set_defaults(func=cmd_verify_bundle)

    p_bridge = sub.add_parser("bridge", help="preuve Lot 4B → ligne de contrôle RunResult")
    p_bridge.add_argument("--proof", required=True)
    p_bridge.set_defaults(func=cmd_bridge)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())