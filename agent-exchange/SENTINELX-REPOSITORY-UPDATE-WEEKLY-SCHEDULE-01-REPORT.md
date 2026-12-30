# SENTINELX-REPOSITORY-UPDATE-WEEKLY-SCHEDULE-01 — Rapport de vérification hebdomadaire

**Date :** 2026-12-30
**Mission :** `SENTINELX-REPOSITORY-UPDATE-CHECKER-INTEGRATION-AND-WEEKLY-SCHEDULE-01` — volet B
**Agent :** Freebuff
**Verdict B — Weekly Schedule :** **`PASS WITH RESERVATIONS`**
**Réserve unique :** revue indépendante Kiro ciblée du timer non encore réalisée (périmètre au §8). Toutes les autres conditions de `PASS` sont satisfaites et vérifiées en réel.

---

## 1. Architecture

- Nouveau module : `core/update_schedule.py` (logique timer, état, rendu des unités).
- CLI : groupe `netlab update schedule` avec `enable`, `disable`, `status` ; option interne
  cachée `netlab update check --scheduled` utilisée uniquement par le service.
- Timer utilisateur `systemd --user` (aucun service système, aucun `sudo`, aucun `linger`) :
  - `sentinelx-update-check.service` (`Type=oneshot`) ;
  - `sentinelx-update-check.timer` (`OnCalendar=Mon *-*-* 09:00:00`, `Persistent=true`).
- État utilisateur sous `~/.netlab/update_check/` (répertoire 0700, fichiers 0600) :
  `schedule.json` (dépôt, remote/branche éventuels, calendrier, date d'activation) et
  `last_check.json` (`last_attempt`, `last_success`, `last_failure`).
- Le service exécute **uniquement** la logique de `netlab update check` en lecture seule
  (`git ls-remote`). Il n'exécute jamais `fetch`, `apply`, `pull`, `merge`, `rebase`, `reset`,
  `clean`, `pip install`, mise à jour pipx ou téléchargement de dépendances.

## 2. Unités installées (contenu réel vérifié)

`~/.config/systemd/user/sentinelx-update-check.service` (0644) :

```ini
[Unit]
Description=SentinelX weekly Git repository update check (read-only)

[Service]
Type=oneshot
WorkingDirectory=/home/anonymous/sentinelX
ExecStart=/home/anonymous/.local/bin/sentinelx-netlab update check --scheduled
Environment=GIT_TERMINAL_PROMPT=0
Environment=GIT_ASKPASS=/bin/true
Environment=SSH_ASKPASS=/bin/true
Environment=LC_ALL=C
TimeoutStartSec=90
```

`~/.config/systemd/user/sentinelx-update-check.timer` (0644) :

```ini
[Unit]
Description=SentinelX weekly Git repository update check timer

[Timer]
OnCalendar=Mon *-*-* 09:00:00
Persistent=true
Unit=sentinelx-update-check.service

[Install]
WantedBy=timers.target
```

- Une seule ligne `OnCalendar` : une exécution par semaine, lundi 09:00 heure locale.
- Aucune directive quotidienne/horaire (`Daily`, `Hourly`, `OnUnitActiveSec`, `OnBootSec`,
  `OnActiveSec`, `OnStartupSec` absentes).
- `Persistent=true` : rattrapage unique au prochain démarrage du gestionnaire utilisateur si
  l'ordinateur était éteint à l'échéance ; pas de `linger`, donc au prochain démarrage de
  session utilisateur. Le second horaire possible (22:00) n'est pas programmé pour éviter deux
  exécutions le même lundi.
- `git ls-remote` conserve son timeout de 15 s ; `TimeoutStartSec=90` borne le service ;
  `GIT_TERMINAL_PROMPT=0` et `GIT_ASKPASS`/`SSH_ASKPASS=/bin/true` empêchent toute invite
  interactive ; l'authentification déjà configurée reste utilisable.

## 3. Commandes CLI

```bash
netlab update schedule enable [--repository <chemin> --remote <nom> --branch <nom>]
netlab update schedule disable
netlab update schedule status
```

- `enable` : vérifie `systemd --user`, refuse d'écraser une unité existante au contenu
  différent, installe les unités, enregistre la configuration, exécute
  `systemctl --user daemon-reload` puis `systemctl --user enable --now
  sentinelx-update-check.timer`, et affiche le statut. Si `systemd --user` est indisponible,
  échec explicite sans remplacement par `cron`/service système.
- `disable` : `systemctl --user disable --now sentinelx-update-check.timer`, arrêt du service,
  retrait des unités, `daemon-reload` ; la configuration et l'historique sous
  `~/.netlab/update_check/` sont conservés.
- `status` : état du timer (disponible, unités, activé, actif), fréquence, calendrier et
  `Persistent`, prochain lancement, dernier déclenchement, dépôt et branche contrôlés, commande
  exacte, date/statut de la dernière tentative, date/statut du dernier succès et dernier échec.
  Si la dernière tentative a échoué, le message rappelle que le dernier succès n'est pas une
  vérification fraîche.

## 4. Enregistrement du résultat et gestion des échecs

- `last_attempt` est toujours remplacé par la nouvelle tentative horodatée en UTC.
- Statuts de succès : `UP TO DATE`, `UPDATE AVAILABLE`, `LOCAL AHEAD`, `DIVERGED` →
  `last_success` est mis à jour.
- Statuts d'échec : `NETWORK ERROR`, `UNKNOWN`, `NO UPSTREAM` ou dépôt invalide →
  `last_attempt` et `last_failure` sont enregistrés, `last_success` reste le dernier résultat
  connu (jamais présenté comme frais).
- Aucun token, mot de passe ou credential n'est écrit : l'état ne contient que statuts, SHA,
  chemins et messages sûrs du checker (la sortie brute `stderr` de Git n'est jamais affichée).
- Détails techniques dans le journal utilisateur :
  `journalctl --user -u sentinelx-update-check.service`.

## 5. État réel après activation (2026-12-30)

| Élément | Valeur observée |
|---|---|
| `systemctl --user is-enabled sentinelx-update-check.timer` | `enabled` |
| `systemctl --user is-active sentinelx-update-check.timer` | `active` |
| `NextElapseUSecRealtime` | `Mon 2027-01-04 09:00:00 CAT` |
| `TimersCalendar` | `OnCalendar=Mon *-*-* 09:00:00 ; next_elapse=Mon 2027-01-04 09:00:00 CAT` |
| `systemctl --user list-timers --all` | 2 timers : `launchpadlib-cache-clean.timer` (préexistant, inchangé) et `sentinelx-update-check.timer` (hebdomadaire) |
| Exécution réelle déclenchée | `systemctl --user start sentinelx-update-check.service` → `Result=success`, `ExecMainStatus=0` |
| Résultat enregistré | `LOCAL AHEAD` (HEAD local `140fc76`, distant `ddd1fa4`), `~/.netlab/update_check/last_check.json` |
| Dépôt / branche contrôlés | `/home/anonymous/sentinelX`, branche locale `a4-arena` / upstream `origin` `a4-arena` |
| Dépôt après exécution | HEAD inchangé, `refs/remotes/origin/a4-arena` inchangé, aucun fetch/apply |
| Permissions | répertoire `0700`, `last_check.json` `0600`, `schedule.json` `0600`, unités `0644` |
| Journal | aucune URL, aucun token/mot de passe/secret |

Commande de vérification :

```bash
netlab update schedule status
systemctl --user list-timers --all
systemctl --user cat sentinelx-update-check.service sentinelx-update-check.timer
journalctl --user -u sentinelx-update-check.service
```

## 6. Tests ajoutés et couverture des 15 scénarios obligatoires

Fichier `tests/test_update_schedule.py` — **23 tests**, tous PASS, avec dépôts Git
temporaires, répertoires d'unités/état temporaires et faux `systemctl` isolé (aucun accès aux
vrais timers, au vrai `~/.netlab`, au réseau ou à `crontab`).

| # | Scénario obligatoire | Test(s) |
|---|---|---|
| 1 | Activation du timer | `test_enable_installs_and_enables_weekly_timer`, `test_cli_schedule_enable_and_disable` |
| 2 | Désactivation du timer | `test_disable_removes_units_and_keeps_history`, `test_cli_schedule_enable_and_disable` |
| 3 | Affichage du statut | `test_status_reports_timer_and_last_result` |
| 4 | Fréquence exactement hebdomadaire | `test_timer_frequency_is_exactly_weekly` |
| 5 | Absence de programmation quotidienne | `test_no_daily_or_higher_frequency_programming` |
| 6 | Prochaine échéance correcte | `test_next_occurrence_is_next_monday_0900`, `test_status_exposes_systemd_next_elapse` |
| 7 | Rattrapage après arrêt du système | `test_persistent_true_enables_catch_up_without_daily_checks` |
| 8 | Aucun fetch pendant une vérification planifiée | `test_scheduled_check_never_runs_fetch_or_apply` |
| 9 | Aucun apply pendant une vérification planifiée | `test_scheduled_check_never_runs_fetch_or_apply`, `test_scheduled_check_never_modifies_repository` |
| 10 | Absence de credentials dans les logs | `test_scheduled_network_error_has_no_credentials_in_logs_or_state` |
| 11 | Gestion d'un remote inaccessible | `test_unreachable_remote_is_recorded_as_network_error` |
| 12 | Préservation du dernier résultat connu après erreur réseau | `test_network_error_preserves_last_known_result` |
| 13 | Absence de lancement à chaque démarrage de SentinelX | `test_no_automatic_check_on_startup_help_or_manual_check` |
| 14 | Fonctionnement sans privilèges root | `test_enable_works_without_root_and_never_calls_sudo`, `test_refuses_root_operation` |
| 15 | Désactivation complète du timer | `test_disable_twice_and_reenable_is_complete` |

Tests complémentaires : refus d'écrasement d'une unité existante différente
(`test_enable_refuses_to_overwrite_existing_different_unit`), système `systemd --user`
indisponible sans repli `cron` (`test_systemd_unavailable_refuses_without_cron_fallback`),
commande du service limitée à `update check --scheduled` avec sélection explicite
(`test_service_only_runs_read_only_check_and_explicit_selection`), échec propre dans un
répertoire non Git (`test_scheduled_check_in_non_git_directory_records_unknown_failure`),
disponibilité du `check` manuel (`test_manual_check_keeps_working_with_schedule_status_available`).

## 7. Résultat des tests et non-régression

| Périmètre | Résultat |
|---|---|
| `tests/test_update_schedule.py` | 23 passed |
| `tests/test_repository_update_checker.py` | 35 passed |
| Suite ciblée worktree (schedule + checker + cli_help + cli_coherence + packaging) | 190 passed |
| Suite ciblée workspace principal après intégration (HOME isolé, `umask 022`) : schedule, checker, cli_help, cli_doctor, cli_coherence, packaging, netlab_interactive, smb_enum, nmap_product_version_display, nmap_service_attributes, netlab_discover_arp_os_separation, tool_enum4linux_path, tool_doctor_guidance, sentinel_netid, sentinel_netid_provisional | **602 passed** |

La suite complète du dépôt n'a pas été rejouée. `mypy`, `ruff`, `pylint` restent absents du
venv (`NOT PERFORMED`).

## 8. Revue indépendante Kiro — périmètre demandé

La revue Kiro précédente (`agent-exchange/SENTINELX-REPOSITORY-UPDATE-CHECKER-INDEPENDENT-REVIEW-01-REPORT.md`)
valide le checker manuel jusqu'à `31c4b02`, pas le timer. Revue ciblée à réaliser par Kiro,
limitée aux changements du timer (`core/update_schedule.py`, `netlab update schedule` dans
`cli.py`, `tests/test_update_schedule.py`, `docs/REPOSITORY-UPDATE-CHECKER.md` §5) :

1. contenu et permissions des unités `~/.config/systemd/user/sentinelx-update-check.{service,timer}` ;
2. comportement de `OnCalendar=Mon *-*-* 09:00:00` et `Persistent=true` ;
3. absence de `fetch`/`apply`/`pull`/`merge`/`rebase`/`reset`/`clean` et d'installation de
   package dans le service ;
4. absence de programmation quotidienne ou plus fréquente ;
5. sécurité des fichiers d'état (`~/.netlab/update_check/`, permissions, absence de secret) ;
6. absence de `sudo`, `linger`, service système ou repli `cron` ;
7. comportement de `enable`/`disable`/`status` et préservation de l'historique ;
8. absence d'exécution automatique au démarrage de SentinelX ou à l'ouverture du terminal.

## 9. Limites

- Le rattrapage après arrêt dépend du prochain démarrage du gestionnaire `systemd --user`
  (session utilisateur), car aucun `linger` n'est activé conformément à la mission.
- La vérification nécessite le package SentinelX installé contenant `netlab update schedule`
  (actualisé depuis le commit intégré `140fc76`) et `systemd --user`.
- Aucune vérification automatique ne modifie le dépôt : seul `netlab update fetch` ou
  `netlab update apply`, lancés explicitement par le propriétaire, peuvent le faire.
