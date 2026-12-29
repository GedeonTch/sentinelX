# NETLAB-SCAN-VALIDATION-DEFECTS-FIX-01 — Rapport de correction des défauts D-01 à D-05

**Mission :** reproduire puis corriger les défauts D-01 à D-05 identifiés par `NETLAB-SCAN-FULL-LAB-VALIDATION-01`, ajouter des tests de régression et tenter les validations réelles sur le réseau de laboratoire autorisé `192.168.1.0/24`.
**Branche de livraison :** `netlab-scan/validation-defects-fix-01`
**Base testée :** `982a7fd15a575b06f179f384be3dc117c32b2f97` (`origin/a4-arena`, `docs(sentinel-monitor): add SENTINEL-MONITOR-DISCOVERY-SUDO-DESIGN-01 design report`)
**SHA final (correctifs + tests) :** `4e3a741361b8ee886561cecdf2c5eaaa4fad87a2`
**SHA de livraison :** tip publié de `netlab-scan/validation-defects-fix-01` (correctifs `4e3a741`, rapport initial `c909716`, validations privilégiées `f1cf381`, puis cette correction d'état Git)
**Worktree :** `/tmp/opencode/netlab-scan-defects-fix-01`
**Date :** 2026-12-26
**Nature :** correctifs ciblés + tests de régression + validations automatisées + validations réelles non privilégiées et privilégiées (terminal interactif OpenCode, mot de passe saisi par le propriétaire dans le prompt sudo natif). **Intégration dans `origin/a4-arena` réalisée le 2026-12-26** (mission `NETLAB-SCAN-VALIDATION-DEFECTS-INTEGRATION-AND-CLOSURE-01`, décision propriétaire APPROVED — INTEGRATE AND CLOSE). Aucun merge vers `main`, aucune modification du worktree principal `/home/anonymous/sentinelX`.

> **Verdict final : `NETLAB-SCAN-VALIDATION-DEFECTS-FIX-01 — INTEGRATED — PASS WITH RESERVATIONS`**
>
> Les cinq défauts D-01 à D-05 sont reproduits sur `982a7fd`, corrigés avec des changements minimaux et couverts par 18 tests de régression dédiés. Tous les tests ciblés passent (612 passed au total sur les suites ciblées, dont 18 tests dédiés), et la suite complète donne **4 538 passed, 2 skipped, 2 failed** ; les 2 échecs sont **préexistants** sur la base `982a7fd` (worktree propre dédié, mêmes 2 échecs dans `tests/test_sxag_c06_linux_integration.py`), sans lien avec les correctifs. Les validations réelles non privilégiées sur `192.168.1.144` confirment D-01, D-02, D-03 et D-04. Les validations réelles privilégiées sont désormais **exécutées avec succès** : `-sS` (périmètre ciblé `22,53,80`), `-sU` (port UDP `1900` réellement détecté), `-O` (OS Linux détecté), prompt sudo natif, cache et réauthentification après `sudo -k` vérifiés, résultats persistés et restitués par `findings list`, rapports HTML et SQLite. Le mot de passe n'a jamais été stocké, journalisé ni transmis par un script ; il a été saisi uniquement par le propriétaire dans le prompt natif du terminal intégré. Les réserves restantes portent sur le Ctrl-C réel en cours de passe, le timeout OS réel et la validation multi-plateforme, pas sur les chemins privilégiés demandés.
>
> **Intégration (2026-12-26) :** branche source `netlab-scan/validation-defects-fix-01` (tip `6dc8cb69a3f644631dc7f6cfc35c3aa355b90a06`) intégrée dans `origin/a4-arena` (HEAD cible vérifié `dad635a0f18080a39fa779aa5d995480d491aaec`) par le merge commit non-fast-forward **`39b6df43cc6edbdb9e4cc6ecab6787da6cbc6497`**, sans conflit et sans réécriture de l'historique. Tests post-intégration : 18 tests D-01..D-05 PASS, 594 tests ciblés PASS, 135 tests ciblés privilégiés/auto_scan/services PASS, 37 tests `test_scan_sudo.py` PASS, 24 tests D-04/EMPTY/cancelled PASS.

---

## 1. Environnement et préflight

| Élément | Valeur observée |
|---|---|
| Système | Linux Mint 22.1 (base Ubuntu 24.04), x86_64 |
| Utilisateur | `anonymous` (uid 1000, groupe `sudo`) |
| Python tests | `/home/anonymous/sentinelX/venv/bin/python` — pytest 9.1.1 |
| Python CLI réel | `/usr/bin/python3` |
| Nmap | `7.94SVN` (binaire système, sortie réelle collectée) |
| HOME tests | `HOME` isolé `chmod 700` sous `/tmp/opencode/` |
| Invocation | `umask 022`, `TERM=xterm-256color`, `COLUMNS=120` |
| Preuves | `/tmp/opencode/netlab-defects-repro/` et `/tmp/opencode/netlab-priv-validate/logs/` (hors dépôt) |

### 1.1 État Git

| Référence | SHA |
|---|---|
| Base (`982a7fd`) | `982a7fd15a575b06f179f384be3dc117c32b2f97` |
| `main` / `origin/main` | `8366722f742fcab0c76881b3b74629025b84eb44` (inchangée) |
| `a4-arena` / `origin/a4-arena` | observée `982a7fd15a575b06f179f384be3dc117c32b2f97` au démarrage ; avancée **externement** à plusieurs reprises pendant la campagne (`2e19de4d9057bee0d31004da285f4df672a441d5`, puis `dad635a0f18080a39fa779aa5d995480d491aaec` au dernier contrôle) ; le SHA exact de cette branche doit être relu via `git ls-remote` ; aucune écriture, aucun merge de cette mission |
| Branche `netlab-scan/validation-defects-fix-01` | correctifs `4e3a741361b8ee886561cecdf2c5eaaa4fad87a2`, rapport initial `c9097165fb2c003d820234db3d880193309a953f`, validations privilégiées `f1cf381437e6d61a8cfbba4c7b3662136c799d7c`, puis correction d'état Git au tip de branche |

Aucun merge n'a été effectué. L'avancement externe de `origin/a4-arena` après le branchement ne change pas la base testée (`982a7fd`) et n'a fait l'objet d'aucune écriture de cette mission. `.sxag/` et les handoffs SXAG ne sont pas suivis par Git et ne sont pas inclus dans la livraison.

### 1.2 État sudo / TTY

- Le shell de l'agent n'a pas de TTY (`if [ -t 0 ]` → `STDIN_NOT_TTY`) et `sudo -n true` y échoue (code 1). C'est pourquoi la première campagne avait déclaré les validations privilégiées `NOT VERIFIED`.
- Pour cette extension, le propriétaire a ouvert un **terminal intégré OpenCode réel** et autorisé la saisie du mot de passe dans le prompt sudo natif. Les commandes NetLab ont été lancées dans ce terminal ; le mot de passe n'a été saisi que par le propriétaire, dans le prompt `sudo`.
- Le mot de passe n'a jamais été lu, stocké, écrit dans un fichier, une variable d'environnement, un argument de commande, un script ou un journal. Aucun `sudo -S`/`-E`, aucun `sudo netlab`, aucun `shell=True`, aucune modification de `sudoers`/`NOPASSWD` n'a été utilisé.
- Vérifications réellement observées : `sudo -n true` → 1 avant le premier prompt, prompt natif puis `sudo -n true` → 0 après authentification (cache actif), `sudo -k` puis `sudo -n true` → 1, nouveau prompt natif et réauthentification réussie, puis `sudo -n true` → 0.

### 1.3 Réseau autorisé

Seul le laboratoire `192.168.1.0/24` a été ciblé. L'interface active observée est `wlo1` en `192.168.1.144/24`. Les scans réels ont contacté `192.168.1.144` et la passerelle `192.168.1.1` (cible ciblée pour `-sS`), ainsi que `192.168.1.0/24` en découverte. Les tests unitaires utilisent des subprocessus nmap simulés et des adresses de documentation `192.0.2.0/24`, sans trafic réseau.

---

## 2. Reproductions avant correction (HEAD `982a7fd`)

| Défaut | Reproduction | Preuve |
|---|---|---|
| D-01 | Script déterministe `/tmp/opencode/netlab-defects-repro/repro_d1_d3.py` : pipeline `--services` sur deux hôtes simulés, hôte `.10` avec port 80, hôte `.20` sans port. `run_details` ne contient aucune ligne `services_detection` ; seules `tcp_scan`/`udp_scan` y figurent. | `repro_d1_d3_before.txt` |
| D-02 | Même script : `activities` contient `.10 services_detection completed` mais aucun outcome `services_detection` pour `.20` sans port ouvert. | `repro_d1_d3_before.txt` (`services_outcomes_for_20: []`) |
| D-03 | Même script, `auto_scan` interactif avec refus `-sV` et `-O` : le résumé affiche `CANCELLED` mais les outcomes ne contiennent que `tcp_scan` et `udp_scan`. | `repro_d1_d3_before.txt` (`D3 services_or_os_outcomes: []`) |
| D-04 | `HOME=/tmp/... /usr/bin/python3 cli.py report generate --session lab-does-not-exist --format html --output out.html` : code 1, message « Session not found or DB error. » et création de `~/.netlab/sessions/lab-does-not-exist.db` vide. | reproduction avant : `.db` vide présent |
| D-05 | `pytest tests/test_cli_help.py -q` : `2 failed, 64 passed` sur les exemples documentés `auto_scan`. | sortie pytest avant correction |

Note : la base testée est bien `982a7fd` (et non l'ancien SHA `dd9e0b5` du rapport de validation initial).

---

## 3. Corrections par défaut

### D-01 — CA-14 : preuve `scan_run_details` pour la passe `services_detection`

**Diagnostic.** `run_service_detection_pass()` construisait des findings à partir de `_parse_tcp_xml_with_states()` mais ne retournait aucun `ScanPhaseResult` ; `_run_pipeline()` et `auto_scan()` n'appelaient donc jamais `record_run_detail(..., "services_detection", ...)`.

**Correction (`detect/tcp_scan.py`, `cli.py`).**
- Extraction d'un résultat de sous-processus structuré `_ServiceRunOutcome` (stdout, returncode, timed_out, launch_error) via `_run_nmap_svc_result()` ; `_run_nmap_svc()` conserve son contrat `Optional[str]` pour les appelants existants.
- `run_service_detection_pass()` construit un `ScanPhaseResult` **non certifié** : `phase="services_detection"`, `protocol=TCP`, `completeness=Completeness.UNKNOWN`, `defects=()`, `port_states={}`, `scope_signature=normalize_ports(ports_str)`, `invoked_argv=redact_argv(cmd)`, `run_ref` hexadécimal 16 caractères, avec `process_rc`, `timed_out`, `launch_error` issus du sous-processus. Aucun appel à `certify_tcp_run()` : la passe reste un enrichissement, pas une preuve de couverture.
- Le `ScanPhaseResult` est porté par le `TcpScanFindings` retourné (`phase_result`, `run_ref`, `argv`), la valeur restant compatible liste.
- `_run_pipeline()` et `auto_scan()` compactent la persistance dans un helper commun `_persist_scan_run_detail()` ; les mocks retournant une liste simple sont tolérés (`getattr(..., "phase_result", None)` → aucune ligne).
- L'en-tête d'exécution réel affiche la preuve non certifiée (`non certifiée (unknown)`).

**Tests.** `tests/test_netlab_scan_validation_defects.py::TestD1ServicesRunDetail` : `test_run_service_detection_pass_carries_uncertified_phase_result`, `test_nonzero_exit_with_xml_keeps_process_rc`, `test_pipeline_persists_services_detection_run_detail`, `test_auto_scan_persists_services_detection_run_detail`.

**Validation réelle (non privilégiée).** Session `real-services-144-after` : `scan_run_details` contient `('192.168.1.144', 'services_detection', 'tcp', 'unknown', 'nmap -sV --version-intensity 5 -oX - -p 8080 192.168.1.144')` avec `scope_signature='8080'`. Session `real-auto-yes-after` : ligne identique présente.

### D-02 — CL-08 : outcome `services_detection = EMPTY` pour un hôte sans port ouvert

**Diagnostic.** `Step 4b` et `auto_scan` ne calculaient `svc_targets` qu'à partir des hôtes avec ports ouverts, et n'enregistraient un outcome que pour `svc_targets` ; l'outcome `EMPTY` n'était ni écrit en base ni même une valeur acceptée par `SCAN_OUTCOMES`.

**Correction (`core/database.py`, `cli.py`).**
- Ajout de `SCAN_OUTCOME_EMPTY = "EMPTY"` et ajout à `SCAN_OUTCOMES`. Le stockage continue d'enregistrer `open_ports=0` pour les outcomes non `completed`. Les valeurs invalides (`ok`, `COMPLETED`, `""`, `partial`, `empty` minuscule) restent rejetées.
- Dans `_run_pipeline()` et `auto_scan()`, pour chaque `ip` de `active_ips` sans port TCP ouvert (`not open_ports_by_ip.get(ip)`), enregistrement de `services_detection = EMPTY`, y compris pour un scan mono-hôte, et avant tout prompt/refus afin que le refus d'une passe n'efface pas l'état `EMPTY` des hôtes sans rien à analyser.

**Tests.** `TestD2EmptyOutcome` : `test_empty_outcome_is_stored_with_zero_ports`, `test_lowercase_empty_is_still_rejected`, `test_pipeline_records_empty_for_host_without_open_ports`, `test_pipeline_records_empty_for_single_host_without_open_ports`, `test_auto_scan_records_empty_for_host_without_open_ports`, `test_auto_scan_records_empty_when_no_open_ports`.

**Validation réelle (non privilégiée).** Session `real-empty-after` (cible `192.168.1.144`, 0 port ouvert) : outcome `('192.168.1.144', 'services_detection', 'EMPTY', 0)` présent. Session `real-auto-refuse-after` (hôte sans port ouvert, passes déclinées) : `services_detection=EMPTY` conservé.

### D-03 — `auto_scan` interactif : outcomes `cancelled` non persistés

**Diagnostic.** Les branches de refus/interruption des prompts `-sV` et `-O` ajoutaient seulement une étape au résumé `result` sans appeler `_record_deep(...)`. Le refus de la passe `services_detection` dans `_run_pipeline()` n'enregistrait pas non plus d'outcome `cancelled`.

**Correction (`cli.py`).**
- `auto_scan()` calcule `open_ports_by_ip`/`svc_targets` avant le prompt `-sV` (nécessaire pour enregistrer `EMPTY` et les cibles réelles).
- Refus `-sV` : outcome `services_detection=cancelled` pour chaque `ip in svc_targets`. Interruption au prompt `-sV` : idem pour `svc_targets`, les hôtes sans port restant `EMPTY`.
- Refus `-O` et interruption au prompt `-O` : outcome `os_detection=cancelled` pour chaque `ip in active_ips`.
- Les interruptions en cours de passe (`-sV`/`-O`) conservaient déjà leur enregistrement `cancelled` ; les tests dédiés le vérifient.
- `_run_pipeline()` : refus `services_detection` → `cancelled` pour chaque `ip in svc_targets` (l'interruption au prompt était déjà couverte).

**Tests.** `TestD3CancelledOutcomes` : `test_auto_scan_declined_deep_passes_record_cancelled`, `test_auto_scan_interrupted_at_sv_prompt_records_cancelled_and_empty`, `test_auto_scan_interrupted_at_os_prompt_records_cancelled`, `test_auto_scan_interrupted_during_sv_pass_records_cancelled`, `test_auto_scan_interrupted_during_os_pass_records_cancelled`, `test_pipeline_declined_services_records_cancelled_and_empty`.

**Validation réelle (non privilégiée).** Session `real-auto-refuse-after` : réponses `y` (découverte), `y` (TCP), `n` (UDP), `n` (services), `n` (OS) — outcomes persistés : `services_detection=cancelled` et `os_detection=cancelled` (en plus de `tcp_scan=completed` et `udp_scan=cancelled`). Le scénario script déterministe confirme également `EMPTY` pour l'hôte sans port et `cancelled` pour l'hôte avec port.

### D-04 — `report generate` créerait une base vide sur session inexistante

**Diagnostic.** `reports/generator.py::generate_report()` appelait `get_findings()`/`get_session()` avant toute vérification d'existence ; `get_connection()` passait par `ensure_session_storage()` qui créait le fichier SQLite vide.

**Correction (`core/database.py`, `reports/generator.py`).**
- Ajout de `session_exists(session_id) -> bool` : simple `get_db_path(session_id).is_file()`, sans création de répertoire, sans ouverture SQLite ; la validation de `session_id` reste celle de `get_db_path`.
- `generate_report()` vérifie `session_exists()` avant tout appel de lecture DB et retourne `False` avec `Session '<id>' not found.` (ou `Session '<id>' not found or DB error.` si la vérification elle-même échoue), sans créer de `.db`.

**Tests.** `TestD4ReportNoEmptyDb` : `test_generate_report_missing_session_does_not_create_db`, `test_session_exists_is_pure` ; test existant `tests/test_reports.py::test_unknown_session_returns_false` toujours vert.

**Validation réelle.** `cli.py report generate --session lab-does-not-exist --format html` → code 1, `Session 'lab-does-not-exist' not found.`, aucun `.db` créé (`NO_EMPTY_DB`), aucune sortie HTML (`NO_OUTPUT`). `report generate --session real-empty-after --format html` → code 0, rapport HTML généré (42 290 octets).

### D-05 — `tests/test_cli_help.py` : exemple documenté `auto_scan` non couvert

**Diagnostic.** `test_documented_examples_parse_and_dispatch` ne comportait pas de branche pour `auto_scan` ; l'exemple documenté tombait dans l'assertion finale `business_args[0] == "stop"`.

**Correction (`tests/test_cli_help.py`).** Ajout d'une branche `auto_scan` vérifiant : un seul appel à `_run_pipeline`, arguments `(target, "normal", None, False)` et kwargs `enable_service_detection=False`, `enable_os_detection=False`. La branche `stop` reste inchangée.

**Validation.** `pytest tests/test_cli_help.py -q` → `66 passed` (avant : `2 failed, 64 passed`).

---

## 4. Fichiers modifiés

| Fichier | Nature |
|---|---|
| `detect/tcp_scan.py` | D-01 : `_ServiceRunOutcome`, `_run_nmap_svc_result`, `ScanPhaseResult` non certifié, retour `TcpScanFindings` |
| `cli.py` | D-01/D-02/D-03 : helper `_persist_scan_run_detail`, persistance preuve `services_detection`, outcomes `EMPTY`/`cancelled` dans `_run_pipeline` et `auto_scan` |
| `core/database.py` | D-02 : `SCAN_OUTCOME_EMPTY="EMPTY"` dans `SCAN_OUTCOMES` ; D-04 : `session_exists()` pure |
| `reports/generator.py` | D-04 : pré-vérification d'existence avant toute lecture DB |
| `tests/test_cli_help.py` | D-05 : branche `auto_scan` |
| `tests/test_netlab_scan_validation_defects.py` | Nouveau : 18 tests de régression D-01 à D-04 |
| `agent-exchange/netlab-scan/NETLAB-SCAN-VALIDATION-DEFECTS-FIX-01-REPORT.md` | Ce rapport |

Aucun changement dans Monitor, SXAG applicatif, credentials T22, délais des scans OS, ni `core/nmap_privileges.py`.

---

## 5. Tests et commandes

Toutes les exécutions de tests ont utilisé `/home/anonymous/sentinelX/venv/bin/python -m pytest`, un `HOME` isolé `chmod 700`, `umask 022`, `TERM=xterm-256color`, `COLUMNS=120`, depuis `/tmp/opencode/netlab-scan-defects-fix-01`.

| Commande / suite | Résultat |
|---|---|
| `pytest tests/test_netlab_scan_validation_defects.py -q` (avant correctifs) | **15 failed, 3 passed** (tests rouges attendus) |
| `pytest tests/test_netlab_scan_validation_defects.py -q` (après correctifs) | **18 passed** |
| `pytest tests/test_cli_help.py tests/test_reports.py tests/test_scan_run_details.py tests/test_tcp_scan.py -q` | **361 passed** |
| `pytest tests/test_cli.py -q` | **195 passed** |
| `pytest tests/test_scan_outcomes.py -q` | **38 passed** |
| `pytest tests/test_cli_help.py -q` (contrôle D-05) | **66 passed** |
| Suite complète `pytest -q` | **4 538 passed, 2 skipped, 2 failed** (2 130,09 s) |
| Suite complète sur base propre `982a7fd` (worktree dédié, `test_sxag_c06_linux_integration.py` seul) | **2 failed, 11 passed** — mêmes 2 échecs, donc préexistants |

### 5.1 Échecs préexistants de la suite complète

Les 2 échecs sont dans `tests/test_sxag_c06_linux_integration.py` :

- `test_case_classification_on_real_data` — `assert all(row["verdict"] == "PASS" for row in by_case["B"])` ;
- `test_verify_run_end_to_end_on_real_bundle` — `assert all(row["verdict"] == "PASS" for row in proof_doc["event_classifications"])`.

Reproduits à l'identique sur un worktree détaché propre au commit de base `982a7fd` (`2 failed, 11 passed`), sans aucun fichier modifié par cette mission : ils sont **préexistants** et hors périmètre (SXAG/C06). Aucune régression attribuable aux correctifs.

### 5.2 Hygiène du diff

- `git diff --check` → OK (aucune erreur d'espace).
- Recherche de secrets/motifs interdits dans les fichiers modifiés (`password`, `passwd`, `secret`, `token`, `api_key`, `sudo -S`, `NOPASSWD`, `shell=True`) → aucun motif introduit.
- Aucun mot de passe n'apparaît dans le diff, les tests, le rapport, les logs ou l'historique.

---

## 6. Validations réelles sur `192.168.1.0/24`

### 6.1 Exécutées réellement (non privilégiées)

| Scénario | Session | Code | Résultat |
|---|---|---:|---|
| `scan --target 192.168.1.144 --services --yes` avec fixture HTTP locale sur `192.168.1.144:8080` | `real-services-144-after` | 0 | TCP 1 port ouvert (8080), services enrichis, **ligne `scan_run_details` `services_detection` `unknown`** ; preuve affichée « non certifiée (unknown) » ; HTML généré |
| `scan --target 192.168.1.144 --services --yes` sans port ouvert | `real-empty-after` | 0 | TCP complet 0 port, `services_detection [EMPTY]`, **outcome `services_detection=EMPTY`** en base ; rapport HTML OK |
| `auto_scan --target 192.168.1.144 --yes` avec fixture HTTP | `real-auto-yes-after` | 0 | passes standard + services + OS ; **run_detail `services_detection` présent** ; OS échoue proprement sans sudo (`os_detection=failed`) |
| `auto_scan --target 192.168.1.144` interactif (découverte `y`, TCP `y`, UDP `n`, services `n`, OS `n`) | `real-auto-refuse-after` | 130 | refus des passes profondes ; **outcomes `services_detection=cancelled` et `os_detection=cancelled` persistés** |
| `report generate --session lab-does-not-exist --format html` | — | 1 | `Session 'lab-does-not-exist' not found.` ; **aucun `.db` créé, aucune sortie HTML** |
| `report generate --session real-empty-after --format html` | `real-empty-after` | 0 | HTML 42 290 octets |
| Intégrité SQLite (`PRAGMA integrity_check`, `PRAGMA foreign_key_check`) sur les 5 bases créées | — | — | `integrity=ok`, `fk=[]` pour les 5 bases |

### 6.2 Exécutées réellement (privilégiées, terminal interactif + sudo natif)

Deux passes ont été exécutées dans le terminal intégré OpenCode, avec saisie du mot de passe par le propriétaire dans le prompt `sudo` natif :

- campagne initiale : `2026-12-26T18:12:29+02:00` → `18:16:16+02:00` ;
- revalidation ciblée `-sS` après interférence externe : `2026-12-26T18:30:23+02:00` → `18:31:41+02:00`.

| Scénario | Session | Preuve réelle | Résultat |
|---|---|---|---|
| `-sS` ciblé, profil `stealth`, ports `22,53,80`, cible `192.168.1.1` | `priv-ss-03` | `scan_run_details` : `argv_redacted = "/usr/bin/sudo nmap -sS -T2 -oX - -p 22,53,80 192.168.1.1"`, `completeness=complete`, `returncode=0`, `scope_signature=22,53,80` ; outcome `tcp_scan=completed` (`open_ports=3`) ; findings `22/ssh`, `53/domain`, `80/http` ; rapport HTML généré ; `integrity=ok`, `foreign_key_check=[]` | **PASS** : SYN scan privilégié réellement exécuté et persisté |
| `-sU`, profil `normal`, cible `192.168.1.144`, fixture UDP locale sur `1900` | `priv-su-01` | `scan_run_details` : `argv_redacted = "/usr/bin/sudo nmap -sU -T3 -oX - -p 53,...,1900,...,5353 192.168.1.144"`, `completeness=incomplete`, `returncode=0` ; outcome `udp_scan=completed` (`open_ports=1`) ; finding UDP `1900/upnp` ; rapport HTML généré ; `integrity=ok` | **PASS** : UDP scan privilégié réel, port ouvert confirmé, preuve non certifiée par conception (gate SCAN-01) |
| `-O`, profil `normal`, cible `192.168.1.144`, discovery + passe `--os` | `priv-os-01` | découverte `nmap -O` réussie puis `os_detection [OK] 1/1 OS detected` ; outcome `os_detection=completed` ; observation inventaire `Linux 5.0 - 5.7` ; rapport HTML généré ; `integrity=ok` | **PASS** : détection OS privilégiée réelle, résultat stocké et restitué |
| Prompt / cache / réauthentification | — | `sudo -n true` → `1` avant le premier prompt ; prompt natif à `18:12:36` (passe de découverte `nmap -O`) ; `sudo -n true` → `0` après authentification ; `sudo -k` puis `sudo -n true` → `1` ; nouveau prompt natif à `18:15:41` ; `sudo -n true` → `0` après réauthentification | **PASS** : prompt natif, cache et réauthentification observés |
| Restitution CLI/SQLite | `priv-ss-03`, `priv-su-01`, `priv-os-01` | `findings list` affiche les findings et observations ; `report generate --format html` code 0 (`priv-ss-03.html`, `priv-su-01.html`, `priv-os-01.html`) ; `PRAGMA integrity_check=ok`, `foreign_key_check=[]` | **PASS** : résultats correctement enregistrés et restitués |

Notes factuelles :

- La ligne `scan_run_details` `os_detection` n'existe pas dans le schéma/design actuel (seules les phases TCP/UDP/services y sont tracées) ; la détection OS est bien persistée comme `scan_outcomes.os_detection=completed` et comme observation `device_fingerprint`. Aucun défaut D-01/D-05 n'est rouvert pour ce point.
- La passe UDP reste `completeness=incomplete` : c'est le comportement attendu tant que la gate de couverture SCAN-01 n'est pas définie ; le scan a néanmoins réellement détecté `1900/upnp`.
- `-sS` a été validé sur un périmètre de ports réduit (`22,53,80`) via le vrai `_run_pipeline` et le vrai `detect.tcp_scan.tcp_scan`, afin d'éviter le balayage complet `-T2` de 11 000 ports qui avait dépassé plusieurs minutes sur ce laboratoire. Aucun code de production n'a été modifié pour ce test.
- Le premier prompt de chaque passe a été déclenché par la passe de découverte `nmap -O` ; les commandes `-sS` et `-sU` suivantes ont utilisé le cache sudo. La réauthentification a été testée en révoquant ce cache par `sudo -k` avant une nouvelle passe `-O`, ce qui a bien redéclenché le prompt natif.

### 6.3 Interférence externe observée sur le premier essai `-sS`

Le premier essai `-sS` (`priv-ss-01`, profil `stealth`, cible `192.168.1.144`) a échoué avec `exit -9` (SIGKILL). Le journal système montre qu'un processus externe à cette mission a exécuté, depuis un autre répertoire de travail (`PWD=/home/anonymous/sentinelX`), des commandes `sudo /usr/bin/kill -9` ciblant les processus Nmap aux alentours de `18:15:21` et `18:15:29` ; le script de validation de cette mission n'appelle jamais `kill`. Cette interférence explique les `exit -9` du premier essai et n'est **pas un défaut NetLab**. La revalidation ciblée `priv-ss-03` a ensuite réussi sans aucun kill.

### 6.4 `NOT VERIFIED`

Conformément à la mission, tout ce qui n'a pas pu être exécuté réellement est déclaré **`NOT VERIFIED`** :

1. Ctrl-C réel pendant une passe réseau en cours : couvert par tests déterministes uniquement ; **réel `NOT VERIFIED`**.
2. Timeout OS réel de 60 s sur réseau : couvert par tests déterministes ; **réel `NOT VERIFIED`**.
3. Validation multi-plateforme (Windows/macOS) : hors campagne Linux ; **`NOT VERIFIED`**.
4. Expiration naturelle du cache sudo (délai système complet) : non attendue ; la réauthentification a été vérifiée par révocation explicite `sudo -k`, pas par attente de l'expiration naturelle.

---

## 7. Réserves

- **R-01 — Ctrl-C réel en cours de passe** : les interruptions de prompts et l'annulation par refus sont couvertes en réel et en tests déterministes, mais un Ctrl-C réel pendant une passe Nmap en cours n'a pas été exercé ; il reste `NOT VERIFIED`. Cette réserve ne concerne pas les chemins privilégiés `-sS`/`-sU`/`-O` demandés dans l'extension.
- **R-02 — deux échecs préexistants** de `tests/test_sxag_c06_linux_integration.py` sur la base `982a7fd`, hors périmètre de cette mission (SXAG/C06) et non introduits par les correctifs. Ces deux tests n'ont pas été modifiés.
- **R-03 — timeout de scan `/24`** : l'exécution réelle `scan --services` sur `192.168.1.0/24` a dépassé 300 s et a été interrompue ; les validations retenues sont ciblées (mono-hôte et ports réduits). La découverte multi-hôtes `/24` reste couverte par le rapport de validation initial et les tests déterministes.
- **R-04 — avertissements** : la suite complète conserve 2 `DeprecationWarning` préexistants (`detect/tcp_scan.py`, test de vérité d'un `Element` dans `test_c3_port_states.py`), sans échec fonctionnel.
- **R-05 — timeout OS réel et expiration naturelle du cache sudo** : non attendus ; la réauthentification a été vérifiée par `sudo -k`, ce qui teste le même chemin de prompt mais pas l'expiration temporelle système.

---

## 8. Verdict factuel

**`PASS WITH RESERVATIONS`.**

- D-01 à D-05 : reproduits sur `982a7fd`, corrigés, couverts par 18 tests de régression dédiés tous verts.
- Tests ciblés : 18 + 361 + 195 + 38 = 612 passed, 0 failed.
- Suite complète : 4 538 passed, 2 skipped, 2 failed — 2 échecs **préexistants** confirmés sur la base `982a7fd`, non modifiés.
- Validations réelles non privilégiées : D-01, D-02, D-03 et D-04 confirmés sur `192.168.1.144` ; intégrité SQLite OK.
- Validations réelles privilégiées : **`-sS` PASS** (`priv-ss-03`, scope `22,53,80`), **`-sU` PASS** (`priv-su-01`, UDP `1900/upnp` détecté), **`-O` PASS** (`priv-os-01`, Linux `5.0 - 5.7`), prompt sudo natif/cache/réauthentification vérifiés, persistance `scan_run_details`/`scan_outcomes` et restitution CLI/HTML/SQLite OK.
- Un premier essai `-sS` a été tué par un `sudo kill -9` externe (journal système, autre répertoire de travail) ; la revalidation ciblée a réussi et aucun correctif NetLab supplémentaire n'a été nécessaire.
- Réserves restantes : Ctrl-C réel en cours de passe, timeout OS réel, expiration naturelle du cache sudo, validation multi-plateforme ; échecs SXAG/C06 préexistants hors périmètre.
- Branche publiée : `netlab-scan/validation-defects-fix-01` (correctifs `4e3a741`, rapport initial `c909716`, validations privilégiées `f1cf381`, corrections d'état Git au tip de branche) ; aucun merge vers `a4-arena` ou `main`. `origin/a4-arena` a avancé **externement** à plusieurs reprises pendant la campagne (dernier contrôle : `dad635a0`), sans action de cette mission ; la base testée reste `982a7fd`.

---

## 9. Intégration dans `origin/a4-arena` et clôture — 2026-12-26

Mission : `NETLAB-SCAN-VALIDATION-DEFECTS-INTEGRATION-AND-CLOSURE-01` — décision propriétaire **APPROVED — INTEGRATE AND CLOSE**.

### 9.1 Références Git

| Élément | SHA / référence |
|---|---|
| `origin/a4-arena` vérifié avant intégration (`git ls-remote`) | `dad635a0f18080a39fa779aa5d995480d491aaec` |
| Branche source | `netlab-scan/validation-defects-fix-01` (`6dc8cb69a3f644631dc7f6cfc35c3aa355b90a06`) |
| Commit des correctifs D-01 à D-05 | `4e3a741361b8ee886561cecdf2c5eaaa4fad87a2` |
| Base initiale des correctifs | `982a7fd15a575b06f179f384be3dc117c32b2f97` |
| Worktree d'intégration distinct | `.worktrees/netlab-scan-integration-closure-01` |
| **Merge commit non-fast-forward** | **`39b6df43cc6edbdb9e4cc6ecab6787da6cbc6497`** |
| Parents du merge | `dad635a0f18080a39fa779aa5d995480d491aaec` (`origin/a4-arena`), `6dc8cb69a3f644631dc7f6cfc35c3aa355b90a06` (source) |
| `main` / `origin/main` | `8366722f742fcab0c76881b3b74629025b84eb44` — **inchangée** |

### 9.2 Comparaison et examen des commits `a4-arena` depuis `982a7fd`

Commits intégrés à `origin/a4-arena` entre `982a7fd` et `dad635a0` : T22 credentials V1 (`54f475f`, merge `b46811d`, clôture `dad635a`), réconciliation documentaire NetLab (`bf968ec`..`2e19de4`), plus les corrections devenues entre-temps communes. Aucun de ces commits ne modifie les six fichiers des correctifs D-01 à D-05 (`cli.py`, `core/database.py`, `detect/tcp_scan.py`, `reports/generator.py`, `tests/test_cli_help.py`, `tests/test_netlab_scan_validation_defects.py`).

**Résultat :** aucun conflit ; le merge automatique produit un arbre dont les six fichiers sont **identiques octet pour octet** à ceux du commit `4e3a741`. Aucun changement hors périmètre.

Fichiers intégrés par le merge (7) :

| Fichier | Nature |
|---|---|
| `cli.py` | D-01/D-02/D-03 — résultats de passes profondes, outcomes EMPTY/cancelled |
| `core/database.py` | D-02/D-04 — session/existence et persistance des outcomes |
| `detect/tcp_scan.py` | D-01 — résultat de phase `services_detection` non certifié |
| `reports/generator.py` | D-04 — contrôle d'existence de session avant ouverture SQLite |
| `tests/test_cli_help.py` | D-05 — exemple `auto_scan` |
| `tests/test_netlab_scan_validation_defects.py` | 18 tests de régression D-01..D-05 |
| `agent-exchange/netlab-scan/NETLAB-SCAN-VALIDATION-DEFECTS-FIX-01-REPORT.md` | Rapport de mission |

### 9.3 Tests exécutés après intégration

Environnement : HOME temporaire isolé `chmod 700`, `umask 022`, `TERM=xterm-256color`, `COLUMNS=120`, Python du venv principal, HEAD `39b6df43cc6edbdb9e4cc6ecab6787da6cbc6497`.

| Suite | Commande / périmètre | Résultat |
|---|---|---|
| 18 tests de régression D-01..D-05 | `pytest tests/test_netlab_scan_validation_defects.py -q` | **18 passed** |
| Suites ciblées CLI/reports/scan run details/TCP/outcomes | `pytest tests/test_cli_help.py tests/test_reports.py tests/test_scan_run_details.py tests/test_tcp_scan.py tests/test_scan_outcomes.py tests/test_cli.py -q` | **594 passed** |
| Ciblés `auto_scan`, `services_detection=EMPTY`, `cancelled`, DB vide | `pytest tests/test_netlab_scan_validation_defects.py -k "D2 or D3 or D4 or EMPTY or cancelled or empty or session or auto_scan"` | **15 passed** |
| Ciblés D-04 + rapports | `pytest tests/test_reports.py tests/test_netlab_scan_validation_defects.py -k "missing_session or does_not_create_db or session_exists or EMPTY or cancelled or auto_scan or unknown_session"` | **24 passed** |
| Chemins privilégiés `-sS`/`-sU`/`-O` + `auto_scan`/services | `pytest tests/test_scan_sudo.py tests/test_cli.py -k "sS or sU or os_detection or stealth or udp or os_ or sudo or auto_scan or services"` | **135 passed** |
| Suite `test_scan_sudo.py` complète | `pytest tests/test_scan_sudo.py -q` | **37 passed** |

**Non-régression fonctionnelle confirmée** : chemins `-sS` (profil stealth + sudo), `-sU` (UDP + sudo) et `-O` (détection OS + sudo) couverts et verts ; couverture réelle déjà acceptée au §6.2 non rejouée. Les deux échecs préexistants SXAG/C06 (`tests/test_sxag_c06_linux_integration.py`) restent hors périmètre et documentés (R-02) ; ils n'ont pas été relancés dans cette clôture.

### 9.4 Documentation et clôture

- `docs/MASTER-REFERENCE.md` : note d'intégration en tête, intégration ajoutée à l'état courant, ligne au tableau §6.1.
- `docs/IMPLEMENTATION-TRACKING.md` : note d'intégration en tête, intégration ajoutée aux intégrations récentes, bloc dédié avec preuves.
- Aucune modification de `main` ; aucun force-push ; aucun merge vers `main` ; aucun changement des correctifs approuvés.

**Verdict final : `NETLAB-SCAN-VALIDATION-DEFECTS-FIX-01 — INTEGRATED — PASS WITH RESERVATIONS`.**

Réserves conservées, inchangées : Ctrl-C réel pendant Nmap, timeout OS réel, expiration naturelle du cache sudo, validation multi-plateforme, deux échecs SXAG/C06 préexistants.
