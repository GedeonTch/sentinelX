"""
core/storage_paths.py — Résolveur unique des chemins de stockage non-credentials

Ce module est l'unique source de vérité pour TOUS les chemins de stockage
SentinelX qui ne concernent pas le coffre de credentials :

    <home>/.netlab/sessions/<session_id>.db       base de session d'audit
    <home>/.netlab/sentinel/<network_id>.db        base Sentinel (par réseau)
    <home>/.netlab/sentinel/control/<network>.lock contrôle et verrou
    <home>/.netlab/baseline_whitelist.yaml         whitelist Sentinel
    <home>/.netlab/reports/                        rapports HTML/JSON

Règles appliquées (TOOL-01, lot L0) :

1. UNE seule règle d'identité pour tous les consommateurs non-credentials.
2. ``SUDO_USER`` / ``SUDO_UID`` ne sont lus QUE si l'UID effectif vaut 0,
   seulement s'ils désignent le même compte non-root, et jamais pour
   rediriger le home d'un utilisateur normal.
3. Sous root, les opérations persistantes sont REFUSÉES par défaut : aucun
   fichier root-owned n'est créé, aucun répertoire n'est créé.
4. Avant toute écriture, l'ownership, le type, le mode, les liens
   symboliques et les sidecars WAL/SHM sont inspectés. Aucune réparation
   automatique (ni chmod, ni chown), aucune migration, aucun déplacement.
5. Le coffre de credentials conserve sa politique dédiée DEC-05 dans
   ``core/user_paths.py`` : les deux contrats ne sont pas fusionnés.

Règles du dépôt respectées ici :
- ZERO import sqlite3 (seul core/database.py est autorisé)
- ZERO print() — l'affichage passe par core/logger.py
- ZERO accès réseau
- fonctions entièrement typées
"""
from __future__ import annotations

import os
import re
import stat
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional, Tuple

try:
    import pwd
except ImportError:  # pragma: no cover - pwd is unavailable on Windows
    pwd = None  # type: ignore[assignment]


NETLAB_DIR_NAME: str = ".netlab"
SESSIONS_DIR_NAME: str = "sessions"
SENTINEL_DIR_NAME: str = "sentinel"
CONTROL_DIR_NAME: str = "control"
REPORTS_DIR_NAME: str = "reports"
WHITELIST_FILE_NAME: str = "baseline_whitelist.yaml"
LAB_CONFIG_FILE_NAME: str = "lab_config.yaml"
CLI_HISTORY_FILE_NAME: str = "cli_history"

ROOT_OPERATION_REFUSED_MESSAGE: str = (
    "Opération persistante SentinelX refusée avec les privilèges root. "
    "Relancez SentinelX sans sudo."
)

_SAFE_COMPONENT = re.compile(r"[A-Za-z0-9_-]{1,64}")
_RESERVED_WINDOWS_NAME = re.compile(r"(?:CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])", re.IGNORECASE)


class StoragePathError(RuntimeError):
    """The storage home or a storage path cannot be resolved safely."""


class RootOperationRefused(PermissionError):
    """A persistent operation was attempted with effective root privileges."""


class StoragePermissionError(PermissionError):
    """A storage path exists but cannot be used by the effective user."""


@dataclass(frozen=True)
class SudoIdentity:
    """Validated sudo metadata of the user who invoked a root process."""

    name: str
    uid: int
    home: Path


@dataclass(frozen=True)
class StorageIdentity:
    """Identity that owns the SentinelX storage tree for the current process."""

    uid: Optional[int]
    home: Path
    source: str
    sudo_user: Optional[str] = None
    sudo_uid: Optional[int] = None

    @property
    def is_root(self) -> bool:
        """True when the effective user is root."""
        return self.uid == 0


@dataclass(frozen=True)
class StoragePathState:
    """Observed state of one storage path; never a write proof."""

    path: Path
    exists: bool
    is_symlink: bool
    is_dir: bool
    is_file: bool
    uid: Optional[int]
    gid: Optional[int]
    mode: Optional[int]
    problems: Tuple[str, ...] = ()

    @property
    def usable(self) -> bool:
        """True when nothing prevents a normal use of this path."""
        return not self.problems


# ---------------------------------------------------------------------------
# Identity
# ---------------------------------------------------------------------------

def effective_uid() -> Optional[int]:
    """Return the effective UID, or None on platforms without POSIX IDs."""
    geteuid = getattr(os, "geteuid", None)
    if not callable(geteuid):
        return None
    try:
        return geteuid()
    except (OSError, TypeError, ValueError) as exc:
        raise StoragePathError(
            "Impossible de déterminer l'identité effective ; opération de stockage refusée."
        ) from exc


def is_effective_root() -> bool:
    """Return whether the effective UID is 0 (POSIX only)."""
    return effective_uid() == 0


def _lookup_by_name(name: str):
    """Return the passwd entry of ``name`` or None."""
    if pwd is None:
        return None
    try:
        return pwd.getpwnam(name)
    except (KeyError, TypeError, OSError):
        return None


def _lookup_by_uid(uid: int):
    """Return the passwd entry of ``uid`` or None."""
    if pwd is None:
        return None
    try:
        return pwd.getpwuid(uid)
    except (KeyError, TypeError, OSError):
        return None


def sudo_identity() -> Optional[SudoIdentity]:
    """Return the validated sudo identity of the user who invoked a root process.

    ``SUDO_USER`` / ``SUDO_UID`` are consulted ONLY when the effective UID is 0.
    A residual ``SUDO_USER`` in a normal user session never redirects the
    storage home.

    Returns:
        Optional[SudoIdentity]: The invoking non-root account, or None when
        there is no sudo metadata at all or when the metadata designates root
        (``SUDO_USER=root`` / ``SUDO_UID=0`` are a direct root run).

    Raises:
        StoragePathError: sudo metadata is present but cannot be resolved or
        is incoherent. The invoking user is then unknown and ``/root`` is
        never used silently.
    """
    if not is_effective_root():
        return None

    sudo_user = os.environ.get("SUDO_USER")
    sudo_uid = os.environ.get("SUDO_UID")
    if not sudo_user and not sudo_uid:
        return None

    uid_value: Optional[int] = None
    if sudo_uid:
        try:
            uid_value = int(sudo_uid)
        except (TypeError, ValueError):
            raise StoragePathError(
                "SUDO_UID invalide : l'identité de l'utilisateur appelant est inconnue ; "
                "refus d'utiliser /root/.netlab."
            ) from None

    # SUDO_USER=root or SUDO_UID=0 is a direct root run, not a sudo invocation.
    if sudo_user == "root" or uid_value == 0:
        return None

    name_entry = None
    if sudo_user:
        name_entry = _lookup_by_name(sudo_user)
        if name_entry is None:
            raise StoragePathError(
                f"Utilisateur sudo inconnu ({sudo_user}) : l'identité de l'utilisateur "
                "appelant est inconnue ; refus d'utiliser /root/.netlab."
            )

    uid_entry = None
    if uid_value is not None:
        uid_entry = _lookup_by_uid(uid_value)
        if uid_entry is None:
            raise StoragePathError(
                f"UID sudo inconnu ({uid_value}) : l'identité de l'utilisateur "
                "appelant est inconnue ; refus d'utiliser /root/.netlab."
            )

    if name_entry is not None and uid_entry is not None and name_entry.pw_uid != uid_entry.pw_uid:
        raise StoragePathError(
            "Métadonnées sudo incohérentes : SUDO_USER et SUDO_UID désignent des "
            "comptes différents ; refus d'utiliser /root/.netlab."
        )

    entry = name_entry if name_entry is not None else uid_entry
    if entry is None:
        raise StoragePathError(
            "Métadonnées sudo illisibles : l'identité de l'utilisateur appelant est "
            "inconnue ; refus d'utiliser /root/.netlab."
        )
    if entry.pw_uid == 0:
        return None
    return SudoIdentity(name=entry.pw_name, uid=entry.pw_uid, home=Path(entry.pw_dir))


def _home_from_passwd(uid: int) -> Tuple[str, Path]:
    """Resolve a POSIX home from the account database, never from HOME."""
    entry = _lookup_by_uid(uid)
    if entry is None or not isinstance(entry.pw_dir, str) or not entry.pw_dir:
        raise StoragePathError(
            f"Impossible de résoudre le home de l'UID effectif {uid} ; "
            "refus d'utiliser une variable d'environnement comme repli."
        )
    home = Path(entry.pw_dir)
    if not home.is_absolute():
        raise StoragePathError(
            f"Home non absolu pour l'UID effectif {uid} ; opération de stockage refusée."
        )
    return entry.pw_name, home


def resolve_identity() -> StorageIdentity:
    """Resolve the identity that owns the SentinelX storage tree.

    Resolution rules:
    - a platform without ``geteuid`` (Windows) keeps ``Path.home()`` and has
      no POSIX root policy;
    - a normal POSIX user resolves to its own ``Path.home()``; residual
      ``SUDO_USER`` / ``SUDO_UID`` never redirect the path;
    - a root process with a valid non-root sudo identity resolves to the
      invoking user's home;
    - a root process without such identity resolves UID 0 by the account
      database and is refused for persistent writes by the root policy.

    Returns:
        StorageIdentity: The resolved identity.

    Raises:
        StoragePathError: sudo metadata is unusable, or the effective UID / home
            cannot be determined safely.
    """
    uid = effective_uid()
    if uid is None:
        return StorageIdentity(uid=None, home=Path.home(), source="path-home")
    if uid != 0:
        home = Path.home()
        if not home.is_absolute():
            raise StoragePathError(
                "Home de l'utilisateur effectif non absolu ; opération de stockage refusée."
            )
        return StorageIdentity(uid=uid, home=home, source="effective-user")
    identity = sudo_identity()
    if identity is not None:
        if not identity.home.is_absolute():
            raise StoragePathError("Home sudo non absolu ; opération de stockage refusée.")
        return StorageIdentity(
            uid=0,
            home=identity.home,
            source="sudo-user",
            sudo_user=identity.name,
            sudo_uid=identity.uid,
        )
    _, home = _home_from_passwd(0)
    return StorageIdentity(uid=0, home=home, source="root-direct")


def resolve_home() -> Path:
    """Return the home directory that owns the SentinelX storage tree."""
    return resolve_identity().home


# ---------------------------------------------------------------------------
# Canonical storage paths
# ---------------------------------------------------------------------------

def netlab_home() -> Path:
    """Return ``<home>/.netlab`` — never a hardcoded absolute path."""
    return resolve_home() / NETLAB_DIR_NAME


def sessions_dir() -> Path:
    """Return the directory holding the audit session databases."""
    return netlab_home() / SESSIONS_DIR_NAME


def sentinel_dir() -> Path:
    """Return the directory holding the per-network Sentinel databases."""
    return netlab_home() / SENTINEL_DIR_NAME


def control_dir(network_id: str) -> Path:
    """Return the private control directory of one Sentinel network."""
    validate_component(network_id, "Sentinel network_id")
    return sentinel_dir() / CONTROL_DIR_NAME


def reports_dir() -> Path:
    """Return the directory holding generated reports."""
    return netlab_home() / REPORTS_DIR_NAME


def whitelist_path() -> Path:
    """Return the Sentinel whitelist file path (resolved at call time)."""
    return netlab_home() / WHITELIST_FILE_NAME


def lab_config_path() -> Path:
    """Return the user NetLab configuration path (resolved at call time)."""
    return netlab_home() / LAB_CONFIG_FILE_NAME


def cli_history_path() -> Path:
    """Return the interactive CLI history path (resolved at call time)."""
    return netlab_home() / CLI_HISTORY_FILE_NAME


def validate_component(value: str, label: str) -> str:
    """Validate a single path component before it is used in a path."""
    if not isinstance(value, str) or not _SAFE_COMPONENT.fullmatch(value):
        raise ValueError(f"Invalid {label}: expected 1-64 ASCII letters, digits, '_' or '-'")
    if _RESERVED_WINDOWS_NAME.fullmatch(value):
        raise ValueError(f"Invalid {label}: reserved Windows path component")
    return value


# ---------------------------------------------------------------------------
# Root policy
# ---------------------------------------------------------------------------

def require_readable_storage(subject: str) -> None:
    """Refuse runtime Sentinel reads under root by default.

    Sentinel status and stop resolution may open WAL-backed databases and can
    create coordination sidecars. Since the root policy refuses persistent
    Sentinel operations, these access paths are refused before SQLite opens.
    ``doctor`` remains a separate strictly read-only filesystem inspection.
    """
    if is_effective_root():
        raise RootOperationRefused(
            f"Lecture Sentinel refusée avec les privilèges root ({subject}). "
            "Relancez SentinelX sans sudo."
        )


def require_persistent_operation(subject: str) -> None:
    """Refuse a persistent operation performed with effective root.

    Policy approved by the owner: persistent operations are refused under root
    by default, so that SentinelX never creates root-owned databases, control
    directories or reports. The credential commands keep their own absolute
    DEC-05 refusal in ``core/user_paths.py``.

    Args:
        subject: Short description of the refused operation.

    Raises:
        RootOperationRefused: The effective UID is 0.
    """
    if is_effective_root():
        raise RootOperationRefused(f"{ROOT_OPERATION_REFUSED_MESSAGE} ({subject})")


# ---------------------------------------------------------------------------
# Permissions and ownership
# ---------------------------------------------------------------------------

def _owns_state(state: StoragePathState) -> bool:
    """Return whether the effective user owns the path or belongs to its group."""
    uid = effective_uid()
    if uid is None or state.uid is None:
        return True
    return state.uid == uid


def _is_writable(state: StoragePathState, need_execute: bool = False) -> bool:
    """Return whether the effective user may write (and traverse) the path."""
    if state.mode is None:
        return True
    uid = effective_uid()
    if uid is None:
        return True
    if state.uid == uid:
        allowed = bool(state.mode & stat.S_IWUSR)
        if need_execute:
            allowed = allowed and bool(state.mode & stat.S_IXUSR)
        return allowed
    allowed = bool(state.mode & stat.S_IWOTH)
    if need_execute:
        allowed = allowed and bool(state.mode & stat.S_IXOTH)
    return allowed


def inspect_path(path: Path) -> StoragePathState:
    """Inspect one path without writing anything and without following symlinks."""
    path = Path(path)
    try:
        info = path.lstat()
    except FileNotFoundError:
        return StoragePathState(path, False, False, False, False, None, None, None, ())
    except OSError as exc:
        detail = exc.strerror or str(exc)
        return StoragePathState(
            path, True, False, False, False, None, None, None,
            (f"inspection impossible : {detail}",),
        )
    mode_bits = stat.S_IMODE(info.st_mode)
    is_link = stat.S_ISLNK(info.st_mode)
    is_dir = stat.S_ISDIR(info.st_mode)
    is_file = stat.S_ISREG(info.st_mode)
    problems: List[str] = []
    if is_link:
        problems.append("chemin symbolique (résolution refusée)")
    elif not (is_dir or is_file):
        problems.append("type non régulier (ni fichier ni répertoire)")
    return StoragePathState(
        path, True, is_link, is_dir, is_file, info.st_uid, info.st_gid, mode_bits, tuple(problems),
    )


def sqlite_sidecars(path: Path) -> Tuple[Path, Path]:
    """Return the WAL and SHM sidecar paths of a SQLite database."""
    path = Path(path)
    return Path(f"{path}-wal"), Path(f"{path}-shm")


def inspect_write_target(path: Path, *, sidecars: bool = False) -> List[StoragePathState]:
    """Inspect a write target, its parent directory and its optional sidecars."""
    path = Path(path)
    targets = [path, path.parent]
    if sidecars:
        targets.extend(sqlite_sidecars(path))
    return [inspect_path(target) for target in targets]


def _target_problems(
    state: StoragePathState,
    *,
    require_owner: bool = True,
    require_write: bool = True,
) -> List[str]:
    """Return blocking ownership, type and effective-permission problems."""
    problems = [f"{state.path} : {problem}" for problem in state.problems]
    if not state.exists or state.mode is None:
        return problems
    uid = effective_uid()
    if require_owner and uid is not None and not _owns_state(state):
        problems.append(
            f"{state.path} : détenu par uid={state.uid} gid={state.gid} "
            f"(utilisateur effectif uid={uid})"
        )
        return problems
    if state.is_dir and state.mode & stat.S_ISVTX and uid is not None and state.uid != uid:
        # Shared sticky directories (e.g. /tmp) allow the current user to
        # create/remove its own entries despite the directory being owned by
        # root. This check concerns traversal/write bits, not file ownership.
        mode = state.mode & 0o777
        if not (mode & (stat.S_IWOTH | stat.S_IWGRP)):
            problems.append(f"{state.path} : répertoire sticky non inscriptible par l'utilisateur effectif")
        return problems
    if require_write and not _is_writable(state, need_execute=state.is_dir):
        problems.append(
            f"{state.path} : mode {oct(state.mode)} sans droit d'écriture "
            "pour l'utilisateur effectif"
        )
    return problems


def require_writable_target(
    path: Path,
    subject: str,
    *,
    sidecars: bool = False,
    create_target: bool = False,
    target_mode: Optional[int] = None,
    max_mode: Optional[int] = None,
) -> None:
    """Refuse a write when the target, its parent or a sidecar is unusable.

    SentinelX never repairs ownership or modes: a root-owned database, an
    inaccessible control directory or a foreign WAL sidecar blocks the
    operation and reports the paths concerned.

    Args:
        path: File or directory that will be written.
        subject: Short description of the operation.
        sidecars: Also inspect the SQLite ``-wal`` / ``-shm`` sidecars.
        create_target: The target file may not exist yet (SQLite will create it).
        target_mode: Optional mode requested for a newly created regular file.
        max_mode: Optional maximum mode allowed on an existing regular file.

    Raises:
        StoragePermissionError: At least one inspected path is unusable.
    """
    problems: List[str] = []
    states = inspect_write_target(path, sidecars=sidecars)
    for index, state in enumerate(states):
        # An existing DB target must be owned by the effective user, even if
        # its mode is read-only. A new DB file need not exist yet; its parent
        # determines whether SQLite can create it. The WAL/SHM are checked only
        # when present, and any present sidecar must be writable.
        if index == 0 and create_target and not state.exists:
            continue
        if index >= 2 and not state.exists:
            continue
        # DB files and sidecars used by a write must be owned by the storage
        # identity and writable; the directory is checked for traversal/write.
        problems.extend(_target_problems(state, require_write=True))
    mode_check = target_mode if create_target else max_mode
    if mode_check is not None:
        target_state = states[0]
        if target_state.exists and target_state.is_file and target_state.uid == effective_uid():
            actual = target_state.mode & 0o777 if target_state.mode is not None else None
            if actual is not None and actual & ~mode_check:
                problems.append(
                    f"{target_state.path} : permissions trop ouvertes "
                    f"({oct(actual)} ; maximum {oct(mode_check)})"
                )
    if problems:
        raise StoragePermissionError(
            f"Écriture refusée ({subject}) : " + " ; ".join(problems) +
            ". Récupération manuelle requise : SentinelX ne modifie ni le propriétaire "
            "ni les droits."
        )


def ensure_directory(
    path: Path,
    subject: str,
    *,
    mode: Optional[int] = None,
    max_mode: Optional[int] = None,
) -> Path:
    """Create a storage directory when it is missing, after inspecting it.

    Args:
        path: Directory that must exist before a write.
        subject: Short description of the operation.

    Returns:
        Path: The inspected directory.

        mode: Optional creation mode for private control directories (e.g. 0700).
        max_mode: Refuse an existing directory with excessive group/other
            permissions; never chmod it automatically.

    Raises:
        RootOperationRefused: The effective UID is 0.
        StoragePermissionError: The directory or its nearest existing ancestor
            cannot be created or written by the effective user.
    """
    require_persistent_operation(subject)
    path = Path(path)
    state = inspect_path(path)
    if state.exists:
        problems = _target_problems(state)
        if problems:
            raise StoragePermissionError(
                f"Écriture refusée ({subject}) : " + " ; ".join(problems) +
                ". Récupération manuelle requise : SentinelX ne modifie ni le propriétaire "
                "ni les droits."
            )
        if not state.is_dir:
            raise StoragePermissionError(
                f"Écriture refusée ({subject}) : {path} existe mais n'est pas un répertoire."
            )
        if max_mode is not None and state.mode is not None and state.uid == effective_uid():
            actual = state.mode & 0o777
            if actual & ~max_mode:
                raise StoragePermissionError(
                    f"Écriture refusée ({subject}) : {path} a le mode {oct(actual)}, "
                    f"supérieur au maximum {oct(max_mode)} ; aucune correction automatique."
                )
        return path

    ancestor = path.parent
    while True:
        ancestor_state = inspect_path(ancestor)
        if ancestor_state.exists:
            problems = _target_problems(ancestor_state, require_owner=False)
            if problems:
                raise StoragePermissionError(
                    f"Création refusée ({subject}) : " + " ; ".join(problems) +
                    ". Récupération manuelle requise : SentinelX ne modifie ni le propriétaire "
                    "ni les droits."
                )
            break
        if ancestor.parent == ancestor:
            break
        ancestor = ancestor.parent

    try:
        path.mkdir(parents=True, exist_ok=True, mode=mode if mode is not None else 0o777)
    except OSError as exc:
        detail = exc.strerror or str(exc)
        raise StoragePermissionError(
            f"Création refusée ({subject}) : {path} : {detail}. "
            "Récupération manuelle requise : SentinelX ne modifie ni le propriétaire "
            "ni les droits."
        ) from exc
    return path
