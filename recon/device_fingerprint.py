"""
01_recon/device_fingerprint.py — Device discovery and OS fingerprinting

Pipeline step: DISCOVER
Role: Identify active hosts on a network (IP, MAC, hostname, OS estimate).

This module answers: "Who is on this network?"
It does NOT scan ports — that is tcp_scan.py (#009).

Rules enforced here:
- ZERO import sqlite3
- ZERO print() — logging via core/logger.py
- ZERO risk_score calculation
- ALWAYS return List[Finding]
- ALWAYS ask (y/n) confirmation before sending network traffic
- evidence.raw = raw nmap XML output (never interpreted here)
- explanation = None (knowledge base populated in ticket #015)

Nmap calls:
    Pass 1 — ping scan    : nmap -sn -oX - <target>
    Pass 2 — OS detection : nmap -O --osscan-guess -oX - <ip>  (per active host)

    On Linux, only the OS detection process is launched through sudo when
    SentinelX is not root. The ping scan stays unprivileged.

Confidence rules:
    CONFIRMED — host responded to ping AND MAC address confirmed
    PROBABLE  — OS detected by nmap with a high-accuracy match (>= 85%)
    POSSIBLE  — OS guessed by nmap with low accuracy, or inferred from TTL
"""

import subprocess
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from typing import List, Optional, Tuple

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
from core.process_control import run_process
from core.target_validation import validate_target
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TaskProgressColumn


# ---------------------------------------------------------------------------
# Discovery outcomes
# ---------------------------------------------------------------------------

class DiscoveryCancelled(Exception):
    """Raised when the user refuses the discovery confirmation."""


class DiscoveryFailed(Exception):
    """Raised when the discovery tool cannot provide a valid result."""


class FingerprintFindings(list):
    """Host Findings plus the number of hosts whose OS scan failed.

    Subclasses ``list`` so every existing caller keeps receiving the historic
    ``List[Finding]`` contract. The pipeline reads
    ``os_detection_failures`` to mark DISCOVER partial when an OS scan could
    not run (for example when sudo is unavailable), while host discovery
    itself remains valid.
    """

    def __init__(self, findings=(), os_detection_failures: int = 0) -> None:
        super().__init__(findings)
        self.os_detection_failures = os_detection_failures


def confirm_discovery(target: str) -> bool:
    """Ask the single DISCOVER-specific consent.

    The prompt authorizes host discovery only. It must be shown before any
    network traffic and, in the scan command, before session creation. TCP and
    UDP keep their own per-module consents.
    """
    return typer.confirm(f"[Découverte] Démarrer la découverte d'hôtes sur {target}?")


# ---------------------------------------------------------------------------
# Public entry point
# ---------------------------------------------------------------------------

def fingerprint(
    target: str, session_id: str, auto_confirm: bool = False,
) -> FingerprintFindings:
    """Discover active hosts on a target and fingerprint their OS.

    Performs two nmap passes:
      1. Ping scan to find active hosts
      2. OS detection on each active host

    Asks for (y/n) confirmation before sending any network traffic,
    unless auto_confirm=True (used by netlab scan --yes pipeline).

    Args:
        target:       IP address or CIDR range (e.g. "192.168.1.0/24").
        session_id:   Current audit session ID — stamped on every Finding.
        auto_confirm: If True, skip the (y/n) prompt. Default False.

    Returns:
        FingerprintFindings: One Finding per active host, plus
        ``os_detection_failures`` — the number of hosts whose OS scan could
        not run. The object is a ``List[Finding]``. Empty when discovery
        succeeds but no active hosts are found.

    Raises:
        DiscoveryCancelled: If the user refuses the discovery confirmation.
        DiscoveryFailed: If the discovery tool returns no valid result.
        TargetValidationError: If the target is not an admitted target form.
    """
    target = validate_target(target)

    if not auto_confirm:
        if not confirm_discovery(target):
            display("[yellow]Découverte des hôtes annulée.[/yellow]")
            raise DiscoveryCancelled("User cancelled host discovery")

    display(f"[cyan]Découverte des hôtes en cours sur {target}...[/cyan]")

    # Pass 1 — ping scan avec spinner
    with Progress(
        SpinnerColumn(),
        TextColumn("[cyan]Pass 1/2 — Découverte des hôtes sur {task.description}...[/cyan]"),
        transient=True,
    ) as progress:
        progress.add_task(target, total=None)
        ping_xml = _run_nmap_ping(target)

    if ping_xml is None:
        display("[yellow]La découverte des hôtes n'a fourni aucun résultat exploitable.[/yellow]")
        raise DiscoveryFailed("Nmap ping scan returned no result")

    active_ips = _parse_active_hosts(ping_xml)
    if not active_ips:
        display(f"[yellow]Aucun hôte actif détecté sur {target}.[/yellow]")
        return FingerprintFindings()

    display(f"[green]✓ Découverte terminée — {len(active_ips)} hôte(s) actif(s) trouvé(s).[/green]")

    # Pass 2 — OS detection avec barre de progression
    findings: List[Finding] = []
    os_detection_failures = 0
    with Progress(
        SpinnerColumn(),
        TextColumn("[cyan]{task.description}[/cyan]"),
        BarColumn(),
        TaskProgressColumn(),
        transient=False,
    ) as progress:
        task = progress.add_task(
            f"Pass 2/2 — Identification du système ({len(active_ips)} hôtes)",
            total=len(active_ips),
        )
        for ip in active_ips:
            progress.update(task, description=f"Pass 2/2 — Identification du système → {ip}")
            try:
                os_xml = _run_nmap_os(ip)
            except DiscoveryFailed:
                # Operational OS failure only: ping discovery remains valid.
                os_xml = None
            if os_xml is None:
                os_detection_failures += 1
                display(
                    f"[yellow]Identification du système indisponible pour {ip} ; "
                    "hôte conservé sans empreinte du système (aucun système déduit).[/yellow]"
                )
            elif not _has_os_match(os_xml):
                display(
                    f"[yellow]Aucune empreinte du système exploitable obtenue pour {ip} ; "
                    "aucun système déduit.[/yellow]"
                )
            host_findings = _parse_host(
                ip=ip,
                ping_xml=ping_xml,
                os_xml=os_xml,
                session_id=session_id,
            )
            findings.extend(host_findings)
            progress.advance(task)

    display(f"[green]Identification des hôtes terminée — {len(findings)} résultat(s).[/green]")
    return FingerprintFindings(
        findings, os_detection_failures=os_detection_failures,
    )


# ---------------------------------------------------------------------------
# Context-producing production paths (TOOL-01 L3 lot 4)
# ---------------------------------------------------------------------------


def build_discovery_command(target: str) -> List[str]:
    """Build the exact nmap argv of the ping/discovery pass (``-sn``)."""
    return ["nmap", "-sn", "-oX", "-", target]


def build_os_command(ip: str) -> List[str]:
    """Build the exact nmap argv of the OS detection pass (``-O``)."""
    return ["nmap", "-O", "--osscan-guess", "-oX", "-", ip]


@dataclass(frozen=True)
class DiscoveryEvidence:
    """One discovery pass: active hosts plus the immutable evidence of that call."""

    active_ips: List[str]
    run: "object"           # core.scan_adapters.ScanRun
    context: "object"       # core.scan_context.ScanContextBase
    certificate: "object"   # core.scan_adapters.HostRunCertificate
    observations: tuple     # Tuple[HostObservation, ...]
    failed: bool = False
    failure_reason: Optional[str] = None

    @property
    def coverage_certified(self) -> bool:
        return bool(getattr(self.certificate, "coverage_certified", False))


@dataclass(frozen=True)
class OsEvidence:
    """One OS detection pass: outcome plus the immutable evidence of that call."""

    os_name: str
    confidence: Confidence
    run: "object"           # core.scan_adapters.ScanRun
    context: "object"       # core.scan_context.ScanContextBase
    certificate: "object"   # core.scan_adapters.HostRunCertificate
    observation: "object"   # core.scan_context.HostObservation
    failed: bool = False
    failure_reason: Optional[str] = None

    @property
    def coverage_certified(self) -> bool:
        return bool(getattr(self.certificate, "coverage_certified", False))


def discovery_with_context(
    target: str,
    session_id: str,
    *,
    context_id: str,
    should_stop=None,
    timeout: int = 300,
    auto_confirm: bool = False,
    module: str = "device_fingerprint",
) -> DiscoveryEvidence:
    """Run one discovery pass and return active hosts with its evidence.

    Exactly one nmap process. A failed process is reported in the returned
    evidence (``failed=True``) instead of raising, so the producer can still
    persist an honest ``FAILED``/``TIMEOUT`` context. ``ScanInterrupted``
    propagates and no result is fabricated.

    Args:
        target: IP or CIDR range.
        session_id: Current audit session ID.
        context_id: Identifier owned by the caller.
        should_stop: Optional stop predicate from the Sentinel monitor.
        timeout: Process timeout in seconds.
        auto_confirm: If False, ask for the discovery consent first.
        module: Context module label.

    Returns:
        DiscoveryEvidence: active hosts, argv evidence, raw result, context,
        certificate and host observations.
    """
    from datetime import datetime, timezone

    from core.process_control import run_process_raw
    from core.scan_adapters import (
        ContextIdentity,
        ScanRun,
        build_audit_context,
        certify_host_run,
        invocation_from_argv,
        project_host_observations,
    )
    from core.scan_context import Completeness

    if not auto_confirm:
        if not confirm_discovery(target):
            display("[yellow]Découverte des hôtes annulée.[/yellow]")
            raise DiscoveryCancelled("User cancelled host discovery")

    argv = build_discovery_command(target)
    invocation = invocation_from_argv(argv, targets=(target,))
    started_at = datetime.now(timezone.utc)
    raw = run_process_raw(argv, timeout, should_stop=should_stop)
    finished_at = datetime.now(timezone.utc)
    run = ScanRun(invocation=invocation, raw=raw)
    certificate = certify_host_run(raw, invocation)
    # Plan §6.3: for -sn, a readable inventory with coherent counts proves the
    # run complete even when it reports zero host. Per-target coverage stays a
    # separate fact: an absent address is never certified.
    if certificate.inventory_readable:
        completeness = Completeness.COMPLETE
    elif raw.launch_error is not None or (raw.returncode not in (0, None)):
        completeness = Completeness.FAILED
    elif raw.timed_out:
        completeness = Completeness.TIMEOUT
    else:
        completeness = Completeness.INCOMPLETE
    degradation = tuple(sorted({defect.code for defect in certificate.degradation}))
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
        degradation_reasons=degradation,
        technique_proven=True,
    )
    observations = project_host_observations(run, context, certificate, timestamp=finished_at)
    active_ips = [obs.origin.subject.target for obs in observations if obs.host_state.value == "up"]
    failed = completeness in (Completeness.FAILED, Completeness.TIMEOUT)
    reason = None
    if failed:
        reason = "nmap discovery could not run" if raw.launch_error else "nmap discovery failed"
    return DiscoveryEvidence(
        active_ips=active_ips,
        run=run,
        context=context,
        certificate=certificate,
        observations=observations,
        failed=failed,
        failure_reason=reason,
    )


def os_with_context(
    ip: str,
    session_id: str,
    *,
    context_id: str,
    timeout: int = 60,
    module: str = "device_fingerprint.os",
) -> OsEvidence:
    """Run one OS detection pass and return the outcome with its evidence.

    Exactly one nmap process. An operational failure is reported in the
    evidence; the host stays known from discovery and no OS is invented.
    """
    from datetime import datetime, timezone

    from core.process_control import run_process_raw
    from core.scan_adapters import (
        ContextIdentity,
        ScanRun,
        build_audit_context,
        certify_host_run,
        invocation_from_argv,
        project_host_observation,
    )
    from core.scan_context import Completeness, OsOutcome

    argv = build_os_command(ip)
    invocation = invocation_from_argv(argv, targets=(ip,))
    started_at = datetime.now(timezone.utc)
    raw = run_process_raw(argv, timeout)
    finished_at = datetime.now(timezone.utc)
    run = ScanRun(invocation=invocation, raw=raw)
    certificate = certify_host_run(raw, invocation)

    os_name, confidence = _detect_os(raw.stdout) if raw.stdout else ("", Confidence.CONFIRMED)
    os_element_present = _has_os_element(raw.stdout or "")
    if not certificate.coverage_certified:
        os_outcome = OsOutcome.NOT_ATTEMPTED
    elif os_element_present:
        os_outcome = OsOutcome.MATCHED if os_name else OsOutcome.NO_MATCH
    else:
        # A readable run without <host><os> does not prove the attempt.
        os_outcome = OsOutcome.NOT_ATTEMPTED

    if certificate.coverage_certified:
        completeness = Completeness.COMPLETE
    elif raw.launch_error is not None or raw.returncode not in (0, None):
        completeness = Completeness.FAILED
    elif raw.timed_out:
        completeness = Completeness.TIMEOUT
    else:
        completeness = Completeness.INCOMPLETE
    degradation = tuple(sorted({defect.code for defect in certificate.degradation}))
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
        degradation_reasons=degradation,
        technique_proven=True,
    )
    observation = project_host_observation(
        run, context, certificate, ip, timestamp=finished_at, os_outcome=os_outcome
    )
    failed = completeness in (Completeness.FAILED, Completeness.TIMEOUT)
    reason = None
    if failed:
        reason = "nmap OS detection could not run" if raw.launch_error else "nmap OS detection failed"
    return OsEvidence(
        os_name=os_name,
        confidence=confidence,
        run=run,
        context=context,
        certificate=certificate,
        observation=observation,
        failed=failed,
        failure_reason=reason,
    )


def _has_os_element(xml_output: str) -> bool:
    """True when the document carries at least one ``host/os`` element.

    Only ``<host><os>`` proves that OS detection ran for that host; an
    ``osmatch`` alone, or its absence, establishes nothing.
    """
    try:
        root = ET.fromstring(xml_output)
    except ET.ParseError:
        return False
    return any(host.find("os") is not None for host in root.findall("host"))


# ---------------------------------------------------------------------------
# T04 — Public wrapper for OS detection (--os / auto_scan deep pass)
# ---------------------------------------------------------------------------
def run_os_detection(ip: str) -> Optional[str]:
    """Run an OS detection pass and return raw XML, or None on any failure.

    Public wrapper for the pipeline's optional --os step and auto_scan.
    Timeout is fixed at 60 seconds (D-SCAN-MODES-04 — non-configurable in V1).
    Never raises — DiscoveryFailed (timeout, nmap error) is caught here.
    The caller receives None and handles it without needing to import
    DiscoveryFailed.

    If nmap times out: returns None, displays a clear timeout message.
    If sudo is unavailable: returns None, displays a clear error message.
    Never parses truncated XML — the caller receives None and handles it.

    Args:
        ip: Single IP address (already validated by the pipeline).

    Returns:
        str: Raw XML from nmap OS detection, or None on any failure.
    """
    try:
        return _run_nmap_os(ip)
    except DiscoveryFailed:
        # _run_nmap_os already displayed the timeout/error message.
        # Callers receive None; they never parse a partial result.
        return None


# ---------------------------------------------------------------------------
# nmap subprocess calls
# ---------------------------------------------------------------------------

def _run_nmap_ping(target: str, should_stop=None) -> Optional[str]:
    """Run a ping scan on a target and return raw XML output.

    Command: nmap -sn -oX - <target>

    The ping scan needs no raw-packet privilege: it is never run through sudo.

    Args:
        target: IP or CIDR range.
        should_stop: None runs nmap to completion; a callable returning True
            interrupts nmap and raises ScanInterrupted (Sentinel monitor only).

    Returns:
        str: Raw XML string from nmap, or None on error.
    """
    cmd = ["nmap", "-sn", "-oX", "-", target]
    return _run_nmap(cmd, should_stop=should_stop)


def _run_nmap_os(ip: str) -> Optional[str]:
    """Run OS detection on a single host and return raw XML output.

    Command: nmap -O --osscan-guess -oX - <ip>

    On Linux, when SentinelX is not root, only this Nmap process is launched
    through sudo (core/nmap_privileges.py). OS detection failing for privilege
    reasons remains an unavailable fingerprint, never a successful empty one.

    The timeout is fixed at 60 seconds (D-SCAN-MODES-04): a timed-out OS pass
    raises DiscoveryFailed so run_os_detection() can return None without ever
    parsing a truncated XML document. Previously obtained results stay valid.

    Args:
        ip: Single IP address.

    Returns:
        str: Raw XML string from nmap, or None on error.

    Raises:
        DiscoveryFailed: On timeout or any launch failure — after displaying
            an OS-specific message distinct from the sudo message.
    """
    base_cmd = ["nmap", "-O", "--osscan-guess", "-oX", "-", ip]
    try:
        cmd = build_nmap_command(base_cmd, privileged=True)
    except SudoUnavailable as exc:
        display(
            "[red]Identification OS impossible : sudo requis mais "
            f"indisponible ({exc}).[/red]"
        )
        return None
    try:
        return _run_nmap(cmd, timeout=60)
    except DiscoveryFailed as exc:
        if "timed out" in str(exc):
            display(
                "[yellow]Identification OS : timeout (60 s) pour "
                f"{ip} — résultats précédents conservés.[/yellow]"
            )
        else:
            display(f"[red]Identification OS impossible pour {ip} : {exc}[/red]")
        raise


def _run_nmap(cmd: List[str], timeout: int = 300, should_stop=None) -> Optional[str]:
    """Execute an nmap command and return its stdout as a string.

    Args:
        cmd:     Full command as a list of strings.
        timeout: Subprocess timeout in seconds (default 300).
        should_stop: None runs the process to completion; a callable returning
            True interrupts it and raises ScanInterrupted.

    Returns:
        str: stdout of the nmap process, or None if the process failed.
    """
    try:
        result = run_process(cmd, timeout, should_stop)
        if result.returncode != 0:
            display(
                f"[yellow]nmap command failed (exit {result.returncode}): "
                f"{result.stderr.strip()[:200]}[/yellow]"
            )
            # A non-zero exit is an unavailable scan result, not an empty one.
            return None
        return result.stdout if result.stdout.strip() else None
    except FileNotFoundError as exc:
        display("[red]nmap not found. Run 'netlab doctor' to check dependencies.[/red]")
        raise DiscoveryFailed("nmap executable unavailable") from exc
    except subprocess.TimeoutExpired as exc:
        display(f"[yellow]nmap timed out after {timeout}s — skipping.[/yellow]")
        raise DiscoveryFailed(f"nmap timed out after {timeout}s") from exc
    except (OSError, UnicodeDecodeError) as exc:
        display(f"[red]nmap error: {exc}[/red]")
        raise DiscoveryFailed(f"nmap error: {exc}") from exc


# ---------------------------------------------------------------------------
# XML parsers
# ---------------------------------------------------------------------------

def _parse_active_hosts(xml_output: str) -> List[str]:
    """Extract IP addresses of hosts with status 'up' from nmap ping scan XML.

    Args:
        xml_output: Raw XML string from nmap -sn.

    Returns:
        List[str]: IP addresses of active hosts.
    """
    try:
        root = ET.fromstring(xml_output)
    except ET.ParseError as exc:
        display("[red]Failed to parse nmap XML output.[/red]")
        raise DiscoveryFailed("Invalid nmap XML output") from exc

    active = []
    for host in root.findall("host"):
        status = host.find("status")
        if status is not None and status.get("state") == "up":
            addr = host.find("address[@addrtype='ipv4']")
            if addr is not None:
                ip = addr.get("addr", "")
                if ip:
                    active.append(ip)
    return active


def _host_address_details(host: ET.Element) -> Tuple[str, str, str]:
    """Return (ipv4, mac, hostname) for one <host> element, empty when absent."""
    addr_v4 = host.find("address[@addrtype='ipv4']")
    ip = addr_v4.get("addr", "") if addr_v4 is not None else ""
    addr_mac = host.find("address[@addrtype='mac']")
    mac = addr_mac.get("addr", "") if addr_mac is not None else ""
    hostname = ""
    hostnames = host.find("hostnames")
    if hostnames is not None:
        hn = hostnames.find("hostname")
        if hn is not None:
            hostname = hn.get("name", "")
    return ip, mac, hostname


def _parse_active_hosts_detailed(
    xml_output: str,
    *,
    require_complete: bool = True,
) -> List[Tuple[str, str, str]]:
    """Extract (ip, mac, hostname) for every 'up' IPv4 host in one XML parse.

    Raises DiscoveryFailed on malformed XML, on a non-nmaprun document, on a
    run whose <finished> exit is not success, and, when require_complete is
    true, on an 'up' host without an IPv4 address. An empty valid run returns
    an empty list; a failed or incomplete run never does.
    """
    try:
        root = ET.fromstring(xml_output)
    except ET.ParseError as exc:
        display("[red]Failed to parse nmap XML output.[/red]")
        raise DiscoveryFailed("Invalid nmap XML output") from exc

    if root.tag != "nmaprun":
        display("[red]Failed to parse nmap XML output.[/red]")
        raise DiscoveryFailed("Invalid nmap XML output")

    if require_complete:
        runstats = root.find("runstats")
        if runstats is not None:
            finished = runstats.find("finished")
            if finished is None or finished.get("exit") != "success":
                display("[red]Incomplete nmap XML output.[/red]")
                raise DiscoveryFailed("Incomplete nmap XML output")

    active: List[Tuple[str, str, str]] = []
    for host in root.findall("host"):
        status = host.find("status")
        if status is None:
            if require_complete:
                display("[red]Incomplete nmap XML output.[/red]")
                raise DiscoveryFailed("Incomplete nmap XML output")
            continue
        if status.get("state") != "up":
            continue
        ip, mac, hostname = _host_address_details(host)
        if not ip:
            if require_complete:
                display("[red]Incomplete nmap XML output.[/red]")
                raise DiscoveryFailed("Incomplete nmap XML output")
            continue
        active.append((ip, mac, hostname))
    return active


def _parse_host(
    ip: str,
    ping_xml: str,
    os_xml: Optional[str],
    session_id: str,
) -> List[Finding]:
    """Build Finding objects for a single active host.

    Combines data from the ping scan (MAC, hostname) and the OS scan (OS name).
    Returns a list — currently one Finding per host, but structured as a list
    for forward compatibility if sub-findings are needed.

    Args:
        ip:         IP address of the host.
        ping_xml:   Raw XML from the ping scan (contains MAC + hostname).
        os_xml:     Raw XML from the OS scan (contains OS match). May be None.
        session_id: Current audit session ID.

    Returns:
        List[Finding]: One Finding for the host, or empty list on parse error.
    """
    # Extract MAC and hostname from ping XML
    mac, hostname = _extract_mac_hostname(ip, ping_xml)

    # Extract OS name and confidence from OS XML
    os_name, os_confidence = _detect_os(os_xml) if os_xml else ("", Confidence.CONFIRMED)

    # Build evidence — raw XML stored verbatim
    raw_evidence = f"[ping]\n{ping_xml}"
    if os_xml:
        raw_evidence += f"\n[os]\n{os_xml}"
    if os_name:
        # D-4: the OS certainty is a distinct axis from host presence. It is
        # exposed in the evidence instead of overwriting Finding.confidence.
        raw_evidence += f"\n[os-confidence]\n{os_confidence.name.lower()}"

    evidence = Evidence(
        raw=raw_evidence,
        command=f"nmap -sn -oX - {ip} && nmap -O --osscan-guess -oX - {ip}",
    )

    # Finding.confidence describes the observed subject: the host answered the
    # discovery probe, so host presence is CONFIRMED. nmap's OS accuracy
    # (PROBABLE/POSSIBLE) is reported in evidence above, never as host certainty.
    host_confidence = Confidence.CONFIRMED

    # Build service version string
    service_version = os_name if os_name else ""

    # Title-style summary for target_service
    target_service = "host"

    finding = Finding(
        session_id=session_id,
        module="device_fingerprint",
        target_ip=ip,
        target_port=None,
        target_service=target_service,
        service_version=service_version,
        category=Category.NETWORK,
        severity=Severity.INFO,
        confidence=host_confidence,
        exposure=Exposure.INTERNAL,
        evidence=evidence,
        explanation=None,   # populated by knowledge base in ticket #015
        cve_refs=[],
        cvss_score=None,
        risk_score=None,    # set by risk_scorer only
    )

    return [finding]


def _extract_mac_hostname(ip: str, xml_output: str) -> Tuple[str, str]:
    """Extract MAC address and hostname for a given IP from nmap XML.

    Args:
        ip:         IP to look up.
        xml_output: Raw XML from nmap ping scan.

    Returns:
        Tuple[str, str]: (mac_address, hostname) — empty strings if not found.
    """
    try:
        root = ET.fromstring(xml_output)
    except ET.ParseError:
        return "", ""

    for host in root.findall("host"):
        host_ip, mac, hostname = _host_address_details(host)
        if host_ip != ip:
            continue
        return mac, hostname

    return "", ""


def _has_os_match(os_xml: str) -> bool:
    """Return whether Nmap produced at least one usable OS match.

    An XML document can be valid while OS detection was skipped, for example
    when raw-packet privileges are unavailable.  Keeping this check separate
    prevents that case from being confused with a successful fingerprint.
    """
    try:
        root = ET.fromstring(os_xml)
    except ET.ParseError:
        return False
    return any(
        match.get("name", "")
        for host in root.findall("host")
        for os_elem in host.findall("os")
        for match in os_elem.findall("osmatch")
    )


def _detect_os(os_xml: str) -> Tuple[str, Confidence]:
    """Extract the best OS match and assign a Confidence level from nmap OS XML.

    nmap provides an accuracy percentage (0–100) for each OS match.
    Mapping to Confidence:
        accuracy >= 85 → PROBABLE  (strong deduction from OS fingerprint)
        accuracy <  85 → POSSIBLE  (low-accuracy guess)

    Note: we never return CONFIRMED for OS detection — nmap's OS fingerprinting
    is probabilistic by nature, even at 100% accuracy.

    Args:
        os_xml: Raw XML from nmap -O --osscan-guess.

    Returns:
        Tuple[str, Confidence]: (os_name, confidence) — ("", CONFIRMED) if
        no OS match found (CONFIRMED because absence of info is not uncertain).
    """
    try:
        root = ET.fromstring(os_xml)
    except ET.ParseError:
        return "", Confidence.CONFIRMED

    best_name = ""
    best_accuracy = 0

    for host in root.findall("host"):
        os_elem = host.find("os")
        if os_elem is None:
            continue
        for match in os_elem.findall("osmatch"):
            try:
                accuracy = int(match.get("accuracy", "0"))
            except ValueError:
                accuracy = 0
            if accuracy > best_accuracy:
                best_accuracy = accuracy
                best_name = match.get("name", "")

    if not best_name:
        return "", Confidence.CONFIRMED

    if best_accuracy >= 85:
        return best_name, Confidence.PROBABLE
    else:
        return best_name, Confidence.POSSIBLE
