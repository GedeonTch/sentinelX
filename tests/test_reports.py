"""
tests/test_reports.py — Unit tests for reports/generator.py

Strategy:
- All tests use a tmp_path DB — no real session on disk
- HTML and JSON output written to tmp_path
- Tests verify: file created, scoring formula present, logo reference present,
  severity badges, session info, CVE refs, Finding details in HTML
- JSON: valid JSON, findings array, scoring formula key
- Invariants: no business logic in generator (no score calculation)
"""

import html as html_lib
import json
import re
import shutil
import subprocess
import pytest
from html.parser import HTMLParser
from pathlib import Path
from unittest.mock import patch

import core.database as db
from core.finding import (
    Finding, Evidence, Explanation,
    Severity, Category, Confidence, Exposure, FindingStatus,
)
from core.risk_scorer import FORMULA_DESCRIPTION
from reports import generator as report_generator
import cli
from reports.generator import (
    generate_report,
    _count_by_severity,
    _compute_worst_current_threat,
    _compute_highest_severity,
    _compute_targets_with_open_findings,
    _compute_priority_target,
    _compute_main_open_problems,
    _build_findings_by_host,
)


SESSION = "session-report-test"


@pytest.fixture(autouse=True)
def patch_db_path(tmp_path, monkeypatch):
    def mock_get_db_path(session_id: str):
        d = tmp_path / ".netlab" / "sessions"
        d.mkdir(parents=True, exist_ok=True)
        return d / f"{session_id}.db"
    monkeypatch.setattr(db, "get_db_path", mock_get_db_path)
    db.init_db(SESSION)
    db.save_session(SESSION, target="192.168.1.0/24", profile="normal")


def make_finding(
    severity=Severity.HIGH,
    cve_refs=None,
    risk_score=None,
    explanation=None,
    module="tcp_scan",
    target_ip="192.168.1.26",
    target_port=445,
    target_service="microsoft-ds",
    service_version="Microsoft Windows Server 2019",
    category=Category.SERVICE,
    evidence=None,
) -> Finding:
    return Finding(
        session_id=SESSION,
        module=module,
        target_ip=target_ip,
        target_port=target_port,
        target_service=target_service,
        service_version=service_version,
        severity=severity,
        confidence=Confidence.CONFIRMED,
        exposure=Exposure.INTERNAL,
        category=category,
        evidence=evidence or Evidence(
            raw="PORT 445/tcp open microsoft-ds",
            command=f"nmap -sV {target_ip}",
        ),
        cve_refs=cve_refs or ["CVE-2017-0144"],
        cvss_score=9.3,
        risk_score=risk_score,
        explanation=explanation,
        status=FindingStatus.OPEN,
    )


# ---------------------------------------------------------------------------
# JSON report
# ---------------------------------------------------------------------------

class TestJsonReport:
    def test_creates_json_file(self, tmp_path):
        output = tmp_path / "report.json"
        result = generate_report(SESSION, "json", str(output))
        assert result is True
        assert output.exists()

    def test_json_is_valid(self, tmp_path):
        output = tmp_path / "report.json"
        generate_report(SESSION, "json", str(output))
        data = json.loads(output.read_text())
        assert isinstance(data, dict)

    def test_json_contains_findings_array(self, tmp_path):
        db.save_finding(make_finding())
        output = tmp_path / "report.json"
        generate_report(SESSION, "json", str(output))
        data = json.loads(output.read_text())
        assert "findings" in data
        assert isinstance(data["findings"], list)

    def test_json_findings_count_matches(self, tmp_path):
        db.save_finding(make_finding())
        db.save_finding(make_finding(severity=Severity.CRITICAL, target_port=3389))
        output = tmp_path / "report.json"
        generate_report(SESSION, "json", str(output))
        data = json.loads(output.read_text())
        assert data["findings_count"] == 2
        assert len(data["findings"]) == 2

    def test_json_contains_scoring_formula(self, tmp_path):
        output = tmp_path / "report.json"
        generate_report(SESSION, "json", str(output))
        data = json.loads(output.read_text())
        assert "scoring_formula" in data
        assert "risk_score" in data["scoring_formula"]
        assert "Global Risk Score" not in data["scoring_formula"]

    def test_json_distinguishes_current_and_historical_state(self, tmp_path):
        open_finding = make_finding(risk_score=80.0)
        verified = make_finding(risk_score=90.0, target_ip="192.168.1.27")
        verified.status = FindingStatus.VERIFIED
        observation = make_finding(
            module="device_fingerprint", target_ip="192.168.1.28", target_port=None,
        )
        db.save_finding(open_finding)
        db.save_finding(verified)
        db.save_finding(observation)

        output = tmp_path / "report.json"
        assert generate_report(SESSION, "json", str(output)) is True
        data = json.loads(output.read_text())

        assert data["findings_count"] == 3
        assert data["summary"] == {
            "total_findings": 3,
            "open_findings": 1,
            "verified_findings": 1,
            "inventory_observations": 1,
            "worst_current_threat": 80.0,
        }
        by_ip = {item["target_ip"]: item for item in data["findings"]}
        assert by_ip["192.168.1.26"]["current_risk_score"] == 80.0
        assert by_ip["192.168.1.27"]["current_risk_score"] is None
        assert by_ip["192.168.1.27"]["risk_scope"] == "historical_only"
        assert by_ip["192.168.1.27"]["cvss_score"] == 9.3
        assert by_ip["192.168.1.28"]["kind"] == "observation"

    def test_json_contains_session_info(self, tmp_path):
        db.close_session(SESSION, status="completed", discover_status="EMPTY")
        output = tmp_path / "report.json"
        generate_report(SESSION, "json", str(output))
        data = json.loads(output.read_text())
        assert "session" in data
        assert data["session"]["target"] == "192.168.1.0/24"
        assert data["session"]["discover_status"] == "EMPTY"

    def test_json_preserves_null_discover_status_for_legacy_session(self, tmp_path):
        output = tmp_path / "report.json"
        generate_report(SESSION, "json", str(output))
        data = json.loads(output.read_text())
        assert data["session"]["discover_status"] is None

    def test_json_contains_cve_refs(self, tmp_path):
        db.save_finding(make_finding(cve_refs=["CVE-2017-0144", "CVE-2017-0145"]))
        output = tmp_path / "report.json"
        generate_report(SESSION, "json", str(output))
        data = json.loads(output.read_text())
        cves = data["findings"][0]["cve_refs"]
        assert "CVE-2017-0144" in cves

    def test_json_contains_generated_at(self, tmp_path):
        output = tmp_path / "report.json"
        generate_report(SESSION, "json", str(output))
        data = json.loads(output.read_text())
        assert "report_generated_at" in data

    def test_invalid_format_returns_false(self, tmp_path):
        output = tmp_path / "report.pdf"
        result = generate_report(SESSION, "pdf", str(output))
        assert result is False

    def test_unknown_session_returns_false(self, tmp_path):
        output = tmp_path / "report.json"
        result = generate_report("nonexistent-session", "json", str(output))
        assert result is False


# ---------------------------------------------------------------------------
# HTML report
# ---------------------------------------------------------------------------

class TestHtmlReport:
    def test_creates_html_file(self, tmp_path):
        output = tmp_path / "report.html"
        result = generate_report(SESSION, "html", str(output))
        assert result is True
        assert output.exists()

    def test_html_contains_doctype(self, tmp_path):
        output = tmp_path / "report.html"
        generate_report(SESSION, "html", str(output))
        content = output.read_text()
        assert "<!DOCTYPE html>" in content

    def test_html_contains_sentinelx_branding(self, tmp_path):
        output = tmp_path / "report.html"
        generate_report(SESSION, "html", str(output))
        content = output.read_text()
        assert "SentinelX" in content or "SENTINELX" in content

    def test_html_contains_logo_reference(self, tmp_path):
        output = tmp_path / "report.html"
        generate_report(SESSION, "html", str(output))
        content = output.read_text()
        assert "SentinelleX.png" in content

    def test_logo_copied_to_output_dir(self, tmp_path):
        output = tmp_path / "report.html"
        generate_report(SESSION, "html", str(output))
        logo = tmp_path / "SentinelleX.png"
        assert logo.exists()

    def test_html_contains_scoring_formula(self, tmp_path):
        output = tmp_path / "report.html"
        generate_report(SESSION, "html", str(output))
        content = output.read_text()
        assert "risk_score" in content
        assert "confidence" in content
        assert "exposure" in content

    def test_html_contains_session_id(self, tmp_path):
        output = tmp_path / "report.html"
        generate_report(SESSION, "html", str(output))
        content = output.read_text()
        assert SESSION in content

    def test_html_contains_target(self, tmp_path):
        output = tmp_path / "report.html"
        generate_report(SESSION, "html", str(output))
        content = output.read_text()
        assert "192.168.1.0/24" in content

    @pytest.mark.parametrize("discover_status", ["OK", "EMPTY", "CANCELLED", "FAILED"])
    def test_html_shows_discovery_outcome(self, tmp_path, discover_status):
        db.close_session(SESSION, status="completed", discover_status=discover_status)
        output = tmp_path / "report.html"
        generate_report(SESSION, "html", str(output))
        content = output.read_text()
        assert "Discovery" in content
        assert discover_status in content

    def test_html_handles_legacy_null_discovery_outcome(self, tmp_path):
        output = tmp_path / "report.html"
        generate_report(SESSION, "html", str(output))
        content = output.read_text()
        assert "Discovery outcome unavailable" in content

    def test_html_shows_finding_severity(self, tmp_path):
        db.save_finding(make_finding(severity=Severity.CRITICAL))
        output = tmp_path / "report.html"
        generate_report(SESSION, "html", str(output))
        content = output.read_text()
        assert "critical" in content.lower()

    def test_html_shows_cve_refs(self, tmp_path):
        db.save_finding(make_finding(cve_refs=["CVE-2017-0144"]))
        output = tmp_path / "report.html"
        generate_report(SESSION, "html", str(output))
        content = output.read_text()
        assert "CVE-2017-0144" in content

    def test_html_shows_target_ip(self, tmp_path):
        db.save_finding(make_finding(target_ip="192.168.1.26"))
        output = tmp_path / "report.html"
        generate_report(SESSION, "html", str(output))
        content = output.read_text()
        assert "192.168.1.26" in content

    def test_html_shows_explanation_when_present(self, tmp_path):
        f = make_finding(explanation=Explanation(
            what="SMBv1 is enabled.",
            attack="EternalBlue exploitation.",
            defense="Disable SMBv1 via PowerShell: Set-SmbServerConfiguration.",
        ))
        db.save_finding(f)
        output = tmp_path / "report.html"
        generate_report(SESSION, "html", str(output))
        content = output.read_text()
        # Only defense (recommendation) should appear — not pedagogy
        assert "Set-SmbServerConfiguration" in content
        # Pedagogical what/attack must NOT appear in the professional report
        assert "SMBv1 is enabled." not in content
        assert "EternalBlue exploitation." not in content

    def test_html_shows_risk_score_when_set(self, tmp_path):
        f = make_finding(risk_score=87.5)
        db.save_finding(f)
        output = tmp_path / "report.html"
        generate_report(SESSION, "html", str(output))
        content = output.read_text()
        assert "87" in content  # current score displayed
        assert "Worst Current Threat" in content
        assert "Global Network Risk Score" not in content

    def test_html_distinguishes_open_verified_and_inventory(self, tmp_path):
        open_finding = make_finding(risk_score=80.0)
        verified = make_finding(risk_score=90.0, target_ip="192.168.1.27")
        verified.status = FindingStatus.VERIFIED
        observation = make_finding(
            module="device_fingerprint", target_ip="192.168.1.28", target_port=None,
        )
        db.save_finding(open_finding)
        db.save_finding(verified)
        db.save_finding(observation)

        output = tmp_path / "report.html"
        assert generate_report(SESSION, "html", str(output)) is True
        content = output.read_text()

        assert "open" in content
        assert "verified" in content
        assert "not current" in content
        assert "inventory observation" in content
        assert "Global Network Risk Score" not in content

    def test_html_no_findings_shows_empty_state(self, tmp_path):
        output = tmp_path / "report.html"
        generate_report(SESSION, "html", str(output))
        content = output.read_text()
        assert "No findings" in content

    def test_html_contains_legal_notice(self, tmp_path):
        output = tmp_path / "report.html"
        generate_report(SESSION, "html", str(output))
        content = output.read_text()
        assert "authorization" in content.lower() or "LEGAL" in content

    def test_html_format_case_insensitive(self, tmp_path):
        output = tmp_path / "report.html"
        result = generate_report(SESSION, "HTML", str(output))
        assert result is True
        assert output.exists()


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

class TestHelpers:
    def test_count_by_severity_empty(self):
        counts = _count_by_severity([])
        assert counts["critical"] == 0
        assert counts["high"] == 0

    def test_count_by_severity_counts_open_only(self):
        f_open = make_finding(severity=Severity.HIGH)
        f_remediated = make_finding(severity=Severity.HIGH)
        f_remediated.status = FindingStatus.REMEDIATED
        counts = _count_by_severity([f_open, f_remediated])
        assert counts["high"] == 1  # remediated not counted

    def test_count_by_severity_mixed(self):
        findings = [
            make_finding(severity=Severity.CRITICAL),
            make_finding(severity=Severity.CRITICAL),
            make_finding(severity=Severity.HIGH),
            make_finding(severity=Severity.INFO),
        ]
        counts = _count_by_severity(findings)
        assert counts["critical"] == 2
        assert counts["high"] == 1
        assert counts["info"] == 1

    def test_compute_worst_current_threat_returns_highest(self):
        f1 = make_finding(risk_score=45.0)
        f2 = make_finding(risk_score=87.5)
        f3 = make_finding(risk_score=30.0)
        score = _compute_worst_current_threat([f1, f2, f3])
        assert score == 87.5

    def test_compute_worst_current_threat_excludes_possible_confidence(self):
        """A POSSIBLE candidate is excluded; a confirmed Finding drives the score."""
        candidate = make_finding(risk_score=90.0)
        candidate.confidence = Confidence.POSSIBLE
        confirmed = make_finding(risk_score=70.0)
        assert _compute_worst_current_threat([candidate]) is None
        assert _compute_worst_current_threat([candidate, confirmed]) == 70.0

    def test_compute_worst_current_threat_excludes_non_open(self):
        f = make_finding(risk_score=90.0)
        f.status = FindingStatus.REMEDIATED
        score = _compute_worst_current_threat([f])
        assert score is None

    def test_compute_worst_current_threat_none_when_no_scored_findings(self):
        f = make_finding(risk_score=None)
        score = _compute_worst_current_threat([f])
        assert score is None

    def test_compute_worst_current_threat_ignores_inventory_observation(self):
        """An inventory observation, even with a stale score, is never the worst threat."""
        inventory = make_finding(module="device_fingerprint", severity=Severity.INFO,
                                 risk_score=5.0, target_port=None, target_service="host")
        vulnerability = make_finding(module="tcp_scan", risk_score=4.25)
        assert _compute_worst_current_threat([inventory]) is None
        assert _compute_worst_current_threat([inventory, vulnerability]) == 4.25

    def test_compute_worst_current_threat_empty_list(self):
        assert _compute_worst_current_threat([]) is None


# ---------------------------------------------------------------------------
# T20 — HTML structure, completeness indicators, interactions
#
# Helpers below read the rendered HTML. The completeness and machine states come
# from scan outcomes written by the code under test; nothing here is a real
# nmap result.
# ---------------------------------------------------------------------------

def _render(tmp_path: Path, name: str = "report.html") -> str:
    output = tmp_path / name
    assert generate_report(SESSION, "html", str(output)) is True
    return output.read_text(encoding="utf-8")


def _section(content: str, section_id: str) -> str:
    match = re.search(rf'<section id="{section_id}">(.*?)</section>', content, flags=re.S)
    assert match, f"missing section {section_id}"
    return match.group(1)


def _card(content: str, card_id: str) -> str:
    """Markup of one status card: from its id up to the next card or grid."""
    rest = content[content.index(f'id="{card_id}"'):]
    ends = [i for i in (rest.find('<div class="status-card"', 1),
                        rest.find('<div class="summary-grid">')) if i > 0]
    return rest[:min(ends)] if ends else rest


def _text(fragment: str) -> str:
    plain = re.sub(r"<[^>]+>", " ", fragment)
    return re.sub(r"\s+", " ", html_lib.unescape(plain)).strip()


def _machine_card(content: str, ip: str) -> str:
    for block in re.findall(r'<article class="machine-card">(.*?)</article>', content, flags=re.S):
        if f'>{ip}</span>' in block:
            return _text(block)
    raise AssertionError(f"no machine card for {ip}")


def _host_block(content: str, ip: str) -> str:
    match = re.search(
        rf'<article class="host-block" id="host-{re.escape(ip)}">(.*?)</article>',
        content, flags=re.S,
    )
    assert match, f"no host block for {ip}"
    return match.group(1)


def _host_subsection_html(content: str, ip: str, name: str) -> str:
    block = _host_block(content, ip)
    match = re.search(
        rf'<div class="host-subsection" data-host-section="{name}">'
        rf'(.*?)(?=<div class="host-subsection"|$)',
        block, flags=re.S,
    )
    assert match, f"no {name} subsection for {ip}"
    return match.group(1)


def _host_finding_targets(content: str, ip: str) -> list:
    security = _host_subsection_html(content, ip, "security")
    return re.findall(r'<span class="f-target">([^<]+)</span>', security)


def _device(ip: str, version: str = "Linux 5.x") -> Finding:
    """Inventory observation (device_fingerprint) for one machine."""
    return Finding(
        session_id=SESSION,
        module="device_fingerprint",
        target_ip=ip,
        target_port=None,
        target_service="host",
        service_version=version,
        severity=Severity.INFO,
        confidence=Confidence.CONFIRMED,
        exposure=Exposure.INTERNAL,
        category=Category.NETWORK,
        evidence=Evidence(raw="[ping] host up", command=f"nmap -sn {ip}"),
    )


_VOID_TAGS = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}


class _Element:
    """Element of a parsed fragment, with just enough structure to place markup."""

    def __init__(self, tag: str, attrs: dict, parent=None):
        self.tag = tag
        self.attrs = attrs
        self.parent = parent
        self.children: list = []
        self.text_parts: list = []

    @property
    def classes(self) -> list:
        return self.attrs.get("class", "").split()

    @property
    def text(self) -> str:
        return "".join(self.text_parts).strip()

    def walk(self):
        for child in self.children:
            yield child
            yield from child.walk()

    def previous_element_sibling(self):
        siblings = self.parent.children
        index = next(i for i, node in enumerate(siblings) if node is self)
        return siblings[index - 1] if index > 0 else None


def _parse_markup(fragment: str) -> _Element:
    """Parse a rendered HTML fragment; void elements such as <img> never open a level."""
    root = _Element("#fragment", {})
    stack = [root]

    class _Builder(HTMLParser):
        def handle_starttag(self, tag, attrs):
            node = _Element(tag, dict(attrs), parent=stack[-1])
            stack[-1].children.append(node)
            if tag not in _VOID_TAGS:
                stack.append(node)

        def handle_startendtag(self, tag, attrs):
            stack[-1].children.append(_Element(tag, dict(attrs), parent=stack[-1]))

        def handle_endtag(self, tag):
            for depth in range(len(stack) - 1, 0, -1):
                if stack[depth].tag == tag:
                    del stack[depth:]
                    return

        def handle_data(self, data):
            stack[-1].text_parts.append(data)

    _Builder(convert_charrefs=True).feed(fragment)
    return root


def _save_recommendations(count: int, ip: str = "192.168.1.100") -> None:
    """Save open findings that carry defense text on one machine.

    With count 0, one finding without explanation is saved instead, so there is
    no recommendation. Risk scores fall with the index: "Defense step 0." ranks first.
    """
    if count == 0:
        db.save_finding(make_finding(explanation=None, target_ip=ip))
        return
    for i in range(count):
        db.save_finding(make_finding(
            risk_score=100.0 - i,
            target_ip=ip,
            target_port=100 + i,
            explanation=Explanation(
                what=f"Problem {i}.", attack=f"Attack {i}.", defense=f"Defense step {i}.",
            ),
        ))


def _recommendations_root(content: str, ip: str = "192.168.1.100") -> _Element:
    block = re.search(
        rf'<article class="host-block" id="host-{re.escape(ip)}">(.*?)</article>',
        content, flags=re.S,
    )
    assert block, f"no host block for {ip}"
    root = _parse_markup(block.group(1))
    for node in root.walk():
        if node.attrs.get("data-host-section") == "recommendations":
            return node
    raise AssertionError(f"no recommendations subsection for {ip}")


def _toggle_buttons(root: _Element) -> list:
    return [node for node in root.walk() if node.tag == "button" and "toggle-more" in node.classes]


def _only_button(root: _Element, name: str) -> _Element:
    buttons = _toggle_buttons(root)
    assert len(buttons) == 1, f"expected one Voir plus button in {name}, found {len(buttons)}"
    return buttons[0]


def _rec_items(root: _Element) -> list:
    return [node for node in root.walk() if "rec-item" in node.classes]


def _rec_text(item: _Element, css_class: str) -> str:
    node = next(n for n in item.walk() if css_class in n.classes)
    return re.sub(r"\s+", " ", node.text)


class TestHtmlSectionsT20:

    def test_sections_are_separate_and_in_order(self, tmp_path):
        db.save_finding(_device("192.168.1.20"))
        db.save_finding(make_finding(
            target_ip="192.168.1.26", risk_score=80.0,
            explanation=Explanation(what="w", attack="a", defense="Patch SMB."),
        ))
        content = _render(tmp_path)

        order = re.findall(r'<section id="([a-z-]+)">', content)
        assert order == ["summary", "session", "machines", "by-host", "formula"]
        assert "Worst Current Threat" in _section(content, "summary")
        by_host = _section(content, "by-host")
        assert "Security Findings" in by_host
        assert "Inventory Observations" in by_host
        assert "Recommendations" in by_host

    def test_inventory_observations_stay_out_of_security_findings(self, tmp_path):
        db.save_finding(_device("192.168.1.20"))
        db.save_finding(make_finding(target_ip="192.168.1.26"))
        content = _render(tmp_path)

        security_26 = _host_subsection_html(content, "192.168.1.26", "security")
        inventory_20 = _host_subsection_html(content, "192.168.1.20", "inventory")
        assert "inventory observation" not in security_26
        assert "inventory observation" in inventory_20
        assert "192.168.1.20" not in security_26
        assert "192.168.1.26" not in inventory_20
        assert 'data-host-section="inventory"' not in _host_block(content, "192.168.1.26")

    def test_recommendations_show_defense_text_only(self, tmp_path):
        db.save_finding(make_finding(explanation=Explanation(
            what="SMBv1 is enabled.",
            attack="EternalBlue exploitation.",
            defense="Disable SMBv1.",
        )))
        content = _render(tmp_path)

        recs = _host_subsection_html(content, "192.168.1.26", "recommendations")
        assert "Disable SMBv1." in recs
        assert "SMBv1 is enabled." not in content
        assert "EternalBlue exploitation." not in content

    def test_recommendations_section_absent_without_defense_text(self, tmp_path):
        db.save_finding(make_finding(explanation=None))
        content = _render(tmp_path)
        assert 'data-host-section="recommendations"' not in content
        assert '<div class="host-subsection-title">Recommendations</div>' not in _section(
            content, "by-host",
        )

    def test_untrusted_text_is_escaped(self, tmp_path):
        db.save_finding(make_finding(service_version="<img src=x onerror=alert(1)>"))
        content = _render(tmp_path)
        assert "<img src=x onerror" not in content
        assert "&lt;img src=x onerror" in content

    def test_no_external_resources_are_loaded(self, tmp_path):
        content = _render(tmp_path)
        assert not re.search(r'(src|href)="https?://', content)
        assert "@import" not in content
        assert "<link" not in content


class TestTopFindings:

    def test_five_most_priority_first_then_voir_plus_voir_moins(self, tmp_path):
        scores = [10.0, 90.0, 50.0, 70.0, 30.0, 60.0, 20.0]
        for i, score in enumerate(scores):
            db.save_finding(make_finding(
                risk_score=score, target_port=100 + i, target_ip="192.168.1.100",
            ))
        content = _render(tmp_path)
        security = _host_subsection_html(content, "192.168.1.100", "security")

        expected_order = [
            "192.168.1.100:101",  # 90
            "192.168.1.100:103",  # 70
            "192.168.1.100:105",  # 60
            "192.168.1.100:102",  # 50
            "192.168.1.100:104",  # 30
            "192.168.1.100:106",  # 20 (hidden until Voir plus)
            "192.168.1.100:100",  # 10 (hidden until Voir plus)
        ]
        assert _host_finding_targets(content, "192.168.1.100") == expected_order
        assert "Top 5 findings" in security
        assert security.count("is-extra") == 2
        assert 'data-more="Voir plus"' in security
        assert 'data-less="Voir moins"' in security
        assert "Voir plus (2)" in security

    def test_verified_finding_never_outranks_an_open_one(self, tmp_path):
        verified = make_finding(risk_score=99.0, target_ip="192.168.1.90", target_port=446)
        verified.status = FindingStatus.VERIFIED
        db.save_finding(verified)
        db.save_finding(make_finding(risk_score=5.0, target_ip="192.168.1.90", target_port=445))
        content = _render(tmp_path)
        assert _host_finding_targets(content, "192.168.1.90") == [
            "192.168.1.90:445", "192.168.1.90:446",
        ]

    def test_no_toggle_when_five_or_fewer(self, tmp_path):
        for i in range(5):
            db.save_finding(make_finding(
                risk_score=float(i), target_port=100 + i, target_ip="192.168.1.100",
            ))
        content = _render(tmp_path)
        security = _host_subsection_html(content, "192.168.1.100", "security")
        assert 'class="toggle-more"' not in security
        assert "is-extra" not in security

    def test_details_are_collapsed_by_default(self, tmp_path):
        db.save_finding(make_finding(risk_score=50.0))
        content = _render(tmp_path)
        assert re.search(r'<details class="finding ', content)
        assert not re.search(r"<details[^>]*\bopen\b", content)


_TOGGLE_HARNESS = r"""
const vm = require('vm');
const fs = require('fs');
const [, , scriptPath, specJson] = process.argv;
const spec = JSON.parse(specJson);
const src = fs.readFileSync(scriptPath, 'utf8');

class ClassList {
  constructor(initial) { this.items = new Set(initial); }
  toggle(c) { if (this.items.has(c)) { this.items.delete(c); return false; } this.items.add(c); return true; }
  contains(c) { return this.items.has(c); }
}
const html = {
  attrs: { 'data-theme': 'dark' },
  getAttribute(n) { return this.attrs[n]; },
  setAttribute(n, v) { this.attrs[n] = v; },
};
const context = {
  document: { documentElement: html, getElementById: () => null, querySelectorAll: () => [] },
  localStorage: { getItem: () => null, setItem: () => {} },
  window: { addEventListener: () => {} },
  setTimeout: () => {},
};
vm.createContext(context);
vm.runInContext(src, context);

const lists = {};
const buttons = {};
for (const b of spec.buttons) {
  lists[b.name] = { classList: new ClassList(b.listClasses) };
  buttons[b.name] = { dataset: b.dataset, textContent: b.text, previousElementSibling: lists[b.name] };
}
const snapshot = () => {
  const state = {};
  for (const name of Object.keys(buttons)) {
    state[name] = { expanded: lists[name].classList.contains('expanded'), label: buttons[name].textContent };
  }
  return state;
};
const steps = [{ action: 'start', state: snapshot() }];
for (const name of spec.clicks) {
  context.toggleTop(buttons[name]);
  steps.push({ action: name, state: snapshot() });
}
console.log(JSON.stringify(steps));
"""


class TestRecommendationsPagination:
    """Section 06 follows the Top 5 rule: five shown, then Voir plus (N) / Voir moins."""

    @pytest.mark.parametrize("count", [0, 5, 6, 12], ids=["0-recs", "5-recs", "6-recs", "12-recs"])
    def test_visible_hidden_and_button_follow_the_count(self, tmp_path, count):
        _save_recommendations(count)
        content = _render(tmp_path)
        if count == 0:
            assert 'data-host-section="recommendations"' not in content
            assert 'href="#recommendations"' not in content
            return
        root = _recommendations_root(content)
        items = _rec_items(root)
        assert len(items) == count
        assert ["is-extra" in item.classes for item in items] == [i >= 5 for i in range(count)]
        buttons = _toggle_buttons(root)
        if count <= 5:
            assert buttons == []
            return
        (button,) = buttons
        assert button.text == f"Voir plus ({count - 5})"
        assert button.attrs["data-count"] == str(count - 5)
        assert button.attrs["data-more"] == "Voir plus"
        assert button.attrs["data-less"] == "Voir moins"

    def test_button_sits_right_after_the_recommendations_list(self, tmp_path):
        # The shared toggle reads button.previousElementSibling to find the list it expands.
        _save_recommendations(6)
        button = _only_button(_recommendations_root(_render(tmp_path)), "recommendations")
        previous = button.previous_element_sibling()
        assert previous is not None and "rec-list" in previous.classes

    def test_all_recommendations_keep_their_order_and_text(self, tmp_path):
        _save_recommendations(12)
        items = _rec_items(_recommendations_root(_render(tmp_path)))
        assert [_rec_text(item, "rec-action") for item in items] == [
            f"Defense step {i}." for i in range(12)
        ]
        for i, item in enumerate(items):
            assert _rec_text(item, "rec-target").startswith("192.168.1.100")

    def test_stylesheet_hides_extra_items_until_expanded_and_prints_them_all(self, tmp_path):
        _save_recommendations(12)
        content = _render(tmp_path)
        assert re.search(r"\.rec-list:not\(\.expanded\)\s+\.is-extra\s*\{\s*display:\s*none", content)
        assert re.search(r"\.rec-list\s+\.is-extra\s*\{\s*display:\s*block\s*!important", content)
        # Declared after .rec-item (display:flex): the hiding must not depend on specificity alone.
        assert content.index(".rec-list:not(.expanded) .is-extra") > content.index(".rec-item {")

    def test_findings_button_still_follows_the_top_list(self, tmp_path):
        _save_recommendations(12)
        content = _render(tmp_path)
        security = _host_subsection_html(content, "192.168.1.100", "security")
        button = _only_button(_parse_markup(security), "security")
        assert button.text == "Voir plus (7)"
        assert button.previous_element_sibling().attrs.get("id") == "findings-192-168-1-100"

    @pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")
    def test_both_voir_plus_buttons_toggle_only_their_own_list(self, tmp_path):
        _save_recommendations(12)
        content = _render(tmp_path)
        spec = {"buttons": [], "clicks": ["recommendations", "recommendations", "findings"]}
        block = _host_block(content, "192.168.1.100")
        parsed = _parse_markup(block)
        subtrees = {}
        for node in parsed.walk():
            if node.attrs.get("data-host-section") in ("security", "recommendations"):
                subtrees[node.attrs["data-host-section"]] = node
        for name, section_name in (("findings", "security"), ("recommendations", "recommendations")):
            button = _only_button(subtrees[section_name], name)
            spec["buttons"].append({
                "name": name,
                "text": button.text,
                "dataset": {key[len("data-"):]: value
                            for key, value in button.attrs.items() if key.startswith("data-")},
                "listClasses": button.previous_element_sibling().classes,
            })
        script = re.search(r"<script>(.*?)</script>", content, flags=re.S).group(1)
        steps = _run_toggle_harness(tmp_path, script, spec)

        collapsed = {"expanded": False, "label": "Voir plus (7)"}
        expanded = {"expanded": True, "label": "Voir moins"}
        assert [step["state"] for step in steps] == [
            {"findings": collapsed, "recommendations": collapsed},
            {"findings": collapsed, "recommendations": expanded},
            {"findings": collapsed, "recommendations": collapsed},
            {"findings": expanded, "recommendations": collapsed},
        ]


def _run_toggle_harness(tmp_path, script: str, spec: dict) -> list:
    node = shutil.which("node")
    script_path = tmp_path / "inline.js"
    script_path.write_text(script, encoding="utf-8")
    harness = tmp_path / "toggle_harness.js"
    harness.write_text(_TOGGLE_HARNESS, encoding="utf-8")
    result = subprocess.run(
        [node, str(harness), str(script_path), json.dumps(spec)],
        capture_output=True, text=True, timeout=60,
    )
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)


class TestCompletenessIndicators:

    def test_measured_ratio_and_percentage(self, tmp_path):
        db.save_finding(_device("192.168.1.20"))
        db.save_finding(_device("192.168.1.21"))
        db.save_scan_outcome(SESSION, "192.168.1.20", "tcp_scan", "completed", open_ports=0)
        db.save_scan_outcome(SESSION, "192.168.1.21", "tcp_scan", "failed")
        content = _render(tmp_path)

        card = _card(content, "assessment-completeness")
        assert 'data-state="MEASURED"' in card
        assert "1 / 2 machines assessed" in card
        assert "50%" in card

    def test_zero_observed_is_not_applicable_never_a_percentage(self, tmp_path):
        content = _render(tmp_path)

        card = _card(content, "assessment-completeness")
        assert 'data-state="NOT_APPLICABLE"' in card
        assert "Non applicable (0 machine observée)" in card
        assert "%" not in card

    def test_legacy_session_without_scan_table_is_unknown(self, tmp_path):
        db.save_finding(_device("192.168.1.20"))
        conn = db.get_connection(SESSION)
        conn.execute("DROP TABLE scan_outcomes")
        conn.commit()
        conn.close()
        content = _render(tmp_path)

        card = _card(content, "assessment-completeness")
        assert 'data-state="UNKNOWN"' in card
        assert "legacy" in card
        assert "%" not in card

    def test_observed_machines_without_any_recorded_scan_are_zero_of_n(self, tmp_path):
        db.save_finding(_device("192.168.1.20"))
        db.save_finding(_device("192.168.1.21"))
        content = _render(tmp_path)

        card = _card(content, "assessment-completeness")
        assert "0 / 2 machines assessed" in card
        assert "0%" in card

    @pytest.mark.parametrize("discover_status, state", [
        ("OK", "OK"),
        ("EMPTY", "NO_HOSTS_OBSERVED"),
        ("CANCELLED", "UNKNOWN"),
        ("FAILED", "UNKNOWN"),
    ])
    def test_discovery_state_follows_the_recorded_status(self, tmp_path, discover_status, state):
        db.close_session(SESSION, status="completed", discover_status=discover_status)
        content = _render(tmp_path)
        assert f'data-state="{state}"' in _card(content, "discovery-state")

    def test_tcp_completion_never_turns_discovery_into_ok(self, tmp_path):
        db.close_session(SESSION, status="completed", discover_status="FAILED")
        db.save_finding(_device("192.168.1.20"))
        db.save_scan_outcome(SESSION, "192.168.1.20", "tcp_scan", "completed", open_ports=0)
        content = _render(tmp_path)

        assert 'data-state="UNKNOWN"' in _card(content, "discovery-state")
        assert 'data-state="MEASURED"' in _card(content, "assessment-completeness")

    def test_legacy_discovery_status_is_unknown_and_labelled(self, tmp_path):
        content = _render(tmp_path)  # fixture session has no discover_status
        assert "Discovery outcome unavailable" in content
        assert 'data-state="UNKNOWN"' in _card(content, "discovery-state")


class TestMachinesSection:

    def test_machine_without_recorded_scan_is_not_recorded_not_completed(self, tmp_path):
        db.save_finding(_device("192.168.1.20"))
        content = _render(tmp_path)

        card = _machine_card(content, "192.168.1.20")
        assert "Not recorded in this session" in card
        assert "Completed" not in card

    def test_zero_open_ports_host_is_shown_as_completed(self, tmp_path):
        db.save_finding(_device("192.168.1.20"))
        db.save_scan_outcome(SESSION, "192.168.1.20", "tcp_scan", "completed", open_ports=0)
        content = _render(tmp_path)

        card = _machine_card(content, "192.168.1.20")
        assert "TCP scan Completed · 0 open port(s)" in card
        assert "Open TCP ports —" in card

    def test_failed_and_cancelled_scans_are_shown_as_such(self, tmp_path):
        db.save_finding(_device("192.168.1.20"))
        db.save_finding(_device("192.168.1.21"))
        db.save_scan_outcome(SESSION, "192.168.1.20", "tcp_scan", "failed")
        db.save_scan_outcome(SESSION, "192.168.1.21", "tcp_scan", "cancelled")
        content = _render(tmp_path)

        assert "TCP scan Failed" in _machine_card(content, "192.168.1.20")
        assert "TCP scan Cancelled" in _machine_card(content, "192.168.1.21")

    def test_open_tcp_ports_are_listed_apart_from_udp(self, tmp_path):
        db.save_finding(_device("192.168.1.20"))
        db.save_finding(make_finding(target_ip="192.168.1.20", target_port=445, module="tcp_scan"))
        db.save_finding(make_finding(target_ip="192.168.1.20", target_port=161, module="udp_scan",
                                     target_service="snmp"))
        content = _render(tmp_path)

        card = _machine_card(content, "192.168.1.20")
        assert "Open TCP ports 445" in card
        assert "161" not in card.split("Open TCP ports")[1].split("Security findings")[0]


class TestPaletteAndTheme:

    def test_dark_and_light_themes_and_toggle_are_present(self, tmp_path):
        content = _render(tmp_path)
        assert '[data-theme="dark"]' in content
        assert '[data-theme="light"]' in content
        assert '<html lang="en" data-theme="dark">' in content
        assert "function toggleTheme()" in content
        assert "sentinelx-theme" in content

    def test_palette_is_red_black_and_white(self, tmp_path):
        content = _render(tmp_path)
        css = content.split("<style>")[1].split("</style>")[0]
        assert re.search(r"--accent:\s*#e02020", css)
        assert re.search(r"--c-critical:\s*#ff3b3b", css)
        assert "#e02020" != "#ff3b3b"
        assert re.search(r"--bg:\s*#0a0a0a", css)
        assert re.search(r"--bg:\s*#f4f4f4", css)
        # Previous teal/blue palette is gone.
        assert "#00d4aa" not in content and "#0088ff" not in content

    def test_textual_logo_enlarges_the_red_x(self, tmp_path):
        content = _render(tmp_path)
        css = content.split("<style>")[1].split("</style>")[0]
        assert 'class="brand-x"' in content
        assert re.search(r"\.brand-x\s*\{[^}]*font-size:\s*1\.2em", css)


class TestInlineScript:

    HARNESS = r"""
const vm = require('vm');
const fs = require('fs');
const [, , scriptPath, savedTheme] = process.argv;
const src = fs.readFileSync(scriptPath, 'utf8');

class ClassList {
  constructor() { this.items = new Set(); }
  toggle(c) { if (this.items.has(c)) { this.items.delete(c); return false; } this.items.add(c); return true; }
  contains(c) { return this.items.has(c); }
}
const fake = (extra) => Object.assign({ textContent: '', classList: new ClassList() }, extra);

const html = {
  attrs: { 'data-theme': 'dark' },
  getAttribute(n) { return this.attrs[n]; },
  setAttribute(n, v) { this.attrs[n] = v; },
};
const ui = {
  'theme-icon': fake({ textContent: '🌙' }),
  'theme-label': fake({ textContent: 'Light mode' }),
};
const details = [fake({ open: false }), fake({ open: true })];
const listeners = {};
const storage = {};
if (savedTheme) { storage['sentinelx-theme'] = savedTheme; }

const context = {
  document: {
    documentElement: html,
    getElementById: (id) => ui[id],
    querySelectorAll: () => details,
  },
  localStorage: {
    getItem: (k) => (k in storage ? storage[k] : null),
    setItem: (k, v) => { storage[k] = String(v); },
  },
  window: { addEventListener: (name, fn) => { listeners[name] = fn; } },
  setTimeout: () => {},
};
vm.createContext(context);
vm.runInContext(src, context);

const themeState = () => ({
  theme: html.getAttribute('data-theme'),
  label: ui['theme-label'].textContent,
  icon: ui['theme-icon'].textContent,
  stored: storage['sentinelx-theme'] === undefined ? null : storage['sentinelx-theme'],
});
const out = { restored: themeState() };
context.toggleTheme();
out.afterFirstToggle = themeState();
context.toggleTheme();
out.afterSecondToggle = themeState();

const list = fake({});
const button = fake({
  dataset: { more: 'Voir plus', less: 'Voir moins', count: '4' },
  textContent: 'Voir plus (4)',
  previousElementSibling: list,
});
context.toggleTop(button);
out.expanded = { cls: list.classList.contains('expanded'), label: button.textContent };
context.toggleTop(button);
out.collapsed = { cls: list.classList.contains('expanded'), label: button.textContent };

listeners['beforeprint']();
out.duringPrint = details.map((d) => d.open);
listeners['afterprint']();
out.afterPrint = details.map((d) => d.open);
console.log(JSON.stringify(out));
"""

    @pytest.fixture
    def script_path(self, tmp_path):
        content = _render(tmp_path)
        script = re.search(r"<script>(.*?)</script>", content, flags=re.S).group(1)
        path = tmp_path / "inline.js"
        path.write_text(script, encoding="utf-8")
        return path

    def _run(self, tmp_path, script_path, saved_theme=""):
        node = shutil.which("node")
        harness = tmp_path / "harness.js"
        harness.write_text(self.HARNESS, encoding="utf-8")
        result = subprocess.run(
            [node, str(harness), str(script_path), saved_theme],
            capture_output=True, text=True, timeout=60,
        )
        assert result.returncode == 0, result.stderr
        return json.loads(result.stdout)

    @pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")
    def test_inline_script_is_valid_javascript(self, tmp_path, script_path):
        result = subprocess.run(
            [shutil.which("node"), "--check", str(script_path)],
            capture_output=True, text=True, timeout=60,
        )
        assert result.returncode == 0, result.stderr

    @pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")
    def test_voir_plus_voir_moins_toggles_the_label(self, tmp_path, script_path):
        out = self._run(tmp_path, script_path)
        assert out["expanded"] == {"cls": True, "label": "Voir moins"}
        assert out["collapsed"] == {"cls": False, "label": "Voir plus (4)"}

    @pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")
    def test_theme_toggle_keeps_icon_label_and_storage_coherent(self, tmp_path, script_path):
        out = self._run(tmp_path, script_path)
        assert out["restored"] == {"theme": "dark", "label": "Light mode", "icon": "🌙", "stored": None}
        assert out["afterFirstToggle"] == {"theme": "light", "label": "Dark mode", "icon": "☀️", "stored": "light"}
        assert out["afterSecondToggle"] == {"theme": "dark", "label": "Light mode", "icon": "🌙", "stored": "dark"}

    @pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")
    def test_saved_light_theme_is_restored_at_load(self, tmp_path, script_path):
        out = self._run(tmp_path, script_path, saved_theme="light")
        assert out["restored"] == {"theme": "light", "label": "Dark mode", "icon": "☀️", "stored": "light"}

    @pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")
    def test_print_opens_every_detail_and_restores_the_previous_state(self, tmp_path, script_path):
        out = self._run(tmp_path, script_path)
        assert out["duringPrint"] == [True, True]
        assert out["afterPrint"] == [False, True]


class TestSection01Indicators:

    def test_highest_severity_is_max_open_security_finding(self):
        closed_critical = make_finding(severity=Severity.CRITICAL)
        closed_critical.status = FindingStatus.REMEDIATED
        observation = make_finding(module="device_fingerprint", severity=Severity.CRITICAL)
        findings = [
            make_finding(severity=Severity.HIGH),
            make_finding(severity=Severity.MEDIUM),
            closed_critical,
            observation,
        ]
        assert _compute_highest_severity(findings) == "high"
        assert _compute_highest_severity([closed_critical, observation]) is None
        assert _compute_highest_severity([]) is None

    def test_targets_with_open_findings_counts_distinct_ips(self):
        closed = make_finding(target_ip="192.168.1.12")
        closed.status = FindingStatus.VERIFIED
        observation = _device("192.168.1.13")
        findings = [
            make_finding(target_ip="192.168.1.10", target_port=80),
            make_finding(target_ip="192.168.1.10", target_port=443),
            make_finding(target_ip="192.168.1.11", target_port=445),
            closed,
            observation,
        ]
        assert _compute_targets_with_open_findings(findings) == 2
        assert _compute_targets_with_open_findings([]) == 0

    def test_priority_target_is_open_finding_with_highest_score(self):
        closed = make_finding(risk_score=100.0, target_ip="192.168.1.12")
        closed.status = FindingStatus.REMEDIATED
        observation = _device("192.168.1.13")
        findings = [
            make_finding(risk_score=50.0, target_ip="192.168.1.10"),
            make_finding(risk_score=90.0, target_ip="192.168.1.11"),
            closed,
            observation,
        ]
        assert _compute_priority_target(findings) == "192.168.1.11"
        assert _compute_priority_target([closed, observation]) is None
        assert _compute_priority_target([]) is None
        assert _compute_priority_target([make_finding(risk_score=None)]) is None

    def test_priority_target_tie_is_deterministic(self):
        findings = [
            make_finding(risk_score=80.0, target_ip="192.168.1.20"),
            make_finding(risk_score=80.0, target_ip="192.168.1.10"),
        ]
        assert _compute_priority_target(findings) == "192.168.1.10"

    def test_main_open_problems_are_top_five_open_by_score(self):
        scores = [10.0, 90.0, 50.0, 70.0, 30.0, 60.0, 20.0]
        findings = [
            make_finding(risk_score=score, target_ip="192.168.1.10", target_port=100 + i)
            for i, score in enumerate(scores)
        ]
        closed = make_finding(risk_score=1000.0, target_ip="192.168.1.99")
        closed.status = FindingStatus.REMEDIATED
        findings.append(closed)
        problems = _compute_main_open_problems(findings, 5)
        assert [f.risk_score for f in problems] == [90.0, 70.0, 60.0, 50.0, 30.0]
        assert all(f.status == FindingStatus.OPEN for f in problems)
        assert _compute_main_open_problems([], 5) == []
        assert _compute_main_open_problems([closed], 5) == []

    def test_seven_indicators_are_visible_in_section_01(self, tmp_path):
        db.save_finding(make_finding(risk_score=80.0, target_ip="192.168.1.26"))
        content = _render(tmp_path)
        summary = _section(content, "summary")
        for label in (
            "Worst Current Threat",
            "Highest Severity",
            "Targets with open findings",
            "Assessment Completeness",
            "Discovery State",
            "Priority Target",
            "Main Open Problems",
        ):
            assert label in summary, f"missing indicator {label}"
        for card_id in (
            "highest-severity", "targets-with-open-findings",
            "assessment-completeness", "discovery-state",
            "priority-target", "main-open-problems",
        ):
            assert f'id="{card_id}"' in summary
        assert "192.168.1.26" in _card(content, "priority-target")
        assert "HIGH" in _card(content, "highest-severity")
        assert "80.0" in _card(content, "main-open-problems")

    def test_indicator_cards_ignore_closed_findings(self, tmp_path):
        closed = make_finding(severity=Severity.CRITICAL, risk_score=99.0,
                              target_ip="192.168.1.50")
        closed.status = FindingStatus.REMEDIATED
        db.save_finding(closed)
        db.save_finding(make_finding(severity=Severity.LOW, risk_score=10.0,
                                     target_ip="192.168.1.51"))
        content = _render(tmp_path)
        assert "192.168.1.51" in _card(content, "priority-target")
        assert "192.168.1.50" not in _card(content, "priority-target")
        assert "LOW" in _card(content, "highest-severity")
        assert "192.168.1.50" not in _card(content, "main-open-problems")
        assert "192.168.1.51" in _card(content, "main-open-problems")
        assert "remediated" in _host_subsection_html(content, "192.168.1.50", "security")

    def test_no_findings_handled_cleanly(self, tmp_path):
        content = _render(tmp_path)
        assert "No findings for this session." in _section(content, "by-host")
        assert _compute_highest_severity([]) is None
        assert "192.168.1." not in _card(content, "priority-target")
        assert "No OPEN security Finding" in _card(content, "main-open-problems")

    def test_no_open_findings_handled_cleanly(self, tmp_path):
        closed = make_finding(severity=Severity.CRITICAL, risk_score=90.0,
                              target_ip="192.168.1.50")
        closed.status = FindingStatus.VERIFIED
        db.save_finding(closed)
        db.save_finding(_device("192.168.1.20"))
        content = _render(tmp_path)
        assert "—" in _card(content, "highest-severity")
        assert "192.168.1." not in _card(content, "priority-target")
        assert "No OPEN security Finding" in _card(content, "main-open-problems")
        assert "192.168.1.50" not in _card(content, "main-open-problems")

    def test_inventory_only_produces_no_open_problem_indicator(self, tmp_path):
        db.save_finding(_device("192.168.1.20"))
        content = _render(tmp_path)
        assert "—" in _card(content, "highest-severity")
        assert "192.168.1.20" not in _card(content, "priority-target")
        assert "No OPEN security Finding" in _card(content, "main-open-problems")
        assert "inventory observation" in _host_subsection_html(content, "192.168.1.20", "inventory")


class TestPerMachineRendering:

    def test_findings_are_grouped_per_machine_without_mixing(self, tmp_path):
        db.save_finding(make_finding(target_ip="192.168.1.10", target_port=80, risk_score=30.0))
        db.save_finding(make_finding(target_ip="192.168.1.10", target_port=443, risk_score=40.0))
        db.save_finding(make_finding(target_ip="192.168.1.11", target_port=445, risk_score=50.0))
        content = _render(tmp_path)
        assert _host_finding_targets(content, "192.168.1.10") == [
            "192.168.1.10:443", "192.168.1.10:80",
        ]
        assert _host_finding_targets(content, "192.168.1.11") == ["192.168.1.11:445"]
        assert "192.168.1.11" not in _host_block(content, "192.168.1.10")
        assert "192.168.1.10" not in _host_block(content, "192.168.1.11")

    def test_inventory_observations_carry_no_severity_or_score(self, tmp_path):
        db.save_finding(_device("192.168.1.20"))
        db.save_finding(make_finding(target_ip="192.168.1.26"))
        content = _render(tmp_path)
        inventory = _host_subsection_html(content, "192.168.1.20", "inventory")
        assert "inventory observation" in inventory
        assert "severity" not in inventory.lower()
        assert "risk_score" not in inventory
        assert "status-open" not in inventory
        assert "No security finding recorded" in _host_subsection_html(
            content, "192.168.1.20", "security",
        )

    def test_top_five_and_voir_plus_are_per_machine(self, tmp_path):
        for i in range(7):
            db.save_finding(make_finding(
                risk_score=70.0 - i, target_port=100 + i, target_ip="192.168.1.10",
                explanation=Explanation(what="w", attack="a", defense=f"Fix {i}."),
            ))
            if i < 2:
                db.save_finding(make_finding(
                    risk_score=40.0 - i, target_port=200 + i, target_ip="192.168.1.11",
                    explanation=Explanation(what="w", attack="a", defense=f"Other {i}."),
                ))
        content = _render(tmp_path)
        security_10 = _host_subsection_html(content, "192.168.1.10", "security")
        recs_10 = _host_subsection_html(content, "192.168.1.10", "recommendations")
        security_11 = _host_subsection_html(content, "192.168.1.11", "security")
        recs_11 = _host_subsection_html(content, "192.168.1.11", "recommendations")
        assert security_10.count("is-extra") == 2
        assert "Voir plus (2)" in security_10
        assert recs_10.count("is-extra") == 2
        assert "Voir plus (2)" in recs_10
        assert "is-extra" not in security_11
        assert "toggle-more" not in security_11
        assert "is-extra" not in recs_11
        assert "toggle-more" not in recs_11

    def test_recommendations_are_associated_with_their_machine(self, tmp_path):
        db.save_finding(make_finding(
            target_ip="192.168.1.10", risk_score=80.0,
            explanation=Explanation(what="what A", attack="attack A", defense="Patch A."),
        ))
        db.save_finding(make_finding(
            target_ip="192.168.1.11", risk_score=70.0,
            explanation=Explanation(what="what B", attack="attack B", defense="Patch B."),
        ))
        content = _render(tmp_path)
        recs_10 = _host_subsection_html(content, "192.168.1.10", "recommendations")
        recs_11 = _host_subsection_html(content, "192.168.1.11", "recommendations")
        assert "Patch A." in recs_10 and "Patch B." not in recs_10
        assert "Patch B." in recs_11 and "Patch A." not in recs_11
        assert "what A" not in content and "attack A" not in content

    def test_finding_details_are_inline_and_collapsed(self, tmp_path):
        db.save_finding(make_finding(
            target_ip="192.168.1.26", cve_refs=["CVE-2017-0144"], risk_score=87.5,
        ))
        content = _render(tmp_path)
        security = _host_subsection_html(content, "192.168.1.26", "security")
        assert re.search(r'<details class="finding ', security)
        assert "<summary>" in security
        assert "CVE-2017-0144" in security
        assert "nmap -sV 192.168.1.26" in security
        assert "PORT 445/tcp open microsoft-ds" in security
        assert not re.search(r"<details[^>]*\bopen\b", content)
        assert "closed" not in security.split("<summary>")[1].split("</summary>")[0].lower()

    def test_build_findings_by_host_structure_and_order(self):
        closed = make_finding(target_ip="192.168.1.10", risk_score=99.0, target_port=445)
        closed.status = FindingStatus.REMEDIATED
        findings = [
            closed,
            make_finding(target_ip="192.168.1.10", risk_score=20.0, target_port=80,
                         explanation=Explanation(what="w", attack="a", defense="Fix.")),
            make_finding(target_ip="192.168.1.10", severity=Severity.CRITICAL,
                         risk_score=10.0, target_port=443),
            _device("192.168.1.10"),
        ]
        grouped = _build_findings_by_host(findings)
        assert list(grouped) == ["192.168.1.10"]
        entry = grouped["192.168.1.10"]
        assert [f.target_port for f in entry["security_findings"]] == [443, 80, 445]
        assert len(entry["inventory_observations"]) == 1
        assert [f.target_port for f in entry["recommendations"]] == [80]
        assert entry["security_findings"][0].severity == Severity.CRITICAL


class TestJsonContractT20:

    def test_json_public_keys_are_exactly_the_documented_ones(self, tmp_path):
        db.save_finding(make_finding(risk_score=80.0))
        db.save_scan_outcome(SESSION, "192.168.1.26", "tcp_scan", "completed", open_ports=1)
        output = tmp_path / "report.json"
        assert generate_report(SESSION, "json", str(output)) is True

        data = json.loads(output.read_text(encoding="utf-8"))
        assert set(data) == {
            "report_generated_at", "session", "scoring_formula",
            "findings_count", "summary", "findings",
        }
        assert set(data["summary"]) == {
            "total_findings", "open_findings", "verified_findings",
            "inventory_observations", "worst_current_threat",
        }


class TestSmbInventoryClassificationR1:
    """R1: HTML and CLI classify representative Findings with the same rule."""

    @pytest.mark.parametrize("module,category,severity,expected_inventory", [
        ("device_fingerprint", Category.NETWORK, Severity.INFO, True),
        ("smb_enum", Category.NETWORK, Severity.INFO, True),
        ("smb_enum", Category.SERVICE, Severity.INFO, True),
        ("smb_enum", Category.SERVICE, Severity.HIGH, False),
        ("smb_enum", Category.CONFIG, Severity.MEDIUM, False),
        ("smb_enum", Category.CREDENTIAL, Severity.MEDIUM, False),
        ("smb_enum", Category.CONFIG, Severity.INFO, False),
        ("tcp_scan", Category.NETWORK, Severity.INFO, False),
    ])
    def test_cli_and_html_agree(self, module, category, severity, expected_inventory):
        finding = make_finding(
            module=module, category=category, severity=severity,
            target_ip="192.168.1.20", target_port=445,
            target_service="WORKGROUP",
        )
        assert report_generator._is_inventory_observation(finding) is expected_inventory
        assert cli._is_inventory_observation(finding) is expected_inventory

    def test_smb_inventory_observation_and_security_finding_are_separated(self, tmp_path):
        db.save_finding(_device("192.168.1.20"))
        db.save_finding(make_finding(
            module="smb_enum", category=Category.NETWORK, severity=Severity.INFO,
            target_ip="192.168.1.20", target_port=445,
            target_service="WORKGROUP", service_version="Domain: WORKGROUP",
            evidence=Evidence(raw='{"domain": "WORKGROUP-ONLY"}',
                              command="enum4linux-ng -A 192.168.1.20"),
        ))
        db.save_finding(make_finding(
            module="smb_enum", category=Category.SERVICE, severity=Severity.HIGH,
            target_ip="192.168.1.20", target_port=445,
            target_service="SMBv1", service_version="SMB1 dialect",
            evidence=Evidence(raw='{"dialects": ["SMB1-ONLY"]}',
                              command="enum4linux-ng -A 192.168.1.20"),
        ))
        content = _render(tmp_path)

        inventory = _host_subsection_html(content, "192.168.1.20", "inventory")
        security = _host_subsection_html(content, "192.168.1.20", "security")
        assert "WORKGROUP-ONLY" in inventory
        assert "WORKGROUP-ONLY" not in security
        assert "SMB1-ONLY" in security
        assert "SMB1-ONLY" not in inventory
        assert '<div class="val">2</div><div class="lbl">Inventory observations</div>' in content

    def test_json_kind_follows_the_inventory_rule(self, tmp_path):
        db.save_finding(make_finding(
            module="smb_enum", category=Category.NETWORK, severity=Severity.INFO,
            target_ip="192.168.1.20", target_service="WORKGROUP",
        ))
        db.save_finding(make_finding(
            module="smb_enum", category=Category.CONFIG, severity=Severity.HIGH,
            target_ip="192.168.1.20", target_service="smb_weak_password_policy",
        ))
        output = tmp_path / "report.json"
        assert generate_report(SESSION, "json", str(output)) is True
        data = json.loads(output.read_text(encoding="utf-8"))
        by_service = {item["target_service"]: item for item in data["findings"]}
        assert by_service["WORKGROUP"]["kind"] == "observation"
        assert by_service["smb_weak_password_policy"]["kind"] == "finding"
