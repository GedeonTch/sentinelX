"""tests/test_sxag_registry_canonical.py — Lot 3 : serialisation et journal.

Couvre V2.1 §6.1 (profil deterministe), §6.2 (chaine, sequences, lignes
incompletes) et les refus de lecture.
"""

import hashlib
import json
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from sxag.registry import (  # noqa: E402
    EVENT_MEMBERS,
    ZERO_HASH,
    BlockedError,
    build_event,
    canonical_json,
    event_hash,
    parse_event_line,
    parse_json_strict,
    read_journal,
    serialize_event,
    verify_chain,
)
from sxag.registry import events as ev  # noqa: E402


def _event(seq=1, prev=ZERO_HASH, event_type="PREPARE", tx_id="tx-1", payload=None):
    return build_event(
        journal_id="journal-test",
        seq=seq,
        event_type=event_type,
        tx_id=tx_id,
        occurred_at="2026-12-11T10:00:00Z",
        actor_ref="writer-1",
        declared_role="registry_writer",
        payload=payload if payload is not None else {"value": "a"},
        prev_event_hash=prev,
    )


# ------------------------------------------------------------------ canonique

def test_canonical_json_sorts_keys_and_has_no_space():
    assert canonical_json({"b": 1, "a": "x"}) == b'{"a":"x","b":1}'


def test_canonical_json_escapes_controls_as_lowercase_u00xx():
    assert canonical_json("a\x00\n\"") == b'"a\\u0000\\u000a\\""'


def test_canonical_json_keeps_unicode_without_normalization():
    assert canonical_json("e\u0301") == '"e\u0301"'.encode("utf-8")


def test_canonical_json_refuses_floats_and_non_string_keys():
    for value in (1.5, {"a": 2.0}, {1: "x"}):
        with pytest.raises(BlockedError):
            canonical_json(value)


def test_parse_json_strict_refuses_duplicates_and_floats():
    with pytest.raises(BlockedError):
        parse_json_strict(b'{"a":1,"a":2}')
    with pytest.raises(BlockedError):
        parse_json_strict(b'{"a":1.5}')


def test_parse_json_strict_refuses_bom():
    with pytest.raises(BlockedError):
        parse_json_strict(b"\xef\xbb\xbf{}")


# ------------------------------------------------------------------- evenements

def test_event_members_and_hash_are_deterministic():
    first = _event()
    second = _event()
    assert first == second
    assert set(first) == set(EVENT_MEMBERS)
    assert first["event_hash"] == event_hash(first)


def test_event_hash_matches_independent_computation():
    event = _event()
    body = {key: value for key, value in event.items() if key != "event_hash"}
    manual = hashlib.sha256(
        ev.EVENT_DOMAIN + json.dumps(body, sort_keys=True, separators=(",", ":"),
                                     ensure_ascii=False).encode("utf-8")
    ).hexdigest()
    assert event["event_hash"] == manual


def test_event_hash_is_identical_across_processes():
    code = (
        "import sys\n"
        "sys.path.insert(0, {repo!r})\n"
        "from sxag.registry import build_event, ZERO_HASH\n"
        "print(build_event(journal_id='journal-test', seq=1, event_type='PREPARE', tx_id='tx-1',"
        " occurred_at='2026-12-11T10:00:00Z', actor_ref='writer-1',"
        " declared_role='registry_writer', payload={{'a': 'b'}},"
        " prev_event_hash=ZERO_HASH)['event_hash'])\n"
    ).format(repo=str(REPO))
    outputs = []
    for _ in range(2):
        proc = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=False)
        assert proc.returncode == 0, proc.stderr
        outputs.append(proc.stdout.strip())
    assert outputs[0] == outputs[1] == _event(payload={"a": "b"})["event_hash"]


def test_first_event_prev_hash_is_zero_and_chain_verifies():
    first = _event(seq=1)
    second = _event(seq=2, prev=first["event_hash"], event_type="COMMIT", tx_id="tx-1")
    assert first["prev_event_hash"] == ZERO_HASH
    assert verify_chain([first, second]) == {
        "events": 2,
        "last_seq": 2,
        "last_event_hash": second["event_hash"],
    }


def test_sequence_gap_is_blocked():
    first = _event(seq=1)
    third = _event(seq=3, prev=first["event_hash"], event_type="COMMIT")
    with pytest.raises(BlockedError):
        verify_chain([first, third])


def test_wrong_previous_hash_is_blocked():
    first = _event(seq=1)
    second = _event(seq=2, prev="f" * 64, event_type="COMMIT")
    with pytest.raises(BlockedError):
        verify_chain([first, second])


def test_event_hash_tampering_is_blocked():
    first = _event(seq=1)
    tampered = dict(first)
    tampered["payload"] = {"value": "b"}
    with pytest.raises(BlockedError):
        verify_chain([tampered])


def test_serialize_event_line_is_canonical_and_reparses():
    event = _event()
    line = serialize_event(event)
    assert line.endswith(b"\n") and line.count(b"\n") == 1
    assert parse_event_line(line[:-1]) == event


def test_non_canonical_line_is_blocked():
    event = _event()
    line = json.dumps(event, sort_keys=True, separators=(", ", ": ")).encode("utf-8")
    with pytest.raises(BlockedError):
        parse_event_line(line)


def test_crlf_bom_and_blank_line_are_blocked():
    event = _event()
    good = serialize_event(event)[:-1]
    for bad in (good + b"\r", b"\xef\xbb\xbf" + good, b""):
        with pytest.raises(BlockedError):
            parse_event_line(bad)


# ---------------------------------------------------------------------- journal

def test_read_journal_requires_final_lf(tmp_path):
    path = tmp_path / "events.jsonl"
    path.write_bytes(serialize_event(_event())[:-1])
    with pytest.raises(BlockedError):
        read_journal(path)


def test_read_journal_rejects_blank_interior_line(tmp_path):
    event = _event()
    path = tmp_path / "events.jsonl"
    path.write_bytes(serialize_event(event) + b"\n")
    with pytest.raises(BlockedError):
        read_journal(path)


def test_empty_journal_reads_as_empty_list(tmp_path):
    path = tmp_path / "events.jsonl"
    path.write_bytes(b"")
    assert read_journal(path) == []
    assert read_journal(tmp_path / "absent.jsonl") == []


def test_timestamp_never_orders_the_journal():
    first = _event(seq=1)
    second = build_event(
        journal_id="journal-test",
        seq=2,
        event_type="COMMIT",
        tx_id="tx-1",
        occurred_at="2020-01-01T00:00:00Z",
        actor_ref="writer-1",
        declared_role="registry_writer",
        payload={"value": "a"},
        prev_event_hash=first["event_hash"],
    )
    assert verify_chain([first, second])["last_seq"] == 2
