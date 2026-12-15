"""
tests/test_udp_scan.py — Unit tests for detect/udp_scan.py

Critical negative tests:
- "open|filtered" MUST NOT produce a Finding
- "closed" MUST NOT produce a Finding
- Only strict "open" state produces a Finding
"""

import subprocess
import pytest
from unittest.mock import patch

from core.finding import (
    Category,
    Confidence,
    FindingStatus,
)
from detect.udp_scan import (
    UDP_COMPLETENESS_UNAVAILABLE_MESSAGE,
    UdpScanCancelled,
    UdpScanFailed,
    udp_scan,
    _parse_udp_xml,
    _extract_udp_service,
    _run_nmap_udp,
)
import xml.etree.ElementTree as ET


# ---------------------------------------------------------------------------
# Fixed XML fixtures
# ---------------------------------------------------------------------------


class TestUdpPrivilegeHandling:
    def test_udp_command_keeps_privileged_operation_explicit(self):
        completed = subprocess.CompletedProcess(
            args=["nmap"], returncode=0, stdout=UDP_XML_EMPTY, stderr=""
        )
        with patch("detect.udp_scan.subprocess.run", return_value=completed) as run:
            _run_nmap_udp("192.0.2.10", "normal", "161")
        command = run.call_args.args[0]
        assert "-sU" in command
        assert "sudo" not in command

    def test_udp_nonzero_exit_is_failure_not_empty_success(self):
        completed = subprocess.CompletedProcess(
            args=["nmap"], returncode=1, stdout="<nmaprun/>",
            stderr="UDP scan requires root privileges"
        )
        with patch("detect.udp_scan.subprocess.run", return_value=completed):
            assert _run_nmap_udp("192.0.2.10", "normal", "161") is None

    def test_profiles_do_not_advertise_an_inert_version_scan(self):
        """D-5: --version-intensity is inert without -sV and must be removed."""
        from detect.udp_scan import PROFILE_FLAGS

        for profile, flags in PROFILE_FLAGS.items():
            assert "--version-intensity" not in flags, profile
            assert "-sV" not in flags, profile


UDP_XML_ONE_OPEN = """<?xml version="1.0"?>
<nmaprun>
  <host>
    <address addr="192.168.1.1" addrtype="ipv4"/>
    <ports>
      <port protocol="udp" portid="53">
        <state state="open" reason="udp-response"/>
        <service name="domain" product="dnsmasq" version="2.86" method="probed"/>
      </port>
    </ports>
  </host>
</nmaprun>"""

UDP_XML_OPEN_FILTERED = """<?xml version="1.0"?>
<nmaprun>
  <host>
    <address addr="192.168.1.1" addrtype="ipv4"/>
    <ports>
      <port protocol="udp" portid="161">
        <state state="open|filtered" reason="no-response"/>
        <service name="snmp" method="table"/>
      </port>
    </ports>
  </host>
</nmaprun>"""

UDP_XML_CLOSED = """<?xml version="1.0"?>
<nmaprun>
  <host>
    <address addr="192.168.1.1" addrtype="ipv4"/>
    <ports>
      <port protocol="udp" portid="69">
        <state state="closed" reason="port-unreach"/>
        <service name="tftp" method="table"/>
      </port>
    </ports>
  </host>
</nmaprun>"""

UDP_XML_MIXED = """<?xml version="1.0"?>
<nmaprun>
  <host>
    <address addr="192.168.1.1" addrtype="ipv4"/>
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
</nmaprun>"""

UDP_XML_EMPTY = """<?xml version="1.0"?><nmaprun></nmaprun>"""


# ---------------------------------------------------------------------------
# _parse_udp_xml
# ---------------------------------------------------------------------------

class TestParseUdpXml:
    def test_open_port_returns_one_finding(self):
        findings = _parse_udp_xml(UDP_XML_ONE_OPEN, "192.168.1.1", "session-test")
        assert len(findings) == 1
        assert findings[0].target_port == 53

    def test_open_filtered_produces_no_finding(self):
        """CRITICAL: open|filtered must NEVER produce a Finding."""
        findings = _parse_udp_xml(UDP_XML_OPEN_FILTERED, "192.168.1.1", "session-test")
        assert findings == []

    def test_closed_produces_no_finding(self):
        """CRITICAL: closed UDP port must NEVER produce a Finding."""
        findings = _parse_udp_xml(UDP_XML_CLOSED, "192.168.1.1", "session-test")
        assert findings == []

    def test_mixed_states_only_open_returned(self):
        """Only port 53 (open) — 161 (open|filtered) and 69 (closed) excluded."""
        findings = _parse_udp_xml(UDP_XML_MIXED, "192.168.1.1", "session-test")
        assert len(findings) == 1
        assert findings[0].target_port == 53

    def test_finding_module_is_udp_scan(self):
        findings = _parse_udp_xml(UDP_XML_ONE_OPEN, "192.168.1.1", "session-test")
        assert findings[0].module == "udp_scan"

    def test_finding_category_is_service(self):
        findings = _parse_udp_xml(UDP_XML_ONE_OPEN, "192.168.1.1", "session-test")
        assert findings[0].category == Category.SERVICE

    def test_empty_xml_returns_empty(self):
        findings = _parse_udp_xml(UDP_XML_EMPTY, "192.168.1.1", "session-test")
        assert findings == []

    def test_malformed_xml_refuses_instead_of_returning_empty(self):
        """CRITICAL: invalid XML proves nothing and must not become []."""
        with pytest.raises(UdpScanFailed, match="Invalid nmap UDP XML output"):
            _parse_udp_xml("not xml <<<", "192.168.1.1", "session-test")

    def test_invalid_portid_refuses_instead_of_coercing_to_zero(self):
        xml = """<nmaprun><host><address addr="192.168.1.1" addrtype="ipv4"/>
        <ports><port protocol="udp" portid="not-a-port">
        <state state="open" reason="udp-response"/></port></ports></host></nmaprun>"""
        with pytest.raises(UdpScanFailed, match="Invalid UDP portid"):
            _parse_udp_xml(xml, "192.168.1.1", "session-test")


# ---------------------------------------------------------------------------
# Finding invariants
# ---------------------------------------------------------------------------

class TestUdpFindingInvariants:
    def test_risk_score_is_none(self):
        findings = _parse_udp_xml(UDP_XML_ONE_OPEN, "192.168.1.1", "session-test")
        assert all(f.risk_score is None for f in findings)

    def test_explanation_is_none(self):
        findings = _parse_udp_xml(UDP_XML_ONE_OPEN, "192.168.1.1", "session-test")
        assert all(f.explanation is None for f in findings)

    def test_evidence_raw_not_empty(self):
        findings = _parse_udp_xml(UDP_XML_ONE_OPEN, "192.168.1.1", "session-test")
        assert all(f.evidence.raw != "" for f in findings)

    def test_session_id_propagated(self):
        findings = _parse_udp_xml(UDP_XML_ONE_OPEN, "192.168.1.1", "session-xyz")
        assert findings[0].session_id == "session-xyz"

    def test_status_is_open(self):
        findings = _parse_udp_xml(UDP_XML_ONE_OPEN, "192.168.1.1", "session-test")
        assert findings[0].status == FindingStatus.OPEN


# ---------------------------------------------------------------------------
# udp_scan() — integration
# ---------------------------------------------------------------------------

class TestUdpScan:
    def test_cancelled_raises_udp_scan_cancelled(self):
        with patch("detect.udp_scan.typer.confirm", return_value=False):
            with pytest.raises(UdpScanCancelled):
                udp_scan("192.168.1.1", "session-test")

    def test_nmap_not_found_raises_udp_scan_failed(self):
        with patch("detect.udp_scan.typer.confirm", return_value=True), \
             patch("detect.udp_scan._run_nmap_udp", return_value=None):
            with pytest.raises(UdpScanFailed):
                udp_scan("192.168.1.1", "session-test")

    def test_timeout_raises_udp_scan_failed(self):
        with patch("detect.udp_scan.typer.confirm", return_value=True), \
             patch("detect.udp_scan.subprocess.run", side_effect=subprocess.TimeoutExpired("nmap", 600)):
            with pytest.raises(UdpScanFailed):
                udp_scan("192.168.1.1", "session-test")

    def test_subprocess_error_raises_udp_scan_failed(self):
        with patch("detect.udp_scan.typer.confirm", return_value=True), \
             patch("detect.udp_scan.subprocess.run", side_effect=RuntimeError("nmap failed")):
            with pytest.raises(UdpScanFailed):
                udp_scan("192.168.1.1", "session-test")

    def test_malformed_xml_raises_udp_scan_failed(self):
        with patch("detect.udp_scan.typer.confirm", return_value=True), \
             patch("detect.udp_scan._run_nmap_udp", return_value="not xml <<<"):
            with pytest.raises(UdpScanFailed):
                udp_scan("192.168.1.1", "session-test")

    def test_valid_empty_xml_returns_empty(self):
        with patch("detect.udp_scan.typer.confirm", return_value=True), \
             patch("detect.udp_scan._run_nmap_udp", return_value=UDP_XML_EMPTY):
            assert udp_scan("192.168.1.1", "session-test") == []

    def test_open_udp_port_returns_finding(self):
        with patch("detect.udp_scan.typer.confirm", return_value=True), \
             patch("detect.udp_scan._run_nmap_udp", return_value=UDP_XML_ONE_OPEN):
            result = udp_scan("192.168.1.1", "session-test")
        assert len(result) == 1
        assert result[0].target_port == 53

    def test_message_never_claims_completeness(self):
        """R2.2 §C.8: the exact message, both with and without Findings."""
        for xml in (UDP_XML_ONE_OPEN, UDP_XML_EMPTY):
            with patch("detect.udp_scan.typer.confirm", return_value=True), \
                 patch("detect.udp_scan._run_nmap_udp", return_value=xml), \
                 patch("detect.udp_scan.display") as shown:
                udp_scan("192.168.1.1", "session-test")
            messages = [str(call.args[0]) for call in shown.call_args_list if call.args]
            assert any(UDP_COMPLETENESS_UNAVAILABLE_MESSAGE in m for m in messages)
        assert UDP_COMPLETENESS_UNAVAILABLE_MESSAGE == (
            "UDP scan finished — SCAN-01 gate unavailable; coverage not certified."
        )

    def test_all_findings_risk_score_none(self):
        with patch("detect.udp_scan.typer.confirm", return_value=True), \
             patch("detect.udp_scan._run_nmap_udp", return_value=UDP_XML_ONE_OPEN):
            result = udp_scan("192.168.1.1", "session-test")
        assert all(f.risk_score is None for f in result)
