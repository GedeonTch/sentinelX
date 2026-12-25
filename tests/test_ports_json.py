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
    PortsJsonError,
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
        # 59999 est un port valide (1-65535) mais inconnu de la knowledge base.
        result = lookup_port(59999)
        assert result.found is False
        assert result.ambiguous is False
        assert result.matches == ()

    def test_lookup_out_of_range_port_is_rejected(self):
        # Ports hors plage 1-65535: ValueError, pas une absence silencieuse.
        for port in (0, 65536, -1):
            try:
                lookup_port(port)
            except ValueError:
                continue
            raise AssertionError(f"port {port} should raise ValueError")

    def test_lookup_invalid_port_type_is_rejected(self):
        # port doit etre un entier strict (bool exclu): TypeError.
        for port in (True, False, "22", 3.5, None, [22]):
            try:
                lookup_port(port)
            except TypeError:
                continue
            raise AssertionError(f"port {port!r} should raise TypeError")

    def test_lookup_invalid_protocol_is_rejected(self):
        # protocol doit etre None, "tcp" ou "udp": ValueError (chaine) /
        # TypeError (mauvais type).
        for proto in ("sctp", "", "BOTH", "both"):
            try:
                lookup_port(22, proto)
            except ValueError:
                continue
            raise AssertionError(f"protocol {proto!r} should raise ValueError")
        for proto in (123, None, b"tcp"):
            if proto is None:
                continue  # None est autorise
            try:
                lookup_port(22, proto)
            except TypeError:
                continue
            raise AssertionError(f"protocol {proto!r} should raise TypeError")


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


HISTORICAL_PORTS = [
    "21", "22", "23", "25", "53", "80", "110", "111", "135", "139",
    "143", "161", "389", "443", "445", "993", "995", "1433", "1521",
    "3306", "3389", "5432", "5900", "6379", "8080", "8443", "8888",
    "9200", "27017",
]


class TestHistoricalPreservation:
    """R-01: les 29 entrees historiques sont preservees a l'identique."""

    def test_all_29_historical_keys_preserved(self):
        ports = _load_ports()["ports"]
        for key in HISTORICAL_PORTS:
            assert key in ports, f"historical port {key} missing"

    def test_exactly_72_entries_after_restoration(self):
        # 29 historiques + 43 nouvelles = 72, zero suppression historique.
        assert len(_load_ports()["ports"]) == 72

    def test_993_imaps_preserved_exactly(self):
        ports = _load_ports()["ports"]
        entry = ports["993"]
        assert entry == {
            "protocol": "tcp",
            "service": "imaps",
            "common_products": ["Dovecot"],
            "description": "IMAP over TLS",
        }

    def test_995_pop3s_preserved_exactly(self):
        ports = _load_ports()["ports"]
        entry = ports["995"]
        assert entry == {
            "protocol": "tcp",
            "service": "pop3s",
            "common_products": ["Dovecot"],
            "description": "POP3 over TLS",
        }

    def test_5432_postgresql_preserved_exactly(self):
        ports = _load_ports()["ports"]
        entry = ports["5432"]
        assert entry == {
            "protocol": "tcp",
            "service": "postgresql",
            "common_products": ["PostgreSQL"],
            "description": "PostgreSQL database",
        }


class TestAmbiguityDetection:
    """R-02: l'ambiguïté porte sur plusieurs services distincts."""

    def test_same_service_on_tcp_and_udp_is_not_ambiguous(self):
        # 53: tcp=domain, udp=domain -> un seul service distinct -> pas ambigu.
        result = lookup_port(53)
        assert result.found is True
        assert result.ambiguous is False
        assert {m.service for m in result.matches} == {"domain"}
        assert {m.protocol for m in result.matches} == {"tcp", "udp"}

    def test_distinct_services_are_ambiguous(self):
        for port, expected in (
            (512, {"exec", "biff"}),
            (513, {"login", "who"}),
            (514, {"shell", "syslog"}),
        ):
            result = lookup_port(port)
            assert result.found is True
            assert result.ambiguous is True, f"port {port} should be ambiguous"
            assert {m.service for m in result.matches} == expected, f"port {port}"

    def test_explicit_protocol_never_ambiguous(self):
        result = lookup_port(512, "tcp")
        assert result.ambiguous is False
        assert result.matches[0].service == "exec"
        result = lookup_port(512, "udp")
        assert result.ambiguous is False
        assert result.matches[0].service == "biff"


class TestMalformedEntriesAndValidation:
    """R-04: validation securisee des structures JSON malformées."""

    def test_entries_not_a_list_of_objects_is_rejected(self):
        bad = {"ports": {"22": ["not-an-object"]}}
        errors = validate_ports(bad["ports"])
        assert errors, "entries: [str] should produce an error"

    def test_entries_containing_non_dict_is_rejected(self):
        bad = {"ports": {"22": [5]}}
        errors = validate_ports(bad["ports"])
        assert errors, "entries: [5] should produce an error"

    def test_build_index_rejects_entries_containing_non_dict(self):
        bad = {"ports": {"22": [5]}}
        try:
            build_index(bad["ports"])
        except PortsJsonError:
            pass
        else:
            raise AssertionError("build_index should raise PortsJsonError for entries: [5]")

    def test_missing_required_field_is_rejected(self):
        bad = {"ports": {"22": {"protocol": "tcp", "service": "ssh"}}}
        errors = validate_ports(bad["ports"])
        assert any("missing fields" in e for e in errors)

    def test_duplicate_port_protocol_binding_is_rejected(self):
        bad = {
            "ports": {
                "22": {
                    "entries": [
                        {"protocol": "tcp", "service": "ssh", "common_products": [], "description": "a"},
                        {"protocol": "tcp", "service": "ssh", "common_products": [], "description": "b"},
                    ]
                }
            }
        }
        errors = validate_ports(bad["ports"])
        assert any("duplicate" in e for e in errors)

    def test_invalid_protocol_in_entry_is_rejected(self):
        bad = {"ports": {"22": {"protocol": "sctp", "service": "x", "common_products": [], "description": "d"}}}
        errors = validate_ports(bad["ports"])
        assert any("invalid protocol" in e for e in errors)

    def test_port_out_of_range_is_rejected(self):
        bad = {"ports": {"70000": {"protocol": "tcp", "service": "x", "common_products": [], "description": "d"}}}
        errors = validate_ports(bad["ports"])
        assert any("out of range" in e for e in errors)

    def test_legacy_and_entries_formats_coexist(self):
        # Legacy (443) et entries (512) sont lus de maniere identique.
        assert lookup_port(443, "tcp").matches[0].service == "https"
        assert lookup_port(512, "tcp").matches[0].service == "exec"
        assert lookup_port(512, "udp").matches[0].service == "biff"
