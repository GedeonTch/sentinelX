"""
reports/technique_projection.py — TOOL-01 L6 minimal technical projection.

The HTML report shows, per machine and per module, what the scan technically
did: the technique that ran, its protocol, the compact scope, the completeness
it reached and the reason it was degraded when it was. The projection is
deliberately minimal and purely technical.

Never included (not even when present in a context record):

* a UID, a capability set (CapEff / CapBnd) or any privilege evidence;
* a local path, an environment variable, a secret or a token;
* the raw options mapping, which may carry environment-derived values.

The JSON report contract T20 is untouched: this projection feeds the HTML
machine cards only and never adds a key to the JSON payload.
"""

from __future__ import annotations

from typing import Dict, Iterable, List, Optional

__all__ = [
    "COMPLETENESS_LABELS",
    "build_technique_projection",
]

#: Human labels for the technical completeness states shown in the report.
COMPLETENESS_LABELS = {
    "complete": "complète",
    "incomplete": "incomplète",
    "failed": "échouée",
    "timeout": "expirée",
    "cancelled": "annulée",
    "unknown": "inconnue",
}

#: The projection is an allow-list: only ``technique_effective``, ``protocol``,
#: ``effective_scope`` and ``completeness`` are read from a context record.
#: Anything else is dropped rather than echoed from a full dict.

#: The only option keys that may be shown; all other options stay private.
_SAFE_OPTION_KEYS = ("technique_flag",)


def _compact_scope(scope: Optional[str]) -> str:
    """Return the compact scope text, or an empty string when unknown.

    The stored scope is already canonical. A long enumerate list is shortened
    on its first segments so the report stays readable; no port is ever
    expanded beyond what the scan recorded.
    """
    if not scope:
        return ""
    text = str(scope)
    if len(text) <= 48:
        return text
    parts = text.split(",")
    kept: List[str] = []
    for part in parts:
        candidate = ",".join(kept + [part])
        if len(candidate) > 44:
            break
        kept.append(part)
    if not kept:
        return text[:45] + "…"
    return ",".join(kept) + ",…"


def _degradation_reason(record: dict) -> str:
    """Return the first degradation reason, already a stable internal code."""
    reasons = record.get("degradation_reasons") or []
    if not isinstance(reasons, (list, tuple)):
        return ""
    for reason in reasons:
        if isinstance(reason, str) and reason.strip():
            return reason.strip()
    return ""


def _project_one(record: dict) -> dict:
    """Project a single stored context record onto the allowed technical fields."""
    completeness = str(record.get("completeness") or "")
    options = record.get("options") if isinstance(record.get("options"), dict) else {}
    safe_options = {
        key: str(options[key])
        for key in _SAFE_OPTION_KEYS
        if key in options and isinstance(options[key], (str, int, float, bool))
    }
    projected = {
        "technique": str(record.get("technique_effective") or ""),
        "protocol": str(record.get("protocol") or ""),
        "scope": _compact_scope(record.get("effective_scope")),
        "completeness": completeness,
        "completeness_label": COMPLETENESS_LABELS.get(completeness, completeness),
        "degraded": bool(_degradation_reason(record)),
        "degradation_reason": _degradation_reason(record),
        "options": safe_options,
    }
    # Defensive: the allow-list above is the whole projection. Never echo a key
    # that is not explicitly listed, even if a record was stored with extra data.
    return {key: projected[key] for key in (
        "technique", "protocol", "scope", "completeness",
        "completeness_label", "degraded", "degradation_reason", "options",
    )}


def build_technique_projection(
    contexts: Optional[Iterable[dict]],
) -> Dict[str, Dict[str, dict]]:
    """Group the latest technical projection of each module by target IP.

    Returns ``{target_ip: {module: projection}}`` using the most recent context
    of each ``(target, module)`` pair. An empty input yields an empty mapping;
    a legacy session without contexts shows nothing rather than a fabricated
    technical statement.

    Args:
        contexts: Stored context records of a session (``get_scan_contexts``),
            or None when the session database predates the table.
    """
    if not contexts:
        return {}
    latest: Dict[str, Dict[str, dict]] = {}
    for record in contexts:
        if not isinstance(record, dict):
            continue
        target = record.get("target_ip")
        module = record.get("module")
        if not target or not module:
            continue
        started = str(record.get("started_at") or "")
        bucket = latest.setdefault(target, {})
        current = bucket.get(module)
        if current is None or started >= current[0]:
            bucket[module] = (started, _project_one(record))
    return {
        target: {module: entry[1] for module, entry in modules.items()}
        for target, modules in latest.items()
    }
