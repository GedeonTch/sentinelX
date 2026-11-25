"""
tests/test_sentinel_whitelist.py — Unit tests for sentinel/whitelist.py

Covers: load_whitelist, save_whitelist, allow/unallow, is_whitelisted,
        normalize_mac, extract_port, extract_mac, missing file fallback.
"""

import os
import subprocess
import sys
from pathlib import Path
from unittest.mock import Mock

import pytest
import yaml

from sentinel.whitelist import (
    Whitelist,
    WhitelistError,
    load_whitelist,
    save_whitelist,
    allow_port,
    unallow_port,
    allow_host,
    unallow_host,
    allow_mac,
    unallow_mac,
    add_mac,
    remove_mac,
    is_whitelisted,
    _normalize_mac,
    _extract_port,
    _extract_mac,
)


# ---------------------------------------------------------------------------
# load_whitelist
# ---------------------------------------------------------------------------

class TestLoadWhitelist:
    def test_missing_file_returns_empty_whitelist(self, tmp_path):
        wl = load_whitelist(tmp_path / "nonexistent.yaml")
        assert wl.allowed_new_hosts == []
        assert wl.allowed_new_macs == []
        assert wl.allowed_port_changes == []
        assert wl.sentinel_max_alerts_per_hour == 3

    def test_loads_valid_yaml(self, tmp_path):
        f = tmp_path / "wl.yaml"
        f.write_text(
            "allowed_new_hosts: [192.168.1.99]\n"
            "allowed_new_macs: [aa:bb:cc:dd:ee:ff]\n"
            "allowed_port_changes:\n"
            "  - host: 192.168.1.10\n"
            "    ports: [8080]\n"
            "sentinel_max_alerts_per_hour: 5\n"
        )
        wl = load_whitelist(f)
        assert "192.168.1.99" in wl.allowed_new_hosts
        assert "aa:bb:cc:dd:ee:ff" in wl.allowed_new_macs
        assert wl.sentinel_max_alerts_per_hour == 5

    def test_malformed_yaml_returns_default(self, tmp_path):
        f = tmp_path / "bad.yaml"
        f.write_text("{{{{ invalid yaml")
        wl = load_whitelist(f)
        assert wl.sentinel_max_alerts_per_hour == 3


# ---------------------------------------------------------------------------
# save_whitelist + round-trip
# ---------------------------------------------------------------------------

class TestSaveWhitelist:
    def test_save_and_reload(self, tmp_path):
        path = tmp_path / "wl.yaml"
        wl = Whitelist(
            allowed_new_hosts=["10.0.0.1"],
            sentinel_max_alerts_per_hour=5,
        )
        save_whitelist(wl, path)
        loaded = load_whitelist(path)
        assert "10.0.0.1" in loaded.allowed_new_hosts
        assert loaded.sentinel_max_alerts_per_hour == 5


# ---------------------------------------------------------------------------
# allow / unallow port
# ---------------------------------------------------------------------------

class TestAllowUnallowPort:
    def test_allow_port_writes_to_yaml(self, tmp_path):
        path = tmp_path / "wl.yaml"
        allow_port("192.168.1.10", 8080, path)
        wl = load_whitelist(path)
        entry = next((e for e in wl.allowed_port_changes if e["host"] == "192.168.1.10"), None)
        assert entry is not None
        assert 8080 in entry["ports"]

    def test_allow_port_does_not_duplicate(self, tmp_path):
        path = tmp_path / "wl.yaml"
        allow_port("192.168.1.10", 8080, path)
        allow_port("192.168.1.10", 8080, path)
        wl = load_whitelist(path)
        entry = next(e for e in wl.allowed_port_changes if e["host"] == "192.168.1.10")
        assert entry["ports"].count(8080) == 1

    def test_unallow_port_removes_entry(self, tmp_path):
        path = tmp_path / "wl.yaml"
        allow_port("192.168.1.10", 8080, path)
        unallow_port("192.168.1.10", 8080, path)
        wl = load_whitelist(path)
        for entry in wl.allowed_port_changes:
            assert 8080 not in entry.get("ports", [])

    def test_unallow_removes_empty_host_entry(self, tmp_path):
        path = tmp_path / "wl.yaml"
        allow_port("192.168.1.10", 8080, path)
        unallow_port("192.168.1.10", 8080, path)
        wl = load_whitelist(path)
        hosts = [e["host"] for e in wl.allowed_port_changes]
        assert "192.168.1.10" not in hosts


# ---------------------------------------------------------------------------
# allow / unallow host
# ---------------------------------------------------------------------------

class TestAllowUnallowHost:
    def test_allow_host(self, tmp_path):
        path = tmp_path / "wl.yaml"
        allow_host("192.168.1.99", path)
        wl = load_whitelist(path)
        assert "192.168.1.99" in wl.allowed_new_hosts

    def test_allow_host_no_duplicate(self, tmp_path):
        path = tmp_path / "wl.yaml"
        allow_host("192.168.1.99", path)
        allow_host("192.168.1.99", path)
        wl = load_whitelist(path)
        assert wl.allowed_new_hosts.count("192.168.1.99") == 1

    def test_unallow_host(self, tmp_path):
        path = tmp_path / "wl.yaml"
        allow_host("192.168.1.99", path)
        unallow_host("192.168.1.99", path)
        wl = load_whitelist(path)
        assert "192.168.1.99" not in wl.allowed_new_hosts


# ---------------------------------------------------------------------------
# allow MAC
# ---------------------------------------------------------------------------

class TestAllowMac:
    def test_allow_mac_normalizes(self, tmp_path):
        path = tmp_path / "wl.yaml"
        allow_mac("192.168.1.1", "AA:BB:CC:DD:EE:FF", path)
        wl = load_whitelist(path)
        assert "aa:bb:cc:dd:ee:ff" in wl.allowed_new_macs

    def test_allow_invalid_mac_not_stored(self, tmp_path):
        path = tmp_path / "wl.yaml"
        allow_mac("192.168.1.1", "not-a-mac", path)
        wl = load_whitelist(path)
        assert "not-a-mac" not in wl.allowed_new_macs


# ---------------------------------------------------------------------------
# is_whitelisted
# ---------------------------------------------------------------------------

class TestIsWhitelisted:
    def _wl(self):
        return Whitelist(
            allowed_new_hosts=["192.168.1.99"],
            allowed_new_macs=["aa:bb:cc:dd:ee:ff"],
            allowed_port_changes=[{"host": "192.168.1.10", "ports": [8080]}],
        )

    def test_new_host_whitelisted(self):
        assert is_whitelisted("new_host", "192.168.1.99", "new host detected", self._wl())

    def test_new_host_not_whitelisted(self):
        assert not is_whitelisted("new_host", "192.168.1.77", "new host detected", self._wl())

    def test_new_port_whitelisted(self):
        assert is_whitelisted("new_port", "192.168.1.10", "port 8080 opened", self._wl())

    def test_new_port_not_whitelisted(self):
        assert not is_whitelisted("new_port", "192.168.1.10", "port 9999 opened", self._wl())

    def test_new_port_wrong_host(self):
        assert not is_whitelisted("new_port", "192.168.1.20", "port 8080 opened", self._wl())

    def test_mac_change_whitelisted(self):
        assert is_whitelisted(
            "mac_change", "192.168.1.1",
            "mac changed from 11:22:33:44:55:66 to aa:bb:cc:dd:ee:ff",
            self._wl()
        )

    def test_mac_change_not_whitelisted(self):
        assert not is_whitelisted(
            "mac_change", "192.168.1.1",
            "mac changed from 11:22:33:44:55:66 to ff:ee:dd:cc:bb:aa",
            self._wl()
        )

    def test_unknown_change_type_returns_false(self):
        assert not is_whitelisted("unknown", "192.168.1.1", "detail", self._wl())


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

class TestHelpers:
    def test_normalize_mac_lowercase(self):
        assert _normalize_mac("AA:BB:CC:DD:EE:FF") == "aa:bb:cc:dd:ee:ff"

    def test_normalize_mac_dashes(self):
        assert _normalize_mac("AA-BB-CC-DD-EE-FF") == "aa:bb:cc:dd:ee:ff"

    def test_normalize_mac_invalid(self):
        assert _normalize_mac("not-a-mac") == ""

    def test_normalize_mac_empty(self):
        assert _normalize_mac("") == ""

    def test_extract_port_from_detail(self):
        assert _extract_port("port 8080 opened") == 8080

    def test_extract_port_no_number(self):
        assert _extract_port("new host detected") is None

    def test_extract_mac_from_detail(self):
        mac = _extract_mac("mac changed from 11:22:33:44:55:66 to aa:bb:cc:dd:ee:ff")
        assert mac == "11:22:33:44:55:66"

    def test_extract_mac_empty(self):
        assert _extract_mac("no mac here") == ""


class TestWhitelistAuditCorrections:
    def test_tolerant_partial_load_retains_valid_categories_and_ports(self, tmp_path, monkeypatch):
        path = tmp_path / "partial.yaml"
        path.write_text(
            "allowed_new_hosts: [192.0.2.10, 192.0.2.11]\n"
            "allowed_new_macs: [aa:bb:cc:dd:ee:ff, invalid]\n"
            "allowed_port_changes:\n"
            "  - host: 192.0.2.10\n"
            "    ports: [22, 0, 65536]\n"
            "  - host: 192.0.2.11\n"
            "    ports: invalid\n",
            encoding="utf-8",
        )
        warnings = []
        monkeypatch.setattr("sentinel.whitelist.display", warnings.append)
        wl = load_whitelist(path)
        assert wl.allowed_new_hosts == ["192.0.2.10", "192.0.2.11"]
        assert wl.allowed_new_macs == ["aa:bb:cc:dd:ee:ff"]
        assert wl.allowed_port_changes == [{"host": "192.0.2.10", "ports": [22]}]
        assert len(warnings) == 1 and "invalides ignorées" in warnings[0]

    def test_strict_partial_load_rejects_without_rewriting(self, tmp_path):
        path = tmp_path / "partial.yaml"
        original = (
            "allowed_new_hosts: [192.0.2.10]\n"
            "allowed_port_changes:\n"
            "  - host: 192.0.2.10\n"
            "    ports: [22, 65536]\n"
        )
        path.write_text(original, encoding="utf-8")
        with pytest.raises(Exception):
            load_whitelist(path, strict=True)
        assert path.read_text(encoding="utf-8") == original

    def test_yaml_ports_out_of_range_are_filtered_tolerantly(self, tmp_path, monkeypatch):
        path = tmp_path / "ports.yaml"
        path.write_text(yaml.safe_dump({
            "allowed_port_changes": [{"host": "192.0.2.10", "ports": [22, 0, 65536]}]
        }), encoding="utf-8")
        warnings = []
        monkeypatch.setattr("sentinel.whitelist.display", warnings.append)
        assert load_whitelist(path).allowed_port_changes == [
            {"host": "192.0.2.10", "ports": [22]}
        ]
        assert warnings

    @pytest.mark.skipif(os.name == "nt", reason="POSIX permission bits required")
    def test_0444_target_obeys_effective_permissions(self, tmp_path):
        path = tmp_path / "wl.yaml"
        original = "allowed_new_hosts: [192.0.2.10]\n"
        path.write_text(original, encoding="utf-8")
        path.chmod(0o444)
        try:
            if os.geteuid() == 0 and hasattr(os, "setuid"):
                path.parent.chmod(0o777)
                subprocess.run(
                    ["chown", "65534:65534", str(path.parent)],
                    check=True,
                    capture_output=True,
                )
                script = (
                    "from pathlib import Path; "
                    "from sentinel.whitelist import Whitelist, save_whitelist; "
                    "save_whitelist(Whitelist(allowed_new_hosts=['192.0.2.11']), Path(r'"
                    + str(path)
                    + "'))"
                )
                env = os.environ.copy()
                env["PYTHONPATH"] = str(Path(__file__).resolve().parents[1])
                result = subprocess.run(
                    [sys.executable, "-c", script], env=env, text=True,
                    capture_output=True,
                    preexec_fn=lambda: (os.setgid(65534), os.setuid(65534)),
                )
                assert result.returncode != 0
                assert "PermissionError" in result.stderr
                assert path.read_text(encoding="utf-8") == original
            else:
                with pytest.raises(PermissionError):
                    save_whitelist(Whitelist(allowed_new_hosts=["192.0.2.11"]), path)
                assert path.read_text(encoding="utf-8") == original
            assert path.stat().st_mode & 0o777 == 0o444
        finally:
            path.chmod(0o600)
            if os.geteuid() == 0:
                subprocess.run(
                    ["chown", f"{os.getuid()}:{os.getgid()}", str(path.parent)],
                    check=True,
                    capture_output=True,
                )
            path.parent.chmod(0o700)

    def test_symlink_target_is_updated_and_link_preserved(self, tmp_path):
        target = tmp_path / "real.yaml"
        link = tmp_path / "wl.yaml"
        target.write_text("allowed_new_hosts: [192.0.2.10]\n", encoding="utf-8")
        link.symlink_to(target)
        allow_host("192.0.2.11", link, strict=True)
        assert link.is_symlink()
        assert load_whitelist(target).allowed_new_hosts == ["192.0.2.10", "192.0.2.11"]

    def test_broken_symlink_is_explicit_error(self, tmp_path):
        link = tmp_path / "wl.yaml"
        link.symlink_to(tmp_path / "missing.yaml")
        with pytest.raises(Exception, match="Résolution du chemin impossible"):
            load_whitelist(link, strict=True)
        with pytest.raises(Exception, match="Résolution du chemin impossible"):
            allow_host("192.0.2.11", link, strict=True)
        assert link.is_symlink()

    def test_atomic_replace_error_preserves_original(self, tmp_path, monkeypatch):
        path = tmp_path / "wl.yaml"
        original = "allowed_new_hosts: [192.0.2.10]\n"
        path.write_text(original, encoding="utf-8")
        monkeypatch.setattr("sentinel.whitelist.os.replace", Mock(side_effect=OSError("replace failed")))
        with pytest.raises(OSError, match="replace failed"):
            allow_host("192.0.2.11", path, strict=True)
        assert path.read_text(encoding="utf-8") == original
        assert not list(tmp_path.glob(".*.tmp"))

    def test_two_process_updates_are_not_lost(self, tmp_path):
        path = tmp_path / "wl.yaml"
        script = (
            "import sys; from pathlib import Path; "
            "from sentinel.whitelist import allow_host; "
            "allow_host(sys.argv[2], Path(sys.argv[1]), strict=True)"
        )
        env = os.environ.copy()
        root = str(Path(__file__).resolve().parents[1])
        env["PYTHONPATH"] = root + os.pathsep + env.get("PYTHONPATH", "")
        children = [
            subprocess.Popen([sys.executable, "-c", script, str(path), host], env=env)
            for host in ("192.0.2.10", "192.0.2.11")
        ]
        assert [child.wait(timeout=20) for child in children] == [0, 0]
        assert set(load_whitelist(path).allowed_new_hosts) == {"192.0.2.10", "192.0.2.11"}

    def test_supported_metadata_preserved_and_yaml_safe(self, tmp_path):
        path = tmp_path / "wl.yaml"
        path.write_text("allowed_new_hosts: [192.0.2.10]\n", encoding="utf-8")
        path.chmod(0o640)
        before = path.stat()
        allow_host("192.0.2.11", path, strict=True)
        after = path.stat()
        assert after.st_mode & 0o777 == 0o640
        if hasattr(os, "geteuid") and os.geteuid() == 0:
            assert (after.st_uid, after.st_gid) == (before.st_uid, before.st_gid)
        assert "!!python" not in path.read_text(encoding="utf-8")

    def test_tolerant_load_ignores_non_textual_key_and_preserves_categories_and_quota(self, tmp_path, monkeypatch):
        path = tmp_path / "non_textual.yaml"
        path.write_text(
            "1: accidental\n"
            "allowed_new_hosts: [192.168.1.10]\n"
            "allowed_new_macs: [aa:bb:cc:dd:ee:ff]\n"
            "allowed_port_changes:\n"
            "  - host: 192.168.1.11\n"
            "    ports: [80]\n"
            "sentinel_max_alerts_per_hour: 9\n",
            encoding="utf-8",
        )
        warnings = []
        monkeypatch.setattr("sentinel.whitelist.display", warnings.append)
        wl = load_whitelist(path, strict=False)
        assert wl.allowed_new_hosts == ["192.168.1.10"]
        assert wl.allowed_new_macs == ["aa:bb:cc:dd:ee:ff"]
        assert wl.allowed_port_changes == [{"host": "192.168.1.11", "ports": [80]}]
        assert wl.sentinel_max_alerts_per_hour == 9
        assert any("non textuelle" in w for w in warnings)

    def test_strict_load_rejects_non_textual_key_without_rewriting(self, tmp_path):
        path = tmp_path / "non_textual.yaml"
        original = (
            "1: accidental\n"
            "allowed_new_hosts: [192.168.1.10]\n"
            "sentinel_max_alerts_per_hour: 9\n"
        )
        path.write_text(original, encoding="utf-8")
        with pytest.raises(WhitelistError, match="les clés du document YAML doivent être des chaînes"):
            load_whitelist(path, strict=True)
        assert path.read_text(encoding="utf-8") == original

    def test_extra_fields_in_allowed_port_changes_preserved_strict_and_tolerant(self, tmp_path):
        path = tmp_path / "extra_fields.yaml"
        original = (
            "allowed_port_changes:\n"
            "  - host: 192.0.2.10\n"
            "    ports: [22]\n"
            "    comment: ssh bastion\n"
            "    tag: infrastructure\n"
        )
        path.write_text(original, encoding="utf-8")

        # Strict load accepts extra fields
        wl_strict = load_whitelist(path, strict=True)
        assert len(wl_strict.allowed_port_changes) == 1
        entry = wl_strict.allowed_port_changes[0]
        assert entry["host"] == "192.0.2.10"
        assert entry["ports"] == [22]
        assert entry["comment"] == "ssh bastion"
        assert entry["tag"] == "infrastructure"

        # Tolerant load accepts extra fields
        wl_tol = load_whitelist(path, strict=False)
        assert wl_tol.allowed_port_changes[0]["comment"] == "ssh bastion"

        # Mutation preserves extra fields
        allow_port("192.0.2.10", 443, path, strict=True)
        reloaded = load_whitelist(path, strict=True)
        updated_entry = reloaded.allowed_port_changes[0]
        assert updated_entry["host"] == "192.0.2.10"
        assert updated_entry["ports"] == [22, 443]
        assert updated_entry["comment"] == "ssh bastion"
        assert updated_entry["tag"] == "infrastructure"

    def test_empty_zero_byte_yaml_file_option_a(self, tmp_path):
        empty_file = tmp_path / "empty.yaml"
        empty_file.write_bytes(b"")

        # Strict load of 0-byte file succeeds and returns empty Whitelist with default quota 3
        wl = load_whitelist(empty_file, strict=True)
        assert wl.allowed_new_hosts == []
        assert wl.allowed_new_macs == []
        assert wl.allowed_port_changes == []
        assert wl.sentinel_max_alerts_per_hour == 3
        assert empty_file.read_bytes() == b""

        # Empty mapping {} also valid
        brace_file = tmp_path / "brace.yaml"
        brace_file.write_text("{}\n", encoding="utf-8")
        wl_brace = load_whitelist(brace_file, strict=True)
        assert wl_brace.allowed_new_hosts == []
        assert wl_brace.sentinel_max_alerts_per_hour == 3

        # Absent file returns empty Whitelist
        wl_absent = load_whitelist(tmp_path / "absent.yaml", strict=True)
        assert wl_absent.allowed_new_hosts == []
        assert not (tmp_path / "absent.yaml").exists()

        # Mutation on 0-byte file populates it
        allow_host("192.168.1.50", empty_file, strict=True)
        populated = load_whitelist(empty_file, strict=True)
        assert populated.allowed_new_hosts == ["192.168.1.50"]
        assert empty_file.stat().st_size > 0

    def test_unallow_mac_has_no_side_effects_on_absent_path(self, tmp_path):
        deep_dir = tmp_path / "missing_parent" / "nested"
        absent_path = deep_dir / "whitelist.yaml"
        assert not deep_dir.exists()
        assert not absent_path.exists()

        unallow_mac("192.168.1.10", absent_path)

        assert not deep_dir.exists()
        assert not absent_path.exists()
        assert not list(tmp_path.rglob("*.lock"))

    def test_duplicate_keys_top_level_strict_and_tolerant(self, tmp_path, monkeypatch):
        path = tmp_path / "dup_top.yaml"
        content = (
            "allowed_new_hosts: [10.0.0.1]\n"
            "allowed_new_hosts: [10.0.0.2]\n"
            "sentinel_max_alerts_per_hour: 8\n"
        )
        path.write_text(content, encoding="utf-8")

        # Strict mode rejects duplicate keys
        with pytest.raises(WhitelistError, match="clé YAML dupliquée"):
            load_whitelist(path, strict=True)
        assert path.read_text(encoding="utf-8") == content

        # Tolerant mode warns and deterministically keeps the first occurrence
        warnings = []
        monkeypatch.setattr("sentinel.whitelist.display", warnings.append)
        wl = load_whitelist(path, strict=False)
        assert wl.allowed_new_hosts == ["10.0.0.1"]
        assert wl.sentinel_max_alerts_per_hour == 8
        assert any("clé YAML dupliquée" in w for w in warnings)

    def test_duplicate_keys_in_port_entry_strict_and_tolerant(self, tmp_path, monkeypatch):
        path = tmp_path / "dup_nested.yaml"
        content = (
            "allowed_port_changes:\n"
            "  - host: 10.0.0.1\n"
            "    host: 10.0.0.2\n"
            "    ports: [22]\n"
        )
        path.write_text(content, encoding="utf-8")

        # Strict mode rejects
        with pytest.raises(WhitelistError, match="clé YAML dupliquée"):
            load_whitelist(path, strict=True)
        assert path.read_text(encoding="utf-8") == content

        # Tolerant mode keeps first host
        warnings = []
        monkeypatch.setattr("sentinel.whitelist.display", warnings.append)
        wl = load_whitelist(path, strict=False)
        assert wl.allowed_port_changes[0]["host"] == "10.0.0.1"
        assert any("clé YAML dupliquée" in w for w in warnings)

    def test_remove_mac_removes_all_matching_occurrences(self, tmp_path):
        path = tmp_path / "wl_macs.yaml"
        path.write_text(
            "allowed_new_macs:\n"
            "  - aa:bb:cc:dd:ee:ff\n"
            "  - AA:BB:CC:DD:EE:FF\n"
            "  - 11:22:33:44:55:66\n",
            encoding="utf-8",
        )
        changed = remove_mac("AA-BB-CC-DD-EE-FF", path, strict=True)
        assert changed is True
        wl = load_whitelist(path, strict=True)
        assert wl.allowed_new_macs == ["11:22:33:44:55:66"]

        changed_again = remove_mac("aa:bb:cc:dd:ee:ff", path, strict=True)
        assert changed_again is False

    def test_remove_port_removes_all_matching_occurrences_across_entries(self, tmp_path):
        path = tmp_path / "wl_ports.yaml"
        path.write_text(
            "allowed_port_changes:\n"
            "  - host: 192.168.1.10\n"
            "    ports: [80, 443]\n"
            "  - host: 192.168.1.10\n"
            "    ports: [80, 8080]\n",
            encoding="utf-8",
        )
        changed = unallow_port("192.168.1.10", 80, path, strict=True)
        assert changed is True
        wl = load_whitelist(path, strict=True)
        assert wl.allowed_port_changes == [
            {"host": "192.168.1.10", "ports": [443]},
            {"host": "192.168.1.10", "ports": [8080]},
        ]

        # Removing 443 empties first entry and removes it from list
        changed_443 = unallow_port("192.168.1.10", 443, path, strict=True)
        assert changed_443 is True
        wl2 = load_whitelist(path, strict=True)
        assert wl2.allowed_port_changes == [
            {"host": "192.168.1.10", "ports": [8080]},
        ]

        # Non-matching port returns False
        assert unallow_port("192.168.1.10", 9999, path, strict=True) is False

    def test_allow_port_does_not_duplicate_across_multiple_entries(self, tmp_path):
        path = tmp_path / "wl_multi_entries.yaml"
        path.write_text(
            "allowed_port_changes:\n"
            "  - host: 192.168.1.10\n"
            "    ports: [22]\n"
            "  - host: 192.168.1.10\n"
            "    ports: [80]\n",
            encoding="utf-8",
        )
        # Port 80 is in second entry; allow_port must detect it and return False
        changed = allow_port("192.168.1.10", 80, path, strict=True)
        assert changed is False
        wl = load_whitelist(path, strict=True)
        assert len(wl.allowed_port_changes) == 2
        assert wl.allowed_port_changes[0]["ports"] == [22]
        assert wl.allowed_port_changes[1]["ports"] == [80]

        # Port 443 is absent; add it -> appended to first entry, no 3rd entry created
        changed_new = allow_port("192.168.1.10", 443, path, strict=True)
        assert changed_new is True
        wl2 = load_whitelist(path, strict=True)
        assert len(wl2.allowed_port_changes) == 2
        assert wl2.allowed_port_changes[0]["ports"] == [22, 443]
        assert wl2.allowed_port_changes[1]["ports"] == [80]

        # Calling again is idempotent
        assert allow_port("192.168.1.10", 443, path, strict=True) is False


class TestWhitelistYamlKeys:
    @pytest.mark.parametrize(
        ("original", "expected"),
        [
            pytest.param(
                "<<: {allowed_new_hosts: [192.0.2.99]}\n"
                "allowed_new_macs: [02:00:00:00:00:01]\n"
                "sentinel_max_alerts_per_hour: 9\n",
                Whitelist(allowed_new_macs=["02:00:00:00:00:01"], sentinel_max_alerts_per_hour=9),
                id="top-level-hosts",
            ),
            pytest.param(
                "<<: {allowed_new_macs: ['02:00:00:00:00:99']}\n"
                "allowed_new_hosts: [192.0.2.10]\n",
                Whitelist(allowed_new_hosts=["192.0.2.10"]),
                id="top-level-macs",
            ),
            pytest.param(
                "<<: {sentinel_max_alerts_per_hour: 99}\n"
                "allowed_new_hosts: [192.0.2.10]\n",
                Whitelist(allowed_new_hosts=["192.0.2.10"]),
                id="top-level-quota",
            ),
            pytest.param(
                "meta: &defaults\n"
                "  allowed_new_hosts: [192.0.2.99]\n"
                "  allowed_new_macs: ['02:00:00:00:00:99']\n"
                "  sentinel_max_alerts_per_hour: 99\n"
                "<<: [*defaults, {allowed_port_changes: [{host: 192.0.2.99, ports: [443]}]}]\n"
                "allowed_new_hosts: [192.0.2.10]\n"
                "allowed_new_macs: [02:00:00:00:00:01]\n"
                "allowed_port_changes: [{host: 192.0.2.10, ports: [22]}]\n"
                "sentinel_max_alerts_per_hour: 9\n",
                Whitelist(
                    allowed_new_hosts=["192.0.2.10"],
                    allowed_new_macs=["02:00:00:00:00:01"],
                    allowed_port_changes=[{"host": "192.0.2.10", "ports": [22]}],
                    sentinel_max_alerts_per_hour=9,
                ),
                id="meta-anchor-with-explicit-categories-and-quota",
            ),
            pytest.param(
                "allowed_new_hosts: [192.0.2.10]\n"
                "allowed_port_changes:\n"
                "  - host: 192.0.2.99\n"
                "    <<: {ports: [443]}\n"
                "  - host: 192.0.2.10\n"
                "    ports: [22]\n"
                "    <<: {ports: [8080]}\n"
                "    meta: {<<: {inherited: ignored}, comment: kept}\n"
                "sentinel_max_alerts_per_hour: 9\n",
                Whitelist(
                    allowed_new_hosts=["192.0.2.10"],
                    allowed_port_changes=[
                        {"host": "192.0.2.10", "ports": [22], "meta": {"comment": "kept"}}
                    ],
                    sentinel_max_alerts_per_hour=9,
                ),
                id="nested-mappings",
            ),
            pytest.param(
                "<<: not-a-mapping\n"
                "allowed_new_hosts: [192.0.2.10]\n"
                "sentinel_max_alerts_per_hour: 9\n",
                Whitelist(allowed_new_hosts=["192.0.2.10"], sentinel_max_alerts_per_hour=9),
                id="invalid-merge-value",
            ),
            pytest.param(
                "allowed_port_changes:\n"
                "  - host: 192.0.2.10\n"
                "    ports: [22]\n"
                "    meta: !!pairs [{<<: {inherited: ignored}}, {comment: kept}]\n",
                Whitelist(allowed_port_changes=[
                    {"host": "192.0.2.10", "ports": [22], "meta": [("comment", "kept")]}
                ]),
                id="nested-tagged-pairs",
            ),
        ],
    )
    def test_d2_5_yaml_merges_rejected_or_ignored(self, tmp_path, monkeypatch, original, expected):
        path = tmp_path / "merge.yaml"
        original_bytes = original.encode("utf-8")
        path.write_bytes(original_bytes)

        with pytest.raises(WhitelistError, match="clé de fusion YAML '<<' non autorisée"):
            load_whitelist(path, strict=True)
        assert path.read_bytes() == original_bytes

        warning = Mock()
        monkeypatch.setattr("sentinel.whitelist.display", warning)
        assert load_whitelist(path, strict=False) == expected
        warning.assert_called_once()
        assert "clé de fusion YAML '<<' ignorée" in warning.call_args.args[0]
        assert path.read_bytes() == original_bytes

    def test_d2_5_merge_policy_does_not_change_global_yaml_loader(self, tmp_path):
        original = (
            "allowed_port_changes:\n"
            "  - host: 192.0.2.10\n"
            "    ports: [22]\n"
            "    '<<': literal key\n"
        )
        path = tmp_path / "quoted.yaml"
        path.write_text(original, encoding="utf-8")
        assert load_whitelist(path, strict=True).allowed_port_changes[0]["<<"] == "literal key"
        assert load_whitelist(path, strict=False).allowed_port_changes[0]["<<"] == "literal key"
        assert yaml.safe_load("item: {<<: {enabled: true}}\n") == {"item": {"enabled": True}}

    @pytest.mark.parametrize("nested", [False, True], ids=["top-level", "nested"])
    def test_d2_1_sequence_key_rejected_or_warned_and_ignored(self, tmp_path, monkeypatch, nested):
        path = tmp_path / "sequence_key.yaml"
        port_entry = (
            "  - host: 192.0.2.10\n"
            "    ports: [22]\n"
            "    comment: kept\n"
        )
        original = (
            "allowed_new_hosts: [192.0.2.10]\n"
            "allowed_new_macs: [02:00:00:00:00:01]\n"
            "sentinel_max_alerts_per_hour: 9\n"
            "allowed_port_changes:\n" + port_entry
        )
        original += "    ? [one, two]\n    : ignored\n" if nested else "? [one, two]\n: ignored\n"
        original_bytes = original.encode("utf-8")
        path.write_bytes(original_bytes)

        with pytest.raises(WhitelistError, match="clé YAML non hachable"):
            load_whitelist(path, strict=True)
        assert path.read_bytes() == original_bytes

        warning = Mock()
        monkeypatch.setattr("sentinel.whitelist.display", warning)
        assert load_whitelist(path, strict=False) == Whitelist(
            allowed_new_hosts=["192.0.2.10"],
            allowed_new_macs=["02:00:00:00:00:01"],
            allowed_port_changes=[{"host": "192.0.2.10", "ports": [22], "comment": "kept"}],
            sentinel_max_alerts_per_hour=9,
        )
        warning.assert_called_once()
        assert "clé YAML non hachable ignorée" in warning.call_args.args[0]
        assert path.read_bytes() == original_bytes

    @pytest.mark.parametrize(
        ("explicit", "hosts", "macs", "quota"),
        [
            pytest.param(b"", [], [], 3, id="exact-arena3"),
            pytest.param(
                b"allowed_new_hosts: [10.0.0.10]\n"
                b"allowed_new_macs: ['02:00:00:00:00:01']\n"
                b"sentinel_max_alerts_per_hour: 9\n",
                ["10.0.0.10"], ["02:00:00:00:00:01"], 9,
                id="explicit-root-categories",
            ),
        ],
    )
    def test_arena3_merge_alias_from_port_metadata(self, tmp_path, monkeypatch, explicit, hosts, macs, quota):
        path = tmp_path / "whitelist.yaml"
        original = (
            b"allowed_port_changes:\n"
            b"  - host: 10.0.0.1\n"
            b"    ports: [22]\n"
            b"    meta: &base\n"
            b"      allowed_new_hosts: [10.0.0.99]\n"
            b"      allowed_new_macs: [aa:bb:cc:dd:ee:ff]\n"
            b"      sentinel_max_alerts_per_hour: 99\n"
            b"<<: *base\n"
        ) + explicit
        path.write_bytes(original)

        with pytest.raises(WhitelistError, match="clé de fusion YAML '<<' non autorisée"):
            load_whitelist(path, strict=True)
        assert path.read_bytes() == original

        warning = Mock()
        monkeypatch.setattr("sentinel.whitelist.display", warning)
        assert load_whitelist(path, strict=False) == Whitelist(
            allowed_new_hosts=hosts,
            allowed_new_macs=macs,
            allowed_port_changes=[{
                "host": "10.0.0.1",
                "ports": [22],
                "meta": {
                    "allowed_new_hosts": ["10.0.0.99"],
                    "allowed_new_macs": ["aa:bb:cc:dd:ee:ff"],
                    "sentinel_max_alerts_per_hour": 99,
                },
            }],
            sentinel_max_alerts_per_hour=quota,
        )
        warning.assert_called_once()
        assert "clé de fusion YAML '<<' ignorée" in warning.call_args.args[0]
        assert path.read_bytes() == original

    @pytest.fixture
    def arena4_anchored_merge_value(self, tmp_path):
        path = tmp_path / "whitelist.yaml"
        original = (
            b"mergekey: &m <<\n"
            b"? *m\n"
            b": {allowed_new_hosts: [10.0.0.99]}\n"
            b"allowed_new_hosts: [10.0.0.10]\n"
            b"sentinel_max_alerts_per_hour: 9\n"
        )
        path.write_bytes(original)
        return path, original

    def test_arena4_anchored_merge_value_rejected_in_strict_mode(self, arena4_anchored_merge_value):
        path, original = arena4_anchored_merge_value
        with pytest.raises(WhitelistError, match="valeur de fusion YAML '<<' non autorisée"):
            load_whitelist(path, strict=True)
        assert path.read_bytes() == original

    def test_arena4_anchored_merge_value_ignored_in_tolerant_mode(self, arena4_anchored_merge_value, monkeypatch):
        path, original = arena4_anchored_merge_value
        warning = Mock()
        monkeypatch.setattr("sentinel.whitelist.display", warning)
        assert load_whitelist(path, strict=False) == Whitelist(
            allowed_new_hosts=["10.0.0.10"], sentinel_max_alerts_per_hour=9,
        )
        warning.assert_called_once()
        diagnostic = warning.call_args.args[0]
        assert "valeur de fusion YAML '<<' ignorée" in diagnostic
        assert "clé de fusion YAML '<<' ignorée" in diagnostic
        assert path.read_bytes() == original
