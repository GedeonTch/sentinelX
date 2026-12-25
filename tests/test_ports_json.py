"""
tests/test_ports_json.py — Validation tests for knowledge/ports.json (ticket #014).

Covers:
- File loads as valid JSON and validates with validate_ports()
- Required schema fields per entry (legacy format and multi-protocol entries)
- Ports between 1 and 65535, valid protocols
- No duplicate or conflicting (port, protocol) bindings
- Well-known ports present
- 512 / 513 / 514: distinct TCP and UDP services
- No CVE / explanation fields mixed into this identification table
- Lookup: TCP, UDP, both protocols, differing TCP vs UDP services,
  ambiguous without protocol, unknown port, legacy format, new format
"""

import json
from pathlib import Path

from knowledge.ports_lookup import (
    PortLookupResult,
    build_index,
    load_ports,
    lookup_port,
    validate_ports,
)

PORTS_PATH = Path(__file__).resolve().parent.parent / "knowledge" / "ports.json"
REQUIRED_FIELDS = {"protocol", "service", "common_products", "description"}
ALLOWED_PROTOCOLS = {"tcp", "udp", "both"}
FORBIDDEN_FIELDS = {"cve_refs", "cvss_score", "what", "attack", "defense", "severity"}


def _load_ports() -> dict:
    with open(PORTS_PATH, encoding="utf-8") as f:
        return json.load(f)


def _normalize_entries(port_entry: dict) -> list[dict]:
    """Returns the list of protocol entries behind one port key.

    Legacy format: {"protocol": ..., "service": ..., ...}  ->  one entry.
    New format:    {"entries": [{...}, {...}]}              ->  the entries.
    """
    if "entries" in port_entry:
        return port_entry["entries"]
    return [port_entry]


def _check_entry_fields(port: str | int, entry: dict) -> None:
    missing = REQUIRED_FIELDS - set(entry.keys())
    assert not missing, f"port {port} missing fields: {sorted(missing)}"
    assert entry["protocol"] in ALLOWED_PROTOCOLS, f"port {port}: bad protocol {entry['protocol']!r}"
    assert isinstance(entry["service"], str) and entry["service"], f"port {port}: empty service"
    assert isinstance(entry["common_products"], list), f"port {port}: common_products must be a list"
    assert all(isinstance(p, str) for p in entry["common_products"]), f"port {port}: bad common_products"
    assert isinstance(entry["description"], str) and entry["description"], f"port {port}: empty description"
    overlap = FORBIDDEN_FIELDS & set(entry.keys())
    assert not overlap, f"port {port} must not contain {overlap}"


class TestPortsJsonLoads:
    def test_file_exists(self):
        assert PORTS_PATH.is_file()

    def test_valid_json_with_ports_key(self):
        data = _load_ports()
        assert "ports" in data
        assert isinstance(data["ports"], dict)
        assert len(data["ports"]) >= 10

    def test_all_entries_validate(self):
        data = _load_ports()
        errors = validate_ports(data["ports"])
        assert not errors, f"ports.json invalide: {errors}"


class TestPortsJsonSchema:
    def test_each_entry_has_required_fields(self):
        ports = _load_ports()["ports"]
        for port, entry in ports.items():
            assert port.isdigit(), f"port key must be numeric string, got {port!r}"
            number = int(port)
            assert 1 <= number <= 65535, f"port {port} out of range"
            if "entries" in entry:
                assert isinstance(entry["entries"], list) and entry["entries"], (
                    f"port {port}: 'entries' must be a non-empty list"
                )
            for sub in _normalize_entries(entry):
                _check_entry_fields(port, sub)

    def test_well_known_ports_present(self):
        ports = _load_ports()["ports"]
        for expected in ("22", "80", "443", "445", "161", "3389", "21", "23", "512", "513", "514"):
            assert expected in ports, f"missing well-known port {expected}"

    def test_ssh_and_smb_names_align_with_cve_db_style(self):
        ports = _load_ports()["ports"]
        assert ports["22"]["service"] == "ssh"
        assert ports["445"]["service"] == "microsoft-ds"
        assert ports["161"]["protocol"] == "udp"

    def test_identification_only_no_cve_fields(self):
        """ports.json must not mix CVE / explanation concerns (#014 vs #010/#015)."""
        ports = _load_ports()["ports"]
        for port, entry in ports.items():
            for sub in _normalize_entries(entry):
                overlap = FORBIDDEN_FIELDS & set(sub.keys())
                assert not overlap, f"port {port} must not contain {overlap}"

    def test_no_duplicate_or_conflicting_port_protocol_bindings(self):
        ports = _load_ports()["ports"]
        index = build_index(ports)
        for port, entries in index.items():
            protocols = [e["protocol"] for e in entries]
            assert len(protocols) == len(set(protocols)), (
                f"port {port}: duplicate protocol bindings {protocols}"
            )

    def test_512_513_514_tcp_and_udp_services(self):
        ports = _load_ports()["ports"]
        assert ports["512"]["entries"][0]["protocol"] == "tcp"
        assert ports["512"]["entries"][0]["service"] == "exec"
        assert ports["512"]["entries"][1]["protocol"] == "udp"
        assert ports["512"]["entries"][1]["service"] == "biff"

        assert ports["513"]["entries"][0]["protocol"] == "tcp"
        assert ports["513"]["entries"][0]["service"] == "login"
        assert ports["513"]["entries"][1]["protocol"] == "udp"
        assert ports["513"]["entries"][1]["service"] == "who"

        assert ports["514"]["entries"][0]["protocol"] == "tcp"
        assert ports["514"]["entries"][0]["service"] == "shell"
        assert ports["514"]["entries"][1]["protocol"] == "udp"
        assert ports["514"]["entries"][1]["service"] == "syslog"


class TestPortLookup:
    def _single(self, result: PortLookupResult) -> dict:
        assert result.found is True
        assert result.ambiguous is False
        assert len(result.matches) == 1
        m = result.matches[0]
        return {"protocol": m.protocol, "service": m.service}

    def test_lookup_tcp(self):
        result = lookup_port(22, "tcp")
        assert self._single(result) == {"protocol": "tcp", "service": "ssh"}

    def test_lookup_udp(self):
        result = lookup_port(161, "udp")
        assert self._single(result) == {"protocol": "udp", "service": "snmp"}

    def test_lookup_both_protocols(self):
        result_tcp = lookup_port(53, "tcp")
        result_udp = lookup_port(53, "udp")
        assert self._single(result_tcp) == {"protocol": "tcp", "service": "domain"}
        assert self._single(result_udp) == {"protocol": "udp", "service": "domain"}

    def test_lookup_different_services_tcp_vs_udp(self):
        tcp = lookup_port(512, "tcp")
        udp = lookup_port(512, "udp")
        assert self._single(tcp) == {"protocol": "tcp", "service": "exec"}
        assert self._single(udp) == {"protocol": "udp", "service": "biff"}

    def test_lookup_ambiguous_without_protocol(self):
        result = lookup_port(512)
        assert result.found is True
        assert result.ambiguous is True
        services = {m.service for m in result.matches}
        assert services == {"exec", "biff"}
        protocols = {m.protocol for m in result.matches}
        assert protocols == {"tcp", "udp"}

    def test_lookup_unknown_port(self):
        result = lookup_port(99999)
        assert result.found is False
        assert result.ambiguous is False
        assert result.matches == ()

    def test_lookup_port_exists_but_not_for_requested_protocol(self):
        # 161 is udp only: a tcp request finds the port but no service for tcp.
        result = lookup_port(161, "tcp")
        assert result.found is True
        assert result.ambiguous is False
        assert result.matches == ()

    def test_lookup_never_returns_tcp_for_udp_call(self):
        result = lookup_port(514, "udp")
        assert self._single(result) == {"protocol": "udp", "service": "syslog"}
        assert all(m.protocol != "tcp" for m in result.matches)

    def test_lookup_legacy_format_entry(self):
        result = lookup_port(443, "tcp")
        assert self._single(result) == {"protocol": "tcp", "service": "https"}

    def test_lookup_new_format_entry(self):
        result = lookup_port(512, "tcp")
        assert self._single(result) == {"protocol": "tcp", "service": "exec"}

    def test_lookup_result_is_candidate_only(self):
        """Une correspondance statique ne porte ni severite ni CVE: c'est un indice,
        pas une identification certaine. Le resultat Nmap ou le banner reste prioritaire."""
        result = lookup_port(3389, "tcp")
        assert self._single(result) == {"protocol": "tcp", "service": "ms-wbt-server"}
        for m in result.matches:
            assert not hasattr(m, "severity")
            assert not hasattr(m, "cve_refs")
