#!/usr/bin/env python3
"""sxag/harness/native_skills.py — preuve reelle des skills natifs OpenCode Desktop.

Le harnais cree un projet isole dans ``/tmp/opencode`` contenant le seul
vecteur ``opencode.json`` derive et un lien symbolique ``sxag`` vers les
sources Core. Il verifie sur le backend du service OpenCode Desktop actif
(runtime stable ``opencode-desktop``, versions observees enregistrees) :

- la decouverte native des trois skills via ``/api/skill`` et l'egalite exacte
  du corps retourne avec le ``SKILL.md`` Core apres frontmatter ;
- le chargement explicite des trois IDs par l'API native de session et par
  l'outil ``skill`` ;
- le refus d'un skill hors des trois IDs autorises ;
- l'absence d'injection automatique avant demande ;
- les permissions resolues globales, de ``build`` et des quatre agents SXAG.

Le mot de passe du service n'est jamais inclus dans les preuves. Le sandbox
est supprime a la fin. Aucune source Core n'est modifiee.
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.parse
import uuid
from pathlib import Path

from ..registry import BlockedError
from ..tools import opencode_adapter as adapter
from .desktop import (
    RUNTIME_ID,
    DEFAULT_MODEL,
    DEFAULT_SERVICE_PATH,
    DesktopService,
    load_project,
)
from .operational import (
    agent_read_only_permissions_ok,
    expected_agents,
    expected_skill_permissions,
    inspect_adapter_loading,
    shell_permissions_ordered,
    skill_permissions_ordered,
)

EVIDENCE_RELATIVE = "sxag/evidence/lot-5/opencode-desktop/native-skills"
SKILL_IDS = adapter.SKILL_IDS


def _now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat()


def _sha256_text(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def extract_skill_body(raw: str) -> str:
    """Extrait le corps exact tel que le backend le retourne apres frontmatter."""
    if not isinstance(raw, str) or not raw.startswith("---"):
        raise BlockedError("SKILL.md sans frontmatter YAML initial")
    parts = raw.split("---", 2)
    if len(parts) != 3 or not parts[2].startswith("\n"):
        raise BlockedError("SKILL.md au frontmatter mal delimite")
    return parts[2][1:]


def wait_for_skill_ids(
    service: DesktopService,
    directory: Path,
    required_ids: list[str] | tuple[str, ...],
    *,
    timeout: int = 30,
) -> tuple[list[dict], int]:
    """Attend la decouverte asynchrone des IDs requis par ``/api/skill``."""
    query = urllib.parse.urlencode({"location[directory]": str(directory)})
    deadline = time.monotonic() + timeout
    attempts = 0
    last_ids: list[str] = []
    while time.monotonic() < deadline:
        attempts += 1
        response = service.request("GET", "/api/skill?" + query)
        data = [item for item in response.get("data", []) if isinstance(item, dict)]
        last_ids = [str(item.get("id")) for item in data]
        if set(required_ids).issubset(set(last_ids)):
            return data, attempts
        time.sleep(0.5)
    raise BlockedError(
        "skills natifs non decouverts apres %ss: requis=%r observes=%r"
        % (timeout, list(required_ids), last_ids)
    )


def wait_for_other_skill(
    service: DesktopService,
    directory: Path,
    *,
    timeout: int = 30,
) -> tuple[str, list[dict]]:
    """Trouve un skill natif hors SXAG pour prouver le refus de permission."""
    query = urllib.parse.urlencode({"location[directory]": str(directory)})
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        response = service.request("GET", "/api/skill?" + query)
        data = [item for item in response.get("data", []) if isinstance(item, dict)]
        for preferred in ("browser", "opencode", "report"):
            if any(item.get("id") == preferred for item in data):
                return preferred, data
        others = [item for item in data if item.get("id") not in SKILL_IDS]
        if others:
            return str(others[0].get("id")), data
        time.sleep(0.5)
    raise BlockedError("aucun skill natif hors SXAG decouvert pour tester le refus")


def _create_session(
    service: DesktopService,
    directory: Path,
    *,
    title: str,
    agent: str = "build",
) -> str:
    created = service.request(
        "POST",
        "/api/session",
        {
            "title": title,
            "agent": agent,
            "model": DEFAULT_MODEL,
            "location": {"directory": str(directory)},
        },
    )
    session_id = (created.get("data") or {}).get("id")
    if not isinstance(session_id, str) or not session_id:
        raise BlockedError("session Desktop sans identifiant")
    return session_id


def _messages(service: DesktopService, session_id: str) -> list[dict]:
    response = service.request(
        "GET", "/api/session/%s/message?order=asc&limit=100" % session_id
    )
    return [item for item in response.get("data", []) if isinstance(item, dict)]


def _run_prompt(
    service: DesktopService,
    session_id: str,
    prompt: str,
    *,
    timeout: int = 180,
) -> str:
    service.request(
        "POST", "/api/session/%s/prompt" % session_id, {"text": prompt}
    )
    deadline = time.monotonic() + timeout
    outcome = None
    while time.monotonic() < deadline:
        current = service.request("GET", "/api/session/%s" % session_id)
        outcome = (current.get("data") or {}).get("outcome")
        if outcome in ("succeeded", "failed"):
            break
        time.sleep(2)
    if outcome not in ("succeeded", "failed"):
        raise BlockedError("session Desktop %s sans outcome terminal" % session_id)
    if outcome != "succeeded":
        raise BlockedError("session Desktop %s terminee en etat %s" % (session_id, outcome))
    return outcome


def _skill_tool_parts(messages: list[dict]) -> list[dict]:
    parts = []
    for message in messages:
        if message.get("type") != "assistant":
            continue
        for part in message.get("content") or []:
            if isinstance(part, dict) and part.get("type") == "tool" and part.get("name") == "skill":
                parts.append(part)
    return parts


def _tool_content_text(part: dict) -> str:
    state = part.get("state") or {}
    content = state.get("content")
    if not isinstance(content, list):
        return ""
    texts = [
        str(item.get("text", ""))
        for item in content
        if isinstance(item, dict) and item.get("type") == "text"
    ]
    return "\n".join(texts)


def _assistant_text(messages: list[dict]) -> str:
    chunks = []
    for message in messages:
        if message.get("type") != "assistant":
            continue
        for part in message.get("content") or []:
            if isinstance(part, dict) and part.get("type") == "text":
                chunks.append(str(part.get("text", "")))
    return "\n".join(chunks)


def _run_tool_prompt(
    service: DesktopService,
    directory: Path,
    skill_id: str,
    expected_body: str,
    *,
    denied: bool = False,
) -> dict:
    if denied:
        prompt = (
            "Utilise explicitement l'outil skill avec l'identifiant %s. "
            "Si l'outil refuse, rapporte le refus reel sans inventer et sans "
            "reutiliser un contenu d'un autre skill." % skill_id
        )
    else:
        prompt = (
            "Utilise explicitement l'outil skill avec l'identifiant %s, puis "
            "reponds uniquement OK. Ne lis aucun fichier et n'invente aucun contenu."
            % skill_id
        )
    last = None
    for attempt in range(1, 3):
        session_id = _create_session(
            service,
            directory,
            title="SXAG native skill %s %s" % ("denied" if denied else "tool", skill_id),
        )
        outcome = _run_prompt(service, session_id, prompt)
        messages = _messages(service, session_id)
        parts = _skill_tool_parts(messages)
        if parts:
            part = parts[0]
            state = part.get("state") or {}
            text = _tool_content_text(part)
            metadata = state.get("metadata") if isinstance(state.get("metadata"), dict) else {}
            metadata_directory = str(metadata.get("directory", ""))
            entry = {
                "session_id": session_id,
                "attempts": attempt,
                "outcome": outcome,
                "prompt": prompt,
                "tool_call_count": len(parts),
                "tool_name": "skill",
                "status": state.get("status"),
                "input": state.get("input"),
                "error": state.get("error"),
                "tool_content_length": len(text),
                "tool_content_sha256": _sha256_text(text) if text else None,
                "state_metadata": {
                    "name": metadata.get("name"),
                    "directory": metadata_directory,
                    "directory_suffix": (
                        metadata_directory.split("/sxag/core/skills/", 1)[1]
                        if "/sxag/core/skills/" in metadata_directory
                        else None
                    ),
                    "truncated": metadata.get("truncated"),
                },
                "assistant_text_excerpt": _assistant_text(messages)[:600],
            }
            if denied:
                entry["permission_rejected"] = bool(
                    isinstance(state.get("error"), dict)
                    and state["error"].get("type") == "permission.rejected"
                )
                entry["content_empty"] = text == ""
                last = entry
                break
            prefix = '<skill_content name="%s">\n# Skill: %s\n' % (skill_id, skill_id)
            entry["wrapper_prefix_matches"] = text.startswith(prefix)
            entry["core_body_present_unmodified"] = bool(
                expected_body and expected_body in text
            )
            entry["core_body_offset"] = text.find(expected_body) if expected_body else -1
            entry["directory_matches_core_skill"] = entry["state_metadata"][
                "directory_suffix"
            ] == skill_id
            last = entry
            break
        last = {
            "session_id": session_id,
            "attempts": attempt,
            "outcome": outcome,
            "prompt": prompt,
            "tool_call_count": 0,
            "tool_name": "skill",
            "missing_tool_call": True,
            "assistant_text_excerpt": _assistant_text(messages)[:600],
        }
    return last or {}


def collect_native_skills_evidence(
    *,
    repo: Path,
    out: Path | None,
    actor_ref: str,
    service_path: Path = DEFAULT_SERVICE_PATH,
    cli: Path | None = None,
    timeout: int = 180,
) -> dict:
    repo = Path(repo).resolve()
    manifest = adapter.load_manifest()
    adapter.validate_manifest(manifest)
    if manifest["runtime_id"] != RUNTIME_ID:
        raise BlockedError("manifeste non aligne sur opencode-desktop")
    core_manifest = adapter.load_core_manifest()
    service = DesktopService(service_path=service_path, cli=cli)
    identity = service.identity()
    rendered_document = json.loads(adapter.RENDERED_CONFIG.read_text(encoding="utf-8"))
    sandbox = Path(
        tempfile.mkdtemp(prefix="sxag-native-skills-", dir="/tmp/opencode")
    )
    run_id = str(uuid.uuid4())
    directory = Path(out) if out is not None else repo / EVIDENCE_RELATIVE
    try:
        os.symlink(repo / "sxag", sandbox / "sxag", target_is_directory=True)
        shutil.copyfile(adapter.RENDERED_CONFIG, sandbox / "opencode.json")
        document = None
        try:
            discovered, discovery_attempts = wait_for_skill_ids(
                service, sandbox, SKILL_IDS, timeout=30
            )
            denied_skill_id, discovered_latest = wait_for_other_skill(
                service, sandbox
            )
            loading = inspect_adapter_loading(
                service, repo=repo, directory=sandbox, core_manifest=core_manifest
            )
            if not loading.get("ok"):
                raise BlockedError("chargement du projet isole non conforme")

            core = {}
            for skill_id in SKILL_IDS:
                path = repo / "sxag/core/skills" / skill_id / "SKILL.md"
                raw = path.read_text(encoding="utf-8")
                body = extract_skill_body(raw)
                core[skill_id] = {
                    "path": path,
                    "raw": raw,
                    "body": body,
                    "file_sha256": _sha256_file(path),
                    "body_sha256": _sha256_text(body),
                    "body_length": len(body),
                    "body_first_line": body.strip().splitlines()[0],
                }

            by_id: dict[str, list[dict]] = {}
            for item in discovered_latest:
                by_id.setdefault(str(item.get("id")), []).append(item)
            discovery_skills = {}
            for skill_id in SKILL_IDS:
                items = by_id.get(skill_id, [])
                if len(items) != 1:
                    raise BlockedError("skill %s decouvert %s fois" % (skill_id, len(items)))
                item = items[0]
                content = item.get("content")
                expected_body = core[skill_id]["body"]
                core_path = core[skill_id]["path"]
                discovery_skills[skill_id] = {
                    "returned_once": True,
                    "name": item.get("name"),
                    "description": item.get("description"),
                    "path": item.get("path"),
                    "path_resolves_to_core_file": bool(
                        item.get("path")
                        and os.path.realpath(str(item.get("path")))
                        == os.path.realpath(str(core_path))
                    ),
                    "returned_content_length": len(content) if isinstance(content, str) else None,
                    "returned_content_sha256": (
                        _sha256_text(content) if isinstance(content, str) else None
                    ),
                    "core_file_sha256": core[skill_id]["file_sha256"],
                    "core_body_length": core[skill_id]["body_length"],
                    "core_body_sha256": core[skill_id]["body_sha256"],
                    "content_matches_core_body": content == expected_body,
                }
            discovery = {
                "endpoint": "GET /api/skill?location%5Bdirectory%5D=<sandbox>",
                "discovery_attempts": discovery_attempts,
                "returned_ids": [str(item.get("id")) for item in discovered_latest],
                "other_ids": [
                    str(item.get("id"))
                    for item in discovered_latest
                    if item.get("id") not in SKILL_IDS
                ],
                "sxag_skills": discovery_skills,
                "all_three_discovered_once_and_exact": all(
                    item["returned_once"] and item["content_matches_core_body"]
                    for item in discovery_skills.values()
                ),
            }

            # 1) Chargement explicite par l'API native de session.
            api_session = _create_session(
                service, sandbox, title="SXAG native skills explicit API"
            )
            api_initial = _messages(service, api_session)
            api_results = {}
            for skill_id in SKILL_IDS:
                before = len(_messages(service, api_session))
                response = service.request(
                    "POST",
                    "/api/experimental/session/%s/skill" % api_session,
                    {"id": skill_id, "resume": False},
                )
                messages_after = _messages(service, api_session)
                loaded = [
                    message
                    for message in messages_after
                    if message.get("type") == "skill" and message.get("skill") == skill_id
                ]
                if not loaded:
                    raise BlockedError("skill %s absent des messages natifs" % skill_id)
                message = loaded[-1]
                text = str(message.get("text", ""))
                api_results[skill_id] = {
                    "load_response": response,
                    "message_id": message.get("id"),
                    "message_type": message.get("type"),
                    "message_skill_field": message.get("skill"),
                    "message_name_field": message.get("name"),
                    "text_length": len(text),
                    "text_sha256": _sha256_text(text),
                    "core_body_length": core[skill_id]["body_length"],
                    "core_body_sha256": core[skill_id]["body_sha256"],
                    "matches_core_body": text == core[skill_id]["body"],
                    "new_messages_added": len(messages_after) - before,
                }
            api_loading = {
                "session_id": api_session,
                "endpoint": "POST /api/experimental/session/<id>/skill",
                "request_template": {"id": "<skill-id>", "resume": False},
                "initial_messages_count": len(api_initial),
                "initial_skill_messages": sum(
                    1 for item in api_initial if item.get("type") == "skill"
                ),
                "results": api_results,
                "all_three_loaded_exactly": all(
                    item["message_type"] == "skill"
                    and item["message_skill_field"] == skill_id
                    and item["message_name_field"] == skill_id
                    and item["matches_core_body"]
                    for skill_id, item in api_results.items()
                ),
            }

            # 2) Chargement explicite par l'outil natif skill (3 IDs).
            tool_loading = {}
            for skill_id in SKILL_IDS:
                result = _run_tool_prompt(
                    service,
                    sandbox,
                    skill_id,
                    core[skill_id]["body"],
                )
                tool_loading[skill_id] = result
                if not (
                    result.get("status") == "completed"
                    and result.get("input") == {"id": skill_id}
                    and result.get("wrapper_prefix_matches")
                    and result.get("core_body_present_unmodified")
                    and result.get("state_metadata", {}).get("truncated") is False
                    and result.get("directory_matches_core_skill")
                ):
                    raise BlockedError(
                        "chargement par l'outil skill non conforme pour %s: %r"
                        % (skill_id, result)
                    )

            # 3) Refus d'un skill hors des trois IDs autorises.
            denied_result = _run_tool_prompt(
                service,
                sandbox,
                denied_skill_id,
                "",
                denied=True,
            )
            if not denied_result.get("permission_rejected"):
                raise BlockedError(
                    "skill hors SXAG non refuse par permission: %r" % denied_result
                )
            denied_result["skill_id"] = denied_skill_id
            denied_result["discovered"] = True
            permission_enforcement = {
                "allowed_tool_ids_proven": list(SKILL_IDS),
                "denied_other_skill": denied_result,
                "all_ok": bool(denied_result.get("permission_rejected")),
            }

            # 4) Absence d'injection automatique avant demande explicite.
            pristine_session = _create_session(
                service, sandbox, title="SXAG native skills no auto injection"
            )
            pristine_initial = _messages(service, pristine_session)
            plain_prompt = (
                "Reponds uniquement par OK. N'utilise aucun outil et ne charge aucun skill."
            )
            plain_outcome = _run_prompt(
                service, pristine_session, plain_prompt, timeout=timeout
            )
            plain_messages = _messages(service, pristine_session)
            serialized = json.dumps(plain_messages, ensure_ascii=False)
            markers = {
                skill_id: core[skill_id]["body_first_line"]
                for skill_id in SKILL_IDS
            }
            skill_messages = sum(
                1 for item in plain_messages if item.get("type") == "skill"
            )
            skill_tool_calls = len(_skill_tool_parts(plain_messages))
            content_blocks = "<skill_content" in serialized
            markers_present = {
                skill_id: marker in serialized for skill_id, marker in markers.items()
            }
            absence = {
                "session_id": pristine_session,
                "initial_messages_count": len(pristine_initial),
                "initial_skill_messages": sum(
                    1 for item in pristine_initial if item.get("type") == "skill"
                ),
                "plain_prompt": plain_prompt,
                "outcome": plain_outcome,
                "message_types": [item.get("type") for item in plain_messages],
                "skill_messages": skill_messages,
                "skill_tool_calls": skill_tool_calls,
                "skill_content_blocks_in_messages": content_blocks,
                "core_body_markers_present": markers_present,
                "verified": bool(
                    not pristine_initial
                    and skill_messages == 0
                    and skill_tool_calls == 0
                    and not content_blocks
                    and not any(markers_present.values())
                ),
                "scope_limit": (
                    "Le prompt systeme interne du provider n'est pas expose par l'API ; "
                    "l'absence d'injection automatique est etablie par la configuration "
                    "(skills hors instructions[]) et l'absence de tout contenu skill "
                    "dans les messages de session avant demande explicite."
                ),
            }

            # 5) Permissions resolues (global, build, quatre agents SXAG).
            expected_agent_texts = expected_agents(repo, core_manifest)
            loaded_project = load_project(
                service, sandbox, set(expected_agent_texts)
            )
            configured_agents = loaded_project.get("configured_agents") or {}
            resolved_agents = loaded_project.get("resolved_agents") or {}

            def summarize_permissions(rules: object) -> dict:
                rules_list = rules if isinstance(rules, list) else []
                skill_rules = [
                    rule
                    for rule in rules_list
                    if isinstance(rule, dict) and rule.get("action") == "skill"
                ]
                restriction_actions = (
                    "shell",
                    "webfetch",
                    "websearch",
                    "subagent",
                    "external_directory",
                )
                return {
                    "permissions_count": len(rules_list),
                    "permissions_sha256": _sha256_text(
                        json.dumps(rules_list, sort_keys=True, ensure_ascii=True)
                    ),
                    "skill_rules": skill_rules,
                    "skill_permissions_ordered": skill_permissions_ordered(rules_list),
                    "shell_permissions_ordered": shell_permissions_ordered(rules_list),
                    "edit_workspace_allowed": (
                        {"action": "edit", "resource": "*", "effect": "allow"}
                        in rules_list
                    ),
                    "edit_denied": (
                        {"action": "edit", "resource": "*", "effect": "deny"}
                        in rules_list
                    ),
                    "restrictions": {
                        action: {"action": action, "resource": "*", "effect": "deny"}
                        in rules_list
                        for action in restriction_actions
                    },
                    "agent_read_only_ok": agent_read_only_permissions_ok(rules_list),
                    "env_read_denied": (
                        {"action": "read", "resource": "*.env", "effect": "deny"}
                        in rules_list
                        and {
                            "action": "read",
                            "resource": "*.env.*",
                            "effect": "deny",
                        }
                        in rules_list
                    ),
                }

            global_summary = summarize_permissions(loaded_project.get("permissions"))
            build_summary = summarize_permissions(
                (resolved_agents.get("build") or {}).get("permissions")
            )
            agent_summary = {}
            for name in sorted(expected_agent_texts):
                configured_permissions = (
                    configured_agents.get(name) or {}
                ).get("permissions")
                resolved_permissions = (resolved_agents.get(name) or {}).get(
                    "permissions"
                )
                agent_summary[name] = {
                    "mode": (resolved_agents.get(name) or {}).get("mode"),
                    "configured": summarize_permissions(configured_permissions),
                    "resolved": summarize_permissions(resolved_permissions),
                }
            def _surface_summary_ok(summary: dict) -> bool:
                return bool(
                    summary["restrictions"]["webfetch"]
                    and summary["restrictions"]["websearch"]
                    and summary["restrictions"]["subagent"]
                    and summary["restrictions"]["external_directory"]
                    and summary["edit_workspace_allowed"]
                    and summary["shell_permissions_ordered"]
                    and summary["env_read_denied"]
                )

            all_restrictions_ok = bool(
                _surface_summary_ok(global_summary)
                and _surface_summary_ok(build_summary)
                and all(
                    item["configured"]["agent_read_only_ok"]
                    and item["resolved"]["agent_read_only_ok"]
                    and item["configured"]["restrictions"]["shell"]
                    and item["resolved"]["restrictions"]["shell"]
                    and item["configured"]["restrictions"]["subagent"]
                    and item["resolved"]["restrictions"]["subagent"]
                    and item["configured"]["env_read_denied"]
                    and item["resolved"]["env_read_denied"]
                    for item in agent_summary.values()
                )
            )
            permissions_resolution = {
                "expected_skill_rules": expected_skill_permissions(),
                "global": global_summary,
                "build": build_summary,
                "agents": agent_summary,
                "all_skill_permissions_ordered": bool(
                    global_summary["skill_permissions_ordered"]
                    and build_summary["skill_permissions_ordered"]
                    and all(
                        item["configured"]["skill_permissions_ordered"]
                        and item["resolved"]["skill_permissions_ordered"]
                        for item in agent_summary.values()
                    )
                ),
                "all_restrictions_preserved": all_restrictions_ok,
                "restriction_scope": (
                    "Les permissions globales autorisent l'edition workspace et le shell "
                    "de l'agent principal (shell * allow, garde-fous ask puis deny sudo, "
                    "last-match-wins), tout en refusant webfetch/websearch/"
                    "external_directory et .env. Les quatre agents redefinissent "
                    "explicitement en fin de liste les refus edit/shell * (deny final)/"
                    "reseau/external_directory/subagent */.env : ils restent en lecture seule."
                ),
                "all_agents_subagent": all(
                    item["mode"] == "subagent"
                    for item in agent_summary.values()
                ),
            }

            document = {
                "evidence_kind": "sxag_native_skills_evidence",
                "schema_version": "1",
                "run_id": run_id,
                "created_at": _now(),
                "date": dt.date.today().isoformat(),
                "actor_ref": actor_ref,
                "repo_head": subprocess.run(
                    ["git", "rev-parse", "HEAD"],
                    cwd=repo,
                    check=True,
                    capture_output=True,
                    text=True,
                ).stdout.strip(),
                "adapter_release_id": manifest["adapter_release_id"],
                "core_release_id": manifest["core_release_id"],
                "manifest_lifecycle": manifest["lifecycle"],
                "activation_authorization_ref": manifest[
                    "activation_authorization_ref"
                ],
                "runtime": identity,
                "isolation": {
                    "sandbox_prefix": "/tmp/opencode/sxag-native-skills-",
                    "symlink": "sxag -> <repo>/sxag (lecture des sources Core sans copie)",
                    "config_source": "sxag/adapters/opencode/rendered/opencode.json.derived",
                    "config_sha256": _sha256_file(adapter.RENDERED_CONFIG),
                    "opencode_skills_directory_present": (
                        sandbox / ".opencode/skills"
                    ).exists(),
                    "opencode_agents_directory_present": (
                        sandbox / ".opencode/agents"
                    ).exists(),
                    "config_copied_to_project_root": (
                        sandbox / "opencode.json"
                    ).is_file(),
                    "sandbox_removed_after_run": True,
                },
                "rendered_config": {
                    "path": "sxag/adapters/opencode/rendered/opencode.json.derived",
                    "sha256": _sha256_file(adapter.RENDERED_CONFIG),
                    "skills": rendered_document.get("skills"),
                    "instruction_refs": rendered_document.get("instructions"),
                    "instruction_count": len(rendered_document.get("instructions") or []),
                    "skills_in_instructions": [
                        item
                        for item in rendered_document.get("instructions") or []
                        if "skills/" in str(item)
                    ],
                    "agents": sorted((rendered_document.get("agents") or {}).keys()),
                },
                "loading": loading,
                "discovery": discovery,
                "explicit_api_loading": api_loading,
                "tool_loading": tool_loading,
                "permission_enforcement": permission_enforcement,
                "absence_of_automatic_injection": absence,
                "permissions_resolution": permissions_resolution,
            }
            checks = {
                "three_skills_discovered_once": discovery[
                    "all_three_discovered_once_and_exact"
                ],
                "discovered_content_matches_core_body": all(
                    item["content_matches_core_body"]
                    for item in discovery_skills.values()
                ),
                "discovered_paths_resolve_to_core": all(
                    item["path_resolves_to_core_file"]
                    for item in discovery_skills.values()
                ),
                "explicit_api_loading_exact": api_loading[
                    "all_three_loaded_exactly"
                ],
                "tool_loading_all_three_exact": all(
                    item.get("status") == "completed"
                    and item.get("input") == {"id": skill_id}
                    and item.get("wrapper_prefix_matches")
                    and item.get("core_body_present_unmodified")
                    and item.get("state_metadata", {}).get("truncated") is False
                    and item.get("directory_matches_core_skill")
                    for skill_id, item in tool_loading.items()
                ),
                "other_skill_permission_rejected": bool(
                    denied_result.get("permission_rejected")
                ),
                "no_automatic_injection": absence["verified"],
                "skills_config_is_native_key": loading.get("skills_config_ok") is True,
                "instructions_exclude_skills": (
                    not rendered_document.get("skills_in_instructions")
                    and all(
                        "skills/" not in str(item)
                        for item in rendered_document.get("instructions") or []
                    )
                ),
                "permissions_ordered_and_limited": bool(
                    permissions_resolution["all_skill_permissions_ordered"]
                    and global_summary["skill_permissions_ordered"]
                    and build_summary["skill_permissions_ordered"]
                ),
                "restrictions_preserved": all_restrictions_ok,
                "all_four_agents_resolved": bool(
                    permissions_resolution["all_agents_subagent"]
                    and set(agent_summary) == set(expected_agent_texts)
                ),
                "no_second_vector": loading.get("no_second_vector") is True,
            }
            document["checks"] = checks
            document["all_checks_ok"] = all(checks.values())
            document["verification_status"] = (
                "FUNCTIONAL" if document["all_checks_ok"] else "PARTIAL"
            )
        finally:
            shutil.rmtree(sandbox, ignore_errors=True)
    finally:
        shutil.rmtree(sandbox, ignore_errors=True)

    if document is None:
        raise BlockedError("preuve des skills natifs non produite")
    directory.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(document, indent=2, sort_keys=True, ensure_ascii=True) + "\n"
    evidence_path = directory / "native-skills-evidence.json"
    evidence_path.write_text(payload, encoding="utf-8")
    manifest_doc = {
        "run_id": document["run_id"],
        "native_skills_evidence_sha256": hashlib.sha256(
            payload.encode("utf-8")
        ).hexdigest(),
        "adapter_release_id": document["adapter_release_id"],
        "runtime_id": identity["runtime_id"],
        "verification_status": document["verification_status"],
    }
    (directory / "manifest.json").write_text(
        json.dumps(manifest_doc, indent=2, sort_keys=True, ensure_ascii=True) + "\n",
        encoding="utf-8",
    )
    return {
        "document": document,
        "directory": directory,
        "evidence_path": evidence_path,
        "sha256": manifest_doc["native_skills_evidence_sha256"],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="SXAG preuve reelle des skills natifs OpenCode Desktop"
    )
    parser.add_argument("--repo", default=None)
    parser.add_argument("--out", default=None)
    parser.add_argument("--actor-ref", required=True)
    parser.add_argument("--service", default=str(DEFAULT_SERVICE_PATH))
    parser.add_argument("--cli", default=None)
    parser.add_argument("--timeout", type=int, default=180)
    args = parser.parse_args(argv)
    repo = Path(args.repo) if args.repo else Path(__file__).resolve().parents[2]
    try:
        result = collect_native_skills_evidence(
            repo=repo,
            out=Path(args.out) if args.out else None,
            actor_ref=args.actor_ref,
            service_path=Path(args.service).expanduser(),
            cli=Path(args.cli).expanduser() if args.cli else None,
            timeout=args.timeout,
        )
    except (BlockedError, OSError, subprocess.CalledProcessError) as exc:
        print("BLOCKED: %s" % exc, file=sys.stderr)
        return 1
    document = result["document"]
    print(
        json.dumps(
            {
                "run_id": document["run_id"],
                "runtime_id": document["runtime"]["runtime_id"],
                "adapter_release_id": document["adapter_release_id"],
                "verification_status": document["verification_status"],
                "all_checks_ok": document["all_checks_ok"],
                "evidence": str(result["evidence_path"]),
                "sha256": result["sha256"],
            },
            indent=2,
            sort_keys=True,
        )
    )
    return 0 if document["all_checks_ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
