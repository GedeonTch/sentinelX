"""
tests/test_technique_projection.py — TOOL-01 L6 minimal technical projection

Covers:
- the projection shows technique, protocol, compact scope, completeness and the
  degradation reason of each module and machine;
- it never emits a UID, a capability set, a local path, an environment value,
  a secret or any other field of the stored context;
- the JSON report contract T20 keeps exactly its documented keys;
- a legacy session with no context table renders no fabricated technical line.
"""

from __future__ import annotations

import json
from pathlib import Path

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
from reports.generator import generate_report
from reports.technique_projection import build_technique_projection

SESSION = "l6-projection"
TARGET = "192.168.1.26"


def _seeded_context(context_id: str = "ctx-1", **overrides) -> dict:
    record = {
        "context_id": context_id,
        "started_at": "2026-12-20T10:00:00+00:00",
        "finished_at": "2026-12-20T10:00:01+00:00",
        "module": "tcp_scan",
        "target_ip": TARGET,
        "protocol": "tcp",
        "requested_scope": "443",
        "effective_scope": "443",
        "technique_requested": "tcp_connect",
        "technique_effective": "tcp_connect",
        "options": {
            "technique_flag": "-sT",
            "uid": "1000",
            "CapEff": "cap_net_raw",
            "CapBnd": "cap_net_raw",
            "env": "HOME=/home/anonymous",
            "local_path": "/home/anonymous/.netlab/sessions/x.db",
            "secret": "s3cr3t-token",
        },
        "completeness": "complete",
        "degradation_reasons": [],
        "tool_version": "7.94",
        "family": "audit",
        "session_id": SESSION,
        "network_id": None,
        "cycle_id": None,
        "run_session_id": None,
    }
    record.update(overrides)
    return record


class TestProjectionAllowList:
    def test_projection_contains_the_five_technical_facts(self):
        projection = build_technique_projection([_seeded_context()])
        entry = projection[TARGET]["tcp_scan"]
        assert entry["technique"] == "tcp_connect"
        assert entry["protocol"] == "tcp"
        assert entry["scope"] == "443"
        assert entry["completeness"] == "complete"
        assert entry["completeness_label"] == "complète"
        assert entry["degraded"] is False

    def test_degradation_reason_is_surfaced_without_any_secret(self):
        record = _seeded_context(
            completeness="incomplete",
            degradation_reasons=["SCAN01_GATE_UNAVAILABLE"],
        )
        entry = build_technique_projection([record])[TARGET]["tcp_scan"]
        assert entry["degraded"] is True
        assert entry["degradation_reason"] == "SCAN01_GATE_UNAVAILABLE"
        assert entry["completeness_label"] == "incomplète"

    def test_projection_never_leaks_privilege_paths_environment_or_secrets(self):
        projection = build_technique_projection([_seeded_context()])
        rendered = json.dumps(projection, ensure_ascii=False)
        for forbidden in (
            "1000", "CapEff", "CapBnd", "cap_net_raw", "HOME=",
            "/home/anonymous", "s3cr3t", "secret", "local_path", "uid",
            "env", "7.94",
        ):
            assert forbidden not in rendered, f"leaked {forbidden!r}"

    def test_projection_keys_are_exactly_the_allow_list(self):
        projection = build_technique_projection([_seeded_context()])
        entry = projection[TARGET]["tcp_scan"]
        assert set(entry) == {
            "technique", "protocol", "scope", "completeness",
            "completeness_label", "degraded", "degradation_reason", "options",
        }
        assert set(entry["options"]) <= {"technique_flag"}

    def test_a_long_scope_is_compacted(self):
        scope = ",".join(str(port) for port in range(1, 200))
        entry = build_technique_projection(
            [_seeded_context(effective_scope=scope, requested_scope=scope)]
        )[TARGET]["tcp_scan"]
        assert entry["scope"].endswith("…")
        assert len(entry["scope"]) <= 48

    def test_latest_context_of_a_module_wins(self):
        older = _seeded_context("ctx-old", started_at="2026-12-20T09:00:00+00:00")
        newer = _seeded_context(
            "ctx-new", started_at="2026-12-20T11:00:00+00:00",
            completeness="failed", technique_effective="tcp_connect",
        )
        entry = build_technique_projection([newer, older])[TARGET]["tcp_scan"]
        assert entry["completeness"] == "failed"
        assert entry["completeness_label"] == "échouée"

    def test_no_context_yields_no_projection(self):
        assert build_technique_projection(None) == {}
        assert build_technique_projection([]) == {}


def _make_finding() -> Finding:
    return Finding(
        session_id=SESSION,
        module="tcp_scan",
        target_ip=TARGET,
        target_port=443,
        target_service="https",
        service_version="test",
        severity=Severity.HIGH,
        confidence=Confidence.CONFIRMED,
        exposure=Exposure.INTERNAL,
        category=Category.SERVICE,
        evidence=Evidence(raw="PORT 443/tcp open https", command="nmap -sV"),
        cve_refs=[],
        cvss_score=5.0,
        risk_score=None,
        explanation=None,
        status=FindingStatus.OPEN,
    )


class TestReportIntegration:
    def _setup(self, tmp_path, monkeypatch):
        monkeypatch.setattr(db, "get_db_path", lambda sid: tmp_path / f"{sid}.db")
        db.init_db(SESSION)
        db.save_session(SESSION, target="192.168.1.0/24", profile="normal")
        device = _make_finding()
        device.module = "device_fingerprint"
        device.target_port = None
        device.target_service = "host"
        device.severity = Severity.INFO
        db.save_findings([_make_finding(), device])

    def test_html_report_shows_the_technical_projection(self, tmp_path, monkeypatch):
        self._setup(tmp_path, monkeypatch)
        db.save_scan_context(
            SESSION,
            _seeded_context(degradation_reasons=[]),
            TARGET,
        )
        output = tmp_path / "report.html"
        assert generate_report(SESSION, "html", str(output)) is True
        html = output.read_text(encoding="utf-8")
        assert "Technical coverage" in html
        assert "tcp_connect" in html
        assert "443" in html
        assert "complète" in html

    def test_html_report_never_prints_secrets_from_the_context(self, tmp_path, monkeypatch):
        self._setup(tmp_path, monkeypatch)
        db.save_scan_context(SESSION, _seeded_context(), TARGET)
        output = tmp_path / "report.html"
        assert generate_report(SESSION, "html", str(output)) is True
        html = output.read_text(encoding="utf-8")
        for forbidden in ("CapEff", "CapBnd", "cap_net_raw", "s3cr3t", "/home/anonymous", "HOME="):
            assert forbidden not in html

    def test_json_report_contract_is_unchanged(self, tmp_path, monkeypatch):
        self._setup(tmp_path, monkeypatch)
        db.save_scan_context(SESSION, _seeded_context(), TARGET)
        output = tmp_path / "report.json"
        assert generate_report(SESSION, "json", str(output)) is True
        data = json.loads(output.read_text(encoding="utf-8"))
        assert set(data) == {
            "report_generated_at", "session", "scoring_formula",
            "findings_count", "summary", "findings",
        }
        assert "tcp_connect" not in json.dumps(data)

    def test_legacy_session_without_contexts_renders_no_technical_line(self, tmp_path, monkeypatch):
        self._setup(tmp_path, monkeypatch)
        output = tmp_path / "report.html"
        assert generate_report(SESSION, "html", str(output)) is True
        assert "Technical coverage" not in output.read_text(encoding="utf-8")
