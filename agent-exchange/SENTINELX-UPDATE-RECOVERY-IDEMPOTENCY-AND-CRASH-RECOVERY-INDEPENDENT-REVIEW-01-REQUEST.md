# Demande de revue indépendante — SENTINELX-UPDATE-RECOVERY-IDEMPOTENCY-AND-CRASH-RECOVERY-INDEPENDENT-REVIEW-01

**Objet :** revue ciblée et indépendante des corrections d'idempotence de `CHECKED_SUCCESS` et
de récupération des états `RETRY_RUNNING` orphelins de `core/update_recovery.py`.

**Branche à examiner :** `fix/update-recovery-idempotency-crash-state-01` (poussée sur `origin`).
**Base :** `a4-arena` local `28db129`.
**Commit de correction :** `c6e9e45` — `fix(update): preserve checked success and recover
orphaned retry states` (le commit de rapport/documentation est la tête de branche).
**Rapport de livraison :**
`agent-exchange/SENTINELX-UPDATE-RECOVERY-IDEMPOTENCY-AND-CRASH-RECOVERY-01-REPORT.md`.

## Périmètre ciblé

1. `core/update_recovery.py` :
   - `weekly_occurrence_id()` et la cohérence avec le fuseau horaire local du timer
     `OnCalendar=Mon *-*-* 09:00:00` ;
   - préservation de `CHECKED_SUCCESS` pour la même échéance dans
     `handle_scheduled_result()` ;
   - normalisation de `RETRY_RUNNING` orphelin sous `retry.lock` dans
     `run_retry_probe()` et `_normalize_interrupted_running()` ;
   - conservation du motif terminal existant (`RETRY_INTERRUPTED`) lors d'un échec
     ultérieur de même échéance.
2. `tests/test_update_recovery.py` : nouveaux tests d'idempotence, de fuseau horaire, de
   verrou détenu, d'état orphelin, d'interruption après consommation avant Git, de
   concurrence et de redémarrage.
3. `docs/REPOSITORY-UPDATE-CHECKER.md` : section « Idempotence et interruption ».

## Points de vérification exigés

- Absence de rétrogradation de `CHECKED_SUCCESS` par toute invocation ultérieure dans la
  même échéance hebdomadaire (succès ou `NETWORK ERROR`), avec date, résultat et
  informations du contrôle réussi conservés.
- Identité d'échéance stable et congruente avec le calendrier local configuré ; une
  nouvelle semaine ouvre un cycle indépendant ; nouvelles invocations même semaine sans
  doublon.
- Récupération correcte d'un `RETRY_RUNNING` orphelin : verrou indisponible → état conservé ;
  verrou disponible → normalisation atomique vers `RETRY_EXHAUSTED` avec motif explicite
  d'interruption, date d'interruption et dernière erreur connue ; jamais de retour vers
  `RETRY_PENDING`.
- Absence de doublons en concurrence (une seule transition persistée, protection `flock`).
- Respect strict de l'unique tentative : une tentative consommée avant Git n'est jamais
  rejouée automatiquement, y compris après interruption ou redémarrage.
- Non-régression : états `CHECKED_SUCCESS`, `RETRY_PENDING`, `RETRY_RUNNING`,
  `RETRY_COMPLETED`, `RETRY_FAILED`, `RETRY_EXHAUSTED`, timer hebdomadaire, sondage 5 min,
  commandes `enable`/`disable`/`status`, contrôle manuel `netlab update check`,
  permissions 0600/0700, absence de `fetch`/`apply` automatique, aucun changement pipx ou
  calendrier systemd.
- Vérification des tests : transitions JSON persistées avant/après, écritures atomiques,
  nombre réel d'exécutions `git ls-remote`, pas seulement des appels de fonctions mockées.

## Livrable attendu

Un rapport de revue indépendant avec verdict (`PASS`, `PASS WITH RESERVATIONS` ou `FAIL`),
preuve des vérifications et liste des réserves éventuelles.
