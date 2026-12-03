# SENTINELX — TOOL-01 : proposition d'architecture V2 (après contre-audit)

> **Statut : révision documentaire READ-ONLY — aucune implémentation, aucun schéma modifié.**
> **Date :** 2026-11-27
> **Branche :** `a4-arena` — **HEAD :** `163a73ceb9d20bc295b1f7f4a27169c0081ea7a3`
> **Remplace :** `TOOL-01-ARCHITECTURE-PROPOSAL.md` (V1, **conservée intacte** — SHA `0b0ad993bc10cf00f6f4e977867167e0efc845b0b4a1f93c89e09db52e779929`).
> **Rapports parents (intacts) :**
> - `TOOL-01-PRIVILEGE-LAUNCH-AUDIT.md` — SHA `0b2247034e55d1920765000b1d3885fb9cc19e853e7240317e6ad9ffc0cb71d8`
> - `TOOL-01-NETWORK-ID-STABILITY-ADDENDUM.md` — SHA `9212cb784ef04bbb4b73dfddf6966e1e596c26c70e818a0f4001512e48b272e5`
> **Objet :** intégrer les blocages B-01…B-05, les majeurs M-01…M-05, les compléments Mod/Min et les critiques ChatGPT, sans rouvrir les décisions propriétaire.

## Note de disponibilité des sources

Le rapport Antigravity `TOOL-01` et la revue ChatGPT ne sont **pas présents dans le workspace** à la date de rédaction (seuls les rapports Arena et SCAN-01 y figurent). La matrice de réponse (`TOOL-01-REVIEW-RESPONSE-MATRIX.md`) traite donc :

- **B-01…B-05, M-01…M-05 et les critiques ChatGPT** à partir de l'énumération fournie dans la mission ;
- **Mod-01…Mod-03 et Min-01** comme **non évaluables en détail faute de source**, avec un engagement de reprise dès transmission — aucune réponse n'est inventée.

Cette limite est reportée en §13 et dans les arbitrages (§14).

## Conventions

| Marqueur | Sens |
|---|---|
| **[F]** | Fait vérifié dans le code, les tests ou par lecture seule. |
| **[H]** | Hypothèse à tester en laboratoire. |
| **[P]** | Proposition de conception non approuvée. |
| **V1→V2** | Changement par rapport à la V1, détaillé dans le changelog. |

---

## 1. Décisions propriétaire déjà établies

| # | Décision | Statut V2 |
|---|---|---|
| D1 | Nmap est le moteur de scan non négociable de la V1. | Conservée |
| D2 | L'absence de Nmap est bloquante pour les fonctionnalités de scan. | Conservée |
| D3 | Une version Nmap indétectable produit un avertissement, pas un échec. | Conservée |
| D4 | `doctor` distingue : outil, version, options, privilèges, couverture, persistance. | Conservée et précisée (§9) |
| D5 | L'insuffisance de privilèges pour une fonctionnalité n'invalide pas tout l'environnement. | Conservée ; étendue aux outils externes (`enum4linux-ng`) sous arbitrage §14 |
| D6 | `sentinel scan` non privilégié ≠ privilégié en couverture/résultats. | Conservée (§5, §9) |
| D7 | Baseline réseau unique, enrichie par plusieurs contextes. | Conservée (§8) |
| D8 | Provenance et complétude conservées. | Conservée, granularité **par port** (§6) |
| D9 | Un scan inférieur ne dégrade jamais une observation fiable supérieure. | Conservée (§8) |
| D10 | Comparaison bloquée ou `NOT_COMPARABLE` si couvertures incompatibles. | Conservée (§7) |
| D11 | Changement réel de passerelle → nouveau `network_id` possible, sans migration. | Conservée ; **relève de SENTINEL-NETID-01** |
| D12 | Le changement de privilèges ne modifie jamais `network_id`. | Conservée (§5.8) |
| D13 | **Windows reste dans le périmètre V1.** | **Rétablie** — la V1 l'avait exclu à tort (§4, §5) |
| D14 | Règles SENTINEL-NETID-01 : UNKNOWN ≠ CHANGED ; réutilisation seulement sur correspondance fiable et non ambiguë ; ambiguïté → UNKNOWN ; pas de nouvelle baseline automatique ; changement réel → nouvel ID possible. | Intégrées telles quelles (§5.8, §6.7) |

---

## 2. Synthèse des constats vérifiés et corrections

### 2.1 Faits établis (inchangés)

| # | Constat | Référence | Confiance |
|---|---|---|---|
| F1 | Aucune élévation de privilèges dans le code ; Nmap hérite du processus. | `detect/tcp_scan.py:427`, `detect/udp_scan.py:168`, `recon/device_fingerprint.py:177,195`, `core/process_control.py:54-56,67` | haute |
| F2 | Sans privilèges, Nmap utilise connect et pas d'ARP local. | `man nmap` | haute |
| F3 | `-sS`, `-sU`, `-O` exigent raw ; avec caps, `--privileged`/`NMAP_PRIVILEGED` requis si `euid != 0`. | `man nmap` | haute |
| F4 | Les bases sessions/Sentinel utilisent `SUDO_USER`/`SUDO_UID`. | `core/database.py:56-88` | haute |
| F5 | `doctor`, whitelist, rapports par défaut, cleanup utilisent `Path.home()` sans résolution sudo. | `core/dependencies.py:168-174`, `sentinel/whitelist.py:50`, `cli.py:2274`, `cleanup/artifact_detector.py:128,146` | haute |
| F6 | Aucun `chmod`/`umask` sur les bases ; contrôle Sentinel `0700`/`0600`. | `sentinel/lifecycle.py:160-190` ; `stat` | haute |
| F7 | Baseline : `ports`, `mac`, `last_scan` — aucune provenance. | `core/database.py:1327-1339` | haute |
| F8 | `scan_outcomes` : 4 colonnes seulement. | `core/database.py:282-299,765-810` | haute |
| F9 | `network_id = SHA-256(CIDR|gateway_ip|gateway_mac)[:12]`. | `sentinel/baseline.py:58-79` | haute |
| F10 | MAC vide → ID distinct (testé). | `sentinel/baseline.py:343-377`, `tests/test_sentinel_baseline.py:362-365` | haute |
| F11 | `sentinel_has_conflicting_baseline` ne voit que la base courante. | `core/database.py:1833-1854` | haute |
| F12 | Le scanner/rapports/VERIFY n'utilisent pas `network_id`. | `cli.py:905-1720`, `reports/generator.py` | haute |
| F13 | `sentinel/arp_probe.py` utilise **Scapy** raw ARP, indépendamment de Nmap. | `sentinel/arp_probe.py:67-110` | haute |
| F14 | `sentinel_save_baseline_entry` et `save_scan_outcome` utilisent `INSERT OR REPLACE` avec une liste de colonnes fermée. | `core/database.py:803,1392` | haute |
| F15 | `pwd` est importé sous garde ; `geteuid` est lu via `getattr`. | `core/database.py:34-37`, `core/user_paths.py:34-35` | haute |
| F16 | `enum4linux-ng` est invoqué avec `-A -oJ <base> <ip>` dans son propre venv. | `detect/smb_enum.py:203-240` | haute |

### 2.2 Corrections apportées à la V1

| # | Correction | V1 disait | V2 corrige | Justification |
|---|---|---|---|---|
| C-01 | **`LD_LIBRARY_PATH`** | « peut casser Nmap » (causalité large) | C'est un **symptôme** : un chemin de bibliothèques hérité (IDE/conda) fait résoudre une `libstdc++` incompatible (`GLIBCXX` manquant). La correction est un **environnement de sous-processus contrôlé** (§5.5), pas un `env -u` ad hoc. | `SCAN-01-HOST-READINESS.md` C-002/C-003 ; `SCAN-01-LAB-INVENTORY_Mistral.md` (GLIBCXX) |
| C-02 | **`doctor` read-only** | supposait le diagnostic sans écriture | Le code **écrit** `.doctor_write_probe` (`core/dependencies.py:216-227`). V2 spécifie `os.access` (indicatif) + `stat`, et une sonde **optionnelle** explicite. | `core/dependencies.py:216-227` ; critique ChatGPT |
| C-03 | **UDP `COMPLETE`** | un XML UDP valide pouvait être traité comme complet | **Aucun `COMPLETE` UDP sans preuve de complétude** (§6.6) ; sinon `INCOMPLETE`/`UNDETERMINED`. L'implémentation du gate relève de SCAN-01. | `detect/udp_scan.py:197-270` ; M-02 |
| C-04 | **Scapy** | implicitement fondu dans « privilèges Nmap » | **Deux moteurs de privilèges distincts** : Nmap et Scapy (§5.1). | `sentinel/arp_probe.py` ; B-02 |
| C-05 | **Windows** | exclu de la V1 | **Windows reste dans le périmètre** (D13) ; les fonctions privilégiées y sont `LIMITED`/`UNDETERMINED`, jamais un crash. | B-01 |
| C-06 | **UPSERT** | `merge()` conceptuel | `INSERT OR REPLACE` **réinitialise** les colonnes non listées (ex. `services="{}"`). V2 impose un **UPSERT explicite** (`ON CONFLICT … DO UPDATE`) incluant le contexte. | `core/database.py:803,1392` ; critique ChatGPT |
| C-07 | **`os.access()`** | présenté comme preuve d'écriture | **Indicatif seulement** (ACL, Windows, ids effectifs) ; jamais une garantie. | critique ChatGPT |
| C-08 | **Rang global** | suggérait un rang de couverture global | **Aucun rang global inter-protocoles** ; rangs par `(protocole, technique)`. TCP et UDP ne se comparent pas. | critique ChatGPT |
| C-09 | **Comparabilité vs enrichissement** | mélangés dans `merge()` | **Séparés** : `compare()` (décision) puis `enrich()` (fusion), jamais l'inverse. | critique ChatGPT |
| C-10 | **Provenance** | par scan | **Par observation de port** (`ObservationOrigin` attaché au port), plus un contexte de scan. | critique ChatGPT |
| C-11 | **`doctor` enum4linux-ng** | mentionné sans contrat | Conservé comme **outil de la fonctionnalité SMB**, avec vérification de `-A` et `-oJ` ; son absence ne doit pas forcément invalider tout l'environnement (arbitrage §14). | B-05 |
| C-12 | **Détection des privilèges de l'enfant** | supposait le parent représentatif | Le privilège effectif de l'
enfant n'est **jamais prouvé par le parent** ; dérivation post-lancement (`scaninfo type`, rc) ou `UNDETERMINED`. | critique ChatGPT |

---

## 3. Comparatif des architectures (révisé)

### 3.1 Option A — application entière sous `sudo`

Rejetée (inchangé) : split-brain de chemins (F4/F5), bases root-owned (F6), PATH/venv réinitialisés, surface root globale. **Aucune exécution complète sous `sudo` n'est déclarée sûre sans démonstration — et la démonstration contredit cette option.**

### 3.2 Option B — `sudo` limité au sous-processus Nmap

Non retenue pour la V1, **mais réévaluable** via l'adaptateur §5.4. Incompatibilités démontrées :

- `core/process_control.py:42-56` lance `cmd` directement ; `_stop_child()` (`:92-98`) ne gère pas un enfant élevé ;
- `sudo` peut fermer/polluer stdout (XML) et stderr ;
- `sudo` réinitialise l'environnement (PATH, `LD_*`) — C-01 ;
- le mot de passe/askpass crée un état interactif non testable de façon déterministe.

### 3.3 Option C — file capabilities Linux

Mécanisme valable (D1), mais insuffisant seul :
- `--privileged`/`NMAP_PRIVILEGED` requis si `euid != 0` (F3) ;
- perdues à chaque mise à jour du paquet ;
- sécurité : binaire partagé ;
- **Linux uniquement** ; Windows n'a pas d'équivalent (Npcap/Administrateur).

### 3.4 Option D — privilège externe borné

- **D1** : caps Nmap fournies par l'administrateur + `NMAP_PRIVILEGED`.
- **D2** : wrapper borné autorisé par sudoers (`sudo -n`), arguments restreints.
- **Windows** : ni D1 ni D2 ; Nmap peut fonctionner avec Npcap, et certaines techniques exigent une console administrateur. SentinelX **détecte** et signale, sans élévation applicative.

### 3.5 Matrice comparatif (avec Windows)

| Critère | A | B | C (D1) | D2 (wrapper) |
|---|---|---|---|---|
| Séparation des privilèges | Faible | Bonne | Moyenne | **Bonne** |
| Protection des baselines | Faible | Bonne | Bonne | **Bonne** |
| HOME et chemins | Incohérents | Cohérents | Cohérents | **Cohérents** |
| Propriété des DB | root | utilisateur | utilisateur | **utilisateur** |
| Gestion sudo | PATH cassé | mot de passe/askpass | **aucune** | `-n` borné |
| stdin/stdout/stderr | root | **à valider** | inchangés | à valider |
| Timeouts / Ctrl+C | global | **incompatible tel quel** | inchangés | **à spécifier (groupe de processus)** |
| XML | correct | à valider | correct | correct (wrapper `exec`) |
| Linux | oui | oui | **oui** | oui |
| **Windows** | non | non | non | non — **voie Npcap/Admin détectée, hors D1/D2** |
| Complexité V1 | faible (risquée) | élevée | moyenne | **moyenne** |
| Maintenance | dérive | sudoers/signaux | **caps perdues aux MAJ** | sudoers |
| Tests déterministes | difficiles | moyens | **bons** | bons (faux wrapper) |

### 3.6 Verdict

**[P] D (privilège externe borné), avec C comme mécanisme D1. Windows conservé via détection Npcap/Admin.** B n'est pas retenue par défaut ; elle reste une évolution derrière l'adaptateur §5.4, à condition de démontrer signaux/flux/environnement.

---

## 4. Architecture recommandée (V2)

### 4.1 Trois couches

1. **Couche plateforme** (`core/platform.py` proposé) : abstrait `euid`, `caps`, `file_caps`, `is_admin`, `supports_arp_raw`. Retourne `UNDETERMINED` sur plateforme non supportée. **Aucun appel POSIX non gardé.**
2. **Couche privilèges** : `PrivilegeProfile` avec **deux moteurs** — `nmap` et `scapy` — et leurs sources (aucune, caps, wrapper, root, admin/Npcap, inconnu).
3. **Couche exécution** : `ScanRunner` (local par défaut) ; adaptateur privilégié optionnel ; **aucun module de scan ne connaît sudo/caps**.

### 4.2 Règles

- SentinelX **ne s'élève jamais** ; aucun `sudo`, setuid, daemon ou broker permanent.
- Les données persistantes restent sous l'identité utilisateur (D7, M-01).
- Le privilège est un **contexte détecté**, pas une capacité acquise.
- Une couverture inférieure **n'écrase jamais** une observation fiable supérieure (D9).
- **Windows** : aucune fonctionnalité n'est retirée ; les techniques non disponibles sont marquées `LIMITED`/`UNDETERMINED`, jamais un échec global.

### 4.3 Ce que l'architecture ne fait pas

- Aucun changement de `network_id` (D12).
- Aucune modification du contrat `Finding`.
- Aucune migration de données.
- Aucun rang global inter-protocoles.
- Aucun daemon.

---

## 5. Gestion des privilèges

### 5.1 Deux moteurs distincts (B-02)

| Moteur | Usage | Privilège requis | Comportement si absent |
|---|---|---|---|
| **Nmap** | TCP connect/SYN, UDP, OS, découverte `-sn` | raw pour SYN/UDP/OS ; ARP local pour `-sn` | techniques indisponibles ou couverture réduite |
| **Scapy** | sonde ARP ciblée (`sentinel/arp_probe.py`) | raw L2 (`cap_net_raw` / root / Npcap+admin) | `ArpProbeStatus.ERROR` → **aucune conclusion d'absence** |

**Conséquence [F] :** un utilisateur peut avoir Nmap privilégié **sans** Scapy privilégié (et inversement). Le `ScanContext` doit porter **deux statuts**, pas un seul.

### 5.2 Détection par plateforme

| Information | Linux | Windows | Repli |
|---|---|---|---|
| UID/EUID | `os.geteuid()` | absent → `UNDETERMINED` | `getattr` |
| Caps effectives | `/proc/self/status` `CapEff` | absent | `UNDETERMINED` |
| File caps Nmap | `os.getxattr(...,"security.capability")` ; repli `getcap` | absent | `UNDETERMINED` |
| Admin | `euid == 0` | jeton administrateur (pywin32 si présent) | `UNDETERMINED` |
| Npcap | — | présence/chargement non garantie | `UNDETERMINED` |
| `NMAP_PRIVILEGED` | env | env | booléen |
| Version/options | `nmap --version` / `--help` | idem | version `None` autorisée (D3) |

**Aucun de ces appels ne doit lever sur plateforme non supportée.** Tests obligatoires par monkeypatch de `sys.platform`/`os.name`.

### 5.3 D1 — file capabilities (Linux)

- Jeu usuel : `cap_net_raw` (+ `cap_net_admin` selon la distribution) ; `cap_net_bind_service` seulement si bind < 1024.
- **`--privileged`/`NMAP_PRIVILEGED` obligatoire** quand `euid != 0`.
- Sécurité : tout utilisateur du binaire peut scanner en raw → décision système.
- Maintenance : mise à jour du paquet = caps perdues ; `doctor` doit le détecter et le signaler.
- **Aucun `setcap` n'est exécuté par SentinelX.**

### 5.4 D2 — wrapper borné (option)

Contrat minimal :

| Élément | Exigence |
|---|---|
| Binaire | chemin fixe, non modifiable par l'appelant |
| Arguments | modèle fixe : cible validée, ports bornés, options allowlist (`-sS`, `-sU`, `-sV`, `-O`, `-sn`, `-Pn`, `-oX -`, `-p`) |
| Shell | **jamais** (`shell=False`), liste d'arguments uniquement |
| Environnement | allowlist (§5.5), pas d'héritage arbitraire |
| Sudo | `sudo -n` (jamais de prompt dans la boucle Sentinel) ; échec explicite sinon |
| Processus | le wrapper doit **`exec` Nmap** (même PID/groupe) pour que signaux et timeouts atteignent Nmap |
| Flux | XML sur stdout uniquement ; stderr séparé ; pas de bannière sudo |
| Codes | propagation du code Nmap ; distinction « privilège refusé » vs « scan échoué » |
| Sécurité | pas de `sudo` générique ; règle sudoers exacte ; pas de variables utilisateur |

**Si ces conditions ne sont pas démontrées, D2 reste non supporté.**

### 5.5 Environnement de sous-processus contrôlé (M-05)

```python
def nmap_env(privileged: bool = False) -> dict[str, str]:
    env = {
        "PATH": "/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin",
        "HOME": str(Path.home()),
        "LC_ALL": "C.UTF-8",      # repli "C" si indisponible
        "LANG": "C.UTF-8",
    }
    if privileged:
        env["NMAP_PRIVILEGED"] = "1"
    return env
```

- **Exclus explicitement** : `LD_LIBRARY_PATH`, `LD_PRELOAD`, `PYTHONPATH`, `PYTHONHOME`, `SUDO_*`, `NMAP_PRIVILEGED` (sauf D1 explicite).
- Aucun `shell=True`.
- Décodage : `text=True` avec locale déterministe ; échec de décodage = `INCOMPLETE`, jamais une corruption silencieuse.
- **Correction C-01** : le problème observé est une résolution de bibliothèque héritée ; la parade est cet environnement contrôlé + un diagnostic `doctor`.
- Windows : mêmes principes, sans `LD_*`.

### 5.6 Détection réelle des privilèges de l'enfant

- Le parent **ne prouve pas** le privilège de l'enfant.
- Preuves post-lancement : `scaninfo type` (SYN/connect/UDP), code retour, `os` éléments, wrapper détecté.
- Si non prouvable → `privilege_mode=UNKNOWN`, `effective_technique=UNKNOWN`, jamais une conclusion.
- Tests : faux exécutables simulant caps présentes/absentes.

### 5.7 Lancement direct sous root

- **Politique proposée** : si `euid == 0` **et** `SUDO_USER` absent, les commandes qui écrivent (scan, sentinel, creds, config, cleanup) **refusent par défaut** avec un message clair ; option explicite `--allow-root` (nom à valider) pour un usage labo conscient.
- `doctor` affiche un avertissement et l'incohérence de chemins.
- Aucune donnée utilisateur ne doit être écrite dans `/root/.netlab` par inadvertance.
- **Arbitrage propriétaire** (§14) : refus vs avertissement seul.

### 5.8 Coordination SENTINEL-NETID-01 (M-04)

- Aucun privilège dans `network_id` (D12).
- **Résolution d'identité avant toute écriture persistante** : création de base, réservation de session, verrou, baseline.
- Interface proposée :

```python
class IdentityStatus(str, Enum):
    KNOWN = "known"          # correspondance fiable
    UNKNOWN = "unknown"      # information insuffisante
    AMBIGUOUS = "ambiguous"  # plusieurs candidats
    CHANGED = "changed"      # changement réel établi

@dataclass(frozen=True)
class IdentityResolution:
    status: IdentityStatus
    network_id: str | None
    identity: NetworkIdentity | None
    candidates: tuple[str, ...]
    reason: str
```

- **Interdictions** : réutiliser une identité sur le seul couple CIDR/gateway IP ; choisir arbitrairement la dernière ; créer une baseline sur `UNKNOWN`/`AMBIGUOUS`.
- `KNOWN` exige une correspondance **suffisamment fiable et non ambiguë** (règle exacte à concevoir dans NETID-01).
- `CHANGED` peut créer un nouvel ID, sans migration ni suppression.
- TOOL-01 ne fait que **consommer** cette résolution et enregistrer `identity_status` en métadonnée ; **aucune dépendance technique imposée** entre les tickets.

---

## 6. Contrat de contexte de scan (B-04, M-02, M-03)

### 6.1 Portée et granularité

- Un `ScanContext` décrit **une invocation d'un module** (TCP, UDP, discovery, OS, VERIFY).
- Une provenance (`ObservationOrigin`) est attachée **à chaque observation de port**.
- Le contexte n'entre **jamais** dans `network_id`.

### 6.2 Enumérations

```python
class Technique(str, Enum):
    TCP_CONNECT = "tcp_connect"
    TCP_SYN = "tcp_syn"
    UDP = "udp"
    OS = "os"
    DISCOVERY = "discovery"     # méthode réelle inconnue → UNDETERMINED
    VERSION = "version"

class Completeness(str, Enum):
    COMPLETE = "complete"
    INCOMPLETE = "incomplete"
    FAILED = "failed"
    TIMEOUT = "timeout"
    CANCELLED = "cancelled"

class PrivilegeMode(str, Enum):
    UNPRIVILEGED = "unprivileged"
    CAPABILITIES = "capabilities"
    WRAPPER = "wrapper"
    ROOT = "root"
    ADMIN = "admin"             # Windows
    UNKNOWN = "unknown"

class PortState(str, Enum):
    OPEN = "open"
    CLOSED = "closed"                    # preuve explicite
    FILTERED = "filtered"
    OPEN_OR_FILTERED = "open|filtered"
    NOT_OBSERVED = "not_observed"        # aucune donnée exploitable
    UNAVAILABLE = "unavailable"          # technique non exécutée

class Scope(str, Enum):
    FULL = "full"
    TARGETED = "targeted"
    SINGLE_PORT = "single_port"
    DISCOVERY = "discovery"
```

### 6.3 `ScanContext`

```python
@dataclass(frozen=True)
class ScanContext:
    version: int
    scan_id: str
    started_at: str
    finished_at: str | None
    session_id: str
    module: str
    protocol: str                  # tcp | udp | os | discovery | mixed
    scope: Scope
    profile: str
    requested_techniques: tuple[str, ...]
    effective_techniques: tuple[str, ...]
    options: dict[str, str]
    privilege: "PrivilegeProfile"
    platform: str                  # linux | win32 | other
    coverage: "ScanCoverage"
    completeness: Completeness
    degradation_reasons: tuple[str, ...]
    xml_validated: bool
    runstats_exit: str | None
    identity_status: str | None    # métadonnée NETID
```

```python
@dataclass(frozen=True)
class PrivilegeProfile:
    nmap_mode: PrivilegeMode       # moteur Nmap
    scapy_mode: PrivilegeMode      # moteur Scapy
    nmap_effective: bool           # prouvé post-lancement, sinon False + UNKNOWN
    scapy_effective: bool
    evidence: tuple[str, ...]

@dataclass(frozen=True)
class ScanCoverage:
    requested_ports: tuple[int, ...] | None
    attributed_ports: tuple[int, ...] | None
    protocols: tuple[str, ...]
    arp_used: bool | None          # None = indéterminé
    os_attempted: bool
    os_succeeded: bool
    udp_attempted: bool
    udp_succeeded: bool

@dataclass(frozen=True)
class ObservationOrigin:
    scan_id: str
    session_id: str
    module: str
    technique: str
    privilege_mode: str
    completeness: str
    timestamp: str
    protocol: str
```

### 6.4 Dérivation honnête des techniques (M-03)

| Situation | `effective_technique` | `completeness` | Ne doit jamais devenir |
|---|---|---|---|
| XML TCP `scaninfo type="syn"` | `tcp_syn` | selon gate | `tcp_connect` |
| XML TCP `scaninfo type="connect"` | `tcp_connect` | selon gate | `tcp_syn` |
| `scaninfo` absent/inconnu | `UNKNOWN` | `INCOMPLETE`/`UNDETERMINED` | une technique devinée |
| UDP XML non prouvé complet | `udp` | **`INCOMPLETE`** | `COMPLETE` |
| `-O` demandé, aucun `<os>` | `os` (tenté) | selon scan | OS inventé |
| `-sn` | `discovery` | `COMPLETE`/`INCOMPLETE` | `discovery_arp` **non prouvé** |
| Timeout processus | — | `TIMEOUT` | `COMPLETE` |
| Interruption | — | `CANCELLED` | résultat partiel exploitable |
| rc ≠ 0 | — | `FAILED` | `COMPLETE` |

- **`-sn`** : le XML Nmap **ne prouve pas** ARP vs connect. On enregistre `arp_used=None` sauf preuve explicite future. Le mode de privilège reste une **indication**, pas une preuve.
- **Profil** : ne détermine jamais la technique effective ; seul le XML/rc compte.

### 6.5 Distinctions obligatoires

| Situation | Représentation | Interdit |
|---|---|---|
| Fermeture réelle | `CLOSED` + preuve explicite | absence d'observation |
| Non observé | `NOT_OBSERVED`/`INCOMPLETE` | `CLOSED` |
| Filtré | `FILTERED` | `CLOSED` |
| Technique non exécutée | `UNAVAILABLE` | `CLOSED` |
| Scan échoué | `FAILED` | scan vide réussi |
| `open|filtered` | `OPEN_OR_FILTERED` | `OPEN` confirmé |
| UDP non prouvé | `INCOMPLETE` | `COMPLETE` / « aucun port ouvert » |

### 6.6 Preuve de complétude UDP (M-02)

Aucun `COMPLETE` UDP sans **toutes** les conditions :

1. XML bien formé, racine `nmaprun` ;
2. `runstats/finished` avec `exit="success"` ;
3. un seul hôte, adresse = cible, `status state="up"`, non `timedout` ;
4. table `<ports>` présente ;
5. `scaninfo protocol="udp"` avec `numservices`/`services` cohérents avec la demande ;
6. chaque port demandé attribué **exactement une fois** (`<port>` ou `<extraports>` avec `count`/`reasons`) ;
7. aucun doublon.

Sinon : `INCOMPLETE`/`UNDETERMINED`, aucune conclusion d'absence. **L'implémentation du gate appartient à SCAN-01 ; TOOL-01 ne fait que consommer le verdict et ne marque jamais `COMPLETE` sans lui.**

### 6.7 Identité (alignement M-04)

- `identity_status` est une métadonnée du contexte.
- `ScanContext` n'est **jamais** créé avant la résolution d'identité si une écriture persistante est impliquée.
- `UNKNOWN`/`AMBIGUOUS` → aucune baseline, aucune base.

---

## 7. Politique de comparabilité (séparée de l'enrichissement)

### 7.1 Deux fonctions distinctes (critique ChatGPT)

```python
def compare(previous: ScanContext, current: ScanContext) -> Comparability:
    """Décide si les observations peuvent interagir. Aucune fusion."""

def enrich(previous: State, current: State, comparability: Comparability) -> State:
    """Fusionne uniquement si comparability le permet. Retourne un nouvel état."""
```

- `compare()` ne modifie rien, ne lit aucun fichier.
- `enrich()` ne décide jamais de la comparabilité.
- Aucun rang global inter-protocoles : `coverage_rank` est défini **par protocole et technique**.

### 7.2 Clé de comparabilité

```text
(protocol, effective_technique, scope_signature)
scope_signature = (ports demandés, -Pn, -sV, -O, découverte)
```

- `profile` n'entre pas dans la clé.
- `nmap_version` n'entre pas dans la clé (avertissement séparé).
- Deux protocoles différents ne sont **jamais** comparés.
- Une portée `SINGLE_PORT` ne conclut **jamais** hors de son port.

### 7.3 Statuts

| Statut | Sens |
|---|---|
| `COMPARABLE` | même clé, deux `COMPLETE` |
| `NOT_COMPARABLE` | clé différente |
| `INSUFFICIENT` | au moins un `INCOMPLETE`/`FAILED`/`TIMEOUT`/`CANCELLED` |
| `UNKNOWN` | contexte absent (anciennes données) |

### 7.4 Les sept cas (comportements attendus)

| # | Cas | Statut | Comportement |
|---|---|---|---|
| 1 | Privilégié → non privilégié | `NOT_COMPARABLE` | aucun `port_not_open` ; baseline supérieure conservée ; « visibilité réduite » |
| 2 | Non privilégié → privilégié | `NOT_COMPARABLE` | enrichissement autorisé (union) ; aucun downgrade |
| 3 | Connect → SYN | `NOT_COMPARABLE` | SYN peut enrichir/remplacer si `COMPLETE` ; l'inverse jamais |
| 4 | UDP disponible → indisponible | `NOT_COMPARABLE` | observations UDP conservées ; `UNAVAILABLE` ; aucun `CLOSED` |
| 5 | Incomplet → complet | `INSUFFICIENT` | le complet remplace l'incomplet ; jamais l'inverse |
| 6 | Changement de profil | selon technique effective | comparabilité décidée par `effective_technique`, pas par le nom du profil |
| 7 | Changement de technique/portée | `NOT_COMPARABLE` si périmètre change | comparer seulement le sous-ensemble réellement couvert |

### 7.5 VERIFY (cohérence des scopes)

- VERIFY utilise `SINGLE_PORT`/`TARGETED`.
- Le contrôle ne peut confirmer/disconfirmer **que** le port/la règle contrôlée.
- Un contrôle `NOT_COMPARABLE` ou `INSUFFICIENT` → `PARTIAL`, jamais « disparu ».
- Aucune conclusion sur les autres ports de la baseline.

---

## 8. Protection des baselines

### 8.1 Rangs par protocole (pas de rang global)

```text
TCP : tcp_syn(3) > tcp_connect(2)
UDP : udp(3)
OS  : os(3)
Découverte : discovery(1)
Complétude : COMPLETE(3) > INCOMPLETE(1) > FAILED/TIMEOUT/CANCELLED(0)
```

Une observation UDP n'est **jamais** comparée à une observation TCP ; les rangs ne traversent pas les protocoles.

### 8.2 Règles de fusion

1. **Monotonie par port** : un rang inférieur ne remplace jamais un rang supérieur.
2. **Enrichissement** : un rang supérieur/égal peut ajouter un port inconnu, avec `ObservationOrigin`.
3. **Absence** : `NOT_OBSERVED`/`UNAVAILABLE`/`INCOMPLETE` ne suppriment et ne ferment rien.
4. **Fermeture** : `port_not_open` exige (a) deux scans `COMPLETE`, (b) `COMPARABLE`, (c) `closed` explicite pour D5-B ; sinon historique.
5. **Historique** : les événements existants ne sont ni réécrits ni supprimés.
6. **`--relearn`** : si contexte ou identité diffèrent, confirmation explicite ; jamais de remplacement silencieux.

### 8.3 Upsert explicite (critique ChatGPT)

`INSERT OR REPLACE` réinitialise les colonnes non listées (`services="{}"`, `context_json=NULL`). V2 impose :

```sql
INSERT INTO scan_outcomes (target_ip, module, outcome, open_ports, context_json)
VALUES (?, ?, ?, ?, ?)
ON CONFLICT(target_ip, module) DO UPDATE SET
  outcome = excluded.outcome,
  open_ports = excluded.open_ports,
  context_json = excluded.context_json;
```

Idem pour `baseline.origin_json`. Les valeurs `NULL` restent `NULL` (inconnu), jamais inventées.

### 8.4 Provenance par port

- `baseline.origin_json` proposé : `{"22": {"technique": "tcp_syn", "privilege_mode": "capabilities", "completeness": "complete", "scan_id": "...", "timestamp": "..."}, ...}`.
- Les lignes anciennes sans `origin_json` sont `UNKNOWN`, jamais `NOT_COMPARABLE` par défaut.

---

## 9. Spécification de `netlab doctor` (B-05, C-02, critique ChatGPT)

### 9.1 Périmètre conservé

Le doctor **conserve** :

- Python ≥ 3.11 ;
- Nmap (présence, version) ;
- **`enum4linux-ng`** (venv séparé, `--help`, version) ;
- `.netlab` ;
- outils optionnels : `arp`, `ip`, `avahi-browse`.

Et **ajoute** la vérification des options réellement utilisées :

| Outil | Options vérifiées |
|---|---|
| `nmap` | `-sT`, `-sS`, `-sU`, `-sV`, `-O`, `-sn`, `-Pn`, `-oX`, `-p`, `--version-intensity`, `--osscan-guess` |
| `enum4linux-ng` | `-A`, `-oJ` (invocation réelle `detect/smb_enum.py:227`) |

### 9.2 Lecture seule (C-02)

- **Aucune écriture** : pas de fichier sonde par défaut.
- `os.access()` est **indicatif** (ACL, Windows, ids effectifs) → ne jamais l'afficher comme certitude.
- `stat` fournit propriétaire/mode (interprétation prudente sur Windows).
- Sonde d'écriture **uniquement** derrière `--write-probe` explicite (arbitrage §14).
- Aucun scan, aucun mot de passe, aucune capability modifiée.

### 9.3 Six couches

1. **Outil** — présence, chemin, exécutabilité.
2. **Version** — connue/inconnue (avertissement).
3. **Options** — présence dans `--help` (indicatif).
4. **Privilèges** — Nmap **et** Scapy, par fonctionnalité ; Windows : `UNDETERMINED`.
5. **Couverture** — synthèse par technique/protocole.
6. **Persistance** — chemins, propriétaire, mode, cohérence `SUDO_USER`/`HOME`.

### 9.4 Statuts et sortie

`DISPONIBLE`, `LIMITÉ`, `INDISPONIBLE`, `INDÉTERMINÉ`.

```text
[4] Privilèges et fonctionnalités
  TCP Connect       DISPONIBLE
  TCP SYN           INDISPONIBLE   raw sockets non disponibles
  UDP               INDISPONIBLE   -sU nécessite des privilèges raw
  OS Detection      INDISPONIBLE   -O nécessite des privilèges raw
  ARP ciblé (Scapy) INDISPONIBLE   sonde ARP non privilégiée → aucune conclusion d'absence
  Découverte        LIMITÉE        connect 80/443 uniquement
  SMB (enum4linux-ng) DISPONIBLE  -A, -oJ présents

[6] Persistance
  incohérence SUDO_USER/HOME : aucune
```

### 9.5 Codes de sortie

| Code | Condition |
|---|---|
| 0 | Python + Nmap + `.netlab` utilisables, même si des fonctionnalités sont limitées |
| 1 | Bloquant : Nmap absent, Python < 3.11, `.netlab` inutilisable |
| 2 (option) | `--strict` : une fonctionnalité attendue est `INDISPONIBLE` |

**Arbitrage** : `enum4linux-ng` absent est-il bloquant globalement (comportement actuel) ou seulement pour SMB ? Recommandation : **seulement pour SMB** (cohérent avec D5), mais décision propriétaire.

### 9.6 Certain vs indéterminé

| Certain | Indéterminé |
|---|---|
| présence/version Nmap | comportement réel sur une cible |
| euid/admin (quand détectable) | privilèges effectifs de l'enfant |
| options listées | compatibilité sémantique exacte |
| chemins/propriétaire/mode | écriture réelle (ACL) |
| incohérence `SUDO_USER`/`HOME` | politique sudo du poste |

---

## 10. Impacts SQLite et persistance

### 10.1 Changements proposés (additifs, sans migration de données)

```sql
ALTER TABLE scan_outcomes ADD COLUMN context_json TEXT;  -- NULL = inconnu
ALTER TABLE baseline      ADD COLUMN origin_json TEXT;   -- NULL = inconnu
```

- Garde `PRAGMA table_info` (précédent : `sessions.discover_status`, `core/database.py:207-211`).
- Aucun backfill, aucun `NOT NULL`, aucune valeur par défaut calculée.
- Anciennes bases : colonne ajoutée à l'ouverture ; lignes existantes `NULL`.

### 10.2 UPSERT

Voir §8.3 : `ON CONFLICT … DO UPDATE`, jamais `INSERT OR REPLACE` pour ces tables.

### 10.3 Compatibilité des tests contractuels

- `get_scan_outcomes` conserve `None` si table absente.
- Les tests T20 et contrats existants doivent passer **sans modification**.
- Nouveaux tests : base ancienne, aller-retour JSON, `NULL`, UPSERT préservant `context_json`.
- Aucun changement du contrat `Finding`.

### 10.4 Alternative écartée pour la V1

Table dédiée `scan_contexts` : plus propre à long terme, mais plus de jointures et de code pour un bénéfice non démontré. Réévaluable si des requêtes par contexte deviennent nécessaires.

---

## 11. Lots d'implémentation

| Lot | Contenu | Fichiers | Risques | Tests | Critères | Dépend |
|---|---|---|---|---|---|---|
| **L0** | Couche plateforme + environnement contrôlé | nouveau `core/platform.py`, `core/process_control.py` (env) | gardes Windows, régressions d'env | `tests/test_platform.py` | aucun appel POSIX non gardé ; env allowlist | — |
| **L1** | `ScanContext` + provenance par port + dérivation honnête | nouveau `core/scan_context.py` ; `detect/tcp_scan.py`, `detect/udp_scan.py`, `recon/device_fingerprint.py`, `sentinel/arp_probe.py` (métadonnées) | `scaninfo` absent ; UDP non prouvé | `tests/test_scan_context.py` | contexte complet ou `UNDETERMINED` ; UDP jamais `COMPLETE` sans gate | L0 |
| **L2** | `compare()` / `enrich()` séparés, rangs par protocole | nouveau `core/scan_comparability.py` | règles trop strictes/permissives | `tests/test_scan_comparability.py` | 7 cas + scopes + absence | L1 |
| **L3** | Persistance additive sessions (UPSERT) | `core/database.py`, `cli.py` | anciennes bases ; `INSERT OR REPLACE` | `tests/test_scan_outcomes.py` | `NULL` = inconnu ; T20 intact | L1 |
| **L4** | Protection baseline + origine par port | `core/database.py`, `sentinel/baseline.py`, `sentinel/sentinel_manager.py` | régression A1/D5-B | `tests/test_sentinel_baseline_reliability.py`, `tests/test_sentinel_comparability.py` | aucun downgrade ; fermeture conditionnée | L1-L3 |
| **L5** | `doctor` v2 (6 couches, read-only, enum4linux-ng) | `core/dependencies.py`, `cli.py` | suppression sonde ; Windows | `tests/test_cli_doctor.py`, `tests/test_dependencies.py` | aucune écriture ; enum4linux-ng `-A/-oJ` | L0 |
| **L6** | UX/rapports (contexte, avertissements) | `cli.py`, `reports/generator.py`, template | régression T20 | `tests/test_reports.py`, `tests/test_cli.py` | clés JSON inchangées | L3 |
| **L7** | Backend privilégié (docs + détection) | `docs/`, `core/dependencies.py` | documenter une voie non testée | mocks caps | aucune élévation applicative | L5 |
| **L8** | Identité NETID : consommation de `IdentityResolution` | `sentinel/sentinel_manager.py`, `sentinel/baseline.py` | **dépend de NETID-01** | tests dédiés NETID | UNKNOWN/AMBIGUOUS → aucune écriture | NETID-01 (hors TOOL-01) |

**L8 est explicitement hors périmètre TOOL-01** : listé pour montrer l'interface, pas pour être implémenté ici.

---

## 12. Matrice de tests et critères d'acceptation

| Cas | Entrée | Attendu | Lot |
|---|---|---|---|
| Plateforme Windows | `sys.platform=win32` | aucun crash ; statuts `UNDETERMINED`/`LIMITED` | L0 |
| Environnement contrôlé | `LD_LIBRARY_PATH` présent | exclu du sous-processus ; `doctor` le signale | L0 |
| Technique SYN | XML `type="syn"` | `tcp_syn` | L1 |
| Technique connect | XML `type="connect"` | `tcp_connect` | L1 |
| `scaninfo` absent | XML incomplet | `UNKNOWN` + `INCOMPLETE` | L1 |
| Technique `-sn` | XML discovery | `arp_used=None` (indéterminé) | L1 |
| UDP incomplet | XML sans runstats | `INCOMPLETE` | L1 |
| UDP complet | XML complet | `COMPLETE` seulement si gate | L1 |
| Timeout / Ctrl+C | `TimeoutExpired`/interruption | `TIMEOUT`/`CANCELLED` | L1 |
| Comparabilité SYN→connect | deux contextes | `NOT_COMPARABLE` | L2 |
| Scopes | FULL vs SINGLE_PORT | pas de conclusion hors scope | L2 |
| Absence | `NOT_OBSERVED` | jamais `CLOSED` | L2 |
| Enrichissement | rang supérieur | union, aucun downgrade | L2 |
| Downgrade | rang inférieur | observation conservée | L2 |
| Base ancienne | sans colonne | colonne ajoutée, `NULL` | L3 |
| UPSERT | deux `save_scan_outcome` | `context_json` préservé/mis à jour, pas nullé | L3 |
| Baseline protégée | scan inférieur | aucune suppression/fermeture | L4 |
| Fermeture | 2 scans comparables + `closed` | `port_not_open` + preuve D5-B | L4 |
| Fermeture non comparable | contextes différents | aucun `port_not_open` | L4 |
| `doctor` sans écriture | exécution | aucun fichier créé | L5 |
| `doctor` enum4linux-ng | `-A/-oJ` absents | SMB `INDISPONIBLE`, pas d'échec global (selon arbitrage) | L5 |
| `doctor` caps | `CapEff=0` | SYN/UDP/OS indisponibles | L5 |
| `doctor` Windows | `win32` | statuts indéterminés, pas de crash | L5 |
| Root direct | `euid=0`, `SUDO_USER` absent | refus/avertissement (arbitrage) | L0/L5 |
| `os.access` | ACL restrictive | affiché comme indicatif, pas certitude | L5 |

---

## 13. Risques et limites

| # | Risque / limite | Statut |
|---|---|---|
| R1 | Rapport Antigravity (Mod/Min) non disponible → matrice partielle sur ces points | **Limite de source**, reprise nécessaire |
| R2 | Revue ChatGPT non disponible sous forme de fichier → réponse basée sur l'énumération de la mission | Limite de source |
| R3 | Aucun test réel de caps/wrapper/Windows | **[H]** à valider en labo |
| R4 | `scaninfo type` peut varier selon version Nmap | repli `UNKNOWN` |
| R5 | Gate UDP non implémenté (SCAN-01) | `INCOMPLETE` par défaut |
| R6 | Migration additive mal gardée | tests base ancienne + `PRAGMA` |
| R7 | Politique root direct non tranchée | arbitrage §14 |
| R8 | `enum4linux-ng` bloquant globalement aujourd'hui | arbitrage §14 |
| R9 | `os.access` non probant | affichage prudent |
| R10 | Aucun rang global inter-protocoles | assumé |

---

## 14. Arbitrages encore nécessaires au propriétaire

1. **Persistance** : colonnes JSON additives (recommandé) vs table `scan_contexts` vs mémoire.
2. **Backend privilégié** : aucun en V1, D1, D2 — et qui l'installe.
3. **Root direct** : refus par défaut + `--allow-root`, ou avertissement seul.
4. **`doctor`** : sonde d'écriture supprimée par défaut (recommandé) ou conservée derrière `--write-probe`.
5. **`enum4linux-ng`** : bloquant global (actuel) ou limité à SMB (recommandé, cohérent D5).
6. **`--relearn`** : confirmation systématique en changement de contexte/identité, ou blocage.
7. **Version Nmap dans la clé de comparabilité** : non (recommandé) + avertissement séparé.
8. **Libellés** du diagnostic et statuts.
9. **Transmission du rapport Antigravity complet** (Mod/Min) pour clore la matrice.
10. **Politique Windows** : quelles fonctionnalités sont annoncées `LIMITED` (Npcap/Admin) en V1.

---

## 15. SHA-256 du livrable

Ce document a été écrit en une passe, puis son empreinte SHA-256 a été calculée **sans modification ultérieure**. La valeur exacte est reportée dans le compte rendu de mission.

```bash
sha256sum agent-exchange/tool-01/TOOL-01-ARCHITECTURE-PROPOSAL-V2.md
```
