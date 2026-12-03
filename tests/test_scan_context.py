"""
tests/test_scan_context.py — Unit tests for core/scan_context.py (TOOL-01 L3 lot 1)

Strategy:
- ZERO real network calls, ZERO I/O, ZERO persistence
- Pure construction/validation tests: enums, immutable types, invariants I1–I8,
  scope normalization/membership, TargetCoverage invariants, origin/context match
"""

import dataclasses
from datetime import datetime, timezone
from types import MappingProxyType

import pytest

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
    MatchValue,
    ObservationOrigin,
    OsOutcome,
    PortObservation,
    PortProtocol,
    PortSubject,
    ScanContextBase,
    SentinelCycleContext,
    ScopeRelation,
    StateOrigin,
    TargetCoverage,
    TargetPresence,
    Technique,
    TechniqueRelation,
    ObservedPortState,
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
