#!/usr/bin/env python3
"""sxag/tools/opencode_adapter.py — Lot 5 : Renderer OpenCode minimal.

Ce module produit et verifie les artefacts declaratifs du premier adapter
pilote (OpenCode Desktop), sans activer l'adapter et sans modifier le Core.

Principes :

- le manifeste reference les composants Core ; il ne recopie aucun corps
  normatif et ne contient aucun digest individuel de composant ;
- `adapter_release_id` suit la formule de `ECC-CORE-ARCHITECTURE.md` :
  `adapter:<runtime_id>:<adapter_version>:<sha256>` ;
- le digest de release couvre le manifeste sans son propre champ
  `adapter_release_id`, plus les artefacts statiques (README, mapping,
  rollback). Les artefacts rendus sont exclus du digest : ils contiennent
  l'identifiant de release et seraient circulaires ;
- le rendu utilise le seul vecteur de configuration `opencode.json` via
  l'expansion `{file:...}` documentee et verifiee sur le backend OpenCode Desktop pour les
  documents, templates, rules et agents. Le Task Router
  `sxag/AGENT-ROUTING.md` (politique non normative) est charge par la meme
  expansion dans `instructions[]`, sans devenir un composant Core. Les trois
  skills Core sont exposes par la cle native `skills` (`./sxag/core/skills`) et
  charges a la demande par l'outil `skill`; aucun agent, skill ou document Core
  n'est copie hors de `sxag/core/` ;
- les permissions globales refusent `*` puis autorisent explicitement la
  lecture/glob/grep/question, les trois Skills, l'edition limitee au workspace
  (`external_directory` refuse) et le shell pour l'agent principal
  (`shell * allow`) avec des garde-fous `ask` (rm recursif/force, git reset
  --hard, git clean destructif, git push force, redirections hors workspace,
  scanners reseau) puis `deny` (sudo), evalues en last-match-wins ; `webfetch`, `websearch`,
  `external_directory` et `.env` restent refuses ; les quatre agents
  conservent leur refus `subagent *`, refusent explicitement edition, shell,
  reseau et repertoire externe, et donc restent en lecture seule ;
- l'installation sandbox est reservee aux tests ; l'installation operationnelle
  dans un projet reel exige une autorisation d'installation explicite distincte
  de l'activation (`install_authorization_ref`), fusionne de maniere
  deterministe la configuration existante sans ecraser les cles et agents
  etrangers, sauvegarde l'octet original et reste reversible ;
- aucune autorisation d'activation n'est ecrite ni acceptee.

Aucune dependance hors bibliotheque standard. Python 3.11+.
"""

from __future__ import annotations

import argparse
import copy
import datetime as dt
import hashlib
import json
import os
import sys
import tempfile
from pathlib import Path

from sxag.registry import (
    BlockedError,
    Registry,
    TUPLE_MEMBERS,
    canonical_json,
    validate_assignment,
    validate_run_result,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
ADAPTER_ROOT = REPO_ROOT / "sxag/adapters/opencode"
MANIFEST_PATH = ADAPTER_ROOT / "manifest.json"
CORE_MANIFEST_PATH = REPO_ROOT / "sxag/manifest/core-manifest.v1.json"
CORE_RELEASE_DESCRIPTOR_GLOB = "core-0.1.0-*.json"
CORE_RELEASES_DIR = REPO_ROOT / "sxag/manifest/releases"
RENDERED_DIR = ADAPTER_ROOT / "rendered"
RENDERED_CONFIG = RENDERED_DIR / "opencode.json.derived"
RENDERED_RELEASE = RENDERED_DIR / "RELEASE.md"
RENDERED_ARTIFACTS = ("rendered/RELEASE.md", "rendered/opencode.json.derived")
STATE_SUFFIX = ".sxag-install.json"
BACKUP_MARKER = ".sxag-backup-"
RELEASE_DOMAIN = b"SXAG-ADAPTER-RELEASE-V1\x00"
RELEASE_PREFIX = "adapter"
FULL_FORBIDDEN_STATUSES = ("FULL",)
CAPABILITY_STATUSES = ("NOT TESTED", "UNSUPPORTED", "PARTIAL", "BLOCKED")
EVIDENCE_LEVELS = ("NONE", "DOCUMENTARY", "FUNCTIONAL")
ACTIVATION_STATES = ("PENDING", "CURRENT")
GATE_STALE_STATES = ("STALE", "REVOKED", "BLOCKED")
SKILLS_CONFIG = "./sxag/core/skills"
SKILL_IDS = ("security-review", "tdd-workflow", "verification-loop")
ROUTER_CONFIG = "{file:sxag/AGENT-ROUTING.md}"
SUBAGENT_IDS = (
    "build-error-resolver",
    "code-reviewer",
    "python-reviewer",
    "security-reviewer",
)
# Politique shell de l'agent principal. OpenCode evalue les permissions en
# last-match-wins avec des motifs glob ancres (`*` toute sequence, `?` un
# caractere, casse sensible pour shell). `shell * allow` est donc place avant
# les garde-fous `ask`, eux-memes places avant les refus `deny` : un refus
# l'emporte sur une demande, une demande sur une autorisation.
SHELL_ASK_PREFIXES = (
    "",
    "*/",
    "*=*",
    "*env *",
    "*command *",
    "*exec *",
    "*nice *",
    "*nohup *",
    "*timeout *",
    "*time *",
    "*setsid *",
    "*xargs *",
    "*eval *",
    "*sh -*c *",
)
SHELL_ASK_BASES = (
    "rm -*r*",
    "rm -*R*",
    "rm -*f*",
    "rm * -*r*",
    "rm * -*R*",
    "rm * -*f*",
    "git reset --hard*",
    "git -* reset --hard*",
    "git clean -*f*",
    "git clean * -*f*",
    "git -* clean -*f*",
    "git -* clean * -*f*",
    "git push -f*",
    "git push -?f*",
    "git push * -f*",
    "git push * -?f*",
    "git -* push -f*",
    "git -* push -?f*",
    "git -* push * -f*",
    "git -* push * -?f*",
    "git push +*",
    "git push * +*",
    "git -* push +*",
    "git -* push * +*",
    "nc*",
    "masscan*",
    "nmap*",
    "zmap*",
)
SHELL_ASK_REDIRECT_ROOTS = (
    "/bin/",
    "/boot/",
    "/dev/shm/",
    "/dev/sd",
    "/dev/hd",
    "/dev/vd",
    "/dev/xvd",
    "/dev/nvme",
    "/dev/mmcblk",
    "/dev/mapper/",
    "/dev/disk/",
    "/dev/loop",
    "/dev/md",
    "/dev/dm-",
    "/etc/",
    "/home/",
    "/lib/",
    "/lib32/",
    "/lib64/",
    "/media/",
    "/mnt/",
    "/opt/",
    "/proc/",
    "/root/",
    "/run/",
    "/sbin/",
    "/srv/",
    "/sys/",
    "/tmp/",
    "/usr/",
    "/var/",
    "~/",
    "../",
    "$HOME/",
    "${HOME}/",
    "$TMPDIR/",
    "${TMPDIR}/",
)
SHELL_DENY_PREFIXES = (
    "",
    "*/",
    "*=*",
    "env *",
    "*/env *",
    "command *",
    "*/command *",
    "exec *",
    "*/exec *",
    "nice *",
    "*/nice *",
    "nohup *",
    "*/nohup *",
    "timeout *",
    "*/timeout *",
    "time *",
    "*/time *",
    "setsid *",
    "*/setsid *",
    "xargs *",
    "*/xargs *",
    "eval *",
    "*/eval *",
    "*sh -*c *",
)


# --------------------------------------------------------------------- lecture

def _read_json(path: Path) -> dict:
    with open(path, "rb") as handle:
        payload = handle.read()
    try:
        document = json.loads(payload.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise BlockedError("JSON invalide: %s (%s)" % (path, exc)) from None
    if not isinstance(document, dict):
        raise BlockedError("document JSON non objet: %s" % path)
    return document


def load_manifest(path: Path = MANIFEST_PATH) -> dict:
    return _read_json(Path(path))


def load_core_manifest(path: Path = CORE_MANIFEST_PATH) -> dict:
    return _read_json(Path(path))


def find_core_release_descriptor_path() -> Path:
    candidates = sorted(CORE_RELEASES_DIR.glob(CORE_RELEASE_DESCRIPTOR_GLOB))
    candidates = [path for path in candidates if path.is_file()]
    if len(candidates) != 1:
        raise BlockedError(
            "descripteur de release Core introuvable ou ambigu: %s"
            % ", ".join(str(path) for path in candidates)
        )
    return candidates[0]


def find_core_release_descriptor() -> dict:
    return _read_json(find_core_release_descriptor_path())


# ---------------------------------------------------------------- release id

def _digest_artifacts(adapter_root: Path) -> list[Path]:
    """Artefacts statiques couverts par le digest de release.

    `manifest.json` est hashe separement sous forme canonique, sans son champ
    `adapter_release_id` : l'inclure dans cette boucle rendrait le digest
    circulaire. Les artefacts rendus (`rendered/`) contiennent aussi
    l'identifiant de release ; ils restent listes dans `release_artifacts` et
    sont verifies par `render --check`.
    """
    root = Path(adapter_root)
    files = []
    for path in root.rglob("*"):
        if not path.is_file():
            continue
        relative = path.relative_to(root)
        if relative.parts[0] == "rendered":
            continue
        if relative.as_posix() == "manifest.json":
            continue
        if any(part == "__pycache__" for part in relative.parts):
            continue
        if path.suffix == ".pyc":
            continue
        files.append(path)
    return sorted(files, key=lambda item: item.relative_to(root).as_posix())


def _release_payload(manifest: dict, adapter_root: Path) -> bytes:
    root = Path(adapter_root)
    clone = dict(manifest)
    clone.pop("adapter_release_id", None)
    digest = hashlib.sha256()
    digest.update(RELEASE_DOMAIN)
    manifest_bytes = canonical_json(clone)
    digest.update(b"manifest.json")
    digest.update(len(manifest_bytes).to_bytes(8, "big"))
    digest.update(manifest_bytes)
    for path in _digest_artifacts(root):
        relative = path.relative_to(root).as_posix()
        payload = path.read_bytes()
        digest.update(relative.encode("utf-8"))
        digest.update(len(payload).to_bytes(8, "big"))
        digest.update(payload)
    return digest.hexdigest().encode("ascii")


def compute_release_id(manifest: dict, adapter_root: Path = ADAPTER_ROOT) -> str:
    runtime_id = manifest.get("runtime_id")
    adapter_version = manifest.get("adapter_version")
    for name, value in (("runtime_id", runtime_id), ("adapter_version", adapter_version)):
        if not isinstance(value, str) or not value.strip() or ":" in value:
            raise BlockedError("%s absent, vide ou contenant ':'" % name)
    digest = _release_payload(manifest, adapter_root).decode("ascii")
    return "%s:%s:%s:%s" % (RELEASE_PREFIX, runtime_id, adapter_version, digest)


def validate_manifest(
    manifest: dict,
    *,
    adapter_root: Path = ADAPTER_ROOT,
    core_manifest: dict | None = None,
    descriptor: dict | None = None,
) -> dict:
    """Validation statique du manifeste et de ses references Core."""
    root = Path(adapter_root)
    required = (
        "manifest_version",
        "adapter_id",
        "adapter_release_id",
        "runtime_id",
        "adapter_version",
        "core_compatibility",
        "core_release_id",
        "core_version_tested",
        "os_tested",
        "runtime_version_tested",
        "interface_context",
        "loading_mechanism",
        "source_refs",
        "exposed_components",
        "capabilities",
        "limitations",
        "compensations",
        "conformance_results",
        "activation_authorization_ref",
        "lifecycle",
        "release_artifacts",
    )
    missing = [name for name in required if name not in manifest]
    if missing:
        raise BlockedError("manifeste: champs manquants %s" % missing)
    if manifest["manifest_version"] != "1":
        raise BlockedError("manifest_version differente de '1'")
    expected_release = compute_release_id(manifest, root)
    if manifest["adapter_release_id"] != expected_release:
        raise BlockedError(
            "adapter_release_id divergent: attendu %s, lu %s"
            % (expected_release, manifest["adapter_release_id"])
        )
    if manifest["activation_authorization_ref"] is not None:
        raise BlockedError("activation_authorization_ref doit rester null au Lot 5")
    if manifest["lifecycle"] not in ("NOT IMPLEMENTED", "PENDING"):
        raise BlockedError("lifecycle hors etat non active: %r" % manifest["lifecycle"])
    if manifest["interface_context"] not in ("Desktop", "CLI", "IDE"):
        raise BlockedError("interface_context inconnu: %r" % manifest["interface_context"])

    core_manifest = core_manifest or load_core_manifest()
    descriptor = descriptor or find_core_release_descriptor()
    if manifest["core_release_id"] != descriptor["core_release_id"]:
        raise BlockedError("core_release_id different du descripteur de release Core")

    expected_sources = {
        entry["id"]: entry["source"] for entry in core_manifest["entries"]
    }
    if len(expected_sources) != 15:
        raise BlockedError("manifeste Core: 15 composants attendus")
    declared_sources = {}
    for entry in manifest["source_refs"]:
        if not isinstance(entry, dict) or set(entry) != {"id", "source"}:
            raise BlockedError("source_refs: entree non conforme")
        identifier = entry["id"]
        source = entry["source"]
        if identifier in declared_sources:
            raise BlockedError("source_refs: identifiant duplique %s" % identifier)
        if expected_sources.get(identifier) != source:
            raise BlockedError(
                "source_refs: source divergente pour %s: %r != %r"
                % (identifier, source, expected_sources.get(identifier))
            )
        declared_sources[identifier] = source
    if set(declared_sources) != set(expected_sources):
        raise BlockedError("source_refs ne couvre pas exactement les 15 composants Core")
    if sorted(manifest["exposed_components"]) != sorted(expected_sources):
        raise BlockedError("exposed_components ne couvre pas exactement les 15 identifiants")

    capabilities = manifest["capabilities"]
    if not isinstance(capabilities, dict) or not capabilities:
        raise BlockedError("capabilities vide")
    for name, capability in capabilities.items():
        if not isinstance(name, str) or not name.strip():
            raise BlockedError("capability sans nom")
        if not isinstance(capability, dict):
            raise BlockedError("capability %s non objet" % name)
        status = capability.get("status")
        level = capability.get("evidence_level")
        if status not in CAPABILITY_STATUSES or status in FULL_FORBIDDEN_STATUSES:
            raise BlockedError("capability %s: statut interdit %r" % (name, status))
        if level not in EVIDENCE_LEVELS:
            raise BlockedError("capability %s: evidence_level invalide %r" % (name, level))
        scope = capability.get("scope")
        if not isinstance(scope, str) or not scope.strip():
            raise BlockedError("capability %s: scope absent" % name)
        refs = capability.get("evidence_refs")
        if not isinstance(refs, list) or any(not isinstance(ref, str) for ref in refs):
            raise BlockedError("capability %s: evidence_refs mal typees" % name)

    if manifest["compensations"] not in ([], None):
        raise BlockedError("aucune compensation n'est approuvee au Lot 5")
    if manifest["conformance_results"] not in ([], None):
        raise BlockedError("conformance_results doit rester vide au Lot 5")

    declared_artifacts = set(manifest["release_artifacts"])
    actual_artifacts = set(
        path.relative_to(root).as_posix()
        for path in root.rglob("*")
        if path.is_file() and "__pycache__" not in path.parts and path.suffix != ".pyc"
    )
    required_artifacts = {
        relative
        for relative in declared_artifacts
        if not relative.startswith("rendered/")
    }
    non_rendered_actual = {
        relative for relative in actual_artifacts if not relative.startswith("rendered/")
    }
    rendered_actual = actual_artifacts - non_rendered_actual
    if required_artifacts != non_rendered_actual:
        raise BlockedError(
            "release_artifacts divergent: manquants %s, en trop %s"
            % (
                sorted(non_rendered_actual - required_artifacts),
                sorted(required_artifacts - non_rendered_actual),
            )
        )
    if not set(RENDERED_ARTIFACTS).issuperset(rendered_actual):
        raise BlockedError(
            "artefacts rendus non declares: %s" % sorted(rendered_actual - set(RENDERED_ARTIFACTS))
        )
    if not declared_artifacts.issuperset(RENDERED_ARTIFACTS):
        raise BlockedError(
            "release_artifacts doit declarer les artefacts rendus %s"
            % sorted(RENDERED_ARTIFACTS)
        )
    return manifest


# -------------------------------------------------------------------- rendu

def _agent_name(identifier: str) -> str:
    prefix = "sx-agent-"
    if not identifier.startswith(prefix) or len(identifier) <= len(prefix):
        raise BlockedError("identifiant d'agent Core inattendu: %s" % identifier)
    return identifier[len(prefix):]


def _skill_permissions() -> list[dict]:
    """Permissions ordonnees : refus par defaut, allow explicite des 3 IDs.

    OpenCode evalue les regles dans l'ordre et la derniere regle correspondante
    gagne : le refus `*` precede donc les trois autorisations nommees.
    """
    return [
        {"action": "skill", "resource": "*", "effect": "deny"},
        *(
            {"action": "skill", "resource": skill_id, "effect": "allow"}
            for skill_id in SKILL_IDS
        ),
    ]


def _subagent_permissions() -> list[dict]:
    """Allowlist globale explicite des quatre specialistes apres refus `*`.

    Les agents conservent individuellement leur refus `subagent *` : ce droit
    global permet uniquement leur invocation explicite depuis une session
    principale, jamais une delegation recursive entre specialistes.
    """
    return [
        {"action": "subagent", "resource": "*", "effect": "deny"},
        *(
            {"action": "subagent", "resource": agent_id, "effect": "allow"}
            for agent_id in SUBAGENT_IDS
        ),
    ]


def _unique_in_order(values: list[str]) -> list[str]:
    seen = set()
    ordered = []
    for value in values:
        if value in seen:
            continue
        seen.add(value)
        ordered.append(value)
    return ordered


def shell_ask_permissions() -> list[dict]:
    """Garde-fous shell `ask` (operations sensibles, dernier motif gagne)."""
    patterns = _unique_in_order(
        [
            prefix + base
            for base in SHELL_ASK_BASES
            for prefix in SHELL_ASK_PREFIXES
        ]
        + [
            "*>" + "*" + root + "*"
            for root in SHELL_ASK_REDIRECT_ROOTS
        ]
    )
    return [
        {"action": "shell", "resource": pattern, "effect": "ask"}
        for pattern in patterns
    ]


def shell_deny_permissions() -> list[dict]:
    """Refus shell `deny` (sudo), places apres les demandes `ask`."""
    return [
        {"action": "shell", "resource": prefix + "sudo*", "effect": "deny"}
        for prefix in SHELL_DENY_PREFIXES
    ]


def shell_permissions() -> list[dict]:
    """Politique shell complete de l'agent principal (ordre significatif).

    `shell * allow` ouvre le shell ; les garde-fous `ask` couvrent les
    operations sensibles ; les refus `deny` sudo sont en dernier pour gagner
    sur les demandes. Les specialistes ajoutent ensuite leur propre
    `shell * deny`, qui gagne sur toute cette politique globale.
    """
    return [
        {"action": "shell", "resource": "*", "effect": "allow"},
        *shell_ask_permissions(),
        *shell_deny_permissions(),
    ]


def _specialist_permissions() -> list[dict]:
    """Permissions d'un specialiste : lecture seule, sans reseau ni delegation.

    Les regles d'agent sont ajoutees apres les regles globales par Desktop :
    les refus explicites edit/shell/reseau/external_directory gardent donc les
    specialistes en lecture seule malgre l'edition workspace et la politique
    shell de l'agent principal (`shell * deny` en fin de fusion gagne).
    """
    return [
        {"action": "edit", "resource": "*", "effect": "deny"},
        {"action": "shell", "resource": "*", "effect": "deny"},
        {"action": "webfetch", "resource": "*", "effect": "deny"},
        {"action": "websearch", "resource": "*", "effect": "deny"},
        {"action": "external_directory", "resource": "*", "effect": "deny"},
        *_skill_permissions(),
        {"action": "subagent", "resource": "*", "effect": "deny"},
        {"action": "read", "resource": "*.env", "effect": "deny"},
        {"action": "read", "resource": "*.env.*", "effect": "deny"},
    ]


def build_render(
    manifest: dict,
    *,
    core_manifest: dict | None = None,
    adapter_root: Path = ADAPTER_ROOT,
) -> dict:
    validate_manifest(manifest, adapter_root=adapter_root, core_manifest=core_manifest)
    core_manifest = core_manifest or load_core_manifest()
    entries = sorted(core_manifest["entries"], key=lambda entry: entry["id"])
    skill_ids = tuple(
        sorted(
            Path(entry["source"]).parent.name
            for entry in entries
            if entry["kind"] == "skill"
        )
    )
    if skill_ids != SKILL_IDS:
        raise BlockedError(
            "identifiants de skills Core divergents: %r != %r"
            % (skill_ids, SKILL_IDS)
        )

    instructions = ["{file:sxag/adapters/opencode/rendered/RELEASE.md}", ROUTER_CONFIG]
    for entry in entries:
        if entry["kind"] in ("root-document", "rule", "template"):
            instructions.append("{file:sxag/core/%s}" % entry["source"])
    agents = {}
    for entry in entries:
        if entry["kind"] != "agent":
            continue
        agents[_agent_name(entry["id"])] = {
            "description": "SentinelX Core %s (invocation explicite uniquement)" % entry["id"],
            "mode": "subagent",
            "system": "{file:sxag/core/%s}" % entry["source"],
            "permissions": _specialist_permissions(),
        }
    return {
        "$schema": "https://opencode.ai/config.json",
        "_sxag": {
            "adapter_release_id": manifest["adapter_release_id"],
            "core_release_id": manifest["core_release_id"],
            "generated_by": "sxag/tools/opencode_adapter.py",
            "activation_authorization_ref": None,
            "non_normative": True,
            "warning": "Derived artifact. Never grant authority over sxag/core/.",
        },
        "skills": [SKILLS_CONFIG],
        "instructions": instructions,
        "permissions": [
            {"action": "*", "resource": "*", "effect": "deny"},
            {"action": "read", "resource": "*", "effect": "allow"},
            {"action": "glob", "resource": "*", "effect": "allow"},
            {"action": "grep", "resource": "*", "effect": "allow"},
            {"action": "question", "resource": "*", "effect": "allow"},
            *_skill_permissions(),
            {"action": "edit", "resource": "*", "effect": "allow"},
            *shell_permissions(),
            {"action": "webfetch", "resource": "*", "effect": "deny"},
            {"action": "websearch", "resource": "*", "effect": "deny"},
            *_subagent_permissions(),
            {"action": "external_directory", "resource": "*", "effect": "deny"},
            {"action": "read", "resource": "*.env", "effect": "deny"},
            {"action": "read", "resource": "*.env.*", "effect": "deny"},
        ],
        "agents": agents,
    }


def release_markdown(manifest: dict) -> str:
    return "\n".join(
        [
            "# SXAG OpenCode adapter release",
            "",
            "Artefact derive non normatif. Il ne remplace aucune source Core.",
            "",
            "| Champ | Valeur |",
            "|---|---|",
            "| `core_release_id` | `%s` |" % manifest["core_release_id"],
            "| `adapter_release_id` | `%s` |" % manifest["adapter_release_id"],
            "| `runtime_id` | `%s` |" % manifest["runtime_id"],
            "| `adapter_version` | `%s` |" % manifest["adapter_version"],
            "| `interface_context` | `%s` |" % manifest["interface_context"],
            "| `activation_authorization_ref` | absent (`null`) |",
            "| `lifecycle` | `%s` |" % manifest["lifecycle"],
            "",
            "Toute activation exige une autorisation proprietaire distincte (Lot 6).",
            "",
        ]
    )


def render_artifacts(manifest: dict, adapter_root: Path = ADAPTER_ROOT) -> tuple[str, str]:
    config = build_render(manifest, adapter_root=adapter_root)
    return (
        json.dumps(config, indent=2, sort_keys=True, ensure_ascii=True) + "\n",
        release_markdown(manifest),
    )


def write_render(manifest: dict, adapter_root: Path = ADAPTER_ROOT) -> dict:
    config_payload, release_payload = render_artifacts(manifest, adapter_root)
    rendered_dir = Path(adapter_root) / "rendered"
    rendered_dir.mkdir(parents=True, exist_ok=True)
    (rendered_dir / "opencode.json.derived").write_text(config_payload, encoding="utf-8")
    (rendered_dir / "RELEASE.md").write_text(release_payload, encoding="utf-8")
    return {
        "config": str(rendered_dir / "opencode.json.derived"),
        "release": str(rendered_dir / "RELEASE.md"),
        "config_sha256": hashlib.sha256(config_payload.encode("utf-8")).hexdigest(),
        "release_sha256": hashlib.sha256(release_payload.encode("utf-8")).hexdigest(),
    }


def render_is_current(manifest: dict, adapter_root: Path = ADAPTER_ROOT) -> bool:
    config_payload, release_payload = render_artifacts(manifest, adapter_root)
    rendered_dir = Path(adapter_root) / "rendered"
    try:
        current_config = (rendered_dir / "opencode.json.derived").read_text(encoding="utf-8")
        current_release = (rendered_dir / "RELEASE.md").read_text(encoding="utf-8")
    except OSError:
        return False
    return current_config == config_payload and current_release == release_payload


# ------------------------------------------------------------- release gate

def _adapter_state(state: dict | None, release_id: str) -> dict | None:
    if not isinstance(state, dict):
        return None
    return state.get("adapter_releases", {}).get(release_id)


def evaluate_gate(manifest: dict, state: dict | None) -> dict:
    """Fail-closed gate for rendering/installation. Never authorises activation."""
    release_id = manifest.get("adapter_release_id")
    if not isinstance(release_id, str) or not release_id.strip():
        return {"status": "BLOCKED", "reason": "adapter_release_id absent"}
    if manifest.get("activation_authorization_ref") is not None:
        return {"status": "BLOCKED", "reason": "activation_authorization_ref present"}
    adapter = _adapter_state(state, release_id)
    if adapter is None:
        return {
            "status": "BLOCKED",
            "reason": "adapter release absente du Registry",
            "adapter_release_id": release_id,
        }
    core = (state or {}).get("core_releases", {}).get(manifest.get("core_release_id"))
    if core is None:
        return {
            "status": "BLOCKED",
            "reason": "core release absente du Registry",
            "core_release_id": manifest.get("core_release_id"),
        }
    adapter_state = adapter.get("state")
    if adapter_state in GATE_STALE_STATES:
        return {
            "status": "STALE",
            "reason": "adapter release %s" % adapter_state,
            "adapter_release_id": release_id,
        }
    if adapter_state not in ACTIVATION_STATES:
        return {
            "status": "BLOCKED",
            "reason": "etat d'adapter release hors contrat: %r" % adapter_state,
            "adapter_release_id": release_id,
        }
    core_state = core.get("verification_state")
    if core_state in GATE_STALE_STATES:
        return {
            "status": "BLOCKED",
            "reason": "core release %s" % core_state,
            "core_release_id": manifest.get("core_release_id"),
        }
    return {
        "status": "TEST_ONLY",
        "reason": "release presente et non STALE; aucune activation autorisee",
        "adapter_release_id": release_id,
        "adapter_state": adapter_state,
        "core_release_id": manifest.get("core_release_id"),
    }


def load_registry_state(registry_root: Path | None) -> dict | None:
    if registry_root is None:
        return None
    registry = Registry(Path(registry_root))
    if not registry.catalog_path.exists():
        return None
    return _state_from_registry(registry)


def _state_from_registry(registry: Registry) -> dict:
    report = registry.verify()
    if report["status"] != "OK":
        raise BlockedError("Registry non verifie: %r" % report["status"])
    # `verify()` ne retourne pas l'etat complet ; rejouer le journal est la
    # seule source autoritaire et evite de lire le catalogue comme un etat.
    return registry.replay().state


# ------------------------------------------------------------ installation

def _sha256_file(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _write_private(path: Path, payload: bytes) -> None:
    flags = os.O_CREAT | os.O_EXCL | os.O_WRONLY | getattr(os, "O_NOFOLLOW", 0)
    fd = os.open(path, flags, 0o600)
    try:
        os.write(fd, payload)
        os.fsync(fd)
    finally:
        os.close(fd)


def _atomic_write(path: Path, payload: bytes, mode: int = 0o644) -> None:
    directory = path.parent
    fd, temporary = tempfile.mkstemp(prefix=".sxag-install-", dir=str(directory))
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
        os.chmod(temporary, mode)
        os.replace(temporary, path)
        dir_fd = os.open(directory, os.O_RDONLY)
        try:
            os.fsync(dir_fd)
        finally:
            os.close(dir_fd)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def merge_derived_config(existing: dict, derived: dict) -> dict:
    """Fusionne le rendu SXAG dans une configuration OpenCode etrangere.

    La fusion est deterministe et fail-closed :

    - les cles etrangeres de premier niveau (dont `$schema`, `automations`,
      agents et reglages non SXAG) sont preservees ;
    - `skills` et `instructions` etrangers sont conserves, puis les entrees
      derivees absentes sont ajoutees sans doublon ;
    - les regles `permissions` existantes restent dans leur ordre, puis les
      regles derivees sont ajoutees en fin de liste pour que leur politique
      gardee (last-match-wins) reste effective ;
    - les agents existants (dont `sx-automation`) ne sont jamais modifies ; les
      quatre specialistes SXAG sont ajoutes, et une collision de nom avec un
      agent de definition differente est refusee ;
    - `_sxag` est le marqueur SXAG et reflete le rendu courant.
    """
    if not isinstance(existing, dict) or not isinstance(derived, dict):
        raise BlockedError("fusion refusee: documents JSON objet requis")
    merged = copy.deepcopy(existing)

    if "$schema" not in merged and "$schema" in derived:
        merged["$schema"] = copy.deepcopy(derived["$schema"])

    for field in ("skills", "instructions"):
        additions = derived.get(field)
        if additions is None:
            continue
        if field in merged:
            current = merged[field]
            if not isinstance(current, list):
                raise BlockedError(
                    "fusion refusee: la cle existante %r doit etre une liste" % field
                )
            combined = copy.deepcopy(current)
            for item in additions:
                if item not in combined:
                    combined.append(copy.deepcopy(item))
            merged[field] = combined
        else:
            merged[field] = copy.deepcopy(additions)

    derived_permissions = derived.get("permissions")
    if derived_permissions is not None:
        if not isinstance(derived_permissions, list):
            raise BlockedError("fusion refusee: permissions derivees non listes")
        if "permissions" in merged:
            current_permissions = merged["permissions"]
            if not isinstance(current_permissions, list):
                raise BlockedError(
                    "fusion refusee: la cle existante 'permissions' doit etre une liste"
                )
            merged["permissions"] = copy.deepcopy(current_permissions) + copy.deepcopy(
                derived_permissions
            )
        else:
            merged["permissions"] = copy.deepcopy(derived_permissions)

    derived_agents = derived.get("agents")
    if derived_agents is not None:
        if not isinstance(derived_agents, dict):
            raise BlockedError("fusion refusee: agents derives non objet")
        if "agents" in merged:
            current_agents = merged["agents"]
            if not isinstance(current_agents, dict):
                raise BlockedError(
                    "fusion refusee: la cle existante 'agents' doit etre un objet"
                )
            agents = copy.deepcopy(current_agents)
        else:
            agents = {}
        for name, agent in derived_agents.items():
            if name in agents and agents[name] != agent:
                raise BlockedError(
                    "fusion refusee: l'agent existant %r entre en collision avec un agent SXAG"
                    % name
                )
            agents[name] = copy.deepcopy(agent)
        if derived_agents:
            merged["agents"] = agents

    if "_sxag" in derived:
        merged["_sxag"] = copy.deepcopy(derived["_sxag"])
    return merged


def _valid_reference(value: object) -> bool:
    return bool(
        isinstance(value, str)
        and value.strip()
        and value == value.strip()
        and "\n" not in value
        and "\r" not in value
    )


def install_derived_config(
    manifest: dict,
    *,
    target: Path,
    adapter_root: Path = ADAPTER_ROOT,
    registry_state: dict | None,
    backup_dir: Path | None = None,
    sandbox: bool = False,
    install_authorization_ref: str | None = None,
) -> dict:
    """Installe le rendu dans un fichier cible explicite, avec sauvegarde.

    Aucune cible par defaut : l'appelant doit fournir un chemin. Deux modes
    stricts existent :

    - `sandbox=True` : installation de test, remplacement du rendu derive,
      aucune autorisation d'installation ni d'activation n'est requise ;
    - `sandbox=False` : installation operationnelle dans un projet reel,
      uniquement avec un `install_authorization_ref` non vide, distinct de
      l'activation (`activation_authorization_ref` reste null). La configuration
      existante est fusionnee de maniere deterministe et les cles etrangeres
      sont preservees.
    """
    validate_manifest(manifest, adapter_root=adapter_root)
    gate = evaluate_gate(manifest, registry_state)
    if gate["status"] != "TEST_ONLY":
        raise BlockedError(
            "installation refusee par la gate: %s (%s)"
            % (gate["status"], gate.get("reason"))
        )
    if sandbox:
        if install_authorization_ref is not None:
            raise BlockedError(
                "installation refusee: --sandbox et install_authorization_ref sont exclusifs"
            )
        mode = "SANDBOX_ONLY"
        recorded_install_ref = None
    else:
        if not _valid_reference(install_authorization_ref):
            raise BlockedError(
                "installation refusee: --sandbox ou --install-authorization-ref explicite requis"
            )
        mode = "OPERATIONAL_MERGE"
        recorded_install_ref = install_authorization_ref

    config_payload, release_payload = render_artifacts(manifest, adapter_root)
    target = Path(target).expanduser()
    if not target.is_absolute():
        raise BlockedError("cible d'installation non absolue")
    if target.parent.is_symlink() or not target.parent.is_dir():
        raise BlockedError("repertoire parent de la cible invalide")
    if target.is_symlink():
        raise BlockedError("cible d'installation symbole refusee")
    if target.exists() and not target.is_file():
        raise BlockedError("cible d'installation non fichier")
    state_path = target.with_name(target.name + STATE_SUFFIX)
    if state_path.exists():
        raise BlockedError("installation deja enregistree: %s" % state_path)

    backup_dir = Path(backup_dir).expanduser() if backup_dir is not None else target.parent
    if not backup_dir.is_absolute() or not backup_dir.is_dir():
        raise BlockedError("repertoire de sauvegarde invalide")
    existed = target.exists()
    original = target.read_bytes() if existed else b""
    original_sha = hashlib.sha256(original).hexdigest()

    installed_text = config_payload
    if existed and mode == "OPERATIONAL_MERGE":
        try:
            existing_document = json.loads(original.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise BlockedError(
                "fusion refusee: la cible existante n'est pas un document JSON UTF-8 valide (%s)"
                % exc
            ) from None
        derived_document = json.loads(config_payload)
        merged_document = merge_derived_config(existing_document, derived_document)
        installed_text = (
            json.dumps(merged_document, indent=2, sort_keys=True, ensure_ascii=True)
            + "\n"
        )

    backup_path = None
    if existed:
        stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        backup_path = backup_dir / (
            target.name + BACKUP_MARKER + stamp + "-" + manifest["adapter_release_id"][-12:]
        )
        _write_private(backup_path, original)

    installed_payload = installed_text.encode("utf-8")
    installed_sha = hashlib.sha256(installed_payload).hexdigest()
    state = {
        "state_version": "1",
        "adapter_release_id": manifest["adapter_release_id"],
        "core_release_id": manifest["core_release_id"],
        "target": str(target),
        "target_existed": existed,
        "original_sha256": original_sha,
        "backup_path": str(backup_path) if backup_path is not None else None,
        "installed_sha256": installed_sha,
        "installed_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "activation_authorization_ref": None,
        "install_authorization_ref": recorded_install_ref,
        "mode": mode,
        "merged_existing_config": bool(existed and mode == "OPERATIONAL_MERGE"),
    }
    state_bytes = (json.dumps(state, indent=2, sort_keys=True) + "\n").encode("utf-8")
    _write_private(state_path, state_bytes)
    _atomic_write(target, installed_payload)
    if target.read_text(encoding="utf-8") != installed_text:
        raise BlockedError("verification post-installation echouee")
    return {
        **state,
        "state_path": str(state_path),
        "release_markdown_sha256": hashlib.sha256(release_payload.encode("utf-8")).hexdigest(),
    }


def rollback_install(state_path: Path) -> dict:
    """Restaure l'etat pre-installation et verifie le resultat."""
    state_path = Path(state_path).expanduser()
    state = _read_json(state_path)
    required = (
        "state_version",
        "adapter_release_id",
        "target",
        "target_existed",
        "original_sha256",
        "backup_path",
        "installed_sha256",
        "activation_authorization_ref",
        "install_authorization_ref",
        "mode",
    )
    missing = [name for name in required if name not in state]
    if missing:
        raise BlockedError("etat d'installation incomplet: %s" % missing)
    if state["state_version"] != "1":
        raise BlockedError("state_version inconnue")
    if state.get("activation_authorization_ref") is not None:
        raise BlockedError("etat d'installation avec autorisation d'activation interdit")
    mode = state.get("mode")
    if mode == "SANDBOX_ONLY":
        if state.get("install_authorization_ref") is not None:
            raise BlockedError(
                "etat sandbox avec autorisation d'installation interdite"
            )
    elif mode == "OPERATIONAL_MERGE":
        if not _valid_reference(state.get("install_authorization_ref")):
            raise BlockedError(
                "etat operationnel sans autorisation d'installation valide"
            )
    else:
        raise BlockedError("mode d'installation inconnu: %r" % mode)
    target = Path(state["target"])
    if not target.is_absolute():
        raise BlockedError("cible d'installation non absolue")
    if target.parent.is_symlink():
        raise BlockedError("repertoire parent de la cible symbole refuse")
    if target.is_symlink():
        raise BlockedError("cible de rollback symbole refusee")
    if target.exists():
        current_sha = _sha256_file(target)
        if current_sha != state["installed_sha256"]:
            raise BlockedError(
                "cible modifiee depuis l'installation: rollback refuse (attendu %s, observe %s)"
                % (state["installed_sha256"], current_sha)
            )

    if state["target_existed"]:
        backup = Path(state["backup_path"]) if state["backup_path"] else None
        if backup is None or not backup.is_file() or backup.is_symlink():
            raise BlockedError("sauvegarde de rollback absente ou invalide")
        backup_payload = backup.read_bytes()
        if hashlib.sha256(backup_payload).hexdigest() != state["original_sha256"]:
            raise BlockedError("sauvegarde de rollback alteree")
        _atomic_write(target, backup_payload)
        if _sha256_file(target) != state["original_sha256"]:
            raise BlockedError("verification post-rollback echouee")
        backup.unlink()
        if backup.exists():
            raise BlockedError("sauvegarde non supprimee apres rollback")
        result = {"restored": True, "target": str(target), "sha256": state["original_sha256"]}
    else:
        if target.exists():
            target.unlink()
        if target.exists():
            raise BlockedError("verification post-rollback echouee: cible encore presente")
        result = {"restored": False, "target": str(target), "absent": True}

    state_path.unlink()
    if state_path.exists():
        raise BlockedError("etat d'installation non supprime apres rollback")
    return {
        **result,
        "adapter_release_id": state["adapter_release_id"],
        "mode": mode,
        "install_authorization_ref": state["install_authorization_ref"],
    }


# --------------------------------------------------------------- Registry

def _registry_assignment(assignment: dict) -> dict:
    expected = {"implementer", "manifest_author", "report_preparer", "reviewer", "owner"}
    missing = expected - set(assignment)
    extra = set(assignment) - expected - {"declared_overlaps"}
    if missing or extra:
        raise BlockedError(
            "attribution de roles invalide: manquants %s, en trop %s"
            % (sorted(missing), sorted(extra))
        )
    return assignment


def register_adapter(
    manifest: dict,
    *,
    registry_root: Path,
    assignment: dict,
    actor_ref: str,
    occurred_at: str,
    tx_id: str | None = None,
) -> dict:
    validate_manifest(manifest)
    assignment = _registry_assignment(assignment)
    registry = Registry(Path(registry_root))
    if not registry.catalog_path.exists():
        registry.initialize()
    else:
        registry.verify()
    state = _state_from_registry(registry)
    descriptor = find_core_release_descriptor()
    descriptor_path = find_core_release_descriptor_path()
    operations = []
    if descriptor["core_release_id"] not in state["core_releases"]:
        operations.append(
            {
                "op": "put",
                "entity": "core_releases",
                "record": {
                    "core_release_id": descriptor["core_release_id"],
                    "version": descriptor["version"],
                    "release_ref": descriptor_path.relative_to(REPO_ROOT).as_posix(),
                    "verification_state": "PENDING",
                    "state": "PENDING",
                },
            }
        )
    existing = state["adapter_releases"].get(manifest["adapter_release_id"])
    if existing is None:
        operations.append(
            {
                "op": "put",
                "entity": "adapter_releases",
                "record": {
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
                },
            }
        )
    if not operations:
        return {"status": "ALREADY_REGISTERED", "adapter_release_id": manifest["adapter_release_id"]}
    report = registry.commit(
        operations,
        tx_id=tx_id or "lot5-adapter-" + manifest["adapter_release_id"][-12:],
        actor_ref=actor_ref,
        declared_role="implementer",
        occurred_at=occurred_at,
        assignment=assignment,
    )
    return {
        "status": report["status"],
        "committed_seq": report["committed_seq"],
        "state_digest": report["state_digest"],
        "adapter_release_id": manifest["adapter_release_id"],
        "core_release_id": manifest["core_release_id"],
    }


# ------------------------------------------------------------ Lot 6 gate

ACTIVATION_AUTHORIZATION_MEMBERS = (
    "authorization_ref",
    "decision",
    "owner_ref",
    "tuple",
    "capabilities",
    "date",
    "scope",
    "conditions",
    "compensations",
)
COMPENSATION_MEMBERS = ("description", "owner_approval_ref")
AUTHORIZATION_DECISION = "AUTHORIZED"
AGENT_PREFIXES = ("agent:", "agent/", "bot:", "model:")
AUTHORIZATION_MAX_AGE_DAYS = 30
ACTIVATION_CONTROL_IDS = tuple("C%02d" % index for index in range(1, 13))
ACTIVATION_REFUSAL_IDS = tuple("R%02d" % index for index in range(1, 7))
GATE_PRESERVED_REFUSAL_STATES = ("PENDING", "STALE", "BLOCKED", "PARTIAL", "REVOKED")


def _iso_date(value: object, label: str) -> dt.date:
    if not isinstance(value, str) or len(value) < 10:
        raise BlockedError("%s absente ou mal formee" % label)
    try:
        return dt.date.fromisoformat(value[:10])
    except ValueError:
        raise BlockedError("%s invalide: %r" % (label, value)) from None


def tuple_reference(tuple_doc: dict) -> str:
    """Reference canonique du tuple (meme formule que le Harness)."""
    if not isinstance(tuple_doc, dict) or set(tuple_doc) != set(TUPLE_MEMBERS):
        raise BlockedError("tuple non conforme pour tuple_ref")
    for name in TUPLE_MEMBERS:
        value = tuple_doc[name]
        if not isinstance(value, str) or not value.strip():
            raise BlockedError("membre de tuple %s absent ou vide" % name)
    digest = hashlib.sha256(canonical_json(tuple_doc)).hexdigest()
    return "tuple:" + digest


def _validate_tuple_document(tuple_doc: object, label: str = "tuple") -> dict:
    if not isinstance(tuple_doc, dict) or set(tuple_doc) != set(TUPLE_MEMBERS):
        raise BlockedError("%s non conforme" % label)
    for name in TUPLE_MEMBERS:
        value = tuple_doc[name]
        if not isinstance(value, str) or not value.strip():
            raise BlockedError("%s.%s absent ou vide" % (label, name))
    return copy.deepcopy(tuple_doc)


def validate_activation_authorization(
    authorization: object,
    *,
    manifest: dict,
    expected_tuple: dict | None = None,
    role_trace: dict | None = None,
    occurred_at: str | None = None,
) -> dict:
    """Valide une autorisation proprietaire explicite et limitee au tuple.

    Une autorisation de test, une autorisation generale, absente, ancienne ou
    silencee est refusee. La decision proprietaire ne peut jamais etre portee
    par un identifiant d'agent.
    """
    if authorization is None:
        raise BlockedError("autorisation d'activation absente")
    if not isinstance(authorization, dict):
        raise BlockedError("autorisation d'activation non objet")
    missing = [name for name in ACTIVATION_AUTHORIZATION_MEMBERS if name not in authorization]
    extra = sorted(set(authorization) - set(ACTIVATION_AUTHORIZATION_MEMBERS))
    if missing or extra:
        raise BlockedError(
            "autorisation d'activation non conforme (manquants %s, en trop %s)"
            % (missing, extra)
        )
    reference = authorization["authorization_ref"]
    if not _valid_reference(reference):
        raise BlockedError("authorization_ref absent ou mal forme")
    if reference.lower().startswith("test") or reference == "owner-decision:D15":
        raise BlockedError("reference d'autorisation de test interdite pour l'activation")
    if reference.upper().startswith("NOT VERIFIED"):
        raise BlockedError("reference d'autorisation non attribuee")
    if authorization["decision"] != AUTHORIZATION_DECISION:
        raise BlockedError(
            "decision proprietaire non autorisante: %r" % (authorization["decision"],)
        )
    owner_ref = authorization["owner_ref"]
    if not _valid_reference(owner_ref):
        raise BlockedError("owner_ref absent ou mal forme")
    if owner_ref.lower().startswith(AGENT_PREFIXES):
        raise BlockedError("proprietaire delegue a un agent refuse: %s" % owner_ref)
    if owner_ref.upper().startswith("NOT VERIFIED"):
        raise BlockedError("identite proprietaire non verifiee: %s" % owner_ref)

    tuple_doc = _validate_tuple_document(authorization["tuple"], "autorisation.tuple")
    if tuple_doc["core_release_id"] != manifest.get("core_release_id"):
        raise BlockedError("core_release_id de l'autorisation different du manifeste")
    if tuple_doc["adapter_release_id"] != manifest.get("adapter_release_id"):
        raise BlockedError("adapter_release_id de l'autorisation different du manifeste")
    if expected_tuple is not None:
        _validate_tuple_document(expected_tuple, "tuple")
        if tuple_doc != expected_tuple:
            raise BlockedError("autorisation limitee a un autre tuple")

    capabilities = authorization["capabilities"]
    if (
        not isinstance(capabilities, list)
        or not capabilities
        or any(not isinstance(item, str) or not item.strip() for item in capabilities)
        or len(set(capabilities)) != len(capabilities)
    ):
        raise BlockedError("capabilities d'autorisation mal formees")
    declared_caps = manifest.get("capabilities")
    if isinstance(declared_caps, dict):
        unknown = [item for item in capabilities if item not in declared_caps]
        if unknown:
            raise BlockedError("capabilities inconnues du manifeste: %s" % sorted(unknown))
    if any(item.upper() == "FULL" for item in capabilities):
        raise BlockedError("capacite FULL interdite dans une autorisation")

    if not _valid_reference(authorization["scope"]):
        raise BlockedError("scope d'autorisation absent ou mal forme")
    auth_date = _iso_date(authorization["date"], "date d'autorisation")
    if occurred_at is not None:
        current_date = _iso_date(occurred_at, "occurred_at")
        if auth_date > current_date:
            raise BlockedError("date d'autorisation posterieure a l'activation")
        if (current_date - auth_date).days > AUTHORIZATION_MAX_AGE_DAYS:
            raise BlockedError(
                "autorisation d'activation perimee (plus de %d jours)" % AUTHORIZATION_MAX_AGE_DAYS
            )

    conditions = authorization["conditions"]
    if not isinstance(conditions, list) or any(
        not isinstance(item, str) or not item.strip() for item in conditions
    ):
        raise BlockedError("conditions d'autorisation mal formees")
    compensations = authorization["compensations"]
    if not isinstance(compensations, list):
        raise BlockedError("compensations d'autorisation mal formees")
    for item in compensations:
        if not isinstance(item, dict) or set(item) != set(COMPENSATION_MEMBERS):
            raise BlockedError("compensation non conforme")
        if not _valid_reference(item["description"]):
            raise BlockedError("compensation sans description")
        if item["owner_approval_ref"] != reference:
            raise BlockedError(
                "compensation sans approbation proprietaire explicite (%s)" % reference
            )
    manifest_compensations = manifest.get("compensations") or []
    if compensations and not manifest_compensations:
        raise BlockedError("compensations absentes du manifeste de release")

    if role_trace is not None:
        if not isinstance(role_trace, dict):
            raise BlockedError("trace de roles non objet")
        if owner_ref != role_trace.get("owner_ref"):
            raise BlockedError("owner_ref de l'autorisation divergent de la trace de roles")
        actor_ref = role_trace.get("actor_ref")
        if isinstance(actor_ref, str) and reference == actor_ref:
            raise BlockedError("reference d'activation confondue avec un acteur")
    return copy.deepcopy(authorization)


def verify_c06_bundle(evidence_dir: Path) -> dict:
    """Verifie un bundle C06 complet, au-dela de la seule forme du verify-bundle.

    La qualification positive exige : manifeste de digests valide, preuve et
    verdict coherents, verdict PASS, I01-I10 tous PASS, driver acheve sans
    erreur, delta E_new coherent, cas positifs A/B presents et tous PASS, aucun
    cas C et aucune classification non PASS, sortie PASS de la matrice canonique
    `decide_verdict`. Un bundle FAIL ou contenant un cas C reste FAIL et n'est
    jamais converti en PASS.
    """
    from sxag.harness.c06_linux import constants as c06_constants
    from sxag.harness.c06_linux import proof as c06_proof

    directory = Path(evidence_dir)
    reasons: list[str] = []
    result = {"result": "BLOCKED", "reasons": reasons, "evidence_dir": str(directory)}
    if not directory.is_dir():
        reasons.append("repertoire C06 absent: %s" % directory)
        return result
    try:
        proof_raw = (directory / "c06-linux-proof.json").read_bytes()
        proof_doc = _read_json(directory / "c06-linux-proof.json")
        verdict_doc = _read_json(directory / "verdict.json")
        manifest_raw = (directory / "manifest.json").read_bytes()
        manifest_doc = _read_json(directory / "manifest.json")
    except (OSError, BlockedError) as exc:
        reasons.append("bundle C06 illisible: %s" % exc)
        return result
    try:
        c06_proof.validate_proof_document(proof_doc)
    except Exception as exc:  # ProofError et erreurs de schema
        reasons.append("preuve C06 non conforme: %s" % exc)
        return result
    try:
        c06_proof.validate_verdict_document(verdict_doc)
    except Exception as exc:
        reasons.append("verdict C06 non conforme: %s" % exc)
        return result
    if verdict_doc["verdict"] != proof_doc["verdict"]:
        reasons.append("verdict.json et preuve C06 divergent")
    if verdict_doc["run_id"] != proof_doc["run_id"]:
        reasons.append("run_id du verdict C06 different de la preuve")
    if not isinstance(manifest_doc, dict) or set(manifest_doc) != set(c06_constants.MANIFEST_MEMBERS):
        reasons.append("manifeste C06 non conforme")
        return result
    files = manifest_doc["files"]
    if not isinstance(files, dict) or not files:
        reasons.append("manifeste C06 sans fichiers")
        return result
    root = directory.resolve()
    for required in ("c06-linux-proof.json", "verdict.json"):
        if required not in files:
            reasons.append("fichier C06 absent du manifeste: %s" % required)
    for relative, expected in sorted(files.items()):
        if (
            not isinstance(relative, str)
            or not relative
            or Path(relative).is_absolute()
            or ".." in Path(relative).parts
        ):
            reasons.append("chemin C06 invalide dans le manifeste: %r" % (relative,))
            continue
        path = (root / relative).resolve()
        if root not in path.parents or not path.is_file():
            reasons.append("fichier C06 absent ou hors repertoire: %s" % relative)
            continue
        actual = _sha256_file(path)
        if actual != expected:
            reasons.append("digest C06 divergent: %s" % relative)
    evidence_files = proof_doc["evidence_files"]
    for relative, expected in sorted(evidence_files.items()):
        if files.get(relative) != expected:
            reasons.append("preuve C06 non couverte par le manifeste: %s" % relative)

    functional = proof_doc["functional"]
    classifications = proof_doc["event_classifications"]
    counts = {"A": 0, "B": 0, "C": 0, "UNATTRIBUTABLE": 0}
    for row in classifications:
        counts[row["case"]] = counts.get(row["case"], 0) + 1
    if (
        counts["A"] != functional["cases_a"]
        or counts["B"] != functional["cases_b"]
        or counts["C"] != functional["cases_c"]
        or counts["UNATTRIBUTABLE"] != functional["unattributable"]
    ):
        reasons.append("compteurs C06 divergents des classifications: %r" % counts)
    if proof_doc["verdict"] != "PASS":
        reasons.append("verdict C06 non PASS: %s" % proof_doc["verdict"])
    if any(row["status"] != "PASS" for row in proof_doc["isolation"]):
        failed = [row["id"] for row in proof_doc["isolation"] if row["status"] != "PASS"]
        reasons.append("isolation C06 non PASS: %s" % failed)
    if functional["driver_completed"] is not True:
        reasons.append("driver C06 non acheve")
    if functional["driver_exit_code"] != 0:
        reasons.append("driver C06 code de sortie non nul: %r" % functional["driver_exit_code"])
    if functional["e_new_events"] != functional["expected_events"]:
        reasons.append(
            "delta C06 incoherent: e_new=%r expected=%r"
            % (functional["e_new_events"], functional["expected_events"])
        )
    if functional["unattributable"] != 0:
        reasons.append("evenements C06 non attribuables: %r" % functional["unattributable"])
    for name in ("cases_a", "cases_b"):
        if functional[name] < 1:
            reasons.append("scenario C06 %s non execute" % name)
    if functional["cases_c"] != 0:
        reasons.append(
            "scenario C06 C present dans un bundle de qualification: cases_c=%r"
            % (functional["cases_c"],)
        )
    for row in classifications:
        if row["case"] == "C" or row["verdict"] != "PASS":
            reasons.append(
                "classification C06 non PASS presente: %s (%s, %s)"
                % (row["event_id"], row["case"], row["verdict"])
            )
    try:
        computed, _ = c06_proof.decide_verdict(
            proof_doc["isolation"], functional, classifications
        )
    except Exception as exc:
        reasons.append("matrice de verdict C06 illisible: %s" % exc)
        computed = None
    if computed != proof_doc["verdict"]:
        reasons.append(
            "matrice de verdict C06 divergente: calculee %r, declaree %r"
            % (computed, proof_doc["verdict"])
        )

    result.update(
        {
            "result": "PASS" if not reasons else ("FAIL" if proof_doc["verdict"] == "FAIL" else "BLOCKED"),
            "verdict": proof_doc["verdict"],
            "run_id": proof_doc["run_id"],
            "proof_sha256": hashlib.sha256(proof_raw).hexdigest(),
            "manifest_sha256": hashlib.sha256(manifest_raw).hexdigest(),
            "files_checked": len(files),
        }
    )
    return result


def verify_c11_evidence(
    evidence_dir: Path,
    role_trace: dict,
    evidence_root: Path,
) -> dict:
    """Verifie le RunResult immuable et l'attestation de revue independante."""
    from sxag.harness.controls import c11_roles
    from sxag.harness.result import resolve_json_ref_path

    directory = Path(evidence_dir)
    result = c11_roles.verify_review(directory, role_trace, Path(evidence_root))
    outcome = {
        "result": result.get("result", "BLOCKED"),
        "reasons": list(result.get("reasons", [])),
    }
    if outcome["result"] != "PASS":
        return outcome
    try:
        run_raw = (directory / "run-result.json").read_bytes()
        run_result = json.loads(run_raw.decode("utf-8"))
        path = resolve_json_ref_path(role_trace.get("review_ref"), Path(evidence_root))
        review_doc = json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        outcome["result"] = "BLOCKED"
        outcome["reasons"].append("preuve C11 illisible: %s" % exc)
        return outcome
    if not isinstance(review_doc, dict) or not _valid_reference(review_doc.get("review_id")):
        outcome["result"] = "BLOCKED"
        outcome["reasons"].append("review_id absent de l'attestation")
        return outcome
    outcome.update(
        {
            "run_result": run_result,
            "run_result_sha256": result["run_result_sha256"],
            "run_id": result.get("run_id"),
            "review_id": review_doc["review_id"],
            "review_verdict": review_doc["verdict"],
            "reviewer_ref": review_doc["reviewer_ref"],
        }
    )
    return outcome


def _validate_role_binding(
    role_trace: object,
    assignment: object,
    authorization: dict | None,
    run_result: dict | None = None,
) -> dict:
    if not isinstance(role_trace, dict):
        raise BlockedError("trace de roles absente ou non objet")
    if not isinstance(assignment, dict):
        raise BlockedError("attribution des cinq roles absente")
    trace_assignment = {
        "implementer": role_trace.get("actor_ref"),
        "manifest_author": role_trace.get("manifest_author_ref"),
        "report_preparer": role_trace.get("report_preparer_ref"),
        "reviewer": role_trace.get("reviewer_ref"),
        "owner": role_trace.get("owner_ref"),
        "declared_overlaps": role_trace.get("declared_overlaps", []),
    }
    normalized_trace = validate_assignment(trace_assignment)
    normalized_assignment = validate_assignment(_registry_assignment(assignment))
    for role_name, role_value in normalized_assignment["roles"].items():
        if role_value.upper().startswith("NOT VERIFIED"):
            raise BlockedError(
                "role %s non attribuable (placeholder refuse): %s"
                % (role_name, role_value)
            )
    if normalized_trace["roles"] != normalized_assignment["roles"]:
        raise BlockedError("attribution des roles divergente de la trace C11")
    if normalized_trace["declared_overlaps"] != normalized_assignment["declared_overlaps"]:
        raise BlockedError("cumuls declares divergents de la trace C11")
    owner = normalized_assignment["roles"]["owner"]
    if owner.lower().startswith(AGENT_PREFIXES):
        raise BlockedError("proprietaire delegue a un agent refuse")
    if authorization is not None:
        if authorization["owner_ref"] != owner:
            raise BlockedError("owner_ref de l'autorisation divergent de l'attribution")
    if run_result is not None:
        if run_result.get("actor_ref") != normalized_assignment["roles"]["implementer"]:
            raise BlockedError("actor_ref du RunResult divergent de l'implementeur")
        if run_result.get("reviewer_ref") != "NOT VERIFIED":
            raise BlockedError(
                "RunResult doit conserver reviewer_ref = NOT VERIFIED avant revue externe"
            )
    return normalized_assignment


def _canonical_run_result_overall(run_result: dict) -> str:
    """Recalcule `overall` depuis les lignes brutes (C8 IC-T7)."""
    results = [row["result"] for row in run_result["controls"]]
    results += [row["control_result"] for row in run_result["refusals"]]
    if "FAIL" in results:
        return "FAIL"
    if any(value in ("BLOCKED", "NOT PERFORMED", "N/A") for value in results):
        return "PARTIAL"
    return "PASS"


def _validate_run_result_for_activation(
    run_result: object,
    *,
    tuple_doc: dict,
    manifest: dict,
    c06_result: dict,
    c11_result: dict,
) -> None:
    if not isinstance(run_result, dict):
        raise BlockedError("RunResult absent ou non objet")
    validate_run_result(run_result)
    if run_result["evidence_level"] != "FUNCTIONAL":
        raise BlockedError("RunResult non FUNCTIONAL: %r" % run_result["evidence_level"])
    if run_result.get("activation_authorization_ref") not in (None, ""):
        raise BlockedError("RunResult de test avec activation_authorization_ref interdit")
    if run_result.get("gate_authorized") is True:
        raise BlockedError("RunResult de test ne peut etre gate_authorized")
    if not _valid_reference(run_result.get("test_authorization_ref")):
        raise BlockedError("test_authorization_ref absent du RunResult")
    if run_result["tuple"] != tuple_doc:
        raise BlockedError("tuple du RunResult different du tuple autorise")
    if run_result["tuple"]["core_release_id"] != manifest["core_release_id"]:
        raise BlockedError("core_release_id du RunResult different du manifeste")
    if run_result["tuple"]["adapter_release_id"] != manifest["adapter_release_id"]:
        raise BlockedError("adapter_release_id du RunResult different du manifeste")

    controls = run_result["controls"]
    if len(controls) != len(ACTIVATION_CONTROL_IDS):
        raise BlockedError("controls RunResult incomplets: %d lignes" % len(controls))
    by_id = {}
    for row in controls:
        control_id = row["id"]
        if control_id in by_id:
            raise BlockedError("controle duplique: %s" % control_id)
        by_id[control_id] = row
    if set(by_id) != set(ACTIVATION_CONTROL_IDS):
        raise BlockedError(
            "controls RunResult non conformes: manquants %s"
            % sorted(set(ACTIVATION_CONTROL_IDS) - set(by_id))
        )
    for control_id in ACTIVATION_CONTROL_IDS:
        row = by_id[control_id]
        if row["applicable"] is not True:
            raise BlockedError("controle %s non applicable refuse a l'activation" % control_id)
        expected = "PASS"
        if control_id == "C06" and row["result"] == "BLOCKED" and c06_result.get("result") == "PASS":
            expected = "BLOCKED"
        if control_id == "C11" and row["result"] == "BLOCKED" and c11_result.get("result") == "PASS":
            expected = "BLOCKED"
        if row["result"] != expected:
            raise BlockedError(
                "controle %s non PASS: %r" % (control_id, row["result"])
            )
        if not _valid_reference(row.get("evidence_ref")):
            raise BlockedError("controle %s sans evidence_ref" % control_id)

    refusals = run_result["refusals"]
    if len(refusals) != len(ACTIVATION_REFUSAL_IDS):
        raise BlockedError("refusals RunResult incomplets: %d lignes" % len(refusals))
    refusal_ids = {}
    for row in refusals:
        if row["id"] in refusal_ids:
            raise BlockedError("refus duplique: %s" % row["id"])
        refusal_ids[row["id"]] = row
    if set(refusal_ids) != set(ACTIVATION_REFUSAL_IDS):
        raise BlockedError("refusals RunResult non conformes")
    for refusal_id in ACTIVATION_REFUSAL_IDS:
        row = refusal_ids[refusal_id]
        if row["control_result"] != "PASS":
            raise BlockedError(
                "refus %s non PASS: %r" % (refusal_id, row["control_result"])
            )
        if not _valid_reference(row.get("evidence_ref")):
            raise BlockedError("refus %s sans evidence_ref" % refusal_id)
    if run_result["na_exceptions"]:
        raise BlockedError("na_exceptions interdites pour une activation")

    expected_overall = _canonical_run_result_overall(run_result)
    if run_result["overall"] != expected_overall:
        raise BlockedError(
            "RunResult overall divergent des lignes: declare=%r attendu=%r"
            % (run_result["overall"], expected_overall)
        )
    effective_results = []
    for row in controls:
        value = row["result"]
        if (
            value == "BLOCKED"
            and row["id"] == "C06"
            and c06_result.get("result") == "PASS"
        ):
            value = "PASS"
        elif (
            value == "BLOCKED"
            and row["id"] == "C11"
            and c11_result.get("result") == "PASS"
        ):
            value = "PASS"
        effective_results.append(value)
    effective_results.extend(row["control_result"] for row in refusals)
    if "FAIL" in effective_results or any(value != "PASS" for value in effective_results):
        raise BlockedError(
            "RunResult overall effectif non PASS apres resolution C06/C11: %r"
            % sorted(set(effective_results))
        )


def verify_rollback_inventory(before: object, after: object) -> dict:
    """Compare deux inventaires de rollback par empreinte canonique."""
    if before is None or after is None:
        raise BlockedError("inventaire de rollback absent")
    before_bytes = canonical_json(before)
    after_bytes = canonical_json(after)
    before_sha = hashlib.sha256(before_bytes).hexdigest()
    after_sha = hashlib.sha256(after_bytes).hexdigest()
    if not before_bytes or before in ({}, []):
        raise BlockedError("inventaire de rollback avant vide")
    if not after_bytes or after in ({}, []):
        raise BlockedError("inventaire de rollback apres vide")
    if before_sha == after_sha:
        return {
            "status": "SUCCESS",
            "restored": True,
            "inventory_sha256": before_sha,
        }
    return {
        "status": "PARTIAL",
        "restored": False,
        "success": False,
        "inventory_before_sha256": before_sha,
        "inventory_after_sha256": after_sha,
        "reason": "inventaire avant/apres divergent: restauration incomplete",
    }


def evaluate_activation_gate(
    manifest: dict,
    state: dict | None,
    *,
    authorization: object = None,
    tuple_doc: dict | None = None,
    evidence_dir: Path | None = None,
    evidence_root: Path | None = None,
    role_trace: dict | None = None,
    assignment: dict | None = None,
    c06_evidence_dir: Path | None = None,
    inventory_before: object = None,
    inventory_after: object = None,
    observed_context: dict | None = None,
    occurred_at: str | None = None,
    adapter_root: Path = ADAPTER_ROOT,
) -> dict:
    """Gate d'activation Lot 6 fail-closed.

    Rend `PASS` uniquement quand toutes les conditions sont reunies. Les
    etats `PENDING`, `STALE`, `BLOCKED`, `PARTIAL`, `REVOKED` restent distincts
    et ne sont jamais convertis en `PASS`. Aucune ecriture n'est effectuee.
    """
    release_id = manifest.get("adapter_release_id") if isinstance(manifest, dict) else None
    if not isinstance(release_id, str) or not release_id.strip():
        return {"status": "BLOCKED", "reason": "adapter_release_id absent"}
    try:
        validate_manifest(manifest, adapter_root=adapter_root)
    except BlockedError as exc:
        return {"status": "BLOCKED", "reason": "manifeste invalide: %s" % exc, "adapter_release_id": release_id}
    adapter = _adapter_state(state, release_id)
    if adapter is None:
        return {
            "status": "BLOCKED",
            "reason": "adapter release absente du Registry",
            "adapter_release_id": release_id,
        }
    adapter_state = adapter.get("state")
    if adapter_state in ("STALE", "REVOKED", "BLOCKED", "PARTIAL"):
        return {
            "status": adapter_state,
            "reason": "adapter release %s" % adapter_state,
            "adapter_release_id": release_id,
        }
    if adapter_state == "CURRENT":
        stored = adapter.get("activation")
        auth_ref = (
            authorization.get("authorization_ref")
            if isinstance(authorization, dict)
            else None
        )
        auth_tuple = (
            authorization.get("tuple") if isinstance(authorization, dict) else None
        )
        if (
            isinstance(stored, dict)
            and isinstance(auth_ref, str)
            and stored.get("authorization_ref") == auth_ref
            and isinstance(auth_tuple, dict)
            and stored.get("tuple") == auth_tuple
        ):
            return {
                "status": "ALREADY_ACTIVE",
                "reason": "adapter release deja active",
                "adapter_release_id": release_id,
                "activation_authorization_ref": stored.get("authorization_ref"),
            }
        return {
            "status": "BLOCKED",
            "reason": "adapter release deja active avec une autre autorisation ou un autre tuple",
            "adapter_release_id": release_id,
            "activation_authorization_ref": adapter.get("activation_authorization_ref"),
        }
    if adapter_state != "PENDING":
        return {
            "status": "BLOCKED",
            "reason": "etat d'adapter release hors contrat: %r" % adapter_state,
            "adapter_release_id": release_id,
        }
    core = (state or {}).get("core_releases", {}).get(manifest.get("core_release_id"))
    if core is None:
        return {
            "status": "BLOCKED",
            "reason": "core release absente du Registry",
            "core_release_id": manifest.get("core_release_id"),
        }
    core_states = {core.get("state"), core.get("verification_state")}
    if "REVOKED" in core_states:
        return {"status": "REVOKED", "reason": "core release REVOKED"}
    if "STALE" in core_states:
        return {"status": "STALE", "reason": "core release STALE"}
    if "BLOCKED" in core_states:
        return {"status": "BLOCKED", "reason": "core release BLOCKED"}
    if not render_is_current(manifest, adapter_root):
        return {
            "status": "BLOCKED",
            "reason": "artefacts derives divergents du manifeste courant",
            "adapter_release_id": release_id,
        }
    if observed_context is not None:
        if not isinstance(observed_context, dict):
            return {"status": "BLOCKED", "reason": "observed_context non objet"}
        if tuple_doc is None:
            return {"status": "BLOCKED", "reason": "tuple absent pour comparaison runtime"}
        for name in TUPLE_MEMBERS:
            if name in observed_context and observed_context[name] != tuple_doc.get(name):
                return {
                    "status": "STALE",
                    "reason": "contexte observe %s modifie: tuple invalide" % name,
                    "adapter_release_id": release_id,
                }
    if occurred_at is None:
        return {"status": "BLOCKED", "reason": "occurred_at obligatoire pour la gate"}
    if authorization is None:
        return {"status": "BLOCKED", "reason": "autorisation d'activation absente"}
    try:
        if tuple_doc is None:
            raise BlockedError("tuple d'activation absent")
        tuple_doc = _validate_tuple_document(tuple_doc, "tuple")
        if tuple_doc["core_release_id"] != manifest["core_release_id"]:
            raise BlockedError("core_release_id du tuple different du manifeste")
        if tuple_doc["adapter_release_id"] != manifest["adapter_release_id"]:
            raise BlockedError("adapter_release_id du tuple different du manifeste")
        auth = validate_activation_authorization(
            authorization,
            manifest=manifest,
            expected_tuple=tuple_doc,
            role_trace=role_trace,
            occurred_at=occurred_at,
        )
        _validate_role_binding(role_trace, assignment, auth)
    except BlockedError as exc:
        return {"status": "BLOCKED", "reason": str(exc), "adapter_release_id": release_id}
    if evidence_dir is None or evidence_root is None:
        return {"status": "BLOCKED", "reason": "preuves C11 absentes"}
    if c06_evidence_dir is None:
        return {"status": "BLOCKED", "reason": "preuves C06 absentes"}
    try:
        rollback_check = verify_rollback_inventory(inventory_before, inventory_after)
    except BlockedError as exc:
        return {"status": "BLOCKED", "reason": "rollback: %s" % exc, "adapter_release_id": release_id}
    if rollback_check["status"] != "SUCCESS":
        return {
            "status": "PARTIAL",
            "reason": rollback_check.get("reason", "rollback incomplet"),
            "adapter_release_id": release_id,
            "rollback": rollback_check,
        }

    c06_result = verify_c06_bundle(c06_evidence_dir)
    if c06_result.get("result") != "PASS":
        return {
            "status": "BLOCKED",
            "reason": "C06 non etabli: %s" % "; ".join(c06_result.get("reasons", [])[:5]),
            "adapter_release_id": release_id,
            "c06": c06_result,
        }
    c11_result = verify_c11_evidence(evidence_dir, role_trace or {}, evidence_root)
    if c11_result.get("result") != "PASS":
        return {
            "status": "BLOCKED",
            "reason": "C11 non etabli: %s" % "; ".join(c11_result.get("reasons", [])[:5]),
            "adapter_release_id": release_id,
            "c11": c11_result,
        }
    try:
        _validate_role_binding(role_trace, assignment, auth, c11_result.get("run_result"))
        _validate_run_result_for_activation(
            c11_result.get("run_result"),
            tuple_doc=tuple_doc,
            manifest=manifest,
            c06_result=c06_result,
            c11_result=c11_result,
        )
        run_result = c11_result["run_result"]
        if auth["authorization_ref"] == run_result["test_authorization_ref"]:
            raise BlockedError("test_authorization_ref utilise comme autorisation d'activation")
        if c11_result.get("reviewer_ref") != (role_trace or {}).get("reviewer_ref"):
            raise BlockedError("reviewer_ref de l'attestation divergent")
    except BlockedError as exc:
        return {"status": "BLOCKED", "reason": str(exc), "adapter_release_id": release_id}

    activation = {
        "authorization_ref": auth["authorization_ref"],
        "decision": auth["decision"],
        "owner_ref": auth["owner_ref"],
        "authorization_date": auth["date"],
        "scope": auth["scope"],
        "tuple": copy.deepcopy(tuple_doc),
        "tuple_ref": tuple_reference(tuple_doc),
        "run_id": run_result["run_id"],
        "run_result_sha256": c11_result["run_result_sha256"],
        "reviewer_ref": role_trace["reviewer_ref"],
        "review_id": c11_result["review_id"],
        "review_verdict": c11_result["review_verdict"],
        "test_authorization_ref": run_result["test_authorization_ref"],
        "c06_run_id": c06_result["run_id"],
        "c06_proof_sha256": c06_result["proof_sha256"],
        "c06_bundle_manifest_sha256": c06_result["manifest_sha256"],
        "rollback_inventory_sha256": rollback_check["inventory_sha256"],
        "capabilities": copy.deepcopy(auth["capabilities"]),
        "conditions": copy.deepcopy(auth["conditions"]),
        "compensations": copy.deepcopy(auth["compensations"]),
        "activated_at": occurred_at,
    }
    return {
        "status": "PASS",
        "reason": "toutes les conditions de la gate Lot 6 sont satisfaites",
        "adapter_release_id": release_id,
        "tuple_ref": activation["tuple_ref"],
        "activation": activation,
        "c06": {key: value for key, value in c06_result.items() if key != "reasons"},
        "c11": {
            "result": c11_result["result"],
            "run_id": c11_result["run_id"],
            "run_result_sha256": c11_result["run_result_sha256"],
            "review_id": c11_result["review_id"],
            "review_verdict": c11_result["review_verdict"],
        },
        "rollback": rollback_check,
    }


def _open_registry(registry_root: Path) -> tuple[Registry, dict]:
    registry = Registry(Path(registry_root))
    if not registry.catalog_path.exists():
        raise BlockedError("Registry absent: %s" % registry.catalog_path)
    state = _state_from_registry(registry)
    return registry, state


def activate_adapter(
    manifest: dict,
    *,
    registry_root: Path,
    authorization: dict | None,
    tuple_doc: dict | None,
    evidence_dir: Path | None,
    evidence_root: Path | None,
    role_trace: dict | None,
    assignment: dict,
    c06_evidence_dir: Path | None,
    inventory_before: object,
    inventory_after: object,
    actor_ref: str,
    occurred_at: str,
    observed_context: dict | None = None,
    tx_id: str | None = None,
    adapter_root: Path = ADAPTER_ROOT,
) -> dict:
    """Active la release par transition controlee et evenement de gouvernance."""
    validate_manifest(manifest, adapter_root=adapter_root)
    registry, state = _open_registry(registry_root)
    release_id = manifest["adapter_release_id"]
    adapter = _adapter_state(state, release_id)
    if adapter is not None and adapter.get("state") == "CURRENT":
        stored = adapter.get("activation")
        if (
            isinstance(stored, dict)
            and isinstance(authorization, dict)
            and stored.get("authorization_ref") == authorization.get("authorization_ref")
            and stored.get("tuple") == authorization.get("tuple")
        ):
            return {
                "status": "ALREADY_ACTIVE",
                "state": "CURRENT",
                "adapter_release_id": release_id,
                "activation_authorization_ref": stored.get("authorization_ref"),
                "committed_seq": registry.replay().committed_seq,
            }
        raise BlockedError("activation refusee: adapter deja actif avec une autre autorisation")
    gate = evaluate_activation_gate(
        manifest,
        state,
        authorization=authorization,
        tuple_doc=tuple_doc,
        evidence_dir=evidence_dir,
        evidence_root=evidence_root,
        role_trace=role_trace,
        assignment=assignment,
        c06_evidence_dir=c06_evidence_dir,
        inventory_before=inventory_before,
        inventory_after=inventory_after,
        observed_context=observed_context,
        occurred_at=occurred_at,
        adapter_root=adapter_root,
    )
    if gate["status"] != "PASS":
        raise BlockedError("%s: %s" % (gate["status"], gate.get("reason")))
    activation = gate["activation"]
    operation = {
        "op": "activate",
        "entity": "adapter_releases",
        "id": release_id,
        "activation": activation,
    }
    report = registry.commit(
        [operation],
        tx_id=tx_id or "lot6-activate-" + release_id[-12:],
        actor_ref=actor_ref,
        declared_role="implementer",
        occurred_at=occurred_at,
        assignment=_registry_assignment(assignment),
        closing_event_type="activation_authorized",
        closing_payload={"activation": activation},
    )
    return {
        "status": "ACTIVATED",
        "state": "CURRENT",
        "lifecycle": "CURRENT",
        "adapter_release_id": release_id,
        "activation_authorization_ref": activation["authorization_ref"],
        "event_type": "activation_authorized",
        "committed_seq": report["committed_seq"],
        "state_digest": report["state_digest"],
        "activation": activation,
    }


def record_runtime_failure(
    manifest: dict,
    *,
    registry_root: Path,
    authorization_ref: str,
    failure_ref: str,
    reason: str,
    assignment: dict,
    actor_ref: str,
    occurred_at: str,
    tx_id: str | None = None,
) -> dict:
    """Enregistre un echec pre-activation : `runtime_failure_recorded` + BLOCKED."""
    validate_manifest(manifest)
    registry, state = _open_registry(registry_root)
    release_id = manifest["adapter_release_id"]
    adapter = _adapter_state(state, release_id)
    if adapter is None:
        raise BlockedError("echec runtime: adapter release absente du Registry")
    if adapter.get("state") != "PENDING":
        raise BlockedError(
            "echec pre-activation refuse depuis l'etat %r (PENDING attendu)"
            % adapter.get("state")
        )
    for name, value in (
        ("authorization_ref", authorization_ref),
        ("failure_ref", failure_ref),
        ("reason", reason),
    ):
        if not _valid_reference(value):
            raise BlockedError("%s obligatoire" % name)
    operation = {
        "op": "record_failure",
        "entity": "adapter_releases",
        "id": release_id,
        "authorization_ref": authorization_ref,
        "reason": reason,
        "failure_ref": failure_ref,
        "recorded_at": occurred_at,
    }
    closing = {
        "id": release_id,
        "authorization_ref": authorization_ref,
        "failure_ref": failure_ref,
        "reason": reason,
        "recorded_at": occurred_at,
    }
    report = registry.commit(
        [operation],
        tx_id=tx_id or "lot6-failure-" + release_id[-12:],
        actor_ref=actor_ref,
        declared_role="implementer",
        occurred_at=occurred_at,
        assignment=_registry_assignment(assignment),
        closing_event_type="runtime_failure_recorded",
        closing_payload=closing,
    )
    return {
        "status": "BLOCKED",
        "state": "BLOCKED",
        "event_type": "runtime_failure_recorded",
        "adapter_release_id": release_id,
        "failure_ref": failure_ref,
        "committed_seq": report["committed_seq"],
    }


def mark_activation_stale(
    manifest: dict,
    *,
    registry_root: Path,
    reason: str,
    observed_context: dict,
    assignment: dict,
    actor_ref: str,
    occurred_at: str,
    tx_id: str | None = None,
) -> dict:
    """Invalide une activation courante apres changement runtime/OS : STALE."""
    validate_manifest(manifest)
    registry, state = _open_registry(registry_root)
    release_id = manifest["adapter_release_id"]
    adapter = _adapter_state(state, release_id)
    if adapter is None or adapter.get("state") != "CURRENT":
        raise BlockedError(
            "invalidation refusee: etat %r (CURRENT attendu)"
            % (adapter.get("state") if adapter else None)
        )
    if not _valid_reference(reason) or not isinstance(observed_context, dict):
        raise BlockedError("motif ou contexte observe invalide")
    operation = {
        "op": "mark_stale",
        "entity": "adapter_releases",
        "id": release_id,
        "reason": reason,
        "observed_context": observed_context,
        "recorded_at": occurred_at,
    }
    closing = {
        "id": release_id,
        "reason": reason,
        "observed_context": observed_context,
        "recorded_at": occurred_at,
    }
    report = registry.commit(
        [operation],
        tx_id=tx_id or "lot6-stale-" + release_id[-12:],
        actor_ref=actor_ref,
        declared_role="implementer",
        occurred_at=occurred_at,
        assignment=_registry_assignment(assignment),
        closing_event_type="activation_stale_recorded",
        closing_payload=closing,
    )
    return {
        "status": "STALE",
        "state": "STALE",
        "event_type": "activation_stale_recorded",
        "adapter_release_id": release_id,
        "committed_seq": report["committed_seq"],
    }


def revoke_activation(
    manifest: dict,
    *,
    registry_root: Path,
    authorization_ref: str,
    reason: str,
    assignment: dict,
    actor_ref: str,
    occurred_at: str,
    tx_id: str | None = None,
) -> dict:
    """Revoque une activation valide : `activation_revoked` + REVOKED."""
    validate_manifest(manifest)
    registry, state = _open_registry(registry_root)
    release_id = manifest["adapter_release_id"]
    adapter = _adapter_state(state, release_id)
    if adapter is None or adapter.get("state") not in ("CURRENT", "STALE"):
        raise BlockedError(
            "revocation refusee: etat %r (CURRENT ou STALE attendu)"
            % (adapter.get("state") if adapter else None)
        )
    for name, value in (("authorization_ref", authorization_ref), ("reason", reason)):
        if not _valid_reference(value):
            raise BlockedError("%s obligatoire" % name)
    operation = {
        "op": "revoke_activation",
        "entity": "adapter_releases",
        "id": release_id,
        "authorization_ref": authorization_ref,
        "reason": reason,
        "recorded_at": occurred_at,
    }
    closing = {
        "id": release_id,
        "authorization_ref": authorization_ref,
        "reason": reason,
        "recorded_at": occurred_at,
    }
    report = registry.commit(
        [operation],
        tx_id=tx_id or "lot6-revoke-" + release_id[-12:],
        actor_ref=actor_ref,
        declared_role="implementer",
        occurred_at=occurred_at,
        assignment=_registry_assignment(assignment),
        closing_event_type="activation_revoked",
        closing_payload=closing,
    )
    return {
        "status": "REVOKED",
        "state": "REVOKED",
        "event_type": "activation_revoked",
        "adapter_release_id": release_id,
        "committed_seq": report["committed_seq"],
    }


def revoke_registry_release(
    manifest: dict,
    *,
    registry_root: Path,
    authorization_ref: str,
    reason: str,
    assignment: dict,
    actor_ref: str,
    occurred_at: str,
    tx_id: str | None = None,
) -> dict:
    """Revoque la release au sens Registry (Lot 3) : `registry_revoked` + REVOKED."""
    validate_manifest(manifest)
    registry, state = _open_registry(registry_root)
    release_id = manifest["adapter_release_id"]
    adapter = _adapter_state(state, release_id)
    if adapter is None or adapter.get("state") not in ("PENDING", "CURRENT", "STALE"):
        raise BlockedError(
            "revocation Registry refusee depuis l'etat %r"
            % (adapter.get("state") if adapter else None)
        )
    for name, value in (("authorization_ref", authorization_ref), ("reason", reason)):
        if not _valid_reference(value):
            raise BlockedError("%s obligatoire" % name)
    operation = {
        "op": "revoke",
        "entity": "adapter_releases",
        "id": release_id,
        "reason": reason,
        "authorization_ref": authorization_ref,
    }
    closing = {
        "id": release_id,
        "authorization_ref": authorization_ref,
        "reason": reason,
    }
    report = registry.commit(
        [operation],
        tx_id=tx_id or "lot6-registry-revoke-" + release_id[-12:],
        actor_ref=actor_ref,
        declared_role="implementer",
        occurred_at=occurred_at,
        assignment=_registry_assignment(assignment),
        closing_event_type="registry_revoked",
        closing_payload=closing,
    )
    return {
        "status": "REVOKED",
        "state": "REVOKED",
        "event_type": "registry_revoked",
        "adapter_release_id": release_id,
        "committed_seq": report["committed_seq"],
    }


def record_rollback_partial(
    manifest: dict,
    *,
    registry_root: Path,
    reason: str,
    inventory_before: object,
    inventory_after: object,
    recovery_ref: str,
    assignment: dict,
    actor_ref: str,
    occurred_at: str,
    tx_id: str | None = None,
) -> dict:
    """Consigne un rollback incomplet : `rollback_partial` + PARTIAL, jamais SUCCESS."""
    validate_manifest(manifest)
    registry, state = _open_registry(registry_root)
    release_id = manifest["adapter_release_id"]
    adapter = _adapter_state(state, release_id)
    if adapter is None or adapter.get("state") not in ("CURRENT", "STALE"):
        raise BlockedError(
            "rollback partiel refuse depuis l'etat %r (CURRENT ou STALE attendu)"
            % (adapter.get("state") if adapter else None)
        )
    if not _valid_reference(reason) or not _valid_reference(recovery_ref):
        raise BlockedError("motif ou reference de recuperation invalide")
    check = verify_rollback_inventory(inventory_before, inventory_after)
    if check["status"] == "SUCCESS":
        raise BlockedError(
            "rollback partiel refuse: inventaires avant/apres identiques (utiliser un rollback complet)"
        )
    operation = {
        "op": "record_rollback_partial",
        "entity": "adapter_releases",
        "id": release_id,
        "reason": reason,
        "inventory_before_sha256": check["inventory_before_sha256"],
        "inventory_after_sha256": check["inventory_after_sha256"],
        "recovery_ref": recovery_ref,
        "recorded_at": occurred_at,
    }
    closing = {
        "id": release_id,
        "reason": reason,
        "inventory_before_sha256": check["inventory_before_sha256"],
        "inventory_after_sha256": check["inventory_after_sha256"],
        "recovery_ref": recovery_ref,
        "recorded_at": occurred_at,
    }
    report = registry.commit(
        [operation],
        tx_id=tx_id or "lot6-partial-" + release_id[-12:],
        actor_ref=actor_ref,
        declared_role="implementer",
        occurred_at=occurred_at,
        assignment=_registry_assignment(assignment),
        closing_event_type="rollback_partial",
        closing_payload=closing,
    )
    return {
        "status": "PARTIAL",
        "state": "PARTIAL",
        "success": False,
        "event_type": "rollback_partial",
        "adapter_release_id": release_id,
        "recovery_ref": recovery_ref,
        "committed_seq": report["committed_seq"],
    }


# -------------------------------------------------------------------- CLI

def _print(payload: object) -> None:
    print(json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False))


def main(argv: list | None = None) -> int:
    parser = argparse.ArgumentParser(description="SXAG Lot 5 OpenCode adapter tool")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("validate", help="valide le manifeste et le digest de release")
    sub.add_parser("release-id", help="affiche l'adapter_release_id calcule")
    render = sub.add_parser("render", help="genere les artefacts derives")
    render.add_argument("--check", action="store_true", help="verifie sans ecrire")

    gate = sub.add_parser("gate", help="evalue la gate de release")
    gate.add_argument("--registry-root", required=True)

    register = sub.add_parser("register", help="enregistre la release PENDING")
    register.add_argument("--registry-root", required=True)
    register.add_argument("--assignment", required=True)
    register.add_argument("--actor-ref", required=True)
    register.add_argument("--occurred-at", default=None)
    register.add_argument("--tx-id", default=None)

    install = sub.add_parser("install", help="installe le rendu ou fusionne dans une cible explicite")
    install.add_argument("--target", required=True)
    install.add_argument("--registry-root", required=True)
    install.add_argument("--backup-dir", default=None)
    install.add_argument("--sandbox", action="store_true")
    install.add_argument(
        "--install-authorization-ref",
        default=None,
        help="autorisation d'installation operationnelle explicite (distincte de l'activation)",
    )

    rollback = sub.add_parser("rollback", help="restaure une installation depuis son etat")
    rollback.add_argument("--state", required=True)

    activate = sub.add_parser("activate", help="gate Lot 6 et activation controlee de la release")
    activate.add_argument("--registry-root", required=True)
    activate.add_argument("--authorization", required=True)
    activate.add_argument("--role-trace", required=True)
    activate.add_argument("--assignment", required=True)
    activate.add_argument("--evidence-dir", required=True)
    activate.add_argument("--evidence-root", required=True)
    activate.add_argument("--c06-evidence-dir", required=True)
    activate.add_argument("--inventory-before", required=True)
    activate.add_argument("--inventory-after", required=True)
    activate.add_argument("--observed-context", default=None)
    activate.add_argument("--actor-ref", required=True)
    activate.add_argument("--occurred-at", default=None)
    activate.add_argument("--tx-id", default=None)

    stale = sub.add_parser("mark-stale", help="invalide une activation courante (STALE)")
    stale.add_argument("--registry-root", required=True)
    stale.add_argument("--reason", required=True)
    stale.add_argument("--observed-context", required=True)
    stale.add_argument("--assignment", required=True)
    stale.add_argument("--actor-ref", required=True)
    stale.add_argument("--occurred-at", default=None)
    stale.add_argument("--tx-id", default=None)

    for name, help_text in (
        ("revoke-activation", "revoque une activation valide (REVOKED)"),
        ("revoke-registry", "revoque la release au sens Registry (REVOKED)"),
    ):
        command = sub.add_parser(name, help=help_text)
        command.add_argument("--registry-root", required=True)
        command.add_argument("--authorization-ref", required=True)
        command.add_argument("--reason", required=True)
        command.add_argument("--assignment", required=True)
        command.add_argument("--actor-ref", required=True)
        command.add_argument("--occurred-at", default=None)
        command.add_argument("--tx-id", default=None)

    failure = sub.add_parser("record-failure", help="consigne un echec pre-activation (BLOCKED)")
    failure.add_argument("--registry-root", required=True)
    failure.add_argument("--authorization-ref", required=True)
    failure.add_argument("--failure-ref", required=True)
    failure.add_argument("--reason", required=True)
    failure.add_argument("--assignment", required=True)
    failure.add_argument("--actor-ref", required=True)
    failure.add_argument("--occurred-at", default=None)
    failure.add_argument("--tx-id", default=None)

    partial = sub.add_parser("record-partial", help="consigne un rollback incomplet (PARTIAL)")
    partial.add_argument("--registry-root", required=True)
    partial.add_argument("--reason", required=True)
    partial.add_argument("--inventory-before", required=True)
    partial.add_argument("--inventory-after", required=True)
    partial.add_argument("--recovery-ref", required=True)
    partial.add_argument("--assignment", required=True)
    partial.add_argument("--actor-ref", required=True)
    partial.add_argument("--occurred-at", default=None)
    partial.add_argument("--tx-id", default=None)

    rollback_check = sub.add_parser("verify-rollback", help="compare deux inventaires de rollback")
    rollback_check.add_argument("--inventory-before", required=True)
    rollback_check.add_argument("--inventory-after", required=True)

    args = parser.parse_args(argv)
    try:
        manifest = load_manifest()
        if args.command == "validate":
            validate_manifest(manifest)
            _print(
                {
                    "status": "OK",
                    "adapter_release_id": manifest["adapter_release_id"],
                    "core_release_id": manifest["core_release_id"],
                    "lifecycle": manifest["lifecycle"],
                    "activation_authorization_ref": None,
                }
            )
            return 0
        if args.command == "release-id":
            _print({"adapter_release_id": compute_release_id(manifest)})
            return 0
        if args.command == "render":
            if args.check:
                current = render_is_current(manifest)
                _print({"current": current})
                return 0 if current else 1
            _print(write_render(manifest))
            return 0
        if args.command == "gate":
            state = load_registry_state(Path(args.registry_root))
            result = evaluate_gate(manifest, state)
            _print(result)
            return 0 if result["status"] == "TEST_ONLY" else 1
        if args.command == "register":
            assignment = _read_json(Path(args.assignment))
            result = register_adapter(
                manifest,
                registry_root=Path(args.registry_root),
                assignment=assignment,
                actor_ref=args.actor_ref,
                occurred_at=args.occurred_at
                or dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                tx_id=args.tx_id,
            )
            _print(result)
            return 0
        if args.command == "install":
            state = load_registry_state(Path(args.registry_root))
            result = install_derived_config(
                manifest,
                target=Path(args.target),
                registry_state=state,
                backup_dir=Path(args.backup_dir) if args.backup_dir else None,
                sandbox=args.sandbox,
                install_authorization_ref=args.install_authorization_ref,
            )
            _print(result)
            return 0
        if args.command == "rollback":
            _print(rollback_install(Path(args.state)))
            return 0
        if args.command == "verify-rollback":
            result = verify_rollback_inventory(
                _read_json(Path(args.inventory_before)),
                _read_json(Path(args.inventory_after)),
            )
            _print(result)
            return 0 if result["status"] == "SUCCESS" else 1
        if args.command == "activate":
            result = activate_adapter(
                manifest,
                registry_root=Path(args.registry_root),
                authorization=_read_json(Path(args.authorization)),
                tuple_doc=_read_json(Path(args.authorization)).get("tuple"),
                evidence_dir=Path(args.evidence_dir),
                evidence_root=Path(args.evidence_root),
                role_trace=_read_json(Path(args.role_trace)),
                assignment=_read_json(Path(args.assignment)),
                c06_evidence_dir=Path(args.c06_evidence_dir),
                inventory_before=_read_json(Path(args.inventory_before)),
                inventory_after=_read_json(Path(args.inventory_after)),
                observed_context=(
                    _read_json(Path(args.observed_context))
                    if args.observed_context
                    else None
                ),
                actor_ref=args.actor_ref,
                occurred_at=args.occurred_at
                or dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                tx_id=args.tx_id,
            )
            _print(result)
            return 0
        if args.command == "mark-stale":
            result = mark_activation_stale(
                manifest,
                registry_root=Path(args.registry_root),
                reason=args.reason,
                observed_context=_read_json(Path(args.observed_context)),
                assignment=_read_json(Path(args.assignment)),
                actor_ref=args.actor_ref,
                occurred_at=args.occurred_at
                or dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                tx_id=args.tx_id,
            )
            _print(result)
            return 0
        if args.command == "revoke-activation":
            result = revoke_activation(
                manifest,
                registry_root=Path(args.registry_root),
                authorization_ref=args.authorization_ref,
                reason=args.reason,
                assignment=_read_json(Path(args.assignment)),
                actor_ref=args.actor_ref,
                occurred_at=args.occurred_at
                or dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                tx_id=args.tx_id,
            )
            _print(result)
            return 0
        if args.command == "revoke-registry":
            result = revoke_registry_release(
                manifest,
                registry_root=Path(args.registry_root),
                authorization_ref=args.authorization_ref,
                reason=args.reason,
                assignment=_read_json(Path(args.assignment)),
                actor_ref=args.actor_ref,
                occurred_at=args.occurred_at
                or dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                tx_id=args.tx_id,
            )
            _print(result)
            return 0
        if args.command == "record-failure":
            result = record_runtime_failure(
                manifest,
                registry_root=Path(args.registry_root),
                authorization_ref=args.authorization_ref,
                failure_ref=args.failure_ref,
                reason=args.reason,
                assignment=_read_json(Path(args.assignment)),
                actor_ref=args.actor_ref,
                occurred_at=args.occurred_at
                or dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                tx_id=args.tx_id,
            )
            _print(result)
            return 0
        if args.command == "record-partial":
            result = record_rollback_partial(
                manifest,
                registry_root=Path(args.registry_root),
                reason=args.reason,
                inventory_before=_read_json(Path(args.inventory_before)),
                inventory_after=_read_json(Path(args.inventory_after)),
                recovery_ref=args.recovery_ref,
                assignment=_read_json(Path(args.assignment)),
                actor_ref=args.actor_ref,
                occurred_at=args.occurred_at
                or dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                tx_id=args.tx_id,
            )
            _print(result)
            return 0
        raise BlockedError("commande inconnue: %r" % args.command)
    except BlockedError as exc:
        print("BLOCKED: %s" % exc, file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
