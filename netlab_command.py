"""netlab_command.py — Entry point for the sentinelx-netlab command.

No business logic lives here: the module only connects the installed console
script to the existing Typer application in cli.py.
"""

from __future__ import annotations


def main() -> None:
    """Launch the NetLab Typer CLI."""
    from cli import app

    app()


if __name__ == "__main__":
    main()
