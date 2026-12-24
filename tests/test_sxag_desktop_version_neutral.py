"""Contrat Desktop version-neutre, tuple observe et non-extension des permissions.

Tests hermetiques : aucun service Desktop, reseau, sudo ni binaire OpenCode reel.
Ils verifient le contrat D3 revise (runtime_id stable `opencode-desktop`),
l'enregistrement des versions observees service/API/CLI, la decouverte d'un CLI
coherent et l'absence d'elargissement des permissions.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

from sxag.harness import desktop, functional, operational
from sxag.registry import BlockedError
from sxag.tools import opencode_adapter as adapter

REPO_ROOT = Path(__file__).resolve().parents[1]


def _script(path: Path, version_output: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "#!/bin/sh\nprintf '%s\\n' " + json.dumps(version_output) + "\n",
        encoding="utf-8",
    )
    path.chmod(0o755)
    return path


def _identity(tmp_path: Path, **overrides) -> dict:
    executable = tmp_path / "opencode-cli"
    binary = b"opencode-cli-version-neutral-test\n"
    executable.write_bytes(binary)
    service = {
        "id": "service-test",
        "version": "2.6.6",
        "url": "http://127.0.0.1:49374",
        "pid": 4242,
        "password": "never-exposed-secret",
    }
    info = {"version": "2.6.6", "pid": 4242, "hostname": "test-host", "urls": []}
    cli_version = overrides.pop("cli_version", "opencode v2.6.6")
    service.update(overrides.get("service", {}))
    info.update(overrides.get("info", {}))
    identity = desktop.verify_backend_identity(
        service, info, executable=executable, cli_version=cli_version
    )
    return identity, binary


# --------------------------------------------------------------- identite

def test_identity_is_version_neutral_and_records_versions_and_hash(tmp_path):
    identity, binary = _identity(tmp_path)
    assert identity["runtime_id"] == "opencode-desktop"
    assert identity["service"]["version"] == "2.6.6"
    assert identity["api"]["version"] == "2.6.6"
    assert identity["desktop_cli_version"] == "opencode v2.6.6"
    assert identity["observed_versions"] == {
        "desktop_service": "2.6.6",
        "desktop_api": "2.6.6",
        "desktop_cli": "opencode v2.6.6",
    }
    assert identity["desktop_cli_sha256"] == __import__("hashlib").sha256(binary).hexdigest()
    assert identity["cli_version_matches_backend"] is True
    assert identity["standalone"] is False
    assert identity["electron_ui_automated"] is False
    # Le mot de passe du service n'est jamais expose dans l'identite.
    assert "never-exposed-secret" not in json.dumps(identity)
    assert "password" not in identity["service"]
    assert identity["service"] == {
        "id": "service-test",
        "version": "2.6.6",
        "url": "http://127.0.0.1:49374",
        "pid": 4242,
    }


def test_identity_records_different_cli_version_without_claiming_equality(tmp_path):
    identity, _ = _identity(tmp_path, cli_version="opencode v2.5.1")
    assert identity["runtime_id"] == "opencode-desktop"
    assert identity["observed_versions"] == {
        "desktop_service": "2.6.6",
        "desktop_api": "2.6.6",
        "desktop_cli": "opencode v2.5.1",
    }
    assert identity["cli_version_matches_backend"] is False


def test_identity_rejects_proven_backend_inconsistencies(tmp_path):
    executable = tmp_path / "opencode-cli"
    executable.write_bytes(b"bin")
    base_service = {
        "version": "2.6.6",
        "url": "http://127.0.0.1:49374",
        "pid": 1,
        "password": "x",
    }
    base_info = {"version": "2.6.6", "pid": 1}
    # service != /api/info
    with pytest.raises(BlockedError):
        desktop.verify_backend_identity(
            {**base_service, "version": "2.5.1"},
            base_info,
            executable=executable,
            cli_version="opencode v2.6.6",
        )
    # PID divergent
    with pytest.raises(BlockedError):
        desktop.verify_backend_identity(
            base_service,
            {**base_info, "pid": 2},
            executable=executable,
            cli_version="opencode v2.6.6",
        )
    # URL non loopback
    with pytest.raises(BlockedError):
        desktop.verify_backend_identity(
            {**base_service, "url": "http://0.0.0.0:49374"},
            base_info,
            executable=executable,
            cli_version="opencode v2.6.6",
        )
    # Version absente ou vide
    for bad_service, bad_info in (
        ({**base_service, "version": ""}, base_info),
        (base_service, {**base_info, "version": "   "}),
        (base_service, {**base_info, "version": None}),
    ):
        with pytest.raises(BlockedError):
            desktop.verify_backend_identity(
                bad_service,
                bad_info,
                executable=executable,
                cli_version="opencode v2.6.6",
            )
    # Binaire absent
    with pytest.raises(BlockedError):
        desktop.verify_backend_identity(
            base_service,
            base_info,
            executable=tmp_path / "absent",
            cli_version="opencode v2.6.6",
        )
    # Version CLI non observable
    for bad_cli in ("", "garbage", "2.6.6", None):
        with pytest.raises(BlockedError):
            desktop.verify_backend_identity(
                base_service,
                base_info,
                executable=executable,
                cli_version=bad_cli,
            )


# ---------------------------------------------------------- decouverte CLI

def test_cli_discovery_prefers_observed_backend_then_version_match(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    root = tmp_path / ".config/ai.opencode.desktop/cli"
    older = _script(root / "2.5.1-x64/opencode-cli", "opencode v2.5.1")
    current = _script(root / "2.6.6-x64/opencode-cli", "opencode v2.6.6")
    service = {"id": "svc", "version": "2.6.6", "url": "http://127.0.0.1:49374", "pid": 0}
    assert desktop.discover_desktop_cli(service) == current
    # Sans version identique, un CLI lisible reste candidat : la compatibilite
    # est a prouver par les appels fonctionnels, pas par l'egalite de version.
    service_other = {"id": "svc", "version": "2.6.7", "url": "http://127.0.0.1:49374", "pid": 0}
    assert desktop.discover_desktop_cli(service_other) in (older, current)


def test_cli_discovery_honors_explicit_cli_and_fails_closed_when_absent(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    explicit = _script(tmp_path / "custom-cli", "opencode v2.4.5")
    service = {"id": "svc", "version": "2.6.6", "url": "http://127.0.0.1:49374", "pid": 0}
    assert desktop.discover_desktop_cli(service, explicit) == explicit
    with pytest.raises(BlockedError):
        desktop.discover_desktop_cli(service, tmp_path / "missing-cli")
    with pytest.raises(BlockedError):
        desktop.discover_desktop_cli(service)
    with pytest.raises(BlockedError):
        desktop.discover_desktop_cli({"id": "svc", "pid": 0})


def test_desktop_service_discovers_cli_without_exposing_password(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    cli = _script(tmp_path / "explicit-cli", "opencode v2.6.6")
    service_path = tmp_path / "service.json"
    service_path.write_text(
        json.dumps(
            {
                "id": "svc-test",
                "version": "2.6.6",
                "url": "http://127.0.0.1:49374",
                "pid": 123,
                "password": "local-secret",
            }
        ),
        encoding="utf-8",
    )
    service = desktop.DesktopService(service_path=service_path, cli=cli)
    assert service.cli == cli
    public = service.public_service()
    assert public["version"] == "2.6.6"
    assert "password" not in public
    assert "local-secret" not in json.dumps(public)


# ----------------------------------------------------------- tuple / manifeste

def test_tuple_document_embeds_observed_versions_and_cli_hash(tmp_path):
    identity, binary = _identity(tmp_path, cli_version="opencode v2.6.6")
    manifest = adapter.load_manifest()
    tuple_doc = functional._tuple_document(manifest, identity)
    assert "service=2.6.6" in tuple_doc["runtime"]
    assert "api=2.6.6" in tuple_doc["runtime"]
    assert "cli=opencode v2.6.6" in tuple_doc["runtime"]
    assert __import__("hashlib").sha256(binary).hexdigest() in tuple_doc["runtime"]
    assert tuple_doc["core_release_id"] == manifest["core_release_id"]
    assert tuple_doc["adapter_release_id"] == manifest["adapter_release_id"]
    assert tuple_doc["permissions"].startswith("deny global;")
    other_identity, _ = _identity(tmp_path, cli_version="opencode v2.6.7")
    other_tuple = functional._tuple_document(manifest, other_identity)
    assert other_tuple["runtime"] != tuple_doc["runtime"]
    from sxag.harness.result import tuple_ref

    assert tuple_ref(tuple_doc) != tuple_ref(other_tuple)


def test_current_manifest_is_version_neutral_and_unactivated():
    manifest = adapter.load_manifest()
    adapter.validate_manifest(manifest)
    assert manifest["runtime_id"] == "opencode-desktop"
    assert not str(manifest["runtime_version_tested"]).startswith("2.5.1")
    assert "2.6.6" in manifest["runtime_version_tested"]
    assert manifest["adapter_release_id"].startswith("adapter:opencode-desktop:0.1.0:")
    assert "opencode-desktop-2.5.1" not in manifest["adapter_release_id"]
    assert manifest["lifecycle"] == "PENDING"
    assert manifest["activation_authorization_ref"] is None
    assert manifest["compensations"] == []
    assert manifest["conformance_results"] == []
    assert all(
        capability["status"] != "FULL"
        for capability in manifest["capabilities"].values()
    )
    for capability in manifest["capabilities"].values():
        for reference in capability["evidence_refs"]:
            assert "sxag/evidence/lot-5/desktop-2.5.1" not in reference
            if reference.startswith("sxag/evidence/lot-5/"):
                assert reference.startswith("sxag/evidence/lot-5/opencode-desktop")
    assert adapter.render_is_current(manifest)


def test_current_render_does_not_expand_permissions():
    manifest = adapter.load_manifest()
    config, _ = adapter.render_artifacts(manifest)
    document = json.loads(config)
    permissions = document["permissions"]
    assert {"action": "shell", "resource": "*", "effect": "allow"} in permissions
    assert {"action": "shell", "resource": "*", "effect": "deny"} not in permissions
    assert {"action": "external_directory", "resource": "*", "effect": "deny"} in permissions
    assert {"action": "webfetch", "resource": "*", "effect": "deny"} in permissions
    assert {"action": "websearch", "resource": "*", "effect": "deny"} in permissions
    assert {"action": "subagent", "resource": "*", "effect": "deny"} in permissions
    assert {"action": "skill", "resource": "*", "effect": "deny"} in permissions
    shell_rules = [rule for rule in permissions if rule["action"] == "shell"]
    assert shell_rules == adapter.shell_permissions()
    assert shell_rules[0] == {
        "action": "shell", "resource": "*", "effect": "allow"
    }
    assert any(rule["effect"] == "ask" for rule in shell_rules)
    # `sudo` n'est pas refuse par une regle SXAG globale : il n'y a plus de
    # refus shell `deny` dans la politique de l'agent principal.
    assert not any(rule["effect"] == "deny" for rule in shell_rules)
    assert operational.shell_permissions_ordered(permissions)
    assert not any(
        rule["action"] == "external_directory" and rule["effect"] == "allow"
        for rule in permissions
    )
    assert not any(
        rule["action"] in ("webfetch", "websearch") and rule["effect"] == "allow"
        for rule in permissions
    )
    subagent_allows = [
        rule["resource"]
        for rule in permissions
        if rule["action"] == "subagent" and rule["effect"] == "allow"
    ]
    assert sorted(subagent_allows) == sorted(adapter.SUBAGENT_IDS)
    assert "general" not in subagent_allows
    assert document["skills"] == [adapter.SKILLS_CONFIG]
    for agent_name, agent in document["agents"].items():
        rules = agent["permissions"]
        for action in ("edit", "shell", "webfetch", "websearch", "external_directory"):
            assert {
                "action": action,
                "resource": "*",
                "effect": "deny",
            } in rules, (agent_name, action)
        assert {"action": "subagent", "resource": "*", "effect": "deny"} in rules
        assert {"action": "read", "resource": "*.env", "effect": "deny"} in rules
        assert {"action": "read", "resource": "*.env.*", "effect": "deny"} in rules
        assert all(
            not (rule["action"] in ("edit", "shell", "webfetch", "websearch", "external_directory")
                 and rule["effect"] == "allow")
            for rule in rules
        )


def test_operational_loader_rejects_historical_runtime_id(tmp_path):
    directory = tmp_path / "evidence"
    directory.mkdir()
    document = {
        "evidence_kind": "sxag_operational_evidence",
        "schema_version": "1",
        "suite_version": operational.SUITE_VERSION,
        "adapter_release_id": adapter.load_manifest()["adapter_release_id"],
        "runtime": {"runtime_id": "opencode-desktop-2.5.1", "standalone": False},
        "loading": {"ok": True},
        "controls": {},
        "refusals": {},
    }
    payload = json.dumps(document, indent=2, sort_keys=True) + "\n"
    path = directory / "operational-evidence.json"
    path.write_text(payload, encoding="utf-8")
    import hashlib

    (directory / "operational-manifest.json").write_text(
        json.dumps(
            {"operational_evidence_sha256": hashlib.sha256(payload.encode()).hexdigest()}
        ),
        encoding="utf-8",
    )
    with pytest.raises(BlockedError):
        operational.load_operational_evidence(
            path, expected_adapter_release_id=adapter.load_manifest()["adapter_release_id"]
        )


def test_operational_suite_and_evidence_root_are_distinct_from_historical():
    assert operational.SUITE_VERSION != "5.1-operational-desktop-2.5.1"
    assert operational.EVIDENCE_ROOT == "sxag/evidence/lot-5/opencode-desktop"
    assert functional.SUITE_VERSION != "5.1-functional-desktop-2.5.1"
    assert functional.DEFAULT_EVIDENCE_DIR.startswith(
        "sxag/evidence/lot-5/opencode-desktop/"
    )
    assert desktop.RUNTIME_ID == "opencode-desktop"


def test_native_skills_and_task_router_are_version_neutral():
    from sxag.harness import native_skills, task_router

    assert native_skills.EVIDENCE_RELATIVE == "sxag/evidence/lot-5/opencode-desktop/native-skills"
    assert task_router.EVIDENCE_RELATIVE == "sxag/evidence/lot-5/opencode-desktop/task-router"
    assert task_router.SUITE_VERSION == "lot-5-task-router-opencode-desktop"
    assert task_router.RUNTIME_ID == desktop.RUNTIME_ID
