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
import subprocess
import xml.etree.ElementTree as ET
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
from core.nmap_privileges import SudoUnavailable, build_nmap_command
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

    _check_udp_xml(xml_output, target)

    findings = _parse_udp_xml(xml_output, target, session_id)

    if findings:
        display(f"[green]UDP scan complete — {len(findings)} open port(s) found.[/green]")
    else:
        display(f"[yellow]UDP scan complete — no confirmed open UDP ports on {target}.[/yellow]")

    return findings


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
    base_cmd = ["nmap"] + flags + ["-oX", "-", "-p", ports, target]
    try:
        # UDP scanning always needs raw-packet privileges on Linux.
        cmd = build_nmap_command(base_cmd, privileged=True)
    except SudoUnavailable as exc:
        display(f"[red]{exc}[/red]")
        return None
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
