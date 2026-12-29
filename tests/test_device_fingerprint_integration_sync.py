"""Integration guard for the merged recon.device_fingerprint XML parsers.

Both the local sentinel-monitor work and origin/a4-arena introduced
``_host_address_details`` and ``_parse_active_hosts_detailed``. This test
ensures the merged module defines each helper once and keeps both the strict
Sentinel Monitor parsing mode and the discovery XML extraction mode.
"""
import ast
import pathlib

import pytest

from recon.device_fingerprint import (
    DiscoveryFailed,
    _parse_active_hosts,
    _parse_active_hosts_detailed,
)

SOURCE = pathlib.Path(__file__).resolve().parents[1] / "recon" / "device_fingerprint.py"


def test_parser_helpers_have_single_definition():
    tree = ast.parse(SOURCE.read_text(encoding="utf-8"))
    names = [
        node.name
        for node in tree.body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
    ]
    for expected in ("_host_address_details", "_parse_active_hosts_detailed"):
        assert names.count(expected) == 1, expected


def test_discovery_xml_without_runstats_is_supported():
    xml = (
        '<nmaprun args="nmap -sn -PR -n -oX - 192.168.1.0/24">'
        '<host><status state="up" reason="arp-response"/>'
        '<address addr="192.168.1.10" addrtype="ipv4"/>'
        '<address addr="aa:bb:cc:dd:ee:ff" addrtype="mac"/>'
        '<hostnames><hostname name="lab-host.local" type="PTR"/></hostnames>'
        '</host></nmaprun>'
    )
    assert _parse_active_hosts_detailed(xml) == [
        ("192.168.1.10", "aa:bb:cc:dd:ee:ff", "lab-host.local")
    ]
    assert _parse_active_hosts(xml) == ["192.168.1.10"]


def test_incomplete_discovery_xml_still_rejected_for_monitor():
    xml = (
        '<nmaprun><host><status state="up"/></host>'
        '<runstats><finished exit="success"/></runstats></nmaprun>'
    )
    with pytest.raises(DiscoveryFailed):
        _parse_active_hosts_detailed(xml, require_complete=True)


def test_baseline_non_strict_mode_skips_host_without_ipv4():
    xml = (
        '<nmaprun>'
        '<host><status state="up"/></host>'
        '<host><status state="up"/>'
        '<address addr="192.168.1.20" addrtype="ipv4"/></host>'
        '</nmaprun>'
    )
    assert _parse_active_hosts_detailed(xml, require_complete=False) == [
        ("192.168.1.20", "", "")
    ]
