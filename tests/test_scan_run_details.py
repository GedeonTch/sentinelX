"""
tests/test_scan_run_details.py — SCAN-01 D-8 append-only run proof + D-7 join.

Verifies:
- scan_outcomes keeps exactly its four T20 columns;
- scan_run_details is created lazily, idempotently and append-only;
- an identical run_ref is ignored, a retry with a new run_ref appends;
- Evidence.run_ref survives the Finding round trip and stays backward
  compatible with old evidence JSON that has no run_ref.
"""

import json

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

SESSION = "run-details-test"


@pytest.fixture(autouse=True)
def isolated_storage(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "get_db_path", lambda sid: tmp_path / f"{sid}.db")
    db.init_db(SESSION)


def _save(run_ref="run-1", target="192.0.2.10", phase="tcp_scan", protocol="tcp", **kw):
    db.save_scan_run_detail(
        SESSION,
        target_ip=target,
        phase=phase,
        protocol=protocol,
        run_ref=run_ref,
        completeness=kw.pop("completeness", "complete"),
        argv_redacted=kw.pop("argv_redacted", "nmap -oX - -p 22,80 192.0.2.10"),
        **kw,
    )


class TestScanOutcomesContract:
    def test_scan_outcomes_keeps_exactly_four_columns(self):
        conn = db.get_connection(SESSION)
        try:
            columns = [row[1] for row in conn.execute("PRAGMA table_info(scan_outcomes)")]
        finally:
            conn.close()
        assert columns == ["target_ip", "module", "outcome", "open_ports"]

    def test_connection_has_a_bounded_busy_timeout(self):
        conn = db.get_connection(SESSION)
        try:
            busy_timeout = conn.execute("PRAGMA busy_timeout").fetchone()[0]
            journal_mode = conn.execute("PRAGMA journal_mode").fetchone()[0]
        finally:
            conn.close()
        assert busy_timeout == 5000
        assert journal_mode.lower() == "wal"


class TestScanRunDetails:
    def test_table_is_absent_until_first_write(self):
        assert db.get_scan_run_details(SESSION) is None

    def test_save_appends_and_get_returns_the_row(self):
        _save(returncode=0, scope_signature="22,80", defect_reasons="UDP_GATE_UNAVAILABLE")
        rows = db.get_scan_run_details(SESSION)
        assert rows is not None and len(rows) == 1
        row = rows[0]
        assert row["run_ref"] == "run-1"
        assert row["target_ip"] == "192.0.2.10"
        assert row["phase"] == "tcp_scan"
        assert row["protocol"] == "tcp"
        assert row["completeness"] == "complete"
        assert row["scope_signature"] == "22,80"
        assert row["defect_reasons"] == "UDP_GATE_UNAVAILABLE"
        assert row["timed_out"] == 0
        assert row["cancelled"] == 0

    def test_identical_run_ref_is_ignored_not_overwritten(self):
        _save(run_ref="same")
        _save(run_ref="same", completeness="failed")
        rows = db.get_scan_run_details(SESSION)
        assert len(rows) == 1
        assert rows[0]["completeness"] == "complete"

    def test_a_retry_with_a_new_run_ref_appends(self):
        _save(run_ref="first")
        _save(run_ref="second", completeness="incomplete")
        rows = db.get_scan_run_details(SESSION)
        assert [r["run_ref"] for r in rows] == ["first", "second"]

    def test_one_row_per_protocol_and_target(self):
        _save(run_ref="t", phase="tcp_scan", protocol="tcp")
        _save(run_ref="u", phase="udp_scan", protocol="udp")
        rows = db.get_scan_run_details(SESSION)
        assert {(r["phase"], r["protocol"]) for r in rows} == {
            ("tcp_scan", "tcp"), ("udp_scan", "udp"),
        }

    def test_get_single_detail_by_run_ref(self):
        _save(run_ref="lookup", completeness="incomplete")
        row = db.get_scan_run_detail(SESSION, "lookup")
        assert row is not None and row["completeness"] == "incomplete"
        assert db.get_scan_run_detail(SESSION, "missing") is None

    def test_unknown_completeness_is_refused(self):
        with pytest.raises(ValueError):
            _save(completeness="certified-ish")

    def test_unknown_protocol_is_refused(self):
        with pytest.raises(ValueError):
            _save(protocol="icmp")

    def test_failure_flags_are_stored_as_integers(self):
        _save(run_ref="timeout", completeness="timeout", timed_out=True)
        row = db.get_scan_run_detail(SESSION, "timeout")
        assert row["timed_out"] == 1
        assert row["cancelled"] == 0


class TestEvidenceRunRefRoundTrip:
    def _finding(self, run_ref):
        return Finding(
            session_id=SESSION,
            module="tcp_scan",
            target_ip="192.0.2.10",
            target_port=80,
            severity=Severity.INFO,
            confidence=Confidence.CONFIRMED,
            exposure=Exposure.INTERNAL,
            category=Category.SERVICE,
            evidence=Evidence(
                raw="<port protocol='tcp' portid='80'/>",
                command="nmap -oX - -p 80 192.0.2.10",
                run_ref=run_ref,
            ),
        )

    def test_run_ref_survives_the_round_trip(self):
        db.save_session(SESSION, target="192.0.2.10")
        db.save_finding(self._finding("run-abc"))
        stored = db.get_findings(SESSION)
        assert stored[0].evidence.run_ref == "run-abc"

    def test_run_ref_joins_scan_run_details(self):
        """INV-8: Finding.evidence.run_ref joins the persisted proof row."""
        db.save_session(SESSION, target="192.0.2.10")
        _save(run_ref="run-abc", target="192.0.2.10")
        db.save_finding(self._finding("run-abc"))
        stored = db.get_findings(SESSION)[0]
        row = db.get_scan_run_detail(SESSION, stored.evidence.run_ref)
        assert row is not None
        assert row["run_ref"] == "run-abc"
        assert row["target_ip"] == "192.0.2.10"
        assert row["completeness"] == "complete"
        assert "nmap" in row["argv_redacted"]

    def test_old_evidence_json_without_run_ref_reads_as_unknown(self):
        db.save_session(SESSION, target="192.0.2.10")
        finding = self._finding("run-old")
        db.save_finding(finding)
        conn = db.get_connection(SESSION)
        try:
            conn.execute(
                "UPDATE findings SET evidence = ? WHERE id = ?",
                (json.dumps({"raw": "legacy", "command": "nmap"}), finding.id),
            )
            conn.commit()
        finally:
            conn.close()
        stored = db.get_findings(SESSION)[0]
        assert stored.evidence.run_ref == ""
        assert stored.evidence.raw == "legacy"
