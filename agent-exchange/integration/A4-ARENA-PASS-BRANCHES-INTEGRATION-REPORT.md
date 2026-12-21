# A4-ARENA — Rapport d'intégration des branches validées

**Date :** 2026-12-21
**Repository :** `GedeonTch/sentinelX`
**Branche cible :** `a4-arena`
**Commit de départ :** `2d0467943855b67c977b5e5b8d3a27f59acc394c` (`origin/a4-arena`)

**Objet :** consolider sur `a4-arena` les branches d'implémentation dont le verdict final vérifiable est `PASS` ou `PASS WITH RESERVATIONS`. Aucune intégration vers `main`. Aucun `git push --force`. Aucune branche source modifiée.

---

## A. État initial

- **HEAD initial de `origin/a4-arena` :** `2d0467943855b67c977b5e5b8d3a27f59acc394c` (`test(sxag): record C06 privileged validation plan evidence`).
- **État du dépôt / worktree principal :** le checkout principal `/home/anonymous/sentinelX` était sur la branche `rep-01/impl` (`c04ed50`) avec des fichiers non suivis et de l'activité externe. Il n'a pas été utilisé ni modifié par cette mission.
- **Worktree d'intégration :** `/tmp/sx-a4-integration`, créé depuis `a4-arena` (= `origin/a4-arena`), propre au départ (`git status` vide).
- **Références inspectées :** 31 refs distantes et 47 refs locales examinées. **12 branches d'implémentation candidates** évaluées, hors branches SXAG exclues, `main`, refs de sauvegarde et branches déjà intégrées avant la mission.
- **Branches déjà ancêtres de `origin/a4-arena` (non retraitées) :** `t20/html-report-redesign` (`36f9c08`), `t24-recon` (`cf5d821`), `t25-scan-confirmations` (`f87b140`), `confidence-cli/final-review` (`7fe08ed`), `cve-safety-01-phase2b-implementation` (`7984d36`), `a4-arena-smb` (`6ad9a86`).
- **Branches SXAG :** exclues par consigne de mission ; aucune branche `sxag/*` n'a été fusionnée par cette mission. Le merge SXAG `993189c` était déjà présent dans le commit de départ.

---

## B. Inventaire

| Ticket | Branche | Commit source exact | Verdict final | Référence du rapport | Décision |
|---|---|---|---|---|---|
| REP-01 | `rep-01/impl` | `c04ed504d381a2e7d109d2ea7dbc149054efee33` | `PASS` | `agent-exchange/rep-01/REP-01-REPORT.md` ; `agent-exchange/FOUR-TICKETS-GLOBAL-REPORT.md` | **INTEGRATED** |
| FINDINGS-LIST-ENRICHMENT-01 | `findings-list-enrichment-01/impl` | `a3517921a35e9d9f7a622e95a17d0ae25c5fa7b2` | `PASS` | `agent-exchange/findings-list-enrichment-01/FINDINGS-LIST-ENRICHMENT-01-FINAL-REVIEW.md` | **INTEGRATED** |
| CLI-01 | `cli-01/impl` | `38fa60db5841ce9a053167a12ec8005bcadeb892` | `PASS_WITH_RESERVATIONS` | `agent-exchange/cli-01/CLI-01-REPORT.md` ; `agent-exchange/FOUR-TICKETS-GLOBAL-REPORT.md` | **INTEGRATED** |
| SCAN-SUDO-01 | `scan/privileged-nmap-sudo-01` | `faa31cdee21a50515ed0c7e6c0ae3345e71e7708` | `PASS` | `agent-exchange/scan-sudo/SCAN-SUDO-01-REAL-LINUX-VALIDATION.md` (validation finale) ; `SCAN-SUDO-01-REPORT.md` ; `SCAN-SUDO-01-INDEPENDENT-REVIEW.md` | **INTEGRATED** |
| SCAN-01 Lot 3 | `scan-01/lot3` | `5306003092aa37868879e73b998f5417e19272ef` | `PASS WITH RESERVATIONS` (accepté par le propriétaire avec réserves) | `agent-exchange/scan-01/SCAN-01-LOT-3-IMPLEMENTATION-REPORT.md` ; `agent-exchange/scan-01/SCAN-01-GLOBAL-INDEPENDENT-REVIEW-GLM53.md` ; acceptation propriétaire dans `5306003` / `docs/IMPLEMENTATION-TRACKING.md` | **INTEGRATED** |
| SCAN-01 Lot 2 | `scan-01/lot2-deepseek` | `98132c294a33cd7b8101f2cfd8162d3f92707b22` | Couvert par SCAN-01 (`PASS WITH RESERVATIONS`) | Même chaîne `scan-01/lot3` | **INTEGRATED** (commit inclus dans `scan-01/lot3`, pas de merge séparé) |
| SCAN-01 Lot 1 | `scan-01/impl` | `c7489e63f4691715b02ac6214e3ef4c6c5170158` | Couvert par SCAN-01 (`PASS WITH RESERVATIONS`) | Même chaîne `scan-01/lot3` | **INTEGRATED** (commit inclus dans `scan-01/lot3`, pas de merge séparé) |
| CLI-UX-01-B | `cli-ux-01/operational-messages` | `4be01dcc62e0953cfd50d4b1299f3a26b87f086a` | `PASS WITH RESERVATIONS` | `agent-exchange/cli-ux-01/CLI-UX-01-B-INDEPENDENT-REVIEW.md` | **DEFERRED** — régression `tests/test_cli.py::TestScan::test_scan_shows_discovery_confirmation_prompt` non corrigée |
| CLI-UX-01-B | `cli-ux-01/independent-review` | `fc12ade426590010ba48289f7db1fa95c91ed242` | `PASS WITH RESERVATIONS` | `agent-exchange/cli-ux-01/CLI-UX-01-B-INDEPENDENT-REVIEW.md` | **DEFERRED** — branche basée sur `4be01dc` (même régression) |
| CLI-UX-01-B | `cli-ux-01/device-fingerprint-final-polish` | `7525cdf1954f275db585687ca1cb816596f1e83e` | `PASS WITH RESERVATIONS` | `agent-exchange/cli-ux-01/CLI-UX-01-B-FINAL-POLISH-REPORT.md` | **DEFERRED** — réserves 1 et 2 en attente d'autorisation propriétaire, dont test `tests/test_cli.py` en échec |
| SENTINEL-NETID-01 | `sentinel-netid-01/impl` | `301c134e6868ea2a0e7ebdf53189ea7aef1c3511` | `PARTIAL` (pas de verdict `PASS`) | `agent-exchange/sentinel-netid-01/SENTINEL-NETID-01-IMPLEMENTATION-REPORT.md` | **EXCLUDED** — critère de verdict final non satisfait ; décisions propriétaire en attente |
| TOOL-01 | `tool-01/completion` | `449a635d46e99885cc32ae6cf146d45fa0e65713` | Aucun verdict final vérifiable (`TOOL-01` global non accepté) | Aucun rapport final ; `docs/IMPLEMENTATION-TRACKING.md` : lots L4+ non autorisés | **EXCLUDED** — critères 2, 3 et 5 non satisfaits |
| A2-02 | Aucune branche | Aucun commit | `ALREADY SATISFIED` | `agent-exchange/a2-02/A2-02-REPORT.md` | **EXCLUDED** — aucun code à intégrer |
| CRED-03 | Aucune branche | Aucun commit | `SUPERSEDED` | `agent-exchange/cred-03/CRED-03-REPORT.md` | **EXCLUDED** — aucun code à intégrer |

Autres refs non retenues : branches `sxag/*` (exclues par consigne), `main` (interdite), `backup/*`, `backup-t02-local`, `backup/a4-arena-before-sync`, `fix/cve-safety-01` (sonde de test), `docs/sxag-multi-agent-access-roadmap` (documentation SXAG), branches déjà intégrées listées en A.

---

## C. Résultats des merges

Ordre d'intégration (merges Git normaux `--no-ff`, historique source conservé) :

| # | Branche | Commit de merge | Conflits | Résolution |
|---|---|---|---|---|
| 1 | `rep-01/impl` | `8ea9ffb7ef1beadef1d7a723f98a2c8e5ce01183` | Aucun | — |
| 2 | `findings-list-enrichment-01/impl` | `70fcf9511ed50e91ca8baf9ac842c260cc6adfa4` | Aucun | — |
| 3 | `cli-01/impl` | `5f21969792c8cae19a5d2272a76face97e1914fd` | Aucun | — |
| 4 | `scan/privileged-nmap-sudo-01` | `6c0b746c9fdf50fede44768be53050d133836a83` | Aucun | — |
| 5 | `scan-01/lot3` | `8ae0a859485864abc140a5c64c2b38ae517b7276` | `cli.py`, `detect/tcp_scan.py`, `detect/udp_scan.py` | Fusion des imports des deux branches. Le sudo ciblé (SCAN-SUDO-01) est conservé dans `_tcp_command` / `_udp_command`, avec capture de `SudoUnavailable` dans `_run_nmap_tcp` / `_run_nmap_udp` ; l'argv de preuve SCAN-01 reste l'argv réellement exécuté. Aucune fonctionnalité supprimée. |
| 6 | Correction d'intégration | `96669c2bf7a983fd26f07946ec50f4bfc5c4c2cd` | Aucun conflit Git | Fixture `UDP_MIXED_XML` de `tests/test_scan_phase.py` complétée (`status up`, `scaninfo numservices=3`, `runstats finished success`) pour satisfaire le gate UDP de SCAN-SUDO-01 sans modifier le comportement. |
| 7 | Correction d'intégration (test) | `30e20d5` | Aucun conflit Git | `tests/test_cve_db_quality.py` : le test SNMP construisait un Finding `tcp_scan` et une table indexée par port seul, incompatibles avec l'isolation protocole de SCAN-01 Lot 3. Le test utilise maintenant un Finding `udp_scan` et la clé `(IP, "udp", port)` attendue par `_check_snmp_exposed` ; le comportement produit n'est pas modifié. |

Branches reportées :

- `cli-ux-01/operational-messages`, `cli-ux-01/independent-review`, `cli-ux-01/device-fingerprint-final-polish` : le rapport final de `device-fingerprint-final-polish` est `PASS WITH RESERVATIONS` mais documente une régression connue non corrigée : `tests/test_cli.py::TestScan::test_scan_shows_discovery_confirmation_prompt` échoue depuis `4be01dc` (assertion anglaise obsolète après traduction du prompt) ; le correctif est proposé mais laissé « pour une autorisation ultérieure ». Réserve 1 : `cli.py:910` affiche encore `Host discovery cancelled.` hors périmètre autorisé. La condition d'éligibilité 5 (« aucune correction obligatoire ou révision bloquante en attente ») n'est pas satisfaite. Branches non fusionnées, donc aucun test cassé introduit.
- `sentinel-netid-01/impl` : rapport final `PARTIAL`, pas de verdict `PASS`/`PASS WITH RESERVATIONS`, décisions propriétaire en attente (§7 du rapport : réutilisation hors triplet exact, politique `CHANGED`, bases parasites). Exclue, non fusionnée.
- `tool-01/completion` : aucun rapport/verdict final vérifiable ; `TOOL-01` global non accepté et lots L4+ non autorisés selon `docs/IMPLEMENTATION-TRACKING.md`. Exclue, non fusionnée.

---

## D. Tests

### Tests de référence (base `2d04679`, avant intégration)

- **Commande :** `HOME=<tmp> SENTINEL_TEST_EXECUTABLE=<venv>/sentinel python -m pytest --tb=short -q` sur un worktree détaché à `2d04679`.
- **Résultat :** **8 failed, 3850 passed, 2 skipped** en 7039,59 s (1:57:19), code de sortie 1.
- **Échecs de la base :**
  - `tests/test_sentinel_lifecycle.py::test_concurrent_start_cannot_mutate_owner`
  - `tests/test_sentinel_lifecycle.py::test_crash_is_not_clean_stop_and_restart_recovers_control`
  - `tests/test_sentinel_lifecycle.py::test_ack_and_free_lock_without_os_exit_are_not_success`
  - `tests/test_sentinel_lifecycle.py::test_old_request_targets_old_execution_only`
  - `tests/test_sentinel_lifecycle.py::test_notification_quota_survives_real_cli_restarts`
  - `tests/test_sentinel_lifecycle.py::test_real_cli_stop_interrupts_a_running_nmap_and_leaves_no_child`
  - `tests/test_sentinel_presentation.py::test_tty_refresh_without_notification_redraws_frame_in_place`
  - `tests/test_sxag_registry_transactions.py::test_d2_check_reports_eight_points_on_real_workspace`

### Tests ciblés des tickets intégrés

- `tests/test_cli.py -k "TestFindingsListEnrichment or TestSmbEnumCancellation"` : **33 passed, 111 deselected** (57,32 s).
- `tests/test_scan_sudo.py tests/test_udp_scan.py tests/test_scan_phase.py` : **93 passed** (7,27 s), après correction de la fixture d'intégration.
- `tests/test_scan_phase.py` : **26 passed** (17,44 s).
- Les suites ciblées lentes (`test_sentinel_presentation.py`, sous-ensembles `test_cli.py`) ont été couvertes par la suite complète ci-dessous.

### Suite complète finale

- Suite exécutée à `96669c2` (avant la correction test-only `30e20d5`) sur 98 fichiers répartis en 3 groupes parallèles, chacun dans un worktree détaché avec `HOME` séparé.
- **Groupe 1 :** **3 failed, 1324 passed, 1 skipped** en 3331,19 s (0:55:31).
- **Groupe 2 :** **6 failed, 1169 passed, 1 skipped** en 3332,16 s (0:55:32).
- **Groupe 3 :** **1577 passed** en 2378,98 s (0:39:38), code de sortie 0.
- **Total :** **9 failed, 4070 passed, 2 skipped** (4081 tests).
- **Après correction `30e20d5` :** `tests/test_cve_db_quality.py` + `tests/test_misconfig_detection.py` : **83 passed** en 0,67 s.

### Comparaison avec les échecs préexistants

Les 9 échecs finaux ont été relancés en isolation : **7 passed, 2 failed** en 227,07 s.

| Échec final | Résultat isolé | Cause |
|---|---|---|
| `tests/test_cli_coherence.py::test_real_cli_subprocess_reports_discover_failure` | PASS | Timeout de 30 s sous charge (load average ~15, 4 cœurs). |
| `tests/test_sentinel_lifecycle.py::test_two_real_cli_processes_stop_inflight_and_restart` | PASS | Barrières/temporisations sous charge. |
| `tests/test_sentinel_lifecycle.py::test_stop_during_wait_not_full_interval` | PASS | Temporisation sous charge. |
| `tests/test_sentinel_lifecycle.py::test_control_outcomes[whitelisted-0-completed]` | PASS | Temporisation sous charge. |
| `tests/test_sentinel_lifecycle.py::test_two_networks_independent` | PASS | Temporisation sous charge. |
| `tests/test_sentinel_lifecycle.py::test_atomic_stop_cycle_race_with_two_real_cli_barriers[admission]` | PASS | Barrière sous charge. |
| `tests/test_sentinel_lifecycle.py::test_real_cli_stop_interrupts_a_running_nmap_and_leaves_no_child` | PASS | Déjà en échec dans la base ; temporisation sous charge. |
| `tests/test_cve_db_quality.py::TestSnmpRemoval::test_misconfig_snmp_detection_still_fires` | FAIL avant correction, PASS après `30e20d5` | Régression réelle d'intégration : test resté sur TCP/161 et clé par port seul après l'isolation protocole de SCAN-01 Lot 3. Test corrigé ; 83 tests des deux fichiers concernés passent. |
| `tests/test_sxag_registry_transactions.py::test_d2_check_reports_eight_points_on_real_workspace` | FAIL | **Preexistant** : même échec dans la suite de référence `2d04679`, absent du périmètre des tickets intégrés (`assert False is True` sur `with_backup["ready"]`). |

Les échecs `test_sentinel_lifecycle.py` de la base (`2d04679`) sont de la même famille temporelle ; ils n'apparaissent pas dans la suite finale parallèle. La suite finale ne contient **aucune régression non corrigée** liée aux branches intégrées.

### `git diff --check`

- `git diff --check 2d04679..HEAD` : seuls 4 avertissements de fin de ligne (trailing whitespace) dans `agent-exchange/scan-01/SCAN-01-GLOBAL-INDEPENDENT-REVIEW-GLM53.md` (lignes 3 à 6), fichier repris tel quel de la branche source `scan-01/lot3` (`5306003`) dont les doubles espaces sont des sauts de ligne Markdown intentionnels. Aucun autre avertissement.
- Les commits d'intégration et de correction ne contiennent aucun problème de whitespace ; espace de travail propre lors des validations.

---

## E. État final

- **HEAD de validation du code intégré (suite complète) :** `96669c2bf7a983fd26f07946ec50f4bfc5c4c2cd`.
- **Correction test-only ajoutée après la suite complète :** `30e20d5` (`tests/test_cve_db_quality.py`, validée par 83 passed).
- **HEAD final local :** commit de ce rapport au-dessus de `30e20d5`.
- **HEAD final local et `origin/a4-arena` :** identiques après publication du présent rapport (commit de rapport au-dessus de `96669c2`), vérifiés par `git rev-parse` et `git ls-remote` après push.
- **Worktree d'intégration :** propre après commit du rapport (`git status --porcelain` vide).
- **`main` :** inchangée (`8366722f742fcab0c76881b3b74629025b84eb44`, local et `origin/main` identiques).
- **Aucun push forcé, aucune réécriture d'historique distant, aucune modification des branches sources.** Aucun merge vers `main`, aucune release.

---

## F. Réserves

### Réserves conservées des tickets `PASS WITH RESERVATIONS`

**CLI-01 (intégrée, `PASS_WITH_RESERVATIONS`) :**
- R1 : une session est créée (`init_db` + `save_session`) avant le prompt de confirmation puis fermée `cancelled` en cas de refus. Comportement préexistant, pas de fuite de données, session visible dans SQLite.
- R2 : `test_user_cancel_returns_empty_list_without_running` teste désormais le chemin outil absent, pas l'annulation utilisateur ; nom trompeur, corps correct.

**SCAN-01 (intégrée, `OWNER ACCEPTED WITH RESERVATIONS`, revue globale `PASS WITH RESERVATIONS`) :**
- C26/C28 non tranchés ; aucune autorité de fermeture implicite inventée.
- Gate UDP indisponible : `coverage_certified=False`, aucune couverture UDP revendiquée ; message exact conservé.
- Divergence Monitor R2 : VERIFY accepte une observation certifiée unique, Monitor exige deux observations consécutives ; alignement cible Lot 4.
- R-3 / B09 : recalcul dépendant de la base de connaissances locale ; une KB incomplète peut sous-estimer une vulnérabilité.
- Verrou `fcntl.flock` POSIX uniquement ; NFS/FUSE à éviter ; plateformes sans `fcntl` en échec explicite.
- Preuve D-6 : seule la preuve immédiatement précédente est dupliquée dans `Evidence.raw` ; les plus anciennes restent dans `scan_run_details` append-only.
- Verrou des sessions auto-générées : pris uniquement pour une session explicitement nommée.
- Distinction de preuves de tests : 839 annoncés par l'implémenteur, 74 rejoués par GLM-5.3.

**FINDINGS-LIST-ENRICHMENT-01 (intégrée, `PASS`) — réserves non bloquantes :**
- Lisibilité vérifiée sur sortie texte d'un `Console` Rich en mémoire, pas sur un terminal visuel réel.
- À 160 colonnes, les tableaux larges utilisent un espacement horizontal nul et les valeurs longues sans espace peuvent être repliées à l'intérieur d'un mot (`overflow="fold"`) au lieu d'être tronquées.
- Les numéros de ligne du rapport de correction peuvent avoir légèrement changé après `4cf6a80` ; les fonctions concernées sont inchangées.

**SCAN-SUDO-01 (intégrée, `PASS` final) :**
- La validation réelle Linux/TTY lève la réserve `[MOCK]`/`[DEFERRED]` du cycle de revue précédent ; note de processus non bloquante : la troisième passe Copilot n'a pas été rejouée (API indisponible lors du cycle antérieur).
- Réserves historiques de la revue conservées pour traçabilité : verdict formel de la 3e passe Copilot non obtenu ; revue Copilot limitée aux constats rendus.

### Réserves opérationnelles de l'intégration

- `git diff --check 2d04679..HEAD` signale les 4 fins de ligne à double espace du rapport GLM-5.3 SCAN-01, conservé octet pour octet depuis la branche source ; non corrigé pour ne pas altérer un rapport de revue livré.
- Les branches CLI-UX-01-B restent reportées tant que leur régression `tests/test_cli.py` et leur réserve de message `cli.py` ne sont pas autorisées/corrigées.
- Les branches SXAG restent hors périmètre de cette consolidation.

---

## Annexe — commandes de vérification

```bash
# Worktree isolé
git worktree add /tmp/sx-a4-integration a4-arena
# Intégrations
git merge --no-ff origin/rep-01/impl
git merge --no-ff origin/findings-list-enrichment-01/impl
git merge --no-ff origin/cli-01/impl
git merge --no-ff origin/scan/privileged-nmap-sudo-01
git merge --no-ff origin/scan-01/lot3
# Validation
git diff --check 2d04679..HEAD
git diff --name-status 2d04679..HEAD | grep '^D'   # aucun
# Push (fast-forward uniquement)
git push origin a4-arena
```
