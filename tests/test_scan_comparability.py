"""TOOL-01 L3 LOT 3 — oracles and invariants for ``core.scan_comparability``.

Covered exhaustively:

* ``CASE_ROWS`` 1..23 (R2.2 §C.4.4)
* ``ENRICH_CASES`` E01..E26 (R2.2 §C.4.6)
* ``VERIFY_CASES`` V01..V27 (R2.2 §C.6)

Plus the LOT 3 invariants: purity (no network/file/subprocess/database), no
status mutation, strict object identity of receipts/handles, UNKNOWN never
converted, C27 choice C, D-07 demonstrated by injection.
"""

from __future__ import annotations

import ast
import builtins
import dataclasses
import socket
import sqlite3
import subprocess
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

import pytest

import core.scan_comparability as sc
from core.scan_comparability import (
    CLOSURE_CHECKS,
    BoundRelation,
    ChainToken,
    ChainView,
    ClosureCheck,
    Compatibility as CP,
    ControlRequest,
    CurrentControlEntry,
    CurrentReceipt,
    Direction,
    Dominance as DM,
    EnrichReason,
    EnrichSource,
    EnrichedState,
    EvidenceAssessment,
    HistoryEntry,
    HistoryReceipt,
    MatchValue as MV,
    ObservationHandle,
    ObservationPair,
    ObservationRelation,
    PreviousConsolidatedState,
    ProducerSnapshot,
    ReasonCode as RC,
    StatusEffect,
    StatusEligibility,
    TechniqueRelation as TR,
    VerifyAssessment,
    assess_verify_closure,
    compare,
    enrich,
)
from core.scan_context import (
    Attribution as AT,
    AuditSessionContext,
    Completeness as CM,
    CompletenessRelation as CR,
    CoverageValue as CV,
    ObservationOrigin,
    ObservedPortState as OPS,
    PortObservation,
    PortProtocol,
    PortSubject,
    ScopeRelation as SR,
    SentinelCycleContext,
    StateOrigin,
    Technique as TC,
)

T = "10.0.0.1"
T2 = "10.0.0.2"


# ---------------------------------------------------------------------------
# Builders
# ---------------------------------------------------------------------------


def _dt(day: int = 1) -> datetime:
    return datetime(2026, 1, day, tzinfo=timezone.utc)


def make_context(
    *,
    context_id: str = "ctx-1",
    technique: TC = TC.TCP_SYN,
    protocol: PortProtocol = PortProtocol.TCP,
    requested: str | None = "443",
    effective: str | None = "443",
    completeness: CM = CM.COMPLETE,
    session_id: str = "session-1",
) -> AuditSessionContext:
    return AuditSessionContext(
        context_id=context_id,
        started_at=_dt(),
        finished_at=_dt(),
        module="tcp_scan",
        protocol=protocol,
        requested_scope=requested,
        effective_scope=effective,
        technique_requested=technique,
        technique_effective=technique,
        options={},
        completeness=completeness,
        degradation_reasons=(),
        tool_version="7.94",
        session_id=session_id,
    )


_CTX = make_context()


def make_obs(
    *,
    state: OPS,
    technique: TC = TC.TCP_SYN,
    scope: str | None = "443",
    target: str = T,
    port: int = 443,
    protocol: PortProtocol = PortProtocol.TCP,
    attr: AT = AT.ATTRIBUTED,
    run: CM = CM.COMPLETE,
    context: AuditSessionContext = _CTX,
    state_origin: StateOrigin | None = None,
) -> PortObservation:
    if state_origin is None:
        state_origin = (
            StateOrigin.ABSENT
            if state is OPS.NOT_OBSERVED
            else StateOrigin.EXPLICIT_PORT_ELEMENT
        )
    origin = ObservationOrigin(
        context_id=context.context_id,
        subject=PortSubject(target=target, protocol=protocol, port=port),
        technique=technique,
        scope_signature=scope,
        timestamp=_dt(),
    )
    return PortObservation(
        origin=origin,
        state=state,
        state_origin=state_origin,
        run_completeness=run,
        attribution=attr,
    )


def make_pair(prev_obs, cur_obs, *, emissions=None, token=None, diagnostic: bool = False):
    token = token or ChainToken()
    prev_handle = None if prev_obs is None else ObservationHandle(_CTX, prev_obs)
    cur_handle = ObservationHandle(_CTX, cur_obs)
    if emissions is None:
        emissions = tuple(h for h in (prev_handle, cur_handle) if h is not None)
    view = ChainView(token, emissions, ())
    pair = ObservationPair(token, prev_handle, cur_handle, diagnostic, view)
    return pair, prev_handle, cur_handle


def _dimensions(relation: BoundRelation):
    r = relation.result
    return (
        r.target_match,
        r.protocol_match,
        r.port_covered_before,
        r.port_covered_now,
        r.scope_relation,
        r.technique_relation,
        r.completeness_relation,
        r.compatibility,
        r.dominance,
        r.reason,
    )


# ---------------------------------------------------------------------------
# A. CASE_ROWS — oracle literal (R2.2 §C.4.4)
# ---------------------------------------------------------------------------


def _spec(
    target=T,
    protocol="tcp",
    technique=TC.TCP_SYN,
    run=CM.COMPLETE,
    attr=AT.ATTRIBUTED,
    state=OPS.OPEN,
    scope="443",
):
    return dict(
        target=target,
        protocol=PortProtocol(protocol),
        technique=technique,
        run=run,
        attr=attr,
        state=state,
        scope=scope,
    )


CASE_ROWS = (
    (
        1,
        None,
        _spec(state=OPS.CLOSED, scope="1-1024"),
        443,
        (
            MV.UNKNOWN, MV.UNKNOWN, CV.UNKNOWN, CV.TRUE, SR.UNKNOWN, TR.UNKNOWN,
            CR.UNKNOWN, CP.UNKNOWN, DM.UNKNOWN, RC.R_PREVIOUS_UNKNOWN,
        ),
    ),
    (
        2,
        _spec(target=T2, state=OPS.OPEN, scope="1-1024"),
        _spec(state=OPS.CLOSED, scope="1-1024"),
        443,
        (
            MV.FALSE, MV.TRUE, CV.TRUE, CV.TRUE, SR.UNKNOWN, TR.UNKNOWN,
            CR.BOTH_COMPLETE, CP.NOT_COMPARABLE, DM.NEITHER, RC.R_TARGET_MISMATCH,
        ),
    ),
    (
        3,
        _spec(protocol="udp", technique=TC.UDP, state=OPS.OPEN),
        _spec(state=OPS.CLOSED),
        443,
        (
            MV.TRUE, MV.FALSE, CV.TRUE, CV.TRUE, SR.UNKNOWN, TR.INCOMPATIBLE,
            CR.BOTH_COMPLETE, CP.NOT_COMPARABLE, DM.NEITHER, RC.R_PROTOCOL_MISMATCH,
        ),
    ),
    (
        4,
        _spec(technique=TC.UNKNOWN, state=OPS.OPEN),
        _spec(state=OPS.CLOSED),
        443,
        (
            MV.TRUE, MV.TRUE, CV.TRUE, CV.TRUE, SR.EQUAL, TR.UNKNOWN,
            CR.BOTH_COMPLETE, CP.UNKNOWN, DM.UNKNOWN, RC.R_TECHNIQUE_UNKNOWN,
        ),
    ),
    (
        5,
        _spec(state=OPS.OPEN),
        _spec(state=OPS.CLOSED, scope=None),
        443,
        (
            MV.TRUE, MV.TRUE, CV.TRUE, CV.UNKNOWN, SR.UNKNOWN, TR.SAME,
            CR.BOTH_COMPLETE, CP.UNKNOWN, DM.UNKNOWN, RC.R_SCOPE_UNKNOWN,
        ),
    ),
    (
        6,
        _spec(state=OPS.OPEN, scope="80"),
        _spec(state=OPS.CLOSED, scope="443"),
        443,
        (
            MV.TRUE, MV.TRUE, CV.FALSE, CV.TRUE, SR.DISJOINT, TR.SAME,
            CR.BOTH_COMPLETE, CP.INSUFFICIENT, DM.UNKNOWN, RC.R_SCOPE_DISJOINT,
        ),
    ),
    (
        7,
        _spec(state=OPS.OPEN, scope="1-1024"),
        _spec(state=OPS.CLOSED, scope="1-1024"),
        8443,
        (
            MV.TRUE, MV.TRUE, CV.FALSE, CV.FALSE, SR.EQUAL, TR.SAME,
            CR.BOTH_COMPLETE, CP.INSUFFICIENT, DM.UNKNOWN, RC.R_PORT_OUT_OF_SCOPE,
        ),
    ),
    (
        8,
        _spec(state=OPS.OPEN),
        _spec(state=OPS.CLOSED, run=CM.UNKNOWN),
        443,
        (
            MV.TRUE, MV.TRUE, CV.TRUE, CV.TRUE, SR.EQUAL, TR.SAME,
            CR.UNKNOWN, CP.UNKNOWN, DM.UNKNOWN, RC.R_COMPLETENESS_UNKNOWN,
        ),
    ),
    (
        9,
        _spec(state=OPS.OPEN),
        _spec(technique=TC.DISCOVERY, state=OPS.CLOSED),
        443,
        (
            MV.TRUE, MV.TRUE, CV.TRUE, CV.TRUE, SR.EQUAL, TR.INCOMPATIBLE,
            CR.BOTH_COMPLETE, CP.NOT_COMPARABLE, DM.NEITHER, RC.R_TECHNIQUE_INCOMPATIBLE,
        ),
    ),
    (
        10,
        _spec(state=OPS.OPEN),
        _spec(attr=AT.NOT_LISTED, state=OPS.NOT_OBSERVED),
        443,
        (
            MV.TRUE, MV.TRUE, CV.TRUE, CV.TRUE, SR.EQUAL, TR.SAME,
            CR.BOTH_COMPLETE, CP.INSUFFICIENT, DM.UNKNOWN, RC.R_PORT_NOT_ATTRIBUTED,
        ),
    ),
    (
        11,
        _spec(state=OPS.OPEN),
        _spec(state=OPS.OPEN),
        443,
        (
            MV.TRUE, MV.TRUE, CV.TRUE, CV.TRUE, SR.EQUAL, TR.SAME,
            CR.BOTH_COMPLETE, CP.COMPARABLE, DM.EQUAL, RC.R_SAME_TECHNIQUE_COMPLETE,
        ),
    ),
    (
        12,
        _spec(technique=TC.TCP_CONNECT, state=OPS.OPEN),
        _spec(technique=TC.TCP_SYN, state=OPS.OPEN),
        443,
        (
            MV.TRUE, MV.TRUE, CV.TRUE, CV.TRUE, SR.EQUAL, TR.CURRENT_UPGRADE,
            CR.BOTH_COMPLETE, CP.COMPARABLE, DM.CURRENT_DOMINATES, RC.R_CURRENT_UPGRADE,
        ),
    ),
    (
        13,
        _spec(technique=TC.TCP_SYN, state=OPS.OPEN),
        _spec(technique=TC.TCP_CONNECT, state=OPS.OPEN),
        443,
        (
            MV.TRUE, MV.TRUE, CV.TRUE, CV.TRUE, SR.EQUAL, TR.CURRENT_DOWNGRADE,
            CR.BOTH_COMPLETE, CP.COMPARABLE, DM.PREVIOUS_DOMINATES, RC.R_CURRENT_DOWNGRADE,
        ),
    ),
    (
        14,
        _spec(state=OPS.OPEN),
        _spec(run=CM.INCOMPLETE, attr=AT.NOT_LISTED, state=OPS.NOT_OBSERVED),
        443,
        (
            MV.TRUE, MV.TRUE, CV.TRUE, CV.TRUE, SR.EQUAL, TR.SAME,
            CR.CURRENT_INCOMPLETE, CP.INSUFFICIENT, DM.PREVIOUS_DOMINATES, RC.R_CURRENT_INCOMPLETE,
        ),
    ),
    (
        15,
        _spec(state=OPS.OPEN),
        _spec(run=CM.INCOMPLETE, state=OPS.CLOSED),
        443,
        (
            MV.TRUE, MV.TRUE, CV.TRUE, CV.TRUE, SR.EQUAL, TR.SAME,
            CR.CURRENT_INCOMPLETE, CP.INSUFFICIENT, DM.UNKNOWN, RC.R_COMPLETENESS_CONFLICT,
        ),
    ),
    (
        16,
        _spec(run=CM.INCOMPLETE, attr=AT.NOT_LISTED, state=OPS.NOT_OBSERVED),
        _spec(state=OPS.CLOSED),
        443,
        (
            MV.TRUE, MV.TRUE, CV.TRUE, CV.TRUE, SR.EQUAL, TR.SAME,
            CR.PREVIOUS_INCOMPLETE, CP.INSUFFICIENT, DM.CURRENT_DOMINATES, RC.R_PREVIOUS_INCOMPLETE,
        ),
    ),
    (
        17,
        _spec(run=CM.INCOMPLETE, state=OPS.OPEN),
        _spec(technique=TC.TCP_CONNECT, state=OPS.CLOSED),
        443,
        (
            MV.TRUE, MV.TRUE, CV.TRUE, CV.TRUE, SR.EQUAL, TR.CURRENT_DOWNGRADE,
            CR.PREVIOUS_INCOMPLETE, CP.INSUFFICIENT, DM.UNKNOWN, RC.R_COMPLETENESS_CONFLICT,
        ),
    ),
    (
        18,
        _spec(run=CM.INCOMPLETE, state=OPS.OPEN),
        _spec(run=CM.TIMEOUT, attr=AT.NOT_LISTED, state=OPS.NOT_OBSERVED),
        443,
        (
            MV.TRUE, MV.TRUE, CV.TRUE, CV.TRUE, SR.EQUAL, TR.SAME,
            CR.BOTH_INCOMPLETE, CP.INSUFFICIENT, DM.NEITHER, RC.R_BOTH_INCOMPLETE,
        ),
    ),
    (
        19,
        _spec(state=OPS.OPEN, scope="1-1024"),
        _spec(state=OPS.CLOSED, scope="443"),
        443,
        (
            MV.TRUE, MV.TRUE, CV.TRUE, CV.TRUE, SR.CURRENT_SUBSET, TR.SAME,
            CR.BOTH_COMPLETE, CP.COMPARABLE, DM.EQUAL, RC.R_SAME_TECHNIQUE_COMPLETE,
        ),
    ),
    (
        20,
        _spec(run=CM.INCOMPLETE, attr=AT.NOT_LISTED, state=OPS.NOT_OBSERVED),
        _spec(attr=AT.NOT_LISTED, state=OPS.NOT_OBSERVED),
        443,
        (
            MV.TRUE, MV.TRUE, CV.TRUE, CV.TRUE, SR.EQUAL, TR.SAME,
            CR.PREVIOUS_INCOMPLETE, CP.INSUFFICIENT, DM.NEITHER, RC.R_PORT_NOT_ATTRIBUTED,
        ),
    ),
    (
        21,
        _spec(attr=AT.NOT_LISTED, state=OPS.NOT_OBSERVED),
        _spec(run=CM.INCOMPLETE, attr=AT.NOT_LISTED, state=OPS.NOT_OBSERVED),
        443,
        (
            MV.TRUE, MV.TRUE, CV.TRUE, CV.TRUE, SR.EQUAL, TR.SAME,
            CR.CURRENT_INCOMPLETE, CP.INSUFFICIENT, DM.NEITHER, RC.R_PORT_NOT_ATTRIBUTED,
        ),
    ),
    (
        22,
        _spec(run=CM.INCOMPLETE, state=OPS.OPEN),
        _spec(attr=AT.NOT_LISTED, state=OPS.NOT_OBSERVED),
        443,
        (
            MV.TRUE, MV.TRUE, CV.TRUE, CV.TRUE, SR.EQUAL, TR.SAME,
            CR.PREVIOUS_INCOMPLETE, CP.INSUFFICIENT, DM.UNKNOWN, RC.R_COMPLETE_SIDE_UNATTRIBUTED,
        ),
    ),
    (
        23,
        _spec(attr=AT.NOT_LISTED, state=OPS.NOT_OBSERVED),
        _spec(run=CM.INCOMPLETE, state=OPS.OPEN),
        443,
        (
            MV.TRUE, MV.TRUE, CV.TRUE, CV.TRUE, SR.EQUAL, TR.SAME,
            CR.CURRENT_INCOMPLETE, CP.INSUFFICIENT, DM.UNKNOWN, RC.R_COMPLETE_SIDE_UNATTRIBUTED,
        ),
    ),
)


def _obs_from(spec, port):
    return make_obs(**spec, port=port)


@pytest.mark.parametrize("case_id,prev,cur,port,expected", CASE_ROWS, ids=[f"C{row[0]:02d}" for row in CASE_ROWS])
def test_case_rows(case_id, prev, cur, port, expected):
    pair, _, _ = make_pair(None if prev is None else _obs_from(prev, port), _obs_from(cur, port))
    relation = compare(pair, port)
    assert isinstance(relation, BoundRelation)
    assert relation.pair is pair
    assert _dimensions(relation) == expected


def test_case_rows_ids_are_exactly_1_to_23():
    ids = [row[0] for row in CASE_ROWS]
    assert ids == list(range(1, 24))
    assert len(set(ids)) == 23


def test_case_rows_cover_every_reason_code():
    reasons = {row[4][9] for row in CASE_ROWS}
    assert reasons == set(RC)


def test_bound_relation_direction_is_derived_only_from_technique():
    pair, _, _ = make_pair(None, _obs_from(_spec(state=OPS.CLOSED), 443))
    assert compare(pair, 443).direction is Direction.UNKNOWN

    pair, _, _ = make_pair(
        _obs_from(_spec(technique=TC.TCP_CONNECT, state=OPS.OPEN), 443),
        _obs_from(_spec(technique=TC.TCP_SYN, state=OPS.CLOSED), 443),
    )
    assert compare(pair, 443).direction is Direction.UPGRADE

    pair, _, _ = make_pair(
        _obs_from(_spec(technique=TC.TCP_SYN, state=OPS.OPEN), 443),
        _obs_from(_spec(technique=TC.TCP_CONNECT, state=OPS.CLOSED), 443),
    )
    assert compare(pair, 443).direction is Direction.DOWNGRADE

    pair, _, _ = make_pair(
        _obs_from(_spec(state=OPS.OPEN), 443),
        _obs_from(_spec(state=OPS.CLOSED), 443),
    )
    assert compare(pair, 443).direction is Direction.SAME


# ---------------------------------------------------------------------------
# B. ENRICH_CASES — oracle prescrit (R2.2 §C.4.6)
# ---------------------------------------------------------------------------

_O = OPS.OPEN
_C = OPS.CLOSED
_U = OPS.UNAVAILABLE
_N = OPS.NOT_OBSERVED

ENRICH_CASES = {
    # receipt ; previous -> current ; variation ; expected output
    "E01": dict(receipt=None, prev=None, cur=_C, expect=dict(value=_C, source="CURRENT", origin="c", projection=True, reason="FIRST_EXPLICIT")),
    "E02": dict(receipt=None, prev=None, cur=_N, expect=dict(value=None, source="UNKNOWN", origin=None, projection=False, reason="FIRST_NO_PROOF")),
    "E03": dict(receipt=_O, prev=_O, cur=_C, cur_protocol="udp", expect="ValueError"),
    "E04": dict(receipt=_O, prev=_O, cur=_C, prev_technique=TC.UNKNOWN, expect=dict(value=_O, source="PREVIOUS", origin="b", projection=False, reason="RELATION_UNKNOWN")),
    "E05": dict(receipt=_O, prev=_O, cur=_C, prev_run=CM.INCOMPLETE, expect=dict(value=_O, source="PREVIOUS", origin="b", projection=False, reason="QUALITY_CONFLICT")),
    "E06": dict(receipt=_O, prev=_O, cur=_C, prev_technique=TC.TCP_CONNECT, cur_technique=TC.TCP_SYN, expect=dict(value=_C, source="CURRENT", origin="c", projection=True, reason="CURRENT_DOMINATES")),
    "E07": dict(receipt=_C, prev=_C, cur=_C, prev_technique=TC.TCP_CONNECT, cur_technique=TC.TCP_SYN, expect=dict(value=_C, source="CURRENT", origin="c", projection=False, reason="CURRENT_DOMINATES")),
    "E08": dict(receipt=_O, prev=_O, cur=_U, prev_technique=TC.TCP_CONNECT, cur_technique=TC.TCP_SYN, expect=dict(value=_O, source="PREVIOUS", origin="b", projection=False, reason="CURRENT_NOT_PROVEN")),
    "E09": dict(receipt=_C, prev=_C, cur=_O, prev_technique=TC.TCP_SYN, cur_technique=TC.TCP_CONNECT, expect=dict(value=_C, source="PREVIOUS", origin="b", projection=False, reason="PREVIOUS_DOMINATES")),
    "E10": dict(receipt=_C, prev=_C, cur=_C, expect=dict(value=_C, source="PREVIOUS", origin="b", projection=False, reason="EQUAL_SAME_STATE")),
    "E11": dict(receipt=_O, prev=_O, cur=_C, expect=dict(value=_O, source="CONFLICT", origin="b", projection=False, reason="STATE_CONFLICT", disagreement=True)),
    "E12": dict(receipt=_O, prev=_O, cur=_U, expect=dict(value=_O, source="PREVIOUS", origin="b", projection=False, reason="EQUAL_CURRENT_NOT_PROVEN")),
    "E13": dict(receipt=_O, prev=_O, cur=_C, cur_scope="80", expect=dict(value=_O, source="PREVIOUS", origin="b", projection=False, reason="NO_PROVEN_DOMINANCE")),
    "E14": dict(receipt=_O, prev=_O, cur=_C, prev_run=CM.INCOMPLETE, cur_run=CM.INCOMPLETE, expect=dict(value=_O, source="PREVIOUS", origin="b", projection=False, reason="NO_PROVEN_DOMINANCE")),
    "E15": dict(receipt=_O, prev=_O, cur=_O, prev_run=CM.INCOMPLETE, expect=dict(value=_O, source="PREVIOUS", origin="b", projection=False, reason="QUALITY_CONFLICT", disagreement=False)),
    "E16": dict(receipt=None, prev=_O, cur=_C, expect=dict(value=_O, source="CONFLICT", origin="p", projection=True, reason="STATE_CONFLICT", disagreement=True)),
    "E17": dict(receipt=None, prev=_O, cur=_O, expect=dict(value=_O, source="PREVIOUS", origin="p", projection=True, reason="EQUAL_SAME_STATE")),
    "E18": dict(receipt=None, prev=_N, prev_attr=AT.NOT_LISTED, cur=_C, prev_run=CM.INCOMPLETE, expect=dict(value=_C, source="CURRENT", origin="c", projection=True, reason="CURRENT_DOMINATES")),
    "E19": dict(receipt=None, prev=_O, cur=_U, expect=dict(value=_O, source="PREVIOUS", origin="p", projection=True, reason="EQUAL_CURRENT_NOT_PROVEN")),
    "E20": dict(receipt=None, prev=_O, cur=_C, prev_target=T2, expect="ValueError"),
    "E21": dict(receipt=None, prev=_U, cur=_C, expect=dict(value=None, source="UNKNOWN", origin=None, projection=False, reason="NO_BASE_AT_EQUAL_RANK")),
    "E22": dict(receipt=None, prev=_N, prev_attr=AT.NOT_LISTED, cur=_C, expect=dict(value=None, source="UNKNOWN", origin=None, projection=False, reason="NO_PROVEN_DOMINANCE")),
    "E23": dict(receipt=_O, prev=_O, cur=_C, cur_technique=TC.DISCOVERY, expect=dict(value=_O, source="PREVIOUS", origin="b", projection=False, reason="INCOMPATIBLE")),
    "E24": dict(receipt=_C, prev=_O, cur=_C, prior_from="b", expect=dict(value=_C, source="PREVIOUS", origin="b", projection=False, reason="EQUAL_SAME_STATE", disagreement=True)),
}


def _raw_disagreement(prev_handle, cur_handle):
    """The oracle's bit: both raw observations adoptable with different states."""
    return (
        prev_handle is not None
        and sc._adoptable(prev_handle)
        and sc._adoptable(cur_handle)
        and prev_handle.observation.state is not cur_handle.observation.state
    )


def _build_enrich(case):
    prev_state = case.get("prev")
    cur_state = case["cur"]
    prev_protocol = PortProtocol(case.get("prev_protocol", "tcp"))
    cur_protocol = PortProtocol(case.get("cur_protocol", "tcp"))

    prev_obs = None
    if prev_state is not None:
        prev_obs = make_obs(
            state=prev_state,
            technique=case.get("prev_technique", TC.TCP_SYN),
            scope=case.get("prev_scope", "443"),
            target=case.get("prev_target", T),
            protocol=prev_protocol,
            run=case.get("prev_run", CM.COMPLETE),
            attr=case.get("prev_attr", AT.ATTRIBUTED),
        )
    cur_obs = make_obs(
        state=cur_state,
        technique=case.get("cur_technique", TC.TCP_SYN),
        scope=case.get("cur_scope", "443"),
        protocol=cur_protocol,
        run=case.get("cur_run", CM.COMPLETE),
        attr=case.get("cur_attr", AT.ATTRIBUTED),
    )

    token = ChainToken()
    cur_handle = ObservationHandle(_CTX, cur_obs)
    prev_handle = None if prev_obs is None else ObservationHandle(_CTX, prev_obs)

    prior = None
    emissions = tuple(h for h in (prev_handle, cur_handle) if h is not None)
    if case["receipt"] is not None:
        assert prev_obs is not None
        if case.get("prior_from") == "b":
            b_obs = make_obs(state=case["receipt"])
            b_handle = ObservationHandle(_CTX, b_obs)
            emissions = (b_handle, prev_handle, cur_handle)
            value_from = b_handle
        else:
            value_from = prev_handle
        prior = PreviousConsolidatedState(
            chain_token=token,
            subject=prev_obs.origin.subject,
            as_of=prev_handle,
            value_from=value_from,
        )

    # The receipt, when there is one, is part of the chain journal.
    receipts = () if prior is None else (prior,)
    pair = ObservationPair(token, prev_handle, cur_handle, False, ChainView(token, emissions, receipts))
    relation = compare(pair, 443)
    return pair, relation, prior, prev_handle, cur_handle, emissions


@pytest.mark.parametrize("case_id", sorted(ENRICH_CASES))
def test_enrich_cases(case_id):
    case = ENRICH_CASES[case_id]
    pair, relation, prior, prev_handle, cur_handle, emissions = _build_enrich(case)

    if case["expect"] == "ValueError":
        with pytest.raises(ValueError):
            enrich(pair, relation, prior)
        return

    result = enrich(pair, relation, prior)
    expected = case["expect"]
    assert isinstance(result, EnrichedState)
    assert result.value is expected["value"]
    assert result.source is EnrichSource[expected["source"]]
    assert result.reason is EnrichReason[expected["reason"]]
    assert result.projection_changed is expected["projection"]
    assert result.observed_disagreement is expected.get(
        "disagreement", _raw_disagreement(prev_handle, cur_handle)
    )

    origin = expected["origin"]
    if origin is None:
        assert result.value_origin is None
        assert result.next_receipt is None
    else:
        expected_handle = {"c": cur_handle, "p": prev_handle}.get(origin)
        if expected_handle is None:
            # "b" is exactly the receipt origin (the previous handle by default).
            expected_handle = prior.value_from
        assert result.value_origin is expected_handle
        assert result.next_receipt is not None
        assert result.next_receipt.chain_token is pair.chain_token
        assert result.next_receipt.as_of is cur_handle
        assert result.next_receipt.value_from is expected_handle

    assert not hasattr(result, "status_effect")
    assert result.pair is pair
    assert result.relation is relation


def test_enrich_case_ids_are_exactly_e01_to_e26():
    # E01..E24 are table rows; E25 (other-pair substitutions) and E26 (receipt
    # mutations) are the dedicated ValueError oracles below.
    assert sorted(ENRICH_CASES) == [f"E{index:02d}" for index in range(1, 25)]
    for name in ("test_e25_relation_of_another_pair", "test_e26_receipt_mutations"):
        assert callable(globals()[name])


# E25 — relation of another pair: every substitution raises ValueError.
def test_e25_relation_of_another_pair():
    case = ENRICH_CASES["E06"]
    pair, relation, prior, prev_handle, cur_handle, _ = _build_enrich(case)

    with pytest.raises(ValueError):
        enrich(pair, BoundRelation(dataclasses.replace(pair), relation.result), prior)

    # permuted handles
    swapped = ObservationPair(
        pair.chain_token,
        cur_handle,
        prev_handle,  # type: ignore[arg-type]
        False,
        ChainView(pair.chain_token, (prev_handle, cur_handle), ()),
    )
    with pytest.raises(ValueError):
        enrich(swapped, BoundRelation(swapped, relation.result), prior)

    # clone of the previous handle (identical fields, new instance): the chain
    # view still holds the original emission, so identity proves the substitution.
    cloned_prev = dataclasses.replace(prev_handle)
    clone_pair = ObservationPair(
        pair.chain_token,
        cloned_prev,
        cur_handle,
        False,
        ChainView(pair.chain_token, (prev_handle, cur_handle), ()),
    )
    with pytest.raises(ValueError):
        enrich(clone_pair, BoundRelation(clone_pair, relation.result), prior)

    # clone of the current handle: not the emission the chain recorded
    clone_cur = dataclasses.replace(cur_handle)
    clone_cur_pair = ObservationPair(
        pair.chain_token,
        prev_handle,
        clone_cur,
        False,
        ChainView(pair.chain_token, (prev_handle, cur_handle), ()),
    )
    with pytest.raises(ValueError):
        enrich(clone_cur_pair, BoundRelation(clone_cur_pair, relation.result), prior)


# E26 — receipt mutations and a receipt with no previous observation.
def test_e26_receipt_mutations():
    pair, relation, prior, prev_handle, cur_handle, _ = _build_enrich(ENRICH_CASES["E10"])

    # another chain, another as_of, or a subject that cannot belong to the receipt
    for mutation in (
        {"chain_token": ChainToken()},
        {"as_of": cur_handle},
        {"subject": PortSubject(target=T, protocol=PortProtocol.TCP, port=8443)},
    ):
        with pytest.raises(ValueError):
            enrich(pair, relation, dataclasses.replace(prior, **mutation))

    # value_from outside the chain
    foreign = ObservationHandle(_CTX, make_obs(state=_C))
    with pytest.raises(ValueError):
        enrich(pair, relation, dataclasses.replace(prior, value_from=foreign))

    # value_from not adoptable (attributed but aggregated origin)
    not_adoptable = ObservationHandle(
        _CTX, make_obs(state=_C, state_origin=StateOrigin.EXTRA_PORTS_AGGREGATE)
    )
    with pytest.raises(ValueError):
        enrich(
            pair,
            relation,
            dataclasses.replace(prior, value_from=not_adoptable),
        )

    # receipt with no previous observation
    first_pair, first_relation, _, _, _, _ = _build_enrich(ENRICH_CASES["E01"])
    with pytest.raises(ValueError):
        enrich(first_pair, first_relation, prior)


def test_e25_diagnostic_pair_is_not_consolidable():
    pair, relation, prior, prev_handle, cur_handle, emissions = _build_enrich(ENRICH_CASES["E06"])
    diagnostic = ObservationPair(pair.chain_token, prev_handle, cur_handle, True, pair.chain_view)
    with pytest.raises(ValueError):
        enrich(diagnostic, BoundRelation(diagnostic, relation.result), prior)


# ---------------------------------------------------------------------------
# A. Falsification of a BoundRelation (counter-review, defect A)
# ---------------------------------------------------------------------------


def test_compare_issues_a_provenance_marker():
    pair, relation, _, _, _, _ = _build_enrich(ENRICH_CASES["E11"])
    issuance = relation._issuance
    assert issuance is not None
    assert issuance.pair is pair
    assert issuance.fingerprint == sc._relation_fingerprint(relation.result)


def test_falsified_bound_relation_never_reaches_consolidation():
    # The Copilot attack: EQUAL pair with previous OPEN and current CLOSED.
    pair, relation, prior, _, _, _ = _build_enrich(ENRICH_CASES["E11"])
    assert relation.result.dominance is DM.EQUAL
    assert relation.result.reason is RC.R_SAME_TECHNIQUE_COMPLETE

    forged = dataclasses.replace(
        relation.result,
        dominance=DM.CURRENT_DOMINATES,
        reason=RC.R_CURRENT_UPGRADE,
        technique_relation=TR.CURRENT_UPGRADE,
        compatibility=CP.COMPARABLE,
    )

    # (1) hand-built relation: no provenance at all
    with pytest.raises(ValueError, match="issued by compare"):
        enrich(pair, BoundRelation(pair, forged), prior)

    # (2) authentic issuance reused with a patched result
    with pytest.raises(ValueError, match="modified after issuance"):
        enrich(pair, dataclasses.replace(relation, result=forged), prior)

    # (3) a relation of another pair (public path, caught before provenance)
    _, other_relation, _, _, _, _ = _build_enrich(ENRICH_CASES["E10"])
    with pytest.raises(ValueError, match="identical to pair"):
        enrich(pair, other_relation, prior)

    # (4) a forged issuance cannot even be constructed through the private type
    with pytest.raises((TypeError, ValueError)):
        sc._Issuance(pair, sc._relation_fingerprint(forged))

    # (5) defense in depth: an issuance explicitly bound to another pair is
    # refused, even with the module's private seal.
    foreign_issuance = sc._Issuance(
        dataclasses.replace(pair),
        sc._relation_fingerprint(relation.result),
        sc._ISSUANCE_SEAL,
    )
    with pytest.raises(ValueError, match="another pair"):
        enrich(pair, BoundRelation(pair, relation.result, foreign_issuance), prior)

    # (6) the authentic path is unchanged: OPEN is kept, CLOSED is never adopted
    assert compare(pair, 443).result == relation.result
    kept = enrich(pair, relation, prior)
    assert kept.value is OPS.OPEN
    assert kept.reason is EnrichReason.STATE_CONFLICT
    assert kept.next_receipt.value_from is pair.previous


# ---------------------------------------------------------------------------
# B. Chain journal integrity (counter-review, defect B)
# ---------------------------------------------------------------------------


def _resubscribe(pair, *, emissions=None, receipts=None):
    return ObservationPair(
        pair.chain_token,
        pair.previous,
        pair.current,
        pair.diagnostic,
        ChainView(
            pair.chain_token,
            pair.chain_view.emissions if emissions is None else emissions,
            pair.chain_view.receipts if receipts is None else receipts,
        ),
    )


def test_receipt_must_belong_to_the_chain_journal():
    pair, relation, prior, prev_handle, cur_handle, emissions = _build_enrich(ENRICH_CASES["E10"])
    assert pair.chain_view.receipts == (prior,)

    # empty journal: an isolated receipt proves nothing about the chain
    empty = _resubscribe(pair, receipts=())
    with pytest.raises(ValueError, match="chain journal"):
        enrich(empty, compare(empty, 443), prior)

    # journal of another receipt of the same chain
    foreign_receipt = PreviousConsolidatedState(
        chain_token=pair.chain_token,
        subject=prior.subject,
        as_of=prev_handle,
        value_from=prev_handle,
    )
    foreign = _resubscribe(pair, receipts=(foreign_receipt,))
    with pytest.raises(ValueError, match="chain journal"):
        enrich(foreign, compare(foreign, 443), prior)

    # cloned receipt (identical fields, distinct object)
    with pytest.raises(ValueError, match="chain journal"):
        enrich(pair, relation, dataclasses.replace(prior))

    # cloned projection carried by the receipt
    with pytest.raises(ValueError, match="chain journal"):
        enrich(
            pair,
            relation,
            dataclasses.replace(prior, value_from=dataclasses.replace(prior.value_from)),
        )

    # a superseded receipt is not the journal tip
    superseded = PreviousConsolidatedState(
        chain_token=pair.chain_token,
        subject=prior.subject,
        as_of=prev_handle,
        value_from=prev_handle,
    )
    stale = _resubscribe(pair, receipts=(prior, superseded))
    with pytest.raises(ValueError, match="latest receipt"):
        enrich(stale, compare(stale, 443), prior)

    # the authentic journal is accepted
    assert enrich(pair, relation, prior).value is OPS.CLOSED
    assert emissions == pair.chain_view.emissions


def test_cloned_previous_emission_is_refused_even_with_a_valid_receipt():
    pair, _, prior, prev_handle, cur_handle, _ = _build_enrich(ENRICH_CASES["E10"])
    cloned_prev = dataclasses.replace(prev_handle)
    cloned = ObservationPair(
        pair.chain_token,
        cloned_prev,
        cur_handle,
        False,
        ChainView(pair.chain_token, (prev_handle, cur_handle), (prior,)),
    )
    with pytest.raises(ValueError, match="belong to the chain"):
        enrich(cloned, compare(cloned, 443), prior)


# ---------------------------------------------------------------------------
# C. VERIFY — integration oracles V01..V27
# ---------------------------------------------------------------------------


class Rig:
    def __init__(
        self,
        *,
        session: str = "session-1",
        finding: str = "finding-1",
        target: str = T,
        port: int | None = 443,
        protocol: PortProtocol | None = PortProtocol.TCP,
        ptech: TC = TC.TCP_CONNECT,
        ctech: TC = TC.TCP_SYN,
        pstate: OPS = OPS.OPEN,
        cstate: OPS = OPS.CLOSED,
        prun: CM = CM.COMPLETE,
        crun: CM = CM.COMPLETE,
        pattr: AT = AT.ATTRIBUTED,
        cattr: AT = AT.ATTRIBUTED,
        pscope: str | None = "443",
        cscope: str | None = "443",
        preq: str | None = "443",
        creq: str | None = "443",
        pcompl: CM = CM.COMPLETE,
        ccompl: CM = CM.COMPLETE,
        pstate_origin: StateOrigin | None = None,
        cstate_origin: StateOrigin | None = None,
    ):
        self.chain = ChainToken()
        self.prev_ctx = make_context(
            context_id="ctx-prev",
            technique=ptech,
            protocol=protocol,
            requested=preq,
            effective=pscope,
            completeness=pcompl,
            session_id=session,
        )
        self.cur_ctx = make_context(
            context_id="ctx-cur",
            technique=ctech,
            protocol=protocol,
            requested=creq,
            effective=cscope,
            completeness=ccompl,
            session_id=session,
        )
        self.prev_obs = make_obs(
            state=pstate,
            technique=ptech,
            scope=pscope,
            target=target,
            port=port if port is not None else 443,
            protocol=protocol or PortProtocol.TCP,
            attr=pattr,
            run=prun,
            context=self.prev_ctx,
            state_origin=pstate_origin,
        )
        self.cur_obs = make_obs(
            state=cstate,
            technique=ctech,
            scope=cscope,
            target=target,
            port=port if port is not None else 443,
            protocol=protocol or PortProtocol.TCP,
            attr=cattr,
            run=crun,
            context=self.cur_ctx,
            state_origin=cstate_origin,
        )
        self.prev_handle = ObservationHandle(self.prev_ctx, self.prev_obs)
        self.cur_handle = ObservationHandle(self.cur_ctx, self.cur_obs)
        self.key = (session, finding, target, protocol, port)
        self.hist_receipt = HistoryReceipt()
        self.cur_receipt = CurrentReceipt()
        self.active = ControlRequest(self.key, self.chain, 2, self.hist_receipt)
        self.cur_entry = CurrentControlEntry(
            self.active, self.key, self.cur_ctx, self.cur_handle, self.cur_obs, self.cur_receipt
        )
        self.hist_entry = HistoryEntry(
            self.hist_receipt,
            self.key,
            self.prev_obs.origin.subject,
            self.prev_ctx,
            self.prev_handle,
            self.prev_obs,
            self.chain,
            1,
        )
        self.pair = ObservationPair(
            self.chain,
            self.prev_handle,
            self.cur_handle,
            False,
            ChainView(self.chain, (self.prev_handle, self.cur_handle), ()),
        )
        self.snapshot = ProducerSnapshot(
            self.active,
            {self.cur_receipt: self.cur_entry},
            {self.hist_receipt: self.hist_entry},
            self.pair,
        )

    def off(self):
        return assess_verify_closure(
            expected=self.active,
            current=self.cur_entry,
            previous=self.hist_entry,
            trusted=self.snapshot,
        )

    def with_entries(self, *, active=None, current=None, history=None, pair=None):
        active = self.active if active is None else active
        current = self.cur_entry if current is None else current
        pair = self.pair if pair is None else pair
        if history is None:
            history = {self.hist_receipt: self.hist_entry}
        return ProducerSnapshot(active, {current.receipt: current}, history, pair)


def _assert_case(result, evidence, eligibility, blockers):
    assert isinstance(result, VerifyAssessment)
    assert result.evidence_assessment is evidence, result
    assert result.status_eligibility is eligibility, result
    assert result.blockers == frozenset(blockers), (result.blockers, blockers)
    assert result.status_effect is StatusEffect.NONE
    assert len(result.checks) == 12


def _no_history(rig: Rig):
    active = dataclasses.replace(rig.active, initial=None)
    current = dataclasses.replace(rig.cur_entry, request=active)
    snapshot = ProducerSnapshot(active, {current.receipt: current}, {}, rig.pair)
    return active, current, snapshot


def _with_history_receipt(rig: Rig, receipt: HistoryReceipt):
    hist = dataclasses.replace(rig.hist_entry, receipt=receipt)
    active = dataclasses.replace(rig.active, initial=receipt)
    current = dataclasses.replace(rig.cur_entry, request=active)
    snapshot = ProducerSnapshot(active, {current.receipt: current}, {}, rig.pair)
    return active, current, hist, snapshot


def v01():
    rig = Rig()
    return rig.off(), EvidenceAssessment.PROVEN, StatusEligibility.OWNER_DECISION_REQUIRED, {"D07", "C28"}


def v02():
    rig = Rig(pscope="80", preq="1-1024")
    return rig.off(), EvidenceAssessment.PROVEN, StatusEligibility.NOT_ELIGIBLE, {
        "D07",
        "REL:R_SCOPE_DISJOINT",
    }


def v03():
    rig = Rig()
    active, current, hist, snapshot = _with_history_receipt(rig, HistoryReceipt())
    result = assess_verify_closure(
        expected=active, current=current, previous=hist, trusted=snapshot
    )
    return result, EvidenceAssessment.PROVEN, StatusEligibility.NOT_ELIGIBLE, {"HIST:issuer"}


def v04():
    rig = Rig(ptech=TC.TCP_SYN, ctech=TC.TCP_CONNECT)
    return rig.off(), EvidenceAssessment.PROVEN, StatusEligibility.NOT_ELIGIBLE, {"DOWN"}


def v05():
    rig = Rig(
        ptech=TC.TCP_SYN,
        ctech=TC.TCP_CONNECT,
        prun=CM.INCOMPLETE,
        pcompl=CM.INCOMPLETE,
        pstate=OPS.CLOSED,
    )
    return rig.off(), EvidenceAssessment.PROVEN, StatusEligibility.NOT_ELIGIBLE, {
        "DOWN",
        "QUALITY_C27",
        "REL:R_COMPLETENESS_CONFLICT",
    }


def v06():
    rig = Rig(ptech=TC.TCP_SYN, prun=CM.INCOMPLETE, pcompl=CM.INCOMPLETE)
    return rig.off(), EvidenceAssessment.PROVEN, StatusEligibility.NOT_ELIGIBLE, {
        "QUALITY_C27",
        "REL:R_COMPLETENESS_CONFLICT",
    }


def v07():
    rig = Rig(ptech=TC.TCP_SYN, pattr=AT.NOT_LISTED, pstate=OPS.NOT_OBSERVED)
    return rig.off(), EvidenceAssessment.PROVEN, StatusEligibility.NOT_ELIGIBLE, {
        "LOCAL",
        "REL:R_PORT_NOT_ATTRIBUTED",
    }


def v08():
    rig = Rig(ptech=TC.UNKNOWN, prun=CM.INCOMPLETE, pcompl=CM.INCOMPLETE, pstate=OPS.OPEN)
    return rig.off(), EvidenceAssessment.PROVEN, StatusEligibility.NOT_ELIGIBLE, {
        "REL:R_TECHNIQUE_UNKNOWN"
    }


def v09():
    rig = Rig()
    active, current, snapshot = _no_history(rig)
    result = assess_verify_closure(
        expected=active, current=current, previous=None, trusted=snapshot
    )
    return result, EvidenceAssessment.PROVEN, StatusEligibility.OWNER_DECISION_REQUIRED, {"C26"}


def v10():
    rig = Rig()
    other = ("other-session", "finding-1", T, PortProtocol.TCP, 443)
    hist = dataclasses.replace(rig.hist_entry, key=other)
    snapshot = rig.with_entries(history={rig.hist_receipt: hist})
    result = assess_verify_closure(
        expected=rig.active, current=rig.cur_entry, previous=hist, trusted=snapshot
    )
    return result, EvidenceAssessment.PROVEN, StatusEligibility.NOT_ELIGIBLE, {"HIST:session"}


def v11():
    rig = Rig()
    key = ("session-1", "other-finding", T, PortProtocol.TCP, 443)
    presented = dataclasses.replace(rig.cur_entry, key=key)
    result = assess_verify_closure(
        expected=rig.active, current=presented, previous=rig.hist_entry, trusted=rig.snapshot
    )
    return result, EvidenceAssessment.NOT_PROVEN, StatusEligibility.NOT_ELIGIBLE, {"CUR:Finding"}


def v12():
    rig = Rig()
    key = ("other-session", "finding-1", T, PortProtocol.TCP, 443)
    presented = dataclasses.replace(rig.cur_entry, key=key)
    result = assess_verify_closure(
        expected=rig.active, current=presented, previous=rig.hist_entry, trusted=rig.snapshot
    )
    return result, EvidenceAssessment.NOT_PROVEN, StatusEligibility.NOT_ELIGIBLE, {"CUR:session"}


def v13():
    rig = Rig()
    presented = dataclasses.replace(
        rig.cur_entry, context=dataclasses.replace(rig.cur_ctx)
    )
    result = assess_verify_closure(
        expected=rig.active, current=presented, previous=rig.hist_entry, trusted=rig.snapshot
    )
    return result, EvidenceAssessment.NOT_PROVEN, StatusEligibility.NOT_ELIGIBLE, {"CUR:context"}


def v14():
    rig = Rig()
    presented = dataclasses.replace(
        rig.cur_entry, observation=dataclasses.replace(rig.cur_obs)
    )
    result = assess_verify_closure(
        expected=rig.active, current=presented, previous=rig.hist_entry, trusted=rig.snapshot
    )
    return result, EvidenceAssessment.NOT_PROVEN, StatusEligibility.NOT_ELIGIBLE, {"CUR:observation"}


def v15():
    rig = Rig()
    other_request = dataclasses.replace(rig.active)
    presented = dataclasses.replace(rig.cur_entry, request=other_request)
    result = assess_verify_closure(
        expected=rig.active, current=presented, previous=rig.hist_entry, trusted=rig.snapshot
    )
    return result, EvidenceAssessment.NOT_PROVEN, StatusEligibility.NOT_ELIGIBLE, {"CUR:request"}


def v16():
    rig = Rig()
    presented = dataclasses.replace(rig.cur_entry, handle=dataclasses.replace(rig.cur_handle))
    result = assess_verify_closure(
        expected=rig.active, current=presented, previous=rig.hist_entry, trusted=rig.snapshot
    )
    return result, EvidenceAssessment.NOT_PROVEN, StatusEligibility.NOT_ELIGIBLE, {"CUR:ref"}


def v17():
    rig = Rig()
    active, current, _ = _no_history(rig)
    presented = dataclasses.replace(current, receipt=dataclasses.replace(current.receipt))
    snapshot = ProducerSnapshot(active, {current.receipt: current}, {}, rig.pair)
    result = assess_verify_closure(
        expected=active, current=presented, previous=None, trusted=snapshot
    )
    return result, EvidenceAssessment.NOT_PROVEN, StatusEligibility.NOT_ELIGIBLE, {"CUR:issuer"}


def v18():
    rig = Rig(ptech=TC.TCP_SYN, pscope="1-1030", preq="1-1030", cscope="443", creq="443")
    return rig.off(), EvidenceAssessment.PROVEN, StatusEligibility.ELIGIBLE, set()


def v19():
    rig = Rig(ptech=TC.TCP_SYN, pscope=None, preq="1-1024")
    return rig.off(), EvidenceAssessment.PROVEN, StatusEligibility.NOT_ELIGIBLE, {
        "REL:R_SCOPE_UNKNOWN"
    }


def v20():
    rig = Rig(ptech=TC.TCP_SYN, pstate=OPS.UNAVAILABLE)
    return rig.off(), EvidenceAssessment.PROVEN, StatusEligibility.NOT_ELIGIBLE, {"LOCAL"}


def v21():
    rig = Rig(cstate=OPS.OPEN)
    active, current, snapshot = _no_history(rig)
    result = assess_verify_closure(
        expected=active, current=current, previous=None, trusted=snapshot
    )
    return result, EvidenceAssessment.NOT_PROVEN, StatusEligibility.NOT_ELIGIBLE, {
        "STATE_NOT_CLOSED"
    }


def v22():
    rig = Rig()

    # (a) previous of another Finding
    other = ("session-1", "other-finding", T, PortProtocol.TCP, 443)
    hist = dataclasses.replace(rig.hist_entry, key=other)
    snapshot = rig.with_entries(history={rig.hist_receipt: hist})
    a = assess_verify_closure(
        expected=rig.active, current=rig.cur_entry, previous=hist, trusted=snapshot
    )
    _assert_case(a, EvidenceAssessment.PROVEN, StatusEligibility.NOT_ELIGIBLE, {"HIST:Finding"})

    # (b) another observation
    hist_b = dataclasses.replace(rig.hist_entry, observation=dataclasses.replace(rig.prev_obs))
    snapshot_b = rig.with_entries(history={rig.hist_receipt: hist_b})
    b = assess_verify_closure(
        expected=rig.active, current=rig.cur_entry, previous=hist_b, trusted=snapshot_b
    )
    _assert_case(b, EvidenceAssessment.PROVEN, StatusEligibility.NOT_ELIGIBLE, {"HIST:observation"})

    # (c) posterior position
    hist_c = dataclasses.replace(rig.hist_entry, position=5)
    snapshot_c = rig.with_entries(history={rig.hist_receipt: hist_c})
    c = assess_verify_closure(
        expected=rig.active, current=rig.cur_entry, previous=hist_c, trusted=snapshot_c
    )
    _assert_case(c, EvidenceAssessment.PROVEN, StatusEligibility.NOT_ELIGIBLE, {"HIST:order"})
    return None


def v23():
    rig = Rig(cstate=OPS.OPEN)
    hist = dataclasses.replace(rig.hist_entry, context=dataclasses.replace(rig.prev_ctx))
    snapshot = rig.with_entries(history={rig.hist_receipt: hist})
    result = assess_verify_closure(
        expected=rig.active, current=rig.cur_entry, previous=hist, trusted=snapshot
    )
    return result, EvidenceAssessment.NOT_PROVEN, StatusEligibility.NOT_ELIGIBLE, {
        "STATE_NOT_CLOSED",
        "HIST:context",
    }


def v24():
    rig = Rig(
        ptech=TC.TCP_SYN,
        pattr=AT.NOT_LISTED,
        pstate=OPS.NOT_OBSERVED,
        pscope="400-442",
        preq="1-1024",
        cscope="440-450",
        creq="440-450",
    )
    return rig.off(), EvidenceAssessment.PROVEN, StatusEligibility.NOT_ELIGIBLE, {
        "LOCAL",
        "REL:R_PORT_OUT_OF_SCOPE",
    }


def v25():
    rig = Rig(ptech=TC.TCP_SYN, pscope="443", preq="443", cscope="443-444", creq="443-444")
    return rig.off(), EvidenceAssessment.PROVEN, StatusEligibility.NOT_ELIGIBLE, {
        "REQUEST_SCOPE_EXCEEDS_INITIAL"
    }


def v26():
    rig = Rig(ptech=TC.TCP_SYN, preq=None, pscope="443", creq="443", cscope="443")
    return rig.off(), EvidenceAssessment.PROVEN, StatusEligibility.NOT_ELIGIBLE, {
        "REQUEST_SCOPE_UNKNOWN"
    }


def v27():
    rig = Rig(
        ptech=TC.TCP_SYN,
        ctech=TC.TCP_CONNECT,
        prun=CM.INCOMPLETE,
        pcompl=CM.INCOMPLETE,
        pstate=OPS.CLOSED,
        preq="443",
        pscope="443",
        creq="443-444",
        cscope="443-444",
    )
    return rig.off(), EvidenceAssessment.PROVEN, StatusEligibility.NOT_ELIGIBLE, {
        "DOWN",
        "QUALITY_C27",
        "REL:R_COMPLETENESS_CONFLICT",
        "REQUEST_SCOPE_EXCEEDS_INITIAL",
    }


VERIFY_CASES = {
    "V01": v01, "V02": v02, "V03": v03, "V04": v04, "V05": v05, "V06": v06,
    "V07": v07, "V08": v08, "V09": v09, "V10": v10, "V11": v11, "V12": v12,
    "V13": v13, "V14": v14, "V15": v15, "V16": v16, "V17": v17, "V18": v18,
    "V19": v19, "V20": v20, "V21": v21, "V22": v22, "V23": v23, "V24": v24,
    "V25": v25, "V26": v26, "V27": v27,
}


@pytest.mark.parametrize("case_id", sorted(VERIFY_CASES))
def test_verify_cases(case_id):
    outcome = VERIFY_CASES[case_id]()
    if outcome is None:
        return
    _assert_case(*outcome)


def test_verify_case_ids_are_exactly_v01_to_v27():
    assert sorted(VERIFY_CASES) == [f"V{i:02d}" for i in range(1, 28)]


# -- the twelve ternary checks, one isolated mutation each -------------------

def _check(rig: Rig, key=None, current=None, previous="default", trusted=None):
    key = rig.key if key is None else key
    if current is None:
        active = dataclasses.replace(rig.active, key=key)
        current = CurrentControlEntry(
            active, key, rig.cur_ctx, rig.cur_handle, rig.cur_obs, rig.cur_receipt
        )
        hist = dataclasses.replace(rig.hist_entry, key=key)
        trusted = ProducerSnapshot(
            active, {current.receipt: current}, {rig.hist_receipt: hist}, rig.pair
        )
    if previous == "default":
        previous = dataclasses.replace(rig.hist_entry, key=key)
    return assess_verify_closure(
        expected=dataclasses.replace(rig.active, key=key),
        current=current,
        previous=previous,
        trusted=trusted,
    )


def _nominal_checks():
    result = Rig().off()
    assert result.checks == (MV.TRUE,) * 12
    assert result.first_failure is None
    assert result.evidence_assessment is EvidenceAssessment.PROVEN
    return result


def test_nominal_vector_is_twelve_true():
    _nominal_checks()


def test_check_1_not_port_scoped_finding_key_without_port():
    rig = Rig(port=None)
    result = _check(rig, key=("session-1", "finding-1", T, PortProtocol.TCP, None))
    assert result.checks[0] is MV.FALSE
    assert result.first_failure == 1
    assert result.checks[6] is not MV.TRUE
    assert result.checks[7] is not MV.TRUE


def test_check_2_context_not_audit_session_cycle_context():
    rig = Rig()
    cycle = SentinelCycleContext(
        context_id="ctx-cycle",
        started_at=_dt(),
        finished_at=_dt(),
        module="monitor",
        protocol=PortProtocol.TCP,
        requested_scope="443",
        effective_scope="443",
        technique_requested=TC.TCP_SYN,
        technique_effective=TC.TCP_SYN,
        options={},
        completeness=CM.COMPLETE,
        degradation_reasons=(),
        tool_version=None,
        network_id="net-1",
        cycle_id="cycle-1",
    )
    obs = make_obs(state=OPS.CLOSED, context=cycle, scope="443")
    handle = ObservationHandle(cycle, obs)
    current = CurrentControlEntry(
        rig.active, rig.key, cycle, handle, obs, rig.cur_receipt
    )
    pair = ObservationPair(
        rig.chain, rig.prev_handle, handle, False,
        ChainView(rig.chain, (rig.prev_handle, handle), ()),
    )
    snapshot = ProducerSnapshot(
        rig.active, {rig.cur_receipt: current}, {rig.hist_receipt: rig.hist_entry}, pair
    )
    result = assess_verify_closure(
        expected=rig.active, current=current, previous=rig.hist_entry, trusted=snapshot
    )
    assert result.checks[1] is MV.FALSE
    assert result.checks[2] is MV.UNKNOWN
    assert result.checks[0] is MV.TRUE


def test_check_3_session_mismatch():
    rig = Rig()
    result = _check(rig, key=("other-session", "finding-1", T, PortProtocol.TCP, 443))
    assert result.checks[2] is MV.FALSE


def test_check_4_origin_context_mismatch():
    rig = Rig()
    other_ctx = make_context(context_id="ctx-other")
    obs = make_obs(state=OPS.CLOSED, context=rig.cur_ctx)  # origin context_id = ctx-cur
    handle = ObservationHandle(other_ctx, obs)
    current = CurrentControlEntry(rig.active, rig.key, other_ctx, handle, obs, rig.cur_receipt)
    pair = ObservationPair(
        rig.chain, rig.prev_handle, handle, False,
        ChainView(rig.chain, (rig.prev_handle, handle), ()),
    )
    snapshot = ProducerSnapshot(
        rig.active, {rig.cur_receipt: current}, {rig.hist_receipt: rig.hist_entry}, pair
    )
    result = assess_verify_closure(
        expected=rig.active, current=current, previous=rig.hist_entry, trusted=snapshot
    )
    assert result.checks[3] is MV.FALSE


def test_check_5_target_mismatch():
    rig = Rig()
    result = _check(rig, key=("session-1", "finding-1", T2, PortProtocol.TCP, 443))
    assert result.checks[4] is MV.FALSE


def test_check_6_protocol_mismatch_udp_subject():
    rig = Rig()
    obs = make_obs(state=OPS.CLOSED, protocol=PortProtocol.UDP, technique=TC.TCP_SYN)
    handle = ObservationHandle(rig.cur_ctx, obs)
    current = CurrentControlEntry(rig.active, rig.key, rig.cur_ctx, handle, obs, rig.cur_receipt)
    pair = ObservationPair(
        rig.chain, rig.prev_handle, handle, False,
        ChainView(rig.chain, (rig.prev_handle, handle), ()),
    )
    snapshot = ProducerSnapshot(
        rig.active, {rig.cur_receipt: current}, {rig.hist_receipt: rig.hist_entry}, pair
    )
    result = assess_verify_closure(
        expected=rig.active, current=current, previous=rig.hist_entry, trusted=snapshot
    )
    assert result.checks[5] is MV.FALSE


def test_check_7_port_mismatch():
    rig = Rig()
    result = _check(rig, key=("session-1", "finding-1", T, PortProtocol.TCP, 8443))
    assert result.checks[6] is MV.FALSE


def test_check_8_port_out_of_scope():
    rig = Rig()
    narrowed = make_context(context_id="ctx-cur", requested="1-1024", effective="80")
    obs = make_obs(state=OPS.CLOSED, context=narrowed, scope="80")
    handle = ObservationHandle(narrowed, obs)
    current = CurrentControlEntry(rig.active, rig.key, narrowed, handle, obs, rig.cur_receipt)
    pair = ObservationPair(
        rig.chain, rig.prev_handle, handle, False,
        ChainView(rig.chain, (rig.prev_handle, handle), ()),
    )
    snapshot = ProducerSnapshot(
        rig.active, {rig.cur_receipt: current}, {rig.hist_receipt: rig.hist_entry}, pair
    )
    result = assess_verify_closure(
        expected=rig.active, current=current, previous=rig.hist_entry, trusted=snapshot
    )
    assert result.checks[7] is MV.FALSE


def test_check_8_unknown_scope_is_unknown_not_false():
    rig = Rig(pscope=None, preq=None, cscope=None, creq=None)
    result = rig.off()
    assert result.checks[7] is MV.UNKNOWN


def test_check_9_port_not_attributed():
    rig = Rig(cattr=AT.NOT_LISTED, cstate=OPS.NOT_OBSERVED)
    result = rig.off()
    assert result.checks[8] is MV.FALSE


def test_check_10_state_not_explicit():
    rig = Rig(cstate_origin=StateOrigin.EXTRA_PORTS_AGGREGATE)
    result = rig.off()
    assert result.checks[9] is MV.FALSE


def test_check_11_state_not_closed():
    rig = Rig(cstate=OPS.OPEN)
    result = rig.off()
    assert result.checks[10] is MV.FALSE


def test_check_11_unavailable_state_is_unknown_not_false():
    rig = Rig(cstate=OPS.UNAVAILABLE)
    result = rig.off()
    assert result.checks[10] is MV.UNKNOWN


def test_check_12_run_not_complete():
    rig = Rig(crun=CM.INCOMPLETE, ccompl=CM.INCOMPLETE)
    result = rig.off()
    assert result.checks[11] is MV.FALSE


def test_every_failed_check_appears_as_a_blocker():
    rig = Rig(cstate=OPS.OPEN)
    result = rig.off()
    assert ClosureCheck.STATE_NOT_CLOSED.value in result.blockers
    assert result.first_failure == 11


# ---------------------------------------------------------------------------
# C. Cloned VERIFY entries (counter-review, defect C)
# ---------------------------------------------------------------------------


def test_cloned_current_entry_is_never_proven():
    rig = Rig()
    clone = dataclasses.replace(rig.cur_entry)
    assert clone is not rig.cur_entry
    result = assess_verify_closure(
        expected=rig.active, current=clone, previous=rig.hist_entry, trusted=rig.snapshot
    )
    assert "CUR:entry" in result.provenance_reasons
    assert "CUR:entry" in result.blockers
    assert result.evidence_assessment is EvidenceAssessment.NOT_PROVEN
    assert result.status_eligibility is StatusEligibility.NOT_ELIGIBLE
    assert result.status_effect is StatusEffect.NONE
    # the clone is detected by identity, not by field equality
    assert clone.key == rig.cur_entry.key
    assert clone.receipt is rig.cur_receipt


def test_cloned_history_entry_blocks_eligibility():
    rig = Rig(ptech=TC.TCP_SYN)  # the otherwise eligible V18 shape
    assert rig.off().status_eligibility is StatusEligibility.ELIGIBLE
    clone = dataclasses.replace(rig.hist_entry)
    assert clone is not rig.hist_entry
    result = assess_verify_closure(
        expected=rig.active, current=rig.cur_entry, previous=clone, trusted=rig.snapshot
    )
    assert "HIST:entry" in result.provenance_reasons
    assert "HIST:entry" in result.blockers
    assert result.status_eligibility is StatusEligibility.NOT_ELIGIBLE
    assert result.status_effect is StatusEffect.NONE


def test_snapshot_registries_are_keyed_by_their_entries_receipts():
    rig = Rig()
    with pytest.raises(ValueError, match="entry receipt"):
        ProducerSnapshot(
            rig.active,
            {dataclasses.replace(rig.cur_receipt): rig.cur_entry},
            {rig.hist_receipt: rig.hist_entry},
            rig.pair,
        )
    with pytest.raises(ValueError, match="entry receipt"):
        ProducerSnapshot(
            rig.active,
            {rig.cur_receipt: rig.cur_entry},
            {dataclasses.replace(rig.hist_receipt): rig.hist_entry},
            rig.pair,
        )


# ---------------------------------------------------------------------------
# D. UNKNOWN checks in the blockers (counter-review, defect D)
# ---------------------------------------------------------------------------


def test_unknown_check_keeps_its_blocker_and_exposes_its_rank():
    rig = Rig(cstate=OPS.UNAVAILABLE)
    result = rig.off()
    assert result.checks[10] is MV.UNKNOWN
    assert result.first_failure == 11
    assert ClosureCheck.STATE_NOT_CLOSED.value in result.blockers
    assert "CHECK_UNKNOWN:11" in result.blockers
    assert result.evidence_assessment is EvidenceAssessment.NOT_PROVEN
    assert result.status_eligibility is StatusEligibility.NOT_ELIGIBLE
    assert result.status_effect is StatusEffect.NONE
    assert result.checks.count(MV.UNKNOWN) == 1


def test_each_unknown_check_contributes_its_ranked_marker():
    rig = Rig(port=None)
    result = _check(rig, key=("session-1", "finding-1", T, PortProtocol.TCP, None))
    assert result.checks[6] is MV.UNKNOWN and result.checks[7] is MV.UNKNOWN
    assert result.checks[0] is MV.FALSE
    ranked = sorted(
        int(marker.split(":")[1])
        for marker in result.blockers
        if marker.startswith("CHECK_UNKNOWN:")
    )
    assert ranked == [7, 8]
    assert ClosureCheck.PORT_MISMATCH.value in result.blockers
    assert ClosureCheck.PORT_OUT_OF_SCOPE.value in result.blockers
    assert result.first_failure == 1
    assert result.evidence_assessment is EvidenceAssessment.NOT_PROVEN


# ---------------------------------------------------------------------------
# E. HIST:completeness oracle (counter-review, defect E)
# ---------------------------------------------------------------------------


def test_hist_completeness_is_evaluated_independently():
    rig = Rig(ptech=TC.TCP_SYN)
    authentic = rig.hist_entry
    assert authentic.context.completeness is CM.COMPLETE
    assert rig.snapshot.history[rig.hist_receipt] is authentic

    # same completeness, distinct context object: HIST:context only (V23 shape)
    same = dataclasses.replace(authentic, context=dataclasses.replace(authentic.context))
    assert same.context.completeness is CM.COMPLETE
    baseline = assess_verify_closure(
        expected=rig.active, current=rig.cur_entry, previous=same, trusted=rig.snapshot
    )
    assert "HIST:context" in baseline.blockers
    assert "HIST:completeness" not in baseline.provenance_reasons
    assert "HIST:completeness" not in baseline.blockers

    # recorded COMPLETE, presented INCOMPLETE
    presented = dataclasses.replace(
        authentic,
        context=dataclasses.replace(authentic.context, completeness=CM.INCOMPLETE),
    )
    assert presented.context.completeness is CM.INCOMPLETE
    result = assess_verify_closure(
        expected=rig.active, current=rig.cur_entry, previous=presented, trusted=rig.snapshot
    )
    assert "HIST:completeness" in result.provenance_reasons
    assert "HIST:completeness" in result.blockers
    assert "HIST:context" in result.blockers  # the context object also differs
    assert result.evidence_assessment is EvidenceAssessment.PROVEN
    assert result.status_eligibility is StatusEligibility.NOT_ELIGIBLE
    assert result.status_effect is StatusEffect.NONE
    # the authentic record is untouched
    assert rig.snapshot.history[rig.hist_receipt].context.completeness is CM.COMPLETE


# ---------------------------------------------------------------------------
# Invariants
# ---------------------------------------------------------------------------


def test_every_return_keeps_status_effect_none():
    # comparison + consolidation
    for case_id in sorted(ENRICH_CASES):
        case = ENRICH_CASES[case_id]
        pair, relation, prior, _, _, _ = _build_enrich(case)
        if case["expect"] == "ValueError":
            continue
        result = enrich(pair, relation, prior)
        assert not hasattr(result, "status_effect") or result.status_effect is StatusEffect.NONE
    # VERIFY
    for case_id in sorted(VERIFY_CASES):
        outcome = VERIFY_CASES[case_id]()
        if outcome is None:
            continue
        _assert_case(*outcome)


def test_compare_is_invariant_to_state_and_tool_version():
    prev_obs = _obs_from(_spec(state=OPS.OPEN), 443)
    cur_obs = _obs_from(_spec(state=OPS.CLOSED), 443)
    base_pair, _, _ = make_pair(prev_obs, cur_obs)
    baseline = _dimensions(compare(base_pair, 443))

    # replacing state by a sentinel changes no comparison dimension
    for prev_state in OPS:
        for cur_state in OPS:
            pair, _, _ = make_pair(
                _obs_from(_spec(state=prev_state), 443),
                _obs_from(_spec(state=cur_state), 443),
            )
            assert _dimensions(compare(pair, 443)) == baseline

    # neither does the producing context's tool version
    ctx_v2 = dataclasses.replace(_CTX, tool_version="0.0.1")
    token_v2 = ChainToken()
    pair_v2 = ObservationPair(
        token_v2,
        ObservationHandle(ctx_v2, prev_obs),
        ObservationHandle(ctx_v2, cur_obs),
        False,
        ChainView(token_v2, (), ()),
    )
    assert _dimensions(compare(pair_v2, 443)) == baseline


def test_compare_does_not_mutate_its_inputs():
    prev_obs = _obs_from(_spec(state=OPS.OPEN), 443)
    cur_obs = _obs_from(_spec(state=OPS.CLOSED), 443)
    pair, prev_handle, cur_handle = make_pair(prev_obs, cur_obs)
    before = (
        tuple(prev_obs.origin.__dataclass_fields__),
        prev_obs.state,
        cur_obs.state,
        pair.chain_token,
        pair.previous,
        pair.current,
        pair.chain_view.emissions,
    )
    compare_pair = pair
    compare(compare_pair, 443)
    after = (
        tuple(prev_obs.origin.__dataclass_fields__),
        prev_obs.state,
        cur_obs.state,
        pair.chain_token,
        pair.previous,
        pair.current,
        pair.chain_view.emissions,
    )
    assert before == after
    assert pair.previous is prev_handle and pair.current is cur_handle


def test_enrich_does_not_call_compare(monkeypatch):
    case = ENRICH_CASES["E06"]
    pair, relation, prior, _, _, _ = _build_enrich(case)

    def _forbidden(*args, **kwargs):
        raise AssertionError("enrich must not call compare")

    monkeypatch.setattr(sc, "compare", _forbidden)
    result = enrich(pair, relation, prior)
    assert result.reason is EnrichReason.CURRENT_DOMINATES


def test_enrich_does_not_mutate_its_inputs():
    case = ENRICH_CASES["E11"]
    pair, relation, prior, _, _, _ = _build_enrich(case)
    snapshot = (pair.previous, pair.current, pair.chain_view.emissions, relation.result, prior.value_from)
    enrich(pair, relation, prior)
    assert snapshot == (pair.previous, pair.current, pair.chain_view.emissions, relation.result, prior.value_from)


def test_identity_is_object_identity_not_field_equality():
    obs = make_obs(state=OPS.CLOSED)
    a = ObservationHandle(_CTX, obs)
    b = ObservationHandle(_CTX, obs)
    assert a is not b
    assert a != b
    assert hash(a) != hash(b) or a is not b
    assert dataclasses.replace(a) is not a


def test_handles_refuse_host_observations():
    from core.scan_context import HostObservation, HostState, HostSubject

    host = HostObservation(
        origin=ObservationOrigin(
            context_id=_CTX.context_id,
            subject=HostSubject(target=T),
            technique=TC.TCP_SYN,
            scope_signature="443",
            timestamp=_dt(),
        ),
        host_state=HostState.UP,
        target_coverage=None,
        os_outcome=None,
        attempt_completeness=CM.COMPLETE,
    )
    handle = ObservationHandle(_CTX, host)
    token = ChainToken()
    with pytest.raises(TypeError):
        # a host handle is refused at the port boundary, before any comparison
        ObservationPair(token, None, handle, False, ChainView(token, (), ()))


def test_compare_rejects_subject_port_mismatch():
    pair, _, _ = make_pair(None, _obs_from(_spec(state=OPS.CLOSED), 443))
    with pytest.raises(ValueError):
        compare(pair, 8443)


def test_verify_rejects_unknown_receipt_without_deducing_issuer_from_fields():
    rig = Rig()
    active, current, _ = _no_history(rig)
    presented = dataclasses.replace(current, receipt=dataclasses.replace(current.receipt))
    snapshot = ProducerSnapshot(active, {current.receipt: current}, {}, rig.pair)
    result = assess_verify_closure(
        expected=active, current=presented, previous=None, trusted=snapshot
    )
    assert "CUR:issuer" in result.provenance_reasons
    assert "C26" not in result.blockers


# -- purity: no network, file, subprocess or database access ----------------

_IMMUTABLE_ATTRS = (
    "target",
    "protocol",
    "port",
    "attribution",
    "state_origin",
    "state",
    "run_completeness",
)


def _raise_io(*args, **kwargs):
    raise AssertionError("LOT 3 module must not perform I/O")


def test_no_io_operations(monkeypatch):
    monkeypatch.setattr(builtins, "open", _raise_io)
    monkeypatch.setattr(socket, "socket", _raise_io)
    monkeypatch.setattr(socket, "create_connection", _raise_io)
    monkeypatch.setattr(subprocess, "Popen", _raise_io)
    monkeypatch.setattr(subprocess, "run", _raise_io)
    monkeypatch.setattr(sqlite3, "connect", _raise_io)
    monkeypatch.setattr(urllib.request, "urlopen", _raise_io)
    monkeypatch.setattr(builtins, "input", _raise_io)

    rig = Rig()
    result = rig.off()
    assert result.status_effect is StatusEffect.NONE

    for case_id in sorted(ENRICH_CASES):
        case = ENRICH_CASES[case_id]
        pair, relation, prior, _, _, _ = _build_enrich(case)
        if case["expect"] == "ValueError":
            continue
        enrich(pair, relation, prior)

    pair, _, _ = make_pair(
        _obs_from(_spec(state=OPS.OPEN), 443), _obs_from(_spec(state=OPS.CLOSED), 443)
    )
    compare(pair, 443)


def test_module_has_no_forbidden_imports():
    source = Path(sc.__file__).read_text(encoding="utf-8")
    tree = ast.parse(source)
    allowed = {"__future__", "dataclasses", "enum", "types", "typing", "core.scan_context"}
    imported = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            imported.add(node.module or "")
    assert imported <= allowed, imported - allowed

    forbidden_calls = {"open", "exec", "eval", "compile", "__import__", "system", "popen"}
    called = {
        node.func.id
        for node in ast.walk(tree)
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
    }
    assert not (called & forbidden_calls), called & forbidden_calls


def test_module_does_not_reference_database_or_network_libraries():
    source = Path(sc.__file__).read_text(encoding="utf-8")
    for token in ("sqlite3", "core.database", "urllib", "socket.", "subprocess.Popen", "http.client"):
        assert token not in source


# ---------------------------------------------------------------------------
# Non-regression: LOT 1 / LOT 2 types stay intact and usable
# ---------------------------------------------------------------------------


def test_lot1_types_still_available_and_pure():
    from core.scan_context import (
        Attribution,
        Compatibility,
        Completeness,
        ObservedPortState,
        PortSubject,
        StateOrigin,
        normalize_ports,
        origin_matches_context,
        scope_contains,
    )

    assert normalize_ports("1-1024,22,1023-1025") == "1-1025"
    assert scope_contains("1-1024", 443) is True
    assert scope_contains("1-1024", 8443) is False
    assert scope_contains(None, 443) is None
    faithful = make_obs(state=OPS.CLOSED, context=_CTX, scope=_CTX.effective_scope, technique=_CTX.technique_effective)
    assert origin_matches_context(faithful.origin, _CTX) is True
    assert origin_matches_context(make_obs(state=OPS.CLOSED, scope="80").origin, _CTX) is False
    subject = PortSubject(target=T, protocol=PortProtocol.TCP, port=443)
    assert subject.port == 443
    assert Attribution.ATTRIBUTED is not Attribution.NOT_LISTED
    assert Compatibility.COMPARABLE in set(Compatibility)
    assert Completeness.COMPLETE in set(Completeness)
    assert ObservedPortState.CLOSED in set(ObservedPortState)
    assert StateOrigin.EXPLICIT_PORT_ELEMENT in set(StateOrigin)


def test_lot2_certification_types_still_available():
    from core.scan_context import InvocationEvidence, RunCertificate, certify_tcp_run

    assert callable(certify_tcp_run)
    fields = InvocationEvidence.__dataclass_fields__
    assert set(fields) >= {"technique", "protocol", "requested_scope", "requested_targets"}
    assert "per_target" in RunCertificate.__dataclass_fields__
