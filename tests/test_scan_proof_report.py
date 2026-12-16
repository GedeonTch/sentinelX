"""
tests/test_scan_proof_report.py — SCAN-01 D-8: the HTML report reads run proof.

The T20 machine labels are unchanged; proof fields are additive and only appear
when scan_run_details exists. A legacy session without proof never shows a
fabricated "proven" label.
"""

import pytest

import core.database as db
from core.finding import (
    Category,
    Confidence,
    Evidence,
    Exposure,
    Finding,
    Severity,
)
from reports.generator import generate_report

SESSION = "proof-report"
IP = "192.0.2.10"


@pytest.fixture(autouse=True)
def isolated_storage(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "get_db_path", lambda sid: tmp_path / f"{sid}.db")
    db.init_db(SESSION)
    db.save_session(SESSION, target=IP)
    db.save_finding(Finding(
        session_id=SESSION,
        module="device_fingerprint",
        target_ip=IP,
        target_service="host",
        service_version="Linux",
        severity=Severity.INFO,
        confidence=Confidence.CONFIRMED,
        exposure=Exposure.INTERNAL,
        category=Category.NETWORK,
        evidence=Evidence(raw="host up", command="nmap -sn 192.0.2.10"),
    ))


def _render(tmp_path):
    output = tmp_path / "report.html"
    assert generate_report(SESSION, "html", str(output)) is True
    return output.read_text(encoding="utf-8")


def test_complete_tcp_proof_is_shown(tmp_path):
    db.save_scan_outcome(SESSION, IP, "tcp_scan", "completed", open_ports=0)
    db.save_scan_run_detail(
        SESSION, target_ip=IP, phase="tcp_scan", protocol="tcp",
        run_ref="r-tcp", completeness="complete",
        argv_redacted="nmap -sV -oX - -p 22,80 192.0.2.10",
    )
    content = _render(tmp_path)
    assert "TCP proof" in content
    assert "Coverage proven complete" in content


def test_udp_gate_is_named_instead_of_hidden(tmp_path):
    db.save_scan_outcome(SESSION, IP, "udp_scan", "completed", open_ports=0)
    db.save_scan_run_detail(
        SESSION, target_ip=IP, phase="udp_scan", protocol="udp",
        run_ref="r-udp", completeness="incomplete",
        defect_reasons="GLOBAL_DEFECT_PRESENT,UDP_GATE_UNAVAILABLE",
    )
    content = _render(tmp_path)
    assert "UDP proof" in content
    assert "Not certified (UDP gate unavailable)" in content


def test_legacy_session_without_details_has_no_proof_field(tmp_path):
    db.save_scan_outcome(SESSION, IP, "tcp_scan", "completed", open_ports=0)
    content = _render(tmp_path)
    assert "TCP proof" not in content
