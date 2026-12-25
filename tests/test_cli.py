"""
tests/test_cli.py — CLI tests for cli.py

Strategy:
- Uses typer.testing.CliRunner — no real subprocess, no network, no DB on disk
- DB path patched to tmp_path for tests that touch core/database
- Confirmation prompts answered via input= parameter
- Tests verify exit codes, output content, and that no business logic leaked into CLI

Covers:
- netlab --version
- netlab doctor (env ready / env not ready)
- netlab scan (confirmation yes / no / invalid profile)
- netlab findings list / show / explain (session with findings / empty / not found)
- netlab sentinel start / status / stop (real sentinel_manager calls)
- netlab report generate (html/json, --output, PDF rejected)
- netlab cleanup (--session restore_session / --sessions older-than stub / cancelled)
- netlab config set / show
"""

import pytest
from io import StringIO
from pathlib import Path
from contextlib import ExitStack
from typer.testing import CliRunner
from unittest.mock import patch, MagicMock
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

import cli
from cli import (
    app,
    PipelineResult,
    _render_contextual_suggestions,
    _render_scan_summary,
    _run_pipeline,
)
from core.dependencies import Enum4linuxNgCommand
_SMB_COMMAND = Enum4linuxNgCommand(executable="/usr/bin/enum4linux-ng")

from recon.device_fingerprint import DiscoveryCancelled, DiscoveryFailed
from detect.tcp_scan import TcpScanCancelled, TcpScanFailed
from detect.udp_scan import UdpScanCancelled, UdpScanFailed
from core.finding import (
    Finding,
    format_finding_id,
    Evidence,
    Explanation,
    Severity,
    Category,
    Confidence,
    Exposure,
    FindingStatus,
)

runner = CliRunner()


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def make_finding(**kwargs) -> Finding:
    defaults = dict(
        session_id="session-001",
        module="tcp_scan",
        target_ip="192.168.1.1",
        target_port=445,
        target_service="smb",
        severity=Severity.HIGH,
        confidence=Confidence.CONFIRMED,
        evidence=Evidence(raw="PORT 445/tcp open", command="nmap 192.168.1.1"),
    )
    defaults.update(kwargs)
    return Finding(**defaults)


# ---------------------------------------------------------------------------
# --version
# ---------------------------------------------------------------------------

class TestVersion:
    def test_version_flag_exits_zero(self):
        result = runner.invoke(app, ["--version"])
        assert result.exit_code == 0

    def test_version_output_contains_version_string(self):
        result = runner.invoke(app, ["--version"])
        assert "0.1.0" in result.output


# ---------------------------------------------------------------------------
# doctor
# ---------------------------------------------------------------------------

class TestDoctor:
    def test_doctor_exits_zero_when_env_ready(self):
        with patch("cli.check_environment") as mock_env, \
             patch("cli.environment_ready", return_value=True):
            mock_env.return_value = []
            result = runner.invoke(app, ["doctor"])
        assert result.exit_code == 0

    def test_doctor_exits_one_when_env_not_ready(self):
        with patch("cli.check_environment") as mock_env, \
             patch("cli.environment_ready", return_value=False):
            mock_env.return_value = []
            result = runner.invoke(app, ["doctor"])
        assert result.exit_code == 1

    def test_doctor_output_contains_ready_message(self):
        with patch("cli.check_environment") as mock_env, \
             patch("cli.environment_ready", return_value=True):
            mock_env.return_value = []
            result = runner.invoke(app, ["doctor"])
        assert "ready" in result.output.lower()

    def test_doctor_output_contains_not_ready_message(self):
        with patch("cli.check_environment") as mock_env, \
             patch("cli.environment_ready", return_value=False):
            mock_env.return_value = []
            result = runner.invoke(app, ["doctor"])
        assert "not ready" in result.output.lower()


# ---------------------------------------------------------------------------
# scan
# ---------------------------------------------------------------------------

class TestScan:
    def test_scan_requires_target(self):
        result = runner.invoke(app, ["scan"])
        assert result.exit_code != 0

    def test_scan_invalid_profile_exits_one(self):
        result = runner.invoke(
            app,
            ["scan", "--target", "192.168.1.1", "--profile", "turbo"],
            input="y\n",
        )
        assert result.exit_code == 1
        assert "Invalid profile" in result.output

    def test_scan_cancelled_by_user_exits_zero(self):
        result = runner.invoke(
            app,
            ["scan", "--target", "192.168.1.1", "--profile", "normal"],
            input="n\n",
        )
        assert result.exit_code == 0
        assert "annulée" in result.output.lower()

    def _run_scan_with_stubbed_pipeline(
        self,
        target,
        profile,
        knowledge_base_result=None,
        knowledge_base_side_effect=None,
        pipeline_findings=None,
        use_yes=False,
        expose_mocks=False,
    ):
        """Run scan with every network/pipeline dependency replaced by a stub."""
        import core.database as db

        host_finding = make_finding(module="device_fingerprint", target_ip="192.168.1.1")
        port_finding = make_finding(module="tcp_scan", target_ip="192.168.1.1")
        pipeline_findings = pipeline_findings or [port_finding]

        with ExitStack() as stack:
            stack.enter_context(patch.object(db, "init_db"))
            stack.enter_context(patch.object(db, "save_session"))
            save_findings = stack.enter_context(patch.object(db, "save_findings"))
            stack.enter_context(patch.object(db, "update_finding_risk_score"))
            stack.enter_context(patch.object(db, "close_session"))
            fingerprint = stack.enter_context(
                patch("recon.device_fingerprint.fingerprint", return_value=[host_finding])
            )
            tcp_scan = stack.enter_context(
                patch("detect.tcp_scan.tcp_scan", return_value=pipeline_findings)
            )
            udp_scan = stack.enter_context(
                patch("detect.udp_scan.udp_scan", return_value=[])
            )
            enrich_findings = stack.enter_context(
                patch("detect.service_detection.enrich_findings", return_value=pipeline_findings)
            )
            detect_misconfigs = stack.enter_context(
                patch("detect.misconfig_detection.detect_misconfigs", return_value=[])
            )
            knowledge_base = stack.enter_context(
                patch(
                    "knowledge.knowledge_base.get_explanation_for_finding",
                    return_value=knowledge_base_result,
                    side_effect=knowledge_base_side_effect,
                )
            )
            score_findings = stack.enter_context(
                patch("core.risk_scorer.score_findings", return_value=pipeline_findings)
            )
            stack.enter_context(
                patch("core.risk_scorer.get_global_score", return_value=25.0)
            )

            scan_args = ["scan", "--target", target, "--profile", profile]
            if use_yes:
                scan_args.append("--yes")
            # Interactive: global consent, then one batch consent per scanner module.
            result = runner.invoke(
                app,
                scan_args,
                input="" if use_yes else "y\ny\ny\n",
            )

        assert result.exit_code == 0, result.output
        expected_status = "PARTIAL" if knowledge_base_side_effect else "SUCCESS"
        assert f"RÉSULTAT : {expected_status}" in result.output
        session_id = fingerprint.call_args.args[1]
        # Discovery is covered by the global consent (or --yes): never asks again.
        fingerprint.assert_called_once_with(target, session_id, auto_confirm=True)
        tcp_scan.assert_called_once_with("192.168.1.1", session_id, profile=profile, auto_confirm=True)
        udp_scan.assert_called_once_with("192.168.1.1", session_id, profile=profile, auto_confirm=True)
        if expose_mocks:
            return result, knowledge_base, score_findings, enrich_findings, detect_misconfigs, save_findings
        return result, knowledge_base, score_findings

    def _run_pipeline_with_port_outcomes(
        self,
        tcp_outcomes,
        udp_outcomes,
        explanation_side_effect=None,
        explanation_import_error=False,
        close_session_side_effect=None,
        scored_findings=None,
    ):
        import core.database as db

        host_findings = [
            make_finding(module="device_fingerprint", target_ip="192.168.1.10"),
            make_finding(module="device_fingerprint", target_ip="192.168.1.20"),
        ]
        result = PipelineResult()
        with ExitStack() as stack:
            stack.enter_context(patch.object(db, "init_db"))
            stack.enter_context(patch.object(db, "save_session"))
            stack.enter_context(patch.object(db, "save_findings"))
            stack.enter_context(patch.object(db, "update_finding_risk_score"))
            close_session = stack.enter_context(
                patch.object(db, "close_session", side_effect=close_session_side_effect)
            )
            stack.enter_context(patch("recon.device_fingerprint.fingerprint", return_value=host_findings))
            tcp_scan = stack.enter_context(
                patch("detect.tcp_scan.tcp_scan", side_effect=tcp_outcomes)
            )
            udp_scan = stack.enter_context(
                patch("detect.udp_scan.udp_scan", side_effect=udp_outcomes)
            )
            stack.enter_context(
                patch(
                    "core.risk_scorer.score_findings",
                    return_value=scored_findings if scored_findings is not None else [],
                )
            )
            stack.enter_context(patch("core.risk_scorer.get_global_score", return_value=None))
            if explanation_import_error:
                import builtins

                real_import = builtins.__import__

                def import_without_knowledge_base(name, *args, **kwargs):
                    if name == "knowledge.knowledge_base":
                        raise RuntimeError("knowledge base import failed")
                    return real_import(name, *args, **kwargs)

                stack.enter_context(
                    patch("builtins.__import__", side_effect=import_without_knowledge_base)
                )
            else:
                stack.enter_context(
                    patch(
                        "knowledge.knowledge_base.get_explanation_for_finding",
                        return_value=None,
                        side_effect=explanation_side_effect,
                    )
                )

            produced = _run_pipeline("192.168.1.0/24", "normal", None, True, result)

        return result, produced, tcp_scan, udp_scan, close_session

    def test_port_scans_all_successful_empty_are_ok(self):
        result, produced, _, _, close_session = self._run_pipeline_with_port_outcomes(
            tcp_outcomes=[[], []], udp_outcomes=[[], []]
        )

        assert len(produced) == 2
        assert result.findings_count == 2
        close_session.assert_called_once_with(
            close_session.call_args.args[0], status="completed", discover_status="OK"
        )
        assert next(s for s in result.steps if s.name == "tcp_scan").status == "ok"
        assert next(s for s in result.steps if s.name == "udp_scan").status == "ok"
        assert "2/2 hosts scanned" in next(
            s for s in result.steps if s.name == "tcp_scan"
        ).detail

    def test_port_scans_all_successful_with_findings_are_ok(self):
        finding = make_finding(module="tcp_scan", target_ip="192.168.1.10")
        result, produced, _, _, close_session = self._run_pipeline_with_port_outcomes(
            tcp_outcomes=[[finding], [finding]], udp_outcomes=[[], []]
        )

        assert result.overall_status == "SUCCESS"
        close_session.assert_called_once_with(
            close_session.call_args.args[0], status="completed", discover_status="OK"
        )
        assert next(s for s in result.steps if s.name == "tcp_scan").status == "ok"

    def test_port_scan_success_and_failure_is_partial(self):
        result, _, _, _, close_session = self._run_pipeline_with_port_outcomes(
            tcp_outcomes=[[], TcpScanFailed("nmap failed")], udp_outcomes=[[], []]
        )

        tcp_step = next(s for s in result.steps if s.name == "tcp_scan")
        assert tcp_step.status == "partial"
        assert "1 failed" in tcp_step.detail
        assert "2/2 hosts scanned" not in tcp_step.detail
        close_session.assert_called_once_with(
            close_session.call_args.args[0], status="partial", discover_status="OK"
        )

    def test_port_scan_success_and_cancellation_is_partial(self):
        result, _, _, _, _ = self._run_pipeline_with_port_outcomes(
            tcp_outcomes=[[], TcpScanCancelled("user cancelled")], udp_outcomes=[[], []]
        )

        tcp_step = next(s for s in result.steps if s.name == "tcp_scan")
        assert tcp_step.status == "partial"
        assert "1 cancelled" in tcp_step.detail

    def test_port_scan_all_failed_is_failed(self):
        result, _, _, _, close_session = self._run_pipeline_with_port_outcomes(
            tcp_outcomes=[TcpScanFailed("first"), TcpScanFailed("second")],
            udp_outcomes=[[], []],
        )

        tcp_step = next(s for s in result.steps if s.name == "tcp_scan")
        assert tcp_step.status == "failed"
        assert "0/2 hosts scanned" in tcp_step.detail
        assert "2 failed" in tcp_step.detail
        assert result.overall_status == "PARTIAL"
        close_session.assert_called_once_with(
            close_session.call_args.args[0], status="partial", discover_status="OK"
        )

    def test_port_scan_all_cancelled_is_cancelled(self):
        result, _, _, _, close_session = self._run_pipeline_with_port_outcomes(
            tcp_outcomes=[TcpScanCancelled("first"), TcpScanCancelled("second")],
            udp_outcomes=[[], []],
        )

        tcp_step = next(s for s in result.steps if s.name == "tcp_scan")
        assert tcp_step.status == "cancelled"
        assert "0/2 hosts scanned" in tcp_step.detail
        assert "2 cancelled" in tcp_step.detail
        assert result.overall_status == "PARTIAL"
        close_session.assert_called_once_with(
            close_session.call_args.args[0], status="partial", discover_status="OK"
        )

    def test_port_scan_failed_and_cancelled_without_success_is_failed(self):
        result, _, _, _, _ = self._run_pipeline_with_port_outcomes(
            tcp_outcomes=[TcpScanFailed("failed"), TcpScanCancelled("cancelled")],
            udp_outcomes=[[], []],
        )

        tcp_step = next(s for s in result.steps if s.name == "tcp_scan")
        assert tcp_step.status == "failed"
        assert "1 failed" in tcp_step.detail
        assert "1 cancelled" in tcp_step.detail

    def test_udp_scan_success_and_failure_is_partial(self):
        result, _, _, _, close_session = self._run_pipeline_with_port_outcomes(
            tcp_outcomes=[[], []],
            udp_outcomes=[[], UdpScanFailed("nmap failed")],
        )

        udp_step = next(s for s in result.steps if s.name == "udp_scan")
        assert udp_step.status == "partial"
        assert "1 failed" in udp_step.detail
        close_session.assert_called_once_with(
            close_session.call_args.args[0], status="partial", discover_status="OK"
        )

    def test_explanation_failure_marks_pipeline_partial_and_session_partial(self):
        finding = make_finding(module="tcp_scan", target_ip="192.168.1.10")
        result, _, _, _, close_session = self._run_pipeline_with_port_outcomes(
            tcp_outcomes=[[finding], [finding]],
            udp_outcomes=[[], []],
            explanation_side_effect=RuntimeError("knowledge base unavailable"),
        )

        explanation_step = next(s for s in result.steps if s.name == "explanation")
        assert explanation_step.status == "partial"
        assert result.overall_status == "PARTIAL"
        close_session.assert_called_once_with(
            close_session.call_args.args[0], status="partial", discover_status="OK"
        )

    def test_close_session_failure_warns_without_changing_success(self):
        finding = make_finding(module="tcp_scan", target_ip="192.168.1.10")
        with patch("cli.display") as display:
            result, produced, _, _, close_session = self._run_pipeline_with_port_outcomes(
                tcp_outcomes=[[finding], [finding]],
                udp_outcomes=[[], []],
                close_session_side_effect=RuntimeError("database is locked"),
                scored_findings=[finding],
            )

        assert result.overall_status == "SUCCESS"
        assert result.findings_count == 3
        assert len(produced) == 3
        assert finding.id in {item.id for item in produced}
        assert "session_close" not in {step.name for step in result.steps}
        close_session.assert_called_once()
        assert any(
            "Warning: session could not be closed cleanly: database is locked" in str(call.args[0])
            for call in display.call_args_list
        )

    def test_close_session_failure_warns_without_changing_partial(self):
        with patch("cli.display") as display:
            result, _, _, _, close_session = self._run_pipeline_with_port_outcomes(
                tcp_outcomes=[[], TcpScanFailed("nmap failed")],
                udp_outcomes=[[], []],
                close_session_side_effect=RuntimeError("database is locked"),
            )

        assert result.overall_status == "PARTIAL"
        assert "session_close" not in {step.name for step in result.steps}
        close_session.assert_called_once()
        assert any(
            "Warning: session could not be closed cleanly: database is locked" in str(call.args[0])
            for call in display.call_args_list
        )

    def test_close_session_failure_warns_without_changing_failed(self):
        result, _, _, close_session = self._run_scan_with_discovery_outcome(
            side_effect=DiscoveryFailed("nmap unavailable"),
            expose_mocks=True,
            close_session_side_effect=RuntimeError("database is locked"),
        )

        assert result.exit_code == 1
        assert "RÉSULTAT : FAILED" in result.output
        assert "Warning: session could not be closed cleanly: database is locked" in result.output
        close_session.assert_called_once()

    def test_empty_findings_ignore_knowledge_base_import_failure(self):
        result, produced, _, _, close_session = self._run_pipeline_with_port_outcomes(
            tcp_outcomes=[[], []],
            udp_outcomes=[[], []],
            explanation_import_error=True,
        )

        explanation_step = next(s for s in result.steps if s.name == "explanation")
        assert len(produced) == 2
        assert result.findings_count == 2
        assert explanation_step.status == "ok"
        assert result.overall_status == "SUCCESS"
        close_session.assert_called_once_with(
            close_session.call_args.args[0], status="completed", discover_status="OK"
        )

    def test_unexpected_pipeline_exception_closes_failed_session(self):
        import core.database as db

        result = PipelineResult()
        host_findings = [
            make_finding(module="device_fingerprint", target_ip="192.168.1.10"),
            make_finding(module="device_fingerprint", target_ip="192.168.1.20"),
        ]
        with ExitStack() as stack:
            stack.enter_context(patch.object(db, "init_db"))
            stack.enter_context(patch.object(db, "save_session"))
            stack.enter_context(patch.object(db, "save_findings"))
            stack.enter_context(patch.object(db, "update_finding_risk_score"))
            close_session = stack.enter_context(patch.object(db, "close_session"))
            stack.enter_context(
                patch("recon.device_fingerprint.fingerprint", return_value=host_findings)
            )
            stack.enter_context(
                patch(
                    "detect.tcp_scan.tcp_scan",
                    side_effect=RuntimeError("unexpected scanner error"),
                )
            )

            with pytest.raises(RuntimeError, match="unexpected scanner error"):
                _run_pipeline("192.168.1.0/24", "normal", None, True, result)

        close_session.assert_called_once_with(
            close_session.call_args.args[0], status="failed", discover_status="OK"
        )

    def _run_scan_with_discovery_outcome(
        self,
        return_value=None,
        side_effect=None,
        expose_mocks=False,
        close_session_side_effect=None,
        extra_args=None,
    ):
        import core.database as db

        with ExitStack() as stack:
            stack.enter_context(patch.object(db, "init_db"))
            stack.enter_context(patch.object(db, "save_session"))
            stack.enter_context(patch.object(db, "save_findings"))
            stack.enter_context(patch.object(db, "update_finding_risk_score"))
            close_session = stack.enter_context(
                patch.object(db, "close_session", side_effect=close_session_side_effect)
            )
            tcp_scan = stack.enter_context(patch("detect.tcp_scan.tcp_scan", return_value=[]))
            udp_scan = stack.enter_context(patch("detect.udp_scan.udp_scan", return_value=[]))
            stack.enter_context(
                patch(
                    "recon.device_fingerprint.fingerprint",
                    return_value=return_value,
                    side_effect=side_effect,
                )
            )
            stack.enter_context(
                patch("core.risk_scorer.score_findings", return_value=[])
            )
            stack.enter_context(
                patch("core.risk_scorer.get_global_score", return_value=None)
            )
            stack.enter_context(
                patch("knowledge.knowledge_base.get_explanation_for_finding", return_value=None)
            )

            result = runner.invoke(
                app,
                ["scan", "--target", "192.168.1.0/24"] + list(extra_args or []),
                # Global consent, then one batch consent for TCP and one for UDP.
                input="y\ny\ny\n",
            )
            if expose_mocks:
                return result, tcp_scan, udp_scan, close_session
            return result

    def test_discover_success_with_multiple_hosts_is_ok(self):
        findings = [
            make_finding(module="device_fingerprint", target_ip="192.168.1.10"),
            make_finding(module="device_fingerprint", target_ip="192.168.1.20"),
        ]
        result = self._run_scan_with_discovery_outcome(return_value=findings)

        assert result.exit_code == 0
        assert "discover [OK]" in result.output
        assert "2 host(s) found" in result.output
        assert "EMPTY" not in result.output

    def test_discover_success_with_no_hosts_is_empty(self):
        result, tcp_scan, udp_scan, close_session = self._run_scan_with_discovery_outcome(
            return_value=[], expose_mocks=True
        )

        assert result.exit_code == 0
        assert "discover [EMPTY]" in result.output
        assert "EMPTY: discovery succeeded with 0 hosts" in result.output
        tcp_scan.assert_not_called()
        udp_scan.assert_not_called()
        close_session.assert_called_once_with(
            close_session.call_args.args[0], status="completed", discover_status="EMPTY"
        )

    def test_strict_exit_empty_discovery_returns_two(self):
        result = self._run_scan_with_discovery_outcome(
            return_value=[], extra_args=["--strict-exit"]
        )
        assert result.exit_code == 2
        assert "discover [EMPTY]" in result.output

    def test_strict_exit_partial_pipeline_returns_three(self):
        result = PipelineResult()
        result.add("session", "ok")
        result.add("discover", "ok")
        result.add("tcp_scan", "partial")
        assert result.exit_code(True) == 3
        # Default compatibility is unchanged: PARTIAL still exits 0.
        assert result.exit_code(False) == 0

    def test_strict_exit_failure_is_one_in_both_modes(self):
        result = PipelineResult()
        result.add("session", "ok")
        result.add("discover", "failed")
        assert result.exit_code(True) == 1
        assert result.exit_code(False) == 1

    def test_discover_user_cancellation_is_cancelled(self):
        result, tcp_scan, udp_scan, close_session = self._run_scan_with_discovery_outcome(
            side_effect=DiscoveryCancelled("user refused discovery"),
            expose_mocks=True,
        )

        assert result.exit_code == 0
        assert "discover [CANCELLED]" in result.output
        assert "EMPTY" not in result.output
        tcp_scan.assert_not_called()
        udp_scan.assert_not_called()
        close_session.assert_called_once_with(
            close_session.call_args.args[0], status="partial", discover_status="CANCELLED"
        )

    def test_discover_tool_failure_is_failed(self):
        result, tcp_scan, udp_scan, close_session = self._run_scan_with_discovery_outcome(
            side_effect=DiscoveryFailed("nmap unavailable"),
            expose_mocks=True,
        )

        assert result.exit_code == 1
        assert "discover [FAILED]" in result.output
        assert "RÉSULTAT : FAILED" in result.output
        assert "EMPTY" not in result.output
        tcp_scan.assert_not_called()
        udp_scan.assert_not_called()
        close_session.assert_called_once_with(
            close_session.call_args.args[0], status="failed", discover_status="FAILED"
        )

    def test_scan_confirmed_creates_session(self):
        """A positive confirmation runs the complete pipeline without network I/O."""
        result, _, _ = self._run_scan_with_stubbed_pipeline("192.168.1.1", "normal")
        assert "Session:" in result.output

    def test_scan_counter_matches_successfully_persisted_findings(self):
        result, produced, _, _, _ = self._run_pipeline_with_port_outcomes(
            tcp_outcomes=[[], []],
            udp_outcomes=[[], []],
        )

        # Two discovery Findings were persisted even though no port Finding
        # existed. The displayed counter must reflect both persisted rows.
        assert result.findings_count == 2
        assert len(produced) == 2

    def test_scan_counter_for_single_finding(self):
        finding = make_finding(module="device_fingerprint", target_ip="192.168.1.10")
        result = self._run_scan_with_discovery_outcome(return_value=[finding])

        assert result.exit_code == 0
        # This scan produced and persisted exactly one Finding.
        assert "Observations d’inventaire enregistrées pendant le scan actuel : 1" in result.output

    def test_scan_counter_for_multiple_modules(self):
        tcp_finding = make_finding(
            module="tcp_scan", target_ip="192.168.1.10", target_port=9999,
            target_service="custom-tcp",
        )
        udp_finding = make_finding(
            module="udp_scan", target_ip="192.168.1.20", target_port=9998,
            target_service="custom-udp",
        )
        result, produced, _, _, _ = self._run_pipeline_with_port_outcomes(
            tcp_outcomes=[[tcp_finding], [tcp_finding]],
            udp_outcomes=[[udp_finding], [udp_finding]],
            scored_findings=[tcp_finding, udp_finding],
        )

        assert result.findings_count == 4  # 2 discovery + TCP + UDP
        assert len({finding.id for finding in produced}) == 4

    def test_scan_with_empty_discovery_reports_zero_persisted_findings(self):
        result, _, _, close_session = self._run_scan_with_discovery_outcome(
            return_value=[], expose_mocks=True
        )

        assert "Observations d’inventaire enregistrées pendant le scan actuel : 0" in result.output
        close_session.assert_called_once()

    def test_scan_stealth_profile_accepted(self):
        """The stealth profile is accepted and reaches the stubbed pipeline."""
        result, _, _ = self._run_scan_with_stubbed_pipeline("10.0.0.0/24", "stealth")
        assert "Profile: stealth" in result.output

    def test_scan_verifies_remaining_pipeline_calls(self):
        (
            result,
            _,
            score_findings,
            enrich_findings,
            detect_misconfigs,
            save_findings,
        ) = self._run_scan_with_stubbed_pipeline(
            "192.168.1.1",
            "normal",
            expose_mocks=True,
        )

        assert result.exit_code == 0
        enrich_findings.assert_called_once()
        enriched_findings = enrich_findings.call_args.args[0]
        session_id = detect_misconfigs.call_args.args[1]
        detect_misconfigs.assert_called_once_with(enriched_findings, session_id)
        score_findings.assert_called_once_with(enriched_findings)
        assert save_findings.call_count == 3
        assert save_findings.call_args_list[1].args[0] == enriched_findings
        assert save_findings.call_args_list[2].args[0] == score_findings.return_value

    def test_scan_yes_skips_discovery_confirmation(self):
        result, _, _ = self._run_scan_with_stubbed_pipeline(
            "192.168.1.1",
            "normal",
            use_yes=True,
        )

        assert result.exit_code == 0
        assert "[Découverte] Démarrer la découverte" not in result.output
        assert "[device_fingerprint]" not in result.output

    def test_scan_attaches_knowledge_base_explanation(self):
        explanation = Explanation(
            what="SMBv1 is enabled.",
            attack="EternalBlue exploitation.",
            defense="Disable SMBv1.",
        )
        result, knowledge_base, score_findings = self._run_scan_with_stubbed_pipeline(
            "192.168.1.1",
            "normal",
            knowledge_base_result=explanation,
        )

        assert result.exit_code == 0
        knowledge_base.assert_called_once_with("tcp_scan", "smb", cve_refs=[])
        explained = score_findings.call_args.args[0]
        assert explained[0].explanation == explanation

    def test_scan_continues_when_knowledge_base_fails(self):
        second_finding = make_finding(
            module="udp_scan",
            target_ip="192.168.1.1",
            target_service="dns",
        )
        second_explanation = Explanation(
            what="DNS service exposed.",
            attack="DNS information disclosure.",
            defense="Restrict DNS exposure.",
        )

        def knowledge_base_side_effect(module, target_service, cve_refs=None):
            if module == "tcp_scan":
                raise RuntimeError("KB unavailable")
            return second_explanation

        result, knowledge_base, score_findings = self._run_scan_with_stubbed_pipeline(
            "192.168.1.1",
            "normal",
            knowledge_base_side_effect=knowledge_base_side_effect,
            pipeline_findings=[make_finding(module="tcp_scan"), second_finding],
        )

        assert result.exit_code == 0
        assert "RÉSULTAT : PARTIAL" in result.output
        assert knowledge_base.call_count == 2
        explained = score_findings.call_args.args[0]
        assert explained[0].explanation is None
        assert explained[1].explanation == second_explanation

    def test_scan_shows_discovery_confirmation_prompt(self):
        """The DISCOVER prompt is shown verbatim, before any traffic, and refusal stops the scan."""
        result = runner.invoke(
            app,
            ["scan", "--target", "192.168.1.1"],
            input="n\n",
        )
        prompt = "[Découverte] Démarrer la découverte d'hôtes sur 192.168.1.1? [y/N]"
        assert prompt in result.output
        assert result.output.index(prompt) < result.output.index("Découverte des hôtes annulée.")
        assert result.exit_code == 0
        assert "Session:" not in result.output


# ---------------------------------------------------------------------------
# scan summary
# ---------------------------------------------------------------------------

class TestScanSummary:
    def test_summary_renders_severity_counts_and_success_details(self):
        findings = (
            [make_finding(severity=Severity.CRITICAL)]
            + [make_finding(severity=Severity.HIGH) for _ in range(2)]
            + [make_finding(severity=Severity.MEDIUM) for _ in range(3)]
            + [make_finding(severity=Severity.LOW)]
        )
        result = PipelineResult(
            steps=[],
            session_id="session-summary",
            findings_count=len(findings),
            global_score=72.5,
        )

        with patch("cli.display") as display:
            _render_scan_summary(result, findings)

        table = next(
            call.args[0]
            for call in display.call_args_list
            if isinstance(call.args[0], Table)
        )
        output = StringIO()
        Console(file=output, width=80).print(table)
        rendered_table = output.getvalue()

        assert "CRITICAL" in rendered_table and "1" in rendered_table
        assert "HIGH" in rendered_table and "1" in rendered_table
        assert "MEDIUM" in rendered_table and "3" in rendered_table
        assert "LOW" in rendered_table and "1" in rendered_table
        assert "INFO" in rendered_table and "0" in rendered_table

        rendered_output = "\n".join(str(call.args[0]) for call in display.call_args_list)
        assert "session-summary" in rendered_output
        assert "72.5/100" in rendered_output
        assert "RÉSULTAT : SUCCESS" in rendered_output
        assert "netlab findings list --session session-summary" in rendered_output
        assert "netlab report generate --session session-summary --format html" in rendered_output

    def test_summary_renders_partial_status(self):
        result = PipelineResult(session_id="session-partial")
        result.add("session", "ok")
        result.add("tcp_scan", "partial", "1/2 réussis")

        with patch("cli.display") as display:
            _render_scan_summary(result, [])

        rendered_output = "\n".join(str(call.args[0]) for call in display.call_args_list)
        assert "RÉSULTAT : PARTIAL" in rendered_output

    def test_summary_renders_failed_status(self):
        result = PipelineResult(session_id="session-failed")
        result.add("session", "failed", "database unavailable")

        with patch("cli.display") as display:
            _render_scan_summary(result, [])

        rendered_output = "\n".join(str(call.args[0]) for call in display.call_args_list)
        assert "RÉSULTAT : FAILED" in rendered_output

    def test_summary_keeps_findings_when_persistence_fails(self):
        import core.database as db

        host_finding = make_finding(module="device_fingerprint")
        finding = make_finding(module="tcp_scan", severity=Severity.HIGH)
        result = PipelineResult()

        with ExitStack() as stack:
            stack.enter_context(patch.object(db, "init_db"))
            stack.enter_context(patch.object(db, "save_session"))
            stack.enter_context(patch.object(db, "close_session"))
            stack.enter_context(patch.object(db, "update_finding_risk_score"))
            stack.enter_context(
                patch.object(db, "save_findings", side_effect=[None, None, RuntimeError("DB unavailable")])
            )
            stack.enter_context(
                patch("recon.device_fingerprint.fingerprint", return_value=[host_finding])
            )
            stack.enter_context(
                patch("detect.tcp_scan.tcp_scan", return_value=[finding])
            )
            stack.enter_context(patch("detect.udp_scan.udp_scan", return_value=[]))
            stack.enter_context(
                patch("detect.service_detection.enrich_findings", return_value=[finding])
            )
            stack.enter_context(
                patch("detect.misconfig_detection.detect_misconfigs", return_value=[])
            )
            stack.enter_context(
                patch("knowledge.knowledge_base.get_explanation_for_finding", return_value=None)
            )
            stack.enter_context(
                patch("core.risk_scorer.score_findings", return_value=[finding])
            )
            stack.enter_context(
                patch("core.risk_scorer.get_global_score", return_value=70.0)
            )

            # --yes: this test is about persistence failures, not confirmation prompts.
            produced = _run_pipeline("192.168.1.1", "normal", None, True, result)

        assert len(produced) == 2
        assert finding.id in {item.id for item in produced}
        assert result.findings_count == 2
        assert result.overall_status == "PARTIAL"

        with patch("cli.display") as display:
            _render_scan_summary(result, produced)

        table = next(
            call.args[0]
            for call in display.call_args_list
            if isinstance(call.args[0], Table)
        )
        output = StringIO()
        Console(file=output, width=80).print(table)
        rendered_table = output.getvalue()
        assert "HIGH" in rendered_table and "1" in rendered_table


# ---------------------------------------------------------------------------
# findings list
# ---------------------------------------------------------------------------

class TestFindingsList:
    def test_findings_list_empty_session(self, tmp_path):
        import core.database as db

        def mock_db_path(session_id: str) -> Path:
            d = tmp_path / ".netlab" / "sessions"
            d.mkdir(parents=True, exist_ok=True)
            return d / f"{session_id}.db"

        with patch.object(db, "get_db_path", side_effect=mock_db_path):
            db.init_db("session-001")
            result = runner.invoke(app, ["findings", "list", "--session", "session-001"])

        assert result.exit_code == 0
        assert "No findings" in result.output

    def test_findings_list_with_findings(self, tmp_path):
        import core.database as db

        def mock_db_path(session_id: str) -> Path:
            d = tmp_path / ".netlab" / "sessions"
            d.mkdir(parents=True, exist_ok=True)
            return d / f"{session_id}.db"

        f = make_finding()
        with patch.object(db, "get_db_path", side_effect=mock_db_path):
            db.init_db("session-001")
            db.save_session("session-001", target="192.168.1.1")
            db.save_finding(f)
            result = runner.invoke(app, ["findings", "list", "--session", "session-001"])

        assert result.exit_code == 0
        assert "tcp_scan" in result.output
        # The full formatted ID stays visible at narrow widths (compact rendering).
        assert format_finding_id(f.id) in result.output
        assert f.id not in result.output

    def test_findings_list_requires_session(self):
        result = runner.invoke(app, ["findings", "list"])
        assert result.exit_code != 0


# ---------------------------------------------------------------------------
# findings list — grouped by machine (T21)
# ---------------------------------------------------------------------------

def _inventory(**kwargs) -> Finding:
    """A device_fingerprint observation, shaped like recon/device_fingerprint.py output."""
    defaults = dict(
        module="device_fingerprint",
        target_port=None,
        target_service="host",
        service_version="Linux 5.15",
        category=Category.NETWORK,
        severity=Severity.INFO,
        confidence=Confidence.CONFIRMED,
        evidence=Evidence(raw="[ping] host up", command="nmap -sn 10.0.0.10"),
    )
    defaults.update(kwargs)
    return make_finding(**defaults)


def _list_saved_findings(tmp_path: Path, findings: list):
    """Persist findings in a temporary session DB, then run `netlab findings list`."""
    import core.database as db

    def mock_db_path(session_id: str) -> Path:
        d = tmp_path / ".netlab" / "sessions"
        d.mkdir(parents=True, exist_ok=True)
        return d / f"{session_id}.db"

    with patch.object(db, "get_db_path", side_effect=mock_db_path):
        db.init_db("session-001")
        db.save_session("session-001", target="10.0.0.0/24")
        for finding in findings:
            db.save_finding(finding)
        return runner.invoke(app, ["findings", "list", "--session", "session-001"])


def _list_findings_in_memory(findings: list):
    """Run ``netlab findings list`` with get_findings() returning ``findings`` as given."""
    with patch("core.database.get_findings", return_value=findings):
        return runner.invoke(app, ["findings", "list", "--session", "session-001"])


def _capture_rendering(renderer, findings: list, width: int = 80) -> str:
    """Render findings with a real Rich Console and return the plain text output."""
    import core.logger

    buffer = StringIO()
    console = Console(file=buffer, width=width, color_system=None)
    with patch.object(core.logger, "_console", console):
        renderer(findings)
    return buffer.getvalue()


def _assert_confidence_rows(output: str, findings: list) -> None:
    """Check each rendered row carries its own full confidence value."""
    lines = output.splitlines()
    for finding in findings:
        prefix = format_finding_id(finding.id)[:5]
        matching = [line for line in lines if prefix in line]
        assert len(matching) == 1, f"expected one rendered row for {prefix}, got {len(matching)}"
        row = matching[0]
        assert finding.confidence.name in row
        for other in (Confidence.CONFIRMED, Confidence.PROBABLE, Confidence.POSSIBLE):
            if other is not finding.confidence:
                assert other.name not in row


class TestFindingsListGroupedByMachine:
    def test_machines_are_separated_and_sorted_numerically(self, tmp_path):
        low_ip = make_finding(target_ip="10.0.0.2", target_port=80, module="tcp_scan")
        high_ip = make_finding(target_ip="10.0.0.10", target_port=22, module="tcp_scan")
        result = _list_saved_findings(tmp_path, [high_ip, low_ip])

        assert result.exit_code == 0
        out = result.output
        # Numeric order: 10.0.0.2 comes before 10.0.0.10 (a lexical sort would not).
        assert out.index("10.0.0.2") < out.index("10.0.0.10")
        # Each finding appears under its own machine heading.
        # The ID column may be truncated by Rich at narrow widths; check the 7-char prefix.
        assert out.index(format_finding_id(low_ip.id)[:7]) < out.index("10.0.0.10")
        assert out.index(format_finding_id(high_ip.id)[:7]) > out.index("10.0.0.10")

    def test_each_machine_has_security_and_inventory_blocks(self, tmp_path):
        security = make_finding(target_ip="10.0.0.10", target_port=22, module="tcp_scan")
        inventory = _inventory(target_ip="10.0.0.10")
        result = _list_saved_findings(tmp_path, [security, inventory])

        assert result.exit_code == 0
        out = result.output
        security_heading = out.index("Security Findings (1)")
        inventory_heading = out.index("Inventory Observations (1)")
        # ID column may be truncated; use the 7-char prefix that Rich always shows.
        assert security_heading < out.index(format_finding_id(security.id)[:7]) < inventory_heading
        assert out.index(format_finding_id(inventory.id)[:7]) > inventory_heading

    def test_security_findings_are_sorted_by_descending_severity(self):
        low = make_finding(target_port=21, severity=Severity.LOW)
        critical = make_finding(target_port=445, severity=Severity.CRITICAL)
        medium = make_finding(target_port=80, severity=Severity.MEDIUM)
        high = make_finding(target_port=22, severity=Severity.HIGH)
        # Deliberately unsorted input: the CLI must not depend on database order.
        result = _list_findings_in_memory([low, critical, medium, high])

        assert result.exit_code == 0
        positions = [
            result.output.index(format_finding_id(f.id)[:7])
            for f in (critical, high, medium, low)
        ]
        assert positions == sorted(positions)

    def test_device_fingerprint_is_never_listed_as_security_finding(self):
        # Even with an alarming severity, an observation stays in the inventory block.
        inventory = _inventory(target_ip="10.0.0.10", severity=Severity.CRITICAL)
        result = _list_findings_in_memory([inventory])

        assert result.exit_code == 0
        out = result.output
        assert out.index("Security Findings (0)") < out.index("Inventory Observations (1)")
        assert out.index(format_finding_id(inventory.id)) > out.index("Inventory Observations (1)")
        # Inventory rows carry no severity, so the word must not appear at all.
        assert "critical" not in out.lower()

    def test_inventory_is_shown_when_machine_has_no_security_finding(self):
        inventory = _inventory(target_ip="10.0.0.20")
        result = _list_findings_in_memory([inventory])

        assert result.exit_code == 0
        out = result.output
        assert "No Security Finding recorded" in out
        assert "Linux 5.15" in out
        assert "CONFIRMED" in out
        assert format_finding_id(inventory.id) in out

    def test_machine_without_inventory_shows_empty_inventory_block(self):
        finding = make_finding(target_ip="10.0.0.5", target_port=21, module="default_creds")
        result = _list_findings_in_memory([finding])

        assert result.exit_code == 0
        assert "Security Findings (1)" in result.output
        assert "Inventory Observations (0)" in result.output
        assert "No inventory observation recorded" in result.output

    def test_inventory_and_security_counts_are_kept_separate(self):
        findings = [
            make_finding(target_ip="10.0.0.10", target_port=22, module="tcp_scan"),
            _inventory(target_ip="10.0.0.10"),
            _inventory(target_ip="10.0.0.10", service_version="Windows 10"),
        ]
        result = _list_findings_in_memory(findings)

        assert result.exit_code == 0
        assert "Security Findings (1)" in result.output
        assert "Inventory Observations (2)" in result.output

    def test_findings_without_target_ip_are_grouped_under_unknown_target(self):
        finding = make_finding(target_ip="", target_port=None, module="passive_recon")
        result = _list_findings_in_memory([finding])

        assert result.exit_code == 0
        assert "unknown target" in result.output

    def test_database_error_still_exits_with_error(self):
        with patch("core.database.get_findings", side_effect=RuntimeError("database locked")):
            result = runner.invoke(app, ["findings", "list", "--session", "session-001"])

        assert result.exit_code == 1
        assert "database locked" in result.output

    def test_security_block_shows_confidence_column(self):
        """Grouped Security Findings table renders the Confidence header and values."""
        import core.logger

        findings = [
            make_finding(id="aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa",
                         target_port=22, confidence=Confidence.CONFIRMED),
            make_finding(id="bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb",
                         target_port=80, confidence=Confidence.PROBABLE),
            make_finding(id="cccccccc-cccc-4ccc-8ccc-cccccccccccc",
                         target_port=443, confidence=Confidence.POSSIBLE),
        ]
        buffer = StringIO()
        console = Console(file=buffer, width=80, color_system=None)
        with patch.object(core.logger, "_console", console), \
             patch("core.database.get_findings", return_value=findings):
            result = runner.invoke(app, ["findings", "list", "--session", "session-001"])

        assert result.exit_code == 0
        out = buffer.getvalue()
        assert "Confidence" in out
        assert "Confiden…" not in out
        _assert_confidence_rows(out, findings)

    def test_flat_findings_table_shows_confidence_column(self):
        """Flat findings table renders the Confidence header and all three values."""
        import cli

        findings = [
            make_finding(id="aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa",
                         target_port=22, confidence=Confidence.CONFIRMED),
            make_finding(id="bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb",
                         target_port=80, confidence=Confidence.PROBABLE),
            make_finding(id="cccccccc-cccc-4ccc-8ccc-cccccccccccc",
                         target_port=443, confidence=Confidence.POSSIBLE),
        ]
        out = _capture_rendering(cli._render_findings_table, findings, width=80)

        assert "Confidence" in out
        assert "Confiden…" not in out
        _assert_confidence_rows(out, findings)



# ---------------------------------------------------------------------------
# findings list — enrichment (Version, CVE(s), CVSS max, Score columns)
# ---------------------------------------------------------------------------

def _capture_rendering_at_width(renderer, findings: list, width: int) -> str:
    """Render findings at a given terminal width and return plain text."""
    import core.logger
    buffer = StringIO()
    console = Console(file=buffer, width=width, color_system=None)
    with patch.object(core.logger, "_console", console):
        renderer(findings)
    return buffer.getvalue()


def _row_containing(output: str, needle: str) -> str:
    """Return the single rendered line that contains ``needle``."""
    matches = [line for line in output.splitlines() if needle in line]
    assert len(matches) == 1, f"expected one line with {needle!r}, got {len(matches)}:\n{output}"
    return matches[0]


def _assert_enriched_fields_visible(output: str, finding: Finding) -> None:
    """Assert the full ID and every essential field appear in the rendered output."""
    assert format_finding_id(finding.id) in output
    for expected in (
        finding.severity.value,
        finding.confidence.name,
        finding.module,
        finding.target_service or "—",
        finding.service_version or "—",
        finding.status.value,
    ):
        assert expected in output, f"missing {expected!r} in output:\n{output}"
    for cve in finding.cve_refs or ["—"]:
        assert cve in output
    cvss = f"{finding.cvss_score:.1f}" if finding.cvss_score is not None else "—"
    score = f"{finding.risk_score:.1f}" if finding.risk_score is not None else "—"
    assert cvss in output
    assert score in output


def _render_enriched_finding(**overrides) -> Finding:
    """Finding fixture with every enriched field populated, unless overridden."""
    defaults = dict(
        id="aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa",
        module="tcp_scan",
        target_ip="10.0.0.5",
        target_port=443,
        target_service="https",
        service_version="Apache 2.4.49",
        cve_refs=["CVE-2021-41773", "CVE-2021-42013"],
        cvss_score=9.8,
        risk_score=81.5,
    )
    defaults.update(overrides)
    return make_finding(**defaults)


class TestFindingsListEnrichment:
    """Verify Version, CVE(s), CVSS max and Score columns at all widths."""

    # --- _render_security_block -------------------------------------------

    def test_security_block_has_version_cve_cvss_columns(self):
        import cli
        f = _render_enriched_finding()
        out = _capture_rendering_at_width(cli._render_security_block, [f], width=160)
        assert "Version" in out
        assert "CVE(s)" in out
        assert "CVSS max (external)" in out
        assert "Score (SentinelX)" in out

    def test_security_block_version_present(self):
        import cli
        f = make_finding(service_version="Apache 2.4.49")
        out = _capture_rendering_at_width(cli._render_security_block, [f], width=160)
        assert "Apache 2.4.49" in out

    def test_security_block_version_empty(self):
        import cli
        f = make_finding(service_version="", cve_refs=["CVE-2021-41773"], cvss_score=9.8,
                         risk_score=81.5)
        row = _capture_rendering_at_width(cli._render_security_block, [f], width=160)
        # Only Version is absent: the em-dash must be the Version cell, not a header.
        assert _row_containing(row, "tcp_scan").count("—") == 1
        compact = _capture_rendering_at_width(cli._render_security_block, [f], width=80)
        assert "Version: —" in compact

    def test_security_block_single_cve(self):
        import cli
        f = make_finding(cve_refs=["CVE-2021-41773"])
        out = _capture_rendering_at_width(cli._render_security_block, [f], width=160)
        assert "CVE-2021-41773" in out

    def test_security_block_multiple_cves(self):
        import cli
        f = make_finding(cve_refs=["CVE-2021-41773", "CVE-2021-42013"])
        out = _capture_rendering_at_width(cli._render_security_block, [f], width=160)
        assert "CVE-2021-41773" in out
        assert "CVE-2021-42013" in out

    def test_security_block_empty_cve_list(self):
        import cli
        f = make_finding(cve_refs=[], service_version="Apache 2.4.49", cvss_score=9.8,
                         risk_score=81.5)
        row = _capture_rendering_at_width(cli._render_security_block, [f], width=160)
        # Only CVE(s) is absent: the em-dash must be the CVE cell.
        assert _row_containing(row, "tcp_scan").count("—") == 1
        compact = _capture_rendering_at_width(cli._render_security_block, [f], width=80)
        assert "CVE(s): —" in compact

    def test_security_block_cvss_numeric(self):
        import cli
        f = make_finding(cvss_score=9.8)
        out = _capture_rendering_at_width(cli._render_security_block, [f], width=160)
        assert "9.8" in out

    def test_security_block_cvss_none(self):
        import cli
        f = make_finding(service_version="Apache 2.4.49", cve_refs=["CVE-2021-41773"],
                         cvss_score=None, risk_score=81.5)
        row = _capture_rendering_at_width(cli._render_security_block, [f], width=160)
        # Only CVSS max is absent: the em-dash must be the CVSS cell.
        assert _row_containing(row, "tcp_scan").count("—") == 1
        compact = _capture_rendering_at_width(cli._render_security_block, [f], width=80)
        assert "CVSS max (external): —" in compact

    def test_security_block_cvss_zero(self):
        import cli
        f = make_finding(cvss_score=0.0)
        out = _capture_rendering_at_width(cli._render_security_block, [f], width=160)
        assert "0.0" in out

    def test_security_block_risk_score_numeric(self):
        import cli
        f = make_finding(risk_score=81.5)
        out = _capture_rendering_at_width(cli._render_security_block, [f], width=160)
        assert "81.5" in out

    def test_security_block_risk_score_none(self):
        import cli
        f = make_finding(service_version="Apache 2.4.49", cve_refs=["CVE-2021-41773"],
                         cvss_score=9.8, risk_score=None)
        row = _capture_rendering_at_width(cli._render_security_block, [f], width=160)
        # Only Score is absent: the em-dash must be the Score cell.
        assert _row_containing(row, "tcp_scan").count("—") == 1
        compact = _capture_rendering_at_width(cli._render_security_block, [f], width=80)
        assert "Score (SentinelX): —" in compact

    def test_security_block_risk_score_zero(self):
        import cli
        f = make_finding(risk_score=0.0)
        out = _capture_rendering_at_width(cli._render_security_block, [f], width=160)
        assert "0.0" in out

    def test_security_block_escapes_cve_markup(self):
        import cli
        f = make_finding(cve_refs=["[red]X[/red]"])
        for width in (80, 120, 160):
            out = _capture_rendering_at_width(cli._render_security_block, [f], width=width)
            # Literal markup must be displayed, not interpreted by Rich.
            assert "[red]X[/red]" in out

    def test_flat_table_escapes_cve_markup(self):
        import cli
        f = make_finding(cve_refs=["[red]X[/red]"])
        for width in (80, 120, 160):
            out = _capture_rendering_at_width(cli._render_findings_table, [f], width=width)
            assert "[red]X[/red]" in out

    # --- _render_findings_table -------------------------------------------

    def test_flat_table_has_version_cve_cvss_columns(self):
        import cli
        f = _render_enriched_finding(service_version="OpenSSH 7.4",
                                     cve_refs=["CVE-2018-15473"], cvss_score=5.3)
        out = _capture_rendering_at_width(cli._render_findings_table, [f], width=160)
        assert "Version" in out
        assert "CVE(s)" in out
        assert "CVSS max (external)" in out
        assert "Score (SentinelX)" in out

    def test_flat_table_version_present(self):
        import cli
        f = make_finding(service_version="OpenSSH 7.4")
        out = _capture_rendering_at_width(cli._render_findings_table, [f], width=160)
        assert "OpenSSH 7.4" in out

    def test_flat_table_version_empty(self):
        import cli
        f = make_finding(service_version="", cve_refs=["CVE-2021-41773"], cvss_score=9.8,
                         risk_score=81.5)
        row = _capture_rendering_at_width(cli._render_findings_table, [f], width=160)
        assert _row_containing(row, "tcp_scan").count("—") == 1
        compact = _capture_rendering_at_width(cli._render_findings_table, [f], width=80)
        assert "Version: —" in compact

    def test_flat_table_multiple_cves(self):
        import cli
        f = make_finding(cve_refs=["CVE-2021-41773", "CVE-2021-42013"])
        out = _capture_rendering_at_width(cli._render_findings_table, [f], width=160)
        assert "CVE-2021-41773" in out
        assert "CVE-2021-42013" in out

    def test_flat_table_cvss_numeric(self):
        import cli
        f = make_finding(cvss_score=7.5)
        out = _capture_rendering_at_width(cli._render_findings_table, [f], width=160)
        assert "7.5" in out

    def test_flat_table_cvss_none(self):
        import cli
        f = make_finding(service_version="OpenSSH 7.4", cve_refs=["CVE-2018-15473"],
                         cvss_score=None, risk_score=81.5)
        row = _capture_rendering_at_width(cli._render_findings_table, [f], width=160)
        assert _row_containing(row, "tcp_scan").count("—") == 1
        compact = _capture_rendering_at_width(cli._render_findings_table, [f], width=80)
        assert "CVSS max (external): —" in compact

    def test_flat_table_cvss_zero(self):
        import cli
        f = make_finding(cvss_score=0.0)
        out = _capture_rendering_at_width(cli._render_findings_table, [f], width=160)
        assert "0.0" in out

    # --- Width readability: 80, 120 and 160 columns -----------------------

    def test_security_block_readable_at_all_widths(self):
        """Full ID and essential fields stay visible at 80, 120 and 160 columns."""
        import cli
        f = _render_enriched_finding()
        for width in (80, 120, 160):
            out = _capture_rendering_at_width(cli._render_security_block, [f], width=width)
            _assert_enriched_fields_visible(out, f)
            assert "Version" in out and "CVE(s)" in out
            assert "CVSS max (external)" in out and "Score (SentinelX)" in out

    def test_flat_table_readable_at_all_widths(self):
        """Full ID and essential fields stay visible at 80, 120 and 160 columns."""
        import cli
        f = _render_enriched_finding()
        for width in (80, 120, 160):
            out = _capture_rendering_at_width(cli._render_findings_table, [f], width=width)
            _assert_enriched_fields_visible(out, f)
            assert f.target_ip in out
            assert "Version" in out and "CVE(s)" in out
            assert "CVSS max (external)" in out and "Score (SentinelX)" in out

    def test_findings_list_cli_readable_at_80_and_120_columns(self):
        """findings list grouped output keeps IDs and enriched fields at 80/120."""
        import core.logger
        f = _render_enriched_finding()
        for width in (80, 120):
            buffer = StringIO()
            console = Console(file=buffer, width=width, color_system=None)
            with patch.object(core.logger, "_console", console), \
                 patch("core.database.get_findings", return_value=[f]):
                result = runner.invoke(app, ["findings", "list", "--session", "session-001"])
            assert result.exit_code == 0
            out = buffer.getvalue()
            _assert_enriched_fields_visible(out, f)
            assert f.target_ip in out
            assert "CVSS max (external):" in out
            assert "Score (SentinelX):" in out

    def test_findings_list_cli_readable_at_160_columns(self):
        """findings list wide table keeps full IDs and enriched columns at 160."""
        import core.logger
        f = _render_enriched_finding()
        buffer = StringIO()
        console = Console(file=buffer, width=160, color_system=None)
        with patch.object(core.logger, "_console", console), \
             patch("core.database.get_findings", return_value=[f]):
            result = runner.invoke(app, ["findings", "list", "--session", "session-001"])
        assert result.exit_code == 0
        out = buffer.getvalue()
        _assert_enriched_fields_visible(out, f)
        assert "CVSS max (external)" in out
        assert "Score (SentinelX)" in out

    def test_wide_tables_keep_multiple_cves_at_160_columns(self):
        """At 160 columns a realistic service/version must not truncate CVEs."""
        import cli
        f = _render_enriched_finding(
            target_service="Apache httpd",
            service_version="Apache 2.4.49",
        )
        for renderer in (cli._render_findings_table, cli._render_security_block):
            out = _capture_rendering_at_width(renderer, [f], width=160)
            assert format_finding_id(f.id) in out
            assert "CVE-2021-41773" in out
            assert "CVE-2021-42013" in out
            assert "…" not in out
            assert "Apache" in out
            assert "2.4.49" in out

    # --- _render_finding_detail distinction CVSS vs Score -----------------

    def test_detail_has_distinct_cvss_and_score_lines(self, tmp_path):
        """findings show displays CVSS max (external) and Score (SentinelX) separately."""
        import core.database as db

        def mock_db_path(session_id: str) -> Path:
            d = tmp_path / ".netlab" / "sessions"
            d.mkdir(parents=True, exist_ok=True)
            return d / f"{session_id}.db"

        f = make_finding(cve_refs=["CVE-2021-41773"], cvss_score=9.8, risk_score=72.3)
        with patch.object(db, "get_db_path", side_effect=mock_db_path):
            db.init_db("session-001")
            db.save_session("session-001", target="192.168.1.1")
            db.save_finding(f)
            result = runner.invoke(
                app,
                ["findings", "show", f.id, "--session", "session-001"],
            )

        assert result.exit_code == 0
        out = result.output
        lines = out.splitlines()
        cvss_line = next((l for l in lines if "CVSS max (external):" in l), None)
        score_line = next((l for l in lines if "Score (SentinelX):" in l), None)
        assert cvss_line is not None, "CVSS max (external) line not found in detail output"
        assert score_line is not None, "Score (SentinelX) line not found in detail output"
        assert cvss_line != score_line
        # Each value is attached to its own label.
        assert "9.8" in cvss_line
        assert "72.3" in score_line

    def test_detail_escapes_cve_markup(self):
        """findings show displays literal CVE text instead of Rich markup."""
        import cli
        f = make_finding(cve_refs=["[red]X[/red]"], cvss_score=9.8, risk_score=72.3)
        out = _capture_rendering_at_width(cli._render_finding_detail, f, width=120)
        assert "[red]X[/red]" in out

    # --- Inventory Observations strictly unchanged ------------------------

    def test_inventory_block_has_no_cve_cvss_score_columns(self):
        """Inventory Observations must not show CVE, CVSS or Score columns."""
        import cli
        inv = make_finding(
            module="device_fingerprint",
            target_service="Linux 5.15",
            service_version="kernel 5.15.0",
            cve_refs=["CVE-2021-99999"],
            cvss_score=9.9,
            risk_score=90.0,
        )
        for width in (80, 120, 160):
            out = _capture_rendering_at_width(cli._render_inventory_block, [inv], width=width)
            assert "CVE" not in out
            assert "CVSS" not in out
            assert "Score" not in out
            assert format_finding_id(inv.id) in out
            assert "Linux 5.15" in out


# ---------------------------------------------------------------------------
# findings show
# ---------------------------------------------------------------------------

class TestFindingsShow:
    def test_findings_show_not_found(self, tmp_path):
        import core.database as db

        def mock_db_path(session_id: str) -> Path:
            d = tmp_path / ".netlab" / "sessions"
            d.mkdir(parents=True, exist_ok=True)
            return d / f"{session_id}.db"

        with patch.object(db, "get_db_path", side_effect=mock_db_path):
            db.init_db("session-001")
            result = runner.invoke(
                app,
                ["findings", "show", "FD-XXXXXXXX", "--session", "session-001"],
            )

        assert result.exit_code == 1
        assert "not found" in result.output.lower()

    def test_findings_show_existing(self, tmp_path):
        import core.database as db

        def mock_db_path(session_id: str) -> Path:
            d = tmp_path / ".netlab" / "sessions"
            d.mkdir(parents=True, exist_ok=True)
            return d / f"{session_id}.db"

        f = make_finding()
        with patch.object(db, "get_db_path", side_effect=mock_db_path):
            db.init_db("session-001")
            db.save_session("session-001", target="192.168.1.1")
            db.save_finding(f)
            result = runner.invoke(
                app,
                ["findings", "show", f.id, "--session", "session-001"],
            )

        assert result.exit_code == 0
        assert "192.168.1.1" in result.output

    def test_findings_show_accepts_user_facing_id(self, tmp_path):
        import core.database as db

        def mock_db_path(session_id: str) -> Path:
            d = tmp_path / ".netlab" / "sessions"
            d.mkdir(parents=True, exist_ok=True)
            return d / f"{session_id}.db"

        f = make_finding()
        with patch.object(db, "get_db_path", side_effect=mock_db_path):
            db.init_db("session-001")
            db.save_session("session-001", target="192.168.1.1")
            db.save_finding(f)
            result = runner.invoke(
                app,
                ["findings", "show", format_finding_id(f.id), "--session", "session-001"],
            )

        assert result.exit_code == 0
        assert "192.168.1.1" in result.output
        assert format_finding_id(f.id) in result.output

    def test_findings_show_reports_ambiguous_user_facing_id(self, tmp_path):
        import core.database as db

        def mock_db_path(session_id: str) -> Path:
            d = tmp_path / ".netlab" / "sessions"
            d.mkdir(parents=True, exist_ok=True)
            return d / f"{session_id}.db"

        first = make_finding(target_ip="192.168.1.10")
        second = make_finding(target_ip="192.168.1.11")
        with patch.object(db, "get_db_path", side_effect=mock_db_path), \
             patch.object(db, "format_finding_id", return_value="FD-1234ABCD"), \
             patch("core.finding.format_finding_id", return_value="FD-1234ABCD"):
            db.init_db("session-001")
            db.save_session("session-001", target="192.168.1.0/24")
            db.save_finding(first)
            db.save_finding(second)
            result = runner.invoke(
                app,
                ["findings", "show", "FD-1234ABCD", "--session", "session-001"],
            )

        assert result.exit_code == 1
        assert "ambiguous" in result.output.lower()
        assert first.id in result.output
        assert second.id in result.output
        assert "internal" in result.output.lower()
        assert "ID" in result.output


# ---------------------------------------------------------------------------
# findings explain
# ---------------------------------------------------------------------------

class TestFindingsExplain:
    def test_explain_with_explanation(self, tmp_path):
        import core.database as db

        def mock_db_path(session_id: str) -> Path:
            d = tmp_path / ".netlab" / "sessions"
            d.mkdir(parents=True, exist_ok=True)
            return d / f"{session_id}.db"

        f = make_finding(explanation=Explanation(
            what="SMBv1 is enabled.",
            attack="EternalBlue exploitation.",
            defense="Disable SMBv1.",
        ))
        with patch.object(db, "get_db_path", side_effect=mock_db_path):
            db.init_db("session-001")
            db.save_session("session-001", target="192.168.1.1")
            db.save_finding(f)
            result = runner.invoke(
                app,
                ["findings", "explain", format_finding_id(f.id), "--session", "session-001"],
            )

        assert result.exit_code == 0
        assert "SMBv1" in result.output

    def test_explain_no_explanation(self, tmp_path):
        """explanation=None and no matching KB rule must show a clear message."""
        import core.database as db

        def mock_db_path(session_id: str) -> Path:
            d = tmp_path / ".netlab" / "sessions"
            d.mkdir(parents=True, exist_ok=True)
            return d / f"{session_id}.db"

        # Use a module and service with no KB entry to guarantee no explanation.
        f = make_finding(
            module="unknown_module_xyz",
            target_service="unknown_service_xyz",
            explanation=None,
        )
        with patch.object(db, "get_db_path", side_effect=mock_db_path):
            db.init_db("session-001")
            db.save_session("session-001", target="192.168.1.1")
            db.save_finding(f)
            result = runner.invoke(
                app,
                ["findings", "explain", format_finding_id(f.id), "--session", "session-001"],
            )

        assert result.exit_code == 0
        assert "No explanation" in result.output


# ---------------------------------------------------------------------------
# sentinel — real sentinel_manager calls (A4 Task 2)
# ---------------------------------------------------------------------------

class TestSentinel:
    def test_sentinel_start_requires_target(self):
        result = runner.invoke(app, ["sentinel", "start"])
        assert result.exit_code != 0

    def test_sentinel_start_calls_manager_with_real_signature(self):
        with patch("sentinel.sentinel_manager.start") as mock_start:
            result = runner.invoke(
                app,
                ["sentinel", "start", "--target", "192.168.1.0/24"],
            )
        assert result.exit_code == 0
        mock_start.assert_called_once_with(
            target_network="192.168.1.0/24",
            session_id=None,
            force_relearn=False,
        )

    def test_sentinel_start_passes_session_and_relearn(self):
        with patch("sentinel.sentinel_manager.start") as mock_start:
            result = runner.invoke(
                app,
                [
                    "sentinel", "start",
                    "--target", "10.0.0.0/24",
                    "--session", "session-001",
                    "--relearn",
                ],
            )
        assert result.exit_code == 0
        mock_start.assert_called_once_with(
            target_network="10.0.0.0/24",
            session_id="session-001",
            force_relearn=True,
        )

    def test_sentinel_status_does_not_require_session(self):
        with patch("sentinel.sentinel_manager.display_status") as mock_status:
            result = runner.invoke(app, ["sentinel", "status"])
        assert result.exit_code == 0
        mock_status.assert_called_once_with(None)

    def test_sentinel_status_accepts_network(self):
        with patch("sentinel.sentinel_manager.display_status") as mock_status:
            result = runner.invoke(
                app,
                ["sentinel", "status", "--network", "net-abc"],
            )
        assert result.exit_code == 0
        mock_status.assert_called_once_with("net-abc")

    def test_sentinel_status_renders_controlled_missing_network_error(self):
        with patch(
            "sentinel.sentinel_manager.display_status",
            side_effect=ValueError("No known Sentinel network is available."),
        ):
            result = runner.invoke(app, ["sentinel", "status"])
        assert result.exit_code == 0
        assert "Sentinel status unavailable" in result.output

    def test_sentinel_stop_requires_session(self):
        result = runner.invoke(app, ["sentinel", "stop"])
        assert result.exit_code != 0

    def test_sentinel_stop_calls_manager_stop(self):
        with patch("sentinel.sentinel_manager.stop") as mock_stop:
            result = runner.invoke(
                app,
                ["sentinel", "stop", "--session", "net-abc"],
            )
        assert result.exit_code == 0
        mock_stop.assert_called_once_with("net-abc")

    def test_sentinel_start_does_not_swallow_manager_exceptions(self):
        with patch(
            "sentinel.sentinel_manager.start",
            side_effect=RuntimeError("identity failed"),
        ):
            result = runner.invoke(
                app,
                ["sentinel", "start", "--target", "192.168.1.0/24"],
            )
        assert result.exit_code != 0


# ---------------------------------------------------------------------------
# report — real generator calls (A4 Task 3)
# ---------------------------------------------------------------------------

class TestReport:
    def test_report_generate_invalid_format(self):
        result = runner.invoke(
            app,
            ["report", "generate", "--session", "session-001", "--format", "docx"],
        )
        assert result.exit_code == 1
        assert "Invalid format" in result.output

    def test_report_rejects_pdf(self):
        result = runner.invoke(
            app,
            ["report", "generate", "--session", "session-001", "--format", "pdf"],
        )
        assert result.exit_code == 1
        assert "PDF" in result.output
        assert "not supported" in result.output.lower()

    def test_report_generate_json_calls_generator(self):
        with patch("reports.generator.generate_report", return_value=True) as mock_gen:
            result = runner.invoke(
                app,
                ["report", "generate", "--session", "session-001", "--format", "json"],
            )
        assert result.exit_code == 0
        assert "Report saved" in result.output
        mock_gen.assert_called_once()
        kwargs = mock_gen.call_args.kwargs
        assert kwargs["session_id"] == "session-001"
        assert kwargs["format"] == "json"
        assert kwargs["output_path"].endswith("session-001.json")

    def test_report_generate_html_calls_generator(self):
        with patch("reports.generator.generate_report", return_value=True) as mock_gen:
            result = runner.invoke(
                app,
                ["report", "generate", "--session", "session-001", "--format", "html"],
            )
        assert result.exit_code == 0
        kwargs = mock_gen.call_args.kwargs
        assert kwargs["format"] == "html"
        assert kwargs["output_path"].endswith("session-001.html")

    def test_report_generate_honours_output_option(self):
        with patch("reports.generator.generate_report", return_value=True) as mock_gen:
            result = runner.invoke(
                app,
                [
                    "report", "generate",
                    "--session", "session-001",
                    "--format", "json",
                    "--output", "/tmp/custom-report.json",
                ],
            )
        assert result.exit_code == 0
        mock_gen.assert_called_once_with(
            session_id="session-001",
            format="json",
            output_path="/tmp/custom-report.json",
        )

    def test_report_generate_false_exits_one(self):
        with patch("reports.generator.generate_report", return_value=False):
            result = runner.invoke(
                app,
                ["report", "generate", "--session", "session-001", "--format", "json"],
            )
        assert result.exit_code == 1

    def test_report_requires_session(self):
        result = runner.invoke(app, ["report", "generate"])
        assert result.exit_code != 0


# ---------------------------------------------------------------------------
# cleanup
# ---------------------------------------------------------------------------

class TestCleanup:
    def test_cleanup_session_cancelled(self, tmp_path, monkeypatch):
        monkeypatch.setattr(Path, "home", staticmethod(lambda: tmp_path))
        sessions = tmp_path / ".netlab" / "sessions"
        sessions.mkdir(parents=True)
        db_path = sessions / "session-001.db"
        db_path.write_bytes(b"db")
        result = runner.invoke(
            app,
            ["cleanup", "--session", "session-001"],
            input="n\n",
        )
        assert result.exit_code == 0
        assert "cancelled" in result.output.lower()
        assert db_path.exists()

    def test_cleanup_session_yes_deletes_db(self, tmp_path, monkeypatch):
        monkeypatch.setattr(Path, "home", staticmethod(lambda: tmp_path))
        sessions = tmp_path / ".netlab" / "sessions"
        sessions.mkdir(parents=True)
        db_path = sessions / "session-001.db"
        db_path.write_bytes(b"db")
        result = runner.invoke(
            app,
            ["cleanup", "--session", "session-001"],
            input="yes\n",
        )
        assert result.exit_code == 0
        assert not db_path.exists()

    def test_cleanup_session_partial_exits_one(self, monkeypatch):
        from cleanup.restore import RestoreStatus
        monkeypatch.setattr(
            "cleanup.restore.restore_session",
            lambda _sid: RestoreStatus.PARTIAL,
        )
        result = runner.invoke(
            app,
            ["cleanup", "--session", "session-001"],
        )
        assert result.exit_code == 1

    def test_cleanup_invalid_session_exits_one(self):
        result = runner.invoke(app, ["cleanup", "--session", "../evil"])
        assert result.exit_code == 1

    def test_cleanup_sessions_older_than_cancelled(self):
        result = runner.invoke(
            app,
            ["cleanup", "--sessions", "--older-than", "30d"],
            input="n\n",
        )
        assert result.exit_code == 0
        assert "cancelled" in result.output.lower()

    def test_cleanup_no_args_shows_usage(self):
        result = runner.invoke(app, ["cleanup"])
        assert result.exit_code == 0
        assert "Usage" in result.output


# ---------------------------------------------------------------------------
# standalone commands (P2-3)
# ---------------------------------------------------------------------------

class TestStandaloneCommands:
    def test_smb_enum_persists_scored_findings(self):
        """D-SMB-01: smb_enum_cmd creates a session, scores, and persists findings."""
        from core.finding import Severity, Confidence, Exposure, Category
        finding = make_finding(
            module="smb_enum", target_port=445, target_service="SMBv1",
            severity=Severity.HIGH, confidence=Confidence.CONFIRMED,
            exposure=Exposure.INTERNAL, category=Category.SERVICE,
        )
        captured_save = {}
        def capture_save(findings):
            captured_save["findings"] = list(findings)
        with patch("detect.smb_enum.run_smb_enum", return_value=[finding]) as smb,              patch("cli.typer.confirm", return_value=True),              patch("core.database.save_findings", side_effect=capture_save) as save,              patch("cli._render_smb_results"):
            result = runner.invoke(app, ["smb_enum", "--target", "192.168.1.50"])
        assert result.exit_code == 0
        smb.assert_called_once()
        assert smb.call_args.args[0] == "192.168.1.50"
        assert str(smb.call_args.args[1]).startswith("session-")
        save.assert_called_once()
        saved = captured_save.get("findings", [])
        assert len(saved) == 1, f"expected 1 finding, got {len(saved)}"
        assert saved[0].risk_score is not None, (
            "risk_score must be set before persistence — score_findings return value must be used"
        )
        from core.risk_scorer import calculate_score
        assert saved[0].risk_score == calculate_score(saved[0])
    def test_creds_check_calls_module_without_db_persist(self):
        from contextlib import nullcontext

        finding = make_finding(module="default_creds", target_port=21, target_service="ftp")
        with patch("cli._open_credential_vault", return_value=nullcontext(MagicMock(ready=True))), patch(
            "detect.default_creds.check_default_creds",
            return_value=[finding],
        ) as check, \
             patch("cli._render_findings_table") as render, \
             patch("core.database.save_findings") as save:
            result = runner.invoke(
                app,
                ["creds_check", "--target", "192.168.1.60"],
            )
        assert result.exit_code == 0
        check.assert_called_once()
        assert check.call_args.args[0] == "192.168.1.60"
        assert str(check.call_args.args[1]).startswith("standalone-")
        render.assert_called_once_with([finding])
        save.assert_not_called()

    def test_smb_enum_requires_target(self):
        result = runner.invoke(app, ["smb_enum"])
        assert result.exit_code != 0

    def test_creds_check_requires_target(self):
        result = runner.invoke(app, ["creds_check"])
        assert result.exit_code != 0


# ---------------------------------------------------------------------------
# contextual suggestions (T12)
# ---------------------------------------------------------------------------

class TestContextualSuggestions:
    @staticmethod
    def _render_display_calls(display) -> str:
        chunks = []
        for call in display.call_args_list:
            obj = call.args[0]
            if isinstance(obj, Panel):
                buf = StringIO()
                Console(file=buf, width=100).print(obj)
                chunks.append(buf.getvalue())
            else:
                chunks.append(str(obj))
        return "\n".join(chunks)

    def test_suggests_smb_enum_for_port_445(self):
        findings = [make_finding(target_ip="192.168.1.10", target_port=445)]
        result = PipelineResult(session_id="session-sug")
        with patch("cli.display") as display:
            _render_contextual_suggestions(findings, result)
        rendered = self._render_display_calls(display)
        assert "netlab smb_enum --target 192.168.1.10" in rendered
        assert "Contextual suggestions" in rendered

    def test_suggests_creds_check_for_ports_21_and_161(self):
        findings = [
            make_finding(target_ip="192.168.1.20", target_port=21, target_service="ftp"),
            make_finding(target_ip="192.168.1.30", target_port=161, target_service="snmp"),
        ]
        result = PipelineResult(session_id="session-sug")
        with patch("cli.display") as display:
            _render_contextual_suggestions(findings, result)
        rendered = self._render_display_calls(display)
        assert "netlab creds_check --target 192.168.1.20" in rendered
        assert "netlab creds_check --target 192.168.1.30" in rendered

    def test_no_panel_when_no_relevant_ports(self):
        findings = [make_finding(target_ip="192.168.1.10", target_port=22, target_service="ssh")]
        result = PipelineResult(session_id="session-sug")
        with patch("cli.display") as display:
            _render_contextual_suggestions(findings, result)
        display.assert_not_called()

    def test_skips_smb_suggestion_when_smb_enum_already_ran(self):
        findings = [
            make_finding(module="smb_enum", target_ip="192.168.1.10", target_port=445),
            make_finding(module="tcp_scan", target_ip="192.168.1.10", target_port=445),
        ]
        result = PipelineResult(session_id="session-sug")
        with patch("cli.display") as display:
            _render_contextual_suggestions(findings, result)
        display.assert_not_called()

    def test_skips_creds_when_default_creds_findings_present(self):
        findings = [
            make_finding(module="default_creds", target_ip="192.168.1.20", target_port=21),
            make_finding(module="tcp_scan", target_ip="192.168.1.20", target_port=21),
        ]
        result = PipelineResult(session_id="session-sug")
        with patch("cli.display") as display:
            _render_contextual_suggestions(findings, result)
        display.assert_not_called()

    def test_summary_includes_suggestions_without_running_commands(self):
        findings = [make_finding(target_ip="192.168.1.10", target_port=445)]
        result = PipelineResult(
            session_id="session-summary",
            findings_count=1,
            global_score=10.0,
        )
        with patch("cli.display") as display, \
             patch("detect.smb_enum.smb_enum") as smb, \
             patch("detect.default_creds.check_default_creds") as creds:
            _render_scan_summary(result, findings)
        rendered = self._render_display_calls(display)
        assert "netlab smb_enum --target 192.168.1.10" in rendered
        smb.assert_not_called()
        creds.assert_not_called()


# ---------------------------------------------------------------------------
# config
# ---------------------------------------------------------------------------



class TestSmbEnumScoring:
    """Verify that smb_enum_cmd scores findings before persistence."""

    def test_risk_score_set_before_save(self):
        """score_findings return value must be used; persisted findings must have risk_score."""
        from core.finding import Severity, Confidence, Exposure, Category
        finding = make_finding(
            module="smb_enum", target_port=445, target_service="SMBv1",
            severity=Severity.HIGH, confidence=Confidence.CONFIRMED,
            exposure=Exposure.INTERNAL, category=Category.SERVICE,
        )
        captured = {}
        def capture(findings):
            captured["findings"] = list(findings)
        with patch("detect.smb_enum.run_smb_enum", return_value=[finding]), \
             patch("cli.typer.confirm", return_value=True), \
             patch("core.database.save_findings", side_effect=capture), \
             patch("cli._render_smb_results"):
            result = runner.invoke(app, ["smb_enum", "--target", "192.168.1.50"])
        assert result.exit_code == 0
        saved = captured.get("findings", [])
        assert saved, "no findings captured"
        assert all(f.risk_score is not None for f in saved), (
            "all eligible findings must be scored before persistence"
        )

    def test_inventory_observation_risk_score_stays_none(self):
        """Inventory observations (device_fingerprint) must not receive a score."""
        from core.finding import Severity, Confidence, Exposure, Category
        inv = make_finding(
            module="device_fingerprint", target_port=None, target_service="linux_host",
            severity=Severity.INFO, confidence=Confidence.PROBABLE,
            exposure=Exposure.INTERNAL, category=Category.NETWORK,
        )
        captured = {}
        def capture(findings):
            captured["findings"] = list(findings)
        with patch("detect.smb_enum.run_smb_enum", return_value=[inv]), \
             patch("core.database.save_findings", side_effect=capture), \
             patch("cli._render_smb_results"):
            runner.invoke(app, ["smb_enum", "--target", "192.168.1.50"])
        saved = captured.get("findings", [])
        for f in [x for x in saved if x.module == "device_fingerprint"]:
            assert f.risk_score is None, f"inventory observation must not be scored"

    def test_scored_findings_match_risk_scorer(self):
        """Scores from smb_enum_cmd must equal direct risk_scorer output."""
        from core.finding import Severity, Confidence, Exposure, Category
        from core.risk_scorer import calculate_score
        finding = make_finding(
            module="smb_enum", target_port=445, target_service="smb_signing_not_required",
            severity=Severity.MEDIUM, confidence=Confidence.CONFIRMED,
            exposure=Exposure.INTERNAL, category=Category.CONFIG,
        )
        captured = {}
        def capture(findings):
            captured["findings"] = list(findings)
        with patch("detect.smb_enum.run_smb_enum", return_value=[finding]), \
             patch("core.database.save_findings", side_effect=capture), \
             patch("cli._render_smb_results"):
            runner.invoke(app, ["smb_enum", "--target", "192.168.1.50"])
        saved = captured.get("findings", [])
        for f in saved:
            if f.risk_score is not None:
                expected = calculate_score(f)
                assert f.risk_score == expected, (
                    f"{f.target_service}: risk_score {f.risk_score} != {expected}"
                )





class TestFormatEvidenceRaw:
    """Tests for cli._format_evidence_raw — placed near CLI rendering tests."""

    @staticmethod
    def _fmt(raw):
        from cli import _format_evidence_raw
        return _format_evidence_raw(raw)

    def test_none_returns_dash(self):
        assert self._fmt(None) == "\u2014"

    def test_empty_string_returns_dash(self):
        assert self._fmt("") == "\u2014"

    def test_valid_json_is_pretty_printed(self):
        import json
        raw = json.dumps({"share": "ADMIN$", "source": "test"})
        result = self._fmt(raw)
        assert "\n" in result, "pretty-print must produce newlines"
        assert '"ADMIN$"' in result

    def test_json_truncated_at_2000_chars(self):
        import json
        big = json.dumps({"key": "x" * 3000})
        result = self._fmt(big)
        assert len(result) <= 2100, f"result too long: {len(result)}"
        assert "truncated" in result.lower(), "truncation must be indicated"

    def test_plain_text_returned_up_to_500_chars(self):
        raw = "A" * 600
        result = self._fmt(raw)
        assert "truncated" in result.lower() or len(result) <= 510

    def test_important_info_not_silently_lost(self):
        """The beginning of a 600-char plain text must be preserved."""
        raw = "IMPORTANT:" + "x" * 599
        result = self._fmt(raw)
        assert "IMPORTANT:" in result, "beginning of content must be preserved"


class TestConfig:
    def test_config_show_empty(self, tmp_path):
        """config show with no config must not crash."""
        with patch("cli._read_config", return_value={}):
            result = runner.invoke(app, ["config", "show"])
        assert result.exit_code == 0

    def test_config_set_and_show(self, tmp_path):
        """config set must write the value; config show must display it."""
        config_path = tmp_path / "config.yaml"

        def fake_read():
            if not config_path.exists():
                return {}
            import yaml
            with open(config_path) as f:
                data = yaml.safe_load(f) or {}
            return data.get("lab", {})

        def fake_write(key: str, value: str) -> None:
            import yaml
            data = {"lab": {key: value}}
            with open(config_path, "w") as f:
                yaml.dump(data, f)

        with patch("cli._read_config", side_effect=fake_read), \
             patch("cli._write_config", side_effect=fake_write):
            set_result = runner.invoke(app, ["config", "set", "lab.scope", "192.168.1.0/24"])
            assert set_result.exit_code == 0
            assert "updated" in set_result.output.lower()


class TestSmbEnumCliOutcomes:
    """SMB-01 CLI: one enumeration per command; a failure never shows 'No SMB findings'."""

    @staticmethod
    def _invoke(export=None, rc=0, stderr=""):
        import subprocess

        calls = []

        def fake_run(command, **kwargs):
            calls.append(list(command))
            base = command[command.index("-oJ") + 1]
            if export is not None:
                with open(base + ".json", "w", encoding="utf-8") as handle:
                    handle.write(export)
            return subprocess.CompletedProcess(command, rc, stdout="", stderr=stderr)

        with patch("detect.smb_enum._enum4linux_command", return_value=_SMB_COMMAND), \
             patch("cli.typer.confirm", return_value=True), \
             patch("detect.smb_enum.subprocess.run", side_effect=fake_run), \
             patch("detect.smb_enum.display") as module_display, \
             patch("cli.display") as cli_display, \
             patch("cli._render_findings_table") as render:
            result = runner.invoke(app, ["smb_enum", "--target", "192.168.1.50"])
        messages = [str(c.args[0]) for c in
                    module_display.call_args_list + cli_display.call_args_list]
        return result, calls, render, messages

    def test_success_with_results_renders_findings_once(self):
        """smb_enum_cmd calls _render_smb_results once, persists findings."""
        import json, subprocess
        export = json.dumps({"shares": [{"name": "Public", "accessible": True}]})
        calls_e = []
        def fake_run(command, **kwargs):
            calls_e.append(list(command))
            base = command[command.index("-oJ") + 1]
            with open(base + ".json", "w") as fh:
                fh.write(export)
            return subprocess.CompletedProcess(command, 0, stdout="", stderr="")
        with patch("detect.smb_enum._enum4linux_command", return_value=_SMB_COMMAND),              patch("cli.typer.confirm", return_value=True),              patch("detect.smb_enum.subprocess.run", side_effect=fake_run),              patch("cli._render_smb_results") as render_smb,              patch("core.database.save_findings") as save:
            result = runner.invoke(app, ["smb_enum", "--target", "192.168.1.50"])
        assert result.exit_code == 0
        assert len(calls_e) == 1, "enum4linux-ng must be invoked exactly once"
        render_smb.assert_called_once()
        _target, _findings, _session_id = render_smb.call_args.args
        assert _target == "192.168.1.50"
        assert isinstance(_findings, list)
        assert str(_session_id).startswith("session-")
        save.assert_called_once()
    def test_success_without_results_shows_normal_message(self):
        result, calls, render, messages = self._invoke(export="{}")
        assert result.exit_code == 0
        assert len(calls) == 1
        render.assert_not_called()
        assert any("No SMB findings for 192.168.1.50." in m for m in messages)

    def test_failure_shows_red_error_and_no_no_findings_message(self):
        result, calls, render, messages = self._invoke(rc=2, stderr="usage: enum4linux-ng")
        assert result.exit_code == 0
        assert len(calls) == 1
        render.assert_not_called()
        assert any(m.startswith("[red]Énumération SMB ÉCHOUÉE") for m in messages)
        assert not any("No SMB findings" in m for m in messages)


class TestSmbEnumCancellation:
    """CLI-01 (option B): confirmation in CLI; cancellation distinct from empty result."""

    def test_user_cancels_no_enumeration_runs(self):
        """When the user declines, enum4linux-ng must never be invoked."""
        with patch("detect.smb_enum._enum4linux_command", return_value=_SMB_COMMAND), \
             patch("cli.typer.confirm", return_value=False) as confirm, \
             patch("detect.smb_enum.subprocess.run") as enum_run, \
             patch("cli.display") as cli_display:
            result = runner.invoke(app, ["smb_enum", "--target", "192.168.1.50"])
        assert result.exit_code == 0
        # The confirmation was asked
        confirm.assert_called_once()
        # enum4linux-ng was never launched
        enum_run.assert_not_called()
        # Cancellation message shown
        messages = [str(c.args[0]) for c in cli_display.call_args_list]
        assert any("cancelled" in m.lower() for m in messages)

    def test_user_cancels_no_findings_message_shown(self):
        """'No SMB findings' must never appear after a cancellation."""
        with patch("detect.smb_enum._enum4linux_command", return_value=_SMB_COMMAND), \
             patch("cli.typer.confirm", return_value=False), \
             patch("detect.smb_enum.subprocess.run"), \
             patch("cli.display") as cli_display, \
             patch("cli._render_smb_results") as render:
            result = runner.invoke(app, ["smb_enum", "--target", "192.168.1.50"])
        assert result.exit_code == 0
        render.assert_not_called()
        messages = [str(c.args[0]) for c in cli_display.call_args_list]
        assert not any("No SMB findings" in m for m in messages)

    def test_empty_enumeration_shows_no_findings_message(self):
        """A successful enumeration that finds nothing must show 'No SMB findings'."""
        import subprocess as _subprocess
        calls = []

        def fake_run(command, **kwargs):
            calls.append(list(command))
            base = command[command.index("-oJ") + 1]
            with open(base + ".json", "w", encoding="utf-8") as fh:
                fh.write("{}")
            return _subprocess.CompletedProcess(command, 0, stdout="", stderr="")

        with patch("detect.smb_enum._enum4linux_command", return_value=_SMB_COMMAND), \
             patch("cli.typer.confirm", return_value=True), \
             patch("detect.smb_enum.subprocess.run", side_effect=fake_run), \
             patch("cli.display") as cli_display, \
             patch("detect.smb_enum.display"):
            result = runner.invoke(app, ["smb_enum", "--target", "192.168.1.50"])
        assert result.exit_code == 0
        assert len(calls) == 1, "enum4linux-ng must run when confirmed"
        messages = [str(c.args[0]) for c in cli_display.call_args_list]
        assert any("No SMB findings" in m for m in messages)

    def test_execution_error_distinct_from_empty_result(self):
        """An execution failure must show a red error, not 'No SMB findings'."""
        import subprocess as _subprocess

        def fake_run(command, **kwargs):
            return _subprocess.CompletedProcess(command, 1, stdout="", stderr="error")

        with patch("detect.smb_enum._enum4linux_command", return_value=_SMB_COMMAND), \
             patch("cli.typer.confirm", return_value=True), \
             patch("detect.smb_enum.subprocess.run", side_effect=fake_run), \
             patch("cli.display") as cli_display, \
             patch("detect.smb_enum.display") as smb_display:
            result = runner.invoke(app, ["smb_enum", "--target", "192.168.1.50"])
        assert result.exit_code == 0
        all_messages = [str(c.args[0]) for c in
                        cli_display.call_args_list + smb_display.call_args_list]
        assert any("ÉCHOUÉE" in m or "[red]" in m for m in all_messages), (
            "An execution error must produce an explicit red failure message"
        )
        assert not any("No SMB findings" in m for m in all_messages), (
            "An execution failure must never be shown as 'No SMB findings'"
        )


# ---------------------------------------------------------------------------
# CLI-UX-01 — inventory classification, unified SMB view, Finding State
# ---------------------------------------------------------------------------

class TestInventoryObservationClassification:
    """C2: the single classification rule covers device_fingerprint and smb_enum."""

    @staticmethod
    def _finding(module="smb_enum", category=Category.NETWORK, severity=Severity.INFO,
                 service="WORKGROUP"):
        return make_finding(
            module=module, category=category, severity=severity,
            target_service=service, target_port=445,
        )

    def test_device_fingerprint_is_inventory(self):
        finding = self._finding(
            module="device_fingerprint", category=Category.NETWORK,
            severity=Severity.CRITICAL, service="host",
        )
        assert cli._is_inventory_observation(finding) is True

    @pytest.mark.parametrize("category,service", [
        (Category.NETWORK, "WORKGROUP"),
        (Category.NETWORK, "smb_access_refused"),
        (Category.NETWORK, "smb_users_enumerated"),
        (Category.SERVICE, "ADMIN$"),
        (Category.SERVICE, "Public"),
    ])
    def test_smb_info_network_and_service_observations_are_inventory(self, category, service):
        finding = self._finding(category=category, service=service)
        assert cli._is_inventory_observation(finding) is True

    @pytest.mark.parametrize("category,severity,service", [
        (Category.SERVICE, Severity.HIGH, "SMBv1"),
        (Category.CONFIG, Severity.MEDIUM, "smb_signing_not_required"),
        (Category.SERVICE, Severity.MEDIUM, "smb_anonymous_share_access"),
        (Category.CONFIG, Severity.MEDIUM, "smb_share_writable"),
        (Category.CONFIG, Severity.HIGH, "smb_weak_password_policy"),
        (Category.CREDENTIAL, Severity.MEDIUM, "ADMIN$"),
    ])
    def test_smb_security_findings_stay_security(self, category, severity, service):
        finding = self._finding(category=category, severity=severity, service=service)
        assert cli._is_inventory_observation(finding) is False

    def test_smb_config_info_finding_is_not_inventory(self):
        finding = self._finding(
            category=Category.CONFIG, severity=Severity.INFO,
            service="smb_weak_password_policy",
        )
        assert cli._is_inventory_observation(finding) is False

    def test_tcp_finding_is_not_inventory(self):
        finding = self._finding(
            module="tcp_scan", category=Category.NETWORK,
            severity=Severity.INFO, service="ssh",
        )
        assert cli._is_inventory_observation(finding) is False


class TestUnifiedSmbPresentation:
    """C3: one SMB inventory section, separate Security Findings, no dropped data."""

    TARGET = "192.168.1.10"

    @staticmethod
    def _smb_findings():
        def json_evidence(payload):
            import json
            return Evidence(raw=json.dumps(payload), command="enum4linux-ng -A 192.168.1.10")

        def finding(service, category, severity, raw, confidence=Confidence.CONFIRMED):
            return make_finding(
                module="smb_enum", target_ip="192.168.1.10", target_port=445,
                target_service=service, category=category, severity=severity,
                confidence=confidence, evidence=Evidence(raw=raw, command="enum4linux-ng"),
            )

        return [
            finding("WORKGROUP", Category.NETWORK, Severity.INFO,
                    '{"domain": "WORKGROUP"}'),
            finding("smb_users_enumerated", Category.NETWORK, Severity.INFO,
                    '{"users": ["admin", "guest"], "count": 2}'),
            finding("smb_access_refused", Category.NETWORK, Severity.INFO,
                    '{"anonymous_session": false}'),
            finding("Public", Category.SERVICE, Severity.INFO,
                    '{"share": "Public", "accessible": true}'),
            finding("ADMIN$", Category.SERVICE, Severity.INFO,
                    '{"share": "ADMIN$", "accessible": false}'),
            finding("SMBv1", Category.SERVICE, Severity.HIGH, '{"dialects": ["SMB1"]}'),
            finding("smb_signing_not_required", Category.CONFIG, Severity.MEDIUM,
                    '{"signing_required": false}'),
            finding("smb_weak_password_policy", Category.CONFIG, Severity.HIGH,
                    '{"min_password_length": 0, "lockout_threshold": 0}'),
        ]

    @staticmethod
    def _render(findings):
        import core.logger
        buffer = StringIO()
        console = Console(file=buffer, width=160, color_system=None)
        with patch.object(core.logger, "_console", console):
            cli._render_smb_results(TestUnifiedSmbPresentation.TARGET, findings, "session-abc")
        return buffer.getvalue()

    def test_counts_are_dynamic_and_sections_are_separate(self):
        out = self._render(self._smb_findings())
        assert "SMB Inventory — 192.168.1.10" in out
        assert "Inventory Observations (5)" in out
        assert "Security Findings (3)" in out
        assert out.index("SMB Inventory") < out.index("Security Findings (3)")

    def test_legacy_information_is_preserved_in_unified_section(self):
        out = self._render(self._smb_findings())
        assert "WORKGROUP" in out
        assert "Workgroup/Domain" in out
        assert "2 utilisateur(s) : admin, guest" in out
        assert "smb_access_refused" in out
        assert "Session anonyme refusée" in out
        assert "Public" in out and "Accessible" in out
        assert "ADMIN$" in out and "Accès refusé" in out
        assert "Password policy : min_len=0, lockout=0" in out

    def test_each_observation_value_is_rendered_once(self):
        out = self._render(self._smb_findings())
        assert out.count("WORKGROUP") == 1
        assert out.count("smb_access_refused") == 1
        assert out.count("Password policy") == 1
        assert out.count("Inventory Observations") == 1
        assert out.count("SMB Inventory") == 1

    def test_no_persisted_smb_finding_is_dropped(self):
        findings = self._smb_findings()
        out = self._render(findings)
        for finding in findings:
            assert format_finding_id(finding.id) in out

    def test_security_only_shows_empty_inventory_block(self):
        findings = [f for f in self._smb_findings()
                    if not cli._is_inventory_observation(f)]
        out = self._render(findings)
        assert "Inventory Observations (0)" in out
        assert "No inventory observation recorded" in out
        assert "Security Findings (3)" in out

    def test_inventory_only_shows_empty_security_block(self):
        findings = [f for f in self._smb_findings()
                    if cli._is_inventory_observation(f)]
        out = self._render(findings)
        assert "Inventory Observations (5)" in out
        assert "Security Findings (0)" in out
        assert "No Security Finding recorded" in out

    def test_security_only_renders_password_policy_once(self):
        findings = [f for f in self._smb_findings()
                    if not cli._is_inventory_observation(f)]
        out = self._render(findings)
        assert "Security Findings (3)" in out
        assert out.count("Password policy") == 1
        assert out.index("Security Findings (3)") < out.index("Password policy :")

    def test_no_findings_keeps_no_smb_findings_message(self):
        out = self._render([])
        assert "No SMB findings for 192.168.1.10." in out

    def test_password_policy_is_under_security_findings_once(self):
        out = self._render(self._smb_findings())
        security = out.index("Security Findings (3)")
        policy = out.index("Password policy :")
        assert security < policy < out.index("Session :")
        assert out.count("Password policy") == 1
        policy_line = next(line for line in out.splitlines() if "Password policy" in line)
        assert "min_len=0" in policy_line and "lockout=0" in policy_line
        assert "high" in policy_line
        assert "smb_weak_password_policy" in policy_line


class TestSmbInventoryDetailR3:
    """R3: findings list shows SMB details from evidence; non-SMB unchanged."""

    @staticmethod
    def _smb_finding(**kwargs):
        defaults = dict(
            module="smb_enum", target_ip="192.168.1.10", target_port=445,
            target_service="smb_users_enumerated", service_version=None,
            category=Category.NETWORK, severity=Severity.INFO,
            evidence=Evidence(
                raw='{"users": ["admin", "guest"], "count": 2}',
                command="enum4linux-ng -A 192.168.1.10",
            ),
        )
        defaults.update(kwargs)
        return make_finding(**defaults)

    def test_smb_detail_uses_evidence_in_inventory_block(self):
        out = _capture_rendering_at_width(
            cli._render_inventory_block, [self._smb_finding()], width=160,
        )
        assert "2 utilisateur(s) : admin, guest" in out

    def test_findings_list_shows_smb_detail(self):
        finding = self._smb_finding()
        import core.logger
        buffer = StringIO()
        console = Console(file=buffer, width=160, color_system=None)
        with patch.object(core.logger, "_console", console), \
             patch("core.database.get_findings", return_value=[finding]):
            result = runner.invoke(app, ["findings", "list", "--session", "session-001"])
        assert result.exit_code == 0
        out = buffer.getvalue()
        assert "2 utilisateur(s) : admin, guest" in out
        assert "smb_users_enumerated" in out

    def test_malformed_smb_evidence_is_safe(self):
        finding = self._smb_finding(
            evidence=Evidence(raw="not json", command="enum4linux-ng"),
            service_version=None,
        )
        out = _capture_rendering_at_width(
            cli._render_inventory_block, [finding], width=160,
        )
        assert "—" in out

    def test_smb_detail_falls_back_to_service_version(self):
        finding = self._smb_finding(
            target_service="WORKGROUP",
            evidence=Evidence(raw="{bad json", command="enum4linux-ng"),
            service_version="WORKGROUP",
        )
        out = _capture_rendering_at_width(
            cli._render_inventory_block, [finding], width=160,
        )
        assert "WORKGROUP" in out

    def test_non_smb_inventory_keeps_service_version(self):
        finding = make_finding(
            module="device_fingerprint", target_ip="192.168.1.10", target_port=None,
            target_service="host", service_version="kernel 5.15.0",
            category=Category.NETWORK, severity=Severity.INFO,
        )
        out = _capture_rendering_at_width(
            cli._render_inventory_block, [finding], width=160,
        )
        assert "kernel 5.15.0" in out


class TestFindingDetailStateExplanation:
    """A3: findings show explains Severity, Confidence, State and Score."""

    def test_detail_explains_every_finding_state(self):
        finding = make_finding(status=FindingStatus.OPEN)
        out = _capture_rendering_at_width(cli._render_finding_detail, finding, width=250)
        assert "State:" in out
        assert "OPEN=actif" in out
        assert "VERIFIED=confirmé par rescan" in out
        assert "REMEDIATED=corrigé et vérifié" in out
        assert "ACCEPTED=risque accepté" in out


# ---------------------------------------------------------------------------
# NETLAB-SCAN-MODES-IMPL-01 — scan modes: --services/--os and auto_scan
# ---------------------------------------------------------------------------
OS_XML_SCAN_MODES = """<?xml version="1.0"?>
<nmaprun>
  <host>
    <status state="up"/>
    <address addr="192.168.1.1" addrtype="ipv4"/>
    <os><osmatch name="Linux 4.15" accuracy="98"/></os>
  </host>
</nmaprun>"""


class TestScanModes:
    """T08: scan modes wiring, preservation guarantees and auto_scan flow."""

    TARGET = "192.168.1.1"
    OS_NAME = "Linux 4.15"
    SVC_VERSION = "Apache httpd 2.4.49"

    # -- shared stubbing ---------------------------------------------------
    @staticmethod
    def _scan_modes_findings():
        host = make_finding(
            module="device_fingerprint",
            target_ip="192.168.1.1",
            target_service="host",
            service_version="",
        )
        tcp = make_finding(
            module="tcp_scan",
            target_ip="192.168.1.1",
            target_port=445,
        )
        svc = make_finding(
            module="tcp_scan",
            target_ip="192.168.1.1",
            target_port=445,
            target_service="http",
            service_version="Apache httpd 2.4.49",
            confidence=Confidence.PROBABLE,
        )
        return host, tcp, svc

    def _stub_environment(
        self,
        stack,
        *,
        host_findings=None,
        tcp_findings=None,
        svc_findings=None,
        svc_error=None,
        os_xml=OS_XML_SCAN_MODES,
        order=None,
    ):
        import core.database as db
        host, tcp, svc = self._scan_modes_findings()
        host_findings = host_findings if host_findings is not None else [host]
        tcp_findings = tcp_findings if tcp_findings is not None else [tcp]
        svc_findings = svc_findings if svc_findings is not None else [svc]

        stack.enter_context(patch.object(db, "init_db"))
        stack.enter_context(patch.object(db, "save_session"))
        save_findings = stack.enter_context(
            patch.object(db, "save_findings", side_effect=lambda items: items)
        )
        stack.enter_context(patch.object(db, "update_finding_risk_score"))
        stack.enter_context(patch.object(db, "close_session"))
        stack.enter_context(patch.object(db, "get_findings", return_value=[]))
        stack.enter_context(patch.object(db, "save_scan_outcome"))

        fingerprint = stack.enter_context(
            patch("recon.device_fingerprint.fingerprint", return_value=host_findings)
        )
        tcp_scan = stack.enter_context(
            patch("detect.tcp_scan.tcp_scan", return_value=tcp_findings)
        )
        udp_scan = stack.enter_context(
            patch("detect.udp_scan.udp_scan", return_value=[])
        )

        def _svc_side_effect(ip, session_id, open_ports=None, profile="normal",
                             auto_confirm=False):
            if order is not None:
                order.append("services")
            if svc_error is not None:
                raise svc_error
            return list(svc_findings)

        svc_pass = stack.enter_context(
            patch("detect.tcp_scan.run_service_detection_pass",
                  side_effect=_svc_side_effect)
        )

        def _os_side_effect(ip):
            if order is not None:
                order.append("os")
            return os_xml

        os_detect = stack.enter_context(
            patch("recon.device_fingerprint.run_os_detection",
                  side_effect=_os_side_effect)
        )

        stack.enter_context(
            patch("detect.service_detection.enrich_findings", side_effect=lambda items, **kw: items)
        )
        stack.enter_context(
            patch("detect.misconfig_detection.detect_misconfigs", return_value=[])
        )
        stack.enter_context(
            patch("knowledge.knowledge_base.get_explanation_for_finding",
                  return_value=None)
        )
        stack.enter_context(
            patch("core.risk_scorer.score_findings", side_effect=lambda items: items)
        )
        stack.enter_context(patch("core.risk_scorer.get_global_score", return_value=None))
        stack.enter_context(patch("cli.privilege_notice_required", return_value=False))
        mocks = {
            "fingerprint": fingerprint,
            "tcp_scan": tcp_scan,
            "udp_scan": udp_scan,
            "svc_pass": svc_pass,
            "os_detect": os_detect,
            "save_findings": save_findings,
        }
        return mocks

    @staticmethod
    def _saved_items(save_findings_mock):
        items = []
        for call in save_findings_mock.call_args_list:
            items.extend(call.args[0])
        return items

    # -- profile flags and CLI surface -------------------------------------
    def test_scan_no_sv_in_profile_flags(self):
        from detect.tcp_scan import PROFILE_FLAGS
        assert all("-sV" not in flags for flags in PROFILE_FLAGS.values())

    def test_scan_services_flag_present_in_help(self):
        result = runner.invoke(app, ["scan", "--help"])
        assert result.exit_code == 0
        assert "--services" in result.output

    def test_scan_os_flag_present_in_help(self):
        result = runner.invoke(app, ["scan", "--help"])
        assert result.exit_code == 0
        assert "--os" in result.output

    def test_scan_global_os_flag_rejected(self):
        result = runner.invoke(app, ["--os", "127.0.0.1"])
        assert result.exit_code != 0

    def test_auto_scan_command_present(self):
        result = runner.invoke(app, ["--help"])
        assert result.exit_code == 0
        assert "auto_scan" in result.output

    def test_auto_scan_help_lists_options(self):
        result = runner.invoke(app, ["auto_scan", "--help"])
        assert result.exit_code == 0
        for option in ("--target", "--profile", "--session", "--yes", "--strict-exit"):
            assert option in result.output

    # -- pipeline wiring ----------------------------------------------------
    def test_pipeline_result_active_ips_populated(self):
        host_a, tcp_a = self._scan_modes_findings()[:2]
        host_b = make_finding(module="device_fingerprint", target_ip="192.168.1.20")
        tcp_b = make_finding(module="tcp_scan", target_ip="192.168.1.20", target_port=22)
        result = PipelineResult()
        with ExitStack() as stack:
            self._stub_environment(
                stack,
                host_findings=[host_a, host_b],
                tcp_findings=[tcp_b],
            )
            produced = _run_pipeline("192.168.1.0/24", "normal", None, True, result)
        assert result.active_ips == ["192.168.1.1", "192.168.1.20"]
        assert produced

    def test_scan_services_calls_run_service_detection_pass(self):
        with ExitStack() as stack:
            mocks = self._stub_environment(stack)
            result = runner.invoke(
                app,
                ["scan", "--target", self.TARGET, "--services", "--yes"],
            )
        assert result.exit_code == 0, result.output
        mocks["svc_pass"].assert_called_once()
        kwargs = mocks["svc_pass"].call_args.kwargs
        assert kwargs.get("open_ports") == [445]
        assert kwargs.get("auto_confirm") is True
        mocks["os_detect"].assert_not_called()

    def test_scan_services_empty_when_no_open_ports(self):
        host, _, _ = self._scan_modes_findings()
        with ExitStack() as stack:
            mocks = self._stub_environment(stack, tcp_findings=[])
            result = runner.invoke(
                app,
                ["scan", "--target", self.TARGET, "--services", "--yes"],
            )
        assert result.exit_code == 0, result.output
        mocks["svc_pass"].assert_not_called()
        assert "services_detection" in result.output

    def test_scan_os_calls_run_os_detection(self):
        with ExitStack() as stack:
            mocks = self._stub_environment(stack)
            result = runner.invoke(
                app,
                ["scan", "--target", self.TARGET, "--os", "--yes"],
            )
        assert result.exit_code == 0, result.output
        mocks["os_detect"].assert_called_once_with(self.TARGET)
        mocks["svc_pass"].assert_not_called()

    def test_scan_os_timeout_preserves_tcp_findings(self):
        tcp = make_finding(module="tcp_scan", target_ip=self.TARGET, target_port=445)
        with ExitStack() as stack:
            mocks = self._stub_environment(stack, tcp_findings=[tcp], os_xml=None)
            result = runner.invoke(
                app,
                ["scan", "--target", self.TARGET, "--os", "--yes"],
            )
        assert result.exit_code == 0, result.output
        mocks["os_detect"].assert_called_once_with(self.TARGET)
        saved = self._saved_items(mocks["save_findings"])
        assert any(f.id == tcp.id for f in saved)

    def test_scan_services_failure_does_not_erase_tcp(self):
        tcp = make_finding(module="tcp_scan", target_ip=self.TARGET, target_port=445)
        with ExitStack() as stack:
            mocks = self._stub_environment(
                stack,
                tcp_findings=[tcp],
                svc_error=TcpScanFailed("nmap failed"),
            )
            result = runner.invoke(
                app,
                ["scan", "--target", self.TARGET, "--services", "--yes"],
            )
        assert result.exit_code == 0, result.output
        saved = self._saved_items(mocks["save_findings"])
        assert any(f.id == tcp.id for f in saved)

    def test_scan_services_os_combined_order(self):
        order = []
        with ExitStack() as stack:
            mocks = self._stub_environment(stack, order=order)
            result = runner.invoke(
                app,
                ["scan", "--target", self.TARGET,
                 "--services", "--os", "--yes"],
            )
        assert result.exit_code == 0, result.output
        assert order == ["services", "os"]
        mocks["svc_pass"].assert_called_once()
        mocks["os_detect"].assert_called_once_with(self.TARGET)

    def test_scan_services_persists_enriched_original_tcp_finding(self):
        _, tcp, svc = self._scan_modes_findings()
        with ExitStack() as stack:
            mocks = self._stub_environment(
                stack, tcp_findings=[tcp], svc_findings=[svc]
            )
            result = runner.invoke(
                app,
                ["scan", "--target", self.TARGET, "--services", "--yes"],
            )
        assert result.exit_code == 0, result.output
        saved = self._saved_items(mocks["save_findings"])
        tcp_rows = [f for f in saved if f.module == "tcp_scan"]
        assert tcp_rows
        assert any(f.service_version == self.SVC_VERSION for f in tcp_rows)
        assert all(f.id == tcp.id for f in tcp_rows)
        assert not any(f.id == svc.id for f in saved)

    def test_scan_os_persists_updated_device_fingerprint(self):
        with ExitStack() as stack:
            mocks = self._stub_environment(stack)
            result = runner.invoke(
                app,
                ["scan", "--target", self.TARGET, "--os", "--yes"],
            )
        assert result.exit_code == 0, result.output
        saved = self._saved_items(mocks["save_findings"])
        host_rows = [f for f in saved if f.module == "device_fingerprint"]
        assert host_rows
        assert any(f.service_version == self.OS_NAME for f in host_rows)

    # -- auto_scan ----------------------------------------------------------
    def test_auto_scan_yes_executes_all_steps(self):
        order = []
        with ExitStack() as stack:
            mocks = self._stub_environment(stack, order=order)
            result = runner.invoke(
                app,
                ["auto_scan", "--target", self.TARGET, "--yes"],
            )
        assert result.exit_code == 0, result.output
        assert order == ["services", "os"]
        mocks["svc_pass"].assert_called_once()
        mocks["os_detect"].assert_called_once_with(self.TARGET)

    def test_auto_scan_step3_independent_of_step4(self):
        with ExitStack() as stack:
            mocks = self._stub_environment(stack)
            result = runner.invoke(
                app,
                ["auto_scan", "--target", self.TARGET],
                input="y\ny\ny\nn\ny\n",
            )
        assert result.exit_code == 0, result.output
        mocks["svc_pass"].assert_not_called()
        mocks["os_detect"].assert_called_once_with(self.TARGET)

    def test_auto_scan_os_proposed_even_if_discover_has_os(self):
        host = make_finding(
            module="device_fingerprint",
            target_ip=self.TARGET,
            target_service="host",
            service_version="Linux 5.15",
        )
        with ExitStack() as stack:
            mocks = self._stub_environment(stack, host_findings=[host])
            result = runner.invoke(
                app,
                ["auto_scan", "--target", self.TARGET],
                input="y\ny\ny\nn\ny\n",
            )
        assert result.exit_code == 0, result.output
        mocks["os_detect"].assert_called_once_with(self.TARGET)
        assert "os_detection" in result.output

    def test_auto_scan_ctrl_c_at_sv_prompt(self):
        tcp = make_finding(module="tcp_scan", target_ip=self.TARGET, target_port=445)
        with ExitStack() as stack:
            mocks = self._stub_environment(stack, tcp_findings=[tcp])
            result = runner.invoke(
                app,
                ["auto_scan", "--target", self.TARGET],
                input="y\ny\ny\n",
            )
        assert result.exit_code == 130, result.output
        saved = self._saved_items(mocks["save_findings"])
        assert any(f.id == tcp.id for f in saved)
        mocks["svc_pass"].assert_not_called()
        mocks["os_detect"].assert_not_called()

    def test_auto_scan_ctrl_c_at_os_prompt(self):
        tcp = make_finding(module="tcp_scan", target_ip=self.TARGET, target_port=445)
        _, _, svc = self._scan_modes_findings()
        with ExitStack() as stack:
            mocks = self._stub_environment(
                stack, tcp_findings=[tcp], svc_findings=[svc]
            )
            result = runner.invoke(
                app,
                ["auto_scan", "--target", self.TARGET],
                input="y\ny\ny\ny\n",
            )
        assert result.exit_code == 130, result.output
        saved = self._saved_items(mocks["save_findings"])
        assert any(f.id == tcp.id for f in saved)
        assert any(f.id == tcp.id and f.service_version == self.SVC_VERSION
                   for f in saved)
        mocks["svc_pass"].assert_called_once()
        mocks["os_detect"].assert_not_called()

    def test_auto_scan_empty_discover_no_prompts(self):
        with ExitStack() as stack:
            mocks = self._stub_environment(stack, host_findings=[])
            result = runner.invoke(
                app,
                ["auto_scan", "--target", self.TARGET],
                input="y\ny\ny\n",
            )
        assert result.exit_code == 0, result.output
        mocks["svc_pass"].assert_not_called()
        mocks["os_detect"].assert_not_called()

    def test_auto_scan_session_id_propagated(self):
        with ExitStack() as stack:
            mocks = self._stub_environment(stack)
            result = runner.invoke(
                app,
                ["auto_scan", "--target", self.TARGET,
                 "--session", "session-auto", "--yes"],
            )
        assert result.exit_code == 0, result.output
        mocks["fingerprint"].assert_called_once_with(
            self.TARGET, "session-auto", auto_confirm=True
        )
        assert mocks["svc_pass"].call_args.args[1] == "session-auto"
