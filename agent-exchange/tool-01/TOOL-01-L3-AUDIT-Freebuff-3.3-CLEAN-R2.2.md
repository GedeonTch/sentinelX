# SentinelX — TOOL-01 L3 — R2.2 : proposition pour décision du propriétaire

## A. Statut et références vérifiées

Proposition, sans autorisation de démarrage. Les assertions PASS ci-dessous sont des conditions futures. L'historique de CLEAN et de ses audits reste dans les sources originales ; il n'est pas un deuxième contrat. Les numéros C1–C25 suivent **le plan 3.2**, pas les regroupements de R2.1 ; la matrice B et le tableau de réception C.12 se lisent ensemble. Les numéros de chapitres C sont conservés pour la traçabilité, sans exiger une suite continue.

|Fichier (sous agent-exchange/tool-01 sauf tracker)|SHA-256 du workspace|
|---|---|
|TOOL-01-L3-IMPLEMENTATION-PLAN.md (3.2)|`55d1810968de7d4061edea9515ad3d348397ceb834078ee08b1690a25b48a4a4`|
|TOOL-01-L3-AUDIT-Freebuff-3.3-CLEAN-R2.1.md|`8efd4e349d1452d9f81789f792ddb19e3f67683f97fe19f9cd53b494a592fa94`|
|TOOL-01-ARCHITECTURE-PROPOSAL-V2.1.md|`27105adbdfb782935a8d59cce91882f1b426620cbe5cb29ece1dfb02d29bda5a`|
|TOOL-01-V2.1-REVIEW-RESPONSE-MATRIX.md|`18a4ac4e3833930160f57b550a084f6aa250110b8c75426f0d7bc9f0050bb7d6`|
|TOOL-01-ANTIGRAVITY-REVIEW-V2.md|`ac2ae6da62c2da891db464f7f1b1d6278e5f3525acc4270350bf7708884db2e7`|
|docs/IMPLEMENTATION-TRACKING.md (local)|`cbfeb81f03f9c4ab6d20eb377e70042f7d644b0771a8ecccafbe7345c8ac05aa`|

Le contre-audit vise V2, pas R2.2 ; la matrice est une réponse de conception. À la rédaction : a4-arena, HEAD `095f02358239bf627ddedb95a2b5a71460f88305` (L1), L0 commité, L2 documenté et modifications locales à protéger. Sept commits devant la référence distante locale, aucun diff staged, stash `2f5d61c24679819fc6068234e11c8fc07d161784`. Six chemins suivis modifiés : cli.py, core/dependencies.py, docs/IMPLEMENTATION-TRACKING.md, docs/MASTER-REFERENCE.md, tests/test_cli_doctor.py, tests/test_dependencies.py ; agent-exchange/ non suivi. Le tracker ne vaut pas feu vert L3. Mesures à refaire pour le futur mandat.

## B. Matrice de réconciliation avec le plan 3.2

Les sections et ID de la première colonne sont **externes**, du plan 3.2. « Oui » signifie adopter expressément le remplacement ou la restriction ; en cas de refus, arrêter et réviser, sans branche cachée. « Non » signifie pas d'arbitrage nouveau, pas une permission d'exécuter. Chaque critère de son §9 retrouve son numéro dans §C.12 ; les lignes suivantes couvrent également les prescriptions hors de ce tableau.

|Exigence du plan 3.2|Traitement R2.2|Justification|Décision propriétaire requise|
|---|---|---|---|
|§0–3, B1–B12, D-01–D-12, préflight|Conservés ; préflight renouvelé|Un ancien état ne peut autoriser un lot|Non|
|§4, §6.4, §11–12, C7/C18/C24 : garde CLI D-07 et insertions L2|**Supprimés du périmètre L3 proposé** : ni intégration CLI ni exception d'écriture additive ; D-07 testé par injection|Aucun reçu producteur réel dans le CLI ; cli.py déjà modifié|**Oui**, séparation entre obligation D-07 et site de démonstration|
|§4.4, §8.1, C6/C24 : modifier tests/test_verify.py|Restreint à son exécution inchangée ; nouveaux tests dans test_scan_comparability.py|Régression existante distincte de la preuve injectée|Oui|
|§4.4, §6.3, §8, C1/C10/C16/C25 : cinq créations, adaptateurs et tests, handoff|Conservés ; listes exactes §C.2.4 (six créations dont handoff, six éditions)|Un seul flux brut par invocation, aucun nouvel adaptateur public|Non|
|§4.3, §5, §7, C16/C17/C20/C21 : exclusions, A1, Windows, dépendances L4–L6|Conservés : signatures, effets publics, schéma et pipeline inchangés ; Windows V1 par fonctionnalité|Les mocks ne prouvent pas la validation native|Non|
|§6.1, C1/C2/C15 : origine, options, privilèges, scopes|Corrigés : état sur observation, copie de contexte vérifiée ; aucun privilege_hint dans le type L3 proposé|Éviter les champs divergents et métadonnées sans rôle dans la relation|Oui, retrait du champ diagnostique|
|§6.2.1–4, C3–C6 : comparaison, couvertures, direction, 18 lignes|Remplacés : paire liée, couvertures **effectives** séparées, 18 étapes et 23 oracles ; direction dérivée ; scopes **demandés** contrôlés à part en VERIFY|Un port demandé n'est pas une preuve d'exécution|Oui|
|§6.2.5, C8/C22 : valeur antérieure et consolidation|Remplacés par reçu de chaîne et E01–E26 ; conservation du courant brut|Une valeur isolée peut provenir d'un autre Finding|Oui|
|§2.1, §6.2.6–8, C6/C7/C9/C24 : cinq cas V2.1, session, contexte inconnu, état courant|Conservés fonctionnellement, mécanisme remplacé par demande et liaisons attestées, verdict pur et constant NONE ; portée initiale via inclusion entière|V2.1 sections 4.4 et 7.4 ; la preuve du port et la permission de clôture diffèrent|Oui pour le contrat de preuve, pas pour rouvrir D-07|
|§6.3, C10–C12/C14/C23 : raw, interruption, XML, global/local|Conservés et précisés : invocation, cible, attribution et élément explicite sont quatre faits distincts ; défaut local ne supprime pas les observations d'autres cibles|Un run terminé peut être globalement incomplet|Oui pour les règles de certification|
|§6.1/6.3 : extrareasons/@ports exact, possibilité d'attribution|**Suppression proposée** de cette voie individuelle même pour une liste complète/disjointe/vérifiable ; conservation du comptage ; projection non observée pour un port interrogé, jamais émission explicite tirée de l'agrégat|Conserver la frontière entre comptabilité et élément individuel|**Oui** ; si voie demandée, spécifier un autre contrat avant code|
|§6.3/8.1, C11/C14/C23 : DTD réelle et repli|Corrigés : structure locale toujours obligatoire, DTD officielle hors ligne quand disponible, preuve DTD manquante déclarée séparément|Une fixture négative sémantique peut être DTD-valide ; un XML tronqué ne peut l'être|Oui pour l'acceptation en environnement sans DTD|
|§6.5, C13 : UDP sans gate, deux sorties et message|Conservé : pas de COMPLETE, même texte aux deux sites ; erreurs distinctes d'un succès vide|SCAN-01 est hors lot|Non|
|§6.6/8.4, B6–B9, C18/C19/C21/C25 : préservation L2, staging, renommages, manifeste|Preuve remplacée par gitguard inchangé de R2.1 + inspection des diffs et livrables ; **suppression** du protocole d'insertions pures|Deux captures bornées, pas de preuve d'opérations intermédiaires|Oui|
|§8.1–3, C4/C6/C12–C16 : fixtures, cinq cas, régressions|Conservés avec oracles détaillés, dont variants OS/discovery, inclusion, Windows mocké ; commande ciblée seule|Aucune suite globale intermédiaire|Non hors changements ci-dessus|
|§9–12 : réception, estimation, ordre, arrêt et rapport|C1–C25 réécrits individuellement ; C26–C28 sortis de l'acceptation technique ; estimation CLI caduque, étape « garde » remplacée par « évaluateur pur ». Ordre : préflight, types, relation/consolidation, adaptateurs, VERIFY, réception|Un arbitrage produit n'est pas un PASS de test|Oui ; aucun autre retrait implicite|

## C.1 Lot L3 et décisions acquises

Le lot suivant L2 dans V2.1 §12 est **L3 — types contexte et relations** :

> « `core/scan_context.py`, `core/scan_comparability.py`, scanners/TCP/UDP/discovery/OS/VERIFY ; contextes typés AuditSession vs SentinelCycle ; `RawNmapResult` ; relation observation `compatibility + scope + direction + dominance` | … | tests des 5 cas VERIFY [V2.1 §4.4], SYN↔CONNECT, scope inclusion, inconnu/incomplet, 0 hosts, OS no match vs rc failure ; **fakes only** | SCAN-01 gate UDP pour UDP COMPLETE ; règles VERIFY OWNER pour upgrade. »

Le mot **« fakes only »** est décisif : les cas VERIFY de L3 se démontrent sur des observations injectées, **pas** par une modification du comportement du CLI réel.

| ID | Décision (rappel, non rouverte) | Implication L3 |
|---|---|---|
| D-01 | Contextes/observations en tables séparées append-only | L3 ne persiste rien ; persistance = L4 |
| D-02 | `scan_outcomes` reste à quatre colonnes | aucun changement de table ni d'API |
| D-03 | Opérations persistantes refusées sous root ; doctor en lecture seule | aucun impact |
| D-04 | DEC-05 : aucune commande `creds` sous root | aucun impact |
| D-05 | Doctor sans `mkdir`/sonde/écriture | aucun impact |
| D-06 | `enum4linux-ng` absent = SMB indisponible seulement | aucun impact |
| **D-07** | **VERIFY CONNECT→SYN ne passe jamais *automatiquement* à `VERIFIED`** | portée strictement limitée à cette transition et à son caractère automatique |
| D-08 | Windows V1 par fonctionnalité, priorité Linux | types purs, aucun POSIX ; validation différée, périmètre maintenu |
| D-09 | D2 exclu ; D1 facultatif/externe/jamais auto ; Nmap et Scapy indépendants | aucune activation de privilège |
| D-10 | Version Nmap hors clé de comparabilité | `tool_version` diagnostique interne seulement |
| D-11 | `--relearn` confirmé, sans dégradation | hors L3 (L5) |
| D-12 | Aucune purge automatique | aucun effacement |

**Ce que D-07 ne couvre pas** — et qui n'est donc pas décidé : la clôture d'un Finding ouvert à technique identique prouvée, la clôture en l'absence de contexte antérieur, et toute règle générale interdisant `VERIFIED` avant L4. Ces points sont traités en §C.6 (comportement technique) et §D (proposition).

## C.2 Objectif, périmètre, fichiers

### C.2.1 Objectif

Introduire la couche contexte/comparabilité : enums et dataclasses immuables, contextes Audit/Sentinel, signature de scope compacte, relation d'observation multidimensionnelle, `compare()` pure, `enrich()` séparé, adaptateurs internes des scanners, **fonction de décision VERIFY pure à deux dimensions** (aucune écriture de statut). Aucune persistance, aucun scan réel, aucun changement de contrat public.

### C.2.2 Inclus

- `core/scan_context.py` : enums, dataclasses, scopes, certification XML par cible, adaptateurs `RawNmapResult` → contexte/observations.
- `core/scan_comparability.py` : `compare`, `enrich`, `assess_verify_closure` — purs, sans I/O.
- Adaptateurs internes dans `detect/tcp_scan.py`, `detect/udp_scan.py`, `recon/device_fingerprint.py`.
- Message UDP corrigé (§C.8).
- Tests unitaires et injectés ; régressions ciblées.

### C.2.3 Exclu

- Persistance, tables, migrations, SQLite (L4).
- `scan_outcomes`, `Finding`, `FindingStatus`, schéma, pipeline public.
- `core/database.py`, `core/platform_runtime.py`, `core/process_control.py`, `core/storage_paths.py`, `core/user_paths.py`.
- Gate UDP SCAN-01 ; tout `COMPLETE` UDP.
- Toute modification du comportement de statut VERIFY dans `cli.py` (voir §D, C26).
- Rapports (L6), baseline/relearn (L5), D1/D2, validation Windows réelle.
- Scan réseau, `sudo`, `setcap`, `NMAP_PRIVILEGED`.

### C.2.4 Fichiers

**Créer (5) :**

```text
core/scan_context.py
core/scan_comparability.py
core/scan_context_README.md
tests/test_scan_context.py
tests/test_scan_comparability.py
```

**Créer en outre (1), le rapport de livraison L3 :**

```text
agent-exchange/tool-01/TOOL-01-L3-HANDOFF-DELIVERY.md
```

Ce fichier est le **seul** nouveau chemin autorisé sous `agent-exchange/`, et seulement s'il est absent au préflight (§C.9).

**Modifier (6) :**

```text
detect/tcp_scan.py
detect/udp_scan.py
recon/device_fingerprint.py
tests/test_tcp_scan.py
tests/test_udp_scan.py
tests/test_device_fingerprint.py
```

`cli.py` et `tests/test_verify.py` restent protégés, même si une décision produit intervient : réviser d’abord le plan et la preuve structurelle. Tous les autres fichiers hors listes sont protégés. Fakes uniquement. Pas de code de liaison fictif dans le CLI.

## C.3 `core/scan_context.py` — types

### C.3.1 Enums (fermés)

```text
PortProtocol: TCP, UDP
Technique: TCP_CONNECT, TCP_SYN, UDP, OS, DISCOVERY, UNKNOWN
Completeness: COMPLETE, INCOMPLETE, FAILED, TIMEOUT, CANCELLED, UNKNOWN
ObservedPortState: OPEN, CLOSED, FILTERED, OPEN_OR_FILTERED, NOT_OBSERVED, UNAVAILABLE
HostState: UP, DOWN, UNKNOWN
OsOutcome: MATCHED, NO_MATCH, NOT_ATTEMPTED
Attribution: ATTRIBUTED, NOT_LISTED, AMBIGUOUS, NOT_REQUESTED
StateOrigin: EXPLICIT_PORT_ELEMENT, EXTRA_PORTS_AGGREGATE, ABSENT
TargetPresence: UP, DOWN, ABSENT, AMBIGUOUS, UNKNOWN
MatchValue: TRUE, FALSE, UNKNOWN
CoverageValue: TRUE, FALSE, UNKNOWN
ScopeRelation: EQUAL, CURRENT_SUBSET, PREVIOUS_SUBSET, OVERLAP, DISJOINT, UNKNOWN
TechniqueRelation: SAME, CURRENT_UPGRADE, CURRENT_DOWNGRADE, INCOMPATIBLE, UNKNOWN
CompletenessRelation: BOTH_COMPLETE, PREVIOUS_INCOMPLETE, CURRENT_INCOMPLETE,
                      BOTH_INCOMPLETE, UNKNOWN
Compatibility: COMPARABLE, NOT_COMPARABLE, INSUFFICIENT, UNKNOWN
Dominance: CURRENT_DOMINATES, PREVIOUS_DOMINATES, EQUAL, NEITHER, UNKNOWN
```

`ObservedPortState` est **distinct** de `detect.tcp_scan.PortState` (qui possède `UNCERTAIN`, contrat A1). Aucune réutilisation, aucune régression A1.

### C.3.2 Immuabilité

À chaque publication (contexte, certificat, registre, snapshot, reçu, résultat), construire des collections possédées : proxy sur **nouveau dictionnaire privé non retenu par le producteur**, tuple neuf des entrées, frozenset pour les ensembles. Valider récursivement types et feuilles ; rejeter tout objet mutable imbriqué, y compris caché dans un tuple ; ni vue vivante, ni objet Finding mutable dans le snapshot. Copier les conteneurs mais **pas** les requêtes, handles, contextes et observations immuables attestés : leur identité doit survivre. Un second snapshot ne modifie pas le premier. Tester explicitement mutation des entrées sources, des tables du producteur et tentative de modifier une valeur imbriquée. Limite : code Python interne de confiance, pas de défense contre un programme qui contourne volontairement les constructeurs.

- `@dataclass(frozen=True, slots=True)` sur tous les types ; aucun champ `list`/`dict`/`set` exposé ; `tuple`/`frozenset`/`MappingProxyType` uniquement.
- `options` : copie défensive, clés triées, puis `MappingProxyType` ; le mapping d'origine n'est jamais référencé. Contenu limité aux options sémantiques (`-Pn`, `-sV`, profil, timeout). **Jamais** d'environnement, secret, chemin ou capacité.
- `__post_init__` valide les types, refuse les valeurs mutables et applique les invariants de §C.3.4.
- Tests : `FrozenInstanceError` sur affectation ; mutation du mapping source sans effet ; `TypeError` sur mutation de `options`.

### C.3.3 Contextes, sujets et provenance

```text
ScanContextBase (frozen)
  context_id: str
  started_at: datetime
  finished_at: datetime | None
  module: str
  protocol: PortProtocol | None         # None pour un sous-run sans ports, y compris si technique effective inconnue
  requested_scope: str | None           # signature canonique, None si sans port
  effective_scope: str | None
  technique_requested: Technique
  technique_effective: Technique
  options: Mapping[str, str]
  completeness: Completeness
  degradation_reasons: tuple[str, ...]
  tool_version: str | None              # diagnostic interne, hors clé (D-10)

AuditSessionContext(ScanContextBase): session_id: str ; network_id = None
SentinelCycleContext(ScanContextBase): network_id: str ; cycle_id: str ;
                                       run_session_id: str | None = None

HostSubject (frozen): target: str
PortSubject (frozen): target: str ; protocol: PortProtocol ; port: int

ObservationOrigin (frozen)             # provenance seule, aucune décision
  context_id: str
  subject: HostSubject | PortSubject
  technique: Technique
  scope_signature: str | None
  timestamp: datetime

HostObservation (frozen)
  origin: ObservationOrigin            # subject contraint à HostSubject
  host_state: HostState
  target_coverage: TargetCoverage | None  # None si aucun certificat TCP applicable
  os_outcome: OsOutcome | None            # None si inconnu ou hors OS ; voir C.7.3
  attempt_completeness: Completeness   # complétude du sous-scan qui a produit l'hôte

PortObservation (frozen)
  origin: ObservationOrigin            # subject contraint à PortSubject
  state: ObservedPortState
  state_origin: StateOrigin
  run_completeness: Completeness
  attribution: Attribution
  @property subject_port -> origin.subject.port
  @property protocol -> origin.subject.protocol
```

**Règles de construction.** `HostObservation` refuse un `PortSubject` ; `PortObservation` refuse un `HostSubject` ; aucune coercition silencieuse. Aucun port sentinelle (`0`, `-1`, `None`) n'est inventé. `subject_port` et `protocol` sont des **propriétés dérivées** : une seule source de vérité.

**Applicabilité technique / protocole.** Les invariants I1–I3 (§C.3.4) portent sur le **contexte**. Une `PortObservation` construite à la main peut porter une technique inapplicable à son protocole : le type ne le refuse **pas**, parce que `compare()` doit rester totale (§C.4.2) et que le cas littéral 9 (§C.4.4) exerce précisément cette branche. En VERIFY, cette incohérence est refusée par la vérification 4 (`origin_matches_context`), pas par le type. Aucune observation produite par un adaptateur ne peut être dans cet état : l'adaptateur applique I1–I3 avant construction.

**OS et discovery.** Ils produisent uniquement des `HostObservation`. Aucun port, aucun `PortProtocol`, aucune technique TCP/UDP ne leur est attribué. `compare`, `enrich` et `assess_verify_closure` refusent tout `HostObservation` par erreur de type à la construction de la relation ; ils ne dégradent jamais un hôte en port.

### C.3.4 Source de vérité, duplication et invariants

Le contexte est la source des copies suivantes :

| Information | Source de vérité | Représentation dérivée | Invariant | Comportement en cas de divergence |
|---|---|---|---|---|
| Ports demandés | `ScanContextBase.requested_scope` (depuis l'argv réellement construit) | aucune | canonique ou `None` | non canonique ⇒ `None` + `degradation_reasons` |
| Ports réellement couverts | `ScanContextBase.effective_scope` (depuis le XML : `scaninfo/@services` corroboré par `nmaprun/@args`) | aucune | `effective ⊆ requested` quand les deux existent | divergence ⇒ `effective_scope = None`, `completeness = INCOMPLETE` |
| Technique demandée | `technique_requested` (profil/argv) | aucune | — | — |
| Technique effective | `technique_effective` (XML : `scaninfo/@type` corroboré par `nmaprun/@args`) | `ObservationOrigin.technique` = **copie** au moment de l'observation | `origin.technique == context.technique_effective` | contradiction XML/argv ⇒ `technique_effective = UNKNOWN`, `completeness = INCOMPLETE` |
| Scope de l'observation | `effective_scope` du contexte | `ObservationOrigin.scope_signature` = **copie** | `origin.scope_signature == context.effective_scope` | divergence ⇒ l'adaptateur ne produit pas l'observation (`ValueError`), il ne choisit pas silencieusement |
| Protocole | `PortSubject.protocol` | `PortObservation.protocol` | `== context.protocol` | divergence ⇒ `ValueError` à la construction |

La duplication restante est **une copie dénormalisée assumée** : `ObservationOrigin` doit rester interprétable sans le contexte (immuabilité, provenance, V2.1 §5.1). Elle n'est pas une seconde source : la fonction pure suivante est la seule autorité de cohérence, et elle est utilisée par les adaptateurs **et** par VERIFY.

```python
def origin_matches_context(origin: ObservationOrigin, context: ScanContextBase) -> bool:
    """True iff the origin is the faithful copy of that context."""
```

Elle vérifie : `origin.context_id == context.context_id` ; `origin.technique == context.technique_effective` ; `origin.scope_signature == context.effective_scope` ; et, pour un `PortSubject`, `origin.subject.protocol == context.protocol`.

**Invariants de contexte** (appliqués par `__post_init__`) :

| # | Invariant |
|---|---|
| I1 | `technique_effective ∈ {TCP_CONNECT, TCP_SYN}` ⇒ `protocol == TCP` |
| I2 | `technique_effective == UDP` ⇒ `protocol == UDP` |
| I3 | `technique_effective ∈ {OS, DISCOVERY}` ⇒ `protocol is None` |
| I4 | `technique_effective == UNKNOWN` ⇒ `completeness ∈ {INCOMPLETE, FAILED, TIMEOUT, CANCELLED, UNKNOWN}` |
| I5 | `technique_effective != technique_requested` ⇒ `degradation_reasons` non vide |
| I6 | `completeness == COMPLETE` ⇒ `finished_at is not None` |
| I7 | `protocol is None` ⇒ `requested_scope is None` et `effective_scope is None` |
| I8 | `AuditSessionContext.network_id is None` et `session_id` non vide ; `SentinelCycleContext.network_id` non vide |

### C.3.5 Scopes

**Complétude et provenance.** La source unique du verdict de sous-run est `producer_context.completeness`. `run_completeness` (port) et `attempt_completeness` (hôte émis par cette tentative) en sont des copies exactes ; refus avant publication si elles divergent. VERIFY recontrôle les copies des deux côtés (`CUR:completeness`, `HIST:completeness`) ; le prédicat courant 12 exige en plus COMPLETE. `origin_matches_context` vérifie l'origine, pas cette seconde condition. Un test pur de compare peut isoler une observation synthétique ; il n'émet jamais de reçu attesté. Pour TCP, COMPLETE ssi certificat global positif. `per_target[t].certified` n'est pas la complétude du sous-run ; une cible saine peut garder sa couverture et ses éléments explicites lorsque la seconde manque (F23), mais sa copie de run reste INCOMPLETE. L'attribution dit *à quel port*, l'état dit *ce qui a été vu* ; aucune des deux ne promeut le run.

`normalize_ports(spec) -> str | None` : parse, valide 1…65535, déduplique, trie, fusionne les intervalles adjacents/chevauchants, sérialise sans zéro de tête (`1-1025` pour `1-1024,22,1023-1025`). `scope_contains(sig, port) -> bool | None` par intervalles, **sans expansion**. Scope absent ou non canonique ⇒ `None`, et toute évaluation de couverture donne `UNKNOWN`.

### C.3.6 Mapping XML → états

| XML `<state state=…>` | `ObservedPortState` | `StateOrigin` |
|---|---|---|
| `open` | `OPEN` | `EXPLICIT_PORT_ELEMENT` |
| `closed` | `CLOSED` | `EXPLICIT_PORT_ELEMENT` |
| `filtered` | `FILTERED` | `EXPLICIT_PORT_ELEMENT` |
| `open\|filtered` | `OPEN_OR_FILTERED` | `EXPLICIT_PORT_ELEMENT` |
| `unfiltered` ou valeur inconnue | `UNAVAILABLE` | `EXPLICIT_PORT_ELEMENT` |
| port du scope sans élément `<port>` | `NOT_OBSERVED` | `ABSENT` |
| port couvert par `<extraports>` agrégé | `NOT_OBSERVED` | `EXTRA_PORTS_AGGREGATE` |

**Règle impérative :** `CLOSED` n'est produit **que** par `EXPLICIT_PORT_ELEMENT` avec `state="closed"`. Une absence d'élément, un agrégat `<extraports>`, une somme de compteurs, un timeout ou un XML partiel ne créent **jamais** `CLOSED`.


## C.4 `core/scan_comparability.py` — `compare()`

### C.4.1 Signature et pureté

```text
compare(pair: ObservationPair, subject_port: int) -> BoundRelation
```

**Identité en L3.** L’adaptateur attribue à chaque résultat individuel une référence opaque à usage interne lors de sa première émission : le handle immuable contient le contexte producteur exact et l’observation immuable ; l’identité est celle de l’instance conservée en mémoire, pas le hash du contenu, l’adresse IP ou `id()` sérialisé. Deux émissions égales en valeur ont deux handles distincts. Le producteur garde le lien handle→objet ; le constructeur vérifie origine/contexte pour les données réelles. Les tests de fonction pure peuvent fournir des entrées synthétiques inapplicables. `ObservationPair` ordonne les handles previous (optionnel), current, et porte le jeton immuable de la chaîne de consolidation : émis à la création de l’historique par sujet et, pour l’audit, par session/Finding. Deux Findings sur le même port ont des chaînes distinctes. La paire peut transporter deux sujets pour DIAGNOSTIC de mismatch ; cette paire ne peut jamais être consolidée. `previous` et `current` dans les tables sont les observations déréférencées.

`BoundRelation` encapsule le résultat structuré ci-dessous ET la paire exacte ; construction réservée à compare, objets gelés. Les références fortes vivent le temps de l’évaluation ; aucune génération d’identité ni lecture globale dans compare/enrich. Ce contrat protège des mélanges d’objets dans du code interne de confiance, pas d’un programme Python hostile. Ni persistance, ni nouvelle clé publique. Tester l’invariance à l’état sur les dimensions de résultat, pas sur l’identité des nouvelles entrées.

**Structures de provenance (champs exacts).** Tous les objets ci-dessous sont `@dataclass(frozen=True, slots=True)` ; le handle est **opaque** : l’identité est l’instance conservée en mémoire, jamais un hash de contenu, `id()` sérialisé, une adresse ou une valeur choisie par l’appelant.

```text
ObservationHandle (frozen, opaque)
  producer_context: ScanContextBase                  # contexte producteur exact, conservé par référence forte
  observation: HostObservation | PortObservation      # observation immuable émise

ObservationPair (frozen)
  chain_token: ChainToken                            # jeton immuable de la chaîne de consolidation (par sujet ; par session/Finding pour l'audit)
  previous: PortHandle | None                 # optionnel
  current: PortHandle
  diagnostic: bool                                  # marqué par le producteur ; non consolidable si vrai
  chain_view: ChainView                             # publié par le coordinateur, non substituable
```

PortHandle désigne un ObservationHandle dont observation est vérifiée PortObservation à la frontière ; un handle d’hôte lève TypeError avant compare, enrich ou VERIFY. ChainToken est un jeton opaque sans champ métier. Les handles et jetons (ainsi que requêtes, reçus et paires) ont égalité et hachage d’objet : dataclasses frozen/slots, eq=False, base object, ni __eq__ ni __hash__ structurels. Toute liaison compare par `is` ; conserver des références fortes, ne jamais indexer par id() numérique, contenu XML ou IP. Les sujets, clés, enums et dimensions de relation sont des valeurs comparées champ par champ. Deux émissions égales occupent deux entrées distinctes ; un clone ne résout aucune liaison.

- Préconditions vérifiées, sinon `ValueError` : `current.subject_port == subject_port` et (`previous is None` ou `previous.subject_port == subject_port`). Aucune correction silencieuse.
- Aucune I/O, aucune mutation, aucun accès à `state`. **Test d'invariance d'état** : remplacer `state` par une sentinelle ne change aucune dimension de comparaison.
- Sortie immuable `ObservationRelation` :

```text
target_match: MatchValue
protocol_match: MatchValue
port_covered_before: CoverageValue
port_covered_now: CoverageValue
scope_relation: ScopeRelation
technique_relation: TechniqueRelation
completeness_relation: CompletenessRelation
compatibility: Compatibility
dominance: Dominance
reason: ReasonCode
```

`target_match` et `protocol_match` sont tri-état (`MatchValue`) pour exprimer l'absence de précédent.


### C.4.2 Fonctions totales

`direction` est une propriété dérivée de technique_relation : SAME→SAME, CURRENT_UPGRADE→UPGRADE, CURRENT_DOWNGRADE→DOWNGRADE, INCOMPATIBLE/UNKNOWN→UNKNOWN. Jamais une deuxième entrée. BoundRelation = (pair:ObservationPair, result:ObservationRelation) ; identité de paire, comparaison de valeurs pour les dimensions.

Toute cellule de la procédure est soit une constante de l'enum, soit l'application de l'une de ces fonctions totales.

- `G(prev, cur) -> MatchValue` : `TRUE` si `prev.origin.subject.target == cur.origin.subject.target`, sinon `FALSE`.
- `P(prev, cur) -> MatchValue` : `TRUE` si protocoles égaux, sinon `FALSE`. Jamais `UNKNOWN` (le protocole est un champ obligatoire du sujet port).
- `in(obs) -> CoverageValue` : `TRUE` si `obs.origin.scope_signature` est valide et contient `subject_port` ; `FALSE` si elle est valide et l'exclut ; `UNKNOWN` si la signature est absente ou non canonique. **Calculée séparément pour chaque observation**, jamais couplée à celle de l'autre côté.
- `S(prev, cur) -> ScopeRelation` : `UNKNOWN` si l'une des deux signatures est invalide ; sinon `EQUAL`, `CURRENT_SUBSET` (strict), `PREVIOUS_SUBSET` (strict), `DISJOINT` (intersection vide), `OVERLAP`.
- `T(prev_tech, cur_tech, protocol) -> TechniqueRelation` : `UNKNOWN` si l'une vaut `UNKNOWN` ; `INCOMPATIBLE` si une technique connue est inapplicable au protocole ; `SAME` si identiques et applicables ; `CURRENT_UPGRADE` si `TCP_CONNECT → TCP_SYN` sur `TCP` ; `CURRENT_DOWNGRADE` si `TCP_SYN → TCP_CONNECT` sur `TCP` ; `INCOMPATIBLE` sinon (dont toute technique non applicable au protocole).
- `C(prev_compl, cur_compl) -> CompletenessRelation` : `UNKNOWN` si l'une vaut `UNKNOWN` ; `BOTH_COMPLETE` si les deux `COMPLETE` ; `PREVIOUS_INCOMPLETE`, `CURRENT_INCOMPLETE`, `BOTH_INCOMPLETE` sinon. `FAILED`, `TIMEOUT`, `CANCELLED`, `INCOMPLETE` sont tous « non complets » pour la relation ; la cause reste dans le contexte, jamais écrasée.

Ces six fonctions sont **totales** : elles ne lèvent pas et ne renvoient jamais une valeur hors enum. C'est ce qui garantit qu'aucune cellule de la table suivante n'est « non résolue ».

### C.4.3 Procédure déterministe (premier cas vrai)

Notations : `g = G(prev,cur)`, `p = P(prev,cur)`, `sb = in(prev)`, `sn = in(cur)`, `sr = S(prev,cur)`, `tr = T(…)`, `cr = C(…)`. Les étapes 2 à 18 supposent `previous is not None`.

| Étape | Garde | target | protocol | cov_before | cov_now | scope | technique | completeness | compatibility | dominance | reason |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | `previous is None` | UNKNOWN | UNKNOWN | UNKNOWN | `in(cur)` | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | `R_PREVIOUS_UNKNOWN` |
| 2 | `g == FALSE` | FALSE | `p` | `in(prev)` | `in(cur)` | UNKNOWN | UNKNOWN | `cr` | NOT_COMPARABLE | NEITHER | `R_TARGET_MISMATCH` |
| 3 | `p == FALSE` | TRUE | FALSE | `in(prev)` | `in(cur)` | UNKNOWN | INCOMPATIBLE | `cr` | NOT_COMPARABLE | NEITHER | `R_PROTOCOL_MISMATCH` |
| 4 | `tr == UNKNOWN` | TRUE | TRUE | `in(prev)` | `in(cur)` | `sr` | UNKNOWN | `cr` | UNKNOWN | UNKNOWN | `R_TECHNIQUE_UNKNOWN` |
| 5 | `sr == UNKNOWN` | TRUE | TRUE | `in(prev)` | `in(cur)` | UNKNOWN | `tr` | `cr` | UNKNOWN | UNKNOWN | `R_SCOPE_UNKNOWN` |
| 6 | `sr == DISJOINT` | TRUE | TRUE | `in(prev)` | `in(cur)` | DISJOINT | `tr` | `cr` | INSUFFICIENT | UNKNOWN | `R_SCOPE_DISJOINT` |
| 7 | `sb == FALSE or sn == FALSE` (et `sr != DISJOINT`) | TRUE | TRUE | `in(prev)` | `in(cur)` | `sr` | `tr` | `cr` | INSUFFICIENT | UNKNOWN | `R_PORT_OUT_OF_SCOPE` |
| 8 | `cr == UNKNOWN` | TRUE | TRUE | TRUE | TRUE | `sr` | `tr` | UNKNOWN | UNKNOWN | UNKNOWN | `R_COMPLETENESS_UNKNOWN` |
| 9 | `tr == INCOMPATIBLE` | TRUE | TRUE | TRUE | TRUE | `sr` | INCOMPATIBLE | `cr` | NOT_COMPARABLE | NEITHER | `R_TECHNIQUE_INCOMPATIBLE` |
| 10 | `cr == BOTH_COMPLETE` et attribution non `ATTRIBUTED` d'un côté | TRUE | TRUE | TRUE | TRUE | `sr` | `tr` | BOTH_COMPLETE | INSUFFICIENT | UNKNOWN | `R_PORT_NOT_ATTRIBUTED` |
| 11 | `cr == BOTH_COMPLETE` et `tr == SAME` | TRUE | TRUE | TRUE | TRUE | `sr` | SAME | BOTH_COMPLETE | COMPARABLE | EQUAL | `R_SAME_TECHNIQUE_COMPLETE` |
| 12 | `cr == BOTH_COMPLETE` et `tr == CURRENT_UPGRADE` | TRUE | TRUE | TRUE | TRUE | `sr` | CURRENT_UPGRADE | BOTH_COMPLETE | COMPARABLE | CURRENT_DOMINATES | `R_CURRENT_UPGRADE` |
| 13 | `cr == BOTH_COMPLETE` et `tr == CURRENT_DOWNGRADE` | TRUE | TRUE | TRUE | TRUE | `sr` | CURRENT_DOWNGRADE | BOTH_COMPLETE | COMPARABLE | PREVIOUS_DOMINATES | `R_CURRENT_DOWNGRADE` |


Après 13 : conserver les sept premières dimensions calculées. Pour une seule observation complète, lire les attributions des DEUX côtés. A = ATTRIBUTED ; N = toute autre valeur. Compatibilité toujours INSUFFICIENT. Distinguer comparabilité pour VERIFY et sélection pour consolidation :

|Étape|Incomplète|Complète|Dominance|ReasonCode|enrich|VERIFY|
|---|---|---|---|---|---|---|
|14|N|A|côté **complet**|R_CURRENT_INCOMPLETE si courant incomplet, sinon R_PREVIOUS_INCOMPLETE|garder précédent ou adopter courant si exploitable|non éligible|
|15|A|A|UNKNOWN|R_COMPLETENESS_CONFLICT|conserver, signaler qualité|non éligible ; C27 qualifie la consolidation seulement|
|16|N|N|NEITHER|R_PORT_NOT_ATTRIBUTED|conserver|non éligible|
|17|A|N|UNKNOWN|R_COMPLETE_SIDE_UNATTRIBUTED|conserver, exposer les deux observations|non éligible|

18 : si les deux runs sont non complets, INSUFFICIENT / NEITHER / R_BOTH_INCOMPLETE. Ces règles sont indépendantes de l'ordre temporel. Chaque garde effective est sa condition ET l'échec de toutes les précédentes. Après 7, les deux scopes couvrent le port ; INCOMPATIBLE reste possible jusqu'à 9. Après 9 seules SAME/UPGRADE/DOWNGRADE subsistent. Les quatre compositions de complétude connue et les quatre couples d'attribution mixtes épuisent alors le domaine. Une relation ne certifie jamais à elle seule la valeur de l'état. Le rang d’une observation attribuée est structurel ; même dominante, elle ne fournit un état à enrich ou VERIFY que si celui-ci est explicite et exploitable.

### C.4.4 CASE_ROWS — oracle littéral unique


| # | previous (cible, proto, tech, run, attr, état, scope) | current (idem) | target | protocol | cov_b | cov_n | scope | technique | compl | compatibility | dominance | reason |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | — (`None`) | T,tcp,TCP_SYN,COMPLETE,ATTRIBUTED,CLOSED,`1-1024` | UNKNOWN | UNKNOWN | UNKNOWN | TRUE | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | `R_PREVIOUS_UNKNOWN` |
| 2 | T2,tcp,TCP_SYN,COMPLETE,ATTRIBUTED,OPEN,`1-1024` | T,tcp,TCP_SYN,COMPLETE,ATTRIBUTED,CLOSED,`1-1024` | FALSE | TRUE | TRUE | TRUE | UNKNOWN | UNKNOWN | BOTH_COMPLETE | NOT_COMPARABLE | NEITHER | `R_TARGET_MISMATCH` |
| 3 | T,udp,UDP,COMPLETE,ATTRIBUTED,OPEN,`443` | T,tcp,TCP_SYN,COMPLETE,ATTRIBUTED,CLOSED,`443` | TRUE | FALSE | TRUE | TRUE | UNKNOWN | INCOMPATIBLE | BOTH_COMPLETE | NOT_COMPARABLE | NEITHER | `R_PROTOCOL_MISMATCH` |
| 4 | T,tcp,UNKNOWN,COMPLETE,ATTRIBUTED,OPEN,`443` | T,tcp,TCP_SYN,COMPLETE,ATTRIBUTED,CLOSED,`443` | TRUE | TRUE | TRUE | TRUE | EQUAL | UNKNOWN | BOTH_COMPLETE | UNKNOWN | UNKNOWN | `R_TECHNIQUE_UNKNOWN` |
| 5 | T,tcp,TCP_SYN,COMPLETE,ATTRIBUTED,OPEN,`443` | T,tcp,TCP_SYN,COMPLETE,ATTRIBUTED,CLOSED,`—` | TRUE | TRUE | TRUE | UNKNOWN | UNKNOWN | SAME | BOTH_COMPLETE | UNKNOWN | UNKNOWN | `R_SCOPE_UNKNOWN` |
| 6 | T,tcp,TCP_SYN,COMPLETE,ATTRIBUTED,OPEN,`80` | T,tcp,TCP_SYN,COMPLETE,ATTRIBUTED,CLOSED,`443` | TRUE | TRUE | FALSE | TRUE | DISJOINT | SAME | BOTH_COMPLETE | INSUFFICIENT | UNKNOWN | `R_SCOPE_DISJOINT` |
| 7 | T,tcp,TCP_SYN,COMPLETE,ATTRIBUTED,OPEN,`1-1024` | T,tcp,TCP_SYN,COMPLETE,ATTRIBUTED,CLOSED,`1-1024` (`P=8443`) | TRUE | TRUE | FALSE | FALSE | EQUAL | SAME | BOTH_COMPLETE | INSUFFICIENT | UNKNOWN | `R_PORT_OUT_OF_SCOPE` |
| 8 | T,tcp,TCP_SYN,COMPLETE,ATTRIBUTED,OPEN,`443` | T,tcp,TCP_SYN,UNKNOWN,ATTRIBUTED,CLOSED,`443` | TRUE | TRUE | TRUE | TRUE | EQUAL | SAME | UNKNOWN | UNKNOWN | UNKNOWN | `R_COMPLETENESS_UNKNOWN` |
| 9 | T,tcp,TCP_SYN,COMPLETE,ATTRIBUTED,OPEN,`443` | T,tcp,DISCOVERY,COMPLETE,ATTRIBUTED,CLOSED,`443` | TRUE | TRUE | TRUE | TRUE | EQUAL | INCOMPATIBLE | BOTH_COMPLETE | NOT_COMPARABLE | NEITHER | `R_TECHNIQUE_INCOMPATIBLE` |
| 10 | T,tcp,TCP_SYN,COMPLETE,ATTRIBUTED,OPEN,`443` | T,tcp,TCP_SYN,COMPLETE,NOT_LISTED,NOT_OBSERVED,`443` | TRUE | TRUE | TRUE | TRUE | EQUAL | SAME | BOTH_COMPLETE | INSUFFICIENT | UNKNOWN | `R_PORT_NOT_ATTRIBUTED` |
| 11 | T,tcp,TCP_SYN,COMPLETE,ATTRIBUTED,OPEN,`443` | T,tcp,TCP_SYN,COMPLETE,ATTRIBUTED,OPEN,`443` | TRUE | TRUE | TRUE | TRUE | EQUAL | SAME | BOTH_COMPLETE | COMPARABLE | EQUAL | `R_SAME_TECHNIQUE_COMPLETE` |
| 12 | T,tcp,TCP_CONNECT,COMPLETE,ATTRIBUTED,OPEN,`443` | T,tcp,TCP_SYN,COMPLETE,ATTRIBUTED,OPEN,`443` | TRUE | TRUE | TRUE | TRUE | EQUAL | CURRENT_UPGRADE | BOTH_COMPLETE | COMPARABLE | CURRENT_DOMINATES | `R_CURRENT_UPGRADE` |
| 13 | T,tcp,TCP_SYN,COMPLETE,ATTRIBUTED,OPEN,`443` | T,tcp,TCP_CONNECT,COMPLETE,ATTRIBUTED,OPEN,`443` | TRUE | TRUE | TRUE | TRUE | EQUAL | CURRENT_DOWNGRADE | BOTH_COMPLETE | COMPARABLE | PREVIOUS_DOMINATES | `R_CURRENT_DOWNGRADE` |
| 14 | T,tcp,TCP_SYN,COMPLETE,ATTRIBUTED,OPEN,`443` | T,tcp,TCP_SYN,INCOMPLETE,NOT_LISTED,NOT_OBSERVED,`443` | TRUE | TRUE | TRUE | TRUE | EQUAL | SAME | CURRENT_INCOMPLETE | INSUFFICIENT | PREVIOUS_DOMINATES | `R_CURRENT_INCOMPLETE` |
| 15 | T,tcp,TCP_SYN,COMPLETE,ATTRIBUTED,OPEN,`443` | T,tcp,TCP_SYN,INCOMPLETE,ATTRIBUTED,CLOSED,`443` | TRUE | TRUE | TRUE | TRUE | EQUAL | SAME | CURRENT_INCOMPLETE | INSUFFICIENT | UNKNOWN | `R_COMPLETENESS_CONFLICT` |
| 16 | T,tcp,TCP_SYN,INCOMPLETE,NOT_LISTED,NOT_OBSERVED,`443` | T,tcp,TCP_SYN,COMPLETE,ATTRIBUTED,CLOSED,`443` | TRUE | TRUE | TRUE | TRUE | EQUAL | SAME | PREVIOUS_INCOMPLETE | INSUFFICIENT | CURRENT_DOMINATES | `R_PREVIOUS_INCOMPLETE` |
| 17 | T,tcp,TCP_SYN,INCOMPLETE,ATTRIBUTED,OPEN,`443` | T,tcp,TCP_CONNECT,COMPLETE,ATTRIBUTED,CLOSED,`443` | TRUE | TRUE | TRUE | TRUE | EQUAL | CURRENT_DOWNGRADE | PREVIOUS_INCOMPLETE | INSUFFICIENT | UNKNOWN | `R_COMPLETENESS_CONFLICT` |
| 18 | T,tcp,TCP_SYN,INCOMPLETE,ATTRIBUTED,OPEN,`443` | T,tcp,TCP_SYN,TIMEOUT,NOT_LISTED,NOT_OBSERVED,`443` | TRUE | TRUE | TRUE | TRUE | EQUAL | SAME | BOTH_INCOMPLETE | INSUFFICIENT | NEITHER | `R_BOTH_INCOMPLETE` |
| 19 | T,tcp,TCP_SYN,COMPLETE,ATTRIBUTED,OPEN,`1-1024` | T,tcp,TCP_SYN,COMPLETE,ATTRIBUTED,CLOSED,`443` | TRUE | TRUE | TRUE | TRUE | CURRENT_SUBSET | SAME | BOTH_COMPLETE | COMPARABLE | EQUAL | `R_SAME_TECHNIQUE_COMPLETE` |
| 20 | T,tcp,TCP_SYN,INCOMPLETE,NOT_LISTED,NOT_OBSERVED,`443` | T,tcp,TCP_SYN,COMPLETE,NOT_LISTED,NOT_OBSERVED,`443` | TRUE | TRUE | TRUE | TRUE | EQUAL | SAME | PREVIOUS_INCOMPLETE | INSUFFICIENT | NEITHER | `R_PORT_NOT_ATTRIBUTED` |
| 21 | T,tcp,TCP_SYN,COMPLETE,NOT_LISTED,NOT_OBSERVED,`443` | T,tcp,TCP_SYN,INCOMPLETE,NOT_LISTED,NOT_OBSERVED,`443` | TRUE | TRUE | TRUE | TRUE | EQUAL | SAME | CURRENT_INCOMPLETE | INSUFFICIENT | NEITHER | `R_PORT_NOT_ATTRIBUTED` |
| 22 | T,tcp,TCP_SYN,INCOMPLETE,ATTRIBUTED,OPEN,`443` | T,tcp,TCP_SYN,COMPLETE,NOT_LISTED,NOT_OBSERVED,`443` | TRUE | TRUE | TRUE | TRUE | EQUAL | SAME | PREVIOUS_INCOMPLETE | INSUFFICIENT | UNKNOWN | `R_COMPLETE_SIDE_UNATTRIBUTED` |
| 23 | T,tcp,TCP_SYN,COMPLETE,NOT_LISTED,NOT_OBSERVED,`443` | T,tcp,TCP_SYN,INCOMPLETE,ATTRIBUTED,OPEN,`443` | TRUE | TRUE | TRUE | TRUE | EQUAL | SAME | CURRENT_INCOMPLETE | INSUFFICIENT | UNKNOWN | `R_COMPLETE_SIDE_UNATTRIBUTED` |

P=443, sauf indication ; T et T2 sont deux adresses distinctes. Les cas sont des entrées de fonction pure, non des certifications de l’adaptateur (UDP COMPLETE, technique inapplicable, attribut hors scope notamment). Contrôler IDs uniques 1..23, ensemble des raisons = enum, et gardes atteintes : 1–13 par cas homonymes ; 14 par 14/16, 15 par 15/17, 16 par 20/21, 17 par 22/23, 18 par 18 ; cas 19 = sous-scope. Ajouter permutations de préconditions simultanées, invariance à state/tool_version et aux trois formes de N.

### C.4.5 Consolidation : entrée liée, état facultatif

`ChainView(chain_token:ChainToken, emissions:tuple[PortHandle,...], receipts:tuple[PreviousConsolidatedState,...])` est une vue gelée du journal interne arrêté à l'émission courante. Seul le coordinateur construit la paire avec cette vue ; il y enregistre les handles d'émission dans leur ordre et les reçus exacts précédemment **rendus par enrich**. Comparer les membres par identité. Hors diagnostic : `current` est la dernière émission, `previous` si présent est la précédente, sinon current est la première ; si prior fourni, il doit être membre exact des reçus, value_from membre des émissions au plus tard à as_of. La vue suivante peut incorporer le reçu retourné, sans mutation de l'ancienne. Ainsi la vérification est possible dans la fonction pure sans compteur global et une simple copie de tous les champs d'un reçu ne suffit pas. Un appel sans prior teste l'absence de projection fournie, pas l'absence d'observation précédente.

`enrich(pair: ObservationPair, relation: BoundRelation, prior: PreviousConsolidatedState | None) -> EnrichedState`

Le seul émetteur de `PreviousConsolidatedState` est la consolidation précédente ayant effectivement rendu un état concret. Le reçu immuable contient le jeton de chaîne, le sujet canonique, `as_of` (handle courant de cette étape) et `value_from` (handle de l’observation explicite dont vient la valeur). La valeur est dérivée de `value_from.observation.state`, jamais fournie en parallèle. Conserver une valeur reporte son origine, pas son ancien `as_of`. La première consolidation monte la chaîne avec un reçu issu d’une observation explicite ; aucun état initial externe sans reçu. Le producteur de la paire vérifie l’appartenance à l’historique de la chaîne, sauf pour une comparaison diagnostique explicitement marquée. Un handle ne se rattache pas de lui-même à un Finding.

Avant toute lecture de dominance : vérifier `relation.pair is pair` (donc mêmes handles dans le même ordre et même contexte producteur) ; vérifier que les handles proviennent de la chaîne, que cible/protocole/port sont identiques si précédent présent ; si reçu fourni, exiger un précédent, même chaîne, même sujet et `prior.as_of is pair.previous`, `value_from` authentique/adoptable du même sujet dans cette chaîne. Une entrée diagnostique ou une incohérence lève `ValueError` sans résultat ni reçu. Test espion : zéro appel à compare depuis enrich. Une relation construite à la main n’est pas une entrée supportée.

**Structures de consolidation (champs exacts).**

```text
PreviousConsolidatedState (frozen)          # le « reçu »
  chain_token: ChainToken
  subject: PortSubject                       # sujet canonique du reçu de port
  as_of: PortHandle                   # handle courant de cette étape
  value_from: PortHandle              # handle de l'observation explicite dont vient la valeur
                                             # (value = value_from.observation.state, jamais fournie en parallèle)

EnrichedState (frozen)
  pair: ObservationPair
  relation: BoundRelation
  value: ObservedPortState | None            # propriété dérivée de value_origin.observation.state
  value_origin: PortHandle | None     # origine exacte de la valeur retenue
  source: EnrichSource                       # CURRENT | PREVIOUS | UNKNOWN | CONFLICT
  projection_changed: bool                   # projection produite vs valeur du reçu entrant (None si absent) ;
                                             # PAS une détection de transition d'état du port
  reason: EnrichReason                       # FIRST_EXPLICIT | FIRST_NO_PROOF | QUALITY_CONFLICT | INCOMPATIBLE |
                                             # RELATION_UNKNOWN | CURRENT_DOMINATES | CURRENT_NOT_PROVEN |
                                             # PREVIOUS_DOMINATES | EQUAL_CURRENT_NOT_PROVEN | NO_BASE_AT_EQUAL_RANK |
                                             # EQUAL_SAME_STATE | STATE_CONFLICT | NO_PROVEN_DOMINANCE
  observed_disagreement: bool
  next_receipt: PreviousConsolidatedState | None   # ancré sur current si une valeur existe
```

**Pourquoi distinguer état et observation ?** L’absence de projection consolidée n’efface pas une preuve OPEN. Si le précédent est exploitable, il sert de valeur de départ en l’absence de reçu. S’il ne l’est pas, une preuve actuelle n’acquiert pas de dominance par défaut. C26 porte sur le statut VERIFY sans historique et ne bloque pas l’enregistrement interne d’une première observation explicite. Aucun de ces choix ne clôt un Finding.

`adoptable(h)` exige ATTRIBUTED, origine EXPLICIT_PORT_ELEMENT et état OPEN/CLOSED/FILTERED/OPEN_OR_FILTERED. Soit B le handle de valeur de départ : `prior.value_from` si reçu, sinon précédent si adoptable, sinon aucun. Le résultat contient la paire et la relation, l’origine exacte de valeur (ou None), le motif, et le reçu suivant ancré sur current si la valeur existe. Exposer séparément `observed_disagreement` vrai ssi les deux observations adoptables ont des états différents, même si la qualité ou une dominance décide du motif principal. Le conserver aussi lorsque l’état consolidé et le précédent brut diffèrent. `projection_changed` compare la **projection produite** à la valeur **du reçu entrant** (None en son absence), pas à B ni au handle, et ne détecte pas une transition d'état du port : None→OPEN est True même si OPEN vient du précédent. `source` = CURRENT pour adoption, PREVIOUS pour conservation d’une valeur existante ou reprise du précédent, UNKNOWN si aucune valeur ; CONFLICT signifie conservation de B avec désaccord de valeur à rang égal. Un motif de qualité seul ne donne pas source CONFLICT.

Procédure après validation, premier cas vrai. « garder » retourne B (éventuellement None), « adopter » retourne current. Dans l’ordre :

1. Pas de précédent : adopter si adoptable (`FIRST_EXPLICIT`), sinon garder (`FIRST_NO_PROOF`).
2. `R_COMPLETENESS_CONFLICT` : garder (`QUALITY_CONFLICT`).
3. NOT_COMPARABLE ou UNKNOWN : garder (`INCOMPATIBLE` ou `RELATION_UNKNOWN`).
4. CURRENT_DOMINATES : adopter si adoptable (`CURRENT_DOMINATES`), sinon garder (`CURRENT_NOT_PROVEN`). PREVIOUS_DOMINATES : garder (`PREVIOUS_DOMINATES`).
5. EQUAL : courant non adoptable ⇒ garder (`EQUAL_CURRENT_NOT_PROVEN`) ; B absent ⇒ garder (`NO_BASE_AT_EQUAL_RANK`) ; valeurs égales ⇒ garder (`EQUAL_SAME_STATE`) ; différentes ⇒ garder, source CONFLICT (`STATE_CONFLICT`).
6. Sinon garder (`NO_PROVEN_DOMINANCE`). Pas de recalcul de technique, de scope ou de dominance.

### C.4.6 ENRICH_CASES — oracles prescrits

O=OPEN, C=CLOSED, U=UNAVAILABLE attribué explicite (non adoptable), N=NOT_LISTED, ∅=absent. Par défaut même chaîne, sujet et technique, runs complets ; « upgrade/downgrade » concerne CONNECT/SYN. `b` signifie exactement l’origine du reçu, `p` le handle précédent, `c` le courant. T/F = projection_changed. Sauf mention : `observed_disagreement` dérivé des deux valeurs brutes selon la formule ci-dessus ; tester ce bit et les deux handles pour chaque ligne. Les colonnes de sortie sont état/source/origine/projection_changed/motif.

|ID|reçu ; précédent → courant ; variation|état / source / origine / projection_changed / reason|
|---|---|---|
|E01|∅ ; ∅→C|C / CURRENT / c / T / FIRST_EXPLICIT|
|E02|∅ ; ∅→N|∅ / UNKNOWN / ∅ / F / FIRST_NO_PROOF|
|E03|O ; O→C ; protocole différent|ValueError (ancienne conservation inter-sujets interdite)|
|E04|O ; O→C ; technique précédente UNKNOWN|O / PREVIOUS / b / F / RELATION_UNKNOWN|
|E05|O ; O→C ; précédent incomplet|O / PREVIOUS / b / F / QUALITY_CONFLICT|
|E06|O ; O→C ; upgrade|C / CURRENT / c / T / CURRENT_DOMINATES|
|E07|C ; C→C ; upgrade|C / CURRENT / c / F / CURRENT_DOMINATES|
|E08|O ; O→U ; upgrade|O / PREVIOUS / b / F / CURRENT_NOT_PROVEN|
|E09|C ; C→O ; downgrade|C / PREVIOUS / b / F / PREVIOUS_DOMINATES|
|E10|C ; C→C|C / PREVIOUS / b / F / EQUAL_SAME_STATE|
|E11|O ; O→C|O / CONFLICT / b / F / STATE_CONFLICT|
|E12|O ; O→U|O / PREVIOUS / b / F / EQUAL_CURRENT_NOT_PROVEN|
|E13|O ; O→C ; scopes disjoints|O / PREVIOUS / b / F / NO_PROVEN_DOMINANCE|
|E14|O ; O→C ; deux runs incomplets|O / PREVIOUS / b / F / NO_PROVEN_DOMINANCE|
|E15|O ; O→O ; précédent incomplet|O / PREVIOUS / b / F / QUALITY_CONFLICT (désaccord faux)|
|E16|∅ ; O→C|O / CONFLICT / p / T / STATE_CONFLICT|
|E17|∅ ; O→O|O / PREVIOUS / p / T / EQUAL_SAME_STATE|
|E18|∅ ; N incomplet→C complet|C / CURRENT / c / T / CURRENT_DOMINATES|
|E19|∅ ; O→U|O / PREVIOUS / p / T / EQUAL_CURRENT_NOT_PROVEN|
|E20|∅ ; O→C autre cible|ValueError|
|E21|∅ ; U→C|∅ / UNKNOWN / ∅ / F / NO_BASE_AT_EQUAL_RANK|
|E22|∅ ; N complet→C complet|∅ / UNKNOWN / ∅ / F / NO_PROVEN_DOMINANCE|
|E23|O ; O→C ; technique DISCOVERY sur TCP (synthétique)|O / PREVIOUS / b / F / INCOMPATIBLE|
|E24|C ; O→C ; même rang ; b plus ancien que p|C / PREVIOUS / b / F / EQUAL_SAME_STATE ; désaccord brut vrai|
|E25|relation d’une autre paire : permuter les deux handles, substituer précédent ou courant, copier les champs avec nouveau contexte (paramétré)|ValueError pour chaque substitution|
|E26|reçu d’autre sujet, autre Finding/chaîne, autre as_of ou origine non attestée ; reçu avec précédent absent (paramétré)|ValueError pour chaque mutation|

## C.6 VERIFY : association du contrôle, preuve et verdict

`assess_verify_closure(*, expected: ControlRequest, current: CurrentControlEntry, previous: HistoryEntry | None, trusted: ProducerSnapshot) -> VerifyAssessment` (pur). `expected` désigne la demande active sélectionnée indépendamment du résultat. La clé attendue contient session, id du Finding, adresse, protocole optionnel et port optionnel. Un protocole ne peut venir que d’un contrat de module établi. Le code lu (`core/finding.py`, `cli.py::_verify_control`, `_run_verify`, `detect/tcp_scan.py::tcp_scan_port_state`) expose l’id, la session, le port et des résultats courants, pas un reçu liant une émission précise à la demande. `RawNmapResult` décrit le processus, jamais le Finding. Pas de reconstruction depuis le profil, le texte des preuves, ni la simple concordance sujet/session.

**Frontière de confiance (fakes only).** Le coordinateur de test sélectionne le Finding dans la session d’audit et crée, AVANT le contrôle, une instance opaque de requête distincte même pour deux contrôles du même Finding. Le faux scanner émet ses handles et son contexte sans choisir le Finding. Le coordinateur associe à l’achèvement de CET appel la requête conservée, le handle réellement retourné et son contexte ; il publie un reçu immuable dans un snapshot du producteur attendu. `CurrentControlEntry` présente requête, clé, contexte, handle, observation et reçu. Le snapshot indépendant, fourni par la frontière de confiance (jamais choisi par le demandeur), doit retrouver par identité le reçu, l’exacte requête active, le contexte et l’observation émise ; vérifier aussi clé et sujet. Un clone de reçu/handle aux mêmes valeurs ou une table fournie par le demandeur ne prouve rien. Sans autorité disponible : échec de provenance. Ces identités en mémoire ne constituent ni une signature cryptographique ni un protocole interprocessus.

`HistoryEntry` est le reçu historique distinct enregistré à la production conjointe du Finding et de son observation, avec clé, session, contexte, sujet, handle et position dans cette chaîne. Vérifier contre le snapshot indépendant : même Finding et session d’audit, contexte/complétude fidèles, observation exacte de même sujet et position antérieure à la requête courante. Une entrée présente mais invalide n’est jamais traitée comme absente. Aucune intégration réelle ni persistance n’existe dans ce contrat L3. Une demande identifiée sans reçu producteur ne suffit pas, même si CLOSED est explicite.

Évaluer dans l'ordre les 12 booléens suivants pour toute entrée typée ; retourner leur tuple complet, première défaillance ou None, succès intrinsèque ssi tous vrais ; evidence_assessment=PROVEN pour le Finding ssi succès intrinsèque ET liaison courante attestée. Ni succès ni échec intermédiaire ne court-circuite la collecte. Accès à une donnée absente ⇒ prédicat faux. Les projections de session renvoient None hors audit ; ne jamais comparer deux absences comme égales. `validport` = entier non booléen 1..65535 ; membership total retourne UNKNOWN pour scope/port absent. `context` est la variante typée, pas un cast forcé. Mauvais type HostObservation rejeté à la frontière avant l’évaluation.

|# / motif négatif|Condition de succès|Test unitaire du prédicat : mutation depuis contrôle valide|
|---|---|---|
|1 NOT_PORT_SCOPED_FINDING|TCP et port valide|clé sans port|
|2 CONTEXT_NOT_AUDIT_SESSION|contexte audit|cycle Sentinel|
|3 SESSION_MISMATCH|deux IDs audit présents, égaux|session différente|
|4 ORIGIN_CONTEXT_MISMATCH|origin_matches_context et technique TCP effective prouvée|ID contexte différent|
|5 TARGET_MISMATCH|même adresse canonique connue|autre cible|
|6 PROTOCOL_MISMATCH|même protocole connu|sujet UDP|
|7 PORT_MISMATCH|port sujet valide et égal à celui de la clé|autre port|
|8 PORT_OUT_OF_SCOPE|port dans scopes demandé ET effectif du contrôle|scope ne contenant pas le port|
|9 PORT_NOT_ATTRIBUTED|attribution individuelle valide|NOT_LISTED|
|10 STATE_NOT_EXPLICIT|origine EXPLICIT_PORT_ELEMENT|agrégat|
|11 STATE_NOT_CLOSED|état CLOSED|OPEN|
|12 RUN_NOT_COMPLETE|observation et contexte COMPLETE|contexte incomplet|

Tester chaque prédicat isolément (même donnée synthétique contradictoire aux autres champs), puis l’évaluation intégrale : 12 entrées même en cas de plusieurs échecs, `target_port=None`, session inaccessible, scope absent, mauvais sujet, cycle ; assert du vecteur complet, pas seulement de first_failure. Exemple sans port : 1/7/8 faux. Cycle sans session : 2/3 faux. L’indépendance des tests unitaires ne signifie pas qu’une panne réelle ne fait échouer qu’un bit.

### Priorité et accumulation des motifs

**Production et vérification des entrées** (champs ci-dessous). Un coordinateur interne détient une chaîne par (session, Finding, sujet), jamais un compteur ou un jeton fourni par l'appelant. À la création conjointe du Finding et de son observation, il fige la clé extraite du Finding sélectionné dans la session et enregistre en une fois `history[receipt] = entrée` avec un reçu neuf, le handle effectivement émis, son contexte et son observation exacts. Un couple reconstitué après coup n'est pas enregistré. Les positions sont des entiers monotones strictement croissants alloués dans la même chaîne ; à l'ouverture du contrôle il réserve la position suivante et conserve la requête comme `active`. À son retour seulement il lie le résultat effectif à CET appel dans `current`. Snapshot choisi par le coordinateur et non parmi les données à valider. Aucun horodatage ni simple égalité de clés ne remplace cette séquence.

Lookup par identité du reçu dans le registre de la bonne nature ; inconnu ⇒ `issuer`, sans déduction depuis ses champs. S'il est reconnu, comparer séparément **l'entrée présentée à la ligne enregistrée**, puis **la ligne à la demande active**. Finding et session par identifiants non vides, sujet port par valeur canonique, contexte et observation exacts par `is`, handle par `is` (`ref`), request par `is` avec `snapshot.active is expected`, observation et contexte conformes au handle. L'ordre historique exige même chaîne par `is` et `history.position < active.position`, positions conformes à l'enregistrement. Session du contexte audit égale à la clé ; origine et copies conformes. En cas d'écart : Finding/session/subject/context/observation/ref/request/order/completeness selon le composant, une fois par cause ; comparer les composants indépendamment à la référence attestée, ne pas attribuer de défaut dérivé aux autres composants intacts. Un reçu sans autorité disponible échoue (`issuer`). Aucun lookup croisé entre deux snapshots fournis par un demandeur. L'API pure reçoit ses arguments d'un appelant **interne de confiance** ; elle ne peut pas authentifier sa propre autorité.

Les douze prédicats utilisent la clé **attendue** et les faits courants attestés, indépendamment des substitutions de présentation de V11–V16. Si le reçu est absent du registre, les faits présentés restent évaluables intrinsèquement, jamais PROVEN pour le Finding. Les tests de liaison distinguent une altération **présentée** d'une anomalie de la mesure elle-même. Une entrée historique invalide n'est pas `None`.

**Inclusion de la demande (V2.1, section 7.4).** Quand les deux liaisons sont attestées, comparer `current.context.requested_scope ⊆ previous.context.requested_scope` par intervalles canoniques sans expansion, égalité admise. TRUE ssi chaque intervalle courant est inclus ; FALSE si dépassement établi ; UNKNOWN si l'un des deux scopes est absent/invalide. Ajouter respectivement aucun motif, `REQUEST_SCOPE_EXCEEDS_INITIAL`, `REQUEST_SCOPE_UNKNOWN`. Cette dimension indépendante des scopes **effectifs** de compare et du contrôle courant 8 ne dépend pas de la dominance. Si historique absent, inclusion non évaluée, jamais TRUE par défaut ; appliquer la priorité C26 uniquement sur preuve courante attestée. Aucun défaut relationnel n'efface la preuve intrinsèque du contrôle.

Évaluer tous les contrôles courants et les deux liaisons disponibles indépendamment. Blockers de preuve : ensemble des ClosureCheck échoués ; ajouter `CUR:<cause>` ou `HIST:<cause>` par composant de liaison invalide. `<cause>` nomme le composant fautif (Finding, session, context, observation, request, ref, issuer, subject, order, completeness). Un reçu non reconnu implique issuer ; ne pas imputer ses champs non attestés à une relation. Les causes indépendamment établies s’accumulent. Les oracles de provenance ci-dessous substituent un composant à la fois à un reçu de référence ; les échecs de composant ne rendent pas rétroactivement l’émetteur inconnu.

Comparer seulement si les deux liaisons sont valides, les sujets port bien formés et identiques. Les blockers relationnels sont calculés indépendamment du verdict : `DOWN` si downgrade, `D07` si upgrade établi ; `QUALITY_C27` si raison R_COMPLETENESS_CONFLICT ; `REL:<reason>` pour une relation autre que COMPARABLE ; `LOCAL` si l’une des observations n’est pas adoptable. Une relation structurellement comparable et localement exploitable exige COMPARABLE, target/protocol TRUE, deux memberships TRUE, scope non UNKNOWN/non DISJOINT, BOTH_COMPLETE, deux états explicites exploitables, technique SAME/UPGRADE/DOWNGRADE. Une relation dont les champs ne proviennent pas de compare n’est pas une entrée. Ces motifs n’autorisent jamais une transition.

**Comparabilité structurelle ≠ éligibilité technique à la clôture.** La comparabilité structurelle est la valeur `compatibility` (et les dimensions associées) produite par `compare()` ; l’éligibilité est le verdict du tableau de priorité ci-dessous. Une relation `COMPARABLE` n’est jamais suffisante à elle seule pour l’éligibilité. Un downgrade (`CURRENT_DOWNGRADE`, ex. V04) reste `NOT_ELIGIBLE` quelle que soit la comparabilité ; `C27` / `QUALITY_C27` qualifie la **consolidation** seulement et ne rend jamais un downgrade éligible. Les blockers s’accumulent (jamais de court-circuit) et `status_effect=NONE` pour chaque retour.

|Priorité (première applicable)|Verdict|
|---|---|
|1. Preuve courante non établie ou liaison invalide (courante ou antérieure fournie)|NOT_ELIGIBLE ; pas de C26/C28|
|2. Aucun précédent fourni, preuve courante attestée, aucun défaut technique connu du courant|OWNER_DECISION_REQUIRED + C26 ; absence seule, pas une relation déjà jugée insuffisante|
|3. Précédent présent : downgrade, relation non valide, scope inconnu/disjoint, inclusion demandée non prouvée, ou preuve locale insuffisante|NOT_ELIGIBLE ; conserver tous les motifs, y compris QUALITY_C27 ; C27 porte sur la consolidation seulement|
|4. Relation structurellement comparable CONNECT→SYN, sans autre défaut|OWNER_DECISION_REQUIRED + C28 ; D07 interdit toujours VERIFIED automatique|
|5. Relation structurellement comparable SAME, sans défaut|ELIGIBLE techniquement|

`status_effect=NONE` pour chaque retour. `VerifyAssessment` expose clé, observation, reçu testé, tuple des 12 contrôles, première défaillance intrinsèque ou None, raisons de provenance distinctes, relation si calculée, evidence_assessment, éligibilité et ensemble de blockers. Une preuve PROVEN est une preuve **courante pour le Finding** ; elle peut coexister avec HIST invalide. Un état explicite non rattaché au contrôle ne l’est pas. Aucune donnée enrichie n’entre dans cette fonction.

**Structures de provenance VERIFY (champs exacts).** Mêmes règles : frozen, handles opaques, aucune identité déclarative choisie par l’appelant.

```text
CurrentControlEntry (frozen)
  request: ControlRequest
  key: ControlKey
  context: ScanContextBase
  handle: PortHandle
  observation: PortObservation
  receipt: CurrentReceipt

ControlKey = (session_id:str, finding_id:str, target:str, protocol:PortProtocol|None, port:int|None)
ControlRequest = (key:ControlKey, chain:ChainToken, position:int, initial:HistoryReceipt|None)   # instance du coordinateur
CurrentReceipt, HistoryReceipt : jetons distincts, sans champs métier, émis une fois
HistoryEntry = (receipt:HistoryReceipt, key:ControlKey, subject:PortSubject,
                context:ScanContextBase, handle:PortHandle, observation:PortObservation,
                chain:ChainToken, position:int)
ProducerSnapshot = (active:ControlRequest,
                    current:Mapping[CurrentReceipt, CurrentControlEntry],
                    history:Mapping[HistoryReceipt, HistoryEntry])

VerifyAssessment (frozen)
  key: ControlKey
  observation: PortObservation                 # observation évaluée pour les 12 prédicats
  receipt_tested: CurrentReceipt | None
  checks: tuple[bool, ...]                     # les 12 contrôles, dans l'ordre, sans court-circuit de collecte
  first_failure: int | None                    # rang 1..12 du premier prédicat faux
  provenance_reasons: tuple[str, ...]          # CUR:<cause> / HIST:<cause>, causes accumulées
  relation: BoundRelation | None               # si calculée
  evidence_assessment: PROVEN | NOT_PROVEN
  status_eligibility: NOT_ELIGIBLE | OWNER_DECISION_REQUIRED | ELIGIBLE
  blockers: frozenset[str]                     # CUR/HIST/DOWN/D07/QUALITY_C27/REL/LOCAL accumulés
  status_effect: Literal[NONE] = NONE          # constant
```

### VERIFY_CASES — oracles d’intégration

Pour lever une ambiguïté sur `previous=None`, le coordinateur lie aussi à la requête `initial:HistoryReceipt|None`, choisi depuis l'enregistrement de production **du Finding sélectionné**, jamais depuis la liste des entrées présentées. Ce champ fait partie de ControlRequest. Si initial est connu mais l'entrée manque, ou si son reçu reconnu n'est pas celui enregistré : `HIST:ref`, pas C26 ; si le reçu présenté est inconnu : `HIST:issuer`. Dans les cas de substitution de champs historiques, conserver le reçu de référence intact. Vérifier le lien entre contexte de la demande et copie de complétude indépendamment du rang de dominance. Une absence déclarée sans coordinateur fiable ne certifie aucune absence. C26 ne concerne que l'absence effective d'antécédent dans ce modèle en mémoire.

Pour le vecteur intrinsèque, une mesure attestée signifie ici les faits associés à la requête active, accessibles dans la ligne courante publiée par le coordinateur (une seule ligne par requête). En son absence, évaluer les faits présentés sans jamais accorder PROVEN. Tests V21/V23 : mesure OPEN réellement consignée par le fake, pas substitution dans la présentation. `VerifyAssessment.key` est la clé attendue ; `provenance_reasons` est trié lexicalement, sans doublons.

Base : demande TCP valide, producteur attendu, précédent OPEN et courant CLOSED attribués et complets, même session/Finding. P/N = PROVEN/NOT_PROVEN ; O/N/E = OWNER_DECISION_REQUIRED/NOT_ELIGIBLE/ELIGIBLE. La dernière colonne donne l’ensemble attendu, **effet NONE dans chaque ligne**. Les sept substitutions V11–V17 affectent la liaison présentée, pas les 12 faits courants du contrôle nominal.

|ID|Variation isolée ou combinaison désignée|preuve / éligibilité|blockers|
|---|---|---|---|
|V01|CONNECT→SYN valide|P/O|D07, C28|
|V02|CONNECT→SYN, scope antérieur disjoint|P/N|D07, REL:R_SCOPE_DISJOINT|
|V03|CONNECT→SYN prétendu, reçu historique non reconnu|P/N|HIST:issuer|
|V04|SYN→CONNECT valide|P/N|DOWN|
|V05|SYN incomplet→CONNECT complet, deux attributions|P/N|DOWN, QUALITY_C27, REL:R_COMPLETENESS_CONFLICT|
|V06|même technique, précédent incomplet attribué|P/N|QUALITY_C27, REL:R_COMPLETENESS_CONFLICT|
|V07|même technique, précédent NOT_LISTED|P/N|LOCAL, REL:R_PORT_NOT_ATTRIBUTED|
|V08|technique précédente UNKNOWN, précédent incomplet mais état explicite|P/N|REL:R_TECHNIQUE_UNKNOWN|
|V09|aucun précédent, contrôle attesté|P/O|C26|
|V10|précédent d’une autre session|P/N|HIST:session|
|V11|liaison courante d’un autre Finding sur le même port|N/N|CUR:Finding|
|V12|même Finding, session erronée dans la liaison|N/N|CUR:session|
|V13|bon Finding, autre contexte présenté dans la liaison|N/N|CUR:context|
|V14|autre observation présentée pour le bon handle|N/N|CUR:observation|
|V15|autre requête du même Finding|N/N|CUR:request|
|V16|clone ou substitution de la référence opaque|N/N|CUR:ref|
|V17|liaison auto-déclarée, tous champs égaux, précédent absent|N/N|CUR:issuer (pas C26)|
|V18|même technique, FULL→SINGLE valide|P/E|aucun|
|V19|scope précédent inconnu|P/N|REL:R_SCOPE_UNKNOWN|
|V20|attribution précédente valide mais état UNAVAILABLE|P/N|LOCAL|
|V21|état courant OPEN, aucun précédent|N/N|STATE_NOT_CLOSED|
|V22|précédent d’un autre Finding, autre observation, ou postérieur (mutations isolées)|P/N|respectivement HIST:Finding, HIST:observation ou HIST:order|
|V23|état courant OPEN, contexte historique non lié|N/N|STATE_NOT_CLOSED, HIST:context|
|V24|précédent non attribué et hors scope (scopes non disjoints)|P/N|LOCAL, REL:R_PORT_OUT_OF_SCOPE|
|V25|même technique, port 443 ; demandes 443 puis 443-444, scopes effectifs identiques aux demandes, runs complets|P/N|REQUEST_SCOPE_EXCEEDS_INITIAL|
|V26|même technique ; demande initiale inconnue, scopes effectifs connus contenant 443 (fake)|P/N|REQUEST_SCOPE_UNKNOWN|
|V27|downgrade + conflit de complétude comme V05 + dépassement demandé comme V25|P/N|DOWN, QUALITY_C27, REL:R_COMPLETENESS_CONFLICT, REQUEST_SCOPE_EXCEEDS_INITIAL|

Conventions V01–V24 : demandes initiale et courante connues et imbriquées sauf mention explicite ; les variations de scope de V02/V19/V24 concernent le scope **effectif**. Pour V02, prévoir une demande initiale large qui contient la demande courante, mais un précédent effectif disjoint (entrée synthétique de relation ; ne pas déclarer le précédent issu d'une certification TCP complète réelle). Les ensembles de motifs sont comparés sans ordre. Pour V18, initial 1–1030 et courant 443 ; aucun changement pour les 1029 autres ports. Ajouter la permutation avec défaut courant ET historique, ainsi que deux reçus authentiques de Findings différents sur la même cible.

Tester en plus chaque ClosureCheck selon sa table, chacune des causes de liaison historique séparément, et l’absence de contamination des autres Findings/ports. Une condition synthétique incohérente n’est pas une preuve que l’adaptateur réel puisse la produire.

## C.7 Complétude TCP et XML Nmap

### C.7.1 Ce que `_check_tcp_xml` prouve réellement (lu dans le dépôt)

`detect/tcp_scan.py::_check_tcp_xml` (ligne 550) lève `TcpScanFailed` si et seulement si l'une de ces conditions est fausse :

1. XML bien formé ; racine `nmaprun` ;
2. `runstats/finished` présent, avec `exit` valant `"success"` **ou absent** (le code utilise `.get("exit", "success")`) ;
3. au moins un `<host>` avec `status/@state="up"` ;
4. `up_hosts[0]` (le **premier** hôte up) n'a pas `timedout="true"` ;
5. ce premier hôte possède un `<ports>` ;
6. aucun `portid` TCP dupliqué (comparaison de chaînes) ;
7. un `numservices` TCP exploitable : tous les `scaninfo[@protocol="tcp"]` s'accordent sur une valeur décimale canonique de 1 à `MAX_TCP_PORT_COUNT` ;
8. le nombre d'états enregistrés pour cet hôte — `len(<port>)` **tous protocoles confondus** plus `Σ extraports/@count` — égale ce `numservices`.

Il ne vérifie **pas** : les attributs racine (`scanner`, `version`, `xmloutputversion`), `runstats/hosts` (`total`/`up`/`down`), `scaninfo/@type` ou `@services` vs argv, l'appartenance du port au scope demandé, la présence des attributs `<state state reason reason_ttl>`, l'unicité d'adresse par cible, ni la comptabilité **par cible** en multi-hôtes (il ne regarde que `up_hosts[0]`). Il n'exige pas non plus un `scaninfo` unique : il exige l'**accord** des `scaninfo` TCP.

Ce comportement est **lu dans le code**, pas exécuté ; aucune validation XML exécutée pour R2.2.


### C.7.2 Certification d'un run par cible

Entrée L1 inchangée : `RawNmapResult(argv_redacted:tuple[str,...], returncode:int|None, stdout:str, stderr_redacted:str, timed_out:bool, cancelled:bool, launch_error:str|None, duration:float)`. Une invocation interne fournit **le même objet** à la production des Findings et du contexte. `InvocationEvidence` est la projection immuable établie au point d'appel de l'argv effectivement transmis : `technique:Technique, protocol:PortProtocol|None, requested_scope:str|None, requested_targets:tuple[str,...]`. Elle n'est pas reconstruite depuis le profil. Transporter cette projection avec le résultat de CET appel, non via un cache « dernier run ». `nmaprun/@args` et les champs XML corroborent, ils ne remplacent pas l'entrée attestée. Les cibles sont les adresses canoniques effectivement demandées, sans résolution réseau par le certificateur. Association absente ou ambiguë : ne pas certifier.

```text
certify_tcp_run(raw: RawNmapResult, invocation: InvocationEvidence) -> RunCertificate
```

```text
RunCertificate (frozen) :
process_finished: bool          # rc0 + XML parsable + un seul runstats/finished exit="success"
coverage_certified: bool        # tous les critères 1..7 ci-dessous
per_target: Mapping[str, TargetCoverage]  # état pour chaque cible demandée
degradation: tuple[CertificationDefect, ...]
```

`process_finished` et `coverage_certified` sont **deux booléens distincts** : un run peut être terminé sans certifier sa couverture (hôte down, comptabilité incohérente, compteurs de run invalides).

Critères cumulatifs (**tous** requis pour `coverage_certified`) :

1. XML bien formé ; racine `nmaprun` avec `scanner`, `version`, `xmloutputversion` ; au moins un `scaninfo[@protocol="tcp"]`, tous d'accord sur `numservices` (entier > 0), `type` cohérent avec `-sS`/`-sT` effectivement transmis ; `scaninfo/@type="ping"` n'est **jamais** une preuve.
2. `returncode == 0`, `timed_out is False`, `launch_error is None`, un seul `runstats/finished` avec `exit="success"` **présent**, `runstats/hosts` avec `total`, `up`, `down` entiers ≥ 0 et `total == up + down`.
3. Chaque cible demandée a **exactement une** adresse correspondante dans le document. Adresse dupliquée ⇒ `AMBIGUOUS` ; absente ⇒ `ABSENT` ; `status/@state="down"` ⇒ `DOWN`. Ni `ABSENT` ni `DOWN` ne constitue un ensemble de ports fermés.
4. Pour chaque cible `UP` : `n_port_explicites(tcp) + Σ(extraports/@count) == numservices` **et** `numservices == |requested_scope ∩ tcp|`. Cette comptabilité est **par hôte** ; un total agrégé multi-hôtes ne certifie rien.
5. Chaque `<port>` : `protocol="tcp"`, `portid` entier dans `requested_scope`, unique, avec un enfant `<state state reason reason_ttl>` (les trois attributs). Un `<port>` hors scope, dupliqué ou sans ces attributs ⇒ `coverage_certified = False`.
6. Aucun `<extraports>` sans `state`/`count` valides ; `count` entier ≥ 0.

7. `nmaprun/@args`, si présent, doit corroborer l’argv attesté ; en cas de contradiction, technique UNKNOWN et run INCOMPLETE.

Vérifier aussi : pas de cancellation, pas de host timedout, scope effectif `scaninfo/@services` égal au scope demandé (pas seulement sa cardinalité), adresse et protocole non ambigus, compteurs et nombres bornés, états reconnus ; argv effectif attesté au point d’appel (si projection expurgée insuffisante, refuser). Aucun agrégat, même avec extrareasons/@ports, n'est une preuve individuelle dans L3. Défaut global ⇒ aucune cible certifiée. Défaut local ⇒ cette cible seule refusée, run global non certifié. Ne pas sommer les tables de plusieurs hôtes. Couverture TCP globale vraie ssi liste demandée non vide, technique et terminaison valides et toutes les cibles certifiées.

`TargetCoverage(presence, certified:bool, defects:tuple)` : présence UP, DOWN, ABSENT, AMBIGUOUS (plusieurs correspondances), UNKNOWN (pas de document exploitable). Statut déterminé à partir de l’adresse et du host/status indépendamment de la comptabilité. ABSENT exige un inventaire interprétable ; absence de XML ⇒ UNKNOWN. Port manquant = NOT_OBSERVED, jamais CLOSED. `process_finished` exige retour normal sans erreur/interruption, rc=0, document parsable et unique runstats/finished réussi. Cela ne vérifie ni hosts ni scaninfo. `ScanInterrupted` propagée sans résultat fabriqué. Ne parser qu’un résultat par invocation ; wrappers publics inchangés ; pas de second lancement. Sous-run discovery et OS évalués séparément ; rc non nul FAILED, timeout TIMEOUT, annulation CANCELLED, XML invalide INCOMPLETE. OS sans match après tentative finie n’est pas un échec. OS non tenté n’est pas un no-match.

### C.7.3 F01–F24 : oracle unique (une adresse demandée sauf F23)

`TargetCoverage` est une **structure**, jamais un enum : `(presence:TargetPresence, certified:bool, defects:tuple[CertificationDefect,...])`. CertificationDefect = valeur immuable `(code:str, target:str|None)` ; `target=None` pour défaut global. Les motifs littéraux du tableau sont les codes attendus pour ces variations ; en cas de plusieurs défauts, conserver tous ceux qui sont établis, dédupliqués, triés par (code, cible ou chaîne vide). Une cause globale interdit la certification locale sans effacer une présence connue. Une observation hôte d'un sous-run sans port ne porte **aucun certificat TCP** : `HostObservation.target_coverage: TargetCoverage | None` ; `None` si hors TCP, jamais une fausse certification négative. Pour une découverte sans hôte, aucune HostObservation artificielle ; compter le résultat dans le contexte de la tentative. F20 et F21 testent la tentative seule ; les rejouer avec **un certificat TCP F01 indépendant** doit laisser exactement le même certificat.

Flux d'erreur proposé, priorité : interruption propagée (traduction scanner existante permise à sa frontière, contexte CANCELLED séparé, jamais de raw fabriqué), erreur de lancement FAILED, timeout TIMEOUT, rc non nul FAILED, document manquant/malformé INCOMPLETE, puis certification par type. Un résultat local n'est conservé que pour un élément entier, attribuable sans ambiguïté à la cible/au port ; ne jamais réparer un fragment pour inventer un état. En absence d'arbre interprétable, aucune attribution. UDP sans gate et XML nominal : INCOMPLETE. Absence totale de preuve sur une tentative inconnue : UNKNOWN, non équivalent à FAILED. OS : `host/os` de la cible + tentative attestée terminée sans match ⇒ COMPLETE/NO_MATCH ; match sans classe ⇒ MATCHED, sans classe inventée ; absence d'élément OS seule ne prouve ni « non tenté » ni NO_MATCH. Pour un échec ou une tentative indéterminée sans résultat, `HostObservation.os_outcome` est optionnel (None = inconnu/non applicable) ; NOT_ATTEMPTED exige que le coordinateur sache que le sous-run n'a pas été lancé. F19 a cette précondition. Vérifier `portused` en F18, `osmatch` avec `line` dans le variant positif. Discovery : preuve de la demande sans ports, rc0 et compteurs cohérents nécessaires ; pas de pseudo-technique XML ping.

**Protocole XML hors ligne** : pour chaque fixture noter séparément (a) bien formé, (b) structure locale attendue, (c) validité DTD lorsque vérifiée, (d) verdict sémantique. Le squelette nominal comprend scanner/version/xmloutputversion, scaninfo appropriés, verbose/debugging, host/status/address, ports éventuels et runstats final avec finished et hosts. Attributs requis renseignés, dont reason/reason_ttl et ceux de finished ; aucun `osclass` directement sous `os`. Une incohérence de cardinalité métier n'implique pas une erreur DTD. En environnement équipé, valider avec la DTD officielle Nmap **locale identifiée par version et SHA-256**, validateur/version et accès réseau désactivé ; noter par fixture acceptation ou rejet attendu et observé. En son absence : « DTD non exécutée », résultat local seulement ; jamais DTD-PASS par inférence. L'acceptation sur la seule preuve locale exige dérogation explicite ; une divergence effectivement observée n'est pas une indisponibilité.

Dans les fixtures F18/F19/F22/F24 fournir explicitement un hôte UP unique ; F19 sans tentative OS, F21 sans compteur runstats/hosts, cible spécifiée. Les résultats OS et la couverture TCP sont des **sous-runs distincts** (§C.7.2) : un `NO_MATCH` OS ou un OS non tenté n’invalide jamais une couverture TCP certifiée par un run TCP indépendant — F18 et F19 ont donc couverture TCP globale `+`, le sous-run OS étant rapporté à part. F15 omet reason_ttl (pas tout le state) ; F22 contient un hôte interprétable mais aucune observation de port exploitable pour VERIFY. Les autres entrées nominales reprennent la même racine et un finished réussi. `+` signifie vrai, `–` faux. Le motif est obligatoire pour toute couverture refusée.

|ID|Variation|finished|couverture TCP globale|présence / certifiée / motif|
|---|---|---|---|---|
|F01|closed explicite|+|+|UP / + / aucun|
|F02|extraports seul|+|+|UP / + / aucun|
|F03|extrareasons sans ports|+|+|UP / + / aucun|
|F04|ports + compte exact|+|+|UP / + / aucun|
|F05|compte excessif|+|–|UP / – / compte excessif|
|F06|compte insuffisant|+|–|UP / – / compte insuffisant|
|F07|port omis couvert par agrégat|+|+|UP / + / aucun|
|F08|adresse absente|+|–|ABSENT / – / adresse absente|
|F09|hôte down|+|–|DOWN / – / hôte down|
|F10|XML tronqué|–|–|UNKNOWN / – / XML tronqué|
|F11|XML mal formé|–|–|UNKNOWN / – / XML mal formé|
|F12|scaninfo contredit argv|+|–|UP / – / scaninfo contredit argv|
|F13|port dupliqué|+|–|UP / – / port dupliqué|
|F14|port hors scope|+|–|UP / – / port hors scope|
|F15|state incomplet|+|–|UP / – / state incomplet|
|F16|deux scaninfo concordants|+|+|UP / + / aucun|
|F17|scaninfo discordants|+|–|UP / – / scaninfo discordants|
|F18|OS sans osmatch (sous-run OS distinct)|+|+|UP / + / aucun pour le run TCP ; sous-run OS : `os_outcome=NO_MATCH`, non invalidant|
|F19|OS non tenté (sous-run OS distinct)|+|+|UP / + / aucun pour le run TCP ; sous-run OS : `os_outcome=NOT_ATTEMPTED`, non invalidant|
|F20|discovery seule : inventaire terminé, zéro hôte up|+ (discovery)|N/A|COMPLETE, zéro hôte up ; aucun certificat TCP|
|F21|discovery seule : finished réussi, élément runstats/hosts absent|+ (discovery)|N/A|INCOMPLETE, inventaire UNKNOWN ; aucun certificat TCP|
|F22|runstats absent|–|–|UP / – / runstats absent|
|F23|deux adresses, seconde absente|+|–|UP/+ ; ABSENT/– (adresse absente)|
|F24|total ≠ up+down|+|–|UP / – / total ≠ up+down|

F12/F21/F24 : finished réussi conservé. F21 sans inventaire fiable ⇒ UNKNOWN. F07 : CERTIFICATION de cardinalité seulement, jamais de CLOSED individuel. Ajouter hors inventaire de base des mutations ciblées : même cardinalité autres ports ; adresse dupliquée ; host timedout ; timeout et rc non nul ; unique finished vs doublon. Tester d'abord la structure attendue : les fixtures volontairement invalides DOIVENT échouer au prédicat qu’elles violent, puis passer au certificateur avec le verdict négatif attendu. Sous-ensemble structurel local (racine, attributs, ordre host/status/address, extraports* avant port*, state requis, runstats/finished puis hosts et leurs attributs) ≠ validation DTD complète. Sur les succès TCP mono-hôte uniquement : certification implique succès de `_check_tcp_xml` ; l’inverse n’est pas vrai. A1 utilise le premier UP, ne contrôle pas l’association d’adresse comme le nouveau certificateur.

## C.8 UDP
Les deux messages de fin utilisent exactement `UDP scan finished — SCAN-01 gate unavailable; coverage not certified.` Tester l’égalité stricte, pas l’absence de la sous-chaîne « certified ». Sans SCAN-01 jamais COMPLETE ; conserver causes d’échec et Findings publics. Windows V1 par fonctionnalité ; validation native différée si indisponible.

## C.9 Preuve Git de préservation (Linux, phases sans écrivain concurrent)

Extraire le bloc suivant tel quel sous `/tmp`, hors dépôt. Depuis la racine physique, `W=$(mktemp -d /tmp/tool01.XXXXXXXX)` ; `python3 /tmp/gitguard.py before "$W"`, puis ultérieurement `python3 /tmp/gitguard.py after "$W"`. Répertoire privé neuf, script et snapshots de confiance, ne pas les régénérer après coup. Même code et schéma aux deux phases ; `allowed.jsonl` généré depuis les douze constantes et revérifié. Aucun mode C26-B. Un fichier autorisé déjà sale (index OU worktree) devient protégé intégralement. Si une modification y est nécessaire : arrêt, aucun PASS de conservation partielle. Les six fichiers suivis autorisés propres peuvent changer de contenu mais pas de type/mode. Le contrôle atteste des états aux deux bornes, pas de l’absence d’opérations intermédiaires ni de la pertinence fonctionnelle d’un diff autorisé. Revoir ces six diffs séparément. Index = contenu/mode/étage et patch staged identiques, pas les octets de cache de `.git/index`. Fichiers ordinaires : égalité de SHA-256 et mode ; liens : cible brute et mode. Hors portée : fichiers ignorés (sauf collision à un chemin créable), répertoires vides, ACL/xattrs, horodatages, hardlinks, reflogs autres que la liste de stash. Pas de sous-modules/sparse ni de modifications concurrentes. Erreur de capture ou statut non supporté ⇒ arrêt. Le PASS ne constate pas la présence des livrables obligatoires : la réception les contrôle séparément.

```python

import base64, hashlib, json, os, stat, subprocess, sys
from pathlib import Path
# Lancer depuis la racine physique du dépôt Linux, sans écritures concurrentes.
phase, work = sys.argv[1:]  # toute option supplémentaire est une erreur
W = Path(work).resolve(strict=True)
root = Path.cwd().resolve()
def check(ok, msg):
    if not ok: raise SystemExit('NON PROUVÉ: '+str(msg))
check(phase in ('before','after') and root not in (W,*W.parents) and Path('/tmp') in W.parents, 'phase/workdir')
def git(*args):
    return subprocess.check_output(['git','--no-optional-locks',*args])
check(os.fsencode(root)+b'\n'==git('rev-parse','--show-toplevel'), 'racine')
def fields(data):
    if not data: return []
    check(data.endswith(b'\0'),'NUL'); return data[:-1].split(b'\0')
def enc(b): return base64.b64encode(b).decode('ascii')
def path(b):
    check(all(c not in (b'',b'.',b'..',b'.git') for c in b.split(b'/')),repr(b)); return enc(b)
new=set(x.encode() for x in ('core/scan_context.py','core/scan_comparability.py','core/scan_context_README.md','tests/test_scan_context.py','tests/test_scan_comparability.py','agent-exchange/tool-01/TOOL-01-L3-HANDOFF-DELIVERY.md'))
edit=set(x.encode() for x in ('detect/tcp_scan.py','detect/udp_scan.py','recon/device_fingerprint.py','tests/test_tcp_scan.py','tests/test_udp_scan.py','tests/test_device_fingerprint.py'))
allow=''.join(json.dumps({'path_b64':path(k),'action':('new' if k in new else 'edit')},sort_keys=True)+'\n' for k in sorted(new|edit)).encode()
if phase=='before': (W/'allowed.jsonl').open('xb').write(allow)
check((W/'allowed.jsonl').read_bytes()==allow,'allowed.jsonl')
ix=git('ls-files','--stage','-z'); tracked=set()
for r in fields(ix):
    meta,p=r.split(b'\t',1); m,oid,stage=meta.split(); check(stage==b'0' and m in (b'100644',b'100755',b'120000'),'index spécial'); tracked.add(p)
flags=git('ls-files','-v','-z'); check(all(r.startswith(b'H ') for r in fields(flags)),'index spécial/sparse')
st=iter(fields(git('status','--porcelain=v1','-z','--untracked-files=all'))); xy={}
for r in st:
    s,p=r[:2],r[3:]; check(r[2:3]==b' ' and p,'record');
    if b'R' in s or b'C' in s: raise SystemExit('NON PROUVÉ: '+repr((next(st),p)))
    check(s in (b'??',b' M',b'M ',b'MM',b'A ',b'AM'),repr((s,p))); xy[path(p)]=s.decode()
raw_clean={}
files={}; others=set(fields(git('ls-files','--others','--exclude-standard','-z')))
for p in tracked|others|new|edit:
    k=path(p); parent=os.path.dirname(p)
    while parent:
        check(not os.path.islink(parent),repr(parent)); parent=os.path.dirname(parent)
    if p not in tracked|others:
        check(p in new and not os.path.lexists(p),repr(p)); continue
    a=os.lstat(p); mode=a.st_mode
    if stat.S_ISLNK(mode): payload=enc(os.readlink(p)) # cible brute, jamais normalisée ni suivie
    else:
        check(stat.S_ISREG(mode),repr(p)); h=hashlib.sha256()
        with open(os.open(p,os.O_RDONLY|os.O_NOFOLLOW),'rb') as f:
            check(os.path.samestat(a,os.fstat(f.fileno())),repr(p))
            for chunk in iter(lambda:f.read(1048576),b''): h.update(chunk)
        payload=h.hexdigest()
        if p in edit and p in tracked:
            raw_clean[k]=(git('hash-object','--no-filters','--',p).strip()==git('rev-parse',b':'+p).strip())
    b=os.lstat(p); check((a.st_ino,a.st_ctime_ns)==(b.st_ino,b.st_ctime_ns),repr(p)); files[k]=[mode,payload]
fixed={key:enc(git(*cmd)) for key,cmd in {'head':['rev-parse','HEAD'],'branch':['symbolic-ref','HEAD'],'refs':['for-each-ref','--format=%(refname) %(objectname)'],'stash':['stash','list','--format=%gd %H %gs','-z'],'staged':['diff','--cached','--no-ext-diff','--no-textconv','--binary','--full-index']}.items()}
snap=dict(fixed=dict(fixed,index=enc(ix),flags=enc(flags)),xy=xy,files=files,raw_clean=raw_clean)
with (W/(phase+'.json')).open('x') as f: json.dump(snap,f,sort_keys=True)
B=json.loads((W/'before.json').read_bytes()); A=json.loads((W/(phase+'.json')).read_bytes()); check(new.isdisjoint(tracked) and edit<=tracked,'types whitelist')
check(all(path(p) not in B['files'] for p in new),'créable préexistant'); check(B['fixed']==A['fixed'],'HEAD/refs/stash/index/staged')
for k,v in B['files'].items():
    check(k in files,'disparition '+k); dirty=k in B['xy']; mod=k in {path(p) for p in edit} and not dirty and B['raw_clean'].get(k,False)
    check(files[k]==v or (mod and stat.S_ISREG(v[0]) and files[k][0]==v[0]),'contenu/mode '+k)
    check(xy.get(k)==B['xy'].get(k) or (mod and xy.get(k)==' M'),'XY '+k)
for k in files.keys()-B['files'].keys(): check(k in {path(p) for p in new} and xy.get(k)=='??' and stat.S_ISREG(files[k][0]),'nouveau '+k)
check(set(xy)<=set(files),'statut sans fichier'); print('CAPTURE INITIALE' if phase=='before' else 'PASS préservation des états comparés')


```

**Portée de la comparaison brute.** `XY` propre ne signifie pas que les octets locaux égalent le blob indexé : avec normalisation LF, une copie CRLF peut apparaître propre. Pour les six chemins modifiables, toute différence brute initiale (hash Git calculé sans filtre) les rend protégés comme un fichier sale. Le script ne compare pas chaque `raw_clean` final à l’initial : ce bit initial détermine l’autorisation, alors que le contenu final est vérifié par `files`. Contrôle destiné à une configuration Git locale de confiance ; inclut les modes fichier mesurés, pas les métadonnées du dépôt Git lui-même. Une configuration supprimant les différences de mode par rapport à l’index n’autorise pas un changement de mode entre captures. Pas de garantie contre la falsification des snapshots privés, du script ou de l’environnement.

**Résultats historiques rapportés par R2, non reproduits pour R2.2 (Linux, dépôts jetables sous /tmp).** Extraction et compilation du code littéral R1 et R2. Reproduction du PASS R1 après disparition des CRLF locaux sur un chemin modifiable déclaré propre. R2 refuse la même mutation. Scénario nominal accepté avec deux stash, index non vide, cli.py MM, liens absolu et relatif et nom contenant un antislash ; seul un fichier autorisé initialement propre et une création autorisée changent. Autres refus observés : mutation de chacune des cibles symboliques, chemin autorisé déjà sale, contenu unstaged MM, changement du blob staged avec worktree restitué, suppression du stash ancien sans changement de tête, chemin non autorisé, symlink pendant à un chemin créable, argument supplémentaire, snapshot manquant, whitelist altérée, renommage indexé, suppression locale. Mutation d’un fichier ignoré indépendant : PASS attendu, explicitement hors garantie. Aucune expérience Git dans SentinelX.

## C.12 Réception : architecture → règles → tests → critères

**Contrôles complémentaires à gitguard (§C.9).** Sous Linux, une seule personne/processus écrivain pendant le travail, aucun écrivain pendant les captures. Pour un fichier régulier, `samestat(lstat_initial,fstat)` vérifie périphérique/inode à l'ouverture ; `lstat` final compare inode et ctime_ns. Aucun contrôle explicite de size/mtime_ns, pas de preuve contre une course hostile. `allowed.jsonl` est comparé aux octets générés depuis les constantes, pas validé par un parseur générique. Le script compare `ls-files --stage -z`, les flags, le patch cached binaire, les refs et les statuts collectés ; il n'exécute pas `--name-status -z` et ne reconstruit aucun hunk. Exiger avant édition : copie de référence indépendante des sources et snapshots en répertoire privé hors dépôt, hash du script extrait et des artefacts confié au reviewer, vérification qu'aucun des six chemins de création n'existe. En sortie : relire mode/objet/XY et contenu de chaque diff autorisé, constater chaque création (un PASS seul autorise zéro création), inclure les non-suivis dans la revue. Échec, statut non supporté ou modifications concurrentes ⇒ NON PROUVÉ, arrêter sans restauration automatique. Aucune preuve de non-push ni de non-écriture temporaire par un simple diff ; le journal des opérations complète la preuve des bornes.

Une ligne = une obligation distincte. Relevé futur : ID, version du contrat, commande ou inspection, référence du cas et du diff, attendu, observé, PASS/FAIL/NON PROUVÉ. Une preuve absente n'est ni FAIL produit ni PASS. Une dérogation DTD se consigne séparément et ne transforme jamais le résultat DTD. Les quatre inventaires fermés sont CASE_ROWS 1–23, ENRICH_CASES E01–E26, VERIFY_CASES V01–V27 et F01–F24 ; les mutations complémentaires ne changent pas ces IDs.

|ID|Exigence|Résultat attendu|Preuve à fournir|PASS si|
|---|---|---|---|---|
| C1 | Contextes et sujets typés | Audit ≠ Sentinel ; port obligatoire uniquement sur PortSubject | Construction des deux contextes, cas host/port et I1–I8 | Chaque construction valide réussit ; chaque contradiction spécifiée est refusée ou dégradée comme prévu |
| C2 | Scopes compacts | Intervalles canoniques, appartenance et inclusion indépendantes | Cas doublons, limites 1/65535, non canonique, chevauchement et grand intervalle ; inspection | Valeurs exactes dont UNKNOWN, sans liste de ports étendue |
| C3 | Pureté compare/enrich | Aucun I/O, statut, recalcul de relation par enrich ou mutation | Espions et inspection des deux fonctions | Zéro appel interdit, mêmes entrées liées ⇒ mêmes dimensions et valeurs |
| C4 | Relation multidimensionnelle | Dix champs exacts suivant le premier cas vrai | CASE_ROWS 1–23, gardes 1–18, permutation et contrôle IDs uniques | Chaque tuple littéral concorde et chaque branche est exercée |
| C5 | Direction et D-10 | Projection exclusivement issue de technique_relation | Cinq valeurs de technique_relation, variation tool_version et state | Quatre sorties attendues, aucun effet de la version ou de l'état sur compare |
| C6 | Cinq cas VERIFY de V2.1 | Scope réduit, downgrade, upgrade, protocole différent et contexte inconnu donnent les sorties définies | V18/V04/V01, CASE_ROWS 3, V08/V09 ; mutation protocole sur le contrôle | Verdict et relation ou absence de relation exacts ; aucun autre port affecté |
| C7 | D-07 et priorités | D07 sur upgrade attesté ; downgrade jamais éligible, même avec QUALITY_C27 | V01–V06 et V27, assertions sur ensembles | Aucun VERIFIED ni perte d'un motif face au verdict prioritaire |
| C8 | Courant brut visible | Un conflit à rang égal conserve B sans cacher l'observation courante | E11/E24 puis contrôle même technique OPEN→CLOSED | Les deux origines et les deux valeurs attendues restent distinguables |
| C9 | Preuve spécifique au contrôle | Clé, requête active, chaîne, émission et ordre attestés ; inclusion entière | V01–V27, douze prédicats et mutations séparées de chaque champ historique et courant | Vecteur, première défaillance, provenance, relation, preuve, verdict et ensemble complet des motifs exacts ; aucune auto-attestation |
| C10 | Un raw par invocation | Pas de deuxième exécution ; même résultat pour Findings et contexte | Compteur fake TCP/UDP/OS/discovery et espion d'identité | Un appel par sous-run tenté, zéro pour non tenté ; même objet consommé |
| C11 | Certification à plusieurs niveaux | Terminaison, présence, couverture par cible/globale, port explicite séparés | F01–F17, F22–F24, mutations args/services et extrareasons/@ports complet | Tous les tuples concordent ; aucune attribution individuelle par agrégat |
| C12 | Erreurs et cancellation | FAILED/TIMEOUT/INCOMPLETE/CANCELLED distincts ; interruption propagée | Injecter erreur de lancement, rc, timeout, XML cassé, ScanInterrupted ; régression arrêt | Aucun raw fabriqué ni succès vide ; exception publique inchangée |
| C13 | UDP | Texte exact §C.8, aucune couverture certifiée | Deux sites de fin, XML nominal/invalide et erreur | Texte identique aux deux sites, pas de COMPLETE ni modification des Findings |
| C14 | Fixtures hôte et validité XML | F18/F19 deux sous-runs ; F20/F21 discovery seule ; variants OS positif/échec ; distinction validation et interprétation | Inventaire F01–F24, fiche XML par fixture et rejeu avec F01 | Attendus locaux et sous-runs exacts ; résultats DTD et limites traités selon C23 |
| C15 | Immutabilité et identité | Clone non reconnu, deux émissions égales coexistent ; snapshot isolé | Mutations des entrées et collections imbriquées après gel, deux snapshots successifs, lookup clone | Aucun état ancien altéré ; seul l'objet attesté résout la liaison |
| C16 | Compatibilité A1 et publique | Signatures/retours scanners conservés ; pas de modification A1 ; Windows V1 par fonction | Régressions ciblées, inspection des signatures et test Windows mocké sans POSIX | Résultats ciblés conformes, validation native non faite signalée ; aucune revendication native fondée sur mock |
| C17 | Aucun effet de persistance | Finding, pipeline, SQLite et scan_outcomes intacts | Inspection du diff entier, fonctions pures, protection des chemins | Aucune écriture ni API, table ou migration nouvelle |
| C18 | L2 préservé | cli.py et les autres modifications initiales restent identiques | Manifestes avant/après incluant modes, octets bruts, XY ; vérification indépendante | Aucune exception additive ; tous les chemins initialement sales préservés |
| C19 | Intégrité du dépôt | Index logique/patch staged, refs, stash et chemins protégés inchangés | Sorties du script §C.9, manifestes et revue des six diffs permis | Captures de confiance conformes et changements tous expliqués |
| C20 | Aucun scan réel ni élévation | Seulement fakes pour les opérations actives | Inspection des points d'injection et journal ciblé isolé | Aucun chemin de test ne lance de scan ni demande sudo/setcap/activation de privilèges |
| C21 | Branche, commit, handoff et sources | HEAD et branche conservés ; aucun commit/push ; documents préexistants préservés | Captures, journal des opérations et inventaire des nouveaux chemins | États aux bornes identiques hors whitelist ; journal compatible, pas de preuve d'absence de push déduite du seul Git local |
| C22 | Consolidation port-specific | Reçu authentique, as_of et value_from distincts, projection_changed exact | E01–E26 et substitution d'un handle d'hôte | Pour tout succès champs attendus, pour toute incohérence refus sans reçu ; aucun effet VERIFY |
| C23 | DTD et limites de certification | Validation DTD distincte du test structurel et des compteurs métier | DTD/outil identifiés, résultats nominaux et rejets prévus, F07/F23 et mutations | Preuve DTD réelle conforme et distinction global/local démontrée ; sinon volet DTD NON PROUVÉ, exception propriétaire documentée si accordée |
| C24 | Statut VERIFY réel protégé | status_effect=NONE pour tout retour ; aucun garde nouveau dans cli.py | Tous VERIFY_CASES, régression tests/test_verify.py inchangée, comparaison brute cli.py | Zéro écriture de statut et aucun changement du CLI, même sur éligibilité technique |
| C25 | Créations strictes et présence | Six chemins absents avant ; six livrables ordinaires présents après, seul le handoff est nouveau sous agent-exchange | Contrôle distinct d'existence, du type et du contenu attendu, revue de la whitelist | Les six existent réellement, aucun autre chemin créé dans le périmètre contrôlé |

Commande ciblée (future, jamais pendant cette revue) :

```bash
set -euo pipefail
umask 022
REPO=/home/anonymous/sentinelX
H=$(mktemp -d "${TMPDIR:-/tmp}/sentinelx-l3-home.XXXXXXXX") \
  || { echo "ARRET: HOME temporaire impossible" >&2; exit 1; }
trap 'rm -rf -- "$H"' EXIT
cd "$REPO" \
  || { echo "ARRET: dépôt introuvable" >&2; exit 1; }
HOME="$H" XDG_CACHE_HOME="$H/.cache" XDG_CONFIG_HOME="$H/.config" \
  ./venv/bin/python -m pytest --tb=short -q -p no:cacheprovider \
    tests/test_scan_context.py \
    tests/test_scan_comparability.py \
    tests/test_tcp_scan.py \
    tests/test_udp_scan.py \
    tests/test_device_fingerprint.py \
    tests/test_sentinel_manager.py \
    tests/test_sentinel_baseline_reliability.py \
    tests/test_sentinel_presentation.py \
    tests/test_sentinel_stop_during_scan.py \
    tests/test_platform_runtime.py \
    tests/test_process_control.py \
    tests/test_storage_paths.py \
    tests/test_database_paths.py \
    tests/test_dependencies.py \
    tests/test_cli_doctor.py \
    tests/test_verify.py
```

Tests de `tests/test_verify.py` historiques également à exécuter en régression ciblée, sans modifier ce fichier. Tous les nouveaux tests de VERIFY vont dans test_scan_comparability. Pas de suite générale. Ne pas affaiblir les tests existants pour passer.

## D. Choix soumis au propriétaire et conditions d’arrêt

**Avant de figer le mandat :** approuver ou refuser les lignes « Oui » de la matrice B. Cela comprend le retrait du garde CLI et des nouvelles assertions CLI, les chemins protégés, la certification sans attribution agrégée, les scopes effectifs pour compare et demandés pour VERIFY, la projection d'invocation, les types/liaisons d'identité en mémoire et le refus sur preuve manquante. Accepter explicitement la distinction absence de résultat OS / non tenté, l'absence de certificat hors TCP et le traitement local d'une sortie partielle. Approuver la substitution de preuve Git, la matrice individuelle et dire si l'absence d'outil/DTD officielle autorise une réception avec réserve ou impose d'attendre une validation équipée. Si une option est refusée, la divergence avec 3.2 reste ouverte et le texte doit être révisé ; pas de sélection implicite par l'implémenteur.

Fixer ensuite l'empreinte documentaire applicable, désigner l'implémenteur et un contre-auditeur indépendant, renouveler le préflight et donner une autorisation distincte. La suite globale TOOL-01 ne doit être lancée qu'une fois, à la fin de tous les lots prévus. C26–C28 peuvent rester ouvertes pour le seul mandat technique à effet NONE si le propriétaire l'accepte expressément.

- C26 : en l’absence de précédent fourni et avec contrôle courant attesté, preuve courante possible, cycle de vie indécidé. Options propriétaire : non concluant avant L4 ; déviation explicite autorisant la fermeture ; ou source existante identifiée et validée. Aucune n’autorise ici une modification de cli.py. Pour toute intégration : nouvelle révision et preuve structurelle effectivement exécutée obligatoires.
- C27 : seule C est spécifiée techniquement (qualité conflictuelle, aucune dominance). A/B, préférences pour un côté, sont non spécifiées. Aucun basculement par option.
- C28 : le cas ciblé techniquement valide CONNECT→SYN reste réservé (V2.1, section 15.A, point 6) ; D-07 suffit déjà pour interdire VERIFIED automatique.
- Arrêter si le besoin exige une persistance, un changement de Finding, du CLI, de scan_outcomes, de privilèges ou du périmètre ; si un résultat fourni manque de provenance, refuser l’éligibilité ; si le contrôle Git échoue ou une écriture entrerait en conflit avec L2, signaler NON PROUVÉ. Un test cassé ne justifie pas un assouplissement de l’oracle. Ni scan réel ni écriture en base. L3 et la validation Windows native n’ont pas démarré.

**Limite de revue :** les matrices sont des obligations de test, pas des résultats d’exécution du produit. Aucun résultat de DTD externe, de test Windows ou de comparaison sur trafic réel n’est revendiqué.
