"""sxag/harness/c06_linux/constants.py — constantes partagées du Lot 4B C06.

Convention : `launcher.py` et `driver.py` sont autonomes (bibliothèque standard
seule) car le lanceur installé est root et son empreinte couvre tout son
comportement ; les valeurs de protocole qu'ils partagent avec ce paquet sont
dupliquées volontairement et vérifiées par `tests/test_sxag_c06_linux.py`
(dérive détectée). Toute modification ici doit être répercutée dans les deux
scripts autonomes.
"""

from __future__ import annotations

SUITE_VERSION = "4b.1"

# chemins système gérés par la méthode (tous root, non inscriptibles par un
# utilisateur ordinaire)
LAUNCHER_PATH = "/usr/local/sbin/sxag-c06-run"
SUDOERS_PATH = "/etc/sudoers.d/sxag-c06"
SUDOERS_DIR = "/etc/sudoers.d"
INSTALL_RECORD_PATH = "/etc/sxag/c06-install.json"
INSTALL_RECORD_DIR = "/etc/sxag"
RUNTIME_ROOT = "/opt/sxag-c06"
RUNTIME_VENV = RUNTIME_ROOT + "/venv"
RUNTIME_PYTHON = RUNTIME_VENV + "/bin/python"
# juge de confiance : code Python exécuté en root, installé root-owned et
# vérifié par empreinte avant chaque run (jamais le code du dépôt utilisateur).
TRUSTED_DIR = RUNTIME_ROOT + "/trusted"
TRUSTED_FILES = ("verify.py", "proof.py", "constants.py")
LOCK_PATH = "/run/lock/sxag-c06-run.lock"
LOCK_DIR = "/run/lock"
STAGING_ROOT = "/run/sxag-c06"
NOLOGIN = "/usr/sbin/nologin"

# convention de nommage du compte ephemere : c06-<12 hex du run_id>
ACCOUNT_PREFIX = "c06-"
ACCOUNT_NAME_RE = r"^c06-[0-9a-f]{12}$"

# requête exacte des événements (étape 11 de la méthode, C8 §7.4) :
# dupliquée dans driver.py ; drift détecté par les tests.
C06_EVENT_QUERY = "SELECT id, timestamp, type, asset_id, details, resolved FROM events ORDER BY id"

# empreintes de protocole (dupliquées dans driver.py et verify/proof)
DRIVER_MAGIC = "sxag-c06-driver-proof-v1"
DRIVER_VERSION = 1
PROOF_MAGIC = "sxag-c06-linux-proof-v1"
PROOF_VERSION = 1

# répertoire de preuve Lot 4B (convention relative au dépôt)
EVIDENCE_DIR = "sxag/evidence/lot-4b"

# versions épinglées du runtime (identiques au venv du dépôt). Clôture d'import
# réelle du driver : sentinel.alerting → sentinel.monitor → detect.tcp_scan /
# sentinel.baseline (typer), core.logger + rich, sentinel.whitelist + PyYAML.
# portalocker/packaging sont hors chaîne (imports locaux de modules non importés).
RUNTIME_PACKAGES = (("rich", "15.0.0"), ("PyYAML", "6.0.3"), ("typer", "0.27.2"))

VERDICTS = ("PASS", "FAIL", "BLOCKED")
VERDICT_CODES = {"PASS": 0, "FAIL": 1, "BLOCKED": 2}
ERROR_CODE = 3

# identifiants des checks d'isolation (table des preuves C8 §7.4, 9 lignes,
# plus la barrière base — étape 10 de la méthode)
C06_CHECK_IDS = (
    "I01",  # compte unique, absent avant, supprimé après
    "I02",  # aucune connexion interactive ni usage automatique du compte
    "I03",  # permissions du lanceur (root:root 0755, parents, empreinte)
    "I04",  # permissions du fichier de verrou (root:root 0600, chemin unique)
    "I05",  # voie d'élévation C06 étroite (règle limitée au lanceur, sans NOPASSWD) ;
            # la capacité générale d'administration (groupe sudo, autres règles)
            # relève de la frontière de confiance root déclarée (C8), hors périmètre C06
    "I06",  # acquisition et maintien du verrou (avant 1er processus, sonde, après)
    "I07",  # groupe de contrôle dédié (Delegate=no, cgroup.procs, descendants)
    "I08",  # aucun processus du UID du run hors du groupe
    "I09",  # terminaison vérifiée avant suppression, suppression vérifiée
    "I10",  # base SQLite temporaire isolée (PRAGMA/realpath/stat)
)

CHECK_STATUSES = ("PASS", "FAIL", "BLOCKED")
CASE_VALUES = ("A", "B", "C", "UNATTRIBUTABLE")
EVENT_VERDICTS = ("PASS", "FAIL", "BLOCKED")

# membres stricts du document de preuve final
PROOF_MEMBERS = (
    "magic",
    "version",
    "run_id",
    "suite_version",
    "date",
    "verdict",
    "code",
    "context",
    "isolation",
    "functional",
    "event_classifications",
    "limitations",
    "evidence_files",
)
CONTEXT_MEMBERS = (
    "os",
    "kernel",
    "runtime",
    "interface",
    "repo_commit",
    "repo_dirty",
    "repo_path",
    "suite_version",
    "launcher_path",
    "launcher_sha256",
    "sudoers_sha256",
    "runtime_python",
    "sudo_user",
    "started_at",
    "finished_at",
)
ISOLATION_MEMBERS = ("id", "status", "detail")
FUNCTIONAL_MEMBERS = (
    "driver_exit_code",
    "driver_completed",
    "expected_events",
    "e_new_events",
    "findings_count",
    "cases_a",
    "cases_b",
    "cases_c",
    "unattributable",
)
CLASSIFICATION_MEMBERS = ("event_id", "event_type", "case", "verdict", "reasons")
VERDICT_DOC_MEMBERS = (
    "run_id",
    "verdict",
    "code",
    "date",
    "suite_version",
    "isolation",
    "functional",
    "evidence_dir",
)
MANIFEST_MEMBERS = ("files",)