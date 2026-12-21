"""
tests/test_verify_lot3.py — SCAN-01 Lot 3: D-2 closure proof, D-6 identity and
CVE recalculation, plus the permanent s11/s14/s15/B02/B07/B08/B09/INV-1..3
oracles.

No real network or lab is used: controls are replaced at the scanner boundary,
while certification, knowledge-base lookup, scoring, persistence and VERIFY
orchestration stay real.
"""

from pathlib import Path
from unittest.mock import patch

import pytest
from typer.testing import CliRunner

import core.database as db
from cli import _finding_fingerprint, _run_verify, _verify_control, app
from core.finding import (
    Category,
    Confidence,
    Evidence,
    Explanation,
    Finding,
    FindingStatus,
    Severity,
)
from core.scan_context import (
    Attribution,
    Completeness,
    ObservedPortState,
    PortProtocol,
    StateOrigin,
)
from core.scan_phase import PortPhaseState, ScanPhaseResult
from detect.tcp_scan import TcpPortScanResult
from detect.udp_scan import UDP_COMPLETENESS_UNAVAILABLE_MESSAGE, UdpScanFindings

SESSION = "verify-lot3-session"
TARGET = "192.168.10.10"
runner = CliRunner()


@pytest.fixture(autouse=True)
def isolated_db(tmp_path: Path, monkeypatch):
    monkeypatch.setattr(db, "get_db_path", lambda session_id: tmp_path / f"{session_id}.db")
    db.init_db(SESSION)
    db.save_session(SESSION, target="192.168.10.0/24", profile="normal")


def make_finding(
    *,
    module="tcp_scan",
    port=22,
    service="ssh",
    version="",
    status=FindingStatus.OPEN,
    severity=Severity.INFO,
    cvss_score=None,
    cve_refs=None,
    explanation=None,
    evidence=None,
    remediation_cmd="",
):
    return Finding(
        session_id=SESSION,
        module=module,
        target_ip=TARGET,
        target_port=port,
        target_service=service,
        service_version=version,
        category=Category.SERVICE if module in ("tcp_scan", "udp_scan") else Category.CONFIG,
        severity=severity,
        confidence=Confidence.CONFIRMED,
        evidence=evidence or Evidence(raw="fresh fragment", command="nmap -sV"),
        explanation=explanation,
        cve_refs=list(cve_refs or []),
        cvss_score=cvss_score,
        remediation_cmd=remediation_cmd,
        status=status,
    )


def _phase_result(
    port,
    state,
    *,
    protocol=PortProtocol.TCP,
    completeness=Completeness.COMPLETE,
    origin=StateOrigin.EXPLICIT_PORT_ELEMENT,
    attribution=Attribution.ATTRIBUTED,
    target=TARGET,
    scope="__port__",
    port_states=None,
    run_ref="fresh-run",
):
    if port_states is None:
        port_states = {
            port: PortPhaseState(
                state=ObservedPortState(state),
                attribution=attribution,
                state_origin=origin,
            )
        }
    if scope == "__port__":
        scope = str(port)
    return ScanPhaseResult(
        protocol=protocol,
        target=target,
        completeness=completeness,
        process_rc=0,
        timed_out=False,
        cancelled=False,
        launch_error=None,
        port_states=port_states,
        findings=(),
        defects=(),
        run_ref=run_ref,
        invoked_argv=("nmap", "-sV", "-p", str(port), target),
        scope_signature=scope,
        phase="tcp_scan" if protocol is PortProtocol.TCP else "udp_scan",
    )


def _tcp_result(findings, states=None, phase_result=None):
    if states is None:
        states = {
            item.target_port: "open"
            for item in findings
            if item.target_port is not None
        }
    return TcpPortScanResult(
        findings=findings, states=states, phase_result=phase_result,
    )


# ---------------------------------------------------------------------------
# D-2 — s11 / INV-1 / INV-2: closure only on certified explicit CLOSED
# ---------------------------------------------------------------------------


def test_s11_complete_explicit_closed_run_verifies_port_finding():
    original = make_finding()
    db.save_finding(original)
    phase = _phase_result(22, "closed", run_ref="closed-run")

    with patch(
        "detect.tcp_scan.tcp_scan_port_state",
        return_value=_tcp_result([], {22: "closed"}, phase_result=phase),
    ):
        outcome = _run_verify(SESSION, original.id)

    stored = db.get_finding_by_id(SESSION, original.id)
    assert outcome["status"] == "SUCCESS"
    assert [item.id for item in outcome["verified"]] == [original.id]
    assert stored.status == FindingStatus.VERIFIED

    details = db.get_scan_run_details(SESSION)
    assert details is not None
    assert any(row["run_ref"] == "closed-run" for row in details)


def test_s11_cli_verify_reports_success_only_for_certified_closure():
    original = make_finding()
    db.save_finding(original)
    phase = _phase_result(22, "closed")

    with patch(
        "detect.tcp_scan.tcp_scan_port_state",
        return_value=_tcp_result([], {22: "closed"}, phase_result=phase),
    ):
        result = runner.invoke(
            app,
            ["findings", "rescan", "--session", SESSION, "--finding", original.id],
            input="y\n",
        )

    assert result.exit_code == 0
    assert "VERIFY: SUCCESS" in result.output
    assert "Findings VERIFIED: 1" in result.output
    assert db.get_finding_by_id(SESSION, original.id).status == FindingStatus.VERIFIED


def test_inv1_plain_closed_state_without_certificate_never_closes():
    original = make_finding()
    db.save_finding(original)

    with patch(
        "detect.tcp_scan.tcp_scan_port_state",
        return_value=_tcp_result([], {22: "closed"}),  # no phase_result
    ):
        outcome = _run_verify(SESSION, original.id)

    stored = db.get_finding_by_id(SESSION, original.id)
    assert outcome["status"] == "PARTIAL"
    assert outcome["verified"] == []
    assert outcome["inconclusive"][0].id == original.id
    assert stored.status == FindingStatus.OPEN


@pytest.mark.parametrize(
    "completeness",
    [
        Completeness.INCOMPLETE,
        Completeness.FAILED,
        Completeness.TIMEOUT,
        Completeness.CANCELLED,
        Completeness.UNKNOWN,
    ],
)
def test_d2_non_complete_run_never_closes(completeness):
    original = make_finding()
    db.save_finding(original)
    phase = _phase_result(22, "closed", completeness=completeness)

    with patch(
        "detect.tcp_scan.tcp_scan_port_state",
        return_value=_tcp_result([], {22: "closed"}, phase_result=phase),
    ):
        outcome = _run_verify(SESSION, original.id)

    assert outcome["status"] == "PARTIAL"
    assert outcome["verified"] == []
    assert db.get_finding_by_id(SESSION, original.id).status == FindingStatus.OPEN


def test_inv1_aggregate_state_never_closes():
    original = make_finding()
    db.save_finding(original)
    phase = _phase_result(
        22, "closed", origin=StateOrigin.EXTRA_PORTS_AGGREGATE,
    )

    with patch(
        "detect.tcp_scan.tcp_scan_port_state",
        return_value=_tcp_result([], {22: "closed"}, phase_result=phase),
    ):
        outcome = _run_verify(SESSION, original.id)

    assert outcome["status"] == "PARTIAL"
    assert outcome["verified"] == []
    assert db.get_finding_by_id(SESSION, original.id).status == FindingStatus.OPEN


def test_d2_unattributed_state_never_closes():
    original = make_finding()
    db.save_finding(original)
    phase = _phase_result(
        22,
        "closed",
        attribution=Attribution.AMBIGUOUS,
        origin=StateOrigin.EXTRA_PORTS_AGGREGATE,
    )

    with patch(
        "detect.tcp_scan.tcp_scan_port_state",
        return_value=_tcp_result([], {22: "closed"}, phase_result=phase),
    ):
        outcome = _run_verify(SESSION, original.id)

    assert outcome["status"] == "PARTIAL"
    assert outcome["verified"] == []
    assert db.get_finding_by_id(SESSION, original.id).status == FindingStatus.OPEN


def test_d2_out_of_scope_port_never_closes():
    original = make_finding(port=22)
    db.save_finding(original)
    # The proof is complete and explicit, but the effective scope is port 23.
    phase = _phase_result(22, "closed", scope="23")

    with patch(
        "detect.tcp_scan.tcp_scan_port_state",
        return_value=_tcp_result([], {22: "closed"}, phase_result=phase),
    ):
        outcome = _run_verify(SESSION, original.id)

    assert outcome["status"] == "PARTIAL"
    assert db.get_finding_by_id(SESSION, original.id).status == FindingStatus.OPEN


def test_d2_missing_scope_signature_never_closes():
    original = make_finding()
    db.save_finding(original)
    phase = _phase_result(22, "closed", scope=None)

    with patch(
        "detect.tcp_scan.tcp_scan_port_state",
        return_value=_tcp_result([], {22: "closed"}, phase_result=phase),
    ):
        outcome = _run_verify(SESSION, original.id)

    assert outcome["status"] == "PARTIAL"
    assert db.get_finding_by_id(SESSION, original.id).status == FindingStatus.OPEN


def test_d2_absent_port_state_never_closes():
    original = make_finding()
    db.save_finding(original)
    phase = _phase_result(22, "closed", port_states={})

    with patch(
        "detect.tcp_scan.tcp_scan_port_state",
        return_value=_tcp_result([], {22: "closed"}, phase_result=phase),
    ):
        outcome = _run_verify(SESSION, original.id)

    assert outcome["status"] == "PARTIAL"
    assert db.get_finding_by_id(SESSION, original.id).status == FindingStatus.OPEN


def test_d2_wrong_target_never_closes():
    original = make_finding()
    db.save_finding(original)
    phase = _phase_result(22, "closed", target="192.168.10.99")

    with patch(
        "detect.tcp_scan.tcp_scan_port_state",
        return_value=_tcp_result([], {22: "closed"}, phase_result=phase),
    ):
        outcome = _run_verify(SESSION, original.id)

    assert outcome["status"] == "PARTIAL"
    assert db.get_finding_by_id(SESSION, original.id).status == FindingStatus.OPEN


def test_d2_tcp_finding_rejects_udp_proof():
    original = make_finding(module="tcp_scan", port=22)
    db.save_finding(original)
    phase = _phase_result(22, "closed", protocol=PortProtocol.UDP)

    with patch(
        "detect.tcp_scan.tcp_scan_port_state",
        return_value=_tcp_result([], {22: "closed"}, phase_result=phase),
    ):
        outcome = _run_verify(SESSION, original.id)

    assert outcome["status"] == "PARTIAL"
    assert db.get_finding_by_id(SESSION, original.id).status == FindingStatus.OPEN


def test_inv1_filtered_port_never_closes():
    original = make_finding()
    db.save_finding(original)
    phase = _phase_result(22, "filtered")

    with patch(
        "detect.tcp_scan.tcp_scan_port_state",
        return_value=_tcp_result([], {22: "filtered"}, phase_result=phase),
    ):
        outcome = _run_verify(SESSION, original.id)

    assert outcome["status"] == "PARTIAL"
    assert db.get_finding_by_id(SESSION, original.id).status == FindingStatus.OPEN


# ---------------------------------------------------------------------------
# D-2 — UDP: gate unavailable, no closure even on explicit CLOSED (B02/s14)
# ---------------------------------------------------------------------------


def test_udp_gate_message_is_preserved_verbatim():
    assert UDP_COMPLETENESS_UNAVAILABLE_MESSAGE == (
        "UDP scan finished — SCAN-01 gate unavailable; coverage not certified."
    )
    original = make_finding(module="udp_scan", port=161, service="snmp")
    with patch("detect.udp_scan.udp_scan", return_value=[]):
        outcome = _verify_control(original, db.get_session(SESSION))
    assert outcome["state"] == "SUCCESS"
    assert outcome["detail"] == UDP_COMPLETENESS_UNAVAILABLE_MESSAGE


def test_s14_b02_udp_open_or_filtered_keeps_finding_open_and_partial():
    original = make_finding(module="udp_scan", port=161, service="snmp")
    db.save_finding(original)
    phase = _phase_result(
        161,
        "open_or_filtered",
        protocol=PortProtocol.UDP,
        completeness=Completeness.INCOMPLETE,
    )

    with patch(
        "detect.udp_scan.udp_scan",
        return_value=UdpScanFindings(
            [], {161: "open|filtered"}, phase_result=phase,
        ),
    ):
        outcome = _run_verify(SESSION, original.id)

    assert outcome["status"] == "PARTIAL"
    assert outcome["verified"] == []
    assert outcome["inconclusive"][0].id == original.id
    assert db.get_finding_by_id(SESSION, original.id).status == FindingStatus.OPEN


def test_s14_cli_udp_open_or_filtered_is_partial_not_verified():
    original = make_finding(module="udp_scan", port=161, service="snmp")
    db.save_finding(original)
    phase = _phase_result(
        161,
        "open_or_filtered",
        protocol=PortProtocol.UDP,
        completeness=Completeness.INCOMPLETE,
    )

    with patch(
        "detect.udp_scan.udp_scan",
        return_value=UdpScanFindings(
            [], {161: "open|filtered"}, phase_result=phase,
        ),
    ):
        result = runner.invoke(
            app,
            ["findings", "rescan", "--session", SESSION, "--finding", original.id],
            input="y\n",
        )

    assert result.exit_code == 0
    assert "VERIFY: PARTIAL" in result.output
    assert "Findings VERIFIED: 0" in result.output
    assert db.get_finding_by_id(SESSION, original.id).status == FindingStatus.OPEN


def test_udp_explicit_closed_run_still_cannot_close():
    original = make_finding(module="udp_scan", port=161, service="snmp")
    db.save_finding(original)
    # Even a crafted COMPLETE UDP proof with an explicit CLOSED element must
    # not close: D-3 leaves the UDP completeness gate unavailable.
    phase = _phase_result(
        161,
        "closed",
        protocol=PortProtocol.UDP,
        completeness=Completeness.COMPLETE,
    )

    with patch(
        "detect.udp_scan.udp_scan",
        return_value=UdpScanFindings([], {161: "closed"}, phase_result=phase),
    ):
        outcome = _run_verify(SESSION, original.id)

    assert outcome["status"] == "PARTIAL"
    assert outcome["verified"] == []
    assert db.get_finding_by_id(SESSION, original.id).status == FindingStatus.OPEN


def test_inv3_open_or_filtered_udp_never_concludes_either_way():
    original = make_finding(module="udp_scan", port=161, service="snmp")
    db.save_finding(original)
    current = make_finding(module="udp_scan", port=161, service="snmp")
    phase = _phase_result(
        161,
        "open_or_filtered",
        protocol=PortProtocol.UDP,
        completeness=Completeness.INCOMPLETE,
    )

    with patch(
        "detect.udp_scan.udp_scan",
        return_value=UdpScanFindings(
            [current], {161: "open|filtered"}, phase_result=phase,
        ),
    ):
        outcome = _run_verify(SESSION, original.id)

    # A present Finding stays present; the uncertain state never closes it.
    assert outcome["status"] == "SUCCESS"
    assert db.get_finding_by_id(SESSION, original.id).status == FindingStatus.OPEN


# ---------------------------------------------------------------------------
# D-6 — s15/B07/B09: identity by port, fresh service/version, CVE recalculation
# ---------------------------------------------------------------------------


def test_b08_fingerprint_ignores_service_and_version_but_not_module_or_port():
    session = db.get_session(SESSION)
    ssh = make_finding(service="ssh", version="OpenSSH 7.4")
    http = make_finding(service="http", version="Apache httpd 2.4.49")
    udp = make_finding(module="udp_scan", port=22, service="ssh")

    assert _finding_fingerprint(ssh, session) == _finding_fingerprint(http, session)
    assert _finding_fingerprint(ssh, session) != _finding_fingerprint(udp, session)
    assert _finding_fingerprint(ssh, session) != _finding_fingerprint(
        make_finding(port=23, service="ssh"), session,
    )


def test_non_port_fingerprint_keeps_the_historic_service_identity():
    session = db.get_session(SESSION)
    first = make_finding(module="device_fingerprint", port=None, service="linux")
    second = make_finding(module="device_fingerprint", port=None, service="windows")
    assert _finding_fingerprint(first, session) != _finding_fingerprint(second, session)


def test_b08_service_change_on_the_same_port_updates_one_finding():
    original = make_finding(
        service="ssh",
        version="OpenSSH 7.4",
        severity=Severity.HIGH,
        cvss_score=7.8,
        cve_refs=["CVE-2016-6515"],
        explanation=Explanation(what="old ssh", attack="old", defense="old"),
        remediation_cmd="disable ssh",
    )
    db.save_finding(original)
    fresh = make_finding(
        service="http",
        version="Apache httpd 2.4.49",
        evidence=Evidence(
            raw="fresh http fragment",
            command="nmap -sV -p 22 192.168.10.10",
            run_ref="fresh-run",
        ),
    )

    with patch(
        "detect.tcp_scan.tcp_scan_port_state",
        return_value=_tcp_result([fresh], {22: "open"}, phase_result=_phase_result(22, "open")),
    ):
        outcome = _run_verify(SESSION, original.id)

    stored = db.get_findings(SESSION)
    assert outcome["status"] == "SUCCESS"
    assert outcome["verified"] == []
    assert outcome["new"] == []
    assert len(stored) == 1
    assert stored[0].id == original.id
    assert stored[0].status == FindingStatus.OPEN
    assert stored[0].target_service == "http"
    assert stored[0].service_version == "Apache httpd 2.4.49"
    assert "CVE-2016-6515" not in stored[0].cve_refs
    assert "CVE-2021-41773" in stored[0].cve_refs
    assert stored[0].severity == Severity.CRITICAL
    assert stored[0].remediation_cmd == ""


def test_s15_b07_b09_fresh_version_without_kb_match_drops_old_cves():
    original = make_finding(
        service="ssh",
        version="OpenSSH 7.4",
        severity=Severity.CRITICAL,
        cvss_score=9.8,
        cve_refs=["CVE-OLD-0001"],
        explanation=Explanation(what="old", attack="old", defense="old"),
        evidence=Evidence(
            raw="old proof fragment",
            command="nmap -sV -p 22 old",
            run_ref="old-run",
        ),
    )
    db.save_finding(original)
    fresh = make_finding(
        service="ssh",
        version="OpenSSH 9.8",
        evidence=Evidence(
            raw="fresh proof fragment",
            command="nmap -sV -p 22 fresh",
            run_ref="fresh-run",
        ),
    )

    with patch(
        "detect.tcp_scan.tcp_scan_port_state",
        return_value=_tcp_result([fresh], {22: "open"}, phase_result=_phase_result(22, "open")),
    ):
        outcome = _run_verify(SESSION, original.id)

    stored = db.get_finding_by_id(SESSION, original.id)
    assert outcome["status"] == "SUCCESS"
    assert stored.status == FindingStatus.OPEN
    assert stored.service_version == "OpenSSH 9.8"
    assert stored.cve_refs == []
    assert stored.severity == Severity.INFO
    assert stored.cvss_score is None
    # The explanation is recomputed from the fresh observation; it must not
    # remain the stale old-version explanation.
    assert stored.explanation is not None
    assert stored.explanation.what != "old"
    assert stored.risk_score is not None

    # D-6 evidence: the fresh observation is primary, the previous one remains
    # accessible in the same Evidence slot with its command and run_ref.
    assert stored.evidence.command == "nmap -sV -p 22 fresh"
    assert stored.evidence.run_ref == "fresh-run"
    assert stored.evidence.raw.startswith("fresh proof fragment")
    assert "[SCAN-01 VERIFY previous observation]" in stored.evidence.raw
    assert "old proof fragment" in stored.evidence.raw
    assert "old-run" in stored.evidence.raw

    details = db.get_scan_run_details(SESSION)
    assert details is not None
    assert any(row["run_ref"] == "fresh-run" for row in details)


def test_s15_fresh_version_matching_kb_applies_new_cves():
    original = make_finding(
        service="ssh",
        version="OpenSSH 7.4",
        severity=Severity.LOW,
        cvss_score=2.0,
        cve_refs=["CVE-2016-6515"],
    )
    db.save_finding(original)
    fresh = make_finding(service="ssh", version="OpenSSH 6.0")

    with patch(
        "detect.tcp_scan.tcp_scan_port_state",
        return_value=_tcp_result([fresh], {22: "open"}, phase_result=_phase_result(22, "open")),
    ):
        _run_verify(SESSION, original.id)

    stored = db.get_finding_by_id(SESSION, original.id)
    assert stored.service_version == "OpenSSH 6.0"
    assert stored.severity == Severity.HIGH
    assert stored.cvss_score == 7.8
    assert "CVE-2016-6515" in stored.cve_refs


def test_s15_no_new_finding_is_created_solely_by_a_version_change():
    original = make_finding(service="ssh", version="OpenSSH 7.4")
    db.save_finding(original)
    fresh = make_finding(service="ssh", version="OpenSSH 9.8")

    with patch(
        "detect.tcp_scan.tcp_scan_port_state",
        return_value=_tcp_result([fresh], {22: "open"}, phase_result=_phase_result(22, "open")),
    ):
        outcome = _run_verify(SESSION, original.id)

    assert outcome["new"] == []
    assert len(db.get_findings(SESSION)) == 1
    assert db.get_findings(SESSION)[0].id == original.id


# ---------------------------------------------------------------------------
# Non-port rule findings: no closure without a complete certified TCP control
# ---------------------------------------------------------------------------


def test_misconfig_absence_requires_a_complete_certified_control():
    original = make_finding(
        module="misconfig_detection.telnet_exposed",
        port=23,
        service="telnet_exposed",
    )
    db.save_finding(original)
    phase = _phase_result(23, "closed", completeness=Completeness.INCOMPLETE)

    with patch(
        "detect.tcp_scan.tcp_scan_port_state",
        return_value=_tcp_result([], {23: "closed"}, phase_result=phase),
    ):
        outcome = _run_verify(SESSION, original.id)

    assert outcome["status"] == "PARTIAL"
    assert outcome["verified"] == []
    assert db.get_finding_by_id(SESSION, original.id).status == FindingStatus.OPEN


def test_misconfig_absence_on_complete_certified_control_can_verify():
    original = make_finding(
        module="misconfig_detection.telnet_exposed",
        port=23,
        service="telnet_exposed",
    )
    db.save_finding(original)
    phase = _phase_result(23, "closed")

    with patch(
        "detect.tcp_scan.tcp_scan_port_state",
        return_value=_tcp_result([], {23: "closed"}, phase_result=phase),
    ):
        outcome = _run_verify(SESSION, original.id)

    assert outcome["status"] == "SUCCESS"
    assert outcome["verified"][0].id == original.id
    assert db.get_finding_by_id(SESSION, original.id).status == FindingStatus.VERIFIED
