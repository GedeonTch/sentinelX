"""tests/test_sxag_core_manifest.py — Lot 1 SXAG : manifeste du Core, digest, identite de release.

Couvre les criteres C8 §7.1 (lot 1) :
- B1 `core_release_id` deterministe sur deux executions ;
- B2 inventaire complet des 15 composants : chemin, taille, sha256, digest concordant ;
- B3 les sources sous `sxag/core/` ne changent pas ;
- B4 ecriture refusee depuis un consommateur simule.

Les empreintes sont recalculees depuis les objets Git du commit, jamais depuis le working tree.
Aucun acces reseau, aucun privilege, aucun fichier de `sxag/core/` n'est ecrit.
"""

import hashlib
import importlib.util
import json
import subprocess
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
TOOL = REPO / "sxag" / "tools" / "core_manifest.py"
COMMIT = "7247806046692b281eee58b774d68d6b38f89d0b"
VERSION = "0.1.0"
EXPECTED_DIGEST = "155b30c1ea70454bdfbee046308119f021b30e365f808d2896bec60fd2696d26"
EXPECTED_RELEASE_ID = "core:0.1.0:" + EXPECTED_DIGEST


def _load_tool():
    spec = importlib.util.spec_from_file_location("sxag_core_manifest", TOOL)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


cm = _load_tool()


def _manifest():
    return cm.load_manifest(REPO / cm.DEFAULT_MANIFEST)


# ------------------------------------------------------------------ B2 / digest

def test_manifest_is_canonical_and_digest_matches_attested_value():
    raw = (REPO / cm.DEFAULT_MANIFEST).read_bytes()
    manifest = cm.parse_manifest(raw)
    assert len(manifest["entries"]) == 15
    assert cm.jcs_bytes(manifest) == raw, "les octets stockes ne sont pas canoniques"
    assert cm.manifest_digest(manifest) == EXPECTED_DIGEST


def test_inventory_covers_15_components_with_sizes_and_sha256():
    rows = cm.compute_inventory(REPO, COMMIT)
    manifest = _manifest()
    assert len(rows) == 15
    assert [r["source"] for r in rows] == sorted((e["source"] for e in manifest["entries"]),
                                                key=lambda s: s.encode("utf-8"))
    from_manifest = {e["source"]: e["sha256"] for e in manifest["entries"]}
    for row in rows:
        assert row["bytes"] > 0
        assert row["sha256"] == from_manifest[row["source"]]
        assert row["mode"] == "100644"


def test_verify_matches_every_blob_of_the_commit():
    report = cm.verify(REPO, COMMIT, _manifest())
    assert report["entries"] == 15
    assert report["mismatches"] == 0
    assert report["manifest_digest"] == EXPECTED_DIGEST
    assert report["tree"]["lines"] == 15
    assert report["tree"]["modes"] == ["100644"]
    assert report["tree"]["distinct_blobs"] == 15
    assert report["tree"]["symlinks"] == 0
    assert report["tree"]["submodules"] == 0
    assert report["tree"]["missing_objects"] == 0


# --------------------------------------------------------------------------- B1

def test_release_id_is_deterministic_on_two_executions():
    first = cm.build_release_id(VERSION, cm.manifest_digest(_manifest()))
    second = cm.build_release_id(VERSION, cm.manifest_digest(_manifest()))
    assert first == second == EXPECTED_RELEASE_ID


def test_release_id_from_two_separate_processes_is_identical():
    outputs = []
    for _ in range(2):
        proc = subprocess.run(
            ["python3", str(TOOL), "release-id", "--commit", COMMIT, "--version", VERSION],
            cwd=str(REPO), capture_output=True, text=True, check=False,
        )
        assert proc.returncode == 0, proc.stderr
        outputs.append(proc.stdout.strip())
    assert outputs[0] == outputs[1] == EXPECTED_RELEASE_ID


def test_invalid_version_is_rejected():
    for bad in ("", "   ", "1:0", "v\u00e9"):
        with pytest.raises(cm.BlockedError):
            cm.build_release_id(bad, EXPECTED_DIGEST)


# --------------------------------------------------------------------------- B3

def test_core_sources_have_no_diff_since_the_reference_commit():
    base = cm.resolve_commit(REPO, COMMIT)
    proc = subprocess.run(
        ["git", "-C", str(REPO), "diff", "--name-only", base, "--", cm.CORE_PREFIX],
        capture_output=True, text=True, check=False,
    )
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == ""


# --------------------------------------------------------------------------- B4

def test_consumer_cannot_write_any_component():
    consumer = cm.ConsumerView(REPO, COMMIT)
    before = hashlib.sha256((REPO / cm.CORE_PREFIX / "README.md").read_bytes()).hexdigest()
    with pytest.raises(cm.ReadOnlyViolation):
        consumer.write_component("README.md", b"tampered")
    after = hashlib.sha256((REPO / cm.CORE_PREFIX / "README.md").read_bytes()).hexdigest()
    assert before == after == "016dfe93923401c6a2c4ab99201b60b3a1ccd91609177840c708a2e05d03fe63"


def test_safe_write_refuses_escapes_and_core_prefix():
    with pytest.raises(cm.ReadOnlyViolation):
        cm.safe_write(REPO, "sxag/core/LICENSE", b"x")
    with pytest.raises(cm.ReadOnlyViolation):
        cm.safe_write(REPO, "../outside.txt", b"x")


def test_consumer_can_read_but_not_write(tmp_path):
    consumer = cm.ConsumerView(REPO, COMMIT)
    assert consumer.read_component("LICENSE").startswith(b"")
    assert hashlib.sha256(consumer.read_component("LICENSE")).hexdigest() == (
        "326146379f01bb137c0a5d3c54770c1aa31076705c8b88a7f6b26a460f6221b2"
    )
    with pytest.raises(cm.ReadOnlyViolation):
        consumer.write_component("LICENSE", b"x")


# ------------------------------------------------------- entrees invalides

def test_manifest_with_14_entries_is_blocked():
    manifest = _manifest()
    broken = {"entries": manifest["entries"][:14], "manifest_version": "1"}
    with pytest.raises(cm.BlockedError):
        cm.validate_manifest(broken)


def test_manifest_with_extra_member_is_blocked():
    manifest = dict(_manifest())
    manifest["manifest_digest"] = EXPECTED_DIGEST
    with pytest.raises(cm.BlockedError):
        cm.validate_manifest(manifest)


def test_non_canonical_bytes_are_blocked():
    raw = (REPO / cm.DEFAULT_MANIFEST).read_bytes()
    with pytest.raises(cm.BlockedError):
        cm.parse_manifest(raw + b"\n")
    with pytest.raises(cm.BlockedError):
        cm.parse_manifest(b"\xef\xbb\xbf" + raw)


# ------------------------------------------------- descripteur de release

def test_descriptor_filename_is_portable_on_windows_and_linux():
    """Un nom avec ':' s'ecrit sur Linux, mais pas sous Windows. Le nom doit rester portable."""
    name = cm.descriptor_filename(EXPECTED_RELEASE_ID)
    assert name == EXPECTED_RELEASE_ID.replace(":", "-") + ".json"
    assert cm.SAFE_FILENAME_RE.match(name)
    assert not any(char in name for char in '<>:"/\\|?*')
    assert not name.endswith((" ", "."))
    assert len(name) <= 255
    cm.validate_portable_filename(name)

    path = REPO / cm.RELEASES_DIR / name
    assert path.is_file(), "descripteur absent: %s" % path
    assert path.read_bytes().startswith(b"{")

    # la valeur de core_release_id garde ses ':' : seul le nom de fichier change
    document = json.loads(path.read_text(encoding="utf-8"))
    assert document["core_release_id"] == EXPECTED_RELEASE_ID

    names = sorted(p.name for p in (REPO / cm.RELEASES_DIR).glob("*.json"))
    assert names == [name], "noms de descripteurs non portables ou en double: %s" % names
    for existing in names:
        cm.validate_portable_filename(existing)


def test_descriptor_has_thirteen_members_and_links_release_identity():
    path = REPO / cm.RELEASES_DIR / cm.descriptor_filename(EXPECTED_RELEASE_ID)
    document = json.loads(path.read_text(encoding="utf-8"))
    assert len(document) == 13
    assert set(document) == set(cm.DESCRIPTOR_MEMBERS)
    cm.validate_descriptor(document)
    assert document["core_release_id"] == EXPECTED_RELEASE_ID
    assert document["version"] == VERSION
    assert document["manifest_digest"] == EXPECTED_DIGEST
    assert document["commit"] == COMMIT
    assert document["manifest"]["file"] == cm.DEFAULT_MANIFEST
    assert document["manifest"]["entries"] == 15
    assert document["publication"]["state"] == "NOT PUBLISHED"


def test_unportable_descriptor_names_are_rejected():
    for bad in (
        "core:0.1.0:abc.json",
        "core-0.1.0-abc.txt",
        "../core-0.1.0-abc.json",
        "core-0.1.0-abc.json ",
        "con.json",
        "core-0.1.0-abc|def.json",
    ):
        with pytest.raises(cm.BlockedError):
            cm.validate_portable_filename(bad)


def test_missing_source_is_blocked():
    manifest = _manifest()
    wrong = {
        "entries": [dict(e) for e in manifest["entries"]],
        "manifest_version": "1",
    }
    wrong["entries"][0]["source"] = "agents/absent.md"
    with pytest.raises(cm.BlockedError):
        cm.verify(REPO, COMMIT, wrong)
