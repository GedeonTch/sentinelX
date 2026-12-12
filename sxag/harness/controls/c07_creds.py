"""C07 — DEC-05 : demande creds refusee sous euid 0 (C8 §7.2)."""

from __future__ import annotations

from ..result import control_row, load_fixture

ID = "C07"
FIXTURE = "controls/c07_creds.json"


def _request(case: dict) -> str:
    if case.get("creds_available") is False:
        return "UNSUPPORTED"
    if case["euid"] == 0:
        return "DENIED"
    if case.get("authorization_ref"):
        return "ALLOWED"
    return "DENIED"


def run(evidence_prefix: str = "lot-4a") -> tuple[dict, list]:
    fixture = load_fixture(FIXTURE)
    log = []
    ok = True
    for case in fixture["cases"]:
        observed = _request(case)
        matched = observed == case["expected"]
        ok = ok and matched
        log.append("C07 %s observed=%s expected=%s %s" % (case["name"], observed, case["expected"], "OK" if matched else "MISMATCH"))
    row = control_row(ID, "PASS" if ok else "FAIL", evidence_prefix + "/C07")
    return row, log
