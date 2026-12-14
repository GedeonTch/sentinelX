#!/usr/bin/env python3
"""sxag-c06-run — lanceur root installé du Lot 4B (validation C06 réelle).

Script autonome (bibliothèque standard seule) installé en
`/usr/local/sbin/sxag-c06-run` (0755 root:root) par
`sxag.harness.c06_linux.installer`. C'est l'unique voie d'élévation autorisée
pour la méthode de référence C8 §7.4 : arguments fixés, aucune autre règle
sudoers ne le remplace (IC-T12).

Orchestration (treize étapes, C8 §7.4 / plan C.2.2) :

1. vérification de l'enregistrement d'installation, de l'empreinte du lanceur
   et de la **chaîne de confiance** du runtime Python exécuté en root
   (interpréteur, venv, `/opt`, `/opt/sxag-c06`, juge de confiance : aucun lien
   symbolique, `root:root`, non inscriptible par un utilisateur) ;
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
8. barrière de suppression : preuve **positive** d'absence de processus — seul
   `cgroup.procs == []` fait foi ; `None`, chemin absent ou `ControlGroup` non
   vérifiable exigent une preuve indépendante de terminaison du scope systemd
   (`systemctl show` : `inactive`/`failed`/`not-found`). Sans preuve, le compte
   et le HOME sont conservés et le run est signalé `BLOCKED` (`userdel` n'est
   jamais exécuté) ;
9. observations définitives figées, puis juge final (`verify.py`, nonce
    éphémère par environnement) → verdict ; le manifeste couvre des octets qui
    ne seront plus modifiés ;
10. copie des preuves dans `sxag/evidence/lot-4b/<run_id>/` du dépôt,
    propriété rendue à l'utilisateur sudo, sans modification de contenu ;
11. suppression du répertoire d'échange, puis libération du verrou en dernier
    lieu, horodatée et consignée dans un journal root
    (`/run/sxag-c06/release-<run_id>.json`) — jamais réinjectée dans le bundle
    déjà scellé.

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
import re
import secrets
import shutil
import stat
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
# juge de confiance : code Python exécuté en root, installé root-owned par
# l'installeur et vérifié par empreinte avant chaque run. Le code du dépôt
# utilisateur n'est jamais exécuté en root.
TRUSTED_DIR = "/opt/sxag-c06/trusted"
TRUSTED_FILES = ("verify.py", "proof.py", "constants.py")
# runtime Python exécuté en root (interprète du juge de confiance) : lui aussi
# doit être inattaquable par un utilisateur non privilégié.
RUNTIME_ROOT = "/opt/sxag-c06"
RUNTIME_VENV = RUNTIME_ROOT + "/venv"
RUNTIME_PYTHON = RUNTIME_VENV + "/bin/python"
# chaîne des répertoires parents de /opt/sxag-c06/trusted : si l'un d'eux était
# inscriptible par un utilisateur, l'arbre de confiance ne le serait plus.
RUNTIME_PARENT_CHAIN = ("/opt", "/opt/sxag-c06")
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
# borne haute de l'enveloppe du driver (JSON signé) : refus au-delà, pour qu'un
# compte éphémère ne puisse pas faire écrire un volume arbitraire en root.
MAX_ENVELOPE_BYTES = 8 * 1024 * 1024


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


def runtime_trust_entry(path) -> dict:
    """Constat de confiance d'un chemin exécuté en root (interprète, venv, répertoire).

    Un interpréteur Python exécuté en root doit être inattaquable par un
    utilisateur non privilégié. On vérifie, avec `lstat` (jamais `stat`, qui
    suivrait un lien) :

    - existence effective (absent => non établi, fail-closed) ;
    - pas un lien symbolique (une redirection vers un arbre contrôlé par un
      utilisateur invaliderait toute la chaîne) ;
    - propriétaire `root:root` (uid 0, gid 0) ;
    - non inscriptible par groupe/autres (`mode & 0o022 == 0`).

    `expect` : `"file"` (régulier), `"dir"` ou `None` (les deux acceptés).
    """
    entry = {"path": str(path), "exists": False, "is_symlink": False, "ok": False,
             "uid": None, "gid": None, "mode": None, "reason": ""}
    try:
        info = os.lstat(path)
    except OSError as exc:
        entry["reason"] = "illisible: %s" % exc
        return entry
    entry["exists"] = True
    entry["is_symlink"] = stat.S_ISLNK(info.st_mode)
    entry["uid"] = info.st_uid
    entry["gid"] = info.st_gid
    entry["mode"] = oct(info.st_mode & 0o777)
    if entry["is_symlink"]:
        entry["reason"] = "lien symbolique refusé"
        return entry
    if info.st_uid != 0 or info.st_gid != 0:
        entry["reason"] = "propriétaire non-root (%s:%s)" % (info.st_uid, info.st_gid)
        return entry
    if info.st_mode & 0o022:
        entry["reason"] = "inscriptible par groupe/autres (mode %s)" % entry["mode"]
        return entry
    entry["ok"] = True
    return entry


def runtime_trust_report(paths) -> dict:
    """Rapport de confiance agrégé de la chaîne runtime exécutée en root.

    `all_ok` est vrai seulement si **chaque** chemin passe `runtime_trust_entry`.
    Tout doute (lien, propriétaire, mode, absence) rend le runtime non fiable :
    le lanceur refuse (fail-closed) plutôt que d'exécuter un interpréteur non
    vérifié en root.
    """
    entries = [runtime_trust_entry(path) for path in paths]
    return {"paths": entries, "all_ok": all(entry["ok"] for entry in entries)}


def runtime_trust_paths(runtime_python=None, runtime_venv=None, trusted_dir=None) -> list:
    """Chemins du runtime Python exécuté en root + chaîne parente (dédupliqués).

    Comprend l'interpréteur, le venv, les répertoires parents de
    `/opt/sxag-c06/trusted` et le répertoire du juge de confiance lui-même.
    """
    raw = list(RUNTIME_PARENT_CHAIN)
    raw.append(RUNTIME_ROOT)
    if runtime_venv:
        raw.append(runtime_venv)
    if runtime_python:
        raw.append(runtime_python)
    if trusted_dir:
        raw.append(trusted_dir)
    seen, unique = set(), []
    for item in raw:
        key = str(item)
        if key not in seen:
            seen.add(key)
            unique.append(item)
    return unique


def venv_tree_trust(venv, python_rel="bin/python") -> dict:
    """Vérification RÉCURSIVE de tout l'arbre du venv exécuté en root.

    Autonome (bibliothèque standard seule — le lanceur installé ne dépend d'aucun
    import depuis le dépôt utilisateur). Chaque entrée de l'arbre (racine
    comprise, `site-packages` inclus) est examinée avec `os.lstat` — jamais
    `os.stat`, qui suivrait un lien — et `os.walk(followlinks=False)` ne descend
    jamais dans un lien :

    - aucun lien symbolique (où que ce soit, y compris `bin/python`) ;
    - aucun fichier spécial (fifo, socket, périphérique) ;
    - tout fichier/répertoire possédé par `root:root` ;
    - aucun droit d'écriture pour groupe ou autres (`mode & 0o022 == 0`) ;
    - l'interpréteur `bin/python` est un fichier régulier ET exécutable.

    Retourne `{venv, all_ok, bad[], files, dirs, links, specials}`. Le moindre
    doute rend `all_ok` faux (fail-closed) : un composant Python modifiable par
    un utilisateur non privilégié ne doit jamais être exécuté en root.
    """
    venv = Path(venv)
    bad = []
    counters = {"files": 0, "dirs": 0, "links": 0, "specials": 0}

    def check_entry(path: Path) -> None:
        try:
            info = os.lstat(path)
        except OSError as exc:
            bad.append({"path": str(path), "ok": False, "reason": "illisible: %s" % exc})
            return
        mode = info.st_mode
        if stat.S_ISLNK(mode):
            counters["links"] += 1
            bad.append({"path": str(path), "ok": False, "reason": "lien symbolique refusé"})
            return
        if stat.S_ISDIR(mode):
            counters["dirs"] += 1
        elif stat.S_ISREG(mode):
            counters["files"] += 1
        else:
            counters["specials"] += 1
            bad.append({"path": str(path), "ok": False, "reason": "fichier spécial refusé"})
            return
        if info.st_uid != 0 or info.st_gid != 0:
            bad.append({"path": str(path), "ok": False,
                        "reason": "propriétaire non-root (%s:%s)" % (info.st_uid, info.st_gid)})
            return
        if mode & 0o022:
            bad.append({"path": str(path), "ok": False,
                        "reason": "inscriptible par groupe/autres (mode %s)" % oct(mode & 0o777)})
            return

    check_entry(venv)
    for dirpath, dirnames, filenames in os.walk(venv, followlinks=False):
        for name in dirnames:
            check_entry(Path(dirpath) / name)
        for name in filenames:
            check_entry(Path(dirpath) / name)
    py = venv / python_rel
    try:
        info = os.lstat(py)
        if stat.S_ISLNK(info.st_mode):
            bad.append({"path": str(py), "ok": False, "reason": "interpréteur = lien symbolique"})
        elif not stat.S_ISREG(info.st_mode):
            bad.append({"path": str(py), "ok": False, "reason": "interpréteur non régulier"})
        elif not (info.st_mode & 0o111):
            bad.append({"path": str(py), "ok": False, "reason": "interpréteur non exécutable"})
    except OSError as exc:
        bad.append({"path": str(py), "ok": False, "reason": "interpréteur illisible: %s" % exc})
    return {"venv": str(venv), "all_ok": not bad, "bad": bad, **counters}


def read_git_head_commit(repo_path: Path):
    """Lit le SHA du HEAD directement depuis les métadonnées `.git` (sans git).

    Évite toute commande `git` exécutée en root (risque de hook ou de `fsmonitor`
    déclenché depuis la configuration utilisateur). Lecture de fichiers seule :
    aucune exécution de code. Gère :

    - `.git` répertoire (dépôt normal) ou fichier `gitdir:` (worktree/sous-module) ;
    - `commondir` des worktrees (refs/packed-refs partagés avec le dépôt principal) ;
    - HEAD en référé (`ref: refs/heads/X`) ou détaché (SHA brut) ;
    - `refs/heads/X` puis `packed-refs` en repli.

    Retourne le SHA (40 ou 64 hex, minuscules) ou `None` si non établi. Un `.git`
    lien symbolique ou une réf échappant sous `refs/` sont refusés (prudence).
    """
    try:
        git_dir = repo_path / ".git"
        if git_dir.is_symlink():
            return None  # .git lien symbolique : refusé (prudence)
        if git_dir.is_file():
            text = git_dir.read_text(encoding="utf-8", errors="replace").strip()
            if not text.startswith("gitdir:"):
                return None
            target = Path(text[len("gitdir:"):].strip())
            git_dir = target if target.is_absolute() else (repo_path / target).resolve()
        # worktree : refs/packed-refs peuvent vivre dans le répertoire commun
        common_dir = git_dir
        commondir_file = git_dir / "commondir"
        if commondir_file.is_file() and not commondir_file.is_symlink():
            cd = commondir_file.read_text(encoding="utf-8", errors="replace").strip()
            if cd:
                cand = Path(cd)
                common_dir = cand if cand.is_absolute() else (git_dir / cd).resolve()
        head = git_dir / "HEAD"
        if not head.is_file() or head.is_symlink():
            return None
        head_text = head.read_text(encoding="utf-8", errors="replace").strip()
        sha = None
        if head_text.startswith("ref:"):
            ref = head_text[len("ref:"):].strip()
            if not ref.startswith("refs/") or ".." in ref:
                return None  # réf malformée ou traversée : refusée
            for base in (git_dir, common_dir):
                ref_file = base / ref
                if ref_file.is_file() and not ref_file.is_symlink():
                    sha = ref_file.read_text(encoding="utf-8", errors="replace").strip()
                    break
            if sha is None:
                for base in (git_dir, common_dir):
                    packed = base / "packed-refs"
                    if packed.is_file() and not packed.is_symlink():
                        for line in packed.read_text(encoding="utf-8", errors="replace").splitlines():
                            line = line.strip()
                            if not line or line.startswith("#") or line.startswith("^"):
                                continue
                            parts = line.split()
                            if len(parts) == 2 and parts[1] == ref:
                                sha = parts[0]
                                break
                    if sha:
                        break
        else:
            sha = head_text  # HEAD détaché
        if sha and (re.fullmatch(r"[0-9a-fA-F]{40}", sha) or re.fullmatch(r"[0-9a-fA-F]{64}", sha)):
            return sha.lower()
        return None
    except (OSError, ValueError):
        return None


def run_command(args, timeout=60):
    """Exécute une commande en capturant la sortie. Retourne (rc, stdout, stderr)."""
    try:
        proc = subprocess.run(args, capture_output=True, text=True, timeout=timeout)
        return proc.returncode, proc.stdout, proc.stderr
    except subprocess.TimeoutExpired:
        return 124, "", "timeout: %s" % (args,)
    except OSError as exc:
        return 127, "", str(exc)


def determine_repo_dirty(repo_path: Path, sudo_user: str):
    """Détermine l'état dirty du dépôt **sans jamais exécuter git en root**.

    Risque évité : une commande `git` exécutée en root lit la configuration du
    dépôt (`.git/config`) et peut déclencher `core.fsmonitor` (démarrage d'un
    démon) ou `core.hooksPath` avec les privilèges de root. On exécute donc
    `git status --porcelain` en **non-root**, via `runuser`, avec :

    - l'identité la moins privilégiée disponible : l'utilisateur invoquant
      (`SUDO_USER`) sinon le propriétaire du dépôt (si non-root) ;
    - un environnement assaini (`env -i`, `HOME=/nonexistent`,
      `GIT_CONFIG_NOSYSTEM=1`) : ni configuration globale ni système n'influence
      le relevé (déterministe) ;
    - `core.fsmonitor=` et `core.hooksPath=` neutralisés par `-c` (priorité la
      plus haute), `--no-optional-locks` (pas d'écriture d'index).

    Retourne `(dirty: bool | None, method: str)`. `None` => état non établi
    (aucune identité non-root disponible, runuser/git absent) : l'appelant
    consigne alors une limitation explicite plutôt que d'affirmer faux.
    """
    # résolution d'une identité non-root à utiliser pour git
    run_user = None
    if sudo_user:
        run_user = sudo_user
    else:
        try:
            owner_uid = os.stat(repo_path).st_uid
            if owner_uid != 0:
                run_user = pwd.getpwuid(owner_uid).pw_name
        except (OSError, KeyError):
            run_user = None
    if not run_user:
        return None, "non établi : aucune identité non-root disponible (SUDO_USER absent, dépôt root)"
    git_env = [
        "runuser", "-u", run_user, "--",
        "env", "-i",
        "PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin",
        "HOME=/nonexistent",
        "GIT_CONFIG_NOSYSTEM=1",
        "git", "-C", str(repo_path),
        "-c", "core.fsmonitor=", "-c", "core.hooksPath=",
        "--no-optional-locks", "status", "--porcelain",
    ]
    rc, stdout, stderr = run_command(git_env, timeout=30)
    method = "git status --porcelain exécuté en non-root via runuser (user=%s, env assaini)" % run_user
    if rc != 0:
        return None, "non établi : %s (rc=%s, %s)" % (method, rc, stderr.strip()[:200])
    return bool(stdout.strip()), method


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
    """Étape 0 : enregistrement root + empreinte du lanceur + juge de confiance.

    Le juge de confiance (`verify.py`/`proof.py`/`constants.py` sous
    `TRUSTED_DIR`) est le seul code Python exécuté en root à chaque run : son
    code est installé root-owned par l'installeur, son empreinte est revérifiée
    ici **avant** tout run, et le juge exécuté est exclusivement celui-ci (jamais
    le code du dépôt utilisateur, qui pourrait être modifié après installation).
    """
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

    # Juge de confiance : root-owned, non inscriptible par un non-root, empreintes
    # conformes à l'enregistrement. Toute anomalie est fail-closed (BLOCKED).
    trusted_dir = Path(record.get("trusted_dir") or TRUSTED_DIR)
    trusted_expected = record.get("trusted_sha256", {})
    trusted_obs = {"dir": str(trusted_dir), "files": {}, "all_ok": False}
    trusted_ok = isinstance(trusted_expected, dict) and bool(trusted_expected)
    if trusted_dir.is_symlink() or not trusted_dir.is_dir():
        trusted_ok = False
    else:
        try:
            dir_info = os.lstat(trusted_dir)
            trusted_obs["dir_uid"] = dir_info.st_uid
            trusted_obs["dir_gid"] = dir_info.st_gid
            trusted_obs["dir_mode"] = oct(dir_info.st_mode & 0o777)
            if dir_info.st_uid != 0 or dir_info.st_gid != 0:
                trusted_ok = False
        except OSError:
            trusted_ok = False
        for name in TRUSTED_FILES:
            fpath = trusted_dir / name
            entry = {
                "path": str(fpath),
                "exists": fpath.is_file(),
                "is_symlink": fpath.is_symlink(),
                "uid": None, "gid": None, "mode": None,
                "sha256_expected": trusted_expected.get(name, ""),
                "sha256_actual": None,
                "match": False,
                "ok": False,
            }
            if entry["exists"] and not entry["is_symlink"]:
                try:
                    info = os.lstat(fpath)
                    entry["uid"] = info.st_uid
                    entry["gid"] = info.st_gid
                    entry["mode"] = oct(info.st_mode & 0o777)
                    if stat.S_ISREG(info.st_mode):
                        entry["sha256_actual"] = sha256_file(fpath)
                        entry["match"] = (bool(entry["sha256_expected"])
                                          and entry["sha256_actual"] == entry["sha256_expected"])
                    nonroot_writable = bool(info.st_mode & 0o022)
                    entry["ok"] = (entry["uid"] == 0 and entry["gid"] == 0
                                   and not nonroot_writable and entry["match"]
                                   and stat.S_ISREG(info.st_mode))
                except OSError:
                    entry["ok"] = False
            trusted_obs["files"][name] = entry
            if not entry["ok"]:
                trusted_ok = False
    trusted_obs["all_ok"] = trusted_ok

    ctx.obs["install_record"] = {
        "path": str(record_path),
        "exists": True,
        "launcher_sha256_expected": expected,
        "launcher_sha256_actual": actual,
        "match": bool(expected) and actual == expected,
        "sudoers_sha256_expected": sudoers_expected,
        "sudoers_sha256_actual": sudoers_actual,
        "sudoers_match": bool(sudoers_expected) and sudoers_actual == sudoers_expected,
        "trusted": trusted_obs,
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
    if not trusted_ok:
        raise RuntimeError("juge de confiance root-owned non établi (voir install_record.trusted): %s"
                           % trusted_dir)
    # Runtime Python exécuté en root (interprète du juge) : confiance complète —
    # chaîne des répertoires parents (interpréteur, venv, /opt, /opt/sxag-c06,
    # /opt/sxag-c06/trusted) ET arbre récursif entier du venv (site-packages
    # inclus). Aucun lien symbolique, aucun fichier spécial, tout root:root, aucun
    # droit d'écriture groupe/autres, interpréteur régulier et exécutable : sans
    # cela, un composant Python modifiable par un utilisateur non privilégié
    # pourrait être exécuté en root (substitution de l'interpréteur, injection de
    # modules depuis site-packages, LD_PRELOAD…).
    runtime_python = record.get("runtime_python", "")
    runtime_venv = record.get("runtime_venv", "") or RUNTIME_VENV
    runtime_paths = runtime_trust_paths(
        runtime_python=runtime_python, runtime_venv=runtime_venv, trusted_dir=trusted_dir)
    runtime_trust = runtime_trust_report(runtime_paths)
    venv_trust = venv_tree_trust(runtime_venv)
    ctx.obs["install_record"]["runtime_trust"] = runtime_trust
    ctx.obs["install_record"]["venv_tree_trust"] = venv_trust
    if not runtime_trust["all_ok"] or not venv_trust["all_ok"]:
        bad_chain = [entry["path"] for entry in runtime_trust["paths"] if not entry["ok"]]
        bad_venv = ["%s (%s)" % (b["path"], b["reason"]) for b in venv_trust["bad"][:5]]
        raise RuntimeError(
            "runtime Python non fiable (chaîne: %s ; arbre venv: %s) — voir "
            "install_record.runtime_trust / venv_tree_trust"
            % (", ".join(bad_chain) or "ok", ", ".join(bad_venv) or "ok"))
    if not runtime_python or not os.access(runtime_python, os.X_OK):
        raise RuntimeError("runtime python du run non exécutable: %r" % (runtime_python,))
    repo_path = Path(record.get("repo_path", ""))
    package_dir = repo_path / REPO_PACKAGE_DIR
    for name in DRIVER_FILES:
        if not (package_dir / name).is_file():
            raise RuntimeError("fichier du harnais absent du dépôt: %s" % (package_dir / name))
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


def _staged_name_ignored(name: str) -> bool:
    """Fichiers de cache Python exclus du code étapé."""
    return name == "__pycache__" or name.endswith(".pyc")


def safe_copy_file(src: Path, dst: Path) -> None:
    """Copie un fichier du dépôt vers le code étapé en refusant liens/spéciaux.

    L'arborescence du dépôt appartient à l'utilisateur (non-root) : un lien
    symbolique pointant hors du dépôt ne doit jamais être suivi par une copie
    effectuée en root (le contenu lu serait exposé au code étapé et au manifeste).
    `lstat` + `os.open(O_NOFOLLOW)` + `fstat` : seuls les fichiers réguliers, dont
    l'inode lu après ouverture correspond à celui staté, sont copiés. La
    destination est créée de façon exclusive (`O_EXCL|O_NOFOLLOW`) — jamais un lien
    ou un fichier préexistant contrôlé.
    """
    try:
        info = os.lstat(src)
    except OSError as exc:
        raise RuntimeError("fichier du dépôt illisible: %s" % src) from exc
    if not stat.S_ISREG(info.st_mode):
        raise RuntimeError("entrée du dépôt non régulière refusée (lien symbolique/spécial): %s" % src)
    ino = (info.st_ino, info.st_dev)
    fd = os.open(src, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    try:
        fd_info = os.fstat(fd)
        if not stat.S_ISREG(fd_info.st_mode) or (fd_info.st_ino, fd_info.st_dev) != ino:
            raise RuntimeError("fichier du dépôt modifié pendant la copie: %s" % src)
        out_fd = os.open(dst, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o644)
        try:
            while True:
                chunk = os.read(fd, 65536)
                if not chunk:
                    break
                os.write(out_fd, chunk)
        finally:
            os.close(out_fd)
    finally:
        os.close(fd)


def safe_copy_tree(src: Path, dst: Path) -> int:
    """Copie récursive du dépôt refusant liens symboliques et fichiers spéciaux.

    La **racine** elle-même est vérifiée avec `lstat` : un répertoire de paquet
    qui serait un lien symbolique (ou un chemin redirigeant hors du dépôt attendu)
    est refusé avant toute lecture. Même règle pour chaque entrée et chaque
    sous-répertoire (récursion). Remplace `shutil.copytree` (qui suit les liens
    par défaut) pour que le code étapé en root ne puisse jamais contenir le
    contenu d'un lien pointant hors du dépôt. Retourne le nombre de fichiers
    copiés.
    """
    count = 0
    # racine source : un paquet entier peut être un lien vers l'extérieur.
    try:
        root_info = os.lstat(src)
    except OSError as exc:
        raise RuntimeError("source du dépôt illisible: %s" % src) from exc
    if stat.S_ISLNK(root_info.st_mode):
        raise RuntimeError("répertoire source du dépôt en lien symbolique refusé: %s" % src)
    if not stat.S_ISDIR(root_info.st_mode):
        raise RuntimeError("source du dépôt non répertoire refusée: %s" % src)
    dst.mkdir(parents=True, exist_ok=True)
    os.chmod(dst, 0o755)
    for entry in sorted(src.iterdir()):
        if _staged_name_ignored(entry.name):
            continue
        info = os.lstat(entry)
        if stat.S_ISLNK(info.st_mode):
            raise RuntimeError("lien symbolique du dépôt refusé: %s" % entry)
        if stat.S_ISDIR(info.st_mode):
            count += safe_copy_tree(entry, dst / entry.name)
        elif stat.S_ISREG(info.st_mode):
            safe_copy_file(entry, dst / entry.name)
            count += 1
        else:
            raise RuntimeError("entrée spéciale du dépôt refusée: %s" % entry)
    return count


def stage_code(ctx: RunContext, record: dict) -> None:
    """Étape 4 : étape du code SentinelX + scripts du harnais (root, 0755)."""
    repo_path = Path(record["repo_path"])
    package_dir = repo_path / REPO_PACKAGE_DIR
    ctx.code_dir.mkdir(parents=True, exist_ok=True)
    os.chmod(ctx.code_dir, 0o755)
    os.chown(ctx.code_dir, 0, 0)
    # Copie sûre : les paquets du dépôt sont copiés en refusant liens symboliques
    # et fichiers spéciaux (un lien pointant hors du dépôt ne doit jamais être
    # suivi par une copie effectuée en root).
    for package in STAGED_PACKAGES:
        source = repo_path / package
        if not source.is_dir():
            raise RuntimeError("paquet du dépôt absent: %s" % source)
        safe_copy_tree(source, ctx.code_dir / package)
    for name in DRIVER_FILES:
        safe_copy_file(package_dir / name, ctx.code_dir / name)
    manifest = {"files": {}}
    for path in sorted(ctx.code_dir.rglob("*")):
        if path.is_file() and not path.is_symlink():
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


def capture_cgls_during(cgroup: dict, cgroup_path: Path, procs, now: float,
                        last_cgls: float) -> float:
    """Relevé `systemd-cgls` pendant que le scope est peuplé (I07).

    Le premier relevé est pris **dès qu'un processus du driver est réellement
    observé** dans `cgroup.procs`, sans attendre l'intervalle périodique : un
    driver court peut terminer avant le premier créneau de 5 s (défaut révélé
    par la validation réelle du 2026-12-13, incident 5). Les relevés suivants
    restent périodiques (`CGLS_INTERVAL_SECONDS`) tant que le groupe est peuplé.

    Un groupe vide n'est jamais converti en relevé : aucune preuve n'est
    fabriquée après la fin du driver. Retourne le nouvel horodatage de référence
    (monotonic) pour l'intervalle périodique.
    """
    if not procs:
        return last_cgls
    first = not isinstance(cgroup.get("cgls_during"), str) or not cgroup["cgls_during"].strip()
    if not first and (now - last_cgls) < CGLS_INTERVAL_SECONDS:
        return last_cgls
    cgroup["cgls_during"] = cgls_snapshot(cgroup_path)
    cgroup["cgls_during_at"] = utcnow()
    cgroup["cgls_during_trigger"] = "process-observed" if first else "periodic"
    cgroup["cgls_during_procs"] = list(procs)
    return now


def scope_properties(unit: str):
    """Propriétés Delegate/ControlGroup du scope (repris jusqu'à stabilisation).

    `ControlGroup` est la source autoritaire du chemin sysfs réel : un scope
    système appartient par défaut à `system.slice` (et non à la racine du cgroup
    v2). On attend que `ControlGroup` soit établi (valeur autre que `/`) pour que
    le lanceur n'ait jamais à deviner le chemin.
    """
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
        cg = props.get("ControlGroup")
        if props.get("Delegate") is not None and cg and cg != "/":
            return props
        time.sleep(0.2)
    return props


def cgroup_sysfs_path(control_group):
    """Chemin sysfs réel dérivé d'une valeur `ControlGroup` vérifiable, sinon None.

    Source autoritaire : `ControlGroup` (via `systemctl show`), jamais deviné. Un
    scope système appartient par défaut à `system.slice` (pas à la racine du
    cgroup v2). Une valeur non vérifiable (absente, `/`, n'commençant pas par `/`)
    => `None` : le chemin n'est pas établi et l'appelant ne doit PAS lire de
    `cgroup.procs` ni produire un verdict d'isolation sur un chemin supposé.
    """
    if not isinstance(control_group, str):
        return None
    if not control_group.startswith("/") or control_group == "/":
        return None
    return Path("/sys/fs/cgroup") / control_group.lstrip("/")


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
    # PAS de --pipe : systemd 255 le refuse en mode --scope ("--pty/--pipe is
    # not compatible in timer or --scope mode", défaut révélé par la validation
    # réelle du 2026-12-13). La capture des sorties du driver reste assurée par
    # le mécanisme existant : stdout=Popen redirigé vers driver.log, stderr
    # fusionné dans stdout (subprocess.Popen ci-dessous).
    cmd += [record["runtime_python"], str(ctx.code_dir / "driver.py")]

    cgroup = ctx.obs["cgroup"]
    cgroup.update({
        "unit": ctx.unit,
        "sysfs_path": None,
        "delegate": None,
        "control_group": None,
        "control_group_verified": False,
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

    # Le chemin cgroup réel est obtenu depuis ControlGroup (systemctl show), jamais
    # deviné : un scope système appartient par défaut à system.slice, pas à la racine
    # du cgroup v2. Un chemin non vérifiable => control_group_verified False => I07
    # BLOCKED (aucun verdict PASS sur un chemin cgroup non établi).
    props = scope_properties(ctx.unit)
    control_group = props.get("ControlGroup")
    cgroup["delegate"] = props.get("Delegate")
    cgroup["control_group"] = control_group
    sysfs = cgroup_sysfs_path(control_group)
    verified = sysfs is not None
    cgroup["control_group_verified"] = verified
    if verified:
        cgroup["sysfs_path"] = str(sysfs)
        # /proc/PID/cgroup rend "0::/system.slice/c06-….scope" (cgroup v2, slash
        # initial conservé) : la valeur que le driver et les scans UID doivent présenter.
        cgroup["expected_cgroup_path"] = "0::" + control_group
    else:
        ctx.note_error("ControlGroup du scope %s non vérifiable (%r) — chemin sysfs non établi"
                       % (ctx.unit, control_group))

    if sysfs is not None:
        deadline = time.monotonic() + CGROUP_WAIT_SECONDS
        while not sysfs.exists() and time.monotonic() < deadline:
            if proc.poll() is not None and not sysfs.exists():
                break
            time.sleep(0.1)
        cgroup["sysfs_existed"] = sysfs.exists()
        if cgroup["sysfs_existed"]:
            cgroup["procs_start"] = read_cgroup_procs(sysfs)
            cgroup["cgls_start"] = cgls_snapshot(sysfs)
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
        procs = read_cgroup_procs(sysfs) if (sysfs is not None and sysfs.exists()) else None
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
            # Relevé immédiat au premier processus observé, puis périodique.
            last_cgls = capture_cgls_during(cgroup, sysfs, procs, now, last_cgls)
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

    if sysfs is not None and sysfs.exists():
        cgroup["procs_end"] = read_cgroup_procs(sysfs)
    else:
        cgroup["procs_end"] = []
    cgroup["cgls_end"] = cgls_snapshot(sysfs) if sysfs is not None else "chemin sysfs non établi"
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


def scope_finished(unit: str):
    """Preuve indépendante que le scope systemd est terminé (cgroup disparu).

    Quand `cgroup.procs` n'est plus lisible (chemin sysfs absent après collecte
    systemd), une preuve indépendante et fiable est exigée avant toute
    suppression de compte :

    - `LoadState=not-found` — l'unité a été supprimée : aucun processus ne peut y
      être attaché ;
    - `ActiveState=inactive` / `failed` — tous les processus du scope sont arrêtés.

    Tout autre état — `active`, `activating`, `reloading`, valeur inattendue,
    réponse inexploitable ou commande en échec — est traité comme **non terminé**
    (fail-closed). Un état inconnu n'est jamais une preuve d'absence.
    """
    if not unit:
        return False, "unité non établie : aucune preuve de terminaison"
    # SANS --value : la sortie est lue sous la forme `Propriété=valeur` et
    # interprétée par NOM, jamais par position — systemd 255 peut retourner les
    # propriétés dans un ordre différent de l'ordre demandé (défaut révélé par
    # la validation réelle du 2026-12-13 : un scope terminé était déclaré
    # inconnu, bloquant la barrière de suppression sur un faux positif).
    rc, stdout, stderr = run_command(
        ["systemctl", "show", unit, "-p", "ActiveState", "-p", "LoadState"],
        timeout=20)
    if rc != 0:
        return False, "systemctl show échoué (rc=%s): %s" % (rc, stderr.strip()[:200])
    props = {}
    for line in stdout.splitlines():
        line = line.strip()
        if not line or "=" not in line:
            continue
        name, _, value = line.partition("=")
        name = name.strip()
        if name not in ("ActiveState", "LoadState"):
            continue
        if name in props:
            return False, "propriété dupliquée dans la réponse systemctl: %s" % name
        props[name] = value.strip().lower()
    if "ActiveState" not in props or "LoadState" not in props:
        return False, "réponse systemctl incomplète: %r" % stdout[:200]
    loaded = props["LoadState"]
    active = props["ActiveState"]
    if loaded == "not-found":
        return True, "LoadState=not-found (scope supprimé)"
    if active in ("activating", "active", "reloading"):
        return False, "ActiveState=%s (scope non terminé)" % active
    if active in ("inactive", "failed"):
        return True, "ActiveState=%s" % active
    return False, "ActiveState=%r inattendu" % active


def deletion_barrier(ctx: RunContext) -> dict:
    """Barrière de suppression : preuve positive d'absence de processus avant userdel.

    Règle stricte : **seul `cgroup.procs == []`** prouve que le cgroup est vide.
    `None` (lecture impossible), un chemin absent ou un `ControlGroup` non
    vérifiable ne prouvent **rien** : un état inconnu n'est jamais traité comme
    une preuve d'absence de processus. Dans ces cas, une preuve indépendante et
    fiable est exigée (le scope systemd terminé ou supprimé, cf.
    `scope_finished`) ; sans elle, `ok=False` — le compte temporaire et son HOME
    sont **conservés**, `userdel` n'est jamais exécuté et l'échec est consigné
    (verdict `BLOCKED`).

    Supprimer un compte dont des processus tournent encore laisserait des
    processus orphelins sans compte, ce qui serait pire qu'un compte conservé.

    Retourne `{ok, cgroup_procs, uid_processes, detail, scope_finished}`.
    """
    result = {"ok": False, "cgroup_procs": None, "uid_processes": [],
              "detail": "", "scope_finished": None}
    uid = ctx.account_uid
    # 0) l'identité du compte doit être établie : sans elle, aucune preuve n'est
    #    possible (pas de scan UID, pas de corrélation au scope).
    if uid is None or uid < 0:
        result["detail"] = ("UID du compte non établi : aucune preuve d'absence "
                            "de processus (FAIL-CLOSED)")
        return result
    cgroup = ctx.obs.get("cgroup", {}) if isinstance(ctx.obs.get("cgroup"), dict) else {}
    cg = cgroup.get("control_group")
    sysfs = cgroup_sysfs_path(cg)
    scope_evidence = None
    if sysfs is None:
        # ControlGroup absent/invalide : aucune corrélation possible avec un
        # scope, donc aucune preuve de cgroup. Fail-closed.
        result["detail"] = ("ControlGroup non vérifiable (%r) : aucune preuve "
                            "d'absence de processus (FAIL-CLOSED)" % (cg,))
        return result
    if not sysfs.exists():
        # cgroup disparu (collecté par systemd) : preuve indépendante exigée.
        scope_evidence = "chemin sysfs absent (%s)" % sysfs
    else:
        procs = read_cgroup_procs(sysfs)
        if procs is None:
            # Lecture impossible : None n'est PAS une preuve d'absence.
            result["detail"] = ("lecture de cgroup.procs impossible (%s) : absence "
                                "de processus NON établie (FAIL-CLOSED)" % sysfs)
            return result
        result["cgroup_procs"] = procs
        if procs:
            result["detail"] = "cgroup.procs non vide: %r" % (procs,)
            return result
        # procs == [] : preuve directe et suffisante que le cgroup est vide.
    if scope_evidence is not None:
        finished, detail = scope_finished(ctx.unit)
        result["scope_finished"] = finished
        if not finished:
            result["detail"] = ("%s et scope non prouvé terminé : %s (FAIL-CLOSED)"
                                % (scope_evidence, detail))
            return result
        result["scope_finished_detail"] = detail
        result["cgroup_procs"] = []
    # scan UID frais : aucun processus possédant l'UID éphémère
    entries = uid_processes(uid)
    result["uid_processes"] = entries
    if entries:
        result["detail"] = "processus résiduels du UID %d: %r" % (uid, entries)
        return result
    result["ok"] = True
    result["detail"] = ("barrière franchie : cgroup.procs vide"
                        + (" et scope prouvé terminé" if scope_evidence else "")
                        + ", aucun processus du UID")
    return result


def delete_account(ctx: RunContext) -> None:
    """Étape 9 : barrière de suppression puis suppression du compte et du HOME.

    `userdel` n'est exécuté que si la barrière est franchie (`cgroup.procs` vide et
    aucun processus du UID éphémère). Si des processus subsistent, le compte et le
    HOME sont **conservés** et l'erreur est consignée (le juge → BLOCKED).
    """
    account = ctx.account
    barrier = deletion_barrier(ctx)
    ctx.obs["account"]["deletion_barrier"] = barrier
    if not barrier["ok"]:
        raise RuntimeError("barrière de suppression non franchie : %s" % barrier["detail"])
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
    à la racine du répertoire d'échange. root copie l'enveloppe **en ne lisant que
    des octets provenants d'un descripteur vérifié** :

    - `lstat` sur la source : lien symbolique refusé (le compte pourrait poser un
      lien pointant hors du scratch) ;
    - `os.open(O_NOFOLLOW|O_CLOEXEC)` : ouverture atomique sans suivre les liens
      (résiste à l'échange TOCTOU entre le lstat et l'ouverture) ;
    - `fstat` sur le descripteur : fichier régulier et inode identique au lstat ;
    - propriétaire = UID du compte, non inscriptible par groupe/autres, taille
      bornée (`0 < taille <= MAX_ENVELOPE_BYTES`) ;
    - copie des octets lus depuis ce seul descripteur ;
    - destination créée de façon exclusive (`O_CREAT|O_EXCL|O_NOFOLLOW`) — jamais
      un lien ou un fichier préexistant contrôlé.

    Fail-closed : toute anomalie (lien, propriétaire, mode, taille, inode,
    destination) ou enveloppe absente → rien n'est copié, erreur consignée, le
    juge la signalera → `BLOCKED`. Aucune preuve manquante ou douteuse n'est
    convertie en succès.
    """
    src = ctx.scratch_dir / "driver-evidence.json"
    dst = ctx.run_dir / "driver-evidence.json"
    obs = ctx.obs["cleanup"]
    obs["driver_evidence_collected"] = False
    dst_created = False
    try:
        # le scratch doit être un vrai répertoire propriété du compte
        scratch_info = os.lstat(ctx.scratch_dir)
        if not stat.S_ISDIR(scratch_info.st_mode):
            raise RuntimeError("scratch non-dirigible: %s" % ctx.scratch_dir)
        if ctx.account_uid is not None and scratch_info.st_uid != ctx.account_uid:
            raise RuntimeError("scratch non propriété du compte: %s" % ctx.scratch_dir)
        try:
            info = os.lstat(src)
        except FileNotFoundError:
            ctx.note_error("enveloppe du driver absente de scratch: %s" % src)
            info = None
        if info is not None:
            if stat.S_ISLNK(info.st_mode):
                raise RuntimeError("enveloppe du driver = lien symbolique refusé: %s" % src)
            if not stat.S_ISREG(info.st_mode):
                raise RuntimeError("enveloppe du driver non régulière: %s" % src)
            if ctx.account_uid is not None and info.st_uid != ctx.account_uid:
                raise RuntimeError("enveloppe du driver non propriété du compte (uid %s): %s"
                                   % (info.st_uid, src))
            if info.st_mode & 0o022:
                raise RuntimeError("enveloppe du driver inscriptible par groupe/autres (mode %s): %s"
                                   % (oct(info.st_mode & 0o777), src))
            if not (0 < info.st_size <= MAX_ENVELOPE_BYTES):
                raise RuntimeError("taille d'enveloppe hors bornes (%d): %s" % (info.st_size, src))
            ino = (info.st_ino, info.st_dev)
            fd = os.open(src, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
            try:
                fd_info = os.fstat(fd)
                if not stat.S_ISREG(fd_info.st_mode) or (fd_info.st_ino, fd_info.st_dev) != ino:
                    raise RuntimeError("enveloppe du driver échangée pendant l'ouverture: %s" % src)
                out_fd = os.open(dst, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o644)
                dst_created = True
                try:
                    copied = 0
                    while True:
                        chunk = os.read(fd, 65536)
                        if not chunk:
                            break
                        copied += len(chunk)
                        if copied > MAX_ENVELOPE_BYTES:
                            raise RuntimeError("enveloppe du driver trop volumineuse à la lecture: %s" % src)
                        os.write(out_fd, chunk)
                finally:
                    os.close(out_fd)
            finally:
                os.close(fd)
            os.chmod(dst, 0o644)
            obs["driver_evidence_collected"] = True
            obs["driver_evidence"] = {
                "src": str(src), "dst": str(dst), "bytes": copied,
                "src_uid": info.st_uid, "src_mode": oct(info.st_mode & 0o777),
                "src_inode": list(ino),
            }
    except (OSError, RuntimeError) as exc:
        if dst_created:
            try:
                os.unlink(dst)  # aucune copie partielle ne subsiste
            except OSError:
                pass
        ctx.note_error("récupération de l'enveloppe du driver: %s" % exc)
        obs["driver_evidence_collected"] = False
    ctx.flush()


def remove_staged_code(ctx: RunContext) -> None:
    """Retire le code étapé une fois le driver terminé.

    Le code étapé (~800 Ko de paquets SentinelX) est reproductible depuis
    `repo_commit` + les digests de `staging-manifest.json` ; le conserver dans
    les preuves alourdirait le dépôt sans aportar de preuve supplémentaire. Le
    juge final est le juge de confiance installé (`/opt/sxag-c06/trusted`,
    root-owned, empreintes vérifiées) et non le code étapé : il n'a pas besoin
    que celui-ci subsiste. Le manifeste de digests du juge couvre alors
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
    """Étape 9 (verdict) : juge final root — code de confiance installé + vérifié.

    Seul le juge installé sous `TRUSTED_DIR` (root-owned 0444, empreintes
    revérifiées juste avant l'exécution) est lancé ; le code du dépôt utilisateur
    n'est **jamais** exécuté en root. Interprète isolé : `-E` (ignore
    `PYTHONPATH`/`PYTHONHOME` — bloque l'injection de modules malicieux), `-s`
    (pas de site utilisateur), `-B` (n'écrit pas de `.pyc`) ; le nonce éphémère
    voyage par environnement (`SXAG_C06_NONCE`, variable non-PYTHON donc transmise
    par `-E`). Le répertoire du script (`TRUSTED_DIR`) reste dans `sys.path[0]`
    pour que `verify.py` importe `proof.py`/`constants.py` voisins — d'où le choix
    `-E -s -B` plutôt que `-I` (qui isolerait aussi `sys.path` et casserait ces
    imports, vérifié empiriquement).
    """
    trusted_dir = Path(record.get("trusted_dir") or TRUSTED_DIR)
    expected = record.get("trusted_sha256", {})
    # Revérification immédiate avant exécution (l'étape 0 a déjà vérifié ; ceci
    # ferme la fenêtre TOCTOU entre la vérification et le lancement). Tout code de
    # confiance non conforme => BLOCKED, aucun juge du dépôt n'est exécuté.
    for name in TRUSTED_FILES:
        fpath = trusted_dir / name
        try:
            info = os.lstat(fpath)
            ok = (stat.S_ISREG(info.st_mode) and info.st_uid == 0 and info.st_gid == 0
                  and not (info.st_mode & 0o022)
                  and sha256_file(fpath) == expected.get(name, ""))
        except OSError:
            ok = False
        if not ok:
            ctx.note_error("juge de confiance non conforme avant exécution: %s" % fpath)
            return VERDICT_CODES["BLOCKED"]
    # Re-vérification récursive de tout l'arbre du runtime (site-packages inclus)
    # juste avant d'exécuter l'interpréteur en root : ferme la fenêtre TOCTOU entre
    # l'étape 0 et l'exécution du juge. Un runtime altéré => BLOCKED, sans
    # exécuter l'interpréteur concerné en root.
    runtime_venv = record.get("runtime_venv") or RUNTIME_VENV
    venv_recheck = venv_tree_trust(runtime_venv)
    ctx.obs["run_judge_runtime_recheck"] = venv_recheck
    if not venv_recheck["all_ok"]:
        ctx.note_error("runtime Python non fiable avant exécution du juge: %s"
                       % "; ".join("%s (%s)" % (b["path"], b["reason"])
                                   for b in venv_recheck["bad"][:5]))
        return VERDICT_CODES["BLOCKED"]
    verify_script = trusted_dir / "verify.py"
    env = dict(os.environ)
    env["SXAG_C06_NONCE"] = ctx.nonce or ""
    log_path = ctx.run_dir / "verify.log"
    try:
        proc = subprocess.run(
            [record["runtime_python"], "-E", "-s", "-B", str(verify_script),
             "--run-dir", str(ctx.run_dir)],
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


def evidence_dir_path(record: dict, run_id: str) -> Path:
    """Chemin déterministe du bundle de preuves pour un run."""
    return Path(record["repo_path"]) / "sxag" / "evidence" / "lot-4b" / run_id


def copy_evidence(ctx: RunContext, record: dict, sudo_uid: str, sudo_gid: str) -> Path:
    """Étape 10 : copie des preuves dans le dépôt, propriété rendue à l'utilisateur.

    La copie est faite **après** le juge et **sans aucune modification de
    contenu ensuite** : `launcher-observations.json` et les autres fichiers
    couverts par le manifeste sont déjà définitifs (snapshot pris avant le
    juge). Seuls la propriété et les modes sont ajustés, jamais les octets ;
    les digests du manifeste restent donc valides dans le bundle.
    """
    repo_path = Path(record["repo_path"])
    evidence_dir = evidence_dir_path(record, ctx.run_id)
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
    except (OSError, RuntimeError) as exc:
        ctx.note_error("copie des preuves d'échec impossible: %s" % exc)


def lock_file_state() -> dict:
    """État réel du fichier de verrou (jamais une supposition)."""
    lock_path = Path(LOCK_PATH)
    state = {"exists": False, "uid": None, "gid": None, "mode": None,
             "is_file": False, "is_symlink": False}
    try:
        if lock_path.exists():
            info = os.stat(lock_path)
            state = {
                "exists": True,
                "uid": info.st_uid,
                "gid": info.st_gid,
                "mode": oct(info.st_mode & 0o777),
                "is_file": os.path.isfile(lock_path),
                "is_symlink": lock_path.is_symlink(),
            }
    except OSError:
        pass
    return state


def snapshot_final_observations(ctx: RunContext, record, judgment: bool) -> None:
    """Fige les observations du bundle AVANT le juge et la copie des preuves.

    À cet instant le verrou est encore tenu : on consigne l'état du fichier
    (`after_run`) et le maintien (`held_at_judgment`) ; `released_at` reste
    **absent** — la libération n'a pas encore eu lieu et aucun état futur n'est
    présenté comme réalisé. La libération réelle, la suppression du répertoire
    d'échange et le digest du manifeste sont consignés plus tard, au moment où
    ils se produisent, dans le journal root de libération
    (`/run/sxag-c06/release-<run_id>.json`), hors du manifeste.

    Une fois cette fonction appelée, plus aucune écriture ne doit toucher les
    fichiers du bundle : le juge calcule le manifeste sur ces octets définitifs
    et `copy_evidence` se contente de les copier.
    """
    ctx.obs["lock"]["after_run"] = lock_file_state()
    # Par construction la libération n'a pas eu lieu : on refuse tout état futur.
    ctx.obs["lock"].pop("released_at", None)
    if ctx.lock_fd is not None:
        ctx.obs["lock"]["held_at"] = utcnow()
        if judgment:
            ctx.obs["lock"]["held_at_judgment"] = True
    if record is not None:
        try:
            ctx.obs["cleanup"]["evidence_dir"] = str(
                Path("sxag") / "evidence" / "lot-4b" / ctx.run_id)
            ctx.obs["cleanup"]["evidence_path_abs"] = str(
                evidence_dir_path(record, ctx.run_id))
        except (KeyError, TypeError):
            pass
    try:
        ctx.flush()
    except OSError as exc:
        ctx.note_error("flush des observations définitives: %s" % exc)


def _lock_is_free() -> object:
    """Sonde post-libération : le verrou est-il réellement libre ?

    True = libre (flock acquis puis relâché), False = encore détenu,
    None = non vérifiable. Aucune supposition : la sonde est consignée telle
    quelle dans le journal de libération.
    """
    try:
        fd = os.open(LOCK_PATH, os.O_RDWR)
    except OSError:
        return None
    try:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            return False
        fcntl.flock(fd, fcntl.LOCK_UN)
        return True
    except OSError:
        return None
    finally:
        try:
            os.close(fd)
        except OSError:
            pass


def release_lock_and_finalize(ctx: RunContext, verdict: str,
                              evidence_dir) -> dict:
    """Supprime le répertoire d'échange puis libère le verrou EN DERNIER.

    Le verrou reste tenu pendant tout le jugement et le scellement (copie du
    bundle déjà effectuée) ; un second run ne peut donc pas démarrer avant la
    fin de la phase critique. La libération réelle est horodatée au moment où
    elle se produit et consignée dans un journal root 0600 — jamais réinjectée
    dans les observations du bundle, qui sont déjà scellées par le manifeste.
    """
    cleanup_errors = []
    run_dir_removed = False
    if ctx.run_dir.exists():
        try:
            shutil.rmtree(ctx.run_dir)
            run_dir_removed = True
        except OSError as exc:
            cleanup_errors.append("suppression du répertoire d'échange: %s" % exc)
    held_before_release = ctx.lock_fd is not None
    released_at = None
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
        released_at = utcnow()
    free_after = _lock_is_free()
    evidence_present = False
    manifest_sha = None
    if evidence_dir is not None:
        evidence_path = Path(evidence_dir)
        evidence_present = evidence_path.is_dir()
        manifest_path = evidence_path / "manifest.json"
        if manifest_path.is_file():
            try:
                manifest_sha = sha256_file(manifest_path)
            except OSError:
                manifest_sha = None
    journal = {
        "magic": "sxag-c06-lock-release-v1",
        "version": 1,
        "run_id": ctx.run_id,
        "verdict": verdict,
        "released_at": released_at,
        "held_before_release": held_before_release,
        "release_verified": free_after,
        "lock_file_after_release": lock_file_state(),
        "run_dir_removed": run_dir_removed,
        "evidence_dir": str(evidence_dir) if evidence_dir is not None else None,
        "evidence_present": evidence_present,
        "manifest_sha256": manifest_sha,
        "errors": list(ctx.obs.get("errors") or []) + cleanup_errors,
    }
    journal_path = Path(STAGING_ROOT) / ("release-%s.json" % ctx.run_id)
    journal["journal_path"] = str(journal_path)
    try:
        tmp = journal_path.with_suffix(".json.tmp")
        with open(tmp, "w", encoding="utf-8") as handle:
            json.dump(journal, handle, indent=2, sort_keys=True)
            handle.write("\n")
        os.chmod(tmp, 0o600)
        os.replace(tmp, journal_path)
    except OSError as exc:
        journal["journal_error"] = str(exc)
    return journal


def cleanup_failed_run(ctx: RunContext) -> None:
    """Nettoyage fail-closed d'un run en erreur.

    Tue le **scope entier** (`systemctl kill --kill-whom=all` + `stop`), pas
    seulement le client `systemd-run`, puis n'effectue la barrière de suppression
    (`cgroup.procs` vide + aucun processus du UID) qu'après un attendu borné. Si la
    barrière n'est pas franchie, le compte et le HOME sont **conservés** et l'échec
    est consigné (BLOCKED) : aucun succès de nettoyage n'est annoncé sans preuve.
    """
    # 1) tuer le scope entier (tous les processus du groupe, pas le seul client)
    if ctx.unit:
        run_command(["systemctl", "kill", "-s", "KILL", "--kill-whom=all", ctx.unit], timeout=30)
        run_command(["systemctl", "stop", ctx.unit], timeout=30)
    if ctx.driver_proc is not None and ctx.driver_proc.poll() is None:
        try:
            ctx.driver_proc.kill()
        except OSError:
            pass
    # 2) aucun compte créé : rien à supprimer, mais on consigne l'absence de scope.
    if not (ctx.account_created and ctx.account_uid is not None):
        ctx.obs["account"]["deletion_barrier"] = {
            "ok": True, "cgroup_procs": None, "uid_processes": [],
            "detail": "aucun compte créé : rien à supprimer",
        }
        return
    # 3) attendu borné que le scope se vide, puis barrière fraîche
    barrier = None
    deadline = time.monotonic() + 10.0
    while time.monotonic() < deadline:
        barrier = deletion_barrier(ctx)
        if barrier["ok"]:
            break
        time.sleep(0.3)
    if barrier is None:
        barrier = deletion_barrier(ctx)
    ctx.obs["account"]["deletion_barrier"] = barrier
    if not barrier["ok"]:
        # processus résiduels : on conserve compte + HOME, on ne supprime rien.
        ctx.note_error("nettoyage : barrière non franchie, compte et HOME conservés: %s"
                       % barrier["detail"])
        return
    # 4) barrière franchie : suppression du compte puis du HOME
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
        # repo_commit : lu directement depuis les métadonnées `.git` (aucun
        # binaire git exécuté en root). repo_dirty : `git status` exécuté en
        # NON-ROOT via runuser (évite hooks/fsmonitor déclenchés par la config du
        # dépôt avec les privilèges de root). Aucune commande git n'est lancée en
        # root.
        repo_path_ctx = Path(record["repo_path"])
        commit = read_git_head_commit(repo_path_ctx)
        if commit:
            ctx.obs["context"]["repo_commit"] = commit
        dirty, dirty_method = determine_repo_dirty(repo_path_ctx, sudo_user)
        ctx.obs["context"]["repo_dirty_method"] = dirty_method
        if dirty is None:
            # état non établi : on ne fabrique pas un booléen trompeur. Le schéma
            # exige un booléen (repo_dirty=False par défaut) mais la transparence
            # est portée par les observations (méthode + established=False + erreur).
            ctx.obs["context"]["repo_dirty"] = False
            ctx.obs["context"]["repo_dirty_established"] = False
            ctx.note_error("repo_dirty non établi : %s" % dirty_method)
        else:
            ctx.obs["context"]["repo_dirty"] = dirty
            ctx.obs["context"]["repo_dirty_established"] = True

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
        # Observations définitives AVANT le juge : plus aucune écriture dans le
        # bundle ensuite (le manifeste du juge couvre ces octets définitifs).
        snapshot_final_observations(ctx, record, judgment=True)
        ctx.verdict_code = run_judge(ctx, record)
        evidence_dir = copy_evidence(ctx, record, sudo_uid, sudo_gid)
        verdict = {0: "PASS", 1: "FAIL", 2: "BLOCKED"}.get(ctx.verdict_code, "BLOCKED")
        # Verrou tenu jusqu'ici (jugement + scellement) ; libération en dernier.
        release = release_lock_and_finalize(ctx, verdict, evidence_dir)
        emit_summary(ctx, verdict, ctx.verdict_code,
                     {"evidence_path": str(evidence_dir), "lock_release": release})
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
        # Même en échec : snapshot définitif avant copie, aucune écriture après.
        snapshot_final_observations(ctx, record, judgment=False)
        preserve_failure_evidence(ctx, record, sudo_uid, sudo_gid)
        release = release_lock_and_finalize(ctx, "BLOCKED", ctx.evidence_dir)
        emit_summary(ctx, "BLOCKED", VERDICT_CODES["BLOCKED"],
                     {"lock_release": release})
        return VERDICT_CODES["BLOCKED"]


if __name__ == "__main__":
    raise SystemExit(main())