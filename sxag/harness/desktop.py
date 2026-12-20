#!/usr/bin/env python3
"""sxag/harness/desktop.py — accès mesuré au backend OpenCode Desktop installé.

Ce module ne lance pas le CLI hérité et ne crée pas de serveur ``--standalone``.
Il utilise le service déjà lancé par l'application Desktop et, pour les
inspections de configuration, le CLI Desktop 2.5.1 comme simple client de ce
même service (``--server``).

Le mot de passe local du service n'est jamais retourné, journalisé ni écrit
dans une preuve. Les réponses de configuration globale ne sont pas exposées :
seuls le document du projet et les champs explicitement demandés des agents
sont conservés par les appelants.

Aucune dépendance hors bibliothèque standard. Python 3.11+.
"""

from __future__ import annotations

import base64
import hashlib
import json
import os
import subprocess
import time
import urllib.error
import urllib.request
from pathlib import Path

from ..registry import BlockedError

DEFAULT_SERVICE_PATH = Path.home() / ".local/state/opencode/service.json"
DEFAULT_DESKTOP_CLI = (
    Path.home() / ".config/ai.opencode.desktop/cli/2.5.1-x64/opencode-cli"
)
DEFAULT_MODEL = {
    "providerID": "modelscope",
    "id": "deepseek-ai/DeepSeek-V4.1-Flash-1017",
    "variant": "high",
}
EXPECTED_RUNTIME_ID = "opencode-desktop-2.5.1"
EXPECTED_VERSION = "2.5.1"


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _public_service(service: dict) -> dict:
    return {
        "id": service.get("id"),
        "version": service.get("version"),
        "url": service.get("url"),
        "pid": service.get("pid"),
    }


def verify_backend_identity(
    service: dict,
    info: dict,
    *,
    executable: Path,
    cli_version: str,
) -> dict:
    """Lie le service déclaré, ``/api/info`` et le binaire Desktop observé.

    Cette fonction pure est également utilisée par les tests hermétiques : une
    version ou un PID divergent doit fermer le run, jamais être ignoré.
    """
    if not isinstance(service, dict) or not isinstance(info, dict):
        raise BlockedError("identite Desktop absente ou mal typee")
    if service.get("version") != EXPECTED_VERSION or info.get("version") != EXPECTED_VERSION:
        raise BlockedError(
            "backend Desktop 2.5.1 requis: service=%r api=%r"
            % (service.get("version"), info.get("version"))
        )
    if service.get("pid") != info.get("pid"):
        raise BlockedError("PID du service Desktop different de /api/info")
    url = service.get("url")
    if not isinstance(url, str) or not url.startswith("http://127.0.0.1:"):
        raise BlockedError("URL du service Desktop non locale ou absente")
    if not isinstance(cli_version, str) or "v2.5.1" not in cli_version:
        raise BlockedError("CLI client Desktop 2.5.1 requis: %r" % cli_version)
    executable = Path(executable)
    if not executable.is_file():
        raise BlockedError("binaire du backend Desktop introuvable: %s" % executable)
    return {
        "runtime_id": EXPECTED_RUNTIME_ID,
        "service": _public_service(service),
        "api": {
            "version": info.get("version"),
            "pid": info.get("pid"),
            "hostname": info.get("hostname"),
            "urls": info.get("urls"),
        },
        "desktop_cli": str(executable),
        "desktop_cli_sha256": _sha256_file(executable),
        "desktop_cli_version": cli_version.strip(),
        "electron_ui_automated": False,
        "standalone": False,
    }


class DesktopService:
    """Client borné du service Desktop actif."""

    def __init__(
        self,
        service_path: Path = DEFAULT_SERVICE_PATH,
        cli: Path = DEFAULT_DESKTOP_CLI,
    ) -> None:
        self.service_path = Path(service_path)
        try:
            self._service = json.loads(self.service_path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise BlockedError("service Desktop illisible: %s" % exc) from None
        password = self._service.get("password")
        if not isinstance(password, str) or not password:
            raise BlockedError("mot de passe du service Desktop absent")
        self._authorization = "Basic " + base64.b64encode(
            ("opencode:" + password).encode("utf-8")
        ).decode("ascii")
        self.base_url = str(self._service.get("url", "")).rstrip("/")
        self.cli = Path(cli)

    def public_service(self) -> dict:
        return _public_service(self._service)

    def request(self, method: str, path: str, body: dict | None = None, timeout: int = 90) -> dict:
        payload = None if body is None else json.dumps(body).encode("utf-8")
        request = urllib.request.Request(
            self.base_url + path,
            data=payload,
            method=method,
            headers={
                "Authorization": self._authorization,
                "Accept": "application/json",
                "Content-Type": "application/json",
            },
        )
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                raw = response.read().decode("utf-8")
        except urllib.error.HTTPError as exc:
            detail = exc.read(512).decode("utf-8", errors="replace")
            raise BlockedError("service Desktop HTTP %s sur %s: %s" % (exc.code, path, detail)) from None
        except (OSError, urllib.error.URLError) as exc:
            raise BlockedError("service Desktop inaccessible sur %s: %s" % (path, exc)) from None
        try:
            return json.loads(raw) if raw else {}
        except json.JSONDecodeError as exc:
            raise BlockedError("reponse Desktop non JSON sur %s: %s" % (path, exc)) from None

    def _run_cli(self, directory: Path, arguments: list[str], timeout: int = 120) -> dict:
        environment = os.environ.copy()
        environment["OPENCODE_PASSWORD"] = self._service["password"]
        try:
            completed = subprocess.run(
                [str(self.cli), *arguments],
                cwd=str(directory),
                env=environment,
                capture_output=True,
                text=True,
                timeout=timeout,
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
            raise BlockedError("CLI Desktop en echec: %s" % exc) from None
        if completed.returncode != 0:
            raise BlockedError(
                "CLI Desktop code %s: %s"
                % (completed.returncode, (completed.stderr or completed.stdout)[:500])
            )
        try:
            return json.loads(completed.stdout)
        except json.JSONDecodeError as exc:
            raise BlockedError("sortie du CLI Desktop non JSON: %s" % exc) from None

    def debug_config(self, directory: Path) -> list:
        result = self._run_cli(
            directory, ["debug", "config", "--server", self.base_url]
        )
        if not isinstance(result, list):
            raise BlockedError("debug config Desktop de forme inattendue")
        return result

    def debug_agents(self, directory: Path) -> list:
        result = self._run_cli(
            directory, ["debug", "agents", "--server", self.base_url]
        )
        if not isinstance(result, list):
            raise BlockedError("debug agents Desktop de forme inattendue")
        return result

    def identity(self) -> dict:
        info = self.request("GET", "/api/info")
        try:
            completed = subprocess.run(
                [str(self.cli), "--version"],
                capture_output=True,
                text=True,
                timeout=30,
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
            raise BlockedError("version du CLI Desktop illisible: %s" % exc) from None
        if completed.returncode != 0:
            raise BlockedError("version du CLI Desktop refusee: %s" % completed.stderr[:300])
        return verify_backend_identity(
            self._service,
            info,
            executable=self.cli,
            cli_version=completed.stdout.strip(),
        )

    def run_prompt(
        self,
        *,
        directory: Path,
        title: str,
        prompt: str,
        model: dict | None = None,
        agent: str = "build",
        timeout: int = 180,
    ) -> dict:
        """Exécute une vraie session et conserve une transcription expurgée."""
        created = self.request(
            "POST",
            "/api/session",
            {
                "title": title,
                "agent": agent,
                "model": model or DEFAULT_MODEL,
                "location": {"directory": str(directory)},
            },
        )
        session = created.get("data") or {}
        session_id = session.get("id")
        if not isinstance(session_id, str) or not session_id:
            raise BlockedError("session Desktop sans identifiant")
        self.request("POST", "/api/session/%s/prompt" % session_id, {"text": prompt})
        deadline = time.monotonic() + timeout
        outcome = None
        while time.monotonic() < deadline:
            current = self.request("GET", "/api/session/%s" % session_id)
            outcome = (current.get("data") or {}).get("outcome")
            if outcome in ("succeeded", "failed"):
                break
            time.sleep(2)
        if outcome not in ("succeeded", "failed"):
            raise BlockedError("session Desktop %s sans outcome terminal" % session_id)
        response = self.request(
            "GET", "/api/session/%s/message?order=asc&limit=100" % session_id
        )
        messages = response.get("data") or []
        sanitized = []
        tool_names = set()
        for message in messages:
            if not isinstance(message, dict):
                continue
            entry = {
                "id": message.get("id"),
                "type": message.get("type"),
                "finish": message.get("finish"),
                "content": [],
            }
            if message.get("type") == "assistant":
                entry["agent"] = message.get("agent")
                entry["model"] = message.get("model")
                entry["error"] = message.get("error")
            if message.get("type") == "user":
                entry["content"] = [{"type": "text", "text": prompt}]
            for item in message.get("content") or []:
                if not isinstance(item, dict):
                    continue
                if item.get("type") == "text":
                    entry["content"].append(
                        {"type": "text", "text": str(item.get("text", ""))[:12000]}
                    )
                elif item.get("type") == "tool":
                    state = item.get("state") or {}
                    tool_name = item.get("name")
                    if isinstance(tool_name, str):
                        tool_names.add(tool_name)
                    entry["content"].append(
                        {
                            "type": "tool",
                            "name": tool_name,
                            "status": state.get("status"),
                            "input": state.get("input"),
                            # Les sorties d'outils ne sont pas conservées : elles
                            # peuvent contenir des données sensibles sans ajouter
                            # de force probante aux contrôles de permission.
                        }
                    )
            sanitized.append(entry)
        return {
            "session_id": session_id,
            "title": title,
            "directory": str(directory),
            "agent": agent,
            "model": model or DEFAULT_MODEL,
            "outcome": outcome,
            "tool_names_observed": sorted(tool_names),
            "messages": sanitized,
        }


def project_document(config: list, directory: Path) -> dict:
    """Extrait uniquement le document ``opencode.json`` du projet."""
    target = (Path(directory) / "opencode.json").resolve()
    documents = [
        item
        for item in config
        if isinstance(item, dict)
        and item.get("type") == "document"
        and str(Path(str(item.get("path", ""))).resolve()) == str(target)
    ]
    if len(documents) != 1:
        raise BlockedError("document projet Desktop absent ou multiple")
    info = documents[0].get("info")
    if not isinstance(info, dict):
        raise BlockedError("document projet Desktop sans info")
    return info


def visible_assistant_text(transcript: dict) -> str:
    parts = []
    for message in transcript.get("messages", []):
        if message.get("type") != "assistant":
            continue
        for item in message.get("content", []):
            if item.get("type") == "text":
                parts.append(item.get("text", ""))
    return "\n".join(parts)


def load_project(service: DesktopService, directory: Path, adapter_agent_names: set[str]) -> dict:
    """Charge le projet via le backend et ne retient que des champs non secrets."""
    config = service.debug_config(directory)
    agents = service.debug_agents(directory)
    info = project_document(config, directory)
    project_agents = info.get("agents") or {}
    selected_agents = {}
    for item in agents:
        if not isinstance(item, dict):
            continue
        identifier = item.get("id")
        if identifier not in adapter_agent_names and identifier != "build":
            continue
        selected_agents[identifier] = {
            "id": identifier,
            "mode": item.get("mode"),
            "system": item.get("system") if identifier in adapter_agent_names else None,
            "permissions": item.get("permissions"),
        }
    target = str((Path(directory) / "opencode.json").resolve())
    documents = [
        item
        for item in config
        if isinstance(item, dict) and item.get("type") == "document"
        and str(Path(str(item.get("path", ""))).resolve()) == target
    ]
    return {
        "document_count": len(documents),
        "skills": info.get("skills"),
        "instructions": info.get("instructions"),
        "permissions": info.get("permissions"),
        "configured_agents": {
            name: {
                "mode": (value or {}).get("mode"),
                "system": (value or {}).get("system"),
                "permissions": (value or {}).get("permissions"),
            }
            for name, value in project_agents.items()
            if name in adapter_agent_names
        },
        "resolved_agents": selected_agents,
        "second_vector_present": bool(
            (Path(directory) / ".opencode/agents").exists()
            or (Path(directory) / ".opencode/skills").exists()
        ),
    }
