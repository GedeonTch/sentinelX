# NETLAB-SCAN-VALIDATION-DEFECTS-FIX-01 — Rapport de correction des défauts D-01 à D-05

**Mission :** reproduire puis corriger les défauts D-01 à D-05 identifiés par `NETLAB-SCAN-FULL-LAB-VALIDATION-01`, ajouter des tests de régression et tenter les validations réelles sur le réseau de laboratoire autorisé `192.168.1.0/24`.
**Branche de livraison :** `netlab-scan/validation-defects-fix-01`
**Base testée :** `982a7fd15a575b06f179f384be3dc117c32b2f97` (`origin/a4-arena`, `docs(sentinel-monitor): add SENTINEL-MONITOR-DISCOVERY-SUDO-DESIGN-01 design report`)
**SHA final (correctifs + tests) :** `4e3a741361b8ee886561cecdf2c5eaaa4fad87a2`
**Worktree :** `/tmp/opencode/netlab-scan-defects-fix-01`
**Date :** 2026-12-26
**Nature :** correctifs ciblés + tests de régression + validations automatisées et réelles non privilégiées. Aucun merge vers `a4-arena` ou `main`, aucune modification du worktree principal `/home/anonymous/sentinelX`.

> **Verdict final : `PASS WITH RESERVATIONS`**
>
> Les cinq défauts D-01 à D-05 sont reproduits sur `982a7fd`, corrigés avec des changements minimaux et couverts par 18 tests de régression dédiés. Tous les tests ciblés passent (594 passed au total sur les suites ciblées, plus 18 tests dédiés), et la suite complète donne **4 538 passed, 2 skipped, 2 failed** ; les 2 échecs sont **préexistants** sur la base `982a7fd` (worktree propre dédié, mêmes 2 échecs dans `tests/test_sxag_c06_linux_integration.py`), sans lien avec les correctifs. Les validations réelles non privilégiées sur `192.168.1.144` confirment D-01, D-02, D-03 et D-04. Les validations réelles privilégiées (`-sS`, `-sU`, `-O`) restent **`NOT VERIFIED`** : le shell de l'agent n'a pas de TTY et `sudo -n true` échoue (authentification interactive requise) ; aucun mot de passe n'a été stocké, transmis ni utilisé hors mécanisme interactif.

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
| Preuves | `/tmp/opencode/netlab-defects-repro/` (hors dépôt) |

### 1.1 État Git

| Référence | SHA |
|---|---|
| Base (`982a7fd`) | `982a7fd15a575b06f179f384be3dc117c32b2f97` |
| `main` / `origin/main` | `8366722f742fcab0c76881b3b74629025b84eb44` (inchangée) |
| `a4-arena` / `origin/a4-arena` | `982a7fd15a575b06f179f384be3dc117c32b2f97` (inchangée) |
| Branche `netlab-scan/validation-defects-fix-01` | `4e3a741361b8ee886561cecdf2c5eaaa4fad87a2` + commit du présent rapport |

Aucun merge n'a été effectué. `.sxag/` et les handoffs SXAG ne sont pas suivis par Git et ne sont pas inclus dans la livraison.

### 1.2 État sudo / TTY

- `if [ -t 0 ]` → `STDIN_NOT_TTY` dans le shell de l'agent.
- `sudo -n true` → code 1 (`il est nécessaire de saisir un mot de passe`).
- Un pseudo-TTY est techniquement disponible via `script -qec`, mais aucune saisie de mot de passe n'est possible de façon sûre et non interactive sans `sudo -S` ou exposition du secret, ce que la mission interdit.
- Aucun mot de passe n'a été stocké, écrit dans un fichier, une variable d'environnement, un argument de commande ou l'historique. Aucune modification de `sudoers`/`NOPASSWD`, aucun `sudo netlab`, aucun `sudo -S`/`-E`, aucun `shell=True` n'a été introduit.

### 1.3 Réseau autorisé

Seul le laboratoire `192.168.1.0/24` a été ciblé. L'interface active observée est `wlo1` en `192.168.1.144/24`. Les scans réels ont uniquement contacté `192.168.1.144` (et `192.168.1.0/24` en découverte). Les tests unitaires utilisent des subprocessus nmap simulés et des adresses de documentation `192.0.2.0/24`, sans trafic réseau.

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

### 6.2 Tentatives et limites

- `scan --target 192.168.1.0/24 --services --yes --session real-services-after` a été lancé mais interrompu par le timeout d'enveloppe de 300 s après la découverte et les messages sudo ; il n'est pas compté comme une preuve de succès privilégié.
- Les scans ci-dessus ont bien affiché les messages sudo standard (`sudo: un terminal est requis...` / `il est nécessaire de saisir un mot de passe`) pour les passes privilégiées ; aucun succès privilégié n'est déclaré.

### 6.3 `NOT VERIFIED` (validations réelles privilégiées)

Conformément à la mission, tout ce qui n'a pas pu être exécuté réellement est déclaré **`NOT VERIFIED`** :

1. `-sS` réel réussi (profil `stealth`) : `NOT VERIFIED`.
2. `-sU` réel réussi (passe UDP et inventaire UDP) : `NOT VERIFIED`.
3. `-O` réel réussi (détection OS et empreinte de découverte) : `NOT VERIFIED`.
4. Passe privilégiée de découverte (`nmap -O`) réussie : `NOT VERIFIED`.
5. Ctrl-C réel pendant une passe réseau en cours : couvert par tests déterministes uniquement ; **réel `NOT VERIFIED`**.
6. Timeout OS réel de 60 s sur réseau : couvert par tests déterministes ; **réel `NOT VERIFIED`**.
7. Validation multi-plateforme (Windows/macOS) : hors campagne Linux ; **`NOT VERIFIED`**.

Justification factuelle : le shell de l'agent n'est pas un TTY (`STDIN_NOT_TTY`) et `sudo -n true` échoue (code 1). L'élévation n'est possible que par le prompt interactif `sudo` du mécanisme existant, qu'aucun terminal natif de l'agent ne peut alimenter sans recourir à `sudo -S` ou exposer le secret, pratiques interdites par la mission. Le mot de passe proposé par le propriétaire n'a été ni stocké, ni recopié, ni utilisé hors terminal interactif natif.

---

## 7. Réserves

- **R-01 — validations privilégiées non exécutées** : `-sS`, `-sU` et `-O` réels restent `NOT VERIFIED` faute de TTY/sudo interactif dans l'environnement d'exécution de l'agent.
- **R-02 — deux échecs préexistants** de `tests/test_sxag_c06_linux_integration.py` sur la base `982a7fd`, hors périmètre de cette mission (SXAG/C06) et non introduits par les correctifs.
- **R-03 — timeout de scan `/24`** : l'exécution réelle `scan --services` sur `192.168.1.0/24` a dépassé 300 s et a été interrompue ; seules les validations mono-hôte sur `192.168.1.144` sont retenues comme preuves. La découverte multi-hôtes `/24` est couverte par le rapport de validation initial et par les tests déterministes.
- **R-04 — avertissements** : la suite complète conserve 2 `DeprecationWarning` préexistants (`detect/tcp_scan.py`, test de vérité d'un `Element` dans `test_c3_port_states.py`), sans échec fonctionnel.

---

## 8. Verdict factuel

**`PASS WITH RESERVATIONS`.**

- D-01 à D-05 : reproduits sur `982a7fd`, corrigés, couverts par 18 tests de régression dédiés tous verts.
- Tests ciblés : 18 + 361 + 195 + 38 = 612 passed, 0 failed.
- Suite complète : 4 538 passed, 2 skipped, 2 failed — 2 échecs **préexistants** confirmés sur la base `982a7fd`.
- Validations réelles non privilégiées : D-01, D-02, D-03 et D-04 confirmés sur `192.168.1.144` ; intégrité SQLite OK.
- Validations réelles privilégiées (`-sS`, `-sU`, `-O`) : `NOT VERIFIED` (pas de TTY, sudo interactif impossible dans le shell de l'agent).
- Branche publiée : `netlab-scan/validation-defects-fix-01` (commit de correctifs `4e3a741` + ce rapport) ; aucun merge vers `a4-arena` ou `main`.
