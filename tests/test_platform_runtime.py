"""Unit tests for the read-only platform runtime helper (TOOL-01 L1)."""
from __future__ import annotations

import errno
import os
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

import core.platform_runtime as runtime


def linux_status(**overrides):
    values = {
        "Uid": "1000\t1000\t1000\t1000",
        "CapEff": "0000000000000000",
        "CapPrm": "0000000000000000",
        "CapBnd": "00000000a80425fb",
        "CapInh": "0000000000000000",
        "CapAmb": "0000000000000000",
        "NoNewPrivs": "1",
    }
    values.update(overrides)
    return "\n".join(f"{key}: {value}" for key, value in values.items()) + "\n"


def test_platform_family_linux(monkeypatch):
    monkeypatch.setattr(runtime.sys, "platform", "linux")
    monkeypatch.setattr(runtime.os, "name", "posix")
    assert runtime.platform_family() == "linux"


def test_parse_linux_status_all_fields():
    parsed = runtime._parse_linux_status_text(linux_status())
    assert parsed.uids == (1000, 1000, 1000, 1000)
    assert parsed.cap_eff == 0
    assert parsed.cap_bnd == int("a80425fb", 16)
    assert parsed.no_new_privs == 1
    assert parsed.errors == ()


def test_parse_linux_status_missing_and_malformed_fields_are_unknown():
    parsed = runtime._parse_linux_status_text(
        "Uid: 1000 1000\nCapEff: xyz\nNoNewPrivs: 2\n"
    )
    assert parsed.uids is None
    assert parsed.cap_eff is None
    assert parsed.no_new_privs is None
    assert any("malformed Uid" in item for item in parsed.errors)
    assert any("malformed CapEff" in item for item in parsed.errors)
    assert any("malformed NoNewPrivs" in item for item in parsed.errors)


def test_read_linux_status_file_is_read_only_and_reports_absence(tmp_path, monkeypatch):
    monkeypatch.setattr(runtime, "platform_family", lambda: "linux")
    parsed = runtime.read_linux_status(tmp_path / "absent-status")
    assert parsed["uids"] is None
    assert parsed["cap_eff"] is None
    assert parsed["errors"]
    assert list(tmp_path.iterdir()) == []


def test_ping_group_range_parse():
    assert runtime._parse_ping_group_range("1000 2000\n") == (1000, 2000)
    assert runtime._parse_ping_group_range("1 0") is None
    assert runtime._parse_ping_group_range("abc") is None


@pytest.mark.parametrize("xattr_result,expected", [(b"cap-data", True), (b"", False)])
def test_file_capability_presence_is_read_only(monkeypatch, xattr_result, expected):
    monkeypatch.setattr(runtime, "platform_family", lambda: "linux")
    getxattr = Mock(return_value=xattr_result)
    monkeypatch.setattr(runtime.os, "getxattr", getxattr)
    assert runtime.detect_file_capabilities("/usr/bin/nmap") is expected
    getxattr.assert_called_once_with("/usr/bin/nmap", "security.capability")


def test_file_capability_absence_is_false(monkeypatch):
    monkeypatch.setattr(runtime, "platform_family", lambda: "linux")
    error = OSError(errno.ENODATA, "xattr missing")
    monkeypatch.setattr(runtime.os, "getxattr", Mock(side_effect=error))
    assert runtime.detect_file_capabilities("/not/there") is False


def test_file_capability_permission_error_is_unknown(monkeypatch):
    monkeypatch.setattr(runtime, "platform_family", lambda: "linux")
    monkeypatch.setattr(runtime.os, "getxattr", Mock(side_effect=PermissionError()))
    assert runtime.detect_file_capabilities("/not/readable") is None


def test_windows_file_capability_never_calls_getxattr(monkeypatch):
    monkeypatch.setattr(runtime, "platform_family", lambda: "windows")
    getxattr = Mock(side_effect=AssertionError("POSIX getxattr must not be called"))
    monkeypatch.setattr(runtime.os, "getxattr", getxattr, raising=False)
    assert runtime.detect_file_capabilities("C:/Nmap/nmap.exe") is None
    getxattr.assert_not_called()


def test_privilege_snapshot_uses_linux_hints_only(monkeypatch):
    monkeypatch.setattr(runtime, "platform_family", lambda: "linux")
    monkeypatch.setattr(runtime, "_read_linux_status", lambda path: runtime._LinuxStatus(
        (1000, 1000, 1000, 1000), 1, 1, 3, 0, 0, 1, ()
    ))
    monkeypatch.setattr(runtime, "_optional_uid", lambda name: 1000)
    monkeypatch.setattr(runtime, "_read_ping_group_range", lambda: ((1, 0), None))
    monkeypatch.setattr(runtime, "detect_file_capabilities", lambda path: True)
    snap = runtime.privilege_snapshot("/usr/bin/nmap")
    assert snap.uids == (1000, 1000, 1000, 1000)
    assert snap.cap_eff == 1 and snap.cap_bnd == 3
    assert snap.no_new_privs == 1
    assert snap.ping_group_range == (1, 0)
    assert snap.nmap_file_capabilities is True
    assert snap.capabilities_are_indicative_only is True


def test_windows_snapshot_does_not_call_posix_helpers(monkeypatch):
    monkeypatch.setattr(runtime, "platform_family", lambda: "windows")
    monkeypatch.setattr(runtime, "_read_linux_status", Mock(side_effect=AssertionError))
    monkeypatch.setattr(runtime, "_optional_uid", Mock(side_effect=AssertionError))
    monkeypatch.setattr(runtime, "detect_file_capabilities", Mock(side_effect=AssertionError))
    snap = runtime.privilege_snapshot("C:/Nmap/nmap.exe")
    assert snap.platform == "windows"
    assert snap.uid is None and snap.effective_uid is None
    assert snap.cap_eff is None and snap.nmap_file_capabilities is None


def test_linux_tool_env_filters_hazardous_vars_and_preserves_custom_path(monkeypatch, tmp_path):
    monkeypatch.setattr(runtime, "platform_family", lambda: "linux")
    monkeypatch.setattr(runtime, "_preferred_locale", lambda: "C.UTF-8")
    monkeypatch.setattr(runtime, "_resolved_binary_path", lambda binary, env: tmp_path / "bin" / "nmap")
    resolve_home = Mock(return_value=tmp_path / "user-home")
    monkeypatch.setattr("core.storage_paths.resolve_home", resolve_home)
    source = {
        "PATH": f"{tmp_path}/custom:/custom/bin",
        "LD_LIBRARY_PATH": "/unsafe/lib",
        "LD_PRELOAD": "/unsafe/preload.so",
        "PYTHONPATH": "/unsafe/python",
        "PYTHONHOME": "/unsafe/home",
        "SUDO_USER": "alice",
        "SUDO_UID": "1000",
        "TMPDIR": "/tmp/custom",
        "NMAP_PRIVILEGED": "1",
    }
    env = runtime.build_tool_env("nmap", source)
    resolve_home.assert_called_once_with()
    assert env["HOME"] == str(tmp_path / "user-home")
    assert env["PATH"].split(os.pathsep)[:3] == [
        str(tmp_path / "bin"), f"{tmp_path}/custom", "/custom/bin"
    ]
    assert env["TMPDIR"] == "/tmp/custom"
    assert env["LC_ALL"] == "C.UTF-8"
    assert not ({"LD_LIBRARY_PATH", "LD_PRELOAD", "PYTHONPATH", "PYTHONHOME",
                 "SUDO_USER", "SUDO_UID", "NMAP_PRIVILEGED"} & env.keys())


def test_linux_tool_env_resolves_home_before_filtering_sudo(monkeypatch):
    monkeypatch.setattr(runtime, "platform_family", lambda: "linux")
    monkeypatch.setattr(runtime, "_preferred_locale", lambda: "C")
    monkeypatch.setattr(runtime, "_resolved_binary_path", lambda binary, env: None)
    calls = []

    def resolve_home():
        calls.append("resolve")
        # The resolver reads the real parent environment; the child snapshot
        # passed below is only filtered after resolution completes.
        return Path("/home/invoker")

    monkeypatch.setattr("core.storage_paths.resolve_home", resolve_home)
    env = runtime.build_tool_env("nmap", {"PATH": "/usr/bin", "SUDO_USER": "alice"})
    assert calls == ["resolve"]
    assert env["HOME"] == "/home/invoker"
    assert "SUDO_USER" not in env


def test_linux_env_never_activates_nmap_privileged(monkeypatch):
    monkeypatch.setattr(runtime, "platform_family", lambda: "linux")
    monkeypatch.setattr(runtime, "_preferred_locale", lambda: "C")
    monkeypatch.setattr(runtime, "_resolved_binary_path", lambda binary, env: None)
    monkeypatch.setattr("core.storage_paths.resolve_home", lambda: Path("/home/user"))
    env = runtime.build_tool_env("nmap", {"PATH": "/usr/bin"})
    assert "NMAP_PRIVILEGED" not in env


def test_windows_env_preserves_required_system_environment(monkeypatch, tmp_path):
    monkeypatch.setattr(runtime, "platform_family", lambda: "windows")
    binary = tmp_path / "Nmap" / "nmap.exe"
    monkeypatch.setattr(runtime, "_resolved_binary_path", lambda path, env: binary)
    source = {
        "PATH": r"C:\custom;C:\Windows\System32",
        "SystemRoot": r"C:\Windows",
        "WINDIR": r"C:\Windows",
        "SystemDrive": "C:",
        "COMSPEC": r"C:\Windows\System32\cmd.exe",
        "PATHEXT": ".COM;.EXE;.BAT",
        "TEMP": r"C:\Temp",
        "TMP": r"C:\Temp",
        "USERPROFILE": r"C:\Users\alice",
        "LD_PRELOAD": "/must/not/appear",
    }
    env = runtime.build_tool_env(binary, source)
    for key in ("SystemRoot", "WINDIR", "SystemDrive", "COMSPEC", "PATHEXT",
                "TEMP", "TMP", "USERPROFILE"):
        assert env[key] == source[key]
    assert env["PATH"].split(os.pathsep)[0] == str(binary.parent)
    assert "/must/not/appear" not in env.values()


def test_argv_and_stderr_secrets_are_redacted():
    argv = runtime.redact_argv(["nmap", "--token=abc", "--password", "plain", "-sV"])
    assert argv == ("nmap", "--token=[redacted]", "--password", "[redacted]", "-sV")
    assert "very-secret" not in runtime.redact_diagnostic("password=very-secret")
