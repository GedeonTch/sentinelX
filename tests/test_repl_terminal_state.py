"""Real PTY tests for terminal state restoration around REPL commands.

Every case executes against real pseudo-terminal file descriptors. A command
can disable echo/canonical mode and then return, fail, time out, be interrupted
by Ctrl+C, raise an exception or leave a child that exits abruptly. After the
dispatch, the exact saved attributes and normal command echo/parsing must be
available again.
"""

from __future__ import annotations

import contextlib
import os
import pty
import select
import subprocess
import sys
import termios
import time
from pathlib import Path

import pytest

import cli
import netlab_interactive as repl

REPO_ROOT = Path(__file__).resolve().parents[1]


TERMINAL_CHILD = r'''
import fcntl
import os
import sys
import termios
import time

try:
    fcntl.ioctl(0, termios.TIOCSCTTY, 0)
except OSError:
    pass

mode = sys.argv[1]
attrs = termios.tcgetattr(0)

if mode == "prompt":
    # Native sudo disables echo while reading a line from /dev/tty. It keeps
    # canonical input and leaves the terminal changed only if it is killed or
    # exits abnormally.
    changed = [list(value) if isinstance(value, list) else value for value in attrs]
    changed[3] &= ~(termios.ECHO | termios.ECHONL)
    termios.tcsetattr(0, termios.TCSANOW, changed)
    fd = os.open("/dev/tty", os.O_RDWR)
    os.write(fd, b"[sudo] password for netlab-test: ")
    received = b""
    while not received.endswith(b"\n"):
        chunk = os.read(fd, 1)
        if not chunk:
            break
        received += chunk
    # Simulate an elevation helper that leaves the terminal modified.
    os._exit(0 if received.strip() else 1)

changed = [list(value) if isinstance(value, list) else value for value in attrs]
changed[0] &= ~(termios.ICRNL | termios.IXON)
changed[1] &= ~termios.OPOST
changed[3] &= ~(
    termios.ECHO
    | termios.ECHONL
    | termios.ICANON
    | termios.IEXTEN
    | termios.ISIG
)
changed[6][termios.VMIN] = 0
changed[6][termios.VTIME] = 0
termios.tcsetattr(0, termios.TCSANOW, changed)

if mode == "sleep":
    while True:
        time.sleep(10)

if mode == "exit0":
    sys.exit(0)

if mode == "exit7":
    sys.exit(7)

if mode == "hardexit":
    os._exit(9)

sys.exit(2)
'''


REPL_CTRL_C_HELPER = r'''
import fcntl
import os
import sys
import termios
import time

try:
    fcntl.ioctl(0, termios.TIOCSCTTY, 0)
except OSError:
    pass

repo_root = sys.argv[1]
sys.path.insert(0, repo_root)

import cli
import netlab_interactive as repl


def mutate_terminal():
    attrs = termios.tcgetattr(0)
    changed = [list(value) if isinstance(value, list) else value for value in attrs]
    changed[3] &= ~(termios.ECHO | termios.ECHONL | termios.ICANON | termios.IEXTEN)
    termios.tcsetattr(0, termios.TCSANOW, changed)


def fake_app(*, args, prog_name, standalone_mode):
    if args == ["block-ctrlc"]:
        mutate_terminal()
        sys.stdout.write("BLOCK_READY\n")
        sys.stdout.flush()
        time.sleep(30)
        return
    if args == ["after-ctrl-c"]:
        sys.stdout.write("AFTER_COMMAND_EXECUTED\n")
        sys.stdout.flush()
        raise SystemExit(0)
    sys.stdout.write("OTHER_COMMAND=" + repr(args) + "\n")
    sys.stdout.flush()


cli.app = fake_app
repl._dispatch(["block-ctrlc"])
sys.stdout.write("DISPATCH_RETURNED\n")
sys.stdout.flush()
line = sys.stdin.readline()
sys.stdout.write("READ_LINE=" + line.strip() + "\n")
sys.stdout.flush()
cmd, args = repl._parse_input(line.strip())
if cmd:
    try:
        repl._dispatch(args)
    except SystemExit:
        pass
sys.stdout.write("HELPER_DONE\n")
sys.stdout.flush()
'''


class _BaseFailure(BaseException):
    """Non-Exception BaseException to prove unconditional cleanup."""


@pytest.fixture
def child_script(tmp_path):
    path = tmp_path / "terminal_child.py"
    path.write_text(TERMINAL_CHILD, encoding="utf-8")
    return path


@pytest.fixture
def quiet_display(monkeypatch):
    import core.logger as logger

    monkeypatch.setattr(logger, "display", lambda *args, **kwargs: None)


def _read_until(fd: int, marker: bytes, timeout: float = 4.0) -> bytes:
    data = b""
    deadline = time.monotonic() + timeout
    while marker not in data:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            break
        ready, _, _ = select.select([fd], [], [], min(0.05, remaining))
        if not ready:
            continue
        try:
            chunk = os.read(fd, 4096)
        except OSError:
            break
        if not chunk:
            break
        data += chunk
    return data


def _drain(fd: int) -> bytes:
    data = b""
    while select.select([fd], [], [], 0)[0]:
        try:
            chunk = os.read(fd, 4096)
        except OSError:
            break
        if not chunk:
            break
        data += chunk
    return data


@contextlib.contextmanager
def _pty_terminal(monkeypatch):
    master, slave = pty.openpty()
    attrs = termios.tcgetattr(slave)
    # Deliberately use a non-default baseline so restoration must preserve
    # every attribute, not merely force ECHO=True.
    attrs[3] &= ~termios.IEXTEN
    attrs[3] |= termios.ECHO
    termios.tcsetattr(slave, termios.TCSANOW, attrs)
    baseline = termios.tcgetattr(slave)
    stdin_file = os.fdopen(
        os.dup(slave), "r", buffering=1, encoding="utf-8", errors="replace"
    )
    monkeypatch.setattr(sys, "stdin", stdin_file)
    try:
        yield master, slave, baseline
    finally:
        try:
            stdin_file.close()
        except OSError:
            pass
        os.close(slave)
        os.close(master)


def _run_child(script: Path, mode: str, slave: int, **kwargs):
    return subprocess.run(
        [sys.executable, str(script), mode],
        stdin=slave,
        stdout=slave,
        stderr=slave,
        start_new_session=True,
        **kwargs,
    )


def _assert_exact_state_and_next_command(
    master: int, slave: int, baseline: list
) -> None:
    assert termios.tcgetattr(slave) == baseline
    _drain(master)
    _drain(slave)

    os.write(master, b"doctor --help\n")
    echoed = _read_until(master, b"\n")
    assert b"doctor --help" in echoed
    line = _read_until(slave, b"\n")
    assert line == b"doctor --help\n"
    assert repl._parse_input(line.decode("utf-8").strip()) == (
        "doctor",
        ["doctor", "--help"],
    )


@pytest.mark.parametrize(
    "outcome",
    [
        "success",
        "failure",
        "child_exit",
        "timeout",
        "exception",
        "base_exception",
        "keyboard_interrupt",
    ],
)
def test_dispatch_restores_terminal_state_after_every_exit(
    monkeypatch, child_script, quiet_display, outcome
):
    with _pty_terminal(monkeypatch) as (master, slave, baseline):
        def fake_dispatch(args):
            if outcome == "success":
                _run_child(child_script, "exit0", slave, check=True)
                return
            if outcome == "failure":
                _run_child(child_script, "exit7", slave, check=True)
                return
            if outcome == "child_exit":
                _run_child(child_script, "hardexit", slave)
                return
            if outcome == "timeout":
                with pytest.raises(subprocess.TimeoutExpired):
                    _run_child(child_script, "sleep", slave, timeout=0.25)
                return
            if outcome == "exception":
                _run_child(child_script, "exit0", slave, check=True)
                raise RuntimeError("command failure")
            if outcome == "base_exception":
                _run_child(child_script, "exit0", slave, check=True)
                raise _BaseFailure("stop")
            if outcome == "keyboard_interrupt":
                _run_child(child_script, "exit0", slave, check=True)
                raise KeyboardInterrupt()

        monkeypatch.setattr(repl, "_dispatch_direct", fake_dispatch)
        if outcome == "base_exception":
            with pytest.raises(_BaseFailure):
                repl._dispatch(["example"])
        elif outcome == "keyboard_interrupt":
            with pytest.raises(KeyboardInterrupt):
                repl._dispatch(["example"])
        else:
            repl._dispatch(["example"])
        _assert_exact_state_and_next_command(master, slave, baseline)


def test_native_sudo_prompt_auth_then_terminal_echo_is_usable(
    monkeypatch, tmp_path, child_script, quiet_display
):
    with _pty_terminal(monkeypatch) as (master, slave, baseline):
        invoked = []

        def fake_app(*, args, prog_name, standalone_mode):
            invoked.append(list(args))
            proc = subprocess.Popen(
                [sys.executable, str(child_script), "prompt"],
                stdin=slave,
                stdout=slave,
                stderr=slave,
                start_new_session=True,
            )
            seen = _read_until(master, b": ", timeout=3)
            assert b"[sudo] password for netlab-test:" in seen
            os.write(master, b"dummy-not-secret\n")
            assert proc.wait(timeout=3) == 0

        monkeypatch.setattr(cli, "app", fake_app)
        repl._dispatch(["scan", "--target", "192.168.57.7"])
        assert invoked == [["scan", "--target", "192.168.57.7"]]
        _assert_exact_state_and_next_command(master, slave, baseline)


def test_timeout_at_native_sudo_prompt_restores_terminal_and_echo(
    monkeypatch, tmp_path, child_script, quiet_display
):
    with _pty_terminal(monkeypatch) as (master, slave, baseline):
        def fake_app(*, args, prog_name, standalone_mode):
            with pytest.raises(subprocess.TimeoutExpired):
                _run_child(child_script, "prompt", slave, timeout=0.3)

        monkeypatch.setattr(cli, "app", fake_app)
        repl._dispatch(["scan", "--target", "192.168.57.7"])
        prompt_output = _drain(master)
        assert b"[sudo] password for netlab-test:" in prompt_output
        _assert_exact_state_and_next_command(master, slave, baseline)


def test_real_ctrl_c_restores_terminal_and_next_command_executes(
    monkeypatch, tmp_path
):
    helper = tmp_path / "repl_ctrl_c_helper.py"
    helper.write_text(REPL_CTRL_C_HELPER, encoding="utf-8")
    home = tmp_path / "home"
    home.mkdir(mode=0o700)

    master, slave = pty.openpty()
    attrs = termios.tcgetattr(slave)
    attrs[3] &= ~termios.IEXTEN
    attrs[3] |= termios.ECHO
    termios.tcsetattr(slave, termios.TCSANOW, attrs)
    baseline = termios.tcgetattr(slave)

    env = dict(os.environ)
    env.update({
        "HOME": str(home),
        "PYTHONPATH": str(REPO_ROOT),
        "PYTHONDONTWRITEBYTECODE": "1",
        "TERM": "xterm-256color",
        "NO_COLOR": "1",
    })
    proc = subprocess.Popen(
        [sys.executable, str(helper), str(REPO_ROOT)],
        stdin=slave,
        stdout=slave,
        stderr=slave,
        env=env,
        start_new_session=True,
    )
    output = b""
    try:
        output += _read_until(master, b"BLOCK_READY", timeout=10)
        assert b"BLOCK_READY" in output, output

        os.write(master, b"\x03")
        output += _read_until(master, b"DISPATCH_RETURNED", timeout=10)
        assert b"DISPATCH_RETURNED" in output, output
        assert termios.tcgetattr(slave) == baseline

        os.write(master, b"after-ctrl-c\n")
        output += _read_until(master, b"HELPER_DONE", timeout=10)
        assert b"after-ctrl-c" in output, output
        assert b"READ_LINE=after-ctrl-c" in output, output
        assert b"AFTER_COMMAND_EXECUTED" in output, output
        assert proc.wait(timeout=5) == 0
        assert termios.tcgetattr(slave) == baseline
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait(timeout=3)
        os.close(slave)
        os.close(master)
