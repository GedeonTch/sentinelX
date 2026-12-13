#!/usr/bin/env python3
"""sxag-c06-run — lanceur root installé du Lot 4B (validation C06 réelle).

Script autonome (bibliothèque standard seule) installé en
`/usr/local/sbin/sxag-c06-run` (0755 root:root) par
`sxag.harness.c06_linux.installer`. C'est l'unique voie d'élévation autorisée
pour la méthode de référence C8 §7.4 : arguments fixés, aucune autre règle
sudoers ne le remplace (IC-T12).

Orchestration (treize étapes, C8 §7.4 / plan C.2.2) :

1. vérification de l'enregistrement d'installation et de l'empreinte du
   lanceur ;
2. verrou exclusif root (`flock(LOCK_EX|LOCK_NB)`, 0600) acquis avant le
   premier processus de test ; une seconde tentative est refusée (sonde
   exécutée pendant le run) ;
3. compte système éphémère `c06-<uuid>` : nologin, mot de passe verrouillé,
   HOME 0700, aucune clé/cron/at/service ;
4. étape du code SentinelX + driver dans `/run/sxag-c06/<run_id>/code/` ;
5. scope systemd dédié (`Delegate=no`, `--uid=<compte>`), suivi
   `cgroup.procs` + `systemd-cgls` au démarrage, pendant, après ;
6. scans `/proc` du UID du run (début/pendant/fin) : aucun processus hors
   groupe ;
7. audit root des bases SQLite sous le HOME du run ;
8. fin vérifiée (groupe vide, aucun processus résiduel) puis suppression du
   compte, du HOME et du répertoire ;
9. juge final (`verify.py`, nonce éphémère par environnement) → verdict ;
10. copie des preuves dans `sxag/evidence/lot-4b/<run_id>/` du dépôt,
    propriété rendue à l'utilisateur sudo ;
11. suppression du répertoire d'échange, libération du verrou en dernier lieu.

Toute panne de nettoyage, de verrou ou de vérification est fail-closed :
verdict `BLOCKED`, erreurs consignées, aucune preuve manquante convertie en
succès. Le verdict du run est celui de la matrice C8 §7.4 rendu par `verify.py`.

Modes :
- `sxag-c06-run`         : run complet (root uniquement, via sudo).
- `sxag-c06-run --probe` : sonde interne — tente le verrou en non bloquant et
  sort (2 = refusé, ce qui prouve la tenue du verrou ; 0 = acquis, anomalie).

Python 3.11+.
"""

from __future__ import annotations

import datetime as dt
import fcntl
import grp
import hashlib
import json
import os
import pwd
import secrets
import shutil
import subprocess
import sys
import time
import traceback
import uuid
from pathlib import Path

# ---------------------------------------------------------------------------
# Constantes de protocole — dupliquées volontairement de
# sxag/harness/c06_linux/constants.py (le lanceur installé est autonome et son
# empreinte couvre tout son comportement) ; la dérive est détectée par
# tests/test_sxag_c06_linux.py.
# ---------------------------------------------------------------------------

SUITE_VERSION = "4b.1"
ACCOUNT_PREFIX = "c06-"
LAUNCHER_PATH = "/usr/local/sbin/sxag-c06-run"
SUDOERS_PATH = "/etc/sudoers.d/sxag-c06"
INSTALL_RECORD_PATH = "/etc/sxag/c06-install.json"
LOCK_PATH = "/run/lock/sxag-c06-run.lock"
STAGING_ROOT = "/run/sxag-c06"
HOME_BASE = "/home"
REPO_PACKAGE_DIR = "sxag/harness/c06_linux"
DRIVER_FILES = ("driver.py", "proof.py", "constants.py", "verify.py")
STAGED_PACKAGES = ("sentinel", "core", "detect")
OBSERVATIONS_MAGIC = "sxag-c06-launcher-observations-v1"
INSTALL_RECORD_MAGIC = "sxag-c06-install-record-v1"
DRIVER_TIMEOUT_SECONDS = 300
CGROUP_WAIT_SECONDS = 10.0
CGLS_INTERVAL_SECONDS = 5.0
LASTLOG_RECORD_SIZE = 56  # struct lastlog: time_t + char[16] + char[32] (x86_64)
VERDICT_CODES = {"PASS": 0, "FAIL": 1, "BLOCKED": 2}
ERROR_CODE = 3


class ConcurrentRunError(RuntimeError):
    """Second lancement concurrent : BLOCKED (C8 §7.4)."""


def utcnow() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="microseconds")


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def run_command(args, timeout=60):
    """Exécute une commande en capturant la sortie. Retourne (rc, stdout, stderr)."""
    try:
        proc = subprocess.run(args, capture_output=True, text=True, timeout=timeout)
        return proc.returncode, proc.stdout, proc.stderr
    except subprocess.TimeoutExpired:
        return 124, "", "timeout: %s" % (args,)
    except OSError as exc:
        return 127, "", str(exc)


def stat_entry(path: Path) -> dict:
    entry = {
        "path": str(path),
        "exists": path.exists(),
        "is_symlink": path.is_symlink(),
        "is_file": path.is_file(),
        "uid": None,
        "gid": None,
        "mode": None,
    }
    try:
        info = os.stat(path)
        entry["uid"] = info.st_uid
        entry["gid"] = info.st_gid
        entry["mode"] = oct(info.st_mode & 0o777)
    except OSError:
        pass
    return entry


def parent_chain(path: Path) -> list:
    """Parents de path (exclu) jusqu'à /, avec bits d'inscriptibilité."""
    parents = []
    current = path.parent
    while True:
        info = os.stat(current)
        parents.append({
            "path": str(current),
            "uid": info.st_uid,
            "gid": info.st_gid,
            "mode": oct(info.st_mode & 0o777),
            "group_writable": bool(info.st_mode & 0o020),
            "other_writable": bool(info.st_mode & 0o002),
            "is_symlink": current.is_symlink(),
        })
        if str(current) == "/":
            break
        current = current.parent
    return parents


def lastlog_never(uid: int) -> bool:
    """Vrai si le compte n'a jamais été connecté (enregistrement lastlog nul)."""
    path = Path("/var/log/lastlog")
    if not path.exists():
        return True
    try:
        with open(path, "rb") as handle:
            handle.seek(uid * LASTLOG_RECORD_SIZE)
            chunk = handle.read(8)
        return chunk in (b"", b"\x00" * 8)
    except OSError:
        return True


def shadow_password_locked(account: str) -> bool:
    """Vrai si le champ mot de passe shadow du compte commence par '!' (verrouillé)."""
    try:
        with open("/etc/shadow", "r", encoding="utf-8") as handle:
            for line in handle:
                if line.startswith(account + ":"):
                    fields = line.split(":", 2)
                    return len(fields) > 1 and fields[1].startswith("!")
    except OSError:
        return False
    return False


def no_at_jobs(account: str) -> bool:
    """Vrai si aucune tâche `at` n'utilise le compte (at absent ou file vide)."""
    if not shutil.which("atq"):
        return True
    rc, stdout, _ = run_command(["atq"])
    if rc != 0:
        return True  # aucune tâche planifiée
    return account not in stdout


def uid_processes(uid: int) -> list:
    """Processus dont l'UID réel est `uid` : pid, cmdline, cgroup."""
    entries = []
    for proc_dir in Path("/proc").iterdir():
        if not proc_dir.name.isdigit():
            continue
        try:
            with open(proc_dir / "status", "r", encoding="utf-8") as handle:
                real_uid = None
                for line in handle:
                    if line.startswith("Uid:"):
                        real_uid = int(line.split()[1])
                        break
            if real_uid != uid:
                continue
            with open(proc_dir / "cmdline", "rb") as handle:
                cmdline = handle.read().replace(b"\x00", b" ").decode("utf-8", "replace").strip()
            with open(proc_dir / "cgroup", "r", encoding="utf-8") as handle:
                cgroup = handle.read().strip()
            entries.append({"pid": int(proc_dir.name), "uid": real_uid,
                            "cmdline": cmdline, "cgroup": cgroup})
        except (OSError, ValueError):
            continue
    return sorted(entries, key=lambda item: item["pid"])


class RunContext:
    """État du run : répertoire d'échange, observations, verrou, compte."""

    def __init__(self, run_id: str):
        self.run_id = run_id
        self.account = ACCOUNT_PREFIX + run_id.replace("-", "")[:12]
        self.unit = self.account + ".scope"
        self.run_dir = Path(STAGING_ROOT) / run_id
        self.code_dir = self.run_dir / "code"
        self.scratch_dir = self.run_dir / "scratch"
        self.home = Path(HOME_BASE) / self.account
        self.lock_fd = None
        self.account_created = False
        self.account_uid = None
        self.account_gid = None
        self.nonce = None
        self.driver_proc = None
        self.verdict_code = None
        self.evidence_dir = None
        self.obs = {
            "magic": OBSERVATIONS_MAGIC,
            "version": 1,
            "run_id": run_id,
            "suite_version": SUITE_VERSION,
            "started_at": utcnow(),
            "finished_at": None,
            "euid": os.geteuid(),
            "probe_mode": False,
            "install_record": {},
            "launcher_file": {},
            "lock": {},
            "sudoers": {},
            "account": {},
            "cgroup": {},
            "uid_scans": [],
            "db_audit": {},
            "driver": {},
            "staging": {},
            "cleanup": {},
            "context": {},
            "errors": [],
        }

    @property
    def observations_path(self) -> Path:
        return self.run_dir / "launcher-observations.json"

    def flush(self) -> None:
        """Écrit les observations de façon atomique (0600 root)."""
        self.obs["finished_at"] = utcnow()
        tmp = self.observations_path.with_suffix(".json.tmp")
        with open(tmp, "w", encoding="utf-8") as handle:
            json.dump(self.obs, handle, indent=2, sort_keys=True)
            handle.write("\n")
        os.chmod(tmp, 0o600)
        os.replace(tmp, self.observations_path)

    def note_error(self, message: str) -> None:
        self.obs["errors"].append("%s: %s" % (utcnow(), message))


# ---------------------------------------------------------------------------
# Étapes du lanceur
# ---------------------------------------------------------------------------

def verify_install_record(ctx: RunContext) -> dict:
    """Étape 0 : enregistrement root + empreinte du lanceur installé."""
    record_path = Path(INSTALL_RECORD_PATH)
    try:
        with open(record_path, "r", encoding="utf-8") as handle:
            record = json.load(handle)
    except (OSError, ValueError) as exc:
        raise RuntimeError("enregistrement d'installation illisible: %s" % exc)
    if record.get("magic") != INSTALL_RECORD_MAGIC or record.get("version") != 1:
        raise RuntimeError("enregistrement d'installation d'un autre protocole")
    launcher_path = Path(record.get("launcher_path", ""))
    if str(launcher_path) != LAUNCHER_PATH or not launcher_path.is_file():
        raise RuntimeError("chemin du lanceur dans l'enregistrement invalide")
    actual = sha256_file(launcher_path)
    expected = record.get("launcher_sha256", "")
    sudoers_actual = None
    sudoers_expected = record.get("sudoers_sha256", "")
    sudoers_path = Path(SUDOERS_PATH)
    if sudoers_path.is_file():
        sudoers_actual = sha256_file(sudoers_path)
    ctx.obs["install_record"] = {
        "path": str(record_path),
        "exists": True,
        "launcher_sha256_expected": expected,
        "launcher_sha256_actual": actual,
        "match": bool(expected) and actual == expected,
        "sudoers_sha256_expected": sudoers_expected,
        "sudoers_sha256_actual": sudoers_actual,
        "sudoers_match": bool(sudoers_expected) and sudoers_actual == sudoers_expected,
        "sudo_rule_user": record.get("sudo_rule_user", ""),
        "repo_path": record.get("repo_path", ""),
        "runtime_python": record.get("runtime_python", ""),
    }
    ctx.obs["launcher_file"] = {
        **stat_entry(launcher_path),
        "sha256": actual,
        "parents": parent_chain(launcher_path),
    }
    if not ctx.obs["install_record"]["match"]:
        raise RuntimeError("empreinte du lanceur installé non conforme à l'enregistrement")
    if not ctx.obs["install_record"]["sudoers_match"]:
        raise RuntimeError("empreinte du fragment sudoers non conforme à l'enregistrement")
    repo_path = Path(record.get("repo_path", ""))
    package_dir = repo_path / REPO_PACKAGE_DIR
    for name in DRIVER_FILES:
        if not (package_dir / name).is_file():
            raise RuntimeError("fichier du harnais absent du dépôt: %s" % (package_dir / name))
    runtime_python = record.get("runtime_python", "")
    if not runtime_python or not os.access(runtime_python, os.X_OK):
        raise RuntimeError("runtime python du run non exécutable: %r" % (runtime_python,))
    return record


def acquire_lock(ctx: RunContext) -> None:
    """Étape 2 : verrou exclusif root 0600 avant tout processus de test."""
    lock_path = Path(LOCK_PATH)
    if lock_path.is_symlink():
        raise RuntimeError("le verrou est un lien symbolique: %s" % lock_path)
    if lock_path.exists():
        info = os.stat(lock_path)
        if info.st_uid != 0 or info.st_gid != 0 or (info.st_mode & 0o777) != 0o600:
            raise RuntimeError("verrou existant altéré (uid=%s gid=%s mode=%s)"
                               % (info.st_uid, info.st_gid, oct(info.st_mode & 0o777)))
        if not os.path.isfile(lock_path):
            raise RuntimeError("le verrou n'est pas un fichier régulier")
    fd = os.open(lock_path, os.O_CREAT | os.O_RDWR, 0o600)
    try:
        os.fchmod(fd, 0o600)
        os.fchown(fd, 0, 0)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            os.close(fd)
            ctx.lock_fd = None
            ctx.obs["lock"] = {
                "path": LOCK_PATH,
                "refused_second_launch": True,
                "at": utcnow(),
            }
            ctx.flush()
            raise ConcurrentRunError("un run C06 est déjà en cours (verrou détenu)")
        ctx.lock_fd = fd
        info = os.fstat(fd)
        ctx.obs["lock"] = {
            "path": LOCK_PATH,
            "is_file": True,
            "is_symlink": False,
            "uid": info.st_uid,
            "gid": info.st_gid,
            "mode": oct(info.st_mode & 0o777),
            "acquired_at": utcnow(),
            "acquired_before_account_creation": False,
        }
    except BaseException:
        if ctx.lock_fd is None:
            try:
                os.close(fd)
            except OSError:
                pass
        raise


def create_account(ctx: RunContext) -> None:
    """Étape 1 : compte système éphémère c06-<uuid>, sans usage possible."""
    account = ctx.account
    try:
        pwd.getpwnam(account)
        raise RuntimeError("le compte %s existe déjà — jamais réutilisé (BLOCKED)" % account)
    except KeyError:
        pass
    rc, _, _ = run_command(["id", account])
    if rc == 0:
        raise RuntimeError("le compte %s existe déjà (id)" % account)
    rc, _, stderr = run_command([
        "useradd",
        "--shell", "/usr/sbin/nologin",
        "--create-home",
        "--home-dir", str(ctx.home),
        "--comment", "SXAG C06 ephemeral (run %s)" % ctx.run_id,
        account,
    ])
    if rc != 0:
        raise RuntimeError("useradd échoué: %s" % stderr.strip())
    ctx.account_created = True
    os.chmod(ctx.home, 0o700)
    user = pwd.getpwnam(account)
    group = grp.getgrgid(user.pw_gid)
    ctx.account_uid = user.pw_uid
    ctx.account_gid = user.pw_gid
    os.chown(ctx.home, user.pw_uid, user.pw_gid)
    home_info = os.stat(ctx.home)
    ctx.obs["account"].update({
        "name": account,
        "uid": user.pw_uid,
        "gid": user.pw_gid,
        "group": group.gr_name,
        "absent_before": True,
        "created_at": utcnow(),
        "shell": user.pw_shell,
        "home": str(ctx.home),
        "home_uid": home_info.st_uid,
        "home_gid": home_info.st_gid,
        "home_mode": oct(home_info.st_mode & 0o777),
        "shadow_locked": shadow_password_locked(account),
        "no_ssh_dir": not (ctx.home / ".ssh").exists(),
        "no_cron": not Path("/var/spool/cron/crontabs", account).exists(),
        "no_at": no_at_jobs(account),
        "no_systemd_user_units": not (ctx.home / ".config" / "systemd").exists(),
        "lastlog_never": lastlog_never(user.pw_uid),
        "who_during_run": [],
        "deleted_at": None,
        "absent_after": False,
        "home_removed": False,
    })
    ctx.obs["lock"]["acquired_before_account_creation"] = True
    ctx.flush()


def mid_run_lock_probe(ctx: RunContext) -> None:
    """Étape 2 (preuve I06) : un second lancement doit être refusé pendant le run."""
    probe = {"ran": True, "refused": False, "exit_code": None, "detail": "", "at": utcnow()}
    rc, stdout, stderr = run_command([LAUNCHER_PATH, "--probe"], timeout=30)
    probe["exit_code"] = rc
    probe["detail"] = (stdout or stderr).strip()[:500]
    probe["refused"] = rc == VERDICT_CODES["BLOCKED"]
    ctx.obs["lock"]["probe_mid_run"] = probe
    ctx.flush()
    if not probe["refused"]:
        ctx.note_error("sonde de second lancement non refusée (rc=%s) — verrou non tenu" % rc)


def stage_code(ctx: RunContext, record: dict) -> None:
    """Étape 4 : étape du code SentinelX + scripts du harnais (root, 0755)."""
    repo_path = Path(record["repo_path"])
    package_dir = repo_path / REPO_PACKAGE_DIR
    ctx.code_dir.mkdir(parents=True, exist_ok=True)
    os.chmod(ctx.code_dir, 0o755)
    os.chown(ctx.code_dir, 0, 0)
    ignore = shutil.ignore_patterns("__pycache__", "*.pyc")
    for package in STAGED_PACKAGES:
        source = repo_path / package
        if not source.is_dir():
            raise RuntimeError("paquet du dépôt absent: %s" % source)
        shutil.copytree(str(source), str(ctx.code_dir / package), ignore=ignore)
    for name in DRIVER_FILES:
        shutil.copy2(str(package_dir / name), str(ctx.code_dir / name))
    manifest = {"files": {}}
    for path in sorted(ctx.code_dir.rglob("*")):
        if path.is_file():
            manifest["files"][path.relative_to(ctx.code_dir).as_posix()] = sha256_file(path)
    manifest_path = ctx.run_dir / "staging-manifest.json"
    with open(manifest_path, "w", encoding="utf-8") as handle:
        json.dump(manifest, handle, indent=2, sort_keys=True)
        handle.write("\n")
    os.chmod(manifest_path, 0o600)
    ctx.scratch_dir.mkdir(parents=True, exist_ok=True)
    os.chmod(ctx.scratch_dir, 0o700)
    os.chown(ctx.scratch_dir, ctx.account_uid, ctx.account_gid)
    ctx.obs["staging"] = {
        "root": str(ctx.run_dir),
        "code_dir": str(ctx.code_dir),
        "manifest_path": str(manifest_path),
        "manifest_files": len(manifest["files"]),
        "scratch": str(ctx.scratch_dir),
        "removed": False,
    }
    ctx.flush()


def read_cgroup_procs(cgroup_path: Path):
    try:
        text = (cgroup_path / "cgroup.procs").read_text(encoding="utf-8")
        return [int(item) for item in text.split()]
    except (OSError, ValueError):
        return None


def cgls_snapshot(cgroup_path: Path) -> str:
    if not cgroup_path.exists():
        return "scope déjà collecté (sysfs absent)"
    rc, stdout, stderr = run_command(["systemd-cgls", "--no-pager", str(cgroup_path)])
    if rc != 0:
        return "systemd-cgls échec (rc=%s): %s" % (rc, stderr.strip())
    return stdout


def scope_properties(unit: str):
    """Propriétés Delegate/ControlGroup du scope (repris jusqu'à stabilisation)."""
    deadline = time.monotonic() + CGROUP_WAIT_SECONDS
    props = {}
    while time.monotonic() < deadline:
        rc, stdout, _ = run_command(["systemctl", "show", unit, "-p", "Delegate", "-p", "ControlGroup"])
        props = {}
        if rc == 0:
            for line in stdout.splitlines():
                if "=" in line:
                    key, value = line.split("=", 1)
                    props[key] = value
        if props.get("Delegate") is not None:
            return props
        time.sleep(0.2)
    return props


def launch_scope(ctx: RunContext, record: dict) -> None:
    """Étape 5 : scope systemd dédié + suivi cgroup et scans UID (étapes 5, 6, 8)."""
    user = pwd.getpwnam(ctx.account)
    group = grp.getgrgid(user.pw_gid)
    ctx.nonce = secrets.token_hex(32)
    driver_env = {
        "HOME": str(ctx.home),
        "SXAG_C06_RUN_ID": ctx.run_id,
        "SXAG_C06_NONCE": ctx.nonce,
        "SXAG_C06_SCRATCH": str(ctx.scratch_dir),
        "SXAG_C06_CODE": str(ctx.code_dir),
        "SXAG_C06_UID": str(user.pw_uid),
        "SXAG_C06_HOME_BASE": HOME_BASE,
    }
    cmd = [
        "systemd-run", "--quiet", "--scope", "--collect",
        "--unit=" + ctx.unit,
        "--uid=" + ctx.account,
        "--gid=" + group.gr_name,
        "--property=Delegate=no",
        "--working-directory=" + str(ctx.scratch_dir),
    ]
    for key, value in driver_env.items():
        cmd.append("--setenv=%s=%s" % (key, value))
    cmd += ["--pipe", record["runtime_python"], str(ctx.code_dir / "driver.py")]

    cgroup = ctx.obs["cgroup"]
    cgroup.update({
        "unit": ctx.unit,
        "sysfs_path": str(Path("/sys/fs/cgroup") / ctx.unit),
        "delegate": None,
        "control_group": None,
        "expected_cgroup_path": None,
        "sysfs_existed": False,
        "procs_start": None,
        "procs_during": [],
        "procs_end": None,
        "cgls_start": None,
        "cgls_during": None,
        "cgls_end": None,
    })

    log_path = ctx.run_dir / "driver.log"
    with open(log_path, "wb") as log_handle:
        proc = subprocess.Popen(cmd, stdout=log_handle, stderr=subprocess.STDOUT)
    ctx.driver_proc = proc
    ctx.obs["driver"] = {
        "command": ["SXAG_C06_NONCE=<ephemeral>" if "SXAG_C06_NONCE=" in item else item
                    for item in cmd],
        "log_path": str(log_path),
        "exit_code": None,
        "timed_out": False,
        "timeout_seconds": DRIVER_TIMEOUT_SECONDS,
        "exit_observed_at": None,
    }

    sysfs = Path("/sys/fs/cgroup") / ctx.unit
    deadline = time.monotonic() + CGROUP_WAIT_SECONDS
    while not sysfs.exists() and time.monotonic() < deadline:
        if proc.poll() is not None and not sysfs.exists():
            break
        time.sleep(0.1)
    if sysfs.exists():
        cgroup["sysfs_existed"] = True
        cgroup["procs_start"] = read_cgroup_procs(sysfs)
        cgroup["cgls_start"] = cgls_snapshot(sysfs)
    props = scope_properties(ctx.unit)
    control_group = props.get("ControlGroup") or ("/" + ctx.unit)
    cgroup["control_group"] = control_group
    cgroup["delegate"] = props.get("Delegate")
    # /proc/PID/cgroup rend "0::/c06-….scope" (slash initial conservé, cgroup v2).
    cgroup["expected_cgroup_path"] = "0::" + control_group
    ctx.obs["uid_scans"].append({"label": "start", "at": utcnow(), "entries": []})
    ctx.flush()

    started = time.monotonic()
    last_cgls = started
    timed_out = False
    probe_done = False
    while proc.poll() is None:
        if time.monotonic() - started > DRIVER_TIMEOUT_SECONDS:
            timed_out = True
            break
        now = time.monotonic()
        procs = read_cgroup_procs(sysfs) if sysfs.exists() else None
        if procs:
            cgroup["procs_during"].append({"at": utcnow(), "procs": procs})
            # Le groupe est peuplé : scans UID pendant + sonde de verrou une fois.
            ctx.obs["uid_scans"].append({"label": "during", "at": utcnow(),
                                         "entries": uid_processes(ctx.account_uid or -1)})
            rc, stdout, _ = run_command(["who"])
            if rc == 0:
                ctx.obs["account"]["who_during_run"] = [
                    line for line in stdout.splitlines() if ctx.account in line
                ]
            if not probe_done:
                probe_done = True
                mid_run_lock_probe(ctx)
            if now - last_cgls >= CGLS_INTERVAL_SECONDS:
                cgroup["cgls_during"] = cgls_snapshot(sysfs)
                last_cgls = now
            ctx.flush()
        time.sleep(0.5)
    if timed_out:
        proc.kill()
        run_command(["systemctl", "kill", "-s", "KILL", "--kill-whom=all", ctx.unit], timeout=30)
        deadline = time.monotonic() + 10.0
        while proc.poll() is None and time.monotonic() < deadline:
            time.sleep(0.2)
    ctx.obs["driver"]["timed_out"] = timed_out
    ctx.obs["driver"]["exit_code"] = proc.returncode
    ctx.obs["driver"]["exit_observed_at"] = utcnow()

    if sysfs.exists():
        cgroup["procs_end"] = read_cgroup_procs(sysfs)
    else:
        cgroup["procs_end"] = []
    cgroup["cgls_end"] = cgls_snapshot(sysfs)
    ctx.obs["uid_scans"].append({"label": "end", "at": utcnow(),
                                 "entries": uid_processes(ctx.account_uid or -1)})
    ctx.flush()
    if timed_out:
        raise RuntimeError("driver en timeout après %d s — groupe tué" % DRIVER_TIMEOUT_SECONDS)
    if proc.returncode != 0:
        ctx.note_error("driver terminé avec le code %s" % proc.returncode)


def audit_databases(ctx: RunContext) -> None:
    """Étape 7 (preuve I10) : audit root indépendant des bases sous le HOME."""
    home = ctx.home
    files = []
    stray = []
    if home.exists():
        for path in sorted(home.rglob("*.db*")):
            info = os.stat(path)
            files.append({
                "path": str(path),
                "uid": info.st_uid,
                "gid": info.st_gid,
                "mode": oct(info.st_mode & 0o777),
                "realpath": os.path.realpath(str(path)),
            })
            relative = path.relative_to(home)
            if relative.parts[0] != ".netlab":
                stray.append(str(path))
    ctx.obs["db_audit"] = {"home": str(home), "files": files, "stray_outside_netlab": stray}
    ctx.flush()


def delete_account(ctx: RunContext) -> None:
    """Étape 9 : suppression du compte et du HOME après la fin vérifiée."""
    account = ctx.account
    rc, _, stderr = run_command(["userdel", account])
    if rc != 0:
        raise RuntimeError("userdel échoué: %s" % stderr.strip())
    ctx.obs["account"]["deleted_at"] = utcnow()
    try:
        pwd.getpwnam(account)
        raise RuntimeError("le compte %s existe encore après userdel" % account)
    except KeyError:
        ctx.obs["account"]["absent_after"] = True
    if ctx.home.exists():
        shutil.rmtree(ctx.home)
    ctx.obs["account"]["home_removed"] = not ctx.home.exists()
    ctx.flush()


def collect_driver_evidence(ctx: RunContext) -> None:
    """Rapatrie l'enveloppe signée du scratch (écriture du compte) vers run_dir.

    Le driver — exécuté sous le compte éphémère — n'écrit que dans son scratch
    (`driver-evidence.json`, 0600 propriété du compte) ; le juge final la cherche
    à la racine du répertoire d'échange. root copie l'enveloppe (root lit le
    scratch 0700 du compte) et la rend lisible pour le bundle de preuves.

    Fail-closed : si le driver n'a pas produit l'enveloppe, rien n'est copié et
    une erreur est consignée — le juge la signalera absente → `BLOCKED`, aucune
    preuve manquante n'est convertie en succès.
    """
    src = ctx.scratch_dir / "driver-evidence.json"
    dst = ctx.run_dir / "driver-evidence.json"
    try:
        if src.is_file():
            shutil.copy2(str(src), str(dst))
            os.chmod(dst, 0o644)
            ctx.obs["cleanup"]["driver_evidence_collected"] = True
        else:
            ctx.note_error("enveloppe du driver absente de scratch: %s" % src)
            ctx.obs["cleanup"]["driver_evidence_collected"] = False
    except OSError as exc:
        ctx.note_error("récupération de l'enveloppe du driver: %s" % exc)
        ctx.obs["cleanup"]["driver_evidence_collected"] = False
    ctx.flush()


def remove_staged_code(ctx: RunContext) -> None:
    """Retire le code étapé une fois le driver terminé.

    Le code étapé (~800 Ko de paquets SentinelX) est reproductible depuis
    `repo_commit` + les digests de `staging-manifest.json` ; le conserver dans
    les preuves alourdirait le dépôt sans aportar de preuve supplémentaire. Le
    juge final utilise le `verify.py` du dépôt (bibliothèque standard seule) et
    n'a pas besoin du code étapé. Le manifeste de digests du juge couvre alors
    uniquement les artefacts de preuve (cohérent avec la copie des preuves).
    """
    try:
        if ctx.code_dir.exists():
            shutil.rmtree(ctx.code_dir)
            ctx.obs["staging"]["code_removed"] = True
        else:
            ctx.obs["staging"]["code_removed"] = False
    except OSError as exc:
        ctx.note_error("retrait du code étapé: %s" % exc)
        ctx.obs["staging"]["code_removed"] = False
    ctx.flush()


def run_judge(ctx: RunContext, record: dict) -> int:
    """Étape 9 (verdict) : juge final root avec le nonce éphémère par environnement.

    Le juge utilise le `verify.py` du **dépôt** (identique au script étapé, même
    commit) : le code étapé est retiré avant le verdict pour alléger les preuves.
    """
    verify_script = Path(record["repo_path"]) / REPO_PACKAGE_DIR / "verify.py"
    env = dict(os.environ)
    env["SXAG_C06_NONCE"] = ctx.nonce or ""
    log_path = ctx.run_dir / "verify.log"
    try:
        proc = subprocess.run(
            [record["runtime_python"], str(verify_script), "--run-dir", str(ctx.run_dir)],
            env=env, capture_output=True, text=True, timeout=180,
        )
        with open(log_path, "w", encoding="utf-8") as handle:
            handle.write(proc.stdout or "")
            if proc.stderr:
                handle.write("\n--- stderr ---\n")
                handle.write(proc.stderr)
        if proc.returncode in VERDICT_CODES.values():
            return proc.returncode
        ctx.note_error("juge final en erreur (rc=%s)" % proc.returncode)
        return VERDICT_CODES["BLOCKED"]
    except subprocess.TimeoutExpired:
        ctx.note_error("juge final en timeout")
        return VERDICT_CODES["BLOCKED"]


def copy_evidence(ctx: RunContext, record: dict, sudo_uid: str, sudo_gid: str) -> Path:
    """Étape 10 : copie des preuves dans le dépôt, propriété rendue à l'utilisateur."""
    repo_path = Path(record["repo_path"])
    evidence_dir = repo_path / "sxag" / "evidence" / "lot-4b" / ctx.run_id
    evidence_dir.parent.mkdir(parents=True, exist_ok=True)
    if evidence_dir.exists():
        raise RuntimeError("le répertoire de preuve existe déjà: %s" % evidence_dir)
    shutil.copytree(str(ctx.run_dir), str(evidence_dir))
    if sudo_uid and sudo_gid:
        uid, gid = int(sudo_uid), int(sudo_gid)
        for path in sorted(evidence_dir.rglob("*"), reverse=True):
            try:
                shutil.chown(path, uid, gid)
            except (OSError, PermissionError):
                pass
        try:
            shutil.chown(evidence_dir, uid, gid)
            shutil.chown(evidence_dir.parent, uid, gid)  # sxag/evidence/lot-4b créé ici
        except (OSError, PermissionError):
            pass
        os.chmod(evidence_dir, 0o755)
    ctx.evidence_dir = evidence_dir
    ctx.obs["cleanup"]["evidence_copied"] = True
    ctx.obs["cleanup"]["evidence_dir"] = str(evidence_dir.relative_to(repo_path))
    ctx.flush()
    return evidence_dir


def preserve_failure_evidence(ctx: RunContext, record, sudo_uid: str, sudo_gid: str) -> None:
    """En cas d'échec : conserver les observations et les artifacts dans le dépôt."""
    ctx.obs["cleanup"]["errors"] = list(ctx.obs["errors"])
    try:
        ctx.flush()
    except OSError:
        pass
    if record is None:
        # Échec avant lecture de l'enregistrement : dépôt inconnu, copie de secours.
        try:
            fallback = Path("/run/lock") / ("sxag-c06-run-%s-observations.json" % ctx.run_id)
            ctx.flush()
            shutil.copy2(str(ctx.observations_path), str(fallback))
            os.chmod(fallback, 0o600)
            ctx.note_error("observations de panne conservées: %s" % fallback)
        except OSError as exc:
            ctx.note_error("conservation des observations de panne impossible: %s" % exc)
        return
    try:
        copy_evidence(ctx, record, sudo_uid, sudo_gid)
        ctx.obs["cleanup"]["failure_evidence"] = True
    except (OSError, RuntimeError) as exc:
        ctx.note_error("copie des preuves d'échec impossible: %s" % exc)


def finalize(ctx: RunContext) -> None:
    """Fin de fenêtre : état du verrou, copie finale, suppression, libération."""
    lock_state = {"exists": False, "uid": None, "gid": None, "mode": None,
                  "is_file": False, "is_symlink": False}
    lock_path = Path(LOCK_PATH)
    if lock_path.exists():
        info = os.stat(lock_path)
        lock_state = {
            "exists": True,
            "uid": info.st_uid,
            "gid": info.st_gid,
            "mode": oct(info.st_mode & 0o777),
            "is_file": os.path.isfile(lock_path),
            "is_symlink": lock_path.is_symlink(),
        }
    ctx.obs["lock"]["after_run"] = lock_state
    ctx.obs["lock"]["released_at"] = utcnow()
    try:
        ctx.flush()
    except OSError as exc:
        ctx.note_error("flush final des observations: %s" % exc)
    if ctx.evidence_dir is not None:
        try:
            shutil.copy2(str(ctx.observations_path),
                         str(ctx.evidence_dir / "launcher-observations.json"))
        except OSError as exc:
            ctx.note_error("copie finale des observations: %s" % exc)
    if ctx.run_dir.exists():
        try:
            shutil.rmtree(ctx.run_dir)
        except OSError as exc:
            ctx.note_error("suppression du répertoire d'échange: %s" % exc)
    ctx.obs["staging"]["removed"] = not ctx.run_dir.exists()
    # Reflet du removal dans la copie de preuve (root peut écrire après chown).
    if ctx.evidence_dir is not None:
        evidence_obs = ctx.evidence_dir / "launcher-observations.json"
        try:
            with open(evidence_obs, "r", encoding="utf-8") as handle:
                data = json.load(handle)
            data["staging"] = ctx.obs["staging"]
            data["lock"]["after_run"] = ctx.obs["lock"]["after_run"]
            data["lock"]["released_at"] = ctx.obs["lock"]["released_at"]
            tmp = evidence_obs.with_suffix(".json.tmp")
            with open(tmp, "w", encoding="utf-8") as handle:
                json.dump(data, handle, indent=2, sort_keys=True)
                handle.write("\n")
            os.replace(tmp, evidence_obs)
        except (OSError, ValueError) as exc:
            ctx.note_error("mise à jour finale des observations dans la preuve: %s" % exc)
    if ctx.lock_fd is not None:
        try:
            fcntl.flock(ctx.lock_fd, fcntl.LOCK_UN)
        except OSError:
            pass
        try:
            os.close(ctx.lock_fd)
        except OSError:
            pass
        ctx.lock_fd = None


def cleanup_failed_run(ctx: RunContext) -> None:
    """Nettoyage fail-closed d'un run en erreur : compte éphémère supprimé."""
    if ctx.account_created and ctx.account_uid is not None:
        try:
            pwd.getpwnam(ctx.account)
        except KeyError:
            ctx.obs["account"]["absent_after"] = True
            return
        rc, _, stderr = run_command(["userdel", ctx.account])
        if rc == 0:
            ctx.obs["account"]["deleted_at"] = utcnow()
            try:
                pwd.getpwnam(ctx.account)
            except KeyError:
                ctx.obs["account"]["absent_after"] = True
            if ctx.home.exists():
                try:
                    shutil.rmtree(ctx.home)
                    ctx.obs["account"]["home_removed"] = True
                except OSError as exc:
                    ctx.note_error("suppression du HOME en nettoyage: %s" % exc)
        else:
            ctx.note_error("nettoyage : userdel échoué: %s" % stderr.strip())
    if ctx.driver_proc is not None and ctx.driver_proc.poll() is None:
        try:
            ctx.driver_proc.kill()
        except OSError:
            pass


def emit_summary(ctx: RunContext, verdict: str, code: int, extra: dict = None) -> None:
    summary = {
        "run_id": ctx.run_id,
        "account": ctx.account,
        "unit": ctx.unit,
        "verdict": verdict,
        "code": code,
        "evidence_dir": ctx.obs["cleanup"].get("evidence_dir"),
        "errors": ctx.obs["errors"],
    }
    if extra:
        summary.update(extra)
    print(json.dumps(summary, indent=2, sort_keys=True, ensure_ascii=False))


def probe_mode() -> int:
    """Sonde interne : tentation du verrou en non bloquant (preuve I06)."""
    try:
        fd = os.open(LOCK_PATH, os.O_RDWR)
    except OSError as exc:
        print(json.dumps({"probe": "error", "detail": str(exc)}))
        return ERROR_CODE
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        os.close(fd)
        print(json.dumps({"probe": "refused", "detail": "verrou détenu par un run en cours"}))
        return VERDICT_CODES["BLOCKED"]
    fcntl.flock(fd, fcntl.LOCK_UN)
    os.close(fd)
    print(json.dumps({"probe": "acquired", "detail": "verrou non détenu — anomalie"}))
    return 0


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if "--probe" in argv:
        return probe_mode()
    if argv:
        print(json.dumps({"error": "arguments non autorisés: %r (lanceur à arguments fixés)" % argv}))
        return ERROR_CODE

    sudo_user = os.environ.pop("SUDO_USER", "")
    sudo_uid = os.environ.pop("SUDO_UID", "")
    sudo_gid = os.environ.pop("SUDO_GID", "")

    if os.geteuid() != 0:
        print(json.dumps({"error": "ce lanceur s'exécute en root via sudo (euid %d)" % os.geteuid()}))
        return ERROR_CODE

    run_id = str(uuid.uuid4())
    ctx = RunContext(run_id)
    ctx.obs["context"] = {
        "os": "Linux",
        "kernel": "NOT ESTABLISHED",
        "runtime": "NOT ESTABLISHED",
        "interface": "sxag-c06-run (sudo, arguments fixés)",
        "repo_commit": "NOT ESTABLISHED",
        "repo_dirty": False,
        "repo_path": "NOT ESTABLISHED",
        "suite_version": SUITE_VERSION,
        "launcher_path": LAUNCHER_PATH,
        "launcher_sha256": "NOT ESTABLISHED",
        "sudoers_sha256": "NOT ESTABLISHED",
        "runtime_python": "NOT ESTABLISHED",
        "sudo_user": sudo_user or "NOT ESTABLISHED",
        "started_at": ctx.obs["started_at"],
        "finished_at": "NOT ESTABLISHED",
    }
    try:
        Path(STAGING_ROOT).mkdir(parents=True, exist_ok=True)
        os.chmod(STAGING_ROOT, 0o755)
        os.chown(STAGING_ROOT, 0, 0)
        ctx.run_dir.mkdir(parents=True, exist_ok=False)
        # 0711 : root y lit/écrit ; le compte éphémère y *traverse* (x pour
        # "other", sans r) pour atteindre code/ (0755) et scratch/ (0700 compte)
        # sans pouvoir lister le contenu root du répertoire d'échange.
        os.chmod(ctx.run_dir, 0o711)
    except OSError as exc:
        print(json.dumps({"error": "répertoire d'échange impossible: %s" % exc}))
        return ERROR_CODE

    record = None
    try:
        record = verify_install_record(ctx)
        ctx.obs["context"]["repo_path"] = record.get("repo_path", "NOT ESTABLISHED")
        ctx.obs["context"]["runtime_python"] = record.get("runtime_python", "NOT ESTABLISHED")
        ctx.obs["context"]["launcher_sha256"] = ctx.obs["install_record"]["launcher_sha256_actual"]
        ctx.obs["context"]["sudoers_sha256"] = ctx.obs["install_record"]["sudoers_sha256_actual"] or "NOT ESTABLISHED"
        kernel = Path("/proc/sys/kernel/osrelease")
        if kernel.exists():
            ctx.obs["context"]["kernel"] = kernel.read_text(encoding="utf-8").strip()
        runtime = record["runtime_python"]
        rc, stdout, _ = run_command([str(runtime), "--version"])
        if rc == 0:
            ctx.obs["context"]["runtime"] = stdout.strip()
        git_args = ["git", "-c", "safe.directory=%s" % record["repo_path"], "-C", record["repo_path"]]
        rc, stdout, _ = run_command(git_args + ["rev-parse", "HEAD"], timeout=30)
        if rc == 0:
            ctx.obs["context"]["repo_commit"] = stdout.strip()
            rc2, stdout2, _ = run_command(git_args + ["status", "--porcelain"], timeout=30)
            ctx.obs["context"]["repo_dirty"] = bool(stdout2.strip()) if rc2 == 0 else False

        sudoers_entry = stat_entry(Path(SUDOERS_PATH))
        ctx.obs["sudoers"] = {
            "fragment_path": SUDOERS_PATH,
            "uid": sudoers_entry["uid"],
            "gid": sudoers_entry["gid"],
            "mode": sudoers_entry["mode"],
            "is_file": sudoers_entry["is_file"],
            "is_symlink": sudoers_entry["is_symlink"],
            "rules": [],
            "visudo_check": False,
            "other_fragments": [],
            "other_fragments_mentioning_c06": [],
        }
        if Path(SUDOERS_PATH).is_file():
            with open(SUDOERS_PATH, "r", encoding="utf-8") as handle:
                content = handle.read()
            ctx.obs["sudoers"]["rules"] = [
                line.strip() for line in content.splitlines()
                if line.strip() and not line.strip().startswith("#")
            ]
            rc, _, _ = run_command(["visudo", "-c", "-f", SUDOERS_PATH])
            ctx.obs["sudoers"]["visudo_check"] = rc == 0
            sudoers_dir = Path("/etc/sudoers.d")
            if sudoers_dir.is_dir():
                others = []
                mentions = []
                for fragment in sorted(sudoers_dir.iterdir()):
                    if fragment.name == "sxag-c06" or not fragment.is_file():
                        continue
                    others.append(fragment.name)
                    try:
                        text = fragment.read_text(encoding="utf-8", errors="replace")
                    except OSError:
                        continue
                    if "sxag-c06" in text or "c06-" in text:
                        mentions.append(fragment.name)
                ctx.obs["sudoers"]["other_fragments"] = others
                ctx.obs["sudoers"]["other_fragments_mentioning_c06"] = mentions

        acquire_lock(ctx)
        ctx.flush()

        create_account(ctx)
        stage_code(ctx, record)
        launch_scope(ctx, record)
        collect_driver_evidence(ctx)
        audit_databases(ctx)
        delete_account(ctx)
        remove_staged_code(ctx)
        ctx.verdict_code = run_judge(ctx, record)
        evidence_dir = copy_evidence(ctx, record, sudo_uid, sudo_gid)
        verdict = {0: "PASS", 1: "FAIL", 2: "BLOCKED"}.get(ctx.verdict_code, "BLOCKED")
        finalize(ctx)
        emit_summary(ctx, verdict, ctx.verdict_code, {"evidence_path": str(evidence_dir)})
        return ctx.verdict_code
    except ConcurrentRunError as exc:
        ctx.note_error(str(exc))
        try:
            shutil.rmtree(ctx.run_dir)  # le second lancement ne laisse aucun artefact
        except OSError:
            pass
        emit_summary(ctx, "BLOCKED", VERDICT_CODES["BLOCKED"], {"second_launch": "refusée"})
        return VERDICT_CODES["BLOCKED"]
    except BaseException as exc:
        ctx.note_error("%s: %s" % (type(exc).__name__, exc))
        ctx.note_error(traceback.format_exc())
        cleanup_failed_run(ctx)
        preserve_failure_evidence(ctx, record, sudo_uid, sudo_gid)
        try:
            finalize(ctx)
        except (OSError, RuntimeError) as exc2:
            ctx.note_error("finalisation en erreur: %s" % exc2)
        emit_summary(ctx, "BLOCKED", VERDICT_CODES["BLOCKED"])
        return VERDICT_CODES["BLOCKED"]


if __name__ == "__main__":
    raise SystemExit(main())