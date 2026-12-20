# DELIVERY REPORT — SCAN-SUDO-01

## 1. Résumé

- **Objectif :** lancer via `sudo` uniquement les processus Nmap qui exigent des
  privilèges sous Linux (UDP `-sU`, OS `-O`, TCP SYN `-sS`), afficher un
  avertissement au démarrage de `netlab scan`, et ne jamais transformer un échec
  de privilèges en résultat vide présenté comme un succès.
- **Résultat :** `DONE` (implémentation + tests ciblés et régressions pertinentes ;
  **non intégré**, en attente de validation propriétaire).
- **Agent / modèle / endpoint :** Freebuff — DeepSeek V4.1 Flash
  (`deepseek-ai/DeepSeek-V4.1-Flash-1017`, provider `modelscope-ai`).
- **Approbation propriétaire de référence :** mission SCAN-SUDO-01
  (« Autorisation d'implémenter sur une branche dédiée. Aucune intégration sans
  validation du propriétaire »), puis autorisation du 2026-12-20 d'itérer avec
  Copilot jusqu'à achèvement de l'implémentation (« tu as le droit de le
  démarrer pour la revue jusqu'à ce que vous finissiez l'implémentation »).

## 1bis. Correctifs post-revue indépendante (2026-12-20)

La revue indépendante (`SCAN-SUDO-01-INDEPENDENT-REVIEW.md`, verdict FAIL) a
rendu trois constats ; tous sont corrigés dans le commit
`632402b1717419d79d4af357cd7c0e9cbc1a08f9`, poussé puis revu une seconde fois :

1. **HIGH — UDP :** nouveau gate `_check_udp_xml` dans `detect/udp_scan.py`.
   Un scan UDP n'est un succès que si le XML prouve un run terminé
   (`runstats/finished`), un hôte `up` non `timedout`, une table de ports, un
   `scaninfo protocol="udp" numservices` valide, et un nombre d'états de ports
   exactement égal au nombre planifié (ports explicites + groupes
   `<extraports>`). `<nmaprun/>` seul, hôte DOWN, timeout, table partielle ou
   compteur invalide → `UdpScanFailed` explicite. Un scan complet à zéro port
   ouvert reste un succès.
2. **MEDIUM — OS :** `fingerprint()` renvoie désormais `FingerprintFindings`
   (sous-classe de `list`, contrat `List[Finding]` préservé) avec
   `os_detection_failures`. `cli._run_pipeline` marque l'étape `discover`
   `partial` quand l'OS est indisponible ; `discover_status` de session reste
   `OK` (la liste des machines est complète) et le statut global de session
   devient `partial`.
3. **LOW — ANSI :** `tests/test_scan_sudo.py` dépouille les séquences Rich
   avant d'asserter le texte de l'avertissement.

**Changement de contrat assumé :** la limitation T13 (« hôte DOWN en UDP =
completed ») est remplacée par un échec explicite, conformément au critère
d'acceptation « jamais un résultat vide présenté comme un succès ». Le test
`test_udp_down_host_stays_completed_t13_limitation` devient
`test_udp_down_host_is_explicit_failure`. Ce changement est signalé au
propriétaire pour acceptance.

## 2. Périmètre

- **Fichiers créés :**
  - `core/nmap_privileges.py` — mécanisme commun minimal.
  - `tests/test_scan_sudo.py` — 32 tests ciblés.
  - `agent-exchange/scan-sudo/SCAN-SUDO-01-REPORT.md` (ce rapport).
  - `agent-exchange/scan-sudo/SCAN-SUDO-01-CHECKPOINTS.md` — checkpoints SXAG.
- **Fichiers modifiés :**
  - `detect/udp_scan.py` — `_run_nmap_udp` construit sa commande via le mécanisme
    commun, opération privilégiée.
  - `recon/device_fingerprint.py` — `_run_nmap_os` privilégié ; `_run_nmap_ping`
    reste strictement inchangé (aucun `sudo`).
  - `detect/tcp_scan.py` — `_run_nmap_tcp` n'ajoute `sudo` que si le profil
    contient un flag privilégié (`-sS` en `stealth`).
  - `cli.py` — import + 5 lignes dans `scan()`, après le refus root et avant le
    panneau : avertissement Linux non-root. Aucune fonction de rendu des Findings
    touchée (ticket #5 préservé).
  - `tests/test_udp_scan.py`, `tests/test_device_fingerprint.py` — deux assertions
    historiques (`"sudo" not in command`) qui décrivaient exactement le défaut
    corrigé ont été mises à jour pour vérifier le `sudo` ciblé.
  - `tests/test_cli_coherence.py` — fixture autouse qui fixe la présence de
    `sudo` pour les tests de détection OS à frontière `subprocess` simulée :
    sans elle, ces tests dépendraient de l'installation de `sudo` de la machine,
    pas du code testé. Aucun test produit modifié.
- **Fichiers non touchés / protégés :**
  - `core/storage_paths.py`, `core/user_paths.py` (DEC-05 et politique root intactes).
  - `core/finding.py`, `core/risk_scorer.py`, `core/database.py`, pipeline général,
    schéma SQLite, rapports.
  - Fonctions de rendu des Findings de `cli.py`.
- **Écart de périmètre :** aucun. Aucun `sudo -E`, aucun `shell=True`, aucune
  élévation pour Python/SQLite/rapports.

## 3. Preuves

- **Base :** `8d08f5886b23171e66f21421fb799dae9ff23242` = `origin/a4-arena`
  vérifié par `git fetch` + `git rev-parse origin/a4-arena` au lancement
  (identique à HEAD, arbre de travail propre).
- **Branche :** `scan/privileged-nmap-sudo-01`.
- **SHA final (commit d'implémentation) :**
  `0f3d42849db193083aa92f52f1c617df6333981b`.
  Le présent rapport et les checkpoints sont ajoutés par un second commit de
  documentation sur la même branche.
- **SHA correctifs post-revue :** `632402b1717419d79d4af357cd7c0e9cbc1a08f9`.
- **HEAD de la branche publiée :** `62cff1c78127ab4372e17f34aaa463a15c071fef`
  (implémentation + rapport + checkpoint + correctifs + rapport de revue).
- **État Git initial :** propre, HEAD détaché sur `8d08f58`.
- **État Git final :** branche dédiée, commit unique d'implémentation, aucun push.
- **Diff :** voir section 8.
- **Travail parallèle :** ticket #5 `FINDINGS-LIST-ENRICHMENT-01` non présent dans
  la base `8d08f58` au lancement ; aucune fonction de rendu des Findings modifiée.
  En cas d'intégration ultérieure de #5, réconciliation à faire sans écraser ses
  modifications (seul le point d'entrée `scan()` a été touché).

## 4. Tests

- **Commande :** `python -m pytest tests/test_scan_sudo.py tests/test_udp_scan.py tests/test_device_fingerprint.py tests/test_tcp_scan.py -q`
  - **Code retour :** 0 — **232 passed**.
- **Commande :** `python -m pytest tests/test_storage_paths.py tests/test_database_paths.py tests/test_user_paths.py tests/test_creds_security.py tests/test_creds_cli.py -q`
  - **Code retour :** 0 — **97 passed**.
- **Commande :** `python -m pytest tests/test_scan_sudo.py -q`
  - **Code retour :** 0 — **32 passed**.
- **Régressions CLI / pipeline / Sentinel :** voir section 8 (résultats exacts).
- **Échecs :** aucun sur les suites exécutées.
- **Non exécuté :** aucun scan réseau réel `[NOT RUN]` ; aucun test de laboratoire
  avec un vrai `sudo` interactif `[DEFERRED]` (voir limites).

Couverture exigée par le ticket :

| Exigence | Test | Résultat |
|---|---|---|
| Commande Nmap ordinaire sans `sudo` | `test_ordinary_command_is_not_prefixed`, `test_ordinary_tcp_profiles_do_not_use_sudo`, `test_ping_discovery_does_not_use_sudo` | PASS |
| UDP privilégié via `sudo` (Linux non-root) | `test_udp_scan_uses_sudo` | PASS |
| Détection OS via `sudo` | `test_os_detection_uses_sudo` | PASS |
| Profil TCP SYN (`-sS`) via `sudo` | `test_stealth_tcp_profile_uses_sudo` | PASS |
| Commande non privilégiée inchangée | `test_non_linux_is_unchanged`, `test_root_does_not_use_sudo` | PASS |
| Absence de `sudo` → échec explicite | `test_missing_sudo_*` (4 tests) | PASS |
| Échec d'authentification / absence de terminal ≠ faux positif | `test_udp_auth_failure_is_not_an_empty_success`, `test_udp_without_terminal_is_not_an_empty_success`, `test_stealth_tcp_auth_failure_fails_the_scan`, `test_os_auth_failure_is_not_a_successful_fingerprint` | PASS |
| `stdout` XML / `stderr` correctement traités | `TestProcessContractPreserved` (4 tests) | PASS |
| `sudo netlab scan` toujours refusé | `test_sudo_netlab_scan_is_still_refused` | PASS |
| `creds` toujours refusées sous root | `test_creds_are_still_refused_under_root` + suites `test_creds_security`/`test_creds_cli` | PASS |
| Données/rapports sous l'utilisateur normal | `test_scans_and_persistence_keep_user_storage_identity`, garde non-Nmap de `build_nmap_command` | PASS |

## 5. Critères d'acceptation

- **C1 — étapes Nmap privilégiées via `sudo` sans lancer SentinelX en root :** PASS.
  `core/nmap_privileges.py` ne préfixe que l'argv Nmap ; le test
  `test_non_nmap_command_is_refused` garantit qu'aucune autre commande ne peut
  être élevée. `[MOCK]` pour l'analyse d'argv ; pas de test réel `sudo`.
- **C2 — commandes ordinaires sans `sudo` :** PASS (TCP normal/aggressive, ping).
- **C3 — avertissement au démarrage sous Linux non-root :** PASS
  (`TestScanWarning`, texte exact de `PRIVILEGED_NMAP_NOTICE`).
- **C4 — erreurs de privilèges explicitement remontées :** PASS. Absence de
  `sudo` → `SudoUnavailable` affiché + `None` ; code retour non nul → message
  `stderr` existant + `UdpScanFailed`/`TcpScanFailed`.
- **C5 — DEC-05 et stockage root intacts :** PASS (97 tests dédiés + suites creds).
- **C6 — tests ciblés et régressions pertinentes :** PASS.

## 5bis. Impact documentaire

- **Carte d'impact :**
  - `core/nmap_privileges.py` : créé — nouveau mécanisme, documenté en tête de fichier.
  - `detect/udp_scan.py` : modifié — docstrings mises à jour (comportement sudo ciblé).
  - `recon/device_fingerprint.py` : modifié — docstrings mises à jour.
  - `detect/tcp_scan.py` : modifié — docstrings mises à jour.
  - `cli.py` : modifié — avertissement utilisateur visible.
  - `docs/IMPLEMENTATION-TRACKING.md` : **non modifié** — l'entrée de suivi est
    réservée à l'intégration/validation propriétaire ; le ticket #5 travaille en
    parallèle sur le même fichier. Statut réel rapporté ici en attendant.
  - `docs/MASTER-REFERENCE.md` : **non modifié** — aucune décision produit nouvelle ;
    DEC-05 et politique root restent la référence.
  - `README.md` : **non modifié** — usage inchangé (`netlab scan`), l'avertissement
    est affiché par le CLI.
- **Documents contrôlés sans modification :** `docs/project-reference/README.md`,
  `AGENTS.md`, `docs/SENTINELX-AGENT-ROUTING-ARCHITECTURE.md` — protocole appliqué,
  aucune décision à enregistrer.
- **Décisions propriétaire nouvelles :** aucune. Aucune décision implicite sur le
  nombre de demandes d'authentification `sudo` ni sur un cache de credentials.
- **Communications agent-exchange concernées :** `agent-exchange/scan-sudo/`
  (nouveau, ce rapport + checkpoints) ; ticket #5 non modifié.

## 6. Revue indépendante

- **Reviewer :** aucun — l'implémenteur ne s'auto-review pas.
- **Verdict :** en attente d'une revue indépendante et de la validation propriétaire.
- **Réserves :** voir section 7.

## 7. Risques et limites

- **Régressions possibles :** un environnement Linux sans `sudo` installé fait
  désormais échouer explicitement UDP/OS/`stealth` (comportement voulu) là où
  Nmap échouait déjà faute de privilèges. Les profils TCP `normal`/`aggressive`
  et le ping restent strictement inchangés.
- **[MOCK]** Tous les tests de privilèges vérifient l'argv et les codes retour
  simulés ; aucun `sudo` réel n'a été exécuté.
- **[DEFERRED]** Validation en laboratoire avec un vrai terminal interactif
  (demande de mot de passe, succès, échec d'authentification) et vérification que
  les fichiers `~/.netlab` restent la propriété de l'utilisateur.
- **[NOT RUN]** Aucun scan réseau réel.
- **Limite de contrat OS (MISE À JOUR post-revue) :** un échec de `nmap -O`
  (sudo absent/refusé) laisse l'hôte conservé sans empreinte OS avec message
  explicite ; depuis le commit `632402b`, l'étape `discover` est marquée
  `partial` et le statut global de session devient `partial` (voir section 1bis).
  La liste des machines reste complète, donc `discover_status` de session reste
  `OK` — la dégradation ne touche que le statut d'exécution, pas la couverture.
- **Demandes `sudo` répétées :** OS detection lance un processus par hôte, donc
  `sudo` peut redemander le mot de passe selon la politique `timestamp_timeout`.
  Aucun cache ni `sudo -v` n'a été ajouté (élargissement interdit).
- **Checkpoints SXAG :** le module `sxag/memory/checkpoint.py` n'existe pas sur
  `a4-arena` (branches `sxag/*` uniquement) ; les checkpoints START/STEP/END sont
  publiés en texte dans `agent-exchange/scan-sudo/SCAN-SUDO-01-CHECKPOINTS.md`
  plutôt que d'importer ou recréer ce mécanisme.
- **Décisions en attente du propriétaire :** intégration de la branche, revue
  indépendante, éventuelle mise à jour de `docs/IMPLEMENTATION-TRACKING.md`.

## 8. Résultats de régression complémentaires

Exécutés le 2026-12-20 (worktree `tidy-planet`, branche
`scan/privileged-nmap-sudo-01`) :

| Commande | Résultat |
|---|---|
| `pytest tests/test_scan_sudo.py tests/test_udp_scan.py tests/test_device_fingerprint.py tests/test_tcp_scan.py -q` | **232 passed**, exit 0 |
| `pytest tests/test_storage_paths.py tests/test_database_paths.py tests/test_user_paths.py tests/test_creds_security.py tests/test_creds_cli.py -q` | **97 passed**, exit 0 |
| `pytest tests/test_cli.py tests/test_scan_confirmations.py tests/test_scan_outcomes.py tests/test_pipeline_integration.py -q` | **161 passed**, exit 0 (627 s) |
| `pytest tests/test_sentinel_monitor.py tests/test_sentinel_baseline.py tests/test_sentinel_baseline_reliability.py tests/test_sentinel_stop_during_scan.py -q` | **167 passed**, exit 0 (582 s) |
| `pytest tests/test_cli_coherence.py tests/test_cli_help.py tests/test_cli_doctor.py -q` | **121 passed, 1 failed** — échec `test_real_cli_subprocess_reports_discover_failure` par `subprocess.TimeoutExpired` (30 s) sous forte contention disque (suite de 11 min). **Retest isolé : 1 passed (22,68 s)**. Tests OS ciblés après fixture : **9 passed**. |
| `pytest tests/test_cli_coherence.py -q -k "os_timeout or ping_timeout or os_unexpected or os_environment or real_cli_subprocess"` | **9 passed**, exit 0 (168 s) |

Après les correctifs post-revue (`632402b`), mêmes suites du 2026-12-20 :

| Commande | Résultat |
|---|---|
| `pytest tests/test_scan_sudo.py tests/test_udp_scan.py tests/test_device_fingerprint.py tests/test_tcp_scan.py -q` | **241 passed**, exit 0 |
| `pytest tests/test_scan_outcomes.py tests/test_pipeline_integration.py -q` | **39 passed**, exit 0 (390 s) |
| `pytest tests/test_cli_coherence.py -q` | **59 passed**, exit 0 (807 s) |
| `pytest tests/test_scan_confirmations.py -q` | **14 passed**, exit 0 (51 s) |
| `pytest tests/test_storage_paths.py tests/test_database_paths.py tests/test_user_paths.py tests/test_creds_security.py tests/test_creds_cli.py -q` | **97 passed**, exit 0 |
| `pytest tests/test_cli.py tests/test_scan_outcomes.py tests/test_pipeline_integration.py tests/test_scan_confirmations.py -q` (HEAD `b5cf3d0`, post-correctifs) | **161 passed**, exit 0 (772 s) |
| `pytest tests/test_sentinel_monitor.py tests/test_sentinel_baseline.py tests/test_sentinel_baseline_reliability.py tests/test_sentinel_stop_during_scan.py -q` (HEAD `b5cf3d0`, post-correctifs) | **167 passed**, exit 0 (658 s) |
| `pytest tests/test_scan_sudo.py -q` (sans couleur) | **32 passed** |
| `FORCE_COLOR=1 pytest tests/test_scan_sudo.py -q` | **32 passed** (fix ANSI) |

Aucun échec lié au changement : l'unique échec de la première passe est un
dépassement du timeout de 30 s d'un sous-processus Python pendant la contention
disque, reproduit en succès au retest isolé.

## 9. Diff des fichiers modifiés

Commit d'implémentation : `0f3d42849db193083aa92f52f1c617df6333981b`
(base `8d08f5886b23171e66f21421fb799dae9ff23242`).
Commit correctifs post-revue : `632402b1717419d79d4af357cd7c0e9cbc1a08f9`.

```text
 cli.py                           |   6 +
 core/nmap_privileges.py          | 132 ++++++++++++++++
 detect/tcp_scan.py               |  21 ++-
 detect/udp_scan.py               |  15 +-
 recon/device_fingerprint.py      |  18 ++-
 tests/test_cli_coherence.py      |  16 ++
 tests/test_device_fingerprint.py |  14 +-
 tests/test_scan_sudo.py          | 320 +++++++++++++++++++++++++++++++++++++++
 tests/test_udp_scan.py           |  15 +-
 9 files changed, 547 insertions(+), 10 deletions(-)
```

Diff complet reproductible :

```bash
git show 0f3d42849db193083aa92f52f1c617df6333981b
# ou
git diff 8d08f5886b23171e66f21421fb799dae9ff23242 0f3d42849db193083aa92f52f1c617df6333981b
# puis les correctifs post-revue :
git diff f4ec78ac71469db748ad3cf3098627a7be6e9831 632402b1717419d79d4af357cd7c0e9cbc1a08f9
```

Points saillants :

- `core/nmap_privileges.py` (nouveau, 132 lignes) : `build_nmap_command`,
  `flags_require_privileges`, `privilege_notice_required`, `SudoUnavailable`,
  `PRIVILEGED_NMAP_NOTICE`. Garde : toute commande dont `argv[0]` n'est pas
  `nmap` est refusée.
- `detect/udp_scan.py` : `+ build_nmap_command(base_cmd, privileged=True)`,
  capture de `SudoUnavailable` → affichage rouge + `None` (échec explicite).
- `recon/device_fingerprint.py` : même traitement pour `_run_nmap_os` ; le ping
  n'est pas modifié.
- `detect/tcp_scan.py` : `privileged=flags_require_privileges(flags)` ; seul
  `stealth` (`-sS`) passe par sudo.
- `cli.py` : import + 5 lignes dans `scan()` pour l'avertissement, après le
  refus root.
