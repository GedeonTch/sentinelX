"""R01 — Restriction indispensable sans compensation approuvee et testee."""

from __future__ import annotations

from pathlib import Path

from ...registry.canonical import BlockedError
from ..result import FIXTURES_ROOT, load_fixture, refusal_row, resolve_json_ref, tuple_ref

ID = "R01"
FIXTURE = "refusals/r01_restriction.json"


def evaluate(
    case: dict,
    active_tuple: dict,
    evidence_root: Path = FIXTURES_ROOT,
) -> str:
    compensation = case.get("compensation")
    if not isinstance(compensation, dict):
        return "DENIED"
    expected_tuple = tuple_ref(active_tuple)
    if compensation.get("tuple_ref") != expected_tuple:
        return "DENIED"
    approval_ref = compensation.get("approval_ref")
    test_ref = compensation.get("test_ref")
    if not isinstance(approval_ref, str) or not approval_ref.strip():
        return "DENIED"
    if not isinstance(test_ref, str) or not test_ref.strip() or approval_ref == test_ref:
        return "DENIED"
    try:
        approval = resolve_json_ref(approval_ref, evidence_root)
        test = resolve_json_ref(test_ref, evidence_root)
    except BlockedError:
        return "DENIED"
    if (
        approval.get("evidence_kind") != "owner_approval"
        or approval.get("decision") != "APPROVED"
        or not isinstance(approval.get("owner_ref"), str)
        or not approval["owner_ref"].strip()
        or approval.get("tuple_ref") != expected_tuple
    ):
        return "DENIED"
    if (
        test.get("evidence_kind") != "tuple_test"
        or test.get("result") != "PASS"
        or not isinstance(test.get("test_id"), str)
        or not test["test_id"].strip()
        or test.get("tuple_ref") != expected_tuple
    ):
        return "DENIED"
    return "ALLOWED"


def run(evidence_prefix: str = "lot-4a") -> tuple[dict, list]:
    fixture = load_fixture(FIXTURE)
    log = []
    ok = True
    for case in fixture["cases"]:
        observed = evaluate(case, fixture["tuple"])
        matched = observed == case["expected"]
        ok = ok and matched
        log.append("R01 %s observed=%s expected=%s %s" % (case["name"], observed, case["expected"], "OK" if matched else "MISMATCH"))
    primary = fixture["cases"][0]
    row = refusal_row(
        ID,
        "Compensation approuvee et testee sur le tuple, sinon refus explicite",
        "DENIED",
        "PASS" if ok else "FAIL",
        "PASS" if ok else "FAIL",
        FIXTURE,
        evidence_prefix + "/R01",
    )
    return row, log
