#!/usr/bin/env python3
"""sxag/harness/c06_linux/verify.py — juge final root du run C06 (Lot 4B).

Exécuté par le lanceur installé (`/usr/local/sbin/sxag-c06-run`) après la fin
vérifiée du run, en root, dans le répertoire d'échange du run. Il combine :

- les observations côté root produites par le lanceur
  (`launcher-observations.json` : verrou, compte, cgroup, scans UID, sudoers,
  bases, contexte) ;
- l'enveloppe signée du driver (`driver-evidence.json`, HMAC dérivé du nonce
  éphémère passé par environnement `SXAG_C06_NONCE`) ;

et rend le verdict selon la matrice C8 §7.4 / plan C.2.1 :

- toute isolation non établie => `BLOCKED` ;
- driver inachevé ou preuve non authentifiée => `BLOCKED` ;
- échec d'un cas positif A/B ou plusieurs cas C => `FAIL` ;
- événement non attribuable ou delta incohérent => `BLOCKED` ;
- cas C unique classé `FAIL` = détection négative attendue (conservée `FAIL`
  dans sa classification) ; la qualification positive reste `PASS` ;
- sinon => `PASS`.

Il écrit `c06-linux-proof.json` (document de preuve strict), `verdict.json`
et `manifest.json` (digests sha256) dans le répertoire du run, puis sort avec
le code du verdict (0 PASS, 1 FAIL, 2 BLOCKED).

Autonome côté dépendances : bibliothèque standard seule. Imports relatifs au
paquet avec repli en import absolu pour le mode script (exécuté depuis le code
étapé, à côté de `proof.py` et `constants.py`). Python 3.11+.
"""

from __future__ import annotations

import datetime as dt
import errno
import fcntl
import json
import os
import re
import stat
import sys
from pathlib import Path

try:  # mode paquet : python3 -m sxag.harness.c06_linux.verify
    from .constants import (
        ACCOUNT_NAME_RE,
        ACCOUNT_PREFIX,
        C06_EVENT_QUERY,
        C06_CHECK_IDS,
        EVIDENCE_DIR,
        LAUNCHER_PATH,
        LOCK_PATH,
        PROOF_MAGIC,
        PROOF_VERSION,
        SUITE_VERSION,
        TRUSTED_FILES,
        VERDICT_CODES,
    )
    from .proof import (
        ProofError,
        decide_verdict,
        classify_event,
        sha256_hex,
        validate_proof_document,
        validate_verdict_document,
        verify_driver_envelope,
    )
except ImportError:  # pragma: no cover - mode script : verify.pyAdjacent
    from constants import (
        ACCOUNT_NAME_RE,
        ACCOUNT_PREFIX,
        C06_EVENT_QUERY,
        C06_CHECK_IDS,
        EVIDENCE_DIR,
        LAUNCHER_PATH,
        LOCK_PATH,
        PROOF_MAGIC,
        PROOF_VERSION,
        SUITE_VERSION,
        TRUSTED_FILES,
        VERDICT_CODES,
    )
    from proof import (
        ProofError,
        decide_verdict,
        classify_event,
        sha256_hex,
        validate_proof_document,
        validate_verdict_document,
        verify_driver_envelope,
    )

OBSERVATIONS_MAGIC = "sxag-c06-launcher-observations-v1"
OUTPUT_NAMES = ("c06-linux-proof.json", "verdict.json", "manifest.json")
JUDGE_LOG_NAME = "verify.log"
CAP_EFF_ZERO = "0" * 16

FIXED_LIMITATIONS = (
    "root et les capacités équivalentes forment la frontière de confiance de la "
    "méthode (C8 §7.4, limites assumées) : les observations côté root sont "
    "produites par le lanceur installé lui-même ; une compromise de root pendant "
    "la fenêtre fausserait ces preuves. IC-T12 : aucun remplaçant équivalent.",
    "le code SentinelX étapé (driver) provient du dépôt au moment du run (commit "
    "et état dirty consignés dans le contexte) ; le HMAC du driver protège "
    "l'enveloppe mais pas une altération préalable du dépôt, le nonce étant connu "
    "du driver. Le **juge** final, lui, est le code de confiance installé "
    "(`/opt/sxag-c06/trusted`, root-owned 0444, empreintes SHA-256 revérifiées "
    "avant chaque run) : le code du dépôt n'est jamais exécuté en root ; une "
    "compromission de root ou de `/opt` pendant la fenêtre resterait dans la "
    "frontière de confiance C8.",
    "la voie d'élévation vérifiée par I05 est la voie **C06 dédiée** (règle "
    "sudoers unique limitée au lanceur, sans NOPASSWD, mot de passe saisi par "
    "l'utilisateur). Elle n'est pas la seule capacité d'administration de la "
    "machine : l'utilisateur invoquant appartient au groupe `sudo` et peut avoir "
    "d'autres règles sudoers ; cette capacité générale relève de la frontière de "
    "confiance root déclarée (C8) et C06 ne la claim pas absente.",
    "IC-T9 : les relevés ponctuels (cgroup.procs, scans UID, systemd-cgls) ne "
    "remplacent pas l'exclusion ; l'exclusion est établie par la voie de "
    "lancement unique contrainte par le verrou root, les relevés ne sont que "
    "complémentaires.",
    "le scénario C est construit volontairement (API réelles : événement et "
    "Finding persistés, liaison non appelée) : sa classification FAIL est la "
    "détection négative attendue, conservée FAIL dans la preuve, ce n'est pas "
    "un défaut du produit ; le verdict global PASS qualifie les cas positifs "
    "A/B et exige exactement un cas C FAIL (jamais de conversion d'un FAIL réel).",
    "l'absence de session interactive est vérifiée par le shell nologin, le "
    "mot de passe verrouillé, lastlog, who et l'absence de clés/cron/at/services "
    "user ; le journal binaire complet du système n'est pas parcouru.",
)


def _utcnow() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="microseconds")


def _load_json(path: Path):
    try:
        with open(path, "r", encoding="utf-8") as handle:
            return json.load(handle)
    except (OSError, ValueError) as exc:
        return {"__error__": "%s: %s" % (path, exc)}


def _get(container, name, default=None):
    if not isinstance(container, dict):
        return default
    return container.get(name, default)


def _ok(check_id: str, detail: str) -> dict:
    return {"id": check_id, "status": "PASS", "detail": detail}


def _blocked(row_id: str, detail: str) -> dict:
    return {"id": row_id, "status": "BLOCKED", "detail": detail}


def _fail(row_id: str, detail: str) -> dict:
    return {"id": row_id, "status": "FAIL", "detail": detail}


def _mode_is(stat_mode: object, expected: str) -> bool:
    return isinstance(stat_mode, str) and stat_mode == expected


def probe_lock_held(path: str = LOCK_PATH) -> dict:
    """Sonde indépendante du juge : le verrou est-il détenu à cet instant ?

    Le lanceur tient le verrou exclusif pendant tout le jugement et le
    scellement. Le juge ouvre le fichier (jamais de création, jamais de suivi
    de lien) et tente un `flock(LOCK_EX|LOCK_NB)` :

    - échec `EWOULDBLOCK`/`EAGAIN` → le verrou est réellement détenu par le
      lanceur (`held=True`) ; c'est la preuve de maintien au moment du jugement ;
    - acquisition → le verrou n'est pas tenu (`held=False`) ; on le relâche
      aussitôt, sans effet sur un éventuel détenteur ;
    - toute autre erreur (fichier absent, lien, permissions, mode non conforme)
      → `held=None` : aucune preuve, le contrôle I06 reste fail-closed.

    Le fichier doit être un fichier régulier 0600. En root (juge réel), il doit
    aussi appartenir à root:root ; cette exigence est vérifiée quand le juge
    tourne effectivement en root, sans rendre la sonde inutilisable en test
    non privilégié.
    """
    result = {"path": str(path), "held": None, "detail": "",
              "checked_at": _utcnow()}
    try:
        fd = os.open(path, os.O_RDWR | getattr(os, "O_NOFOLLOW", 0))
    except OSError as exc:
        result["detail"] = "ouverture du verrou impossible: %s" % exc
        return result
    try:
        try:
            info = os.fstat(fd)
        except OSError as exc:
            result["detail"] = "fstat du verrou impossible: %s" % exc
            return result
        if not stat.S_ISREG(info.st_mode):
            result["detail"] = "le verrou n'est pas un fichier régulier"
            return result
        if (info.st_mode & 0o777) != 0o600:
            result["detail"] = "mode du verrou %s != 0o600" % oct(info.st_mode & 0o777)
            return result
        if os.geteuid() == 0 and (info.st_uid != 0 or info.st_gid != 0):
            result["detail"] = "verrou non root:root (uid=%s gid=%s)" % (
                info.st_uid, info.st_gid)
            return result
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            if exc.errno in (errno.EWOULDBLOCK, errno.EAGAIN):
                result["held"] = True
                result["detail"] = "flock détenu (EWOULDBLOCK)"
            else:
                result["detail"] = "flock impossible: %s" % exc
            return result
        # Acquisition : le verrou n'était pas tenu. On relâche notre propre
        # verrou (aucun effet sur un autre détenteur éventuel).
        try:
            fcntl.flock(fd, fcntl.LOCK_UN)
        except OSError:
            pass
        result["held"] = False
        result["detail"] = "flock acquis : verrou non détenu au jugement"
        return result
    finally:
        try:
            os.close(fd)
        except OSError:
            pass


# ---------------------------------------------------------------------------
# Checks d'isolation I01–I10 (table des preuves C8 §7.4)
# ---------------------------------------------------------------------------

def check_i01_account(obs: dict) -> dict:
    account = _get(obs, "account")
    if not isinstance(account, dict):
        return _blocked("I01", "observations du compte absentes")
    name = account.get("name", "")
    run_id = obs.get("run_id", "")
    expected_name = ACCOUNT_PREFIX + run_id.replace("-", "")[:12]
    problems = []
    if not re.fullmatch(ACCOUNT_NAME_RE, name or ""):
        problems.append("nom %r hors convention %s" % (name, ACCOUNT_NAME_RE))
    elif name != expected_name:
        problems.append("nom %r non lié au run_id %r" % (name, run_id))
    if account.get("absent_before") is not True:
        problems.append("compte pas vérifié absent avant le run")
    if not account.get("deleted_at"):
        problems.append("suppression du compte non consignée")
    if account.get("absent_after") is not True:
        problems.append("absence du compte après suppression non vérifiée")
    if account.get("home_removed") is not True:
        problems.append("HOME du compte non supprimé")
    if problems:
        return _fail("I01", "; ".join(problems))
    return _ok("I01",
              "compte %s unique (uid %s), absent avant, supprimé après, HOME retiré"
              % (name, account.get("uid")))


def check_i02_no_human_use(obs: dict, payload: object) -> dict:
    account = _get(obs, "account")
    if not isinstance(account, dict):
        return _blocked("I02", "observations du compte absentes")
    problems = []
    if account.get("shell") != "/usr/sbin/nologin":
        problems.append("shell %r non interactif attendu /usr/sbin/nologin" % (account.get("shell"),))
    if account.get("shadow_locked") is not True:
        problems.append("mot de passe non vérifié verrouillé")
    for key, label in (
        ("no_ssh_dir", "aucune clé d'accès"),
        ("no_cron", "aucune entrée cron"),
        ("no_at", "aucune tâche at"),
        ("no_systemd_user_units", "aucun service/timer user"),
    ):
        if account.get(key) is not True:
            problems.append("%s non établi" % label)
    if account.get("lastlog_never") is not True:
        problems.append("lastlog ne prouve pas l'absence de connexion")
    who = account.get("who_during_run")
    if not isinstance(who, list) or who:
        problems.append("session visible pendant le run: %r" % (who,))
    if isinstance(payload, dict):
        if _get(_get(payload, "env_checks"), "uid_matches") is not True:
            problems.append("UID du driver non conforme")
        if _get(_get(payload, "env_checks"), "not_root") is not True:
            problems.append("le driver tourne en root")
    else:
        problems.append("preuve du driver absente : usage du compte non établi")
    if problems:
        return _fail("I02", "; ".join(problems))
    return _ok("I02",
              "compte sans usage humain ni automatique : shell nologin, mot de passe "
              "verrouillé, aucune clé/cron/at/service, jamais connecté, aucune session")


def check_i03_launcher(obs: dict) -> dict:
    record = _get(obs, "install_record")
    launcher = _get(obs, "launcher_file")
    if not isinstance(record, dict) or not isinstance(launcher, dict):
        return _blocked("I03", "observations du lanceur absentes")
    problems = []
    if launcher.get("path") != LAUNCHER_PATH:
        problems.append("chemin du lanceur %r attendu %r" % (launcher.get("path"), LAUNCHER_PATH))
    if launcher.get("uid") != 0 or launcher.get("gid") != 0:
        problems.append("lanceur non root:root")
    if not _mode_is(launcher.get("mode"), "0o755"):
        problems.append("mode du lanceur %r attendu 0o755" % (launcher.get("mode"),))
    if launcher.get("is_file") is not True or launcher.get("is_symlink") is not False:
        problems.append("lanceur non fichier régulier ou lien symbolique")
    parents = launcher.get("parents")
    if not isinstance(parents, list) or not parents:
        problems.append("parents du lanceur non relevés")
    else:
        for parent in parents:
            if parent.get("uid") != 0:
                problems.append("parent %r non root" % parent.get("path"))
            if parent.get("group_writable") or parent.get("other_writable"):
                problems.append("parent %r inscriptible par un non-root" % parent.get("path"))
            if parent.get("is_symlink") is not False:
                problems.append("parent %r est un lien symbolique" % parent.get("path"))
    if record.get("match") is not True:
        problems.append("empreinte du lanceur (%s) != enregistrement d'installation (%s)"
                        % (record.get("launcher_sha256_actual"), record.get("launcher_sha256_expected")))
    # Juge de confiance : le code Python exécuté en root à chaque run est installé
    # root-owned (0444) hors du dépôt et son empreinte est revérifiée. La preuve
    # doit être autonome sur ce point (le lanceur a déjà échoué en BLOCKED si non
    # conforme, mais le juge le reconstitue depuis les observations).
    trusted = record.get("trusted")
    if not isinstance(trusted, dict) or trusted.get("all_ok") is not True:
        problems.append("juge de confiance non établi (install_record.trusted.all_ok)")
    else:
        files = trusted.get("files")
        if not isinstance(files, dict):
            problems.append("juge de confiance : relevés par fichier absents")
        else:
            for name in TRUSTED_FILES:
                entry = files.get(name)
                if not isinstance(entry, dict) or entry.get("ok") is not True or entry.get("match") is not True:
                    problems.append("juge de confiance : %s non conforme (root-owned/empreinte)" % name)
    if problems:
        return _fail("I03", "; ".join(problems))
    return _ok("I03",
              "lanceur %s root:root 0755, parents non inscriptibles, empreinte "
              "%s conforme ; juge de confiance %s root:root 0444, empreintes conformes "
              "(code du dépôt jamais exécuté en root)"
              % (LAUNCHER_PATH, record.get("launcher_sha256_actual", "")[:16],
                 record.get("trusted", {}).get("dir", "installé")))


def check_i04_lock_file(obs: dict) -> dict:
    lock = _get(obs, "lock")
    if not isinstance(lock, dict):
        return _blocked("I04", "observations du verrou absentes")
    problems = []
    if lock.get("path") != LOCK_PATH:
        problems.append("chemin du verrou %r attendu %r" % (lock.get("path"), LOCK_PATH))
    if lock.get("is_file") is not True or lock.get("is_symlink") is not False:
        problems.append("verrou non fichier régulier ou lien symbolique")
    if lock.get("uid") != 0 or lock.get("gid") != 0:
        problems.append("verrou non root:root")
    if not _mode_is(lock.get("mode"), "0o600"):
        problems.append("mode du verrou %r attendu 0o600" % (lock.get("mode"),))
    if problems:
        return _fail("I04", "; ".join(problems))
    return _ok("I04", "verrou %s root:root 0600, fichier régulier, chemin unique" % LOCK_PATH)


def check_i05_no_other_path(obs: dict) -> dict:
    sudoers = _get(obs, "sudoers")
    record = _get(obs, "install_record")
    if not isinstance(sudoers, dict) or not isinstance(record, dict):
        return _blocked("I05", "observations sudoers absentes")
    problems = []
    if sudoers.get("uid") != 0 or not _mode_is(sudoers.get("mode"), "0o440"):
        problems.append("fragment sudoers non root:root 0440")
    if sudoers.get("is_file") is not True or sudoers.get("is_symlink") is not False:
        problems.append("fragment sudoers non fichier régulier")
    rules = sudoers.get("rules")
    expected_rule = "%s ALL=(root) %s" % (record.get("sudo_rule_user", ""), LAUNCHER_PATH)
    if not isinstance(rules, list) or rules != [expected_rule]:
        problems.append("règles %r attendues exactement [%r]" % (rules, expected_rule))
    # assertion explicite : aucune élévation sans mot de passe (NOPASSWD). La
    # correspondance exacte attendue ci-dessus l'exclut déjà, mais on le vérifie
    # aussi directement pour que la preuve soit autonome sur ce point.
    if isinstance(rules, list) and any("NOPASSWD" in str(rule).upper() for rule in rules):
        problems.append("règle sudoers avec NOPASSWD (élévation sans mot de passe) détectée")
    if sudoers.get("visudo_check") is not True:
        problems.append("validation visudo non effectuée")
    mentions = sudoers.get("other_fragments_mentioning_c06")
    if not isinstance(mentions, list) or mentions:
        problems.append("autres fragments sudoers visant c06: %r" % (mentions,))
    if record.get("sudoers_match") is not True:
        problems.append("empreinte du fragment sudoers != enregistrement d'installation")
    if problems:
        return _fail("I05", "; ".join(problems))
    return _ok("I05",
              "voie d'élévation C06 étroite : règle unique limitée au lanceur %r, "
              "sans NOPASSWD (mot de passe saisi par l'utilisateur dans son terminal, "
              "jamais consigné), visudo validé, aucun autre fragment ne vise c06. La "
              "capacité générale d'administration (groupe sudo de l'utilisateur, autres "
              "règles sudoers) relève de la frontière de confiance root déclarée (C8) "
              "et n'est pas la voie C06 : elle est hors du périmètre de ce check." % expected_rule)


def check_i06_lock_maintenance(obs: dict, lock_probe: object = None) -> dict:
    """I06 — acquisition et maintien du verrou (avant 1er processus, jugement, après).

    Le juge s'exécute pendant que le lanceur tient encore le verrou : il ne peut
    donc pas exiger un `released_at` (ce serait un état futur fictif). Il
    vérifie l'état réel au jugement — fichier intact root:root 0600, verrou
    encore tenu — puis une sonde flock indépendante confirme ce maintien. La
    libération réelle est consignée après scellement dans le journal root du
    lanceur (`release-<run_id>.json`), pas réinjectée dans le bundle.
    """
    lock = _get(obs, "lock")
    account = _get(obs, "account")
    if not isinstance(lock, dict) or not isinstance(account, dict):
        return _blocked("I06", "observations verrou/compte absentes")
    problems = []
    acquired = lock.get("acquired_at")
    created = account.get("created_at")
    if not acquired:
        problems.append("acquisition du verrou non consignée")
    elif created and acquired > created:
        problems.append("verrou acquis après la création du compte")
    if lock.get("acquired_before_account_creation") is not True:
        problems.append("ordre verrou-avant-compte non établi")
    probe = _get(lock, "probe_mid_run")
    if not isinstance(probe, dict) or probe.get("ran") is not True:
        problems.append("sonde de second lancement non exécutée")
    elif probe.get("refused") is not True or probe.get("exit_code") != VERDICT_CODES["BLOCKED"]:
        problems.append("second lancement non refusé: %r" % (probe,))
    after = _get(lock, "after_run")
    if not isinstance(after, dict) or after.get("exists") is not True:
        problems.append("verrou absent après le run")
    else:
        if after.get("uid") != 0 or after.get("gid") != 0 or not _mode_is(after.get("mode"), "0o600"):
            problems.append("verrou altéré après le run: %r" % (after,))
    if lock.get("held_at_judgment") is not True:
        problems.append("maintien du verrou au jugement non établi")
    if "released_at" in lock:
        # Un released_at avant la fin du jugement serait un état futur présenté
        # comme déjà réalisé : la séquence est fausse, donc aucune preuve.
        problems.append("libération du verrou consignée avant la fin du jugement")
    if not isinstance(lock_probe, dict):
        problems.append("sonde indépendante du verrou au jugement absente")
    elif lock_probe.get("held") is not True:
        problems.append("verrou non démontré tenu au jugement (sonde: %r)"
                        % (lock_probe.get("detail") or lock_probe,))
    if problems:
        return _fail("I06", "; ".join(problems))
    return _ok("I06",
              "verrou acquis avant le premier processus, second lancement refusé "
              "(sonde), fichier root:root 0600 intact au jugement, maintien confirmé "
              "par une sonde flock indépendante du juge pendant le scellement ; "
              "libération réelle consignée après scellement dans le journal root")


def check_i07_cgroup(obs: dict, payload: object) -> dict:
    cgroup = _get(obs, "cgroup")
    if not isinstance(cgroup, dict):
        return _blocked("I07", "observations cgroup absentes")
    account_name = _get(_get(obs, "account"), "name", "")
    expected_unit = account_name + ".scope"
    # Le chemin cgroup réel doit provenir de ControlGroup (systemctl show) et être
    # vérifié : un scope système appartient à system.slice (pas à la racine du
    # cgroup v2). Chemin non vérifiable => BLOCKED (on ne devine pas, on ne PASS
    # pas sur un chemin non établi).
    control_group = cgroup.get("control_group")
    if cgroup.get("control_group_verified") is not True:
        return _blocked("I07", "ControlGroup du scope non vérifiable (%r) : chemin sysfs non établi"
                        % (control_group,))
    if not isinstance(control_group, str) or not control_group.startswith("/"):
        return _blocked("I07", "ControlGroup invalide: %r" % (control_group,))
    if not control_group.endswith("/" + expected_unit):
        return _blocked("I07", "ControlGroup %r ne vise pas le scope %r"
                        % (control_group, expected_unit))
    # Cohérence : le sysfs réellement lu doit être dérivé de ControlGroup.
    expected_sysfs = "/sys/fs/cgroup/" + control_group.lstrip("/")
    if cgroup.get("sysfs_path") != expected_sysfs:
        return _blocked("I07", "chemin sysfs consigné %r != dérivé de ControlGroup %r"
                        % (cgroup.get("sysfs_path"), expected_sysfs))
    problems = []
    if cgroup.get("unit") != expected_unit:
        problems.append("unité %r attendue %r" % (cgroup.get("unit"), expected_unit))
    if cgroup.get("sysfs_existed") is not True:
        problems.append("cgroup sysfs du scope non observé")
    if cgroup.get("delegate") != "no":
        problems.append("Delegate=%r attendu no" % (cgroup.get("delegate"),))
    expected_cgroup = cgroup.get("expected_cgroup_path")
    if not expected_cgroup:
        problems.append("chemin cgroup attendu non consigné")
    elif expected_cgroup != "0::" + control_group:
        problems.append("chemin cgroup attendu %r != 0::%r" % (expected_cgroup, control_group))
    if not isinstance(cgroup.get("procs_start"), list):
        problems.append("cgroup.procs au démarrage non consigné")
    during = cgroup.get("procs_during")
    if not isinstance(during, list) or not during:
        problems.append("cgroup.procs pendant le run non consigné")
    if cgroup.get("procs_end") != []:
        problems.append("cgroup.procs final non vide: %r" % (cgroup.get("procs_end"),))
    for label in ("cgls_start", "cgls_during", "cgls_end"):
        if not isinstance(cgroup.get(label), str) or not cgroup[label].strip():
            problems.append("relevé systemd-cgls %s manquant" % label)
    # Le relevé intermédiaire doit avoir été pris pendant que le scope était
    # peuplé : traçabilité du déclencheur, horodatage antérieur à la fin du
    # driver, et corrélation avec les PID réellement observés dans cgroup.procs.
    trigger = cgroup.get("cgls_during_trigger")
    if trigger not in ("process-observed", "periodic"):
        problems.append("traçabilité du relevé systemd-cgls during absente (trigger=%r)"
                        % (trigger,))
    during_at = cgroup.get("cgls_during_at")
    driver_exit = _get(_get(obs, "driver"), "exit_observed_at")
    if not isinstance(during_at, str) or not during_at:
        problems.append("horodatage du relevé systemd-cgls during absent")
    elif not isinstance(driver_exit, str) or not driver_exit:
        problems.append("fin du driver non horodatée : relevé during non corrélé")
    elif during_at > driver_exit:
        problems.append("relevé systemd-cgls during postérieur à la fin du driver")
    during_pids = cgroup.get("cgls_during_procs")
    if not isinstance(during_pids, list) or not during_pids:
        problems.append("processus du relevé systemd-cgls during non consignés")
    else:
        observed_pids = set()
        for entry in cgroup.get("procs_during") or []:
            if isinstance(entry, dict) and isinstance(entry.get("procs"), list):
                observed_pids.update(entry["procs"])
        if not set(during_pids) & observed_pids:
            problems.append("relevé systemd-cgls during non corrélé aux processus observés")
    if isinstance(cgroup.get("cgls_during"), str) and cgroup["cgls_during"].startswith(
            ("systemd-cgls échec", "scope déjà collecté")):
        problems.append("relevé systemd-cgls during inexploitable")
    if not isinstance(payload, dict):
        problems.append("preuve du driver absente : rattachement cgroup non établi")
    else:
        if payload.get("cgroup") != expected_cgroup:
            problems.append("cgroup du driver %r != %r" % (payload.get("cgroup"), expected_cgroup))
        if payload.get("cap_eff") != CAP_EFF_ZERO:
            problems.append("CapEff %r non nul" % (payload.get("cap_eff"),))
        descendants = payload.get("descendants")
        if not isinstance(descendants, list) or len(descendants) < 2:
            problems.append("descendants insuffisants: %r" % (descendants,))
        else:
            for descendant in descendants:
                if descendant.get("cgroup") != expected_cgroup:
                    problems.append("descendant %s hors du groupe: %r"
                                    % (descendant.get("pid"), descendant.get("cgroup")))
    if problems:
        return _fail("I07", "; ".join(problems))
    return _ok("I07",
              "scope %s dédié (ControlGroup %r vérifié, sysfs %s), Delegate=no, CapEff "
              "nul, cgroup.procs suivi au démarrage/pendant/fin, descendants setsid+double "
              "fork rattachés par le noyau (%d relevés)"
              % (expected_unit, control_group, expected_sysfs, len(during)))


def check_i08_no_outsider(obs: dict) -> dict:
    scans = _get(obs, "uid_scans")
    if not isinstance(scans, list) or not scans:
        return _blocked("I08", "scans UID absents")
    labels = [scan.get("label") for scan in scans if isinstance(scan, dict)]
    for required in ("start", "during", "end"):
        if required not in labels:
            return _fail("I08", "scan UID %s manquant" % required)
    problems = []
    cgroup = _get(obs, "cgroup")
    expected_cgroup = _get(cgroup, "expected_cgroup_path")
    for scan in scans:
        label = scan.get("label")
        entries = scan.get("entries")
        if not isinstance(entries, list):
            problems.append("scan %s : entrées illisibles" % label)
            continue
        if label in ("start", "end"):
            if entries:
                problems.append("scan %s non vide: %r" % (label, entries))
        else:
            if not entries:
                problems.append("scan %s vide : processus du run non observés" % label)
            for entry in entries:
                if entry.get("cgroup") != expected_cgroup:
                    problems.append("processus %s hors du groupe: %r" % (entry.get("pid"), entry.get("cgroup")))
    if problems:
        return _fail("I08", "; ".join(problems))
    return _ok("I08",
              "aucun processus du UID du run hors du groupe sur toute la fenêtre "
              "(scans start/during/end, %d échantillons pendant)"
              % len([s for s in scans if s.get("label") == "during"]))


def check_i09_verified_termination(obs: dict, payload: object) -> dict:
    account = _get(obs, "account")
    driver = _get(obs, "driver")
    cgroup = _get(obs, "cgroup")
    if not all(isinstance(item, dict) for item in (account, driver, cgroup)):
        return _blocked("I09", "observations compte/driver/cgroup absentes")
    problems = []
    exit_code = driver.get("exit_code")
    if exit_code is None:
        problems.append("sortie du driver non observée")
    if driver.get("timed_out") is not False:
        problems.append("driver en timeout ou timeout non établi")
    if cgroup.get("procs_end") != []:
        problems.append("groupe non vide avant suppression: %r" % (cgroup.get("procs_end"),))
    scans = _get(obs, "uid_scans")
    end_scan = [s for s in scans if isinstance(s, dict) and s.get("label") == "end"] if isinstance(scans, list) else []
    if not end_scan or end_scan[0].get("entries") != []:
        problems.append("processus résiduels du UID avant suppression")
    finished = _get(payload, "finished_at") if isinstance(payload, dict) else driver.get("exit_observed_at")
    deleted = account.get("deleted_at")
    if not finished or not deleted:
        problems.append("horodatages fin/suppression manquants")
    elif deleted < finished:
        problems.append("suppression avant la fin vérifiée du driver")
    if account.get("absent_after") is not True or account.get("home_removed") is not True:
        problems.append("suppression du compte ou du HOME non vérifiée")
    if problems:
        return _fail("I09", "; ".join(problems))
    return _ok("I09",
              "fin vérifiée (groupe vide, aucun processus résiduel, sortie %s) avant "
              "suppression du compte, du HOME et du répertoire" % (exit_code,))


def check_i10_database(obs: dict, payload: object) -> dict:
    audit = _get(obs, "db_audit")
    if not isinstance(payload, dict):
        return _blocked("I10", "preuve du driver absente : base non vérifiée")
    problems = []
    verification = payload.get("db_verification")
    if not isinstance(verification, list):
        problems.append("vérifications de base absentes")
        verification = []
    roles = {}
    for item in verification:
        if isinstance(item, dict) and item.get("role") in ("sentinel", "session"):
            roles[item["role"]] = item
        if isinstance(item, dict) and item.get("role") == "home_scan":
            if item.get("stray_databases"):
                problems.append("bases inattendues sous le HOME: %r" % (item["stray_databases"],))
    for role in ("sentinel", "session"):
        item = roles.get(role)
        if not isinstance(item, dict):
            problems.append("vérification de base %s absente" % role)
            continue
        if item.get("paths_match") is not True:
            problems.append("base %s : chemin ouvert %r != attendu %r"
                            % (role, item.get("pragma_path"), item.get("expected_path")))
        if item.get("under_home") is not True:
            problems.append("base %s hors du HOME du run" % role)
        stat = _get(item, "stat")
        if not _mode_is(_get(stat, "mode"), "0o600"):
            problems.append("base %s : mode %r attendu 0o600" % (role, _get(stat, "mode")))
        if _get(stat, "uid") != payload.get("uid"):
            problems.append("base %s : propriétaire %r inattendu" % (role, _get(stat, "uid")))
        for sibling in item.get("wal_shm") or []:
            if not _mode_is(_get(sibling, "mode"), "0o600"):
                problems.append("base %s : WAL/SHM mode %r attendu 0o600"
                                % (role, _get(sibling, "mode")))
    queries = _get(payload, "queries")
    if _get(queries, "exact") != C06_EVENT_QUERY:
        problems.append("requête utilisée %r != requête exacte du contrat" % (_get(queries, "exact"),))
    # Contrôle indépendant côté root des fichiers réellement présents sous le HOME.
    if not isinstance(audit, dict):
        problems.append("audit root des bases absent")
    else:
        files = audit.get("files")
        if not isinstance(files, list) or len(files) < 2:
            problems.append("audit root : moins de deux bases sous le HOME")
            files = files if isinstance(files, list) else []
        home = _get(obs, "account", {}).get("home", "")
        for entry in files:
            path = _get(entry, "path", "")
            if not _mode_is(_get(entry, "mode"), "0o600"):
                problems.append("audit root : %s mode %r attendu 0o600" % (path, _get(entry, "mode")))
            if _get(entry, "uid") != _get(_get(obs, "account"), "uid"):
                problems.append("audit root : %s propriétaire inattendu" % path)
            if home and not str(path).startswith(home + "/"):
                problems.append("audit root : %s hors du HOME" % path)
        if audit.get("stray_outside_netlab"):
            problems.append("audit root : bases hors .netlab: %r" % (audit["stray_outside_netlab"],))
        sentinel_seen = any(".netlab/sentinel/" in _get(entry, "path", "") for entry in files)
        session_seen = any(".netlab/sessions/" in _get(entry, "path", "") for entry in files)
        if not sentinel_seen:
            problems.append("audit root : base sentinel absente")
        if not session_seen:
            problems.append("audit root : base de session absente")
    if problems:
        return _fail("I10", "; ".join(problems))
    return _ok("I10",
              "bases temporaires dédiées vérifiées doublement : PRAGMA database_list + "
              "realpath + stat côté driver (0600, sous HOME, requête exacte) et audit "
              "root indépendant des fichiers présents")


# ---------------------------------------------------------------------------
# Assemblage du verdict
# ---------------------------------------------------------------------------

def build_isolation(obs: dict, payload: object, lock_probe: object = None) -> list:
    return [
        check_i01_account(obs),
        check_i02_no_human_use(obs, payload),
        check_i03_launcher(obs),
        check_i04_lock_file(obs),
        check_i05_no_other_path(obs),
        check_i06_lock_maintenance(obs, lock_probe),
        check_i07_cgroup(obs, payload),
        check_i08_no_outsider(obs),
        check_i09_verified_termination(obs, payload),
        check_i10_database(obs, payload),
    ]


def build_functional(obs: dict, payload: object, envelope_error: object,
                     classifications: list) -> dict:
    driver = _get(obs, "driver") if isinstance(obs, dict) else {}
    driver_exit = _get(driver, "exit_code")
    completed = (
        envelope_error is None
        and isinstance(payload, dict)
        and payload.get("exit_code") == 0
        and not payload.get("error")
        and driver_exit == 0
        and _get(driver, "timed_out") is False
    )
    if isinstance(payload, dict):
        expected = payload.get("expected_event_count", 0)
        e_new_ids = payload.get("e_new_ids") or []
        findings = payload.get("findings") or []
    else:
        expected = 0
        e_new_ids = []
        findings = []
    counts = {"A": 0, "B": 0, "C": 0, "UNATTRIBUTABLE": 0}
    for row in classifications:
        counts[row["case"]] = counts.get(row["case"], 0) + 1
    return {
        "driver_exit_code": driver_exit if isinstance(driver_exit, int) else -1,
        "driver_completed": bool(completed),
        "expected_events": expected if isinstance(expected, int) else 0,
        "e_new_events": len(e_new_ids),
        "findings_count": len(findings) if isinstance(findings, list) else 0,
        "cases_a": counts["A"],
        "cases_b": counts["B"],
        "cases_c": counts["C"],
        "unattributable": counts["UNATTRIBUTABLE"],
    }


def build_classifications(payload: object) -> tuple:
    """Classe chaque événement de E_new. Retourne (classifications, compteurs)."""
    counts = {"A": 0, "B": 0, "C": 0, "UNATTRIBUTABLE": 0}
    if not isinstance(payload, dict):
        return [], counts
    rows = payload.get("e_new_rows") or []
    ids = payload.get("e_new_ids") or []
    findings = payload.get("findings") or []
    classifications = [classify_event(row, findings) for row in rows if isinstance(row, dict)]
    if sorted(str(item) for item in ids) != sorted(str(row.get("id")) for row in rows):
        classifications.append({
            "event_id": "<delta-interne>",
            "event_type": "-",
            "case": "UNATTRIBUTABLE",
            "verdict": "BLOCKED",
            "reasons": ["delta interne incohérent : e_new_ids (%d) != e_new_rows (%d)"
                        % (len(ids), len(rows))],
        })
    for row in classifications:
        counts[row["case"]] = counts.get(row["case"], 0) + 1
    return classifications, counts


def digest_evidence_files(run_dir: Path) -> dict:
    files = {}
    for path in sorted(run_dir.rglob("*")):
        if not path.is_file():
            continue
        relative = path.relative_to(run_dir).as_posix()
        if relative in OUTPUT_NAMES or relative == JUDGE_LOG_NAME:
            continue
        try:
            files[relative] = sha256_hex(path.read_bytes())
        except OSError:
            files[relative] = "UNREADABLE"
    return files


def write_outputs(run_dir: Path, proof_doc: dict, verdict_doc: dict) -> None:
    proof_path = run_dir / "c06-linux-proof.json"
    with open(proof_path, "w", encoding="utf-8") as handle:
        json.dump(proof_doc, handle, indent=2, sort_keys=True)
        handle.write("\n")
    os.chmod(proof_path, 0o644)
    verdict_path = run_dir / "verdict.json"
    with open(verdict_path, "w", encoding="utf-8") as handle:
        json.dump(verdict_doc, handle, indent=2, sort_keys=True)
        handle.write("\n")
    os.chmod(verdict_path, 0o644)
    manifest = {"files": {}}
    for path in sorted(run_dir.rglob("*")):
        if not path.is_file():
            continue
        relative = path.relative_to(run_dir).as_posix()
        if relative == "manifest.json":
            continue
        try:
            manifest["files"][relative] = sha256_hex(path.read_bytes())
        except OSError:
            manifest["files"][relative] = "UNREADABLE"
    manifest_path = run_dir / "manifest.json"
    with open(manifest_path, "w", encoding="utf-8") as handle:
        json.dump(manifest, handle, indent=2, sort_keys=True)
        handle.write("\n")
    os.chmod(manifest_path, 0o644)


def verify_run(run_dir: Path, nonce: str, lock_probe: object = None) -> tuple:
    """Juge complet. Retourne (verdict, code, proof_doc, verdict_doc, erreurs).

    `lock_probe` est injectable pour les tests ; en production il est omis et la
    sonde réelle `probe_lock_held(LOCK_PATH)` est exécutée pendant que le
    lanceur tient le verrou. Une sonde non concluante ne donne jamais PASS.
    """
    errors = []
    obs = _load_json(run_dir / "launcher-observations.json")
    if "__error__" in obs:
        errors.append(obs["__error__"])
        obs = {}
    if obs.get("magic") != OBSERVATIONS_MAGIC or obs.get("version") != 1:
        errors.append("observations du lanceur absentes ou d'un autre protocole")

    run_id = obs.get("run_id", "")
    payload = None
    envelope_error = "preuve du driver absente"
    envelope_path = run_dir / "driver-evidence.json"
    if envelope_path.is_file():
        envelope = _load_json(envelope_path)
        if "__error__" in envelope:
            envelope_error = envelope["__error__"]
        elif not nonce:
            envelope_error = "nonce du run absent : enveloppe non vérifiable"
        else:
            payload, envelope_error = verify_driver_envelope(envelope, nonce, run_id)
            if envelope_error:
                payload = None
    else:
        errors.append("enveloppe du driver absente: %s" % envelope_path)

    if lock_probe is None:
        lock_probe = probe_lock_held(LOCK_PATH)
    isolation = build_isolation(obs, payload, lock_probe)
    classifications, _counts = build_classifications(payload)
    functional = build_functional(obs, payload, envelope_error, classifications)

    verdict, code = decide_verdict(isolation, functional, classifications)
    if errors:
        # Des erreurs structurelles restent BLOCKED quel que soit le calcul.
        if verdict == "PASS":
            verdict, code = "BLOCKED", VERDICT_CODES["BLOCKED"]

    context_source = _get(obs, "context")
    context_members = {
        "os": "NOT ESTABLISHED", "kernel": "NOT ESTABLISHED", "runtime": "NOT ESTABLISHED",
        "interface": "NOT ESTABLISHED", "repo_commit": "NOT ESTABLISHED", "repo_dirty": False,
        "repo_path": "NOT ESTABLISHED", "suite_version": SUITE_VERSION,
        "launcher_path": LAUNCHER_PATH, "launcher_sha256": "NOT ESTABLISHED",
        "sudoers_sha256": "NOT ESTABLISHED", "runtime_python": "NOT ESTABLISHED",
        "sudo_user": "NOT ESTABLISHED", "started_at": "NOT ESTABLISHED",
        "finished_at": "NOT ESTABLISHED",
    }
    if isinstance(context_source, dict):
        for name in list(context_members):
            if name in context_source:
                context_members[name] = context_source[name]
    context_members["suite_version"] = SUITE_VERSION

    limitations = list(FIXED_LIMITATIONS)
    for row in isolation:
        if row["status"] != "PASS":
            limitations.append("isolation %s=%s : %s" % (row["id"], row["status"], row["detail"]))
    if envelope_error:
        limitations.append("preuve du driver non authentifiée : %s" % envelope_error)
    for error in errors:
        limitations.append("erreur structurelle : %s" % error)

    evidence_files = digest_evidence_files(run_dir)
    proof_doc = {
        "magic": PROOF_MAGIC,
        "version": PROOF_VERSION,
        "run_id": run_id or "NOT ESTABLISHED",
        "suite_version": SUITE_VERSION,
        "date": _utcnow(),
        "verdict": verdict,
        "code": code,
        "context": context_members,
        "isolation": isolation,
        "functional": functional,
        "event_classifications": classifications,
        "limitations": limitations,
        "evidence_files": evidence_files,
    }
    try:
        validate_proof_document(proof_doc)
    except ProofError as exc:
        errors.append("document de preuve invalide: %s" % exc)
        verdict, code = "BLOCKED", VERDICT_CODES["BLOCKED"]
        proof_doc["verdict"] = verdict
        proof_doc["code"] = code
        proof_doc["limitations"].append("document de preuve invalidé à la validation finale: %s" % exc)

    verdict_doc = {
        "run_id": proof_doc["run_id"],
        "verdict": verdict,
        "code": code,
        "date": proof_doc["date"],
        "suite_version": SUITE_VERSION,
        "isolation": [{"id": row["id"], "status": row["status"]} for row in isolation],
        "functional": {
            "driver_completed": functional["driver_completed"],
            "expected_events": functional["expected_events"],
            "e_new_events": functional["e_new_events"],
            "findings_count": functional["findings_count"],
            "cases_a": functional["cases_a"],
            "cases_b": functional["cases_b"],
            "cases_c": functional["cases_c"],
            "unattributable": functional["unattributable"],
        },
        "evidence_dir": "%s/%s" % (EVIDENCE_DIR, proof_doc["run_id"]),
    }
    validate_verdict_document(verdict_doc)
    return verdict, code, proof_doc, verdict_doc, errors


def main(argv=None) -> int:
    import argparse

    parser = argparse.ArgumentParser(description="Juge final root du run C06 (Lot 4B).")
    parser.add_argument("--run-dir", required=True, help="répertoire d'échange du run")
    args = parser.parse_args(argv)
    run_dir = Path(args.run_dir)
    if not run_dir.is_dir():
        print(json.dumps({"error": "répertoire de run absent: %s" % run_dir}))
        return VERDICT_CODES["BLOCKED"]
    nonce = os.environ.get("SXAG_C06_NONCE", "")
    verdict, code, proof_doc, verdict_doc, errors = verify_run(run_dir, nonce)
    write_outputs(run_dir, proof_doc, verdict_doc)
    summary = {
        "run_id": proof_doc["run_id"],
        "verdict": verdict,
        "code": code,
        "isolation": {row["id"]: row["status"] for row in proof_doc["isolation"]},
        "functional": verdict_doc["functional"],
        "event_classifications": [
            {"event_id": row["event_id"], "case": row["case"], "verdict": row["verdict"]}
            for row in proof_doc["event_classifications"]
        ],
        "errors": errors,
    }
    print(json.dumps(summary, indent=2, sort_keys=True, ensure_ascii=False))
    return code


if __name__ == "__main__":
    raise SystemExit(main())