"""Permanent tests for the seven CVE-SAFETY-01 Phase 2B entries.

Covers:
- positive detection for each CVE (product, version in range, own ref, score)
- negative detection (out-of-range, fixed versions, wrong product/service)
- applicability warnings and no claim of confirmed exploitation
- separate entries (no grouping) and provenance coverage for the seven CVEs
"""

import json
from pathlib import Path

import pytest

from core.finding import (
    Category,
    Confidence,
    Evidence,
    Finding,
    Severity,
)
from detect.service_detection import _lookup_cve, enrich_findings


KB_PATH = Path(__file__).parent.parent / "knowledge" / "cve_db.json"

PHASE2B_CVES = [
    "CVE-2026-137827",
    "CVE-2026-130807",
    "CVE-2024-38475",
    "CVE-2024-39573",
    "CVE-2023-44487",
    "CVE-2023-42115",
    "CVE-2020-9273",
]


def _load_entries():
    return json.loads(KB_PATH.read_text(encoding="utf-8"))["entries"]


def _entry_for(cve):
    matches = [e for e in _load_entries() if cve in e.get("cve_refs", [])]
    assert len(matches) == 1, f"expected one entry for {cve}, got {len(matches)}"
    return matches[0]


def _make_finding(service, service_version, port=80, confidence=Confidence.CONFIRMED):
    return Finding(
        session_id="session-test",
        module="tcp_scan",
        target_ip="192.168.1.1",
        target_port=port,
        target_service=service,
        service_version=service_version,
        category=Category.SERVICE,
        severity=Severity.INFO,
        confidence=confidence,
        evidence=Evidence(raw="<port/>", command="nmap -sV"),
    )


# ---------------------------------------------------------------------------
# Structure: seven separate entries, provenance
# ---------------------------------------------------------------------------

class TestPhase2BEntries:
    def test_each_phase2b_cve_has_its_own_entry(self):
        entries = _load_entries()
        for cve in PHASE2B_CVES:
            matches = [e for e in entries if cve in e.get("cve_refs", [])]
            assert len(matches) == 1, cve
            assert matches[0]["cve_refs"] == [cve], f"{cve} must not be grouped"

    def test_no_entry_groups_two_phase2b_cves(self):
        for entry in _load_entries():
            refs = [c for c in entry.get("cve_refs", []) if c in PHASE2B_CVES]
            assert len(refs) <= 1

    def test_existing_phase2a_entries_are_preserved(self):
        entries = _load_entries()
        assert len(entries) == 18
        refs_by_cve = {
            cve
            for entry in entries
            for cve in entry.get("cve_refs", [])
        }
        for cve in [
            "CVE-2016-6515",
            "CVE-2017-0144",
            "CVE-2021-41773",
            "CVE-2021-42013",
            "CVE-2018-16843",
            "CVE-2011-2523",
            "CVE-2017-14491",
            "CVE-2019-0708",
            "CVE-2016-6662",
            "CVE-2016-6664",
        ]:
            assert cve in refs_by_cve

    def test_phase2b_provenance_covers_own_cve(self):
        for cve in PHASE2B_CVES:
            entry = _entry_for(cve)
            assert entry["source"].strip()
            assert isinstance(entry["source_url"], list) and entry["source_url"]
            assert all(u.startswith("https://") for u in entry["source_url"])
            assert cve in " ".join(entry["source_url"])
            assert entry["last_verified"] == "2026-12-16"

    def test_each_entry_has_own_cvss_and_severity(self):
        expected = {
            "CVE-2026-137827": (9.8, "critical"),
            "CVE-2026-130807": (9.8, "critical"),
            "CVE-2024-38475": (9.1, "critical"),
            "CVE-2024-39573": (7.5, "high"),
            "CVE-2023-44487": (7.5, "high"),
            "CVE-2023-42115": (9.8, "critical"),
            "CVE-2020-9273": (8.8, "high"),
        }
        for cve, (score, severity) in expected.items():
            entry = _entry_for(cve)
            assert entry["cvss_score"] == score
            assert entry["severity"] == severity


# ---------------------------------------------------------------------------
# Positive detection
# ---------------------------------------------------------------------------

class TestPositiveDetection:
    @pytest.mark.parametrize(
        "cve,service,banner,version",
        [
            ("CVE-2026-137827", "http", "Apache httpd 2.4.65", "2.4.65"),
            ("CVE-2026-130807", "http", "Apache httpd 2.4.65", "2.4.65"),
            ("CVE-2024-38475", "http", "Apache httpd 2.4.59", "2.4.59"),
            ("CVE-2024-39573", "http", "Apache httpd 2.4.59", "2.4.59"),
            ("CVE-2023-44487", "http", "nginx 1.24.0", "1.24.0"),
            ("CVE-2023-42115", "smtp", "220 host ESMTP Exim 4.95", "4.95"),
        ],
    )
    def test_entry_matches_own_banner(self, cve, service, banner, version):
        entry = _entry_for(cve)
        result = _lookup_cve(
            service, banner, version, kb_entries=[entry]
        )
        assert result is not None
        assert result["cve_refs"] == [cve]
        assert result["cvss_score"] == entry["cvss_score"]
        assert result["severity"] == entry["severity"]

    def test_apache_2455_real_kb_aggregates_new_entries(self):
        result = _lookup_cve("http", "Apache httpd 2.4.55", "2.4.55")
        assert result is not None
        for cve in PHASE2B_CVES[:4]:
            assert cve in result["cve_refs"]
        assert result["severity"] == "critical"
        assert result["cvss_score"] == 9.8

    def test_apache_2465_real_kb_returns_only_2026_entries(self):
        result = _lookup_cve("http", "Apache httpd 2.4.65", "2.4.65")
        assert result is not None
        assert "CVE-2026-137827" in result["cve_refs"]
        assert "CVE-2026-130807" in result["cve_refs"]
        assert "CVE-2024-38475" not in result["cve_refs"]
        assert "CVE-2024-39573" not in result["cve_refs"]

    def test_nginx_124_real_kb_returns_rapid_reset(self):
        result = _lookup_cve("http", "nginx 1.24.0", "1.24.0")
        assert result is not None
        assert "CVE-2023-44487" in result["cve_refs"]
        assert result["severity"] == "high"
        assert result["cvss_score"] == 7.5

    def test_exim_finding_enriched(self):
        finding = _make_finding("smtp", "220 host ESMTP Exim 4.95", port=25)
        results = enrich_findings([finding])
        assert results[0].cve_refs == ["CVE-2023-42115"]
        assert results[0].severity == Severity.CRITICAL
        assert results[0].cvss_score == 9.8

    def test_proftpd_entry_preserved_with_documented_reserve(self):
        entry = _entry_for("CVE-2020-9273")
        assert entry["service"] == "ftp"
        assert entry["product"] == "ProFTPD"
        assert entry["version_gte"] == "1.3.7"
        assert entry["version_lte"] == "1.3.7"
        assert entry["requires_version_confirmation"] is True
        assert "1.3.7" in entry["not_affected_versions"]
        assert entry["cvss_score"] == 8.8 and entry["severity"] == "high"
        description = entry["description"]
        for keyword in ("1.3.7rc3", "1.3.6c", "2020-07-21", "DOCUMENTED RESERVE"):
            assert keyword in description

    def test_proftpd_exact_137_finding_is_not_enriched(self):
        entry = _entry_for("CVE-2020-9273")
        assert _lookup_cve(
            "ftp", "ProFTPD 1.3.7", "1.3.7", kb_entries=[entry]
        ) is None
        finding = _make_finding(
            "ftp", "220 ProFTPD 1.3.7 Server (ProFTPD)", port=21
        )
        results = enrich_findings([finding])
        assert results[0].cve_refs == []
        assert results[0].severity == Severity.INFO


# ---------------------------------------------------------------------------
# Negative detection: boundaries and fixed versions
# ---------------------------------------------------------------------------

class TestNegativeDetection:
    @pytest.mark.parametrize(
        "cve,service,version,matches",
        [
            ("CVE-2026-137827", "http", "2.4.16", False),
            ("CVE-2026-137827", "http", "2.4.17", True),
            ("CVE-2026-137827", "http", "2.4.71", True),
            ("CVE-2026-137827", "http", "2.4.72", False),
            ("CVE-2026-130807", "http", "2.4.16", False),
            ("CVE-2026-130807", "http", "2.4.17", True),
            ("CVE-2026-130807", "http", "2.4.71", True),
            ("CVE-2026-130807", "http", "2.4.72", False),
            ("CVE-2024-38475", "http", "2.3.99", False),
            ("CVE-2024-38475", "http", "2.4.0", True),
            ("CVE-2024-38475", "http", "2.4.59", True),
            ("CVE-2024-38475", "http", "2.4.60", False),
            ("CVE-2024-39573", "http", "2.3.99", False),
            ("CVE-2024-39573", "http", "2.4.0", True),
            ("CVE-2024-39573", "http", "2.4.59", True),
            ("CVE-2024-39573", "http", "2.4.60", False),
            ("CVE-2023-44487", "http", "1.9.4", False),
            ("CVE-2023-44487", "http", "1.9.5", True),
            ("CVE-2023-44487", "http", "1.25.2", True),
            ("CVE-2023-44487", "http", "1.25.3", False),
            ("CVE-2023-42115", "smtp", "4.95", True),
            ("CVE-2023-42115", "smtp", "4.96.0", True),
            ("CVE-2023-42115", "smtp", "4.96.1", False),
            ("CVE-2023-42115", "smtp", "4.97", False),
            ("CVE-2020-9273", "ftp", "1.3.6", False),
            ("CVE-2020-9273", "ftp", "1.3.7", False),
            ("CVE-2020-9273", "ftp", "1.3.7rc3", False),
            ("CVE-2020-9273", "ftp", "1.3.8", False),
        ],
    )
    def test_range_boundaries(self, cve, service, version, matches):
        entry = _entry_for(cve)
        banner = f"{entry['product']} {version}"
        result = _lookup_cve(service, banner, version, kb_entries=[entry])
        if matches:
            assert result is not None
            assert result["cve_refs"] == [cve]
        else:
            assert result is None

    def test_apache_2472_fixed_real_kb_has_no_phase2b_apache_cve(self):
        result = _lookup_cve("http", "Apache httpd 2.4.72", "2.4.72")
        refs = set(result["cve_refs"]) if result else set()
        assert refs.isdisjoint(set(PHASE2B_CVES[:4]))

    def test_apache_2460_has_no_38475_or_39573(self):
        result = _lookup_cve("http", "Apache httpd 2.4.60", "2.4.60")
        assert result is not None
        assert "CVE-2024-38475" not in result["cve_refs"]
        assert "CVE-2024-39573" not in result["cve_refs"]
        assert "CVE-2026-137827" in result["cve_refs"]
        assert "CVE-2026-130807" in result["cve_refs"]

    def test_nginx_1253_fixed_real_kb_no_phase2b_cve(self):
        result = _lookup_cve("http", "nginx 1.25.3", "1.25.3")
        refs = set(result["cve_refs"]) if result else set()
        assert "CVE-2023-44487" not in refs

    def test_exim_4961_fixed_real_kb(self):
        result = _lookup_cve("smtp", "Exim 4.96.1", "4.96.1")
        assert result is None

    def test_proftpd_137_and_138_real_kb_do_not_match(self):
        assert _lookup_cve("ftp", "ProFTPD 1.3.7", "1.3.7") is None
        assert _lookup_cve("ftp", "ProFTPD 1.3.8", "1.3.8") is None
        assert _lookup_cve("ftp", "ProFTPD 1.3.7rc3", "1.3.7rc3") is None

    @pytest.mark.parametrize(
        "service,product,banner,version",
        [
            ("smtp", "Postfix", "Postfix 3.5", "3.5"),
            ("ftp", "vsftpd", "vsftpd 2.3.4", "2.3.4"),
            ("http", "nginx", "nginx 1.24.0", "1.24.0"),
            ("http", "Apache httpd", "Apache httpd 2.4.65", "2.4.65"),
        ],
    )
    def test_cross_product_no_false_match(self, service, product, banner, version):
        # Exim entry must not match non-Exim; ProFTPD must not match vsftpd;
        # nginx must not match Apache entries and vice versa.
        results = []
        for cve in PHASE2B_CVES:
            entry = _entry_for(cve)
            if product.lower() not in entry["product"].lower():
                result = _lookup_cve(
                    service, banner, version, kb_entries=[entry]
                )
                assert result is None, f"{cve} falsely matched {banner}"
        results.append(True)
        assert results

    def test_wrong_service_does_not_match_smtp_or_ftp_entries(self):
        exim = _entry_for("CVE-2023-42115")
        proftpd = _entry_for("CVE-2020-9273")
        assert _lookup_cve("http", "Exim 4.95", "4.95", kb_entries=[exim]) is None
        assert _lookup_cve("http", "ProFTPD 1.3.7", "1.3.7", kb_entries=[proftpd]) is None
        assert _lookup_cve("domain", "Exim 4.95", "4.95", kb_entries=[exim]) is None
        assert _lookup_cve("domain", "ProFTPD 1.3.7", "1.3.7", kb_entries=[proftpd]) is None

    def test_missing_version_does_not_match_phase2b_entries(self):
        for cve in PHASE2B_CVES:
            entry = _entry_for(cve)
            result = _lookup_cve(
                entry["service"], entry["product"], None, kb_entries=[entry]
            )
            if cve == "CVE-2020-9273":
                # The entry requires version confirmation: a versionless banner
                # stays POSSIBLE with the Phase 1 warning and is never CONFIRMED.
                assert result is not None
                enriched = enrich_findings(
                    [_make_finding("ftp", "ProFTPD", port=21)]
                )[0]
                assert enriched.confidence == Confidence.POSSIBLE
                assert "APPLICABILITY UNKNOWN — NOT CONFIRMED" in enriched.evidence.raw
                continue
            assert result is None, cve


# ---------------------------------------------------------------------------
# Applicability wording and confidence
# ---------------------------------------------------------------------------

class TestApplicability:
    @pytest.mark.parametrize(
        "cve,keywords",
        [
            ("CVE-2026-137827", ["HTTP/2", "reverse DNS", "NOT CONFIRMED"]),
            ("CVE-2026-130807", ["mod_ssl", "HTTP/2", "NOT CONFIRMED"]),
            ("CVE-2024-38475", ["mod_rewrite", "backreference", "NOT CONFIRMED"]),
            ("CVE-2024-39573", ["mod_proxy", "RewriteRule", "NOT CONFIRMED"]),
            ("CVE-2023-44487", ["HTTP/2", "keepalive_requests", "NOT CONFIRMED"]),
            ("CVE-2023-42115", ["AUTH EXTERNAL", "EHLO", "NOT CONFIRMED"]),
            ("CVE-2020-9273", ["authenticated FTP", "data transfer", "NOT CONFIRMED"]),
        ],
    )
    def test_description_states_preconditions_and_unknown_applicability(
        self, cve, keywords
    ):
        description = _entry_for(cve)["description"]
        assert "APPLICABILITY UNKNOWN — NOT CONFIRMED" in description
        for keyword in keywords:
            assert keyword.lower() in description.lower(), (cve, keyword)
        assert "exploitation confirmed" not in description.lower()
        assert "exploit confirmed" not in description.lower()

    def test_possible_confidence_only_becomes_probable(self):
        for cve, service, banner, version, port in [
            ("CVE-2023-44487", "http", "nginx 1.24.0", "1.24.0", 80),
            ("CVE-2023-42115", "smtp", "220 host ESMTP Exim 4.95", "4.95", 25),
        ]:
            finding = _make_finding(
                service, banner, port=port, confidence=Confidence.POSSIBLE
            )
            result = enrich_findings([finding])[0]
            assert result.confidence == Confidence.PROBABLE
            assert result.confidence != Confidence.CONFIRMED
            assert cve in result.cve_refs

    def test_findings_keep_risk_score_none(self):
        for service, banner, port in [
            ("http", "Apache httpd 2.4.65", 80),
            ("smtp", "220 host ESMTP Exim 4.95", 25),
        ]:
            result = enrich_findings([_make_finding(service, banner, port=port)])[0]
            assert result.risk_score is None

    def test_no_evidence_label_claimed_for_exact_banner(self):
        # Phase 1 only adds the label when version confirmation is required
        # and the version is ambiguous/missing. Phase 2B does not change the
        # engine, so exact banners stay without a fabricated confirmation.
        finding = _make_finding("http", "nginx 1.24.0")
        result = enrich_findings([finding])[0]
        assert "confirmed exploitation" not in result.evidence.raw.lower()
