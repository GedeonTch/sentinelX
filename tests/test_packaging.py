"""Packaging and user-configuration contract tests (Ticket A).

These tests never touch the real ~/.netlab directory, network or SQLite.
"""

from __future__ import annotations

import os
import stat
import tomllib
from importlib.resources import files
from pathlib import Path

import pytest

import cli
import core.risk_scorer as risk_scorer
import core.storage_paths as storage
import sentinel.sentinel_manager as sentinel_manager


ROOT = Path(__file__).resolve().parent.parent


def test_pyproject_declares_scripts_modules_data_and_dev_extra():
    data = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    project = data["project"]
    assert project["scripts"]["sentinel"] == "sentinel.command:main"
    assert project["scripts"]["sentinelx-netlab"] == "netlab_command:main"
    assert data["tool"]["setuptools"]["py-modules"] == [
        "cli", "netlab_command", "netlab_interactive",
    ]
    assert "config.yaml" in data["tool"]["setuptools"]["package-data"]["knowledge"]
    assert project["optional-dependencies"]["dev"] == ["pytest>=8.0"]


def test_requirements_exclude_pytest_and_cap_typer():
    lines = [
        line.strip()
        for line in (ROOT / "requirements.txt").read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.strip().startswith("#")
    ]
    assert "typer>=0.12,<0.30" in lines
    assert all(not line.startswith("pytest") for line in lines)


def test_packaged_config_is_readable_via_importlib_resources():
    text = files("knowledge").joinpath("config.yaml").read_text(encoding="utf-8")
    assert "scoring:" in text
    assert not (ROOT / "config.yaml").exists()


def test_storage_paths_expose_lab_config_and_history_without_creating(monkeypatch, tmp_path):
    monkeypatch.setattr(storage, "resolve_home", lambda: tmp_path)
    home = tmp_path / ".netlab"
    assert storage.lab_config_path() == home / "lab_config.yaml"
    assert storage.cli_history_path() == home / "cli_history"
    assert not home.exists()


@pytest.fixture
def isolated_user(monkeypatch, tmp_path):
    monkeypatch.setattr(storage, "resolve_home", lambda: tmp_path)
    monkeypatch.setattr(storage, "effective_uid", lambda: os.geteuid())
    monkeypatch.setattr(storage, "is_effective_root", lambda: False)
    return tmp_path


def test_write_config_targets_user_home_and_preserves_other_sections(isolated_user, monkeypatch):
    monkeypatch.chdir(ROOT)
    packaged_before = (ROOT / "knowledge" / "config.yaml").read_bytes()
    home = isolated_user / ".netlab"
    home.mkdir(mode=0o700)
    preexisting = home / "lab_config.yaml"
    preexisting.write_text(
        "sentinel:\n  interval_seconds: 42\nlab:\n  scope: old\n",
        encoding="utf-8",
    )

    cli._write_config("lab.scope", "192.168.1.0/24")

    assert cli._read_config() == {"scope": "old", "lab.scope": "192.168.1.0/24"}
    import yaml
    raw = yaml.safe_load(preexisting.read_text(encoding="utf-8"))
    assert raw["sentinel"]["interval_seconds"] == 42
    assert raw["lab"]["lab.scope"] == "192.168.1.0/24"
    assert stat.S_IMODE(preexisting.stat().st_mode) == 0o600
    assert (ROOT / "knowledge" / "config.yaml").read_bytes() == packaged_before
    assert not (ROOT / "config.yaml").exists()


def test_read_config_returns_empty_when_user_file_absent(isolated_user):
    assert cli._read_config() == {}
    assert not (isolated_user / ".netlab").exists()


def test_write_config_refused_under_root(monkeypatch, tmp_path):
    monkeypatch.setattr(storage, "resolve_home", lambda: tmp_path)
    monkeypatch.setattr(storage, "is_effective_root", lambda: True)
    with pytest.raises(storage.RootOperationRefused):
        cli._write_config("scope", "192.168.1.0/24")
    assert not (tmp_path / ".netlab").exists()


def test_config_helpers_refuse_symlink(isolated_user):
    home = isolated_user / ".netlab"
    home.mkdir(mode=0o700)
    target = isolated_user / "outside.yaml"
    target.write_text("lab: {scope: outside}\n", encoding="utf-8")
    (home / "lab_config.yaml").symlink_to(target)
    assert cli._read_config() == {}
    with pytest.raises(storage.StoragePermissionError):
        cli._write_config("scope", "192.168.1.0/24")
    assert "outside" in target.read_text(encoding="utf-8")


def test_risk_scorer_and_sentinel_interval_read_packaged_resource():
    config = risk_scorer._load_config()
    assert config["base_severity"]["high"] == 70
    assert config["exposure_factor"]["external"] == 1.15
    assert sentinel_manager._load_interval() == 60
    assert os.path.basename(files("knowledge").joinpath("config.yaml").name) == "config.yaml"
