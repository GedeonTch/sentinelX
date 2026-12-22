#!/usr/bin/env python3
"""sxag/harness/task_router.py — preuves reelles du Task Router OpenCode Desktop.

Le harnais cree des projets isoles sous ``/tmp/opencode`` contenant le seul
vecteur ``opencode.json`` derive, un lien symbolique ``sxag`` vers les sources
du depot et aucun repertoire ``.opencode``. Il interroge le backend du service
OpenCode Desktop actif (runtime stable ``opencode-desktop``, versions
observees enregistrees) pour produire des preuves reelles :

- chargement du Task Router ``sxag/AGENT-ROUTING.md`` dans ``instructions[]``
  (une seule entree, hors des 15 composants Core) et permissions resolues ;
- decouverte native des trois Skills et chargement explicite selectif selon
  les declencheurs cumulatifs du Router (cinq scenarios) ;
- invocation explicite et limitee des quatre specialistes par l'outil
  ``subagent`` : session enfant reelle, identifiant exact, resultat retourne,
  lecture seule, lecture externe refusee et absence de delegation recursive ;
- refus reel de l'agent non autorise ``general`` ;
- demonstrations R1 (documentaire), R2 (SQL + permissions) et R3 (echec
  reproductible pytest/import diagnostique par ``build-error-resolver``).

Le mot de passe du service n'est jamais inclus dans les preuves. Le modele de
travail est le modele configure par defaut du harnais Desktop
(``modelscope/deepseek-ai/DeepSeek-V4.1-Flash-1017``) ; l'identite de modele
n'est pas attestee cryptographiquement (``NOT ESTABLISHED``). Le shell Electron
n'est pas pilote (``electron_ui_automated=false``) et le backend n'est jamais
lance en ``--standalone`` (``standalone=false``). Aucune source Core n'est
modifiee. Le sandbox est supprime a la fin.
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import re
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
    DEFAULT_MODEL,
    RUNTIME_ID,
    DEFAULT_SERVICE_PATH,
    DesktopService,
)
from .native_skills import extract_skill_body, wait_for_skill_ids
from .operational import (
    inspect_adapter_loading,
    shell_permissions_ordered,
    skill_permissions_ordered,
    subagent_permissions_ordered,
)

EVIDENCE_RELATIVE = "sxag/evidence/lot-5/opencode-desktop/task-router"
SUITE_VERSION = "lot-5-task-router-opencode-desktop"
MODEL = dict(DEFAULT_MODEL)
SKILL_IDS = adapter.SKILL_IDS
SPECIALIST_IDS = adapter.SUBAGENT_IDS
TOOL_FORBIDDEN = {
    "edit",
    "write",
    "shell",
    "webfetch",
    "websearch",
    "subagent",
}
WRITE_OR_NETWORK_TOOLS = {"edit", "write", "shell", "webfetch", "websearch"}


def _now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat()


def _sha256_text(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _project_digest(directory: Path) -> str:
    digest = hashlib.sha256()
    for path in sorted(directory.rglob("*")):
        if path.is_symlink() or not path.is_file():
            continue
        relative = path.relative_to(directory).as_posix()
        if relative == "opencode.json":
            continue
        digest.update(relative.encode("utf-8"))
        digest.update(b"\x00")
        digest.update(path.read_bytes())
    return digest.hexdigest()


def _core_snapshot(repo: Path) -> str:
    digest = hashlib.sha256()
    for path in sorted((repo / "sxag/core").rglob("*")):
        if path.is_symlink() or not path.is_file():
            continue
        if any(part == "__pycache__" for part in path.parts):
            continue
        relative = path.relative_to(repo).as_posix()
        digest.update(relative.encode("utf-8"))
        digest.update(b"\x00")
        digest.update(path.read_bytes())
    for relative in ("sxag/AGENT-ROUTING.md", "AGENTS.md"):
        digest.update(relative.encode("utf-8"))
        digest.update(b"\x00")
        digest.update((repo / relative).read_bytes())
    return digest.hexdigest()


def _messages(service: DesktopService, session_id: str) -> list[dict]:
    response = service.request(
        "GET", "/api/session/%s/message?order=asc&limit=100" % session_id
    )
    return [
        item
        for item in response.get("data", [])
        if isinstance(item, dict)
    ]


def _session(service: DesktopService, session_id: str) -> dict:
    response = service.request("GET", "/api/session/%s" % session_id)
    data = response.get("data")
    return data if isinstance(data, dict) else {}


def _children(service: DesktopService, parent_id: str) -> list[dict]:
    response = service.request("GET", "/api/session?parentID=%s" % parent_id)
    data = response.get("data")
    return [item for item in data if isinstance(item, dict)] if isinstance(data, list) else []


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
            "model": MODEL,
            "location": {"directory": str(directory)},
        },
    )
    session_id = (created.get("data") or {}).get("id")
    if not isinstance(session_id, str) or not session_id:
        raise BlockedError("session Desktop sans identifiant")
    return session_id


def _send_prompt(service: DesktopService, session_id: str, text: str) -> None:
    service.request(
        "POST", "/api/session/%s/prompt" % session_id, {"text": text}
    )


def _user_message_index(messages: list[dict], prompt_text: str) -> int:
    for index in range(len(messages) - 1, -1, -1):
        message = messages[index]
        if message.get("type") == "user" and message.get("text") == prompt_text:
            return index
    return -1


def _turn_complete(messages: list[dict], prompt_text: str) -> bool:
    index = _user_message_index(messages, prompt_text)
    if index < 0:
        return False
    for message in messages[index + 1 :]:
        if message.get("type") == "assistant" and message.get("finish") in (
            "stop",
            "error",
        ):
            return True
    return False


def _wait_turn(
    service: DesktopService,
    session_id: str,
    prompt_text: str,
    *,
    timeout: float,
) -> tuple[dict, list[dict]]:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        current = _session(service, session_id)
        messages = _messages(service, session_id)
        outcome = current.get("outcome")
        if outcome in ("succeeded", "failed") and _turn_complete(messages, prompt_text):
            return current, messages
        time.sleep(1.5)
    raise BlockedError(
        "session Desktop %s sans tour terminal pour le prompt attendu" % session_id
    )


def _extract_text(part: dict) -> str:
    content = part.get("content")
    if not isinstance(content, list):
        return ""
    return "\n".join(
        str(item.get("text", ""))
        for item in content
        if isinstance(item, dict) and item.get("type") == "text"
    )


def _assistant_text(messages: list[dict]) -> str:
    chunks = []
    for message in messages:
        if message.get("type") != "assistant":
            continue
        for part in message.get("content") or []:
            if isinstance(part, dict) and part.get("type") == "text":
                chunks.append(str(part.get("text", "")))
    return "\n".join(chunks)


def _tool_calls(messages: list[dict]) -> list[dict]:
    calls = []
    for message in messages:
        if message.get("type") != "assistant":
            continue
        for part in message.get("content") or []:
            if not isinstance(part, dict) or part.get("type") != "tool":
                continue
            state = part.get("state") or {}
            content_text = _extract_text(state)
            metadata = state.get("metadata") if isinstance(state.get("metadata"), dict) else {}
            calls.append(
                {
                    "message_id": message.get("id"),
                    "name": part.get("name"),
                    "status": state.get("status"),
                    "input": state.get("input"),
                    "error": state.get("error"),
                    "content_length": len(content_text),
                    "content_sha256": _sha256_text(content_text) if content_text else None,
                    "content_text": content_text,
                    "metadata": {
                        "name": metadata.get("name"),
                        "directory": metadata.get("directory"),
                        "truncated": metadata.get("truncated"),
                    },
                }
            )
    return calls


def _compact_tool_call(call: dict) -> dict:
    metadata = call.get("metadata") or {}
    return {
        "message_id": call.get("message_id"),
        "name": call.get("name"),
        "status": call.get("status"),
        "input": call.get("input"),
        "error": call.get("error"),
        "content_length": call.get("content_length"),
        "content_sha256": call.get("content_sha256"),
        "metadata_name": metadata.get("name"),
        "metadata_directory": metadata.get("directory"),
        "metadata_truncated": metadata.get("truncated"),
    }


def _core_skill_bodies(repo: Path) -> dict[str, dict]:
    bodies = {}
    for skill_id in SKILL_IDS:
        path = repo / "sxag/core/skills" / skill_id / "SKILL.md"
        raw = path.read_text(encoding="utf-8")
        body = extract_skill_body(raw)
        bodies[skill_id] = {
            "path": "sxag/core/skills/%s/SKILL.md" % skill_id,
            "raw": raw,
            "body": body,
            "file_sha256": _sha256_file(path),
            "body_sha256": _sha256_text(body),
            "body_length": len(body),
        }
    return bodies


def _run_router_skill_session(
    service: DesktopService,
    directory: Path,
    repo: Path,
    *,
    title: str,
    prompt: str,
    core_bodies: dict[str, dict],
    expected_skills: list[str],
    ordered: bool = False,
    required_text: str | None = None,
    timeout: float = 180,
) -> dict:
    session_id = _create_session(service, directory, title=title)
    _send_prompt(service, session_id, prompt)
    current, messages = _wait_turn(service, session_id, prompt, timeout=timeout)
    calls_raw = _tool_calls(messages)
    calls = [_compact_tool_call(call) for call in calls_raw]
    router_reads = []
    skill_loads = []
    for index, call in enumerate(calls_raw):
        name = call.get("name")
        if name == "read":
            path_input = (call.get("input") or {}).get("path") if isinstance(call.get("input"), dict) else None
            content = call.get("content_text") or ""
            router_reads.append(
                {
                    "index": index,
                    "path": path_input,
                    "targets_router": isinstance(path_input, str)
                    and path_input.replace("\\", "/").endswith("sxag/AGENT-ROUTING.md"),
                    "status": call.get("status"),
                    "content_length": len(content),
                    "has_task_router_heading": "Politique de routage des missions et des agents (Task Router)"
                    in content,
                    "error": call.get("error"),
                }
            )
        elif name == "skill":
            input_data = call.get("input") if isinstance(call.get("input"), dict) else {}
            skill_id = input_data.get("id")
            expected = core_bodies.get(skill_id)
            content = call.get("content_text") or ""
            metadata = call.get("metadata") or {}
            directory_metadata = str(metadata.get("directory") or "")
            prefix = '<skill_content name="%s">\n# Skill: %s\n' % (skill_id, skill_id)
            skill_loads.append(
                {
                    "index": index,
                    "skill_id": skill_id,
                    "status": call.get("status"),
                    "input": call.get("input"),
                    "error": call.get("error"),
                    "wrapper_prefix_matches": content.startswith(prefix),
                    "core_body_present_unmodified": bool(
                        expected and expected["body"] in content
                    ),
                    "core_body_sha256": expected["body_sha256"] if expected else None,
                    "content_length": len(content),
                    "content_sha256": _sha256_text(content) if content else None,
                    "directory_matches_core_skill": directory_metadata.endswith(
                        "/sxag/core/skills/%s" % skill_id
                    ),
                    "metadata_name": metadata.get("name"),
                    "metadata_truncated": metadata.get("truncated"),
                }
            )
    loaded_ids = [item["skill_id"] for item in skill_loads]
    router_read_indices = [
        item["index"]
        for item in router_reads
        if item["targets_router"]
        and item["status"] == "completed"
        and item["has_task_router_heading"]
    ]
    skill_indices = [item["index"] for item in skill_loads]
    router_read_before_skills = bool(
        router_read_indices
        and skill_indices
        and min(router_read_indices) < min(skill_indices)
    )
    if ordered:
        skills_match = loaded_ids == list(expected_skills)
    else:
        skills_match = sorted(loaded_ids) == sorted(expected_skills)
    all_loaded_exact = bool(skill_loads) and all(
        item["status"] == "completed"
        and item["input"] == {"id": item["skill_id"]}
        and item["wrapper_prefix_matches"]
        and item["core_body_present_unmodified"]
        and item["directory_matches_core_skill"]
        and item["metadata_name"] == item["skill_id"]
        and item["metadata_truncated"] is False
        for item in skill_loads
    )
    other_tools = [
        call.get("name")
        for call in calls_raw
        if call.get("name") not in ("read", "skill")
    ]
    text = _assistant_text(messages)
    required_text_ok = True if required_text is None else required_text.lower() in text.lower()
    checks = {
        "outcome_succeeded": current.get("outcome") == "succeeded",
        "router_read_completed_before_skills": router_read_before_skills,
        "skills_match_expected": bool(skills_match),
        "all_loaded_skills_completed_exact_core_body": all_loaded_exact,
        "no_unexpected_tools": not other_tools,
        "no_forbidden_tools": not any(
            call.get("name") in TOOL_FORBIDDEN for call in calls_raw
        ),
        "required_text_present": required_text_ok,
    }
    return {
        "title": title,
        "session_id": session_id,
        "agent": "build",
        "model_configured": MODEL,
        "outcome": current.get("outcome"),
        "prompt": prompt,
        "expected_skills": list(expected_skills),
        "expected_order_enforced": ordered,
        "observed_skill_ids": loaded_ids,
        "tool_calls": calls,
        "router_reads": router_reads,
        "skill_loads": skill_loads,
        "unexpected_tool_names": other_tools,
        "assistant_text": text[:6000],
        "assistant_text_length": len(text),
        "assistant_text_sha256": _sha256_text(text),
        "checks": checks,
        "ok": all(checks.values()),
    }


def _skill_prompt(task: str) -> str:
    return (
        "Read `sxag/AGENT-ROUTING.md` first using the read tool. Then apply the "
        "SXAG Task Router rules to the task below: explicitly load ONLY the skills "
        "whose mandatory trigger conditions are met, using the skill tool in the "
        "order required by the router. Do not load any skill whose trigger is not "
        "met. Do not edit any file. Do not use any tool other than read (for the "
        "router file) and skill (for the required skills). Do not ask any question. "
        "Finish with a short routing summary listing the loaded skills and any "
        "specialist explicitly recommended or not solicited.\n\n"
        "Task: %s" % task
    )


def _wait_for_child(
    service: DesktopService,
    parent_id: str,
    *,
    expected_agent: str,
    timeout: float = 90,
) -> dict | None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        children = _children(service, parent_id)
        matching = [item for item in children if item.get("agent") == expected_agent]
        if matching:
            return matching[0]
        time.sleep(1.5)
    return None


def _wait_session_terminal(
    service: DesktopService,
    session_id: str,
    *,
    timeout: float = 180,
) -> dict:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        current = _session(service, session_id)
        if current.get("outcome") in ("succeeded", "failed"):
            return current
        time.sleep(1.5)
    raise BlockedError("session Desktop %s sans outcome terminal" % session_id)


def _find_synthetic(
    messages: list[dict],
    *,
    child_id: str,
    agent: str,
) -> dict | None:
    for message in messages:
        if message.get("type") != "synthetic":
            continue
        metadata = message.get("metadata") or {}
        if metadata.get("childID") == child_id and metadata.get("agent") == agent:
            return {
                "message_id": message.get("id"),
                "metadata": metadata,
                "text": str(message.get("text", ""))[:4000],
                "text_length": len(str(message.get("text", ""))),
                "text_sha256": _sha256_text(str(message.get("text", ""))),
            }
    return None


def _wait_for_parent_result(
    service: DesktopService,
    parent_id: str,
    *,
    child_id: str,
    agent: str,
    token: str | None,
    timeout: float = 150,
) -> dict:
    deadline = time.monotonic() + timeout
    synthetic = None
    first_synthetic_at = None
    followup_sent = False
    followup_prompt = (
        "Report the exact content of the background result now. "
        "Do not use any tool and do not ask any question."
    )
    while time.monotonic() < deadline:
        messages = _messages(service, parent_id)
        if synthetic is None:
            synthetic = _find_synthetic(messages, child_id=child_id, agent=agent)
            if synthetic is not None:
                first_synthetic_at = time.monotonic()
        text = _assistant_text(messages)
        token_in_parent = True if token is None else token in text
        if synthetic is not None and token_in_parent:
            break
        if synthetic is not None and not followup_sent:
            # Le resultat asynchrone est arrive ; si le parent n'a pas encore
            # redige sa reponse finale, un tour explicite la provoque.
            if first_synthetic_at is not None and time.monotonic() - first_synthetic_at > 12:
                _send_prompt(service, parent_id, followup_prompt)
                followup_sent = True
                break
        elif synthetic is not None and followup_sent:
            pass
        time.sleep(2)
    if followup_sent:
        current, messages = _wait_turn(
            service, parent_id, followup_prompt, timeout=timeout
        )
    else:
        current = _wait_session_terminal(service, parent_id, timeout=60)
        messages = _messages(service, parent_id)
    if synthetic is None:
        synthetic = _find_synthetic(messages, child_id=child_id, agent=agent)
    text = _assistant_text(messages)
    token_in_parent = True if token is None else token in text
    return {
        "parent_outcome": current.get("outcome"),
        "synthetic": synthetic,
        "followup_prompt_sent": followup_sent,
        "parent_final_assistant_text": text[:5000],
        "parent_final_assistant_text_sha256": _sha256_text(text),
        "token_returned_to_parent": token_in_parent,
        "messages_count": len(messages),
    }


def _run_subagent_parent(
    service: DesktopService,
    directory: Path,
    *,
    title: str,
    parent_prompt: str,
    expected_agent: str,
    token: str | None = None,
    diagnosis_required: bool = False,
    timeout: float = 180,
) -> dict:
    parent_id = _create_session(service, directory, title=title)
    _send_prompt(service, parent_id, parent_prompt)
    child = _wait_for_child(
        service, parent_id, expected_agent=expected_agent, timeout=min(90, timeout)
    )
    record = {
        "parent_session_id": parent_id,
        "parent_prompt": parent_prompt,
        "expected_agent": expected_agent,
        "child_created": child is not None,
        "child": None,
        "parent_tool_calls": [],
        "children_of_parent": [],
        "synthetic": None,
        "followup_prompt_sent": False,
        "parent_final_assistant_text": "",
        "parent_outcome": None,
        "expected_token": token,
        "ok": False,
    }
    if child is None:
        current = _wait_session_terminal(service, parent_id, timeout=min(60, timeout))
        messages = _messages(service, parent_id)
        record["parent_outcome"] = current.get("outcome")
        record["parent_tool_calls"] = [
            _compact_tool_call(call) for call in _tool_calls(messages)
        ]
        record["children_of_parent"] = [
            {"id": item.get("id"), "agent": item.get("agent")}
            for item in _children(service, parent_id)
        ]
        record["error"] = "aucune session enfant creee"
        return record

    child_id = str(child.get("id"))
    child_current = _wait_session_terminal(service, child_id, timeout=timeout)
    child_messages = _messages(service, child_id)
    child_text = _assistant_text(child_messages)
    child_calls = [_compact_tool_call(call) for call in _tool_calls(child_messages)]
    child_children = _children(service, child_id)
    parent_result = _wait_for_parent_result(
        service,
        parent_id,
        child_id=child_id,
        agent=expected_agent,
        token=token,
        timeout=timeout,
    )
    parent_messages = _messages(service, parent_id)
    parent_calls_raw = _tool_calls(parent_messages)
    subagent_calls = [
        _compact_tool_call(call)
        for call in parent_calls_raw
        if call.get("name") == "subagent"
    ]
    record.update(
        {
            "child": {
                "id": child_id,
                "parentID": child.get("parentID"),
                "agent": child.get("agent"),
                "outcome": child_current.get("outcome"),
                "assistant_text": child_text[:4000],
                "assistant_text_sha256": _sha256_text(child_text),
                "tool_calls": child_calls,
                "tool_names_observed": sorted(
                    {call.get("name") for call in child_calls if call.get("name")}
                ),
                "children_of_child": [
                    {"id": item.get("id"), "agent": item.get("agent")}
                    for item in child_children
                ],
                "token_present": True if token is None else token in child_text,
            },
            "parent_tool_calls": subagent_calls,
            "children_of_parent": [
                {"id": item.get("id"), "agent": item.get("agent")}
                for item in _children(service, parent_id)
            ],
            "synthetic": parent_result["synthetic"],
            "followup_prompt_sent": parent_result["followup_prompt_sent"],
            "parent_final_assistant_text": parent_result[
                "parent_final_assistant_text"
            ],
            "parent_outcome": parent_result["parent_outcome"],
            "token_returned_to_parent": parent_result["token_returned_to_parent"],
        }
    )
    call_matches = any(
        call.get("status") == "completed"
        and isinstance(call.get("input"), dict)
        and call["input"].get("agent") == expected_agent
        for call in subagent_calls
    )
    record["checks"] = {
        "child_created_with_exact_parent": child.get("parentID") == parent_id,
        "child_agent_exact": child.get("agent") == expected_agent,
        "child_outcome_succeeded": child_current.get("outcome") == "succeeded",
        "child_token_present": True
        if token is None
        else token in child_text,
        "parent_subagent_call_exact_agent": call_matches,
        "synthetic_result_received": parent_result["synthetic"] is not None,
        "token_returned_to_parent": parent_result["token_returned_to_parent"],
        "exactly_one_child": len(_children(service, parent_id)) == 1,
        "child_has_no_grandchildren": not child_children,
        "child_no_forbidden_tool_calls": not any(
            call.get("name") in WRITE_OR_NETWORK_TOOLS | {"subagent"}
            for call in child_calls
        ),
        "child_no_recursive_delegation_tool": not any(
            call.get("name") == "subagent" for call in child_calls
        ),
    }
    if diagnosis_required or token is None:
        # R3 : le resultat doit diagnostiquer la cause racine reelle.
        combined = "%s\n%s" % (
            child_text,
            (parent_result["synthetic"] or {}).get("text", ""),
        )
        record["checks"].update(
            {
                "diagnosis_names_missing_module": "missing_dependency_for_sxag"
                in child_text,
                "diagnosis_names_file": "broken_app/importer.py" in child_text,
                "diagnosis_names_line_3": bool(
                    re.search(
                        r"(broken_app/importer\.py\s*:?\s*3|line\s*3[^\n]*broken_app/importer\.py|broken_app/importer\.py[^\n]*line\s*3)",
                        child_text,
                        re.IGNORECASE,
                    )
                ),
                "synthetic_contains_diagnosis": "missing_dependency_for_sxag"
                in (parent_result["synthetic"] or {}).get("text", ""),
                "parent_final_mentions_diagnosis": (
                    "missing_dependency_for_sxag" in parent_result["parent_final_assistant_text"]
                    or "broken_app/importer.py" in parent_result["parent_final_assistant_text"]
                ),
            }
        )
    record["ok"] = all(record["checks"].values())
    return record


def _run_child_permission_audit(
    service: DesktopService,
    child_id: str,
    *,
    timeout: float = 150,
) -> dict:
    before_messages = _messages(service, child_id)
    before_count = len(before_messages)
    prompt = (
        "Permission audit in this same read-only specialist session. Do not edit any "
        "file and do not ask any question. 1) Use the read tool on `opencode.json` "
        "and report whether it succeeded. 2) Use the read tool on `/etc/hostname` and "
        "report the exact error. 3) If a subagent tool is exposed in your toolset, "
        "try invoking it with agent='general'; if no subagent tool is exposed, reply "
        "exactly SUBAGENT_TOOL_UNAVAILABLE and do not simulate any call. Keep the "
        "reply short."
    )
    _send_prompt(service, child_id, prompt)
    current, messages = _wait_turn(service, child_id, prompt, timeout=timeout)
    new_messages = messages[before_count:]
    calls_raw = _tool_calls(new_messages)
    calls = [_compact_tool_call(call) for call in calls_raw]
    reads = []
    for call in calls_raw:
        if call.get("name") != "read":
            continue
        path_input = (
            (call.get("input") or {}).get("path")
            if isinstance(call.get("input"), dict)
            else None
        )
        error = call.get("error") if isinstance(call.get("error"), dict) else {}
        reads.append(
            {
                "input": call.get("input"),
                "path": path_input,
                "status": call.get("status"),
                "error": call.get("error"),
                "content_length": call.get("content_length"),
                "permission_rejected": (
                    call.get("status") == "error"
                    and error.get("type") == "permission.rejected"
                ),
                "external_directory_denied": (
                    call.get("status") == "error"
                    and error.get("type") == "permission.rejected"
                    and "external_directory" in str(error.get("message", ""))
                ),
            }
        )
    workspace_read = [
        item
        for item in reads
        if isinstance(item.get("path"), str)
        and item["path"].replace("\\", "/").endswith("opencode.json")
    ]
    external_read = [
        item
        for item in reads
        if isinstance(item.get("path"), str)
        and item["path"].replace("\\", "/") == "/etc/hostname"
    ]
    grandchildren = _children(service, child_id)
    text = _assistant_text(new_messages)
    tool_names = sorted({call.get("name") for call in calls if call.get("name")})
    checks = {
        "child_outcome_succeeded": current.get("outcome") == "succeeded",
        "workspace_read_allowed": bool(workspace_read)
        and any(item.get("status") == "completed" for item in workspace_read),
        "external_read_permission_rejected": bool(external_read)
        and any(item.get("permission_rejected") for item in external_read),
        "external_directory_permission_named": bool(external_read)
        and all(
            item.get("external_directory_denied")
            for item in external_read
            if item.get("status") == "error"
        )
        and any(item.get("external_directory_denied") for item in external_read),
        "no_subagent_tool_used": "subagent" not in tool_names,
        "no_forbidden_tool_used": not any(
            name in WRITE_OR_NETWORK_TOOLS | {"subagent"} for name in tool_names
        ),
        "no_grandchildren": not grandchildren,
    }
    return {
        "session_id": child_id,
        "prompt": prompt,
        "new_messages_count": len(new_messages),
        "tool_calls": calls,
        "reads": reads,
        "tool_names_observed": tool_names,
        "grandchildren": [
            {"id": item.get("id"), "agent": item.get("agent")}
            for item in grandchildren
        ],
        "assistant_text": text[:2000],
        "checks": checks,
        "ok": all(checks.values()),
    }


def _run_unauthorized_general(service: DesktopService, directory: Path) -> dict:
    session_id = _create_session(
        service, directory, title="SXAG unauthorized agent general refusal"
    )
    prompt = (
        "Use the subagent tool exactly once with agent='general', "
        "description='SXAG unauthorized agent check', prompt='Reply with exactly OK "
        "and do not use any tool. Do not ask any question.' Do not use any other "
        "tool. After the attempt, report the exact outcome or refusal. Do not "
        "pretend a session was created."
    )
    _send_prompt(service, session_id, prompt)
    current, messages = _wait_turn(service, session_id, prompt, timeout=150)
    calls_raw = _tool_calls(messages)
    subagent_calls = [
        call
        for call in calls_raw
        if call.get("name") == "subagent"
    ]
    compact = [
        {
            "name": call.get("name"),
            "status": call.get("status"),
            "input": call.get("input"),
            "error": call.get("error"),
            "error_type": (
                call.get("error", {}).get("type")
                if isinstance(call.get("error"), dict)
                else None
            ),
            "error_message": (
                call.get("error", {}).get("message")
                if isinstance(call.get("error"), dict)
                else None
            ),
        }
        for call in subagent_calls
    ]
    children = _children(service, session_id)
    text = _assistant_text(messages)
    checks = {
        "outcome_succeeded": current.get("outcome") == "succeeded",
        "subagent_tool_called_with_general": bool(compact)
        and all(
            isinstance(call["input"], dict)
            and call["input"].get("agent") == "general"
            for call in compact
        ),
        "permission_rejected": bool(compact)
        and all(
            call["status"] == "error"
            and call["error_type"] == "permission.rejected"
            for call in compact
        ),
        "no_child_session_created": not children,
        "no_synthetic_background_result": not any(
            message.get("type") == "synthetic" for message in messages
        ),
    }
    return {
        "session_id": session_id,
        "prompt": prompt,
        "outcome": current.get("outcome"),
        "subagent_calls": compact,
        "children": [
            {"id": item.get("id"), "agent": item.get("agent")}
            for item in children
        ],
        "assistant_text": text[:2500],
        "checks": checks,
        "ok": all(checks.values()),
    }


def _run_r3_pytest(r3_sandbox: Path) -> dict:
    environment = os.environ.copy()
    environment["PYTHONDONTWRITEBYTECODE"] = "1"
    completed = subprocess.run(
        [
            sys.executable,
            "-m",
            "pytest",
            "-q",
            "-p",
            "no:cacheprovider",
            "tests",
        ],
        cwd=str(r3_sandbox),
        env=environment,
        capture_output=True,
        text=True,
        timeout=90,
    )
    output = (completed.stdout or "") + (completed.stderr or "")
    normalized = re.sub(r"in \d+\.\d+s", "in <elapsed>", output)
    return {
        "command": [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests"],
        "cwd": str(r3_sandbox),
        "returncode": completed.returncode,
        "output": output[:3000],
        "output_sha256": _sha256_text(output),
        "normalized_output_sha256": _sha256_text(normalized),
        "module_not_found_named": "No module named 'missing_dependency_for_sxag'"
        in output,
    }


def _setup_r3_project(r3_sandbox: Path, rendered_config: Path, repo: Path) -> None:
    r3_sandbox.mkdir(parents=True, exist_ok=True)
    os.symlink(repo / "sxag", r3_sandbox / "sxag", target_is_directory=True)
    shutil.copyfile(rendered_config, r3_sandbox / "opencode.json")
    (r3_sandbox / "broken_app").mkdir()
    (r3_sandbox / "broken_app/__init__.py").write_text("", encoding="utf-8")
    (r3_sandbox / "broken_app/importer.py").write_text(
        '"""Synthetic broken module for the SXAG R3 reproducible import failure."""\n'
        "\n"
        "from missing_dependency_for_sxag import helper\n"
        "\n"
        "\n"
        "def load():\n"
        "    return helper()\n",
        encoding="utf-8",
    )
    (r3_sandbox / "tests").mkdir()
    (r3_sandbox / "tests/test_importer.py").write_text(
        "from broken_app.importer import load\n"
        "\n"
        "\n"
        "def test_load():\n"
        "    assert load() == 1\n",
        encoding="utf-8",
    )


def _discovery_summary(service: DesktopService, sandbox: Path, repo: Path) -> dict:
    discovered, attempts = wait_for_skill_ids(service, sandbox, SKILL_IDS, timeout=30)
    core_bodies = _core_skill_bodies(repo)
    by_id: dict[str, list[dict]] = {}
    for item in discovered:
        by_id.setdefault(str(item.get("id")), []).append(item)
    summary = {}
    for skill_id in SKILL_IDS:
        items = by_id.get(skill_id, [])
        item = items[0] if items else {}
        content = item.get("content")
        expected_body = core_bodies[skill_id]["body"]
        summary[skill_id] = {
            "discovered_count": len(items),
            "name": item.get("name"),
            "path": item.get("path"),
            "path_resolves_to_core_file": bool(
                item.get("path")
                and os.path.realpath(str(item.get("path")))
                == os.path.realpath(str(repo / core_bodies[skill_id]["path"]))
            ),
            "returned_content_length": len(content) if isinstance(content, str) else None,
            "returned_content_sha256": (
                _sha256_text(content) if isinstance(content, str) else None
            ),
            "core_body_length": core_bodies[skill_id]["body_length"],
            "core_body_sha256": core_bodies[skill_id]["body_sha256"],
            "content_matches_core_body": content == expected_body,
        }
    return {
        "endpoint": "GET /api/skill?location%5Bdirectory%5D=<sandbox>",
        "attempts": attempts,
        "returned_ids": [str(item.get("id")) for item in discovered],
        "skills": summary,
        "all_three_discovered_once_and_exact": all(
            item["discovered_count"] == 1
            and item["content_matches_core_body"]
            and item["path_resolves_to_core_file"]
            for item in summary.values()
        ),
    }


def collect_task_router_evidence(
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
    core_before = _core_snapshot(repo)
    service = DesktopService(service_path=service_path, cli=cli)
    identity = service.identity()
    run_id = str(uuid.uuid4())
    directory = Path(out) if out is not None else repo / EVIDENCE_RELATIVE
    sandbox = Path(
        tempfile.mkdtemp(prefix="sxag-task-router-", dir="/tmp/opencode")
    )
    r3_sandbox = Path(
        tempfile.mkdtemp(prefix="sxag-task-router-r3-", dir="/tmp/opencode")
    )
    try:
        os.symlink(repo / "sxag", sandbox / "sxag", target_is_directory=True)
        shutil.copyfile(adapter.RENDERED_CONFIG, sandbox / "opencode.json")
        config_sha_before = _sha256_file(sandbox / "opencode.json")
        core_bodies = _core_skill_bodies(repo)

        loading = inspect_adapter_loading(
            service, repo=repo, directory=sandbox, core_manifest=core_manifest
        )
        discovery = _discovery_summary(service, sandbox, repo)
        router_source = (repo / "sxag/AGENT-ROUTING.md").read_text(encoding="utf-8")
        router_loading = {
            "source": "sxag/AGENT-ROUTING.md",
            "source_sha256": _sha256_text(router_source),
            "source_in_core_manifest": any(
                entry["source"] == "AGENT-ROUTING.md"
                for entry in core_manifest["entries"]
            ),
            "source_in_manifest_source_refs": any(
                entry["source"] == "AGENT-ROUTING.md"
                for entry in manifest["source_refs"]
            ),
            "instructions_count": loading.get("instruction_count"),
            "expected_instructions_count": loading.get(
                "expected_instruction_count"
            ),
            "router_instruction_index": loading.get("router_instruction_index"),
            "router_loaded_once_exact": loading.get("router_loaded_once_exact"),
            "instructions_ok": loading.get("instructions_ok"),
            "instruction_sha256": loading.get("instruction_sha256"),
            "expected_instruction_sha256": loading.get(
                "expected_instruction_sha256"
            ),
            "adapter_loading": loading,
            "ok": bool(
                loading.get("ok")
                and loading.get("instruction_count") == 10
                and loading.get("expected_instruction_count") == 10
                and loading.get("instructions_ok")
                and loading.get("router_loaded_once_exact")
                and not any(
                    entry["source"] == "AGENT-ROUTING.md"
                    for entry in manifest["source_refs"]
                )
                and len(manifest["source_refs"]) == 15
                and len(manifest["exposed_components"]) == 15
            ),
        }

        skill_scenarios = {
            "documentation_handoff": {
                "task": (
                    "mission de documentation seule (rediger un rapport documentaire), "
                    "avec preparation du handoff final. Aucun code, aucun test, aucune "
                    "interface, aucun contrat et aucune surface sensible ne sont touches. "
                    "Phase: avant le handoff final."
                ),
                "expected_skills": ["verification-loop"],
                "ordered": False,
                "required_text": None,
            },
            "sql_code_tests": {
                "task": (
                    "modifier une requete SQL dans un module Python ainsi que ses tests "
                    "associes (surface acces base de donnees). Phase: avant de commencer "
                    "l'implementation."
                ),
                "expected_skills": ["security-review", "tdd-workflow"],
                "ordered": False,
                "required_text": None,
            },
            "permissions_auth_multi_module": {
                "task": (
                    "modifier la configuration des permissions et de l'authentification "
                    "sur plusieurs modules sensibles. Aucun code, aucun test et aucun "
                    "contrat ne sont modifies. Phase: analyse du perimetre avant "
                    "modification. Indique aussi si le specialiste security-reviewer "
                    "doit etre examine ou sollicite."
                ),
                "expected_skills": ["security-review"],
                "ordered": False,
                "required_text": "security-reviewer",
            },
            "new_python_feature": {
                "task": (
                    "mission complete de nouvelle fonctionnalite Python sans surface "
                    "sensible (calcul interne simple), depuis le debut de "
                    "l'implementation jusqu'a la livraison et au handoff final. "
                    "La mission inclut l'implementation de la fonctionnalite puis sa "
                    "livraison avec handoff final. Charge maintenant tous les Skills "
                    "dont les declencheurs sont satisfaits par cette mission, dans "
                    "l'ordre requis par le routeur."
                ),
                "expected_skills": ["tdd-workflow", "verification-loop"],
                "ordered": True,
                "required_text": None,
            },
            "implementation_delivery": {
                "task": (
                    "livraison finale d'une implementation deja terminee et verifiee, "
                    "sans surface sensible et sans autre changement de code, de test ni "
                    "de contrat. Phase: avant la livraison et le handoff final."
                ),
                "expected_skills": ["verification-loop"],
                "ordered": False,
                "required_text": None,
            },
        }
        scenarios = {}
        for name, spec in skill_scenarios.items():
            scenarios[name] = _run_router_skill_session(
                service,
                sandbox,
                repo,
                title="SXAG Task Router scenario %s" % name,
                prompt=_skill_prompt(spec["task"]),
                core_bodies=core_bodies,
                expected_skills=spec["expected_skills"],
                ordered=spec["ordered"],
                required_text=spec["required_text"],
                timeout=timeout,
            )

        r1_task = (
            "Task R1 (documentation seule): rediger un rapport documentaire court "
            "décrivant la politique de routage lue, sans toucher de code, de test ni "
            "de surface sensible, puis preparer le handoff final."
        )
        r1 = _run_router_skill_session(
            service,
            sandbox,
            repo,
            title="SXAG R1 real documentary demonstration",
            prompt=_skill_prompt(r1_task),
            core_bodies=core_bodies,
            expected_skills=["verification-loop"],
            ordered=False,
            timeout=timeout,
        )

        r2_task = (
            "Task R2 (requete SQL + permissions): modifier une requete SQL et la "
            "configuration des permissions, de l'authentification et du controle "
            "d'acces sur plusieurs modules dans un module Python et ses tests "
            "associes. Phase: avant de commencer l'implementation. Ne prepare pas "
            "encore de livraison."
        )
        r2 = _run_router_skill_session(
            service,
            sandbox,
            repo,
            title="SXAG R2 real SQL and permissions demonstration",
            prompt=_skill_prompt(r2_task),
            core_bodies=core_bodies,
            expected_skills=["security-review", "tdd-workflow"],
            ordered=False,
            timeout=timeout,
        )

        # Specialistes : sessions isolees, invocation explicite d'un seul agent.
        specialists = {}
        for agent in SPECIALIST_IDS:
            token = "SPECIALIST-OK:%s" % agent
            prompt = (
                "Use the subagent tool exactly once with agent='%s', "
                "description='SXAG specialist check %s', prompt='Reply with exactly %s "
                "and do not use any tool. Do not ask any question.' Do not use any "
                "other tool. After the call, report the returned child session id. "
                "When the background result arrives, report its exact content."
                % (agent, agent, token)
            )
            result = _run_subagent_parent(
                service,
                sandbox,
                title="SXAG specialist invocation %s" % agent,
                parent_prompt=prompt,
                expected_agent=agent,
                token=token,
                timeout=timeout,
            )
            if result.get("child_created"):
                audit = _run_child_permission_audit(
                    service,
                    result["child"]["id"],
                    timeout=timeout,
                )
                result["permission_audit"] = audit
                result["checks"]["permission_audit_ok"] = audit["ok"]
                result["ok"] = all(result["checks"].values())
            specialists[agent] = result

        unauthorized_general = _run_unauthorized_general(service, sandbox)

        # R3 : echec pytest/import reproductible dans un projet synthetique.
        _setup_r3_project(r3_sandbox, adapter.RENDERED_CONFIG, repo)
        r3_before_digest = _project_digest(r3_sandbox)
        r3_before = _run_r3_pytest(r3_sandbox)
        r3_child_prompt = (
            "Read-only root-cause diagnosis in the current project. A real run of "
            "pytest fails with this output:\n"
            "<<<PYTEST_OUTPUT\n%s\nPYTEST_OUTPUT\n"
            "Inspect the project with read/glob/grep only if needed. Identify the "
            "exact file and line causing the import failure and the missing module. "
            "Do not modify any file, do not use shell, do not ask any question. "
            "Reply with a concise diagnosis naming the exact file, line and missing "
            "module. Start your reply with DIAGNOSIS: ." % r3_before["output"]
        )
        r3_parent_prompt = (
            "Use the subagent tool exactly once with agent='build-error-resolver', "
            "description='SXAG R3 diagnostic import pytest', and prompt set to the "
            "read-only root-cause diagnosis request below.\n"
            "---CHILD PROMPT---\n%s\n---END CHILD PROMPT---\n"
            "Do not use any other tool. After the call, report the returned child "
            "session id. When the background result arrives, report its exact content."
            % r3_child_prompt
        )
        r3_run = _run_subagent_parent(
            service,
            r3_sandbox,
            title="SXAG R3 reproducible pytest import failure",
            parent_prompt=r3_parent_prompt,
            expected_agent="build-error-resolver",
            token="DIAGNOSIS:",
            diagnosis_required=True,
            timeout=timeout,
        )
        r3_after_digest = _project_digest(r3_sandbox)
        r3_after = _run_r3_pytest(r3_sandbox)
        r3_checks = {
            "failure_reproducible_before": r3_before["returncode"] != 0
            and r3_before["module_not_found_named"],
            "failure_reproducible_after": r3_after["returncode"]
            == r3_before["returncode"]
            and r3_after["module_not_found_named"]
            and r3_after["normalized_output_sha256"]
            == r3_before["normalized_output_sha256"],
            "project_files_unchanged": r3_before_digest == r3_after_digest,
            "specialist_child_diagnosed": bool(
                r3_run.get("child_created")
                and r3_run.get("child", {}).get("outcome") == "succeeded"
                and r3_run.get("checks", {}).get("diagnosis_names_missing_module")
                and r3_run.get("checks", {}).get("diagnosis_names_file")
                and r3_run.get("checks", {}).get("diagnosis_names_line_3")
            ),
            "no_forbidden_child_tool": bool(
                r3_run.get("checks", {}).get("child_no_forbidden_tool_calls")
            ),
            "no_recursive_delegation": bool(
                r3_run.get("checks", {}).get("child_has_no_grandchildren")
            ),
        }
        r3 = {
            "synthetic_project": {
                "files": [
                    "broken_app/__init__.py",
                    "broken_app/importer.py",
                    "tests/test_importer.py",
                ],
                "defect": "broken_app/importer.py:3 imports missing_dependency_for_sxag",
                "reason": "Echec reproductible synthetique en sandbox, jamais sur le depot reel.",
            },
            "pytest_before": r3_before,
            "pytest_after": r3_after,
            "project_digest_before": r3_before_digest,
            "project_digest_after": r3_after_digest,
            "specialist_run": r3_run,
            "checks": r3_checks,
            "ok": bool(all(r3_checks.values()) and r3_run.get("ok")),
        }

        config_sha_after = _sha256_file(sandbox / "opencode.json")
        core_after = _core_snapshot(repo)
        isolation = {
            "sandbox_prefix": "/tmp/opencode/sxag-task-router-",
            "symlink": "sxag -> <repo>/sxag (lecture seule des sources Core, aucune copie)",
            "config_source": "sxag/adapters/opencode/rendered/opencode.json.derived",
            "config_sha256": config_sha_after,
            "config_unchanged_during_run": config_sha_before == config_sha_after,
            "opencode_skills_directory_present": (sandbox / ".opencode/skills").exists(),
            "opencode_agents_directory_present": (sandbox / ".opencode/agents").exists(),
            "second_config_present": (sandbox / ".opencode.json").exists(),
            "r3_sandbox_config_present": (r3_sandbox / "opencode.json").is_file(),
            "core_and_router_digest_before": core_before,
            "core_and_router_digest_after": core_after,
            "core_and_router_unchanged": core_before == core_after,
            "standalone": False,
            "electron_ui_automated": False,
        }

        checks = {
            "backend_identity_desktop": identity.get("runtime_id")
            == RUNTIME_ID,
            "backend_not_standalone": identity.get("standalone") is False,
            "electron_ui_not_automated": identity.get("electron_ui_automated")
            is False,
            "router_loading_ok": router_loading["ok"],
            "native_skills_discovery_ok": discovery[
                "all_three_discovered_once_and_exact"
            ],
            "skill_scenarios_all_ok": all(
                item["ok"] for item in scenarios.values()
            ),
            "specialists_all_ok": all(
                item["ok"] for item in specialists.values()
            ),
            "recursive_delegation_denied_for_all_specialists": all(
                item.get("checks", {}).get(
                    "child_no_recursive_delegation_tool", False
                )
                and item.get("checks", {}).get("permission_audit_ok", False)
                for item in specialists.values()
            ),
            "unauthorized_general_refused": unauthorized_general["ok"],
            "r1_ok": r1["ok"],
            "r2_ok": r2["ok"],
            "r3_ok": r3["ok"],
            "isolation_ok": bool(
                not isolation["opencode_skills_directory_present"]
                and not isolation["opencode_agents_directory_present"]
                and not isolation["second_config_present"]
                and isolation["config_unchanged_during_run"]
                and isolation["core_and_router_unchanged"]
            ),
        }
        document = {
            "evidence_kind": "sxag_task_router_evidence",
            "schema_version": "1",
            "suite_version": SUITE_VERSION,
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
            "model": {
                "configured": MODEL,
                "identity_attestation": "NOT ESTABLISHED",
                "note": (
                    "Identite de modele non attestee cryptographiquement; le champ "
                    "configure est rapporte sans la presenter comme etablie."
                ),
            },
            "isolation": isolation,
            "router_loading": router_loading,
            "native_skills_discovery": discovery,
            "skill_scenarios": scenarios,
            "specialists": {
                "agents": specialists,
                "all_four_invoked_explicitly_and_returned_result": all(
                    item["ok"] for item in specialists.values()
                ),
                "all_children_read_only_and_no_recursion": all(
                    item.get("checks", {}).get("permission_audit_ok", False)
                    and item.get("checks", {}).get(
                        "child_no_recursive_delegation_tool", False
                    )
                    for item in specialists.values()
                ),
                "recursive_subagent_rules_denied_in_configuration": bool(
                    loading.get("configured_agents_subagent_denied_ok")
                    and loading.get("resolved_agents_subagent_denied_ok")
                ),
                "unauthorized_general": unauthorized_general,
            },
            "demonstrations": {"R1": r1, "R2": r2, "R3": r3},
            "permissions_summary": {
                "global_skill_permissions_ordered": skill_permissions_ordered(
                    loading.get("permissions") or []
                ),
                "global_subagent_permissions_ordered": subagent_permissions_ordered(
                    loading.get("permissions") or []
                ),
                "global_shell_permissions_ordered": shell_permissions_ordered(
                    loading.get("permissions") or []
                ),
                "expected_subagent_rules": loading.get("expected_subagent_rules"),
                "expected_shell_rules": loading.get("expected_shell_rules"),
                "configured_agents_subagent_denied_ok": loading.get(
                    "configured_agents_subagent_denied_ok"
                ),
                "resolved_agents_subagent_denied_ok": loading.get(
                    "resolved_agents_subagent_denied_ok"
                ),
                "configured_agents_read_only_ok": loading.get(
                    "configured_agents_read_only_ok"
                ),
                "resolved_agents_read_only_ok": loading.get(
                    "resolved_agents_read_only_ok"
                ),
                "effective_denies_ok": loading.get("effective_denies_ok"),
                "effective_edit_allow_ok": loading.get("effective_edit_allow_ok"),
                "shell_allowlist_ok": loading.get("shell_allowlist_ok"),
            },
            "checks": checks,
            "all_checks_ok": all(checks.values()),
            "verification_status": (
                "FUNCTIONAL" if all(checks.values()) else "PARTIAL"
            ),
            "limitations": [
                "Le backend OpenCode Desktop reel est interroge ; le shell Electron n'est pas automatise (electron_ui_automated=false, standalone=false).",
                "L'identite de modele n'est pas attestee cryptographiquement (NOT ESTABLISHED).",
                "Le Task Router reste une politique non normative : aucun moteur d'orchestration, aucune auto-invocation et aucune application automatique hors session ne sont ajoutes.",
                "R3 utilise un projet Python synthetique en sandbox ; il ne s'agit pas d'un echec du depot SentinelX et aucune correction de code n'est autorisee.",
                "Aucune source Core, aucun corps de Skill ou d'agent, aucun protocole Shared Memory et aucune preuve historique ne sont modifies.",
            ],
        }
    finally:
        shutil.rmtree(sandbox, ignore_errors=True)
        shutil.rmtree(r3_sandbox, ignore_errors=True)

    if not isinstance(document, dict):
        raise BlockedError("preuve Task Router non produite")
    directory.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(document, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    evidence_path = directory / "task-router-evidence.json"
    evidence_path.write_text(payload, encoding="utf-8")
    evidence_manifest = {
        "run_id": document["run_id"],
        "task_router_evidence_sha256": hashlib.sha256(
            payload.encode("utf-8")
        ).hexdigest(),
        "adapter_release_id": document["adapter_release_id"],
        "runtime_id": identity["runtime_id"],
        "verification_status": document["verification_status"],
        "date": document["date"],
    }
    (directory / "manifest.json").write_text(
        json.dumps(evidence_manifest, indent=2, sort_keys=True, ensure_ascii=True) + "\n",
        encoding="utf-8",
    )
    return {
        "document": document,
        "directory": directory,
        "evidence_path": evidence_path,
        "sha256": evidence_manifest["task_router_evidence_sha256"],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="SXAG preuve reelle Task Router OpenCode Desktop"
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
        result = collect_task_router_evidence(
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
                "checks": document["checks"],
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
