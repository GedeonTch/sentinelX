"""Test de régression : l'interruption d'un scan doit tuer aussi les
processus enfants (petits-enfants du processus Python).

Lorsque Sentinel Monitor lance nmap via sudo, sudo est le processus direct
et nmap son enfant. Sans cette correction, tuer sudo laissait nmap orphelin
et encore en cours d'exécution.
"""
import subprocess
import time

import pytest

from core.process_control import ScanInterrupted, run_process


def test_interrupt_kills_process_group(tmp_path):
    """Quand on interrompt un scan, tous les processus du groupe sont arrêtés.

    Un script shell lance ``sleep 30`` comme enfant. L'interruption après 1
    seconde doit tuer à la fois le shell et son enfant sleep.
    """
    script = tmp_path / "parent.sh"
    script.write_text("#!/bin/sh\nsleep 30 &\nwait\n", encoding="utf-8")
    script.chmod(0o755)

    start = time.monotonic()
    interrupted = False
    try:
        run_process(
            [str(script)],
            timeout=60,
            should_stop=lambda: time.monotonic() - start > 1,
        )
    except ScanInterrupted:
        interrupted = True

    assert interrupted, "ScanInterrupted devrait être levé"

    # Laisser le temps au nettoyage de s'effectuer
    time.sleep(1)

    # Aucun processus sleep ne doit rester
    result = subprocess.run(
        ["pgrep", "-f", "sleep 30"], capture_output=True, text=True
    )
    assert result.returncode != 0, (
        f"Des processus enfant restent actifs après interruption: {result.stdout}"
    )
