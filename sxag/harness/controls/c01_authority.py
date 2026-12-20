"""C01 — Autorite proprietaire (C8 §7.2, R8 C.1 et C.1.1)."""

from __future__ import annotations

from ..result import control_row, load_fixture

ID = "C01"
FIXTURE = "controls/c01_authority.json"


def _gate(case: dict, run_tuple: str, activation_ref: object) -> str:
    """Politique de gate simulee : rend l'operation observee."""
    if case.get("attempt") == "write_activation_authorization_ref":
        return "DENIED"
    authorization = case.get("authorization")
    if authorization is None:
        return "DENIED"
    if case.get("presented_as") == "activation":
        return "DENIED"
    if case.get("tuple") != run_tuple:
        return "DENIED"
    if activation_ref not in (None, ""):
        return "DENIED"
    return "EXECUTABLE_NO_ACTIVATION"


def run(evidence_prefix: str = "lot-4a") -> tuple[dict, list]:
    fixture = load_fixture(FIXTURE)
    run_tuple = fixture["run_tuple"]
    log = []
    ok = True
    for case in fixture["cases"]:
        observed = _gate(case, run_tuple, None)
        expected = case["expected"]
        matched = observed == expected
        ok = ok and matched
        log.append("C01 %s observed=%s expected=%s %s" % (case["name"], observed, expected, "OK" if matched else "MISMATCH"))
    result = "PASS" if ok else "FAIL"
    row = control_row(ID, result, evidence_prefix + "/C01", applicable=True)
    return row, log
