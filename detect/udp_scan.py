"""
detect/udp_scan.py — UDP port scanner

Pipeline step: DETECT
Role: Identify open UDP ports on a target host.
      One Finding per open port — never for closed or open|filtered ports.

UDP scanning is fundamentally different from TCP:
  - No handshake — nmap sends a UDP packet and waits
  - "open" means a response was received (rare — most services don't reply)
  - "open|filtered" means no response — could be open or firewalled
  - "closed" means an ICMP port unreachable was received

Only "open" ports produce Findings. "open|filtered" are excluded —
they cannot be confirmed without a service-specific probe.

nmap command used:
    nmap -sU -oX - -p <ports> <target>

    -sU : UDP scan (requires root on Linux)
    No version detection is performed in V1: -sV on UDP is an opt-in that
    requires the D07 laboratory measurement (SCAN-01 D-5).

    On Linux, when SentinelX is not root, only this Nmap process is launched
    through sudo (core/nmap_privileges.py). SentinelX itself stays unprivileged.

    A result is accepted only when the XML proves a finished run and a complete
    port table for an up host. A well-formed but incomplete document is a
    failure, never an empty successful scan.

Confidence rules:
    CONFIRMED — port responded (rare for UDP)
    PROBABLE  — service version detected from response
    POSSIBLE  — open|filtered → excluded from Findings (not reported)

Rules enforced here:
- ZERO import sqlite3
- ZERO print() — display via core/logger.py
- ZERO risk_score calculation
- ALWAYS return List[Finding] — one per confirmed open UDP port
- ALWAYS ask (y/n) confirmation before scan
- NEVER report closed or open|filtered ports
"""

import re
import shlex
import subprocess
import uuid
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

import typer

from core.finding import (
    Finding,
    Evidence,
    Category,
    Severity,
    Confidence,
    Exposure,
)
from core.logger import display
from core.nmap_privileges import SudoUnavailable, build_nmap_command
from core.platform_runtime import redact_argv
from core.process_control import RawNmapResult
from core.scan_context import (
    InvocationEvidence,
    PortProtocol,
    Technique,
    normalize_ports,
)
from core.scan_phase import ScanPhaseResult, build_phase_result, expand_scope
from core.target_validation import validate_target
from rich.progress import Progress, SpinnerColumn, TextColumn


# Top UDP ports — scanning all 65535 UDP ports takes hours
DEFAULT_UDP_PORTS = "53,67,68,69,123,137,138,139,161,162,500,514,520,1194,1900,4500,5353"

# SCAN-01 D-5: no --version-intensity without -sV. The flag is inert unless a
# version scan is requested, so advertising it in a UDP profile would claim a
# service-detection behaviour the scan never performs. UDP -sV stays an
# explicit opt-in to be decided after the D07 laboratory measurement.
PROFILE_FLAGS = {
    "normal":     ["-sU", "-T3"],
    "stealth":    ["-sU", "-T2"],
    "aggressive": ["-sU", "-T4"],
}


# ---------------------------------------------------------------------------
# Public scan outcomes
# ---------------------------------------------------------------------------

class UdpScanFailed(Exception):
    """Raised when a UDP scan cannot produce a valid result."""


class UdpScanCancelled(Exception):
    """Raised when the user cancels a UDP scan."""


class UdpScanFindings(list):
    """List-compatible UDP findings carrying the Nmap states and proof."""

    def __init__(
        self,
        findings: List[Finding],
        states: Dict[int, str],
        phase_result: Optional[ScanPhaseResult] = None,
        run_ref: str = "",
        argv: Tuple[str, ...] = (),
    ):
        super().__init__(findings)
        self.states = states
        self.phase_result = phase_result
        self.run_ref = run_ref
        self.argv = tuple(argv)


# R2.2 §C.8 / INV-4: until the SCAN-01 UDP completeness gate is defined and
# validated, a UDP run is never claimed complete. This is the exact user-facing
# message for every successful UDP run, with or without open ports.
UDP_COMPLETENESS_UNAVAILABLE_MESSAGE = (
    "UDP scan finished — SCAN-01 gate unavailable; coverage not certified."
)


def _parse_portid(port_elem: ET.Element) -> Optional[int]:
    """Return a valid 1-65535 portid, or None for a malformed/missing value."""
    raw = port_elem.get("portid")
    if raw is None or not raw.isascii() or not raw.isdigit():
        return None
    if len(raw) > 5:
        return None
    value = int(raw)
    if not 1 <= value <= 65535:
        return None
    return value


# ---------------------------------------------------------------------------
# Public entry point
# ---------------------------------------------------------------------------

def udp_scan(
    target: str,
    session_id: str,
    profile: str = "normal",
    ports: str = DEFAULT_UDP_PORTS,
    auto_confirm: bool = False,
) -> List[Finding]:
    """Scan UDP ports on a target and return one Finding per confirmed open port.

    On Linux, when SentinelX is not root, only the Nmap UDP process is launched
    through sudo; SentinelX and its data stay under the invoking user.
    Asks for (y/n) confirmation before sending any traffic,
    unless auto_confirm=True (used by netlab scan --yes pipeline).

    Args:
        target:       IP address or hostname to scan.
        session_id:   Current audit session ID.
        profile:      Scan profile — normal, stealth, aggressive.
        ports:        Port list/range (nmap format).
        auto_confirm: If True, skip the (y/n) prompt. Default False.

    Returns:
        List[Finding]: One Finding per confirmed open UDP port. Empty only
                       when the scan succeeds and no open ports are found.

    Raises:
        UdpScanFailed: If Nmap fails or returns invalid/incomplete XML.
        UdpScanCancelled: If the user cancels this host scan.
        TargetValidationError: If the target is not an admitted target form.
    """
    target = validate_target(target)

    if profile not in PROFILE_FLAGS:
        display(f"[red]Unknown profile '{profile}'. Using 'normal'.[/red]")
        profile = "normal"

    if not auto_confirm:
        confirmed = typer.confirm(
            f"[Analyse UDP] Analyser les ports UDP sur {target} (profil : {profile})? "
            f"[nécessite root, peut être lent]"
        )
        if not confirmed:
            display("[yellow]Analyse UDP annulée.[/yellow]")
            raise UdpScanCancelled(f"User cancelled UDP scan for {target}")

    display(f"[cyan]Analyse des ports UDP en cours sur {target} (profil : {profile})...[/cyan]")
    display("[dim]L'analyse UDP est lente — seuls les ports courants sont analysés par défaut.[/dim]")

    with Progress(
        SpinnerColumn(),
        TextColumn("[cyan]{task.description}[/cyan]"),
        transient=True,
    ) as progress:
        progress.add_task(f"Analyse UDP en cours sur {target}", total=None)
        xml_output = _run_nmap_udp(target, profile, ports)

    if not xml_output:
        display(f"[yellow]Aucune réponse de l'analyse UDP sur {target}.[/yellow]")
        raise UdpScanFailed(f"Nmap UDP scan returned no result for {target}")

    _check_udp_xml(xml_output, target)

    argv = tuple(_udp_command(target, profile, ports))
    run_ref = uuid.uuid4().hex[:16]
    findings, states = _parse_udp_xml_with_states(
        xml_output, target, session_id, argv=argv, run_ref=run_ref,
    )
    raw = RawNmapResult(
        argv_redacted=redact_argv(list(argv)),
        returncode=0,
        stdout=xml_output,
        stderr_redacted="",
        timed_out=False,
        cancelled=False,
        launch_error=None,
        duration=0.0,
    )
    invocation = InvocationEvidence(
        technique=Technique.UDP,
        protocol=PortProtocol.UDP,
        requested_scope=normalize_ports(ports),
        requested_targets=(target,),
    )
    phase_result = build_phase_result(
        raw=raw,
        invocation=invocation,
        findings=findings,
        run_ref=run_ref,
        phase="udp_scan",
        expected_ports=expand_scope(invocation.requested_scope),
    )
    findings = UdpScanFindings(
        findings, states, phase_result=phase_result, run_ref=run_ref, argv=argv,
    )

    if findings:
        display(f"[green]Analyse UDP terminée — {len(findings)} port(s) ouvert(s) confirmé(s).[/green]")
    else:
        display(f"[yellow]Analyse UDP terminée — aucun port UDP ouvert confirmé sur {target}.[/yellow]")

    # Never claim completeness: the UDP gate is not defined yet (R2.2 §C.8).
    # TOOL-01 §6.5: a finished process is not a certified coverage. The SCAN-01
    # gate that would prove UDP completeness has not been delivered, so the
    # message never claims a complete scan and never varies with the port count.
    if findings:
        display(f"[green]{UDP_GATE_MESSAGE}[/green]")
        display(f"[dim]Confirmed open UDP port(s): {len(findings)}.[/dim]")
    else:
        display(f"[yellow]{UDP_GATE_MESSAGE}[/yellow]")
        display(f"[dim]No confirmed open UDP port on {target}.[/dim]")

    return findings


UDP_GATE_MESSAGE = (
    "UDP scan finished — SCAN-01 gate unavailable; coverage not certified."
)


def _udp_base_command(
    target: str,
    profile: str = "normal",
    ports: str = DEFAULT_UDP_PORTS,
) -> List[str]:
    """Build the unprivileged nmap argv of one UDP scan."""
    flags = list(PROFILE_FLAGS.get(profile, PROFILE_FLAGS["normal"]))
    return ["nmap"] + flags + ["-oX", "-", "-p", ports, target]


def build_udp_command(
    target: str,
    profile: str = "normal",
    ports: str = DEFAULT_UDP_PORTS,
) -> List[str]:
    """Build the exact nmap argv of one UDP scan (``-sU`` is always present).

    Uses the SCAN-SUDO-01 targeted privilege mechanism: on Linux, when the
    process is not root, ``sudo`` prefixes only this Nmap command. Raises
    :class:`SudoUnavailable` when targeted privilege is required but cannot
    be obtained; no unprivileged UDP command is returned.
    """
    return build_nmap_command(_udp_base_command(target, profile, ports), privileged=True)


def udp_scan_with_context(
    target: str,
    session_id: str,
    profile: str = "normal",
    ports: str = DEFAULT_UDP_PORTS,
    *,
    context_id: str,
    timeout: int = 600,
    auto_confirm: bool = False,
    module: str = "udp_scan",
) -> "UdpScanEvidence":
    """Run one UDP scan and return findings plus the evidence of that call.

    One nmap process only. The context is never ``COMPLETE``: the SCAN-01 gate
    that would certify UDP coverage has not been delivered, so the honest
    completeness is ``INCOMPLETE`` and the message says the coverage is not
    certified. Findings keep their existing contract.

    Args:
        target: IP or hostname.
        session_id: Current audit session ID.
        profile: Scan profile key.
        ports: Port list/range (nmap format).
        context_id: Identifier owned by the caller.
        timeout: Process timeout in seconds.
        auto_confirm: If False, ask for confirmation first.
        module: Context module label.

    Returns:
        UdpScanEvidence: Findings, argv evidence, raw result, context and
        observations.
    """
    from datetime import datetime, timezone

    target = validate_target(target)

    from core.process_control import run_process_raw
    from core.scan_adapters import (
        ContextIdentity,
        ScanRun,
        build_audit_context,
        invocation_from_argv,
        project_port_observations,
    )
    from core.scan_context import (
        Completeness,
        InvocationEvidence,
        PortProtocol,
        Technique,
        normalize_ports,
    )

    if profile not in PROFILE_FLAGS:
        display(f"[red]Unknown profile '{profile}'. Using 'normal'.[/red]")
        profile = "normal"

    if not auto_confirm:
        confirmed = typer.confirm(
            f"[Analyse UDP] Scan UDP ports on {target} (profile: {profile})? "
            f"[requires root, may be slow]"
        )
        if not confirmed:
            display("[yellow]Analyse UDP annulée.[/yellow]")
            raise UdpScanCancelled(f"User cancelled UDP scan for {target}")

    requested_scope = normalize_ports(ports)
    if requested_scope is None:
        raise UdpScanFailed(f"invalid port specification: {ports!r}")

    started_at = datetime.now(timezone.utc)
    try:
        argv = build_udp_command(target, profile, ports)
    except SudoUnavailable as exc:
        # No process was started: return an explicit FAILED evidence object,
        # never a successful/complete scan or an empty network conclusion.
        display(f"[red]{exc}[/red]")
        planned_argv = _udp_base_command(target, profile, ports)
        invocation = invocation_from_argv(
            planned_argv, targets=(target,), requested_scope=requested_scope
        )
        finished_at = datetime.now(timezone.utc)
        raw = RawNmapResult(
            argv_redacted=redact_argv(planned_argv),
            returncode=None,
            stdout="",
            stderr_redacted="",
            timed_out=False,
            cancelled=False,
            launch_error="SudoUnavailable",
            duration=0.0,
        )
        run = ScanRun(invocation=invocation, raw=raw)
        identity = ContextIdentity(
            context_id=context_id,
            module=module,
            started_at=started_at,
            finished_at=finished_at,
            session_id=session_id,
        )
        context = build_audit_context(
            run,
            identity,
            completeness=Completeness.FAILED,
            degradation_reasons=("SCAN01_GATE_UNAVAILABLE", "SUDO_UNAVAILABLE"),
        )
        return UdpScanEvidence(
            findings=[],
            run=run,
            context=context,
            observations=(),
        )

    invocation = invocation_from_argv(
        argv, targets=(target,), requested_scope=requested_scope
    )
    raw = run_process_raw(argv, timeout)
    finished_at = datetime.now(timezone.utc)
    run = ScanRun(invocation=invocation, raw=raw)

    # SCAN-01 gate: a UDP run is never certified complete here.
    if raw.launch_error is not None:
        completeness = Completeness.FAILED
    elif raw.timed_out:
        completeness = Completeness.TIMEOUT
    elif raw.returncode not in (0,):
        completeness = Completeness.FAILED
    else:
        completeness = Completeness.INCOMPLETE
    identity = ContextIdentity(
        context_id=context_id,
        module=module,
        started_at=started_at,
        finished_at=finished_at,
        session_id=session_id,
    )
    context = build_audit_context(
        run,
        identity,
        completeness=completeness,
        degradation_reasons=("SCAN01_GATE_UNAVAILABLE",),
    )
    if completeness in (Completeness.FAILED, Completeness.TIMEOUT):
        findings = []
    else:
        findings = _parse_udp_xml(raw.stdout or "", target, session_id)
    observations = project_port_observations(run, context, timestamp=finished_at)
    return UdpScanEvidence(
        findings=findings,
        run=run,
        context=context,
        observations=observations,
    )


@dataclass(frozen=True)
class UdpScanEvidence:
    """One UDP invocation: findings plus the immutable evidence of that call."""

    findings: List[Finding]
    run: "object"        # core.scan_adapters.ScanRun
    context: "object"    # core.scan_context.ScanContextBase
    observations: tuple

    @property
    def coverage_certified(self) -> bool:
        """UDP coverage is never certified while the SCAN-01 gate is absent."""
        return False


# ---------------------------------------------------------------------------
# nmap subprocess
# ---------------------------------------------------------------------------

def _udp_command(target: str, profile: str, ports: str) -> List[str]:
    """Build the exact nmap argv used for one UDP scan (execution + evidence)."""
    flags = PROFILE_FLAGS.get(profile, PROFILE_FLAGS["normal"])
    base_cmd = ["nmap"] + flags + ["-oX", "-", "-p", ports, target]
    return build_nmap_command(base_cmd, privileged=True)


def _run_nmap_udp(target: str, profile: str, ports: str) -> Optional[str]:
    """Run nmap UDP scan and return raw XML output.

    Args:
        target:  IP or hostname.
        profile: Scan profile key.
        ports:   Port list/range string.

    Returns:
        str: Raw XML from nmap, or None on error.
    """
    try:
        # UDP scanning always needs raw-packet privileges on Linux.
        cmd = _udp_command(target, profile, ports)
    except SudoUnavailable as exc:
        display(f"[red]{exc}[/red]")
        return None
    try:
        from core.terminal_state import terminal_state_guard

        with terminal_state_guard():
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=600,  # UDP scans are slower
            )
        if result.returncode != 0:
            display(f"[red]nmap UDP scan failed (exit {result.returncode}): "
                    f"{result.stderr.strip()[:200]}[/red]")
            # Never turn a privilege/error exit into a successful empty scan.
            return None
        return result.stdout if result.stdout.strip() else None
    except FileNotFoundError:
        display("[red]nmap not found. Run 'netlab doctor'.[/red]")
        return None
    except subprocess.TimeoutExpired:
        display("[yellow]nmap UDP scan timed out after 600s.[/yellow]")
        return None
    except Exception as exc:
        display(f"[red]nmap error: {exc}[/red]")
        return None


# ---------------------------------------------------------------------------
# XML completeness gate
# ---------------------------------------------------------------------------

# A UDP scan covers at most the 65535 port numbers, so no port count nmap writes
# can exceed it. nmap writes counts as canonical decimal integers.
MAX_UDP_PORT_COUNT = 65535
_UDP_COUNT_RE = re.compile(r"0|[1-9][0-9]*")


def _parse_udp_port_count(value: Optional[str], minimum: int) -> Optional[int]:
    """Return an nmap port count as an int, or None when it is not valid."""
    if value is None or _UDP_COUNT_RE.fullmatch(value) is None:
        return None
    count = int(value)
    if count < minimum or count > MAX_UDP_PORT_COUNT:
        return None
    return count


def _planned_udp_port_count(root: ET.Element, target: str) -> int:
    """Return how many UDP ports nmap planned for this scan.

    nmap prints one <scaninfo protocol="udp"> for a UDP scan. Its numservices
    value is the number of port numbers that must be accounted for. Every UDP
    scaninfo must agree, otherwise the table cannot be validated.
    """
    planned = None
    for scaninfo in root.findall("scaninfo"):
        if scaninfo.get("protocol") != "udp":
            continue
        count = _parse_udp_port_count(scaninfo.get("numservices"), minimum=1)
        if count is None:
            raise UdpScanFailed(
                f"nmap XML for {target} has an invalid UDP planned port count: "
                f"{scaninfo.get('numservices')!r}"
            )
        if planned is not None and count != planned:
            raise UdpScanFailed(
                f"nmap XML for {target} has conflicting UDP planned port counts"
            )
        planned = count
    if planned is None:
        raise UdpScanFailed(
            f"nmap XML for {target} has no UDP scaninfo: planned ports unknown"
        )
    return planned


def _recorded_udp_port_states(ports: ET.Element, target: str) -> Optional[int]:
    """Count the port states nmap recorded in one host's <ports> table.

    nmap writes a port either as an explicit <port> (open, closed or
    open|filtered) or inside an <extraports state="..." count="N"> group that
    summarises N ports of one state. A port state is only counted when the
    port actually carries a state: an explicit <port> without a <state>
    element, an <extraports> group without a state, and a group without a
    valid count all mean the table cannot be accounted for, so None is
    returned and the scan fails.
    """
    total = 0
    seen_udp_ports = set()
    for port_elem in ports.findall("port"):
        if port_elem.get("protocol") != "udp":
            continue
        port_id = port_elem.get("portid")
        if port_id in seen_udp_ports:
            raise UdpScanFailed(
                f"nmap XML for {target} records UDP port {port_id} more than once"
            )
        if port_elem.find("state") is None:
            raise UdpScanFailed(
                f"nmap XML for {target} records UDP port {port_id} without a state"
            )
        seen_udp_ports.add(port_id)
        total += 1
    for group in ports.findall("extraports"):
        if not group.get("state"):
            raise UdpScanFailed(
                f"nmap XML for {target} has an <extraports> group without a state"
            )
        count = _parse_udp_port_count(group.get("count"), minimum=0)
        if count is None:
            return None
        total += count
    return total


def _check_udp_xml(xml_output: str, target: str) -> None:
    """Refuse nmap XML that does not prove a completed UDP scan of an up host.

    A UDP scan is a success only when the XML shows, for the target:
      - a well-formed nmaprun document,
      - a finished run (runstats/finished, with exit="success" when present),
      - a host whose status is "up" and that nmap did not flag as timedout,
      - a port table for that host,
      - a planned UDP port count (scaninfo numservices): an integer from 1 to
        MAX_UDP_PORT_COUNT on which every UDP scaninfo agrees,
      - exactly that many UDP port states recorded: every explicit <port>
        entry must carry a <state> element, and every <extraports> group must
        carry a state and a valid count (0 to MAX_UDP_PORT_COUNT).

    Zero open ports is still a success when all of the above hold. In
    particular, a well-formed but semantically empty document such as
    <nmaprun/> is a failure, never an empty successful scan.
    """
    try:
        root = ET.fromstring(xml_output)
    except ET.ParseError as exc:
        display("[red]Failed to parse nmap UDP XML output.[/red]")
        raise UdpScanFailed(f"Invalid nmap UDP XML output for {target}") from exc

    if root.tag != "nmaprun":
        raise UdpScanFailed(f"Unexpected nmap XML root for {target}: {root.tag}")

    finished = root.find("runstats/finished")
    if finished is None or finished.get("exit", "success") != "success":
        raise UdpScanFailed(f"nmap UDP run for {target} is not proven finished")

    up_hosts = [
        host for host in root.findall("host")
        if host.find("status") is not None
        and host.find("status").get("state") == "up"
    ]
    if not up_hosts:
        display(f"[yellow]Host {target} is DOWN or was not reported by nmap.[/yellow]")
        raise UdpScanFailed(f"Host {target} is DOWN or not reported by nmap")

    if up_hosts[0].get("timedout") == "true":
        raise UdpScanFailed(f"nmap stopped the UDP scan of {target} on its host timeout")

    ports = up_hosts[0].find("ports")
    if ports is None:
        raise UdpScanFailed(f"nmap XML for {target} has no UDP port table")

    planned = _planned_udp_port_count(root, target)
    recorded = _recorded_udp_port_states(ports, target)
    if recorded is None:
        raise UdpScanFailed(
            f"nmap XML for {target} has an invalid <extraports> count "
            f"(expected 0 to {MAX_UDP_PORT_COUNT})"
        )
    if recorded < planned:
        raise UdpScanFailed(
            f"nmap XML for {target} records {recorded} of {planned} planned UDP "
            "port state(s): partial port table"
        )
    if recorded > planned:
        raise UdpScanFailed(
            f"nmap XML for {target} records {recorded} UDP port state(s) "
            f"for {planned} planned port(s)"
        )


# ---------------------------------------------------------------------------
# XML parser
# ---------------------------------------------------------------------------

def _parse_udp_xml_with_states(
    xml_output: str,
    target: str,
    session_id: str,
    *,
    argv: Optional[Tuple[str, ...]] = None,
    run_ref: str = "",
) -> Tuple[List[Finding], Dict[int, str]]:
    """Parse nmap XML and build one Finding per confirmed open UDP port.

    Only ports with state="open" produce a Finding.
    "open|filtered" and "closed" are explicitly excluded but their state is
    retained in the returned map so the phase result can report them.

    Args:
        xml_output: Raw XML string from nmap.
        target:     IP or hostname scanned.
        session_id: Current audit session ID.
        argv:       Real nmap argv of that run, when known.
        run_ref:    Opaque reference to the persisted run details row.

    Returns:
        Tuple[List[Finding], Dict[int, str]]: Open findings and the Nmap state
        for every explicit UDP port.
    """
    try:
        root = ET.fromstring(xml_output)
    except ET.ParseError as exc:
        display("[red]Failed to parse nmap UDP XML output.[/red]")
        # SILENT EMPTY RESULT IS FORBIDDEN: unparseable XML proves nothing and
        # must never be returned as "no open UDP port".
        raise UdpScanFailed(f"Invalid nmap UDP XML output for {target}") from exc

    command = shlex.join(redact_argv(list(argv))) if argv else ""
    findings = []
    states: Dict[int, str] = {}

    for host in root.findall("host"):
        addr_elem = host.find("address[@addrtype='ipv4']")
        host_ip = addr_elem.get("addr", target) if addr_elem is not None else target

        ports_elem = host.find("ports")
        if ports_elem is None:
            continue

        for port_elem in ports_elem.findall("port"):
            if port_elem.get("protocol") != "udp":
                continue

            state_elem = port_elem.find("state")
            if state_elem is None:
                continue

            state = state_elem.get("state", "")
            port_num = _parse_portid(port_elem)
            if port_num is None:
                # Never coerce an unreadable portid to 0 or skip it silently:
                # the XML is not trustworthy for this host.
                raise UdpScanFailed(
                    f"Invalid UDP portid in nmap XML for {target}: "
                    f"{port_elem.get('portid')!r}"
                )
            states[port_num] = state

            # Strict: only "open" — never "open|filtered"
            if state != "open":
                continue

            service_elem = port_elem.find("service")
            service_name, service_version, confidence = _extract_udp_service(service_elem)

            findings.append(Finding(
                session_id=session_id,
                module="udp_scan",
                target_ip=host_ip,
                target_port=port_num,
                target_service=service_name,
                service_version=service_version,
                category=Category.SERVICE,
                severity=Severity.INFO,
                confidence=confidence,
                exposure=Exposure.INTERNAL,
                evidence=Evidence(
                    raw=ET.tostring(port_elem, encoding="unicode"),
                    command=command,
                    run_ref=run_ref,
                ),
                explanation=None,
                cve_refs=[],
                risk_score=None,
            ))

    return findings, states


def _parse_udp_xml(
    xml_output: str,
    target: str,
    session_id: str,
) -> List[Finding]:
    """Parse nmap XML while preserving the existing open-finding contract."""
    findings, _ = _parse_udp_xml_with_states(xml_output, target, session_id)
    return findings


def _extract_udp_service(
    service_elem: Optional[ET.Element],
) -> tuple[str, str, Confidence]:
    """Extract service info from a nmap UDP <service> element.

    UDP services that respond are rare — when they do, it's CONFIRMED.

    Args:
        service_elem: The <service> XML element, may be None.

    Returns:
        Tuple[str, str, Confidence]: (service_name, version_string, confidence)
    """
    if service_elem is None:
        return "", "", Confidence.CONFIRMED

    name = service_elem.get("name", "")
    product = service_elem.get("product", "")
    version = service_elem.get("version", "")
    extrainfo = service_elem.get("extrainfo", "")
    method = service_elem.get("method", "table")

    parts = [p for p in [product, version, extrainfo] if p]
    version_str = " ".join(parts)

    if method == "probed":
        confidence = Confidence.CONFIRMED
    elif version_str:
        confidence = Confidence.PROBABLE
    else:
        confidence = Confidence.POSSIBLE

    return name, version_str, confidence
