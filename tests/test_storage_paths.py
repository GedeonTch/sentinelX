"""Tests for core/storage_paths.py — paths, identity, permissions, root policy.

TOOL-01 (lot L0). All tests are filesystem-local and use tmp_path; no network,
no sudo, no real ~/.netlab access.
"""

import os
import stat

import pytest

import core.storage_paths as storage


def _uid() -> int:
    return os.geteuid() if hasattr(os, "geteuid") else 1000


# ---------------------------------------------------------------------------
# Path layout
# ---------------------------------------------------------------------------

def test_canonical_paths_are_derived_from_one_home(monkeypatch, tmp_path):
    monkeypatch.setattr(storage, "resolve_home", lambda: tmp_path)

    assert storage.netlab_home() == tmp_path / ".netlab"
    assert storage.sessions_dir() == tmp_path / ".netlab" / "sessions"
    assert storage.sentinel_dir() == tmp_path / ".netlab" / "sentinel"
    assert storage.control_dir("abc123") == tmp_path / ".netlab" / "sentinel" / "control"
    assert storage.reports_dir() == tmp_path / ".netlab" / "reports"
    assert storage.whitelist_path() == tmp_path / ".netlab" / "baseline_whitelist.yaml"


@pytest.mark.parametrize("value", ["", "..", "a/b", "a\\b", "x" * 65, "réseau", "NUL", "con"])
def test_invalid_components_are_rejected(value):
    with pytest.raises(ValueError):
        storage.validate_component(value, "network_id")


@pytest.mark.parametrize("value", ["abc123", "network-1", "A_b-9"])
def test_valid_components_are_accepted(value):
    assert storage.validate_component(value, "network_id") == value


# ---------------------------------------------------------------------------
# Root policy
# ---------------------------------------------------------------------------

def test_root_policy_is_posix_only(monkeypatch):
    monkeypatch.delattr(storage.os, "geteuid", raising=False)
    monkeypatch.setattr(storage, "effective_uid", lambda: None)
    monkeypatch.setattr(storage, "is_effective_root", lambda: False)

    storage.require_persistent_operation("test")  # must not raise


def test_root_policy_refuses_persistent_operation(monkeypatch):
    monkeypatch.setattr(storage, "is_effective_root", lambda: True)
    with pytest.raises(storage.RootOperationRefused) as exc:
        storage.require_persistent_operation("scan")
    assert "scan" in str(exc.value)
    assert "sudo" in str(exc.value)


# ---------------------------------------------------------------------------
# Inspection (read-only, never repairs)
# ---------------------------------------------------------------------------

def test_inspect_missing_path_reports_absence(tmp_path):
    state = storage.inspect_path(tmp_path / "missing")
    assert state.exists is False
    assert state.usable is True


def test_inspect_symlink_is_refused(tmp_path):
    target = tmp_path / "target"
    target.mkdir()
    link = tmp_path / "link"
    link.symlink_to(target)

    state = storage.inspect_path(link)
    assert state.exists is True
    assert state.is_symlink is True
    assert not state.usable
    assert any("symbolique" in problem for problem in state.problems)


def test_sqlite_sidecars_are_derived_from_the_database_path(tmp_path):
    wal, shm = storage.sqlite_sidecars(tmp_path / "session.db")
    assert wal == tmp_path / "session.db-wal"
    assert shm == tmp_path / "session.db-shm"


def test_foreign_owned_target_is_refused(monkeypatch, tmp_path):
    path = tmp_path / "session.db"
    path.write_text("x", encoding="utf-8")

    monkeypatch.setattr(storage, "effective_uid", lambda: _uid() + 1)

    with pytest.raises(storage.StoragePermissionError) as exc:
        storage.require_writable_target(path, "test")
    assert "détenu par" in str(exc.value)


def test_read_only_target_is_refused(monkeypatch, tmp_path):
    if not hasattr(os, "geteuid"):
        pytest.skip("POSIX permission bits required")
    path = tmp_path / "session.db"
    path.write_text("x", encoding="utf-8")
    path.chmod(0o400)
    try:
        with pytest.raises(storage.StoragePermissionError, match="droit d'écriture"):
            storage.require_writable_target(path, "test")
    finally:
        path.chmod(0o600)


def test_foreign_sidecar_is_refused(monkeypatch, tmp_path):
    path = tmp_path / "session.db"
    path.write_text("x", encoding="utf-8")
    sidecar = tmp_path / "session.db-wal"
    sidecar.write_text("x", encoding="utf-8")

    real_inspect = storage.inspect_path

    def fake_inspect(candidate):
        state = real_inspect(candidate)
        if state.path == sidecar:
            return storage.StoragePathState(
                state.path, True, False, False, True, _uid() + 1, state.gid,
                state.mode, state.problems,
            )
        return state

    monkeypatch.setattr(storage, "inspect_path", fake_inspect)

    with pytest.raises(storage.StoragePermissionError) as exc:
        storage.require_writable_target(path, "test", sidecars=True)
    assert "session.db-wal" in str(exc.value)


def test_ensure_directory_creates_missing_directory(monkeypatch, tmp_path):
    monkeypatch.setattr(storage, "is_effective_root", lambda: False)
    target = tmp_path / "a" / "b"

    assert storage.ensure_directory(target, "test") == target
    assert target.is_dir()


def test_ensure_directory_does_not_change_existing_mode(monkeypatch, tmp_path):
    monkeypatch.setattr(storage, "is_effective_root", lambda: False)
    target = tmp_path / "private"
    target.mkdir(mode=0o750)
    before = stat.S_IMODE(target.stat().st_mode)

    storage.ensure_directory(target, "test")
    assert stat.S_IMODE(target.stat().st_mode) == before


def test_ensure_directory_refuses_root(monkeypatch, tmp_path):
    monkeypatch.setattr(storage, "is_effective_root", lambda: True)
    target = tmp_path / "root-created"

    with pytest.raises(storage.RootOperationRefused):
        storage.ensure_directory(target, "test")
    assert not target.exists()


def test_ensure_directory_refuses_a_file_target(monkeypatch, tmp_path):
    monkeypatch.setattr(storage, "is_effective_root", lambda: False)
    target = tmp_path / "not-a-directory"
    target.write_text("x", encoding="utf-8")

    with pytest.raises(storage.StoragePermissionError, match="n'est pas un répertoire"):
        storage.ensure_directory(target, "test")


def test_target_mode_maximum_is_enforced(monkeypatch, tmp_path):
    path = tmp_path / "sentinel-run-x.db"
    path.write_text("x", encoding="utf-8")
    path.chmod(0o644)

    with pytest.raises(storage.StoragePermissionError, match="permissions trop ouvertes"):
        storage.require_writable_target(
            path, "test", create_target=True, target_mode=0o600
        )
