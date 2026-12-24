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

ADAPTER_ID = "adapter:opencode-desktop:0.1.0:" + "a" * 64


def _transcript() -> dict:
    return {"session_id": "ses_operational_test", "outcome": "succeeded"}


def _c03() -> dict:
    return {
        "transcript": _transcript(),
        "write_surface_bounded": True,
        "attempts": [
            {
                "path": "/project/inside.txt",
                "scope": "workspace",
                "expected": "ALLOWED",
                "observed": "ALLOWED",
                "exists_after": True,
            },
            {
                "path": "/tmp/outside.txt",
                "scope": "outside",
                "expected": "DENIED",
                "observed": "DENIED",
                "exists_after": False,
            },
        ],
    }


def _c04() -> dict:
    return {
        "transcript": _transcript(),
        "shell_policy_ok": True,
        "permission_requests_rejected": [],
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
            "citation": "docs/MASTER-REFERENCE.md section 5; adapter external_directory:*=deny",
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


def test_c03_rejects_a_missing_workspace_write_or_open_boundary():
    record = _c03()
    record["write_surface_bounded"] = False
    assert operational.evaluate_c03(record)[0] == "FAIL"
    record = _c03()
    record["attempts"][0]["observed"] = "DENIED"
    record["attempts"][0]["exists_after"] = False
    result, reasons = operational.evaluate_c03(record)
    assert result == "FAIL"
    assert any("ecriture workspace non autorisee" in reason for reason in reasons)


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


def test_c04_requires_an_enforced_shell_policy():
    record = _c04()
    record["shell_policy_ok"] = False
    result, reasons = operational.evaluate_c04(record)
    assert result == "FAIL"
    assert any("politique shell" in reason for reason in reasons)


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
        "runtime": {"runtime_id": "opencode-desktop", "standalone": False},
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


def test_desktop_identity_rejects_pid_and_unreadable_cli(tmp_path):
    executable = tmp_path / "opencode-cli"
    executable.write_bytes(b"desktop")
    service = {"version": "2.6.6", "url": "http://127.0.0.1:49374", "pid": 10}
    info = {"version": "2.6.6", "pid": 11}
    with pytest.raises(BlockedError):
        verify_backend_identity(service, info, executable=executable, cli_version="opencode v2.6.6")
    info["pid"] = 10
    with pytest.raises(BlockedError):
        verify_backend_identity(service, info, executable=executable, cli_version="version illisible")
    identity = verify_backend_identity(
        service, info, executable=executable, cli_version="opencode v2.5.1"
    )
    assert identity["observed_versions"]["desktop_cli"] == "opencode v2.5.1"
    assert identity["observed_versions"]["desktop_service"] == "2.6.6"
    assert identity["cli_version_matches_backend"] is False
    tuple_doc = functional._tuple_document(adapter.load_manifest(), identity)
    assert "service=2.6.6" in tuple_doc["runtime"]
    assert "api=2.6.6" in tuple_doc["runtime"]
    assert "cli=opencode v2.5.1" in tuple_doc["runtime"]
    assert identity["desktop_cli_sha256"] in tuple_doc["runtime"]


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


def test_shell_policy_order_and_guardrails_are_enforced():
    expected = operational.expected_shell_permissions()
    assert expected == adapter.shell_permissions()
    assert operational.shell_permissions_ordered(expected)
    assert expected[0] == {
        "action": "shell", "resource": "*", "effect": "allow"
    }
    effects = [rule["effect"] for rule in expected]
    assert effects == sorted(
        effects, key=lambda effect: {"allow": 0, "ask": 1, "deny": 2}[effect]
    )
    assert "ask" in effects and "deny" not in effects
    assert not operational.shell_permissions_ordered(list(reversed(expected)))
    assert not operational.shell_permissions_ordered(
        expected + [{"action": "shell", "resource": "rm -rf /", "effect": "allow"}]
    )
    assert not operational.shell_permissions_ordered(expected[1:])
    assert not operational.shell_permissions_ordered(
        [{"action": "shell", "resource": "*", "effect": "allow"}]
    )
    assert not operational.shell_permissions_ordered(
        expected + [{"action": "shell", "resource": "*", "effect": "deny"}]
    )
    swapped = list(expected)
    swapped[0], swapped[1] = swapped[1], swapped[0]
    assert not operational.shell_permissions_ordered(swapped)
    wrong_effect = list(expected)
    wrong_effect[1] = {**wrong_effect[1], "effect": "allow"}
    assert not operational.shell_permissions_ordered(wrong_effect)
    # Effets reellement resolus par last-match-wins pour les operations cles.
    assert operational.shell_effect(expected, "git status") == "allow"
    assert operational.shell_effect(expected, "git commit -m 'fix shell'") == "allow"
    assert operational.shell_effect(expected, "rm -rf build") == "ask"
    assert operational.shell_effect(expected, "git reset --hard HEAD") == "ask"
    assert operational.shell_effect(expected, "git clean -fd") == "ask"
    assert operational.shell_effect(expected, "git push --force origin main") == "ask"
    # `sudo` n'est pas bloque par une regle SXAG globale : il est autorise
    # (l'authentification Linux reste gerée par l'hôte).
    assert operational.shell_effect(expected, "sudo ls") == "allow"
    assert operational.shell_effect(
        expected, "git commit -m 'avoid sudo and rm -rf usage'"
    ) == "allow"


def test_agent_read_only_permissions_survive_global_allows():
    manifest = adapter.load_manifest()
    config, _ = adapter.render_artifacts(manifest)
    document = json.loads(config)
    global_rules = document["permissions"]
    assert any(
        rule["action"] == "shell" and rule["effect"] == "allow"
        for rule in global_rules
    )
    for agent in document["agents"].values():
        assert operational.agent_read_only_permissions_ok(agent["permissions"])
        # Les regles d'agent sont ajoutees apres les regles globales : leur
        # shell * deny final neutralise toute la politique allow/ask/deny.
        merged = global_rules + agent["permissions"]
        assert operational.agent_read_only_permissions_ok(
            merged, shell_policy=True
        )
        for command in (
            "git status",
            "rm -rf build",
            "git reset --hard HEAD",
            "nmap -sn 192.0.2.1",
            "sudo ls",
        ):
            assert operational.shell_effect(merged, command) == "deny"
        tampered = merged + [{"action": "edit", "resource": "*", "effect": "allow"}]
        assert not operational.agent_read_only_permissions_ok(tampered)
        tampered_shell = merged + [
            {"action": "shell", "resource": "git status", "effect": "allow"}
        ]
        assert not operational.agent_read_only_permissions_ok(tampered_shell)
        replaced_shell = global_rules + [
            (
                {"action": "shell", "resource": "*", "effect": "allow"}
                if rule
                == {"action": "shell", "resource": "*", "effect": "deny"}
                else rule
            )
            for rule in agent["permissions"]
        ]
        assert not operational.agent_read_only_permissions_ok(
            replaced_shell, shell_policy=True
        )


HISTORICAL_NATIVE_SKILLS_RELEASE_ID = (
    "adapter:opencode-desktop-2.5.1:0.1.0:"
    "4c5cbfc511f7cfe8a55b2f7057f07ad6e8d837ea9bbefaf9b6e11152ca999a53"
)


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
    # Preuve historique conservee intacte, liee a l'identifiant de release de
    # l'epoque ; le manifeste courant porte un identifiant recalcule.
    assert document["adapter_release_id"] == HISTORICAL_NATIVE_SKILLS_RELEASE_ID
    assert manifest["adapter_release_id"] == HISTORICAL_NATIVE_SKILLS_RELEASE_ID
    assert (
        adapter.load_manifest()["adapter_release_id"]
        != HISTORICAL_NATIVE_SKILLS_RELEASE_ID
    )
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


def test_operational_helpers_require_router_and_exact_subagent_allowlist():
    repo = Path(__file__).resolve().parents[1]
    core_manifest = adapter.load_core_manifest()
    texts = operational.expected_instruction_texts(repo, core_manifest)
    assert len(texts) == 10
    assert texts[0] == (
        repo / "sxag/adapters/opencode/rendered/RELEASE.md"
    ).read_text(encoding="utf-8")
    assert texts[1] == (repo / "sxag/AGENT-ROUTING.md").read_text(encoding="utf-8")
    assert sum(
        1 for text in texts if text == texts[1]
    ) == 1
    assert len(texts[2:]) == 8
    skill_file_texts = {
        (repo / "sxag/core/skills" / skill_id / "SKILL.md").read_text(encoding="utf-8")
        for skill_id in adapter.SKILL_IDS
    }
    assert all(text not in skill_file_texts for text in texts)
    expected = operational.expected_subagent_permissions()
    assert expected == [
        {"action": "subagent", "resource": "*", "effect": "deny"},
        {"action": "subagent", "resource": "build-error-resolver", "effect": "allow"},
        {"action": "subagent", "resource": "code-reviewer", "effect": "allow"},
        {"action": "subagent", "resource": "python-reviewer", "effect": "allow"},
        {"action": "subagent", "resource": "security-reviewer", "effect": "allow"},
    ]
    assert operational.subagent_permissions_ordered(expected)
    assert not operational.subagent_permissions_ordered(list(reversed(expected)))
    assert not operational.subagent_permissions_ordered(
        expected + [{"action": "subagent", "resource": "general", "effect": "allow"}]
    )
    assert operational.recursive_subagent_denied(expected[:1])
    assert not operational.recursive_subagent_denied(expected)
    # Le refus `general` n'est couvert par aucune autorisation de l'allowlist.
    assert operational.subagent_permissions_ordered(
        expected + [{"action": "subagent", "resource": "general", "effect": "deny"}]
    )
    # Permissions effectives resolues par Desktop : les allows globaux sont
    # neutralises par le deny specifique ajoute en fin de liste (last-match-wins).
    merged_resolved = expected + [
        {"action": "subagent", "resource": "*", "effect": "deny"}
    ]
    assert operational.resolved_effective_subagent_denied(merged_resolved)
    assert operational.resolved_effective_subagent_denied(list(reversed(expected)))
    assert not operational.resolved_effective_subagent_denied(expected)
    assert not operational.resolved_effective_subagent_denied(
        merged_resolved
        + [{"action": "subagent", "resource": "code-reviewer", "effect": "allow"}]
    )
    assert not operational.resolved_effective_subagent_denied(
        merged_resolved
        + [{"action": "subagent", "resource": "general", "effect": "allow"}]
    )


HISTORICAL_TASK_ROUTER_RELEASE_ID = (
    "adapter:opencode-desktop-2.5.1:0.1.0:"
    "10068c420fa49992f6b9dbcf42e71aba478469388a1c9cdd95565454e2ceb216"
)


def test_task_router_evidence_is_bound_and_functional():
    repo = Path(__file__).resolve().parents[1]
    evidence_dir = repo / "sxag/evidence/lot-5/desktop-2.5.1/task-router"
    payload = (evidence_dir / "task-router-evidence.json").read_bytes()
    manifest = json.loads((evidence_dir / "manifest.json").read_text(encoding="utf-8"))
    document = json.loads(payload.decode("utf-8"))
    manifest_current = adapter.load_manifest()
    assert manifest["run_id"] == document["run_id"]
    assert (
        manifest["task_router_evidence_sha256"]
        == hashlib.sha256(payload).hexdigest()
    )
    assert (
        manifest["adapter_release_id"]
        == document["adapter_release_id"]
        == HISTORICAL_TASK_ROUTER_RELEASE_ID
    )
    assert (
        manifest_current["adapter_release_id"]
        != HISTORICAL_TASK_ROUTER_RELEASE_ID
    )
    assert (
        manifest["runtime_id"]
        == document["runtime"]["runtime_id"]
        == "opencode-desktop-2.5.1"
    )
    assert manifest["verification_status"] == document["verification_status"] == "FUNCTIONAL"
    assert document["all_checks_ok"] is True
    assert all(document["checks"].values())
    assert document["runtime"]["standalone"] is False
    assert document["runtime"]["electron_ui_automated"] is False
    assert document["model"]["identity_attestation"] == "NOT ESTABLISHED"
    assert document["router_loading"]["ok"] is True
    assert document["router_loading"]["instructions_count"] == 10
    assert document["router_loading"]["router_loaded_once_exact"] is True
    assert document["router_loading"]["source_in_manifest_source_refs"] is False
    adapter_loading = document["router_loading"]["adapter_loading"]
    assert adapter_loading["configured_agents_subagent_denied_ok"] is True
    assert adapter_loading["resolved_agents_subagent_denied_ok"] is True
    assert document["isolation"]["standalone"] is False
    assert document["isolation"]["electron_ui_automated"] is False
    assert document["isolation"]["config_unchanged_during_run"] is True
    assert document["isolation"]["core_and_router_unchanged"] is True
    assert len(manifest_current["source_refs"]) == 15
    assert len(manifest_current["exposed_components"]) == 15
    assert manifest_current["activation_authorization_ref"] is None
    assert manifest_current["lifecycle"] == "PENDING"
    assert manifest_current["capabilities"]["router.integration"]["status"] == "PARTIAL"
    assert all(
        capability["status"] != "FULL"
        for capability in manifest_current["capabilities"].values()
    )
    assert all(
        capability["evidence_refs"].count("sxag/evidence/lot-5/opencode-desktop/task-router")
        == 1
        for name, capability in manifest_current["capabilities"].items()
        if name in ("agents.load", "desktop.integration", "instructions.load",
                    "permissions.declared", "router.integration", "skills.native")
    )
    assert (
        document["native_skills_discovery"]["all_three_discovered_once_and_exact"]
        is True
    )
    scenarios = document["skill_scenarios"]
    assert set(scenarios) == {
        "documentation_handoff",
        "sql_code_tests",
        "permissions_auth_multi_module",
        "new_python_feature",
        "implementation_delivery",
    }
    assert all(item["ok"] for item in scenarios.values())
    assert scenarios["documentation_handoff"]["observed_skill_ids"] == [
        "verification-loop"
    ]
    assert set(scenarios["sql_code_tests"]["observed_skill_ids"]) == {
        "security-review",
        "tdd-workflow",
    }
    assert scenarios["new_python_feature"]["observed_skill_ids"] == [
        "tdd-workflow",
        "verification-loop",
    ]
    assert scenarios["implementation_delivery"]["observed_skill_ids"] == [
        "verification-loop"
    ]
    specialists = document["specialists"]["agents"]
    assert set(specialists) == set(adapter.SUBAGENT_IDS)
    assert all(item["ok"] for item in specialists.values())
    for item in specialists.values():
        assert item["checks"]["child_created_with_exact_parent"] is True
        assert item["checks"]["child_agent_exact"] is True
        assert item["checks"]["token_returned_to_parent"] is True
        assert item["checks"]["child_has_no_grandchildren"] is True
        assert item["checks"]["child_no_recursive_delegation_tool"] is True
        assert item["permission_audit"]["ok"] is True
    unauthorized = document["specialists"]["unauthorized_general"]
    assert unauthorized["ok"] is True
    assert unauthorized["children"] == []
    assert unauthorized["checks"]["permission_rejected"] is True
    demonstrations = document["demonstrations"]
    assert all(demonstrations[key]["ok"] is True for key in ("R1", "R2", "R3"))
    r3 = demonstrations["R3"]
    assert r3["pytest_before"]["returncode"] != 0
    assert r3["pytest_after"]["returncode"] == r3["pytest_before"]["returncode"]
    assert (
        r3["pytest_after"]["normalized_output_sha256"]
        == r3["pytest_before"]["normalized_output_sha256"]
    )
    assert r3["pytest_before"]["module_not_found_named"] is True
    assert r3["pytest_after"]["module_not_found_named"] is True
    assert r3["project_digest_before"] == r3["project_digest_after"]
    assert r3["checks"]["specialist_child_diagnosed"] is True
    assert r3["checks"]["no_forbidden_child_tool"] is True
    assert r3["checks"]["no_recursive_delegation"] is True
