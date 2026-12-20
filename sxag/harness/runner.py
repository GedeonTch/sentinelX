#!/usr/bin/env python3
"""sxag/harness/runner.py — Lot 4A : execute les 18 definitions en MOCK.

Le runner :
1. met `HOME` sur un repertoire temporaire et `umask` a 022 (C09) ;
2. lance pytest cible dans un processus enfant instrumente par
   `sxag.harness.c09_probe`, qui produit une preuve authentifiee observee
   depuis ce processus (nonce HMAC, pids, HOME, umask, venv, tests) ;
3. execute les 12 controles puis les 6 refus sur fixtures ;
4. construit le RunResult, appelle `validate_run_result()` et la validation
   bidirectionnelle des exceptions ;
5. ecrit les preuves dans `sxag/evidence/lot-4a/<run_id>/`, ou dans le
   repertoire donne par `--out`.

Un seul `run_id` est genere par run et propage partout : lancement pytest,
processus enfant, `c09-proof.json`, journal, RunResult et repertoire de
preuve. Le champ `evidence_ref` designe le repertoire reellement ecrit, pas
un chemin suppose. La preuve C09 persistee n'est pas authentifiable par un
tiers (nonce ephemere) : la limite est declaree dans les `limitations`.

Le C11 d'un RunResult cree AVANT sa revue porte `reviewer_ref = NOT
VERIFIED` et reste `BLOCKED` : une revue posterieure se verifie hors du
RunResult (immuabilite) par `verify_review()` (attestation externe).

Code retour CLI (non modifie) : 0 si le RunResult produit couvre les 18
definitions ; 1 sinon, ou si une regle `BlockedError` est levee (aucun
RunResult ecrit dans ce cas). Le champ `return_code` du RunResult est
calcule par la meme regle. Trois choses restent distinctes : le code retour
de pytest cible (preuve C09), le `overall` du RunResult (PARTIAL n'est pas
un echec CLI) et la production des artefacts (echec -> pas de RunResult).

Attribution : `--actor-ref` est obligatoire. Le runner ne peut pas observer
lui-meme l'identite de l'agent qui l'execute ; toute valeur par defaut
serait une attribution inventee (IC-G1).

Aucun reseau, aucun daemon, aucune activation. `evidence_level = MOCK`.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import secrets
import shlex
import shutil
import subprocess
import sys
import tempfile
import uuid
from pathlib import Path

from ..registry.canonical import BlockedError, parse_json_strict
from . import controls, refusals
from .c09_probe import HARNESS_PID_ENV, NONCE_ENV, PROOF_ENV, RUN_ID_ENV
from .controls.c09_isolation import TARGETED_TESTS, pytest_command
from .controls.c11_roles import verify_review
from .result import (
    ACTOR_REF,
    CONTROL_IDS,
    FIXTURES_ROOT,
    REFUSAL_IDS,
    SUITE_VERSION,
    UNVERIFIED,
    build_run_result,
    fixture_digest,
    load_fixture,
    tuple_ref,
    write_evidence,
)

TUPLE_FIXTURE = "tuples/fixture_tuple_mock_t1.json"
PROOF_FILE_NAME = "c09-proof.json"
DEFAULT_EVIDENCE_DIR = "sxag/evidence/lot-4a"
# R2 : la preuve C09 persistee n'est pas authentifiable par un tiers. Le nonce
# de son HMAC est ephemere et detruit avec le lancement ; le persister pour
# lever cette limite serait une faiblesse, pas une correction.
C09_PROOF_LIMITATION = (
    "C09 : la preuve persistee c09-proof.json ne peut pas etre authentifiee "
    "independamment par un tiers, car le nonce de son HMAC est ephemere, "
    "propre au lancement, et n'est pas conserve."
)
LIMITATIONS = (
    "[MOCK] Toutes les preuves sont MOCK/FIXTURE, jamais FUNCTIONAL.",
    "[NOT RUN] Aucune activation, aucun runtime OpenCode reel.",
    "C06 reste BLOCKED jusqu'a la validation Linux reelle (C8 §7.4).",
    "C09 : PASS seulement sur preuve HMAC liee au lancement pytest de ce run "
    "(nonce, pids, HOME, umask, venv, tests cibles observes dans l'enfant).",
    C09_PROOF_LIMITATION,
    "C11 : aucune revue independante liee a ce RunResult ; reviewer_ref = "
    "NOT VERIFIED. Une revue posterieure se verifie hors du RunResult "
    "(immuabilite), par attestation externe.",
)


def default_evidence_dir(repo: Path, run_id: str) -> Path:
    """Repertoire de preuve par defaut d'un run, a l'interieur du depot."""
    return Path(repo) / DEFAULT_EVIDENCE_DIR / run_id


def evidence_ref_for(repo: Path, directory: Path) -> str:
    """Reference de preuve : le repertoire reellement ecrit (R4).

    Relative au depot quand le repertoire en est issu, chemin POSIX absolu
    sinon. Une reference qui ne designe pas l'emplacement reel n'est pas une
    preuve resolvable (IC-T6).
    """
    resolved = Path(directory).resolve()
    try:
        return resolved.relative_to(Path(repo).resolve()).as_posix()
    except ValueError:
        return resolved.as_posix()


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


def launch_targeted_pytest(repo: Path, run_id: str, home: str) -> dict:
    """Lance pytest cible et collecte la preuve produite dans l'enfant.

    Le nonce n'existe que dans l'environnement de l'enfant et la memoire du
    launcher ; il n'est ni journalise ni ecrit dans les preuves du run. Il
    est retourne a l'appelant pour construire le contexte de lancement que
    `c09_isolation.evaluate()` exigera.
    """
    nonce = secrets.token_hex(32)
    proof_dir = tempfile.mkdtemp(prefix="sxag-c09-proof-")
    proof_path = Path(proof_dir) / PROOF_FILE_NAME
    command = pytest_command(sys.executable)
    env = os.environ.copy()
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env[NONCE_ENV] = nonce
    env[RUN_ID_ENV] = run_id
    env[HARNESS_PID_ENV] = str(os.getpid())
    env[PROOF_ENV] = str(proof_path)
    try:
        completed = subprocess.Popen(
            command,
            cwd=str(repo),
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
        )
        output, _ = completed.communicate()
        returncode = completed.returncode
        child_pid = completed.pid
        proof = None
        proof_error = None
        try:
            envelope = parse_json_strict(proof_path.read_bytes())
        except FileNotFoundError:
            proof_error = "preuve absente : l'enfant n'a rien ecrit"
        except BlockedError as exc:
            proof_error = "preuve illisible : %s" % exc
        else:
            if isinstance(envelope, dict) and set(envelope) == {"payload", "mac"}:
                proof = envelope
            else:
                proof_error = "enveloppe de preuve mal formee"
        return {
            "command": command,
            "returncode": returncode,
            "output": output,
            "child_pid": child_pid,
            "proof": proof,
            "proof_error": proof_error,
            "nonce": nonce,
        }
    finally:
        shutil.rmtree(proof_dir, ignore_errors=True)


def build_document(
    repo_root: Path | None = None,
    date: str | None = None,
    *,
    run_id: str | None = None,
    evidence_dir: Path | None = None,
    pytest_result: dict | None = None,
    venv_active: bool | None = None,
    launch: dict | None = None,
    actor_ref: str = ACTOR_REF,
    role_trace: dict | None = None,
    evidence_root: Path | None = None,
    command: str | None = None,
) -> dict:
    """Execute le Harness sans ecrire de preuve. Retourne un dict de sortie.

    `run_id` : identifiant unique du run, genere une seule fois par l'appelant
    (`run_and_write`) et propage au lancement pytest, a la preuve C09, au
    journal, au RunResult et au repertoire de preuve (R1). S'il est absent, il
    est genere ici.
    `evidence_dir` : repertoire reellement ecrit ; `evidence_ref` en derive
    (R4). Par defaut : `sxag/evidence/lot-4a/<run_id>` dans le depot.
    """
    repo = Path(repo_root) if repo_root is not None else Path(__file__).resolve().parents[2]
    refs = _fixture_refs()
    run_identifier = run_id if isinstance(run_id, str) and run_id.strip() else _run_id()
    directory = (
        Path(evidence_dir)
        if evidence_dir is not None
        else default_evidence_dir(repo, run_identifier)
    )
    evidence_ref = evidence_ref_for(repo, directory)
    scoped_prefix = evidence_ref

    log_lines = ["run_id=%s" % run_identifier, "evidence_level=MOCK", "suite_version=4a.1"]
    trace = role_trace if isinstance(role_trace, dict) else {
        "actor_ref": actor_ref,
        "manifest_author_ref": UNVERIFIED,
        "report_preparer_ref": UNVERIFIED,
        "reviewer_ref": UNVERIFIED,
        "owner_ref": UNVERIFIED,
        "declared_overlaps": [],
        "review_ref": None,
        "review_date": None,
    }
    if trace.get("actor_ref") not in (None, actor_ref):
        raise BlockedError(
            "trace de roles contredite par l'acteur declare : %s != %s"
            % (trace.get("actor_ref"), actor_ref)
        )
    tuple_doc = load_fixture(TUPLE_FIXTURE)
    # Identite du RunResult en construction : c'est elle que C11 compare a la
    # trace, jamais un None. Le document complet est re-verifie apres build.
    document_identity = {
        "run_id": run_identifier,
        "actor_ref": actor_ref,
        "reviewer_ref": UNVERIFIED,
        "tuple": tuple_doc,
        "date": date or dt.date.today().isoformat(),
        "suite_version": SUITE_VERSION,
        "evidence_level": "MOCK",
    }
    control_rows = []
    refusal_rows = []
    for module in controls.MODULES:
        if module.ID == "C09":
            row, lines = module.run(
                scoped_prefix,
                pytest_result=pytest_result,
                venv_active=venv_active,
                launch=launch,
            )
        elif module.ID == "C11":
            row, lines = module.run(
                scoped_prefix,
                role_trace=trace,
                document=document_identity,
                evidence_root=evidence_root,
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
        trace.get("reviewer_ref", UNVERIFIED)
        if c11_row["result"] == "PASS"
        else UNVERIFIED
    )
    for row in control_rows + refusal_rows:
        row["reviewer"] = verified_reviewer

    # Chaque reference pointe vers le fichier de preuve reellement ecrit.
    for row in control_rows + refusal_rows:
        row["evidence_ref"] = evidence_ref + "/run-result.json#" + row["id"]

    declared_command = command or "python3 -m sxag.harness.runner"
    doc = build_run_result(
        control_rows=control_rows,
        refusal_rows=refusal_rows,
        tuple_doc=tuple_doc,
        capacity="adapter.render:opencode",
        command=declared_command,
        evidence_ref=evidence_ref,
        limitations=list(LIMITATIONS),
        propagation_state="NONE",
        run_id=run_identifier,
        date=document_identity["date"],
        actor_ref=actor_ref,
        reviewer_ref=verified_reviewer,
        return_code=_exit_code(control_rows, refusal_rows),
        evidence_root=evidence_root if evidence_root is not None else FIXTURES_ROOT,
        operational=True,
    )
    if (
        doc["run_id"] != document_identity["run_id"]
        or doc["actor_ref"] != document_identity["actor_ref"]
        or doc["reviewer_ref"] != document_identity["reviewer_ref"]
        or tuple_ref(doc["tuple"]) != tuple_ref(document_identity["tuple"])
    ):
        raise BlockedError("incoherence entre le RunResult produit et son identite declaree")
    return {
        "document": doc,
        "log": log_lines,
        "fixtures": refs,
        "role_trace": trace,
        "tuple_ref": tuple_ref(doc["tuple"]),
        "evidence_dir": directory,
    }


def _exit_code(control_rows: list, refusal_rows: list) -> int:
    """Regle CLI : 0 si le document couvre les 18 definitions, 1 sinon."""
    present = {row["id"] for row in control_rows} | {row["id"] for row in refusal_rows}
    return 0 if set(CONTROL_IDS) | set(REFUSAL_IDS) <= present else 1


def run_and_write(
    repo_root: Path | None = None,
    out: Path | None = None,
    *,
    actor_ref: str,
    role_trace: dict | None = None,
    evidence_root: Path | None = None,
    command: str | None = None,
) -> dict:
    previous_home = os.environ.get("HOME")
    temporary_home = tempfile.mkdtemp(prefix="sxag-harness-home-")
    previous_umask = os.umask(0o022)
    os.environ["HOME"] = temporary_home
    try:
        repo = Path(repo_root) if repo_root is not None else Path(__file__).resolve().parents[2]
        # R1 : un seul identifiant, genere ici et propage au lancement, a la
        # preuve C09, au journal, au RunResult et au repertoire de preuve.
        run_id = _run_id()
        directory = (
            Path(out) if out is not None else default_evidence_dir(repo, run_id)
        )
        pytest_result = launch_targeted_pytest(repo, run_id, temporary_home)
        launch = {
            "run_id": run_id,
            "nonce": pytest_result["nonce"],
            "launcher_pid": os.getpid(),
            "executable": sys.executable,
            "prefix": sys.prefix,
            "home": temporary_home,
            "cwd": str(repo),
        }
        result = build_document(
            repo_root=repo,
            run_id=run_id,
            evidence_dir=directory,
            pytest_result=pytest_result,
            venv_active=sys.prefix != sys.base_prefix,
            launch=launch,
            actor_ref=actor_ref,
            role_trace=role_trace,
            evidence_root=evidence_root,
            command=command,
        )
        # R4 : le RunResult et l'ecriture designent le meme repertoire.
        write_evidence(
            directory,
            result["document"],
            result["log"],
            result["fixtures"],
            role_trace=result["role_trace"],
            c09_proof=pytest_result.get("proof"),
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
    parser.add_argument(
        "--actor-ref",
        default=None,
        help="identite de l'acteur qui execute ce run (champ acteur du RunResult ;"
        " requis pour executer un run, pas pour --verify-review)",
    )
    parser.add_argument(
        "--role-trace",
        default=None,
        help="fichier JSON de la trace de roles reelle (cinq roles)",
    )
    parser.add_argument(
        "--evidence-root",
        default=None,
        help="espace de preuve operationnel pour la resolution des revues",
    )
    parser.add_argument(
        "--verify-review",
        default=None,
        metavar="EVIDENCE_DIR",
        help="verifie une attestation de revue contre le RunResult immuable de ce repertoire",
    )
    args = parser.parse_args(argv)
    if args.verify_review is not None:
        return _verify_review_command(args)
    if not args.actor_ref or not args.actor_ref.strip():
        print(
            "BLOCKED: --actor-ref requis : l'acteur du run n'est pas observable"
            " par le code (IC-G1, aucune attribution inventee)",
            file=sys.stderr,
        )
        return 1
    role_trace = None
    if args.role_trace is not None:
        try:
            role_trace = json.loads(Path(args.role_trace).read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            print("BLOCKED: trace de roles illisible : %s" % exc, file=sys.stderr)
            return 1
        if not isinstance(role_trace, dict):
            print("BLOCKED: trace de roles non objet", file=sys.stderr)
            return 1
    evidence_root = Path(args.evidence_root) if args.evidence_root else None
    arguments = list(sys.argv[1:] if argv is None else argv)
    command = shlex.join([sys.executable, "-m", "sxag.harness.runner", *arguments])
    try:
        result = run_and_write(
            repo_root=Path(args.repo) if args.repo else None,
            out=Path(args.out) if args.out else None,
            actor_ref=args.actor_ref,
            role_trace=role_trace,
            evidence_root=evidence_root,
            command=command,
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


def _verify_review_command(args: argparse.Namespace) -> int:
    role_trace = None
    if args.role_trace is None:
        print("BLOCKED: --role-trace requis pour --verify-review", file=sys.stderr)
        return 1
    try:
        role_trace = json.loads(Path(args.role_trace).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print("BLOCKED: trace de roles illisible : %s" % exc, file=sys.stderr)
        return 1
    if not isinstance(role_trace, dict):
        print("BLOCKED: trace de roles non objet", file=sys.stderr)
        return 1
    if args.evidence_root is None:
        print("BLOCKED: --evidence-root requis pour --verify-review", file=sys.stderr)
        return 1
    report = verify_review(
        Path(args.verify_review),
        role_trace,
        Path(args.evidence_root),
    )
    print(json.dumps(report, indent=2, sort_keys=True, ensure_ascii=True))
    return 0 if report.get("result") == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
