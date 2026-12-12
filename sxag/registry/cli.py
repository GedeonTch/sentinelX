#!/usr/bin/env python3
"""sxag/registry/cli.py — Lot 3 : interface de verification et d'ecriture explicite.

Aucune commande n'ecrit sans argument explicite. `init`, `commit`, `abort`,
`recovery-commit` et `rebuild` sont des ecritures Registry soumises a D2/D9.
`verify`, `inspect` et `d2-check` sont en lecture seule. Les commandes d'ecriture
transactionnelle exigent `--assignment` : l'attribution des cinq roles est
verifiee avant toute ecriture (C8 §8.4).

Codes de sortie : 0 = conforme, 2 = BLOCKED.

Les donnees runtime vivent hors de l'arbre suivi (`runtime.py`) : le code reste
sous `sxag/registry/`, les donnees sous `~/.local/share/sxag` par defaut.

Usage :
    python -m sxag.registry.cli runtime-path [--runtime-root P]
    python -m sxag.registry.cli d2-check --root sxag/registry [--backup-ref R]
    python -m sxag.registry.cli inspect [--runtime-root P]
    python -m sxag.registry.cli verify  [--runtime-root P]
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import runtime
from .canonical import BlockedError, parse_json_strict
from .confinement import d2_preconditions
from .registry import DEFAULT_JOURNAL_ID, Registry


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


def _load_json(path: str) -> object:
    return parse_json_strict(Path(path).read_bytes())


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="sxag-registry", description="SXAG Registry tool")
    parser.add_argument("command", choices=(
        "d2-check", "inspect", "verify", "init", "commit", "abort",
        "recovery-commit", "rebuild", "runtime-path",
    ))
    parser.add_argument("--root", default=None)
    parser.add_argument("--runtime-root", default=None)
    parser.add_argument("--journal-id", default=DEFAULT_JOURNAL_ID)
    parser.add_argument("--backup-ref", default=None)
    parser.add_argument("--authorization-ref", default=None)
    parser.add_argument("--tx-id", default=None)
    parser.add_argument("--actor", default=None)
    parser.add_argument("--role", default=None)
    parser.add_argument("--occurred-at", default=None)
    parser.add_argument("--reviewer", default=None)
    parser.add_argument("--reason", default=None)
    parser.add_argument("--operations", default=None)
    parser.add_argument("--assignment", default=None)
    args = parser.parse_args(argv)

    root = Path(args.root).resolve() if args.root else _repo_root() / "sxag" / "registry"
    runtime_root = Path(args.runtime_root).expanduser() if args.runtime_root else None
    try:
        if args.command == "runtime-path":
            paths = runtime.runtime_paths(root=runtime_root)
            print(json.dumps(paths.as_report(), indent=2))
            return 0
        if args.command == "d2-check":
            print(
                json.dumps(
                    d2_preconditions(
                        root, backup_ref=args.backup_ref, runtime_root=runtime_root
                    ),
                    indent=2,
                )
            )
            return 0
        registry = Registry(runtime_root, journal_id=args.journal_id)
        if args.command == "inspect":
            report = registry.inspect()
            print(json.dumps(report, indent=2))
            return 0 if report["status"] == "OK" else 2
        if args.command == "verify":
            print(json.dumps(registry.verify(), indent=2))
            return 0
        if args.command == "init":
            print(json.dumps(registry.initialize(), indent=2))
            return 0
        if args.command == "commit":
            for name, value in (
                ("--tx-id", args.tx_id),
                ("--actor", args.actor),
                ("--role", args.role),
                ("--occurred-at", args.occurred_at),
                ("--operations", args.operations),
                ("--assignment", args.assignment),
            ):
                if not value:
                    raise BlockedError("%s obligatoire pour commit" % name)
            assignment = _load_json(args.assignment)
            report = registry.commit(
                _load_json(args.operations),
                tx_id=args.tx_id,
                actor_ref=args.actor,
                declared_role=args.role,
                occurred_at=args.occurred_at,
                assignment=assignment,
            )
            print(json.dumps(report, indent=2))
            return 0
        if args.command == "abort":
            for name, value in (
                ("--authorization-ref", args.authorization_ref),
                ("--reason", args.reason),
                ("--actor", args.actor),
                ("--occurred-at", args.occurred_at),
                ("--assignment", args.assignment),
            ):
                if not value:
                    raise BlockedError("%s obligatoire pour abort" % name)
            print(json.dumps(registry.abort_pending(
                authorization_ref=args.authorization_ref,
                reason=args.reason,
                actor_ref=args.actor,
                occurred_at=args.occurred_at,
                assignment=_load_json(args.assignment),
            ), indent=2))
            return 0
        if args.command == "recovery-commit":
            for name, value in (
                ("--authorization-ref", args.authorization_ref),
                ("--reviewer", args.reviewer),
                ("--actor", args.actor),
                ("--occurred-at", args.occurred_at),
                ("--assignment", args.assignment),
            ):
                if not value:
                    raise BlockedError("%s obligatoire pour recovery-commit" % name)
            print(json.dumps(registry.recovery_commit_pending(
                authorization_ref=args.authorization_ref,
                reviewer_ref=args.reviewer,
                actor_ref=args.actor,
                occurred_at=args.occurred_at,
                assignment=_load_json(args.assignment),
            ), indent=2))
            return 0
        if args.command == "rebuild":
            if not args.authorization_ref:
                raise BlockedError("--authorization-ref obligatoire pour rebuild")
            print(json.dumps(registry.rebuild_catalog(
                authorization_ref=args.authorization_ref,
            ), indent=2))
            return 0
        return 2
    except BlockedError as exc:
        print("BLOCKED: %s" % exc, file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
