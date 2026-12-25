"""
tests/test_tcp_scan.py — Unit tests for detect/tcp_scan.py

Strategy:
- ZERO real network calls — nmap subprocess always mocked
- Fixed XML strings replicate real nmap output
- Tests cover: open ports, closed ports, filtered ports,
  service extraction, confidence rules, profile flags, invariants

Critical negative tests:
- Closed port MUST NOT produce a Finding
- Filtered port MUST NOT produce a Finding
- open|filtered port MUST NOT produce a Finding
"""

import subprocess
import pytest
from unittest.mock import patch, MagicMock

from core.finding import (
    Finding,
    Category,
    Severity,
    Confidence,
    Exposure,
    FindingStatus,
)
from detect.tcp_scan import (
    TcpScanCancelled,
    TcpScanFailed,
    tcp_scan,
    tcp_scan_with_context,
    _parse_tcp_xml,
    _parse_tcp_xml_with_states,
    _extract_service,
    _run_nmap_tcp,
    PROFILE_FLAGS,
    PortState,
    HostTcpObservation,
    _parse_host_tcp_states,
    _expand_port_spec,
    parse_sentinel_open_ports,
)
import xml.etree.ElementTree as ET


# ---------------------------------------------------------------------------
# Fixed XML fixtures
# ---------------------------------------------------------------------------

TCP_XML_ONE_OPEN = """<?xml version="1.0"?>
<nmaprun>
  <scaninfo type="connect" protocol="tcp" numservices="1" services="445"/>
  <host>
    <status state="up" reason="syn-ack" reason_ttl="128"/>
    <address addr="192.168.1.26" addrtype="ipv4"/>
    <ports>
      <port protocol="tcp" portid="445">
        <state state="open" reason="syn-ack"/>
        <service name="microsoft-ds" product="Microsoft Windows Server 2019"
                 version="" extrainfo="workgroup: WORKGROUP" method="probed"/>
      </port>
    </ports>
  </host>
  <runstats>
    <finished time="1700000000" exit="success" elapsed="2.10"/>
    <hosts up="1" down="0" total="1"/>
  </runstats>
</nmaprun>"""

TCP_XML_MULTIPLE_OPEN = """<?xml version="1.0"?>
<nmaprun>
  <host>
    <address addr="192.168.1.1" addrtype="ipv4"/>
    <ports>
      <port protocol="tcp" portid="22">
        <state state="open" reason="syn-ack"/>
        <service name="ssh" product="OpenSSH" version="7.4" method="probed"/>
      </port>
      <port protocol="tcp" portid="80">
        <state state="open" reason="syn-ack"/>
        <service name="http" product="nginx" version="1.18.0" method="probed"/>
      </port>
      <port protocol="tcp" portid="443">
        <state state="open" reason="syn-ack"/>
        <service name="https" product="" version="" method="table"/>
      </port>
    </ports>
  </host>
</nmaprun>"""

TCP_XML_CLOSED_PORT = """<?xml version="1.0"?>
<nmaprun>
  <host>
    <address addr="192.168.1.1" addrtype="ipv4"/>
    <ports>
      <port protocol="tcp" portid="23">
        <state state="closed" reason="rst"/>
        <service name="telnet" method="table"/>
      </port>
    </ports>
  </host>
</nmaprun>"""

TCP_XML_FILTERED_PORT = """<?xml version="1.0"?>
<nmaprun>
  <host>
    <address addr="192.168.1.1" addrtype="ipv4"/>
    <ports>
      <port protocol="tcp" portid="3389">
        <state state="filtered" reason="no-response"/>
        <service name="ms-wbt-server" method="table"/>
      </port>
    </ports>
  </host>
</nmaprun>"""

TCP_XML_MIXED = """<?xml version="1.0"?>
<nmaprun>
  <host>
    <address addr="192.168.1.10" addrtype="ipv4"/>
    <ports>
      <port protocol="tcp" portid="22">
        <state state="open" reason="syn-ack"/>
        <service name="ssh" product="OpenSSH" version="8.9" method="probed"/>
      </port>
      <port protocol="tcp" portid="23">
        <state state="closed" reason="rst"/>
        <service name="telnet" method="table"/>
      </port>
      <port protocol="tcp" portid="80">
        <state state="filtered" reason="no-response"/>
        <service name="http" method="table"/>
      </port>
    </ports>
  </host>
</nmaprun>"""

TCP_XML_NO_SERVICE = """<?xml version="1.0"?>
<nmaprun>
  <host>
    <address addr="192.168.1.1" addrtype="ipv4"/>
    <ports>
      <port protocol="tcp" portid="9999">
        <state state="open" reason="syn-ack"/>
      </port>
    </ports>
  </host>
</nmaprun>"""

TCP_XML_EMPTY = """<?xml version="1.0"?><nmaprun></nmaprun>"""

# Complete run, host up, zero open ports (closed ports only).
TCP_XML_UP_NO_OPEN_PORTS = """<?xml version="1.0"?>
<nmaprun>
  <scaninfo type="connect" protocol="tcp" numservices="3" services="23,80,443"/>
  <host>
    <status state="up" reason="echo-reply" reason_ttl="64"/>
    <address addr="192.168.1.1" addrtype="ipv4"/>
    <ports>
      <extraports state="closed" count="3">
        <extrareasons reason="conn-refused" count="3" proto="tcp" ports="23,80,443"/>
      </extraports>
    </ports>
  </host>
  <runstats>
    <finished time="1700000000" exit="success" elapsed="1.20"/>
    <hosts up="1" down="0" total="1"/>
  </runstats>
</nmaprun>"""

# Host down and not printed by nmap (no host element without verbosity).
TCP_XML_DOWN_UNREPORTED = """<?xml version="1.0"?>
<nmaprun>
  <scaninfo type="connect" protocol="tcp" numservices="1" services="23"/>
  <runstats>
    <finished time="1700000000" exit="success" elapsed="1.00"/>
    <hosts up="0" down="1" total="1"/>
  </runstats>
</nmaprun>"""

# Host explicitly reported down.
TCP_XML_DOWN_REPORTED = """<?xml version="1.0"?>
<nmaprun>
  <scaninfo type="connect" protocol="tcp" numservices="1" services="23"/>
  <host>
    <status state="down" reason="no-response"/>
    <address addr="192.168.1.1" addrtype="ipv4"/>
  </host>
  <runstats>
    <finished time="1700000000" exit="success" elapsed="1.00"/>
    <hosts up="0" down="1" total="1"/>
  </runstats>
</nmaprun>"""

# Up host with a port table but no runstats: the run is not proven finished.
TCP_XML_NO_RUNSTATS = """<?xml version="1.0"?>
<nmaprun>
  <scaninfo type="connect" protocol="tcp" numservices="1" services="23"/>
  <host>
    <status state="up" reason="echo-reply"/>
    <address addr="192.168.1.1" addrtype="ipv4"/>
    <ports>
      <extraports state="closed" count="1">
        <extrareasons reason="conn-refused" count="1" proto="tcp" ports="23"/>
      </extraports>
    </ports>
  </host>
</nmaprun>"""

# Complete-looking run whose runstats report an error exit.
TCP_XML_RUN_ERROR = """<?xml version="1.0"?>
<nmaprun>
  <scaninfo type="connect" protocol="tcp" numservices="1" services="23"/>
  <host>
    <status state="up" reason="echo-reply"/>
    <address addr="192.168.1.1" addrtype="ipv4"/>
    <ports>
      <extraports state="closed" count="1">
        <extrareasons reason="conn-refused" count="1" proto="tcp" ports="23"/>
      </extraports>
    </ports>
  </host>
  <runstats>
    <finished time="1700000000" exit="error" errormsg="Interrupted"/>
    <hosts up="1" down="0" total="1"/>
  </runstats>
</nmaprun>"""

# Up host without any port table.
TCP_XML_NO_PORT_TABLE = """<?xml version="1.0"?>
<nmaprun>
  <scaninfo type="connect" protocol="tcp" numservices="1" services="23"/>
  <host>
    <status state="up" reason="echo-reply"/>
    <address addr="192.168.1.1" addrtype="ipv4"/>
  </host>
  <runstats>
    <finished time="1700000000" exit="success" elapsed="1.00"/>
    <hosts up="1" down="0" total="1"/>
  </runstats>
</nmaprun>"""
# Real nmap 7.95 output (-p 2000-2100), paths removed: zero open ports, all closed.
TCP_XML_REAL_CLOSED_RANGE = """<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE nmaprun>
<nmaprun scanner="nmap" args="nmap -sV --version-intensity 5 -T3 -oX - -p 2000-2100 127.0.0.1" start="1791543719" startstr="Fri Oct  9 11:01:59 2026" version="7.95" xmloutputversion="1.05">
<scaninfo type="connect" protocol="tcp" numservices="101" services="2000-2100"/>
<verbose level="0"/>
<debugging level="0"/>
<hosthint><status state="up" reason="unknown-response" reason_ttl="0"/>
<address addr="127.0.0.1" addrtype="ipv4"/>
<hostnames>
</hostnames>
</hosthint>
<host starttime="1791543719" endtime="1791543719"><status state="up" reason="conn-refused" reason_ttl="0"/>
<address addr="127.0.0.1" addrtype="ipv4"/>
<hostnames>
<hostname name="localhost" type="PTR"/>
</hostnames>
<ports><extraports state="closed" count="101">
<extrareasons reason="conn-refused" count="101" proto="tcp" ports="2000-2100"/>
</extraports>
</ports>
<times srtt="58" rttvar="52" to="100000"/>
</host>
<runstats><finished time="1791543719" timestr="Fri Oct  9 11:01:59 2026" summary="Nmap done at Fri Oct  9 11:01:59 2026; 1 IP address (1 host up) scanned in 0.15 seconds" elapsed="0.15" exit="success"/><hosts up="1" down="0" total="1"/>
</runstats>
</nmaprun>"""

# Real nmap 7.95 output (-p 8080,2000-2100), paths removed: one open port, the rest closed.
TCP_XML_REAL_OPEN_AND_CLOSED = """<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE nmaprun>
<nmaprun scanner="nmap" args="nmap -sV --version-intensity 5 -T3 -oX - -p 8080,2000-2100 127.0.0.1" start="1791543719" startstr="Fri Oct  9 11:01:59 2026" version="7.95" xmloutputversion="1.05">
<scaninfo type="connect" protocol="tcp" numservices="102" services="2000-2100,8080"/>
<verbose level="0"/>
<debugging level="0"/>
<hosthint><status state="up" reason="unknown-response" reason_ttl="0"/>
<address addr="127.0.0.1" addrtype="ipv4"/>
<hostnames>
</hostnames>
</hosthint>
<host starttime="1791543719" endtime="1791543725"><status state="up" reason="conn-refused" reason_ttl="0"/>
<address addr="127.0.0.1" addrtype="ipv4"/>
<hostnames>
<hostname name="localhost" type="PTR"/>
</hostnames>
<ports><extraports state="closed" count="101">
<extrareasons reason="conn-refused" count="101" proto="tcp" ports="2000-2100"/>
</extraports>
<port protocol="tcp" portid="8080"><state state="open" reason="syn-ack" reason_ttl="0"/><service name="http" product="SimpleHTTPServer" version="0.6" extrainfo="Python 3.13.16" method="probed" conf="10"><cpe>cpe:/a:python:simplehttpserver:0.6</cpe></service></port>
</ports>
<times srtt="47" rttvar="39" to="100000"/>
</host>
<runstats><finished time="1791543725" timestr="Fri Oct  9 11:02:05 2026" summary="Nmap done at Fri Oct  9 11:02:05 2026; 1 IP address (1 host up) scanned in 6.18 seconds" elapsed="6.18" exit="success"/><hosts up="1" down="0" total="1"/>
</runstats>
</nmaprun>"""

# Real nmap 7.95 output (-p 19001), paths removed: one filtered port (no response).
TCP_XML_REAL_FILTERED_PORT = """<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE nmaprun>
<nmaprun scanner="nmap" args="nmap -sV --version-intensity 5 -T3 -oX - -p 19001 127.0.0.1" start="1791543725" startstr="Fri Oct  9 11:02:05 2026" version="7.95" xmloutputversion="1.05">
<scaninfo type="connect" protocol="tcp" numservices="1" services="19001"/>
<verbose level="0"/>
<debugging level="0"/>
<hosthint><status state="up" reason="unknown-response" reason_ttl="0"/>
<address addr="127.0.0.1" addrtype="ipv4"/>
<hostnames>
</hostnames>
</hosthint>
<host starttime="1791543725" endtime="1791543725"><status state="up" reason="conn-refused" reason_ttl="0"/>
<address addr="127.0.0.1" addrtype="ipv4"/>
<hostnames>
<hostname name="localhost" type="PTR"/>
</hostnames>
<ports><port protocol="tcp" portid="19001"><state state="filtered" reason="no-response" reason_ttl="0"/></port>
</ports>
<times srtt="82" rttvar="5000" to="100000"/>
</host>
<runstats><finished time="1791543725" timestr="Fri Oct  9 11:02:05 2026" summary="Nmap done at Fri Oct  9 11:02:05 2026; 1 IP address (1 host up) scanned in 0.38 seconds" elapsed="0.38" exit="success"/><hosts up="1" down="0" total="1"/>
</runstats>
</nmaprun>"""

# Real nmap 7.95 output (--host-timeout 300ms), paths removed: nmap dropped the port
# table and flagged the host timedout, while the run still reports exit="success".
TCP_XML_REAL_HOST_TIMEOUT_NO_PORTS = """<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE nmaprun>
<nmaprun scanner="nmap" args="nmap -sV --version-intensity 5 -T3 -oX - --host-timeout 300ms -p 18081,19001,2000-2010 127.0.0.1" start="1791543769" startstr="Fri Oct  9 11:02:49 2026" version="7.95" xmloutputversion="1.05">
<scaninfo type="connect" protocol="tcp" numservices="13" services="2000-2010,18081,19001"/>
<verbose level="0"/>
<debugging level="0"/>
<hosthint><status state="up" reason="unknown-response" reason_ttl="0"/>
<address addr="127.0.0.1" addrtype="ipv4"/>
<hostnames>
</hostnames>
</hosthint>
<host starttime="1791543769" endtime="1791543770" timedout="true"><status state="up" reason="conn-refused" reason_ttl="0"/>
<address addr="127.0.0.1" addrtype="ipv4"/>
<hostnames>
<hostname name="localhost" type="PTR"/>
</hostnames>
<times srtt="37" rttvar="188" to="100000"/>
</host>
<runstats><finished time="1791543770" timestr="Fri Oct  9 11:02:50 2026" summary="Nmap done at Fri Oct  9 11:02:50 2026; 1 IP address (1 host up) scanned in 1.27 seconds" elapsed="1.27" exit="success"/><hosts up="1" down="0" total="1"/>
</runstats>
</nmaprun>"""

# Real nmap 7.95 output (-p 2000-2100,2050-2150), paths removed: the two ranges overlap,
# so nmap counts the 151 distinct ports once (numservices="151") and records all closed.
TCP_XML_REAL_OVERLAPPING_RANGES = """<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE nmaprun>
<nmaprun scanner="nmap" args="nmap -sV --version-intensity 5 -T3 -oX - -p 2000-2100,2050-2150 127.0.0.1" start="1791545561" startstr="Fri Oct  9 11:32:41 2026" version="7.95" xmloutputversion="1.05">
<scaninfo type="connect" protocol="tcp" numservices="151" services="2000-2150"/>
<verbose level="0"/>
<debugging level="0"/>
<hosthint><status state="up" reason="unknown-response" reason_ttl="0"/>
<address addr="127.0.0.1" addrtype="ipv4"/>
<hostnames>
</hostnames>
</hosthint>
<host starttime="1791545561" endtime="1791545561"><status state="up" reason="conn-refused" reason_ttl="0"/>
<address addr="127.0.0.1" addrtype="ipv4"/>
<hostnames>
<hostname name="localhost" type="PTR"/>
</hostnames>
<ports><extraports state="closed" count="151">
<extrareasons reason="conn-refused" count="151" proto="tcp" ports="2000-2150"/>
</extraports>
</ports>
<times srtt="49" rttvar="41" to="100000"/>
</host>
<runstats><finished time="1791545561" timestr="Fri Oct  9 11:32:41 2026" summary="Nmap done at Fri Oct  9 11:32:41 2026; 1 IP address (1 host up) scanned in 0.14 seconds" elapsed="0.14" exit="success"/><hosts up="1" down="0" total="1"/>
</runstats>
</nmaprun>
"""


def _tcp_scaninfo(numservices: str, services: str = "23") -> str:
    """The <scaninfo> element nmap writes for a TCP connect scan (real format)."""
    return f'<scaninfo type="connect" protocol="tcp" numservices="{numservices}" services="{services}"/>'


def _up_host_xml(ports_inner: str, scaninfo: str = None) -> str:
    """Return a finished run with one up host whose <ports> holds ports_inner.

    scaninfo is written before the host; by default it plans one port
    (numservices="1"). Pass "" to leave the element out."""
    if scaninfo is None:
        scaninfo = _tcp_scaninfo("1")
    return (
        '<?xml version="1.0"?>\n<nmaprun>\n'
        f"  {scaninfo}\n"
        '  <host>\n'
        '    <status state="up" reason="conn-refused" reason_ttl="0"/>\n'
        '    <address addr="192.168.1.1" addrtype="ipv4"/>\n'
        f"    <ports>{ports_inner}</ports>\n"
        "  </host>\n"
        "  <runstats>\n"
        '    <finished time="1700000000" exit="success" elapsed="1.00"/>\n'
        '    <hosts up="1" down="0" total="1"/>\n'
        "  </runstats>\n</nmaprun>"
    )


MALFORMED_XML = "not xml <<<"


# ---------------------------------------------------------------------------
# _parse_tcp_xml — core parser tests
# ---------------------------------------------------------------------------

class TestParseTcpXml:
    def test_one_open_port_returns_one_finding(self):
        findings = _parse_tcp_xml(TCP_XML_ONE_OPEN, "192.168.1.26", "session-test")
        assert len(findings) == 1

    def test_finding_has_correct_port(self):
        findings = _parse_tcp_xml(TCP_XML_ONE_OPEN, "192.168.1.26", "session-test")
        assert findings[0].target_port == 445

    def test_finding_has_correct_ip(self):
        findings = _parse_tcp_xml(TCP_XML_ONE_OPEN, "192.168.1.26", "session-test")
        assert findings[0].target_ip == "192.168.1.26"

    def test_finding_service_name(self):
        findings = _parse_tcp_xml(TCP_XML_ONE_OPEN, "192.168.1.26", "session-test")
        assert findings[0].target_service == "microsoft-ds"

    def test_finding_module_is_tcp_scan(self):
        findings = _parse_tcp_xml(TCP_XML_ONE_OPEN, "192.168.1.26", "session-test")
        assert findings[0].module == "tcp_scan"

    def test_finding_category_is_service(self):
        findings = _parse_tcp_xml(TCP_XML_ONE_OPEN, "192.168.1.26", "session-test")
        assert findings[0].category == Category.SERVICE

    def test_multiple_open_ports(self):
        findings = _parse_tcp_xml(TCP_XML_MULTIPLE_OPEN, "192.168.1.1", "session-test")
        assert len(findings) == 3
        ports = {f.target_port for f in findings}
        assert ports == {22, 80, 443}

    # --- CRITICAL NEGATIVE TESTS ---

    def test_closed_port_produces_no_finding(self):
        """CRITICAL: closed ports must NEVER produce a Finding."""
        findings = _parse_tcp_xml(TCP_XML_CLOSED_PORT, "192.168.1.1", "session-test")
        assert findings == []

    def test_filtered_port_produces_no_finding(self):
        """CRITICAL: filtered ports must NEVER produce a Finding."""
        findings = _parse_tcp_xml(TCP_XML_FILTERED_PORT, "192.168.1.1", "session-test")
        assert findings == []

    def test_mixed_states_only_open_returned(self):
        """Only port 22 (open) should be returned — 23 (closed) and 80 (filtered) excluded."""
        findings = _parse_tcp_xml(TCP_XML_MIXED, "192.168.1.10", "session-test")
        assert len(findings) == 1
        assert findings[0].target_port == 22

    def test_empty_xml_returns_empty_list(self):
        findings = _parse_tcp_xml(TCP_XML_EMPTY, "192.168.1.1", "session-test")
        assert findings == []

    def test_malformed_xml_returns_empty_list(self):
        findings = _parse_tcp_xml(MALFORMED_XML, "192.168.1.1", "session-test")
        assert findings == []

    def test_open_port_without_service_returns_finding(self):
        """A port with no <service> element still produces a Finding."""
        findings = _parse_tcp_xml(TCP_XML_NO_SERVICE, "192.168.1.1", "session-test")
        assert len(findings) == 1
        assert findings[0].target_port == 9999


# ---------------------------------------------------------------------------
# _extract_service — confidence rules
# ---------------------------------------------------------------------------

class TestExtractService:
    def test_probed_method_returns_confirmed(self):
        xml = '<service name="ssh" product="OpenSSH" version="8.9" method="probed"/>'
        elem = ET.fromstring(xml)
        name, version, confidence = _extract_service(elem)
        assert confidence == Confidence.CONFIRMED
        assert name == "ssh"
        assert "OpenSSH" in version

    def test_table_with_version_returns_probable(self):
        xml = '<service name="http" product="Apache" version="2.4.51" method="table"/>'
        elem = ET.fromstring(xml)
        _, _, confidence = _extract_service(elem)
        assert confidence == Confidence.PROBABLE

    def test_table_without_version_returns_possible(self):
        xml = '<service name="unknown" method="table"/>'
        elem = ET.fromstring(xml)
        _, _, confidence = _extract_service(elem)
        assert confidence == Confidence.POSSIBLE

    def test_none_service_returns_confirmed(self):
        """No <service> element — port is open but service unknown. Still CONFIRMED."""
        name, version, confidence = _extract_service(None)
        assert confidence == Confidence.CONFIRMED
        assert name == ""
        assert version == ""

    def test_version_string_combines_product_version_extrainfo(self):
        xml = '<service name="ssh" product="OpenSSH" version="7.4" extrainfo="protocol 2.0" method="probed"/>'
        elem = ET.fromstring(xml)
        _, version, _ = _extract_service(elem)
        assert "OpenSSH" in version
        assert "7.4" in version
        assert "protocol 2.0" in version


# ---------------------------------------------------------------------------
# Finding invariants
# ---------------------------------------------------------------------------

class TestTcpFindingInvariants:
    def test_risk_score_is_none(self):
        findings = _parse_tcp_xml(TCP_XML_ONE_OPEN, "192.168.1.26", "session-test")
        assert all(f.risk_score is None for f in findings)

    def test_explanation_is_none(self):
        findings = _parse_tcp_xml(TCP_XML_ONE_OPEN, "192.168.1.26", "session-test")
        assert all(f.explanation is None for f in findings)

    def test_evidence_raw_not_empty(self):
        findings = _parse_tcp_xml(TCP_XML_ONE_OPEN, "192.168.1.26", "session-test")
        assert all(f.evidence.raw != "" for f in findings)

    def test_evidence_command_not_fabricated_without_a_run(self):
        """SCAN-01 D-7: a pure parse has no real argv, so command stays empty."""
        findings = _parse_tcp_xml(TCP_XML_ONE_OPEN, "192.168.1.26", "session-test")
        assert all(f.evidence.command == "" for f in findings)
        assert all(f.evidence.run_ref == "" for f in findings)

    def test_session_id_set_on_all_findings(self):
        findings = _parse_tcp_xml(TCP_XML_MULTIPLE_OPEN, "192.168.1.1", "session-abc")
        assert all(f.session_id == "session-abc" for f in findings)

    def test_status_is_open(self):
        findings = _parse_tcp_xml(TCP_XML_ONE_OPEN, "192.168.1.26", "session-test")
        assert all(f.status == FindingStatus.OPEN for f in findings)


# ---------------------------------------------------------------------------
# Profile flags
# ---------------------------------------------------------------------------

class TestProfileFlags:
    def test_normal_profile_has_T3(self):
        assert "-T3" in PROFILE_FLAGS["normal"]

    def test_stealth_profile_has_sS(self):
        assert "-sS" in PROFILE_FLAGS["stealth"]

    def test_stealth_profile_has_T2(self):
        assert "-T2" in PROFILE_FLAGS["stealth"]

    def test_aggressive_profile_has_T4(self):
        assert "-T4" in PROFILE_FLAGS["aggressive"]


# ---------------------------------------------------------------------------
# tcp_scan() — integration (nmap mocked)
# ---------------------------------------------------------------------------

class TestTcpScan:
    def test_cancelled_by_user_raises_tcp_scan_cancelled(self):
        with patch("detect.tcp_scan.typer.confirm", return_value=False):
            with pytest.raises(TcpScanCancelled):
                tcp_scan("192.168.1.1", "session-test")

    def test_nmap_not_found_raises_tcp_scan_failed(self):
        with patch("detect.tcp_scan.typer.confirm", return_value=True), \
             patch("detect.tcp_scan._run_nmap_tcp", return_value=None):
            with pytest.raises(TcpScanFailed):
                tcp_scan("192.168.1.1", "session-test")

    def test_timeout_raises_tcp_scan_failed(self):
        with patch("detect.tcp_scan.typer.confirm", return_value=True), \
             patch("detect.tcp_scan.subprocess.run", side_effect=subprocess.TimeoutExpired("nmap", 300)):
            with pytest.raises(TcpScanFailed):
                tcp_scan("192.168.1.1", "session-test")

    def test_known_launch_error_raises_tcp_scan_failed(self):
        with patch("detect.tcp_scan.typer.confirm", return_value=True), \
             patch("detect.tcp_scan.subprocess.run", side_effect=PermissionError("denied")):
            with pytest.raises(TcpScanFailed):
                tcp_scan("192.168.1.1", "session-test")

    def test_unexpected_exception_is_not_masked_as_scan_failure(self):
        # T20: a programming error must not be turned into a normal host failure.
        with patch("detect.tcp_scan.typer.confirm", return_value=True), \
             patch("detect.tcp_scan.subprocess.run", side_effect=RuntimeError("programming error")):
            with pytest.raises(RuntimeError, match="programming error"):
                tcp_scan("192.168.1.1", "session-test")

    def test_malformed_xml_raises_tcp_scan_failed(self):
        with patch("detect.tcp_scan.typer.confirm", return_value=True), \
             patch("detect.tcp_scan._run_nmap_tcp", return_value=MALFORMED_XML):
            with pytest.raises(TcpScanFailed):
                tcp_scan("192.168.1.1", "session-test")

    def test_empty_nmaprun_without_host_is_not_a_success(self):
        # T20: a valid XML that proves no up host is not a successful scan.
        with patch("detect.tcp_scan.typer.confirm", return_value=True), \
             patch("detect.tcp_scan._run_nmap_tcp", return_value=TCP_XML_EMPTY):
            with pytest.raises(TcpScanFailed):
                tcp_scan("192.168.1.1", "session-test")

    def test_host_up_without_open_ports_is_a_success(self):
        # T20: zero open ports on an up host is a completed TCP scan.
        with patch("detect.tcp_scan.typer.confirm", return_value=True), \
             patch("detect.tcp_scan._run_nmap_tcp", return_value=TCP_XML_UP_NO_OPEN_PORTS):
            assert tcp_scan("192.168.1.1", "session-test") == []

    def test_open_port_confirmed_returns_finding(self):
        with patch("detect.tcp_scan.typer.confirm", return_value=True), \
             patch("detect.tcp_scan._run_nmap_tcp", return_value=TCP_XML_ONE_OPEN):
            result = tcp_scan("192.168.1.26", "session-test")
        assert len(result) == 1
        assert result[0].target_port == 445

    def test_unknown_profile_falls_back_to_normal(self):
        with patch("detect.tcp_scan.typer.confirm", return_value=True), \
             patch("detect.tcp_scan._run_nmap_tcp", return_value=TCP_XML_UP_NO_OPEN_PORTS) as mock_nmap:
            tcp_scan("192.168.1.1", "session-test", profile="turbo")
        # Profile falls back to "normal" — _run_nmap_tcp called with "normal"
        call_args = mock_nmap.call_args
        assert call_args[0][1] == "normal"


# ---------------------------------------------------------------------------
# T20 — success criterion: the XML must prove a completed scan of an up host
# ---------------------------------------------------------------------------

class TestTcpSuccessCriterion:
    """A TCP scan is a success only when the nmap XML proves it."""

    def _scan(self, xml: str):
        with patch("detect.tcp_scan.typer.confirm", return_value=True), \
             patch("detect.tcp_scan._run_nmap_tcp", return_value=xml):
            return tcp_scan("192.168.1.1", "session-test")

    def test_host_up_with_zero_open_ports_is_a_success(self):
        assert self._scan(TCP_XML_UP_NO_OPEN_PORTS) == []

    def test_host_up_with_open_port_is_a_success(self):
        assert [f.target_port for f in self._scan(TCP_XML_ONE_OPEN)] == [445]

    def test_host_reported_down_is_not_a_success(self):
        with pytest.raises(TcpScanFailed):
            self._scan(TCP_XML_DOWN_REPORTED)

    def test_host_not_reported_is_not_a_success(self):
        with pytest.raises(TcpScanFailed):
            self._scan(TCP_XML_DOWN_UNREPORTED)

    def test_run_without_runstats_is_not_a_success(self):
        with pytest.raises(TcpScanFailed):
            self._scan(TCP_XML_NO_RUNSTATS)

    def test_run_with_error_exit_is_not_a_success(self):
        with pytest.raises(TcpScanFailed):
            self._scan(TCP_XML_RUN_ERROR)

    def test_up_host_without_port_table_is_not_a_success(self):
        with pytest.raises(TcpScanFailed):
            self._scan(TCP_XML_NO_PORT_TABLE)

    def test_unexpected_root_element_is_not_a_success(self):
        with pytest.raises(TcpScanFailed):
            self._scan('<?xml version="1.0"?><other/>')

    # Port accounting: nmap's <scaninfo numservices="N"> is the number of ports
    # it planned. The port table must record exactly N port states, as explicit
    # <port> entries plus the counts of <extraports> groups.

    def test_empty_port_table_is_not_a_success(self):
        with pytest.raises(TcpScanFailed):
            self._scan(_up_host_xml(""))

    def test_empty_port_table_with_zero_planned_ports_is_not_a_success(self):
        # numservices="0" is not a planned scan, and an empty <ports/> records nothing.
        with pytest.raises(TcpScanFailed):
            self._scan(_up_host_xml("", scaninfo=_tcp_scaninfo("0")))

    @pytest.mark.parametrize("group", [
        '<extraports state="closed" count="0"/>',
        '<extraports state="closed" count="-3"/>',
        '<extraports state="closed" count="x"/>',
        '<extraports state="closed"/>',
        '<extraports state="closed" count="' + "9" * 5000 + '"/>',
        '<extraports state="closed" count="65536"/>',
        '<extraports state="closed" count="999999999"/>',
    ], ids=["zero", "negative", "text", "absent", "overflow", "above-tcp-max", "nine-digits"])
    def test_port_table_without_a_valid_state_count_is_not_a_success(self, group):
        with pytest.raises(TcpScanFailed):
            self._scan(_up_host_xml(group))

    def test_invalid_extraports_count_beside_complete_entries_is_not_a_success(self):
        # The explicit entry matches the one planned port, but the group's size
        # is unknown: the table cannot be counted, so it is not proven complete.
        xml = _up_host_xml(
            '<port protocol="tcp" portid="18081">'
            '<state state="closed" reason="conn-refused" reason_ttl="0"/></port>'
            '<extraports state="closed" count="x"/>',
            scaninfo=_tcp_scaninfo("1", "18081"),
        )
        with pytest.raises(TcpScanFailed):
            self._scan(xml)

    def test_numservices_at_the_tcp_maximum_is_a_success(self):
        # 65535 is the highest TCP port: a full-range scan recording every port as closed is complete.
        xml = _up_host_xml(
            '<extraports state="closed" count="65535">'
            '<extrareasons reason="conn-refused" count="65535" proto="tcp" ports="1-65535"/>'
            "</extraports>",
            scaninfo=_tcp_scaninfo("65535", "1-65535"),
        )
        assert self._scan(xml) == []

    def test_states_summing_above_the_tcp_maximum_is_not_a_success(self):
        # Two groups of 60000 ports cannot belong to a scan of at most 65535 ports.
        xml = _up_host_xml(
            '<extraports state="closed" count="60000"/>'
            '<extraports state="filtered" count="60000"/>',
            scaninfo=_tcp_scaninfo("65535", "1-65535"),
        )
        with pytest.raises(TcpScanFailed):
            self._scan(xml)

    @pytest.mark.parametrize("states", [
        ("open", "open"),
        ("open", "closed"),
        ("closed", "closed"),
    ], ids=["open-twice", "open-then-closed", "closed-twice"])
    def test_repeated_tcp_port_is_not_a_success(self, states):
        # Two <port> entries for port 23 and numservices=2: the counts agree, but
        # the table records one port number twice, so it is not proven complete.
        first, second = states
        ports_inner = (
            f'<port protocol="tcp" portid="23"><state state="{first}" reason="syn-ack"/></port>'
            f'<port protocol="tcp" portid="23"><state state="{second}" reason="syn-ack"/></port>'
        )
        with pytest.raises(TcpScanFailed, match="TCP port 23 more than once"):
            self._scan(_up_host_xml(ports_inner, scaninfo=_tcp_scaninfo("2", "23")))

    @pytest.mark.parametrize("portid", [
        "0", "65536", "-1", "abc", "", "1.5", "23 ", "9" * 20,
    ], ids=["zero", "above-max", "negative", "text", "empty", "float", "space", "overflow"])
    def test_invalid_tcp_portid_is_not_a_success(self, portid):
        # A missing or malformed portid must never be coerced to 0 or skipped.
        xml = _up_host_xml(
            f'<port protocol="tcp" portid="{portid}">'
            '<state state="open" reason="syn-ack"/></port>',
        )
        with pytest.raises(TcpScanFailed, match="invalid TCP portid"):
            self._scan(xml)

    def test_standalone_parser_ignores_a_host_with_an_invalid_portid(self):
        # _parse_tcp_xml_with_states has no error channel (VERIFY uses its state
        # map). It must not invent port 0 nor crash: the whole host is ignored.
        xml = _up_host_xml(
            '<port protocol="tcp" portid="not-a-port">'
            '<state state="open" reason="syn-ack"/></port>',
        )
        with patch("detect.tcp_scan.display"):
            findings, states = _parse_tcp_xml_with_states(
                xml, "192.168.1.1", "session-test"
            )
        assert findings == []
        assert states == {}

    def test_zero_count_extraports_group_is_accepted_when_the_table_is_complete(self):
        # 0 is a valid extraports count: an explicit port plus an empty group still
        # records exactly the one planned port.
        xml = _up_host_xml(
            '<port protocol="tcp" portid="23">'
            '<state state="closed" reason="conn-refused" reason_ttl="0"/></port>'
            '<extraports state="filtered" count="0"/>',
        )
        assert self._scan(xml) == []

    def test_closed_port_recorded_as_port_entry_is_a_success(self):
        xml = _up_host_xml(
            '<port protocol="tcp" portid="18081">'
            '<state state="closed" reason="conn-refused" reason_ttl="0"/></port>'
        )
        assert self._scan(xml) == []

    def test_filtered_ports_summarised_in_extraports_is_a_success(self):
        xml = _up_host_xml(
            '<extraports state="filtered" count="12">'
            '<extrareasons reason="no-response" count="12" proto="tcp" ports="80,2000-2010"/>'
            "</extraports>",
            scaninfo=_tcp_scaninfo("12", "80,2000-2010"),
        )
        assert self._scan(xml) == []

    def test_closed_ports_grouped_in_extraports_covering_every_planned_port_is_a_success(self):
        xml = _up_host_xml(
            '<extraports state="closed" count="5">'
            '<extrareasons reason="conn-refused" count="5" proto="tcp" ports="2000-2004"/>'
            "</extraports>",
            scaninfo=_tcp_scaninfo("5", "2000-2004"),
        )
        assert self._scan(xml) == []

    def test_closed_and_filtered_groups_covering_every_planned_port_is_a_success(self):
        xml = _up_host_xml(
            '<extraports state="closed" count="10">'
            '<extrareasons reason="conn-refused" count="10" proto="tcp" ports="2000-2009"/>'
            "</extraports>"
            '<extraports state="filtered" count="2">'
            '<extrareasons reason="no-response" count="2" proto="tcp" ports="2010-2011"/>'
            "</extraports>",
            scaninfo=_tcp_scaninfo("12", "2000-2011"),
        )
        assert self._scan(xml) == []

    def test_zero_open_with_explicit_and_grouped_states_is_a_success(self):
        xml = _up_host_xml(
            '<port protocol="tcp" portid="18081">'
            '<state state="closed" reason="conn-refused" reason_ttl="0"/></port>'
            '<extraports state="filtered" count="2">'
            '<extrareasons reason="no-response" count="2" proto="tcp" ports="19001-19002"/>'
            "</extraports>",
            scaninfo=_tcp_scaninfo("3", "18081,19001-19002"),
        )
        assert self._scan(xml) == []

    def test_partial_extraports_table_is_not_a_success(self):
        # 101 ports planned, only 50 recorded.
        xml = _up_host_xml(
            '<extraports state="closed" count="50">'
            '<extrareasons reason="conn-refused" count="50" proto="tcp" ports="2000-2049"/>'
            "</extraports>",
            scaninfo=_tcp_scaninfo("101", "2000-2100"),
        )
        with pytest.raises(TcpScanFailed):
            self._scan(xml)

    def test_partial_explicit_entries_is_not_a_success(self):
        # 3 ports planned, only 2 recorded as explicit <port> entries.
        xml = _up_host_xml(
            '<port protocol="tcp" portid="22"><state state="closed" reason="conn-refused"/></port>'
            '<port protocol="tcp" portid="80"><state state="closed" reason="conn-refused"/></port>',
            scaninfo=_tcp_scaninfo("3", "22,80,443"),
        )
        with pytest.raises(TcpScanFailed):
            self._scan(xml)

    def test_open_port_from_a_partial_table_is_not_a_success(self):
        # The open port is real, but the planned port 3389 was never recorded:
        # the scan cannot be trusted, so no finding is returned.
        xml = _up_host_xml(
            '<port protocol="tcp" portid="445"><state state="open" reason="syn-ack"/>'
            '<service name="microsoft-ds" method="table"/></port>',
            scaninfo=_tcp_scaninfo("2", "445,3389"),
        )
        with pytest.raises(TcpScanFailed):
            self._scan(xml)

    def test_more_states_than_planned_ports_is_not_a_success(self):
        # 2 ports planned but 3 states recorded: the counts disagree.
        xml = _up_host_xml(
            '<port protocol="tcp" portid="22"><state state="open" reason="syn-ack"/></port>'
            '<port protocol="tcp" portid="80"><state state="closed" reason="conn-refused"/></port>'
            '<extraports state="closed" count="1">'
            '<extrareasons reason="conn-refused" count="1" proto="tcp" ports="443"/>'
            "</extraports>",
            scaninfo=_tcp_scaninfo("2", "22,80"),
        )
        with pytest.raises(TcpScanFailed):
            self._scan(xml)

    def test_conflicting_tcp_scaninfo_counts_is_not_a_success(self):
        xml = _up_host_xml(
            '<extraports state="closed" count="1">'
            '<extrareasons reason="conn-refused" count="1" proto="tcp" ports="23"/>'
            "</extraports>",
            scaninfo=_tcp_scaninfo("1", "23") + "\n  " + _tcp_scaninfo("2", "23,80"),
        )
        with pytest.raises(TcpScanFailed):
            self._scan(xml)

    @pytest.mark.parametrize(
        "scaninfo",
        [
            "",  # no scaninfo element at all
            '<scaninfo type="udp" protocol="udp" numservices="1" services="53"/>',  # no TCP scaninfo
            '<scaninfo type="connect" protocol="tcp" services="23"/>',  # numservices absent
            _tcp_scaninfo(""),
            _tcp_scaninfo("abc"),
            _tcp_scaninfo("0"),
            _tcp_scaninfo("-1"),
            _tcp_scaninfo("1.0"),
            _tcp_scaninfo(" 1"),
            _tcp_scaninfo("01"),
            _tcp_scaninfo("9" * 5000),
        ],
        ids=["no-scaninfo", "udp-only", "no-numservices", "empty", "text", "zero",
             "negative", "decimal", "padded", "leading-zero", "overflow"],
    )
    def test_missing_or_invalid_planned_port_count_is_not_a_success(self, scaninfo):
        xml = _up_host_xml(
            '<extraports state="closed" count="1">'
            '<extrareasons reason="conn-refused" count="1" proto="tcp" ports="23"/>'
            "</extraports>",
            scaninfo=scaninfo,
        )
        with pytest.raises(TcpScanFailed):
            self._scan(xml)

    @pytest.mark.parametrize("planned", ["65536", "999999999"], ids=["above-tcp-max", "nine-digits"])
    def test_planned_count_above_the_tcp_maximum_is_not_a_success(self, planned):
        # The table records exactly the declared number of states, so only the
        # TCP range rule can refuse it: no TCP scan plans more than 65535 ports.
        xml = _up_host_xml(
            f'<extraports state="closed" count="{planned}"/>',
            scaninfo=_tcp_scaninfo(planned, "1-65535"),
        )
        with pytest.raises(TcpScanFailed):
            self._scan(xml)

    # Real nmap 7.95 outputs (see the fixtures above).

    def test_real_nmap_zero_open_closed_range_is_a_success(self):
        assert self._scan(TCP_XML_REAL_CLOSED_RANGE) == []

    def test_real_nmap_open_and_closed_is_a_success(self):
        assert [f.target_port for f in self._scan(TCP_XML_REAL_OPEN_AND_CLOSED)] == [8080]

    def test_real_nmap_filtered_port_is_a_success(self):
        assert self._scan(TCP_XML_REAL_FILTERED_PORT) == []

    def test_real_nmap_overlapping_ranges_count_each_port_once(self):
        assert self._scan(TCP_XML_REAL_OVERLAPPING_RANGES) == []

    def test_real_nmap_host_timeout_without_port_table_is_not_a_success(self):
        with pytest.raises(TcpScanFailed):
            self._scan(TCP_XML_REAL_HOST_TIMEOUT_NO_PORTS)

    def test_host_flagged_timedout_by_nmap_is_not_a_success(self):
        # Variant of the real closed-range output with nmap's timedout flag:
        # a table with recorded states still cannot prove the host scan finished.
        xml = TCP_XML_REAL_CLOSED_RANGE.replace(
            'endtime="1791543719"><status',
            'endtime="1791543719" timedout="true"><status',
            1,
        )
        assert 'timedout="true"' in xml
        with pytest.raises(TcpScanFailed):
            self._scan(xml)


class TestTcpRunnerContracts:
    """Pipeline runner (strict=True) versus the historical runner used by Sentinel."""

    def _run(self, strict: bool, **mock_kwargs):
        from detect.tcp_scan import _run_nmap_tcp
        with patch("detect.tcp_scan.subprocess.run", **mock_kwargs):
            return _run_nmap_tcp("192.168.1.1", "normal", "1-1024", strict=strict)

    @staticmethod
    def _completed(code: int, stdout: str):
        return subprocess.CompletedProcess(args=["nmap"], returncode=code, stdout=stdout, stderr="")

    def test_strict_zero_exit_returns_xml(self):
        out = self._run(True, return_value=self._completed(0, TCP_XML_UP_NO_OPEN_PORTS))
        assert out == TCP_XML_UP_NO_OPEN_PORTS

    @pytest.mark.parametrize("code", [1, 2])
    def test_strict_non_zero_exit_is_rejected_even_with_xml(self, code):
        out = self._run(True, return_value=self._completed(code, TCP_XML_UP_NO_OPEN_PORTS))
        assert out is None

    def test_strict_non_zero_exit_makes_the_tcp_scan_fail(self):
        with patch("detect.tcp_scan.typer.confirm", return_value=True), \
             patch("detect.tcp_scan.subprocess.run",
                   return_value=self._completed(2, TCP_XML_UP_NO_OPEN_PORTS)):
            with pytest.raises(TcpScanFailed):
                tcp_scan("192.168.1.1", "session-test")

    @pytest.mark.parametrize("error", [
        FileNotFoundError("nmap"),
        PermissionError("denied"),
        subprocess.TimeoutExpired("nmap", 300),
        UnicodeDecodeError("utf-8", b"\xff", 0, 1, "invalid start byte"),
    ])
    def test_strict_known_errors_return_none(self, error):
        assert self._run(True, side_effect=error) is None

    def test_strict_unexpected_exception_propagates(self):
        with pytest.raises(RuntimeError, match="programming error"):
            self._run(True, side_effect=RuntimeError("programming error"))

    def test_non_sentinel_non_strict_exit_2_keeps_historical_output(self):
        # Callers outside Sentinel keep the non-strict contract. Sentinel and the
        # baseline no longer use it: see test_sentinel_baseline_wrapper_is_strict.
        out = self._run(False, return_value=self._completed(2, TCP_XML_UP_NO_OPEN_PORTS))
        assert out == TCP_XML_UP_NO_OPEN_PORTS

    def test_legacy_unexpected_exception_keeps_historical_none(self):
        assert self._run(False, side_effect=RuntimeError("bug")) is None

    def test_legacy_known_error_returns_none(self):
        assert self._run(False, side_effect=FileNotFoundError("nmap")) is None

    def test_sentinel_baseline_wrapper_is_strict(self):
        # Baseline (Sentinel) contract: exit 2 is a failed scan, never its partial output.
        from sentinel.baseline import _run_nmap_tcp as baseline_run
        with patch("detect.tcp_scan.subprocess.run",
                   return_value=self._completed(2, TCP_XML_UP_NO_OPEN_PORTS)):
            assert baseline_run("192.168.1.1", "normal", "1-1024") is None
        with patch("detect.tcp_scan.subprocess.run",
                   return_value=self._completed(0, TCP_XML_UP_NO_OPEN_PORTS)):
            assert baseline_run("192.168.1.1", "normal", "1-1024") == TCP_XML_UP_NO_OPEN_PORTS

    def test_sentinel_monitor_open_ports_keeps_legacy_contract(self):
        from sentinel.monitor import _get_host_tcp_observation
        with patch("detect.tcp_scan.subprocess.run", side_effect=RuntimeError("bug")):
            assert _get_host_tcp_observation("192.168.1.1").ports is None


class TestSkipHostDiscovery:
    """T23-B §9.9: ``_run_nmap_tcp(skip_host_discovery=True)`` inserts ``-Pn``."""

    @staticmethod
    def _command(**kwargs):
        from detect.tcp_scan import _run_nmap_tcp
        completed = subprocess.CompletedProcess(args=["nmap"], returncode=0, stdout=TCP_XML_UP_NO_OPEN_PORTS, stderr="")
        with patch("detect.tcp_scan.subprocess.run", return_value=completed) as run:
            _run_nmap_tcp("192.168.1.7", "normal", "22,80", **kwargs)
        return run.call_args[0][0]

    @staticmethod
    def _strict_command(**kwargs):
        from detect.tcp_scan import _run_nmap_tcp
        with patch("detect.tcp_scan._run_nmap_tcp_strict", return_value=None) as strict:
            _run_nmap_tcp("192.168.1.7", "normal", "22,80", **kwargs)
        return strict.call_args[0][0]

    def test_default_has_no_pn(self):
        assert "-Pn" not in self._command()

    def test_explicit_false_has_no_pn(self):
        assert "-Pn" not in self._command(skip_host_discovery=False)

    def test_true_inserts_pn_before_output_flags(self):
        cmd = self._command(skip_host_discovery=True)
        assert cmd.count("-Pn") == 1
        assert cmd.index("-Pn") < cmd.index("-oX")
        assert cmd[-1] == "192.168.1.7"

    def test_true_keeps_profile_flags_and_ports(self):
        from detect.tcp_scan import PROFILE_FLAGS
        cmd = self._command(skip_host_discovery=True)
        for flag in PROFILE_FLAGS["normal"]:
            assert flag in cmd
        assert cmd[cmd.index("-p") + 1] == "22,80"

    def test_strict_pipeline_receives_pn_when_requested(self):
        cmd = self._strict_command(strict=True, skip_host_discovery=True)
        assert "-Pn" in cmd and cmd.index("-Pn") < cmd.index("-oX")

    def test_strict_pipeline_without_request_has_no_pn(self):
        assert "-Pn" not in self._strict_command(strict=True)


def _nmap_xml(host_status="up", ports_xml="", scaninfo_ports="1-1024", numservices="1024"):
    """Build a minimal valid nmap XML string for testing."""
    return (
        f'<?xml version="1.0"?>\n'
        f'<nmaprun scanner="nmap" args="nmap -p {scaninfo_ports}">'
        f'<scaninfo type="syn" protocol="tcp" numservices="{numservices}" services="{scaninfo_ports}"/>'
        f'<host><status state="{host_status}"/>'
        f'<address addr="192.168.1.10" addrtype="ipv4"/>'
        f'<ports>{ports_xml}</ports>'
        f'</host>'
        f'<runstats><finished exit="success"/></runstats>'
        f'</nmaprun>'
    )

def _port_xml(portid, state, proto="tcp"):
    return f'<port protocol="{proto}" portid="{portid}"><state state="{state}"/></port>'

def _extraports_xml(state, count, extrareasons_ports=None):
    er = ''
    if extrareasons_ports:
        er = f'<extrareasons reason="no-responses" ports="{extrareasons_ports}"/>'
    return f'<extraports state="{state}" count="{count}">{er}</extraports>'

EXPECTED = frozenset(range(1, 1025))



class TestParseHostTcpStates:
    """TCP-01: _parse_host_tcp_states — rules P1-P7, P11-P12."""

    def test_all_explicit_open_closed_filtered(self):
        """P1: explicit <port> states: open -> OPEN, closed -> CLOSED, filtered -> FILTERED."""
        ports_xml = _port_xml(80, "open") + _port_xml(22, "closed") + _port_xml(443, "filtered")
        # Fill remaining with extraports
        remaining = EXPECTED - {80, 22, 443}
        xml = _nmap_xml(ports_xml=ports_xml + _extraports_xml("filtered", len(remaining)))
        root = ET.fromstring(xml)
        host = root.find("host")
        obs = _parse_host_tcp_states(host, EXPECTED)
        assert obs.status == "COMPLETE"
        assert obs.states[80] is PortState.OPEN
        assert obs.states[22] is PortState.CLOSED
        assert obs.states[443] is PortState.FILTERED

    def test_unknown_state_is_uncertain(self):
        """P2: state not in {open,closed,filtered} -> UNCERTAIN."""
        ports_xml = _port_xml(80, "open|filtered")
        remaining = EXPECTED - {80}
        xml = _nmap_xml(ports_xml=ports_xml + _extraports_xml("closed", len(remaining)))
        root = ET.fromstring(xml)
        host = root.find("host")
        obs = _parse_host_tcp_states(host, EXPECTED)
        assert obs.status == "COMPLETE"
        assert obs.states[80] is PortState.UNCERTAIN

    def test_extraports_with_extrareasons(self):
        """P3: <extrareasons ports="..."> carries the parent group state."""
        ports_xml = _port_xml(80, "open")
        remaining = EXPECTED - {80}
        # Split remaining (all except 80) as "filtered" via extrareasons
        er_ports = ",".join(str(p) for p in sorted(EXPECTED - {80}))
        xml = _nmap_xml(ports_xml=ports_xml + _extraports_xml("filtered", len(remaining), extrareasons_ports=er_ports))
        root = ET.fromstring(xml)
        host = root.find("host")
        obs = _parse_host_tcp_states(host, EXPECTED)
        assert obs.status == "COMPLETE"
        assert obs.states[80] is PortState.OPEN
        assert obs.states[22] is PortState.FILTERED

    def test_extraports_open_state_is_uncertain(self):
        """P4: <extraports state="open"> -> UNCERTAIN, never OPEN."""
        ports_xml = _port_xml(80, "open")
        remaining = EXPECTED - {80}
        xml = _nmap_xml(ports_xml=ports_xml + _extraports_xml("open", len(remaining)))
        root = ET.fromstring(xml)
        host = root.find("host")
        obs = _parse_host_tcp_states(host, EXPECTED)
        assert obs.status == "COMPLETE"
        assert obs.states[80] is PortState.OPEN
        assert obs.states[22] is PortState.UNCERTAIN  # not OPEN

    def test_single_extraports_group_matches_residual(self):
        """P5: one <extraports> without extrareasons, count matches residual."""
        ports_xml = _port_xml(80, "open")
        remaining = EXPECTED - {80}
        xml = _nmap_xml(ports_xml=ports_xml + _extraports_xml("closed", len(remaining)))
        root = ET.fromstring(xml)
        host = root.find("host")
        obs = _parse_host_tcp_states(host, EXPECTED)
        assert obs.status == "COMPLETE"
        assert obs.states[80] is PortState.OPEN
        assert obs.states[22] is PortState.CLOSED

    def test_multiple_groups_without_explicit_ports(self):
        """P6: multiple <extraports> groups without port lists -> residual UNCERTAIN."""
        ports_xml = _port_xml(80, "open")
        remaining = EXPECTED - {80}
        # Two groups: closed for 500, filtered for the rest
        half1 = len(remaining) // 2
        half2 = len(remaining) - half1
        xml = _nmap_xml(ports_xml=ports_xml + _extraports_xml("closed", half1) + _extraports_xml("filtered", half2))
        root = ET.fromstring(xml)
        host = root.find("host")
        obs = _parse_host_tcp_states(host, EXPECTED)
        # With P6, the remaining ports get UNCERTAIN
        assert obs.status == "COMPLETE"
        assert obs.states[80] is PortState.OPEN
        assert obs.states[22] is PortState.UNCERTAIN  # cannot attribute to a specific group

    def test_duplicate_port_is_incomplete(self):
        """P7: port listed twice -> INCOMPLETE."""
        ports_xml = _port_xml(80, "open") + _port_xml(80, "closed")
        xml = _nmap_xml(ports_xml=ports_xml + _extraports_xml("filtered", len(EXPECTED) - 2))
        root = ET.fromstring(xml)
        host = root.find("host")
        obs = _parse_host_tcp_states(host, EXPECTED)
        assert obs.status == "INCOMPLETE"

    def test_out_of_scope_port_is_incomplete(self):
        """P11: port outside expected scope -> INCOMPLETE."""
        ports_xml = _port_xml(9999, "open")
        xml = _nmap_xml(ports_xml=ports_xml + _extraports_xml("filtered", len(EXPECTED) - 1),
                        scaninfo_ports="1-1024,9999")
        # Use a wider expected set that includes 9999 but we test with expected=1-1024 only
        root = ET.fromstring(xml)
        host = root.find("host")
        obs = _parse_host_tcp_states(host, EXPECTED)
        assert obs.status == "INCOMPLETE"

    def test_missing_ports_is_incomplete(self):
        """P12: not all expected ports accounted for -> INCOMPLETE."""
        ports_xml = _port_xml(80, "open")
        # Only 100 ports in extraports, but 1023 remaining expected
        xml = _nmap_xml(ports_xml=ports_xml + _extraports_xml("filtered", 100))
        root = ET.fromstring(xml)
        host = root.find("host")
        obs = _parse_host_tcp_states(host, EXPECTED)
        assert obs.status == "INCOMPLETE"

    def test_no_ports_element_is_incomplete(self):
        """Missing <ports> element -> INCOMPLETE."""
        xml = _nmap_xml(ports_xml="")
        root = ET.fromstring(xml)
        host = root.find("host")
        obs = _parse_host_tcp_states(host, EXPECTED)
        assert obs.status == "INCOMPLETE"

    def test_open_ports_property(self):
        """open_ports returns sorted list of OPEN ports only."""
        ports_xml = _port_xml(443, "open") + _port_xml(80, "open") + _port_xml(22, "closed")
        remaining = EXPECTED - {443, 80, 22}
        xml = _nmap_xml(ports_xml=ports_xml + _extraports_xml("filtered", len(remaining)))
        root = ET.fromstring(xml)
        host = root.find("host")
        obs = _parse_host_tcp_states(host, EXPECTED)
        assert obs.open_ports == [80, 443]

    def test_ports_property_compat(self):
        """ports property: None for INCOMPLETE, [] for no open, list for open."""
        # INCOMPLETE
        inc = HostTcpObservation.incomplete()
        assert inc.ports is None
        # COMPLETE with no open
        ports_xml = _port_xml(22, "closed")
        remaining = EXPECTED - {22}
        xml = _nmap_xml(ports_xml=ports_xml + _extraports_xml("filtered", len(remaining)))
        root = ET.fromstring(xml)
        host = root.find("host")
        obs = _parse_host_tcp_states(host, EXPECTED)
        assert obs.ports == []
        # COMPLETE with open
        ports_xml2 = _port_xml(80, "open")
        xml2 = _nmap_xml(ports_xml=ports_xml2 + _extraports_xml("filtered", len(EXPECTED) - 1))
        root2 = ET.fromstring(xml2)
        host2 = root2.find("host")
        obs2 = _parse_host_tcp_states(host2, EXPECTED)
        assert obs2.ports == [80]


class TestParseSentinelOpenPortsCompat:
    """Verify parse_sentinel_open_ports backward compatibility with new parser."""

    def test_returns_open_ports_list(self):
        """parse_sentinel_open_ports returns sorted open ports for a valid scan."""
        ports_xml = _port_xml(80, "open") + _port_xml(443, "open")
        remaining = EXPECTED - {80, 443}
        xml = _nmap_xml(ports_xml=ports_xml + _extraports_xml("filtered", len(remaining)))
        result = parse_sentinel_open_ports(xml, "192.168.1.10", "1-1024")
        assert result == [80, 443]

    def test_returns_none_for_bad_xml(self):
        result = parse_sentinel_open_ports("not xml", "192.168.1.10", "1-1024")
        assert result is None

    def test_returns_empty_for_no_open(self):
        """A complete scan with no open ports returns [], not None."""
        ports_xml = _port_xml(22, "closed")
        remaining = EXPECTED - {22}
        xml = _nmap_xml(ports_xml=ports_xml + _extraports_xml("filtered", len(remaining)))
        result = parse_sentinel_open_ports(xml, "192.168.1.10", "1-1024")
        assert result == []


# ---------------------------------------------------------------------------
# A1 corrections — P7 intra-group, P11 count, IP address validation
# ---------------------------------------------------------------------------

class TestP7IntraGroupOverlap:
    """P7: overlapping <extrareasons> within the same <extraports> group → INCOMPLETE."""

    def test_two_extrareasons_share_a_port(self):
        """Two <extrareasons> elements that declare an overlapping port → INCOMPLETE."""
        ports_xml = _port_xml(80, "open")
        remaining = EXPECTED - {80}
        # Two extrareasons groups, both claiming port 22
        er1_ports = "22,23,24"
        er2_ports = "22,25,26"
        xml = _nmap_xml(ports_xml=ports_xml + _extraports_xml("filtered", len(remaining), extrareasons_ports=er1_ports))
        # Need a second extrareasons in the same group — build manually
        xml2 = (
            f'<?xml version="1.0"?>\n'
            f'<nmaprun><scaninfo type="syn" protocol="tcp" numservices="1024" services="1-1024"/>'
            f'<host><status state="up"/><address addr="192.168.1.10" addrtype="ipv4"/>'
            f'<ports>'
            f'<port protocol="tcp" portid="80"><state state="open"/></port>'
            f'<extraports state="filtered" count="{len(remaining)}">'
            f'<extrareasons reason="no-responses" ports="{er1_ports}"/>'
            f'<extrareasons reason="host-unreaches" ports="{er2_ports}"/>'
            f'</extraports>'
            f'</ports></host>'
            f'<runstats><finished exit="success"/></runstats></nmaprun>'
        )
        root = ET.fromstring(xml2)
        host = root.find("host")
        obs = _parse_host_tcp_states(host, EXPECTED)
        assert obs.status == "INCOMPLETE", "overlapping extrareasons must produce INCOMPLETE"


class TestP11CountValidation:
    """P11: validate that count attribute matches actual port set sizes."""

    def test_count_matches_explicit_ports(self):
        """count attribute matches the number of explicit ports in extrareasons."""
        ports_xml = _port_xml(80, "open")
        remaining = EXPECTED - {80}
        er_ports = ",".join(str(p) for p in sorted(remaining))
        xml = _nmap_xml(ports_xml=ports_xml + _extraports_xml("filtered", len(remaining), extrareasons_ports=er_ports))
        root = ET.fromstring(xml)
        host = root.find("host")
        obs = _parse_host_tcp_states(host, EXPECTED)
        assert obs.status == "COMPLETE"

    def test_count_mismatch_with_explicit_ports(self):
        """count attribute does not match explicit ports → INCOMPLETE."""
        ports_xml = _port_xml(80, "open")
        remaining = EXPECTED - {80}
        er_ports = ",".join(str(p) for p in sorted(remaining))
        # Set count to 5 but the extrareasons actually list 1023 ports
        xml = _nmap_xml(ports_xml=ports_xml + _extraports_xml("filtered", 5, extrareasons_ports=er_ports))
        root = ET.fromstring(xml)
        host = root.find("host")
        obs = _parse_host_tcp_states(host, EXPECTED)
        assert obs.status == "INCOMPLETE", "count mismatch must produce INCOMPLETE"

    def test_parent_count_incorrect_single_group(self):
        """Single group without explicit ports: count must match residual."""
        ports_xml = _port_xml(80, "open")
        remaining = EXPECTED - {80}
        # Set wrong count
        xml = _nmap_xml(ports_xml=ports_xml + _extraports_xml("filtered", len(remaining) + 5))
        root = ET.fromstring(xml)
        host = root.find("host")
        obs = _parse_host_tcp_states(host, EXPECTED)
        assert obs.status == "INCOMPLETE"


class TestIPAddressValidation:
    """Correction 1: parse_sentinel_open_ports must verify host IP matches target."""

    def test_correct_address_returns_ports(self):
        """XML with matching address → returns open ports."""
        ports_xml = _port_xml(80, "open")
        remaining = EXPECTED - {80}
        xml = _nmap_xml(ports_xml=ports_xml + _extraports_xml("filtered", len(remaining)))
        result = parse_sentinel_open_ports(xml, "192.168.1.10", "1-1024")
        assert result == [80]

    def test_different_address_returns_none(self):
        """XML with a different IP address → None."""
        ports_xml = _port_xml(80, "open")
        remaining = EXPECTED - {80}
        xml = (
            f'<?xml version="1.0"?>\n'
            f'<nmaprun><scaninfo type="syn" protocol="tcp" numservices="1024" services="1-1024"/>'
            f'<host><status state="up"/><address addr="10.0.0.99" addrtype="ipv4"/>'
            f'<ports>{ports_xml}{_extraports_xml("filtered", len(remaining))}</ports></host>'
            f'<runstats><finished exit="success"/></runstats></nmaprun>'
        )
        result = parse_sentinel_open_ports(xml, "192.168.1.10", "1-1024")
        assert result is None, "different address must return None"

    def test_missing_address_returns_none(self):
        """XML with no IPv4 address element → None."""
        ports_xml = _port_xml(80, "open")
        remaining = EXPECTED - {80}
        xml = (
            f'<?xml version="1.0"?>\n'
            f'<nmaprun><scaninfo type="syn" protocol="tcp" numservices="1024" services="1-1024"/>'
            f'<host><status state="up"/>'
            f'<ports>{ports_xml}{_extraports_xml("filtered", len(remaining))}</ports></host>'
            f'<runstats><finished exit="success"/></runstats></nmaprun>'
        )
        result = parse_sentinel_open_ports(xml, "192.168.1.10", "1-1024")
        assert result is None, "missing address must return None"


# ---------------------------------------------------------------------------
# CLI-UX-01 — product wording for confirmation, cancellation, results
# ---------------------------------------------------------------------------

class TestTcpScanUserMessages:
    def test_prompt_uses_product_label_without_module_name(self):
        with patch("detect.tcp_scan.typer.confirm", return_value=True) as confirm, \
             patch("detect.tcp_scan._run_nmap_tcp", return_value=TCP_XML_UP_NO_OPEN_PORTS):
            tcp_scan("192.168.1.1", "session-test", auto_confirm=False)
        prompt = confirm.call_args.args[0]
        assert prompt.startswith("[Analyse TCP] Analyser les ports TCP ")
        assert prompt.endswith("sur 192.168.1.1 (profil : normal)?")
        assert "tcp_scan" not in prompt

    def test_no_response_message_is_french_without_tool_name(self):
        with patch("detect.tcp_scan.typer.confirm", return_value=True), \
             patch("detect.tcp_scan._run_nmap_tcp", return_value=None), \
             patch("detect.tcp_scan.display") as display_mock:
            with pytest.raises(TcpScanFailed):
                tcp_scan("192.168.1.1", "session-test")
        messages = [str(call.args[0]) for call in display_mock.call_args_list]
        assert any("Aucune réponse de l'analyse TCP sur 192.168.1.1." in m for m in messages)
        assert not any("No response from nmap" in m for m in messages)

    @pytest.mark.parametrize("xml", [TCP_XML_DOWN_REPORTED, TCP_XML_DOWN_UNREPORTED])
    def test_host_down_message_is_french_without_tool_name(self, xml):
        with patch("detect.tcp_scan.typer.confirm", return_value=True), \
             patch("detect.tcp_scan._run_nmap_tcp", return_value=xml), \
             patch("detect.tcp_scan.display") as display_mock:
            with pytest.raises(TcpScanFailed):
                tcp_scan("192.168.1.1", "session-test")
        messages = [str(call.args[0]) for call in display_mock.call_args_list]
        assert any(
            "Hôte 192.168.1.1 hors ligne ou non rapporté par l'analyse." in m
            for m in messages
        )
        assert not any("was not reported by nmap" in m for m in messages)

    def test_with_context_prompt_and_cancel_are_french(self):
        with patch("detect.tcp_scan.typer.confirm", return_value=False) as confirm, \
             patch("detect.tcp_scan.display") as display_mock:
            with pytest.raises(TcpScanCancelled):
                tcp_scan_with_context(
                    "192.168.1.1", "session-test", "normal", "1-1024",
                    context_id="ctx-1", auto_confirm=False,
                )
        prompt = confirm.call_args.args[0]
        assert prompt == (
            "[Analyse TCP] Scanner les ports TCP 1-1024 sur 192.168.1.1 (profil : normal)?"
        )
        messages = [str(call.args[0]) for call in display_mock.call_args_list]
        assert any("Analyse TCP annulée." in m for m in messages)
        assert not any("TCP scan cancelled" in m for m in messages)

    def test_nmap_missing_diagnostic_keeps_tool_name(self):
        with patch("detect.tcp_scan.run_process", side_effect=FileNotFoundError("nmap")), \
             patch("detect.tcp_scan.display") as display_mock:
            assert _run_nmap_tcp("192.168.1.1", "normal", "1-1024") is None
        messages = [str(call.args[0]) for call in display_mock.call_args_list]
        assert any("nmap not found" in m for m in messages)

    def test_nmap_timeout_diagnostic_keeps_tool_name(self):
        with patch(
            "detect.tcp_scan.run_process",
            side_effect=subprocess.TimeoutExpired("nmap", 300),
        ), patch("detect.tcp_scan.display") as display_mock:
            assert _run_nmap_tcp("192.168.1.1", "normal", "1-1024") is None
        messages = [str(call.args[0]) for call in display_mock.call_args_list]
        assert any("nmap TCP scan timed out" in m for m in messages)


# ---------------------------------------------------------------------------
# NETLAB-SCAN-MODES-IMPL-01 — optional service detection (T01/T02/T03)
# ---------------------------------------------------------------------------
class TestScanModesProfileFlags:
    """T01/T02: the standard scan no longer carries -sV (D-SCAN-MODES-01)."""

    def test_scan_no_sv_in_profile_flags(self):
        assert all("-sV" not in flags for flags in PROFILE_FLAGS.values())

    def test_scan_no_version_intensity_in_profile_flags(self):
        assert all("--version-intensity" not in flags for flags in PROFILE_FLAGS.values())

    def test_timing_and_technique_flags_preserved(self):
        assert "-T3" in PROFILE_FLAGS["normal"]
        assert "-sS" in PROFILE_FLAGS["stealth"] and "-T2" in PROFILE_FLAGS["stealth"]
        assert "-T4" in PROFILE_FLAGS["aggressive"]

    def test_service_detection_flags_define_every_profile(self):
        from detect.tcp_scan import SERVICE_DETECTION_FLAGS
        assert set(SERVICE_DETECTION_FLAGS) == set(PROFILE_FLAGS)
        for flags in SERVICE_DETECTION_FLAGS.values():
            assert "-sV" in flags
            assert "--version-intensity" in flags

    def test_service_detection_intensity_follows_profile(self):
        from detect.tcp_scan import SERVICE_DETECTION_FLAGS
        assert SERVICE_DETECTION_FLAGS["normal"][2] == "5"
        assert SERVICE_DETECTION_FLAGS["stealth"][2] == "3"
        assert SERVICE_DETECTION_FLAGS["aggressive"][2] == "7"

    def test_tcp_command_without_service_detection_has_no_sv(self):
        from detect.tcp_scan import _tcp_command
        cmd = _tcp_command("192.168.1.1", "normal", "445")
        assert "-sV" not in cmd
        assert "--version-intensity" not in cmd
        assert "-T3" in cmd

    def test_tcp_command_with_service_detection_appends_sv(self):
        from detect.tcp_scan import SERVICE_DETECTION_FLAGS, _tcp_command
        cmd = _tcp_command(
            "192.168.1.1", "normal", "445",
            extra_flags=SERVICE_DETECTION_FLAGS["normal"],
        )
        assert "-sV" in cmd
        assert "--version-intensity" in cmd
        assert "-T3" in cmd


class TestRunNmapSvcPolicy:
    """T03: _run_nmap_svc tolerates a non-zero exit with usable stdout."""

    @staticmethod
    def _result(returncode, stdout):
        result = MagicMock()
        result.returncode = returncode
        result.stdout = stdout
        result.stderr = "boom"
        return result

    def test_exit_one_with_stdout_returns_stdout(self):
        from detect.tcp_scan import _run_nmap_svc
        with patch("detect.tcp_scan.run_process",
                   return_value=self._result(1, TCP_XML_ONE_OPEN)):
            assert _run_nmap_svc(["nmap"]) == TCP_XML_ONE_OPEN

    def test_nonzero_exit_with_stdout_returns_stdout(self):
        from detect.tcp_scan import _run_nmap_svc
        with patch("detect.tcp_scan.run_process",
                   return_value=self._result(2, TCP_XML_ONE_OPEN)):
            assert _run_nmap_svc(["nmap"]) == TCP_XML_ONE_OPEN

    def test_exit_zero_with_stdout_returns_stdout(self):
        from detect.tcp_scan import _run_nmap_svc
        with patch("detect.tcp_scan.run_process",
                   return_value=self._result(0, TCP_XML_ONE_OPEN)):
            assert _run_nmap_svc(["nmap"]) == TCP_XML_ONE_OPEN

    def test_empty_stdout_returns_none_even_with_exit_zero(self):
        from detect.tcp_scan import _run_nmap_svc
        with patch("detect.tcp_scan.run_process",
                   return_value=self._result(0, "   ")):
            assert _run_nmap_svc(["nmap"]) is None

    def test_nmap_missing_returns_none(self):
        from detect.tcp_scan import _run_nmap_svc
        with patch("detect.tcp_scan.run_process", side_effect=FileNotFoundError):
            assert _run_nmap_svc(["nmap"]) is None

    def test_timeout_returns_none(self):
        from detect.tcp_scan import _run_nmap_svc
        with patch("detect.tcp_scan.run_process",
                   side_effect=subprocess.TimeoutExpired("nmap", 300)):
            assert _run_nmap_svc(["nmap"]) is None


class TestRunServiceDetectionPass:
    """T03: targeted -sV pass restricted to already-known open ports."""

    @staticmethod
    def _run_pass(open_ports, profile="normal", run_side_effect=None, run_return=None):
        from detect.tcp_scan import run_service_detection_pass
        captured_cmd = []

        def fake_build(cmd, **kwargs):
            captured_cmd.extend(cmd)
            return cmd

        if run_return is None and run_side_effect is None:
            run_return = MagicMock()
            run_return.returncode = 0
            run_return.stdout = TCP_XML_ONE_OPEN
            run_return.stderr = ""
        run_kwargs = {}
        if run_side_effect is not None:
            run_kwargs["side_effect"] = run_side_effect
        else:
            run_kwargs["return_value"] = run_return
        with patch("detect.tcp_scan.build_nmap_command", side_effect=fake_build), \
             patch("detect.tcp_scan.run_process", **run_kwargs):
            findings = run_service_detection_pass(
                "192.168.1.1", "session-svc",
                open_ports=open_ports, profile=profile, auto_confirm=True,
            )
        return findings, captured_cmd

    def test_empty_open_ports_returns_empty_list_without_nmap(self):
        with patch("detect.tcp_scan.run_process") as mock_run:
            from detect.tcp_scan import run_service_detection_pass
            assert run_service_detection_pass(
                "192.168.1.1", "session-svc", open_ports=[], auto_confirm=True,
            ) == []
        mock_run.assert_not_called()

    def test_command_targets_only_sorted_open_ports(self):
        _, cmd = self._run_pass([443, 80, 22])
        assert "-sV" in cmd and "--version-intensity" in cmd
        assert cmd[cmd.index("-p") + 1] == "22,80,443"
        assert cmd[-1] == "192.168.1.1"

    def test_unknown_profile_falls_back_to_normal_intensity(self):
        _, cmd = self._run_pass([22], profile="turbo")
        assert cmd[cmd.index("--version-intensity") + 1] == "5"

    def test_successful_pass_returns_findings(self):
        result = MagicMock()
        result.returncode = 0
        result.stdout = TCP_XML_ONE_OPEN
        result.stderr = ""
        findings, _ = self._run_pass([445], run_return=result)
        assert findings and all(isinstance(f, Finding) for f in findings)

    def test_partial_xml_from_exit_one_is_parsed(self):
        result = MagicMock()
        result.returncode = 1
        result.stdout = TCP_XML_ONE_OPEN
        result.stderr = "some probes failed"
        findings, _ = self._run_pass([445], run_return=result)
        assert findings and all(isinstance(f, Finding) for f in findings)

    def test_no_output_raises_tcp_scan_failed(self):
        result = MagicMock()
        result.returncode = 0
        result.stdout = ""
        result.stderr = ""
        from detect.tcp_scan import TcpScanFailed
        with pytest.raises(TcpScanFailed):
            self._run_pass([445], run_return=result)

    def test_nmap_missing_raises_tcp_scan_failed(self):
        from detect.tcp_scan import TcpScanFailed
        with pytest.raises(TcpScanFailed):
            self._run_pass([445], run_side_effect=FileNotFoundError)

    def test_timeout_raises_tcp_scan_failed(self):
        from detect.tcp_scan import TcpScanFailed
        with pytest.raises(TcpScanFailed):
            self._run_pass(
                [445],
                run_side_effect=subprocess.TimeoutExpired("nmap", 300),
            )
