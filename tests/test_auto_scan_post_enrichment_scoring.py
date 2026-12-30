"""
tests/test_auto_scan_post_enrichment_scoring.py

Regression tests for SENTINELX-AUTO-SCAN-SCORING-CVE-FIX-01.

D1 — the definitive auto_scan summary must be recomputed after the interactive
     -sV pass, so CLI, JSON, HTML and SQLite all expose the same score.
D2 — a Finding whose CVE applicability is unknown (confidence 0.60) must stay
     POSSIBLE after the service pass and must never drive the global score.
"""

from __future__ import annotations

import json
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import patch

import pytest
from typer.testing import CliRunner

import cli
import core.database as db
from cli import _merge_service_versions, app
from core.finding import (
    Category,
    Confidence,
    Evidence,
    Exposure,
    Finding,
    FindingStatus,
    Severity,
)
from core.risk_scorer import calculate_score, get_global_score, score_findings
from detect.service_detection import (
    applicability_unknown,
    enrich_findings,
)
from reports.generator import (
    _build_summary,
    _compute_worst_current_threat,
    _generate_html,
    _generate_json,
)

runner = CliRunner()

SESSION = "session-scoring-01"
TARGET = "192.168.57.3"


def make_finding(**kwargs) -> Finding:
    defaults = dict(
        session_id=SESSION,
        module="tcp_scan",
        target_ip=TARGET,
        target_port=445,
        target_service="microsoft-ds",
        category=Category.SERVICE,
        severity=Severity.INFO,
        confidence=Confidence.CONFIRMED,
        exposure=Exposure.INTERNAL,
        evidence=Evidence(raw="<port portid=\"445\"/>"),
    )
    defaults.update(kwargs)
    return Finding(**defaults)


def smb_base_finding() -> Finding:
    """Port-445 Finding as produced by the standard TCP scan."""
    return make_finding(
        id="8446116a-c852-4c72-8a11-6cb7f7e0e3aa",
        target_port=445,
        target_service="microsoft-ds",
        service_version="",
    )


def smb_service_finding() -> Finding:
    """Port-445 Finding as returned by the -sV service pass."""
    return make_finding(
        id="11111111-2222-4333-8444-555555555555",
        target_port=445,
        target_service="netbios-ssn",
        service_version="Samba smbd 3.X - 4.X workgroup: WORKGROUP",
        service_product="Samba smbd",
        service_raw_version="3.X - 4.X",
        evidence=Evidence(raw="<service name=\"netbios-ssn\" method=\"probed\" conf=\"10\"/>"),
    )


def confirmed_high_finding(port: int = 23, service: str = "telnet") -> Finding:
    return make_finding(
        id=f"aaaaaaaa-bbbb-4ccc-8ddd-{port:012d}",
        target_port=port,
        target_service=service,
        severity=Severity.HIGH,
        confidence=Confidence.CONFIRMED,
    )


# ---------------------------------------------------------------------------
# D2 — SMB applicability UNKNOWN (unit level)
# ---------------------------------------------------------------------------


class TestSmbApplicabilityUnknown:
    def _enriched_smb(self) -> Finding:
        enriched = enrich_findings(
            [smb_base_finding()],
            asset_context={TARGET: "Linux 2.6.9 - 2.6.33"},
        )
        return score_findings(enriched)[0]

    def test_port_445_alone_is_possible_never_confirmed(self):
        finding = self._enriched_smb()
        assert finding.confidence == Confidence.POSSIBLE
        assert float(finding.confidence) == 0.60
        assert applicability_unknown(finding)
        assert finding.cve_refs == ["CVE-2017-0144", "CVE-2017-0145"]
        assert finding.risk_score == 55.8

    def test_service_pass_does_not_upgrade_unknown_applicability(self):
        initial = self._enriched_smb()
        findings = [initial]
        updated = _merge_service_versions(findings, [smb_service_finding()])

        assert len(updated) == 1
        merged = findings[0]
        assert merged.id == initial.id
        assert merged.service_version.startswith("Samba smbd")
        # Structured confidence must keep matching the evidence caveat.
        assert merged.confidence == Confidence.POSSIBLE
        assert applicability_unknown(merged)

        rescored = score_findings(enrich_findings(updated))[0]
        assert rescored.confidence == Confidence.POSSIBLE
        assert rescored.risk_score == 55.8
        # Candidate CVE refs stay available for investigation.
        assert rescored.cve_refs == ["CVE-2017-0144", "CVE-2017-0145"]

    def test_candidate_smb_never_raises_worst_current_threat(self, tmp_path):
        smb = score_findings(enrich_findings([smb_base_finding()]))[0]
        confirmed = score_findings([confirmed_high_finding()])[0]
        assert confirmed.risk_score == 70.0

        assert get_global_score([smb]) is None
        assert get_global_score([smb, confirmed]) == 70.0
        assert _compute_worst_current_threat([smb]) is None
        assert _compute_worst_current_threat([smb, confirmed]) == 70.0
        # The candidate remains consultable in the Finding collection.
        assert smb in [smb, confirmed]
        assert smb.risk_score is not None

        # ... and in the generated JSON report.
        path = tmp_path / "smb.json"
        assert _generate_json([smb, confirmed], {"id": SESSION}, path)
        payload = json.loads(path.read_text(encoding="utf-8"))
        assert payload["summary"]["worst_current_threat"] == 70.0
        candidate = next(f for f in payload["findings"] if f["target_port"] == 445)
        assert candidate["confidence"] == 0.6
        assert candidate["risk_score"] == 55.8
        assert candidate["cve_refs"] == ["CVE-2017-0144", "CVE-2017-0145"]

    def test_samba_banner_is_labelled_as_candidate_not_confirmed(self):
        findings = [self._enriched_smb()]
        updated = _merge_service_versions(findings, [smb_service_finding()])
        finding = score_findings(enrich_findings(updated))[0]
        assert "Samba" in finding.evidence.raw
        assert "candidates" in finding.evidence.raw
        assert "NOT CONFIRMED" in finding.evidence.raw
        assert finding.confidence == Confidence.POSSIBLE


# ---------------------------------------------------------------------------
# D1 — recalculation after -sV (deep-pass logic, real scorer)
# ---------------------------------------------------------------------------


class TestPostEnrichmentRescoring:
    def _initial_collection(self):
        host = make_finding(
            id="bbbbbbbb-1111-4222-8333-444444444444",
            module="device_fingerprint",
            target_port=None,
            target_service="host",
            service_version="Linux 2.6.9 - 2.6.33",
            category=Category.NETWORK,
        )
        return [
            host,
            confirmed_high_finding(),
            make_finding(id="cccccccc-1111-4222-8333-444444444401",
                         target_port=21, target_service="ftp"),
            make_finding(id="cccccccc-1111-4222-8333-444444444402",
                         target_port=3306, target_service="mysql"),
        ]

    def _service_findings(self):
        return [
            make_finding(id="dddddddd-1111-4222-8333-444444444401",
                         target_port=21, target_service="ftp",
                         service_version="vsftpd 2.3.4"),
            make_finding(id="dddddddd-1111-4222-8333-444444444402",
                         target_port=3306, target_service="mysql",
                         service_version="MySQL 5.0.51a-3ubuntu5"),
        ]

    def test_score_is_rebuilt_from_enriched_findings(self):
        scored_initial = score_findings(self._initial_collection())
        assert get_global_score(scored_initial) == 70.0

        findings = list(scored_initial)
        updated = _merge_service_versions(findings, self._service_findings())
        assert updated
        rescored = score_findings(enrich_findings(updated))

        by_port = {f.target_port: f for f in findings}
        for f in rescored:
            by_port[f.target_port] = f
        final = list(by_port.values())

        assert get_global_score(final) == 100.0
        assert by_port[21].risk_score == 100.0
        assert by_port[3306].risk_score == 98.0
        assert by_port[23].risk_score == 70.0
        # Inventory observations never receive a score.
        assert by_port[None].risk_score is None
        # No duplicate identity: merged Findings keep their original ids.
        assert len({f.id for f in final}) == len(final)


# ---------------------------------------------------------------------------
# D1 — end-to-end CLI / JSON / HTML / persistence coherence
# ---------------------------------------------------------------------------


class TestAutoScanEndToEndCoherence:
    @staticmethod
    def _stub_environment(stack, tcp_findings, svc_findings, os_xml=None):
        stack.enter_context(patch.object(db, "init_db"))
        stack.enter_context(patch.object(db, "save_session"))
        save_findings = stack.enter_context(
            patch.object(db, "save_findings", side_effect=lambda items: items)
        )
        update_score = stack.enter_context(
            patch.object(db, "update_finding_risk_score")
        )
        stack.enter_context(patch.object(db, "close_session"))
        stack.enter_context(patch.object(db, "get_findings", return_value=[]))
        stack.enter_context(patch.object(db, "save_scan_outcome"))
        stack.enter_context(patch.object(db, "save_scan_run_detail"))

        host = make_finding(
            id="bbbbbbbb-1111-4222-8333-444444444444",
            module="device_fingerprint",
            target_port=None,
            target_service="host",
            service_version="Linux 2.6.9 - 2.6.33",
            category=Category.NETWORK,
        )
        stack.enter_context(
            patch("recon.device_fingerprint.fingerprint", return_value=[host])
        )
        stack.enter_context(
            patch("detect.tcp_scan.tcp_scan", return_value=tcp_findings)
        )
        stack.enter_context(patch("detect.udp_scan.udp_scan", return_value=[]))
        svc_pass = stack.enter_context(
            patch("detect.tcp_scan.run_service_detection_pass",
                  return_value=list(svc_findings))
        )
        os_detect = stack.enter_context(
            patch("recon.device_fingerprint.run_os_detection", return_value=os_xml)
        )
        stack.enter_context(
            patch("detect.misconfig_detection.detect_misconfigs", return_value=[])
        )
        stack.enter_context(
            patch("knowledge.knowledge_base.get_explanation_for_finding",
                  return_value=None)
        )
        stack.enter_context(patch("cli.privilege_notice_required", return_value=False))
        return {
            "save_findings": save_findings,
            "update_score": update_score,
            "svc_pass": svc_pass,
            "os_detect": os_detect,
        }

    @staticmethod
    def _latest_by_id(save_findings_mock):
        rows = {}
        for call in save_findings_mock.call_args_list:
            for item in call.args[0]:
                rows[item.id] = item
        return list(rows.values())

    @staticmethod
    def _session_dict():
        return {
            "id": SESSION,
            "target": TARGET,
            "profile": "normal",
            "status": "completed",
            "discover_status": "OK",
            "start_time": "2026-12-30T10:35:00+00:00",
            "end_time": "2026-12-30T10:36:00+00:00",
        }

    def test_sv_pass_score_is_identical_in_cli_json_and_html(self, tmp_path):
        tcp = [
            confirmed_high_finding(),
            make_finding(id="cccccccc-1111-4222-8333-444444444401",
                         target_port=21, target_service="ftp"),
            make_finding(id="cccccccc-1111-4222-8333-444444444402",
                         target_port=3306, target_service="mysql"),
        ]
        svc = [
            make_finding(id="dddddddd-1111-4222-8333-444444444401",
                         target_port=21, target_service="ftp",
                         service_version="vsftpd 2.3.4"),
            make_finding(id="dddddddd-1111-4222-8333-444444444402",
                         target_port=3306, target_service="mysql",
                         service_version="MySQL 5.0.51a-3ubuntu5"),
        ]
        with ExitStack() as stack:
            mocks = self._stub_environment(stack, tcp, svc)
            result = runner.invoke(app, ["auto_scan", "--target", TARGET, "--yes"])

        assert result.exit_code == 0, result.output
        # Intermediate summary (standard scan) still shows the pre-enrichment 70.
        assert "70.0/100" in result.output
        # The definitive summary must show the enriched score.
        assert "Worst Current Threat:" in result.output
        final_cli_line = [
            line for line in result.output.splitlines()
            if "Worst Current Threat:" in line
        ][-1]
        assert "100.0/100" in final_cli_line
        # The step line printed by the same definitive summary is refreshed too.
        step_lines = [
            line for line in result.output.splitlines()
            if "worst current threat:" in line
        ]
        assert step_lines and "100.0" in step_lines[-1]

        final = self._latest_by_id(mocks["save_findings"])
        assert len(final) == len({f.id for f in final}) == 4
        assert any(f.target_port == 21 and f.risk_score == 100.0 for f in final)
        assert any(f.target_port == 3306 and f.risk_score == 98.0 for f in final)

        # Persisted risk scores match the final in-memory collection.
        persisted = {
            call.args[1]: call.args[2]
            for call in mocks["update_score"].call_args_list
        }
        for finding in final:
            if finding.risk_score is not None:
                assert persisted[finding.id] == finding.risk_score

        summary = _build_summary(final)
        assert summary["worst_current_threat"] == 100.0

        json_path = tmp_path / "report.json"
        html_path = tmp_path / "report.html"
        assert _generate_json(final, self._session_dict(), json_path)
        assert _generate_html(final, self._session_dict(), html_path)

        payload = json.loads(json_path.read_text(encoding="utf-8"))
        assert payload["summary"]["worst_current_threat"] == 100.0
        assert payload["findings_count"] == 4
        vsftpd = next(
            f for f in payload["findings"] if f["target_port"] == 21
        )
        assert vsftpd["risk_score"] == 100.0
        assert vsftpd["current_risk_score"] == 100.0
        assert vsftpd["risk_scope"] == "current"

        html = html_path.read_text(encoding="utf-8")
        assert "100.0" in html

    def test_sv_refusal_keeps_the_standard_scan_score(self):
        tcp = [confirmed_high_finding()]
        with ExitStack() as stack:
            mocks = self._stub_environment(stack, tcp, [])
            result = runner.invoke(
                app,
                ["auto_scan", "--target", TARGET],
                input="y\ny\ny\nn\nn\n",
            )

        assert result.exit_code == 0, result.output
        mocks["svc_pass"].assert_not_called()
        lines = [
            line for line in result.output.splitlines()
            if "Worst Current Threat:" in line
        ]
        assert lines and all("70.0/100" in line for line in lines)

        final = self._latest_by_id(mocks["save_findings"])
        assert _build_summary(final)["worst_current_threat"] == 70.0

    def test_os_pass_stays_inventory_and_does_not_change_the_score(self):
        os_xml = (
            '<?xml version="1.0"?><nmaprun><host><status state="up"/>'
            f'<address addr="{TARGET}" addrtype="ipv4"/>'
            '<os><osmatch name="Linux 5.15" accuracy="98"/></os></host></nmaprun>'
        )
        tcp = [confirmed_high_finding()]
        with ExitStack() as stack:
            mocks = self._stub_environment(stack, tcp, [], os_xml=os_xml)
            result = runner.invoke(app, ["auto_scan", "--target", TARGET, "--yes"])

        assert result.exit_code == 0, result.output
        final = self._latest_by_id(mocks["save_findings"])
        summary = _build_summary(final)
        assert summary["worst_current_threat"] == 70.0
        inventory = [f for f in final if f.module == "device_fingerprint"]
        assert inventory and all(f.risk_score is None for f in inventory)


# ---------------------------------------------------------------------------
# D2/C — confidence thresholds and non-regression
# ---------------------------------------------------------------------------


class TestConfidenceThresholds:
    @pytest.mark.parametrize(
        "confidence, expected",
        [
            (Confidence.POSSIBLE, 42.0),
            (Confidence.PROBABLE, 59.5),
            (Confidence.CONFIRMED, 70.0),
        ],
    )
    def test_formula_is_unchanged(self, confidence, expected):
        finding = make_finding(severity=Severity.HIGH, confidence=confidence)
        assert calculate_score(finding) == expected

    def test_global_score_ignores_possible_and_inventory(self):
        possible = make_finding(
            id="eeeeeeee-1111-4222-8333-444444444401",
            target_port=445, severity=Severity.HIGH,
            confidence=Confidence.POSSIBLE,
        )
        probable = make_finding(
            id="eeeeeeee-1111-4222-8333-444444444402",
            target_port=22, target_service="ssh",
            severity=Severity.HIGH, confidence=Confidence.PROBABLE,
        )
        inventory = make_finding(
            id="eeeeeeee-1111-4222-8333-444444444403",
            module="device_fingerprint", target_port=None,
            target_service="host", category=Category.NETWORK,
            severity=Severity.CRITICAL, confidence=Confidence.CONFIRMED,
        )
        scored = score_findings([possible, probable, inventory])
        assert get_global_score(scored) == 59.5
        assert _compute_worst_current_threat(scored) == 59.5

    def test_non_open_findings_do_not_drive_the_score(self):
        finding = make_finding(
            id="ffffffff-1111-4222-8333-444444444401",
            severity=Severity.CRITICAL, confidence=Confidence.CONFIRMED,
            status=FindingStatus.REMEDIATED,
        )
        scored = score_findings([finding])
        assert get_global_score(scored) is None
        assert _compute_worst_current_threat(scored) is None
