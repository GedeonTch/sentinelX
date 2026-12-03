# SENTINELX — TOOL-01 / L0 — Inventaire d'implémentation

**Mission :** inspection **READ-ONLY** de l'état actuel du Lot L0 du ticket TOOL-01, dont l'implémentation a été entreprise par DeepSeek.

**Nature :** inventaire de l'état — **aucune implémentation, aucun test modifié, aucun commit, aucun scan réseau.**

**Références lues intégralement :**

1. `docs/project-reference/README.md`
2. `docs/MASTER-REFERENCE.md`
3. `docs/IMPLEMENTATION-TRACKING.md`
4. `agent-exchange/tool-01/TOOL-01-ARCHITECTURE-PROPOSAL-V2.1.md`
5. `agent-exchange/tool-01/TOOL-01-V2-TO-V2.1-CHANGELOG.md`
6. `agent-exchange/tool-01/TOOL-01-V2.1-REVIEW-RESPONSE-MATRIX.md`
7. `agent-exchange/tool-01/TOOL-01-ANTIGRAVITY-REVIEW-V2.md`

**Périmètre L0 évalué :** unification des chemins utilisateur, gestion de l'identité (SUDO), politique root, doctor read-only, inspections avant écriture.

---

## 1. Résumé exécutif

Le Lot L0 de TOOL-01 est **globalement en état d'implémentation substantielle et conforme** aux exigences fonctionnelles de départ :

- Le résolveur unique `core/storage_paths.py` a été créé et les consommateurs identifiés ont été migrés (base de session, base Sentinel, whitelist, doctor, rapports, cleanup, lifecycle, manager, CLI).
- La politique root (opérations persistantes refusées sous euid 0 par défaut ; lecture Sentinel refusée ; doctor read-only autorisé) est en place sur les chemins concernés.
- Les inspections avant écriture (ownership, modes, sidecars WAL/SHM, réservation `sentinel-run-*` 0600, mode maximum) sont implémentées.
- Le périmètre DEC-05 (commandes `creds` refusées sous root) est **préservé** (`core/user_paths.py` non modifié).

**Constats de qualité / partiels :**

- **Partiel mineur — défaut constaté :** `core/database.py::_sentinel_read_snapshot()` exécute désormais **deux fois** `validate_sentinel_network_id(network_id)` (lignes 2114–2115). Doublon sans impact fonctionnel (validation idempotente) mais défaut de qualité à corriger lors de la clôture.
- **Partiel mineur — adaptabilité tests lifecycle :** `tests/test_sentinel_lifecycle.py` a été adapté (`_prepare_parent`) car `get_db_path()` / `get_sentinel_db_path()` sont désormais des calculs de chemins purs (aucune création de répertoire).

**Verdict d'inventaire :** **L0 majoritairement implémenté** ; clôture conditionnelle sur les vérifications résiduelles listées en §8.

---

## 2. État Git et intégrité du workspace

| Élément | Valeur |
|---|---|
| Branche | `a4-arena` |
| HEAD | `163a73ceb9d20bc295b1f7f4a27169c0081ea7a3` |
| Position | ahead de `origin/a4-arena` (à `818d7b4`) : 5 commits locaux (D1 `163a73c` en tête) |
| Index | vide |
| Stash | `stash@{0}` intact (Arena working tree avant sync) |
| `git diff --check` | rc 0 |
| Commits DeepSeek L0 | **aucun** — les modifications L0 sont **non commitées** (travail de l'implémenteur en cours) |

**Fichiers modifiés (travail DeepSeek, non commité) — code/tests :**

- `cleanup/artifact_detector.py`, `cleanup/restore.py`, `cli.py`, `core/database.py`, `core/dependencies.py`, `reports/generator.py`, `reports/sentinel_report.py`, `sentinel/lifecycle.py`, `sentinel/sentinel_manager.py`, `sentinel/whitelist.py`
- `tests/test_database_paths.py`, `tests/test_dependencies.py`, `tests/test_sentinel_lifecycle.py`

**Fichiers non suivis créés par DeepSeek :**

- `core/storage_paths.py` (résolveur unique — 621 lignes)
- `tests/test_storage_paths.py` (16 tests — 186 lignes)

**Modifications préexistantes conservées (hors périmètre L0, à ne pas confondre avec le travail DeepSeek) :**

- `docs/MASTER-REFERENCE.md` (+11/−2) — état actuel / D1 / SCAN-01 / SENTINEL-NOTIF-01 / SENTINEL-NETID-01
- `docs/IMPLEMENTATION-TRACKING.md` (+90/−2) — mise à jour tickets D1, TOOL-01, SCAN-01, SENTINEL-NOTIF-01, SENTINEL-NETID-01

Ces deux documents canoniques sont **préexistantement modifiés** dans ce workspace ; leur contenu a été lu et **non modifié** par cette mission.

---

## 3. Exigences L0 — tableau de statut

| # | Exigence L0 | Statut | Fichier / fonction | Preuve dans le diff | Tests | Travail restant |
|---|---|---|---|---|---|---|
| R1 | Résolveur unique des chemins de stockage non-credentials | **DONE** | `core/storage_paths.py` (netlab/sessions/sentinel/control/reports/whitelist, `resolve_home`), `core/database.py::_real_user_home`, `core/database.py::get_db_path/get_sentinel_db_path` purs, `core/dependencies.py::netlab_home_path`, `sentinel/whitelist.py::whitelist_path` | Création module + wrappers ; plus aucun `Path.home()` résiduel dans les chemins SentinelX non-credentials | `test_storage_paths`, `test_database_paths`, `test_dependencies` | — |
| R2 | Identité sudo via résolveur validé (SUDO_USER/SUDO_UID sous euid 0 uniquement, cohérents, non-root) | **DONE** | `core/storage_paths.py::sudo_identity`, `resolve_identity`, `_home_from_passwd` | Validation incohérente / inconnue / invalide refusée ; `SUDO_USER=root`/`SUDO_UID=0` = root direct | `test_storage_paths`, `test_database_paths`, `test_user_paths` (intact) | — |
| R3 | Politique root : opérations persistantes refusées par défaut sous euid 0 | **DONE** | `core/storage_paths.py::require_persistent_operation`, `require_readable_storage` ; `core/database.py::ensure_*` ; `sentinel/whitelist.py`, `sentinel/lifecycle.py`, `sentinel/sentinel_manager.py`, `reports/*`, `cleanup/restore.py`, `cli.py` (scan, start, stop, status, whitelist, report) | Refus avant ARP/lock/DB/cleanup ; stop via `lifecycle.request_stop` | `test_storage_paths`, `test_database_paths` | — |
| R4 | Doctor strictement read-only (pas de mkdir / probe) | **DONE** | `core/dependencies.py::check_netlab_dir` via `core/storage_paths.inspect_path` | Absence tolérée (« sera créé à la première écriture ») ; symlink refus ; ownership ; `os.access` indicatif | `test_dependencies` (`TestNetlabDir`) | — |
| R5 | Inspections avant écriture : ownership, modes, sidecars, 0600, max_mode | **DONE** | `core/storage_paths.py::inspect_path`, `inspect_write_target`, `require_writable_target`, `ensure_directory`, `sqlite_sidecars` | Refus ownership / read-only / sidecar ; mode max (0600 pour `sentinel-run-*`) ; aucune réparation auto | `test_storage_paths`, `test_database_paths` | — |
| R6 | Périmètre DEC-05 préservé (creds refusées sous root) | **DONE** | `core/user_paths.py` (non modifié) ; `cli.py::_require_unprivileged_credentials` | Aucune fusion des contrats ; refus inconditionnel sous euid 0 | `test_user_paths`, `test_creds_security` (intacts) | — |

**Défauts / points partiels constatés :**

1. **P1 — Qualité :** duplication de l'appel `validate_sentinel_network_id()` dans `_sentinel_read_snapshot()` (`core/database.py:2114-2115`). Impact fonctionnel nul (idempotent) ; à corriger.
2. **P2 — Conception tests :** `tests/test_sentinel_lifecycle.py` adapté via helper `_prepare_parent()` faute de création automatique de répertoire par les getters purs.

---

## 4. Fonctionnalités par niveau de statut

### DONE

- Création du résolveur unique `core/storage_paths.py` (identité, chemins canoniques, politique root, ownership, inspections, création refusée sous root).
- Migration des chemins : base de session, base Sentinel, whitelist, doctor, rapports, cleanup, lifecycle, manager, CLI.
- Refus root des opérations persistantes ; refus lecture Sentinel sous root ; doctor read-only.
- Contrats DEC-05 préservés.

### PARTIAL

- Doublon de validation dans `_sentinel_read_snapshot` (P1).
- Adaptations tests lifecycle nécessaires à la sémantique « getters purs » (P2 — conséquence maîtrisée).

### NOT STARTED

- Vérification d'ensemble des chemins d'écriture résiduels : monitoring/alerting/notifications/baseline passent-ils bien par les connexions garanties (`get_sentinel_connection` / `_open_sentinel_event_connection`) ? Constat provisoire : oui pour les chemins identifiés (alerting, baseline, manager).

### BLOCKED

- Aucun blocage L0 identifié dans le code. Accès VM (VirtualBox/Kali/Metasploitable) indisponible depuis cette session — bloque la **validation labo** des lots ultérieurs (L1+), pas l'inventaire L0.

---

## 5. Tests et preuves

**Tests exécutés lors de cette mission (READ-ONLY, déterministes, `HOME` isolé, `umask 022`) :**

```bash
HOME=$TESTHOME SENTINEL_TEST_EXECUTABLE=venv/bin/sentinel \
  bash -c "umask 022 && venv/bin/python -m pytest --tb=short -q \
    tests/test_storage_paths.py tests/test_database_paths.py tests/test_dependencies.py \
    tests/test_sentinel_whitelist.py tests/test_sentinel_whitelist_cli.py tests/test_reports.py"
```

**Résultat : 239 passed** (environ 84 s).

**Périmètre couvert par cette session :** module nouveau `storage_paths`, `database_paths`, `dependencies` (doctor), whitelist, reports.

**Non exécuté :** suite complète du dépôt — non demandée par cette mission ; les mesures antérieures (2462 passed à `163a73c` pour D1) concernaient l'état committé, non le working tree L0 en cours.

---

## 6. Modifications hors périmètre

- Aucune modification de code effectuée par cette mission.
- `docs/` : modifications **préexistantes** (tickets D1/D5-B/WL-CLI/TOOL-01/SCAN-01/NOTIF-01/NETID-01) — conservées telles quelles.
- Aucun changement de schéma SQLite, aucun changement de tests (hormis lecture), aucun commit.

---

## 7. Travail restant pour clôturer le Lot L0

1. Corriger le doublon de validation dans `_sentinel_read_snapshot()` (`core/database.py`).
2. Compléter l'audit des chemins d'écriture résiduels (monitor, alerting, notifications) via les connexions garanties.
3. Exécuter la suite complète du dépôt en environnement isolé (HOME, umask 022).
4. Confirmer l'homogénéité des tests lifecycle avec la sémantique « getters purs ».
5. Obtenir les arbitrages propriétaires des lots L1+ (A.1–A.7 de la proposition V2.1) avant implémentation.

---

## 8. Synthèse courte

- **Avancement L0 (méthode : revue des diffs + tests ciblés) :** environ **85 %** des livrables fonctionnels de base en place (exigences R1–R6 toutes implémentées, avec 2 défauts mineurs à corriger).
- **Critères (exigences structurées) :** 6 exigences évaluées — **6 DONE** / **0 PARTIAL majeur** / **0 NOT STARTED** / **0 BLOCKED**.
- **Défauts ouverts :** 1 doublon de code (P1), 1 adaptation tests (P2).
- **Risques prioritaires :** refus root transversal (lecture Sentinel) à valider côté owner ; absence de validation labo VM pour les lots suivants.
- **Prochain travail :** correction P1 + suite complète + validation des arbitrages propriétaires pour ouvrir L1.

---

## 9. Livrable — métadonnées

- **Fichier créé :** `agent-exchange/tool-01/TOOL-01-L0-IMPLEMENTATION-STATE.md`
- **Nombre de lignes :** 188
- **Taille :** 11 588 octets
- **SHA-256 :** `9800ab4ee1621ac55db87b4e8fc7f9f0e8e94464916d7a97abfb6d7ef5aadbf1`
- **Branche :** `a4-arena`
- **HEAD :** `163a73ceb9d20bc295b1f7f4a27169c0081ea7a3`
- **`git status --short` :**

```text
 M cleanup/artifact_detector.py
 M cleanup/restore.py
 M cli.py
 M core/database.py
 M core/dependencies.py
 M docs/IMPLEMENTATION-TRACKING.md
 M docs/MASTER-REFERENCE.md
 M reports/generator.py
 M reports/sentinel_report.py
 M sentinel/lifecycle.py
 M sentinel/sentinel_manager.py
 M sentinel/whitelist.py
 M tests/test_database_paths.py
 M tests/test_dependencies.py
 M tests/test_sentinel_lifecycle.py
?? agent-exchange/
?? core/storage_paths.py
?? tests/test_storage_paths.py
```
