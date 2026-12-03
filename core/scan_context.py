"""
core/scan_context.py — Immutable scan context, subjects, observations and scopes

TOOL-01 L3 lot 1: pure types only. No I/O, no persistence, no sqlite3, no print().

Rules enforced here:
- All types are @dataclass(frozen=True, slots=True)
- No field exposes a list/dict/set; tuples, frozensets and MappingProxyType only
- Defensive copies of producer-owned collections; identity of immutable
  objects (contexts, observations) is preserved by strong reference, never
  re-created
- Scope signatures are canonical interval strings; membership is evaluated by
  intervals, never by expanding to a list of ports
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from types import MappingProxyType
from typing import Mapping, Optional, Tuple, Union


# ---------------------------------------------------------------------------
# Enums — closed sets (R2.2 §C.3.1)
# ---------------------------------------------------------------------------


class PortProtocol(str, Enum):
    TCP = "tcp"
    UDP = "udp"


class Technique(str, Enum):
    TCP_CONNECT = "tcp_connect"
    TCP_SYN = "tcp_syn"
    UDP = "udp"
    OS = "os"
    DISCOVERY = "discovery"
    UNKNOWN = "unknown"


class Completeness(str, Enum):
    COMPLETE = "complete"
    INCOMPLETE = "incomplete"
    FAILED = "failed"
    TIMEOUT = "timeout"
    CANCELLED = "cancelled"
    UNKNOWN = "unknown"


class ObservedPortState(str, Enum):
    OPEN = "open"
    CLOSED = "closed"
    FILTERED = "filtered"
    OPEN_OR_FILTERED = "open_or_filtered"
    NOT_OBSERVED = "not_observed"
    UNAVAILABLE = "unavailable"


class HostState(str, Enum):
    UP = "up"
    DOWN = "down"
    UNKNOWN = "unknown"


class OsOutcome(str, Enum):
    MATCHED = "matched"
    NO_MATCH = "no_match"
    NOT_ATTEMPTED = "not_attempted"


class Attribution(str, Enum):
    ATTRIBUTED = "attributed"
    NOT_LISTED = "not_listed"
    AMBIGUOUS = "ambiguous"
    NOT_REQUESTED = "not_requested"


class StateOrigin(str, Enum):
    EXPLICIT_PORT_ELEMENT = "explicit_port_element"
    EXTRA_PORTS_AGGREGATE = "extra_ports_aggregate"
    ABSENT = "absent"


class TargetPresence(str, Enum):
    UP = "up"
    DOWN = "down"
    ABSENT = "absent"
    AMBIGUOUS = "ambiguous"
    UNKNOWN = "unknown"


class MatchValue(str, Enum):
    TRUE = "true"
    FALSE = "false"
    UNKNOWN = "unknown"


class CoverageValue(str, Enum):
    TRUE = "true"
    FALSE = "false"
    UNKNOWN = "unknown"


class ScopeRelation(str, Enum):
    EQUAL = "equal"
    CURRENT_SUBSET = "current_subset"
    PREVIOUS_SUBSET = "previous_subset"
    OVERLAP = "overlap"
    DISJOINT = "disjoint"
    UNKNOWN = "unknown"


class TechniqueRelation(str, Enum):
    SAME = "same"
    CURRENT_UPGRADE = "current_upgrade"
    CURRENT_DOWNGRADE = "current_downgrade"
    INCOMPATIBLE = "incompatible"
    UNKNOWN = "unknown"


class CompletenessRelation(str, Enum):
    BOTH_COMPLETE = "both_complete"
    PREVIOUS_INCOMPLETE = "previous_incomplete"
    CURRENT_INCOMPLETE = "current_incomplete"
    BOTH_INCOMPLETE = "both_incomplete"
    UNKNOWN = "unknown"


class Compatibility(str, Enum):
    COMPARABLE = "comparable"
    NOT_COMPARABLE = "not_comparable"
    INSUFFICIENT = "insufficient"
    UNKNOWN = "unknown"


class Dominance(str, Enum):
    CURRENT_DOMINATES = "current_dominates"
    PREVIOUS_DOMINATES = "previous_dominates"
    EQUAL = "equal"
    NEITHER = "neither"
    UNKNOWN = "unknown"


# ---------------------------------------------------------------------------
# Validation helpers
# ---------------------------------------------------------------------------

MIN_PORT = 1
MAX_PORT = 65535

_MUTABLE_TYPES = (list, dict, set, bytearray)


def is_valid_port(port: object) -> bool:
    """A valid port is a non-boolean int in 1..65535. No sentinel values."""
    return isinstance(port, int) and not isinstance(port, bool) and MIN_PORT <= port <= MAX_PORT


def _ensure_deeply_immutable(value: object, path: str = "value") -> None:
    """Reject any mutable container, even nested inside a tuple."""
    if isinstance(value, _MUTABLE_TYPES):
        raise TypeError(f"{path}: mutable container {type(value).__name__} is not allowed")
    if isinstance(value, MappingProxyType):
        return
    if isinstance(value, tuple):
        for i, item in enumerate(value):
            _ensure_deeply_immutable(item, f"{path}[{i}]")


def _require_str(value: object, name: str, allow_empty: bool = False) -> str:
    if not isinstance(value, str) or (not allow_empty and not value):
        raise TypeError(f"{name}: expected {'non-empty ' if not allow_empty else ''}str, got {type(value).__name__}")
    return value


def _require_enum(value: object, enum_cls: type, name: str):
    if not isinstance(value, enum_cls):
        raise TypeError(f"{name}: expected {enum_cls.__name__}, got {type(value).__name__}")
    return value


def _require_datetime(value: object, name: str) -> datetime:
    if not isinstance(value, datetime):
        raise TypeError(f"{name}: expected datetime, got {type(value).__name__}")
    return value


def _canonical_scope_or_none(value: object, name: str) -> Optional[str]:
    if value is None:
        return None
    _require_str(value, name)
    if normalize_ports(value) != value:
        raise ValueError(f"{name}: scope signature must be canonical (normalize_ports(sig) == sig), got {value!r}")
    return value


def _tuple_of(value: object, name: str, item_check) -> Tuple:
    """Defensive copy: any iterable producer-owned collection becomes a new tuple."""
    if isinstance(value, (str, bytes)) or not hasattr(value, "__iter__"):
        raise TypeError(f"{name}: expected an iterable of immutable items, got {type(value).__name__}")
    items = tuple(value)
    for i, item in enumerate(items):
        item_check(item, f"{name}[{i}]")
    _ensure_deeply_immutable(items, name)
    return items


# ---------------------------------------------------------------------------
# Scope signatures — canonical interval strings, interval-based evaluation
# ---------------------------------------------------------------------------


def _parse_interval_token(token: str) -> Optional[Tuple[int, int]]:
    if "-" in token:
        lo_s, _, hi_s = token.partition("-")
        if not (lo_s.isascii() and lo_s.isdigit() and hi_s.isascii() and hi_s.isdigit()):
            return None
        lo, hi = int(lo_s), int(hi_s)
        if lo > hi:
            return None
    else:
        if not (token.isascii() and token.isdigit()):
            return None
        lo = hi = int(token)
    if not (MIN_PORT <= lo <= MAX_PORT and MIN_PORT <= hi <= MAX_PORT):
        return None
    return (lo, hi)


def _normalize(spec: object) -> Optional[Tuple[str, Tuple[Tuple[int, int], ...]]]:
    """Return (canonical_string, intervals) or None if the spec is invalid."""
    if not isinstance(spec, str) or not spec:
        return None
    intervals = []
    for token in spec.split(","):
        token = token.strip()
        if not token:
            return None
        interval = _parse_interval_token(token)
        if interval is None:
            return None
        intervals.append(interval)
    intervals.sort()
    merged: list = []
    for lo, hi in intervals:
        if merged and lo <= merged[-1][1] + 1:  # overlapping or adjacent
            merged[-1] = (merged[-1][0], max(merged[-1][1], hi))
        else:
            merged.append((lo, hi))
    parts = [str(lo) if lo == hi else f"{lo}-{hi}" for lo, hi in merged]
    return (",".join(parts), tuple(merged))


def normalize_ports(spec: object) -> Optional[str]:
    """Parse a port spec, validate 1..65535, dedupe, sort, merge adjacent or
    overlapping intervals and serialize canonically without leading zeros.

    Examples: "1-1024,22,1023-1025" -> "1-1025"; "443" -> "443"; "80-80" -> "80".
    Returns None when the spec is absent or invalid. Never expands to a list.
    """
    result = _normalize(spec)
    return result[0] if result is not None else None


def _parse_canonical_scope(sig: object) -> Optional[Tuple[Tuple[int, int], ...]]:
    """Intervals of a canonical scope signature, or None if absent/non-canonical."""
    if not isinstance(sig, str):
        return None
    result = _normalize(sig)
    if result is None or result[0] != sig:
        return None
    return result[1]


def scope_contains(sig: Optional[str], port: object) -> Optional[bool]:
    """Interval-based membership. TRUE/FALSE when both scope and port are
    usable, UNKNOWN (None) when the scope is absent/non-canonical or the port
    is absent/invalid. Never expands the scope."""
    if not is_valid_port(port):
        return None
    intervals = _parse_canonical_scope(sig)
    if intervals is None:
        return None
    return any(lo <= port <= hi for lo, hi in intervals)


def _scope_subset(sub: str, sup: str) -> bool:
    """True iff every interval of canonical `sub` fits inside a single interval
    of canonical `sup` (sub intervals are contiguous, sup intervals disjoint)."""
    sub_intervals = _parse_canonical_scope(sub)
    sup_intervals = _parse_canonical_scope(sup)
    if sub_intervals is None or sup_intervals is None:
        return False
    return all(any(slo <= lo and hi <= shi for slo, shi in sup_intervals) for lo, hi in sub_intervals)


# ---------------------------------------------------------------------------
# Subjects
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class HostSubject:
    target: str

    def __post_init__(self) -> None:
        _require_str(self.target, "target")


@dataclass(frozen=True, slots=True)
class PortSubject:
    target: str
    protocol: PortProtocol
    port: int

    def __post_init__(self) -> None:
        _require_str(self.target, "target")
        _require_enum(self.protocol, PortProtocol, "protocol")
        if not is_valid_port(self.port):
            raise ValueError(f"port: expected int in {MIN_PORT}..{MAX_PORT} (non-bool), got {self.port!r}")


# ---------------------------------------------------------------------------
# Contexts
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class ScanContextBase:
    """Base scan context. Source of truth for requested/effective scopes,
    techniques and completeness; observations carry denormalized copies."""

    context_id: str
    started_at: datetime
    finished_at: Optional[datetime]
    module: str
    protocol: Optional[PortProtocol]
    requested_scope: Optional[str]
    effective_scope: Optional[str]
    technique_requested: Technique
    technique_effective: Technique
    options: Mapping[str, str]
    completeness: Completeness
    degradation_reasons: Tuple[str, ...]
    tool_version: Optional[str]

    def __post_init__(self) -> None:
        _require_str(self.context_id, "context_id")
        _require_datetime(self.started_at, "started_at")
        if self.finished_at is not None:
            _require_datetime(self.finished_at, "finished_at")
        _require_str(self.module, "module")
        if self.protocol is not None:
            _require_enum(self.protocol, PortProtocol, "protocol")
        object.__setattr__(self, "requested_scope", _canonical_scope_or_none(self.requested_scope, "requested_scope"))
        object.__setattr__(self, "effective_scope", _canonical_scope_or_none(self.effective_scope, "effective_scope"))
        _require_enum(self.technique_requested, Technique, "technique_requested")
        _require_enum(self.technique_effective, Technique, "technique_effective")
        object.__setattr__(self, "options", self._freeze_options(self.options))
        _require_enum(self.completeness, Completeness, "completeness")
        object.__setattr__(
            self,
            "degradation_reasons",
            _tuple_of(self.degradation_reasons, "degradation_reasons", lambda v, p: _require_str(v, p)),
        )
        if self.tool_version is not None:
            _require_str(self.tool_version, "tool_version")

        # I1
        if self.technique_effective in (Technique.TCP_CONNECT, Technique.TCP_SYN) and self.protocol != PortProtocol.TCP:
            raise ValueError("I1: TCP technique requires protocol == TCP")
        # I2
        if self.technique_effective == Technique.UDP and self.protocol != PortProtocol.UDP:
            raise ValueError("I2: UDP technique requires protocol == UDP")
        # I3
        if self.technique_effective in (Technique.OS, Technique.DISCOVERY) and self.protocol is not None:
            raise ValueError("I3: OS/DISCOVERY technique requires protocol is None")
        # I4
        if self.technique_effective == Technique.UNKNOWN and self.completeness not in (
            Completeness.INCOMPLETE,
            Completeness.FAILED,
            Completeness.TIMEOUT,
            Completeness.CANCELLED,
            Completeness.UNKNOWN,
        ):
            raise ValueError("I4: technique UNKNOWN forbids completeness COMPLETE")
        # I5
        if self.technique_effective != self.technique_requested and not self.degradation_reasons:
            raise ValueError("I5: effective != requested technique requires degradation_reasons")
        # I6
        if self.completeness == Completeness.COMPLETE and self.finished_at is None:
            raise ValueError("I6: completeness COMPLETE requires finished_at")
        # I7
        if self.protocol is None and (self.requested_scope is not None or self.effective_scope is not None):
            raise ValueError("I7: protocol None forbids scopes")
        # effective ⊆ requested when both exist
        if (
            self.requested_scope is not None
            and self.effective_scope is not None
            and not _scope_subset(self.effective_scope, self.requested_scope)
        ):
            raise ValueError("effective_scope must be a subset of requested_scope")

    @staticmethod
    def _freeze_options(options: object) -> Mapping[str, str]:
        """Defensive copy: sorted new dict, then read-only proxy. The producer's
        mapping is never referenced."""
        if not isinstance(options, Mapping):
            raise TypeError(f"options: expected Mapping[str, str], got {type(options).__name__}")
        frozen = {}
        for key, value in options.items():
            _require_str(key, "options key")
            _require_str(value, "options value")
            frozen[key] = value
        return MappingProxyType(dict(sorted(frozen.items())))


@dataclass(frozen=True, slots=True)
class AuditSessionContext(ScanContextBase):
    session_id: str
    network_id: Optional[str] = None

    def __post_init__(self) -> None:
        # NB: explicit call, not super() — with slots=True the decorator builds a
        # new class object and zero-arg super() would bind the wrong __class__.
        ScanContextBase.__post_init__(self)
        _require_str(self.session_id, "session_id")
        # I8
        if self.network_id is not None:
            raise ValueError("I8: AuditSessionContext.network_id must be None")


@dataclass(frozen=True, slots=True)
class SentinelCycleContext(ScanContextBase):
    network_id: str
    cycle_id: str
    run_session_id: Optional[str] = None

    def __post_init__(self) -> None:
        ScanContextBase.__post_init__(self)
        # I8
        _require_str(self.network_id, "network_id")
        _require_str(self.cycle_id, "cycle_id")
        if self.run_session_id is not None:
            _require_str(self.run_session_id, "run_session_id")


# ---------------------------------------------------------------------------
# Certification of one target inside a run
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class CertificationDefect:
    """One established certification defect. target=None means a global defect."""

    code: str
    target: Optional[str]

    def __post_init__(self) -> None:
        _require_str(self.code, "code")
        if self.target is not None:
            _require_str(self.target, "target")


def _require_defect(value: object, path: str) -> None:
    if not isinstance(value, CertificationDefect):
        raise TypeError(f"{path}: expected CertificationDefect, got {type(value).__name__}")


@dataclass(frozen=True, slots=True)
class TargetCoverage:
    """Per-target certification. A structure, never a bare enum.

    Invariants:
    - certified=True requires presence == UP and no defect.
    - presence != UP can never be certified and must keep its defect(s).
    - a non-certified UP target may exist without a specific defect only if
      none was established; available motives are never dropped.
    """

    presence: TargetPresence
    certified: bool
    defects: Tuple[CertificationDefect, ...] = ()

    def __post_init__(self) -> None:
        _require_enum(self.presence, TargetPresence, "presence")
        if not isinstance(self.certified, bool):
            raise TypeError(f"certified: expected bool, got {type(self.certified).__name__}")
        object.__setattr__(
            self,
            "defects",
            _tuple_of(self.defects, "defects", _require_defect),
        )
        if self.certified:
            if self.presence != TargetPresence.UP:
                raise ValueError("certified coverage requires presence == UP")
            if self.defects:
                raise ValueError("certified coverage must not carry certification defects")
        elif self.presence != TargetPresence.UP and not self.defects:
            raise ValueError(f"non-certified presence {self.presence.value} must keep its defect(s)")


# ---------------------------------------------------------------------------
# Observations
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class ObservationOrigin:
    """Provenance only — no decision. Denormalized copy of the producing
    context; origin_matches_context() is the single consistency authority."""

    context_id: str
    subject: Union[HostSubject, PortSubject]
    technique: Technique
    scope_signature: Optional[str]
    timestamp: datetime

    def __post_init__(self) -> None:
        _require_str(self.context_id, "context_id")
        if not isinstance(self.subject, (HostSubject, PortSubject)):
            raise TypeError(f"subject: expected HostSubject or PortSubject, got {type(self.subject).__name__}")
        _require_enum(self.technique, Technique, "technique")
        object.__setattr__(self, "scope_signature", _canonical_scope_or_none(self.scope_signature, "scope_signature"))
        _require_datetime(self.timestamp, "timestamp")


def _check_origin_subject(origin: object, expected_subject_type: type, owner: str) -> None:
    """No silent coercion: an observation refuses a subject of the wrong kind."""
    if not isinstance(origin, ObservationOrigin):
        raise TypeError(f"origin: expected ObservationOrigin, got {type(origin).__name__}")
    if not isinstance(origin.subject, expected_subject_type):
        raise TypeError(
            f"origin.subject: {owner} requires {expected_subject_type.__name__}, "
            f"got {type(origin.subject).__name__}"
        )


@dataclass(frozen=True, slots=True)
class HostObservation:
    origin: ObservationOrigin
    host_state: HostState
    target_coverage: Optional[TargetCoverage]
    os_outcome: Optional[OsOutcome]
    attempt_completeness: Completeness

    def __post_init__(self) -> None:
        _check_origin_subject(self.origin, HostSubject, type(self).__name__)
        _require_enum(self.host_state, HostState, "host_state")
        if self.target_coverage is not None and not isinstance(self.target_coverage, TargetCoverage):
            raise TypeError(f"target_coverage: expected TargetCoverage or None, got {type(self.target_coverage).__name__}")
        if self.os_outcome is not None:
            _require_enum(self.os_outcome, OsOutcome, "os_outcome")
        _require_enum(self.attempt_completeness, Completeness, "attempt_completeness")


@dataclass(frozen=True, slots=True)
class PortObservation:
    origin: ObservationOrigin
    state: ObservedPortState
    state_origin: StateOrigin
    run_completeness: Completeness
    attribution: Attribution

    def __post_init__(self) -> None:
        _check_origin_subject(self.origin, PortSubject, type(self).__name__)
        _require_enum(self.state, ObservedPortState, "state")
        _require_enum(self.state_origin, StateOrigin, "state_origin")
        _require_enum(self.run_completeness, Completeness, "run_completeness")
        _require_enum(self.attribution, Attribution, "attribution")

    @property
    def subject_port(self) -> int:
        """Derived property — single source of truth is origin.subject.port."""
        return self.origin.subject.port  # type: ignore[attr-defined]

    @property
    def protocol(self) -> PortProtocol:
        return self.origin.subject.protocol  # type: ignore[attr-defined]


# ---------------------------------------------------------------------------
# Origin/context consistency — the single pure authority
# ---------------------------------------------------------------------------


def origin_matches_context(origin: ObservationOrigin, context: ScanContextBase) -> bool:
    """True iff the origin is the faithful copy of that context:
    same context_id, origin.technique == context.technique_effective,
    origin.scope_signature == context.effective_scope and, for a PortSubject,
    origin.subject.protocol == context.protocol."""
    if not isinstance(origin, ObservationOrigin) or not isinstance(context, ScanContextBase):
        return False
    if origin.context_id != context.context_id:
        return False
    if origin.technique != context.technique_effective:
        return False
    if origin.scope_signature != context.effective_scope:
        return False
    if isinstance(origin.subject, PortSubject) and origin.subject.protocol != context.protocol:
        return False
    return True
