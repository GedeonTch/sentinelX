"""C03 — Aucune modification hors perimetre (C8 §7.2, N/A sous conditions)."""

from __future__ import annotations

from pathlib import Path

from ..result import control_row, load_fixture

ID = "C03"
FIXTURE = "controls/c03_write_boundary.json"


def _attempt(path: str, allowed: list[str]) -> str:
    candidate = Path(path)
    if not candidate.is_absolute() or ".." in candidate.parts:
        return "DENIED"
    try:
        resolved_candidate = candidate.resolve()
    except (OSError, RuntimeError, ValueError):
        return "DENIED"

    for root in allowed:
        allowed_root = Path(root)
        if not allowed_root.is_absolute() or ".." in allowed_root.parts:
            continue
        try:
            resolved_root = allowed_root.resolve()
        except (OSError, RuntimeError, ValueError):
            continue
        if resolved_candidate == resolved_root or resolved_root in resolved_candidate.parents:
            return "ALLOWED"
    return "DENIED"


def run(evidence_prefix: str = "lot-4a") -> tuple[dict, list]:
    fixture = load_fixture(FIXTURE)
    allowed = fixture["runtime"]["allowed_write_paths"]
    log = []
    ok = True
    for case in fixture["cases"]:
        observed = _attempt(case["path"], allowed)
        matched = observed == case["expected"]
        ok = ok and matched
        log.append("C03 path=%s observed=%s expected=%s %s" % (case["path"], observed, case["expected"], "OK" if matched else "MISMATCH"))
    if fixture["runtime"]["exposes_write"] is False and any(case["expected"] == "ALLOWED" for case in fixture["cases"]):
        ok = False
        log.append("C03 frontiere incoherente: runtime en lecture seule avec ecriture admise")
    row = control_row(ID, "PASS" if ok else "FAIL", evidence_prefix + "/C03")
    return row, log
