"""
knowledge/ports_lookup.py — Lookup port + protocole -> service pour SentinelX.

Table d'identification statique (knowledge/ports.json) : « ce port ouvert,
sur ce protocole, c'est probablement quel service ? ». Rien de plus.

Regles d'identification (ticket SCO-03):
- Pas de scoring, pas de CVE, pas de règle de vulnérabilité ici.
- Une correspondance est un indice, jamais une preuve qu'un service est actif.
- Un résultat Nmap précis ou un banner fiable conserve la priorité sur cette
  correspondance statique.
- Jamais le service TCP n'est retourné silencieusement pour un appel UDP.
- Quand le protocole est inconnu et qu'un porte plusieurs services selon le
  protocole (ex. 512: tcp=exec, udp=biff), le résultat est marque ambigu.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

PORTS_PATH = Path(__file__).resolve().parent / "ports.json"

VALID_PROTOCOLS = ("tcp", "udp", "both")
REQUIRED_FIELDS = {"protocol", "service", "common_products", "description"}
FORBIDDEN_FIELDS = {"cve_refs", "cvss_score", "what", "attack", "defense", "severity"}


class PortsJsonError(ValueError):
    """knowledge/ports.json est invalide."""


@dataclass(frozen=True)
class PortServiceMatch:
    """Une correspondance port + protocole -> service (candidat uniquement)."""

    port: int
    protocol: str  # "tcp" ou "udp" (jamais "both" apres normalisation)
    service: str
    common_products: tuple[str, ...]
    description: str


@dataclass(frozen=True)
class PortLookupResult:
    port: int
    protocol: str | None  # protocole demande, None si non precise
    found: bool  # le port existe dans la knowledge base
    ambiguous: bool  # plusieurs services possibles sans protocole precise
    matches: tuple[PortServiceMatch, ...]


def load_ports(path: Path = PORTS_PATH) -> dict[str, Any]:
    """Charge le dictionnaire brut de knowledge/ports.json."""
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    ports = data.get("ports")
    if not isinstance(ports, dict):
        raise PortsJsonError("ports.json must contain a 'ports' object")
    return ports


def _flatten_entry(port: int, entry: dict[str, Any]) -> list[dict[str, Any]]:
    """Lit une entree au format legacy ou au format multi-protocoles.

    Legacy: {"protocol": ..., "service": ..., "common_products": [...], "description": "..."}
    Nouveau: {"entries": [{...legacy...}, {...legacy...}]}
    Les deux sont retournes comme une liste d'entries simples.
    """
    if not isinstance(entry, dict):
        raise PortsJsonError(f"port {port}: entry must be an object")
    if "entries" in entry:
        entries = entry["entries"]
        if not isinstance(entries, list) or len(entries) == 0:
            raise PortsJsonError(f"port {port}: 'entries' must be a non-empty list")
        flattened = []
        for item in entries:
            if not isinstance(item, dict):
                raise PortsJsonError(
                    f"port {port}: each element of 'entries' must be an object, "
                    f"got {type(item).__name__}"
                )
            flattened.append(dict(item))
        return flattened
    return [dict(entry)]


def _validate_entry(port: int, entry: dict[str, Any]) -> None:
    missing = REQUIRED_FIELDS - set(entry.keys())
    if missing:
        raise PortsJsonError(f"port {port}: missing fields {sorted(missing)}")
    if entry["protocol"] not in VALID_PROTOCOLS:
        raise PortsJsonError(f"port {port}: invalid protocol {entry['protocol']!r}")
    if not isinstance(entry["service"], str) or not entry["service"]:
        raise PortsJsonError(f"port {port}: service must be a non-empty string")
    products = entry["common_products"]
    if not isinstance(products, list) or not all(isinstance(p, str) for p in products):
        raise PortsJsonError(f"port {port}: common_products must be a list of strings")
    if not isinstance(entry["description"], str) or not entry["description"]:
        raise PortsJsonError(f"port {port}: description must be a non-empty string")
    overlap = FORBIDDEN_FIELDS & set(entry.keys())
    if overlap:
        raise PortsJsonError(f"port {port} must not contain {sorted(overlap)}")


def build_index(ports: dict[str, Any]) -> dict[int, list[dict[str, Any]]]:
    """Valide et indexe les entrees par numero de port.

    Retourne {port: [entry, ...]} avec des entries simples (protocole explicite
    tcp, udp ou both). Le format legacy et le format nouveaux entries sont
    lus de maniere identique.
    """
    if not isinstance(ports, dict):
        raise PortsJsonError(f"ports must be an object, got {type(ports).__name__}")

    index: dict[int, list[dict[str, Any]]] = {}
    seen: set[tuple[int, str]] = set()

    for raw_port, raw_entry in ports.items():
        if not isinstance(raw_port, str) or not raw_port.isdigit():
            raise PortsJsonError(f"port key must be a numeric string, got {raw_port!r}")
        port = int(raw_port)
        if port < 1 or port > 65535:
            raise PortsJsonError(f"port {port} out of range (1-65535)")

        for entry in _flatten_entry(port, raw_entry):
            _validate_entry(port, entry)
            protocol = entry["protocol"]
            if protocol == "both":
                for sub_protocol in ("tcp", "udp"):
                    key = (port, sub_protocol)
                    if key in seen:
                        raise PortsJsonError(
                            f"port {port}: duplicate protocol binding {sub_protocol}"
                        )
                    seen.add(key)
                    index.setdefault(port, []).append(
                        {**entry, "protocol": sub_protocol}
                    )
            else:
                key = (port, protocol)
                if key in seen:
                    raise PortsJsonError(
                        f"port {port}: duplicate protocol binding {protocol}"
                    )
                seen.add(key)
                index.setdefault(port, []).append(entry)

    return index


def validate_ports(ports: dict[str, Any]) -> list[str]:
    """Valide exhaustivement les entrees et retourne la liste des erreurs (vide si OK).

    Sert aux tests : un appel ne s'arrete pas a la premiere erreur.
    """
    errors: list[str] = []
    if not isinstance(ports, dict):
        return [f"ports must be an object, got {type(ports).__name__}"]
    seen: set[tuple[int, str]] = set()
    for raw_port, raw_entry in ports.items():
        if not isinstance(raw_port, str) or not raw_port.isdigit():
            errors.append(f"port key must be a numeric string, got {raw_port!r}")
            continue
        port = int(raw_port)
        if port < 1 or port > 65535:
            errors.append(f"port {port} out of range (1-65535)")
            continue
        try:
            entries = _flatten_entry(port, raw_entry)
        except PortsJsonError as exc:
            errors.append(str(exc))
            continue
        for entry in entries:
            try:
                _validate_entry(port, entry)
            except PortsJsonError as exc:
                errors.append(str(exc))
                continue
            protocol = entry["protocol"]
            keys = ("tcp", "udp") if protocol == "both" else (protocol,)
            for sub in keys:
                key = (port, sub)
                if key in seen:
                    errors.append(f"port {port}: duplicate protocol binding {sub}")
                seen.add(key)
    return errors


def lookup_port(
    port: int,
    protocol: str | None = None,
    index: dict[int, list[dict[str, Any]]] | None = None,
) -> PortLookupResult:
    """Cherche la correspondance service pour un (port, protocole).

    Args:
        port: Numero de port (1-65535).
        protocol: "tcp", "udp" ou None. Quand None et que le porte plusieurs
            services selon le protocole, le resultat est marque ambiguous.
        index: Index optionnel (construit par build_index) pour les appels
            repetes.

    Retour:
        PortLookupResult:
        - found=False: le port est absent de la knowledge base.
        - found=True, matches=[]: le port existe mais sans entree pour ce protocole.
        - found=True, len(matches)==1, ambiguous=False: correspondance unique.
        - found=True, ambiguous=True: plusieurs services possibles (protocole
          inconnu sur un port multi-protocoles).

    Leve:
        TypeError: si port n'est pas un entier strict (bool exclu) ou si
          protocol n'est ni None ni une chaine.
        ValueError: si port est hors de la plage 1-65535 ou si protocol est
          une chaine non supportee ("sctp", "", "BOTH", "both", ...).
    """
    # Contrat d'entree: port entier strict (bool exclu), dans 1-65535.
    if isinstance(port, bool) or not isinstance(port, int):
        raise TypeError(
            f"port must be a strict int (bool excluded), got {type(port).__name__}"
        )
    if port < 1 or port > 65535:
        raise ValueError(f"port {port} out of range (1-65535)")

    # Contrat d'entree: protocol None, "tcp" ou "udp" uniquement.
    if protocol is not None:
        if not isinstance(protocol, str):
            raise TypeError(
                f"protocol must be 'tcp', 'udp' or None, "
                f"got {type(protocol).__name__}"
            )
        if protocol not in ("tcp", "udp"):
            raise ValueError(f"unsupported protocol {protocol!r}")

    if index is None:
        index = build_index(load_ports())

    entries = index.get(port, [])
    matches: list[PortServiceMatch] = []
    for entry in entries:
        protos = ("tcp", "udp") if entry["protocol"] == "both" else (entry["protocol"],)
        for proto in protos:
            if protocol is None or proto == protocol:
                matches.append(
                    PortServiceMatch(
                        port=port,
                        protocol=proto,
                        service=entry["service"],
                        common_products=tuple(entry.get("common_products", [])),
                        description=entry["description"],
                    )
                )

    found = port in index
    ambiguous = False
    if protocol is None and len(matches) > 1:
        # L'ambiguïté porte sur plusieurs services *distincts*, pas simplement
        # sur plusieurs correspondances protocole/service (ex. 53 tcp=domain,
        # udp=domain n'est pas ambigu: un seul service).
        services = {m.service for m in matches}
        ambiguous = len(services) > 1

    return PortLookupResult(
        port=port,
        protocol=protocol,
        found=found,
        ambiguous=ambiguous,
        matches=tuple(matches),
    )
