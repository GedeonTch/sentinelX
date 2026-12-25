"""D6-C3 — conservation des états TCP explicites par port (port_states).

Couvre :
- A. Stockage : apprendre avec plusieurs états explicites, relire, valider,
  conserver la sémantique de ``ports`` et ``services`` ;
- B. Transitions : FILTERED/UNCERTAIN/CLOSED/OPEN/inconnu -> OPEN ;
- C. Qualité : absence != FILTERED, extraports agrégés non attribués, scan
  incomplet/interrompu sans dégradation, état Nmap inconnu = incertain ;
- D. Rétrocompatibilité SQLite : ancienne base sans ``port_states``, migration
  répétable, préservation des autres champs ;
- E. Non-régression : type ``new_port`` et sévérité HIGH inchangés, preuves
  enrichies dans les détails d'événement.

Aucun scan réel : nmap et ARP sont remplacés, les bases sont temporaires.
"""

import json
import sqlite3
from unittest.mock import patch

import pytest

import core.database as db
import sentinel.baseline as baseline_mod
from core.database import normalize_port_states, parse_port_states, serialize_port_states
from core.finding import Severity
from core.process_control import ScanInterrupted
from detect.tcp_scan import (
    PortState,
    parse_sentinel_open_ports,
    parse_sentinel_tcp_observation,
)
from sentinel.alerting import (
    AlertCounter,
    EventStamp,
    _SEVERITY_MAP,
    _detail_extras,
    _make_finding,
    process_changes,
)
from sentinel.baseline import (
    NetworkIdentity,
    get_baseline,
    learn_baseline,
    port_states_from_entry,
    store_recovered_host_baseline,
)
from sentinel.monitor import CycleObservations, HostTcpObservation, NetworkChange
from sentinel.sentinel_manager import (
    NetworkState,
    _compute_port_transitions,
    _rebuild_transition_state,
)
from sentinel.whitelist import Whitelist

SESSION = "c3-port-states-test"
NET = "192.168.1.0/24"
HOST = "192.168.1.10"
IDENTITY = NetworkIdentity(NET, "192.168.1.1", "aa:aa:bb:bb:cc:01")
SENTINEL_PORTS = baseline_mod.SENTINEL_TCP_PORTS
PLANNED = 1030
NOW = "2026-12-24T10:00:00+00:00"


# ---------------------------------------------------------------------------
# Fixtures and XML builders
# ---------------------------------------------------------------------------

def sentinel_path(tmp_path):
    folder = tmp_path / "sentinel"
    folder.mkdir(parents=True, exist_ok=True)
    return lambda network_id: folder / f"{network_id}.db"


@pytest.fixture
def env(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "get_sentinel_db_path", sentinel_path(tmp_path))
    monkeypatch.setattr(db, "get_db_path", lambda sid: tmp_path / f"{sid}.db")
    monkeypatch.setattr(baseline_mod, "_get_arp_mac", lambda ip: "aa:bb:cc:dd:ee:01")
    db.init_sentinel_db(SESSION)
    return tmp_path


@pytest.fixture
def raw_env(tmp_path, monkeypatch):
    """Paths isolated, database NOT initialized (legacy-schema tests)."""
    monkeypatch.setattr(db, "get_sentinel_db_path", sentinel_path(tmp_path))
    monkeypatch.setattr(db, "get_db_path", lambda sid: tmp_path / f"{sid}.db")
    monkeypatch.setattr(baseline_mod, "_get_arp_mac", lambda ip: "aa:bb:cc:dd:ee:01")
    return tmp_path


def _port_xml(port, raw_state):
    if raw_state is None:
        return f'<port protocol="tcp" portid="{port}"/>'
    return (
        f'<port protocol="tcp" portid="{port}">'
        f'<state state="{raw_state}" reason="unknown"/></port>'
    )


def nmap_xml(
    ip=HOST,
    explicit=None,
    planned=PLANNED,
    *,
    extraports=None,
    services=SENTINEL_PORTS,
    finished="success",
    host_state="up",
    timedout=False,
    omit_ports=False,
    omit_runstats=False,
    extra_host_ip=None,
):
    """Build a complete nmap TCP XML (explicit states + extraports coverage)."""
    explicit = explicit or {}
    port_xml = "".join(_port_xml(port, state) for port, state in explicit.items())
    extra_xml = ""
    if extraports is None:
        remaining = planned - len(explicit)
        if remaining > 0:
            extra_xml = f'<extraports state="closed" count="{remaining}"/>'
    else:
        for group_state, count, ports_spec in extraports:
            er = f'<extrareasons ports="{ports_spec}"/>' if ports_spec else ""
            extra_xml += (
                f'<extraports state="{group_state}" count="{count}">{er}</extraports>'
            )
    timed = ' timedout="true"' if timedout else ""
    host = (
        f'<host{timed}><status state="{host_state}" reason="echo-reply"/>'
        f'<address addr="{ip}" addrtype="ipv4"/>'
        + ("" if omit_ports else f"<ports>{port_xml}{extra_xml}</ports>")
        + "</host>"
    )
    if extra_host_ip:
        host += (
            f'<host><status state="up"/><address addr="{extra_host_ip}" addrtype="ipv4"/>'
            "<ports></ports></host>"
        )
    runstats = "" if omit_runstats else f'<runstats><finished exit="{finished}"/></runstats>'
    return (
        '<?xml version="1.0"?>\n<nmaprun>'
        f'<scaninfo type="connect" protocol="tcp" numservices="{planned}" '
        f'services="{services}"/>'
        f"{host}{runstats}</nmaprun>"
    )


def ping_xml(*ips):
    hosts = "".join(
        f'<host><status state="up"/><address addr="{ip}" addrtype="ipv4"/></host>'
        for ip in ips
    )
    return (
        '<?xml version="1.0"?><nmaprun>'
        f'{hosts}<runstats><finished exit="success"/></runstats></nmaprun>'
    )


def learn(scans, *, force=False, ping=None):
    ips = list(scans)
    ping_result = ping if ping is not None else ping_xml(*ips)
    with patch("sentinel.baseline._run_nmap_ping", return_value=ping_result), \
         patch(
             "sentinel.baseline._run_nmap_tcp",
             side_effect=lambda ip, profile, ports: scans[ip],
         ):
        return learn_baseline(NET, SESSION, IDENTITY, force_relearn=force)


def raw(sql, params=()):
    conn = sqlite3.connect(str(db.get_sentinel_db_path(SESSION)))
    try:
        return conn.execute(sql, params).fetchall()
    finally:
        conn.close()


def baseline_state():
    return raw(
        "SELECT id, asset_id, ports, services, port_states, mac, last_scan "
        "FROM baseline ORDER BY id"
    )


# ---------------------------------------------------------------------------
# A. Stockage
# ---------------------------------------------------------------------------

class TestAStorage:
    def test_learn_stores_explicit_port_states_and_keeps_ports_services(self, env):
        explicit = {
            22: "open",
            23: "closed",
            80: "filtered",
            443: "open|filtered",
            3389: "unfiltered",
            5432: "closed|filtered",
            8443: "open",
        }
        assert learn({HOST: nmap_xml(explicit=explicit)}) is True

        entry = get_baseline(SESSION, IDENTITY)[HOST]
        assert entry.ports == [22, 8443]
        assert entry.port_states == {
            "22": {"state": "open", "raw": "open"},
            "23": {"state": "closed", "raw": "closed"},
            "80": {"state": "filtered", "raw": "filtered"},
            "443": {"state": "uncertain", "raw": "open|filtered"},
            "3389": {"state": "uncertain", "raw": "unfiltered"},
            "5432": {"state": "uncertain", "raw": "closed|filtered"},
            "8443": {"state": "open", "raw": "open"},
        }
        row = raw("SELECT ports, services, port_states FROM baseline")[0]
        assert json.loads(row[0]) == [22, 8443]
        assert row[1] == "{}"  # services semantics untouched
        assert json.loads(row[2]) == entry.port_states

    def test_database_roundtrip_deserializes_port_states(self, env):
        states = {
            "22": {"state": "open", "raw": "open"},
            "80": {"state": "filtered", "raw": "filtered"},
            "443": {"state": "uncertain", "raw": "open|filtered"},
        }
        db.sentinel_replace_baseline(
            SESSION, NET, IDENTITY.gateway_ip, IDENTITY.gateway_mac,
            [{"ip": HOST, "mac": "", "ports": [22], "port_states": states}],
            NOW, replace=True,
        )
        rows = db.sentinel_get_baseline_entries(
            SESSION, NET, IDENTITY.gateway_ip, IDENTITY.gateway_mac,
        )
        assert rows[0]["ports"] == [22]
        assert rows[0]["port_states"] == states
        assert rows[0]["services"] == "{}"
        assert get_baseline(SESSION, IDENTITY)[HOST].port_states == states

    @pytest.mark.parametrize("bad_port_states", [
        {"0": {"state": "open"}},
        {"65536": {"state": "open"}},
        {"022": {"state": "open"}},
        {"abc": {"state": "open"}},
        {80: {"state": "bogus"}},
        {"80": {"state": "open", "unexpected": 1}},
        {"80": {"state": "open", "raw": ""}},
        {"80": {"state": "open", "raw": 12}},
        {"80": "open"},
        ["80"],
    ])
    def test_port_states_validation_rejects_invalid_values(self, bad_port_states):
        with pytest.raises(ValueError):
            normalize_port_states(bad_port_states)
        with pytest.raises(ValueError):
            serialize_port_states(bad_port_states)

    def test_port_states_validation_accepts_int_keys_and_canonicalizes(self):
        assert normalize_port_states({80: {"state": "filtered"}}) == {
            "80": {"state": "filtered"},
        }
        assert parse_port_states('{"22": {"state": "open", "raw": "open"}}') == {
            "22": {"state": "open", "raw": "open"},
        }
        assert parse_port_states("{}") == {}
        with pytest.raises(ValueError):
            parse_port_states("not json")
        with pytest.raises(ValueError):
            parse_port_states({"22": {"state": "open"}, "80": {"state": "bogus"}})

    def test_invalid_port_states_rejected_on_write_and_rolled_back(self, env):
        with pytest.raises(ValueError):
            db.sentinel_replace_baseline(
                SESSION, NET, IDENTITY.gateway_ip, IDENTITY.gateway_mac,
                [{"ip": HOST, "mac": "", "ports": [80],
                  "port_states": {"80": {"state": "bogus"}}}],
                NOW, replace=True,
            )
        assert raw("SELECT COUNT(*) FROM baseline") == [(0,)]

    def test_recovered_host_baseline_stores_port_states(self, env):
        states = {
            "22": {"state": "open", "raw": "open"},
            "80": {"state": "filtered", "raw": "filtered"},
        }
        event = {
            "event_id": "evt-recovered-c3",
            "type": "host_ports_initialized",
            "timestamp": NOW,
            "details": {"ip": HOST, "detail": "ports initialized"},
            "resolved": True,
        }
        store_recovered_host_baseline(
            SESSION, IDENTITY, HOST, [22],
            initialization_event=event, port_states=states,
        )
        entry = get_baseline(SESSION, IDENTITY)[HOST]
        assert entry.ports == [22]
        assert entry.port_states == states


# ---------------------------------------------------------------------------
# B. Transitions
# ---------------------------------------------------------------------------

def state_for(ip, open_ports=(), previous=None):
    return NetworkState(
        stamp=EventStamp(SESSION),
        known_hosts={ip},
        initial_ports={ip: list(open_ports)},
        ports_initialized={ip: True},
        open_ports={ip: set(open_ports)},
        port_absent_count={},
        notified_port_not_open={},
        host_absent_count={},
        host_not_observed=set(),
        target_network=NET,
        port_states={ip: dict(previous or {})},
    )


def cycle_for(ip, states):
    open_ports = sorted(p for p, s in states.items() if s is PortState.OPEN)
    obs = HostTcpObservation(ip=ip, ports=open_ports, states=states)
    return CycleObservations(
        current_hosts=[ip],
        ping_hosts=[ip],
        host_arp_status={},
        tcp_observations={ip: obs},
        candidate_changes=[],
        ping_failed=False,
        services_degraded=False,
    )


class TestBTransitions:
    def test_filtered_to_open_emits_new_port_with_previous_state(self):
        st = state_for(HOST, open_ports=[22], previous={22: "open", 80: "filtered"})
        changes = _compute_port_transitions(
            cycle_for(HOST, {22: PortState.OPEN, 80: PortState.OPEN}), st,
        )
        assert [c.change_type for c in changes] == ["new_port"]
        change = changes[0]
        assert change.port == 80
        assert change.previous_state == "filtered"
        assert change.current_state == "open"
        assert "previously observed filtered" in change.evidence
        assert "not a certain prior opening" in change.evidence

    def test_uncertain_to_open_emits_new_port_with_uncertainty_context(self):
        st = state_for(HOST, open_ports=[22], previous={22: "open", 80: "uncertain"})
        changes = _compute_port_transitions(
            cycle_for(HOST, {22: PortState.OPEN, 80: PortState.OPEN}), st,
        )
        assert [c.change_type for c in changes] == ["new_port"]
        change = changes[0]
        assert change.previous_state == "uncertain"
        assert change.current_state == "open"
        assert "uncertain state" in change.evidence
        assert "not a certain prior opening" in change.evidence

    def test_closed_to_open_emits_new_port_with_real_transition(self):
        st = state_for(HOST, open_ports=[22], previous={22: "open", 80: "closed"})
        changes = _compute_port_transitions(
            cycle_for(HOST, {22: PortState.OPEN, 80: PortState.OPEN}), st,
        )
        assert [c.change_type for c in changes] == ["new_port"]
        change = changes[0]
        assert change.previous_state == "closed"
        assert change.current_state == "open"
        assert "previously observed closed" in change.evidence
        assert "real state transition" in change.evidence

    def test_open_to_open_emits_no_event(self):
        st = state_for(HOST, open_ports=[22, 80], previous={22: "open", 80: "open"})
        changes = _compute_port_transitions(
            cycle_for(HOST, {22: PortState.OPEN, 80: PortState.OPEN}), st,
        )
        assert changes == []

    def test_never_observed_port_keeps_current_behaviour(self):
        st = state_for(HOST, open_ports=[22], previous={22: "open"})
        changes = _compute_port_transitions(
            cycle_for(HOST, {22: PortState.OPEN, 999: PortState.OPEN}), st,
        )
        assert [c.change_type for c in changes] == ["new_port"]
        change = changes[0]
        assert change.port == 999
        assert change.previous_state is None
        assert change.current_state is None
        assert change.evidence == f"Port 999/tcp open on {HOST} in a complete TCP scan."
        assert "previous_state" not in _detail_extras(change)

    def test_multiple_ports_with_different_previous_states(self):
        previous = {22: "open", 80: "filtered", 443: "closed", 3389: "uncertain"}
        st = state_for(HOST, open_ports=[22], previous=previous)
        observed = {
            22: PortState.OPEN,
            80: PortState.OPEN,
            443: PortState.OPEN,
            3389: PortState.OPEN,
            999: PortState.OPEN,
        }
        changes = _compute_port_transitions(cycle_for(HOST, observed), st)
        by_port = {c.port: c for c in changes}
        assert set(by_port) == {80, 443, 3389, 999}
        assert all(c.change_type == "new_port" for c in changes)
        assert by_port[80].previous_state == "filtered"
        assert by_port[443].previous_state == "closed"
        assert by_port[3389].previous_state == "uncertain"
        assert by_port[999].previous_state is None
        assert 22 not in by_port

    def test_restart_rebuilds_baseline_port_states_for_contextual_new_port(self, env):
        db.sentinel_replace_baseline(
            SESSION, NET, IDENTITY.gateway_ip, IDENTITY.gateway_mac,
            [{"ip": HOST, "mac": "", "ports": [22],
              "port_states": {
                  "22": {"state": "open", "raw": "open"},
                  "80": {"state": "filtered", "raw": "filtered"},
              }}],
            NOW, replace=True,
        )
        baseline = get_baseline(SESSION, IDENTITY)
        st = _rebuild_transition_state(SESSION, baseline)
        assert st is not None
        assert st.port_states[HOST] == {22: "open", 80: "filtered"}
        changes = _compute_port_transitions(
            cycle_for(HOST, {22: PortState.OPEN, 80: PortState.OPEN}), st,
        )
        assert [c.change_type for c in changes] == ["new_port"]
        assert changes[0].port == 80
        assert changes[0].previous_state == "filtered"


# ---------------------------------------------------------------------------
# C. Qualité des observations
# ---------------------------------------------------------------------------

class TestCObservationQuality:
    def test_absent_port_is_never_inferred_as_filtered(self, env):
        xml = nmap_xml(explicit={22: "open"})
        obs = parse_sentinel_tcp_observation(xml, HOST, SENTINEL_PORTS)
        assert obs is not None
        assert obs.explicit_ports == frozenset({22})
        assert set(obs.states) == set(range(1, 1025)) | {3389, 5432, 3306, 1433, 8080, 8443}
        assert "80" not in {str(p) for p in obs.explicit_ports}
        assert parse_sentinel_open_ports(xml, HOST, SENTINEL_PORTS) == [22]

        assert learn({HOST: xml}) is True
        assert set(get_baseline(SESSION, IDENTITY)[HOST].port_states) == {"22"}

    def test_aggregated_extraports_never_attributes_individual_ports(self, env):
        xml = nmap_xml(
            explicit={22: "open"},
            extraports=[("filtered", PLANNED - 1, None)],
        )
        obs = parse_sentinel_tcp_observation(xml, HOST, SENTINEL_PORTS)
        assert obs is not None
        assert obs.explicit_ports == frozenset({22})
        assert obs.states[80] is PortState.FILTERED  # monitor state unchanged
        assert learn({HOST: xml}) is True
        stored = get_baseline(SESSION, IDENTITY)[HOST].port_states
        assert set(stored) == {"22"}  # no arbitrary port 80/1024 attribution

    def test_extrareasons_explicit_ports_are_recorded_with_group_raw_state(self, env):
        xml = nmap_xml(
            explicit={22: "open"},
            extraports=[
                ("filtered", 2, "80,443"),
                ("closed", PLANNED - 3, None),
            ],
        )
        obs = parse_sentinel_tcp_observation(xml, HOST, SENTINEL_PORTS)
        assert obs is not None
        assert obs.explicit_ports == frozenset({22, 80, 443})
        assert learn({HOST: xml}) is True
        stored = get_baseline(SESSION, IDENTITY)[HOST].port_states
        assert stored == {
            "22": {"state": "open", "raw": "open"},
            "80": {"state": "filtered", "raw": "filtered"},
            "443": {"state": "filtered", "raw": "filtered"},
        }

    def test_incomplete_scan_never_degrades_existing_baseline(self, env):
        explicit = {22: "open", 80: "filtered"}
        assert learn({HOST: nmap_xml(explicit=explicit)}) is True
        before = baseline_state()
        entry_before = get_baseline(SESSION, IDENTITY)[HOST]

        partial = nmap_xml(explicit=explicit, omit_runstats=True)
        assert learn({HOST: partial}, force=True) is False
        assert baseline_state() == before
        assert get_baseline(SESSION, IDENTITY)[HOST].ports == entry_before.ports
        assert get_baseline(SESSION, IDENTITY)[HOST].port_states == entry_before.port_states

    def test_incomplete_scan_for_one_host_keeps_its_previous_states(self, env):
        other = "192.168.1.11"
        scans = {
            HOST: nmap_xml(explicit={22: "open", 80: "filtered"}),
            other: nmap_xml(ip=other, explicit={443: "open"}),
        }
        assert learn(scans) is True
        before = get_baseline(SESSION, IDENTITY)[HOST]

        scans2 = {
            HOST: nmap_xml(explicit={22: "open", 80: "open"}, omit_ports=True),
            other: nmap_xml(ip=other, explicit={443: "open"}),
        }
        assert learn(scans2, force=True) is True
        after = get_baseline(SESSION, IDENTITY)[HOST]
        assert after.ports == before.ports
        assert after.port_states == before.port_states
        assert after.last_scan == before.last_scan

    def test_interrupted_scan_invents_no_state(self, env):
        assert learn({HOST: nmap_xml(explicit={22: "open", 80: "filtered"})}) is True
        before = baseline_state()
        with patch("sentinel.baseline._run_nmap_ping", return_value=ping_xml(HOST)), \
             patch("sentinel.baseline._run_nmap_tcp", side_effect=ScanInterrupted("stop")):
            with pytest.raises(ScanInterrupted):
                learn_baseline(NET, SESSION, IDENTITY, force_relearn=True)
        assert baseline_state() == before

    def test_unknown_nmap_state_is_stored_as_uncertain_without_open_closed_conversion(self, env):
        xml = nmap_xml(explicit={80: "bogus", 443: "open"})
        obs = parse_sentinel_tcp_observation(xml, HOST, SENTINEL_PORTS)
        assert obs is not None
        assert obs.states[80] is PortState.UNCERTAIN
        assert learn({HOST: xml}) is True
        entry = get_baseline(SESSION, IDENTITY)[HOST]
        assert entry.ports == [443]
        assert entry.port_states["80"] == {"state": "uncertain", "raw": "bogus"}

        st = state_for(HOST, open_ports=[443], previous={443: "open", 80: "uncertain"})
        changes = _compute_port_transitions(
            cycle_for(HOST, {443: PortState.OPEN, 80: PortState.OPEN}), st,
        )
        assert [c.change_type for c in changes] == ["new_port"]
        assert changes[0].previous_state == "uncertain"

    def test_missing_state_element_is_uncertain_without_raw(self, env):
        xml = nmap_xml(explicit={80: None, 443: "open"})
        obs = parse_sentinel_tcp_observation(xml, HOST, SENTINEL_PORTS)
        assert obs is not None
        assert obs.states[80] is PortState.UNCERTAIN
        assert learn({HOST: xml}) is True
        assert get_baseline(SESSION, IDENTITY)[HOST].port_states["80"] == {
            "state": "uncertain",
        }


# ---------------------------------------------------------------------------
# D. Rétrocompatibilité SQLite
# ---------------------------------------------------------------------------

def create_legacy_db(path, *, services='{"legacy": true}', ports="[22, 80]"):
    conn = sqlite3.connect(str(path))
    try:
        conn.executescript(
            """
            CREATE TABLE assets (
                id TEXT PRIMARY KEY, ip TEXT NOT NULL, mac TEXT,
                hostname TEXT, os TEXT, first_seen TEXT NOT NULL,
                active INTEGER NOT NULL DEFAULT 1
            );
            CREATE TABLE baseline (
                id TEXT PRIMARY KEY,
                asset_id TEXT NOT NULL,
                target_network TEXT NOT NULL DEFAULT '',
                gateway_ip TEXT NOT NULL DEFAULT '',
                gateway_mac TEXT NOT NULL DEFAULT '',
                ports TEXT NOT NULL DEFAULT '[]',
                services TEXT NOT NULL DEFAULT '{}',
                mac TEXT, gateway TEXT, dns TEXT,
                last_scan TEXT NOT NULL,
                FOREIGN KEY (asset_id) REFERENCES assets(id)
            );
            CREATE TABLE events (
                id TEXT PRIMARY KEY, timestamp TEXT NOT NULL, type TEXT NOT NULL,
                asset_id TEXT, details TEXT NOT NULL DEFAULT '{}',
                resolved INTEGER NOT NULL DEFAULT 0,
                FOREIGN KEY (asset_id) REFERENCES assets(id)
            );
            """
        )
        conn.execute(
            "INSERT INTO assets (id,ip,mac,first_seen,active) VALUES (?,?,?,?,1)",
            ("asset-legacy", HOST, "aa:bb:cc:dd:ee:01", NOW),
        )
        conn.execute(
            "INSERT INTO baseline "
            "(id,asset_id,target_network,gateway_ip,gateway_mac,ports,services,mac,last_scan) "
            "VALUES (?,?,?,?,?,?,?,?,?)",
            ("row-legacy", "asset-legacy", NET, IDENTITY.gateway_ip,
             IDENTITY.gateway_mac, ports, services, "aa:bb:cc:dd:ee:01", NOW),
        )
        conn.commit()
    finally:
        conn.close()


class TestDBackwardCompatibility:
    def test_legacy_baseline_without_port_states_is_readable(self, raw_env):
        create_legacy_db(db.get_sentinel_db_path(SESSION))
        entries = db.sentinel_get_baseline_entries(
            SESSION, NET, IDENTITY.gateway_ip, IDENTITY.gateway_mac,
        )
        assert entries[0]["ports"] == [22, 80]
        assert entries[0]["port_states"] == {}
        assert entries[0]["services"] == '{"legacy": true}'
        entry = get_baseline(SESSION, IDENTITY)[HOST]
        assert entry.ports == [22, 80]
        assert entry.port_states == {}
        assert entry.mac == "aa:bb:cc:dd:ee:01"
        assert entry.last_scan == NOW

    def test_migration_adds_column_preserves_data_and_is_repeatable(self, raw_env):
        create_legacy_db(db.get_sentinel_db_path(SESSION))
        db.init_sentinel_db(SESSION)
        db.init_sentinel_db(SESSION)  # repeatable, no error, no corruption
        columns = [row[1] for row in raw("PRAGMA table_info(baseline)")]
        assert "port_states" in columns
        rows = raw(
            "SELECT ports, services, port_states, mac, last_scan FROM baseline",
        )
        assert len(rows) == 1
        assert json.loads(rows[0][0]) == [22, 80]
        assert rows[0][1] == '{"legacy": true}'
        assert rows[0][2] == "{}"
        assert rows[0][3] == "aa:bb:cc:dd:ee:01"
        assert rows[0][4] == NOW

    def test_migration_happens_on_write_path_for_existing_database(self, raw_env):
        create_legacy_db(db.get_sentinel_db_path(SESSION))
        db.sentinel_replace_baseline(
            SESSION, NET, IDENTITY.gateway_ip, IDENTITY.gateway_mac,
            [{"ip": HOST, "mac": "", "ports": [22],
              "port_states": {"22": {"state": "open", "raw": "open"},
                              "80": {"state": "filtered", "raw": "filtered"}}}],
            NOW, replace=True,
        )
        columns = [row[1] for row in raw("PRAGMA table_info(baseline)")]
        assert "port_states" in columns
        entry = get_baseline(SESSION, IDENTITY)[HOST]
        assert entry.port_states["80"] == {"state": "filtered", "raw": "filtered"}

    def test_legacy_open_ports_keep_historical_meaning(self, raw_env):
        create_legacy_db(db.get_sentinel_db_path(SESSION), ports="[22, 80]")
        db.init_sentinel_db(SESSION)
        entry = get_baseline(SESSION, IDENTITY)[HOST]
        assert port_states_from_entry(entry) == {22: "open", 80: "open"}
        st = _rebuild_transition_state(SESSION, get_baseline(SESSION, IDENTITY))
        assert st is not None
        # Open 22 and 80 stay known; a genuinely new port 999 keeps current behaviour.
        changes = _compute_port_transitions(
            cycle_for(HOST, {
                22: PortState.OPEN, 80: PortState.OPEN, 999: PortState.OPEN,
            }),
            st,
        )
        assert [(c.port, c.change_type, c.previous_state) for c in changes] == [
            (999, "new_port", None),
        ]


# ---------------------------------------------------------------------------
# E. Non-régression (type, sévérité, preuves)
# ---------------------------------------------------------------------------

class TestENonRegression:
    def test_new_port_type_and_high_severity_unchanged(self):
        assert _SEVERITY_MAP["new_port"] is Severity.HIGH
        change = NetworkChange(
            change_type="new_port",
            asset_ip=HOST,
            detail="port 80 opened",
            evidence="Port 80/tcp open on ...",
            port=80,
            previous_state="filtered",
            current_state="open",
        )
        finding = _make_finding(change, SESSION, "f-c3", NOW)
        assert finding.severity is Severity.HIGH
        assert finding.target_port == 80

    def test_event_details_keep_previous_and_current_state_when_known(self, tmp_path, monkeypatch):
        monkeypatch.setattr(db, "get_sentinel_db_path", sentinel_path(tmp_path))
        monkeypatch.setattr(db, "get_db_path", lambda sid: tmp_path / f"{sid}.db")
        db.init_sentinel_db(SESSION)
        db.init_db(SESSION)
        db.save_session(SESSION, target=NET)

        change = NetworkChange(
            change_type="new_port",
            asset_ip=HOST,
            detail="port 80 opened",
            evidence="Port 80/tcp open ... previously observed filtered ...",
            port=80,
            previous_state="filtered",
            current_state="open",
        )
        process_changes(
            [change], SESSION, Whitelist(), AlertCounter(),
            network_id=SESSION, stamp=EventStamp(SESSION),
        )
        (event,) = db.sentinel_get_events(SESSION)
        assert event["type"] == "new_port"
        assert event["details"]["detail"] == "port 80 opened"
        assert event["details"]["previous_state"] == "filtered"
        assert event["details"]["current_state"] == "open"
        assert event["details"]["port"] == 80
        findings = db.get_findings(SESSION)
        assert len(findings) == 1
        assert findings[0].severity is Severity.HIGH
