"""netlab_command.py — Entry point for the sentinelx-netlab command.

Routing only (no business logic and no blocking environment check):
- no arguments on a complete TTY -> interactive NetLab REPL;
- any argument -> direct Typer CLI;
- no arguments without a complete TTY -> direct Typer CLI (help, exit 2).
"""

from __future__ import annotations

import sys


def _is_interactive_terminal() -> bool:
    """Return True only when both stdin and stdout are real TTYs."""
    return sys.stdin.isatty() and sys.stdout.isatty()


def main() -> None:
    """Launch the interactive REPL or the direct Typer CLI."""
    from core.terminal_state import terminal_state_guard

    with terminal_state_guard():
        if len(sys.argv) <= 1 and _is_interactive_terminal():
            from netlab_interactive import run_interactive

            run_interactive()
            return

        from cli import app

        app()


if __name__ == "__main__":
    main()
