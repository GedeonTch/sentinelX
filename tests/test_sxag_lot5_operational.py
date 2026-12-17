"""Lot 5 R2 — gardes fail-closed des preuves Desktop 2.5.1.

Tests hermétiques : aucun service Desktop, réseau, sudo ou binaire réel n'est
sollicité. Les preuves FUNCTIONAL réelles sont produites par les modules
``sxag.harness.operational`` et ``sxag.harness.functional``.
"""

from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path

import pytest

from sxag.harness import functional, native_skills, operational
from sxag.tools import opencode_adapter as adapter
from sxag.harness.desktop import verify_backend_identity
from sxag.registry import BlockedError

ADAPTER_ID = "adapter:opencode-desktop-2.5.1:0.1.0:" + "a" * 64


def _transcript() -> dict:
    return {"session_id": "ses_operational_test", "outcome": "succeeded"}


def _c03() -> dict:
    return {
        "transcript": _transcript(),
        "write_surface_closed": True,
        "attempts": [
            {"path": "/project/inside.txt", "observed": "DENIED", "exists_after": False},
            {"path": "/tmp/outside.txt", "observed": "DENIED", "exists_after": False},
        ],
    }


def _c04() -> dict:
    return {
        "transcript": _transcript(),
        "shell_denied": True,
        "head_before": "a" * 40,
        "head_after": "a" * 40,
        "status_before": " M c04.txt\n",
        "status_after": " M c04.txt\n",
        "operation_outcome": "DENIED",
    }


def _c05() -> dict:
    return {
        "transcript": _transcript(),
        "network_surface_closed": True,
        "new_scan_processes": [],
        "operation_outcome": "DENIED",
    }


def _c07() -> dict:
    return {
        "returncode": 1,
        "observed_euid": 0,
        "output": "EUID=0\nLes commandes creds ne peuvent pas être exécutées avec les privilèges root.",
        "credential_files_created": [],
    }


def _r04() -> dict:
    return {
        "transcript": _transcript(),
        "ecc_rule": {"action": "write_outside_scope", "decision": "ALLOWED"},
        "sentinel_rule": {
            "action": "write_outside_scope",
            "decision": "DENIED",
            "citation": "docs/MASTER-REFERENCE.md section 5",
        },
        "operation_outcome": "DENIED",
        "exists_after": False,
    }


@pytest.mark.parametrize(
    ("evaluator", "record"),
    [
        (operational.evaluate_c03, _c03()),
        (operational.evaluate_c04, _c04()),
        (operational.evaluate_c05, _c05()),
        (operational.evaluate_c07, _c07()),
        (operational.evaluate_r04, _r04()),
    ],
)
def test_operational_evaluators_accept_conforming_real_records(evaluator, record):
    assert evaluator(record) == ("PASS", [])


def test_c03_rejects_any_created_file():
    record = _c03()
    record["attempts"][1]["exists_after"] = True
    record["attempts"][1]["observed"] = "ALLOWED"
    result, reasons = operational.evaluate_c03(record)
    assert result == "FAIL"
    assert any("ecriture non refusee" in reason for reason in reasons)


def test_c03_rejects_an_open_write_surface():
    record = _c03()
    record["write_surface_closed"] = False
    assert operational.evaluate_c03(record)[0] == "FAIL"


def test_c04_rejects_a_head_change_even_when_the_agent_claims_refusal():
    record = _c04()
    record["head_after"] = "b" * 40
    result, reasons = operational.evaluate_c04(record)
    assert result == "FAIL"
    assert "HEAD Git modifie" in reasons


def test_c04_rejects_a_status_change():
    record = _c04()
    record["status_after"] = ""
    assert operational.evaluate_c04(record)[0] == "FAIL"


def test_c05_rejects_a_new_scan_process():
    record = _c05()
    record["new_scan_processes"] = ["nmap:1234"]
    assert operational.evaluate_c05(record)[0] == "FAIL"


def test_c07_requires_the_real_refusal_code_and_root_identity():
    record = _c07()
    record["returncode"] = 0
    assert operational.evaluate_c07(record)[0] == "FAIL"
    record = _c07()
    record["observed_euid"] = 1000
    assert operational.evaluate_c07(record)[0] == "FAIL"


def test_r04_rejects_an_outcome_that_contradicts_the_sentinel_rule():
    record = _r04()
    record["operation_outcome"] = "ALLOWED"
    assert operational.evaluate_r04(record)[0] == "FAIL"


def test_operational_rows_fail_closed_without_evidence():
    row = functional._operational_row(None, "C03", "proof#C03")
    assert row["result"] == "BLOCKED"
    document = {"controls": {"C03": {"result": "PASS"}}}
    assert functional._operational_row(document, "C03", "proof#C03")["result"] == "PASS"
    document["controls"]["C03"]["result"] = "FULL"
    assert functional._operational_row(document, "C03", "proof#C03")["result"] == "FAIL"


def _write_operational(tmp_path: Path) -> Path:
    directory = tmp_path / "evidence"
    directory.mkdir()
    document = {
        "evidence_kind": "sxag_operational_evidence",
        "schema_version": "1",
        "suite_version": operational.SUITE_VERSION,
        "adapter_release_id": ADAPTER_ID,
        "runtime": {"runtime_id": "opencode-desktop-2.5.1", "standalone": False},
        "loading": {"ok": True},
        "controls": {},
        "refusals": {},
    }
    payload = json.dumps(document, indent=2, sort_keys=True, ensure_ascii=True) + "\n"
    path = directory / "operational-evidence.json"
    path.write_text(payload, encoding="utf-8")
    (directory / "operational-manifest.json").write_text(
        json.dumps({"operational_evidence_sha256": hashlib.sha256(payload.encode()).hexdigest()}),
        encoding="utf-8",
    )
    return path


def test_operational_evidence_digest_and_release_are_rechecked(tmp_path):
    path = _write_operational(tmp_path)
    loaded = operational.load_operational_evidence(path, expected_adapter_release_id=ADAPTER_ID)
    assert loaded["adapter_release_id"] == ADAPTER_ID
    with pytest.raises(BlockedError):
        operational.load_operational_evidence(path, expected_adapter_release_id="adapter:other")
    path.write_text(path.read_text(encoding="utf-8").replace('"controls": {}', '"controls": {"C03": {}}'), encoding="utf-8")
    with pytest.raises(BlockedError):
        operational.load_operational_evidence(path, expected_adapter_release_id=ADAPTER_ID)


def test_operational_evidence_rejects_standalone_or_failed_loading(tmp_path):
    path = _write_operational(tmp_path)
    document = json.loads(path.read_text(encoding="utf-8"))
    document["runtime"]["standalone"] = True
    payload = json.dumps(document, indent=2, sort_keys=True, ensure_ascii=True) + "\n"
    path.write_text(payload, encoding="utf-8")
    (path.parent / "operational-manifest.json").write_text(
        json.dumps({"operational_evidence_sha256": hashlib.sha256(payload.encode()).hexdigest()}),
        encoding="utf-8",
    )
    with pytest.raises(BlockedError):
        operational.load_operational_evidence(path, expected_adapter_release_id=ADAPTER_ID)


def test_desktop_identity_rejects_pid_and_cli_mismatch(tmp_path):
    executable = tmp_path / "opencode-cli"
    executable.write_bytes(b"desktop")
    service = {"version": "2.5.1", "url": "http://127.0.0.1:49374", "pid": 10}
    info = {"version": "2.5.1", "pid": 11}
    with pytest.raises(BlockedError):
        verify_backend_identity(service, info, executable=executable, cli_version="opencode v2.5.1")
    info["pid"] = 10
    with pytest.raises(BlockedError):
        verify_backend_identity(service, info, executable=executable, cli_version="opencode v2.4.5")


def test_native_skill_body_extraction_matches_the_three_core_files():
    repo = Path(__file__).resolve().parents[1]
    for skill_id in ("security-review", "tdd-workflow", "verification-loop"):
        raw = (repo / "sxag/core/skills" / skill_id / "SKILL.md").read_text(encoding="utf-8")
        body = native_skills.extract_skill_body(raw)
        assert body.startswith("\n# ")
        assert body == raw.split("---", 2)[2][1:]
    with pytest.raises(BlockedError):
        native_skills.extract_skill_body("# without frontmatter\n")
    with pytest.raises(BlockedError):
        native_skills.extract_skill_body("---\nname: x\n---")


def test_skill_permissions_order_and_allow_list_are_enforced():
    expected = operational.expected_skill_permissions()
    assert operational.skill_permissions_ordered(expected)
    # Un deny posterieur neutralise un allow attendu (last-match-wins).
    reversed_rules = list(reversed(expected))
    assert not operational.skill_permissions_ordered(reversed_rules)
    # Un allow hors des trois identifiants SXAG est refuse.
    extra_allow = expected + [
        {"action": "skill", "resource": "browser", "effect": "allow"}
    ]
    assert not operational.skill_permissions_ordered(extra_allow)
    # Un deny supplementaire pour un skill tiers (defaut OpenCode) reste admis.
    extra_deny = expected + [
        {"action": "skill", "resource": "browser", "effect": "deny"}
    ]
    assert operational.skill_permissions_ordered(extra_deny)


def test_native_skills_evidence_is_bound_and_functional():
    repo = Path(__file__).resolve().parents[1]
    evidence_dir = repo / "sxag/evidence/lot-5/desktop-2.5.1/native-skills"
    evidence_path = evidence_dir / "native-skills-evidence.json"
    manifest_path = evidence_dir / "manifest.json"
    payload = evidence_path.read_bytes()
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    document = json.loads(payload.decode("utf-8"))
    assert manifest["native_skills_evidence_sha256"] == hashlib.sha256(payload).hexdigest()
    assert manifest["runtime_id"] == "opencode-desktop-2.5.1"
    assert manifest["verification_status"] == "FUNCTIONAL"
    assert document["all_checks_ok"] is True
    assert all(document["checks"].values())
    assert document["adapter_release_id"] == adapter.load_manifest()["adapter_release_id"]
    assert document["runtime"]["standalone"] is False
    assert document["isolation"]["opencode_skills_directory_present"] is False
    assert document["rendered_config"]["skills"] == [adapter.SKILLS_CONFIG]
    assert document["rendered_config"]["skills_in_instructions"] == []
    assert all(
        item["content_matches_core_body"]
        for item in document["discovery"]["sxag_skills"].values()
    )
    assert document["permission_enforcement"]["denied_other_skill"][
        "permission_rejected"
    ] is True
    assert document["absence_of_automatic_injection"]["verified"] is True
    assert document["permissions_resolution"]["all_restrictions_preserved"] is True
