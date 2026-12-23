"""Lot 4B — tests d'intégration du validateur C06 Linux (sxag/harness/c06_linux).

Contrairement aux tests unitaires (`test_sxag_c06_linux.py`, 100 % hors
système), cette suite exécute le **vrai driver** (`driver.py`) en sous-processus
sur de **vraies bases SQLite**, via la **vraie pipeline SentinelX**
(`process_changes`, `sentinel_save_event`, `save_finding`,
`sentinel_read_findings`), dans un HOME temporaire dédié. Aucun mock : les
événements E_before/E_after/E_new, les Findings, les descendants `setsid` +
double fork et les faits d'isolation des bases proviennent du code réel.

Le driver refuse root et exige un interpruteur avec rich/PyYAML/typer ; la suite
est donc exécutée en utilisateur non root sous le venv du dépôt, sinon elle est
ignorée (raison explicite). L'isolation systemd complète (scope, cgroup dédié,
compte éphémère, verrou root) relève du run Linux réel sur la machine pilote et
n'est pas reproduite ici — seule la logique fonctionnelle et l'authentification
de la preuve sont validées de bout en bout.

Python 3.11+.
"""

from __future__ import annotations

import copy
import json
import os
import secrets
import shutil
import subprocess
import sys
import uuid
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
PACKAGE_DIR = REPO_ROOT / "sxag" / "harness" / "c06_linux"
STAGED_PACKAGES = ("sentinel", "core", "detect")
DRIVER_FILES = ("driver.py", "proof.py", "constants.py", "verify.py")

from sxag.harness.c06_linux import constants
from sxag.harness.c06_linux.proof import (
    ProofError,
    validate_proof_document,
    verify_driver_envelope,
)
from sxag.harness.c06_linux.verify import (
    OBSERVATIONS_MAGIC,
    build_classifications,
    verify_run,
    write_outputs,
)


# ---------------------------------------------------------------------------
# Interpruteur et préconditions
# ---------------------------------------------------------------------------

def _driver_python() -> str:
    """Interpruteur capable d'exécuter le driver, ou skip explicite."""
    if os.geteuid() == 0:
        pytest.skip("le driver refuse root — test d'intégration en utilisateur non root")
    proc = subprocess.run(
        [sys.executable, "-c", "import rich, yaml, typer"],
        capture_output=True,
    )
    if proc.returncode != 0:
        pytest.skip(
            "interpruteur de test sans rich/PyYAML/typer — exécuter sous le venv du dépôt"
        )
    return sys.executable


# ---------------------------------------------------------------------------
# Fixture : un vrai run du driver (partagé par toute la session)
# ---------------------------------------------------------------------------

@pytest.fixture(scope="session")
def c06_real_run(tmp_path_factory):
    python = _driver_python()

    work = tmp_path_factory.mktemp("c06-integration")
    home_base = (work / "homebase").resolve()
    home_base.mkdir()

    run_id = str(uuid.uuid4())
    run_hex = run_id.replace("-", "")
    account = constants.ACCOUNT_PREFIX + run_hex[:12]
    home = home_base / account
    home.mkdir()
    os.chmod(home, 0o700)

    # Étape du code identique à celle du lanceur (root) : paquets SentinelX +
    # scripts du harnais, dans un répertoire que le driver résout lui-même.
    code_root = work / "code"
    code_root.mkdir()
    ignore = shutil.ignore_patterns("__pycache__", "*.pyc")
    for package in STAGED_PACKAGES:
        shutil.copytree(str(REPO_ROOT / package), str(code_root / package), ignore=ignore)
    for name in DRIVER_FILES:
        shutil.copy2(str(PACKAGE_DIR / name), str(code_root / name))

    scratch = work / "scratch"
    scratch.mkdir()
    nonce = secrets.token_hex(32)

    env = {
        "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
        "HOME": str(home),
        "SXAG_C06_RUN_ID": run_id,
        "SXAG_C06_NONCE": nonce,
        "SXAG_C06_SCRATCH": str(scratch),
        "SXAG_C06_CODE": str(code_root),
        "SXAG_C06_UID": str(os.getuid()),
        "SXAG_C06_HOME_BASE": str(home_base),
    }
    proc = subprocess.run(
        [python, str(code_root / "driver.py")],
        env=env, capture_output=True, text=True, timeout=240,
    )

    envelope_path = scratch / "driver-evidence.json"
    envelope = None
    payload = None
    if envelope_path.is_file():
        try:
            envelope = json.loads(envelope_path.read_text(encoding="utf-8"))
            payload = envelope.get("payload")
        except (OSError, ValueError):
            envelope = None

    return {
        "work": work,
        "run_id": run_id,
        "nonce": nonce,
        "account": account,
        "home": home,
        "home_base": home_base,
        "code_root": code_root,
        "scratch": scratch,
        "python": python,
        "proc": proc,
        "envelope_path": envelope_path,
        "envelope": envelope,
        "payload": payload,
        "stdout": proc.stdout,
        "stderr": proc.stderr,
    }


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_observations(run) -> dict:
    """Observations lanceur minimales mais cohérentes (run_id + driver OK).

    Les contrôles d'isolation systemd échoueront légitimement hors run réel ;
    seules la logique fonctionnelle et l'authentification sont testées ici.
    """
    return {
        "magic": OBSERVATIONS_MAGIC,
        "version": 1,
        "run_id": run["run_id"],
        "suite_version": constants.SUITE_VERSION,
        "driver": {
            "exit_code": run["proc"].returncode,
            "timed_out": False,
            "timeout_seconds": 300,
        },
        "account": {"name": run["account"], "uid": os.getuid(), "gid": os.getgid()},
        "errors": [],
    }


def _assemble_run_dir(run, tmp_path: Path) -> Path:
    run_dir = tmp_path / "run"
    run_dir.mkdir(parents=True)
    shutil.copy2(str(run["envelope_path"]), str(run_dir / "driver-evidence.json"))
    with open(run_dir / "launcher-observations.json", "w", encoding="utf-8") as handle:
        json.dump(_make_observations(run), handle, indent=2, sort_keys=True)
    return run_dir


# ---------------------------------------------------------------------------
# Exécution réelle du driver
# ---------------------------------------------------------------------------

def test_driver_completes_cleanly(c06_real_run):
    run = c06_real_run
    assert run["proc"].returncode == 0, run["stderr"][-2000:]
    assert run["envelope"] is not None, "enveloppe du driver absente"
    payload = run["payload"]
    assert payload is not None
    assert payload["exit_code"] == 0
    assert payload["error"] == ""


def test_envelope_authenticates_real_payload(c06_real_run):
    run = c06_real_run
    verified, error = verify_driver_envelope(run["envelope"], run["nonce"], run["run_id"])
    assert error is None
    assert verified is not None
    assert verified["run_id"] == run["run_id"]
    assert verified["magic"] == constants.DRIVER_MAGIC

    # Un autre nonce (lancement différent) ne peut pas authentifier cette preuve.
    _, wrong = verify_driver_envelope(run["envelope"], "f" * 64, run["run_id"])
    assert wrong is not None and "HMAC" in wrong

    # Une preuve d'un autre run_id est rejetée même avec le bon nonce.
    _, other_run = verify_driver_envelope(run["envelope"], run["nonce"], str(uuid.uuid4()))
    assert other_run is not None and "autre run" in other_run


def test_envelope_tampering_detected(c06_real_run):
    run = c06_real_run
    tampered = copy.deepcopy(run["envelope"])
    tampered["payload"]["exit_code"] = 99  # modification sans le nonce → HMAC invalide
    _, error = verify_driver_envelope(tampered, run["nonce"], run["run_id"])
    assert error is not None

    # Ajout d'un membre surnuméraire également rejeté (schéma strict).
    extra = copy.deepcopy(run["envelope"])
    extra["payload"]["contrebande"] = True
    _, error_extra = verify_driver_envelope(extra, run["nonce"], run["run_id"])
    assert error_extra is not None and "surnuméraires" in error_extra


# ---------------------------------------------------------------------------
# E_before / E_after / E_new réels (delta d'identifiants, jamais d'horodatage)
# ---------------------------------------------------------------------------

def test_e_before_after_e_new_are_real_deltas(c06_real_run):
    payload = c06_real_run["payload"]
    e_before = payload["e_before"]
    e_after = payload["e_after"]
    e_new_ids = payload["e_new_ids"]
    e_new_rows = payload["e_new_rows"]

    assert e_before == [], "base temporaire neuve : E_before doit être vide"
    assert len(e_after) == 6, "6 événements attendus (3 A + 3 B), reçu %d" % len(e_after)
    assert payload["expected_event_count"] == 6
    assert len(e_new_ids) == 6
    # E_new = E_after − E_before (delta d'identifiants)
    assert set(e_new_ids) == set(e_after) - set(e_before)
    assert sorted(e_new_ids) == sorted(row["id"] for row in e_new_rows)
    assert len(e_new_rows) == 6
    # Chaque rang E_new porte les champs de la requête exacte
    for row in e_new_rows:
        assert set(row) >= {"id", "timestamp", "type", "asset_id", "details", "resolved"}


def test_event_types_match_scenarios(c06_real_run):
    payload = c06_real_run["payload"]
    types = sorted(row["type"] for row in payload["e_new_rows"])
    # 3 cas A : new_host, new_port, mac_change ; 3 cas B : host_not_observed,
    # host_ports_initialized, new_host (whitelisté).
    assert types.count("new_host") == 2
    assert types.count("new_port") == 1
    assert types.count("mac_change") == 1
    assert types.count("host_not_observed") == 1
    assert types.count("host_ports_initialized") == 1


# ---------------------------------------------------------------------------
# Classement A/B/C sur données réelles (la logique de détection)
# ---------------------------------------------------------------------------

def test_case_classification_on_real_data(c06_real_run):
    classifications, counts = build_classifications(c06_real_run["payload"])
    assert counts == {"A": 3, "B": 3, "C": 0, "UNATTRIBUTABLE": 0}
    by_case = {}
    for row in classifications:
        by_case.setdefault(row["case"], []).append(row)
    # Cas A : Finding créé ET lié (finding_id dans details) → PASS
    assert all(row["verdict"] == "PASS" for row in by_case["A"])
    # Cas B : observation / silencieux / whitelisté, sans Finding → PASS
    assert all(row["verdict"] == "PASS" for row in by_case["B"])
    assert "C" not in by_case


def test_case_c_negative_detection_on_real_data(c06_real_run):
    payload = c06_real_run["payload"]
    linked = next(row for row in payload["e_new_rows"]
                  if row["details"].get("finding_id") is not None)
    # Test négatif : on retire la liaison obligatoire d'un événement réel ;
    # le Finding réel reste persisté. La classification doit détecter cas C FAIL.
    orphan_event = copy.deepcopy(linked)
    del orphan_event["details"]["finding_id"]
    negative_payload = dict(payload)
    negative_payload["e_new_rows"] = [orphan_event]
    negative_payload["e_new_ids"] = [orphan_event["id"]]
    classifications, counts = build_classifications(negative_payload)
    assert counts == {"A": 0, "B": 0, "C": 1, "UNATTRIBUTABLE": 0}
    row = classifications[0]
    assert row["case"] == "C"
    assert row["verdict"] == "FAIL"
    assert any("liaison" in reason for reason in row["reasons"])


def test_case_a_findings_are_linked(c06_real_run):
    payload = c06_real_run["payload"]
    findings_by_id = {f["id"]: f for f in payload["findings"]}
    linked = 0
    for row in payload["e_new_rows"]:
        finding_id = row["details"].get("finding_id")
        if finding_id:
            linked += 1
            assert finding_id in findings_by_id, "finding_id lié absent des Findings relus"
    # 3 Findings liés (cas A) = 3 relus par la porte certifiée
    assert linked == 3
    assert len(payload["findings"]) == 3


# ---------------------------------------------------------------------------
# Descendants setsid + double fork (rattachement au groupe par le noyau)
# ---------------------------------------------------------------------------

def test_descendants_recorded(c06_real_run):
    payload = c06_real_run["payload"]
    descendants = payload["descendants"]
    assert len(descendants) == 2
    for item in descendants:
        assert item["uid"] == os.getuid()
        assert item["pid"] > 0
        assert item["cgroup"], "cgroup du descendant non consigné"
        # setsid : chaque descendant est chef de session distinct de son parent
        assert item["sid"] != item["ppid"] or item["sid"] == item["pid"]


# ---------------------------------------------------------------------------
# Faits d'isolation des bases (côté driver, données réelles)
# ---------------------------------------------------------------------------

def test_db_isolation_facts(c06_real_run):
    payload = c06_real_run["payload"]
    by_role = {item.get("role"): item for item in payload["db_verification"]}
    assert "sentinel" in by_role and "session" in by_role and "home_scan" in by_role
    for role in ("sentinel", "session"):
        item = by_role[role]
        assert item["under_home"] is True, "%s hors du HOME du run" % role
        assert item["paths_match"] is True, "%s : PRAGMA/realpath divergents" % role
        assert item["stat"]["mode"] == "0o600", "%s : mode %s" % (role, item["stat"]["mode"])
        assert item["stat"]["path"].startswith(str(c06_real_run["home"]))
    assert by_role["home_scan"]["stray_databases"] == [], "base inattendue sous le HOME"


def test_env_checks_pass(c06_real_run):
    checks = c06_real_run["payload"]["env_checks"]
    assert checks["sudo_vars_absent"] is True
    assert checks["uid_matches"] is True
    assert checks["not_root"] is True
    assert checks["home_matches"] is True
    assert checks["code_under_staging"] is True


# ---------------------------------------------------------------------------
# Juge bout-en-bout sur le bundle réel + intégrité des preuves
# ---------------------------------------------------------------------------

def test_verify_run_end_to_end_on_real_bundle(c06_real_run, tmp_path):
    run_dir = _assemble_run_dir(c06_real_run, tmp_path)
    verdict, code, proof_doc, verdict_doc, errors = verify_run(run_dir, c06_real_run["nonce"])

    # Le juge traite le bundle réel sans erreur structurelle bloquante.
    functional = proof_doc["functional"]
    assert functional["driver_completed"] is True
    assert functional["expected_events"] == 6
    assert functional["e_new_events"] == 6
    assert functional["findings_count"] == 3
    assert functional["cases_a"] == 3
    assert functional["cases_b"] == 3
    assert functional["cases_c"] == 0
    assert functional["unattributable"] == 0

    # Classes positives A/B toutes PASS ; isolation incomplète → BLOCKED.
    assert all(row["verdict"] == "PASS" for row in proof_doc["event_classifications"])
    assert not any(row["case"] == "C" for row in proof_doc["event_classifications"])
    assert verdict == "BLOCKED"
    assert code == 2

    # Document de preuve conforme au schéma strict.
    assert validate_proof_document(proof_doc) is proof_doc

    # Intégrité des preuves : les digests du manifeste correspondent aux fichiers.
    write_outputs(run_dir, proof_doc, verdict_doc)
    manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["files"]
    import hashlib
    for relative, expected in manifest["files"].items():
        path = run_dir / relative
        assert path.is_file(), "fichier du manifeste absent: %s" % relative
        actual = hashlib.sha256(path.read_bytes()).hexdigest()
        assert actual == expected, "digest divergent: %s" % relative
    # Les sorties du juge sont présentes.
    assert (run_dir / "c06-linux-proof.json").is_file()
    assert (run_dir / "verdict.json").is_file()


def test_verify_run_rejects_foreign_nonce(c06_real_run, tmp_path):
    run_dir = _assemble_run_dir(c06_real_run, tmp_path)
    verdict, code, proof_doc, _, _ = verify_run(run_dir, "e" * 64)  # mauvais nonce
    # Preuve non authentifiée → driver_completed False, verdict BLOCKED.
    assert proof_doc["functional"]["driver_completed"] is False
    assert verdict == "BLOCKED"