# TOOL-01 — Contre-audit indépendant de l'architecture V2

> **Statut : contre-audit READ-ONLY terminé — aucune implémentation, aucune modification de code, schéma, document canonique ou livrable Arena.**  
> **Date :** 2026-11-27  
> **Branche :** `a4-arena` — **HEAD :** `163a73ceb9d20bc295b1f7f4a27169c0081ea7a3`  
> **Objet audité :** `agent-exchange/tool-01/TOOL-01-ARCHITECTURE-PROPOSAL-V2.md` (ainsi que `TOOL-01-V1-TO-V2-CHANGELOG.md` et `TOOL-01-REVIEW-RESPONSE-MATRIX.md`).  
> **Verdict final :** **`NON APPROUVABLE` en l'état** (révision ciblée V2.1/V3 requise après arbitrages propriétaire — voir §11).

---

## 1. Périmètre, méthode et intégrité des sources

### 1.1 Ordre de lecture et sources consultées

Conformément à `AGENTS.md` et au protocole de mission, les documents suivants ont été lus intégralement avant toute analyse :

1. `docs/project-reference/README.md` (107 lignes) ;
2. `docs/MASTER-REFERENCE.md` (383 lignes, intégrant l'état courant du 2026-11-26, DEC-05, `SENTINEL-NETID-01`, `SCAN-01`) ;
3. `docs/IMPLEMENTATION-TRACKING.md` (722 lignes, incluant `TOOL-01`, `SCAN-01`, `SENTINEL-NETID-01`, `SENTINEL-LIST-01`, `SENTINEL-MONITOR`, `CRED-01`, `D5`, `D1`) ;
4. Dossier `agent-exchange/tool-01/` : les trois livrables V1 et les trois livrables V2 ;
5. Dossier complémentaire : `agent-exchange/sentinel-netid-01/DEEPSEEK-DESIGN.md` (316 lignes), `agent-exchange/scan-01/SCAN-01-HOST-READINESS.md` et `agent-exchange/scan-01/SCAN-01-LAB-INVENTORY_Mistral.md` ;
6. Code source réel, tests contractuels et sorties système locales en lecture seule :
   - `core/database.py`, `core/dependencies.py`, `core/process_control.py`, `core/user_paths.py`, `core/assessment.py` ;
   - `sentinel/baseline.py`, `sentinel/monitor.py`, `sentinel/sentinel_manager.py`, `sentinel/arp_probe.py`, `sentinel/lifecycle.py`, `sentinel/whitelist.py` ;
   - `detect/tcp_scan.py`, `detect/udp_scan.py`, `detect/smb_enum.py`, `detect/default_creds.py` ;
   - `recon/device_fingerprint.py`, `cleanup/artifact_detector.py`, `cleanup/restore.py`, `reports/generator.py`, `cli.py`, `requirements.txt` ;
   - `tests/test_scan_outcomes.py`, `tests/test_dependencies.py`, `tests/test_cli_doctor.py`, `tests/test_database.py`, `tests/test_sentinel_baseline.py`, `tests/test_sentinel_arp_probe.py` ;
   - Sorties locales read-only : `env -u LD_LIBRARY_PATH nmap --help`, `zcat /usr/share/man/man1/nmap.1.gz`, `/usr/share/nmap/nmap.dtd`, `/proc/self/status`, `getcap /usr/bin/nmap`.

### 1.2 Intégrité des sources et état Git initial

| Vérification | Valeur observée | Attendu | Statut |
|---|---|---|---|
| Branche Git | `a4-arena` | `a4-arena` | Conforme |
| `HEAD` | `163a73ceb9d20bc295b1f7f4a27169c0081ea7a3` | `163a73c...` | Conforme |
| Modifications suivies préexistantes | `M docs/IMPLEMENTATION-TRACKING.md`, `M docs/MASTER-REFERENCE.md` | Préservées intactes | Conforme |
| `TOOL-01-PRIVILEGE-LAUNCH-AUDIT.md` | `0b2247034e55d1920765000b1d3885fb9cc19e853e7240317e6ad9ffc0cb71d8` | `0b224703...cb71d8` | Intact |
| `TOOL-01-NETWORK-ID-STABILITY-ADDENDUM.md` | `9212cb784ef04bbb4b73dfddf6966e1e596c26c70e818a0f4001512e48b272e5` | `9212cb78...b272e5` | Intact |
| `TOOL-01-ARCHITECTURE-PROPOSAL.md` (V1) | `0b0ad993bc10cf00f6f4e977867167e0efc845b0b4a1f93c89e09db52e779929` | `0b0ad993...779929` | Intact |
| `TOOL-01-ARCHITECTURE-PROPOSAL-V2.md` | `3454b4e5cdf8143efef0f0424071cdf85de57a6f6c090e6e1688067a817cbce7` | `3454b4e5...7cbce7` | Intact |
| `TOOL-01-V1-TO-V2-CHANGELOG.md` | `0bba25a80f8d5a7e29578d75600837b04055a590bf744b171efc83ebceed7bdd` | `0bba25a8...ed7bdd` | Intact |
| `TOOL-01-REVIEW-RESPONSE-MATRIX.md` | `f522a07b4d35ffef5d488fa7c2324b3c9e67b783adcd31c7b1da77d38f7fed0d` | `f522a07b...7fed0d` | Intact |

### 1.3 Règles de classement

Chaque constat utilise exclusivement l'un des sept verdicts suivants :
`CONFIRMÉ RÉSOLU`, `RÉSOLU PARTIELLEMENT`, `NON RÉSOLU`, `RÉGRESSION INTRODUITE`, `NON VÉRIFIABLE`, `ARBITRAGE PROPRIÉTAIRE`, `ESSAI LABORATOIRE REQUIS`.

Les défauts démontrés par lecture du code, des tests ou des contrats système sont strictement distingués des hypothèses nécessitant un essai en laboratoire et des décisions produit réservées au propriétaire.

---

## 2. Synthèse exécutive

La V2 corrige plusieurs erreurs structurantes de la V1 :

- **Progrès réels confirmés :** rétablissement de Windows dans le périmètre V1 (`D13`), séparation de Nmap et Scapy (`PrivilegeProfile`), suppression du rang global inter-protocoles au profit de rangs par `(protocole, technique)`, interdiction de marquer `COMPLETE` un scan UDP sans gate de complétude (délégué à `SCAN-01`), alignement strict sur les règles approuvées de `SENTINEL-NETID-01`, conservation d'`enum4linux-ng` dans `netlab doctor`, et requalification de `LD_LIBRARY_PATH` comme symptôme d'une résolution de bibliothèque héritée.

- **Blocages et régressions empêchant l'approbation en l'état :**
  1. **Régression fatale sur `VERIFY` (`§7.2` + `§7.5`) :** la clé de comparabilité inclut `ports demandés`, ce qui rend tout contrôle `SINGLE_PORT`/`TARGETED` de `VERIFY` (`cli.py:1546-1752`) systématiquement `NOT_COMPARABLE` par rapport au scan `FULL` initial, forçant `VERIFY` à retourner `PARTIAL` sur tous les Findings TCP/UDP.
  2. **Défaut critique de terminaison sur `D2` (`§5.4`) :** la V2 suppose qu'`exec` Nmap dans le wrapper sudo permet à `core/process_control.py` (`proc.terminate()`/`proc.kill()`) d'arrêter Nmap. Or un processus parent non privilégié (`uid=1000`) ne peut pas envoyer de signal à un enfant root (`euid=0`) : `kill()` échoue avec `PermissionError` (`EPERM`), laissant des processus Nmap root orphelins lors des timeouts ou `sentinel stop`. De plus, la liste d'options autorisées du wrapper (§5.4) omet `-T2/-T3/-T4`, `--version-intensity` et `--osscan-guess`, pourtant utilisés par SentinelX.
  3. **Modèle de persistance et `UPSERT` incompatibles avec le code réel (`§8.3`, `§10.1`, `§10.3`) :**
     - L'UPSERT proposé pour `scan_outcomes` écrit `context_json = excluded.context_json`, ce qui écrase par `NULL` un contexte antérieur si un appelant ne passe pas de contexte.
     - La V2 affirme « Idem pour `baseline.origin_json` » avec `ON CONFLICT`, alors que la table `baseline` (`core/database.py:1325`) n'a aucune contrainte `UNIQUE` sur `(target_network, gateway_ip, gateway_mac, asset_id)` (seulement `id TEXT PRIMARY KEY` avec `uuid4()`), et que les vrais chemins d'écriture (`sentinel_replace_baseline()`, `sentinel_upsert_baseline_entries()`, et le SQL direct dans `sentinel/baseline.py:536-549` `store_recovered_host_baseline()`) font `DELETE` + `INSERT` et ne sont même pas cités.
     - `baseline.origin_json` indexé par port ouvert perd toute provenance quand un scan complet trouve `0` port ouvert (`ports=[]`, contrat testé), et ne stocke pas `scope_signature` nécessaire à `compare()`.
     - La V2 affirme en §10.3 que les tests T20 existants passent sans modification, alors que `tests/test_scan_outcomes.py:71` asserte exactement 4 colonnes `["target_ip", "module", "outcome", "open_ports"]`.
  4. **Incohérence `compare()` / `enrich()` (`§7.1` vs `§7.4`) :** `compare()` retourne un statut à 4 valeurs (`COMPARABLE | NOT_COMPARABLE | INSUFFICIENT | UNKNOWN`), incapable d'indiquer à `enrich(previous, current, comparability)` si un `NOT_COMPARABLE` est un upgrade autorisé (`Connect → SYN`) ou un downgrade interdit (`SYN → Connect`).
  5. **Omission de M-01 dans les lots (`§11`) et conflit DEC-05 (`§5.7`) :** aucun lot `L0–L8` ne corrige les divergences `Path.home()` vs `_real_user_home()` ni la validation `SUDO_USER`/`SUDO_UID` ; de plus, §5.7 place `creds` sous `--allow-root`, ce qui contredirait DEC-05 (refus absolu des commandes `creds` sous `euid == 0`).
  6. **Casse Windows dans `nmap_env()` (`§5.5`) et omissions `doctor` (`B-05`) :** `nmap_env()` code en dur un `PATH` POSIX incompatible avec Windows ; `_detect_version()` dans `core/dependencies.py:345-373` ne vérifie pas `returncode == 0` et lit `stderr` (faux positif linker `GLIBCXX_3.4.32` → version `3.4.32`), la détection `nmap --help` échoue sur `-sT` (écrit `-sS/sT/sA/sW/sM` dans Nmap 7.94SVN), `check_netlab_dir()` fait toujours un `mkdir()`, et `NoNewPrivs`/`CapBnd`/`CapAmb` manquent.
  7. **Mod-01 et Mod-02 non résolus :** `ScanCoverage` conserve des tuples complets d'entiers (`~764 Ko` par `ScanContext` pour 65 535 ports), et `ScanContext.session_id` reste obligatoire alors que `learn_baseline()` ne reçoit que `network_id` (absent de `ScanContext`).

---

## 3. Matrice complète B / M / Mod / Min

### B-01 — Portabilité Windows/Linux

- **ID :** `B-01`
- **Section exacte de la V2 :** `§1 (D13)`, `§2.1 (F15)`, `§2.2 (C-05)`, `§3.4`, `§3.5`, `§4.1`, `§5.2`, `§5.5`, `§9.2`, `§9.3`, `§11 (L0, L5)`, `§12`, `§14 (#10)`
- **Fichier(s) et fonction(s) concernés :**
  - `core/user_paths.py:32-81` (`is_effective_root`, `real_user_home`, `os.access(..., effective_ids=True)`) ;
  - `core/database.py:34-37, 56-88` (`pwd`, `_real_user_home`) ;
  - `core/credential_vault.py:70-108, 202, 306` (`win32security`, `os.getuid`) ;
  - `detect/default_creds.py:231-236` (`os.getuid`) ;
  - `sentinel/lifecycle.py:66-126, 147-187` (`ProcessIdentity`, `_private_windows_path`, `_lock_path`, `network_lock`) ;
  - `sentinel/whitelist.py:466-482` (`os.chmod`) ;
  - `sentinel/arp_probe.py:67-110` (`arp_probe` / Scapy) ;
  - `sentinel/baseline.py:191-375` (`_get_gateway_ip`, `_arp_tool_macs`, `_ip_neigh_macs`) ;
  - `sentinel/sentinel_manager.py:406-439` (`_route_output`, `_classify_host`) ;
  - `core/dependencies.py:48-55, 105-111, 168-227` (`ENUM4LINUX_NG_PYTHON`, `_resolve_tool_path`, `check_netlab_dir`).
- **Réponse d'Arena :** `Accepté` (rétablissement D13 Windows, proposition `core/platform.py`, `UNDETERMINED` / `LIMITED`, `pywin32` mentionné pour Admin, monkeypatch `sys.platform`/`os.name`).
- **Verdict indépendant :** **`RÉSOLU PARTIELLEMENT`**
- **Preuve technique :**
  1. Les appels POSIX critiques futurs (`os.geteuid`, `/proc/self/status`, `os.getxattr`, `getcap`, `is_admin`, `supports_arp_raw`) sont bien ciblés pour `core/platform.py` (§4.1, §5.2), et les gardes existantes (`pwd`, `geteuid`, `getuid` dans `default_creds.py:231`) sont vérifiées.
  2. **Défaut 1 (`nmap_env()` §5.5) :** la fonction `nmap_env()` proposée en §5.5 écrit `"PATH": "/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"` et ne préserve ni `%SystemRoot%`, ni `%WINDIR%`, ni `%TEMP%`/`%TMP%`, ni le `PATH` contenant `nmap.exe` et les DLL Npcap sur Windows.
  3. **Défaut 2 (`os.getuid` et `effective_ids`) :** `B-01` demande explicitement de couvrir `os.getuid`, absent de §5.2 (`core/platform.py` liste `euid`, `caps`, `file_caps`, `is_admin`, `supports_arp_raw`). Par ailleurs, `os.access(..., effective_ids=True)` lève `NotImplementedError` sur Windows (d'où la garde en `core/user_paths.py:77-79`).
  4. **Défaut 3 (dépendances Linux-only ignorées sous D13) :**
     - `core/dependencies.py:48-55` code en dur des chemins Linux (`/home/anonymous/enum4linux-ng/...`) et `EXTERNAL_TOOLS = ("nmap", "enum4linux-ng")` fait échouer `environment_ready()` (`netlab doctor` → `exit 1`) sur Windows par défaut ;
     - `sentinel/baseline.py:208, 311, 334` exécute `ip route show`, `arp -n`, `ip -4 neigh` et `_MAC_TOKEN_RE` exige `:` (alors que Windows utilise `arp -a` avec `-` et n'a pas `ip`) ; `sentinel/sentinel_manager.py:409` exécute `ip route get`.
  5. **Défaut 4 (Npcap vs Admin sous Windows) :** sous Windows, sans pilote Npcap, les scans raw Nmap (`-sS`, `-sU`, `-O`, découverte ARP) et Scapy `arp_probe` échouent **même en console Administrateur**, tandis que `-sT` (connect) et `-sn` connect 80/443 restent utilisables sans Npcap ni Admin. La V2 §5.2 traite Admin et Npcap dans deux lignes séparées sans préciser cette dépendance conjointe ni l'impact du mode « Restrict Npcap to Administrators only ».
- **Scénario concret :** Un utilisateur Windows lance `netlab scan` avec `nmap_env()` de la V2 §5.5 : `nmap.exe` n'est pas dans `/usr/bin`, Winsock/Npcap ne trouvent pas `%SystemRoot%\System32`, ou `netlab doctor` sort en code `1` à cause d'`enum4linux-ng` absent.
- **Risque résiduel :** Casse immédiate de l'exécution Nmap et de `doctor` sous Windows malgré la décision D13.
- **Correction ou clarification recommandée :**
  - Adapter `nmap_env()` par plateforme (conserver/assainir `PATH`, `SystemRoot`, `WINDIR`, `PATHEXT`, `TEMP`, `TMP`, `COMSPEC` sur Windows) ;
  - Inclure `os.getuid` dans `core/platform.py` et préciser `effective_ids` conditionnel (`os.access in os.supports_effective_ids`) ;
  - Documenter explicitement l'indisponibilité de Sentinel passif (`ip route` / `arp -n`) sous Windows ou son adaptation via `route`/`arp -a`, ainsi que la règle conjointe Npcap + Admin.

---

### B-02 — Privilèges Scapy et Nmap

- **ID :** `B-02`
- **Section exacte de la V2 :** `§2.1 (F13)`, `§2.2 (C-04)`, `§4.1`, `§5.1`, `§6.3 (PrivilegeProfile)`, `§9.3`, `§9.4`, `§11 (L1, L5)`
- **Fichier(s) et fonction(s) concernés :**
  - `sentinel/arp_probe.py:15-110` (`ArpProbeStatus`, `arp_probe`) ;
  - `sentinel/monitor.py:155-173, 205-223, 352-357` (`check_network`, `_get_arp_mac`) ;
  - `sentinel/baseline.py:348-375, 515, 636` (`_get_arp_mac` passif `arp -n`/`ip neigh`, distinct de `monitor._get_arp_mac`) ;
  - `sentinel/sentinel_manager.py:645-661, 751-771` (`_compute_host_transitions`, `_do_check`).
- **Réponse d'Arena :** `Accepté` (introduction de deux moteurs dans `PrivilegeProfile` : `nmap_mode` / `scapy_mode`, `nmap_effective` / `scapy_effective`).
- **Verdict indépendant :** **`RÉSOLU PARTIELLEMENT`**
- **Preuve technique :**
  1. V2 §5.1 distingue correctement les deux moteurs (Nmap vs Scapy dans `sentinel/arp_probe.py:67-110`).
  2. **Manque 1 (conséquence de D1/D2 sur Sentinel Monitor) :** ni D1 (file caps sur `/usr/bin/nmap`), ni D2 (wrapper sudo pour `nmap`) n'accordent de raw socket au processus Python qui exécute `sentinel/arp_probe.py`. V2 constate qu'un utilisateur peut avoir Nmap privilégié sans Scapy privilégié, mais n'analyse pas les conséquences exactes sur Sentinel Monitor :
     - sous D1/D2, `arp_probe()` continue de renvoyer `ArpProbeStatus.ERROR` (`PermissionError`) ;
     - la détection `mac_change` via `monitor.py:213` (`_get_arp_mac` → `arp_probe`) échoue silencieusement (`current_mac = ""`) ;
     - la récupération d'un hôte manqué par `nmap -sn` (`monitor.py:169-173`) échoue ;
     - `host_not_observed` (`monitor.py:646`) reste protégé (`ERROR != NOT_OBSERVED`, aucune fausse absence), mais un échec de `nmap -sn` (`ping_failed`) combiné à `arp_probe == ERROR` lève `ScanFailedError` (`monitor.py:161-167`) au lieu d'une survie dégradée ;
     - à l'inverse, si `nmap -sn` réussit, `arp_probe == ERROR` ne dégrade pas le cycle (`tests/test_sentinel_arp_probe.py:238-244`), laissant un hôte absent de `nmap -sn` non scanné sans alerte `arp_unavailable`.
  3. **Manque 2 (sécurité Python partagé) :** V2 n'énonce pas l'interdiction formelle d'attribuer `setcap cap_net_raw` au binaire Python système partagé (`/usr/bin/python3.x`), ce qui ouvrirait l'accès raw L2 à tout script Python local.
  4. **Manque 3 (granularité `ArpProbeStatus.ERROR` / `scapy_effective`) :** `arp_probe()` retourne `ERROR` aussi bien pour `ImportError` (Scapy absent), `PermissionError` (privilèges) que `OSError` (« No such device »). V2 §6.3 définit `scapy_effective: bool` sans préciser comment distinguer absence de package, absence de privilèges et erreur d'interface, ni comment `PrivilegeProfile` porte l'état quand Scapy n'est même pas appelé dans un scan pipeline (`tcp_scan`/`udp_scan`).
- **Scénario concret :** L'administrateur configure D1 (`setcap cap_net_raw,cap_net_admin+ep /usr/bin/nmap`). L'utilisateur lance `sentinel start` : `nmap -sn` fait de l'ARP local, `nmap -sS` fonctionne, mais chaque hôte filtré ou silencieux au ping déclenche `arp_probe()` en Python non privilégié → `ArpProbeStatus.ERROR`, désactivant la reprise ARP et la détection `mac_change` sur les hôtes connus.
- **Risque résiduel :** Faux sentiment de complétude de Sentinel Monitor sous D1/D2 alors que le moteur Scapy reste inopérant sans élévation dédiée (hors Python système).
- **Correction ou clarification recommandée :**
  - Inscrire explicitement l'interdiction de `setcap` sur le Python système partagé ;
  - Documenter la matrice des conséquences dans Sentinel Monitor lorsque Nmap est privilégié (D1/D2) et Scapy non privilégié (`mac_change` inactif, reprise ARP inactive, `ScanFailedError` si ping échoue, `host_not_observed` neutralisé) ;
  - Distinguer `Scapy` absent (`ImportError`) vs privilèges manquants vs erreur réseau dans `PrivilegeProfile` et `doctor`.

---

### B-03 — D1, D2 et sécurité des privilèges

- **ID :** `B-03`
- **Section exacte de la V2 :** `§3.3–§3.6`, `§5.3`, `§5.4`, `§5.5`, `§5.6`, `§11 (L0, L7)`, `§14 (#2)`
- **Fichier(s) et fonction(s) concernés :**
  - `core/process_control.py:42-98` (`run_process`, `_run_interruptible`, `_stop_child`) ;
  - `detect/tcp_scan.py:59-63, 425-477` (`PROFILE_FLAGS`, `_run_nmap_tcp`) ;
  - `detect/udp_scan.py:57-61, 167-190` (`PROFILE_FLAGS`, `_run_nmap_udp`) ;
  - `recon/device_fingerprint.py:177, 195-229` (`_run_nmap_ping`, `_run_nmap_os`, `_run_nmap`).
- **Réponse d'Arena :** `Accepté` (rappel `--privileged`/`NMAP_PRIVILEGED` pour D1 ; contrat minimal D2 avec `exec`, `sudo -n`, allowlist d'arguments, groupe de processus).
- **Verdict indépendant :** **`NON RÉSOLU`** (défauts critiques démontrés dans D1 et D2)
- **Preuve technique :**
  - **Sur D1 (`§5.3`) :**
    1. `--privileged` / `NMAP_PRIVILEGED` est correctement décrit comme requis quand `euid != 0` (`man nmap`), et la V2 rappelle que SentinelX n'exécute pas `setcap`. Toutefois, la V2 ne rappelle pas explicitement que `--privileged` / `NMAP_PRIVILEGED` ne **confère** pas de capacités : si les file caps sont absentes ou bloquées par le noyau, passer `NMAP_PRIVILEGED=1` (`nmap_env(privileged=True)` en §5.5) force Nmap à tenter les syscalls raw et à **échouer** au lieu de basculer en connect scan.
    2. **Omission majeure :** la V2 (§5.2–§5.3) ignore totalement **`NoNewPrivs`**, **`CapBnd` (bounding set)**, **`CapInh` (inheritable)** et **`CapAmb` (ambient)**, ainsi que les montages `nosuid`. Sur le poste d'audit lui-même, `/proc/self/status` montre `NoNewPrivs: 1` : dans un environnement avec `NoNewPrivs=1` (sandbox, systemd `NoNewPrivileges=yes`, conteneur), `os.getxattr("/usr/bin/nmap", "security.capability")` voit les file caps sur disque, mais `execve()` les ignore et Nmap reçoit `CapEff = 0`.
    3. Le risque du binaire `/usr/bin/nmap` partagé (`-rwxr-xr-x root:root`) est noté succinctement (« tout utilisateur du binaire peut scanner en raw ») sans mentionner le risque des scripts NSE (`--script`), du spoofing raw ou des ACL/permissions de groupe (`chmod 0750`, groupe dédié) comme mesure d'atténuation système.
  - **Sur D2 (`§5.4`) :**
    1. **Défaut bloquant sur signaux/timeouts (`_stop_child`) :** V2 §5.4 affirme : *« le wrapper doit `exec` Nmap (même PID/groupe) pour que signaux et timeouts atteignent Nmap »*. C'est **techniquement faux sous Linux** : `sudo -n` exécute le wrapper et le Nmap `exec`-é sous **`ruid=0, euid=0, suid=0` (root)**. Un processus parent SentinelX non privilégié (`uid=1000`) **ne peut pas** envoyer `SIGTERM` ni `SIGKILL` à un processus `euid=0` (`kill(2)` retourne `EPERM` / `PermissionError`) — ni via `proc.terminate()`, ni via `os.killpg()`. De plus, Ubuntu/Debian activent fréquemment `Defaults use_pty` dans `sudo`, isolant le pty/session du fils. En cas de timeout (`core/process_control.py:75, 92-98`) ou de `sentinel stop` (`should_stop()`), `_stop_child()` lève `PermissionError` et laisse un **processus Nmap root orphelin** actif sur le réseau !
    2. **Allowlist d'arguments incomplète et cassante :** V2 §5.4 autorise uniquement `-sS`, `-sU`, `-sV`, `-O`, `-sn`, `-Pn`, `-oX -`, `-p`. Elle **oublie** `-T2`, `-T3`, `-T4` (`detect/tcp_scan.py:60-62`, `detect/udp_scan.py:58-60`), `--version-intensity` (`tcp_scan.py:60-62`, `udp_scan.py:58-60`) et `--osscan-guess` (`recon/device_fingerprint.py:195`). Tout scan réel serait rejeté par ce wrapper.
    3. **Grammaire stricte et protections root insuffisamment spécifiées :** V2 ne spécifie pas l'interdiction explicite de `-iL` (lecture arbitraire en root), `-oN/-oG/-oA/-oS` (écriture arbitraire en root), `-oX <fichier>` (seul `-oX -` autorisé), `--script`/`-sC` (exécution Lua en root), `--datadir`, `--proxies`, ni le séparateur `--` + validation stricte IP/CIDR empêchant l'injection d'options via la cible (ex. cible commençant par `-`).
    4. **Protection du wrapper et sudoers :** V2 ne précise pas que le wrapper doit être hors du dépôt/home utilisateur (ex. `/usr/local/libexec/sentinelx-nmap`, propriétaire `root:root`, mode `0755`, répertoires parents non modifiables par l'utilisateur) et accompagné de `Defaults!<wrapper> !setenv, env_reset` dans sudoers.
    5. **Collision de code retour `sudo -n` vs `nmap` :** `sudo -n` retourne `1` quand un mot de passe est requis, ce qui entre en collision avec le code retour `1` de Nmap (ex. hôte down ou avertissement en mode non strict). V2 ne définit pas comment le wrapper/adaptateur les distingue de manière fiable (ex. pré-contrôle ou code retour réservé du wrapper).
- **Scénario concret :** Sous D2, un scan UDP (`timeout=600`) ou Sentinel TCP interrompu par `sentinel stop` atteint `finally: _stop_child(proc)` dans `core/process_control.py:83, 93` ; `proc.terminate()` échoue avec `PermissionError` car le processus enfant (`exec nmap` via `sudo -n`) s'exécute en `euid=0` tandis que Python tourne en `uid=1000`. Le processus `nmap` continue de scanner en root en arrière-plan.
- **Risque résiduel :** Processus root orphelins continuant à émettre des paquets après timeout/`stop`, et rejet de tous les profils SentinelX par une allowlist incomplète.
- **Correction ou clarification recommandée :**
  - Ne pas autoriser D2 tant qu'un mécanisme de terminaison côté root (ex. timeout borné/watchdog ou surveillance fermeture stdin/pipe dans un wrapper root, ou `--host-timeout`) n'est pas spécifié et testé en labo ;
  - Compléter l'allowlist D2 avec `-T2/-T3/-T4`, `--version-intensity <0-9>`, `--osscan-guess`, `--` avant cible validée, interdiction explicite de tout chemin de fichier (`-iL`, `-oN/-oG/-oA/-oS`, `-oX != -`, `--script`, `-sC`), emplacement `root:root` hors workspace ;
  - Ajouter la vérification de `NoNewPrivs`, `CapBnd`, `CapAmb`, `CapInh` pour D1, et rappeler que `--privileged`/`NMAP_PRIVILEGED` ne doit jamais être positionné si les caps effectives ne sont pas acquérables.

---

### B-04 — Comparabilité, enrichissement et baseline

- **ID :** `B-04`
- **Section exacte de la V2 :** `§2.1 (F7, F8, F14)`, `§2.2 (C-06, C-08, C-09, C-10)`, `§6`, `§7`, `§8`, `§10`, `§11 (L1–L4)`, `§12`
- **Fichier(s) et fonction(s) concernés :**
  - `core/database.py:245-259, 282-299, 765-895, 1325-1337, 1383-1424, 1528-1661` (`_create_scan_outcomes_table`, `save_scan_outcome`, `get_scan_outcomes`, `save_baseline_entry`, `sentinel_save_baseline_entry`, `sentinel_replace_baseline`, `sentinel_upsert_baseline_entries`) ;
  - `sentinel/baseline.py:488-716` (`store_recovered_host_baseline`, `learn_baseline`) ;
  - `sentinel/sentinel_manager.py:322-404, 504-628, 716-844` (`_rebuild_transition_state`, `_compute_port_transitions`, `_do_check`) ;
  - `cli.py:943-946, 1546-1760` (`record_outcome`, `_verify_control`, `_run_verify`) ;
  - `tests/test_scan_outcomes.py:60-135`, `tests/test_sentinel_baseline.py:432-438`.
- **Réponse d'Arena :** `Accepté partiellement` (séparation `compare()` / `enrich()`, rangs par protocole, `ObservationOrigin` par port, `ON CONFLICT ... DO UPDATE`).
- **Verdict indépendant :** **`NON RÉSOLU`** (plus **`RÉGRESSION INTRODUITE`** sur `VERIFY`)
- **Preuve technique :**
  1. **Point positif vérifié :** le rang global inter-protocoles de la V1 a bien été supprimé (§8.1) au profit de rangs par protocole (`TCP : tcp_syn(3) > tcp_connect(2)`, `UDP : udp(3)`, `OS : os(3)`, `Découverte : discovery(1)`), et `ObservationOrigin` (§6.3) retire `coverage_rank: int` et ajoute `protocol: str`.
  2. **Contradiction `compare()` / `enrich()` (`§7.1` vs `§7.4`) :**
     - §7.1 déclare `compare(previous, current) -> Comparability` (statuts `COMPARABLE`, `NOT_COMPARABLE`, `INSUFFICIENT`, `UNKNOWN` en §7.3) et `enrich(previous, current, comparability) -> State` (« Fusionne uniquement si `comparability` le permet »).
     - Or en §7.4, **Cas 1** (`Privilégié → non privilégié` : pas de remplacement/downgrade) et **Cas 2/3** (`Connect → SYN` : enrichissement/remplacement autorisé) retournent tous deux le **même statut `NOT_COMPARABLE`** ; de même en **Cas 5**, `Incomplet → complet` et `Complet → incomplet` retournent tous deux `INSUFFICIENT`. Avec la seule valeur `Comparability`, `enrich()` ne peut pas décider si l'opération est un upgrade autorisé ou un downgrade interdit.
  3. **Régression fatale sur `VERIFY` (`§7.2` + `§7.5` + `cli.py:1546-1752`) :**
     - §7.2 inclut `ports demandés` dans `scope_signature` de la clé d'égalité de `compare()`.
     - Or `_verify_control()` (`cli.py:1585, 1590, 1601, 1606, 1619`) lance un scan `SINGLE_PORT` (`ports=str(finding.target_port)`) ou `TARGETED` (`"80,443"`, `"161"`) contre un scan initial `FULL` (`DEFAULT_PORTS`).
     - Comme `scope_signature(initial) != scope_signature(verify)`, `compare()` retourne **toujours `NOT_COMPARABLE`**, et §7.5 impose alors `PARTIAL, jamais « disparu »`. Aucun Finding ne pourrait plus jamais passer à `VERIFIED` ! De plus, §7.5 parle à tort « des autres ports de la baseline » alors que `VERIFY` porte sur les Findings de session (`session_id`), pas sur Sentinel.
  4. **Méconnaissance des vrais points de persistance SQLite et bugs d'`UPSERT` (`§8.3`, `§10.1`) :**
     - Dans `core/database.py:1325-1337`, la table `baseline` a pour unique clé `id TEXT PRIMARY KEY` (remplie par un nouveau `uuid.uuid4()` à chaque insertion). Elle ne possède **aucune contrainte `UNIQUE`** sur `(target_network, gateway_ip, gateway_mac, asset_id)`. L'instruction *« Idem pour `baseline.origin_json` »* avec `ON CONFLICT ... DO UPDATE` (§8.3) lèverait une `sqlite3.OperationalError` en SQLite.
     - La V2 ne mentionne ni **`sentinel_replace_baseline()`** (`core/database.py:1528-1608`, appelée par `learn_baseline()`), ni **`sentinel_upsert_baseline_entries()`** (`core/database.py:1611-1660`, appelée par `store_recovered_host_baseline()`), ni les requêtes `DELETE FROM baseline` + `INSERT INTO baseline` exécutées directement dans **`sentinel/baseline.py:536-549`** (`store_recovered_host_baseline()`). Tous ces chemins font `DELETE` puis `INSERT` d'un nouveau `id`, détruisant `origin_json` s'ils ne sont pas explicitement mis à jour pour préserver/fusionner par port !
     - Dans `scan_outcomes` (§8.3), `ON CONFLICT(target_ip, module) DO UPDATE SET ... context_json = excluded.context_json` **écrase** l'ancien `context_json` par `NULL` si un appel ultérieur passe `context_json=None`. Pour préserver le contexte antérieur en cas d'absence (`None`), il faut `COALESCE(excluded.context_json, scan_outcomes.context_json)`.
  5. **Champs manquants pour `compare()` et cas `ports = []` :**
     - `baseline.origin_json` (§8.4) est un dict indexé par numéro de port ouvert (`{"22": {...}}`). Si un hôte valide a **0 port ouvert** (`ports = []`, contrat vérifié par `tests/test_sentinel_baseline.py:432-438`), `origin_json` vaut `{}` et perd toute provenance (technique, complétude, scan_id).
     - Ni `ObservationOrigin` (§6.3), ni l'exemple `origin_json` (§8.4 — qui omet même `protocol`, `session_id`, `module`) ne stockent `scope_signature` (`requested_ports`, `-Pn`, `-sV`, `-O`, découverte) ni la complétude au niveau hôte nécessaires à `compare()` au cycle Sentinel suivant ou après redémarrage !
  6. **Hôtes absents de `--relearn` (`sentinel/baseline.py:629-698`) :**
     - Dans le code réel, `learn_baseline(force_relearn=True)` ne boucle que sur `active_ips` (`_parse_active_hosts`). Tout hôte de l'ancienne baseline absent de `active_ips` (ex. passage SYN/ARP → connect 80/443) n'est pas mis dans `retained_entries` et est **supprimé** par `sentinel_replace_baseline(..., replace=True)`. La V2 §8.2/§8.3 affirme que les entrées absentes ne sont pas supprimées dans `merge()`, mais ne corrige pas `learn_baseline()`.
  7. **Compteurs de transition et reconstruction après redémarrage (`sentinel_manager.py:322-404`) :**
     - Conformément à la décision A1 (R7), `port_absent_count` et `host_absent_count` ne sont pas restaurés après redémarrage. Toutefois, `_rebuild_transition_state()` reconstruit `state.open_ports` depuis `baseline` puis rejoue `new_port` / `port_not_open` depuis `events` : `NetworkState` ne porte aucune provenance par port, donc un `new_port` ajouté en cours de surveillance perd son `ObservationOrigin` au redémarrage.
  8. **Contradiction sur les contrats de tests existants (`§10.3`) :**
     - §10.3 prétend : *« Les tests T20 et contrats existants doivent passer sans modification. »* Or `tests/test_scan_outcomes.py:71` asserte `assert list(columns) == ["target_ip", "module", "outcome", "open_ports"]` et les lignes 87–120 assertent des dicts exacts à 4 clés retournés par `get_scan_outcomes()`. Ajouter `context_json` à `scan_outcomes` casse directement `test_scan_outcomes.py`.
- **Scénario concret :**
  - *Scénario A (VERIFY) :* un utilisateur audite le port 22 en TCP normal (`DEFAULT_PORTS`, `tcp_connect`), corrige le service, puis lance `netlab verify`. `_verify_control` scanne `-p 22` (`SINGLE_PORT`). `compare()` compare `scope_signature` (`DEFAULT_PORTS` vs `22`) → `NOT_COMPARABLE` → `VERIFY` renvoie `PARTIAL` et refuse de passer le Finding à `VERIFIED`.
  - *Scénario B (Baseline SQLite) :* l'implémenteur suit §8.3 et code `ON CONFLICT(...) DO UPDATE` sur `baseline` → `OperationalError` immédiat ; s'il ne touche qu'à `sentinel_save_baseline_entry`, `learn_baseline()` et `store_recovered_host_baseline()` continuent d'utiliser `sentinel_replace_baseline()` et `sentinel_upsert_baseline_entries()` et écrasent `origin_json`.
- **Risque résiduel :** Rétrogradation silencieuse de `VERIFY`, corruption/perte d'origine sur `baseline` et rupture des suites de tests T20.
- **Correction ou clarification recommandée :**
  - Définir une relation de comparabilité orientée (ex. `IDENTICAL_COMPARABLE`, `UPGRADE_ONLY`, `DOWNGRADE_PROTECTED`, `SCOPE_SUBSET` pour VERIFY, `PROTOCOL_MISMATCH`, `INSUFFICIENT_PREVIOUS`, `INSUFFICIENT_CURRENT`, `UNKNOWN`) ou passer les deux `ObservationOrigin`/`ScanContext` à `enrich()` ;
  - Pour `VERIFY`, fonder la comparabilité sur l'**inclusion** (`verify_ports ⊆ initial_requested_ports`) + technique compatible + `COMPLETE` + état `closed` explicite ;
  - Corriger le SQL `scan_outcomes` avec `COALESCE(excluded.context_json, scan_outcomes.context_json)`, traiter explicitement `sentinel_replace_baseline()`, `sentinel_upsert_baseline_entries()` et `store_recovered_host_baseline()`, et ajouter une métadonnée hôte dans `origin_json` (ex. `{"_host": {...}, "ports": {"22": {...}}}`) pour couvrir `ports=[]` et `scope_signature` ;
  - Trancher via arbitrage propriétaire (#1) entre modification du contrat T20 (`test_scan_outcomes.py`) et table séparée `scan_contexts`.

---

### B-05 — `netlab doctor`

- **ID :** `B-05`
- **Section exacte de la V2 :** `§1 (D4, D5)`, `§2.2 (C-02, C-07, C-11)`, `§5.2`, `§5.5`, `§9`, `§11 (L5)`, `§12`, `§14 (#4, #5, #8)`
- **Fichier(s) et fonction(s) concernés :**
  - `core/dependencies.py:32-44, 90-279, 345-373` (`EXTERNAL_TOOLS`, `OPTIONAL_TOOL_EFFECTS`, `check_external_tool`, `_detect_ng_version`, `_detect_version`, `check_netlab_dir`, `_probe_directory_writable`, `environment_ready`) ;
  - `cli.py:236-289` (`doctor`, `_render_doctor_report`, `_render_optional_tools`) ;
  - `tests/test_dependencies.py:90-96, 146-165, 228-239`, `tests/test_cli_doctor.py`.
- **Réponse d'Arena :** `Accepté` (conservation `enum4linux-ng` `-A/-oJ` et outils optionnels, vérification options Nmap, lecture seule par défaut avec sonde derrière `--write-probe`, `os.access` indicatif, 6 couches, statuts Windows `UNDETERMINED`).
- **Verdict indépendant :** **`RÉSOLU PARTIELLEMENT`**
- **Preuve technique :**
  1. **Points résolus :** conservation d'`enum4linux-ng` (`-A`, `-oJ`), des outils optionnels (`arp`, `ip`, `avahi-browse`), suppression par défaut de `.doctor_write_probe`, caractère purement indicatif de `os.access()`, distinction théorique vs prouvé en §9.6.
  2. **Défaut 1 — Faux positifs de linker et mélange stdout/stderr (`core/dependencies.py:356-373, 150-165`) :** `_detect_version()` et `_detect_ng_version()` utilisent `check=False`, ignorent `result.returncode` et concatènent `stdout + stderr`. Lors d'un échec `ld.so` (ex. `GLIBCXX_3.4.32 not found`, observé dans `SCAN-01-LAB-INVENTORY_Mistral.md`), `returncode != 0` et `stderr` contient `3.4.32` : `_VERSION_PATTERN` renvoie `present=True, version="3.4.32"` ! La V2 §9 ne spécifie ni le contrôle de `returncode == 0`, ni la séparation `stdout`/`stderr`, ni le classement en échec d'exécution (`INDISPONIBLE` / cassé) plutôt qu'en outil présent. *(Note contrat : `tests/test_dependencies.py:148-165` mocke `MagicMock()` sans fixer `returncode = 0`, ce dont l'implémentation devra tenir compte.)*
  3. **Défaut 2 — Vérification des options réelles dans `nmap --help` (§9.1) :** la sortie locale de `nmap --help` (`Nmap 7.94SVN`) formate certaines options groupées par `/`, notamment `-sS/sT/sA/sW/sM` et `-oN/-oX/-oS/-oG`. Une recherche naïve de la sous-chaîne `"-sT"` échoue sur Nmap 7.94SVN ! V2 §9.1 liste `-sT` sans spécifier un parseur de tokens/groupes `/`.
  4. **Défaut 3 — Capabilities Linux incomplètes (§5.2, §9.3) :** V2 vérifie `CapEff` et `os.getxattr` / `getcap`, mais omet `NoNewPrivs`, `CapBnd` et `CapAmb` (alors que `NoNewPrivs=1` rend toute file cap sur Nmap inopérante au lancement).
  5. **Défaut 4 — Lecture seule incomplète dans `check_netlab_dir()` (`core/dependencies.py:190-191`) :** même sans `.doctor_write_probe`, `check_netlab_dir()` exécute `path.mkdir(parents=True, exist_ok=True)`. Si `~/.netlab` (ou `/root/.netlab` sous `sudo`) n'existe pas, `doctor` crée un répertoire sur le disque (`tests/test_dependencies.py:228-238` teste aujourd'hui cette création). V2 §9.2 oublie ce `mkdir()`.
  6. **Défaut 5 — Inspection des fichiers existants incomplète (§9.2–§9.3) :** l'exemple §9.2 inspecte les dossiers parents (`sessions/`, `sentinel/`) et `whitelist`, mais omet `sentinel/control/`, les fichiers `*.db` existants (dont les runs `0600`) et leurs sidecars `-wal`/`-shm`, ainsi que les chemins `cleanup`.
  7. **Défaut 6 — Portée de `Scapy` et `enum4linux-ng` :** V2 §9.4 affiche `ARP ciblé (Scapy)` sans préciser comment `doctor` teste la disponibilité Scapy sans action réseau (`import scapy.all`, `CapEff` Python `cap_net_raw` ou `euid==0`, Npcap sous Windows), et `enum4linux-ng` reste bloquant globalement dans `tests/test_dependencies.py:90-96` tant que l'arbitrage #5 n'est pas tranché.
- **Scénario concret :** Sous un IDE définissant `LD_LIBRARY_PATH`, l'utilisateur lance `netlab doctor`. `_detect_version("/usr/bin/nmap")` obtient `rc=127`, `stdout=""`, `stderr="... GLIBCXX_3.4.32 not found"`. `doctor` affiche `nmap: yes | version: 3.4.32 | ok`, puis échoue sur `-sT` absent littéralement de `--help` ou laisse croire que `nmap` fonctionne.
- **Risque résiduel :** Faux diagnostics verts sur un binaire Nmap cassé, faux négatifs sur `-sT`, écriture silencieuse de répertoire lors d'un `doctor` supposé read-only, et faux `DISPONIBLE` sous `NoNewPrivs=1`.
- **Correction ou clarification recommandée :**
  - Exiger `returncode == 0` et lire `stdout` uniquement pour la version ; classer `rc != 0` avec erreur linker en outil défaillant avec diagnostic `stderr` ;
  - Parser les groupes slashés dans `nmap --help` (`-sS/sT/...`) ;
  - Ajouter `NoNewPrivs`, `CapBnd`, `CapAmb`, `CapInh` + inspection des fichiers `*.db`, `-wal`/`-shm`, `control/` et `cleanup` ;
  - Soumettre à l'arbitrage #4 la suppression de `mkdir()` par défaut dans `check_netlab_dir()`.

---

### M-01 — Chemins et ownership

- **ID :** `M-01`
- **Section exacte de la V2 :** `§2.1 (F4, F5, F6)`, `§5.5`, `§5.7`, `§9.2`, `§9.3`, `§14 (#3)` (absent de `§11 Lots`)
- **Fichier(s) et fonction(s) concernés :**
  - `core/database.py:56-88, 131, 1237, 1820, 1874, 2274` (`_real_user_home`, `get_db_path`, `get_sentinel_db_path`, `list_sentinel_network_ids`, `reserve_sentinel_session_file`) ;
  - `core/user_paths.py:44-81` (`real_user_home`) ;
  - `core/dependencies.py:174` (`netlab_home_path`) ;
  - `sentinel/whitelist.py:50` (`WHITELIST_PATH = Path.home() / ...` évalué à l'import) ;
  - `sentinel/lifecycle.py:164-198` (`_lock_path`, `network_lock` : `0700`/`0600`) ;
  - `cli.py:2274` (`report_generate` `Path.home()`), `cleanup/artifact_detector.py:128, 146`, `cleanup/restore.py:181, 193`.
- **Réponse d'Arena :** `Accepté partiellement` (politique root proposée en §5.7, détection `doctor` en §9.3, arbitrage §14).
- **Verdict indépendant :** **`NON RÉSOLU`**
- **Preuve technique :**
  1. **Aucun plan d'unification des chemins :** contrairement à ce qu'affirme la matrice Arena (*« V2 propose une politique centralisée »*), la V2 ne définit **aucun résolveur unifié** et ne prévoit **aucun lot dans §11 (`L0–L8`)** pour remplacer `Path.home()` dans `core/dependencies.py:174`, `sentinel/whitelist.py:50` (constante de module évaluée à l'import !), `cli.py:2274`, `cleanup/artifact_detector.py:128, 146` et `cleanup/restore.py:181, 193` ! Pire, `nmap_env()` en V2 §5.5 utilise lui-même `Path.home()`.
  2. **Validation `SUDO_USER` / `SUDO_UID` absente :** dans `core/database.py:64-88`, `_real_user_home()` ne vérifie pas `os.geteuid() == 0` avant de lire `SUDO_USER`/`SUDO_UID` (un utilisateur normal avec une variable `SUDO_USER` résiduelle/forgée redirigerait le chemin), et ne rejette pas `SUDO_USER == "root"` ou `SUDO_UID == "0"` (qui résout silencieusement vers `/root`, contournant la politique root direct de §5.7 !). Par ailleurs, `core/user_paths.py` (`real_user_home()`, basé sur `euid` uniquement) et `core/database.py` (`_real_user_home()`, basé sur `SUDO_USER`/`SUDO_UID`) coexistent avec deux sémantiques distinctes (réserve DEC-05 non résolue).
  3. **Scénario root puis utilisateur non traité :**
     - `reserve_sentinel_session_file()` (`core/database.py:1874`) crée les bases `sentinel-run-*.db` en **`0o600`** : créées sous `sudo`, elles deviennent illisibles par l'utilisateur normal (`sentinel findings list` échoue) ;
     - `sentinel/lifecycle.py:167-187` crée `sentinel/control/` en **`0o700`** et `<network_id>.lock` en **`0o600`** : créés sous `sudo`, ils bloquent ensuite `sentinel start`, `sentinel status` et `sentinel stop` pour l'utilisateur normal (`PermissionError`) ;
     - les bases SQLite (`<session>.db`, `<network_id>.db`) et leurs sidecars **`-wal` / `-shm`** créés par root appartiennent à root (`0644`) : l'utilisateur normal ne peut plus écrire (`sentinel stop` appelle `sentinel_control_request_stop` en `mode=rw` qui échoue, et l'ouverture `?mode=ro` sur une base WAL sans `-shm` échoue ou bloque). La V2 n'adresse ni la détection préalable de ces fichiers root-owned avant écriture/stop, ni le refus explicite sans corruption, ni la stratégie pour `sentinel stop`.
- **Scénario concret :** Un utilisateur lance `sudo -E python cli.py sentinel start ...`, puis arrête ou relance en utilisateur normal `sentinel stop` / `sentinel start`. `sentinel/control/` est `0700 root:root`, `<network_id>.db` et `-wal`/`-shm` sont `root:root`, et `sentinel-run-*.db` est `0600 root:root`. Toutes les opérations normales échouent en `PermissionError`.
- **Risque résiduel :** Split-brain persistant entre `/root/.netlab` et `/home/<user>/.netlab` et blocage complet de Sentinel Monitor / cleanup / rapports après une seule invocation sous `sudo`.
- **Correction ou clarification recommandée :**
  - Ajouter un lot dédié (ou étendre L0) pour unifier les résolveurs hors `credentials` (et conserver l'isolation stricte de `core/user_paths.py` pour DEC-05) en remplaçant `WHITELIST_PATH` statique par une fonction ;
  - Durcir `_real_user_home()` : n'exploiter `SUDO_USER`/`SUDO_UID` que si `euid == 0`, refuser `SUDO_USER=root`/`SUDO_UID=0` (traiter comme root direct), et valider la cohérence `SUDO_USER` ↔ `SUDO_UID` ;
  - Définir le comportement face aux fichiers/dossiers/sidecars WAL/SHM root-owned détectés avant ouverture et lors de `sentinel stop`.

---

### M-02 — Complétude UDP

- **ID :** `M-02`
- **Section exacte de la V2 :** `§2.2 (C-03)`, `§2.3`, `§6.4`, `§6.5`, `§6.6`, `§11 (L1)`, `§12`, `§13 (R5)`
- **Fichier(s) et fonction(s) concernés :** `detect/udp_scan.py:80-269` (`udp_scan`, `_run_nmap_udp`, `_parse_udp_xml`), `detect/tcp_scan.py:487-633` (`_check_tcp_xml`, `_parse_host_tcp_states`, référence de comparaison), `/usr/share/nmap/nmap.dtd`.
- **Réponse d'Arena :** `Accepté` (gate à 7 conditions en §6.6 ; implémentation du gate déléguée à `SCAN-01` ; TOOL-01 ne marque jamais `COMPLETE` sans lui).
- **Verdict indépendant :** **`RÉSOLU PARTIELLEMENT`**
- **Preuve technique :**
  1. Le principe est sain : `detect/udp_scan.py` ne possédant aujourd'hui aucune validation de complétude (seul `ET.fromstring` est appelé en `:137`), V2 §6.6 interdit explicitement `Completeness.COMPLETE` sans gate complet et attribue l'implémentation du gate à `SCAN-01` (sans déclarer complète par anticipation une fonctionnalité non couverte par le parseur actuel).
  2. **Imperfections techniques dans les 7 conditions (§6.6) :**
     - **Condition 3 (`adresse = cible`) :** `udp_scan(target, ...)` accepte un **hostname** (`detect/udp_scan.py:88, 210`). Dans le XML Nmap, `<address addr="..." addrtype="ipv4"/>` contient l'IP résolue, pas le hostname textuel ; une égalité stricte `addr == target` rejetterait tout scan UDP par nom d'hôte (raison pour laquelle `_check_tcp_xml` en `tcp_scan.py:587-598` ne l'exige pas, contrairement à `parse_sentinel_open_ports` qui ne reçoit que des IP).
     - **Condition 6 (`<extraports>` avec `count`/`reasons`) :** selon `/usr/share/nmap/nmap.dtd:188-200`, `extrareasons` est facultatif (`(extrareasons)*`) et son attribut `ports` est `#IMPLIED`. Les 7 conditions doivent préciser qu'un `<extraports state="..." count="N">` sans attribut `ports` sur chaque `<extrareasons>` reste valide pour la somme totale (comme `_recorded_port_states` en `tcp_scan.py:533-547`), tandis qu'un `<extraports>` avec `open` ne doit jamais produire d'état `OPEN`.
     - **Conséquence opérationnelle :** `SCAN-01` étant positionné en fin de séquence après `A2-02` (`MASTER-REFERENCE.md` §6.5), jusqu'à l'implémentation de `SCAN-01`, **100 % des scans UDP** sous TOOL-01 recevront `INCOMPLETE` (ou `UNDETERMINED`) et donc `INSUFFICIENT` lors de toute comparaison / `VERIFY`.
- **Scénario concret :** Un utilisateur lance `netlab scan --target myserver.local` ; le scan UDP réussit avec `<address addr="192.168.1.50"/>`, ou avec `<extraports state="open|filtered" count="17">` sans `ports="..."` dans `<extrareasons>`. Une implémentation littérale des conditions 3 et 6 rejetterait ce XML comme incomplet.
- **Risque résiduel :** Faux rejets sur cibles par hostname ou sur `<extraports>` standard Nmap lors de l'implémentation dans `SCAN-01`, et blocage temporaire de la comparabilité/`VERIFY` UDP tant que `SCAN-01` n'est pas livré.
- **Correction ou clarification recommandée :**
  - Remplacer `adresse = cible` par une correspondance IP ou résolution cohérente (ou aligner sur `_check_tcp_xml` pour le pipeline, et IP stricte pour Sentinel) ;
  - Clarifier la condition 6 conformément à `nmap.dtd` (`<port>` + `<extraports/@count>` totalisant exactement `numservices` sans doublon).

---

### M-03 — Techniques effectives

- **ID :** `M-03`
- **Section exacte de la V2 :** `§5.6`, `§6.2`, `§6.3`, `§6.4`, `§6.5`, `§11 (L1)`, `§12`
- **Fichier(s) et fonction(s) concernés :**
  - `detect/tcp_scan.py:343-477` (`tcp_scan`, `_run_nmap_tcp`, `_run_nmap_tcp_strict`) ;
  - `detect/udp_scan.py:130-190` (`udp_scan`, `_run_nmap_udp`) ;
  - `recon/device_fingerprint.py:130-260` (`fingerprint`, `_run_nmap_ping`, `_run_nmap_os`, `_run_nmap`, `_parse_active_hosts`).
- **Réponse d'Arena :** `Accepté` (dérivation depuis `scaninfo type`, rc, XML ; `-sn` avec `arp_used=None` ; `TIMEOUT` / `CANCELLED` / `FAILED` explicites).
- **Verdict indépendant :** **`RÉSOLU PARTIELLEMENT`**
- **Preuve technique :**
  1. V2 §6.4 corrige la V1 : la technique effective ne dérive plus du nom de `profile`, TCP lit `scaninfo type` (`syn`/`connect`), `-sn` ne devine pas `discovery_arp` (`arp_used=None`), et timeout/interruption/rc≠0 sont mappés à `TIMEOUT`/`CANCELLED`/`FAILED`.
  2. **Incohérence d'énumérations (§6.2 vs §6.4) :** §6.4 écrit `effective_technique = UNKNOWN` et `completeness = INCOMPLETE/UNDETERMINED`, alors que ni `UNKNOWN` dans `Technique`, ni `UNDETERMINED` dans `Completeness` n'existent dans les enums de §6.2 !
  3. **Omission sur `TimeoutExpired` et `ScanInterrupted` dans le code réel :** `_run_nmap_tcp` (`detect/tcp_scan.py:439, 466`), `_run_nmap_udp` (`detect/udp_scan.py:185`) et `_run_nmap` (`recon/device_fingerprint.py:224`) capturent `TimeoutExpired` et retournent `None` (converti ensuite en `TcpScanFailed`/`UdpScanFailed`/`DiscoveryFailed` indifférencié d'un `rc != 0`). De plus, `detect/udp_scan.py:170` appelle `subprocess.run` directement (pas `run_process`), donc sans `ScanInterrupted`. L1 devra modifier ces retours internes pour remonter la cause réelle (`TIMEOUT`, `FAILED`, `CANCELLED`).
  4. **Cas limites manquants dans §6.4 :**
     - **Aucun hôte répondant :** pour `-sn`, `rc == 0` avec `<hosts up="0"/>` est un scan `COMPLETE` à 0 hôte (`discover_status="EMPTY"` dans `cli.py:970`), distinct d'une absence de XML ou d'un XML partiel ; pour `tcp_scan`, un hôte `down` lève `TcpScanFailed` (`FAILED`), et pour Sentinel monitor `parse_sentinel_open_ports` retourne `None` (`INCOMPLETE`).
     - **`-O` refusé vs `-O` sans correspondance :** `_run_nmap_os` (`recon/device_fingerprint.py:195-220`) retourne `None` sur `rc != 0` (échec privilège/timeout) alors que `_has_os_match` retourne `False` sur `rc == 0` sans empreinte. §6.4 regroupe les deux sous « `-O` demandé, aucun `<os>` » sans distinguer `os_unavailable` (`FAILED`/`UNAVAILABLE`) d'un échec de fingerprint sur hôte joignable (`COMPLETE`, `os_succeeded=False`).
     - **Découverte `-sn` avec `<status reason="arp-response"/>` :** bien que le XML global ne garantisse pas `arp_used` quand 0 hôte répond ou en l'absence de `scaninfo`, la présence de `reason="arp-response"` sur un `<host>` atteste positivement qu'ARP a été utilisé (`arp_used=True`).
- **Scénario concret :** Un scan TCP timeout après 300 s dans `_run_nmap_tcp_strict()` : la fonction attrape `TimeoutExpired` et renvoie `None`, indiscernable d'un échec `rc=1` ou d'un binaire manquant, empêchant l'appelant de produire `Completeness.TIMEOUT` sans adaptation du contrat interne.
- **Risque résiduel :** Erreurs d'implémentation liées aux valeurs d'enum manquantes et perte de distinction `TIMEOUT` vs `FAILED` vs `EMPTY`.
- **Correction ou clarification recommandée :**
  - Ajouter `UNKNOWN` (ou `UNDETERMINED`) aux enums `Technique` et `Completeness` (ou aligner §6.4 sur les enums exacts de §6.2) ;
  - Spécifier un résultat structuré interne (ex. `RawNmapResult`) pour préserver `returncode`, `timed_out`, `cancelled`, `stdout`, `stderr` entre `_run_nmap_*` et le constructeur de `ScanContext` ;
  - Distinguer explicitement « 0 hôte up (`COMPLETE` pour `-sn` / `FAILED` pour TCP pipeline) », « XML absent (`FAILED`) », « XML partiel (`INCOMPLETE`) » et « `-O` `rc != 0` vs `rc == 0` sans match ».

---

### M-04 — `SENTINEL-NETID-01`

- **ID :** `M-04`
- **Section exacte de la V2 :** `§1 (D11, D12, D14)`, `§4.3`, `§5.8`, `§6.1`, `§6.3`, `§6.7`, `§11 (L8)`, `§13`
- **Fichier(s) et fonction(s) concernés :**
  - `sentinel/baseline.py:58-79, 116-188, 308-375` (`compute_network_id`, `NetworkIdentity`, `detect_network_identity`, `_get_arp_mac`) ;
  - `sentinel/sentinel_manager.py:138-166, 221-263` (`start`, `_start_owned`) ;
  - `core/database.py:1222-1249, 1312-1359, 1833-1854` (`get_sentinel_db_path`, `init_sentinel_db`, `sentinel_has_conflicting_baseline`).
- **Réponse d'Arena :** `Accepté` (intégration des règles D14, interface `IdentityResolution` en §5.8 avant toute écriture, aucune réutilisation sur CIDR+IP seul, `L8` explicitement hors périmètre TOOL-01).
- **Verdict indépendant :** **`CONFIRMÉ RÉSOLU`** *(avec réserve mineure de périmètre sur `ScanContext.identity_status` — voir Mod-02)*
- **Preuve technique :**
  Vérifié contre `docs/MASTER-REFERENCE.md` §6.3 (ligne 194) et `docs/IMPLEMENTATION-TRACKING.md` (lignes 617–666) :
  - `UNKNOWN` ≠ `CHANGED` : respecté (§1 D14, §5.8 `IdentityStatus`) ;
  - aucune réutilisation sur le seul couple `(CIDR, gateway_ip)` et aucune sélection arbitraire du dernier ID : interdit explicitement (§5.8) ;
  - identité ambiguë reste bloquante (`AMBIGUOUS` / `UNKNOWN`) sans création de baseline (§5.8, §6.7) ;
  - résolution exécutée **avant** `network_lock`, création de base, réservation de session et baseline (§5.8, corrigeant l'ordre actuel de `sentinel/sentinel_manager.py:140-166`) ;
  - aucune migration ni suppression des anciennes DB (§1 D14, §5.8) ;
  - aucun privilège dans le hash `network_id` (§1 D12, §5.8, §6.1) ;
  - aucune dépendance technique bloquante sur TOOL-01 (`L8` est explicitement marqué hors périmètre TOOL-01 en §11).
  - *Note mineure :* la V2 sépare `IdentityStatus.UNKNOWN` et `IdentityStatus.AMBIGUOUS` alors que le ticket canonique et `DEEPSEEK-DESIGN.md` regroupent conceptuellement les deux sous `UNKNOWN` (les deux bloquant de la même façon les écritures, c'est cohérent sous réserve d'alignement au moment de `SENTINEL-NETID-01`), et le champ `identity_status` sur `ScanContext` doit rester `None` pour le scanner (`Mod-02`).
- **Scénario concret :** Lors d'un `sentinel start` avec cache ARP vide, `IdentityResolution` retourne `UNKNOWN` ou `AMBIGUOUS` en amont de `network_lock()` et `init_sentinel_db()` : aucune base `<hash-du-vide>.db`, aucun verrou et aucune baseline ne sont créés.
- **Risque résiduel :** Faible côté spécification TOOL-01 (la logique réelle de correspondance fiable reste à concevoir dans le ticket dédié `SENTINEL-NETID-01`).
- **Correction ou clarification recommandée :** Préciser que `identity_status` reste `None` (non calculé) pour tous les modules du scanner d'audit (`tcp_scan`, `udp_scan`, `device_fingerprint`, `verify`).

---

### M-05 — `LD_LIBRARY_PATH` et environnement des sous-processus

- **ID :** `M-05`
- **Section exacte de la V2 :** `§2.2 (C-01)`, `§3.2`, `§5.4`, `§5.5`, `§11 (L0)`, `§12`
- **Fichier(s) et fonction(s) concernés :**
  - `core/process_control.py:54-67` (`run_process`, `_run_interruptible`) ;
  - `core/dependencies.py:151, 357` (`_detect_ng_version`, `_detect_version`) ;
  - `detect/smb_enum.py:229` (`_run_enum4linux_ng`) ;
  - `detect/udp_scan.py:170` (`_run_nmap_udp`) ;
  - `sentinel/baseline.py:208, 232, 279, 311, 334`, `sentinel/sentinel_manager.py:409`.
- **Réponse d'Arena :** `Accepté` (requalification `LD_LIBRARY_PATH` comme symptôme d'une résolution `libstdc++`/`GLIBCXX` héritée ; fonction `nmap_env()` en §5.5).
- **Verdict indépendant :** **`RÉSOLU PARTIELLEMENT`** *(avec régression Windows dans le pseudo-code de §5.5)*
- **Preuve technique :**
  1. Le diagnostic initial est correctement corrigé en §2.2 C-01 (conforme à `SCAN-01-HOST-READINESS.md` C-002 et `SCAN-01-LAB-INVENTORY_Mistral.md:38` sur `GLIBCXX`).
  2. **Défaut 1 (casse Windows + chemins personnalisés) :** le code `nmap_env()` proposé en §5.5 fixe `"PATH": "/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"`. Sous Windows (`D13`), ce `PATH` POSIX casse la résolution de `nmap.exe` et des DLL système (`SystemRoot\System32`, Npcap) ; même sous Linux, cela casse les installations Nmap hors `/usr` (ex. `/opt`, Nix, `PATH` de tests unitaires `fake_nmap`).
  3. **Défaut 2 (`HOME` et `LC_ALL`) :** `nmap_env()` utilise `Path.home()` (qui vaut `/root` sous `sudo`, contrairement à M-01) et fixe `LC_ALL=C.UTF-8` sans mécanisme de repli effectif vers `"C"` si la locale `C.UTF-8` est absente.
  4. **Défaut 3 (couverture partielle des sous-processus) :** `detect/smb_enum.py:229` (`enum4linux-ng` dans son propre venv) et `core/dependencies.py` (`nmap --version`, `enum4linux-ng --help`) ainsi que `ip`/`arp` ne sont pas explicitement rattachés à cette politique d'environnement contrôlé (alors que `PYTHONPATH`/`PYTHONHOME`/`LD_LIBRARY_PATH` hérités d'un IDE ou conda peuvent casser `enum4linux-ng` tout autant que `nmap`).
  5. **Défaut 4 (`sudo`) :** sous D2, le wrapper root doit réinitialiser son propre environnement en interne (sans compter sur `Defaults env_reset` de sudo), car `sudo` ne transmet pas `nmap_env()` tel quel.
- **Scénario concret :** Sous Windows, `nmap_env()` remplace le `PATH` système par `/usr/local/sbin:...` et supprime `SystemRoot`/`WINDIR`/`TEMP` : `subprocess.run(["nmap", ...], env=nmap_env())` lève `FileNotFoundError` même si `nmap.exe` est installé dans `C:\Program Files (x86)\Nmap`.
- **Risque résiduel :** Rupture de compatibilité Windows et d'environnements Linux non standard si `nmap_env()` est copié tel quel.
- **Correction ou clarification recommandée :**
  - Construire une fonction `subprocess_env()` multi-plateforme : sur Linux, filtrer `os.environ` par allowlist (`PATH` sanitaire préservant les répertoires sûrs ou le répertoire du binaire résolu par `shutil.which`, `HOME` issu du résolveur unifié, `TMPDIR`, `LC_ALL="C"` ou `"C.UTF-8"` vérifié) et exclure `LD_LIBRARY_PATH`, `LD_PRELOAD`, `PYTHONPATH`, `PYTHONHOME`, `SUDO_*`, `NMAP_PRIVILEGED` (sauf D1 validé) ; sur Windows, conserver `SystemRoot`, `WINDIR`, `SystemDrive`, `COMSPEC`, `PATHEXT`, `TEMP`, `TMP`, `USERPROFILE`, `PATH` ;
  - Appliquer la même hygiène à `core/dependencies.py` et `detect/smb_enum.py`.

---

### Mod-01 — Volume des données de ports

- **ID :** `Mod-01`
- **Section exacte de la V2 :** `§6.3 (ScanCoverage)`, `§8.4 (baseline.origin_json)`, `§10.1`, `Matrix §0 & §3`
- **Fichier(s) et fonction(s) concernés :** `sentinel/baseline.py:92` (`SENTINEL_TCP_PORTS`), `detect/tcp_scan.py:56, 733-751` (`DEFAULT_PORTS`, `_expand_port_spec`), `core/database.py` (`scan_outcomes`, `baseline`, `events`).
- **Réponse d'Arena :** `Non évaluable` (source antérieure absente du workspace ; reprise V2.1 promise).
- **Verdict indépendant :** **`NON RÉSOLU`**
- **Preuve technique :**
  1. `ScanCoverage` en V2 §6.3 conserve exactement le modèle V1 :
     ```python
     requested_ports: tuple[int, ...] | None
     attributed_ports: tuple[int, ...] | None
     ```
     (seul le nom `scanned_ports` a été renommé en `attributed_ports`).
  2. **Évaluation quantitative du volume JSON (UTF-8 compact `separators=(",", ":")`) :**
     - **1 030 ports TCP de Sentinel** (`1-1024,1433,3306,3389,5432,8080,8443`, soit 1 030 entiers) : une liste JSON `[1,2,...,8443]` pèse **`~4 044` octets** (soit **`~8,1 Ko`** par `ScanContext` avec les deux champs `requested_ports` + `attributed_ports`, et `~10,1 Ko` avec `json.dumps` par défaut). Sur 20 hôtes × 100 événements, cela représente ~16–20 Mo pour une information redondante.
     - **Scan complet de 65 535 ports** (`1-65535`) : une liste `[1,2,...,65535]` pèse **`382 105` octets (~373 Ko)** (`9×2 + 90×3 + 900×4 + 9000×5 + 55536×6 + 1`). Les deux listes ensemble pèsent **`764 210` octets (~746 Ko)** par ligne `scan_outcomes.context_json` (et **~895 Ko** sans `separators` compacts). Un scan `/24` de 10 machines sur `1-65535` gonflerait la base de session de **~7,6 à 9 Mo** rien que pour ces deux tableaux !
     - **`baseline.origin_json` par port (§8.4) :** à ~170 octets par port ouvert, le volume reste faible (~1–3,5 Ko) pour un hôte normal (5–20 ports ouverts), mais exploserait (~11 Mo par ligne) face à un tarpit/pare-feu déclarant 65 535 ports `open` (même si `baseline.ports` stocke déjà `[...]`, répéter un objet JSON complet par port multiplie le facteur par ~30).
  3. **Représentation compacte :** une spécification canonique de plages normalisées triées et fusionnées (ex. `"1-1024,1433,3306,3389,5432,8080,8443"` = **38 octets**, `"1-65535"` = **7 octets**) réduit le volume par un facteur **200× à 100 000×**, reste directement dérivable en `frozenset` via `_expand_port_spec()` (`detect/tcp_scan.py:733`), et sert directement de signature canonique pour `scope_signature`. Pour `origin_json`, si tous les ports d'un hôte partagent la même origine (cas nominal), un regroupement ou une référence vers une origine hôte évite la duplication N fois.
- **Scénario concret :** Un utilisateur lance `netlab scan` avec `1-65535` sur 15 hôtes d'un labo : SQLite écrit ~11,5 Mo de listes d'entiers JSON redondantes dans `scan_outcomes.context_json`, ralentissant la sérialisation, les transactions WAL et la lecture des rapports.
- **Risque résiduel :** Gonflement massif des bases SQLite et lenteur JSON/WAL sur scans larges (`1-65535`) ou sur historiques Sentinel répétés.
- **Correction ou clarification recommandée :** Remplacer `tuple[int, ...]` dans la sérialisation `ScanCoverage` par une chaîne ou liste de plages canoniques normalisées (ex. `port_spec: str`, `"1-1024,1433,3306,3389,5432,8080,8443"`, `"1-65535"`), et dédupliquer `origin_json` par origine unique référencée ou niveau hôte par défaut.

---

### Mod-02 — Séparation `session_id` / `network_id`

- **ID :** `Mod-02`
- **Section exacte de la V2 :** `§1 (D12)`, `§2.1 (F12)`, `§5.8`, `§6.1`, `§6.3`, `§6.7`, `§7.5`, `§8.3`, `§8.4`, `§10.1`, `Matrix §3`
- **Fichier(s) et fonction(s) concernés :**
  - `docs/MASTER-REFERENCE.md:52-59` (`session_id ≠ network_id`) ;
  - `sentinel/baseline.py:488-716` (`store_recovered_host_baseline`, `learn_baseline` : prennent `network_id`, **aucun `session_id`**) ;
  - `sentinel/monitor.py:116-123` (`check_network` : reçoit `session_id` et `identity`) ;
  - `sentinel/sentinel_manager.py:123-166` (`start` sépare `network_id`, `run_session_id`, `identity`) ;
  - `core/database.py:245, 847, 1325, 1528, 1611` (deux tables `baseline` distinctes : session DB vs Sentinel DB).
- **Réponse d'Arena :** `Non évaluable` (source antérieure absente ; reprise V2.1 promise).
- **Verdict indépendant :** **`NON RÉSOLU`**
- **Preuve technique :**
  1. **Obligation erronée de `session_id` et absence de `network_id` dans `ScanContext` et `ObservationOrigin` (§6.3) :**
     - `ScanContext` déclare `session_id: str` (non optionnel) et ne possède aucun champ `network_id: str | None`.
     - Or `learn_baseline(target_network, network_id, identity, force_relearn=False)` (`sentinel/baseline.py:565-570`) et `store_recovered_host_baseline(network_id, identity, ...)` (`:488-495`) opèrent **exclusivement dans la DB Sentinel (`~/.netlab/sentinel/<network_id>.db`)** et **ne reçoivent pas `session_id`**.
     - `ObservationOrigin` en §6.3 exige aussi `session_id: str` sans `network_id`, alors qu'il est destiné à `baseline.origin_json` dans la DB Sentinel !
  2. **Champ `identity_status` imposé au modèle partagé du scanner (§6.3) :**
     - `ScanContext` (qui couvre `tcp_scan | udp_scan | device_fingerprint | ...`) inclut `identity_status: str | None # métadonnée NETID`.
     - Le scanner d'audit (`netlab scan`, `tcp_scan`, `udp_scan`, `device_fingerprint`, `verify`) n'utilise jamais `NetworkIdentity` ni `network_id` (`MASTER-REFERENCE.md:52-59, 194`). La V2 ne précise pas que `identity_status` (et `network_id`) doivent être strictement `None` et jamais calculés pour les modules du scanner.
  3. **Confusion résiduelle entre espaces session et Sentinel :**
     - §7.5 (`VERIFY`, qui traite uniquement les sessions d'audit `session_id`) mentionne « les autres ports de la **baseline** » ;
     - §8.3 et §10.1 ne distinguent pas la table `baseline` inutilisée des DB de sessions (`core/database.py:245, 847`) de la vraie table `baseline` des DB Sentinel (`core/database.py:1325`).
- **Scénario concret :** Lors de l'implémentation de `L1`/`L4`, `learn_baseline()` veut construire un `ScanContext` et un `ObservationOrigin` pour chaque hôte appris, mais ne dispose que de `network_id` (pas de `run_session_id`), provoquant une erreur de signature ou l'invention d'un `session_id` factice.
- **Risque résiduel :** Couplage artificiel entre DB de session et DB Sentinel ou ajout de appels `detect_network_identity()` inutiles dans le scanner.
- **Correction ou clarification recommandée :**
  - Rendre `session_id: Optional[str] = None` et `network_id: Optional[str] = None` dans `ScanContext` et `ObservationOrigin`, avec invariant explicite : les modules scanner renseignent `session_id` (`network_id=None`, `identity_status=None`) ; `learn_baseline` / `monitor` renseignent `network_id` (`run_session_id` optionnel si disponible) ;
  - Corriger les mentions « baseline » dans §7.5 (`VERIFY`) et préciser que seule la table `baseline` des DB Sentinel (`~/.netlab/sentinel/<network_id>.db`) est concernée.

---

### Mod-03 — Privilèges ambiants et couverture des modules

- **ID :** `Mod-03`
- **Section exacte de la V2 :** `§5.1`, `§5.2`, `§5.3`, `§9.1`, `§9.3`, `§9.4`, `Matrix §3`
- **Fichier(s) et fonction(s) concernés :**
  - `core/dependencies.py:32-55, 230-253` (`EXTERNAL_TOOLS`, `OPTIONAL_TOOL_EFFECTS`) ;
  - `sentinel/arp_probe.py:67-110` (`arp_probe`) ;
  - `detect/smb_enum.py` (`run_smb_enum`), `detect/default_creds.py` (`FTP/SNMP/SSH/SMB`), `recon/dns_enum.py`, `recon/passive_recon.py`.
- **Réponse d'Arena :** `Non évaluable` (source antérieure absente ; reprise V2.1 promise).
- **Verdict indépendant :** **`RÉSOLU PARTIELLEMENT`**
- **Preuve technique :**
  1. **Omission de `NoNewPrivs`, `CapAmb`, `CapBnd`, `CapInh` (§5.2) :** la V2 ne lit que `CapEff` dans `/proc/self/status` et les file caps de Nmap (`os.getxattr` / `getcap`). Elle ignore :
     - `NoNewPrivs` (observé à `1` sur l'environnement d'audit, bloquant toute file cap D1 et `sudo` D2) ;
     - `CapBnd` (pouvant bloquer `cap_net_raw` même si `setcap` est présent sur Nmap) ;
     - `CapAmb` (si `CapAmb` porte `cap_net_raw` — ex. `AmbientCapabilities=CAP_NET_RAW` sous systemd —, *à la fois* Nmap sans file caps et Python/Scapy héritent de `cap_net_raw` dans `CapEff` !).
  2. **Omission de `ping_group_range` :** contrairement à l'audit parent (`TOOL-01-PRIVILEGE-LAUNCH-AUDIT.md` §4.1, `net.ipv4.ping_group_range = "1 0"`), la V2 ne mentionne plus `ping_group_range` pour la disponibilité des sockets ICMP non privilégiés (`IPPROTO_ICMP` dgram), utile au diagnostic de découverte (tout en rappelant que Nmap `-sn` non privilégié utilise `connect()` 80/443 selon `man nmap`).
  3. **Exigences Scapy (§5.1, §9.4) :** V2 n'explicite pas comment vérifier la disponibilité réelle de Scapy sans trafic réseau (importabilité de `scapy.all`, présence de `cap_net_raw` dans le `CapEff` Python — souvent différent de Nmap — ou `euid == 0` sous Linux ; présence Npcap + accès driver sous Windows ; jamais `setcap` sur Python système).
  4. **Modules non-Nmap incomplets :** V2 réintègre `enum4linux-ng` (`smb_enum`), mais omet `default_creds` (FTP `ftplib`, SNMP UDP socket, SSH `paramiko`, SMB `smbprotocol`), `dns_enum` (`dnspython`) et `passive_recon` dans le tableau de couverture de `doctor` (§9.4). Aucun de ces modules ne requiert de privilèges raw ; l'utilisateur doit savoir qu'ils restent pleinement `DISPONIBLE` même sans droits raw.
- **Scénario concret :** Un service systemd lance SentinelX avec `NoNewPrivileges=yes` et `/usr/bin/nmap` doté de `cap_net_raw+ep` : la V2 lit `CapEff=0` sur Python, détecte `security.capability` sur Nmap, et conclut à tort que D1 est prêt alors que `NoNewPrivs=1` bloque Nmap au lancement. Inversement, avec `AmbientCapabilities=CAP_NET_RAW`, `CapEff` et `CapAmb` rendent Scapy et Nmap capables sans `setcap` sur `/usr/bin/nmap`.
- **Risque résiduel :** Faux diagnostics `DISPONIBLE`/`INDISPONIBLE` dans `doctor` et incompréhension de la disponibilité réelle des modules `default_creds` / `smb_enum` / Scapy.
- **Correction ou clarification recommandée :**
  - Lire et analyser `/proc/self/status` complet (`NoNewPrivs`, `CapEff`, `CapAmb`, `CapBnd`, `CapInh`) pour calculer séparément la faisabilité effective de Nmap (D1) et de Python/Scapy ;
  - Lire `/proc/sys/net/ipv4/ping_group_range` à titre diagnostic (sans promettre l'ARP) ;
  - Ajouter la ligne des modules applicatifs sans raw sockets (`default_creds`, `dns_enum`, `passive_recon`, `smb_enum`) dans la vue couverture de `doctor`.

---

### Min-01 — Précisions et confidentialité

- **ID :** `Min-01`
- **Section exacte de la V2 :** `§2.1 (F6)`, `§6.3 (PrivilegeProfile)`, `§9.1`, `§11 (L6)`, `Matrix §3`
- **Fichier(s) et fonction(s) concernés :**
  - `core/database.py:1874` (`reserve_sentinel_session_file`, mode `0o600`) ;
  - `sentinel/baseline.py:308-375` (`_arp_tool_macs`, `_ip_neigh_macs`, `_get_arp_mac`) ;
  - `reports/generator.py` (`_generate_json`, `_generate_html`).
- **Réponse d'Arena :** `Non évaluable` (source antérieure absente ; reprise V2.1 promise).
- **Verdict indépendant :** **`RÉSOLU PARTIELLEMENT`**
- **Preuve technique :**
  1. **Affirmation inexacte sur le mode `0600` (F6 en §2.1) :** F6 affirme *« Aucun `chmod`/`umask` sur les bases ; contrôle Sentinel `0700`/`0600` »*. C'est inexact : `reserve_sentinel_session_file(session_id)` (`core/database.py:1874`) ouvre `~/.netlab/sessions/sentinel-run-*.db` explicitement avec `os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)`. Seules les sessions `netlab scan` ordinaires et les bases `<network_id>.db` reposent sur le mode par défaut SQLite (`0644` sous `umask 002`).
  2. **Comportement exact du fallback ARP (`arp -n` vs `ip -4 neigh`) :** dans `sentinel/baseline.py:362-364`, `_get_arp_mac()` n'appelle `_ip_neigh_macs()` que si `_arp_tool_macs()` retourne `None` (outil absent ou `returncode != 0`). Si `arp -n <ip>` s'exécute avec `returncode == 0` sans entrée pour l'IP, il retourne `[]` (pas `None`) et **`ip -4 neigh` n'est jamais consulté**. V2 §9.1 conserve `arp` et `ip` en outils optionnels sans documenter ce comportement exact (contrairement à `OPTIONAL_TOOL_EFFECTS` dans `core/dependencies.py:36-37`).
  3. **Export `effective_uid` et `caps_digest` dans les rapports HTML/JSON :** progrès confirmé — V2 §6.3 a **supprimé** `effective_uid` et `caps_digest` de `ScanContext` (présents en V1 §6.3 et Annexe B). En revanche, `PrivilegeProfile` introduit `evidence: tuple[str, ...]` et V2 §11 L6 prévoit d'afficher le contexte dans les rapports sans spécifier de filtre de confidentialité empêchant l'export de données locales sensibles (`evidence` technique, chemins locaux, UID, variables d'environnement, identité utilisateur) dans des rapports HTML/JSON destinés à des tiers, ni rappeler le contrat T20 (`clés JSON inchangées` en `MASTER-REFERENCE.md:300`).
- **Scénario concret :** Un rapport HTML généré par `L6` inclut `PrivilegeProfile.evidence` contenant des détails de capacités locales ou chemins `/home/<user>` non utiles au destinataire d'un audit réseau ; ou un développeur suppose que les DB `sentinel-run-*.db` sont lisibles en `0644` après une exécution `sudo`.
- **Risque résiduel :** Fuite mineure de métadonnées hôte locales dans les rapports publics et erreur d'analyse des permissions `sentinel-run-*.db`.
- **Correction ou clarification recommandée :**
  - Corriger F6 pour mentionner explicitement `0o600` sur `reserve_sentinel_session_file()` (`core/database.py:1874`) ;
  - Documenter la condition exacte du fallback `arp -n` (`None` uniquement, pas `[]`) → `ip -4 neigh` ;
  - Imposer explicitement en `L6` une projection filtrée des champs de `ScanContext` dans les rapports publics (mode/technique/complétude/portée uniquement, jamais `PrivilegeProfile.evidence`, UID, chemins locaux ou variables d'environnement), et conserver le schéma JSON T20 inchangé.

---

## 4. Vérification des neuf critiques complémentaires de ChatGPT

| # | Critique ChatGPT | Statut déclaré (Matrice Arena) | Verdict indépendant | Preuve & écarts constatés dans la V2 |
|---|---|---|---|---|
| **C1** | Séparation comparabilité / enrichissement | Accepté (`§7.1`) | **`RÉSOLU PARTIELLEMENT`** | `compare()` et `enrich()` sont séparés en §7.1, mais `compare()` ne renvoie que 4 valeurs (`COMPARABLE`, `NOT_COMPARABLE`, `INSUFFICIENT`, `UNKNOWN`) qui ne distinguent pas upgrade (`Connect → SYN`) vs downgrade (`SYN → Connect`) pour guider `enrich()`. |
| **C2** | Pas de rang global entre techniques/protocoles | Accepté (`§7.2, §8.1`) | **`CONFIRMÉ RÉSOLU`** | Rang global V1 supprimé ; rangs strictement définis par protocole (§8.1) et `coverage_rank` retiré de `ObservationOrigin` (§6.3). |
| **C3** | Provenance par observation/port | Accepté (`§6.3, §8.4`) | **`RÉSOLU PARTIELLEMENT`** | `ObservationOrigin` par port présent en §6.3, mais l'exemple §8.4 omet `protocol`/`session_id`/`module` ; `ports=[]` (cas valide testé) donne `origin_json={}` sans provenance ; `scope_signature` est absent de `origin_json` ; `_rebuild_transition_state()` perd l'origine des `new_port` au redémarrage. |
| **C4** | UPSERT SQL explicite et conservation du contexte antérieur | Accepté (`§8.3, §10.2`) | **`NON RÉSOLU`** | L'UPSERT §8.3 écrase `context_json` par `NULL` si `excluded.context_json` est `NULL` (pas de `COALESCE`) ; `baseline` n'a pas de contrainte `UNIQUE` pour `ON CONFLICT` ; les vrais chemins d'écriture (`sentinel_replace_baseline`, `sentinel_upsert_baseline_entries`, `store_recovered_host_baseline` SQL direct) font `DELETE`+`INSERT` et sont ignorés. |
| **C5** | Cohérence des scopes scan / VERIFY | Accepté (`§6.2, §7.5`) | **`RÉGRESSION INTRODUITE`** | `Scope` ajouté, mais §7.2 met `ports demandés` dans la clé d'égalité et §7.5 transforme tout `NOT_COMPARABLE` en `PARTIAL`, ce qui bloque tous les contrôles `SINGLE_PORT`/`TARGETED` de `VERIFY` (`cli.py:1546-1752`). |
| **C6** | Détection réelle des privilèges du processus enfant Nmap | Accepté (`§5.6`) | **`RÉSOLU PARTIELLEMENT`** | Règle juste posée en §5.6 (preuve post-lancement via `scaninfo type`/rc), mais `PrivilegeProfile.nmap_effective` est un `bool` sans état indéterminé propre, et `NoNewPrivs`/`CapBnd` manquent en pré-lancement (§5.2). |
| **C7** | Politique explicite pour lancement direct sous root | Accepté partiellement (`§5.7, §14`) | **`ARBITRAGE PROPRIÉTAIRE`** | Refus par défaut + `--allow-root` correctement soumis à arbitrage (§14 #3), **mais** §5.7 inclut `creds` dans la liste concernée par `--allow-root`, en contradiction potentielle avec **DEC-05** (refus absolu de `creds check/list/show` sous `euid==0`), et ne traite pas `SUDO_USER=root`. |
| **C8** | `os.access()` indicatif seulement, pas preuve d'écriture | Accepté (`§9.2`) | **`CONFIRMÉ RÉSOLU`** | §9.2 indique explicitement que `os.access()` est purement indicatif (ACL, Windows, IDs effectifs), avec réserve mineure de rappeler `mkdir()` dans `check_netlab_dir()`. |
| **C9** | Migration SQLite additive, idempotente et compatible avec contrats existants | Accepté (`§10.1–§10.3`) | **`NON RÉSOLU`** | §10.3 affirme à tort que les tests T20 passent sans modification : `tests/test_scan_outcomes.py:71` asserte exactement 4 colonnes `["target_ip", "module", "outcome", "open_ports"]` et les lignes 87–120 assertent des dicts exacts à 4 clés. |

---

## 5. Audit des dix arbitrages propriétaire

Aucun de ces dix arbitrages n'est tranché par le présent audit ; ils exigent une décision explicite du propriétaire.

### Arbitrage 1 — Persistance du contexte (`§14 #1`)
- **Options proposées :** (A) colonnes JSON additives (`scan_outcomes.context_json`, `baseline.origin_json`) [recommandé V2] ; (B) table dédiée `scan_contexts` ; (C) mémoire seule.
- **Avantages / risques :**
  - *(A)* simple et colocalisé, mais **casse `tests/test_scan_outcomes.py:71`** (et potentiellement `get_scan_outcomes` si les 4 clés exactes sont attendues) et nécessite de concevoir un format `origin_json` couvrant `ports=[]` + `scope_signature` + les 4 fonctions `baseline` (`sentinel_replace_baseline`, `sentinel_upsert_baseline_entries`, `store_recovered_host_baseline`, `sentinel_save_baseline_entry`).
  - *(B)* préserve intacte la table `scan_outcomes` et le test contractuel T20 `test_schema_matches_the_imposed_definition`, autorise une vraie clé primaire/unique par `(session_id, target_ip, module)` ou `(network_id, identity, asset_ip)` et des requêtes propres, au prix d'une table supplémentaire + jointures/helpers.
  - *(C)* zéro DDL, mais interdit toute comparaison inter-exécutions et toute protection de baseline après redémarrage (contredit D8/D9).
- **Dépendances :** Contrats T20 (`tests/test_scan_outcomes.py`), `core/database.py`, `reports/generator.py`.
- **Conséquences sur V1 :** *(A)* oblige à amender le contrat de schéma T20 ; *(B)* le préserve intact.
- **Recommandation technique :** Écarter *(C)*. Arbitrer entre *(A)* (avec autorisation explicite de mettre à jour `tests/test_scan_outcomes.py` + conservation d'un `get_scan_outcomes()` à 4 colonnes par défaut) et *(B)* (table `scan_contexts` / table contexte baseline dédiée évitant toute modification de `scan_outcomes`).
- **Décision requise du propriétaire :** Choix *(A)* (avec amendement test T20) vs *(B)* (nouvelle table).

### Arbitrage 2 — Backend privilégié D1 / D2 (`§14 #2`)
- **Options proposées :** Aucun en V1 (mode non privilégié explicite) / D1 (Linux `setcap` + `NMAP_PRIVILEGED`) / D2 (wrapper sudoers borné `sudo -n`).
- **Avantages / risques :**
  - *Aucun en V1* : sécurité maximale, zéro configuration root, fonctionne sous Windows/Linux/containers, mais SYN/UDP/OS indisponibles sans lancement privilégié externe.
  - *D1 (`setcap`)* : simple, pas de `sudo` ni problème de signal parent→enfant, mais Linux-only, perdu aux mises à jour Nmap, ouvre le scan raw à tout utilisateur local, inopérant sous `NoNewPrivs=1` ou `CapBnd` restreint, et ne règle pas Scapy (`arp_probe`).
  - *D2 (wrapper `sudo -n`)* : surface réduite si bien borné, mais **bloqué en l'état** par le bug `EPERM` sur `_stop_child()` (orphelins root), nécessite installation `root:root` hors dépôt + sudoers + allowlist complète, et ne règle pas Scapy non plus.
- **Dépendances :** `core/process_control.py`, `core/platform.py`, packaging/documentation installation.
- **Conséquences sur V1 :** Détermine si TOOL-01 se limite à la détection + protection de baseline, ou intègre aussi un adaptateur D1/D2.
- **Recommandation technique :** Ne pas livrer D2 dans TOOL-01 tant que le mécanisme d'arrêt côté root n'est pas spécifié et validé en laboratoire. Adopter en priorité la détection + protection de baseline (mode explicite), avec prise en charge D1 optionnelle en détection seule (conditionnée à `NoNewPrivs == 0` et `CapBnd`).
- **Décision requise du propriétaire :** Périmètre retenu (`aucun` / `D1` / `D2`) et responsabilité d'installation système.

### Arbitrage 3 — Lancement direct sous root (`§14 #3`)
- **Options proposées :** Refus par défaut quand `euid == 0` sans `SUDO_USER` valide + option explicite `--allow-root` [recommandé V2] vs avertissement seul.
- **Avantages / risques :** Refus + `--allow-root` protège `/root/.netlab` et évite le split-brain ; avertissement seul préserve la souplesse mais laisse créer des fichiers root-owned.
- **Dépendances :** **DEC-05** (`docs/MASTER-REFERENCE.md` §5), `_real_user_home()`, `cli.py`.
- **Conséquences sur V1 :** Affecte le lancement direct en shell root ou `sudo su`.
- **Recommandation technique :** Si le refus + `--allow-root` est retenu, **exclure impérativement les commandes `creds`** (`creds check/list/show` restent refusées sans exception même avec `--allow-root`, conformément à DEC-05), et traiter `SUDO_USER=root` / `SUDO_UID=0` comme root direct.
- **Décision requise du propriétaire :** Refus + `--allow-root` vs avertissement seul ; confirmation du traitement des commandes sous `sudo` normal.

### Arbitrage 4 — Sonde d'écriture `doctor` (`§14 #4`)
- **Options proposées :** Supprimer `.doctor_write_probe` par défaut (utiliser `os.access` indicatif + `stat`) et la réserver à `--write-probe` [recommandé V2] vs la conserver par défaut.
- **Avantages / risques :** Supprimer la sonde rend `doctor` non destructif, mais expose aux faux positifs d'ACL/Windows ; en outre, `check_netlab_dir()` fait aussi `path.mkdir()`.
- **Dépendances :** `core/dependencies.py:190-227`, `tests/test_dependencies.py:228-238`.
- **Conséquences sur V1 :** Changer `mkdir()` / `.doctor_write_probe` implique de mettre à jour `test_missing_directory_is_created_when_possible` (`test_dependencies.py:228`).
- **Recommandation technique :** Lecture seule stricte par défaut (ni sonde, ni `mkdir()`) avec `--write-probe` explicite ; mettre à jour `tests/test_dependencies.py` en conséquence si approuvé.
- **Décision requise du propriétaire :** Suppression par défaut de la sonde et/ou de `mkdir()`, et ajout de `--write-probe`.

### Arbitrage 5 — `enum4linux-ng` bloquant global ou SMB uniquement (`§14 #5`)
- **Options proposées :** Bloquant global (`environment_ready() == False` → `exit 1`, actuel) vs bloquant uniquement pour SMB (`DISPONIBLE`/`INDISPONIBLE` par fonctionnalité, `exit 0` pour Nmap) [recommandé V2].
- **Avantages / risques :** Bloquant global casse `doctor` sur Windows (chemins `/home/anonymous/...` codés en dur dans `core/dependencies.py:48-49`) et empêche de déclarer l'environnement prêt pour Nmap/TCP/DNS ; SMB-only aligne sur D5 mais demande d'amender `tests/test_dependencies.py:90-96`.
- **Dépendances :** `core/dependencies.py:32, 272-275`, `tests/test_dependencies.py:90-96`, D13 (Windows).
- **Conséquences sur V1 :** Indispensable pour rendre `netlab doctor` cohérent sous Windows et sur toute machine sans `enum4linux-ng`.
- **Recommandation technique :** Rendre l'absence d'`enum4linux-ng` non bloquante globalement (statut `INDISPONIBLE` pour `SMB`), si le propriétaire autorise l'adaptation de `test_environment_not_ready_when_enum4linux_missing`.
- **Décision requise du propriétaire :** Conserver le blocage global actuel vs passer à un blocage par fonctionnalité (SMB uniquement).

### Arbitrage 6 — Politique `--relearn` (`§14 #6`)
- **Options proposées :** Confirmation explicite systématique en cas de changement de contexte ou d'identité vs blocage dur si couverture inférieure.
- **Avantages / risques :** Aujourd'hui, `learn_baseline(force_relearn=True)` (`sentinel/baseline.py:629-698`) **supprime** silencieusement tous les hôtes absents d'`active_ips`. Une simple confirmation sans protéger ces hôtes provoquerait quand même une perte de baseline lors d'un `--relearn` non privilégié !
- **Dépendances :** `sentinel/baseline.py:629-716`, `sentinel/sentinel_manager.py:242-260`, `SENTINEL-NETID-01`.
- **Conséquences sur V1 :** Impact direct sur l'intégrité des baselines lors d'un changement de privilèges.
- **Recommandation technique :** Bloquer par défaut ou exiger confirmation explicite **et**, en cas de couverture inférieure confirmée, conserver en baseline les hôtes et ports fiables antérieurs absents de la découverte réduite (ne jamais purger sur une découverte connect 80/443).
- **Décision requise du propriétaire :** Blocage dur vs confirmation explicite, et sort des hôtes absents de la nouvelle découverte lors d'un `--relearn`.

### Arbitrage 7 — Version Nmap dans la clé de comparabilité (`§14 #7`)
- **Options proposées :** Exclure `nmap_version` de la clé de comparabilité (avertissement séparé si différente) [recommandé V2] vs l'inclure.
- **Avantages / risques :** L'inclure rendrait toutes les baselines `NOT_COMPARABLE` après une simple mise à jour de sécurité du paquet `nmap` ; l'exclure évite les faux blocages tout en gardant la traçabilité.
- **Dépendances :** `core/scan_comparability.py`.
- **Conséquences sur V1 :** Stabilité des baselines lors des mises à jour OS.
- **Recommandation technique :** Exclure `nmap_version` de la clé de comparabilité (et afficher un avertissement informatif si elle change).
- **Décision requise du propriétaire :** Inclusion ou exclusion de `nmap_version` dans la clé.

### Arbitrage 8 — Libellés et statuts du diagnostic `doctor` (`§14 #8`)
- **Options proposées :** 4 statuts (`DISPONIBLE`, `LIMITÉ`, `INDISPONIBLE`, `INDÉTERMINÉ`) + `--strict` (`exit 2`) vs tokens actuels (`ok`/`missing`/`failed`/`python_too_old`).
- **Avantages / risques :** Meilleure lisibilité pédagogique, mais doit préserver les contrats de `tests/test_cli_doctor.py` (`"Environment is ready."`, `"Environment is not ready."`) et `CLI-UX-01` (qui conserve explicitement les noms d'outils dans `doctor`).
- **Dépendances :** `cli.py:236-289`, `tests/test_cli_doctor.py`, `CLI-UX-01`.
- **Conséquences sur V1 :** Formatage CLI de `netlab doctor`.
- **Recommandation technique :** Ajouter les statuts détaillés par fonctionnalité tout en conservant les messages de synthèse/codes existants par défaut (et `--strict` optionnel).
- **Décision requise du propriétaire :** Validation des libellés exacts et de l'option `--strict` (exit 2).

### Arbitrage 9 — Transmission des constats Mod/Min pour clore la matrice (`§14 #9`)
- **Options proposées :** Transmettre le présent rapport (`TOOL-01-ANTIGRAVITY-REVIEW-V2.md`) qui couvre intégralement `Mod-01..03` et `Min-01` ainsi que les nouveaux constats V2, pour produire une V2.1/V3 consolidée.
- **Avantages / risques :** Évite une validation sur une matrice partielle ou avec régressions actives.
- **Dépendances :** Processus de revue Arena / Antigravity / ChatGPT.
- **Conséquences sur V1 :** Un cycle court de révision documentaire avant toute autorisation de code.
- **Recommandation technique :** Demander la prise en compte du présent contre-audit dans une révision V2.1/V3 avant tout feu vert d'implémentation.
- **Décision requise du propriétaire :** Autoriser une révision V2.1/V3 intégrant ces constats ou trancher directement les points ouverts.

### Arbitrage 10 — Politique Windows en V1 (`§14 #10`)
- **Options proposées :** Définir exactement quelles fonctionnalités sont `DISPONIBLE`, `LIMITÉ` ou `INDÉTERMINÉ`/`INDISPONIBLE` sous Windows (avec ou sans Npcap / Admin).
- **Avantages / risques :** Sans contrat Windows précis, l'implémenteur ne sait pas si Sentinel Monitor (`ip route` / `arp -n` Linux-only aujourd'hui) doit être porté sur `arp -a` / `route` Windows dans TOOL-01 ou explicitement déclaré `INDISPONIBLE` sous Windows en V1, ni comment détecter Npcap sans faux positifs.
- **Dépendances :** D13, `core/platform.py`, `sentinel/baseline.py`, `sentinel/arp_probe.py`, `core/dependencies.py`.
- **Conséquences sur V1 :** Périmètre testable et promesse produit Windows.
- **Recommandation technique :** Déclarer en V1 sous Windows : `tcp_connect` + `discovery` connect + `default_creds` + `dns_enum` = `DISPONIBLE` ; `SYN/UDP/OS/Scapy` sans preuve Npcap+Admin = `INDÉTERMINÉ` ou `INDISPONIBLE` ; `enum4linux-ng` = `INDISPONIBLE` sauf override env ; Sentinel Monitor passif Windows = hors périmètre ou ticket séparé si `ip route`/`arp -n` non portés.
- **Décision requise du propriétaire :** Contrat exact des fonctionnalités Windows annoncées en V1.

---

## 6. Nouveaux constats découverts dans la V2

1. **NC-01 (Critique — VERIFY cassé) :** La combinaison de `§7.2` (`ports demandés` dans la clé de comparabilité) et `§7.5` (`NOT_COMPARABLE → PARTIAL`) rend `VERIFY` incapable de confirmer la fermeture d'un port dans `cli.py:1546-1752`.
2. **NC-02 (Critique — Signaux root D2) :** `§5.4` postule que `exec` Nmap permet à `core/process_control.py` d'arrêter le processus fils via `proc.terminate()`/`proc.kill()`. En réalité, un parent non privilégié ne peut pas tuer un processus `euid=0` (`EPERM` / `PermissionError`), créant des orphelins root.
3. **NC-03 (Critique — Chemins réels `baseline` et SQL invalide) :** `§8.3` présume un `ON CONFLICT` sur `baseline` impossible sans contrainte `UNIQUE`, et ignore `sentinel_replace_baseline()`, `sentinel_upsert_baseline_entries()` et le SQL direct de `sentinel/baseline.py:536-549` (`store_recovered_host_baseline`).
4. **NC-04 (Majeur — Perte de provenance pour `ports=[]`) :** `baseline.origin_json` (`§8.4`) indexé uniquement par port ouvert devient `{}` lorsqu'un scan complet observe 0 port ouvert (`test_complete_zero_open_port_baseline_is_a_valid_entry`), perdant toute provenance et `scope_signature`.
5. **NC-05 (Majeur — Conflit potentiel avec DEC-05) :** `§5.7` place `creds` parmi les commandes soumises à `--allow-root`, alors que **DEC-05** (`core/user_paths.py:38-41`, `MASTER-REFERENCE.md` §5) interdit sans exception `creds check/list/show` sous `euid == 0`.
6. **NC-06 (Majeur — Régression `nmap_env()` sous Windows et Linux hors `/usr`) :** `§5.5` code en dur un `PATH` POSIX incompatible avec Windows et avec les tests utilisant un `PATH` temporaire (`fake_nmap`).
7. **NC-07 (Majeur — `nmap --help` et `_detect_version` dans `doctor`) :** `nmap --help` (7.94SVN) groupe `-sS/sT/sA/sW/sM` (faisant échouer une recherche littérale `"-sT"`), et `_detect_version()` (`core/dependencies.py:345-373`) lit `stderr` sans vérifier `returncode == 0` (faux positif `3.4.32` sur échec `GLIBCXX_3.4.32`).
8. **NC-08 (Majeur — Incohérence d'enums internes V2) :** `§6.4` utilise `effective_technique = UNKNOWN` et `completeness = UNDETERMINED`, absents des enums `Technique` et `Completeness` de `§6.2` ; `§8.4` omet `protocol`, `session_id`, `module` définis dans `ObservationOrigin` (`§6.3`).
9. **NC-09 (Mineur — Allowlist D2 incomplète) :** `§5.4` omet `-T2`, `-T3`, `-T4`, `--version-intensity` et `--osscan-guess`, pourtant présents dans tous les profils `tcp_scan.py`, `udp_scan.py` et `device_fingerprint.py`.
10. **NC-10 (Mineur — Typographie/contrat `check_netlab_dir()`) :** `§9.2` rend `doctor` read-only sur la sonde `.doctor_write_probe`, mais oublie `path.mkdir(parents=True, exist_ok=True)` en `core/dependencies.py:191`.

---

## 7. Hypothèses nécessitant des essais laboratoire

Aucun essai réseau, `sudo` ou `setcap` n'a été exécuté dans cet audit. Les points suivants restent des **hypothèses à vérifier en laboratoire** :

1. **Comportement réel de `NoNewPrivs` + `setcap` (`D1`) sur le poste cible :** vérifier `cap_net_raw,cap_net_admin+ep` sur `/usr/bin/nmap` (hors sandbox `NoNewPrivs=1`) avec `--privileged` / `NMAP_PRIVILEGED=1` pour `-sS`, `-sU`, `-O` et `-sn`.
2. **Comportement réel de `sudo -n` (`D2`) avec `Defaults use_pty`, signaux et flux XML :** vérifier la séparation stdout/stderr (absence de bannière sudo sur stdout XML), le code retour exact en échec `sudo -n`, et la terminaison propre du processus enfant root lors d'un timeout ou `SIGINT`.
3. **Écart réel des états Nmap SYN vs Connect sur cible de labo :** mesurer si des ports ouverts/filtrés diffèrent entre `-sS` et `-sT` sur les cibles autorisées (ex. pare-feu stateful), afin de calibrer les règles d'enrichissement du Cas 1 (`Privilégié → non privilégié` : ajout d'un nouveau port ouvert ou non).
4. **Fréquence réelle du cache ARP vide au démarrage Sentinel :** mesurer en conditions labo (après redémarrage VM, réseau VirtualBox Host-only, ou expiration ARP) la fréquence de `gateway_mac == ""`.
5. **Comportement réel Windows (Npcap installé / absent, console standard vs Administrateur) :** vérifier le comportement effectif de `nmap.exe` (`-sT`, `-sS`, `-sU`, `-O`, `-sn`), de Scapy `srp`, de `os.access(..., W_OK)` sous ACL NTFS, et de la détection Npcap sans privilèges administrateur.
6. **Comportement réel d'un échec UDP non privilégié vs XML partiel :** vérifier exactement quels `returncode` et bribes XML Nmap 7.94SVN produit lors d'un timeout UDP, d'un `host-timeout`, et d'un refus de privilèges `-sU` (en lien avec `SCAN-01`).

---

## 8. Régressions éventuellement introduites par la V2

Si la V2 était implémentée telle que rédigée :

1. **Régression fonctionnelle majeure sur `VERIFY` (`cli.py:1546-1752`) :** blocage complet du passage en `VERIFIED` pour tous les Findings TCP/UDP/misconfig (`§7.2` + `§7.5`).
2. **Régression de portabilité Windows dans `nmap_env()` (`§5.5`) :** destruction du `PATH` et des variables système Windows nécessaires à `nmap.exe` et Npcap.
3. **Régression de tests contractuels T20 (`tests/test_scan_outcomes.py:71, 87-120`) :** rupture de `test_schema_matches_the_imposed_definition` et des assertions de égalité à 4 clés malgré la promesse de §10.3.
4. **Régression de sécurité / décision approuvée DEC-05 (`§5.7`) :** risque de permettre `creds` sous `euid == 0` via `--allow-root` en contradiction avec `core/user_paths.py:38-41` et `MASTER-REFERENCE.md` §5.
5. **Régression de fiabilité processus sous D2 (`§5.4`) :** création de processus Nmap root orphelins impossibles à tuer par `_stop_child()` depuis le parent non privilégié.
6. **Régression d'exécution sur profils TCP/UDP/OS sous D2 (`§5.4`) :** blocage des flags `-T2/-T3/-T4`, `--version-intensity`, `--osscan-guess` absents de l'allowlist du wrapper.

---

## 9. Risques résiduels

1. **Divergence entre Sentinel Monitor (`arp_probe` Scapy) et Nmap élevé (D1/D2) :** même avec D1 ou D2 fonctionnel pour Nmap, Python reste non privilégié ; `arp_probe()` échoue en `ERROR`, privant Monitor de la détection `mac_change` et de la reprise ARP des hôtes silencieux au ping.
2. **Perte d'hôtes lors de `--relearn` en mode non privilégié (`sentinel/baseline.py:629-698`) :** tant que `learn_baseline()` ne préserve pas les hôtes absents de `active_ips`, un `--relearn` même confirmé sous couverture réduite purge les hôtes non vus par `connect 80/443`.
3. **Persistance root-owned préexistante (`0600` / `0700` / WAL-SHM) :** une seule exécution passée sous `sudo` rend le répertoire `sentinel/control/` et les sessions `sentinel-run-*.db` inaccessibles à l'utilisateur normal ; aucun mécanisme de détection/récupération manuelle guidée n'est encore spécifié.
4. **Dépendance temporelle à `SCAN-01` :** tant que le gate UDP (`SCAN-01`) et le retour structuré des échecs/timeouts ne sont pas livrés, tous les scans UDP sont classés `INCOMPLETE` et ne participent ni à la comparabilité ni à `VERIFY`.
5. **Sous-implémentation Windows de Sentinel (`ip route` / `arp -n`) :** même avec `core/platform.py`, Sentinel Monitor et `baseline.py` reposent sur `ip` et `arp -n` Linux.

---

## 10. Propositions de mise à jour de la matrice Arena (section distincte)

> Note : `agent-exchange/tool-01/TOOL-01-REVIEW-RESPONSE-MATRIX.md` n'a **pas** été modifié. Les ajustements ci-dessous sont proposés pour une future révision V2.1 :

| Ligne de la matrice Arena | Statut actuel Arena | Correction proposée | Motif |
|---|---|---|---|
| **B-01** | Accepté | Passer à **Accepté partiellement** | `nmap_env()` §5.5 casse Windows (`PATH` POSIX) ; `os.getuid` et `ip`/`arp -n` de `baseline.py` non traités. |
| **B-02** | Accepté | Passer à **Accepté partiellement** | Ajouter l'interdiction de `setcap` sur Python système et documenter la perte de reprise ARP / `mac_change` en Monitor sous D1/D2. |
| **B-03** | Accepté | Passer à **À corriger (bloquant)** | `exec` Nmap sous `sudo` ne permet pas à `_stop_child()` (`uid=1000`) de signaler un enfant root (`EPERM`) ; allowlist D2 incomplète ; `NoNewPrivs`/`CapBnd` absents de D1. |
| **B-04** | Accepté partiellement | Conserver **Accepté partiellement** (avec bloquants) | Signaler : régression `VERIFY` (§7.2+§7.5), contradiction `compare()`/`enrich()`, SQL `ON CONFLICT` invalide sur `baseline`, `COALESCE` manquant sur `scan_outcomes`, omission de `sentinel_replace_baseline` / `sentinel_upsert_baseline_entries` / `store_recovered_host_baseline`, cas `ports=[]`, et rupture `test_scan_outcomes.py:71`. |
| **B-05** | Accepté | Passer à **Accepté partiellement** | Ajouter contrôle `returncode==0` + séparation `stderr` (`GLIBCXX`), parsing slashé `nmap --help` (`-sS/sT/...`), `NoNewPrivs`/`CapBnd`/`CapAmb`, et gestion de `mkdir()` dans `check_netlab_dir()`. |
| **M-01** | Accepté partiellement | Passer à **Non résolu (lot manquant)** | Aucun lot `L0–L8` n'unifie `Path.home()` vs `_real_user_home()` ni ne valide `SUDO_USER`/`SUDO_UID` (`SUDO_USER=root`) ; corriger F6 (`0600` sur `reserve_sentinel_session_file`). |
| **M-02 / M-03** | Accepté | Passer à **Accepté partiellement** | M-02 : cas hostname en condition 3 et `nmap.dtd` `<extraports>`. M-03 : aligner enums §6.2/§6.4 et remontée `TimeoutExpired` dans `_run_nmap_*`. |
| **M-05** | Accepté | Passer à **Accepté partiellement** | Corriger `nmap_env()` pour Windows et chemins personnalisés, couvrir `enum4linux-ng` / `ip` / `arp` / `doctor`. |
| **Mod-01, Mod-02, Mod-03, Min-01** | Non évaluable | Intégrer les constats §3 de ce rapport | Désormais documentés sur la base directe du code et de V2. |
| **ChatGPT C1, C3, C4, C5, C7, C9** | Accepté / partiel | Réviser selon §4 de ce rapport | Notamment C4 (`NON RÉSOLU`), C5 (`RÉGRESSION`), C7 (conflit DEC-05 sur `creds`), C9 (`NON RÉSOLU` face à `test_scan_outcomes.py:71`). |

---

## 11. Verdict final

### Décision : **`NON APPROUVABLE`** *(en l'état — révision V2.1/V3 requise avant soumission pour approbation d'implémentation)*

La V2 accomplit un réel travail de redressement conceptuel par rapport à la V1 (Windows D13, deux moteurs Nmap/Scapy, suppression du rang global, gate UDP, alignement `SENTINEL-NETID-01`, conservation d'`enum4linux-ng`, diagnostic `LD_LIBRARY_PATH`).

Toutefois, elle ne peut pas être approuvée pour implémentation en l'état, car son texte actuel introduit ou laisse subsister des **défauts bloquants démontrés contre le code réel** :

1. **Blocage de `VERIFY` (`NC-01`) :** corriger la comparabilité de `VERIFY` (§7.2/§7.5) pour reposer sur l'inclusion de portée (`verify_ports ⊆ initial_requested_ports`) et non sur l'égalité stricte de `scope_signature`.
2. **Incompatibilité signaux/allowlist de D2 (`B-03` / `NC-02` / `NC-09`) :** corriger l'erreur sur `exec` Nmap / `_stop_child()` (`EPERM` sur enfant root) et compléter l'allowlist D2 (`-T2/-T3/-T4`, `--version-intensity`, `--osscan-guess`, interdiction fichiers `-iL`/`-oN`/`-oG`/`-oA`/`-oS`, `--` avant cible).
3. **Correction complète de la persistance SQLite et de `compare()`/`enrich()` (`B-04` / `Mod-01` / `Mod-02`) :**
   - passer une relation de comparabilité orientée (ou les deux origines) à `enrich()` ;
   - couvrir `sentinel_replace_baseline()`, `sentinel_upsert_baseline_entries()`, `store_recovered_host_baseline()` et `baseline` sans contrainte `UNIQUE` ;
   - utiliser `COALESCE(excluded.context_json, scan_outcomes.context_json)` ;
   - couvrir les hôtes valides à `ports=[]` et conserver `scope_signature` ;
   - compacter `requested_ports` / `attributed_ports` en plages normalisées (`Mod-01`) et rendre `session_id` optionnel avec `network_id` pour Sentinel (`Mod-02`) ;
   - résoudre la contradiction avec `tests/test_scan_outcomes.py:71` (via arbitrage #1).
4. **Intégration effective de M-01 dans les lots et respect strict de DEC-05 (`M-01` / `NC-05`) :** ajouter le lot d'unification `Path.home()` vs `_real_user_home()` + durcissement `SUDO_USER`/`SUDO_UID`, et retirer `creds` du périmètre `--allow-root` (§5.7) conformément à DEC-05.
5. **Portabilité réelle de `nmap_env()` (`M-05` / `NC-06`) et durcissement `doctor` (`B-05` / `Mod-03`) :** rendre `nmap_env()` compatible Windows/PATH personnalisés, vérifier `returncode == 0` et `stdout` seul dans `_detect_version()`, parser `-sS/sT/...` dans `nmap --help`, et ajouter `NoNewPrivs`/`CapBnd`/`CapAmb`.
6. **Arbitrages propriétaire (`§5` / V2 `§14`) :** obtenir les décisions du propriétaire sur les points ouverts (en particulier persistance #1, backend D1/D2 #2, root #3, sonde/mkdir `doctor` #4, `enum4linux-ng` #5, `--relearn` et conservation des hôtes absents #6, périmètre Windows #10).

---

## 12. Attestation d'intégrité (avant calcul SHA-256 final)

- **Branche :** `a4-arena`
- **HEAD :** `163a73ceb9d20bc295b1f7f4a27169c0081ea7a3`
- **Confirmation :** aucun code applicatif, aucun test, aucun schéma SQLite, aucun document canonique de `docs/` et aucun des six livrables Arena V1/V2 n'a été modifié ; aucun scan réseau, aucune commande `sudo` et aucun `setcap` n'ont été exécutés.
- **Empreinte du rapport :** le SHA-256 exact, le nombre de lignes et la taille en octets sont calculés après écriture via `sha256sum`, `wc -l` et `wc -c` et consignés dans le compte rendu de livraison.
