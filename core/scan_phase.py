"""
core/scan_phase.py — SCAN-01 Lot 2: per-phase state, proof and completeness

Pure types and pure helpers. No I/O, no sqlite3, no print(), no subprocess.

Purpose
-------
Give the pipeline one honest, immutable result per (session, phase, target,
protocol) execution:

- ``ScanPhaseResult`` carries the run ``Completeness`` (the existing enum from
  ``core.scan_context``), the process status, every observed port state with
  its provenance, the findings, the established certification defects, the
  opaque ``run_ref`` and the redacted argv.
- ``PortPhaseState`` carries state + attribution + state origin, so a closure
  is only proven by an explicit ``<port>`` element, never by an aggregate.

No competing completeness enum is introduced. The phase status values
(``NOT_RUN``, ``PARTIAL``, ``EMPTY``) are *phase/session display* states only:
they are derived from ``Completeness`` and are never used at port or run level.

D-3 (UDP gate) is intentionally honest: ``certify_udp_run`` mirrors the TCP
structural checks but always yields ``coverage_certified=False`` and the global
defect ``UDP_GATE_UNAVAILABLE``. A UDP run is therefore never COMPLETE.
"""

from __future__ import annotations

import xml.etree.ElementTree as ET
from dataclasses import dataclass
from types import MappingProxyType
from typing import Iterable, List, Mapping, Optional, Sequence, Tuple

from core.finding import Finding
from core.process_control import RawNmapResult
from core.scan_context import (
    MAX_PORT,
    Attribution,
    CertificationDefect,
    Completeness,
    InvocationEvidence,
    ObservedPortState,
    PortProtocol,
    RunCertificate,
    StateOrigin,
    TargetCoverage,
    TargetPresence,
    Technique,
    certify_tcp_run,
    is_valid_port,
    normalize_ports,
    scope_contains,
)


# ---------------------------------------------------------------------------
# Phase / session display status (NOT a completeness enum)
# ---------------------------------------------------------------------------

PHASE_NOT_RUN = "NOT_RUN"
PHASE_EMPTY = "EMPTY"
PHASE_PARTIAL = "PARTIAL"
PHASE_COMPLETE = "COMPLETE"
PHASE_INCOMPLETE = "INCOMPLETE"
PHASE_FAILED = "FAILED"
PHASE_TIMEOUT = "TIMEOUT"
PHASE_CANCELLED = "CANCELLED"
PHASE_UNKNOWN = "UNKNOWN"


# ---------------------------------------------------------------------------
# Port-level state with provenance
# ---------------------------------------------------------------------------


def _require_enum(value: object, enum_cls: type, name: str):
    if not isinstance(value, enum_cls):
        raise TypeError(f"{name}: expected {enum_cls.__name__}, got {type(value).__name__}")
    return value


def _require_bool(value: object, name: str) -> bool:
    if not isinstance(value, bool):
        raise TypeError(f"{name}: expected bool, got {type(value).__name__}")
    return value


def _require_str(value: object, name: str, allow_empty: bool = False) -> str:
    if not isinstance(value, str) or (not allow_empty and not value):
        raise TypeError(f"{name}: expected {'an optional ' if allow_empty else ''}str, got {type(value).__name__}")
    return value


@dataclass(frozen=True, slots=True)
class PortPhaseState:
    """One port's state, its attribution and where the state came from.

    INV-1: a closure (or any conclusion) is only proven when the state came
    from an explicit ``<port>`` element of that protocol, outside aggregates.
    """

    state: ObservedPortState
    attribution: Attribution
    state_origin: StateOrigin

    def __post_init__(self) -> None:
        _require_enum(self.state, ObservedPortState, "state")
        _require_enum(self.attribution, Attribution, "attribution")
        _require_enum(self.state_origin, StateOrigin, "state_origin")
        if self.state_origin is StateOrigin.ABSENT:
            if self.attribution not in (Attribution.NOT_LISTED, Attribution.NOT_REQUESTED):
                raise ValueError("ABSENT origin requires NOT_LISTED or NOT_REQUESTED attribution")
            if self.state not in (ObservedPortState.NOT_OBSERVED, ObservedPortState.UNAVAILABLE):
                raise ValueError("ABSENT origin requires NOT_OBSERVED or UNAVAILABLE state")
        if self.state_origin is StateOrigin.EXPLICIT_PORT_ELEMENT:
            if self.attribution is not Attribution.ATTRIBUTED:
                raise ValueError("EXPLICIT_PORT_ELEMENT origin requires ATTRIBUTED attribution")


# ---------------------------------------------------------------------------
# One phase execution
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class ScanPhaseResult:
    """Immutable result of one scanner execution for one target and protocol.

    ``completeness`` is the existing ``Completeness`` enum, derived from the
    run certificate. ``port_states`` is the complete per-port map (including
    closed/filtered/aggregated states), not only open findings.
    """

    protocol: PortProtocol
    target: str
    completeness: Completeness
    process_rc: Optional[int]
    timed_out: bool
    cancelled: bool
    launch_error: Optional[str]
    port_states: Mapping[int, PortPhaseState]
    findings: Tuple[Finding, ...]
    defects: Tuple[CertificationDefect, ...]
    run_ref: str
    invoked_argv: Tuple[str, ...]
    scope_signature: Optional[str]
    phase: str = ""

    def __post_init__(self) -> None:
        _require_enum(self.protocol, PortProtocol, "protocol")
        _require_str(self.target, "target")
        _require_enum(self.completeness, Completeness, "completeness")
        if self.process_rc is not None and (
            not isinstance(self.process_rc, int) or isinstance(self.process_rc, bool)
        ):
            raise TypeError("process_rc: expected Optional[int]")
        _require_bool(self.timed_out, "timed_out")
        _require_bool(self.cancelled, "cancelled")
        if self.launch_error is not None:
            _require_str(self.launch_error, "launch_error")
        if not isinstance(self.port_states, Mapping):
            raise TypeError("port_states: expected Mapping[int, PortPhaseState]")
        frozen_states = {}
        for port, state in self.port_states.items():
            if not is_valid_port(port):
                raise ValueError(f"port_states key is not a valid port: {port!r}")
            if not isinstance(state, PortPhaseState):
                raise TypeError(
                    f"port_states[{port}]: expected PortPhaseState, got {type(state).__name__}"
                )
            frozen_states[port] = state
        object.__setattr__(self, "port_states", MappingProxyType(dict(sorted(frozen_states.items()))))
        if isinstance(self.findings, (str, bytes)) or not hasattr(self.findings, "__iter__"):
            raise TypeError("findings: expected an iterable of Finding")
        frozen_findings = tuple(self.findings)
        for i, finding in enumerate(frozen_findings):
            if not isinstance(finding, Finding):
                raise TypeError(f"findings[{i}]: expected Finding, got {type(finding).__name__}")
        object.__setattr__(self, "findings", frozen_findings)
        if isinstance(self.defects, (str, bytes)) or not hasattr(self.defects, "__iter__"):
            raise TypeError("defects: expected an iterable of CertificationDefect")
        frozen_defects = tuple(self.defects)
        for i, defect in enumerate(frozen_defects):
            if not isinstance(defect, CertificationDefect):
                raise TypeError(
                    f"defects[{i}]: expected CertificationDefect, got {type(defect).__name__}"
                )
        object.__setattr__(self, "defects", frozen_defects)
        _require_str(self.run_ref, "run_ref")
        if isinstance(self.invoked_argv, (str, bytes)) or not hasattr(self.invoked_argv, "__iter__"):
            raise TypeError("invoked_argv: expected an iterable of str")
        frozen_argv = tuple(self.invoked_argv)
        for i, token in enumerate(frozen_argv):
            _require_str(token, f"invoked_argv[{i}]", allow_empty=True)
        object.__setattr__(self, "invoked_argv", frozen_argv)
        if self.scope_signature is not None:
            _require_str(self.scope_signature, "scope_signature")
            if normalize_ports(self.scope_signature) != self.scope_signature:
                raise ValueError("scope_signature must be canonical")
        _require_str(self.phase, "phase", allow_empty=True)

    @property
    def open_ports(self) -> Tuple[int, ...]:
        return tuple(p for p, s in self.port_states.items() if s.state is ObservedPortState.OPEN)

    @property
    def defect_codes(self) -> Tuple[str, ...]:
        return tuple(d.code for d in self.defects)

    def status(self) -> str:
        """Phase/session display status derived from ``Completeness``."""
        return phase_status(self)


def phase_status(result: Optional[ScanPhaseResult]) -> str:
    """Return the phase/session display status for one phase result.

    ``NOT_RUN`` is returned only when no result is supplied: a phase that was
    not executed is never inferred from an empty or failed output.
    ``EMPTY`` is only a phase-level statement (complete run, no open port).
    """
    if result is None:
        return PHASE_NOT_RUN
    completeness = result.completeness
    if completeness is Completeness.COMPLETE:
        if not result.findings and not result.open_ports:
            return PHASE_EMPTY
        return PHASE_COMPLETE
    if completeness is Completeness.INCOMPLETE:
        return PHASE_PARTIAL if result.port_states else PHASE_INCOMPLETE
    if completeness is Completeness.FAILED:
        return PHASE_FAILED
    if completeness is Completeness.TIMEOUT:
        return PHASE_TIMEOUT
    if completeness is Completeness.CANCELLED:
        return PHASE_CANCELLED
    return PHASE_UNKNOWN


def _combine_phase_statuses(statuses: Sequence[str]) -> str:
    """Combine per-target statuses of one protocol for a session display."""
    if all(s in (PHASE_COMPLETE, PHASE_EMPTY) for s in statuses):
        return PHASE_EMPTY if any(s == PHASE_EMPTY for s in statuses) else PHASE_COMPLETE
    if any(s in (PHASE_COMPLETE, PHASE_EMPTY, PHASE_PARTIAL, PHASE_INCOMPLETE) for s in statuses):
        return PHASE_PARTIAL
    for candidate in (PHASE_FAILED, PHASE_TIMEOUT, PHASE_CANCELLED, PHASE_UNKNOWN):
        if candidate in statuses:
            return candidate
    return PHASE_UNKNOWN


def aggregate_phase_status(
    results: Iterable[ScanPhaseResult],
    expected_protocols: Iterable[PortProtocol],
) -> Mapping[str, str]:
    """Return one honest status per expected protocol; absent is NOT_RUN.

    Multiple targets of the same protocol are combined: any non-proven target
    makes the session-level phase PARTIAL, so one complete host never masks an
    incomplete one.
    """
    by_protocol: dict = {}
    for result in results:
        if not isinstance(result, ScanPhaseResult):
            raise TypeError(f"results: expected ScanPhaseResult, got {type(result).__name__}")
        by_protocol.setdefault(result.protocol, []).append(result)
    statuses = {}
    for protocol in expected_protocols:
        _require_enum(protocol, PortProtocol, "expected_protocols item")
        protocol_results = by_protocol.get(protocol)
        if not protocol_results:
            statuses[protocol.value] = PHASE_NOT_RUN
        else:
            statuses[protocol.value] = _combine_phase_statuses(
                [phase_status(r) for r in protocol_results]
            )
    return MappingProxyType(statuses)


def closure_proven(result: ScanPhaseResult, port: int) -> bool:
    """INV-1: prove a port is CLOSED only with an explicit element.

    Requires a complete run, an explicit ``<port>`` state, ATTRIBUTED
    provenance and ``ObservedPortState.CLOSED``. Aggregates never prove it.
    """
    if not isinstance(result, ScanPhaseResult):
        raise TypeError(f"result: expected ScanPhaseResult, got {type(result).__name__}")
    if not is_valid_port(port):
        raise ValueError(f"port: expected int in 1..{MAX_PORT}")
    state = result.port_states.get(port)
    if state is None:
        return False
    return (
        result.completeness is Completeness.COMPLETE
        and state.state is ObservedPortState.CLOSED
        and state.attribution is Attribution.ATTRIBUTED
        and state.state_origin is StateOrigin.EXPLICIT_PORT_ELEMENT
    )


# ---------------------------------------------------------------------------
# Scope / state extraction helpers
# ---------------------------------------------------------------------------

_STATE_MAP = {
    "open": ObservedPortState.OPEN,
    "closed": ObservedPortState.CLOSED,
    "filtered": ObservedPortState.FILTERED,
    "open|filtered": ObservedPortState.OPEN_OR_FILTERED,
}


def expand_scope(sig: Optional[str]) -> Optional[frozenset]:
    """Expand a canonical scope signature into its port set, or None."""
    canonical = normalize_ports(sig)
    if canonical is None or canonical != sig:
        return None
    ports: set = set()
    for token in canonical.split(","):
        if "-" in token:
            lo_s, hi_s = token.split("-", 1)
            lo, hi = int(lo_s), int(hi_s)
        else:
            lo = hi = int(token)
        if not (1 <= lo <= hi <= MAX_PORT):
            return None
        ports.update(range(lo, hi + 1))
    return frozenset(ports)


def _group_state(raw: Optional[str]) -> ObservedPortState:
    # An aggregate "open" group is never proof that a specific port is open;
    # any unknown aggregate state is uncertain, never a conclusion.
    if raw == "open":
        return ObservedPortState.UNAVAILABLE
    return _STATE_MAP.get(raw or "", ObservedPortState.UNAVAILABLE)


def _explicit_state(raw: Optional[str]) -> ObservedPortState:
    return _STATE_MAP.get(raw or "", ObservedPortState.UNAVAILABLE)


def _parse_portid(raw: Optional[str]) -> Optional[int]:
    if raw is None or not raw.isascii() or not raw.isdigit() or len(raw) > 5:
        return None
    value = int(raw)
    return value if 1 <= value <= MAX_PORT else None


def _parse_count(raw: Optional[str]) -> Optional[int]:
    if raw is None or not raw.isascii() or not raw.isdigit() or len(raw) > 5:
        return None
    value = int(raw)
    return value if 0 <= value <= MAX_PORT else None


def _expand_extrareasons(elem: ET.Element) -> Optional[frozenset]:
    raw = elem.get("ports")
    if not raw:
        return None
    ports: set = set()
    for token in raw.split(","):
        parts = token.strip().split("-", 1)
        if len(parts) == 2:
            lo_s, hi_s = parts
        else:
            lo_s = hi_s = parts[0]
        if not (lo_s.isascii() and lo_s.isdigit() and hi_s.isascii() and hi_s.isdigit()):
            return None
        lo, hi = int(lo_s), int(hi_s)
        if not (1 <= lo <= hi <= MAX_PORT):
            return None
        ports.update(range(lo, hi + 1))
    return frozenset(ports)


def extract_port_states(
    host_elem: ET.Element,
    expected_ports: Iterable[int],
    protocol: PortProtocol,
) -> Mapping[int, PortPhaseState]:
    """Build the complete per-port state map for one host and protocol.

    Explicit ``<port>`` elements are ATTRIBUTED and EXPLICIT_PORT_ELEMENT.
    ``<extraports>`` groups are EXTRA_PORTS_AGGREGATE; membership listed by an
    ``<extrareasons>`` element is ATTRIBUTED, otherwise AMBIGUOUS. Expected
    ports with no entry are NOT_OBSERVED / ABSENT / NOT_LISTED.
    """
    _require_enum(protocol, PortProtocol, "protocol")
    expected = frozenset(expected_ports)
    for port in expected:
        if not is_valid_port(port):
            raise ValueError(f"expected_ports contains an invalid port: {port!r}")
    states: dict = {}
    ports_elem = host_elem.find("ports")
    if ports_elem is None:
        return MappingProxyType(
            {p: PortPhaseState(ObservedPortState.NOT_OBSERVED, Attribution.NOT_LISTED, StateOrigin.ABSENT)
             for p in sorted(expected)}
        )

    # P1/P2 — explicit port elements of this protocol
    for port_elem in ports_elem.findall("port"):
        if port_elem.get("protocol") != protocol.value:
            continue
        portid = _parse_portid(port_elem.get("portid"))
        if portid is None or portid not in expected or portid in states:
            continue
        state_elem = port_elem.find("state")
        raw_state = state_elem.get("state") if state_elem is not None else None
        states[portid] = PortPhaseState(
            _explicit_state(raw_state),
            Attribution.ATTRIBUTED,
            StateOrigin.EXPLICIT_PORT_ELEMENT,
        )

    # P3/P5/P6 — aggregated groups
    groups = ports_elem.findall("extraports")
    groups_without_explicit: list = []
    for group in groups:
        explicit_ports: set = set()
        for reason in group.findall("extrareasons"):
            port_set = _expand_extrareasons(reason)
            if port_set:
                explicit_ports |= set(port_set)
        if not explicit_ports:
            groups_without_explicit.append(group)
            continue
        group_state = _group_state(group.get("state"))
        for port in explicit_ports:
            if port in expected and port not in states:
                states[port] = PortPhaseState(
                    group_state,
                    Attribution.ATTRIBUTED,
                    StateOrigin.EXTRA_PORTS_AGGREGATE,
                )

    residual = sorted(expected - frozenset(states))
    if residual and groups_without_explicit:
        # P5/P6 (Monitor reference): no explicit port membership. With one such
        # group the count may attribute the state; with several groups the
        # per-port state is unknowable. In both cases a mismatched count is
        # never repaired and never yields a closure.
        if len(groups_without_explicit) == 1:
            group = groups_without_explicit[0]
            count = _parse_count(group.get("count"))
            if count == len(residual):
                group_state = _group_state(group.get("state"))
                for port in residual:
                    states[port] = PortPhaseState(
                        group_state,
                        Attribution.ATTRIBUTED,
                        StateOrigin.EXTRA_PORTS_AGGREGATE,
                    )
            else:
                for port in residual:
                    states[port] = PortPhaseState(
                        ObservedPortState.UNAVAILABLE,
                        Attribution.AMBIGUOUS,
                        StateOrigin.EXTRA_PORTS_AGGREGATE,
                    )
        else:
            for port in residual:
                states[port] = PortPhaseState(
                    ObservedPortState.UNAVAILABLE,
                    Attribution.AMBIGUOUS,
                    StateOrigin.EXTRA_PORTS_AGGREGATE,
                )

    for port in expected - frozenset(states):
        states[port] = PortPhaseState(
            ObservedPortState.NOT_OBSERVED, Attribution.NOT_LISTED, StateOrigin.ABSENT
        )
    return MappingProxyType(dict(sorted(states.items())))


def planned_ports_from_xml(root: Optional[ET.Element], protocol: PortProtocol) -> Optional[frozenset]:
    """Return the planned port set from ``<scaninfo services=...>``, or None."""
    if root is None:
        return None
    infos = [e for e in root.findall("scaninfo") if e.get("protocol") == protocol.value]
    if not infos:
        return None
    signatures = {normalize_ports(e.get("services")) for e in infos}
    if len(signatures) != 1:
        return None
    signature = next(iter(signatures))
    return expand_scope(signature)


# ---------------------------------------------------------------------------
# UDP run certification (D-3) — structural mirror, never certified
# ---------------------------------------------------------------------------

_UDP_GATE_UNAVAILABLE = "UDP_GATE_UNAVAILABLE"


def _parse_int_attr(elem: ET.Element, attr: str, minimum: int = 0, maximum: Optional[int] = None) -> Optional[int]:
    raw = elem.get(attr)
    if raw is None:
        return None
    raw = raw.strip()
    if not raw.isascii() or not raw.isdigit() or len(raw) > 5:
        return None
    value = int(raw)
    if value < minimum or (maximum is not None and value > maximum):
        return None
    return value


def _udp_port_table(host_elem: ET.Element, invocation: InvocationEvidence,
                    numservices: int, target: str) -> List[CertificationDefect]:
    local: List[CertificationDefect] = []
    ports_elem = host_elem.find("ports")
    n_explicit = 0
    n_extra = 0
    seen: set = set()
    if ports_elem is not None:
        for port in ports_elem.findall("port"):
            if port.get("protocol") != "udp":
                local.append(CertificationDefect("PORT_PROTOCOL_MISMATCH", target))
                continue
            portid = _parse_portid(port.get("portid"))
            if portid is None:
                local.append(CertificationDefect("PORT_ID_INVALID", target))
                continue
            in_scope = scope_contains(invocation.requested_scope, portid)
            if in_scope is False:
                local.append(CertificationDefect("PORT_OUT_OF_SCOPE", target))
                continue
            if in_scope is None:
                local.append(CertificationDefect("PORT_SCOPE_UNKNOWN", target))
                continue
            if portid in seen:
                local.append(CertificationDefect("PORT_DUPLICATED", target))
                continue
            seen.add(portid)
            n_explicit += 1
            state_elem = port.find("state")
            if state_elem is None or any(
                not state_elem.get(attr) for attr in ("state", "reason", "reason_ttl")
            ):
                local.append(CertificationDefect("PORT_STATE_INCOMPLETE", target))
        for ep in ports_elem.findall("extraports"):
            count = _parse_int_attr(ep, "count", minimum=0)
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
    return local


def _udp_per_target(root: ET.Element, invocation: InvocationEvidence,
                    defects: List[CertificationDefect], numservices: Optional[int],
                    global_defect_codes: set, inventory_interpretable: bool,
                    scope_confirmed: bool) -> dict:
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
            per_target[target] = TargetCoverage(TargetPresence.AMBIGUOUS, False, (defect,))
            continue

        host_elem = matches[0][0]
        status = host_elem.find("status")
        state = status.get("state") if status is not None else None
        if state == "down":
            local = [CertificationDefect("TARGET_DOWN", target)]
            presence = TargetPresence.DOWN
        elif state == "up":
            local = []
            presence = TargetPresence.UP
        else:
            local = [CertificationDefect("TARGET_STATE_UNKNOWN", target)]
            presence = TargetPresence.UNKNOWN

        if presence is TargetPresence.UP:
            if host_elem.get("timedout") == "true":
                local.append(CertificationDefect("TARGET_TIMEDOUT", target))
            if global_defect_codes:
                local.append(CertificationDefect("GLOBAL_DEFECT_PRESENT", target))
            if numservices is not None and scope_confirmed:
                local.extend(_udp_port_table(host_elem, invocation, numservices, target))

        defects.extend(local)
        # D-3: a UDP target is never certified, even when its presence is up.
        per_target[target] = TargetCoverage(presence, False, tuple(local))
    return per_target


def certify_udp_run(raw: RawNmapResult, invocation: InvocationEvidence) -> RunCertificate:
    """Certify one UDP nmap run (D-3).

    Mirrors the TCP structural checks so defects stay observable, but the UDP
    gate is not defined or validated: ``coverage_certified`` is always False and
    a global ``UDP_GATE_UNAVAILABLE`` defect is always established. The derived
    completeness can therefore never be COMPLETE.
    """
    if not isinstance(raw, RawNmapResult):
        raise TypeError(f"raw: expected RawNmapResult, got {type(raw).__name__}")
    if not isinstance(invocation, InvocationEvidence):
        raise TypeError(f"invocation: expected InvocationEvidence, got {type(invocation).__name__}")
    if invocation.technique is not Technique.UDP:
        raise ValueError(f"certify_udp_run supports only the UDP technique, got {invocation.technique}")

    defects: List[CertificationDefect] = [CertificationDefect(_UDP_GATE_UNAVAILABLE, None)]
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
        if not (raw.cancelled or raw.launch_error is not None or raw.timed_out):
            defects.append(CertificationDefect("RC_UNKNOWN", None))
    elif raw.returncode != 0:
        defects.append(CertificationDefect("RC_NONZERO", None))
        process_status_valid = False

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
        finished = root.findall("runstats/finished")
        if len(finished) != 1:
            defects.append(CertificationDefect("RUNSTATS_MISSING", None))
        else:
            exit_value = finished[0].get("exit")
            if exit_value is None:
                defects.append(CertificationDefect("RUNSTATS_EXIT_MISSING", None))
            elif exit_value != "success":
                defects.append(CertificationDefect("RUNSTATS_NOT_SUCCESS", None))
            else:
                finished_ok = True
    process_finished = root is not None and process_status_valid and finished_ok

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
            total = _parse_int_attr(hosts_elem, "total", minimum=0)
            up = _parse_int_attr(hosts_elem, "up", minimum=0)
            down = _parse_int_attr(hosts_elem, "down", minimum=0)
            hosts_counts_valid = (
                total is not None and up is not None and down is not None
                and total == up + down
            )
            if not hosts_counts_valid:
                defects.append(CertificationDefect("RUNSTATS_HOSTS_INCONSISTENT", None))

    scope = invocation.requested_scope
    scope_count = len(expand_scope(scope) or ())
    scope_confirmed = scope is not None and scope_count > 0
    if not scope_confirmed:
        defects.append(CertificationDefect("SCOPE_UNKNOWN", None))

    numservices: Optional[int] = None
    udp_scaninfo = (
        [e for e in root.findall("scaninfo") if e.get("protocol") == "udp"]
        if root is not None else []
    )
    if not udp_scaninfo:
        defects.append(CertificationDefect("SCANINFO_MISSING", None))
    else:
        ns_values = set()
        parse_failed = False
        for e in udp_scaninfo:
            ns = _parse_int_attr(e, "numservices", minimum=1, maximum=MAX_PORT)
            if ns is None:
                parse_failed = True
                defects.append(CertificationDefect("SCANINFO_NUMSERVICES_INVALID", None))
            else:
                ns_values.add(ns)
        if len(ns_values) > 1:
            defects.append(CertificationDefect("SCANINFO_NUMSERVICES_CONFLICT", None))
        elif len(ns_values) == 1 and not parse_failed:
            numservices = next(iter(ns_values))
        if numservices is not None and scope_confirmed and numservices != scope_count:
            defects.append(CertificationDefect("SCOPE_NUMSERVICES_MISMATCH", None))
        for e in udp_scaninfo:
            services_raw = e.get("services")
            services_sig = normalize_ports(services_raw) if services_raw is not None else None
            if services_raw is None:
                defects.append(CertificationDefect("SCOPE_SERVICES_MISSING", None))
            elif services_sig is None:
                defects.append(CertificationDefect("SCOPE_SERVICES_INVALID", None))
            elif scope_confirmed and services_sig != scope:
                defects.append(CertificationDefect("SCOPE_SERVICES_MISMATCH", None))

    has_global_defect = any(d.target is None for d in defects)
    inventory_interpretable = process_finished and hosts_counts_valid and not has_global_defect
    if root is None:
        per_target = {}
        for target in invocation.requested_targets:
            defect = CertificationDefect("TARGET_UNKNOWN", target)
            defects.append(defect)
            per_target[target] = TargetCoverage(TargetPresence.UNKNOWN, False, (defect,))
    else:
        global_codes = {d.code for d in defects if d.target is None}
        per_target = _udp_per_target(
            root, invocation, defects, numservices, global_codes,
            inventory_interpretable, scope_confirmed,
        )

    return RunCertificate(
        process_finished=process_finished,
        coverage_certified=False,
        per_target=per_target,
        degradation=defects,
    )


# ---------------------------------------------------------------------------
# Build one phase result from a raw run
# ---------------------------------------------------------------------------


def build_phase_result(
    raw: RawNmapResult,
    invocation: InvocationEvidence,
    findings: Sequence[Finding],
    run_ref: str,
    phase: str = "",
    expected_ports: Optional[Iterable[int]] = None,
) -> ScanPhaseResult:
    """Certify a raw run and assemble its immutable ``ScanPhaseResult``.

    ``expected_ports`` is the planned scope supplied by the caller; it takes
    precedence so that a missing planned port is visible as NOT_OBSERVED.
    When absent, the ``<scaninfo services>`` set is used, then the requested
    scope. Exactly one target is supported: one scanner execution scans one
    target, and silently dropping extra targets would be dishonest.
    """
    if not isinstance(raw, RawNmapResult):
        raise TypeError(f"raw: expected RawNmapResult, got {type(raw).__name__}")
    if not isinstance(invocation, InvocationEvidence):
        raise TypeError(f"invocation: expected InvocationEvidence, got {type(invocation).__name__}")
    if len(invocation.requested_targets) != 1:
        raise ValueError("build_phase_result supports exactly one requested target")
    if invocation.technique in (Technique.TCP_CONNECT, Technique.TCP_SYN):
        certificate = certify_tcp_run(raw, invocation)
        protocol = PortProtocol.TCP
    elif invocation.technique is Technique.UDP:
        certificate = certify_udp_run(raw, invocation)
        protocol = PortProtocol.UDP
    else:
        raise ValueError(f"build_phase_result does not support {invocation.technique}")

    root = None
    try:
        root = ET.fromstring(raw.stdout or "")
    except ET.ParseError:
        root = None
    if root is not None and root.tag != "nmaprun":
        root = None

    planned = frozenset(expected_ports) if expected_ports is not None else None
    if planned is None:
        planned = planned_ports_from_xml(root, protocol)
    if planned is None:
        planned = expand_scope(invocation.requested_scope)

    port_states: Mapping[int, PortPhaseState] = MappingProxyType({})
    if root is not None and planned:
        matches = [
            host for host in root.findall("host")
            if any(
                address.get("addr") == invocation.requested_targets[0]
                for address in host.findall("address")
            )
        ]
        if len(matches) == 1:
            port_states = extract_port_states(matches[0], planned, protocol)

    return ScanPhaseResult(
        protocol=protocol,
        target=invocation.requested_targets[0],
        completeness=certificate.completeness,
        process_rc=raw.returncode,
        timed_out=raw.timed_out,
        cancelled=raw.cancelled,
        launch_error=raw.launch_error,
        port_states=port_states,
        findings=tuple(findings),
        defects=certificate.degradation,
        run_ref=run_ref,
        invoked_argv=raw.argv_redacted,
        scope_signature=invocation.requested_scope,
        phase=phase,
    )


def defect_summary(defects: Iterable[CertificationDefect]) -> Tuple[str, ...]:
    """Return deterministic ``CODE`` / ``CODE@target`` strings for storage."""
    seen = set()
    for defect in defects:
        if not isinstance(defect, CertificationDefect):
            raise TypeError(f"defects: expected CertificationDefect, got {type(defect).__name__}")
        seen.add(defect.code if defect.target is None else f"{defect.code}@{defect.target}")
    return tuple(sorted(seen))
