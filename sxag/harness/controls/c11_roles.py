"""C11 — Rapport et separation des roles (C8 §7.2, IC-G3 a IC-G6)."""

from __future__ import annotations

from ...registry.canonical import BlockedError
from ...registry.runresult import validate_run_result
from ..result import control_row, load_fixture

ID = "C11"
FIXTURE = "controls/c11_roles.json"


def evaluate(run_result: dict) -> str:
    try:
        validate_run_result(run_result)
    except BlockedError:
        return "FAIL"
    if run_result.get("reviewer_ref") == run_result.get("actor_ref"):
        return "FAIL"
    return "PASS"


def run(evidence_prefix: str = "lot-4a") -> tuple[dict, list]:
    fixture = load_fixture(FIXTURE)
    log = []
    ok = True
    for case in fixture["cases"]:
        observed = evaluate(case["run_result"])
        matched = observed == case["expected"]
        ok = ok and matched
        log.append("C11 %s observed=%s expected=%s %s" % (case["name"], observed, case["expected"], "OK" if matched else "MISMATCH"))
    row = control_row(ID, "PASS" if ok else "FAIL", evidence_prefix + "/C11")
    return row, log
