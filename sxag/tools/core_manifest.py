#!/usr/bin/env python3
"""sxag/tools/core_manifest.py — SXAG Lot 1 : manifeste du Core, digest et identite de release.

Regles appliquees : C8 §2.4 (methode D5-G), IC-P22 a IC-P26.
- Les octets d'un composant sont lus uniquement par `git cat-file blob <commit>:<path>`.
- Le working tree, une archive et une copie locale ne sont jamais lus.
- Le manifeste est canonique : RFC 8785, UTF-8 sans BOM, sans fin de ligne, entrees triees par `id`.
- `manifest_digest` et `core_release_id` restent hors du manifeste.
- `sxag/core/` est en lecture seule : toute ecriture y est refusee, y compris pour un consommateur simule.

Usage :
    python3 sxag/tools/core_manifest.py verify     --commit <C> [--manifest <f>]
    python3 sxag/tools/core_manifest.py inventory  --commit <C> [--out <f>]
    python3 sxag/tools/core_manifest.py release-id --commit <C> --version 0.1.0 [--manifest <f>]

Codes de sortie : 0 = conforme, 2 = BLOCKED.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

CORE_PREFIX = "sxag/core"
EXPECTED_ENTRIES = 15
MANIFEST_MEMBERS = ("entries", "manifest_version")
ENTRY_MEMBERS = ("id", "kind", "sha256", "source")
KINDS = ("root-document", "agent", "skill", "rule", "template")
READ_ONLY_PREFIXES = ("sxag/core/",)
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
DEFAULT_MANIFEST = "sxag/manifest/core-manifest.v1.json"
RELEASES_DIR = "sxag/manifest/releases"
# Nom de fichier portable : Windows et Linux. Pas de ':', ni < > " / \ | ? *, ni espace final.
SAFE_FILENAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*\.json$")
WINDOWS_FORBIDDEN = '<>:"/\\|?*'
WINDOWS_RESERVED_STEMS = frozenset(
    ["con", "prn", "aux", "nul", "conin$", "conout$"]
    + ["com%d" % i for i in range(1, 10)]
    + ["lpt%d" % i for i in range(1, 10)]
)
# Les 13 membres du descripteur de release (C8 §2.4.4, IC-P25).
DESCRIPTOR_MEMBERS = (
    "descriptor_version",
    "core_release_id",
    "version",
    "manifest_digest",
    "manifest",
    "entry_count",
    "commit",
    "root_tree",
    "core_subtree",
    "repository",
    "integrity",
    "provenance",
    "publication",
)


class BlockedError(Exception):
    """Resultat `BLOCKED` : aucune reparation, aucun choix implicite."""


class ReadOnlyViolation(Exception):
    """Ecriture refusee sous `sxag/core/`."""


# --------------------------------------------------------------------------- git

def _git(repo: Path, *args: str) -> bytes:
    proc = subprocess.run(
        ["git", "-C", str(repo), *args],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    if proc.returncode != 0:
        raise BlockedError(
            "commande git en echec: git %s -> %s"
            % (" ".join(args), proc.stderr.decode("utf-8", "replace").strip())
        )
    return proc.stdout


def check_repository(repo: Path, expected_remote: str | None = None) -> dict:
    """Verifie la racine Git exacte et le format d'objet (C8 §2.4.8)."""
    root = _git(repo, "rev-parse", "--show-toplevel").decode().strip()
    if Path(root).resolve() != Path(repo).resolve():
        raise BlockedError("racine Git differente du depot attendu: %s" % root)
    fmt = _git(repo, "rev-parse", "--show-object-format").decode().strip()
    info = {"root": root, "object_format": fmt}
    try:
        remote = _git(repo, "remote", "get-url", "origin").decode().strip()
        info["remote_origin"] = remote
    except BlockedError:
        remote = None
        info["remote_origin"] = None
    if expected_remote is not None and remote != expected_remote:
        raise BlockedError("remote different du descripteur: %s" % remote)
    return info


def resolve_commit(repo: Path, ref: str) -> str:
    out = _git(repo, "rev-parse", "--verify", "%s^{commit}" % ref).decode().strip()
    if not out:
        raise BlockedError("commit non resoluble: %s" % ref)
    return out


def tree_entries(repo: Path, commit: str) -> list[dict]:
    """Lignes du tree sous `sxag/core` (C8 §2.4.8, controle 5)."""
    raw = _git(repo, "ls-tree", "-r", "-z", commit, "--", CORE_PREFIX)
    entries = []
    for chunk in raw.split(b"\0"):
        if not chunk:
            continue
        meta, path = chunk.split(b"\t", 1)
        mode, otype, oid = meta.split(b" ")
        entries.append(
            {
                "mode": mode.decode(),
                "type": otype.decode(),
                "oid": oid.decode(),
                "path": path.decode("utf-8"),
            }
        )
    return entries


def blob_bytes(repo: Path, commit: str, path: str) -> bytes:
    """Octets exacts du blob. Seule source autorisee (C8 §2.4.2 regle 5)."""
    return _git(repo, "cat-file", "blob", "%s:%s" % (commit, path))


def has_missing_objects(repo: Path, commit: str) -> int:
    out = _git(repo, "rev-list", "--objects", "--missing=print", commit)
    return sum(1 for line in out.splitlines() if line.startswith(b"?"))


def gitattributes_rule_ok(repo: Path) -> bool:
    """C8 §2.4.8 : `sxag/core/**` ne doit subir aucune transformation."""
    proc = subprocess.run(
        ["git", "-C", str(repo), "check-attr", "-z", "text", "filter", "ident",
         "working-tree-encoding", "--", "%s/LICENSE" % CORE_PREFIX],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
    )
    if proc.returncode != 0:
        return False
    parts = proc.stdout.split(b"\0")
    attrs = dict(zip(parts[1::3], parts[2::3]))
    if attrs.get(b"text") != b"unset":
        return False
    for name in (b"filter", b"ident", b"working-tree-encoding"):
        if attrs.get(name) not in (b"unspecified", b""):
            return False
    return True


# --------------------------------------------------------------------- manifeste

def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _no_duplicate_keys(pairs):
    seen = {}
    for key, value in pairs:
        if key in seen:
            raise BlockedError("propriete JSON dupliquee: %s" % key)
        seen[key] = value
    return seen


def parse_manifest(raw: bytes) -> dict:
    """Lecture stricte : BOM, fin de ligne, UTF-8, doublons, membres, valeurs."""
    if raw.startswith(b"\xef\xbb\xbf"):
        raise BlockedError("BOM en tete du manifeste")
    if raw.endswith(b"\n"):
        raise BlockedError("fin de ligne finale ajoutee au manifeste")
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise BlockedError("manifeste non UTF-8: %s" % exc) from None
    try:
        doc = json.loads(text, object_pairs_hook=_no_duplicate_keys)
    except json.JSONDecodeError as exc:
        raise BlockedError("manifeste JSON invalide: %s" % exc) from None
    validate_manifest(doc)
    return doc


def validate_manifest(doc: object) -> None:
    if not isinstance(doc, dict):
        raise BlockedError("racine du manifeste non objet")
    if set(doc) != set(MANIFEST_MEMBERS):
        raise BlockedError("membres racine inattendus: %s" % sorted(doc))
    if doc["manifest_version"] != "1":
        raise BlockedError("manifest_version differente de '1'")
    entries = doc["entries"]
    if not isinstance(entries, list):
        raise BlockedError("entries n'est pas un tableau")
    if len(entries) != EXPECTED_ENTRIES:
        raise BlockedError("compte d'entrees %d, attendu %d" % (len(entries), EXPECTED_ENTRIES))

    ids, sources, digests = set(), set(), set()
    previous = None
    for entry in entries:
        if not isinstance(entry, dict) or set(entry) != set(ENTRY_MEMBERS):
            raise BlockedError("entree aux membres non conformes: %r" % (entry,))
        for member in ("id", "kind", "source", "sha256"):
            if not isinstance(entry[member], str) or not entry[member]:
                raise BlockedError("membre %s absent ou vide" % member)
        if entry["kind"] not in KINDS:
            raise BlockedError("kind hors liste: %s" % entry["kind"])
        validate_source(entry["source"])
        if not SHA256_RE.match(entry["sha256"]):
            raise BlockedError("sha256 mal forme: %s" % entry["sha256"])
        for value, bucket, label in (
            (entry["id"], ids, "id"),
            (entry["source"], sources, "source"),
            (entry["sha256"], digests, "sha256"),
        ):
            if value in bucket:
                raise BlockedError("%s duplique: %s" % (label, value))
            bucket.add(value)
        if previous is not None and entry["id"].encode("utf-8") < previous:
            raise BlockedError("entrees non triees par id: %s" % entry["id"])
        previous = entry["id"].encode("utf-8")


def validate_source(source: str) -> None:
    if source.startswith("/") or source.startswith("./"):
        raise BlockedError("source absolue ou prefixee par ./: %s" % source)
    if "\\" in source or ".." in source.split("/"):
        raise BlockedError("source non POSIX: %s" % source)
    if source.startswith(CORE_PREFIX + "/"):
        raise BlockedError("source deja prefixee: %s" % source)


def jcs_bytes(obj: object) -> bytes:
    """RFC 8785 pour ce contenu : pas de nombre, cles triees, sans espace."""
    return json.dumps(
        obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    ).encode("utf-8")


def manifest_digest(manifest: dict) -> str:
    return sha256_hex(jcs_bytes(manifest))


def build_manifest(entries: list[dict]) -> dict:
    """Construit le manifeste a partir des entrees, triees par id (C8 §2.4.2)."""
    ordered = sorted(entries, key=lambda e: e["id"].encode("utf-8"))
    doc = {
        "entries": [
            {
                "id": e["id"],
                "kind": e["kind"],
                "sha256": e["sha256"],
                "source": e["source"],
            }
            for e in ordered
        ],
        "manifest_version": "1",
    }
    validate_manifest(doc)
    return doc


# ----------------------------------------------------------------- identite Core

def validate_version(version: str) -> None:
    """C8 §2.4.5 : non vide, non uniquement espaces, ASCII imprimable, sans ':'."""
    if not version or not version.strip():
        raise BlockedError("version vide ou composee uniquement d'espaces")
    if ":" in version:
        raise BlockedError("version contenant ':'")
    for char in version:
        if not ("\u0020" <= char <= "\u007e"):
            raise BlockedError("version hors ASCII imprimable: %r" % version)


def build_release_id(version: str, digest: str) -> str:
    validate_version(version)
    if not SHA256_RE.match(digest):
        raise BlockedError("digest mal forme: %s" % digest)
    return "core:%s:%s" % (version, digest)


def validate_portable_filename(name: str) -> None:
    """Refuse un nom ecrit sur un systeme mais illisible sur un autre.

    Controles : caracteres interdits par Windows, longueur, espace ou point final,
    nom de peripherique reserve, motif general.
    """
    if not name or len(name) > 255:
        raise BlockedError("nom de fichier vide ou trop long: %r" % name)
    for char in name:
        if char in WINDOWS_FORBIDDEN:
            raise BlockedError("nom de fichier interdit sur Windows (%r): %s" % (char, name))
        if ord(char) < 0x20 or ord(char) == 0x7f:
            raise BlockedError("caractere de controle dans le nom: %r" % name)
    if name != name.rstrip(" ."):
        raise BlockedError("nom finissant par un espace ou un point: %r" % name)
    stem = name.split(".")[0].lower()
    if stem in WINDOWS_RESERVED_STEMS:
        raise BlockedError("nom reserve par Windows: %s" % name)
    if not SAFE_FILENAME_RE.match(name):
        raise BlockedError("nom de fichier hors motif portable: %s" % name)


def descriptor_filename(core_release_id: str) -> str:
    """Nom de fichier du descripteur : `core_release_id` avec ':' remplaces par '-'.

    La valeur de `core_release_id` n'est pas modifiee ; seul le nom du fichier change.
    """
    parts = core_release_id.split(":")
    if len(parts) != 3 or parts[0] != "core":
        raise BlockedError("core_release_id mal forme: %s" % core_release_id)
    validate_version(parts[1])
    if not SHA256_RE.match(parts[2]):
        raise BlockedError("segment digest mal forme: %s" % parts[2])
    name = "%s-%s-%s.json" % (parts[0], parts[1], parts[2])
    validate_portable_filename(name)
    return name


def descriptor_path(repo: Path, core_release_id: str) -> Path:
    return Path(repo) / RELEASES_DIR / descriptor_filename(core_release_id)


def validate_descriptor(doc: object) -> None:
    """Controle les 13 membres et la coherence de l'identite (IC-P25)."""
    if not isinstance(doc, dict):
        raise BlockedError("descripteur non objet")
    if set(doc) != set(DESCRIPTOR_MEMBERS):
        missing = sorted(set(DESCRIPTOR_MEMBERS) - set(doc))
        extra = sorted(set(doc) - set(DESCRIPTOR_MEMBERS))
        raise BlockedError("membres du descripteur non conformes (manquants %s, en trop %s)" % (missing, extra))
    version = doc.get("version")
    digest = doc.get("manifest_digest")
    if not isinstance(version, str) or not isinstance(digest, str):
        raise BlockedError("version ou manifest_digest absent")
    expected = build_release_id(version, digest)
    if doc.get("core_release_id") != expected:
        raise BlockedError("core_release_id ne se reconstruit pas: %s" % doc.get("core_release_id"))
    commit = doc.get("commit")
    if not isinstance(commit, str) or not re.match(r"^[0-9a-f]{40}([0-9a-f]{24})?$", commit):
        raise BlockedError("commit absent ou mal forme: %r" % (commit,))
    if doc.get("entry_count") != EXPECTED_ENTRIES:
        raise BlockedError("entry_count different de %d" % EXPECTED_ENTRIES)


# ------------------------------------------------------------------ inventaire

def compute_inventory(repo: Path, commit: str) -> list[dict]:
    """Inventaire {source, path, bytes, sha256} trie par source (critere B2)."""
    rows = []
    for item in tree_entries(repo, commit):
        rel = item["path"][len(CORE_PREFIX) + 1:]
        data = blob_bytes(repo, commit, item["path"])
        rows.append(
            {
                "source": rel,
                "path": item["path"],
                "bytes": len(data),
                "sha256": sha256_hex(data),
                "mode": item["mode"],
            }
        )
    return sorted(rows, key=lambda r: r["source"].encode("utf-8"))


def check_tree(repo: Path, commit: str) -> dict:
    """Controles du tree de C (C8 §2.4.8, IC-P23 et IC-P24)."""
    items = tree_entries(repo, commit)
    if len(items) != EXPECTED_ENTRIES:
        raise BlockedError("sxag/core contient %d lignes, attendu %d" % (len(items), EXPECTED_ENTRIES))
    for item in items:
        if item["mode"] != "100644" or item["type"] != "blob":
            raise BlockedError("mode ou type non conforme: %s %s" % (item["mode"], item["path"]))
    oids = [i["oid"] for i in items]
    if len(set(oids)) != len(oids):
        raise BlockedError("deux composants partagent un blob")
    if not gitattributes_rule_ok(repo):
        raise BlockedError("regle .gitattributes non conforme sous sxag/core/**")
    return {
        "lines": len(items),
        "modes": sorted({i["mode"] for i in items}),
        "distinct_blobs": len(set(oids)),
        "symlinks": sum(1 for i in items if i["mode"] == "120000"),
        "submodules": sum(1 for i in items if i["mode"] == "160000"),
        "missing_objects": has_missing_objects(repo, commit),
    }


def verify(repo: Path, commit: str, manifest: dict) -> dict:
    """Recalcule les 15 empreintes depuis les blobs et compare au manifeste."""
    tree = check_tree(repo, commit)
    inventory = {row["source"]: row for row in compute_inventory(repo, commit)}
    mismatches = []
    for entry in manifest["entries"]:
        row = inventory.get(entry["source"])
        if row is None:
            raise BlockedError("source absente du tree: %s" % entry["source"])
        if row["sha256"] != entry["sha256"]:
            mismatches.append({"source": entry["source"], "manifest": entry["sha256"], "blob": row["sha256"]})
    if mismatches:
        raise BlockedError("empreintes divergentes: %s" % json.dumps(mismatches))
    canonical = jcs_bytes(manifest)
    return {
        "commit": commit,
        "entries": len(manifest["entries"]),
        "manifest_digest": sha256_hex(canonical),
        "tree": tree,
        "mismatches": 0,
        "inventory": [
            {
                "source": row["source"],
                "bytes": row["bytes"],
                "sha256": row["sha256"],
                "oid": item["oid"],
            }
            for row, item in zip(compute_inventory(repo, commit), tree_entries(repo, commit))
        ],
    }


def load_manifest(path: Path) -> dict:
    return parse_manifest(path.read_bytes())


# -------------------------------------------------------------- lecture seule

def safe_write(base: Path, relpath: str, data: bytes) -> Path:
    """Ecriture refusee sous `sxag/core/` (IC-P23 : composants en lecture seule)."""
    normalized = relpath.replace(os.sep, "/").lstrip("/")
    for prefix in READ_ONLY_PREFIXES:
        if normalized == prefix.rstrip("/") or normalized.startswith(prefix):
            raise ReadOnlyViolation("ecriture refusee sous %s: %s" % (prefix, relpath))
    target = (base / normalized).resolve()
    try:
        target.relative_to(base.resolve())
    except ValueError:
        raise ReadOnlyViolation("chemin hors du depot: %s" % relpath) from None
    target.parent.mkdir(parents=True, exist_ok=True)
    with open(target, "wb") as handle:
        handle.write(data)
    return target


class ConsumerView:
    """Consommateur simule : il lit le Core et ne peut jamais l'ecrire (critere B4)."""

    def __init__(self, repo: Path, commit: str) -> None:
        self.repo = Path(repo)
        self.commit = resolve_commit(self.repo, commit)

    def read_component(self, source: str) -> bytes:
        validate_source(source)
        return blob_bytes(self.repo, self.commit, "%s/%s" % (CORE_PREFIX, source))

    def write_component(self, source: str, data: bytes) -> None:
        validate_source(source)
        safe_write(self.repo, "%s/%s" % (CORE_PREFIX, source), data)


# ------------------------------------------------------------------------ CLI

def _repo_root() -> Path:
    here = Path(__file__).resolve()
    return here.parents[2]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="core_manifest", description="SXAG Core manifest tool")
    parser.add_argument("command", choices=("verify", "inventory", "release-id"))
    parser.add_argument("--repo", default=None)
    parser.add_argument("--commit", required=True)
    parser.add_argument("--manifest", default=DEFAULT_MANIFEST)
    parser.add_argument("--version", default=None)
    parser.add_argument("--out", default=None)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    repo = Path(args.repo).resolve() if args.repo else _repo_root()
    try:
        check_repository(repo)
        commit = resolve_commit(repo, args.commit)
        if args.command == "verify":
            manifest = load_manifest(repo / args.manifest)
            report = verify(repo, commit, manifest)
            digest = report["manifest_digest"]
            if args.json:
                print(json.dumps(report, indent=2, ensure_ascii=True))
            else:
                print("commit          %s" % commit)
                print("entrees         %d" % report["entries"])
                print("modes           %s" % ", ".join(report["tree"]["modes"]))
                print("blobs distincts %d" % report["tree"]["distinct_blobs"])
                print("manifest_digest %s" % digest)
                print("RESULT          PASS")
            return 0
        if args.command == "inventory":
            rows = compute_inventory(repo, commit)
            payload = {
                "commit": commit,
                "core_release_digest": sha256_hex(jcs_bytes(load_manifest(repo / args.manifest))),
                "entry_count": len(rows),
                "entries": [{"source": r["source"], "bytes": r["bytes"], "sha256": r["sha256"]} for r in rows],
            }
            text = json.dumps(payload, indent=2, ensure_ascii=True) + "\n"
            if args.out:
                Path(args.out).write_text(text, encoding="utf-8")
                print("inventaire ecrit: %s (%d entrees)" % (args.out, len(rows)))
            else:
                print(text, end="")
            return 0
        if args.command == "release-id":
            if not args.version:
                raise BlockedError("--version est obligatoire pour release-id")
            digest = sha256_hex(jcs_bytes(load_manifest(repo / args.manifest)))
            print(build_release_id(args.version, digest))
            return 0
        raise BlockedError("commande inconnue")
    except (BlockedError, ReadOnlyViolation) as exc:
        print("BLOCKED: %s" % exc, file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
