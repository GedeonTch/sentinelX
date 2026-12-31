"""Tests for the configurable enum4linux-ng user path (TOOL-01).

All tests use an isolated HOME and fake scripts/interpreters. No real scan,
no network traffic and no real ~/.netlab configuration are used.
"""

from __future__ import annotations

import json
import os
import stat
import subprocess
import sys
from pathlib import Path
from unittest.mock import patch

import pytest
import yaml
from typer.testing import CliRunner

import core.dependencies as dependencies
import core.storage_paths as storage_paths
from cli import app

runner = CliRunner()
ROOT = Path(__file__).resolve().parents[1]
HELP_OUTPUT = "ENUM4LINUX - next generation (v1.3.10) -A -oJ"


@pytest.fixture
def isolated_home(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setattr(storage_paths, "resolve_home", lambda: home)
    monkeypatch.setattr(storage_paths, "effective_uid", lambda: os.geteuid())
    monkeypatch.setattr(storage_paths, "is_effective_root", lambda: False)
    monkeypatch.delenv(dependencies.ENUM4LINUX_NG_PYTHON_VAR, raising=False)
    monkeypatch.delenv(dependencies.ENUM4LINUX_NG_SCRIPT_VAR, raising=False)
    real_which = dependencies.shutil.which

    def fake_which(name, *args, **kwargs):
        if name == dependencies.ENUM4LINUX_NG_TOOL_NAME:
            return None
        return real_which(name, *args, **kwargs)

    monkeypatch.setattr(dependencies.shutil, "which", fake_which)
    return home


def _write(path: Path, text: str, mode: int = 0o644) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    path.chmod(mode)
    return path


def _fake_tool(path: Path) -> Path:
    return _write(
        path,
        f"#!/bin/sh\necho \"{HELP_OUTPUT}\"\nexit 0\n",
        mode=0o755,
    )


def _configure_raw(home: Path, content: str) -> Path:
    netlab = home / ".netlab"
    netlab.mkdir(mode=0o700, exist_ok=True)
    config = netlab / "lab_config.yaml"
    config.write_text(content, encoding="utf-8")
    config.chmod(0o600)
    return config


def _set_path(tool: str, path: str):
    return runner.invoke(app, ["tools", "set-path", tool, path])


def _flat(text: str) -> str:
    """Normalize terminal line wrapping before substring assertions."""
    return "".join(text.split())


def test_set_path_absolute_path_is_saved_and_used(isolated_home: Path, tmp_path: Path):
    tool = _fake_tool(tmp_path / "tools" / "enum4linux-ng")
    result = _set_path("enum4linux-ng", str(tool))
    assert result.exit_code == 0, result.stdout
    assert _flat(str(tool)) in _flat(result.stdout)
    assert "AVAILABLE" in result.stdout

    config = isolated_home / ".netlab" / "lab_config.yaml"
    assert config.is_file()
    assert stat.S_IMODE(config.stat().st_mode) == 0o600
    raw = yaml.safe_load(config.read_text(encoding="utf-8"))
    assert raw["tools"]["enum4linux-ng"]["path"] == str(tool)

    resolution = dependencies.inspect_enum4linux_ng()
    assert resolution.status_label == "AVAILABLE"
    assert resolution.source_label == "USER CONFIGURATION"
    assert resolution.effective_path == str(tool)
    command = dependencies.resolve_enum4linux_ng()
    assert command is not None
    assert command.argv == (str(tool),)


def test_set_path_expands_tilde(isolated_home: Path):
    tool = _fake_tool(isolated_home / "enum4linux-ng" / "enum4linux-ng")
    result = _set_path("enum4linux-ng", "~/enum4linux-ng/enum4linux-ng")
    assert result.exit_code == 0, result.stdout
    expected = str(tool.resolve())
    raw = yaml.safe_load(
        (isolated_home / ".netlab" / "lab_config.yaml").read_text(encoding="utf-8")
    )
    assert raw["tools"]["enum4linux-ng"]["path"] == expected
    resolution = dependencies.inspect_enum4linux_ng()
    assert resolution.effective_path == expected
    assert resolution.available is True


def test_configuration_persists_across_process_restart(isolated_home: Path, tmp_path: Path):
    tool = _fake_tool(tmp_path / "tools" / "enum4linux-ng")
    result = _set_path("enum4linux-ng", str(tool))
    assert result.exit_code == 0, result.stdout

    env = dict(os.environ)
    env["HOME"] = str(isolated_home)
    env["PYTHONPATH"] = str(ROOT)
    completed = subprocess.run(
        [sys.executable, str(ROOT / "cli.py"), "tools", "show"],
        capture_output=True, text=True, env=env, cwd=str(ROOT), timeout=30, check=False,
    )
    assert completed.returncode == 0, completed.stderr
    assert "USER CONFIGURATION" in completed.stdout
    assert "AVAILABLE" in completed.stdout
    assert _flat(str(tool)) in _flat(completed.stdout)


def test_user_configuration_has_priority_over_env_and_path(
    isolated_home: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    configured = _fake_tool(tmp_path / "configured" / "enum4linux-ng")
    override_py = _fake_tool(tmp_path / "override" / "python")
    override_script = _write(tmp_path / "override" / "enum4linux-ng", "# script\n")
    path_tool = _fake_tool(tmp_path / "path-bin" / "enum4linux-ng")
    _set_path("enum4linux-ng", str(configured))
    monkeypatch.setenv(dependencies.ENUM4LINUX_NG_PYTHON_VAR, str(override_py))
    monkeypatch.setenv(dependencies.ENUM4LINUX_NG_SCRIPT_VAR, str(override_script))
    monkeypatch.setattr(
        dependencies.shutil, "which",
        lambda name, *a, **k: str(path_tool) if name == "enum4linux-ng" else None,
    )

    resolution = dependencies.inspect_enum4linux_ng()
    assert resolution.source_label == "USER CONFIGURATION"
    assert resolution.effective_path == str(configured)
    command = dependencies.resolve_enum4linux_ng()
    assert command is not None
    assert command.executable == str(configured)
    assert command.source == "user_config"


def test_fallback_to_path_when_not_configured(
    isolated_home: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    path_tool = _fake_tool(tmp_path / "path-bin" / "enum4linux-ng")
    monkeypatch.setattr(
        dependencies.shutil, "which",
        lambda name, *a, **k: str(path_tool) if name == "enum4linux-ng" else None,
    )
    resolution = dependencies.inspect_enum4linux_ng()
    assert resolution.status_label == "AVAILABLE"
    assert resolution.source_label == "PATH"
    assert resolution.effective_path == str(path_tool)
    command = dependencies.resolve_enum4linux_ng()
    assert command is not None
    assert command.executable == str(path_tool)
    assert command.source == "path"


def test_fallback_to_existing_env_override(
    isolated_home: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    interpreter = _fake_tool(tmp_path / "override" / "python")
    script = _write(tmp_path / "override" / "enum4linux-ng", "# script\n")
    path_tool = _fake_tool(tmp_path / "path-bin" / "enum4linux-ng")
    monkeypatch.setattr(
        dependencies.shutil, "which",
        lambda name, *a, **k: str(path_tool) if name == "enum4linux-ng" else None,
    )
    monkeypatch.setenv(dependencies.ENUM4LINUX_NG_PYTHON_VAR, str(interpreter))
    monkeypatch.setenv(dependencies.ENUM4LINUX_NG_SCRIPT_VAR, str(script))

    resolution = dependencies.inspect_enum4linux_ng()
    assert resolution.status_label == "AVAILABLE"
    assert resolution.source_label == "ENVIRONMENT OVERRIDE"
    assert resolution.interpreter == str(interpreter)
    assert resolution.effective_path == str(script)
    command = dependencies.resolve_enum4linux_ng()
    assert command is not None
    assert command.argv == (str(interpreter), str(script))
    assert command.source == "override"


def test_missing_configured_file_is_reported_and_old_config_preserved(
    isolated_home: Path, tmp_path: Path
):
    (isolated_home / ".netlab").mkdir(mode=0o700)
    missing = tmp_path / "absent" / "enum4linux-ng"
    result = _set_path("enum4linux-ng", str(missing))
    assert result.exit_code == 1
    assert "NOT FOUND" in result.stdout
    config = isolated_home / ".netlab" / "lab_config.yaml"
    assert not config.exists()

    valid = _fake_tool(tmp_path / "tools" / "enum4linux-ng")
    assert _set_path("enum4linux-ng", str(valid)).exit_code == 0
    before = config.read_text(encoding="utf-8")
    result = _set_path("enum4linux-ng", str(missing))
    assert result.exit_code == 1
    assert config.read_text(encoding="utf-8") == before
    assert dependencies.inspect_enum4linux_ng().effective_path == str(valid)


def test_configured_missing_file_is_not_silently_replaced(
    isolated_home: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    missing = tmp_path / "absent" / "enum4linux-ng"
    _configure_raw(
        isolated_home,
        f"tools:\n  enum4linux-ng:\n    path: {missing}\n",
    )
    path_tool = _fake_tool(tmp_path / "path-bin" / "enum4linux-ng")
    monkeypatch.setattr(
        dependencies.shutil, "which",
        lambda name, *a, **k: str(path_tool) if name == "enum4linux-ng" else None,
    )
    resolution = dependencies.inspect_enum4linux_ng()
    assert resolution.status_label == "NOT FOUND"
    assert resolution.source_label == "USER CONFIGURATION"
    assert resolution.configured_path == str(missing)
    assert resolution.available is False
    assert dependencies.resolve_enum4linux_ng() is None


def test_non_executable_file_is_not_available(isolated_home: Path, tmp_path: Path):
    plain = _write(tmp_path / "enum4linux-ng.txt", "not executable\n", mode=0o644)
    result = _set_path("enum4linux-ng", str(plain))
    assert result.exit_code == 1
    assert "NOT EXECUTABLE" in result.stdout
    assert not (isolated_home / ".netlab" / "lab_config.yaml").exists()

    _configure_raw(
        isolated_home,
        f"tools:\n  enum4linux-ng:\n    path: {plain}\n",
    )
    resolution = dependencies.inspect_enum4linux_ng()
    assert resolution.status_label == "NOT EXECUTABLE"
    assert resolution.available is False


def test_missing_python_dependency_is_reported(isolated_home: Path, tmp_path: Path):
    script = _write(
        tmp_path / "enum4linux-ng" / "enum4linux-ng.py",
        "#!/usr/bin/env python3\nimport module_that_does_not_exist_tool01\n",
        mode=0o644,
    )
    result = _set_path("enum4linux-ng", str(script))
    assert result.exit_code == 1
    assert "DEPENDENCIES MISSING" in result.stdout
    _configure_raw(
        isolated_home,
        f"tools:\n  enum4linux-ng:\n    path: {script}\n",
    )
    resolution = dependencies.inspect_enum4linux_ng()
    assert resolution.status_label == "DEPENDENCIES MISSING"
    assert dependencies.resolve_enum4linux_ng() is None


def test_bad_interpreter_is_rejected(isolated_home: Path, tmp_path: Path):
    script = _write(
        tmp_path / "enum4linux-ng",
        "#!/nonexistent/python-tool01\nprint('x')\n",
        mode=0o755,
    )
    result = _set_path("enum4linux-ng", str(script))
    assert result.exit_code == 1
    _configure_raw(
        isolated_home,
        f"tools:\n  enum4linux-ng:\n    path: {script}\n",
    )
    resolution = dependencies.inspect_enum4linux_ng()
    assert resolution.status_label == "INVALID"
    assert resolution.available is False


def test_invalid_configuration_is_reported_without_path_fallback(
    isolated_home: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    _configure_raw(isolated_home, "tools:\n  enum4linux-ng:\n    path: ''\n")
    path_tool = _fake_tool(tmp_path / "path-bin" / "enum4linux-ng")
    monkeypatch.setattr(
        dependencies.shutil, "which",
        lambda name, *a, **k: str(path_tool) if name == "enum4linux-ng" else None,
    )
    resolution = dependencies.inspect_enum4linux_ng()
    assert resolution.status_label == "INVALID"
    assert resolution.source_label == "USER CONFIGURATION"
    assert dependencies.resolve_enum4linux_ng() is None

    _configure_raw(isolated_home, "tools: not-a-mapping\n")
    assert dependencies.inspect_enum4linux_ng().status_label == "INVALID"


def test_directory_path_is_rejected(isolated_home: Path, tmp_path: Path):
    directory = tmp_path / "enum4linux-ng"
    directory.mkdir()
    result = _set_path("enum4linux-ng", str(directory))
    assert result.exit_code == 1
    assert "INVALID" in result.stdout
    assert not (isolated_home / ".netlab" / "lab_config.yaml").exists()


def test_python_script_uses_sibling_venv_interpreter(
    isolated_home: Path, tmp_path: Path
):
    base = tmp_path / "enum4linux-ng"
    script = _write(
        base / "enum4linux-ng.py",
        "#!/usr/bin/env python3\nimport module_that_does_not_exist_tool01\n",
        mode=0o755,
    )
    _fake_tool(base / "venv" / "bin" / "python")
    result = _set_path("enum4linux-ng", str(script))
    assert result.exit_code == 0, result.stdout
    resolution = dependencies.inspect_enum4linux_ng()
    assert resolution.status_label == "AVAILABLE"
    assert resolution.effective_path == str(script.resolve())
    assert resolution.interpreter == str((base / "venv" / "bin" / "python").resolve())
    assert resolution.command is not None
    assert resolution.command.argv == (
        resolution.interpreter, resolution.effective_path,
    )
    show = runner.invoke(app, ["tools", "show"])
    assert show.exit_code == 0
    assert "USER CONFIGURATION" in show.stdout
    assert "AVAILABLE" in show.stdout
    assert _flat(str(script.resolve())) in _flat(show.stdout)


def test_doctor_and_smb_enum_share_the_same_resolution(
    isolated_home: Path, tmp_path: Path
):
    tool = _fake_tool(tmp_path / "tools" / "enum4linux-ng")
    assert _set_path("enum4linux-ng", str(tool)).exit_code == 0
    resolution = dependencies.inspect_enum4linux_ng()
    assert resolution.command is not None
    expected_argv = list(resolution.command.argv)

    functions = dependencies.check_functions()
    smb = next(item for item in functions if item.name == "smb_enum")
    assert smb.status == dependencies.FUNCTION_STATUS_DISPONIBLE
    details = dict(item.split("=", 1) for item in smb.details if "=" in item)
    assert details["source"] == "USER CONFIGURATION"
    assert details["path"] == str(tool)

    from detect import smb_enum

    recorded = []

    def fake_run(argv, **kwargs):
        if "--help" in argv:
            return subprocess.CompletedProcess(argv, 0, stdout=HELP_OUTPUT + "\n", stderr="")
        recorded.append(list(argv))
        base = argv[argv.index("-oJ") + 1]
        Path(base + ".json").write_text(json.dumps({}), encoding="utf-8")
        return subprocess.CompletedProcess(argv, 0, stdout="", stderr="")

    with patch("detect.smb_enum.subprocess.run", side_effect=fake_run):
        outcome = smb_enum.run_smb_enum("192.0.2.10", "session-tool01")
    assert outcome == []
    assert len(recorded) == 1
    assert recorded[0][: len(expected_argv)] == expected_argv
    assert recorded[0][-1] == "192.0.2.10"

    checks = [
        dependencies.DependencyCheck(name="python", present=True, version="3.12.3"),
        dependencies.DependencyCheck(name="nmap", present=True, version="7.94"),
        dependencies.DependencyCheck(name=".netlab", present=True, version="/tmp/home/.netlab"),
    ]
    with patch("cli.check_environment", return_value=checks), \
         patch("cli.check_optional_tools", return_value=[]):
        doctor_result = runner.invoke(app, ["doctor"])
    assert doctor_result.exit_code == 0
    assert "[OK] enum4linux-ng" in doctor_result.stdout
    assert "Source : USER CONFIGURATION" in doctor_result.stdout
    assert _flat(str(tool)) in _flat(doctor_result.stdout)
    assert "enum4linux-ng absent" not in doctor_result.stdout


def test_set_path_probes_only_help_without_network(
    isolated_home: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    tool = _write(
        tmp_path / "tools" / "enum4linux-ng",
        "#!/bin/sh\nexit 0\n",
        mode=0o755,
    )
    calls = []

    def fake_run(argv, **kwargs):
        calls.append(list(argv))
        assert kwargs.get("shell") in (None, False)
        return subprocess.CompletedProcess(argv, 0, stdout=HELP_OUTPUT + "\n", stderr="")

    monkeypatch.setattr(dependencies.subprocess, "run", fake_run)
    result = _set_path("enum4linux-ng", str(tool))
    assert result.exit_code == 0, result.stdout
    assert calls
    for argv in calls:
        assert "--help" in argv
        assert "-A" not in argv
        assert "-oJ" not in argv


def test_set_path_preserves_other_configuration(isolated_home: Path, tmp_path: Path):
    _configure_raw(
        isolated_home,
        (
            "sentinel:\n  interval_seconds: 42\n"
            "lab:\n  scope: 192.168.1.0/24\n"
            "tools:\n  other-tool:\n    path: /opt/other\n"
        ),
    )
    tool = _fake_tool(tmp_path / "tools" / "enum4linux-ng")
    result = _set_path("enum4linux-ng", str(tool))
    assert result.exit_code == 0, result.stdout
    config = isolated_home / ".netlab" / "lab_config.yaml"
    raw = yaml.safe_load(config.read_text(encoding="utf-8"))
    assert raw["sentinel"]["interval_seconds"] == 42
    assert raw["lab"]["scope"] == "192.168.1.0/24"
    assert raw["tools"]["other-tool"]["path"] == "/opt/other"
    assert raw["tools"]["enum4linux-ng"]["path"] == str(tool)
    assert stat.S_IMODE(config.stat().st_mode) == 0o600


def test_unknown_tool_is_rejected(isolated_home: Path):
    result = _set_path("nmap", "/usr/bin/nmap")
    assert result.exit_code == 1
    assert "Unknown managed tool" in result.stdout
    assert not (isolated_home / ".netlab" / "lab_config.yaml").exists()
