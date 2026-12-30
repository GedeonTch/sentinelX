"""netlab_interactive.py — Interactive NetLab shell (REPL).

This module is a thin interactive shell over the existing Typer application in
cli.py. It contains no business logic, no SQLite access and no direct network
operations: accepted commands are delegated to ``cli.app`` with
``prog_name="netlab"`` and ``standalone_mode=True``.

Rules enforced here:
- ZERO print() — all terminal output goes through core.logger.display()
- ZERO eval(), ZERO shell=True, ZERO SQLite
- History is private (~/.netlab/cli_history, mode 0600), filtered before saving
- Pager is only used for whitelisted read-only commands on a real TTY, via
  ``less -R`` with an argv list and LESSSECURE=1 (never Console.pager())
"""

from __future__ import annotations

import os
import re
import readline
import shlex
import sys
from typing import Optional

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

_ANSI_RED = "\001\033[31m\002"
_ANSI_RESET = "\001\033[0m\002"
_PROMPT_NOCOLOR = "sentinelX > "

HISTORY_MAX_ENTRIES = 500

_SECRET_OPTION_PATTERNS = re.compile(
    r"--(?:password|passwd|passphrase|secret|token|api[-_]key|community)\b",
    re.IGNORECASE,
)

# Read-only consultation commands that may benefit from paging.
_PAGER_WHITELIST: frozenset[tuple[str, ...]] = frozenset({
    ("findings", "list"),
    ("findings", "show"),
    ("findings", "explain"),
    ("sentinel", "findings", "list"),
    ("sentinel", "findings", "show"),
    ("sentinel", "notifications", "list"),
    ("sentinel", "whitelist", "list"),
    ("sentinel", "status"),
    ("config", "show"),
})

# Completion table: tuple of typed command tokens -> valid next tokens.
_COMPLETIONS: dict[tuple[str, ...], list[str]] = {}


# ---------------------------------------------------------------------------
# Prompt and colour detection
# ---------------------------------------------------------------------------

def _color_disabled() -> bool:
    """Return True when ANSI styles must not be emitted.

    Honours NO_COLOR (presence, even empty), dumb/empty TERM and non-TTY
    standard output. Shared by the prompt, banner and pager capture.
    """
    return (
        os.environ.get("NO_COLOR") is not None
        or os.environ.get("TERM") in ("dumb", "")
        or not sys.stdout.isatty()
    )


def _prompt() -> str:
    """Return the REPL prompt; the X is red when colours are supported."""
    if _color_disabled():
        return _PROMPT_NOCOLOR
    return f"sentinel{_ANSI_RED}X{_ANSI_RESET} > "


# ---------------------------------------------------------------------------
# Banner
# ---------------------------------------------------------------------------

def _resolve_storage_info() -> tuple[str, str, str]:
    """Return (storage_mode, storage_access, data_directory), read-only.

    No mkdir, no SQLite connection, no chmod and no write is performed.
    """
    try:
        from core.dependencies import check_netlab_dir
        from core.storage_paths import (
            effective_uid,
            inspect_path,
            is_effective_root,
            netlab_home,
        )

        if is_effective_root():
            return (
                "VOLATILE",
                "RESTRICTED",
                "N/A — root (persistent ops refused)",
            )

        home = netlab_home()
        state = inspect_path(home)
        chk = check_netlab_dir()

        if not state.exists:
            return "PERSISTENT", "AVAILABLE", f"{home} (not yet created)"

        uid = effective_uid()
        usable = (
            chk.present
            and state.is_dir
            and not state.is_symlink
            and not state.problems
            and (uid is None or state.uid in (None, uid))
        )
        if usable:
            return "PERSISTENT", "AVAILABLE", str(home)

        if state.problems:
            reason = state.problems[0]
        elif not state.is_dir:
            reason = "not a directory"
        elif uid is not None and state.uid is not None and state.uid != uid:
            reason = f"propriétaire uid={state.uid}, uid effectif {uid}"
        else:
            reason = "storage check failed"
        return (
            "PERSISTENT",
            "UNAVAILABLE",
            f"N/A — storage unavailable ({reason})",
        )
    except Exception as exc:
        return (
            "VOLATILE",
            "UNAVAILABLE",
            f"N/A — resolution error: {type(exc).__name__}",
        )


def _banner_nmap_status(color: bool = True) -> str:
    """Return the Nmap banner value without ever blocking startup."""
    from rich.markup import escape

    from core.dependencies import check_external_tool

    try:
        chk = check_external_tool("nmap")
    except Exception:
        chk = None
    if chk is not None and chk.present and chk.version:
        return f"{escape(str(chk.version))}  ✓"
    if color:
        return "[red]absent — scan indisponible[/red]"
    return "absent — scan indisponible"


def _print_banner() -> None:
    """Display the startup banner using local, read-only environment probes."""
    import platform

    from rich.markup import escape
    from rich.text import Text

    import cli
    from core.logger import display
    from core.storage_paths import effective_uid, is_effective_root

    version = getattr(cli, "VERSION", "0.1.0-dev")
    uid = effective_uid()
    if is_effective_root() or uid == 0:
        privileges = f"root (uid={uid if uid is not None else 0})"
    elif uid is not None:
        privileges = f"standard user (uid={uid})"
    else:
        privileges = "user (uid=N/A)"

    platform_text = (
        f"{platform.system()} {platform.machine()} ({platform.release()})"
    )

    try:
        config = cli._read_config()
    except Exception:
        config = {}
    scope = "NOT SELECTED"
    if isinstance(config, dict):
        scope = config.get("scope") or config.get("lab.scope") or scope

    mode, access, data_dir = _resolve_storage_info()
    plain = _color_disabled()
    nmap_status = _banner_nmap_status(color=not plain)

    if plain:
        lines = [
            f"SentinelX NetLab  v{version}",
            "Audit réseau pédagogique — Linux-first CLI",
            "",
            "  Session type    : INTERACTIVE",
            f"  Platform        : {platform_text}",
            f"  Privileges      : {privileges}",
            f"  Nmap            : {nmap_status}",
            f"  Scope           : {scope}",
            f"  Storage Mode   : {mode}",
            f"  Storage Access : {access}",
            f"  Data Directory : {data_dir}",
            "",
            "  Type 'help' or 'netlab --help' for commands.",
            "  Type 'exit' or Ctrl+D to quit.",
        ]
        # Plain Text has no style spans and bypasses Rich markup/highlighting,
        # guaranteeing zero ANSI sequences when colours are disabled.
        for line in lines:
            display(Text(line))
        return

    display(f"[bold]SentinelX NetLab[/bold]  v{escape(str(version))}")
    display("Audit réseau pédagogique — Linux-first CLI")
    display("")
    display("  Session type    : INTERACTIVE")
    display(f"  Platform        : {escape(platform_text)}")
    display(f"  Privileges      : {escape(privileges)}")
    display(f"  Nmap            : {nmap_status}")
    display(f"  Scope           : {escape(str(scope))}")
    display(f"  Storage Mode   : {mode}")
    display(f"  Storage Access : {access}")
    display(f"  Data Directory : {escape(data_dir)}")
    display("")
    display("  Type 'help' or 'netlab --help' for commands.")
    display("  Type 'exit' or Ctrl+D to quit.")


# ---------------------------------------------------------------------------
# History
# ---------------------------------------------------------------------------

def _setup_history() -> None:
    """Configure readline history with private, non-root, inspected storage."""
    from core.storage_paths import (
        cli_history_path,
        effective_uid,
        inspect_path,
        is_effective_root,
    )

    readline.set_history_length(HISTORY_MAX_ENTRIES)
    readline.set_auto_history(False)

    if is_effective_root():
        return

    try:
        path = cli_history_path()
        state = inspect_path(path)
    except Exception:
        return

    if state.exists:
        if state.is_symlink or not state.is_file:
            return
        if state.uid is not None and state.uid != effective_uid():
            return

    try:
        readline.read_history_file(str(path))
    except (OSError, UnicodeDecodeError):
        pass

    # GNU readline keeps more than history_length in memory; enforce the
    # 500-entry bound here so the private file never grows without limit and
    # arrow-up navigation matches what will be saved.
    current = readline.get_current_history_length()
    if current > HISTORY_MAX_ENTRIES:
        recent = [
            readline.get_history_item(index)
            for index in range(current - HISTORY_MAX_ENTRIES + 1, current + 1)
        ]
        readline.clear_history()
        for entry in recent:
            if entry is not None:
                readline.add_history(entry)


def _add_to_history(line: str) -> None:
    """Add one raw REPL line to readline history after privacy filtering."""
    if not line or not line.strip():
        return
    if line.startswith(" "):
        return
    if _SECRET_OPTION_PATTERNS.search(line):
        return
    readline.add_history(line.strip())


def _save_history() -> None:
    """Atomically save readline history to a private file; never under root."""
    import secrets

    from core.storage_paths import (
        cli_history_path,
        effective_uid,
        ensure_directory,
        inspect_path,
        is_effective_root,
        netlab_home,
        require_writable_target,
    )

    if is_effective_root():
        return

    try:
        path = cli_history_path()
        state = inspect_path(path)
        if state.exists:
            if state.is_symlink or not state.is_file:
                return
            if state.uid is not None and state.uid != effective_uid():
                return
        ensure_directory(netlab_home(), "history parent")
        require_writable_target(path, "historique CLI", create_target=True)
    except Exception:
        return

    entries: list[str] = []
    for index in range(1, readline.get_current_history_length() + 1):
        entry = readline.get_history_item(index)
        entries.append(entry or "")
    entries = entries[-HISTORY_MAX_ENTRIES:]
    payload = (
        "\n".join(entries) + ("\n" if entries else "")
    ).encode("utf-8", errors="surrogateescape")

    flags = os.O_WRONLY | os.O_CREAT | os.O_TRUNC
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    if hasattr(os, "O_EXCL"):
        flags |= os.O_EXCL

    tmp_path = None
    fd = -1
    try:
        for _ in range(5):
            candidate = path.parent / (
                f".{path.name}.{os.getpid()}.{secrets.token_hex(8)}.tmp"
            )
            try:
                fd = os.open(str(candidate), flags, 0o600)
                tmp_path = candidate
                break
            except FileExistsError:
                continue
        if tmp_path is None or fd < 0:
            return

        view = memoryview(payload)
        while view:
            written = os.write(fd, view)
            if written <= 0:
                raise OSError("short write")
            view = view[written:]
        os.fsync(fd)
        os.close(fd)
        fd = -1

        # Re-check the final target before atomic replacement. os.replace()
        # replaces a symlink itself rather than following it.
        final_state = inspect_path(path)
        if final_state.exists:
            if final_state.is_symlink or not final_state.is_file:
                return
            if (
                final_state.uid is not None
                and final_state.uid != effective_uid()
            ):
                return
        os.replace(str(tmp_path), str(path))
        tmp_path = None
    except OSError:
        pass
    finally:
        if fd >= 0:
            try:
                os.close(fd)
            except OSError:
                pass
        if tmp_path is not None:
            try:
                os.unlink(str(tmp_path))
            except OSError:
                pass


# ---------------------------------------------------------------------------
# Completion
# ---------------------------------------------------------------------------

def _build_completions() -> dict[tuple[str, ...], list[str]]:
    """Build the completion table from the real Typer/Click command tree."""
    from typer.main import get_command

    import cli as C

    root = get_command(C.app)
    completions: dict[tuple[str, ...], list[str]] = {}

    def _options(node) -> list[str]:
        options: list[str] = []
        for param in getattr(node, "params", ()) or ():
            opts = getattr(param, "opts", None) or ()
            if not opts:
                continue
            first = str(opts[0])
            if first.startswith("-"):
                options.append(first)
        return options

    def _recurse(node, prefix: tuple[str, ...]) -> None:
        children = getattr(node, "commands", None)
        if children:
            names = list(children.keys())
            completions[prefix] = list(dict.fromkeys(names + _options(node)))
            for name, child in children.items():
                _recurse(child, prefix + (name,))
        else:
            completions[prefix] = list(dict.fromkeys(_options(node)))

    _recurse(root, ())
    root_tokens = completions.setdefault((), [])
    root_tokens.extend(
        token
        for token in ("netlab", "help", "exit", "quit")
        if token not in root_tokens
    )
    return completions


def _completer(text: str, state: int) -> Optional[str]:
    """Readline completer for commands, nested subcommands and options."""
    try:
        line = readline.get_line_buffer()
    except Exception:
        line = text or ""
    try:
        parts = shlex.split(line) if line.strip() else []
    except ValueError:
        parts = line.split()

    had_netlab = bool(parts and parts[0] == "netlab")
    if had_netlab:
        parts = parts[1:]

    if line and not line[-1].isspace():
        prefix = tuple(parts[:-1]) if parts else ()
    else:
        prefix = tuple(parts)

    candidates = list(_COMPLETIONS.get(prefix, ()))
    if had_netlab and not prefix:
        candidates = [c for c in candidates if c != "netlab"]

    matching = [candidate for candidate in candidates if candidate.startswith(text)]

    if not prefix and not had_netlab and "netlab".startswith(text):
        matching = list(dict.fromkeys(["netlab"] + matching))

    return matching[state] if state < len(matching) else None


def _setup_completion() -> None:
    """Install and configure readline completion for the REPL."""
    global _COMPLETIONS
    _COMPLETIONS = _build_completions()
    readline.set_completer(_completer)
    readline.parse_and_bind("tab: complete")
    # Whitespace-only delimiters keep option names ("--target") and
    # hyphenated subcommands intact; default punctuation delimiters would
    # split them into fragments during completion.
    readline.set_completer_delims(" \t\n")


# ---------------------------------------------------------------------------
# Pager and dispatch
# ---------------------------------------------------------------------------

def _normalized_command_path(args: list[str]) -> tuple[str, ...]:
    """Extract the command path from args, stripping the optional netlab prefix."""
    tokens = [arg for arg in args if not arg.startswith("-")]
    if tokens and tokens[0] == "netlab":
        tokens = tokens[1:]
    return tuple(tokens[:3])


def _should_use_pager(args: list[str]) -> bool:
    """Return True when a whitelisted read-only command may be paged."""
    import shutil

    if not (sys.stdin.isatty() and sys.stdout.isatty()):
        return False
    if not shutil.which("less"):
        return False
    path = _normalized_command_path(args)
    for length in (3, 2, 1):
        if path[:length] in _PAGER_WHITELIST:
            return True
    return False


def _emit_captured(real_console, content: str) -> None:
    """Write already-rendered content without re-interpreting Rich markup."""
    if not content:
        return
    real_console.print(
        content, end="", markup=False, highlight=False, soft_wrap=True,
    )


def _dispatch_direct(args: list[str]) -> None:
    """Dispatch args to the Typer app without paging."""
    import cli as C
    from core.logger import display
    from core.process_control import ScanInterrupted

    try:
        C.app(args=args, prog_name="netlab", standalone_mode=True)
    except SystemExit:
        pass
    except ScanInterrupted:
        display("[yellow]Commande interrompue.[/yellow]")
    except KeyboardInterrupt:
        display("[yellow]Commande interrompue.[/yellow]")
    except Exception as exc:
        # Never show str(exc): it may contain paths or sensitive data.
        display(f"[red]Erreur inattendue :[/red] {type(exc).__name__}")


def _dispatch_with_pager(args: list[str]) -> None:
    """Capture Rich output, then page it with less -R when useful."""
    import shutil
    import subprocess
    from io import StringIO

    from rich.console import Console

    import cli as C
    from core.logger import console_scope, display, get_console
    from core.process_control import ScanInterrupted

    real_console = get_console()
    terminal = shutil.get_terminal_size(fallback=(80, 24))
    terminal_height = terminal.lines
    terminal_width = getattr(real_console, "width", None) or 80
    color_system = (
        None
        if getattr(real_console, "no_color", False) or _color_disabled()
        else real_console.color_system
    )

    plain = _color_disabled()
    buf = StringIO()
    capture = Console(
        file=buf,
        force_terminal=not plain,
        width=terminal_width,
        color_system=color_system,
    )

    try:
        with console_scope(capture):
            try:
                C.app(args=args, prog_name="netlab", standalone_mode=True)
            except SystemExit:
                pass
            except ScanInterrupted:
                display("[yellow]Commande interrompue.[/yellow]")
            except KeyboardInterrupt:
                display("[yellow]Commande interrompue.[/yellow]")
            except Exception as exc:
                display(f"[red]Erreur inattendue :[/red] {type(exc).__name__}")
    except Exception:
        _dispatch_direct(args)
        return

    content = buf.getvalue()
    lines = content.splitlines()
    if len(lines) <= terminal_height:
        _emit_captured(real_console, content)
        return

    less = shutil.which("less")
    if not less:
        _emit_captured(real_console, content)
        return

    env = dict(os.environ)
    env["LESSSECURE"] = "1"
    proc = None
    try:
        proc = subprocess.Popen([less, "-R"], stdin=subprocess.PIPE, env=env)
        try:
            proc.communicate(input=content.encode("utf-8", errors="replace"))
        except BrokenPipeError:
            pass
        except KeyboardInterrupt:
            if proc.returncode is None:
                proc.terminate()
            try:
                proc.wait()
            except Exception:
                pass
        finally:
            if proc.returncode is None:
                try:
                    proc.wait()
                except Exception:
                    pass
    except OSError:
        _emit_captured(real_console, content)


def _dispatch(args: list[str]) -> None:
    """Dispatch args to the CLI, with optional pager for read-only commands."""
    from core.logger import display
    from core.terminal_state import terminal_state_guard

    try:
        with terminal_state_guard():
            if _should_use_pager(args):
                _dispatch_with_pager(args)
            else:
                _dispatch_direct(args)
    except Exception as exc:
        # Never expose str(exc) — only the exception type name.
        display(f"[red]Erreur inattendue :[/red] {type(exc).__name__}")


# ---------------------------------------------------------------------------
# Parsing and REPL loop
# ---------------------------------------------------------------------------

def _parse_input(line: str) -> tuple[Optional[str], list[str]]:
    """Parse one REPL line; accepts both 'netlab <cmd>' and bare commands."""
    from core.logger import display

    try:
        parts = shlex.split(line)
    except ValueError:
        display("[red]Syntaxe invalide.[/red]")
        return None, []

    if not parts:
        return None, []

    if parts[0] == "netlab":
        parts = parts[1:]

    if not parts:
        return None, []

    return parts[0], parts


def _handle_help(args: list[str]) -> None:
    """Delegate REPL help to the Typer application."""
    if len(args) > 1:
        cmd_args = list(args[1:]) + ["--help"]
    else:
        cmd_args = ["--help"]
    _dispatch(cmd_args)


def run_interactive() -> None:
    """Run the SentinelX NetLab REPL until exit/quit or EOF."""
    from core.logger import display

    _setup_history()
    _setup_completion()
    _print_banner()

    try:
        while True:
            try:
                raw_line = input(_prompt())
            except EOFError:
                break
            except KeyboardInterrupt:
                display("")
                continue

            _add_to_history(raw_line)
            line = raw_line.strip()
            if not line:
                continue

            cmd, args = _parse_input(line)
            if cmd is None:
                continue
            if cmd in ("exit", "quit"):
                break
            if cmd == "help":
                _handle_help(args)
                continue

            _dispatch(args)
    finally:
        _save_history()
