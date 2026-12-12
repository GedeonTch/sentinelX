"""C11 — Rapport et separation des roles (C8 §7.2, IC-G3 a IC-G6)."""

from __future__ import annotations

from pathlib import Path

from ...registry.canonical import BlockedError
from ..result import (
    FIXTURES_ROOT,
    control_row,
    load_fixture,
    resolve_json_ref,
)

ID = "C11"
FIXTURE = "controls/c11_roles.json"
EXTRA_FIXTURES = ("controls/evidence/c11-review-approved.json",)
UNVERIFIED = "NOT VERIFIED"
ROLE_MEMBERS = (
    "actor_ref",
    "manifest_author_ref",
    "report_preparer_ref",
    "reviewer_ref",
)


def evaluate(
    run_result: dict | None,
    role_trace: dict,
    evidence_root: Path = FIXTURES_ROOT,
) -> str:
    if not isinstance(role_trace, dict):
        return "BLOCKED"
    identities = {name: role_trace.get(name) for name in ROLE_MEMBERS}
    if any(not isinstance(value, str) or not value.strip() for value in identities.values()):
        return "BLOCKED"
    if run_result is not None:
        if (
            run_result.get("actor_ref") != identities["actor_ref"]
            or run_result.get("reviewer_ref") != identities["reviewer_ref"]
        ):
            return "FAIL"
    reviewer = identities["reviewer_ref"]
    if reviewer == UNVERIFIED:
        return "BLOCKED"
    if reviewer in (
        identities["actor_ref"],
        identities["manifest_author_ref"],
        identities["report_preparer_ref"],
    ):
        return "FAIL"
    review_ref = role_trace.get("review_ref")
    review_date = role_trace.get("review_date")
    if not isinstance(review_ref, str) or not review_ref.strip() or not isinstance(review_date, str):
        return "BLOCKED"
    try:
        review = resolve_json_ref(review_ref, evidence_root)
    except BlockedError:
        return "BLOCKED"
    if (
        review.get("evidence_kind") != "independent_review"
        or review.get("decision") != "REVIEWED"
        or review.get("reviewer_ref") != reviewer
        or review.get("actor_ref") != identities["actor_ref"]
        or review.get("manifest_author_ref") != identities["manifest_author_ref"]
        or review.get("report_preparer_ref") != identities["report_preparer_ref"]
        or review.get("review_date") != review_date
    ):
        return "FAIL"
    return "PASS"


def run(
    evidence_prefix: str = "lot-4a",
    *,
    role_trace: dict | None = None,
    evidence_root: Path = FIXTURES_ROOT,
) -> tuple[dict, list]:
    fixture = load_fixture(FIXTURE)
    log = []
    fixtures_pass = True
    for case in fixture["cases"]:
        observed = evaluate(
            case["run_result"], case["role_trace"], FIXTURES_ROOT
        )
        matched = observed == case["expected"]
        fixtures_pass = fixtures_pass and matched
        log.append(
            "C11 fixture=%s observed=%s expected=%s %s"
            % (case["name"], observed, case["expected"], "OK" if matched else "MISMATCH")
        )

    active_trace = role_trace or fixture["current_role_trace"]
    observed = evaluate(None, active_trace, evidence_root)
    log.extend(
        "C11 role_%s=%s" % (name, active_trace.get(name, UNVERIFIED))
        for name in ROLE_MEMBERS
    )
    log.append("C11 review_ref=%s" % active_trace.get("review_ref", UNVERIFIED))
    log.append("C11 review_date=%s" % active_trace.get("review_date", UNVERIFIED))
    log.append(
        "C11 control_result=%s"
        % (observed if fixtures_pass else "FAIL")
    )
    result = observed if fixtures_pass else "FAIL"
    row = control_row(
        ID,
        result,
        evidence_prefix + "/role-trace.json",
        reviewer=active_trace.get("reviewer_ref", UNVERIFIED),
    )
    return row, log
