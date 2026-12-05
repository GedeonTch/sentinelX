"""
tests/test_scan_context.py — Unit tests for core/scan_context.py (TOOL-01 L3 lots 1–2)

Strategy:
- ZERO real network calls, ZERO I/O, ZERO persistence
- Pure construction/validation tests: enums, immutable types, invariants I1–I8,
  scope normalization/membership, TargetCoverage invariants, origin/context match
- Lot 2: InvocationEvidence / RunCertificate / certify_tcp_run (T01–T51, G1–G3)
"""

import dataclasses
import os
import subprocess
import sys
from datetime import datetime, timezone
from types import MappingProxyType

import pytest

from core.process_control import RawNmapResult
from core.scan_context import (
    Attribution,
    AuditSessionContext,
    CertificationDefect,
    Completeness,
    Compatibility,
    CoverageValue,
    Dominance,
    CompletenessRelation,
    HostObservation,
    HostState,
    HostSubject,
    InvocationEvidence,
    MatchValue,
    ObservationOrigin,
    OsOutcome,
    PortObservation,
    PortProtocol,
    PortSubject,
    RunCertificate,
    ScanContextBase,
    SentinelCycleContext,
    ScopeRelation,
    StateOrigin,
    TargetCoverage,
    TargetPresence,
    Technique,
    TechniqueRelation,
    ObservedPortState,
    _cert_parse_int_attr,
    _cert_scope_port_count,
    certify_tcp_run,
    is_valid_port,
    normalize_ports,
    origin_matches_context,
    scope_contains,
)

NOW = datetime(2026, 11, 29, 12, 0, 0, tzinfo=timezone.utc)
LATER = datetime(2026, 11, 29, 12, 1, 0, tzinfo=timezone.utc)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def make_context(**overrides) -> AuditSessionContext:
    kwargs = dict(
        context_id="ctx-1",
        started_at=NOW,
        finished_at=LATER,
        module="tcp_scan",
        protocol=PortProtocol.TCP,
        requested_scope="1-1024",
        effective_scope="1-1024",
        technique_requested=Technique.TCP_CONNECT,
        technique_effective=Technique.TCP_CONNECT,
        options={"-sV": "1", "-Pn": "1"},
        completeness=Completeness.COMPLETE,
        degradation_reasons=(),
        tool_version="7.95",
        session_id="session-1",
    )
    kwargs.update(overrides)
    return AuditSessionContext(**kwargs)


def make_port_origin(**overrides) -> ObservationOrigin:
    kwargs = dict(
        context_id="ctx-1",
        subject=PortSubject(target="10.0.0.1", protocol=PortProtocol.TCP, port=443),
        technique=Technique.TCP_CONNECT,
        scope_signature="1-1024",
        timestamp=NOW,
    )
    kwargs.update(overrides)
    return ObservationOrigin(**kwargs)


def make_port_observation(**overrides) -> PortObservation:
    kwargs = dict(
        origin=make_port_origin(),
        state=ObservedPortState.OPEN,
        state_origin=StateOrigin.EXPLICIT_PORT_ELEMENT,
        run_completeness=Completeness.COMPLETE,
        attribution=Attribution.ATTRIBUTED,
    )
    kwargs.update(overrides)
    return PortObservation(**kwargs)


# ---------------------------------------------------------------------------
# Enums — closed sets
# ---------------------------------------------------------------------------


class TestEnums:
    def test_all_enum_members_exist(self):
        assert {m.name for m in PortProtocol} == {"TCP", "UDP"}
        assert {m.name for m in Technique} == {"TCP_CONNECT", "TCP_SYN", "UDP", "OS", "DISCOVERY", "UNKNOWN"}
        assert {m.name for m in Completeness} == {"COMPLETE", "INCOMPLETE", "FAILED", "TIMEOUT", "CANCELLED", "UNKNOWN"}
        assert {m.name for m in ObservedPortState} == {
            "OPEN", "CLOSED", "FILTERED", "OPEN_OR_FILTERED", "NOT_OBSERVED", "UNAVAILABLE",
        }
        assert {m.name for m in HostState} == {"UP", "DOWN", "UNKNOWN"}
        assert {m.name for m in OsOutcome} == {"MATCHED", "NO_MATCH", "NOT_ATTEMPTED"}
        assert {m.name for m in Attribution} == {"ATTRIBUTED", "NOT_LISTED", "AMBIGUOUS", "NOT_REQUESTED"}
        assert {m.name for m in StateOrigin} == {"EXPLICIT_PORT_ELEMENT", "EXTRA_PORTS_AGGREGATE", "ABSENT"}
        assert {m.name for m in TargetPresence} == {"UP", "DOWN", "ABSENT", "AMBIGUOUS", "UNKNOWN"}
        assert {m.name for m in MatchValue} == {"TRUE", "FALSE", "UNKNOWN"}
        assert {m.name for m in CoverageValue} == {"TRUE", "FALSE", "UNKNOWN"}
        assert {m.name for m in ScopeRelation} == {
            "EQUAL", "CURRENT_SUBSET", "PREVIOUS_SUBSET", "OVERLAP", "DISJOINT", "UNKNOWN",
        }
        assert {m.name for m in TechniqueRelation} == {
            "SAME", "CURRENT_UPGRADE", "CURRENT_DOWNGRADE", "INCOMPATIBLE", "UNKNOWN",
        }
        assert {m.name for m in CompletenessRelation} == {
            "BOTH_COMPLETE", "PREVIOUS_INCOMPLETE", "CURRENT_INCOMPLETE", "BOTH_INCOMPLETE", "UNKNOWN",
        }
        assert {m.name for m in Compatibility} == {"COMPARABLE", "NOT_COMPARABLE", "INSUFFICIENT", "UNKNOWN"}
        assert {m.name for m in Dominance} == {
            "CURRENT_DOMINATES", "PREVIOUS_DOMINATES", "EQUAL", "NEITHER", "UNKNOWN",
        }

    def test_enums_are_closed(self):
        with pytest.raises(ValueError):
            PortProtocol("icmp")
        with pytest.raises(ValueError):
            Technique("arp")


# ---------------------------------------------------------------------------
# Scope normalization and membership
# ---------------------------------------------------------------------------


class TestNormalizePorts:
    def test_single_port(self):
        assert normalize_ports("443") == "443"

    def test_dedup_and_sort(self):
        assert normalize_ports("443,22,80") == "22,80,443"

    def test_merge_adjacent(self):
        assert normalize_ports("1-1024,1025") == "1-1025"

    def test_merge_overlapping_and_nested(self):
        assert normalize_ports("1-1024,22,1023-1025") == "1-1025"
        assert normalize_ports("100-200,150-300") == "100-300"

    def test_collapse_single_port_range(self):
        assert normalize_ports("80-80") == "80"

    def test_no_leading_zeros_in_output(self):
        assert normalize_ports("0443") == "443"

    def test_boundaries(self):
        assert normalize_ports("1") == "1"
        assert normalize_ports("65535") == "65535"
        assert normalize_ports("1-65535") == "1-65535"

    @pytest.mark.parametrize(
        "spec",
        [
            "", "0", "65536", "-1", "1-65536", "abc", "1,,2", "1-", "-5", "1-2-3",
            "22,0", "65535,65536", "1.5", "0x10", None, 443, ["22"], "1 - 2",
        ],
    )
    def test_invalid_specs_return_none(self, spec):
        assert normalize_ports(spec) is None

    def test_reversed_range_invalid(self):
        assert normalize_ports("100-50") is None

    def test_does_not_expand(self):
        sig = normalize_ports("1-65535")
        assert isinstance(sig, str) and "1-65535" == sig


class TestScopeContains:
    def test_true_cases(self):
        assert scope_contains("1-1024", 443) is True
        assert scope_contains("22,80,443", 80) is True
        assert scope_contains("443", 443) is True
        assert scope_contains("1-65535", 65535) is True

    def test_false_cases(self):
        assert scope_contains("1-1024", 8443) is False
        assert scope_contains("443", 444) is False
        assert scope_contains("1-100,200-300", 150) is False

    def test_unknown_when_scope_absent_or_invalid(self):
        assert scope_contains(None, 443) is None
        assert scope_contains("not-a-scope", 443) is None
        assert scope_contains("1024-1", 443) is None
        # non-canonical signature is not usable directly
        assert scope_contains("443,80", 80) is None

    def test_unknown_when_port_absent_or_invalid(self):
        assert scope_contains("1-1024", None) is None
        assert scope_contains("1-1024", 0) is None
        assert scope_contains("1-1024", 65536) is None
        assert scope_contains("1-1024", True) is None
        assert scope_contains("1-1024", "443") is None

    def test_adjacent_intervals_merged_in_canonical_form(self):
        assert scope_contains("1-200", 100) is True
        assert scope_contains("1-200", 101) is True
        assert scope_contains("1-200", 201) is False

    def test_non_canonical_multi_interval_signature_is_unknown(self):
        # "1-100,101-200" is not canonical (it merges to "1-200") -> UNKNOWN
        assert scope_contains("1-100,101-200", 100) is None

    def test_disjoint_scopes(self):
        assert scope_contains("80", 443) is False
        assert scope_contains("443", 80) is False


class TestIsValidPort:
    @pytest.mark.parametrize("port", [1, 443, 65535])
    def test_valid(self, port):
        assert is_valid_port(port) is True

    @pytest.mark.parametrize("port", [0, -1, 65536, True, False, None, "443", 443.0])
    def test_invalid(self, port):
        assert is_valid_port(port) is False


# ---------------------------------------------------------------------------
# Subjects
# ---------------------------------------------------------------------------


class TestSubjects:
    def test_host_subject(self):
        s = HostSubject(target="10.0.0.1")
        assert s.target == "10.0.0.1"
        with pytest.raises(dataclasses.FrozenInstanceError):
            s.target = "10.0.0.2"

    def test_port_subject(self):
        s = PortSubject(target="10.0.0.1", protocol=PortProtocol.TCP, port=443)
        assert (s.target, s.protocol, s.port) == ("10.0.0.1", PortProtocol.TCP, 443)

    @pytest.mark.parametrize("port", [0, -1, 65536, True, "443", None])
    def test_port_subject_rejects_invalid_ports(self, port):
        with pytest.raises((ValueError, TypeError)):
            PortSubject(target="10.0.0.1", protocol=PortProtocol.TCP, port=port)

    def test_subject_rejects_empty_target(self):
        with pytest.raises(TypeError):
            HostSubject(target="")
        with pytest.raises(TypeError):
            PortSubject(target="", protocol=PortProtocol.TCP, port=443)

    def test_subject_rejects_bad_protocol(self):
        with pytest.raises(TypeError):
            PortSubject(target="10.0.0.1", protocol="tcp", port=443)

    def test_identity_distinct_instances(self):
        a = PortSubject(target="10.0.0.1", protocol=PortProtocol.TCP, port=443)
        b = PortSubject(target="10.0.0.1", protocol=PortProtocol.TCP, port=443)
        assert a == b  # value equality
        assert a is not b  # distinct instances keep distinct identity


# ---------------------------------------------------------------------------
# Contexts — valid construction and invariants I1–I8
# ---------------------------------------------------------------------------


class TestContexts:
    def test_audit_session_context_valid(self):
        ctx = make_context()
        assert isinstance(ctx, ScanContextBase)
        assert ctx.session_id == "session-1"
        assert ctx.network_id is None

    def test_sentinel_cycle_context_valid(self):
        ctx = SentinelCycleContext(
            context_id="cyc-1",
            started_at=NOW,
            finished_at=LATER,
            module="sentinel",
            protocol=PortProtocol.TCP,
            requested_scope="22,80,443",
            effective_scope="22,80,443",
            technique_requested=Technique.TCP_SYN,
            technique_effective=Technique.TCP_SYN,
            options={},
            completeness=Completeness.COMPLETE,
            degradation_reasons=(),
            tool_version=None,
            network_id="4e62187d8d56",
            cycle_id="cycle-7",
            run_session_id="session-9",
        )
        assert ctx.network_id == "4e62187d8d56"
        assert ctx.cycle_id == "cycle-7"
        assert ctx.run_session_id == "session-9"

    def test_i1_tcp_technique_requires_tcp_protocol(self):
        with pytest.raises(ValueError, match="I1"):
            make_context(protocol=PortProtocol.UDP, technique_effective=Technique.TCP_SYN)

    def test_i2_udp_technique_requires_udp_protocol(self):
        with pytest.raises(ValueError, match="I2"):
            make_context(
                protocol=PortProtocol.TCP,
                requested_scope="1-100",
                effective_scope="1-100",
                technique_requested=Technique.UDP,
                technique_effective=Technique.UDP,
            )

    def test_i3_os_discovery_require_no_protocol(self):
        for tech in (Technique.OS, Technique.DISCOVERY):
            with pytest.raises(ValueError, match="I3"):
                make_context(
                    protocol=PortProtocol.TCP,
                    requested_scope=None,
                    effective_scope=None,
                    technique_requested=tech,
                    technique_effective=tech,
                    completeness=Completeness.INCOMPLETE,
                    finished_at=None,
                )

    def test_i3_os_valid_without_protocol(self):
        ctx = make_context(
            protocol=None,
            requested_scope=None,
            effective_scope=None,
            technique_requested=Technique.OS,
            technique_effective=Technique.OS,
            module="device_fingerprint",
        )
        assert ctx.protocol is None

    def test_i4_unknown_technique_forbids_complete(self):
        with pytest.raises(ValueError, match="I4"):
            make_context(technique_effective=Technique.UNKNOWN, degradation_reasons=("xml contradiction",))

    def test_i4_unknown_technique_allows_non_complete(self):
        ctx = make_context(
            technique_effective=Technique.UNKNOWN,
            completeness=Completeness.INCOMPLETE,
            degradation_reasons=("xml contradiction",),
            finished_at=None,
        )
        assert ctx.completeness == Completeness.INCOMPLETE

    def test_i5_technique_change_requires_degradation_reason(self):
        with pytest.raises(ValueError, match="I5"):
            make_context(technique_effective=Technique.TCP_SYN, degradation_reasons=())

    def test_i5_technique_change_with_reason_ok(self):
        ctx = make_context(technique_effective=Technique.TCP_SYN, degradation_reasons=("privileges",))
        assert ctx.degradation_reasons == ("privileges",)

    def test_i6_complete_requires_finished_at(self):
        with pytest.raises(ValueError, match="I6"):
            make_context(finished_at=None)

    def test_i7_no_protocol_forbids_scopes(self):
        no_port = dict(
            protocol=None,
            technique_requested=Technique.DISCOVERY,
            technique_effective=Technique.DISCOVERY,
        )
        with pytest.raises(ValueError, match="I7"):
            make_context(requested_scope="1-100", effective_scope=None, **no_port)
        with pytest.raises(ValueError, match="I7"):
            make_context(requested_scope=None, effective_scope="1-100", **no_port)

    def test_i8_audit_context_network_id_must_be_none(self):
        with pytest.raises(ValueError, match="I8"):
            make_context(network_id="4e62187d8d56")

    def test_i8_audit_session_id_required(self):
        with pytest.raises(TypeError):
            make_context(session_id="")

    def test_i8_sentinel_network_id_required(self):
        with pytest.raises(TypeError):
            SentinelCycleContext(
                context_id="c", started_at=NOW, finished_at=LATER, module="m",
                protocol=None, requested_scope=None, effective_scope=None,
                technique_requested=Technique.DISCOVERY, technique_effective=Technique.DISCOVERY,
                options={}, completeness=Completeness.COMPLETE, degradation_reasons=(),
                tool_version=None, network_id="", cycle_id="x",
            )

    def test_effective_scope_must_be_subset_of_requested(self):
        with pytest.raises(ValueError, match="subset"):
            make_context(requested_scope="1-100", effective_scope="1-200")

    def test_effective_subset_ok(self):
        ctx = make_context(requested_scope="1-1024", effective_scope="22,80,443")
        assert ctx.effective_scope == "22,80,443"

    def test_non_canonical_scope_rejected(self):
        with pytest.raises(ValueError):
            make_context(requested_scope="443,80")
        with pytest.raises(ValueError):
            make_context(effective_scope="080")

    def test_invalid_enum_fields_rejected(self):
        with pytest.raises(TypeError):
            make_context(protocol="tcp")
        with pytest.raises(TypeError):
            make_context(completeness="complete")
        with pytest.raises(TypeError):
            make_context(technique_effective="syn")


# ---------------------------------------------------------------------------
# Immutability — shallow and deep
# ---------------------------------------------------------------------------


class TestImmutability:
    def test_context_frozen(self):
        ctx = make_context()
        with pytest.raises(dataclasses.FrozenInstanceError):
            ctx.module = "other"
        with pytest.raises(dataclasses.FrozenInstanceError):
            ctx.completeness = Completeness.INCOMPLETE

    def test_options_is_read_only_proxy_over_private_copy(self):
        ctx = make_context()
        assert isinstance(ctx.options, MappingProxyType)
        with pytest.raises(TypeError):
            ctx.options["-sV"] = "0"

    def test_options_source_mapping_mutation_has_no_effect(self):
        source = {"-sV": "1", "-Pn": "1"}
        ctx = make_context(options=source)
        source["-sV"] = "0"
        source["evil"] = "1"
        assert ctx.options["-sV"] == "1"
        assert "evil" not in ctx.options

    def test_options_keys_sorted(self):
        ctx = make_context(options={"-sV": "1", "-Pn": "1", "-p": "80"})
        assert list(ctx.options.keys()) == ["-Pn", "-p", "-sV"]

    def test_options_rejects_non_mapping(self):
        with pytest.raises(TypeError):
            make_context(options=[("-sV", "1")])

    def test_options_rejects_non_str_values(self):
        with pytest.raises(TypeError):
            make_context(options={"-sV": 1})

    def test_degradation_reasons_copied_to_tuple(self):
        ctx = make_context(degradation_reasons=["a", "b"])
        assert isinstance(ctx.degradation_reasons, tuple)
        assert ctx.degradation_reasons == ("a", "b")

    def test_degradation_reasons_rejects_mutable_nested(self):
        with pytest.raises(TypeError):
            make_context(degradation_reasons=(["nested"],))

    def test_degradation_reasons_rejects_non_str(self):
        with pytest.raises(TypeError):
            make_context(degradation_reasons=(1,))

    def test_observation_frozen(self):
        obs = make_port_observation()
        with pytest.raises(dataclasses.FrozenInstanceError):
            obs.state = ObservedPortState.CLOSED

    def test_origin_frozen(self):
        origin = make_port_origin()
        with pytest.raises(dataclasses.FrozenInstanceError):
            origin.technique = Technique.TCP_SYN

    def test_identity_preserved_for_immutable_objects(self):
        ctx = make_context()
        origin = make_port_origin()
        obs = make_port_observation(origin=origin)
        assert obs.origin is origin
        assert obs.origin.context_id == ctx.context_id


# ---------------------------------------------------------------------------
# Observations
# ---------------------------------------------------------------------------


class TestObservations:
    def test_port_observation_valid(self):
        obs = make_port_observation()
        assert obs.subject_port == 443
        assert obs.protocol == PortProtocol.TCP
        assert obs.state == ObservedPortState.OPEN
        assert obs.attribution == Attribution.ATTRIBUTED

    def test_port_observation_refuses_host_subject(self):
        with pytest.raises(TypeError):
            make_port_observation(origin=make_port_origin(subject=HostSubject(target="10.0.0.1")))

    def test_host_observation_valid(self):
        origin = ObservationOrigin(
            context_id="ctx-1",
            subject=HostSubject(target="10.0.0.1"),
            technique=Technique.DISCOVERY,
            scope_signature=None,
            timestamp=NOW,
        )
        obs = HostObservation(
            origin=origin,
            host_state=HostState.UP,
            target_coverage=TargetCoverage(presence=TargetPresence.UP, certified=True),
            os_outcome=OsOutcome.NO_MATCH,
            attempt_completeness=Completeness.COMPLETE,
        )
        assert obs.host_state == HostState.UP
        assert obs.target_coverage.certified is True

    def test_host_observation_refuses_port_subject(self):
        with pytest.raises(TypeError):
            HostObservation(
                origin=make_port_origin(),
                host_state=HostState.UP,
                target_coverage=None,
                os_outcome=None,
                attempt_completeness=Completeness.COMPLETE,
            )

    def test_host_observation_without_tcp_certificate(self):
        origin = ObservationOrigin(
            context_id="ctx-1",
            subject=HostSubject(target="10.0.0.1"),
            technique=Technique.OS,
            scope_signature=None,
            timestamp=NOW,
        )
        obs = HostObservation(
            origin=origin,
            host_state=HostState.UP,
            target_coverage=None,
            os_outcome=None,
            attempt_completeness=Completeness.COMPLETE,
        )
        assert obs.target_coverage is None
        assert obs.os_outcome is None

    def test_unavailable_explicit_element_is_attributable(self):
        # An explicit <port> element with an unusable state stays attributable
        obs = make_port_observation(
            state=ObservedPortState.UNAVAILABLE,
            state_origin=StateOrigin.EXPLICIT_PORT_ELEMENT,
        )
        assert obs.attribution == Attribution.ATTRIBUTED
        assert obs.state == ObservedPortState.UNAVAILABLE

    def test_aggregate_never_creates_individual_observation(self):
        # extraports aggregate: no individual observation exists; the only
        # expressible projection is NOT_LISTED / EXTRA_PORTS_AGGREGATE /
        # NOT_OBSERVED — never an explicit state.
        obs = make_port_observation(
            state=ObservedPortState.NOT_OBSERVED,
            state_origin=StateOrigin.EXTRA_PORTS_AGGREGATE,
            attribution=Attribution.NOT_LISTED,
        )
        assert obs.state_origin == StateOrigin.EXTRA_PORTS_AGGREGATE
        assert obs.attribution == Attribution.NOT_LISTED
        assert obs.state != ObservedPortState.CLOSED

    def test_absent_port_element(self):
        obs = make_port_observation(
            state=ObservedPortState.NOT_OBSERVED,
            state_origin=StateOrigin.ABSENT,
            attribution=Attribution.NOT_LISTED,
        )
        assert obs.state == ObservedPortState.NOT_OBSERVED

    def test_not_requested(self):
        obs = make_port_observation(
            state=ObservedPortState.NOT_OBSERVED,
            state_origin=StateOrigin.ABSENT,
            attribution=Attribution.NOT_REQUESTED,
        )
        assert obs.attribution == Attribution.NOT_REQUESTED

    def test_observation_rejects_bad_enum(self):
        with pytest.raises(TypeError):
            make_port_observation(state="open")
        with pytest.raises(TypeError):
            make_port_observation(attribution="attributed")


# ---------------------------------------------------------------------------
# TargetCoverage invariants
# ---------------------------------------------------------------------------


class TestTargetCoverage:
    def test_up_certified_without_defects(self):
        cov = TargetCoverage(presence=TargetPresence.UP, certified=True)
        assert cov.certified is True
        assert cov.defects == ()

    def test_up_not_certified_may_keep_no_defect(self):
        cov = TargetCoverage(presence=TargetPresence.UP, certified=False)
        assert cov.certified is False

    @pytest.mark.parametrize("presence", [TargetPresence.DOWN, TargetPresence.ABSENT, TargetPresence.AMBIGUOUS, TargetPresence.UNKNOWN])
    def test_non_up_can_never_be_certified(self, presence):
        with pytest.raises(ValueError):
            TargetCoverage(presence=presence, certified=True, defects=(CertificationDefect(code="x", target=None),))

    @pytest.mark.parametrize("presence", [TargetPresence.DOWN, TargetPresence.ABSENT, TargetPresence.AMBIGUOUS, TargetPresence.UNKNOWN])
    def test_non_up_keeps_defect_when_not_certified(self, presence):
        cov = TargetCoverage(
            presence=presence,
            certified=False,
            defects=(CertificationDefect(code="host down", target="10.0.0.1"),),
        )
        assert cov.certified is False
        assert len(cov.defects) == 1

    @pytest.mark.parametrize("presence", [TargetPresence.DOWN, TargetPresence.ABSENT, TargetPresence.AMBIGUOUS, TargetPresence.UNKNOWN])
    def test_non_up_without_defect_rejected(self, presence):
        with pytest.raises(ValueError):
            TargetCoverage(presence=presence, certified=False)

    def test_certified_with_defect_rejected(self):
        with pytest.raises(ValueError):
            TargetCoverage(
                presence=TargetPresence.UP,
                certified=True,
                defects=(CertificationDefect(code="count mismatch", target=None),),
            )

    def test_defects_copied_to_tuple_and_frozen(self):
        cov = TargetCoverage(
            presence=TargetPresence.ABSENT,
            certified=False,
            defects=[CertificationDefect(code="address absent", target="10.0.0.9")],
        )
        assert isinstance(cov.defects, tuple)
        with pytest.raises(dataclasses.FrozenInstanceError):
            cov.certified = True

    def test_defects_reject_mutable_items(self):
        with pytest.raises(TypeError):
            TargetCoverage(presence=TargetPresence.UP, certified=False, defects=[["x"]])

    def test_certification_defect_fields(self):
        d = CertificationDefect(code="xml truncated", target=None)
        assert d.code == "xml truncated" and d.target is None
        with pytest.raises(TypeError):
            CertificationDefect(code="", target=None)


# ---------------------------------------------------------------------------
# origin_matches_context
# ---------------------------------------------------------------------------


class TestOriginMatchesContext:
    def test_matching_origin(self):
        ctx = make_context()
        assert origin_matches_context(make_port_origin(), ctx) is True

    def test_context_id_mismatch(self):
        ctx = make_context()
        assert origin_matches_context(make_port_origin(context_id="ctx-2"), ctx) is False

    def test_technique_mismatch(self):
        ctx = make_context()
        assert origin_matches_context(make_port_origin(technique=Technique.TCP_SYN), ctx) is False

    def test_scope_signature_mismatch(self):
        ctx = make_context()
        assert origin_matches_context(make_port_origin(scope_signature="1-100"), ctx) is False

    def test_scope_none_vs_value(self):
        ctx = make_context(requested_scope=None, effective_scope=None, protocol=None,
                           technique_requested=Technique.DISCOVERY, technique_effective=Technique.DISCOVERY,
                           module="discovery")
        origin = ObservationOrigin(
            context_id="ctx-1",
            subject=HostSubject(target="10.0.0.1"),
            technique=Technique.DISCOVERY,
            scope_signature=None,
            timestamp=NOW,
        )
        assert origin_matches_context(origin, ctx) is True

    def test_port_subject_protocol_mismatch(self):
        ctx = make_context(protocol=PortProtocol.TCP)
        origin = make_port_origin(subject=PortSubject(target="10.0.0.1", protocol=PortProtocol.UDP, port=443))
        assert origin_matches_context(origin, ctx) is False

    def test_host_subject_ignores_protocol_check(self):
        ctx = make_context()
        origin = ObservationOrigin(
            context_id="ctx-1",
            subject=HostSubject(target="10.0.0.1"),
            technique=Technique.TCP_CONNECT,
            scope_signature="1-1024",
            timestamp=NOW,
        )
        assert origin_matches_context(origin, ctx) is True

    def test_wrong_types_return_false(self):
        ctx = make_context()
        assert origin_matches_context("not-an-origin", ctx) is False
        assert origin_matches_context(make_port_origin(), "not-a-context") is False


# ---------------------------------------------------------------------------
# Lot 2 — TCP run certification
# ---------------------------------------------------------------------------

NOMINAL_XML = """<nmaprun scanner="nmap" version="7.95" xmloutputversion="1.05">
  <scaninfo type="connect" protocol="tcp" numservices="1" services="443"/>
  <verbose level="0"/>
  <debugging level="0"/>
  <host>
    <status state="up" reason="user-set" reason_ttl="0"/>
    <address addr="10.0.0.1" addrtype="ipv4"/>
    <ports>
      <port protocol="tcp" portid="443">
        <state state="closed" reason="conn-refused" reason_ttl="0"/>
      </port>
    </ports>
  </host>
  <runstats>
    <finished time="1748476800" elapsed="0.01" exit="success"/>
    <hosts up="1" down="0" total="1"/>
  </runstats>
</nmaprun>"""

TWO_HOSTS_XML = """<nmaprun scanner="nmap" version="7.95" xmloutputversion="1.05">
  <scaninfo type="connect" protocol="tcp" numservices="1" services="443"/>
  <host>
    <status state="up" reason="user-set" reason_ttl="0"/>
    <address addr="10.0.0.1" addrtype="ipv4"/>
    <ports>
      <port protocol="tcp" portid="443">
        <state state="closed" reason="conn-refused" reason_ttl="0"/>
      </port>
    </ports>
  </host>
  <host>
    <status state="up" reason="user-set" reason_ttl="0"/>
    <address addr="10.0.0.2" addrtype="ipv4"/>
    <ports>
      <port protocol="tcp" portid="443">
        <state state="closed" reason="conn-refused" reason_ttl="0"/>
      </port>
    </ports>
  </host>
  <runstats>
    <finished time="1748476800" elapsed="0.01" exit="success"/>
    <hosts up="2" down="0" total="2"/>
  </runstats>
</nmaprun>"""


def make_raw(stdout="", returncode=0, timed_out=False,
             launch_error=None, cancelled=False) -> RawNmapResult:
    return RawNmapResult(
        argv_redacted=("nmap",), returncode=returncode, stdout=stdout,
        stderr_redacted="", timed_out=timed_out, cancelled=cancelled,
        launch_error=launch_error, duration=0.1,
    )


def make_inv(technique=Technique.TCP_CONNECT, protocol=PortProtocol.TCP,
             scope="443", targets=("10.0.0.1",)) -> InvocationEvidence:
    # targets est transmis tel quel : une chaîne nue doit être refusée par
    # InvocationEvidence elle-même, pas convertie en tuple de caractères.
    return InvocationEvidence(
        technique=technique, protocol=protocol,
        requested_scope=scope, requested_targets=targets,
    )


_XML_PARTS = {
    "root_tag": '<nmaprun scanner="nmap" version="7.95" xmloutputversion="1.05">',
    "scaninfo_line": '<scaninfo type="connect" protocol="tcp" numservices="1" services="443"/>',
    "status": '<status state="up" reason="user-set" reason_ttl="0"/>',
    "address": '<address addr="10.0.0.1" addrtype="ipv4"/>',
    "port_element": ('<port protocol="tcp" portid="443">\n'
                     '        <state state="closed" reason="conn-refused" reason_ttl="0"/>\n'
                     '      </port>'),
    "port_close": '</port>',
    "state_line": '<state state="closed" reason="conn-refused" reason_ttl="0"/>',
    "finished_line": '<finished time="1748476800" elapsed="0.01" exit="success"/>',
    "hosts": '<hosts up="1" down="0" total="1"/>',
}


def variant(xml: str, **subs) -> str:
    """Derive an XML fixture by exact substring replacements. Keyword names
    are resolved through _XML_PARTS; unknown keywords are used as literals."""
    for key, new in subs.items():
        old = _XML_PARTS.get(key, key)
        assert old in xml, f"fixture does not contain {old!r}"
        xml = xml.replace(old, new)
    return xml


def local_codes(cert: RunCertificate, target: str) -> set:
    return {d.code for d in cert.per_target[target].defects}


def global_codes(cert: RunCertificate) -> set:
    return {d.code for d in cert.degradation if d.target is None}


class TestInvocationEvidence:
    def test_valid_construction(self):
        inv = make_inv()
        assert inv.technique == Technique.TCP_CONNECT
        assert inv.protocol == PortProtocol.TCP
        assert inv.requested_scope == "443"
        assert inv.requested_targets == ("10.0.0.1",)

    def test_t32_immutable(self):
        inv = make_inv()
        with pytest.raises(dataclasses.FrozenInstanceError):
            inv.technique = Technique.TCP_SYN

    def test_t35_unknown_technique_refused(self):
        with pytest.raises(ValueError, match="UNKNOWN"):
            InvocationEvidence(
                technique=Technique.UNKNOWN, protocol=None,
                requested_scope=None, requested_targets=("10.0.0.1",),
            )

    @pytest.mark.parametrize("tech,proto", [
        (Technique.TCP_CONNECT, PortProtocol.UDP),
        (Technique.TCP_SYN, PortProtocol.UDP),
        (Technique.UDP, PortProtocol.TCP),
        (Technique.OS, PortProtocol.TCP),
        (Technique.DISCOVERY, PortProtocol.UDP),
    ])
    def test_protocol_technique_consistency_mirrors_i1_i3(self, tech, proto):
        with pytest.raises(ValueError, match="mirror"):
            InvocationEvidence(
                technique=tech, protocol=proto,
                requested_scope="443", requested_targets=("10.0.0.1",),
            )

    def test_ie5_scope_without_protocol_refused(self):
        with pytest.raises(ValueError):
            InvocationEvidence(
                technique=Technique.OS, protocol=None,
                requested_scope="443", requested_targets=("10.0.0.1",),
            )

    def test_ie6_non_canonical_scope_refused(self):
        with pytest.raises(ValueError, match="canonical"):
            make_inv(scope="443,80")
        with pytest.raises(ValueError):
            make_inv(scope="not-a-scope")

    def test_t36_empty_targets_refused(self):
        with pytest.raises(ValueError, match="must not be empty"):
            make_inv(targets=())

    def test_n11_targets_as_string_refused(self):
        with pytest.raises(TypeError):
            make_inv(targets="10.0.0.1")
        with pytest.raises(TypeError):
            make_inv(targets=b"10.0.0.1")

    def test_n11_empty_target_string_refused(self):
        with pytest.raises(TypeError):
            make_inv(targets=("10.0.0.1", ""))

    def test_n11_target_source_mutation_has_no_effect(self):
        source = ["10.0.0.1"]
        inv = InvocationEvidence(
            technique=Technique.TCP_CONNECT, protocol=PortProtocol.TCP,
            requested_scope="443", requested_targets=source,
        )
        source.append("10.0.0.9")
        assert inv.requested_targets == ("10.0.0.1",)


class TestRunCertificate:
    @staticmethod
    def make(process_finished=False, coverage_certified=False, per_target=None,
             degradation=()):
        if per_target is None:
            per_target = {
                "10.0.0.1": TargetCoverage(
                    TargetPresence.UNKNOWN, False,
                    (CertificationDefect("TARGET_UNKNOWN", "10.0.0.1"),),
                )
            }
        return RunCertificate(
            process_finished=process_finished,
            coverage_certified=coverage_certified,
            per_target=per_target,
            degradation=degradation,
        )

    def test_t31_immutable(self):
        cert = self.make()
        with pytest.raises(dataclasses.FrozenInstanceError):
            cert.process_finished = True

    def test_bool_fields_typed(self):
        with pytest.raises(TypeError, match="process_finished"):
            RunCertificate(process_finished="yes", coverage_certified=False,
                           per_target={}, degradation=())
        with pytest.raises(TypeError, match="coverage_certified"):
            RunCertificate(process_finished=False, coverage_certified=1,
                           per_target={}, degradation=())

    def test_rc1_coverage_requires_process_finished(self):
        per_target = {"10.0.0.1": TargetCoverage(TargetPresence.UP, True)}
        with pytest.raises(ValueError, match="process_finished"):
            self.make(coverage_certified=True, per_target=per_target)

    def test_t47_n07_empty_per_target_with_coverage_refused(self):
        with pytest.raises(ValueError, match="at least one per_target"):
            self.make(process_finished=True, coverage_certified=True, per_target={})

    def test_t39_rc2_non_certified_entry_with_coverage_refused(self):
        per_target = {"10.0.0.1": TargetCoverage(TargetPresence.UP, False)}
        with pytest.raises(ValueError, match="certified=False"):
            self.make(process_finished=True, coverage_certified=True, per_target=per_target)

    def test_rc3_degradation_with_coverage_refused(self):
        per_target = {"10.0.0.1": TargetCoverage(TargetPresence.UP, True)}
        with pytest.raises(ValueError, match="degradation"):
            self.make(process_finished=True, coverage_certified=True, per_target=per_target,
                      degradation=(CertificationDefect("RC_NONZERO", None),))

    def test_rc4_per_target_must_be_mapping_of_coverages(self):
        with pytest.raises(TypeError, match="per_target"):
            self.make(per_target=[("10.0.0.1", TargetCoverage(TargetPresence.UP, False))])
        with pytest.raises(TypeError, match="TargetCoverage"):
            self.make(per_target={"10.0.0.1": "UP"})

    def test_t33_defensive_copy_of_per_target(self):
        source = {
            "10.0.0.1": TargetCoverage(
                TargetPresence.UNKNOWN, False,
                (CertificationDefect("TARGET_UNKNOWN", "10.0.0.1"),),
            )
        }
        cert = self.make(per_target=source)
        source["10.0.0.1"] = TargetCoverage(TargetPresence.UP, True)
        source["10.0.0.9"] = TargetCoverage(TargetPresence.UP, True)
        assert set(cert.per_target) == {"10.0.0.1"}
        assert cert.per_target["10.0.0.1"].certified is False

    def test_n11_per_target_mapping_is_read_only(self):
        cert = self.make()
        assert isinstance(cert.per_target, MappingProxyType)
        with pytest.raises(TypeError):
            cert.per_target["10.0.0.9"] = TargetCoverage(TargetPresence.UP, True)

    def test_t37_defects_deduplicated_and_sorted(self):
        d_global = CertificationDefect("RC_NONZERO", None)
        d_dup = CertificationDefect("PORT_DUPLICATED", "10.0.0.2")
        d_absent = CertificationDefect("TARGET_ABSENT", "10.0.0.1")
        cert = RunCertificate(
            process_finished=False, coverage_certified=False,
            per_target={}, degradation=[d_dup, d_global, d_dup, d_absent, d_global],
        )
        # Tri par (code, target ou "") : PORT_DUPLICATED < RC_NONZERO < TARGET_ABSENT
        assert cert.degradation == (d_dup, d_global, d_absent)

    def test_degradation_rejects_non_defects(self):
        with pytest.raises(TypeError):
            self.make(degradation=("RC_NONZERO",))

    def test_completeness_complete_when_coverage_certified(self):
        cert = RunCertificate(
            process_finished=True, coverage_certified=True,
            per_target={"10.0.0.1": TargetCoverage(TargetPresence.UP, True)},
            degradation=(),
        )
        assert cert.completeness == Completeness.COMPLETE

    @pytest.mark.parametrize("code,expected", [
        ("LAUNCH_ERROR", Completeness.FAILED),
        ("TIMEOUT", Completeness.TIMEOUT),
        ("CANCELLED", Completeness.CANCELLED),
        ("RC_NONZERO", Completeness.FAILED),
        ("RC_UNKNOWN", Completeness.UNKNOWN),
        ("RUNSTATS_EXIT_MISSING", Completeness.UNKNOWN),
        ("SCANINFO_TYPE_MISMATCH", Completeness.INCOMPLETE),
        ("XML_UNPARSEABLE", Completeness.INCOMPLETE),
    ])
    def test_completeness_projects_defect_causes(self, code, expected):
        cert = self.make(degradation=(CertificationDefect(code, None),))
        assert cert.completeness == expected

    def test_g3_cancelled_takes_priority_over_rc_nonzero(self):
        cert = self.make(degradation=(
            CertificationDefect("RC_NONZERO", None),
            CertificationDefect("CANCELLED", None),
        ))
        assert cert.completeness == Completeness.CANCELLED

    def test_launch_error_and_timeout_priority_preserved(self):
        cert = self.make(degradation=(
            CertificationDefect("RC_NONZERO", None),
            CertificationDefect("CANCELLED", None),
            CertificationDefect("TIMEOUT", None),
        ))
        assert cert.completeness == Completeness.TIMEOUT
        cert = self.make(degradation=(
            CertificationDefect("RC_NONZERO", None),
            CertificationDefect("CANCELLED", None),
            CertificationDefect("LAUNCH_ERROR", None),
        ))
        assert cert.completeness == Completeness.FAILED


class TestCertifyTcpRun:
    def test_t01_nominal_run_certified(self):
        cert = certify_tcp_run(make_raw(stdout=NOMINAL_XML), make_inv())
        assert cert.process_finished is True
        assert cert.coverage_certified is True
        assert cert.completeness == Completeness.COMPLETE
        assert cert.degradation == ()
        cov = cert.per_target["10.0.0.1"]
        assert cov.presence == TargetPresence.UP
        assert cov.certified is True
        assert cov.defects == ()

    def test_t02_extraports_only_exact_count(self):
        xml = variant(NOMINAL_XML,
                      port_element='<extraports state="closed" count="1"/>')
        cert = certify_tcp_run(make_raw(stdout=xml), make_inv())
        assert cert.process_finished is True
        assert cert.coverage_certified is True
        assert cert.per_target["10.0.0.1"].certified is True
        # Aucun état individuel n'est déduit d'un agrégat : pas d'observation
        # de port produite, pas de défaut.
        assert cert.degradation == ()

    def test_t03_two_concordant_scaninfo(self):
        xml = variant(
            NOMINAL_XML,
            scaninfo_line=('<scaninfo type="connect" protocol="tcp" numservices="1" services="443"/>\n'
                           '  <scaninfo type="connect" protocol="tcp" numservices="1" services="443"/>'),
        )
        cert = certify_tcp_run(make_raw(stdout=xml), make_inv())
        assert cert.coverage_certified is True

    def test_t04_extrareasons_without_individual_ports(self):
        xml = variant(
            NOMINAL_XML,
            port_element=('<extraports state="closed" count="1">\n'
                          '          <extrareasons reason="conn-refused" count="1"/>\n'
                          '        </extraports>'),
        )
        cert = certify_tcp_run(make_raw(stdout=xml), make_inv())
        assert cert.coverage_certified is True
        assert cert.per_target["10.0.0.1"].certified is True

    def test_t05_count_excessive(self):
        xml = variant(
            NOMINAL_XML,
            port_close=('</port>\n'
                        '        <extraports state="closed" count="1"/>'),
        )
        cert = certify_tcp_run(make_raw(stdout=xml), make_inv())
        assert cert.process_finished is True
        assert cert.coverage_certified is False
        assert cert.per_target["10.0.0.1"].presence == TargetPresence.UP
        assert "PORT_COUNT_EXCESSIVE" in local_codes(cert, "10.0.0.1")

    def test_t06_count_insufficient(self):
        xml = variant(NOMINAL_XML,
                      scaninfo_line='<scaninfo type="connect" protocol="tcp" numservices="2" services="443-444"/>')
        cert = certify_tcp_run(make_raw(stdout=xml), make_inv(scope="443-444"))
        assert cert.coverage_certified is False
        assert "PORT_COUNT_INSUFFICIENT" in local_codes(cert, "10.0.0.1")

    def test_t07_absent_address_in_interpretable_inventory(self):
        xml = variant(NOMINAL_XML,
                      address='<address addr="10.0.0.99" addrtype="ipv4"/>')
        cert = certify_tcp_run(make_raw(stdout=xml), make_inv())
        assert cert.process_finished is True
        assert cert.coverage_certified is False
        cov = cert.per_target["10.0.0.1"]
        assert cov.presence == TargetPresence.ABSENT
        assert cov.certified is False
        assert {d.code for d in cov.defects} == {"TARGET_ABSENT"}
        assert cert.completeness == Completeness.INCOMPLETE

    def test_t08_host_explicitly_down(self):
        xml = variant(NOMINAL_XML,
                      status='<status state="down" reason="no-response" reason_ttl="0"/>')
        cert = certify_tcp_run(make_raw(stdout=xml), make_inv())
        cov = cert.per_target["10.0.0.1"]
        assert cov.presence == TargetPresence.DOWN
        assert cov.certified is False
        assert {d.code for d in cov.defects} == {"TARGET_DOWN"}
        assert cert.coverage_certified is False

    def test_t09_truncated_xml(self):
        cert = certify_tcp_run(make_raw(stdout='<nmaprun scanner="nmap"'), make_inv())
        assert cert.process_finished is False
        assert cert.coverage_certified is False
        assert "XML_UNPARSEABLE" in global_codes(cert)
        cov = cert.per_target["10.0.0.1"]
        assert cov.presence == TargetPresence.UNKNOWN
        assert {d.code for d in cov.defects} == {"TARGET_UNKNOWN"}
        assert cert.completeness == Completeness.INCOMPLETE

    def test_t10_malformed_xml(self):
        cert = certify_tcp_run(make_raw(stdout="<nmaprun><host></nmaprun>"), make_inv())
        assert cert.process_finished is False
        assert "XML_UNPARSEABLE" in global_codes(cert)
        assert cert.per_target["10.0.0.1"].presence == TargetPresence.UNKNOWN

    def test_t11_nonzero_returncode_keeps_known_facts(self):
        cert = certify_tcp_run(make_raw(stdout=NOMINAL_XML, returncode=1), make_inv())
        assert cert.process_finished is False
        assert cert.coverage_certified is False
        assert "RC_NONZERO" in global_codes(cert)
        cov = cert.per_target["10.0.0.1"]
        assert cov.presence == TargetPresence.UP
        assert cov.certified is False
        assert "GLOBAL_DEFECT_PRESENT" in {d.code for d in cov.defects}
        assert cert.completeness == Completeness.FAILED

    def test_t12_launch_error_yields_unknown_targets(self):
        cert = certify_tcp_run(
            make_raw(stdout="", launch_error="FileNotFoundError"), make_inv())
        assert cert.process_finished is False
        assert "LAUNCH_ERROR" in global_codes(cert)
        assert cert.per_target["10.0.0.1"].presence == TargetPresence.UNKNOWN
        assert cert.completeness == Completeness.FAILED

    def test_t13_timeout_keeps_explicit_facts(self):
        cert = certify_tcp_run(make_raw(stdout=NOMINAL_XML, timed_out=True), make_inv())
        assert cert.process_finished is False
        assert cert.coverage_certified is False
        assert "TIMEOUT" in global_codes(cert)
        cov = cert.per_target["10.0.0.1"]
        assert cov.presence == TargetPresence.UP
        assert cov.certified is False
        assert cert.completeness == Completeness.TIMEOUT

    def test_t14_cancelled_keeps_explicit_facts(self):
        cert = certify_tcp_run(make_raw(stdout=NOMINAL_XML, cancelled=True), make_inv())
        assert cert.process_finished is False
        assert cert.coverage_certified is False
        assert "CANCELLED" in global_codes(cert)
        cov = cert.per_target["10.0.0.1"]
        assert cov.presence == TargetPresence.UP
        assert cov.certified is False
        assert cert.completeness == Completeness.CANCELLED

    def test_t15_runstats_finished_absent(self):
        xml = variant(NOMINAL_XML, finished_line='')
        cert = certify_tcp_run(make_raw(stdout=xml), make_inv())
        assert cert.process_finished is False
        assert "RUNSTATS_MISSING" in global_codes(cert)
        assert cert.coverage_certified is False

    def test_t16_multiple_finished_elements(self):
        xml = variant(
            NOMINAL_XML,
            finished_line=('<finished time="1748476800" elapsed="0.01" exit="success"/>\n'
                           '    <finished time="1748476801" elapsed="0.02" exit="success"/>'),
        )
        cert = certify_tcp_run(make_raw(stdout=xml), make_inv())
        assert cert.process_finished is False
        assert "RUNSTATS_MISSING" in global_codes(cert)

    def test_t17_finished_exit_error(self):
        xml = variant(NOMINAL_XML,
                      finished_line='<finished time="1748476800" elapsed="0.01" exit="error"/>')
        cert = certify_tcp_run(make_raw(stdout=xml), make_inv())
        assert cert.process_finished is False
        assert "RUNSTATS_NOT_SUCCESS" in global_codes(cert)
        assert cert.coverage_certified is False

    def test_t18_hosts_counters_inconsistent(self):
        xml = variant(NOMINAL_XML, hosts='<hosts up="1" down="0" total="2"/>')
        cert = certify_tcp_run(make_raw(stdout=xml), make_inv())
        assert "RUNSTATS_HOSTS_INCONSISTENT" in global_codes(cert)
        assert cert.coverage_certified is False
        # Aucun ABSENT déduit d'un inventaire non concluant
        assert cert.per_target["10.0.0.1"].presence == TargetPresence.UP

    def test_t19_runstats_hosts_absent_is_not_conclusive(self):
        xml = variant(NOMINAL_XML, hosts='')
        cert = certify_tcp_run(make_raw(stdout=xml), make_inv(targets=("10.0.0.9",)))
        assert "RUNSTATS_HOSTS_MISSING" in global_codes(cert)
        cov = cert.per_target["10.0.0.9"]
        assert cov.presence == TargetPresence.UNKNOWN
        assert {d.code for d in cov.defects} == {"TARGET_UNKNOWN"}

    def test_t20_type_syn_contradicts_tcp_connect(self):
        xml = variant(NOMINAL_XML, scaninfo_line='<scaninfo type="syn" protocol="tcp" numservices="1" services="443"/>')
        cert = certify_tcp_run(make_raw(stdout=xml), make_inv())
        assert "SCANINFO_TYPE_MISMATCH" in global_codes(cert)
        assert cert.coverage_certified is False

    def test_t21_type_ping_is_not_a_tcp_proof(self):
        xml = variant(NOMINAL_XML, scaninfo_line='<scaninfo type="ping" protocol="tcp" numservices="1" services="443"/>')
        cert = certify_tcp_run(make_raw(stdout=xml), make_inv())
        assert "SCANINFO_TYPE_MISMATCH" in global_codes(cert)
        assert cert.coverage_certified is False

    def test_t22_numservices_conflict(self):
        xml = variant(
            NOMINAL_XML,
            scaninfo_line=('<scaninfo type="connect" protocol="tcp" numservices="1" services="443"/>\n'
                           '  <scaninfo type="connect" protocol="tcp" numservices="2" services="443"/>'),
        )
        cert = certify_tcp_run(make_raw(stdout=xml), make_inv())
        assert "SCANINFO_NUMSERVICES_CONFLICT" in global_codes(cert)
        assert cert.coverage_certified is False

    def test_t23_missing_root_attributes(self):
        xml = variant(NOMINAL_XML, root_tag='<nmaprun scanner="nmap" version="7.95">')
        cert = certify_tcp_run(make_raw(stdout=xml), make_inv())
        assert "XML_MISSING_ROOT_ATTRS" in global_codes(cert)
        assert cert.coverage_certified is False

    def test_t24_port_out_of_scope(self):
        xml = variant(
            NOMINAL_XML,
            port_element='<port protocol="tcp" portid="8080">\n        <state state="closed" reason="conn-refused" reason_ttl="0"/>\n      </port>',
        )
        cert = certify_tcp_run(make_raw(stdout=xml), make_inv())
        assert "PORT_OUT_OF_SCOPE" in local_codes(cert, "10.0.0.1")
        assert cert.per_target["10.0.0.1"].certified is False
        assert cert.coverage_certified is False

    def test_t25_duplicated_port(self):
        xml = variant(
            NOMINAL_XML,
            port_close=('</port>\n'
                        '        <port protocol="tcp" portid="443">\n'
                        '          <state state="closed" reason="conn-refused" reason_ttl="0"/>\n'
                        '        </port>'),
        )
        cert = certify_tcp_run(make_raw(stdout=xml), make_inv())
        assert "PORT_DUPLICATED" in local_codes(cert, "10.0.0.1")
        assert cert.per_target["10.0.0.1"].certified is False
        assert cert.coverage_certified is False

    def test_t26_incomplete_port_state(self):
        xml = variant(
            NOMINAL_XML,
            state_line='<state state="closed" reason="conn-refused"/>',
        )
        cert = certify_tcp_run(make_raw(stdout=xml), make_inv())
        assert "PORT_STATE_INCOMPLETE" in local_codes(cert, "10.0.0.1")
        assert cert.per_target["10.0.0.1"].certified is False

    def test_t27_two_targets_second_absent(self):
        xml = variant(NOMINAL_XML, hosts='<hosts up="1" down="0" total="1"/>')
        cert = certify_tcp_run(make_raw(stdout=xml),
                                make_inv(targets=("10.0.0.1", "10.0.0.2")))
        assert cert.coverage_certified is False
        first = cert.per_target["10.0.0.1"]
        assert first.presence == TargetPresence.UP and first.certified is True
        second = cert.per_target["10.0.0.2"]
        assert second.presence == TargetPresence.ABSENT
        assert second.certified is False
        assert {d.code for d in second.defects} == {"TARGET_ABSENT"}

    def test_t28_local_defect_isolated_to_its_target(self):
        old_second = (
            '<address addr="10.0.0.2" addrtype="ipv4"/>\n'
            '    <ports>\n'
            '      <port protocol="tcp" portid="443">\n'
            '        <state state="closed" reason="conn-refused" reason_ttl="0"/>\n'
            '      </port>\n'
            '    </ports>'
        )
        new_second = (
            '<address addr="10.0.0.2" addrtype="ipv4"/>\n'
            '    <ports>\n'
            '      <port protocol="tcp" portid="443">\n'
            '        <state state="closed" reason="conn-refused" reason_ttl="0"/>\n'
            '      </port>\n'
            '      <port protocol="tcp" portid="443">\n'
            '        <state state="closed" reason="conn-refused" reason_ttl="0"/>\n'
            '      </port>\n'
            '    </ports>'
        )
        xml = variant(TWO_HOSTS_XML, **{old_second: new_second})
        cert = certify_tcp_run(make_raw(stdout=xml),
                               make_inv(targets=("10.0.0.1", "10.0.0.2")))
        assert cert.per_target["10.0.0.1"].certified is True
        second = cert.per_target["10.0.0.2"]
        assert second.certified is False
        assert "PORT_DUPLICATED" in {d.code for d in second.defects}
        assert cert.coverage_certified is False

    def test_t29_global_defect_blocks_local_certification(self):
        xml = variant(NOMINAL_XML, root_tag='<nmaprun version="7.95" xmloutputversion="1.05">')
        cert = certify_tcp_run(make_raw(stdout=xml), make_inv())
        cov = cert.per_target["10.0.0.1"]
        assert cov.presence == TargetPresence.UP
        assert cov.certified is False
        assert "GLOBAL_DEFECT_PRESENT" in {d.code for d in cov.defects}
        assert cert.coverage_certified is False

    def test_t30_udp_technique_refused(self):
        with pytest.raises(ValueError, match="only TCP"):
            certify_tcp_run(make_raw(stdout=NOMINAL_XML),
                            make_inv(technique=Technique.UDP, protocol=PortProtocol.UDP))

    def test_type_errors_on_arguments(self):
        with pytest.raises(TypeError, match="RawNmapResult"):
            certify_tcp_run("not-raw", make_inv())
        with pytest.raises(TypeError, match="InvocationEvidence"):
            certify_tcp_run(make_raw(stdout=NOMINAL_XML), "not-inv")

    def test_t34_idempotent(self):
        raw = make_raw(stdout=NOMINAL_XML)
        inv = make_inv()
        assert certify_tcp_run(raw, inv) == certify_tcp_run(raw, inv)

    def test_t38_exact_contradictory_args_token(self):
        xml = variant(NOMINAL_XML,
                      root_tag='<nmaprun scanner="nmap" version="7.95" xmloutputversion="1.05" args="nmap -sS -p 443 10.0.0.1">')
        cert = certify_tcp_run(make_raw(stdout=xml), make_inv())
        assert "ARGS_CONTRADICTION" in global_codes(cert)
        assert cert.coverage_certified is False

    def test_t40_tcp_syn_nominal(self):
        xml = variant(NOMINAL_XML,
                      scaninfo_line='<scaninfo type="syn" protocol="tcp" numservices="1" services="443"/>')
        cert = certify_tcp_run(
            make_raw(stdout=xml), make_inv(technique=Technique.TCP_SYN))
        assert cert.coverage_certified is True
        assert cert.completeness == Completeness.COMPLETE

    def test_t41_n01_returncode_none_is_never_success(self):
        cert = certify_tcp_run(
            make_raw(stdout=NOMINAL_XML, returncode=None), make_inv())
        assert cert.process_finished is False
        assert cert.coverage_certified is False
        assert "RC_UNKNOWN" in global_codes(cert)
        assert cert.completeness == Completeness.UNKNOWN
        # Faits XML conservés malgré l'incertitude de terminaison
        cov = cert.per_target["10.0.0.1"]
        assert cov.presence == TargetPresence.UP
        assert cov.certified is False

    def test_t42_n02_finished_without_exit_attribute(self):
        xml = variant(NOMINAL_XML,
                      finished_line='<finished time="1748476800" elapsed="0.01"/>')
        cert = certify_tcp_run(make_raw(stdout=xml), make_inv())
        assert cert.process_finished is False
        assert cert.coverage_certified is False
        assert "RUNSTATS_EXIT_MISSING" in global_codes(cert)
        assert cert.completeness == Completeness.UNKNOWN

    @pytest.mark.parametrize("status_xml,expected_presence,expected_code", [
        (None, TargetPresence.UNKNOWN, "TARGET_STATE_UNKNOWN"),
        ('<status/>', TargetPresence.UNKNOWN, "TARGET_STATE_UNKNOWN"),
        ('<status reason="user-set" reason_ttl="0"/>', TargetPresence.UNKNOWN, "TARGET_STATE_UNKNOWN"),
        ('<status state="unknown" reason="user-set" reason_ttl="0"/>', TargetPresence.UNKNOWN, "TARGET_STATE_UNKNOWN"),
        ('<status state="weird" reason="user-set" reason_ttl="0"/>', TargetPresence.UNKNOWN, "TARGET_STATE_UNKNOWN"),
        ('<status state="up" reason="user-set" reason_ttl="0"/>', TargetPresence.UP, None),
        ('<status state="down" reason="no-response" reason_ttl="0"/>', TargetPresence.DOWN, "TARGET_DOWN"),
    ])
    def test_t43_n03_only_explicit_up_down_states(self, status_xml, expected_presence, expected_code):
        if status_xml is None:
            xml = NOMINAL_XML.replace('    <status state="up" reason="user-set" reason_ttl="0"/>\n', '')
            assert "<status" not in xml
        else:
            xml = variant(NOMINAL_XML, status=status_xml)
        cert = certify_tcp_run(make_raw(stdout=xml), make_inv())
        cov = cert.per_target["10.0.0.1"]
        assert cov.presence == expected_presence
        if expected_code is None:
            assert cov.certified is True
        else:
            assert cov.certified is False
            assert {d.code for d in cov.defects} == {expected_code}

    def test_t44_n04_scope_absent_blocks_coverage(self):
        cert = certify_tcp_run(make_raw(stdout=NOMINAL_XML),
                               make_inv(protocol=PortProtocol.TCP, scope=None))
        assert "SCOPE_UNKNOWN" in global_codes(cert)
        assert cert.coverage_certified is False
        cov = cert.per_target["10.0.0.1"]
        # Présence UP conservée, certification bloquée par le défaut global.
        assert cov.presence == TargetPresence.UP
        assert cov.certified is False
        assert "GLOBAL_DEFECT_PRESENT" in {d.code for d in cov.defects}

    def test_t44_scope_contains_unknown_never_counts_as_member(self):
        # scope_contains(...) is None n'est jamais compté comme appartenance :
        # la table n'est vérifiée que si le scope est confirmé ; un port avec
        # un scope non confirmé ne peut jamais équilibrer la cardinalité.
        xml = variant(NOMINAL_XML,
                      scaninfo_line='<scaninfo type="connect" protocol="tcp" numservices="2" services="443"/>')
        cert = certify_tcp_run(make_raw(stdout=xml),
                               make_inv(protocol=PortProtocol.TCP, scope=None))
        assert "SCOPE_UNKNOWN" in global_codes(cert)
        assert cert.coverage_certified is False
        assert cert.per_target["10.0.0.1"].certified is False

    @pytest.mark.parametrize("scaninfo_line,code", [
        ('<scaninfo type="connect" protocol="tcp" numservices="1"/>',
         "SCOPE_SERVICES_MISSING"),
        ('<scaninfo type="connect" protocol="tcp" numservices="1" services="not-a-scope"/>',
         "SCOPE_SERVICES_INVALID"),
        ('<scaninfo type="connect" protocol="tcp" numservices="1" services="444"/>',
         "SCOPE_SERVICES_MISMATCH"),
        ('<scaninfo type="connect" protocol="tcp" numservices="2" services="443"/>',
         "SCOPE_NUMSERVICES_MISMATCH"),
    ])
    def test_t45_n05_services_and_cardinality_checks(self, scaninfo_line, code):
        xml = variant(NOMINAL_XML, scaninfo_line=scaninfo_line)
        cert = certify_tcp_run(make_raw(stdout=xml), make_inv())
        assert code in global_codes(cert)
        assert cert.coverage_certified is False

    def test_t45_multiple_scaninfo_with_discordant_services(self):
        xml = variant(
            NOMINAL_XML,
            scaninfo_line=('<scaninfo type="connect" protocol="tcp" numservices="1" services="443"/>\n'
                           '  <scaninfo type="connect" protocol="tcp" numservices="1" services="444"/>'),
        )
        cert = certify_tcp_run(make_raw(stdout=xml), make_inv())
        assert "SCOPE_SERVICES_MISMATCH" in global_codes(cert)
        assert cert.coverage_certified is False

    def test_t46_n06_partial_run_keeps_all_keys_and_presence(self):
        cert = certify_tcp_run(
            make_raw(stdout=NOMINAL_XML, returncode=1),
            make_inv(targets=("10.0.0.1", "10.0.0.2")))
        assert set(cert.per_target) == {"10.0.0.1", "10.0.0.2"}
        first = cert.per_target["10.0.0.1"]
        assert first.presence == TargetPresence.UP
        assert first.certified is False
        second = cert.per_target["10.0.0.2"]
        assert second.presence == TargetPresence.UNKNOWN
        assert {d.code for d in second.defects} == {"TARGET_UNKNOWN"}
        assert cert.coverage_certified is False

    def test_t46_unreadable_xml_yields_unknown_for_every_target(self):
        cert = certify_tcp_run(make_raw(stdout=""), make_inv(targets=("10.0.0.1", "10.0.0.2")))
        assert set(cert.per_target) == {"10.0.0.1", "10.0.0.2"}
        for cov in cert.per_target.values():
            assert cov.presence == TargetPresence.UNKNOWN
            assert {d.code for d in cov.defects} == {"TARGET_UNKNOWN"}

    def test_t47_n07_factory_returns_exactly_requested_keys(self):
        cert = certify_tcp_run(make_raw(stdout=NOMINAL_XML),
                               make_inv(targets=("10.0.0.1", "10.0.0.2")))
        assert set(cert.per_target) == {"10.0.0.1", "10.0.0.2"}
        assert cert.coverage_certified is False  # 10.0.0.2 absente

    @pytest.mark.parametrize("type_value,code", [
        (None, "SCANINFO_TYPE_MISSING"),
        ("ack", "SCANINFO_TYPE_UNKNOWN"),
        ("syn", "SCANINFO_TYPE_MISMATCH"),
        ("ping", "SCANINFO_TYPE_MISMATCH"),
    ])
    def test_t48_n08_scaninfo_type_states_distinguished(self, type_value, code):
        attrs = ' type="%s"' % type_value if type_value is not None else ""
        xml = variant(NOMINAL_XML,
                      scaninfo_line='<scaninfo%s protocol="tcp" numservices="1" services="443"/>' % attrs)
        cert = certify_tcp_run(make_raw(stdout=xml), make_inv())
        assert code in global_codes(cert)
        assert cert.coverage_certified is False

    def test_t49_n09_non_tcp_port_entry_in_tcp_run(self):
        xml = variant(
            NOMINAL_XML,
            port_element=('<port protocol="udp" portid="443">\n'
                          '          <state state="open" reason="udp-response" reason_ttl="0"/>\n'
                          '        </port>'),
        )
        cert = certify_tcp_run(make_raw(stdout=xml), make_inv())
        codes = local_codes(cert, "10.0.0.1")
        assert "PORT_PROTOCOL_MISMATCH" in codes
        # L'élément non-TCP n'est compté ni ignoré : cardinalité insuffisante.
        assert "PORT_COUNT_INSUFFICIENT" in codes
        assert cert.coverage_certified is False

    @pytest.mark.parametrize("portid", [None, "0", "65536", "abc", "44٣"])
    def test_t49_invalid_port_ids(self, portid):
        attrs = ' portid="%s"' % portid if portid is not None else ""
        xml = variant(
            NOMINAL_XML,
            port_element='<port protocol="tcp"%s>\n          <state state="closed" reason="conn-refused" reason_ttl="0"/>\n        </port>' % attrs,
        )
        cert = certify_tcp_run(make_raw(stdout=xml), make_inv())
        assert "PORT_ID_INVALID" in local_codes(cert, "10.0.0.1")
        assert cert.coverage_certified is False

    @pytest.mark.parametrize("extraports,code", [
        ('<extraports state="closed"/>', "EXTRAPORTS_INVALID"),
        ('<extraports count="1"/>', "EXTRAPORTS_INVALID"),
        ('<extraports state="closed" count="many"/>', "EXTRAPORTS_INVALID"),
        ('<extraports state="" count="1"/>', "EXTRAPORTS_INVALID"),
    ])
    def test_t49_invalid_extraports(self, extraports, code):
        xml = variant(NOMINAL_XML, port_element=extraports)
        cert = certify_tcp_run(make_raw(stdout=xml), make_inv())
        assert code in local_codes(cert, "10.0.0.1")
        assert cert.coverage_certified is False

    def test_t50_n10_substring_only_is_no_contradiction(self):
        xml = variant(
            NOMINAL_XML,
            root_tag='<nmaprun scanner="nmap" version="7.95" xmloutputversion="1.05" args="nmap -p 443 host-sS.example">',
        )
        cert = certify_tcp_run(make_raw(stdout=xml), make_inv())
        assert "ARGS_CONTRADICTION" not in global_codes(cert)
        assert cert.coverage_certified is True

    def test_t50_n10_syn_invocation_contradicted_by_exact_sT(self):
        xml = variant(
            NOMINAL_XML,
            scaninfo_line='<scaninfo type="syn" protocol="tcp" numservices="1" services="443"/>',
            root_tag='<nmaprun scanner="nmap" version="7.95" xmloutputversion="1.05" args="nmap -sT -p 443 10.0.0.1">',
        )
        cert = certify_tcp_run(make_raw(stdout=xml), make_inv(technique=Technique.TCP_SYN))
        assert "ARGS_CONTRADICTION" in global_codes(cert)
        assert cert.coverage_certified is False

    def test_t51_n11_certificate_mapping_cannot_be_mutated(self):
        cert = certify_tcp_run(make_raw(stdout=NOMINAL_XML), make_inv())
        assert isinstance(cert.per_target, MappingProxyType)
        with pytest.raises(TypeError):
            cert.per_target["10.0.0.9"] = TargetCoverage(TargetPresence.UP, True)
        assert isinstance(cert.degradation, tuple)
        with pytest.raises(dataclasses.FrozenInstanceError):
            cert.degradation = (CertificationDefect("X", None),)

    def test_g1_unicode_digit_numservices_is_not_a_number(self):
        xml = variant(NOMINAL_XML,
                      scaninfo_line='<scaninfo type="connect" protocol="tcp" numservices="٤" services="443"/>')
        cert = certify_tcp_run(make_raw(stdout=xml), make_inv())
        assert "SCANINFO_NUMSERVICES_INVALID" in global_codes(cert)
        assert cert.coverage_certified is False
        assert cert.per_target["10.0.0.1"].certified is False

    def test_g1_parse_int_attr_rejects_non_ascii_and_out_of_bounds(self):
        import xml.etree.ElementTree as ET
        good = ET.fromstring('<e a="42" b=" 7 " c="0" d="65536"/>')
        assert _cert_parse_int_attr(good, "a", minimum=0) == 42
        assert _cert_parse_int_attr(good, "b", minimum=0) == 7
        assert _cert_parse_int_attr(good, "c", minimum=0, maximum=10) == 0
        assert _cert_parse_int_attr(good, "d", minimum=0, maximum=65535) is None
        bad = ET.fromstring('<e a="٤٢" b="²" c="-5" d="1.5" e=""/>')
        for attr in ("a", "b", "c", "d", "e", "missing"):
            assert _cert_parse_int_attr(bad, attr, minimum=0) is None
        assert _cert_parse_int_attr(good, "c", minimum=1) is None  # borne basse

    @pytest.mark.parametrize("state_xml", [
        '<state state="closed" reason="conn-refused"/>',
        '<state state="closed" reason_ttl="0"/>',
        '<state state="closed" reason="" reason_ttl="0"/>',
        '<state state="closed" reason="conn-refused" reason_ttl=""/>',
        '<state state="" reason="conn-refused" reason_ttl="0"/>',
    ])
    def test_g2_missing_or_empty_state_attributes_rejected(self, state_xml):
        xml = variant(NOMINAL_XML, state_line=state_xml)
        cert = certify_tcp_run(make_raw(stdout=xml), make_inv())
        assert "PORT_STATE_INCOMPLETE" in local_codes(cert, "10.0.0.1")
        assert cert.per_target["10.0.0.1"].certified is False

    def test_g2_reason_ttl_zero_stays_valid(self):
        # NOMINAL_XML porte reason_ttl="0" et certifie : "0" reste valide.
        cert = certify_tcp_run(make_raw(stdout=NOMINAL_XML), make_inv())
        assert cert.coverage_certified is True

    def test_g3_cancelled_with_nonzero_returncode_stays_cancelled(self):
        cert = certify_tcp_run(
            make_raw(stdout=NOMINAL_XML, returncode=1, cancelled=True), make_inv())
        assert cert.completeness == Completeness.CANCELLED
        assert cert.coverage_certified is False
        assert cert.process_finished is False

    def test_g3_cancelled_without_returncode_does_not_become_unknown(self):
        cert = certify_tcp_run(
            make_raw(stdout=NOMINAL_XML, returncode=None, cancelled=True), make_inv())
        assert cert.completeness == Completeness.CANCELLED
        assert "RC_UNKNOWN" not in global_codes(cert)


# ---------------------------------------------------------------------------
# Lot 2 — corrections post-review (MINOR-01, MINOR-02)
# ---------------------------------------------------------------------------

BIG_DIGITS = "9" * 5000  # > limite int() de l'interpréteur (4300 chiffres)


class TestCertifyTcpRunHostileIntegers:
    """MINOR-01 : aucun XML hostile/corrompu à entiers surlongs ne doit
    provoquer de ValueError inattendu ; le certificat reste dégradé."""

    def test_parse_int_attr_overlong_returns_none_without_raising(self):
        import xml.etree.ElementTree as ET
        e = ET.fromstring('<e a="%s" b="%s"/>' % (BIG_DIGITS, "0" * 5000 + "7"))
        assert _cert_parse_int_attr(e, "a", minimum=0) is None
        assert _cert_parse_int_attr(e, "b", minimum=0) is None
        # Bornes connues : la longueur est validée avant conversion.
        assert _cert_parse_int_attr(ET.fromstring('<e a="65535"/>'), "a", maximum=65535) == 65535
        assert _cert_parse_int_attr(ET.fromstring('<e a="100000"/>'), "a", maximum=65535) is None
        assert _cert_parse_int_attr(ET.fromstring('<e a="65536"/>'), "a", maximum=65535) is None

    def test_scope_port_count_overlong_is_zero_without_raising(self):
        assert _cert_scope_port_count("1-" + BIG_DIGITS) == 0
        assert _cert_scope_port_count("443") == 1
        assert _cert_scope_port_count(None) == 0

    def test_numservices_overlong_digits(self):
        xml = variant(
            NOMINAL_XML,
            scaninfo_line='<scaninfo type="connect" protocol="tcp" numservices="%s" services="443"/>' % BIG_DIGITS,
        )
        cert = certify_tcp_run(make_raw(stdout=xml), make_inv())
        assert "SCANINFO_NUMSERVICES_INVALID" in global_codes(cert)
        assert cert.coverage_certified is False
        assert cert.per_target["10.0.0.1"].certified is False

    def test_hosts_counters_overlong_digits(self):
        xml = variant(NOMINAL_XML, hosts='<hosts up="1" down="0" total="%s"/>' % BIG_DIGITS)
        cert = certify_tcp_run(make_raw(stdout=xml), make_inv())
        assert "RUNSTATS_HOSTS_INCONSISTENT" in global_codes(cert)
        assert cert.coverage_certified is False

    def test_extraports_count_overlong_digits(self):
        xml = variant(NOMINAL_XML, port_element='<extraports state="closed" count="%s"/>' % BIG_DIGITS)
        cert = certify_tcp_run(make_raw(stdout=xml), make_inv())
        assert "EXTRAPORTS_INVALID" in local_codes(cert, "10.0.0.1")
        assert cert.coverage_certified is False

    def test_portid_overlong_digits(self):
        xml = variant(
            NOMINAL_XML,
            port_element='<port protocol="tcp" portid="%s">\n          <state state="closed" reason="r" reason_ttl="0"/>\n        </port>' % BIG_DIGITS,
        )
        cert = certify_tcp_run(make_raw(stdout=xml), make_inv())
        assert "PORT_ID_INVALID" in local_codes(cert, "10.0.0.1")
        assert cert.coverage_certified is False

    def test_services_overlong_digits(self):
        xml = variant(
            NOMINAL_XML,
            scaninfo_line='<scaninfo type="connect" protocol="tcp" numservices="1" services="1-%s"/>' % BIG_DIGITS,
        )
        cert = certify_tcp_run(make_raw(stdout=xml), make_inv())
        assert "SCOPE_SERVICES_INVALID" in global_codes(cert)
        assert cert.coverage_certified is False

    def test_overlong_values_keep_valid_runs_working(self):
        # La valeur valide nominale continue de certifier (T01) même avec la
        # garde de longueur en place.
        cert = certify_tcp_run(make_raw(stdout=NOMINAL_XML), make_inv())
        assert cert.coverage_certified is True
        assert cert.completeness == Completeness.COMPLETE


class TestCertifyTcpRunCoverageGaps:
    """MINOR-02 : branches insuffisamment couvertes."""

    def test_m02_01_scaninfo_missing(self):
        xml = NOMINAL_XML.replace(
            '  <scaninfo type="connect" protocol="tcp" numservices="1" services="443"/>\n', '')
        assert "<scaninfo" not in xml
        cert = certify_tcp_run(make_raw(stdout=xml), make_inv())
        assert "SCANINFO_MISSING" in global_codes(cert)
        assert cert.process_finished is True
        assert cert.coverage_certified is False
        cov = cert.per_target["10.0.0.1"]
        assert cov.presence == TargetPresence.UP
        assert cov.certified is False
        assert "GLOBAL_DEFECT_PRESENT" in {d.code for d in cov.defects}
        assert cert.completeness == Completeness.INCOMPLETE

    def test_m02_02_target_ambiguous_across_hosts(self):
        # Adresse 10.0.0.1 présente dans deux éléments <host> distincts.
        xml = TWO_HOSTS_XML.replace('<address addr="10.0.0.2" addrtype="ipv4"/>',
                                    '<address addr="10.0.0.1" addrtype="ipv4"/>')
        cert = certify_tcp_run(make_raw(stdout=xml), make_inv())
        cov = cert.per_target["10.0.0.1"]
        assert cov.presence == TargetPresence.AMBIGUOUS
        assert cov.certified is False
        assert {d.code for d in cov.defects} == {"TARGET_AMBIGUOUS"}
        assert cert.coverage_certified is False
        assert cert.completeness == Completeness.INCOMPLETE

    def test_m02_03_target_ambiguous_within_single_host(self):
        xml = variant(
            NOMINAL_XML,
            address=('<address addr="10.0.0.1" addrtype="ipv4"/>\n'
                     '    <address addr="10.0.0.1" addrtype="ipv4"/>'),
        )
        cert = certify_tcp_run(make_raw(stdout=xml), make_inv())
        cov = cert.per_target["10.0.0.1"]
        assert cov.presence == TargetPresence.AMBIGUOUS
        assert cov.certified is False
        assert {d.code for d in cov.defects} == {"TARGET_AMBIGUOUS"}
        assert cert.coverage_certified is False

    def test_m02_04_target_timedout(self):
        xml = NOMINAL_XML.replace(
            '<host>\n    <status state="up"',
            '<host timedout="true">\n    <status state="up"')
        cert = certify_tcp_run(make_raw(stdout=xml), make_inv())
        cov = cert.per_target["10.0.0.1"]
        assert cov.presence == TargetPresence.UP
        assert "TARGET_TIMEDOUT" in {d.code for d in cov.defects}
        assert cov.certified is False
        assert cert.coverage_certified is False
        assert cert.completeness == Completeness.INCOMPLETE

    def test_m02_05_up_host_without_ports_element(self):
        xml = NOMINAL_XML.replace('    <ports>\n      <port protocol="tcp" portid="443">\n        <state state="closed" reason="conn-refused" reason_ttl="0"/>\n      </port>\n    </ports>\n', '')
        assert "<ports>" not in xml
        cert = certify_tcp_run(make_raw(stdout=xml), make_inv())
        cov = cert.per_target["10.0.0.1"]
        assert cov.presence == TargetPresence.UP
        assert "PORT_COUNT_INSUFFICIENT" in {d.code for d in cov.defects}
        assert cov.certified is False
        assert cert.coverage_certified is False

    def test_m02_06_args_with_valid_quotes(self):
        xml = variant(
            NOMINAL_XML,
            root_tag='<nmaprun scanner="nmap" version="7.95" xmloutputversion="1.05" args="nmap -p &quot;443&quot; 10.0.0.1">',
        )
        cert = certify_tcp_run(make_raw(stdout=xml), make_inv())
        assert "ARGS_CONTRADICTION" not in global_codes(cert)
        assert cert.coverage_certified is True

    def test_m02_07_args_with_malformed_quotes(self):
        xml = variant(
            NOMINAL_XML,
            root_tag='<nmaprun scanner="nmap" version="7.95" xmloutputversion="1.05" args="nmap -p &quot;443 10.0.0.1">',
        )
        # Tokenisation impossible : aucun défaut déduit, aucune exception.
        cert = certify_tcp_run(make_raw(stdout=xml), make_inv())
        assert "ARGS_CONTRADICTION" not in global_codes(cert)
        assert cert.coverage_certified is True
        assert cert.per_target["10.0.0.1"].certified is True


# ---------------------------------------------------------------------------
# Lot 2 — correction finale : garde active même limite Python désactivée
# (sys.get_int_max_str_digits() == 0)
# ---------------------------------------------------------------------------


class TestCertifyTcpRunIntLimitDisabled:
    """Régression réelle : interpréteur relancé avec -X int_max_str_digits=0."""

    REGRESSION_SCRIPT = (
        "import sys\n"
        "assert sys.get_int_max_str_digits() == 0, 'interpreter limit must be disabled'\n"
        "from core.process_control import RawNmapResult\n"
        "from core.scan_context import (\n"
        "    Completeness, InvocationEvidence, PortProtocol, Technique,\n"
        "    certify_tcp_run,\n"
        ")\n"
        "XML = '<nmaprun scanner=\"nmap\" version=\"7.95\" xmloutputversion=\"1.05\">'\n"
        "XML += '<scaninfo type=\"connect\" protocol=\"tcp\" numservices=\"1\" services=\"443\"/>'\n"
        "XML += '<host><status state=\"up\" reason=\"user-set\" reason_ttl=\"0\"/>'\n"
        "XML += '<address addr=\"10.0.0.1\" addrtype=\"ipv4\"/><ports>'\n"
        "XML += '<port protocol=\"tcp\" portid=\"443\"><state state=\"closed\" reason=\"conn-refused\" reason_ttl=\"0\"/></port>'\n"
        "XML += '</ports></host>'\n"
        "XML += '<runstats><finished time=\"1748476800\" elapsed=\"0.01\" exit=\"success\"/>'\n"
        "XML += '<hosts up=\"1\" down=\"0\" total=\"1\"/></runstats></nmaprun>'\n"
        "inv = InvocationEvidence(\n"
        "    technique=Technique.TCP_CONNECT, protocol=PortProtocol.TCP,\n"
        "    requested_scope='443', requested_targets=('10.0.0.1',),\n"
        ")\n"
        "def raw(s):\n"
        "    return RawNmapResult(\n"
        "        argv_redacted=('nmap',), returncode=0, stdout=s, stderr_redacted='',\n"
        "        timed_out=False, cancelled=False, launch_error=None, duration=0.1,\n"
        "    )\n"
        "# XML nominal : toujours certifiable malgré la limite désactivée\n"
        "cert = certify_tcp_run(raw(XML), inv)\n"
        "assert cert.coverage_certified is True, cert\n"
        "assert cert.completeness == Completeness.COMPLETE\n"
        "assert cert.per_target['10.0.0.1'].certified is True\n"
        "# Entier surlong : toujours rejeté, sans exception inattendue\n"
        "big = '9' * 5000\n"
        "cert2 = certify_tcp_run(raw(XML.replace('numservices=\"1\"', 'numservices=\"%s\"' % big)), inv)\n"
        "assert cert2.coverage_certified is False\n"
        "assert 'SCANINFO_NUMSERVICES_INVALID' in {d.code for d in cert2.degradation}, cert2.degradation\n"
        "print('REGRESSION_OK')\n"
    )

    def test_int_max_str_digits_disabled_regression(self):
        if sys.version_info < (3, 11):
            pytest.skip("-X int_max_str_digits requires Python 3.11+")
        repo_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        proc = subprocess.run(
            [sys.executable, "-X", "int_max_str_digits=0", "-c", self.REGRESSION_SCRIPT],
            capture_output=True, text=True, cwd=repo_root, timeout=120,
        )
        assert proc.returncode == 0, proc.stdout + proc.stderr
        assert "REGRESSION_OK" in proc.stdout
