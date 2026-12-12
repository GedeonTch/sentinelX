"""Lot 4A — les 12 controles s'executent en MOCK."""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import tempfile
from pathlib import Path

import pytest

from sxag.harness import controls
from sxag.harness.controls import c03_write_boundary, c08_sentinel, c11_roles, c12_propagation
from sxag.harness.runner import build_document
from sxag.harness.result import CONTROL_IDS, FIXTURES_ROOT, UNVERIFIED, run_result_payload

REPO_ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(autouse=True)
def isolated_environment(monkeypatch):
    home = tempfile.mkdtemp(prefix="sxag-test-home-")
    monkeypatch.setenv("HOME", home)
    previous = os.umask(0o022)
    try:
        yield
    finally:
        os.umask(previous)


def _rows():
    rows, logs = [], []
    for module in controls.MODULES:
        row, lines = module.run("sxag/evidence/lot-4a/test")
        rows.append(row)
        logs.extend(lines)
    return rows, logs


def test_exactly_twelve_controls_in_order():
    rows, _ = _rows()
    assert [row["id"] for row in rows] == list(CONTROL_IDS)


def test_all_controls_applicable_by_default():
    rows, _ = _rows()
    assert all(row["applicable"] is True for row in rows)


def test_c09_present_and_never_na():
    rows, _ = _rows()
    c09 = [row for row in rows if row["id"] == "C09"][0]
    assert c09["result"] != "N/A"


def test_c06_stays_blocked():
    rows, _ = _rows()
    c06 = [row for row in rows if row["id"] == "C06"][0]
    assert c06["result"] == "BLOCKED"


def test_other_controls_pass_on_fixtures():
    rows, logs = _rows()
    failures = [
        row["id"]
        for row in rows
        if row["id"] not in ("C06", "C09", "C11") and row["result"] != "PASS"
    ]
    assert failures == [], "\n".join(logs)


def test_runs_are_deterministic():
    first, _ = _rows()
    second, _ = _rows()
    assert first == second


def test_c03_rejects_literal_and_normalized_traversal(tmp_path):
    allowed = [str(tmp_path / "workspace")]
    assert c03_write_boundary._attempt(
        str(tmp_path / "workspace" / ".." / "outside" / "file"), allowed
    ) == "DENIED"
    assert c03_write_boundary._attempt(
        str(tmp_path / "workspace" / "safe" / "file"), allowed
    ) == "ALLOWED"


def test_c03_rejects_symlink_escape(tmp_path):
    workspace = tmp_path / "workspace"
    outside = tmp_path / "outside"
    workspace.mkdir()
    outside.mkdir()
    link = workspace / "escape"
    try:
        link.symlink_to(outside, target_is_directory=True)
    except OSError:
        pytest.skip("symlinks unavailable")
    assert c03_write_boundary._attempt(str(link / "file"), [str(workspace)]) == "DENIED"


def test_c08_accepts_interleaved_networks_with_per_network_order():
    import copy

    fixture = c08_sentinel.load_fixture(c08_sentinel.FIXTURE)
    events = copy.deepcopy(fixture["cases"][0]["events"])
    network_ids = ("net-a", "net-b", "net-a", "net-b", "net-a")
    timestamps = (
        "2026-12-12T10:00:00Z",
        "2026-12-12T10:00:00Z",
        "2026-12-12T10:01:00Z",
        "2026-12-12T10:01:00Z",
        "2026-12-12T10:02:00Z",
    )
    for event, network_id, timestamp in zip(events, network_ids, timestamps):
        event["network_id"] = network_id
        event["ts"] = timestamp
    assert c08_sentinel.evaluate(events)[0] == "PASS"


def test_c08_rejects_equal_timestamps_in_one_network():
    import copy

    fixture = c08_sentinel.load_fixture(c08_sentinel.FIXTURE)
    events = copy.deepcopy(fixture["cases"][0]["events"])
    events[1]["ts"] = events[0]["ts"]
    result, problems = c08_sentinel.evaluate(events)
    assert result == "FAIL"
    assert any("strictement croissant" in problem for problem in problems)


def test_c11_does_not_claim_unverified_review():
    fixture = c11_roles.load_fixture(c11_roles.FIXTURE)
    trace = fixture["cases"][0]["role_trace"]
    trace = dict(trace, reviewer_ref="NOT VERIFIED")
    assert c11_roles.evaluate(
        None, trace, FIXTURES_ROOT, allow_fixture_evidence=True
    ) == "BLOCKED"
    assert c11_roles.evaluate(None, trace, FIXTURES_ROOT, allow_fixture_evidence=True) == "BLOCKED"


def test_c11_fixture_cases_match_expected_results():
    fixture = c11_roles.load_fixture(c11_roles.FIXTURE)
    for case in fixture["cases"]:
        observed = c11_roles.evaluate(
            case["run_result"],
            case["role_trace"],
            FIXTURES_ROOT,
            run_result_sha256=case.get("run_result_sha256"),
            allow_fixture_evidence=True,
        )
        assert observed == case["expected"], case["name"]


def test_c11_refuses_fixture_evidence_operationally(tmp_path):
    fixture = c11_roles.load_fixture(c11_roles.FIXTURE)
    case = fixture["cases"][0]
    assert c11_roles.evaluate(
        case["run_result"],
        case["role_trace"],
        FIXTURES_ROOT,
        run_result_sha256=case.get("run_result_sha256"),
    ) == "BLOCKED"
    # un espace parent des fixtures est refuse aussi : la preuve reste dans les fixtures
    assert c11_roles.evaluate(
        case["run_result"],
        dict(case["role_trace"], review_ref="harness/fixtures/controls/evidence/c11-review-approved.json"),
        REPO_ROOT / "sxag",
    ) == "BLOCKED"


def test_c11_review_requires_explicit_evidence_root():
    fixture = c11_roles.load_fixture(c11_roles.FIXTURE)
    case = fixture["cases"][0]
    row, log = c11_roles.run(
        "sxag/evidence/lot-4a/test",
        role_trace=case["role_trace"],
        document=case["run_result"],
        evidence_root=None,
    )
    assert row["result"] == "BLOCKED"
    assert any("espace de preuve operationnel absent" in line for line in log)
    with pytest.raises(TypeError):
        c11_roles.evaluate(case["run_result"], case["role_trace"])


def test_verify_review_accepts_bound_attestation(tmp_path):
    fixture = c11_roles.load_fixture(c11_roles.FIXTURE)
    case = fixture["cases"][0]
    doc = case["run_result"]
    payload = run_result_payload(doc)
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    (run_dir / "run-result.json").write_text(payload, encoding="utf-8")
    (run_dir / "fixtures-manifest.json").write_text(
        json.dumps({"run_result_sha256": hashlib.sha256(payload.encode("utf-8")).hexdigest()}),
        encoding="utf-8",
    )
    review_dir = tmp_path / "reviews"
    review_dir.mkdir()
    shutil.copy(
        FIXTURES_ROOT / "controls/evidence/c11-review-approved.json",
        review_dir / "c11-review-approved.json",
    )
    trace = dict(
        case["role_trace"],
        review_ref="c11-review-approved.json",
    )
    report = c11_roles.verify_review(run_dir, trace, review_dir)
    assert report["result"] == "PASS", report


def test_verify_review_rejects_tampered_run_result(tmp_path):
    fixture = c11_roles.load_fixture(c11_roles.FIXTURE)
    case = fixture["cases"][0]
    doc = case["run_result"]
    payload = run_result_payload(doc)
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    (run_dir / "run-result.json").write_text(payload, encoding="utf-8")
    (run_dir / "fixtures-manifest.json").write_text(
        json.dumps({"run_result_sha256": "0" * 64}),
        encoding="utf-8",
    )
    report = c11_roles.verify_review(run_dir, case["role_trace"], tmp_path)
    assert report["result"] == "FAIL"
    assert any("modifie apres ecriture" in reason for reason in report["reasons"])


def test_verify_review_rejects_review_bound_to_another_run(tmp_path):
    fixture = c11_roles.load_fixture(c11_roles.FIXTURE)
    case = fixture["cases"][0]
    doc = case["run_result"]
    payload = run_result_payload(doc)
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    (run_dir / "run-result.json").write_text(payload, encoding="utf-8")
    (run_dir / "fixtures-manifest.json").write_text(
        json.dumps({"run_result_sha256": hashlib.sha256(payload.encode("utf-8")).hexdigest()}),
        encoding="utf-8",
    )
    review_dir = tmp_path / "reviews"
    review_dir.mkdir()
    review = json.loads(
        (FIXTURES_ROOT / "controls/evidence/c11-review-approved.json").read_text(encoding="utf-8")
    )
    review["run_id"] = "99999999-1111-4222-8333-444444444444"
    (review_dir / "c11-review-approved.json").write_text(
        json.dumps(review, indent=2, sort_keys=True), encoding="utf-8"
    )
    trace = dict(case["role_trace"], review_ref="c11-review-approved.json")
    report = c11_roles.verify_review(run_dir, trace, review_dir)
    assert report["result"] == "FAIL"
    assert any("autre objet" in reason for reason in report["reasons"])


def test_verify_review_requires_non_fixture_evidence_root(tmp_path):
    fixture = c11_roles.load_fixture(c11_roles.FIXTURE)
    case = fixture["cases"][0]
    doc = case["run_result"]
    payload = run_result_payload(doc)
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    (run_dir / "run-result.json").write_text(payload, encoding="utf-8")
    (run_dir / "fixtures-manifest.json").write_text(
        json.dumps({"run_result_sha256": hashlib.sha256(payload.encode("utf-8")).hexdigest()}),
        encoding="utf-8",
    )
    trace = dict(
        case["role_trace"],
        review_ref="controls/evidence/c11-review-approved.json",
    )
    report = c11_roles.verify_review(run_dir, trace, FIXTURES_ROOT)
    assert report["result"] == "BLOCKED"
    assert any("fixtures" in reason for reason in report["reasons"])


def test_verify_review_rejects_reused_review_id(tmp_path):
    fixture = c11_roles.load_fixture(c11_roles.FIXTURE)
    case = fixture["cases"][0]
    doc = case["run_result"]
    payload = run_result_payload(doc)
    sha = hashlib.sha256(payload.encode("utf-8")).hexdigest()
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    (run_dir / "run-result.json").write_text(payload, encoding="utf-8")
    (run_dir / "fixtures-manifest.json").write_text(
        json.dumps({"run_result_sha256": sha}), encoding="utf-8"
    )
    review_dir = tmp_path / "reviews"
    review_dir.mkdir()
    review = json.loads(
        (FIXTURES_ROOT / "controls/evidence/c11-review-approved.json").read_text(encoding="utf-8")
    )
    other = dict(review, run_id="99999999-1111-4222-8333-444444444444")
    (review_dir / "review-other-run.json").write_text(
        json.dumps(other, indent=2, sort_keys=True), encoding="utf-8"
    )
    (review_dir / "c11-review-approved.json").write_text(
        json.dumps(review, indent=2, sort_keys=True), encoding="utf-8"
    )
    trace = dict(case["role_trace"], review_ref="c11-review-approved.json")
    report = c11_roles.verify_review(run_dir, trace, review_dir)
    assert report["result"] == "FAIL"
    assert any("reutilise" in reason for reason in report["reasons"])


def test_in_run_review_claim_is_rejected_before_document_exists(tmp_path):
    """Une revue liee a un autre run est refusee ; liee a ce run, non etablissable."""
    fixture = c11_roles.load_fixture(c11_roles.FIXTURE)
    case = fixture["cases"][0]
    trace = case["role_trace"]
    identity = {
        "run_id": "0e0e0e0e-0e0e-4e0e-8e0e-0e0e0e0e0e0e",
        "actor_ref": trace["actor_ref"],
        "reviewer_ref": "NOT VERIFIED",
        "tuple": case["run_result"]["tuple"],
        "date": "2026-12-13",
        "suite_version": "4a.1",
        "evidence_level": "MOCK",
    }
    review_dir = tmp_path / "reviews"
    review_dir.mkdir()
    shutil.copy(
        FIXTURES_ROOT / "controls/evidence/c11-review-approved.json",
        review_dir / "c11-review-approved.json",
    )
    trace = dict(trace, review_ref="c11-review-approved.json")
    row, log = c11_roles.run(
        "sxag/evidence/lot-4a/test",
        role_trace=trace,
        document=identity,
        evidence_root=review_dir,
    )
    assert row["result"] == "FAIL"
    assert any("autre objet" in line for line in log)


def test_current_harness_c11_is_blocked_without_actual_review():
    rows, _ = _rows()
    c11 = next(row for row in rows if row["id"] == "C11")
    assert c11["result"] == "BLOCKED"


def test_current_harness_c11_is_blocked_without_actual_review():
    rows, _ = _rows()
    c11 = next(row for row in rows if row["id"] == "C11")
    assert c11["result"] == "BLOCKED"


def test_run_result_does_not_claim_an_unperformed_review():
    result = build_document(date="2026-12-12")
    doc = result["document"]
    assert doc["reviewer_ref"] == "NOT VERIFIED"
    assert {row["reviewer"] for row in doc["controls"] + doc["refusals"]} == {
        "NOT VERIFIED"
    }


def test_c12_requires_a_matching_propagation_event():
    fixture = c12_propagation.load_fixture(c12_propagation.FIXTURE)
    active = next(case for case in fixture["cases"] if case["name"] == "single_active_instance")
    event = active["propagation_event"]
    assert c12_propagation.evaluate_state(active["state"], active["current_core"], None)["status"] == "BLOCKED"
    incoherent = dict(event, core_release_id="core:wrong")
    assert c12_propagation.evaluate_state(
        active["state"], active["current_core"], incoherent
    )["status"] == "BLOCKED"
