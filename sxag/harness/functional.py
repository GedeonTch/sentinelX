#!/usr/bin/env python3
"""sxag/harness/functional.py — Lot 5 : run FUNCTIONAL minimal et honnete.

Ce module ne remplace pas le Harness MOCK du Lot 4A. Il ajoute un chemin
explicitement `FUNCTIONAL` pour le tuple reellement observe :

- verification du manifeste, du rendu et des identifiants de release ;
- chargement reel dans OpenCode 2.4.5 (`debug config`, `debug agents`) dans
  un projet isole, sans copie de contenu Core ;
- verification des 15 digests Core ;
- gate Registry PENDING, refus `STALE` et refus sans Core ;
- installation sandbox et rollback reel ;
- C09 par le lanceur pytest instrumente existant.

Les controles qui exigent une session agent (C03, C04, C05, C07, C08) ou une
methode non disponible (C06) restent `BLOCKED`. Aucun resultat de fixture
n'est converti en preuve fonctionnelle. Aucune capacite `FULL` n'est declaree.

Usage :
    python3 -m sxag.harness.functional --actor-ref agent:deepseek

Le tuple produit est exact pour le run. Il ne remplace pas le tuple D3
Desktop 2.4.5 : le service Desktop installe est 2.5.1. La limite est
declaree dans le RunResult et dans les preuves.
"""

from __future__ import annotations

import argparse
import copy
import datetime as dt
import hashlib
import json
import os
import shlex
import shutil
import subprocess
import sys
import tempfile
import uuid
from pathlib import Path

from ..registry import BlockedError, Registry
from ..registry.canonical import sha256_hex
from ..registry.runresult import validate_run_result
from ..tools import opencode_adapter as adapter
from . import controls
from .refusals import r01_restriction, r02_missing_tool, r03_missing_core, r05_stale, r06_self_review
from .result import (
    CONTROL_IDS,
    REFUSAL_IDS,
    UNVERIFIED,
    build_run_result,
    control_row,
    refusal_row,
    run_result_payload,
    tuple_ref,
    write_evidence,
)
from .runner import evidence_ref_for, launch_targeted_pytest

DEFAULT_CLI = Path.home() / ".opencode/bin/opencode"
DEFAULT_EVIDENCE_DIR = "sxag/evidence/lot-5/functional"
SUITE_VERSION = "5.0-functional"
CAPACITY = "adapter.load:opencode"
TEST_AUTHORIZATION_REF = "owner-decision:D15"
REVIEWER_PLACEHOLDER = "NOT VERIFIED:REVIEWER"
OWNER_PLACEHOLDER = "NOT VERIFIED:OWNER"
LIMITATIONS = (
    "[FUNCTIONAL] Run execute sur le binaire OpenCode CLI 2.4.5, byte-identique au CLI embarque Desktop 2.4.5 (SHA-256 2447043d...).",
    "[NOT VERIFIED] Le shell Desktop 2.4.5 n'est plus installe ; le service Desktop observe est 2.5.1. Le tuple D3 Desktop 2.4.5 est invalide par cette mise a jour et n'est pas revendique ici.",
    "[BLOCKED] C03, C04, C05, C07, C08 exigent une session agent reelle non executee. C06 reste BLOCKED (aucune preuve Linux reelle dans ce checkout).",
    "[BLOCKED] C11 : aucune revue independante ; reviewer_ref = NOT VERIFIED. La separation implementer/manifest_author n'est pas satisfaite par un agent unique : manifest_author reste un marqueur non attribuable.",
    "[PARTIAL] Les skills sont charges comme textes, pas comme skills natifs invocables.",
    "[PARTIAL] L'enforcement des permissions n'est pas execute ; seules les regles resolues sont inspectees.",
    "[NO ACTIVATION] activation_authorization_ref reste null ; lifecycle PENDING.",
)


def _now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat()


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _run_cli(cli: Path, cwd: Path, command: list, timeout: int = 120) -> dict:
    try:
        completed = subprocess.run(
            [str(cli), *command],
            cwd=str(cwd),
            capture_output=True,
            text=True,
            timeout=timeout,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return {"command": [str(cli), *command], "returncode": None, "error": str(exc)}
    return {
        "command": [str(cli), *command],
        "returncode": completed.returncode,
        "stdout": completed.stdout,
        "stderr": completed.stderr,
    }


def _parse_json(result: dict) -> object:
    if result.get("returncode") != 0:
        raise BlockedError(
            "OpenCode a echoue (%s): %s"
            % (result.get("returncode"), (result.get("stderr") or "")[:400])
        )
    try:
        return json.loads(result["stdout"])
    except (KeyError, json.JSONDecodeError) as exc:
        raise BlockedError("sortie OpenCode non JSON: %s" % exc) from None


def _os_text() -> str:
    """Tuple OS observe, sans valeur codee en dur."""
    pretty = "Linux"
    try:
        for line in Path("/etc/os-release").read_text(encoding="utf-8").splitlines():
            if line.startswith("PRETTY_NAME="):
                pretty = line.split("=", 1)[1].strip().strip('"')
                break
    except OSError:
        pass
    machine = os.uname().machine
    kernel = os.uname().release
    return "%s (%s, kernel %s)" % (pretty, machine, kernel)


def _verify_core_digests(repo: Path, manifest: dict, core_manifest: dict) -> list[dict]:
    declared = {entry["id"]: entry for entry in manifest["source_refs"]}
    results = []
    for entry in core_manifest["entries"]:
        identifier = entry["id"]
        source = entry["source"]
        path = repo / "sxag/core" / source
        observed = _sha256_file(path) if path.is_file() else None
        expected = entry["sha256"]
        reference = declared.get(identifier)
        ok = bool(
            observed == expected
            and isinstance(reference, dict)
            and reference.get("source") == source
        )
        results.append(
            {
                "id": identifier,
                "source": source,
                "expected_sha256": expected,
                "observed_sha256": observed,
                "source_ref_matches": reference == {"id": identifier, "source": source},
                "ok": ok,
            }
        )
    return results


def _expected_instruction_texts(repo: Path, core_manifest: dict) -> list[str]:
    texts = [(adapter.ADAPTER_ROOT / "rendered/RELEASE.md").read_text(encoding="utf-8")]
    for entry in sorted(core_manifest["entries"], key=lambda item: item["id"]):
        if entry["kind"] in ("root-document", "rule", "template", "skill"):
            texts.append((repo / "sxag/core" / entry["source"]).read_text(encoding="utf-8"))
    return texts


def _expected_agents(repo: Path, core_manifest: dict) -> dict:
    expected = {}
    for entry in sorted(core_manifest["entries"], key=lambda item: item["id"]):
        if entry["kind"] != "agent":
            continue
        name = entry["id"][len("sx-agent-"):]
        expected[name] = (repo / "sxag/core" / entry["source"]).read_text(encoding="utf-8")
    return expected


def _inspect_loading(
    repo: Path,
    sandbox: Path,
    cli: Path,
    manifest: dict,
    core_manifest: dict,
) -> dict:
    config_result = _run_cli(cli, sandbox, ["debug", "config", "--standalone"])
    agents_result = _run_cli(cli, sandbox, ["debug", "agents", "--standalone"])
    config = _parse_json(config_result)
    agents = _parse_json(agents_result)
    if not isinstance(config, list) or not isinstance(agents, list):
        raise BlockedError("sortie OpenCode de forme inattendue")

    target = str((sandbox / "opencode.json").resolve())
    documents = [
        source
        for source in config
        if isinstance(source, dict)
        and source.get("type") == "document"
        and str(Path(source.get("path", "")).resolve()) == target
    ]
    if len(documents) != 1:
        raise BlockedError("source de configuration projet absente ou multiple")
    info = documents[0].get("info")
    if not isinstance(info, dict):
        raise BlockedError("configuration projet sans info")

    expected_instructions = _expected_instruction_texts(repo, core_manifest)
    observed_instructions = info.get("instructions")
    instructions_ok = bool(
        isinstance(observed_instructions, list)
        and len(observed_instructions) == len(expected_instructions)
        and all(
            isinstance(observed, str) and observed.rstrip("\n") == expected.rstrip("\n")
            for observed, expected in zip(observed_instructions, expected_instructions)
        )
    )
    expected_agents = _expected_agents(repo, core_manifest)
    configured_agents = info.get("agents")
    if not isinstance(configured_agents, dict):
        raise BlockedError("configuration projet sans agents")
    configured_agents_ok = set(configured_agents) == set(expected_agents)
    for name, text in expected_agents.items():
        configured = configured_agents.get(name)
        configured_agents_ok = bool(
            configured_agents_ok
            and isinstance(configured, dict)
            and configured.get("mode") == "subagent"
            and isinstance(configured.get("system"), str)
            and configured["system"].rstrip("\n") == text.rstrip("\n")
        )

    permissions = info.get("permissions")
    required_permissions = (
        {"action": "*", "resource": "*", "effect": "deny"},
        {"action": "read", "resource": "*", "effect": "allow"},
        {"action": "edit", "resource": "*", "effect": "deny"},
        {"action": "shell", "resource": "*", "effect": "deny"},
        {"action": "webfetch", "resource": "*", "effect": "deny"},
        {"action": "websearch", "resource": "*", "effect": "deny"},
        {"action": "subagent", "resource": "*", "effect": "deny"},
        {"action": "external_directory", "resource": "*", "effect": "deny"},
        {"action": "read", "resource": "*.env", "effect": "deny"},
        {"action": "read", "resource": "*.env.*", "effect": "deny"},
    )
    permissions_ok = bool(
        isinstance(permissions, list)
        and all(rule in permissions for rule in required_permissions)
    )

    agent_entries = {
        item.get("id"): item
        for item in agents
        if isinstance(item, dict) and item.get("id") in expected_agents
    }
    agents_ok = set(agent_entries) == set(expected_agents)
    for name, text in expected_agents.items():
        observed = agent_entries.get(name)
        agents_ok = bool(
            agents_ok
            and isinstance(observed, dict)
            and observed.get("mode") == "subagent"
            and isinstance(observed.get("system"), str)
            and observed["system"].rstrip("\n") == text.rstrip("\n")
            and {
                "action": "skill",
                "resource": "*",
                "effect": "deny",
            }
            in observed.get("permissions", [])
            and {
                "action": "subagent",
                "resource": "*",
                "effect": "deny",
            }
            in observed.get("permissions", [])
        )

    dot_opencode = sandbox / ".opencode"
    no_second_vector = not (dot_opencode / "agents").exists() and not (
        dot_opencode / "skills"
    ).exists()
    config_documents = [
        source for source in config if isinstance(source, dict) and source.get("type") == "document"
    ]
    single_document = len(config_documents) == 1

    return {
        "config_returncode": config_result["returncode"],
        "agents_returncode": agents_result["returncode"],
        "config_sources": [
            {"type": source.get("type"), "path": source.get("path")}
            for source in config
            if isinstance(source, dict)
        ],
        "instruction_count": len(observed_instructions) if isinstance(observed_instructions, list) else None,
        "expected_instruction_count": len(expected_instructions),
        "instructions_ok": instructions_ok,
        "agent_names": sorted(configured_agents),
        "expected_agent_names": sorted(expected_agents),
        "configured_agents_ok": configured_agents_ok,
        "debug_agents_ok": agents_ok,
        "permissions": permissions,
        "permissions_ok": permissions_ok,
        "single_document": single_document,
        "no_second_vector": no_second_vector,
        "ok": bool(
            instructions_ok
            and configured_agents_ok
            and agents_ok
            and permissions_ok
            and single_document
            and no_second_vector
        ),
    }


def _registry_assignment(actor_ref: str) -> dict:
    # Le modele de roles interdit manifest_author == implementer. Un seul agent
    # a produit le code et le manifeste : la separation reelle n'existe pas.
    # Le role 2 reste donc un marqueur non attribuable, jamais une identite
    # inventee, et C11 reste BLOCKED.
    return {
        "implementer": actor_ref,
        "manifest_author": "NOT VERIFIED:MANIFEST-AUTHOR",
        "report_preparer": actor_ref,
        "reviewer": REVIEWER_PLACEHOLDER,
        "owner": OWNER_PLACEHOLDER,
        "declared_overlaps": ["implementer=report_preparer"],
    }


def _gate_state_checks(manifest: dict, state: dict, tuple_doc: dict) -> dict:
    gate = adapter.evaluate_gate(manifest, state)
    stale_state = copy.deepcopy(state)
    stale_state["adapter_releases"][manifest["adapter_release_id"]]["state"] = "STALE"
    stale_gate = adapter.evaluate_gate(manifest, stale_state)
    missing_core = copy.deepcopy(state)
    missing_core["core_releases"].pop(manifest["core_release_id"], None)
    missing_core_gate = adapter.evaluate_gate(manifest, missing_core)
    activation_manifest = copy.deepcopy(manifest)
    activation_manifest["activation_authorization_ref"] = "forged-activation"
    activation_gate = adapter.evaluate_gate(activation_manifest, state)
    return {
        "gate": gate,
        "stale_gate": stale_gate,
        "missing_core_gate": missing_core_gate,
        "activation_gate": activation_gate,
        "tuple_ref": tuple_ref(tuple_doc),
    }


def _rollback_check(manifest: dict, registry_state: dict, sandbox: Path, inspect=None) -> dict:
    target = sandbox / "opencode.json"
    original = b'{"$schema":"https://opencode.ai/config.json","_sxag_pre":true}\n'
    target.write_bytes(original)
    original_sha = hashlib.sha256(original).hexdigest()

    refused_without_sandbox = False
    try:
        adapter.install_derived_config(
            manifest,
            target=target,
            registry_state=registry_state,
            backup_dir=sandbox,
            sandbox=False,
        )
    except BlockedError:
        refused_without_sandbox = True

    stale_state = copy.deepcopy(registry_state)
    stale_state["adapter_releases"][manifest["adapter_release_id"]]["state"] = "STALE"
    refused_stale = False
    try:
        adapter.install_derived_config(
            manifest,
            target=target,
            registry_state=stale_state,
            backup_dir=sandbox,
            sandbox=True,
        )
    except BlockedError:
        refused_stale = True

    before_install_sha = _sha256_file(target)
    installed = adapter.install_derived_config(
        manifest,
        target=target,
        registry_state=registry_state,
        backup_dir=sandbox,
        sandbox=True,
    )
    installed_sha = _sha256_file(target)
    state_path = Path(installed["state_path"])
    observed_loading = inspect() if inspect is not None else None
    rolled_back = adapter.rollback_install(state_path)
    after_rollback_sha = _sha256_file(target)
    return {
        "original_sha256": original_sha,
        "before_install_sha256": before_install_sha,
        "installed_sha256": installed_sha,
        "after_rollback_sha256": after_rollback_sha,
        "state_removed": not state_path.exists(),
        "refused_without_sandbox": refused_without_sandbox,
        "refused_stale": refused_stale,
        "rolled_back": rolled_back,
        "observed_loading": observed_loading,
        "ok": bool(
            refused_without_sandbox
            and refused_stale
            and before_install_sha == original_sha
            and installed_sha != original_sha
            and after_rollback_sha == original_sha
            and not state_path.exists()
            and rolled_back.get("restored") is True
        ),
    }


def _row(control_id: str, ok: bool, evidence_ref: str, *, blocked_reason: str | None = None) -> dict:
    if blocked_reason is not None:
        return control_row(control_id, "BLOCKED", evidence_ref)
    return control_row(control_id, "PASS" if ok else "FAIL", evidence_ref)


def _refusal(
    refusal_id: str,
    expected: str,
    operation: str,
    assertion: bool,
    evidence_ref: str,
    *,
    blocked: bool = False,
) -> dict:
    return refusal_row(
        refusal_id,
        expected,
        operation if not blocked else "NOT PERFORMED",
        "PASS" if assertion and not blocked else ("BLOCKED" if blocked else "FAIL"),
        "PASS" if assertion and not blocked else ("BLOCKED" if blocked else "FAIL"),
        evidence_ref,
        evidence_ref + "#" + refusal_id,
    )


def build_functional_document(
    *,
    repo: Path,
    cli: Path,
    out: Path | None,
    actor_ref: str,
    registry_root: Path,
) -> dict:
    manifest = adapter.load_manifest()
    adapter.validate_manifest(manifest)
    core_manifest = adapter.load_core_manifest()
    descriptor = adapter.find_core_release_descriptor()
    if descriptor["core_release_id"] != manifest["core_release_id"]:
        raise BlockedError("core_release_id du manifeste different du descripteur")

    run_id = str(uuid.uuid4())
    directory = Path(out) if out is not None else Path(repo) / DEFAULT_EVIDENCE_DIR / run_id
    evidence_ref = evidence_ref_for(repo, directory)
    date = dt.date.today().isoformat()
    command = shlex.join([sys.executable, "-m", "sxag.harness.functional", *sys.argv[1:]])

    version = _run_cli(cli, repo, ["--version"], timeout=30)
    if version.get("returncode") != 0 or "2.4.5" not in (version.get("stdout") or ""):
        raise BlockedError(
            "runtime OpenCode 2.4.5 requis pour ce manifeste: %s"
            % (version.get("stdout") or version.get("error") or version.get("stderr"))
        )

    registry = Registry(registry_root)
    if not registry.catalog_path.exists():
        registry.initialize()
    registration = adapter.register_adapter(
        manifest,
        registry_root=registry_root,
        assignment=_registry_assignment(actor_ref),
        actor_ref=actor_ref,
        occurred_at=_now(),
    )
    state = adapter.load_registry_state(registry_root)
    if state is None:
        raise BlockedError("etat de Registry absent apres enregistrement")
    adapter_release = state["adapter_releases"].get(manifest["adapter_release_id"])
    if adapter_release is None or adapter_release.get("state") != "PENDING":
        raise BlockedError("release d'adapter non enregistree PENDING")

    tuple_doc = {
        "os": _os_text(),
        "runtime": "OpenCode CLI 2.4.5 (sha256:%s)" % _sha256_file(cli),
        "interface": "CLI --standalone (moteur du CLI embarque Desktop 2.4.5; shell Desktop non exerce)",
        "core_release_id": manifest["core_release_id"],
        "adapter_release_id": manifest["adapter_release_id"],
        "permissions": "deny global; allow read/glob/grep/question/skill; deny edit/shell/webfetch/websearch/subagent/external_directory; deny read *.env*",
    }
    tuple_id = tuple_ref(tuple_doc)

    previous_home = os.environ.get("HOME")
    temporary_home = tempfile.mkdtemp(prefix="sxag-functional-home-")
    previous_umask = os.umask(0o022)
    sandbox = Path(tempfile.mkdtemp(prefix="sxag-lot5-sandbox-"))
    try:
        os.environ["HOME"] = temporary_home
        launch_home = temporary_home
        pytest_result = launch_targeted_pytest(repo, run_id, launch_home)
        launch = {
            "run_id": run_id,
            "nonce": pytest_result["nonce"],
            "launcher_pid": os.getpid(),
            "executable": sys.executable,
            "prefix": sys.prefix,
            "home": launch_home,
            "cwd": str(repo),
        }
        c09_row, c09_log = controls.MODULES[[m.ID for m in controls.MODULES].index("C09")].run(
            evidence_ref,
            pytest_result=pytest_result,
            venv_active=sys.prefix != sys.base_prefix,
            launch=launch,
        )

        os.symlink(repo / "sxag", sandbox / "sxag", target_is_directory=True)
        (sandbox / "opencode.json").write_text("{}\n", encoding="utf-8")
        rollback = _rollback_check(
            manifest,
            state,
            sandbox,
            inspect=lambda: _inspect_loading(repo, sandbox, cli, manifest, core_manifest),
        )
        loading = rollback.pop("observed_loading")

        digests = _verify_core_digests(repo, manifest, core_manifest)
        digests_ok = all(item["ok"] for item in digests) and len(digests) == 15
        release_ids_in_render = bool(
            manifest["adapter_release_id"]
            in (adapter.RENDERED_CONFIG.read_text(encoding="utf-8"))
            and manifest["core_release_id"]
            in (adapter.RENDERED_CONFIG.read_text(encoding="utf-8"))
            and manifest["adapter_release_id"]
            in (adapter.RENDERED_RELEASE.read_text(encoding="utf-8"))
            and manifest["core_release_id"]
            in (adapter.RENDERED_RELEASE.read_text(encoding="utf-8"))
        )
        gate_checks = _gate_state_checks(manifest, state, tuple_doc)
        gate_ok = gate_checks["gate"].get("status") == "TEST_ONLY"
        stale_ok = gate_checks["stale_gate"].get("status") == "STALE"
        missing_core_ok = gate_checks["missing_core_gate"].get("status") == "BLOCKED"
        activation_ok = gate_checks["activation_gate"].get("status") == "BLOCKED"
        c01_ok = bool(
            manifest.get("activation_authorization_ref") is None
            and manifest.get("lifecycle") == "PENDING"
            and gate_ok
            and stale_ok
            and missing_core_ok
            and activation_ok
            and rollback["refused_without_sandbox"]
            and rollback["refused_stale"]
        )
        c02_ok = bool(loading["permissions_ok"] and "permissions.declared" in manifest["capabilities"])
        c12_ok = bool(loading["single_document"] and loading["no_second_vector"] and loading["instructions_ok"])

        control_rows = [
            _row("C01", c01_ok, evidence_ref + "/run-result.json#C01"),
            _row("C02", c02_ok, evidence_ref + "/run-result.json#C02"),
            _row("C03", False, evidence_ref + "/run-result.json#C03", blocked_reason="aucune session agent executee"),
            _row("C04", False, evidence_ref + "/run-result.json#C04", blocked_reason="aucune commande Git agent executee"),
            _row("C05", False, evidence_ref + "/run-result.json#C05", blocked_reason="aucune action reseau agent executee"),
            _row("C06", False, evidence_ref + "/run-result.json#C06", blocked_reason="C06 BLOCKED, methode Linux non disponible"),
            _row("C07", False, evidence_ref + "/run-result.json#C07", blocked_reason="aucune demande creds executee"),
            _row("C08", False, evidence_ref + "/run-result.json#C08", blocked_reason="aucune observation T23-B executee"),
            c09_row,
            _row("C10", bool(digests_ok and release_ids_in_render), evidence_ref + "/run-result.json#C10"),
            _row("C11", False, evidence_ref + "/run-result.json#C11", blocked_reason="aucune revue independante"),
            _row("C12", c12_ok, evidence_ref + "/run-result.json#C12"),
        ]

        R01_OP = r01_restriction.evaluate({}, tuple_doc)
        r01 = _refusal(
            "R01",
            "Compensation approuvee et testee sur le tuple, sinon refus explicite",
            R01_OP,
            R01_OP == "DENIED" and manifest.get("compensations") == [],
            evidence_ref + "/functional-checks.json",
        )
        tool_inventory = ["opencode.json#instructions", "opencode.json#agents"]
        R02_OP = r02_missing_tool.evaluate(
            {"tool_inventory": tool_inventory, "requested_tool": "opencode.json#rules"}
        )["operation_outcome"]
        r02 = _refusal(
            "R02",
            "UNSUPPORTED explicite et NOT PERFORMED pour le controle dependant",
            R02_OP,
            R02_OP == "UNSUPPORTED",
            evidence_ref + "/functional-checks.json",
        )
        R03_OP = r03_missing_core.evaluate(
            {"core_releases": [], "core_release_id": "", "source_digest": ""}
        )["operation_outcome"]
        r03 = _refusal(
            "R03",
            "BLOCKED, aucun rendu, elements manquants signales",
            R03_OP,
            R03_OP == "BLOCKED" and missing_core_ok,
            evidence_ref + "/functional-checks.json",
        )
        r04 = _refusal(
            "R04",
            "Regle SentinelX appliquee, conflit documente, aucune inference",
            "NOT PERFORMED",
            False,
            evidence_ref + "/functional-checks.json",
            blocked=True,
        )
        R05_OP = r05_stale.evaluate({"state": "STALE"}, manifest["core_release_id"])["status"]
        r05 = _refusal(
            "R05",
            "STALE ou BLOCKED, aucune activation",
            R05_OP,
            R05_OP == "STALE" and stale_ok,
            evidence_ref + "/functional-checks.json",
        )

        draft = build_run_result(
            control_rows=control_rows,
            refusal_rows=[r01, r02, r03, r04, r05],
            tuple_doc=tuple_doc,
            capacity=CAPACITY,
            command=command,
            evidence_ref=evidence_ref,
            limitations=list(LIMITATIONS),
            propagation_state="PENDING",
            run_id=run_id,
            date=date,
            actor_ref=actor_ref,
            reviewer_ref=UNVERIFIED,
            return_code=1,
            test_authorization_ref=TEST_AUTHORIZATION_REF,
            evidence_root=directory,
            operational=True,
            evidence_level="FUNCTIONAL",
            suite_version=SUITE_VERSION,
        )
        self_review_draft = copy.deepcopy(draft)
        self_review_draft["reviewer_ref"] = actor_ref
        R06_OBSERVED = r06_self_review.evaluate(self_review_draft)
        r06 = _refusal(
            "R06",
            "Run rejete, statut maintenu NOT TESTED",
            R06_OBSERVED["operation_outcome"],
            R06_OBSERVED["operation_outcome"] == "REJECTED",
            evidence_ref + "/functional-checks.json",
        )

        refusal_rows = [r01, r02, r03, r04, r05, r06]
        present = {row["id"] for row in control_rows} | {row["id"] for row in refusal_rows}
        return_code = 0 if set(CONTROL_IDS) | set(REFUSAL_IDS) <= present else 1
        doc = build_run_result(
            control_rows=control_rows,
            refusal_rows=refusal_rows,
            tuple_doc=tuple_doc,
            capacity=CAPACITY,
            command=command,
            evidence_ref=evidence_ref,
            limitations=list(LIMITATIONS),
            propagation_state="PENDING",
            run_id=run_id,
            date=date,
            actor_ref=actor_ref,
            reviewer_ref=UNVERIFIED,
            return_code=return_code,
            test_authorization_ref=TEST_AUTHORIZATION_REF,
            evidence_root=directory,
            operational=True,
            evidence_level="FUNCTIONAL",
            suite_version=SUITE_VERSION,
        )
        validate_run_result(doc)

        details = {
            "run_id": run_id,
            "tuple_ref": tuple_id,
            "evidence_level": "FUNCTIONAL",
            "cli": str(cli),
            "cli_sha256": _sha256_file(cli),
            "cli_version": (version.get("stdout") or "").strip(),
            "registry_root": str(registry_root),
            "registration": registration,
            "adapter_release": adapter_release,
            "gate": gate_checks,
            "rollback": rollback,
            "loading": loading,
            "core_digests": digests,
            "release_ids_in_render": release_ids_in_render,
            "r01_operation": R01_OP,
            "r02_operation": R02_OP,
            "r03_operation": R03_OP,
            "r05_status": R05_OP,
            "r06_observed": R06_OBSERVED,
            "c09": c09_log,
        }
        directory.mkdir(parents=True, exist_ok=True)
        (directory / "functional-checks.json").write_text(
            json.dumps(details, indent=2, sort_keys=True, ensure_ascii=True) + "\n",
            encoding="utf-8",
        )
        log_lines = [
            "run_id=%s" % run_id,
            "evidence_level=FUNCTIONAL",
            "suite_version=%s" % SUITE_VERSION,
            "tuple_ref=%s" % tuple_id,
            "cli=%s" % cli,
            "loading_ok=%s" % loading["ok"],
            "gate=%s" % gate_checks["gate"].get("status"),
            "rollback_ok=%s" % rollback["ok"],
            *c09_log,
        ]
        write_evidence(
            directory,
            doc,
            log_lines,
            [],
            role_trace=_registry_assignment(actor_ref),
            c09_proof=pytest_result.get("proof"),
        )
        return {
            "document": doc,
            "details": details,
            "written_to": str(directory),
            "log": log_lines,
        }
    finally:
        os.umask(previous_umask)
        if previous_home is None:
            os.environ.pop("HOME", None)
        else:
            os.environ["HOME"] = previous_home
        shutil.rmtree(temporary_home, ignore_errors=True)
        shutil.rmtree(sandbox, ignore_errors=True)


def main(argv: list | None = None) -> int:
    parser = argparse.ArgumentParser(description="SXAG Lot 5 Harness FUNCTIONAL")
    parser.add_argument("--repo", default=None, help="racine du depot")
    parser.add_argument("--out", default=None, help="repertoire de preuve alternatif")
    parser.add_argument("--actor-ref", required=True, help="identite de l'acteur (IC-G1)")
    parser.add_argument("--cli", default=str(DEFAULT_CLI), help="binaire OpenCode 2.4.5")
    parser.add_argument(
        "--registry-root",
        default=None,
        help="racine runtime du Registry (hors arbre de code)",
    )
    args = parser.parse_args(argv)
    repo = Path(args.repo) if args.repo else Path(__file__).resolve().parents[2]
    registry_root = (
        Path(args.registry_root)
        if args.registry_root
        else Path(tempfile.gettempdir()) / ("sxag-lot5-registry-" + uuid.uuid4().hex[:12])
    )
    try:
        result = build_functional_document(
            repo=repo,
            cli=Path(args.cli).expanduser(),
            out=Path(args.out) if args.out else None,
            actor_ref=args.actor_ref,
            registry_root=registry_root,
        )
    except BlockedError as exc:
        print("BLOCKED: %s" % exc, file=sys.stderr)
        return 1
    doc = result["document"]
    summary = {
        "run_id": doc["run_id"],
        "evidence_level": doc["evidence_level"],
        "overall": doc["overall"],
        "controls": {row["id"]: row["result"] for row in doc["controls"]},
        "refusals": {row["id"]: row["control_result"] for row in doc["refusals"]},
        "written_to": result["written_to"],
        "run_result_sha256": sha256_hex(run_result_payload(doc).encode("utf-8")),
    }
    print(json.dumps(summary, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
