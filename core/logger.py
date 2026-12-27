"""
core/logger.py — Rich console accessor for SentinelX NetLab V1

Display goes through Rich. Modules must not call print().

This file does not contain business logic. It only exposes a Console
for CLI and future modules to write to the terminal.
"""

import contextlib
from typing import Generator

from rich.console import Console

_console = Console()


@contextlib.contextmanager
def console_scope(new_console: "Console") -> "Generator[Console, None, None]":
    """Temporarily replace the module-level console for the duration of the block.

    Restores the original console in ``finally``, even on exception or SystemExit.
    Callers must never store a reference to ``_console`` across this boundary.

    Args:
        new_console: Console instance to use inside the block.

    Yields:
        new_console
    """
    global _console
    previous = _console
    _console = new_console
    try:
        yield new_console
    finally:
        _console = previous


def get_console() -> Console:
    """Return the shared Rich Console used for all terminal output.

    Returns:
        Console: Process-wide Rich console instance.
    """
    return _console


def display(message: object) -> None:
    """Write a message or Rich renderable to the terminal.

    Args:
        message: Text or Rich renderable (e.g. a Table).
    """
    _console.print(message)
