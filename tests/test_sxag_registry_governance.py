"""tests/test_sxag_registry_governance.py — Lot 3 : gouvernance des ecritures.

Couvre les deux defauts releves en revue :
- validation obligatoire du RunResult sur toute operation `put` de l'entite
  `runs` (C8 §8.3, R8 Annexe D), avant toute ecriture PREPARE/COMMIT ;
- attribution obligatoire des cinq roles (C8 §8.4, IC-G3 a IC-G6) sur toute
  ecriture transactionnelle : `commit`, `abort` et `recovery-commit`.
"""

import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from sxag.registry import BlockedError, Registry, read_journal, state_digest  # noqa: E402
from sxag.registry import catalog as catalog_mod  # noqa: E402
from sxag.registry import registry as registry_mod  # noqa: E402


# ------------------------------------------------------------------- fixtures
def _assignment():
    return {
        "implementer": "alice",
        "manifest_author": "bob",
        "report_preparer": "carol",
        "reviewer": "dave",
        "owner": "owner",
    }


def _run_result(run_id="d1081e4f-91da-45fa-80a6-b1a66cf35bca"):
    return {
        "run_id": run_id,
        "suite_version": "1",
        "tuple": {
            "os": "linux-x86_64",
            "runtime": "python-3.12",
            "interface": "cli",
            "core_release_id": "core:0.1.0:" + "a" * 64,
            "adapter_release_id": "adapter:0.1.0:" + "b" * 64,
            "permissions": "read-only",
        },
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


def _run(run_id="d1081e4f-91da-45fa-80a6-b1a66cf35bca"):
    return {"op": "put", "entity": "runs", "record": _run_result(run_id)}


def _core(identifier="core:0.1.0:" + "c" * 64):
    return {
        "core_release_id": identifier,
        "release_ref": "sxag/manifest/releases/x.json",
        "verification_state": "PENDING",
        "state": "PENDING",
    }


def _core_put(identifier="core:0.1.0:" + "c" * 64):
    return {"op": "put", "entity": "core_releases", "record": _core(identifier)}


@pytest.fixture
def reg(tmp_path):
    registry = Registry(tmp_path / "registry")
    registry.initialize()
    return registry


def _commit(registry, ops, *, tx="tx-1", actor="alice", assignment=None, role="implementer"):
    return registry.commit(
        ops,
        tx_id=tx,
        actor_ref=actor,
        declared_role=role,
        occurred_at="2026-12-12T10:00:00Z",
        assignment=_assignment() if assignment is None else assignment,
    )


def _events(registry):
    return read_journal(registry.journal_path)


def _catalog_digest(registry):
    return catalog_mod.read_catalog(registry.catalog_path)["state_digest"]


def _assert_no_trace_after_rejection(registry, events_before, digest_before):
    assert _events(registry) == events_before
    assert _catalog_digest(registry) == digest_before
    assert not registry.lock_path.exists()
    assert registry.inspect()["status"] == "OK"


# ------------------------------------------------- defaut 1 : RunResult valide
def test_valid_run_result_is_accepted(reg):
    report = _commit(reg, [_run()])
    assert report["status"] == "OK"
    assert report["runs"] == 1
    assert report["events"] == 2


def test_run_result_round_trips_through_the_catalog(reg):
    _commit(reg, [_run()])
    parsed = catalog_mod.read_catalog(reg.catalog_path)
    stored = parsed["state"]["runs"]["d1081e4f-91da-45fa-80a6-b1a66cf35bca"]
    assert stored["capacity"] == "adapter.render:opencode"
    assert stored["activation_authorization_ref"] == ""
    assert parsed["state_digest"] == state_digest(parsed["state"])
    assert reg.verify()["runs"] == 1


def test_incomplete_run_result_is_refused_without_effect(reg):
    events_before = _events(reg)
    digest_before = _catalog_digest(reg)
    incomplete = _run_result()
    del incomplete["controls"]
    with pytest.raises(BlockedError):
        _commit(reg, [{"op": "put", "entity": "runs", "record": incomplete}])
    _assert_no_trace_after_rejection(reg, events_before, digest_before)


def test_minimal_garbage_run_result_is_refused(reg):
    events_before = _events(reg)
    digest_before = _catalog_digest(reg)
    with pytest.raises(BlockedError):
        _commit(reg, [{"op": "put", "entity": "runs",
                       "record": {"run_id": "x", "garbage": True}}])
    _assert_no_trace_after_rejection(reg, events_before, digest_before)


def test_extra_top_level_field_is_refused(reg):
    record = _run_result()
    record["garbage"] = True
    with pytest.raises(BlockedError):
        _commit(reg, [{"op": "put", "entity": "runs", "record": record}])


def test_extra_nested_field_is_refused(reg):
    record = _run_result()
    record["tuple"] = dict(record["tuple"], capacity="elargi")
    with pytest.raises(BlockedError):
        _commit(reg, [{"op": "put", "entity": "runs", "record": record}])

    record = _run_result()
    record["controls"] = [dict(record["controls"][0], extra="x")]
    with pytest.raises(BlockedError):
        _commit(reg, [{"op": "put", "entity": "runs", "record": record}])

    record = _run_result()
    record["refusals"] = [dict(record["refusals"][0], extra="x")]
    with pytest.raises(BlockedError):
        _commit(reg, [{"op": "put", "entity": "runs", "record": record}])


def test_mixed_transaction_leaves_no_partial_effect(reg):
    events_before = _events(reg)
    digest_before = _catalog_digest(reg)
    invalid = _run_result("run-2")
    del invalid["reviewer_ref"]
    with pytest.raises(BlockedError):
        _commit(reg, [_core_put(), {"op": "put", "entity": "runs", "record": invalid}])
    _assert_no_trace_after_rejection(reg, events_before, digest_before)


# --------------------------------------------- defaut 2 : cinq roles exiges
def test_commit_without_assignment_is_refused(reg):
    events_before = _events(reg)
    digest_before = _catalog_digest(reg)
    with pytest.raises(BlockedError):
        reg.commit(
            [_core_put()],
            tx_id="tx-1",
            actor_ref="alice",
            declared_role="implementer",
            occurred_at="2026-12-12T10:00:00Z",
        )
    _assert_no_trace_after_rejection(reg, events_before, digest_before)


def test_commit_with_missing_role_is_refused(reg):
    assignment = _assignment()
    del assignment["report_preparer"]
    with pytest.raises(BlockedError):
        _commit(reg, [_core_put()], assignment=assignment)
    assert _events(reg) == []


def test_commit_with_blank_identity_is_refused(reg):
    assignment = _assignment()
    assignment["manifest_author"] = "   "
    with pytest.raises(BlockedError):
        _commit(reg, [_core_put()], assignment=assignment)
    assert _events(reg) == []


def test_commit_with_reviewer_equal_to_implementer_is_refused(reg):
    assignment = _assignment()
    assignment["reviewer"] = assignment["implementer"]
    with pytest.raises(BlockedError):
        _commit(reg, [_core_put()], assignment=assignment)
    assert _events(reg) == []


def test_commit_with_owner_delegated_to_agent_is_refused(reg):
    assignment = _assignment()
    assignment["owner"] = "agent:copilot"
    with pytest.raises(BlockedError):
        _commit(reg, [_core_put()], assignment=assignment)
    assert _events(reg) == []


def test_commit_with_actor_not_holding_declared_role_is_refused(reg):
    with pytest.raises(BlockedError):
        _commit(reg, [_core_put()], actor="mallory", role="implementer")
    assert _events(reg) == []


def test_commit_with_conforming_assignment_is_accepted(reg):
    report = _commit(reg, [_core_put()])
    assert report["status"] == "OK"
    assert report["core_releases"] == 1


def _interrupt_before_catalog(reg, monkeypatch):
    """Le PREPARE est ecrit, le catalogue reste a l'etat anterieur."""
    def explode(state, seq, event_hash):
        raise BlockedError("interruption simulee avant ecriture du catalogue")

    monkeypatch.setattr(reg, "_write_catalog", explode)
    with pytest.raises(BlockedError):
        _commit(reg, [_core_put()])
    monkeypatch.undo()
    assert reg.inspect()["status"] == "PREPARE_PENDING"


def test_abort_without_assignment_is_refused(reg, monkeypatch):
    _interrupt_before_catalog(reg, monkeypatch)

    assert reg.inspect()["status"] == "PREPARE_PENDING"
    with pytest.raises(BlockedError):
        reg.abort_pending(
            authorization_ref="owner-decision-1",
            reason="interruption",
            actor_ref="alice",
            occurred_at="2026-12-12T10:05:00Z",
        )
    assert len(_events(reg)) == 1

    report = reg.abort_pending(
        authorization_ref="owner-decision-1",
        reason="interruption",
        actor_ref="alice",
        occurred_at="2026-12-12T10:05:00Z",
        assignment=_assignment(),
    )
    assert report["status"] == "OK"
    assert report["events"] == 2


def _interrupt_before_commit_event(reg, monkeypatch):
    """Le catalogue porte deja l'etat cible ; seul le COMMIT manque."""
    original = registry_mod.events_mod.append_event

    def flaky(path, event):
        if event["event_type"] == "COMMIT":
            raise BlockedError("interruption simulee avant COMMIT")
        return original(path, event)

    monkeypatch.setattr(registry_mod.events_mod, "append_event", flaky)
    with pytest.raises(BlockedError):
        _commit(reg, [_core_put()])
    monkeypatch.undo()
    assert reg.inspect()["status"] == "PREPARE_PENDING"


def test_recovery_commit_without_assignment_is_refused(reg, monkeypatch):
    _interrupt_before_commit_event(reg, monkeypatch)

    with pytest.raises(BlockedError):
        reg.recovery_commit_pending(
            authorization_ref="owner-decision-1",
            reviewer_ref="dave",
            actor_ref="alice",
            occurred_at="2026-12-12T10:06:00Z",
        )
    assert reg.inspect()["status"] == "PREPARE_PENDING"

    report = reg.recovery_commit_pending(
        authorization_ref="owner-decision-1",
        reviewer_ref="dave",
        actor_ref="alice",
        occurred_at="2026-12-12T10:06:00Z",
        assignment=_assignment(),
    )
    assert report["status"] == "OK"
    assert report["core_releases"] == 1
