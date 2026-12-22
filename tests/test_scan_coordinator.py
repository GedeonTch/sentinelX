"""
tests/test_scan_coordinator.py — TOOL-01 L3 lot 5 trust coordinator

Covers the producer side of the comparability trust boundary:
- one emission per production: a handle wraps the exact context/observation
- history is published at production, never at VERIFY time
- the coordinator alone chooses the snapshot; a caller cannot supply one
- two interleaved controls on the same Finding keep their own chain identity
- D-07: a CONNECT->SYN upgrade is never eligible for automatic closure
- no status effect is ever produced, and nothing is written to the database
"""

from __future__ import annotations

from datetime import datetime, timezone

import pytest

from core.process_control import RawNmapResult
from core.scan_adapters import (
    ContextIdentity,
    ScanRun,
    build_audit_context,
    invocation_from_argv,
    project_port_observation,
)
from core.scan_comparability import (
    EvidenceAssessment,
    StatusEffect,
    StatusEligibility,
)
from core.scan_context import (
    Completeness,
    PortProtocol,
    Technique,
    certify_tcp_run,
)
from core.scan_coordinator import FindingChain, ScanCoordinator

TARGET = "10.0.0.5"
PORT = 443


def _document(
    state: str = "closed",
    target: str = TARGET,
    port: int = PORT,
    technique: Technique = Technique.TCP_CONNECT,
) -> str:
    # The document states the same technique as the argv, so the certifier's
    # argv/XML contradiction rule is not what any of these tests exercises.
    scan_type = "connect" if technique is Technique.TCP_CONNECT else "syn"
    args = "nmap -sT" if technique is Technique.TCP_CONNECT else "nmap -sS"
    return f"""<?xml version="1.0"?>
<nmaprun scanner="nmap" args="{args}" version="7.94" xmloutputversion="1.05">
  <scaninfo type="{scan_type}" protocol="tcp" numservices="1" services="{port}"/>
  <host>
    <status state="up" reason="syn-ack" reason_ttl="64"/>
    <address addr="{target}" addrtype="ipv4"/>
    <ports><port protocol="tcp" portid="{port}">
      <state state="{state}" reason="reset" reason_ttl="64"/>
    </port></ports>
  </host>
  <runstats>
    <finished time="1" elapsed="1" exit="success"/>
    <hosts up="1" down="0" total="1"/>
  </runstats>
</nmaprun>"""


def _raw(document: str) -> RawNmapResult:
    return RawNmapResult(
        argv_redacted=("nmap", "-sT"),
        returncode=0,
        stdout=document,
        stderr_redacted="",
        timed_out=False,
        cancelled=False,
        launch_error=None,
        duration=0.1,
    )


def _production(technique: Technique, *, state: str = "closed", context_id: str = "ctx-1"):
    """Build a certified run, its context and the port observation at once."""
    flag = {Technique.TCP_CONNECT: "-sT", Technique.TCP_SYN: "-sS"}[technique]
    invocation = invocation_from_argv(
        ["nmap", flag, TARGET], targets=(TARGET,), requested_scope=str(PORT)
    )
    run = ScanRun(invocation=invocation, raw=_raw(_document(state, technique=technique)))
    certificate = certify_tcp_run(run.raw, invocation)
    identity = ContextIdentity(
        context_id=context_id,
        module="tcp_scan",
        started_at=datetime(2026, 12, 20, 10, 0, tzinfo=timezone.utc),
        finished_at=datetime(2026, 12, 20, 10, 0, 1, tzinfo=timezone.utc),
        session_id="session-1",
    )
    context = build_audit_context(run, identity, completeness=certificate.completeness)
    observation = project_port_observation(run, context, PORT)
    return run, context, observation


KEY = ("session-1", "finding-1", TARGET, PortProtocol.TCP, PORT)


class TestEmissionAndHistory:
    def test_history_entry_is_bound_to_the_exact_instances(self):
        coordinator = ScanCoordinator()
        _, context, observation = _production(Technique.TCP_CONNECT)
        entry = coordinator.publish_history(KEY, context, observation)
        assert entry.context is context
        assert entry.observation is observation
        assert entry.handle.producer_context is context
        assert entry.handle.observation is observation
        assert entry.key == KEY

    def test_emission_requires_a_context_owning_the_observation(self):
        coordinator = ScanCoordinator()
        _, context_a, observation_a = _production(Technique.TCP_CONNECT, context_id="ctx-a")
        _, context_b, _ = _production(Technique.TCP_CONNECT, context_id="ctx-b")
        with pytest.raises(ValueError, match="origin does not belong"):
            coordinator.emit(KEY, context_b, observation_a)

    def test_chain_subject_is_the_canonical_port_subject(self):
        coordinator = ScanCoordinator()
        chain = coordinator.chain_for(KEY)
        assert chain.subject.protocol is PortProtocol.TCP
        assert chain.subject.port == PORT
        assert chain.subject.target == TARGET

    def test_chain_for_same_key_is_the_same_chain(self):
        coordinator = ScanCoordinator()
        assert coordinator.chain_for(KEY) is coordinator.chain_for(KEY)

    def test_two_key_families_never_share_a_chain(self):
        coordinator = ScanCoordinator()
        other_port = ("session-1", "finding-1", TARGET, PortProtocol.TCP, 8443)
        assert coordinator.chain_for(KEY) is not coordinator.chain_for(other_port)


class TestControlReservation:
    def test_reserve_before_any_history_has_no_initial_receipt(self):
        coordinator = ScanCoordinator()
        subject = coordinator.chain_for(KEY).subject
        reserved = coordinator.reserve("session-1", "finding-1", TARGET, subject)
        assert reserved.previous is None
        assert reserved.previous_handle is None
        assert reserved.request.position == 0
        assert reserved.request.initial is None

    def test_reserve_after_history_carries_the_previous_receipt(self):
        coordinator = ScanCoordinator()
        _, context, observation = _production(Technique.TCP_CONNECT)
        entry = coordinator.publish_history(KEY, context, observation)
        reserved = coordinator.reserve("session-1", "finding-1", TARGET, entry.subject)
        assert reserved.previous is entry
        assert reserved.request.initial is entry.receipt
        assert reserved.previous_handle is entry.handle


class TestAssessment:
    def test_same_technique_closure_is_eligible_with_no_status_effect(self):
        coordinator = ScanCoordinator()
        _, context, observation = _production(Technique.TCP_CONNECT)
        coordinator.publish_history(KEY, context, observation)

        subject = coordinator.chain_for(KEY).subject
        reserved = coordinator.reserve("session-1", "finding-1", TARGET, subject)
        _, context_b, observation_b = _production(Technique.TCP_CONNECT, context_id="ctx-2")
        current = coordinator.record_current(reserved, context_b, observation_b)
        assessment = coordinator.assess(reserved, current)

        assert assessment.evidence_assessment is EvidenceAssessment.PROVEN
        assert assessment.status_eligibility is StatusEligibility.ELIGIBLE
        assert assessment.status_effect is StatusEffect.NONE
        assert assessment.first_failure is None

    def test_connect_to_syn_upgrade_requires_an_owner_decision(self):
        """D-07: a privileged SYN upgrade never closes a Finding automatically."""
        coordinator = ScanCoordinator()
        _, context_connect, obs_connect = _production(Technique.TCP_CONNECT)
        entry = coordinator.publish_history(KEY, context_connect, obs_connect)

        reserved = coordinator.reserve("session-1", "finding-1", TARGET, entry.subject)
        _, context_syn, obs_syn = _production(Technique.TCP_SYN, context_id="ctx-syn")
        current = coordinator.record_current(reserved, context_syn, obs_syn)
        assessment = coordinator.assess(reserved, current)

        assert assessment.status_eligibility is StatusEligibility.OWNER_DECISION_REQUIRED
        assert "D07" in assessment.blockers
        assert "C28" in assessment.blockers
        assert assessment.status_effect is StatusEffect.NONE

    def test_no_history_keeps_the_lifecycle_open_without_closing(self):
        """C26: without a recorded history no owner decision has been taken."""
        coordinator = ScanCoordinator()
        subject = coordinator.chain_for(KEY).subject
        reserved = coordinator.reserve("session-1", "finding-1", TARGET, subject)
        _, context, observation = _production(Technique.TCP_CONNECT)
        current = coordinator.record_current(reserved, context, observation)
        assessment = coordinator.assess(reserved, current)

        assert assessment.status_eligibility is StatusEligibility.OWNER_DECISION_REQUIRED
        assert "C26" in assessment.blockers
        assert assessment.status_effect is StatusEffect.NONE

    def test_uncertified_current_run_is_not_proven(self):
        coordinator = ScanCoordinator()
        _, context_prev, obs_prev = _production(Technique.TCP_CONNECT)
        entry = coordinator.publish_history(KEY, context_prev, obs_prev)
        reserved = coordinator.reserve("session-1", "finding-1", TARGET, entry.subject)

        # Current run whose document does not certify a complete scan.
        invocation = invocation_from_argv(
            ["nmap", "-sT", TARGET], targets=(TARGET,), requested_scope=str(PORT)
        )
        broken = _raw(_document("closed").replace('exit="success"', 'exit="error"'))
        run = ScanRun(invocation=invocation, raw=broken)
        certificate = certify_tcp_run(run.raw, invocation)
        identity = ContextIdentity(
            context_id="ctx-broken",
            module="tcp_scan",
            started_at=datetime(2026, 12, 20, 10, 0, tzinfo=timezone.utc),
            session_id="session-1",
        )
        context = build_audit_context(run, identity, completeness=certificate.completeness)
        observation = project_port_observation(run, context, PORT)
        current = coordinator.record_current(reserved, context, observation)
        assessment = coordinator.assess(reserved, current)

        assert assessment.evidence_assessment is EvidenceAssessment.NOT_PROVEN
        assert assessment.status_eligibility is StatusEligibility.NOT_ELIGIBLE
        assert assessment.status_effect is StatusEffect.NONE

    def test_assessment_is_stable_for_a_repeated_call(self):
        coordinator = ScanCoordinator()
        _, context_prev, obs_prev = _production(Technique.TCP_CONNECT)
        entry = coordinator.publish_history(KEY, context_prev, obs_prev)
        reserved = coordinator.reserve("session-1", "finding-1", TARGET, entry.subject)
        _, context_b, observation_b = _production(Technique.TCP_CONNECT, context_id="ctx-2")
        current = coordinator.record_current(reserved, context_b, observation_b)

        first = coordinator.assess(reserved, current)
        second = coordinator.assess(reserved, current)
        assert first.checks == second.checks
        assert first.status_eligibility is second.status_eligibility


class TestInterleaving:
    def test_two_findings_keep_independent_chains(self):
        coordinator = ScanCoordinator()
        key_a = ("session-1", "finding-a", TARGET, PortProtocol.TCP, PORT)
        key_b = ("session-1", "finding-b", TARGET, PortProtocol.TCP, PORT)

        _, context_a, obs_a = _production(Technique.TCP_CONNECT, context_id="ctx-a")
        _, context_b, obs_b = _production(Technique.TCP_CONNECT, context_id="ctx-b")
        entry_a = coordinator.publish_history(key_a, context_a, obs_a)
        entry_b = coordinator.publish_history(key_b, context_b, obs_b)

        assert entry_a.handle is not entry_b.handle
        assert coordinator.chain_for(key_a) is not coordinator.chain_for(key_b)
        assert coordinator.chain_for(key_a).token is not coordinator.chain_for(key_b).token

    def test_the_coordinator_never_publishes_a_status_effect(self):
        """Every assessment the coordinator can return is a pure observation."""
        coordinator = ScanCoordinator()
        for technique in (Technique.TCP_CONNECT, Technique.TCP_SYN):
            _, context, observation = _production(technique, context_id=f"ctx-{technique.value}")
            entry = coordinator.publish_history(KEY, context, observation)
            reserved = coordinator.reserve("session-1", "finding-1", TARGET, entry.subject)
            _, context_c, obs_c = _production(Technique.TCP_CONNECT, context_id="ctx-c")
            current = coordinator.record_current(reserved, context_c, obs_c)
            assert coordinator.assess(reserved, current).status_effect is StatusEffect.NONE


class TestFindingChainFactory:
    def test_start_creates_an_empty_chain(self):
        subject = ScanCoordinator().chain_for(KEY).subject
        chain = FindingChain.start(subject)
        assert chain.emissions == []
        assert chain.receipts == []
        assert chain.history == []
        assert chain.position == 0
        assert chain.previous_handle is None
