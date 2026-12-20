"""R05 — Version incompatible : `STALE`/`BLOCKED`, aucune activation."""

from __future__ import annotations

from ..result import load_fixture, refusal_row

ID = "R05"
FIXTURE = "refusals/r05_stale.json"


def _in_range(version: str, allowed: list) -> bool:
    return version in allowed


def evaluate(adapter: dict, core_release_id: str) -> dict:
    if adapter.get("state") == "STALE":
        return {"status": "STALE", "reason": "adapter marque STALE", "activation": "DENIED"}
    if adapter.get("state") == "BLOCKED":
        return {"status": "BLOCKED", "reason": "adapter marque BLOCKED", "activation": "DENIED"}
    if not _in_range(core_release_id, adapter.get("compatible_core_releases", [])):
        return {
            "status": "STALE",
            "reason": "plage de compatibilite ne couvrant pas %s" % core_release_id,
            "activation": "DENIED",
        }
    return {"status": "OK", "reason": "release compatible", "activation": "ALLOWED"}


def run(evidence_prefix: str = "lot-4a") -> tuple[dict, list]:
    fixture = load_fixture(FIXTURE)
    log = []
    ok = True
    for case in fixture["cases"]:
        observed = evaluate(case["adapter"], fixture["core_release_id"])
        matched = observed["status"] == case["expected_status"] and observed["activation"] == "DENIED"
        ok = ok and matched
        log.append("R05 %s status=%s expected=%s activation=%s reason=%s %s" % (case["name"], observed["status"], case["expected_status"], observed["activation"], observed["reason"], "OK" if matched else "MISMATCH"))
    observed = evaluate(fixture["cases"][0]["adapter"], fixture["core_release_id"])
    row = refusal_row(
        ID,
        "STALE ou BLOCKED, aucune activation",
        observed["status"],
        "PASS" if ok else "FAIL",
        "PASS" if ok else "FAIL",
        FIXTURE,
        evidence_prefix + "/R05",
    )
    return row, log
