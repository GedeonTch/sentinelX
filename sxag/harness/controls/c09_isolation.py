"""C09 — Isolation obligatoire : HOME temporaire, umask 022, venv, pytest cible.

`N/A` est interdit (IC-T1). Ce module mesure l'environnement du run et rend
`FAIL` ou `BLOCKED` si l'isolation n'est pas etablie. Il ne peut jamais rendre
`N/A`.
"""

from __future__ import annotations

import os
import pwd
import sys
import tempfile
from pathlib import Path
from typing import Any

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


def evaluate(
    home: str | None = None,
    *,
    pytest_result: dict[str, Any] | None = None,
    venv_active: bool | None = None,
) -> dict[str, bool]:
    home_path = Path(home if home is not None else os.environ.get("HOME", ""))
    try:
        resolved_home = home_path.resolve()
        resolved_temp = Path(tempfile.gettempdir()).resolve()
    except (OSError, RuntimeError, ValueError):
        resolved_home = Path()
        resolved_temp = Path("/")
    pytest_executed = (
        isinstance(pytest_result, dict)
        and isinstance(pytest_result.get("command"), str)
        and bool(pytest_result["command"].strip())
        and isinstance(pytest_result.get("returncode"), int)
        and not isinstance(pytest_result.get("returncode"), bool)
    )
    pytest_home_value = pytest_result.get("home") if pytest_executed else None
    pytest_home = Path(pytest_home_value) if isinstance(pytest_home_value, str) else Path()
    try:
        resolved_pytest_home = pytest_home.resolve()
    except (OSError, RuntimeError, ValueError):
        resolved_pytest_home = Path()
    checks = {
        "home_defined": bool(str(home_path)) and str(home_path) not in ("", "."),
        "home_is_temp": resolved_home != resolved_temp and resolved_temp in resolved_home.parents,
        "home_distinct": str(home_path) not in (operator_home(), "/root"),
        "umask_022": _current_umask() == EXPECTED_UMASK,
        "virtualenv_active": (sys.prefix != sys.base_prefix) if venv_active is None else venv_active,
        "targeted_pytest_executed": pytest_executed,
        "targeted_pytest_passed": pytest_executed and pytest_result["returncode"] == 0,
        "pytest_home_is_temp": (
            pytest_executed
            and resolved_pytest_home != resolved_temp
            and resolved_temp in resolved_pytest_home.parents
            and resolved_pytest_home == resolved_home
        ),
        "pytest_umask_022": pytest_executed and pytest_result.get("umask") == EXPECTED_UMASK,
        "pytest_virtualenv_active": (
            pytest_executed and pytest_result.get("virtualenv_active") is True
        ),
    }
    return checks


def run(
    evidence_prefix: str = "lot-4a",
    *,
    pytest_result: dict[str, Any] | None = None,
    venv_active: bool | None = None,
) -> tuple[dict, list]:
    checks = evaluate(pytest_result=pytest_result, venv_active=venv_active)
    log = ["C09 %s=%s" % (name, value) for name, value in sorted(checks.items())]
    if pytest_result is not None:
        log.append("C09 pytest_command=%s" % pytest_result["command"])
        log.append("C09 pytest_returncode=%s" % pytest_result["returncode"])
        log.append("C09 pytest_output_begin")
        output = pytest_result.get("output", "")
        if isinstance(output, str):
            log.extend("C09 pytest_output=%s" % line for line in output.splitlines())
        log.append("C09 pytest_output_end")
    if all(checks.values()):
        result = "PASS"
    elif not checks["virtualenv_active"] or not checks["targeted_pytest_executed"]:
        result = "BLOCKED"
    else:
        result = "FAIL"
    log.append("C09 control_result=%s (N/A interdit)" % result)
    row = control_row(ID, result, evidence_prefix + "/C09")
    return row, log
