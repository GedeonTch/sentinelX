#!/usr/bin/env python3
"""sxag/normalize/view.py — SXAG Lot 2 : vue normalisee, ephemere, deterministe.

Contrat applique : C8 A1 (a7f9e07f...e36639) §4.1 (Normalization Layer),
§4.2 (I-1, I-2, IC-I3), §4.3 (`INV-3`, `INV-10`), §7.1 (Lot 2).

Regles :
- La vue existe en memoire seulement. Aucun fichier, cache, copie normative ou
  metadonnee inventee n'est produit (`INV-3`, I-2).
- Les octets sont lus par `git cat-file blob <commit>:<path>`, comme au Lot 1.
  Le working tree n'est jamais lu.
- `source_digest` est recalcule depuis ces octets. Une divergence avec le
  manifeste, une source absente ou un snapshot incomplet produit `BLOCKED`.
- Un composant porte les cinq membres de C8 §4.1. La version non etablie est
  le seul cas d'omission de `core_release_id` : `version=None` donne une vue a
  quatre membres, sans `BLOCKED` (AC5, `IC-I3`). Toute chaine fournie passe
  `validate_version` du Lot 1 : `""` et les chaines composees uniquement
  d'espaces sont refusees (`BLOCKED`), sans conversion silencieuse en `None`
  (C8 §2.4.5, `IC-P18`).
- Le hash de vue est le SHA-256 des octets RFC 8785 (JCS) de la liste triee
  par `id`, sans fin de ligne. La canonicalisation du Lot 1 est reutilisee.

Aucune dependance hors bibliotheque standard. Python 3.11+.
"""

from __future__ import annotations

import importlib.util
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
CORE_MANIFEST_TOOL = REPO_ROOT / "sxag" / "tools" / "core_manifest.py"

# Membres nominaux de la vue (C8 §4.1). `core_release_id` est omise si la
# version n'est pas etablie.
VIEW_MEMBERS = ("id", "kind", "source", "source_digest", "core_release_id")
BASE_MEMBERS = VIEW_MEMBERS[:4]
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")


def _load_core_manifest():
    """Charge l'outil du Lot 1 sans dupliquer ses regles ni ecrire de cache."""
    spec = importlib.util.spec_from_file_location(
        "sxag_core_manifest_lot2", CORE_MANIFEST_TOOL
    )
    if spec is None or spec.loader is None:
        raise RuntimeError("outil du Lot 1 introuvable: %s" % CORE_MANIFEST_TOOL)
    module = importlib.util.module_from_spec(spec)
    previous = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec.loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = previous
    return module


cm = _load_core_manifest()
BlockedError = cm.BlockedError


def version_established(version: object) -> bool:
    """Vrai si une version exploitable est fournie. Seul `None` = non etablie.

    Une chaine vide ou blanche n'est pas "non etablie" : elle est invalide et
    produit `BLOCKED` (C8 §2.4.5, `IC-P18`). Seul `None` autorise l'omission.
    """
    return isinstance(version, str) and version.strip() != ""


def resolve_version(version: object) -> str | None:
    """`None` -> omission AC5 ; chaine valide -> version ; sinon `BLOCKED`.

    Aucune normalisation : `""` et `"   "` ne deviennent jamais `None`.
    """
    if version is None:
        return None
    if not isinstance(version, str):
        raise BlockedError("version non textuelle: %r" % (version,))
    cm.validate_version(version)
    return version


def view_hash(view: list[dict] | tuple[dict, ...]) -> str:
    """SHA-256 des octets RFC 8785 de la vue. Deterministe, sans etat."""
    if not isinstance(view, (list, tuple)):
        raise BlockedError("vue non listable: %r" % type(view).__name__)
    rows = []
    for row in view:
        if not isinstance(row, dict):
            raise BlockedError("ligne de vue non objet")
        members = set(row)
        if members not in (set(BASE_MEMBERS), set(VIEW_MEMBERS)):
            raise BlockedError("membres de vue non conformes: %s" % sorted(members))
        for name in ("id", "kind", "source"):
            if not isinstance(row[name], str) or not row[name]:
                raise BlockedError("membre %s absent ou non textuel" % name)
        if not isinstance(row["source_digest"], str) or not SHA256_RE.match(row["source_digest"]):
            raise BlockedError("source_digest mal forme: %r" % (row["source_digest"],))
        if "core_release_id" in row:
            cm.build_release_id(*_split_release_id(row["core_release_id"]))
        rows.append(dict(row))
    return cm.sha256_hex(cm.jcs_bytes(rows))


def _split_release_id(core_release_id: str) -> tuple[str, str]:
    if not isinstance(core_release_id, str):
        raise BlockedError("core_release_id non textuel")
    parts = core_release_id.split(":")
    if len(parts) != 3 or parts[0] != "core":
        raise BlockedError("core_release_id mal forme: %s" % core_release_id)
    return parts[1], parts[2]


def build_view(
    repo: Path,
    commit: str,
    manifest: dict,
    *,
    version: str | None = None,
    expected_manifest_digest: str | None = None,
) -> dict:
    """Construit la vue depuis un snapshot de release (I-1).

    Preconditions : manifeste conforme (15 entrees), digest agrege concordant.
    Retour : `{"view": [...], "view_hash": "<sha256>"}`, rien d'autre.
    Toute divergence leve `BlockedError` ; aucun rattrapage implicite.
    """
    repo = Path(repo).resolve()
    resolved = cm.resolve_commit(repo, commit)
    cm.validate_manifest(manifest)

    digest = cm.manifest_digest(manifest)
    if expected_manifest_digest is not None:
        if not isinstance(expected_manifest_digest, str) or not SHA256_RE.match(expected_manifest_digest):
            raise BlockedError("digest attendu mal forme: %r" % (expected_manifest_digest,))
        if digest != expected_manifest_digest:
            raise BlockedError(
                "digest agrege divergent: manifeste %s, attendu %s"
                % (digest, expected_manifest_digest)
            )

    established = resolve_version(version)
    release_id = None if established is None else cm.build_release_id(established, digest)

    # Snapshot complet et non ambigu (I-1) : 15 lignes, modes 100644, blobs uniques.
    cm.check_tree(repo, resolved)
    tree_sources = {
        item["path"][len(cm.CORE_PREFIX) + 1:]
        for item in cm.tree_entries(repo, resolved)
    }
    manifest_sources = {entry["source"] for entry in manifest["entries"]}
    if tree_sources != manifest_sources:
        raise BlockedError(
            "snapshot incomplet: sources du tree absentes du manifeste %s"
            % sorted(tree_sources - manifest_sources)
        )

    view = []
    for entry in manifest["entries"]:
        raw = cm.blob_bytes(repo, resolved, "%s/%s" % (cm.CORE_PREFIX, entry["source"]))
        actual = cm.sha256_hex(raw)
        if actual != entry["sha256"]:
            raise BlockedError(
                "source mutee: %s (blob %s, manifeste %s)"
                % (entry["source"], actual, entry["sha256"])
            )
        row = {
            "id": entry["id"],
            "kind": entry["kind"],
            "source": entry["source"],
            "source_digest": actual,
        }
        if release_id is not None:
            row["core_release_id"] = release_id
        view.append(row)

    return {"view": view, "view_hash": view_hash(view)}


def normalize_release(
    repo: Path,
    commit: str,
    *,
    version: str | None = None,
    manifest_path: str | Path | None = None,
    expected_manifest_digest: str | None = None,
) -> dict:
    """Variante I-2 : charge le manifeste puis construit la vue, sans ecrire."""
    repo = Path(repo).resolve()
    path = repo / (manifest_path or cm.DEFAULT_MANIFEST)
    manifest = cm.load_manifest(path)
    return build_view(
        repo,
        commit,
        manifest,
        version=version,
        expected_manifest_digest=expected_manifest_digest,
    )
