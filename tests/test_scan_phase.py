"""
tests/test_scan_phase.py — SCAN-01 Lot 2: phase states, proof and UDP gate.

Covers D-1 (existing Completeness, phase-level NOT_RUN/PARTIAL/EMPTY),
D-3 (UDP never COMPLETE, exact gate message), D-7 (real argv, explicit
provenance) and the negative invariants: an aggregate never proves a closure,
`open|filtered` never proves openness, and missing proof is never COMPLETE.
"""

import subprocess
import xml.etree.ElementTree as ET
from unittest.mock import patch

import pytest

from core.process_control import RawNmapResult
from core.scan_context import (
    Attribution,
    Completeness,
    InvocationEvidence,
    ObservedPortState,
    PortProtocol,
    StateOrigin,
    Technique,
)
from core.scan_phase import (
    PHASE_EMPTY,
    PHASE_NOT_RUN,
    ScanPhaseResult,
    aggregate_phase_status,
    build_phase_result,
    certify_udp_run,
    closure_proven,
    defect_summary,
    expand_scope,
    extract_port_states,
    phase_status,
)
from detect.tcp_scan import tcp_scan
from detect.udp_scan import UDP_COMPLETENESS_UNAVAILABLE_MESSAGE, udp_scan


TCP_COMPLETE_XML = """<?xml version="1.0"?>
<nmaprun scanner="nmap" version="7.95" xmloutputversion="1.05">
  <scaninfo type="connect" protocol="tcp" numservices="2" services="22,80"/>
  <host>
    <status state="up" reason="syn-ack"/>
    <address addr="192.0.2.10" addrtype="ipv4"/>
    <ports>
      <port protocol="tcp" portid="22">
        <state state="closed" reason="reset" reason_ttl="64"/>
      </port>
      <port protocol="tcp" portid="80">
        <state state="open" reason="syn-ack" reason_ttl="64"/>
        <service name="http"/>
      </port>
    </ports>
  </host>
  <runstats>
    <finished exit="success" time="1.00"/>
    <hosts up="1" down="0" total="1"/>
  </runstats>
</nmaprun>"""

TCP_AGGREGATED_CLOSED_XML = """<?xml version="1.0"?>
<nmaprun scanner="nmap" version="7.95" xmloutputversion="1.05">
  <scaninfo type="connect" protocol="tcp" numservices="2" services="22,80"/>
  <host>
    <status state="up" reason="syn-ack"/>
    <address addr="192.0.2.10" addrtype="ipv4"/>
    <ports>
      <port protocol="tcp" portid="80">
        <state state="open" reason="syn-ack" reason_ttl="64"/>
        <service name="http"/>
      </port>
      <extraports state="closed" count="1"/>
    </ports>
  </host>
  <runstats>
    <finished exit="success" time="1.00"/>
    <hosts up="1" down="0" total="1"/>
  </runstats>
</nmaprun>"""

UDP_COMPLETE_XML = """<?xml version="1.0"?>
<nmaprun scanner="nmap" version="7.95" xmloutputversion="1.05">
  <scaninfo type="udp" protocol="udp" numservices="1" services="161"/>
  <host>
    <status state="up" reason="echo-reply"/>
    <address addr="192.0.2.10" addrtype="ipv4"/>
    <ports>
      <port protocol="udp" portid="161">
        <state state="open" reason="udp-response" reason_ttl="64"/>
        <service name="snmp"/>
      </port>
    </ports>
  </host>
  <runstats>
    <finished exit="success" time="1.00"/>
    <hosts up="1" down="0" total="1"/>
  </runstats>
</nmaprun>"""

UDP_MIXED_XML = """<?xml version="1.0"?>
<nmaprun scanner="nmap" version="7.95" xmloutputversion="1.05">
  <scaninfo type="udp" protocol="udp" numservices="3" services="53,69,161"/>
  <host>
    <status state="up" reason="udp-response"/>
    <address addr="192.0.2.10" addrtype="ipv4"/>
    <ports>
      <port protocol="udp" portid="53">
        <state state="open" reason="udp-response"/>
        <service name="domain" method="probed"/>
      </port>
      <port protocol="udp" portid="161">
        <state state="open|filtered" reason="no-response"/>
        <service name="snmp" method="table"/>
      </port>
      <port protocol="udp" portid="69">
        <state state="closed" reason="port-unreach"/>
        <service name="tftp" method="table"/>
      </port>
    </ports>
  </host>
  <runstats>
    <finished exit="success"/>
    <hosts up="1" down="0" total="1"/>
  </runstats>
</nmaprun>"""


def _raw(stdout: str, returncode=0, **kw) -> RawNmapResult:
    return RawNmapResult(
        argv_redacted=("nmap", "-oX", "-"),
        returncode=returncode,
        stdout=stdout,
        stderr_redacted="",
        timed_out=kw.get("timed_out", False),
        cancelled=kw.get("cancelled", False),
        launch_error=kw.get("launch_error"),
        duration=kw.get("duration", 0.0),
    )


def _tcp_invocation(scope="22,80") -> InvocationEvidence:
    return InvocationEvidence(
        technique=Technique.TCP_CONNECT,
        protocol=PortProtocol.TCP,
        requested_scope=scope,
        requested_targets=("192.0.2.10",),
    )


def _udp_invocation(scope="161") -> InvocationEvidence:
    return InvocationEvidence(
        technique=Technique.UDP,
        protocol=PortProtocol.UDP,
        requested_scope=scope,
        requested_targets=("192.0.2.10",),
    )


# ---------------------------------------------------------------------------
# D-3 — UDP is never certified COMPLETE
# ---------------------------------------------------------------------------

class TestCertifyUdpRun:
    def test_perfect_udp_run_is_still_not_certified(self):
        cert = certify_udp_run(_raw(UDP_COMPLETE_XML), _udp_invocation())
        assert cert.process_finished is True
        assert cert.coverage_certified is False
        assert cert.completeness is not Completeness.COMPLETE
        assert "UDP_GATE_UNAVAILABLE" in {d.code for d in cert.degradation}

    def test_udp_completeness_is_incomplete_not_complete(self):
        cert = certify_udp_run(_raw(UDP_COMPLETE_XML), _udp_invocation())
        assert cert.completeness is Completeness.INCOMPLETE

    def test_udp_phase_result_keeps_gate_defect(self):
        result = build_phase_result(
            _raw(UDP_COMPLETE_XML), _udp_invocation(),
            findings=(), run_ref="run-udp", phase="udp_scan",
        )
        assert result.completeness is not Completeness.COMPLETE
        assert "UDP_GATE_UNAVAILABLE" in result.defect_codes
        assert result.port_states[161].state is ObservedPortState.OPEN

    def test_udp_process_failures_map_to_completeness(self):
        cert = certify_udp_run(_raw("", returncode=None, timed_out=True), _udp_invocation())
        assert cert.completeness is Completeness.TIMEOUT
        assert cert.coverage_certified is False

    def test_udp_technique_is_enforced(self):
        with pytest.raises(ValueError):
            certify_udp_run(_raw(UDP_COMPLETE_XML), _tcp_invocation())


# ---------------------------------------------------------------------------
# D-1 — phase/session display states, never a new completeness enum
# ---------------------------------------------------------------------------

class TestPhaseStatus:
    def test_missing_phase_is_explicitly_not_run(self):
        assert phase_status(None) == PHASE_NOT_RUN

    def test_complete_run_without_open_port_is_phase_empty(self):
        result = build_phase_result(
            _raw(TCP_COMPLETE_XML.replace(
                '<state state="open" reason="syn-ack" reason_ttl="64"/>',
                '<state state="closed" reason="reset" reason_ttl="64"/>',
            )),
            _tcp_invocation(),
            findings=(), run_ref="r1", phase="tcp_scan",
        )
        # The crafted XML has two explicit closed ports: completeness holds.
        assert result.completeness is Completeness.COMPLETE
        assert phase_status(result) == PHASE_EMPTY

    def test_aggregate_status_reports_not_run_for_unexecuted_protocol(self):
        result = build_phase_result(
            _raw(TCP_COMPLETE_XML), _tcp_invocation(), findings=(),
            run_ref="r1", phase="tcp_scan",
        )
        statuses = aggregate_phase_status([result], [PortProtocol.TCP, PortProtocol.UDP])
        assert statuses["tcp"] in ("COMPLETE", "EMPTY")
        assert statuses["udp"] == PHASE_NOT_RUN

    def test_one_incomplete_host_makes_the_phase_partial(self):
        complete = build_phase_result(
            _raw(TCP_COMPLETE_XML), _tcp_invocation(), findings=(),
            run_ref="r1", phase="tcp_scan",
        )
        legacy = "<nmaprun><host><status state='up'/><address addr='192.0.2.10' addrtype='ipv4'/><ports/></host></nmaprun>"
        incomplete = build_phase_result(
            _raw(legacy), _tcp_invocation(), findings=(),
            run_ref="r2", phase="tcp_scan",
        )
        statuses = aggregate_phase_status(
            [complete, incomplete], [PortProtocol.TCP],
        )
        assert statuses["tcp"] == "PARTIAL"

    def test_missing_proof_is_never_complete(self):
        legacy = "<nmaprun><host><status state='up'/><address addr='192.0.2.10' addrtype='ipv4'/></host></nmaprun>"
        result = build_phase_result(
            _raw(legacy), _tcp_invocation(), findings=(),
            run_ref="r1", phase="tcp_scan",
        )
        assert result.completeness is not Completeness.COMPLETE

    def test_planned_scope_takes_precedence_over_a_narrower_scaninfo(self):
        result = build_phase_result(
            _raw(TCP_COMPLETE_XML), _tcp_invocation("22,443"), findings=(),
            run_ref="r1", phase="tcp_scan", expected_ports=expand_scope("22,443"),
        )
        # Port 443 was planned but never listed: it must stay visible as absent.
        assert result.port_states[443].state is ObservedPortState.NOT_OBSERVED
        assert result.completeness is not Completeness.COMPLETE

    def test_one_phase_result_requires_exactly_one_target(self):
        invocation = InvocationEvidence(
            technique=Technique.TCP_CONNECT,
            protocol=PortProtocol.TCP,
            requested_scope="22",
            requested_targets=("192.0.2.10", "192.0.2.11"),
        )
        with pytest.raises(ValueError):
            build_phase_result(
                _raw(TCP_COMPLETE_XML), invocation, findings=(),
                run_ref="r1", phase="tcp_scan",
            )


# ---------------------------------------------------------------------------
# INV-1 — only an explicit <port> element proves a closure
# ---------------------------------------------------------------------------

class TestClosureProvenance:
    def test_explicit_closed_port_proves_closure(self):
        result = build_phase_result(
            _raw(TCP_COMPLETE_XML), _tcp_invocation(), findings=(),
            run_ref="r1", phase="tcp_scan",
        )
        state = result.port_states[22]
        assert state.state is ObservedPortState.CLOSED
        assert state.attribution is Attribution.ATTRIBUTED
        assert state.state_origin is StateOrigin.EXPLICIT_PORT_ELEMENT
        assert closure_proven(result, 22) is True

    def test_aggregate_closed_port_never_proves_closure(self):
        result = build_phase_result(
            _raw(TCP_AGGREGATED_CLOSED_XML), _tcp_invocation(), findings=(),
            run_ref="r1", phase="tcp_scan",
        )
        state = result.port_states[22]
        assert state.state is ObservedPortState.CLOSED
        assert state.state_origin is StateOrigin.EXTRA_PORTS_AGGREGATE
        assert closure_proven(result, 22) is False

    def test_absent_port_is_not_observed_never_closed(self):
        states = extract_port_states(
            ET.fromstring("<host><ports/></host>"), [22], PortProtocol.TCP,
        )
        assert states[22].state is ObservedPortState.NOT_OBSERVED
        assert states[22].state_origin is StateOrigin.ABSENT

    def test_open_or_filtered_is_indeterminate_never_open(self):
        host = ET.fromstring(
            "<host><ports><port protocol='udp' portid='161'>"
            "<state state='open|filtered'/></port></ports></host>"
        )
        states = extract_port_states(host, [161], PortProtocol.UDP)
        assert states[161].state is ObservedPortState.OPEN_OR_FILTERED

    def test_two_unattributed_groups_never_attribute_a_state(self):
        host = ET.fromstring(
            "<host><ports>"
            "<extraports state='closed' count='1'/>"
            "<extraports state='filtered' count='1'/>"
            "</ports></host>"
        )
        states = extract_port_states(host, [22, 23], PortProtocol.TCP)
        for port in (22, 23):
            assert states[port].state is ObservedPortState.UNAVAILABLE
            assert states[port].attribution is Attribution.AMBIGUOUS
        assert closure_proven(
            build_phase_result(
                _raw(TCP_AGGREGATED_CLOSED_XML), _tcp_invocation(),
                findings=(), run_ref="r1", phase="tcp_scan",
            ),
            22,
        ) is False

    def test_aggregate_count_mismatch_is_not_repaired(self):
        host = ET.fromstring(
            "<host><ports><extraports state='closed' count='1'/></ports></host>"
        )
        states = extract_port_states(host, [22, 23], PortProtocol.TCP)
        assert states[22].state is ObservedPortState.UNAVAILABLE
        assert states[23].state is ObservedPortState.UNAVAILABLE

    def test_invalid_extrareasons_ports_is_not_a_crash(self):
        host = ET.fromstring(
            "<host><ports><extraports state='closed' count='1'>"
            "<extrareasons ports='not-a-port'/></extraports></ports></host>"
        )
        states = extract_port_states(host, [22], PortProtocol.TCP)
        # The monitor reference (P5) may attribute a single unambiguous group,
        # but the invalid membership is never repaired and never proves closure.
        assert states[22].state is ObservedPortState.CLOSED
        assert states[22].state_origin is StateOrigin.EXTRA_PORTS_AGGREGATE
        assert closure_proven(
            build_phase_result(
                _raw(TCP_AGGREGATED_CLOSED_XML), _tcp_invocation(),
                findings=(), run_ref="r1", phase="tcp_scan",
            ),
            22,
        ) is False

    def test_aggregate_open_never_proves_an_open_port(self):
        host = ET.fromstring(
            "<host><ports><extraports state='open' count='1'/></ports></host>"
        )
        states = extract_port_states(host, [22], PortProtocol.TCP)
        assert states[22].state is not ObservedPortState.OPEN


# ---------------------------------------------------------------------------
# D-7 — real argv and run_ref on findings, all states retained
# ---------------------------------------------------------------------------

class TestEvidenceAndStates:
    def test_tcp_findings_carry_real_argv_and_run_ref(self):
        with patch("detect.tcp_scan._run_nmap_tcp", return_value=TCP_COMPLETE_XML):
            findings = tcp_scan(
                "192.0.2.10", "session-test", ports="22,80", auto_confirm=True,
            )
        assert len(findings) == 1
        finding = findings[0]
        assert finding.target_port == 80
        assert "nmap" in finding.evidence.command
        assert "-oX" in finding.evidence.command
        assert "-p 22,80" in finding.evidence.command
        assert "192.0.2.10" in finding.evidence.command
        assert finding.evidence.run_ref
        assert findings.run_ref == finding.evidence.run_ref
        assert findings.phase_result.run_ref == finding.evidence.run_ref
        # Closed state is retained in the phase map, not reported as a finding.
        assert findings.phase_result.port_states[22].state is ObservedPortState.CLOSED
        assert findings.phase_result.completeness is Completeness.COMPLETE

    def test_udp_phase_keeps_all_states_and_findings_only_open(self):
        with patch("detect.udp_scan._run_nmap_udp", return_value=UDP_MIXED_XML), \
             patch("detect.udp_scan.display") as shown:
            findings = udp_scan(
                "192.0.2.10", "session-test", ports="53,69,161", auto_confirm=True,
            )
        assert [f.target_port for f in findings] == [53]
        phase = findings.phase_result
        assert phase.port_states[161].state is ObservedPortState.OPEN_OR_FILTERED
        assert phase.port_states[69].state is ObservedPortState.CLOSED
        assert phase.completeness is not Completeness.COMPLETE
        assert findings[0].evidence.run_ref == phase.run_ref
        assert "-sU" in findings[0].evidence.command
        messages = [str(call.args[0]) for call in shown.call_args_list if call.args]
        assert any(UDP_COMPLETENESS_UNAVAILABLE_MESSAGE in m for m in messages)

    def test_defect_summary_is_stable_and_targeted(self):
        from core.scan_context import CertificationDefect

        defects = [
            CertificationDefect("B", None),
            CertificationDefect("A", "192.0.2.10"),
            CertificationDefect("A", "192.0.2.10"),
        ]
        assert defect_summary(defects) == ("A@192.0.2.10", "B")

    def test_expand_scope_is_interval_based(self):
        assert expand_scope("1-3,5") == frozenset({1, 2, 3, 5})
        assert expand_scope("3,1-2") is None  # non-canonical is refused

    def test_udp_command_never_enables_service_version(self):
        """D-3: no -sV activation and no OS/budget change on the UDP path."""
        from detect import udp_scan as udp_module

        for profile in udp_module.PROFILE_FLAGS:
            argv = udp_module._udp_command("192.0.2.10", profile, "53,161")
            assert "-sU" in argv
            assert not any(flag.startswith("-sV") or flag == "-O" for flag in argv)

    def test_pure_udp_parse_does_not_fabricate_a_command(self):
        from detect.udp_scan import _parse_udp_xml

        findings = _parse_udp_xml(UDP_MIXED_XML, "192.0.2.10", "session-test")
        assert [f.target_port for f in findings] == [53]
        assert findings[0].evidence.command == ""
        assert findings[0].evidence.run_ref == ""
