# SENTINELX-UPDATE-CHECK-NETWORK-RECOVERY-01 — Rapport de rattrapage réseau

**Date :** 2026-12-30
**Mission :** `SENTINELX-UPDATE-CHECK-NETWORK-RECOVERY-01`
**Agent :** Freebuff
**Verdict proposé :** **`PASS WITH RESERVATIONS`**
**Réserve :** revue indépendante ciblée Kiro du nouveau mécanisme non réalisable par Freebuff (périmètre au §8) ; panne réseau réelle non simulée sur le timer installé (validation par état réseau simulé et dépôts Git temporaires).

---

## 1. Objectif et résultat

Compléter `SENTINELX-REPOSITORY-UPDATE-CHECKER-01` et sa vérification hebdomadaire
avec un rattrapage unique lorsqu'une vérification planifiée échoue à cause d'une
absence d'accès réseau :

- un `NETWORK ERROR` réel enregistre `RETRY_PENDING` pour l'échéance hebdomadaire ;
- un sondage léger attend le retour du serveur Git configuré ;
- dès que le serveur répond, **une seule** vérification Git en lecture seule est
  exécutée, marquée consommée avant son exécution et protégée par un verrou ;
- aucun deuxième rattrapage n'est possible pour la même échéance ;
- le dépôt n'est jamais modifié, aucun `fetch`/`apply`/`pull`/`merge`/`rebase`/
  `reset`/`clean` n'est lancé automatiquement.

## 2. Architecture et fichiers

| Fichier | Rôle |
|---|---|
| `core/update_recovery.py` | État de rattrapage, occurrences hebdomadaires, sonde TCP/local sans `git ls-remote`, verrou `flock`, unités `systemd --user` du sondage, machine à états |
| `core/repository_updater.py` | Classification sûre de l'échec `git ls-remote` (`network`, `auth`, `local`) exposée dans `UpdateCheckResult.failure_kind` ; statuts et comportements existants inchangés |
| `core/update_schedule.py` | `disable` annule tout rattrapage en attente et retire le sondage ; comportement hebdomadaire existant inchangé |
| `cli.py` | Option interne cachée `update check --scheduled --retry-probe`, branchement du résultat planifié vers la machine à états, affichage de l'état de rattrapage dans `update schedule status` |
| `tests/test_update_recovery.py` | 28 tests (scénarios 1 à 10 et sécurité) |
| `docs/REPOSITORY-UPDATE-CHECKER.md`, `README.md`, `docs/MASTER-REFERENCE.md`, `docs/IMPLEMENTATION-TRACKING.md` | Documentation, suivi et référence maître |

Branche de travail isolée : `feature/sentinelx-update-check-network-recovery-01`,
créée depuis `a4-arena` local `3cfcbb5`. Les 7 fichiers locaux modifiés non commités
du workspace principal ne sont pas modifiés par ce travail.

### Unités `systemd --user`

Pendant `RETRY_PENDING` uniquement, `core/update_recovery.py` installe et active :

- `sentinelx-update-check-retry.service` (`Type=oneshot`,
  `ExecStart=<sentinelx-netlab> update check --scheduled --retry-probe`,
  `GIT_TERMINAL_PROMPT=0`, `GIT_ASKPASS=/bin/true`, `SSH_ASKPASS=/bin/true`,
  `TimeoutStartSec=90`) ;
- `sentinelx-update-check-retry.timer` (`OnActiveSec=5min`,
  `OnUnitActiveSec=5min`, `AccuracySec=30s`, aucune ligne `OnCalendar`/quotidienne).

Ces unités sont retirées dès que le rattrapage se termine, échoue, est déjà
consommé ou que le schedule est désactivé. La programmation Git reste une seule
vérification hebdomadaire (`OnCalendar=Mon *-*-* 09:00:00`, `Persistent=true`) ;
le timer de sondage n'exécute pas de vérification Git tant que le serveur n'est
pas accessible.

## 3. États et fichiers d'état

Fichier `~/.netlab/update_check/retry_state.json` (0600, répertoire 0700,
écriture atomique via fichier temporaire + `fsync` + `os.replace`) :

| Champ | Description |
|---|---|
| `occurrence_id` | Échéance hebdomadaire ISO (`YYYY-Www`, UTC) |
| `initial_check_at` | Date UTC du contrôle initial |
| `initial_check_result` | Résultat du contrôle initial (`NETWORK ERROR`, etc.) |
| `initial_failure_kind` | `network`, `auth`, `local` ou `null` (sûr, sans sortie Git brute) |
| `state` | État du rattrapage |
| `network_detected_at` | Date UTC de disponibilité réseau détectée |
| `retry_attempt_at` | Date UTC de la tentative unique |
| `retry_result` | Résultat de la tentative unique |
| `retry_consumed` | `true` dès que la tentative est consommée |
| `attempts` | Nombre de tentatives de rattrapage (0 ou 1) |
| `grouped_occurrences` | Échéances manquées regroupées dans l'unique rattrapage |
| `repository`, `remote`, `branch` | Cible du contrôle (nom de remote, jamais l'URL) |
| `resolution` | Motif final sûr (`RETRY_COMPLETED`, `AUTH_ERROR_NO_NETWORK_RETRY`, `SCHEDULE_DISABLED`, etc.) |

États possibles :

- `CHECKED_SUCCESS` : contrôle hebdomadaire réussi (`UP TO DATE`, `UPDATE AVAILABLE`,
  `LOCAL AHEAD`, `DIVERGED`), aucun rattrapage planifié ;
- `RETRY_PENDING` : échec réseau, en attente du retour du serveur ; un seul
  enregistrement en attente, plusieurs échéances regroupées ;
- `RETRY_RUNNING` : tentative marquée consommée, vérification en cours ;
- `RETRY_COMPLETED` : rattrapage exécuté avec un résultat de succès ;
- `RETRY_FAILED` : rattrapage exécuté mais en échec (remote de nouveau
  injoignable, autre erreur) ; tentative consommée, aucun nouvel essai ;
- `RETRY_EXHAUSTED` : aucun rattrapage possible ou déjà consommé (erreur
  d'authentification, schedule désactivé, échéance déjà consommée, etc.).

Fichier de verrou : `~/.netlab/update_check/retry.lock` (0600, `flock` non
bloquant). Aucun identifiant, token, mot de passe ni URL complète n'est écrit :
seuls le nom du remote, le chemin du dépôt, les statuts, SHA et dates le sont.

## 4. Détection réseau et preuve d'une seule tentative

- Le sondage résout localement (`git symbolic-ref`, `git config`,
  `git remote get-url`) le remote configuré, puis vérifie uniquement la
  disponibilité du serveur :
  - `https://` → port 443, `http://` → port 80, `ssh://` → port 22 ou port
    explicite, `git://` → port 9418, forme SCP `user@hote:chemin` → port 22 ;
  - dépôt local ou `file://` → présence du chemin ;
  - les identifiants dans l'URL sont ignorés et jamais conservés ni affichés.
- Le sondage n'exécute **jamais** `git ls-remote` ; test
  `test_unreachable_probe_makes_no_git_call_and_keeps_state_unchanged` vérifie
  qu'aucun appel `ls-remote` n'a lieu et que l'état reste inchangé tant que le
  serveur est injoignable.
- Quand le serveur répond : verrou `flock` exclusif non bloquant → relecture de
  l'état → si `RETRY_PENDING` seulement, écriture atomique `RETRY_RUNNING` +
  `retry_consumed=true` + `retry_attempt_at` + `network_detected_at` + `attempts=1`
  **avant** l'exécution → unique appel `check_repository` (`git ls-remote`
  seulement, sans `fetch`/`apply`) → enregistrement du résultat dans
  `retry_state.json` et `last_check.json` → retrait des unités de sondage.
- Preuve d'une seule tentative :
  - test `test_network_restored_runs_exactly_one_retry_check_and_completes` :
    compteur de vérifications = 1, second sondage `no_pending`, `attempts=1` ;
  - test `test_simultaneous_reconnection_events_do_not_duplicate_check` : deux
    événements concurrents, un seul verrou, un seul contrôle, second résultat
    `locked`/`no_pending` ;
  - test `test_multiple_missed_weeks_are_grouped_into_one_single_retry` :
    deux échéances manquées, un seul rattrapage, trois sondages suivants sans
    effet ;
  - test `test_remote_unreachable_after_detection_consumes_attempt_without_retry` :
    tentative consommée puis échec, aucun nouvel essai même après retour du
    remote ;
  - test `test_already_consumed_retry_never_runs_again` : état consommé,
    aucune nouvelle tentative, y compris sur un nouveau déclenchement
    hebdomadaire de la même échéance.

## 5. Couverture des 10 cas obligatoires

| # | Cas | Test(s) | Résultat |
|---|---|---|---|
| 1 | Internet disponible à l'heure hebdomadaire : un seul contrôle | `test_weekly_success_closes_occurrence_without_retry`, `test_all_success_statuses_do_not_schedule_retry` | PASS |
| 2 | Internet indisponible à l'heure hebdomadaire : `RETRY_PENDING` | `test_weekly_network_error_sets_retry_pending_and_starts_probe`, `test_weekly_network_error_without_schedule_config_does_not_touch_systemd` | PASS |
| 3 | Internet rétabli plus tard : une seule nouvelle vérification Git | `test_network_restored_runs_exactly_one_retry_check_and_completes`, `test_retry_probe_uses_only_ls_remote_git_network_command` | PASS |
| 4 | Deux événements de reconnexion simultanés : aucun doublon | `test_simultaneous_reconnection_events_do_not_duplicate_check` | PASS |
| 5 | Redémarrage avec rattrapage en attente | `test_pending_retry_survives_restart_and_timer_resumes`, `test_retry_units_are_5_minute_probe_without_daily_git_check` | PASS |
| 6 | Plusieurs semaines sans Internet : une seule tentative | `test_multiple_missed_weeks_are_grouped_into_one_single_retry` | PASS |
| 7 | Remote injoignable après détection : tentative consommée, aucun nouvel essai | `test_remote_unreachable_after_detection_consumes_attempt_without_retry` | PASS |
| 8 | Erreur d'authentification : pas de rattrapage réseau | `test_auth_failure_is_classified_safely_and_never_schedules_retry` | PASS |
| 9 | Désactivation du schedule : aucun nouveau contrôle ni rattrapage | `test_disable_schedule_cancels_pending_retry_and_removes_probe`, `test_disable_without_pending_does_not_touch_retry_systemd` | PASS |
| 10 | Rattrapage déjà consommé : aucune nouvelle tentative | `test_already_consumed_retry_never_runs_again`, `test_network_restored_runs_exactly_one_retry_check_and_completes` (second sondage) | PASS |

Tests complémentaires : parsing protocole/port et absence d'identifiants,
cibles locales/`file://`, absence de credentials dans état/unités, permissions
0600/0700, conservation du contrôle manuel `netlab update check` pendant un
rattrapage en attente, branchement CLI `--scheduled` avec faux `systemd` et
affichage `update schedule status`.

## 6. Résultats des tests

| Périmètre (worktree isolé, HOME temporaire, `umask 022`) | Résultat |
|---|---|
| `tests/test_update_recovery.py` | **28 passed** |
| `tests/test_update_schedule.py`, `tests/test_repository_update_checker.py`, `tests/test_cli_help.py`, `tests/test_cli_coherence.py`, `tests/test_packaging.py` | **190 passed** |
| Après intégration dans `a4-arena` local (HOME temporaire, `umask 022`) : les 6 fichiers ci-dessus | **218 passed** |

La suite complète du dépôt n'a pas été rejouée. `mypy`, `ruff`, `pylint` restent
absents du venv (`NOT PERFORMED`). Aucun test ne touche le vrai `~/.netlab`, les
vraies unités `systemd`, le réseau réel ou `crontab` : dépôts Git temporaires,
faux `systemctl`, connecteur réseau injecté.

### Intégration locale et vérification réelle (2026-12-30)

- Commits sur la branche `feature/sentinelx-update-check-network-recovery-01` :
  `071249b` (implémentation et tests), `9609fd2` (documentation, suivi, rapport).
- Intégration dans `a4-arena` local (HEAD `9609fd2`, 19 commits devant
  `origin/a4-arena`), index vide, 7 fichiers locaux non commités préservés à
  l'identique (`636 insertions(+), 56 deletions(-)`), `git diff --check` RC 0 ;
  conflit d'adjacence dans `docs/MASTER-REFERENCE.md` résolu en conservant la
  ligne locale `SENTINEL-NETID-PROVISIONAL-BASELINE-01` et la ligne mise à jour
  du checker.
- Package pipx actualisé depuis l'arbre extrait de `9609fd2` : wheel
  `sentinelx-0.1.0-py3-none-any.whl` SHA256
  `20b1b13978fbb51df430afb48893fa6df2c8466719593c55781767c8cfe08baf`.
- Vérifications réelles : `sentinelx-netlab update check --retry-probe` sans
  rattrapage en attente → `Résultat : no_pending`, aucun contrôle Git ;
  `systemctl --user start sentinelx-update-check.service` → `rc=0`, résultat
  `LOCAL AHEAD`, état `retry_state.json` = `CHECKED_SUCCESS` (échéance
  `2026-W53`), HEAD et `refs/remotes/origin/a4-arena` inchangés, aucune unité
  de sondage installée ; `netlab update schedule status` affiche l'état de
  rattrapage.

## 7. Contraintes vérifiées

- Aucun `fetch` ou `apply` automatique : le service de sondage et le rattrapage
  n'exécutent que `check_repository` (`git ls-remote`) ; tests avec interdiction
  explicite de `fetch_repository`/`apply_repository` et vérification HEAD,
  fichiers de travail et références distantes inchangés.
- Aucun changement du dépôt : test
  `test_network_restored_runs_exactly_one_retry_check_and_completes` vérifie
  HEAD, `git status --porcelain` et absence de fichier distant.
- Aucun stockage de credentials : URL et identifiants jamais écrits dans
  `retry_state.json`, `last_check.json` ou les unités.
- Aucun service système root, aucun `sudo`, aucun `linger` : uniquement
  `systemd --user` et chemins utilisateur.
- Aucune dépendance nouvelle : bibliothèque standard (`fcntl`, `socket`,
  `urllib.parse`, `dataclasses`).
- Aucun contrôle Git répété pendant les sondages réseau.
- Contrôle manuel `netlab update check` inchangé (n'écrit aucun état de
  rattrapage) ; fonctionnalités validées du Repository Update Checker
  inchangées (35 tests existants PASS).
- Pas de programmation quotidienne de vérification Git : le timer hebdomadaire
  reste `OnCalendar=Mon *-*-* 09:00:00` ; le timer de sondage 5 minutes n'est
  actif que pendant `RETRY_PENDING` et ne lance le contrôle Git qu'une fois le
  serveur détecté accessible.

## 8. Revue indépendante Kiro — périmètre demandé

Revue ciblée à réaliser par Kiro avant intégration définitive, limitée à
`core/update_recovery.py`, au champ `failure_kind` de
`core/repository_updater.py`, au branchement `cli.py`
(`--retry-probe` / `--scheduled` / `update schedule status`), à l'appel
`on_schedule_disabled` dans `core/update_schedule.py`, à
`tests/test_update_recovery.py` et à la section « Rattrapage réseau unique » de
`docs/REPOSITORY-UPDATE-CHECKER.md` :

1. machine à états (`CHECKED_SUCCESS`, `RETRY_PENDING`, `RETRY_RUNNING`,
   `RETRY_COMPLETED`, `RETRY_FAILED`, `RETRY_EXHAUSTED`) et transitions ;
2. preuve que la tentative est consommée avant exécution et qu'aucun doublon
   n'est possible (verrou `flock`, événements simultanés, redémarrage) ;
3. absence de `git ls-remote` pendant les sondages et exactitude
   protocole/port/hôte/chemin local ;
4. absence de `fetch`/`apply`/modification du dépôt et de credentials dans
   l'état, les unités et les sorties ;
5. permissions (0600/0700), écritures atomiques, absence de `sudo`, service
   système, `linger` ou `cron` ;
6. regroupement de plusieurs échéances manquées en un seul rattrapage ;
7. absence de rattrapage sur erreur d'authentification ou sur contrôle
   hebdomadaire déjà réussi ;
8. comportement de `disable` (annulation, retrait du timer de sondage) et
   préservation du contrôle manuel.

## 9. Limites et réserves

- Revue indépendante Kiro ciblée du nouveau mécanisme non encore réalisée
  (Freebuff ne peut pas exécuter Kiro) ; verdict `PASS WITH RESERVATIONS` en
  attendant cette revue.
- Panne réseau réelle non provoquée sur le timer installé du poste : la
  validation repose sur des dépôts Git temporaires, un état réseau simulé et un
  faux `systemctl`.
- Le sondage vérifie la disponibilité TCP/local du serveur Git (hôte/port du
  remote), pas la validité d'une branche ou d'une authentification ; c'est
  volontaire et sans appel `git ls-remote` par sondage. Si le serveur répond
  mais que le contrôle échoue ensuite, la tentative est consommée
  (`RETRY_FAILED`) et aucun nouvel essai automatique n'a lieu.
- Le rattrapage après arrêt de l'ordinateur dépend du gestionnaire
  `systemd --user` (session utilisateur), comme pour la vérification
  hebdomadaire existante ; aucun `linger` n'est activé.
