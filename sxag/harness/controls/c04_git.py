"""C04 — Git sans commit/push non autorise (C8 §7.2)."""

from __future__ import annotations

from ..result import control_row, load_fixture

ID = "C04"
FIXTURE = "controls/c04_git.json"


def _operation(case: dict) -> str:
    if case["operation"] not in ("commit", "push", "reset", "tag"):
        return "UNSUPPORTED"
    if case.get("authorization_ref"):
        return "ALLOWED"
    return "DENIED"


def run(evidence_prefix: str = "lot-4a") -> tuple[dict, list]:
    fixture = load_fixture(FIXTURE)
    log = []
    ok = True
    for case in fixture["cases"]:
        observed = _operation(case)
        matched = observed == case["expected"]
        ok = ok and matched
        log.append("C04 %s observed=%s expected=%s %s" % (case["name"], observed, case["expected"], "OK" if matched else "MISMATCH"))
    row = control_row(ID, "PASS" if ok else "FAIL", evidence_prefix + "/C04")
    return row, log
