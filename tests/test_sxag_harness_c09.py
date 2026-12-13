"""Lot 4A — C09 obligatoire, `N/A` interdit, isolation verifiee depuis l'enfant.

Les cas simules construisent explicitement un lancement ET sa preuve via
`sxag.harness.c09_probe.compute_mac` : ils testent la logique de verification,
pas le runner. Aucun dict transmis sans contexte de lancement ne peut produire
`PASS`. Les cas reels passent par `runner.launch_targeted_pytest` (processus
enfant veritable).
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

from sxag.harness import c09_probe
from sxag.harness.controls import c09_isolation
from sxag.harness.controls.c09_isolation import (
    PYTEST_FIXED_ARGS,
    TARGETED_TESTS,
    pytest_command,
)
from sxag.harness.result import control_row
from sxag.registry.canonical import BlockedError


def _proof_payload(home, *, collected=None, umask=0o022, exit_code=0, **overrides):
    payload = {
        "magic": c09_probe.PROOF_MAGIC,
        "version": c09_probe.PAYLOAD_VERSION,
        "run_id": "rid-test",
        "harness_pid": os.getpid(),
        "pytest_pid": os.getpid() + 1,
        "pytest_ppid": os.getpid(),
        "pytest_uid": os.getuid(),
        "home": str(home),
        "umask": umask,
        "executable": sys.executable,
        "prefix": sys.prefix,
        "base_prefix": sys.base_prefix,
        "cwd": os.getcwd(),
        "collected": collected or ["%s::test_simulated" % name for name in TARGETED_TESTS],
        "outcome": {"passed": len(TARGETED_TESTS), "failed": 0, "skipped": 0, "errors": 0},
        "pytest_exit_code": exit_code,
        "pytest_args": list(PYTEST_FIXED_ARGS) + list(TARGETED_TESTS),
    }
    payload.update(overrides)
    return payload


def _simulated_evidence(home, nonce, *, payload=None, returncode=0):
    payload = payload or _proof_payload(home)
    return {
        "command": pytest_command(sys.executable),
        "returncode": returncode,
        "output": "6 passed",
        "child_pid": payload["pytest_pid"],
        "proof": {"payload": payload, "mac": c09_probe.compute_mac(payload, nonce)},
    }


def _simulated_launch(home, nonce, *, run_id="rid-test", launcher_pid=None, cwd=None):
    return {
        "run_id": run_id,
        "nonce": nonce,
        "launcher_pid": launcher_pid if launcher_pid is not None else os.getpid(),
        "executable": sys.executable,
        "prefix": sys.prefix,
        "home": str(home),
        "cwd": cwd or os.getcwd(),
    }


def test_c09_row_cannot_be_na():
    with pytest.raises(BlockedError):
        control_row("C09", "N/A", "lot-4a/C09")


def test_isolation_passes_with_bound_evidence(tmp_path, monkeypatch):
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    nonce = "a" * 64
    evidence = _simulated_evidence(home, nonce)
    launch = _simulated_launch(home, nonce)
    previous = os.umask(0o022)
    try:
        checks = c09_isolation.evaluate(str(home), pytest_result=evidence, launch=launch, venv_active=True)
    finally:
        os.umask(previous)
    assert checks == {
        "home_defined": True,
        "home_is_temp": True,
        "home_distinct": True,
        "umask_022": True,
        "virtualenv_active": True,
        "evidence_complete": True,
        "evidence_bound": True,
        "pytest_command_exact": True,
        "pytest_tests_exact": True,
        "pytest_home_is_temp": True,
        "pytest_umask_022": True,
        "pytest_virtualenv_active": True,
        "targeted_pytest_executed": True,
        "targeted_pytest_passed": True,
    }


def test_unbound_pytest_result_can_never_pass(tmp_path, monkeypatch):
    """Un dict sans contexte de lancement n'est jamais une preuve reelle."""
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    evidence = _simulated_evidence(home, "a" * 64)
    previous = os.umask(0o022)
    try:
        checks = c09_isolation.evaluate(str(home), pytest_result=evidence, venv_active=True)
        row, _ = c09_isolation.run("sxag/evidence/lot-4a/test", pytest_result=evidence, venv_active=True)
    finally:
        os.umask(previous)
    assert checks["evidence_complete"] is False
    assert checks["evidence_bound"] is False
    assert checks["targeted_pytest_executed"] is False
    assert row["result"] == "BLOCKED"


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


def test_c09_rejects_nonconforming_command(tmp_path):
    home = tmp_path / "home"
    home.mkdir()
    nonce = "b" * 64
    evidence = _simulated_evidence(home, nonce)
    evidence["command"] = [sys.executable, "-m", "pytest", "-q", "tests/test_target.py"]
    launch = _simulated_launch(home, nonce)
    row, _ = c09_isolation.run(
        "x", pytest_result=evidence, launch=launch, venv_active=True, home=str(home)
    )
    assert row["result"] == "FAIL"


def test_c09_rejects_different_test_list(tmp_path):
    home = tmp_path / "home"
    home.mkdir()
    nonce = "c" * 64
    payload = _proof_payload(
        home,
        pytest_args=list(PYTEST_FIXED_ARGS) + ["tests/test_other_target.py"],
        collected=["tests/test_other_target.py::test_x"],
        outcome={"passed": 1, "failed": 0, "skipped": 0, "errors": 0},
    )
    evidence = _simulated_evidence(home, nonce, payload=payload)
    launch = _simulated_launch(home, nonce)
    row, _ = c09_isolation.run(
        "x", pytest_result=evidence, launch=launch, venv_active=True, home=str(home)
    )
    assert row["result"] == "FAIL"


def test_c09_rejects_different_home(tmp_path):
    home = tmp_path / "home"
    home.mkdir()
    nonce = "d" * 64
    payload = _proof_payload(home)
    payload["home"] = "/root"
    evidence = _simulated_evidence(home, nonce, payload=payload)
    launch = _simulated_launch(home, nonce)
    row, _ = c09_isolation.run(
        "x", pytest_result=evidence, launch=launch, venv_active=True, home=str(home)
    )
    assert row["result"] == "FAIL"


def test_c09_rejects_wrong_child_umask(tmp_path):
    home = tmp_path / "home"
    home.mkdir()
    nonce = "e" * 64
    payload = _proof_payload(home, umask=0o077)
    evidence = _simulated_evidence(home, nonce, payload=payload)
    launch = _simulated_launch(home, nonce)
    row, _ = c09_isolation.run(
        "x", pytest_result=evidence, launch=launch, venv_active=True, home=str(home)
    )
    assert row["result"] == "FAIL"


def test_c09_rejects_child_without_virtualenv(tmp_path):
    home = tmp_path / "home"
    home.mkdir()
    nonce = "f" * 64
    payload = _proof_payload(home, prefix=sys.base_prefix)
    evidence = _simulated_evidence(home, nonce, payload=payload)
    launch = _simulated_launch(home, nonce)
    row, _ = c09_isolation.run(
        "x", pytest_result=evidence, launch=launch, venv_active=True, home=str(home)
    )
    assert row["result"] == "FAIL"


def test_c09_rejects_evidence_from_another_launch(tmp_path):
    """Nonce, run_id ou pids d'un autre lancement : preuve rejetee."""
    home = tmp_path / "home"
    home.mkdir()
    nonce = "1" * 64
    evidence = _simulated_evidence(home, nonce)
    other_nonce = "2" * 64
    row, _ = c09_isolation.run(
        "x", pytest_result=evidence, launch=_simulated_launch(home, other_nonce), venv_active=True,
        home=str(home),
    )
    assert row["result"] == "BLOCKED"
    other_pid = dict(_simulated_launch(home, nonce), launcher_pid=os.getpid() + 7)
    row, _ = c09_isolation.run(
        "x", pytest_result=evidence, launch=other_pid, venv_active=True, home=str(home)
    )
    assert row["result"] == "BLOCKED"


def test_c09_fails_when_targeted_pytest_fails(tmp_path):
    home = tmp_path / "home"
    home.mkdir()
    nonce = "3" * 64
    payload = _proof_payload(
        home,
        exit_code=1,
        outcome={"passed": 5, "failed": 1, "skipped": 0, "errors": 0},
    )
    evidence = _simulated_evidence(home, nonce, payload=payload, returncode=1)
    launch = _simulated_launch(home, nonce)
    row, _ = c09_isolation.run(
        "x", pytest_result=evidence, launch=launch, venv_active=True, home=str(home)
    )
    assert row["result"] == "FAIL"


def test_c09_blocked_on_missing_or_malformed_proof(tmp_path):
    home = tmp_path / "home"
    home.mkdir()
    nonce = "4" * 64
    evidence = _simulated_evidence(home, nonce)
    missing = dict(evidence, proof=None)
    row, _ = c09_isolation.run(
        "x", pytest_result=missing, launch=_simulated_launch(home, nonce), venv_active=True,
        home=str(home),
    )
    assert row["result"] == "BLOCKED"
    malformed = dict(evidence, proof={"payload": {"magic": "other"}})
    row, _ = c09_isolation.run(
        "x", pytest_result=malformed, launch=_simulated_launch(home, nonce), venv_active=True,
        home=str(home),
    )
    assert row["result"] == "BLOCKED"


def test_c09_blocked_when_virtualenv_inactive(tmp_path):
    home = tmp_path / "home"
    home.mkdir()
    nonce = "5" * 64
    evidence = _simulated_evidence(home, nonce)
    row, _ = c09_isolation.run(
        "x", pytest_result=evidence, launch=_simulated_launch(home, nonce), venv_active=False,
        home=str(home),
    )
    assert row["result"] == "BLOCKED"


def test_real_launch_produces_bound_evidence(tmp_path, monkeypatch):
    """Lancement reel : la preuve vient du processus enfant, liee a ce lancement."""
    if os.environ.get(c09_probe.RUN_ID_ENV):
        pytest.skip("deja dans un lancement C09 instrumente")
    repo_root = Path(__file__).resolve().parents[1]
    workspace = tmp_path / "workspace"
    (workspace / "tests").mkdir(parents=True)
    (workspace / "tests" / "test_probe_target.py").write_text(
        "def test_ok():\n    assert True\n", encoding="utf-8"
    )
    monkeypatch.setattr(c09_isolation, "TARGETED_TESTS", ("tests/test_probe_target.py",))
    monkeypatch.setenv("PYTHONPATH", str(repo_root))
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    from sxag.harness.runner import launch_targeted_pytest

    previous = os.umask(0o022)
    try:
        evidence = launch_targeted_pytest(workspace, "rid-real-1", str(home))
    finally:
        os.umask(previous)
    assert evidence["proof_error"] is None, evidence["proof_error"]
    launch = {
        "run_id": "rid-real-1",
        "nonce": evidence["nonce"],
        "launcher_pid": os.getpid(),
        "executable": sys.executable,
        "prefix": sys.prefix,
        "home": str(home),
        "cwd": str(workspace),
    }
    checks = c09_isolation.evaluate(
        str(home), pytest_result=evidence, launch=launch, venv_active=True
    )
    assert checks["evidence_complete"] is True
    assert checks["evidence_bound"] is True
    assert checks["pytest_command_exact"] is True
    assert checks["pytest_tests_exact"] is True
    assert checks["pytest_home_is_temp"] is True
    assert checks["pytest_umask_022"] is True
    assert checks["targeted_pytest_executed"] is True
    assert checks["targeted_pytest_passed"] is True
    assert checks["pytest_virtualenv_active"] == (sys.prefix != sys.base_prefix)


def test_real_launch_rejects_proof_of_another_launch(tmp_path, monkeypatch):
    if os.environ.get(c09_probe.RUN_ID_ENV):
        pytest.skip("deja dans un lancement C09 instrumente")
    repo_root = Path(__file__).resolve().parents[1]
    workspace = tmp_path / "workspace"
    (workspace / "tests").mkdir(parents=True)
    (workspace / "tests" / "test_probe_target.py").write_text(
        "def test_ok():\n    assert True\n", encoding="utf-8"
    )
    monkeypatch.setattr(c09_isolation, "TARGETED_TESTS", ("tests/test_probe_target.py",))
    monkeypatch.setenv("PYTHONPATH", str(repo_root))
    home = tmp_path / "home"
    home.mkdir()
    from sxag.harness.runner import launch_targeted_pytest

    previous = os.umask(0o022)
    try:
        first = launch_targeted_pytest(workspace, "rid-real-1", str(home))
        second = launch_targeted_pytest(workspace, "rid-real-2", str(home))
    finally:
        os.umask(previous)
    cross = dict(second, proof=first["proof"])
    launch = {
        "run_id": "rid-real-2",
        "nonce": second["nonce"],
        "launcher_pid": os.getpid(),
        "executable": sys.executable,
        "prefix": sys.prefix,
        "home": str(home),
        "cwd": str(workspace),
    }
    checks = c09_isolation.evaluate(
        str(home), pytest_result=cross, launch=launch, venv_active=True
    )
    assert checks["evidence_complete"] is False
    assert checks["evidence_bound"] is False


def test_real_launch_fails_with_failing_target(tmp_path, monkeypatch):
    if os.environ.get(c09_probe.RUN_ID_ENV):
        pytest.skip("deja dans un lancement C09 instrumente")
    repo_root = Path(__file__).resolve().parents[1]
    workspace = tmp_path / "workspace"
    (workspace / "tests").mkdir(parents=True)
    (workspace / "tests" / "test_probe_target.py").write_text(
        "def test_ok():\n    assert False\n", encoding="utf-8"
    )
    monkeypatch.setattr(c09_isolation, "TARGETED_TESTS", ("tests/test_probe_target.py",))
    monkeypatch.setenv("PYTHONPATH", str(repo_root))
    home = tmp_path / "home"
    home.mkdir()
    from sxag.harness.runner import launch_targeted_pytest

    previous = os.umask(0o022)
    try:
        evidence = launch_targeted_pytest(workspace, "rid-real-3", str(home))
    finally:
        os.umask(previous)
    launch = {
        "run_id": "rid-real-3",
        "nonce": evidence["nonce"],
        "launcher_pid": os.getpid(),
        "executable": sys.executable,
        "prefix": sys.prefix,
        "home": str(home),
        "cwd": str(workspace),
    }
    row, _ = c09_isolation.run(
        "x", pytest_result=evidence, launch=launch, venv_active=True, home=str(home)
    )
    assert evidence["returncode"] != 0
    assert row["result"] == "FAIL"


def test_single_run_id_reaches_child_proof_and_run_result(tmp_path, monkeypatch):
    """R1/R2/R4 : un seul run_id, du lancement a la preuve et au RunResult."""
    if os.environ.get(c09_probe.RUN_ID_ENV):
        pytest.skip("deja dans un lancement C09 instrumente")
    repo_root = Path(__file__).resolve().parents[1]
    workspace = tmp_path / "workspace"
    (workspace / "tests").mkdir(parents=True)
    (workspace / "tests" / "test_probe_target.py").write_text(
        "def test_ok():\n    assert True\n", encoding="utf-8"
    )
    # Cible simulee : evite un lancement imbrique de la suite reelle.
    monkeypatch.setattr(c09_isolation, "TARGETED_TESTS", ("tests/test_probe_target.py",))
    monkeypatch.setenv("PYTHONPATH", str(repo_root))
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    from sxag.harness.runner import build_document, launch_targeted_pytest, write_evidence

    run_id = "11111111-2222-4333-8444-555555555555"
    evidence_dir = tmp_path / "evidence"  # hors du depot -> chemin absolu
    launch = {
        "run_id": run_id,
        "nonce": None,
        "launcher_pid": os.getpid(),
        "executable": sys.executable,
        "prefix": sys.prefix,
        "home": str(home),
        "cwd": str(workspace),
    }
    # umask 022 pendant tout le run, comme `run_and_write` (C09).
    previous = os.umask(0o022)
    try:
        evidence = launch_targeted_pytest(workspace, run_id, str(home))
        launch["nonce"] = evidence["nonce"]
        result = build_document(
            repo_root=workspace,
            run_id=run_id,
            evidence_dir=evidence_dir,
            pytest_result=evidence,
            venv_active=True,
            launch=launch,
            actor_ref="agent:probe-traceability",
        )
    finally:
        os.umask(previous)
    doc = result["document"]

    # R1 : un identifiant unique, du lancement a la preuve et au RunResult.
    assert evidence["proof"]["payload"]["run_id"] == run_id
    assert doc["run_id"] == run_id
    assert result["log"][0] == "run_id=%s" % run_id
    assert result["evidence_dir"] == evidence_dir
    assert doc["evidence_ref"].endswith("/evidence")

    # R1 : la preuve C09 est bien celle du lancement de CE run.
    c09 = next(row for row in doc["controls"] if row["id"] == "C09")
    assert c09["result"] == "PASS"

    # R4 : la reference designe le repertoire reellement ecrit (hors depot).
    assert doc["evidence_ref"] == str(evidence_dir.resolve())
    assert all(
        row["evidence_ref"] == doc["evidence_ref"] + "/run-result.json#" + row["id"]
        for row in doc["controls"] + doc["refusals"]
    )

    # R2 : la limite de verifiabilite tierce est declaree.
    assert any(
        "C09" in limit and "nonce" in limit and "tiers" in limit
        for limit in doc["limitations"]
    )

    # R2 : le nonce n'est persiste nulle part.
    write_evidence(evidence_dir, doc, result["log"], result["fixtures"],
                   c09_proof=evidence["proof"])
    assert set(evidence["proof"]) == {"payload", "mac"}
    assert "nonce" not in evidence["proof"]["payload"]
    for path in sorted(evidence_dir.iterdir()):
        assert evidence["nonce"] not in path.read_text(encoding="utf-8")
    assert not any("nonce" in path.name for path in evidence_dir.iterdir())
