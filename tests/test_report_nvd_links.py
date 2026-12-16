"""Tests for NVD links in generated HTML reports (CVE-SAFETY-01 Phase 3)."""

import html as html_lib
import re
import socket

import pytest

import core.database as db
from core.finding import (
    Category,
    Confidence,
    Evidence,
    Exposure,
    Finding,
    FindingStatus,
    Severity,
)
from reports.generator import _cve_nvd_link, generate_report


SESSION = "session-nvd-link-test"
NVD_BASE = "https://nvd.nist.gov/vuln/detail/"


@pytest.fixture(autouse=True)
def patch_db_path(tmp_path, monkeypatch):
    def mock_get_db_path(session_id: str):
        d = tmp_path / ".netlab" / "sessions"
        d.mkdir(parents=True, exist_ok=True)
        return d / f"{session_id}.db"

    monkeypatch.setattr(db, "get_db_path", mock_get_db_path)
    db.init_db(SESSION)
    db.save_session(SESSION, target="192.168.1.0/24", profile="normal")


def _finding(cve_refs):
    return Finding(
        session_id=SESSION,
        module="tcp_scan",
        target_ip="192.168.1.30",
        target_port=80,
        target_service="http",
        service_version="Apache httpd 2.4.59",
        severity=Severity.HIGH,
        confidence=Confidence.CONFIRMED,
        exposure=Exposure.INTERNAL,
        category=Category.SERVICE,
        evidence=Evidence(raw="80/tcp open http", command="nmap -sV"),
        cve_refs=cve_refs,
        status=FindingStatus.OPEN,
    )


def _render(tmp_path, cve_refs=None):
    if cve_refs is not None:
        db.save_finding(_finding(cve_refs))
    output = tmp_path / "report.html"
    assert generate_report(SESSION, "html", str(output)) is True
    return output.read_text(encoding="utf-8")


def test_valid_cve_becomes_nvd_link(tmp_path):
    content = _render(tmp_path, ["CVE-2024-38475"])
    expected = f'href="{NVD_BASE}CVE-2024-38475"'
    assert expected in content
    anchor = re.search(
        r'<a class="cve-tag cve-link"[^>]*>CVE-2024-38475</a>', content
    )
    assert anchor, "valid CVE must render as a readable link"
    tag = anchor.group(0)
    assert 'target="_blank"' in tag
    assert 'rel="noopener noreferrer"' in tag


def test_multiple_cves_each_get_their_own_link(tmp_path):
    cves = ["CVE-2024-38475", "CVE-2023-44487", "CVE-2026-130807"]
    content = _render(tmp_path, cves)
    positions = []
    for cve in cves:
        fragment = (
            f'<a class="cve-tag cve-link" href="{NVD_BASE}{cve}" '
            f'target="_blank" rel="noopener noreferrer">{cve}</a>'
        )
        assert fragment in content
        positions.append(content.index(fragment))
    assert positions == sorted(positions)


def test_invalid_identifiers_are_not_links(tmp_path):
    invalid = ["CVE-24-1", "CVE-2024-12", "CVE-2024-ABCD", "not-a-cve", ""]
    content = _render(tmp_path, invalid)
    for value in invalid:
        if value:
            assert f"{NVD_BASE}{value}" not in content
            assert f'<span class="cve-tag">{html_lib.escape(value)}</span>' in content
    assert "CVE-2024-123" not in content
    assert NVD_BASE not in content


def test_report_without_cve_has_no_nvd_link(tmp_path):
    content = _render(tmp_path, None)
    assert "No findings" in content
    assert NVD_BASE not in content


def test_special_html_content_is_escaped(tmp_path):
    payloads = [
        '"><script>alert(1)</script>',
        "CVE-2024-38475\"><img src=x onerror=alert(1)>",
        "<b>CVE-2024-38475</b>",
    ]
    content = _render(tmp_path, payloads)
    assert "<script>alert(1)</script>" not in content
    assert "<img src=x onerror" not in content
    assert "<b>CVE-2024-38475</b>" not in content
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in content
    assert NVD_BASE not in content


def test_other_report_content_unchanged_with_cve(tmp_path):
    content = _render(tmp_path, ["CVE-2023-44487"])
    assert "<!DOCTYPE html>" in content
    assert "Apache httpd 2.4.59" in content
    assert "192.168.1.30" in content
    assert "Security Findings" in content


def test_report_generation_makes_no_network_call(tmp_path, monkeypatch):
    def blocked(*args, **kwargs):
        raise AssertionError("network access attempted during report generation")

    monkeypatch.setattr(socket, "socket", blocked)
    monkeypatch.setattr(socket, "create_connection", blocked)
    content = _render(tmp_path, ["CVE-2020-9273"])
    assert f"{NVD_BASE}CVE-2020-9273" in content


def test_helper_returns_escaped_span_for_invalid_value():
    rendered = str(_cve_nvd_link("<script>x</script>"))
    assert rendered == '<span class="cve-tag">&lt;script&gt;x&lt;/script&gt;</span>'


@pytest.mark.parametrize(
    "cve",
    ["CVE-2017-0144", "CVE-2024-38475", "CVE-2026-137827", "CVE-2023-123456"],
)
def test_helper_accepts_valid_cve_ids(cve):
    rendered = str(_cve_nvd_link(cve))
    assert rendered == (
        f'<a class="cve-tag cve-link" href="{NVD_BASE}{cve}" '
        f'target="_blank" rel="noopener noreferrer">{cve}</a>'
    )
