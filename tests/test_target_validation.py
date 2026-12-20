"""
tests/test_target_validation.py — SCAN-01 D-12 / G08 target grammar

Permanent negative tests replace the lost heredoc harness:
- a target beginning with "-" never reaches an argv list;
- the CLI refuses it before discovery, consent or session creation;
- the three scanner entry points validate independently.
"""

import pytest
from unittest.mock import patch

from core.target_validation import TargetValidationError, validate_target


ACCEPTED = [
    ("192.168.1.10", "192.168.1.10"),
    ("192.168.1.0/24", "192.168.1.0/24"),
    ("2001:db8::1", "2001:db8::1"),
    ("2001:db8::/64", "2001:db8::/64"),
    ("192.168.1.10-20", "192.168.1.10-20"),
    ("192.168.1.10-192.168.1.20", "192.168.1.10-192.168.1.20"),
    ("example.com", "example.com"),
    ("host-01.lab.example", "host-01.lab.example"),
    ("localhost", "localhost"),
    ("0.example", "0.example"),
]

REJECTED = [
    ("-sV", "option-like"),
    ("--script=http-shellshock", "nmap option"),
    ("", "empty"),
    ("   ", "blank"),
    (" 192.168.1.1", "leading space"),
    ("192.168.1.1 ", "trailing space"),
    ("192.168.1.1\n", "trailing newline"),
    ("192.168.1.1,192.168.1.2", "comma list"),
    ("http://example.com", "URL"),
    ("'192.168.1.1'", "quoted"),
    ('"192.168.1.1"', "double quoted"),
    ("192.168.1.1; rm -rf /", "separator"),
    ("192.168.1.1/24 extra", "space in CIDR"),
    ("256.1.1.1", "malformed IPv4"),
    ("192.168.001.001", "leading zero IPv4"),
    ("foo_bar.example", "underscore hostname"),
    ("-", "single hyphen"),
]


@pytest.mark.parametrize("value,expected", ACCEPTED)
def test_accepted_target_forms(value, expected):
    assert validate_target(value) == expected


@pytest.mark.parametrize("value,reason", REJECTED, ids=[r for _, r in REJECTED])
def test_rejected_target_forms(value, reason):
    with pytest.raises(TargetValidationError):
        validate_target(value)


def test_cidr_host_bits_are_canonicalised():
    assert validate_target("192.168.1.5/24") == "192.168.1.0/24"


def test_reversed_range_is_rejected():
    with pytest.raises(TargetValidationError):
        validate_target("192.168.1.20-10")


def test_non_string_target_is_rejected():
    with pytest.raises(TargetValidationError):
        validate_target(None)  # type: ignore[arg-type]


class TestScannerEntryPointsRejectBeforeArgv:
    def test_tcp_scan_rejects_before_nmap(self):
        from detect.tcp_scan import tcp_scan

        with patch("detect.tcp_scan._run_nmap_tcp") as run:
            with pytest.raises(TargetValidationError):
                tcp_scan("-sV", "session-test", auto_confirm=True)
        run.assert_not_called()

    def test_udp_scan_rejects_before_nmap(self):
        from detect.udp_scan import udp_scan

        with patch("detect.udp_scan._run_nmap_udp") as run:
            with pytest.raises(TargetValidationError):
                udp_scan("-sV", "session-test", auto_confirm=True)
        run.assert_not_called()

    def test_fingerprint_rejects_before_nmap(self):
        from recon.device_fingerprint import fingerprint

        with patch("recon.device_fingerprint._run_nmap_ping") as run:
            with pytest.raises(TargetValidationError):
                fingerprint("-sV", "session-test", auto_confirm=True)
        run.assert_not_called()


class TestG08CliBoundary:
    def test_option_like_target_is_refused_before_any_pipeline_call(self):
        from cli import app
        from typer.testing import CliRunner

        runner = CliRunner()
        with patch("recon.device_fingerprint.fingerprint") as fingerprint, \
             patch("detect.tcp_scan.tcp_scan") as tcp, \
             patch("detect.udp_scan.udp_scan") as udp:
            result = runner.invoke(app, ["scan", "--target=-sV", "--yes"])

        assert result.exit_code == 1
        assert "Invalid target" in result.output
        fingerprint.assert_not_called()
        tcp.assert_not_called()
        udp.assert_not_called()
