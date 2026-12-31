"""Unit tests for the interactive netlab shell (Ticket B).

No real network scan, no sudo, no real ~/.netlab access. Real TTY/lab checks
are performed separately and recorded in the validation report.
"""

from __future__ import annotations

import io
import os
import readline
import shutil
import stat
from pathlib import Path

import pytest
from rich.console import Console

import cli
import core.dependencies as dependencies
import core.logger as logger
import core.storage_paths as storage
import netlab_command
import netlab_interactive as repl


@pytest.fixture(autouse=True)
def restore_readline():
    original_completer = readline.get_completer()
    original_delims = readline.get_completer_delims()
    original_length = readline.get_history_length()
    while readline.get_current_history_length():
        readline.remove_history_item(0)
    readline.set_auto_history(True)
    yield
    while readline.get_current_history_length():
        readline.remove_history_item(0)
    readline.set_completer(original_completer)
    readline.set_completer_delims(original_delims)
    readline.set_history_length(original_length)
    readline.set_auto_history(True)


@pytest.fixture
def isolated_home(monkeypatch, tmp_path):
    monkeypatch.setattr(storage, "resolve_home", lambda: tmp_path)
    monkeypatch.setattr(storage, "effective_uid", lambda: os.geteuid())
    monkeypatch.setattr(storage, "is_effective_root", lambda: False)
    return tmp_path


# ---------------------------------------------------------------------------
# Entry point routing (B1-B4, B42, B44)
# ---------------------------------------------------------------------------

def test_is_interactive_terminal_requires_both_tty(monkeypatch):
    class FakeStream:
        def __init__(self, tty):
            self._tty = tty

        def isatty(self):
            return self._tty

    monkeypatch.setattr(netlab_command.sys, "stdin", FakeStream(True))
    monkeypatch.setattr(netlab_command.sys, "stdout", FakeStream(True))
    assert netlab_command._is_interactive_terminal() is True
    monkeypatch.setattr(netlab_command.sys, "stdout", FakeStream(False))
    assert netlab_command._is_interactive_terminal() is False
    monkeypatch.setattr(netlab_command.sys, "stdin", FakeStream(False))
    monkeypatch.setattr(netlab_command.sys, "stdout", FakeStream(True))
    assert netlab_command._is_interactive_terminal() is False


def test_main_uses_repl_only_for_no_args_on_tty_without_env_block(monkeypatch):
    called = []
    monkeypatch.setattr(netlab_command.sys, "argv", ["sentinelx-netlab"])
    monkeypatch.setattr(netlab_command, "_is_interactive_terminal", lambda: True)
    monkeypatch.setattr(
        repl, "run_interactive", lambda: called.append("repl")
    )
    monkeypatch.setattr(
        dependencies, "environment_ready",
        lambda *a, **k: (_ for _ in ()).throw(AssertionError("blocking check")),
    )
    netlab_command.main()
    assert called == ["repl"]


def test_main_calls_direct_app_for_args_or_non_tty(monkeypatch):
    calls = []
    monkeypatch.setattr(netlab_command, "_is_interactive_terminal", lambda: True)
    monkeypatch.setattr(cli, "app", lambda *a, **k: calls.append("app"))
    monkeypatch.setattr(
        repl, "run_interactive",
        lambda: calls.append("repl"),
    )

    monkeypatch.setattr(netlab_command.sys, "argv", ["sentinelx-netlab", "doctor"])
    netlab_command.main()
    monkeypatch.setattr(netlab_command.sys, "argv", ["sentinelx-netlab"])
    monkeypatch.setattr(netlab_command, "_is_interactive_terminal", lambda: False)
    netlab_command.main()
    assert calls == ["app", "app"]


# ---------------------------------------------------------------------------
# Prompt (B5-B6)
# ---------------------------------------------------------------------------

def test_prompt_red_x_on_colour_tty(monkeypatch):
    monkeypatch.delenv("NO_COLOR", raising=False)
    monkeypatch.setenv("TERM", "xterm-256color")
    monkeypatch.setattr(repl.sys.stdout, "isatty", lambda: True)
    assert repl._prompt() == "sentinel\001\033[31m\002X\001\033[0m\002 > "


@pytest.mark.parametrize("env", [
    {"NO_COLOR": "1", "TERM": "xterm"},
    {"NO_COLOR": "", "TERM": "xterm"},
    {"TERM": "dumb"},
    {"TERM": ""},
])
def test_prompt_plain_without_colour(monkeypatch, env):
    monkeypatch.delenv("NO_COLOR", raising=False)
    monkeypatch.setenv("TERM", "xterm")
    for key, value in env.items():
        monkeypatch.setenv(key, value)
    assert repl._prompt() == "sentinelX > "


def test_prompt_plain_when_stdout_not_tty(monkeypatch):
    monkeypatch.delenv("NO_COLOR", raising=False)
    monkeypatch.setenv("TERM", "xterm")
    monkeypatch.setattr(repl.sys.stdout, "isatty", lambda: False)
    assert repl._prompt() == "sentinelX > "


# ---------------------------------------------------------------------------
# Storage banner resolution (B34, B35, B38, B39)
# ---------------------------------------------------------------------------

def test_storage_info_normal_existing_home(isolated_home):
    home = isolated_home / ".netlab"
    home.mkdir(mode=0o700)
    assert repl._resolve_storage_info() == (
        "PERSISTENT", "AVAILABLE", str(home),
    )
    assert not (home / "sessions").exists()


def test_storage_info_absent_home_not_created(isolated_home):
    home = isolated_home / ".netlab"
    assert repl._resolve_storage_info() == (
        "PERSISTENT", "AVAILABLE", f"{home} (not yet created)",
    )
    assert not home.exists()


def test_storage_info_broken_symlink_unavailable(isolated_home):
    home = isolated_home / ".netlab"
    target = isolated_home / "other"
    target.mkdir()
    home.symlink_to(target, target_is_directory=True)
    mode, access, data_dir = repl._resolve_storage_info()
    assert mode == "PERSISTENT"
    assert access == "UNAVAILABLE"
    assert data_dir.startswith("N/A — storage unavailable (")
    assert "symbolique" in data_dir


def test_storage_info_file_instead_of_dir_unavailable(isolated_home):
    home = isolated_home / ".netlab"
    home.write_text("not a directory", encoding="utf-8")
    _mode, access, data_dir = repl._resolve_storage_info()
    assert access == "UNAVAILABLE"
    assert "storage unavailable" in data_dir


def test_storage_info_foreign_owner_unavailable(isolated_home, monkeypatch, tmp_path):
    home = isolated_home / ".netlab"
    home.mkdir(mode=0o700)
    monkeypatch.setattr(
        storage, "inspect_path",
        lambda path: storage.StoragePathState(
            Path(path), True, False, True, False, 4242, 4242, 0o700, (),
        ),
    )
    monkeypatch.setattr(
        storage, "effective_uid", lambda: 1000,
    )
    monkeypatch.setattr(dependencies, "check_netlab_dir", lambda: dependencies.DependencyCheck(
        name=".netlab", present=False, version="foreign owner",
    ))
    mode, access, data_dir = repl._resolve_storage_info()
    assert mode == "PERSISTENT"
    assert access == "UNAVAILABLE"
    assert "uid=4242" in data_dir


def test_storage_info_root(monkeypatch):
    monkeypatch.setattr(storage, "is_effective_root", lambda: True)
    monkeypatch.setattr(storage, "effective_uid", lambda: 0)
    assert repl._resolve_storage_info() == (
        "VOLATILE",
        "RESTRICTED",
        "N/A — root (persistent ops refused)",
    )


def test_storage_info_resolution_error(monkeypatch):
    monkeypatch.setattr(storage, "is_effective_root", lambda: False)
    monkeypatch.setattr(
        storage, "netlab_home",
        lambda: (_ for _ in ()).throw(RuntimeError("broken")),
    )
    assert repl._resolve_storage_info() == (
        "VOLATILE",
        "UNAVAILABLE",
        "N/A — resolution error: RuntimeError",
    )


def test_banner_displays_three_storage_lines_and_version(isolated_home, monkeypatch):
    monkeypatch.setattr(
        dependencies, "check_external_tool",
        lambda name: dependencies.DependencyCheck(
            name="nmap", present=True, version="7.94",
        ),
    )
    monkeypatch.setattr(cli, "_read_config", lambda: {"scope": "10.0.0.0/24"})
    buf = io.StringIO()
    monkeypatch.setattr(
        logger, "_console",
        Console(file=buf, width=120, color_system=None, highlight=False),
    )
    repl._print_banner()
    output = buf.getvalue()
    assert f"v{cli.VERSION}" in output
    assert "Storage Mode   : PERSISTENT" in output
    assert "Storage Access : AVAILABLE" in output
    assert f"Data Directory : {isolated_home / '.netlab'} (not yet created)" in output
    assert "Scope           : 10.0.0.0/24" in output
    assert "7.94" in output


def test_banner_no_color_emits_zero_ansi_even_on_forced_color_console(
    isolated_home, monkeypatch
):
    monkeypatch.setenv("NO_COLOR", "1")
    monkeypatch.setenv("TERM", "xterm-256color")
    monkeypatch.setattr(repl.sys.stdout, "isatty", lambda: True)
    monkeypatch.setattr(
        dependencies, "check_external_tool",
        lambda name: dependencies.DependencyCheck(name="nmap", present=False),
    )
    monkeypatch.setattr(cli, "_read_config", lambda: {})
    buf = io.StringIO()
    monkeypatch.setattr(
        logger, "_console",
        Console(
            file=buf, force_terminal=True, color_system="truecolor",
            width=120, highlight=False,
        ),
    )
    repl._print_banner()
    output = buf.getvalue()
    assert "\x1b" not in output
    assert "Storage Mode   : PERSISTENT" in output
    assert "Storage Access : AVAILABLE" in output
    assert "Data Directory : " in output
    assert "Nmap            : absent — scan indisponible" in output
    assert "[red]" not in output


def test_banner_nmap_probe_exception_falls_back_to_absent_warning(monkeypatch):
    monkeypatch.setattr(
        dependencies, "check_external_tool",
        lambda name: (_ for _ in ()).throw(RuntimeError("probe failed")),
    )
    assert "absent" in repl._banner_nmap_status()
    assert "scan indisponible" in repl._banner_nmap_status()
    assert "absent" in repl._banner_nmap_status(color=False)
    assert "[red]" not in repl._banner_nmap_status(color=False)


def test_banner_nmap_absent_is_visible_and_does_not_raise(monkeypatch):
    monkeypatch.setattr(
        dependencies, "check_external_tool",
        lambda name: dependencies.DependencyCheck(name="nmap", present=False),
    )
    assert "absent" in repl._banner_nmap_status()
    assert "scan indisponible" in repl._banner_nmap_status()


def test_banner_is_read_only(isolated_home, monkeypatch):
    def forbidden(*args, **kwargs):
        raise AssertionError("banner must not write, mkdir, chmod or open sqlite")

    monkeypatch.setattr(Path, "mkdir", forbidden)
    monkeypatch.setattr(os, "mkdir", forbidden)
    monkeypatch.setattr(os, "chmod", forbidden)
    import sqlite3
    monkeypatch.setattr(sqlite3, "connect", forbidden)
    monkeypatch.setattr(
        dependencies, "check_external_tool",
        lambda name: dependencies.DependencyCheck(
            name="nmap", present=True, version="7.94",
        ),
    )
    monkeypatch.setattr(cli, "_read_config", lambda: {})
    buf = io.StringIO()
    monkeypatch.setattr(
        logger, "_console",
        Console(file=buf, width=120, color_system=None, highlight=False),
    )
    repl._print_banner()
    assert "Storage Mode" in buf.getvalue()
    assert not (isolated_home / ".netlab").exists()


def test_banner_root_is_red_and_restricted(monkeypatch):
    monkeypatch.setattr(storage, "is_effective_root", lambda: True)
    monkeypatch.setattr(storage, "effective_uid", lambda: 0)
    monkeypatch.setattr(cli, "_read_config", lambda: {})
    monkeypatch.setattr(
        dependencies, "check_external_tool",
        lambda name: dependencies.DependencyCheck(name="nmap", present=False),
    )
    buf = io.StringIO()
    monkeypatch.setattr(
        logger, "_console",
        Console(file=buf, width=120, color_system=None, highlight=False),
    )
    repl._print_banner()
    output = buf.getvalue()
    assert "VOLATILE" in output
    assert "RESTRICTED" in output
    assert "N/A — root (persistent ops refused)" in output


# ---------------------------------------------------------------------------
# History (B9-B11, B20-B24)
# ---------------------------------------------------------------------------

def test_history_saved_private_and_persisted(isolated_home):
    readline.clear_history()
    repl._setup_history()
    readline.add_history("scan --help")
    repl._save_history()
    path = isolated_home / ".netlab" / "cli_history"
    assert path.is_file()
    assert stat.S_IMODE(path.stat().st_mode) == 0o600
    while readline.get_current_history_length():
        readline.remove_history_item(0)
    repl._setup_history()
    assert readline.get_current_history_length() == 1
    assert readline.get_history_item(1) == "scan --help"


def test_history_filter_secrets_empty_and_space_prefix():
    readline.clear_history()
    repl._add_to_history("doctor")
    repl._add_to_history("   ")
    repl._add_to_history(" scan --target 10.0.0.1")
    repl._add_to_history("netlab scan --password secret")
    repl._add_to_history("netlab scan --TOKEN abc")
    repl._add_to_history("netlab creds_check --api-key x")
    repl._add_to_history("netlab scan --community public")
    repl._add_to_history("netlab scan --passwd x")
    repl._add_to_history("netlab scan --passphrase x")
    assert readline.get_current_history_length() == 1
    assert readline.get_history_item(1) == "doctor"


def test_history_setup_disables_auto_history_and_catches_bad_file(isolated_home):
    home = isolated_home / ".netlab"
    home.mkdir(mode=0o700)
    history = home / "cli_history"
    history.write_bytes(b"\xff\xfe\x00broken")
    calls = []
    original = readline.set_auto_history
    readline.set_auto_history = lambda value: (calls.append(value), original(value))
    try:
        repl._setup_history()
    finally:
        readline.set_auto_history = original
    assert calls == [False]
    assert readline.get_history_length() == 500


def test_history_file_is_bounded_to_last_500_entries(isolated_home):
    home = isolated_home / ".netlab"
    home.mkdir(mode=0o700)
    history = home / "cli_history"
    history.write_text(
        "".join(f"cmd-{index}\n" for index in range(600)),
        encoding="utf-8",
    )
    os.chmod(history, 0o600)
    readline.clear_history()
    repl._setup_history()
    assert readline.get_current_history_length() == repl.HISTORY_MAX_ENTRIES
    assert readline.get_history_item(1) == "cmd-100"
    readline.add_history("cmd-new")
    repl._save_history()
    lines = history.read_text(encoding="utf-8").splitlines()
    assert len(lines) == repl.HISTORY_MAX_ENTRIES
    assert lines[-1] == "cmd-new"
    assert lines[-1] != "cmd-0"
    assert stat.S_IMODE(history.stat().st_mode) == 0o600


def test_history_refuses_symlink_on_read_and_save(isolated_home):
    home = isolated_home / ".netlab"
    home.mkdir(mode=0o700)
    target = isolated_home / "outside"
    target.write_text("keep\n", encoding="utf-8")
    (home / "cli_history").symlink_to(target)
    repl._setup_history()
    readline.add_history("doctor")
    repl._save_history()
    assert target.read_text(encoding="utf-8") == "keep\n"
    assert (home / "cli_history").is_symlink()


def test_history_absent_under_root(monkeypatch, tmp_path):
    monkeypatch.setattr(storage, "resolve_home", lambda: tmp_path)
    monkeypatch.setattr(storage, "is_effective_root", lambda: True)
    monkeypatch.setattr(storage, "effective_uid", lambda: 0)
    repl._setup_history()
    readline.add_history("doctor")
    repl._save_history()
    assert not (tmp_path / ".netlab").exists()


def test_history_refuses_foreign_owner(isolated_home, monkeypatch):
    home = isolated_home / ".netlab"
    home.mkdir(mode=0o700)
    history = home / "cli_history"
    history.write_text("old\n", encoding="utf-8")
    real_inspect = storage.inspect_path

    def fake_inspect(path):
        state = real_inspect(path)
        if Path(path) == history:
            return storage.StoragePathState(
                state.path, True, False, False, True,
                4242, 4242, 0o600, (),
            )
        return state

    monkeypatch.setattr(storage, "inspect_path", fake_inspect)
    repl._setup_history()
    open_calls = []
    original_open = os.open
    os.open = lambda *a, **k: (open_calls.append(a), original_open(*a, **k))[1]
    try:
        repl._save_history()
    finally:
        os.open = original_open
    assert open_calls == []
    assert history.read_text(encoding="utf-8") == "old\n"


# ---------------------------------------------------------------------------
# Completion (B25-B29, B45)
# ---------------------------------------------------------------------------

def _all_completions(monkeypatch, line, text):
    repl._setup_completion()
    monkeypatch.setattr(readline, "get_line_buffer", lambda: line)
    results = []
    for index in range(100):
        value = repl._completer(text, index)
        if value is None:
            break
        results.append(value)
    return results


def test_completion_top_level_and_nested(monkeypatch):
    assert "doctor" in _all_completions(monkeypatch, "doc", "doc")
    assert "list" in _all_completions(monkeypatch, "findings l", "l")
    assert "doctor" in _all_completions(monkeypatch, "netlab doc", "doc")
    assert "--target" in _all_completions(monkeypatch, "scan --t", "--t")
    assert "add-host" in _all_completions(
        monkeypatch, "netlab sentinel whitelist add-h", "add-h",
    )


def test_completion_netlab_space_lists_top_level(monkeypatch):
    candidates = _all_completions(monkeypatch, "netlab ", "")
    assert "doctor" in candidates
    assert "scan" in candidates
    assert "sentinel" in candidates
    assert "help" in candidates
    assert "netlab" not in candidates


def test_completion_table_includes_root_pseudo_commands_and_options():
    table = repl._build_completions()
    assert {"netlab", "help", "exit", "quit"} <= set(table[()])
    assert "--version" in table[()]
    assert "--target" in table[("scan",)]
    assert "list" in table[("findings",)]
    assert "add-host" in table[("sentinel", "whitelist")]
    repl._setup_completion()
    assert readline.get_completer_delims() == " \t\n"


def test_invalid_quotes_display_syntax_error_without_crash(monkeypatch):
    messages = []
    monkeypatch.setattr(logger, "display", lambda message: messages.append(str(message)))
    assert repl._parse_input('scan "unterminated') == (None, [])
    assert any("Syntaxe invalide" in message for message in messages)


# ---------------------------------------------------------------------------
# Parsing, help, dispatch and exceptions (B7-B18)
# ---------------------------------------------------------------------------

def test_parse_accepts_bare_and_netlab_prefix():
    assert repl._parse_input("doctor") == ("doctor", ["doctor"])
    assert repl._parse_input("netlab doctor") == ("doctor", ["doctor"])
    assert repl._parse_input("netlab scan --target 10.0.0.1") == (
        "scan", ["scan", "--target", "10.0.0.1"],
    )


def test_help_delegates_to_typer_with_netlab_prog_name(monkeypatch):
    calls = []

    def fake_app(*, args, prog_name, standalone_mode):
        calls.append((args, prog_name, standalone_mode))
        raise SystemExit(0)

    monkeypatch.setattr(cli, "app", fake_app)
    repl._dispatch_direct(["--help"])
    repl._handle_help(["help"])
    repl._handle_help(["help", "scan"])
    assert calls[0] == (["--help"], "netlab", True)
    assert calls[1] == (["--help"], "netlab", True)
    assert calls[2] == (["scan", "--help"], "netlab", True)


def test_dispatch_interrupts_and_unexpected_exception_show_type_only(monkeypatch):
    from core.logger import display as real_display
    from core.process_control import ScanInterrupted

    messages = []
    monkeypatch.setattr(logger, "display", lambda message: messages.append(str(message)))

    def raise_interrupted(**kwargs):
        raise ScanInterrupted()

    monkeypatch.setattr(cli, "app", raise_interrupted)
    repl._dispatch_direct(["doctor"])
    assert any("Commande interrompue" in m for m in messages)

    messages.clear()

    def raise_runtime(**kwargs):
        raise RuntimeError("SUPER_SECRET_VALUE")

    monkeypatch.setattr(cli, "app", raise_runtime)
    repl._dispatch_direct(["doctor"])
    assert any("RuntimeError" in m for m in messages)
    assert all("SUPER_SECRET_VALUE" not in m for m in messages)


def test_dispatch_absorbs_system_exit_and_keyboard_interrupt(monkeypatch):
    messages = []
    monkeypatch.setattr(logger, "display", lambda message: messages.append(str(message)))

    def exit_app(**kwargs):
        raise SystemExit(2)

    monkeypatch.setattr(cli, "app", exit_app)
    repl._dispatch_direct(["unknown"])

    def interrupt_app(**kwargs):
        raise KeyboardInterrupt()

    monkeypatch.setattr(cli, "app", interrupt_app)
    repl._dispatch_direct(["doctor"])
    assert any("Commande interrompue" in m for m in messages)


def test_repl_loop_handles_ctrl_c_prompt_and_eof_and_saves(monkeypatch):
    messages = []
    events = []
    inputs = iter([KeyboardInterrupt(), "doctor", EOFError()])

    def fake_input(prompt):
        value = next(inputs)
        if isinstance(value, BaseException):
            raise value
        return value

    monkeypatch.setattr("builtins.input", fake_input)
    monkeypatch.setattr(repl, "_setup_history", lambda: events.append("setup_h"))
    monkeypatch.setattr(repl, "_setup_completion", lambda: events.append("setup_c"))
    monkeypatch.setattr(repl, "_print_banner", lambda: events.append("banner"))
    monkeypatch.setattr(repl, "_save_history", lambda: events.append("save"))
    monkeypatch.setattr(repl, "_dispatch", lambda args: events.append(("dispatch", args)))
    monkeypatch.setattr(logger, "display", lambda message: messages.append(str(message)))

    repl.run_interactive()
    assert events == [
        "setup_h", "setup_c", "banner", ("dispatch", ["doctor"]), "save",
    ]
    assert messages == [""]


def test_repl_loop_exit_and_quit_cleanly_save(monkeypatch):
    saved = []
    monkeypatch.setattr(repl, "_setup_history", lambda: None)
    monkeypatch.setattr(repl, "_setup_completion", lambda: None)
    monkeypatch.setattr(repl, "_print_banner", lambda: None)
    monkeypatch.setattr(repl, "_save_history", lambda: saved.append(True))
    monkeypatch.setattr(repl, "_dispatch", lambda args: None)

    for command in ("exit", "quit", "netlab exit"):
        saved.clear()
        monkeypatch.setattr("builtins.input", lambda prompt, c=command: c)
        repl.run_interactive()
        assert saved == [True]


def test_dispatch_keyboard_interrupt_keeps_repl_alive_and_next_command_runs(monkeypatch):
    messages = []
    inputs = iter(["doctor", "findings --help", "exit"])
    calls = []

    def fake_app(*, args, prog_name, standalone_mode):
        calls.append(args)
        if args == ["doctor"]:
            raise KeyboardInterrupt()

    monkeypatch.setattr(cli, "app", fake_app)
    monkeypatch.setattr("builtins.input", lambda prompt: next(inputs))
    monkeypatch.setattr(repl, "_setup_history", lambda: None)
    monkeypatch.setattr(repl, "_setup_completion", lambda: None)
    monkeypatch.setattr(repl, "_print_banner", lambda: None)
    monkeypatch.setattr(repl, "_save_history", lambda: None)
    monkeypatch.setattr(logger, "display", lambda message: messages.append(str(message)))

    repl.run_interactive()
    assert calls == [["doctor"], ["findings", "--help"]]
    assert any("Commande interrompue" in message for message in messages)


def test_repl_loop_ctrl_c_during_command_continues(monkeypatch):
    inputs = iter(["doctor", "exit"])
    dispatched = []

    monkeypatch.setattr("builtins.input", lambda prompt: next(inputs))
    monkeypatch.setattr(repl, "_setup_history", lambda: None)
    monkeypatch.setattr(repl, "_setup_completion", lambda: None)
    monkeypatch.setattr(repl, "_print_banner", lambda: None)
    monkeypatch.setattr(repl, "_save_history", lambda: None)
    monkeypatch.setattr(
        repl, "_dispatch", lambda args: dispatched.append(args),
    )
    # Simulate the command loop receiving Ctrl+C as a caught interrupt.
    def dispatch(args):
        dispatched.append(args)
        if len(dispatched) == 1:
            logger.display("[yellow]Commande interrompue.[/yellow]")

    monkeypatch.setattr(repl, "_dispatch", dispatch)
    repl.run_interactive()
    assert dispatched == [["doctor"]]


# ---------------------------------------------------------------------------
# Pager (B30-B33, B40, B41)
# ---------------------------------------------------------------------------

def test_should_use_pager_whitelist_tty_and_less(monkeypatch):
    monkeypatch.setattr(repl.sys.stdin, "isatty", lambda: True)
    monkeypatch.setattr(repl.sys.stdout, "isatty", lambda: True)
    monkeypatch.setattr(shutil, "which", lambda name: "/usr/bin/less")
    assert repl._should_use_pager(["findings", "list"])
    assert repl._should_use_pager(["netlab", "sentinel", "whitelist", "list"])
    assert repl._should_use_pager(["config", "show"])
    assert not repl._should_use_pager(["scan", "--target", "10.0.0.1"])
    assert not repl._should_use_pager(["doctor"])


def test_should_use_pager_not_tty_or_less_missing(monkeypatch):
    monkeypatch.setattr(shutil, "which", lambda name: "/usr/bin/less")
    monkeypatch.setattr(repl.sys.stdin, "isatty", lambda: False)
    monkeypatch.setattr(repl.sys.stdout, "isatty", lambda: True)
    assert not repl._should_use_pager(["findings", "list"])
    monkeypatch.setattr(repl.sys.stdin, "isatty", lambda: True)
    monkeypatch.setattr(repl.sys.stdout, "isatty", lambda: False)
    assert not repl._should_use_pager(["findings", "list"])
    monkeypatch.setattr(repl.sys.stdout, "isatty", lambda: True)
    monkeypatch.setattr(shutil, "which", lambda name: None)
    assert not repl._should_use_pager(["findings", "list"])


def _mock_console(monkeypatch):
    buf = io.StringIO()
    real = Console(file=buf, width=100, color_system=None, highlight=False)
    monkeypatch.setattr(logger, "_console", real)
    return buf, real


def test_pager_calls_less_with_secure_env_and_restores_console(monkeypatch):
    _, real = _mock_console(monkeypatch)
    original = logger._console
    monkeypatch.setattr(shutil, "which", lambda name: "/usr/bin/less")
    monkeypatch.setattr(
        shutil, "get_terminal_size",
        lambda fallback=(80, 24): os.terminal_size((100, 5)),
    )

    def many_lines(*, args, prog_name, standalone_mode):
        from core.logger import display
        for index in range(30):
            display(f"line {index}")

    monkeypatch.setattr(cli, "app", many_lines)

    proc_calls = []

    class FakeProc:
        def __init__(self):
            self.returncode = None
            self.input = None

        def communicate(self, input=None):
            self.input = input
            self.returncode = 0

    def fake_popen(argv, **kwargs):
        proc = FakeProc()
        proc_calls.append((argv, kwargs, proc))
        return proc

    monkeypatch.setattr("subprocess.Popen", fake_popen)
    repl._dispatch_with_pager(["findings", "list"])
    assert len(proc_calls) == 1
    argv, kwargs, proc = proc_calls[0]
    assert argv == ["/usr/bin/less", "-R"]
    assert kwargs["stdin"] == __import__("subprocess").PIPE
    assert kwargs["env"]["LESSSECURE"] == "1"
    assert "shell" not in kwargs or kwargs["shell"] is False
    assert b"line 29" in proc.input
    assert "line 0" in proc.input.decode()
    assert logger._console is original


def test_pager_short_output_and_missing_less_print_directly(monkeypatch):
    emitted = []
    monkeypatch.setattr(repl, "_emit_captured", lambda console, content: emitted.append(content))

    def short_app(*, args, prog_name, standalone_mode):
        from core.logger import display
        display("short line")

    monkeypatch.setattr(cli, "app", short_app)
    monkeypatch.setattr(
        shutil, "get_terminal_size",
        lambda fallback=(80, 24): os.terminal_size((100, 50)),
    )
    repl._dispatch_with_pager(["findings", "list"])
    assert any("short line" in content for content in emitted)

    # Missing less with long output must also fall back to direct display.
    emitted.clear()
    monkeypatch.setattr(
        shutil, "get_terminal_size",
        lambda fallback=(80, 24): os.terminal_size((100, 5)),
    )
    monkeypatch.setattr(shutil, "which", lambda name: None)
    monkeypatch.setattr(
        "subprocess.Popen",
        lambda *a, **k: (_ for _ in ()).throw(AssertionError("no less/no pager")),
    )
    repl._dispatch_with_pager(["findings", "list"])
    assert emitted


def test_pager_interrupt_terminates_less_and_returns_cleanly(monkeypatch):
    _mock_console(monkeypatch)
    monkeypatch.setattr(shutil, "which", lambda name: "/usr/bin/less")
    monkeypatch.setattr(
        shutil, "get_terminal_size",
        lambda fallback=(80, 24): os.terminal_size((100, 5)),
    )

    def many_lines(*, args, prog_name, standalone_mode):
        from core.logger import display
        for index in range(30):
            display(f"line {index}")

    monkeypatch.setattr(cli, "app", many_lines)
    events = []

    class FakeProc:
        def __init__(self):
            self.returncode = None

        def terminate(self):
            events.append("terminate")
            self.returncode = -15

        def wait(self):
            events.append("wait")
            if self.returncode is None:
                self.returncode = 0
            return self.returncode

        def communicate(self, input=None):
            raise KeyboardInterrupt()

    monkeypatch.setattr("subprocess.Popen", lambda *a, **k: FakeProc())
    repl._dispatch_with_pager(["findings", "list"])
    assert "terminate" in events
    assert "wait" in events


def test_pager_restores_console_and_never_leaks_exception_message(monkeypatch):
    _, real = _mock_console(monkeypatch)
    original = logger._console
    monkeypatch.setattr(shutil, "which", lambda name: "/usr/bin/less")
    monkeypatch.setattr(
        shutil, "get_terminal_size",
        lambda fallback=(80, 24): os.terminal_size((100, 50)),
    )
    monkeypatch.setattr(
        "subprocess.Popen",
        lambda *a, **k: (_ for _ in ()).throw(AssertionError("no pager for this")),
    )

    def boom(**kwargs):
        raise ValueError("SENSITIVE")

    monkeypatch.setattr(cli, "app", boom)
    emitted = []
    monkeypatch.setattr(repl, "_emit_captured", lambda console, content: emitted.append(content))
    repl._dispatch_with_pager(["findings", "list"])
    assert emitted
    assert "ValueError" in emitted[0]
    assert "SENSITIVE" not in emitted[0]
    assert logger._console is original


def test_pager_capture_honours_no_color(monkeypatch):
    _mock_console(monkeypatch)
    monkeypatch.setenv("NO_COLOR", "1")
    monkeypatch.setattr(repl.sys.stdout, "isatty", lambda: True)
    monkeypatch.setattr(shutil, "which", lambda name: "/usr/bin/less")
    monkeypatch.setattr(
        shutil, "get_terminal_size",
        lambda fallback=(80, 24): os.terminal_size((100, 50)),
    )
    emitted = []
    monkeypatch.setattr(
        repl, "_emit_captured", lambda console, content: emitted.append(content)
    )

    def styled_app(*, args, prog_name, standalone_mode):
        from core.logger import display
        display("[red]alert[/red]")

    monkeypatch.setattr(cli, "app", styled_app)
    repl._dispatch_with_pager(["findings", "list"])
    assert emitted
    assert "alert" in emitted[0]
    assert "\x1b" not in emitted[0]


# ---------------------------------------------------------------------------
# core.logger.console_scope
# ---------------------------------------------------------------------------

def test_console_scope_restores_on_normal_exception_and_system_exit():
    previous = logger._console
    replacement = Console(file=io.StringIO(), color_system=None)
    with logger.console_scope(replacement):
        assert logger.get_console() is replacement
        with pytest.raises(RuntimeError):
            with logger.console_scope(Console(file=io.StringIO(), color_system=None)):
                raise RuntimeError("x")
        assert logger.get_console() is replacement
    assert logger.get_console() is previous
    with pytest.raises(SystemExit):
        with logger.console_scope(replacement):
            raise SystemExit(2)
    assert logger.get_console() is previous
