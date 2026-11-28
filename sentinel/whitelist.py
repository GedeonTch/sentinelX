"""
sentinel/whitelist.py — Whitelist management for Sentinel V1

Loads ~/.netlab/baseline_whitelist.yaml and provides functions to test
whether a detected NetworkChange is authorized by the user.

Rules enforced here:
- ZERO import sqlite3
- ZERO print() — display via core/logger.py
- Returns Optional[Whitelist] or bool — never raises on missing file
- Whitelist is the source of truth for "authorized change" decisions
- A whitelisted change still produces an event (resolved=1) — it is never invisible

CLI commands (implemented in cli.py) write to this YAML file:
    netlab sentinel whitelist list
    netlab sentinel whitelist add-host <ip> | remove-host <ip>
    netlab sentinel whitelist add-mac <mac> | remove-mac <mac>
    netlab sentinel whitelist add-port <host> <port> | remove-port <host> <port>
"""

from __future__ import annotations

import collections.abc
import ipaddress
import os
import re
import secrets
import stat
from contextlib import contextmanager
from dataclasses import dataclass, field
from functools import wraps
from inspect import signature
from pathlib import Path
from typing import List, Dict, Optional, Tuple, Any, TextIO

import yaml

from core import storage_paths
from core.logger import display


class WhitelistError(Exception):
    """Raised when the whitelist file cannot be read or is structurally invalid."""


_DEFAULT_MAX_ALERTS = 3


# ---------------------------------------------------------------------------
# Default whitelist file path
# ---------------------------------------------------------------------------

# Compatibility/test override. Production callers resolve whitelist_path() at
# call time; this is None so no user home is captured during module import.
WHITELIST_PATH: Optional[Path] = None


def whitelist_path() -> Path:
    """Return the whitelist file path, resolved at call time.

    TOOL-01 (lot L0): the path is no longer captured at import time. It is
    resolved through the single non-credential resolver in
    core/storage_paths.py, so it cannot diverge from DB and report paths.
    ``WHITELIST_PATH`` exists only as a compatibility override for tests.
    """
    if WHITELIST_PATH is not None:
        return Path(WHITELIST_PATH)
    return storage_paths.whitelist_path()


# ---------------------------------------------------------------------------
# YAML loaders with whitelist-specific key validation
# ---------------------------------------------------------------------------

_YAML_MERGE_TAG = "tag:yaml.org,2002:merge"


class _WhitelistYamlLoader(yaml.SafeLoader):
    """Screen invalid mapping pairs before any YAML constructors run."""

    strict_keys = True

    def __init__(self, stream: str | bytes | TextIO) -> None:
        super().__init__(stream)
        self.key_warnings: List[str] = []
        self._emptied_mappings: set[yaml.MappingNode] = set()

    def compose_mapping_node(self, anchor: Optional[str]) -> yaml.MappingNode:
        node = super().compose_mapping_node(anchor)
        explicit_pairs = []
        for key_node, value_node in node.value:
            invalid_node = key_node
            if key_node.tag == _YAML_MERGE_TAG:
                problem = "clé de fusion YAML '<<'"
            elif isinstance(key_node, (yaml.SequenceNode, yaml.MappingNode)):
                problem = "clé YAML non hachable"
            elif value_node.tag == _YAML_MERGE_TAG:
                # A plain << can also be tagged as a merge in a value. Drop
                # the pair without retagging the node: aliases may use it as a key.
                problem = "valeur de fusion YAML '<<'"
                invalid_node = value_node
            else:
                explicit_pairs.append((key_node, value_node))
                continue

            if self.strict_keys:
                raise yaml.constructor.ConstructorError(
                    "lors de la construction d'un mapping",
                    node.start_mark,
                    f"{problem} non autorisée",
                    invalid_node.start_mark,
                )
            self.key_warnings.append(f"{problem} ignorée (ligne {invalid_node.start_mark.line + 1})")

        if node.value and not explicit_pairs:
            self._emptied_mappings.add(node)
        node.value = explicit_pairs
        return node

    def compose_sequence_node(self, anchor: Optional[str]) -> yaml.SequenceNode:
        node = super().compose_sequence_node(anchor)
        if node.tag in ("tag:yaml.org,2002:omap", "tag:yaml.org,2002:pairs"):
            # PyYAML requires one pair per item for these tags. An item emptied
            # by an ignored directive/key must not invalidate the whole document.
            node.value = [item for item in node.value if item not in self._emptied_mappings]
        return node


class StrictYamlLoader(_WhitelistYamlLoader):
    """Reject merge directives, unhashable keys and duplicate mapping keys."""


def _construct_mapping_strict(loader: StrictYamlLoader, node: yaml.MappingNode, deep: bool = False) -> Dict:
    if isinstance(node, yaml.MappingNode):
        loader.flatten_mapping(node)
    if not isinstance(node, yaml.MappingNode):
        raise yaml.constructor.ConstructorError(
            None, None, f"noeud de mapping attendu, reçu {node.id}", node.start_mark
        )
    mapping: Dict = {}
    for key_node, value_node in node.value:
        key = loader.construct_object(key_node, deep=deep)
        if not isinstance(key, collections.abc.Hashable):
            raise yaml.constructor.ConstructorError(
                "lors de la construction d'un mapping",
                node.start_mark,
                "clé non hachable trouvée",
                key_node.start_mark,
            )
        if key in mapping:
            raise yaml.constructor.ConstructorError(
                "lors de la construction d'un mapping",
                node.start_mark,
                f"clé YAML dupliquée : {key!r}",
                key_node.start_mark,
            )
        mapping[key] = loader.construct_object(value_node, deep=deep)
    return mapping


StrictYamlLoader.add_constructor(
    yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG,
    _construct_mapping_strict,
)


class TolerantYamlLoader(_WhitelistYamlLoader):
    """Warn on invalid mapping keys and keep the first occurrence of duplicates."""

    strict_keys = False


def _construct_mapping_tolerant(loader: TolerantYamlLoader, node: yaml.MappingNode, deep: bool = False) -> Dict:
    if isinstance(node, yaml.MappingNode):
        loader.flatten_mapping(node)
    if not isinstance(node, yaml.MappingNode):
        return {}
    mapping: Dict = {}
    for key_node, value_node in node.value:
        key = loader.construct_object(key_node, deep=deep)
        if not isinstance(key, collections.abc.Hashable):
            loader.key_warnings.append("clé YAML non hachable ignorée")
            continue
        if key in mapping:
            loader.key_warnings.append(f"clé YAML dupliquée ignorée : {key!r}")
            # Consume value node to keep parser state consistent
            loader.construct_object(value_node, deep=deep)
            continue
        mapping[key] = loader.construct_object(value_node, deep=deep)
    return mapping


TolerantYamlLoader.add_constructor(
    yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG,
    _construct_mapping_tolerant,
)


def _load_yaml(stream: str | bytes | TextIO, *, strict: bool = False) -> Tuple[Any, List[str]]:
    """Load a YAML stream without merges and with duplicate-key detection."""
    if strict:
        return yaml.load(stream, Loader=StrictYamlLoader), []
    loader = TolerantYamlLoader(stream)
    try:
        data = loader.get_single_data()
        return data, list(loader.key_warnings)
    finally:
        loader.dispose()


# ---------------------------------------------------------------------------
# Whitelist dataclass
# ---------------------------------------------------------------------------

@dataclass
class Whitelist:
    """Parsed content of baseline_whitelist.yaml.

    Attributes:
        allowed_new_macs:        List of MAC addresses allowed to appear as new.
        allowed_port_changes:    List of {host: ip, ports: [n, ...], ...} dicts.
        allowed_new_hosts:       List of IP addresses allowed to appear as new hosts.
        sentinel_max_alerts_per_hour: Alert threshold before silent mode.
    """
    allowed_new_macs: List[str] = field(default_factory=list)
    allowed_port_changes: List[Dict] = field(default_factory=list)
    allowed_new_hosts: List[str] = field(default_factory=list)
    sentinel_max_alerts_per_hour: int = _DEFAULT_MAX_ALERTS


# ---------------------------------------------------------------------------
# Load
# ---------------------------------------------------------------------------

def _parse_whitelist_data(
    data, *, strict: bool = False, initial_warnings: Optional[List[str]] = None
) -> Whitelist:
    """Build a whitelist, rejecting all invalid data in strict mode.

    Tolerant mode preserves valid categories and individual entries, matching
    the historical best-effort loader while warning about discarded values.
    """
    warnings: List[str] = list(initial_warnings or [])

    if data is None:
        # Option A: empty YAML file (0 bytes / comments only) is a valid empty whitelist
        data = {}

    if not isinstance(data, dict):
        message = "le document YAML doit être un objet"
        if strict:
            raise ValueError(message)
        detail = "; ".join([*warnings, message])
        display(f"[yellow]Whitelist load warning: {detail} — using empty whitelist.[/yellow]")
        return Whitelist()

    non_str_keys = [key for key in data if not isinstance(key, str)]
    if non_str_keys:
        if strict:
            raise ValueError(
                f"les clés du document YAML doivent être des chaînes : {', '.join(map(repr, non_str_keys))}"
            )
        warnings.append(
            f"clé(s) non textuelle(s) ignorée(s) : {', '.join(map(repr, non_str_keys))}"
        )

    allowed_keys = {
        "allowed_new_macs",
        "allowed_port_changes",
        "allowed_new_hosts",
        "sentinel_max_alerts_per_hour",
    }
    unknown_keys = {key for key in data if isinstance(key, str) and key not in allowed_keys}
    if unknown_keys:
        sorted_unknown = ", ".join(map(str, sorted(unknown_keys, key=str)))
        if strict:
            raise ValueError(f"clés inconnues : {sorted_unknown}")
        warnings.append(f"clés inconnues ignorées : {sorted_unknown}")

    def invalid(message: str) -> None:
        if strict:
            raise ValueError(message)
        warnings.append(message)

    raw_macs = data.get("allowed_new_macs", [])
    macs = []
    if not isinstance(raw_macs, list):
        invalid("allowed_new_macs doit être une liste")
    else:
        for mac in raw_macs:
            normalized = _normalize_mac(mac) if isinstance(mac, str) else ""
            if normalized:
                macs.append(normalized)
            else:
                invalid(f"adresse MAC invalide ignorée : {mac!r}")

    raw_hosts = data.get("allowed_new_hosts", [])
    hosts = []
    if not isinstance(raw_hosts, list):
        invalid("allowed_new_hosts doit être une liste")
    else:
        for host in raw_hosts:
            if isinstance(host, str):
                try:
                    hosts.append(str(ipaddress.ip_address(host)))
                except ValueError:
                    invalid(f"adresse IP hôte invalide ignorée : {host!r}")
            else:
                invalid(f"hôte invalide ignoré : {host!r}")

    raw_port_changes = data.get("allowed_port_changes", [])
    port_changes = []
    if not isinstance(raw_port_changes, list):
        invalid("allowed_port_changes doit être une liste")
    else:
        for index, entry in enumerate(raw_port_changes):
            if not isinstance(entry, dict):
                invalid(f"entrée de port {index} invalide, ignorée")
                continue
            if "host" not in entry or "ports" not in entry:
                invalid(f"entrée de port {index} incomplète (champs obligatoires 'host' et 'ports'), ignorée")
                continue
            if not isinstance(entry.get("host"), str):
                invalid(f"entrée de port {index} : le champ 'host' doit être une chaîne")
                continue
            try:
                host = str(ipaddress.ip_address(entry["host"]))
            except ValueError:
                invalid(f"adresse IP invalide pour l'entrée de port {index} : {entry['host']!r}")
                continue

            raw_ports = entry["ports"]
            if not isinstance(raw_ports, list):
                invalid(f"liste de ports {index} invalide, entrée ignorée")
                continue

            ports = []
            has_invalid_port = False
            for port in raw_ports:
                if isinstance(port, int) and not isinstance(port, bool) and 1 <= port <= 65535:
                    ports.append(port)
                else:
                    has_invalid_port = True
                    invalid(f"port invalide ignoré dans l'entrée {index} : {port!r}")

            if ports and (not has_invalid_port or not strict):
                # Preserve all extra fields (e.g. comment) from the original entry
                entry_copy = dict(entry)
                entry_copy["host"] = host
                entry_copy["ports"] = ports
                port_changes.append(entry_copy)

    raw_quota = data.get("sentinel_max_alerts_per_hour", _DEFAULT_MAX_ALERTS)
    try:
        if isinstance(raw_quota, bool) or (strict and type(raw_quota) is not int):
            raise ValueError("type non accepté")
        quota = int(raw_quota)
    except (TypeError, ValueError, OverflowError):
        invalid("sentinel_max_alerts_per_hour doit être un entier")
        quota = _DEFAULT_MAX_ALERTS

    if warnings:
        display(
            "[yellow]Whitelist load warning: entrées invalides ignorées : "
            + "; ".join(warnings)
            + "[/yellow]"
        )

    return Whitelist(
        allowed_new_macs=macs,
        allowed_port_changes=port_changes,
        allowed_new_hosts=hosts,
        sentinel_max_alerts_per_hour=quota,
    )


def _resolve_whitelist_path(path: Path, *, for_write: bool = False) -> Path:
    """Resolve a whitelist path without ever replacing its final symlink."""
    path = Path(path)
    try:
        if path.is_symlink():
            # strict=True distinguishes a broken link from a missing whitelist.
            return path.resolve(strict=True)
        if for_write:
            return path.parent.resolve(strict=True) / path.name
        return path.resolve(strict=False)
    except (OSError, RuntimeError) as exc:
        raise WhitelistError(f"Résolution du chemin impossible : {exc}") from exc


def _same_host(h1: object, h2: object) -> bool:
    """Compare two hosts (IP addresses or strings), canonicalizing IPs when possible."""
    if not isinstance(h1, str) or not isinstance(h2, str):
        return h1 == h2
    try:
        return ipaddress.ip_address(h1) == ipaddress.ip_address(h2)
    except ValueError:
        return h1 == h2


def load_whitelist(path: Optional[Path] = None, *, strict: bool = False) -> Whitelist:
    """Load the whitelist, tolerantly by default or fully validating in strict mode."""
    path = Path(path) if path is not None else whitelist_path()
    try:
        resolved = _resolve_whitelist_path(path)
        if not resolved.exists():
            return Whitelist()
        with open(resolved, "r", encoding="utf-8") as f:
            data, yaml_warnings = _load_yaml(f, strict=strict)
        return _parse_whitelist_data(data, strict=strict, initial_warnings=yaml_warnings)
    except Exception as exc:
        if strict:
            if isinstance(exc, WhitelistError):
                raise
            raise WhitelistError(str(exc)) from exc
        display(f"[yellow]Whitelist load warning: {exc} — using empty whitelist.[/yellow]")
        return Whitelist()


# ---------------------------------------------------------------------------
# Save (used by CLI whitelist commands)
# ---------------------------------------------------------------------------

@contextmanager
def _whitelist_lock(path: Path):
    """Hold a stable cross-platform process lock beside the resolved target."""
    import portalocker

    lock_path = path.with_name(path.name + ".lock")
    storage_paths.ensure_directory(lock_path.parent, "verrou whitelist")
    storage_paths.require_writable_target(
        lock_path, "verrou whitelist", create_target=True, target_mode=0o600
    )
    fd = os.open(lock_path, os.O_RDWR | os.O_CREAT, 0o600)
    stream = os.fdopen(fd, "a+b")
    try:
        portalocker.lock(stream, portalocker.LOCK_EX)
        yield
    finally:
        try:
            portalocker.unlock(stream)
        finally:
            stream.close()


def _existing_file_for_write(path: Path):
    """Check effective write access and return existing file metadata if present."""
    try:
        fd = os.open(path, os.O_WRONLY | getattr(os, "O_BINARY", 0))
    except FileNotFoundError:
        return None
    try:
        return os.fstat(fd)
    finally:
        os.close(fd)


def _write_atomic(whitelist: Whitelist, path: Path) -> None:
    storage_paths.ensure_directory(path.parent, "whitelist Sentinel")
    existing = _existing_file_for_write(path)
    data = {
        "allowed_new_macs": whitelist.allowed_new_macs,
        "allowed_port_changes": whitelist.allowed_port_changes,
        "allowed_new_hosts": whitelist.allowed_new_hosts,
        "sentinel_max_alerts_per_hour": whitelist.sentinel_max_alerts_per_hour,
    }

    temp_path = None
    fd = None
    try:
        # os.open applies the current umask without inspecting or changing it.
        for _ in range(100):
            candidate = path.parent / f".{path.name}.{secrets.token_hex(8)}.tmp"
            try:
                fd = os.open(
                    candidate,
                    os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0),
                    0o666,
                )
                temp_path = candidate
                break
            except FileExistsError:
                continue
        if fd is None or temp_path is None:
            raise FileExistsError("impossible de créer un fichier temporaire unique")
        if os.name == "nt":
            os.chmod(temp_path, 0o600)

        if existing is not None:
            # A foreign-owned target is rejected before this point; preserving
            # its ownership by chown would be an automatic ownership repair.
            # The existing owner/mode is validated before replacement. We
            # preserve mode on the newly created inode, but never chown it.
            try:
                if hasattr(os, "fchmod"):
                    os.fchmod(fd, stat.S_IMODE(existing.st_mode))
                else:
                    os.chmod(temp_path, stat.S_IMODE(existing.st_mode))
            except OSError:
                # Preserve the target on platforms that cannot alter file modes.
                raise

        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            fd = None
            yaml.safe_dump(data, stream, default_flow_style=False, allow_unicode=True)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp_path, path)
        temp_path = None
    finally:
        if fd is not None:
            os.close(fd)
        if temp_path is not None:
            try:
                temp_path.unlink()
            except OSError:
                pass


def save_whitelist(
    whitelist: Whitelist, path: Optional[Path] = None, *, _lock_held: bool = False
) -> None:
    """Atomically save YAML, preserving supported metadata of an existing file.

    Existing file effective write access is checked by opening it for writing
    without truncation (so ACL and other kernel-enforced permissions apply).
    Its mode is preserved when possible; ownership is never copied or repaired.
    ACLs, xattrs and SELinux contexts are not preserved. A new file is created
    with mode 0666 filtered by the process umask.

    TOOL-01 (lot L0): this is a persistent operation. It is refused under
    effective root, and the ownership, the mode and the type of the target
    are inspected before any write. SentinelX never repairs them.
    """
    path = Path(path) if path is not None else whitelist_path()
    storage_paths.require_persistent_operation("whitelist Sentinel")
    if not path.is_symlink():
        storage_paths.ensure_directory(path.parent, "whitelist Sentinel")
    resolved = _resolve_whitelist_path(path, for_write=True)
    storage_paths.require_writable_target(
        resolved, "whitelist Sentinel", create_target=True
    )
    if _lock_held:
        _write_atomic(whitelist, resolved)
    else:
        with _whitelist_lock(resolved):
            _write_atomic(whitelist, resolved)


def _locked_mutation(function):
    """Serialize each complete load-modify-save operation across processes."""
    function_signature = signature(function)

    @wraps(function)
    def wrapped(*args, **kwargs):
        bound = function_signature.bind(*args, **kwargs)
        bound.apply_defaults()
        raw_path = bound.arguments.get("path")
        path = Path(raw_path) if raw_path is not None else whitelist_path()
        storage_paths.require_persistent_operation("whitelist Sentinel")
        if not path.is_symlink():
            storage_paths.ensure_directory(path.parent, "whitelist Sentinel")
        resolved = _resolve_whitelist_path(path, for_write=True)
        storage_paths.require_writable_target(
            resolved, "whitelist Sentinel", create_target=True
        )
        bound.arguments["path"] = resolved
        with _whitelist_lock(resolved):
            return function(*bound.args, **bound.kwargs)

    return wrapped


# ---------------------------------------------------------------------------
# Allow / Unallow helpers (called by CLI)
# ---------------------------------------------------------------------------

@_locked_mutation
def allow_port(ip: str, port: int, path: Optional[Path] = None, *,
               strict: bool = False) -> bool:
    """Add a port authorization for a specific host.

    Returns True when the file was changed, False when the port was already
    authorized (no write).

    Args:
        ip:     Host IP address.
        port:   TCP port number to authorize.
        path:   Whitelist file path.
        strict: Raise WhitelistError on an unreadable or invalid file.
    """
    try:
        canonical_ip = str(ipaddress.ip_address(ip))
    except ValueError as exc:
        raise ValueError(f"Adresse IP invalide : {ip}") from exc
    if isinstance(port, bool) or not isinstance(port, int) or not (1 <= port <= 65535):
        raise ValueError(f"Port invalide (1-65535) : {port}")

    wl = load_whitelist(path, strict=strict)

    # Search the port in all entries of the host before any insertion
    for entry in wl.allowed_port_changes:
        if isinstance(entry, dict) and _same_host(entry.get("host"), canonical_ip):
            ports = entry.get("ports")
            if isinstance(ports, list) and port in ports:
                return False

    # Port is absent; append into the first existing entry for this host if present
    for entry in wl.allowed_port_changes:
        if isinstance(entry, dict) and _same_host(entry.get("host"), canonical_ip):
            entry.setdefault("ports", []).append(port)
            save_whitelist(wl, path, _lock_held=True)
            return True

    # Otherwise create a new entry for this host
    wl.allowed_port_changes.append({"host": canonical_ip, "ports": [port]})
    save_whitelist(wl, path, _lock_held=True)
    return True


@_locked_mutation
def unallow_port(ip: str, port: int, path: Optional[Path] = None, *,
                 strict: bool = False) -> bool:
    """Remove a port authorization for a specific host across all entries.

    Returns True when the port was removed, False when it was absent
    (no write).

    Args:
        ip:     Host IP address.
        port:   TCP port number to remove.
        path:   Whitelist file path.
        strict: Raise WhitelistError on an unreadable or invalid file.
    """
    try:
        canonical_ip = str(ipaddress.ip_address(ip))
    except ValueError as exc:
        raise ValueError(f"Adresse IP invalide : {ip}") from exc
    if isinstance(port, bool) or not isinstance(port, int) or not (1 <= port <= 65535):
        raise ValueError(f"Port invalide (1-65535) : {port}")

    wl = load_whitelist(path, strict=strict)
    removed = False
    for entry in wl.allowed_port_changes:
        if isinstance(entry, dict) and _same_host(entry.get("host"), canonical_ip):
            ports = entry.get("ports")
            if isinstance(ports, list) and port in ports:
                entry["ports"] = [p for p in ports if p != port]
                removed = True

    if not removed:
        return False

    wl.allowed_port_changes = [
        e for e in wl.allowed_port_changes
        if isinstance(e, dict) and e.get("ports")
    ]
    save_whitelist(wl, path, _lock_held=True)
    return True


@_locked_mutation
def allow_host(ip: str, path: Optional[Path] = None, *, strict: bool = False) -> bool:
    """Add a new host IP to the whitelist.

    Returns True when the file was changed, False when the host was already
    authorized (no write).

    Args:
        ip:     Host IP address to authorize.
        path:   Whitelist file path.
        strict: Raise WhitelistError on an unreadable or invalid file.
    """
    try:
        canonical = str(ipaddress.ip_address(ip))
    except ValueError as exc:
        raise ValueError(f"Adresse IP invalide : {ip}") from exc

    wl = load_whitelist(path, strict=strict)
    if any(_same_host(h, canonical) for h in wl.allowed_new_hosts):
        return False
    wl.allowed_new_hosts.append(canonical)
    save_whitelist(wl, path, _lock_held=True)
    return True


@_locked_mutation
def unallow_host(ip: str, path: Optional[Path] = None, *, strict: bool = False) -> bool:
    """Remove a host IP from the whitelist across all entries.

    Returns True when the host was removed, False when it was absent
    (no write).

    Args:
        ip:     Host IP address to remove.
        path:   Whitelist file path.
        strict: Raise WhitelistError on an unreadable or invalid file.
    """
    try:
        canonical = str(ipaddress.ip_address(ip))
    except ValueError as exc:
        raise ValueError(f"Adresse IP invalide : {ip}") from exc

    wl = load_whitelist(path, strict=strict)
    initial_len = len(wl.allowed_new_hosts)
    wl.allowed_new_hosts = [h for h in wl.allowed_new_hosts if not _same_host(h, canonical)]
    if len(wl.allowed_new_hosts) == initial_len:
        return False
    save_whitelist(wl, path, _lock_held=True)
    return True


@_locked_mutation
def allow_mac(ip: str, mac: str, path: Optional[Path] = None) -> None:
    """Add a MAC address to the allowed new MACs list.

    Args:
        ip:   Host IP (informational only — stored in comment context).
        mac:  MAC address to authorize.
        path: Whitelist file path.
    """
    wl = load_whitelist(path)
    normalized = _normalize_mac(mac)
    if normalized and not any(_normalize_mac(m) == normalized for m in wl.allowed_new_macs):
        wl.allowed_new_macs.append(normalized)
        save_whitelist(wl, path, _lock_held=True)


def unallow_mac(ip: str, path: Optional[Path] = None) -> None:
    """Remove MAC authorization for a host IP (removes all MACs for that IP).

    In V1 the whitelist stores MACs without IP binding — this removes all
    matching MACs. Caller should confirm before calling.

    Args:
        ip:   Host IP (used for display context only).
        path: Whitelist file path.
    """
    # V1: MAC whitelist is a flat list — nothing to match by IP
    # This is intentionally a no-op on the MAC list; the caller
    # manages which MACs to remove via allow_mac / direct YAML edit.
    display(
        f"[yellow]unallow mac for {ip}: edit ~/.netlab/baseline_whitelist.yaml "
        f"directly to remove specific MACs.[/yellow]"
    )


@_locked_mutation
def add_mac(mac: str, path: Optional[Path] = None, *, strict: bool = False) -> bool:
    """Add one normalized MAC address to the allowed new MACs list.

    ``unallow_mac`` is IP-oriented and intentionally a no-op in V1; the CLI
    needs a MAC-oriented removal, which lives here.

    Returns True when the file was changed, False when the MAC was already
    authorized (no write). Raises ValueError for an invalid MAC.
    """
    normalized = _normalize_mac(mac)
    if not normalized:
        raise ValueError(f"Adresse MAC invalide : {mac}")
    wl = load_whitelist(path, strict=strict)
    if any(_normalize_mac(m) == normalized for m in wl.allowed_new_macs):
        return False
    wl.allowed_new_macs.append(normalized)
    save_whitelist(wl, path, _lock_held=True)
    return True


@_locked_mutation
def remove_mac(mac: str, path: Optional[Path] = None, *, strict: bool = False) -> bool:
    """Remove all occurrences of a normalized MAC address from the allowed new MACs list.

    Returns True when the MAC was removed, False when it was absent (no write).
    Raises ValueError for an invalid MAC.
    """
    normalized = _normalize_mac(mac)
    if not normalized:
        raise ValueError(f"Adresse MAC invalide : {mac}")
    wl = load_whitelist(path, strict=strict)
    initial_len = len(wl.allowed_new_macs)
    wl.allowed_new_macs = [
        m for m in wl.allowed_new_macs
        if _normalize_mac(m) != normalized
    ]
    if len(wl.allowed_new_macs) == initial_len:
        return False
    save_whitelist(wl, path, _lock_held=True)
    return True
    return True


# ---------------------------------------------------------------------------
# is_whitelisted
# ---------------------------------------------------------------------------

def is_whitelisted(
    change_type: str,
    asset_ip: str,
    detail: str,
    whitelist: Whitelist,
) -> bool:
    """Return True if this change is explicitly authorized in the whitelist.

    Args:
        change_type: "new_host" | "new_port" | "mac_change"
        asset_ip:    IP address of the asset that changed.
        detail:      Detail string from NetworkChange (e.g. "port 8080" or
                     "mac bb:bb:cc:dd:ee:ff").
        whitelist:   Loaded Whitelist object.

    Returns:
        bool: True if the change is authorized, False otherwise.
    """
    if change_type == "new_host":
        return asset_ip in whitelist.allowed_new_hosts

    if change_type == "new_port":
        port = _extract_port(detail)
        if port is None:
            return False
        for entry in whitelist.allowed_port_changes:
            if entry.get("host") == asset_ip and port in entry.get("ports", []):
                return True
        return False

    if change_type == "mac_change":
        new_mac = _extract_new_mac(detail)
        if not new_mac:
            return False
        return new_mac in whitelist.allowed_new_macs

    return False


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _normalize_mac(mac: str) -> str:
    """Normalize a MAC address to lowercase colon-separated format.

    Returns "" if the input is not a valid MAC address.
    """
    if not mac:
        return ""
    cleaned = mac.lower().replace("-", ":").strip()
    if re.match(r"^[0-9a-f]{2}(:[0-9a-f]{2}){5}$", cleaned):
        return cleaned
    return ""


def _normalize_macs(macs: list) -> List[str]:
    """Normalize a list of MAC addresses, dropping invalid ones."""
    return [m for m in (_normalize_mac(mac) for mac in macs) if m]


def _extract_port(detail: str) -> Optional[int]:
    """Extract a port number from a detail string like 'port 8080 opened'."""
    match = re.search(r"\b(\d{1,5})\b", detail)
    if match:
        try:
            return int(match.group(1))
        except ValueError:
            return None
    return None


def _extract_mac(detail: str) -> str:
    """Extract the first MAC address from a detail string."""
    match = re.search(r"([0-9a-fA-F]{2}(?::[0-9a-fA-F]{2}){5})", detail)
    if match:
        return match.group(1).lower()
    return ""


def _extract_new_mac(detail: str) -> str:
    """Extract the NEW (second) MAC address from a mac_change detail string.

    Detail format: "mac changed from <old_mac> to <new_mac>"
    Returns the last MAC address found in the string.
    """
    matches = re.findall(r"([0-9a-fA-F]{2}(?::[0-9a-fA-F]{2}){5})", detail)
    if matches:
        return matches[-1].lower()
    return ""
