"""SCAN-SUDO-01 — targeted sudo for privileged Nmap operations.

Covers the common mechanism (core/nmap_privileges.py), its use by UDP, OS
detection and TCP SYN, the explicit failure modes, and the policies that must
stay unchanged (root scan refusal, DEC-05 creds refusal, user-owned storage).
"""

import re
import subprocess

import pytest
from typer.testing import CliRunner

from core import nmap_privileges, storage_paths, user_paths
from core.nmap_privileges import (
    PRIVILEGED_NMAP_NOTICE,
    SudoUnavailable,
    build_nmap_command,
    flags_require_privileges,
)
from detect.tcp_scan import TcpScanFailed, _run_nmap_tcp, tcp_scan
from detect.udp_scan import UdpScanFailed, _run_nmap_udp, udp_scan
from recon.device_fingerprint import _run_nmap_os, _run_nmap_ping

EMPTY_XML = '<?xml version="1.0"?><nmaprun></nmaprun>'

_ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")


def _plain(text):
    """Strip Rich ANSI styling so text assertions are colour-independent."""
    return _ANSI_RE.sub("", text)


@pytest.fixture
def linux_non_root(monkeypatch):
    """Force the Linux non-root branch deterministically, whatever the host."""
    monkeypatch.setattr(nmap_privileges, "is_linux", lambda: True)
    monkeypatch.setattr(nmap_privileges, "effective_uid", lambda: 1000)
    monkeypatch.setattr(
        nmap_privileges.shutil,
        "which",
        lambda name: "/usr/bin/sudo" if name == "sudo" else None,
    )


@pytest.fixture
def no_sudo(monkeypatch):
    monkeypatch.setattr(nmap_privileges, "is_linux", lambda: True)
    monkeypatch.setattr(nmap_privileges, "effective_uid", lambda: 1000)
    monkeypatch.setattr(nmap_privileges.shutil, "which", lambda name: None)


def _completed(code=0, stdout=EMPTY_XML, stderr=""):
    return subprocess.CompletedProcess(
        args=["nmap"], returncode=code, stdout=stdout, stderr=stderr
    )


def _capture_run(monkeypatch, target, result=None):
    """Replace a runner's process call and record the argv it received."""
    calls = []

    def fake_run(cmd, *args, **kwargs):
        calls.append((cmd, args, kwargs))
        return result if result is not None else _completed()

    monkeypatch.setattr(target, fake_run)
    return calls


# ---------------------------------------------------------------------------
# Common mechanism
# ---------------------------------------------------------------------------

class TestBuildNmapCommand:
    def test_ordinary_command_is_not_prefixed(self, linux_non_root):
        cmd = ["nmap", "-sV", "-oX", "-", "192.0.2.10"]
        assert build_nmap_command(cmd, privileged=False) == cmd

    def test_privileged_command_is_prefixed_on_linux_non_root(self, linux_non_root):
        cmd = ["nmap", "-sU", "-oX", "-", "192.0.2.10"]
        built = build_nmap_command(cmd, privileged=True)
        assert built[0].endswith("sudo")
        assert built[1:] == cmd
        assert "-E" not in built

    def test_non_linux_is_unchanged(self, monkeypatch):
        monkeypatch.setattr(nmap_privileges, "is_linux", lambda: False)
        monkeypatch.setattr(nmap_privileges, "effective_uid", lambda: 1000)
        cmd = ["nmap", "-O", "-oX", "-", "192.0.2.10"]
        assert build_nmap_command(cmd, privileged=True) == cmd

    def test_root_does_not_use_sudo(self, monkeypatch):
        monkeypatch.setattr(nmap_privileges, "is_linux", lambda: True)
        monkeypatch.setattr(nmap_privileges, "effective_uid", lambda: 0)
        cmd = ["nmap", "-O", "-oX", "-", "192.0.2.10"]
        assert build_nmap_command(cmd, privileged=True) == cmd

    def test_non_nmap_command_is_refused(self, linux_non_root):
        with pytest.raises(ValueError):
            build_nmap_command(["python3", "-c", "print(1)"], privileged=True)

    def test_flags_requiring_privileges(self):
        assert flags_require_privileges(["-sS", "-sV", "-T2"])
        assert flags_require_privileges(["-sU"])
        assert flags_require_privileges(["-O", "--osscan-guess"])
        assert not flags_require_privileges(["-sV", "-T3"])

    def test_notice_required_only_on_linux_non_root(self, linux_non_root):
        assert nmap_privileges.privilege_notice_required() is True

    def test_notice_not_required_when_root(self, monkeypatch):
        monkeypatch.setattr(nmap_privileges, "is_linux", lambda: True)
        monkeypatch.setattr(nmap_privileges, "effective_uid", lambda: 0)
        assert nmap_privileges.privilege_notice_required() is False

    def test_notice_not_required_when_not_linux(self, monkeypatch):
        monkeypatch.setattr(nmap_privileges, "is_linux", lambda: False)
        monkeypatch.setattr(nmap_privileges, "effective_uid", lambda: 1000)
        assert nmap_privileges.privilege_notice_required() is False


# ---------------------------------------------------------------------------
# Privileged Nmap operations use sudo; ordinary ones do not
# ---------------------------------------------------------------------------

class TestPrivilegedOperations:
    def test_udp_scan_uses_sudo(self, linux_non_root, monkeypatch):
        calls = _capture_run(monkeypatch, "detect.udp_scan.subprocess.run")
        assert _run_nmap_udp("192.0.2.10", "normal", "161") == EMPTY_XML
        cmd, _args, kwargs = calls[0]
        assert cmd[0].endswith("sudo")
        assert cmd[1] == "nmap"
        assert "-sU" in cmd
        assert "shell" not in kwargs

    def test_os_detection_uses_sudo(self, linux_non_root, monkeypatch):
        calls = _capture_run(monkeypatch, "recon.device_fingerprint.run_process")
        assert _run_nmap_os("192.0.2.10") == EMPTY_XML
        cmd, _args, _kwargs = calls[0]
        assert cmd[0].endswith("sudo")
        assert cmd[1] == "nmap"
        assert "-O" in cmd

    def test_stealth_tcp_profile_uses_sudo(self, linux_non_root, monkeypatch):
        calls = _capture_run(monkeypatch, "detect.tcp_scan.run_process")
        assert _run_nmap_tcp("192.0.2.10", "stealth", "22,80") == EMPTY_XML
        cmd, _args, _kwargs = calls[0]
        assert cmd[0].endswith("sudo")
        assert cmd[1] == "nmap"
        assert "-sS" in cmd

    @pytest.mark.parametrize("profile", ["normal", "aggressive"])
    def test_ordinary_tcp_profiles_do_not_use_sudo(self, linux_non_root, monkeypatch, profile):
        calls = _capture_run(monkeypatch, "detect.tcp_scan.run_process")
        assert _run_nmap_tcp("192.0.2.10", profile, "22,80") == EMPTY_XML
        cmd, _args, _kwargs = calls[0]
        assert cmd[0] == "nmap"
        assert "sudo" not in cmd

    def test_ping_discovery_does_not_use_sudo(self, linux_non_root, monkeypatch):
        calls = _capture_run(monkeypatch, "recon.device_fingerprint.run_process")
        assert _run_nmap_ping("192.0.2.0/24") == EMPTY_XML
        cmd, _args, _kwargs = calls[0]
        assert cmd[0] == "nmap"
        assert "sudo" not in cmd


# ---------------------------------------------------------------------------
# Failure modes: never a fake positive result
# ---------------------------------------------------------------------------

class TestPrivilegeFailures:
    def test_missing_sudo_is_an_explicit_failure(self, no_sudo):
        with pytest.raises(SudoUnavailable) as exc:
            build_nmap_command(["nmap", "-sU"], privileged=True)
        assert "sudo" in str(exc.value)

    def test_missing_sudo_udp_returns_none_without_running_nmap(self, no_sudo, monkeypatch):
        monkeypatch.setattr(
            "detect.udp_scan.subprocess.run",
            lambda *a, **k: pytest.fail("nmap must not run without sudo"),
        )
        assert _run_nmap_udp("192.0.2.10", "normal", "161") is None

    def test_missing_sudo_os_returns_none(self, no_sudo):
        assert _run_nmap_os("192.0.2.10") is None

    def test_missing_sudo_stealth_tcp_returns_none(self, no_sudo):
        assert _run_nmap_tcp("192.0.2.10", "stealth", "22,80") is None

    def test_udp_auth_failure_is_not_an_empty_success(self, linux_non_root, monkeypatch):
        monkeypatch.setattr(
            "detect.udp_scan.subprocess.run",
            lambda *a, **k: _completed(
                code=1, stderr="sudo: a password is required"
            ),
        )
        assert _run_nmap_udp("192.0.2.10", "normal", "161") is None
        with pytest.raises(UdpScanFailed):
            udp_scan("192.0.2.10", "session-test", auto_confirm=True)

    def test_udp_without_terminal_is_not_an_empty_success(self, linux_non_root, monkeypatch):
        monkeypatch.setattr(
            "detect.udp_scan.subprocess.run",
            lambda *a, **k: _completed(
                code=1,
                stderr="sudo: a terminal is required to read the password",
            ),
        )
        with pytest.raises(UdpScanFailed):
            udp_scan("192.0.2.10", "session-test", auto_confirm=True)

    def test_stealth_tcp_auth_failure_fails_the_scan(self, linux_non_root, monkeypatch):
        monkeypatch.setattr(
            "detect.tcp_scan.run_process",
            lambda *a, **k: _completed(code=1, stderr="sudo: a password is required"),
        )
        assert _run_nmap_tcp("192.0.2.10", "stealth", "22,80", strict=True) is None
        with pytest.raises(TcpScanFailed):
            tcp_scan(
                "192.0.2.10", "session-test",
                profile="stealth", auto_confirm=True,
            )

    def test_os_auth_failure_is_not_a_successful_fingerprint(
        self, linux_non_root, monkeypatch
    ):
        monkeypatch.setattr(
            "recon.device_fingerprint.run_process",
            lambda *a, **k: _completed(code=1, stderr="sudo: a password is required"),
        )
        assert _run_nmap_os("192.0.2.10") is None


# ---------------------------------------------------------------------------
# stdout / stderr / timeout / argv preserved
# ---------------------------------------------------------------------------

class TestProcessContractPreserved:
    def test_sudo_run_returns_stdout_xml_unchanged(self, linux_non_root, monkeypatch):
        xml = '<nmaprun><host><status state="up"/></host></nmaprun>'
        monkeypatch.setattr(
            "detect.udp_scan.subprocess.run",
            lambda *a, **k: _completed(stdout=xml),
        )
        assert _run_nmap_udp("192.0.2.10", "normal", "161") == xml

    def test_arguments_stay_a_list_and_timeout_is_kept(self, linux_non_root, monkeypatch):
        calls = _capture_run(monkeypatch, "detect.udp_scan.subprocess.run")
        _run_nmap_udp("192.0.2.10", "normal", "161")
        cmd, _args, kwargs = calls[0]
        assert isinstance(cmd, list)
        assert kwargs["timeout"] == 600
        assert kwargs["capture_output"] is True
        assert kwargs["text"] is True

    def test_stderr_is_still_reported_on_failure(self, linux_non_root, monkeypatch, capsys):
        monkeypatch.setattr(
            "detect.udp_scan.subprocess.run",
            lambda *a, **k: _completed(code=1, stderr="sudo: authentication failed"),
        )
        assert _run_nmap_udp("192.0.2.10", "normal", "161") is None
        assert "authentication failed" in capsys.readouterr().out

    def test_timeout_remains_a_failure(self, linux_non_root, monkeypatch):
        def timeout(*args, **kwargs):
            raise subprocess.TimeoutExpired("sudo", 600)

        monkeypatch.setattr("detect.udp_scan.subprocess.run", timeout)
        assert _run_nmap_udp("192.0.2.10", "normal", "161") is None


# ---------------------------------------------------------------------------
# Policies that must not change
# ---------------------------------------------------------------------------

class TestPoliciesUnchanged:
    def test_sudo_netlab_scan_is_still_refused(self, monkeypatch):
        monkeypatch.setattr(storage_paths, "is_effective_root", lambda: True)
        from cli import app

        result = CliRunner().invoke(
            app, ["scan", "--target", "192.0.2.10", "--yes"]
        )
        assert result.exit_code == 1
        assert "privilèges root" in result.output

    def test_scans_and_persistence_keep_user_storage_identity(self, linux_non_root):
        # Storage identity is read from the process, never from sudo metadata.
        before = storage_paths.effective_uid()
        build_nmap_command(
            ["nmap", "-sU", "-oX", "-", "192.0.2.10"], privileged=True
        )
        assert storage_paths.effective_uid() == before

    def test_creds_are_still_refused_under_root(self, monkeypatch):
        monkeypatch.setattr(user_paths, "is_effective_root", lambda: True)
        with pytest.raises(user_paths.CredentialPrivilegeError):
            user_paths.require_unprivileged_credentials()


# ---------------------------------------------------------------------------
# CLI warning at scan start
# ---------------------------------------------------------------------------

class TestScanWarning:
    def test_warning_is_displayed_on_linux_non_root(self, monkeypatch):
        import cli

        monkeypatch.setattr(cli, "privilege_notice_required", lambda: True)
        result = CliRunner().invoke(
            cli.app, ["scan", "--target", "192.0.2.10"], input="n\n"
        )
        output = _plain(result.output)
        compact = " ".join(output.split())
        assert "UDP (-sU)" in compact
        assert "Ne lancez pas sudo netlab scan" in compact
        assert " ".join(PRIVILEGED_NMAP_NOTICE.split()) in compact

    def test_warning_is_absent_when_root_or_not_linux(self, monkeypatch):
        import cli

        monkeypatch.setattr(cli, "privilege_notice_required", lambda: False)
        result = CliRunner().invoke(
            cli.app, ["scan", "--target", "192.0.2.10"], input="n\n"
        )
        assert "Ne lancez pas sudo netlab scan" not in _plain(result.output)
