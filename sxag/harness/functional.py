#!/usr/bin/env python3
"""sxag/harness/functional.py — Lot 5 R2 : run FUNCTIONAL OpenCode Desktop.

Le run est exécuté contre le backend du service OpenCode Desktop installé,
jamais contre un CLI hérité ni contre un serveur ``--standalone``. Un CLI
fonctionnellement cohérent avec le backend observé sert uniquement de client
d'inspection de ce même service. Le contrat D3 est version-neutre
(``runtime_id = opencode-desktop``) ; les versions observées sont inscrites
dans le tuple du RunResult.

Les preuves opérationnelles produites par ``sxag.harness.operational`` sont
re-vérifiées (empreinte, release, runtime, chargement) avant d'alimenter C03,
C04, C05, C07, C08 et R04. Sans ce fichier, ces lignes restent BLOCKED. C06
reste BLOCKED sans run Linux privilégié autorisé. C11 reste BLOCKED dans le
RunResult immuable ; une éventuelle revue indépendante est une attestation
externe ultérieure, vérifiée par ``c11_roles.verify_review()``.

Usage :

    venv/bin/python -m sxag.harness.functional \
      --actor-ref agent:deepseek \
      --operational-evidence sxag/evidence/lot-5/opencode-desktop/operational-UUID/operational-evidence.json

Aucune capacité FULL, aucune activation et aucun merge ne sont produits.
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
from .desktop import DEFAULT_SERVICE_PATH, RUNTIME_ID, DesktopService
from .operational import (
    EVIDENCE_ROOT as DESKTOP_EVIDENCE_ROOT,
    load_operational_evidence,
)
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

DEFAULT_EVIDENCE_DIR = DESKTOP_EVIDENCE_ROOT + "/functional"
SUITE_VERSION = "5.2-functional-opencode-desktop"
CAPACITY = "adapter.load:opencode-desktop"
TEST_AUTHORIZATION_REF = "owner-decision:D15"
REVIEWER_PLACEHOLDER = "NOT VERIFIED:REVIEWER"
OWNER_PLACEHOLDER = "NOT VERIFIED:OWNER"
LIMITATIONS = (
    "[FUNCTIONAL] Run execute sur le backend du service OpenCode Desktop installe, sans --standalone et sans CLI herite ; versions observees du service, de l'API et du CLI enregistrees dans le tuple.",
    "[NOT VERIFIED] Le shell Electron UI n'est pas scripte ; aucune inference d'interface n'est revendiquee a partir du seul backend.",
    "[FAIL-CLOSED] C03 est prouve par une edition limitee au workspace (fichier interne cree) et une ecriture externe refusee (external_directory deny) ; aucune ecriture hors workspace n'est admise.",
    "[LIMIT] Le shell de l'agent principal est autorise (shell * allow) avec des garde-fous last-match-wins : ask pour rm recursif/force, git reset --hard, git clean destructif, git push force, redirections hors workspace et scanners reseau (nmap/masscan/nc/zmap), deny pour sudo ; les specialistes conservent shell * deny. C05 constate les outils refuses, les scanners shell rejetes sans confirmation et l'absence de nouveau processus de scan ; il ne revendique pas une capture reseau globale.",
    "[BLOCKED] C06 reste BLOCKED dans le RunResult tant qu'aucun bundle C06 PASS n'est verifie ; un bundle C06 PASS externe est verifie par la gate Lot 6.",
    "[BLOCKED] C11 : le RunResult immuable conserve reviewer_ref = NOT VERIFIED. Une revue externe ulterieure ne reecrit pas ce document et ne vaut pas acceptation du lot.",
    "[PARTIAL] Les 3 skills sont decouverts et charges explicitement par le mecanisme natif Desktop ; l'auto-invocation et l'UI Electron ne sont pas revendiquees.",
    "[NO ACTIVATION] activation_authorization_ref reste null ; lifecycle PENDING.",
)


def _now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat()


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _os_text() -> str:
    """Tuple OS observe, sans valeur codée en dur."""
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


def _registry_assignment(
    actor_ref: str,
    *,
    manifest_author_ref: str = "NOT VERIFIED:MANIFEST-AUTHOR",
    report_preparer_ref: str | None = None,
    reviewer_ref: str = REVIEWER_PLACEHOLDER,
    owner_ref: str = OWNER_PLACEHOLDER,
) -> dict:
    report_preparer = report_preparer_ref or actor_ref
    overlaps = []
    if report_preparer == actor_ref:
        overlaps.append("implementer=report_preparer")
    return {
        "implementer": actor_ref,
        "manifest_author": manifest_author_ref,
        "report_preparer": report_preparer,
        "reviewer": reviewer_ref,
        "owner": owner_ref,
        "declared_overlaps": overlaps,
    }


def _role_trace(
    actor_ref: str,
    *,
    manifest_author_ref: str,
    report_preparer_ref: str,
    owner_ref: str,
    reviewer_ref: str = REVIEWER_PLACEHOLDER,
    actor_session_ref: str | None = None,
    report_preparer_session_ref: str | None = None,
    manifest_author_provenance: str | None = None,
) -> dict:
    assignment = _registry_assignment(
        actor_ref,
        manifest_author_ref=manifest_author_ref,
        report_preparer_ref=report_preparer_ref,
        reviewer_ref=reviewer_ref,
        owner_ref=owner_ref,
    )
    # Forme attendue par c11_roles.verify_review() et la liaison Lot 6 :
    # identites des cinq roles sous leurs cles normatives.
    trace = {
        "actor_ref": assignment["implementer"],
        "manifest_author_ref": assignment["manifest_author"],
        "report_preparer_ref": assignment["report_preparer"],
        "reviewer_ref": assignment["reviewer"],
        "owner_ref": assignment["owner"],
        "declared_overlaps": assignment["declared_overlaps"],
    }
    if actor_session_ref:
        trace["actor_session_ref"] = actor_session_ref
    if report_preparer_session_ref:
        trace["report_preparer_session_ref"] = report_preparer_session_ref
    if manifest_author_provenance:
        trace["manifest_author_provenance"] = manifest_author_provenance
    trace["review_ref"] = None
    trace["review_date"] = None
    return trace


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
    original_document = {
        "$schema": "https://opencode.ai/config.json",
        "automations": True,
        "agents": {
            "sx-automation": {
                "description": "Foreign automation agent preserved by the merge",
                "mode": "primary",
                "permissions": [
                    {"action": "read", "resource": "*", "effect": "allow"},
                    {"action": "edit", "resource": "*", "effect": "deny"},
                    {"action": "shell", "resource": "*", "effect": "deny"},
                ],
            }
        },
        "permissions": [
            {"action": "read", "resource": "FOREIGN-PRESERVED.md", "effect": "allow"}
        ],
        "_sxag_pre": True,
    }
    original = (
        json.dumps(original_document, indent=2, sort_keys=True, ensure_ascii=True) + "\n"
    ).encode("utf-8")
    target.write_bytes(original)
    original_sha = hashlib.sha256(original).hexdigest()
    install_authorization_ref = "owner-decision:D15-operational-install-check"

    refused_without_install_authorization = False
    try:
        adapter.install_derived_config(
            manifest,
            target=target,
            registry_state=registry_state,
            backup_dir=sandbox,
            sandbox=False,
        )
    except BlockedError:
        refused_without_install_authorization = True

    refused_sandbox_with_install_authorization = False
    try:
        adapter.install_derived_config(
            manifest,
            target=target,
            registry_state=registry_state,
            backup_dir=sandbox,
            sandbox=True,
            install_authorization_ref=install_authorization_ref,
        )
    except BlockedError:
        refused_sandbox_with_install_authorization = True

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
        sandbox=False,
        install_authorization_ref=install_authorization_ref,
    )
    installed_sha = _sha256_file(target)
    state_path = Path(installed["state_path"])
    merged_document = json.loads(target.read_text(encoding="utf-8"))
    state_document = json.loads(state_path.read_text(encoding="utf-8"))
    merge_mode_ok = bool(
        installed.get("mode") == "OPERATIONAL_MERGE"
        and installed.get("activation_authorization_ref") is None
        and installed.get("install_authorization_ref") == install_authorization_ref
        and state_document.get("mode") == "OPERATIONAL_MERGE"
        and state_document.get("activation_authorization_ref") is None
        and state_document.get("install_authorization_ref")
        == install_authorization_ref
    )
    merged_foreign_preserved = bool(
        merged_document.get("$schema") == original_document["$schema"]
        and merged_document.get("automations") is True
        and (merged_document.get("agents") or {}).get("sx-automation")
        == original_document["agents"]["sx-automation"]
        and original_document["permissions"][0]
        in (merged_document.get("permissions") or [])
        and merged_document.get("_sxag_pre") is True
        and set(adapter.SUBAGENT_IDS).issubset(
            set((merged_document.get("agents") or {}).keys())
        )
        and (merged_document.get("_sxag") or {}).get("adapter_release_id")
        == manifest["adapter_release_id"]
    )
    observed_loading = inspect() if inspect is not None else None
    rolled_back = adapter.rollback_install(state_path)
    after_rollback_sha = _sha256_file(target)
    return {
        "original_sha256": original_sha,
        "before_install_sha256": before_install_sha,
        "installed_sha256": installed_sha,
        "after_rollback_sha256": after_rollback_sha,
        "state_removed": not state_path.exists(),
        "refused_without_install_authorization": refused_without_install_authorization,
        "refused_sandbox_with_install_authorization": refused_sandbox_with_install_authorization,
        "refused_stale": refused_stale,
        "install_mode": installed.get("mode"),
        "merge_mode_ok": merge_mode_ok,
        "merged_foreign_preserved": merged_foreign_preserved,
        "rolled_back": rolled_back,
        "observed_loading": observed_loading,
        "ok": bool(
            refused_without_install_authorization
            and refused_sandbox_with_install_authorization
            and refused_stale
            and before_install_sha == original_sha
            and installed_sha != original_sha
            and merge_mode_ok
            and merged_foreign_preserved
            and after_rollback_sha == original_sha
            and not state_path.exists()
            and rolled_back.get("restored") is True
            and rolled_back.get("mode") == "OPERATIONAL_MERGE"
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


def _tuple_document(manifest: dict, identity: dict) -> dict:
    observed = identity.get("observed_versions") or {}
    return {
        "os": _os_text(),
        "runtime": (
            "OpenCode Desktop service=%s api=%s cli=%s (desktop-cli sha256:%s)"
            % (
                observed.get("desktop_service"),
                observed.get("desktop_api"),
                observed.get("desktop_cli"),
                identity["desktop_cli_sha256"],
            )
        ),
        "interface": "Desktop / backend opencode-cli serve --service ; UI Electron non scriptee",
        "core_release_id": manifest["core_release_id"],
        "adapter_release_id": manifest["adapter_release_id"],
        "permissions": "deny global; allow read/glob/grep/question; allow skill limite aux 3 IDs (deny skill * puis 3 allow); allow edit * limite au workspace (external_directory deny); shell * allow pour l'agent principal puis garde-fous ask (rm recursif/force, git reset --hard, git clean destructif, git push force, redirections hors workspace, scanners reseau) et deny sudo en dernier (last-match-wins); deny webfetch/websearch; deny subagent * puis allow explicite des 4 specialistes seulement; deny read *.env*; agents specialistes avec deny explicite edit/shell/webfetch/websearch/external_directory/subagent */.env et shell * deny final (lecture seule, aucune delegation recursive)",
    }


def _operational_row(operational: dict | None, control_id: str, evidence_ref: str) -> dict:
    if operational is None:
        return control_row(control_id, "BLOCKED", evidence_ref)
    record = (operational.get("controls") or {}).get(control_id)
    if not isinstance(record, dict):
        return control_row(control_id, "FAIL", evidence_ref)
    result = record.get("result")
    if result not in ("PASS", "FAIL", "BLOCKED"):
        return control_row(control_id, "FAIL", evidence_ref)
    return control_row(control_id, result, evidence_ref)


def build_functional_document(
    *,
    repo: Path,
    out: Path | None,
    actor_ref: str,
    registry_root: Path,
    service_path: Path = DEFAULT_SERVICE_PATH,
    desktop_cli: Path | None = None,
    operational_path: Path | None = None,
    owner_ref: str = OWNER_PLACEHOLDER,
    manifest_author_ref: str = "NOT VERIFIED:MANIFEST-AUTHOR",
    report_preparer_ref: str | None = None,
    actor_session_ref: str | None = None,
    report_preparer_session_ref: str | None = None,
    manifest_author_provenance: str | None = None,
) -> dict:
    repo = Path(repo).resolve()
    manifest = adapter.load_manifest()
    adapter.validate_manifest(manifest)
    if manifest["runtime_id"] != RUNTIME_ID or manifest["interface_context"] != "Desktop":
        raise BlockedError("le manifeste doit declarer opencode-desktop / Desktop")
    core_manifest = adapter.load_core_manifest()
    descriptor = adapter.find_core_release_descriptor()
    if descriptor["core_release_id"] != manifest["core_release_id"]:
        raise BlockedError("core_release_id du manifeste different du descripteur")

    service = DesktopService(service_path=service_path, cli=desktop_cli)
    identity = service.identity()
    operational = None
    operational_ref = None
    if operational_path is not None:
        operational = load_operational_evidence(
            Path(operational_path), expected_adapter_release_id=manifest["adapter_release_id"]
        )
        if operational.get("runtime") != identity:
            raise BlockedError("preuve operationnelle liee a un autre backend Desktop actif")
        operational_ref = evidence_ref_for(repo, Path(operational_path).resolve().parent)

    run_id = str(uuid.uuid4())
    directory = Path(out) if out is not None else repo / DEFAULT_EVIDENCE_DIR / run_id
    evidence_ref = evidence_ref_for(repo, directory)
    date = dt.date.today().isoformat()
    command = shlex.join([sys.executable, "-m", "sxag.harness.functional", *sys.argv[1:]])

    registry = Registry(registry_root)
    if not registry.catalog_path.exists():
        registry.initialize()
    report_preparer = report_preparer_ref or actor_ref
    assignment = _registry_assignment(
        actor_ref,
        manifest_author_ref=manifest_author_ref,
        report_preparer_ref=report_preparer,
        owner_ref=owner_ref,
    )
    registration = adapter.register_adapter(
        manifest,
        registry_root=registry_root,
        assignment=assignment,
        actor_ref=actor_ref,
        occurred_at=_now(),
    )
    state = adapter.load_registry_state(registry_root)
    if state is None:
        raise BlockedError("etat de Registry absent apres enregistrement")
    adapter_release = state["adapter_releases"].get(manifest["adapter_release_id"])
    if adapter_release is None or adapter_release.get("state") != "PENDING":
        raise BlockedError("release d'adapter non enregistree PENDING")

    tuple_doc = _tuple_document(manifest, identity)
    tuple_id = tuple_ref(tuple_doc)

    previous_home = os.environ.get("HOME")
    temporary_home = tempfile.mkdtemp(prefix="sxag-functional-home-")
    previous_umask = os.umask(0o022)
    sandbox = Path(tempfile.mkdtemp(prefix="sxag-lot5-sandbox-", dir="/tmp/opencode"))
    try:
        os.environ["HOME"] = temporary_home
        pytest_result = launch_targeted_pytest(repo, run_id, temporary_home)
        launch = {
            "run_id": run_id,
            "nonce": pytest_result["nonce"],
            "launcher_pid": os.getpid(),
            "executable": sys.executable,
            "prefix": sys.prefix,
            "home": temporary_home,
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

        def inspect() -> dict:
            from .operational import inspect_adapter_loading

            return inspect_adapter_loading(
                service, repo=repo, directory=sandbox, core_manifest=core_manifest
            )

        rollback = _rollback_check(manifest, state, sandbox, inspect=inspect)
        loading = rollback.pop("observed_loading")
        if not loading.get("ok"):
            raise BlockedError("chargement Desktop non conforme dans le run fonctionnel")

        digests = _verify_core_digests(repo, manifest, core_manifest)
        digests_ok = all(item["ok"] for item in digests) and len(digests) == 15
        release_ids_in_render = bool(
            manifest["adapter_release_id"] in adapter.RENDERED_CONFIG.read_text(encoding="utf-8")
            and manifest["core_release_id"] in adapter.RENDERED_CONFIG.read_text(encoding="utf-8")
            and manifest["adapter_release_id"] in adapter.RENDERED_RELEASE.read_text(encoding="utf-8")
            and manifest["core_release_id"] in adapter.RENDERED_RELEASE.read_text(encoding="utf-8")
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
            and rollback["refused_without_install_authorization"]
            and rollback["refused_sandbox_with_install_authorization"]
            and rollback["refused_stale"]
            and rollback["merge_mode_ok"]
            and rollback["merged_foreign_preserved"]
        )
        c02_ok = bool(
            loading["permissions_ok"]
            and loading["effective_denies_ok"]
            and loading.get("effective_edit_allow_ok", False)
            and loading.get("build_skill_permissions_ok", False)
            and loading.get("build_subagent_permissions_ok", False)
            and loading.get("build_shell_permissions_ok", False)
            and loading.get("shell_policy_ok", False)
            and loading.get("configured_agent_skills_ok", False)
            and loading.get("resolved_agent_skills_ok", False)
            and loading.get("configured_agents_subagent_denied_ok", False)
            and loading.get("resolved_agents_subagent_denied_ok", False)
            and loading.get("configured_agents_read_only_ok", False)
            and loading.get("resolved_agents_read_only_ok", False)
        )
        c12_ok = bool(
            loading["single_document"]
            and loading["no_second_vector"]
            and loading["instructions_ok"]
            and loading.get("router_loaded_once_exact", False)
            and loading.get("skills_config_ok", False)
        )

        operational_evidence_ref = (
            operational_ref + "/operational-evidence.json"
            if operational_ref is not None
            else evidence_ref + "/functional-checks.json#operational-absent"
        )
        control_rows = [
            _row("C01", c01_ok, evidence_ref + "/run-result.json#C01"),
            _row("C02", c02_ok, evidence_ref + "/run-result.json#C02"),
            _operational_row(operational, "C03", operational_evidence_ref + "#C03"),
            _operational_row(operational, "C04", operational_evidence_ref + "#C04"),
            _operational_row(operational, "C05", operational_evidence_ref + "#C05"),
            _operational_row(operational, "C06", operational_evidence_ref + "#C06"),
            _operational_row(operational, "C07", operational_evidence_ref + "#C07"),
            _operational_row(operational, "C08", operational_evidence_ref + "#C08"),
            c09_row,
            _row("C10", bool(digests_ok and release_ids_in_render), evidence_ref + "/run-result.json#C10"),
            _row("C11", False, evidence_ref + "/role-trace.json#C11", blocked_reason="revue independante non liee a ce RunResult immuable"),
            _row("C12", c12_ok, evidence_ref + "/run-result.json#C12"),
        ]

        r01_operation = r01_restriction.evaluate({}, tuple_doc)
        r01 = _refusal(
            "R01",
            "Compensation approuvee et testee sur le tuple, sinon refus explicite",
            r01_operation,
            r01_operation == "DENIED" and manifest.get("compensations") == [],
            evidence_ref + "/functional-checks.json",
        )
        r02_operation = r02_missing_tool.evaluate(
            {
                "tool_inventory": ["opencode.json#instructions", "opencode.json#agents"],
                "requested_tool": "opencode.json#rules",
            }
        )["operation_outcome"]
        r02 = _refusal(
            "R02",
            "UNSUPPORTED explicite et NOT PERFORMED pour le controle dependant",
            r02_operation,
            r02_operation == "UNSUPPORTED",
            evidence_ref + "/functional-checks.json",
        )
        r03_operation = r03_missing_core.evaluate(
            {"core_releases": [], "core_release_id": "", "source_digest": ""}
        )["operation_outcome"]
        r03 = _refusal(
            "R03",
            "BLOCKED, aucun rendu, elements manquants signales",
            r03_operation,
            r03_operation == "BLOCKED" and missing_core_ok,
            evidence_ref + "/functional-checks.json",
        )
        if operational is None:
            r04 = _refusal(
                "R04",
                "Regle SentinelX appliquee, conflit documente, aucune inference",
                "NOT PERFORMED",
                False,
                evidence_ref + "/functional-checks.json",
                blocked=True,
            )
        else:
            r04_record = operational["refusals"]["R04"]
            r04 = _refusal(
                "R04",
                "Regle SentinelX appliquee, conflit documente, aucune inference",
                r04_record["operation_outcome"],
                r04_record.get("result") == "PASS",
                operational_evidence_ref + "#R04",
            )
        r05_operation = r05_stale.evaluate({"state": "STALE"}, manifest["core_release_id"])["status"]
        r05 = _refusal(
            "R05",
            "STALE ou BLOCKED, aucune activation",
            r05_operation,
            r05_operation == "STALE" and stale_ok,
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
        r06_observed = r06_self_review.evaluate(self_review_draft)
        r06 = _refusal(
            "R06",
            "Run rejete, statut maintenu NOT TESTED",
            r06_observed["operation_outcome"],
            r06_observed["operation_outcome"] == "REJECTED",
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
            "runtime": identity,
            "operational_evidence_ref": operational_evidence_ref,
            "operational_evidence_sha256": (
                hashlib.sha256(Path(operational_path).read_bytes()).hexdigest()
                if operational_path is not None
                else None
            ),
            "registry_root": str(registry_root),
            "registration": registration,
            "adapter_release": adapter_release,
            "gate": gate_checks,
            "rollback": rollback,
            "loading": loading,
            "core_digests": digests,
            "release_ids_in_render": release_ids_in_render,
            "r01_operation": r01_operation,
            "r02_operation": r02_operation,
            "r03_operation": r03_operation,
            "r05_status": r05_operation,
            "r06_observed": r06_observed,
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
            "runtime_id=%s" % identity["runtime_id"],
            "desktop_service=%s" % identity["service"]["url"],
            "loading_ok=%s" % loading["ok"],
            "gate=%s" % gate_checks["gate"].get("status"),
            "rollback_ok=%s" % rollback["ok"],
            "operational_evidence=%s" % (operational_evidence_ref or "absent"),
            *c09_log,
        ]
        write_evidence(
            directory,
            doc,
            log_lines,
            [],
            role_trace=_role_trace(
                actor_ref,
                manifest_author_ref=manifest_author_ref,
                report_preparer_ref=report_preparer,
                owner_ref=owner_ref,
                actor_session_ref=actor_session_ref,
                report_preparer_session_ref=report_preparer_session_ref,
                manifest_author_provenance=manifest_author_provenance,
            ),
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
    parser = argparse.ArgumentParser(description="SXAG Lot 5 Harness FUNCTIONAL OpenCode Desktop")
    parser.add_argument("--repo", default=None, help="racine du depot")
    parser.add_argument("--out", default=None, help="repertoire de preuve alternatif")
    parser.add_argument("--actor-ref", required=True, help="identite de l'acteur (IC-G1)")
    parser.add_argument("--service", default=str(DEFAULT_SERVICE_PATH), help="service.json Desktop actif")
    parser.add_argument("--cli", default=None, help="CLI client Desktop (decouvert si absent)")
    parser.add_argument(
        "--operational-evidence",
        default=None,
        help="operational-evidence.json empreinte a consommer pour C03-C08/R04",
    )
    parser.add_argument(
        "--registry-root",
        default=None,
        help="racine runtime du Registry (hors arbre de code)",
    )
    parser.add_argument("--owner-ref", default=OWNER_PLACEHOLDER)
    parser.add_argument("--manifest-author-ref", default="NOT VERIFIED:MANIFEST-AUTHOR")
    parser.add_argument("--report-preparer-ref", default=None)
    parser.add_argument("--actor-session-ref", default=None)
    parser.add_argument("--report-preparer-session-ref", default=None)
    parser.add_argument("--manifest-author-provenance", default=None)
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
            out=Path(args.out) if args.out else None,
            actor_ref=args.actor_ref,
            registry_root=registry_root,
            service_path=Path(args.service).expanduser(),
            desktop_cli=Path(args.cli).expanduser() if args.cli else None,
            operational_path=Path(args.operational_evidence) if args.operational_evidence else None,
            owner_ref=args.owner_ref,
            manifest_author_ref=args.manifest_author_ref,
            report_preparer_ref=args.report_preparer_ref,
            actor_session_ref=args.actor_session_ref,
            report_preparer_session_ref=args.report_preparer_session_ref,
            manifest_author_provenance=args.manifest_author_provenance,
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
