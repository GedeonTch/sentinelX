"""C09 — preuve d'isolation observee depuis le processus pytest enfant.

Ce module est charge comme plug-in pytest par le runner (`-p`) dans le
processus pytest lui-meme. Il produit la preuve que `c09_isolation.evaluate()`
verifie ensuite. Ce n'est pas un controle.

Provenance : le runner genere un nonce aleatoire et le transmet a l'enfant.
La preuve est authentifiee par un HMAC-SHA256 derive de ce nonce. Une preuve
issue d'un autre lancement, rejouee ou fabriquee sans le nonce ne porte pas
le bon HMAC.

Aucune dependance hors bibliotheque standard. Python 3.11+.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import sys

PROOF_MAGIC = "sxag-c09-proof-v1"
NONCE_ENV = "SXAG_C09_NONCE"
RUN_ID_ENV = "SXAG_C09_RUN_ID"
HARNESS_PID_ENV = "SXAG_HARNESS_PID"
PROOF_ENV = "SXAG_C09_PROOF"
PAYLOAD_VERSION = 1
PAYLOAD_MEMBERS = (
    "magic",
    "version",
    "run_id",
    "harness_pid",
    "pytest_pid",
    "pytest_ppid",
    "pytest_uid",
    "home",
    "umask",
    "executable",
    "prefix",
    "base_prefix",
    "cwd",
    "collected",
    "outcome",
    "pytest_exit_code",
    "pytest_args",
)

# Etat de la session : rapport de phase `call` par item, phases en erreur,
# items sautes. Un item sans rapport `call` et sans saut n'a pas ete execute.
_CALLS: dict[str, str] = {}
_ERROR_PHASES: dict[str, str] = {}
_SKIPPED: set[str] = set()


def _json_bytes(value: object) -> bytes:
    return json.dumps(
        value, sort_keys=True, ensure_ascii=True, separators=(",", ":")
    ).encode("utf-8")


def derive_key(nonce: str) -> bytes:
    """Cle HMAC derivee du nonce du lancement."""
    return hashlib.sha256((PROOF_MAGIC + ":" + nonce).encode("utf-8")).digest()


def compute_mac(payload: dict, nonce: str) -> str:
    """HMAC-SHA256 de la preuve ; la cle derive du nonce connu du seul runner."""
    members = {name: payload[name] for name in PAYLOAD_MEMBERS}
    return hmac.new(derive_key(nonce), _json_bytes(members), hashlib.sha256).hexdigest()


def _umask() -> int:
    previous = os.umask(0o022)
    os.umask(previous)
    return previous


def pytest_runtest_logreport(report) -> None:  # pragma: no cover - appele par pytest
    """Hook passif : memorise l'issue de chaque item."""
    if report.when == "call":
        _CALLS[report.nodeid] = report.outcome
    elif report.failed:
        _ERROR_PHASES[report.nodeid] = report.when
    elif report.outcome == "skipped":
        _SKIPPED.add(report.nodeid)


def _count_outcomes(items: list) -> dict:
    counts = {"passed": 0, "failed": 0, "skipped": 0, "errors": 0}
    for item in items:
        nodeid = item.nodeid
        if nodeid in _ERROR_PHASES:
            counts["errors"] += 1
            continue
        result = _CALLS.get(nodeid)
        if result == "passed":
            counts["passed"] += 1
        elif result == "failed":
            counts["failed"] += 1
        elif result == "skipped" or nodeid in _SKIPPED:
            counts["skipped"] += 1
        else:
            counts["errors"] += 1
    return counts


def _write_proof(path: str, payload: dict, nonce: str) -> None:
    envelope = {"payload": payload, "mac": compute_mac(payload, nonce)}
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as handle:
        json.dump(envelope, handle, indent=2, sort_keys=True)
        handle.write("\n")
    os.replace(tmp, path)


def pytest_sessionfinish(session, exitstatus) -> None:  # pragma: no cover - pytest
    """Hook pytest : ecrit la preuve a la fin de la session."""
    path = os.environ.get(PROOF_ENV)
    nonce = os.environ.get(NONCE_ENV)
    if not path or not nonce:
        return
    collected = [item.nodeid for item in session.items]
    payload = {
        "magic": PROOF_MAGIC,
        "version": PAYLOAD_VERSION,
        "run_id": os.environ.get(RUN_ID_ENV, ""),
        "harness_pid": int(os.environ.get(HARNESS_PID_ENV, "0") or 0),
        "pytest_pid": os.getpid(),
        "pytest_ppid": os.getppid(),
        "pytest_uid": os.getuid(),
        "home": os.environ.get("HOME", ""),
        "umask": _umask(),
        "executable": sys.executable,
        "prefix": sys.prefix,
        "base_prefix": sys.base_prefix,
        "cwd": os.getcwd(),
        "collected": sorted(collected),
        "outcome": _count_outcomes(session.items),
        "pytest_exit_code": int(exitstatus),
        "pytest_args": list(sys.argv[1:]),
    }
    _write_proof(path, payload, nonce)
