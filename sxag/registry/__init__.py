"""sxag/registry — SXAG Lot 3 : Version & Compatibility Registry.

API publique minimale. Aucune ecriture n'est declenchee a l'import.
"""

from .canonical import BlockedError, canonical_json, parse_json_strict, sha256_hex
from .catalog import (
    ENTITIES,
    apply_operations,
    empty_state,
    parse_catalog,
    serialize_catalog,
    state_digest,
    validate_record,
)
from .events import (
    EVENT_MEMBERS,
    ZERO_HASH,
    build_event,
    event_hash,
    parse_event_line,
    read_journal,
    serialize_event,
    verify_chain,
)
from .registry import Registry, ReplayResult
from .roles import ROLE_NAMES, require_independent_reviewer, validate_assignment
from .runresult import TUPLE_MEMBERS, validate_run_result

__all__ = [
    "BlockedError",
    "Registry",
    "ReplayResult",
    "ENTITIES",
    "EVENT_MEMBERS",
    "ROLE_NAMES",
    "TUPLE_MEMBERS",
    "ZERO_HASH",
    "apply_operations",
    "build_event",
    "canonical_json",
    "empty_state",
    "event_hash",
    "parse_catalog",
    "parse_event_line",
    "parse_json_strict",
    "read_journal",
    "require_independent_reviewer",
    "serialize_catalog",
    "serialize_event",
    "sha256_hex",
    "state_digest",
    "validate_assignment",
    "validate_record",
    "validate_run_result",
    "verify_chain",
]
