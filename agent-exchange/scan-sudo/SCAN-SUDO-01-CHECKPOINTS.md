# SCAN-SUDO-01 — Checkpoints SXAG

Convention SM-CP-01 (`sxag/memory/checkpoint.py`) **indisponible sur `a4-arena`**
(module présent uniquement sur les branches `sxag/*`). Les checkpoints sont donc
publiés ici, en texte, sans créer de mécanisme parallèle ni modifier `sxag/`.

- **Projet :** SentinelX
- **Tâche :** SCAN-SUDO-01
- **Branche :** `scan/privileged-nmap-sudo-01`
- **Base :** `8d08f5886b23171e66f21421fb799dae9ff23242` (= `origin/a4-arena` au lancement)

---

## START — 2026-12-20

- État : `IN_PROGRESS`
- Base vérifiée : `git rev-parse origin/a4-arena` = `8d08f58…` = HEAD ; working tree propre.
- Documents lus : `docs/project-reference/README.md`, `docs/MASTER-REFERENCE.md`
  (DEC-05), `docs/IMPLEMENTATION-TRACKING.md` (SM-MVP-01 / SM-CP-01), `AGENTS.md`.
- Périmètre : mécanisme commun minimal `core/nmap_privileges.py` ; usage dans
  `detect/udp_scan.py`, `recon/device_fingerprint.py`, `detect/tcp_scan.py` ;
  avertissement au démarrage de `netlab scan` dans `cli.py`.
- Politiques à préserver : refus root persistant (`core/storage_paths.py`),
  DEC-05 (`core/user_paths.py`), aucun changement de scoring/Finding/DB/pipeline.
- Travail parallèle : ticket #5 `FINDINGS-LIST-ENRICHMENT-01` — aucune modification
  des fonctions de rendu des Findings prévue ; `cli.py` limité au point d'entrée `scan`.

---

## STEP — Mécanisme et intégration

- Fichier ajouté : `core/nmap_privileges.py`
  - `build_nmap_command(cmd, privileged=...)` : préfixe `sudo` **uniquement** sur
    Linux, processus non-root, opération privilégiée ; refuse toute commande non-Nmap.
  - `sudo` simple (pas de `-E`, pas de prompt artisanal) ; absence de `sudo`
    → `SudoUnavailable` explicite.
  - `PRIVILEGED_NMAP_NOTICE` : message partagé CLI/scanners.
- Intégration :
  - `detect/udp_scan.py` : `_run_nmap_udp` privilégié ; échec → `None` → `UdpScanFailed`.
  - `recon/device_fingerprint.py` : seul `_run_nmap_os` est privilégié ; ping inchangé.
  - `detect/tcp_scan.py` : `sudo` seulement si le profil contient `-sS` (stealth).
  - `cli.py` : avertissement après le refus root et avant le panneau de scan.
- Tests ajoutés : `tests/test_scan_sudo.py` (32 cas). Deux assertions historiques
  (`sudo` absent des commandes privilégiées) ont été corrigées car elles
  décrivaient le défaut visé.
- Politiques intactes : `core/storage_paths.py`, `core/user_paths.py`,
  scoring/Finding/DB/pipeline non modifiés.

---

## RISK — 2026-12-20

- Aucune modification de politique effectuée : ni `core/storage_paths.py`, ni
  `core/user_paths.py`, ni DEC-05, ni le schéma/pipeline.
- Deux tests existants affirmaient `"sudo" not in command` pour UDP et `-O` ;
  ces assertions décrivaient le défaut corrigé. Elles sont remplacées par la
  vérification du `sudo` ciblé, sans affaiblir les politiques root/creds.
- `sudo` n'est jamais appliqué à une commande non-Nmap : garde `ValueError`
  testée (`test_non_nmap_command_is_refused`).
- Aucune opération Git destructive ; commit local sur branche dédiée uniquement.
- Environnement de test : charge disque élevée (plusieurs suites en parallèle
  d'autres worktrees) ; aucun échec attribué au changement.

---

## END — 2026-12-20

- État : `DONE` pour l'implémentation sur branche dédiée ; **non intégré**, en
  attente de revue indépendante et de validation propriétaire.
- Base : `8d08f5886b23171e66f21421fb799dae9ff23242` (= `origin/a4-arena`).
- Commit d'implémentation : `0f3d42849db193083aa92f52f1c617df6333981b`.
- Preuves :
  - `tests/test_scan_sudo.py` : **32 passed**.
  - `tests/test_scan_sudo.py + test_udp_scan.py + test_device_fingerprint.py +
    test_tcp_scan.py` : **232 passed**.
  - `test_storage_paths + test_database_paths + test_user_paths +
    test_creds_security + test_creds_cli` : **97 passed**.
  - `test_cli + test_scan_confirmations + test_scan_outcomes +
    test_pipeline_integration` : **161 passed** (627 s).
  - `test_sentinel_monitor + test_sentinel_baseline +
    test_sentinel_baseline_reliability + test_sentinel_stop_during_scan` :
    **167 passed** (582 s).
  - `test_cli_coherence + test_cli_help + test_cli_doctor` : 121 passed,
    1 timeout d'environnement (30 s) ; **retest isolé : passed (22,68 s)** ;
    tests OS ciblés : **9 passed**.
- Limites : aucun `sudo` réel exécuté `[MOCK]` ; validation terminal/lab
  `[DEFERRED]` ; aucun scan réseau réel `[NOT RUN]`.
- Rapport : `agent-exchange/scan-sudo/SCAN-SUDO-01-REPORT.md`.

---

## RISK — 2026-12-20 (correctifs post-revue)

- La revue indépendante (`SCAN-SUDO-01-INDEPENDENT-REVIEW.md`, verdict FAIL) a
  rendu trois constats : UDP XML incomplet accepté comme succès (HIGH), échec
  OS non propagé en statut partiel (MEDIUM), test d'avertissement sensible aux
  codes ANSI (LOW).
- Correctifs appliqués dans `632402b1717419d79d4af357cd7c0e9cbc1a08f9` :
  - `detect/udp_scan.py` : nouveau gate `_check_udp_xml` — run terminé, hôte up
    non timedout, table de ports, `scaninfo numservices` valide, nombre d'états
    de ports exact ; `<nmaprun/>` et table partielle → `UdpScanFailed`.
  - `recon/device_fingerprint.py` : `FingerprintFindings` (sous-classe `list`)
  avec `os_detection_failures` ; contrat `List[Finding]` préservé.
  - `cli.py` : étape `discover` marquée `partial` quand l'OS est indisponible ;
    `discover_status` de session reste `OK` (liste des machines complète),
    statut global de session `partial`.
  - `tests/test_scan_sudo.py` : assertions de texte dépouillées des ANSI Rich.
- Contrat T13 remplacé : un hôte UDP DOWN est désormais un échec explicite
  (`test_udp_down_host_is_explicit_failure`) au lieu d'un « completed » sans
  preuve. C'est exactement la garantie exigée par la revue ; le changement est
  signalé au propriétaire dans le rapport de deuxième revue.
- Politiques toujours intactes : DEC-05, `storage_paths`, `user_paths`,
  SQLite, scoring, rendu des Findings. `sudo` toujours limité à Nmap.
- Preuves locales après correctifs : `test_scan_outcomes + test_pipeline_integration`
  39 passed ; `test_scan_sudo + test_udp_scan + test_device_fingerprint +
  test_tcp_scan` 241 passed ; `test_cli_coherence` 59 passed (807 s).

---

## RISK — 2026-12-20 (itération 2 : second avis Copilot)

- Deuxième revue Copilot de `b5cf3d0` : verdict FAIL **partiel**.
  - Constat 1 (HIGH, UDP) : **partiellement corrigé** — `_recorded_udp_port_states`
    comptait des `<port protocol="udp">` sans élément `<state>` et des
    `<extraports>` sans attribut `state` ; une table d'apparence complète mais
    sans état pouvait passer le gate.
  - Constat 2 (MEDIUM, OS) : **corrigé au niveau du statut** — distinction
    `discover_status OK` + étape `partial` + session `partial` jugée cohérente.
  - Constat 3 (LOW, ANSI) : la revue a été interrompue par une erreur API avant
    de le statuer ; le fix est déjà prouvé localement (32 passed avec
    `FORCE_COLOR=1`).
- Correctif `6a246f33c04bd510c6bf35941b95fa844f10b612` : tout `<port>` UDP doit
  porter un `<state>` ; tout `<extraports>` doit porter un `state` et un count
  valide ; sinon `UdpScanFailed` explicite. Tests ajoutés
  (`test_explicit_port_without_state_raises`, `test_extraports_without_state_raises`).
- Preuves locales : `test_udp_scan + test_scan_sudo + test_scan_outcomes`
  **102 passed** ; `test_pipeline_integration + test_device_fingerprint +
  test_tcp_scan` **180 passed** ; `test_cli + test_scan_outcomes +
  test_pipeline_integration + test_scan_confirmations` **161 passed** (772 s) ;
  `test_sentinel_*` **167 passed** (658 s).
- Push autorisé par le propriétaire (« itérez avec Copilot jusqu'à achèvement ») ;
  aucune intégration/merge.
- Troisième passe Copilot lancée sur `6a246f3` (lecture seule).

---

## END (final) — 2026-12-20

- État : implémentation + itérations de revue terminées ; **non intégré**, en
  attente de décision propriétaire (intégration/merge).
- Branche publiée : `origin/scan/privileged-nmap-sudo-01` = HEAD local
  `99aa42f3eb935cec8bf5f5bc4200451a82c08f18` (vérifié par `git ls-remote`).
- Base : `8d08f5886b23171e66f21421fb799dae9ff23242`.
- Constats de revue fermés : gate UDP étanche (sonde exacte du reviewer
  rejetée explicitement à `6a246f3`), statut partiel OS, tests ANSI.
- Verdict de synthèse : PASS WITH RESERVATIONS (revue formelle d'une troisième
  passe impossible : pannes API Copilot ; preuves ciblées exhaustives).
- Worktrees de revue jetables supprimés.
- Décisions restantes du propriétaire : intégration de la branche et éventuelle
  revue indépendante finale complète.
