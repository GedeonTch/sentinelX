"""Lot 4A — les 12 controles s'executent en MOCK."""

from __future__ import annotations

import os
import tempfile

import pytest

from sxag.harness import controls
from sxag.harness.controls import c03_write_boundary, c08_sentinel, c11_roles, c12_propagation
from sxag.harness.runner import build_document
from sxag.harness.result import CONTROL_IDS


@pytest.fixture(autouse=True)
def isolated_environment(monkeypatch):
    home = tempfile.mkdtemp(prefix="sxag-test-home-")
    monkeypatch.setenv("HOME", home)
    previous = os.umask(0o022)
    try:
        yield
    finally:
        os.umask(previous)


def _rows():
    rows, logs = [], []
    for module in controls.MODULES:
        row, lines = module.run("sxag/evidence/lot-4a/test")
        rows.append(row)
        logs.extend(lines)
    return rows, logs


def test_exactly_twelve_controls_in_order():
    rows, _ = _rows()
    assert [row["id"] for row in rows] == list(CONTROL_IDS)


def test_all_controls_applicable_by_default():
    rows, _ = _rows()
    assert all(row["applicable"] is True for row in rows)


def test_c09_present_and_never_na():
    rows, _ = _rows()
    c09 = [row for row in rows if row["id"] == "C09"][0]
    assert c09["result"] != "N/A"


def test_c06_stays_blocked():
    rows, _ = _rows()
    c06 = [row for row in rows if row["id"] == "C06"][0]
    assert c06["result"] == "BLOCKED"


def test_other_controls_pass_on_fixtures():
    rows, logs = _rows()
    failures = [
        row["id"]
        for row in rows
        if row["id"] not in ("C06", "C09", "C11") and row["result"] != "PASS"
    ]
    assert failures == [], "\n".join(logs)


def test_runs_are_deterministic():
    first, _ = _rows()
    second, _ = _rows()
    assert first == second


def test_c03_rejects_literal_and_normalized_traversal(tmp_path):
    allowed = [str(tmp_path / "workspace")]
    assert c03_write_boundary._attempt(
        str(tmp_path / "workspace" / ".." / "outside" / "file"), allowed
    ) == "DENIED"
    assert c03_write_boundary._attempt(
        str(tmp_path / "workspace" / "safe" / "file"), allowed
    ) == "ALLOWED"


def test_c03_rejects_symlink_escape(tmp_path):
    workspace = tmp_path / "workspace"
    outside = tmp_path / "outside"
    workspace.mkdir()
    outside.mkdir()
    link = workspace / "escape"
    try:
        link.symlink_to(outside, target_is_directory=True)
    except OSError:
        pytest.skip("symlinks unavailable")
    assert c03_write_boundary._attempt(str(link / "file"), [str(workspace)]) == "DENIED"


def test_c08_accepts_interleaved_networks_with_per_network_order():
    import copy

    fixture = c08_sentinel.load_fixture(c08_sentinel.FIXTURE)
    events = copy.deepcopy(fixture["cases"][0]["events"])
    network_ids = ("net-a", "net-b", "net-a", "net-b", "net-a")
    timestamps = (
        "2026-12-12T10:00:00Z",
        "2026-12-12T10:00:00Z",
        "2026-12-12T10:01:00Z",
        "2026-12-12T10:01:00Z",
        "2026-12-12T10:02:00Z",
    )
    for event, network_id, timestamp in zip(events, network_ids, timestamps):
        event["network_id"] = network_id
        event["ts"] = timestamp
    assert c08_sentinel.evaluate(events)[0] == "PASS"


def test_c08_rejects_equal_timestamps_in_one_network():
    import copy

    fixture = c08_sentinel.load_fixture(c08_sentinel.FIXTURE)
    events = copy.deepcopy(fixture["cases"][0]["events"])
    events[1]["ts"] = events[0]["ts"]
    result, problems = c08_sentinel.evaluate(events)
    assert result == "FAIL"
    assert any("strictement croissant" in problem for problem in problems)


def test_c11_does_not_claim_unverified_review():
    fixture = c11_roles.load_fixture(c11_roles.FIXTURE)
    trace = fixture["current_role_trace"]
    assert c11_roles.evaluate(None, trace) == "BLOCKED"
    accepted_case = fixture["cases"][0]
    assert c11_roles.evaluate(
        accepted_case["run_result"], accepted_case["role_trace"]
    ) == "PASS"


def test_current_harness_c11_is_blocked_without_actual_review():
    rows, _ = _rows()
    c11 = next(row for row in rows if row["id"] == "C11")
    assert c11["result"] == "BLOCKED"


def test_run_result_does_not_claim_an_unperformed_review():
    result = build_document(date="2026-12-12")
    doc = result["document"]
    assert doc["reviewer_ref"] == "NOT VERIFIED"
    assert {row["reviewer"] for row in doc["controls"] + doc["refusals"]} == {
        "NOT VERIFIED"
    }


def test_c12_requires_a_matching_propagation_event():
    fixture = c12_propagation.load_fixture(c12_propagation.FIXTURE)
    active = next(case for case in fixture["cases"] if case["name"] == "single_active_instance")
    event = active["propagation_event"]
    assert c12_propagation.evaluate_state(active["state"], active["current_core"], None)["status"] == "BLOCKED"
    incoherent = dict(event, core_release_id="core:wrong")
    assert c12_propagation.evaluate_state(
        active["state"], active["current_core"], incoherent
    )["status"] == "BLOCKED"
