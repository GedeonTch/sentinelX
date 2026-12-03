# SENTINELX — TOOL-01 : proposition d'architecture V2.1

> **Statut : proposition documentaire ciblée après contre-audit final — aucune implémentation.**
> **Date :** 2026-11-27
> **Branche / HEAD de référence :** `a4-arena` / `163a73ceb9d20bc295b1f7f4a27169c0081ea7a3`
> **Remplace pour revue seulement :** V2 `TOOL-01-ARCHITECTURE-PROPOSAL-V2.md` (intacte ; empreinte communiquée au rapport de mission).
> **Rapports sources intacts :** audits TOOL-01, V1, V2 et `TOOL-01-ANTIGRAVITY-REVIEW-V2.md`.
> **Limite :** ce document propose des contrats et options ; il n'approuve ni schéma, ni commande CLI, ni politique root, ni backend privilégié.

## 0. Autorité et périmètre

- Les décisions propriétaires de §1 prévalent ; aucun point figé n'est rouvert.
- Cette révision corrige les défauts démontrés de V2 et ne constitue pas une nouvelle architecture générale.
- TOOL-01 couvre diagnostic des capacités, contexte/provenance, comparabilité, protection des résultats et sécurité des chemins affectés par les modes d'exécution.
- SCAN-01 conserve son périmètre (fiabilité/complétude des scans TCP/UDP/service-version). Son gate UDP est une dépendance de fait pour considérer UDP `COMPLETE`; V2.1 ne le redéfinit pas.
- SENTINEL-NETID-01 conserve son périmètre distinct (UNKNOWN/CHANGED et continuité d'identité). TOOL-01 ne calcule, n'enrichit ni ne modifie `network_id`.
- L'identité d'une exécution d'audit repose sur `session_id`; celle du stockage Sentinel sur `network_id`. `run_session_id` et `cycle_id` sont des références éventuelles de provenance, pas des substituts.
- Windows demeure dans le périmètre V1. Aucune primitive POSIX ne doit être appelée sans test de disponibilité/plateforme.
- Aucun `setcap` sur le Python système partagé. D2 (wrapper sudo) est exclu du périmètre d'implémentation V1 proposé tant qu'un arrêt root sûr n'est pas spécifié et démontré.

**Marqueurs :** `[F]` fait vérifié ; `[P]` proposition ; `[OWNER]` décision réservée ; `[LAB]` validation réelle non exécutée.

## 1. Décisions propriétaire établies

| ID | Décision | Application V2.1 |
|---|---|---|
| O-01 | Nmap est le moteur V1 non négociable ; son absence bloque les fonctionnalités qui en dépendent. | Pas de remplacement. Échec bloquant seulement pour les fonctions Nmap. |
| O-02 | Version Nmap impossible à détecter = avertissement, pas échec automatique. | Connue uniquement après rc 0 et version lue depuis stdout. |
| O-03 | `doctor` distingue disponibilité, version, options, privilèges, couverture, persistance. | Diagnostic par fonctionnalité et par plateforme. |
| O-04 | Des privilèges insuffisants pour une fonction n'invalident pas tout l'environnement. | États `DISPONIBLE`, `LIMITÉ`, `INDISPONIBLE`, `INDÉTERMINÉ`. |
| O-05 | Couverture non privilégiée et privilégiée non équivalentes. | Technique effective et différences expliquées à l'utilisateur. |
| O-06 | Baseline Sentinel unique, enrichie par plusieurs contextes. | Pas de base séparée par mode de privilège. |
| O-07 | Provenance/complétude conservées ; couverture inférieure ne dégrade pas une observation fiable supérieure. | Fusion protégée, par protocole et observation. |
| O-08 | Comparaisons incompatibles bloquées ou `NOT_COMPARABLE`. | Compatibilité et dominance sont des axes séparés (§4). |
| O-09 | Un vrai changement de passerelle peut créer un nouveau `network_id`, sans migration/suppression. | SENTINEL-NETID-01 seul traite la résolution. |
| O-10 | Un changement de privilèges ne modifie jamais artificiellement `network_id`. | Métadonnée de contexte seulement. |
| O-11 | Windows demeure dans le périmètre V1. | Disponibilité Windows détaillée par fonction, sans prétendre que Npcap/Admin est présent. |
| O-12 | DEC-05 refuse `creds check/list/show` sous `euid==0`, sans exception implicite. | Aucune option root globale ne peut contourner les commandes credentials. |
| O-13 | NETID : UNKNOWN ≠ CHANGED ; réutilisation fiable et non ambiguë seulement ; ambiguïté → UNKNOWN, sans nouvelle baseline ; changement confirmé → nouvel ID possible, ancien historique intact. | Résolution avant toute écriture dans la DB Sentinel. |
| O-14 | TOOL-01 puis SENTINEL-NETID-01 ; tickets distincts, pas de dépendance technique imposée. | Aucun ticket/rôle fusionné. |

## 2. Faits vérifiés et limites

| Fait | Source / portée |
|---|---|
| Nmap est lancé sans élévation depuis TCP, UDP et discovery/OS ; le processus enfant hérite de son contexte. | `detect/tcp_scan.py`, `detect/udp_scan.py`, `recon/device_fingerprint.py`, `core/process_control.py`. |
| Scapy ARP est exécuté par Python et ne bénéficie pas des file caps Nmap. | `sentinel/arp_probe.py:67-110`. Une erreur Scapy neutralise l'absence; certains chemins peuvent cependant devenir dégradés. |
| La table Sentinel `baseline` a seulement `id TEXT PRIMARY KEY`; aucun UNIQUE naturel sur identité + asset. | `core/database.py:init_sentinel_db()`. Un `ON CONFLICT` sur la clé naturelle serait invalide sans nouvelle contrainte. |
| `sentinel_replace_baseline`, `sentinel_upsert_baseline_entries` et `store_recovered_host_baseline` utilisent des transactions DELETE+INSERT. | `core/database.py:1528-1660`; `sentinel/baseline.py:488-560`. Ces chemins doivent tous conserver les observations/provenances. |
| `learn_baseline(force_relearn=True)` peut retirer des hôtes absents de `active_ips`. | `sentinel/baseline.py:629-716`. Une confirmation seule ne garantit pas la conservation d'une ancienne couverture supérieure. |
| `scan_outcomes` a un contrat imposé à 4 colonnes et `get_scan_outcomes()` retourne des dicts exacts à 4 clés. | `tests/test_scan_outcomes.py:60-135`. V2.1 ne change ni cette table ni sa projection publique. |
| `INSERT OR REPLACE` réinitialise les colonnes absentes de la liste. | `core/database.py:765-810, 1383-1400`. |
| `sentinel-run-*.db` est réservé en `0600`; les DB SQLite ordinaires suivent le mode SQLite/umask ; le contrôle Sentinel est `0700`/lock `0600`. | `core/database.py:1866-1880`, `sentinel/lifecycle.py:160-190`. Ne pas résumer toutes les DB à un seul mode. |
| `_get_arp_mac()` appelle `ip -4 neigh` seulement si `arp -n` est absent/inutilisable (None). `arp -n` rc 0 sans entrée retourne `[]`, donc aucun fallback `ip neigh`. | `sentinel/baseline.py:308-375`. |
| `doctor` actuel crée `.netlab` si absent et teste en écrivant un probe. | `core/dependencies.py:177-227`. Le mode strict read-only proposé supprimerait les deux effets de bord. |
| Nmap help groupe certaines options (`-sS/sT/...`, `-oN/-oX/...`). Version parser actuel ignore rc et concatène stderr. | Rapport Antigravity V2, `core/dependencies.py:141-165,345-373`. |
| `enum4linux-ng` réel est lancé avec `-A -oJ <base> <ip>` dans son venv séparé. | `detect/smb_enum.py:203-240`. |
| Le V2 mélangeait scope global dans VERIFY, persistait trop de ports et confondait statut de compatibilité et direction d'upgrade. | Antigravity V2, constats NC-01/04, Mod-01. |

## 3. Architecture de privilèges retenue pour cadrage

### 3.1 Application et Nmap

**Proposition :** application sous l'identité de l'utilisateur ; aucun `sudo` implicite, aucun daemon/broker. Pour V1, ne prendre en charge que le mode local :

- normal sans raw : TCP connect, version probing selon support, discovery réduite ; fonctions raw marquées limitées/indisponibles ;
- capacités Nmap externes (D1) : détection seulement, jamais appliquées par SentinelX ; disponibilité estimée en tenant compte de `NoNewPrivs`, bounding/inheritable/ambient sets, montage `nosuid` si vérifiable et technique effective de l'enfant ; résultat non prouvé = `INDETERMINED` ;
- Windows : garder le PATH système nécessaire. Npcap **et** accès au pilote (qui peut dépendre d'Admin et de la politique Npcap) sont requis pour les raw techniques ; `-sT` et les méthodes connect restent séparément diagnostiquées. Pas de promesse de Sentinel Monitor passif Windows tant que `ip route`/`arp -n` n'ont pas un backend Windows.

Aucune variable `NMAP_PRIVILEGED=1` ne doit être posée seulement parce que des file capabilities sont visibles : `--privileged` ne confère pas les caps ; `NoNewPrivs=1`, CapBnd ou environnement sandbox peuvent bloquer `execve`.

### 3.2 Scapy distinct

`doctor` montre séparément : importabilité de `scapy.all`, privilèges effectifs du Python (non ceux de Nmap), interface/disponibilité détectable sans envoyer de paquet, et statut Windows/Npcap. `arp_probe.ERROR` reste distingué entre module absent, permission, interface/OS et autre erreur si le contrat existant le permet ; aucun de ces ERROR ne vaut `NOT_OBSERVED`.

Sous D1 (caps Nmap seulement), Scapy ne gagne pas de privilèges. Conséquences Monitor à signaler : reprise ARP/mac-change indisponible, erreurs `arp_probe` sans preuve d'absence ; si `nmap -sn` échoue aussi, le cycle peut échouer plutôt que devenir faussement complet. Ne pas accorder `setcap` à `/usr/bin/python*` partagé.

### 3.3 D2

**Exclu du périmètre V1 proposé.** `exec`, pty, process group ou `sudo -n` ne permettent pas à un parent uid utilisateur de signaler un enfant root ; EPERM reste possible. Il n'existe donc pas de garantie d'arrêt pour timeout/Ctrl+C/`sentinel stop` démontrée par le code actuel. Aucun wrapper n'est déclaré sûr ni implémentable à partir de la V2. Une future proposition distincte devrait prouver un watchdog root avec durée bornée, arrêt et collecte XML/error atomiques, codes d'erreur sans collision, contrôle de la cible et allowlist exhaustive. Les options réelles à considérer incluraient `-T2/-T3/-T4`, `--version-intensity`, `--osscan-guess`, `-oX -`, `-p`, les techniques allowlistées et un terminateur `--`; interdire notamment `-iL`, sorties fichiers (`-oN/-oG/-oA/-oS`, `-oX` autre que `-`), `--script/-sC`, `--datadir`, `--proxies`, et cible option-like. Cette liste ne démontre pas la sécurité D2.

## 4. Deux relations explicites : compatibilité d'observation et dominance

Ne pas encoder comparabilité et enrichissement dans un seul `NOT_COMPARABLE`.

### 4.1 Données requises par observation

Chaque observation porte : `protocol`, `effective_technique`, `port`, `state`, `completeness`, `scope`, `origin_ref`, timestamp. Le contexte fournit `requested_scope`, options influant sur le sens (`-Pn`, `-sV`, découverte, profile réellement exécuté) et les preuves XML/exit. `scope_signature` est canonique et compacte (§6).

### 4.2 Résultat structuré de comparaison

```text
ObservationRelation:
  protocol_match: bool
  target_match: bool
  port_in_both_scopes: bool
  scope_relation: EQUAL | CURRENT_SUBSET | PREVIOUS_SUBSET | OVERLAP | DISJOINT | UNKNOWN
  technique_relation: SAME | CURRENT_UPGRADE | CURRENT_DOWNGRADE | INCOMPATIBLE | UNKNOWN
  completeness_relation: BOTH_COMPLETE | PREVIOUS_INCOMPLETE | CURRENT_INCOMPLETE | BOTH_INCOMPLETE | UNKNOWN
  comparison: COMPARABLE | NOT_COMPARABLE | INSUFFICIENT | UNKNOWN
  dominance: CURRENT_DOMINATES | PREVIOUS_DOMINATES | EQUAL | NEITHER | UNKNOWN
  reason: str
```

`compare(previous, current, port)` est pure, sans I/O et sans mutation. Elle retourne toutes ces dimensions. `enrich(previous_state, current_observation, relation)` reçoit la relation complète et ne la recalculera pas.

### 4.3 Règles ciblées du port

Une comparaison pour un port ne requiert **pas** l'égalité des listes globales si le port est demandé, attribué et complet dans les deux observations. Les scopes complets globaux sont conservés pour expliquer le contexte ; pour VERIFY, l'opération est explicitement « décision sur le Finding/port sélectionné », non comparaison de deux scans globaux.

- Protocole/port/cible différents : incompatible.
- Port absent du périmètre ou non attribué par le gate : `INSUFFICIENT`/`UNKNOWN`, jamais fermé.
- Deux observations `COMPLETE`, même protocole/port, même technique et état explicitement connu : `COMPARABLE` pour ce port, même si le scope courant est un sous-ensemble du précédent.
- SYN et CONNECT ne sont pas « égaux ». CONNECT→SYN donne `CURRENT_UPGRADE`; SYN→CONNECT donne `CURRENT_DOWNGRADE`. Ces relations peuvent alimenter une politique de décision mais ne changent pas l'égalité technique.
- Protocole différent : incomparable, pas de rang partagé TCP/UDP.
- Contexte absent/incomplet : `UNKNOWN`/`INSUFFICIENT`; aucune absence déduite.

### 4.4 Cas requis

| Cas | Relation | Comportement |
|---|---|---|
| Scan initial 1 030 ports puis VERIFY un seul | `CURRENT_SUBSET`; port contrôlé présent dans les deux scopes | Comparer seulement ce port. Si même technique et contrôle complet, VERIFY peut conclure sur ce Finding ; les 1 029 autres ports ne sont pas réévalués. |
| Initial SYN, VERIFY CONNECT | scopes compatibles sur le port, `CURRENT_DOWNGRADE` | Ne pas dégrader l'observation SYN. Le contrôle moins riche ne prouve ni fermeture ni disparition face à la provenance supérieure ; état antérieur conservé, résultat VERIFY `PARTIAL`/non concluant selon contrat final. |
| Initial CONNECT, VERIFY SYN | `CURRENT_UPGRADE` | Observation SYN complète peut enrichir. Pour VERIFY, un `closed` explicite ciblé est une observation supérieure du même port ; autorisation de marquer le Finding VERIFIED à spécifier dans le contrat VERIFY existant, sans altérer les autres Finding/scope. |
| Protocole différent | `protocol_match=false` | Incomparable ; jamais de traduction TCP↔UDP. |
| Contexte inconnu/incomplet | `UNKNOWN`/`INSUFFICIENT` | Conserver état/Finding précédent, pas de fermeture, pas de score/downgrade par absence. |

**Arbitrage propriétaire requis avant que la règle `CURRENT_UPGRADE` modifie le statut VERIFY**, mais pas avant les types de relation ni la conservation de la provenance.

## 5. Provenance et identités de persistance

### 5.1 Contextes séparés, sans identifiants fictifs

```text
ScanContextBase:
  context_id, started_at, finished_at, module, protocol, scope,
  requested/effective techniques, options, privilege_snapshot,
  completeness, degradation_reasons, tool versions (internal only)

AuditSessionContext:
  base + session_id (required), network_id=None, run_session_id=None

SentinelCycleContext:
  base + network_id (required after IdentityResolution),
  run_session_id optional, cycle_id required for one Monitor cycle

ObservationOrigin:
  context_id, subject (host/port), protocol, effective technique,
  state, completeness, scope_signature, timestamp
```

Invariant : scanner/VERIFY renseigne `session_id`, et `network_id=None`, `identity_status=None`; learning/baseline Sentinel renseigne `network_id`; `run_session_id` peut être absent pour certains helpers et n'est pas inventé. `session_id` et `network_id` restent deux espaces distincts conformément au MASTER §3.

### 5.2 Contexte hôte et observations par port

Un contexte **au niveau hôte** est obligatoire même si `ports=[]` : il garde protocole, scope, complétude, technique, identité de cycle et counts. Les observations d'états par port sont des lignes enfants ; ne pas encoder toute la provenance uniquement dans une map indexée par les ports ouverts.

Le stockage distingue :
- **observation** : résultat précis d'un run, immuable et horodaté ;
- **état courant de baseline** : projection matérielle, calculée/fusionnée selon les règles de dominance ;
- **événement** : décision/notification historique, jamais la seule source d'observation.

### 5.3 Scopes compacts

Représentation canonique des plages : texte ASCII de plages triées, disjointes et fusionnées, ex. `1-1024,1433,3306,3389,5432,8080,8443`; un port seul `22`; tout `1-65535`. Pas de tableaux d'entiers dans le JSON.

Normalisation : parser les ports demandés, valider 1…65535, dédupliquer et trier, fusionner les intervalles adjacents/chevauchants, sérialiser en décimal sans zéros de tête. Comparaison de scopes par inclusion d'intervalles, sans matérialiser 65 535 entiers. États observés restent des données clairsemées par port, plus `planned_count`, `attributed_count`, `open_count`, `closed_count`, `filtered_count`, `uncertain_count`.

Ordres de grandeur textuels : scope Sentinel (1 030 ports) ≈ 38 octets ; tout TCP (1–65535) = 7 octets. Les observations d'état ne stockent que les ports explicitement présents ; `<extraports>` reste un agrégat si Nmap ne fournit pas une attribution fiable, pas une énumération inventée.

## 6. Résultats d'exécution et complétude

### 6.1 Résultat interne structuré

Les helpers Nmap doivent à terme préserver, sans casser immédiatement les appels publics existants :

```text
RawNmapResult:
  argv_redacted, returncode, stdout, stderr_redacted,
  timed_out, cancelled, launch_error, duration
```

Les exceptions et causes `TIMEOUT`, `CANCELLED`, outil absent, rc non-zéro et XML incomplet ne doivent plus toutes être aplaties en `None`. La migration de contrat doit se faire par wrapper/adaptateur interne et non par changement accidentel de la valeur publique `List[Finding]`.

### 6.2 États exacts

Enums cohérents :

- `Technique`: `TCP_CONNECT`, `TCP_SYN`, `UDP`, `OS`, `DISCOVERY`, `UNKNOWN`.
- `Completeness`: `COMPLETE`, `INCOMPLETE`, `FAILED`, `TIMEOUT`, `CANCELLED`, `UNKNOWN`.
- `PortState`: `OPEN`, `CLOSED`, `FILTERED`, `OPEN_OR_FILTERED`, `NOT_OBSERVED`, `UNAVAILABLE`.

Cas :
- `-sn` rc 0 + runstats complets + `hosts up=0` : discovery `COMPLETE`, zéro hôte, distinct d'un XML absent.
- TCP pipeline : cible down / pas de port table selon contrat strict courant → `FAILED` ou `INCOMPLETE` déterminé par le résultat brut ; ne pas déclarer un scan hôte complet.
- Sentinel TCP : gate strict incomplet → `INCOMPLETE`, aucune baseline vide.
- `-O` rc≠0/timeout → `FAILED`/`TIMEOUT`, `os_unavailable`; rc 0 sans OS match → tentative terminée, `COMPLETE` du sous-scan OS avec `os_succeeded=false` (sans fingerprint inventé).
- Timeout de subprocess → `TIMEOUT`; interruption → `CANCELLED`; rc non-zéro → `FAILED`; XML mal formé/partiel → `INCOMPLETE`.

### 6.3 Gate UDP

Aucun contexte UDP `COMPLETE` sans gate de SCAN-01. Le gate doit accepter les hostnames en les résolvant/validant via les IP Nmap attendues, et respecter la DTD Nmap : `<extraports state count>` peut être valide sans `extrareasons`, `extrareasons/@ports` étant facultatif. Somme explicite `<port>` + `extraports/@count` doit égaler le nombre prévu sans doublons ; états `open` ne sont pas inventés depuis les agrégats. Jusqu'à validation/livraison du gate, UDP est `UNKNOWN`/`INCOMPLETE` pour les comparaisons — pas de `COMPLETE` supposé.

## 7. Comparabilité, dominance et enrichment

### 7.1 Trois questions distinctes

1. **Compatibilité** : les deux observations portent-elles sur le même protocole, cible, port, sous-scan sémantique et des résultats complets ?
2. **Couverture** : le port concerné figure-t-il dans les deux scopes et a-t-il été attribué exactement ?
3. **Dominance** : laquelle apporte une observation au moins aussi informative pour ce protocole/port ?

Un statut unique `NOT_COMPARABLE` ne peut pas porter ces trois réponses.

### 7.2 Relation structurée

```text
ObservationRelation:
  compatibility: COMPARABLE | NOT_COMPARABLE | INSUFFICIENT | UNKNOWN
  port_covered_before: bool | UNKNOWN
  port_covered_now: bool | UNKNOWN
  scope_relation: EQUAL | CURRENT_SUBSET | PREVIOUS_SUBSET | OVERLAP | DISJOINT | UNKNOWN
  technique_relation: SAME | CURRENT_UPGRADE | CURRENT_DOWNGRADE | INCOMPATIBLE | UNKNOWN
  completeness_relation: BOTH_COMPLETE | PREVIOUS_INCOMPLETE | CURRENT_INCOMPLETE | BOTH_INCOMPLETE | UNKNOWN
  dominance: CURRENT_DOMINATES | PREVIOUS_DOMINATES | EQUAL | NEITHER | UNKNOWN
  reason: stable reason code
```

`compare(previous, current, subject_port)` est pure. `enrich(state, observation, relation)` fait la fusion mais ne choisit jamais la relation.

### 7.3 Règles

- Protocole/target/port différent → `NOT_COMPARABLE`.
- Port hors scope ou non attribué dans une observation → `INSUFFICIENT` pour ce port ; aucun état fermé.
- Deux `COMPLETE`, même protocole/port/technique, état explicite des deux côtés → `COMPARABLE` sur le port, même si un VERIFY `SINGLE_PORT` est un sous-ensemble du scan initial `FULL`.
- Technique `CONNECT→SYN` : compatibilité de protocole/port possible, relation `CURRENT_UPGRADE`, dominance current ; SYN enrichit, ne ferme pas rétroactivement les autres ports.
- `SYN→CONNECT` : `CURRENT_DOWNGRADE`, dominance previous ; garder l'observation SYN et ne pas transformer l'absence/état connect en fermeture fiable.
- Technique/protocole inconnu ou contexte ancien sans provenance → `UNKNOWN`; aucune dégradation.
- Aucun rang global inter-protocoles. TCP, UDP, OS et discovery ne sont pas ordonnés entre eux.

### 7.4 VERIFY (session d'audit uniquement)

VERIFY est lié à un `Finding` et à sa session d'audit, pas à la baseline réseau Sentinel.

- `verify_ports ⊆ initial_requested_scope` est vérifié par inclusion de plages ; l'égalité des listes globales n'est pas requise.
- Initial 1 030 ports → contrôle d'un port : comparer seulement ce port, garder la couverture globale initiale intacte.
- Initial SYN → contrôle CONNECT : contrôle inférieur, ne détruit pas la provenance supérieure ; statut de Finding non concluant/`PARTIAL` si la règle ne permet pas d'établir le résultat.
- Initial CONNECT → contrôle SYN : contrôle supérieur ; son résultat ciblé peut mettre à jour la preuve du port, selon la politique VERIFY existante et les critères `closed` explicite ; ne touche pas les autres ports.
- Protocole différent, scope inconnu, XML incomplet ou erreur : `PARTIAL`/`UNKNOWN`, aucun passage automatique à `VERIFIED`.
- Les résultats VERIFY ne sont pas assimilés aux cycles Sentinel ni à leur `network_id`.

## 8. Persistance : options et contrats réels

### 8.1 `scan_outcomes` : conserver le contrat imposé

Ne pas ajouter de colonne à `scan_outcomes` et ne pas modifier `get_scan_outcomes()` dans TOOL-01 V1 : les tests contractuels imposent quatre colonnes et dicts exacts (`tests/test_scan_outcomes.py`).

**Option privilégiée [P] :** table additive séparée `scan_contexts` dans chaque base de session, clé `context_id TEXT PRIMARY KEY`, avec `session_id`, `target_ip`, `module`, `started_at`, `context_json`; index non unique sur `(session_id,target_ip,module,started_at)`. Elle conserve les runs et retries sans changer le contrat T20. L'interface lecture peut être nouvelle et interne au pipeline/report, sans modifier l'API existante. Toute décision de table reste [OWNER].

Si le propriétaire choisit plutôt une colonne, il faut autoriser explicitement l'évolution du test T20 et maintenir par défaut une projection de quatre colonnes pour l'API historique ; ce n'est pas l'option par défaut.

### 8.2 Sentinel : tables dédiées additives, pas faux UPSERT de `baseline`

Pas de `ON CONFLICT` sur la table `baseline` : aucune clé naturelle UNIQUE ne l'autorise et elle contient des lignes historiques/reprises avec UUID. Ne pas ajouter de UNIQUE ni dédupliquer les historiques automatiquement.

Option de conservation append-only [P] :

```sql
CREATE TABLE IF NOT EXISTS sentinel_scan_contexts (
  context_id TEXT PRIMARY KEY,
  network_id TEXT NOT NULL,
  cycle_id TEXT,
  run_session_id TEXT,
  target_network TEXT NOT NULL,
  gateway_ip TEXT NOT NULL,
  gateway_mac TEXT NOT NULL,
  started_at TEXT NOT NULL,
  module TEXT NOT NULL,
  context_json TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS sentinel_observations (
  observation_id TEXT PRIMARY KEY,
  context_id TEXT NOT NULL,
  asset_id TEXT NOT NULL,
  protocol TEXT NOT NULL,
  port INTEGER,
  state TEXT NOT NULL,
  scope_signature TEXT NOT NULL,
  observed_at TEXT NOT NULL,
  FOREIGN KEY(context_id) REFERENCES sentinel_scan_contexts(context_id),
  UNIQUE(context_id, asset_id, protocol, port)
);
```

- `port IS NULL` représente l'observation hôte/contexte (y compris zéro port ouvert), pas une absence de donnée.
- Chaque insertion de contexte/observations est append-only et idempotente par `context_id`; `INSERT OR IGNORE` peut ne rien écraser. Aucun UPSERT destructif.
- `baseline` reste une projection matérialisée compatible ; les fonctions existantes l'actualisent dans la même transaction après calcul `compare` + `enrich`.
- Tables nouvelles additive/idempotentes ; aucun backfill, aucun delete de données historiques, pas de contrainte unique ajoutée à `baseline`.

### 8.3 Sémantique exacte des chemins existants

| Fonction/chemin | Opération actuelle | Adaptation proposée |
|---|---|---|
| `learn_baseline()` → `sentinel_replace_baseline()` | DELETE de l'identité si `replace`, puis INSERT rows | Construire la projection fusionnée **avant** l'appel ; en `--relearn` couverture inférieure, garder les anciens assets/ports non observés ; append context/observations dans la même transaction. |
| `sentinel_upsert_baseline_entries()` | Pour les IP fournies : supprime lignes identity+asset/IP, insère une nouvelle ligne UUID | Garder cette sémantique atomique mais fournir les entrées déjà fusionnées ; append observations avant/avec même transaction. Ne pas utiliser `ON CONFLICT` naturel. |
| `store_recovered_host_baseline()` | DELETE+INSERT direct pour un hôte, événement de récupération atomique | Même fusion au niveau hôte/port, préserver observations historiques ; contexte et événement dans la transaction si l'événement est fourni. |
| `sentinel_save_baseline_entry()` | `INSERT OR REPLACE`, `services="{}"` | Si utilisé pour provenance, ne pas s'en servir comme UPSERT d'état riche ; remplacer par update/insert explicite sur `id` ou maintenir le modèle actuel sans attacher de provenance là. |
| `save_scan_outcome()` | INSERT OR REPLACE sur PK `(target_ip,module)` | Contrat historique inchangé ; le contexte est append-only dans `scan_contexts`, pas dans l'UPSERT existant. |

### 8.4 Préservation de provenance et de `ports=[]`

- Le contexte hôte est obligatoire pour chaque scan accepté, même si l'ensemble d'états ouverts est vide.
- `ports=[]` avec scan complet est une observation valide de zéro **port ouvert**, mais pas un contexte vide : la ligne hôte porte technique, protocole, scope, counts, complétude, session/cycle et identité réseau éventuelle.
- `sentinel_observations` conserve états explicites (closed/filtered/open/open|filtered) et scope. Les ports non présents restent `NOT_OBSERVED`/inconnus, pas fermés.
- `scope_signature` est conservé au contexte et répété/référencé par observation pour une comparaison locale après redémarrage.

### 8.5 Rétention / volume

Port scopes sont des plages compactes (§5.3). Les contextes sont par invocation, pas dupliqués par port. Politique de rétention n'est pas fixée ici ; aucun historique n'est supprimé sans décision propriétaire.

## 9. Chemins utilisateur, root et DEC-05

### 9.1 Résolveur unique proposé

Un lot TOOL-01 doit réellement unifier les consommateurs **non credentials** :

- `core/database.py:_real_user_home()` et appelants sessions/Sentinel;
- `core/dependencies.py:netlab_home_path/check_netlab_dir`;
- `sentinel/whitelist.py` (remplacer `WHITELIST_PATH` calculé à l'import par une fonction résolue à l'appel) ;
- `cli.py` rapports ; `cleanup/artifact_detector.py`, `cleanup/restore.py` ;
- `sentinel/lifecycle.py` control/lock ; inspection des DB et sidecars `-wal/-shm`.

`core/user_paths.py` credentials garde sa politique dédiée DEC-05 ; ne pas fusionner les contrats implicitement.

`SUDO_USER`/`SUDO_UID` ne sont considérés que lorsque `euid==0`, validés en cohérence et non root (`SUDO_USER=root`/`SUDO_UID=0` = root direct). Une variable résiduelle sous utilisateur normal ne redirige pas le home. Les erreurs ne doivent ni écrire dans `/root/.netlab`, ni inventer un autre home silencieusement.

### 9.2 Permissions/ownership avant opération

Avant une écriture SQLite/lock/control/rapport : inspection du propriétaire, type, mode, symlink et sidecars pertinents ; ne pas tenter de `chmod/chown` automatique, ne pas ouvrir en écriture pour « réparer ». Un fichier root-owned/contrôle inaccessible bloque l'opération avec diagnostic de récupération manuel et chemins concernés ; aucune altération ou migration automatique. `0600` s'applique à la réservation `sentinel-run-*.db`, pas à toutes les DB ordinaires ; modes réels dépendent de SQLite, umask, WAL et plateforme.

### 9.3 Politique root : choix non décidé

| Option | Conséquence | Recommandation |
|---|---|---|
| Refus par défaut des opérations persistantes non-creds sous root (sans contexte sudo valide) | Empêche nouveaux root-owned; simple; certains workflows root stoppent. | **Recommandée techniquement**, mais décision Owner nécessaire. |
| Avertissement seul | Préserve fonctionnement; peut créer DB/sidecars 0600/0700 root et bloquer l'utilisateur ensuite. | Risque élevé, non recommandée. |
| Autorisation explicite pour opérations non-creds | Contrôle conscient, exige option/UX et comportement chemins/ownership défini ; ne résout pas automatiquement l'accès utilisateur. | Option future à arbitrer. |

DEC-05 s'applique sans exception : aucune de ces options ne permet `creds check/list/show` sous euid 0, même si un flag global d'autorisation existe. Aucun `--allow-root` n'est une décision approuvée.

## 10. `doctor` : portabilité, précision, absence d'effets de bord

### 10.1 Environnement de sous-processus multi-plateforme

Une seule fonction de construction d'environnement est utilisée par Nmap, `nmap --version/--help`, enum4linux-ng et outils passifs invoqués. Elle ne remplace pas le PATH par une constante POSIX :

- résoudre d'abord le chemin absolu du binaire (`shutil.which`/config) ; inclure son répertoire puis les chemins système validés ; préserver les chemins personnalisés de tests et d'installation ;
- Linux : filtrer `LD_LIBRARY_PATH`, `LD_PRELOAD`, `PYTHONPATH`, `PYTHONHOME`, `SUDO_*`; fournir `HOME` uniquement par le résolveur utilisateur validé ; conserver les vars temporaires nécessaires ; locale `C.UTF-8` seulement si installée, sinon `C` ; ne pas créer `HOME` ;
- Windows : préserver au minimum `SystemRoot`, `WINDIR`, `SystemDrive`, `COMSPEC`, `PATHEXT`, `TEMP`, `TMP`, `USERPROFILE`, et un PATH contenant Nmap, System32, Npcap et DLL requises ; sans `LD_*` ; aucune fonction POSIX supposée.
- Nmap lancé avec D1 `NMAP_PRIVILEGED=1` seulement si la configuration choisie le permet et les limites `NoNewPrivs/CapBnd` n'indiquent pas un blocage ; l'environnement ne confère jamais de capacités.
- D2 est hors V1 ; son wrapper futur devra nettoyer son propre environnement, indépendamment de sudo `env_reset`.

`doctor` ne peut pas garantir une locale ou des capabilities d'enfant sans l'exécuter ; il rapporte les preuves et marque l'inconnu.

### 10.2 Vérification version/options

- Version : subprocess rc **doit être 0** ; lire version depuis **stdout seulement** ; stderr conservé comme diagnostic sans parser de numéro dedans. rc non-zéro = présent mais exécution/édition de lien cassée (`INDISPONIBLE` pour Nmap), version inconnue ne provenant pas d'un échec ; version inconnue après rc0 = warning selon O-02.
- Tests actuels mockent parfois un `CompletedProcess` sans fixer `returncode`; leur contrat devra être mis à jour ou le helper doit normaliser les mocks, mais aucune erreur stderr ne sera considérée version.
- Parseur d'options : tokeniser `--help` et les groupes slashés (`-sS/sT/sA/sW/sM`, `-oN/-oX/...`) ; `-sT` est disponible si élément du groupe exact, pas par recherche naïve de sous-chaîne. Vérifier seulement options effectivement utilisées : Nmap flags cités, enum4linux-ng `-A/-oJ`.

### 10.3 Privileges snapshot

Linux `/proc/self/status` : lire `Uid` (real/effective/saved/fs), `CapEff`, `CapPrm`, `CapBnd`, `CapInh`, `CapAmb`, `NoNewPrivs`; `ping_group_range` est diagnostique pour sockets ICMP datagram, non preuve de l'ARP Nmap ni Scapy. Vérifier file caps séparément mais ne pas les présenter comme effectives : `NoNewPrivs=1`, `CapBnd`, `nosuid`, environnement peuvent les neutraliser.

Windows : séparer admin token et disponibilité/accès Npcap ; sans preuve fiable, `UNDETERMINED`. Console admin seule ne prouve pas pilote Npcap fonctionnel ni accès si « restrict to administrators ».

Scapy : importer `scapy.all` sans trafic ; Python raw capability évaluée indépendamment de Nmap ; absence d'import, permission et interface/driver sont des états distincts, pas `scapy_effective=True` avant probe (qui est réseau et interdit à doctor).

### 10.4 Fonctions/modules dans doctor

| Fonction | Pré-requis vérifiables sans réseau | Statut prudent |
|---|---|---|
| Nmap/TCP connect + `-sV` | binaire/rc/version/options | `DISPONIBLE` si binaire fonctionnel ; qualité de détection dépend de la cible |
| Nmap/SYN, UDP, OS | options + euid/caps snapshot/NoNewPrivs/CapBnd; pas une preuve d'enfant | disponible/limité/indéterminé selon preuves |
| Découverte `-sn` | Nmap fonctionnel, privilèges/mode; ICMP ping_group range à titre indicatif | connect discovery limitée sans raw ; méthode réelle par run inconnue sans résultat |
| Sentinel ARP Scapy | import Scapy, cap Python/Npcap/admin/interface (sans probe) | `INDISPONIBLE`/`LIMITÉ`/`INDÉTERMINÉ` ; jamais promettre `mac_change`/reprise |
| `smb_enum` | enum4linux-ng venv, version, `-A`, `-oJ` | statut SMB distinct; impact code global à arbitrer |
| `default_creds` | dépendances Python présentes (ftplib/socket/paramiko/smbprotocol selon protocole) | capacités par protocole ; pas de raw requis de manière générale |
| `dns_enum` | dnspython/importabilité | disponible sans raw |
| `passive_recon` | arp/ip/avahi-browse; support plateforme | mDNS/ARP séparés, état vide ≠ tool absent |

Conserver outils optionnels existants (`arp`, `ip`, `avahi-browse`) et expliquer leurs limites. Nmap reste moteur de scan.

### 10.5 Check persistance sans effet de bord

`check_netlab_dir()` ne doit ni `mkdir` ni écrire en mode par défaut read-only. `os.access()` est uniquement indicatif, jamais preuve d'écriture. L'absence de `.netlab` vaut « pas encore créé », pas échec. `stat`/inspection des chemins existants, DB, control, lock et sidecars WAL/SHM peut détecter incohérences ; ne pas ouvrir SQLite ni créer sidecar dans doctor. Option explicite `--write-probe` reste un arbitrage, et sa sonde doit être limitée au répertoire utilisateur résolu.

### 10.6 Résumé CLI proposé

```text
NetLab doctor (diagnostic local; aucun scan ni écriture)
Nmap: présent / exécutable / version 7.94SVN
Options: -sT groupe reconnu; -sS, -sU, -sV, -O, -sn, -oX, -p...
TCP Connect DISPONIBLE | TCP SYN LIMITÉ | UDP INDISPONIBLE | OS INDÉTERMINÉ
Discovery: connect seulement; résultat différent d'une découverte raw/ARP
Scapy/ARP: module présent; raw Python non prouvé; aucune sonde envoyée
SMB enum4linux-ng: disponible/indisponible, -A/-oJ séparés
Default credentials / DNS / passive recon: status par module
Persistance: chemins résolus, ownership/modes observables, sidecars et racine root-owned éventuelle
Résumé: environnement prêt pour les fonctions disponibles; scans de couvertures différentes non équivalents.
```

## 11. SQLite, `compare/enrich` et opérations réelles

### 11.1 Tables contractuelles

Option recommandée [P] pour respecter les tests : **ne pas ajouter de colonne à `scan_outcomes` et garder `get_scan_outcomes()` à 4 clés**. Ajouter une table de contexte séparée à la DB de session, par exemple :

```sql
CREATE TABLE IF NOT EXISTS scan_contexts (
  context_id TEXT PRIMARY KEY,
  session_id TEXT NOT NULL,
  target_ip TEXT,
  module TEXT NOT NULL,
  started_at TEXT NOT NULL,
  context_json TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_scan_contexts_lookup
  ON scan_contexts(session_id, target_ip, module, started_at);
```

Écriture append-only `INSERT OR IGNORE` par `context_id`; un retry crée un nouveau contexte et ne remplace pas l'issue historique. Une API interne séparée lit ces contextes ; le contrat T20 reste inchangé. L'option colonne JSON nécessiterait l'autorisation explicite de changer les assertions `test_scan_outcomes.py` et n'est pas proposée par défaut.

### 11.2 Sentinel observations additivement

Ne pas prétendre que `baseline` admet un conflit naturel. Sa clé actuelle est `id`; ne pas ajouter UNIQUE ni dédupliquer les anciennes rows automatiquement. Proposition de tables additionnelles :

```sql
CREATE TABLE IF NOT EXISTS sentinel_scan_contexts (
  context_id TEXT PRIMARY KEY,
  network_id TEXT NOT NULL,
  cycle_id TEXT,
  run_session_id TEXT,
  target_network TEXT NOT NULL,
  gateway_ip TEXT NOT NULL,
  gateway_mac TEXT NOT NULL,
  module TEXT NOT NULL,
  started_at TEXT NOT NULL,
  context_json TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS sentinel_observations (
  observation_id TEXT PRIMARY KEY,
  context_id TEXT NOT NULL REFERENCES sentinel_scan_contexts(context_id),
  asset_id TEXT NOT NULL,
  protocol TEXT NOT NULL,
  port INTEGER,
  state TEXT NOT NULL,
  scope_signature TEXT NOT NULL,
  observed_at TEXT NOT NULL,
  UNIQUE(context_id, asset_id, protocol, port)
);
```

`port NULL` est une observation hôte (zéro port ouvert compris), pas une observation absente. Tables append-only; clés UNIQUE propres à ces nouvelles tables seulement; `CREATE TABLE/INDEX IF NOT EXISTS`, aucun backfill/delete/dédoublonnage.

### 11.3 Conservation aux chemins d'écriture

Toutes les fonctions doivent travailler en une transaction Sentinel où contexte, observations, projection et événements atomiques pertinents sont écrits :

- `learn_baseline()` → `sentinel_replace_baseline()` : avant `replace=True`, calculer la projection par dominance ; les hôtes non observés lors d'une découverte inférieure et les ports à meilleure provenance sont gardés. La confirmation `--relearn` ne transforme pas absence de découverte en suppression.
- `sentinel_upsert_baseline_entries()` : fusionner les hôtes listés, conserver autres rows ; contexte append-only.
- `store_recovered_host_baseline()` : préserver la transaction atomique baseline + `host_ports_initialized`; append context + observation dans le même BEGIN/COMMIT.
- `sentinel_save_baseline_entry()` : ne pas l'utiliser comme upsert de provenance ; si la fonction reste, INSERT/UPDATE uniquement sur `id` existant, jamais `INSERT OR REPLACE` qui remet `services` à `{}`.
- `save_scan_outcome()` : table/API actuelle inchangée. Le contexte d'une invocation se stocke séparément dans `scan_contexts`.

Chaque opération est d'abord « charger l'état antérieur → `compare` par observation → `enrich`/projection → écrire » ; `DELETE+INSERT` de la projection est acceptable uniquement dans la transaction après fusion et préservation de provenance append-only. `--relearn` ne purge pas les observations/historiques.

### 11.4 UPSERT et NULL

Pour les tables actuelles sans clé naturelle, **pas d'UPSERT sur identité + asset**. Nouvelles observations append-only utilisent `context_id`/`observation_id` PK et `INSERT OR IGNORE`; absence de contexte n'efface rien car l'appel ne touche pas aux lignes antérieures.

Si un arbitrage futur choisit `context_json` sur `scan_outcomes`, le SQL doit préserver le contexte :

```sql
ON CONFLICT(target_ip, module) DO UPDATE SET
 outcome=excluded.outcome,
 open_ports=excluded.open_ports,
 context_json=COALESCE(excluded.context_json, scan_outcomes.context_json);
```

Cette alternative rompt toutefois le test contractuel/schema public et exige autorisation + mise à jour coordonnée des tests et de l'API. Elle n'est donc pas utilisée dans le plan V1 par défaut.

### 11.5 Compatibilité des bases/tests

Migrations additives, idempotentes, avec `PRAGMA table_info` uniquement si une évolution de table existante est finalement approuvée. Pour les nouvelles tables, `CREATE TABLE IF NOT EXISTS`. Tests `test_scan_outcomes.py` restent inchangés. Pas de migration de rows historiques. `NULL`/contexte absent = UNKNOWN, pas NOT_COMPARABLE arbitraire ni preuve d'absence.

## 12. Lots d'implémentation minimaux

| Lot | Contenu et fichiers réels | Risque | Tests ciblés / critères | Dépendance |
|---|---|---|---|---|
| **L0 — chemins/persistance/root** | `core/user_paths.py`, `core/database.py`, `core/dependencies.py`, `sentinel/whitelist.py` (constante import-time → fonction), `cli.py` reports, `cleanup/artifact_detector.py`, `cleanup/restore.py`, `sentinel/lifecycle.py`. Centraliser chemins non-creds ; `SUDO_USER/UID` vérifiés seulement sous euid 0 et cohérents ; stat DB/sidecars/ownership ; aucun auto-chown. `creds` demeure protégé DEC-05 strictement. | Root-owned DB/0600 reservation, WAL/SHM, anciennes données inaccessibles ; deux résolveurs DEC-05. | tests chemins sous utilisateur, `sudo` metadata simulées, `SUDO_USER=root`, root direct, DB 0600 reservation, contrôle 0700, WAL/SHM; pas de changement automatique. Critère : aucun chemin différent silencieux. | Décision root (A1), approche résolveur (choix implémentation après décision). |
| **L1 — plateforme et exécution locale** | Nouveau module plateforme ou helper étroit ; `core/process_control.py`, `core/dependencies.py`; Nmap env et résultat brut structuré interne. Include Uid/euid, CapEff/Prm/Bnd/Inh/Amb, NoNewPrivs, ping_group_range quand présent; Npcap/admin sous Windows. | Compatibilité signatures subprocess, locale, fake Nmap, Windows env. | mocks Win/Linux ; env path personnalisé/fake; stderr linker + rc !=0; timeout/cancel/raw result ; aucun scan. Aucun appel POSIX non gardé. | Aucun; backend D1 reste diagnostic optionnel/OWNER. |
| **L2 — Doctor** | `core/dependencies.py`, `cli.py`; `check_netlab_dir` strict read-only par défaut (pas mkdir/probe); versions rc=0 + stdout seulement; parser groupes slashés `--help`; Nmap, enum4linux-ng `-A/-oJ`, Scapy, default_creds, DNS, passive tools statut par fonction. | Contrats existants tests de création `.netlab`, doctor ready; enum4linux absent. | `test_dependencies.py`, `test_cli_doctor.py` mis à jour après arbitrages ; vérifier aucun fichier écrit ; option `--write-probe` seulement si approuvée ; Windows. | Arbitrages doctor / enum. |
| **L3 — types contexte et relations** | `core/scan_context.py`, `core/scan_comparability.py`, scanners/TCP/UDP/discovery/OS/VERIFY ; contextes typés AuditSession vs SentinelCycle ; `RawNmapResult`; relation observation `compatibility + scope + direction + dominance`. | Régression VERIFY et A1 ; cas Nmap ambigus. | tests des 5 cas VERIFY §4.4, SYN↔CONNECT, scope inclusion, inconnu/incomplet, 0 hosts, OS no match vs rc failure; fakes only. | SCAN-01 gate UDP pour UDP COMPLETE ; règles VERIFY OWNER pour upgrade. |
| **L4 — persistance append-only** | `core/database.py`: nouvelles tables `scan_contexts`, `sentinel_scan_contexts`, `sentinel_observations`; `sentinel/baseline.py` et `sentinel/monitor.py` tous vrais paths. Laisser `scan_outcomes` API et schéma. | Transactions multi-op, reprise, stores SELECT/DELETE/INSERT; pas de clé naturelle baseline. | base ancienne; CREATE IF NOT EXISTS; contexte hôte `ports=[]`; observation par état; retries context idempotent; aucune perte à `replace_baseline`, upsert, recovered; T20 contractuel intact. | L3 + choix table persistence OWNER (proposition tables append-only). |
| **L5 — fusion baseline et relearn** | `sentinel/baseline.py:learn_baseline`, `sentinel_replace_baseline`, `sentinel_upsert_baseline_entries`, `store_recovered_host_baseline`; `sentinel_manager.py` transitions/rebuild. | Suppression d'hôtes/ports, event D5-B/A1 et redémarrage | tests pour FULL→réduit, réduit→FULL, absence découverte, zero open, provenance reconstruite, port fermé comparabilité; ancien cache supérieur conservé sous replace. | L3/L4; décision `--relearn`; aucune dépendance à NETID-01 implémentée. |
| **L6 — projection privée rapports** | `reports/generator.py`, template, CLI; n'exporte que couverture technique/protocole/scope/completeness, jamais UID, Cap sets, evidence locale, chemins, env. JSON T20 clés inchangées. | fuites locales, contrat T20 | rapport HTML/JSON scan context canary; aucune clé ajoutée au JSON sans approbation; HTML escaping. | L3/L4, design public OWNER. |
| **L7 — documentation D1 seulement** | docs de configuration utilisateur et doctor détectant file caps ; **pas setcap auto, pas D2**. | capacités partagées/NoNewPrivs/nosuid | mocks de CapBnd/NoNewPrivs; vraie validation D1 reste [LAB] avant support annoncé. | D1 OWNER; L1/L2. |

D2 est hors lots TOOL-01 V1. Un futur ticket distinct est requis pour tout mécanisme privilégié qui nécessite un superviseur root et des garanties d'arrêt.

## 13. Matrice de tests / critères d'acceptation

| ID | Cas contractuel | Attendu |
|---|---|---|
| T01 | Audit scan context | `session_id` requis; `network_id=None`; pas d'identité Sentinel calculée. |
| T02 | Sentinel cycle context | `network_id` requis après résolution; `session_id` absent autorisé; cycle identifié; mêmes DB Sentinel. |
| T03 | Scopes | Normaliser/dédupliquer/merge intervalles; `1-1024,22,1023-1025` → `1-1025`; inclusion calculée sur intervalles sans allocation pleine. |
| T04 | VERIFY FULL→single port, port couvert dans les deux | Relation scope current subset ; comparaison du seul port ; les autres états inchangés. |
| T05 | VERIFY SYN→CONNECT | relation downgrade ; garder SYN, pas de fermeture concluante. |
| T06 | VERIFY CONNECT→SYN | relation upgrade ; observation ciblée peut enrichir ; statut VERIFIED selon règle produit VERIFY approuvée et `closed` explicite. |
| T07 | Protocole différent | `PROTOCOL_MISMATCH`, aucune fusion ou fermeture. |
| T08 | contexte inconnu/incomplet | conserver ancienne observation ; UNKNOWN/INSUFFICIENT. |
| T09 | UDP sans gate | jamais COMPLETE ; SCAN-01 détermine gate, hostname et extraports conformément DTD. |
| T10 | `-sn` zéro hôte complet | discovery COMPLETE/0 hosts ; distinction d'absence XML/failure. |
| T11 | OS rc nonzero/timeout vs rc0 sans match | raisons séparées, aucune OS inventée. |
| T12 | SQLite `scan_outcomes` | `tests/test_scan_outcomes.py` inchangé et quatre colonnes/dict keys conservées. |
| T13 | Nouvelle table contexte session | ancienne DB; migration additive/idempotente; append retry; scan outcome public inchangé. |
| T14 | Baseline zero open | host context et scope persistent bien que port observations vides. |
| T15 | baseline replace/upsert/recovery | provenance/historique conservés, fusion avant DELETE+INSERT, transactions atomiques. |
| T16 | force relearn couverture plus faible | anciens hôtes/ports fiables non vus restent préservés ; test précisément sur `active_ips` réduit. |
| T17 | options/env doctor | Nmap rc!=0 + stderr GLIBCXX = cassé, aucune version extraite de stderr; `-sT` reconnu dans `-sS/sT/...`; chemin fake/custom conservé. |
| T18 | doctor sans écritures | `.netlab` absent demeure absent ; pas de sonde; ACL/write state `INDICATIVE`. |
| T19 | Linux capability | NoNewPrivs, CapBnd, CapAmb, CapInh pris en compte; file cap seule ne signifie pas effective. |
| T20 | Windows | aucun appel `pwd`, geteuid, `/proc`, `getxattr`, effective_ids non supporté ; préserve SystemRoot/PATH/TEMP ; Npcap/Admin conjoint et limites. |
| T21 | Scapy moteur distinct | import absent/PermissionError/interface error séparés ; aucun probe réseau doctor ; D1 Nmap ne fait pas apparaître Scapy disponible. |
| T22 | chemins sous root et DEC-05 | creds refusées sans exception ; aucune écriture silent root/home split; root-owned DB/control détecté avant écriture. |
| T23 | rapports | projection minimale ; aucun UID/cap digest/paths/env/evidence de diagnostic ; contrat JSON T20 unchanged. |

## 14. Confidentialité et corrections factuelles

- Le fichier de réservation `sentinel-run-*.db` est créé `0600`; ne pas généraliser ce mode à toutes les bases SQLite. Baselines/session DB ordinaires et leurs WAL/SHM héritent du mécanisme SQLite, umask et plateforme ; contrôler le chemin et ownership réel.
- `_get_arp_mac`: `ip -4 neigh` est appelé uniquement lorsque `arp -n` est absent ou inutilisable (None). `arp -n` rc 0 mais aucune MAC retourne liste vide et aucun fallback `ip neigh`.
- Les rapports externes ne contiennent pas `effective_uid`, `CapEff`, `CapAmb`, `CapBnd`, `caps_digest`, `PrivilegeProfile.evidence`, chemins locaux, env vars ou identité de l'utilisateur. Affichage local `doctor` peut montrer les informations système nécessaires ; rapport HTML/JSON reçoit une projection allowlist (mode fonctionnel, technique, protocole, scope compact, complétude, raison non sensible).
- Le contrat JSON T20 (clés existantes) reste inchangé ; aucun champ de diagnostic local exporté sans décision propriétaire explicite.

## 15. Liste fermée des arbitrages et éléments bloquants

### A. Décisions bloquantes avant l'implémentation correspondante

1. **Persistance contextes** : tables append-only séparées (recommandées pour conserver le contrat `scan_outcomes`) ou option colonne avec autorisation explicite de modifier tests/API T20.
2. **Politique des opérations persistantes sous root** : refus par défaut, avertissement, ou autorisation explicite. DEC-05 credentials restent refusés dans tous les cas.
3. **Portée Nmap privilèges V1** : détection seule (recommandée), ou D1 file capabilities supportées après essais. D2 exclu V1.
4. **Politique `doctor` sans mkdir/probe** : lecture strictement seule (recommandée) et éventuel `--write-probe` explicite.
5. **`enum4linux-ng` absent** : bloque uniquement SMB ou garde le blocage global historique ; tests existants devront être ajustés après décision.
6. **Règle de VERIFY pour upgrade CONNECT→SYN** : quand un contrôle ciblé plus fort peut terminer le Finding en VERIFIED.
7. **Portabilité Sentinel Monitor Windows** : quelles fonctions sont supportées et lesquelles restent indisponibles (les `ip route`/`arp -n` actuels sont Linux-specific).

### B. Décisions différables sans compromettre les garanties

8. Exclusion/inclusion de la version Nmap dans la comparabilité (recommandation : hors clé, avertissement seul).
9. Syntaxe et libellés CLI finaux de `doctor`; conserver en attendant les codes synthèse existants.
10. Politique de rétention des nouvelles tables d'observations (aucun purge automatique tant que non décidée).

### C. Choix d'implémentation dans un ticket autorisé

11. Noms de tables/index et sérialisation JSON exacte, si les invariants du contrat §5 et tests §13 sont respectés.
12. Helper de parse des groupes `--help` et normalisation d'intervalles, si multiplateforme et testés.
13. Équivalent Windows de détection admin/Npcap après décision de fonctionnalité Windows.

### D. Sécurité/DEC-05 immuables

- `creds check/list/show` refusés sous `euid==0`, sans exception, y compris un éventuel flag autorisant certaines autres commandes.
- Ne jamais accepter `SUDO_USER`/`SUDO_UID` comme autorité sous uid non-root ; `SUDO_USER=root` ou UID 0 = root direct.
- Aucune réparation automatique ownership/chmod/chown, migration, fusion ou déplacement de DB.

## 16. Coordination des tickets

- **TOOL-01** : provenance/comparabilité et diagnostic fonctionnel/privilèges/chemins nécessaires.
- **SCAN-01** : gate UDP, retours structurés timeout/interruption/XML et fiabilité scanner ; TOOL-01 ne prétend pas que les gates sont déjà livrés.
- **SENTINEL-NETID-01** : résoudre l'identité avant création/lock/DB ; règles de §1 O-13 ; aucune sélection arbitraire. Aucun privilège dans le hash.
- Séquence propriétaire TOOL-01 puis NETID-01 conservée ; aucun ticket nouveau, réordonné ou élargi.

## 17. Références de validation documentaire

- Contre-audit : `agent-exchange/tool-01/TOOL-01-ANTIGRAVITY-REVIEW-V2.md` §§3–10.
- DEC-05 : `docs/MASTER-REFERENCE.md` §5.
- NETID-01 : `docs/IMPLEMENTATION-TRACKING.md:617-666` et `docs/MASTER-REFERENCE.md:194`.
- Test contractuel scan outcomes : `tests/test_scan_outcomes.py:60-135`.
- Baseline SQLite : `core/database.py:1325-1418,1528-1660`; `sentinel/baseline.py:488-716`.
- VERIFY : `cli.py:1546-1760`.
- Processus : `core/process_control.py:42-98`.
- Doctor/dependencies : `core/dependencies.py:90-279,345-373`; `cli.py:236-289`.
- Environnement et outils : `detect/smb_enum.py:203-240`, `sentinel/arp_probe.py:67-110`, `sentinel/baseline.py:308-375`.
