"""Unit tests for the reusable POSIX terminal-state guard."""

from __future__ import annotations

import contextlib
import io
import os
import pty
import sys
import termios
import tty

import pytest

from core.terminal_state import terminal_state_guard


class _Stop(BaseException):
    """Non-Exception BaseException used to prove finally-based cleanup."""


@contextlib.contextmanager
def _stream_tty(monkeypatch):
    master, slave = pty.openpty()
    stream = os.fdopen(os.dup(slave), "r", buffering=1, encoding="utf-8")
    monkeypatch.setattr(sys, "stdin", stream)
    try:
        yield master, slave
    finally:
        try:
            stream.close()
        except OSError:
            pass
        os.close(slave)
        os.close(master)


def test_guard_restores_exact_nondefault_attributes(monkeypatch):
    with _stream_tty(monkeypatch) as (_master, slave):
        attrs = termios.tcgetattr(slave)
        attrs[3] &= ~(termios.ECHO | termios.IEXTEN)
        attrs[3] |= termios.ICANON
        termios.tcsetattr(slave, termios.TCSANOW, attrs)
        baseline = termios.tcgetattr(slave)

        with terminal_state_guard():
            tty.setraw(slave)
            assert termios.tcgetattr(slave) != baseline

        # The baseline had ECHO disabled on purpose: restoring must not force
        # ECHO=True or any other hard-coded default.
        assert termios.tcgetattr(slave) == baseline
        assert not (termios.tcgetattr(slave)[3] & termios.ECHO)


def test_guard_restores_on_base_exception(monkeypatch):
    with _stream_tty(monkeypatch) as (_master, slave):
        baseline = termios.tcgetattr(slave)
        with pytest.raises(_Stop):
            with terminal_state_guard():
                tty.setraw(slave)
                raise _Stop()
        assert termios.tcgetattr(slave) == baseline


def test_guard_skips_restore_when_fd_is_closed(monkeypatch):
    with _stream_tty(monkeypatch) as (_master, slave):
        baseline = termios.tcgetattr(slave)
        with terminal_state_guard():
            tty.setraw(slave)
            sys.stdin.close()
        # Closing the captured stream must neither raise nor hide the fact
        # that the underlying terminal was modified by the operation.
        assert termios.tcgetattr(slave) != baseline


def test_guard_does_not_touch_reused_fd_for_different_tty(monkeypatch):
    master1, slave1 = pty.openpty()
    stream = os.fdopen(os.dup(slave1), "r", buffering=1, encoding="utf-8")
    captured_fd = stream.fileno()
    monkeypatch.setattr(sys, "stdin", stream)
    master2, slave2 = pty.openpty()
    replacement_fd = None
    try:
        new_attrs = termios.tcgetattr(slave2)
        new_attrs[3] &= ~termios.IEXTEN
        termios.tcsetattr(slave2, termios.TCSANOW, new_attrs)
        new_baseline = termios.tcgetattr(slave2)

        with terminal_state_guard():
            tty.setraw(slave1)
            stream.close()
            replacement_fd = os.dup(slave2)
            if replacement_fd != captured_fd:
                os.dup2(replacement_fd, captured_fd)
                os.close(replacement_fd)
                replacement_fd = captured_fd
            # The replacement fd reuses the captured number and points to a
            # different terminal.
            assert replacement_fd == captured_fd

        assert termios.tcgetattr(slave2) == new_baseline
    finally:
        if replacement_fd is not None:
            try:
                os.close(replacement_fd)
            except OSError:
                pass
        try:
            stream.close()
        except OSError:
            pass
        os.close(slave1)
        os.close(master1)
        os.close(slave2)
        os.close(master2)


def test_direct_cli_entry_restores_terminal_around_app(monkeypatch):
    with _stream_tty(monkeypatch) as (_master, slave):
        baseline = termios.tcgetattr(slave)
        monkeypatch.setattr(sys, "argv", ["sentinelx-netlab", "doctor"])

        def fake_app():
            tty.setraw(sys.stdin.fileno())

        import cli
        import netlab_command

        monkeypatch.setattr(cli, "app", fake_app)
        netlab_command.main()
        assert termios.tcgetattr(slave) == baseline


def test_guard_is_noop_without_any_terminal(monkeypatch):
    monkeypatch.setattr(sys, "stdin", io.StringIO())
    monkeypatch.setattr(sys, "stdout", io.StringIO())
    monkeypatch.setattr(sys, "stderr", io.StringIO())

    def no_tty(*args, **kwargs):
        raise OSError("no controlling terminal")

    import core.terminal_state as terminal_state

    monkeypatch.setattr(terminal_state.os, "open", no_tty)
    with terminal_state_guard():
        pass
