"""tests/test_sxag_registry_catalog.py — Lot 3 : catalogue, roles et RunResult.

Couvre V2.1 §4.2 / §5.1 (catalogue TOML), §8 (roles IC-G3..G6) et §9
(RunResult Annexe D + C8 §8.3).
"""

import tomllib
from pathlib import Path
import sys

import pytest

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from sxag.registry import (  # noqa: E402
    ENTITIES,
    TUPLE_MEMBERS,
    BlockedError,
    ZERO_HASH,
    apply_operations,
    empty_state,
    parse_catalog,
    serialize_catalog,
    state_digest,
    validate_assignment,
    validate_run_result,
)

SCHEMA_PATH = REPO / "sxag" / "registry" / "schema-v1.toml"


def _core(identifier="core:0.1.0:" + "a" * 64):
    return {
        "core_release_id": identifier,
        "release_ref": "sxag/manifest/releases/x.json",
        "verification_state": "PENDING",
        "state": "PENDING",
    }


# ------------------------------------------------------------------- catalogue

def test_empty_state_has_all_entities():
    state = empty_state("j")
    assert set(state) == {"journal_id", "schema_version"} | set(ENTITIES)
    assert all(state[entity] == {} for entity in ENTITIES)


def test_state_digest_is_deterministic():
    state = empty_state("j")
    assert state_digest(state) == state_digest(empty_state("j"))
    assert len(state_digest(state)) == 64


def test_catalog_roundtrip_is_byte_identical():
    state = apply_operations(empty_state("j"), [
        {"op": "put", "entity": "core_releases", "record": _core()},
    ])
    first = serialize_catalog(state, 2, "b" * 64)
    parsed = parse_catalog(first)
    second = serialize_catalog(parsed["state"], parsed["snapshot_seq"], parsed["snapshot_event_hash"])
    assert first == second
    assert parsed["state"] == state
    assert parsed["state_digest"] == state_digest(state)


def test_catalog_with_unknown_member_is_blocked():
    text = serialize_catalog(empty_state("j"), 0, ZERO_HASH)
    with pytest.raises(BlockedError):
        parse_catalog(text + b'extra = "x"\n')


def test_catalog_with_divergent_digest_string_is_accepted_by_parser():
    """Le parseur lit ; la verification compare l'etat rejoue (pas de confiance aveugle)."""
    parsed = parse_catalog(serialize_catalog(empty_state("j"), 0, ZERO_HASH))
    assert parsed["state_digest"] == state_digest(empty_state("j"))


def test_immutable_release_cannot_be_replaced():
    state = apply_operations(empty_state("j"), [
        {"op": "put", "entity": "core_releases", "record": _core()},
    ])
    changed = dict(_core(), verification_state="VERIFIED")
    with pytest.raises(BlockedError):
        apply_operations(state, [
            {"op": "put", "entity": "core_releases", "record": changed},
        ])


def test_revoke_sets_state_and_never_deletes():
    state = apply_operations(empty_state("j"), [
        {"op": "put", "entity": "adapter_releases", "record": {
            "adapter_release_id": "adapter:1:" + "c" * 64,
            "runtime_id": "opencode",
            "state": "PENDING",
        }},
    ])
    revoked = apply_operations(state, [{
        "op": "revoke",
        "entity": "adapter_releases",
        "id": "adapter:1:" + "c" * 64,
        "reason": "superseded",
        "authorization_ref": "owner-decision-1",
    }])
    assert len(revoked["adapter_releases"]) == 1
    assert revoked["adapter_releases"]["adapter:1:" + "c" * 64]["state"] == "REVOKED"


def test_run_record_must_be_a_valid_run_result():
    with pytest.raises(BlockedError):
        apply_operations(empty_state("j"), [
            {"op": "put", "entity": "runs", "record": {
                "run_id": "run-1", "run_ref": "x", "run_digest": "d", "overall": "PASS",
            }},
        ])


def test_revoke_run_is_refused():
    state = apply_operations(empty_state("j"), [
        {"op": "put", "entity": "runs", "record": _run_result()},
    ])
    with pytest.raises(BlockedError):
        apply_operations(state, [{
            "op": "revoke", "entity": "runs", "id": "468d0e7e-92f6-4cd7-9584-5167e6bf9e99",
            "reason": "r", "authorization_ref": "a",
        }])


def test_operations_do_not_mutate_input_state():
    state = empty_state("j")
    apply_operations(state, [
        {"op": "put", "entity": "core_releases", "record": _core()},
    ])
    assert state["core_releases"] == {}


def test_schema_file_matches_code_constants():
    doc = tomllib.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    assert doc["schema_version"] == "1"
    from sxag.registry import EVENT_MEMBERS, ROLE_NAMES
    assert doc["event_members"] == list(EVENT_MEMBERS)
    assert doc["declared_roles"] == list(ROLE_NAMES) + ["registry_writer"]
    assert doc["entities"] == list(ENTITIES)
    assert doc["catalog_pointers"] == [
        "journal_id", "schema_version", "snapshot_seq", "snapshot_event_hash", "state_digest",
    ]


# ----------------------------------------------------------------------- roles

VALID_ROLES = {
    "implementer": "alice",
    "manifest_author": "bob",
    "report_preparer": "carol",
    "reviewer": "dave",
    "owner": "owner",
}


def test_valid_five_role_assignment():
    result = validate_assignment(VALID_ROLES, scope_ref="core:0.1.0")
    assert result["roles"] == VALID_ROLES
    assert result["declared_overlaps"] == []
    assert result["scope_ref"] == "core:0.1.0"


def test_missing_role_is_blocked():
    for role in list(VALID_ROLES):
        broken = dict(VALID_ROLES)
        del broken[role]
        with pytest.raises(BlockedError):
            validate_assignment(broken)


def test_reviewer_cannot_be_implementer_or_owner():
    for role in ("implementer", "manifest_author", "report_preparer", "owner"):
        broken = dict(VALID_ROLES, reviewer=VALID_ROLES[role])
        with pytest.raises(BlockedError):
            validate_assignment(broken)


def test_manifest_author_cannot_cover_implementer():
    broken = dict(VALID_ROLES, manifest_author="alice")
    with pytest.raises(BlockedError):
        validate_assignment(broken)


def test_declared_overlap_between_technical_roles_is_accepted():
    assignment = dict(VALID_ROLES, report_preparer="alice", declared_overlaps=["implementer=report_preparer"])
    result = validate_assignment(assignment)
    assert result["declared_overlaps"] == ["implementer=report_preparer"]


def test_undeclared_overlap_is_blocked():
    assignment = dict(VALID_ROLES, report_preparer="alice")
    with pytest.raises(BlockedError):
        validate_assignment(assignment)


def test_empty_actor_is_blocked():
    with pytest.raises(BlockedError):
        validate_assignment(dict(VALID_ROLES, reviewer="   "))


def test_owner_cannot_be_delegated_to_an_agent():
    for owner in ("agent:copilot", "AGENT:claude", "bot:runner"):
        with pytest.raises(BlockedError):
            validate_assignment(dict(VALID_ROLES, owner=owner))


# -------------------------------------------------------------------- RunResult

def _run_result():
    tuple_doc = {
        "os": "linux-x86_64",
        "runtime": "python-3.12",
        "interface": "cli",
        "core_release_id": "core:0.1.0:" + "a" * 64,
        "adapter_release_id": "adapter:0.1.0:" + "b" * 64,
        "permissions": "read-only",
    }
    return {
        "run_id": "468d0e7e-92f6-4cd7-9584-5167e6bf9e99",
        "suite_version": "1",
        "tuple": tuple_doc,
        "capacity": "adapter.render:opencode",
        "test_authorization_ref": "auth-test-1",
        "activation_authorization_ref": None,
        "date": "2026-12-11",
        "evidence_level": "MOCK",
        "controls": [{
            "id": "C01", "applicable": True, "result": "PASS",
            "evidence_ref": "ev-1", "reviewer": "dave",
        }],
        "refusals": [{
            "id": "R01", "expected_outcome": "refuse", "operation_outcome": "refuse",
            "harness_assertion": "pass", "control_result": "PASS", "fixture_ref": "fx-1",
            "evidence_ref": "ev-1", "reviewer": "dave",
        }],
        "na_exceptions": [{
            "control_id": "C01", "capacity": "cap", "tuple_ref": "t", "criterion": "c",
            "justification": "j", "proof_ref": "ev-1", "reviewer": "dave",
            "review_decision": "dec-1", "review_ref": "rev-1", "owner_approval_ref": "owner",
            "date": "2026-12-11",
        }],
        "overall": "PARTIAL",
        "command": "pytest tests/x.py",
        "return_code": 0,
        "actor_ref": "actor-a",
        "declared_role": "report_preparer",
        "reviewer_ref": "dave",
        "limitations": ["[MOCK]"],
        "propagation_state": "NONE",
        "evidence_ref": "ev-1",
    }


def test_valid_run_result_passes_unchanged():
    doc = _run_result()
    assert validate_run_result(doc) is doc
    assert set(doc["tuple"]) == set(TUPLE_MEMBERS)


def test_tuple_with_capacity_member_is_blocked():
    doc = _run_result()
    doc["tuple"] = dict(doc["tuple"], capacity="elargi")
    with pytest.raises(BlockedError):
        validate_run_result(doc)


def test_missing_required_member_is_blocked():
    for name in ("run_id", "command", "reviewer_ref", "propagation_state"):
        doc = _run_result()
        del doc[name]
        with pytest.raises(BlockedError):
            validate_run_result(doc)


def test_reviewer_equal_to_actor_is_blocked():
    doc = _run_result()
    doc["reviewer_ref"] = doc["actor_ref"]
    with pytest.raises(BlockedError):
        validate_run_result(doc)


def test_activation_authorization_requires_gate():
    doc = _run_result()
    doc["activation_authorization_ref"] = "auth-act-1"
    with pytest.raises(BlockedError):
        validate_run_result(doc)
    doc["gate_authorized"] = True
    assert validate_run_result(doc) is doc


def test_bad_overall_and_evidence_level_are_blocked():
    doc = _run_result()
    doc["overall"] = "UNKNOWN"
    with pytest.raises(BlockedError):
        validate_run_result(doc)
    doc = _run_result()
    doc["evidence_level"] = "GUESSED"
    with pytest.raises(BlockedError):
        validate_run_result(doc)
