"""Lot 4A — RunResult : schema strict et validation bidirectionnelle."""

from __future__ import annotations

import copy
import json
import os
from pathlib import Path

import pytest

from sxag.harness.result import (
    build_run_result,
    control_row,
    refusal_row,
    tuple_ref,
    validate_na_exceptions,
)
from sxag.harness.runner import build_document
from sxag.registry.canonical import BlockedError
from sxag.registry.runresult import (
    NA_EXCEPTION_MEMBERS,
    NA_EXCEPTION_OPTIONAL_MEMBERS,
    validate_run_result,
)

TUPLE = {
    "os": "linux-x86_64",
    "runtime": "python-3.11.9",
    "interface": "cli",
    "core_release_id": "core:0.1.0:" + "a" * 64,
    "adapter_release_id": "adapter:0.1.0:" + "b" * 64,
    "permissions": "read-only",
}
CAPACITY = "adapter.render:opencode"


def _controls(c09_result="PASS"):
    rows = []
    for index in range(1, 13):
        cid = "C%02d" % index
        result = c09_result if cid == "C09" else "PASS"
        rows.append(control_row(cid, result, "lot-4a/" + cid))
    return rows


def _refusals():
    return [
        refusal_row("R%02d" % index, "comportement attendu", "DENIED", "PASS", "PASS",
                    "refusals/r.json", "lot-4a/R%02d" % index)
        for index in range(1, 7)
    ]


def _doc(**overrides):
    kwargs = dict(
        control_rows=_controls(),
        refusal_rows=_refusals(),
        tuple_doc=TUPLE,
        capacity=CAPACITY,
        command="python3 -m sxag.harness.runner",
        evidence_ref="sxag/evidence/lot-4a/run-1",
        limitations=["[MOCK]"],
        propagation_state="NONE",
        run_id="a6f2dc3e-0e61-4e16-a4bf-229ce277d7de",
        date="2026-12-12",
    )
    kwargs.update(overrides)
    return build_run_result(**kwargs)


def _raw(**overrides):
    """Document structurellement complet, sans validation prealable."""
    doc = _doc()
    mapping = {"control_rows": "controls", "refusal_rows": "refusals", "tuple_doc": "tuple"}
    for key, value in overrides.items():
        doc[mapping.get(key, key)] = value
    return doc


def _exception(control_id="C03", **overrides):
    row = {
        "control_id": control_id,
        "capacity": CAPACITY,
        "tuple_ref": tuple_ref(TUPLE),
        "criterion": "runtime strictement en lecture seule",
        "justification": "aucune ecriture exposee",
        "proof_ref": "exceptions/c03-proof.json",
        "reviewer": "copilot-independent-reviewer",
        "review_decision": "APPROVED",
        "review_ref": "exceptions/c03-review.json",
        "date": "2026-12-12",
    }
    row.update(overrides)
    return row


def test_na_exception_members_match_annexe_d():
    assert NA_EXCEPTION_MEMBERS == (
        "control_id",
        "capacity",
        "tuple_ref",
        "criterion",
        "justification",
        "proof_ref",
        "reviewer",
        "review_decision",
        "review_ref",
        "date",
    )
    assert NA_EXCEPTION_OPTIONAL_MEMBERS == ("owner_approval_ref",)


def test_valid_run_result_passes():
    doc = _doc()
    assert validate_run_result(doc) is doc
    assert doc["evidence_level"] == "MOCK"
    assert doc["activation_authorization_ref"] is None


def test_run_id_must_be_a_canonical_uuid():
    doc = _raw()
    doc["run_id"] = "not-a-uuid"
    with pytest.raises(BlockedError, match="run_id"):
        validate_run_result(doc)


def test_run_id_accepts_canonical_uuid():
    doc = _doc()
    assert validate_run_result(doc) is doc
    assert doc["run_id"] == "a6f2dc3e-0e61-4e16-a4bf-229ce277d7de"


def test_annexe_d_names_accepted_and_old_names_rejected():
    controls = _controls()
    controls[2] = control_row("C03", "N/A", "lot-4a/C03", applicable=False)
    doc = _doc(control_rows=controls, na_exceptions=[_exception()])
    validate_na_exceptions(doc)

    legacy = copy.deepcopy(doc)
    old = legacy["na_exceptions"][0]
    old["owner_approval_ref"] = "exceptions/c03-owner-approved.json"
    old["control"] = old.pop("control_id")
    old["tuple"] = old.pop("tuple_ref")
    old["evidence_ref"] = old.pop("proof_ref")
    old["decision"] = old.pop("review_decision")
    old["owner_approval"] = old.pop("owner_approval_ref")
    with pytest.raises(BlockedError):
        validate_run_result(legacy)


def test_owner_approval_is_optional_when_no_guarantee_is_reduced():
    doc = _raw(
        control_rows=_not_applicable("C03"),
        na_exceptions=[_exception()],
    )
    assert validate_run_result(doc) is doc
    validate_na_exceptions(doc)


def test_owner_approval_is_required_only_for_declared_reduction():
    doc = _raw(
        control_rows=_not_applicable("C03"),
        na_exceptions=[_exception()],
    )
    with pytest.raises(BlockedError, match="owner_approval_ref requis"):
        validate_na_exceptions(doc, owner_approval_required_for={"C03"})

    doc["na_exceptions"] = [
        _exception(owner_approval_ref="exceptions/c03-owner-approved.json")
    ]
    validate_na_exceptions(doc, owner_approval_required_for={"C03"})


def test_dangling_exception_evidence_references_are_rejected():
    doc = _raw(
        control_rows=_not_applicable("C03"),
        na_exceptions=[
            _exception(
                proof_ref="exceptions/missing-proof.json",
                review_ref="exceptions/missing-review.json",
            )
        ],
    )
    with pytest.raises(BlockedError, match="introuvable"):
        validate_na_exceptions(doc)


def test_present_but_empty_owner_approval_ref_is_rejected():
    doc = _raw(
        control_rows=_not_applicable("C03"),
        na_exceptions=[_exception(owner_approval_ref=None)],
    )
    with pytest.raises(BlockedError, match="owner_approval_ref"):
        validate_run_result(doc)


def _not_applicable(control_id="C03"):
    controls = _controls()
    index = int(control_id[1:]) - 1
    controls[index] = control_row(control_id, "N/A", "lot-4a/" + control_id, applicable=False)
    return controls


def test_c09_exception_rejected():
    # Le constructeur refuse deja C09 en N/A.
    with pytest.raises(BlockedError):
        _not_applicable("C09")
    # Une exception C09 fabriquee a la main est refusee par la validation.
    doc = _raw()
    doc["controls"][8] = dict(doc["controls"][8], applicable=False, result="N/A")
    doc["na_exceptions"] = [_exception("C09")]
    with pytest.raises(BlockedError):
        validate_na_exceptions(doc)


def test_applicable_false_without_exception_rejected():
    doc = _raw(control_rows=_not_applicable("C03"))
    with pytest.raises(BlockedError):
        validate_na_exceptions(doc)


def test_exception_on_applicable_control_rejected():
    doc = _raw(na_exceptions=[_exception()])
    with pytest.raises(BlockedError):
        validate_na_exceptions(doc)


def test_rejected_exception_does_not_satisfy():
    doc = _raw(
        control_rows=_not_applicable("C03"),
        na_exceptions=[_exception(review_decision="REJECTED")],
    )
    with pytest.raises(BlockedError):
        validate_na_exceptions(doc)


def test_proof_ref_cannot_replace_review_ref():
    doc = _raw(
        control_rows=_not_applicable("C03"),
        na_exceptions=[_exception(review_ref="lot-4a/C03")],
    )
    with pytest.raises(BlockedError):
        validate_na_exceptions(doc)


def test_wrong_tuple_exception_rejected():
    doc = _raw(
        control_rows=_not_applicable("C03"),
        na_exceptions=[_exception(tuple_ref="tuple:other")],
    )
    with pytest.raises(BlockedError):
        validate_na_exceptions(doc)


def test_same_actor_and_reviewer_rejected():
    doc = _raw()
    doc["reviewer_ref"] = doc["actor_ref"]
    with pytest.raises(BlockedError):
        validate_run_result(doc)


def test_activation_ref_requires_gate():
    with pytest.raises(BlockedError):
        _doc(activation_authorization_ref="activation-1")


def test_evidence_level_outside_list_rejected():
    doc = _raw()
    doc["evidence_level"] = "FULL"
    with pytest.raises(BlockedError):
        validate_run_result(doc)


def test_functional_level_never_set_by_builder():
    assert _doc()["evidence_level"] == "MOCK"


def test_missing_refusal_member_rejected():
    doc = _raw()
    del doc["refusals"][0]["fixture_ref"]
    with pytest.raises(BlockedError):
        validate_run_result(doc)


# --- Traçabilité du run : R1 (limitation C09) et R4 (evidence_ref reel) ---


def test_run_result_declares_the_c09_proof_verification_limit():
    """R2 : la preuve C09 persistee n'est pas authentifiable par un tiers."""
    result = build_document(date="2026-12-13")
    limitations = result["document"]["limitations"]
    assert any(
        "C09" in limitation and "nonce" in limitation and "tiers" in limitation
        for limitation in limitations
    )


def test_evidence_ref_default_lands_inside_the_repository(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    result = build_document(repo_root=repo, date="2026-12-13")
    doc = result["document"]
    assert doc["run_id"]
    assert doc["evidence_ref"] == "sxag/evidence/lot-4a/%s" % doc["run_id"]
    assert result["evidence_dir"] == repo / "sxag/evidence/lot-4a" / doc["run_id"]
    assert all(
        row["evidence_ref"] == doc["evidence_ref"] + "/run-result.json#" + row["id"]
        for row in doc["controls"] + doc["refusals"]
    )


def test_evidence_ref_follows_a_custom_out_inside_the_repository(tmp_path):
    repo = tmp_path / "repo"
    (repo / "sxag/evidence/lot-4a").mkdir(parents=True)
    result = build_document(
        repo_root=repo, evidence_dir=repo / "sxag/evidence/lot-4a/custom", date="2026-12-13"
    )
    doc = result["document"]
    assert doc["evidence_ref"] == "sxag/evidence/lot-4a/custom"
    assert result["evidence_dir"] == repo / "sxag/evidence/lot-4a/custom"


def test_evidence_ref_is_absolute_for_a_directory_outside_the_repository(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    outside = tmp_path / "outside-evidence"
    result = build_document(repo_root=repo, evidence_dir=outside, date="2026-12-13")
    doc = result["document"]
    assert doc["evidence_ref"] == str(outside.resolve())
    assert result["evidence_dir"] == outside


def test_runner_writes_where_the_run_result_points(tmp_path, monkeypatch):
    """R4 : le RunResult pointe vers le repertoire reellement ecrit."""
    if os.environ.get("SXAG_C09_RUN_ID"):
        pytest.skip("deja dans un lancement C09 instrumente")
    from sxag.harness.runner import run_and_write

    repo_root = Path(__file__).resolve().parents[1]
    out = tmp_path / "out-evidence"
    previous = os.umask(0o022)
    try:
        result = run_and_write(
            repo_root=repo_root, out=out, actor_ref="agent:probe-traceability"
        )
    finally:
        os.umask(previous)
    doc = result["document"]
    assert result["written_to"] == str(out)
    assert (out / "run-result.json").is_file()
    assert doc["evidence_ref"] == str(out.resolve())
    assert all(
        row["evidence_ref"] == doc["evidence_ref"] + "/run-result.json#" + row["id"]
        for row in doc["controls"] + doc["refusals"]
    )
    proof = json.loads((out / "c09-proof.json").read_text(encoding="utf-8"))
    assert proof["payload"]["run_id"] == doc["run_id"]
    log = (out / "execution-log.txt").read_text(encoding="utf-8")
    assert log.splitlines()[0] == "run_id=%s" % doc["run_id"]
    assert "nonce" not in proof["payload"]
