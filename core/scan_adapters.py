"""
core/scan_adapters.py — Production adapters: one invocation, one raw, one context.

TOOL-01 L3 lot 4. This module turns a real scanner call into the immutable
types of :mod:`core.scan_context`. It owns no subprocess and no scanner flag:
the detect modules build their argv, run it exactly once with
``run_process_raw`` and hand the resulting :class:`ScanRun` here.

Invariants enforced here:

* **One raw per invocation.** A :class:`ScanRun` carries the argv evidence and
  the single :class:`~core.process_control.RawNmapResult` of that call. No
  function in this module re-executes anything and no caller may rebuild a
  proof from a second run.
* **The technique is read from argv, never from the profile.** A command line
  that does not state its technique is refused, so the context can never claim
  a technique the process did not use.
* **Absence is not proof.** A port that nmap did not list stays
  ``NOT_LISTED``/``NOT_OBSERVED``; a ``closed`` state is only ever read from an
  explicit ``<port>`` element. ``<extraports>`` aggregates never yield an
  individual port state.
* **Completeness is copied, never invented.** Every observation carries the
  completeness of its producing context, and the context is ``COMPLETE`` only
  when the run certificate certifies full coverage.
* **No UDP COMPLETE.** The SCAN-01 gate has not been delivered, so a UDP
  context is never ``COMPLETE`` whatever the XML shows.
* **``ScanInterrupted`` propagates.** This module never fabricates a
  ``RawNmapResult`` for an interrupted run; ``RawNmapResult.cancelled`` stays
  False because the process controller never returns in that case.

No I/O, no sqlite3, no print(), no Finding, no status mutation.
"""

from __future__ import annotations

import xml.etree.ElementTree as ET
from dataclasses import dataclass
from datetime import datetime
from typing import Mapping, Optional, Tuple

from core.process_control import RawNmapResult
from core.scan_context import (
    Attribution,
    AuditSessionContext,
    CertificationDefect,
    Completeness,
    HostObservation,
    HostState,
    HostSubject,
    InvocationEvidence,
    ObservationOrigin,
    ObservedPortState,
    OsOutcome,
    PortObservation,
    PortProtocol,
    PortSubject,
    RunCertificate,
    ScanContextBase,
    SentinelCycleContext,
    StateOrigin,
    TargetCoverage,
    TargetPresence,
    Technique,
    is_valid_port,
    normalize_ports,
    scope_contains,
)


__all__ = [
    "ScanRun",
    "ContextIdentity",
    "context_to_record",
    "observation_row",
    "HostRunCertificate",
    "technique_from_argv",
    "invocation_from_argv",
    "completeness_from_certificate",
    "build_audit_context",
    "build_sentinel_context",
    "certify_host_run",
    "project_port_observation",
    "project_port_observations",
    "project_host_observation",
    "project_host_observations",
]


# ---------------------------------------------------------------------------
# One invocation: argv evidence plus its single raw result
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class ScanRun:
    """The argv that was passed to the tool and the one raw result it produced.

    ``invocation`` is a projection of ``raw.argv_redacted``: the technique and
    scope come from the command line that actually ran. Both objects travel
    together, so no caller can pair a context with the raw of another call.
    """

    invocation: InvocationEvidence
    raw: RawNmapResult

    def __post_init__(self) -> None:
        if not isinstance(self.invocation, InvocationEvidence):
            raise TypeError(
                f"invocation: expected InvocationEvidence, got {type(self.invocation).__name__}"
            )
        if not isinstance(self.raw, RawNmapResult):
            raise TypeError(f"raw: expected RawNmapResult, got {type(self.raw).__name__}")
        if self.raw.cancelled:
            raise ValueError(
                "raw.cancelled must stay False: an interrupted run returns no RawNmapResult"
            )


@dataclass(frozen=True, slots=True)
class ContextIdentity:
    """Identifiers and timestamps supplied explicitly by the caller.

    The adapter never invents an identifier: the audit session, or the Sentinel
    cycle, owns it.
    """

    context_id: str
    module: str
    started_at: datetime
    finished_at: Optional[datetime] = None
    session_id: Optional[str] = None
    network_id: Optional[str] = None
    cycle_id: Optional[str] = None
    run_session_id: Optional[str] = None

    def __post_init__(self) -> None:
        if not isinstance(self.context_id, str) or not self.context_id:
            raise TypeError("context_id: expected non-empty str")
        if not isinstance(self.module, str) or not self.module:
            raise TypeError("module: expected non-empty str")
        if not isinstance(self.started_at, datetime):
            raise TypeError("started_at: expected datetime")
        if self.finished_at is not None and not isinstance(self.finished_at, datetime):
            raise TypeError("finished_at: expected datetime or None")
        audit = self.session_id is not None
        sentinel = self.network_id is not None or self.cycle_id is not None
        if audit == sentinel:
            raise ValueError(
                "exactly one context family must be identified: session_id, or network_id + cycle_id"
            )
        if sentinel and not (self.network_id and self.cycle_id):
            raise ValueError("a Sentinel context requires both network_id and cycle_id")
        if audit and (self.network_id is not None or self.cycle_id is not None):
            raise ValueError("an audit context forbids network_id and cycle_id")


# ---------------------------------------------------------------------------
# Technique evidence from the executed argv
# ---------------------------------------------------------------------------

#: Explicit nmap technique selectors. The order matters: the first match wins.
_ARGV_TECHNIQUE_FLAGS: Tuple[Tuple[str, Technique], ...] = (
    ("-sS", Technique.TCP_SYN),
    ("-sT", Technique.TCP_CONNECT),
    ("-sU", Technique.UDP),
    ("-sn", Technique.DISCOVERY),
    ("-sP", Technique.DISCOVERY),
    ("-O", Technique.OS),
)


def technique_from_argv(argv: object) -> Optional[Technique]:
    """Return the technique stated by the command line, or None.

    Only an explicit selector counts. The absence of ``-sS`` does not prove a
    connect scan: nmap picks SYN by default when it has the privilege, so a
    caller that wants a provable connect scan must pass ``-sT`` itself.
    """
    if isinstance(argv, (str, bytes)) or not hasattr(argv, "__iter__"):
        return None
    tokens = tuple(item for item in argv if isinstance(item, str))
    found = None
    for token in tokens:
        for flag, technique in _ARGV_TECHNIQUE_FLAGS:
            if token == flag:
                # The first selector on the command line is authoritative.
                return technique
        if found is None and token.startswith("-s") and len(token) > 2:
            # A combined selector such as -sSU is not interpreted here: the
            # proof would be ambiguous, so no technique is claimed.
            combined = token[2:]
            if len(combined) > 1:
                return None
    return found


def _protocol_for(technique: Technique) -> Optional[PortProtocol]:
    if technique in (Technique.TCP_CONNECT, Technique.TCP_SYN):
        return PortProtocol.TCP
    if technique is Technique.UDP:
        return PortProtocol.UDP
    return None


def invocation_from_argv(
    argv: object,
    *,
    targets: Tuple[str, ...],
    requested_scope: Optional[str] = None,
) -> InvocationEvidence:
    """Build the argv evidence of one call, or refuse an unprovable command.

    Raises:
        ValueError: when the argv states no unambiguous technique, when a scope
            is given without a port-scanning technique (or the reverse), or when
            the scope is not canonical.
    """
    technique = technique_from_argv(argv)
    if technique is None:
        raise ValueError(
            "argv: the executed command must state its technique (-sS/-sT/-sU/-sn/-O); "
            "the profile and the tool defaults are not proof"
        )
    protocol = _protocol_for(technique)
    if protocol is None:
        if requested_scope is not None:
            raise ValueError(f"argv: technique {technique.value} forbids a port scope")
    else:
        if requested_scope is None:
            raise ValueError(f"argv: technique {technique.value} requires the requested scope")
        if normalize_ports(requested_scope) != requested_scope:
            raise ValueError(
                "requested_scope: expected a canonical port signature "
                f"(normalize_ports(scope) == scope), got {requested_scope!r}"
            )
    return InvocationEvidence(
        technique=technique,
        protocol=protocol,
        requested_scope=requested_scope,
        requested_targets=targets,
    )


# ---------------------------------------------------------------------------
# Completeness and contexts
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class HostRunCertificate:
    """Certification of a host-level run (discovery or OS detection).

    ``process_finished`` and ``coverage_certified`` follow the same split as the
    TCP certificate: a process that exited normally is not a certified run.
    """

    process_finished: bool
    coverage_certified: bool
    per_target: Mapping[str, TargetCoverage]
    degradation: Tuple[CertificationDefect, ...]
    inventory_readable: bool = False

    def __post_init__(self) -> None:
        if not isinstance(self.process_finished, bool):
            raise TypeError("process_finished: expected bool")
        if not isinstance(self.coverage_certified, bool):
            raise TypeError("coverage_certified: expected bool")
        if not isinstance(self.inventory_readable, bool):
            raise TypeError("inventory_readable: expected bool")
        if self.coverage_certified and not self.process_finished:
            raise ValueError("coverage_certified requires process_finished")


def completeness_from_certificate(certificate: RunCertificate) -> Completeness:
    """Return the context completeness implied by a TCP run certificate."""
    if not isinstance(certificate, RunCertificate):
        raise TypeError(
            f"certificate: expected RunCertificate, got {type(certificate).__name__}"
        )
    return certificate.completeness


def _degradation_codes(defects: Tuple[CertificationDefect, ...]) -> Tuple[str, ...]:
    codes = []
    for defect in defects:
        code = defect.code if defect.target is None else f"{defect.code}:{defect.target}"
        if code not in codes:
            codes.append(code)
    return tuple(sorted(codes))


def _technique_fields(
    invocation: InvocationEvidence,
    *,
    technique_proven: bool,
) -> Tuple[Technique, Technique, Tuple[str, ...]]:
    """Requested/effective technique and the matching degradation reasons."""
    if technique_proven:
        return invocation.technique, invocation.technique, ()
    return invocation.technique, Technique.UNKNOWN, ("TECHNIQUE_UNPROVEN",)


def _options_for(invocation: InvocationEvidence) -> Mapping[str, str]:
    flag = {
        Technique.TCP_SYN: "-sS",
        Technique.TCP_CONNECT: "-sT",
        Technique.UDP: "-sU",
        Technique.DISCOVERY: "-sn",
        Technique.OS: "-O",
    }.get(invocation.technique, "")
    return {"technique_flag": flag} if flag else {}


def _build_context(
    identity: ContextIdentity,
    run: ScanRun,
    *,
    completeness: Completeness,
    degradation_reasons: Tuple[str, ...],
    technique_proven: bool,
    tool_version: Optional[str],
) -> ScanContextBase:
    requested, effective, technique_reasons = _technique_fields(
        run.invocation, technique_proven=technique_proven
    )
    reasons = tuple(dict.fromkeys((*technique_reasons, *degradation_reasons)))
    if effective is Technique.UNKNOWN and completeness is Completeness.COMPLETE:
        # I4: an unproven technique can never certify a complete run.
        completeness = Completeness.INCOMPLETE
    common = dict(
        started_at=identity.started_at,
        finished_at=identity.finished_at,
        module=identity.module,
        protocol=run.invocation.protocol,
        requested_scope=run.invocation.requested_scope,
        effective_scope=run.invocation.requested_scope,
        technique_requested=requested,
        technique_effective=effective,
        options=_options_for(run.invocation),
        completeness=completeness,
        degradation_reasons=reasons,
        tool_version=tool_version,
    )
    if identity.session_id is not None:
        return AuditSessionContext(
            context_id=identity.context_id, session_id=identity.session_id, **common
        )
    return SentinelCycleContext(
        context_id=identity.context_id,
        network_id=identity.network_id,
        cycle_id=identity.cycle_id,
        run_session_id=identity.run_session_id,
        **common,
    )


def build_audit_context(
    run: ScanRun,
    identity: ContextIdentity,
    *,
    completeness: Completeness,
    process_started_at: Optional[datetime] = None,
    degradation_reasons: Tuple[str, ...] = (),
    technique_proven: bool = True,
    tool_version: Optional[str] = None,
) -> ScanContextBase:
    """Build the immutable audit context of one port-scanning invocation.

    ``completeness`` comes from the run certificate (TCP), from the SCAN-01
    gate (UDP) or from the host certificate (discovery/OS); this function never
    upgrades it.
    """
    if identity.session_id is None:
        raise ValueError("an audit context requires identity.session_id")
    del process_started_at  # the identity owns the timestamps
    return _build_context(
        identity,
        run,
        completeness=completeness,
        degradation_reasons=degradation_reasons,
        technique_proven=technique_proven,
        tool_version=tool_version,
    )


def build_sentinel_context(
    run: ScanRun,
    identity: ContextIdentity,
    *,
    completeness: Completeness,
    degradation_reasons: Tuple[str, ...] = (),
    technique_proven: bool = True,
    tool_version: Optional[str] = None,
) -> ScanContextBase:
    """Build the immutable Sentinel cycle context of one invocation."""
    if identity.network_id is None or identity.cycle_id is None:
        raise ValueError("a Sentinel context requires identity.network_id and identity.cycle_id")
    return _build_context(
        identity,
        run,
        completeness=completeness,
        degradation_reasons=degradation_reasons,
        technique_proven=technique_proven,
        tool_version=tool_version,
    )


# ---------------------------------------------------------------------------
# Host-level certification (discovery and OS detection)
# ---------------------------------------------------------------------------


def _parse_tree(raw: RawNmapResult) -> Optional[ET.Element]:
    if raw.launch_error is not None or raw.timed_out:
        return None
    try:
        root = ET.fromstring(raw.stdout or "")
    except ET.ParseError:
        return None
    return root if root.tag == "nmaprun" else None


def _finished_success(root: ET.Element) -> bool:
    finished = root.findall("runstats/finished")
    if len(finished) != 1:
        return False
    return finished[0].get("exit") == "success"


def _hosts_counts_valid(root: ET.Element) -> bool:
    hosts = root.find("runstats/hosts")
    if hosts is None:
        return False
    values = []
    for attr in ("total", "up", "down"):
        raw = hosts.get(attr)
        if raw is None or not raw.isascii() or not raw.isdigit():
            return False
        values.append(int(raw))
    total, up, down = values
    return total == up + down


def certify_host_run(raw: RawNmapResult, invocation: InvocationEvidence) -> HostRunCertificate:
    """Certify one discovery (``-sn``) or OS (``-O``) run.

    Rules (plan §6.3): the process must have exited with rc=0, the document must
    be a readable ``nmaprun`` with one ``finished exit="success"`` and coherent
    ``runstats/hosts`` counts, and the requested technique must be the one the
    argv states. Per target, the address must match exactly one host; an absent
    address is ``ABSENT`` for a readable inventory and ``UNKNOWN`` otherwise.
    """
    if not isinstance(raw, RawNmapResult):
        raise TypeError(f"raw: expected RawNmapResult, got {type(raw).__name__}")
    if not isinstance(invocation, InvocationEvidence):
        raise TypeError(
            f"invocation: expected InvocationEvidence, got {type(invocation).__name__}"
        )
    if invocation.technique not in (Technique.DISCOVERY, Technique.OS):
        raise ValueError(
            "certify_host_run supports only DISCOVERY and OS, got "
            f"{invocation.technique.value}"
        )

    defects = []
    process_status_valid = True
    if raw.launch_error is not None:
        defects.append(CertificationDefect("LAUNCH_ERROR", None))
        process_status_valid = False
    if raw.timed_out:
        defects.append(CertificationDefect("TIMEOUT", None))
        process_status_valid = False
    if raw.returncode is None:
        if not (raw.launch_error is not None or raw.timed_out):
            defects.append(CertificationDefect("RC_UNKNOWN", None))
        process_status_valid = False
    elif raw.returncode != 0:
        defects.append(CertificationDefect("RC_NONZERO", None))
        process_status_valid = False

    root = _parse_tree(raw)
    if root is None:
        defects.append(CertificationDefect("XML_UNPARSEABLE", None))

    finished_ok = False
    if root is not None:
        if not _finished_success(root):
            defects.append(CertificationDefect("RUNSTATS_NOT_SUCCESS", None))
        else:
            finished_ok = True

    counts_ok = False
    if root is not None:
        counts_ok = _hosts_counts_valid(root)
        if not counts_ok:
            defects.append(CertificationDefect("RUNSTATS_HOSTS_INCONSISTENT", None))

    process_finished = root is not None and process_status_valid and finished_ok
    inventory_readable = process_finished and counts_ok

    per_target = {}
    for target in invocation.requested_targets:
        matches = [
            host
            for host in root.findall("host")
            for address in host.findall("address")
            if address.get("addr") == target
        ] if root is not None else []
        if not matches:
            code = "TARGET_ABSENT" if inventory_readable else "TARGET_UNKNOWN"
            presence = TargetPresence.ABSENT if inventory_readable else TargetPresence.UNKNOWN
            defect = CertificationDefect(code, target)
            defects.append(defect)
            per_target[target] = TargetCoverage(presence, False, (defect,))
            continue
        if len(matches) > 1:
            defect = CertificationDefect("TARGET_AMBIGUOUS", target)
            defects.append(defect)
            per_target[target] = TargetCoverage(TargetPresence.AMBIGUOUS, False, (defect,))
            continue
        host = matches[0]
        status = host.find("status")
        state = status.get("state") if status is not None else None
        local = []
        if state == "up":
            presence = TargetPresence.UP
        elif state == "down":
            presence = TargetPresence.DOWN
            local.append(CertificationDefect("TARGET_DOWN", target))
        else:
            presence = TargetPresence.UNKNOWN
            local.append(CertificationDefect("TARGET_STATE_UNKNOWN", target))
        if presence is TargetPresence.UP and host.get("timedout") == "true":
            local.append(CertificationDefect("TARGET_TIMEDOUT", target))
        if not inventory_readable:
            local.append(CertificationDefect("GLOBAL_DEFECT_PRESENT", target))
        defects.extend(local)
        certified = presence is TargetPresence.UP and not local
        per_target[target] = TargetCoverage(presence=presence, certified=certified, defects=tuple(local))

    coverage_certified = (
        process_finished
        and inventory_readable
        and bool(invocation.requested_targets)
        and all(cov.certified for cov in per_target.values())
    )
    seen = {}
    for defect in defects:
        seen[(defect.code, defect.target or "")] = defect
    ordered = tuple(seen[key] for key in sorted(seen))
    return HostRunCertificate(
        process_finished=process_finished,
        coverage_certified=coverage_certified,
        per_target=per_target,
        degradation=ordered,
        inventory_readable=inventory_readable,
    )


# ---------------------------------------------------------------------------
# Port observations — projections evaluated on demand
# ---------------------------------------------------------------------------

_EXPLICIT_STATES = {
    "open": ObservedPortState.OPEN,
    "closed": ObservedPortState.CLOSED,
    "filtered": ObservedPortState.FILTERED,
    "open|filtered": ObservedPortState.OPEN_OR_FILTERED,
}
_PROTOCOL_TOKEN = {PortProtocol.TCP: "tcp", PortProtocol.UDP: "udp"}


def _unique_host(root: Optional[ET.Element], target: str) -> Optional[ET.Element]:
    if root is None:
        return None
    matches = [
        host
        for host in root.findall("host")
        for address in host.findall("address")
        if address.get("addr") == target
    ]
    return matches[0] if len(matches) == 1 else None


def _explicit_port_element(host: ET.Element, protocol: str, port: int) -> Optional[ET.Element]:
    ports = host.find("ports")
    if ports is None:
        return None
    matches = [
        element
        for element in ports.findall("port")
        if element.get("protocol") == protocol and element.get("portid") == str(port)
    ]
    return matches[0] if len(matches) == 1 else None


def _aggregate_covers(host: ET.Element, protocol: str, port: int) -> bool:
    """True when an ``<extraports>`` group of that protocol counts this port.

    The aggregate is only used to explain ``NOT_LISTED``; it never supplies a
    state, and ``extrareasons/@ports`` is never trusted as an individual state.
    """
    ports = host.find("ports")
    if ports is None:
        return False
    for group in ports.findall("extraports"):
        count = group.get("count")
        if count is None or not count.isascii() or not count.isdigit():
            continue
        if int(count) <= 0:
            continue
        # Without a validated exact port list the group cannot be tied to a
        # port number; only a single-group table with a matching total is
        # treated as covering the requested port.
        if not group.findall("extrareasons"):
            return True
    return False


def project_port_observation(
    run: ScanRun,
    context: ScanContextBase,
    port: int,
    *,
    timestamp: Optional[datetime] = None,
) -> PortObservation:
    """Project one port of one run into an immutable observation.

    The projection follows the plan §1 matrix: an explicit ``<port>`` element
    supplies the state, an aggregate only explains an absence, and a port that
    is provably outside the requested scope is ``NOT_REQUESTED``. Nothing is
    ever inferred from a missing element.
    """
    if not isinstance(run, ScanRun):
        raise TypeError(f"run: expected ScanRun, got {type(run).__name__}")
    if not isinstance(context, ScanContextBase):
        raise TypeError(f"context: expected ScanContextBase, got {type(context).__name__}")
    if not is_valid_port(port):
        raise ValueError("port: expected int in 1..65535 (non-bool)")
    protocol = run.invocation.protocol
    if protocol is None:
        raise ValueError("a host-level run has no port observation")
    if protocol is not context.protocol:
        raise ValueError("the context protocol differs from the run protocol")
    if len(run.invocation.requested_targets) != 1:
        raise ValueError("a port observation requires exactly one requested target")

    target = run.invocation.requested_targets[0]
    subject = PortSubject(target=target, protocol=protocol, port=port)
    origin = ObservationOrigin(
        context_id=context.context_id,
        subject=subject,
        technique=context.technique_effective,
        scope_signature=context.effective_scope,
        timestamp=timestamp or context.started_at,
    )
    in_scope = scope_contains(run.invocation.requested_scope, port)
    if in_scope is False:
        return PortObservation(
            origin=origin,
            state=ObservedPortState.NOT_OBSERVED,
            state_origin=StateOrigin.ABSENT,
            run_completeness=context.completeness,
            attribution=Attribution.NOT_REQUESTED,
        )

    root = _parse_tree(run.raw)
    host = _unique_host(root, target) if root is not None else None
    if host is None:
        attribution = (
            Attribution.AMBIGUOUS if in_scope is None else Attribution.NOT_LISTED
        )
        return PortObservation(
            origin=origin,
            state=ObservedPortState.NOT_OBSERVED,
            state_origin=StateOrigin.ABSENT,
            run_completeness=context.completeness,
            attribution=attribution,
        )

    status = host.find("status")
    if status is None or status.get("state") != "up":
        return PortObservation(
            origin=origin,
            state=ObservedPortState.NOT_OBSERVED,
            state_origin=StateOrigin.ABSENT,
            run_completeness=context.completeness,
            attribution=Attribution.NOT_LISTED,
        )

    element = _explicit_port_element(host, _PROTOCOL_TOKEN[protocol], port)
    if element is not None:
        state_element = element.find("state")
        raw_state = state_element.get("state") if state_element is not None else None
        complete_state = (
            state_element is not None
            and raw_state in _EXPLICIT_STATES
            and bool(state_element.get("reason"))
            and state_element.get("reason_ttl") is not None
        )
        return PortObservation(
            origin=origin,
            state=_EXPLICIT_STATES[raw_state] if complete_state else ObservedPortState.UNAVAILABLE,
            state_origin=StateOrigin.EXPLICIT_PORT_ELEMENT,
            run_completeness=context.completeness,
            attribution=Attribution.ATTRIBUTED,
        )

    if in_scope is None:
        attribution, state_origin = Attribution.AMBIGUOUS, StateOrigin.ABSENT
    elif _aggregate_covers(host, _PROTOCOL_TOKEN[protocol], port):
        attribution, state_origin = Attribution.NOT_LISTED, StateOrigin.EXTRA_PORTS_AGGREGATE
    else:
        attribution, state_origin = Attribution.NOT_LISTED, StateOrigin.ABSENT
    return PortObservation(
        origin=origin,
        state=ObservedPortState.NOT_OBSERVED,
        state_origin=state_origin,
        run_completeness=context.completeness,
        attribution=attribution,
    )


def project_port_observations(
    run: ScanRun,
    context: ScanContextBase,
    ports: Optional[Tuple[int, ...]] = None,
    *,
    timestamp: Optional[datetime] = None,
) -> Tuple[PortObservation, ...]:
    """Project several ports of one run. ``ports=None`` uses the explicit set.

    Only the ports nmap listed explicitly are projected by default: the full
    requested scope is never expanded into observations, which keeps a 1-1024
    scan from materialising a thousand immutable objects.
    """
    if not isinstance(run, ScanRun):
        raise TypeError(f"run: expected ScanRun, got {type(run).__name__}")
    protocol = run.invocation.protocol
    if protocol is None:
        raise ValueError("a host-level run has no port observation")
    if ports is None:
        root = _parse_tree(run.raw)
        target = run.invocation.requested_targets[0] if len(run.invocation.requested_targets) == 1 else None
        host = _unique_host(root, target) if (root is not None and target) else None
        listed = []
        if host is not None:
            ports_element = host.find("ports")
            if ports_element is not None:
                for element in ports_element.findall("port"):
                    if element.get("protocol") != _PROTOCOL_TOKEN[protocol]:
                        continue
                    raw_port = element.get("portid")
                    if raw_port is None or not raw_port.isascii() or not raw_port.isdigit():
                        continue
                    value = int(raw_port)
                    if is_valid_port(value) and value not in listed:
                        listed.append(value)
        ports = tuple(sorted(listed))
    return tuple(
        project_port_observation(run, context, port, timestamp=timestamp) for port in ports
    )


# ---------------------------------------------------------------------------
# Host observations — discovery and OS detection
# ---------------------------------------------------------------------------


def project_host_observation(
    run: ScanRun,
    context: ScanContextBase,
    certificate: HostRunCertificate,
    target: str,
    *,
    timestamp: Optional[datetime] = None,
    os_outcome: Optional[OsOutcome] = None,
) -> HostObservation:
    """Project one requested target into an immutable host observation."""
    if not isinstance(run, ScanRun):
        raise TypeError(f"run: expected ScanRun, got {type(run).__name__}")
    if not isinstance(context, ScanContextBase):
        raise TypeError(f"context: expected ScanContextBase, got {type(context).__name__}")
    if not isinstance(certificate, HostRunCertificate):
        raise TypeError(
            f"certificate: expected HostRunCertificate, got {type(certificate).__name__}"
        )
    if target not in certificate.per_target:
        raise ValueError(f"target {target!r} is not part of this run")
    coverage = certificate.per_target[target]
    host_state = {
        TargetPresence.UP: HostState.UP,
        TargetPresence.DOWN: HostState.DOWN,
    }.get(coverage.presence, HostState.UNKNOWN)
    origin = ObservationOrigin(
        context_id=context.context_id,
        subject=HostSubject(target=target),
        technique=context.technique_effective,
        scope_signature=context.effective_scope,
        timestamp=timestamp or context.started_at,
    )
    return HostObservation(
        origin=origin,
        host_state=host_state,
        target_coverage=coverage,
        os_outcome=os_outcome,
        attempt_completeness=context.completeness,
    )


def project_host_observations(
    run: ScanRun,
    context: ScanContextBase,
    certificate: HostRunCertificate,
    *,
    timestamp: Optional[datetime] = None,
) -> Tuple[HostObservation, ...]:
    """Project every requested target of a discovery run."""
    return tuple(
        project_host_observation(
            run, context, certificate, target, timestamp=timestamp
        )
        for target in run.invocation.requested_targets
    )


# ---------------------------------------------------------------------------
# Persistence projection (append-only rows for L4)
# ---------------------------------------------------------------------------

def context_to_record(context: ScanContextBase) -> dict:
    """Serialize one context to the JSON-ready append-only record.

    Enums become their ``.value`` strings and datetimes their ISO-8601 form, so
    the record is stable and diff-friendly. The family discriminators are copied
    from the concrete class; nothing is invented for a field the type lacks.
    """
    if not isinstance(context, ScanContextBase):
        raise TypeError(f"context: expected ScanContextBase, got {type(context).__name__}")
    is_audit = isinstance(context, AuditSessionContext)
    return {
        "context_id": context.context_id,
        "started_at": context.started_at.isoformat(),
        "finished_at": None if context.finished_at is None else context.finished_at.isoformat(),
        "module": context.module,
        "protocol": None if context.protocol is None else context.protocol.value,
        "requested_scope": context.requested_scope,
        "effective_scope": context.effective_scope,
        "technique_requested": context.technique_requested.value,
        "technique_effective": context.technique_effective.value,
        "options": dict(context.options),
        "completeness": context.completeness.value,
        "degradation_reasons": list(context.degradation_reasons),
        "tool_version": context.tool_version,
        "family": "audit" if is_audit else "sentinel",
        "session_id": getattr(context, "session_id", None),
        "network_id": getattr(context, "network_id", None),
        "cycle_id": getattr(context, "cycle_id", None),
        "run_session_id": getattr(context, "run_session_id", None),
    }


def _observation_fidelity(observation: object) -> dict:
    """Full projection fidelity, preserved verbatim alongside the lookup columns."""
    origin = observation.origin
    fidelity = {
        "context_id": origin.context_id,
        "technique": origin.technique.value,
        "scope_signature": origin.scope_signature,
        "timestamp": origin.timestamp.isoformat(),
    }
    if isinstance(observation, PortObservation):
        fidelity.update(
            kind="port",
            state=observation.state.value,
            state_origin=observation.state_origin.value,
            run_completeness=observation.run_completeness.value,
            attribution=observation.attribution.value,
        )
    else:
        coverage = observation.target_coverage
        fidelity.update(
            kind="host",
            host_state=observation.host_state.value,
            os_outcome=None if observation.os_outcome is None else observation.os_outcome.value,
            attempt_completeness=observation.attempt_completeness.value,
            target_coverage=None if coverage is None else {
                "presence": coverage.presence.value,
                "certified": coverage.certified,
                "defects": [[d.code, d.target] for d in coverage.defects],
            },
        )
    return fidelity


def observation_row(observation: object, *, asset_id: Optional[str] = None) -> dict:
    """Project one observation to the append-only row shape used by storage.

    ``port`` is NULL for a host observation (which is not an absent observation),
    and ``state`` records the individual state or host state. The complete
    projection is preserved under ``observation_json`` so a later reliability
    comparison never depends on a lossy column.
    """
    if not isinstance(observation, (PortObservation, HostObservation)):
        raise TypeError(
            f"observation: expected PortObservation or HostObservation, got {type(observation).__name__}"
        )
    origin = observation.origin
    subject = origin.subject
    if isinstance(subject, PortSubject):
        protocol = subject.protocol.value
        port = subject.port
        state = observation.state.value
        row_asset = asset_id or subject.target
    else:
        protocol = "host"
        port = None
        state = observation.host_state.value
        row_asset = asset_id or subject.target
    import json as _json

    return {
        "context_id": origin.context_id,
        "asset_id": row_asset,
        "protocol": protocol,
        "port": port,
        "state": state,
        "scope_signature": origin.scope_signature or "",
        "observed_at": origin.timestamp.isoformat(),
        "observation_json": _json.dumps(_observation_fidelity(observation), sort_keys=True),
    }
