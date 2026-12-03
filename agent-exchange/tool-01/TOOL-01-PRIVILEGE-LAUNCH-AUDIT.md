# SENTINELX — TOOL-01 : Audit privilèges, capacités Nmap et intégrité des baselines

> **Statut : audit READ-ONLY terminé — aucune décision d'architecture n'est prise dans ce document.**
> **Date :** 2026-11-26
> **Branche :** `a4-arena` — **HEAD :** `163a73ceb9d20bc295b1f7f4a27169c0081ea7a3`
> **Périmètre :** code du dépôt `sentinelX`, chemins de persistance, `netlab doctor`, intégrations Nmap, identité réseau et baselines Sentinel Monitor.
> **Hors périmètre :** toute modification de code, schéma, CLI, baseline, système, sudoers, capabilities ; tout scan réseau ; toute exécution de l'application sous `sudo`.
> **Livrable :** ce rapport, destiné à préparer une décision propriétaire. Aucune implémentation ne doit commencer avant validation explicite.

## Conventions de preuve

| Marqueur | Sens |
|---|---|
| **[F]** | Fait vérifié dans le code ou observé par une commande en lecture seule, avec référence. |
| **[H]** | Hypothèse raisonnable, non prouvée en laboratoire. |
| **[R]** | Recommandation / option proposée, non approuvée. |
| **[?]** | Point non déterminable sans expérimentation (réseau, privilèges, système). |
| **Confiance** | Haute / moyenne / faible — sur le constat, pas sur la décision. |

---

## 1. Résumé exécutif

### 1.1 Constats majeurs

1. **[F] Aucune élévation de privilèges n'existe dans le code.** Tous les appels Nmap sont des listes `["nmap", ...]` passées à `subprocess`. Aucun `sudo`, aucun wrapper, aucun broker. Nmap hérite donc strictement de l'identité et des capacités du processus SentinelX.
   - `detect/tcp_scan.py:427` — `cmd = ["nmap"] + flags + host_discovery + ["-oX", "-", "-p", ports, target]`
   - `detect/udp_scan.py:168` — idem avec `-sU`
   - `recon/device_fingerprint.py:177,195` — `nmap -sn …` et `nmap -O …`
   - `core/process_control.py:54-56,67` — `subprocess.run` / `subprocess.Popen` sans élévation

2. **[F] Le mode d'exécution change la couverture réelle, pas seulement la vitesse.**
   - Sans privilèges : Nmap bascule automatiquement en **connect scan** pour TCP (`man nmap`, « substitutes a connect scan if the user does not have proper privileges ») et ne peut pas faire d'ARP local ; la découverte non privilégiée se limite à des `connect()` vers 80/443 (`man nmap`, section host discovery).
   - Avec root/capabilities raw : SYN, UDP, OS detection et ARP local deviennent disponibles.
   - L'écart observé par le propriétaire (`sudo nmap -sn` : 23 hôtes ; `sentinel start` : 11 hôtes) est **cohérent avec ce mécanisme**, pas avec un bug de parsing.

3. **[F] L'application entière sous `sudo` crée un « split-brain » de persistance.** Les bases de sessions et Sentinel résolvent le home via `SUDO_USER`/`SUDO_UID` (`core/database.py:56-88`), mais plusieurs autres ressources utilisent `Path.home()` **sans** cette résolution :
   - `netlab doctor` → `~/.netlab` de `Path.home()` (`core/dependencies.py:168-174`)
   - whitelist Sentinel → `Path.home()/.netlab/baseline_whitelist.yaml` (`sentinel/whitelist.py:50`)
   - rapport par défaut → `Path.home()/.netlab/reports` (`cli.py:2274`)
   - cleanup → `Path.home()/.netlab/{sessions,reports}` (`cleanup/artifact_detector.py:128,146` ; `cleanup/restore.py:181,193`)

4. **[F] Sous `sudo`, les fichiers créés dans le home utilisateur appartiennent à root.** Aucun `chmod`/`umask` n'est appliqué aux bases de sessions/Sentinel ; SQLite crée avec le mode par défaut (observé : fichiers `0644`, répertoires `0775` avec `umask 002`). Le répertoire de contrôle Sentinel, lui, est explicitement `0700`/`0600` (`sentinel/lifecycle.py:160-190`) — donc **inaccessible à l'utilisateur** s'il a été créé par root.

5. **[F] L'identité réseau ne dépend pas des privilèges de scan, mais de la table de routage et du cache ARP.**
   - `network_id = SHA-256("<CIDR>|<gateway_ip>|<gateway_mac>")[:12]` (`sentinel/baseline.py:58-79`).
   - La passerelle est lue par `ip route` et le MAC par le cache ARP (`arp -n` / `ip -4 neigh`), sans privilège particulier.
   - **Risque [H] :** si le cache ARP de la passerelle est vide au moment du calcul, `gateway_mac=""` → **`network_id` différent** pour le même réseau. Un scan privilégié peut peupler le cache ARP, un scan non privilégié non.

6. **[F] La baseline ne conserve aucune provenance de scan.** Les entrées stockent `ports` (liste des ports TCP ouverts), `mac`, `last_scan` (`core/database.py:1327-1339`) ; ni technique (`-sS`/`-sT`), ni privilège effectif, ni options, ni complétude. Deux scans de couverture différente peuvent donc être comparés comme s'ils étaient équivalents.

7. **[F] Certains mécanismes protègent déjà contre les fausses conclusions.**
   - Un scan TCP incomplet ne stocke jamais `[]` : hôte différé ou baseline précédente conservée (`sentinel/baseline.py:620-664`).
   - L'absence d'hôte n'est conclue qu'après **deux ARP `NOT_OBSERVED`** sur un hôte L2 direct ; une erreur ARP (cas non privilégié) ne conclut rien (`sentinel/sentinel_manager.py:640-662`).
   - Un échec UDP (`-sU` refusé faute de privilèges) lève `UdpScanFailed` ; il n'est pas converti en « zéro port » (`detect/udp_scan.py:132-134`).

8. **[F] Mais la comparaison de ports reste vulnérable à un changement de couverture.** `port_not_open` est émis après deux scans TCP **complets** sans le port (`sentinel/sentinel_manager.py:600-628`). Un scan privilégié (SYN) puis un scan non privilégié (connect) peuvent produire des états différents sans que le réseau ait changé.

9. **[F] `netlab doctor` ne vérifie aujourd'hui que la présence et la version.** `nmap --version` (`core/dependencies.py:345-373`), `enum4linux-ng --help` ; aucune vérification des options réellement utilisées (`-sV`, `-sU`, `-O`, `-oX`, `-p`, `-Pn`), aucun diagnostic de privilèges, aucune distinction disponible/limité/indisponible/indéterminé.

10. **[F] Le binaire Nmap local n'a aucune capability et le processus d'audit n'a aucune capacité effective.**
    - `/usr/bin/nmap` : `-rwxr-xr-x root:root`, `getcap` vide.
    - `CapEff = 0`, UID réel/effectif = 1000.
    - `nmap 7.94SVN`, `ping_group_range = "1 0"` (sockets ICMP non privilégiés désactivés pour cet utilisateur).

### 1.2 Trois problèmes à ne pas confondre

| Problème | Définition | Mécanisme SentinelX concerné |
|---|---|---|
| **Changement d'identité** | SentinelX croit être sur un autre réseau / une autre baseline | `network_id` (CIDR + gateway IP + gateway MAC) |
| **Changement de visibilité** | Même réseau, mais plus ou moins d'hôtes/ports observés | technique Nmap effective (ARP vs connect ; SYN vs connect ; UDP/OS disponibles) |
| **Changement de persistance** | Données écrites ailleurs ou sous un autre propriétaire | `_real_user_home()` vs `Path.home()` ; création root-owned |

### 1.3 Orientation recommandée (non décisionnelle)

**[R]** Le point de départ le plus sûr est de **ne pas traiter « sudo » comme une solution**, mais comme un **mode d'exécution à qualifier** :

1. rendre `netlab doctor` capable de dire ce qui est disponible/limité/indisponible/indéterminé ;
2. enregistrer un **contexte de scan** (mode, privilèges effectifs, techniques réellement exécutées, complétude) ;
3. **interdire ou qualifier** toute comparaison de baselines entre contextes différents ;
4. seulement ensuite choisir l'architecture d'élévation (A/B/C/D).

---

## 2. État Git initial et final

| Élément | Valeur |
|---|---|
| Branche | `a4-arena` (devant `origin/a4-arena` de 5 commits) |
| HEAD | `163a73ceb9d20bc295b1f7f4a27169c0081ea7a3` |
| Index | vide (`git diff --cached --name-only` → aucun fichier) |
| Stash | `stash@{0}` intact |
| Modifications préexistantes | `M docs/IMPLEMENTATION-TRACKING.md`, `M docs/MASTER-REFERENCE.md` |
| Non suivi préexistant | `agent-exchange/` (SCAN-01 + échanges) |
| Modifications apportées par cet audit | **aucune** (seul ajout : ce rapport sous `agent-exchange/tool-01/`) |
| Commits / push / merge / rebase / reset | **aucun** |
| État final | identique à l'état initial, hors création du rapport |

**Preuve :** `git status --short --branch`, `git rev-parse HEAD`, `git diff --stat`, `git stash list`, `git diff --cached --name-only`.

> Les documents canoniques n'ont pas été modifiés. Leurs modifications préexistantes (missions antérieures) ont été préservées telles quelles.

---

## 3. Cartographie des appels Nmap

### 3.1 Tableau exhaustif des invocations

| # | Fonctionnalité | Fichier / fonction | Commande réellement construite | Profil / condition | Privilèges requis | Lancement | XML | Timeout | Gestion d'échec |
|---|---|---|---|---|---|---|---|---|---|
| 1 | Découverte d'hôtes | `recon/device_fingerprint.py:164-178` `_run_nmap_ping` | `nmap -sn -oX - <target>` | pipeline `fingerprint`, baseline Sentinel, monitor | **root/cap pour ARP local** ; sinon connect 80/443 | `_run_nmap` → `run_process` → `subprocess.run` | `_parse_active_hosts` (`:236`) | **300 s** | rc≠0 → `None` → `DiscoveryFailed` (pipeline) / `None` (monitor) |
| 2 | OS detection | `recon/device_fingerprint.py:181-196` `_run_nmap_os` | `nmap -O --osscan-guess -oX - <ip>` | par hôte actif | **root/cap raw** | `_run_nmap` → `run_process` | `_detect_os` / `_has_os_match` | **60 s** | `DiscoveryFailed` intercepté → hôte conservé sans OS |
| 3 | Scan TCP pipeline | `detect/tcp_scan.py:294` → `:395-443` `_run_nmap_tcp` (`strict=True` en `:343`) | `nmap <flags profil> -oX - -p <ports> <target>` | `normal` : `-sV --version-intensity 5 -T3` ; `stealth` : `-sS -sV --version-intensity 3 -T2` ; `aggressive` : `-sV --version-intensity 7 -T4` | `normal`/`aggressive` : root → SYN, sinon connect ; `stealth` : **root obligatoire** | `run_process` → `subprocess.run` (ou chemin interruptible) | `_check_tcp_xml` (`:551`), `_parse_tcp_xml_with_states` (`:640`) | **300 s** | strict : rc≠0 → `None` → `TcpScanFailed` ; aucun `[]` fabriqué |
| 4 | Scan TCP Sentinel (baseline + monitor) | `sentinel/baseline.py:101-103`, `sentinel/monitor.py:41,306` → même `_run_nmap_tcp` | identique #3, `ports = "1-1024,3389,5432,3306,1433,8080,8443"` | `normal` | idem #3 | baseline : sans prédicat d'arrêt ; monitor : `should_stop` → `Popen` + fichiers temporaires | gate `parse_sentinel_open_ports` + `_parse_host_tcp_states` | **300 s** | `None` → `HostTcpObservation(ports=None)` = INCOMPLETE ; jamais vide |
| 5 | Scan UDP pipeline | `detect/udp_scan.py:80` → `:156-191` `_run_nmap_udp` | `nmap -sU --version-intensity <N> -T<2\|3\|4> -oX - -p <ports> <target>` | `normal`/`stealth`/`aggressive` | **root/cap raw obligatoire** (`-sU`) | **`subprocess.run` direct** (pas `run_process`, pas d'arrêt coopératif) | `_parse_udp_xml` (`:197`) — **aucune validation de complétude** | **600 s** | rc≠0 → `None` → `UdpScanFailed` (pas de faux « zéro ») |
| 6 | VERIFY TCP | `cli.py:1560-1585` `_verify_control` → `detect/tcp_scan.py:362` `tcp_scan_port_state` → `tcp_scan` | identique #3 | profil de session | idem #3 | idem #3 | états par port (`states`) | 300 s | `TcpScanFailed` → contrôle FAILED |
| 7 | VERIFY UDP | `cli.py:1587-1594` `_verify_control` → `udp_scan` | identique #5 (port unique) | profil de session | **root/cap raw** | idem #5 | idem #5 | 600 s | `UdpScanFailed` → contrôle FAILED |
| 8 | VERIFY misconfigurations | `cli.py:1596-1620` | `run_tcp_control("80,443")` ou `udp_scan(… "161")` ou `run_tcp_control(port)` | profil de session | selon protocole | idem #3/#5 | idem | 300/600 s | partiel/échec explicite |
| 9 | `netlab doctor` | `core/dependencies.py:345-373` `_detect_version` | `nmap --version` | — | aucun | `subprocess.run` | regex version | **5 s** | outil présent + version inconnue autorisé |

**Aucune autre invocation Nmap exécutable n'a été trouvée** (grep sur `*.py`, hors `venv/`, `__pycache__`, `tests/`). Les autres occurrences sont :
- des **chaînes de preuve** non exécutées : `detect/tcp_scan.py:709`, `detect/udp_scan.py:261`, `detect/misconfig_detection.py:150-335`, `recon/device_fingerprint.py:297` ;
- des **faux Nmap** de test : `tests/fake_nmap.py`, `tests/test_sentinel_stop_during_scan.py` (aucun réseau).

### 3.2 Notes par famille

- **Découverte (`-sn`)** : utilisée par le pipeline, la baseline et le monitor. En non privilégié, Nmap ne fait plus d'ARP local et se rabat sur `connect()` 80/443 (`man nmap`) : c'est la cause directe de l'écart 23/11 hôtes.
- **TCP** : le profil `normal` ne force **ni `-sT` ni `-sS`**. Nmap choisit SYN si `euid == 0` (ou `--privileged`), connect sinon (`man nmap`). Le profil `stealth` force `-sS` et échoue donc sans privilèges.
- **UDP** : `-sU` est une technique raw. Le flag `--version-intensity` est présent **sans `-sV`** : il est inerte (défaut déjà documenté côté SCAN-01).
- **OS** : `-O` exige des privilèges raw ; l'échec est absorbé et l'hôte reste inventorié sans OS.
- **Interruption** : seuls les chemins passant `should_stop` sont coopérativement interruptibles (`core/process_control.py`). La baseline (`sentinel/baseline.py:101-103`) et le pipeline (`fingerprint` sans prédicat) ne le sont pas ; l'UDP ne l'est jamais (`subprocess.run` direct).
- **XML** : TCP pipeline/Sentinel disposent d'une barrière stricte (`_check_tcp_xml`, `scaninfo`, `extraports`, complétude) ; UDP n'a **aucune** validation de complétude — un XML valide mais incomplet reste interprété par le parseur.

---

## 4. Matrice options / fonctionnalités / privilèges

### 4.1 Faits locaux observés (lecture seule)

| Élément | Valeur observée | Preuve |
|---|---|---|
| Utilisateur d'audit | `uid=1000(anonymous)`, `euid=1000` | `id` |
| Capacités effectives | `CapEff: 0000000000000000` | `/proc/self/status` |
| Binaire Nmap | `/usr/bin/nmap`, `-rwxr-xr-x root:root` | `ls -l /usr/bin/nmap` |
| File capabilities Nmap | **aucune** | `getcap /usr/bin/nmap` (sortie vide) |
| Version Nmap | `7.94SVN`, compilé avec `libpcap-1.10.4`, `libdnet`, etc. | `env -u LD_LIBRARY_PATH nmap --version` |
| Sockets ICMP non privilégiés | `net.ipv4.ping_group_range = "1 0"` → aucun groupe autorisé | `cat /proc/sys/net/ipv4/ping_group_range` |
| `umask` de session | `002` | `umask` |
| Groupes de l'utilisateur | inclut `sudo`, `wireshark`, `libvirt`, `docker` | `id` |

### 4.2 Matrice modes × options

Légende : **D** = disponible, **L** = limité, **I** = indisponible, **?** = indéterminé sans test.

| Option | Utilisateur normal (observé : `CapEff=0`) | Utilisateur avec `cap_net_raw` (file caps) | Processus root | Notes |
|---|---|---|---|---|
| `-sn` (découverte) | **L** — `connect()` 80/443 uniquement ; pas d'ARP local ; ICMP non privilégié désactivé ici | **D** (avec `--privileged`/`NMAP_PRIVILEGED`) | **D** — ARP local + ICMP | `man nmap` : « When executed by an unprivileged user, only SYN packets are sent (using a connect call) to ports 80 and 443 » |
| `-sT` (connect) | **D** | **D** | **D** | Aucun privilège raw |
| `-sS` (SYN) | **I** — Nmap quitte si `euid != 0` et pas de `--privileged` | **D** avec `--privileged`/`NMAP_PRIVILEGED` | **D** | `man nmap` : types raw ; `--privileged` nécessaire avec capabilities |
| `-sU` (UDP) | **I** | **D** avec `--privileged` | **D** | Technique raw |
| `-sV` (version) | **D** — mais probes via connect ; résultats peuvent différer du SYN | **D** | **D** | Ne requiert pas raw en soi |
| `-O` (OS) | **I** | **D** avec `--privileged` | **D** | `man nmap` : OS detection requires root |
| `-oX` | **D** | **D** | **D** | Écriture XML |
| `-p` | **D** | **D** | **D** | Sélection de ports |
| `-Pn` | **D** | **D** | **D** | Désactive la découverte |
| `-T2/3/4` | **D** | **D** | **D** | Timing |
| `--version-intensity` | **D** (si `-sV`) / **inerte** sinon | **D** | **D** | Défaut du dépôt : présent sans `-sV` côté UDP |
| `--osscan-guess` | **I** sans `-O` | **D** avec `-O` | **D** | Sans effet sans OS detection |

### 4.3 Points de vigilance déterminants

1. **[F] File capabilities ≠ root pour Nmap.** `man nmap` précise que Nmap **quitte par défaut** si une opération privilégiée est demandée alors que `geteuid() != 0` ; `--privileged` (ou `NMAP_PRIVILEGED`) est requis pour exploiter des capabilities Linux. Une architecture « Option C » devra donc **aussi** passer ce flag.
2. **[F] Les capacités minimales usuelles** pour SYN/UDP/OS sont `cap_net_raw` (émission raw) et souvent `cap_net_admin` (certaines opérations réseau) ; `cap_net_bind_service` n'est utile que pour les ports < 1024 en bind. Le jeu exact doit être validé par distribution.
3. **[H] Une mise à jour du paquet Nmap remplace le binaire** : les file capabilities sont perdues silencieusement. La maintenance doit le détecter (doctor) et le documenter.
4. **[F] La présence dans le PATH ne prouve rien.** Incident documenté SCAN-01 : `nmap --version` échoue avec un `LD_LIBRARY_PATH` hérité de l'IDE (`SCAN-01-HOST-READINESS.md`), alors que le binaire est présent. Un diagnostic « présent » sans exécution de version est insuffisant.
5. **[H] `getcap` absent ≠ absence de capabilities.** L'outil peut manquer (`libcap2-bin`) sans que le binaire soit dépourvu de capabilities ; l'inspection de `/proc/self/status` et de `getxattr` peut être nécessaire.

---

## 5. Audit de `netlab doctor`

### 5.1 Comportement actuel

| Élément | Comportement | Référence |
|---|---|---|
| Orchestration | `check_environment()` : python, `nmap`, `enum4linux-ng`, `.netlab` | `core/dependencies.py:230-242` |
| Présence outil | `shutil.which` | `:90-111` |
| Version Nmap | `nmap --version` + regex `\d+\.\d+(\.\d+)?`, timeout 5 s | `:345-373` |
| Version inconnue | `present=True`, `version=None` (pas d'échec) — conforme à la décision propriétaire | `:114-138` |
| nmap absent | `present=False` → `environment_ready=False` → exit 1 | `:256-279`, `cli.py:236-250` |
| `.netlab` | `Path.home()/.netlab` créé si absent, test d'écriture par fichier sonde | `:168-227` |
| Options Nmap | **aucune vérification** | — |
| Privilèges / capabilities | **aucune vérification** | — |
| Couverture effective | **aucune** | — |
| Persistance / identité | **aucune** | — |
| Avertissement de mode | **aucun** | — |

### 5.2 Ce qui manque au regard de la décision propriétaire

- distinguer **disponible / limité / indisponible / indéterminé** pour chaque fonctionnalité ;
- signaler les fonctionnalités susceptibles d'échouer **sans invalider tout l'environnement** ;
- expliquer qu'un scan non privilégié et un scan privilégié **ne garantissent pas la même couverture** ;
- ne jamais présenter un scan à couverture réduite comme équivalent.

### 5.3 Méthodes de détection possibles et limites

| Méthode | Ce qu'elle prouve | Limites |
|---|---|---|
| `shutil.which("nmap")` | présence sur le PATH | ne prouve pas l'exécutabilité (libs, `LD_LIBRARY_PATH`) ni les options |
| `nmap --version` (rc, sortie, timeout) | binaire exécutable + version | ne prouve pas les techniques raw ; peut échouer pour raison d'environnement |
| `nmap --help` | options listées dans cette version | ne dit pas si l'utilisateur peut les utiliser ; sortie stable mais non contractuelle |
| `getcap <nmap>` | file capabilities du binaire | `getcap` peut être absent ; ne prouve pas l'usage effectif |
| `/proc/self/status` `CapEff` | capacités effectives du processus **actuel** | ne prouve pas celles du futur sous-processus si l'environnement change (sudo, setuid) |
| `os.getuid()` / `os.geteuid()` | identité réelle/effective | `euid=0` ne garantit pas toutes les options ; `euid≠0` avec caps peut suffire **avec** `--privileged` |
| Test réel d'une option | preuve fonctionnelle | **interdit** : c'est un scan réseau |

### 5.4 Structure cible proposée (non contractuelle)

Six couches, chacune avec un statut explicite :

1. **Tool availability** — binaire trouvé + exécutable (version lue).
2. **Version detection** — version connue / inconnue (avertissement, jamais échec).
3. **Option compatibility** — options attendues présentes dans `--help` (info seulement).
4. **Privilege readiness** — `euid`, `CapEff`, file caps, présence de `sudo` ; statut par fonctionnalité.
5. **Effective scan coverage** — synthèse : ce qui sera réellement exécuté (SYN/connect, UDP, OS, ARP).
6. **Persistency safety** — cohérence des résolveurs de chemins et propriété des répertoires.

Statuts proposés : `AVAILABLE`, `LIMITED`, `UNAVAILABLE`, `UNDETERMINED`.

### 5.5 Ce qui peut être certain vs inconnu

| Peut être affirmé sans réseau | Doit rester avertissement / inconnu |
|---|---|
| présence/version Nmap | comportement réel de Nmap sur une cible donnée |
| `euid`, `CapEff`, file caps | capacité effective d'un futur sous-processus après changement d'environnement |
| options listées par `--help` | compatibilité sémantique exacte avec la version installée |
| chemins résolus et propriétaires | accessibilité future si des fichiers ont été créés par un autre utilisateur |
| `umask` courant | permissions effectives des fichiers déjà existants (à inspecter) |

---

## 6. Audit des identités et variables d'environnement

### 6.1 Usages réels dans le code

| Mécanisme | Usage | Référence |
|---|---|---|
| `os.getuid()` | vérification d'appartenance du fichier de confiance SSH | `detect/default_creds.py:233` |
| `os.geteuid()` | refus des commandes `creds` sous root | `core/user_paths.py:32-36` |
| `SUDO_USER` | résolution du home de données | `core/database.py:64-71` |
| `SUDO_UID` | repli de résolution du home | `core/database.py:73-77` |
| `SUDO_GID` | **non utilisé** | — |
| `HOME` | repli sous sudo si résolution impossible | `core/database.py:79-83` |
| `Path.home()` | doctor, whitelist, rapports, cleanup | voir §7 |
| `pwd.getpwuid()` | home de données (sudo) et home credentials (euid) | `core/database.py:67-77`, `core/user_paths.py:60-73` |
| `getpass.getuser()` | **non utilisé** | — |
| `XDG_CONFIG_HOME` / `XDG_DATA_HOME` | **non utilisés** | — |

### 6.2 Matrice des contextes d'exécution

| Contexte | `HOME` | `SUDO_USER/UID` | Bases sessions/Sentinel | Whitelist / rapports / cleanup / doctor |
|---|---|---|---|---|
| Utilisateur normal | `/home/<user>` | absents | `/home/<user>/.netlab/...` | `/home/<user>/.netlab/...` |
| `sudo python cli.py` (défaut) | `/root` | présents | `/home/<user>/.netlab/...` | **`/root/.netlab/...`** |
| `sudo -H python cli.py` | `/root` | présents | `/home/<user>/.netlab/...` | **`/root/.netlab/...`** |
| `sudo -E python cli.py` | hérité (souvent `/home/<user>`) | présents | `/home/<user>/.netlab/...` | `/home/<user>/.netlab/...` (si `HOME` préservé) |
| Root direct (login) | `/root` | absents | `/root/.netlab/...` | `/root/.netlab/...` |
| `sudo` + venv | — | — | — | **`sudo sentinel` introuvable** : `secure_path` réinitialise le PATH |

### 6.3 Cas observé : `sudo sentinel` introuvable

**Fait [F]** : le point d'entrée existe (`pyproject.toml`, script `venv/bin/sentinel`), mais `sudo` réinitialise le PATH (`secure_path`), d'où `sudo: sentinel: commande introuvable`. Ce n'est pas un défaut SentinelX, mais cela montre qu'une architecture fondée sur `sudo` doit traiter **le PATH, l'interpréteur et le répertoire courant**.

### 6.4 Conséquence

**[F]** Le comportement change selon la variante `sudo` utilisée. `sudo -E` réduit le split-brain mais ne le supprime pas (variables non garanties, `HOME` dépendant de la politique sudo). **Aucun mode ne garantit aujourd'hui la cohérence complète.**

---

## 7. Audit des chemins de persistance

### 7.1 Tableau complet

| Ressource | Résolveur | Référence | Propriétaire sous `sudo` | Droits créés | Accès ultérieur utilisateur | Deux espaces possibles |
|---|---|---|---|---|---|---|
| Sessions NetLab | `_real_user_home()/".netlab/sessions"` | `core/database.py:115-133` | **root** (fichier SQLite) | fichier `0644` (défaut), dir `0775` avec umask 002 | lecture probable ; **écriture impossible** ; WAL/SHM problématiques | oui si `SUDO_*` absents (root direct) |
| Sentinel DB | `_real_user_home()/".netlab/sentinel"` | `core/database.py:1222-1240` | **root** | idem | idem | oui |
| Contrôle Sentinel (`control/`, lock) | `get_sentinel_db_path().parent/"control"` | `sentinel/lifecycle.py:160-190` | **root** | **`0700` dir / `0600` lock** | **inaccessible** (ni lecture ni traversée) | — |
| Whitelist Sentinel | `Path.home()/".netlab/baseline_whitelist.yaml"` | `sentinel/whitelist.py:50` | root | `0600` (écriture atomique) | **invisible** (fichier dans `/root`) | **oui** (split-brain) |
| Rapports (défaut) | `Path.home()/".netlab/reports"` | `cli.py:2274` | root | dir `0755`, fichier `0644` | lecture possible si chemin connu ; écriture non | **oui** |
| Cleanup | `Path.home()/".netlab/{sessions,reports}"` | `cleanup/artifact_detector.py:128,146` ; `cleanup/restore.py:181,193` | root | — | ne voit pas les données utilisateur | **oui** |
| Doctor `.netlab` | `Path.home()/".netlab"` + sonde d'écriture | `core/dependencies.py:168-227` | root | crée `/root/.netlab` | — | **oui** |
| Vault credentials | `real_user_home()/".netlab/credentials"` | `core/credential_vault.py:37,119` | **refusé** (`euid=0`) | `0700`/`0600` | conforme DEC-05 | non |
| `ssh_known_hosts` | `real_user_home()/".netlab"` | `detect/default_creds.py:221-222` | **refusé** (chemin credentials) | `0600` | conforme | non |
| `config.yaml` | `Path(__file__).parent/"config.yaml"` | `cli.py:2570-2597` | fichier du dépôt (root peut l'écrire) | dépend du fichier existant | inchangé | non (chemin dépôt) |
| Logs | **aucun fichier** — Rich console uniquement | `core/logger.py` | — | — | — | — |
| Cache | **aucun usage XDG** | — | — | — | — | — |

### 7.2 Constat central : split-brain de persistance

**[F]** Sous `sudo` par défaut, une même exécution peut écrire :
- les **bases** dans `/home/<user>/.netlab/` (via `SUDO_USER`) ;
- la **whitelist**, les **rapports par défaut** et les opérations **cleanup/doctor** dans `/root/.netlab/` (via `Path.home()`).

C'est exactement le scénario 5/6 de la mission : **données concurrentes et états incohérents**, sans erreur visible.

### 7.3 Permissions observées sur le poste d'audit

| Chemin | Mode | Propriétaire |
|---|---|---|
| `~/.netlab` | `drwxrwxr-x` | `anonymous:anonymous` |
| `~/.netlab/sessions` | `drwxrwxr-x` | `anonymous:anonymous` |
| `~/.netlab/sentinel` | `drwxrwxr-x` | `anonymous:anonymous` |
| `~/.netlab/reports` | `drwxrwxr-x` | `anonymous:anonymous` |
| `~/.netlab/sentinel/control` | `drwx------` | `anonymous:anonymous` |
| Bases de session (échantillon) | `-rw-r--r--` | `anonymous:anonymous` |
| Base de run Sentinel (échantillon) | `-rw-------` | `anonymous:anonymous` |

**Lecture [H] :** si ces mêmes fichiers étaient créés par root, l'utilisateur perdrait l'écriture (bases) et l'accès au répertoire de contrôle (`0700`). Un `sentinel start` utilisateur ultérieur échouerait ; `sentinel status`/`stop` pourraient échouer dès l'ouverture du lock.

---

## 8. Analyse de `network_id` et des baselines

### 8.1 Formule et dépendances

`network_id = SHA-256(f"{target_network}|{gateway_ip}|{gateway_mac}".lower())[:12]` (`sentinel/baseline.py:58-79`).

| Champ | Source | Dépend des privilèges ? |
|---|---|---|
| `target_network` | argument CLI (CIDR) | non |
| `gateway_ip` | `ip route show <cidr>` puis route par défaut (`:192-285`) | non (lecture de la table de routage) |
| `gateway_mac` | cache ARP (`arp -n` puis `ip -4 neigh`) (`:332-350`) | **indirectement oui** : un scan privilégié peuple le cache ARP ; un cache vide donne `""` |

### 8.2 Ce qui change avec les privilèges

| Élément | Effet d'un passage non privilégié → privilégié | Effet inverse |
|---|---|---|
| Hôtes découverts (`-sn`) | **+** (ARP local) → `new_host` | **−** (connect 80/443 seulement) |
| Ports TCP | SYN vs connect : états et services peuvent différer | idem |
| UDP | disponible | **indisponible** (`-sU` refusé) |
| OS | disponible | **indisponible** (hôte conservé sans OS) |
| Absence d'hôte | ARP `NOT_OBSERVED` possible | ARP `ERROR` → **aucune conclusion** (protecteur) |
| Cache ARP / `gateway_mac` | cache peuplé → identité stable | cache vide → **identité possiblement différente** |

### 8.3 Ce qui ne change pas

- La formule `network_id` elle-même.
- Le gate TCP (`parse_sentinel_open_ports`) : un scan connect **complet** est accepté comme un scan SYN complet.
- Les règles de différé : un scan incomplet ne remplace jamais une baseline par `[]`.

### 8.4 Conséquence centrale

**[F]** SentinelX ne peut pas distinguer, dans l'état actuel, « port réellement fermé » de « port non observé à cause d'une technique de scan différente », **dès lors que les deux scans sont jugés complets par le XML**. C'est le cœur du risque de contamination.

---

## 9. Scénarios de contamination

### 9.1 Tableau des huit scénarios

| # | Scénario | Identité | Visibilité | Persistance | Conséquences probables |
|---|---|---|---|---|---|
| 1 | non privilégié → privilégié | stable (sauf cache ARP vide) | **+** hôtes/ports/OS | identique | `new_host`, `new_port`, changements de service ; pas de perte de baseline si pas de relearn |
| 2 | privilégié → non privilégié | stable (sauf cache ARP) | **−** hôtes | identique | hôtes non découverts ; **avec `--relearn` : entrées de baseline supprimées** → hôtes « absents » ; `port_not_open` possibles |
| 3 | UDP privilégié → UDP non privilégié | sans objet (pas de baseline UDP) | UDP indisponible | sessions distinctes | `UdpScanFailed` → `scan_outcome=failed` (pas de faux zéro) ; VERIFY UDP = FAILED |
| 4 | TCP SYN → TCP connect | stable | états/services possiblement différents | identique | `port_not_open`/`new_port` sans changement réel ; preuve de fermeture seulement si `closed` explicite |
| 5 | normal → application entière `sudo` | stable (sauf cache ARP) | **+** | **split-brain** | bases dans le home utilisateur mais créées root ; whitelist/rapports/cleanup dans `/root` ; perte d'écriture utilisateur |
| 6 | application `sudo` → normal | stable | **−** | **split-brain** | bases root-owned : écriture impossible ; `control/` `0700` root : status/stop en échec |
| 7 | alternance répétée | stable (sauf cache ARP) | variable | **split-brain** | verrouillage après la première écriture root ; données non fusionnées |
| 8 | base créée par root puis réutilisée utilisateur | stable | identique | **accès dégradé** | lecture parfois possible ; WAL/SHM non créables ; `findings list` (mode=ro) peut échouer selon l'état des sidecars |

### 9.2 Analyse par type de conséquence

| Conséquence | Mécanisme | Protection actuelle |
|---|---|---|
| **Ports observés** | comparaison `known_open` vs `present` sur scans « complets » | gate XML seulement ; **aucune provenance** |
| **États de ports** | `PortState` (OPEN/CLOSED/FILTERED/UNCERTAIN) | présent en mémoire, **non persisté** dans la baseline |
| **Host observations** | ping + ARP | ARP `ERROR` → pas de conclusion (protecteur) |
| **Findings** | sessions d'audit, VERIFY | VERIFY échoue explicitement si le contrôle échoue |
| **Événements** | `events.details` | D5-B n'attache une preuve que sur `closed` explicite |
| **Notifications** | quota 3/60 min (`sentinel/notifications.py:7-8`) | indépendant des privilèges, mais les événements faux consomment le quota |
| **Historiques** | `assets`, `events`, baseline | les hôtes retirés de la baseline restent dans `assets`/`events` |
| **Scores** | recalculés à partir des Findings | un faux Finding fausse le score |
| **Baseline** | remplacement sur `--relearn` | **pas de protection contre la perte d'hôtes non découverts** |
| **Permissions SQLite** | création par root | **aucune protection** |

### 9.3 Mécanismes protecteurs existants (à conserver)

1. Scan incomplet → jamais `[]` (`sentinel/baseline.py:620-664`).
2. ARP `ERROR` → aucune conclusion d'absence (`sentinel/sentinel_manager.py:646-650`).
3. UDP refusé → `UdpScanFailed`, pas « zéro port » (`detect/udp_scan.py:132-134`).
4. TCP strict : rc≠0 → échec, jamais de sortie partielle (`detect/tcp_scan.py:447-477`).
5. D5-B : preuve de fermeture seulement sur `closed` explicite.
6. Verrou réseau exclusif (`sentinel/lifecycle.py`).

### 9.4 Mécanismes manquants

1. **Contexte de scan persisté** (mode, privilèges, techniques, options, complétude).
2. **Règle de non-comparabilité** entre contextes différents.
3. **Blocage ou avertissement** avant `--relearn` dans un contexte différent du dernier connu.
4. **Détection de propriété** des bases/verrous avant écriture.
5. **Cohérence des résolveurs** (`Path.home()` vs `_real_user_home()`).
6. **Diagnostic de couverture** dans `doctor`.

---

## 10. Comparatif des architectures

### 10.1 Option A — Application entière sous `sudo`

**Fonctionnement :** `sudo sentinel scan …` ; tous les modules, la persistance et les sous-processus tournent en root.

**Avantages :** simplicité d'invocation ; toutes les techniques disponibles ; pas de modification du code pour l'élévation.

**Risques majeurs :**
- **split-brain** décrit en §7 (bases dans le home utilisateur, whitelist/rapports/cleanup dans `/root`) ;
- bases et verrous **root-owned** → l'utilisateur ne peut plus écrire/contrôler ;
- `SUDO_USER` non défini en root direct → **second espace** `/root/.netlab` ;
- PATH/venv réinitialisés (`sudo sentinel` introuvable) ;
- surface de sécurité élargie (toute l'application en root).

### 10.2 Option B — Application normale, élévation limitée au processus Nmap

**Fonctionnement :** SentinelX reste utilisateur ; le sous-processus Nmap est lancé via `sudo` (ou un helper) uniquement pour les techniques privilégiées.

**Points à traiter :**
- **mot de passe** : `sudo` interactif ; sinon NOPASSWD (décision sécurité) ou askpass ;
- **stdin/stdout/stderr** : Nmap écrit le XML sur stdout ; `sudo` peut polluer/fermer les flux ; utiliser `-oX -` et valider le XML ;
- **timeouts et Ctrl+C** : le processus enfant est dans un groupe de processus différent (sudo) ; `_stop_child()` (`core/process_control.py:92-98`) ne tue que `sudo`, pas nécessairement Nmap ;
- **environnement** : `sudo` réinitialise l'environnement (`PATH`, `LD_LIBRARY_PATH`) — peut casser Nmap (incident SCAN-01) ;
- **sécurité des arguments** : liste d'arguments (pas de shell) à conserver ; valider la cible ;
- **repli** : sans privilèges, revenir à un mode explicite « couverture réduite », jamais silencieux.

**[F] `core/process_control.py` n'est pas compatible tel quel** : il lance `cmd` directement, sans notion d'élévation, et son arrêt ne couvre pas un enfant élevé.

### 10.3 Option C — File capabilities sur le binaire Nmap

**Fonctionnement :** `setcap cap_net_raw,cap_net_admin+ep /usr/bin/nmap` (jeu exact à valider) ; SentinelX reste utilisateur.

**Points à traiter :**
- **[F] `--privileged` / `NMAP_PRIVILEGED` requis** car `euid != 0` (man nmap) ;
- **mise à jour du paquet** : capabilities perdues ;
- **sécurité** : tout utilisateur du système peut faire des scans raw ;
- **portabilité** : Linux uniquement ;
- **maintenance** : procédure d'installation/documentation, vérification par `doctor`.

### 10.4 Option D — Autre architecture minimale

Deux variantes minimales, sans daemon ni broker :

1. **Mode explicitement non privilégié** : SentinelX assume la couverture réduite, la documente, et **refuse les comparaisons** avec un contexte privilégié. Aucune élévation intégrée. C'est la variante la plus simple et la plus sûre à court terme.
2. **Helper d'élévation borné** (script dédié autorisé par sudoers, arguments restreints) : équivalent à B mais avec une surface sudoers plus étroite. Complexité supérieure ; à n'envisager que si B est retenu.

### 10.5 Tableau comparatif obligatoire

| Critère | Option A (sudo app) | Option B (sudo Nmap) | Option C (file caps) | Option D (mode explicite) |
|---|---|---|---|---|
| Séparation des privilèges | **Faible** (tout root) | **Bonne** (seul Nmap élevé) | **Moyenne** (binaire élevé pour tous) | **Maximale** (aucune élévation) |
| Protection des baselines | **Faible** (split-brain, root-owned) | **Bonne** si chemins corrigés | **Bonne** | **Bonne** |
| HOME et chemins | **Incohérents** (`Path.home` vs `SUDO_USER`) | Identiques à l'utilisateur | Identiques à l'utilisateur | Identiques à l'utilisateur |
| Propriété des DB | **root** | utilisateur | utilisateur | utilisateur |
| Gestion sudo | implicite, PATH cassé | mot de passe / NOPASSWD / askpass | aucune (setcap) | aucune |
| Résultats XML | corrects mais processus root | corrects si flux propres | corrects | corrects (couverture réduite) |
| Compatibilité Linux | oui | oui | **oui, spécifique** | oui |
| Compatibilité Windows | non (modèle différent) | non | non | oui (mais couverture différente) |
| Complexité V1 | **faible** | **moyenne à élevée** | moyenne (installation) | **faible** |
| Maintenance | risque de dérive des données | suivi sudoers/askpass | **capabilities perdues aux mises à jour** | documentation de couverture |
| Risques de sécurité | **élevés** | moyens (sudo borné) | **moyens à élevés** (binaire partagé) | **faibles** |

### 10.6 Points bloquants par option

| Option | Bloquant avant adoption |
|---|---|
| A | corriger tous les résolveurs ; politique de propriété ; accepter root global |
| B | compatibilité `process_control` (signaux, flux, timeouts) ; politique de mot de passe ; validation XML |
| C | `--privileged` ; procédure de mise à jour ; décision de sécurité système |
| D | accepter une couverture réduite **explicite** ; règles de non-comparaison |

---

## 11. Proposition de fonctionnement cible (non contractuelle)

### 11.1 Contexte de scan

**[R]** Enregistrer, pour chaque exécution de scan, un objet `ScanContext` contenant au minimum :

| Champ | Exemple | Source |
|---|---|---|
| `execution_mode` | `unprivileged` / `privileged` / `capabilities` | `euid`, `CapEff`, file caps |
| `privileges_effective` | `uid=1000`, `CapEff=0` | processus |
| `techniques_requested` | `-sV`, `-sU`, `-O`, `-sn` | construction de commande |
| `techniques_effective` | `connect`, `udp`, `os` | **à déterminer** (pas de test réseau : déduire des capacités + rc) |
| `options` | profil, ports, `-Pn` | configuration |
| `completeness` | `COMPLETE` / `INCOMPLETE` / `FAILED` | XML / rc |
| `failure_reasons` | `privilege`, `timeout`, `xml`, `network` | gestion d'erreur |

### 11.2 Où stocker — options et coûts

| Option | Avantage | Coût / risque |
|---|---|---|
| **A. Étendre `scan_outcomes`** (sessions) | centralisé, déjà présent | **changement de schéma + migration** → décision requise |
| **B. `events.details`** (Sentinel) | pas de migration, déjà JSON | sémantique d'événement à définir ; taille |
| **C. Fichier JSON par exécution** (`~/.netlab/context/…`) | zéro migration | nouveau chemin, cycle de vie, permissions |
| **D. En mémoire + affichage seul** | zéro persistance | ne permet pas la comparaison inter-exécutions |

**Aucune option n'est retenue ici.** La décision appartient au propriétaire.

### 11.3 Règles de comparaison proposées

1. Si `ScanContext` diffère (mode/techniques/options), **ne pas comparer** les ports comme des transitions réseau.
2. Marquer les observations comme `NOT_COMPARABLE` ou `INCOMPLETE` plutôt que `new_port`/`port_not_open`.
3. Interdire `--relearn` silencieux dans un contexte différent du dernier contexte connu : demander confirmation explicite.
4. Ne jamais convertir une absence d'observation en preuve d'absence.
5. Conserver D5-B : preuve de fermeture seulement sur `closed` explicite.

### 11.4 `doctor` cible (six couches)

Voir §5.4. Ajouter un **avertissement de mode** : « Dernier scan enregistré : privilégié ; exécution actuelle : non privilégié → couverture non comparable. »

Le diagnostic doit rester :
- sans scan réseau ;
- sans élévation ;
- sans demande de mot de passe ;
- sans modification de capabilities ;
- sans écriture dans les baselines.

### 11.5 Messages utilisateur (proposition)

- `TCP SYN : INDISPONIBLE — raw sockets non disponibles. Le scan utilisera connect() (couverture réduite).`
- `UDP : INDISPONIBLE — -sU nécessite des privilèges raw.`
- `OS detection : INDÉTERMINÉ — capacité non vérifiable sans test réseau.`
- `Attention : le dernier scan de ce réseau a été exécuté avec des privilèges différents. Les résultats ne sont pas directement comparables.`

### 11.6 Hors périmètre de cette proposition

- Nouvelle commande CLI ou nouveau schéma (décision propriétaire).
- Modification du contrat `Finding`.
- Migration de données.
- Support Windows/Administrator.

---

## 12. Risques et points non vérifiés

| # | Risque / point | Statut | Confiance |
|---|---|---|---|
| 1 | Comportement exact de Nmap selon version/distribution pour `-sU`/`-O` non privilégiés | **[?]** non testé (interdit) | moyenne |
| 2 | `gateway_mac` vide → `network_id` différent | **[H]** déduit du code | moyenne |
| 3 | Perte d'entrées de baseline lors d'un `--relearn` non privilégié (hôtes non découverts) | **[F]** déduit de `learn_baseline` | haute (code) / à confirmer labo |
| 4 | Échec d'écriture SQLite utilisateur après création root (WAL/SHM) | **[H]** permissions | moyenne |
| 5 | Échec `sentinel status/stop` après contrôle `0700` root | **[H]** permissions | moyenne |
| 6 | `sudo sentinel` introuvable (PATH) | **[F]** observé | haute |
| 7 | `LD_LIBRARY_PATH` cassant Nmap | **[F]** documenté SCAN-01 | haute |
| 8 | File caps + `--privileged` | **[F]** man nmap | haute |
| 9 | Perte des capabilities à la mise à jour du paquet | **[H]** comportement packaging | moyenne |
| 10 | Effet d'un `--relearn` sur les événements/historiques (pas seulement la baseline) | **[H]** | moyenne |
| 11 | Comportement Ctrl+C sur UDP (`subprocess.run` direct) | **[?]** | faible |
| 12 | Portabilité Windows (Npcap/Administrator) | **[?]** hors périmètre | — |
| 13 | Politique sudo du poste (NOPASSWD, timestamp) | **[?]** non inspectée | — |

---

## 13. Décisions attendues du propriétaire

1. **Architecture d'exécution** : A (sudo app), B (sudo Nmap), C (file caps), D (mode explicite / helper borné).
2. **Politique sudo** : mot de passe interactif, NOPASSWD borné, ou aucune élévation intégrée.
3. **Stockage du `ScanContext`** : `scan_outcomes`, `events.details`, fichier JSON, ou mémoire seule.
4. **Règles de comparaison inter-contextes** : blocage, `NOT_COMPARABLE`, ou avertissement seul.
5. **Politique `--relearn`** : confirmation obligatoire en cas de changement de contexte, ou blocage.
6. **Statuts `doctor`** : libellés et seuils (disponible/limité/indisponible/indéterminé).
7. **Cohérence des résolveurs** : étendre `_real_user_home()` à doctor/whitelist/rapports/cleanup, ou documenter l'incompatibilité.
8. **Périmètre V1** : Windows, IPv6, capabilities par distribution.
9. **Autorisation d'implémentation** : aucune tant que 1–8 ne sont pas tranchées.

---

## 14. Tests existants exécutés et résultats

| Commande | Résultat | Réseau | Notes |
|---|---|---|---|
| `PYTHONDONTWRITEBYTECODE=1 venv/bin/python -m pytest -q -p no:cacheprovider tests/test_cli_doctor.py tests/test_dependencies.py` | **24 passed**, 3,24 s, rc 0 | aucun | tests mockés, sortie locale uniquement |

**Aucun autre test n'a été exécuté.** En particulier : aucun test de pipeline réel, aucun test Sentinel complet, aucun scan, aucune exécution sous `sudo`, aucun `setcap`.

**Commandes d'inventaire système exécutées (lecture seule) :** `id`, `ls -l /usr/bin/nmap`, `getcap /usr/bin/nmap`, `grep CapEff /proc/self/status`, `env -u LD_LIBRARY_PATH nmap --version`, `cat /proc/sys/net/ipv4/ping_group_range`, `umask`, `stat` sur `~/.netlab`, `zcat /usr/share/man/man1/nmap.1.gz | grep`.

---

## 15. Empreinte du rapport

Le rapport a été écrit en une passe, puis son empreinte SHA-256 a été calculée **sans modification ultérieure du fichier**. La valeur exacte est reportée dans le compte rendu de mission (section « Livrable »).

Vérification :

```bash
sha256sum agent-exchange/tool-01/TOOL-01-PRIVILEGE-LAUNCH-AUDIT.md
```

Toute modification du fichier invalide l'empreinte reportée.

---

## Annexe A — Extraits de preuves système

```text
$ id
uid=1000(anonymous) gid=1000(anonymous) groupes=...,27(sudo),127(wireshark),...

$ ls -l /usr/bin/nmap
-rwxr-xr-x 1 root root 2866992 avril  1  2024 /usr/bin/nmap

$ getcap /usr/bin/nmap
(sortie vide)

$ grep -E '^Cap(Eff|Prm|Bnd)' /proc/self/status
CapPrm: 0000000000000000
CapEff: 0000000000000000
CapBnd: 000001ffffffffff

$ env -u LD_LIBRARY_PATH nmap --version
Nmap version 7.94SVN ( https://nmap.org )
Platform: x86_64-pc-linux-gnu
Compiled with: liblua-5.4.6 openssl-3.0.13 libssh2-1.11.0 libz-1.3 libpcre2-10.42 libpcap-1.10.4 nmap-libdnet-1.12 ipv6

$ cat /proc/sys/net/ipv4/ping_group_range
1	0

$ umask
002
```

Extraits pertinents de `man nmap` :

- « Most of the scan types are only available to privileged users… they send and receive raw packets, which requires root access on Unix systems. »
- « By default, Nmap performs a SYN Scan, though it substitutes a connect scan if the user does not have proper privileges… unprivileged users can only execute connect and FTP bounce scans. »
- Découverte : « When executed by an unprivileged user, only SYN packets are sent (using a connect call) to ports 80 and 443… When a privileged user … ARP requests are used. »
- `--privileged` : « By default Nmap quits if such operations are requested but geteuid is not zero… useful with Linux kernel capabilities. »

---

## Annexe B — Sources inspectées

**Code :**
`core/process_control.py`, `core/dependencies.py`, `core/database.py`, `core/user_paths.py`, `core/credential_vault.py`, `core/logger.py`, `cli.py`, `detect/tcp_scan.py`, `detect/udp_scan.py`, `detect/default_creds.py`, `detect/misconfig_detection.py`, `recon/device_fingerprint.py`, `sentinel/baseline.py`, `sentinel/monitor.py`, `sentinel/sentinel_manager.py`, `sentinel/lifecycle.py`, `sentinel/whitelist.py`, `sentinel/arp_probe.py`, `sentinel/notifications.py`, `cleanup/artifact_detector.py`, `cleanup/restore.py`, `reports/generator.py`, `config.yaml`, `pyproject.toml`.

**Tests :**
`tests/test_cli_doctor.py`, `tests/test_dependencies.py` (exécutés) ; `tests/test_scan_outcomes.py`, `tests/test_sentinel_stop_during_scan.py`, `tests/fake_nmap.py` (lus, non exécutés).

**Documents :**
`docs/project-reference/README.md`, `docs/MASTER-REFERENCE.md`, `docs/IMPLEMENTATION-TRACKING.md`, `agent-exchange/scan-01/SCAN-01-HOST-READINESS.md`, `agent-exchange/scan-01/SCAN-01-PRIVILEGE-FIREWALL-REVIEW.md`, `agent-exchange/scan-01/SCAN-01-LAB-INVENTORY_Mistral.md`.

**Système (lecture seule) :** `man nmap`, `nmap --help`, `nmap --version`, `getcap`, `/proc/self/status`, `ping_group_range`, `stat`.

---

## Annexe C — Glossaire

| Terme | Sens |
|---|---|
| **Raw socket** | Socket nécessitant des privilèges (root ou `cap_net_raw`) pour forger/lire des paquets. |
| **Connect scan (`-sT`)** | TCP via `connect()` : aucun privilège raw. |
| **SYN scan (`-sS`)** | TCP semi-ouvert via paquets forgés : privilèges raw. |
| **UDP scan (`-sU`)** | Envoi UDP brut : privilèges raw. |
| **OS detection (`-O`)** | Analyse de la pile IP : privilèges raw. |
| **File capabilities** | Capacités attachées à un binaire (`setcap`), indépendantes de l'UID. |
| **`CapEff`** | Ensemble des capacités effectives du processus. |
| **Split-brain** | Deux espaces de données créés par deux contextes d'exécution différents. |
| **`network_id`** | Hash stable de `(CIDR, gateway_ip, gateway_mac)`. |
| **`scan_outcomes`** | Table des résultats par hôte/module (`completed`/`failed`/`cancelled`). |
