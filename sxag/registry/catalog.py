#!/usr/bin/env python3
"""sxag/registry/catalog.py — Lot 3 : catalogue TOML et rejeu deterministe.

Contrat applique : proposition V2.1 §4.2, §5.1, §5.2.
- `registry.toml` est le catalogue d'etat courant. Il porte `snapshot_seq`,
  `snapshot_event_hash` et `state_digest`, qui le lient au dernier COMMIT.
- L'etat est reconstruit par rejeu des operations des transactions commitees.
- `state_digest` est le SHA-256 des octets canoniques de l'etat complet.
- Le catalogue ne peut ni effacer ni remplacer un evenement du journal.

Aucune dependance hors bibliotheque standard. Python 3.11+.
"""

from __future__ import annotations

import copy
import tomllib
from pathlib import Path

from . import runresult as runresult_mod
from .canonical import BlockedError, canonical_json, sha256_hex

SCHEMA_VERSION = "1"
ENTITIES = (
    "core_releases",
    "adapter_releases",
    "compatibility_records",
    "runs",
)
POINTERS = ("journal_id", "schema_version", "snapshot_seq", "snapshot_event_hash", "state_digest")
STATE_MEMBERS = ("journal_id", "schema_version") + ENTITIES
ID_FIELDS = {
    "core_releases": "core_release_id",
    "adapter_releases": "adapter_release_id",
    "compatibility_records": "compatibility_id",
    "runs": "run_id",
}
IMMUTABLE_ENTITIES = ("core_releases", "adapter_releases", "runs")
SHA256_LEN = 64
# Lot 6 : transitions controlees des releases d'adapter. Elles ne sont pas des
# `put` : une transition ne peut jamais reecrire un contenu de release, elle ne
# deplace qu'un etat de cycle de vie, avec une trace d'activation conservee.
ACTIVATION_TRANSITION_OPS = (
    "activate",
    "mark_stale",
    "revoke_activation",
    "record_failure",
    "record_rollback_partial",
)
ACTIVATION_MEMBERS = (
    "authorization_ref",
    "decision",
    "owner_ref",
    "authorization_date",
    "scope",
    "tuple",
    "tuple_ref",
    "run_id",
    "run_result_sha256",
    "reviewer_ref",
    "review_id",
    "review_verdict",
    "test_authorization_ref",
    "c06_run_id",
    "c06_proof_sha256",
    "c06_bundle_manifest_sha256",
    "rollback_inventory_sha256",
    "capabilities",
    "conditions",
    "compensations",
    "activated_at",
)


# --------------------------------------------------------------------- etat

def empty_state(journal_id: str) -> dict:
    if not isinstance(journal_id, str) or not journal_id.strip():
        raise BlockedError("journal_id absent ou vide")
    state = {"journal_id": journal_id, "schema_version": SCHEMA_VERSION}
    for entity in ENTITIES:
        state[entity] = {}
    return state


def state_digest(state: dict) -> str:
    _validate_state(state)
    return sha256_hex(canonical_json(state))


def _validate_state(state: object) -> None:
    if not isinstance(state, dict) or set(state) != set(STATE_MEMBERS):
        raise BlockedError("etat de Registry non conforme")
    if state["schema_version"] != SCHEMA_VERSION:
        raise BlockedError("schema_version d'etat differente de '1'")
    for entity in ENTITIES:
        records = state[entity]
        if not isinstance(records, dict):
            raise BlockedError("etat %s non objet" % entity)
        for key, record in records.items():
            if not isinstance(record, dict):
                raise BlockedError("enregistrement %s non objet" % entity)
            if record.get(ID_FIELDS[entity]) != key:
                raise BlockedError("cle %s incoherente avec son enregistrement" % entity)


# ---------------------------------------------------------------- operations

def _validate_value(value: object, label: str) -> None:
    if isinstance(value, str):
        return
    if isinstance(value, bool):
        return
    if isinstance(value, int):
        return
    if isinstance(value, list):
        for index, item in enumerate(value):
            _validate_value(item, "%s[%d]" % (label, index))
        return
    if isinstance(value, dict):
        for key, item in value.items():
            if not isinstance(key, str) or not key.strip():
                raise BlockedError("%s : cle non textuelle" % label)
            _validate_value(item, "%s.%s" % (label, key))
        return
    raise BlockedError("%s : valeur non admise (%r)" % (label, value))


def validate_record(entity: str, record: object) -> dict:
    if entity not in ENTITIES:
        raise BlockedError("entite inconnue: %r" % (entity,))
    if not isinstance(record, dict) or not record:
        raise BlockedError("enregistrement non objet ou vide")
    id_field = ID_FIELDS[entity]
    identifier = record.get(id_field)
    if not isinstance(identifier, str) or not identifier.strip():
        raise BlockedError("enregistrement %s sans %s" % (entity, id_field))
    if entity == "runs":
        # C8 §8.3 / R8 Annexe D : le schema du RunResult est le seul schema.
        runresult_mod.validate_run_result(record)
        record = _normalize_record(entity, record)
    for key, value in record.items():
        if not isinstance(key, str) or not key.strip():
            raise BlockedError("cle d'enregistrement invalide: %r" % (key,))
        _validate_value(value, "%s.%s" % (entity, key))
    return record


def _normalize_record(entity: str, record: dict) -> dict:
    """Encode l'absence d'autorisation d'activation pour un catalogue TOML."""
    if entity != "runs":
        return record
    normalized = copy.deepcopy(record)
    if normalized.get("activation_authorization_ref") is None:
        normalized["activation_authorization_ref"] = ""
    return normalized


def _text(value: object, label: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise BlockedError("%s absent ou vide" % label)
    return value


def _digest(value: object, label: str) -> str:
    if (
        not isinstance(value, str)
        or len(value) != SHA256_LEN
        or any(char not in "0123456789abcdef" for char in value)
    ):
        raise BlockedError("%s mal forme" % label)
    return value


def validate_activation(activation: object) -> dict:
    if not isinstance(activation, dict):
        raise BlockedError("activation non objet")
    if set(activation) != set(ACTIVATION_MEMBERS):
        raise BlockedError(
            "activation non conforme (manquants %s, en trop %s)"
            % (
                sorted(set(ACTIVATION_MEMBERS) - set(activation)),
                sorted(set(activation) - set(ACTIVATION_MEMBERS)),
            )
        )
    for name in (
        "authorization_ref",
        "decision",
        "owner_ref",
        "authorization_date",
        "scope",
        "tuple_ref",
        "run_id",
        "reviewer_ref",
        "review_id",
        "review_verdict",
        "test_authorization_ref",
        "c06_run_id",
        "activated_at",
    ):
        _text(activation[name], "activation.%s" % name)
    for name in (
        "run_result_sha256",
        "c06_proof_sha256",
        "c06_bundle_manifest_sha256",
        "rollback_inventory_sha256",
    ):
        _digest(activation[name], "activation.%s" % name)
    tuple_doc = activation["tuple"]
    if not isinstance(tuple_doc, dict) or set(tuple_doc) != set(runresult_mod.TUPLE_MEMBERS):
        raise BlockedError("activation.tuple non conforme")
    for name in runresult_mod.TUPLE_MEMBERS:
        _text(tuple_doc[name], "activation.tuple.%s" % name)
    capabilities = activation["capabilities"]
    if (
        not isinstance(capabilities, list)
        or not capabilities
        or any(not isinstance(item, str) or not item.strip() for item in capabilities)
        or len(set(capabilities)) != len(capabilities)
    ):
        raise BlockedError("activation.capabilities mal formees")
    conditions = activation["conditions"]
    if not isinstance(conditions, list) or any(
        not isinstance(item, str) or not item.strip() for item in conditions
    ):
        raise BlockedError("activation.conditions mal formees")
    compensations = activation["compensations"]
    if not isinstance(compensations, list) or any(
        not isinstance(item, dict) or not item for item in compensations
    ):
        raise BlockedError("activation.compensations mal formees")
    return copy.deepcopy(activation)


def _adapter_record(state: dict, identifier: object) -> dict:
    if not isinstance(identifier, str) or not identifier.strip():
        raise BlockedError("identifiant d'adapter release absent")
    record = state["adapter_releases"].get(identifier)
    if record is None:
        raise BlockedError("adapter release absente: %s" % identifier)
    return record


def _apply_adapter_transition(state: dict, operation: dict, index: int) -> None:
    """Applique une transition de cycle de vie sur une release d'adapter."""
    if operation.get("entity") != "adapter_releases":
        raise BlockedError("transition %d reservee a adapter_releases" % index)
    kind = operation["op"]
    identifier = operation.get("id")
    record = _adapter_record(state, identifier)
    state_value = record.get("state")

    if kind == "activate":
        if set(operation) != {"op", "entity", "id", "activation"}:
            raise BlockedError("operation activate %d : membres non conformes" % index)
        if state_value != "PENDING":
            raise BlockedError(
                "activation refusee depuis l'etat %r (PENDING attendu)" % state_value
            )
        activation = validate_activation(operation["activation"])
        if record.get("activation_authorization_ref") not in ("", None):
            raise BlockedError("activation deja presente sur la release")
        record["state"] = "CURRENT"
        record["lifecycle"] = "CURRENT"
        record["verification_state"] = "VERIFIED"
        record["activation_authorization_ref"] = activation["authorization_ref"]
        record["activation"] = activation
        return

    if kind == "mark_stale":
        if set(operation) != {
            "op", "entity", "id", "reason", "observed_context", "recorded_at"
        }:
            raise BlockedError("operation mark_stale %d : membres non conformes" % index)
        if state_value != "CURRENT":
            raise BlockedError(
                "invalidation refusee depuis l'etat %r (CURRENT attendu)" % state_value
            )
        _text(operation["reason"], "mark_stale.reason")
        _text(operation["recorded_at"], "mark_stale.recorded_at")
        if not isinstance(operation["observed_context"], dict):
            raise BlockedError("mark_stale.observed_context non objet")
        record["state"] = "STALE"
        record["lifecycle"] = "STALE"
        record["stale"] = {
            "reason": operation["reason"],
            "observed_context": copy.deepcopy(operation["observed_context"]),
            "recorded_at": operation["recorded_at"],
        }
        return

    if kind == "revoke_activation":
        if set(operation) != {
            "op", "entity", "id", "authorization_ref", "reason", "recorded_at"
        }:
            raise BlockedError("operation revoke_activation %d : membres non conformes" % index)
        if state_value not in ("CURRENT", "STALE"):
            raise BlockedError(
                "revocation refusee depuis l'etat %r (CURRENT ou STALE attendu)" % state_value
            )
        _text(operation["authorization_ref"], "revoke_activation.authorization_ref")
        _text(operation["reason"], "revoke_activation.reason")
        _text(operation["recorded_at"], "revoke_activation.recorded_at")
        record["state"] = "REVOKED"
        record["lifecycle"] = "REVOKED"
        record["revocation"] = {
            "authorization_ref": operation["authorization_ref"],
            "reason": operation["reason"],
            "recorded_at": operation["recorded_at"],
        }
        return

    if kind == "record_failure":
        if set(operation) != {
            "op", "entity", "id", "authorization_ref", "reason", "failure_ref", "recorded_at"
        }:
            raise BlockedError("operation record_failure %d : membres non conformes" % index)
        if state_value != "PENDING":
            raise BlockedError(
                "echec pre-activation refuse depuis l'etat %r (PENDING attendu)" % state_value
            )
        for name in ("authorization_ref", "reason", "failure_ref", "recorded_at"):
            _text(operation[name], "record_failure.%s" % name)
        record["state"] = "BLOCKED"
        record["lifecycle"] = "BLOCKED"
        record["runtime_failure"] = {
            "authorization_ref": operation["authorization_ref"],
            "reason": operation["reason"],
            "failure_ref": operation["failure_ref"],
            "recorded_at": operation["recorded_at"],
        }
        return

    if kind == "record_rollback_partial":
        if set(operation) != {
            "op", "entity", "id", "reason", "inventory_before_sha256",
            "inventory_after_sha256", "recovery_ref", "recorded_at",
        }:
            raise BlockedError(
                "operation record_rollback_partial %d : membres non conformes" % index
            )
        if state_value not in ("CURRENT", "STALE"):
            raise BlockedError(
                "rollback partiel refuse depuis l'etat %r (CURRENT ou STALE attendu)"
                % state_value
            )
        _text(operation["reason"], "record_rollback_partial.reason")
        _text(operation["recovery_ref"], "record_rollback_partial.recovery_ref")
        _text(operation["recorded_at"], "record_rollback_partial.recorded_at")
        _digest(operation["inventory_before_sha256"], "inventory_before_sha256")
        _digest(operation["inventory_after_sha256"], "inventory_after_sha256")
        record["state"] = "PARTIAL"
        record["lifecycle"] = "PARTIAL"
        record["rollback_partial"] = {
            "reason": operation["reason"],
            "inventory_before_sha256": operation["inventory_before_sha256"],
            "inventory_after_sha256": operation["inventory_after_sha256"],
            "recovery_ref": operation["recovery_ref"],
            "recorded_at": operation["recorded_at"],
            "success": False,
        }
        return

    raise BlockedError("operation inconnue: %r" % (kind,))


def apply_operations(state: dict, operations: object) -> dict:
    """Rejoue un delta complet sur une copie de l'etat (aucune mutation en place)."""
    if not isinstance(operations, list):
        raise BlockedError("operations non listables")
    new_state = copy.deepcopy(state)
    _validate_state(new_state)
    for index, operation in enumerate(operations):
        if not isinstance(operation, dict):
            raise BlockedError("operation %d non objet" % index)
        kind = operation.get("op")
        entity = operation.get("entity")
        if entity not in ENTITIES:
            raise BlockedError("operation %d : entite inconnue %r" % (index, entity))
        records = new_state[entity]
        id_field = ID_FIELDS[entity]
        if kind == "put":
            if set(operation) != {"op", "entity", "record"}:
                raise BlockedError("operation put %d : membres non conformes" % index)
            record = validate_record(entity, operation["record"])
            identifier = record[id_field]
            existing = records.get(identifier)
            if existing is not None and entity in IMMUTABLE_ENTITIES:
                if existing != record:
                    raise BlockedError(
                        "enregistrement immuable modifie: %s/%s" % (entity, identifier)
                    )
            records[identifier] = copy.deepcopy(record)
        elif kind in ACTIVATION_TRANSITION_OPS:
            _apply_adapter_transition(new_state, operation, index)
        elif kind == "revoke":
            if entity not in ("core_releases", "adapter_releases"):
                raise BlockedError(
                    "revocation interdite pour %s (etat hors contrat)" % entity
                )
            if set(operation) != {"op", "entity", "id", "reason", "authorization_ref"}:
                raise BlockedError("operation revoke %d : membres non conformes" % index)
            identifier = operation["id"]
            if identifier not in records:
                raise BlockedError("revocation d'un enregistrement absent: %s" % identifier)
            for name in ("reason", "authorization_ref"):
                if not isinstance(operation[name], str) or not operation[name].strip():
                    raise BlockedError("revocation %d : %s absent" % (index, name))
            records[identifier]["state"] = "REVOKED"
            records[identifier]["revocation"] = {
                "authorization_ref": operation["authorization_ref"],
                "reason": operation["reason"],
            }
        else:
            raise BlockedError("operation inconnue: %r" % (kind,))
    _validate_state(new_state)
    return new_state


# ------------------------------------------------------------------- TOML

def _toml_string(value: str) -> str:
    out = ['"']
    for char in value:
        code = ord(char)
        if char == '"':
            out.append('\\"')
        elif char == "\\":
            out.append("\\\\")
        elif code == 0x08:
            out.append("\\b")
        elif code == 0x09:
            out.append("\\t")
        elif code == 0x0A:
            out.append("\\n")
        elif code == 0x0C:
            out.append("\\f")
        elif code == 0x0D:
            out.append("\\r")
        elif code < 0x20 or code == 0x7F:
            out.append("\\u%04x" % code)
        elif 0xD800 <= code <= 0xDFFF:
            raise BlockedError("demi-codepoint Unicode dans le catalogue")
        else:
            out.append(char)
    out.append('"')
    return "".join(out)


def _toml_value(value: object) -> str:
    if isinstance(value, str):
        return _toml_string(value)
    if value is True:
        return "true"
    if value is False:
        return "false"
    if isinstance(value, int):
        return str(value)
    if isinstance(value, list):
        return "[" + ", ".join(_toml_value(item) for item in value) + "]"
    if isinstance(value, dict):
        keys = sorted(value, key=lambda name: name.encode("utf-8"))
        inner = ", ".join("%s = %s" % (_toml_string(key), _toml_value(value[key])) for key in keys)
        return "{" + inner + "}"
    raise BlockedError("valeur TOML non admise: %r" % (value,))


def serialize_catalog(state: dict, snapshot_seq: int, snapshot_event_hash: str) -> bytes:
    """Serialise le catalogue de facon deterministe (memes octets a chaque appel)."""
    _validate_state(state)
    if not isinstance(snapshot_seq, int) or isinstance(snapshot_seq, bool) or snapshot_seq < 0:
        raise BlockedError("snapshot_seq invalide: %r" % (snapshot_seq,))
    if (
        not isinstance(snapshot_event_hash, str)
        or len(snapshot_event_hash) != SHA256_LEN
        or any(char not in "0123456789abcdef" for char in snapshot_event_hash)
    ):
        raise BlockedError("snapshot_event_hash mal forme")
    lines = [
        "journal_id = %s" % _toml_string(state["journal_id"]),
        "schema_version = %s" % _toml_string(state["schema_version"]),
        "snapshot_seq = %d" % snapshot_seq,
        "snapshot_event_hash = %s" % _toml_string(snapshot_event_hash),
        "state_digest = %s" % _toml_string(state_digest(state)),
    ]
    for entity in ENTITIES:
        if not state[entity]:
            lines.append("%s = []" % entity)
    for entity in ENTITIES:
        records = state[entity]
        for identifier in sorted(records, key=lambda name: name.encode("utf-8")):
            record = records[identifier]
            lines.append("")
            lines.append("[[%s]]" % entity)
            for key in sorted(record, key=lambda name: name.encode("utf-8")):
                lines.append("%s = %s" % (key, _toml_value(record[key])))
    return ("\n".join(lines) + "\n").encode("utf-8")


def parse_catalog(raw: bytes) -> dict:
    """Analyse un catalogue TOML et renvoie pointeurs + etat."""
    if not isinstance(raw, (bytes, bytearray)):
        raise BlockedError("catalogue non binaire")
    if bytes(raw).startswith(b"\xef\xbb\xbf"):
        raise BlockedError("BOM en tete du catalogue")
    try:
        text = bytes(raw).decode("utf-8")
    except UnicodeDecodeError as exc:
        raise BlockedError("catalogue non UTF-8: %s" % exc) from None
    try:
        doc = tomllib.loads(text)
    except tomllib.TOMLDecodeError as exc:
        raise BlockedError("catalogue TOML invalide: %s" % exc) from None

    expected = set(POINTERS) | set(ENTITIES)
    if set(doc) != expected:
        raise BlockedError(
            "membres du catalogue non conformes (manquants %s, en trop %s)"
            % (sorted(expected - set(doc)), sorted(set(doc) - expected))
        )
    if doc["schema_version"] != SCHEMA_VERSION:
        raise BlockedError("schema_version differente de '1'")
    if not isinstance(doc["journal_id"], str) or not doc["journal_id"].strip():
        raise BlockedError("journal_id absent")
    if not isinstance(doc["snapshot_seq"], int) or isinstance(doc["snapshot_seq"], bool):
        raise BlockedError("snapshot_seq non entier")
    if doc["snapshot_seq"] < 0:
        raise BlockedError("snapshot_seq negatif")
    for name in ("snapshot_event_hash", "state_digest"):
        value = doc[name]
        if (
            not isinstance(value, str)
            or len(value) != SHA256_LEN
            or any(char not in "0123456789abcdef" for char in value)
        ):
            raise BlockedError("%s mal forme" % name)

    state = {"journal_id": doc["journal_id"], "schema_version": doc["schema_version"]}
    for entity in ENTITIES:
        rows = doc[entity]
        if not isinstance(rows, list):
            raise BlockedError("section %s non listable" % entity)
        records = {}
        for row in rows:
            validate_record(entity, row)
            identifier = row[ID_FIELDS[entity]]
            if identifier in records:
                raise BlockedError("enregistrement duplique: %s/%s" % (entity, identifier))
            records[identifier] = copy.deepcopy(row)
        state[entity] = records
    _validate_state(state)

    return {
        "journal_id": doc["journal_id"],
        "schema_version": doc["schema_version"],
        "snapshot_seq": doc["snapshot_seq"],
        "snapshot_event_hash": doc["snapshot_event_hash"],
        "state_digest": doc["state_digest"],
        "state": state,
    }


def read_catalog(path: Path) -> dict:
    path = Path(path)
    if not path.exists():
        raise BlockedError("catalogue absent: %s" % path)
    return parse_catalog(path.read_bytes())
