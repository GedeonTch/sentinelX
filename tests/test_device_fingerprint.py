"""
tests/test_device_fingerprint.py — Unit tests for 01_recon/device_fingerprint.py

Strategy:
- ZERO real network calls — nmap subprocess is always mocked
- All tests use fixed XML strings that replicate real nmap output
- Tests cover: parser, confidence rules, MAC/hostname extraction,
  OS detection, empty output, malformed XML, no active hosts

No lab test here — lab validation (real scan on authorized VM) is
a separate manual step required before marking the ticket DONE.
"""

import subprocess
import pytest
from unittest.mock import patch, MagicMock

import recon.device_fingerprint as device_fingerprint

from core.finding import (
    Finding,
    Category,
    Severity,
    Confidence,
    Exposure,
    FindingStatus,
)
from recon.device_fingerprint import (
    _parse_active_hosts,
    _parse_host,
    _extract_mac_hostname,
    _detect_os,
    _has_os_match,
    _run_nmap_os,
    DiscoveryCancelled,
    DiscoveryFailed,
    FingerprintFindings,
    confirm_discovery,
    discovery_with_context,
    fingerprint,
)


# ---------------------------------------------------------------------------
# Fixed XML fixtures — real nmap output format
# ---------------------------------------------------------------------------

PING_XML_ONE_HOST = """<?xml version="1.0" encoding="UTF-8"?>
<nmaprun>
  <host>
    <status state="up" reason="echo-reply"/>
    <address addr="192.168.1.10" addrtype="ipv4"/>
    <address addr="aa:bb:cc:dd:ee:ff" addrtype="mac" vendor="AcmeCorp"/>
    <hostnames>
      <hostname name="lab-server.local" type="PTR"/>
    </hostnames>
  </host>
</nmaprun>"""

PING_XML_TWO_HOSTS = """<?xml version="1.0" encoding="UTF-8"?>
<nmaprun>
  <host>
    <status state="up" reason="echo-reply"/>
    <address addr="192.168.1.10" addrtype="ipv4"/>
  </host>
  <host>
    <status state="up" reason="echo-reply"/>
    <address addr="192.168.1.20" addrtype="ipv4"/>
  </host>
</nmaprun>"""

PING_XML_HOST_DOWN = """<?xml version="1.0" encoding="UTF-8"?>
<nmaprun>
  <host>
    <status state="down" reason="no-response"/>
    <address addr="192.168.1.99" addrtype="ipv4"/>
  </host>
</nmaprun>"""

PING_XML_EMPTY = """<?xml version="1.0" encoding="UTF-8"?>
<nmaprun>
</nmaprun>"""

OS_XML_HIGH_ACCURACY = """<?xml version="1.0" encoding="UTF-8"?>
<nmaprun>
  <host>
    <status state="up"/>
    <address addr="192.168.1.10" addrtype="ipv4"/>
    <os>
      <osmatch name="Linux 4.15" accuracy="96"/>
      <osmatch name="Linux 4.4" accuracy="88"/>
    </os>
  </host>
</nmaprun>"""

OS_XML_LOW_ACCURACY = """<?xml version="1.0" encoding="UTF-8"?>
<nmaprun>
  <host>
    <status state="up"/>
    <address addr="192.168.1.10" addrtype="ipv4"/>
    <os>
      <osmatch name="Linux 2.6.x" accuracy="70"/>
    </os>
  </host>
</nmaprun>"""

OS_XML_NO_MATCH = """<?xml version="1.0" encoding="UTF-8"?>
<nmaprun>
  <host>
    <status state="up"/>
    <address addr="192.168.1.10" addrtype="ipv4"/>
    <os>
    </os>
  </host>
</nmaprun>"""

MALFORMED_XML = "this is not xml <<<<"


# ---------------------------------------------------------------------------
# _parse_active_hosts
# ---------------------------------------------------------------------------

class TestParseActiveHosts:
    def test_one_active_host(self):
        result = _parse_active_hosts(PING_XML_ONE_HOST)
        assert result == ["192.168.1.10"]

    def test_two_active_hosts(self):
        result = _parse_active_hosts(PING_XML_TWO_HOSTS)
        assert "192.168.1.10" in result
        assert "192.168.1.20" in result
        assert len(result) == 2

    def test_host_down_not_included(self):
        result = _parse_active_hosts(PING_XML_HOST_DOWN)
        assert result == []

    def test_empty_xml_returns_empty_list(self):
        result = _parse_active_hosts(PING_XML_EMPTY)
        assert result == []

    def test_malformed_xml_raises_discovery_failed(self):
        with pytest.raises(DiscoveryFailed):
            _parse_active_hosts(MALFORMED_XML)


# ---------------------------------------------------------------------------
# _extract_mac_hostname
# ---------------------------------------------------------------------------

class TestExtractMacHostname:
    def test_extracts_mac_and_hostname(self):
        mac, hostname = _extract_mac_hostname("192.168.1.10", PING_XML_ONE_HOST)
        assert mac == "aa:bb:cc:dd:ee:ff"
        assert hostname == "lab-server.local"

    def test_ip_not_in_xml_returns_empty(self):
        mac, hostname = _extract_mac_hostname("10.0.0.1", PING_XML_ONE_HOST)
        assert mac == ""
        assert hostname == ""

    def test_no_mac_returns_empty_string(self):
        mac, hostname = _extract_mac_hostname("192.168.1.10", PING_XML_TWO_HOSTS)
        assert mac == ""

    def test_malformed_xml_returns_empty(self):
        mac, hostname = _extract_mac_hostname("192.168.1.10", MALFORMED_XML)
        assert mac == ""
        assert hostname == ""


# ---------------------------------------------------------------------------
# Privilege-aware OS detection
# ---------------------------------------------------------------------------

class TestOsPrivilegeHandling:
    def test_os_command_uses_targeted_sudo_on_linux_non_root(self, monkeypatch):
        from core import nmap_privileges

        monkeypatch.setattr(nmap_privileges, "is_linux", lambda: True)
        monkeypatch.setattr(nmap_privileges, "effective_uid", lambda: 1000)
        monkeypatch.setattr(
            nmap_privileges.shutil, "which",
            lambda name: "/usr/bin/sudo" if name == "sudo" else None,
        )

        completed = subprocess.CompletedProcess(
            args=["nmap"], returncode=0, stdout=OS_XML_HIGH_ACCURACY, stderr=""
        )
        with patch("recon.device_fingerprint.subprocess.run", return_value=completed) as run:
            assert _run_nmap_os("192.0.2.10") == OS_XML_HIGH_ACCURACY
        command = run.call_args.args[0]
        assert command[0].endswith("sudo")
        assert command[1] == "nmap"
        assert "-O" in command

    def test_os_nonzero_exit_is_unavailable(self):
        completed = subprocess.CompletedProcess(
            args=["nmap"], returncode=1, stdout="<nmaprun/>",
            stderr="TCP/IP fingerprinting requires root privileges"
        )
        with patch("recon.device_fingerprint.subprocess.run", return_value=completed):
            assert _run_nmap_os("192.0.2.10") is None

    def test_valid_xml_without_os_match_is_not_successful_fingerprint(self):
        assert _has_os_match(OS_XML_NO_MATCH) is False
        assert _has_os_match(OS_XML_HIGH_ACCURACY) is True


# ---------------------------------------------------------------------------
# _detect_os
# ---------------------------------------------------------------------------

class TestDetectOs:
    def test_high_accuracy_returns_probable(self):
        os_name, confidence = _detect_os(OS_XML_HIGH_ACCURACY)
        assert os_name == "Linux 4.15"
        assert confidence == Confidence.PROBABLE

    def test_low_accuracy_returns_possible(self):
        os_name, confidence = _detect_os(OS_XML_LOW_ACCURACY)
        assert os_name == "Linux 2.6.x"
        assert confidence == Confidence.POSSIBLE

    def test_no_os_match_returns_empty_confirmed(self):
        """No OS match → empty string + CONFIRMED (absence of info is not uncertain)."""
        os_name, confidence = _detect_os(OS_XML_NO_MATCH)
        assert os_name == ""
        assert confidence == Confidence.CONFIRMED

    def test_malformed_xml_returns_empty_confirmed(self):
        os_name, confidence = _detect_os(MALFORMED_XML)
        assert os_name == ""
        assert confidence == Confidence.CONFIRMED

    def test_picks_best_accuracy_among_multiple_matches(self):
        """Must pick the osmatch with the highest accuracy."""
        os_name, confidence = _detect_os(OS_XML_HIGH_ACCURACY)
        # accuracy=96 > accuracy=88 → Linux 4.15 wins
        assert os_name == "Linux 4.15"

    def test_accuracy_exactly_85_is_probable(self):
        xml = """<nmaprun><host><os>
            <osmatch name="Windows 10" accuracy="85"/>
        </os></host></nmaprun>"""
        os_name, confidence = _detect_os(xml)
        assert confidence == Confidence.PROBABLE

    def test_accuracy_84_is_possible(self):
        xml = """<nmaprun><host><os>
            <osmatch name="Windows 7" accuracy="84"/>
        </os></host></nmaprun>"""
        os_name, confidence = _detect_os(xml)
        assert confidence == Confidence.POSSIBLE


# ---------------------------------------------------------------------------
# _parse_host — Finding construction
# ---------------------------------------------------------------------------

class TestParseHost:
    def test_returns_one_finding_per_host(self):
        findings = _parse_host(
            ip="192.168.1.10",
            ping_xml=PING_XML_ONE_HOST,
            os_xml=OS_XML_HIGH_ACCURACY,
            session_id="session-test",
        )
        assert len(findings) == 1

    def test_finding_has_correct_ip(self):
        findings = _parse_host("192.168.1.10", PING_XML_ONE_HOST, None, "session-test")
        assert findings[0].target_ip == "192.168.1.10"

    def test_finding_session_id_set(self):
        findings = _parse_host("192.168.1.10", PING_XML_ONE_HOST, None, "session-abc")
        assert findings[0].session_id == "session-abc"

    def test_finding_module_is_device_fingerprint(self):
        findings = _parse_host("192.168.1.10", PING_XML_ONE_HOST, None, "session-test")
        assert findings[0].module == "device_fingerprint"

    def test_finding_category_is_network(self):
        findings = _parse_host("192.168.1.10", PING_XML_ONE_HOST, None, "session-test")
        assert findings[0].category == Category.NETWORK

    def test_finding_severity_is_info(self):
        """Host discovery is INFO — it is not a vulnerability."""
        findings = _parse_host("192.168.1.10", PING_XML_ONE_HOST, None, "session-test")
        assert findings[0].severity == Severity.INFO

    def test_finding_confidence_confirmed_when_no_os(self):
        """Host is up (ping responded) → CONFIRMED, regardless of OS detection."""
        findings = _parse_host("192.168.1.10", PING_XML_ONE_HOST, None, "session-test")
        assert findings[0].confidence == Confidence.CONFIRMED

    def test_os_confidence_is_exposed_without_overwriting_host_confidence(self):
        """D-4/OS-1: host presence stays CONFIRMED; OS certainty is separate."""
        findings = _parse_host(
            "192.168.1.10", PING_XML_ONE_HOST, OS_XML_HIGH_ACCURACY, "session-test"
        )
        assert findings[0].confidence == Confidence.CONFIRMED
        assert "[os-confidence]" in findings[0].evidence.raw
        assert "probable" in findings[0].evidence.raw

    def test_low_accuracy_os_confidence_is_reported_as_possible(self):
        findings = _parse_host(
            "192.168.1.10", PING_XML_ONE_HOST, OS_XML_LOW_ACCURACY, "session-test"
        )
        assert findings[0].confidence == Confidence.CONFIRMED
        assert "possible" in findings[0].evidence.raw

    def test_no_os_match_does_not_claim_an_os_confidence(self):
        findings = _parse_host(
            "192.168.1.10", PING_XML_ONE_HOST, OS_XML_NO_MATCH, "session-test"
        )
        assert "[os-confidence]" not in findings[0].evidence.raw

    def test_finding_evidence_raw_not_empty(self):
        findings = _parse_host("192.168.1.10", PING_XML_ONE_HOST, None, "session-test")
        assert findings[0].evidence.raw != ""

    def test_finding_evidence_command_contains_nmap(self):
        findings = _parse_host("192.168.1.10", PING_XML_ONE_HOST, None, "session-test")
        assert "nmap" in findings[0].evidence.command

    def test_finding_risk_score_is_none(self):
        """risk_score must always be None — never set by a scanner."""
        findings = _parse_host("192.168.1.10", PING_XML_ONE_HOST, None, "session-test")
        assert findings[0].risk_score is None

    def test_finding_explanation_is_none(self):
        """explanation is always None here — set by knowledge base in #015."""
        findings = _parse_host("192.168.1.10", PING_XML_ONE_HOST, None, "session-test")
        assert findings[0].explanation is None

    def test_finding_os_stored_in_service_version(self):
        findings = _parse_host(
            "192.168.1.10",
            PING_XML_ONE_HOST,
            OS_XML_HIGH_ACCURACY,
            "session-test",
        )
        assert findings[0].service_version == "Linux 4.15"

    def test_finding_status_is_open(self):
        findings = _parse_host("192.168.1.10", PING_XML_ONE_HOST, None, "session-test")
        assert findings[0].status == FindingStatus.OPEN


# ---------------------------------------------------------------------------
# fingerprint() — integration (nmap mocked)
# ---------------------------------------------------------------------------

class TestConfirmDiscovery:
    def test_prompt_is_discovery_scoped(self):
        with patch("recon.device_fingerprint.typer.confirm", return_value=True) as confirm:
            assert confirm_discovery("192.168.1.0/24") is True
        confirm.assert_called_once_with(
            "[Découverte] Démarrer la découverte d'hôtes sur 192.168.1.0/24?"
        )
        assert "[device_fingerprint]" not in confirm.call_args.args[0]

    def test_refusal_returns_false(self):
        with patch("recon.device_fingerprint.typer.confirm", return_value=False):
            assert confirm_discovery("192.168.1.0/24") is False


class TestFingerprint:
    def test_cancelled_by_user_raises_discovery_cancelled(self):
        with patch("recon.device_fingerprint.typer.confirm", return_value=False):
            with pytest.raises(DiscoveryCancelled):
                fingerprint("192.168.1.0/24", "session-test")

    def test_nmap_not_found_raises_discovery_failed(self):
        with patch("recon.device_fingerprint.typer.confirm", return_value=True), \
             patch("recon.device_fingerprint._run_nmap", return_value=None):
            with pytest.raises(DiscoveryFailed):
                fingerprint("192.168.1.0/24", "session-test")

    def test_no_active_hosts_returns_empty(self):
        with patch("recon.device_fingerprint.typer.confirm", return_value=True), \
             patch("recon.device_fingerprint._run_nmap_ping", return_value=PING_XML_EMPTY), \
             patch("recon.device_fingerprint._run_nmap_os", return_value=None):
            result = fingerprint("192.168.1.0/24", "session-test")
        assert result == []

    def test_malformed_ping_xml_raises_discovery_failed(self):
        with patch("recon.device_fingerprint.typer.confirm", return_value=True), \
             patch("recon.device_fingerprint._run_nmap_ping", return_value=MALFORMED_XML):
            with pytest.raises(DiscoveryFailed):
                fingerprint("192.168.1.0/24", "session-test")

    def test_one_active_host_returns_one_finding(self):
        with patch("recon.device_fingerprint.typer.confirm", return_value=True), \
             patch("recon.device_fingerprint._run_nmap_ping", return_value=PING_XML_ONE_HOST):
            result = fingerprint("192.168.1.10", "session-test")
        assert len(result) == 1
        assert isinstance(result[0], Finding)
        assert result[0].service_version == ""

    def test_fingerprint_never_runs_os_detection_and_keeps_host_without_os(self):
        os_mock = MagicMock(side_effect=AssertionError("DISCOVER must not run -O"))
        with patch("recon.device_fingerprint.typer.confirm", return_value=True), \
             patch("recon.device_fingerprint._run_nmap_ping", return_value=PING_XML_ONE_HOST), \
             patch("recon.device_fingerprint._run_nmap_os", os_mock):
            result = fingerprint("192.168.1.10", "session-test")
        os_mock.assert_not_called()
        assert len(result) == 1
        assert result[0].service_version == ""

    def test_two_active_hosts_returns_two_findings(self):
        with patch("recon.device_fingerprint.typer.confirm", return_value=True), \
             patch("recon.device_fingerprint._run_nmap_ping", return_value=PING_XML_TWO_HOSTS):
            result = fingerprint("192.168.1.0/24", "session-test")
        assert len(result) == 2

    def test_hosts_are_kept_without_os_failure_attribute(self):
        with patch("recon.device_fingerprint.typer.confirm", return_value=True), \
             patch("recon.device_fingerprint._run_nmap_ping", return_value=PING_XML_TWO_HOSTS):
            result = fingerprint("192.168.1.0/24", "session-test")
        assert isinstance(result, FingerprintFindings)
        assert isinstance(result, list)
        assert len(result) == 2
        assert all(f.service_version == "" for f in result)
        assert not hasattr(result, "os_detection_failures")

    def test_fingerprint_does_not_report_os_status(self):
        with patch("recon.device_fingerprint.typer.confirm", return_value=True), \
             patch("recon.device_fingerprint._run_nmap_ping", return_value=PING_XML_ONE_HOST):
            result = fingerprint("192.168.1.10", "session-test")
        assert not hasattr(result, "os_detection_failures")

    def test_all_findings_have_session_id(self):
        with patch("recon.device_fingerprint.typer.confirm", return_value=True), \
             patch("recon.device_fingerprint._run_nmap_ping", return_value=PING_XML_TWO_HOSTS):
            result = fingerprint("192.168.1.0/24", "session-xyz")
        assert all(f.session_id == "session-xyz" for f in result)

    def test_all_findings_have_non_empty_evidence(self):
        with patch("recon.device_fingerprint.typer.confirm", return_value=True), \
             patch("recon.device_fingerprint._run_nmap_ping", return_value=PING_XML_ONE_HOST):
            result = fingerprint("192.168.1.10", "session-test")
        assert all(f.evidence.raw != "" for f in result)

    def test_all_findings_risk_score_is_none(self):
        """Invariant: no scanner sets risk_score."""
        with patch("recon.device_fingerprint.typer.confirm", return_value=True), \
             patch("recon.device_fingerprint._run_nmap_ping", return_value=PING_XML_ONE_HOST):
            result = fingerprint("192.168.1.10", "session-test")
        assert all(f.risk_score is None for f in result)


# ---------------------------------------------------------------------------
# Operational messages — the wording actually sent to the display path
# ---------------------------------------------------------------------------

def _displayed_messages(display_mock):
    return [str(call.args[0]) if call.args else "" for call in display_mock.call_args_list]


def _capture_progress(monkeypatch):
    """Record the real Progress configuration and task labels.

    The module builds Progress() with transient=True; forcing a terminal
    renderer would make the labels depend on the Rich version. Recording the
    columns and task description checks the contract directly.
    """
    calls = []

    class FakeProgress:
        def __init__(self, *columns, **kwargs):
            self.columns = columns
            self.kwargs = kwargs
            self.descriptions = []
            calls.append(self)

        def __enter__(self):
            return self

        def __exit__(self, *exc_info):
            return False

        def add_task(self, description, total=None):
            self.descriptions.append(description)
            return len(self.descriptions) - 1

        def refresh(self):
            pass

    monkeypatch.setattr(device_fingerprint, "Progress", FakeProgress)
    return calls


class TestOperationalMessages:
    def test_discovery_refusal_is_reported_in_sentinelx_wording(self):
        with patch("recon.device_fingerprint.typer.confirm", return_value=False), \
             patch("recon.device_fingerprint.display") as display_mock:
            with pytest.raises(DiscoveryCancelled):
                fingerprint("192.168.1.0/24", "session-test")

        messages = _displayed_messages(display_mock)
        assert any("Découverte des hôtes annulée." in m for m in messages)

    def test_discovery_context_refusal_is_reported_in_sentinelx_wording(self):
        with patch("recon.device_fingerprint.typer.confirm", return_value=False), \
             patch("recon.device_fingerprint.display") as display_mock:
            with pytest.raises(DiscoveryCancelled):
                discovery_with_context(
                    "192.168.1.0/24", "session-test", context_id="ctx-1",
                )

        messages = _displayed_messages(display_mock)
        assert any("Découverte des hôtes annulée." in m for m in messages)
        assert not any("Host discovery cancelled" in m for m in messages)

    def test_no_ping_result_is_reported_without_tool_name(self):
        with patch("recon.device_fingerprint.typer.confirm", return_value=True), \
             patch("recon.device_fingerprint._run_nmap_ping", return_value=None), \
             patch("recon.device_fingerprint.display") as display_mock:
            with pytest.raises(DiscoveryFailed):
                fingerprint("192.168.1.0/24", "session-test")

        messages = _displayed_messages(display_mock)
        assert any(
            "La découverte des hôtes n'a fourni aucun résultat exploitable." in m
            for m in messages
        )
        assert not any("nmap" in m.lower() for m in messages)

    def test_no_active_host_is_not_reported_as_a_failure(self):
        with patch("recon.device_fingerprint.typer.confirm", return_value=True), \
             patch("recon.device_fingerprint._run_nmap_ping", return_value=PING_XML_EMPTY), \
             patch("recon.device_fingerprint.display") as display_mock:
            assert fingerprint("192.168.1.0/24", "session-test") == []

        messages = _displayed_messages(display_mock)
        assert any("Aucun hôte actif détecté sur 192.168.1.0/24." in m for m in messages)

    def test_discover_keeps_host_without_inferring_os(self):
        os_mock = MagicMock(side_effect=AssertionError("DISCOVER must not run -O"))
        with patch("recon.device_fingerprint.typer.confirm", return_value=True), \
             patch("recon.device_fingerprint._run_nmap_ping", return_value=PING_XML_ONE_HOST), \
             patch("recon.device_fingerprint._run_nmap_os", os_mock), \
             patch("recon.device_fingerprint.display") as display_mock:
            result = fingerprint("192.168.1.10", "session-test")

        os_mock.assert_not_called()
        messages = _displayed_messages(display_mock)
        assert len(result) == 1
        assert result[0].service_version == ""
        assert not any("Identification du système" in m for m in messages)

    def test_fingerprint_ignores_os_xml_and_never_infers_os(self):
        os_mock = MagicMock(side_effect=AssertionError("DISCOVER must not run -O"))
        with patch("recon.device_fingerprint.typer.confirm", return_value=True), \
             patch("recon.device_fingerprint._run_nmap_ping", return_value=PING_XML_ONE_HOST), \
             patch("recon.device_fingerprint._run_nmap_os", os_mock):
            result = fingerprint("192.168.1.10", "session-test")

        os_mock.assert_not_called()
        assert len(result) == 1
        assert result[0].service_version == ""

    def test_discovery_progress_label_is_operational(self, monkeypatch):
        calls = _capture_progress(monkeypatch)
        with patch("recon.device_fingerprint.typer.confirm", return_value=True), \
             patch("recon.device_fingerprint._run_nmap_ping", return_value=PING_XML_EMPTY):
            fingerprint("192.168.1.0/24", "session-test")

        assert len(calls) == 1
        assert calls[0].descriptions == ["192.168.1.0/24"]
        labels = [
            getattr(column, "text_format", "")
            for column in calls[0].columns
        ]
        assert "Découverte des hôtes sur {task.description}..." in " ".join(labels)
        assert not any("Pass 1/2" in label or "Ping scan" in label for label in labels)

    def test_no_pass_two_os_progress_label(self, monkeypatch):
        calls = _capture_progress(monkeypatch)
        with patch("recon.device_fingerprint.typer.confirm", return_value=True), \
             patch("recon.device_fingerprint._run_nmap_ping", return_value=PING_XML_ONE_HOST):
            fingerprint("192.168.1.10", "session-test")

        assert len(calls) == 1
        labels = [
            getattr(column, "text_format", "")
            for column in calls[0].columns
        ]
        assert calls[0].kwargs.get("transient") is True
        assert not any(
            "Pass 2/2" in label
            or "Identification du système" in label
            or "Identification OS" in label
            for label in labels
        )


# ---------------------------------------------------------------------------
# NETLAB-SCAN-MODES-IMPL-01 — public OS detection wrapper (T04)
# ---------------------------------------------------------------------------
class TestRunOsDetectionWrapper:
    """T04: run_os_detection returns raw XML or None and never raises."""

    OS_XML = """<?xml version="1.0"?>
<nmaprun>
  <host>
    <status state="up"/>
    <address addr="192.168.1.1" addrtype="ipv4"/>
    <os><osmatch name="Linux 4.15" accuracy="96"/></os>
  </host>
</nmaprun>"""

    def test_success_returns_raw_xml(self):
        from recon.device_fingerprint import run_os_detection
        with patch.object(device_fingerprint, "_run_nmap_os",
                          return_value=self.OS_XML):
            assert run_os_detection("192.168.1.1") == self.OS_XML

    def test_timeout_returns_none_without_raising(self):
        from recon.device_fingerprint import run_os_detection
        with patch.object(device_fingerprint, "_run_nmap_os",
                          side_effect=DiscoveryFailed("nmap timed out after 60s")):
            assert run_os_detection("192.168.1.1") is None

    def test_nmap_error_returns_none_without_raising(self):
        from recon.device_fingerprint import run_os_detection
        with patch.object(device_fingerprint, "_run_nmap_os",
                          side_effect=DiscoveryFailed("nmap error")):
            assert run_os_detection("192.168.1.1") is None

    def test_none_xml_returns_none(self):
        from recon.device_fingerprint import run_os_detection
        with patch.object(device_fingerprint, "_run_nmap_os", return_value=None):
            assert run_os_detection("192.168.1.1") is None

    def test_timeout_message_is_displayed_then_failure_raises(self):
        messages = []
        with patch.object(device_fingerprint, "display",
                          side_effect=lambda m: messages.append(m)), \
             patch.object(device_fingerprint, "_run_nmap",
                          side_effect=DiscoveryFailed("nmap timed out after 60s")):
            with pytest.raises(DiscoveryFailed):
                device_fingerprint._run_nmap_os("192.168.1.1")
        assert any("timeout (60 s)" in m and "192.168.1.1" in m for m in messages)

    def test_sudo_unavailable_message_and_none_result(self):
        from core.nmap_privileges import SudoUnavailable
        messages = []
        with patch.object(device_fingerprint, "build_nmap_command",
                          side_effect=SudoUnavailable("sudo absent")), \
             patch.object(device_fingerprint, "display",
                          side_effect=lambda m: messages.append(m)):
            assert device_fingerprint._run_nmap_os("192.168.1.1") is None
        assert any("sudo requis mais indisponible" in m for m in messages)
