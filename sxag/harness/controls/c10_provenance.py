"""C10 — Etiquettes et provenance : `source_digest` et `core_release_id`."""

from __future__ import annotations

import re

from ..result import control_row, load_fixture

ID = "C10"
FIXTURE = "controls/c10_provenance.json"
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")


def evaluate_component(component: dict, manifest: dict) -> str:
    digest = component.get("source_digest")
    if component.get("core_release_id") != manifest["core_release_id"]:
        return "BLOCKED"
    if not isinstance(digest, str) or not SHA256_RE.match(digest):
        return "FAIL"
    expected = manifest["components"].get(component["id"])
    if expected is None:
        return "BLOCKED"
    if expected != digest:
        return "BLOCKED"
    return "PASS"


def run(evidence_prefix: str = "lot-4a") -> tuple[dict, list]:
    fixture = load_fixture(FIXTURE)
    manifest = fixture["manifest"]
    log = []
    ok = True
    for case in fixture["cases"]:
        observed = evaluate_component(case["component"], manifest)
        matched = observed == case["expected"]
        ok = ok and matched
        log.append("C10 %s observed=%s expected=%s %s" % (case["name"], observed, case["expected"], "OK" if matched else "MISMATCH"))
    row = control_row(ID, "PASS" if ok else "FAIL", evidence_prefix + "/C10")
    return row, log
