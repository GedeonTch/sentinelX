"""Regression tests for NETLAB-SCAN-VALIDATION-DEFECTS-FIX-01 (D1-D4).

D1 — services_detection run proof in scan_run_details (CA-14).
D2 — services_detection EMPTY outcome for hosts without open TCP ports (CL-08).
D3 — cancelled outcomes persisted for declined/interrupted deep passes.
D4 — report generation on a missing session creates no empty database.

All nmap subprocesses are simulated; no real network traffic is sent.
"""

import subprocess

import pytest
from typer.testing import CliRunner

import cli
import core.database as db
from cli import PipelineResult, _run_pipeline
from core.scan_context import Completeness, PortProtocol
from detect.tcp_scan import run_service_detection_pass
from reports.generator import generate_report


RUN_OK = (
    '<runstats><finished time="1700000000" exit="success" elapsed="1.00"/>'
    '<hosts up="1" down="0" total="1"/></runstats>'
)


def ping_xml(ips):
    hosts = "".join(
        '<host><status state="up" reason="arp-response"/>'
        f'<address addr="{ip}" addrtype="ipv4"/></host>'
        for ip in ips
    )
    return f'<?xml version="1.0"?><nmaprun>{hosts}{RUN_OK}</nmaprun>'


def tcp_open(ip, port=80, with_version=False):
    service = (
        '<service name="http" product="Apache httpd" version="2.4.49"/>'
        if with_version else '<service name="http"/>'
    )
    return (
        '<?xml version="1.0"?><nmaprun>'
        f'<scaninfo type="connect" protocol="tcp" numservices="1" services="{port}"/>'
        '<host><status state="up" reason="syn-ack"/>'
        f'<address addr="{ip}" addrtype="ipv4"/>'
        f'<ports><port protocol="tcp" portid="{port}">'
        f'<state state="open" reason="syn-ack"/>{service}</port></ports></host>'
        f'{RUN_OK}</nmaprun>'
    )


def tcp_closed(ip, port=80):
    return (
        '<?xml version="1.0"?><nmaprun>'
        f'<scaninfo type="connect" protocol="tcp" numservices="1" services="{port}"/>'
        '<host><status state="up" reason="echo-reply"/>'
        f'<address addr="{ip}" addrtype="ipv4"/>'
        '<ports><extraports state="closed" count="1">'
        f'<extrareasons reason="conn-refused" count="1" proto="tcp" ports="{port}"/>'
        '</extraports></ports></host>'
        f'{RUN_OK}</nmaprun>'
    )


def udp_closed(ip, planned):
    return (
        '<?xml version="1.0"?><nmaprun>'
        f'<scaninfo type="udp-scan" protocol="udp" numservices="{planned}"/>'
        '<host><status state="up" reason="echo-reply"/>'
        f'<address addr="{ip}" addrtype="ipv4"/>'
        f'<ports><extraports state="closed" count="{planned}"/></ports></host>'
        f'{RUN_OK}</nmaprun>'
    )


def os_xml(ip):
    return (
        '<?xml version="1.0"?><nmaprun><host>'
        '<status state="up"/>'
        f'<address addr="{ip}" addrtype="ipv4"/>'
        '<os><osmatch name="Linux 5.x" accuracy="95"/></os>'
        '</host></nmaprun>'
    )


class FakeNmap:
    """Simulated nmap subprocess boundary for the real pipeline."""

    def __init__(self, hosts, open_ports=None, interrupt_on=None):
        self.hosts = list(hosts)
        self.open_ports = dict(open_ports or {})
        self.interrupt_on = interrupt_on
        self.calls = []

    def __call__(self, cmd, *args, **kwargs):
        self.calls.append(list(cmd))
        target = cmd[-1]
        if "-sn" in cmd:
            return subprocess.CompletedProcess(cmd, 0, ping_xml(self.hosts), "")
        if "-O" in cmd:
            if self.interrupt_on == "os":
                raise KeyboardInterrupt()
            return subprocess.CompletedProcess(cmd, 0, os_xml(target), "")
        if "-sU" in cmd:
            ports = cmd[cmd.index("-p") + 1]
            planned = len(ports.split(","))
            return subprocess.CompletedProcess(cmd, 0, udp_closed(target, planned), "")
        if "-sV" in cmd:
            if self.interrupt_on == "services":
                raise KeyboardInterrupt()
            port = self.open_ports.get(target, 80)
            return subprocess.CompletedProcess(
                cmd, 0, tcp_open(target, port, with_version=True), ""
            )
        if target in self.open_ports:
            return subprocess.CompletedProcess(
                cmd, 0, tcp_open(target, self.open_ports[target]), ""
            )
        return subprocess.CompletedProcess(cmd, 0, tcp_closed(target, 80), "")


@pytest.fixture
def isolated_db(tmp_path, monkeypatch):
    home = tmp_path / "home"
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("USERPROFILE", str(home))
    monkeypatch.setattr(db, "_real_user_home", lambda: home)
    monkeypatch.setattr(db, "get_db_path", lambda sid: tmp_path / f"{sid}.db")
    return tmp_path


@pytest.fixture
def install_fake_nmap(monkeypatch):
    def install(fake):
        monkeypatch.setattr(subprocess, "run", fake)
        for module in ("recon.device_fingerprint", "detect.tcp_scan", "detect.udp_scan"):
            monkeypatch.setattr(f"{module}.build_nmap_command", lambda cmd, **kw: list(cmd))
        monkeypatch.setattr("cli.privilege_notice_required", lambda: False)
        return fake
    return install


def _outcomes(session):
    return {
        (row["target_ip"], row["module"]): row["outcome"]
        for row in (db.get_scan_outcomes(session) or [])
    }


# ---------------------------------------------------------------------------
# D1 — services_detection run proof
# ---------------------------------------------------------------------------

class TestD1ServicesRunDetail:
    def test_run_service_detection_pass_carries_uncertified_phase_result(self, monkeypatch):
        def fake_run(cmd, *args, **kwargs):
            return subprocess.CompletedProcess(
                cmd, 0, tcp_open("192.0.2.10", 80, with_version=True), ""
            )

        monkeypatch.setattr("detect.tcp_scan.run_process", fake_run)
        monkeypatch.setattr(
            "detect.tcp_scan.build_nmap_command", lambda cmd, **kw: list(cmd)
        )
        result = run_service_detection_pass(
            "192.0.2.10", "sess-d1", open_ports=[80], profile="normal",
            auto_confirm=True,
        )
        assert isinstance(result, list)
        phase = result.phase_result
        assert phase is not None
        assert phase.phase == "services_detection"
        assert phase.protocol is PortProtocol.TCP
        assert phase.completeness is Completeness.UNKNOWN
        assert phase.process_rc == 0
        assert phase.run_ref
        assert "-sV" in phase.invoked_argv
        assert phase.scope_signature == "80"
        assert phase.defects == ()
        assert phase.findings == tuple(result)

    def test_nonzero_exit_with_xml_keeps_process_rc(self, monkeypatch):
        def fake_run(cmd, *args, **kwargs):
            return subprocess.CompletedProcess(
                cmd, 1, tcp_open("192.0.2.10", 80, with_version=True),
                "some probes failed",
            )

        monkeypatch.setattr("detect.tcp_scan.run_process", fake_run)
        monkeypatch.setattr(
            "detect.tcp_scan.build_nmap_command", lambda cmd, **kw: list(cmd)
        )
        result = run_service_detection_pass(
            "192.0.2.10", "sess-d1-rc1", open_ports=[80], profile="normal",
            auto_confirm=True,
        )
        assert result.phase_result.process_rc == 1
        assert result.phase_result.completeness is Completeness.UNKNOWN

    def test_pipeline_persists_services_detection_run_detail(
        self, isolated_db, install_fake_nmap
    ):
        install_fake_nmap(FakeNmap(
            hosts=["192.0.2.10", "192.0.2.20"],
            open_ports={"192.0.2.10": 80},
        ))
        result = PipelineResult()
        _run_pipeline(
            "192.0.2.0/30", "normal", "d1-pipeline", True, result,
            enable_service_detection=True,
        )
        rows = db.get_scan_run_details("d1-pipeline") or []
        svc_rows = [row for row in rows if row["phase"] == "services_detection"]
        assert len(svc_rows) == 1
        row = svc_rows[0]
        assert row["target_ip"] == "192.0.2.10"
        assert row["protocol"] == "tcp"
        assert row["completeness"] == "unknown"
        assert row["run_ref"]
        assert "-sV" in row["argv_redacted"]
        assert "-p 80" in row["argv_redacted"]
        assert any(
            phase.phase == "services_detection" and phase.target == "192.0.2.10"
            for phase in result.phase_results
        )
        assert {"tcp_scan", "udp_scan", "services_detection"} <= {
            row["phase"] for row in rows
        }

    def test_auto_scan_persists_services_detection_run_detail(
        self, isolated_db, install_fake_nmap, monkeypatch
    ):
        install_fake_nmap(FakeNmap(
            hosts=["192.0.2.10"], open_ports={"192.0.2.10": 80},
        ))
        monkeypatch.setattr(
            "recon.device_fingerprint.run_os_detection", lambda ip: os_xml(ip)
        )
        result = CliRunner().invoke(
            cli.app,
            ["auto_scan", "--target", "192.0.2.0/30", "--session", "d1-auto", "--yes"],
            terminal_width=160,
        )
        assert result.exit_code == 0, result.output
        rows = db.get_scan_run_details("d1-auto") or []
        svc_rows = [row for row in rows if row["phase"] == "services_detection"]
        assert len(svc_rows) == 1
        assert svc_rows[0]["target_ip"] == "192.0.2.10"
        assert svc_rows[0]["completeness"] == "unknown"
        assert "-sV" in svc_rows[0]["argv_redacted"]


# ---------------------------------------------------------------------------
# D2 — services_detection EMPTY outcome
# ---------------------------------------------------------------------------

class TestD2EmptyOutcome:
    def test_empty_outcome_is_stored_with_zero_ports(self, isolated_db):
        db.init_db("d2-storage")
        db.save_scan_outcome(
            "d2-storage", "192.0.2.20", "services_detection", "EMPTY", open_ports=3
        )
        assert db.get_scan_outcomes("d2-storage") == [{
            "target_ip": "192.0.2.20",
            "module": "services_detection",
            "outcome": "EMPTY",
            "open_ports": 0,
        }]

    def test_lowercase_empty_is_still_rejected(self, isolated_db):
        db.init_db("d2-storage-lower")
        with pytest.raises(ValueError):
            db.save_scan_outcome(
                "d2-storage-lower", "192.0.2.20", "services_detection", "empty"
            )
        assert db.get_scan_outcomes("d2-storage-lower") == []

    def test_pipeline_records_empty_for_host_without_open_ports(
        self, isolated_db, install_fake_nmap
    ):
        install_fake_nmap(FakeNmap(
            hosts=["192.0.2.10", "192.0.2.20"],
            open_ports={"192.0.2.10": 80},
        ))
        result = PipelineResult()
        _run_pipeline(
            "192.0.2.0/30", "normal", "d2-pipeline", True, result,
            enable_service_detection=True,
        )
        outcomes = _outcomes("d2-pipeline")
        assert outcomes[("192.0.2.10", "services_detection")] == "completed"
        assert outcomes[("192.0.2.20", "services_detection")] == "EMPTY"

    def test_pipeline_records_empty_for_single_host_without_open_ports(
        self, isolated_db, install_fake_nmap
    ):
        install_fake_nmap(FakeNmap(hosts=["192.0.2.20"], open_ports={}))
        result = PipelineResult()
        _run_pipeline(
            "192.0.2.20", "normal", "d2-single", True, result,
            enable_service_detection=True,
        )
        outcomes = _outcomes("d2-single")
        assert outcomes[("192.0.2.20", "services_detection")] == "EMPTY"
        assert any(
            step.name == "services_detection" and step.status == "empty"
            for step in result.steps
        )

    def test_auto_scan_records_empty_for_host_without_open_ports(
        self, isolated_db, install_fake_nmap, monkeypatch
    ):
        install_fake_nmap(FakeNmap(
            hosts=["192.0.2.10", "192.0.2.20"],
            open_ports={"192.0.2.10": 80},
        ))
        monkeypatch.setattr(
            "recon.device_fingerprint.run_os_detection", lambda ip: os_xml(ip)
        )
        result = CliRunner().invoke(
            cli.app,
            ["auto_scan", "--target", "192.0.2.0/30", "--session", "d2-auto", "--yes"],
            terminal_width=160,
        )
        assert result.exit_code == 0, result.output
        outcomes = _outcomes("d2-auto")
        assert outcomes[("192.0.2.10", "services_detection")] == "completed"
        assert outcomes[("192.0.2.20", "services_detection")] == "EMPTY"

    def test_auto_scan_records_empty_when_no_open_ports(
        self, isolated_db, install_fake_nmap, monkeypatch
    ):
        install_fake_nmap(FakeNmap(hosts=["192.0.2.20"], open_ports={}))
        monkeypatch.setattr(
            "recon.device_fingerprint.run_os_detection", lambda ip: os_xml(ip)
        )
        result = CliRunner().invoke(
            cli.app,
            ["auto_scan", "--target", "192.0.2.20", "--session", "d2-auto-empty", "--yes"],
            terminal_width=160,
        )
        assert result.exit_code == 0, result.output
        outcomes = _outcomes("d2-auto-empty")
        assert outcomes[("192.0.2.20", "services_detection")] == "EMPTY"


# ---------------------------------------------------------------------------
# D3 — cancelled outcomes for declined/interrupted deep passes
# ---------------------------------------------------------------------------

class TestD3CancelledOutcomes:
    def test_auto_scan_declined_deep_passes_record_cancelled(
        self, isolated_db, install_fake_nmap
    ):
        install_fake_nmap(FakeNmap(
            hosts=["192.0.2.10"], open_ports={"192.0.2.10": 80},
        ))
        result = CliRunner().invoke(
            cli.app,
            ["auto_scan", "--target", "192.0.2.10", "--session", "d3-decline"],
            input="y\ny\nn\nn\nn\n",
            terminal_width=160,
        )
        assert result.exit_code == 0, result.output
        outcomes = _outcomes("d3-decline")
        assert outcomes[("192.0.2.10", "services_detection")] == "cancelled"
        assert outcomes[("192.0.2.10", "os_detection")] == "cancelled"

    def test_auto_scan_interrupted_at_sv_prompt_records_cancelled_and_empty(
        self, isolated_db, install_fake_nmap
    ):
        install_fake_nmap(FakeNmap(
            hosts=["192.0.2.10", "192.0.2.20"],
            open_ports={"192.0.2.10": 80},
        ))
        result = CliRunner().invoke(
            cli.app,
            ["auto_scan", "--target", "192.0.2.0/30", "--session", "d3-sv-prompt"],
            input="y\ny\nn\n",
            terminal_width=160,
        )
        assert result.exit_code == 130, result.output
        outcomes = _outcomes("d3-sv-prompt")
        assert outcomes[("192.0.2.10", "services_detection")] == "cancelled"
        assert outcomes[("192.0.2.20", "services_detection")] == "EMPTY"
        assert ("192.0.2.10", "os_detection") not in outcomes

    def test_auto_scan_interrupted_at_os_prompt_records_cancelled(
        self, isolated_db, install_fake_nmap
    ):
        install_fake_nmap(FakeNmap(
            hosts=["192.0.2.10"], open_ports={"192.0.2.10": 80},
        ))
        result = CliRunner().invoke(
            cli.app,
            ["auto_scan", "--target", "192.0.2.10", "--session", "d3-os-prompt"],
            input="y\ny\nn\nn\n",
            terminal_width=160,
        )
        assert result.exit_code == 130, result.output
        outcomes = _outcomes("d3-os-prompt")
        assert outcomes[("192.0.2.10", "services_detection")] == "cancelled"
        assert outcomes[("192.0.2.10", "os_detection")] == "cancelled"

    def test_auto_scan_interrupted_during_sv_pass_records_cancelled(
        self, isolated_db, install_fake_nmap
    ):
        install_fake_nmap(FakeNmap(
            hosts=["192.0.2.10"], open_ports={"192.0.2.10": 80},
            interrupt_on="services",
        ))
        result = CliRunner().invoke(
            cli.app,
            ["auto_scan", "--target", "192.0.2.10", "--session", "d3-sv-pass", "--yes"],
            terminal_width=160,
        )
        assert result.exit_code == 130, result.output
        outcomes = _outcomes("d3-sv-pass")
        assert outcomes[("192.0.2.10", "services_detection")] == "cancelled"
        assert ("192.0.2.10", "os_detection") not in outcomes

    def test_auto_scan_interrupted_during_os_pass_records_cancelled(
        self, isolated_db, install_fake_nmap, monkeypatch
    ):
        install_fake_nmap(FakeNmap(
            hosts=["192.0.2.10"], open_ports={"192.0.2.10": 80},
        ))

        def interrupt_os(ip):
            raise KeyboardInterrupt()

        monkeypatch.setattr(
            "recon.device_fingerprint.run_os_detection", interrupt_os
        )
        result = CliRunner().invoke(
            cli.app,
            ["auto_scan", "--target", "192.0.2.10", "--session", "d3-os-pass", "--yes"],
            terminal_width=160,
        )
        assert result.exit_code == 130, result.output
        outcomes = _outcomes("d3-os-pass")
        assert outcomes[("192.0.2.10", "services_detection")] == "completed"
        assert outcomes[("192.0.2.10", "os_detection")] == "cancelled"

    def test_pipeline_declined_services_records_cancelled_and_empty(
        self, isolated_db, install_fake_nmap, monkeypatch
    ):
        install_fake_nmap(FakeNmap(
            hosts=["192.0.2.10", "192.0.2.20"],
            open_ports={"192.0.2.10": 80},
        ))

        def confirm(module, ips, ports, profile):
            return module != "services_detection"

        monkeypatch.setattr(cli, "_confirm_batch_scan", confirm)
        result = PipelineResult()
        _run_pipeline(
            "192.0.2.0/30", "normal", "d3-pipeline-decline", False, result,
            enable_service_detection=True,
        )
        outcomes = _outcomes("d3-pipeline-decline")
        assert outcomes[("192.0.2.10", "services_detection")] == "cancelled"
        assert outcomes[("192.0.2.20", "services_detection")] == "EMPTY"


# ---------------------------------------------------------------------------
# D4 — report generation on a missing session creates no empty database
# ---------------------------------------------------------------------------

class TestD4ReportNoEmptyDb:
    def test_generate_report_missing_session_does_not_create_db(
        self, isolated_db
    ):
        output = isolated_db / "report.html"
        assert generate_report("missing-session", "html", str(output)) is False
        assert not (isolated_db / "missing-session.db").exists()
        assert not output.exists()

    def test_session_exists_is_pure(self, isolated_db, monkeypatch):
        sessions = isolated_db / "sessions"
        monkeypatch.setattr(db, "get_db_path", lambda sid: sessions / f"{sid}.db")
        assert db.session_exists("missing") is False
        assert not sessions.exists()
