"""core/update_schedule.py — Vérification Git hebdomadaire non destructive.

Ce module ajoute la vérification planifiée du dépôt Git à SentinelX. Il ne
remplace pas ``core/repository_updater.py`` : la tâche planifiée exécute
uniquement ``netlab update check`` (lecture seule, ``git ls-remote``) et
enregistre son résultat sous ``~/.netlab/update_check/``.

Contrat de sécurité :

- les unités systemd utilisateur exécutent uniquement
  ``netlab update check --scheduled`` ; jamais ``fetch``, ``apply``, ``pull``,
  ``merge``, ``rebase``, ``reset`` ou une installation de package ;
- la fréquence est strictement hebdomadaire avec deux déclencheurs :
  ``OnCalendar=Mon *-*-* 09:00:00`` (exécution principale) et
  ``OnCalendar=Mon *-*-* 22:00:00`` (secours conditionnel), avec
  ``Persistent=true`` (rattrapage au prochain démarrage du gestionnaire
  utilisateur, sans tâche quotidienne) ;
- le secours de 22:00 est ignoré sans aucun appel Git/réseau lorsqu'un succès
  valide est déjà enregistré pour la semaine locale courante dans
  ``~/.netlab/update_check/weekly_state.json`` ; un état persistant, un verrou
  ``flock`` partagé et une complétion enregistrée seulement après un résultat
  valide empêchent les doublons et les exécutions concurrentes ;
- aucune authentification interactive : ``GIT_TERMINAL_PROMPT=0`` et
  ``GIT_ASKPASS``/``SSH_ASKPASS`` neutralisés ;
- aucun secret n'est écrit : l'état ne contient que des statuts, des SHA, des
  chemins et les messages sûrs du checker ;
- aucun ``sudo`` : tout reste dans le répertoire utilisateur courant.

Règles du dépôt respectées ici :
- ZERO print() — l'affichage passe par core/logger.py dans la CLI
- ZERO import sqlite3
- ZERO dépendance nouvelle
- fonctions entièrement typées
"""

from __future__ import annotations

import datetime as _dt
import json
import os
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Dict, List, Mapping, Optional, Sequence

from core import storage_paths
from core.repository_updater import (
    RepositoryUpdateError,
    UpdateCheckResult,
    UpdateStatus,
    resolve_repository,
)

SERVICE_UNIT_NAME: str = "sentinelx-update-check.service"
TIMER_UNIT_NAME: str = "sentinelx-update-check.timer"
SCHEDULE_ON_CALENDAR: str = "Mon *-*-* 09:00:00"
FALLBACK_ON_CALENDAR: str = "Mon *-*-* 22:00:00"
SCHEDULE_CALENDARS: tuple[str, str] = (
    SCHEDULE_ON_CALENDAR,
    FALLBACK_ON_CALENDAR,
)
SCHEDULE_FREQUENCY: str = (
    "Weekly — Monday 09:00 local time primary, Monday 22:00 local time "
    "conditional fallback only without a valid completion (Persistent=true: "
    "catch-up at next user manager start if the machine was off)"
)
STATE_DIR_NAME: str = "update_check"
STATE_FILE_NAME: str = "last_check.json"
CONFIG_FILE_NAME: str = "schedule.json"
WEEKLY_STATE_FILE_NAME: str = "weekly_state.json"
WEEKLY_STATE_SCHEMA_VERSION: int = 1
WEEKLY_SKIP_ALREADY_COMPLETED: str = "WEEK_ALREADY_COMPLETED"
STATE_SCHEMA_VERSION: int = 1
SYSTEMCTL_TIMEOUT_SECONDS: float = 30.0
SERVICE_TIMEOUT_SECONDS: int = 90

SUCCESS_STATUSES: frozenset[str] = frozenset(
    {
        UpdateStatus.UP_TO_DATE.value,
        UpdateStatus.UPDATE_AVAILABLE.value,
        UpdateStatus.LOCAL_AHEAD.value,
        UpdateStatus.DIVERGED.value,
    }
)

_SAFE_UNIT_ARG_CHARS = frozenset(
    "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_@+=:,./-"
)


class UpdateScheduleError(RuntimeError):
    """Erreur locale sûre, affichable sans exposer de détail sensible."""


@dataclass(frozen=True)
class SystemctlResult:
    """Résultat borné d'un appel ``systemctl --user``."""

    returncode: int
    stdout: str = ""
    stderr: str = ""
    missing: bool = False
    timed_out: bool = False

    @property
    def ok(self) -> bool:
        return self.returncode == 0 and not self.missing and not self.timed_out


@dataclass(frozen=True)
class ScheduleConfig:
    """Configuration persistée du dépôt contrôlé par le timer."""

    repository: str
    remote: Optional[str] = None
    branch: Optional[str] = None
    calendar: str = SCHEDULE_ON_CALENDAR
    fallback_calendar: str = FALLBACK_ON_CALENDAR
    persistent: bool = True
    created_at: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema_version": STATE_SCHEMA_VERSION,
            "repository": self.repository,
            "remote": self.remote,
            "branch": self.branch,
            "calendar": self.calendar,
            "fallback_calendar": self.fallback_calendar,
            "persistent": self.persistent,
            "created_at": self.created_at,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Optional["ScheduleConfig"]:
        repository = data.get("repository")
        if not isinstance(repository, str) or not repository.strip():
            return None
        remote = data.get("remote")
        branch = data.get("branch")
        if remote is not None and not isinstance(remote, str):
            return None
        if branch is not None and not isinstance(branch, str):
            return None
        calendar = data.get("calendar")
        if not isinstance(calendar, str) or not calendar.strip():
            calendar = SCHEDULE_ON_CALENDAR
        fallback_calendar = data.get("fallback_calendar")
        if not isinstance(fallback_calendar, str) or not fallback_calendar.strip():
            fallback_calendar = FALLBACK_ON_CALENDAR
        persistent = data.get("persistent")
        if not isinstance(persistent, bool):
            persistent = True
        created_at = data.get("created_at")
        if not isinstance(created_at, str):
            created_at = None
        return cls(
            repository=repository,
            remote=remote,
            branch=branch,
            calendar=calendar,
            fallback_calendar=fallback_calendar,
            persistent=persistent,
            created_at=created_at,
        )


@dataclass(frozen=True)
class ScheduleStatus:
    """État consolidé du timer et du dernier résultat enregistré."""

    systemd_available: bool
    units_installed: bool
    unit_files_match: bool
    enabled: bool
    active: bool
    calendar: Optional[str]
    persistent: bool
    frequency: str
    next_elapse: Optional[str]
    last_trigger: Optional[str]
    repository: Optional[str]
    remote: Optional[str]
    branch: Optional[str]
    service_command: Optional[str]
    last_attempt: Optional[Dict[str, Any]] = None
    last_success: Optional[Dict[str, Any]] = None
    last_failure: Optional[Dict[str, Any]] = None
    fallback_calendar: Optional[str] = None
    weekly_state: Optional[Dict[str, Any]] = None


# ---------------------------------------------------------------------------
# Chemins et horloge
# ---------------------------------------------------------------------------


def state_directory(override: Optional[Path] = None) -> Path:
    """Return ``~/.netlab/update_check`` or an explicit override."""
    if override is not None:
        return Path(override)
    return storage_paths.netlab_home() / STATE_DIR_NAME


def unit_directory(override: Optional[Path] = None) -> Path:
    """Return ``~/.config/systemd/user`` or an explicit override."""
    if override is not None:
        return Path(override)
    return storage_paths.resolve_home() / ".config" / "systemd" / "user"


def _utc_now() -> _dt.datetime:
    return _dt.datetime.now(_dt.timezone.utc)


def _iso_utc(moment: Optional[_dt.datetime] = None) -> str:
    value = moment or _utc_now()
    if value.tzinfo is None:
        value = value.replace(tzinfo=_dt.timezone.utc)
    return value.astimezone(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _as_local_naive(moment: Optional[_dt.datetime] = None) -> _dt.datetime:
    """Return a naive local datetime for ``moment`` (default: wall clock)."""
    value = moment if moment is not None else _dt.datetime.now()
    if value.tzinfo is not None:
        value = value.astimezone().replace(tzinfo=None)
    return value


def next_occurrence(now: Optional[_dt.datetime] = None) -> _dt.datetime:
    """Return the next Monday 09:00 local time strictly after ``now``."""
    current = _as_local_naive(now)
    candidate = current.replace(hour=9, minute=0, second=0, microsecond=0)
    days_ahead = (0 - candidate.weekday()) % 7
    candidate = candidate + _dt.timedelta(days=days_ahead)
    if candidate <= current:
        candidate = candidate + _dt.timedelta(days=7)
    return candidate


def next_fallback_occurrence(now: Optional[_dt.datetime] = None) -> _dt.datetime:
    """Return the next Monday 22:00 local time strictly after ``now``."""
    current = _as_local_naive(now)
    candidate = current.replace(hour=22, minute=0, second=0, microsecond=0)
    days_ahead = (0 - candidate.weekday()) % 7
    candidate = candidate + _dt.timedelta(days=days_ahead)
    if candidate <= current:
        candidate = candidate + _dt.timedelta(days=7)
    return candidate


def weekly_occurrence_id(
    moment: Optional[_dt.datetime] = None,
    *,
    local_tz: Optional[_dt.tzinfo] = None,
) -> str:
    """Return the stable ISO week identifier (``YYYY-Www``) of an occurrence.

    The identity uses the calendar of the local system timezone (the same
    timezone as the user timer), not UTC: an invocation on Sunday evening UTC
    that is already Monday local belongs to the local week of the weekly check.
    ``local_tz`` is exposed for deterministic tests.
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


def weekly_week_start(moment: Optional[_dt.datetime] = None) -> str:
    """Return the local Monday date (``YYYY-MM-DD``) of the ISO week."""
    value = _as_local_naive(moment or _utc_now()).date()
    monday = value - _dt.timedelta(days=value.weekday())
    return monday.isoformat()


# ---------------------------------------------------------------------------
# Écritures locales sûres
# ---------------------------------------------------------------------------


def _refuse_root(subject: str) -> None:
    if storage_paths.is_effective_root():
        raise UpdateScheduleError(
            f"Opération refusée ({subject}) avec les privilèges root. "
            "Relancez SentinelX sans sudo."
        )


def _ensure_directory(path: Path, subject: str, mode: Optional[int] = None) -> Path:
    _refuse_root(subject)
    try:
        return storage_paths.ensure_directory(path, subject, mode=mode)
    except Exception as exc:  # storage_paths raises its own safe errors
        raise UpdateScheduleError(str(exc)) from exc


def _atomic_write_text(path: Path, text: str, mode: int) -> None:
    if path.is_symlink():
        raise UpdateScheduleError(
            f"Écriture refusée : {path} est un lien symbolique."
        )
    parent = path.parent
    try:
        fd, tmp_name = tempfile.mkstemp(
            prefix=f".{path.name}.", dir=str(parent)
        )
    except OSError as exc:
        raise UpdateScheduleError(
            f"Écriture refusée : répertoire non accessible : {parent}."
        ) from exc
    try:
        os.fchmod(fd, mode)
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(text)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp_name, path)
    except OSError as exc:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise UpdateScheduleError(
            f"Écriture refusée : impossible d'écrire {path.name}."
        ) from exc


def _atomic_write_json(path: Path, data: Mapping[str, Any]) -> None:
    rendered = json.dumps(
        data, indent=2, sort_keys=True, ensure_ascii=False
    ) + "\n"
    _atomic_write_text(path, rendered, 0o600)


def _read_json(path: Path) -> Optional[Dict[str, Any]]:
    if path.is_symlink() or not path.is_file():
        return None
    try:
        raw = path.read_text(encoding="utf-8")
        data = json.loads(raw)
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def load_config(state_dir: Optional[Path] = None) -> Optional[ScheduleConfig]:
    """Read the persisted schedule configuration, if any."""
    data = _read_json(state_directory(state_dir) / CONFIG_FILE_NAME)
    if data is None:
        return None
    return ScheduleConfig.from_dict(data)


def save_config(config: ScheduleConfig, state_dir: Optional[Path] = None) -> Path:
    """Persist the schedule configuration with mode 0600."""
    directory = _ensure_directory(
        state_directory(state_dir), "configuration de la vérification", mode=0o700
    )
    path = directory / CONFIG_FILE_NAME
    _atomic_write_json(path, config.to_dict())
    return path


def load_state(state_dir: Optional[Path] = None) -> Dict[str, Any]:
    """Read the last recorded check state (empty dict when absent)."""
    data = _read_json(state_directory(state_dir) / STATE_FILE_NAME)
    return data if data is not None else {}


def save_state(state: Mapping[str, Any], state_dir: Optional[Path] = None) -> Path:
    """Persist the last check state with mode 0600."""
    directory = _ensure_directory(
        state_directory(state_dir), "état de la vérification", mode=0o700
    )
    path = directory / STATE_FILE_NAME
    _atomic_write_json(path, state)
    return path


# ---------------------------------------------------------------------------
# État hebdomadaire persistant (complétion valide + secours conditionnel)
# ---------------------------------------------------------------------------


def weekly_state_path(state_dir: Optional[Path] = None) -> Path:
    """Return ``~/.netlab/update_check/weekly_state.json`` or an override."""
    return state_directory(state_dir) / WEEKLY_STATE_FILE_NAME


def load_weekly_state(state_dir: Optional[Path] = None) -> Dict[str, Any]:
    """Read the persisted weekly state (empty dict when absent/unreadable)."""
    data = _read_json(weekly_state_path(state_dir))
    return data if data is not None else {}


def _fresh_weekly_state(moment: _dt.datetime) -> Dict[str, Any]:
    return {
        "schema_version": WEEKLY_STATE_SCHEMA_VERSION,
        "occurrence_id": weekly_occurrence_id(moment),
        "week_start": weekly_week_start(moment),
        "completed": False,
        "completed_at": None,
        "completed_result": None,
        "completed_by": None,
        "attempts": 0,
        "last_attempt_at": None,
        "last_attempt_result": None,
        "last_attempt_success": None,
        "last_attempt_source": None,
        "skipped_at": None,
        "skip_reason": None,
        "updated_at": None,
    }


def _parse_iso_utc(value: Any) -> Optional[_dt.datetime]:
    if not isinstance(value, str) or not value:
        return None
    try:
        return _dt.datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ").replace(
            tzinfo=_dt.timezone.utc
        )
    except ValueError:
        return None


def _derived_weekly_completion(
    moment: _dt.datetime, state_dir: Optional[Path]
) -> Optional[tuple[str, str, str]]:
    """Return (completed_at, result, source) from legacy/recovery state."""
    current = weekly_occurrence_id(moment)
    try:
        from core import update_recovery

        retry_state = update_recovery.load_retry_state(state_dir)
        if retry_state.get("occurrence_id") == current and retry_state.get(
            "state"
        ) in (update_recovery.CHECKED_SUCCESS, update_recovery.RETRY_COMPLETED):
            if retry_state.get("state") == update_recovery.RETRY_COMPLETED:
                at = retry_state.get("retry_attempt_at")
                result = retry_state.get("retry_result")
            else:
                at = retry_state.get("initial_check_at")
                result = retry_state.get("initial_check_result")
            return (
                str(at or _iso_utc(moment)),
                str(result or "UNKNOWN"),
                "retry",
            )
    except Exception:
        pass

    last_state = load_state(state_dir)
    last_success = last_state.get("last_success")
    if isinstance(last_success, dict) and last_success.get("success") is True:
        checked_at = _parse_iso_utc(last_success.get("checked_at"))
        if (
            checked_at is not None
            and weekly_occurrence_id(checked_at) == current
        ):
            return (
                str(last_success.get("checked_at")),
                str(last_success.get("status") or "UNKNOWN"),
                "scheduled",
            )
    return None


def weekly_state_snapshot(
    now: Optional[_dt.datetime] = None,
    state_dir: Optional[Path] = None,
) -> Dict[str, Any]:
    """Return the weekly state for ``now``'s local ISO week (never stale)."""
    moment = now or _utc_now()
    current = weekly_occurrence_id(moment)
    stored = load_weekly_state(state_dir)
    state = _fresh_weekly_state(moment)
    if stored.get("occurrence_id") == current:
        for key in state:
            if key in stored:
                state[key] = stored[key]
        if not isinstance(state.get("completed"), bool):
            state["completed"] = False
        if not isinstance(state.get("attempts"), int):
            state["attempts"] = 0

    if not state.get("completed"):
        derived = _derived_weekly_completion(moment, state_dir)
        if derived is not None:
            completed_at, completed_result, source = derived
            state["completed"] = True
            state["completed_at"] = completed_at
            state["completed_result"] = completed_result
            state["completed_by"] = source
    return state


def week_has_valid_completion(
    now: Optional[_dt.datetime] = None,
    state_dir: Optional[Path] = None,
) -> bool:
    """Return True when the local ISO week already has a valid completion."""
    return bool(weekly_state_snapshot(now=now, state_dir=state_dir).get("completed"))


def save_weekly_state(
    state: Mapping[str, Any],
    *,
    state_dir: Optional[Path] = None,
    now: Optional[_dt.datetime] = None,
) -> Path:
    """Atomically persist the weekly state with mode 0600."""
    directory = _ensure_directory(
        state_directory(state_dir), "état hebdomadaire de la vérification", mode=0o700
    )
    data = dict(state)
    data["schema_version"] = WEEKLY_STATE_SCHEMA_VERSION
    data["updated_at"] = _iso_utc(now)
    path = directory / WEEKLY_STATE_FILE_NAME
    _atomic_write_json(path, data)
    return path


def _record_weekly_result(
    status_value: str,
    *,
    success: bool,
    moment: _dt.datetime,
    source: str,
    state_dir: Optional[Path],
) -> Dict[str, Any]:
    state = weekly_state_snapshot(now=moment, state_dir=state_dir)
    state["attempts"] = int(state.get("attempts") or 0) + 1
    state["last_attempt_at"] = _iso_utc(moment)
    state["last_attempt_result"] = status_value
    state["last_attempt_success"] = success
    state["last_attempt_source"] = source
    if success and not state.get("completed"):
        state["completed"] = True
        state["completed_at"] = _iso_utc(moment)
        state["completed_result"] = status_value
        state["completed_by"] = source
    save_weekly_state(state, state_dir=state_dir, now=moment)
    return state


def record_weekly_skip(
    reason: str,
    *,
    now: Optional[_dt.datetime] = None,
    state_dir: Optional[Path] = None,
) -> Dict[str, Any]:
    """Record that a scheduled trigger was ignored (no check was executed)."""
    moment = now or _utc_now()
    state = weekly_state_snapshot(now=moment, state_dir=state_dir)
    state["skipped_at"] = _iso_utc(moment)
    state["skip_reason"] = reason
    save_weekly_state(state, state_dir=state_dir, now=moment)
    return state


# ---------------------------------------------------------------------------
# Contenu des unités systemd utilisateur
# ---------------------------------------------------------------------------


def _systemd_arg(value: str) -> str:
    if value and all(char in _SAFE_UNIT_ARG_CHARS for char in value):
        return value
    escaped = value.replace("\\", "\\\\").replace('"', '\\"')
    return f'"{escaped}"'


def resolve_installed_command(executable: Optional[str] = None) -> str:
    """Resolve the installed SentinelX console script used by the timer."""
    if executable:
        return str(executable)
    for candidate in ("sentinelx-netlab", "netlab"):
        found = shutil.which(candidate)
        if found:
            return found
    pipx_bin = (
        storage_paths.resolve_home()
        / ".local"
        / "share"
        / "pipx"
        / "venvs"
        / "sentinelx"
        / "bin"
        / "sentinelx-netlab"
    )
    if pipx_bin.is_file() and os.access(str(pipx_bin), os.X_OK):
        return str(pipx_bin)
    raise UpdateScheduleError(
        "Commande SentinelX installée introuvable (sentinelx-netlab). "
        "Installez le package SentinelX avant d'activer la vérification hebdomadaire."
    )


def service_command_tokens(
    executable: str,
    remote: Optional[str] = None,
    branch: Optional[str] = None,
) -> List[str]:
    """Return the exact argv the timer service runs (read-only check only)."""
    tokens = [executable, "update", "check", "--scheduled"]
    if remote is not None and branch is not None:
        tokens.extend(["--remote", remote, "--branch", branch])
    return tokens


def render_service_unit(
    executable: str,
    repository: Path,
    remote: Optional[str] = None,
    branch: Optional[str] = None,
) -> str:
    """Render the user service that runs only ``netlab update check``."""
    tokens = service_command_tokens(executable, remote, branch)
    exec_start = " ".join(_systemd_arg(token) for token in tokens)
    return (
        "[Unit]\n"
        "Description=SentinelX weekly Git repository update check (read-only)\n"
        "\n"
        "[Service]\n"
        "Type=oneshot\n"
        f"WorkingDirectory={_systemd_arg(str(repository))}\n"
        f"ExecStart={exec_start}\n"
        "Environment=GIT_TERMINAL_PROMPT=0\n"
        "Environment=GIT_ASKPASS=/bin/true\n"
        "Environment=SSH_ASKPASS=/bin/true\n"
        "Environment=LC_ALL=C\n"
        f"TimeoutStartSec={SERVICE_TIMEOUT_SECONDS}\n"
    )


def render_timer_unit() -> str:
    """Render the weekly user timer: Monday 09:00 primary + 22:00 fallback.

    The 22:00 trigger is conditional at runtime: the scheduled check re-reads
    the persistent weekly state and skips without any Git/network call once
    the local ISO week already has a valid completion.
    """
    return (
        "[Unit]\n"
        "Description=SentinelX weekly Git repository update check timer\n"
        "\n"
        "[Timer]\n"
        f"OnCalendar={SCHEDULE_ON_CALENDAR}\n"
        f"OnCalendar={FALLBACK_ON_CALENDAR}\n"
        "Persistent=true\n"
        f"Unit={SERVICE_UNIT_NAME}\n"
        "\n"
        "[Install]\n"
        "WantedBy=timers.target\n"
    )


# ---------------------------------------------------------------------------
# Appels systemctl --user bornés
# ---------------------------------------------------------------------------


def _run_systemctl(
    args: Sequence[str],
    *,
    runner: Optional[Callable[..., Any]] = None,
    timeout: float = SYSTEMCTL_TIMEOUT_SECONDS,
) -> SystemctlResult:
    command = ["systemctl", "--user", *args]
    exec_runner = runner or subprocess.run
    try:
        completed = exec_runner(
            command,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            check=False,
            shell=False,
        )
    except subprocess.TimeoutExpired:
        return SystemctlResult(returncode=124, timed_out=True)
    except FileNotFoundError:
        return SystemctlResult(returncode=127, missing=True)
    except OSError:
        return SystemctlResult(returncode=126)
    if isinstance(completed, SystemctlResult):
        return completed
    return SystemctlResult(
        returncode=int(getattr(completed, "returncode", 1)),
        stdout=str(getattr(completed, "stdout", "") or ""),
        stderr=str(getattr(completed, "stderr", "") or ""),
    )


def systemd_user_available(
    *,
    runner: Optional[Callable[..., Any]] = None,
) -> bool:
    """Return True only when ``systemctl --user`` answers."""
    result = _run_systemctl(["show", "--property=Version"], runner=runner)
    return result.ok and "Version=" in result.stdout


def _parse_properties(text: str) -> Dict[str, str]:
    properties: Dict[str, str] = {}
    for line in text.splitlines():
        if "=" not in line:
            continue
        key, value = line.split("=", 1)
        properties[key.strip()] = value.strip()
    return properties


# ---------------------------------------------------------------------------
# Enregistrement des résultats de check
# ---------------------------------------------------------------------------


def _safe_record(
    result: UpdateCheckResult,
    checked_at: _dt.datetime,
) -> Dict[str, Any]:
    status = result.status.value
    return {
        "checked_at": _iso_utc(checked_at),
        "status": status,
        "success": status in SUCCESS_STATUSES,
        "repository": result.repository,
        "local_branch": result.local_branch,
        "remote": result.remote,
        "remote_branch": result.remote_branch,
        "local_sha": result.local_sha,
        "remote_sha": result.remote_sha,
        "message": result.message,
    }


def record_scheduled_check(
    result: UpdateCheckResult,
    *,
    state_dir: Optional[Path] = None,
    checked_at: Optional[_dt.datetime] = None,
    source: str = "scheduled",
) -> Dict[str, Any]:
    """Record one scheduled check result.

    A failed attempt (e.g. ``NETWORK ERROR``) is recorded in ``last_attempt``
    and ``last_failure`` while ``last_success`` keeps the last known good
    result. An old result is never promoted as a fresh check. The persistent
    weekly state is updated in the same call so a later 22:00 fallback can be
    ignored without any network call.
    """
    moment = checked_at or _utc_now()
    record = _safe_record(result, moment)
    _record_weekly_result(
        record["status"],
        success=bool(record["success"]),
        moment=moment,
        source=source,
        state_dir=state_dir,
    )
    state = load_state(state_dir)
    state["schema_version"] = STATE_SCHEMA_VERSION
    state["last_attempt"] = record
    if record["success"]:
        state["last_success"] = record
    else:
        state["last_failure"] = record
    save_state(state, state_dir)
    return state


def record_scheduled_error(
    message: str,
    *,
    repository: Optional[str] = None,
    state_dir: Optional[Path] = None,
    checked_at: Optional[_dt.datetime] = None,
    source: str = "scheduled",
) -> Dict[str, Any]:
    """Record an unusable scheduled check (e.g. not a Git repository)."""
    moment = checked_at or _utc_now()
    record = {
        "checked_at": _iso_utc(moment),
        "status": UpdateStatus.UNKNOWN.value,
        "success": False,
        "repository": repository,
        "local_branch": None,
        "remote": None,
        "remote_branch": None,
        "local_sha": None,
        "remote_sha": None,
        "message": message,
    }
    state = load_state(state_dir)
    state["schema_version"] = STATE_SCHEMA_VERSION
    state["last_attempt"] = record
    state["last_failure"] = record
    save_state(state, state_dir)
    _record_weekly_result(
        record["status"],
        success=False,
        moment=moment,
        source=source,
        state_dir=state_dir,
    )
    return state


# ---------------------------------------------------------------------------
# Activation / désactivation / statut
# ---------------------------------------------------------------------------


def _existing_unit_state(path: Path, expected: str) -> str:
    """Return 'absent', 'same' or 'different'; refuse symlinks."""
    if path.is_symlink():
        raise UpdateScheduleError(
            f"Unité refusée : {path} est un lien symbolique ; aucun écrasement."
        )
    if not path.exists():
        return "absent"
    if not path.is_file():
        raise UpdateScheduleError(
            f"Unité refusée : {path} existe mais n'est pas un fichier ; aucun écrasement."
        )
    try:
        current = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise UpdateScheduleError(
            f"Unité refusée : lecture impossible de {path.name}."
        ) from exc
    return "same" if current == expected else "different"


def enable_schedule(
    *,
    repo_path: Optional[Path] = None,
    remote: Optional[str] = None,
    branch: Optional[str] = None,
    executable: Optional[str] = None,
    unit_dir: Optional[Path] = None,
    state_dir: Optional[Path] = None,
    runner: Optional[Callable[..., Any]] = None,
) -> ScheduleStatus:
    """Install and enable the weekly read-only user timer."""
    _refuse_root("activation de la vérification hebdomadaire")
    if (remote is None) != (branch is None):
        raise UpdateScheduleError(
            "Fournissez --remote et --branch ensemble, ou aucun des deux."
        )
    if not systemd_user_available(runner=runner):
        raise UpdateScheduleError(
            "systemd --user n'est pas disponible : la vérification hebdomadaire "
            "n'est pas activée. Aucun remplacement automatique (cron ou service "
            "système) n'est installé."
        )
    try:
        context = resolve_repository(repo_path)
    except RepositoryUpdateError as exc:
        raise UpdateScheduleError(str(exc)) from exc

    resolved_executable = resolve_installed_command(executable)
    service_text = render_service_unit(
        resolved_executable, context.root, remote, branch
    )
    timer_text = render_timer_unit()

    units = unit_directory(unit_dir)
    _ensure_directory(units, "unités systemd utilisateur")
    service_path = units / SERVICE_UNIT_NAME
    timer_path = units / TIMER_UNIT_NAME

    service_state = _existing_unit_state(service_path, service_text)
    timer_state = _existing_unit_state(timer_path, timer_text)
    if service_state == "different" or timer_state == "different":
        raise UpdateScheduleError(
            "Une unité utilisateur nommée sentinelx-update-check existe déjà avec "
            "un contenu différent. Aucun écrasement automatique n'est effectué ; "
            "désactivez ou retirez-la manuellement après vérification."
        )

    created: List[Path] = []
    try:
        if service_state == "absent":
            _atomic_write_text(service_path, service_text, 0o644)
            created.append(service_path)
        if timer_state == "absent":
            _atomic_write_text(timer_path, timer_text, 0o644)
            created.append(timer_path)

        config = ScheduleConfig(
            repository=str(context.root),
            remote=remote,
            branch=branch,
            calendar=SCHEDULE_ON_CALENDAR,
            fallback_calendar=FALLBACK_ON_CALENDAR,
            persistent=True,
            created_at=_iso_utc(),
        )
        save_config(config, state_dir)

        reloaded = _run_systemctl(["daemon-reload"], runner=runner)
        if not reloaded.ok:
            raise UpdateScheduleError(
                "Échec de `systemctl --user daemon-reload` ; le timer n'est pas activé."
            )
        enabled = _run_systemctl(
            ["enable", "--now", TIMER_UNIT_NAME], runner=runner
        )
        if not enabled.ok:
            raise UpdateScheduleError(
                "Échec de l'activation du timer utilisateur ; le timer n'est pas activé."
            )
    except Exception:
        for path in created:
            try:
                path.unlink()
            except OSError:
                pass
        if created:
            _run_systemctl(["daemon-reload"], runner=runner)
        raise

    return get_schedule_status(
        unit_dir=unit_dir,
        state_dir=state_dir,
        runner=runner,
        executable=resolved_executable,
    )


def disable_schedule(
    *,
    unit_dir: Optional[Path] = None,
    state_dir: Optional[Path] = None,
    runner: Optional[Callable[..., Any]] = None,
) -> ScheduleStatus:
    """Disable and remove the user timer without deleting check history."""
    _refuse_root("désactivation de la vérification hebdomadaire")
    available = systemd_user_available(runner=runner)
    if available:
        _run_systemctl(["disable", "--now", TIMER_UNIT_NAME], runner=runner)
        _run_systemctl(["stop", SERVICE_UNIT_NAME], runner=runner)

    units = unit_directory(unit_dir)
    for name in (TIMER_UNIT_NAME, SERVICE_UNIT_NAME):
        path = units / name
        if path.is_symlink():
            raise UpdateScheduleError(
                f"Unité refusée : {path} est un lien symbolique ; aucune suppression."
            )
        if path.is_file():
            try:
                path.unlink()
            except OSError as exc:
                raise UpdateScheduleError(
                    f"Impossible de retirer l'unité {name}."
                ) from exc

    if available:
        _run_systemctl(["daemon-reload"], runner=runner)

    # Annule tout rattrapage réseau en attente et retire le sondeur éventuel :
    # désactiver le schedule interdit tout nouveau contrôle ou rattrapage.
    try:
        from core import update_recovery

        update_recovery.on_schedule_disabled(
            state_dir=state_dir, unit_dir=unit_dir, runner=runner
        )
    except Exception:
        pass

    # La configuration et l'historique sous ~/.netlab/update_check/ sont conservés.
    return get_schedule_status(
        unit_dir=unit_dir, state_dir=state_dir, runner=runner
    )


def _extract_unit_setting(text: Optional[str], key: str) -> Optional[str]:
    if not text:
        return None
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith(f"{key}="):
            return stripped.split("=", 1)[1].strip()
    return None


def get_schedule_status(
    *,
    unit_dir: Optional[Path] = None,
    state_dir: Optional[Path] = None,
    runner: Optional[Callable[..., Any]] = None,
    executable: Optional[str] = None,
) -> ScheduleStatus:
    """Collect timer state, configured target and last recorded result."""
    units = unit_directory(unit_dir)
    service_path = units / SERVICE_UNIT_NAME
    timer_path = units / TIMER_UNIT_NAME
    units_installed = (
        service_path.is_file() and timer_path.is_file()
    )

    timer_text: Optional[str] = None
    service_text: Optional[str] = None
    if timer_path.is_file() and not timer_path.is_symlink():
        try:
            timer_text = timer_path.read_text(encoding="utf-8")
        except OSError:
            timer_text = None
    if service_path.is_file() and not service_path.is_symlink():
        try:
            service_text = service_path.read_text(encoding="utf-8")
        except OSError:
            service_text = None

    config = load_config(state_dir)
    state = load_state(state_dir)

    calendar_values: List[str] = []
    if timer_text:
        for line in timer_text.splitlines():
            stripped = line.strip()
            if stripped.startswith("OnCalendar="):
                value = stripped.split("=", 1)[1].strip()
                if value:
                    calendar_values.append(value)
    calendar = (
        calendar_values[0]
        if calendar_values
        else (config.calendar if config else None)
    )
    fallback_calendar = (
        calendar_values[1]
        if len(calendar_values) > 1
        else ((config.fallback_calendar if config else None) if not timer_text else None)
    )
    persistent_raw = _extract_unit_setting(timer_text, "Persistent")
    persistent = (
        persistent_raw.lower() == "true"
        if persistent_raw is not None
        else bool(config.persistent if config else True)
    )

    unit_files_match = True
    if config is not None and units_installed:
        try:
            command = executable or resolve_installed_command()
        except UpdateScheduleError:
            command = None
        if command is not None:
            try:
                expected_service = render_service_unit(
                    command,
                    Path(config.repository),
                    config.remote,
                    config.branch,
                )
            except Exception:
                expected_service = None
            if expected_service is not None:
                unit_files_match = (
                    service_text == expected_service
                    and timer_text == render_timer_unit()
                )

    service_command = _extract_unit_setting(service_text, "ExecStart")

    available = systemd_user_available(runner=runner)
    enabled = False
    active = False
    next_elapse: Optional[str] = None
    last_trigger: Optional[str] = None
    if available:
        shown = _run_systemctl(
            [
                "show",
                TIMER_UNIT_NAME,
                "--property=ActiveState,UnitFileState,"
                "NextElapseUSecRealtime,LastTriggerUSec",
            ],
            runner=runner,
        )
        if shown.ok:
            props = _parse_properties(shown.stdout)
            file_state = props.get("UnitFileState", "")
            enabled = file_state in ("enabled", "enabled-runtime")
            active = props.get("ActiveState", "") == "active"
            next_elapse = props.get("NextElapseUSecRealtime") or None
            last_trigger = props.get("LastTriggerUSec") or None

    return ScheduleStatus(
        systemd_available=available,
        units_installed=units_installed,
        unit_files_match=unit_files_match,
        enabled=enabled,
        active=active,
        calendar=calendar,
        persistent=persistent,
        frequency=SCHEDULE_FREQUENCY,
        next_elapse=next_elapse,
        last_trigger=last_trigger,
        repository=config.repository if config else None,
        remote=config.remote if config else None,
        branch=config.branch if config else None,
        service_command=service_command,
        last_attempt=state.get("last_attempt"),
        last_success=state.get("last_success"),
        last_failure=state.get("last_failure"),
        fallback_calendar=fallback_calendar,
        weekly_state=weekly_state_snapshot(state_dir=state_dir),
    )
