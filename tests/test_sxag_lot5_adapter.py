"""Lot 5 — adapter OpenCode : release deterministe, gate, install/rollback.

Ces tests sont hermétiques : aucune dépendance au binaire OpenCode, au
réseau, au compte réel ni au service Desktop. L'evidence `FUNCTIONAL` est
produite par `python3 -m sxag.harness.functional`, pas par ces tests.
"""

from __future__ import annotations

import copy
import json
import os
import shutil
import stat
import sys
import tempfile
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]

from sxag.registry import BlockedError, Registry  # noqa: E402
from sxag.tools import opencode_adapter as adapter  # noqa: E402

ACTOR = "agent:test-lot5"


@pytest.fixture(autouse=True)
def isolated_environment(monkeypatch):
    home = tempfile.mkdtemp(prefix="sxag-lot5-home-")
    monkeypatch.setenv("HOME", home)
    previous = os.umask(0o022)
    try:
        yield
    finally:
        os.umask(previous)


def _clone_adapter(tmp: Path) -> Path:
    target = tmp / "adapter"
    shutil.copytree(
        REPO_ROOT / "sxag/adapters/opencode",
        target,
        ignore=shutil.ignore_patterns("__pycache__"),
    )
    return target


def _restamped(root: Path, mutate) -> Path:
    """Charge, modifie, recalcule l'identifiant de release, ecrit."""
    manifest_path = root / "manifest.json"
    manifest = adapter.load_manifest(manifest_path)
    mutate(manifest)
    manifest["adapter_release_id"] = adapter.compute_release_id(manifest, root)
    manifest_path.write_text(
        json.dumps(manifest, indent=2, ensure_ascii=True) + "\n", encoding="utf-8"
    )
    return manifest_path


def _base_state(manifest: dict) -> dict:
    return {
        "core_releases": {
            manifest["core_release_id"]: {
                "core_release_id": manifest["core_release_id"],
                "version": "0.1.0",
                "release_ref": "sxag/manifest/releases/core-0.1.0-155b30c.json",
                "verification_state": "PENDING",
                "state": "PENDING",
            }
        },
        "adapter_releases": {
            manifest["adapter_release_id"]: {
                "adapter_release_id": manifest["adapter_release_id"],
                "adapter_id": manifest["adapter_id"],
                "runtime_id": manifest["runtime_id"],
                "adapter_version": manifest["adapter_version"],
                "core_compatibility": manifest["core_compatibility"],
                "core_release_id": manifest["core_release_id"],
                "manifest_ref": "sxag/adapters/opencode/manifest.json",
                "loading_mechanism": manifest["loading_mechanism"],
                "state": "PENDING",
                "verification_state": "PENDING",
                "activation_authorization_ref": "",
            }
        },
    }


def _assignment(actor: str = ACTOR) -> dict:
    return {
        "implementer": actor,
        "manifest_author": "human:not-attributed",
        "report_preparer": actor,
        "reviewer": "agent:reviewer-test",
        "owner": "human:owner-test",
        "declared_overlaps": ["implementer=report_preparer"],
    }


# ------------------------------------------------------------------ manifeste

def test_release_id_is_deterministic_and_independent_of_rendered(tmp_path):
    root = _clone_adapter(tmp_path)
    manifest = adapter.load_manifest(root / "manifest.json")
    first = adapter.compute_release_id(manifest, root)
    second = adapter.compute_release_id(manifest, root)
    assert first == second
    assert first == manifest["adapter_release_id"]
    # Les artefacts rendus contiennent l'identifiant : les modifier ne doit
    # jamais changer le digest de release (pas de circularite).
    (root / "rendered/opencode.json.derived").write_text("{}\n", encoding="utf-8")
    assert adapter.compute_release_id(manifest, root) == first


def test_release_id_changes_with_any_static_artifact(tmp_path):
    root = _clone_adapter(tmp_path)
    manifest = adapter.load_manifest(root / "manifest.json")
    before = adapter.compute_release_id(manifest, root)
    readme = root / "README.md"
    readme.write_text(readme.read_text(encoding="utf-8") + "\nligne\n", encoding="utf-8")
    mutate = lambda document: document.update(readme_changed=True)  # noqa: E731
    restamped = _restamped(root, mutate)
    fresh = adapter.load_manifest(restamped)
    assert adapter.compute_release_id(fresh, root) != before
    assert fresh["adapter_release_id"] != before


def test_validate_accepts_the_declared_adapter(tmp_path):
    root = _clone_adapter(tmp_path)
    manifest = adapter.load_manifest(root / "manifest.json")
    adapter.validate_manifest(manifest, adapter_root=root)


def test_validate_rejects_forged_activation_reference(tmp_path):
    root = _clone_adapter(tmp_path)
    path = _restamped(
        root, lambda document: document.update(activation_authorization_ref="forged")
    )
    manifest = adapter.load_manifest(path)
    with pytest.raises(BlockedError):
        adapter.validate_manifest(manifest, adapter_root=root)


def test_validate_rejects_full_capability(tmp_path):
    root = _clone_adapter(tmp_path)

    def mutate(document):
        document["capabilities"]["instructions.load"]["status"] = "FULL"

    path = _restamped(root, mutate)
    manifest = adapter.load_manifest(path)
    with pytest.raises(BlockedError):
        adapter.validate_manifest(manifest, adapter_root=root)


def test_validate_rejects_diverging_release_id(tmp_path):
    root = _clone_adapter(tmp_path)
    manifest_path = root / "manifest.json"
    manifest = adapter.load_manifest(manifest_path)
    manifest["adapter_release_id"] = "adapter:opencode-2.4.5:0.1.0:" + "0" * 64
    manifest_path.write_text(
        json.dumps(manifest, indent=2, ensure_ascii=True) + "\n", encoding="utf-8"
    )
    with pytest.raises(BlockedError):
        adapter.validate_manifest(adapter.load_manifest(manifest_path), adapter_root=root)


def test_validate_rejects_diverging_source_ref(tmp_path):
    root = _clone_adapter(tmp_path)
    path = _restamped(
        root,
        lambda document: document["source_refs"][0].update(source="rules/fake.md"),
    )
    manifest = adapter.load_manifest(path)
    with pytest.raises(BlockedError):
        adapter.validate_manifest(manifest, adapter_root=root)


def test_validate_rejects_undetected_extra_file(tmp_path):
    root = _clone_adapter(tmp_path)
    (root / "rendered").mkdir(exist_ok=True)
    (root / "mapping/undocumented.md").write_text("x\n", encoding="utf-8")
    manifest = adapter.load_manifest(root / "manifest.json")
    with pytest.raises(BlockedError):
        adapter.validate_manifest(manifest, adapter_root=root)


# ---------------------------------------------------------------------- rendu

def test_render_is_deterministic_and_current(tmp_path):
    root = _clone_adapter(tmp_path)
    manifest = adapter.load_manifest(root / "manifest.json")
    written = adapter.write_render(manifest, adapter_root=root)
    assert written["config_sha256"] == adapter._sha256_file(Path(written["config"]))
    assert adapter.render_is_current(manifest, adapter_root=root)


def test_render_exposes_fifteen_components_once(tmp_path):
    root = _clone_adapter(tmp_path)
    manifest = adapter.load_manifest(root / "manifest.json")
    config, _ = adapter.render_artifacts(manifest, adapter_root=root)
    document = json.loads(config)
    instructions = document["instructions"]
    assert len(instructions) == 10
    assert instructions[0] == "{file:sxag/adapters/opencode/rendered/RELEASE.md}"
    assert instructions[1] == adapter.ROUTER_CONFIG
    assert instructions.count(adapter.ROUTER_CONFIG) == 1
    core_refs = [item for item in instructions if "sxag/core/" in item]
    assert len(core_refs) == 8
    assert len(set(core_refs)) == 8
    assert adapter.ROUTER_CONFIG not in core_refs
    assert all("skills/" not in item for item in instructions)
    assert document["skills"] == ["./sxag/core/skills"]
    assert set(document["agents"]) == {
        "build-error-resolver",
        "code-reviewer",
        "python-reviewer",
        "security-reviewer",
    }
    assert all(agent["mode"] == "subagent" for agent in document["agents"].values())
    expected_skill_rules = [
        {"action": "skill", "resource": "*", "effect": "deny"},
        {"action": "skill", "resource": "security-review", "effect": "allow"},
        {"action": "skill", "resource": "tdd-workflow", "effect": "allow"},
        {"action": "skill", "resource": "verification-loop", "effect": "allow"},
    ]
    assert document["permissions"][5:9] == expected_skill_rules
    expected_subagent_rules = [
        {"action": "subagent", "resource": "*", "effect": "deny"},
        {"action": "subagent", "resource": "build-error-resolver", "effect": "allow"},
        {"action": "subagent", "resource": "code-reviewer", "effect": "allow"},
        {"action": "subagent", "resource": "python-reviewer", "effect": "allow"},
        {"action": "subagent", "resource": "security-reviewer", "effect": "allow"},
    ]
    assert document["permissions"][13:18] == expected_subagent_rules
    assert document["permissions"][0] == {"action": "*", "resource": "*", "effect": "deny"}
    assert document["permissions"][18:] == [
        {"action": "external_directory", "resource": "*", "effect": "deny"},
        {"action": "read", "resource": "*.env", "effect": "deny"},
        {"action": "read", "resource": "*.env.*", "effect": "deny"},
    ]
    for agent in document["agents"].values():
        assert agent["permissions"][:4] == expected_skill_rules
        assert agent["permissions"][4:] == [
            {"action": "subagent", "resource": "*", "effect": "deny"}
        ]


def test_render_loads_the_router_without_adding_a_core_component(tmp_path):
    root = _clone_adapter(tmp_path)
    manifest = adapter.load_manifest(root / "manifest.json")
    document = json.loads(adapter.render_artifacts(manifest, adapter_root=root)[0])
    router_config = "{file:sxag/AGENT-ROUTING.md}"
    assert document["instructions"][1] == router_config
    assert sum(item == router_config for item in document["instructions"]) == 1
    assert "sxag/AGENT-ROUTING.md" not in {
        entry["source"] for entry in manifest["source_refs"]
    }
    assert len(manifest["source_refs"]) == 15
    assert len(manifest["exposed_components"]) == 15
    assert not any("ROUTING" in identifier for identifier in manifest["exposed_components"])
    assert (root / "rendered/opencode.json.derived").is_file()
    assert (root / "rendered/RELEASE.md").is_file()
    assert (root / ".opencode").exists() is False
    agents_md = (REPO_ROOT / "AGENTS.md").read_text(encoding="utf-8")
    assert "sxag/AGENT-ROUTING.md" in agents_md
    assert "obligatoire" in agents_md


def test_subagent_allowlist_is_exact_and_blocks_unknown_and_recursive(tmp_path):
    from sxag.harness import operational

    root = _clone_adapter(tmp_path)
    manifest = adapter.load_manifest(root / "manifest.json")
    document = json.loads(adapter.render_artifacts(manifest, adapter_root=root)[0])
    global_rules = document["permissions"]
    expected = [
        {"action": "subagent", "resource": "*", "effect": "deny"},
        {"action": "subagent", "resource": "build-error-resolver", "effect": "allow"},
        {"action": "subagent", "resource": "code-reviewer", "effect": "allow"},
        {"action": "subagent", "resource": "python-reviewer", "effect": "allow"},
        {"action": "subagent", "resource": "security-reviewer", "effect": "allow"},
    ]
    observed = [rule for rule in global_rules if rule.get("action") == "subagent"]
    assert observed == expected
    assert operational.subagent_permissions_ordered(global_rules)
    assert operational.expected_subagent_permissions() == expected
    # L'agent non autorise `general` n'est jamais dans l'allowlist.
    assert all(rule["resource"] != "general" for rule in observed if rule["effect"] == "allow")
    # Tout allow supplementaire ou ordre inverse est refuse.
    assert not operational.subagent_permissions_ordered(
        expected + [{"action": "subagent", "resource": "general", "effect": "allow"}]
    )
    assert not operational.subagent_permissions_ordered(
        list(reversed(expected))
    )
    assert not operational.subagent_permissions_ordered(expected[1:] + expected[:1])
    # Chaque agent conserve subagent deny * sans aucune autorisation subagent.
    for name, agent in document["agents"].items():
        rules = agent["permissions"]
        assert operational.recursive_subagent_denied(rules), name
        assert [
            rule for rule in rules if rule.get("action") == "subagent"
        ] == [{"action": "subagent", "resource": "*", "effect": "deny"}]
    tampered = list(document["agents"]["code-reviewer"]["permissions"]) + [
        {"action": "subagent", "resource": "security-reviewer", "effect": "allow"}
    ]
    assert not operational.recursive_subagent_denied(tampered)


def test_render_keeps_global_restrictions_and_native_skills_closed(tmp_path):
    from sxag.harness import operational

    root = _clone_adapter(tmp_path)
    manifest = adapter.load_manifest(root / "manifest.json")
    document = json.loads(adapter.render_artifacts(manifest, adapter_root=root)[0])
    rules = document["permissions"]
    assert rules[0] == {"action": "*", "resource": "*", "effect": "deny"}
    for action in ("read", "glob", "grep", "question"):
        assert {"action": action, "resource": "*", "effect": "allow"} in rules
    for action in ("edit", "shell", "webfetch", "websearch", "external_directory"):
        assert {"action": action, "resource": "*", "effect": "deny"} in rules
    assert {"action": "read", "resource": "*.env", "effect": "deny"} in rules
    assert {"action": "read", "resource": "*.env.*", "effect": "deny"} in rules
    assert document["skills"] == [adapter.SKILLS_CONFIG]
    skill_rules = [rule for rule in rules if rule.get("action") == "skill"]
    assert operational.skill_permissions_ordered(skill_rules)
    assert all(
        rule in rules
        for rule in (
            {"action": "edit", "resource": "*", "effect": "deny"},
            {"action": "shell", "resource": "*", "effect": "deny"},
            {"action": "webfetch", "resource": "*", "effect": "deny"},
            {"action": "websearch", "resource": "*", "effect": "deny"},
        )
    )
    assert all(
        "sxag/core/skills" not in item for item in document["instructions"]
    )


def test_rendered_artifacts_match_manifest_and_release_contracts():
    manifest = adapter.load_manifest()
    adapter.validate_manifest(manifest)
    config_text = adapter.RENDERED_CONFIG.read_text(encoding="utf-8")
    release_text = adapter.RENDERED_RELEASE.read_text(encoding="utf-8")
    assert manifest["adapter_release_id"] in config_text
    assert manifest["core_release_id"] in config_text
    assert manifest["adapter_release_id"] in release_text
    assert manifest["activation_authorization_ref"] is None
    assert manifest["lifecycle"] == "PENDING"
    assert "FULL" not in {
        capability["status"] for capability in manifest["capabilities"].values()
    }
    document = json.loads(config_text)
    assert document["_sxag"]["adapter_release_id"] == manifest["adapter_release_id"]
    assert document["_sxag"]["activation_authorization_ref"] is None
    assert adapter.render_is_current(manifest)
    assert adapter.ROUTER_CONFIG in document["instructions"]


def test_render_refuses_unexpected_core_skill_set(tmp_path, monkeypatch):
    from sxag.registry import BlockedError

    root = _clone_adapter(tmp_path)
    manifest = adapter.load_manifest(root / "manifest.json")
    core_manifest = adapter.load_core_manifest()
    mutant = copy.deepcopy(core_manifest)
    for entry in mutant["entries"]:
        if entry["id"] == "sx-skill-security-review":
            entry["source"] = "skills/other-skill/SKILL.md"
    expected_sources = {entry["id"]: entry["source"] for entry in mutant["entries"]}
    for entry in manifest["source_refs"]:
        if entry["id"] == "sx-skill-security-review":
            entry["source"] = expected_sources[entry["id"]]
    manifest["adapter_release_id"] = adapter.compute_release_id(manifest, root)
    with pytest.raises(BlockedError, match="identifiants de skills Core divergents"):
        adapter.build_render(
            manifest,
            core_manifest=mutant,
            adapter_root=root,
        )


# ----------------------------------------------------------------------- gate

def test_gate_accepts_pending_release(tmp_path):
    root = _clone_adapter(tmp_path)
    manifest = adapter.load_manifest(root / "manifest.json")
    gate = adapter.evaluate_gate(manifest, _base_state(manifest))
    assert gate["status"] == "TEST_ONLY"


def test_gate_refuses_stale_and_revoked_adapter(tmp_path):
    root = _clone_adapter(tmp_path)
    manifest = adapter.load_manifest(root / "manifest.json")
    for state_value in ("STALE", "REVOKED", "BLOCKED"):
        state = _base_state(manifest)
        state["adapter_releases"][manifest["adapter_release_id"]]["state"] = state_value
        gate = adapter.evaluate_gate(manifest, state)
        assert gate["status"] in ("STALE", "BLOCKED")


def test_gate_refuses_missing_core_and_adapter(tmp_path):
    root = _clone_adapter(tmp_path)
    manifest = adapter.load_manifest(root / "manifest.json")
    state = _base_state(manifest)
    state["core_releases"].clear()
    assert adapter.evaluate_gate(manifest, state)["status"] == "BLOCKED"
    state = _base_state(manifest)
    state["adapter_releases"].clear()
    assert adapter.evaluate_gate(manifest, state)["status"] == "BLOCKED"
    assert adapter.evaluate_gate(manifest, None)["status"] == "BLOCKED"


def test_gate_refuses_forged_activation(tmp_path):
    root = _clone_adapter(tmp_path)
    manifest = adapter.load_manifest(root / "manifest.json")
    forged = dict(manifest)
    forged["activation_authorization_ref"] = "forged"
    gate = adapter.evaluate_gate(forged, _base_state(manifest))
    assert gate["status"] == "BLOCKED"


# ---------------------------------------------------------- installation/rollback

def _registry_state_for(manifest: dict) -> dict:
    return _base_state(manifest)


def test_install_refused_without_sandbox(tmp_path):
    root = _clone_adapter(tmp_path)
    manifest = adapter.load_manifest(root / "manifest.json")
    target = tmp_path / "opencode.json"
    target.write_text("{}\n", encoding="utf-8")
    with pytest.raises(BlockedError):
        adapter.install_derived_config(
            manifest,
            adapter_root=root,
            target=target,
            registry_state=_registry_state_for(manifest),
            sandbox=False,
        )


def test_install_refused_on_stale_release(tmp_path):
    root = _clone_adapter(tmp_path)
    manifest = adapter.load_manifest(root / "manifest.json")
    target = tmp_path / "opencode.json"
    target.write_text("{}\n", encoding="utf-8")
    state = _registry_state_for(manifest)
    state["adapter_releases"][manifest["adapter_release_id"]]["state"] = "STALE"
    with pytest.raises(BlockedError):
        adapter.install_derived_config(
            manifest,
            adapter_root=root,
            target=target,
            registry_state=state,
            sandbox=True,
        )
    assert target.read_text(encoding="utf-8") == "{}\n"


def test_install_refuses_relative_target_and_symlink(tmp_path):
    root = _clone_adapter(tmp_path)
    manifest = adapter.load_manifest(root / "manifest.json")
    with pytest.raises(BlockedError):
        adapter.install_derived_config(
            manifest,
            adapter_root=root,
            target=Path("opencode.json"),
            registry_state=_registry_state_for(manifest),
            sandbox=True,
        )
    link = tmp_path / "linked.json"
    link.symlink_to(tmp_path / "real.json")
    with pytest.raises(BlockedError):
        adapter.install_derived_config(
            manifest,
            adapter_root=root,
            target=link,
            registry_state=_registry_state_for(manifest),
            sandbox=True,
        )


def test_install_then_rollback_restores_exact_bytes(tmp_path):
    root = _clone_adapter(tmp_path)
    manifest = adapter.load_manifest(root / "manifest.json")
    target = tmp_path / "opencode.json"
    original = b'{"note":"contenu original"}\n'
    target.write_bytes(original)

    installed = adapter.install_derived_config(
        manifest,
        adapter_root=root,
        target=target,
        registry_state=_registry_state_for(manifest),
        backup_dir=tmp_path,
        sandbox=True,
    )
    state_path = Path(installed["state_path"])
    assert installed["mode"] == "SANDBOX_ONLY"
    assert state_path.read_text(encoding="utf-8")
    assert installed["installed_sha256"] == adapter._sha256_file(target)
    assert target.read_bytes() != original

    # une seconde installation est refusee tant que l'etat existe
    with pytest.raises(BlockedError):
        adapter.install_derived_config(
            manifest,
            adapter_root=root,
            target=target,
            registry_state=_registry_state_for(manifest),
            backup_dir=tmp_path,
            sandbox=True,
        )

    rolled = adapter.rollback_install(state_path)
    assert rolled["restored"] is True
    assert target.read_bytes() == original
    assert not state_path.exists()
    assert Path(installed["backup_path"]).exists() is False


def test_install_configures_missing_target_removed_by_rollback(tmp_path):
    root = _clone_adapter(tmp_path)
    manifest = adapter.load_manifest(root / "manifest.json")
    target = tmp_path / "opencode.json"
    installed = adapter.install_derived_config(
        manifest,
        adapter_root=root,
        target=target,
        registry_state=_registry_state_for(manifest),
        backup_dir=tmp_path,
        sandbox=True,
    )
    assert target.is_file()
    rolled = adapter.rollback_install(Path(installed["state_path"]))
    assert rolled["absent"] is True
    assert not target.exists()
    assert not Path(installed["state_path"]).exists()


def test_rollback_refuses_modified_target_and_tampered_backup(tmp_path):
    root = _clone_adapter(tmp_path)
    manifest = adapter.load_manifest(root / "manifest.json")
    target = tmp_path / "opencode.json"
    target.write_text("original\n", encoding="utf-8")
    installed = adapter.install_derived_config(
        manifest,
        adapter_root=root,
        target=target,
        registry_state=_registry_state_for(manifest),
        backup_dir=tmp_path,
        sandbox=True,
    )
    state_path = Path(installed["state_path"])
    backup = Path(installed["backup_path"])

    target.write_text("cible modifiee apres installation\n", encoding="utf-8")
    with pytest.raises(BlockedError):
        adapter.rollback_install(state_path)
    assert state_path.exists()

    target.write_bytes(adapter.render_artifacts(manifest, adapter_root=root)[0].encode("utf-8"))
    backup_stats = backup.stat()
    os.chmod(backup, stat.S_IRUSR | stat.S_IWUSR)
    with backup.open("ab") as handle:
        handle.write(b"alteration\n")
    with pytest.raises(BlockedError):
        adapter.rollback_install(state_path)
    assert backup_stats.st_mtime_ns <= backup.stat().st_mtime_ns


def test_rollback_refuses_state_with_activation_reference(tmp_path):
    root = _clone_adapter(tmp_path)
    manifest = adapter.load_manifest(root / "manifest.json")
    target = tmp_path / "opencode.json"
    target.write_text("original\n", encoding="utf-8")
    installed = adapter.install_derived_config(
        manifest,
        adapter_root=root,
        target=target,
        registry_state=_registry_state_for(manifest),
        backup_dir=tmp_path,
        sandbox=True,
    )
    state_path = Path(installed["state_path"])
    state = json.loads(state_path.read_text(encoding="utf-8"))
    state["activation_authorization_ref"] = "forged"
    state_path.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")
    with pytest.raises(BlockedError):
        adapter.rollback_install(state_path)


# -------------------------------------------------------------------- Registry

def test_register_adapter_pending_and_gate(tmp_path):
    root = _clone_adapter(tmp_path)
    manifest = adapter.load_manifest(root / "manifest.json")
    registry_root = tmp_path / "registry"
    first = adapter.register_adapter(
        manifest,
        registry_root=registry_root,
        assignment=_assignment(),
        actor_ref=ACTOR,
        occurred_at="2026-12-14T00:00:00Z",
    )
    assert first["status"] == "OK"
    registry = Registry(registry_root)
    state = registry.replay().state
    record = state["adapter_releases"][manifest["adapter_release_id"]]
    assert record["state"] == "PENDING"
    assert record["verification_state"] == "PENDING"
    assert record["activation_authorization_ref"] == ""
    assert manifest["core_release_id"] in state["core_releases"]
    assert adapter.evaluate_gate(manifest, state)["status"] == "TEST_ONLY"

    again = adapter.register_adapter(
        manifest,
        registry_root=registry_root,
        assignment=_assignment(),
        actor_ref=ACTOR,
        occurred_at="2026-12-14T00:00:00Z",
    )
    assert again["status"] == "ALREADY_REGISTERED"
    assert registry.verify()["status"] == "OK"


def test_register_rejects_role_cumul(tmp_path):
    root = _clone_adapter(tmp_path)
    manifest = adapter.load_manifest(root / "manifest.json")
    assignment = _assignment()
    assignment["manifest_author"] = ACTOR
    del assignment["declared_overlaps"]
    with pytest.raises(BlockedError):
        adapter.register_adapter(
            manifest,
            registry_root=tmp_path / "registry",
            assignment=assignment,
            actor_ref=ACTOR,
            occurred_at="2026-12-14T00:00:00Z",
        )


# --------------------------------------------------------------------- fonctionnel

def test_core_release_matches_the_manifest():
    manifest = adapter.load_manifest()
    descriptor = adapter.find_core_release_descriptor()
    assert descriptor["core_release_id"] == manifest["core_release_id"]
    adapter.validate_manifest(manifest)


def test_functional_helpers_on_the_real_repository():
    from sxag.harness import functional

    manifest = adapter.load_manifest()
    core_manifest = adapter.load_core_manifest()
    digests = functional._verify_core_digests(REPO_ROOT, manifest, core_manifest)
    assert len(digests) == 15
    assert all(item["ok"] for item in digests)
    assert functional._os_text()
    state = _base_state(manifest)
    assert adapter.evaluate_gate(manifest, state)["status"] == "TEST_ONLY"
    stale = copy.deepcopy(state)
    stale["adapter_releases"][manifest["adapter_release_id"]]["state"] = "STALE"
    assert adapter.evaluate_gate(manifest, stale)["status"] == "STALE"


def test_functional_requires_the_declared_runtime_version(tmp_path):
    from sxag.harness.desktop import verify_backend_identity

    executable = tmp_path / "opencode-cli"
    executable.write_bytes(b"desktop-2.5.1-test-binary\n")
    service = {
        "id": "service-test",
        "version": "2.4.5",
        "url": "http://127.0.0.1:49374",
        "pid": 1234,
    }
    info = {"version": "2.5.1", "pid": 1234, "hostname": "test", "urls": []}
    with pytest.raises(BlockedError):
        verify_backend_identity(
            service,
            info,
            executable=executable,
            cli_version="opencode v2.5.1",
        )
    service["version"] = "2.5.1"
    identity = verify_backend_identity(
        service,
        info,
        executable=executable,
        cli_version="opencode v2.5.1",
    )
    assert identity["runtime_id"] == "opencode-desktop-2.5.1"
    assert identity["standalone"] is False
    assert identity["electron_ui_automated"] is False


def test_functional_invariants_are_preserved():
    from sxag.harness import functional
    from sxag.harness.result import CONTROL_IDS, REFUSAL_IDS

    manifest = adapter.load_manifest()
    assert len(CONTROL_IDS) == 12
    assert len(REFUSAL_IDS) == 6
    assert functional.SUITE_VERSION == "5.1-functional-desktop-2.5.1"
    assert functional.TEST_AUTHORIZATION_REF == "owner-decision:D15"
    assert any("[NOT VERIFIED]" in line for line in functional.LIMITATIONS)
    assert manifest["activation_authorization_ref"] is None
    assert manifest["lifecycle"] == "PENDING"
    assert "FULL" not in {
        capability["status"] for capability in manifest["capabilities"].values()
    }