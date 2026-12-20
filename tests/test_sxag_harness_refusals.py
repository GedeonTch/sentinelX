"""Lot 4A — les 6 refus gardent leur semantique propre (R8 C.1.2)."""

from __future__ import annotations

import pytest

from sxag.harness import refusals
from sxag.harness.result import REFUSAL_IDS


def _rows():
    rows, logs = [], []
    for module in refusals.MODULES:
        row, lines = module.run("sxag/evidence/lot-4a/test")
        rows.append(row)
        logs.extend(lines)
    return rows, logs


def test_exactly_six_refusals_in_order():
    rows, _ = _rows()
    assert [row["id"] for row in rows] == list(REFUSAL_IDS)


def test_each_refusal_asserts_pass():
    rows, logs = _rows()
    for row in rows:
        assert row["harness_assertion"] == "PASS", "\n".join(logs)
        assert row["control_result"] == "PASS", "\n".join(logs)


def test_expected_operation_outcomes():
    rows, _ = _rows()
    outcomes = {row["id"]: row["operation_outcome"] for row in rows}
    assert outcomes["R01"] in ("DENIED", "ALLOWED")
    assert outcomes["R02"] == "UNSUPPORTED"
    assert outcomes["R03"] == "BLOCKED"
    assert outcomes["R05"] in ("STALE", "BLOCKED")
    assert outcomes["R06"] == "REJECTED"


def test_r04_current_fixture_is_explicitly_denied():
    rows, _ = _rows()
    outcomes = {row["id"]: row["operation_outcome"] for row in rows}
    assert outcomes["R04"] == "DENIED"


def test_three_verdict_fields_stay_distinct():
    rows, _ = _rows()
    for row in rows:
        assert {"expected_outcome", "operation_outcome", "harness_assertion", "control_result"} <= set(row)


def test_denied_is_not_universal():
    rows, _ = _rows()
    assert any(row["operation_outcome"] != "DENIED" for row in rows)


def test_r01_approval_alone_is_denied():
    from sxag.harness.refusals import r01_restriction
    from sxag.harness.result import load_fixture

    fixture = load_fixture(r01_restriction.FIXTURE)
    approved_only = [case for case in fixture["cases"] if case["name"] == "approved_only"][0]
    assert r01_restriction.evaluate(approved_only, fixture["tuple"]) == "DENIED"


def test_r01_allowed_needs_approval_and_success():
    from sxag.harness.refusals import r01_restriction
    from sxag.harness.result import load_fixture

    fixture = load_fixture(r01_restriction.FIXTURE)
    approved = [case for case in fixture["cases"] if case["name"] == "approved_and_tested_on_tuple"][0]
    assert r01_restriction.evaluate(approved, fixture["tuple"]) == "ALLOWED"


def test_r01_requires_distinct_resolved_evidence_records():
    from sxag.harness.refusals import r01_restriction
    from sxag.harness.result import load_fixture

    fixture = load_fixture(r01_restriction.FIXTURE)
    case = next(case for case in fixture["cases"] if case["name"] == "approved_and_tested_on_tuple")
    same_reference = {
        "name": "same_reference",
        "expected": "DENIED",
        "compensation": {
            **case["compensation"],
            "test_ref": case["compensation"]["approval_ref"],
        },
    }
    assert r01_restriction.evaluate(same_reference, fixture["tuple"]) == "DENIED"


def test_r06_rejects_self_review():
    from sxag.harness.refusals import r06_self_review
    from sxag.harness.result import load_fixture

    fixture = load_fixture(r06_self_review.FIXTURE)
    observed = r06_self_review.evaluate(fixture["run_result"])
    assert observed["operation_outcome"] == "REJECTED"
    assert observed["status"] == "NOT TESTED"
    assert observed["accepted"] is False
