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
