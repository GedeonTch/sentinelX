"""
core/dependencies.py — Environment checks for SentinelX NetLab V1

Verifies that the host is ready before any real scan:
- Python >= 3.11 (running interpreter)
- nmap on PATH
- enum4linux-ng (external tool, own venv at ENUM4LINUX_NG_BIN)
- ~/.netlab/ exists (or can be created) and is writable

Returns one typed DependencyCheck per item. Never a single global bool
as the primary result. Never scans, never creates Finding objects.

Rules enforced here:
- ZERO import sqlite3
- ZERO import from cli
- ZERO print()
- ZERO scan / Finding generation
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional, Tuple

from core import storage_paths
from core.platform_runtime import build_tool_env

REQUIRED_PYTHON: Tuple[int, int] = (3, 11)
EXTERNAL_TOOLS: Tuple[str, ...] = ("nmap", "enum4linux-ng")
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

# enum4linux-ng is an external tool with its own venv — not installed inside
# the SentinelX venv. SentinelX calls it as a subprocess via its own Python.
# Override via environment variables if installed elsewhere.
_ENUM4LINUX_NG_DEFAULT_PYTHON = "/home/anonymous/enum4linux-ng/venv/bin/python"
_ENUM4LINUX_NG_DEFAULT_SCRIPT = "/home/anonymous/enum4linux-ng/enum4linux-ng"
ENUM4LINUX_NG_PYTHON: str = os.environ.get(
    "ENUM4LINUX_NG_PYTHON", _ENUM4LINUX_NG_DEFAULT_PYTHON
)
ENUM4LINUX_NG_SCRIPT: str = os.environ.get(
    "ENUM4LINUX_NG_SCRIPT", _ENUM4LINUX_NG_DEFAULT_SCRIPT
)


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
    """

    name: str
    present: bool
    version: Optional[str] = None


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
    """Return the absolute path for an external tool, or None if not found.

    For ``enum4linux-ng``, checks ``ENUM4LINUX_NG_SCRIPT`` (env override or
    default path) because it lives outside the SentinelX venv and is invoked
    via ``ENUM4LINUX_NG_PYTHON ENUM4LINUX_NG_SCRIPT``.

    For all other tools, uses ``shutil.which`` against the system PATH.

    Args:
        name: Executable name (e.g. "enum4linux-ng", "nmap").

    Returns:
        Optional[str]: Absolute path of the script/binary, or None.
    """
    if name == "enum4linux-ng":
        script = Path(ENUM4LINUX_NG_SCRIPT)
        python = Path(ENUM4LINUX_NG_PYTHON)
        if script.is_file() and python.is_file():
            return str(script)
        return None
    return shutil.which(name)


def check_external_tool(name: str) -> DependencyCheck:
    """Look up an external tool on PATH and try to read its version.

    Missing tools return present=False. A found binary that fails version
    detection still returns present=True with version=None. Never raises
    for a missing or broken tool.

    For ``enum4linux-ng``, the tool is invoked via its own Python interpreter
    (``ENUM4LINUX_NG_PYTHON ENUM4LINUX_NG_SCRIPT --help``) because it lives
    in a separate venv with its own dependencies.

    Args:
        name: Executable name as it appears on PATH (e.g. "nmap").

    Returns:
        DependencyCheck: Presence and optional version for this tool.
    """
    executable_path = _resolve_tool_path(name)
    if executable_path is None:
        return DependencyCheck(name=name, present=False, version=None)
    if name == "enum4linux-ng":
        version = _detect_ng_version()
    else:
        version = _detect_version(executable_path)
    return DependencyCheck(name=name, present=True, version=version)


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


def _detect_ng_version() -> Optional[str]:
    """Run enum4linux-ng via its own Python and extract a version from stdout.

    enum4linux-ng prints its version in the first line of --help output:
    ``ENUM4LINUX - next generation (v1.3.10)``. A non-zero return code or a
    version-like string found only on stderr never yields a version.
    """
    probe = _probe_version(
        ENUM4LINUX_NG_PYTHON, [ENUM4LINUX_NG_SCRIPT, "--help"]
    )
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
    for name in EXTERNAL_TOOLS:
        tool = by_name.get(name)
        if tool is None or not tool.present:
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

    Args:
        check: One DependencyCheck.

    Returns:
        str: Status token for the CLI to display.
    """
    if check.name == "python":
        return "ok" if python_version_ok(check.version) else "python_too_old"
    if check.name == NETLAB_HOME_NAME:
        return "ok" if check.present else "failed"
    if check.present:
        return "ok"
    return "missing"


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
