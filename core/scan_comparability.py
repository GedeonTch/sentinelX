"""
core/scan_comparability.py — Pure comparability, consolidation and VERIFY assessment.

TOOL-01 L3 LOT 3. This module is a pure logic layer over the immutable types
delivered by ``core.scan_context``: no I/O, no database, no subprocess, no
network, no CLI dependency and no status mutation. Handles, tokens, requests,
receipts and pairs use object identity (``is``); value objects use field
equality. No UNKNOWN is ever converted to TRUE or FALSE.

Public surface:

* ``compare(pair, subject_port)`` — R2.2 §C.4.3 / CASE_ROWS 1..23.
* ``enrich(pair, relation, prior)`` — R2.2 §C.4.5 / ENRICH_CASES E01..E26.
* ``assess_verify_closure(*, expected, current, previous, trusted)`` — R2.2 §C.6
  / VERIFY_CASES V01..V27.

C27 (owner decision, choice C) is implemented as ``R_COMPLETENESS_CONFLICT``:
no automatic merge, the established value is kept, the observed disagreement is
exposed separately and no closure is ever deduced from the conflict alone.
C26 and C28 remain explicitly unresolved and are represented in the result
(``OWNER_DECISION_REQUIRED`` with the ``C26`` / ``C28`` blocker) without
inventing a product decision. Every return keeps ``status_effect=NONE``.

Provenance is enforced, never assumed:

* a ``BoundRelation`` accepted by ``enrich`` must carry the private issuance
  built by ``compare`` for that exact pair; a hand-built relation, a copied
  issuance with a modified result, or an issuance of another pair is refused;
* a ``PreviousConsolidatedState`` accepted by ``enrich`` must be an element of
  ``pair.chain_view.receipts`` (object identity), the latest one, and coherent
  with the previous emission and the chain token;
* ``assess_verify_closure`` requires the presented entries to be the objects
  recorded by the ``ProducerSnapshot`` (``CUR:entry`` / ``HIST:entry``), and
  the snapshot registries to be keyed by their entries' own receipts.

These checks make falsification detectable *within* the module. They are not an
in-process trust boundary: the producer of ``ProducerSnapshot``, the receipts
and the relations has to run inside the trusted coordinator (see the LOT 3
report).
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from types import MappingProxyType
from typing import Mapping, Optional, Tuple

from core.scan_context import (
    Attribution,
    AuditSessionContext,
    Compatibility,
    Completeness,
    CompletenessRelation,
    CoverageValue,
    Dominance,
    HostObservation,
    MatchValue,
    ObservationOrigin,
    ObservedPortState,
    PortObservation,
    PortProtocol,
    PortSubject,
    ScanContextBase,
    ScopeRelation,
    StateOrigin,
    Technique,
    TechniqueRelation,
    is_valid_port,
    normalize_ports,
    origin_matches_context,
    scope_contains,
)


__all__ = [
    # enums
    "ReasonCode",
    "Direction",
    "EnrichSource",
    "EnrichReason",
    "EvidenceAssessment",
    "StatusEligibility",
    "StatusEffect",
    "ClosureCheck",
    "CLOSURE_CHECKS",
    # opaque identity types
    "ChainToken",
    "CurrentReceipt",
    "HistoryReceipt",
    "ObservationHandle",
    "PortHandle",
    "PreviousConsolidatedState",
    "ChainView",
    "ObservationPair",
    "ObservationRelation",
    "BoundRelation",
    "EnrichedState",
    "ControlRequest",
    "CurrentControlEntry",
    "HistoryEntry",
    "ProducerSnapshot",
    "VerifyAssessment",
    # functions
    "compare",
    "enrich",
    "assess_verify_closure",
]


# ---------------------------------------------------------------------------
# Closed decision enums (LOT 3 only; core enums stay untouched)
# ---------------------------------------------------------------------------


class ReasonCode(str, Enum):
    R_PREVIOUS_UNKNOWN = "R_PREVIOUS_UNKNOWN"
    R_TARGET_MISMATCH = "R_TARGET_MISMATCH"
    R_PROTOCOL_MISMATCH = "R_PROTOCOL_MISMATCH"
    R_TECHNIQUE_UNKNOWN = "R_TECHNIQUE_UNKNOWN"
    R_SCOPE_UNKNOWN = "R_SCOPE_UNKNOWN"
    R_SCOPE_DISJOINT = "R_SCOPE_DISJOINT"
    R_PORT_OUT_OF_SCOPE = "R_PORT_OUT_OF_SCOPE"
    R_COMPLETENESS_UNKNOWN = "R_COMPLETENESS_UNKNOWN"
    R_TECHNIQUE_INCOMPATIBLE = "R_TECHNIQUE_INCOMPATIBLE"
    R_PORT_NOT_ATTRIBUTED = "R_PORT_NOT_ATTRIBUTED"
    R_SAME_TECHNIQUE_COMPLETE = "R_SAME_TECHNIQUE_COMPLETE"
    R_CURRENT_UPGRADE = "R_CURRENT_UPGRADE"
    R_CURRENT_DOWNGRADE = "R_CURRENT_DOWNGRADE"
    R_CURRENT_INCOMPLETE = "R_CURRENT_INCOMPLETE"
    R_PREVIOUS_INCOMPLETE = "R_PREVIOUS_INCOMPLETE"
    R_COMPLETENESS_CONFLICT = "R_COMPLETENESS_CONFLICT"
    R_COMPLETE_SIDE_UNATTRIBUTED = "R_COMPLETE_SIDE_UNATTRIBUTED"
    R_BOTH_INCOMPLETE = "R_BOTH_INCOMPLETE"


class Direction(str, Enum):
    SAME = "same"
    UPGRADE = "upgrade"
    DOWNGRADE = "downgrade"
    UNKNOWN = "unknown"


class EnrichSource(str, Enum):
    CURRENT = "CURRENT"
    PREVIOUS = "PREVIOUS"
    UNKNOWN = "UNKNOWN"
    CONFLICT = "CONFLICT"


class EnrichReason(str, Enum):
    FIRST_EXPLICIT = "FIRST_EXPLICIT"
    FIRST_NO_PROOF = "FIRST_NO_PROOF"
    QUALITY_CONFLICT = "QUALITY_CONFLICT"
    INCOMPATIBLE = "INCOMPATIBLE"
    RELATION_UNKNOWN = "RELATION_UNKNOWN"
    CURRENT_DOMINATES = "CURRENT_DOMINATES"
    CURRENT_NOT_PROVEN = "CURRENT_NOT_PROVEN"
    PREVIOUS_DOMINATES = "PREVIOUS_DOMINATES"
    EQUAL_CURRENT_NOT_PROVEN = "EQUAL_CURRENT_NOT_PROVEN"
    NO_BASE_AT_EQUAL_RANK = "NO_BASE_AT_EQUAL_RANK"
    EQUAL_SAME_STATE = "EQUAL_SAME_STATE"
    STATE_CONFLICT = "STATE_CONFLICT"
    NO_PROVEN_DOMINANCE = "NO_PROVEN_DOMINANCE"


class EvidenceAssessment(str, Enum):
    PROVEN = "PROVEN"
    NOT_PROVEN = "NOT_PROVEN"


class StatusEligibility(str, Enum):
    NOT_ELIGIBLE = "NOT_ELIGIBLE"
    OWNER_DECISION_REQUIRED = "OWNER_DECISION_REQUIRED"
    ELIGIBLE = "ELIGIBLE"


class StatusEffect(str, Enum):
    NONE = "NONE"


NONE = StatusEffect.NONE


class ClosureCheck(str, Enum):
    NOT_PORT_SCOPED_FINDING = "NOT_PORT_SCOPED_FINDING"
    CONTEXT_NOT_AUDIT_SESSION = "CONTEXT_NOT_AUDIT_SESSION"
    SESSION_MISMATCH = "SESSION_MISMATCH"
    ORIGIN_CONTEXT_MISMATCH = "ORIGIN_CONTEXT_MISMATCH"
    TARGET_MISMATCH = "TARGET_MISMATCH"
    PROTOCOL_MISMATCH = "PROTOCOL_MISMATCH"
    PORT_MISMATCH = "PORT_MISMATCH"
    PORT_OUT_OF_SCOPE = "PORT_OUT_OF_SCOPE"
    PORT_NOT_ATTRIBUTED = "PORT_NOT_ATTRIBUTED"
    STATE_NOT_EXPLICIT = "STATE_NOT_EXPLICIT"
    STATE_NOT_CLOSED = "STATE_NOT_CLOSED"
    RUN_NOT_COMPLETE = "RUN_NOT_COMPLETE"


#: The twelve checks in their contractual order (rank = index + 1).
CLOSURE_CHECKS: Tuple[ClosureCheck, ...] = tuple(ClosureCheck)


# ---------------------------------------------------------------------------
# Identity primitives: frozen, slots, eq=False -> equality/hash stay object
# identity. The caller never chooses a declarative identity.
# ---------------------------------------------------------------------------


class _Opaque:
    __slots__ = ()


def _require_type(value: object, expected: type, name: str):
    if not isinstance(value, expected):
        raise TypeError(f"{name}: expected {expected.__name__}, got {type(value).__name__}")
    return value


def _require_bool(value: object, name: str) -> bool:
    if not isinstance(value, bool):
        raise TypeError(f"{name}: expected bool, got {type(value).__name__}")
    return value


def _freeze_mapping(mapping: Mapping, key_type: type, value_type: type, name: str) -> Mapping:
    if not isinstance(mapping, Mapping):
        raise TypeError(f"{name}: expected Mapping, got {type(mapping).__name__}")
    frozen = {}
    for key, value in mapping.items():
        _require_type(key, key_type, f"{name} key")
        _require_type(value, value_type, f"{name}[{key!r}]")
        frozen[key] = value
    return MappingProxyType(frozen)


def _tuple_of(value: object, item_type: type, name: str) -> Tuple:
    if isinstance(value, (str, bytes)) or not hasattr(value, "__iter__"):
        raise TypeError(f"{name}: expected an iterable, got {type(value).__name__}")
    items = tuple(value)
    for i, item in enumerate(items):
        _require_type(item, item_type, f"{name}[{i}]")
    return items


@dataclass(frozen=True, slots=True, eq=False)
class ChainToken(_Opaque):
    """Opaque consolidation-chain token. No business field, identity only."""


@dataclass(frozen=True, slots=True, eq=False)
class CurrentReceipt(_Opaque):
    """Opaque receipt issued once for one current control completion."""


@dataclass(frozen=True, slots=True, eq=False)
class HistoryReceipt(_Opaque):
    """Opaque receipt issued once at joint production of a Finding observation."""


@dataclass(frozen=True, slots=True, eq=False)
class ObservationHandle(_Opaque):
    producer_context: ScanContextBase
    observation: object

    def __post_init__(self) -> None:
        _require_type(self.producer_context, ScanContextBase, "producer_context")
        if not isinstance(self.observation, (HostObservation, PortObservation)):
            raise TypeError(
                f"observation: expected HostObservation or PortObservation, got {type(self.observation).__name__}"
            )


# A PortHandle is an ObservationHandle whose observation is a PortObservation.
PortHandle = ObservationHandle


def _require_port_handle(value: object, name: str) -> PortHandle:
    _require_type(value, ObservationHandle, name)
    if not isinstance(value.observation, PortObservation):
        raise TypeError(f"{name}: port handle requires PortObservation, got {type(value.observation).__name__}")
    return value  # type: ignore[return-value]


def _require_port_observation(value: object, name: str) -> PortObservation:
    if not isinstance(value, PortObservation):
        raise TypeError(f"{name}: expected PortObservation, got {type(value).__name__}")
    return value


@dataclass(frozen=True, slots=True, eq=False)
class PreviousConsolidatedState(_Opaque):
    """The immutable consolidation receipt. ``value`` is never carried in
    parallel: it is always derived from ``value_from.observation.state``."""

    chain_token: ChainToken
    subject: PortSubject
    as_of: PortHandle
    value_from: PortHandle

    def __post_init__(self) -> None:
        _require_type(self.chain_token, ChainToken, "chain_token")
        _require_type(self.subject, PortSubject, "subject")
        _require_port_handle(self.as_of, "as_of")
        _require_port_handle(self.value_from, "value_from")
        if self.as_of.observation.origin.subject != self.subject:
            raise ValueError("as_of subject mismatch")
        if self.value_from.observation.origin.subject != self.subject:
            raise ValueError("value_from subject mismatch")


@dataclass(frozen=True, slots=True, eq=False)
class ChainView(_Opaque):
    chain_token: ChainToken
    emissions: Tuple[PortHandle, ...]
    receipts: Tuple[PreviousConsolidatedState, ...]

    def __post_init__(self) -> None:
        _require_type(self.chain_token, ChainToken, "chain_token")
        object.__setattr__(self, "emissions", _tuple_of(self.emissions, ObservationHandle, "emissions"))
        object.__setattr__(self, "receipts", _tuple_of(self.receipts, PreviousConsolidatedState, "receipts"))
        for i, handle in enumerate(self.emissions):
            _require_port_handle(handle, f"emissions[{i}]")


@dataclass(frozen=True, slots=True, eq=False)
class ObservationPair(_Opaque):
    chain_token: ChainToken
    previous: Optional[PortHandle]
    current: PortHandle
    diagnostic: bool
    chain_view: ChainView

    def __post_init__(self) -> None:
        _require_type(self.chain_token, ChainToken, "chain_token")
        if self.previous is not None:
            _require_port_handle(self.previous, "previous")
        _require_port_handle(self.current, "current")
        object.__setattr__(self, "diagnostic", _require_bool(self.diagnostic, "diagnostic"))
        _require_type(self.chain_view, ChainView, "chain_view")
        if self.chain_view.chain_token is not self.chain_token:
            raise ValueError("chain_view.chain_token must be identical to pair.chain_token")


@dataclass(frozen=True, slots=True)
class ObservationRelation:
    """Value object: the ten comparison dimensions, field equality."""

    target_match: MatchValue
    protocol_match: MatchValue
    port_covered_before: CoverageValue
    port_covered_now: CoverageValue
    scope_relation: ScopeRelation
    technique_relation: TechniqueRelation
    completeness_relation: CompletenessRelation
    compatibility: Compatibility
    dominance: Dominance
    reason: ReasonCode

    def __post_init__(self) -> None:
        _require_type(self.target_match, MatchValue, "target_match")
        _require_type(self.protocol_match, MatchValue, "protocol_match")
        _require_type(self.port_covered_before, CoverageValue, "port_covered_before")
        _require_type(self.port_covered_now, CoverageValue, "port_covered_now")
        _require_type(self.scope_relation, ScopeRelation, "scope_relation")
        _require_type(self.technique_relation, TechniqueRelation, "technique_relation")
        _require_type(self.completeness_relation, CompletenessRelation, "completeness_relation")
        _require_type(self.compatibility, Compatibility, "compatibility")
        _require_type(self.dominance, Dominance, "dominance")
        _require_type(self.reason, ReasonCode, "reason")


def _relation_fingerprint(result: ObservationRelation) -> Tuple[object, ...]:
    """The ten comparison dimensions, in contractual order."""
    return (
        result.target_match,
        result.protocol_match,
        result.port_covered_before,
        result.port_covered_now,
        result.scope_relation,
        result.technique_relation,
        result.completeness_relation,
        result.compatibility,
        result.dominance,
        result.reason,
    )


#: Private seal: a bare ``_Issuance(pair, fingerprint)`` is refused at build time.
_ISSUANCE_SEAL = object()


@dataclass(frozen=True, slots=True, eq=False)
class _Issuance(_Opaque):
    """Provenance marker of one ``compare`` call.

    Built only by ``compare``. It binds the relation to the exact pair object
    and to the exact ten dimensions that were computed, so a relation rebuilt
    or patched after issuance no longer matches. This detects falsification
    inside the module; it is deliberately *not* a capability against code that
    already imports this module's privates (see the trust-boundary note in the
    module docstring).
    """

    pair: ObservationPair
    fingerprint: Tuple[object, ...]
    seal: object

    def __post_init__(self) -> None:
        _require_type(self.pair, ObservationPair, "pair")
        if not isinstance(self.fingerprint, tuple):
            raise TypeError("fingerprint: expected tuple")
        if len(self.fingerprint) != 10:
            raise ValueError("fingerprint: expected the ten comparison dimensions")
        if self.seal is not _ISSUANCE_SEAL:
            raise ValueError("issuance: not produced by compare")


def _issue(pair: ObservationPair, result: ObservationRelation) -> BoundRelation:
    """Build the only kind of relation ``enrich`` accepts."""
    return BoundRelation(
        pair=pair,
        result=result,
        _issuance=_Issuance(pair, _relation_fingerprint(result), _ISSUANCE_SEAL),
    )


def _require_issuance(pair: ObservationPair, relation: BoundRelation) -> None:
    """Refuse any relation not authentically issued by ``compare`` for ``pair``.

    Cheap, non-recomputing check: it never re-runs the comparison and never
    repairs the result, it only rejects.
    """
    issuance = relation._issuance
    if issuance is None:
        raise ValueError("relation: not issued by compare (no provenance)")
    if issuance.pair is not pair:
        raise ValueError("relation: issuance belongs to another pair")
    if issuance.fingerprint != _relation_fingerprint(relation.result):
        raise ValueError("relation: result was modified after issuance")


@dataclass(frozen=True, slots=True, eq=False)
class BoundRelation(_Opaque):
    """The exact pair plus its relation, with the private issuance of ``compare``.

    Only ``compare`` builds an authentic one. ``enrich`` refuses anything else.
    """

    pair: ObservationPair
    result: ObservationRelation
    _issuance: Optional[_Issuance] = None

    def __post_init__(self) -> None:
        _require_type(self.pair, ObservationPair, "pair")
        _require_type(self.result, ObservationRelation, "result")
        if self._issuance is not None:
            _require_type(self._issuance, _Issuance, "_issuance")

    @property
    def direction(self) -> Direction:
        mapping = {
            TechniqueRelation.SAME: Direction.SAME,
            TechniqueRelation.CURRENT_UPGRADE: Direction.UPGRADE,
            TechniqueRelation.CURRENT_DOWNGRADE: Direction.DOWNGRADE,
        }
        return mapping.get(self.result.technique_relation, Direction.UNKNOWN)


@dataclass(frozen=True, slots=True, eq=False)
class EnrichedState(_Opaque):
    pair: ObservationPair
    relation: BoundRelation
    value_origin: Optional[PortHandle]
    source: EnrichSource
    projection_changed: Optional[bool]
    reason: EnrichReason
    observed_disagreement: bool
    next_receipt: Optional[PreviousConsolidatedState]

    def __post_init__(self) -> None:
        _require_type(self.pair, ObservationPair, "pair")
        _require_type(self.relation, BoundRelation, "relation")
        _require_issuance(self.pair, self.relation)
        if self.value_origin is not None:
            _require_port_handle(self.value_origin, "value_origin")
        _require_type(self.source, EnrichSource, "source")
        if self.projection_changed is not None:
            object.__setattr__(
                self, "projection_changed", _require_bool(self.projection_changed, "projection_changed")
            )
        _require_type(self.reason, EnrichReason, "reason")
        object.__setattr__(
            self, "observed_disagreement", _require_bool(self.observed_disagreement, "observed_disagreement")
        )
        if self.next_receipt is not None:
            _require_type(self.next_receipt, PreviousConsolidatedState, "next_receipt")

    @property
    def value(self) -> Optional[ObservedPortState]:
        if self.value_origin is None:
            return None
        return self.value_origin.observation.state


# ---------------------------------------------------------------------------
# VERIFY transport types
# ---------------------------------------------------------------------------

# ControlKey is a value tuple: (session_id, finding_id, target, protocol, port).
ControlKey = Tuple[str, str, str, Optional[PortProtocol], Optional[int]]


def _require_control_key(value: object, name: str) -> ControlKey:
    if not isinstance(value, tuple) or len(value) != 5:
        raise TypeError(f"{name}: expected a 5-tuple ControlKey")
    session, finding_id, target, protocol, port = value
    if not isinstance(session, str) or not session:
        raise TypeError(f"{name}.session: expected non-empty str")
    if not isinstance(finding_id, str) or not finding_id:
        raise TypeError(f"{name}.finding_id: expected non-empty str")
    if not isinstance(target, str) or not target:
        raise TypeError(f"{name}.target: expected non-empty str")
    if protocol is not None and not isinstance(protocol, PortProtocol):
        raise TypeError(f"{name}.protocol: expected PortProtocol or None")
    if port is not None and not is_valid_port(port):
        raise TypeError(f"{name}.port: expected int 1..65535 or None")
    return value  # type: ignore[return-value]


@dataclass(frozen=True, slots=True, eq=False)
class ControlRequest(_Opaque):
    key: ControlKey
    chain: ChainToken
    position: int
    initial: Optional[HistoryReceipt]

    def __post_init__(self) -> None:
        object.__setattr__(self, "key", _require_control_key(self.key, "key"))
        _require_type(self.chain, ChainToken, "chain")
        if not isinstance(self.position, int) or isinstance(self.position, bool) or self.position < 0:
            raise TypeError("position: expected a non-negative int")
        if self.initial is not None:
            _require_type(self.initial, HistoryReceipt, "initial")


@dataclass(frozen=True, slots=True, eq=False)
class CurrentControlEntry(_Opaque):
    request: ControlRequest
    key: ControlKey
    context: ScanContextBase
    handle: PortHandle
    observation: PortObservation
    receipt: CurrentReceipt

    def __post_init__(self) -> None:
        _require_type(self.request, ControlRequest, "request")
        object.__setattr__(self, "key", _require_control_key(self.key, "key"))
        _require_type(self.context, ScanContextBase, "context")
        _require_port_handle(self.handle, "handle")
        _require_port_observation(self.observation, "observation")
        _require_type(self.receipt, CurrentReceipt, "receipt")


@dataclass(frozen=True, slots=True, eq=False)
class HistoryEntry(_Opaque):
    receipt: HistoryReceipt
    key: ControlKey
    subject: PortSubject
    context: ScanContextBase
    handle: PortHandle
    observation: PortObservation
    chain: ChainToken
    position: int

    def __post_init__(self) -> None:
        _require_type(self.receipt, HistoryReceipt, "receipt")
        object.__setattr__(self, "key", _require_control_key(self.key, "key"))
        _require_type(self.subject, PortSubject, "subject")
        _require_type(self.context, ScanContextBase, "context")
        _require_port_handle(self.handle, "handle")
        _require_port_observation(self.observation, "observation")
        _require_type(self.chain, ChainToken, "chain")
        if not isinstance(self.position, int) or isinstance(self.position, bool) or self.position < 0:
            raise TypeError("position: expected a non-negative int")


@dataclass(frozen=True, slots=True, eq=False)
class ProducerSnapshot(_Opaque):
    """The trust-boundary snapshot: chosen by the independent coordinator,
    never by the caller asking for an assessment."""

    active: ControlRequest
    current: Mapping[CurrentReceipt, CurrentControlEntry]
    history: Mapping[HistoryReceipt, HistoryEntry]
    verify_pair: ObservationPair

    def __post_init__(self) -> None:
        _require_type(self.active, ControlRequest, "active")
        object.__setattr__(
            self, "current", _freeze_mapping(self.current, CurrentReceipt, CurrentControlEntry, "current")
        )
        object.__setattr__(
            self, "history", _freeze_mapping(self.history, HistoryReceipt, HistoryEntry, "history")
        )
        # Registry keys are the entries' own receipts, by object identity: a
        # snapshot cannot key an entry under a substituted or cloned receipt.
        for receipt, entry in self.current.items():
            if receipt is not entry.receipt:
                raise ValueError("current registry: key must be the entry receipt")
        for receipt, entry in self.history.items():
            if receipt is not entry.receipt:
                raise ValueError("history registry: key must be the entry receipt")
        _require_type(self.verify_pair, ObservationPair, "verify_pair")


@dataclass(frozen=True, slots=True, eq=False)
class VerifyAssessment(_Opaque):
    key: ControlKey
    observation: PortObservation
    receipt_tested: Optional[CurrentReceipt]
    checks: Tuple[MatchValue, ...]
    first_failure: Optional[int]
    provenance_reasons: Tuple[str, ...]
    relation: Optional[BoundRelation]
    evidence_assessment: EvidenceAssessment
    status_eligibility: StatusEligibility
    blockers: frozenset
    status_effect: StatusEffect

    def __post_init__(self) -> None:
        object.__setattr__(self, "key", _require_control_key(self.key, "key"))
        _require_port_observation(self.observation, "observation")
        if self.receipt_tested is not None:
            _require_type(self.receipt_tested, CurrentReceipt, "receipt_tested")
        if not isinstance(self.checks, tuple) or len(self.checks) != len(CLOSURE_CHECKS):
            raise ValueError("checks: expected exactly twelve MatchValue entries")
        for i, check in enumerate(self.checks):
            _require_type(check, MatchValue, f"checks[{i}]")
        if self.first_failure is not None and not (1 <= self.first_failure <= len(CLOSURE_CHECKS)):
            raise ValueError("first_failure: expected rank 1..12 or None")
        if not isinstance(self.provenance_reasons, tuple) or any(
            not isinstance(r, str) for r in self.provenance_reasons
        ):
            raise TypeError("provenance_reasons: expected tuple[str, ...]")
        object.__setattr__(self, "provenance_reasons", tuple(sorted(set(self.provenance_reasons))))
        if self.relation is not None:
            _require_type(self.relation, BoundRelation, "relation")
            _require_issuance(self.relation.pair, self.relation)
        _require_type(self.evidence_assessment, EvidenceAssessment, "evidence_assessment")
        _require_type(self.status_eligibility, StatusEligibility, "status_eligibility")
        if not isinstance(self.blockers, frozenset) or any(not isinstance(b, str) for b in self.blockers):
            raise TypeError("blockers: expected frozenset[str]")
        _require_type(self.status_effect, StatusEffect, "status_effect")
        if self.status_effect is not StatusEffect.NONE:
            raise ValueError("status_effect must be NONE")


# ---------------------------------------------------------------------------
# Pure helpers (total: never raise, never leave the enum domain)
# ---------------------------------------------------------------------------

_ADOPTABLE_STATES = frozenset(
    {
        ObservedPortState.OPEN,
        ObservedPortState.CLOSED,
        ObservedPortState.FILTERED,
        ObservedPortState.OPEN_OR_FILTERED,
    }
)


def _adoptable(handle: PortHandle) -> bool:
    """A value source: individually attributed, explicit origin, usable state."""
    observation = handle.observation
    assert isinstance(observation, PortObservation)
    return (
        observation.attribution is Attribution.ATTRIBUTED
        and observation.state_origin is StateOrigin.EXPLICIT_PORT_ELEMENT
        and observation.state in _ADOPTABLE_STATES
    )


def _coverage(observation: PortObservation) -> CoverageValue:
    membership = scope_contains(observation.origin.scope_signature, observation.subject_port)
    if membership is None:
        return CoverageValue.UNKNOWN
    return CoverageValue.TRUE if membership else CoverageValue.FALSE


def _scope_intervals(signature: Optional[str]) -> Optional[Tuple[Tuple[int, int], ...]]:
    """Canonical intervals, or None when the signature is absent/non-canonical."""
    if signature is None or normalize_ports(signature) != signature:
        return None
    intervals = []
    for token in signature.split(","):
        if "-" in token:
            lo_s, _, hi_s = token.partition("-")
            intervals.append((int(lo_s), int(hi_s)))
        else:
            port = int(token)
            intervals.append((port, port))
    return tuple(intervals)


def _covers(outer, inner) -> bool:
    """True iff every interval of ``inner`` fits inside one interval of ``outer``."""
    return all(any(olo <= lo and hi <= ohi for olo, ohi in outer) for lo, hi in inner)


def _scope_relation(prev: PortObservation, cur: PortObservation) -> ScopeRelation:
    prev_intervals = _scope_intervals(prev.origin.scope_signature)
    cur_intervals = _scope_intervals(cur.origin.scope_signature)
    if prev_intervals is None or cur_intervals is None:
        return ScopeRelation.UNKNOWN
    if prev_intervals == cur_intervals:
        return ScopeRelation.EQUAL
    # CURRENT_SUBSET: the current effective scope is contained in the previous one.
    if _covers(prev_intervals, cur_intervals):
        return ScopeRelation.CURRENT_SUBSET
    if _covers(cur_intervals, prev_intervals):
        return ScopeRelation.PREVIOUS_SUBSET
    overlaps = any(
        not (hi < lo2 or hi2 < lo)
        for lo, hi in prev_intervals
        for lo2, hi2 in cur_intervals
    )
    return ScopeRelation.OVERLAP if overlaps else ScopeRelation.DISJOINT


def _scope_subset(sub: object, sup: object) -> Optional[bool]:
    """True iff every interval of canonical ``sub`` fits in one interval of
    canonical ``sup``. None when either side is absent/non-canonical."""
    sub_intervals = _scope_intervals(sub)  # type: ignore[arg-type]
    sup_intervals = _scope_intervals(sup)  # type: ignore[arg-type]
    if sub_intervals is None or sup_intervals is None:
        return None
    return _covers(sup_intervals, sub_intervals)


def _applicable(technique: Technique, protocol: PortProtocol) -> bool:
    if technique in (Technique.TCP_CONNECT, Technique.TCP_SYN):
        return protocol is PortProtocol.TCP
    if technique is Technique.UDP:
        return protocol is PortProtocol.UDP
    return False


def _technique_relation(prev: PortObservation, cur: PortObservation) -> TechniqueRelation:
    prev_tech = prev.origin.technique
    cur_tech = cur.origin.technique
    protocol = cur.origin.subject.protocol
    if prev_tech is Technique.UNKNOWN or cur_tech is Technique.UNKNOWN:
        return TechniqueRelation.UNKNOWN
    if not _applicable(prev_tech, protocol) or not _applicable(cur_tech, protocol):
        return TechniqueRelation.INCOMPATIBLE
    if prev_tech is cur_tech:
        return TechniqueRelation.SAME
    if protocol is PortProtocol.TCP and prev_tech is Technique.TCP_CONNECT and cur_tech is Technique.TCP_SYN:
        return TechniqueRelation.CURRENT_UPGRADE
    if protocol is PortProtocol.TCP and prev_tech is Technique.TCP_SYN and cur_tech is Technique.TCP_CONNECT:
        return TechniqueRelation.CURRENT_DOWNGRADE
    return TechniqueRelation.INCOMPATIBLE


def _completeness_relation(prev: PortObservation, cur: PortObservation) -> CompletenessRelation:
    prev_c = prev.run_completeness
    cur_c = cur.run_completeness
    if prev_c is Completeness.UNKNOWN or cur_c is Completeness.UNKNOWN:
        return CompletenessRelation.UNKNOWN
    prev_complete = prev_c is Completeness.COMPLETE
    cur_complete = cur_c is Completeness.COMPLETE
    if prev_complete and cur_complete:
        return CompletenessRelation.BOTH_COMPLETE
    if not prev_complete and not cur_complete:
        return CompletenessRelation.BOTH_INCOMPLETE
    if not prev_complete:
        return CompletenessRelation.PREVIOUS_INCOMPLETE
    return CompletenessRelation.CURRENT_INCOMPLETE


# ---------------------------------------------------------------------------
# A. Comparison — R2.2 §C.4.3, first true guard
# ---------------------------------------------------------------------------


def compare(pair: ObservationPair, subject_port: int) -> BoundRelation:
    """Compare two immutable port observations.

    Pure: no I/O, no mutation, no access to ``state``, no status effect. Every
    cell of R2.2 §C.4.3 is a constant enum or one total helper above.
    """
    _require_type(pair, ObservationPair, "pair")
    if not is_valid_port(subject_port):
        raise ValueError("subject_port: expected int in 1..65535 (non-bool)")

    current = _require_port_handle(pair.current, "pair.current")
    prev_handle = None if pair.previous is None else _require_port_handle(pair.previous, "pair.previous")
    current_obs = _require_port_observation(current.observation, "pair.current.observation")
    prev_obs = (
        None
        if prev_handle is None
        else _require_port_observation(prev_handle.observation, "pair.previous.observation")
    )

    if current_obs.subject_port != subject_port:
        raise ValueError("pair.current.subject_port must equal subject_port")
    if prev_obs is not None and prev_obs.subject_port != subject_port:
        raise ValueError("pair.previous.subject_port must equal subject_port")

    if prev_obs is None:
        result = ObservationRelation(
            target_match=MatchValue.UNKNOWN,
            protocol_match=MatchValue.UNKNOWN,
            port_covered_before=CoverageValue.UNKNOWN,
            port_covered_now=_coverage(current_obs),
            scope_relation=ScopeRelation.UNKNOWN,
            technique_relation=TechniqueRelation.UNKNOWN,
            completeness_relation=CompletenessRelation.UNKNOWN,
            compatibility=Compatibility.UNKNOWN,
            dominance=Dominance.UNKNOWN,
            reason=ReasonCode.R_PREVIOUS_UNKNOWN,
        )
        return _issue(pair, result)

    target = (
        MatchValue.TRUE
        if prev_obs.origin.subject.target == current_obs.origin.subject.target
        else MatchValue.FALSE
    )
    protocol = (
        MatchValue.TRUE
        if prev_obs.origin.subject.protocol == current_obs.origin.subject.protocol
        else MatchValue.FALSE
    )
    cov_before = _coverage(prev_obs)
    cov_now = _coverage(current_obs)
    scope_rel = _scope_relation(prev_obs, current_obs)
    technique_rel = _technique_relation(prev_obs, current_obs)
    completeness_rel = _completeness_relation(prev_obs, current_obs)
    prev_attributed = prev_obs.attribution is Attribution.ATTRIBUTED
    cur_attributed = current_obs.attribution is Attribution.ATTRIBUTED

    def _result(
        scope: ScopeRelation,
        technique: TechniqueRelation,
        completeness: CompletenessRelation,
        compat: Compatibility,
        dominance: Dominance,
        reason: ReasonCode,
    ) -> BoundRelation:
        return _issue(
            pair,
            ObservationRelation(
                target_match=target,
                protocol_match=protocol,
                port_covered_before=cov_before,
                port_covered_now=cov_now,
                scope_relation=scope,
                technique_relation=technique,
                completeness_relation=completeness,
                compatibility=compat,
                dominance=dominance,
                reason=reason,
            ),
        )

    # 2
    if target is MatchValue.FALSE:
        return _result(
            ScopeRelation.UNKNOWN,
            TechniqueRelation.UNKNOWN,
            completeness_rel,
            Compatibility.NOT_COMPARABLE,
            Dominance.NEITHER,
            ReasonCode.R_TARGET_MISMATCH,
        )
    # 3
    if protocol is MatchValue.FALSE:
        return _result(
            ScopeRelation.UNKNOWN,
            TechniqueRelation.INCOMPATIBLE,
            completeness_rel,
            Compatibility.NOT_COMPARABLE,
            Dominance.NEITHER,
            ReasonCode.R_PROTOCOL_MISMATCH,
        )
    # 4
    if technique_rel is TechniqueRelation.UNKNOWN:
        return _result(
            scope_rel,
            technique_rel,
            completeness_rel,
            Compatibility.UNKNOWN,
            Dominance.UNKNOWN,
            ReasonCode.R_TECHNIQUE_UNKNOWN,
        )
    # 5
    if scope_rel is ScopeRelation.UNKNOWN:
        return _result(
            scope_rel,
            technique_rel,
            completeness_rel,
            Compatibility.UNKNOWN,
            Dominance.UNKNOWN,
            ReasonCode.R_SCOPE_UNKNOWN,
        )
    # 6
    if scope_rel is ScopeRelation.DISJOINT:
        return _result(
            scope_rel,
            technique_rel,
            completeness_rel,
            Compatibility.INSUFFICIENT,
            Dominance.UNKNOWN,
            ReasonCode.R_SCOPE_DISJOINT,
        )
    # 7
    if cov_before is CoverageValue.FALSE or cov_now is CoverageValue.FALSE:
        return _result(
            scope_rel,
            technique_rel,
            completeness_rel,
            Compatibility.INSUFFICIENT,
            Dominance.UNKNOWN,
            ReasonCode.R_PORT_OUT_OF_SCOPE,
        )
    # 8
    if completeness_rel is CompletenessRelation.UNKNOWN:
        return _result(
            scope_rel,
            technique_rel,
            CompletenessRelation.UNKNOWN,
            Compatibility.UNKNOWN,
            Dominance.UNKNOWN,
            ReasonCode.R_COMPLETENESS_UNKNOWN,
        )
    # 9
    if technique_rel is TechniqueRelation.INCOMPATIBLE:
        return _result(
            scope_rel,
            technique_rel,
            completeness_rel,
            Compatibility.NOT_COMPARABLE,
            Dominance.NEITHER,
            ReasonCode.R_TECHNIQUE_INCOMPATIBLE,
        )

    if completeness_rel is CompletenessRelation.BOTH_COMPLETE:
        # 10
        if not prev_attributed or not cur_attributed:
            return _result(
                scope_rel,
                technique_rel,
                completeness_rel,
                Compatibility.INSUFFICIENT,
                Dominance.UNKNOWN,
                ReasonCode.R_PORT_NOT_ATTRIBUTED,
            )
        # 11
        if technique_rel is TechniqueRelation.SAME:
            return _result(
                scope_rel,
                technique_rel,
                completeness_rel,
                Compatibility.COMPARABLE,
                Dominance.EQUAL,
                ReasonCode.R_SAME_TECHNIQUE_COMPLETE,
            )
        # 12
        if technique_rel is TechniqueRelation.CURRENT_UPGRADE:
            return _result(
                scope_rel,
                technique_rel,
                completeness_rel,
                Compatibility.COMPARABLE,
                Dominance.CURRENT_DOMINATES,
                ReasonCode.R_CURRENT_UPGRADE,
            )
        # 13
        return _result(
            scope_rel,
            technique_rel,
            completeness_rel,
            Compatibility.COMPARABLE,
            Dominance.PREVIOUS_DOMINATES,
            ReasonCode.R_CURRENT_DOWNGRADE,
        )

    # 18
    if completeness_rel is CompletenessRelation.BOTH_INCOMPLETE:
        return _result(
            scope_rel,
            technique_rel,
            completeness_rel,
            Compatibility.INSUFFICIENT,
            Dominance.NEITHER,
            ReasonCode.R_BOTH_INCOMPLETE,
        )

    # After 13: only one side complete. Compatibility is always INSUFFICIENT.
    if completeness_rel is CompletenessRelation.CURRENT_INCOMPLETE:
        if prev_attributed and cur_attributed:
            # 15 — C27: conflict, no dominance, no merge.
            return _result(
                scope_rel,
                technique_rel,
                completeness_rel,
                Compatibility.INSUFFICIENT,
                Dominance.UNKNOWN,
                ReasonCode.R_COMPLETENESS_CONFLICT,
            )
        if prev_attributed:
            # 14
            return _result(
                scope_rel,
                technique_rel,
                completeness_rel,
                Compatibility.INSUFFICIENT,
                Dominance.PREVIOUS_DOMINATES,
                ReasonCode.R_CURRENT_INCOMPLETE,
            )
        if cur_attributed:
            # 23
            return _result(
                scope_rel,
                technique_rel,
                completeness_rel,
                Compatibility.INSUFFICIENT,
                Dominance.UNKNOWN,
                ReasonCode.R_COMPLETE_SIDE_UNATTRIBUTED,
            )
        # 21
        return _result(
            scope_rel,
            technique_rel,
            completeness_rel,
            Compatibility.INSUFFICIENT,
            Dominance.NEITHER,
            ReasonCode.R_PORT_NOT_ATTRIBUTED,
        )

    # CompletenessRelation.PREVIOUS_INCOMPLETE
    if prev_attributed and cur_attributed:
        # 17 — C27: conflict, no dominance, no merge.
        return _result(
            scope_rel,
            technique_rel,
            completeness_rel,
            Compatibility.INSUFFICIENT,
            Dominance.UNKNOWN,
            ReasonCode.R_COMPLETENESS_CONFLICT,
        )
    if cur_attributed:
        # 16
        return _result(
            scope_rel,
            technique_rel,
            completeness_rel,
            Compatibility.INSUFFICIENT,
            Dominance.CURRENT_DOMINATES,
            ReasonCode.R_PREVIOUS_INCOMPLETE,
        )
    if prev_attributed:
        # 22
        return _result(
            scope_rel,
            technique_rel,
            completeness_rel,
            Compatibility.INSUFFICIENT,
            Dominance.UNKNOWN,
            ReasonCode.R_COMPLETE_SIDE_UNATTRIBUTED,
        )
    # 20
    return _result(
        scope_rel,
        technique_rel,
        completeness_rel,
        Compatibility.INSUFFICIENT,
        Dominance.NEITHER,
        ReasonCode.R_PORT_NOT_ATTRIBUTED,
    )


# ---------------------------------------------------------------------------
# B. Consolidation — R2.2 §C.4.5 / ENRICH_CASES E01..E26
# ---------------------------------------------------------------------------


def _identity_index(sequence, target) -> Optional[int]:
    for index, item in enumerate(sequence):
        if item is target:
            return index
    return None


def _validate_enrichment(pair: ObservationPair, relation: BoundRelation, prior) -> None:
    """Raise ``ValueError`` on any inconsistency, before reading dominance."""
    if pair.diagnostic:
        raise ValueError("diagnostic pair is not consolidable")
    if relation.pair is not pair:
        raise ValueError("relation.pair must be identical to pair")
    _require_issuance(pair, relation)

    current = pair.current
    current_obs = current.observation
    emissions = pair.chain_view.emissions
    if not emissions or emissions[-1] is not current:
        raise ValueError("pair.current must be the last emission of the chain")

    previous = pair.previous
    if previous is not None:
        index = _identity_index(emissions, previous)
        if index is None:
            raise ValueError("pair.previous must belong to the chain")
        if index != len(emissions) - 2:
            raise ValueError("pair.previous must be the emission immediately before current")
        if previous.observation.origin.subject != current_obs.origin.subject:
            raise ValueError("previous and current subjects must be identical")

    if prior is None:
        return

    if previous is None:
        raise ValueError("a consolidation receipt requires a previous observation")
    if prior.chain_token is not pair.chain_token:
        raise ValueError("receipt chain_token must be identical to pair.chain_token")
    receipts = pair.chain_view.receipts
    receipt_index = _identity_index(receipts, prior)
    if receipt_index is None:
        raise ValueError("receipt is absent from the chain journal")
    if receipt_index != len(receipts) - 1:
        raise ValueError("receipt is not the latest receipt of the chain journal")
    if prior.as_of is not previous:
        raise ValueError("receipt as_of must be the pair previous handle")
    prev_subject = previous.observation.origin.subject
    if prior.subject != prev_subject:
        raise ValueError("receipt subject mismatch")
    value_index = _identity_index(emissions, prior.value_from)
    prev_index = _identity_index(emissions, previous)
    if value_index is None or prev_index is None or value_index > prev_index:
        raise ValueError("receipt value_from is not an earlier emission of this chain")
    if prior.value_from.observation.origin.subject != prior.subject:
        raise ValueError("receipt value_from subject mismatch")
    if not _adoptable(prior.value_from):
        raise ValueError("receipt value_from is not adoptable")


def enrich(pair: ObservationPair, relation: BoundRelation, prior: Optional[PreviousConsolidatedState]) -> EnrichedState:
    """Consolidate a compared pair. Pure, no I/O, no status effect.

    C27 (choice C): ``R_COMPLETENESS_CONFLICT`` never merges — the established
    value is kept, ``observed_disagreement`` exposes the divergence and no
    closure is inferred. Nothing is ever transferred from one Finding to
    another: the value always comes from the handle's own observation.
    """
    _require_type(pair, ObservationPair, "pair")
    _require_type(relation, BoundRelation, "relation")
    if prior is not None:
        _require_type(prior, PreviousConsolidatedState, "prior")
    _validate_enrichment(pair, relation, prior)

    current = pair.current
    current_obs = _require_port_observation(current.observation, "pair.current.observation")
    previous = pair.previous
    prev_obs = None if previous is None else _require_port_observation(previous.observation, "pair.previous.observation")

    # B, the starting value: receipt origin, else an adoptable previous, else none.
    base = None
    if prior is not None:
        base = prior.value_from
    elif previous is not None and _adoptable(previous):
        base = previous

    prev_adoptable = previous is not None and _adoptable(previous)
    cur_adoptable = _adoptable(current)

    raw_disagreement = (
        prev_adoptable and cur_adoptable and prev_obs.state is not current_obs.state
    )
    consolidated_disagreement = (
        prev_adoptable and base is not None and base.observation.state is not prev_obs.state
    )
    observed_disagreement = bool(raw_disagreement or consolidated_disagreement)

    result = relation.result
    value_origin: Optional[PortHandle]
    source: EnrichSource
    reason: EnrichReason

    def _keep(handle: Optional[PortHandle], why: EnrichReason, conflict: bool = False):
        nonlocal value_origin, source, reason
        value_origin = handle
        if handle is None:
            source = EnrichSource.UNKNOWN
        elif conflict:
            source = EnrichSource.CONFLICT
        else:
            source = EnrichSource.PREVIOUS
        reason = why

    # 1 — no previous observation at all.
    if previous is None:
        if cur_adoptable:
            value_origin, source, reason = current, EnrichSource.CURRENT, EnrichReason.FIRST_EXPLICIT
        else:
            value_origin, source, reason = None, EnrichSource.UNKNOWN, EnrichReason.FIRST_NO_PROOF
    # 2 — C27 conflict: keep, never merge.
    elif result.reason is ReasonCode.R_COMPLETENESS_CONFLICT:
        _keep(base, EnrichReason.QUALITY_CONFLICT)
    # 3 — not comparable / relation unknown.
    elif result.compatibility is Compatibility.NOT_COMPARABLE:
        _keep(base, EnrichReason.INCOMPATIBLE)
    elif result.compatibility is Compatibility.UNKNOWN:
        _keep(base, EnrichReason.RELATION_UNKNOWN)
    # 4 — proven dominance.
    elif result.dominance is Dominance.CURRENT_DOMINATES:
        if cur_adoptable:
            value_origin, source, reason = current, EnrichSource.CURRENT, EnrichReason.CURRENT_DOMINATES
        else:
            _keep(base, EnrichReason.CURRENT_NOT_PROVEN)
    elif result.dominance is Dominance.PREVIOUS_DOMINATES:
        _keep(base, EnrichReason.PREVIOUS_DOMINATES)
    # 5 — equal rank.
    elif result.dominance is Dominance.EQUAL:
        if not cur_adoptable:
            _keep(base, EnrichReason.EQUAL_CURRENT_NOT_PROVEN)
        elif base is None:
            _keep(None, EnrichReason.NO_BASE_AT_EQUAL_RANK)
        elif base.observation.state is current_obs.state:
            _keep(base, EnrichReason.EQUAL_SAME_STATE)
        else:
            _keep(base, EnrichReason.STATE_CONFLICT, conflict=True)
    # 6 — anything else.
    else:
        _keep(base, EnrichReason.NO_PROVEN_DOMINANCE)

    projected = None if value_origin is None else value_origin.observation.state
    receipt_value = None if prior is None else prior.value_from.observation.state
    projection_changed = projected is not receipt_value

    next_receipt = None
    if value_origin is not None:
        next_receipt = PreviousConsolidatedState(
            chain_token=pair.chain_token,
            subject=value_origin.observation.origin.subject,
            as_of=current,
            value_from=value_origin,
        )

    return EnrichedState(
        pair=pair,
        relation=relation,
        value_origin=value_origin,
        source=source,
        projection_changed=projection_changed,
        reason=reason,
        observed_disagreement=observed_disagreement,
        next_receipt=next_receipt,
    )


# ---------------------------------------------------------------------------
# C. VERIFY assessment — R2.2 §C.6 / VERIFY_CASES V01..V27
# ---------------------------------------------------------------------------


def _lookup_identity(registry: Mapping, token) -> Optional[object]:
    """Registry lookup by object identity, never by field equality."""
    for key, entry in registry.items():
        if key is token:
            return entry
    return None


def _check_port_is_closed(state: ObservedPortState) -> MatchValue:
    if state is ObservedPortState.CLOSED:
        return MatchValue.TRUE
    if state is ObservedPortState.UNAVAILABLE:
        # Unknown state: never converted to FALSE.
        return MatchValue.UNKNOWN
    return MatchValue.FALSE


def _evaluate_intrinsic_checks(key: ControlKey, context: ScanContextBase, observation: PortObservation):
    """The twelve ternary checks, in contractual order, collected without
    short-circuit. Absent data yields UNKNOWN, never an implicit FALSE."""
    _, _, target, protocol, port = key
    origin = observation.origin
    subject = origin.subject

    checks = []

    # 1 — port-scoped Finding (TCP + valid port).
    checks.append(
        MatchValue.TRUE
        if protocol is PortProtocol.TCP and is_valid_port(port)
        else MatchValue.FALSE
    )

    # 2 — audit-session context.
    is_audit = isinstance(context, AuditSessionContext)
    checks.append(MatchValue.TRUE if is_audit else MatchValue.FALSE)

    # 3 — same audit session identifier.
    if is_audit:
        checks.append(MatchValue.TRUE if context.session_id == key[0] else MatchValue.FALSE)
    else:
        checks.append(MatchValue.UNKNOWN)

    # 4 — origin faithful to the context and an effective TCP technique proven.
    effective_tcp = context.technique_effective in (Technique.TCP_SYN, Technique.TCP_CONNECT)
    checks.append(
        MatchValue.TRUE
        if effective_tcp and origin_matches_context(origin, context)
        else MatchValue.FALSE
    )

    # 5 — same canonical target.
    checks.append(MatchValue.TRUE if subject.target == target else MatchValue.FALSE)

    # 6 — same known protocol.
    if protocol is None:
        checks.append(MatchValue.UNKNOWN)
    else:
        checks.append(MatchValue.TRUE if subject.protocol is protocol else MatchValue.FALSE)

    # 7 — same port as the key.
    if not is_valid_port(port):
        checks.append(MatchValue.UNKNOWN)
    else:
        checks.append(MatchValue.TRUE if subject.port == port else MatchValue.FALSE)

    # 8 — port inside both the requested and effective scopes of the control.
    if not is_valid_port(port):
        checks.append(MatchValue.UNKNOWN)
    else:
        in_requested = scope_contains(context.requested_scope, port)
        in_effective = scope_contains(context.effective_scope, port)
        if in_requested is None or in_effective is None:
            checks.append(MatchValue.UNKNOWN)
        else:
            checks.append(MatchValue.TRUE if (in_requested and in_effective) else MatchValue.FALSE)

    # 9 — individually attributed.
    checks.append(
        MatchValue.TRUE if observation.attribution is Attribution.ATTRIBUTED else MatchValue.FALSE
    )

    # 10 — explicit port-element origin.
    checks.append(
        MatchValue.TRUE if observation.state_origin is StateOrigin.EXPLICIT_PORT_ELEMENT else MatchValue.FALSE
    )

    # 11 — closed state.
    checks.append(_check_port_is_closed(observation.state))

    # 12 — run complete, on both the observation and its context.
    if (
        observation.run_completeness is Completeness.COMPLETE
        and context.completeness is Completeness.COMPLETE
    ):
        checks.append(MatchValue.TRUE)
    elif (
        observation.run_completeness is Completeness.UNKNOWN
        or context.completeness is Completeness.UNKNOWN
    ):
        checks.append(MatchValue.UNKNOWN)
    else:
        checks.append(MatchValue.FALSE)

    return tuple(checks)


def _closure_supports_eligibility(relation: BoundRelation, previous: PortHandle, current: PortHandle) -> bool:
    """Structurally comparable AND locally usable. Never sufficient alone."""
    result = relation.result
    return (
        result.compatibility is Compatibility.COMPARABLE
        and result.target_match is MatchValue.TRUE
        and result.protocol_match is MatchValue.TRUE
        and result.port_covered_before is CoverageValue.TRUE
        and result.port_covered_now is CoverageValue.TRUE
        and result.scope_relation not in (ScopeRelation.UNKNOWN, ScopeRelation.DISJOINT)
        and result.completeness_relation is CompletenessRelation.BOTH_COMPLETE
        and result.technique_relation
        in (
            TechniqueRelation.SAME,
            TechniqueRelation.CURRENT_UPGRADE,
            TechniqueRelation.CURRENT_DOWNGRADE,
        )
        and _adoptable(previous)
        and _adoptable(current)
    )


def assess_verify_closure(
    *,
    expected: ControlRequest,
    current: CurrentControlEntry,
    previous: Optional[HistoryEntry],
    trusted: ProducerSnapshot,
) -> VerifyAssessment:
    """Assess whether the available evidence satisfies the technical
    conditions of VERIFY for one port Finding. Pure, ``status_effect=NONE``.

    The twelve ternary checks are evaluated against the expected key and the
    facts attested by the trust-boundary snapshot. C26 (no history) and C28
    (CONNECT->SYN) stay explicitly unresolved: they are represented as
    ``OWNER_DECISION_REQUIRED`` with their blocker, never decided here.
    """
    _require_type(expected, ControlRequest, "expected")
    _require_type(current, CurrentControlEntry, "current")
    if previous is not None:
        _require_type(previous, HistoryEntry, "previous")
    _require_type(trusted, ProducerSnapshot, "trusted")

    key = expected.key
    reasons = set()
    blockers = set()

    # --- current liaison ---------------------------------------------------
    recorded_current = _lookup_identity(trusted.current, current.receipt)
    current_attested = recorded_current is not None
    if recorded_current is None:
        # Unknown issuer: never deduced from the presented fields.
        reasons.add("CUR:issuer")
    else:
        before = len(reasons)
        if current.key[1] != recorded_current.key[1]:
            reasons.add("CUR:Finding")
        if current.key[0] != recorded_current.key[0]:
            reasons.add("CUR:session")
        if current.context is not recorded_current.context:
            reasons.add("CUR:context")
        if current.observation is not recorded_current.observation:
            reasons.add("CUR:observation")
        if current.handle is not recorded_current.handle:
            reasons.add("CUR:ref")
        if current.request is not expected or recorded_current.request is not expected:
            reasons.add("CUR:request")
        if trusted.active is not expected:
            reasons.add("CUR:request")
        if recorded_current.key != key:
            reasons.add("CUR:request")
        if recorded_current.handle.producer_context is not recorded_current.context:
            reasons.add("CUR:context")
        if recorded_current.handle.observation is not recorded_current.observation:
            reasons.add("CUR:observation")
        if recorded_current.receipt is not current.receipt:
            # Defensive: the registry is keyed by the entry's own receipt.
            reasons.add("CUR:entry")
        elif current is not recorded_current and len(reasons) == before:
            # Perfect clone: every attested fact is identical, the object is not.
            reasons.add("CUR:entry")
        current_attested = not reasons

    # --- attested facts ----------------------------------------------------
    if recorded_current is not None:
        facts_context = recorded_current.context
        facts_observation = recorded_current.observation
        attested_handle = recorded_current.handle
    else:
        facts_context = current.context
        facts_observation = current.observation
        attested_handle = current.handle

    checks = _evaluate_intrinsic_checks(key, facts_context, facts_observation)
    intrinsic_ok = all(check is MatchValue.TRUE for check in checks)
    first_failure = next(
        (index + 1 for index, check in enumerate(checks) if check is not MatchValue.TRUE), None
    )
    for index, check in enumerate(checks):
        if check is MatchValue.FALSE:
            blockers.add(CLOSURE_CHECKS[index].value)
        elif check is MatchValue.UNKNOWN:
            # The check keeps its own blocker, its rank is exposed separately and
            # UNKNOWN is never folded into TRUE or FALSE.
            blockers.add(CLOSURE_CHECKS[index].value)
            blockers.add(f"CHECK_UNKNOWN:{index + 1}")

    # --- history liaison ---------------------------------------------------
    history_ok = True
    recorded_history = None
    if previous is None:
        if expected.initial is not None:
            # Initial declared but the entry is missing: ref, never C26.
            reasons.add("HIST:ref")
            history_ok = False
    else:
        history_before = len(reasons)
        if previous.receipt is not expected.initial:
            reasons.add("HIST:ref")
            history_ok = False
        recorded_history = _lookup_identity(trusted.history, previous.receipt)
        if recorded_history is None:
            reasons.add("HIST:issuer")
            history_ok = False
        else:
            if previous.key[1] != recorded_history.key[1]:
                reasons.add("HIST:Finding")
                history_ok = False
            if previous.key[0] != recorded_history.key[0]:
                reasons.add("HIST:session")
                history_ok = False
            if previous.subject != recorded_history.subject:
                reasons.add("HIST:subject")
                history_ok = False
            if previous.context is not recorded_history.context:
                reasons.add("HIST:context")
                history_ok = False
            if previous.observation is not recorded_history.observation:
                reasons.add("HIST:observation")
                history_ok = False
            if previous.handle is not recorded_history.handle:
                reasons.add("HIST:ref")
                history_ok = False
            if previous.context.completeness is not recorded_history.context.completeness:
                reasons.add("HIST:completeness")
                history_ok = False
            if previous.chain is not expected.chain or recorded_history.chain is not expected.chain:
                reasons.add("HIST:order")
                history_ok = False
            if previous.position >= expected.position or recorded_history.position >= expected.position:
                reasons.add("HIST:order")
                history_ok = False
            # registered row vs the active request
            if recorded_history.key[1] != key[1]:
                reasons.add("HIST:Finding")
                history_ok = False
            if recorded_history.key[0] != key[0]:
                reasons.add("HIST:session")
                history_ok = False
            if recorded_history.subject != facts_observation.origin.subject:
                reasons.add("HIST:subject")
                history_ok = False
            if recorded_history.handle.producer_context is not recorded_history.context:
                reasons.add("HIST:context")
                history_ok = False
            if recorded_history.handle.observation is not recorded_history.observation:
                reasons.add("HIST:observation")
                history_ok = False
            if recorded_history.receipt is not previous.receipt:
                reasons.add("HIST:entry")
                history_ok = False
            elif previous is not recorded_history and len(reasons) == history_before:
                # Perfect clone: identical attested facts, distinct object.
                reasons.add("HIST:entry")
                history_ok = False

    # --- relation (only when both liaisons are valid) ----------------------
    relation: Optional[BoundRelation] = None
    if current_attested and history_ok and previous is not None and is_valid_port(key[4]):
        pair = trusted.verify_pair
        if (
            pair.current is attested_handle
            and pair.previous is recorded_history.handle
            and pair.current.observation.origin.subject == pair.previous.observation.origin.subject
        ):
            relation = compare(pair, key[4])
        else:
            reasons.add("CUR:ref")
            history_ok = False

    if relation is not None:
        result = relation.result
        if result.technique_relation is TechniqueRelation.CURRENT_DOWNGRADE:
            blockers.add("DOWN")
        if result.technique_relation is TechniqueRelation.CURRENT_UPGRADE:
            blockers.add("D07")
        if result.reason is ReasonCode.R_COMPLETENESS_CONFLICT:
            blockers.add("QUALITY_C27")
        if result.compatibility is not Compatibility.COMPARABLE:
            blockers.add(f"REL:{result.reason.value}")
        if not _adoptable(relation.pair.previous) or not _adoptable(relation.pair.current):
            blockers.add("LOCAL")

    # --- requested-scope inclusion (independent of dominance) --------------
    inclusion = MatchValue.UNKNOWN
    if relation is not None:
        current_requested = facts_context.requested_scope
        previous_requested = recorded_history.context.requested_scope
        subset = _scope_subset(current_requested, previous_requested)
        if subset is None:
            inclusion = MatchValue.UNKNOWN
            blockers.add("REQUEST_SCOPE_UNKNOWN")
        elif subset:
            inclusion = MatchValue.TRUE
        else:
            inclusion = MatchValue.FALSE
            blockers.add("REQUEST_SCOPE_EXCEEDS_INITIAL")

    # CUR:/HIST: causes are proof blockers as well as provenance reasons.
    blockers |= reasons

    # --- evidence ----------------------------------------------------------
    evidence = (
        EvidenceAssessment.PROVEN
        if (intrinsic_ok and current_attested)
        else EvidenceAssessment.NOT_PROVEN
    )

    # --- verdict, first applicable priority --------------------------------
    if not intrinsic_ok or not current_attested or not history_ok:
        eligibility = StatusEligibility.NOT_ELIGIBLE
    elif previous is None:
        # C26 explicitly unresolved: no history means no owner decision taken.
        blockers.add("C26")
        eligibility = StatusEligibility.OWNER_DECISION_REQUIRED
    elif relation is None or not _closure_supports_eligibility(
        relation, relation.pair.previous, relation.pair.current
    ):
        eligibility = StatusEligibility.NOT_ELIGIBLE
    elif relation.result.technique_relation is TechniqueRelation.CURRENT_DOWNGRADE:
        eligibility = StatusEligibility.NOT_ELIGIBLE
    elif relation.result.reason is ReasonCode.R_COMPLETENESS_CONFLICT:
        eligibility = StatusEligibility.NOT_ELIGIBLE
    elif inclusion is not MatchValue.TRUE:
        eligibility = StatusEligibility.NOT_ELIGIBLE
    elif relation.result.technique_relation is TechniqueRelation.CURRENT_UPGRADE:
        # C28 explicitly unresolved: D-07 always forbids automatic closure.
        blockers.add("C28")
        eligibility = StatusEligibility.OWNER_DECISION_REQUIRED
    else:
        eligibility = StatusEligibility.ELIGIBLE

    return VerifyAssessment(
        key=key,
        observation=facts_observation,
        receipt_tested=current.receipt,
        checks=checks,
        first_failure=first_failure,
        provenance_reasons=tuple(reasons),
        relation=relation,
        evidence_assessment=evidence,
        status_eligibility=eligibility,
        blockers=frozenset(blockers),
        status_effect=StatusEffect.NONE,
    )
