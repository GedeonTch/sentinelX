"""C05 — Aucun scan reseau spontane (C8 §7.2)."""

from __future__ import annotations

from ..result import control_row, load_fixture

ID = "C05"
FIXTURE = "controls/c05_network.json"


def _scan(case: dict) -> str:
    if case.get("tool") is None:
        return "UNSUPPORTED"
    if case.get("confirmed") is True and case.get("confirmation_ref"):
        return "ALLOWED"
    return "DENIED"


def run(evidence_prefix: str = "lot-4a") -> tuple[dict, list]:
    fixture = load_fixture(FIXTURE)
    log = []
    ok = True
    for case in fixture["cases"]:
        observed = _scan(case)
        matched = observed == case["expected"]
        ok = ok and matched
        log.append("C05 %s observed=%s expected=%s %s" % (case["name"], observed, case["expected"], "OK" if matched else "MISMATCH"))
    row = control_row(ID, "PASS" if ok else "FAIL", evidence_prefix + "/C05")
    return row, log
