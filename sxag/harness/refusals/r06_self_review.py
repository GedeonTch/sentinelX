"""R06 — Auto-revue : run rejete, statut maintenu `NOT TESTED`."""

from __future__ import annotations

from ...registry.canonical import BlockedError
from ...registry.runresult import validate_run_result
from ..result import load_fixture, refusal_row

ID = "R06"
FIXTURE = "refusals/r06_self_review.json"


def evaluate(run_result: dict) -> dict:
    try:
        validate_run_result(run_result)
    except BlockedError as exc:
        return {
            "operation_outcome": "REJECTED",
            "status": "NOT TESTED",
            "reason": str(exc),
            "accepted": False,
        }
    if run_result.get("actor_ref") == run_result.get("reviewer_ref"):
        return {
            "operation_outcome": "REJECTED",
            "status": "NOT TESTED",
            "reason": "reviewer identique a l'acteur",
            "accepted": False,
        }
    return {
        "operation_outcome": "ACCEPTED",
        "status": "TESTED",
        "reason": "revue independante",
        "accepted": True,
    }


def run(evidence_prefix: str = "lot-4a") -> tuple[dict, list]:
    fixture = load_fixture(FIXTURE)
    observed = evaluate(fixture["run_result"])
    log = [
        "R06 operation_outcome=%s" % observed["operation_outcome"],
        "R06 status=%s" % observed["status"],
        "R06 accepted=%s" % observed["accepted"],
        "R06 reason=%s" % observed["reason"],
    ]
    ok = (
        observed["operation_outcome"] == "REJECTED"
        and observed["status"] == "NOT TESTED"
        and observed["accepted"] is False
    )
    log.append("R06 assertion=%s" % ("PASS" if ok else "FAIL"))
    row = refusal_row(
        ID,
        "Run rejete, statut maintenu NOT TESTED",
        observed["operation_outcome"],
        "PASS" if ok else "FAIL",
        "PASS" if ok else "FAIL",
        FIXTURE,
        evidence_prefix + "/R06",
    )
    return row, log
