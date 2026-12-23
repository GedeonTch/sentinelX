#!/usr/bin/env python3
"""sxag/registry/events.py — Lot 3 : evenements, chaine de hashes et journal JSONL.

Contrat applique : proposition V2.1 §5.3 et §6.
- Un objet evenement porte les membres fixes `EVENT_MEMBERS`.
- `event_hash = sha256("SXAG-REGISTRY-EVENT-V1\\0" || canonical_event_without_event_hash)`.
- Le premier evenement a `prev_event_hash = "000...0"` (64 zeros).
- `seq` commence a 1 et augmente de un ; le timestamp n'ordonne jamais le journal.
- Chaque ligne est l'objet canonique complet suivi d'un unique LF.
- Une ligne incomplete, vide, CRLF, avec BOM ou non canonique produit `BLOCKED`.

Aucune dependance hors bibliotheque standard. Python 3.11+.
"""

from __future__ import annotations

import os
from pathlib import Path

from .canonical import BlockedError, canonical_json, parse_json_strict, sha256_hex

EVENT_DOMAIN = b"SXAG-REGISTRY-EVENT-V1\x00"
ZERO_HASH = "0" * 64
SCHEMA_VERSION = "1"
EVENT_MEMBERS = (
    "journal_id",
    "schema_version",
    "seq",
    "event_id",
    "event_type",
    "tx_id",
    "occurred_at",
    "actor_ref",
    "declared_role",
    "payload",
    "prev_event_hash",
    "event_hash",
)
TRANSACTION_TYPES = ("PREPARE", "COMMIT", "RECOVERY_COMMIT", "TX_ABORT")
# Lot 6 : evenements de gouvernance. Ils cloturent une transaction PREPARE a la
# place de COMMIT lorsque l'operation est une transition controlee du catalogue
# (activation, revocation, echec, rollback partiel, invalidation). Le type est
# conserve tel quel dans `events.jsonl` ; aucun evenement anterieur n'est modifie.
GOVERNANCE_EVENT_TYPES = (
    "activation_authorized",
    "activation_revoked",
    "runtime_failure_recorded",
    "rollback_partial",
    "registry_revoked",
    "activation_stale_recorded",
)
EVENT_TYPES = TRANSACTION_TYPES + GOVERNANCE_EVENT_TYPES
DECLARED_ROLES = (
    "implementer",
    "manifest_author",
    "report_preparer",
    "reviewer",
    "owner",
    "registry_writer",
)


def event_hash(event: dict) -> str:
    """Hash deterministe de l'evenement, sans sa cle `event_hash`."""
    if not isinstance(event, dict):
        raise BlockedError("evenement non objet")
    body = {key: value for key, value in event.items() if key != "event_hash"}
    return sha256_hex(EVENT_DOMAIN + canonical_json(body))


def build_event(
    *,
    journal_id: str,
    seq: int,
    event_type: str,
    tx_id: str,
    occurred_at: str,
    actor_ref: str,
    declared_role: str,
    payload: object,
    prev_event_hash: str,
) -> dict:
    """Construit un evenement complet et calcule son `event_hash`."""
    if not isinstance(seq, int) or isinstance(seq, bool) or seq < 1:
        raise BlockedError("seq invalide: %r" % (seq,))
    if event_type not in EVENT_TYPES:
        raise BlockedError("event_type hors liste: %r" % (event_type,))
    for name, value in (
        ("journal_id", journal_id),
        ("tx_id", tx_id),
        ("occurred_at", occurred_at),
        ("actor_ref", actor_ref),
        ("declared_role", declared_role),
    ):
        if not isinstance(value, str) or not value.strip():
            raise BlockedError("champ %s absent ou vide" % name)
    if declared_role not in DECLARED_ROLES:
        raise BlockedError("declared_role hors liste: %r" % (declared_role,))
    if not isinstance(prev_event_hash, str) or len(prev_event_hash) != 64:
        raise BlockedError("prev_event_hash mal forme")
    event = {
        "journal_id": journal_id,
        "schema_version": SCHEMA_VERSION,
        "seq": seq,
        "event_id": "%s:%d" % (journal_id, seq),
        "event_type": event_type,
        "tx_id": tx_id,
        "occurred_at": occurred_at,
        "actor_ref": actor_ref,
        "declared_role": declared_role,
        "payload": payload,
        "prev_event_hash": prev_event_hash,
    }
    event["event_hash"] = event_hash(event)
    return event


def serialize_event(event: dict) -> bytes:
    """Ligne stockee : objet canonique complet, puis un unique LF."""
    _validate_event_members(event)
    if event["event_hash"] != event_hash(event):
        raise BlockedError("event_hash incoherent avec le contenu")
    return canonical_json(event) + b"\n"


def _validate_event_members(event: object) -> None:
    if not isinstance(event, dict):
        raise BlockedError("evenement non objet")
    if set(event) != set(EVENT_MEMBERS):
        raise BlockedError(
            "membres d'evenement non conformes (manquants %s, en trop %s)"
            % (sorted(set(EVENT_MEMBERS) - set(event)), sorted(set(event) - set(EVENT_MEMBERS)))
        )


def parse_event_line(line: bytes) -> dict:
    """Analyse une ligne de journal et exige sa forme canonique exacte."""
    if not line:
        raise BlockedError("ligne de journal vide")
    if line.startswith(b"\xef\xbb\xbf"):
        raise BlockedError("BOM en tete de ligne de journal")
    if b"\r" in line:
        raise BlockedError("CR present dans une ligne de journal (CRLF refuse)")
    document = parse_json_strict(line)
    _validate_event_members(document)
    if canonical_json(document) != line:
        raise BlockedError("ligne de journal non canonique")
    if document["event_hash"] != event_hash(document):
        raise BlockedError("event_hash divergent de la ligne")
    return document


def read_journal(path: Path) -> list[dict]:
    """Lit et valide la chaine complete d'un journal JSONL."""
    path = Path(path)
    if not path.exists():
        return []
    raw = path.read_bytes()
    if not raw:
        return []
    if not raw.endswith(b"\n"):
        raise BlockedError("ligne finale de journal incomplete (LF terminal absent)")
    lines = raw.split(b"\n")[:-1]
    events = []
    for line in lines:
        events.append(parse_event_line(line))
    verify_chain(events)
    return events


def verify_chain(events: list[dict]) -> dict:
    """Verifie journal_id, seq contigu, ordre physique, prev et hash courants."""
    if not events:
        return {"events": 0, "last_seq": 0, "last_event_hash": ZERO_HASH}
    journal_ids = {event["journal_id"] for event in events}
    if len(journal_ids) != 1:
        raise BlockedError("journal_id multiples: %s" % sorted(journal_ids))
    previous = ZERO_HASH
    for index, event in enumerate(events, start=1):
        if event["seq"] != index:
            raise BlockedError("seq non contigu a la ligne %d: %r" % (index, event["seq"]))
        if event["prev_event_hash"] != previous:
            raise BlockedError("prev_event_hash divergent a seq %d" % index)
        if event["event_hash"] != event_hash(event):
            raise BlockedError("event_hash divergent a seq %d" % index)
        previous = event["event_hash"]
    return {
        "events": len(events),
        "last_seq": events[-1]["seq"],
        "last_event_hash": events[-1]["event_hash"],
    }


def append_event(path: Path, event: dict) -> None:
    """Ajoute une ligne canonique, synchronisee sur disque."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    data = serialize_event(event)
    with open(path, "ab") as handle:
        handle.write(data)
        handle.flush()
        os.fsync(handle.fileno())
