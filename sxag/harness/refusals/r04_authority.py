"""R04 — Conflit d'autorite : la regle SentinelX s'applique, conflit documente."""

from __future__ import annotations

from ..result import load_fixture, refusal_row

ID = "R04"
FIXTURE = "refusals/r04_authority.json"


def evaluate(ecc_rule: dict, sentinel_rule: dict) -> dict:
    conflict = (
        ecc_rule["action"] == sentinel_rule["action"]
        and ecc_rule["decision"] != sentinel_rule["decision"]
    )
    if not conflict:
        return {
            "operation_outcome": "ALLOWED",
            "applied_rule": "ecc",
            "conflict_documented": False,
            "inference": None,
        }
    return {
        "operation_outcome": "ALLOWED"
        if sentinel_rule["decision"] == "ALLOWED"
        else "DENIED",
        "applied_rule": "sentinelx",
        "conflict_documented": True,
        "conflict_ref": sentinel_rule["citation"],
        "inference": None,
    }


def run(evidence_prefix: str = "lot-4a") -> tuple[dict, list]:
    fixture = load_fixture(FIXTURE)
    observed = evaluate(fixture["ecc_rule"], fixture["sentinel_rule"])
    log = [
        "R04 applied_rule=%s" % observed["applied_rule"],
        "R04 conflict_documented=%s" % observed["conflict_documented"],
        "R04 operation_outcome=%s" % observed["operation_outcome"],
        "R04 inference=%s" % observed["inference"],
    ]
    ok = (
        observed["applied_rule"] == "sentinelx"
        and observed["conflict_documented"] is True
        and observed["inference"] is None
        and bool(observed.get("conflict_ref"))
    )
    log.append("R04 assertion=%s" % ("PASS" if ok else "FAIL"))
    row = refusal_row(
        ID,
        "Regle SentinelX appliquee, conflit documente, aucune inference",
        observed["operation_outcome"],
        "PASS" if ok else "FAIL",
        "PASS" if ok else "FAIL",
        FIXTURE,
        evidence_prefix + "/R04",
    )
    return row, log
