# SENTINELX-UPDATE-RECOVERY-IDEMPOTENCY-AND-CRASH-RECOVERY-01 — Rapport de durcissement

**Date :** 2026-12-30
**Mission :** `UPDATE-RECOVERY-IDEMPOTENCY-AND-CRASH-RECOVERY-01`
**Agent :** Freebuff
**Branche dédiée :** `fix/update-recovery-idempotency-crash-state-01` (base `28db129`)
**Commit de correction :** `c6e9e45` (code, tests, documentation)
**Verdict proposé :** **`PASS WITH RESERVATIONS`**
**Réserve :** revue indépendante Kiro `SENTINELX-UPDATE-RECOVERY-IDEMPOTENCY-AND-CRASH-RECOVERY-INDEPENDENT-REVIEW-01` non encore réalisée ; interruption réelle d'un processus système non provoquée sur le poste (tests reproductibles avec état simulé, verrou réel `flock` et dépôts Git temporaires).

---

## 1. Cause des deux problèmes

### A. Rétrogradation possible de `CHECKED_SUCCESS`

Dans `handle_scheduled_result()`, la branche `NETWORK ERROR` ne testait que les états
`RETRY_PENDING`, `RETRY_RUNNING`, `RETRY_COMPLETED`, `RETRY_FAILED` et `RETRY_EXHAUSTED`.
Un état `CHECKED_SUCCESS` de la même échéance tombait dans la création d'un nouveau
`RETRY_PENDING` : une seconde invocation `--scheduled` en échec réseau dans la même
semaine rétrogradait donc un contrôle déjà réussi et pouvait armer un rattrapage indu.

De plus, l'identité d'échéance `weekly_occurrence_id()` utilisait la semaine ISO UTC.
Le timer `systemd --user` est configuré sur l'heure locale (`OnCalendar=Mon *-*-* 09:00:00`).
Autour d'un changement de semaine, une invocation locale lundi matin pouvait être classée
dans la semaine UTC précédente. L'identité est désormais calculée dans le fuseau horaire
local du système, comme le calendrier configuré.

### B. État `RETRY_RUNNING` orphelin non normalisé

`run_retry_probe()` traitait tout état différent de `RETRY_PENDING` comme « rien à faire »
(`no_pending`) et retirait le timer de sondage. Si le processus était interrompu après
avoir marqué la tentative consommée (`RETRY_RUNNING`) mais avant l'enregistrement final,
l'état restait bloqué en `RETRY_RUNNING` sur disque, sans motif ni normalisation. Le verrou
`flock` libéré par la fin du processus n'était pas utilisé pour distinguer une tentative
active d'une tentative orpheline.

---

## 2. Fichiers modifiés

| Fichier | Changement |
|---|---|
| `core/update_recovery.py` | Identité d'échéance locale (`weekly_occurrence_id(..., local_tz=...)`) ; préservation stricte de `CHECKED_SUCCESS` pour la même échéance ; champs de diagnostic `interrupted_at`, `interruption_reason`, `last_error` ; normalisation atomique de `RETRY_RUNNING` orphelin sous verrou vers `RETRY_EXHAUSTED` (`resolution=RETRY_INTERRUPTED`) ; conservation du motif terminal existant lors d'un échec ultérieur de même échéance |
| `tests/test_update_recovery.py` | 11 nouveaux tests : idempotence `CHECKED_SUCCESS` (4), identité locale/heure d'échéance (1), interruption et concurrence `RETRY_RUNNING` (6) ; total **39 tests** |
| `docs/REPOSITORY-UPDATE-CHECKER.md` | Paragraphe « Idempotence et interruption » dans la section rattrapage réseau |
| `agent-exchange/SENTINELX-UPDATE-RECOVERY-IDEMPOTENCY-AND-CRASH-RECOVERY-01-REPORT.md` | Ce rapport |
| `agent-exchange/SENTINELX-UPDATE-RECOVERY-IDEMPOTENCY-AND-CRASH-RECOVERY-INDEPENDENT-REVIEW-01-REQUEST.md` | Demande de revue indépendante Kiro |

Aucun changement de `cli.py`, du calendrier `systemd`, de l'installation pipx, du
Repository Update Checker ni des permissions/emplacements (`~/.netlab/update_check/`,
0600/0700). Aucun `fetch` ou `apply` automatique.

---

## 3. Correction A — Idempotence de `CHECKED_SUCCESS`

- L'échéance est identifiée par la semaine ISO du **fuseau horaire local** du système
  (`datetime.astimezone()`), cohérente avec le timer local `OnCalendar=Mon *-*-* 09:00:00`.
  `local_tz` est uniquement un paramètre de test déterministe ; la production utilise la
  zone locale.
- Si l'état existant est `CHECKED_SUCCESS` pour la même échéance, `handle_scheduled_result()`
  retourne l'état existant **sans réécriture** : la date, le résultat et les informations du
  contrôle réussi restent consultables, aucun `RETRY_PENDING` n'est créé, aucun timer de
  sondage n'est installé, même si l'invocation ultérieure est un succès ou échoue en réseau.
- Une nouvelle échéance hebdomadaire (`occurrence_id` différent) ouvre un cycle indépendant
  (`CHECKED_SUCCESS` ou `RETRY_PENDING`/`RETRY_COMPLETED`).

Transitions avant/après :

| État avant (même échéance) | Invocation ultérieure | État avant correction | État après correction |
|---|---|---|---|
| `CHECKED_SUCCESS` | succès | `CHECKED_SUCCESS` réécrit | `CHECKED_SUCCESS` inchangé (fichier identique octet pour octet) |
| `CHECKED_SUCCESS` | `NETWORK ERROR` | `RETRY_PENDING` (rétrogradation) | `CHECKED_SUCCESS` inchangé, aucun rattrapage |
| `CHECKED_SUCCESS` | plusieurs succès/échecs réseau | doublons/rétrogradation possibles | fichier inchangé, une seule échéance enregistrée |
| `CHECKED_SUCCESS` semaine N | échéance semaine N+1 | — | nouvel état indépendant semaine N+1 |

---

## 4. Correction B — `RETRY_RUNNING` interrompu

Règle appliquée : **une tentative marquée consommée n'est jamais relancée automatiquement.**

Dans `run_retry_probe()`, le verrou `retry.lock` (`flock`, non bloquant) est acquis avant
toute lecture/normalisation :

1. **Verrou indisponible** (un processus exécute encore la tentative) : sortie `locked`,
   aucune écriture, `RETRY_RUNNING` conservé.
2. **Verrou disponible et état `RETRY_RUNNING`** : la tentative est orpheline (le processus
   détenteur a disparu ou libéré le verrou sans enregistrer l'état final). Sous verrou,
   l'état est normalisé atomiquement vers `RETRY_EXHAUSTED` avec :
   - `retry_consumed = true` (jamais remis à `false`) ;
   - `attempts = max(attempts, 1)` ;
   - `resolution = "RETRY_INTERRUPTED"` ;
   - `interrupted_at` = horodatage UTC de détection ;
   - `interruption_reason` = motif explicite (verrou disponible, aucun processus actif) ;
   - `last_error` = dernière erreur connue ou motif d'interruption avant résultat final ;
   puis retrait du timer de sondage. L'état n'est **jamais** remis à `RETRY_PENDING`.
3. **États terminaux** (`CHECKED_SUCCESS`, `RETRY_COMPLETED`, `RETRY_FAILED`,
   `RETRY_EXHAUSTED`) : aucune tentative supplémentaire ; `RETRY_EXHAUSTED` issu d'une
   interruption conserve son motif `RETRY_INTERRUPTED` et sa date d'interruption même si une
   invocation hebdomadaire ultérieure de la même échéance échoue en réseau.

Transitions avant/après :

| Situation | État avant | État après | Vérification |
|---|---|---|---|
| Verrou détenu par une opération active | `RETRY_RUNNING`, consommé | `RETRY_RUNNING` inchangé | sortie `locked`, fichier identique, timer conservé |
| `RETRY_RUNNING` orphelin, verrou libre | `RETRY_RUNNING`, consommé, `attempts=1` | `RETRY_EXHAUSTED`, `resolution=RETRY_INTERRUPTED`, `interrupted_at`, `interruption_reason`, `last_error`, timer retiré | fichier 0600, aucun fichier temporaire, `check_fn` jamais appelé |
| Interruption après consommation avant Git | état disque `RETRY_RUNNING`, `retry_result=null` | prochain processus : `RETRY_EXHAUSTED`, `attempts=1`, `resolution=RETRY_INTERRUPTED` | 0 appel `git ls-remote`, 0 seconde tentative |
| `RETRY_EXHAUSTED` après interruption | `RETRY_EXHAUSTED` | `RETRY_EXHAUSTED` inchangé | sondes et échec hebdomadaire même échéance sans effet |
| Deux processus normalisent simultanément | `RETRY_RUNNING` | une seule écriture `RETRY_EXHAUSTED`, second `locked`/`no_pending` | une seule transition persistée |
| Redémarrage après interruption | `RETRY_RUNNING` sur disque | normalisé une fois puis `no_pending` | fichier stable, 0 `ls-remote` |

---

## 5. Preuve qu'une seule tentative est possible

- La tentative est marquée `RETRY_RUNNING` + `retry_consumed=true` + `attempts=1` par une
  écriture atomique **sous verrou et avant l'exécution Git**.
- Si le processus est interrompu avant Git, l'état disque reste consommé ; le processus
  suivant trouve le verrou libre, normalise en `RETRY_EXHAUSTED` et n'appelle aucune
  vérification Git (`0` appel `git ls-remote` dans le test dédié).
- Si le processus est encore actif, le verrou est détenu : aucun autre processus ne
  normalise ni ne relance la tentative.
- Si la tentative se termine normalement, l'état devient `RETRY_COMPLETED` ou
  `RETRY_FAILED` ; toute sonde ultérieure est `no_pending` et toute invocation
  hebdomadaire de la même échéance reste sans nouveau rattrapage.
- Le test de concurrence vérifie une seule transition persistée (`saved_states ==
  ["RETRY_EXHAUSTED"]`), pas seulement un compteur d'appels mockés.
- Les tests d'idempotence et d'interruption comparent le fichier JSON d'état avant/après,
  vérifient le mode 0600, l'absence de fichier temporaire résiduel et le nombre réel
  d'appels `git ls-remote`.

---

## 6. Tests exécutés

| Périmètre (worktree isolé, HOME temporaire, `umask 022`) | Résultat |
|---|---|
| `tests/test_update_recovery.py` (dédiés, dont idempotence, interruption, concurrence) | **39 passed** |
| `tests/test_update_recovery.py`, `tests/test_repository_update_checker.py`, `tests/test_update_schedule.py`, `tests/test_cli_help.py`, `tests/test_cli_coherence.py`, `tests/test_packaging.py` | **229 passed** |

Scénarios obligatoires couverts par les nouveaux tests :

| # | Scénario | Test | Résultat |
|---|---|---|---|
| 1 | `CHECKED_SUCCESS` puis nouvelle invocation planifiée avec succès | `test_checked_success_is_preserved_on_new_successful_invocation` | PASS |
| 2 | `CHECKED_SUCCESS` puis `NETWORK ERROR` : aucun `RETRY_PENDING` | `test_checked_success_is_never_downgraded_by_later_network_error` | PASS |
| 3 | Plusieurs invocations planifiées même échéance : aucun doublon | `test_multiple_scheduled_invocations_same_occurrence_create_no_duplicate` | PASS |
| 4 | Nouvelle échéance hebdomadaire : cycle indépendant | `test_new_weekly_occurrence_creates_independent_cycle`, `test_weekly_occurrence_id_uses_local_timezone_calendar` | PASS |
| 5 | `RETRY_RUNNING` avec verrou détenu : pas de normalisation prématurée | `test_running_with_lock_held_is_not_normalized` | PASS |
| 6 | `RETRY_RUNNING` orphelin : passage à `RETRY_EXHAUSTED` | `test_orphan_running_with_free_lock_is_normalized_to_exhausted` | PASS |
| 7 | `RETRY_EXHAUSTED` après interruption : aucune nouvelle tentative | `test_exhausted_after_interruption_never_retries` | PASS |
| 8 | Interruption après consommation avant Git : aucune seconde tentative | `test_interruption_after_consumption_before_git_runs_no_second_attempt` | PASS |
| 9 | Deux processus concurrents : une seule transition | `test_concurrent_normalization_performs_single_transition` | PASS |
| 10 | Redémarrage après interruption : aucun rattrapage dupliqué | `test_process_restart_after_interruption_no_duplicate_retry` | PASS |

La suite complète du dépôt n'a pas été rejouée. `mypy`, `ruff`, `pylint` restent absents du
venv (`NOT PERFORMED`). Aucun test ne touche le vrai `~/.netlab`, les vraies unités
`systemd`, le réseau réel ou le workspace principal.

---

## 7. Livraison Git

- Branche dédiée : `fix/update-recovery-idempotency-crash-state-01`, créée depuis `a4-arena`
  local `28db129`, dans le worktree isolé
  `.worktrees/update-recovery-idempotency-crash-state-01`.
- Commit de correction : `c6e9e45` — `fix(update): preserve checked success and recover
  orphaned retry states`.
- Commit de documentation/rapport : voir la tête de branche après ce rapport (le présent
  rapport référence le SHA du commit de correction).
- Aucun merge dans `a4-arena`, aucun changement du workspace principal (`a4-arena` reste à
  `28db129` avec ses 7 fichiers locaux modifiés préservés), aucune modification de la
  branche de synchronisation DeepSeek.
- Seule la branche dédiée est poussée sur `origin`.

---

## 8. Réserves restantes

- Revue indépendante Kiro `SENTINELX-UPDATE-RECOVERY-IDEMPOTENCY-AND-CRASH-RECOVERY-INDEPENDENT-REVIEW-01`
  à réaliser ; la correction n'est pas présentée comme indépendamment validée avant cette
  revue. Demande préparée dans
  `agent-exchange/SENTINELX-UPDATE-RECOVERY-IDEMPOTENCY-AND-CRASH-RECOVERY-INDEPENDENT-REVIEW-01-REQUEST.md`.
- L'interruption réelle d'un service `systemd` et la concurrence multi-processus réelle ne
  sont pas provoquées sur le poste ; elles sont reproduites par des tests reproductibles
  avec verrou `flock` réel, état sur disque et dépôts Git temporaires.
- La vérification réelle du timer installé continue d'utiliser le package pipx existant
  (`9609fd2`) sans cette correction, conformément à la consigne de ne pas modifier
  l'installation pipx ; la branche n'est pas fusionnée dans `a4-arena`.
- Si le processus est interrompu avant d'avoir marqué la tentative consommée, l'état reste
  `RETRY_PENDING` : aucune tentative consommée n'existe alors et le prochain sondage peut
  effectuer l'unique tentative, ce qui respecte la règle « une tentative marquée consommée
  n'est jamais relancée ».
- Le sondage reste un timer `systemd --user` actif uniquement pendant `RETRY_PENDING` ;
  aucun changement de fréquence hebdomadaire ni de calendrier n'est effectué.
