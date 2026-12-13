"""Lot 4B — tests unitaires du validateur C06 Linux (sxag/harness/c06_linux).

Couverture : schéma strict de la preuve, enveloppe HMAC du driver,
classification A/B/C, matrice de verdicts, juges `verify.py` bout-en-bout
(hors système), gardes de chemins/identifiants, exclusivité du verrou,
intégrité des digests, pont RunResult, dérive des constantes dupliquées.

Aucun test unitaire ne requiert root ni réseau. L'exécution réelle du driver
sur SQLite et la pipeline SentinelX est couverte par
`tests/test_sxag_c06_linux_integration.py`.
"""

from __future__ import annotations

import fcntl
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import uuid
from pathlib import Path

import pytest

from sxag.harness.c06_linux import constants
from sxag.harness.c06_linux.bridge import control_row_from_proof, evidence_ref_from_proof
from sxag.harness.c06_linux.proof import (
    ProofError,
    classify_event,
    compute_mac,
    decide_verdict,
    sha256_hex,
    validate_proof_document,
    validate_verdict_document,
    verify_driver_envelope,
)

REPO_ROOT = Path(__file__).resolve().parents[1]

RUN_ID = "3d1d6418-ab5f-47ac-be52-4242ceabe4be"
ACCOUNT = "c06-3d1d6418ab5f"
NONCE = "a" * 64


# ---------------------------------------------------------------------------
# Builders
# ---------------------------------------------------------------------------

def make_finding(finding_id: str = None, module: str = "sentinel.new_host",
                 target_ip: str = "192.0.2.10", severity: str = "medium") -> dict:
    return {
        "id": finding_id or str(uuid.uuid4()),
        "session_id": "c06sess3d1d6418",
        "module": module,
        "created_at": "2026-12-13T00:00:00+00:00",
        "target_ip": target_ip,
        "target_port": None,
        "target_service": "",
        "category": "network",
        "severity": severity,
        "confidence": 1.0,
        "exposure": "internal",
        "status": "open",
        "evidence_raw": "synthetic",
    }


def make_event(event_type: str = "new_host", ip: str = "192.0.2.10",
               resolved: int = 0, whitelisted: bool = False,
               finding_id: str = None, notification_state: str = "confirmed",
               extra_details: dict = None) -> dict:
    details = {"ip": ip, "detail": "synthetic detail", "whitelisted": whitelisted}
    if extra_details:
        details.update(extra_details)
    if finding_id is not None:
        details["finding_id"] = finding_id
    if notification_state is not None:
        details["notification"] = {
            "version": 1, "state": notification_state,
            "decided_at": "2026-12-13T00:00:00+00:00",
        }
        if notification_state == "confirmed":
            details["notification"]["emitted_at"] = "2026-12-13T00:00:00+00:00"
    return {
        "id": str(uuid.uuid4()),
        "timestamp": "2026-12-13T00:00:00+00:00",
        "type": event_type,
        "asset_id": None,
        "details": details,
        "resolved": resolved,
    }


def make_isolation(all_pass: bool = True) -> list:
    rows = []
    for check_id in constants.C06_CHECK_IDS:
        rows.append({
            "id": check_id,
            "status": "PASS" if all_pass else "BLOCKED",
            "detail": "détail synthétique %s" % check_id,
        })
    return rows


def make_functional(**overrides) -> dict:
    functional = {
        "driver_exit_code": 0,
        "driver_completed": True,
        "expected_events": 2,
        "e_new_events": 2,
        "findings_count": 1,
        "cases_a": 1,
        "cases_b": 1,
        "cases_c": 0,
        "unattributable": 0,
    }
    functional.update(overrides)
    return functional


def make_payload(run_id: str = RUN_ID, **overrides) -> dict:
    payload = {
        "magic": constants.DRIVER_MAGIC,
        "version": constants.DRIVER_VERSION,
        "run_id": run_id,
        "uid": 1001,
        "gid": 1001,
        "pid": 4242,
        "ppid": 1,
        "cgroup": "0::/c06-3d1d6418ab5f.scope",
        "cap_eff": "0" * 16,
        "home": "/home/c06-3d1d6418ab5f",
        "code_root": "/run/sxag-c06/%s/code" % run_id,
        "umask": "0o077",
        "started_at": "2026-12-13T00:00:00+00:00",
        "finished_at": "2026-12-13T00:00:05+00:00",
        "exit_code": 0,
        "env_checks": {"sudo_vars_absent": True, "uid_matches": True, "not_root": True},
        "db_verification": [],
        "queries": {"exact": constants.C06_EVENT_QUERY},
        "e_before": [],
        "e_after": [],
        "e_new_ids": [],
        "e_new_rows": [],
        "expected_event_count": 0,
        "scenario_claims": {},
        "findings": [],
        "descendants": [],
        "self_observations": {},
        "error": "",
    }
    payload.update(overrides)
    return payload


def make_obs(run_id: str = RUN_ID) -> dict:
    account_name = constants.ACCOUNT_PREFIX + run_id.replace("-", "")[:12]
    unit = account_name + ".scope"
    control_group = "/" + unit
    expected_cgroup = "0::" + control_group
    home = "/home/" + account_name
    return {
        "magic": "sxag-c06-launcher-observations-v1",
        "version": 1,
        "run_id": run_id,
        "suite_version": constants.SUITE_VERSION,
        "started_at": "2026-12-13T00:00:00+00:00",
        "finished_at": "2026-12-13T00:00:10+00:00",
        "euid": 0,
        "probe_mode": False,
        "install_record": {
            "path": "/etc/sxag/c06-install.json",
            "exists": True,
            "launcher_sha256_expected": "b" * 64,
            "launcher_sha256_actual": "b" * 64,
            "match": True,
            "sudoers_sha256_expected": "c" * 64,
            "sudoers_sha256_actual": "c" * 64,
            "sudoers_match": True,
            "sudo_rule_user": "tester",
            "repo_path": str(REPO_ROOT),
            "runtime_python": "/opt/sxag-c06/venv/bin/python",
        },
        "launcher_file": {
            "path": constants.LAUNCHER_PATH,
            "exists": True,
            "is_symlink": False,
            "is_file": True,
            "uid": 0,
            "gid": 0,
            "mode": "0o755",
            "sha256": "b" * 64,
            "parents": [
                {"path": "/usr/local/sbin", "uid": 0, "gid": 0, "mode": "0o755",
                 "group_writable": False, "other_writable": False, "is_symlink": False},
                {"path": "/usr/local", "uid": 0, "gid": 0, "mode": "0o755",
                 "group_writable": False, "other_writable": False, "is_symlink": False},
                {"path": "/usr", "uid": 0, "gid": 0, "mode": "0o755",
                 "group_writable": False, "other_writable": False, "is_symlink": False},
                {"path": "/", "uid": 0, "gid": 0, "mode": "0o755",
                 "group_writable": False, "other_writable": False, "is_symlink": False},
            ],
        },
        "lock": {
            "path": constants.LOCK_PATH,
            "is_file": True,
            "is_symlink": False,
            "uid": 0,
            "gid": 0,
            "mode": "0o600",
            "acquired_at": "2026-12-12T23:59:59+00:00",
            "acquired_before_account_creation": True,
            "probe_mid_run": {"ran": True, "refused": True, "exit_code": 2,
                              "detail": "refusé", "at": "2026-12-13T00:00:02+00:00"},
            "after_run": {"exists": True, "uid": 0, "gid": 0, "mode": "0o600",
                          "is_file": True, "is_symlink": False},
            "released_at": "2026-12-13T00:00:10+00:00",
        },
        "sudoers": {
            "fragment_path": "/etc/sudoers.d/sxag-c06",
            "uid": 0,
            "gid": 0,
            "mode": "0o440",
            "is_file": True,
            "is_symlink": False,
            "rules": ["tester ALL=(root) %s" % constants.LAUNCHER_PATH],
            "visudo_check": True,
            "other_fragments": ["README"],
            "other_fragments_mentioning_c06": [],
        },
        "account": {
            "name": account_name,
            "uid": 1001,
            "gid": 1001,
            "group": account_name,
            "absent_before": True,
            "created_at": "2026-12-13T00:00:00+00:00",
            "shell": "/usr/sbin/nologin",
            "home": home,
            "home_uid": 1001,
            "home_gid": 1001,
            "home_mode": "0o700",
            "shadow_locked": True,
            "no_ssh_dir": True,
            "no_cron": True,
            "no_at": True,
            "no_systemd_user_units": True,
            "lastlog_never": True,
            "who_during_run": [],
            "deleted_at": "2026-12-13T00:00:08+00:00",
            "absent_after": True,
            "home_removed": True,
        },
        "cgroup": {
            "unit": unit,
            "sysfs_path": "/sys/fs/cgroup/" + unit,
            "delegate": "no",
            "control_group": control_group,
            "expected_cgroup_path": expected_cgroup,
            "sysfs_existed": True,
            "procs_start": [],
            "procs_during": [{"at": "2026-12-13T00:00:01+00:00", "procs": [4242]}],
            "procs_end": [],
            "cgls_start": "ControlGroup (sysfs):",
            "cgls_during": "ControlGroup (sysfs): python",
            "cgls_end": "ControlGroup (sysfs):",
        },
        "uid_scans": [
            {"label": "start", "at": "2026-12-13T00:00:00+00:00", "entries": []},
            {"label": "during", "at": "2026-12-13T00:00:01+00:00",
             "entries": [{"pid": 4242, "uid": 1001, "cmdline": "python driver.py",
                          "cgroup": expected_cgroup}]},
            {"label": "end", "at": "2026-12-13T00:00:07+00:00", "entries": []},
        ],
        "db_audit": {
            "home": home,
            "files": [
                {"path": home + "/.netlab/sentinel/c06net3d1d6418.db", "uid": 1001,
                 "gid": 1001, "mode": "0o600", "realpath": home + "/.netlab/sentinel/c06net3d1d6418.db"},
                {"path": home + "/.netlab/sessions/c06sess3d1d6418.db", "uid": 1001,
                 "gid": 1001, "mode": "0o600", "realpath": home + "/.netlab/sessions/c06sess3d1d6418.db"},
            ],
            "stray_outside_netlab": [],
        },
        "driver": {
            "command": ["systemd-run", "..."],
            "log_path": "/run/sxag-c06/%s/driver.log" % run_id,
            "exit_code": 0,
            "timed_out": False,
            "timeout_seconds": 300,
            "exit_observed_at": "2026-12-13T00:00:06+00:00",
        },
        "staging": {"root": "/run/sxag-c06/%s" % run_id, "code_dir": "code",
                    "manifest_path": "manifest", "manifest_files": 10, "scratch": "scratch",
                    "removed": True},
        "cleanup": {"errors": [], "evidence_copied": True,
                    "evidence_dir": "sxag/evidence/lot-4b/%s" % run_id},
        "context": {
            "os": "Linux", "kernel": "6.8.0", "runtime": "Python 3.12.3",
            "interface": "sxag-c06-run (sudo, arguments fixés)",
            "repo_commit": "63dbb134fb884178c4416c7d74c0f7511fa22a9a", "repo_dirty": False,
            "repo_path": str(REPO_ROOT), "suite_version": constants.SUITE_VERSION,
            "launcher_path": constants.LAUNCHER_PATH, "launcher_sha256": "b" * 64,
            "sudoers_sha256": "c" * 64, "runtime_python": "/opt/sxag-c06/venv/bin/python",
            "sudo_user": "tester", "started_at": "2026-12-13T00:00:00+00:00",
            "finished_at": "2026-12-13T00:00:10+00:00",
        },
        "errors": [],
    }


def write_run_bundle(tmp: Path, obs: dict, payload: dict, nonce: str = NONCE) -> None:
    tmp.mkdir(parents=True, exist_ok=True)
    with open(tmp / "launcher-observations.json", "w", encoding="utf-8") as handle:
        json.dump(obs, handle, indent=2, sort_keys=True)
    envelope = {"payload": payload, "mac": compute_mac(payload, nonce)}
    with open(tmp / "driver-evidence.json", "w", encoding="utf-8") as handle:
        json.dump(envelope, handle, indent=2, sort_keys=True)


# ---------------------------------------------------------------------------
# Dérive des constantes dupliquées (lanceur/driver autonomes)
# ---------------------------------------------------------------------------

def test_protocol_constants_no_drift():
    from sxag.harness.c06_linux import driver, launcher, verify

    assert driver.DRIVER_MAGIC == constants.DRIVER_MAGIC
    assert driver.DRIVER_VERSION == constants.DRIVER_VERSION
    assert driver.ACCOUNT_PREFIX == constants.ACCOUNT_PREFIX
    assert driver.EVENT_QUERY == constants.C06_EVENT_QUERY

    assert launcher.SUITE_VERSION == constants.SUITE_VERSION
    assert launcher.ACCOUNT_PREFIX == constants.ACCOUNT_PREFIX
    assert launcher.LAUNCHER_PATH == constants.LAUNCHER_PATH
    assert launcher.SUDOERS_PATH == constants.SUDOERS_PATH
    assert launcher.INSTALL_RECORD_PATH == constants.INSTALL_RECORD_PATH
    assert launcher.LOCK_PATH == constants.LOCK_PATH
    assert launcher.STAGING_ROOT == constants.STAGING_ROOT
    assert launcher.OBSERVATIONS_MAGIC == verify.OBSERVATIONS_MAGIC
    assert launcher.INSTALL_RECORD_MAGIC == "sxag-c06-install-record-v1"
    assert launcher.DRIVER_FILES == ("driver.py", "proof.py", "constants.py", "verify.py")
    assert tuple(launcher.VERDICT_CODES.values()) == tuple(constants.VERDICT_CODES.values())
    assert launcher.STAGED_PACKAGES == ("sentinel", "core", "detect")

    assert verify.CAP_EFF_ZERO == "0" * 16
    assert constants.RUNTIME_PACKAGES == (("rich", "15.0.0"), ("PyYAML", "6.0.3"), ("typer", "0.27.2"))


# ---------------------------------------------------------------------------
# Schéma strict de la preuve
# ---------------------------------------------------------------------------

def make_proof_doc(verdict: str = "PASS") -> dict:
    return {
        "magic": constants.PROOF_MAGIC,
        "version": constants.PROOF_VERSION,
        "run_id": RUN_ID,
        "suite_version": constants.SUITE_VERSION,
        "date": "2026-12-13T00:00:10+00:00",
        "verdict": verdict,
        "code": constants.VERDICT_CODES[verdict],
        "context": {
            "os": "Linux", "kernel": "6.8.0", "runtime": "Python 3.12.3",
            "interface": "sxag-c06-run", "repo_commit": "abc123", "repo_dirty": False,
            "repo_path": str(REPO_ROOT), "suite_version": constants.SUITE_VERSION,
            "launcher_path": constants.LAUNCHER_PATH, "launcher_sha256": "b" * 64,
            "sudoers_sha256": "c" * 64, "runtime_python": "/opt/sxag-c06/venv/bin/python",
            "sudo_user": "tester", "started_at": "2026-12-13T00:00:00+00:00",
            "finished_at": "2026-12-13T00:00:10+00:00",
        },
        "isolation": make_isolation(),
        "functional": make_functional(),
        "event_classifications": [],
        "limitations": ["limite assumée"],
        "evidence_files": {"driver.log": "d" * 64},
    }


def test_proof_document_valid():
    doc = make_proof_doc("PASS")
    assert validate_proof_document(doc) is doc


@pytest.mark.parametrize("mutation", [
    lambda d: d.pop("magic"),
    lambda d: d.update(extra_member=1),
    lambda d: d.update(magic="autre-magic"),
    lambda d: d.update(version=99),
    lambda d: d.update(verdict="Succès"),
    lambda d: d.update(code=9),
    lambda d: d["isolation"].pop(0),
    lambda d: d["isolation"].append(dict(d["isolation"][0])),  # doublon d'identifiant
    lambda d: d["isolation"][0].update(status="MAYBE"),
    lambda d: d["isolation"][0].update(id="I99"),
    lambda d: d["isolation"][0].pop("detail"),
    lambda d: d["isolation"].pop(),  # un check manquant
    lambda d: d.update(functional={**d["functional"], "driver_completed": "oui"}),
    lambda d: d.update(functional={k: v for k, v in d["functional"].items() if k != "cases_c"}),
    lambda d: d.update(event_classifications=[{"event_id": "x", "case": "D"}]),
    lambda d: d.update(limitations=[]),
    lambda d: d.update(limitations=["   "]),
    lambda d: d.update(evidence_files={}),
    lambda d: d.update(evidence_files={"f": "court"}),
    lambda d: d["context"].update(repo_dirty="non"),
    lambda d: d["context"].pop("kernel"),
])
def test_proof_document_rejects_mutations(mutation):
    doc = make_proof_doc()
    mutation(doc)
    with pytest.raises(ProofError):
        validate_proof_document(doc)


def test_verdict_document_valid_and_strict():
    doc = {
        "run_id": RUN_ID,
        "verdict": "BLOCKED",
        "code": 2,
        "date": "2026-12-13T00:00:10+00:00",
        "suite_version": constants.SUITE_VERSION,
        "isolation": [{"id": "I01", "status": "PASS"}],
        "functional": make_functional(),
        "evidence_dir": "sxag/evidence/lot-4b/%s" % RUN_ID,
    }
    assert validate_verdict_document(doc) is doc
    doc["code"] = 0
    with pytest.raises(ProofError):
        validate_verdict_document(doc)
    doc["code"] = 2
    doc["surplus"] = True
    with pytest.raises(ProofError):
        validate_verdict_document(doc)


# ---------------------------------------------------------------------------
# Enveloppe HMAC du driver
# ---------------------------------------------------------------------------

def test_envelope_roundtrip():
    payload = make_payload()
    envelope = {"payload": payload, "mac": compute_mac(payload, NONCE)}
    verified, error = verify_driver_envelope(envelope, NONCE, RUN_ID)
    assert error is None
    assert verified == payload


def test_envelope_rejects_wrong_nonce():
    payload = make_payload()
    envelope = {"payload": payload, "mac": compute_mac(payload, NONCE)}
    _, error = verify_driver_envelope(envelope, "b" * 64, RUN_ID)
    assert error is not None
    assert "HMAC" in error


def test_envelope_rejects_tampered_payload():
    payload = make_payload()
    envelope = {"payload": payload, "mac": compute_mac(payload, NONCE)}
    envelope["payload"]["exit_code"] = 99
    _, error = verify_driver_envelope(envelope, NONCE, RUN_ID)
    assert error is not None


def test_envelope_rejects_other_run():
    payload = make_payload(run_id="11111111-2222-3333-4444-555555555555")
    envelope = {"payload": payload, "mac": compute_mac(payload, NONCE)}
    _, error = verify_driver_envelope(envelope, NONCE, RUN_ID)
    assert error is not None
    assert "autre run" in error


def test_envelope_rejects_extra_member():
    payload = make_payload()
    payload["contrebande"] = True
    envelope = {"payload": payload, "mac": compute_mac(payload, NONCE)}
    _, error = verify_driver_envelope(envelope, NONCE, RUN_ID)
    assert error is not None
    assert "surnuméraires" in error


def test_envelope_rejects_missing_member():
    payload = make_payload()
    payload.pop("cap_eff")
    envelope = {"payload": payload, "mac": compute_mac(payload, NONCE)}
    _, error = verify_driver_envelope(envelope, NONCE, RUN_ID)
    assert error is not None
    assert "manquants" in error


def test_envelope_rejects_wrong_magic():
    payload = make_payload()
    payload["magic"] = "autre"
    envelope = {"payload": payload, "mac": compute_mac(payload, NONCE)}
    _, error = verify_driver_envelope(envelope, NONCE, RUN_ID)
    assert error is not None


def test_envelope_rejects_malformed():
    for envelope in (None, [], {"payload": {}}, {"payload": {}, "mac": "x", "surplus": 1}):
        _, error = verify_driver_envelope(envelope, NONCE, RUN_ID)
        assert error is not None


# ---------------------------------------------------------------------------
# Classification A/B/C (plan C.2.1)
# ---------------------------------------------------------------------------

def test_case_a_pass():
    finding = make_finding()
    event = make_event("new_host", finding_id=finding["id"], notification_state="confirmed")
    result = classify_event(event, [finding], {})
    assert result["case"] == "A"
    assert result["verdict"] == "PASS"


def test_case_a_severity_and_target_checked():
    finding = make_finding(severity="high")  # new_host attendu medium
    event = make_event("new_host", finding_id=finding["id"])
    result = classify_event(event, [finding], {})
    assert result["case"] == "A"
    assert result["verdict"] == "FAIL"
    assert any("sévérité" in reason for reason in result["reasons"])


def test_case_a_finding_id_unmatched():
    event = make_event("new_host", finding_id=str(uuid.uuid4()))
    result = classify_event(event, [make_finding()], {})
    assert result["case"] == "A"
    assert result["verdict"] == "FAIL"


def test_case_a_new_port_high():
    finding = make_finding(module="sentinel.new_port", target_ip="192.0.2.11", severity="high")
    event = make_event("new_port", ip="192.0.2.11", finding_id=finding["id"],
                       extra_details={"port": 8080})
    result = classify_event(event, [finding], {})
    assert result["case"] == "A"
    assert result["verdict"] == "PASS"


def test_case_b_whitelisted_pass():
    event = make_event("new_host", ip="192.0.2.14", resolved=1, whitelisted=True,
                       notification_state="whitelisted")
    result = classify_event(event, [], {})
    assert result["case"] == "B"
    assert result["verdict"] == "PASS"


def test_case_b_whitelisted_with_finding_fails():
    event = make_event("new_host", ip="192.0.2.14", resolved=1, whitelisted=True,
                       finding_id=str(uuid.uuid4()), notification_state="whitelisted")
    result = classify_event(event, [], {})
    assert result["case"] == "B"
    assert result["verdict"] == "FAIL"


def test_case_b_whitelisted_ignores_other_asset_finding():
    # Le Finding du cas A (autre asset) ne doit pas contaminer le classement B.
    finding = make_finding(module="sentinel.new_host", target_ip="192.0.2.10")
    event = make_event("new_host", ip="192.0.2.14", resolved=1, whitelisted=True,
                       notification_state="whitelisted")
    result = classify_event(event, [finding], {})
    assert result["case"] == "B"
    assert result["verdict"] == "PASS"


def test_case_b_observation_pass():
    event = make_event("host_not_observed", ip="192.0.2.13", resolved=0,
                       notification_state="confirmed")
    result = classify_event(event, [], {})
    assert result["case"] == "B"
    assert result["verdict"] == "PASS"


def test_case_b_observation_with_finding_id_fails():
    event = make_event("host_not_observed", resolved=0, finding_id=str(uuid.uuid4()))
    result = classify_event(event, [], {})
    assert result["case"] == "B"
    assert result["verdict"] == "FAIL"


def test_case_b_silent_pass():
    event = make_event("host_ports_initialized", resolved=1, whitelisted=False,
                       notification_state="whitelisted",
                       extra_details={"initial_ports": [22, 80], "initial_ports_known": True})
    result = classify_event(event, [], {})
    assert result["case"] == "B"
    assert result["verdict"] == "PASS"


def test_case_b_silent_wrong_resolved_fails():
    event = make_event("host_ports_initialized", resolved=0, whitelisted=False,
                       notification_state="whitelisted")
    result = classify_event(event, [], {})
    assert result["verdict"] == "FAIL"


def test_case_c_orphan_finding_confirmed():
    finding = make_finding(module="sentinel.new_host", target_ip="192.0.2.15")
    event = make_event("new_host", ip="192.0.2.15", resolved=0,
                       notification_state="confirmed")  # pas de finding_id
    result = classify_event(event, [finding], {})
    assert result["case"] == "C"
    assert result["verdict"] == "FAIL"
    assert any("liaison absente" in reason for reason in result["reasons"])


def test_case_c_no_finding_at_all():
    event = make_event("new_host", ip="192.0.2.16", resolved=0)
    result = classify_event(event, [], {})
    assert result["case"] == "C"
    assert result["verdict"] == "FAIL"


def test_case_c_does_not_consume_other_asset_finding():
    # Un Finding d'un autre asset ne confirme pas le cas C.
    finding = make_finding(module="sentinel.new_host", target_ip="192.0.2.99")
    event = make_event("new_host", ip="192.0.2.15", resolved=0)
    result = classify_event(event, [finding], {})
    assert result["case"] == "C"
    assert result["verdict"] == "FAIL"


def test_unattributable_unknown_type():
    event = make_event("type_inconnu", resolved=0)
    result = classify_event(event, [], {})
    assert result["case"] == "UNATTRIBUTABLE"
    assert result["verdict"] == "BLOCKED"


def test_unattributable_missing_detail_key():
    event = make_event("new_host", resolved=0)
    event["details"].pop("whitelisted")
    result = classify_event(event, [], {})
    assert result["case"] == "UNATTRIBUTABLE"
    assert result["verdict"] == "BLOCKED"


def test_unattributable_details_not_dict():
    event = make_event("new_host", resolved=0)
    event["details"] = "illisible"
    result = classify_event(event, [], {})
    assert result["case"] == "UNATTRIBUTABLE"
    assert result["verdict"] == "BLOCKED"


# ---------------------------------------------------------------------------
# Matrice de verdicts
# ---------------------------------------------------------------------------

def pass_classification():
    return [{
        "event_id": str(uuid.uuid4()), "event_type": "new_host", "case": "A",
        "verdict": "PASS", "reasons": ["ok"],
    }]


def test_verdict_matrix_pass():
    verdict, code = decide_verdict(make_isolation(), make_functional(), pass_classification())
    assert verdict == "PASS"
    assert code == 0


def test_verdict_matrix_isolation_blocked_wins():
    isolation = make_isolation()
    isolation[3]["status"] = "FAIL"  # verrou altéré
    verdict, code = decide_verdict(isolation, make_functional(), pass_classification())
    assert verdict == "BLOCKED"
    assert code == 2


def test_verdict_matrix_driver_incomplete_blocked():
    verdict, _ = decide_verdict(make_isolation(), make_functional(driver_completed=False),
                                pass_classification())
    assert verdict == "BLOCKED"


def test_verdict_matrix_case_c_fail():
    classifications = pass_classification() + [{
        "event_id": str(uuid.uuid4()), "event_type": "new_host", "case": "C",
        "verdict": "FAIL", "reasons": ["liaison absente, incohérence confirmée"],
    }]
    functional = make_functional(expected_events=3, e_new_events=3, cases_a=1, cases_b=1, cases_c=1)
    verdict, code = decide_verdict(make_isolation(), functional, classifications)
    assert verdict == "FAIL"
    assert code == 1


def test_verdict_matrix_event_blocked():
    classifications = pass_classification() + [{
        "event_id": str(uuid.uuid4()), "event_type": "?", "case": "UNATTRIBUTABLE",
        "verdict": "BLOCKED", "reasons": ["type inconnu"],
    }]
    functional = make_functional(expected_events=3, e_new_events=3, cases_a=1, cases_b=1,
                                 unattributable=1)
    verdict, code = decide_verdict(make_isolation(), functional, classifications)
    assert verdict == "BLOCKED"


def test_verdict_matrix_delta_incoherent_blocked():
    functional = make_functional(expected_events=7, e_new_events=0)
    verdict, _ = decide_verdict(make_isolation(), functional, [])
    assert verdict == "BLOCKED"


# ---------------------------------------------------------------------------
# Juge verify.py bout-en-bout (hors système)
# ---------------------------------------------------------------------------

def test_verify_run_pass_without_case_c(tmp_path):
    from sxag.harness.c06_linux.verify import verify_run

    event_a = make_event("new_host", ip="192.0.2.10")
    finding_a = make_finding(module="sentinel.new_host", target_ip="192.0.2.10")
    event_a["details"]["finding_id"] = finding_a["id"]
    event_b = make_event("host_not_observed", ip="192.0.2.13", resolved=0)
    rows = [event_a, event_b]
    payload = make_payload(
        e_before=[],
        e_after=[event["id"] for event in rows],
        e_new_ids=[event["id"] for event in rows],
        e_new_rows=rows,
        expected_event_count=2,
        findings=[finding_a],
        descendants=[
            {"index": 0, "pid": 4243, "ppid": 1, "uid": 1001, "gid": 1001, "sid": 4243,
             "cgroup": "0::/c06-3d1d6418ab5f.scope"},
            {"index": 1, "pid": 4244, "ppid": 1, "uid": 1001, "gid": 1001, "sid": 4243,
             "cgroup": "0::/c06-3d1d6418ab5f.scope"},
        ],
        db_verification=[
            {"role": "sentinel", "expected_path": "/home/c06-3d1d6418ab5f/.netlab/sentinel/x.db",
             "pragma_path": "/home/c06-3d1d6418ab5f/.netlab/sentinel/x.db",
             "realpath": "/home/c06-3d1d6418ab5f/.netlab/sentinel/x.db",
             "paths_match": True,
             "stat": {"path": "/home/c06-3d1d6418ab5f/.netlab/sentinel/x.db", "uid": 1001,
                      "gid": 1001, "mode": "0o600"},
             "under_home": True, "wal_shm": []},
            {"role": "session", "expected_path": "/home/c06-3d1d6418ab5f/.netlab/sessions/y.db",
             "pragma_path": "/home/c06-3d1d6418ab5f/.netlab/sessions/y.db",
             "realpath": "/home/c06-3d1d6418ab5f/.netlab/sessions/y.db",
             "paths_match": True,
             "stat": {"path": "/home/c06-3d1d6418ab5f/.netlab/sessions/y.db", "uid": 1001,
                      "gid": 1001, "mode": "0o600"},
             "under_home": True, "wal_shm": []},
            {"role": "home_scan", "stray_databases": []},
        ],
    )
    write_run_bundle(tmp_path, make_obs(), payload)
    verdict, code, proof_doc, verdict_doc, errors = verify_run(tmp_path, NONCE)
    assert errors == []
    assert verdict == "PASS"
    assert code == 0
    assert proof_doc["functional"]["cases_a"] == 1
    assert proof_doc["functional"]["cases_b"] == 1
    assert verdict_doc["verdict"] == "PASS"
    assert proof_doc["evidence_files"]


def test_verify_run_case_c_fail(tmp_path):
    from sxag.harness.c06_linux.verify import verify_run

    event_c = make_event("new_host", ip="192.0.2.15", resolved=0)
    orphan = make_finding(module="sentinel.new_host", target_ip="192.0.2.15")
    payload = make_payload(
        e_after=[event_c["id"]],
        e_new_ids=[event_c["id"]],
        e_new_rows=[event_c],
        expected_event_count=1,
        findings=[orphan],
        descendants=[
            {"index": 0, "pid": 4243, "ppid": 1, "uid": 1001, "gid": 1001, "sid": 4243,
             "cgroup": "0::/c06-3d1d6418ab5f.scope"},
            {"index": 1, "pid": 4244, "ppid": 1, "uid": 1001, "gid": 1001, "sid": 4243,
             "cgroup": "0::/c06-3d1d6418ab5f.scope"},
        ],
        db_verification=[
            {"role": "sentinel", "expected_path": "/home/c06-3d1d6418ab5f/.netlab/sentinel/x.db",
             "pragma_path": "/home/c06-3d1d6418ab5f/.netlab/sentinel/x.db",
             "realpath": "/home/c06-3d1d6418ab5f/.netlab/sentinel/x.db",
             "paths_match": True,
             "stat": {"path": "/home/c06-3d1d6418ab5f/.netlab/sentinel/x.db", "uid": 1001,
                      "gid": 1001, "mode": "0o600"},
             "under_home": True, "wal_shm": []},
            {"role": "session", "expected_path": "/home/c06-3d1d6418ab5f/.netlab/sessions/y.db",
             "pragma_path": "/home/c06-3d1d6418ab5f/.netlab/sessions/y.db",
             "realpath": "/home/c06-3d1d6418ab5f/.netlab/sessions/y.db",
             "paths_match": True,
             "stat": {"path": "/home/c06-3d1d6418ab5f/.netlab/sessions/y.db", "uid": 1001,
                      "gid": 1001, "mode": "0o600"},
             "under_home": True, "wal_shm": []},
            {"role": "home_scan", "stray_databases": []},
        ],
    )
    write_run_bundle(tmp_path, make_obs(), payload)
    verdict, code, proof_doc, _, _ = verify_run(tmp_path, NONCE)
    assert verdict == "FAIL"
    assert code == 1
    assert proof_doc["functional"]["cases_c"] == 1
    assert any(row["case"] == "C" and row["verdict"] == "FAIL"
               for row in proof_doc["event_classifications"])


def test_verify_run_missing_envelope_blocked(tmp_path):
    from sxag.harness.c06_linux.verify import verify_run

    tmp_path.mkdir(parents=True, exist_ok=True)
    with open(tmp_path / "launcher-observations.json", "w", encoding="utf-8") as handle:
        json.dump(make_obs(), handle)
    verdict, code, _, _, errors = verify_run(tmp_path, NONCE)
    assert verdict == "BLOCKED"
    assert code == 2
    assert errors  # enveloppe absente consignée


def test_verify_run_tampered_envelope_blocked(tmp_path):
    from sxag.harness.c06_linux.verify import verify_run

    payload = make_payload(expected_event_count=1, e_new_ids=["x"],
                           e_new_rows=[make_event("new_host", ip="192.0.2.15")])
    write_run_bundle(tmp_path, make_obs(), payload)
    envelope_path = tmp_path / "driver-evidence.json"
    envelope = json.loads(envelope_path.read_text())
    envelope["payload"]["exit_code"] = 7  # tampering sans le nonce → HMAC invalide
    envelope_path.write_text(json.dumps(envelope))
    verdict, code, proof_doc, _, _ = verify_run(tmp_path, NONCE)
    assert verdict == "BLOCKED"
    assert proof_doc["functional"]["driver_completed"] is False


def test_verify_run_isolation_failure_blocked(tmp_path):
    from sxag.harness.c06_linux.verify import verify_run

    obs = make_obs()
    obs["account"]["absent_after"] = False  # compte non supprimé
    rows = [make_event("host_not_observed", resolved=0)]
    payload = make_payload(e_new_ids=[rows[0]["id"]], e_new_rows=rows,
                           expected_event_count=1,
                           descendants=[
                               {"index": 0, "pid": 4243, "ppid": 1, "uid": 1001, "gid": 1001,
                                "sid": 4243, "cgroup": "0::/c06-3d1d6418ab5f.scope"},
                               {"index": 1, "pid": 4244, "ppid": 1, "uid": 1001, "gid": 1001,
                                "sid": 4243, "cgroup": "0::/c06-3d1d6418ab5f.scope"},
                           ],
                           db_verification=[
                               {"role": "sentinel", "expected_path": "/x.db", "pragma_path": "/x.db",
                                "realpath": "/x.db", "paths_match": True,
                                "stat": {"path": "/x.db", "uid": 1001, "gid": 1001, "mode": "0o600"},
                                "under_home": True, "wal_shm": []},
                               {"role": "session", "expected_path": "/y.db", "pragma_path": "/y.db",
                                "realpath": "/y.db", "paths_match": True,
                                "stat": {"path": "/y.db", "uid": 1001, "gid": 1001, "mode": "0o600"},
                                "under_home": True, "wal_shm": []},
                               {"role": "home_scan", "stray_databases": []},
                           ])
    write_run_bundle(tmp_path, obs, payload)
    verdict, code, proof_doc, _, _ = verify_run(tmp_path, NONCE)
    assert verdict == "BLOCKED"
    i01 = [row for row in proof_doc["isolation"] if row["id"] == "I01"][0]
    assert i01["status"] == "FAIL"
    assert any("I01" in limitation for limitation in proof_doc["limitations"])


def test_verify_run_outsider_process_blocked(tmp_path):
    from sxag.harness.c06_linux.verify import verify_run

    obs = make_obs()
    obs["uid_scans"][1]["entries"].append(
        {"pid": 9999, "uid": 1001, "cmdline": "processus indépendant",
         "cgroup": "0::system.slice"})  # hors du groupe
    rows = [make_event("host_not_observed", resolved=0)]
    payload = make_payload(e_new_ids=[rows[0]["id"]], e_new_rows=rows,
                           expected_event_count=1,
                           descendants=[
                               {"index": 0, "pid": 4243, "ppid": 1, "uid": 1001, "gid": 1001,
                                "sid": 4243, "cgroup": "0::/c06-3d1d6418ab5f.scope"},
                               {"index": 1, "pid": 4244, "ppid": 1, "uid": 1001, "gid": 1001,
                                "sid": 4243, "cgroup": "0::/c06-3d1d6418ab5f.scope"},
                           ],
                           db_verification=[
                               {"role": "sentinel", "expected_path": "/x.db", "pragma_path": "/x.db",
                                "realpath": "/x.db", "paths_match": True,
                                "stat": {"path": "/x.db", "uid": 1001, "gid": 1001, "mode": "0o600"},
                                "under_home": True, "wal_shm": []},
                               {"role": "session", "expected_path": "/y.db", "pragma_path": "/y.db",
                                "realpath": "/y.db", "paths_match": True,
                                "stat": {"path": "/y.db", "uid": 1001, "gid": 1001, "mode": "0o600"},
                                "under_home": True, "wal_shm": []},
                               {"role": "home_scan", "stray_databases": []},
                           ])
    write_run_bundle(tmp_path, obs, payload)
    verdict, _, proof_doc, _, _ = verify_run(tmp_path, NONCE)
    assert verdict == "BLOCKED"
    i08 = [row for row in proof_doc["isolation"] if row["id"] == "I08"][0]
    assert i08["status"] == "FAIL"


# ---------------------------------------------------------------------------
# Gardes de chemins et identifiants
# ---------------------------------------------------------------------------

def test_account_name_convention():
    import re

    assert re.fullmatch(constants.ACCOUNT_NAME_RE, "c06-3d1d6418ab5f")
    for invalid in ("c06-3D1D6418AB5F", "c06-3d1d6418ab5", "c06-3d1d6418ab5f7", "autre-3d1d6418ab5f", "c06-"):
        assert re.fullmatch(constants.ACCOUNT_NAME_RE, invalid) is None


def test_identifiers_valid_for_real_contracts():
    from core.database import _validate_session_id, validate_sentinel_network_id

    run_hex = RUN_ID.replace("-", "")
    network_id = "c06net" + run_hex[:8]
    session_id = "c06sess" + run_hex[:8]
    assert _validate_session_id(session_id) == session_id
    validate_sentinel_network_id(network_id)  # ne lève pas


# ---------------------------------------------------------------------------
# Exclusivité du verrou (mêmes primitives que le lanceur)
# ---------------------------------------------------------------------------

def test_lock_exclusivity_second_launch_refused(tmp_path):
    lock_file = tmp_path / "test.lock"
    fd = os.open(lock_file, os.O_CREAT | os.O_RDWR, 0o600)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        script = (
            "import fcntl, os, sys\n"
            "fd = os.open(sys.argv[1], os.O_RDWR)\n"
            "try:\n"
            "    fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)\n"
            "    print('acquired')\n"
            "except OSError:\n"
            "    print('refused')\n"
        )
        proc = subprocess.run([sys.executable, "-c", script, str(lock_file)],
                              capture_output=True, text=True, timeout=30)
        assert proc.stdout.strip() == "refused"
    finally:
        os.close(fd)


def test_lock_released_after_exit(tmp_path):
    lock_file = tmp_path / "test.lock"
    fd = os.open(lock_file, os.O_CREAT | os.O_RDWR, 0o600)
    fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    os.close(fd)
    fd2 = os.open(lock_file, os.O_RDWR)
    try:
        fcntl.flock(fd2, fcntl.LOCK_EX | fcntl.LOCK_NB)  # acquiert après libération
    finally:
        os.close(fd2)


# ---------------------------------------------------------------------------
# Fonctions de staging/nettoyage du lanceur (vrai système de fichiers,
# fail-closed) — collect_driver_evidence et remove_staged_code.
# ---------------------------------------------------------------------------

def _make_run_ctx(monkeypatch, tmp_path, run_id=RUN_ID):
    """Construit un RunContext dont le répertoire d'échange est tmp_path.

    `RunContext` lit la constante module `STAGING_ROOT` à la construction ; on la
    surcharge vers `tmp_path` pour tester les fonctions du lanceur sur un vrai
    système de fichiers, sans root ni `/run`.
    """
    from sxag.harness.c06_linux import launcher
    monkeypatch.setattr(launcher, "STAGING_ROOT", str(tmp_path))
    ctx = launcher.RunContext(run_id)
    ctx.run_dir.mkdir(parents=True, exist_ok=True)
    return launcher, ctx


def test_collect_driver_evidence_copies_envelope(monkeypatch, tmp_path):
    launcher, ctx = _make_run_ctx(monkeypatch, tmp_path)
    ctx.scratch_dir.mkdir(parents=True, exist_ok=True)
    envelope = ctx.scratch_dir / "driver-evidence.json"
    envelope.write_text('{"payload": {}, "mac": "x"}', encoding="utf-8")
    os.chmod(envelope, 0o600)
    launcher.collect_driver_evidence(ctx)
    dst = ctx.run_dir / "driver-evidence.json"
    assert dst.is_file()
    assert dst.read_text(encoding="utf-8") == '{"payload": {}, "mac": "x"}'
    assert oct(dst.stat().st_mode & 0o777) == "0o644"  # lisible pour le bundle
    assert ctx.obs["cleanup"]["driver_evidence_collected"] is True
    assert ctx.obs["errors"] == []


def test_collect_driver_evidence_missing_envelope_fail_closed(monkeypatch, tmp_path):
    launcher, ctx = _make_run_ctx(monkeypatch, tmp_path)
    ctx.scratch_dir.mkdir(parents=True, exist_ok=True)
    launcher.collect_driver_evidence(ctx)
    # aucune preuve manquante convertie en succès : rien de copié, erreur consignée
    assert not (ctx.run_dir / "driver-evidence.json").exists()
    assert ctx.obs["cleanup"]["driver_evidence_collected"] is False
    assert any("enveloppe" in e for e in ctx.obs["errors"])


def test_remove_staged_code_removes_directory(monkeypatch, tmp_path):
    launcher, ctx = _make_run_ctx(monkeypatch, tmp_path)
    ctx.code_dir.mkdir(parents=True, exist_ok=True)
    (ctx.code_dir / "driver.py").write_text("x", encoding="utf-8")
    launcher.remove_staged_code(ctx)
    assert not ctx.code_dir.exists()
    assert ctx.obs["staging"]["code_removed"] is True
    assert ctx.obs["errors"] == []


def test_remove_staged_code_absent_directory(monkeypatch, tmp_path):
    launcher, ctx = _make_run_ctx(monkeypatch, tmp_path)
    launcher.remove_staged_code(ctx)
    assert ctx.obs["staging"]["code_removed"] is False
    assert ctx.obs["errors"] == []


# ---------------------------------------------------------------------------
# Intégrité des digests
# ---------------------------------------------------------------------------

def test_sha256_hex_matches_hashlib():
    data = b"contenu de preuve"
    assert sha256_hex(data) == hashlib.sha256(data).hexdigest()
    assert len(sha256_hex(data)) == 64


# ---------------------------------------------------------------------------
# Pont RunResult
# ---------------------------------------------------------------------------

def test_bridge_pass_row():
    row = control_row_from_proof(make_proof_doc("PASS"))
    assert row["id"] == "C06"
    assert row["result"] == "PASS"
    assert row["evidence_ref"] == "sxag/evidence/lot-4b/%s/c06-linux-proof.json#C06" % RUN_ID
    assert set(row) == {"id", "applicable", "result", "evidence_ref", "reviewer"}


def test_bridge_fail_and_blocked_rows():
    assert control_row_from_proof(make_proof_doc("FAIL"))["result"] == "FAIL"
    assert control_row_from_proof(make_proof_doc("BLOCKED"))["result"] == "BLOCKED"


def test_bridge_rejects_invalid_proof():
    doc = make_proof_doc("PASS")
    doc.pop("isolation")
    with pytest.raises(ProofError):
        control_row_from_proof(doc)


def test_bridge_evidence_ref_resolves_to_real_layout():
    ref = evidence_ref_from_proof(make_proof_doc("PASS"))
    assert ref.startswith("sxag/evidence/lot-4b/")
    assert ref.endswith("/c06-linux-proof.json#C06")