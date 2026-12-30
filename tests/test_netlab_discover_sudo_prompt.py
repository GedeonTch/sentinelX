"""DISCOVER must leave the native sudo password prompt visible.

The host-discovery pass uses sudo for privileged ARP on directly connected
IPv4 networks. While sudo waits on /dev/tty, no live Rich display may refresh
the same terminal and overwrite the password prompt.
"""

from __future__ import annotations

import ipaddress
import os
import pty
import select
import subprocess
import sys
import termios
import time
from pathlib import Path

import pytest

import core.nmap_privileges as nmap_privileges
import recon.device_fingerprint as device_fingerprint

REPO_ROOT = Path(__file__).resolve().parents[1]
TARGETS = ["192.168.57.7", "192.168.57.0/24"]


def _write_executable(path: Path, content: str) -> None:
    path.write_text(content, encoding="utf-8")
    path.chmod(0o755)


def _prepare_pty_discover(tmp_path: Path) -> tuple[Path, dict[str, str]]:
    bindir = tmp_path / "fakebin"
    bindir.mkdir()
    _write_executable(
        bindir / "sudo",
        f"#!{sys.executable}\n"
        + '''import os, sys, termios
fd = os.open("/dev/tty", os.O_RDWR)
attrs = termios.tcgetattr(fd)
changed = attrs.copy()
changed[3] &= ~(termios.ECHO | termios.ECHONL)
termios.tcsetattr(fd, termios.TCSANOW, changed)
os.write(fd, b"[sudo] password for netlab-test: ")
line = b""
while not line.endswith(b"\\n"):
    chunk = os.read(fd, 1)
    if not chunk:
        break
    line += chunk
termios.tcsetattr(fd, termios.TCSANOW, attrs)
os.close(fd)
if not line.strip():
    sys.stderr.write("sudo: no password\\n")
    sys.exit(1)
os.execvp(sys.argv[1], sys.argv[1:])
''',
    )
    _write_executable(
        bindir / "nmap",
        f"#!{sys.executable}\n"
        + '''import sys
target = sys.argv[-1]
if target == "192.168.57.0/24":
    ips = ["192.168.57.1", "192.168.57.2", "192.168.57.3", "192.168.57.7"]
else:
    ips = ["192.168.57.7"]
hosts = "".join(
    f'<host><status state="up" reason="arp-response"/>'
    f'<address addr="{ip}" addrtype="ipv4"/>'
    f'<address addr="aa:bb:cc:dd:ee:{index:02x}" addrtype="mac"/>'
    f'</host>'
    for index, ip in enumerate(ips, start=1)
)
sys.stdout.write(
    '<?xml version="1.0"?><nmaprun>'
    + hosts
    + '<runstats><finished time="1700000000" exit="success"/>'
    + f'<hosts up="{len(ips)}" down="0" total="{len(ips)}"/></runstats>'
    + '</nmaprun>'
)
''',
    )
    helper = tmp_path / "discover_helper.py"
    helper.write_text(
        '''import fcntl, ipaddress, os, sys, termios
fcntl.ioctl(0, termios.TIOCSCTTY, 0)
repo_root = sys.argv[1]
target = sys.argv[2]
sys.path.insert(0, repo_root)
from core import nmap_privileges
import recon.device_fingerprint as df
nmap_privileges.is_linux = lambda: True
nmap_privileges.effective_uid = lambda: 1000
df._direct_ipv4_routes = lambda: [ipaddress.IPv4Network("192.168.57.0/24")]
print("HARNESS_READY", flush=True)
findings = df.fingerprint(target, "session-pty-discover", auto_confirm=True)
print("HARNESS_FINDINGS=%d" % len(findings), flush=True)
''',
        encoding="utf-8",
    )
    env = dict(os.environ)
    env.update({
        "PATH": f"{bindir}{os.pathsep}{os.environ.get('PATH', '')}",
        "TERM": "xterm-256color",
        "HOME": str(tmp_path / "home"),
        "PYTHONPATH": str(REPO_ROOT),
        "PYTHONDONTWRITEBYTECODE": "1",
    })
    env.pop("NO_COLOR", None)
    (tmp_path / "home").mkdir()
    return helper, env


def _read_some(master: int, timeout: float) -> bytes:
    if not select.select([master], [], [], timeout)[0]:
        return b""
    try:
        return os.read(master, 4096)
    except OSError:
        return b""


@pytest.mark.parametrize("target", TARGETS)
def test_fingerprint_keeps_native_sudo_prompt_visible_in_pty(tmp_path, target):
    helper, env = _prepare_pty_discover(tmp_path)
    master, slave = pty.openpty()
    before = termios.tcgetattr(slave)
    proc = subprocess.Popen(
        [sys.executable, str(helper), str(REPO_ROOT), target],
        stdin=slave,
        stdout=slave,
        stderr=slave,
        env=env,
        start_new_session=True,
    )
    output = b""
    prompt_seen = False
    suffix_after_prompt = b""
    try:
        deadline = time.monotonic() + 8
        while time.monotonic() < deadline:
            chunk = _read_some(master, 0.05)
            if chunk:
                output += chunk
                marker = output.find(b"[sudo] password")
                if marker != -1:
                    prompt_seen = True
                    prompt_start = output.find(b": ", marker)
                    if prompt_start != -1:
                        suffix_after_prompt = output[prompt_start + 2:]
                    break
            if proc.poll() is not None:
                break

        assert prompt_seen, f"native sudo prompt was not visible: {output!r}"
        # In the broken implementation Rich's live spinner refreshes every
        # 100 ms and erases the prompt line. Give it several refresh periods
        # to reveal any live overwrite before answering the prompt.
        deadline = time.monotonic() + 0.6
        while time.monotonic() < deadline:
            chunk = _read_some(master, 0.05)
            if chunk:
                output += chunk
                suffix_after_prompt += chunk
            if proc.poll() is not None:
                break

        assert b"D\xc3\xa9couverte" not in suffix_after_prompt
        assert b"\x1b[2K" not in suffix_after_prompt

        os.write(master, b"dummy-not-secret\n")
        deadline = time.monotonic() + 8
        while proc.poll() is None and time.monotonic() < deadline:
            chunk = _read_some(master, 0.05)
            if chunk:
                output += chunk
        if proc.poll() is None:
            proc.kill()
        try:
            proc.wait(timeout=3)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()
        while True:
            chunk = _read_some(master, 0)
            if not chunk:
                break
            output += chunk
        assert proc.returncode == 0, output
        expected = 1 if target.endswith(".7") else 4
        assert f"HARNESS_FINDINGS={expected}".encode() in output
        assert termios.tcgetattr(slave) == before
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait()
        os.close(slave)
        os.close(master)


def test_privileged_discovery_command_targets_single_and_network(monkeypatch):
    monkeypatch.setattr(nmap_privileges, "is_linux", lambda: True)
    monkeypatch.setattr(nmap_privileges, "effective_uid", lambda: 1000)
    monkeypatch.setattr(
        nmap_privileges.shutil,
        "which",
        lambda name: "/usr/bin/sudo" if name == "sudo" else None,
    )
    monkeypatch.setattr(
        device_fingerprint,
        "_direct_ipv4_routes",
        lambda: [ipaddress.IPv4Network("192.168.57.0/24")],
    )
    for target in TARGETS:
        assert device_fingerprint.build_discovery_command(target) == [
            "/usr/bin/sudo", "nmap", "-sn", "-PR", "-n", "-oX", "-", target,
        ]
