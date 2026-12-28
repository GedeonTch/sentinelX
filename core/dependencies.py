"""
core/dependencies.py — Environment checks for SentinelX NetLab V1

Verifies that the host is ready before any real scan:
- Python >= 3.11 (running interpreter)
- nmap on PATH
- ~/.netlab/ exists (or can be created) and is writable

Returns one typed DependencyCheck per item. Never a single global bool
as the primary result. Never scans, never creates Finding objects.

Since TOOL-01 L2, the module also exposes the read-only per-function
diagnostic used by `netlab doctor`:
- check_functions() -> List[FunctionCheck] with the contractual statuses
  DISPONIBLE / LIMITÉ / INDISPONIBLE / INDÉTERMINÉ.

Rules enforced here:
- ZERO import sqlite3
- ZERO import from cli
- ZERO print()
- ZERO scan / Finding generation
"""

from __future__ import annotations

import importlib
import os
import re
import shlex
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional, Set, Tuple

from core import storage_paths
from core.platform_runtime import build_tool_env, privilege_snapshot

REQUIRED_PYTHON: Tuple[int, int] = (3, 11)
EXTERNAL_TOOLS: Tuple[str, ...] = ("nmap",)
FUNCTION_STATUS_DISPONIBLE: str = "DISPONIBLE"
FUNCTION_STATUS_LIMITE: str = "LIMITÉ"
FUNCTION_STATUS_INDISPONIBLE: str = "INDISPONIBLE"
FUNCTION_STATUS_INDETERMINE: str = "INDÉTERMINÉ"
# Optional tools: never block environment_ready(). Each one maps to a
# documented effect shown by `netlab doctor` when it is missing.
OPTIONAL_TOOL_EFFECTS: Tuple[Tuple[str, str], ...] = (
    ("arp", "voisinage ARP via arp -n ; absent : repli sur ip neigh"),
    ("ip", "repli ARP via ip neigh (iproute2) si arp est absent"),
    ("avahi-browse", "passive-recon ne peut pas interroger mDNS (la liste mDNS est indisponible, pas vide)"),
)
NETLAB_HOME_NAME: str = ".netlab"
_VERSION_TIMEOUT_SECONDS: int = 5
_VERSION_PATTERN = re.compile(r"(\d+\.\d+(?:\.\d+)?)")

# enum4linux-ng is an external tool that lives in its own environment (pipx,
# venv, distribution package). SentinelX never hardcodes a personal path:
#   1. the regular executable is looked up in PATH with shutil.which(), which
#      covers a pipx/venv wrapper entrypoint as well as a distribution binary;
#   2. ENUM4LINUX_NG_PYTHON + ENUM4LINUX_NG_SCRIPT remain explicit overrides
#      for a custom installation that uses a separate interpreter and script.
ENUM4LINUX_NG_TOOL_NAME: str = "enum4linux-ng"
ENUM4LINUX_NG_PYTHON_VAR: str = "ENUM4LINUX_NG_PYTHON"
ENUM4LINUX_NG_SCRIPT_VAR: str = "ENUM4LINUX_NG_SCRIPT"
ENUM4LINUX_NG_CONFIG_SECTION: str = "tools"
SOURCE_USER_CONFIGURATION: str = "user_config"
SOURCE_OVERRIDE: str = "override"
SOURCE_PATH: str = "path"
SOURCE_NOT_FOUND: str = "not_found"
STATUS_AVAILABLE: str = "available"
STATUS_NOT_FOUND: str = "not_found"
STATUS_NOT_EXECUTABLE: str = "not_executable"
STATUS_INVALID: str = "invalid"
STATUS_DEPENDENCIES_MISSING: str = "dependencies_missing"
_SOURCE_LABELS = {
    SOURCE_USER_CONFIGURATION: "USER CONFIGURATION",
    SOURCE_OVERRIDE: "ENVIRONMENT OVERRIDE",
    SOURCE_PATH: "PATH",
    SOURCE_NOT_FOUND: "NOT FOUND",
}
_STATUS_LABELS = {
    STATUS_AVAILABLE: "AVAILABLE",
    STATUS_NOT_FOUND: "NOT FOUND",
    STATUS_NOT_EXECUTABLE: "NOT EXECUTABLE",
    STATUS_INVALID: "INVALID",
    STATUS_DEPENDENCIES_MISSING: "DEPENDENCIES MISSING",
}


@dataclass(frozen=True)
class Enum4linuxNgCommand:
    """How to invoke enum4linux-ng, resolved once and shared by every caller.

    ``argv`` is the executable prefix only: the caller appends its own
    arguments (``-A -oJ <json-base> <target>``). ``source`` records whether
    the command comes from the user configuration, the explicit environment
    override or PATH, so a missing tool, a broken configuration and a real run
    failure stay distinct.
    """

    executable: str
    leading_args: Tuple[str, ...] = ()
    source: str = "path"

    def __post_init__(self) -> None:
        if not self.executable:
            raise ValueError("executable must not be empty")
        if self.source not in (
            SOURCE_USER_CONFIGURATION, SOURCE_OVERRIDE, SOURCE_PATH,
        ):
            raise ValueError(f"unsupported source: {self.source!r}")

    @property
    def argv(self) -> Tuple[str, ...]:
        return (self.executable, *self.leading_args)

    @property
    def display_name(self) -> str:
        """Stable, non-sensitive label used in diagnostics."""
        return ENUM4LINUX_NG_TOOL_NAME

    @property
    def source_label(self) -> str:
        """Operator-facing source label used by doctor and tools show."""
        return _SOURCE_LABELS.get(self.source, "NOT FOUND")


@dataclass(frozen=True)
class Enum4linuxNgResolution:
    """Full diagnostic result of the single enum4linux-ng resolver."""

    status: str
    source: str
    configured_path: Optional[str] = None
    effective_path: Optional[str] = None
    interpreter: Optional[str] = None
    command: Optional[Enum4linuxNgCommand] = None
    detail: str = ""

    @property
    def status_label(self) -> str:
        """Operator-facing status label (AVAILABLE, INVALID, ...)."""
        return _STATUS_LABELS.get(self.status, "INVALID")

    @property
    def source_label(self) -> str:
        """Operator-facing source label (USER CONFIGURATION, PATH, ...)."""
        return _SOURCE_LABELS.get(self.source, "NOT FOUND")

    @property
    def available(self) -> bool:
        """True only when the tool was validated and can be launched."""
        return self.status == STATUS_AVAILABLE and self.command is not None


def _is_executable_file(path: str) -> bool:
    return os.path.isfile(path) and os.access(path, os.X_OK)


def _read_enum4linux_ng_user_path() -> Tuple[Optional[str], Optional[str]]:
    """Read the configured enum4linux-ng path from lab_config.yaml (read-only).

    Returns:
        (path, None) when a path is configured; (None, None) when no path is
        configured; (None, error) when the configuration file or entry is
        invalid and cannot be trusted. Nothing is created or modified.
    """
    try:
        config_path = storage_paths.lab_config_path()
        state = storage_paths.inspect_path(config_path)
    except Exception:
        return None, "user configuration path could not be resolved safely"
    if not state.exists:
        return None, None
    if state.is_symlink or not state.is_file:
        return None, "user configuration file refused (not a regular file)"
    uid = storage_paths.effective_uid()
    if uid is not None and state.uid is not None and state.uid != uid:
        return None, "user configuration file refused (owned by another user)"
    try:
        import yaml

        data = yaml.safe_load(config_path.read_text(encoding="utf-8")) or {}
    except Exception:
        return None, "user configuration file is unreadable or invalid YAML"
    if not isinstance(data, dict):
        return None, "user configuration file is not a mapping"
    tools = data.get(ENUM4LINUX_NG_CONFIG_SECTION)
    if tools is None:
        return None, None
    if not isinstance(tools, dict):
        return None, "'tools' section in user configuration is invalid"
    entry = tools.get(ENUM4LINUX_NG_TOOL_NAME)
    if entry is None:
        return None, None
    if isinstance(entry, str):
        value = entry.strip()
        if not value:
            return None, "configured enum4linux-ng path is empty"
        return value, None
    if not isinstance(entry, dict):
        return None, "configured enum4linux-ng entry is invalid"
    value = entry.get("path")
    if not isinstance(value, str) or not value.strip():
        return None, "configured enum4linux-ng path is missing or invalid"
    return value.strip(), None


def save_enum4linux_ng_user_path(path: str) -> Path:
    """Persist the validated enum4linux-ng path in lab_config.yaml atomically.

    Preserves every other section/key of the user configuration file. The
    private temporary file is created with mode 0600 and atomically renamed.
    Never runs sudo and never modifies the configured tool file.
    """
    import tempfile
    import yaml

    storage_paths.require_persistent_operation("configuration des outils")
    config_path = storage_paths.lab_config_path()
    storage_paths.ensure_directory(storage_paths.netlab_home(), "configuration des outils")
    storage_paths.require_writable_target(
        config_path, "configuration des outils", create_target=True,
    )
    data: dict = {}
    state = storage_paths.inspect_path(config_path)
    if state.exists:
        try:
            loaded = yaml.safe_load(config_path.read_text(encoding="utf-8")) or {}
            if isinstance(loaded, dict):
                data = loaded
        except Exception:
            data = {}
    tools = data.get(ENUM4LINUX_NG_CONFIG_SECTION)
    if not isinstance(tools, dict):
        tools = {}
    entry = tools.get(ENUM4LINUX_NG_TOOL_NAME)
    if not isinstance(entry, dict):
        entry = {}
    entry["path"] = path
    tools[ENUM4LINUX_NG_TOOL_NAME] = entry
    data[ENUM4LINUX_NG_CONFIG_SECTION] = tools
    rendered = yaml.safe_dump(
        data, default_flow_style=False, allow_unicode=True, sort_keys=False,
    )
    fd, tmp_name = tempfile.mkstemp(prefix=".lab_config.", dir=str(config_path.parent))
    try:
        os.fchmod(fd, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(rendered)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp_name, config_path)
    except Exception:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise
    return config_path


def _read_shebang_line(path: str) -> Optional[str]:
    """Return the interpreter line of a script, or None if absent."""
    try:
        with open(path, "rb") as handle:
            raw = handle.readline(256)
    except OSError:
        return None
    if not raw.startswith(b"#!"):
        return None
    return raw[2:].decode("utf-8", errors="replace").strip()


def _is_python_script(path: str) -> bool:
    """Heuristic: .py suffix or a python shebang line."""
    if path.lower().endswith(".py"):
        return True
    line = _read_shebang_line(path)
    return bool(line and "python" in line.lower())


def _shebang_interpreter(path: str) -> Optional[str]:
    """Return the executable named by the script shebang, if it resolves."""
    line = _read_shebang_line(path)
    if not line:
        return None
    try:
        parts = shlex.split(line)
    except ValueError:
        return None
    if not parts:
        return None
    program = parts[0]
    if os.path.basename(program) == "env":
        for token in parts[1:]:
            if token.startswith("-") or "=" in token:
                continue
            return shutil.which(token)
        return None
    if os.path.isabs(program):
        return program if _is_executable_file(program) else None
    return shutil.which(program)


def _python_interpreter_candidates(script: str) -> List[str]:
    """Return deterministic, non-recursive interpreter candidates for a script.

    Only direct sibling virtual environments (``venv`` / ``.venv``) and the
    shebang interpreter are considered. The HOME tree is never traversed.
    """
    base = Path(script).parent
    candidates: List[str] = []
    seen: Set[str] = set()

    def add(candidate: Optional[str]) -> None:
        if candidate and candidate not in seen:
            seen.add(candidate)
            candidates.append(candidate)

    for venv_name in ("venv", ".venv"):
        for executable_name in ("python", "python3"):
            candidate = base / venv_name / "bin" / executable_name
            if _is_executable_file(str(candidate)):
                add(str(candidate))
    add(_shebang_interpreter(script))
    return candidates


def _probe_reports_missing_dependency(probe: "VersionProbe") -> bool:
    """True when the help probe output names a missing Python module."""
    text = probe.stderr or ""
    return (
        "No module named" in text
        or "ModuleNotFoundError" in text
        or "ImportError" in text
    )


def _missing_dependency_detail(probe: "VersionProbe") -> str:
    """Return a bounded diagnostic line for a missing Python dependency."""
    for line in (probe.stderr or "").splitlines():
        stripped = line.strip()
        if "No module named" in stripped or "ModuleNotFoundError" in stripped or "ImportError" in stripped:
            return stripped[:160]
    return "Python dependency missing"


def _validate_command_file(
    path: str,
    *,
    source: str,
    configured_path: Optional[str],
) -> Enum4linuxNgResolution:
    """Validate a candidate file by an actual ``--help`` probe (no network).

    A Python script may run directly through its shebang when executable. If
    that fails, a coherent sibling virtual-environment interpreter is tried,
    then the shebang interpreter. A non-executable plain file is never
    declared available.
    """
    is_python = _is_python_script(path)
    executable = _is_executable_file(path)
    missing_dependency = False
    failure_detail = ""
    timed_out = False

    def record_failure(probe: "VersionProbe", label: str) -> None:
        nonlocal missing_dependency, failure_detail, timed_out
        if probe.timed_out:
            timed_out = True
            failure_detail = f"{label} help probe timed out"
            return
        if probe.returncode is None:
            if not failure_detail:
                failure_detail = f"{label} could not be executed"
            return
        if _probe_reports_missing_dependency(probe):
            missing_dependency = True
            failure_detail = _missing_dependency_detail(probe)
            return
        if not failure_detail:
            failure_detail = f"{label} help probe failed (rc={probe.returncode})"

    if executable:
        direct_probe = _probe_version(path, ["--help"])
        if not direct_probe.timed_out and direct_probe.returncode == 0:
            command = Enum4linuxNgCommand(executable=path, source=source)
            return Enum4linuxNgResolution(
                status=STATUS_AVAILABLE,
                source=source,
                configured_path=configured_path,
                effective_path=path,
                interpreter=None,
                command=command,
            )
        record_failure(direct_probe, "direct execution")

    if is_python:
        candidates = [
            interp for interp in _python_interpreter_candidates(path)
            if not (executable and os.path.abspath(interp) == os.path.abspath(path))
        ]
        if not candidates and not executable:
            return Enum4linuxNgResolution(
                status=STATUS_NOT_EXECUTABLE,
                source=source,
                configured_path=configured_path,
                effective_path=path,
                detail="file is not executable and no usable Python interpreter was found",
            )
        for interp in candidates:
            probe = _probe_version(interp, [path, "--help"])
            if not probe.timed_out and probe.returncode == 0:
                command = Enum4linuxNgCommand(
                    executable=interp, leading_args=(path,), source=source,
                )
                return Enum4linuxNgResolution(
                    status=STATUS_AVAILABLE,
                    source=source,
                    configured_path=configured_path,
                    effective_path=path,
                    interpreter=interp,
                    command=command,
                )
            record_failure(probe, f"interpreter {interp}")
    elif not executable:
        return Enum4linuxNgResolution(
            status=STATUS_NOT_EXECUTABLE,
            source=source,
            configured_path=configured_path,
            effective_path=path,
            detail="file is not executable",
        )

    if missing_dependency:
        return Enum4linuxNgResolution(
            status=STATUS_DEPENDENCIES_MISSING,
            source=source,
            configured_path=configured_path,
            effective_path=path,
            detail=failure_detail,
        )
    if timed_out:
        return Enum4linuxNgResolution(
            status=STATUS_INVALID,
            source=source,
            configured_path=configured_path,
            effective_path=path,
            detail=failure_detail,
        )
    return Enum4linuxNgResolution(
        status=STATUS_INVALID,
        source=source,
        configured_path=configured_path,
        effective_path=path,
        detail=failure_detail or "tool validation failed",
    )


def validate_enum4linux_ng_user_path(raw_path: str) -> Enum4linuxNgResolution:
    """Validate a user-supplied enum4linux-ng path without writing anything.

    Expands ``~``, resolves an absolute path, rejects missing paths and
    directories, then probes the tool with ``--help`` (no network traffic).
    """
    raw = (raw_path or "").strip()
    if not raw:
        return Enum4linuxNgResolution(
            status=STATUS_INVALID,
            source=SOURCE_USER_CONFIGURATION,
            detail="empty path",
        )
    expanded = os.path.expanduser(raw)
    candidate = expanded if os.path.isabs(expanded) else os.path.abspath(expanded)
    try:
        resolved = str(Path(candidate).resolve(strict=False))
    except (OSError, RuntimeError, ValueError):
        resolved = candidate
    if not os.path.exists(resolved):
        return Enum4linuxNgResolution(
            status=STATUS_NOT_FOUND,
            source=SOURCE_USER_CONFIGURATION,
            configured_path=resolved,
            detail="configured path does not exist",
        )
    if os.path.isdir(resolved) or not os.path.isfile(resolved):
        return Enum4linuxNgResolution(
            status=STATUS_INVALID,
            source=SOURCE_USER_CONFIGURATION,
            configured_path=resolved,
            detail="path is not a regular file",
        )
    return _validate_command_file(
        resolved, source=SOURCE_USER_CONFIGURATION, configured_path=resolved,
    )


def _inspect_override() -> Enum4linuxNgResolution:
    """Diagnose the explicit ENUM4LINUX_NG_PYTHON/SCRIPT override."""
    python_override = os.environ.get(ENUM4LINUX_NG_PYTHON_VAR, "").strip()
    script_override = os.environ.get(ENUM4LINUX_NG_SCRIPT_VAR, "").strip()
    if not python_override or not script_override:
        return Enum4linuxNgResolution(
            status=STATUS_INVALID,
            source=SOURCE_OVERRIDE,
            detail="ENUM4LINUX_NG_PYTHON and ENUM4LINUX_NG_SCRIPT must both be set",
        )
    py = os.path.abspath(os.path.expanduser(python_override))
    script = os.path.abspath(os.path.expanduser(script_override))
    if not os.path.exists(py):
        return Enum4linuxNgResolution(
            status=STATUS_NOT_FOUND,
            source=SOURCE_OVERRIDE,
            configured_path=script,
            detail="override interpreter does not exist",
        )
    if not _is_executable_file(py):
        return Enum4linuxNgResolution(
            status=STATUS_NOT_EXECUTABLE,
            source=SOURCE_OVERRIDE,
            configured_path=script,
            effective_path=py,
            detail="override interpreter is not executable",
        )
    if not os.path.exists(script):
        return Enum4linuxNgResolution(
            status=STATUS_NOT_FOUND,
            source=SOURCE_OVERRIDE,
            configured_path=script,
            detail="override script does not exist",
        )
    if not os.path.isfile(script):
        return Enum4linuxNgResolution(
            status=STATUS_INVALID,
            source=SOURCE_OVERRIDE,
            configured_path=script,
            detail="override script is not a regular file",
        )
    command = Enum4linuxNgCommand(
        executable=py, leading_args=(script,), source=SOURCE_OVERRIDE,
    )
    probe = _probe_version(py, [script, "--help"])
    if not probe.timed_out and probe.returncode == 0:
        return Enum4linuxNgResolution(
            status=STATUS_AVAILABLE,
            source=SOURCE_OVERRIDE,
            configured_path=script,
            effective_path=script,
            interpreter=py,
            command=command,
        )
    if _probe_reports_missing_dependency(probe):
        return Enum4linuxNgResolution(
            status=STATUS_DEPENDENCIES_MISSING,
            source=SOURCE_OVERRIDE,
            configured_path=script,
            effective_path=script,
            detail=_missing_dependency_detail(probe),
        )
    if probe.timed_out:
        detail = "override help probe timed out"
    elif probe.returncode is None:
        detail = "override could not be executed"
    else:
        detail = f"override help probe failed (rc={probe.returncode})"
    return Enum4linuxNgResolution(
        status=STATUS_INVALID,
        source=SOURCE_OVERRIDE,
        configured_path=script,
        effective_path=script,
        interpreter=py,
        detail=detail,
    )


def inspect_enum4linux_ng() -> Enum4linuxNgResolution:
    """Return the full resolution status of enum4linux-ng (read-only).

    Order: validated user configuration, then the explicit environment
    override, then PATH. A configured user path that is invalid is reported
    as-is and never silently replaced by another installation.
    """
    configured, config_error = _read_enum4linux_ng_user_path()
    if config_error is not None:
        return Enum4linuxNgResolution(
            status=STATUS_INVALID,
            source=SOURCE_USER_CONFIGURATION,
            detail=config_error,
        )
    if configured is not None:
        return validate_enum4linux_ng_user_path(configured)
    python_override = os.environ.get(ENUM4LINUX_NG_PYTHON_VAR, "").strip()
    script_override = os.environ.get(ENUM4LINUX_NG_SCRIPT_VAR, "").strip()
    if python_override or script_override:
        return _inspect_override()
    found = shutil.which(ENUM4LINUX_NG_TOOL_NAME)
    if not found:
        return Enum4linuxNgResolution(
            status=STATUS_NOT_FOUND, source=SOURCE_NOT_FOUND,
        )
    command = Enum4linuxNgCommand(executable=found, source=SOURCE_PATH)
    probe = _probe_version(found, ["--help"])
    if not probe.timed_out and probe.returncode == 0:
        return Enum4linuxNgResolution(
            status=STATUS_AVAILABLE,
            source=SOURCE_PATH,
            effective_path=found,
            command=command,
        )
    if _probe_reports_missing_dependency(probe):
        return Enum4linuxNgResolution(
            status=STATUS_DEPENDENCIES_MISSING,
            source=SOURCE_PATH,
            effective_path=found,
            detail=_missing_dependency_detail(probe),
        )
    if probe.timed_out:
        detail = "PATH help probe timed out"
    elif probe.returncode is None:
        detail = "PATH candidate could not be executed"
    else:
        detail = f"PATH help probe failed (rc={probe.returncode})"
    return Enum4linuxNgResolution(
        status=STATUS_INVALID,
        source=SOURCE_PATH,
        effective_path=found,
        detail=detail,
    )


def resolve_enum4linux_ng() -> Optional[Enum4linuxNgCommand]:
    """Resolve the single way to run enum4linux-ng, or None when unusable.

    Resolution order:
      1. user configuration in ``~/.netlab/lab_config.yaml`` (validated by an
         actual ``--help`` probe; an invalid configured path is never silently
         replaced by another installation);
      2. explicit override — both ``ENUM4LINUX_NG_PYTHON`` and
         ``ENUM4LINUX_NG_SCRIPT`` must be set, the interpreter must be
         executable and the script must be a readable file;
      3. ``shutil.which("enum4linux-ng")``, which accepts a pipx/venv wrapper
         entrypoint, a distribution script, or any executable on PATH.

    A partially configured override is never silently ignored: it is treated
    as an unusable override and no PATH fallback is attempted, so the operator
    sees the configuration error instead of a surprising different binary.

    Returns:
        Optional[Enum4linuxNgCommand]: the resolved command, or None.
    """
    configured, config_error = _read_enum4linux_ng_user_path()
    if config_error is not None:
        return None
    if configured is not None:
        resolution = validate_enum4linux_ng_user_path(configured)
        return resolution.command if resolution.available else None
    python_override = os.environ.get(ENUM4LINUX_NG_PYTHON_VAR, "").strip()
    script_override = os.environ.get(ENUM4LINUX_NG_SCRIPT_VAR, "").strip()
    if python_override or script_override:
        if not python_override or not script_override:
            return None
        if not _is_executable_file(python_override):
            return None
        if not os.path.isfile(script_override):
            return None
        return Enum4linuxNgCommand(
            executable=python_override,
            leading_args=(script_override,),
            source=SOURCE_OVERRIDE,
        )
    found = shutil.which(ENUM4LINUX_NG_TOOL_NAME)
    if found:
        return Enum4linuxNgCommand(executable=found, source=SOURCE_PATH)
    return None


def enum4linux_ng_status_detail() -> Tuple[str, ...]:
    """Non-sensitive diagnostic lines describing the enum4linux-ng resolution."""
    resolution = inspect_enum4linux_ng()
    lines = [
        f"tool={ENUM4LINUX_NG_TOOL_NAME}",
        f"resolution={resolution.source}",
        f"status={resolution.status_label}",
        f"source={resolution.source_label}",
    ]
    if resolution.configured_path:
        lines.append(f"configured_path={resolution.configured_path}")
    if resolution.effective_path:
        lines.append(f"path={resolution.effective_path}")
    if resolution.interpreter:
        lines.append(f"interpreter={resolution.interpreter}")
    if resolution.detail:
        lines.append(f"detail={resolution.detail}")
    return tuple(lines)


@dataclass
class DependencyCheck:
    """Result of checking one dependency (interpreter or external tool).

    Attributes:
        name: Tool or runtime name (e.g. "nmap", "python").
        present: True if the item is usable (binary on PATH, Python
            running, or ~/.netlab/ exists and is writable).
        version: Detected version string for tools, or a detail string
            for ~/.netlab/ (resolved path on success, error reason on
            failure). None when unknown.
        probe_returncode: Return code of the version probe
            (``--version`` / ``--help``). ``None`` when no probe ran or the
            check was constructed without one; ``0`` means the probe succeeded.
        probe_timed_out: True when the version probe timed out.
        version_error: Diagnostic detail when the version could not be read
            (OS error, timeout, unparseable output). Never a version.
    """

    name: str
    present: bool
    version: Optional[str] = None
    probe_returncode: Optional[int] = None
    probe_timed_out: bool = False
    version_error: Optional[str] = None


@dataclass(frozen=True)
class FunctionCheck:
    """Read-only per-function diagnostic for the doctor.

    Statuses (TOOL-01 V2.1 / L2) :

    - ``DISPONIBLE`` : the function can run in principle from this host.
    - ``LIMITÉ`` : the function is bounded by an unavailable optional input.
    - ``INDISPONIBLE`` : the function is definitively unavailable here.
    - ``INDÉTERMINÉ`` : the state could not be determined safely.

    Capabilities from :mod:`core.platform_runtime` are availability hints
    only; they never promote a function to ``DISPONIBLE`` without a lab proof.
    """

    name: str
    status: str
    reason: str
    details: Tuple[str, ...] = ()


def check_python() -> DependencyCheck:
    """Return a check for the running Python interpreter.

    The interpreter is always present when this function runs. The version
    is taken from sys.version_info (major.minor.micro).

    Returns:
        DependencyCheck: name="python", present=True, version populated.
    """
    info = sys.version_info
    version = f"{info.major}.{info.minor}.{info.micro}"
    return DependencyCheck(name="python", present=True, version=version)


def _resolve_tool_path(name: str) -> Optional[str]:
    """Return the executable path for an external tool, or None if not found.

    For ``enum4linux-ng``, the shared resolver :func:`resolve_enum4linux_ng`
    decides between a PATH entrypoint and the explicit
    ``ENUM4LINUX_NG_PYTHON`` + ``ENUM4LINUX_NG_SCRIPT`` override. The value
    returned here is the program actually launched, so ``doctor`` and
    ``detect/smb_enum.py`` can never disagree about the tool.

    For all other tools, uses ``shutil.which`` against the system PATH.

    Args:
        name: Executable name (e.g. "enum4linux-ng", "nmap").

    Returns:
        Optional[str]: Absolute path of the script/binary, or None.
    """
    if name == ENUM4LINUX_NG_TOOL_NAME:
        command = resolve_enum4linux_ng()
        return None if command is None else command.executable
    return shutil.which(name)


def check_external_tool(name: str) -> DependencyCheck:
    """Look up an external tool on PATH and try to read its version.

    Missing tools return present=False. A found binary that fails version
    detection still returns present=True with version=None. Never raises
    for a missing or broken tool.

    For ``enum4linux-ng``, the probe uses the resolved command, so a pipx
    wrapper is probed directly and a custom interpreter/script pair is probed
    as ``PYTHON SCRIPT --help``.

    Args:
        name: Executable name as it appears on PATH (e.g. "nmap").

    Returns:
        DependencyCheck: Presence and optional version for this tool.
    """
    if name == ENUM4LINUX_NG_TOOL_NAME:
        command = resolve_enum4linux_ng()
        if command is None:
            return DependencyCheck(name=name, present=False, version=None)
        probe = _probe_version(command.executable, [*command.leading_args, "--help"])
    else:
        executable_path = _resolve_tool_path(name)
        if executable_path is None:
            return DependencyCheck(name=name, present=False, version=None)
        probe = _probe_version(executable_path, ["--version"])
    version = _version_from_probe(probe)
    return DependencyCheck(
        name=name,
        present=True,
        version=version,
        probe_returncode=probe.returncode,
        probe_timed_out=probe.timed_out,
        version_error=None if version is not None else _version_error(probe),
    )


@dataclass(frozen=True)
class VersionProbe:
    """Safe result of one version-probe subprocess.

    ``stdout`` is the only source from which a version may be parsed.
    ``stderr`` is retained for diagnostics and is never parsed as a version.
    """

    returncode: Optional[int]
    stdout: str
    stderr: str
    timed_out: bool


def _probe_version(executable: str, args: List[str]) -> VersionProbe:
    """Run a short version probe in the controlled tool environment."""
    try:
        env = build_tool_env(executable)
    except Exception:
        # A storage identity problem must not make doctor crash. The probe is
        # still attempted with an inherited environment and reports no version.
        try:
            completed = subprocess.run(
                [executable, *args], capture_output=True, text=True,
                timeout=_VERSION_TIMEOUT_SECONDS, check=False,
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
            return VersionProbe(None, "", "", isinstance(exc, subprocess.TimeoutExpired))
        return VersionProbe(
            completed.returncode, completed.stdout or "", completed.stderr or "", False
        )
    try:
        completed = subprocess.run(
            [executable, *args], capture_output=True, text=True,
            timeout=_VERSION_TIMEOUT_SECONDS, check=False, env=env,
        )
    except subprocess.TimeoutExpired as exc:
        return VersionProbe(
            None, _as_text(exc.stdout), _as_text(exc.stderr), True
        )
    except OSError:
        return VersionProbe(None, "", "", False)
    return VersionProbe(
        completed.returncode, completed.stdout or "", completed.stderr or "", False
    )


def _as_text(value: object) -> str:
    """Normalize timeout stdout/stderr that may be bytes or None."""
    if value is None:
        return ""
    if isinstance(value, bytes):
        return value.decode("utf-8", errors="replace")
    return str(value)


def _version_from_probe(probe: VersionProbe) -> Optional[str]:
    """Return a dotted version from rc-0 stdout only; stderr is never parsed."""
    if probe.timed_out or probe.returncode != 0:
        return None
    first_line = (probe.stdout or "").strip().splitlines()
    if not first_line:
        return None
    match = _VERSION_PATTERN.search(first_line[0].strip())
    return match.group(1) if match else None


def _version_error(probe: VersionProbe) -> str:
    """Build a diagnostic string when no version could be read from the probe."""
    if probe.timed_out:
        return f"version probe timed out after {_VERSION_TIMEOUT_SECONDS}s"
    if probe.returncode is None:
        return "version probe could not be executed"
    return f"version probe rc={probe.returncode}: {probe.stderr.strip()[:200]}"


def _detect_ng_version() -> Optional[str]:
    """Probe enum4linux-ng through the shared resolver and read its version.

    enum4linux-ng prints its version in the first line of --help output:
    ``ENUM4LINUX - next generation (v1.3.10)``. A non-zero return code or a
    version-like string found only on stderr never yields a version.
    """
    command = resolve_enum4linux_ng()
    if command is None:
        return None
    probe = _probe_version(command.executable, [*command.leading_args, "--help"])
    return _version_from_probe(probe)


def netlab_home_path() -> Path:
    """Return the NetLab home directory (session DBs live under it).

    Returns:
        Path: ``<home>/.netlab`` — resolved by the single non-credential
        resolver in core/storage_paths.py, never a hardcoded absolute path.
    """
    return storage_paths.netlab_home()


def check_netlab_dir() -> DependencyCheck:
    """Inspect ``~/.netlab`` without creating or writing anything.

    ``doctor`` is strictly read-only: it performs no mkdir, SQLite open or
    write probe. A missing directory means storage has not been initialized
    yet, not that the environment is unusable. ``os.access`` is only an
    indicator; the actual write operation remains authoritative.

    TOOL-01 (lot L0): the path comes from the single non-credential resolver
    in core/storage_paths.py. This diagnostic is allowed under root because
    it neither creates nor modifies persistent state.

    Returns:
        DependencyCheck: name=".netlab". present=True when the directory
        is usable. version holds the resolved path or an error detail.
        Never raises.
    """
    try:
        path = netlab_home_path()
    except storage_paths.StoragePathError as exc:
        return DependencyCheck(
            name=NETLAB_HOME_NAME,
            present=False,
            version=str(exc),
        )
    try:
        state = storage_paths.inspect_path(path)
    except OSError as exc:
        return DependencyCheck(
            name=NETLAB_HOME_NAME,
            present=False,
            version=f"{path} : inspection impossible : {exc}",
        )
    if not state.exists:
        return DependencyCheck(
            name=NETLAB_HOME_NAME,
            present=True,
            version=f"{path} (absent : sera créé lors de la première écriture)",
        )
    if not state.is_dir or state.is_symlink:
        return DependencyCheck(
            name=NETLAB_HOME_NAME,
            present=False,
            version=f"{path} existe mais n'est pas un répertoire sûr",
        )
    details = []
    details.extend(state.problems)
    uid = storage_paths.effective_uid()
    if uid is not None and state.uid not in (None, uid):
        details.append(f"propriétaire uid={state.uid}, utilisateur effectif uid={uid}")
    if not details:
        return DependencyCheck(
            name=NETLAB_HOME_NAME,
            present=True,
            version=f"{path} (droits indicatifs ; aucun test d'écriture effectué)",
        )
    return DependencyCheck(
        name=NETLAB_HOME_NAME,
        present=False,
        version=f"{path} : " + "; ".join(details),
    )


def check_environment() -> List[DependencyCheck]:
    """Run all NetLab environment checks.

    Order: python, each name in EXTERNAL_TOOLS, then ~/.netlab/.

    Returns:
        List[DependencyCheck]: One entry per verified item.
    """
    checks: List[DependencyCheck] = [check_python()]
    for name in EXTERNAL_TOOLS:
        checks.append(check_external_tool(name))
    checks.append(check_netlab_dir())
    return checks


def check_optional_tools() -> List[Tuple[DependencyCheck, str]]:
    """Check optional tools and pair each result with its documented effect.

    Missing optional tools do not make the environment unusable.
    """
    return [
        (check_external_tool(name), effect)
        for name, effect in OPTIONAL_TOOL_EFFECTS
    ]


def environment_ready(checks: List[DependencyCheck]) -> bool:
    """Return True only if every required check is usable.

    Python is usable when its version is >= 3.11.
    External tools and ~/.netlab/ are usable when present is True.

    Args:
        checks: Output of check_environment() (or an equivalent list).

    Returns:
        bool: True when a scan may be attempted from an environment standpoint.
    """
    by_name = {check.name: check for check in checks}
    python_check = by_name.get("python")
    if python_check is None or not python_version_ok(python_check.version):
        return False
    # TOOL-01 L2 (D-06): only Nmap is required for the global readiness.
    # `enum4linux-ng` moved to the per-function diagnostic (`smb_enum`) and is
    # no longer part of the global environment_ready() aggregation.
    for name in EXTERNAL_TOOLS:
        tool = by_name.get(name)
        if tool is None or not tool.present:
            return False
        if tool.probe_returncode is not None and tool.probe_returncode != 0:
            # Present but broken (e.g. version probe failed / Nmap broken).
            return False
    netlab = by_name.get(NETLAB_HOME_NAME)
    if netlab is None or not netlab.present:
        return False
    return True


def check_status(check: DependencyCheck) -> str:
    """Return a machine-readable status for one check.

    Values:
        "ok" — usable for NetLab
        "missing" — external tool not on PATH
        "python_too_old" — interpreter below 3.11
        "failed" — ~/.netlab/ missing, not creatable, or not writable
        "broken" — present but the version probe did not succeed (rc != 0)

    Args:
        check: One DependencyCheck.

    Returns:
        str: Status token for the CLI to display.
    """
    if check.name == "python":
        return "ok" if python_version_ok(check.version) else "python_too_old"
    if check.name == NETLAB_HOME_NAME:
        return "ok" if check.present else "failed"
    if not check.present:
        return "missing"
    if check.probe_returncode is not None and check.probe_returncode != 0:
        return "broken"
    if check.probe_timed_out:
        return "broken"
    return "ok"


# ---------------------------------------------------------------------------
# TOOL-01 L2 (Doctor) — per-function diagnostics
# ---------------------------------------------------------------------------

def check_functions() -> List[FunctionCheck]:
    """Return one read-only diagnostic per feature.

    The list covers the Nmap diagnostic (binary/version/options/privilege
    hints), the SMB function (``enum4linux-ng``), Scapy, credentials, DNS and
    passive tools, plus the persistence check. No side effect is performed:
    every value is derived from existing read-only helpers (``check_external_tool``,
    ``check_netlab_dir``, ``core.platform_runtime.privilege_snapshot`` and
    ``importlib`` capability imports).

    The function statuses are the contractual tokens ``DISPONIBLE`` /
    ``LIMITÉ`` / ``INDISPONIBLE`` / ``INDÉTERMINÉ``. Capability hints coming from
    :mod:`core.platform_runtime` are never promoted to a proof of scan readiness.
    """
    if sys.platform == "win32" or os.name == "nt":
        # TOOL-01 L2 (D-08): Windows stays outside the Linux-first validation
        # scope. No POSIX probe is executed here; the functions are reported
        # with the deferred / unavailable statuses.
        return [
            FunctionCheck(
                name="nmap",
                status=FUNCTION_STATUS_INDISPONIBLE,
                reason="Windows : diagnostic Nmap différé (priorité Linux, D-08)",
                details=(),
            ),
            FunctionCheck(
                name="smb_enum",
                status=FUNCTION_STATUS_INDISPONIBLE,
                reason="Windows : diagnostic SMB différé (D-08)",
                details=(),
            ),
            FunctionCheck(
                name="scapy_arp",
                status=FUNCTION_STATUS_INDETERMINE,
                reason="Windows : diagnostic Scapy différé (D-08)",
                details=(),
            ),
            FunctionCheck(
                name="default_creds",
                status=FUNCTION_STATUS_INDETERMINE,
                reason="Windows : diagnostic default_creds différé (D-08)",
                details=(),
            ),
            FunctionCheck(
                name="dns_enum",
                status=FUNCTION_STATUS_INDETERMINE,
                reason="Windows : diagnostic DNS différé (D-08)",
                details=(),
            ),
            FunctionCheck(
                name="passive_recon",
                status=FUNCTION_STATUS_INDETERMINE,
                reason="Windows : diagnostic passive_recon différé (D-08)",
                details=(),
            ),
            FunctionCheck(
                name="persistence",
                status=FUNCTION_STATUS_INDISPONIBLE,
                reason="Windows : diagnostic persistence délégué au check L0 read-only",
                details=(),
            ),
        ]

    checks: List[FunctionCheck] = []

    nmap_check = check_external_tool("nmap")
    if not nmap_check.present:
        checks.append(FunctionCheck(
            name="nmap",
            status=FUNCTION_STATUS_INDISPONIBLE,
            reason=f"nmap absent: {nmap_check.version_error or 'binary not found'}",
            details=(f"version={nmap_check.version}",),
        ))
    elif nmap_check.version is None or (
        nmap_check.probe_returncode is not None and nmap_check.probe_returncode != 0
    ):
        checks.append(FunctionCheck(
            name="nmap",
            status=FUNCTION_STATUS_INDISPONIBLE,
            reason=f"nmap present but broken: {nmap_check.version_error or 'version probe failed'}",
            details=(f"version={nmap_check.version}",),
        ))
    else:
        nmap_executable = _resolve_tool_path("nmap") or "nmap"
        options, help_probe = probe_help_options(nmap_executable, [])
        capability = privilege_snapshot(nmap_executable)
        options_detail = (
            f"options={','.join(sorted(options))}"
            if options is not None
            else f"options_unavailable(rc={help_probe.returncode})"
        )
        checks.append(FunctionCheck(
            name="nmap",
            status=FUNCTION_STATUS_DISPONIBLE,
            reason=f"nmap ok (version {nmap_check.version})",
            details=(
                f"version={nmap_check.version}",
                f"file_capabilities={capability.nmap_file_capabilities}",
                f"cap_eff={capability.cap_eff}",
                f"cap_prm={capability.cap_prm}",
                f"cap_bnd={capability.cap_bnd}",
                f"cap_inh={capability.cap_inh}",
                f"cap_amb={capability.cap_amb}",
                f"no_new_privs={capability.no_new_privs}",
                options_detail,
            ),
        ))

    smb_check = check_external_tool(ENUM4LINUX_NG_TOOL_NAME)
    smb_command = resolve_enum4linux_ng()
    smb_resolution = inspect_enum4linux_ng()
    if not smb_check.present:
        # TOOL-01 D-06: absence/unavailability of enum4linux-ng means SMB is
        # INDISPONIBLE only. The reason distinguishes the exact state.
        if smb_resolution.status == STATUS_NOT_FOUND and smb_resolution.source == SOURCE_NOT_FOUND:
            reason = "enum4linux-ng absent: SMB indisponible (D-06)"
        elif smb_resolution.status == STATUS_DEPENDENCIES_MISSING:
            reason = (
                "enum4linux-ng dependencies missing: "
                f"{smb_resolution.detail or 'Python dependency missing'}"
            )
        elif smb_resolution.status == STATUS_NOT_EXECUTABLE:
            reason = (
                "enum4linux-ng not executable: "
                f"{smb_resolution.detail or 'file is not executable'}"
            )
        elif smb_resolution.status == STATUS_INVALID or smb_resolution.source == SOURCE_USER_CONFIGURATION:
            reason = (
                "enum4linux-ng invalid: "
                f"{smb_resolution.detail or 'invalid configuration'}"
            )
        else:
            reason = "enum4linux-ng absent: SMB indisponible (D-06)"
        smb_details = [
            f"resolution={smb_resolution.source}",
            f"status={smb_resolution.status_label}",
            f"source={smb_resolution.source_label}",
        ]
        if smb_resolution.configured_path:
            smb_details.append(f"configured_path={smb_resolution.configured_path}")
        if smb_resolution.effective_path:
            smb_details.append(f"path={smb_resolution.effective_path}")
        if smb_resolution.interpreter:
            smb_details.append(f"interpreter={smb_resolution.interpreter}")
        if smb_resolution.detail:
            smb_details.append(f"detail={smb_resolution.detail}")
        smb_details.append(f"version={smb_check.version}")
        checks.append(FunctionCheck(
            name="smb_enum",
            status=FUNCTION_STATUS_INDISPONIBLE,
            reason=reason,
            details=tuple(smb_details),
        ))
    elif smb_command is None:
        checks.append(FunctionCheck(
            name="smb_enum",
            status=FUNCTION_STATUS_INDISPONIBLE,
            reason="enum4linux-ng unresolvable: check ENUM4LINUX_NG_PYTHON/ENUM4LINUX_NG_SCRIPT",
            details=enum4linux_ng_status_detail(),
        ))
    elif smb_check.version is None or (
        smb_check.probe_returncode is not None and smb_check.probe_returncode != 0
    ):
        checks.append(FunctionCheck(
            name="smb_enum",
            status=FUNCTION_STATUS_INDISPONIBLE,
            reason=f"enum4linux-ng present but unusable: {smb_check.version_error or 'version probe failed'}",
            details=(
                f"executable={smb_command.executable}",
                f"path={smb_resolution.effective_path or smb_command.executable}",
                f"source={smb_command.source_label}",
                f"status={smb_resolution.status_label}",
                f"version={smb_check.version}",
            ),
        ))
    else:
        enum_probe = _probe_version(
            smb_command.executable, [*smb_command.leading_args, "--help"]
        )
        enum_options = (
            parse_help_options(enum_probe.stdout)
            if not enum_probe.timed_out and enum_probe.returncode == 0
            else None
        )
        missing_options = [
            option for option in ("-A", "-oJ")
            if option not in (enum_options or set())
        ]
        smb_status = FUNCTION_STATUS_LIMITE if missing_options else FUNCTION_STATUS_DISPONIBLE
        effective_path = smb_resolution.effective_path or smb_command.executable
        smb_ok_details = [
            f"executable={smb_command.executable}",
            f"path={effective_path}",
            f"resolution={smb_command.source}",
            f"source={smb_command.source_label}",
            f"status={_STATUS_LABELS[STATUS_AVAILABLE]}",
            f"version={smb_check.version}",
        ]
        if smb_resolution.interpreter:
            smb_ok_details.append(f"interpreter={smb_resolution.interpreter}")
        smb_ok_details.append(
            f"options={','.join(sorted(enum_options)) if enum_options is not None else 'unknown'}"
        )
        checks.append(FunctionCheck(
            name="smb_enum",
            status=smb_status,
            reason=(
                f"enum4linux-ng ok (version {smb_check.version})"
                + (
                    f"; options manquants : {', '.join(missing_options)}"
                    if missing_options
                    else ""
                )
            ),
            details=tuple(smb_ok_details),
        ))

    try:
        importlib.import_module("scapy.all")
        scapy_status = FUNCTION_STATUS_DISPONIBLE
        scapy_reason = "scapy importable (import only, no packet sent)"
    except ModuleNotFoundError:
        scapy_status = FUNCTION_STATUS_INDISPONIBLE
        scapy_reason = "scapy module absent: no packet engine available"
    except Exception as exc:
        scapy_status = FUNCTION_STATUS_INDETERMINE
        scapy_reason = f"scapy import failed: {exc}"
    checks.append(FunctionCheck(
        name="scapy_arp",
        status=scapy_status,
        reason=scapy_reason,
        details=(),
    ))

    creds_missing: List[str] = []
    creds_failed: Optional[str] = None
    for module_name in ("ftplib", "socket", "paramiko", "smbprotocol"):
        try:
            importlib.import_module(module_name)
        except ModuleNotFoundError:
            creds_missing.append(module_name)
        except Exception as exc:
            creds_failed = f"{module_name}: {exc}"
    if creds_failed is not None:
        creds_status = FUNCTION_STATUS_INDETERMINE
        creds_reason = f"default_creds module failed: {creds_failed}"
    elif creds_missing:
        creds_status = FUNCTION_STATUS_INDISPONIBLE
        creds_reason = f"default_creds module(s) absent: {', '.join(creds_missing)}"
    else:
        creds_status = FUNCTION_STATUS_DISPONIBLE
        creds_reason = "default_creds modules importable (no credential tested)"
    checks.append(FunctionCheck(
        name="default_creds",
        status=creds_status,
        reason=creds_reason,
        details=(),
    ))

    try:
        importlib.import_module("dns")
        dns_status = FUNCTION_STATUS_DISPONIBLE
        dns_reason = "dns module importable (dnspython; no query sent)"
    except ModuleNotFoundError:
        dns_status = FUNCTION_STATUS_INDISPONIBLE
        dns_reason = "dns module absent: dnspython not installed"
    except Exception as exc:
        dns_status = FUNCTION_STATUS_INDETERMINE
        dns_reason = f"dns module failed: {exc}"
    checks.append(FunctionCheck(
        name="dns_enum",
        status=dns_status,
        reason=dns_reason,
        details=(),
    ))

    arp_check = check_external_tool("arp")
    ip_check = check_external_tool("ip")
    passive_status = (
        FUNCTION_STATUS_DISPONIBLE
        if (arp_check.present or ip_check.present)
        else FUNCTION_STATUS_INDISPONIBLE
    )
    checks.append(FunctionCheck(
        name="passive_recon",
        status=passive_status,
        reason=(
            "passive tools available (arp/ip)"
            if passive_status == FUNCTION_STATUS_DISPONIBLE
            else "no passive ARP resolution tool (arp/ip) available"
        ),
        details=(),
    ))

    netlab_check = check_netlab_dir()
    persistence_status = (
        FUNCTION_STATUS_DISPONIBLE
        if netlab_check.present
        else FUNCTION_STATUS_INDISPONIBLE
    )
    checks.append(FunctionCheck(
        name="persistence",
        status=persistence_status,
        reason=(
            "persistence storage inspectable (read-only)"
            if netlab_check.present
            else f"persistence storage not usable: {netlab_check.version}"
        ),
        details=(f"netlab={netlab_check.version}",),
    ))
    return checks


def parse_help_options(text: str) -> Set[str]:
    """Parse tool ``--help`` output into the set of supported options.

    Slash-separated option groups are split so that each member is recognised
    exactly (``-sS/sT/sA/sW/sM`` yields ``-sS``, ``-sT``, ``-sA``, ``-sW``,
    ``-sM``). A substring such as ``-sT`` inside ``-sS`` is never used to claim
    support. Long options (``--version``) are normalised by stripping the
    duplicate dashes. Non option tokens are ignored.
    """
    found: Set[str] = set()
    for token in (text or "").split():
        if not token.startswith("-") or token in ("-", "--") or token in ("-h", "--help"):
            continue
        for part in token.split("/"):
            normalized = part if part.startswith("--") else "-" + part.lstrip("-")
            if not normalized or normalized in ("-", "--"):
                continue
            found.add(normalized)
    return found


def probe_help_options(
    executable: str, args: List[str]
) -> Tuple[Optional[Set[str]], VersionProbe]:
    """Probe ``--help`` via the controlled tool environment and parse options.

    The probe requires a zero return code and reads stdout only (stderr stays
    in the diagnostic). A timeout or OS error yields ``(None, probe)``.
    """
    probe = _probe_version(executable, [*args, "--help"])
    options: Optional[Set[str]] = None
    if not probe.timed_out and probe.returncode == 0:
        options = parse_help_options(probe.stdout)
    return options, probe


def python_version_ok(version: Optional[str]) -> bool:
    """Return True if version is Python 3.11 or newer.

    Args:
        version: Dotted version string (e.g. "3.12.3"), or None.

    Returns:
        bool: False when version is missing or below 3.11.
    """
    parsed = _parse_dotted_version(version)
    if parsed is None:
        return False
    major, minor = parsed[0], parsed[1]
    return (major, minor) >= REQUIRED_PYTHON


def _parse_dotted_version(version: Optional[str]) -> Optional[Tuple[int, int, int]]:
    """Parse a dotted version into (major, minor, micro).

    Args:
        version: Dotted version string, or None.

    Returns:
        Tuple of three ints, or None if parsing fails.
    """
    if version is None:
        return None
    parts = version.strip().split(".")
    if len(parts) < 2:
        return None
    try:
        major = int(parts[0])
        minor = int(parts[1])
        micro = int(parts[2]) if len(parts) > 2 else 0
    except ValueError:
        return None
    return (major, minor, micro)


def _detect_version(executable_path: str) -> Optional[str]:
    """Run ``<tool> --version`` and extract a dotted version from stdout only.

    A zero return code is required. Any OS error, timeout, non-zero exit, empty
    stdout, or a version-like string present only on stderr yields ``None``.
    Does not raise.

    Args:
        executable_path: Absolute path from shutil.which.

    Returns:
        Optional[str]: Dotted version, or None.
    """
    return _version_from_probe(_probe_version(executable_path, ["--version"]))
