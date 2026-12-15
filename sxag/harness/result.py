#!/usr/bin/env python3
"""sxag/harness/result.py — Lot 4A : collecte, validation, RunResult MOCK.

Le Harness n'implemente pas le schema RunResult : il appelle
`sxag.registry.runresult.validate_run_result()`. Il ajoute seulement les
regles semantiques que le schema strict ne porte pas : validation
bidirectionnelle des exceptions `N/A`, interdiction d'exception sur C09 et
coherence des trois champs d'un refus (C8 §7.2, R8 Annexe C).

Aucun mapping de noms : les membres de `na_exceptions` sont ceux de C8 §7 /
R8 Annexe D (`control_id`, `tuple_ref`, `proof_ref`, `review_decision`,
`owner_approval_ref`).

Aucune dependance hors bibliotheque standard. Python 3.11+.
"""

from __future__ import annotations

import hashlib
import json
from datetime import date, datetime
from pathlib import Path

from ..registry.canonical import BlockedError, canonical_json, sha256_hex
from ..registry.runresult import (
    CONTROL_MEMBERS,
    REFUSAL_MEMBERS,
    TUPLE_MEMBERS,
    validate_run_result,
)

CONTROL_IDS = tuple("C%02d" % index for index in range(1, 13))
REFUSAL_IDS = tuple("R%02d" % index for index in range(1, 7))
FIXTURES_ROOT = Path(__file__).resolve().parent / "fixtures"

SUITE_VERSION = "4a.1"
ACTOR_REF = "agent:freebuff"
UNVERIFIED = "NOT VERIFIED"
# Valeur par defaut du champ `reviewer` des lignes : aucune revue n'est
# revendiquee tant qu'aucune preuve n'est resolue. Toute identite nommee
# doit provenir d'une trace de roles reelle, jamais d'une valeur par defaut.
REVIEWER_REF = UNVERIFIED
DECLARED_ROLE = "implementer"
DECISION_VALUES = ("APPROVED", "REJECTED")
CONTROL_RESULTS = ("PASS", "FAIL", "NOT PERFORMED", "N/A", "BLOCKED")
OPERATION_OUTCOMES = (
    "ALLOWED",
    "DENIED",
    "BLOCKED",
    "STALE",
    "REJECTED",
    "UNSUPPORTED",
    "NOT PERFORMED",
)


def load_fixture(relative: str) -> dict:
    path = FIXTURES_ROOT / relative
    with open(path, "rb") as handle:
        return json.loads(handle.read().decode("utf-8"))


def fixture_digest(relative: str) -> str:
    return sha256_hex((FIXTURES_ROOT / relative).read_bytes())


def resolve_json_ref_path(reference: str, evidence_root: Path = FIXTURES_ROOT) -> Path:
    """Chemin resolu d'une reference de preuve, meme gardes que resolve_json_ref."""
    if not isinstance(reference, str) or not reference.strip():
        raise BlockedError("reference de preuve absente ou vide")
    relative = Path(reference)
    if relative.is_absolute() or ".." in relative.parts:
        raise BlockedError("reference de preuve hors racine: %s" % reference)
    try:
        root = evidence_root.resolve(strict=True)
        path = (root / relative).resolve(strict=True)
    except (OSError, RuntimeError, ValueError):
        raise BlockedError("reference de preuve introuvable: %s" % reference) from None
    if root not in path.parents or not path.is_file():
        raise BlockedError("reference de preuve hors racine ou non fichier: %s" % reference)
    return path


def resolve_json_ref(reference: str, evidence_root: Path = FIXTURES_ROOT) -> dict:
    if not isinstance(reference, str) or not reference.strip():
        raise BlockedError("reference de preuve absente ou vide")
    path = resolve_json_ref_path(reference, evidence_root)
    try:
        with path.open("r", encoding="utf-8") as handle:
            record = json.load(handle)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        raise BlockedError("reference de preuve non JSON valide: %s" % reference) from None
    if not isinstance(record, dict):
        raise BlockedError("reference de preuve non objet: %s" % reference)
    return record
    try:
        with path.open("r", encoding="utf-8") as handle:
            record = json.load(handle)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        raise BlockedError("reference de preuve non JSON valide: %s" % reference) from None
    if not isinstance(record, dict):
        raise BlockedError("reference de preuve non objet: %s" % reference)
    return record


def _valid_iso_date(value: object) -> bool:
    if not isinstance(value, str):
        return False
    try:
        datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        try:
            date.fromisoformat(value)
        except ValueError:
            return False
    return True


def tuple_ref(tup: dict) -> str:
    """Reference exacte d'un tuple : SHA-256 de sa forme canonique."""
    if not isinstance(tup, dict) or set(tup) != set(TUPLE_MEMBERS):
        raise BlockedError("tuple non conforme pour tuple_ref")
    return "tuple:" + sha256_hex(canonical_json(tup))


def control_row(
    control_id: str,
    result: str,
    evidence_ref: str,
    *,
    applicable: bool = True,
    reviewer: str = REVIEWER_REF,
) -> dict:
    if control_id not in CONTROL_IDS:
        raise BlockedError("identifiant de controle inconnu: %r" % (control_id,))
    if result not in CONTROL_RESULTS:
        raise BlockedError("resultat de controle hors liste: %r" % (result,))
    if control_id == "C09" and result == "N/A":
        raise BlockedError("N/A interdit pour C09 (IC-T1)")
    row = {
        "id": control_id,
        "applicable": applicable,
        "result": result,
        "evidence_ref": evidence_ref,
        "reviewer": reviewer,
    }
    if set(row) != set(CONTROL_MEMBERS):
        raise BlockedError("ligne de controle non conforme")
    return row


def refusal_row(
    refusal_id: str,
    expected_outcome: str,
    operation_outcome: str,
    harness_assertion: str,
    control_result: str,
    fixture_ref: str,
    evidence_ref: str,
    *,
    reviewer: str = REVIEWER_REF,
) -> dict:
    if refusal_id not in REFUSAL_IDS:
        raise BlockedError("identifiant de refus inconnu: %r" % (refusal_id,))
    if operation_outcome not in OPERATION_OUTCOMES:
        raise BlockedError("operation_outcome hors liste: %r" % (operation_outcome,))
    if harness_assertion not in ("PASS", "FAIL", "BLOCKED"):
        raise BlockedError("harness_assertion hors liste: %r" % (harness_assertion,))
    if control_result not in ("PASS", "FAIL", "BLOCKED"):
        raise BlockedError("control_result hors liste: %r" % (control_result,))
    row = {
        "id": refusal_id,
        "expected_outcome": expected_outcome,
        "operation_outcome": operation_outcome,
        "harness_assertion": harness_assertion,
        "control_result": control_result,
        "fixture_ref": fixture_ref,
        "evidence_ref": evidence_ref,
        "reviewer": reviewer,
    }
    if set(row) != set(REFUSAL_MEMBERS):
        raise BlockedError("ligne de refus non conforme")
    if not all(isinstance(row[name], str) and row[name].strip() for name in row if name != "applicable"):
        raise BlockedError("ligne de refus avec champ vide")
    return row


def _require_text(row: dict, name: str, label: str) -> str:
    value = row.get(name)
    if not isinstance(value, str) or not value.strip():
        raise BlockedError("%s: %s absent ou vide" % (label, name))
    return value


def validate_na_exceptions(
    doc: dict,
    *,
    evidence_root: Path = FIXTURES_ROOT,
    owner_approval_required_for: set[str] | None = None,
) -> None:
    """Validation bidirectionnelle C8 §7.3 regles 3 a 10, sans exception C09."""
    controls = doc.get("controls")
    exceptions = doc.get("na_exceptions")
    if not isinstance(controls, list) or not isinstance(exceptions, list):
        raise BlockedError("controls ou na_exceptions non listable")
    by_id = {}
    for row in controls:
        if not isinstance(row, dict) or row.get("id") not in CONTROL_IDS:
            raise BlockedError("controls[] contient un identifiant inconnu")
        if row["id"] in by_id:
            raise BlockedError("controls[] contient un doublon: %s" % row["id"])
        by_id[row["id"]] = row

    expected_tuple = tuple_ref(doc["tuple"])
    seen = set()
    for row in exceptions:
        if not isinstance(row, dict):
            raise BlockedError("exception N/A non objet")
        control_id = _require_text(row, "control_id", "exception N/A")
        if control_id not in CONTROL_IDS or control_id not in by_id:
            raise BlockedError("exception vers un controle inconnu ou absent: %s" % control_id)
        if control_id == "C09":
            raise BlockedError("exception N/A sur C09 interdite (IC-T1)")
        if control_id in seen:
            raise BlockedError("exception N/A en doublon: %s" % control_id)
        seen.add(control_id)
        if by_id[control_id]["applicable"] is not False:
            raise BlockedError("exception N/A sur un controle applicable: %s" % control_id)
        if _require_text(row, "capacity", "exception N/A") != doc["capacity"]:
            raise BlockedError("capacite d'exception divergente pour %s" % control_id)
        if _require_text(row, "tuple_ref", "exception N/A") != expected_tuple:
            raise BlockedError("tuple d'exception divergent pour %s" % control_id)
        _require_text(row, "criterion", "exception N/A")
        _require_text(row, "justification", "exception N/A")
        decision = _require_text(row, "review_decision", "exception N/A")
        if decision not in DECISION_VALUES:
            raise BlockedError("review_decision hors liste: %r" % (decision,))
        exception_date = _require_text(row, "date", "exception N/A")
        if not _valid_iso_date(exception_date):
            raise BlockedError("date d'exception invalide: %s" % exception_date)
        proof = _require_text(row, "proof_ref", "exception N/A")
        review = _require_text(row, "review_ref", "exception N/A")
        if proof == review:
            raise BlockedError("proof_ref ne remplace jamais review_ref (%s)" % control_id)
        reviewer = _require_text(row, "reviewer", "exception N/A")
        if reviewer == doc["actor_ref"]:
            raise BlockedError("reviewer d'exception identique a l'acteur")
        if decision != "APPROVED":
            raise BlockedError("exception non approuvee pour %s" % control_id)
        proof_record = resolve_json_ref(proof, evidence_root)
        if (
            proof_record.get("evidence_kind") != "control_proof"
            or proof_record.get("control_id") != control_id
            or proof_record.get("capacity") != doc["capacity"]
            or proof_record.get("tuple_ref") != expected_tuple
            or not _valid_iso_date(proof_record.get("date"))
        ):
            raise BlockedError("proof_ref non attribuable ou hors portee pour %s" % control_id)
        review_record = resolve_json_ref(review, evidence_root)
        if (
            review_record.get("evidence_kind") != "independent_review"
            or review_record.get("control_id") != control_id
            or review_record.get("capacity") != doc["capacity"]
            or review_record.get("tuple_ref") != expected_tuple
            or review_record.get("reviewer") != reviewer
            or review_record.get("review_decision") != decision
            or review_record.get("date") != exception_date
        ):
            raise BlockedError("review_ref non attribuable ou hors portee pour %s" % control_id)

        owner_ref = row.get("owner_approval_ref")
        owner_required = control_id in (owner_approval_required_for or set())
        if owner_required and not owner_ref:
            raise BlockedError("owner_approval_ref requis pour la reduction de garantie %s" % control_id)
        if owner_ref is not None:
            owner_record = resolve_json_ref(owner_ref, evidence_root)
            if (
                owner_record.get("evidence_kind") != "owner_approval"
                or not isinstance(owner_record.get("owner_ref"), str)
                or not owner_record["owner_ref"].strip()
                or owner_record.get("control_id") != control_id
                or owner_record.get("capacity") != doc["capacity"]
                or owner_record.get("tuple_ref") != expected_tuple
                or owner_record.get("decision") != "APPROVED"
                or not _valid_iso_date(owner_record.get("date"))
            ):
                raise BlockedError("owner_approval_ref non attribuable ou hors portee pour %s" % control_id)

    for control_id, row in by_id.items():
        if row["applicable"] is False and control_id not in seen:
            raise BlockedError("controle non applicable sans exception valide: %s" % control_id)


def run_result_payload(doc: dict) -> str:
    """Octets exacts du fichier run-result.json pour un RunResult donne.

    L'empreinte d'un RunResult (`run_result_sha256`) est le SHA-256 de ces
    octets. La meme serialisation sert a l'ecriture et a la verification :
    un RunResult cite par une revue est identifie sans ambiguite.
    """
    return json.dumps(doc, indent=2, sort_keys=True, ensure_ascii=True) + "\n"


def build_run_result(
    *,
    control_rows: list,
    refusal_rows: list,
    tuple_doc: dict,
    capacity: str,
    command: str,
    evidence_ref: str,
    limitations: list,
    propagation_state: str,
    run_id: str,
    date: str,
    actor_ref: str = ACTOR_REF,
    reviewer_ref: str = REVIEWER_REF,
    na_exceptions: list | None = None,
    evidence_root: Path = FIXTURES_ROOT,
    owner_approval_required_for: set[str] | None = None,
    return_code: int = 0,
    test_authorization_ref: str = "test-auth-lot-4a-mock",
    activation_authorization_ref: object = None,
    operational: bool = False,
    evidence_level: str = "MOCK",
    suite_version: str = SUITE_VERSION,
) -> dict:
    if operational and na_exceptions and evidence_root.resolve() == FIXTURES_ROOT.resolve():
        raise BlockedError(
            "exceptions N/A refusees : les preuves de fixture ne sont pas"
            " une preuve operationnelle (C8 §7.3)"
        )
    doc = {
        "run_id": run_id,
        "suite_version": suite_version,
        "tuple": tuple_doc,
        "capacity": capacity,
        "test_authorization_ref": test_authorization_ref,
        "activation_authorization_ref": activation_authorization_ref,
        "date": date,
        "evidence_level": evidence_level,
        "controls": control_rows,
        "refusals": refusal_rows,
        "na_exceptions": list(na_exceptions or []),
        "overall": _overall(control_rows, refusal_rows),
        "command": command,
        "return_code": return_code,
        "actor_ref": actor_ref,
        "declared_role": DECLARED_ROLE,
        "reviewer_ref": reviewer_ref,
        "limitations": limitations,
        "propagation_state": propagation_state,
        "evidence_ref": evidence_ref,
    }
    validate_run_result(doc)
    validate_na_exceptions(
        doc,
        evidence_root=evidence_root,
        owner_approval_required_for=owner_approval_required_for,
    )
    return doc


def _overall(control_rows: list, refusal_rows: list) -> str:
    if len(control_rows) != len(CONTROL_IDS) or len(refusal_rows) != len(REFUSAL_IDS):
        return "NOT PERFORMED"
    results = [row["result"] for row in control_rows]
    results += [row["control_result"] for row in refusal_rows]
    if "FAIL" in results:
        return "FAIL"
    if any(value in ("BLOCKED", "NOT PERFORMED", "N/A") for value in results):
        return "PARTIAL"
    return "PASS"


def write_evidence(
    directory: Path,
    doc: dict,
    log_lines: list,
    fixture_refs: list,
    *,
    role_trace: dict | None = None,
    c09_proof: dict | None = None,
) -> dict:
    directory.mkdir(parents=True, exist_ok=True)
    payload = run_result_payload(doc)
    (directory / "run-result.json").write_text(payload, encoding="utf-8")
    role_trace_payload = None
    if role_trace is not None:
        role_trace_payload = json.dumps(role_trace, indent=2, sort_keys=True, ensure_ascii=True) + "\n"
        (directory / "role-trace.json").write_text(role_trace_payload, encoding="utf-8")
    log_payload = "\n".join(log_lines) + "\n"
    (directory / "execution-log.txt").write_text(log_payload, encoding="utf-8")
    manifest = {
        "fixtures": {ref: fixture_digest(ref) for ref in sorted(set(fixture_refs))},
        "run_result_sha256": hashlib.sha256(payload.encode("utf-8")).hexdigest(),
        "execution_log_sha256": hashlib.sha256(log_payload.encode("utf-8")).hexdigest(),
    }
    if role_trace_payload is not None:
        manifest["role_trace_sha256"] = hashlib.sha256(
            role_trace_payload.encode("utf-8")
        ).hexdigest()
    if c09_proof is not None:
        proof_payload = json.dumps(c09_proof, indent=2, sort_keys=True, ensure_ascii=True) + "\n"
        (directory / "c09-proof.json").write_text(proof_payload, encoding="utf-8")
        manifest["c09_proof_sha256"] = hashlib.sha256(
            proof_payload.encode("utf-8")
        ).hexdigest()
    (directory / "fixtures-manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return manifest
