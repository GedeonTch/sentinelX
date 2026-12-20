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
  l'expansion `{file:...}` documentee et verifiee sur OpenCode 2.5.1 pour les
  documents, templates, rules et agents. Le Task Router
  `sxag/AGENT-ROUTING.md` (politique non normative) est charge par la meme
  expansion dans `instructions[]`, sans devenir un composant Core. Les trois
  skills Core sont exposes par la cle native `skills` (`./sxag/core/skills`) et
  charges a la demande par l'outil `skill`; aucun agent, skill ou document Core
  n'est copie hors de `sxag/core/` ;
- les permissions globales refusent `*` puis autorisent explicitement la
  lecture/glob/grep/question, les trois Skills, l'edition limitee au workspace
  (`external_directory` refuse) et une allowlist shell exacte et sans joker
  (checkpoints Shared Memory, validation renderer, test checkpoint dedie) ;
  `webfetch`, `websearch`, `external_directory` et `.env` restent refuses ; les
  quatre agents conservent leur refus `subagent *` et refusent explicitement
  edition, shell, reseau et repertoire externe ;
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

from sxag.registry import BlockedError, Registry, canonical_json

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
CHECKPOINT_REQUEST_PATH = ".sxag/checkpoint-request.json"
CHECKPOINT_WRITE_COMMAND = (
    "python3 -m sxag.memory.checkpoint_cli write " + CHECKPOINT_REQUEST_PATH
)
CHECKPOINT_VERIFY_COMMAND = (
    "python3 -m sxag.memory.checkpoint_cli verify " + CHECKPOINT_REQUEST_PATH
)
ADAPTER_VALIDATE_COMMAND = "python3 -m sxag.tools.opencode_adapter validate"
ADAPTER_RENDER_CHECK_COMMAND = "python3 -m sxag.tools.opencode_adapter render --check"
CHECKPOINT_TEST_COMMAND = "python3 -m pytest tests/test_sxag_checkpoint_cli.py"
SHELL_ALLOWLIST = (
    CHECKPOINT_WRITE_COMMAND,
    CHECKPOINT_VERIFY_COMMAND,
    ADAPTER_VALIDATE_COMMAND,
    ADAPTER_RENDER_CHECK_COMMAND,
    CHECKPOINT_TEST_COMMAND,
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


def shell_allow_permissions() -> list[dict]:
    """Allowlist shell exacte, placee apres le refus global `shell *`."""
    return [
        {"action": "shell", "resource": command, "effect": "allow"}
        for command in SHELL_ALLOWLIST
    ]


def _specialist_permissions() -> list[dict]:
    """Permissions d'un specialiste : lecture seule, sans reseau ni delegation.

    Les regles d'agent sont ajoutees apres les regles globales par Desktop
    2.5.1 : les refus explicites edit/shell/reseau/external_directory gardent
    donc les specialistes en lecture seule malgre l'edition workspace et
    l'allowlist shell de l'agent principal.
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
            {"action": "shell", "resource": "*", "effect": "deny"},
            *shell_allow_permissions(),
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
      regles derivees sont ajoutees en fin de liste pour que leur allowlist
      exacte (last-match-wins) reste effective ;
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
        raise BlockedError("commande inconnue: %r" % args.command)
    except BlockedError as exc:
        print("BLOCKED: %s" % exc, file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
