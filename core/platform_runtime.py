"""Diagnostics de plateforme et environnement contrôlé des outils locaux.

Ce module fournit des indices read-only sur l'environnement du processus et
construit l'environnement transmis aux sous-processus locaux. Il ne confère
aucun privilège, n'envoie aucun paquet, ne crée aucun fichier et ne lance
jamais ``sudo`` ou ``setcap``.

Les capacités Linux et file capabilities sont uniquement des indices de
disponibilité : elles ne prouvent pas qu'un scan fonctionnerait réellement.
"""
from __future__ import annotations

import errno
import os
import re
import subprocess
import sys
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Mapping, Optional, Tuple


_STATUS_FIELDS = {
    "Uid": "uids",
    "CapEff": "cap_eff",
    "CapPrm": "cap_prm",
    "CapBnd": "cap_bnd",
    "CapInh": "cap_inh",
    "CapAmb": "cap_amb",
    "NoNewPrivs": "no_new_privs",
}
_HEX_VALUE = re.compile(r"^[0-9a-fA-F]+$")
_SECRET_NAME = re.compile(r"(password|passwd|token|secret|credential|community|api[_-]?key)", re.I)
_SECRET_ASSIGNMENT = re.compile(
    r"(?i)(\b(?:password|passwd|token|secret|credential|community|api[_-]?key)\b\s*[=:]\s*)([^\s,;]+)"
)


@dataclass(frozen=True)
class CapabilitySnapshot:
    """Read-only privilege/capability snapshot for the current process.

    Capability bitmasks are integers parsed from ``/proc/self/status``.
    Missing, malformed, or inaccessible values remain ``None``; they are never
    inferred from file capabilities or from the process name.
    """

    platform: str
    uids: Optional[Tuple[int, int, int, int]]
    uid: Optional[int]
    effective_uid: Optional[int]
    cap_eff: Optional[int]
    cap_prm: Optional[int]
    cap_bnd: Optional[int]
    cap_inh: Optional[int]
    cap_amb: Optional[int]
    no_new_privs: Optional[int]
    ping_group_range: Optional[Tuple[int, int]]
    nmap_file_capabilities: Optional[bool]
    errors: Tuple[str, ...] = ()

    @property
    def capabilities_are_indicative_only(self) -> bool:
        """Capabilities do not prove that a real scan would succeed."""
        return True


@dataclass(frozen=True)
class _LinuxStatus:
    """Parsed Linux ``/proc/self/status`` fields and safe diagnostics."""

    uids: Optional[Tuple[int, int, int, int]]
    cap_eff: Optional[int]
    cap_prm: Optional[int]
    cap_bnd: Optional[int]
    cap_inh: Optional[int]
    cap_amb: Optional[int]
    no_new_privs: Optional[int]
    errors: Tuple[str, ...]


def platform_family() -> str:
    """Return the normalized operating-system family."""
    if sys.platform.startswith("linux"):
        return "linux"
    if sys.platform == "win32" or os.name == "nt":
        return "windows"
    return "other"


def _read_text(path: os.PathLike[str] | str) -> str:
    """Read a small local diagnostic file as UTF-8 with replacement."""
    return Path(path).read_text(encoding="utf-8", errors="replace")


def _parse_linux_status_text(text: str) -> _LinuxStatus:
    """Parse selected fields from Linux process status text.

    Malformed or absent values are left unknown and reported by field name;
    this parser does not synthesize zero-valued capabilities.
    """
    raw: dict[str, str] = {}
    for line in text.splitlines():
        key, separator, value = line.partition(":")
        if separator and key in _STATUS_FIELDS:
            raw[key] = value.strip()

    errors = []

    def parse_decimals(key: str, expected: int) -> Optional[Tuple[int, ...]]:
        value = raw.get(key)
        if value is None:
            errors.append(f"missing {key}")
            return None
        parts = value.split()
        if len(parts) != expected:
            errors.append(f"malformed {key}")
            return None
        try:
            return tuple(int(part, 10) for part in parts)
        except ValueError:
            errors.append(f"malformed {key}")
            return None

    def parse_hex(key: str) -> Optional[int]:
        value = raw.get(key)
        if value is None:
            errors.append(f"missing {key}")
            return None
        if not _HEX_VALUE.fullmatch(value):
            errors.append(f"malformed {key}")
            return None
        try:
            return int(value, 16)
        except ValueError:
            errors.append(f"malformed {key}")
            return None

    def parse_int(key: str) -> Optional[int]:
        value = raw.get(key)
        if value is None:
            errors.append(f"missing {key}")
            return None
        try:
            parsed = int(value, 10)
        except ValueError:
            errors.append(f"malformed {key}")
            return None
        if parsed not in (0, 1):
            errors.append(f"malformed {key}")
            return None
        return parsed

    uids = parse_decimals("Uid", 4)
    return _LinuxStatus(
        uids=uids, cap_eff=parse_hex("CapEff"), cap_prm=parse_hex("CapPrm"),
        cap_bnd=parse_hex("CapBnd"), cap_inh=parse_hex("CapInh"),
        cap_amb=parse_hex("CapAmb"), no_new_privs=parse_int("NoNewPrivs"),
        errors=tuple(errors),
    )


def _read_linux_status(path: os.PathLike[str] | str) -> _LinuxStatus:
    """Read and parse Linux process status without raising OS/parse errors."""
    if platform_family() != "linux":
        return _LinuxStatus(None, None, None, None, None, None, None,
                            ("Linux process status unavailable on this platform",))
    try:
        contents = _read_text(path)
    except (OSError, UnicodeError, ValueError) as exc:
        return _LinuxStatus(None, None, None, None, None, None, None,
                            (f"status read failed: {type(exc).__name__}",))
    return _parse_linux_status_text(contents)


def read_linux_status(path: os.PathLike[str] | str = "/proc/self/status") -> dict[str, object]:
    """Return parsed Linux status fields as a dictionary.

    This public diagnostic helper is read-only and best-effort. Absent or
    malformed fields are ``None`` and diagnostic field names are returned in
    ``errors``; no capability value is invented.
    """
    parsed = _read_linux_status(path)
    return {
        "uids": parsed.uids,
        "cap_eff": parsed.cap_eff,
        "cap_prm": parsed.cap_prm,
        "cap_bnd": parsed.cap_bnd,
        "cap_inh": parsed.cap_inh,
        "cap_amb": parsed.cap_amb,
        "no_new_privs": parsed.no_new_privs,
        "errors": parsed.errors,
    }


def _parse_ping_group_range(text: str) -> Optional[Tuple[int, int]]:
    """Parse the two decimal bounds in ``ping_group_range``."""
    parts = text.split()
    if len(parts) != 2:
        return None
    try:
        low, high = (int(part, 10) for part in parts)
    except ValueError:
        return None
    if low < 0 or high < low:
        return None
    return low, high


def _read_ping_group_range() -> tuple[Optional[Tuple[int, int]], Optional[str]]:
    """Read ping_group_range if available; it is diagnostic only."""
    if platform_family() != "linux":
        return None, None
    try:
        value = _read_text("/proc/sys/net/ipv4/ping_group_range").strip()
    except (OSError, UnicodeError, ValueError) as exc:
        return None, f"ping_group_range read failed: {type(exc).__name__}"
    parsed = _parse_ping_group_range(value)
    return parsed, None if parsed is not None else "malformed ping_group_range"


def detect_file_capabilities(path: os.PathLike[str] | str) -> Optional[bool]:
    """Read-only check for a Linux file-capability xattr.

    ``True`` means the xattr exists and is non-empty, ``False`` means the
    kernel reported it absent, and ``None`` means it could not be determined.
    This is an availability hint only, not evidence that execve or Nmap can use
    those capabilities. No xattr is created or modified.
    """
    if platform_family() != "linux":
        return None
    getxattr = getattr(os, "getxattr", None)
    if not callable(getxattr):
        return None
    try:
        value = getxattr(os.fspath(path), "security.capability")
    except OSError as exc:
        absent_errors = {getattr(errno, "ENODATA", 61), getattr(errno, "ENOATTR", 93)}
        if getattr(exc, "errno", None) in absent_errors:
            return False
        return None
    except (AttributeError, TypeError, ValueError):
        return None
    return bool(value)


def _optional_uid(name: str) -> Optional[int]:
    """Call one POSIX UID function only when the platform provides it."""
    function = getattr(os, name, None)
    if not callable(function):
        return None
    try:
        value = function()
    except (OSError, TypeError, ValueError):
        return None
    return value if isinstance(value, int) else None


def privilege_snapshot(nmap_path: Optional[os.PathLike[str] | str] = None) -> CapabilitySnapshot:
    """Return best-effort local privilege hints without network activity."""
    family = platform_family()
    errors = []
    uids = None
    cap_eff = cap_prm = cap_bnd = cap_inh = cap_amb = no_new_privs = None
    ping_range = None
    file_caps = None
    uid = effective_uid = None
    gids = None
    if family == "linux":
        status = _read_linux_status("/proc/self/status")
        uids = status.uids
        if uids is not None:
            uid, effective_uid = uids[0], uids[1]
        cap_eff, cap_prm, cap_bnd = status.cap_eff, status.cap_prm, status.cap_bnd
        cap_inh, cap_amb = status.cap_inh, status.cap_amb
        no_new_privs = status.no_new_privs
        errors.extend(status.errors)
        # Uid values from /proc are authoritative hints; POSIX calls are a
        # guarded fallback only when procfs could not provide them.
        if uid is None:
            uid = _optional_uid("getuid")
        if effective_uid is None:
            effective_uid = _optional_uid("geteuid")
        # Supplemental group IDs are not part of this snapshot contract.
        ping_range, ping_error = _read_ping_group_range()
        if ping_error:
            errors.append(ping_error)
        if nmap_path is not None:
            file_caps = detect_file_capabilities(nmap_path)
            if file_caps is None:
                errors.append("Nmap file capabilities unknown")
    elif family == "windows":
        # Windows admin/Npcap state is deliberately unknown in this Linux-first
        # lot. Do not call geteuid, pwd, /proc or getxattr here.
        errors.append("Windows privilege/Npcap state deferred; no probe performed")
    else:
        errors.append("privilege snapshot unsupported on this platform")
    return CapabilitySnapshot(
        platform=family, uids=uids, uid=uid, effective_uid=effective_uid,
        cap_eff=cap_eff, cap_prm=cap_prm, cap_bnd=cap_bnd, cap_inh=cap_inh,
        cap_amb=cap_amb, no_new_privs=no_new_privs, ping_group_range=ping_range,
        nmap_file_capabilities=file_caps, errors=tuple(errors),
    )


def _path_entries(value: Optional[str]) -> list[str]:
    """Split and de-duplicate PATH entries without discarding custom entries."""
    entries = []
    seen = set()
    if value:
        for entry in value.split(os.pathsep):
            if entry and entry not in seen:
                seen.add(entry)
                entries.append(entry)
    return entries


def _resolved_binary_path(binary_path: os.PathLike[str] | str,
                          base_env: Mapping[str, str]) -> Optional[Path]:
    """Resolve an executable path or name without executing it."""
    candidate = Path(binary_path)
    if candidate.is_absolute() or candidate.parent != Path("."):
        try:
            return candidate.resolve(strict=False)
        except (OSError, RuntimeError, ValueError):
            return None
    found = shutil_which(os.fspath(binary_path), base_env.get("PATH"))
    if found is None:
        return None
    try:
        return Path(found).resolve(strict=False)
    except (OSError, RuntimeError, ValueError):
        return Path(found)


def shutil_which(command: str, path: Optional[str]) -> Optional[str]:
    """Resolve a binary against the supplied PATH snapshot."""
    import shutil
    return shutil.which(command, path=path)


def _locale_is_available(name: str, env: Mapping[str, str]) -> bool:
    """Check locale availability via a short, read-only ``locale -a`` call."""
    try:
        completed = subprocess.run(
            ["locale", "-a"], capture_output=True, text=True, timeout=1.0,
            check=False, env={"PATH": env.get("PATH", os.defpath)},
        )
    except (OSError, subprocess.SubprocessError):
        return False
    if completed.returncode != 0:
        return False
    normalized = {line.strip().lower().replace("-", "").replace("_", ".")
                  for line in (completed.stdout or "").splitlines()}
    return name.lower().replace("-", "").replace("_", ".") in normalized


@lru_cache(maxsize=1)
def _preferred_locale() -> str:
    """Choose C.UTF-8 if installed, otherwise the guaranteed C locale."""
    base = os.environ.copy()
    return "C.UTF-8" if _locale_is_available("C.UTF-8", base) else "C"


def build_tool_env(binary_path: os.PathLike[str] | str,
                   base_env: Optional[Mapping[str, str]] = None) -> dict[str, str]:
    """Build a controlled, deterministic subprocess environment.

    On Linux, HOME is resolved through the L0 storage resolver *before* the
    child copy has any SUDO_* variables removed. Custom PATH entries and
    temporary-directory variables are preserved. Dangerous loader/Python and
    sudo variables are excluded. No ``NMAP_PRIVILEGED`` variable is added.

    On Windows, preserve required system variables and PATH; no POSIX calls are
    made. The V1 Windows privilege/Npcap state remains unknown/deferred.
    """
    parent_environment = os.environ if base_env is None else base_env
    family = platform_family()

    if family == "linux":
        # Resolve before constructing/filtering the child environment. This is
        # important when the parent is root and L0 relies on SUDO_* metadata.
        from core.storage_paths import resolve_home
        resolved_home = str(resolve_home())
    else:
        resolved_home = None

    source = dict(parent_environment)
    executable = _resolved_binary_path(binary_path, source)
    binary_dir = str(executable.parent) if executable is not None else None

    if family == "windows":
        path_key = next((key for key in source if key.lower() == "path"), "PATH")
        existing_path = source.get(path_key, "")
        system_root = source.get("SystemRoot") or source.get("WINDIR")
        path_entries = []
        if binary_dir:
            path_entries.append(binary_dir)
        path_entries.extend(_path_entries(existing_path))
        if system_root:
            path_entries.append(str(Path(system_root) / "System32"))
        path = os.pathsep.join(dict.fromkeys(path_entries))
        keys = ("SystemRoot", "WINDIR", "SystemDrive", "COMSPEC", "PATHEXT",
                "TEMP", "TMP", "USERPROFILE")
        result = {key: source[key] for key in keys if key in source}
        result[path_key] = path
        return result

    if family == "linux":
        path_entries = []
        if binary_dir:
            path_entries.append(binary_dir)
        path_entries.extend(_path_entries(source.get("PATH")))
        for system_dir in ("/usr/local/sbin", "/usr/local/bin", "/usr/sbin",
                           "/usr/bin", "/sbin", "/bin"):
            if system_dir not in path_entries:
                path_entries.append(system_dir)
        result = {"PATH": os.pathsep.join(path_entries), "HOME": resolved_home,
                  "LC_ALL": _preferred_locale()}
        for key in ("TMPDIR", "TMP", "TEMP"):
            if source.get(key):
                result[key] = source[key]
        return result

    # Other POSIX-like systems: retain a conservative executable search path,
    # but do not assume Linux /proc or capabilities.
    path_entries = ([binary_dir] if binary_dir else []) + _path_entries(source.get("PATH"))
    result = {"PATH": os.pathsep.join(dict.fromkeys(path_entries))}
    for key in ("HOME", "TMPDIR", "TMP", "TEMP"):
        if source.get(key):
            result[key] = source[key]
    return result


def redact_argv(argv: list[str] | Tuple[str, ...]) -> Tuple[str, ...]:
    """Return argv with common secret-valued options redacted."""
    output = []
    redact_next = False
    for arg in argv:
        text = str(arg)
        if redact_next:
            output.append("[redacted]")
            redact_next = False
            continue
        if text.startswith("--") and "=" in text:
            name, _value = text.split("=", 1)
            if _SECRET_NAME.search(name):
                output.append(f"{name}=[redacted]")
                continue
        if text.startswith("-") and text[1:] and _SECRET_NAME.search(text.lstrip("-")):
            output.append(text)
            redact_next = True
            continue
        output.append(text)
    return tuple(output)


def redact_diagnostic(text: str) -> str:
    """Redact common secret assignments from diagnostic output."""
    return _SECRET_ASSIGNMENT.sub(r"\1[redacted]", text)
