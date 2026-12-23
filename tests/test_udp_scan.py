"""
tests/test_udp_scan.py — Unit tests for detect/udp_scan.py

Critical negative tests:
- "open|filtered" MUST NOT produce a Finding
- "closed" MUST NOT produce a Finding
- Only strict "open" state produces a Finding
"""

import subprocess
from io import StringIO
import pytest
from unittest.mock import patch

import core.logger
from rich.console import Console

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
    udp_scan_with_context,
    _parse_udp_xml,
    _extract_udp_service,
    _run_nmap_udp,
)
import xml.etree.ElementTree as ET


# ---------------------------------------------------------------------------
# Fixed XML fixtures
# ---------------------------------------------------------------------------


class TestUdpPrivilegeHandling:
    def test_udp_command_uses_targeted_sudo_on_linux_non_root(self, monkeypatch):
        from core import nmap_privileges

        monkeypatch.setattr(nmap_privileges, "is_linux", lambda: True)
        monkeypatch.setattr(nmap_privileges, "effective_uid", lambda: 1000)
        monkeypatch.setattr(
            nmap_privileges.shutil, "which",
            lambda name: "/usr/bin/sudo" if name == "sudo" else None,
        )

        completed = subprocess.CompletedProcess(
            args=["nmap"], returncode=0, stdout=UDP_XML_EMPTY, stderr=""
        )
        with patch("detect.udp_scan.subprocess.run", return_value=completed) as run:
            _run_nmap_udp("192.0.2.10", "normal", "161")
        command = run.call_args.args[0]
        assert command[0].endswith("sudo")
        assert command[1] == "nmap"
        assert "-sU" in command
        assert "-E" not in command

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


def _udp_xml(
    ports_xml: str,
    numservices: int,
    *,
    host_state: str = "up",
    timedout: bool = False,
    finished: bool = True,
) -> str:
    """Build a minimal nmap UDP XML document with a complete port table."""
    timedout_attr = ' timedout="true"' if timedout else ""
    runstats = (
        '<runstats><finished exit="success"/>'
        '<hosts up="1" down="0" total="1"/></runstats>'
        if finished
        else "<runstats/>"
    )
    return (
        '<?xml version="1.0"?>'
        "<nmaprun>"
        f'<scaninfo type="udp" protocol="udp" numservices="{numservices}" '
        f'services="1-{numservices}"/>'
        f'<host{timedout_attr}>'
        f'<status state="{host_state}"/>'
        '<address addr="192.168.1.1" addrtype="ipv4"/>'
        f"<ports>{ports_xml}</ports>"
        "</host>"
        f"{runstats}"
        "</nmaprun>"
    )


UDP_XML_ONE_OPEN = _udp_xml("""
      <port protocol="udp" portid="53">
        <state state="open" reason="udp-response"/>
        <service name="domain" product="dnsmasq" version="2.86" method="probed"/>
      </port>""", 1)

UDP_XML_OPEN_FILTERED = _udp_xml("""
      <port protocol="udp" portid="161">
        <state state="open|filtered" reason="no-response"/>
        <service name="snmp" method="table"/>
      </port>""", 1)

UDP_XML_CLOSED = _udp_xml("""
      <port protocol="udp" portid="69">
        <state state="closed" reason="port-unreach"/>
        <service name="tftp" method="table"/>
      </port>""", 1)

UDP_XML_MIXED = _udp_xml("""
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
      </port>""", 3)

# Complete scan, no open port: the three planned ports are summarised by nmap.
UDP_XML_EMPTY = _udp_xml("""
      <extraports state="closed" count="3">
        <extrareasons reason="port-unreach" count="3"/>
      </extraports>""", 3)

# Well-formed but semantically incomplete: must be refused by udp_scan().
UDP_XML_SEMANTICALLY_EMPTY = '<?xml version="1.0"?><nmaprun></nmaprun>'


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

    def test_well_formed_but_semantically_empty_xml_raises(self):
        # Regression: <nmaprun/> proves nothing about a completed UDP scan.
        with patch("detect.udp_scan._run_nmap_udp",
                   return_value=UDP_XML_SEMANTICALLY_EMPTY):
            with pytest.raises(UdpScanFailed):
                udp_scan("192.168.1.1", "session-test", auto_confirm=True)

    def test_missing_finished_marker_raises(self):
        xml = _udp_xml("""<port protocol="udp" portid="53">
            <state state="closed"/></port>""", 1, finished=False)
        with patch("detect.udp_scan._run_nmap_udp", return_value=xml):
            with pytest.raises(UdpScanFailed):
                udp_scan("192.168.1.1", "session-test", auto_confirm=True)

    def test_partial_port_table_raises(self):
        xml = _udp_xml("""<port protocol="udp" portid="53">
            <state state="open"/></port>""", 2)
        with patch("detect.udp_scan._run_nmap_udp", return_value=xml):
            with pytest.raises(UdpScanFailed):
                udp_scan("192.168.1.1", "session-test", auto_confirm=True)

    def test_invalid_extraports_count_raises(self):
        xml = _udp_xml("""<extraports state="closed" count="x"/>""", 1)
        with patch("detect.udp_scan._run_nmap_udp", return_value=xml):
            with pytest.raises(UdpScanFailed):
                udp_scan("192.168.1.1", "session-test", auto_confirm=True)

    def test_extraports_without_state_raises(self):
        xml = _udp_xml("""<extraports count="1"/>""", 1)
        with patch("detect.udp_scan._run_nmap_udp", return_value=xml):
            with pytest.raises(UdpScanFailed):
                udp_scan("192.168.1.1", "session-test", auto_confirm=True)

    def test_explicit_port_without_state_raises(self):
        # Regression (review round 2): a port entry without a <state> must not
        # be counted, otherwise an incomplete table could still pass as a
        # successful empty scan.
        xml = _udp_xml("""<port protocol="udp" portid="53"/>""", 1)
        with patch("detect.udp_scan._run_nmap_udp", return_value=xml):
            with pytest.raises(UdpScanFailed):
                udp_scan("192.168.1.1", "session-test", auto_confirm=True)

    def test_host_down_raises(self):
        xml = _udp_xml("", 1, host_state="down")
        with patch("detect.udp_scan._run_nmap_udp", return_value=xml):
            with pytest.raises(UdpScanFailed):
                udp_scan("192.168.1.1", "session-test", auto_confirm=True)

    def test_timedout_host_raises(self):
        xml = _udp_xml("""<extraports state="closed" count="1"/>""", 1,
                       timedout=True)
        with patch("detect.udp_scan._run_nmap_udp", return_value=xml):
            with pytest.raises(UdpScanFailed):
                udp_scan("192.168.1.1", "session-test", auto_confirm=True)

    def test_valid_empty_xml_returns_empty(self):
        with patch("detect.udp_scan.typer.confirm", return_value=True), \
             patch("detect.udp_scan._run_nmap_udp", return_value=UDP_XML_EMPTY):
            assert udp_scan("192.168.1.1", "session-test") == []

    def test_extraports_and_explicit_ports_are_counted_together(self):
        xml = _udp_xml("""
            <extraports state="closed" count="2"/>
            <port protocol="udp" portid="53">
              <state state="open" reason="udp-response"/>
            </port>""", 3)
        with patch("detect.udp_scan._run_nmap_udp", return_value=xml):
            result = udp_scan("192.168.1.1", "session-test", auto_confirm=True)
        assert [f.target_port for f in result] == [53]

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


class TestUdpScanUserMessages:
    """R2: standalone UDP messages use product wording; diagnostics stay."""

    def test_confirmation_prompt_uses_product_label(self):
        with patch("detect.udp_scan.typer.confirm", return_value=False) as confirm:
            with pytest.raises(UdpScanCancelled):
                udp_scan("192.168.1.1", "session-test")
        prompt = confirm.call_args.args[0]
        assert prompt.startswith("[Analyse UDP]")
        assert "[udp_scan]" not in prompt

    def test_context_confirmation_prompt_uses_product_label(self):
        with patch("detect.udp_scan.typer.confirm", return_value=False) as confirm:
            with pytest.raises(UdpScanCancelled):
                udp_scan_with_context(
                    "192.168.1.1", "session-test", context_id="ctx-test",
                )
        prompt = confirm.call_args.args[0]
        assert prompt.startswith("[Analyse UDP]")
        assert "[udp_scan]" not in prompt

    def test_no_response_message_is_french_without_nmap(self):
        buffer = StringIO()
        console = Console(file=buffer, width=120, color_system=None)
        with patch.object(core.logger, "_console", console), \
             patch("detect.udp_scan.typer.confirm", return_value=True), \
             patch("detect.udp_scan._run_nmap_udp", return_value=None):
            with pytest.raises(UdpScanFailed):
                udp_scan("192.168.1.1", "session-test")
        out = buffer.getvalue()
        assert "Aucune réponse de l'analyse UDP sur 192.168.1.1." in out
        assert "No response from nmap" not in out
        assert "nmap" not in out

    def test_nmap_not_found_diagnostic_is_preserved(self):
        buffer = StringIO()
        console = Console(file=buffer, width=120, color_system=None)
        with patch.object(core.logger, "_console", console), \
             patch("detect.udp_scan.subprocess.run", side_effect=FileNotFoundError):
            assert _run_nmap_udp("192.168.1.1", "normal", "53") is None
        assert "nmap not found. Run 'netlab doctor'." in buffer.getvalue()

    def test_nmap_failed_exit_diagnostic_is_preserved(self):
        completed = subprocess.CompletedProcess(["nmap"], 1, "", "requires root")
        buffer = StringIO()
        console = Console(file=buffer, width=120, color_system=None)
        with patch.object(core.logger, "_console", console), \
             patch("detect.udp_scan.subprocess.run", return_value=completed):
            assert _run_nmap_udp("192.168.1.1", "normal", "53") is None
        out = buffer.getvalue()
        assert "nmap UDP scan failed (exit 1): requires root" in out

    def test_xml_parse_error_diagnostic_is_preserved(self):
        buffer = StringIO()
        console = Console(file=buffer, width=120, color_system=None)
        with patch.object(core.logger, "_console", console), \
             patch("detect.udp_scan.typer.confirm", return_value=True), \
             patch("detect.udp_scan._run_nmap_udp", return_value="not xml <<<"):
            with pytest.raises(UdpScanFailed):
                udp_scan("192.168.1.1", "session-test")
        assert "Failed to parse nmap UDP XML output." in buffer.getvalue()
