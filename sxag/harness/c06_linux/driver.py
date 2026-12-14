#!/usr/bin/env python3
"""sxag/harness/c06_linux/driver.py — Lot 4B : scénario C06 sous le compte du run.

Exécuté par le lanceur installé (`/usr/local/sbin/sxag-c06-run`) dans le scope
systemd dédié, sous l'UID du compte éphémère `c06-<uuid>`. Autonome :
bibliothèque standard + code SentinelX étapé par le lanceur (répertoire passé
dans `SXAG_C06_CODE`). Ce script ne juge pas : il observe la vraie pipeline
SentinelX, collecte les faits et écrit une enveloppe signée (HMAC dérivé du
nonce éphémère du lancement). Le verdict est rendu côté root par `verify.py`.

Méthode (plan C.2.2, étapes 10 à 12) :

1. `HOME` dédié du compte, `umask` 077 (base `0600`, répertoires `0700`) ;
2. `E_before` : requête exacte sur la base Sentinel temporaire du run ;
3. scénarios A, B et C via les APIs réelles (`process_changes`,
   `sentinel_save_event`, `save_finding`, `sentinel_link_finding`) ;
4. `E_after` : même requête, même base ; `E_new = E_after − E_before`
   (delta d'identifiants, jamais d'horodatage) ;
5. Findings relus par la porte certifiée réelle `sentinel_read_findings` ;
6. base réellement ouverte vérifiée par `PRAGMA database_list`, `realpath` et
   `stat` (fichier, parents, WAL/SHM) ;
7. descendants `setsid` + double `fork` rattachés au groupe par le noyau ;
8. enveloppe `{payload, mac}` écrite dans le répertoire d'échange du run.

Le cas C reproduit l'état documenté « liaison non fatale absente » : l'événement
et le Finding sont persistés par les APIs réelles, `sentinel_link_finding()`
n'est pas appelé. C'est la logique de classement (côté root) qui détecte
l'incohérence ; le driver ne répare rien (C06 observe).

Aucun réseau, aucun `run_id` SentinelX, aucune table ni migration.
Python 3.11+.
"""

from __future__ import annotations

import datetime as dt
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import time
import traceback
import uuid
from pathlib import Path

# Constantes de protocole — dupliquées volontairement de
# sxag/harness/c06_linux/constants.py (le driver est autonome) ; la dérive est
# détectée par tests/test_sxag_c06_linux.py.
DRIVER_MAGIC = "sxag-c06-driver-proof-v1"
DRIVER_VERSION = 1
ACCOUNT_PREFIX = "c06-"

EVENT_QUERY = "SELECT id, timestamp, type, asset_id, details, resolved FROM events ORDER BY id"

IP_A_HOST = "192.0.2.10"
IP_A_PORT = "192.0.2.11"
IP_A_MAC = "192.0.2.12"
IP_B_OBSERVATION = "192.0.2.13"
IP_B_SILENT = "192.0.2.10"
IP_B_WHITELISTED = "192.0.2.14"
IP_CASE_C = "192.0.2.15"
WHITELISTED_HOST = IP_B_WHITELISTED

DESCENDANT_SCRIPT = """
import json, os, sys
index = int(sys.argv[1])
out = sys.argv[2]
os.setsid()
pid = os.fork()
if pid > 0:
    os._exit(0)
pid2 = os.fork()
if pid2 > 0:
    os._exit(0)
with open("/proc/self/cgroup", "r", encoding="utf-8") as handle:
    cgroup = handle.read().strip()
data = {
    "index": index,
    "pid": os.getpid(),
    "ppid": os.getppid(),
    "uid": os.getuid(),
    "gid": os.getgid(),
    "sid": os.getsid(0),
    "cgroup": cgroup,
}
tmp = out + ".tmp"
with open(tmp, "w", encoding="utf-8") as handle:
    json.dump(data, handle)
os.replace(tmp, out)
os._exit(0)
"""


def _utcnow() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="microseconds")


def _log(message: str) -> None:
    print("[driver %s] %s" % (_utcnow(), message), flush=True)


def _read_cgroup() -> str:
    with open("/proc/self/cgroup", "r", encoding="utf-8") as handle:
        return handle.read().strip()


def _read_cap_eff() -> str:
    with open("/proc/self/status", "r", encoding="utf-8") as handle:
        for line in handle:
            if line.startswith("CapEff:"):
                return line.split(":", 1)[1].strip()
    return ""


def _stat(path: Path) -> dict:
    info = path.stat()
    return {"path": str(path), "uid": info.st_uid, "gid": info.st_gid, "mode": oct(info.st_mode & 0o777)}


def _sqlite_file_audit(connection: sqlite3.Connection, expected: Path) -> dict:
    """Vérifie le chemin réellement ouvert : PRAGMA database_list, realpath, stat."""
    rows = connection.execute("PRAGMA database_list").fetchall()
    main = [row for row in rows if row[1] == "main"]
    if len(main) != 1:
        raise RuntimeError("PRAGMA database_list : entrée main absente ou multiple")
    opened = Path(main[0][2])
    result = {
        "expected_path": str(expected),
        "pragma_path": str(opened),
        "realpath": os.path.realpath(str(opened)),
        "paths_match": str(opened) == str(expected) and os.path.realpath(str(opened)) == str(expected),
        "stat": _stat(expected),
        "under_home": None,  # renseigné par l'appelant (HOME connu)
        "wal_shm": [],
    }
    for suffix in ("-wal", "-shm"):
        sibling = expected.with_name(expected.name + suffix)
        if sibling.exists():
            result["wal_shm"].append(_stat(sibling))
    return result


def main() -> int:
    started_at = _utcnow()
    run_id = os.environ.get("SXAG_C06_RUN_ID", "")
    nonce = os.environ.get("SXAG_C06_NONCE", "")
    scratch = os.environ.get("SXAG_C06_SCRATCH", "")
    code_root = os.environ.get("SXAG_C06_CODE", "")
    expected_uid = os.environ.get("SXAG_C06_UID", "")
    home = os.environ.get("HOME", "")
    home_base = os.environ.get("SXAG_C06_HOME_BASE", "/home")
    if not (run_id and nonce and scratch and code_root and expected_uid and home):
        print("BLOCKED: environnement du driver incomplet", file=sys.stderr)
        return 3
    try:
        if str(uuid.UUID(run_id)) != run_id:
            raise ValueError
    except ValueError:
        print("BLOCKED: run_id non canonique: %r" % (run_id,), file=sys.stderr)
        return 3

    run_hex = run_id.replace("-", "")
    account = ACCOUNT_PREFIX + run_hex[:12]
    expected_home = home_base.rstrip("/") + "/" + account
    network_id = "c06net" + run_hex[:8]
    session_id = "c06sess" + run_hex[:8]

    payload = {
        "magic": DRIVER_MAGIC,
        "version": DRIVER_VERSION,
        "run_id": run_id,
        "uid": os.getuid(),
        "gid": os.getgid(),
        "pid": os.getpid(),
        "ppid": os.getppid(),
        "cgroup": _read_cgroup(),
        "cap_eff": _read_cap_eff(),
        "home": home,
        "code_root": code_root,
        "umask": None,
        "started_at": started_at,
        "finished_at": None,
        "exit_code": None,
        "env_checks": {},
        "db_verification": [],
        "queries": {"exact": EVENT_QUERY},
        "e_before": [],
        "e_after": [],
        "e_new_ids": [],
        "e_new_rows": [],
        "expected_event_count": 7,
        "scenario_claims": {},
        "findings": [],
        "descendants": [],
        "self_observations": {},
        "error": "",
    }

    exit_code = 1
    try:
        # umask 077 imposé pour toute la durée du run : bases 0600, répertoires
        # créés 0700 par défaut.
        os.umask(0o077)
        payload["umask"] = "0o077"

        # --- contrôle d'environnement (fail-closed) -------------------------
        sudo_vars = [name for name in ("SUDO_USER", "SUDO_UID", "SUDO_GID") if name in os.environ]
        env_checks = {
            "sudo_vars_absent": not sudo_vars,
            "sudo_vars_present": sudo_vars,
            "home_base": home_base,
            "home_matches": home == expected_home,
            "home_realpath": os.path.realpath(home) == home,
            "uid_matches": str(os.getuid()) == expected_uid,
            "not_root": os.getuid() != 0,
            "account_derivation": account,
            "network_id": network_id,
            "session_id": session_id,
        }
        payload["env_checks"] = env_checks
        if sudo_vars or home != expected_home or str(os.getuid()) != expected_uid or os.getuid() == 0:
            raise RuntimeError("environnement du driver invalide: %s" % env_checks)
        if not os.path.realpath(home) == home:
            raise RuntimeError("HOME est un chemin renvoyé par un lien symbolique")

        # --- code étapé : résolutions sous SXAG_C06_CODE --------------------
        sys.path.insert(0, code_root)
        import sentinel.alerting  # noqa: F401
        import sentinel.monitor  # noqa: F401
        import sentinel.notifications  # noqa: F401
        import sentinel.whitelist  # noqa: F401
        import core.database  # noqa: F401
        import core.finding  # noqa: F401
        import core.logger  # noqa: F401
        import yaml  # noqa: F401  (runtime venv)
        module_paths = {}
        for name in (
            "sentinel.alerting", "sentinel.monitor", "sentinel.notifications",
            "sentinel.whitelist", "core.database", "core.finding", "core.logger",
        ):
            module = sys.modules[name]
            module_paths[name] = module.__file__
        under_code_root = all(
            path and os.path.realpath(path).startswith(os.path.realpath(code_root) + os.sep)
            for path in module_paths.values()
        )
        env_checks["module_paths"] = module_paths
        env_checks["code_under_staging"] = under_code_root
        if not under_code_root:
            raise RuntimeError("module SentinelX résolu hors du code étapé: %s" % module_paths)

        from core.database import (
            get_connection,
            get_sentinel_connection,
            get_sentinel_db_path,
            init_db,
            init_sentinel_db,
            save_finding,
            sentinel_read_findings,
            sentinel_save_event,
        )
        from core.finding import (
            Category,
            Confidence,
            Evidence,
            Exposure,
            Finding,
            FindingStatus,
            Severity,
        )
        from sentinel.alerting import EventStamp, NotificationWindow, process_changes
        from sentinel.monitor import NetworkChange
        from sentinel.whitelist import load_whitelist

        payload["self_observations"] = {
            "pid": os.getpid(),
            "ppid": os.getppid(),
            "uid": os.getuid(),
            "gid": os.getgid(),
            "sid": os.getsid(0),
            "cgroup": payload["cgroup"],
            "cap_eff": payload["cap_eff"],
            "cwd": os.getcwd(),
            "umask": "0o077",
        }
        _log("self: pid=%s uid=%s cgroup=%s cap_eff=%s" % (os.getpid(), os.getuid(), payload["cgroup"], payload["cap_eff"]))

        scratch_path = Path(scratch)
        scratch_path.mkdir(parents=True, exist_ok=True)
        desc_dir = scratch_path / "descendants"
        desc_dir.mkdir(parents=True, exist_ok=True)

        # --- descendants setsid + double fork (étape 5/6 : rattachement noyau)
        descendants = []
        for index in (0, 1):
            out_file = desc_dir / ("desc-%d.json" % index)
            subprocess.run(
                [sys.executable, "-c", DESCENDANT_SCRIPT, str(index), str(out_file)],
                check=True, timeout=15,
            )
        deadline = time.monotonic() + 10.0
        while len(descendants) < 2 and time.monotonic() < deadline:
            for index in (0, 1):
                out_file = desc_dir / ("desc-%d.json" % index)
                if out_file.exists() and not any(item["index"] == index for item in descendants):
                    with open(out_file, "r", encoding="utf-8") as handle:
                        descendants.append(json.load(handle))
            if len(descendants) < 2:
                time.sleep(0.05)
        if len(descendants) != 2:
            raise RuntimeError("descendants incomplets: %d/2" % len(descendants))
        payload["descendants"] = sorted(descendants, key=lambda item: item["index"])
        _log("descendants: %s" % [item["pid"] for item in payload["descendants"]])

        # --- bases temporaires dédiées du run (étape 10) --------------------
        netlab = Path(home) / ".netlab"
        netlab.mkdir(parents=True, exist_ok=True)
        whitelist_path = netlab / "baseline_whitelist.yaml"
        with open(whitelist_path, "w", encoding="utf-8") as handle:
            yaml.safe_dump(
                {
                    "allowed_new_hosts": [WHITELISTED_HOST],
                    "allowed_new_macs": [],
                    "allowed_port_changes": [],
                    "sentinel_max_alerts_per_hour": 3,
                },
                handle,
                sort_keys=True,
            )
        whitelist = load_whitelist(whitelist_path)

        init_sentinel_db(network_id)
        init_db(session_id)
        sentinel_db = get_sentinel_db_path(network_id)
        session_db = Path(home) / ".netlab" / "sessions" / ("%s.db" % session_id)
        now_iso = _utcnow()
        connection = get_connection(session_id)
        try:
            connection.execute(
                "INSERT OR REPLACE INTO sessions (id, start_time, target, profile, status) VALUES (?,?,?,?,?)",
                (session_id, now_iso, "192.0.2.0/24", "sentinel", "running"),
            )
            connection.commit()
        finally:
            connection.close()

        # --- E_before (requête exacte, même base) ---------------------------
        connection = get_sentinel_connection(network_id)
        try:
            before_rows = connection.execute(EVENT_QUERY).fetchall()
        finally:
            connection.close()
        payload["e_before"] = [row["id"] for row in before_rows]
        _log("E_before: %d événements" % len(payload["e_before"]))

        # --- scénarios A, B, C via la pipeline réelle -----------------------
        evidence_text = "synthetic C06 validation run (aucun trafic réseau)"
        stamp = EventStamp(network_id)
        counter = NotificationWindow()

        change_a1 = NetworkChange("new_host", IP_A_HOST, "new host observed", evidence_text)
        change_a2 = NetworkChange("new_port", IP_A_PORT, "port 8080 opened", evidence_text, port=8080)
        change_a3 = NetworkChange(
            "mac_change", IP_A_MAC,
            "mac changed from aa:aa:aa:aa:aa:aa to bb:bb:bb:bb:bb:bb", evidence_text,
        )
        shown_a = process_changes(
            [change_a1, change_a2, change_a3], session_id, whitelist, counter,
            network_id=network_id, stamp=stamp,
        )
        _log("cas A: %d Findings persistés et liés" % len(shown_a))

        change_b1 = NetworkChange("host_not_observed", IP_B_OBSERVATION, "host not observed", evidence_text)
        shown_b1 = process_changes(
            [change_b1], session_id, whitelist, counter, network_id=network_id, stamp=stamp,
        )
        change_b2 = NetworkChange(
            "host_ports_initialized", IP_B_SILENT, "initialization", evidence_text,
            initial_ports=[22, 80], initial_ports_known=True,
        )
        shown_b2 = process_changes(
            [change_b2], session_id, whitelist, counter, network_id=network_id, stamp=stamp,
        )
        change_b3 = NetworkChange("new_host", IP_B_WHITELISTED, "new host observed", evidence_text)
        shown_b3 = process_changes(
            [change_b3], session_id, whitelist, counter, network_id=network_id, stamp=stamp,
        )
        _log("cas B: observation=%d silencieux=%d whitelisté=%d Findings" % (len(shown_b1), len(shown_b2), len(shown_b3)))

        # Cas C : événement + Finding persistés par les APIs réelles ;
        # sentinel_link_finding() n'est pas appelé (état documenté « liaison
        # non fatale absente »). La classification le détecte côté root.
        change_c = NetworkChange("new_host", IP_CASE_C, "new host observed", evidence_text)
        event_id_c = str(uuid.uuid4())
        details_c = {"ip": IP_CASE_C, "detail": "new host observed", "whitelisted": False}
        sentinel_save_event(network_id, event_id_c, "new_host", _utcnow(), None, details_c, resolved=False)
        finding_c = Finding(
            id=str(uuid.uuid4()),
            session_id=session_id,
            module="sentinel.new_host",
            created_at=_utcnow(),
            target_ip=IP_CASE_C,
            target_port=None,
            target_service="",
            service_version="",
            category=Category.NETWORK,
            severity=Severity.MEDIUM,
            confidence=Confidence.CONFIRMED,
            exposure=Exposure.INTERNAL,
            evidence=Evidence(raw=evidence_text, command="sentinel monitor (nmap ping + ARP cache)"),
            explanation=None,
            cve_refs=[],
            cvss_score=None,
            risk_score=None,
            status=FindingStatus.OPEN,
            remediation_cmd="",
        )
        save_finding(finding_c)
        # sentinel_link_finding(network_id, event_id_c, finding_c.id)  # volontairement absent
        counter.emit(event_id_c, change_c, lambda: None)
        _log("cas C: événement %s + Finding %s persistés, liaison absente" % (event_id_c, finding_c.id))

        # --- E_after (même requête, même base) ------------------------------
        connection = get_sentinel_connection(network_id)
        try:
            after_rows = connection.execute(EVENT_QUERY).fetchall()
        finally:
            connection.close()
        before_ids = {row["id"] for row in before_rows}
        payload["e_after"] = [row["id"] for row in after_rows]
        e_new_rows = [row for row in after_rows if row["id"] not in before_ids]
        payload["e_new_ids"] = [row["id"] for row in e_new_rows]
        _log("E_after: %d événements, E_new: %d" % (len(payload["e_after"]), len(payload["e_new_ids"])))

        # Rangements E_new complets (détails parsés) — signés dans l'enveloppe.
        e_new_dump = []
        for row in e_new_rows:
            try:
                details = json.loads(row["details"])
            except (TypeError, ValueError):
                details = row["details"]
            e_new_dump.append({
                "id": row["id"],
                "timestamp": row["timestamp"],
                "type": row["type"],
                "asset_id": row["asset_id"],
                "details": details,
                "resolved": row["resolved"],
            })
        payload["e_new_rows"] = e_new_dump
        with open(scratch_path / "e-new-events.json", "w", encoding="utf-8") as handle:
            json.dump(e_new_dump, handle, indent=2, sort_keys=True)
            handle.write("\n")

        # --- Findings relus par la porte certifiée réelle -------------------
        persisted = sentinel_read_findings(session_id)
        payload["findings"] = [
            {
                "id": finding.id,
                "session_id": finding.session_id,
                "module": finding.module,
                "created_at": finding.created_at,
                "target_ip": finding.target_ip,
                "target_port": finding.target_port,
                "target_service": finding.target_service,
                "category": finding.category.value,
                "severity": finding.severity.value,
                "confidence": float(finding.confidence),
                "exposure": finding.exposure.value,
                "status": finding.status.value,
                "evidence_raw": finding.evidence.raw,
            }
            for finding in persisted
        ]
        _log("Findings persistés relus: %d" % len(payload["findings"]))

        payload["scenario_claims"] = {
            "case_a": [
                {"change_type": "new_host", "asset_ip": IP_A_HOST},
                {"change_type": "new_port", "asset_ip": IP_A_PORT, "port": 8080},
                {"change_type": "mac_change", "asset_ip": IP_A_MAC},
            ],
            "case_a_finding_ids": [finding.id for finding in shown_a],
            "case_b": {
                "observation": {"change_type": "host_not_observed", "asset_ip": IP_B_OBSERVATION},
                "silent": {"change_type": "host_ports_initialized", "asset_ip": IP_B_SILENT},
                "whitelisted": {"change_type": "new_host", "asset_ip": IP_B_WHITELISTED},
            },
            "case_c": {
                "asset_ip": IP_CASE_C,
                "claimed_event_id": event_id_c,
                "claimed_finding_id": finding_c.id,
                "link_called": False,
            },
            "shown_counts": {
                "case_a": len(shown_a),
                "case_b_observation": len(shown_b1),
                "case_b_silent": len(shown_b2),
                "case_b_whitelisted": len(shown_b3),
            },
        }

        # --- vérification des bases réellement ouvertes (étape 10) ----------
        home_real = os.path.realpath(home)
        db_verification = []
        for role, expected in (("sentinel", sentinel_db), ("session", session_db)):
            connection = sqlite3.connect(str(expected))
            try:
                audit = _sqlite_file_audit(connection, expected)
            finally:
                connection.close()
            audit["role"] = role
            audit["under_home"] = audit["realpath"].startswith(home_real + os.sep)
            db_verification.append(audit)
        # aucune autre base sous le HOME du run
        stray = []
        for path in sorted(Path(home).rglob("*.db*")):
            relative = path.relative_to(Path(home))
            allowed = relative.parts[0] == ".netlab" and len(relative.parts) >= 2 and relative.parts[1] in ("sentinel", "sessions")
            if not allowed:
                stray.append(str(path))
        db_verification.append({"role": "home_scan", "stray_databases": stray})
        payload["db_verification"] = db_verification
        if stray:
            raise RuntimeError("base inattendue sous le HOME du run: %s" % stray)
        _log("bases vérifiées: %s" % [item.get("role") for item in db_verification])

        # --- instantané des bases (avant suppression du HOME) ---------------
        snapshot_dir = scratch_path / "db-snapshot"
        snapshot_dir.mkdir(parents=True, exist_ok=True)
        for path in sorted(Path(home).rglob("*.db*")):
            shutil.copy2(str(path), str(snapshot_dir / path.name))
        _log("instantané bases: %s" % sorted(item.name for item in snapshot_dir.iterdir()))

        payload["finished_at"] = _utcnow()
        payload["exit_code"] = 0
        exit_code = 0
    except BaseException:
        payload["error"] = traceback.format_exc()
        payload["finished_at"] = _utcnow()
        payload["exit_code"] = 1
        exit_code = 1
        _log("ERREUR driver:\n%s" % payload["error"])

    # --- enveloppe signée (toujours écrite, même en échec) -----------------
    try:
        import hmac
        import hashlib

        members = {name: payload[name] for name in payload}
        canonical = json.dumps(members, sort_keys=True, ensure_ascii=True, separators=(",", ":")).encode("utf-8")
        key = hashlib.sha256((DRIVER_MAGIC + ":" + nonce).encode("utf-8")).digest()
        mac = hmac.new(key, canonical, hashlib.sha256).hexdigest()
        envelope_path = Path(scratch) / "driver-evidence.json"
        with open(envelope_path, "w", encoding="utf-8") as handle:
            json.dump({"payload": payload, "mac": mac}, handle, indent=2, sort_keys=True)
            handle.write("\n")
        os.chmod(envelope_path, 0o600)
        _log("enveloppe signée écrite: %s (exit_code=%s)" % (envelope_path, payload["exit_code"]))
    except BaseException:
        _log("ECHEC écriture enveloppe:\n%s" % traceback.format_exc())
        exit_code = 1

    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())