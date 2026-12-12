"""Lot 4A — C09 obligatoire, `N/A` interdit, isolation verifiee."""

from __future__ import annotations

import os

import pytest

from sxag.harness.controls import c09_isolation
from sxag.harness.result import control_row
from sxag.registry.canonical import BlockedError


def _pytest_evidence(home, *, returncode=0, umask=0o022, virtualenv_active=True):
    return {
        "command": "python -m pytest -q tests/test_target.py",
        "returncode": returncode,
        "home": str(home),
        "umask": umask,
        "virtualenv_active": virtualenv_active,
        "output": "1 passed",
    }


def test_c09_row_cannot_be_na():
    with pytest.raises(BlockedError):
        control_row("C09", "N/A", "lot-4a/C09")


def test_isolation_passes_with_temporary_home(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    previous = os.umask(0o022)
    try:
        checks = c09_isolation.evaluate(
            pytest_result=_pytest_evidence(tmp_path),
            venv_active=True,
        )
    finally:
        os.umask(previous)
    assert checks == {
        "home_defined": True,
        "home_is_temp": True,
        "home_distinct": True,
        "umask_022": True,
        "virtualenv_active": True,
        "targeted_pytest_executed": True,
        "targeted_pytest_passed": True,
        "pytest_home_is_temp": True,
        "pytest_umask_022": True,
        "pytest_virtualenv_active": True,
    }


def test_isolation_fails_on_operator_home(monkeypatch):
    monkeypatch.setenv("HOME", c09_isolation.operator_home())
    previous = os.umask(0o022)
    try:
        checks = c09_isolation.evaluate()
    finally:
        os.umask(previous)
    assert checks["home_distinct"] is False
    assert checks["home_is_temp"] is False


def test_isolation_fails_on_bad_umask(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    previous = os.umask(0o077)
    try:
        checks = c09_isolation.evaluate()
    finally:
        os.umask(previous)
    assert checks["umask_022"] is False


def test_c09_module_never_returns_na():
    row, log = c09_isolation.run("sxag/evidence/lot-4a/test")
    assert row["result"] == "BLOCKED"
    assert row["result"] != "N/A"
    assert any("N/A interdit" in line for line in log)


def test_c09_requires_all_four_facts_from_the_pytest_run(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    previous = os.umask(0o022)
    try:
        checks = c09_isolation.evaluate(
            pytest_result=_pytest_evidence(tmp_path, umask=0o077),
            venv_active=True,
        )
    finally:
        os.umask(previous)
    assert checks["targeted_pytest_passed"] is True
    assert checks["pytest_umask_022"] is False


def test_c09_fails_when_targeted_pytest_fails(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    previous = os.umask(0o022)
    try:
        row, _ = c09_isolation.run(
            pytest_result=_pytest_evidence(tmp_path, returncode=1),
            venv_active=True,
        )
    finally:
        os.umask(previous)
    assert row["result"] == "FAIL"
