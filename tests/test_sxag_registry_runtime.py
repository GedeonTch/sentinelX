"""tests/test_sxag_registry_runtime.py — Lot 3 : chemins runtime (A1-3).

Couvre la resolution XDG, la creation securisee du repertoire, le refus des
liens symboliques et des chemins traversants, la separation code/donnees et
l'absence de suivi Git des donnees runtime.
"""

import json
import os
import stat
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from sxag.registry import BlockedError, Registry  # noqa: E402
from sxag.registry import runtime  # noqa: E402

CLI = [sys.executable, "-m", "sxag.registry.cli"]


# ------------------------------------------------------------------ resolution
def test_default_root_is_local_share_sxag():
    assert runtime.runtime_root({"HOME": "/home/example"}) == Path(
        "/home/example/.local/share/sxag"
    )


def test_xdg_data_home_is_respected():
    root = runtime.runtime_root({"HOME": "/home/example", "XDG_DATA_HOME": "/data"})
    assert root == Path("/data/sxag")


def test_explicit_runtime_dir_wins_over_xdg():
    root = runtime.runtime_root(
        {"HOME": "/h", "XDG_DATA_HOME": "/data", "SXAG_RUNTIME_DIR": "/var/lib/sxag"}
    )
    assert root == Path("/var/lib/sxag")


def test_relative_runtime_root_is_refused():
    with pytest.raises(BlockedError):
        runtime.runtime_root({"SXAG_RUNTIME_DIR": "relative/runtime"})


def test_traversing_runtime_root_is_refused(tmp_path):
    with pytest.raises(BlockedError):
        runtime.runtime_paths(root=Path(str(tmp_path / "a" / ".." / "b")))


def test_runtime_paths_are_under_the_root(tmp_path):
    paths = runtime.runtime_paths(root=tmp_path / "runtime")
    assert paths.catalog_path.parent == paths.root
    assert paths.journal_path.parent == paths.root
    assert paths.lock_path.parent == paths.root
    assert len(paths.allowed_paths()) == 3
    assert not paths.root.exists()


# -------------------------------------------------------------------- creation
def test_ensure_creates_directory_with_owner_only_mode(tmp_path):
    root = tmp_path / "runtime"
    runtime.ensure_runtime_dir(root)
    assert root.is_dir()
    assert stat.S_IMODE(root.stat().st_mode) == 0o700


def test_ensure_rejects_symlinked_directory(tmp_path):
    real = tmp_path / "real"
    real.mkdir()
    link = tmp_path / "link"
    link.symlink_to(real, target_is_directory=True)
    with pytest.raises(BlockedError):
        runtime.ensure_runtime_dir(link)


def test_ensure_rejects_regular_file(tmp_path):
    path = tmp_path / "runtime"
    path.write_text("x", encoding="utf-8")
    with pytest.raises(BlockedError):
        runtime.ensure_runtime_dir(path)


def test_ensure_creates_private_tree_under_restrictive_umask(tmp_path):
    previous = os.umask(0o777)
    try:
        root = tmp_path / "deep" / "nested" / "runtime"
        runtime.ensure_runtime_dir(root)
        assert stat.S_IMODE(root.stat().st_mode) == 0o700
        assert stat.S_IMODE(root.parent.stat().st_mode) == 0o700
        assert stat.S_IMODE(root.parent.parent.stat().st_mode) == 0o700
    finally:
        os.umask(previous)


def test_registry_files_are_0600_under_restrictive_umask(tmp_path):
    previous = os.umask(0o777)
    try:
        root = tmp_path / "runtime"
        registry = Registry(root)
        registry.initialize()
        assert stat.S_IMODE(root.stat().st_mode) == 0o700
        for path in (registry.journal_path, registry.catalog_path):
            assert stat.S_IMODE(path.stat().st_mode) == 0o600
        assert registry.verify()["status"] == "OK"
    finally:
        os.umask(previous)


def test_lock_file_mode_is_0600_under_restrictive_umask(tmp_path):
    previous = os.umask(0o777)
    try:
        root = tmp_path / "runtime"
        runtime.ensure_runtime_dir(root)
        lock = root / "registry.lock"
        fd = runtime.open_private(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        os.close(fd)
        assert stat.S_IMODE(lock.stat().st_mode) == 0o600
    finally:
        os.umask(previous)


def test_ensure_rejects_another_owner(tmp_path, monkeypatch):
    root = tmp_path / "runtime"
    runtime.ensure_runtime_dir(root)
    real_uid = os.getuid()
    monkeypatch.setattr(runtime.os, "getuid", lambda: real_uid + 1)
    with pytest.raises(BlockedError):
        runtime.ensure_runtime_dir(root)


# ------------------------------------------------------------------- separation
def test_registry_writes_only_runtime_files(tmp_path):
    root = tmp_path / "runtime-data"
    registry = Registry(root)
    registry.initialize()
    assert (root / "events.jsonl").exists()
    assert (root / "registry.toml").exists()
    assert stat.S_IMODE((root / "registry.toml").stat().st_mode) == 0o600
    assert stat.S_IMODE((root / "events.jsonl").stat().st_mode) == 0o600
    assert not registry.lock_path.exists()

    code_dir = REPO / "sxag" / "registry"
    for name in ("registry.toml", "events.jsonl", "registry.lock"):
        assert not (code_dir / name).exists(), "donnee runtime creee dans le code: %s" % name


def test_registry_refuses_the_code_tree_as_runtime_root():
    with pytest.raises(BlockedError):
        Registry(REPO / "sxag" / "registry")
    with pytest.raises(BlockedError):
        Registry(REPO / "sxag" / "registry" / "nested")


def test_runtime_files_are_not_tracked_by_git(tmp_path):
    if subprocess.run(["git", "--version"], capture_output=True).returncode != 0:
        pytest.skip("git indisponible")
    repo = tmp_path / "repo"
    repo.mkdir()
    init = subprocess.run(
        ["git", "init", "-q", str(repo)], capture_output=True, text=True, check=False
    )
    if init.returncode != 0:
        pytest.skip("git init indisponible")

    runtime_root = repo / "runtime"
    Registry(runtime_root).initialize()
    tracked = subprocess.run(
        ["git", "-C", str(repo), "ls-files"], capture_output=True, text=True, check=False
    ).stdout
    assert tracked.strip() == ""
    status = subprocess.run(
        ["git", "-C", str(repo), "status", "--porcelain"], capture_output=True, text=True,
        check=False,
    ).stdout
    assert "runtime/" in status


# --------------------------------------------------------------------- CLI
def test_cli_runtime_path_reports_resolved_paths(tmp_path):
    proc = subprocess.run(
        CLI + ["runtime-path", "--runtime-root", str(tmp_path / "runtime")],
        cwd=str(REPO), capture_output=True, text=True, check=False,
        env=dict(os.environ, PYTHONPATH=str(REPO)),
    )
    assert proc.returncode == 0, proc.stderr
    report = json.loads(proc.stdout)
    assert report["runtime_root"] == str(tmp_path / "runtime")
    assert report["catalog"].endswith("registry.toml")
    assert not (tmp_path / "runtime").exists()


# --------------------------------------------------------- sans OpenCode actif
def test_registry_works_without_opencode(tmp_path):
    code = (
        "import sys\n"
        "sys.path.insert(0, {repo!r})\n"
        "import sxag.registry\n"
        "assert 'opencode' not in sys.modules\n"
        "from sxag.registry import Registry\n"
        "report = Registry({root!r}).initialize()\n"
        "assert report['status'] == 'OK', report\n"
        "print('OK')\n"
    ).format(repo=str(REPO), root=str(tmp_path / "runtime"))
    proc = subprocess.run(
        [sys.executable, "-c", code], capture_output=True, text=True, check=False,
        env=dict(os.environ, PYTHONPATH=str(REPO)),
    )
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "OK"
