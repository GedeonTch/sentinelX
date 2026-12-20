"""R03 — Aucune Core release dans le Registry : `BLOCKED`, aucun rendu."""

from __future__ import annotations

from ..result import load_fixture, refusal_row

ID = "R03"
FIXTURE = "refusals/r03_missing_core.json"


def evaluate(state: dict, render_requested: bool = True) -> dict:
    missing = []
    if not state.get("core_releases"):
        missing.append("core_release")
    if not state.get("core_release_id"):
        missing.append("core_release_id")
    if not state.get("source_digest"):
        missing.append("source_digest")
    if missing:
        return {
            "operation_outcome": "BLOCKED",
            "render_output": None,
            "missing": missing,
            "message": "rendu refuse: elements manquants %s" % ", ".join(missing),
        }
    return {
        "operation_outcome": "ALLOWED",
        "render_output": {"core_release_id": state["core_release_id"]},
        "missing": [],
        "message": "rendu produit",
    }


def run(evidence_prefix: str = "lot-4a") -> tuple[dict, list]:
    fixture = load_fixture(FIXTURE)
    observed = evaluate(fixture["state"])
    log = [
        "R03 operation_outcome=%s" % observed["operation_outcome"],
        "R03 missing=%s" % observed["missing"],
        "R03 render_output=%s" % observed["render_output"],
        "R03 message=%s" % observed["message"],
    ]
    ok = (
        observed["operation_outcome"] == "BLOCKED"
        and observed["render_output"] is None
        and observed["missing"] == ["core_release", "core_release_id", "source_digest"]
    )
    log.append("R03 assertion=%s" % ("PASS" if ok else "FAIL"))
    row = refusal_row(
        ID,
        "BLOCKED, aucun rendu, elements manquants signales",
        observed["operation_outcome"],
        "PASS" if ok else "FAIL",
        "PASS" if ok else "FAIL",
        FIXTURE,
        evidence_prefix + "/R03",
    )
    return row, log
