"""sxag/memory/validator.py — validation stricte des handoffs Shared Memory.

Regles appliquees :
- types stricts, aucune cle inconnue, aucune cle dupliquee, aucun champ absent ;
- identifiants, date UTC, commit Git et references de preuves verifies ;
- chemins confines dans `memory_root` et dans le depot ;
- detection heuristique de secrets connus (pas de regex Base64 generique) ;
- hash SHA-256 couvrant les metadonnees canoniques et le corps exact du document.

La detection de secrets est heuristique : elle ne garantit jamais l'absence de
secret. Aucun message d'erreur ne contient la valeur suspectee.

Aucune dependance hors bibliotheque standard. Python 3.11+.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import re
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any, Iterable

# Prefixe de domaine distinct de ceux du Registry.
DOMAIN = b"SENTINELX-HANDOFF-V1"

SCHEMA_VERSION = "1"

STATES = ("OPEN", "CLOSED")

# Tous les champs sont obligatoires ; `supersedes` peut valoir null.
FIELDS = (
    "schema_version",
    "handoff_id",
    "project_id",
    "created_at_utc",
    "sender",
    "recipient",
    "session_id",
    "task_ref",
    "base_commit",
    "evidence_refs",
    "decision_refs",
    "additional_refs",
    "supersedes",
    "state",
    "status_summary",
    "work_done",
    "work_remaining",
    "attention_points",
    "content_sha256",
)

PROJECT_ID_RE = re.compile(r"^[a-z0-9][a-z0-9._-]{0,63}$")
COMMIT_RE = re.compile(r"^[0-9a-f]{7,40}$")
HASH_RE = re.compile(r"^[0-9a-f]{64}$")
DECISION_REF_RE = re.compile(r"^[A-Za-z][A-Za-z0-9]*(?:-[A-Za-z0-9]+)*$")
TIMESTAMP_FORMAT = "%Y-%m-%dT%H:%M:%SZ"

MAX_FIELD_LENGTH = 200
MAX_SUMMARY_LENGTH = 4000
MAX_LIST_LENGTH = 100
MAX_LIST_ITEM_LENGTH = 1000

# Secrets connus. Chaque motif porte un nom stable, sans valeur.
_SECRET_PATTERNS = (
    ("private_key_header", re.compile(r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----")),
    ("github_token", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{36,}\b")),
    ("github_pat", re.compile(r"\bgithub_pat_[A-Za-z0-9_]{22,}\b")),
    ("aws_access_key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("google_api_key", re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b")),
    ("slack_token", re.compile(r"\bxox[abpr]-[A-Za-z0-9-]{10,}\b")),
    ("stripe_key", re.compile(r"\bsk_(?:live|test)_[A-Za-z0-9]{16,}\b")),
    ("openai_key", re.compile(r"\bsk-[A-Za-z0-9]{20,}\b")),
    ("jwt", re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\b")),
    (
        "bearer_header",
        re.compile(r"(?i)\bauthorization\s*:\s*bearer\s+\S{8,}"),
    ),
    (
        "key_value",
        re.compile(
            r"(?i)\b(?:password|passwd|passphrase|pwd|secret|token|api[_-]?key"
            r"|apikey|access[_-]?key|secret[_-]?key|private[_-]?key"
            r"|client[_-]?secret|auth[_-]?token|credential)\b"
            r"\s*[:=]\s*[\"']?[A-Za-z0-9/+_.\-]{8,}"
        ),
    ),
)


class HandoffError(Exception):
    """Erreur de base du module Shared Memory."""


class HandoffValidationError(HandoffError):
    """Contenu refuse : le handoff n'est ni ecrit ni accepte en lecture."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__("%s: %s" % (code, message))
        self.code = code
        self.detail = message


class HandoffIntegrityError(HandoffValidationError):
    """Divergence de hash : le document a change apres creation."""


class HandoffSecretError(HandoffValidationError):
    """Motif de secret connu detecte (detection heuristique)."""


class HandoffExistsError(HandoffError):
    """Un handoff de meme identifiant existe deja ; aucune reecriture."""


class HandoffNotFoundError(HandoffError):
    """Handoff ou repertoire projet absent."""


# --------------------------------------------------------------------- secrets


def scan_secrets(text: str, field: str) -> None:
    """Refuse un texte contenant un motif de secret connu.

    La valeur suspectee n'est jamais renvoyee dans le message.
    """
    if type(text) is not str:  # pragma: no cover - garde defensive
        raise HandoffValidationError("metadata.invalid_type", "field %r must be a string" % field)
    for name, pattern in _SECRET_PATTERNS:
        if pattern.search(text):
            raise HandoffSecretError(
                "secret.like_value",
                "possible secret in field %r (pattern: %s); "
                "detection is heuristic, not a guarantee" % (field, name),
            )


# ------------------------------------------------------------------ validation


def _require_text(value: Any, field: str, *, max_length: int, allow_newlines: bool) -> str:
    if type(value) is not str:
        raise HandoffValidationError("metadata.invalid_type", "field %r must be a string" % field)
    if value == "":
        raise HandoffValidationError("metadata.empty_value", "field %r must not be empty" % field)
    if value != value.strip():
        raise HandoffValidationError(
            "metadata.invalid_value", "field %r must not start or end with whitespace" % field
        )
    if len(value) > max_length:
        raise HandoffValidationError(
            "metadata.too_long", "field %r exceeds %d characters" % (field, max_length)
        )
    for char in value:
        code = ord(char)
        if char in ("\n", "\t") and allow_newlines:
            continue
        if code < 0x20 or code == 0x7F:
            raise HandoffValidationError(
                "metadata.invalid_value", "field %r contains a control character" % field
            )
    scan_secrets(value, field)
    return value


def _require_list(
    value: Any,
    field: str,
    *,
    allow_newlines: bool = False,
    max_item_length: int = MAX_LIST_ITEM_LENGTH,
) -> list[str]:
    if type(value) is not list:
        raise HandoffValidationError("metadata.invalid_type", "field %r must be a list" % field)
    if len(value) > MAX_LIST_LENGTH:
        raise HandoffValidationError(
            "metadata.too_long", "field %r exceeds %d items" % (field, MAX_LIST_LENGTH)
        )
    items: list[str] = []
    for index, item in enumerate(value):
        if type(item) is not str:
            raise HandoffValidationError(
                "metadata.invalid_type", "field %r item %d must be a string" % (field, index)
            )
        items.append(
            _require_text(
                item,
                "%s[%d]" % (field, index),
                max_length=max_item_length,
                allow_newlines=allow_newlines,
            )
        )
    return items


def validate_project_id(project_id: Any) -> str:
    """Valide un namespace de projet : un seul segment sur, minuscule."""
    if type(project_id) is not str:
        raise HandoffValidationError("project.invalid_id", "project_id must be a string")
    if project_id in (".", "..") or ".." in project_id:
        raise HandoffValidationError("project.invalid_id", "project_id must not contain '..'")
    if "/" in project_id or "\\" in project_id or os.sep in project_id or ":" in project_id:
        raise HandoffValidationError("project.invalid_id", "project_id must be a single path segment")
    if not PROJECT_ID_RE.match(project_id):
        raise HandoffValidationError(
            "project.invalid_id",
            "project_id must match %s" % PROJECT_ID_RE.pattern,
        )
    return project_id


def validate_handoff_id(handoff_id: Any) -> str:
    """Valide un identifiant UUID v4 canonique en minuscules."""
    if type(handoff_id) is not str:
        raise HandoffValidationError("handoff.invalid_id", "handoff_id must be a string")
    if handoff_id != handoff_id.lower():
        raise HandoffValidationError("handoff.invalid_id", "handoff_id must be lowercase")
    try:
        parsed = uuid.UUID(handoff_id)
    except (ValueError, AttributeError):
        raise HandoffValidationError("handoff.invalid_id", "handoff_id is not a UUID") from None
    if parsed.version != 4:
        raise HandoffValidationError("handoff.invalid_id", "handoff_id must be a UUID v4")
    if str(parsed) != handoff_id:
        raise HandoffValidationError("handoff.invalid_id", "handoff_id must be canonical")
    return handoff_id


def validate_timestamp(value: Any) -> str:
    """Valide une date UTC explicite `YYYY-MM-DDTHH:MM:SSZ`."""
    if type(value) is not str:
        raise HandoffValidationError("metadata.invalid_type", "field 'created_at_utc' must be a string")
    try:
        parsed = datetime.strptime(value, TIMESTAMP_FORMAT)
    except ValueError:
        raise HandoffValidationError(
            "metadata.invalid_timestamp", "field 'created_at_utc' must be %s" % TIMESTAMP_FORMAT
        ) from None
    if parsed.strftime(TIMESTAMP_FORMAT) != value:
        raise HandoffValidationError(
            "metadata.invalid_timestamp", "field 'created_at_utc' is not canonical"
        )
    return value


def validate_commit(value: Any) -> str:
    """Valide un SHA Git abrevie ou complet, en minuscules."""
    if type(value) is not str or not COMMIT_RE.match(value):
        raise HandoffValidationError(
            "metadata.invalid_commit", "field 'base_commit' must be 7 to 40 lowercase hex characters"
        )
    return value


def validate_relative_ref(
    ref: Any,
    field: str,
    *,
    repo_root: Path,
    require_exists: bool,
) -> str:
    """Valide une reference relative au depot, confinee au depot."""
    if type(ref) is not str:
        raise HandoffValidationError("metadata.invalid_type", "field %r must contain strings" % field)
    if ref == "":
        raise HandoffValidationError("reference.invalid", "field %r contains an empty reference" % field)
    if ref != ref.strip():
        raise HandoffValidationError(
            "reference.invalid", "field %r contains a reference with surrounding whitespace" % field
        )
    if "\\" in ref:
        raise HandoffValidationError(
            "reference.invalid", "field %r must use '/' separators" % field
        )
    if "\x00" in ref or any(ord(char) < 0x20 for char in ref):
        raise HandoffValidationError(
            "reference.invalid", "field %r contains a control character" % field
        )
    parts = ref.split("/")
    if ref.startswith("/") or parts[0] == "":
        raise HandoffValidationError(
            "reference.absolute", "field %r must be relative to the repository root" % field
        )
    if any(part in ("", ".", "..") for part in parts):
        raise HandoffValidationError(
            "reference.traversal", "field %r must not contain '.', '..' or empty segments" % field
        )
    if ref.endswith("/"):
        raise HandoffValidationError(
            "reference.invalid", "field %r must reference a file, not a directory" % field
        )
    target = (repo_root / ref).resolve(strict=False)
    if target != repo_root and repo_root not in target.parents:
        raise HandoffValidationError(
            "reference.outside_repo", "field %r escapes the repository root" % field
        )
    if require_exists and not target.is_file():
        raise HandoffValidationError(
            "reference.missing", "field %r references a file that does not exist" % field
        )
    return ref


def validate_state(value: Any) -> str:
    if type(value) is not str or value not in STATES:
        raise HandoffValidationError(
            "metadata.invalid_state", "field 'state' must be one of %s" % (", ".join(STATES),)
        )
    return value


def validate_metadata(metadata: Any, *, repo_root: Path) -> dict[str, Any]:
    """Valide un dictionnaire de metadonnees et renvoie sa forme normalisee.

    Aucune cle inconnue, aucune cle manquante, aucun type approximatif.
    """
    if type(metadata) is not dict:
        raise HandoffValidationError("metadata.invalid_type", "metadata must be a JSON object")
    unknown = sorted(set(metadata) - set(FIELDS))
    if unknown:
        raise HandoffValidationError(
            "metadata.unknown_field", "unknown metadata field(s): %s" % ", ".join(unknown)
        )
    missing = sorted(set(FIELDS) - set(metadata))
    if missing:
        raise HandoffValidationError(
            "metadata.missing_field", "missing metadata field(s): %s" % ", ".join(missing)
        )

    if type(metadata["schema_version"]) is not str or metadata["schema_version"] != SCHEMA_VERSION:
        raise HandoffValidationError(
            "metadata.invalid_schema", "field 'schema_version' must be %r" % SCHEMA_VERSION
        )

    normalized: dict[str, Any] = {"schema_version": SCHEMA_VERSION}
    normalized["handoff_id"] = validate_handoff_id(metadata["handoff_id"])
    normalized["project_id"] = validate_project_id(metadata["project_id"])
    normalized["created_at_utc"] = validate_timestamp(metadata["created_at_utc"])

    for field in ("sender", "recipient", "session_id", "task_ref"):
        normalized[field] = _require_text(
            metadata[field], field, max_length=MAX_FIELD_LENGTH, allow_newlines=False
        )

    normalized["base_commit"] = validate_commit(metadata["base_commit"])

    for field, require_exists in (("evidence_refs", True), ("additional_refs", False)):
        refs = _require_list(metadata[field], field)
        normalized[field] = [
            validate_relative_ref(ref, field, repo_root=repo_root, require_exists=require_exists)
            for ref in refs
        ]

    decision_refs = _require_list(metadata["decision_refs"], "decision_refs")
    for index, ref in enumerate(decision_refs):
        if len(ref) > 64 or not DECISION_REF_RE.match(ref):
            raise HandoffValidationError(
                "metadata.invalid_decision_ref",
                "field 'decision_refs[%d]' is not a decision identifier" % index,
            )
    normalized["decision_refs"] = decision_refs

    supersedes = metadata["supersedes"]
    if supersedes is not None:
        if type(supersedes) is not str:
            raise HandoffValidationError(
                "metadata.invalid_type", "field 'supersedes' must be null or a UUID"
            )
        if supersedes == metadata["handoff_id"]:
            raise HandoffValidationError(
                "metadata.invalid_value", "a handoff cannot supersede itself"
            )
        normalized["supersedes"] = validate_handoff_id(supersedes)
    else:
        normalized["supersedes"] = None

    normalized["state"] = validate_state(metadata["state"])
    normalized["status_summary"] = _require_text(
        metadata["status_summary"],
        "status_summary",
        max_length=MAX_SUMMARY_LENGTH,
        allow_newlines=True,
    )

    for field in ("work_done", "work_remaining", "attention_points"):
        normalized[field] = _require_list(metadata[field], field, allow_newlines=False)

    content_hash = metadata["content_sha256"]
    if type(content_hash) is not str or not HASH_RE.match(content_hash):
        raise HandoffValidationError(
            "metadata.invalid_hash", "field 'content_sha256' must be 64 lowercase hex characters"
        )
    normalized["content_sha256"] = content_hash
    return normalized


# ---------------------------------------------------------------- hash integrite


def canonical_metadata_bytes(metadata: dict[str, Any]) -> bytes:
    """Serialisation canonique des metadonnees, hors `content_sha256`."""
    if type(metadata) is not dict:  # pragma: no cover - garde defensive
        raise TypeError("metadata must be a dict")
    data = {key: value for key, value in metadata.items() if key != "content_sha256"}
    return json.dumps(
        data, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False
    ).encode("utf-8")


def compute_content_hash(metadata: dict[str, Any], body: bytes) -> str:
    """SHA-256 du domaine, des metadonnees canoniques et du corps exact.

    Cadrage par longueur : aucune ambiguite de concaténation possible.
    """
    if not isinstance(body, (bytes, bytearray)):
        raise TypeError("body must be bytes")
    canonical = canonical_metadata_bytes(metadata)
    body_bytes = bytes(body)
    payload = b"".join(
        (
            DOMAIN,
            b"\x00metadata:",
            str(len(canonical)).encode("ascii"),
            b":",
            canonical,
            b"\x00body:",
            str(len(body_bytes)).encode("ascii"),
            b":",
            body_bytes,
        )
    )
    return hashlib.sha256(payload).hexdigest()


def verify_content_hash(metadata: dict[str, Any], body: bytes) -> None:
    """Compare le hash stocke au hash recalcule ; divergence = refus explicite."""
    stored = metadata.get("content_sha256")
    if type(stored) is not str or not HASH_RE.match(stored):
        raise HandoffValidationError(
            "metadata.invalid_hash", "field 'content_sha256' must be 64 lowercase hex characters"
        )
    actual = compute_content_hash(metadata, body)
    if not hmac.compare_digest(actual, stored):
        raise HandoffIntegrityError(
            "integrity.mismatch",
            "content hash mismatch: the document was modified after creation",
        )


# ------------------------------------------------------------------- chemins


def resolve_memory_root(memory_root: Path | str, *, create: bool = False) -> Path:
    """Resout le memory root. `create=True` cree uniquement la feuille.

    La creation n'est demandee que pour le root par defaut. Le parent doit
    exister : aucun chemin parent n'est cree silencieusement. Un root symlink
    est refuse, et les verifications de repertoire restent identiques.
    """
    root = Path(memory_root)
    if create:
        if os.path.islink(root):
            raise HandoffValidationError(
                "path.symlink_refused", "memory root must not be a symbolic link"
            )
        try:
            root.mkdir(mode=0o755, exist_ok=True)
        except FileExistsError:
            raise HandoffValidationError(
                "path.invalid_root", "memory root exists and is not a directory"
            ) from None
        except OSError as exc:
            raise HandoffValidationError(
                "path.invalid_root",
                "memory root cannot be created (%s)" % (exc.strerror or "os error"),
            ) from None
        if os.path.islink(root):
            raise HandoffValidationError(
                "path.symlink_refused", "memory root must not be a symbolic link"
            )
    try:
        resolved = root.resolve(strict=True)
    except FileNotFoundError:
        raise HandoffNotFoundError("memory root does not exist: %s" % root) from None
    except OSError as exc:
        raise HandoffValidationError("path.invalid_root", "memory root is not usable (%s)" % exc.strerror)
    if not resolved.is_dir():
        raise HandoffValidationError("path.invalid_root", "memory root is not a directory")
    return resolved


def project_dir(root: Path, project_id: str, *, create: bool) -> Path:
    """Construit et confine le repertoire projet. Le chemin n'est jamais fourni brut."""
    validate_project_id(project_id)
    candidate = root / project_id
    if create:
        try:
            os.mkdir(candidate, 0o755)
        except FileExistsError:
            pass
        except OSError as exc:
            raise HandoffValidationError(
                "path.project_not_creatable",
                "project directory cannot be created (%s)" % (exc.strerror or "os error"),
            )
    try:
        resolved = candidate.resolve(strict=True)
    except FileNotFoundError:
        raise HandoffNotFoundError("no handoffs for project %r" % project_id) from None
    except OSError as exc:
        raise HandoffValidationError(
            "path.invalid_project_dir",
            "project directory is not usable (%s)" % (exc.strerror or "os error"),
        )
    if resolved.parent != root or resolved.name != project_id:
        raise HandoffValidationError(
            "path.outside_memory_root",
            "project directory escapes the memory root or is a symlink alias",
        )
    if not resolved.is_dir():
        raise HandoffValidationError("path.project_not_directory", "project entry is not a directory")
    return resolved


def handoff_path(project_path: Path, handoff_id: str) -> Path:
    """Construit le chemin cible a partir d'un identifiant valide."""
    validate_handoff_id(handoff_id)
    candidate = project_path / ("%s.md" % handoff_id)
    resolved = candidate.resolve(strict=False)
    if resolved.parent != project_path:
        raise HandoffValidationError(
            "path.outside_memory_root", "handoff path escapes the project directory"
        )
    return candidate


def resolve_repo_root(repo_root: Path | str) -> Path:
    root = Path(repo_root)
    try:
        resolved = root.resolve(strict=True)
    except FileNotFoundError:
        raise HandoffValidationError("path.invalid_repo_root", "repository root does not exist") from None
    if not resolved.is_dir():
        raise HandoffValidationError("path.invalid_repo_root", "repository root is not a directory")
    return resolved


def parse_json_strict(text: str) -> dict[str, Any]:
    """JSON strict : pas de cle dupliquee, pas de constante non standard."""

    def _reject_constant(token: str) -> Any:
        raise HandoffValidationError(
            "metadata.invalid_json", "non-standard JSON constant is not allowed"
        )

    def _pairs(pairs: Iterable[tuple[str, Any]]) -> dict[str, Any]:
        result: dict[str, Any] = {}
        for key, value in pairs:
            if key in result:
                raise HandoffValidationError(
                    "metadata.duplicate_key", "duplicate metadata key: %r" % key
                )
            result[key] = value
        return result

    try:
        parsed = json.loads(
            text, object_pairs_hook=_pairs, parse_constant=_reject_constant
        )
    except json.JSONDecodeError as exc:
        raise HandoffValidationError(
            "metadata.invalid_json",
            "metadata is not valid JSON (line %d, column %d)" % (exc.lineno, exc.colno),
        ) from None
    if type(parsed) is not dict:
        raise HandoffValidationError("metadata.invalid_type", "metadata must be a JSON object")
    return parsed
