"""D1: proof/history distinction for port_not_open presentation (terminal and HTML)."""
import io
from unittest.mock import Mock

import pytest
from rich.console import Console

from core import database as db
from reports.sentinel_report import generate_sentinel_report
from sentinel.alerting import AlertCounter, EventStamp, process_changes
from sentinel.monitor import NetworkChange
from sentinel.monitor_view import (
    MonitorView,
    event_presentation_detail,
    port_not_open_label,
    presentation_detail,
    proof_is_valid,
)
from sentinel.whitelist import Whitelist
from tests.test_sentinel_notifications import HOST, NET, RUN, store

PROOF = {'observed': 'closed', 'consecutive': 2, 'scan': 'complete', 'run': RUN}
CLOSED = 'Port 80 closed (2 observations complètes consécutives)'
HISTORICAL = 'Port 80 not open (historique, preuve absente)'


def _change(port=80, *, closure=False):
    return NetworkChange('port_not_open', HOST, f'port {port} not open', 'evidence',
                         port=port, closure_confirmed=closure)


def _save_event(event_id, port, proof, detail=None):
    details = {
        'ip': HOST,
        'detail': detail if detail is not None else f'port {port} not open',
        'port': port,
        'whitelisted': False,
    }
    if proof is not None:
        details['proof'] = proof
    db.sentinel_save_event(NET, event_id, 'port_not_open', '2026-10-12T12:00:00+00:00',
                           None, details, False)
    return details


class TestProofContract:
    def test_full_valid_proof_is_confirmed(self):
        assert proof_is_valid(PROOF)
        assert port_not_open_label(80, 'port 80 not open', PROOF) == CLOSED

    def test_proof_absent_is_historical(self):
        change = _change()
        assert presentation_detail(change) == HISTORICAL

    @pytest.mark.parametrize('proof', [
        None,
        {},
        {'observed': 'closed'},
        {'observed': 'open', 'consecutive': 2, 'scan': 'complete', 'run': RUN},
        {'observed': 'closed', 'consecutive': 1, 'scan': 'complete', 'run': RUN},
        {'observed': 'closed', 'consecutive': True, 'scan': 'complete', 'run': RUN},
        {'observed': 'closed', 'consecutive': '2', 'scan': 'complete', 'run': RUN},
        {'observed': 'closed', 'consecutive': 2, 'scan': 'degraded', 'run': RUN},
        {'observed': 'closed', 'consecutive': 2, 'scan': 'complete', 'run': ' '},
        {'observed': 'closed', 'consecutive': 2, 'scan': 'complete', 'run': RUN, 'extra': 1},
    ])
    def test_missing_malformed_or_extra_proof_is_historical(self, proof):
        assert not proof_is_valid(proof)
        assert port_not_open_label(80, 'port 80 not open', proof) == HISTORICAL

    def test_proof_presence_alone_is_not_confirmation(self):
        assert not proof_is_valid({'proof': PROOF})


class TestOtherEvents:
    def test_non_port_event_keeps_detail_even_with_proof(self):
        change = NetworkChange('new_port', HOST, 'port 8080 opened', 'evidence', port=8080)
        assert presentation_detail(change, PROOF) == 'port 8080 opened'
        assert event_presentation_detail('new_port', 'port 8080 opened', port=8080,
                                         proof=PROOF) == 'port 8080 opened'


class TestTerminal:
    def test_terminal_paths_show_exact_labels(self, store, monkeypatch):
        shown = []
        monkeypatch.setattr('sentinel.alerting.display', shown.append)

        confirmed = AlertCounter(clock=store)
        process_changes([_change(closure=True)], RUN, Whitelist(), confirmed,
                        network_id=NET, stamp=EventStamp(NET, clock=store))
        assert shown[-1].plain == f'[INFO] {HOST} — {CLOSED}'

        historical = AlertCounter(clock=store)
        process_changes([_change()], RUN, Whitelist(), historical,
                        network_id=NET, stamp=EventStamp(NET, clock=store))
        assert shown[-1].plain == f'[INFO] {HOST} — {HISTORICAL}'

    def test_monitor_view_shows_exact_labels_and_no_json(self, store):
        counter = AlertCounter(clock=store)
        counter.bind(NET)
        out = io.StringIO()
        with MonitorView(NET, 60, counter, Console(file=out, width=120), session_id=RUN) as view:
            view.emit('12:00:00', _change(closure=True), event_id='evt-proof',
                      session_id=RUN, proof=PROOF)
            view.emit('12:00:01', _change(), event_id='evt-old', session_id=RUN)
        text = out.getvalue()
        assert CLOSED in text
        assert HISTORICAL in text
        assert view.rows[0][3] == CLOSED
        assert view.rows[1][3] == HISTORICAL
        assert '"observed"' not in text
        assert '"consecutive"' not in text


class TestHtmlReport:
    def test_report_distinguishes_proof_and_history(self, store, tmp_path):
        _save_event('evt-proof', 80, PROOF)
        _save_event('evt-old', 81, None)
        html = generate_sentinel_report(NET, tmp_path, store).read_text(encoding='utf-8')
        assert 'Port 80 closed (2 observations complètes consécutives)' in html
        assert 'Port 81 not open (historique, preuve absente)' in html
        assert '"observed"' not in html
        assert '"consecutive"' not in html
        assert '"proof"' not in html

    def test_report_does_not_rewrite_historical_event(self, store, tmp_path):
        details = _save_event('evt-old', 82, None)
        before = db.sentinel_get_events(NET)
        generate_sentinel_report(NET, tmp_path, store)
        after = db.sentinel_get_events(NET)
        assert after == before
        assert 'proof' not in after[0]['details']
        assert after[0]['details']['detail'] == details['detail'] == 'port 82 not open'

    def test_terminal_and_report_labels_match(self, store, monkeypatch, tmp_path):
        shown = []
        monkeypatch.setattr('sentinel.alerting.display', shown.append)
        counter = AlertCounter(clock=store)
        process_changes([_change(closure=True)], RUN, Whitelist(), counter,
                        network_id=NET, stamp=EventStamp(NET, clock=store))
        terminal = shown[-1].plain
        html = generate_sentinel_report(NET, tmp_path, store).read_text(encoding='utf-8')
        assert CLOSED in terminal
        assert CLOSED in html
        assert HISTORICAL not in terminal
