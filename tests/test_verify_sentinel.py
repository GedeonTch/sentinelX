"""Targeted tests for VERIFY controls on sentinel.* Findings (VERIFY-01).

The Sentinel monitor only creates Findings for three change types:
``sentinel.new_host``, ``sentinel.new_port`` and ``sentinel.mac_change``
(T23-B). Only ``sentinel.new_port`` carries a port identity that an existing
certified TCP control can reliably verify. The other real sentinel Findings
and unknown sentinel modules must remain explicitly PARTIAL ("Unsupported
module"), and Sentinel's risk_score=None / never-scored invariant must hold.
"""

from pathlib import Path
from unittest.mock import patch
import dataclasses
import uuid

import pytest

import core.database as db
from cli import _run_verify, _verify_control
from core.finding import (
    Category,
    Confidence,
    Evidence,
    Exposure,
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
from detect.tcp_scan import TcpPortScanResult, TcpScanFailed
from sentinel.alerting import _make_finding
from sentinel.monitor import NetworkChange

SESSION = "verify-sentinel-session"
TARGET = "192.168.10.10"
PORT = 8080


@pytest.fixture(autouse=True)
def isolated_db(tmp_path: Path, monkeypatch):
    monkeypatch.setattr(db, "get_db_path", lambda session_id: tmp_path / f"{session_id}.db")
    db.init_db(SESSION)
    db.save_session(SESSION, target="192.168.10.0/24", profile="sentinel")


def make_sentinel_finding(
    change_type="new_port",
    *,
    port=PORT,
    status=FindingStatus.OPEN,
):
    """Build a Finding through the real Sentinel producer (T23-B)."""
    change = NetworkChange(
        change_type=change_type,
        asset_ip=TARGET,
        detail="sentinel observation",
        evidence=(
            f"Sentinel monitor observed {change_type} on {TARGET}"
            + (f" port {port}" if port is not None else "")
            + "."
        ),
        port=port,
    )
    finding = _make_finding(
        change,
        SESSION,
        str(uuid.uuid4()),
        "2026-12-25T00:00:00+00:00",
    )
    if status is not FindingStatus.OPEN:
        finding = dataclasses.replace(finding, status=status)
    return finding


def make_tcp_observation(port=PORT, run_ref="sentinel-open-run"):
    return Finding(
        session_id=SESSION,
        module="tcp_scan",
        target_ip=TARGET,
        target_port=port,
        target_service="http",
        category=Category.SERVICE,
        severity=Severity.INFO,
        confidence=Confidence.CONFIRMED,
        exposure=Exposure.INTERNAL,
        evidence=Evidence(
            raw=(
                f'<port protocol="tcp" portid="{port}">'
                '<state state="open" reason="syn-ack"/></port>'
            ),
            command=f"nmap -sT -p {port} {TARGET}",
            run_ref=run_ref,
        ),
        status=FindingStatus.OPEN,
    )


def phase_result(
    port=PORT,
    state="closed",
    *,
    target=TARGET,
    scope="__port__",
    completeness=Completeness.COMPLETE,
    origin=StateOrigin.EXPLICIT_PORT_ELEMENT,
    attribution=Attribution.ATTRIBUTED,
    run_ref="sentinel-closed-run",
):
    if scope == "__port__":
        scope = str(port)
    return ScanPhaseResult(
        protocol=PortProtocol.TCP,
        target=target,
        completeness=completeness,
        process_rc=0,
        timed_out=False,
        cancelled=False,
        launch_error=None,
        port_states={
            port: PortPhaseState(
                state=ObservedPortState(state),
                attribution=attribution,
                state_origin=origin,
            )
        },
        findings=(),
        defects=(),
        run_ref=run_ref,
        invoked_argv=("nmap", "-sT", "-p", str(port), target),
        scope_signature=scope,
        phase="tcp_scan",
    )


def tcp_result(findings, states=None, phase=None):
    if states is None:
        states = {
            item.target_port: "open" for item in findings if item.target_port is not None
        }
    return TcpPortScanResult(findings=findings, states=states, phase_result=phase)


def test_sentinel_new_port_control_open_returns_current_sentinel_evidence():
    original = make_sentinel_finding("new_port", port=PORT)
    current = make_tcp_observation(port=PORT, run_ref="sentinel-open-run")
    phase = phase_result(PORT, "open", run_ref="sentinel-open-run")

    with patch(
        "detect.tcp_scan.tcp_scan_port_state",
        return_value=tcp_result([current], {PORT: "open"}, phase),
    ) as scan:
        outcome = _verify_control(original, db.get_session(SESSION))

    scan.assert_called_once_with(
        TARGET, SESSION, profile="sentinel", ports=str(PORT), auto_confirm=True
    )
    assert outcome["state"] == "SUCCESS"
    assert "open" in outcome["detail"].lower()
    assert outcome["phase_result"] is phase
    assert len(outcome["findings"]) == 1
    observed = outcome["findings"][0]
    assert observed.module == "sentinel.new_port"
    assert observed.target_ip == TARGET
    assert observed.target_port == PORT
    assert observed.status == FindingStatus.OPEN
    assert observed.risk_score is None
    assert observed.evidence.raw == current.evidence.raw
    assert observed.evidence.command == current.evidence.command
    assert observed.evidence.run_ref == current.evidence.run_ref


def test_sentinel_new_port_still_open_is_still_present_and_keeps_sentinel_invariants():
    original = make_sentinel_finding("new_port", port=PORT)
    db.save_finding(original)
    current = make_tcp_observation(port=PORT, run_ref="sentinel-open-run")
    phase = phase_result(PORT, "open", run_ref="sentinel-open-run")

    with patch(
        "detect.tcp_scan.tcp_scan_port_state",
        return_value=tcp_result([current], {PORT: "open"}, phase),
    ):
        result = _run_verify(SESSION, original.id)

    stored = db.get_finding_by_id(SESSION, original.id)
    assert result["status"] == "SUCCESS"
    assert [item.id for item in result["still_present"]] == [original.id]
    assert result["verified"] == []
    assert result["new"] == []
    assert db.get_findings(SESSION) == [stored]
    assert stored.id == original.id
    assert stored.module == "sentinel.new_port"
    assert stored.status == FindingStatus.OPEN
    assert stored.risk_score is None
    assert stored.severity == Severity.HIGH
    assert stored.evidence.raw == original.evidence.raw
    assert stored.evidence.command == original.evidence.command
    assert stored.evidence.run_ref == original.evidence.run_ref

    details = db.get_scan_run_details(SESSION)
    assert details is not None and len(details) == 1
    row = details[0]
    assert row["run_ref"] == "sentinel-open-run"
    assert row["target_ip"] == TARGET
    assert row["phase"] == "tcp_scan"
    assert row["protocol"] == "tcp"
    assert row["completeness"] == "complete"
    assert row["scope_signature"] == str(PORT)
    assert "nmap" in row["argv_redacted"]


def test_sentinel_new_port_verified_then_still_open_reopens_without_scoring():
    original = make_sentinel_finding(
        "new_port", port=PORT, status=FindingStatus.VERIFIED
    )
    db.save_finding(original)
    current = make_tcp_observation(port=PORT)
    phase = phase_result(PORT, "open")

    with patch(
        "detect.tcp_scan.tcp_scan_port_state",
        return_value=tcp_result([current], {PORT: "open"}, phase),
    ):
        result = _run_verify(SESSION, original.id)

    stored = db.get_finding_by_id(SESSION, original.id)
    assert result["status"] == "SUCCESS"
    assert [item.id for item in result["still_present"]] == [original.id]
    assert stored.status == FindingStatus.OPEN
    assert stored.risk_score is None


def test_sentinel_new_port_certified_closed_is_verified_with_proof():
    original = make_sentinel_finding("new_port", port=PORT)
    db.save_finding(original)
    phase = phase_result(PORT, "closed", run_ref="sentinel-closed-run")

    with patch(
        "detect.tcp_scan.tcp_scan_port_state",
        return_value=tcp_result([], {PORT: "closed"}, phase),
    ) as scan:
        result = _run_verify(SESSION, original.id)

    scan.assert_called_once_with(
        TARGET, SESSION, profile="sentinel", ports=str(PORT), auto_confirm=True
    )
    stored = db.get_finding_by_id(SESSION, original.id)
    assert result["status"] == "SUCCESS"
    assert [item.id for item in result["verified"]] == [original.id]
    assert result["still_present"] == []
    assert stored.status == FindingStatus.VERIFIED
    assert stored.risk_score is None
    assert stored.severity == Severity.HIGH
    assert stored.evidence.raw == original.evidence.raw
    assert stored.evidence.command == original.evidence.command
    assert db.get_findings(SESSION) == [stored]

    details = db.get_scan_run_details(SESSION)
    assert details is not None and len(details) == 1
    row = details[0]
    assert row["run_ref"] == "sentinel-closed-run"
    assert row["target_ip"] == TARGET
    assert row["phase"] == "tcp_scan"
    assert row["protocol"] == "tcp"
    assert row["completeness"] == "complete"
    assert row["scope_signature"] == str(PORT)
    assert "nmap" in row["argv_redacted"]


def test_r01_sentinel_new_port_closed_state_with_open_certificate_never_verifies():
    """R-01: scanner states say closed while the certificate says OPEN."""
    original = make_sentinel_finding("new_port", port=PORT)
    db.save_finding(original)
    phase = phase_result(PORT, "open", run_ref="sentinel-contradiction-run")

    with patch(
        "detect.tcp_scan.tcp_scan_port_state",
        return_value=tcp_result([], {PORT: "closed"}, phase),
    ):
        result = _run_verify(SESSION, original.id)

    stored = db.get_finding_by_id(SESSION, original.id)
    assert result["status"] == "PARTIAL"
    assert result["verified"] == []
    assert result["still_present"] == []
    assert [item.id for item in result["inconclusive"]] == [original.id]
    assert stored.status == FindingStatus.OPEN
    assert stored.risk_score is None


def test_sentinel_new_port_open_state_with_closed_certificate_is_partial():
    """Scanner OPEN and certificate CLOSED must not yield still_present."""
    original = make_sentinel_finding("new_port", port=PORT)
    db.save_finding(original)
    current = make_tcp_observation(port=PORT, run_ref="sentinel-contradiction-run")
    phase = phase_result(PORT, "closed", run_ref="sentinel-contradiction-run")

    with patch(
        "detect.tcp_scan.tcp_scan_port_state",
        return_value=tcp_result([current], {PORT: "open"}, phase),
    ):
        outcome = _verify_control(original, db.get_session(SESSION))
        result = _run_verify(SESSION, original.id)

    assert outcome["state"] == "PARTIAL"
    assert outcome["findings"] == []
    assert "closed" in outcome["detail"].lower()
    assert result["status"] == "PARTIAL"
    assert result["verified"] == []
    assert result["still_present"] == []
    assert [item.id for item in result["inconclusive"]] == [original.id]
    stored = db.get_finding_by_id(SESSION, original.id)
    assert stored.status == FindingStatus.OPEN
    assert stored.risk_score is None
    assert not db.get_scan_run_details(SESSION)


def test_sentinel_new_port_closed_state_absent_from_certificate_never_verifies():
    original = make_sentinel_finding("new_port", port=PORT)
    db.save_finding(original)
    phase = dataclasses.replace(
        phase_result(PORT, "closed", run_ref="sentinel-missing-state-run"),
        port_states={},
    )

    with patch(
        "detect.tcp_scan.tcp_scan_port_state",
        return_value=tcp_result([], {PORT: "closed"}, phase),
    ):
        result = _run_verify(SESSION, original.id)

    stored = db.get_finding_by_id(SESSION, original.id)
    assert result["status"] == "PARTIAL"
    assert result["verified"] == []
    assert [item.id for item in result["inconclusive"]] == [original.id]
    assert stored.status == FindingStatus.OPEN
    assert stored.risk_score is None


@pytest.mark.parametrize(
    "overrides",
    [
        {"completeness": Completeness.INCOMPLETE},
        {"origin": StateOrigin.EXTRA_PORTS_AGGREGATE},
        {
            "origin": StateOrigin.EXTRA_PORTS_AGGREGATE,
            "attribution": Attribution.AMBIGUOUS,
        },
        {"scope": "22"},
        {"target": "192.168.10.99"},
    ],
    ids=[
        "incomplete",
        "extraports-aggregate",
        "unattributed",
        "out-of-scope",
        "wrong-target",
    ],
)
def test_sentinel_new_port_closed_state_needs_certified_proof(overrides):
    original = make_sentinel_finding("new_port", port=PORT)
    db.save_finding(original)
    phase = phase_result(PORT, "closed", **overrides)

    with patch(
        "detect.tcp_scan.tcp_scan_port_state",
        return_value=tcp_result([], {PORT: "closed"}, phase),
    ):
        result = _run_verify(SESSION, original.id)

    stored = db.get_finding_by_id(SESSION, original.id)
    assert result["status"] == "PARTIAL"
    assert result["verified"] == []
    assert [item.id for item in result["inconclusive"]] == [original.id]
    assert stored.status == FindingStatus.OPEN
    assert stored.risk_score is None


def test_sentinel_new_port_closed_without_phase_proof_never_verifies():
    original = make_sentinel_finding("new_port", port=PORT)
    db.save_finding(original)

    with patch(
        "detect.tcp_scan.tcp_scan_port_state",
        return_value=tcp_result([], {PORT: "closed"}, phase=None),
    ):
        result = _run_verify(SESSION, original.id)

    stored = db.get_finding_by_id(SESSION, original.id)
    assert result["status"] == "PARTIAL"
    assert result["verified"] == []
    assert stored.status == FindingStatus.OPEN
    assert stored.risk_score is None


def test_sentinel_new_port_filtered_is_partial_and_nonconclusive():
    original = make_sentinel_finding("new_port", port=PORT)
    db.save_finding(original)

    with patch(
        "detect.tcp_scan.tcp_scan_port_state",
        return_value=tcp_result([], {PORT: "filtered"}, phase_result(PORT, "filtered")),
    ):
        result = _run_verify(SESSION, original.id)

    stored = db.get_finding_by_id(SESSION, original.id)
    assert result["status"] == "PARTIAL"
    assert result["verified"] == []
    assert [item.id for item in result["inconclusive"]] == [original.id]
    assert stored.status == FindingStatus.OPEN
    assert stored.risk_score is None
    assert not db.get_scan_run_details(SESSION)


def test_sentinel_new_port_unknown_state_is_partial_and_nonconclusive():
    original = make_sentinel_finding("new_port", port=PORT)
    db.save_finding(original)

    with patch(
        "detect.tcp_scan.tcp_scan_port_state",
        return_value=tcp_result([], {}, None),
    ):
        outcome = _verify_control(original, db.get_session(SESSION))
        result = _run_verify(SESSION, original.id)

    assert outcome["state"] == "PARTIAL"
    assert "unknown" in outcome["detail"].lower()
    assert result["status"] == "PARTIAL"
    assert result["verified"] == []
    assert db.get_finding_by_id(SESSION, original.id).status == FindingStatus.OPEN


def test_sentinel_new_port_open_state_without_tcp_observation_is_partial():
    original = make_sentinel_finding("new_port", port=PORT)
    db.save_finding(original)
    phase = phase_result(PORT, "open")

    with patch(
        "detect.tcp_scan.tcp_scan_port_state",
        return_value=tcp_result([], {PORT: "open"}, phase),
    ):
        outcome = _verify_control(original, db.get_session(SESSION))
        result = _run_verify(SESSION, original.id)

    assert outcome["state"] == "PARTIAL"
    assert outcome["findings"] == []
    assert "observation" in outcome["detail"].lower()
    assert result["status"] == "PARTIAL"
    assert result["verified"] == []
    assert result["still_present"] == []
    assert [item.id for item in result["inconclusive"]] == [original.id]
    stored = db.get_finding_by_id(SESSION, original.id)
    assert stored.status == FindingStatus.OPEN
    assert stored.risk_score is None
    assert not db.get_scan_run_details(SESSION)


def test_sentinel_new_port_unreachable_target_is_failed_and_non_definitive():
    original = make_sentinel_finding("new_port", port=PORT)
    db.save_finding(original)

    with patch(
        "detect.tcp_scan.tcp_scan_port_state",
        side_effect=TcpScanFailed("Host 192.168.10.10 is DOWN or not reported by nmap"),
    ):
        outcome = _verify_control(original, db.get_session(SESSION))
        result = _run_verify(SESSION, original.id)

    assert outcome["state"] == "FAILED"
    assert outcome["findings"] == []
    assert "DOWN" in outcome["detail"]
    assert result["status"] == "FAILED"
    assert result["verified"] == []
    assert [item.id for item in result["inconclusive"]] == [original.id]
    stored = db.get_finding_by_id(SESSION, original.id)
    assert stored.status == FindingStatus.OPEN
    assert stored.risk_score is None


def test_sentinel_new_port_check_error_is_failed_and_non_definitive():
    original = make_sentinel_finding("new_port", port=PORT)
    db.save_finding(original)

    with patch(
        "detect.tcp_scan.tcp_scan_port_state",
        side_effect=RuntimeError("scanner crashed"),
    ):
        result = _run_verify(SESSION, original.id)

    assert result["status"] == "FAILED"
    assert result["verified"] == []
    assert [item.id for item in result["inconclusive"]] == [original.id]
    stored = db.get_finding_by_id(SESSION, original.id)
    assert stored.status == FindingStatus.OPEN
    assert stored.risk_score is None
    assert not db.get_scan_run_details(SESSION)


def test_sentinel_new_port_without_port_is_partial_and_does_not_scan():
    original = make_sentinel_finding("new_port", port=None)

    with patch("detect.tcp_scan.tcp_scan_port_state") as scan:
        outcome = _verify_control(original, db.get_session(SESSION))

    scan.assert_not_called()
    assert outcome["state"] == "PARTIAL"
    assert outcome["findings"] == []
    assert "port" in outcome["detail"].lower()


@pytest.mark.parametrize(
    "change_type",
    ["new_host", "mac_change"],
)
def test_sentinel_non_port_real_findings_remain_partial_unsupported(change_type):
    original = make_sentinel_finding(change_type, port=None)
    db.save_finding(original)

    with patch("detect.tcp_scan.tcp_scan_port_state") as scan:
        outcome = _verify_control(original, db.get_session(SESSION))
        result = _run_verify(SESSION, original.id)

    scan.assert_not_called()
    assert outcome["state"] == "PARTIAL"
    assert outcome["findings"] == []
    assert outcome["detail"] == f"Unsupported module: sentinel.{change_type}"
    assert result["status"] == "PARTIAL"
    assert result["verified"] == []
    assert [item.id for item in result["inconclusive"]] == [original.id]
    stored = db.get_finding_by_id(SESSION, original.id)
    assert stored.status == FindingStatus.OPEN
    assert stored.risk_score is None
    assert not db.get_scan_run_details(SESSION)


def test_unknown_sentinel_module_remains_partial_unsupported():
    original = make_sentinel_finding("new_port", port=PORT)
    unknown = dataclasses.replace(original, module="sentinel.future_observation")
    db.save_finding(unknown)

    with patch("detect.tcp_scan.tcp_scan_port_state") as scan:
        outcome = _verify_control(unknown, db.get_session(SESSION))
        result = _run_verify(SESSION, unknown.id)

    scan.assert_not_called()
    assert outcome["state"] == "PARTIAL"
    assert outcome["findings"] == []
    assert outcome["detail"] == "Unsupported module: sentinel.future_observation"
    assert result["status"] == "PARTIAL"
    assert result["verified"] == []
    assert db.get_finding_by_id(SESSION, unknown.id).status == FindingStatus.OPEN


def test_mixed_sentinel_new_port_and_new_host_verify_independently():
    verifiable = make_sentinel_finding("new_port", port=PORT)
    unsupported = make_sentinel_finding("new_host", port=None)
    db.save_finding(verifiable)
    db.save_finding(unsupported)
    phase = phase_result(PORT, "closed", run_ref="mixed-closed-run")

    with patch(
        "detect.tcp_scan.tcp_scan_port_state",
        return_value=tcp_result([], {PORT: "closed"}, phase),
    ) as scan:
        result = _run_verify(SESSION)

    scan.assert_called_once_with(
        TARGET, SESSION, profile="sentinel", ports=str(PORT), auto_confirm=True
    )
    assert result["status"] == "PARTIAL"
    assert [item.id for item in result["verified"]] == [verifiable.id]
    assert [item.id for item in result["inconclusive"]] == [unsupported.id]
    assert db.get_finding_by_id(SESSION, verifiable.id).status == FindingStatus.VERIFIED
    assert db.get_finding_by_id(SESSION, unsupported.id).status == FindingStatus.OPEN
    assert db.get_finding_by_id(SESSION, verifiable.id).risk_score is None
    assert db.get_finding_by_id(SESSION, unsupported.id).risk_score is None
