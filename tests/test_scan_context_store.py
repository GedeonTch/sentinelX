"""
tests/test_scan_context_store.py — TOOL-01 L4 append-only context persistence

Covers the owner-ratified storage decision (L1 owner decisions §1, architecture
proposal V2.1 §11.1-11.2):

- `scan_contexts` lives in the session database, `sentinel_scan_contexts` and
  `sentinel_observations` in the Sentinel database;
- every write is append-only `INSERT OR IGNORE` keyed by `context_id` /
  the natural key, so a retry appends nothing twice;
- a new attempt appends a new row instead of replacing the previous one;
- `scan_outcomes` keeps its four-column contract and its own UPSERT;
- `baseline` receives no UNIQUE constraint and no row is deduplicated;
- a pre-L4 database is opened without error and is distinguished from an
  empty one by a None read, never treated as "no observation";
- a cycle's context and observations are committed atomically.
"""

import json
from pathlib import Path

import pytest

import core.database as db
from core.database import (
    SCAN_OUTCOME_COMPLETED,
    get_scan_contexts,
    get_sentinel_contexts,
    get_sentinel_observations,
    init_db,
    init_sentinel_db,
    save_scan_context,
    save_scan_context as _save_context,
    save_scan_outcome,
    save_sentinel_context,
    save_sentinel_cycle,
    save_sentinel_observations,
    sentinel_save_baseline_entry,
)

SESSION = "l4-storage"
NETWORK = "l4-network"
IDENTITY = ("192.168.1.0/24", "192.168.1.1", "aa:bb:cc:dd:ee:ff")


@pytest.fixture(autouse=True)
def temp_dbs(tmp_path: Path, monkeypatch):
    monkeypatch.setattr(db, "get_db_path", lambda sid: tmp_path / f"{sid}.db")
    monkeypatch.setattr(db, "get_sentinel_db_path", lambda nid: tmp_path / f"{nid}.db")


def _context_record(context_id: str = "ctx-1", *, completeness: str = "complete") -> dict:
    return {
        "context_id": context_id,
        "started_at": "2026-12-20T10:00:00+00:00",
        "finished_at": "2026-12-20T10:00:01+00:00",
        "module": "tcp_scan",
        "protocol": "tcp",
        "requested_scope": "443",
        "effective_scope": "443",
        "technique_requested": "tcp_connect",
        "technique_effective": "tcp_connect",
        "options": {"technique_flag": "-sT"},
        "completeness": completeness,
        "degradation_reasons": [],
        "tool_version": "7.94",
        "family": "audit",
        "session_id": SESSION,
        "network_id": None,
        "cycle_id": None,
        "run_session_id": None,
    }


def _observation_row(context_id: str = "ctx-1", *, port=None, protocol="tcp", state="closed") -> dict:
    return {
        "context_id": context_id,
        "asset_id": "10.0.0.5",
        "protocol": protocol,
        "port": port,
        "state": state,
        "scope_signature": "443" if protocol != "host" else "",
        "observed_at": "2026-12-20T10:00:01+00:00",
        "observation_json": "{}",
    }


class TestSchemaIsAdditive:
    def test_scan_outcomes_keeps_its_four_columns(self):
        init_db(SESSION)
        conn = db.get_connection(SESSION)
        try:
            columns = [row[1] for row in conn.execute("PRAGMA table_info(scan_outcomes)")]
        finally:
            conn.close()
        assert columns == ["target_ip", "module", "outcome", "open_ports"]

    def test_scan_outcomes_upsert_is_unchanged(self):
        init_db(SESSION)
        save_scan_outcome(SESSION, "10.0.0.5", "tcp_scan", SCAN_OUTCOME_COMPLETED, 2)
        outcomes = db.get_scan_outcomes(SESSION)
        assert outcomes == [
            {"target_ip": "10.0.0.5", "module": "tcp_scan", "outcome": "completed", "open_ports": 2}
        ]

    def test_baseline_gets_no_unique_constraint(self):
        init_sentinel_db(NETWORK)
        conn = db.get_sentinel_connection(NETWORK)
        try:
            # Explicit indexes only: the id PRIMARY KEY has its own auto-index.
            indexes = [
                row for row in conn.execute("PRAGMA index_list(baseline)").fetchall()
                if not row[1].startswith("sqlite_autoindex")
            ]
            sql = conn.execute(
                "SELECT sql FROM sqlite_master WHERE name = 'baseline'"
            ).fetchone()[0]
        finally:
            conn.close()
        assert "UNIQUE" not in sql.upper()
        assert indexes == []

    def test_init_is_idempotent(self):
        init_db(SESSION)
        init_db(SESSION)
        init_sentinel_db(NETWORK)
        init_sentinel_db(NETWORK)
        assert get_scan_contexts(SESSION) == []
        assert get_sentinel_contexts(NETWORK) == []


class TestPreL4Database:
    def test_missing_table_reads_as_none(self):
        init_db(SESSION)
        conn = db.get_connection(SESSION)
        try:
            conn.execute("DROP TABLE scan_contexts")
            conn.commit()
        finally:
            conn.close()
        assert get_scan_contexts(SESSION) is None

    def test_missing_sentinel_tables_read_as_none(self):
        init_sentinel_db(NETWORK)
        conn = db.get_sentinel_connection(NETWORK)
        try:
            conn.execute("DROP TABLE sentinel_observations")
            conn.commit()
        finally:
            conn.close()
        assert get_sentinel_observations(NETWORK) is None

    def test_an_old_database_gains_empty_tables_on_init(self):
        init_db(SESSION)
        conn = db.get_connection(SESSION)
        try:
            conn.execute("DROP TABLE scan_contexts")
            conn.commit()
        finally:
            conn.close()
        init_db(SESSION)
        assert _save_context(SESSION, _context_record(), "10.0.0.5") is True


class TestScanContextsAppendOnly:
    def test_an_identical_retry_appends_nothing(self):
        init_db(SESSION)
        assert save_scan_context(SESSION, _context_record(), "10.0.0.5") is True
        assert save_scan_context(SESSION, _context_record(), "10.0.0.5") is False
        assert len(get_scan_contexts(SESSION)) == 1

    def test_a_new_attempt_appends_a_new_row(self):
        init_db(SESSION)
        save_scan_context(SESSION, _context_record("ctx-1"), "10.0.0.5")
        save_scan_context(SESSION, _context_record("ctx-2"), "10.0.0.5")
        stored = get_scan_contexts(SESSION)
        assert [item["context_id"] for item in stored] == ["ctx-1", "ctx-2"]

    def test_a_new_attempt_never_erases_the_previous_completeness(self):
        init_db(SESSION)
        save_scan_context(SESSION, _context_record("ctx-1", completeness="complete"), "10.0.0.5")
        save_scan_context(SESSION, _context_record("ctx-2", completeness="failed"), "10.0.0.5")
        stored = {item["context_id"]: item for item in get_scan_contexts(SESSION)}
        assert stored["ctx-1"]["completeness"] == "complete"
        assert stored["ctx-2"]["completeness"] == "failed"

    def test_contexts_are_filterable_by_target_and_module(self):
        init_db(SESSION)
        save_scan_context(SESSION, _context_record("ctx-1"), "10.0.0.5")
        other = _context_record("ctx-2")
        other["module"] = "udp_scan"
        save_scan_context(SESSION, other, "10.0.0.6")
        assert [c["context_id"] for c in get_scan_contexts(SESSION, target_ip="10.0.0.5")] == ["ctx-1"]
        assert [c["context_id"] for c in get_scan_contexts(SESSION, module="udp_scan")] == ["ctx-2"]

    def test_a_context_requires_identity_and_module(self):
        init_db(SESSION)
        with pytest.raises(ValueError, match="context_id"):
            save_scan_context(SESSION, {"module": "tcp_scan", "started_at": "x"}, None)
        with pytest.raises(ValueError, match="started_at"):
            save_scan_context(SESSION, {"context_id": "c", "module": "m"}, None)

    def test_the_stored_json_round_trips(self):
        init_db(SESSION)
        record = _context_record()
        save_scan_context(SESSION, record, "10.0.0.5")
        stored = get_scan_contexts(SESSION)[0]
        for key in ("context_id", "completeness", "technique_effective", "requested_scope", "options"):
            assert stored[key] == record[key]


class TestSentinelContexts:
    def test_a_cycle_writes_context_and_observations(self):
        init_sentinel_db(NETWORK)
        appended_context, appended_rows = save_sentinel_cycle(
            NETWORK,
            _context_record("ctx-1"),
            IDENTITY,
            [_observation_row("ctx-1", port=443), _observation_row("ctx-1", protocol="host", port=None, state="up")],
        )
        assert appended_context is True
        assert appended_rows == 2
        assert len(get_sentinel_observations(NETWORK)) == 2

    def test_a_retried_cycle_is_idempotent(self):
        init_sentinel_db(NETWORK)
        payload = [_observation_row("ctx-1", port=443)]
        save_sentinel_cycle(NETWORK, _context_record("ctx-1"), IDENTITY, payload)
        appended_context, appended_rows = save_sentinel_cycle(
            NETWORK, _context_record("ctx-1"), IDENTITY, payload
        )
        assert appended_context is False
        assert appended_rows == 0
        assert len(get_sentinel_observations(NETWORK)) == 1

    def test_a_lower_coverage_cycle_never_erases_a_reliable_observation(self):
        init_sentinel_db(NETWORK)
        save_sentinel_cycle(
            NETWORK,
            _context_record("ctx-complete"),
            IDENTITY,
            [_observation_row("ctx-complete", port=443, state="closed")],
        )
        save_sentinel_cycle(
            NETWORK,
            _context_record("ctx-partial", completeness="incomplete"),
            IDENTITY,
            [_observation_row("ctx-partial", port=443, state="not_observed")],
        )
        rows = get_sentinel_observations(NETWORK, asset_id="10.0.0.5", protocol="tcp", port=443)
        assert {row["context_id"] for row in rows} == {"ctx-complete", "ctx-partial"}
        assert {row["state"] for row in rows} == {"closed", "not_observed"}

    def test_host_observation_is_null_port_not_a_missing_observation(self):
        init_sentinel_db(NETWORK)
        save_sentinel_context(NETWORK, _context_record("ctx-1"), IDENTITY)
        save_sentinel_observations(
            NETWORK, [_observation_row("ctx-1", protocol="host", port=None, state="up")]
        )
        rows = get_sentinel_observations(NETWORK, protocol="host")
        assert len(rows) == 1
        assert rows[0]["port"] is None
        assert rows[0]["state"] == "up"

    def test_an_observation_without_its_context_is_refused(self):
        """An observation is attributable only through its context."""
        init_sentinel_db(NETWORK)
        from sqlite3 import IntegrityError

        with pytest.raises(IntegrityError):
            save_sentinel_observations(
                NETWORK, [_observation_row("ctx-orphan", port=443)]
            )
        assert get_sentinel_observations(NETWORK) == []

    def test_contexts_are_filterable_by_exact_identity(self):
        init_sentinel_db(NETWORK)
        save_sentinel_context(NETWORK, _context_record("ctx-1"), IDENTITY)
        other = ("10.0.0.0/8", "10.0.0.1", "11:22:33:44:55:66")
        save_sentinel_context(NETWORK, _context_record("ctx-2"), other)
        stored = get_sentinel_contexts(NETWORK, IDENTITY)
        assert [item["context_id"] for item in stored] == ["ctx-1"]

    def test_baseline_rows_are_not_deduplicated_by_the_new_tables(self):
        init_sentinel_db(NETWORK)
        db.sentinel_save_asset(NETWORK, "asset-1", "10.0.0.5", "2026-12-20T10:00:00+00:00")
        sentinel_save_baseline_entry(
            NETWORK, "baseline-1", "asset-1", *IDENTITY, [443], None, "2026-12-20T10:00:00+00:00"
        )
        sentinel_save_baseline_entry(
            NETWORK, "baseline-2", "asset-1", *IDENTITY, [443], None, "2026-12-20T10:01:00+00:00"
        )
        entries = db.sentinel_get_baseline_entries(NETWORK, *IDENTITY)
        assert len(entries) == 2


class TestAtomicity:
    def test_a_failing_cycle_writes_nothing(self):
        init_sentinel_db(NETWORK)
        payload = [_observation_row("ctx-1", port=443)]
        original = db._sentinel_observation_id

        def explode(row):
            raise RuntimeError("boom")

        db._sentinel_observation_id = explode
        try:
            with pytest.raises(RuntimeError, match="boom"):
                save_sentinel_cycle(NETWORK, _context_record("ctx-1"), IDENTITY, payload)
        finally:
            db._sentinel_observation_id = original

        assert get_sentinel_contexts(NETWORK) == []
        assert get_sentinel_observations(NETWORK) == []


class TestProductionRoundTrip:
    """A production observation is stored with its full fidelity and read back."""

    def _production_observation(self):
        from datetime import datetime, timezone

        from core.process_control import RawNmapResult
        from core.scan_adapters import (
            ContextIdentity,
            ScanRun,
            build_audit_context,
            observation_row,
            project_port_observation,
        )
        from core.scan_context import Technique, certify_tcp_run

        document = """<?xml version="1.0"?>
<nmaprun scanner="nmap" args="nmap -sT" version="7.94" xmloutputversion="1.05">
  <scaninfo type="connect" protocol="tcp" numservices="1" services="443"/>
  <host>
    <status state="up" reason="syn-ack" reason_ttl="64"/>
    <address addr="10.0.0.5" addrtype="ipv4"/>
    <ports><port protocol="tcp" portid="443">
      <state state="closed" reason="reset" reason_ttl="64"/>
    </port></ports>
  </host>
  <runstats><finished time="1" elapsed="1" exit="success"/><hosts up="1" down="0" total="1"/></runstats>
</nmaprun>"""
        raw = RawNmapResult(
            argv_redacted=("nmap", "-sT"), returncode=0, stdout=document,
            stderr_redacted="", timed_out=False, cancelled=False,
            launch_error=None, duration=0.1,
        )
        invocation = _argv_invocation()
        certificate = certify_tcp_run(raw, invocation)
        identity = ContextIdentity(
            context_id="ctx-prod",
            module="tcp_scan",
            started_at=datetime(2026, 12, 20, 10, 0, tzinfo=timezone.utc),
            finished_at=datetime(2026, 12, 20, 10, 0, 1, tzinfo=timezone.utc),
            session_id=SESSION,
        )
        from core.scan_adapters import ScanRun as _SR
        run = _SR(invocation=invocation, raw=raw)
        from core.scan_adapters import build_audit_context as _ctx
        context = _ctx(run, identity, completeness=certificate.completeness)
        observation = project_port_observation(run, context, 443)
        row = observation_row(observation)
        return context, row

    def test_context_and_observation_round_trip(self):
        from core.scan_adapters import context_to_record

        init_sentinel_db(NETWORK)
        context, row = self._production_observation()
        record = context_to_record(context)
        appended_context, appended_rows = save_sentinel_cycle(
            NETWORK, record, IDENTITY, [row]
        )
        assert appended_context is True
        assert appended_rows == 1

        stored_context = get_sentinel_contexts(NETWORK, IDENTITY)[0]
        assert stored_context["completeness"] == "complete"
        assert stored_context["technique_effective"] == "tcp_connect"
        stored = get_sentinel_observations(NETWORK, asset_id="10.0.0.5", protocol="tcp", port=443)[0]
        assert stored["state"] == "closed"
        fidelity = json.loads(stored["observation_json"])
        assert fidelity["kind"] == "port"
        assert fidelity["state_origin"] == "explicit_port_element"
        assert fidelity["attribution"] == "attributed"
        assert fidelity["run_completeness"] == "complete"


def _argv_invocation():
    from core.scan_adapters import invocation_from_argv
    from core.scan_context import Technique

    return invocation_from_argv(
        ["nmap", "-sT", "10.0.0.5"], targets=("10.0.0.5",), requested_scope="443"
    )
