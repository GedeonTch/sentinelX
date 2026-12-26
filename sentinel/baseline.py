"""
sentinel/baseline.py — Network baseline learning and retrieval

Role: Capture the normal state of a network and store it in the database.
      Provide functions to query and manage baselines by NetworkIdentity.

NetworkIdentity = (target_network, gateway_ip, gateway_mac)
These three fields together uniquely identify a network environment.
A baseline with gateway_mac="" never matches one with a known MAC.

Rules enforced here:
- ZERO import sqlite3
- ZERO print() — display via core/logger.py
- ZERO risk_score calculation
- Confirmation (y/n) delegated to sentinel_manager — this module never prompts
- --relearn is atomic: learn first, delete old, insert new (transaction-safe)
- Network identity resolution (KNOWN/UNKNOWN classification) happens here,
  read-only, before any Sentinel database, lock, session or owner operation.

Dependencies:
    recon/device_fingerprint.py — discover active hosts
    detect/tcp_scan.py          — discover open ports per host
    core/database.py            — persist baseline entries
"""

from __future__ import annotations

import datetime
import ipaddress
import re
import socket
import subprocess
import json
import uuid
from dataclasses import dataclass, field
from datetime import timezone
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import typer

from core.database import (
    SentinelStorageError,
    normalize_port_states,
    serialize_port_states,
    _open_sentinel_event_connection,  # R3: atomic recovery
    _reuse_or_create_asset,           # R3: atomic recovery
    _sentinel_storage_error,          # R3: atomic recovery
    _sentinel_candidate_read_snapshot,  # NETID-01: side-effect-free candidate inspection
    list_sentinel_network_ids,
    sentinel_baseline_exists as db_baseline_exists,
    sentinel_get_baseline_entries,
    sentinel_network_snapshot,
    sentinel_replace_baseline,
    sentinel_upsert_baseline_entries,
)
from core.logger import display
from core.scan_adapters import context_to_record
from core.scan_context import Completeness, normalize_ports
from sentinel.baseline_evidence import (
    build_baseline_context,
    build_host_observations,
)


# ---------------------------------------------------------------------------
# Network ID — stable identifier derived from NetworkIdentity
# ---------------------------------------------------------------------------

def compute_network_id(identity: "NetworkIdentity") -> str:
    """Derive a stable, filesystem-safe identifier from a NetworkIdentity.

    Uses SHA-256 of "target_network|gateway_ip|gateway_mac" (lowercase).
    Truncated to 12 hex chars — deterministic across restarts.

    Same network = same network_id, always.
    Different gateway MAC = different network_id.

    This primitive remains a pure hash of whatever triplet is given, including
    an empty MAC; it is NOT safe to call on an unresolved identity just to
    open or create storage. Use resolve_network_identity() instead when the
    current observation may be incomplete.

    Args:
        identity: NetworkIdentity triplet.

    Returns:
        str: 12-character lowercase hex string safe for use as a filename.

    Examples:
        NetworkIdentity("192.168.1.0/24", "192.168.1.1", "aa:bb:cc:dd:ee:ff")
        → "a3f9c2b1e047"  (example only — actual value depends on hash)
    """
    import hashlib
    raw = f"{identity.target_network}|{identity.gateway_ip}|{identity.gateway_mac}".lower()
    return hashlib.sha256(raw.encode()).hexdigest()[:12]


# ---------------------------------------------------------------------------
# Module-level wrappers — exposed for test patching
# ---------------------------------------------------------------------------

def _run_nmap_ping(target: str):
    from sentinel.monitor import _run_privileged_discovery
    return _run_privileged_discovery(target)


# Ports scanned for every Sentinel host (baseline and monitor share this scope).
SENTINEL_TCP_PORTS = "1-1024,3389,5432,3306,1433,8080,8443"

# Internal, persisted outcome of the latest baseline learning. Its
# ``deferred_ips`` list is authoritative for hosts that answered discovery but
# never produced a complete TCP observation: they stay known and UNINITIALIZED
# across restarts until their first complete scan (no schema change).
BASELINE_INITIALIZATION_EVENT = "baseline_initialization"


def _run_nmap_tcp(target: str, profile: str, ports: str):
    # Strict mode: a non-zero nmap exit code yields None, never partial output.
    from detect.tcp_scan import _run_nmap_tcp as _real
    return _real(target, profile, ports, strict=True)


def _parse_active_hosts(xml: str):
    from recon.device_fingerprint import _parse_active_hosts as _real
    return _real(xml)


# ---------------------------------------------------------------------------
# NetworkIdentity
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class NetworkIdentity:
    """Unique identity of a network environment.

    Two networks are the same only if all three fields match exactly.
    gateway_mac="" is a valid value (ARP unavailable) — never treated as wildcard.

    Attributes:
        target_network: CIDR string, e.g. "192.168.1.0/24".
        gateway_ip:     IP of the default gateway for this network.
        gateway_mac:    MAC of the gateway (lowercase, colon-separated).
                        "" if ARP could not resolve the gateway.
    """
    target_network: str
    gateway_ip: str
    gateway_mac: str

    def __str__(self) -> str:
        mac_display = self.gateway_mac if self.gateway_mac else "unknown"
        gateway_display = self.gateway_ip if self.gateway_ip else "unknown"
        return f"{self.target_network} via {gateway_display} [{mac_display}]"


# ---------------------------------------------------------------------------
# BaselineEntry
# ---------------------------------------------------------------------------

@dataclass
class BaselineEntry:
    """State of one asset at baseline time.

    Attributes:
        asset_id:   UUID of the asset in the DB.
        ip:         IP address.
        mac:        MAC address of the asset (not the gateway).
        ports:      List of open TCP port numbers.
        last_scan:  ISO 8601 timestamp of when this baseline was captured.
    """
    asset_id: str
    ip: str
    mac: str
    ports: List[int]
    last_scan: str
    # D6/C3: explicit per-port TCP states persisted in baseline.port_states.
    port_states: Dict[str, dict] = field(default_factory=dict)


_PORT_STATE_NAMES = {
    "OPEN": "open",
    "CLOSED": "closed",
    "FILTERED": "filtered",
    "UNCERTAIN": "uncertain",
}


def _normalized_state_name(state) -> str:
    """Map a PortState enum to its persisted C3 normalized name."""
    return _PORT_STATE_NAMES.get(getattr(state, "name", ""), "uncertain")


def port_states_from_observation(observation) -> Dict[str, dict]:
    """Build the persisted C3 port_states from a complete TCP observation.

    Only ports explicitly attributed by the Nmap XML (explicit <port> or
    <extrareasons ports="...">) are stored. States derived from an aggregated
    <extraports> count are never assigned to an individual port number.
    """
    states = getattr(observation, "states", None) or {}
    explicit = getattr(observation, "explicit_ports", None)
    if explicit is None:
        explicit = frozenset(states)
    raw_states = getattr(observation, "raw_states", None) or {}
    result: Dict[str, dict] = {}
    for port in sorted(explicit):
        state = states.get(port)
        if state is None:
            continue
        item = {"state": _normalized_state_name(state)}
        raw = raw_states.get(port)
        if isinstance(raw, str) and raw:
            item["raw"] = raw
        result[str(int(port))] = item
    return normalize_port_states(result)


def port_states_from_entry(entry: "BaselineEntry") -> Dict[int, str]:
    """Return known per-port states of a baseline entry, keyed by int port.

    Legacy records without port_states keep their historical meaning: a port
    listed in ``ports`` is OPEN. No other state is invented.
    """
    states: Dict[int, str] = {}
    for raw_port, item in (getattr(entry, "port_states", None) or {}).items():
        try:
            normalized = normalize_port_states({raw_port: item})
        except ValueError:
            continue
        for port_key, canonical in normalized.items():
            states[int(port_key)] = canonical["state"]
    for port in getattr(entry, "ports", None) or []:
        try:
            port_int = int(port)
        except (TypeError, ValueError):
            continue
        if 1 <= port_int <= 65535:
            states.setdefault(port_int, "open")
    return states


# ---------------------------------------------------------------------------
# Network identity detection
# ---------------------------------------------------------------------------

def detect_network_identity(target_network: str) -> NetworkIdentity:
    """Detect the NetworkIdentity for a target network by reading OS state.

    1. Extract network prefix from CIDR to find gateway IP from routing table.
    2. Read ARP cache for the gateway MAC.

    If gateway IP cannot be determined → gateway_ip = ""
    If gateway MAC cannot be resolved → gateway_mac = ""

    This is a raw observation. It does not by itself establish a usable
    persistent identity: an empty field is a missing observation, not a
    value. Use resolve_network_identity() before any database, lock,
    session or owner creation.

    Args:
        target_network: CIDR string, e.g. "192.168.1.0/24".

    Returns:
        NetworkIdentity: Populated from OS state.
    """
    gateway_ip = _get_gateway_ip(target_network)
    gateway_mac = ""
    if gateway_ip:
        gateway_mac = _get_arp_mac(gateway_ip)
    return NetworkIdentity(
        target_network=target_network,
        gateway_ip=gateway_ip,
        gateway_mac=gateway_mac,
    )


def _get_gateway_ip(target_network: str) -> str:
    """Read the gateway IP of ``target_network`` from the OS routing table.

    1. A route for the target that carries ``via`` gives the gateway directly.
    2. A directly connected route (no ``via``) has no gateway of its own. The
       default route then supplies it only if it uses the same interface (``dev``),
       its address lies inside the target network and it is not the local source
       address (see ``_gateway_for_connected_route``). Otherwise the gateway is unknown.
    3. With no route at all for the target, the default route is used.

    Args:
        target_network: CIDR string.

    Returns:
        str: Gateway IP, or "" if not found (gateway unknown).
    """
    try:
        result = subprocess.run(
            ["ip", "route", "show", target_network],
            capture_output=True, text=True, timeout=10,
        )
        route_lines = [line for line in result.stdout.splitlines() if line.strip()]
        for line in route_lines:
            parts = line.split()
            if "via" in parts:
                via_idx = parts.index("via")
                gateway = parts[via_idx + 1]
                # A route must never identify the local interface as its
                # gateway. The connected-route form (dev ... src ...) has no
                # real gateway and is handled below.
                src = parts[parts.index("src") + 1] if "src" in parts else ""
                if gateway != src:
                    return gateway
                return ""

        # Only directly connected routes for the target: their interface decides
        # which default route, if any, can name the gateway.
        if route_lines:
            return _gateway_for_connected_route(target_network, route_lines)

        # Fallback: default route only when no route exists for the target.
        result2 = subprocess.run(
            ["ip", "route", "show", "default"],
            capture_output=True, text=True, timeout=10,
        )
        for line in result2.stdout.splitlines():
            parts = line.split()
            if "via" in parts:
                via_idx = parts.index("via")
                gateway = parts[via_idx + 1]
                src = parts[parts.index("src") + 1] if "src" in parts else ""
                if gateway != src:
                    return gateway
                return ""
    except Exception:
        pass
    return ""


def _route_field(parts: List[str], key: str) -> str:
    """Return the token following ``key`` in an ``ip route`` line, or ""."""
    if key in parts and parts.index(key) + 1 < len(parts):
        return parts[parts.index(key) + 1]
    return ""


def _gateway_for_connected_route(target_network: str, connected_lines: List[str]) -> str:
    """Gateway for a directly connected target route, or "" (unknown).

    The connected route fixes the interface (``dev``) and the local source address.
    A default route is accepted only if it uses exactly that interface, its gateway
    lies inside the target network and differs from the local source address. If
    several different gateways qualify, the gateway is ambiguous and stays unknown.
    """
    interfaces = set()
    local_sources = set()
    for line in connected_lines:
        parts = line.split()
        dev = _route_field(parts, "dev")
        if not dev:
            return ""
        interfaces.add(dev)
        local_sources.add(_route_field(parts, "src"))
    if len(interfaces) != 1:
        return ""
    interface = interfaces.pop()

    network = ipaddress.ip_network(target_network, strict=False)
    result = subprocess.run(
        ["ip", "route", "show", "default"],
        capture_output=True, text=True, timeout=10,
    )
    candidates = set()
    for line in result.stdout.splitlines():
        parts = line.split()
        if "via" not in parts:
            continue
        if _route_field(parts, "dev") != interface:
            continue
        gateway = _route_field(parts, "via")
        if gateway == _route_field(parts, "src") or gateway in local_sources:
            continue
        try:
            address = ipaddress.ip_address(gateway)
        except ValueError:
            continue
        if address in network:
            candidates.add(gateway)
    if len(candidates) == 1:
        return candidates.pop()
    return ""


_MAC_TOKEN_RE = re.compile(r"^[0-9a-fA-F]{2}(?::[0-9a-fA-F]{2}){5}$")
_NEIGH_UNUSABLE_STATES = frozenset({"FAILED", "INCOMPLETE"})


def _arp_tool_macs(ip: str) -> Optional[List[str]]:
    """MACs listed for ``ip`` by ``arp -n``, or None when the tool is unusable."""
    try:
        result = subprocess.run(
            ["arp", "-n", ip], capture_output=True, text=True, timeout=10,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if result.returncode != 0:
        return None  # the tool ran but failed: unusable, so ip neigh is tried
    macs: List[str] = []
    for line in result.stdout.splitlines():
        tokens = line.split()
        if not tokens or not (tokens[0] == ip or f"({ip})" in tokens[:2]):
            continue
        macs.extend(
            token.lower() for token in tokens[1:]
            if _MAC_TOKEN_RE.match(token) and token.lower() != "ff:ff:ff:ff:ff:ff"
        )
    return macs


def _ip_neigh_macs(ip: str) -> Optional[List[str]]:
    """MACs listed for ``ip`` by ``ip -4 neigh``, or None when the tool is unusable."""
    from recon.passive_recon import _parse_ip_neigh_output
    try:
        result = subprocess.run(
            ["ip", "-4", "neigh", "show", "to", ip],
            capture_output=True, text=True, timeout=10,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if result.returncode != 0:
        return None
    return [
        mac for entry_ip, mac, state in _parse_ip_neigh_output(result.stdout)
        if entry_ip == ip and state not in _NEIGH_UNUSABLE_STATES
    ]


def _get_arp_mac(ip: str) -> str:
    """Return the neighbour-cache MAC of exactly ``ip``, or "" when it is unknown.

    Reads ``arp -n``; ``ip -4 neigh`` is consulted only when the ``arp`` tool is
    missing or unusable. No probe is sent. An empty answer (no usable entry,
    conflicting MACs, no tool) means "MAC unknown": the host is stored without
    a MAC, and that absence is never read as a change.

    Args:
        ip: IP address to look up.

    Returns:
        str: MAC address (lowercase), or "" when it is not reliably known.
    """
    macs = _arp_tool_macs(ip)
    if macs is None:
        macs = _ip_neigh_macs(ip)
    if macs is None:
        display(f"[yellow]No usable ARP tool (arp, ip neigh): MAC of {ip} unknown.[/yellow]")
        return ""
    unique = sorted(set(macs))
    if len(unique) > 1:
        display(f"[yellow]Conflicting ARP entries for {ip}: MAC unknown.[/yellow]")
        return ""
    if not unique:
        display(f"[yellow]No reliable ARP entry for {ip}: MAC unknown.[/yellow]")
        return ""
    return unique[0]


# ---------------------------------------------------------------------------
# Network identity resolution — KNOWN vs UNKNOWN vs CHANGED (SENTINEL-NETID-01)
#
# This layer classifies a freshly observed NetworkIdentity against the
# existing persistent Sentinel databases. It is strictly read-only:
# it never creates, renames, migrates, merges or modifies any database,
# baseline, event, lock, session or owner.
#
# Rules (approved by the owner for this ticket):
#   KNOWN   — the observation carries a complete, reliable triplet AND no
#             reliable evidence of a conflicting existing identity is
#             available. The historical compute_network_id() algorithm is
#             used unchanged, so existing databases keep working exactly
#             as before.
#   UNKNOWN — the observation is incomplete (empty gateway_ip or empty
#             gateway_mac), or an existing database records a different
#             identity for the same target network without reliable proof
#             that the gateway genuinely changed. No persistent identity
#             may be created or reused from it: there is no sufficient
#             evidence to associate it with an existing network, and a
#             CIDR + gateway-IP match alone is not proof (see R3). A single
#             ARP-cache observation showing a different MAC is never a
#             sufficient proof of change on its own (R4).
#   CHANGED — conceptual state reserved for a future gateway-change
#             policy once the owner defines admissible evidence (freshness,
#             provenance, repetition, active verification). With the
#             evidence available today (routing table + ARP cache only),
#             the resolver never emits CHANGED: it stays UNKNOWN.
#
# A CHANGED result may only be produced by a complete observation; an
# empty observation is never promoted to CHANGED (see R4).
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class IdentityResolution:
    """Outcome of resolving a NetworkIdentity observation against existing DBs.

    Attributes:
        status:  "KNOWN", "UNKNOWN" or "CHANGED" (conceptual, not a DB field).
        identity: the observed triplet (never mutated).
        network_id: the historical compute_network_id() value, populated ONLY
                    when status is "KNOWN" (or a future "CHANGED") from a
                    complete observation. Always "" when status is "UNKNOWN":
                    no speculative identifier may be used to create storage.
        reason:  short, safe diagnostic of why the resolution reached this
                 status. Never contains SQLite text, paths or secrets.
        evidence: "first_observation", "existing_exact_match",
                  "incomplete_observation" or "contradicted_observation".
        candidates: number of existing database entries or files that could
                    not be excluded by the available evidence (0 when there
                    is exactly one admissible outcome, including zero known
                    databases at all).
    """
    status: str
    identity: NetworkIdentity
    network_id: str
    reason: str
    evidence: str
    candidates: int

    @property
    def is_usable(self) -> bool:
        """True only when this outcome may drive creation of persistent state."""
        return self.status == "KNOWN"


def _existing_database_triplets(target_network: str) -> Optional[List[Tuple[str, NetworkIdentity]]]:
    """Read-only survey of existing Sentinel databases for one target CIDR.

    Inspects only database files already present on disk, from a private
    temporary copy so that SQLite never opens or touches the user's real
    files or their WAL/SHM sidecars. Databases whose relevant tables are
    missing, corrupt or unreadable are reported as *inaccessible*, never
    silently treated as absent: that would risk mis-attributing an identity.

    The (target_network, gateway_ip, gateway_mac) triplets are taken from
    the baseline table only, because it is the only table that reliably
    stores them. The sentinel_state row, when present, is not used for
    matching: it is written on every startup, even under identities that
    were historically incomplete, so it cannot distinguish two networks
    sharing a CIDR and a gateway IP.

    A candidate database whose filename does not match the historical hash
    of the triplet it records (possible collision or foreign/incoherent
    database) makes the survey inaccessible rather than being trusted.

    Returns:
        List of (network_id, triplet) pairs, or None when at least one
        existing database could not be read coherently and therefore cannot
        be excluded from consideration.
    """
    records: List[Tuple[str, NetworkIdentity]] = []
    for network_id in list_sentinel_network_ids():
        try:
            with _sentinel_candidate_read_snapshot(network_id) as conn:
                rows = conn.execute(
                    """SELECT DISTINCT target_network, gateway_ip, gateway_mac
                       FROM baseline
                       WHERE target_network=?""",
                    (target_network,),
                ).fetchall()
        except Exception:
            # An unreadable candidate database cannot be excluded from
            # consideration; surface it to the resolver as a hard UNKNOWN.
            return None
        for row in rows:
            triplet = NetworkIdentity(
                target_network=row["target_network"],
                gateway_ip=row["gateway_ip"] or "",
                gateway_mac=row["gateway_mac"] or "",
            )
            if compute_network_id(triplet) != network_id:
                # Incoherent candidate: do not consume a database whose
                # filename does not match its recorded identity.
                return None
            records.append((network_id, triplet))
    return records


def resolve_network_identity(
    target_network: str,
    observed: NetworkIdentity,
) -> IdentityResolution:
    """Classify an observed NetworkIdentity before any persistent creation.

    This is the guard required by SENTINEL-NETID-01: a startup whose
    routing table or neighbour cache does not establish a complete,
    reliable gateway identity must not be turned into a new, persistent
    network identifier.

    Classification:

    - KNOWN:
        * a complete, reliable observation (non-empty gateway_ip and
          gateway_mac), AND either:
          - no existing database records a baseline for this target
            network at all (first reliable observation; historical
            identifier computed exactly as before), or
          - an existing database records the exact same complete triplet
            (target network + gateway_ip + gateway_mac): the historical
            network_id is reused.
    - UNKNOWN:
        * the observation is incomplete (empty gateway_ip and/or
          gateway_mac) — absence of information is never proof of a
          gateway change;
        * an existing database records the target network with a
          different triplet (different gateway MAC, or different gateway
          IP) and there is no exact match: a single ARP-cache difference
          is not reliable proof of a real gateway change (R4), and CIDR +
          gateway-IP alone is not sufficient proof of identity (R3);
        * an existing candidate database is unreadable or incoherent, so
          identity cannot be excluded.
    - CHANGED:
        * reserved for a future policy backed by owner-approved evidence
          of a real gateway change (freshness/provenance/repetition or
          active verification). Not emitted today: with routing table +
          ARP cache only, a different MAC stays UNKNOWN.

    No active ARP probe, no network traffic, no arbitrary confirmation
    threshold is introduced. A single conflicting ARP observation is
    already collapsed to an empty MAC by _get_arp_mac(), and an empty
    observation is always UNKNOWN here, never CHANGED.

    Args:
        target_network: CIDR string being resolved.
        observed:       Freshly observed NetworkIdentity.

    Returns:
        IdentityResolution: status plus a safe, actionable diagnostic.
    """
    if observed.target_network != target_network:
        # Defensive: the resolver is always called with the CIDR the
        # observation was collected for; a mismatch is itself a
        # contradiction, never a guessable identity.
        return IdentityResolution(
            status="UNKNOWN",
            identity=observed,
            network_id="",
            reason="Observed identity CIDR does not match the requested target network.",
            evidence="contradicted_observation",
            candidates=0,
        )

    complete = bool(observed.gateway_ip) and bool(observed.gateway_mac)
    if not complete:
        missing = []
        if not observed.gateway_ip:
            missing.append("gateway IP unknown")
        if not observed.gateway_mac:
            missing.append("gateway MAC unknown")
        reason = (
            "Network identity not sufficiently established: "
            + " and ".join(missing)
            + ". No network database, baseline, session or owner will be created."
        )
        return IdentityResolution(
            status="UNKNOWN",
            identity=observed,
            network_id="",
            reason=reason,
            evidence="incomplete_observation",
            candidates=0,
        )

    existing = _existing_database_triplets(target_network)
    if existing is None:
        return IdentityResolution(
            status="UNKNOWN",
            identity=observed,
            network_id="",
            reason=(
                "An existing Sentinel database could not be read reliably; "
                "the current identity cannot be confirmed as the same network."
            ),
            evidence="incomplete_observation",
            candidates=1,
        )

    exact_matches = [
        nid for nid, t in existing
        if t.target_network == target_network
        and t.gateway_ip == observed.gateway_ip
        and t.gateway_mac == observed.gateway_mac
    ]
    conflicting = [
        (nid, t) for nid, t in existing
        if t.target_network == target_network
        and (t.gateway_ip != observed.gateway_ip
             or t.gateway_mac != observed.gateway_mac)
    ]

    if exact_matches:
        # Unambiguous full-triplet match: reuse the historical identifier.
        # Other distinct, already-recorded identities for the same CIDR (or
        # even CIDR+gateway IP) are separate historical networks and do not
        # make this exact observation ambiguous.
        return IdentityResolution(
            status="KNOWN",
            identity=observed,
            network_id=exact_matches[0],
            reason="Existing database matches the fully observed identity exactly.",
            evidence="existing_exact_match",
            candidates=0 if not conflicting else len(conflicting),
        )

    if conflicting:
        # An existing database records this target network with a different
        # gateway MAC or IP, and none matches the current triplet exactly.
        # A single ARP-cache observation is not reliable proof of a real
        # gateway change, and CIDR + gateway-IP alone is not proof of the
        # same network (R3/R4). Stay UNKNOWN: no new identity, no new DB,
        # existing databases untouched.
        return IdentityResolution(
            status="UNKNOWN",
            identity=observed,
            network_id="",
            reason=(
                "Existing Sentinel databases record a different gateway "
                "identity for this target network, and the observed gateway "
                "MAC is not sufficient proof of a real change. No network "
                "database, baseline, session or owner will be created."
            ),
            evidence="contradicted_observation",
            candidates=len(conflicting),
        )

    # No existing database for this target network at all: first reliable
    # observation. The historical identifier is computed exactly as before.
    return IdentityResolution(
        status="KNOWN",
        identity=observed,
        network_id=compute_network_id(observed),
        reason="No existing Sentinel database for this network; first reliable identity.",
        evidence="first_observation",
        candidates=0,
    )


# ---------------------------------------------------------------------------
# baseline_exists wrapper
# ---------------------------------------------------------------------------

def baseline_exists(network_id: str, identity: NetworkIdentity) -> bool:
    """Return True if a baseline exists for this exact NetworkIdentity.

    Args:
        network_id: Stable identifier from compute_network_id().
        identity:   NetworkIdentity to check.

    Returns:
        bool
    """
    return db_baseline_exists(
        network_id,
        identity.target_network,
        identity.gateway_ip,
        identity.gateway_mac,
    )


# ---------------------------------------------------------------------------
# get_baseline
# ---------------------------------------------------------------------------

def get_baseline(
    network_id: str,
    identity: NetworkIdentity,
) -> Dict[str, BaselineEntry]:
    """Return the stored baseline for a NetworkIdentity as a dict keyed by IP.

    Reads from the persistent sentinel DB (not a session DB).

    Args:
        network_id: Stable identifier from compute_network_id().
        identity:   NetworkIdentity to query.

    Returns:
        Dict[str, BaselineEntry]: {ip: BaselineEntry}. Empty if no baseline.
    """
    rows = sentinel_get_baseline_entries(
        network_id,
        identity.target_network,
        identity.gateway_ip,
        identity.gateway_mac,
    )
    result: Dict[str, BaselineEntry] = {}
    for row in rows:
        ip = row.get("ip", "")
        if not ip:
            continue
        result[ip] = BaselineEntry(
            asset_id=row["asset_id"],
            ip=ip,
            mac=row.get("asset_mac") or "",
            ports=row.get("ports", []),
            last_scan=row["last_scan"],
            port_states=dict(row.get("port_states") or {}),
        )
    return result


# ---------------------------------------------------------------------------
# learn_baseline
# ---------------------------------------------------------------------------

def _baseline_initialization_event(
    network_id: str,
    target_network: str,
    deferred_ips: List[str],
    successful_ips: List[str],
    active_ips: List[str],
) -> dict:
    """Build the internal durable record of one baseline learning outcome.

    The event is written in the same transaction as the baseline rows. Its
    ``deferred_ips`` list lets a restart distinguish a host that failed its
    initial scan (known, uninitialized) from a genuinely new host. A later
    learning event supersedes it, including a later complete one (empty list).
    """
    from sentinel.alerting import EventStamp
    from sentinel.notifications import VERSION

    snapshot = sentinel_network_snapshot(network_id)
    stamp = EventStamp.restore(network_id, snapshot["events"])
    timestamp = stamp.next()
    details = {
        # Network scope, like scan_degraded: never a fake host.
        "ip": target_network,
        "detail": "baseline initialization",
        "deferred_ips": sorted(set(deferred_ips)),
        "successful_ips": sorted(set(successful_ips)),
        "active_ips": sorted(set(active_ips)),
        "whitelisted": False,
        # Internal bookkeeping, never a notification nor a quota reservation.
        "notification": {
            "version": VERSION,
            "state": "whitelisted",
            "decided_at": timestamp,
        },
    }
    return {
        "event_id": str(uuid.uuid4()),
        "type": BASELINE_INITIALIZATION_EVENT,
        "timestamp": timestamp,
        "details": details,
        "resolved": True,
    }


def store_recovered_host_baseline(
    network_id: str,
    identity: NetworkIdentity,
    ip: str,
    ports: List[int],
    last_scan: Optional[str] = None,
    initialization_event: Optional[dict] = None,
    port_states: Optional[dict] = None,
) -> None:
    """Persist the first complete baseline of a previously deferred host.

    When ``initialization_event`` is provided, the baseline row and the event
    are written in one transaction (R3: atomic recovery). Without the event
    argument, only the baseline row is written (backward-compatible path).

    Storage errors propagate: a host is never reported as initialized before
    its baseline row (and optional event) are durable.
    """
    if ports is None:
        raise ValueError("a deferred host baseline needs a complete port list")
    states = normalize_port_states(port_states or {})
    scan_time = last_scan or datetime.datetime.now(timezone.utc).isoformat()

    if initialization_event is None:
        entries = [{"ip": ip, "mac": _get_arp_mac(ip),
                    "ports": list(ports), "port_states": states,
                    "last_scan": scan_time}]
        started = datetime.datetime.now(timezone.utc)
        context = build_baseline_context(
            network_id=network_id,
            cycle_id=f"recover:{ip}:{scan_time}",
            module="recover_host_baseline",
            started_at=started,
            finished_at=started,
            completeness=Completeness.COMPLETE,
            scope=normalize_ports(SENTINEL_TCP_PORTS),
        )
        sentinel_upsert_baseline_entries(
            network_id,
            identity.target_network,
            identity.gateway_ip,
            identity.gateway_mac,
            entries,
            scan_time,
            context_record=context_to_record(context),
            observation_rows=build_host_observations(
                context=context, entries=entries, timestamp=started,
            ),
        )
        return

    # R3: atomic path — baseline row + initialization event in one transaction.
    mac = _get_arp_mac(ip)
    subject = "baseline recuperee (hote differe)"
    conn = _open_sentinel_event_connection(network_id, subject)
    try:
        conn.execute("BEGIN IMMEDIATE")
        previous = conn.execute(
            "SELECT b.asset_id FROM baseline b JOIN assets a ON a.id=b.asset_id "
            "WHERE b.target_network=? AND b.gateway_ip=? AND b.gateway_mac=? "
            "AND a.ip=? ORDER BY b.rowid LIMIT 1",
            (identity.target_network, identity.gateway_ip, identity.gateway_mac, ip),
        ).fetchone()
        asset_id = _reuse_or_create_asset(
            conn, ip, previous[0] if previous else None, mac, scan_time,
        )
        conn.execute(
            "DELETE FROM baseline WHERE target_network=? AND gateway_ip=? "
            "AND gateway_mac=? "
            "AND asset_id IN (SELECT id FROM assets WHERE ip=?)",
            (identity.target_network, identity.gateway_ip, identity.gateway_mac, ip),
        )
        conn.execute(
            "INSERT INTO baseline "
            "(id,asset_id,target_network,gateway_ip,gateway_mac,ports,services,port_states,mac,last_scan) "
            "VALUES (?,?,?,?,?,?,?,?,?,?)",
            (str(uuid.uuid4()), asset_id,
             identity.target_network, identity.gateway_ip, identity.gateway_mac,
             json.dumps(list(ports)), "{}", serialize_port_states(states),
             mac, scan_time),
        )
        ev = initialization_event
        conn.execute(
            "INSERT OR IGNORE INTO events "
            "(id,timestamp,type,asset_id,details,resolved) VALUES (?,?,?,?,?,?)",
            (ev["event_id"], ev["timestamp"], ev["type"],
             None, json.dumps(ev["details"]), int(ev.get("resolved", False))),
        )
        from core.database import _append_sentinel_cycle, _create_sentinel_context_tables

        started = datetime.datetime.now(timezone.utc)
        context = build_baseline_context(
            network_id=network_id,
            cycle_id=f"recover:{ip}:{scan_time}",
            module="recover_host_baseline",
            started_at=started,
            finished_at=started,
            completeness=Completeness.COMPLETE,
            scope=normalize_ports(SENTINEL_TCP_PORTS),
        )
        recovered_entries = [{"ip": ip, "ports": list(ports)}]
        _create_sentinel_context_tables(conn.cursor())
        _append_sentinel_cycle(
            conn.cursor(),
            network_id,
            context_to_record(context),
            (identity.target_network, identity.gateway_ip, identity.gateway_mac),
            build_host_observations(
                context=context, entries=recovered_entries, timestamp=started,
            ),
        )
        conn.commit()
    except Exception as exc:
        conn.rollback()
        raise _sentinel_storage_error(exc, subject) from exc
    finally:
        conn.close()


def learn_baseline(
    target_network: str,
    network_id: str,
    identity: NetworkIdentity,
    force_relearn: bool = False,
) -> bool:
    """Discover active hosts and their open ports, store the usable baseline.

    Each host is handled on its own outcome:

    - a complete TCP observation stores (or updates) that host's baseline;
    - a failed or incomplete observation never stores ``[]``. If the host had a
      previous baseline, that entry is retained unchanged. Otherwise the host
      is recorded as deferred (known, uninitialized) in an internal event, so a
      restart cannot mistake it for a genuinely new host;
    - when no host produces a complete observation, the baseline is not
      modified and the function returns False (Sentinel must not start healthy).

    With force_relearn, the old identity baseline is replaced in the same
    transaction as the new rows, but retained entries for failed hosts keep
    their previous ports, MAC and last_scan. A storage failure rolls everything
    back. The internal baseline-initialization event is committed with the
    baseline, so partial initialization is never persisted without its durable
    deferred markers.

    D-11 / T16 (reduced coverage never purges): when force_relearn discovers
    fewer hosts than the previous baseline knows, the hosts that were not seen
    keep their reliable entry (ports, MAC, last_scan) instead of being pruned —
    a confirmed relearn never turns discovery absence into deletion. No
    observation of this cycle is fabricated for a preserved host: its earlier,
    more reliable evidence stays dominant in the append-only store.

    Args:
        target_network: CIDR to scan.
        network_id:     Stable identifier from compute_network_id().
        identity:       NetworkIdentity for this baseline.
        force_relearn:  If True, replace existing baseline for this identity.

    Returns:
        bool: True if at least one host was stored and monitoring may start
              (possibly degraded). False when no usable observation exists.
    """
    from detect.tcp_scan import parse_sentinel_tcp_observation
    from recon.device_fingerprint import DiscoveryFailed, _parse_active_hosts_detailed

    display(f"[cyan]Learning baseline for {identity}...[/cyan]")

    # Step 1 — discover active hosts. A failed or unreadable ping scan is an
    # unknown state, never an empty network.
    try:
        ping_xml = _run_nmap_ping(target_network)
        if not ping_xml:
            display("[yellow]No hosts found during baseline ping scan. Baseline not changed.[/yellow]")
            return False
        host_records = _parse_active_hosts_detailed(
            ping_xml, require_complete=False,
        )
        active_ips = [ip for ip, _mac, _hostname in host_records]
        mac_by_ip = {
            ip: mac.lower() for ip, mac, _hostname in host_records if mac
        }
    except DiscoveryFailed as exc:
        display(f"[yellow]Baseline ping scan failed ({exc}). Baseline not changed.[/yellow]")
        return False
    if not active_ips:
        display("[yellow]No active hosts. Baseline not changed.[/yellow]")
        return False

    display(f"[green]{len(active_ips)} host(s) found.[/green]")
    previous = get_baseline(network_id, identity)

    # Step 2 — per-host outcome. A failed host never blocks usable peers and is
    # never stored as an empty port list.
    now = datetime.datetime.now(timezone.utc).isoformat()
    successful_entries: List[dict] = []
    retained_entries: List[dict] = []
    deferred_ips: List[str] = []
    for ip in active_ips:
        observation = parse_sentinel_tcp_observation(
            _run_nmap_tcp(ip, "normal", SENTINEL_TCP_PORTS), ip, SENTINEL_TCP_PORTS,
        )
        if observation is not None:
            ports = observation.ports
            successful_entries.append({
                "ip": ip,
                "mac": mac_by_ip.get(ip) or _get_arp_mac(ip),
                "ports": ports,
                "port_states": port_states_from_observation(observation),
                "last_scan": now,
            })
            display(f"  [dim]{ip:15} — {len(ports)} port(s)[/dim]")
            continue

        old = previous.get(ip)
        if old is not None:
            retained_entries.append({
                "ip": ip,
                "mac": old.mac,
                "ports": list(old.ports or []),
                "port_states": dict(old.port_states or {}),
                "last_scan": old.last_scan,
            })
            display(
                f"  [yellow]{ip:15} — port state unknown; previous baseline retained "
                f"({len(old.ports or [])} port(s)).[/yellow]"
            )
        else:
            deferred_ips.append(ip)
            display(
                f"  [yellow]{ip:15} — port state unknown; baseline initialization "
                "deferred (host stays UNKNOWN).[/yellow]"
            )

    if not successful_entries:
        display(
            "[red]No host produced a complete TCP observation. "
            "Baseline not changed; Sentinel will not start as healthy.[/red]"
        )
        return False

    # Step 2.5 — D-11 / T16: a confirmed relearn never turns discovery absence
    # into deletion. Hosts of the previous baseline that this cycle did not
    # discover keep their reliable entry instead of being purged.
    seen_ips = (
        {entry["ip"] for entry in successful_entries}
        | {entry["ip"] for entry in retained_entries}
    )
    preserved_entries: List[dict] = []
    if force_relearn:
        for ip in sorted(previous):
            if ip in seen_ips:
                continue
            old = previous[ip]
            preserved_entries.append({
                "ip": ip,
                "mac": old.mac,
                "ports": list(old.ports or []),
                "port_states": dict(old.port_states or {}),
                "last_scan": old.last_scan,
            })
        if preserved_entries:
            display(
                f"[yellow]{len(preserved_entries)} host(s) of the previous baseline were "
                "not seen in this reduced discovery and are preserved (no purge on "
                "reduced coverage).[/yellow]"
            )

    # Step 3 — one transaction for the baseline rows and the durable
    # initialization outcome. The event is required even on full success: an
    # empty deferred list supersedes an older partial outcome after relearn.
    entries = successful_entries + retained_entries + preserved_entries
    # Only hosts this cycle actually observed or attempted carry evidence of
    # this cycle; a preserved host keeps its earlier, more reliable observations.
    observed_entries = successful_entries + retained_entries
    try:
        internal_event = _baseline_initialization_event(
            network_id,
            identity.target_network,
            deferred_ips=deferred_ips,
            successful_ips=[entry["ip"] for entry in successful_entries],
            active_ips=active_ips,
        )
    except Exception as exc:
        display(
            f"[red]Durable baseline-initialization state could not be prepared "
            f"({type(exc).__name__}). Baseline not changed.[/red]"
        )
        return False

    learned_completeness = (
        Completeness.COMPLETE
        if not deferred_ips and not retained_entries and not preserved_entries
        else Completeness.INCOMPLETE
    )
    learned_at = datetime.datetime.fromisoformat(now)
    context = build_baseline_context(
        network_id=network_id,
        cycle_id=f"learn:{now}",
        module="relearn_baseline" if force_relearn else "learn_baseline",
        started_at=learned_at,
        finished_at=learned_at,
        completeness=learned_completeness,
        scope=normalize_ports(SENTINEL_TCP_PORTS),
        degradation_reasons=(
            ("HOST_RETAINED",) if retained_entries else ()
        )
        + (("HOST_DEFERRED",) if deferred_ips else ())
        + (("HOST_UNOBSERVED",) if preserved_entries else ()),
    )
    try:
        replaced = sentinel_replace_baseline(
            network_id,
            identity.target_network,
            identity.gateway_ip,
            identity.gateway_mac,
            entries,
            now,
            replace=force_relearn,
            internal_events=[internal_event],
            context_record=context_to_record(context),
            observation_rows=build_host_observations(
                context=context, entries=observed_entries, timestamp=learned_at,
            ),
        )
    except SentinelStorageError as exc:
        display(f"[red]{exc}[/red]")
        return False

    if force_relearn and replaced:
        display(f"[dim]Replaced {replaced} old baseline entry(ies).[/dim]")
    if deferred_ips:
        display(
            f"[yellow]Partial baseline stored — {len(successful_entries)} host(s) usable, "
            f"{len(deferred_ips)} host(s) deferred. Sentinel starts degraded until they "
            "provide a complete scan.[/yellow]"
        )
    display(
        f"[green]Baseline stored — {len(successful_entries)} updated host(s), "
        f"{len(retained_entries)} retained, {len(preserved_entries)} preserved, "
        f"{len(deferred_ips)} deferred, identity: {identity}[/green]"
    )
    return True
