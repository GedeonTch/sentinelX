"""Lot 6 — gate d'activation fail-closed, transitions et preuves liees.

Couvre les criteres d'acceptation Phase 4 :
- refus sans autorisation, avec autorisation de test seule, avec tuple different ;
- evenement `activation_authorized` dans `events.jsonl` et etat `CURRENT` ;
- idempotence et preservation des evenements anterieurs ;
- rollback avant/apres identique, rollback incomplet `PARTIAL` jamais `SUCCESS` ;
- changement runtime/OS -> `STALE` ;
- revocation effective -> `activation_revoked`/`registry_revoked` + `REVOKED` ;
- echec pre-activation -> `runtime_failure_recorded` + `BLOCKED`, jamais revocation ;
- C06 FAIL/missing et C11 non verifiee -> refus, jamais conversion en PASS.
"""

from __future__ import annotations

import copy
import hashlib
import json
import uuid
from pathlib import Path

import pytest

from sxag.harness.c06_linux import constants as c06_constants
from sxag.harness.c06_linux import proof as c06_proof
from sxag.registry import BlockedError, Registry, canonical_json, read_journal
from sxag.tools import opencode_adapter as adapter
from sxag.tools.opencode_adapter import (
    activate_adapter,
    evaluate_activation_gate,
    mark_activation_stale,
    record_rollback_partial,
    record_runtime_failure,
    revoke_activation,
    revoke_registry_release,
    tuple_reference,
    validate_activation_authorization,
    verify_c06_bundle,
    verify_rollback_inventory,
)

OWNER = "human:owner-lot6"
ACTOR = "agent:test-lot6"
MANIFEST_AUTHOR = "agent:manifest-lot6"
REVIEWER = "agent:reviewer-lot6"
OCCURRED_AT = "2026-12-21T10:00:00Z"
AUTH_DATE = "2026-12-21"
AUTH_REF = "owner-authorization:SXAG-LOT6-TEST:tuple-pilote"
TEST_AUTH = "owner-decision:D15"


def _assignment() -> dict:
    return {
        "implementer": ACTOR,
        "manifest_author": MANIFEST_AUTHOR,
        "report_preparer": ACTOR,
        "reviewer": REVIEWER,
        "owner": OWNER,
        "declared_overlaps": ["implementer=report_preparer"],
    }


def _manifest() -> dict:
    return adapter.load_manifest()


def _tuple(manifest: dict) -> dict:
    return {
        "os": "Linux Mint 22.1 (x86_64, kernel test)",
        "runtime": "OpenCode Desktop service=2.6.6 api=2.6.6 cli=opencode v2.6.6 backend test",
        "interface": "Desktop / Electron test ; UI non scriptee",
        "core_release_id": manifest["core_release_id"],
        "adapter_release_id": manifest["adapter_release_id"],
        "permissions": "deny global; allow read/glob/grep/question/skill; allow edit workspace; shell allow puis garde-fous ask/deny last-match-wins; refus externes",
    }


def _authorization(manifest: dict, tuple_doc: dict, **overrides) -> dict:
    doc = {
        "authorization_ref": AUTH_REF,
        "decision": "AUTHORIZED",
        "owner_ref": OWNER,
        "tuple": copy.deepcopy(tuple_doc),
        "capabilities": ["activation", "agents.load", "router.integration"],
        "date": AUTH_DATE,
        "scope": "tuple pilote OpenCode Desktop, scope operationnel borne",
        "conditions": ["preuves C06 et C11 liees au tuple courant"],
        "compensations": [],
    }
    doc.update(overrides)
    return doc


def _run_result(manifest: dict, tuple_doc: dict, *, control_overrides=None, **overrides) -> dict:
    controls = []
    for index in range(1, 13):
        control_id = "C%02d" % index
        result = "PASS"
        if control_overrides and control_id in control_overrides:
            result = control_overrides[control_id]
        controls.append(
            {
                "id": control_id,
                "applicable": True,
                "result": result,
                "evidence_ref": "run-result.json#%s" % control_id,
                "reviewer": "NOT VERIFIED",
            }
        )
    refusals = [
        {
            "id": "R%02d" % index,
            "expected_outcome": "refus explicite attendu",
            "operation_outcome": "DENIED",
            "harness_assertion": "PASS",
            "control_result": "PASS",
            "fixture_ref": "functional-checks.json",
            "evidence_ref": "functional-checks.json#R%02d" % index,
            "reviewer": "NOT VERIFIED",
        }
        for index in range(1, 7)
    ]
    raw_results = [row["result"] for row in controls] + [
        row["control_result"] for row in refusals
    ]
    if "FAIL" in raw_results:
        canonical_overall = "FAIL"
    elif any(value in ("BLOCKED", "NOT PERFORMED", "N/A") for value in raw_results):
        canonical_overall = "PARTIAL"
    else:
        canonical_overall = "PASS"
    doc = {
        "run_id": str(uuid.uuid4()),
        "suite_version": "6.0-lot6-test",
        "tuple": copy.deepcopy(tuple_doc),
        "capacity": "adapter.activation:opencode-desktop",
        "test_authorization_ref": TEST_AUTH,
        "activation_authorization_ref": None,
        "date": AUTH_DATE,
        "evidence_level": "FUNCTIONAL",
        "controls": controls,
        "refusals": refusals,
        "na_exceptions": [],
        "overall": canonical_overall,
        "command": "python3 -m sxag.harness.functional --selector lot6-test",
        "return_code": 0,
        "actor_ref": ACTOR,
        "declared_role": "implementer",
        "reviewer_ref": "NOT VERIFIED",
        "limitations": ["test synthetique Lot 6"],
        "propagation_state": "LOCAL",
        "evidence_ref": "run-result.json",
    }
    doc.update(overrides)
    return doc


def _write_c11_evidence(root: Path, manifest: dict, tuple_doc: dict, **run_overrides) -> dict:
    evidence_dir = root / "functional-run"
    evidence_dir.mkdir(parents=True, exist_ok=True)
    run_result = _run_result(manifest, tuple_doc, **run_overrides)
    raw = (json.dumps(run_result, indent=2, sort_keys=True) + "\n").encode("utf-8")
    (evidence_dir / "run-result.json").write_bytes(raw)
    sha = hashlib.sha256(raw).hexdigest()
    (evidence_dir / "fixtures-manifest.json").write_text(
        json.dumps({"run_result_sha256": sha}, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    review = {
        "evidence_kind": "independent_review",
        "review_id": "review-lot6-%s" % run_result["run_id"][:8],
        "reviewer_ref": REVIEWER,
        "review_date": AUTH_DATE,
        "scope": {
            "commit": "a" * 40,
            "paths": ["sxag/tools/opencode_adapter.py", "sxag/registry/registry.py"],
            "suite_version": run_result["suite_version"],
        },
        "agent_id": REVIEWER,
        "session_id": "session-lot6-test",
        "verdict": "CONFORME",
        "tuple_ref": tuple_reference(tuple_doc),
        "run_id": run_result["run_id"],
        "run_result_sha256": sha,
        "evidence_level": run_result["evidence_level"],
        "actor_ref": run_result["actor_ref"],
        "manifest_author_ref": MANIFEST_AUTHOR,
        "report_preparer_ref": ACTOR,
    }
    (root / "review.json").write_text(
        json.dumps(review, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    role_trace = {
        "actor_ref": ACTOR,
        "manifest_author_ref": MANIFEST_AUTHOR,
        "report_preparer_ref": ACTOR,
        "reviewer_ref": REVIEWER,
        "owner_ref": OWNER,
        "declared_overlaps": ["implementer=report_preparer"],
        "review_ref": "review.json",
        "review_date": AUTH_DATE,
    }
    return {
        "evidence_dir": evidence_dir,
        "evidence_root": root,
        "role_trace": role_trace,
        "run_result": run_result,
        "run_result_sha256": sha,
        "review": review,
    }


def _write_c06_bundle(root: Path, *, verdict: str = "PASS", include_case_c: bool = False) -> Path:
    directory = root / "c06-bundle"
    directory.mkdir(parents=True, exist_ok=True)
    driver_payload = b'{"driver": "ok"}\n'
    (directory / "driver-evidence.json").write_bytes(driver_payload)
    driver_sha = hashlib.sha256(driver_payload).hexdigest()
    isolation = [
        {"id": check_id, "status": "PASS", "detail": "check isole verifie"}
        for check_id in c06_constants.C06_CHECK_IDS
    ]
    event_count = 7 if include_case_c else 6
    functional = {
        "driver_exit_code": 0,
        "driver_completed": True,
        "expected_events": event_count,
        "e_new_events": event_count,
        "findings_count": 3,
        "cases_a": 3,
        "cases_b": 3,
        "cases_c": 1 if include_case_c else 0,
        "unattributable": 0,
    }
    classifications = []
    positive_rows = [
        ("new_host", "A"), ("new_port", "A"), ("mac_change", "A"),
        ("host_not_observed", "B"), ("new_host", "B"), ("host_ports_initialized", "B"),
    ]
    for index, (event_type, case) in enumerate(positive_rows, start=1):
        row_verdict = "PASS"
        reasons = ["cas positif verifie"]
        if verdict == "FAIL" and not include_case_c and index == 1:
            row_verdict = "FAIL"
            reasons = ["echec reel du cas positif A"]
        classifications.append(
            {
                "event_id": "e-%d" % index,
                "event_type": event_type,
                "case": case,
                "verdict": row_verdict,
                "reasons": reasons,
            }
        )
    if include_case_c:
        classifications.append(
            {
                "event_id": "e-c",
                "event_type": "new_host",
                "case": "C",
                "verdict": "FAIL",
                "reasons": ["liaison obligatoire absente"],
            }
        )
    computed_verdict, _ = c06_proof.decide_verdict(isolation, functional, classifications)
    assert computed_verdict == verdict
    context = {
        "os": "Linux",
        "kernel": "7.0.0-test",
        "runtime": "Python 3.12.3",
        "interface": "sxag-c06-run (sudo, arguments fixes)",
        "repo_commit": "b" * 40,
        "repo_dirty": False,
        "repo_path": "/home/anonymous/sentinelX",
        "suite_version": "4b.1",
        "launcher_path": "/usr/local/sbin/sxag-c06-run",
        "launcher_sha256": "c" * 64,
        "sudoers_sha256": "d" * 64,
        "runtime_python": "/opt/sxag-c06/venv/bin/python",
        "sudo_user": "anonymous",
        "started_at": "2026-12-21T09:00:00+00:00",
        "finished_at": "2026-12-21T09:05:00+00:00",
    }
    proof_doc = {
        "magic": c06_constants.PROOF_MAGIC,
        "version": c06_constants.PROOF_VERSION,
        "run_id": str(uuid.uuid4()),
        "suite_version": "4b.1",
        "date": AUTH_DATE,
        "verdict": verdict,
        "code": c06_constants.VERDICT_CODES[verdict],
        "context": context,
        "isolation": isolation,
        "functional": functional,
        "event_classifications": classifications,
        "limitations": ["test synthetique C06"],
        "evidence_files": {"driver-evidence.json": driver_sha},
    }
    c06_proof.validate_proof_document(proof_doc)
    verdict_doc = {
        "run_id": proof_doc["run_id"],
        "verdict": verdict,
        "code": c06_constants.VERDICT_CODES[verdict],
        "date": AUTH_DATE,
        "suite_version": "4b.1",
        "isolation": isolation,
        "functional": functional,
        "evidence_dir": str(directory),
    }
    c06_proof.validate_verdict_document(verdict_doc)
    (directory / "c06-linux-proof.json").write_text(
        json.dumps(proof_doc, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    (directory / "verdict.json").write_text(
        json.dumps(verdict_doc, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    files = {
        "c06-linux-proof.json": hashlib.sha256(
            (directory / "c06-linux-proof.json").read_bytes()
        ).hexdigest(),
        "verdict.json": hashlib.sha256(
            (directory / "verdict.json").read_bytes()
        ).hexdigest(),
        "driver-evidence.json": driver_sha,
    }
    (directory / "manifest.json").write_text(
        json.dumps({"files": files}, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return directory


def _registered(tmp_path: Path) -> tuple[Path, dict]:
    manifest = _manifest()
    registry_root = tmp_path / "registry"
    result = adapter.register_adapter(
        manifest,
        registry_root=registry_root,
        assignment=_assignment(),
        actor_ref=ACTOR,
        occurred_at=OCCURRED_AT,
    )
    assert result["status"] == "OK"
    return registry_root, manifest


def _fixture(tmp_path: Path, *, c06_verdict: str = "PASS", control_overrides=None):
    registry_root, manifest = _registered(tmp_path)
    tuple_doc = _tuple(manifest)
    auth = _authorization(manifest, tuple_doc)
    c11 = _write_c11_evidence(
        tmp_path / "evidence", manifest, tuple_doc, control_overrides=control_overrides
    )
    c06_dir = _write_c06_bundle(tmp_path, verdict=c06_verdict)
    inventory_before = {
        "files": [
            {"path": "opencode.json", "sha256": "1" * 64, "mode": "0644"},
            {"path": "sxag/adapters/opencode/rendered/opencode.json.derived", "sha256": "2" * 64},
        ],
        "runtime": "OpenCode Desktop service=2.6.6 api=2.6.6 cli=opencode v2.6.6",
    }
    inventory_after = copy.deepcopy(inventory_before)
    return {
        "registry_root": registry_root,
        "manifest": manifest,
        "tuple": tuple_doc,
        "auth": auth,
        "c11": c11,
        "c06_dir": c06_dir,
        "inventory_before": inventory_before,
        "inventory_after": inventory_after,
    }


def _activate(fx: dict, **overrides) -> dict:
    kwargs = {
        "registry_root": fx["registry_root"],
        "authorization": fx["auth"],
        "tuple_doc": fx["tuple"],
        "evidence_dir": fx["c11"]["evidence_dir"],
        "evidence_root": fx["c11"]["evidence_root"],
        "role_trace": fx["c11"]["role_trace"],
        "assignment": _assignment(),
        "c06_evidence_dir": fx["c06_dir"],
        "inventory_before": fx["inventory_before"],
        "inventory_after": fx["inventory_after"],
        "actor_ref": ACTOR,
        "occurred_at": OCCURRED_AT,
        "tx_id": "tx-lot6-activate",
    }
    kwargs.update(overrides)
    return activate_adapter(fx["manifest"], **kwargs)


def _event_types(registry_root: Path) -> list:
    return [event["event_type"] for event in read_journal(Registry(registry_root).journal_path)]


# --------------------------------------------------------------- autorisation

def test_validate_authorization_rejects_missing_test_general_old_and_agent_owner(tmp_path):
    manifest = _manifest()
    tuple_doc = _tuple(manifest)
    auth = _authorization(manifest, tuple_doc)
    assert validate_activation_authorization(
        auth, manifest=manifest, expected_tuple=tuple_doc, occurred_at=OCCURRED_AT
    )["authorization_ref"] == AUTH_REF
    with pytest.raises(BlockedError):
        validate_activation_authorization(
            None, manifest=manifest, expected_tuple=tuple_doc, occurred_at=OCCURRED_AT
        )
    for bad in (
        _authorization(manifest, tuple_doc, decision="TEST_ONLY"),
        _authorization(manifest, tuple_doc, authorization_ref="test-authorization:D15"),
        _authorization(manifest, tuple_doc, authorization_ref="owner-decision:D15"),
        _authorization(manifest, tuple_doc, owner_ref="agent:substitute"),
        _authorization(manifest, tuple_doc, owner_ref="agent/substitute"),
        _authorization(manifest, tuple_doc, owner_ref="NOT VERIFIED:OWNER"),
        _authorization(manifest, tuple_doc, authorization_ref="NOT VERIFIED:REF"),
        _authorization(manifest, tuple_doc, date="2020-01-01"),
        _authorization(manifest, tuple_doc, date="2026-12-22"),
        _authorization(manifest, tuple_doc, scope=""),
        _authorization(manifest, tuple_doc, capabilities=[]),
        _authorization(manifest, tuple_doc, capabilities=["FULL"]),
        _authorization(manifest, tuple_doc, capabilities=["inconnue"]),
    ):
        with pytest.raises(BlockedError):
            validate_activation_authorization(
                bad, manifest=manifest, expected_tuple=tuple_doc, occurred_at=OCCURRED_AT
            )
    other = copy.deepcopy(auth)
    other["tuple"]["permissions"] = "autre permission"
    with pytest.raises(BlockedError):
        validate_activation_authorization(
            other, manifest=manifest, expected_tuple=tuple_doc, occurred_at=OCCURRED_AT
        )


# ------------------------------------------------------------ refus / succes

def test_activation_without_authorization_is_refused_without_event(tmp_path):
    fx = _fixture(tmp_path)
    before = read_journal(Registry(fx["registry_root"]).journal_path)
    with pytest.raises(BlockedError):
        _activate(fx, authorization=None)
    after = read_journal(Registry(fx["registry_root"]).journal_path)
    assert after == before
    assert "activation_authorized" not in _event_types(fx["registry_root"])
    state = Registry(fx["registry_root"]).replay().state
    assert state["adapter_releases"][fx["manifest"]["adapter_release_id"]]["state"] == "PENDING"


def test_test_authorization_alone_is_refused_without_event(tmp_path):
    fx = _fixture(tmp_path)
    bad = _authorization(fx["manifest"], fx["tuple"], authorization_ref=TEST_AUTH)
    before = read_journal(Registry(fx["registry_root"]).journal_path)
    with pytest.raises(BlockedError):
        _activate(fx, authorization=bad)
    assert read_journal(Registry(fx["registry_root"]).journal_path) == before
    assert "activation_authorized" not in _event_types(fx["registry_root"])


def test_activation_with_different_tuple_is_refused(tmp_path):
    fx = _fixture(tmp_path)
    other_tuple = copy.deepcopy(fx["tuple"])
    other_tuple["permissions"] = "permissions elargies interdites"
    bad = _authorization(fx["manifest"], fx["tuple"], tuple=other_tuple)
    before = read_journal(Registry(fx["registry_root"]).journal_path)
    with pytest.raises(BlockedError):
        _activate(fx, authorization=bad)
    assert read_journal(Registry(fx["registry_root"]).journal_path) == before
    assert "activation_authorized" not in _event_types(fx["registry_root"])


def test_successful_activation_records_event_and_current_state(tmp_path):
    fx = _fixture(tmp_path)
    before_events = read_journal(Registry(fx["registry_root"]).journal_path)
    result = _activate(fx)
    assert result["status"] == "ACTIVATED"
    assert result["state"] == "CURRENT"
    assert result["event_type"] == "activation_authorized"
    journal = read_journal(Registry(fx["registry_root"]).journal_path)
    assert journal[: len(before_events)] == before_events
    types = [event["event_type"] for event in journal]
    assert types[-2:] == ["PREPARE", "activation_authorized"]
    closing = journal[-1]
    assert closing["payload"]["activation"]["authorization_ref"] == AUTH_REF
    assert closing["payload"]["activation"]["tuple_ref"] == tuple_reference(fx["tuple"])
    assert closing["payload"]["activation"]["c06_run_id"]
    registry = Registry(fx["registry_root"])
    verify = registry.verify()
    assert verify["status"] == "OK"
    state = registry.replay().state
    adapter_record = state["adapter_releases"][fx["manifest"]["adapter_release_id"]]
    assert adapter_record["state"] == "CURRENT"
    assert adapter_record["lifecycle"] == "CURRENT"
    assert adapter_record["activation_authorization_ref"] == AUTH_REF
    assert adapter_record["activation"]["reviewer_ref"] == REVIEWER
    assert adapter_record["activation"]["rollback_inventory_sha256"]
    # Le manifeste verifie reste PENDING/null, l'identifiant de release est stable.
    checked = _manifest()
    assert checked["lifecycle"] == "PENDING"
    assert checked["activation_authorization_ref"] is None
    assert checked["adapter_release_id"] == fx["manifest"]["adapter_release_id"]
    assert adapter.render_is_current(checked)


def test_activation_is_idempotent_and_refuses_other_authorization(tmp_path):
    fx = _fixture(tmp_path)
    first = _activate(fx)
    events_after = read_journal(Registry(fx["registry_root"]).journal_path)
    second = _activate(fx)
    assert second["status"] == "ALREADY_ACTIVE"
    assert second["state"] == "CURRENT"
    assert read_journal(Registry(fx["registry_root"]).journal_path) == events_after
    assert [
        event["event_type"] for event in events_after
    ].count("activation_authorized") == 1
    other_auth = _authorization(
        fx["manifest"], fx["tuple"], authorization_ref="owner-authorization:OTHER"
    )
    with pytest.raises(BlockedError):
        _activate(fx, authorization=other_auth)
    assert read_journal(Registry(fx["registry_root"]).journal_path) == events_after
    assert first["state_digest"] == Registry(fx["registry_root"]).verify()["state_digest"]


# ------------------------------------------------------- preuves C06 / C11

def test_c06_pass_bundle_has_only_positive_ab_classifications(tmp_path):
    fx = _fixture(tmp_path)
    c06 = verify_c06_bundle(fx["c06_dir"])
    assert c06["result"] == "PASS"
    proof = json.loads((fx["c06_dir"] / "c06-linux-proof.json").read_text(encoding="utf-8"))
    assert proof["functional"]["cases_c"] == 0
    assert all(
        row["case"] in ("A", "B") and row["verdict"] == "PASS"
        for row in proof["event_classifications"]
    )


def test_c06_bundle_with_case_c_fail_is_refused(tmp_path):
    c06_dir = _write_c06_bundle(tmp_path, verdict="FAIL", include_case_c=True)
    c06 = verify_c06_bundle(c06_dir)
    assert c06["result"] == "FAIL"
    assert c06["verdict"] == "FAIL"
    assert any("C" in reason for reason in c06["reasons"])


def test_c06_fail_bundle_is_never_converted_to_pass(tmp_path):
    fx = _fixture(tmp_path, c06_verdict="FAIL")
    c06 = verify_c06_bundle(fx["c06_dir"])
    assert c06["result"] == "FAIL"
    assert c06["verdict"] == "FAIL"
    before = read_journal(Registry(fx["registry_root"]).journal_path)
    with pytest.raises(BlockedError):
        _activate(fx)
    assert read_journal(Registry(fx["registry_root"]).journal_path) == before
    gate = evaluate_activation_gate(
        fx["manifest"],
        Registry(fx["registry_root"]).replay().state,
        authorization=fx["auth"],
        tuple_doc=fx["tuple"],
        evidence_dir=fx["c11"]["evidence_dir"],
        evidence_root=fx["c11"]["evidence_root"],
        role_trace=fx["c11"]["role_trace"],
        assignment=_assignment(),
        c06_evidence_dir=fx["c06_dir"],
        inventory_before=fx["inventory_before"],
        inventory_after=fx["inventory_after"],
        occurred_at=OCCURRED_AT,
    )
    assert gate["status"] == "BLOCKED"
    assert gate["c06"]["verdict"] == "FAIL"


def test_c06_missing_or_tampered_bundle_is_refused(tmp_path):
    fx = _fixture(tmp_path)
    assert verify_c06_bundle(tmp_path / "absent")["result"] == "BLOCKED"
    with pytest.raises(BlockedError):
        _activate(fx, c06_evidence_dir=tmp_path / "absent")
    # Alterer un fichier apres le manifeste -> digest divergent.
    (fx["c06_dir"] / "driver-evidence.json").write_bytes(b"tampered\n")
    c06 = verify_c06_bundle(fx["c06_dir"])
    assert c06["result"] == "BLOCKED"
    with pytest.raises(BlockedError):
        _activate(fx)


def test_c11_review_hash_mismatch_refuses_activation(tmp_path):
    fx = _fixture(tmp_path)
    run_path = fx["c11"]["evidence_dir"] / "run-result.json"
    run_path.write_bytes(run_path.read_bytes() + b"\n")
    with pytest.raises(BlockedError):
        _activate(fx)
    assert "activation_authorized" not in _event_types(fx["registry_root"])


def test_run_result_non_pass_or_control_failure_refuses_activation(tmp_path):
    fx = _fixture(tmp_path, control_overrides={"C05": "FAIL"})
    before = read_journal(Registry(fx["registry_root"]).journal_path)
    with pytest.raises(BlockedError):
        _activate(fx)
    assert read_journal(Registry(fx["registry_root"]).journal_path) == before


def test_run_result_overall_partial_refuses_activation(tmp_path):
    fx = _fixture(tmp_path)
    c11 = _write_c11_evidence(
        tmp_path / "evidence2", fx["manifest"], fx["tuple"], overall="PARTIAL"
    )
    with pytest.raises(BlockedError):
        _activate(
            fx,
            evidence_dir=c11["evidence_dir"],
            evidence_root=c11["evidence_root"],
            role_trace=c11["role_trace"],
        )


def test_role_assignment_divergent_from_role_trace_is_refused(tmp_path):
    fx = _fixture(tmp_path)
    bad_assignment = _assignment()
    bad_assignment["manifest_author"] = "agent:other-manifest-author"
    with pytest.raises(BlockedError):
        _activate(fx, assignment=bad_assignment)
    assert "activation_authorized" not in _event_types(fx["registry_root"])


def test_owner_delegated_to_agent_is_refused(tmp_path):
    fx = _fixture(tmp_path)
    trace = copy.deepcopy(fx["c11"]["role_trace"])
    trace["owner_ref"] = "agent:fake-owner"
    auth = _authorization(fx["manifest"], fx["tuple"], owner_ref="agent:fake-owner")
    before = read_journal(Registry(fx["registry_root"]).journal_path)
    with pytest.raises(BlockedError):
        _activate(fx, authorization=auth, role_trace=trace)
    assert read_journal(Registry(fx["registry_root"]).journal_path) == before


def test_c11_control_blocked_resolved_only_by_external_review_pass(tmp_path):
    fx = _fixture(
        tmp_path, control_overrides={"C06": "BLOCKED", "C11": "BLOCKED"}
    )
    assert fx["c11"]["run_result"]["overall"] == "PARTIAL"
    result = _activate(fx)
    assert result["status"] == "ACTIVATED"


def test_run_result_forged_pass_with_blocked_rows_is_refused(tmp_path):
    fx = _fixture(tmp_path)
    c11 = _write_c11_evidence(
        tmp_path / "evidence3",
        fx["manifest"],
        fx["tuple"],
        control_overrides={"C06": "BLOCKED", "C11": "BLOCKED"},
        overall="PASS",
    )
    with pytest.raises(BlockedError, match="overall divergent"):
        _activate(
            fx,
            evidence_dir=c11["evidence_dir"],
            evidence_root=c11["evidence_root"],
            role_trace=c11["role_trace"],
        )
    assert "activation_authorized" not in _event_types(fx["registry_root"])


def test_run_result_blocked_rows_without_external_pass_are_refused(tmp_path):
    fx = _fixture(tmp_path)
    c11 = _write_c11_evidence(
        tmp_path / "evidence4",
        fx["manifest"],
        fx["tuple"],
        control_overrides={"C06": "BLOCKED", "C11": "BLOCKED"},
    )
    with pytest.raises(BlockedError):
        _activate(
            fx,
            evidence_dir=c11["evidence_dir"],
            evidence_root=c11["evidence_root"],
            role_trace=c11["role_trace"],
            c06_evidence_dir=tmp_path / "c06-absent",
        )
    assert "activation_authorized" not in _event_types(fx["registry_root"])


# ---------------------------------------------------------- etats et transitions

def test_runtime_or_os_change_returns_stale(tmp_path):
    fx = _fixture(tmp_path)
    observed = copy.deepcopy(fx["tuple"])
    observed["os"] = "Autre OS apres changement"
    gate = evaluate_activation_gate(
        fx["manifest"],
        Registry(fx["registry_root"]).replay().state,
        authorization=fx["auth"],
        tuple_doc=fx["tuple"],
        evidence_dir=fx["c11"]["evidence_dir"],
        evidence_root=fx["c11"]["evidence_root"],
        role_trace=fx["c11"]["role_trace"],
        assignment=_assignment(),
        c06_evidence_dir=fx["c06_dir"],
        inventory_before=fx["inventory_before"],
        inventory_after=fx["inventory_after"],
        observed_context=observed,
        occurred_at=OCCURRED_AT,
    )
    assert gate["status"] == "STALE"
    before = read_journal(Registry(fx["registry_root"]).journal_path)
    with pytest.raises(BlockedError):
        _activate(fx, observed_context=observed)
    assert read_journal(Registry(fx["registry_root"]).journal_path) == before

    _activate(fx)
    stale = mark_activation_stale(
        fx["manifest"],
        registry_root=fx["registry_root"],
        reason="runtime/OS modifie",
        observed_context=observed,
        assignment=_assignment(),
        actor_ref=ACTOR,
        occurred_at="2026-12-21T11:00:00Z",
        tx_id="tx-lot6-stale",
    )
    assert stale["status"] == "STALE"
    registry = Registry(fx["registry_root"])
    state = registry.replay().state
    assert state["adapter_releases"][fx["manifest"]["adapter_release_id"]]["state"] == "STALE"
    types = [event["event_type"] for event in read_journal(registry.journal_path)]
    assert types[-2:] == ["PREPARE", "activation_stale_recorded"]
    assert "activation_authorized" in types
    assert evaluate_activation_gate(
        fx["manifest"], state, occurred_at=OCCURRED_AT
    )["status"] == "STALE"
    with pytest.raises(BlockedError):
        _activate(fx)


def test_revocation_records_event_and_preserves_history(tmp_path):
    fx = _fixture(tmp_path)
    _activate(fx)
    registry = Registry(fx["registry_root"])
    before = read_journal(registry.journal_path)
    result = revoke_activation(
        fx["manifest"],
        registry_root=fx["registry_root"],
        authorization_ref="owner-revocation:REVOKE-1",
        reason="decision proprietaire de retrait",
        assignment=_assignment(),
        actor_ref=ACTOR,
        occurred_at="2026-12-21T12:00:00Z",
        tx_id="tx-lot6-revoke",
    )
    assert result["status"] == "REVOKED"
    after = read_journal(registry.journal_path)
    assert after[: len(before)] == before
    assert [event["event_type"] for event in after[-2:]] == ["PREPARE", "activation_revoked"]
    assert [event["event_type"] for event in after].count("activation_authorized") == 1
    state = registry.replay().state
    assert state["adapter_releases"][fx["manifest"]["adapter_release_id"]]["state"] == "REVOKED"
    gate = evaluate_activation_gate(fx["manifest"], state, occurred_at=OCCURRED_AT)
    assert gate["status"] == "REVOKED"
    with pytest.raises(BlockedError):
        _activate(fx)


def test_pre_activation_failure_records_blocked_never_revocation(tmp_path):
    fx = _fixture(tmp_path)
    registry = Registry(fx["registry_root"])
    before = read_journal(registry.journal_path)
    result = record_runtime_failure(
        fx["manifest"],
        registry_root=fx["registry_root"],
        authorization_ref="owner-authorization:FAILURE-TEST",
        failure_ref="failure:LOT6-1",
        reason="echec runtime avant activation",
        assignment=_assignment(),
        actor_ref=ACTOR,
        occurred_at="2026-12-21T12:10:00Z",
        tx_id="tx-lot6-failure",
    )
    assert result["status"] == "BLOCKED"
    after = read_journal(registry.journal_path)
    assert after[: len(before)] == before
    types = [event["event_type"] for event in after]
    assert types[-2:] == ["PREPARE", "runtime_failure_recorded"]
    assert "activation_revoked" not in types
    assert "activation_authorized" not in types
    state = registry.replay().state
    assert state["adapter_releases"][fx["manifest"]["adapter_release_id"]]["state"] == "BLOCKED"
    assert evaluate_activation_gate(
        fx["manifest"], state, occurred_at=OCCURRED_AT
    )["status"] == "BLOCKED"
    with pytest.raises(BlockedError):
        revoke_activation(
            fx["manifest"],
            registry_root=fx["registry_root"],
            authorization_ref="owner-revocation:WRONG",
            reason="ne doit pas convertir BLOCKED en REVOKED",
            assignment=_assignment(),
            actor_ref=ACTOR,
            occurred_at="2026-12-21T12:20:00Z",
        )
    assert read_journal(registry.journal_path) == after


def test_registry_revocation_emits_registry_revoked(tmp_path):
    fx = _fixture(tmp_path)
    _activate(fx)
    result = revoke_registry_release(
        fx["manifest"],
        registry_root=fx["registry_root"],
        authorization_ref="owner-revocation:REGISTRY-1",
        reason="release retiree du Registry",
        assignment=_assignment(),
        actor_ref=ACTOR,
        occurred_at="2026-12-21T12:30:00Z",
        tx_id="tx-lot6-registry-revoke",
    )
    assert result["status"] == "REVOKED"
    registry = Registry(fx["registry_root"])
    events = read_journal(registry.journal_path)
    assert [event["event_type"] for event in events[-2:]] == ["PREPARE", "registry_revoked"]
    assert "activation_authorized" in [event["event_type"] for event in events]
    state = registry.replay().state
    assert state["adapter_releases"][fx["manifest"]["adapter_release_id"]]["state"] == "REVOKED"
    assert evaluate_activation_gate(
        fx["manifest"], state, occurred_at=OCCURRED_AT
    )["status"] == "REVOKED"


def test_rollback_inventories_identical_or_partial_never_success(tmp_path):
    before = {"files": [{"path": "opencode.json", "sha256": "1" * 64}], "mode": "0644"}
    after = copy.deepcopy(before)
    ok = verify_rollback_inventory(before, after)
    assert ok["status"] == "SUCCESS"
    changed = copy.deepcopy(before)
    changed["files"][0]["sha256"] = "9" * 64
    partial = verify_rollback_inventory(before, changed)
    assert partial["status"] == "PARTIAL"
    assert partial["success"] is False

    fx = _fixture(tmp_path)
    gate = evaluate_activation_gate(
        fx["manifest"],
        Registry(fx["registry_root"]).replay().state,
        authorization=fx["auth"],
        tuple_doc=fx["tuple"],
        evidence_dir=fx["c11"]["evidence_dir"],
        evidence_root=fx["c11"]["evidence_root"],
        role_trace=fx["c11"]["role_trace"],
        assignment=_assignment(),
        c06_evidence_dir=fx["c06_dir"],
        inventory_before=fx["inventory_before"],
        inventory_after=changed,
        occurred_at=OCCURRED_AT,
    )
    assert gate["status"] == "PARTIAL"
    with pytest.raises(BlockedError):
        _activate(fx, inventory_after=changed)
    assert "activation_authorized" not in _event_types(fx["registry_root"])

    _activate(fx)
    with pytest.raises(BlockedError):
        record_rollback_partial(
            fx["manifest"],
            registry_root=fx["registry_root"],
            reason="inventaires identiques",
            inventory_before=before,
            inventory_after=copy.deepcopy(before),
            recovery_ref="recovery:NOOP",
            assignment=_assignment(),
            actor_ref=ACTOR,
            occurred_at="2026-12-21T13:00:00Z",
        )
    result = record_rollback_partial(
        fx["manifest"],
        registry_root=fx["registry_root"],
        reason="restauration incomplete apres intervention",
        inventory_before=before,
        inventory_after=changed,
        recovery_ref="recovery:MANUAL-LOT6-1",
        assignment=_assignment(),
        actor_ref=ACTOR,
        occurred_at="2026-12-21T13:05:00Z",
        tx_id="tx-lot6-partial",
    )
    assert result["status"] == "PARTIAL"
    assert result["success"] is False
    registry = Registry(fx["registry_root"])
    events = read_journal(registry.journal_path)
    assert [event["event_type"] for event in events[-2:]] == ["PREPARE", "rollback_partial"]
    state = registry.replay().state
    record = state["adapter_releases"][fx["manifest"]["adapter_release_id"]]
    assert record["state"] == "PARTIAL"
    assert record["rollback_partial"]["success"] is False
    assert evaluate_activation_gate(
        fx["manifest"], state, occurred_at=OCCURRED_AT
    )["status"] == "PARTIAL"
    with pytest.raises(BlockedError):
        _activate(fx)


# ------------------------------------------------- transitions et reprise

def test_catalog_transitions_reject_invalid_states(tmp_path):
    fx = _fixture(tmp_path)
    state = Registry(fx["registry_root"]).replay().state
    release_id = fx["manifest"]["adapter_release_id"]
    from sxag.registry.catalog import apply_operations

    with pytest.raises(BlockedError):
        apply_operations(
            state,
            [
                {
                    "op": "mark_stale",
                    "entity": "adapter_releases",
                    "id": release_id,
                    "reason": "depuis PENDING",
                    "observed_context": {},
                    "recorded_at": OCCURRED_AT,
                }
            ],
        )
    with pytest.raises(BlockedError):
        apply_operations(
            state,
            [
                {
                    "op": "revoke_activation",
                    "entity": "adapter_releases",
                    "id": release_id,
                    "authorization_ref": "rev",
                    "reason": "depuis PENDING",
                    "recorded_at": OCCURRED_AT,
                }
            ],
        )
    with pytest.raises(BlockedError):
        apply_operations(
            state,
            [
                {
                    "op": "record_rollback_partial",
                    "entity": "adapter_releases",
                    "id": release_id,
                    "reason": "depuis PENDING",
                    "inventory_before_sha256": "1" * 64,
                    "inventory_after_sha256": "2" * 64,
                    "recovery_ref": "rec",
                    "recorded_at": OCCURRED_AT,
                }
            ],
        )


def test_governance_closing_event_must_match_operation(tmp_path):
    fx = _fixture(tmp_path)
    registry = Registry(fx["registry_root"])
    before = read_journal(registry.journal_path)
    activation = {
        "authorization_ref": AUTH_REF,
        "decision": "AUTHORIZED",
        "owner_ref": OWNER,
        "authorization_date": AUTH_DATE,
        "scope": "scope",
        "tuple": fx["tuple"],
        "tuple_ref": tuple_reference(fx["tuple"]),
        "run_id": fx["c11"]["run_result"]["run_id"],
        "run_result_sha256": fx["c11"]["run_result_sha256"],
        "reviewer_ref": REVIEWER,
        "review_id": "review-x",
        "review_verdict": "CONFORME",
        "test_authorization_ref": TEST_AUTH,
        "c06_run_id": "c06-run",
        "c06_proof_sha256": "1" * 64,
        "c06_bundle_manifest_sha256": "2" * 64,
        "rollback_inventory_sha256": "3" * 64,
        "capabilities": ["activation"],
        "conditions": [],
        "compensations": [],
        "activated_at": OCCURRED_AT,
    }
    operation = {
        "op": "activate",
        "entity": "adapter_releases",
        "id": fx["manifest"]["adapter_release_id"],
        "activation": activation,
    }
    with pytest.raises(BlockedError):
        registry.commit(
            [operation],
            tx_id="tx-bad-event",
            actor_ref=ACTOR,
            declared_role="implementer",
            occurred_at=OCCURRED_AT,
            assignment=_assignment(),
            closing_event_type="activation_revoked",
            closing_payload={"id": fx["manifest"]["adapter_release_id"]},
        )
    assert read_journal(registry.journal_path) == before
    # Mauvais scellement : l'evenement ne correspond pas a l'operation.
    with pytest.raises(BlockedError):
        registry.commit(
            [operation],
            tx_id="tx-bad-bind",
            actor_ref=ACTOR,
            declared_role="implementer",
            occurred_at=OCCURRED_AT,
            assignment=_assignment(),
            closing_event_type="activation_authorized",
            closing_payload={"activation": {**activation, "review_id": "autre"}},
        )
    assert read_journal(registry.journal_path) == before


def test_direct_pending_recovery_commit_rejected_for_governance(tmp_path):
    fx = _fixture(tmp_path)
    registry = Registry(fx["registry_root"])
    before = read_journal(registry.journal_path)
    # Une écriture directe du catalogue candidat sans cloture laisse PREPARE_PENDING.
    activation = {
        "authorization_ref": AUTH_REF,
        "decision": "AUTHORIZED",
        "owner_ref": OWNER,
        "authorization_date": AUTH_DATE,
        "scope": "scope",
        "tuple": fx["tuple"],
        "tuple_ref": tuple_reference(fx["tuple"]),
        "run_id": fx["c11"]["run_result"]["run_id"],
        "run_result_sha256": fx["c11"]["run_result_sha256"],
        "reviewer_ref": REVIEWER,
        "review_id": "review-x",
        "review_verdict": "CONFORME",
        "test_authorization_ref": TEST_AUTH,
        "c06_run_id": "c06-run",
        "c06_proof_sha256": "1" * 64,
        "c06_bundle_manifest_sha256": "2" * 64,
        "rollback_inventory_sha256": "3" * 64,
        "capabilities": ["activation"],
        "conditions": [],
        "compensations": [],
        "activated_at": OCCURRED_AT,
    }
    operation = {
        "op": "activate",
        "entity": "adapter_releases",
        "id": fx["manifest"]["adapter_release_id"],
        "activation": activation,
    }
    # Simule une interruption avant l'evenement de cloture.
    original_append = registry._write_catalog

    def write_then_explode(state, seq, event_hash):
        original_append(state, seq, event_hash)
        raise BlockedError("interruption simulee avant cloture")

    registry._write_catalog = write_then_explode
    with pytest.raises(BlockedError):
        registry.commit(
            [operation],
            tx_id="tx-interrupted",
            actor_ref=ACTOR,
            declared_role="implementer",
            occurred_at=OCCURRED_AT,
            assignment=_assignment(),
            closing_event_type="activation_authorized",
            closing_payload={"activation": activation},
        )
    registry._write_catalog = original_append
    assert registry.inspect()["status"] == "PREPARE_PENDING"
    with pytest.raises(BlockedError):
        registry.recovery_commit_pending(
            authorization_ref="owner-recovery:RECOVER-1",
            reviewer_ref=REVIEWER,
            actor_ref=ACTOR,
            occurred_at=OCCURRED_AT,
            assignment=_assignment(),
        )
    # Aucun evenement de cloture n'a ete ecrit ; le PREPARE reste en attente.
    assert [event["event_type"] for event in read_journal(registry.journal_path)][-1] == "PREPARE"


def _valid_activation_document(fx: dict) -> dict:
    return {
        "authorization_ref": AUTH_REF,
        "decision": "AUTHORIZED",
        "owner_ref": OWNER,
        "authorization_date": AUTH_DATE,
        "scope": "scope",
        "tuple": fx["tuple"],
        "tuple_ref": tuple_reference(fx["tuple"]),
        "run_id": fx["c11"]["run_result"]["run_id"],
        "run_result_sha256": fx["c11"]["run_result_sha256"],
        "reviewer_ref": REVIEWER,
        "review_id": "review-x",
        "review_verdict": "CONFORME",
        "test_authorization_ref": TEST_AUTH,
        "c06_run_id": "c06-run",
        "c06_proof_sha256": "1" * 64,
        "c06_bundle_manifest_sha256": "2" * 64,
        "rollback_inventory_sha256": "3" * 64,
        "capabilities": ["activation"],
        "conditions": [],
        "compensations": [],
        "activated_at": OCCURRED_AT,
    }


def test_normal_commit_cannot_close_governance_operation(tmp_path):
    fx = _fixture(tmp_path)
    registry = Registry(fx["registry_root"])
    before = read_journal(registry.journal_path)
    operation = {
        "op": "activate",
        "entity": "adapter_releases",
        "id": fx["manifest"]["adapter_release_id"],
        "activation": _valid_activation_document(fx),
    }
    with pytest.raises(BlockedError, match="COMMIT interdit"):
        registry.commit(
            [operation],
            tx_id="tx-normal-commit",
            actor_ref=ACTOR,
            declared_role="implementer",
            occurred_at=OCCURRED_AT,
            assignment=_assignment(),
        )
    assert read_journal(registry.journal_path) == before

    from sxag.registry import catalog as catalog_mod
    from sxag.registry import events as events_mod

    state = catalog_mod.empty_state(registry.journal_id)
    base_digest = catalog_mod.state_digest(state)
    target_digest = "a" * 64
    prepare = events_mod.build_event(
        journal_id=registry.journal_id,
        seq=1,
        event_type="PREPARE",
        tx_id="tx-forged",
        occurred_at=OCCURRED_AT,
        actor_ref=ACTOR,
        declared_role="implementer",
        payload={
            "base_seq": 0,
            "base_state_digest": base_digest,
            "target_state_digest": target_digest,
            "operations": [operation],
        },
        prev_event_hash=events_mod.ZERO_HASH,
    )
    commit = events_mod.build_event(
        journal_id=registry.journal_id,
        seq=2,
        event_type="COMMIT",
        tx_id="tx-forged",
        occurred_at=OCCURRED_AT,
        actor_ref=ACTOR,
        declared_role="implementer",
        payload={
            "prepare_seq": 1,
            "prepare_event_hash": prepare["event_hash"],
            "target_state_digest": target_digest,
        },
        prev_event_hash=prepare["event_hash"],
    )
    with pytest.raises(BlockedError, match="COMMIT interdit"):
        registry.replay([prepare, commit])


def test_gate_already_active_requires_same_authorization_and_tuple(tmp_path):
    fx = _fixture(tmp_path)
    _activate(fx)
    state = Registry(fx["registry_root"]).replay().state
    assert evaluate_activation_gate(
        fx["manifest"], state, authorization=fx["auth"], occurred_at=OCCURRED_AT
    )["status"] == "ALREADY_ACTIVE"
    assert evaluate_activation_gate(
        fx["manifest"], state, occurred_at=OCCURRED_AT
    )["status"] == "BLOCKED"
    other = _authorization(
        fx["manifest"], fx["tuple"], authorization_ref="owner-authorization:OTHER"
    )
    assert evaluate_activation_gate(
        fx["manifest"], state, authorization=other, occurred_at=OCCURRED_AT
    )["status"] == "BLOCKED"
    other_tuple = copy.deepcopy(fx["tuple"])
    other_tuple["permissions"] = "autre tuple"
    same_ref_other_tuple = _authorization(
        fx["manifest"], fx["tuple"], tuple=other_tuple
    )
    assert evaluate_activation_gate(
        fx["manifest"],
        state,
        authorization=same_ref_other_tuple,
        occurred_at=OCCURRED_AT,
    )["status"] == "BLOCKED"


def test_role_binding_rejects_not_verified_placeholders_for_all_roles(tmp_path):
    fx = _fixture(tmp_path)
    fields = {
        "implementer": "actor_ref",
        "manifest_author": "manifest_author_ref",
        "report_preparer": "report_preparer_ref",
        "reviewer": "reviewer_ref",
        "owner": "owner_ref",
    }
    for role, field in fields.items():
        trace = copy.deepcopy(fx["c11"]["role_trace"])
        assignment = _assignment()
        placeholder = "NOT VERIFIED:%s" % role.upper()
        trace[field] = placeholder
        assignment[role] = placeholder
        if role in ("implementer", "report_preparer"):
            # Maintenir le cumul declare valide pour atteindre le controle de placeholder.
            other_role = "report_preparer" if role == "implementer" else "implementer"
            other_field = fields[other_role]
            trace[other_field] = placeholder
            assignment[other_role] = placeholder
        with pytest.raises(BlockedError, match="placeholder"):
            adapter._validate_role_binding(trace, assignment, None, None)
