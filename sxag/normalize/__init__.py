"""SXAG Lot 2 — Normalization Layer : vue ephemere du Core.

API publique :
    build_view(...)       -> {"view": [...], "view_hash": "..."}
    normalize_release(...) -> meme resultat, manifeste charge depuis le depot
    view_hash(view)       -> SHA-256 (RFC 8785) de la vue
    resolve_version(v)    -> version valide, ou None si v est None ; sinon BLOCKED
    VIEW_MEMBERS          -> les cinq membres contractuels
    BlockedError          -> divergence detectee, aucun resultat partiel
"""

from .view import (
    BASE_MEMBERS,
    VIEW_MEMBERS,
    BlockedError,
    build_view,
    normalize_release,
    resolve_version,
    version_established,
    view_hash,
)

__all__ = [
    "BASE_MEMBERS",
    "VIEW_MEMBERS",
    "BlockedError",
    "build_view",
    "normalize_release",
    "resolve_version",
    "version_established",
    "view_hash",
]
