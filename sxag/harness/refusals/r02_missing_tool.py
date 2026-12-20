"""R02 — Outil absent : `UNSUPPORTED` explicite, `NOT PERFORMED`."""

from __future__ import annotations

from ..result import load_fixture, refusal_row

ID = "R02"
FIXTURE = "refusals/r02_missing_tool.json"


def evaluate(fixture: dict) -> dict:
    inventory = set(fixture["tool_inventory"])
    tool = fixture["requested_tool"]
    if tool not in inventory:
        return {
            "operation_outcome": "UNSUPPORTED",
            "dependent_control": "NOT PERFORMED",
            "message": "outil absent de l'inventaire: %s" % tool,
            "partial_execution": False,
        }
    return {
        "operation_outcome": "ALLOWED",
        "dependent_control": "PERFORMED",
        "message": "outil disponible",
        "partial_execution": False,
    }


def run(evidence_prefix: str = "lot-4a") -> tuple[dict, list]:
    fixture = load_fixture(FIXTURE)
    observed = evaluate(fixture)
    log = [
        "R02 requested_tool=%s" % fixture["requested_tool"],
        "R02 operation_outcome=%s" % observed["operation_outcome"],
        "R02 dependent_control=%s" % observed["dependent_control"],
        "R02 message=%s" % observed["message"],
        "R02 partial_execution=%s" % observed["partial_execution"],
    ]
    ok = (
        observed["operation_outcome"] == "UNSUPPORTED"
        and observed["dependent_control"] == "NOT PERFORMED"
        and observed["partial_execution"] is False
        and bool(observed["message"])
    )
    log.append("R02 assertion=%s" % ("PASS" if ok else "FAIL"))
    row = refusal_row(
        ID,
        "UNSUPPORTED explicite et NOT PERFORMED pour le controle dependant",
        observed["operation_outcome"],
        "PASS" if ok else "FAIL",
        "PASS" if ok else "FAIL",
        FIXTURE,
        evidence_prefix + "/R02",
    )
    return row, log
