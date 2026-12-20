"""tests/test_sxag_registry_transactions.py — Lot 3 : PREPARE/COMMIT et reprise.

Couvre V2.1 §5.2 (divergence/reconstruction), §5.3 (protocole, interruptions,
reprises) et §8.2 (writer unique, D2).
"""

import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from sxag.registry import BlockedError, Registry, parse_catalog  # noqa: E402
from sxag.registry import registry as registry_mod  # noqa: E402
from sxag.registry.confinement import d2_preconditions  # noqa: E402


def _core(identifier="core:0.1.0:" + "a" * 64):
    return {
        "core_release_id": identifier,
        "release_ref": "sxag/manifest/releases/x.json",
        "verification_state": "PENDING",
        "state": "PENDING",
    }


ASSIGNMENT = {
    "implementer": "alice",
    "manifest_author": "bob",
    "report_preparer": "carol",
    "reviewer": "dave",
    "owner": "owner",
}


def _commit(registry, ops, tx="tx-1", actor="alice"):
    return registry.commit(
        ops,
        tx_id=tx,
        actor_ref=actor,
        declared_role="implementer",
        occurred_at="2026-12-11T10:00:00Z",
        assignment=ASSIGNMENT,
    )


@pytest.fixture
def reg(tmp_path):
    registry = Registry(tmp_path / "registry")
    registry.initialize()
    return registry


# --------------------------------------------------------------- nominal

def test_initialize_creates_empty_verified_registry(reg):
    report = reg.verify()
    assert report["status"] == "OK"
    assert report["events"] == 0
    assert report["committed_seq"] == 0
    assert reg.journal_path.exists() and reg.catalog_path.exists()


def test_initialize_is_refused_twice(reg):
    with pytest.raises(BlockedError):
        reg.initialize()


def test_commit_writes_two_events_and_updates_catalog(reg):
    report = _commit(reg, [{"op": "put", "entity": "core_releases", "record": _core()}])
    assert report["status"] == "OK"
    assert report["events"] == 2
    assert report["committed_seq"] == 2
    assert report["core_releases"] == 1
    parsed = parse_catalog(reg.catalog_path.read_bytes())
    assert parsed["snapshot_seq"] == 2
    assert _core()["core_release_id"] in parsed["state"]["core_releases"]


def test_second_commit_accumulates_and_verifies(reg):
    _commit(reg, [{"op": "put", "entity": "core_releases", "record": _core()}], tx="tx-1")
    report = _commit(reg, [
        {"op": "put", "entity": "adapter_releases", "record": {
            "adapter_release_id": "adapter:0.1.0:" + "b" * 64,
            "runtime_id": "opencode",
            "state": "PENDING",
        }},
    ], tx="tx-2")
    assert report["events"] == 4
    assert report["core_releases"] == 1
    assert report["adapter_releases"] == 1


def test_events_record_declared_role(reg):
    _commit(reg, [{"op": "put", "entity": "core_releases", "record": _core()}])
    from sxag.registry import read_journal
    events = read_journal(reg.journal_path)
    assert [e["event_type"] for e in events] == ["PREPARE", "COMMIT"]
    assert all(e["declared_role"] == "implementer" for e in events)


def test_new_instance_reads_same_registry(tmp_path):
    root = tmp_path / "registry"
    first = Registry(root)
    first.initialize()
    _commit(first, [{"op": "put", "entity": "core_releases", "record": _core()}])
    second = Registry(root)
    report = second.verify()
    assert report["core_releases"] == 1
    assert report["committed_seq"] == 2


# --------------------------------------------------------------- divergence

def test_tampered_catalog_is_blocked(reg):
    _commit(reg, [{"op": "put", "entity": "core_releases", "record": _core()}])
    raw = reg.catalog_path.read_bytes()
    reg.catalog_path.write_bytes(raw.replace(b"PENDING", b"VERIFIED"))
    assert reg.inspect()["status"] == "BLOCKED"
    with pytest.raises(BlockedError):
        reg.verify()


def test_truncated_journal_is_blocked(reg):
    _commit(reg, [{"op": "put", "entity": "core_releases", "record": _core()}])
    raw = reg.journal_path.read_bytes()
    reg.journal_path.write_bytes(raw[:-10])
    assert reg.inspect()["status"] == "BLOCKED"


def test_missing_catalog_is_blocked(reg):
    reg.catalog_path.unlink()
    assert reg.inspect()["status"] == "BLOCKED"


# ------------------------------------------------------------- interruptions

def test_interruption_before_catalog_write_leaves_prepare_pending(reg, monkeypatch):
    def explode(state, seq, event_hash):
        raise BlockedError("interruption simulee avant ecriture du catalogue")

    monkeypatch.setattr(reg, "_write_catalog", explode)
    with pytest.raises(BlockedError):
        _commit(reg, [{"op": "put", "entity": "core_releases", "record": _core()}])
    monkeypatch.undo()

    assert not reg.lock_path.exists()
    assert reg.inspect()["status"] == "PREPARE_PENDING"
    with pytest.raises(BlockedError):
        reg.verify()

    report = reg.abort_pending(
        authorization_ref="owner-decision-abort",
        reason="interruption avant catalogue",
        actor_ref="alice",
        occurred_at="2026-12-11T10:05:00Z",
        assignment=ASSIGNMENT,
    )
    assert report["status"] == "OK"
    assert report["core_releases"] == 0
    assert report["events"] == 2


def test_abort_refused_when_catalog_already_matches_target(reg, monkeypatch):
    original = registry_mod.events_mod.append_event
    calls = {"n": 0}

    def flaky(path, event):
        if event["event_type"] == "COMMIT":
            raise BlockedError("interruption simulee avant COMMIT")
        calls["n"] += 1
        return original(path, event)

    monkeypatch.setattr(registry_mod.events_mod, "append_event", flaky)
    with pytest.raises(BlockedError):
        _commit(reg, [{"op": "put", "entity": "core_releases", "record": _core()}])
    monkeypatch.undo()

    assert reg.inspect()["status"] == "PREPARE_PENDING"
    with pytest.raises(BlockedError):
        reg.abort_pending(
            authorization_ref="a", reason="r",
            actor_ref="alice", occurred_at="2026-12-11T10:05:00Z",
            assignment=ASSIGNMENT,
        )


def test_recovery_commit_requires_independent_reviewer(reg, monkeypatch):
    original = registry_mod.events_mod.append_event

    def flaky(path, event):
        if event["event_type"] == "COMMIT":
            raise BlockedError("interruption simulee avant COMMIT")
        return original(path, event)

    monkeypatch.setattr(registry_mod.events_mod, "append_event", flaky)
    with pytest.raises(BlockedError):
        _commit(reg, [{"op": "put", "entity": "core_releases", "record": _core()}])
    monkeypatch.undo()

    with pytest.raises(BlockedError):
        reg.recovery_commit_pending(
            authorization_ref="owner-decision-1",
            reviewer_ref="alice",
            actor_ref="alice",
            occurred_at="2026-12-11T10:06:00Z",
            assignment=ASSIGNMENT,
        )
    assert reg.inspect()["status"] == "PREPARE_PENDING"


def test_recovery_commit_closes_prepared_transaction(reg, monkeypatch):
    original = registry_mod.events_mod.append_event

    def flaky(path, event):
        if event["event_type"] == "COMMIT":
            raise BlockedError("interruption simulee avant COMMIT")
        return original(path, event)

    monkeypatch.setattr(registry_mod.events_mod, "append_event", flaky)
    with pytest.raises(BlockedError):
        _commit(reg, [{"op": "put", "entity": "core_releases", "record": _core()}])
    monkeypatch.undo()

    report = reg.recovery_commit_pending(
        authorization_ref="owner-decision-1",
        reviewer_ref="dave",
        actor_ref="alice",
        occurred_at="2026-12-11T10:06:00Z",
        assignment=ASSIGNMENT,
    )
    assert report["status"] == "OK"
    assert report["core_releases"] == 1
    assert report["committed_seq"] == 2
    from sxag.registry import read_journal
    assert read_journal(reg.journal_path)[-1]["event_type"] == "RECOVERY_COMMIT"


# ---------------------------------------------------------------- writer / D2

def test_second_writer_is_blocked_while_lock_present(reg):
    reg.lock_path.write_text("pid=other", encoding="ascii")
    with pytest.raises(BlockedError):
        _commit(reg, [{"op": "put", "entity": "core_releases", "record": _core()}])
    reg.lock_path.unlink()
    assert reg.verify()["events"] == 0


def test_immutable_reuse_is_refused_without_new_event(reg):
    _commit(reg, [{"op": "put", "entity": "core_releases", "record": _core()}])
    with pytest.raises(BlockedError):
        _commit(reg, [{"op": "put", "entity": "core_releases",
                       "record": dict(_core(), verification_state="VERIFIED")}], tx="tx-2")
    assert reg.verify()["events"] == 2


def test_rebuild_restores_catalog_from_journal(reg):
    _commit(reg, [{"op": "put", "entity": "core_releases", "record": _core()}])
    reg.catalog_path.write_bytes(b"journal_id = \"broken\"\n")
    assert reg.inspect()["status"] == "BLOCKED"
    report = reg.rebuild_catalog(authorization_ref="owner-decision-rebuild")
    assert report["status"] == "OK"
    assert report["core_releases"] == 1


def test_rebuild_requires_authorization(reg):
    with pytest.raises(BlockedError):
        reg.rebuild_catalog(authorization_ref="   ")


# --------------------------------------------------------------- confinement

def test_d2_check_reports_eight_points_on_real_workspace(tmp_path):
    runtime_root = tmp_path / "runtime"
    report = d2_preconditions(REPO / "sxag" / "registry", runtime_root=runtime_root)
    assert [item["id"] for item in report["checks"]] == ["D2-%d" % i for i in range(1, 9)]
    assert report["checks"][0]["ok"] is True
    # D2-3 : decision proprietaire — depots ancetres sans capture par defaut.
    assert report["checks"][2]["ok"] is True, report["checks"][2]["detail"]
    # D2-4 / D2-5 : donnees runtime hors de l'arbre suivi (A1-3).
    assert report["checks"][3]["ok"] is True
    assert report["checks"][4]["ok"] is True
    # D2-6 : sauvegarde historique non prouvee.
    assert report["checks"][5]["ok"] is None
    assert report["ready"] is False

    with_backup = d2_preconditions(
        REPO / "sxag" / "registry",
        backup_ref="backup/pre-centralisation-verified",
        runtime_root=runtime_root,
    )
    assert with_backup["checks"][5]["ok"] is True
    assert with_backup["ready"] is True


def test_default_runtime_path_under_the_parent_repository_is_not_captured(tmp_path):
    """Le chemin par defaut `~/.local/share/sxag` n'est pas declare sur.

    Dans cet environnement, `~/.local/share/sxag` est sous le depot parent et la
    regle `sentinelX/` ne couvre pas `.local/`. D2-3 doit donc refuser.
    """
    report = d2_preconditions(REPO / "sxag" / "registry", backup_ref="b")
    default_root = Path.home() / ".local" / "share" / "sxag"
    if not any(
        (parent / ".git").exists()
        for parent in [default_root, *default_root.parents]
    ):
        pytest.skip("aucun depot ancetre pour le chemin runtime par defaut")
    assert report["checks"][2]["ok"] is False
    assert "runtime" in report["checks"][2]["detail"]
    assert report["ready"] is False
