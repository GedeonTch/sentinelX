"""Tests for the Phase 2 quality contract of knowledge/cve_db.json.

Covers:
- provenance fields and their format (source, source_url, last_verified)
- removal of the empty SNMP entry while misconfig SNMP detection remains
- preservation of the two distinct OpenSSH entries and Phase 1 aggregation
- dnsmasq, nginx, Apache and MySQL bounds verified against consulted sources
- absence of duplicate CVE refs
"""

import json
import re
from datetime import date
from pathlib import Path
from urllib.parse import urlparse

import pytest

from core.finding import (
    Category,
    Confidence,
    Evidence,
    Exposure,
    Finding,
    FindingStatus,
    Severity,
)
from detect.misconfig_detection import (
    RULE_SNMP_EXPOSED,
    _check_snmp_exposed,
)
from detect.service_detection import _lookup_cve, enrich_findings


KB_PATH = Path(__file__).parent.parent / "knowledge" / "cve_db.json"
VULN_PATH = Path(__file__).parent.parent / "knowledge" / "vulnerabilities.json"
_ISO_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def _load_entries():
    return json.loads(KB_PATH.read_text(encoding="utf-8"))["entries"]


def _make_finding(service, service_version, port=22, module="tcp_scan"):
    return Finding(
        session_id="session-test",
        module=module,
        target_ip="192.168.1.1",
        target_port=port,
        target_service=service,
        service_version=service_version,
        category=Category.SERVICE,
        severity=Severity.INFO,
        confidence=Confidence.CONFIRMED,
        evidence=Evidence(raw="<port/>", command="nmap -sV"),
    )


def _entries(entries, service, product):
    return [
        e for e in entries
        if e["service"] == service and e.get("product", "").lower() == product.lower()
    ]


def _entry(entries, service, product):
    matches = _entries(entries, service, product)
    assert len(matches) == 1, f"expected one {service}/{product} entry, got {len(matches)}"
    return matches[0]


# ---------------------------------------------------------------------------
# Structure and provenance
# ---------------------------------------------------------------------------

class TestProvenance:
    def test_every_entry_has_provenance_fields(self):
        for entry in _load_entries():
            assert "source" in entry, f"missing source in {entry.get('service')}"
            assert "source_url" in entry, f"missing source_url in {entry.get('service')}"
            assert "last_verified" in entry, f"missing last_verified in {entry.get('service')}"

    def test_source_is_non_empty_string(self):
        for entry in _load_entries():
            source = entry["source"]
            assert isinstance(source, str) and source.strip(), (
                f"empty source for {entry.get('service')}"
            )

    def test_last_verified_is_valid_iso_date(self):
        for entry in _load_entries():
            value = entry["last_verified"]
            assert isinstance(value, str) and _ISO_DATE.match(value), (
                f"bad date {value!r} for {entry.get('service')}"
            )
            date.fromisoformat(value)  # raises if the date is not real

    def test_source_url_is_non_empty_list_of_https_urls(self):
        for entry in _load_entries():
            urls = entry["source_url"]
            assert isinstance(urls, list) and urls, (
                f"empty source_url for {entry.get('service')}"
            )
            for url in urls:
                parsed = urlparse(url)
                assert parsed.scheme == "https", f"non-HTTPS URL {url}"
                assert parsed.netloc, f"URL without host {url}"

    def test_every_cve_ref_is_covered_by_a_source_url(self):
        for entry in _load_entries():
            joined = " ".join(entry["source_url"])
            for cve in entry.get("cve_refs", []):
                assert cve in joined, (
                    f"{cve} is not referenced by source_url for {entry.get('service')}"
                )

    def test_nginx_and_dnsmasq_cite_vendor_sources(self):
        entries = _load_entries()
        dnsmasq = _entry(entries, "domain", "dnsmasq")
        assert any("thekelleys.org.uk/dnsmasq/CHANGELOG" in u for u in dnsmasq["source_url"])
        nginx_entries = _entries(entries, "http", "nginx")
        assert any(
            "nginx-announce/2018/000220.html" in u
            for entry in nginx_entries
            for u in entry["source_url"]
        )

    def test_no_duplicate_cve_refs_in_entries(self):
        for entry in _load_entries():
            refs = entry.get("cve_refs", [])
            assert len(refs) == len(set(refs)), (
                f"duplicate cve_refs in {entry.get('service')}: {refs}"
            )

    def test_every_cve_ref_has_valid_identifier_format(self):
        pattern = re.compile(r"^CVE-\d{4}-\d{4,}$")
        for entry in _load_entries():
            for cve in entry.get("cve_refs", []):
                assert pattern.match(cve), f"invalid CVE id {cve!r}"


# ---------------------------------------------------------------------------
# SNMP removal (D3) and misconfiguration preservation
# ---------------------------------------------------------------------------

class TestSnmpRemoval:
    def test_no_snmp_entry_in_cve_db(self):
        entries = _load_entries()
        assert not any(e.get("service") == "snmp" for e in entries)

    def test_no_entry_without_cve_refs_remains(self):
        for entry in _load_entries():
            assert entry.get("cve_refs"), (
                f"entry without cve_refs remains: {entry.get('service')}"
            )

    def test_snmp_lookup_returns_none_on_real_kb(self):
        assert _lookup_cve("snmp", "", None, kb_entries=_load_entries()) is None

    def test_misconfig_snmp_detection_still_fires(self):
        finding = _make_finding("snmp", "", port=161, module="udp_scan")
        result = _check_snmp_exposed(
            {(finding.target_ip, "udp", 161): finding}, "192.168.1.1", "session-test"
        )
        assert result is not None
        assert RULE_SNMP_EXPOSED in result.module
        assert result.severity == Severity.MEDIUM

    def test_snmp_explanation_still_present(self):
        rules = json.loads(VULN_PATH.read_text(encoding="utf-8"))["rules"]
        assert "snmp_exposed" in rules
        assert rules["snmp_exposed"]["what"]
        assert rules["snmp_exposed"]["attack"]
        assert rules["snmp_exposed"]["defense"]


# ---------------------------------------------------------------------------
# OpenSSH: two distinct entries and Phase 1 aggregation non-regression
# ---------------------------------------------------------------------------

class TestOpensshEntries:
    def test_two_openssh_entries_remain_distinct(self):
        entries = [
            e for e in _load_entries()
            if e.get("service") == "ssh" and e.get("product") == "OpenSSH"
        ]
        assert len(entries) == 2
        ranges = {(e["version_gte"], e["version_lte"]) for e in entries}
        assert ranges == {("5.0", "7.4"), ("1.0", "6.6")}

    def test_ranges_are_not_merged(self):
        entries = _load_entries()
        assert not any(
            e.get("service") == "ssh"
            and e.get("version_gte") == "1.0"
            and e.get("version_lte") == "7.4"
            for e in entries
        )

    def test_openssh_60_returns_five_cve_refs(self):
        results = enrich_findings(
            [_make_finding("ssh", "OpenSSH 6.0")]
        )
        refs = results[0].cve_refs
        assert refs == [
            "CVE-2016-6515",
            "CVE-2016-10009",
            "CVE-2016-10010",
            "CVE-2014-2532",
            "CVE-2014-1692",
        ]
        assert len(refs) == len(set(refs))

    def test_openssh_60_max_severity_and_cvss(self):
        results = enrich_findings(
            [_make_finding("ssh", "OpenSSH 6.0")]
        )
        assert results[0].severity == Severity.HIGH
        assert results[0].cvss_score == 7.8
        assert results[0].risk_score is None


# ---------------------------------------------------------------------------
# Verified version ranges (dnsmasq, nginx, Apache, MySQL)
# ---------------------------------------------------------------------------

class TestDnsmasqRange:
    """NVD: both CVEs affect dnsmasq before 2.78 (CPE <= 2.77).
    CHANGELOG 2.78 confirms the fix. No lower bound is documented; 2.0 is a
    conservative, unverified lower guard kept to avoid widening the range.
    """

    def test_entry_bounds(self):
        entry = _entry(_load_entries(), "domain", "dnsmasq")
        assert entry["version_gte"] == "2.0"
        assert entry["version_lte"] == "2.77"
        assert entry["cve_refs"] == ["CVE-2017-14491", "CVE-2017-14492"]

    def test_277_matches_both_cves(self):
        result = _lookup_cve(
            "domain", "dnsmasq 2.77", "2.77", kb_entries=_load_entries()
        )
        assert result is not None
        assert result["cve_refs"] == ["CVE-2017-14491", "CVE-2017-14492"]

    def test_278_fixed_version_does_not_match(self):
        result = _lookup_cve(
            "domain", "dnsmasq 2.78", "2.78", kb_entries=_load_entries()
        )
        assert result is None

    def test_279_does_not_match(self):
        result = _lookup_cve(
            "domain", "dnsmasq 2.79", "2.79", kb_entries=_load_entries()
        )
        assert result is None

    def test_below_kept_lower_guard_does_not_match(self):
        result = _lookup_cve(
            "domain", "dnsmasq 1.9", "1.9", kb_entries=_load_entries()
        )
        assert result is None


class TestNginxRange:
    """nginx advisory: both CVEs affect 1.9.5-1.15.5, fixed in 1.15.6 and
    1.14.1. The single-range entry covers the stable branch 1.9.5-1.14.0.
    The 1.15.0-1.15.5 mainline branch is a documented limitation.
    Phase 2B adds a separate CVE-2023-44487 nginx entry; these tests stay
    scoped to the Phase 2A entry (CVE-2018-16843, CVE-2018-16844).
    """

    def _entry_2018(self):
        matches = [
            e for e in _load_entries()
            if e.get("service") == "http"
            and e.get("product") == "nginx"
            and "CVE-2018-16843" in e.get("cve_refs", [])
        ]
        assert len(matches) == 1
        return matches[0]

    def test_entry_bounds(self):
        entry = self._entry_2018()
        assert entry["version_gte"] == "1.9.5"
        assert entry["version_lte"] == "1.14.0"
        assert entry["cve_refs"] == ["CVE-2018-16843", "CVE-2018-16844"]

    @pytest.mark.parametrize("version", ["1.9.5", "1.10.0", "1.14.0"])
    def test_affected_versions_match_both_cves(self, version):
        result = _lookup_cve(
            "http", f"nginx {version}", version, kb_entries=[self._entry_2018()]
        )
        assert result is not None
        assert set(result["cve_refs"]) == {"CVE-2018-16843", "CVE-2018-16844"}

    @pytest.mark.parametrize("version", ["1.9.4", "1.14.1", "1.15.6"])
    def test_just_outside_or_fixed_versions_do_not_match(self, version):
        result = _lookup_cve(
            "http", f"nginx {version}", version, kb_entries=[self._entry_2018()]
        )
        assert result is None


class TestApacheAndMysqlRanges:
    def _legacy_apache_entry(self, cve):
        matches = [
            e for e in _load_entries()
            if e.get("service") == "http" and e.get("cve_refs") == [cve]
        ]
        assert len(matches) == 1
        return matches[0]

    def test_apache_2450_matches_only_cve_2021_42013_entry(self):
        result = _lookup_cve(
            "http", "Apache httpd 2.4.50", "2.4.50",
            kb_entries=[self._legacy_apache_entry("CVE-2021-42013")],
        )
        assert result is not None
        assert result["cve_refs"] == ["CVE-2021-42013"]

    def test_apache_2451_fixed_does_not_match(self):
        result = _lookup_cve(
            "http", "Apache httpd 2.4.51", "2.4.51",
            kb_entries=[self._legacy_apache_entry("CVE-2021-42013")],
        )
        assert result is None

    def test_apache_2449_still_matches_cve_2021_41773(self):
        result = _lookup_cve(
            "http", "Apache httpd 2.4.49", "2.4.49",
            kb_entries=[self._legacy_apache_entry("CVE-2021-41773")],
        )
        assert result is not None
        assert result["cve_refs"] == ["CVE-2021-41773"]

    def test_mysql_5632_matches_both_cves(self):
        result = _lookup_cve(
            "mysql", "MySQL 5.6.32", "5.6.32", kb_entries=_load_entries()
        )
        assert result is not None
        assert result["cve_refs"] == ["CVE-2016-6662", "CVE-2016-6664"]
        assert result["severity"] == "critical"
        assert result["cvss_score"] == 9.8

    def test_mysql_5633_matches_only_cve_2016_6662(self):
        result = _lookup_cve(
            "mysql", "MySQL 5.6.33", "5.6.33", kb_entries=_load_entries()
        )
        assert result is not None
        assert result["cve_refs"] == ["CVE-2016-6662"]

    def test_mysql_5634_does_not_match(self):
        result = _lookup_cve(
            "mysql", "MySQL 5.6.34", "5.6.34", kb_entries=_load_entries()
        )
        assert result is None

    def test_mysql_5635_does_not_match(self):
        result = _lookup_cve(
            "mysql", "MySQL 5.6.35", "5.6.35", kb_entries=_load_entries()
        )
        assert result is None

    def test_cvss_and_severity_are_coherent_for_corrected_entries(self):
        entries = _load_entries()
        dnsmasq = _entry(entries, "domain", "dnsmasq")
        assert (dnsmasq["cvss_score"], dnsmasq["severity"]) == (9.8, "critical")
        nginx_entries = _entries(entries, "http", "nginx")
        assert len(nginx_entries) == 2
        nginx = next(
            e for e in nginx_entries if "CVE-2018-16843" in e["cve_refs"]
        )
        assert (nginx["cvss_score"], nginx["severity"]) == (7.5, "high")
        mysql_entries = [
            e for e in entries
            if e.get("service") == "mysql" and e.get("product") == "MySQL"
        ]
        assert len(mysql_entries) == 2
        by_cve = {e["cve_refs"][0]: e for e in mysql_entries}
        assert (by_cve["CVE-2016-6662"]["cvss_score"], by_cve["CVE-2016-6662"]["severity"]) == (9.8, "critical")
        assert (by_cve["CVE-2016-6664"]["cvss_score"], by_cve["CVE-2016-6664"]["severity"]) == (7.0, "high")
