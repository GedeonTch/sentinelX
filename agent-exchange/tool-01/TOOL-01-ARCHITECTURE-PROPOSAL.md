# SENTINELX — TOOL-01 : proposition d'architecture avant implémentation

> **Statut : proposition d'architecture — READ-ONLY, aucune implémentation, aucun schéma modifié.**
> **Date :** 2026-11-27
> **Branche :** `a4-arena` — **HEAD :** `163a73ceb9d20bc295b1f7f4a27169c0081ea7a3`
> **Rapports parents :**
> - `TOOL-01-PRIVILEGE-LAUNCH-AUDIT.md` — SHA-256 `0b2247034e55d1920765000b1d3885fb9cc19e853e7240317e6ad9ffc0cb71d8`
> - `TOOL-01-NETWORK-ID-STABILITY-ADDENDUM.md` — SHA-256 `9212cb784ef04bbb4b73dfddf6966e1e596c26c70e818a0f4001512e48b272e5`
> **Objet :** consolider les constats vérifiés et fournir à l'implémenteur une proposition directement exploitable, sans rouvrir les décisions propriétaire.
> **Limite :** ce document ne décide pas à la place du propriétaire. Les points encore ouverts sont listés en §14.

## Conventions

| Marqueur | Sens |
|---|---|
| **[F]** | Fait vérifié dans le code, les tests ou par lecture seule. |
| **[H]** | Hypothèse raisonnable, non reproduite en conditions réelles. |
| **[P]** | Proposition de conception, non approuvée. |
| **Confiance** | Haute / moyenne / faible sur le constat. |

---

## 1. Décisions propriétaire déjà établies

Ces décisions sont **entrées** : elles ne sont ni rediscutées ni rouvertes.

| # | Décision | Conséquence pour l'implémentation |
|---|---|---|
| D1 | Nmap est le moteur de scan non négociable de la V1. | Aucun remplacement, aucun fallback silencieux vers un autre outil. |
| D2 | L'absence de Nmap est **bloquante** pour les fonctionnalités de scan. | `doctor` → exit 1 bloquant ; le pipeline échoue explicitement. |
| D3 | Une version Nmap **impossible à détecter** produit un **avertissement**, pas un échec. | `present=True, version=None` conservé (`core/dependencies.py:114-138`). |
| D4 | `doctor` doit distinguer : disponibilité, version, options, privilèges, couverture, persistance. | Six couches (§9). |
| D5 | L'insuffisance de privilèges pour **une** fonctionnalité n'invalide pas tout l'environnement. | Statut par fonctionnalité, jamais un booléen global unique. |
| D6 | `sentinel scan` non privilégié ≠ `sentinel scan` privilégié en couverture/résultats. | Message explicite + contexte de scan + comparabilité. |
| D7 | Baseline réseau **unique**, enrichie par des observations de contextes différents. | Pas de baseline « privilégiée » séparée. |
| D8 | La provenance et la complétude des observations sont conservées. | `ScanContext` + origine par observation. |
| D9 | Un scan de couverture inférieure **ne dégrade jamais** une observation fiable supérieure. | Règle de rang de couverture (§8). |
| D10 | Les comparaisons de couvertures incompatibles sont **bloquées ou `NOT_COMPARABLE`**. | Politique §7. |
| D11 | Un vrai changement de passerelle peut produire un nouveau `network_id`, **sans migration ni suppression**. | Relève de SENTINEL-NETID-01 ; TOOL-01 ne touche pas au hash. |
| D12 | Le changement de privilèges ne doit **jamais** modifier artificiellement `network_id`. | Aucun champ de privilège dans le hash (§5.6). |

---

## 2. Synthèse des constats vérifiés

### 2.1 Faits établis

| # | Constat | Référence | Confiance |
|---|---|---|---|
| F1 | Aucune élévation de privilèges dans le code ; Nmap hérite du processus. | `detect/tcp_scan.py:427`, `detect/udp_scan.py:168`, `recon/device_fingerprint.py:177,195`, `core/process_control.py:54-56,67` | haute |
| F2 | Sans privilèges, Nmap bascule en connect scan et ne fait pas d'ARP local. | `man nmap` (scan types ; host discovery) | haute |
| F3 | `-sS`, `-sU`, `-O` exigent des privilèges raw ; avec file caps, `--privileged`/`NMAP_PRIVILEGED` est requis car `euid != 0`. | `man nmap` (`--privileged`) | haute |
| F4 | Les bases sessions/Sentinel résolvent le home via `SUDO_USER`/`SUDO_UID`. | `core/database.py:56-88` | haute |
| F5 | `doctor`, la whitelist, les rapports par défaut et `cleanup` utilisent `Path.home()` **sans** résolution sudo. | `core/dependencies.py:168-174`, `sentinel/whitelist.py:50`, `cli.py:2274`, `cleanup/artifact_detector.py:128,146` | haute |
| F6 | Aucun `chmod`/`umask` sur les bases sessions/Sentinel ; le répertoire de contrôle est `0700`, le verrou `0600`. | `sentinel/lifecycle.py:160-190` ; observation `stat` | haute |
| F7 | La baseline ne stocke que `ports`, `mac`, `last_scan` — aucune provenance ni technique. | `core/database.py:1327-1339` | haute |
| F8 | `scan_outcomes` ne stocke que `target_ip`, `module`, `outcome`, `open_ports`. | `core/database.py:282-299,765-810` | haute |
| F9 | L'identité réseau est `SHA-256(CIDR|gateway_ip|gateway_mac)[:12]`. | `sentinel/baseline.py:58-79` | haute |
| F10 | `gateway_mac=""` (cache ARP vide/erreur) produit un `network_id` distinct ; testé. | `sentinel/baseline.py:343-377`, `tests/test_sentinel_baseline.py:362-365` | haute |
| F11 | `sentinel_has_conflicting_baseline` ne regarde que la base courante. | `core/database.py:1833-1854` | haute |
| F12 | `doctor` écrit un fichier sonde `.doctor_write_probe`. | `core/dependencies.py:216-227` | haute |
| F13 | Le scanner, les rapports et VERIFY n'utilisent jamais `network_id`. | `cli.py:905-1720`, `reports/generator.py` | haute |

### 2.2 Hypothèses à confirmer en laboratoire (hors audit)

| # | Hypothèse | Impact si fausse |
|---|---|---|
| H1 | Le cache ARP de la passerelle est généralement peuplé au démarrage, mais peut être vide (redémarrage, réseau Host-only, outil absent). | Fréquence réelle de la fragmentation d'identité (SENTINEL-NETID-01). |
| H2 | Les états Nmap SYN et connect diffèrent rarement pour un port ouvert/fermé simple, mais peuvent différer sur `filtered`/timing/service. | Sévérité des faux `port_not_open` sans contexte. |
| H3 | Les file capabilities restent la voie la plus simple sur Linux pour un poste unique. | Choix du backend privilégié (§5). |
| H4 | Les tests déterministes peuvent simuler les capacités via variables d'environnement/fakes. | Faisabilité des lots sans réseau. |

### 2.3 Ce qui n'est **pas** un problème TOOL-01

- La stabilité du `network_id` en cas de MAC absente : **SENTINEL-NETID-01** (ticket distinct).
- La validation de complétude XML UDP : **SCAN-01**.
- L'absence d'interruption coopérative du sous-processus UDP : **SCAN-01**.

---

## 3. Comparatif des architectures

### 3.1 Option A — application entière sous `sudo`

| Critère | Évaluation |
|---|---|
| Sécurité | **Faible** : toute l'application, les parseurs et le stockage tournent en root. |
| Séparation des privilèges | **Nulle**. |
| Persistance | **Dégradée** : bases dans le home utilisateur mais créées root ; whitelist/rapports/cleanup dans `/root/.netlab`. |
| HOME / identité | **Incohérente** (`SUDO_USER` vs `Path.home()`). |
| Propriété SQLite | **root** ; écriture utilisateur ultérieure compromise. |
| Sudo / mot de passe | Implicite ; PATH/venv réinitialisés (`sudo sentinel` introuvable). |
| stdin/stdout/stderr | Corrects mais processus root. |
| Timeouts / Ctrl+C | Le processus entier est root ; pas de séparation. |
| XML | Correct. |
| Linux / Windows | Linux seulement ; modèle Windows différent. |
| Maintenance V1 | Simple à lancer, **dangereux** à supporter. |
| Tests déterministes | Difficiles sans root réel. |

**Verdict : rejetée.** Une exécution complète sous sudo ne peut pas être déclarée sûre sans démonstration, et la démonstration contredirait F4/F5/F6.

### 3.2 Option B — application normale, `sudo` limité au sous-processus Nmap

| Critère | Évaluation |
|---|---|
| Sécurité | **Bonne** en principe (seul Nmap élevé). |
| Séparation des privilèges | **Bonne**. |
| Persistance | Utilisateur ; **aucun split-brain** si aucun autre chemin ne change. |
| HOME / identité | Cohérente. |
| Propriété SQLite | Utilisateur. |
| Sudo / mot de passe | **Problème** : interaction TTY, askpass, NOPASSWD, politique système. |
| stdin/stdout/stderr | **À traiter** : Nmap écrit le XML sur stdout ; `sudo` peut fermer/polluer les flux. |
| Timeouts / Ctrl+C | **Incompatible tel quel** : `run_process` lance `cmd` directement ; `_stop_child()` ne tue que `sudo`, pas forcément Nmap ; groupe de processus distinct. |
| XML | Correct si `-oX -` et validation stricte conservés. |
| Linux / Windows | Linux ; Windows non. |
| Maintenance V1 | **Moyenne à élevée** (sudoers, askpass, signaux). |
| Tests déterministes | Possibles avec un faux `sudo`+faux `nmap`, mais le vrai comportement de signaux reste à prouver. |

**Verdict : non retenue par défaut.** La mission exige de démontrer sa compatibilité avec `core/process_control.py` ; ce n'est pas le cas aujourd'hui. Elle reste une **variante possible** derrière un adaptateur dédié, pas une modification directe des appels.

### 3.3 Option C — Linux file capabilities sur Nmap

| Critère | Évaluation |
|---|---|
| Sécurité | **Moyenne** : tout utilisateur du système peut faire des scans raw. |
| Séparation des privilèges | **Moyenne** (binaire élevé pour tous). |
| Persistance | Utilisateur ; aucun split-brain. |
| HOME / identité | Cohérente. |
| Propriété SQLite | Utilisateur. |
| Sudo / mot de passe | **Aucun**. |
| stdin/stdout/stderr | Inchangés. |
| Timeouts / Ctrl+C | Inchangés (pas de frontière sudo). |
| XML | Correct. |
| Linux / Windows | **Linux seulement** ; Windows : Npcap/Administrateur, hors modèle. |
| Maintenance V1 | **Moyenne** : capabilities perdues à chaque mise à jour du paquet. |
| Tests déterministes | **Excellents** : le contexte se déduit de `--help`, `getxattr`, `/proc/self/status`, sans élever. |

**Verdict : mécanisme d'élévation le plus simple, mais insuffisant seul** : il ne règle ni la détection, ni la comparabilité, ni la politique de sécurité système.

### 3.4 Option D — helper privilégié borné / privilège externe explicite

Deux variantes minimales, **sans daemon** :

- **D1 — privilège externe fourni par le système** : l'administrateur accorde les capabilities au binaire Nmap (`setcap`) **ou** installe un wrapper borné dans sudoers. SentinelX **ne fait aucune élévation** : il détecte le contexte et s'adapte.
- **D2 — wrapper dédié** : petit script `sentinelx-nmap` autorisé par sudoers avec des arguments restreints, invoqué **uniquement** par un adaptateur `PrivilegedNmapRunner` (pas par les modules).

| Critère | D1 | D2 |
|---|---|---|
| Sécurité | moyenne (binaire partagé) | **meilleure** (surface sudoers étroite) |
| Séparation | bonne | **bonne** |
| Persistance | utilisateur | utilisateur |
| Sudo/mot de passe | aucun | NOPASSWD borné requis |
| stdin/stdout | inchangés | à valider (wrapper) |
| Timeouts/Ctrl+C | inchangés | à valider (groupe de processus) |
| Maintenance | mise à jour = caps perdues | sudoers à maintenir |
| Tests | bons | bons avec faux wrapper |

**Verdict : c'est l'option recommandée côté architecture** (§4), car elle conserve l'identité utilisateur et évite d'intégrer `sudo` dans le cœur applicatif. Le choix D1 vs D2 est une **décision système** du propriétaire.

### 3.5 Matrice comparatif obligatoire

| Critère | A (sudo app) | B (sudo Nmap) | C (file caps) | D (helper/privilège externe) |
|---|---|---|---|---|
| Séparation des privilèges | Faible | Bonne | Moyenne | **Bonne** |
| Protection des baselines | Faible | Bonne | Bonne | **Bonne** |
| HOME et chemins | Incohérents | Cohérents | Cohérents | **Cohérents** |
| Propriété des DB | root | utilisateur | utilisateur | **utilisateur** |
| Gestion sudo | implicite, PATH cassé | mot de passe/askpass | **aucune** | aucune (D1) / bornée (D2) |
| Résultats XML | corrects | à valider (flux) | corrects | corrects |
| Compatibilité Linux | oui | oui | **oui** | oui |
| Compatibilité Windows | non | non | non | non (V1 Linux) |
| Complexité V1 | faible (mais risquée) | **élevée** | moyenne | **moyenne** |
| Maintenance | risque de dérive | sudoers/signaux | **caps perdues aux MAJ** | caps ou sudoers |
| Risques de sécurité | **élevés** | moyens | moyens-élevés | **moyens/faibles (D2)** |
| Tests déterministes | difficiles | moyens | **bons** | bons |

---

## 4. Architecture recommandée

### 4.1 Principe

**[P] Recommandation : Option D, avec C comme mécanisme d'élévation possible (D1).**

Trois règles structurantes :

1. **SentinelX ne s'élève jamais lui-même.** Aucun `sudo` dans le code applicatif, aucun setuid, aucun daemon.
2. **Le privilège est un contexte externe détecté**, pas une capacité acquise par l'application. L'utilisateur (ou l'administrateur) choisit D1 ou D2 ; SentinelX constate et adapte sa couverture.
3. **La cohérence des données prime sur la couverture.** Un scan moins couvert n'écrase jamais une observation fiable ; l'identité utilisateur et les chemins restent uniques.

### 4.2 Pourquoi pas B maintenant

B est rejetée **pour la V1** non par principe mais par **incompatibilité démontrée** avec l'existant :

- `core/process_control.py:42-56` lance `cmd` directement ; `_stop_child()` (`:92-98`) n'a aucune notion de processus élevé ;
- le XML transite par stdout, que `sudo` peut intercepter/fermer ;
- `sudo` réinitialise l'environnement (PATH, `LD_LIBRARY_PATH`) — l'incident SCAN-01 documenté montre que cela peut casser Nmap lui-même ;
- le mot de passe et l'askpass ajoutent un état interactif que les tests déterministes ne couvrent pas aujourd'hui.

B pourra être réévaluée **plus tard** si un adaptateur `PrivilegedNmapRunner` est spécifié et testé (voir §5.4), mais elle n'est pas nécessaire pour livrer la valeur TOOL-01.

### 4.3 Schéma cible (conceptuel)

```
Utilisateur
  └── SentinelX (identité utilisateur, HOME utilisateur)
        ├── ScanContext (détection : euid, CapEff, caps Nmap, --help)
        ├── Modules de scan (tcp/udp/discovery)
        │     └── Nmap (aucune élévation par l'app)
        │           ↑ privilège fourni par D1 (caps) ou D2 (wrapper), ou absent
        ├── Comparabilité (pure, sans I/O)
        ├── Persistance utilisateur (~/.netlab)
        └── doctor (lecture seule, 6 couches)
```

### 4.4 Ce que l'architecture **ne** fait pas

- Pas de daemon, pas de broker permanent, pas de service privilégié.
- Pas de modification du `network_id`.
- Pas de migration de données.
- Pas de changement du contrat `Finding`.
- Pas de support Windows en V1.

---

## 5. Gestion des privilèges

### 5.1 Modes d'exécution reconnus

| Mode | Détection | Techniques attendues | Statut |
|---|---|---|---|
| `unprivileged` | `euid != 0` et pas de caps effectives sur Nmap | TCP connect, `-sV` via connect, `-sn` connect (80/443) | Toujours supporté |
| `capabilities` | `euid != 0` + file caps Nmap + `NMAP_PRIVILEGED`/`--privileged` | SYN, UDP, OS, ARP | Supporté si détecté |
| `root` | `euid == 0` | Toutes | Supporté mais **non recommandé** pour l'application |
| `unknown` | Détection impossible | — | Avertissement, jamais échec |

### 5.2 Détection sans action réseau

| Information | Source | Limite |
|---|---|---|
| UID/EUID | `os.getuid()`, `os.geteuid()` | Ne prouve pas les caps du sous-processus |
| Caps effectives | `/proc/self/status` `CapEff` | Reflète le processus courant |
| File caps Nmap | `os.getxattr(path, "security.capability")`, repli `getcap` | `getxattr` peut ne pas être disponible ; décodage à valider |
| Version Nmap | `nmap --version` (déjà) | Peut échouer pour raison d'environnement |
| Options disponibles | `nmap --help` (lecture) | Ne prouve pas l'usage |
| `NMAP_PRIVILEGED` | variable d'environnement | Doit être positionnée par l'utilisateur/admin |

### 5.3 Politique de repli

- **Jamais de repli silencieux** vers un scan de couverture inférieure : le mode effectif est enregistré dans `ScanContext` et affiché.
- Si une technique demandée est indisponible :
  - `-sS` demandé sans privilèges → **échec explicite** (profil `stealth`), pas de bascule silencieuse ;
  - `-sU` indisponible → `UdpScanFailed` (comportement actuel conservé) ;
  - `-O` indisponible → hôte conservé sans OS, `degradation_reason=os_unavailable` ;
  - `-sn` non privilégié → découverte connect, `degradation_reason=arp_unavailable`.

### 5.4 Adaptateur futur (non implémenté en V1)

Si B devient nécessaire, elle devra passer par une **interface unique** :

```python
class ScanRunner(Protocol):
    def run(self, argv: list[str], timeout: float,
            should_stop: Callable[[], bool] | None = None) -> CompletedProcess: ...
```

- `LocalScanRunner` : comportement actuel (aucune élévation).
- `PrivilegedScanRunner` : wrapper D2, validation stricte des arguments, gestion des signaux et des flux.
- Aucun module de scan ne connaît l'implémentation.

### 5.5 Ce que l'implémenteur **ne doit pas** faire

- Ajouter `sudo` dans `detect/*` ou `recon/*`.
- Modifier `core/process_control.py` pour « deviner » une élévation.
- Changer `HOME` ou `SUDO_USER` pour forcer un chemin.
- Modifier le hash `network_id`.

### 5.6 Coordination avec SENTINEL-NETID-01

- **Aucun privilège dans `network_id`** : le hash reste `(CIDR, gateway_ip, gateway_mac)`.
- Le `ScanContext` peut porter un champ **métadonnée** `identity_confidence` (`gateway_mac_known` / `unknown`) pour l'affichage et la comparabilité, **sans entrer dans le hash**.
- **Aucune dépendance technique imposée** entre les tickets : TOOL-01 peut être livré avant NETID-01 ; NETID-01 peut être livré sans TOOL-01.
- Séquence approuvée : **TOOL-01 puis SENTINEL-NETID-01**.

---

## 6. Contrat de contexte de scan

### 6.1 Objectif

Caractériser **chaque observation** pour :
- savoir ce qui a réellement été exécuté ;
- distinguer absence réelle, absence d'observation, filtration, indisponibilité et incomplétude ;
- décider si deux scans sont comparables ;
- empêcher qu'un scan moins couvert dégrade une observation fiable.

### 6.2 Enumérations proposées

```python
class Technique(str, Enum):
    TCP_CONNECT = "tcp_connect"
    TCP_SYN = "tcp_syn"
    UDP = "udp"
    OS = "os"
    DISCOVERY_ARP = "discovery_arp"
    DISCOVERY_CONNECT = "discovery_connect"
    DISCOVERY_ICMP = "discovery_icmp"
    VERSION = "version"

class Completeness(str, Enum):
    COMPLETE = "complete"
    INCOMPLETE = "incomplete"
    FAILED = "failed"
    CANCELLED = "cancelled"

class PrivilegeMode(str, Enum):
    UNPRIVILEGED = "unprivileged"
    CAPABILITIES = "capabilities"
    ROOT = "root"
    UNKNOWN = "unknown"

class PortObservation(str, Enum):
    OPEN = "open"
    CLOSED = "closed"              # preuve explicite
    FILTERED = "filtered"
    OPEN_OR_FILTERED = "open|filtered"
    NOT_OBSERVED = "not_observed"  # aucune donnée exploitable
    UNAVAILABLE = "unavailable"    # technique non exécutée
```

### 6.3 Structure `ScanContext`

```python
@dataclass(frozen=True)
class ScanContext:
    version: int                       # 1
    scan_id: str                       # uuid de l'invocation
    started_at: str                    # ISO 8601
    finished_at: str | None
    session_id: str                    # session audit ou run Sentinel
    module: str                        # tcp_scan | udp_scan | device_fingerprint | sentinel_baseline | sentinel_monitor | verify
    protocol: str                      # tcp | udp | icmp | os | mixed
    profile: str                       # normal | stealth | aggressive | sentinel
    requested_techniques: tuple[str, ...]
    effective_techniques: tuple[str, ...]
    options: dict[str, str]            # ports, timing, version_intensity, skip_discovery, osscan_guess
    privilege_mode: PrivilegeMode
    effective_uid: int
    caps_digest: str                   # empreinte courte de CapEff + file caps
    nmap_version: str | None
    nmap_privileged_env: bool
    coverage: "ScanCoverage"
    completeness: Completeness
    degradation_reasons: tuple[str, ...]
    xml_validated: bool
    runstats_exit: str | None
    identity_confidence: str | None    # métadonnée NETID, jamais dans le hash
```

```python
@dataclass(frozen=True)
class ScanCoverage:
    requested_ports: tuple[int, ...] | None
    scanned_ports: tuple[int, ...] | None
    protocols: tuple[str, ...]
    arp_used: bool | None
    os_attempted: bool
    os_succeeded: bool
    udp_attempted: bool
    udp_succeeded: bool
```

### 6.4 Provenance par observation

Pour chaque hôte/port observé, conserver :

```python
@dataclass(frozen=True)
class ObservationOrigin:
    scan_id: str
    session_id: str
    module: str
    technique: str
    privilege_mode: str
    completeness: str
    timestamp: str
    coverage_rank: int
```

### 6.5 Distinctions obligatoires

| Situation | Représentation | Ne doit jamais devenir |
|---|---|---|
| Port fermé observé | `CLOSED` + preuve explicite | une absence d'observation |
| Port non observé (scan incomplet) | `NOT_OBSERVED` / `INCOMPLETE` | `CLOSED` ou « disparu » |
| Port filtré | `FILTERED` | `CLOSED` |
| Technique non exécutée | `UNAVAILABLE` | `CLOSED` / `NOT_OBSERVED` |
| Scan échoué | `FAILED` | un scan vide réussi |
| `open|filtered` | `OPEN_OR_FILTERED` | `OPEN` confirmé |

### 6.6 Conséquences par consommateur

| Consommateur | Ce qu'il reçoit | Règle |
|---|---|---|
| Ports / états | `PortObservation` + origine | Aucun état fabriqué |
| `Finding` | inchangé (aucun champ ajouté) | La provenance vit **hors** du Finding |
| Scoring | inchangé | Un Finding non comparable n'est pas créé |
| VERIFY | contexte du contrôle + contexte initial | `PARTIAL` si non comparable |
| Événements | `details.context` (JSON) | Rétro-compatible |
| Rapports | section « couverture / provenance » | Lecture seule |
| Baselines | origine + rang de couverture | Protection §8 |

### 6.7 Où persister (résumé, détail §10)

| Emplacement | Sans changement de schéma ? | Recommandation |
|---|---|---|
| `scan_outcomes.context_json` | non (colonne additive) | **recommandé** pour les sessions |
| `baseline.origin_json` | non (colonne additive) | **recommandé** pour Sentinel |
| `events.details.context` | **oui** (JSON existant) | immédiat, sans DDL |
| Fichier JSON séparé | oui | non recommandé (cycle de vie) |
| Mémoire seule | oui | insuffisant pour la comparaison inter-runs |

---

## 7. Politique de comparabilité

### 7.1 Clé de comparabilité

Deux scans sont comparables si et seulement si :

```text
(clé) = (
  protocol,                    # tcp | udp | os | discovery
  effective_technique,         # tcp_syn | tcp_connect | udp | arp | connect
  coverage_scope_signature     # ports demandés, -Pn, -sV, -O, découverte
)
```

- `profile` **n'entre pas** dans la clé : c'est la technique **effective** qui compte.
- `nmap_version` **n'entre pas** dans la clé par défaut (même sémantique attendue) ; peut être un avertissement séparé.

### 7.2 Statuts

| Statut | Signification |
|---|---|
| `COMPARABLE` | Même clé, deux scans `COMPLETE`. |
| `NOT_COMPARABLE` | Clé différente (technique, protocole, périmètre). |
| `INSUFFICIENT` | Au moins un scan `INCOMPLETE`/`FAILED`/`CANCELLED`. |
| `UNKNOWN` | Contexte absent (anciennes données). |

### 7.3 Les sept cas

| # | Cas | Statut | Comportement attendu |
|---|---|---|---|
| 1 | Privilégié → non privilégié | `NOT_COMPARABLE` | Ne pas émettre `port_not_open` ; conserver la baseline supérieure ; marquer « visibilité réduite ». |
| 2 | Non privilégié → privilégié | `NOT_COMPARABLE` | Les nouvelles observations peuvent **enrichir** (union) ; aucun downgrade ; `new_host`/`new_port` autorisés avec provenance. |
| 3 | TCP connect → TCP SYN | `NOT_COMPARABLE` | SYN peut **remplacer** une observation connect si `COMPLETE` et port observé ; l'inverse est interdit. |
| 4 | UDP disponible → indisponible | `NOT_COMPARABLE` | Observations UDP conservées ; aucun `CLOSED` ; marquer `UNAVAILABLE`. |
| 5 | Incomplet → complet | `INSUFFICIENT` → `COMPARABLE` après | Le complet peut remplacer l'incomplet ; l'incomplet ne remplace jamais. |
| 6 | Changement de profil | dépend de la technique effective | Si `normal`→`stealth` change SYN/connect → `NOT_COMPARABLE` ; sinon `COMPARABLE`. |
| 7 | Changement de technique (`-Pn`, `-sV`, ports) | `NOT_COMPARABLE` si périmètre change | Comparer uniquement le sous-ensemble réellement couvert ; jamais conclure sur le reste. |

### 7.4 Règles vérifiables (pseudo-code)

```python
def compare(previous: ScanContext, current: ScanContext) -> Status:
    if previous.completeness != COMPLETE or current.completeness != COMPLETE:
        return INSUFFICIENT
    if key(previous) != key(current):
        return NOT_COMPARABLE
    return COMPARABLE
```

### 7.5 Interdictions

- Assimiler `NOT_OBSERVED`/`UNAVAILABLE` à `CLOSED`.
- Émettre une disparition de service sur un scan `NOT_COMPARABLE`.
- Utiliser un `Finding` `VERIFIED` comme preuve si le contrôle était `INSUFFICIENT`.
- Faire consommer le quota de notification par un événement issu d'un scan non comparable (recommandé).

---

## 8. Protection des baselines

### 8.1 Rang de couverture

```
coverage_rank = (technique_rank, completeness_rank)
technique_rank : SYN=3, UDP=3, CONNECT=2, DISCOVERY_CONNECT=1
completeness_rank : COMPLETE=3, INCOMPLETE=1, FAILED=0, CANCELLED=0
```

### 8.2 Règles

1. **Monotonie** : une observation de rang inférieur ne remplace jamais une observation de rang supérieur pour le même port.
2. **Enrichissement** : une observation de rang supérieur ou égal peut ajouter un port/hôte inconnu, avec provenance.
3. **Absence** : `NOT_OBSERVED`/`UNAVAILABLE`/`INCOMPLETE` ne supprime rien et ne ferme rien.
4. **Fermeture** : `port_not_open` exige (a) deux scans `COMPLETE`, (b) contextes `COMPARABLE`, (c) `closed` explicite pour la preuve D5-B ; sinon libellé historique.
5. **Réapprentissage (`--relearn`)** : si le contexte diffère du dernier connu, demander une confirmation explicite ; ne jamais remplacer silencieusement une baseline supérieure par une inférieure.
6. **Historique** : les événements existants ne sont ni réécrits ni supprimés.

### 8.3 Pseudo-code de fusion (proposition)

```python
def merge(previous: dict[port, Observation], current: dict[port, Observation]):
    for port, new in current.items():
        old = previous.get(port)
        if old is None:
            previous[port] = new            # enrichissement
        elif new.coverage_rank >= old.coverage_rank:
            previous[port] = new            # upgrade autorisé
        else:
            keep old                        # jamais de downgrade
    # les ports absents du scan courant ne sont jamais supprimés ici
```

### 8.4 `relearn`

- `force_relearn` reste une action explicite de l'utilisateur.
- Le système doit afficher : contexte précédent, contexte courant, conséquence (« couverture inférieure : les observations supérieures seront conservées »).
- Aucune suppression automatique d'entrées non observées.

---

## 9. Spécification de `netlab doctor`

### 9.1 Principe

Lecture seule stricte : aucun scan, aucun mot de passe, aucune capability modifiée, **aucun fichier écrit**.

> **Écart actuel à corriger [F] :** `check_netlab_dir()` écrit puis supprime `.doctor_write_probe` (`core/dependencies.py:216-227`). Cela contredit « ne modifier aucun fichier ». Proposition : remplacer par `os.access(path, W_OK)` + `stat` (propriétaire/mode), et réserver la sonde d'écriture à une option explicite `--write-probe` (décision §14).

### 9.2 Structure de sortie proposée

```text
NetLab doctor — diagnostic en lecture seule

[1] Outil
  nmap              /usr/bin/nmap           7.94SVN        OK
  python            3.12.3                                  OK

[2] Version
  nmap              connue (7.94SVN)

[3] Compatibilité des options
  -sT  -sS  -sU  -sV  -O  -sn  -Pn  -oX  -p   présentes dans --help

[4] Privilèges et fonctionnalités
  TCP Connect       DISPONIBLE     aucun privilège raw requis
  TCP SYN           INDISPONIBLE   raw sockets non disponibles
  UDP               INDISPONIBLE   -sU nécessite des privilèges raw
  OS Detection      INDISPONIBLE   -O nécessite des privilèges raw
  Découverte ARP    LIMITÉE        découverte connect 80/443 uniquement
  Version detection DISPONIBLE     via connect ; résultats possiblement différents

[5] Couverture effective
  Mode              unprivileged
  Effet             couverture réduite : les scans privilégiés peuvent voir
                    davantage d'hôtes et d'états. Les résultats ne sont pas
                    directement comparables à un scan privilégié.

[6] Persistance
  ~/.netlab                /home/anonymous/.netlab   anonymous  0775   OK
  sessions/                ...                        anonymous  0775   OK
  sentinel/                ...                        anonymous  0775   OK
  whitelist                ...                        anonymous  0600   OK
  rapport par défaut       ...                        anonymous  0755   OK
  SUDO_USER                absent                                 OK
  incohérence de chemins   aucune

Résultat : environnement prêt (fonctionnalités limitées : SYN, UDP, OS).
```

### 9.3 Statuts

| Statut | Sens |
|---|---|
| `DISPONIBLE` | Prouvé utilisable dans le contexte courant. |
| `LIMITÉ` | Utilisable avec une couverture réduite. |
| `INDISPONIBLE` | Non utilisable (privilèges manquants, option absente). |
| `INDÉTERMINÉ` | Non prouvable sans test réseau. |

### 9.4 Codes de sortie

| Code | Condition |
|---|---|
| 0 | Python OK + Nmap présent + `~/.netlab` utilisable, **même si** des fonctionnalités sont `LIMITÉ`/`INDISPONIBLE`. |
| 1 | Bloquant : Nmap absent, Python < 3.11, `~/.netlab` inutilisable. |
| 2 (optionnel) | `--strict` : au moins une fonctionnalité attendue `INDISPONIBLE`. |

### 9.5 Détection certaine vs indéterminée

| Certain | Indéterminé |
|---|---|
| présence/version Nmap | comportement réel sur une cible |
| `euid`, `CapEff` du processus | capacités d'un futur sous-processus |
| options listées par `--help` | compatibilité sémantique exacte |
| chemins résolus, propriétaire, mode | accessibilité future si un autre utilisateur a créé les fichiers |
| `NMAP_PRIVILEGED` positionné | effet réel des caps sur chaque technique |

---

## 10. Impacts SQLite et persistance

### 10.1 Contraintes

- Aucune migration de données.
- Compatibilité avec les bases existantes (anciennes sessions, anciennes baselines).
- Aucun changement du contrat `Finding`.
- Priorité à l'additif et au nullable.

### 10.2 Options

| Option | Coût | Avantages | Inconvénients |
|---|---|---|---|
| **A. Aucune persistance** (mémoire/affichage) | nul | zéro risque | comparaison inter-runs impossible |
| **B. Colonnes JSON additives** | faible | rétro-compatible, NULL = inconnu | `ALTER TABLE` à gérer |
| **C. Table dédiée `scan_contexts`** | moyen | normalisé, requêtable | jointures, plus de code |
| **D. Fichiers JSON séparés** | moyen | zéro DDL | cycle de vie, permissions, sauvegarde |

### 10.3 Recommandation

**[P] Option B pour la V1**, avec deux colonnes additives :

```sql
-- Session DB (scan_outcomes)
ALTER TABLE scan_outcomes ADD COLUMN context_json TEXT;   -- NULL = inconnu

-- Sentinel DB (baseline)
ALTER TABLE baseline ADD COLUMN origin_json TEXT;         -- NULL = inconnu
```

- Garde d'idempotence : `PRAGMA table_info(...)` (précédent existant : `sessions.discover_status`, `core/database.py:207-211`).
- Aucun remplissage rétroactif : les lignes anciennes restent `NULL` → statut `UNKNOWN`, jamais `NOT_COMPARABLE` par défaut.
- Pas de `NOT NULL`, pas de valeur par défaut calculée, pas de backfill.

### 10.4 Évolution des fonctions

| Fonction | Évolution |
|---|---|
| `_create_scan_outcomes_table` | ajouter la colonne si absente |
| `save_scan_outcome(..., context_json=None)` | paramètre optionnel ; `INSERT OR REPLACE` conserve la compatibilité |
| `get_scan_outcomes` | exposer `context_json` (dict ou None) |
| `sentinel_save_baseline_entry(..., origin_json=None)` | paramètre optionnel |
| `sentinel_get_baseline_entries` | exposer `origin_json` |
| `sentinel_save_event` | aucun changement : `details` accepte déjà du JSON |

### 10.5 Ce qui peut être évité

- Pour les **événements Sentinel**, `details` existe déjà : aucune DDL n'est nécessaire pour porter le contexte.
- Pour la **première itération**, le contexte peut rester en mémoire/affichage ; la persistance n'est requise que pour la comparaison inter-runs et la protection de baseline.

---

## 11. Lots d'implémentation

> Découpage minimal, sans refactorisation générale. Chaque lot est livrable et testable indépendamment.

### Lot L1 — `ScanContext` et collecte (aucune persistance)

- **Fichiers :** nouveau `core/scan_context.py` ; `detect/tcp_scan.py`, `detect/udp_scan.py`, `recon/device_fingerprint.py`.
- **Contrats :** dataclasses §6.3/§6.4 ; dérivation de `effective_techniques` depuis `scaninfo type` (TCP), `protocol` (UDP), `--help`/contexte.
- **Risques :** dépendance à la présence de `scaninfo type` ; XML UDP sans scaninfo.
- **Tests :** `tests/test_scan_context.py` (nouveau) — dérivation SYN/connect/UDP, complétude, raisons de dégradation.
- **Critères :** un scan simulé produit un `ScanContext` complet ; aucun comportement de scan modifié.
- **Dépendances :** aucune.

### Lot L2 — Politique de comparabilité (pure)

- **Fichiers :** nouveau `core/scan_comparability.py`.
- **Contrats :** `compare(previous, current) -> Status` ; `coverage_rank` ; `merge` (proposition §8.3).
- **Risques :** règles trop strictes → tout devient `NOT_COMPARABLE` ; à calibrer.
- **Tests :** `tests/test_scan_comparability.py` — les 7 cas §7.3 + absence/incomplet.
- **Critères :** aucun accès I/O/réseau ; table de vérité vérifiée.
- **Dépendances :** L1.

### Lot L3 — Persistance additive des sessions

- **Fichiers :** `core/database.py` (`_create_scan_outcomes_table`, `save_scan_outcome`, `get_scan_outcomes`) ; `cli.py` (`record_outcome`).
- **Contrats :** `context_json` optionnel ; `NULL` = inconnu.
- **Risques :** anciennes bases sans colonne ; `INSERT OR REPLACE` doit préserver la colonne.
- **Tests :** `tests/test_scan_outcomes.py` — base ancienne, colonne absente, aller-retour JSON, `NULL`.
- **Critères :** aucune régression T20 ; bases existantes lisibles.
- **Dépendances :** L1.

### Lot L4 — Protection des baselines Sentinel

- **Fichiers :** `sentinel/baseline.py`, `sentinel/sentinel_manager.py`, `core/database.py` (colonne `origin_json`).
- **Contrats :** rang de couverture, fusion monotone, `port_not_open` conditionné.
- **Risques :** régression A1/D5-B ; faux `NOT_COMPARABLE` sur les tests existants.
- **Tests :** `tests/test_sentinel_baseline_reliability.py` (ajouts), `tests/test_sentinel_comparability.py` (nouveau).
- **Critères :** un scan inférieur ne supprime/ferme rien ; un scan supérieur enrichit ; événements inchangés.
- **Dépendances :** L1, L2, L3.

### Lot L5 — `doctor` v2 (six couches)

- **Fichiers :** `core/dependencies.py`, `cli.py`.
- **Contrats :** statuts §9.3 ; sortie §9.2 ; codes §9.4 ; lecture seule (§9.1).
- **Risques :** suppression de la sonde d'écriture → changer un comportement existant.
- **Tests :** `tests/test_cli_doctor.py`, `tests/test_dependencies.py` — mocks caps/uid/chemins, absence de réseau, absence d'écriture.
- **Critères :** aucune écriture ; aucun mot de passe ; distinction des quatre statuts ; exit 0 si seule la couverture est limitée.
- **Dépendances :** aucune (peut être livré en premier).

### Lot L6 — Affichage et rapports

- **Fichiers :** `cli.py` (résumé de scan, avertissement de contexte), `reports/generator.py`, template HTML.
- **Contrats :** section « couverture / provenance » ; avertissement si contexte différent.
- **Risques :** régression T20 (rapports) ; tests d'affichage fragiles.
- **Tests :** `tests/test_reports.py`, `tests/test_cli.py`.
- **Critères :** rapport HTML/JSON inchangé sur les clés existantes ; contexte affiché si présent.
- **Dépendances :** L3.

### Lot L7 — Backend privilégié (documentation/détection uniquement)

- **Fichiers :** documentation (`docs/`), `core/dependencies.py` (détection), **aucun** `sudo` dans le code.
- **Contrats :** D1/D2 décrits ; `doctor` détecte les caps/wrapper.
- **Risques :** documenter une voie non testée.
- **Tests :** mocks de caps ; pas de test système réel.
- **Critères :** aucune élévation applicative ; la détection est explicite.
- **Dépendances :** L5.

---

## 12. Matrice de tests et critères d'acceptation

| Cas | Entrée simulée | Attendu | Lot |
|---|---|---|---|
| Contexte SYN | XML `scaninfo type="syn"` | `effective=tcp_syn`, `COMPLETE` | L1 |
| Contexte connect | XML `scaninfo type="connect"` | `effective=tcp_connect` | L1 |
| Contexte UDP | XML UDP complet | `protocol=udp`, `COMPLETE` | L1 |
| UDP sans privilèges | rc≠0 / nmap refuse | `FAILED`, `reason=privilege` | L1 |
| Contexte OS indisponible | `-O` rc≠0 | `degradation_reasons=[os_unavailable]` | L1 |
| Comparaison SYN→connect | deux contextes | `NOT_COMPARABLE` | L2 |
| Comparaison complet→incomplet | deux contextes | `INSUFFICIENT` | L2 |
| Fusion downgrade | port supérieur + scan inférieur | port conservé | L2 |
| Persistance NULL | base ancienne | `context_json=NULL`, statut `UNKNOWN` | L3 |
| Aller-retour JSON | contexte sérialisé | identique | L3 |
| Baseline protégée | scan inférieur | aucune suppression/fermeture | L4 |
| Fermeture | 2 scans comparables + `closed` | `port_not_open` avec preuve D5-B | L4 |
| Fermeture non comparable | 2 scans non comparables | aucun `port_not_open` | L4 |
| Doctor sans écriture | `doctor` | aucun fichier créé | L5 |
| Doctor caps | `CapEff=0`, pas de caps Nmap | SYN/UDP/OS `INDISPONIBLE` | L5 |
| Doctor caps présentes | caps simulées | SYN/UDP/OS `DISPONIBLE` | L5 |
| Doctor persistance | `SUDO_USER` + `HOME` incohérent | avertissement | L5 |
| Rapport | session avec contexte | section affichée, clés existantes intactes | L6 |

**Critères globaux :** aucune régression des suites existantes ; tests déterministes (faux Nmap, mocks caps/uid) ; aucun réseau.

---

## 13. Risques et limites

| # | Risque | Mitigation |
|---|---|---|
| R1 | La colonne `context_json` casse d'anciennes bases | DDL additive idempotente + `NULL` + tests base ancienne |
| R2 | `scaninfo type` absent/inhabituel selon version Nmap | repli `UNKNOWN` + `degradation_reason`, jamais de conclusion |
| R3 | Règles de comparabilité trop strictes | table de vérité explicite, tests des 7 cas, revue propriétaire |
| R4 | Règles trop permissives → faux `port_not_open` | exiger `COMPARABLE` + `COMPLETE` + `closed` explicite |
| R5 | `doctor` sans sonde d'écriture laisse passer un faux positif d'écriture (ACL) | documenter la limite ; option `--write-probe` |
| R6 | Détection des caps non portable | `getxattr` + repli `getcap` ; statut `INDÉTERMINÉ` sinon |
| R7 | Documentation D1/D2 non testée en réel | limiter à la détection ; validation labo séparée |
| R8 | Performance sur matériel modeste | aucun daemon ; contextes légers ; pas de scan supplémentaire |
| R9 | Interaction avec SENTINEL-NETID-01 | aucune dépendance ; métadonnée seulement |
| R10 | Windows | hors V1 ; ne pas promettre la parité |

---

## 14. Décisions encore nécessaires au propriétaire

1. **Persistance du contexte** : colonnes JSON additives (recommandé) vs table dédiée vs mémoire seule.
2. **Backend privilégié** : aucun (V1), D1 (caps) ou D2 (wrapper sudoers) — et qui l'installe.
3. **`doctor` et la sonde d'écriture** : remplacer par `os.access` (lecture seule) ou conserver la sonde derrière `--write-probe`.
4. **Code de sortie `doctor`** : 0 avec fonctionnalités limitées (recommandé) ou 2 en mode `--strict`.
5. **Politique `--relearn`** : confirmation systématique en changement de contexte, ou blocage.
6. **Clé de comparabilité** : inclure ou non la version Nmap (recommandé : non, avertissement séparé).
7. **Portée V1** : Linux uniquement (recommandé) ; Windows documenté hors périmètre.
8. **Libellés utilisateur** : valider les messages §9.2.

---

## 15. SHA-256 du livrable

Ce document a été écrit en une passe, puis son empreinte SHA-256 a été calculée **sans modification ultérieure**. La valeur exacte est reportée dans le compte rendu de mission.

Vérification :

```bash
sha256sum agent-exchange/tool-01/TOOL-01-ARCHITECTURE-PROPOSAL.md
```

---

## Annexe A — Références vérifiées

| Sujet | Référence |
|---|---|
| Appels Nmap TCP | `detect/tcp_scan.py:395-477` |
| Profils TCP | `detect/tcp_scan.py:58-63` |
| Appels Nmap UDP | `detect/udp_scan.py:156-191` |
| Découverte / OS | `recon/device_fingerprint.py:164-229` |
| Processus / interruption | `core/process_control.py:42-98` |
| `doctor` actuel | `core/dependencies.py:114-373`, `cli.py:236-285` |
| Sonde d'écriture `doctor` | `core/dependencies.py:216-227` |
| Résolution home sudo | `core/database.py:56-88` |
| Chemins non sudo-aware | `core/dependencies.py:168-174`, `sentinel/whitelist.py:50`, `cli.py:2274`, `cleanup/artifact_detector.py:128,146` |
| `scan_outcomes` | `core/database.py:282-299,759-840` |
| Sessions (précédent ALTER) | `core/database.py:190-211` |
| `Finding` (contrat inchangé) | `core/finding.py:158-204` |
| Baseline Sentinel | `core/database.py:1327-1339`, `sentinel/baseline.py:100-103,565-680` |
| Comparaison / transitions | `sentinel/sentinel_manager.py:516-662` |
| Identité réseau | `sentinel/baseline.py:58-79,155-175,343-377` |
| Verrou / contrôle | `sentinel/lifecycle.py:160-231` |
| `scaninfo type` | XML Nmap ; tests `tests/test_scan_outcomes.py:210,544` |

## Annexe B — Exemple de `context_json`

```json
{
  "version": 1,
  "scan_id": "1f3c…",
  "started_at": "2026-11-27T10:00:00+00:00",
  "session_id": "session-ab12cd34",
  "module": "tcp_scan",
  "protocol": "tcp",
  "profile": "normal",
  "requested_techniques": ["sV"],
  "effective_techniques": ["tcp_connect", "version"],
  "options": {"ports": "1-1024,8080", "timing": "T3", "version_intensity": "5", "skip_discovery": "false"},
  "privilege_mode": "unprivileged",
  "effective_uid": 1000,
  "caps_digest": "none",
  "nmap_version": "7.94SVN",
  "nmap_privileged_env": false,
  "coverage": {
    "requested_ports": [22, 80],
    "scanned_ports": [22, 80],
    "protocols": ["tcp"],
    "arp_used": false,
    "os_attempted": false,
    "os_succeeded": false,
    "udp_attempted": false,
    "udp_succeeded": false
  },
  "completeness": "complete",
  "degradation_reasons": ["arp_unavailable"],
  "xml_validated": true,
  "runstats_exit": "success",
  "identity_confidence": "gateway_mac_known"
}
```

## Annexe C — Glossaire

| Terme | Sens |
|---|---|
| `ScanContext` | Description structurée d'une exécution de scan (mode, technique, couverture, complétude). |
| `ObservationOrigin` | Provenance d'une observation de port/hôte. |
| `coverage_rank` | Rang comparable d'une couverture (technique + complétude). |
| `NOT_COMPARABLE` | Deux scans ne peuvent pas être comparés (technique/protocole/périmètre différents). |
| `INSUFFICIENT` | Au moins un scan est incomplet/échoué : aucune conclusion. |
| `effective_technique` | Technique réellement exécutée (SYN vs connect, UDP, ARP), pas le profil demandé. |
| `D1` / `D2` | Backend privilégié externe : caps Nmap / wrapper sudoers borné. |
