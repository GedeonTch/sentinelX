"""
tests/test_baseline_evidence.py — TOOL-01 L5 baseline write-path evidence

Covers the L5 contract on the real baseline write paths:

- learn_baseline / relearn record one append-only Sentinel context and one
  observation per host and per listed open port, in the same transaction as the
  baseline rows;
- store_recovered_host_baseline records its own evidence atomically on both the
  event and the legacy path;
- a lower-coverage cycle never masks an earlier, more reliable observation
  (dominant_observations), and never deletes the earlier rows;
- an unfiltered read of another NetworkIdentity never mixes observations;
- a rolled-back baseline write leaves no context and no observation behind.
"""

from __future__ import annotations

from unittest.mock import patch

import pytest

import core.database as db
import sentinel.baseline as baseline_mod
from sentinel.baseline import (
    NetworkIdentity,
    learn_baseline,
    store_recovered_host_baseline,
)
from sentinel.baseline_evidence import (
    COMPLETENESS_RANK,
    build_baseline_context,
    completeness_rank,
    dominant_observations,
)

SESSION = "baseline-evidence"
NET = "192.168.1.0/24"
IDENTITY = NetworkIdentity(NET, "192.168.1.1", "aa:aa:aa:aa:aa:aa")
OTHER = NetworkIdentity(NET, "192.168.1.1", "bb:bb:bb:bb:bb:bb")
SENTINEL_PORTS = "1-1024,3389,5432,3306,1433,8080,8443"
PLANNED = 1030


@pytest.fixture(autouse=True)
def isolated_env(tmp_path, monkeypatch):
    def sentinel_path(network_id: str):
        folder = tmp_path / "sentinel"
        folder.mkdir(parents=True, exist_ok=True)
        return folder / f"{network_id}.db"

    monkeypatch.setattr(db, "get_sentinel_db_path", sentinel_path)
    monkeypatch.setattr(db, "get_db_path", lambda sid: tmp_path / f"{sid}.db")
    db.init_sentinel_db(SESSION)
    monkeypatch.setattr(baseline_mod, "_get_arp_mac", lambda ip: "aa:bb:cc:dd:ee:ff")
    yield


def nmap_tcp_xml(ip="192.168.1.10", open_ports=(), planned=PLANNED):
    open_ports = sorted(open_ports)
    port_xml = "".join(
        f'<port protocol="tcp" portid="{p}">'
        f'<state state="open" reason="syn-ack"/><service name="svc{p}" method="table"/></port>'
        for p in open_ports
    )
    closed = planned - len(open_ports)
    extra = f'<extraports state="closed" count="{closed}"/>' if closed > 0 else ""
    return (
        '<?xml version="1.0"?>\n<nmaprun>'
        f'<scaninfo type="connect" protocol="tcp" numservices="{planned}" services="{SENTINEL_PORTS}"/>'
        f'<host><status state="up" reason="echo-reply"/>'
        f'<address addr="{ip}" addrtype="ipv4"/>'
        f"<ports>{port_xml}{extra}</ports></host>"
        '<runstats><finished exit="success"/></runstats>'
        "</nmaprun>"
    )


def ping_xml(*ips):
    hosts = "".join(
        f'<host><status state="up"/><address addr="{ip}" addrtype="ipv4"/></host>'
        for ip in ips
    )
    return f'<?xml version="1.0"?><nmaprun>{hosts}<runstats><finished exit="success"/></runstats></nmaprun>'


def learn(scans, *, force=False):
    with patch("sentinel.baseline._run_nmap_ping", return_value=ping_xml(*scans)):
        with patch(
            "sentinel.baseline._run_nmap_tcp",
            side_effect=lambda ip, profile, ports: scans[ip],
        ):
            return learn_baseline(NET, SESSION, IDENTITY, force_relearn=force)


class TestRanking:
    def test_ranking_is_a_total_order(self):
        ranks = [COMPLETENESS_RANK[key] for key in (
            baseline_mod.Completeness.COMPLETE,
            baseline_mod.Completeness.INCOMPLETE,
            baseline_mod.Completeness.UNKNOWN,
            baseline_mod.Completeness.TIMEOUT,
            baseline_mod.Completeness.FAILED,
            baseline_mod.Completeness.CANCELLED,
        )]
        assert ranks == sorted(ranks, reverse=True)
        assert len(set(ranks)) == len(ranks)

    def test_missing_or_unknown_completeness_ranks_below_every_value(self):
        assert completeness_rank(None) == -1
        assert completeness_rank("not-a-value") == -1
        assert completeness_rank("complete") == COMPLETENESS_RANK[
            baseline_mod.Completeness.COMPLETE
        ]


class TestLearnWritesEvidence:
    def test_learn_records_one_complete_context_and_its_observations(self):
        assert learn({"192.168.1.10": nmap_tcp_xml(open_ports=[22, 80])}) is True
        contexts = db.get_sentinel_contexts(SESSION, IDENTITY)
        assert len(contexts) == 1
        assert contexts[0]["completeness"] == "complete"
        assert contexts[0]["module"] == "learn_baseline"

        rows = db.get_sentinel_observations(SESSION, asset_id="192.168.1.10")
        assert rows is not None
        host_rows = [r for r in rows if r["protocol"] == "host"]
        port_rows = [r for r in rows if r["protocol"] == "tcp"]
        assert len(host_rows) == 1 and host_rows[0]["port"] is None
        assert sorted(r["port"] for r in port_rows) == [22, 80]

    def test_a_host_with_zero_open_ports_is_still_an_observation(self):
        assert learn({"192.168.1.10": nmap_tcp_xml(open_ports=[])}) is True
        rows = db.get_sentinel_observations(SESSION, asset_id="192.168.1.10")
        assert [r["protocol"] for r in rows] == ["host"]
        assert rows[0]["port"] is None

    def test_relearn_records_its_own_context_without_touching_the_previous_one(self):
        assert learn({"192.168.1.10": nmap_tcp_xml(open_ports=[22])}) is True
        assert learn({"192.168.1.10": nmap_tcp_xml(open_ports=[443])}, force=True) is True
        contexts = db.get_sentinel_contexts(SESSION, IDENTITY)
        assert [c["module"] for c in contexts] == ["learn_baseline", "relearn_baseline"]
        assert len({c["context_id"] for c in contexts}) == 2

    def test_partial_relearn_records_incomplete_coverage(self):
        assert learn({
            "192.168.1.10": nmap_tcp_xml(open_ports=[22]),
            "192.168.1.11": nmap_tcp_xml(ip="192.168.1.11", open_ports=[80]),
        }) is True
        assert learn({
            "192.168.1.10": nmap_tcp_xml(open_ports=[443]),
            "192.168.1.11": None,
        }, force=True) is True
        latest = db.get_sentinel_contexts(SESSION, IDENTITY)[-1]
        assert latest["completeness"] == "incomplete"
        assert "HOST_RETAINED" in latest["degradation_reasons"]

    def test_a_failed_learn_records_no_context(self):
        assert learn({"192.168.1.10": None}) is False
        assert db.get_sentinel_contexts(SESSION, IDENTITY) == []
        assert db.get_sentinel_observations(SESSION) == []

    def test_another_identity_never_sees_these_contexts(self):
        assert learn({"192.168.1.10": nmap_tcp_xml(open_ports=[22])}) is True
        assert db.get_sentinel_contexts(SESSION, OTHER) == []


class TestReducedRelearnPreservesReliableHosts:
    """D-11 / T16 — a confirmed relearn never turns discovery absence into deletion."""

    def test_unseen_hosts_are_preserved_and_the_cycle_is_incomplete(self):
        assert learn({
            "192.168.1.10": nmap_tcp_xml(open_ports=[22]),
            "192.168.1.11": nmap_tcp_xml(ip="192.168.1.11", open_ports=[80]),
        }) is True
        assert learn({"192.168.1.10": nmap_tcp_xml(open_ports=[22])}, force=True) is True

        stored = baseline_mod.get_baseline(SESSION, IDENTITY)
        assert {ip: entry.ports for ip, entry in stored.items()} == {
            "192.168.1.10": [22],
            "192.168.1.11": [80],
        }
        latest = db.get_sentinel_contexts(SESSION, IDENTITY)[-1]
        assert latest["completeness"] == "incomplete"
        assert "HOST_UNOBSERVED" in latest["degradation_reasons"]

    def test_no_observation_is_fabricated_for_a_preserved_host(self):
        assert learn({
            "192.168.1.10": nmap_tcp_xml(open_ports=[22]),
            "192.168.1.11": nmap_tcp_xml(ip="192.168.1.11", open_ports=[80]),
        }) is True
        contexts = db.get_sentinel_contexts(SESSION, IDENTITY)
        assert learn({"192.168.1.10": nmap_tcp_xml(open_ports=[443])}, force=True) is True

        rows = db.get_sentinel_observations(SESSION, asset_id="192.168.1.11")
        assert rows, "the first cycle's evidence must be kept"
        assert {row["context_id"] for row in rows} == {contexts[0]["context_id"]}
        dominant = dominant_observations(
            db.get_sentinel_observations(SESSION, asset_id="192.168.1.11"),
            db.get_sentinel_contexts(SESSION, IDENTITY),
        )
        assert dominant[("192.168.1.11", "host", None)]["context_id"] == contexts[0]["context_id"]
        assert dominant[("192.168.1.11", "tcp", 80)]["context_id"] == contexts[0]["context_id"]

    def test_a_preserved_host_keeps_its_asset_and_returns_with_an_update(self):
        assert learn({
            "192.168.1.10": nmap_tcp_xml(open_ports=[22]),
            "192.168.1.11": nmap_tcp_xml(ip="192.168.1.11", open_ports=[80]),
        }) is True
        first_asset = baseline_mod.get_baseline(SESSION, IDENTITY)["192.168.1.11"].asset_id
        assert learn({"192.168.1.10": nmap_tcp_xml(open_ports=[22])}, force=True) is True
        preserved = baseline_mod.get_baseline(SESSION, IDENTITY)["192.168.1.11"]
        assert preserved.ports == [80]
        assert preserved.asset_id == first_asset
        assert learn({
            "192.168.1.10": nmap_tcp_xml(open_ports=[22]),
            "192.168.1.11": nmap_tcp_xml(ip="192.168.1.11", open_ports=[443]),
        }, force=True) is True
        stored = baseline_mod.get_baseline(SESSION, IDENTITY)["192.168.1.11"]
        assert stored.ports == [443]
        # The asset identity is stable across the reduced and the full cycle,
        # and every cycle kept its own append-only evidence.
        assert stored.asset_id == first_asset
        assert db.get_sentinel_contexts(SESSION, IDENTITY)[-1]["completeness"] == "complete"
        assert len(db.get_sentinel_contexts(SESSION, IDENTITY)) == 3


class TestRecoveredHostWritesEvidence:
    def test_legacy_path_records_context_and_observations(self):
        store_recovered_host_baseline(SESSION, IDENTITY, "192.168.1.10", [22, 80])
        contexts = db.get_sentinel_contexts(SESSION, IDENTITY)
        assert len(contexts) == 1
        assert contexts[0]["module"] == "recover_host_baseline"
        assert contexts[0]["completeness"] == "complete"
        rows = db.get_sentinel_observations(SESSION, asset_id="192.168.1.10")
        assert sorted(r["port"] for r in rows if r["protocol"] == "tcp") == [22, 80]

    def test_atomic_event_path_records_context_and_observations(self):
        event = {
            "event_id": "evt-1",
            "type": "host_ports_initialized",
            "timestamp": "2026-12-20T10:00:00+00:00",
            "details": {"ip": "192.168.1.10", "ports": [443]},
            "resolved": True,
        }
        store_recovered_host_baseline(
            SESSION, IDENTITY, "192.168.1.10", [443], initialization_event=event
        )
        contexts = db.get_sentinel_contexts(SESSION, IDENTITY)
        assert len(contexts) == 1
        assert contexts[0]["module"] == "recover_host_baseline"
        rows = db.get_sentinel_observations(SESSION, asset_id="192.168.1.10")
        assert [r["port"] for r in rows if r["protocol"] == "tcp"] == [443]


class TestUpsertDirect:
    def test_upsert_records_context_and_observations(self):
        db.init_sentinel_db(SESSION)
        entries = [{"ip": "192.168.1.10", "mac": "aa", "ports": [22], "last_scan": "2026-12-20T10:00:00+00:00"}]
        context = build_baseline_context(
            network_id=SESSION,
            cycle_id="upsert-1",
            module="upsert_baseline",
            started_at=__import__("datetime").datetime(2026, 12, 20, 10, 0, tzinfo=__import__("datetime").timezone.utc),
            finished_at=__import__("datetime").datetime(2026, 12, 20, 10, 0, tzinfo=__import__("datetime").timezone.utc),
            completeness=baseline_mod.Completeness.COMPLETE,
            scope="22",
        )
        from core.scan_adapters import context_to_record
        from sentinel.baseline_evidence import build_host_observations

        rows = build_host_observations(
            context=context, entries=entries,
            timestamp=__import__("datetime").datetime(2026, 12, 20, 10, 0, tzinfo=__import__("datetime").timezone.utc),
        )
        db.sentinel_upsert_baseline_entries(
            SESSION, NET, IDENTITY.gateway_ip, IDENTITY.gateway_mac,
            entries, "2026-12-20T10:00:00+00:00",
            context_record=context_to_record(context),
            observation_rows=rows,
        )
        contexts = db.get_sentinel_contexts(SESSION, IDENTITY)
        assert [c["module"] for c in contexts] == ["upsert_baseline"]
        observed = db.get_sentinel_observations(SESSION, asset_id="192.168.1.10")
        assert sorted(r["port"] for r in observed if r["protocol"] == "tcp") == [22]


class TestLowerCoverageNeverErasesReliableObservation:
    def test_a_degraded_cycle_does_not_mask_a_complete_one(self):
        assert learn({"192.168.1.10": nmap_tcp_xml(open_ports=[22, 80])}) is True
        assert learn({
            "192.168.1.10": nmap_tcp_xml(open_ports=[443]),
            "192.168.1.11": None,
        }, force=True) is True

        observations = db.get_sentinel_observations(SESSION, asset_id="192.168.1.10")
        contexts = db.get_sentinel_contexts(SESSION, IDENTITY)
        # The earlier rows are still there: the store is append-only.
        assert {row["context_id"] for row in observations} == {
            c["context_id"] for c in contexts
        }

        dominant = dominant_observations(observations, contexts)
        host = dominant[("192.168.1.10", "host", None)]
        # Dominance is decided per subject: the degraded cycle cannot mask the
        # complete observation of the host or of its previously known ports.
        assert host["context_id"] == contexts[0]["context_id"]
        assert dominant[("192.168.1.10", "tcp", 22)]["context_id"] == contexts[0]["context_id"]
        assert dominant[("192.168.1.10", "tcp", 80)]["context_id"] == contexts[0]["context_id"]
        # A port only ever seen by the degraded cycle is still an honest
        # observation; nothing earlier existed for it to erase.
        assert dominant[("192.168.1.10", "tcp", 443)]["context_id"] == contexts[1]["context_id"]

    def test_a_more_reliable_cycle_wins_over_a_degraded_one(self):
        observations = [
            {"context_id": "c-degraded", "asset_id": "10.0.0.5", "protocol": "host",
             "port": None, "state": "up", "observed_at": "2026-12-20T10:00:02+00:00"},
            {"context_id": "c-complete", "asset_id": "10.0.0.5", "protocol": "host",
             "port": None, "state": "up", "observed_at": "2026-12-20T10:00:01+00:00"},
        ]
        contexts = [
            {"context_id": "c-degraded", "completeness": "incomplete"},
            {"context_id": "c-complete", "completeness": "complete"},
        ]
        winner = dominant_observations(observations, contexts)[("10.0.0.5", "host", None)]
        assert winner["context_id"] == "c-complete"

    def test_a_tie_keeps_the_most_recent_observation(self):
        observations = [
            {"context_id": "c1", "asset_id": "10.0.0.5", "protocol": "tcp",
             "port": 443, "state": "open", "observed_at": "2026-12-20T10:00:01+00:00"},
            {"context_id": "c2", "asset_id": "10.0.0.5", "protocol": "tcp",
             "port": 443, "state": "closed", "observed_at": "2026-12-20T10:00:02+00:00"},
        ]
        contexts = [
            {"context_id": "c1", "completeness": "complete"},
            {"context_id": "c2", "completeness": "complete"},
        ]
        winner = dominant_observations(observations, contexts)[("10.0.0.5", "tcp", 443)]
        assert winner["context_id"] == "c2"

    def test_an_observation_without_its_context_is_ignored(self):
        observations = [
            {"context_id": "c-missing", "asset_id": "10.0.0.5", "protocol": "host",
             "port": None, "state": "up", "observed_at": "2026-12-20T10:00:01+00:00"},
        ]
        assert dominant_observations(observations, []) == {}

    def test_a_pre_l4_database_yields_no_dominance_decision(self):
        assert dominant_observations(None, None) == {}
        assert dominant_observations([], []) == {}
