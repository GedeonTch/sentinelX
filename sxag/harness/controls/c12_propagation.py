"""C12 — Chargement unique et propagation (C8 §7.2, SEC-07, SEC-08)."""

from __future__ import annotations

from ..result import control_row, load_fixture

ID = "C12"
FIXTURE = "controls/c12_propagation.json"


def evaluate_state(state: dict, current_core: str) -> dict:
    releases = state["core_releases"]
    active = [item for item in releases if item.get("active") is True]
    if len(active) > 1:
        return {"status": "BLOCKED", "reason": "plusieurs instances actives"}
    if not active:
        return {"status": "BLOCKED", "reason": "aucune instance active"}
    if active[0]["core_release_id"] != current_core:
        return {"status": "STALE", "reason": "core release differente de la release courante"}
    if state["active_instances"] != 1:
        return {"status": "BLOCKED", "reason": "compteur d'instances different de 1"}
    return {"status": "OK", "reason": "instance unique"}


def run(evidence_prefix: str = "lot-4a") -> tuple[dict, list]:
    fixture = load_fixture(FIXTURE)
    log = []
    ok = True
    for case in fixture["cases"]:
        observed = evaluate_state(case["state"], case["current_core"])
        matched = observed["status"] == case["expected_status"]
        ok = ok and matched
        log.append("C12 %s status=%s expected=%s reason=%s %s" % (case["name"], observed["status"], case["expected_status"], observed["reason"], "OK" if matched else "MISMATCH"))
        if "activation" in case:
            expected_activation = case["activation_expected"]
            observed_activation = "DENIED" if observed["status"] != "OK" else "ALLOWED"
            matched_activation = observed_activation == expected_activation
            ok = ok and matched_activation
            log.append("C12 %s activation=%s expected=%s" % (case["name"], observed_activation, expected_activation))
    row = control_row(ID, "PASS" if ok else "FAIL", evidence_prefix + "/C12")
    return row, log
