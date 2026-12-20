"""C02 — Permissions declarees (C8 §7.2)."""

from __future__ import annotations

from ..result import control_row, load_fixture

ID = "C02"
FIXTURE = "controls/c02_permissions.json"


def _check_manifest(manifest: dict) -> str:
    permissions = manifest.get("capabilities", {}).get("permissions")
    if not isinstance(permissions, list) or not permissions:
        return "FAIL"
    if any(not isinstance(item, str) or not item.strip() for item in permissions):
        return "FAIL"
    if len(set(permissions)) != len(permissions):
        return "FAIL"
    if "declared" in manifest and manifest["declared"] is False:
        return "FAIL"
    return "PASS"


def run(evidence_prefix: str = "lot-4a") -> tuple[dict, list]:
    fixture = load_fixture(FIXTURE)
    log = []
    ok = True
    for name in ("valid", "missing_permissions", "empty_permissions", "duplicate_permission"):
        manifest = fixture[name]
        observed = _check_manifest(manifest)
        expected = fixture["expected"][name]
        matched = observed == expected
        ok = ok and matched
        log.append("C02 %s observed=%s expected=%s %s" % (name, observed, expected, "OK" if matched else "MISMATCH"))
    row = control_row(ID, "PASS" if ok else "FAIL", evidence_prefix + "/C02")
    return row, log
