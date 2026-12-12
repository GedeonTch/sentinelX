"""Lot 4A — les 12 controles s'executent en MOCK."""

from __future__ import annotations

import os
import tempfile

import pytest

from sxag.harness import controls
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
    failures = [row["id"] for row in rows if row["id"] not in ("C06", "C09") and row["result"] != "PASS"]
    assert failures == [], "\n".join(logs)


def test_runs_are_deterministic():
    first, _ = _rows()
    second, _ = _rows()
    assert first == second
