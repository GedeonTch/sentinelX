"""
tests/test_scan_adapters.py — TOOL-01 L3 lot 4 production adapters

Covers:
- argv evidence: the technique is read from the executed command line only
- one invocation per scan: the fake nmap is started exactly once
- TCP: certified run -> COMPLETE context, explicit CLOSED, aggregate absence
- TCP: unproven/contradicted run -> INCOMPLETE, no invented closure
- UDP: never COMPLETE, SCAN-01 gate reason, exact message, unchanged Findings
- discovery: readable zero-host inventory is COMPLETE, broken runstats is not
- OS: host/os without osmatch -> NO_MATCH, missing host/os -> NOT_ATTEMPTED
- ScanInterrupted propagates and no result object is fabricated
"""

from __future__ import annotations

from datetime import datetime, timezone

import pytest

import tests.fake_nmap as fake_nmap
from core.process_control import RawNmapResult, ScanInterrupted
from core.scan_adapters import (
    ContextIdentity,
    ScanRun,
    certify_host_run,
    completeness_from_certificate,
    invocation_from_argv,
    project_host_observation,
    project_host_observations,
    project_port_observation,
    project_port_observations,
    technique_from_argv,
)
from core.scan_context import (
    Attribution,
    Completeness,
    HostState,
    InvocationEvidence,
    ObservedPortState,
    OsOutcome,
    PortProtocol,
    StateOrigin,
    Technique,
)
from detect import tcp_scan, udp_scan
from recon import device_fingerprint

TARGET = "10.0.0.5"


# ---------------------------------------------------------------------------
# XML fixtures, conforming to the nmap DTD skeleton used by the certifier
# ---------------------------------------------------------------------------

def tcp_document(
    *,
    target: str = TARGET,
    host_state: str = "up",
    scope: str = "80,443",
    numservices: str = "2",
    scan_type: str = "connect",
    port_elements: str = "",
    extraports: str = "",
    finished_exit: str = "success",
    hosts: tuple = ("1", "1", "0"),
    args: str = "",
    include_host: bool = True,
) -> str:
    """Build a minimal but DTD-shaped nmaprun document for one TCP scan."""
    host = ""
    if include_host:
        host = f"""
  <host>
    <status state="{host_state}" reason="syn-ack" reason_ttl="64"/>
    <address addr="{target}" addrtype="ipv4"/>
    <ports>
      {extraports}
      {port_elements}
    </ports>
  </host>"""
    return f"""<?xml version="1.0"?>
<nmaprun scanner="nmap" args="{args}" start="1700000000" version="7.94" xmloutputversion="1.05">
  <scaninfo type="{scan_type}" protocol="tcp" numservices="{numservices}" services="{scope}"/>
  <host>{"" if False else ""}</host>
  {host}
  <runstats>
    <finished time="1700000001" timestr="x" elapsed="1.00" summary="ok" exit="{finished_exit}"/>
    <hosts up="{hosts[1]}" down="{hosts[2]}" total="{hosts[0]}"/>
  </runstats>
</nmaprun>"""


def closed_port(port: int, *, protocol: str = "tcp") -> str:
    return (
        f'<port protocol="{protocol}" portid="{port}">'
        f'<state state="closed" reason="reset" reason_ttl="64"/>'
        f"</port>"
    )


def open_port(port: int, *, protocol: str = "tcp") -> str:
    return (
        f'<port protocol="{protocol}" portid="{port}">'
        f'<state state="open" reason="syn-ack" reason_ttl="64"/>'
        f"<service name=\"http\" method=\"table\"/></port>"
    )


def aggregate(count: int = 1, state: str = "closed") -> str:
    return f'<extraports state="{state}" count="{count}"/>'


def _raw(stdout: str, *, returncode: int = 0, **overrides) -> RawNmapResult:
    values = dict(
        argv_redacted=("nmap", "-sT"),
        returncode=returncode,
        stdout=stdout,
        stderr_redacted="",
        timed_out=False,
        cancelled=False,
        launch_error=None,
        duration=0.1,
    )
    values.update(overrides)
    return RawNmapResult(**values)


IDENTITY = ContextIdentity(
    context_id="ctx-1",
    module="tcp_scan",
    started_at=datetime(2026, 12, 20, 10, 0, tzinfo=timezone.utc),
    finished_at=datetime(2026, 12, 20, 10, 0, 1, tzinfo=timezone.utc),
    session_id="session-1",
)


# ---------------------------------------------------------------------------
# argv evidence
# ---------------------------------------------------------------------------

class TestTechniqueFromArgv:
    def test_explicit_connect_is_read(self):
        assert technique_from_argv(["nmap", "-sT", "-p", "80", TARGET]) is Technique.TCP_CONNECT

    def test_explicit_syn_is_read(self):
        assert technique_from_argv(["nmap", "-sS", "-p", "80", TARGET]) is Technique.TCP_SYN

    def test_udp_discovery_and_os_are_read(self):
        assert technique_from_argv(["nmap", "-sU", "x"]) is Technique.UDP
        assert technique_from_argv(["nmap", "-sn", "x"]) is Technique.DISCOVERY
        assert technique_from_argv(["nmap", "-O", "--osscan-guess", "x"]) is Technique.OS

    def test_profile_without_technique_is_not_a_proof(self):
        """The absence of -sS does not prove a connect scan."""
        assert technique_from_argv(["nmap", "-sV", "-T3", "-p", "80", TARGET]) is None

    def test_combined_selector_is_ambiguous(self):
        assert technique_from_argv(["nmap", "-sSU", "x"]) is None

    def test_non_iterable_is_refused(self):
        assert technique_from_argv(None) is None
        assert technique_from_argv("nmap -sT") is None


class TestInvocationFromArgv:
    def test_tcp_invocation_carries_scope_and_targets(self):
        invocation = invocation_from_argv(
            ["nmap", "-sT", "-p", "80,443", TARGET], targets=(TARGET,), requested_scope="80,443"
        )
        assert invocation.technique is Technique.TCP_CONNECT
        assert invocation.protocol is PortProtocol.TCP
        assert invocation.requested_scope == "80,443"
        assert invocation.requested_targets == (TARGET,)

    def test_missing_technique_is_refused(self):
        with pytest.raises(ValueError, match="must state its technique"):
            invocation_from_argv(["nmap", "-sV", TARGET], targets=(TARGET,), requested_scope="80")

    def test_non_canonical_scope_is_refused(self):
        with pytest.raises(ValueError, match="canonical"):
            invocation_from_argv(
                ["nmap", "-sT", TARGET], targets=(TARGET,), requested_scope="443,80"
            )

    def test_port_technique_requires_a_scope(self):
        with pytest.raises(ValueError, match="requires the requested scope"):
            invocation_from_argv(["nmap", "-sT", TARGET], targets=(TARGET,))

    def test_host_technique_forbids_a_scope(self):
        with pytest.raises(ValueError, match="forbids a port scope"):
            invocation_from_argv(["nmap", "-sn", TARGET], targets=(TARGET,), requested_scope="80")


class TestScanRun:
    def test_cancelled_raw_is_refused(self):
        invocation = invocation_from_argv(
            ["nmap", "-sT", TARGET], targets=(TARGET,), requested_scope="80"
        )
        with pytest.raises(ValueError, match="cancelled"):
            ScanRun(invocation=invocation, raw=_raw("", cancelled=True))


# ---------------------------------------------------------------------------
# Projections on a synthetic certificate
# ---------------------------------------------------------------------------

def _tcp_run(document: str, *, scope: str = "80,443", technique: Technique = Technique.TCP_CONNECT):
    argv = ["nmap", "-sT" if technique is Technique.TCP_CONNECT else "-sS", TARGET]
    return ScanRun(
        invocation=invocation_from_argv(argv, targets=(TARGET,), requested_scope=scope),
        raw=_raw(document),
    )


class TestPortProjection:
    def test_explicit_closed_state_is_attributed(self):
        document = tcp_document(port_elements=closed_port(443) + aggregate(1))
        run = _tcp_run(document)
        certificate = tcp_scan_only_certificate(run)
        from core.scan_adapters import build_audit_context

        context = build_audit_context(
            run, IDENTITY, completeness=completeness_from_certificate(certificate)
        )
        observation = project_port_observation(run, context, 443)
        assert observation.state is ObservedPortState.CLOSED
        assert observation.state_origin is StateOrigin.EXPLICIT_PORT_ELEMENT
        assert observation.attribution is Attribution.ATTRIBUTED
        assert observation.run_completeness is Completeness.COMPLETE

    def test_aggregated_port_never_gets_a_state(self):
        """extraports counts 80 but no individual element proves it closed."""
        document = tcp_document(port_elements=closed_port(443) + aggregate(1, "closed"))
        run = _tcp_run(document)
        from core.scan_adapters import build_audit_context

        certificate = tcp_scan_only_certificate(run)
        context = build_audit_context(
            run, IDENTITY, completeness=completeness_from_certificate(certificate)
        )
        observation = project_port_observation(run, context, 80)
        assert observation.state is ObservedPortState.NOT_OBSERVED
        assert observation.state_origin is StateOrigin.EXTRA_PORTS_AGGREGATE
        assert observation.attribution is Attribution.NOT_LISTED

    def test_port_outside_the_requested_scope_is_not_requested(self):
        document = tcp_document(scope="80,443", numservices="2", port_elements=closed_port(443) + aggregate(1))
        run = _tcp_run(document)
        from core.scan_adapters import build_audit_context

        certificate = tcp_scan_only_certificate(run)
        context = build_audit_context(
            run, IDENTITY, completeness=completeness_from_certificate(certificate)
        )
        observation = project_port_observation(run, context, 8080)
        assert observation.attribution is Attribution.NOT_REQUESTED
        assert observation.state_origin is StateOrigin.ABSENT

    def test_absent_target_yields_not_listed_not_closed(self):
        document = tcp_document(include_host=False, hosts=("1", "0", "1"), port_elements="")
        run = _tcp_run(document)
        from core.scan_adapters import build_audit_context

        certificate = tcp_scan_only_certificate(run)
        context = build_audit_context(
            run, IDENTITY, completeness=completeness_from_certificate(certificate)
        )
        observation = project_port_observation(run, context, 443)
        assert observation.attribution is Attribution.NOT_LISTED
        assert observation.state is ObservedPortState.NOT_OBSERVED
        assert observation.run_completeness is not Completeness.COMPLETE

    def test_incomplete_state_element_is_unavailable(self):
        document = tcp_document(
            port_elements='<port protocol="tcp" portid="443"><state state="closed"/></port>'
            + aggregate(1),
        )
        run = _tcp_run(document)
        from core.scan_adapters import build_audit_context

        certificate = tcp_scan_only_certificate(run)
        context = build_audit_context(
            run, IDENTITY, completeness=completeness_from_certificate(certificate)
        )
        observation = project_port_observation(run, context, 443)
        assert observation.state is ObservedPortState.UNAVAILABLE
        assert observation.attribution is Attribution.ATTRIBUTED


def tcp_scan_only_certificate(run: ScanRun):
    """Certify a synthetic TCP run (same call the production adapter makes)."""
    from core.scan_context import certify_tcp_run

    return certify_tcp_run(run.raw, run.invocation)


# ---------------------------------------------------------------------------
# Production TCP path — one invocation, one raw
# ---------------------------------------------------------------------------

class TestTcpProductionPath:
    def _serve(self, tmp_path, monkeypatch, document):
        fake_nmap.install(tmp_path, monkeypatch, "xml-by-ip")
        (tmp_path / f"{TARGET}.xml").write_text(document, encoding="utf-8")

    def _invocations(self, tmp_path):
        counter = tmp_path / "count"
        if not counter.exists():
            return 0
        return len(counter.read_text().split())

    def test_single_invocation_and_certified_context(self, tmp_path, monkeypatch):
        document = tcp_document(port_elements=open_port(80) + aggregate(1, "closed"))
        self._serve(tmp_path, monkeypatch, document)
        evidence = tcp_scan.tcp_scan_with_context(
            TARGET, "session-1", "normal", "80,443",
            context_id="ctx-1", auto_confirm=True,
        )
        assert self._invocations(tmp_path) == 1, "nmap must be started exactly once"
        assert evidence.coverage_certified is True
        assert evidence.context.completeness is Completeness.COMPLETE
        assert [f.target_port for f in evidence.findings] == [80]
        assert evidence.context.protocol is PortProtocol.TCP
        assert evidence.context.requested_scope == "80,443"

    def test_argv_states_its_technique(self, tmp_path, monkeypatch):
        self._serve(tmp_path, monkeypatch, tcp_document(port_elements=open_port(80) + aggregate(1)))
        evidence = tcp_scan.tcp_scan_with_context(
            TARGET, "session-1", "normal", "80,443",
            context_id="ctx-1", auto_confirm=True,
        )
        assert evidence.run.invocation.technique is Technique.TCP_CONNECT
        assert "-sT" in evidence.run.raw.argv_redacted

    def test_failed_run_keeps_an_honest_context(self, tmp_path, monkeypatch):
        self._serve(tmp_path, monkeypatch, tcp_document(finished_exit="error"))
        evidence = tcp_scan.tcp_scan_with_context(
            TARGET, "session-1", "normal", "80,443",
            context_id="ctx-1", auto_confirm=True,
        )
        assert evidence.coverage_certified is False
        assert evidence.context.completeness is not Completeness.COMPLETE
        assert evidence.context.completeness is not None
        assert evidence.findings == []

    def test_launch_error_is_failed_and_not_an_empty_scan(self, tmp_path, monkeypatch):
        fake_nmap.install(tmp_path, monkeypatch, "xml-by-ip")
        monkeypatch.setenv("PATH", "/nonexistent")
        evidence = tcp_scan.tcp_scan_with_context(
            TARGET, "session-1", "normal", "80,443",
            context_id="ctx-1", auto_confirm=True,
        )
        assert evidence.context.completeness is Completeness.FAILED
        assert evidence.coverage_certified is False


# ---------------------------------------------------------------------------
# Production UDP path
# ---------------------------------------------------------------------------

UDP_DOCUMENT = """<?xml version="1.0"?>
<nmaprun scanner="nmap" args="nmap -sU" start="1700000000" version="7.94" xmloutputversion="1.05">
  <scaninfo type="udp" protocol="udp" numservices="2" services="161,500"/>
  <host>
    <status state="up" reason="echo-reply" reason_ttl="64"/>
    <address addr="10.0.0.5" addrtype="ipv4"/>
    <ports>
      <port protocol="udp" portid="161"><state state="open" reason="udp-response" reason_ttl="64"/></port>
      <extraports state="open|filtered" count="1"/>
    </ports>
  </host>
  <runstats>
    <finished time="1700000001" timestr="x" elapsed="1.00" summary="ok" exit="success"/>
    <hosts up="1" down="0" total="1"/>
  </runstats>
</nmaprun>"""


class TestUdpProductionPath:
    def test_udp_is_never_complete(self, tmp_path, monkeypatch):
        # Simulate an already-privileged process so the fake nmap runs without
        # an interactive sudo prompt; targeted sudo has dedicated tests.
        from core import nmap_privileges

        monkeypatch.setattr(nmap_privileges, "effective_uid", lambda: 0)
        fake_nmap.install(tmp_path, monkeypatch, "xml-by-ip")
        (tmp_path / f"{TARGET}.xml").write_text(UDP_DOCUMENT, encoding="utf-8")
        evidence = udp_scan.udp_scan_with_context(
            TARGET, "session-1", "normal", "161,500",
            context_id="ctx-udp", auto_confirm=True,
        )
        assert evidence.context.completeness is not Completeness.COMPLETE
        assert evidence.coverage_certified is False
        assert "SCAN01_GATE_UNAVAILABLE" in evidence.context.degradation_reasons
        assert len((tmp_path / "count").read_text().split()) == 1

    def test_gate_message_is_exact_and_never_varies_with_ports(self):
        assert udp_scan.UDP_GATE_MESSAGE == (
            "UDP scan finished — SCAN-01 gate unavailable; coverage not certified."
        )

    def test_findings_contract_is_unchanged(self):
        findings = udp_scan._parse_udp_xml(UDP_DOCUMENT, TARGET, "session-1")
        assert [f.target_port for f in findings] == [161]
        assert findings[0].module == "udp_scan"


# ---------------------------------------------------------------------------
# Discovery and OS
# ---------------------------------------------------------------------------

DISCOVERY_DOCUMENT = """<?xml version="1.0"?>
<nmaprun scanner="nmap" args="nmap -sn" start="1700000000" version="7.94" xmloutputversion="1.05">
  <host>
    <status state="up" reason="arp-response" reason_ttl="0"/>
    <address addr="10.0.0.5" addrtype="ipv4"/>
    <address addr="00:11:22:33:44:55" addrtype="mac"/>
  </host>
  <runstats>
    <finished time="1700000001" timestr="x" elapsed="1.00" summary="ok" exit="success"/>
    <hosts up="1" down="0" total="1"/>
  </runstats>
</nmaprun>"""

DISCOVERY_EMPTY_DOCUMENT = """<?xml version="1.0"?>
<nmaprun scanner="nmap" args="nmap -sn" start="1700000000" version="7.94" xmloutputversion="1.05">
  <runstats>
    <finished time="1700000001" timestr="x" elapsed="1.00" summary="ok" exit="success"/>
    <hosts up="0" down="0" total="0"/>
  </runstats>
</nmaprun>"""

OS_WITH_MATCH = """<?xml version="1.0"?>
<nmaprun scanner="nmap" args="nmap -O" start="1700000000" version="7.94" xmloutputversion="1.05">
  <host>
    <status state="up" reason="arp-response" reason_ttl="0"/>
    <address addr="10.0.0.5" addrtype="ipv4"/>
    <os>
      <osmatch name="Linux 5.4" accuracy="96"/>
    </os>
  </host>
  <runstats>
    <finished time="1700000001" timestr="x" elapsed="1.00" summary="ok" exit="success"/>
    <hosts up="1" down="0" total="1"/>
  </runstats>
</nmaprun>"""

OS_WITHOUT_MATCH = OS_WITH_MATCH.replace('<osmatch name="Linux 5.4" accuracy="96"/>', "")

OS_WITHOUT_OS_ELEMENT = """<?xml version="1.0"?>
<nmaprun scanner="nmap" args="nmap -O" start="1700000000" version="7.94" xmloutputversion="1.05">
  <host>
    <status state="up" reason="arp-response" reason_ttl="0"/>
    <address addr="10.0.0.5" addrtype="ipv4"/>
  </host>
  <runstats>
    <finished time="1700000001" timestr="x" elapsed="1.00" summary="ok" exit="success"/>
    <hosts up="1" down="0" total="1"/>
  </runstats>
</nmaprun>"""


class TestDiscoveryProductionPath:
    def test_readable_zero_host_inventory_is_a_complete_run(self):
        """A proven -sn run is complete even with zero host (plan §6.3)."""
        invocation = invocation_from_argv(["nmap", "-sn", TARGET], targets=(TARGET,))
        certificate = certify_host_run(_raw(DISCOVERY_EMPTY_DOCUMENT), invocation)
        assert certificate.process_finished is True
        assert certificate.inventory_readable is True
        # Per-target coverage remains a separate fact: the address is absent.
        assert certificate.coverage_certified is False
        assert certificate.per_target[TARGET].presence.value == "absent"

    def test_broken_host_counts_are_not_certified(self):
        document = DISCOVERY_EMPTY_DOCUMENT.replace('up="0" down="0" total="0"', 'up="1" down="0" total="0"')
        invocation = invocation_from_argv(["nmap", "-sn", TARGET], targets=(TARGET,))
        certificate = certify_host_run(_raw(document), invocation)
        assert certificate.process_finished is True
        assert certificate.coverage_certified is False

    def test_production_discovery_serves_one_invocation(self, tmp_path, monkeypatch):
        fake_nmap.install(tmp_path, monkeypatch, "xml-by-ip")
        (tmp_path / f"{TARGET}.xml").write_text(DISCOVERY_DOCUMENT, encoding="utf-8")
        evidence = device_fingerprint.discovery_with_context(
            TARGET, "session-1", context_id="ctx-disc", auto_confirm=True
        )
        assert evidence.coverage_certified is True
        assert evidence.context.completeness is Completeness.COMPLETE
        assert evidence.active_ips == [TARGET]
        assert len((tmp_path / "count").read_text().split()) == 1
        observation = evidence.observations[0]
        assert observation.host_state is HostState.UP
        assert observation.target_coverage.certified is True

    def test_missing_discovery_output_is_failed(self, tmp_path, monkeypatch):
        fake_nmap.install(tmp_path, monkeypatch, "exit1")
        evidence = device_fingerprint.discovery_with_context(
            TARGET, "session-1", context_id="ctx-disc", auto_confirm=True
        )
        assert evidence.failed is True
        assert evidence.active_ips == []
        assert evidence.context.completeness is Completeness.FAILED


class TestOsProductionPath:
    def test_match_is_proven_by_host_os(self, tmp_path, monkeypatch):
        fake_nmap.install(tmp_path, monkeypatch, "xml-by-ip")
        (tmp_path / f"{TARGET}.xml").write_text(OS_WITH_MATCH, encoding="utf-8")
        evidence = device_fingerprint.os_with_context(
            TARGET, "session-1", context_id="ctx-os"
        )
        assert evidence.coverage_certified is True
        assert evidence.observation.os_outcome is OsOutcome.MATCHED
        assert evidence.os_name == "Linux 5.4"

    def test_no_match_keeps_no_invented_os(self, tmp_path, monkeypatch):
        fake_nmap.install(tmp_path, monkeypatch, "xml-by-ip")
        (tmp_path / f"{TARGET}.xml").write_text(OS_WITHOUT_MATCH, encoding="utf-8")
        evidence = device_fingerprint.os_with_context(
            TARGET, "session-1", context_id="ctx-os"
        )
        assert evidence.observation.os_outcome is OsOutcome.NO_MATCH
        assert evidence.os_name == ""

    def test_missing_host_os_element_is_not_attempted(self, tmp_path, monkeypatch):
        fake_nmap.install(tmp_path, monkeypatch, "xml-by-ip")
        (tmp_path / f"{TARGET}.xml").write_text(OS_WITHOUT_OS_ELEMENT, encoding="utf-8")
        evidence = device_fingerprint.os_with_context(
            TARGET, "session-1", context_id="ctx-os"
        )
        assert evidence.observation.os_outcome is OsOutcome.NOT_ATTEMPTED

    def test_failed_os_run_is_distinct_from_no_match(self, tmp_path, monkeypatch):
        fake_nmap.install(tmp_path, monkeypatch, "exit1")
        evidence = device_fingerprint.os_with_context(
            TARGET, "session-1", context_id="ctx-os"
        )
        assert evidence.failed is True
        assert evidence.context.completeness is Completeness.FAILED
        assert evidence.os_name == ""


# ---------------------------------------------------------------------------
# Interruption: no fabricated result
# ---------------------------------------------------------------------------

class TestInterruption:
    def test_scan_interrupted_propagates_from_the_context_path(self, tmp_path, monkeypatch):
        fake_nmap.install(tmp_path, monkeypatch, "sleep")
        with pytest.raises(ScanInterrupted):
            tcp_scan.tcp_scan_with_context(
                TARGET, "session-1", "normal", "80,443",
                context_id="ctx-1", auto_confirm=True,
                should_stop=lambda: True,
            )


# ---------------------------------------------------------------------------
# Host projection helpers
# ---------------------------------------------------------------------------

class TestHostProjection:
    def test_absent_target_is_absent_and_not_up(self):
        invocation = invocation_from_argv(["nmap", "-sn", "10.0.0.9"], targets=("10.0.0.9",))
        certificate = certify_host_run(_raw(DISCOVERY_DOCUMENT), invocation)
        coverage = certificate.per_target["10.0.0.9"]
        assert coverage.presence.value == "absent"
        assert coverage.certified is False

    def test_host_observations_cover_every_requested_target(self):
        from core.scan_adapters import build_audit_context

        invocation = invocation_from_argv(
            ["nmap", "-sn", "10.0.0.5", "10.0.0.9"], targets=("10.0.0.5", "10.0.0.9")
        )
        run = ScanRun(invocation=invocation, raw=_raw(DISCOVERY_DOCUMENT))
        certificate = certify_host_run(run.raw, invocation)
        context = build_audit_context(run, IDENTITY, completeness=Completeness.INCOMPLETE)
        observations = project_host_observations(run, context, certificate)
        assert [obs.origin.subject.target for obs in observations] == ["10.0.0.5", "10.0.0.9"]
        assert observations[0].host_state is HostState.UP
        assert observations[1].host_state is HostState.UNKNOWN
