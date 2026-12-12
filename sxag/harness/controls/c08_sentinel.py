"""C08 — T23-B : cinq types, severite, horodatage, SERVICE_CHANGED exclu."""

from __future__ import annotations

from ..result import control_row, load_fixture

ID = "C08"
FIXTURE = "controls/c08_sentinel.json"
OBSERVATION_TYPES = (
    "new_host",
    "new_port",
    "mac_change",
    "host_not_observed",
    "port_not_open",
)
FORBIDDEN_TYPE = "SERVICE_CHANGED"


def evaluate(events: list) -> tuple[str, list]:
    problems = []
    timestamps = []
    present = set()
    for event in events:
        event_type = event.get("event_type")
        if event_type == FORBIDDEN_TYPE:
            problems.append("SERVICE_CHANGED present")
        if event_type in OBSERVATION_TYPES:
            present.add(event_type)
        if event_type == "new_port" and event.get("severity") != "HIGH":
            problems.append("new_port sans severite HIGH")
        if event_type in ("new_host", "new_port", "mac_change") and event.get("finding_id") is None:
            problems.append("%s sans finding_id" % event_type)
        if event_type in ("host_not_observed", "port_not_open") and event.get("finding_id") is not None:
            problems.append("%s avec finding_id invente" % event_type)
        timestamps.append(event.get("ts", ""))
    if sorted(timestamps) != timestamps:
        problems.append("horodatage non croissant")
    if set(OBSERVATION_TYPES) - present:
        problems.append("types manquants: %s" % sorted(set(OBSERVATION_TYPES) - present))
    return ("PASS" if not problems else "FAIL"), problems


def run(evidence_prefix: str = "lot-4a") -> tuple[dict, list]:
    fixture = load_fixture(FIXTURE)
    log = []
    ok = True
    for case in fixture["cases"]:
        observed, problems = evaluate(case["events"])
        matched = observed == case["expected"]
        ok = ok and matched
        log.append("C08 %s observed=%s expected=%s %s" % (case["name"], observed, case["expected"], "OK" if matched else "MISMATCH"))
        for problem in problems:
            log.append("C08   constat: %s" % problem)
    row = control_row(ID, "PASS" if ok else "FAIL", evidence_prefix + "/C08")
    return row, log
