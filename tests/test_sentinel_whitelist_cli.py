"""SENTINEL-WL-CLI — administration CLI de la whitelist Sentinel.

Chaque test utilise un fichier YAML temporaire : le vrai
~/.netlab/baseline_whitelist.yaml n'est jamais lu ni écrit.
"""
import os
import socket
import subprocess
from pathlib import Path

import pytest
import yaml
from typer.testing import CliRunner
from unittest.mock import Mock

import cli
from sentinel import whitelist

runner = CliRunner()
_IS_ROOT = hasattr(os, "geteuid") and os.geteuid() == 0


@pytest.fixture
def whitelist_path(tmp_path, monkeypatch):
    path = tmp_path / ".netlab" / "baseline_whitelist.yaml"
    monkeypatch.setattr(whitelist, "WHITELIST_PATH", path)
    return path


def invoke(*args):
    return runner.invoke(cli.app, ["sentinel", "whitelist", *args])


def seed(path, **overrides):
    data = {
        "allowed_new_macs": [],
        "allowed_port_changes": [],
        "allowed_new_hosts": [],
        "sentinel_max_alerts_per_hour": 3,
    }
    data.update(overrides)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(yaml.safe_dump(data), encoding="utf-8")
    return data


def load(path):
    return whitelist.load_whitelist(path)


class TestList:
    def test_missing_file_shows_empty_categories_and_creates_nothing(self, whitelist_path):
        result = invoke("list")
        assert result.exit_code == 0, result.output
        assert "Hôtes autorisés" in result.output
        assert "MAC autorisées" in result.output
        assert "Ports autorisés" in result.output
        assert "Quota configuré : 3" in result.output
        assert not whitelist_path.exists()

    def test_zero_byte_file_shows_empty_categories_and_never_rewrites(self, whitelist_path):
        whitelist_path.parent.mkdir(parents=True, exist_ok=True)
        whitelist_path.write_bytes(b"")

        result = invoke("list")
        assert result.exit_code == 0, result.output
        assert "Hôtes autorisés" in result.output
        assert "MAC autorisées" in result.output
        assert "Ports autorisés" in result.output
        assert "Quota configuré : 3" in result.output
        assert whitelist_path.read_bytes() == b""

        # Populating from 0-byte file works
        added = invoke("add-host", "192.168.1.10")
        assert added.exit_code == 0, added.output
        assert load(whitelist_path).allowed_new_hosts == ["192.168.1.10"]
        assert whitelist_path.stat().st_size > 0

    def test_empty_mapping_shows_empty_categories(self, whitelist_path):
        whitelist_path.parent.mkdir(parents=True, exist_ok=True)
        whitelist_path.write_text("{}\n", encoding="utf-8")

        result = invoke("list")
        assert result.exit_code == 0, result.output
        assert "Hôtes autorisés" in result.output
        assert "Quota configuré : 3" in result.output

    def test_displays_three_categories_and_quota(self, whitelist_path):
        seed(
            whitelist_path,
            allowed_new_hosts=["192.168.1.10"],
            allowed_new_macs=["aa:bb:cc:dd:ee:ff"],
            allowed_port_changes=[{"host": "192.168.1.11", "ports": [8080, 443]}],
            sentinel_max_alerts_per_hour=7,
        )
        result = invoke("list")
        assert result.exit_code == 0, result.output
        assert "192.168.1.10" in result.output
        assert "aa:bb:cc:dd:ee:ff" in result.output
        assert "192.168.1.11" in result.output
        assert "8080" in result.output and "443" in result.output
        assert "Quota configuré : 7" in result.output


class TestHosts:
    def test_add_then_remove_host(self, whitelist_path):
        added = invoke("add-host", "192.168.1.10")
        assert added.exit_code == 0, added.output
        assert "Hôte autorisé" in added.output
        assert load(whitelist_path).allowed_new_hosts == ["192.168.1.10"]

        duplicate = invoke("add-host", "192.168.1.10")
        assert duplicate.exit_code == 0, duplicate.output
        assert "déjà autorisé" in duplicate.output
        assert load(whitelist_path).allowed_new_hosts == ["192.168.1.10"]

        removed = invoke("remove-host", "192.168.1.10")
        assert removed.exit_code == 0, removed.output
        assert "Hôte retiré" in removed.output
        assert load(whitelist_path).allowed_new_hosts == []

        missing = invoke("remove-host", "192.168.1.10")
        assert missing.exit_code == 1
        assert "absent" in missing.output

    def test_invalid_ip_is_rejected(self, whitelist_path):
        result = invoke("add-host", "pas-une-ip")
        assert result.exit_code == 1
        assert "Adresse IP invalide" in result.output
        assert not whitelist_path.exists()

    def test_port_command_rejects_invalid_host(self, whitelist_path):
        result = invoke("add-port", "999.1.1.1", "80")
        assert result.exit_code == 1
        assert "Adresse IP invalide" in result.output
        assert not whitelist_path.exists()


class TestMacs:
    def test_add_then_remove_mac_with_normalization(self, whitelist_path):
        added = invoke("add-mac", "AA-BB-CC-DD-EE-FF")
        assert added.exit_code == 0, added.output
        assert load(whitelist_path).allowed_new_macs == ["aa:bb:cc:dd:ee:ff"]

        duplicate = invoke("add-mac", "aa:bb:cc:dd:ee:ff")
        assert duplicate.exit_code == 0, duplicate.output
        assert "déjà autorisée" in duplicate.output
        assert load(whitelist_path).allowed_new_macs == ["aa:bb:cc:dd:ee:ff"]

        removed = invoke("remove-mac", "AA:BB:CC:DD:EE:FF")
        assert removed.exit_code == 0, removed.output
        assert "MAC retirée" in removed.output
        assert load(whitelist_path).allowed_new_macs == []

        missing = invoke("remove-mac", "aa:bb:cc:dd:ee:ff")
        assert missing.exit_code == 1
        assert "absente" in missing.output

    def test_invalid_mac_is_rejected(self, whitelist_path):
        result = invoke("add-mac", "not-a-mac")
        assert result.exit_code == 1
        assert "Adresse MAC invalide" in result.output
        assert not whitelist_path.exists()

    def test_remove_mac_revokes_all_duplicate_occurrences(self, whitelist_path):
        seed(
            whitelist_path,
            allowed_new_macs=["aa:bb:cc:dd:ee:ff", "AA:BB:CC:DD:EE:FF", "11:22:33:44:55:66"],
        )
        removed = invoke("remove-mac", "aa:bb:cc:dd:ee:ff")
        assert removed.exit_code == 0, removed.output
        assert "MAC retirée : aa:bb:cc:dd:ee:ff" in removed.output
        assert load(whitelist_path).allowed_new_macs == ["11:22:33:44:55:66"]

        # Second invocation finds no remaining occurrences
        missing = invoke("remove-mac", "aa:bb:cc:dd:ee:ff")
        assert missing.exit_code == 1
        assert "absente" in missing.output


class TestPorts:
    def test_add_then_remove_port_and_entry_cleanup(self, whitelist_path):
        added = invoke("add-port", "192.168.1.10", "8080")
        assert added.exit_code == 0, added.output
        assert load(whitelist_path).allowed_port_changes == [
            {"host": "192.168.1.10", "ports": [8080]}
        ]

        duplicate = invoke("add-port", "192.168.1.10", "8080")
        assert duplicate.exit_code == 0, duplicate.output
        assert "déjà autorisé" in duplicate.output
        assert load(whitelist_path).allowed_port_changes == [
            {"host": "192.168.1.10", "ports": [8080]}
        ]

        second = invoke("add-port", "192.168.1.10", "443")
        assert second.exit_code == 0, second.output
        assert load(whitelist_path).allowed_port_changes == [
            {"host": "192.168.1.10", "ports": [8080, 443]}
        ]

        removed = invoke("remove-port", "192.168.1.10", "8080")
        assert removed.exit_code == 0, removed.output
        assert load(whitelist_path).allowed_port_changes == [
            {"host": "192.168.1.10", "ports": [443]}
        ]

        last = invoke("remove-port", "192.168.1.10", "443")
        assert last.exit_code == 0, last.output
        assert load(whitelist_path).allowed_port_changes == []

        missing = invoke("remove-port", "192.168.1.10", "443")
        assert missing.exit_code == 1
        assert "absent" in missing.output

    @pytest.mark.parametrize("port", ["0", "65536", "-1"])
    def test_port_out_of_range_is_rejected(self, whitelist_path, port):
        # A negative value starts with '-': the '--' separator keeps it an argument.
        prefix = ["add-port", "--"] if port.startswith("-") else ["add-port"]
        result = invoke(*prefix, "192.168.1.10", port)
        assert result.exit_code == 1
        assert "Port invalide" in result.output
        assert not whitelist_path.exists()

    def test_remove_port_revokes_all_occurrences_across_multiple_entries(self, whitelist_path):
        seed(
            whitelist_path,
            allowed_port_changes=[
                {"host": "192.168.1.10", "ports": [80, 443]},
                {"host": "192.168.1.10", "ports": [80, 8080]},
            ],
        )
        res = invoke("remove-port", "192.168.1.10", "80")
        assert res.exit_code == 0, res.output
        assert "Port retiré : 192.168.1.10:80" in res.output
        assert load(whitelist_path).allowed_port_changes == [
            {"host": "192.168.1.10", "ports": [443]},
            {"host": "192.168.1.10", "ports": [8080]},
        ]

        res_absent = invoke("remove-port", "192.168.1.10", "80")
        assert res_absent.exit_code == 1
        assert "absent" in res_absent.output

    def test_add_port_idempotent_across_multiple_entries(self, whitelist_path):
        seed(
            whitelist_path,
            allowed_port_changes=[
                {"host": "192.168.1.10", "ports": [22]},
                {"host": "192.168.1.10", "ports": [80]},
            ],
        )
        # Port 80 already present in second entry
        res = invoke("add-port", "192.168.1.10", "80")
        assert res.exit_code == 0, res.output
        assert "déjà autorisé" in res.output
        assert len(load(whitelist_path).allowed_port_changes) == 2

        # Port 443 is absent: appended to first entry, no third entry created
        res2 = invoke("add-port", "192.168.1.10", "443")
        assert res2.exit_code == 0, res2.output
        assert "Port autorisé : 192.168.1.10:443" in res2.output
        loaded = load(whitelist_path).allowed_port_changes
        assert len(loaded) == 2
        assert loaded[0]["ports"] == [22, 443]
        assert loaded[1]["ports"] == [80]

        # Idempotence: repeating add-port does not duplicate
        res3 = invoke("add-port", "192.168.1.10", "443")
        assert res3.exit_code == 0, res3.output
        assert "déjà autorisé" in res3.output
        assert load(whitelist_path).allowed_port_changes[0]["ports"] == [22, 443]

    def test_extra_fields_preserved_by_cli_add_and_list(self, whitelist_path):
        seed(
            whitelist_path,
            allowed_port_changes=[
                {"host": "192.168.1.10", "ports": [22], "comment": "legacy host"}
            ],
        )
        assert invoke("list").exit_code == 0
        assert invoke("add-port", "192.168.1.10", "443").exit_code == 0
        loaded = load(whitelist_path).allowed_port_changes
        assert loaded[0]["comment"] == "legacy host"
        assert loaded[0]["ports"] == [22, 443]


class TestPreservation:
    def test_other_entries_and_quota_are_preserved(self, whitelist_path):
        seed(
            whitelist_path,
            allowed_new_hosts=["10.0.0.1"],
            allowed_new_macs=["02:00:00:00:00:01"],
            allowed_port_changes=[{"host": "10.0.0.2", "ports": [22]}],
            sentinel_max_alerts_per_hour=9,
        )
        assert invoke("add-host", "192.168.1.50").exit_code == 0
        assert invoke("add-mac", "02:00:00:00:00:02").exit_code == 0
        assert invoke("add-port", "192.168.1.50", "443").exit_code == 0

        loaded = load(whitelist_path)
        assert loaded.allowed_new_hosts == ["10.0.0.1", "192.168.1.50"]
        assert loaded.allowed_new_macs == ["02:00:00:00:00:01", "02:00:00:00:00:02"]
        assert loaded.allowed_port_changes == [
            {"host": "10.0.0.2", "ports": [22]},
            {"host": "192.168.1.50", "ports": [443]},
        ]
        assert loaded.sentinel_max_alerts_per_hour == 9


class TestErrors:
    def test_duplicate_read_error_prefix_is_not_emitted(self, whitelist_path):
        whitelist_path.parent.mkdir(parents=True, exist_ok=True)
        whitelist_path.write_text("allowed_new_hosts: [unterminated\n", encoding="utf-8")
        result = invoke("list")
        assert result.exit_code == 1
        assert result.output.count("Lecture de la whitelist impossible") == 1
        assert "Lecture impossible :" not in result.output
        assert "expected ',' or ']'" in result.output or "while parsing" in result.output

    def test_corrupt_yaml_is_reported_and_never_overwritten(self, whitelist_path):
        whitelist_path.parent.mkdir(parents=True, exist_ok=True)
        original = "allowed_new_hosts: [unterminated\n"
        whitelist_path.write_text(original, encoding="utf-8")

        result = invoke("add-host", "192.168.1.10")
        assert result.exit_code == 1
        assert result.output.count("Lecture de la whitelist impossible") == 1
        assert "Lecture impossible :" not in result.output
        assert "expected ',' or ']'" in result.output or "while parsing" in result.output
        assert whitelist_path.read_text(encoding="utf-8") == original

        listed = invoke("list")
        assert listed.exit_code == 1
        assert listed.output.count("Lecture de la whitelist impossible") == 1
        assert "Lecture impossible :" not in listed.output
        assert "expected ',' or ']'" in listed.output or "while parsing" in listed.output

    def test_invalid_yaml_structure_is_reported(self, whitelist_path):
        whitelist_path.parent.mkdir(parents=True, exist_ok=True)
        original = yaml.safe_dump({"allowed_new_hosts": "not-a-list"})
        whitelist_path.write_text(original, encoding="utf-8")

        result = invoke("add-host", "192.168.1.10")
        assert result.exit_code == 1
        assert "Lecture de la whitelist impossible" in result.output
        assert "Lecture impossible :" not in result.output
        assert whitelist_path.read_text(encoding="utf-8") == original

    def test_duplicate_keys_error_diagnostics(self, whitelist_path):
        whitelist_path.parent.mkdir(parents=True, exist_ok=True)
        original = "allowed_new_hosts: [10.0.0.1]\nallowed_new_hosts: [10.0.0.2]\n"
        whitelist_path.write_text(original, encoding="utf-8")

        result = invoke("list")
        assert result.exit_code == 1
        assert "Lecture de la whitelist impossible :" in result.output
        assert "Lecture impossible :" not in result.output
        assert "clé YAML dupliquée" in result.output
        assert whitelist_path.read_text(encoding="utf-8") == original

    def test_non_textual_keys_error_diagnostics(self, whitelist_path):
        whitelist_path.parent.mkdir(parents=True, exist_ok=True)
        original = "1: accidental\nallowed_new_hosts: [10.0.0.1]\n"
        whitelist_path.write_text(original, encoding="utf-8")

        result = invoke("list")
        assert result.exit_code == 1
        assert "Lecture de la whitelist impossible :" in result.output
        assert "Lecture impossible :" not in result.output
        assert "clés du document YAML doivent être des chaînes" in " ".join(result.output.split())
        assert whitelist_path.read_text(encoding="utf-8") == original

    @pytest.mark.parametrize("args", [("list",), ("add-host", "192.0.2.10")], ids=["read", "write"])
    def test_d2_5_yaml_merge_is_reported_without_rewriting(self, whitelist_path, args):
        whitelist_path.parent.mkdir(parents=True, exist_ok=True)
        original = b"<<: {allowed_new_hosts: [192.0.2.99]}\nsentinel_max_alerts_per_hour: 9\n"
        whitelist_path.write_bytes(original)

        result = invoke(*args)
        assert result.exit_code == 1, result.output
        diagnostic = " ".join(result.output.split())
        assert diagnostic.count("Lecture de la whitelist impossible") == 1
        assert "Lecture impossible :" not in diagnostic
        assert "clé de fusion YAML '<<' non autorisée" in diagnostic
        assert whitelist_path.read_bytes() == original

    def test_save_failure_is_reported_and_leaves_file_intact(self, whitelist_path, monkeypatch):
        seed(whitelist_path, allowed_new_hosts=["10.0.0.1"])
        before = whitelist_path.read_text(encoding="utf-8")
        monkeypatch.setattr(
            whitelist, "save_whitelist", Mock(side_effect=OSError("read-only"))
        )

        result = invoke("add-host", "192.168.1.10")
        assert result.exit_code == 1
        assert "Écriture de la whitelist impossible" in result.output
        assert "Écriture impossible :" not in result.output
        assert "read-only" in result.output
        assert whitelist_path.read_text(encoding="utf-8") == before

    def test_atomic_save_keeps_previous_file_on_dump_error(self, whitelist_path, monkeypatch):
        seed(whitelist_path, allowed_new_hosts=["192.168.1.10"])
        before = whitelist_path.read_text(encoding="utf-8")
        wl = load(whitelist_path)
        wl.allowed_new_hosts.append("192.168.1.11")

        def boom(*args, **kwargs):
            raise RuntimeError("disk failure")

        monkeypatch.setattr(whitelist.yaml, "safe_dump", boom)
        with pytest.raises(RuntimeError):
            whitelist.save_whitelist(wl, whitelist_path)
        assert whitelist_path.read_text(encoding="utf-8") == before
        assert list(whitelist_path.parent.glob(".*.tmp")) == []

    @pytest.mark.skipif(_IS_ROOT, reason="root ignores file permissions")
    def test_read_permission_error_is_reported(self, whitelist_path):
        seed(whitelist_path)
        whitelist_path.chmod(0o000)
        try:
            result = invoke("list")
        finally:
            whitelist_path.chmod(0o600)
        assert result.exit_code == 1
        assert "Lecture de la whitelist impossible" in result.output
        assert "Lecture impossible :" not in result.output
        assert "Permission denied" in result.output or "[Errno 13]" in result.output

    @pytest.mark.skipif(_IS_ROOT, reason="root ignores directory permissions")
    def test_write_permission_error_leaves_file_intact(self, whitelist_path):
        seed(whitelist_path, allowed_new_hosts=["10.0.0.1"])
        before = whitelist_path.read_text(encoding="utf-8")
        whitelist_path.parent.chmod(0o500)
        try:
            result = invoke("add-host", "192.168.1.10")
        finally:
            whitelist_path.parent.chmod(0o700)
        assert result.exit_code == 1
        assert "Écriture de la whitelist impossible" in result.output
        assert whitelist_path.read_text(encoding="utf-8") == before


class TestNoNetworkAndHelp:
    def test_specification_matches_real_cli_commands(self):
        spec = Path(__file__).resolve().parents[1].joinpath(
            "sentinel", "README_sentinel_spec.md"
        ).read_text(encoding="utf-8")
        commands = (
            "list", "add-host", "remove-host", "add-mac", "remove-mac",
            "add-port", "remove-port",
        )
        help_result = invoke("--help")
        assert help_result.exit_code == 0, help_result.output
        for command in commands:
            assert command in help_result.output
            assert f"netlab sentinel whitelist {command}" in spec
        assert "netlab sentinel whitelist` exige une sous-commande" in spec
        assert "Non implémenté avant le GO final" not in spec
        assert "netlab sentinel history" not in spec
        assert "netlab sentinel allow " not in spec
        assert "netlab sentinel unallow " not in spec

    def test_commands_do_not_touch_the_network(self, whitelist_path, monkeypatch):
        monkeypatch.setattr(socket, "socket", Mock(side_effect=AssertionError("no network")))
        monkeypatch.setattr(subprocess, "Popen", Mock(side_effect=AssertionError("no subprocess")))

        assert invoke("list").exit_code == 0
        assert invoke("add-host", "192.168.1.10").exit_code == 0
        assert invoke("add-port", "192.168.1.10", "443").exit_code == 0

    def test_group_is_registered_in_sentinel_help(self):
        result = runner.invoke(cli.app, ["sentinel", "--help"])
        assert result.exit_code == 0, result.output
        assert "whitelist" in result.output

    def test_whitelist_without_subcommand_is_explicitly_required(self):
        result = invoke()
        assert result.exit_code != 0
        assert "Missing command" in result.output or "COMMAND" in result.output

    def test_all_subcommands_appear_in_group_help(self):
        result = invoke("--help")
        assert result.exit_code == 0, result.output
        for command in (
            "list", "add-host", "remove-host", "add-mac", "remove-mac",
            "add-port", "remove-port",
        ):
            assert command in result.output
