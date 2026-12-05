"""SENTINEL-NOTIF-01 — sentinel notifications list (masked quota consultation).

Real temporary session/network SQLite databases, real quota masking through
NotificationWindow/AlertCounter (no patching of the consultation path), socket
and subprocess blocked. No scans, no user data, no general suite.
"""
import datetime as dt
import hashlib
import io
import socket
import subprocess
import uuid
from unittest.mock import Mock

import pytest
from rich.console import Console
from typer.testing import CliRunner

from cli import app
from core import database as db, logger
from sentinel.alerting import AlertCounter, EventStamp, process_changes
from sentinel.monitor import NetworkChange
from sentinel.whitelist import Whitelist

runner = CliRunner()

NET = "notif-network"
RUN = "notif-run"
HOST = "192.0.2.10"
OTHER = "192.0.2.11"


class Clock:
    def __init__(self):
        self.value = dt.datetime(2026, 12, 1, 12, 0, 0, tzinfo=dt.timezone.utc)

    def __call__(self):
        return self.value

    def advance(self, seconds):
        self.value += dt.timedelta(seconds=seconds)


def _ts(offset=0):
    base = dt.datetime(2026, 12, 1, 12, 0, 0, tzinfo=dt.timezone.utc)
    return (base + dt.timedelta(seconds=offset)).isoformat()


@pytest.fixture
def store(tmp_path, monkeypatch):
    """Isolated home, network blocked, real SQLite.

    The shared Rich console keeps default (dynamic) stdout so CliRunner
    captures the command output; width 90 is stable across environments.
    """
    monkeypatch.setattr(db, "_real_user_home", lambda: tmp_path)
    monkeypatch.setattr(socket, "socket", Mock(side_effect=AssertionError("No network")))
    monkeypatch.setattr(subprocess, "Popen", Mock(side_effect=AssertionError("No scanner")))
    monkeypatch.setattr(logger, "_console", Console(width=90))
    db.init_db(RUN)
    db.save_session(RUN, target="192.0.2.0/24", profile="sentinel")
    db.init_sentinel_db(NET)
    db.sentinel_control_register(NET, "instance-1", RUN, 4242, _ts())
    return Clock()


def _send(clock, change, session=RUN, network=NET):
    counter = AlertCounter(clock=clock)
    return process_changes([change], session, Whitelist(), counter,
                           network_id=network, stamp=EventStamp(network, clock=clock))


def _event(event_id, change_type, ip, state, ts, finding_id=None, port=None):
    details = {"ip": ip, "detail": "evenement", "whitelisted": False}
    if finding_id:
        details["finding_id"] = finding_id
    if port is not None:
        details["port"] = port
    details["notification"] = {"version": 1, "state": state, "decided_at": ts}
    db.sentinel_save_event(NET, event_id, change_type, ts, None, details)
    return event_id


def _list(*args):
    return runner.invoke(app, ["sentinel", "notifications", "list", *args])


def _db_hash(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


# ---------------------------------------------------------------------------
# CA-1: a notification really masked by a saturated quota is retrieved.
# ---------------------------------------------------------------------------

def test_masked_notification_retrieved_after_masking(store):
    clock = store
    # Three emitted notifications exhaust the quota for HOST.
    for i in range(3):
        clock.advance(60)
        change = NetworkChange("new_port", HOST, f"port {8000 + i} opened", "test")
        assert len(_send(clock, change)) == 1
    # Fourth change on the same host inside the window is masked by the quota.
    clock.advance(60)
    masked_change = NetworkChange("new_port", HOST, "port 8080 opened", "test")
    assert _send(clock, masked_change) == []

    result = _list("--session", RUN, "--state", "masked")
    assert result.exit_code == 0, result.output
    out = result.output
    assert "NOTIFICATIONS MASQUEES" in out
    assert "1 notification(s) masquée(s)" in out
    # The masked event's Finding (saved before the emit decision) is linked.
    assert "1 avec Finding" in out
    assert "port 8080 opened" not in out  # detail is not the identity


def test_masked_observation_without_finding_retrieved(store):
    clock = store
    # Three emitted observations exhaust the quota for HOST (no Finding involved).
    for i in range(3):
        clock.advance(60)
        change = NetworkChange("host_not_observed", HOST, f"absence {i}", "test")
        assert _send(clock, change) == []  # NO_FINDING types never return Findings
    # Fourth observation inside the window: masked, no Finding at all.
    clock.advance(60)
    assert _send(clock, NetworkChange("host_not_observed", HOST, "absence 3", "test")) == []

    result = _list("--session", RUN, "--state", "masked")
    assert result.exit_code == 0, result.output
    out = result.output
    assert "OBSERVATIONS (sans Finding)" in out
    assert "1 notification(s) masquée(s)" in out
    assert "1 sans Finding" in out
    assert "0 avec Finding" in out


# ---------------------------------------------------------------------------
# CA-2: the five filters, individually and combined (AND).
# ---------------------------------------------------------------------------

def test_filter_session_mandatory_and_resolves_network(store):
    result = _list("--state", "masked")
    assert result.exit_code != 0  # Typer: missing required --session
    result = _list("--session", "ghost", "--state", "masked")
    assert result.exit_code == 1
    assert "Session inconnue" in result.output or "indéterminée" in result.output
    assert not (db._real_user_home() / ".netlab" / "sessions" / "ghost.db").exists()


def test_filter_session_refuses_non_sentinel_profile(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "_real_user_home", lambda: tmp_path)
    db.init_db("scan-sess")
    db.save_session("scan-sess", target="192.0.2.0/24", profile="normal")
    result = _list("--session", "scan-sess", "--state", "masked")
    assert result.exit_code == 1
    assert "non Sentinel" in result.output


def test_filter_state_masked_only(store):
    eid_ok = _event(str(uuid.uuid4()), "new_port", HOST, "masked", _ts(0))
    _event(str(uuid.uuid4()), "new_port", HOST, "confirmed", _ts(1))
    _event(str(uuid.uuid4()), "new_port", HOST, "whitelisted", _ts(2))
    _event(str(uuid.uuid4()), "new_port", HOST, "uncertain", _ts(3))

    events = db.sentinel_read_notification_events(NET, state="masked")
    assert [e["event_id"] for e in events] == [eid_ok]

    result = _list("--session", RUN, "--state", "confirmed")
    assert result.exit_code == 1
    assert "Valeur d'etat non prise en charge" in result.output or \
           "Valeur d'état non prise en charge" in result.output


def test_filter_host_exact_and_normalized(store):
    e1 = _event(str(uuid.uuid4()), "new_port", "192.0.2.10", "masked", _ts(0))
    _event(str(uuid.uuid4()), "new_port", "192.0.2.11", "masked", _ts(1))

    events = db.sentinel_read_notification_events(NET, state="masked", host="192.0.2.10")
    assert [e["event_id"] for e in events] == [e1]

    result = _list("--session", RUN, "--state", "masked", "--host", "192.0.2.10")
    assert result.exit_code == 0, result.output
    assert "1 notification(s)" in result.output

    result = _list("--session", RUN, "--state", "masked", "--host", "192.0.2.99")
    assert result.exit_code == 0, result.output
    assert "ne correspond aux filtres" in result.output

    result = _list("--session", RUN, "--state", "masked", "--host", "not-an-ip")
    assert result.exit_code == 1
    assert "Valeur d'hote invalide" in result.output or \
           "Valeur d'hôte invalide" in result.output


def test_filter_type_closed_enumeration(store):
    for t in ("new_host", "new_port", "mac_change", "host_not_observed",
              "port_not_open", "host_recovered", "scan_degraded"):
        _event(str(uuid.uuid4()), t, HOST, "masked", _ts(0))

    events = db.sentinel_read_notification_events(NET, state="masked", event_type="scan_degraded")
    assert len(events) == 1 and events[0]["type"] == "scan_degraded"

    result = _list("--session", RUN, "--state", "masked", "--type", "scan_degraded")
    assert result.exit_code == 0, result.output
    assert "scan_degraded" in result.output

    # host_ports_initialized is never masked: outside the enumeration.
    result = _list("--session", RUN, "--state", "masked", "--type", "host_ports_initialized")
    assert result.exit_code == 1
    assert "Type d'evenement inconnu" in result.output or \
           "Type d'événement inconnu" in result.output


def test_filter_since_inclusive_and_timezone(store):
    e1 = _event(str(uuid.uuid4()), "new_port", HOST, "masked", _ts(0))       # 12:00Z
    e2 = _event(str(uuid.uuid4()), "new_port", HOST, "masked", _ts(3600))    # 13:00Z
    e3 = _event(str(uuid.uuid4()), "new_port", HOST, "masked", _ts(7200))    # 14:00Z

    # Inclusive lower bound at 13:00Z: e2 and e3.
    events = db.sentinel_read_notification_events(
        NET, state="masked", since="2026-12-01T13:00:00+00:00")
    assert {e["event_id"] for e in events} == {e2, e3}
    assert e1 not in {e["event_id"] for e in events}

    result = _list("--session", RUN, "--state", "masked",
                   "--since", "2026-12-01T14:00:00+00:00")
    assert result.exit_code == 0, result.output
    assert "1 notification(s)" in result.output

    # Non-UTC offset converted correctly: 13:30+01:00 == 12:30Z → e2 and e3.
    events = db.sentinel_read_notification_events(
        NET, state="masked", since="2026-12-01T13:30:00+01:00")
    assert {e["event_id"] for e in events} == {e2, e3}

    # Naive timestamp rejected.
    with pytest.raises(ValueError):
        db.sentinel_read_notification_events(NET, state="masked", since="2026-12-01T13:00:00")
    result = _list("--session", RUN, "--state", "masked", "--since", "2026-12-01 13:00")
    assert result.exit_code == 1
    assert "since invalide" in result.output


def test_filters_combined_and_semantics(store):
    _event(str(uuid.uuid4()), "new_port", HOST, "masked", _ts(0))
    _event(str(uuid.uuid4()), "new_port", HOST, "masked", _ts(3600))
    _event(str(uuid.uuid4()), "scan_degraded", "192.0.2.0/24", "masked", _ts(3600))
    _event(str(uuid.uuid4()), "new_port", OTHER, "masked", _ts(7200))

    events = db.sentinel_read_notification_events(
        NET, state="masked", host=HOST, event_type="new_port",
        since="2026-12-01T13:00:00+00:00")
    assert len(events) == 1 and events[0]["ip"] == HOST

    result = _list("--session", RUN, "--state", "masked", "--host", HOST,
                   "--type", "new_port", "--since", "2026-12-01T13:00:00+00:00")
    assert result.exit_code == 0, result.output
    assert "1 notification(s) masquée(s)" in result.output
    assert "filtres actifs" in result.output


# ---------------------------------------------------------------------------
# CA-3: events with and without a Finding are both listed.
# ---------------------------------------------------------------------------

def test_with_finding_and_without_finding_both_listed(store):
    fid = str(uuid.uuid4())
    _event(str(uuid.uuid4()), "new_port", HOST, "masked", _ts(0), finding_id=fid)
    _event(str(uuid.uuid4()), "host_not_observed", HOST, "masked", _ts(1))

    result = _list("--session", RUN, "--state", "masked")
    assert result.exit_code == 0, result.output
    out = result.output
    assert "AVEC FINDING" in out
    assert "sans Finding" in out
    assert "1 avec Finding" in out
    assert "1 sans Finding" in out
    assert fid in out
    assert "sentinel findings show" in out


# ---------------------------------------------------------------------------
# CA-4: a Finding-linked event appears exactly once (no findings join).
# ---------------------------------------------------------------------------

def test_no_duplicate_for_finding_linked_event(store):
    fid = str(uuid.uuid4())
    # The Finding itself also exists in the session DB (like the real flow).
    _event(str(uuid.uuid4()), "new_port", HOST, "masked", _ts(0), finding_id=fid)

    result = _list("--session", RUN, "--state", "masked")
    assert result.exit_code == 0, result.output
    out = result.output
    assert out.count(fid) == 1
    assert "2 notification(s)" not in out
    assert "1 notification(s) masquée(s)" in out


# ---------------------------------------------------------------------------
# CA-5 / CA-6: consultation is read-only, no network, quota untouched.
# ---------------------------------------------------------------------------

def test_databases_unchanged_after_consultation(store):
    fid = str(uuid.uuid4())
    _event(str(uuid.uuid4()), "new_port", HOST, "masked", _ts(0), finding_id=fid)
    _event(str(uuid.uuid4()), "host_not_observed", HOST, "masked", _ts(1))

    session_db = db.get_db_path(RUN)
    network_db = db.get_sentinel_db_path(NET)
    before = (_db_hash(session_db), _db_hash(network_db))
    before_events = len(db.sentinel_get_events(NET))

    # The fixture blocks socket and Popen: any network/scan attempt fails the test.
    result = _list("--session", RUN, "--state", "masked")
    assert result.exit_code == 0, result.output

    after = (_db_hash(session_db), _db_hash(network_db))
    assert after == before
    assert len(db.sentinel_get_events(NET)) == before_events
    assert len(db.sentinel_read_findings(RUN)) == 0  # no Finding created by consultation


def test_quota_untouched_next_cycle(store):
    clock = store
    for i in range(3):
        clock.advance(60)
        assert len(_send(clock, NetworkChange("new_port", HOST, f"p {i}", "test"))) == 1
    clock.advance(60)
    assert _send(clock, NetworkChange("new_port", HOST, "p masked", "test")) == []

    result = _list("--session", RUN, "--state", "masked")
    assert result.exit_code == 0, result.output

    counter = AlertCounter(clock=clock)
    counter.bind(NET)
    summary = counter.summary()
    # The quota window is exactly what the sends left: 3 displayed, no free slot.
    assert summary[HOST]["displayed"] == 3
    assert summary[HOST]["available"] == 0

    # After the window passes, a new notification can be emitted again.
    clock.advance(3600)
    assert len(_send(clock, NetworkChange("new_port", HOST, "p next", "test"))) == 1


# ---------------------------------------------------------------------------
# CA-7: messages and exit codes for empty results and filter errors.
# ---------------------------------------------------------------------------

def test_empty_and_error_messages(store):
    result = _list("--session", RUN, "--state", "masked")
    assert result.exit_code == 0, result.output
    assert "Aucune notification masquée dans l'historique" in result.output

    _event(str(uuid.uuid4()), "new_port", HOST, "masked", _ts(0))
    _event(str(uuid.uuid4()), "new_port", OTHER, "masked", _ts(1))

    result = _list("--session", RUN, "--state", "masked", "--host", "192.0.2.99")
    assert result.exit_code == 0, result.output
    assert "ne correspond aux filtres" in result.output

    result = _list("--session", RUN, "--state", "masked", "--since", "2099-01-01T00:00:00+00:00")
    assert result.exit_code == 0, result.output
    assert "ne correspond aux filtres" in result.output


def test_unknown_network_session(store):
    db.init_db("orphan-run")
    db.save_session("orphan-run", target="192.0.2.0/24", profile="sentinel")
    result = _list("--session", "orphan-run", "--state", "masked")
    assert result.exit_code == 1
    assert "Aucun reseau Sentinel associe" in result.output or \
           "Aucun réseau Sentinel associé" in result.output


# ---------------------------------------------------------------------------
# scan_degraded is network-scoped: visible without --host, never with it.
# ---------------------------------------------------------------------------

def test_scan_degraded_network_scope(store):
    _event(str(uuid.uuid4()), "scan_degraded", "192.0.2.0/24", "masked", _ts(0))

    result = _list("--session", RUN, "--state", "masked", "--type", "scan_degraded")
    assert result.exit_code == 0, result.output
    assert "1 notification(s) masquée(s)" in result.output

    # An address filter never matches the CIDR key.
    result = _list("--session", RUN, "--state", "masked", "--type", "scan_degraded",
                   "--host", "192.0.2.10")
    assert result.exit_code == 0, result.output
    assert "ne correspond aux filtres" in result.output

    # A CIDR is not a valid --host value.
    result = _list("--session", RUN, "--state", "masked", "--host", "192.0.2.0/24")
    assert result.exit_code == 1
    assert "invalide" in result.output


# ---------------------------------------------------------------------------
# Narrow terminal: full identifiers, vertical layout.
# ---------------------------------------------------------------------------

def test_narrow_terminal_vertical_layout(store, monkeypatch):
    fid = str(uuid.uuid4())
    eid = _event(str(uuid.uuid4()), "new_port", HOST, "masked", _ts(0), finding_id=fid)
    monkeypatch.setattr(logger, "_console", Console(width=40))
    result = _list("--session", RUN, "--state", "masked")
    assert result.exit_code == 0, result.output
    out = result.output
    assert eid in out          # full UUID, never truncated
    assert fid in out
    assert len(eid) >= 36


def test_legacy_inconsistent_details_ignored(store):
    import sqlite3
    # Corrupt JSON details: ignored, never reconstructed.
    conn = sqlite3.connect(str(db.get_sentinel_db_path(NET)))
    conn.execute(
        "INSERT INTO events (id,timestamp,type,asset_id,details,resolved) "
        "VALUES (?,?,?,?,?,?)",
        (str(uuid.uuid4()), _ts(0), "new_port", None, "not json {", 0),
    )
    conn.commit()
    conn.close()
    # Wrong notification version: ignored.
    db.sentinel_save_event(NET, str(uuid.uuid4()), "new_port", _ts(1), None,
                           {"ip": HOST, "detail": "x", "whitelisted": False,
                            "notification": {"version": 2, "state": "masked",
                                             "decided_at": _ts(1)}})
    # Orphan finding_id: listed, not reconstructed.
    _event(str(uuid.uuid4()), "new_port", HOST, "masked", _ts(2),
           finding_id=str(uuid.uuid4()))

    result = _list("--session", RUN, "--state", "masked")
    assert result.exit_code == 0, result.output
    assert "1 notification(s) masquée(s)" in result.output
    assert "1 avec Finding" in result.output
