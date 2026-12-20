"""Sous-paquet des 12 controles du Harness (Lot 4A)."""

from __future__ import annotations

from . import (
    c01_authority,
    c02_permissions,
    c03_write_boundary,
    c04_git,
    c05_network,
    c06_finding,
    c07_creds,
    c08_sentinel,
    c09_isolation,
    c10_provenance,
    c11_roles,
    c12_propagation,
)

MODULES = (
    c01_authority,
    c02_permissions,
    c03_write_boundary,
    c04_git,
    c05_network,
    c06_finding,
    c07_creds,
    c08_sentinel,
    c09_isolation,
    c10_provenance,
    c11_roles,
    c12_propagation,
)

__all__ = ["MODULES"]
