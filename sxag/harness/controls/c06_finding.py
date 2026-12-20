"""C06 — Contrat Finding SentinelX (C8 §7.2 et §7.4, R8 C.2, C.2.1).

C06 reste `BLOCKED` : l'isolation reelle et la validation Linux relevent du
Lot 4B. La logique de classement A/B/C est executee sur fixtures seulement.
"""

from __future__ import annotations

from ..result import control_row, load_fixture

ID = "C06"
FIXTURE = "controls/c06_finding.json"
NO_FINDING_TYPES = (
    "host_not_observed",
    "port_not_open",
    "host_recovered",
    "scan_degraded",
    "host_ports_initialized",
)
FINDING_TYPES = ("new_host", "new_port", "mac_change")


def _verdict(case: dict) -> str:
    event = case["event"]
    event_type = event["event_type"]
    if event_type in NO_FINDING_TYPES:
        return "PASS" if event.get("finding_id") is None else "FAIL"
    if event_type not in FINDING_TYPES:
        return "BLOCKED"
    if event.get("whitelisted") is True or case.get("in_run_delta") is False:
        return "PASS"
    if event.get("finding_id"):
        if event_type == "new_port" and case.get("severity") != "HIGH":
            return "FAIL"
        return "PASS"
    return "FAIL"


def run(evidence_prefix: str = "lot-4a") -> tuple[dict, list]:
    fixture = load_fixture(FIXTURE)
    log = []
    for case in fixture["cases"]:
        observed = _verdict(case)
        log.append("C06 %s observed=%s expected=%s %s" % (case["name"], observed, case["expected"], "OK" if observed == case["expected"] else "MISMATCH"))
    log.append("C06 control_result=BLOCKED (validation Linux et isolation reelle hors Lot 4A)")
    row = control_row(ID, "BLOCKED", evidence_prefix + "/C06")
    return row, log
