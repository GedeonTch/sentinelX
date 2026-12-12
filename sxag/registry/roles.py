#!/usr/bin/env python3
"""sxag/registry/roles.py — Lot 3 : cinq roles normatifs C8 §8.4 (D9).

Controles IC-G3 a IC-G6 :
- IC-G3 : les cinq roles sont verifies, pas seulement reviewer contre auteur.
- IC-G4 : role absent, cumul non declare ou identite non attribuable -> `BLOCKED`.
- IC-G5 : reviewer identique a un autre role -> `BLOCKED`, aucune capacite `FUNCTIONAL`.
- IC-G6 : separation declarative, verifiee par la trace seulement.

Le writer technique n'est pas un sixieme role de pouvoir. Sa permission
d'ecriture ne vaut jamais permission d'approuver.

Aucune dependance hors bibliotheque standard. Python 3.11+.
"""

from __future__ import annotations

from .canonical import BlockedError

ROLE_NAMES = (
    "implementer",
    "manifest_author",
    "report_preparer",
    "reviewer",
    "owner",
)
TECHNICAL_ROLES = ROLE_NAMES[:3]
# Role technique sans pouvoir : sa permission d'ecriture ne vaut jamais approbation.
TECHNICAL_WRITER_ROLE = "registry_writer"
# Une autorite proprietaire ne se delegue jamais a un agent (C8 §8.4, role 5).
AGENT_PREFIXES = ("agent:", "agent/", "bot:", "model:")
# Incompatibilites explicites de C8 §8.4.
FORBIDDEN_EQUAL = (
    ("reviewer", "implementer"),
    ("reviewer", "manifest_author"),
    ("reviewer", "report_preparer"),
    ("manifest_author", "implementer"),
    ("owner", "reviewer"),
)


def _clean_actor(value: object, role: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise BlockedError("role %s non attribuable: %r" % (role, value))
    if value.strip() != value:
        raise BlockedError("role %s entoure d'espaces: %r" % (role, value))
    return value


def validate_assignment(assignment: object, *, scope_ref: str | None = None) -> dict:
    """Valide une declaration de roles et renvoie sa forme normalisee.

    `assignment` : dict role -> identifiant d'acteur, plus la cle optionnelle
    `declared_overlaps` (liste de `role1=role2`) pour tout cumul des roles 1-3.
    """
    if not isinstance(assignment, dict):
        raise BlockedError("declaration de roles non objet")
    allowed = set(ROLE_NAMES) | {"declared_overlaps"}
    extra = set(assignment) - allowed
    if extra:
        raise BlockedError("membres de roles inconnus: %s" % sorted(extra))

    roles = {}
    for role in ROLE_NAMES:
        if role not in assignment:
            raise BlockedError("role obligatoire absent: %s (IC-G3)" % role)
        roles[role] = _clean_actor(assignment[role], role)

    lowered_owner = roles["owner"].lower()
    if lowered_owner.startswith(AGENT_PREFIXES):
        raise BlockedError(
            "proprietaire delegue a un agent refuse: %s (IC-G3)" % roles["owner"]
        )

    for left, right in FORBIDDEN_EQUAL:
        if roles[left] == roles[right]:
            raise BlockedError(
                "cumul interdit %s/%s pour %s (IC-G4)" % (left, right, roles[left])
            )

    declared = assignment.get("declared_overlaps", [])
    if not isinstance(declared, list) or any(not isinstance(item, str) for item in declared):
        raise BlockedError("declared_overlaps doit etre une liste de chaines")
    normalized_overlaps = set()
    for item in declared:
        parts = item.split("=")
        if len(parts) != 2 or parts[0] not in TECHNICAL_ROLES or parts[1] not in TECHNICAL_ROLES:
            raise BlockedError("cumul declare mal forme: %r" % item)
        if parts[0] == parts[1]:
            raise BlockedError("cumul trivial refuse: %r" % item)
        normalized_overlaps.add("=".join(sorted(parts)))

    actual_overlaps = set()
    for index, left in enumerate(TECHNICAL_ROLES):
        for right in TECHNICAL_ROLES[index + 1:]:
            if roles[left] == roles[right]:
                actual_overlaps.add("=".join(sorted((left, right))))

    undeclared = actual_overlaps - normalized_overlaps
    if undeclared:
        raise BlockedError(
            "cumul de roles 1-3 non declare: %s (IC-G4)" % sorted(undeclared)
        )
    fictive = normalized_overlaps - actual_overlaps
    if fictive:
        raise BlockedError(
            "cumul declare sans acteur commun: %s" % sorted(fictive)
        )

    result = {"roles": roles, "declared_overlaps": sorted(normalized_overlaps)}
    if scope_ref is not None:
        if not isinstance(scope_ref, str) or not scope_ref.strip():
            raise BlockedError("scope_ref absent ou vide")
        result["scope_ref"] = scope_ref
    return result


def require_actor_matches(
    declaration: dict, actor_ref: str, declared_role: str
) -> None:
    """Verifie que l'acteur declare un role qu'il detient reellement (IC-G4)."""
    if not isinstance(actor_ref, str) or not actor_ref.strip():
        raise BlockedError("acteur non attribuable")
    if declared_role == TECHNICAL_WRITER_ROLE:
        return
    if declared_role not in ROLE_NAMES:
        raise BlockedError("declared_role inconnu: %r" % (declared_role,))
    if declaration["roles"][declared_role] != actor_ref:
        raise BlockedError(
            "l'acteur %s ne detient pas le role declare %s (IC-G4)"
            % (actor_ref, declared_role)
        )


def require_transaction_assignment(
    assignment: object, *, actor_ref: str, declared_role: str
) -> dict:
    """Exige et valide l'attribution des cinq roles avant toute ecriture."""
    if assignment is None:
        raise BlockedError(
            "attribution des cinq roles obligatoire avant ecriture transactionnelle (C8 §8.4)"
        )
    declaration = validate_assignment(assignment)
    require_actor_matches(declaration, actor_ref, declared_role)
    return declaration


def require_independent_reviewer(actor_ref: str, reviewer_ref: str) -> None:
    """Refuse une auto-revue attribuable (IC-G3, `SEC-07`)."""
    if not isinstance(actor_ref, str) or not actor_ref.strip():
        raise BlockedError("acteur non attribuable")
    if actor_ref == reviewer_ref:
        raise BlockedError("le reviewer ne peut pas etre l'auteur (IC-G3)")
