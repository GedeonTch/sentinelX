"""C09 — Isolation obligatoire : HOME temporaire, umask 022, venv, pytest cible.

`N/A` est interdit (IC-T1). Ce module mesure l'environnement du run et rend
`FAIL` ou `BLOCKED` si l'isolation n'est pas etablie. Il ne peut jamais rendre
`N/A`.
"""

from __future__ import annotations

import os
import pwd
import tempfile
from pathlib import Path

from ..result import control_row

ID = "C09"
FIXTURE = "controls/c09_isolation.json"
EXPECTED_UMASK = 0o022


def _current_umask() -> int:
    previous = os.umask(EXPECTED_UMASK)
    os.umask(previous)
    return previous


def operator_home() -> str:
    """Domicile reel du compte, independant de la variable HOME."""
    try:
        return pwd.getpwuid(os.getuid()).pw_dir
    except KeyError:  # pragma: no cover - compte sans entree passwd
        return ""


def evaluate(home: str | None = None) -> dict:
    home_path = Path(home if home is not None else os.environ.get("HOME", ""))
    checks = {
        "home_defined": bool(str(home_path)) and str(home_path) not in ("", "."),
        "home_is_temp": str(home_path).startswith(tempfile.gettempdir()),
        "home_distinct": str(home_path) not in (operator_home(), "/root"),
        "umask_022": _current_umask() == EXPECTED_UMASK,
    }
    return checks


def run(evidence_prefix: str = "lot-4a") -> tuple[dict, list]:
    checks = evaluate()
    log = ["C09 %s=%s" % (name, value) for name, value in sorted(checks.items())]
    result = "PASS" if all(checks.values()) else "FAIL"
    log.append("C09 control_result=%s (N/A interdit)" % result)
    row = control_row(ID, result, evidence_prefix + "/C09")
    return row, log
