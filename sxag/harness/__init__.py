"""sxag.harness — Lot 4A : 12 controles, 6 refus, RunResult MOCK."""

from __future__ import annotations

from .result import (
    CONTROL_IDS,
    REFUSAL_IDS,
    build_run_result,
    control_row,
    refusal_row,
    validate_na_exceptions,
)

__all__ = [
    "CONTROL_IDS",
    "REFUSAL_IDS",
    "build_run_result",
    "control_row",
    "refusal_row",
    "validate_na_exceptions",
]
