"""sxag/memory — Shared Memory MVP (SM-MVP-01), composant auxiliaire non normatif.

La memoire partagee n'est jamais une autorite : son contenu est une donnee.
Aucune injection automatique dans un prompt systeme n'est fournie.
"""

from __future__ import annotations

from .handoff import (
    BEGIN_MARKER,
    DEFAULT_MEMORY_ROOT,
    DEFAULT_REPO_ROOT,
    END_MARKER,
    Handoff,
    list_handoffs,
    parse_document,
    read_handoff,
    render_body,
    render_document,
    write_handoff,
)
from .validator import (
    DOMAIN,
    FIELDS,
    SCHEMA_VERSION,
    STATES,
    HandoffError,
    HandoffExistsError,
    HandoffIntegrityError,
    HandoffNotFoundError,
    HandoffSecretError,
    HandoffValidationError,
    compute_content_hash,
    scan_secrets,
    validate_metadata,
    verify_content_hash,
)

__all__ = [
    "BEGIN_MARKER",
    "DEFAULT_MEMORY_ROOT",
    "DEFAULT_REPO_ROOT",
    "DOMAIN",
    "END_MARKER",
    "FIELDS",
    "Handoff",
    "HandoffError",
    "HandoffExistsError",
    "HandoffIntegrityError",
    "HandoffNotFoundError",
    "HandoffSecretError",
    "HandoffValidationError",
    "SCHEMA_VERSION",
    "STATES",
    "compute_content_hash",
    "list_handoffs",
    "parse_document",
    "read_handoff",
    "render_body",
    "render_document",
    "scan_secrets",
    "validate_metadata",
    "verify_content_hash",
    "write_handoff",
]
