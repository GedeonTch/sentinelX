"""SENTINEL-MONITOR-DISCOVERY-SUDO-IMPLEMENTATION-01.

Targeted tests for privileged Sentinel Monitor discovery:
- exact ``nmap -sn -PR -n -oX -`` command built with ``privileged=True``;
- only the discovery Nmap process is elevated, Python UID stays unchanged;
- IP/MAC/hostname parsing from one XML pass;
- new_host, mac_change, ARP-only recovery, absent MAC never a change;
- explicit failures (sudo refused, no TTY, missing sudo/nmap, non-zero exit,
  malformed/incomplete XML, timeout) and interruption propagation;
- host_not_observed / host_recovered functional meaning preserved;
- baseline learning uses the same privileged discovery and XML MAC.

Simulated tests only: no real sudo prompt, no real network scan.
Real Linux + sudo prompt/cache validation remains a lab check.
"""
import os
import subprocess
import sys
from unittest.mock import Mock

import pytest

import core.database as db
from core import nmap_privileges, storage_paths
from core.process_control import ScanInterrupted
from recon.device_fingerprint import (
    DiscoveryFailed,
    _parse_active_hosts_detailed,
)
from sentinel import monitor, sentinel_manager as sm
from sentinel.arp_probe import ArpProbeResult, ArpProbeStatus
from sentinel.baseline import (
    BaselineEntry,
    NetworkIdentity,
    get_baseline,
    learn_baseline,
)
from tests.fake_nmap import install, kill_leftovers, pid_alive
from tests.test_sentinel_baseline_reliability import nmap_tcp_xml

TARGET = "192.168.1.0/24"
SESSION = "session-discovery-sudo"
HOST = "192.168.1.10"
NEW_HOST = "192.168.1.99"
IDENTITY = NetworkIdentity(TARGET, "192.168.1.1", "aa:aa:aa:aa:aa:aa")
BASELINE = {
    HOST: BaselineEntry(
        asset_id="a1",
        ip=HOST,
        mac="11:22:33:44:55:66",
        ports=[22],
        last_scan="2026-01-01T00:00:00+00:00",
    ),
}


@pytest.fixture
def linux_non_root(monkeypatch):
    monkeypatch.setattr(nmap_privileges, "is_linux", lambda: True)
    monkeypatch.setattr(nmap_privileges, "effective_uid", lambda: 1000)
    monkeypatch.setattr(
        nmap_privileges.shutil,
        "which",
        lambda name: "/usr/bin/sudo" if name == "sudo" else None,
    )


def host_xml(ip, mac="", hostname="", *, state="up", reason="arp-response"):
    parts = [f'<host><status state="{state}" reason="{reason}"/>']
    if ip is not None:
        parts.append(f'<address addr="{ip}" addrtype="ipv4"/>')
    if mac:
        parts.append(f'<address addr="{mac}" addrtype="mac"/>')
    if hostname:
        parts.append(
            f'<hostnames><hostname name="{hostname}" type="PTR"/></hostnames>'
        )
    parts.append("</host>")
    return "".join(parts)


def discovery_xml(*hosts, finished="success", include_runstats=True):
    runstats = (
        f'<runstats><finished exit="{finished}"/></runstats>'
        if include_runstats
        else ""
    )
    return (
        '<?xml version="1.0"?>'
        f"<nmaprun>{''.join(hosts)}{runstats}</nmaprun>"
    )


def completed(stdout="", code=0, stderr=""):
    return subprocess.CompletedProcess(["nmap"], code, stdout, stderr)


def run_with_result(monkeypatch, result):
    calls = []

    def fake_run(cmd, timeout, should_stop=None, **kwargs):
        calls.append((cmd, timeout, should_stop, kwargs))
        if isinstance(result, Exception):
            raise result
        return result

    monkeypatch.setattr("recon.device_fingerprint.run_process", fake_run)
    return calls


def tcp_stub(monkeypatch, ports=(22,)):
    calls = []

    def fake_tcp(ip, skip_host_discovery=False, should_stop=None):
        calls.append((ip, skip_host_discovery, should_stop))
        return monitor.HostTcpObservation(ip=ip, ports=list(ports))

    monkeypatch.setattr(monitor, "_get_host_tcp_observation", fake_tcp)
    return calls


def forbid_scapy(monkeypatch):
    monkeypatch.setattr(
        monitor,
        "arp_probe",
        lambda *a, **k: pytest.fail("individual Scapy ARP probes must not run"),
    )
    monkeypatch.setattr(
        monitor,
        "_get_arp_mac",
        lambda *a, **k: pytest.fail("passive MAC lookup must not run"),
    )


# ---------------------------------------------------------------------------
# Command construction and privilege scope
# ---------------------------------------------------------------------------

def test_discovery_command_is_exact_and_uses_existing_elevation(linux_non_root, monkeypatch):
    xml = discovery_xml(
        host_xml(HOST, "AA:BB:CC:DD:EE:FF", "lab-host.local")
    )
    calls = run_with_result(monkeypatch, completed(xml))
    stop = lambda: False
    hosts = monitor._get_active_hosts(TARGET, should_stop=stop)

    cmd, timeout, passed_stop, kwargs = calls[0]
    assert cmd == [
        "/usr/bin/sudo", "nmap", "-sn", "-PR", "-n", "-oX", "-", TARGET,
    ]
    assert "-E" not in cmd and "-S" not in cmd
    assert timeout == 300
    assert passed_stop is stop
    assert "shell" not in kwargs
    assert hosts == [HOST]
    assert hosts.hosts[0].mac == "aa:bb:cc:dd:ee:ff"
    assert hosts.hosts[0].hostname == "lab-host.local"


def test_discovery_without_stop_predicate_still_uses_interruptible_runner(
    linux_non_root, monkeypatch
):
    calls = run_with_result(monkeypatch, completed(discovery_xml()))
    hosts = monitor._get_active_hosts(TARGET)
    assert hosts == []
    predicate = calls[0][2]
    assert callable(predicate) and predicate() is False


def test_only_discovery_nmap_uses_sudo_and_python_uid_is_unchanged(
    linux_non_root, monkeypatch
):
    tcp_xml = nmap_tcp_xml(HOST, open_ports=[22])
    ping_xml = discovery_xml(host_xml(HOST, "11:22:33:44:55:66", "lab"))
    commands = []

    def fake_discovery_run(cmd, timeout, should_stop=None, **kwargs):
        commands.append(list(cmd))
        return completed(ping_xml)

    def fake_tcp_run(cmd, timeout, should_stop=None, **kwargs):
        commands.append(list(cmd))
        return completed(tcp_xml)

    monkeypatch.setattr("recon.device_fingerprint.run_process", fake_discovery_run)
    monkeypatch.setattr("detect.tcp_scan.run_process", fake_tcp_run)
    before_euid = os.geteuid()
    before_storage_uid = storage_paths.effective_uid()

    obs = monitor.check_network(TARGET, SESSION, IDENTITY, BASELINE, set())

    assert obs.current_hosts == [HOST]
    assert os.geteuid() == before_euid
    assert storage_paths.effective_uid() == before_storage_uid
    assert len(commands) == 2
    assert commands[0][0] == "/usr/bin/sudo"
    assert commands[0][1:] == [
        "nmap", "-sn", "-PR", "-n", "-oX", "-", TARGET,
    ]
    assert commands[1][0] == "nmap"
    assert "sudo" not in commands[1]
    assert "-Pn" in commands[1]


def test_missing_sudo_binary_fails_without_running_nmap(monkeypatch):
    monkeypatch.setattr(nmap_privileges, "is_linux", lambda: True)
    monkeypatch.setattr(nmap_privileges, "effective_uid", lambda: 1000)
    monkeypatch.setattr(nmap_privileges.shutil, "which", lambda name: None)
    calls = []
    monkeypatch.setattr(
        "recon.device_fingerprint.run_process",
        lambda *a, **k: calls.append(a) or completed(discovery_xml()),
    )
    assert monitor._get_active_hosts(TARGET) is None
    assert calls == []


# ---------------------------------------------------------------------------
# XML parsing IP / MAC / hostname
# ---------------------------------------------------------------------------

def test_xml_parser_returns_ip_mac_and_hostname_in_one_pass():
    xml = discovery_xml(
        host_xml(HOST, "aa:bb:cc:dd:ee:ff", "lab-server.local"),
        host_xml("192.168.1.20"),
        host_xml("192.168.1.30", state="down"),
    )
    assert _parse_active_hosts_detailed(xml) == [
        (HOST, "aa:bb:cc:dd:ee:ff", "lab-server.local"),
        ("192.168.1.20", "", ""),
    ]


def test_empty_valid_xml_is_zero_hosts_not_failure():
    assert _parse_active_hosts_detailed("<nmaprun></nmaprun>") == []


@pytest.mark.parametrize(
    "xml",
    [
        "not xml <<<",
        "<notnmap/>",
        discovery_xml(host_xml(HOST), finished="error"),
        '<nmaprun><host><status state="up"/></host>'
        '<runstats><finished exit="success"/></runstats></nmaprun>',
        '<nmaprun><host><address addr="192.168.1.10" addrtype="ipv4"/>'
        '</host></nmaprun>',
    ],
)
def test_malformed_or_incomplete_xml_is_rejected(xml):
    with pytest.raises(DiscoveryFailed):
        _parse_active_hosts_detailed(xml)


def test_malformed_or_incomplete_xml_is_failed_discovery(linux_non_root, monkeypatch):
    incomplete = discovery_xml(host_xml(HOST), finished="error")
    run_with_result(monkeypatch, completed(incomplete))
    assert monitor._get_active_hosts(TARGET) is None
    monkeypatch.setattr(
        monitor, "arp_probe",
        lambda ip: ArpProbeResult(ArpProbeStatus.ERROR, ip, error="no raw socket"),
    )
    with pytest.raises(monitor.ScanFailedError):
        monitor.check_network(TARGET, SESSION, IDENTITY, BASELINE, set())


# ---------------------------------------------------------------------------
# Cycle behavior preserved: new_host, mac_change, ARP recovery, MAC absence
# ---------------------------------------------------------------------------

def test_new_host_and_mac_change_use_nmap_xml_without_scapy(linux_non_root, monkeypatch):
    xml = discovery_xml(
        host_xml(HOST, "ff:ff:ff:ff:ff:ff", "changed"),
        host_xml(NEW_HOST, "aa:aa:aa:aa:aa:99", "new"),
    )
    run_with_result(monkeypatch, completed(xml))
    forbid_scapy(monkeypatch)
    tcp_calls = tcp_stub(monkeypatch, ports=[22])

    obs = monitor.check_network(TARGET, SESSION, IDENTITY, BASELINE, set())
    new_hosts = [c for c in obs.candidate_changes if c.change_type == "new_host"]
    mac_changes = [c for c in obs.candidate_changes if c.change_type == "mac_change"]

    assert [c.asset_ip for c in new_hosts] == [NEW_HOST]
    assert [c.asset_ip for c in mac_changes] == [HOST]
    assert "ff:ff:ff:ff:ff:ff" in mac_changes[0].detail
    assert sorted(ip for ip, _skip, _stop in tcp_calls) == sorted([HOST, NEW_HOST])
    assert all(skip for _ip, skip, _stop in tcp_calls)


def test_absent_mac_in_xml_is_never_a_mac_change(linux_non_root, monkeypatch):
    xml = discovery_xml(host_xml(HOST, mac="", hostname="no-mac"))
    run_with_result(monkeypatch, completed(xml))
    forbid_scapy(monkeypatch)
    tcp_stub(monkeypatch, ports=[22])

    obs = monitor.check_network(TARGET, SESSION, IDENTITY, BASELINE, set())
    assert [c for c in obs.candidate_changes if c.change_type == "mac_change"] == []
    assert obs.current_hosts == [HOST]


def test_known_host_without_classic_ip_answer_is_recovered_via_arp(linux_non_root, monkeypatch):
    xml = discovery_xml(
        host_xml(HOST, "11:22:33:44:55:66", "arp-only", reason="arp-response")
    )
    run_with_result(monkeypatch, completed(xml))
    forbid_scapy(monkeypatch)
    tcp_calls = tcp_stub(monkeypatch, ports=[22])

    obs = monitor.check_network(TARGET, SESSION, IDENTITY, BASELINE, {HOST})

    assert obs.current_hosts == [HOST]
    assert obs.ping_hosts == [HOST]
    assert obs.host_arp_status == {}
    assert tcp_calls == [(HOST, True, None)]
    assert [c for c in obs.candidate_changes if c.change_type == "new_host"] == []
    assert [c for c in obs.candidate_changes if c.change_type == "mac_change"] == []


def test_absent_known_host_and_recovery_keep_host_transition_semantics(
    linux_non_root, monkeypatch
):
    monkeypatch.setattr(
        sm, "_route_output",
        lambda ip: "192.168.1.10 dev eth0 src 192.168.1.5 uid 0\n",
    )
    state = sm.NetworkState(
        stamp=Mock(),
        known_hosts={HOST},
        initial_ports={},
        ports_initialized={},
        open_ports={},
        port_absent_count={},
        notified_port_not_open={},
        host_absent_count={},
        host_not_observed=set(),
        target_network=TARGET,
    )

    run_with_result(monkeypatch, completed(discovery_xml()))
    first = monitor.check_network(TARGET, SESSION, IDENTITY, BASELINE, {HOST})
    assert first.current_hosts == []
    assert first.host_arp_status == {HOST: ArpProbeStatus.NOT_OBSERVED}
    assert sm._compute_host_transitions(first, state) == []

    second = monitor.check_network(TARGET, SESSION, IDENTITY, BASELINE, {HOST})
    changes = sm._compute_host_transitions(second, state)
    assert [c.change_type for c in changes] == ["host_not_observed"]
    assert HOST in state.host_not_observed

    run_with_result(
        monkeypatch,
        completed(discovery_xml(host_xml(HOST, "11:22:33:44:55:66"))),
    )
    forbid_scapy(monkeypatch)
    tcp_stub(monkeypatch, ports=[22])
    back = monitor.check_network(TARGET, SESSION, IDENTITY, BASELINE, {HOST})
    recovered = sm._compute_host_transitions(back, state)
    assert [c.change_type for c in recovered] == ["host_recovered"]
    assert HOST not in state.host_not_observed


# ---------------------------------------------------------------------------
# Explicit failures and interruption
# ---------------------------------------------------------------------------

def test_valid_zero_host_answer_is_distinct_from_discovery_failure(
    linux_non_root, monkeypatch
):
    run_with_result(monkeypatch, completed(discovery_xml()))
    hosts = monitor._get_active_hosts(TARGET)
    assert hosts == []  # valid empty result, not None

    obs = monitor.check_network(TARGET, SESSION, IDENTITY, {}, set())
    assert obs.current_hosts == []
    assert obs.ping_failed is False


@pytest.mark.parametrize(
    "result",
    [
        completed("", code=1, stderr="sudo: authentication failed"),
        completed("", code=1, stderr="sudo: a password is required"),
        completed("", code=1, stderr="sudo: a terminal is required to read the password"),
        completed("", code=1, stderr=""),
    ],
)
def test_refused_authentication_or_missing_tty_is_explicit_failure(
    linux_non_root, monkeypatch, result
):
    run_with_result(monkeypatch, result)
    assert monitor._get_active_hosts(TARGET) is None
    monkeypatch.setattr(
        monitor, "arp_probe",
        lambda ip: ArpProbeResult(ArpProbeStatus.ERROR, ip, error="no raw socket"),
    )
    with pytest.raises(monitor.ScanFailedError):
        monitor.check_network(TARGET, SESSION, IDENTITY, BASELINE, set())


def test_non_zero_exit_discards_stdout_xml(linux_non_root, monkeypatch):
    run_with_result(
        monkeypatch,
        completed(
            discovery_xml(host_xml(HOST, "11:22:33:44:55:66")),
            code=1,
            stderr="nmap failed",
        ),
    )
    assert monitor._get_active_hosts(TARGET) is None


def test_missing_nmap_is_explicit_failure(linux_non_root, monkeypatch):
    def missing(cmd, timeout, should_stop=None, **kwargs):
        raise FileNotFoundError("nmap")

    monkeypatch.setattr("recon.device_fingerprint.run_process", missing)
    assert monitor._get_active_hosts(TARGET) is None


def test_timeout_is_explicit_failure_not_empty_network(linux_non_root, monkeypatch):
    def timeout(cmd, timeout, should_stop=None, **kwargs):
        raise subprocess.TimeoutExpired(cmd, timeout)

    monkeypatch.setattr("recon.device_fingerprint.run_process", timeout)
    assert monitor._get_active_hosts(TARGET) is None
    monkeypatch.setattr(
        monitor, "arp_probe",
        lambda ip: ArpProbeResult(ArpProbeStatus.ERROR, ip, error="no raw socket"),
    )
    with pytest.raises(monitor.ScanFailedError):
        monitor.check_network(TARGET, SESSION, IDENTITY, BASELINE, set())


def test_scan_interrupted_propagates_through_discovery(linux_non_root, monkeypatch):
    def interrupted(cmd, timeout, should_stop=None, **kwargs):
        raise ScanInterrupted("stop requested")

    monkeypatch.setattr("recon.device_fingerprint.run_process", interrupted)
    with pytest.raises(ScanInterrupted):
        monitor._get_active_hosts(TARGET, should_stop=lambda: True)


@pytest.mark.skipif(sys.platform == "win32", reason="fake nmap/sudo are POSIX shell wrappers")
def test_interruption_kills_discovery_child_process(tmp_path, monkeypatch):
    install(tmp_path, monkeypatch, "sleep")
    try:
        monkeypatch.setattr(nmap_privileges, "is_linux", lambda: True)
        monkeypatch.setattr(nmap_privileges, "effective_uid", lambda: 1000)
        started = lambda: (tmp_path / "pid").exists()
        with pytest.raises(ScanInterrupted):
            monitor._get_active_hosts("192.0.2.0/24", should_stop=started)
        pid = int((tmp_path / "pid").read_text())
        assert not pid_alive(pid), "the elevated discovery child must be stopped"
    finally:
        kill_leftovers(tmp_path)


# ---------------------------------------------------------------------------
# Baseline learning uses the privileged discovery and XML MAC
# ---------------------------------------------------------------------------

def test_baseline_learning_uses_privileged_discovery_and_xml_mac(
    linux_non_root, monkeypatch, tmp_path
):
    sentinel_dir = tmp_path / "sentinel"
    session_dir = tmp_path / "sessions"
    sentinel_dir.mkdir()
    session_dir.mkdir()
    monkeypatch.setattr(db, "get_sentinel_db_path", lambda key: sentinel_dir / f"{key}.db")
    monkeypatch.setattr(db, "get_db_path", lambda key: session_dir / f"{key}.db")
    network_id = "net-discovery-sudo"
    assert db.get_sentinel_db_path(network_id).parent == sentinel_dir
    db.init_sentinel_db(network_id)

    xml = discovery_xml(
        host_xml(HOST, "AA:BB:CC:DD:EE:FF", "lab-server.local")
    )
    calls = run_with_result(monkeypatch, completed(xml))
    monkeypatch.setattr(
        "sentinel.baseline._run_nmap_tcp",
        lambda ip, profile, ports: nmap_tcp_xml(ip, open_ports=[22]),
    )
    monkeypatch.setattr(
        "sentinel.baseline._get_arp_mac",
        lambda ip: pytest.fail("the MAC from the Nmap XML must be used"),
    )

    ok = learn_baseline(TARGET, network_id, IDENTITY)

    assert ok is True
    cmd = calls[0][0]
    assert cmd == [
        "/usr/bin/sudo", "nmap", "-sn", "-PR", "-n", "-oX", "-", TARGET,
    ]
    assert get_baseline(network_id, IDENTITY)[HOST].mac == "aa:bb:cc:dd:ee:ff"
