"""Tests for netlab doctor missing-tool guidance (TOOL-01).

These tests verify the exact text of the guidance messages for each resolver
status, in direct CLI mode and in the REPL dispatch path, and across terminal
widths. No real tool installation, network or ~/.netlab configuration is used.
"""

from __future__ import annotations

from pathlib import Path
from unittest.mock import patch

import pytest
from typer.testing import CliRunner

import cli
import netlab_interactive
from cli import app
from core.dependencies import (
    DependencyCheck,
    Enum4linuxNgCommand,
    Enum4linuxNgResolution,
    STATUS_AVAILABLE,
    STATUS_DEPENDENCIES_MISSING,
    STATUS_INVALID,
    STATUS_NOT_EXECUTABLE,
    STATUS_NOT_FOUND,
)

runner = CliRunner()


def _ready_checks() -> list[DependencyCheck]:
    return [
        DependencyCheck(name="python", present=True, version="3.12.3"),
        DependencyCheck(name="nmap", present=True, version="7.94"),
        DependencyCheck(name=".netlab", present=True, version="/tmp/home/.netlab"),
    ]


def _invoke_doctor(resolution: Enum4linuxNgResolution, *, env=None, width: int = 120):
    invoke_env = {"COLUMNS": str(width), "LINES": "80"}
    if env:
        invoke_env.update(env)
    with patch("cli.check_environment", return_value=_ready_checks()), \
         patch("cli.check_functions", return_value=[]), \
         patch("cli.check_optional_tools", return_value=[]), \
         patch("cli.inspect_enum4linux_ng", return_value=resolution):
        return runner.invoke(app, ["doctor"], env=invoke_env)


def _flat(text: str) -> str:
    return "".join(text.split())


def _not_found() -> Enum4linuxNgResolution:
    return Enum4linuxNgResolution(status=STATUS_NOT_FOUND, source="not_found")


def _not_executable() -> Enum4linuxNgResolution:
    return Enum4linuxNgResolution(
        status=STATUS_NOT_EXECUTABLE,
        source="user_config",
        configured_path="/home/user/enum4linux-ng/enum4linux-ng",
        effective_path="/home/user/enum4linux-ng/enum4linux-ng",
        detail="file is not executable",
    )


def _invalid() -> Enum4linuxNgResolution:
    return Enum4linuxNgResolution(
        status=STATUS_INVALID,
        source="user_config",
        configured_path="/home/user/enum4linux-ng/missing",
        effective_path="/home/user/enum4linux-ng/missing",
        detail="configured path does not exist",
    )


def _dependencies_missing() -> Enum4linuxNgResolution:
    return Enum4linuxNgResolution(
        status=STATUS_DEPENDENCIES_MISSING,
        source="user_config",
        configured_path="/home/user/enum4linux-ng/enum4linux-ng.py",
        effective_path="/home/user/enum4linux-ng/enum4linux-ng.py",
        detail="ModuleNotFoundError: No module named 'impacket'",
    )


def _available() -> Enum4linuxNgResolution:
    return Enum4linuxNgResolution(
        status=STATUS_AVAILABLE,
        source="user_config",
        configured_path="/home/user/enum4linux-ng/enum4linux-ng.py",
        effective_path="/home/user/enum4linux-ng/enum4linux-ng.py",
        interpreter="/home/user/enum4linux-ng/venv/bin/python",
        command=Enum4linuxNgCommand(
            executable="/home/user/enum4linux-ng/venv/bin/python",
            leading_args=("/home/user/enum4linux-ng/enum4linux-ng.py",),
            source="user_config",
        ),
        detail="",
    )


def test_not_found_shows_set_path_command_and_status_header():
    result = _invoke_doctor(_not_found())
    assert result.exit_code == 0
    out = result.stdout
    assert "[KO] enum4linux-ng — NOT FOUND" in out
    assert "netlab tools set-path enum4linux-ng /chemin/vers/enum4linux-ng.py" in out
    assert "Puis relance :" in out
    assert "netlab doctor" in out
    assert "déclare un outil déjà installé" in out
    assert "elle ne l'installe pas" in out
    assert "DOMAIN" not in out


def test_not_found_shows_tilde_example_path():
    result = _invoke_doctor(_not_found())
    out = result.stdout
    assert "Exemple :" in out
    assert "netlab tools set-path enum4linux-ng ~/enum4linux-ng/enum4linux-ng.py" in out


def test_not_executable_message_mentions_permissions_and_alternative_launcher():
    result = _invoke_doctor(_not_executable())
    out = result.stdout
    assert "[KO] enum4linux-ng — NOT EXECUTABLE" in out
    assert "n'est pas exécutable" in out
    assert "ne modifie pas les permissions" in out
    assert "autre launcher exécutable" in out
    assert "netlab tools set-path enum4linux-ng ~/enum4linux-ng/enum4linux-ng.py" in out
    # The rejected non-executable launcher is not suggested again.
    assert "set-path enum4linux-ng /home/user/enum4linux-ng/enum4linux-ng " not in out
    assert "/chemin/vers/enum4linux-ng.py" not in out


def test_non_executable_python_script_does_not_suggest_same_file():
    resolution = Enum4linuxNgResolution(
        status=STATUS_NOT_EXECUTABLE,
        source="user_config",
        configured_path="/home/user/enum4linux-ng/enum4linux-ng.py",
        effective_path="/home/user/enum4linux-ng/enum4linux-ng.py",
        detail="file is not executable",
    )
    result = _invoke_doctor(resolution)
    out = result.stdout
    assert "netlab tools set-path enum4linux-ng /chemin/vers/enum4linux-ng.py" in out
    assert "set-path enum4linux-ng /home/user/enum4linux-ng/enum4linux-ng.py" not in out


def test_invalid_message_explains_invalid_path_and_replacement():
    result = _invoke_doctor(_invalid())
    out = result.stdout
    assert "[KO] enum4linux-ng — INVALID" in out
    assert "Chemin configuré invalide" in out
    assert "netlab tools set-path enum4linux-ng /chemin/vers/enum4linux-ng.py" in out
    assert "déclare un outil déjà installé" in out
    assert "~/enum4linux-ng/enum4linux-ng.py" not in out


def test_dependencies_missing_message_lists_dependency_and_no_install_claim():
    result = _invoke_doctor(_dependencies_missing())
    out = result.stdout
    assert "[KO] enum4linux-ng — DEPENDENCIES MISSING" in out
    assert "Dépendances Python manquantes" in out
    assert "ModuleNotFoundError: No module named 'impacket'" in out
    assert "netlab tools set-path ne télécharge ni n'installe aucune dépendance" in out
    assert "netlab tools set-path enum4linux-ng" not in out


def test_available_shows_no_corrective_guidance():
    result = _invoke_doctor(_available())
    out = result.stdout
    assert result.exit_code == 0
    assert "[OK] enum4linux-ng" in out
    assert "AVAILABLE" in out
    assert "tools set-path" not in out
    assert "Puis relance" not in out
    assert "déjà installé" not in out


def test_messages_are_consistent_in_direct_cli_and_repl_dispatch():
    resolution = _not_found()
    direct = _invoke_doctor(resolution)
    assert direct.exit_code == 0
    repl_stdout = []

    def fake_app(args=None, **kwargs):
        result = _invoke_doctor(resolution)
        repl_stdout.append(result.stdout)

    with patch.object(cli, "app", side_effect=fake_app):
        netlab_interactive._dispatch_direct(["doctor"])
    assert repl_stdout
    for expected in (
        "[KO] enum4linux-ng — NOT FOUND",
        "netlab tools set-path enum4linux-ng /chemin/vers/enum4linux-ng.py",
        "netlab tools set-path enum4linux-ng ~/enum4linux-ng/enum4linux-ng.py",
        "Puis relance :",
        "  netlab doctor",
    ):
        assert expected in direct.stdout
        assert expected in repl_stdout[0]


@pytest.mark.parametrize("width", (80, 120, 160))
def test_guidance_is_readable_at_terminal_widths(width: int):
    result = _invoke_doctor(_not_found(), width=width)
    assert result.exit_code == 0
    out = result.stdout
    assert "[KO] enum4linux-ng — NOT FOUND" in out
    assert "netlab tools set-path enum4linux-ng /chemin/vers/enum4linux-ng.py" in out
    assert "netlab tools set-path enum4linux-ng ~/enum4linux-ng/enum4linux-ng.py" in out
    assert "netlab doctor" in out
    # The command lines are not broken across lines at any tested width.
    for line in (
        "netlab tools set-path enum4linux-ng /chemin/vers/enum4linux-ng.py",
        "netlab tools set-path enum4linux-ng ~/enum4linux-ng/enum4linux-ng.py",
    ):
        assert line in out


def test_redirected_output_contains_guidance_without_ansi_escape():
    result = _invoke_doctor(_not_found(), env={"NO_COLOR": "1", "TERM": "dumb"})
    out = result.stdout
    assert "[KO] enum4linux-ng — NOT FOUND" in out
    assert "netlab tools set-path enum4linux-ng /chemin/vers/enum4linux-ng.py" in out
    assert "\x1b[" not in out


def test_existing_doctor_tests_compatibility_markers():
    """The legacy doctor wording remains available for AVAILABLE checks."""
    result = _invoke_doctor(_available())
    assert "[OK] enum4linux-ng" in result.stdout
    assert "Source : USER CONFIGURATION" in result.stdout
    assert _flat("/home/user/enum4linux-ng/enum4linux-ng.py") in _flat(result.stdout)
    assert "enum4linux-ng absent" not in result.stdout
