"""
tests/test_service_detection.py — Unit tests for detect/service_detection.py

Strategy:
- All tests use injected KB entries — never depend on cve_db.json on disk
- Tests cover: version matching, product matching, service matching,
  range bounds, version extraction, Finding enrichment, no-match cases,
  confidence upgrade, invariants (risk_score=None never touched)
"""

import dataclasses
import pytest
from typing import List, Dict, Any

from core.finding import (
    Finding,
    Evidence,
    Category,
    Severity,
    Confidence,
    Exposure,
    FindingStatus,
)
from detect.service_detection import (
    enrich_findings,
    _lookup_cve,
    _service_matches,
    _product_matches,
    _version_in_range,
    _extract_version,
    _apply_cve,
    _load_kb,
    get_cve_kb_status,
)


# ---------------------------------------------------------------------------
# Fixtures — injectable KB entries
# ---------------------------------------------------------------------------

KB_SSH = {
    "service": "ssh",
    "product": "OpenSSH",
    "version_gte": "5.0",
    "version_lte": "7.4",
    "cve_refs": ["CVE-2016-6515"],
    "cvss_score": 7.8,
    "severity": "high",
    "description": "OpenSSH <= 7.4 privilege escalation",
}

KB_SMB = {
    "service": "microsoft-ds",
    "product": "Microsoft Windows",
    "version_gte": None,
    "version_lte": None,
    "requires_version_confirmation": True,
    "cve_refs": ["CVE-2017-0144", "CVE-2017-0145"],
    "cvss_score": 9.3,
    "severity": "critical",
    "description": "EternalBlue SMBv1",
}

KB_APACHE_CRITICAL = {
    "service": "http",
    "product": "Apache httpd",
    "version_gte": "2.4.49",
    "version_lte": "2.4.49",
    "cve_refs": ["CVE-2021-41773"],
    "cvss_score": 9.8,
    "severity": "critical",
    "description": "Apache 2.4.49 path traversal",
}

KB_NGINX = {
    "service": "http",
    "product": "nginx",
    "version_gte": "1.0.0",
    "version_lte": "1.14.0",
    "cve_refs": ["CVE-2018-16843"],
    "cvss_score": 7.5,
    "severity": "high",
    "description": "nginx HTTP/2 memory exhaustion",
}

KB_SNMP_NO_VERSION = {
    "service": "snmp",
    "product": "",
    "version_gte": None,
    "version_lte": None,
    "requires_version_confirmation": True,
    "cve_refs": [],
    "cvss_score": 5.0,
    "severity": "medium",
    "description": "SNMP exposed",
}

FULL_KB = [KB_SSH, KB_SMB, KB_APACHE_CRITICAL, KB_NGINX, KB_SNMP_NO_VERSION]


def make_finding(
    service: str = "ssh",
    service_version: str = "OpenSSH 7.4",
    confidence: Confidence = Confidence.CONFIRMED,
) -> Finding:
    return Finding(
        session_id="session-test",
        module="tcp_scan",
        target_ip="192.168.1.1",
        target_port=22,
        target_service=service,
        service_version=service_version,
        category=Category.SERVICE,
        severity=Severity.INFO,
        confidence=confidence,
        evidence=Evidence(raw="<port/>", command="nmap -sV"),
    )


# ---------------------------------------------------------------------------
# _extract_version
# ---------------------------------------------------------------------------

class TestExtractVersion:
    def test_extracts_simple_version(self):
        assert _extract_version("OpenSSH 7.4") == "7.4"

    def test_extracts_dotted_version(self):
        assert _extract_version("Apache httpd 2.4.49") == "2.4.49"

    def test_extracts_first_version_only(self):
        assert _extract_version("nginx 1.18.0 (Ubuntu 20.04)") == "1.18.0"

    def test_no_version_returns_none(self):
        assert _extract_version("Microsoft Windows Server 2019") is None

    def test_empty_string_returns_none(self):
        assert _extract_version("") is None

    def test_version_with_protocol(self):
        assert _extract_version("OpenSSH 7.4 protocol 2.0") == "7.4"

    def test_four_part_version(self):
        assert _extract_version("vsftpd 2.3.4") == "2.3.4"


# ---------------------------------------------------------------------------
# _version_in_range
# ---------------------------------------------------------------------------

class TestVersionInRange:
    def test_version_within_range(self):
        assert _version_in_range("7.4", "5.0", "7.4") is True

    def test_version_at_lower_bound(self):
        assert _version_in_range("5.0", "5.0", "7.4") is True

    def test_version_at_upper_bound(self):
        assert _version_in_range("7.4", "5.0", "7.4") is True

    def test_version_below_range(self):
        assert _version_in_range("4.9", "5.0", "7.4") is False

    def test_version_above_range(self):
        assert _version_in_range("7.5", "5.0", "7.4") is False

    def test_no_bounds_matches_any_version(self):
        assert _version_in_range("99.0", None, None) is True

    def test_no_bounds_matches_none_version(self):
        assert _version_in_range(None, None, None) is True

    def test_version_none_with_bounds_returns_false(self):
        assert _version_in_range(None, "5.0", "7.4") is False

    def test_only_lower_bound(self):
        assert _version_in_range("8.0", "5.0", None) is True
        assert _version_in_range("4.0", "5.0", None) is False

    def test_only_upper_bound(self):
        assert _version_in_range("3.0", None, "5.0") is True
        assert _version_in_range("6.0", None, "5.0") is False

    def test_invalid_version_string_returns_false(self):
        assert _version_in_range("not-a-version", "5.0", "7.4") is False

    def test_exact_version_match(self):
        assert _version_in_range("2.4.49", "2.4.49", "2.4.49") is True
        assert _version_in_range("2.4.48", "2.4.49", "2.4.49") is False
        assert _version_in_range("2.4.50", "2.4.49", "2.4.49") is False


# ---------------------------------------------------------------------------
# _service_matches
# ---------------------------------------------------------------------------

class TestServiceMatches:
    def test_exact_match(self):
        assert _service_matches("ssh", "ssh") is True

    def test_case_insensitive(self):
        assert _service_matches("SSH", "ssh") is True

    def test_partial_match(self):
        assert _service_matches("microsoft-ds", "microsoft-ds") is True

    def test_no_match(self):
        assert _service_matches("http", "ssh") is False

    def test_empty_entry_service_returns_false(self):
        assert _service_matches("ssh", "") is False

    def test_substring_detected_is_rejected(self):
        assert _service_matches("ssh-rsa", "ssh") is False

    def test_substring_entry_is_rejected(self):
        assert _service_matches("ssh", "ssh-rsa") is False

    def test_prefix_detected_is_rejected(self):
        assert _service_matches("http-proxy", "http") is False

    def test_strip_and_casefold_are_applied(self):
        assert _service_matches("  SSH  ", "ssh") is True
        assert _service_matches("microsoft-ds", "  MICROSOFT-DS  ") is True
        assert _service_matches("  SSHD  ", "ssh") is False

    def test_dns_is_not_implicit_alias_of_domain(self):
        assert _service_matches("dns", "domain") is False

    def test_empty_detected_returns_false(self):
        assert _service_matches("", "ssh") is False


# ---------------------------------------------------------------------------
# _product_matches
# ---------------------------------------------------------------------------

class TestProductMatches:
    def test_product_found_in_version_string(self):
        assert _product_matches("OpenSSH 7.4 protocol 2.0", "OpenSSH") is True

    def test_case_insensitive(self):
        assert _product_matches("openssh 7.4", "OpenSSH") is True

    def test_empty_entry_product_matches_anything(self):
        assert _product_matches("anything here", "") is True

    def test_product_not_found(self):
        assert _product_matches("nginx 1.18.0", "Apache") is False


# ---------------------------------------------------------------------------
# _lookup_cve
# ---------------------------------------------------------------------------

class TestLookupCve:
    def test_returns_entry_for_matching_ssh(self):
        result = _lookup_cve("ssh", "OpenSSH 7.4", "7.4", kb_entries=FULL_KB)
        assert result is not None
        assert "CVE-2016-6515" in result["cve_refs"]

    def test_returns_none_for_newer_ssh(self):
        result = _lookup_cve("ssh", "OpenSSH 8.9", "8.9", kb_entries=FULL_KB)
        assert result is None

    def test_returns_smb_entry_without_version(self):
        """SMB entry has no version constraints — matches any version."""
        result = _lookup_cve(
            "microsoft-ds",
            "Microsoft Windows Server 2019",
            None,
            kb_entries=FULL_KB,
        )
        assert result is not None
        assert "CVE-2017-0144" in result["cve_refs"]
        assert result["severity"] == "critical"

    def test_returns_snmp_entry_no_version(self):
        result = _lookup_cve("snmp", "", None, kb_entries=FULL_KB)
        assert result is not None
        assert result["severity"] == "medium"

    def test_returns_highest_cvss_when_multiple_match(self):
        """If two entries match, the one with the highest CVSS wins."""
        result = _lookup_cve(
            "http", "Apache httpd 2.4.49", "2.4.49", kb_entries=FULL_KB
        )
        assert result is not None
        assert result["cvss_score"] == 9.8  # critical, not the nginx entry

    def test_returns_none_for_unknown_service(self):
        result = _lookup_cve("telnet", "telnetd 1.0", "1.0", kb_entries=FULL_KB)
        assert result is None

    def test_returns_none_for_empty_kb(self):
        result = _lookup_cve("ssh", "OpenSSH 7.4", "7.4", kb_entries=[])
        assert result is None

    def test_ssh_rsa_does_not_match_openssh_entry(self):
        """C2: only the service name changes; product/version would match OpenSSH."""
        result = _lookup_cve(
            "ssh-rsa", "OpenSSH 7.4", "7.4", kb_entries=FULL_KB
        )
        assert result is None

    def test_single_match_returns_entry_unchanged(self):
        result = _lookup_cve(
            "ssh", "OpenSSH 7.4", "7.4", kb_entries=[KB_SSH]
        )
        assert result == KB_SSH

    def test_four_segment_version_excludes_apache_2449_entry(self):
        """2.4.49.1 is above the 2.4.49-only entry: no CVE from that entry."""
        result = _lookup_cve(
            "http",
            "Apache httpd 2.4.49.1",
            "2.4.49.1",
            kb_entries=[KB_APACHE_CRITICAL],
        )
        assert result is None


# ---------------------------------------------------------------------------
# _apply_cve
# ---------------------------------------------------------------------------

class TestApplyCve:
    def test_severity_upgraded(self):
        f = make_finding()
        result = _apply_cve(f, KB_SSH)
        assert result.severity == Severity.HIGH

    def test_cvss_score_set(self):
        f = make_finding()
        result = _apply_cve(f, KB_SSH)
        assert result.cvss_score == 7.8

    def test_cve_refs_set(self):
        f = make_finding()
        result = _apply_cve(f, KB_SSH)
        assert "CVE-2016-6515" in result.cve_refs

    def test_risk_score_stays_none(self):
        """_apply_cve must NEVER set risk_score — that is risk_scorer.py only."""
        f = make_finding()
        result = _apply_cve(f, KB_SSH)
        assert result.risk_score is None

    def test_original_finding_not_mutated(self):
        f = make_finding()
        original_severity = f.severity
        _apply_cve(f, KB_SSH)
        assert f.severity == original_severity  # original untouched

    def test_possible_confidence_upgraded_to_probable(self):
        """POSSIBLE → PROBABLE when a CVE is found."""
        f = make_finding(confidence=Confidence.POSSIBLE)
        result = _apply_cve(f, KB_SSH)
        assert result.confidence == Confidence.PROBABLE

    def test_confirmed_confidence_unchanged(self):
        f = make_finding(confidence=Confidence.CONFIRMED)
        result = _apply_cve(f, KB_SSH)
        assert result.confidence == Confidence.CONFIRMED

    def test_probable_confidence_unchanged(self):
        f = make_finding(confidence=Confidence.PROBABLE)
        result = _apply_cve(f, KB_SSH)
        assert result.confidence == Confidence.PROBABLE

    def test_critical_severity_from_smb(self):
        """SMB with version detected → CRITICAL severity, confidence unchanged."""
        f = make_finding(service="microsoft-ds", service_version="Microsoft Windows Server 2019")
        result = _apply_cve(f, KB_SMB)
        assert result.severity == Severity.CRITICAL
        assert "CVE-2017-0144" in result.cve_refs
        # Version present → confidence NOT forced to POSSIBLE
        assert result.confidence != Confidence.POSSIBLE

    def test_unconfirmed_version_uses_approved_label(self):
        """C3/D1: evidence.raw contains the exact approved label."""
        f = make_finding(service="microsoft-ds", service_version="")
        result = _apply_cve(f, KB_SMB)
        assert "APPLICABILITY UNKNOWN — NOT CONFIRMED" in result.evidence.raw
        assert result.confidence == Confidence.POSSIBLE
        assert result.severity == Severity.CRITICAL
        assert result.cve_refs == KB_SMB["cve_refs"]


# ---------------------------------------------------------------------------
# enrich_findings — integration
# ---------------------------------------------------------------------------

class TestEnrichFindings:
    def test_enriches_matching_finding(self):
        f = make_finding(service="ssh", service_version="OpenSSH 7.4")
        from unittest.mock import patch
        import detect.service_detection as sd
        with patch.object(sd, "_KB_ENTRIES", FULL_KB):
            results = enrich_findings([f])
        assert results[0].severity == Severity.HIGH
        assert "CVE-2016-6515" in results[0].cve_refs

    def test_unmatched_finding_stays_info(self):
        f = make_finding(service="ssh", service_version="OpenSSH 9.0")
        from unittest.mock import patch
        import detect.service_detection as sd
        with patch.object(sd, "_KB_ENTRIES", FULL_KB):
            results = enrich_findings([f])
        assert results[0].severity == Severity.INFO
        assert results[0].cve_refs == []

    def test_returns_same_count(self):
        findings = [
            make_finding(service="ssh", service_version="OpenSSH 7.4"),
            make_finding(service="http", service_version="nginx 1.18.0"),
        ]
        from unittest.mock import patch
        import detect.service_detection as sd
        with patch.object(sd, "_KB_ENTRIES", FULL_KB):
            results = enrich_findings(findings)
        assert len(results) == 2

    def test_empty_list_returns_empty(self):
        assert enrich_findings([]) == []

    def test_smb_finding_becomes_critical(self):
        """SMB with version → CRITICAL severity, confidence not forced to POSSIBLE."""
        f = make_finding(
            service="microsoft-ds",
            service_version="Microsoft Windows Server 2019",
        )
        from unittest.mock import patch
        import detect.service_detection as sd
        with patch.object(sd, "_KB_ENTRIES", FULL_KB):
            results = enrich_findings([f])
        assert results[0].severity == Severity.CRITICAL
        assert results[0].cvss_score == 9.3
        assert results[0].confidence != Confidence.POSSIBLE

    def test_all_results_risk_score_none(self):
        """Invariant: enrich_findings never sets risk_score."""
        findings = [
            make_finding(service="ssh", service_version="OpenSSH 7.4"),
            make_finding(service="microsoft-ds"),
        ]
        from unittest.mock import patch
        import detect.service_detection as sd
        with patch.object(sd, "_KB_ENTRIES", FULL_KB):
            results = enrich_findings(findings)
        assert all(r.risk_score is None for r in results)

    def test_originals_not_mutated(self):
        f = make_finding(service="ssh", service_version="OpenSSH 7.4")
        from unittest.mock import patch
        import detect.service_detection as sd
        with patch.object(sd, "_KB_ENTRIES", FULL_KB):
            enrich_findings([f])
        assert f.severity == Severity.INFO  # original untouched


# ---------------------------------------------------------------------------
# A1 — requires_version_confirmation tests
# ---------------------------------------------------------------------------

KB_SMB_VERSION_SCOPED = {
    "service": "microsoft-ds",
    "product": "",
    "version_gte": None,
    "version_lte": None,
    "requires_version_confirmation": True,
    "affected_versions": ["Windows 7", "Windows Server 2008"],
    "not_affected_versions": ["Windows Server 2016", "Windows Server 2019"],
    "cve_refs": ["CVE-2017-0144"],
    "cvss_score": 9.3,
    "severity": "critical",
    "description": "EternalBlue — affected Windows releases only",
}


KB_SMB_NO_VERSION_REQUIRED = {
    "service": "microsoft-ds",
    "product": "",
    "version_gte": None,
    "version_lte": None,
    "requires_version_confirmation": True,
    "cve_refs": ["CVE-2017-0144"],
    "cvss_score": 9.3,
    "severity": "critical",
    "description": "EternalBlue — requires version confirmation",
}

KB_RDP_NO_VERSION_REQUIRED = {
    "service": "ms-wbt-server",
    "product": "",
    "version_gte": None,
    "version_lte": None,
    "requires_version_confirmation": True,
    "cve_refs": ["CVE-2019-0708"],
    "cvss_score": 9.8,
    "severity": "critical",
    "description": "BlueKeep — requires version confirmation",
}


def make_finding_no_version(service: str, port: int) -> Finding:
    """Make a Finding with empty service_version (simulates undetected version)."""
    return Finding(
        session_id="session-test",
        module="tcp_scan",
        target_ip="192.168.1.26",
        target_port=port,
        target_service=service,
        service_version="",          # ← version inconnue
        category=Category.SERVICE,
        severity=Severity.INFO,
        confidence=Confidence.CONFIRMED,
        exposure=Exposure.INTERNAL,
        evidence=Evidence(raw=f"PORT {port}/tcp open", command=f"nmap 192.168.1.26"),
    )


class TestRequiresVersionConfirmation:

    def test_exact_affected_version_keeps_normal_confirmation(self):
        finding = make_finding(
            service="microsoft-ds",
            service_version="Windows 7",
            confidence=Confidence.CONFIRMED,
        )
        result = _apply_cve(finding, KB_SMB_VERSION_SCOPED)
        assert result.confidence == Confidence.CONFIRMED
        assert result.severity == Severity.CRITICAL

    def test_exact_non_affected_version_is_excluded(self):
        finding = make_finding(
            service="microsoft-ds",
            service_version="Windows Server 2016",
        )
        assert _lookup_cve(
            "microsoft-ds",
            finding.service_version,
            None,
            kb_entries=[KB_SMB_VERSION_SCOPED],
        ) is None

    def test_real_eternalblue_kb_excludes_windows_server_2016(self):
        finding = make_finding(
            service="microsoft-ds",
            service_version="Microsoft Windows Server 2016",
        )
        from unittest.mock import patch
        import detect.service_detection as sd
        with patch.object(sd, "_KB_ENTRIES", _load_kb()):
            result = enrich_findings([finding])
        assert result[0].cve_refs == []
        assert result[0].severity == Severity.INFO

    def test_smb_ambiguous_range_is_possible(self):
        finding = make_finding(
            service="microsoft-ds",
            service_version="Windows Server 2008 R2 - 2012",
            confidence=Confidence.CONFIRMED,
        )
        result = _apply_cve(finding, KB_SMB_VERSION_SCOPED)
        assert result.confidence == Confidence.POSSIBLE
        assert result.severity == Severity.CRITICAL

    def test_smb_incomplete_banner_is_possible(self):
        finding = make_finding(
            service="microsoft-ds",
            service_version="Microsoft Windows Server",
            confidence=Confidence.CONFIRMED,
        )
        result = _apply_cve(finding, KB_SMB_VERSION_SCOPED)
        assert result.confidence == Confidence.POSSIBLE

    def test_smb_no_version_confidence_is_possible(self):
        """Port 445, version inconnue → confidence forcée à POSSIBLE."""
        f = make_finding_no_version("microsoft-ds", 445)
        result = _apply_cve(f, KB_SMB_NO_VERSION_REQUIRED)
        assert result.confidence == Confidence.POSSIBLE

    def test_rdp_no_version_confidence_is_possible(self):
        """Port 3389, version inconnue → confidence forcée à POSSIBLE."""
        f = make_finding_no_version("ms-wbt-server", 3389)
        result = _apply_cve(f, KB_RDP_NO_VERSION_REQUIRED)
        assert result.confidence == Confidence.POSSIBLE

    def test_smb_no_version_severity_stays_critical(self):
        """Severity CRITICAL conservée — pas abaissée à MEDIUM sans version."""
        f = make_finding_no_version("microsoft-ds", 445)
        result = _apply_cve(f, KB_SMB_NO_VERSION_REQUIRED)
        assert result.severity == Severity.CRITICAL

    def test_evidence_contains_version_warning_when_unconfirmed(self):
        """La note d'avertissement doit être dans evidence.raw (libellé D1)."""
        f = make_finding_no_version("microsoft-ds", 445)
        result = _apply_cve(f, KB_SMB_NO_VERSION_REQUIRED)
        assert "APPLICABILITY UNKNOWN — NOT CONFIRMED" in result.evidence.raw
        assert "POSSIBLE" in result.evidence.raw

    def test_smb_with_version_keeps_original_confidence(self):
        """Avec version détectée → confidence NON forcée à POSSIBLE."""
        f = make_finding(
            service="microsoft-ds",
            service_version="Windows XP SP3",
            confidence=Confidence.CONFIRMED,
        )
        result = _apply_cve(f, KB_SMB_NO_VERSION_REQUIRED)
        assert result.confidence != Confidence.POSSIBLE
        assert result.confidence == Confidence.CONFIRMED


# ---------------------------------------------------------------------------
# T18 — asset_context OS qualification
# Tests: _apply_cve and enrich_findings with asset_context={ip: os_string}
# ---------------------------------------------------------------------------

# Reuse KB_SMB_VERSION_SCOPED defined above:
#   affected_versions:     ["Windows 7", "Windows Server 2008"]
#   not_affected_versions: ["Windows Server 2016", "Windows Server 2019"]
#   requires_version_confirmation: True

_IP = "192.168.57.10"


def _make_smb_finding(service_version: str, confidence: Confidence = Confidence.CONFIRMED) -> Finding:
    """Helper: SMB Finding with ambiguous banner (simulates nmap output)."""
    return Finding(
        session_id="session-t18",
        module="tcp_scan",
        target_ip=_IP,
        target_port=445,
        target_service="microsoft-ds",
        service_version=service_version,
        category=Category.SERVICE,
        severity=Severity.INFO,
        confidence=confidence,
        exposure=Exposure.INTERNAL,
        evidence=Evidence(raw=f"PORT 445/tcp open {service_version}", command="nmap"),
    )


class TestAssetContextQualification:
    """T18 — OS from device_fingerprint qualifies CVE applicability."""

    # ── not_affected: CVE excluded entirely ─────────────────────────────────

    def test_not_affected_os_returns_original_finding(self):
        """Windows Server 2016 in not_affected → original Finding returned, no CVE."""
        f = _make_smb_finding("Microsoft Windows Server 2008 R2 - 2012 workgroup: TEST")
        ctx = {_IP: "Windows Server 2016"}
        result = _apply_cve(f, KB_SMB_VERSION_SCOPED, asset_context=ctx)
        assert result is f  # same object — not enriched

    def test_not_affected_os_has_no_cve_refs(self):
        f = _make_smb_finding("Windows Server 2008 R2 - 2012")
        ctx = {_IP: "Windows Server 2019"}
        result = _apply_cve(f, KB_SMB_VERSION_SCOPED, asset_context=ctx)
        assert result.cve_refs == []

    def test_not_affected_os_severity_stays_info(self):
        f = _make_smb_finding("Windows Server 2008 R2 - 2012")
        ctx = {_IP: "Windows Server 2016"}
        result = _apply_cve(f, KB_SMB_VERSION_SCOPED, asset_context=ctx)
        assert result.severity == Severity.INFO

    # ── affected: CVE applied, confidence NOT upgraded ───────────────────────

    def test_affected_os_enriches_finding(self):
        """Windows 7 in affected_versions → finding enriched with CVE."""
        f = _make_smb_finding("Windows Server 2008 R2 - 2012")
        ctx = {_IP: "Windows 7"}
        result = _apply_cve(f, KB_SMB_VERSION_SCOPED, asset_context=ctx)
        assert "CVE-2017-0144" in result.cve_refs
        assert result.severity == Severity.CRITICAL

    def test_affected_os_does_not_upgrade_confidence(self):
        """Safety constraint: asset_context never upgrades confidence."""
        f = _make_smb_finding("Windows Server 2008 R2 - 2012", confidence=Confidence.CONFIRMED)
        ctx = {_IP: "Windows Server 2008"}
        result = _apply_cve(f, KB_SMB_VERSION_SCOPED, asset_context=ctx)
        # Must not upgrade beyond the finding's original confidence
        assert result.confidence == Confidence.CONFIRMED

    def test_affected_os_evidence_contains_context_note(self):
        """When affected via OS context, a note must appear in evidence.raw."""
        f = _make_smb_finding("Windows Server 2008 R2 - 2012")
        ctx = {_IP: "Windows 7"}
        result = _apply_cve(f, KB_SMB_VERSION_SCOPED, asset_context=ctx)
        assert "device_fingerprint context" in result.evidence.raw

    # ── OS not in either list: banner-only fallback ──────────────────────────

    def test_unknown_os_falls_back_to_banner_logic(self):
        """OS present but not in affected/not_affected → POSSIBLE (banner logic)."""
        f = _make_smb_finding("Windows Server 2008 R2 - 2012")
        ctx = {_IP: "Some Unknown OS 3.0"}
        result = _apply_cve(f, KB_SMB_VERSION_SCOPED, asset_context=ctx)
        assert result.confidence == Confidence.POSSIBLE

    # ── No context / empty context: backward compatibility ───────────────────

    def test_no_context_uses_banner_logic(self):
        """asset_context=None → same behaviour as before T18."""
        f = _make_smb_finding("Windows Server 2008 R2 - 2012")
        result = _apply_cve(f, KB_SMB_VERSION_SCOPED, asset_context=None)
        assert result.confidence == Confidence.POSSIBLE

    def test_empty_context_uses_banner_logic(self):
        """asset_context={} → same behaviour as before T18."""
        f = _make_smb_finding("Windows Server 2008 R2 - 2012")
        result = _apply_cve(f, KB_SMB_VERSION_SCOPED, asset_context={})
        assert result.confidence == Confidence.POSSIBLE

    def test_context_for_different_ip_ignored(self):
        """OS context for a different IP must not influence this Finding."""
        f = _make_smb_finding("Windows Server 2008 R2 - 2012")
        ctx = {"10.0.0.99": "Windows Server 2016"}  # different IP
        result = _apply_cve(f, KB_SMB_VERSION_SCOPED, asset_context=ctx)
        # Context not for this IP → falls back to banner logic → POSSIBLE
        assert result.confidence == Confidence.POSSIBLE

    # ── enrich_findings integration ──────────────────────────────────────────

    def test_enrich_findings_with_context_excludes_not_affected(self):
        """enrich_findings passes asset_context through to _apply_cve."""
        f = _make_smb_finding("Windows Server 2008 R2 - 2012")
        from unittest.mock import patch
        import detect.service_detection as sd
        ctx = {_IP: "Windows Server 2016"}
        with patch.object(sd, "_KB_ENTRIES", [KB_SMB_VERSION_SCOPED]):
            results = enrich_findings([f], asset_context=ctx)
        # Not affected → original finding returned, no CVE
        assert results[0].cve_refs == []
        assert results[0].severity == Severity.INFO

    def test_enrich_findings_without_context_backward_compatible(self):
        """enrich_findings() without asset_context behaves as before."""
        f = _make_smb_finding("Windows Server 2008 R2 - 2012")
        from unittest.mock import patch
        import detect.service_detection as sd
        with patch.object(sd, "_KB_ENTRIES", [KB_SMB_VERSION_SCOPED]):
            results = enrich_findings([f])
        # Banner is ambiguous → POSSIBLE
        assert results[0].confidence == Confidence.POSSIBLE


# ---------------------------------------------------------------------------
# C8 / D5 — multi-match aggregation
# ---------------------------------------------------------------------------

class TestMultiMatchAggregation:
    """C8/D5: aggregate all applicable CVE refs without duplicates."""

    def test_openssh_60_returns_all_applicable_cve_refs(self):
        results = enrich_findings(
            [make_finding(service="ssh", service_version="OpenSSH 6.0")]
        )
        all_refs = results[0].cve_refs
        assert set(all_refs) == {
            "CVE-2016-6515",
            "CVE-2016-10009",
            "CVE-2016-10010",
            "CVE-2014-2532",
            "CVE-2014-1692",
        }
        assert len(all_refs) == 5  # no duplicates
        assert all_refs == [
            "CVE-2016-6515",
            "CVE-2016-10009",
            "CVE-2016-10010",
            "CVE-2014-2532",
            "CVE-2014-1692",
        ]

    def test_openssh_60_severity_is_max_applicable(self):
        results = enrich_findings(
            [make_finding(service="ssh", service_version="OpenSSH 6.0")]
        )
        assert results[0].severity == Severity.HIGH
        assert results[0].cvss_score == 7.8
        assert results[0].risk_score is None

    def test_aggregation_deduplicates_cve_refs(self):
        entry_a = {**KB_SSH, "cve_refs": ["CVE-2016-6515", "CVE-2014-2532"]}
        entry_b = {
            **KB_SSH,
            "version_gte": "1.0",
            "version_lte": "6.6",
            "cve_refs": ["CVE-2014-2532", "CVE-2014-1692"],
            "cvss_score": 6.4,
            "severity": "medium",
        }
        result = _lookup_cve(
            "ssh", "OpenSSH 6.0", "6.0", kb_entries=[entry_a, entry_b]
        )
        assert result is not None
        assert result["cve_refs"] == [
            "CVE-2016-6515",
            "CVE-2014-2532",
            "CVE-2014-1692",
        ]

    def test_aggregation_uses_maximum_severity(self):
        high_cvss = {
            **KB_APACHE_CRITICAL,
            "version_gte": "1.0",
            "version_lte": "3.0",
            "cve_refs": ["CVE-2021-41773"],
            "cvss_score": 9.8,
            "severity": "high",
        }
        critical_low_cvss = {
            **KB_APACHE_CRITICAL,
            "version_gte": "1.0",
            "version_lte": "3.0",
            "cve_refs": ["CVE-2021-42013"],
            "cvss_score": 7.0,
            "severity": "critical",
        }
        result = _lookup_cve(
            "http",
            "Apache httpd 2.4.49",
            "2.0",
            kb_entries=[high_cvss, critical_low_cvss],
        )
        assert result is not None
        assert result["cve_refs"] == ["CVE-2021-41773", "CVE-2021-42013"]
        assert result["severity"] == "critical"
        assert result["cvss_score"] == 9.8

    def test_aggregation_tie_is_deterministic(self):
        first = {**KB_SSH, "cve_refs": ["CVE-2016-6515"], "description": "first"}
        second = {
            **KB_SSH,
            "version_gte": "1.0",
            "version_lte": "6.6",
            "cve_refs": ["CVE-2014-2532"],
            "cvss_score": 7.8,
            "description": "second",
        }
        r1 = _lookup_cve(
            "ssh", "OpenSSH 6.0", "6.0", kb_entries=[first, second]
        )
        r2 = _lookup_cve(
            "ssh", "OpenSSH 6.0", "6.0", kb_entries=[first, second]
        )
        assert r1 == r2
        assert r1["description"] == "first"
        assert r1["cve_refs"] == ["CVE-2016-6515", "CVE-2014-2532"]

    def test_four_segment_version_real_kb_does_not_match_apache_entry(self):
        result = _lookup_cve(
            "http", "Apache httpd 2.4.49.1", "2.4.49.1"
        )
        assert result is None or "CVE-2021-41773" not in result.get("cve_refs", [])


# ---------------------------------------------------------------------------
# C7 — contract tests against the real knowledge/cve_db.json
# ---------------------------------------------------------------------------

class TestRealKb:
    """Contract tests using the actual knowledge/cve_db.json on disk."""

    def test_openssh_74_matches_real_kb(self):
        f = make_finding(service="ssh", service_version="OpenSSH 7.4")
        results = enrich_findings([f])
        assert len(results[0].cve_refs) > 0
        assert results[0].risk_score is None
        assert results[0].severity == Severity.HIGH

    def test_apache_2449_matches_real_kb(self):
        f = make_finding(service="http", service_version="Apache httpd 2.4.49")
        results = enrich_findings([f])
        assert any("CVE-2021-41773" in r.cve_refs for r in results)
        assert results[0].risk_score is None

    def test_vsftpd_234_matches_real_kb(self):
        f = make_finding(service="ftp", service_version="vsftpd 2.3.4")
        results = enrich_findings([f])
        assert any("CVE-2011-2523" in r.cve_refs for r in results)
        assert results[0].risk_score is None

    def test_unknown_service_no_match_real_kb(self):
        f = make_finding(service="unknown_xyz", service_version="unknown 9.9.9")
        results = enrich_findings([f])
        assert results[0].cve_refs == []
        assert results[0].severity == Severity.INFO

    def test_eternalblue_non_regression_real_kb(self):
        excluded = make_finding(
            service="microsoft-ds",
            service_version="Microsoft Windows Server 2016",
        )
        results = enrich_findings([excluded])
        assert results[0].cve_refs == []
        assert results[0].severity == Severity.INFO

        affected = make_finding(
            service="microsoft-ds", service_version="Windows 7"
        )
        enriched = enrich_findings([affected])
        assert "CVE-2017-0144" in enriched[0].cve_refs
        assert "CVE-2017-0145" in enriched[0].cve_refs
        assert enriched[0].severity == Severity.CRITICAL

    def test_ssh_rsa_rejected_on_real_kb(self):
        f = make_finding(service="ssh-rsa", service_version="OpenSSH 7.4")
        results = enrich_findings([f])
        assert results[0].cve_refs == []
        assert results[0].severity == Severity.INFO


# ---------------------------------------------------------------------------
# C9 — explicit KB load states (D2)
# ---------------------------------------------------------------------------

class TestKbLoadStatus:
    """Tests for C9: explicit KB load states (D2)."""

    @pytest.fixture(autouse=True)
    def _restore_module_state(self, monkeypatch):
        import detect.service_detection as sd
        monkeypatch.setattr(sd, "_KB_LOAD_STATUS", sd._KB_LOAD_STATUS)
        monkeypatch.setattr(sd, "_KB_ENTRIES", sd._KB_ENTRIES)

    def test_ok_status_after_successful_load(self, tmp_path):
        import detect.service_detection as sd
        kb_path = tmp_path / "cve_db.json"
        kb_path.write_text('{"entries": []}', encoding="utf-8")
        entries = _load_kb(path=kb_path)
        assert entries == []
        assert get_cve_kb_status() == "ok"

    def test_ok_status_with_valid_entry(self, tmp_path):
        import json
        kb_path = tmp_path / "cve_db.json"
        kb_path.write_text(json.dumps({"entries": [KB_SSH]}), encoding="utf-8")
        entries = _load_kb(path=kb_path)
        assert len(entries) == 1
        assert get_cve_kb_status() == "ok"

    def test_missing_status_when_file_absent(self, tmp_path):
        entries = _load_kb(path=tmp_path / "nonexistent.json")
        assert entries == []
        assert get_cve_kb_status() == "missing"

    def test_invalid_status_when_json_malformed(self, tmp_path):
        kb_path = tmp_path / "cve_db.json"
        kb_path.write_text("{not valid json", encoding="utf-8")
        assert _load_kb(path=kb_path) == []
        assert get_cve_kb_status() == "invalid"

    def test_invalid_status_when_root_not_object(self, tmp_path):
        kb_path = tmp_path / "cve_db.json"
        kb_path.write_text("[]", encoding="utf-8")
        assert _load_kb(path=kb_path) == []
        assert get_cve_kb_status() == "invalid"

    def test_invalid_status_when_entries_not_list(self, tmp_path):
        kb_path = tmp_path / "cve_db.json"
        kb_path.write_text('{"entries": "not a list"}', encoding="utf-8")
        assert _load_kb(path=kb_path) == []
        assert get_cve_kb_status() == "invalid"

    def test_invalid_status_when_entry_not_dict(self, tmp_path):
        kb_path = tmp_path / "cve_db.json"
        kb_path.write_text('{"entries": ["not a dict"]}', encoding="utf-8")
        assert _load_kb(path=kb_path) == []
        assert get_cve_kb_status() == "invalid"

    def test_invalid_status_when_entry_missing_service(self, tmp_path):
        kb_path = tmp_path / "cve_db.json"
        kb_path.write_text('{"entries": [{"cve_refs": []}]}', encoding="utf-8")
        assert _load_kb(path=kb_path) == []
        assert get_cve_kb_status() == "invalid"

    def test_invalid_status_when_cve_refs_wrong_type(self, tmp_path):
        kb_path = tmp_path / "cve_db.json"
        kb_path.write_text(
            '{"entries": [{"service": "ssh", "cve_refs": "CVE-1"}]}',
            encoding="utf-8",
        )
        assert _load_kb(path=kb_path) == []
        assert get_cve_kb_status() == "invalid"

    def test_permission_denied_status(self, tmp_path, monkeypatch):
        def raise_permission(*args, **kwargs):
            raise PermissionError("denied")

        monkeypatch.setattr("builtins.open", raise_permission)
        assert _load_kb(path=tmp_path / "cve_db.json") == []
        assert get_cve_kb_status() == "permission_denied"

    def test_unexpected_error_is_invalid(self, tmp_path, monkeypatch):
        def raise_oserror(*args, **kwargs):
            raise OSError("unexpected io error")

        monkeypatch.setattr("builtins.open", raise_oserror)
        assert _load_kb(path=tmp_path / "cve_db.json") == []
        assert get_cve_kb_status() == "invalid"

    def test_error_replaces_previous_ok_status(self, tmp_path):
        kb_path = tmp_path / "cve_db.json"
        kb_path.write_text('{"entries": []}', encoding="utf-8")
        _load_kb(path=kb_path)
        assert get_cve_kb_status() == "ok"
        _load_kb(path=tmp_path / "missing.json")
        assert get_cve_kb_status() == "missing"

    def test_missing_kb_does_not_enrich(self, tmp_path, monkeypatch):
        import detect.service_detection as sd
        entries = _load_kb(path=tmp_path / "missing.json")
        monkeypatch.setattr(sd, "_KB_ENTRIES", entries)
        f = make_finding(service="ssh", service_version="OpenSSH 7.4")
        results = sd.enrich_findings([f])
        assert results[0].cve_refs == []
        assert results[0].severity == Severity.INFO

    def test_invalid_kb_does_not_produce_artificial_cves(self, tmp_path, monkeypatch):
        import detect.service_detection as sd
        kb_path = tmp_path / "cve_db.json"
        kb_path.write_text('{"entries": [{"bad": true}]}', encoding="utf-8")
        entries = _load_kb(path=kb_path)
        assert entries == []
        assert get_cve_kb_status() == "invalid"
        monkeypatch.setattr(sd, "_KB_ENTRIES", entries)
        f = make_finding(service="ssh", service_version="OpenSSH 7.4")
        results = sd.enrich_findings([f])
        assert results[0].cve_refs == []
        assert results[0].severity == Severity.INFO
