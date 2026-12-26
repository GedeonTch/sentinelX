# NETLAB-SCAN-FULL-LAB-VALIDATION-01 — Rapport de validation fonctionnelle et opérationnelle

**Mission :** validation complète de `netlab scan` / `netlab auto_scan` sur le réseau de laboratoire autorisé `192.168.1.0/24`.
**Branche de livraison :** `validation/netlab-scan-full-lab-01`
**Base testée :** `dd9e0b5d5e10564dfa11589f14c93d2b9951d126` (`docs(d6): close D6-C3 integration on a4-arena`, HEAD de `origin/a4-arena` au démarrage)
**Date de campagne :** 2026-12-26
**Nature :** validation et rapport uniquement. Aucun correctif, aucune modification de code, aucun travail T22, aucune modification de `main` ou `a4-arena`, aucun merge.
**Réseau autorisé :** `192.168.1.0/24` exclusivement.

> **Verdict final : `FAIL`**
>
> Les parcours non privilégiés principaux fonctionnent et 1 872 tests ciblés passent, mais deux critères d'acceptation explicites échouent sur le commit testé : **CA-14** (`scan_run_details` sans lignes `services_detection`) et **CL-08** (`scan_outcomes` sans `services_detection = EMPTY` pour l'hôte sans port ouvert). Deux autres défauts de cohérence sont confirmés (outcomes `cancelled` non persistés dans `auto_scan`, base vide créée par `report generate` sur session inexistante) et la suite `tests/test_cli_help.py` échoue sur 2 tests `auto_scan`. Les validations réelles privilégiées (UDP avec sudo, `-O` réussi, `-sS` réel) sont **`NOT VERIFIED`** faute d'authentification sudo interactive disponible.

---

## 1. Synthèse par domaine

| Domaine | Verdict | Synthèse |
|---|---|---|
| CLI, options, validation des cibles, codes de sortie | PASS | Aide, version, rejets d'options/cibles/profils, injection d'option et `auto_scan` sans TTY conformes. |
| Découverte + TCP standard sans `-sV` | PASS avec réserve d'observation | Commande TCP sans `-sV` confirmée dans `scan_run_details` ; un seul hôte trouvé au premier passage `/24`, trois au passage `--services` ultérieur (observation O-01). |
| `--services` ciblé | **FAIL** | Enrichissement `-sV` ciblé fonctionnel (OpenSSH, `SimpleHTTPServer`, `tcpwrapped`), mais **CA-14** et **CL-08** échouent. |
| `--os` | NOT VERIFIED (réel) / PASS (échec propre + tests) | Passe réelle impossible sans sudo ; le mode échoue proprement, préserve les findings et passe les tests déterministes. |
| `--services --os` | **FAIL** (traçabilité) / NOT VERIFIED (OS réel) | Services enrichis puis OS échoue sans sudo ; résultats précédents préservés ; CA-14 échoue encore. |
| Profils `aggressive` / `stealth` | PASS (aggressive) / NOT VERIFIED (stealth réel) | `aggressive` utilise `-T4` et termine ; `stealth` exige `-sS`, bloqué par sudo, échec propre vérifié. |
| `auto_scan` interactif et `--yes` | **FAIL** (persistance) | Workflow, prompts, indépendance des passes et préservation fonctionnent ; les outcomes `cancelled` des passes refusées ne sont pas persistés (D-03). |
| Rapports HTML/JSON | PASS avec défaut mineur | HTML/JSON valides et cohérents ; PDF et formats invalides refusés ; défaut D-04 sur session inexistante. |
| Persistance SQLite | **FAIL** | Intégrité SQLite et clés étrangères OK sur 11 bases valides, mais CA-14, CL-08 et D-03 violent la cohérence attendue. |
| Timeout OS fixe 60 s, XML tronqué, annulation, sudo | PASS (déterministe) / NOT VERIFIED (réel privilégié) | Couverture par tests ciblés passés ; aucun test réel de timeout réseau ni de Ctrl-C en cours de passe réseau. |
| Non-régression tests ciblés | **FAIL** | **1 872 passed, 2 failed** ; les 2 échecs sont dans `tests/test_cli_help.py` (exemples documentés `auto_scan`). |

---

## 2. Environnement et préflight

### 2.1 Poste de validation

| Élément | Valeur observée |
|---|---|
| Date/heure de capture | `2026-12-26T15:25:04+02:00` |
| Hôte | `Guardian` |
| Système | Linux Mint 22.1 (Xia), base Ubuntu 24.04 |
| Noyau | `7.0.0-43-generic` x86_64 |
| Utilisateur | `anonymous` (uid 1000, groupe `sudo`) |
| Python CLI réel | `/usr/bin/python3` — Python 3.12.3 |
| Python tests | `/home/anonymous/sentinelX/venv/bin/python` — Python 3.12.3, pytest 9.1.1 |
| Nmap | `7.94SVN` |
| Isolation HOME | `/tmp/opencode/netlab-scan-home` (`chmod 700`) pour les scans ; HOMEs dédiés `chmod 700` pour pytest |
| Répertoire de preuves | `/tmp/opencode/netlab-scan-evidence/` (hors dépôt) |
| Invocation CLI | `/usr/bin/python3 cli.py ...` (`netlab` n'est pas installé dans le `PATH`) |

### 2.2 État Git et autorisations

- Worktree isolé : `/tmp/opencode/netlab-scan-full-lab-01`, branche `validation/netlab-scan-full-lab-01`, HEAD `dd9e0b5d5e10564dfa11589f14c93d2b9951d126`.
- `main` : `8366722f742fcab0c76881b3b74629025b84eb44` — inchangée par la campagne.
- `a4-arena` : observée à `dd9e0b5` au démarrage, puis avancée **externement** pendant la campagne à `982a7fd15a575b06f179f384be3dc117c32b2f97`. La campagne n'a effectué aucun merge, aucun checkout et aucune écriture sur `a4-arena` ; seule la base épinglée `dd9e0b5` a été testée.
- Aucun fichier suivi du dépôt n'a été modifié. Le livrable de cette mission est uniquement ce rapport.
- Données utilisateur existantes non modifiées : tous les scans et tests ont utilisé des `HOME` isolés sous `/tmp/opencode/`.

### 2.3 État sudo

- `sudo -n true` échoue : `sudo` exige une authentification interactive.
- Le shell de campagne n'a pas de TTY (`tty` → pas un tty).
- Aucun mot de passe sudo n'a été saisi, deviné, stocké, journalisé ni transmis à un script, une variable d'environnement, un fichier temporaire ou l'historique.
- Aucune modification de `sudoers` ni exécution de SentinelX en root.
- Conséquence : tous les parcours réels nécessitant sudo échouent proprement sur le message sudo standard et restent **`NOT VERIFIED`** pour leur chemin de succès.

### 2.4 Réseau et inventaire du laboratoire

Interfaces et routes observées :

| Interface | État | Adresse IPv4 | Rôle |
|---|---|---|---|
| `wlo1` | UP | `192.168.1.144/24` | Seule interface active sur `192.168.1.0/24` ; IPv6 également présent, non ciblé |
| `lo` | UNKNOWN | `127.0.0.1/8` | Boucle locale |
| `virbr0`, `docker0`, `vboxnet1`, `enp0s25`, `enxba53acaa4320` | DOWN | — | Hors campagne, aucun scan effectué |

Route IPv4 pertinente : `192.168.1.0/24 dev wlo1` ; passerelle par défaut `192.168.1.1` via `wlo1`.

Inventaire réseau observé pendant les scans autorisés :

| Adresse | Observation | TCP ouverts détectés | Services / versions | Constats |
|---|---|---|---|---|
| `192.168.1.144` | Poste local `Guardian`, actif | `8080` (fixture HTTP locale contrôlée) | `SimpleHTTPServer 0.6 Python 3.12.3` | Observation d'inventaire `host` ; finding `tcp_scan` info score 5.0 |
| `192.168.1.1` | Passerelle, active lors du scan `--services` `/24` | `22`, `53`, `80` | `22`: `OpenSSH 8.4 protocol 2.0` ; `53`: `tcpwrapped` ; `80`: `http` (POSSIBLE, sans version) | Observation d'inventaire `host` ; finding `misconfig_detection.http_no_https` medium score 45.0 sur `80` ; 3 findings TCP info |
| `192.168.1.150` | Actif, découvert lors du scan `--services` `/24` | 0 port ouvert sur la liste analysée | — | Observation d'inventaire `host` ; aucun finding sécurité ; aucun outcome `services_detection` (D-02) |
| `192.168.1.2` | Cible vide de contrôle | — | — | Découverte `EMPTY`, aucune session/outcome/finding |

Ports TCP analysés par le pipeline standard : `1-1024,8080,8443,8888,3389,5432,3306,1433,27017,6379,9200`.
Ports UDP prévus par le profil normal : `53,67,68,69,123,137,138,139,161,162,500,514,520,1194,1900,4500,5353` (aucun résultat UDP réel exploitable, sudo indisponible).

Aucun scan n'a ciblé d'adresse hors `192.168.1.0/24`, aucun scan complet simultané n'a été lancé, aucune action intrusive/DoS/brute force/NSE n'a été effectuée.

---

## 3. Validations CLI et arguments

| Cas | Commande / entrée | Code retour | Résultat |
|---|---|---:|---|
| Version | `version` | 0 | `NetLab version 0.1.0-dev` |
| Cible manquante | `scan` | 2 | Erreur Typer `Missing option '--target' / '-t'` |
| Cible positionnelle | `scan 127.0.0.1` | 2 | Refusée comme option manquante |
| CIDR invalide | `scan --target 192.168.1.0/33 --yes` | 1 | `Invalid target` explicite |
| IP invalide | `scan --target 192.168.1.256 --yes` | 1 | `malformed IP address` |
| Cible vide | `scan --target "" --yes` | 1 | `target is empty` |
| Profil invalide | `scan --target 127.0.0.1 --profile evil --yes` | 1 | `Invalid profile: 'evil'` |
| Option inconnue | `scan --target 127.0.0.1 --bogus --yes` | 2 | `No such option: --bogus` |
| `--os` global | `--os 127.0.0.1` | 2 | `No such option: --os` (option bien limitée à `scan`) |
| Injection de cible | `scan --target -sV --yes` | 1 | `target must not begin with '-'` |
| `auto_scan` sans TTY ni `--yes` | `auto_scan --target 192.168.1.144` | 130 | Interruption avant trafic, 0,42 s, aucune session créée |

---

## 4. Scans réels exécutés sur `192.168.1.0/24`

Toutes les durées ci-dessous sont les durées murales mesurées par l'enveloppe de commande (`ELAPSED_SECONDS`) sauf mention contraire. Les `end_time` SQLite peuvent différer lorsque des passes post-scan s'ajoutent.

| # | Scénario | Session | Code | Durée | Statut | Faits saillants |
|---:|---|---|---:|---:|---|---|
| 1 | Standard `/24`, `--yes` | `session-0f9a0b2b` | 0 | 17,32 s | `PARTIAL` | Découverte 1 hôte (`.144`) ; TCP complet 0 port ouvert ; UDP échoue sudo ; passe OS de découverte échoue sudo ; 1 observation inventaire, 0 finding sécurité ; `scan_run_details` = 1 ligne `tcp_scan` complète avec `nmap -T3 -oX - -p 1-1024,8080,... 192.168.1.144` (sans `-sV`). |
| 2 | `--services` `/24`, fixture HTTP sur `.144:8080`, `--yes` | `lab-services-01` | 0 | 129,61 s | `PARTIAL` | Découverte 3 hôtes (`.1`, `.144`, `.150`) ; TCP 3/3 complet (`.1`: 22/53/80 ; `.144`: 8080 ; `.150`: 0) ; UDP 0/3 échoue sudo ; services 2/2 hôtes enrichis ; CVE 4 résultats sans correspondance ; 1 misconfig `http_no_https` ; 8 résultats persistés (5 sécurité + 3 inventaire). **Défauts D-01/CA-14 et D-02/CL-08 confirmés.** |
| 3 | `--services` sans port ouvert (`.144`) | `lab-services-empty-01` | 0 défaut / 3 `--strict-exit` | 7,68 s (run strict capturé) | `PARTIAL` | `services_detection [EMPTY] no open TCP ports to rescan` ; aucune passe `-sV` ; aucun outcome `services_detection` en base (D-02) ; 1 observation inventaire ; code strict 3 attendu. |
| 4 | `--os` sur `.144`, `--yes` | `lab-os-01` | 0 | 5,19 s | `PARTIAL` | TCP complet 0 port ; UDP échoue sudo ; `os_detection [FAILED] 0/1 OS detected — 1 failed` (sudo) ; findings précédents préservés ; 1 observation inventaire. |
| 5 | `--services --os` sur `.144`, `--yes` | `lab-services-os-01` | 0 | 12,18 s | `PARTIAL` | Services OK (`8080` enrichi `SimpleHTTPServer 0.6 Python 3.12.3`) ; OS échoue sudo ; 2 résultats (1 finding sécurité TCP + 1 observation) ; **pas de ligne `scan_run_details` `services_detection`** (D-01) ; source des rapports HTML/JSON. |
| 6 | Profil `aggressive` sur `.144`, `--yes` | `lab-profile-aggressive-01` | 0 | 7,54 s | `PARTIAL` | TCP complet avec `nmap -T4 ...` ; UDP échoue sudo ; 1 observation inventaire ; `discover [PARTIAL]` dû à la passe OS de découverte sans sudo. |
| 7 | Profil `stealth` sur `.144`, `--yes` | `lab-profile-stealth-01` | 0 | 5,62 s | `PARTIAL` | TCP SYN (`-sS`) échoue sudo ; UDP échoue sudo ; aucune preuve de run TCP ; 1 observation inventaire ; succès réel `-sS` **NOT VERIFIED**. |
| 8 | Cible vide `192.168.1.2`, mode par défaut | `lab-empty-default-01` | 0 | 4,24 s | `SUCCESS` | Découverte `EMPTY`, 0 hôte ; aucune proposition TCP/UDP ; 0 outcome/finding ; session `completed`. |
| 9 | Cible vide `192.168.1.2`, `--strict-exit` | `lab-empty-strict-01` | 2 | 4,36 s | `SUCCESS` | Même comportement ; code strict 2 attendu pour découverte vide. |
| 10 | `auto_scan --yes` sur `.144` avec fixture HTTP | `lab-autoscan-yes-01` | 0 | 9,73 s | `PARTIAL` | Aucun prompt ; standard puis services puis OS ; 1 finding TCP `8080` enrichi (`SimpleHTTPServer 0.6 Python 3.12.3`) + 1 observation ; outcomes : TCP completed, UDP failed, services completed, OS failed ; **pas de run_detail `services_detection`** (D-01). |
| 11 | `auto_scan` interactif PTY sur `.144` (réponses : découverte `y`, TCP `y`, UDP `n`, services `n`, OS `n`) | `lab-autoscan-interactive-01` | 0 | 4,77 s (durée session) | `PARTIAL` | Ordre des prompts respecté ; TCP OK ; UDP `CANCELLED` ; services et OS affichés `CANCELLED user declined` ; 1 observation inventaire ; en base seulement `tcp_scan=completed` et `udp_scan=cancelled` : **outcomes `services_detection`/`os_detection` `cancelled` absents** (D-03). |

### 4.1 Détail des findings du scan `--services` `/24`

- `192.168.1.1:80` — `misconfig_detection.http_no_https`, medium, CONFIRMED, score 45.0, open.
- `192.168.1.1:22` — `tcp_scan`, info, CONFIRMED, score 5.0, `ssh`, `OpenSSH 8.4 protocol 2.0`.
- `192.168.1.1:53` — `tcp_scan`, info, CONFIRMED, score 5.0, `tcpwrapped`, version vide.
- `192.168.1.1:80` — `tcp_scan`, info, POSSIBLE (confiance 0.6), score 3.0, `http`, version vide.
- `192.168.1.144:8080` — `tcp_scan`, info, CONFIRMED, score 5.0, `http`, `SimpleHTTPServer 0.6 Python 3.12.3`.
- Observations inventaire `device_fingerprint` pour `192.168.1.1`, `.144` et `.150` (module `device_fingerprint`, service `host`, sévérité info).

La commande `findings list --session lab-services-01` affiche correctement ces 5 findings sécurité et 3 observations inventaire, regroupés par hôte, avec versions, confiance et scores ; `.150` affiche « 0 Security Finding » avec son observation d'inventaire. Aucun orphelin de finding n'a été constaté (`foreign_key_check` vide).

### 4.2 Rapports générés

| Cas | Code | Durée | Résultat |
|---|---:|---:|---|
| `report generate --session lab-services-os-01 --format html` | 0 | 0,82 s | Fichier HTML 45 985 octets ; contient `partial`, `TCP proof`, `Coverage proven complete`, `192.168.1.144`, `8080`, `SimpleHTTPServer 0.6 Python 3.12.3`. |
| `report generate --session lab-services-os-01 --format json` | 0 | 0,47 s | Fichier JSON 4 834 octets ; `findings_count=2`, `total_findings=2`, `open_findings=1`, `inventory_observations=1`, `worst_current_threat=5.0` ; finding TCP avec version service. |
| `report generate --session lab-services-os-01 --format pdf` | 1 | 1,05 s | `PDF is not supported in V1.` |
| `report generate --session lab-services-os-01 --format xml` | 1 | 0,86 s | `Invalid format: 'xml'. Choose from: html, json` |
| `report generate --session lab-does-not-exist --format html` | 1 | 1,61 s | `Session 'lab-does-not-exist' not found or DB error.` ; **crée un fichier `.db` vide de 4 096 octets sans tables (D-04)**. |

---

## 5. Persistance et cohérence SQLite

Inspection de toutes les bases de sessions du HOME isolé :

- 11 bases de sessions valides : `PRAGMA integrity_check = ok` et `PRAGMA foreign_key_check = []` pour chacune.
- 1 artefact vide créé par `report generate` sur session inexistante : `lab-does-not-exist.db`, 4 096 octets, aucune table (D-04).
- Cohérence findings/outcomes/run_details :
  - `lab-services-01` : 8 findings, 8 outcomes, 3 run_details. Les outcomes `services_detection` existent pour `.1` et `.144` mais **aucun pour `.150`** (D-02) ; les run_details sont uniquement `tcp_scan` pour `.1`, `.144`, `.150` (D-01).
  - `lab-services-os-01` : 2 findings, 4 outcomes (`tcp_scan=completed`, `udp_scan=failed`, `services_detection=completed`, `os_detection=failed`), 1 seul run_detail `tcp_scan` (D-01).
  - `lab-services-empty-01` : 2 outcomes (TCP, UDP), aucun outcome `services_detection` (D-02).
  - `lab-autoscan-yes-01` : 2 findings, 4 outcomes (TCP completed, UDP failed, services completed, OS failed), 1 run_detail `tcp_scan` (D-01).
  - `lab-autoscan-interactive-01` : 1 finding, 2 outcomes (TCP completed, UDP cancelled), **aucun outcome pour les passes services/OS déclinées** alors que le résumé affiche `CANCELLED user declined` (D-03).
  - `lab-empty-default-01` et `lab-empty-strict-01` : 0 outcome, 0 finding, session `completed`, `discover_status=EMPTY`.
- Aucun finding orphelin ni clé étrangère invalide ; les défauts ci-dessus sont des absences d'enregistrements attendus et des effets de bord, pas des corruptions SQLite.

---

## 6. Défauts confirmés (non corrigés — hors périmètre)

### D-01 — CA-14 : `scan_run_details` ne reçoit jamais la phase `services_detection`

**Critère :** `CA-14` et `ENF-05` exigent des lignes `scan_run_details` avec `phase = "services_detection"` pour la passe `-sV` supplémentaire, distincte de `tcp_scan` (`NETLAB-SCAN-MODES-DESIGN-01-REQUIREMENTS.md:187,249-251` ; `NETLAB-SCAN-MODES-DESIGN-01-TASKS.md:315`).
**Constat :** dans `lab-services-01`, `lab-services-os-01` et `lab-autoscan-yes-01`, `scan_run_details` ne contient que des lignes `phase='tcp_scan'`. La passe `-sV` est pourtant exécutée et enrichit les findings.
**Cause observée :** `cli.py:1804-1867` (et le bloc `auto_scan` équivalent) appelle `record_outcome` pour les hôtes enrichis mais n'appelle jamais `record_run_detail(...)` avec `phase="services_detection"` ; seuls TCP (`cli.py:1715`) et UDP (`cli.py:1784`) le font.
**Impact :** preuve d'exécution absente pour `-sV` ; traçabilité et rapport technique incomplets ; critère d'acceptation en échec.

### D-02 — CL-08 : outcome `services_detection = EMPTY` absent pour un hôte sans port ouvert

**Critère :** pour une cible multi-hôtes, l'hôte A avec ports ouverts est enrichi et l'hôte B sans port ouvert doit avoir `scan_outcomes` avec `services_detection = EMPTY` (`NETLAB-SCAN-MODES-DESIGN-01-REQUIREMENTS.md:285-287`).
**Constat :** `lab-services-01` a détecté `.150` avec 0 port ouvert ; ses outcomes sont `tcp_scan=completed` et `udp_scan=failed`, sans ligne `services_detection=EMPTY`. Le cas mono-hôte sans port (`lab-services-empty-01`) affiche bien `services_detection [EMPTY]` dans l'interface mais ne crée aucun outcome correspondant.
**Cause observée :** `cli.py:1813-1816` n'ajoute `StepResult("services_detection", "empty")` que lorsque **tous** les hôtes sont sans port ; `cli.py:1833` n'itère et n'enregistre les outcomes que sur `svc_targets`, donc aucun outcome n'est écrit pour l'hôte sans port.
**Impact :** l'état machine `services_detection=EMPTY` n'est pas interrogeable en base ; critère d'acceptation en échec.

### D-03 — `auto_scan` interactif : outcomes `cancelled` des passes déclinées non persistés

**Constat :** dans `lab-autoscan-interactive-01`, le résumé final affiche `services_detection [CANCELLED] user declined` et `os_detection [CANCELLED] user declined`, mais `scan_outcomes` ne contient que `tcp_scan=completed` et `udp_scan=cancelled`.
**Cause observée :** `cli.py:1275-1276` et `cli.py:1317-1318` ajoutent les étapes déclinées au résumé `result` sans appeler `_record_deep`/`_save_outcome` pour les hôtes concernés.
**Impact :** incohérence entre résumé affiché et historique persistant ; les étapes déclinées disparaissent de la base.

### D-04 — `report generate` sur session inexistante crée un artefact de base vide

**Constat :** `report generate --session lab-does-not-exist --format html` retourne correctement le code 1 et le message « Session not found or DB error », mais laisse `/tmp/opencode/netlab-scan-home/.netlab/sessions/lab-does-not-exist.db` (4 096 octets, aucune table).
**Cause observée :** `reports/generator.py:101-102` appelle `get_findings()`/`get_session()` avant de vérifier l'existence ; `get_session()` (`core/database.py:546`) passe par `get_connection()` (`core/database.py:167-168`) qui appelle `ensure_session_storage()` et crée le fichier SQLite.
**Impact :** effet de bord fichier sur une commande en échec ; base vide non exploitable à nettoyer.

### D-05 — `tests/test_cli_help.py` : 2 échecs sur l'exemple documenté `auto_scan`

**Constat :** `pytest tests/test_cli_help.py` échoue 2 fois (`2 failed, 64 passed`) sur les paramètres `netlab auto_scan --target 192.168.1.10` (`app5` et `app15`).
**Cause observée :** `tests/test_cli_help.py:132-167` teste la dispatch des exemples documentés mais ne possède pas de branche `auto_scan` ; l'assertion finale `assert business_args[0] == "stop"` échoue avec `assert 'auto_scan' == 'stop'` à la ligne 166. La commande documentée existe (`cli.py:206`), `auto_scan --help` et son exécution réelle fonctionnent.
**Impact :** suite de non-régression rouge ; défaut de test/dette d'intégration, sans défaut fonctionnel de la commande elle-même.

### Observations / réserves sans classement en défaut supplémentaire

- **O-01 — Découverte variable sur `/24` :** le premier scan standard a découvert 1 hôte actif (`192.168.1.144`) ; le scan `--services` ultérieur en a découvert 3 (`.1`, `.144`, `.150`), et `.1`/`.150` n'ont donc pas été comparés sur le même passage. Non reproduit de façon déterministe comme défaut code ; réserve sur la complétude de la découverte.
- **O-02 — Passe OS dans la découverte standard :** la découverte `device_fingerprint` tente systématiquement une passe `nmap -O` privilégiée, d'où `discover [PARTIAL]` sans sudo même sur un scan standard. Le design A3 et le rapport d'intégration antérieur documentent le maintien de cette passe de découverte ; signalé comme comportement observé et réserve d'interprétation, pas comme nouveau défaut.
- **O-03 — Avertissement de test :** `tests/test_c3_port_states.py` produit 2 `DeprecationWarning` sur `detect/tcp_scan.py:297` (`if not any(g.findall("extrareasons"))`, test de vérité d'un `Element`). Sans échec fonctionnel, à traiter hors campagne.
- **O-04 — Sensibilité `TERM=dumb` :** sous `HOME` isolé et `TERM=dumb`, `tests/test_device_fingerprint.py` donne `2 failed, 61 passed` sur les libellés de progression Rich ; la même suite passe sous `TERM=xterm-256color COLUMNS=120` (incluse dans les 579 passed du groupe A). Phénomène préexistant documenté dans le rapport d'intégration `scan-modes`.

---

## 7. Timeout, annulation, XML, sudo et confirmations — couverture déterministe

- **Timeout OS fixe 60 s (DEC-12) :** le code conserve `_run_nmap(cmd, timeout=60)` dans `recon/device_fingerprint.py:499-536` (timeout non configurable). Aucune élévation ni configuration du timeout n'a été tentée. Aucun timeout réseau n'a été provoqué artificiellement par saturation du réseau.
- **Tests déterministes passés :**
  - `tests/test_device_fingerprint.py` : timeout OS `run_os_detection` retournant `None` + message explicite, XML malformé/tronqué non parsé, annulation, préservation des résultats (dans le groupe A, 579 passed).
  - `tests/test_tcp_scan.py`, `tests/test_udp_scan.py`, `tests/test_process_control.py` : timeouts structurés, XML malformé, annulation et contrôle de processus.
  - `tests/test_scan_sudo.py`, `tests/test_scan_confirmations.py`, `tests/test_scan_run_details.py`, `tests/test_scan_phase.py`, `tests/test_target_validation.py` : chemins sudo, confirmations par module, preuves de run et validation de cibles (groupe B1, 135 passed).
  - Tests `auto_scan` dans `tests/test_cli.py` (groupe A) : `--yes`, indépendance des propositions, Ctrl-C simulé aux prompts `-sV`/`-O`, découverte vide sans propositions, propagation de session : PASS.
- **Non validé en réel :** timeout réseau réel de 60 s, Ctrl-C réel pendant une passe réseau, réussite réelle des passes sudo. Ces éléments sont **`NOT VERIFIED`** ; les tests mockés ne constituent pas une validation terrain.

---

## 8. Suites de tests exécutées

Toutes les exécutions ci-dessous ont utilisé le venv (`/home/anonymous/sentinelX/venv/bin/python`), un `HOME` isolé `chmod 700`, `umask 022`, `TERM=xterm-256color`, `COLUMNS=120`, depuis le worktree à `dd9e0b5`. Les temps sont les temps pytest (temps shell entre parenthèses quand capturé).

| Suite | Résultat | Durée |
|---|---|---:|
| Groupe A : `test_cli.py`, `test_tcp_scan.py`, `test_udp_scan.py`, `test_device_fingerprint.py`, `test_pipeline_integration.py`, `test_service_detection.py` | **579 passed** | 94,32 s (shell 98,88 s) |
| `test_scan_outcomes.py` (run final venv) | **38 passed** | 170,69 s (shell 171,40 s) |
| `test_cli_coherence.py` | **59 passed** | 141,98 s (shell 142,94 s) |
| Groupe B1 : `test_scan_sudo.py`, `test_scan_confirmations.py`, `test_scan_run_details.py`, `test_scan_phase.py`, `test_target_validation.py`, `test_process_control.py` | **135 passed** | 38,41 s (shell 39,90 s) |
| Groupe B2 : `test_scan_adapters.py`, `test_scan_proof_report.py`, `test_ports_json.py`, `test_cli_help.py` | **141 passed, 2 failed** | 21,07 s (shell 22,62 s) |
| `test_cli_help.py` seul (reproduction ciblée) | **64 passed, 2 failed** | 20,51 s (shell 25,55 s) |
| Groupe DB/stockage : `test_database.py`, `test_database_paths.py`, `test_storage_paths.py`, `test_session_lock.py`, `test_user_paths.py` | **106 passed** | 177,96 s (shell 183,00 s) |
| `test_reports.py` (run complet) | **111 passed** | 251,17 s (shell 257,13 s) |
| `test_report_nvd_links.py` | **12 passed** | 56,25 s (shell 61,77 s) |
| Groupe régression 1 : `test_c3_port_states.py`, `test_scan_comparability.py`, `test_scan_context_store.py`, `test_scan_coordinator.py`, `test_technique_projection.py`, `test_platform_runtime.py`, `test_cli_doctor.py`, `test_finding.py`, `test_risk_scorer.py`, `test_misconfig_detection.py` | **349 passed, 2 warnings** | 78,14 s (shell 97,57 s) |
| Groupe régression 2 : `test_scan_context.py`, `test_verify.py`, `test_verify_lot3.py`, `test_verify_sentinel.py` | **342 passed** | 268,51 s (shell 280,92 s) |

**Total des exécutions uniques retenues (hors reproductions ciblées en doublon du groupe B2 et du run `TERM=dumb`) : 1 872 passed, 2 failed.**
Les deux échecs sont ceux de `test_cli_help.py` décrits en D-05. Les lots initiaux trop larges ayant dépassé le timeout de shell ont été relancés en groupes plus petits ; aucun résultat partiel n'est compté comme passed. Le seul avertissement est le `DeprecationWarning` de O-03.

---

## 9. Éléments `NOT VERIFIED`

Conformément à la règle de la campagne, tout ce qui n'a pas pu être exécuté réellement est déclaré **`NOT VERIFIED`**, jamais `PASS` :

1. UDP réel avec privilèges sudo : succès de la passe UDP, inventaire UDP et remontée de findings UDP. Seul l'échec propre sans sudo a été observé.
2. Détection OS réelle (`-O`) réussie et mise à jour des findings `device_fingerprint` ; seul l'échec propre sans sudo a été observé.
3. Profil `stealth` réel avec TCP SYN `-sS` réussi ; seul l'échec propre sans sudo a été observé.
4. Passe OS de découverte réussie (empreinte OS de découverte) ; seul l'échec propre sans sudo a été observé.
5. Timeout OS réel de 60 s sur réseau et comportement réel sur XML tronqué produit par nmap ; la logique est couverte par tests déterministes, sans saturation réseau.
6. Ctrl-C réel pendant une passe réseau en cours ; les interruptions de prompts et processus sont couvertes par tests déterministes et le refus interactif a été exercé en PTY.
7. Validation multi-plateforme (Windows/macOS) : campagne uniquement Linux.

---

## 10. Conclusion et décision de validation

La campagne a démontré que les fonctions CLI principales, la découverte non privilégiée, le scan TCP standard sans `-sV`, l'enrichissement ciblé `--services`, la combinaison `--services --os` côté services, les rapports HTML/JSON, les codes stricts, la préservation des findings en cas d'échec et le workflow `auto_scan` sont opérationnels sur le lab autorisé. La couverture déterministe est large (1 872 tests passés) et l'isolation SQLite est saine.

Cependant, la validation **échoue** sur des exigences contractuelles explicites et reproductibles : CA-14 (absence de preuves `scan_run_details` pour `-sV`), CL-08 (absence d'outcome `services_detection=EMPTY` pour un hôte sans port), D-03 (outcomes `cancelled` non persistés dans `auto_scan`), ainsi que deux défauts secondaires (D-04 artefact de base vide, D-05 tests `test_cli_help.py` rouges). Les passes réelles privilégiées restent non vérifiées faute de sudo interactif.

**Verdict final : `FAIL`.** Aucun correctif n'a été appliqué, conformément au périmètre de la mission.
