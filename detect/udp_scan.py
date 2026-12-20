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
    nmap -sU --version-intensity 5 -oX - -p <ports> <target>

    -sU : UDP scan (requires root on Linux)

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

import subprocess
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from typing import List, Optional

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
from rich.progress import Progress, SpinnerColumn, TextColumn


# Top UDP ports — scanning all 65535 UDP ports takes hours
DEFAULT_UDP_PORTS = "53,67,68,69,123,137,138,139,161,162,500,514,520,1194,1900,4500,5353"

PROFILE_FLAGS = {
    "normal":     ["-sU", "--version-intensity", "5", "-T3"],
    "stealth":    ["-sU", "--version-intensity", "3", "-T2"],
    "aggressive": ["-sU", "--version-intensity", "7", "-T4"],
}


# ---------------------------------------------------------------------------
# Public scan outcomes
# ---------------------------------------------------------------------------

class UdpScanFailed(Exception):
    """Raised when a UDP scan cannot produce a valid result."""


class UdpScanCancelled(Exception):
    """Raised when the user cancels a UDP scan."""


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
    """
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

    findings = _parse_udp_xml(xml_output, target, session_id)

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


def build_udp_command(
    target: str,
    profile: str = "normal",
    ports: str = DEFAULT_UDP_PORTS,
) -> List[str]:
    """Build the exact nmap argv of one UDP scan (``-sU`` is always present)."""
    flags = list(PROFILE_FLAGS.get(profile, PROFILE_FLAGS["normal"]))
    return ["nmap"] + flags + ["-oX", "-", "-p", ports, target]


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
            f"[udp_scan] Scan UDP ports on {target} (profile: {profile})? "
            f"[requires root, may be slow]"
        )
        if not confirmed:
            display("[yellow]UDP scan cancelled.[/yellow]")
            raise UdpScanCancelled(f"User cancelled UDP scan for {target}")

    requested_scope = normalize_ports(ports)
    if requested_scope is None:
        raise UdpScanFailed(f"invalid port specification: {ports!r}")

    argv = build_udp_command(target, profile, ports)
    invocation = invocation_from_argv(
        argv, targets=(target,), requested_scope=requested_scope
    )
    started_at = datetime.now(timezone.utc)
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

def _run_nmap_udp(target: str, profile: str, ports: str) -> Optional[str]:
    """Run nmap UDP scan and return raw XML output.

    Args:
        target:  IP or hostname.
        profile: Scan profile key.
        ports:   Port list/range string.

    Returns:
        str: Raw XML from nmap, or None on error.
    """
    flags = PROFILE_FLAGS.get(profile, PROFILE_FLAGS["normal"])
    cmd = ["nmap"] + flags + ["-oX", "-", "-p", ports, target]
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

def _parse_udp_xml(
    xml_output: str,
    target: str,
    session_id: str,
) -> List[Finding]:
    """Parse nmap XML output and build one Finding per confirmed open UDP port.

    Only ports with state="open" produce a Finding.
    "open|filtered" and "closed" are explicitly excluded.

    Args:
        xml_output: Raw XML string from nmap.
        target:     IP or hostname scanned.
        session_id: Current audit session ID.

    Returns:
        List[Finding]: One per confirmed open UDP port.
    """
    try:
        root = ET.fromstring(xml_output)
    except ET.ParseError:
        display("[red]Failed to parse nmap UDP XML output.[/red]")
        return []

    findings = []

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
            # Strict: only "open" — never "open|filtered"
            if state != "open":
                continue

            port_num = int(port_elem.get("portid", 0))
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
                    command=f"nmap -sU -oX - -p {port_num} {host_ip}",
                ),
                explanation=None,
                cve_refs=[],
                risk_score=None,
            ))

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
