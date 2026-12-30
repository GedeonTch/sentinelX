"""core/update_recovery.py — Rattrapage réseau unique d'une vérification hebdomadaire.

Lorsqu'une vérification planifiée échoue à cause d'une absence d'accès réseau
(``NETWORK ERROR``), SentinelX enregistre un état ``RETRY_PENDING`` et active
un sondeur léger toutes les 5 minutes. Le sondeur vérifie uniquement la
disponibilité du serveur Git configuré (connexion TCP sur l'hôte et le port du
remote, ou présence du dépôt local) ; il ne lance jamais ``git ls-remote``
pendant les sondages.

Quand le serveur redevient accessible :

1. un verrou ``flock`` empêche toute exécution concurrente ;
2. la tentative unique est marquée consommée AVANT l'exécution ;
3. une seule vérification Git en lecture seule est exécutée ;
4. le résultat final est enregistré et le sondeur est arrêté.

Contrat de sécurité :

- aucun ``fetch``, ``apply``, ``pull``, ``merge``, ``rebase``, ``reset`` ou
  ``clean`` automatique ; le dépôt n'est jamais modifié ;
- aucun identifiant ni URL complète n'est enregistré (seuls le nom du remote,
  le dépôt, les statuts, SHA et dates sont conservés) ;
- aucun service système root, aucun ``sudo``, aucune dépendance nouvelle ;
- les sondages n'appellent pas Git sur le réseau ; seule la vérification
  unique après reconnexion exécute ``git ls-remote`` ;
- la programmation Git reste strictement hebdomadaire : le timer de sondage
  n'est activé que tant qu'un rattrapage est en attente.

Règles du dépôt respectées ici :
- ZERO print() — l'affichage passe par core/logger.py dans la CLI
- ZERO import sqlite3
- ZERO dépendance nouvelle
- fonctions entièrement typées
"""

from __future__ import annotations

import contextlib
import datetime as _dt
import fcntl
import os
import re
import socket
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Dict, Iterator, List, Mapping, Optional
from urllib.parse import unquote, urlsplit

from core import repository_updater as ru
from core import update_schedule as us
from core.repository_updater import (
    RepositoryUpdateError,
    UpdateCheckResult,
    UpdateStatus,
)

RETRY_STATE_FILE_NAME: str = "retry_state.json"
RETRY_LOCK_FILE_NAME: str = "retry.lock"
RETRY_SERVICE_UNIT_NAME: str = "sentinelx-update-check-retry.service"
RETRY_TIMER_UNIT_NAME: str = "sentinelx-update-check-retry.timer"
RETRY_POLL_INTERVAL: str = "5min"
PROBE_TIMEOUT_SECONDS: float = 3.0
RETRY_SCHEMA_VERSION: int = 1

CHECKED_SUCCESS: str = "CHECKED_SUCCESS"
RETRY_PENDING: str = "RETRY_PENDING"
RETRY_RUNNING: str = "RETRY_RUNNING"
RETRY_COMPLETED: str = "RETRY_COMPLETED"
RETRY_FAILED: str = "RETRY_FAILED"
RETRY_EXHAUSTED: str = "RETRY_EXHAUSTED"
RETRY_STATES: frozenset[str] = frozenset(
    {
        CHECKED_SUCCESS,
        RETRY_PENDING,
        RETRY_RUNNING,
        RETRY_COMPLETED,
        RETRY_FAILED,
        RETRY_EXHAUSTED,
    }
)

SUCCESS_STATUSES: frozenset[str] = us.SUCCESS_STATUSES

DEFAULT_PORTS: Mapping[str, int] = {
    "http": 80,
    "https": 443,
    "ssh": 22,
    "git": 9418,
    "git+ssh": 22,
    "ssh+git": 22,
}

_SCP_LIKE_RE = re.compile(
    r"^(?:[^@/\s]+@)?(?P<host>\[[^\]]+\]|[^:/\s]+):(?P<path>.+)$"
)


class UpdateRecoveryError(us.UpdateScheduleError):
    """Erreur locale sûre du mécanisme de rattrapage réseau."""


@dataclass(frozen=True)
class ProbeTarget:
    """Cible réseau/local sûre issue du remote Git (sans identifiants).

    ``kind`` vaut ``tcp`` (serveur réseau, avec schéma hôte et port) ou
    ``file`` (dépôt local). Aucune URL complète ni identifiant n'est conservé.
    """

    kind: str
    host: Optional[str] = None
    port: Optional[int] = None
    scheme: Optional[str] = None
    path: Optional[Path] = None


# ---------------------------------------------------------------------------
# Occurrence hebdomadaire
# ---------------------------------------------------------------------------


def weekly_occurrence_id(
    moment: Optional[_dt.datetime] = None,
    *,
    local_tz: Optional[_dt.tzinfo] = None,
) -> str:
    """Return the stable ISO week identifier (``YYYY-Www``) of an occurrence.

    The identity uses the calendar of the local system timezone (the same
    timezone as the ``OnCalendar=Mon *-*-* 09:00:00`` systemd user timer), not
    UTC: an invocation on Sunday evening UTC that is already Monday local
    belongs to the local week of the configured weekly check. ``local_tz`` is
    exposed for deterministic tests; production callers use the local zone.
    """
    value = moment if moment is not None else _dt.datetime.now().astimezone()
    if value.tzinfo is None:
        value = value.astimezone()
    if local_tz is not None:
        value = value.astimezone(local_tz)
    else:
        value = value.astimezone()
    iso = value.isocalendar()
    return f"{iso[0]}-W{iso[1]:02d}"


# ---------------------------------------------------------------------------
# État de rattrapage
# ---------------------------------------------------------------------------


def retry_state_path(state_dir: Optional[Path] = None) -> Path:
    """Return ``~/.netlab/update_check/retry_state.json`` or an override."""
    return us.state_directory(state_dir) / RETRY_STATE_FILE_NAME


def load_retry_state(state_dir: Optional[Path] = None) -> Dict[str, Any]:
    """Read the retry state (empty dict when absent or unreadable)."""
    data = us._read_json(retry_state_path(state_dir))
    return data if data is not None else {}


def save_retry_state(
    state: Mapping[str, Any],
    *,
    state_dir: Optional[Path] = None,
    now: Optional[_dt.datetime] = None,
) -> Path:
    """Atomically persist the retry state with mode 0600 (directory 0700)."""
    directory = us._ensure_directory(
        us.state_directory(state_dir),
        "état de rattrapage réseau",
        mode=0o700,
    )
    data = dict(state)
    data["schema_version"] = RETRY_SCHEMA_VERSION
    data["updated_at"] = us._iso_utc(now)
    path = directory / RETRY_STATE_FILE_NAME
    us._atomic_write_json(path, data)
    return path


@contextlib.contextmanager
def retry_lock(
    state_dir: Optional[Path] = None,
) -> Iterator[bool]:
    """Acquire a non-blocking advisory lock; yields False if already held."""
    us._refuse_root("verrou de rattrapage réseau")
    directory = us._ensure_directory(
        us.state_directory(state_dir),
        "état de rattrapage réseau",
        mode=0o700,
    )
    path = directory / RETRY_LOCK_FILE_NAME
    if path.is_symlink():
        raise UpdateRecoveryError(
            "Verrou refusé : retry.lock est un lien symbolique."
        )
    flags = os.O_CREAT | os.O_RDWR | getattr(os, "O_NOFOLLOW", 0)
    try:
        fd = os.open(str(path), flags, 0o600)
    except OSError as exc:
        raise UpdateRecoveryError(
            "Verrou refusé : retry.lock n'est pas accessible."
        ) from exc
    acquired = False
    try:
        try:
            os.fchmod(fd, 0o600)
        except OSError:
            pass
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            acquired = True
        except (BlockingIOError, OSError):
            acquired = False
        yield acquired
    finally:
        if acquired:
            try:
                fcntl.flock(fd, fcntl.LOCK_UN)
            except OSError:
                pass
        os.close(fd)


# ---------------------------------------------------------------------------
# Sonde de disponibilité du remote (sans git ls-remote)
# ---------------------------------------------------------------------------


def resolve_remote_url(
    repo_path: Path,
    *,
    remote: Optional[str] = None,
) -> Optional[str]:
    """Read the configured remote URL locally (no network, no ls-remote)."""
    root = Path(repo_path)
    target_remote = remote
    if not target_remote:
        branch_result = ru._run_git(
            root, ["symbolic-ref", "--quiet", "--short", "HEAD"]
        )
        if branch_result.returncode != 0 or not branch_result.stdout.strip():
            return None
        branch = branch_result.stdout.strip()
        remote_result = ru._run_git(
            root, ["config", "--get", f"branch.{branch}.remote"]
        )
        if remote_result.returncode != 0:
            return None
        target_remote = remote_result.stdout.strip()
        if not target_remote or target_remote == ".":
            return None
    if target_remote.startswith("-") or any(
        ch in target_remote for ch in "\r\n\t "
    ):
        return None
    url_result = ru._run_git(root, ["remote", "get-url", target_remote])
    if url_result.returncode != 0:
        return None
    url = url_result.stdout.strip()
    return url or None


def parse_remote_target(url: Optional[str]) -> Optional[ProbeTarget]:
    """Parse a Git remote URL into a safe probe target.

    Supports ``http(s)://``, ``ssh://``, ``git://``, ``git+ssh://``,
    ``ssh+git://``, SCP-like ``user@host:path`` and local paths/``file://``.
    The returned target never contains a username, password or token.
    """
    if not url or not url.strip():
        return None
    raw = url.strip()
    if "://" not in raw:
        # Local filesystem path (absolute, relative or home-relative).
        if raw.startswith(("/", ".", "~")):
            return ProbeTarget(kind="file", path=Path(raw).expanduser())
        scp = _SCP_LIKE_RE.match(raw)
        if scp is None:
            # Plain relative path without colon is a local path.
            if ":" not in raw:
                return ProbeTarget(kind="file", path=Path(raw))
            return None
        host = scp.group("host").strip("[]")
        if not host:
            return None
        return ProbeTarget(
            kind="tcp", host=host, port=DEFAULT_PORTS["ssh"], scheme="ssh"
        )
    try:
        parts = urlsplit(raw)
    except ValueError:
        return None
    scheme = parts.scheme.lower()
    if scheme == "file":
        path = unquote(parts.path)
        if not path:
            return None
        return ProbeTarget(kind="file", path=Path(path))
    if scheme not in DEFAULT_PORTS:
        return None
    host = parts.hostname
    if not host:
        return None
    try:
        port = parts.port or DEFAULT_PORTS[scheme]
    except ValueError:
        return None
    if not (1 <= port <= 65535):
        return None
    return ProbeTarget(kind="tcp", host=host, port=port, scheme=scheme)


def resolve_probe_target(
    repo_path: Path,
    *,
    remote: Optional[str] = None,
) -> Optional[ProbeTarget]:
    """Resolve the configured Git server probe target for ``repo_path``."""
    return parse_remote_target(resolve_remote_url(repo_path, remote=remote))


def _default_tcp_connector(host: str, port: int, timeout: float) -> bool:
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


def probe_target_reachable(
    target: ProbeTarget,
    *,
    base_dir: Optional[Path] = None,
    connector: Optional[Callable[[str, int, float], bool]] = None,
    timeout: float = PROBE_TIMEOUT_SECONDS,
) -> bool:
    """Check reachability of one remote without running any Git network call."""
    if target.kind == "file":
        if target.path is None:
            return False
        path = target.path
        if not path.is_absolute() and base_dir is not None:
            path = Path(base_dir) / path
        return path.exists()
    if target.kind != "tcp" or not target.host or not target.port:
        return False
    connect = connector or _default_tcp_connector
    try:
        return bool(connect(target.host, target.port, timeout))
    except OSError:
        return False


def is_remote_reachable(
    repo_path: Path,
    *,
    remote: Optional[str] = None,
    connector: Optional[Callable[[str, int, float], bool]] = None,
    timeout: float = PROBE_TIMEOUT_SECONDS,
) -> bool:
    """Return True when the configured Git server target answers."""
    target = resolve_probe_target(repo_path, remote=remote)
    if target is None:
        return False
    return probe_target_reachable(
        target,
        base_dir=Path(repo_path),
        connector=connector,
        timeout=timeout,
    )


# ---------------------------------------------------------------------------
# Unités systemd --user du sondeur (actives uniquement si rattrapage en attente)
# ---------------------------------------------------------------------------


def retry_service_command_tokens(
    executable: str,
    remote: Optional[str] = None,
    branch: Optional[str] = None,
) -> List[str]:
    """Return the exact argv the retry probe service runs (read-only)."""
    tokens = [executable, "update", "check", "--scheduled", "--retry-probe"]
    if remote is not None and branch is not None:
        tokens.extend(["--remote", remote, "--branch", branch])
    return tokens


def render_retry_service_unit(
    executable: str,
    repository: Path,
    remote: Optional[str] = None,
    branch: Optional[str] = None,
) -> str:
    """Render the user service that runs only the lightweight retry probe."""
    tokens = retry_service_command_tokens(executable, remote, branch)
    exec_start = " ".join(us._systemd_arg(token) for token in tokens)
    return (
        "[Unit]\n"
        "Description=SentinelX Git update check network retry probe (read-only)\n"
        "\n"
        "[Service]\n"
        "Type=oneshot\n"
        f"WorkingDirectory={us._systemd_arg(str(repository))}\n"
        f"ExecStart={exec_start}\n"
        "Environment=GIT_TERMINAL_PROMPT=0\n"
        "Environment=GIT_ASKPASS=/bin/true\n"
        "Environment=SSH_ASKPASS=/bin/true\n"
        "Environment=LC_ALL=C\n"
        f"TimeoutStartSec={us.SERVICE_TIMEOUT_SECONDS}\n"
    )


def render_retry_timer_unit() -> str:
    """Render the 5-minute probe timer (enabled only while RETRY_PENDING)."""
    return (
        "[Unit]\n"
        "Description=SentinelX Git update check network retry probe timer\n"
        "\n"
        "[Timer]\n"
        f"OnActiveSec={RETRY_POLL_INTERVAL}\n"
        f"OnUnitActiveSec={RETRY_POLL_INTERVAL}\n"
        "AccuracySec=30s\n"
        f"Unit={RETRY_SERVICE_UNIT_NAME}\n"
        "\n"
        "[Install]\n"
        "WantedBy=timers.target\n"
    )


def _install_unit_file(path: Path, expected: str) -> None:
    if path.is_symlink():
        raise UpdateRecoveryError(
            f"Unité de rattrapage refusée : {path.name} est un lien symbolique."
        )
    if path.exists():
        if not path.is_file():
            raise UpdateRecoveryError(
                f"Unité de rattrapage refusée : {path.name} n'est pas un fichier."
            )
        try:
            current = path.read_text(encoding="utf-8")
        except OSError as exc:
            raise UpdateRecoveryError(
                f"Unité de rattrapage refusée : lecture impossible de {path.name}."
            ) from exc
        if current == expected:
            return
        raise UpdateRecoveryError(
            "Une unité de rattrapage au contenu différent existe déjà. "
            "Aucun écrasement automatique n'est effectué."
        )
    us._atomic_write_text(path, expected, 0o644)


def ensure_retry_watcher(
    *,
    repo_path: Path,
    remote: Optional[str] = None,
    branch: Optional[str] = None,
    executable: Optional[str] = None,
    unit_dir: Optional[Path] = None,
    runner: Optional[Callable[..., Any]] = None,
) -> bool:
    """Install and enable the 5-minute retry probe timer for one pending retry."""
    us._refuse_root("activation du sondage de rattrapage réseau")
    if not us.systemd_user_available(runner=runner):
        return False
    resolved = us.resolve_installed_command(executable)
    service_text = render_retry_service_unit(
        resolved, Path(repo_path), remote, branch
    )
    timer_text = render_retry_timer_unit()
    units = us.unit_directory(unit_dir)
    us._ensure_directory(units, "unités systemd utilisateur")
    _install_unit_file(units / RETRY_SERVICE_UNIT_NAME, service_text)
    _install_unit_file(units / RETRY_TIMER_UNIT_NAME, timer_text)
    reloaded = us._run_systemctl(["daemon-reload"], runner=runner)
    if not reloaded.ok:
        return False
    enabled = us._run_systemctl(
        ["enable", "--now", RETRY_TIMER_UNIT_NAME], runner=runner
    )
    return enabled.ok


def stop_retry_watcher(
    *,
    unit_dir: Optional[Path] = None,
    runner: Optional[Callable[..., Any]] = None,
    stop_service: bool = False,
) -> bool:
    """Disable the retry probe timer and remove its user unit files."""
    units = us.unit_directory(unit_dir)
    service_path = units / RETRY_SERVICE_UNIT_NAME
    timer_path = units / RETRY_TIMER_UNIT_NAME
    present = (
        service_path.exists()
        or timer_path.exists()
        or service_path.is_symlink()
        or timer_path.is_symlink()
    )
    if not present:
        return False
    available = us.systemd_user_available(runner=runner)
    if available:
        us._run_systemctl(
            ["disable", "--now", RETRY_TIMER_UNIT_NAME], runner=runner
        )
        if stop_service:
            us._run_systemctl(["stop", RETRY_SERVICE_UNIT_NAME], runner=runner)
    for path in (timer_path, service_path):
        if path.is_symlink():
            raise UpdateRecoveryError(
                f"Unité de rattrapage refusée : {path.name} est un lien symbolique."
            )
        if path.is_file():
            try:
                path.unlink()
            except OSError as exc:
                raise UpdateRecoveryError(
                    f"Impossible de retirer l'unité de rattrapage {path.name}."
                ) from exc
    if available:
        us._run_systemctl(["daemon-reload"], runner=runner)
    return True


def _safe_stop_watcher(
    unit_dir: Optional[Path],
    runner: Optional[Callable[..., Any]],
    *,
    stop_service: bool = False,
) -> None:
    try:
        stop_retry_watcher(
            unit_dir=unit_dir, runner=runner, stop_service=stop_service
        )
    except Exception:
        pass


def _maybe_start_watcher(
    state: Mapping[str, Any],
    *,
    state_dir: Optional[Path],
    unit_dir: Optional[Path],
    runner: Optional[Callable[..., Any]],
    executable: Optional[str] = None,
) -> bool:
    """Start the probe only when a schedule configuration exists."""
    config = us.load_config(state_dir)
    if config is None:
        return False
    repository = state.get("repository") or config.repository
    remote = state.get("remote") if state.get("remote") is not None else config.remote
    branch = state.get("branch") if state.get("branch") is not None else config.branch
    try:
        return ensure_retry_watcher(
            repo_path=Path(str(repository)),
            remote=remote,
            branch=branch,
            executable=executable,
            unit_dir=unit_dir,
            runner=runner,
        )
    except Exception:
        return False


# ---------------------------------------------------------------------------
# Traitement d'un résultat hebdomadaire planifié
# ---------------------------------------------------------------------------


def _base_state(
    *,
    occurrence_id: str,
    state: str,
    moment: _dt.datetime,
    result: UpdateCheckResult,
    failure_kind: Optional[str],
) -> Dict[str, Any]:
    return {
        "state": state,
        "occurrence_id": occurrence_id,
        "initial_check_at": us._iso_utc(moment),
        "initial_check_result": result.status.value,
        "initial_failure_kind": failure_kind,
        "network_detected_at": None,
        "retry_attempt_at": None,
        "retry_result": None,
        "retry_consumed": False,
        "attempts": 0,
        "grouped_occurrences": [occurrence_id],
        "repository": result.repository,
        "remote": result.remote,
        "branch": result.remote_branch,
        "resolution": None,
        "interrupted_at": None,
        "interruption_reason": None,
        "last_error": None,
    }


def handle_scheduled_result(
    result: UpdateCheckResult,
    *,
    state_dir: Optional[Path] = None,
    unit_dir: Optional[Path] = None,
    runner: Optional[Callable[..., Any]] = None,
    now: Optional[_dt.datetime] = None,
    executable: Optional[str] = None,
) -> Dict[str, Any]:
    """Update retry state after one weekly scheduled check result.

    Success statuses (``UP TO DATE``, ``UPDATE AVAILABLE``, ``LOCAL AHEAD``,
    ``DIVERGED``) close the occurrence without retry. A genuine network
    failure records a single ``RETRY_PENDING`` entry (missed weeks are grouped)
    and starts the probe timer. Authentication errors never schedule a retry.
    """
    moment = now or us._utc_now()
    occurrence = weekly_occurrence_id(moment)
    status = result.status.value
    failure_kind = getattr(result, "failure_kind", None)
    existing = load_retry_state(state_dir)
    prev_state = existing.get("state")
    prev_occurrence = existing.get("occurrence_id")
    consumed = bool(existing.get("retry_consumed"))
    same_occurrence = prev_occurrence == occurrence

    # Idempotence A: an occurrence that already succeeded stays CHECKED_SUCCESS.
    # A later scheduled invocation in the same local weekly occurrence (success
    # or failure) never downgrades it and never creates a new retry; the
    # original success date, result and details stay consultable.
    if same_occurrence and prev_state == CHECKED_SUCCESS:
        _safe_stop_watcher(unit_dir, runner)
        return existing

    if status in SUCCESS_STATUSES:
        state = _base_state(
            occurrence_id=occurrence,
            state=CHECKED_SUCCESS,
            moment=moment,
            result=result,
            failure_kind=None,
        )
        state["resolution"] = "CHECKED_SUCCESS"
        save_retry_state(state, state_dir=state_dir, now=moment)
        _safe_stop_watcher(unit_dir, runner)
        return state

    if status == UpdateStatus.NETWORK_ERROR.value and failure_kind not in (
        "auth",
        "local",
    ):
        if same_occurrence and consumed:
            # Keep an existing terminal resolution (e.g. RETRY_INTERRUPTED)
            # instead of overwriting it on a later same-occurrence failure.
            if prev_state == RETRY_EXHAUSTED and existing.get("resolution"):
                _safe_stop_watcher(unit_dir, runner)
                return existing
            updated = dict(existing)
            updated["state"] = RETRY_EXHAUSTED
            updated["resolution"] = "RETRY_ALREADY_CONSUMED"
            save_retry_state(updated, state_dir=state_dir, now=moment)
            _safe_stop_watcher(unit_dir, runner)
            return updated
        if same_occurrence and prev_state in (
            RETRY_COMPLETED,
            RETRY_FAILED,
            RETRY_EXHAUSTED,
        ):
            updated = dict(existing)
            updated["state"] = RETRY_EXHAUSTED
            updated["resolution"] = "NO_SECOND_RETRY"
            save_retry_state(updated, state_dir=state_dir, now=moment)
            _safe_stop_watcher(unit_dir, runner)
            return updated
        if prev_state == RETRY_RUNNING and same_occurrence:
            # A retry is already consumed/running for this occurrence.
            return existing
        if prev_state == RETRY_PENDING and not consumed:
            grouped = list(existing.get("grouped_occurrences") or [])
            if occurrence not in grouped:
                grouped.append(occurrence)
            updated = dict(existing)
            updated["grouped_occurrences"] = grouped
            updated["latest_check_at"] = us._iso_utc(moment)
            updated["repository"] = result.repository
            updated["remote"] = result.remote
            updated["branch"] = result.remote_branch
            save_retry_state(updated, state_dir=state_dir, now=moment)
            _maybe_start_watcher(
                updated,
                state_dir=state_dir,
                unit_dir=unit_dir,
                runner=runner,
                executable=executable,
            )
            return updated
        state = _base_state(
            occurrence_id=occurrence,
            state=RETRY_PENDING,
            moment=moment,
            result=result,
            failure_kind=failure_kind or "network",
        )
        save_retry_state(state, state_dir=state_dir, now=moment)
        _maybe_start_watcher(
            state,
            state_dir=state_dir,
            unit_dir=unit_dir,
            runner=runner,
            executable=executable,
        )
        return state

    # Authentication/local/non-network failures never schedule a network retry.
    if failure_kind == "auth":
        resolution = "AUTH_ERROR_NO_NETWORK_RETRY"
    elif failure_kind == "local":
        resolution = "LOCAL_GIT_ERROR_NO_NETWORK_RETRY"
    else:
        resolution = f"NON_NETWORK_STATUS_({status})"
    state = _base_state(
        occurrence_id=occurrence,
        state=RETRY_EXHAUSTED,
        moment=moment,
        result=result,
        failure_kind=failure_kind,
    )
    state["resolution"] = resolution
    save_retry_state(state, state_dir=state_dir, now=moment)
    _safe_stop_watcher(unit_dir, runner)
    return state


# ---------------------------------------------------------------------------
# Sonde de rattrapage (exécutée toutes les 5 min uniquement si RETRY_PENDING)
# ---------------------------------------------------------------------------


def _normalize_interrupted_running(
    state: Mapping[str, Any],
    *,
    state_dir: Optional[Path],
    unit_dir: Optional[Path],
    runner: Optional[Callable[..., Any]],
    now: _dt.datetime,
) -> Dict[str, Any]:
    """Normalize an orphaned RETRY_RUNNING (caller holds retry.lock)."""
    updated = dict(state)
    updated["state"] = RETRY_EXHAUSTED
    updated["retry_consumed"] = True
    updated["attempts"] = max(int(state.get("attempts") or 0), 1)
    updated["interrupted_at"] = us._iso_utc(now)
    updated["interruption_reason"] = (
        "Tentative de rattrapage interrompue : verrou disponible et aucun "
        "processus actif."
    )
    updated["last_error"] = (
        state.get("last_error")
        or "Tentative interrompue avant l'enregistrement du résultat final."
    )
    updated["resolution"] = "RETRY_INTERRUPTED"
    save_retry_state(updated, state_dir=state_dir, now=now)
    _safe_stop_watcher(unit_dir, runner)
    return {
        "outcome": "interrupted",
        "retry_state": RETRY_EXHAUSTED,
        "retry_result": updated.get("retry_result"),
    }


def run_retry_probe(
    *,
    state_dir: Optional[Path] = None,
    unit_dir: Optional[Path] = None,
    runner: Optional[Callable[..., Any]] = None,
    connector: Optional[Callable[[str, int, float], bool]] = None,
    check_fn: Optional[Callable[..., UpdateCheckResult]] = None,
    now: Optional[_dt.datetime] = None,
) -> Dict[str, Any]:
    """Probe network availability and run at most one read-only retry check.

    The attempt is marked consumed atomically (state ``RETRY_RUNNING``) before
    the single check executes. Concurrent probes are prevented by ``retry.lock``.
    """
    moment = now or us._utc_now()
    config = us.load_config(state_dir)
    if config is None:
        _safe_stop_watcher(unit_dir, runner)
        return {
            "outcome": "no_schedule",
            "retry_state": load_retry_state(state_dir).get("state"),
        }
    try:
        with retry_lock(state_dir) as acquired:
            if not acquired:
                return {
                    "outcome": "locked",
                    "retry_state": load_retry_state(state_dir).get("state"),
                }
            state = load_retry_state(state_dir)
            current = state.get("state")
            if current == RETRY_RUNNING:
                # We hold retry.lock, so no other process is executing this
                # attempt: a persisted RETRY_RUNNING is orphaned after a crash
                # or interruption. The consumed attempt is never replayed.
                return _normalize_interrupted_running(
                    state,
                    state_dir=state_dir,
                    unit_dir=unit_dir,
                    runner=runner,
                    now=moment,
                )
            if current != RETRY_PENDING:
                _safe_stop_watcher(unit_dir, runner)
                return {
                    "outcome": "no_pending",
                    "retry_state": current,
                }
            if state.get("retry_consumed"):
                updated = dict(state)
                updated["state"] = RETRY_EXHAUSTED
                updated["resolution"] = "RETRY_ALREADY_CONSUMED"
                save_retry_state(updated, state_dir=state_dir, now=moment)
                _safe_stop_watcher(unit_dir, runner)
                return {
                    "outcome": "consumed",
                    "retry_state": RETRY_EXHAUSTED,
                }

            repository = Path(str(state.get("repository") or config.repository))
            remote = (
                state.get("remote")
                if state.get("remote") is not None
                else config.remote
            )
            branch = (
                state.get("branch")
                if state.get("branch") is not None
                else config.branch
            )
            target = resolve_probe_target(repository, remote=remote)
            if target is None:
                updated = dict(state)
                updated["state"] = RETRY_FAILED
                updated["retry_consumed"] = True
                updated["retry_attempt_at"] = us._iso_utc(moment)
                updated["retry_result"] = UpdateStatus.UNKNOWN.value
                updated["resolution"] = "REMOTE_NOT_RESOLVED"
                save_retry_state(updated, state_dir=state_dir, now=moment)
                _safe_stop_watcher(unit_dir, runner)
                return {
                    "outcome": "failed",
                    "retry_state": RETRY_FAILED,
                    "retry_result": UpdateStatus.UNKNOWN.value,
                }

            reachable = probe_target_reachable(
                target,
                base_dir=repository,
                connector=connector,
                timeout=PROBE_TIMEOUT_SECONDS,
            )
            if not reachable:
                # No write and no Git call while the server is unreachable.
                return {
                    "outcome": "unreachable",
                    "retry_state": RETRY_PENDING,
                }

            # Mark the single attempt consumed BEFORE executing it.
            updated = dict(state)
            updated["state"] = RETRY_RUNNING
            updated["retry_consumed"] = True
            updated["attempts"] = int(state.get("attempts") or 0) + 1
            updated["network_detected_at"] = us._iso_utc(moment)
            updated["retry_attempt_at"] = us._iso_utc(moment)
            save_retry_state(updated, state_dir=state_dir, now=moment)

            check = check_fn or ru.check_repository
            try:
                result = check(
                    repo_path=repository, remote=remote, branch=branch
                )
            except RepositoryUpdateError as exc:
                try:
                    us.record_scheduled_error(
                        str(exc),
                        repository=str(repository),
                        state_dir=state_dir,
                        checked_at=moment,
                    )
                except Exception:
                    pass
                failed = dict(updated)
                failed["state"] = RETRY_FAILED
                failed["retry_result"] = UpdateStatus.UNKNOWN.value
                failed["resolution"] = "RETRY_CHECK_ERROR"
                save_retry_state(failed, state_dir=state_dir, now=moment)
                _safe_stop_watcher(unit_dir, runner)
                return {
                    "outcome": "failed",
                    "retry_state": RETRY_FAILED,
                    "retry_result": UpdateStatus.UNKNOWN.value,
                }
            except Exception:
                failed = dict(updated)
                failed["state"] = RETRY_FAILED
                failed["retry_result"] = UpdateStatus.UNKNOWN.value
                failed["resolution"] = "RETRY_CHECK_ERROR"
                save_retry_state(failed, state_dir=state_dir, now=moment)
                _safe_stop_watcher(unit_dir, runner)
                return {
                    "outcome": "failed",
                    "retry_state": RETRY_FAILED,
                    "retry_result": UpdateStatus.UNKNOWN.value,
                }

            try:
                us.record_scheduled_check(
                    result, state_dir=state_dir, checked_at=moment
                )
            except Exception:
                pass

            status = result.status.value
            final = dict(updated)
            final["retry_result"] = status
            if status in SUCCESS_STATUSES:
                final["state"] = RETRY_COMPLETED
                final["resolution"] = "RETRY_COMPLETED"
                outcome = "retry_completed"
            else:
                final["state"] = RETRY_FAILED
                final["resolution"] = "RETRY_FAILED"
                outcome = "retry_failed"
            save_retry_state(final, state_dir=state_dir, now=moment)
            _safe_stop_watcher(unit_dir, runner)
            return {
                "outcome": outcome,
                "retry_state": final["state"],
                "retry_result": status,
            }
    except UpdateRecoveryError as exc:
        return {
            "outcome": "error",
            "error": str(exc),
            "retry_state": load_retry_state(state_dir).get("state"),
        }


def on_schedule_disabled(
    *,
    state_dir: Optional[Path] = None,
    unit_dir: Optional[Path] = None,
    runner: Optional[Callable[..., Any]] = None,
) -> None:
    """Cancel any pending retry and remove the probe units on schedule disable."""
    state = load_retry_state(state_dir)
    if state and state.get("state") in (RETRY_PENDING, RETRY_RUNNING):
        updated = dict(state)
        updated["state"] = RETRY_EXHAUSTED
        updated["retry_consumed"] = True
        updated["resolution"] = "SCHEDULE_DISABLED"
        try:
            save_retry_state(updated, state_dir=state_dir)
        except Exception:
            pass
    _safe_stop_watcher(unit_dir, runner, stop_service=True)
