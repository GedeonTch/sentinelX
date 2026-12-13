#!/usr/bin/env python3
"""sxag/harness/c06_linux/installer.py — installation root du Lot 4B (C06).

Installe (en root, via sudo) les objets de la méthode de référence C8 §7.4 :

1. préconditions vérifiées — **lecture seule, exécutables sans privilège**
   (`preflight_checks` : outils, cgroup2, sudoers.d, /run/lock, dépôt ; la
   vérification d'identité root n'est ajoutée que si l'appelant est déjà root,
   cf. `--check`) ;
2. runtime venv minimal root `/opt/sxag-c06/venv` (rich, PyYAML, typer —
   versions épinglées identiques au venv du dépôt), lisible par tous. Un venv
   **préexistant n'est jamais réutilisé aveuglément** : sa chaîne de confiance
   (`runtime_tree_trust` — aucun lien symbolique, `root:root`, non inscriptible
   par un utilisateur) est vérifiée avant réutilisation ; doute => refus explicite
   (`--rebuild-venv`). Le venv fraîchement créé est vérifié de même ;
3. lanceur `/usr/local/sbin/sxag-c06-run` (0755 root:root, copie de
   `sxag/harness/c06_linux/launcher.py`) ;
4. juge de confiance `/opt/sxag-c06/trusted/` (0755 root:root) : `verify.py`,
   `proof.py`, `constants.py` en 0444 root:root — code Python exécuté en root à
   chaque run, installé hors du dépôt utilisateur et vérifié par empreinte
   SHA-256 avant chaque run (le code du dépôt n'est jamais exécuté en root) ;
5. règle d'élévation étroite `/etc/sudoers.d/sxag-c06` (0440 root:root) :
   une seule règle visant le lanceur, sans NOPASSWD — le mot de passe sudo est
   saisi par l'utilisateur dans son terminal et n'est jamais consigné ;
6. enregistrement d'installation `/etc/sxag/c06-install.json` (0600 root:root)
   avec empreintes du lanceur, du fragment sudoers et du juge de confiance,
   chemin du dépôt et runtime python.

SXAG n'est **pas** installé globalement : `python3 -m sxag...` résout le paquet
depuis la racine du dépôt courante. `sudo python3 -m ...installer` exécute donc
le code de l'installeur **du checkout courant** avec les privilèges root — à
lancer depuis un checkout connu. L'installeur ne dépend que de la bibliothèque
standard ; les dépendances tiers du run vivent dans `/opt/sxag-c06/venv`.

`--uninstall` retire le fragment sudoers, le lanceur, le juge de confiance et
l'enregistrement (conservation documentée du venv runtime et du fichier de
verrou). `--check` exécute les préconditions sans rien installer.

Aucun mot de passe utilisateur n'est demandé, lu ou consigné. Aucune règle
sudoers large ou permanente n'est écrite. Python 3.11+.
"""

from __future__ import annotations

import argparse
import datetime as dt
import fcntl
import hashlib
import json
import os
import pwd
import shutil
import stat
import subprocess
import sys
from pathlib import Path

SUITE_VERSION = "4b.1"
LAUNCHER_PATH = Path("/usr/local/sbin/sxag-c06-run")
SUDOERS_PATH = Path("/etc/sudoers.d/sxag-c06")
SUDOERS_DIR = Path("/etc/sudoers.d")
INSTALL_RECORD_PATH = Path("/etc/sxag/c06-install.json")
INSTALL_RECORD_DIR = Path("/etc/sxag")
RUNTIME_ROOT = Path("/opt/sxag-c06")
RUNTIME_VENV = RUNTIME_ROOT / "venv"
RUNTIME_PYTHON = RUNTIME_VENV / "bin" / "python"
# juge de confiance : code Python exécuté en root, installé root-owned et vérifié
# par empreinte avant chaque run (jamais le code du dépôt utilisateur).
TRUSTED_DIR = RUNTIME_ROOT / "trusted"
TRUSTED_FILES = ("verify.py", "proof.py", "constants.py")
LOCK_PATH = Path("/run/lock/sxag-c06-run.lock")
NOLOGIN = Path("/usr/sbin/nologin")
INSTALL_RECORD_MAGIC = "sxag-c06-install-record-v1"
RUNTIME_PACKAGES = (("rich", "15.0.0"), ("PyYAML", "6.0.3"), ("typer", "0.27.2"))
REQUIRED_TOOLS = (
    "systemd-run", "systemctl", "systemd-cgls", "useradd", "userdel",
    "visudo", "passwd", "lastlog", "git", "python3",
)
REPO_PACKAGE_DIR = "sxag/harness/c06_linux"
DRIVER_FILES = ("driver.py", "proof.py", "constants.py", "verify.py", "launcher.py")


def utcnow() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="microseconds")


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def check(name: str, condition: bool, detail: str = "") -> dict:
    return {"name": name, "ok": bool(condition), "detail": detail}


def preflight_checks(repo: Path, euid: int = None) -> list:
    """Préconditions C8 §7.4 — **lecture seule, exécutables sans privilège**.

    `euid` (défaut : euid courant) ne déclenche la vérification d'identité root
    que si l'appelant est déjà root (cas de l'installateur `--check`, invoqué
    avec sudo). Un preflight exécuté par le propriétaire **sans** root n'échoue
    donc jamais uniquement à cause de `os.geteuid() != 0` : les vérifications
    qui exigent réellement les privilèges (identité, puis écritures effectives
    de l'installation) appartiennent à l'installateur, pas au preflight.

    Tout ce qui est listé ici est vérifiable en lecture seule : outils du PATH,
    répertoires système (`stat`), fichiers du dépôt.
    """
    if euid is None:
        euid = os.geteuid()
    results = []
    if euid == 0:
        results.append(check("euid root", True, "euid=0"))
    for tool in REQUIRED_TOOLS:
        found = shutil.which(tool) is not None
        results.append(check("outil %s" % tool, found, found or "absent du PATH"))
    results.append(check("shell nologin", NOLOGIN.is_file(), str(NOLOGIN)))
    results.append(check("cgroup2 unifié", Path("/sys/fs/cgroup/cgroup.controllers").exists(),
                         "/sys/fs/cgroup/cgroup.controllers"))
    sudoers_info = SUDOERS_DIR.stat() if SUDOERS_DIR.is_dir() else None
    results.append(check("/etc/sudoers.d root:root 0755",
                         sudoers_info is not None
                         and sudoers_info.st_uid == 0
                         and (sudoers_info.st_mode & 0o777) == 0o755,
                         str(SUDOERS_DIR)))
    results.append(check("/run/lock présent", Path("/run/lock").is_dir()))
    results.append(check("/opt inscriptible root", Path("/opt").is_dir()))
    results.append(check("/usr/local/sbin non inscriptible",
                         LAUNCHER_PATH.parent.is_dir()
                         and not (LAUNCHER_PATH.parent.stat().st_mode & 0o022)))
    for name in DRIVER_FILES:
        results.append(check("fichier dépôt %s" % name,
                             (repo / REPO_PACKAGE_DIR / name).is_file(),
                             str(repo / REPO_PACKAGE_DIR / name)))
    results.append(check("at absent (aucune tâche `at` possible)",
                         shutil.which("atq") is None,
                         "atq absent" if shutil.which("atq") is None else "atq présent — vérifier les tâches"))
    return results


def runtime_trust_entry(path) -> dict:
    """Constat de confiance d'un chemin du runtime exécuté en root.

    Un interpréteur Python exécuté en root doit être inattaquable par un
    utilisateur non privilégié. Vérifié avec `lstat` (jamais `stat`, qui
    suivrait un lien) : existence effective, absence de lien symbolique,
    propriétaire `root:root`, non inscriptible par groupe/autres.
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


def runtime_tree_trust(venv=None) -> dict:
    """Chaîne de confiance du runtime Python exécuté en root (réutilisé ou créé).

    Chemins couverts : `/opt`, `RUNTIME_ROOT` (`/opt/sxag-c06`), le venv, son
    `bin/` et son interpréteur `bin/python`. `all_ok` n'est vrai que si **chaque**
    chemin passe `runtime_trust_entry` : un seul maillon douteux (lien
    symbolique, propriétaire non-root, mode inscriptible, absence) rend le runtime
    non fiable.
    """
    venv_dir = Path(venv) if venv else RUNTIME_VENV
    paths = [Path("/opt"), RUNTIME_ROOT, venv_dir, venv_dir / "bin", venv_dir / "bin" / "python"]
    entries = [runtime_trust_entry(path) for path in paths]
    return {"paths": entries, "all_ok": all(entry["ok"] for entry in entries)}


def runtime_trust_detail(report: dict) -> str:
    return "; ".join("%s (%s)" % (entry["path"], entry["reason"])
                     for entry in report["paths"] if not entry["ok"])


def build_runtime_venv(rebuild: bool) -> str:
    """Construit (ou réutilise) le venv runtime minimal, lisible par tous.

    Un venv **préexistant** n'est JAMAIS réutilisé aveuglément : sa chaîne de
    confiance (`runtime_tree_trust`) est d'abord vérifiée — aucun lien symbolique,
    propriété `root:root`, non inscriptible par un utilisateur. Un environnement
    préexistant non fiable est refusé avec une erreur explicite (`--rebuild-venv`)
    plutôt que d'exécuter en root un interpréteur non vérifié. Le venv
    fraîchement créé est vérifié de la même façon (fail-closed).
    """
    if RUNTIME_VENV.is_symlink():
        raise RuntimeError("le venv runtime est un lien symbolique: %s" % RUNTIME_VENV)
    if RUNTIME_ROOT.is_symlink():
        raise RuntimeError("le répertoire runtime est un lien symbolique: %s" % RUNTIME_ROOT)
    if RUNTIME_VENV.exists():
        if not rebuild:
            trust = runtime_tree_trust()
            if not trust["all_ok"]:
                raise RuntimeError(
                    "venv runtime préexistant non fiable: %s — relancer avec --rebuild-venv"
                    % runtime_trust_detail(trust))
            rc = subprocess.run(
                [str(RUNTIME_PYTHON), "-c", "import rich, yaml, typer"],
                capture_output=True,
            ).returncode
            if rc == 0:
                return "réutilisé"
            raise RuntimeError("venv runtime existant invalide — relancer avec --rebuild-venv")
        shutil.rmtree(RUNTIME_VENV)
    RUNTIME_ROOT.mkdir(parents=True, exist_ok=True)
    subprocess.run([sys.executable, "-m", "venv", str(RUNTIME_VENV)], check=True)
    pinned = " ".join("%s==%s" % pair for pair in RUNTIME_PACKAGES)
    subprocess.run([str(RUNTIME_PYTHON), "-m", "pip", "install", "-q", pinned], check=True)
    subprocess.run([str(RUNTIME_PYTHON), "-c",
                    "import rich, yaml, typer; print(rich.__version__)"], check=True)
    subprocess.run(["chmod", "-R", "a+rX", str(RUNTIME_ROOT)], check=True)
    trust = runtime_tree_trust()
    if not trust["all_ok"]:
        raise RuntimeError("venv runtime créé non fiable: %s" % runtime_trust_detail(trust))
    return "construit (%s)" % pinned


def install_launcher(repo: Path) -> str:
    source = repo / REPO_PACKAGE_DIR / "launcher.py"
    if not source.is_file():
        raise RuntimeError("lanceur source absent: %s" % source)
    shutil.copyfile(str(source), str(LAUNCHER_PATH))
    os.chmod(LAUNCHER_PATH, 0o755)
    os.chown(LAUNCHER_PATH, 0, 0)
    return sha256_file(LAUNCHER_PATH)


def install_trusted(repo: Path) -> dict:
    """Installe le juge de confiance root-owned + retourne ses empreintes SHA-256.

    Le juge (`verify.py` + ses imports `proof.py`, `constants.py`) est exécuté en
    root à chaque run. Son code est donc installé dans un emplacement root-owned
    dédié (`/opt/sxag-c06/trusted`, 0755), fichiers 0444 root:root (lecture seule,
    non inscriptibles par un utilisateur), **distincts du dépôt utilisateur** qui
    pourrait être modifié après installation. Les empreintes retournées sont
    consignées dans l'enregistrement et revérifiées par le lanceur avant chaque run.

    Un lien symbolique source est refusé (lstat) : la copie n'est jamais dirigée
    par un lien contrôlu depuis le dépôt.
    """
    TRUSTED_DIR.mkdir(parents=True, exist_ok=True)
    os.chmod(TRUSTED_DIR, 0o755)
    os.chown(TRUSTED_DIR, 0, 0)
    digests = {}
    for name in TRUSTED_FILES:
        source = repo / REPO_PACKAGE_DIR / name
        try:
            info = os.lstat(source)
        except OSError as exc:
            raise RuntimeError("fichier du juge absent du dépôt: %s" % source) from exc
        if not stat.S_ISREG(info.st_mode):
            raise RuntimeError("fichier du juge non régulier (lien symbolique/spécial refusé): %s" % source)
        target = TRUSTED_DIR / name
        if target.exists() or target.is_symlink():
            target.unlink()
        shutil.copyfile(str(source), str(target))
        os.chmod(target, 0o444)
        os.chown(target, 0, 0)
        digests[name] = sha256_file(target)
    return digests


def install_sudoers(rule_user: str) -> str:
    content = (
        "# SXAG Lot 4B — C06 : voie d'élévation étroite (lanceur uniquement).\n"
        "# Généré par sxag.harness.c06_linux.installer — ne pas modifier à la main.\n"
        "# Pas de NOPASSWD : le mot de passe sudo est saisi par l'utilisateur dans son\n"
        "# terminal et n'est jamais demandé ni consigné par l'agent.\n"
        "%s ALL=(root) %s\n" % (rule_user, LAUNCHER_PATH)
    )
    SUDOERS_PATH.write_text(content, encoding="utf-8")
    os.chmod(SUDOERS_PATH, 0o440)
    os.chown(SUDOERS_PATH, 0, 0)
    rc = subprocess.run(["visudo", "-c", "-f", str(SUDOERS_PATH)], capture_output=True)
    if rc.returncode != 0:
        SUDOERS_PATH.unlink(missing_ok=True)
        raise RuntimeError("visudo refuse le fragment: %s" % rc.stderr.decode("utf-8", "replace"))
    return sha256_file(SUDOERS_PATH)


def write_install_record(repo: Path, rule_user: str, launcher_sha: str, sudoers_sha: str,
                         trusted_sha: dict) -> None:
    INSTALL_RECORD_DIR.mkdir(parents=True, exist_ok=True)
    os.chmod(INSTALL_RECORD_DIR, 0o755)
    os.chown(INSTALL_RECORD_DIR, 0, 0)
    record = {
        "magic": INSTALL_RECORD_MAGIC,
        "version": 1,
        "suite_version": SUITE_VERSION,
        "launcher_path": str(LAUNCHER_PATH),
        "launcher_sha256": launcher_sha,
        "sudoers_path": str(SUDOERS_PATH),
        "sudoers_sha256": sudoers_sha,
        "trusted_dir": str(TRUSTED_DIR),
        "trusted_sha256": trusted_sha,
        "repo_path": str(repo),
        "runtime_python": str(RUNTIME_PYTHON),
        "runtime_venv": str(RUNTIME_VENV),
        "sudo_rule_user": rule_user,
        "installed_at": utcnow(),
        "installed_by_uid": os.geteuid(),
    }
    tmp = INSTALL_RECORD_PATH.with_suffix(".json.tmp")
    with open(tmp, "w", encoding="utf-8") as handle:
        json.dump(record, handle, indent=2, sort_keys=True)
        handle.write("\n")
    os.chmod(tmp, 0o600)
    os.chown(tmp, 0, 0)
    os.replace(tmp, INSTALL_RECORD_PATH)


def lock_held() -> bool:
    """Vrai si un run C06 tient le verrou (un install ne s'exécute pas pendant)."""
    if not LOCK_PATH.exists():
        return False
    try:
        fd = os.open(LOCK_PATH, os.O_RDWR)
    except OSError:
        return True  # verrou illisible : prudent
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return False
    except OSError:
        return True
    finally:
        os.close(fd)


def uninstall() -> dict:
    if lock_held():
        raise RuntimeError("un run C06 tient le verrou — désinstallation refusée")
    removed = []
    for path in (SUDOERS_PATH, LAUNCHER_PATH, INSTALL_RECORD_PATH):
        if path.exists():
            path.unlink()
            removed.append(str(path))
    if TRUSTED_DIR.is_dir():
        shutil.rmtree(TRUSTED_DIR)
        removed.append(str(TRUSTED_DIR))
    if SUDOERS_PATH.exists():
        raise RuntimeError("fragment sudoers toujours présent")
    rc = subprocess.run(["visudo", "-c"], capture_output=True)
    if rc.returncode != 0:
        raise RuntimeError("visudo refuse la configuration après retrait: %s"
                           % rc.stderr.decode("utf-8", "replace"))
    return {
        "removed": removed,
        "kept": {"runtime_venv": str(RUNTIME_VENV), "lock_file": str(LOCK_PATH)},
    }


def default_repo() -> Path:
    """Dépôt déduit de l'emplacement de l'installeur (parents[3])."""
    return Path(__file__).resolve().parents[3]


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Installation root du validateur C06 Linux (Lot 4B).")
    parser.add_argument("--repo", default=None, help="racine du dépôt (défaut : déduite de l'installeur)")
    parser.add_argument("--check", action="store_true", help="préconditions seules, rien n'est installé")
    parser.add_argument("--uninstall", action="store_true", help="retrait du lanceur, du fragment et de l'enregistrement")
    parser.add_argument("--rebuild-venv", action="store_true", help="reconstruire le venv runtime")
    args = parser.parse_args(argv)

    if os.geteuid() != 0:
        print(json.dumps({
            "error": "installation en root requise",
            "commande": "sudo python3 -m sxag.harness.c06_linux.installer",
            "note": "le mot de passe sudo est saisi dans le terminal ; jamais consigné",
        }, indent=2))
        return 3

    rule_user = os.environ.get("SUDO_USER") or pwd.getpwuid(os.getuid()).pw_name
    repo = Path(args.repo) if args.repo else default_repo()
    if not (repo / REPO_PACKAGE_DIR / "launcher.py").is_file():
        print(json.dumps({"error": "dépôt invalide: %s" % repo}, indent=2))
        return 3

    if args.uninstall:
        try:
            result = uninstall()
        except RuntimeError as exc:
            print(json.dumps({"error": str(exc)}, indent=2))
            return 3
        print(json.dumps({"uninstall": "ok", **result}, indent=2, ensure_ascii=False))
        return 0

    results = preflight_checks(repo)
    failed = [item for item in results if not item["ok"]]
    if args.check:
        print(json.dumps({"check": "ok" if not failed else "échec",
                          "results": results}, indent=2, ensure_ascii=False))
        return 0 if not failed else 3
    if failed:
        print(json.dumps({"error": "préconditions non satisfaites",
                          "failed": failed}, indent=2, ensure_ascii=False))
        return 3

    try:
        venv_state = build_runtime_venv(args.rebuild_venv)
        launcher_sha = install_launcher(repo)
        trusted_sha = install_trusted(repo)
        sudoers_sha = install_sudoers(rule_user)
        write_install_record(repo, rule_user, launcher_sha, sudoers_sha, trusted_sha)
    except (RuntimeError, subprocess.CalledProcessError) as exc:
        print(json.dumps({"error": str(exc)}, indent=2))
        return 3

    print(json.dumps({
        "install": "ok",
        "suite_version": SUITE_VERSION,
        "rule_user": rule_user,
        "launcher": {"path": str(LAUNCHER_PATH), "sha256": launcher_sha},
        "trusted_judge": {"dir": str(TRUSTED_DIR), "sha256": trusted_sha},
        "sudoers": {"path": str(SUDOERS_PATH), "sha256": sudoers_sha},
        "record": str(INSTALL_RECORD_PATH),
        "runtime_python": str(RUNTIME_PYTHON),
        "runtime_venv": venv_state,
        "repo": str(repo),
        "lancement": "sudo %s" % LAUNCHER_PATH,
    }, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())