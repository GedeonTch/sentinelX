"""C09 — Isolation obligatoire : HOME temporaire, umask 022, venv, pytest cible.

`N/A` est interdit (IC-T1). Ce controle mesure l'environnement du run et rend
`FAIL` ou `BLOCKED` si l'isolation n'est pas etablie. Il ne peut jamais rendre
`N/A`.

Provenance de la preuve : la seule preuve admissible est le temoin ecrit par
le plug-in `sxag.harness.c09_probe` DANS le processus pytest lance par le
runner, authentifie par un HMAC-SHA256 derive d'un nonce genere par le
launcher et jamais persiste. Sans contexte de lancement (`launch`), aucun
dict transmis par l'appelant ne peut produire `PASS` : les donnees de test
simulees ne sont jamais confondues avec une preuve reelle.

Classification :
- `BLOCKED` : element requis manquant, preuve absente, mal formee, non
  authentifiee, issue d'un autre lancement, ou venv du runner inactif ;
- `FAIL` : preuve complete et liee a ce lancement mais un fait observe
  viole l'isolation (commande, liste de tests, HOME, umask, venv enfant,
  code retour, resultats des tests).

Aucune dependance hors bibliotheque standard. Python 3.11+.
"""

from __future__ import annotations

import os
import pwd
import sys
import tempfile
from pathlib import Path
from typing import Any

from ..c09_probe import PAYLOAD_MEMBERS, PAYLOAD_VERSION, PROOF_MAGIC, compute_mac
from ..result import control_row

ID = "C09"
FIXTURE = "controls/c09_isolation.json"
EXPECTED_UMASK = 0o022
PYTEST_PLUGIN = "sxag.harness.c09_probe"
PYTEST_FIXED_ARGS = ("-p", "no:cacheprovider", "-p", PYTEST_PLUGIN, "-q")

# Liste normative des tests cibles du Lot 4A. Le runner l'importe d'ici :
# source unique pour la commande exacte et sa verification.
TARGETED_TESTS = (
    "tests/test_sxag_harness_controls.py",
    "tests/test_sxag_harness_c09.py",
    "tests/test_sxag_harness_refusals.py",
    "tests/test_sxag_harness_runresult.py",
    "tests/test_sxag_registry_catalog.py",
    "tests/test_sxag_registry_governance.py",
)


def pytest_command(executable: str = sys.executable) -> list:
    """Commande pytest exacte lancee par le runner (source unique)."""
    return [executable, "-m", "pytest", *PYTEST_FIXED_ARGS, *TARGETED_TESTS]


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


def _resolved(value: str | None) -> Path | None:
    if not isinstance(value, str) or not value:
        return None
    try:
        return Path(value).resolve()
    except (OSError, RuntimeError, ValueError):
        return None


def _confined_under_temp(path: Path | None) -> bool:
    if path is None:
        return False
    try:
        temp_root = Path(tempfile.gettempdir()).resolve()
    except (OSError, RuntimeError, ValueError):
        return False
    return path != temp_root and temp_root in path.parents


def _text(value: object) -> bool:
    return isinstance(value, str)


def _int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _payload_shape_ok(payload: object) -> bool:
    if not isinstance(payload, dict) or set(payload) != set(PAYLOAD_MEMBERS):
        return False
    if payload["magic"] != PROOF_MAGIC or payload["version"] != PAYLOAD_VERSION:
        return False
    strings = ("run_id", "home", "executable", "prefix", "base_prefix", "cwd")
    if not all(_text(payload[name]) for name in strings):
        return False
    ints = (
        "harness_pid",
        "pytest_pid",
        "pytest_ppid",
        "pytest_uid",
        "umask",
        "pytest_exit_code",
    )
    if not all(_int(payload[name]) for name in ints):
        return False
    if not isinstance(payload["collected"], list) or not all(
        _text(nodeid) for nodeid in payload["collected"]
    ):
        return False
    if not isinstance(payload["pytest_args"], list) or not all(
        _text(arg) for arg in payload["pytest_args"]
    ):
        return False
    outcome = payload["outcome"]
    if not isinstance(outcome, dict) or set(outcome) != {"passed", "failed", "skipped", "errors"}:
        return False
    return all(_int(outcome[name]) for name in outcome)


def _collected_files(payload: dict) -> set:
    files = set()
    for nodeid in payload["collected"]:
        files.add(nodeid.split("::", 1)[0])
    return files


def evaluate(
    home: str | None = None,
    *,
    pytest_result: dict[str, Any] | None = None,
    venv_active: bool | None = None,
    launch: dict[str, Any] | None = None,
) -> dict[str, bool]:
    """Verifie l'isolation du run et la preuve produite par le processus enfant.

    `pytest_result` est le retour du launcher (`runner.launch_targeted_pytest`)
    : commande exacte, code retour, sortie, enveloppe de preuve. `launch` est
    le contexte de lancement garde en memoire par le runner (nonce, pids,
    HOME, prefixe) ; il n'est jamais persiste et ne peut pas etre reconstruit
    a partir de `pytest_result`.
    """
    home_value = home if home is not None else os.environ.get("HOME", "")
    resolved_home = _resolved(home_value)
    resolved_launch_home = _resolved(launch.get("home")) if launch else None

    envelope = pytest_result.get("proof") if isinstance(pytest_result, dict) else None
    payload = envelope.get("payload") if isinstance(envelope, dict) else None
    mac = envelope.get("mac") if isinstance(envelope, dict) else None
    shape_ok = _payload_shape_ok(payload)
    mac_ok = bool(
        shape_ok
        and launch
        and isinstance(mac, str)
        and hmac_digest_equal(payload, mac, launch["nonce"])
    )

    command = pytest_result.get("command") if isinstance(pytest_result, dict) else None
    returncode = pytest_result.get("returncode") if isinstance(pytest_result, dict) else None
    child_pid = pytest_result.get("child_pid") if isinstance(pytest_result, dict) else None
    expected_command = pytest_command(sys.executable)

    bound = bool(
        mac_ok
        and launch
        and payload["run_id"] == launch["run_id"]
        and payload["pytest_pid"] == child_pid
        and payload["pytest_pid"] != launch["launcher_pid"]
        and payload["pytest_ppid"] == launch["launcher_pid"]
        and payload["pytest_uid"] == os.getuid()
        and payload["pytest_exit_code"] == returncode
        and _resolved(payload["cwd"]) == _resolved(launch["cwd"])
    )

    command_exact = bool(
        bound
        and isinstance(command, list)
        and tuple(command) == tuple(expected_command)
        and payload["pytest_args"] == command[3:]
        and payload["executable"] == launch["executable"] == sys.executable
    )

    collected_files = _collected_files(payload) if bound else set()
    tests_exact = bool(
        bound
        and collected_files == set(TARGETED_TESTS)
        and len(payload["collected"]) >= len(TARGETED_TESTS)
        and payload["pytest_args"][len(PYTEST_FIXED_ARGS):] == list(TARGETED_TESTS)
    )

    proof_home = _resolved(payload["home"]) if bound else None
    pytest_home_is_temp = bool(
        bound
        and payload["home"] == launch["home"]
        and proof_home is not None
        and _confined_under_temp(proof_home)
        and resolved_launch_home is not None
        and proof_home == resolved_launch_home
        and (resolved_home is None or proof_home == resolved_home)
    )
    pytest_umask_ok = bool(bound and payload["umask"] == EXPECTED_UMASK)
    pytest_venv_ok = bool(
        bound
        and payload["prefix"] != payload["base_prefix"]
        and payload["prefix"] == launch["prefix"]
    )
    outcome = payload["outcome"] if bound else {}
    executed = bool(command_exact and tests_exact)
    passed = bool(
        executed
        and returncode == 0
        and payload["pytest_exit_code"] == 0
        and outcome.get("passed", 0) > 0
        and outcome.get("failed", 0) == 0
        and outcome.get("errors", 0) == 0
    )

    checks = {
        "home_defined": bool(home_value) and home_value != ".",
        "home_is_temp": _confined_under_temp(resolved_home),
        "home_distinct": home_value not in (operator_home(), "/root"),
        "umask_022": _current_umask() == EXPECTED_UMASK,
        "virtualenv_active": (sys.prefix != sys.base_prefix) if venv_active is None else venv_active,
        "evidence_complete": mac_ok,
        "evidence_bound": bound,
        "pytest_command_exact": command_exact,
        "pytest_tests_exact": tests_exact,
        "pytest_home_is_temp": pytest_home_is_temp,
        "pytest_umask_022": pytest_umask_ok,
        "pytest_virtualenv_active": pytest_venv_ok,
        "targeted_pytest_executed": executed,
        "targeted_pytest_passed": passed,
    }
    return checks


def hmac_digest_equal(payload: dict, mac: str, nonce: object) -> bool:
    """Recompute l'HMAC de la preuve avec le nonce du lancement."""
    if not isinstance(nonce, str) or not nonce:
        return False
    try:
        expected = compute_mac(payload, nonce)
    except (KeyError, TypeError, ValueError):
        return False
    return hmac_compare(expected, mac)


def hmac_compare(expected: str, observed: object) -> bool:
    import hmac as hmac_module

    return isinstance(observed, str) and hmac_module.compare_digest(expected, observed)


def run(
    evidence_prefix: str = "lot-4a",
    *,
    home: str | None = None,
    pytest_result: dict[str, Any] | None = None,
    venv_active: bool | None = None,
    launch: dict[str, Any] | None = None,
) -> tuple[dict, list]:
    checks = evaluate(
        home,
        pytest_result=pytest_result,
        venv_active=venv_active,
        launch=launch,
    )
    log = ["C09 %s=%s" % (name, value) for name, value in sorted(checks.items())]
    if isinstance(pytest_result, dict):
        command = pytest_result.get("command")
        log.append("C09 pytest_command=%s" % " ".join(command) if isinstance(command, list) else command)
        log.append("C09 pytest_returncode=%s" % pytest_result.get("returncode"))
        if launch:
            log.append("C09 evidence_origin=runner_launch run_id=%s" % launch["run_id"])
        else:
            log.append("C09 evidence_origin=unbound (aucun lancement verifiable)")
        output = pytest_result.get("output", "")
        if isinstance(output, str):
            log.append("C09 pytest_output_begin")
            log.extend("C09 pytest_output=%s" % line for line in output.splitlines())
            log.append("C09 pytest_output_end")
    if all(checks.values()):
        result = "PASS"
    elif (
        not checks["virtualenv_active"]
        or not checks["evidence_complete"]
        or not checks["evidence_bound"]
    ):
        result = "BLOCKED"
    else:
        result = "FAIL"
    log.append("C09 control_result=%s (N/A interdit)" % result)
    row = control_row(ID, result, evidence_prefix + "/C09")
    return row, log
