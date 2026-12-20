"""tests/test_sxag_normalize_view.py — Lot 2 SXAG : vue normalisee.

Couvre les cinq criteres C8 A1 §7.1 (ligne Lot 2) :
- AC1 hash de vue identique sur deux runs (meme processus et processus separes) ;
- AC2 aucun fichier cree par le traitement ;
- AC3 `sha256sum` manuel egal a `source_digest` ;
- AC4 mutation d'une source -> `BLOCKED` ;
- AC5 version omise si non etablie.

Plus les refus I-1 / I-2 et la non-regression du Core Store.
Aucun acces reseau. Aucun fichier de `sxag/core/` n'est ecrit.
"""

import builtins
import hashlib
import json
import os
import shlex
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from sxag.normalize import (  # noqa: E402
    BASE_MEMBERS,
    VIEW_MEMBERS,
    BlockedError,
    build_view,
    normalize_release,
    resolve_version,
    version_established,
    view_hash,
)
from sxag.normalize import view as nv  # noqa: E402

COMMIT = "7247806046692b281eee58b774d68d6b38f89d0b"
VERSION = "0.1.0"
DIGEST = "155b30c1ea70454bdfbee046308119f021b30e365f808d2896bec60fd2696d26"
RELEASE_ID = "core:0.1.0:" + DIGEST
MANIFEST_PATH = REPO / "sxag" / "manifest" / "core-manifest.v1.json"


def _manifest():
    return nv.cm.load_manifest(MANIFEST_PATH)


def _view(version=VERSION):
    return build_view(
        REPO,
        COMMIT,
        _manifest(),
        version=version,
        expected_manifest_digest=DIGEST,
    )


def _repo_files():
    """Chemins de fichiers du depot, hors .git et caches d'outils."""
    skip = {".git", "venv", ".venv", "node_modules", "__pycache__", ".pytest_cache"}
    found = set()
    for root, dirs, files in os.walk(REPO):
        dirs[:] = [d for d in dirs if d not in skip]
        for name in files:
            found.add(str(Path(root, name).relative_to(REPO)))
    return found


# ------------------------------------------------------------------------ AC1

def test_view_hash_is_identical_on_two_runs():
    first = _view()
    second = _view()
    assert first["view"] == second["view"]
    assert first["view_hash"] == second["view_hash"]
    assert first["view_hash"] == view_hash(first["view"])


def test_view_hash_is_identical_across_two_processes():
    code = (
        "import sys\n"
        "sys.path.insert(0, {repo!r})\n"
        "from sxag.normalize import normalize_release\n"
        "result = normalize_release({repo!r}, {commit!r}, version={version!r},"
        " expected_manifest_digest={digest!r})\n"
        "print(result['view_hash'])\n"
    ).format(repo=str(REPO), commit=COMMIT, version=VERSION, digest=DIGEST)
    outputs = []
    for _ in range(2):
        proc = subprocess.run(
            [sys.executable, "-c", code],
            cwd=str(REPO), capture_output=True, text=True, check=False,
        )
        assert proc.returncode == 0, proc.stderr
        outputs.append(proc.stdout.strip())
    assert outputs[0] == outputs[1] == _view()["view_hash"]


# ------------------------------------------------------------------------ AC2

def test_view_creates_no_file():
    before = _repo_files()
    _view()
    normalize_release(REPO, COMMIT, version=VERSION, expected_manifest_digest=DIGEST)
    after = _repo_files()
    assert after == before, "fichiers apparus: %s" % sorted(after - before)


def test_view_opens_no_file_for_writing(monkeypatch):
    real_open = builtins.open

    def guarded_open(file, mode="r", *args, **kwargs):
        if any(flag in mode for flag in ("w", "a", "x", "+")):
            raise AssertionError("ouverture en ecriture refusee: %r %r" % (file, mode))
        return real_open(file, mode, *args, **kwargs)

    def refuse(*args, **kwargs):
        raise AssertionError("ecriture refusee: %r" % (args[:1],))

    monkeypatch.setattr(builtins, "open", guarded_open)
    monkeypatch.setattr(Path, "write_text", refuse)
    monkeypatch.setattr(Path, "write_bytes", refuse)
    monkeypatch.setattr(nv.cm, "safe_write", refuse)

    result = _view()
    assert len(result["view"]) == 15


# ------------------------------------------------------------------------ AC3

def test_manual_sha256sum_equals_source_digest():
    view = _view()["view"]
    manifest = {e["source"]: e["sha256"] for e in _manifest()["entries"]}
    for row in view:
        command = "git -C %s cat-file blob %s:sxag/core/%s | sha256sum" % (
            shlex.quote(str(REPO)),
            shlex.quote(COMMIT),
            shlex.quote(row["source"]),
        )
        proc = subprocess.run(command, shell=True, capture_output=True, text=True, check=False)
        assert proc.returncode == 0, proc.stderr
        manual = proc.stdout.split()[0]
        assert manual == row["source_digest"]
        assert manual == manifest[row["source"]]


# ------------------------------------------------------------------------ AC4

def test_mutated_source_is_blocked(monkeypatch):
    original = nv.cm.blob_bytes
    target = "sxag/core/LICENSE"

    def mutated(repo, commit, path):
        data = original(repo, commit, path)
        return data + b"x" if path == target else data

    monkeypatch.setattr(nv.cm, "blob_bytes", mutated)
    with pytest.raises(BlockedError):
        _view()


def test_divergent_manifest_digest_is_blocked():
    with pytest.raises(BlockedError):
        build_view(
            REPO, COMMIT, _manifest(),
            version=VERSION, expected_manifest_digest="00" * 32,
        )


def test_missing_source_is_blocked():
    manifest = _manifest()
    broken = {
        "entries": [dict(e) for e in manifest["entries"]],
        "manifest_version": "1",
    }
    broken["entries"][0]["source"] = "agents/absent.md"
    with pytest.raises(BlockedError):
        build_view(REPO, COMMIT, broken, version=VERSION)


def test_fourteen_entries_are_blocked():
    manifest = _manifest()
    broken = {"entries": manifest["entries"][:14], "manifest_version": "1"}
    with pytest.raises(BlockedError):
        build_view(REPO, COMMIT, broken, version=VERSION)


def test_extra_entry_member_is_blocked():
    manifest = _manifest()
    broken = {
        "entries": [dict(e) for e in manifest["entries"]],
        "manifest_version": "1",
    }
    broken["entries"][3]["path"] = "sxag/core/LICENSE"
    with pytest.raises(BlockedError):
        build_view(REPO, COMMIT, broken, version=VERSION)


# ------------------------------------------------------------------------ AC5

def test_version_omitted_when_none():
    """AC5 : `None` seul autorise l'omission de `core_release_id`."""
    assert not version_established(None)
    result = _view(version=None)
    assert len(result["view"]) == 15
    for row in result["view"]:
        assert set(row) == set(BASE_MEMBERS)
        assert "core_release_id" not in row
    assert result["view_hash"] == _view(version=None)["view_hash"]


def test_empty_version_is_blocked():
    """C8 §2.4.5 / IC-P18 : chaine vide = BLOCKED, jamais convertie en None."""
    assert not version_established("")
    with pytest.raises(BlockedError):
        _view(version="")


def test_whitespace_version_is_blocked():
    """C8 §2.4.5 / IC-P18 : espaces seuls = BLOCKED, jamais convertis en None."""
    for blank in ("   ", "\t", "\n", " \t \n "):
        assert not version_established(blank)
        with pytest.raises(BlockedError):
            _view(version=blank)


def test_version_established_adds_release_identity():
    assert version_established(VERSION)
    result = _view()
    for row in result["view"]:
        assert set(row) == set(VIEW_MEMBERS)
        assert row["core_release_id"] == RELEASE_ID
    assert result["view_hash"] != _view(version=None)["view_hash"]


def test_unusable_version_is_blocked():
    for bad in ("1:0", "0.1:0", "v\u00e9", "0.1.0\u00e9", 0, b"0.1.0", ["0.1.0"]):
        with pytest.raises(BlockedError):
            _view(version=bad)


def test_resolve_version_never_normalizes():
    """`resolve_version` renvoie la version telle quelle, sans transformation."""
    assert resolve_version(None) is None
    assert resolve_version("0.1.0") == "0.1.0"
    assert resolve_version("0.1.0.rc1") == "0.1.0.rc1"
    for bad in ("", "   ", "\t", 0, b"0.1.0", ["0.1.0"]):
        with pytest.raises(BlockedError):
            resolve_version(bad)


# ------------------------------------------------------------ I-1 / I-2 forme

def test_view_shape_and_order_match_the_manifest():
    manifest = _manifest()
    result = _view()
    assert set(result) == {"view", "view_hash"}
    assert len(result["view_hash"]) == 64
    assert [r["id"] for r in result["view"]] == [e["id"] for e in manifest["entries"]]
    for row, entry in zip(result["view"], manifest["entries"]):
        assert row["kind"] == entry["kind"]
        assert row["source"] == entry["source"]
        assert row["source_digest"] == entry["sha256"]
        assert hashlib.sha256(row["source"].encode("utf-8")).hexdigest() != row["source_digest"]


def test_view_is_json_serializable_without_extra_members():
    result = _view()
    text = json.dumps(result["view"], sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    assert json.loads(text) == result["view"]
    assert view_hash(json.loads(text)) == result["view_hash"]


def test_view_hash_rejects_non_conforming_rows():
    valid = dict(_view()["view"][0])
    for broken in (
        {**valid, "extra": "x"},
        {k: v for k, v in valid.items() if k != "source_digest"},
        {**valid, "source_digest": "zz"},
        {**valid, "core_release_id": "0.1.0:" + DIGEST},
    ):
        with pytest.raises(BlockedError):
            view_hash([broken])
    with pytest.raises(BlockedError):
        view_hash({"not": "a list"})


def test_core_store_and_manifest_are_unchanged():
    diff = subprocess.run(
        ["git", "-C", str(REPO), "diff", "--name-only", COMMIT, "--", "sxag/core"],
        capture_output=True, text=True, check=False,
    )
    assert diff.returncode == 0, diff.stderr
    assert diff.stdout.strip() == ""
    status = subprocess.run(
        ["git", "-C", str(REPO), "status", "--porcelain", "--", "sxag/core"],
        capture_output=True, text=True, check=False,
    )
    assert status.returncode == 0, status.stderr
    assert status.stdout.strip() == ""
