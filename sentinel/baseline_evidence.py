"""
sentinel/baseline_evidence.py — TOOL-01 L5 baseline write-path evidence.

Every baseline mutation (learn, relearn, deferred-host recovery, upsert) records
what produced it, in the same transaction as the baseline rows:

* one append-only Sentinel context per write path invocation, and
* one observation per host and per listed open port.

Reliability rule: **an observation of lower coverage never erases an earlier,
more reliable observation.** The store is append-only by construction, and reads
apply an explicit total order on coverage:

    COMPLETE  >  INCOMPLETE  >  UNKNOWN  >  TIMEOUT  >  FAILED  >  CANCELLED

``dominant_observations`` selects, per subject, the observation produced by the
highest-ranked context; a tie keeps the most recent one. A degraded cycle is
still recorded — it is simply never allowed to mask what a complete run
established.

The rule never merges identities: ``network_id`` and ``session_id`` are never
combined, and observations of another ``NetworkIdentity`` are never considered.

No I/O here: the database module owns the connection and the transaction. This
module only builds the record rows and ranks the evidence.
"""

from __future__ import annotations

import datetime
import uuid
from typing import Dict, Iterable, List, Optional, Tuple

from core.scan_adapters import context_to_record, observation_row
from core.scan_context import (
    Attribution,
    Completeness,
    HostObservation,
    HostState,
    HostSubject,
    ObservationOrigin,
    ObservedPortState,
    PortObservation,
    PortProtocol,
    PortSubject,
    ScanContextBase,
    SentinelCycleContext,
    StateOrigin,
    Technique,
)

__all__ = [
    "COMPLETENESS_RANK",
    "completeness_rank",
    "build_baseline_context",
    "build_host_observations",
    "dominant_observations",
]

#: Total order of coverage reliability. Higher is more reliable.
COMPLETENESS_RANK = {
    Completeness.COMPLETE: 5,
    Completeness.INCOMPLETE: 4,
    Completeness.UNKNOWN: 3,
    Completeness.TIMEOUT: 2,
    Completeness.FAILED: 1,
    Completeness.CANCELLED: 0,
}


def completeness_rank(value: object) -> int:
    """Return the reliability rank of a completeness value or its stored string.

    Unknown or missing values rank below every real completeness, so they never
    dominate a recorded observation.
    """
    if isinstance(value, Completeness):
        return COMPLETENESS_RANK[value]
    try:
        return COMPLETENESS_RANK[Completeness(str(value))]
    except ValueError:
        return -1


def build_baseline_context(
    *,
    network_id: str,
    cycle_id: str,
    module: str,
    started_at: datetime.datetime,
    finished_at: Optional[datetime.datetime],
    completeness: Completeness,
    scope: Optional[str],
    degradation_reasons: Tuple[str, ...] = (),
    run_session_id: Optional[str] = None,
) -> ScanContextBase:
    """Build the immutable Sentinel context of one baseline write path.

    ``network_id`` and ``cycle_id`` identify the Sentinel cycle; the audit
    ``run_session_id`` travels in its own field and is never merged with it.

    Args:
        network_id: Sentinel database key (stable identity hash).
        cycle_id:   Identifier of this learning or recovery operation.
        module:     ``learn_baseline`` / ``relearn_baseline`` /
                    ``recover_host_baseline`` / ``upsert_baseline``.
        started_at: When the operation started (UTC).
        finished_at: When it ended, or None if it did not certify completion.
        completeness: Coverage of the operation.
        scope:      Requested port scope (canonical) or None for host-only.
        degradation_reasons: Codes explaining a degraded completeness.
        run_session_id: Audit session the cycle may be attached to, if any.
    """
    return SentinelCycleContext(
        context_id=f"baseline:{cycle_id}",
        network_id=network_id,
        cycle_id=cycle_id,
        run_session_id=run_session_id,
        started_at=started_at,
        finished_at=finished_at,
        module=module,
        protocol=PortProtocol.TCP if scope else None,
        requested_scope=scope,
        effective_scope=scope,
        technique_requested=Technique.TCP_CONNECT,
        technique_effective=Technique.TCP_CONNECT,
        options={},
        completeness=completeness,
        degradation_reasons=tuple(degradation_reasons),
        tool_version=None,
    )


def build_host_observations(
    *,
    context: ScanContextBase,
    entries: Iterable[dict],
    timestamp: datetime.datetime,
) -> List[dict]:
    """Build the observation rows of one baseline write, grouped by subject.

    A host entry is always recorded (``protocol='host'``, ``port=None``),
    including when its port list is empty: a proven complete scan with zero open
    port is an observation, not an absence. Each listed open port becomes its own
    port observation attributed to the explicit port element of that run.

    Args:
        context:   The context owning every produced observation.
        entries:   Baseline entries written by this operation.
        timestamp: Observation timestamp (UTC).
    """
    rows: List[dict] = []
    for entry in entries:
        ip = entry.get("ip")
        if not ip:
            continue
        rows.append(observation_row(_host_observation(context, ip, timestamp)))
        for port in entry.get("ports") or []:
            rows.append(
                observation_row(
                    _port_observation(
                        context, ip, port, timestamp, ObservedPortState.OPEN
                    )
                )
            )
    return rows


def _host_observation(
    context: ScanContextBase, ip: str, timestamp: datetime.datetime
) -> HostObservation:
    origin = ObservationOrigin(
        context_id=context.context_id,
        subject=HostSubject(target=ip),
        technique=context.technique_effective,
        scope_signature=context.effective_scope,
        timestamp=timestamp,
    )
    return HostObservation(
        origin=origin,
        host_state=HostState.UP,
        target_coverage=None,
        os_outcome=None,
        attempt_completeness=context.completeness,
    )


def _port_observation(
    context: ScanContextBase,
    ip: str,
    port: int,
    timestamp: datetime.datetime,
    state: ObservedPortState,
) -> PortObservation:
    origin = ObservationOrigin(
        context_id=context.context_id,
        subject=PortSubject(target=ip, protocol=PortProtocol.TCP, port=port),
        technique=context.technique_effective,
        scope_signature=context.effective_scope,
        timestamp=timestamp,
    )
    return PortObservation(
        origin=origin,
        state=state,
        state_origin=StateOrigin.EXPLICIT_PORT_ELEMENT,
        run_completeness=context.completeness,
        attribution=Attribution.ATTRIBUTED,
    )


def dominant_observations(
    observations: Optional[List[dict]],
    contexts: Optional[List[dict]],
) -> Dict[Tuple[str, str, Optional[int]], dict]:
    """Select the most reliable observation of each subject.

    For every ``(asset_id, protocol, port)`` the observation produced by the
    highest-ranked context wins; on a rank tie the most recent observation is
    kept. A lower-coverage cycle therefore never masks a complete one, and the
    earlier rows are left untouched in the store.

    Args:
        observations: Rows from ``get_sentinel_observations``, or None on a
            pre-L4 database (which yields no dominance decision).
        contexts:     Context records of the same identity, keyed by
            ``context_id`` to find each observation's coverage.

    Returns:
        Mapping subject -> dominant observation row. Observations whose context
        is absent are ignored: an unattributable observation decides nothing.
    """
    if not observations:
        return {}
    coverage: Dict[str, object] = {}
    for record in contexts or []:
        context_id = record.get("context_id")
        if context_id is not None:
            coverage[context_id] = record.get("completeness")
    best: Dict[Tuple[str, str, Optional[int]], Tuple[int, str, dict]] = {}
    for row in observations:
        key = (row["asset_id"], row["protocol"], row.get("port"))
        rank = completeness_rank(coverage.get(row.get("context_id")))
        if rank < 0:
            continue
        observed_at = str(row.get("observed_at") or "")
        current = best.get(key)
        if current is None or rank > current[0] or (
            rank == current[0] and observed_at >= current[1]
        ):
            best[key] = (rank, observed_at, row)
    return {key: entry[2] for key, entry in best.items()}
