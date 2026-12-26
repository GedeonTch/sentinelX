"""NETLAB-DISCOVER-ARP-AND-OS-SEPARATION-01 regression tests.

Covers D1 (privileged ARP discovery on directly connected IPv4 networks) and
D2 (DISCOVER no longer runs automatic OS detection; -O stays an explicit
deep pass) plus the existing D-01..D-05 behaviours kept intact.

All nmap subprocesses are simulated; no real network traffic is sent.
"""

import ipaddress
import subprocess
from unittest.mock import Mock, patch

import pytest
from typer.testing import CliRunner

import cli
import core.database as db
import recon.device_fingerprint as device_fingerprint
from core import nmap_privileges
from core.finding import Confidence, Evidence, Finding, Severity
from core.nmap_privileges import SudoUnavailable, build_nmap_command
from core.process_control import ScanInterrupted
from recon.device_fingerprint import (
    DiscoveryCancelled,
    DiscoveryFailed,
    FingerprintFindings,
    _is_directly_connected_ipv4,
    _parse_active_hosts_detailed,
    _run_nmap_os,
    _run_nmap_ping,
    build_discovery_command,
    fingerprint,
    run_os_detection,
)

TARGET = "192.0.2.10"
NETWORK = "192.0.2.0/30"
DIRECT_NET = "192.168.1.0/24"
REMOTE_NET = "192.0.2.0/24"

PING_XML = """<?xml version="1.0" encoding="UTF-8"?>
<nmaprun args="nmap -sn -PR -n -oX - 192.168.1.0/24">
  <host>
    <status state="up" reason="arp-response"/>
    <address addr="192.168.1.10" addrtype="ipv4"/>
    <address addr="aa:bb:cc:dd:ee:ff" addrtype="mac"/>
    <hostnames><hostname name="lab-host.local" type="PTR"/></hostnames>
  </host>
  <host>
    <status state="up" reason="arp-response"/>
    <address addr="192.168.1.20" addrtype="ipv4"/>
    <address addr="11:22:33:44:55:66" addrtype="mac"/>
  </host>
  <host>
    <status state="down" reason="no-response"/>
    <address addr="192.168.1.99" addrtype="ipv4"/>
  </host>
  <runstats>
    <finished time="1700000000" exit="success"/>
    <hosts up="2" down="1" total="3"/>
  </runstats>
</nmaprun>"""

EMPTY_VALID_XML = """<?xml version="1.0" encoding="UTF-8"?>
<nmaprun args="nmap -sn -PR -n -oX - 192.168.1.0/24">
  <runstats>
    <finished time="1700000000" exit="success"/>
    <hosts up="0" down="0" total="0"/>
  </runstats>
</nmaprun>"""

OS_XML = """<?xml version="1.0"?>
<nmaprun>
  <host>
    <status state="up"/>
    <address addr="192.0.2.10" addrtype="ipv4"/>
    <os><osmatch name="Linux 5.15" accuracy="96"/></os>
  </host>
</nmaprun>"""

RUN_OK = (
    '<runstats><finished time="1700000000" exit="success" elapsed="1.00"/>'
    '<hosts up="1" down="0" total="1"/></runstats>'
)


def _completed(stdout="", code=0, stderr=""):
    return subprocess.CompletedProcess(["nmap"], code, stdout, stderr)


@pytest.fixture
def linux_non_root(monkeypatch):
    monkeypatch.setattr(nmap_privileges, "is_linux", lambda: True)
    monkeypatch.setattr(nmap_privileges, "effective_uid", lambda: 1000)
    monkeypatch.setattr(
        nmap_privileges.shutil,
        "which",
        lambda name: "/usr/bin/sudo" if name == "sudo" else None,
    )


@pytest.fixture
def linux_root(monkeypatch):
    monkeypatch.setattr(nmap_privileges, "is_linux", lambda: True)
    monkeypatch.setattr(nmap_privileges, "effective_uid", lambda: 0)
    monkeypatch.setattr(
        nmap_privileges.shutil,
        "which",
        lambda name: "/usr/bin/sudo" if name == "sudo" else None,
    )


@pytest.fixture
def no_sudo(monkeypatch):
    monkeypatch.setattr(nmap_privileges, "is_linux", lambda: True)
    monkeypatch.setattr(nmap_privileges, "effective_uid", lambda: 1000)
    monkeypatch.setattr(nmap_privileges.shutil, "which", lambda name: None)


@pytest.fixture
def isolated_db(tmp_path, monkeypatch):
    home = tmp_path / "home"
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("USERPROFILE", str(home))
    monkeypatch.setattr(db, "_real_user_home", lambda: home)
    monkeypatch.setattr(db, "get_db_path", lambda sid: tmp_path / f"{sid}.db")
    return tmp_path


def _direct_routes(monkeypatch, *networks):
    routes = [ipaddress.IPv4Network(network) for network in networks]
    monkeypatch.setattr(
        device_fingerprint, "_direct_ipv4_routes", lambda: list(routes)
    )


# ---------------------------------------------------------------------------
# A. D1 — Découverte ARP privilégiée sur réseau local IPv4
# ---------------------------------------------------------------------------

class TestDiscoveryScopeClassification:
    def test_direct_ipv4_network_selects_arp(self, monkeypatch):
        _direct_routes(monkeypatch, DIRECT_NET)
        assert _is_directly_connected_ipv4(DIRECT_NET) is True

    def test_single_direct_ipv4_host_selects_arp(self, monkeypatch):
        _direct_routes(monkeypatch, DIRECT_NET)
        assert _is_directly_connected_ipv4("192.168.1.42") is True

    def test_direct_ipv4_range_selects_arp(self, monkeypatch):
        _direct_routes(monkeypatch, DIRECT_NET)
        assert _is_directly_connected_ipv4("192.168.1.10-20") is True

    def test_routed_private_network_is_not_classified_local(self, monkeypatch):
        # RFC1918 alone must never select ARP: only the real route table does.
        _direct_routes(monkeypatch, "172.20.10.0/28")
        assert _is_directly_connected_ipv4("192.168.1.0/24") is False
        assert _is_directly_connected_ipv4("192.168.1.42") is False

    def test_remote_public_network_keeps_alternative_method(self, monkeypatch):
        _direct_routes(monkeypatch, DIRECT_NET)
        assert _is_directly_connected_ipv4(REMOTE_NET) is False

    def test_supernet_spanning_beyond_interface_network_is_not_local(self, monkeypatch):
        _direct_routes(monkeypatch, "172.20.10.0/28")
        assert _is_directly_connected_ipv4("172.20.10.0/24") is False

    def test_ipv6_target_never_forces_arp(self, monkeypatch):
        _direct_routes(monkeypatch, DIRECT_NET)
        assert _is_directly_connected_ipv4("2001:db8::1") is False
        assert _is_directly_connected_ipv4("2001:db8::/64") is False

    def test_hostname_does_not_force_arp(self, monkeypatch):
        _direct_routes(monkeypatch, DIRECT_NET)
        assert _is_directly_connected_ipv4("lab-host.example") is False

    def test_proc_route_parser_reads_little_endian_routes(self, tmp_path, monkeypatch):
        proc_route = tmp_path / "route"
        proc_route.write_text(
            "Iface\tDestination\tGateway \tFlags\tRefCnt\tUse\tMetric\tMask\t\tMTU\tWindow\tIRTT\n"
            "wlo1\t00000000\t010A14AC\t0003\t0\t0\t600\t00000000\t0\t0\t0\n"
            "wlo1\t000A14AC\t00000000\t0001\t0\t0\t600\tF0FFFFFF\t0\t0\t0\n"
            "lo\t0000007F\t00000000\t0001\t0\t0\t0\t000000FF\t0\t0\t0\n",
            encoding="utf-8",
        )
        sysfs = tmp_path / "sys"
        (sysfs / "wlo1").mkdir(parents=True)
        (sysfs / "wlo1" / "operstate").write_text("up\n", encoding="utf-8")
        (sysfs / "lo").mkdir()
        (sysfs / "lo" / "operstate").write_text("unknown\n", encoding="utf-8")
        routes = device_fingerprint._read_direct_ipv4_routes(
            str(proc_route), str(sysfs)
        )
        assert routes == [ipaddress.IPv4Network("172.20.10.0/28")]

    def test_proc_route_parser_skips_gateway_and_down_interfaces(self, tmp_path):
        proc_route = tmp_path / "route"
        proc_route.write_text(
            "Iface\tDestination\tGateway \tFlags\tRefCnt\tUse\tMetric\tMask\t\tMTU\tWindow\tIRTT\n"
            "wlo1\t00000000\t010A14AC\t0003\t0\t0\t600\t00000000\t0\t0\t0\n"
            "vboxnet1\t0039A8C0\t00000000\t0001\t0\t0\t0\t00FFFFFF\t0\t0\t0\n",
            encoding="utf-8",
        )
        sysfs = tmp_path / "sys"
        (sysfs / "vboxnet1").mkdir(parents=True)
        (sysfs / "vboxnet1" / "operstate").write_text("down\n", encoding="utf-8")
        assert device_fingerprint._read_direct_ipv4_routes(
            str(proc_route), str(sysfs)
        ) == []


class TestDiscoveryCommandBuilding:
    def test_arp_flag_is_declared_privileged_and_announced(self):
        assert "-PR" in nmap_privileges.PRIVILEGED_NMAP_FLAGS
        assert nmap_privileges.flags_require_privileges(["-sn", "-PR"])
        assert "-PR" in nmap_privileges.PRIVILEGED_NMAP_NOTICE

    def test_linux_non_root_direct_network_uses_sudo_nmap_sn_pr_n_ox(
        self, linux_non_root, monkeypatch
    ):
        _direct_routes(monkeypatch, DIRECT_NET)
        cmd = build_discovery_command(DIRECT_NET)
        assert cmd == [
            "/usr/bin/sudo", "nmap", "-sn", "-PR", "-n", "-oX", "-", DIRECT_NET,
        ]
        assert "-S" not in cmd and "-E" not in cmd

    def test_linux_root_direct_network_has_no_sudo_prefix(
        self, linux_root, monkeypatch
    ):
        _direct_routes(monkeypatch, DIRECT_NET)
        cmd = build_discovery_command(DIRECT_NET)
        assert cmd == ["nmap", "-sn", "-PR", "-n", "-oX", "-", DIRECT_NET]
        assert not any(part.endswith("sudo") for part in cmd)

    def test_routed_target_keeps_unprivileged_alternative(
        self, linux_non_root, monkeypatch
    ):
        _direct_routes(monkeypatch, DIRECT_NET)
        cmd = build_discovery_command(REMOTE_NET)
        assert cmd == ["nmap", "-sn", "-oX", "-", REMOTE_NET]
        assert "-PR" not in cmd and "-n" not in cmd

    def test_ipv6_target_keeps_unprivileged_method(
        self, linux_non_root, monkeypatch
    ):
        _direct_routes(monkeypatch, DIRECT_NET)
        cmd = build_discovery_command("2001:db8::/64")
        assert cmd == ["nmap", "-sn", "-oX", "-", "2001:db8::/64"]
        assert "-PR" not in cmd

    def test_run_nmap_ping_executes_exact_local_command_and_forwards_stop(
        self, linux_non_root, monkeypatch
    ):
        _direct_routes(monkeypatch, DIRECT_NET)
        calls = []
        stop = lambda: False

        def fake_run(cmd, timeout, should_stop=None):
            calls.append((cmd, timeout, should_stop))
            return _completed(PING_XML)

        monkeypatch.setattr(device_fingerprint, "run_process", fake_run)
        assert _run_nmap_ping(DIRECT_NET, should_stop=stop) == PING_XML
        assert calls == [(
            ["/usr/bin/sudo", "nmap", "-sn", "-PR", "-n", "-oX", "-", DIRECT_NET],
            300,
            stop,
        )]

    def test_remote_target_does_not_use_sudo(self, linux_non_root, monkeypatch):
        _direct_routes(monkeypatch, DIRECT_NET)
        calls = []
        monkeypatch.setattr(
            device_fingerprint,
            "run_process",
            lambda cmd, timeout, should_stop=None: calls.append(cmd) or _completed(PING_XML),
        )
        _run_nmap_ping(REMOTE_NET)
        assert calls == [["nmap", "-sn", "-oX", "-", REMOTE_NET]]


class TestDiscoveryPrivilegeFailures:
    def test_missing_sudo_is_explicit_failure_and_never_runs_nmap(
        self, no_sudo, monkeypatch
    ):
        _direct_routes(monkeypatch, DIRECT_NET)
        runs = []
        messages = []
        monkeypatch.setattr(
            device_fingerprint, "run_process",
            lambda *a, **k: runs.append(a) or _completed(PING_XML),
        )
        monkeypatch.setattr(
            device_fingerprint, "display", lambda message, *a, **k: messages.append(str(message))
        )
        with pytest.raises(SudoUnavailable):
            build_discovery_command(DIRECT_NET)
        assert _run_nmap_ping(DIRECT_NET) is None
        assert runs == []
        assert any("sudo" in message and "ARP" in message for message in messages)

    def test_sudo_password_refusal_is_not_an_empty_success(self, linux_non_root, monkeypatch):
        _direct_routes(monkeypatch, DIRECT_NET)
        messages = []
        monkeypatch.setattr(
            device_fingerprint,
            "run_process",
            lambda *a, **k: _completed(
                code=1, stderr="sudo: a password is required"
            ),
        )
        monkeypatch.setattr(
            device_fingerprint, "display", lambda message, *a, **k: messages.append(str(message))
        )
        assert _run_nmap_ping(DIRECT_NET) is None
        assert any("sudo" in message or "ARP" in message for message in messages)
        assert any("nmap command failed" in message for message in messages)

    def test_fingerprint_local_sudo_failure_is_discovery_failed(self, no_sudo, monkeypatch):
        _direct_routes(monkeypatch, DIRECT_NET)
        monkeypatch.setattr(
            device_fingerprint, "run_process",
            lambda *a, **k: pytest.fail("nmap must not run without sudo"),
        )
        with pytest.raises(DiscoveryFailed):
            fingerprint(DIRECT_NET, "session-arp-nosudo", auto_confirm=True)


class TestDiscoveryXmlExtraction:
    def test_detailed_parser_extracts_ip_mac_and_hostname(self):
        assert _parse_active_hosts_detailed(PING_XML) == [
            ("192.168.1.10", "aa:bb:cc:dd:ee:ff", "lab-host.local"),
            ("192.168.1.20", "11:22:33:44:55:66", ""),
        ]

    def test_valid_empty_xml_is_empty_not_failure(self):
        assert _parse_active_hosts_detailed(EMPTY_VALID_XML) == []

    def test_fingerprint_extracts_mac_hostname_and_keeps_hosts(self, monkeypatch):
        monkeypatch.setattr(
            device_fingerprint, "_run_nmap_ping", lambda target: PING_XML
        )
        monkeypatch.setattr(
            device_fingerprint,
            "_run_nmap_os",
            Mock(side_effect=AssertionError("OS detection must not run in DISCOVER")),
        )
        findings = fingerprint(DIRECT_NET, "session-arp-xml", auto_confirm=True)
        assert isinstance(findings, FingerprintFindings)
        assert [f.target_ip for f in findings] == ["192.168.1.10", "192.168.1.20"]
        assert all(f.service_version == "" for f in findings)
        assert all("192.168.1.10" not in (f.evidence.raw or "") or "aa:bb:cc:dd:ee:ff" in f.evidence.raw
                   for f in findings if f.target_ip == "192.168.1.10")
        assert any("lab-host.local" in (f.evidence.raw or "") for f in findings)

    def test_fingerprint_local_evidence_command_records_arp_argv(self, monkeypatch):
        _direct_routes(monkeypatch, DIRECT_NET)
        monkeypatch.setattr(
            device_fingerprint, "_run_nmap_ping", lambda target: PING_XML
        )
        findings = fingerprint(DIRECT_NET, "session-arp-evidence", auto_confirm=True)
        assert findings
        assert all(
            f.evidence.command
            == f"nmap -sn -PR -n -oX - {DIRECT_NET}"
            for f in findings
        )

    def test_empty_valid_xml_returns_empty_findings_not_failure(self, monkeypatch):
        monkeypatch.setattr(
            device_fingerprint, "_run_nmap_ping", lambda target: EMPTY_VALID_XML
        )
        assert fingerprint(DIRECT_NET, "session-arp-empty", auto_confirm=True) == []

    def test_no_ping_result_raises_discovery_failed(self, monkeypatch):
        monkeypatch.setattr(device_fingerprint, "_run_nmap_ping", lambda target: None)
        with pytest.raises(DiscoveryFailed):
            fingerprint(DIRECT_NET, "session-arp-fail", auto_confirm=True)

    def test_discovery_with_context_marks_missing_sudo_failed(
        self, no_sudo, monkeypatch
    ):
        _direct_routes(monkeypatch, DIRECT_NET)
        monkeypatch.setattr(
            device_fingerprint, "run_process_raw",
            lambda *a, **k: pytest.fail("nmap must not run without sudo"),
        )
        evidence = device_fingerprint.discovery_with_context(
            DIRECT_NET, "session-arp-ctx", context_id="ctx-arp-nosudo",
            auto_confirm=True,
        )
        assert evidence.failed is True
        assert evidence.active_ips == []
        assert evidence.run.raw.launch_error == "SudoUnavailable"
        assert evidence.coverage_certified is False

    def test_discovery_interruption_propagates_without_fabricated_result(
        self, linux_non_root, monkeypatch
    ):
        _direct_routes(monkeypatch, DIRECT_NET)

        def interrupted(cmd, timeout, should_stop=None):
            assert should_stop() is True
            raise ScanInterrupted("stop during discovery")

        monkeypatch.setattr(device_fingerprint, "run_process", interrupted)
        with pytest.raises(ScanInterrupted):
            _run_nmap_ping(DIRECT_NET, should_stop=lambda: True)


# ---------------------------------------------------------------------------
# B. D2 — DISCOVER et OS detection séparés
# ---------------------------------------------------------------------------

def _capture_progress(monkeypatch):
    calls = []

    class FakeProgress:
        def __init__(self, *columns, **kwargs):
            self.columns = columns
            self.kwargs = kwargs
            self.descriptions = []
            calls.append(self)

        def __enter__(self):
            return self

        def __exit__(self, *exc_info):
            return False

        def add_task(self, description, total=None):
            self.descriptions.append(description)
            return len(self.descriptions) - 1

        def refresh(self):
            pass

    monkeypatch.setattr(device_fingerprint, "Progress", FakeProgress)
    return calls


class TestDiscoverOsSeparation:
    def test_fingerprint_never_calls_run_nmap_os(self, monkeypatch):
        os_mock = Mock(side_effect=AssertionError("-O must not run during DISCOVER"))
        monkeypatch.setattr(device_fingerprint, "_run_nmap_ping", lambda target: PING_XML)
        monkeypatch.setattr(device_fingerprint, "_run_nmap_os", os_mock)
        result = fingerprint(DIRECT_NET, "session-no-os", auto_confirm=True)
        os_mock.assert_not_called()
        assert len(result) == 2
        assert not any(f.service_version for f in result)

    def test_fingerprint_progress_has_no_pass2_os_label(self, monkeypatch):
        calls = _capture_progress(monkeypatch)
        monkeypatch.setattr(device_fingerprint, "_run_nmap_ping", lambda target: PING_XML)
        monkeypatch.setattr(
            device_fingerprint,
            "_run_nmap_os",
            Mock(side_effect=AssertionError("-O must not run during DISCOVER")),
        )
        fingerprint(DIRECT_NET, "session-progress", auto_confirm=True)
        assert len(calls) == 1
        labels = [
            getattr(column, "text_format", "")
            for column in calls[0].columns
        ]
        joined = " ".join(labels)
        assert "Pass 2/2" not in joined
        assert "Identification du système" not in joined
        assert "Découverte des hôtes" in joined
        assert calls[0].descriptions == [DIRECT_NET]

    def test_fingerprint_does_not_report_or_depend_on_os_failures(self, monkeypatch):
        monkeypatch.setattr(device_fingerprint, "_run_nmap_ping", lambda target: PING_XML)
        result = fingerprint(DIRECT_NET, "session-no-failure", auto_confirm=True)
        assert not hasattr(result, "os_detection_failures")

    def test_os_timeout_remains_fixed_at_60_seconds(self, linux_root, monkeypatch):
        calls = []

        def fake_run(cmd, timeout, should_stop=None):
            calls.append((cmd, timeout, should_stop))
            return _completed(OS_XML)

        monkeypatch.setattr(device_fingerprint, "run_process", fake_run)
        assert _run_nmap_os(TARGET) == OS_XML
        assert calls[0][0] == ["nmap", "-O", "--osscan-guess", "-oX", "-", TARGET]
        assert calls[0][1] == 60

    def test_run_os_detection_still_returns_none_on_failure(self, monkeypatch):
        monkeypatch.setattr(
            device_fingerprint, "_run_nmap_os",
            Mock(side_effect=DiscoveryFailed("nmap timed out after 60s")),
        )
        assert run_os_detection(TARGET) is None


class TestAutoScanPipeline:
    @staticmethod
    def _fake_nmap(hosts, open_ports=None):
        open_ports = dict(open_ports or {})
        calls = []

        def ping_xml(ips):
            body = "".join(
                f'<host><status state="up" reason="arp-response"/>'
                f'<address addr="{ip}" addrtype="ipv4"/></host>'
                for ip in ips
            )
            return f'<?xml version="1.0"?><nmaprun>{body}{RUN_OK}</nmaprun>'

        def tcp_closed(ip):
            return (
                '<?xml version="1.0"?><nmaprun>'
                '<scaninfo type="connect" protocol="tcp" numservices="1" services="80"/>'
                f'<host><status state="up"/><address addr="{ip}" addrtype="ipv4"/>'
                '<ports><extraports state="closed" count="1"/></ports></host>'
                f'{RUN_OK}</nmaprun>'
            )

        def tcp_open(ip, port=80):
            return (
                '<?xml version="1.0"?><nmaprun>'
                f'<scaninfo type="connect" protocol="tcp" numservices="1" services="{port}"/>'
                f'<host><status state="up"/><address addr="{ip}" addrtype="ipv4"/>'
                f'<ports><port protocol="tcp" portid="{port}">'
                '<state state="open" reason="syn-ack"/><service name="http"/></port></ports>'
                f'</host>{RUN_OK}</nmaprun>'
            )

        def udp_closed(ip):
            return (
                '<?xml version="1.0"?><nmaprun>'
                '<scaninfo type="udp-scan" protocol="udp" numservices="1"/>'
                f'<host><status state="up"/><address addr="{ip}" addrtype="ipv4"/>'
                '<ports><extraports state="closed" count="1"/></ports></host>'
                f'{RUN_OK}</nmaprun>'
            )

        def fake_run(cmd, *args, **kwargs):
            cmd = list(cmd)
            calls.append(cmd)
            target = cmd[-1]
            if "-sn" in cmd:
                return _completed(ping_xml(hosts))
            if "-O" in cmd:
                return _completed(OS_XML.replace("192.0.2.10", target))
            if "-sU" in cmd:
                return _completed(udp_closed(target))
            if "-sV" in cmd:
                return _completed(tcp_open(target, open_ports.get(target, 80)))
            if target in open_ports:
                return _completed(tcp_open(target, open_ports[target]))
            return _completed(tcp_closed(target))

        return fake_run, calls

    def test_standard_pipeline_runs_no_os_detection(self, isolated_db, monkeypatch):
        fake, calls = self._fake_nmap([TARGET])
        monkeypatch.setattr(subprocess, "run", fake)
        monkeypatch.setattr("cli.privilege_notice_required", lambda: False)
        result = cli.PipelineResult()
        cli._run_pipeline(NETWORK, "normal", "no-os-discovery", True, result)
        assert not any("-O" in cmd for cmd in calls)
        assert any("-sn" in cmd for cmd in calls)
        assert any(step.name == "discover" and step.status == "ok" for step in result.steps)
        assert db.get_session("no-os-discovery")["status"] == "completed"

    def test_auto_scan_declined_os_never_calls_run_os_detection_or_minus_o(
        self, isolated_db, monkeypatch
    ):
        fake, calls = self._fake_nmap([TARGET])
        monkeypatch.setattr(subprocess, "run", fake)
        monkeypatch.setattr("cli.privilege_notice_required", lambda: False)
        os_mock = Mock(side_effect=AssertionError("declined OS must not run"))
        monkeypatch.setattr("recon.device_fingerprint.run_os_detection", os_mock)

        result = CliRunner().invoke(
            cli.app,
            ["auto_scan", "--target", TARGET, "--session", "auto-decline-os"],
            input="y\ny\nn\nn\nn\n",
            terminal_width=160,
        )
        assert result.exit_code == 0, result.output
        os_mock.assert_not_called()
        assert not any("-O" in cmd for cmd in calls)
        outcomes = {
            (row["target_ip"], row["module"]): row["outcome"]
            for row in db.get_scan_outcomes("auto-decline-os")
        }
        assert outcomes[(TARGET, "os_detection")] == "cancelled"

    def test_auto_scan_yes_accepts_one_os_pass_per_active_host(
        self, isolated_db, monkeypatch
    ):
        hosts = ["192.0.2.10", "192.0.2.20"]
        fake, calls = self._fake_nmap(hosts)
        monkeypatch.setattr(subprocess, "run", fake)
        monkeypatch.setattr("cli.privilege_notice_required", lambda: False)
        monkeypatch.setattr(
            "recon.device_fingerprint.build_nmap_command",
            lambda cmd, **kw: list(cmd),
        )
        result = CliRunner().invoke(
            cli.app,
            ["auto_scan", "--target", NETWORK, "--session", "auto-yes-os", "--yes"],
            terminal_width=160,
        )
        assert result.exit_code == 0, result.output
        os_cmds = [cmd for cmd in calls if "-O" in cmd]
        assert len(os_cmds) == 2
        assert sorted(cmd[-1] for cmd in os_cmds) == sorted(hosts)
        # The discovery call itself never carries -O.
        assert all("-O" not in cmd for cmd in calls if "-sn" in cmd)

    def test_scan_os_remains_explicit_working_deep_pass(
        self, isolated_db, monkeypatch
    ):
        fake, calls = self._fake_nmap([TARGET])
        monkeypatch.setattr(subprocess, "run", fake)
        monkeypatch.setattr("cli.privilege_notice_required", lambda: False)
        monkeypatch.setattr(
            "recon.device_fingerprint.build_nmap_command",
            lambda cmd, **kw: list(cmd),
        )
        result = CliRunner().invoke(
            cli.app,
            ["scan", "--target", TARGET, "--os", "--session", "scan-os-explicit", "--yes"],
            terminal_width=160,
        )
        assert result.exit_code == 0, result.output
        os_cmds = [cmd for cmd in calls if "-O" in cmd]
        assert len(os_cmds) == 1
        assert os_cmds[0][-1] == TARGET
        assert not any("-O" in cmd for cmd in calls if "-sn" in cmd)
