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

import shlex
import sys
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from types import MappingProxyType
from typing import Mapping, Optional, Tuple, Union

from core.process_control import RawNmapResult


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

# Upper bound on the length of a decimal string before int() conversion, so a
# hostile/corrupted XML attribute can never trigger the interpreter's
# integer-string conversion limit (ValueError) inside the certifier.
# sys.get_int_max_str_digits() returns 0 when the limit is disabled
# (PYTHONINTMAXSTRDIGITS=0 / -X int_max_str_digits=0): the guard must still
# reject overlong digit strings, so the documented default (4300) is used.
_CERT_INT_STR_LIMIT = sys.get_int_max_str_digits() or 4300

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
# Invocation evidence and run certificate (TOOL-01 L3 lot 2)
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class InvocationEvidence:
    """Immutable projection of what was actually passed to nmap at call time.

    Built by the adapter BEFORE execution, transported with the RawNmapResult
    of THAT call only. Never reconstructed from profile, args XML or any
    indirect source. nmaprun/@args may corroborate, never replace.
    """

    technique: Technique
    protocol: Optional[PortProtocol]
    requested_scope: Optional[str]
    requested_targets: Tuple[str, ...]

    def __post_init__(self) -> None:
        _require_enum(self.technique, Technique, "technique")
        if self.technique == Technique.UNKNOWN:
            raise ValueError(
                "InvocationEvidence.technique must be known at construction; UNKNOWN is forbidden"
            )
        if self.protocol is not None:
            _require_enum(self.protocol, PortProtocol, "protocol")
        # Protocol/technique consistency mirrors context invariants I1–I3
        if self.technique in (Technique.TCP_CONNECT, Technique.TCP_SYN):
            if self.protocol != PortProtocol.TCP:
                raise ValueError("I1-mirror: TCP technique requires protocol == TCP")
        elif self.technique == Technique.UDP:
            if self.protocol != PortProtocol.UDP:
                raise ValueError("I2-mirror: UDP technique requires protocol == UDP")
        elif self.technique in (Technique.OS, Technique.DISCOVERY):
            if self.protocol is not None:
                raise ValueError("I3-mirror: OS/DISCOVERY technique requires protocol is None")
        # scope
        object.__setattr__(
            self, "requested_scope",
            _canonical_scope_or_none(self.requested_scope, "requested_scope"),
        )
        if self.protocol is None and self.requested_scope is not None:
            raise ValueError("requested_scope must be None when protocol is None")
        # targets: reject a bare string, then make a defensive tuple copy
        if isinstance(self.requested_targets, (str, bytes)) or not hasattr(
            self.requested_targets, "__iter__"
        ):
            raise TypeError("requested_targets: expected an iterable of target strings")
        raw_targets = tuple(self.requested_targets)
        for i, t in enumerate(raw_targets):
            _require_str(t, f"requested_targets[{i}]")
        if not raw_targets:
            raise ValueError("requested_targets must not be empty")
        # The caller supplies the canonical address strings; this pure type
        # neither resolves names nor performs network-based canonicalization.
        object.__setattr__(self, "requested_targets", raw_targets)


@dataclass(frozen=True, slots=True)
class RunCertificate:
    """Immutable result of certify_tcp_run().

    process_finished: rc==0, parsable XML, single runstats/finished success.
    coverage_certified: ALL global + per-target criteria satisfied.

    per_target maps each requested canonical target to its TargetCoverage.
    It is populated regardless of process_finished: even a failed run may
    have partial per-target presence if the XML was parseable.

    degradation: deduplicated, sorted by (code, target or '').
    target=None means a global defect; global defect => no target certified.
    """

    process_finished: bool
    coverage_certified: bool
    per_target: Mapping[str, TargetCoverage]   # MappingProxyType after init
    degradation: Tuple[CertificationDefect, ...]

    def __post_init__(self) -> None:
        if not isinstance(self.process_finished, bool):
            raise TypeError(
                f"process_finished: expected bool, got {type(self.process_finished).__name__}"
            )
        if not isinstance(self.coverage_certified, bool):
            raise TypeError(
                f"coverage_certified: expected bool, got {type(self.coverage_certified).__name__}"
            )
        if self.coverage_certified and not self.process_finished:
            raise ValueError("coverage_certified requires process_finished")
        # per_target: defensive copy -> MappingProxyType
        if not isinstance(self.per_target, Mapping):
            raise TypeError(
                f"per_target: expected Mapping, got {type(self.per_target).__name__}"
            )
        frozen = {}
        for key, value in self.per_target.items():
            _require_str(key, "per_target key")
            if not isinstance(value, TargetCoverage):
                raise TypeError(
                    f"per_target[{key!r}]: expected TargetCoverage, "
                    f"got {type(value).__name__}"
                )
            frozen[key] = value
        object.__setattr__(self, "per_target", MappingProxyType(dict(frozen)))
        # degradation: validate, defensive copy, deduplicate and sort
        validated_degradation = _tuple_of(
            self.degradation, "degradation", _require_defect
        )
        object.__setattr__(
            self, "degradation", _cert_sort_defects(list(validated_degradation))
        )
        # Consistency invariants
        if self.coverage_certified:
            if not self.per_target:
                raise ValueError(
                    "coverage_certified=True requires at least one per_target entry"
                )
            for t, cov in self.per_target.items():
                if not cov.certified:
                    raise ValueError(
                        f"coverage_certified=True but per_target[{t!r}].certified=False"
                    )
            if self.degradation:
                raise ValueError(
                    "coverage_certified=True must not carry degradation defects"
                )

    @property
    def completeness(self) -> Completeness:
        """Derived Completeness enum for ScanContextBase.completeness."""
        if self.coverage_certified:
            return Completeness.COMPLETE
        codes = {d.code for d in self.degradation}
        if "LAUNCH_ERROR" in codes:
            return Completeness.FAILED
        if "TIMEOUT" in codes:
            return Completeness.TIMEOUT
        if "CANCELLED" in codes:
            return Completeness.CANCELLED
        if "RC_NONZERO" in codes:
            return Completeness.FAILED
        if "RC_UNKNOWN" in codes or "RUNSTATS_EXIT_MISSING" in codes:
            return Completeness.UNKNOWN
        return Completeness.INCOMPLETE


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


# ---------------------------------------------------------------------------
# TCP run certification — pure, no I/O, no process, no global state
# ---------------------------------------------------------------------------


def _cert_parse_int_attr(
    elem: "ET.Element", attr: str, minimum: int = 0,
    maximum: Optional[int] = None,
) -> Optional[int]:
    """Parse an integer XML attribute; return None if absent, non-ASCII,
    non-digit or out of bounds."""
    raw = elem.get(attr)
    if raw is None:
        return None
    raw = raw.strip()
    if not raw.isascii() or not raw.isdigit():
        return None
    # Length validation BEFORE conversion: a digit string longer than the
    # interpreter limit can never be converted; with a known upper bound, a
    # longer (stripped) digit string is necessarily out of bounds.
    if len(raw) > _CERT_INT_STR_LIMIT:
        return None
    if maximum is not None:
        digits = raw.lstrip("0") or "0"
        if len(digits) > len(str(maximum)):
            return None
    try:
        value = int(raw)
    except ValueError:
        return None
    if value < minimum:
        return None
    if maximum is not None and value > maximum:
        return None
    return value


def _cert_sort_defects(
    defects: list,
) -> Tuple[CertificationDefect, ...]:
    """Deduplicate by (code, target or '') and sort deterministically."""
    seen: dict = {}
    for d in defects:
        key = (d.code, d.target or "")
        if key not in seen:
            seen[key] = d
    return tuple(seen[k] for k in sorted(seen.keys()))


def _cert_scope_port_count(scope: Optional[str]) -> int:
    """Number of ports in a canonical scope string; 0 if invalid/absent.

    _parse_canonical_scope() (lot 1) is left untouched; a hostile scope with
    overlong numeric tokens raises ValueError there and is contained here."""
    try:
        intervals = _parse_canonical_scope(scope)
    except ValueError:
        return 0
    if intervals is None:
        return 0
    return sum(hi - lo + 1 for lo, hi in intervals)


def _cert_tokenize_nmap_args(args: str) -> Tuple[str, ...]:
    """Tokenize Nmap's quoted @args conservatively; never search substrings."""
    try:
        return tuple(shlex.split(args, posix=True))
    except ValueError:
        return ()


def _cert_unknown_per_target(
    invocation: InvocationEvidence, defects: list,
) -> dict:
    """Return UNKNOWN entries when no interpretable nmaprun tree is available."""
    result = {}
    for target in invocation.requested_targets:
        defect = CertificationDefect("TARGET_UNKNOWN", target)
        result[target] = TargetCoverage(TargetPresence.UNKNOWN, False, (defect,))
        defects.append(defect)
    return result


def _cert_per_target_from_xml(
    root: "ET.Element",
    invocation: InvocationEvidence,
    defects: list,
    numservices: Optional[int] = None,
    global_defect_codes: Optional[set] = None,
    inventory_interpretable: bool = False,
    scope_confirmed: bool = False,
) -> dict:
    """Preserve per-target presence; certify only explicit UP plus valid coverage."""
    global_defect_codes = global_defect_codes or set()
    per_target: dict = {}

    for target in invocation.requested_targets:
        matches = [
            (h, a) for h in root.findall("host") for a in h.findall("address")
            if a.get("addr") == target
        ]
        if not matches:
            code = "TARGET_ABSENT" if inventory_interpretable else "TARGET_UNKNOWN"
            presence = TargetPresence.ABSENT if inventory_interpretable else TargetPresence.UNKNOWN
            defect = CertificationDefect(code, target)
            defects.append(defect)
            per_target[target] = TargetCoverage(presence, False, (defect,))
            continue

        if len(matches) > 1:
            defect = CertificationDefect("TARGET_AMBIGUOUS", target)
            defects.append(defect)
            per_target[target] = TargetCoverage(
                TargetPresence.AMBIGUOUS, False, (defect,)
            )
            continue

        host_elem = matches[0][0]
        status = host_elem.find("status")
        state = status.get("state") if status is not None else None

        if state == "down":
            local_defects = [CertificationDefect("TARGET_DOWN", target)]
            presence = TargetPresence.DOWN
        elif state == "up":
            local_defects = []
            presence = TargetPresence.UP
        else:
            local_defects = [CertificationDefect("TARGET_STATE_UNKNOWN", target)]
            presence = TargetPresence.UNKNOWN

        if presence == TargetPresence.UP:
            if host_elem.get("timedout") == "true":
                local_defects.append(CertificationDefect("TARGET_TIMEDOUT", target))
            if global_defect_codes:
                local_defects.append(CertificationDefect("GLOBAL_DEFECT_PRESENT", target))
            # Run the local checks even when a global defect exists so established
            # local defects are retained. A global defect still prevents certification.
            if numservices is not None and scope_confirmed:
                local_defects.extend(
                    _cert_check_port_table(host_elem, invocation, numservices, target)
                )
            # Sinon la table n'est pas vérifiable : la cause est déjà un défaut
            # global (SCANINFO_NUMSERVICES_INVALID / SCOPE_UNKNOWN) et
            # GLOBAL_DEFECT_PRESENT a déjà été ajouté. Une cause globale ne doit
            # pas être déguisée en défaut local.

        defects.extend(local_defects)
        certified = presence == TargetPresence.UP and not local_defects
        per_target[target] = TargetCoverage(
            presence=presence, certified=certified, defects=tuple(local_defects)
        )

    return per_target


def _cert_check_port_table(
    host_elem: "ET.Element",
    invocation: InvocationEvidence,
    numservices: int,
    target: str,
) -> list:
    local: list = []
    ports_elem = host_elem.find("ports")
    n_explicit = 0
    n_extra = 0
    seen_portids: set = set()

    if ports_elem is not None:
        for port in ports_elem.findall("port"):
            if port.get("protocol") != "tcp":
                local.append(CertificationDefect("PORT_PROTOCOL_MISMATCH", target))
                continue
            portid_raw = port.get("portid")
            if (portid_raw is None or not portid_raw.isascii()
                    or not portid_raw.isdigit()):
                local.append(CertificationDefect("PORT_ID_INVALID", target))
                continue
            if len(portid_raw) > _CERT_INT_STR_LIMIT:
                local.append(CertificationDefect("PORT_ID_INVALID", target))
                continue
            try:
                portid = int(portid_raw)
            except ValueError:
                local.append(CertificationDefect("PORT_ID_INVALID", target))
                continue
            if not is_valid_port(portid):
                local.append(CertificationDefect("PORT_ID_INVALID", target))
                continue

            in_scope = scope_contains(invocation.requested_scope, portid)
            if in_scope is False:
                local.append(CertificationDefect("PORT_OUT_OF_SCOPE", target))
                continue
            if in_scope is None:
                local.append(CertificationDefect("PORT_SCOPE_UNKNOWN", target))
                continue
            if portid in seen_portids:
                local.append(CertificationDefect("PORT_DUPLICATED", target))
                continue
            seen_portids.add(portid)
            n_explicit += 1

            state_elem = port.find("state")
            if state_elem is None or any(
                not state_elem.get(attr) for attr in ("state", "reason", "reason_ttl")
            ):
                local.append(CertificationDefect("PORT_STATE_INCOMPLETE", target))

        for ep in ports_elem.findall("extraports"):
            count = _cert_parse_int_attr(ep, "count", minimum=0)
            state = ep.get("state")
            if count is None or not state:
                local.append(CertificationDefect("EXTRAPORTS_INVALID", target))
            else:
                n_extra += count

    total = n_explicit + n_extra
    if total > numservices:
        local.append(CertificationDefect("PORT_COUNT_EXCESSIVE", target))
    elif total < numservices:
        local.append(CertificationDefect("PORT_COUNT_INSUFFICIENT", target))

    # A malformed entry cannot be ignored while a different entry happens to
    # balance the counts. The table only certifies if every encountered entry
    # was individually valid and the exact count matches.
    return local


def certify_tcp_run(
    raw: RawNmapResult,
    invocation: InvocationEvidence,
) -> RunCertificate:
    """Certify one TCP nmap run. Pure and idempotent; never raises on
    degraded input — every degraded case yields a RunCertificate with
    coverage_certified=False. Raises TypeError on wrong argument types and
    ValueError when the invocation technique is not a TCP technique."""
    # --- Préconditions de type ---
    if not isinstance(raw, RawNmapResult):
        raise TypeError(f"raw: expected RawNmapResult, got {type(raw).__name__}")
    if not isinstance(invocation, InvocationEvidence):
        raise TypeError(f"invocation: expected InvocationEvidence, got {type(invocation).__name__}")
    if invocation.technique not in (Technique.TCP_CONNECT, Technique.TCP_SYN):
        raise ValueError(
            f"certify_tcp_run supports only TCP techniques, got {invocation.technique}"
        )

    # Règle de contrôle — aucun retour anticipé avant collecte des faits.
    # --- Étape 1 — défauts de processus, sans retour immédiat ---
    defects: list = []
    process_status_valid = True

    if raw.cancelled:
        defects.append(CertificationDefect("CANCELLED", None))
        process_status_valid = False
    if raw.launch_error is not None:
        defects.append(CertificationDefect("LAUNCH_ERROR", None))
        process_status_valid = False
    if raw.timed_out:
        defects.append(CertificationDefect("TIMEOUT", None))
        process_status_valid = False
    if raw.returncode is None:
        process_status_valid = False
        # Ajouter RC_UNKNOWN seulement si aucune cause de processus plus précise
        # (timeout, annulation ou échec de lancement) n'est déjà connue.
        if not (raw.cancelled or raw.launch_error is not None or raw.timed_out):
            defects.append(CertificationDefect("RC_UNKNOWN", None))
    elif raw.returncode != 0:
        defects.append(CertificationDefect("RC_NONZERO", None))
        process_status_valid = False

    # --- Étape 2 — parsing XML, présence de l'arbre et process_finished ---
    root = None
    try:
        root = ET.fromstring(raw.stdout or "")
    except ET.ParseError:
        defects.append(CertificationDefect("XML_UNPARSEABLE", None))

    if root is not None and root.tag != "nmaprun":
        defects.append(CertificationDefect("XML_UNPARSEABLE", None))
        root = None

    finished_ok = False
    if root is not None:
        finished_elems = root.findall("runstats/finished")
        if len(finished_elems) != 1:
            defects.append(CertificationDefect("RUNSTATS_MISSING", None))
        else:
            exit_value = finished_elems[0].get("exit")
            if exit_value is None:
                defects.append(CertificationDefect("RUNSTATS_EXIT_MISSING", None))
            elif exit_value != "success":
                defects.append(CertificationDefect("RUNSTATS_NOT_SUCCESS", None))
            else:
                finished_ok = True

    process_finished = root is not None and process_status_valid and finished_ok

    # --- Étape 3 — éléments globaux XML ---
    hosts_counts_valid = False
    if root is not None:
        for attr in ("scanner", "version", "xmloutputversion"):
            if not root.get(attr):
                defects.append(CertificationDefect("XML_MISSING_ROOT_ATTRS", None))
                break

        hosts_elem = root.find("runstats/hosts")
        if hosts_elem is None:
            defects.append(CertificationDefect("RUNSTATS_HOSTS_MISSING", None))
        else:
            total = _cert_parse_int_attr(hosts_elem, "total", minimum=0)
            up = _cert_parse_int_attr(hosts_elem, "up", minimum=0)
            down = _cert_parse_int_attr(hosts_elem, "down", minimum=0)
            hosts_counts_valid = (
                total is not None and up is not None and down is not None
                and total == up + down
            )
            if not hosts_counts_valid:
                defects.append(CertificationDefect("RUNSTATS_HOSTS_INCONSISTENT", None))

    # --- Étape 4 — scaninfo TCP, technique et scope ---
    scaninfo_tcp = (
        [e for e in root.findall("scaninfo") if e.get("protocol") == "tcp"]
        if root is not None else []
    )
    numservices: Optional[int] = None
    technique_confirmed = False

    # --- scope demandé : évalué indépendamment de la présence de scaninfo ---
    scope = invocation.requested_scope
    scope_count = _cert_scope_port_count(scope)
    scope_confirmed = scope is not None and scope_count > 0
    if not scope_confirmed:
        defects.append(CertificationDefect("SCOPE_UNKNOWN", None))

    if not scaninfo_tcp:
        defects.append(CertificationDefect("SCANINFO_MISSING", None))
    else:
        ns_values = set()
        numservices_parse_failed = False
        for e in scaninfo_tcp:
            ns = _cert_parse_int_attr(e, "numservices", minimum=1, maximum=MAX_PORT)
            if ns is None:
                numservices_parse_failed = True
                defects.append(CertificationDefect("SCANINFO_NUMSERVICES_INVALID", None))
            else:
                ns_values.add(ns)
        if len(ns_values) > 1:
            defects.append(CertificationDefect("SCANINFO_NUMSERVICES_CONFLICT", None))
        elif len(ns_values) == 1 and not numservices_parse_failed:
            numservices = next(iter(ns_values))
        # La cardinalité du scope et l'égalité de @services sont deux
        # conditions distinctes et cumulatives.
        if numservices is not None and scope_confirmed and numservices != scope_count:
            defects.append(CertificationDefect("SCOPE_NUMSERVICES_MISMATCH", None))

        expected_type = "connect" if invocation.technique == Technique.TCP_CONNECT else "syn"
        type_values = [e.get("type") for e in scaninfo_tcp]
        if any(value is None for value in type_values):
            defects.append(CertificationDefect("SCANINFO_TYPE_MISSING", None))
        known_types = {"connect", "syn", "ping"}
        if any(value is not None and value not in known_types for value in type_values):
            defects.append(CertificationDefect("SCANINFO_TYPE_UNKNOWN", None))
        if any(
            value is not None and value in known_types and value != expected_type
            for value in type_values
        ):
            defects.append(CertificationDefect("SCANINFO_TYPE_MISMATCH", None))
        if all(value == expected_type for value in type_values):
            technique_confirmed = True

        for e in scaninfo_tcp:
            services_raw = e.get("services")
            services_sig = None
            if services_raw is not None:
                try:
                    services_sig = normalize_ports(services_raw)
                except ValueError:
                    # Hostile/corrupted @services with overlong numeric tokens:
                    # contained here, reported as SCOPE_SERVICES_INVALID below.
                    services_sig = None
            if services_raw is None:
                defects.append(CertificationDefect("SCOPE_SERVICES_MISSING", None))
            elif services_sig is None:
                defects.append(CertificationDefect("SCOPE_SERVICES_INVALID", None))
            elif scope_confirmed and services_sig != scope:
                defects.append(CertificationDefect("SCOPE_SERVICES_MISMATCH", None))
            # Scope non confirmé : l'égalité n'est pas jugeable; le défaut
            # global SCOPE_UNKNOWN porte déjà la cause.

    # --- Étape 5 — corroboration prudente de nmaprun/@args ---
    args_str = root.get("args", "") if root is not None else ""
    if args_str:
        args_tokens = _cert_tokenize_nmap_args(args_str)
        if (invocation.technique == Technique.TCP_CONNECT and "-sS" in args_tokens):
            defects.append(CertificationDefect("ARGS_CONTRADICTION", None))
        elif (invocation.technique == Technique.TCP_SYN and "-sT" in args_tokens):
            defects.append(CertificationDefect("ARGS_CONTRADICTION", None))

    # --- Étape 6 — présence par cible et refus de certification sur défaut global ---
    has_global_defect = any(d.target is None for d in defects)
    inventory_interpretable = (
        process_finished and hosts_counts_valid and not has_global_defect
    )

    if root is None:
        per_target = _cert_unknown_per_target(invocation, defects)
    else:
        global_defect_codes = {d.code for d in defects if d.target is None}
        per_target = _cert_per_target_from_xml(
            root, invocation, defects, numservices=numservices,
            global_defect_codes=global_defect_codes,
            inventory_interpretable=inventory_interpretable,
            scope_confirmed=scope_confirmed,
        )

    # La fonction seule connaît le jeu exact des cibles attendues.
    targets_expected = set(invocation.requested_targets)
    if set(per_target) != targets_expected:
        raise AssertionError("internal error: per_target keys differ from requested_targets")

    coverage_certified = (
        process_finished
        and not has_global_defect
        and technique_confirmed
        and scope_confirmed
        and numservices is not None
        and bool(targets_expected)
        and len(per_target) == len(targets_expected)
        and all(per_target[t].certified for t in invocation.requested_targets)
    )

    return RunCertificate(
        process_finished=process_finished,
        coverage_certified=coverage_certified,
        per_target=per_target,
        degradation=_cert_sort_defects(defects),
    )
