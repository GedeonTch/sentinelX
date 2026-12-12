#!/usr/bin/env python3
"""sxag/registry/runresult.py — Lot 3 : RunResult Annexe D + C8 §8.3.

Le Registry conserve le RunResult comme artefact historique immuable. Aucune
evolution de compatibilite ne reecrit un RunResult. Un run non `PASS`, incomplet
ou non revu n'acqueriert aucune qualification elargie.

Le tuple T reste exactement les six membres de R8 Annexe D. `capacity` est une
qualification du resultat, jamais un membre de T.

Le schema est strict : tout membre supplementaire est refuse, y compris dans les
structures imbriquees (`tuple`, `controls`, `refusals`, `na_exceptions`). Un
second schema n'existe pas : `validate_run_result` est appele par le catalogue
pour toute operation `put` sur l'entite `runs`.

Encodage catalogue : TOML n'a pas de null. `activation_authorization_ref` vaut
la chaine vide quand aucune autorisation d'activation n'existe ; l'absence
d'autorisation se lit donc `None` ou `""`.

Aucune dependance hors bibliotheque standard. Python 3.11+.
"""

from __future__ import annotations

import datetime as _dt
import re
import uuid

from .canonical import BlockedError

TUPLE_MEMBERS = (
    "os",
    "runtime",
    "interface",
    "core_release_id",
    "adapter_release_id",
    "permissions",
)
OVERALL_VALUES = ("PASS", "FAIL", "PARTIAL", "NOT PERFORMED")
EVIDENCE_LEVELS = ("FUNCTIONAL", "DOCUMENTARY", "MOCK", "NONE")
REQUIRED_MEMBERS = (
    "run_id",
    "suite_version",
    "tuple",
    "capacity",
    "test_authorization_ref",
    "activation_authorization_ref",
    "date",
    "evidence_level",
    "controls",
    "refusals",
    "na_exceptions",
    "overall",
    "command",
    "return_code",
    "actor_ref",
    "declared_role",
    "reviewer_ref",
    "limitations",
    "propagation_state",
    "evidence_ref",
)
CONTROL_MEMBERS = ("id", "applicable", "result", "evidence_ref", "reviewer")
REFUSAL_MEMBERS = (
    "id",
    "expected_outcome",
    "operation_outcome",
    "harness_assertion",
    "control_result",
    "fixture_ref",
    "evidence_ref",
    "reviewer",
)
NA_EXCEPTION_MEMBERS = (
    "control_id",
    "capacity",
    "tuple_ref",
    "criterion",
    "justification",
    "proof_ref",
    "reviewer",
    "review_decision",
    "review_ref",
    "date",
)
NA_EXCEPTION_OPTIONAL_MEMBERS = ("owner_approval_ref",)
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}")
OPTIONAL_MEMBERS = ("gate_authorized",)


def _require_text(doc: dict, name: str) -> str:
    value = doc.get(name)
    if not isinstance(value, str) or not value.strip():
        raise BlockedError("champ RunResult %s absent ou vide" % name)
    return value


def _validate_tuple(tup: object) -> None:
    if not isinstance(tup, dict):
        raise BlockedError("tuple non objet")
    if set(tup) != set(TUPLE_MEMBERS):
        raise BlockedError(
            "tuple non conforme (manquants %s, en trop %s)"
            % (sorted(set(TUPLE_MEMBERS) - set(tup)), sorted(set(tup) - set(TUPLE_MEMBERS)))
        )
    for name in TUPLE_MEMBERS:
        if not isinstance(tup[name], str) or not tup[name].strip():
            raise BlockedError("membre de tuple %s absent ou vide" % name)


def _validate_rows(
    rows: object,
    members: tuple[str, ...],
    label: str,
    optional_members: tuple[str, ...] = (),
) -> None:
    if not isinstance(rows, list):
        raise BlockedError("%s n'est pas un tableau" % label)
    for index, row in enumerate(rows):
        if not isinstance(row, dict):
            raise BlockedError("%s[%d] non objet" % (label, index))
        missing = [m for m in members if m not in row]
        if missing:
            raise BlockedError("%s[%d] membres manquants: %s" % (label, index, missing))
        extra = sorted(set(row) - set(members) - set(optional_members))
        if extra:
            raise BlockedError("%s[%d] champs supplementaires interdits: %s" % (label, index, extra))


def validate_run_result(doc: object) -> dict:
    """Valide un RunResult complet. Retourne l'objet inchange (jamais reecrit)."""
    if not isinstance(doc, dict):
        raise BlockedError("RunResult non objet")
    missing = [name for name in REQUIRED_MEMBERS if name not in doc]
    if missing:
        raise BlockedError("membres RunResult manquants: %s" % missing)
    extra = sorted(set(doc) - set(REQUIRED_MEMBERS) - set(OPTIONAL_MEMBERS))
    if extra:
        raise BlockedError("champs RunResult supplementaires interdits: %s" % extra)
    if "gate_authorized" in doc and not isinstance(doc["gate_authorized"], bool):
        raise BlockedError("gate_authorized doit etre un booleen")
    for name in ("run_id", "suite_version", "capacity", "actor_ref", "declared_role",
                 "reviewer_ref", "command", "evidence_ref", "test_authorization_ref"):
        _require_text(doc, name)
    run_id = doc["run_id"]
    try:
        parsed_run_id = uuid.UUID(run_id)
    except (AttributeError, ValueError):
        raise BlockedError("run_id doit etre un UUID canonique") from None
    if str(parsed_run_id) != run_id:
        raise BlockedError("run_id doit etre un UUID canonique")
    _validate_tuple(doc["tuple"])

    if doc["overall"] not in OVERALL_VALUES:
        raise BlockedError("overall hors liste: %r" % (doc["overall"],))
    if doc["evidence_level"] not in EVIDENCE_LEVELS:
        raise BlockedError("evidence_level hors liste: %r" % (doc["evidence_level"],))
    if doc["actor_ref"] == doc["reviewer_ref"]:
        raise BlockedError("reviewer identique a l'acteur (C8 §8.3)")
    if not isinstance(doc["declared_role"], str) or not doc["declared_role"].strip():
        raise BlockedError("declared_role absent")

    if not isinstance(doc["date"], str) or not DATE_RE.match(doc["date"]):
        raise BlockedError("date non ISO8601: %r" % (doc["date"],))
    try:
        _dt.date.fromisoformat(doc["date"][:10])
    except ValueError:
        raise BlockedError("date invalide: %r" % (doc["date"],)) from None

    if not isinstance(doc["return_code"], int) or isinstance(doc["return_code"], bool):
        raise BlockedError("return_code doit etre un entier")
    if not isinstance(doc["limitations"], (list, str)):
        raise BlockedError("limitations mal typees")
    if not isinstance(doc["propagation_state"], str) or not doc["propagation_state"].strip():
        raise BlockedError("propagation_state absent")

    _validate_rows(doc["controls"], CONTROL_MEMBERS, "controls")
    _validate_rows(doc["refusals"], REFUSAL_MEMBERS, "refusals")
    _validate_rows(
        doc["na_exceptions"],
        NA_EXCEPTION_MEMBERS,
        "na_exceptions",
        NA_EXCEPTION_OPTIONAL_MEMBERS,
    )
    for row in doc["na_exceptions"]:
        if "owner_approval_ref" in row:
            _require_text(row, "owner_approval_ref")

    activation = doc["activation_authorization_ref"]
    if activation is not None and not isinstance(activation, str):
        raise BlockedError("activation_authorization_ref mal type")
    # Un run de test n'enregistre pas d'autorisation d'activation : seule la Gate
    # du Lot 6 la consigne (C8 §8.3 / IC-X2). La chaine vide encode l'absence.
    if activation not in (None, ""):
        if doc.get("gate_authorized") is not True:
            raise BlockedError(
                "activation_authorization_ref interdite hors Gate autorisee"
            )
    return doc
