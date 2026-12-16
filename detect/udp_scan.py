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

import shlex
import subprocess
import uuid
import xml.etree.ElementTree as ET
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

    Requires root/sudo on Linux for raw socket access.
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
        UdpScanFailed: If Nmap fails or returns invalid XML.
        UdpScanCancelled: If the user cancels this host scan.
        TargetValidationError: If the target is not an admitted target form.
    """
    target = validate_target(target)

    if profile not in PROFILE_FLAGS:
        display(f"[red]Unknown profile '{profile}'. Using 'normal'.[/red]")
        profile = "normal"

    if not auto_confirm:
        confirmed = typer.confirm(
            f"[udp_scan] Scan UDP ports on {target} (profile: {profile})? "
            f"[requires root, may be slow]"
        )
        if not confirmed:
            display("[yellow]UDP scan cancelled.[/yellow]")
            raise UdpScanCancelled(f"User cancelled UDP scan for {target}")

    display(f"[cyan]Starting UDP scan on {target} (profile: {profile})...[/cyan]")
    display("[dim]UDP scanning is slow — only common ports are scanned by default.[/dim]")

    with Progress(
        SpinnerColumn(),
        TextColumn("[cyan]{task.description}[/cyan]"),
        transient=True,
    ) as progress:
        progress.add_task(f"nmap UDP scan → {target}", total=None)
        xml_output = _run_nmap_udp(target, profile, ports)

    if not xml_output:
        display(f"[yellow]No response from nmap UDP scan on {target}.[/yellow]")
        raise UdpScanFailed(f"Nmap UDP scan returned no result for {target}")

    try:
        ET.fromstring(xml_output)
    except ET.ParseError as exc:
        display("[red]Failed to parse nmap UDP XML output.[/red]")
        raise UdpScanFailed(f"Invalid nmap UDP XML output for {target}") from exc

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

    # Never claim completeness: the UDP gate is not defined yet (R2.2 §C.8).
    # An empty result is "no proven open port", never "proven no open port".
    display(f"[yellow]{UDP_COMPLETENESS_UNAVAILABLE_MESSAGE}[/yellow]")

    return findings


# ---------------------------------------------------------------------------
# nmap subprocess
# ---------------------------------------------------------------------------

def _udp_command(target: str, profile: str, ports: str) -> List[str]:
    """Build the exact nmap argv used for one UDP scan (execution + evidence)."""
    flags = PROFILE_FLAGS.get(profile, PROFILE_FLAGS["normal"])
    return ["nmap"] + flags + ["-oX", "-", "-p", ports, target]


def _run_nmap_udp(target: str, profile: str, ports: str) -> Optional[str]:
    """Run nmap UDP scan and return raw XML output.

    Args:
        target:  IP or hostname.
        profile: Scan profile key.
        ports:   Port list/range string.

    Returns:
        str: Raw XML from nmap, or None on error.
    """
    cmd = _udp_command(target, profile, ports)
    try:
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
