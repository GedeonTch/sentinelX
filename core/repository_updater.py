"""core/repository_updater.py — Vérification et mise à jour du dépôt Git courant.

Ce module implémente le Repository Update Checker de SentinelX. Il travaille
uniquement sur les références Git du dépôt courant et de l'upstream configuré
pour la branche locale. Il ne touche jamais au package installé (pipx/wheel).

Contrat de sécurité :

- ``check_repository()`` est strictement en lecture seule : il utilise
  ``git ls-remote`` et n'exécute JAMAIS ``git fetch``.
- ``fetch_repository()`` est explicite : il récupère seulement la branche
  sélectionnée et met à jour sa référence remote-tracking, sans toucher au
  HEAD local ni aux fichiers du workspace.
- ``apply_repository()`` n'applique qu'un fast-forward, après vérification de
  toutes les préconditions. Il n'utilise jamais stash, reset, clean, checkout
  forcé, rebase ou merge non fast-forward.

Toutes les commandes Git sont lancées via ``subprocess.run`` avec une liste
d'arguments séparés, sans ``shell=True``, avec des délais bornés pour les
opérations réseau. Aucune sortie brute de Git (qui peut contenir une URL avec
des identifiants) n'est renvoyée à l'utilisateur.

Règles du dépôt respectées ici :
- ZERO print() — l'affichage passe par core/logger.py dans la CLI
- ZERO import sqlite3
- ZERO dépendance nouvelle
- fonctions entièrement typées
"""

from __future__ import annotations

import os
import re
import subprocess
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import List, Optional, Sequence, Tuple

NETWORK_TIMEOUT_SECONDS: float = 15.0
FETCH_TIMEOUT_SECONDS: float = 120.0
LOCAL_TIMEOUT_SECONDS: float = 10.0
APPLY_TIMEOUT_SECONDS: float = 120.0

_SHA_RE = re.compile(r"^[0-9a-fA-F]{40,64}$")
_BRANCH_FORBIDDEN = ("..", "~", "^", ":", "?", "*", "[", "\\", " ", "\t", "\n", "\r")


class RepositoryUpdateError(RuntimeError):
    """Erreur locale sûre, affichable sans exposer de détail sensible."""


class UpdateStatus(str, Enum):
    """Statuts publics de la vérification des références Git."""

    UP_TO_DATE = "UP TO DATE"
    UPDATE_AVAILABLE = "UPDATE AVAILABLE"
    LOCAL_AHEAD = "LOCAL AHEAD"
    DIVERGED = "DIVERGED"
    NO_UPSTREAM = "NO UPSTREAM"
    NETWORK_ERROR = "NETWORK ERROR"
    UNKNOWN = "UNKNOWN"


@dataclass(frozen=True)
class GitResult:
    """Résultat borné d'une commande Git; stderr n'est jamais affiché brut."""

    returncode: int
    stdout: str
    stderr: str
    timed_out: bool = False
    git_missing: bool = False


@dataclass(frozen=True)
class RepositoryContext:
    """Contexte local minimal d'un dépôt Git."""

    root: Path
    branch: Optional[str]
    detached: bool
    remotes: Tuple[str, ...]


@dataclass(frozen=True)
class UpdateCheckResult:
    """Résultat non destructif de ``netlab update check``."""

    repository: str
    local_branch: Optional[str]
    remote: Optional[str]
    remote_branch: Optional[str]
    tracking_ref: Optional[str]
    local_sha: Optional[str]
    remote_sha: Optional[str]
    status: UpdateStatus
    message: str
    action: str
    detached: bool = False
    upstream_configured: bool = False
    # Safe classification of a NETWORK ERROR cause (never raw stderr).
    failure_kind: Optional[str] = None


@dataclass(frozen=True)
class FetchResult:
    """Résultat explicite de ``netlab update fetch``."""

    ok: bool
    repository: str
    local_branch: Optional[str]
    remote: Optional[str]
    remote_branch: Optional[str]
    tracking_ref: Optional[str]
    local_sha: Optional[str]
    fetched_sha: Optional[str]
    status: UpdateStatus
    message: str


@dataclass(frozen=True)
class ApplyResult:
    """Résultat explicite de ``netlab update apply`` (fast-forward seul)."""

    applied: bool
    already_up_to_date: bool
    repository: str
    local_branch: Optional[str]
    remote: Optional[str]
    remote_branch: Optional[str]
    tracking_ref: Optional[str]
    old_sha: Optional[str]
    new_sha: Optional[str]
    status: UpdateStatus
    reason: str
    blocked_files: Tuple[str, ...] = ()


# ---------------------------------------------------------------------------
# Exécution Git bornée
# ---------------------------------------------------------------------------


def _run_git(
    working_directory: Path,
    args: Sequence[str],
    *,
    timeout: float = LOCAL_TIMEOUT_SECONDS,
) -> GitResult:
    """Run one git command with an argument list and a bounded timeout."""
    env = os.environ.copy()
    # Never block on an interactive credential prompt; existing configured
    # authentication (helper, SSH agent, etc.) remains unchanged.
    env.setdefault("GIT_TERMINAL_PROMPT", "0")
    env.setdefault("LC_ALL", "C")
    try:
        completed = subprocess.run(
            ["git", *args],
            cwd=str(working_directory),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            check=False,
            shell=False,
            env=env,
        )
    except subprocess.TimeoutExpired:
        return GitResult(returncode=124, stdout="", stderr="", timed_out=True)
    except FileNotFoundError:
        return GitResult(returncode=127, stdout="", stderr="", git_missing=True)
    return GitResult(
        returncode=completed.returncode,
        stdout=completed.stdout or "",
        stderr=completed.stderr or "",
    )


# ---------------------------------------------------------------------------
# Résolution du dépôt, de la branche et de l'upstream
# ---------------------------------------------------------------------------


def _git_path(working_directory: Path, name: str) -> Optional[Path]:
    """Return an absolute path inside the repository's Git directory."""
    result = _run_git(working_directory, ["rev-parse", "--git-path", name])
    if result.returncode != 0:
        return None
    raw = result.stdout.strip()
    if not raw:
        return None
    path = Path(raw)
    if not path.is_absolute():
        path = working_directory / path
    return path


def resolve_repository(repo_path: Optional[Path] = None) -> RepositoryContext:
    """Identify the current Git repository, branch and configured remotes."""
    start = (repo_path or Path.cwd()).resolve()
    if not start.exists() or not start.is_dir():
        raise RepositoryUpdateError("Le répertoire courant n'existe pas ou n'est pas un dossier.")
    top = _run_git(start, ["rev-parse", "--show-toplevel"], timeout=LOCAL_TIMEOUT_SECONDS)
    if top.returncode != 0 or not top.stdout.strip():
        raise RepositoryUpdateError("Le répertoire courant n'est pas un dépôt Git valide.")
    root = Path(top.stdout.strip()).resolve()

    head = _run_git(root, ["rev-parse", "--verify", "HEAD^{commit}"], timeout=LOCAL_TIMEOUT_SECONDS)
    if head.returncode != 0 or not _SHA_RE.match(head.stdout.strip()):
        raise RepositoryUpdateError("Le dépôt Git ne contient aucun commit sur HEAD.")

    branch_result = _run_git(root, ["symbolic-ref", "--quiet", "--short", "HEAD"])
    if branch_result.returncode == 0 and branch_result.stdout.strip():
        branch: Optional[str] = branch_result.stdout.strip()
        detached = False
    else:
        branch = None
        detached = True

    remotes_result = _run_git(root, ["remote"])
    remotes: Tuple[str, ...] = ()
    if remotes_result.returncode == 0:
        remotes = tuple(line.strip() for line in remotes_result.stdout.splitlines() if line.strip())
    return RepositoryContext(root=root, branch=branch, detached=detached, remotes=remotes)


def _validate_branch_name(root: Path, branch: str) -> bool:
    """Return True when ``branch`` is a safe full branch name."""
    if not branch or branch.startswith("-") or branch.endswith("/"):
        return False
    if any(token in branch for token in _BRANCH_FORBIDDEN) or branch.startswith("/"):
        return False
    checked = _run_git(root, ["check-ref-format", f"refs/heads/{branch}"])
    return checked.returncode == 0


def _resolve_upstream(
    root: Path,
    branch: str,
) -> Optional[Tuple[str, str]]:
    """Read the configured upstream remote/branch for one local branch."""
    remote_result = _run_git(root, ["config", "--get", f"branch.{branch}.remote"])
    merge_result = _run_git(root, ["config", "--get", f"branch.{branch}.merge"])
    if remote_result.returncode != 0 or merge_result.returncode != 0:
        return None
    remote = remote_result.stdout.strip()
    merge_ref = merge_result.stdout.strip()
    if not remote or remote == "." or not merge_ref.startswith("refs/heads/"):
        return None
    remote_branch = merge_ref[len("refs/heads/"):]
    if not remote_branch:
        return None
    return remote, remote_branch


def _resolve_target(
    context: RepositoryContext,
    remote: Optional[str],
    branch: Optional[str],
) -> Tuple[Optional[Tuple[str, str]], bool, bool]:
    """Resolve the target remote branch.

    Returns ``(target, explicit, upstream_configured)`` where ``target`` is
    ``(remote_name, remote_branch)`` or ``None`` when no unambiguous target
    exists. Explicit selection requires both options together.
    """
    if remote is not None or branch is not None:
        if not remote or not branch:
            raise RepositoryUpdateError(
                "Sélection incomplète : fournissez --remote et --branch ensemble."
            )
        if remote.startswith("-") or remote not in context.remotes:
            raise RepositoryUpdateError("Remote Git inconnu pour ce dépôt.")
        if not _validate_branch_name(context.root, branch):
            raise RepositoryUpdateError("Nom de branche distante invalide.")
        return (remote, branch), True, False

    if context.detached or context.branch is None:
        return None, False, False

    upstream = _resolve_upstream(context.root, context.branch)
    if upstream is None:
        return None, False, False
    upstream_remote, upstream_branch = upstream
    if upstream_remote not in context.remotes:
        return None, False, False
    if not _validate_branch_name(context.root, upstream_branch):
        return None, False, False
    return (upstream_remote, upstream_branch), False, True


def _shorten(sha: Optional[str]) -> str:
    """Short display form for error messages only (full SHA is in results)."""
    return sha[:7] if sha else "—"


# ---------------------------------------------------------------------------
# Relation entre deux commits locaux
# ---------------------------------------------------------------------------


def _relation(root: Path, local_sha: str, target_sha: str) -> str:
    """Classify the relation between local HEAD and a fetched target commit.

    Returns one of: ``up_to_date``, ``update_available``, ``local_ahead``,
    ``diverged``, ``remote_not_local``, ``unknown``.
    """
    if local_sha == target_sha:
        return "up_to_date"

    present = _run_git(root, ["cat-file", "-e", f"{target_sha}^{{commit}}"])
    if present.returncode != 0:
        return "remote_not_local"

    forward = _run_git(root, ["merge-base", "--is-ancestor", local_sha, target_sha])
    if forward.returncode == 0:
        return "update_available"
    if forward.returncode not in (0, 1):
        return "unknown"

    backward = _run_git(root, ["merge-base", "--is-ancestor", target_sha, local_sha])
    if backward.returncode == 0:
        return "local_ahead"
    if backward.returncode == 1:
        return "diverged"
    return "unknown"


def _status_from_relation(relation: str) -> UpdateStatus:
    """Map an internal relation name to a public status."""
    return {
        "up_to_date": UpdateStatus.UP_TO_DATE,
        "update_available": UpdateStatus.UPDATE_AVAILABLE,
        "local_ahead": UpdateStatus.LOCAL_AHEAD,
        "diverged": UpdateStatus.DIVERGED,
        "remote_not_local": UpdateStatus.UPDATE_AVAILABLE,
    }.get(relation, UpdateStatus.UNKNOWN)


def _check_message(status: UpdateStatus, relation: str) -> Tuple[str, str]:
    """Return (message, action) for a check status without unsafe details."""
    if status is UpdateStatus.UP_TO_DATE:
        return (
            "La branche locale et la branche distante désignent le même commit.",
            "Aucune action nécessaire.",
        )
    if status is UpdateStatus.UPDATE_AVAILABLE:
        if relation == "remote_not_local":
            return (
                "Les références diffèrent. La relation entre les historiques n'est pas "
                "encore vérifiée : une mise à jour n'est pas déclarée directement "
                "applicable. Exécutez `netlab update fetch` pour examiner les "
                "changements avant toute application.",
                "Exécutez `netlab update fetch` pour récupérer la référence distante et vérifier la relation entre les historiques.",
            )
        return (
            "La branche distante est en avance sur la branche locale. "
            "Exécutez `netlab update fetch`, puis `netlab update apply` pour une "
            "mise à jour strictement fast-forward.",
            "Exécutez `netlab update fetch`, puis `netlab update apply`.",
        )
    if status is UpdateStatus.LOCAL_AHEAD:
        return (
            "La branche locale est en avance : elle contient des commits absents de la branche "
            "distante. Aucune mise à jour n'est nécessaire ; l'application automatique est refusée.",
            "Aucune action nécessaire. Ne réécrivez pas l'historique distant sans décision explicite.",
        )
    if status is UpdateStatus.DIVERGED:
        return (
            "DIVERGED — Automatic update refused. Les historiques locaux et distants "
            "ont divergé. Aucune opération destructive n'est proposée ; résolvez la "
            "divergence manuellement.",
            "Intégrez ou résolvez la divergence manuellement, puis relancez `netlab update check`.",
        )
    if status is UpdateStatus.NO_UPSTREAM:
        return (
            "Aucune branche distante suivie n'est configurée pour la branche locale.",
            "Sélectionnez explicitement --remote et --branch, ou configurez un upstream Git.",
        )
    if status is UpdateStatus.NETWORK_ERROR:
        return (
            "Remote inaccessible : délai dépassé ou erreur Git/réseau. "
            "Aucun identifiant ni secret n'est affiché.",
            "Vérifiez la connectivité et la configuration Git, puis réessayez.",
        )
    return (
        "Relation impossible à déterminer sans fetch ou branche distante introuvable.",
        "Vérifiez --remote et --branch, ou exécutez `netlab update fetch` puis relancez `netlab update check`.",
    )


def _classify_git_failure(
    stderr: str,
    *,
    timed_out: bool = False,
    git_missing: bool = False,
) -> str:
    """Classify a failed ``git ls-remote`` without exposing raw stderr.

    Returns a safe token used only to decide whether a network retry is
    relevant: ``network``, ``auth`` or ``local`` (Git missing/unusable).
    """
    if git_missing:
        return "local"
    if timed_out:
        return "network"
    lowered = (stderr or "").lower()
    auth_markers = (
        "authentication failed",
        "could not read username",
        "terminal prompts disabled",
        "permission denied",
        "access denied",
        "authorization failed",
        "invalid username or password",
        "host key verification failed",
        "repository not found",
        "returned error: 401",
        "returned error: 403",
        "error: 401",
        "error: 403",
    )
    if any(marker in lowered for marker in auth_markers):
        return "auth"
    return "network"


# ---------------------------------------------------------------------------
# check — strictement non destructif (ls-remote uniquement, jamais fetch)
# ---------------------------------------------------------------------------


def check_repository(
    repo_path: Optional[Path] = None,
    remote: Optional[str] = None,
    branch: Optional[str] = None,
) -> UpdateCheckResult:
    """Compare local HEAD with the remote branch head using ``ls-remote`` only."""
    context = resolve_repository(repo_path)
    head = _run_git(context.root, ["rev-parse", "--verify", "HEAD^{commit}"])
    local_sha = head.stdout.strip() if head.returncode == 0 else None
    if local_sha is None or not _SHA_RE.match(local_sha):
        raise RepositoryUpdateError("Impossible de lire le commit local HEAD.")

    if context.detached:
        message = (
            "HEAD est détachée : aucune branche locale n'est sélectionnée. "
            "Basculez manuellement vers une branche locale, puis relancez la commande."
        )
        return UpdateCheckResult(
            repository=str(context.root),
            local_branch=None,
            remote=remote,
            remote_branch=branch,
            tracking_ref=None,
            local_sha=local_sha,
            remote_sha=None,
            status=UpdateStatus.UNKNOWN,
            message=message,
            action="Basculez manuellement vers une branche locale ; aucune bascule automatique n'est effectuée.",
            detached=True,
        )

    target, explicit, upstream_configured = _resolve_target(context, remote, branch)
    if target is None:
        message, action = _check_message(UpdateStatus.NO_UPSTREAM, "none")
        return UpdateCheckResult(
            repository=str(context.root),
            local_branch=context.branch,
            remote=None,
            remote_branch=None,
            tracking_ref=None,
            local_sha=local_sha,
            remote_sha=None,
            status=UpdateStatus.NO_UPSTREAM,
            message=message,
            action=action,
        )

    target_remote, target_branch = target
    tracking_ref = f"refs/remotes/{target_remote}/{target_branch}"
    remote_ref = f"refs/heads/{target_branch}"

    # IMPORTANT: check uses only ls-remote. It must never run git fetch.
    ls_remote = _run_git(
        context.root,
        ["ls-remote", "--heads", target_remote, remote_ref],
        timeout=NETWORK_TIMEOUT_SECONDS,
    )
    if ls_remote.timed_out or ls_remote.git_missing or ls_remote.returncode != 0:
        message, action = _check_message(UpdateStatus.NETWORK_ERROR, "none")
        failure_kind = _classify_git_failure(
            ls_remote.stderr,
            timed_out=ls_remote.timed_out,
            git_missing=ls_remote.git_missing,
        )
        return UpdateCheckResult(
            repository=str(context.root),
            local_branch=context.branch,
            remote=target_remote,
            remote_branch=target_branch,
            tracking_ref=tracking_ref,
            local_sha=local_sha,
            remote_sha=None,
            status=UpdateStatus.NETWORK_ERROR,
            message=message,
            action=action,
            upstream_configured=upstream_configured,
            failure_kind=failure_kind,
        )

    remote_sha: Optional[str] = None
    for line in ls_remote.stdout.splitlines():
        parts = line.split()
        if len(parts) == 2 and parts[1] == remote_ref and _SHA_RE.match(parts[0]):
            remote_sha = parts[0]
            break

    if remote_sha is None:
        return UpdateCheckResult(
            repository=str(context.root),
            local_branch=context.branch,
            remote=target_remote,
            remote_branch=target_branch,
            tracking_ref=tracking_ref,
            local_sha=local_sha,
            remote_sha=None,
            status=UpdateStatus.UNKNOWN,
            message=(
                f"La branche distante '{target_branch}' est introuvable sur le remote "
                f"'{target_remote}'. La relation ne peut pas être déterminée."
            ),
            action="Vérifiez --remote et --branch, puis relancez `netlab update check`.",
            upstream_configured=upstream_configured,
        )

    relation = _relation(context.root, local_sha, remote_sha)
    status = _status_from_relation(relation)
    message, action = _check_message(status, relation)
    return UpdateCheckResult(
        repository=str(context.root),
        local_branch=context.branch,
        remote=target_remote,
        remote_branch=target_branch,
        tracking_ref=tracking_ref,
        local_sha=local_sha,
        remote_sha=remote_sha,
        status=status,
        message=message,
        action=action,
        upstream_configured=upstream_configured,
    )


# ---------------------------------------------------------------------------
# fetch — explicite, sans modification du HEAD ni du workspace
# ---------------------------------------------------------------------------


def fetch_repository(
    repo_path: Optional[Path] = None,
    remote: Optional[str] = None,
    branch: Optional[str] = None,
) -> FetchResult:
    """Fetch the selected remote branch into its remote-tracking ref only."""
    context = resolve_repository(repo_path)
    head = _run_git(context.root, ["rev-parse", "--verify", "HEAD^{commit}"])
    local_sha = head.stdout.strip() if head.returncode == 0 else None
    if local_sha is None or not _SHA_RE.match(local_sha):
        raise RepositoryUpdateError("Impossible de lire le commit local HEAD.")

    if context.detached:
        message, _ = _check_message(UpdateStatus.UNKNOWN, "none")
        return FetchResult(
            ok=False,
            repository=str(context.root),
            local_branch=None,
            remote=remote,
            remote_branch=branch,
            tracking_ref=None,
            local_sha=local_sha,
            fetched_sha=None,
            status=UpdateStatus.UNKNOWN,
            message=(
                "HEAD est détachée : aucune branche locale n'est sélectionnée. "
                "Basculez manuellement vers une branche locale avant fetch."
            ),
        )

    target, explicit, upstream_configured = _resolve_target(context, remote, branch)
    if target is None:
        message, _ = _check_message(UpdateStatus.NO_UPSTREAM, "none")
        return FetchResult(
            ok=False,
            repository=str(context.root),
            local_branch=context.branch,
            remote=None,
            remote_branch=None,
            tracking_ref=None,
            local_sha=local_sha,
            fetched_sha=None,
            status=UpdateStatus.NO_UPSTREAM,
            message=message,
        )

    target_remote, target_branch = target
    tracking_ref = f"refs/remotes/{target_remote}/{target_branch}"
    refspec = f"+refs/heads/{target_branch}:{tracking_ref}"

    fetched = _run_git(
        context.root,
        ["fetch", "--no-tags", target_remote, refspec],
        timeout=FETCH_TIMEOUT_SECONDS,
    )
    if fetched.timed_out or fetched.git_missing or fetched.returncode != 0:
        # Distinguish a missing remote branch from an unreachable remote when
        # the remote itself answers. Never expose raw Git stderr (may contain
        # a credentialed URL).
        probe = _run_git(
            context.root,
            ["ls-remote", "--heads", target_remote, f"refs/heads/{target_branch}"],
            timeout=NETWORK_TIMEOUT_SECONDS,
        )
        branch_missing = (
            not probe.timed_out
            and not probe.git_missing
            and probe.returncode == 0
            and not probe.stdout.strip()
        )
        if branch_missing:
            return FetchResult(
                ok=False,
                repository=str(context.root),
                local_branch=context.branch,
                remote=target_remote,
                remote_branch=target_branch,
                tracking_ref=tracking_ref,
                local_sha=local_sha,
                fetched_sha=None,
                status=UpdateStatus.UNKNOWN,
                message=(
                    f"Fetch refusé : la branche distante '{target_branch}' est "
                    f"introuvable sur le remote '{target_remote}'."
                ),
            )
        message, _ = _check_message(UpdateStatus.NETWORK_ERROR, "none")
        return FetchResult(
            ok=False,
            repository=str(context.root),
            local_branch=context.branch,
            remote=target_remote,
            remote_branch=target_branch,
            tracking_ref=tracking_ref,
            local_sha=local_sha,
            fetched_sha=None,
            status=UpdateStatus.NETWORK_ERROR,
            message=message,
        )

    target_sha_result = _run_git(
        context.root,
        ["rev-parse", "--verify", f"{tracking_ref}^{{commit}}"],
    )
    fetched_sha = target_sha_result.stdout.strip() if target_sha_result.returncode == 0 else None
    if fetched_sha is None or not _SHA_RE.match(fetched_sha):
        return FetchResult(
            ok=False,
            repository=str(context.root),
            local_branch=context.branch,
            remote=target_remote,
            remote_branch=target_branch,
            tracking_ref=tracking_ref,
            local_sha=local_sha,
            fetched_sha=None,
            status=UpdateStatus.UNKNOWN,
            message="La référence remote-tracking n'a pas pu être lue après le fetch.",
        )

    relation = _relation(context.root, local_sha, fetched_sha)
    status = _status_from_relation(relation)
    if status is UpdateStatus.UP_TO_DATE:
        message = "Fetch terminé. La branche locale et la référence distante sont au même commit."
    elif status is UpdateStatus.UPDATE_AVAILABLE:
        message = (
            "Fetch terminé. La branche distante est en avance sur la branche locale. "
            "Exécutez `netlab update apply` pour une mise à jour strictement fast-forward."
        )
    elif status is UpdateStatus.LOCAL_AHEAD:
        message = (
            "Fetch terminé. La branche locale est en avance sur la branche distante. "
            "Aucune mise à jour n'est à appliquer."
        )
    elif status is UpdateStatus.DIVERGED:
        message = (
            "Fetch terminé. Les historiques locaux et distants ont divergé. "
            "L'application automatique sera refusée ; aucune opération destructive n'est proposée."
        )
    else:
        message = "Fetch terminé, mais la relation entre les historiques reste indéterminée."

    return FetchResult(
        ok=True,
        repository=str(context.root),
        local_branch=context.branch,
        remote=target_remote,
        remote_branch=target_branch,
        tracking_ref=tracking_ref,
        local_sha=local_sha,
        fetched_sha=fetched_sha,
        status=status,
        message=message,
    )


# ---------------------------------------------------------------------------
# apply — strictement fast-forward, toutes préconditions avant modification
# ---------------------------------------------------------------------------


def _operation_in_progress(root: Path) -> Optional[str]:
    """Return the name of an in-progress Git operation, if any."""
    markers = (
        ("MERGE_HEAD", "merge"),
        ("REBASE_HEAD", "rebase"),
        ("CHERRY_PICK_HEAD", "cherry-pick"),
        ("REVERT_HEAD", "revert"),
    )
    for marker, label in markers:
        path = _git_path(root, marker)
        if path is not None and path.exists():
            return label
    for directory, label in (("rebase-merge", "rebase"), ("rebase-apply", "rebase")):
        path = _git_path(root, directory)
        if path is not None and path.exists():
            return label
    return None


def _tracked_changes(root: Path) -> List[str]:
    """List near-worktree issues affecting tracked files only."""
    result = _run_git(root, ["status", "--porcelain=v1", "--untracked-files=no"])
    if result.returncode != 0:
        return ["<statut Git indisponible>"]
    files: List[str] = []
    for line in result.stdout.splitlines():
        if not line.strip():
            continue
        # Porcelain v1: XY<space>PATH (rename/copy may add " -> PATH").
        path = line[3:] if len(line) > 3 else line.strip()
        if " -> " in path:
            path = path.split(" -> ", 1)[1]
        files.append(path)
    return files


def _untracked_conflicts(root: Path, target_sha: str) -> Tuple[str, ...]:
    """Return untracked paths that the fast-forward could overwrite/delete."""
    diff = _run_git(
        root,
        ["diff", "--name-only", "-z", "--no-renames", "HEAD", target_sha],
    )
    if diff.returncode != 0:
        return ("<liste des fichiers modifiés indisponible>",)
    changed = {item for item in diff.stdout.split("\0") if item}
    untracked_result = _run_git(root, ["ls-files", "--others", "-z"])
    if untracked_result.returncode != 0:
        return ()
    untracked = [item for item in untracked_result.stdout.split("\0") if item]
    conflicts = set()
    for path in untracked:
        for changed_path in changed:
            if (
                path == changed_path
                or path.startswith(changed_path + "/")
                or changed_path.startswith(path + "/")
            ):
                conflicts.add(path)
                break
    return tuple(sorted(conflicts))


def _refusal(
    context: RepositoryContext,
    old_sha: str,
    target_remote: Optional[str],
    target_branch: Optional[str],
    tracking_ref: Optional[str],
    status: UpdateStatus,
    reason: str,
    blocked: Tuple[str, ...] = (),
) -> ApplyResult:
    """Build a refused ApplyResult without any repository mutation."""
    return ApplyResult(
        applied=False,
        already_up_to_date=False,
        repository=str(context.root),
        local_branch=context.branch,
        remote=target_remote,
        remote_branch=target_branch,
        tracking_ref=tracking_ref,
        old_sha=old_sha,
        new_sha=None,
        status=status,
        reason=reason,
        blocked_files=blocked,
    )


def apply_repository(
    repo_path: Optional[Path] = None,
    remote: Optional[str] = None,
    branch: Optional[str] = None,
) -> ApplyResult:
    """Apply a strictly fast-forward update after checking all preconditions."""
    context = resolve_repository(repo_path)
    head = _run_git(context.root, ["rev-parse", "--verify", "HEAD^{commit}"])
    old_sha = head.stdout.strip() if head.returncode == 0 else None
    if old_sha is None or not _SHA_RE.match(old_sha):
        raise RepositoryUpdateError("Impossible de lire le commit local HEAD.")

    # Precondition 2: local branch identified and not detached.
    if context.detached or context.branch is None:
        return _refusal(
            context,
            old_sha,
            remote,
            branch,
            None,
            UpdateStatus.UNKNOWN,
            "APPLY REFUSED — Branche locale détachée. Basculez manuellement vers une branche locale avant d'appliquer une mise à jour.",
        )

    # Precondition 3: upstream identified without ambiguity (or explicit pair).
    target, explicit, upstream_configured = _resolve_target(context, remote, branch)
    if target is None:
        return _refusal(
            context,
            old_sha,
            None,
            None,
            None,
            UpdateStatus.NO_UPSTREAM,
            "APPLY REFUSED — Aucune branche distante suivie. Sélectionnez --remote et --branch ensemble, ou configurez un upstream Git.",
        )

    target_remote, target_branch = target
    tracking_ref = f"refs/remotes/{target_remote}/{target_branch}"

    # Precondition 4: remote-tracking reference has been fetched already.
    fetched = _run_git(
        context.root,
        ["rev-parse", "--verify", f"{tracking_ref}^{{commit}}"],
    )
    target_sha = fetched.stdout.strip() if fetched.returncode == 0 else None
    if target_sha is None or not _SHA_RE.match(target_sha):
        return _refusal(
            context,
            old_sha,
            target_remote,
            target_branch,
            tracking_ref,
            UpdateStatus.UNKNOWN,
            "APPLY REFUSED — Référence distante non récupérée. Exécutez `netlab update fetch` avant `netlab update apply`.",
        )

    relation = _relation(context.root, old_sha, target_sha)
    if relation == "up_to_date":
        return ApplyResult(
            applied=False,
            already_up_to_date=True,
            repository=str(context.root),
            local_branch=context.branch,
            remote=target_remote,
            remote_branch=target_branch,
            tracking_ref=tracking_ref,
            old_sha=old_sha,
            new_sha=old_sha,
            status=UpdateStatus.UP_TO_DATE,
            reason="La branche locale est déjà au même commit que la référence distante récupérée.",
        )
    if relation == "local_ahead":
        return _refusal(
            context,
            old_sha,
            target_remote,
            target_branch,
            tracking_ref,
            UpdateStatus.LOCAL_AHEAD,
            "APPLY REFUSED — La branche locale est en avance sur la référence distante. Aucune mise à jour fast-forward n'est possible.",
        )
    if relation == "diverged":
        return _refusal(
            context,
            old_sha,
            target_remote,
            target_branch,
            tracking_ref,
            UpdateStatus.DIVERGED,
            "DIVERGED — Automatic update refused. Les historiques locaux et distants ont divergé ; aucune opération destructive n'est proposée.",
        )
    if relation == "remote_not_local" or relation == "unknown":
        return _refusal(
            context,
            old_sha,
            target_remote,
            target_branch,
            tracking_ref,
            UpdateStatus.UNKNOWN,
            "APPLY REFUSED — La relation entre les historiques ne peut pas être vérifiée. Exécutez `netlab update fetch`, puis relancez `netlab update check`.",
        )

    # Preconditions 5 and 6: remote is ahead and HEAD is its ancestor.
    is_ancestor = _run_git(
        context.root,
        ["merge-base", "--is-ancestor", old_sha, target_sha],
    )
    if is_ancestor.returncode != 0:
        return _refusal(
            context,
            old_sha,
            target_remote,
            target_branch,
            tracking_ref,
            UpdateStatus.DIVERGED,
            "DIVERGED — Automatic update refused. HEAD local n'est pas un ancêtre de la référence distante.",
        )

    # Precondition 7: no staged or unstaged change on tracked files.
    tracked_dirty = _tracked_changes(context.root)
    if tracked_dirty:
        return _refusal(
            context,
            old_sha,
            target_remote,
            target_branch,
            tracking_ref,
            UpdateStatus.UPDATE_AVAILABLE,
            "APPLY REFUSED — Des modifications locales suivies sont présentes (staged ou unstaged). Aucune modification locale n'a été touchée.",
            tuple(tracked_dirty),
        )

    # Precondition 8: no merge, rebase, cherry-pick or revert in progress.
    operation = _operation_in_progress(context.root)
    if operation is not None:
        return _refusal(
            context,
            old_sha,
            target_remote,
            target_branch,
            tracking_ref,
            UpdateStatus.UPDATE_AVAILABLE,
            f"APPLY REFUSED — Une opération Git est déjà en cours ({operation}). Terminez-la ou abandonnez-la manuellement avant de réessayer.",
        )

    # Precondition 9: no untracked file would be overwritten or deleted.
    conflicts = _untracked_conflicts(context.root, target_sha)
    if conflicts:
        return _refusal(
            context,
            old_sha,
            target_remote,
            target_branch,
            tracking_ref,
            UpdateStatus.UPDATE_AVAILABLE,
            "APPLY REFUSED — Des fichiers non suivis seraient écrasés ou supprimés par la mise à jour. Aucun fichier n'a été modifié.",
            conflicts,
        )

    # Execute only a fast-forward merge; Git enforces --ff-only as a second guard.
    merged = _run_git(
        context.root,
        ["merge", "--ff-only", "--no-edit", target_sha],
        timeout=APPLY_TIMEOUT_SECONDS,
    )
    if merged.timed_out or merged.git_missing or merged.returncode != 0:
        return _refusal(
            context,
            old_sha,
            target_remote,
            target_branch,
            tracking_ref,
            UpdateStatus.UNKNOWN,
            "APPLY REFUSED — Git a refusé la mise à jour fast-forward. Aucun changement non fast-forward n'a été appliqué.",
        )

    new_head = _run_git(context.root, ["rev-parse", "--verify", "HEAD^{commit}"])
    new_sha = new_head.stdout.strip() if new_head.returncode == 0 else None
    if new_sha != target_sha:
        return ApplyResult(
            applied=False,
            already_up_to_date=False,
            repository=str(context.root),
            local_branch=context.branch,
            remote=target_remote,
            remote_branch=target_branch,
            tracking_ref=tracking_ref,
            old_sha=old_sha,
            new_sha=new_sha,
            status=UpdateStatus.UNKNOWN,
            reason=(
                "APPLY REFUSED — Vérification post-application échouée : HEAD ne "
                "correspond pas au commit cible. Aucune réparation automatique n'est tentée."
            ),
        )

    return ApplyResult(
        applied=True,
        already_up_to_date=False,
        repository=str(context.root),
        local_branch=context.branch,
        remote=target_remote,
        remote_branch=target_branch,
        tracking_ref=tracking_ref,
        old_sha=old_sha,
        new_sha=new_sha,
        status=UpdateStatus.UP_TO_DATE,
        reason=(
            f"Mise à jour fast-forward appliquée : {_shorten(old_sha)} → {_shorten(new_sha)}. "
            "Les fichiers non suivis et les modifications locales n'ont pas été touchés."
        ),
    )
