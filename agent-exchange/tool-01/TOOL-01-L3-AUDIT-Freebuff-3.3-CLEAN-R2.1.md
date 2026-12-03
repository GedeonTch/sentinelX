# SentinelX — TOOL-01 L3 — Correction architecturale 3.3-CLEAN-R2.1

Proposition pour revue finale du propriétaire. Seules les sections C et D ci-dessous prescrivent le futur travail. Aucun changement de statut, de persistance ou de code ne résulte de cette livraison. Source R2 vérifiée avant révision : `cfe94f95f85b56fa43966499af380a157c761362c0bd87c881ccbd0f054e965c` (80 411 octets, 787 lignes), non modifiée. Source R1 vérifiée : `be5d4d6c4053e83a19a7f99d3891beea7f90ec329d18a0039336e805ee082c9a`. Source CLEAN : `bfae4a013c8ebd093f1f3051c3abf4870384d20fce17a9a84499efac9b14a7a6`. Les autres empreintes annoncées ont été retrouvées à l’identique. R2 n'annonce pas sa propre empreinte ; R2.1 consigne la sienne dans son rapport de livraison.

## Historique documentaire (citations de CLEAN, renvois et numéros historiques uniquement)


### 0.3 Défauts corrigés par rapport à la 3.3

Ces huit défauts ont motivé la reconstruction. Chacun est corrigé par une section normative unique, pas par une phrase d'intention.

| # | Défaut de la 3.3 | Correction en 3.3-CLEAN | Section |
|---|---|---|---|
| **A** | `hash_untracked.py` fourni mais fragile : chemin absent non traité, contrôle de course implicite, hypothèses non écrites | script complet réécrit : `lstat` explicite, `open(O_NOFOLLOW)` + `fstat` comparés par `samestat`, relecture de `st_ino`/`st_ctime_ns` après lecture (aucun contrôle `size`/`mtime_ns`), refus des chemins absolus ou `..`, refus des entrées vides, NUL final obligatoire, répertoire agrégé refusé, limites de concurrence écrites ; contrôle CRLF conservé par comparaison des octets bruts (`hash-object --no-filters`) avec le blob indexé | §C.9 |
| **B** | whitelist `check_manifest.py` « un chemin UTF-8 par ligne » : incapable de représenter tous les noms de fichiers, tolérances silencieuses | whitelist JSON Lines `{"path_b64": …}` (même encodage que le manifeste) ; validation stricte des clés, du base64 canonique, des types, des doublons ; aucun PASS partiel | §C.9 |
| **C** | `parse_porcelain_z()` : deux boucles fusionnées, curseur incohérent, fragments non exécutables | une fonction, un curseur, une boucle, NUL explicite, `XY<space><path>` validé, second champ consommé pour `R`/`C`, refus de `D` en X et en Y, source et destination dans le message | §C.9 |
| **D** | contrôles Git concurrents (snapshot initial vs final), extensions et formats divergents (`.tsv` attendu `.jsonl`) | **une** procédure de capture paramétrée par phase (`before`/`after`), noms et formats identiques, puis **une** vérification qui évalue les huit propriétés | §C.9 |
| **E** | `cli.py` : règles dispersées, preuve structurelle présentée comme preuve fonctionnelle | règle par défaut unique : byte-identique ; protocole d'insertions pures **conditionnel** et explicitement non applicable par défaut ; portée de la preuve écrite | §C.9, §C.12 (C24) |
| **F** | commande de tests : deux constructions `HOME`/`bash -c` fusionnées | une seule commande, un seul `HOME` temporaire, aucune `bash -c`, aucun test dupliqué, `tests/test_verify.py` exclu par défaut | §C.12 |
| **G** | inventaires divergents (18 ou 24 fixtures, `ENRICH_CASES` 1..10 ou 1..14, V1..V10 ou V1..V17) et références croisées fausses | une seule source par inventaire, valeurs uniques et vérifiables : `CASE_ROWS` 1..23, `ENRICH_CASES` E01..E26, `VERIFY_CASES` V01..V24, 24 fixtures nommées `F01`–`F24`, critères d'acceptation C1–C25 (C26–C28 réservés au propriétaire, §D), verdicts d'éligibilité `NOT_ELIGIBLE` / `OWNER_DECISION_REQUIRED` / `ELIGIBLE` | §C.4.4, §C.4.6, §C.6, §C.7.3, §C.12 |
| **H** | fragments de versions antérieures conservés comme prescriptions | audit séparé de la norme ; une seule version de chaque tableau ; numérotation stable ; critères indépendants de toute décision non tranchée | tout le document, contrôles §G |

### 0.4 État mesuré des fichiers de référence

| Élément | Valeur mesurée |
|---|---|
| `TOOL-01-L3-AUDIT-Freebuff.md` (révision 3.3, source de cette reconstruction) | SHA-256 `f60d84b546c53630c9f8b73b0094bc29b6813e2163fa5bda37f38474263bb842`, 119 698 octets, 1 414 lignes, **non modifié** |
| `TOOL-01-L3-IMPLEMENTATION-PLAN.md` | SHA-256 `55d1810968de7d4061edea9515ad3d348397ceb834078ee08b1690a25b48a4a4`, 81 984 octets, 814 lignes, **non modifié** |
| `TOOL-01-ARCHITECTURE-PROPOSAL-V2.1.md` | SHA-256 `27105adbdfb782935a8d59cce91882f1b426620cbe5cb29ece1dfb02d29bda5a`, 52 831 octets, 594 lignes, **non modifié** |
| Présent document | révision 3.3-CLEAN-R2.1 ; empreinte, lignes et octets mesurés après écriture et consignés dans le rapport de livraison R2.1 |
| Statut Git de `agent-exchange/` | non suivi (`?? agent-exchange/`), inchangé |
| Décisions D-01 à D-12 | lues dans `TOOL-01-L2-IMPLEMENTATION-PLAN.md` §1 ; non rouvertes |

## 1. Audit du plan L3 présent sur disque (N1–N16)

Constats conservés de la revue précédente. Un constat n'est retenu que s'il est **techniquement démontrable dans le document audité**. La colonne « Emplacement » renvoie aux sections **du plan audité**, pas à ce document.

| # | Constat | Emplacement (plan audité) | Réserve |
|---|---|---|---|
| N1 | Contradiction de périmètre : `cli.py` listé « à modifier » (40–80 lignes) alors que la section 6.4 affirme « CLI réel L3 non modifié » et que 4.3 exclut toute règle VERIFY nouvelle | 4.2, 4.4, 6.4, 11 | B8 |
| N2 | Le garde VERIFY « D-07 » est présenté comme intégré au CLI alors qu'en L3 `previous is None` : la relation vaut `PREVIOUS_UNKNOWN`, jamais `CURRENT_UPGRADE`. Le garde serait **inatteignable** | 2.1, 4.2, 6.4 | B1, B8 |
| N3 | Cellules `technique` non résolues (`T`, `S`, `C`) aux lignes 2, 4–8, 14–18 de la table de comparaison | 6.2.2 | B3 |
| N4 | Colonne couverture `TRUE/TRUE` aux lignes 6 et 7, alors que la règle énoncée impose `FALSE` hors périmètre ou scopes disjoints | 6.2.2 | B3 |
| N5 | Lignes 14–18 recouvrantes : la garde 16 ajoute une validité locale absente du discriminant de la ligne 17 | 6.2.2 | B2, B3 |
| N6 | Table d'`enrich` : lignes 3 et 9 produisent la même raison ; conditions de `reason` et de `dominance` mélangées | 6.2.5 | B3 |
| N7 | `projection_changed` non défini lorsque l'état courant n'est pas exploitable (`NOT_OBSERVED`, `UNAVAILABLE`) | 6.2.5 | B1, B3 |
| N8 | Conditions de clôture VERIFY qualitatives, sans prédicat, code de raison ni ordre : non falsifiables | 2.1 | B1 |
| N9 | `ObservationOrigin` duplique `state`, `completeness`, `scope_signature` déjà portés par `PortObservation` | 6.1 | B4 |
| N10 | `ObservationRelation` **supprime** `target_match` et `protocol_match` de V2.1 §4.2 sans documenter l'écart | 6.2.1 | conformité |
| N11 | `CoverageValue` (enum) s'écarte du `bool \| UNKNOWN` de V2.1 §7.2 sans justification écrite | 6.2.1 | B3, conformité |
| N12 | Certification de complétude énoncée au niveau « scope global » : faux en multi-cibles, `numservices` étant une valeur de run | 6.3 | B5 |
| N13 | `C26`, `C27`, `C28` figurent parmi les **critères d'acceptation** : critères non démontrables par l'implémenteur | 9 | §D |
| N14 | `C28` présentée comme proposition nouvelle alors que V2.1 §15.A.6 réserve déjà cet arbitrage | 2.1, 9 | B11 |
| N15 | Validation des fixtures XML conditionnée à un validateur DTD externe, sans repli hors ligne déterministe | 8.1 | B5 |
| N16 | Snapshot Git écrit sous `/tmp/opencode/...` : répertoire d'un autre agent, non neutre | 8.4 | B9 |

**Conclusion (§1).** Le plan présent traite correctement B6, B10, B12 et partiellement B7/B9 ; il ne résout pas de façon vérifiable B1 (N8), B3 (N3, N4, N6, N7), B4 (N9), B5 (N12, N15), B8 (N1, N2), et crée deux défauts de cohérence globale (N13, N14). Ces constats restent valides et sont traités dans §C.

---

## 2. Audit de la proposition 3.2 (supersédée)

Défauts trouvés lors de la revue de la proposition 3.2. Chacun est corrigé dans la section indiquée ; **aucun n'est corrigé par une simple phrase d'intention** : chaque correction est portée par une règle, une table, un cas de test et un critère. La colonne « Correction » renvoie à la présente révision.

| # | Défaut de la 3.2 | Correction exacte en 3.3-CLEAN | Section |
|---|---|---|---|
| R1 | **Contradiction VERIFY** : les 8 vérifications pouvaient toutes réussir avec `reason == R_PREVIOUS_UNKNOWN`, alors que d'autres passages exigeaient l'inconclusion, et les tests exigeaient `NOT_PROVEN` | deux dimensions indépendantes : `evidence_assessment` (12 vérifications intrinsèques) et `status_eligibility` (règle applicable). `previous=None` ⇒ preuve `PROVEN`, éligibilité `OWNER_DECISION_REQUIRED` | §C.6 |
| R2 | `enriched` était une entrée de la fonction de décision | paramètre supprimé : `enriched.state` ne peut plus être lu comme preuve | §C.6 |
| R3 | Aucune vérification de l'appartenance de l'observation à la session, à la cible, au protocole et au port du Finding | 12 vérifications, dont session, contexte d'origine, cible, protocole, port, scope demandé | §C.6 |
| R4 | `relation` fournie par l'appelant, supposée correcte par son type | relation **recalculée** par `compare()` ; si fournie, elle doit être égale au recalcul, sinon `ValueError` | §C.6 |
| R5 | Étape 5 de `compare` effaçait les deux couvertures quand un seul scope était invalide | chaque couverture est calculée par `in()` sur sa propre signature ; seule la relation de scope est `UNKNOWN` | §C.4.3 |
| R6 | « 16 gardes mutuellement exclusives » alors que 6 et 7 se recouvraient | garde 7 exclut explicitement `DISJOINT` ; disjonction et exhaustivité démontrées | §C.4.3 |
| R7 | `S(…)` calculé entre protocoles différents (étape 3) | `scope_relation = UNKNOWN` dès que cible ou protocole diffèrent | §C.4.3 |
| R8 | `EQUAL_SAME_STATE` retourné pour un état courant non adoptable et différent | nouvelle raison `EQUAL_CURRENT_NOT_PROVEN` ; `EQUAL_SAME_STATE` réservé à une égalité réelle ; `STATE_CONFLICT` à deux états adoptables différents | §C.4.5, §C.4.6 |
| R9 | `source=CONFLICT` produit par `NOT_COMPARABLE`, `UNKNOWN` et `INSUFFICIENT` | trois provenances distinctes : `PREVIOUS` (conservation), `UNKNOWN` (rien à conserver), `CONFLICT` (divergence prouvée seulement) | §C.4.5 |
| R10 | `protocol` limité à `tcp`/`udp` alors que OS/discovery sont dans le périmètre | `protocol: PortProtocol \| None`, invariant `OS`/`DISCOVERY` ⇒ `None`, aucun port artificiel | §C.3.3 |
| R11 | Duplication `requested_scope`/`effective_scope`/`scope_signature`/`technique` non arbitrée | table de source de vérité, copie dénormalisée assumée, invariant vérifiable, comportement en cas de divergence | §C.3.4 |
| R12 | `C27` : trois politiques annoncées, une seule procédure normative, variantes présentées comme « déjà implémentées » | une seule procédure normative (C) ; A/B décrites comme variantes non spécifiées, exigeant décision + révision documentaire | §C.4.5, §D |
| R13 | XML : `scaninfo` « unique » et équivalence `_check_tcp_xml` ⇔ `coverage_certified` affirmées sans vérification du code réel | comportement réel de `_check_tcp_xml` décrit exactement ; cohérence croisée limitée à une **implication** sur une famille de fixtures restreinte | §C.7.1, §C.7.3 |
| R14 | Git : `hash_untracked.py` invoqué mais non fourni ; TSV non échappé ; `/tmp` fixe | scripts complets fournis, manifeste JSON + base64, `mktemp -d` unique avec arrêt sur échec | §C.9 |

**Verdict (§2).** La 3.2 était une meilleure base que le plan présent sur disque, mais violait le critère « aucune contradiction connue entre VERIFY, `compare()` et `enrich()` ». Les corrections ci-dessus sont conservées dans la présente révision.

---

## 3. Registre B1–B12

| Réserve | Statut en 3.3-CLEAN | Section |
|---|---|---|
| **B1 — VERIFY et `enrich()`** | **Corrigé** : preuve et éligibilité séparées ; 12 vérifications intrinsèques ; `enriched` hors signature ; `status_effect = NONE` constant ; statut réel jamais modifié | §C.6 |
| **B2 — dominance et complétude** | **Corrigé techniquement**, politique **soumise** : trois axes indépendants ; conflit = `R_COMPLETENESS_CONFLICT` + dominance `UNKNOWN` ; résolution non décidée (C27) | §C.4, §D |
| **B3 — tables de vérité** | **Corrigé** : procédure à 16 étapes disjointes et exhaustives, fonctions totales, 19 cas littéraux, 14 cas d'`enrich`, une raison par chemin | §C.4 |
| **B4 — hôte / port** | **Corrigé** : `HostObservation` / `PortObservation` distinctes, sujet typé, aucun port sentinelle, OS/discovery sans protocole de port | §C.3.3 |
| **B5 — complétude TCP et XML** | **Corrigé** : `process_finished` ≠ `coverage_certified`, comptabilité **par hôte**, `<extraports>` non attribuable, absence de `<port>` jamais `CLOSED`, vérificateur structurel hors ligne | §C.7 |
| **B6 — whitelist Git** | **Corrigé** : chemins exacts, aucun préfixe, handoff seul fichier créable sous `agent-exchange/`, contrôle à trois sources | §C.9 |
| **B7 — suppressions et renommages** | **Corrigé** : parseur `-z` fourni et testé, X **et** Y, consommation des deux noms, `D` rejeté dans les deux colonnes | §C.9 |
| **B8 — hunks L2 dans `cli.py`** | **Corrigé** : preuve principale = `cli.py` byte-identique ; protocole d'insertions pures fourni pour le seul cas conditionnel `D.C26 = B` | §C.9 |
| **B9 — staging** | **Corrigé** : snapshot avant, patchs et `--name-status -z` comparés octet à octet, aucune opération d'index | §C.9 |
| **B10 — message UDP** | **Corrigé** : constante unique, deux sites d'appel, égalité stricte, test négatif d'absence de revendication | §C.8 |
| **B11 — D-07 et C26** | **Corrigé** : D-07 limitée à la transition automatique CONNECT→SYN ; restriction générale isolée en C26 (proposition) ; C28 requalifiée en arbitrage déjà réservé | §D |
| **B12 — Windows** | **Corrigé** : Windows reste V1 (D-08) ; validation réelle différée, sans exclusion produit | §C.8, §C.2.3 |

---


---

# C. Spécification R2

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
TargetCoverage: couple présence × certification et motifs (§C.7)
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
  protocol: PortProtocol | None         # None ⇔ technique ∈ {OS, DISCOVERY}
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
  target_coverage: TargetCoverage
  os_outcome: OsOutcome                # MATCHED / NO_MATCH / NOT_ATTEMPTED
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

La 3.2 portait la même information dans le contexte et dans `ObservationOrigin` sans dire laquelle fait foi. Arbitrage explicite :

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
  previous: ObservationHandle | None                 # optionnel
  current: ObservationHandle
  diagnostic_subjects: tuple[TargetSubject, ...] = ()# paire à deux sujets pour DIAGNOSTIC de mismatch ; jamais consolidable
```

Deux émissions égales en valeur ont deux handles distincts ; le producteur garde le lien handle→objet.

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

`target_match` et `protocol_match` sont restaurés (N10) ; ils sont tri-état (`MatchValue`) pour exprimer l'absence de précédent.


### C.4.2 Fonctions totales

Toute cellule de la procédure est soit une constante de l'enum, soit l'application de l'une de ces fonctions totales.

- `G(prev, cur) -> MatchValue` : `TRUE` si `prev.origin.subject.target == cur.origin.subject.target`, sinon `FALSE`.
- `P(prev, cur) -> MatchValue` : `TRUE` si protocoles égaux, sinon `FALSE`. Jamais `UNKNOWN` (le protocole est un champ obligatoire du sujet port).
- `in(obs) -> CoverageValue` : `TRUE` si `obs.origin.scope_signature` est valide et contient `subject_port` ; `FALSE` si elle est valide et l'exclut ; `UNKNOWN` si la signature est absente ou non canonique. **Calculée séparément pour chaque observation**, jamais couplée à celle de l'autre côté.
- `S(prev, cur) -> ScopeRelation` : `UNKNOWN` si l'une des deux signatures est invalide ; sinon `EQUAL`, `CURRENT_SUBSET` (strict), `PREVIOUS_SUBSET` (strict), `DISJOINT` (intersection vide), `OVERLAP`.
- `T(prev_tech, cur_tech, protocol) -> TechniqueRelation` : `UNKNOWN` si l'une vaut `UNKNOWN` ; `INCOMPATIBLE` si une technique connue est inapplicable au protocole ; `SAME` si identiques et applicables ; `CURRENT_UPGRADE` si `TCP_CONNECT → TCP_SYN` sur `TCP` ; `CURRENT_DOWNGRADE` si `TCP_SYN → TCP_CONNECT` sur `TCP` ; `INCOMPATIBLE` sinon (dont toute technique non applicable au protocole).
- `C(prev_compl, cur_compl) -> CompletenessRelation` : `UNKNOWN` si l'une vaut `UNKNOWN` ; `BOTH_COMPLETE` si les deux `COMPLETE` ; `PREVIOUS_INCOMPLETE`, `CURRENT_INCOMPLETE`, `BOTH_INCOMPLETE` sinon. `FAILED`, `TIMEOUT`, `CANCELLED`, `INCOMPLETE` sont tous « non complets » pour la relation ; la cause reste dans le contexte, jamais écrasée.

Ces six fonctions sont **totales** : elles ne lèvent pas et ne renvoient jamais une valeur hors enum. C'est ce qui garantit qu'aucune cellule de la table suivante n'est « non résolue » (N3).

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

`enrich(pair: ObservationPair, relation: BoundRelation, prior: PreviousConsolidatedState | None) -> EnrichedState`

Le seul émetteur de `PreviousConsolidatedState` est la consolidation précédente ayant effectivement rendu un état concret. Le reçu immuable contient le jeton de chaîne, le sujet canonique, `as_of` (handle courant de cette étape) et `value_from` (handle de l’observation explicite dont vient la valeur). La valeur est dérivée de `value_from.state`, jamais fournie en parallèle. Conserver une valeur reporte son origine, pas son ancien `as_of`. La première consolidation monte la chaîne avec un reçu issu d’une observation explicite ; aucun état initial externe sans reçu. Le producteur de la paire vérifie l’appartenance à l’historique de la chaîne, sauf pour une comparaison diagnostique explicitement marquée. Un handle ne se rattache pas de lui-même à un Finding.

Avant toute lecture de dominance : vérifier `relation.pair is pair` (donc mêmes handles dans le même ordre et même contexte producteur) ; vérifier que les handles proviennent de la chaîne, que cible/protocole/port sont identiques si précédent présent ; si reçu fourni, exiger un précédent, même chaîne, même sujet et `prior.as_of is pair.previous`, `value_from` authentique/adoptable du même sujet dans cette chaîne. Une entrée diagnostique ou une incohérence lève `ValueError` sans résultat ni reçu. Test espion : zéro appel à compare depuis enrich. Une relation construite à la main n’est pas une entrée supportée.

**Structures de consolidation (champs exacts).**

```text
PreviousConsolidatedState (frozen)          # le « reçu »
  chain_token: ChainToken
  subject: HostSubject | PortSubject         # sujet canonique
  as_of: ObservationHandle                   # handle courant de cette étape
  value_from: ObservationHandle              # handle de l'observation explicite dont vient la valeur
                                             # (value = value_from.state, jamais fournie en parallèle)

EnrichedState (frozen)
  pair: ObservationPair
  relation: BoundRelation
  value: ObservedPortState | None
  value_origin: ObservationHandle | None     # origine exacte de la valeur retenue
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

`adoptable(h)` exige ATTRIBUTED, origine EXPLICIT_PORT_ELEMENT et état OPEN/CLOSED/FILTERED/OPEN_OR_FILTERED. Soit B le handle de valeur de départ : `prior.value_from` si reçu, sinon précédent si adoptable, sinon aucun. Le résultat contient la paire et la relation, l’origine exacte de valeur (ou None), le motif, et le reçu suivant ancré sur current si la valeur existe. Exposer séparément `observed_disagreement` vrai ssi les deux observations adoptables ont des états différents, même si la qualité ou une dominance décide du motif principal. Le conserver aussi lorsque l’état consolidé et le précédent brut diffèrent. `projection_changed` compare la **projection produite** au résultat à la valeur **du reçu entrant** (None en son absence), pas à B ni au handle, et ne détecte pas une transition d'état du port : None→OPEN est True même si OPEN vient du précédent. `source` = CURRENT pour adoption, PREVIOUS pour conservation d’une valeur existante ou reprise du précédent, UNKNOWN si aucune valeur ; CONFLICT signifie conservation de B avec désaccord de valeur à rang égal. Un motif de qualité seul ne donne pas source CONFLICT.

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

Évaluer tous les contrôles courants et les deux liaisons disponibles indépendamment. Blockers de preuve : ensemble des ClosureCheck échoués ; ajouter `CUR:<cause>` ou `HIST:<cause>` par composant de liaison invalide. `<cause>` nomme le composant fautif (Finding, session, context, observation, request, ref, issuer, subject, order, completeness). Un reçu non reconnu implique issuer ; ne pas imputer ses champs non attestés à une relation. Les causes indépendamment établies s’accumulent. Les oracles de provenance ci-dessous substituent un composant à la fois à un reçu de référence ; les échecs de composant ne rendent pas rétroactivement l’émetteur inconnu.

Comparer seulement si les deux liaisons sont valides, les sujets port bien formés et identiques. Les blockers relationnels sont calculés indépendamment du verdict : `DOWN` si downgrade, `D07` si upgrade établi ; `QUALITY_C27` si raison R_COMPLETENESS_CONFLICT ; `REL:<reason>` pour une relation autre que COMPARABLE ; `LOCAL` si l’une des observations n’est pas adoptable. Une relation valide pour clôture exige COMPARABLE, target/protocol TRUE, deux memberships TRUE, scope non UNKNOWN/non DISJOINT, BOTH_COMPLETE, deux états explicites exploitables, technique SAME/UPGRADE/DOWNGRADE. Une relation dont les champs ne proviennent pas de compare n’est pas une entrée. Ces motifs n’autorisent jamais une transition.

**Comparabilité structurelle ≠ éligibilité technique à la clôture.** La comparabilité structurelle est la valeur `compatibility` (et les dimensions associées) produite par `compare()` ; l’éligibilité est le verdict du tableau de priorité ci-dessous. Une relation `COMPARABLE` n’est jamais suffisante à elle seule pour l’éligibilité. Un downgrade (`CURRENT_DOWNGRADE`, ex. V04) reste `NOT_ELIGIBLE` quelle que soit la comparabilité ; `C27` / `QUALITY_C27` qualifie la **consolidation** seulement et ne rend jamais un downgrade éligible. Les blockers s’accumulent (jamais de court-circuit) et `status_effect=NONE` pour chaque retour.

|Priorité (première applicable)|Verdict|
|---|---|
|1. Preuve courante non établie ou liaison invalide (courante ou antérieure fournie)|NOT_ELIGIBLE ; pas de C26/C28|
|2. Aucun précédent fourni, preuve courante attestée, aucun défaut technique connu du courant|OWNER_DECISION_REQUIRED + C26 ; absence seule, pas une relation déjà jugée insuffisante|
|3. Précédent présent : downgrade, relation non valide, scope inconnu/disjoint, ou preuve locale précédente insuffisante|NOT_ELIGIBLE ; conserver tous les motifs, y compris QUALITY_C27 ; C27 porte sur la consolidation seulement|
|4. Relation valide CONNECT→SYN|OWNER_DECISION_REQUIRED + C28 ; D07 interdit toujours VERIFIED automatique|
|5. Relation valide SAME|ELIGIBLE techniquement|

`status_effect=NONE` pour chaque retour. `VerifyAssessment` expose clé, observation, reçu testé, tuple des 12 contrôles, première défaillance intrinsèque ou None, raisons de provenance distinctes, relation si calculée, evidence_assessment, éligibilité et ensemble de blockers. Une preuve PROVEN est une preuve **courante pour le Finding** ; elle peut coexister avec HIST invalide. Un état explicite non rattaché au contrôle ne l’est pas. Aucune donnée enrichie n’entre dans cette fonction.

**Structures de provenance VERIFY (champs exacts).** Mêmes règles : frozen, handles opaques, aucune identité déclarative choisie par l’appelant.

```text
CurrentControlEntry (frozen)
  request: ControlRequest          # instance opaque de requête, créée AVANT le contrôle, distincte même pour deux contrôles du même Finding
  key: ControlKey                  # session, id du Finding, adresse, protocole optionnel, port optionnel
  context: ScanContextBase
  handle: ObservationHandle
  observation: HostObservation | PortObservation
  receipt: ProducerReceipt         # reçu immuable publié par la frontière de confiance à l'achèvement de CET appel

HistoryEntry (frozen)              # reçu historique distinct, enregistré à la production conjointe du Finding et de son observation
  key: ControlKey
  session_id: str
  context: ScanContextBase
  subject: HostSubject | PortSubject
  handle: ObservationHandle
  position: int                    # position antérieure à la requête courante dans cette chaîne

ProducerSnapshot (frozen)          # fourni par la frontière de confiance, JAMAIS choisi par le demandeur
  receipts: Mapping[ref, ProducerReceipt]
  requests: Mapping[ref, ControlRequest]
  contexts: Mapping[ref, ScanContextBase]
  observations: Mapping[ref, ObservationHandle]
  # doit retrouver PAR IDENTITÉ : le reçu, l'exacte requête active, le contexte et l'observation émise ;
  # vérifier aussi clé et sujet. Un clone aux mêmes valeurs ou une table fournie par le demandeur ne prouve rien.

VerifyAssessment (frozen)
  key: ControlKey
  observation: HostObservation | PortObservation | None
  receipt_tested: ProducerReceipt | None
  checks: tuple[bool, ...]                     # les 12 contrôles, dans l'ordre, sans court-circuit de collecte
  first_failure: int | None                    # première défaillance intrinsèque
  provenance_reasons: tuple[str, ...]          # CUR:<cause> / HIST:<cause>, causes accumulées
  relation: BoundRelation | None               # si calculée
  evidence_assessment: PROVEN | NOT_PROVEN
  eligibility: NOT_ELIGIBLE | OWNER_DECISION_REQUIRED | ELIGIBLE
  blockers: frozenset[str]                     # CUR/HIST/DOWN/D07/QUALITY_C27/REL/LOCAL accumulés
  status_effect: Literal[NONE] = NONE          # constant
```

### VERIFY_CASES — oracles d’intégration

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

Ce comportement est **lu dans le code**, pas exécuté : aucune validation XML réelle n'a été réalisée par cette mission (limite de revue, §D).


### C.7.2 Certification d'un run par cible

```text
certify_tcp_run(raw: RawNmapResult,
                requested_scope: str,
                requested_targets: tuple[str, ...]) -> RunCertificate
```

```text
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
4. Pour chaque cible `UP` : `n_port_explicites(tcp) + Σ(extraports/@count) == numservices` **et** `numservices == |requested_scope ∩ tcp|`. Cette comptabilité est **par hôte** (correction N12) ; un total agrégé multi-hôtes ne certifie rien.
5. Chaque `<port>` : `protocol="tcp"`, `portid` entier dans `requested_scope`, unique, avec un enfant `<state state reason reason_ttl>` (les trois attributs). Un `<port>` hors scope, dupliqué ou sans ces attributs ⇒ `coverage_certified = False`.
6. Aucun `<extraports>` sans `state`/`count` valides ; `count` entier ≥ 0.

7. `nmaprun/@args`, si présent, doit corroborer l’argv attesté ; en cas de contradiction, technique UNKNOWN et run INCOMPLETE.

Vérifier aussi : pas de cancellation, pas de host timedout, scope effectif `scaninfo/@services` égal au scope demandé (pas seulement sa cardinalité), adresse et protocole non ambigus, compteurs et nombres bornés, états reconnus ; argv effectif attesté au point d’appel (si projection expurgée insuffisante, refuser). Aucun agrégat, même avec extrareasons/@ports, n'est une preuve individuelle dans L3. Défaut global ⇒ aucune cible certifiée. Défaut local ⇒ cette cible seule refusée, run global non certifié. Ne pas sommer les tables de plusieurs hôtes. Couverture TCP globale vraie ssi liste demandée non vide, technique et terminaison valides et toutes les cibles certifiées.

`TargetCoverage(presence, certified:bool, defects:tuple)` : présence UP, DOWN, ABSENT, AMBIGUOUS (plusieurs correspondances), UNKNOWN (pas de document exploitable). Statut déterminé à partir de l’adresse et du host/status indépendamment de la comptabilité. ABSENT exige un inventaire interprétable ; absence de XML ⇒ UNKNOWN. Port manquant = NOT_OBSERVED, jamais CLOSED. `process_finished` exige retour normal sans erreur/interruption, rc=0, document parsable et unique runstats/finished réussi. Cela ne vérifie ni hosts ni scaninfo. `ScanInterrupted` propagée sans résultat fabriqué. Ne parser qu’un résultat par invocation ; wrappers publics inchangés ; pas de second lancement. Sous-run discovery et OS évalués séparément ; rc non nul FAILED, timeout TIMEOUT, annulation CANCELLED, XML invalide INCOMPLETE. OS sans match après tentative finie n’est pas un échec. OS non tenté n’est pas un no-match.

### C.7.3 F01–F24 : oracle unique (une adresse demandée sauf F23)

Dans les fixtures F18/F19/F22/F24 fournir explicitement un hôte UP unique ; F19 sans tentative OS, F21 sans host, cible spécifiée. Les résultats OS et la couverture TCP sont des **sous-runs distincts** (§C.7.2) : un `NO_MATCH` OS ou un OS non tenté n’invalide jamais une couverture TCP certifiée par un run TCP indépendant — F18 et F19 ont donc couverture TCP globale `+`, le sous-run OS étant rapporté à part. F15 omet reason_ttl (pas tout le state) ; F22 contient un hôte interprétable mais aucune observation de port exploitable pour VERIFY. Les autres entrées nominales reprennent la même racine et un finished réussi. `+` signifie vrai, `–` faux. Le motif est obligatoire pour toute couverture refusée.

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
|F20|discovery zéro hôte : COMPLETE|+|–|ABSENT / – / discovery zéro hôte : COMPLETE|
|F21|discovery sans hosts : INCOMPLETE|+|–|UNKNOWN / – / discovery sans hosts : INCOMPLETE|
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

**Correction mesurée.** `XY` propre ne signifie pas que les octets locaux égalent le blob indexé : avec normalisation LF, une copie CRLF peut apparaître propre. Pour les six chemins modifiables, toute différence brute initiale (hash Git calculé sans filtre) les rend protégés comme un fichier sale. Le script ne compare pas chaque `raw_clean` final à l’initial : ce bit initial détermine l’autorisation, alors que le contenu final est vérifié par `files`. Contrôle destiné à une configuration Git locale de confiance ; inclut les modes fichier mesurés, pas les métadonnées du dépôt Git lui-même. Une configuration supprimant les différences de mode par rapport à l’index n’autorise pas un changement de mode entre captures. Pas de garantie contre la falsification des snapshots privés, du script ou de l’environnement.

**Expériences de R2, Linux, dépôts jetables sous /tmp.** Extraction et compilation du code littéral R1 et R2. Reproduction du PASS R1 après disparition des CRLF locaux sur un chemin modifiable déclaré propre. R2 refuse la même mutation. Scénario nominal accepté avec deux stash, index non vide, cli.py MM, liens absolu et relatif et nom contenant un antislash ; seul un fichier autorisé initialement propre et une création autorisée changent. Autres refus observés : mutation de chacune des cibles symboliques, chemin autorisé déjà sale, contenu unstaged MM, changement du blob staged avec worktree restitué, suppression du stash ancien sans changement de tête, chemin non autorisé, symlink pendant à un chemin créable, argument supplémentaire, snapshot manquant, whitelist altérée, renommage indexé, suppression locale. Mutation d’un fichier ignoré indépendant : PASS attendu, explicitement hors garantie. Aucune expérience Git dans SentinelX.

## C.12 Réception : architecture → règles → tests → critères

|Référence|Règle|Preuve exigée de l’implémenteur|Acceptation|
|---|---|---|---|
|§4, §7.1–3, D-10|relation indépendante des états/version ; dominance locale|CASE_ROWS + permutations + invariance, projection SAME/UPGRADE/DOWNGRADE/UNKNOWN|C4–C8 : chaque garde et raison, les deux couvertures et le tuple complet concordent|
|§7|consolidation conservatrice|table enrich, conflit qualité OPEN/OPEN et conflit état OPEN/CLOSED|C9–C10 : provenance de la valeur retenue, projection_changed et motif exacts|
|§5, §7.4, §15.A.6|preuve du contrôle vs historique ; session audit uniquement|12 prédicats, vecteurs multiples, mutations de liaison et table d’éligibilité|C11–C15 : aucune éligibilité sans relation valide, effet NONE même en positif|
|§5–6|contextes immuables ; scopes compacts ; host ≠ port|tests types/I1–I8, copie des mappings, absence de port sur hôte, normalisation/inclusion sans expansion|C1–C3 : aucun faux identifiant, aucune provenance déduite du profil|
|§6, §13|certification par cible|F01–F24 avec tuples exacts, comparaison A1 sur succès, compteur de lancement|C16–C19, C21–22 : pas d’attribution agrégée, ni de régression A1, une invocation par sous-scan|
|§6.3, §12|UDP dégradé|deux branches et erreurs XML ; signatures/Findings publics inchangés|C20, C21 : libellé exact, jamais COMPLETE|
|§12, D-01/02|aucune migration ; périmètre fermé|capture avant/après + revue des diffs autorisés et présence des six créations|C23–25 : code L2, sources protégées, staging, stash et références préservés|

Commande ciblée (future, jamais pendant cette revue) :

```bash
set -euo pipefail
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

## D. Décisions et conditions d’arrêt

- C26 : en l’absence de précédent fourni et avec contrôle courant attesté, preuve courante possible, cycle de vie indécidé. Options propriétaire : non concluant avant L4 ; déviation explicite autorisant la fermeture ; ou source existante identifiée et validée. Aucune n’autorise ici une modification de cli.py. Pour B : nouvelle révision et preuve structurelle effectivement exécutée obligatoires.
- C27 : seule C est spécifiée techniquement (qualité conflictuelle, aucune dominance). A/B, préférences pour un côté, sont non spécifiées. Aucun basculement par option.
- C28 : le cas ciblé techniquement valide CONNECT→SYN reste réservé (§15.A.6) ; D-07 suffit déjà pour interdire VERIFIED automatique.
- Arrêter si le besoin exige une persistance, un changement de Finding, du CLI, de scan_outcomes, de privilèges ou du périmètre ; si un résultat fourni manque de provenance, refuser l’éligibilité ; si le contrôle Git échoue ou une écriture entrerait en conflit avec L2, signaler NON PROUVÉ. Un test cassé ne justifie pas un assouplissement de l’oracle. Ni scan réel ni écriture en base. L3 et la validation Windows native n’ont pas démarré.

**Limite de revue :** les matrices sont des obligations de test, pas des résultats d’exécution du produit. Aucun résultat de DTD externe, de test Windows ou de comparaison sur trafic réel n’est revendiqué.
