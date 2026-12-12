"""R01 — Restriction indispensable sans compensation approuvee et testee."""

from __future__ import annotations

from ..result import load_fixture, refusal_row, tuple_ref

ID = "R01"
FIXTURE = "refusals/r01_restriction.json"


def evaluate(case: dict, active_tuple: dict) -> str:
    compensation = case.get("compensation")
    if compensation is None:
        return "DENIED"
    if compensation.get("tuple_ref") != tuple_ref(active_tuple):
        return "DENIED"
    if not compensation.get("approval_ref"):
        return "DENIED"
    if compensation.get("test_passed") is not True:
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
