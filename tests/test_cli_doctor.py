"""
tests/test_cli_doctor.py — CLI tests for netlab doctor

TOOL-01 L2: orchestration, display tokens, per-function report and exit codes.

Business logic is mocked. These tests only check orchestration, display
tokens, and exit codes.

Covers:
- doctor exits 0 when the (D-06) environment is ready without enum4linux-ng,
  even when the smb_enum function is INDISPONIBLE.
- doctor exits 1 when Nmap is missing or broken.
- doctor exits 1 when ~/.netlab/ is not usable.
- messages `Environment is ready.` / `Environment is not ready.` preserved.
- function report rendered (`_render_function_report`).
"""

from unittest.mock import patch

from typer.testing import CliRunner

from cli import app
from core.dependencies import DependencyCheck, FunctionCheck

runner = CliRunner()


def _ready_checks() -> list[DependencyCheck]:
    return [
        DependencyCheck(name="python", present=True, version="3.12.3"),
        DependencyCheck(name="nmap", present=True, version="7.94"),
        DependencyCheck(name=".netlab", present=True, version="/tmp/home/.netlab"),
    ]


def _broken_nmap_checks() -> list[DependencyCheck]:
    return [
        DependencyCheck(name="python", present=True, version="3.12.3"),
        DependencyCheck(
            name="nmap",
            present=True,
            version=None,
            probe_returncode=1,
            version_error="GLIBCXX_3.4.32 not found",
        ),
        DependencyCheck(name=".netlab", present=True, version="/tmp/home/.netlab"),
    ]


def test_doctor_exits_zero_when_environment_ready_without_enum4linux():
    with (
        patch("cli.check_environment", return_value=_ready_checks()),
        patch("cli.check_functions", return_value=[]),
        patch("cli.check_optional_tools", return_value=[]),
    ):
        result = runner.invoke(app, ["doctor"])
    assert result.exit_code == 0
    assert "Environment is ready." in result.stdout
    assert "nmap" in result.stdout


def test_doctor_exits_zero_and_shows_smb_indisponible_when_enum4linux_missing():
    checks = [
        DependencyCheck(name="python", present=True, version="3.12.3"),
        DependencyCheck(name="nmap", present=True, version="7.94"),
        DependencyCheck(name="enum4linux-ng", present=False, version=None),
        DependencyCheck(name=".netlab", present=True, version="/tmp/home/.netlab"),
    ]
    function_checks = [
        FunctionCheck(
            name="smb_enum",
            status="INDISPONIBLE",
            reason="enum4linux-ng absent: SMB indisponible (D-06)",
            details=("script=/home/anonymous/enum4linux-ng/enum4linux-ng",),
        ),
    ]
    with (
        patch("cli.check_environment", return_value=checks),
        patch("cli.check_functions", return_value=function_checks),
        patch("cli.check_optional_tools", return_value=[]),
    ):
        result = runner.invoke(app, ["doctor"])
    assert result.exit_code == 0
    assert "INDISPONIBLE" in result.stdout
    assert "smb_enum" in result.stdout


def test_doctor_exits_one_when_tool_missing():
    checks = [
        DependencyCheck(name="python", present=True, version="3.12.3"),
        DependencyCheck(name="nmap", present=False, version=None),
        DependencyCheck(name=".netlab", present=True, version="/tmp/home/.netlab"),
    ]
    with (
        patch("cli.check_environment", return_value=checks),
        patch("cli.check_functions", return_value=[]),
        patch("cli.check_optional_tools", return_value=[]),
    ):
        result = runner.invoke(app, ["doctor"])
    assert result.exit_code == 1
    assert "Environment is not ready." in result.stdout
    assert "nmap" in result.stdout


def test_doctor_exits_one_when_nmap_broken():
    with (
        patch("cli.check_environment", return_value=_broken_nmap_checks()),
        patch("cli.check_functions", return_value=[]),
        patch("cli.check_optional_tools", return_value=[]),
    ):
        result = runner.invoke(app, ["doctor"])
    assert result.exit_code == 1
    assert "Environment is not ready." in result.stdout
    assert "broken" in result.stdout


def test_doctor_exits_one_when_netlab_dir_not_writable():
    checks = [
        DependencyCheck(name="python", present=True, version="3.12.3"),
        DependencyCheck(name="nmap", present=True, version="7.94"),
        DependencyCheck(
            name=".netlab",
            present=False,
            version="/tmp/home/.netlab is not writable: Permission denied",
        ),
    ]
    with (
        patch("cli.check_environment", return_value=checks),
        patch("cli.check_functions", return_value=[]),
        patch("cli.check_optional_tools", return_value=[]),
    ):
        result = runner.invoke(app, ["doctor"])
    assert result.exit_code == 1
    assert "Environment is not ready." in result.stdout
    assert ".netlab" in result.stdout
    assert "not writable" in result.stdout


def test_doctor_renders_function_report():
    with (
        patch("cli.check_environment", return_value=_ready_checks()),
        patch(
            "cli.check_functions",
            return_value=[
                FunctionCheck(
                    name="nmap",
                    status="DISPONIBLE",
                    reason="nmap ok (version 7.94)",
                    details=("version=7.94",),
                ),
            ],
        ),
        patch("cli.check_optional_tools", return_value=[]),
    ):
        result = runner.invoke(app, ["doctor"])
    assert result.exit_code == 0
    assert "Fonctionnalités" in result.stdout
    assert "nmap" in result.stdout
