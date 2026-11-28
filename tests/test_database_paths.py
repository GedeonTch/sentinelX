"""Tests for the single non-credential storage resolver (TOOL-01 L0).

Contract under test:
- a normal user uses Path.home(); residual SUDO_* never redirects it;
- SUDO_USER / SUDO_UID are honoured only when the effective UID is 0;
- SUDO_USER=root or SUDO_UID=0 is a direct root run;
- incoherent or unresolvable sudo metadata fails instead of using /root;
- persistent writes are refused under effective root;
- session and Sentinel DB paths both come from the same resolver.
"""

from pathlib import Path
from types import SimpleNamespace

import pytest

import core.database as db
import core.storage_paths as storage


SESSION = "session-path-test"
NETWORK = "network-path-test"


@pytest.fixture
def non_root(monkeypatch, tmp_path: Path):
    """Simulate a normal POSIX user whose home is tmp_path."""
    monkeypatch.setattr(storage, "effective_uid", lambda: 1000)
    monkeypatch.setattr(Path, "home", staticmethod(lambda: tmp_path))
    return tmp_path


@pytest.fixture
def root(monkeypatch):
    """Simulate an effective root process."""
    monkeypatch.setattr(storage, "effective_uid", lambda: 0)
    monkeypatch.setattr(storage, "is_effective_root", lambda: True)
    return monkeypatch


def test_normal_user_uses_path_home(non_root: Path, monkeypatch):
    monkeypatch.delenv("SUDO_USER", raising=False)
    monkeypatch.delenv("SUDO_UID", raising=False)

    assert db.get_db_path(SESSION) == non_root / ".netlab" / "sessions" / f"{SESSION}.db"
    assert db.get_sentinel_db_path(NETWORK) == non_root / ".netlab" / "sentinel" / f"{NETWORK}.db"


def test_residual_sudo_metadata_never_redirects_a_normal_user(non_root: Path, monkeypatch):
    real_home = non_root
    monkeypatch.setenv("SUDO_USER", "attacker")
    monkeypatch.setenv("SUDO_UID", "4242")
    monkeypatch.setattr(
        storage, "_lookup_by_name",
        lambda name: SimpleNamespace(pw_name=name, pw_uid=4242, pw_dir="/tmp/elsewhere"),
    )
    monkeypatch.setattr(
        storage, "_lookup_by_uid",
        lambda uid: SimpleNamespace(pw_name="attacker", pw_uid=uid, pw_dir="/tmp/elsewhere"),
    )

    assert storage.resolve_home() == real_home
    assert db.get_db_path(SESSION).parent == real_home / ".netlab" / "sessions"


def test_sudo_user_resolves_invoking_home_only_under_root(root, tmp_path: Path):
    real_home = tmp_path / "real-user"
    root.setenv("SUDO_USER", "real-user")
    root.setenv("SUDO_UID", "1001")
    root.setattr(
        storage, "_lookup_by_name",
        lambda name: SimpleNamespace(pw_name=name, pw_uid=1001, pw_dir=str(real_home)),
    )
    root.setattr(
        storage, "_lookup_by_uid",
        lambda uid: SimpleNamespace(pw_name="real-user", pw_uid=uid, pw_dir=str(real_home)),
    )

    identity = storage.resolve_identity()
    assert identity.source == "sudo-user"
    assert identity.home == real_home
    assert identity.is_root is True


def test_sudo_uid_is_used_when_sudo_user_is_absent(root, tmp_path: Path):
    real_home = tmp_path / "uid-user"
    root.delenv("SUDO_USER", raising=False)
    root.setenv("SUDO_UID", "1001")
    root.setattr(
        storage, "_lookup_by_uid",
        lambda uid: SimpleNamespace(pw_name="uid-user", pw_uid=uid, pw_dir=str(real_home)),
    )

    assert storage.resolve_identity().home == real_home


def test_sudo_user_root_is_a_direct_root_run(root, tmp_path: Path):
    root.setenv("SUDO_USER", "root")
    root.delenv("SUDO_UID", raising=False)
    root.setattr(Path, "home", staticmethod(lambda: tmp_path / "root-home"))
    root.setattr(
        storage, "_lookup_by_uid",
        lambda uid: SimpleNamespace(pw_name="root", pw_uid=uid, pw_dir=str(tmp_path / "root-home")),
    )

    identity = storage.resolve_identity()
    assert identity.source == "root-direct"
    assert identity.is_root is True


def test_sudo_uid_zero_is_a_direct_root_run(root, tmp_path: Path):
    root.delenv("SUDO_USER", raising=False)
    root.setenv("SUDO_UID", "0")
    root.setattr(Path, "home", staticmethod(lambda: tmp_path / "root-home"))
    root.setattr(
        storage, "_lookup_by_uid",
        lambda uid: SimpleNamespace(pw_name="root", pw_uid=uid, pw_dir=str(tmp_path / "root-home")),
    )

    assert storage.resolve_identity().source == "root-direct"


def test_incoherent_sudo_metadata_is_refused(root):
    root.setenv("SUDO_USER", "alice")
    root.setenv("SUDO_UID", "1002")
    root.setattr(
        storage, "_lookup_by_name",
        lambda name: SimpleNamespace(pw_name=name, pw_uid=1001, pw_dir="/home/alice"),
    )
    root.setattr(
        storage, "_lookup_by_uid",
        lambda uid: SimpleNamespace(pw_name="bob", pw_uid=uid, pw_dir="/home/bob"),
    )

    with pytest.raises(storage.StoragePathError, match="incohérentes"):
        storage.resolve_identity()


def test_unresolvable_sudo_identity_refuses_root_fallback(root):
    root.setenv("SUDO_USER", "missing-user")
    root.delenv("SUDO_UID", raising=False)
    root.setattr(storage, "_lookup_by_name", lambda name: None)
    root.setattr(
        storage, "_lookup_by_uid",
        lambda uid: SimpleNamespace(pw_name="root", pw_uid=0, pw_dir="/root"),
    )

    with pytest.raises(storage.StoragePathError, match="inconnu"):
        storage.resolve_identity()


def test_invalid_sudo_uid_is_refused(root):
    root.setenv("SUDO_USER", "alice")
    root.setenv("SUDO_UID", "not-a-number")

    with pytest.raises(storage.StoragePathError, match="SUDO_UID invalide"):
        storage.resolve_identity()


def test_persistent_operation_is_refused_under_root(root):
    with pytest.raises(storage.RootOperationRefused, match="privilèges root"):
        storage.require_persistent_operation("test")


def test_database_get_connection_refuses_root(root, tmp_path: Path):
    root.setattr(Path, "home", staticmethod(lambda: tmp_path))

    with pytest.raises(storage.RootOperationRefused):
        db.get_connection(SESSION)
    assert not (tmp_path / ".netlab").exists()


def test_sentinel_read_snapshot_validates_network_id_once(non_root: Path, monkeypatch):
    """Regression guard: _sentinel_read_snapshot must not call validate twice (L0 T01)."""
    calls = []
    original = db.validate_sentinel_network_id

    def spy(value):
        calls.append(value)
        return original(value)

    monkeypatch.setattr(db, "validate_sentinel_network_id", spy)
    monkeypatch.setattr(db, "_real_user_home", lambda: non_root)

    # No DB file exists, so the context manager raises before yielding.
    with pytest.raises(ValueError, match="Unknown Sentinel network"):
        with db._sentinel_read_snapshot(NETWORK):
            pass

    assert len(calls) == 1
