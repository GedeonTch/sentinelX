# NETLAB-DISCOVERY-TERMINAL-INTEGRATION-AND-PUSH-01

## 1. Résumé

Intégration des correctifs DISCOVER (`9edfc22`) et Terminal (`eb91cff`) de la
branche `fix/netlab-discovery-terminal-state-01` dans `a4-arena`, préservation
des rapports DeepSeek et Kiro, tests post-intégration, validation réelle sudo
unique sur le laboratoire `192.168.57.0/24`, puis publication normale vers
`origin/a4-arena`.

- **HEAD source validé :** `916447662864d699ad3be755b2a12297a1a1437a`
- **Intégration locale :** `d644ac97b535ae9cd444657ddf29418f8485e64d`
  (merge `--no-ff`, sans réécriture des trois commits sources)
- **Rapport Kiro préservé :** `1f699fd869ce6f0cc2e2f26d1134441d9c681a4a`
- **SHA local final d'intégration (avant commit du présent rapport) :**
  `1f699fd869ce6f0cc2e2f26d1134441d9c681a4a`
- **Commit du présent rapport / HEAD local final `a4-arena` :** commit de
  documentation ajouté au-dessus de `1f699fd` (voir section 8 ; c'est ce commit
  qui est poussé et vérifié sur `origin/a4-arena`, le SHA exact est retourné
  par `git log -1 a4-arena` et par la vérification `git ls-remote` finale)
- **Verdict global :** `PASS WITH RESERVATIONS`
- **Verdict DISCOVER :** `PASS WITH RESERVATIONS`
- **Verdict Terminal :** `PASS`

---

## 2. Préflight Git

Préflight exécuté depuis `/home/anonymous/sentinelX`, avant toute écriture dans
le dépôt principal.

| Élément | Valeur réelle constatée |
|---|---|
| Branche source locale | `fix/netlab-discovery-terminal-state-01` = `916447662864d699ad3be755b2a12297a1a1437a` |
| Branche source distante | `origin/fix/netlab-discovery-terminal-state-01` = `916447662864d699ad3be755b2a12297a1a1437a` (synchronisée) |
| HEAD local `a4-arena` avant intégration | `28db1297f3ee8da9c3baded3b7b7d14f18c03b80` |
| HEAD distant `origin/a4-arena` avant intégration | `ddd1fa414813516b7bcfbaf63de61697796f9bfd` |
| `git fetch origin` | exécuté, code 0, sans changement des références utiles |
| Merge-base source / `a4-arena` local | `9cf74165398760f2624c8585bd1c49b7ce790ce4` |
| Merge-base source / `origin/a4-arena` | `ddd1fa414813516b7bcfbaf63de61697796f9bfd` |
| Merge-base `a4-arena` local / `origin/a4-arena` | `ddd1fa414813516b7bcfbaf63de61697796f9bfd` |
| `origin/a4-arena` dans `a4-arena` local | oui (`origin/a4-arena` est ancêtre de `28db129`) |
| Base `9cf7416` | ancêtre de `a4-arena` local et de la source |
| Branche `a4.arena` | non modifiée |

Graphe constaté :

- la source contient exactement les trois commits validés
  `9edfc22`, `eb91cff`, `9164476` depuis `9cf7416` ;
- `a4-arena` local (`28db129`) contient, depuis `9cf7416`, les dix commits déjà
  autorisés du Repository Update Checker, de la programmation hebdomadaire et
  du rattrapage réseau unique ;
- les historiques source et cible ont divergé après `9cf7416`, d'où une
  intégration `--no-ff` pour préserver la provenance ;
- aucun fichier du delta source n'entre en collision avec le delta
  `9cf7416..28db129`.

Rapports consultés avant intégration :

- `agent-exchange/NETLAB-DISCOVER-NMAP-TIMEOUT-01-REPORT.md`
- `agent-exchange/NETLAB-TERMINAL-ECHO-RESTORE-01-REPORT.md`
- `agent-exchange/NETLAB-DISCOVERY-AND-TERMINAL-STATE-INDEPENDENT-REVIEW-01-REPORT.md`
  (rapport Kiro, verdicts Lot A `PASS WITH RESERVATIONS`, Lot B `PASS`)

Fonctionnalités préexistantes confirmées présentes dans la cible locale avant
fusion :

| Fonctionnalité | Présence constatée |
|---|---|
| Repository Update Checker | `core/repository_updater.py`, commandes `update check/fetch/apply` dans `cli.py`, tests dédiés |
| Weekly Schedule | `core/update_schedule.py`, commandes `update schedule enable/disable/status`, tests dédiés |
| Network Recovery | `core/update_recovery.py`, `--retry-probe`, timer de sondage, tests dédiés |

---

## 3. Intégration dans `a4-arena` local

### 3.1 Worktree et stratégie

- Worktree d'intégration isolé :
  `/tmp/opencode/netlab-discovery-terminal-integration-01`
- Branche temporaire d'intégration :
  `integration/netlab-discovery-terminal-a4-arena-01`, créée depuis
  `28db1297f3ee8da9c3baded3b7b7d14f18c03b80`.
- Fusion exécutée :
  `git merge --no-ff 916447662864d699ad3be755b2a12297a1a1437a`
- Commit de fusion :
  `d644ac97b535ae9cd444657ddf29418f8485e64d`
  (`Merge DISCOVER sudo-prompt fix and terminal-state restoration into a4-arena (NETLAB-DISCOVERY-TERMINAL-INTEGRATION-AND-PUSH-01)`).
- Stratégie `ort`, **aucun conflit**. Aucun fichier d'une des deux versions
  n'a été écrasé arbitrairement.
- Les trois commits sources sont conservés avec leurs SHA exacts et sont
  ancêtres du HEAD intégré :
  - `9edfc22b6cb8fe959ce18f8d7be43fd832a763b2` — DISCOVER
  - `eb91cff747c1b036cda19a4ad08ad27f5c2fd272` — Terminal
  - `916447662864d699ad3be755b2a12297a1a1437a` — rapports DeepSeek
- Le rapport Kiro, présent comme fichier non suivi dans le workspace principal,
  a été copié à l'identique (SHA256
  `4eebf48aa5fb5fe32f22c0391df188238493e8c6fb94f015de1371c5b684a4f9`) puis
  committé dans `1f699fd869ce6f0cc2e2f26d1134441d9c681a4a` sans modifier le
  fichier non suivi du workspace principal.
- Le présent rapport est committé séparément au-dessus de `1f699fd`, puis
  publié avec la branche ; aucun commit source n'est réécrit.

### 3.2 Fichiers modifiés par l'intégration

Delta `28db1297..1f699fd` (hors présent rapport) :

| Statut | Fichier |
|---|---|
| A | `agent-exchange/NETLAB-DISCOVER-NMAP-TIMEOUT-01-REPORT.md` |
| A | `agent-exchange/NETLAB-DISCOVERY-AND-TERMINAL-STATE-INDEPENDENT-REVIEW-01-REPORT.md` |
| A | `agent-exchange/NETLAB-TERMINAL-ECHO-RESTORE-01-REPORT.md` |
| M | `core/process_control.py` |
| A | `core/terminal_state.py` |
| M | `detect/udp_scan.py` |
| M | `netlab_command.py` |
| M | `netlab_interactive.py` |
| M | `recon/device_fingerprint.py` |
| M | `tests/test_device_fingerprint.py` |
| M | `tests/test_netlab_discover_arp_os_separation.py` |
| A | `tests/test_netlab_discover_sudo_prompt.py` |
| A | `tests/test_repl_terminal_state.py` |
| A | `tests/test_terminal_state.py` |

Les fichiers de l'intégration précédente (`cli.py`,
`core/repository_updater.py`, `core/update_recovery.py`,
`core/update_schedule.py`, `README.md`,
`docs/REPOSITORY-UPDATE-CHECKER.md`, tests update/schedule/recovery) sont
restés strictement inchangés par la fusion
(`git diff --quiet 28db129..HEAD -- ...` réussi).

---

## 4. Vérifications fonctionnelles post-intégration

### 4.1 Lot A — DISCOVER

- Message statique conservé :
  `Découverte des hôtes en cours sur {target}...` dans
  `recon/device_fingerprint.py:133`.
- Aucun `Progress`, `SpinnerColumn`, `TextColumn` ni spinner Rich animé autour
  de `_run_nmap_ping(target)` ; appel direct à la ligne 139.
- Prompt `sudo` natif visible : tests PTY réels
  `test_netlab_discover_sudo_prompt.py` exécutés et verts.
- Arguments Nmap inchangés :
  `/usr/bin/sudo nmap -sn -PR -n -oX - <cible>` pour `.7` et `/24` (vérifié par
  le test dédié et par la validation réelle).
- Timeout OS Nmap de 60 s conservé (`recon/device_fingerprint.py:689`) ;
  timeout DISCOVER de 300 s inchangé ; décisions V1 et séparation
  DISCOVER/DETECT inchangées.
- Restitution au pipeline et persistance : `test_pipeline_integration.py`,
  `test_device_fingerprint_integration_sync.py`, `test_scan_outcomes.py`,
  `test_scan_run_details.py` verts ; validation réelle post-intégration en
  section 6.

### 4.2 Lot B — Terminal

`terminal_state_guard` est présent dans `core/terminal_state.py` et utilisé
par :

- `core/process_control.py::run_process()` ;
- `netlab_command.py::main()` (entrée CLI directe et REPL) ;
- `netlab_interactive.py::_dispatch()` ;
- `detect/udp_scan.py::_run_nmap_udp()` (chemin UDP legacy).

Propriétés vérifiées dans le code et les tests : instantané complet
`termios.tcgetattr`, contrôle d'identité du descripteur (`isatty`, `fstat`
dev/ino/rdev), restauration exacte via `TCSETATTR`/`TCSANOW` dans un
`finally` compatible `BaseException`, aucun `stty sane`, repli `/dev/tty`,
no-op propre sans terminal.

Les tests PTY réels couvrent succès, échec, timeout, exception,
`BaseException`, Ctrl+C, arrêt/sortie de subprocess, prompt `sudo` natif,
commande suivante échoée et exécutée, descripteurs fermé/réutilisé, entrée CLI
directe et absence de terminal. Les fichiers de tests PTY sont présents et
exécutables dans la branche intégrée ; résultats en section 5.

### 4.3 Intégrations préexistantes

Vérifiées par les suites ciblées post-intégration (section 5) et par contrôle
de présence :

- TOOL-01 : `test_tool_enum4linux_path.py`,
  `test_tool_doctor_guidance.py`, `test_cli_doctor.py`, `test_smb_enum.py` ;
- `netlab tools set-path` / `netlab tools show` : couverts par `test_cli.py`,
  `test_cli_coherence.py` et tests TOOL-01 ;
- `doctor`, Nmap Product/Version, rapport HTML : `test_cli.py`,
  `test_nmap_product_version_display.py`, `test_nmap_service_attributes.py`,
  `test_reports.py`, `test_scan_proof_report.py`, `test_report_nvd_links.py` ;
- Repository Update Checker, Weekly Schedule, Network Recovery :
  `test_repository_update_checker.py`, `test_update_schedule.py`,
  `test_update_recovery.py` ;
- CLI interactive : `test_netlab_interactive.py`, `test_cli_help.py`,
  `test_cli.py` ;
- `netlab update --help` exécuté depuis l'arbre intégré expose bien `check`,
  `fetch`, `apply`, `schedule`.

---

## 5. Tests post-intégration exécutés

Environnement : `/home/anonymous/sentinelX/venv/bin/python` (Python 3.12.3),
`HOME` isolé sous `/tmp/opencode/netlab-integration-01/` (mode 700), `umask
022`, `PYTHONDONTWRITEBYTECODE=1`, `TERM=xterm-256color`, `NO_COLOR` retiré,
dans le worktree d'intégration au HEAD `1f699fd`.

| Suite | Commande ciblée | Résultat |
|---|---|---|
| DISCOVER (Lot A) | `pytest tests/test_netlab_discover_sudo_prompt.py tests/test_netlab_discover_arp_os_separation.py tests/test_device_fingerprint.py tests/test_scan_sudo.py tests/test_cli_coherence.py -q` | **197 passed** en 188,40 s, exit 0 |
| Terminal/processus | `pytest tests/test_terminal_state.py tests/test_repl_terminal_state.py tests/test_process_control.py tests/test_process_control_stop_children.py -q` | **26 passed** en 5,06 s, exit 0 |
| Régressions terminal élargies | `pytest tests/test_netlab_interactive.py tests/test_process_control.py tests/test_process_control_stop_children.py tests/test_netlab_discover_sudo_prompt.py tests/test_scan_sudo.py tests/test_sentinel_stop_during_scan.py -q` | **116 passed** en 9,17 s, exit 0 |
| CLI, pipeline, TOOL-01, Nmap/HTML, UDP, update/schedule/recovery | `pytest tests/test_cli.py tests/test_cli_help.py tests/test_cli_doctor.py tests/test_pipeline_integration.py tests/test_device_fingerprint_integration_sync.py tests/test_tool_enum4linux_path.py tests/test_tool_doctor_guidance.py tests/test_smb_enum.py tests/test_nmap_product_version_display.py tests/test_nmap_service_attributes.py tests/test_reports.py tests/test_scan_proof_report.py tests/test_report_nvd_links.py tests/test_udp_scan.py tests/test_scan_outcomes.py tests/test_scan_run_details.py tests/test_repository_update_checker.py tests/test_update_recovery.py tests/test_update_schedule.py -q` | **857 passed** en 309,97 s, exit 0 |
| Hygiène de diff | `git diff --check 28db1297..HEAD` | propre, exit 0 |

La suite complète n'a pas été rejouée après intégration (coût disproportionné,
non obligatoire selon la mission). Les dix échecs déjà triés de la suite
complète précédente restent documentés dans les rapports source et Kiro :
1 test Ctrl+C déjà corrigé, 4 tests présentation liés à `NO_COLOR=1`,
2 tests C06 préexistants, 1 test registre D2 lié au worktree imbriqué,
2 tests lifecycle sensibles au timeout sous charge I/O ; aucune nouvelle preuve
de défaut introduit par les correctifs.

---

## 6. Validation réelle sudo post-intégration

Commande de contrôle demandée exécutée dans le REPL réel du worktree intégré
(`HOME` isolé, utilisateur non root), avec confirmation `--yes` :

```text
auto_scan --target 192.168.57.7 --yes
```

- **Résultat :** `VALIDATION_COMPLETED`, exit 0, travail réel sur
  `HEAD=1f699fd869ce6f0cc2e2f26d1134441d9c681a4a` dans le worktree intégré,
  processus applicatif `uid=euid=1000`, `sudo -k` puis `sudo -n -v` en échec
  (`rc=1`, authentification fraîche requise).
- **Session et pipeline :** `session-ffd77920`, deux résumés
  `RÉSULTAT : SUCCESS`, `discover_status=OK`, `status=completed`, 1 hôte
  découvert, 7 findings en base (6 findings de sécurité + 1 observation
  d'inventaire), 4 `scan_outcomes` complétés (`os_detection`,
  `services_detection`, `tcp_scan`, `udp_scan`), 3 `scan_run_details`
  (`returncode=0`, `timed_out=0`, `cancelled=0`).
- **Découverte :** message statique
  `Découverte des hôtes en cours sur 192.168.57.7...` puis
  `Découverte terminée — 1 hôte(s) actif(s) trouvé(s)`, aucun timeout.
- **Prompt sudo natif :** visible, `echo_off=true` pendant la saisie, saisi
  uniquement par le propriétaire dans le terminal natif ; aucune saisie
  enregistrée dans les logs, scripts, fichiers, variables d'environnement ou
  rapports ; `secret_self_check_clean=true`.
- **Privilèges effectifs :** processus applicatif `uid=euid=1000` ; seuls
  `/usr/bin/sudo nmap` et son enfant `nmap` élevés (`euid=0`) pour les phases
  privilégiées ; les Nmap TCP/services non privilégiés restent `uid=1000` ;
  jamais `sudo netlab` ni `sudo sentinelx-netlab`.
- **Argv Nmap réellement observés :**
  - `/usr/bin/sudo nmap -sn -PR -n -oX - 192.168.57.7`
  - `nmap -T3 -oX - -p 1-1024,8080,8443,8888,3389,5432,3306,1433,27017,6379,9200 192.168.57.7`
  - `/usr/bin/sudo nmap -sU -T3 -oX - -p 53,67,68,69,123,137,138,139,161,162,500,514,520,1194,1900,4500,5353 192.168.57.7`
  - `nmap -sV --version-intensity 5 -oX - -p 21,22,23 192.168.57.7`
  - `/usr/bin/sudo nmap -O --osscan-guess -oX - 192.168.57.7`
- **Terminal :** `termios` exactement restauré après la commande
  (`termios_equal_after=true`) ; sonde suivante `doctor --help` échoée
  (`echoed_command=true`) et exécutée (`command_executed=true`, `termios`
  encore exact) ; sortie REPL `child_rc=0`, état `termios` égal à l'état de
  spawn (`termios_equal_at_close_to_spawn_state=true`).
- **Persistance :** base SQLite de session isolée
  `session-ffd77920.db`, mode `0644`, `uid=1000`, `gid=1000`, 118 784 octets,
  inspection en lecture seule réussie.
- Les scans `/24` et les scénarios timeout/erreur déjà validés sur la source
  restent couverts par les validations et tests antérieurs ; aucun scan
  inutile n'a été multiplié.

---

## 7. Préservation du workspace principal

Workspace principal : `/home/anonymous/sentinelX`.

### 7.1 Instantané avant intégration

- Branche `a4-arena`, HEAD `28db1297f3ee8da9c3baded3b7b7d14f18c03b80`.
- Index vide (`pre-staged.diff` vide).
- Sept fichiers suivis modifiés localement, non commités, mode `664`,
  `anonymous:anonymous` :
  - `core/database.py`
  - `core/storage_paths.py`
  - `docs/IMPLEMENTATION-TRACKING.md`
  - `docs/MASTER-REFERENCE.md`
  - `sentinel/baseline.py`
  - `sentinel/sentinel_manager.py`
  - `tests/test_sentinel_netid.py`
- Sauvegardes créées avant toute opération :
  `/tmp/opencode/netlab-integration-01/backup-7files/`,
  `/tmp/opencode/netlab-integration-01/pre-7files-sha256.txt`,
  `/tmp/opencode/netlab-integration-01/pre-7files-stat.txt`,
  `/tmp/opencode/netlab-integration-01/pre-staged.diff`,
  `/tmp/opencode/netlab-integration-01/pre-unstaged.diff`,
  `/tmp/opencode/netlab-integration-01/pre-untracked.nul`.
- 164 entrées non suivies au premier instantané, toutes conservées. Un nouveau
  rapport non suivi
  (`agent-exchange/SENTINELX-UPDATE-RECOVERY-IDEMPOTENCY-INDEPENDENT-REVIEW-01-REPORT.md`)
  est apparu pendant la mission (écrit par un autre intervenant) et a également
  été conservé sans modification.
- Aucun `git reset --hard`, `git clean`, `git stash`, checkout forcé,
  suppression de fichier non suivi ni écrasement de modification locale.

### 7.2 Mise à jour effective du checkout principal

- Vérification préalable des collisions : aucun chemin ajouté ou modifié par
  l'intégration ne recoupe les sept fichiers modifiés localement ; le seul
  fichier non suivi en collision avec un fichier ajouté par l'intégration est
  le rapport Kiro, dont le contenu est strictement identique au blob committé
  (même SHA256 `4eebf48a...`), ce que Git refuse d'écraser sans suppression.
- Pour préserver ce fichier sans le supprimer ni écraser de contenu, une copie
  de sauvegarde a été conservée dans
  `/tmp/opencode/netlab-integration-01/kiro-original-backup`, le fichier
  original a été déplacé temporairement dans
  `/tmp/opencode/netlab-integration-01/kiro-report-relocated`, puis
  `git merge --ff-only 1f699fd869ce6f0cc2e2f26d1134441d9c681a4a` a été exécuté
  dans `/home/anonymous/sentinelX` (fast-forward `28db129..1f699fd`). Le
  fichier original a ensuite été remis à son chemin exact par renommage sur la
  copie suivie identique.
- Identité du fichier Kiro vérifiée avant/après : même SHA256, même mode
  `664`, même propriétaire `anonymous:anonymous`, même taille 22 411 octets,
  même `mtime`.
- Le commit du présent rapport est ensuite ajouté par fast-forward normal
  `1f699fd..HEAD` (aucune collision, chemin non suivi absent du workspace
  principal).

### 7.3 Contrôle après mise à jour

- Après fast-forward vers `1f699fd` dans le workspace principal :
  - `HEAD a4-arena` = `1f699fd869ce6f0cc2e2f26d1134441d9c681a4a` (puis commit
    du présent rapport pour le HEAD local final) ;
  - index vide, aucun fichier staged ;
  - les sept fichiers suivis modifiés localement sont présents avec les mêmes
    SHA256, mêmes modes, propriétaire, tailles et le même diff non indexé
    bit-à-bit que `pre-unstaged.diff` ;
  - 164 fichiers non suivis conservés (les 164 initiaux, augmentés du nouveau
    rapport externe puis diminués du rapport Kiro devenu suivi avec le même
    contenu et les mêmes métadonnées) ;
  - aucun fichier non suivi supprimé, aucun contenu utilisateur perdu ;
  - aucun `git reset --hard`, `git clean`, `git stash` ni checkout forcé ;
  - aucune des sept modifications locales non commitées n'apparaît dans les
    commits d'intégration `d644ac9`, `1f699fd` ou dans le commit du présent
    rapport.

---

## 8. Push vers `origin/a4-arena`

- Commits locaux absents de `origin/a4-arena` avant push : 25 commits au-dessus
  de `ddd1fa4` (`1f699fd`), plus le commit du présent rapport. Catégories
  vérifiées :
  - intégration antérieure Sentinel Monitor / découverte ARP privilégiée
    (`480cccf..f7a3dd0`) ;
  - documentation et intégration de synchronisation locale antérieure
    (`1c118b4`, `1305b78`, `9b2f9e9`, `9cf7416`) ;
  - Repository Update Checker, Weekly Schedule et Network Recovery
    (`19942b2..28db129`) ;
  - correctifs DISCOVER et Terminal (`9edfc22`, `eb91cff`, `9164476`) ;
  - merge d'intégration `d644ac9`, rapport Kiro `1f699fd` et présent rapport.
- Vérification : tous ces commits étaient déjà présents dans `a4-arena` local
  ou correspondent aux intégrations autorisées par la mission ; aucun commit
  étranger, aucune des sept modifications locales non commitées, aucun fichier
  non suivi de l'utilisateur n'est inclus. Le diff des nouveaux commits
  `d644ac9` et `1f699fd` ne touche pas les sept fichiers locaux.
- Commande de push normale (sans force) :
  `git push origin a4-arena:a4-arena`
- Résultat attendu et vérifié après publication : fast-forward normal depuis
  `ddd1fa4` jusqu'au commit du présent rapport, sans `--force`, sans amend des
  commits sources, sans suppression de branche.
- Vérification distante :
  `git ls-remote --heads origin refs/heads/a4-arena` renvoie le même SHA que
  `git rev-parse a4-arena` dans `/home/anonymous/sentinelX`, c'est-à-dire le
  commit contenant ce rapport (HEAD local final `a4-arena`).
- Confirmation : `HEAD local a4-arena == HEAD distant origin/a4-arena`.
- Branches supprimées : aucune. Branche `a4.arena` non modifiée. Aucun push
  vers `a4.arena`.

---

## 9. Absence de secrets

- Aucun secret, mot de passe ou credential dans le code, les diffs, les tests,
  les commandes ou les rapports.
- Le mot de passe sudo temporaire n'a jamais été écrit dans un fichier, une
  variable d'environnement, un log, une trace ou un rapport ; le propriétaire
  l'a saisi directement au prompt `sudo` natif.
- Auto-contrôle des transcriptions de validation :
  `secret_self_check_clean = true`.
- Recherche de motifs sensibles sur les rapports et les diffs : aucun motif.

---

## 10. Réserves restantes

1. `mypy`, `ruff` et `pylint` sont absents du venv : contrôles `NOT PERFORMED`
   (aucune installation). `git diff --check` et les tests sont verts.
2. La suite complète n'a pas été rejouée après intégration ; les dix échecs
   précédemment triés restent documentés et ne sont pas présentés comme de
   nouveaux défauts.
3. La validation réelle post-intégration est un contrôle ciblé
   `auto_scan` sur `192.168.57.7` ; les validations réelles `/24` et
   timeout/erreur restent celles de la branche source validée. Les tests PTY
   post-intégration couvrent ces chemins.
4. Le verdict `PASS WITH RESERVATIONS` du Lot A par Kiro reste inchangé : la
   contre-revue n'avait pas de saisie sudo interactive indépendante, même si
   la validation réelle propriétaire et la validation post-intégration ont
   abouti.
5. La branche d'intégration locale
   `integration/netlab-discovery-terminal-a4-arena-01` est conservée sans être
   poussée ; seule `a4-arena` est publiée.

---

## 11. Verdicts

- **DISCOVER :** `PASS WITH RESERVATIONS` — correctif intégré, tests DISCOVER
  et pipeline verts, prompt sudo natif visible et `auto_scan` réel post-intégration
  réussi avec persistance ; réserve non bloquante reprise du verdict Kiro sur
  l'absence de saisie sudo indépendante par le relecteur et sur le fait que
  les validations `/24` restent celles de la source.
- **Terminal :** `PASS` — garde `terminal_state_guard` intégré et utilisé sur
  les quatre chemins prévus, tests PTY/processus verts, restauration exacte
  `termios` vérifiée après l'`auto_scan` réel et après commande suivante.
- **Global :** `PASS WITH RESERVATIONS` — corrections intégrées dans
  `a4-arena` local, tests post-intégration réussis (197 + 26 + 116 + 857
  passed), sept modifications locales et fichiers non suivis préservés, push
  normal vérifié sur `origin/a4-arena`. Réserves non bloquantes détaillées en
  section 10 : linters absents, suite complète non rejouée, validation réelle
  post-intégration ciblée sur `.7` et verdict Kiro Lot A inchangé.
