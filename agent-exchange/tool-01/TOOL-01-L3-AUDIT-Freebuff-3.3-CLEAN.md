# SENTINELX — TOOL-01 — L3 — Plan d'implémentation, révision 3.3-CLEAN

**Nature :** document de planification et d'audit. **Aucune implémentation L3.**
**Révision courante :** **3.3-CLEAN** — reconstruction documentaire corrigée de la révision 3.3, qui remplaçait elle-même la proposition 3.2.
**Date :** 2026-11-29
**Branche observée :** `a4-arena`, HEAD `095f02358239bf627ddedb95a2b5a71460f88305`
**Référentiel canonique :** `agent-exchange/tool-01/TOOL-01-ARCHITECTURE-PROPOSAL-V2.1.md`
**Portée de la mission :** documentaire uniquement ; aucun code source, test, schéma, document canonique, commit, push ou branche modifié.

---

## 0. Statut du document, corrections et référentiel

### 0.1 Objet

Ce document est **autonome**. Il contient trois choses distinctes, dans cet ordre :

1. **§1** — l'audit du plan L3 présent sur disque (`TOOL-01-L3-IMPLEMENTATION-PLAN.md`), avec ses constats `N1`–`N16` ;
2. **§2** — l'audit de la proposition 3.2, conservée comme historique et explicitement supersédée, avec ses constats `R1`–`R14` ;
3. **§C à §H** — la **partie normative** (plan d'implémentation L3), puis les arbitrages propriétaire, les tests, la conformité V2.1, la matrice de cohérence et le rapport.

Les sections d'audit (§1, §2, §3) sont **des constats**, jamais des prescriptions. La partie normative commence à §C.1. Aucune règle de §C ne dépend d'un constat d'audit pour être applicable : les constats expliquent *pourquoi* une règle existe, ils ne la remplacent pas.

### 0.2 Filiation et supersession

| Révision | Statut | Contenu |
|---|---|---|
| Plan sur disque (`TOOL-01-L3-IMPLEMENTATION-PLAN.md`) | **audité, non modifié** | plan L3 initial, 14 constats `N1`–`N16` |
| Proposition 3.2 (dans la version antérieure du document d'audit) | **supersédée** | auditée en §2 (`R1`–`R14`) ; aucune de ses prescriptions n'est reprise sans revérification |
| Révision 3.3 | **supersédée par la présente** | plan normatif complet ; défauts de rédaction et de cohérence identifiés en revue |
| **Révision 3.3-CLEAN (ce document)** | **seule version normative** | reconstruction continue : une seule définition par sujet, scripts exécutables, inventaires uniques |

La 3.3-CLEAN ne rouvre **aucune** orientation de fond de la 3.3 : elle corrige la rédaction, les scripts, la procédure Git, la commande de tests et l'unicité des inventaires. Les choix techniques conservés sont listés en §0.3 et §H.3.

### 0.3 Défauts corrigés par rapport à la 3.3

Ces huit défauts ont motivé la reconstruction. Chacun est corrigé par une section normative unique, pas par une phrase d'intention.

| # | Défaut de la 3.3 | Correction en 3.3-CLEAN | Section |
|---|---|---|---|
| **A** | `hash_untracked.py` fourni mais fragile : chemin absent non traité, contrôle de course implicite, hypothèses non écrites | script complet réécrit : `lstat` explicite, `open(O_NOFOLLOW)` + `fstat` comparés, relecture de `size`/`mtime_ns` après lecture, refus des chemins absolus ou `..`, refus des entrées vides, NUL final obligatoire, répertoire agrégé refusé, limites de concurrence écrites | §C.9.3 |
| **B** | whitelist `check_manifest.py` « un chemin UTF-8 par ligne » : incapable de représenter tous les noms de fichiers, tolérances silencieuses | whitelist JSON Lines `{"path_b64": …}` (même encodage que le manifeste) ; validation stricte des clés, du base64 canonique, des types, des doublons ; aucun PASS partiel | §C.9.4 |
| **C** | `parse_porcelain_z()` : deux boucles fusionnées, curseur incohérent, fragments non exécutables | une fonction, un curseur, une boucle, NUL explicite, `XY<space><path>` validé, second champ consommé pour `R`/`C`, refus de `D` en X et en Y, source et destination dans le message | §C.9.6 |
| **D** | contrôles Git concurrents (snapshot initial vs final), extensions et formats divergents (`.tsv` attendu `.jsonl`) | **une** procédure de capture paramétrée par phase (`before`/`after`), noms et formats identiques, puis **une** vérification qui évalue les huit propriétés | §C.9.5, §C.9.7 |
| **E** | `cli.py` : règles dispersées, preuve structurelle présentée comme preuve fonctionnelle | règle par défaut unique : byte-identique ; protocole d'insertions pures **conditionnel** et explicitement non applicable par défaut ; portée de la preuve écrite | §C.9.7, §C.13 (C24) |
| **F** | commande de tests : deux constructions `HOME`/`bash -c` fusionnées | une seule commande, un seul `HOME` temporaire, aucune `bash -c`, aucun test dupliqué, `tests/test_verify.py` exclu par défaut | §C.12.2 |
| **G** | inventaires divergents (18 ou 24 fixtures, `ENRICH_CASES` 1..10 ou 1..14, V1..V10 ou V1..V17) et références croisées fausses | une seule source par inventaire, valeurs uniques et vérifiables : `CASE_ROWS` 1..19, `ENRICH_CASES` 1..14, `VERIFY_CASES` V1..V17, 24 fixtures nommées `F01`–`F24`, critères C1–C25, éligibilité E1–E9 | §C.4.4, §C.4.6, §C.7.4, §C.12.1, §C.13 |
| **H** | fragments de versions antérieures conservés comme prescriptions | audit séparé de la norme ; une seule version de chaque tableau ; numérotation stable ; critères indépendants de toute décision non tranchée | tout le document, contrôles §G |

### 0.4 État mesuré des fichiers de référence

| Élément | Valeur mesurée |
|---|---|
| `TOOL-01-L3-AUDIT-Freebuff.md` (révision 3.3, source de cette reconstruction) | SHA-256 `f60d84b546c53630c9f8b73b0094bc29b6813e2163fa5bda37f38474263bb842`, 119 698 octets, 1 414 lignes, **non modifié** |
| `TOOL-01-L3-IMPLEMENTATION-PLAN.md` | SHA-256 `55d1810968de7d4061edea9515ad3d348397ceb834078ee08b1690a25b48a4a4`, 81 984 octets, 814 lignes, **non modifié** |
| `TOOL-01-ARCHITECTURE-PROPOSAL-V2.1.md` | SHA-256 `27105adbdfb782935a8d59cce91882f1b426620cbe5cb29ece1dfb02d29bda5a`, 52 831 octets, 594 lignes, **non modifié** |
| Présent document | révision 3.3-CLEAN ; empreinte, lignes et octets mesurés après écriture (§H.4) |
| Statut Git de `agent-exchange/` | non suivi (`?? agent-exchange/`), inchangé |
| Décisions D-01 à D-12 | lues dans `TOOL-01-L2-IMPLEMENTATION-PLAN.md` §1 ; non rouvertes |

### 0.5 Règle de lecture

| Catégorie | Contenu | Valeur normative |
|---|---|---|
| **A — Décisions approuvées** | D-01 à D-12, dans leur portée exacte | contraintes fermes, non rouvertes |
| **B — Corrections techniques** | types, procédures, gates, contrôles Git, tests | rendent le plan exécutable ; n'ajoutent aucune décision produit |
| **C — Propositions** | `D.C26`, `D.C27` ; `D.C28` déjà réservée par V2.1 §15.A.6 | **non normatives** tant que le propriétaire n'a pas tranché |

Une règle produit manquante donne lieu à un comportement **provisoire déterministe** : il ne persiste rien, ne modifie aucun statut, et est signalé comme non décidé. Aucune ligne de ce document ne crée de décision propriétaire.

---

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
| N7 | `changed` non défini lorsque l'état courant n'est pas exploitable (`NOT_OBSERVED`, `UNAVAILABLE`) | 6.2.5 | B1, B3 |
| N8 | Conditions de clôture VERIFY qualitatives, sans prédicat, code de raison ni ordre : non falsifiables | 2.1 | B1 |
| N9 | `ObservationOrigin` duplique `state`, `completeness`, `scope_signature` déjà portés par `PortObservation` | 6.1 | B4 |
| N10 | `ObservationRelation` **supprime** `target_match` et `protocol_match` de V2.1 §4.2 sans documenter l'écart | 6.2.1 | conformité |
| N11 | `CoverageValue` (enum) s'écarte du `bool \| UNKNOWN` de V2.1 §7.2 sans justification écrite | 6.2.1 | B3, conformité |
| N12 | Certification de complétude énoncée au niveau « scope global » : faux en multi-cibles, `numservices` étant une valeur de run | 6.3 | B5 |
| N13 | `C26`, `C27`, `C28` figurent parmi les **critères d'acceptation** : critères non démontrables par l'implémenteur | 9 | §0.5 |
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
| R2 | `enriched` était une entrée de la fonction de décision | paramètre supprimé : `enriched.state` ne peut plus être lu comme preuve | §C.6.1, §C.6.2 |
| R3 | Aucune vérification de l'appartenance de l'observation à la session, à la cible, au protocole et au port du Finding | 12 vérifications, dont session, contexte d'origine, cible, protocole, port, scope demandé | §C.6.3 |
| R4 | `relation` fournie par l'appelant, supposée correcte par son type | relation **recalculée** par `compare()` ; si fournie, elle doit être égale au recalcul, sinon `ValueError` | §C.6.2 |
| R5 | Étape 5 de `compare` effaçait les deux couvertures quand un seul scope était invalide | chaque couverture est calculée par `in()` sur sa propre signature ; seule la relation de scope est `UNKNOWN` | §C.4.3 |
| R6 | « 16 gardes mutuellement exclusives » alors que 6 et 7 se recouvraient | garde 7 exclut explicitement `DISJOINT` ; disjonction et exhaustivité démontrées | §C.4.3 |
| R7 | `S(…)` calculé entre protocoles différents (étape 3) | `scope_relation = UNKNOWN` dès que cible ou protocole diffèrent | §C.4.3 |
| R8 | `EQUAL_SAME_STATE` retourné pour un état courant non adoptable et différent | nouvelle raison `EQUAL_CURRENT_NOT_PROVEN` ; `EQUAL_SAME_STATE` réservé à une égalité réelle ; `STATE_CONFLICT` à deux états adoptables différents | §C.4.5, §C.4.6 |
| R9 | `source=CONFLICT` produit par `NOT_COMPARABLE`, `UNKNOWN` et `INSUFFICIENT` | trois provenances distinctes : `PREVIOUS` (conservation), `UNKNOWN` (rien à conserver), `CONFLICT` (divergence prouvée seulement) | §C.4.5 |
| R10 | `protocol` limité à `tcp`/`udp` alors que OS/discovery sont dans le périmètre | `protocol: PortProtocol \| None`, invariant `OS`/`DISCOVERY` ⇒ `None`, aucun port artificiel | §C.3.3 |
| R11 | Duplication `requested_scope`/`effective_scope`/`scope_signature`/`technique` non arbitrée | table de source de vérité, copie dénormalisée assumée, invariant vérifiable, comportement en cas de divergence | §C.3.4 |
| R12 | `C27` : trois politiques annoncées, une seule procédure normative, variantes présentées comme « déjà implémentées » | une seule procédure normative (C) ; A/B décrites comme variantes non spécifiées, exigeant décision + révision documentaire | §C.5.3, §D.C27 |
| R13 | XML : `scaninfo` « unique » et équivalence `_check_tcp_xml` ⇔ `coverage_certified` affirmées sans vérification du code réel | comportement réel de `_check_tcp_xml` décrit exactement ; cohérence croisée limitée à une **implication** sur une famille de fixtures restreinte | §C.7.1, §C.7.5 |
| R14 | Git : `hash_untracked.py` invoqué mais non fourni ; TSV non échappé ; `/tmp` fixe | scripts complets fournis, manifeste JSON + base64, `mktemp -d` unique avec arrêt sur échec | §C.9 |

**Verdict (§2).** La 3.2 était une meilleure base que le plan présent sur disque, mais violait le critère « aucune contradiction connue entre VERIFY, `compare()` et `enrich()` ». Les corrections ci-dessus sont conservées dans la présente révision.

---

## 3. Registre B1–B12

| Réserve | Statut en 3.3-CLEAN | Section |
|---|---|---|
| **B1 — VERIFY et `enrich()`** | **Corrigé** : preuve et éligibilité séparées ; 12 vérifications intrinsèques ; `enriched` hors signature ; `status_effect = NONE` constant ; statut réel jamais modifié | §C.6 |
| **B2 — dominance et complétude** | **Corrigé techniquement**, politique **soumise** : trois axes indépendants ; conflit = `R_COMPLETENESS_CONFLICT` + dominance `UNKNOWN` ; résolution non décidée (C27) | §C.5, §D.C27 |
| **B3 — tables de vérité** | **Corrigé** : procédure à 16 étapes disjointes et exhaustives, fonctions totales, 19 cas littéraux, 14 cas d'`enrich`, une raison par chemin | §C.4 |
| **B4 — hôte / port** | **Corrigé** : `HostObservation` / `PortObservation` distinctes, sujet typé, aucun port sentinelle, OS/discovery sans protocole de port | §C.3.3 |
| **B5 — complétude TCP et XML** | **Corrigé** : `process_finished` ≠ `coverage_certified`, comptabilité **par hôte**, `<extraports>` non attribuable, absence de `<port>` jamais `CLOSED`, vérificateur structurel hors ligne | §C.7 |
| **B6 — whitelist Git** | **Corrigé** : chemins exacts, aucun préfixe, handoff seul fichier créable sous `agent-exchange/`, contrôle à trois sources | §C.9.1 |
| **B7 — suppressions et renommages** | **Corrigé** : parseur `-z` fourni et testé, X **et** Y, consommation des deux noms, `D` rejeté dans les deux colonnes | §C.9.6 |
| **B8 — hunks L2 dans `cli.py`** | **Corrigé** : preuve principale = `cli.py` byte-identique ; protocole d'insertions pures fourni pour le seul cas conditionnel `D.C26 = B` | §C.9.7 |
| **B9 — staging** | **Corrigé** : snapshot avant, patchs et `--name-status -z` comparés octet à octet, aucune opération d'index | §C.9.5, §C.9.7 |
| **B10 — message UDP** | **Corrigé** : constante unique, deux sites d'appel, égalité stricte, test négatif d'absence de revendication | §C.8 |
| **B11 — D-07 et C26** | **Corrigé** : D-07 limitée à la transition automatique CONNECT→SYN ; restriction générale isolée en C26 (proposition) ; C28 requalifiée en arbitrage déjà réservé | §D |
| **B12 — Windows** | **Corrigé** : Windows reste V1 (D-08) ; validation réelle différée, sans exclusion produit | §C.10 |

---

# C. PLAN D'IMPLÉMENTATION L3 — PARTIE NORMATIVE

> **Statut.** Proposition documentaire destinée à une revue indépendante. Elle n'est **ni approuvée**, **ni une autorisation de démarrer L3**. `D.C26` et `D.C27` restent à décider par le propriétaire ; `D.C28` est un arbitrage déjà réservé par V2.1 §15.A.6, toujours non tranché.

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

**Ce que D-07 ne couvre pas** — et qui n'est donc pas décidé : la clôture d'un Finding ouvert à technique identique prouvée, la clôture en l'absence de contexte antérieur, et toute règle générale interdisant `VERIFIED` avant L4. Ces points sont traités en §C.6 (comportement technique) et §D.C26 (proposition).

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
- Toute modification du comportement de statut VERIFY dans `cli.py` (voir §D.C26).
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

Ce fichier est le **seul** nouveau chemin autorisé sous `agent-exchange/`, et seulement s'il est absent au préflight (§C.9.1).

**Modifier (6) :**

```text
detect/tcp_scan.py
detect/udp_scan.py
recon/device_fingerprint.py
tests/test_tcp_scan.py
tests/test_udp_scan.py
tests/test_device_fingerprint.py
```

**Conditionnellement modifiable — uniquement si le propriétaire décide `D.C26 = B` :**

```text
cli.py
tests/test_verify.py
```

Par défaut, ces deux fichiers sont **protégés et byte-identiques**. Les cas VERIFY de L3 sont alors placés dans `tests/test_scan_comparability.py` (§C.12.1).

**Protégés :** tout le reste, dont `core/dependencies.py`, `tests/test_cli_doctor.py`, `tests/test_dependencies.py`, `docs/*`, `sentinel/*`, `reports/*`, `cleanup/*` et **tous** les fichiers préexistants de `agent-exchange/` — y compris `TOOL-01-L3-IMPLEMENTATION-PLAN.md`, `TOOL-01-L3-AUDIT-Freebuff.md` et `TOOL-01-L3-AUDIT-Freebuff-3.3-CLEAN.md`.

> **Justification (N1/N2).** Un garde D-07 placé dans `cli.py` en L3 serait inatteignable : `_verify_control()` n'a aucune observation antérieure persistée, donc `previous is None`, donc la relation vaut `PREVIOUS_UNKNOWN` et jamais `CURRENT_UPGRADE`. Un tel garde serait du code mort, non couvert par un test d'intégration réel, et indistinguable des modifications L2 déjà présentes. L3 livre donc la **fonction de décision pure** et ses tests injectés ; le câblage CLI relève de la persistance (L4) ou d'une décision `D.C26 = B`.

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
TargetCoverage: CERTIFIED, HOST_DOWN, HOST_ABSENT, AMBIGUOUS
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

`normalize_ports(spec) -> str | None` : parse, valide 1…65535, déduplique, trie, fusionne les intervalles adjacents/chevauchants, sérialise sans zéro de tête (`1-1025` pour `1-1024,22,1023-1025`). `scope_contains(sig, port) -> bool` par intervalles, **sans expansion**. Scope absent ou non canonique ⇒ `None`, et toute évaluation de couverture donne `UNKNOWN`.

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
compare(previous: PortObservation | None,
        current: PortObservation,
        subject_port: int) -> ObservationRelation
```

- Préconditions vérifiées, sinon `ValueError` : `current.subject_port == subject_port` et (`previous is None` ou `previous.subject_port == subject_port`). Aucune correction silencieuse.
- Aucune I/O, aucune mutation, aucun accès à `state`. **Test d'invariance d'état** : remplacer `state` par une sentinelle ne change aucun champ de la relation.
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

`target_match` et `protocol_match` sont restaurés (N10) ; ils sont tri-état (`MatchValue`) pour exprimer l'absence de précédent (écart documenté §C.11).

**`ReasonCode`** compte **17 valeurs pour 16 étapes** : l'étape 14 en produit deux (`R_CURRENT_INCOMPLETE`, `R_PREVIOUS_INCOMPLETE`) selon le côté incomplet.

### C.4.2 Fonctions totales

Toute cellule de la procédure est soit une constante de l'enum, soit l'application de l'une de ces fonctions totales.

- `G(prev, cur) -> MatchValue` : `TRUE` si `prev.origin.subject.target == cur.origin.subject.target`, sinon `FALSE`.
- `P(prev, cur) -> MatchValue` : `TRUE` si protocoles égaux, sinon `FALSE`. Jamais `UNKNOWN` (le protocole est un champ obligatoire du sujet port).
- `in(obs) -> CoverageValue` : `TRUE` si `obs.origin.scope_signature` est valide et contient `subject_port` ; `FALSE` si elle est valide et l'exclut ; `UNKNOWN` si la signature est absente ou non canonique. **Calculée séparément pour chaque observation**, jamais couplée à celle de l'autre côté.
- `S(prev, cur) -> ScopeRelation` : `UNKNOWN` si l'une des deux signatures est invalide ; sinon `EQUAL`, `CURRENT_SUBSET` (strict), `PREVIOUS_SUBSET` (strict), `DISJOINT` (intersection vide), `OVERLAP`.
- `T(prev_tech, cur_tech, protocol) -> TechniqueRelation` : `UNKNOWN` si l'une vaut `UNKNOWN` ; `SAME` si identiques ; `CURRENT_UPGRADE` si `TCP_CONNECT → TCP_SYN` sur `TCP` ; `CURRENT_DOWNGRADE` si `TCP_SYN → TCP_CONNECT` sur `TCP` ; `INCOMPATIBLE` sinon (dont toute technique non applicable au protocole).
- `C(prev_compl, cur_compl) -> CompletenessRelation` : `UNKNOWN` si l'une vaut `UNKNOWN` ; `BOTH_COMPLETE` si les deux `COMPLETE` ; `PREVIOUS_INCOMPLETE`, `CURRENT_INCOMPLETE`, `BOTH_INCOMPLETE` sinon. `FAILED`, `TIMEOUT`, `CANCELLED`, `INCOMPLETE` sont tous « non complets » pour la relation ; la cause reste dans le contexte, jamais écrasée.

Ces six fonctions sont **totales** : elles ne lèvent pas et ne renvoient jamais une valeur hors enum. C'est ce qui garantit qu'aucune cellule de la table suivante n'est « non résolue » (N3).

### C.4.3 Procédure déterministe (premier cas vrai)

Notations : `g = G(prev,cur)`, `p = P(prev,cur)`, `sb = in(prev)`, `sn = in(cur)`, `sr = S(prev,cur)`, `tr = T(…)`, `cr = C(…)`. Les étapes 2 à 16 supposent `previous is not None`.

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
| 14 | `cr ∈ {PREVIOUS_INCOMPLETE, CURRENT_INCOMPLETE}` et le côté non complet n'est **pas** `ATTRIBUTED` | TRUE | TRUE | TRUE | TRUE | `sr` | `tr` | `cr` | INSUFFICIENT | CURRENT_DOMINATES si courant incomplet, sinon PREVIOUS_DOMINATES | `R_CURRENT_INCOMPLETE` ou `R_PREVIOUS_INCOMPLETE` |
| 15 | `cr ∈ {PREVIOUS_INCOMPLETE, CURRENT_INCOMPLETE}` et le côté non complet **est** `ATTRIBUTED` | TRUE | TRUE | TRUE | TRUE | `sr` | `tr` | `cr` | INSUFFICIENT | UNKNOWN | `R_COMPLETENESS_CONFLICT` |
| 16 | `cr == BOTH_INCOMPLETE` | TRUE | TRUE | TRUE | TRUE | `sr` | `tr` | BOTH_INCOMPLETE | INSUFFICIENT | NEITHER | `R_BOTH_INCOMPLETE` |

**Propriétés démontrées** (chacune testée) :

1. **Disjonction et exhaustivité.** Après l'étape 1, `g, p, sb, sn, sr, tr, cr` sont définis. Les étapes 2 à 7 sont disjointes par construction (7 exclut explicitement `DISJOINT`, sinon 6 et 7 se recouvriraient — R6). Après 1–7 : `sb = sn = TRUE`, `sr ∈ {EQUAL, CURRENT_SUBSET, PREVIOUS_SUBSET, OVERLAP}`, `tr ∈ {SAME, CURRENT_UPGRADE, CURRENT_DOWNGRADE}`, `cr` quelconque. L'étape 8 capte `cr == UNKNOWN` ; l'étape 9 capte `tr == INCOMPATIBLE` (impossible pour des observations issues d'adaptateurs, voir §C.3.3 : défense en profondeur). Les étapes 10–13 partitionnent `cr == BOTH_COMPLETE` par attribution puis par `tr` ; 14 et 15 partitionnent les relations à un seul côté complet par attribution du côté non complet ; 16 capte `BOTH_INCOMPLETE`. Aucun cas du domaine n'échappe, aucun n'est capté deux fois.
2. **Ordre.** `previous is None` d'abord, avec retour anticipé : ni `S`, ni `T`, ni `C` ne sont appelés (vérifié par espion). Les `UNKNOWN` de technique et de complétude précèdent toute branche de dominance.
3. **Couverture indépendante.** `cov_before` et `cov_now` valent `in()` sur leur propre signature à toutes les étapes sauf 1 (aucune observation antérieure) et 8 (les deux côtés sont couverts par construction). Une couverture connue n'est **jamais** effacée à cause de l'autre côté : une signature courante invalide ne détruit pas `in(prev)` (R5/N4).
4. **Pas de scope inter-protocoles.** Quand la cible ou le protocole diffèrent, `scope_relation` est forcée à `UNKNOWN` (les scopes portent sur des sujets différents) et `technique_relation` à `UNKNOWN`/`INCOMPATIBLE` (R7).
5. **`R_PORT_NOT_ATTRIBUTED` (10)** prime sur la technique : une observation non attribuée ne fonde aucun verdict de dominance, même `SAME`.
6. **`dominance = EQUAL` (11)** n'affirme pas l'égalité des **états** : deux observations également informatives peuvent porter des états différents (cas OPEN→CLOSED). La divergence d'états est traitée par `enrich` (§C.4.5), jamais par `compare`.
7. **Aucune cellule non résolue.** Les cellules `in(…)`, `sr`, `tr`, `cr` sont des applications de fonctions totales définies en §C.4.2 ; la table littérale §C.4.4 les instancie toutes.

### C.4.4 Cas littéraux (`CASE_ROWS`, 1..19)

Chaque ligne est un vecteur d'entrée complet et le tuple attendu complet. `P = 443` sauf mention, `T = 192.0.2.10`, `T2 = 192.0.2.11`, scopes canoniques, protocole `tcp` sauf mention, `—` désigne une signature absente. Cette table **est** la spécification de test paramétrée dans `tests/test_scan_comparability.py` ; un test d'inventaire vérifie que les `case_id` couvrent exactement `{1..19}`.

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
| 14 | T,tcp,TCP_SYN,COMPLETE,ATTRIBUTED,OPEN,`443` | T,tcp,TCP_SYN,INCOMPLETE,NOT_LISTED,NOT_OBSERVED,`443` | TRUE | TRUE | TRUE | TRUE | EQUAL | SAME | CURRENT_INCOMPLETE | INSUFFICIENT | CURRENT_DOMINATES | `R_CURRENT_INCOMPLETE` |
| 15 | T,tcp,TCP_SYN,COMPLETE,ATTRIBUTED,OPEN,`443` | T,tcp,TCP_SYN,INCOMPLETE,ATTRIBUTED,CLOSED,`443` | TRUE | TRUE | TRUE | TRUE | EQUAL | SAME | CURRENT_INCOMPLETE | INSUFFICIENT | UNKNOWN | `R_COMPLETENESS_CONFLICT` |
| 16 | T,tcp,TCP_SYN,INCOMPLETE,NOT_LISTED,NOT_OBSERVED,`443` | T,tcp,TCP_SYN,COMPLETE,ATTRIBUTED,CLOSED,`443` | TRUE | TRUE | TRUE | TRUE | EQUAL | SAME | PREVIOUS_INCOMPLETE | INSUFFICIENT | CURRENT_DOMINATES | `R_PREVIOUS_INCOMPLETE` |
| 17 | T,tcp,TCP_SYN,INCOMPLETE,ATTRIBUTED,OPEN,`443` | T,tcp,TCP_CONNECT,COMPLETE,ATTRIBUTED,CLOSED,`443` | TRUE | TRUE | TRUE | TRUE | EQUAL | CURRENT_DOWNGRADE | PREVIOUS_INCOMPLETE | INSUFFICIENT | UNKNOWN | `R_COMPLETENESS_CONFLICT` |
| 18 | T,tcp,TCP_SYN,INCOMPLETE,ATTRIBUTED,OPEN,`443` | T,tcp,TCP_SYN,TIMEOUT,NOT_LISTED,NOT_OBSERVED,`443` | TRUE | TRUE | TRUE | TRUE | EQUAL | SAME | BOTH_INCOMPLETE | INSUFFICIENT | NEITHER | `R_BOTH_INCOMPLETE` |
| 19 | T,tcp,TCP_SYN,COMPLETE,ATTRIBUTED,OPEN,`1-1024` | T,tcp,TCP_SYN,COMPLETE,ATTRIBUTED,CLOSED,`443` | TRUE | TRUE | TRUE | TRUE | CURRENT_SUBSET | SAME | BOTH_COMPLETE | COMPARABLE | EQUAL | `R_SAME_TECHNIQUE_COMPLETE` |

**Couverture des 16 étapes** : 1→1 ; 2→2 ; 3→3 ; 4→4 ; 5→5 ; 6→6 ; 7→7 ; 8→8 ; 9→9 ; 10→10 ; 11→11 et 19 ; 12→12 ; 13→13 ; 14→14 et 16 ; 15→15 et 17 ; 16→18. Les 19 cas couvrent les 16 étapes et les 17 `ReasonCode`.

Le cas 19 est le cas V2.1 §4.4 cas 1 (`FULL→port unique`, sous-scope `CURRENT_SUBSET` → `COMPARABLE`, étape 11). Le cas 17 établit qu'une preuve locale ne compense pas une complétude antérieure incomplète. Le cas 9 exige une observation **construite à la main** dont la technique est inapplicable au protocole du sujet : c'est la seule façon d'exercer l'étape 9, et le test doit indiquer explicitement que cet état est refusé en VERIFY par la vérification 4 (§C.6.3) — voir §C.3.3.

### C.4.5 `enrich()` — consolidation seule

```text
enrich(previous_state: ObservedPortState | None,
       current: PortObservation,
       relation: ObservationRelation) -> EnrichedState
```

`EnrichedState` (frozen) : `state: ObservedPortState | None`, `source: EnrichSource` (`PREVIOUS | CURRENT | CONFLICT | UNKNOWN`), `changed: bool`, `relation_used: ObservationRelation`, `reason: EnrichReasonCode` (**12 valeurs pour 12 étapes**, une par étape).

**Prédicat unique `adoptable(current)`** — réutilisé partout : `current.attribution == ATTRIBUTED` **et** `current.state_origin == EXPLICIT_PORT_ELEMENT` **et** `current.state ∈ {OPEN, CLOSED, FILTERED, OPEN_OR_FILTERED}`. Un état `NOT_OBSERVED`/`UNAVAILABLE` n'est **jamais** adopté, même attribué. Un état `NOT_OBSERVED`/`UNAVAILABLE` ne remplace **jamais** un état concret.

Procédure, premier cas vrai :

| Étape | Garde | `state` | `source` | `changed` | `reason` |
|---|---|---|---|---|---|
| 1 | `previous_state is None` et `adoptable(current)` | `current.state` | CURRENT | `True` | `PREVIOUS_UNKNOWN_CURRENT_EXPLICIT` |
| 2 | `previous_state is None` et non `adoptable(current)` | `None` | UNKNOWN | `False` | `PREVIOUS_UNKNOWN_NO_PROOF` |
| 3 | `relation.compatibility == NOT_COMPARABLE` | `previous_state` | PREVIOUS | `False` | `INCOMPATIBLE_RELATION` |
| 4 | `relation.compatibility == UNKNOWN` | `previous_state` | PREVIOUS | `False` | `RELATION_UNKNOWN` |
| 5 | `relation.reason == R_COMPLETENESS_CONFLICT` | `previous_state` | CONFLICT | `False` | `COMPLETENESS_CONFLICT` |
| 6 | `dominance == CURRENT_DOMINATES` et `adoptable(current)` | `current.state` | CURRENT | `current.state != previous_state` | `CURRENT_DOMINATES` |
| 7 | `dominance == CURRENT_DOMINATES` et non `adoptable(current)` | `previous_state` | PREVIOUS | `False` | `CURRENT_NOT_PROVEN` |
| 8 | `dominance == PREVIOUS_DOMINATES` | `previous_state` | PREVIOUS | `False` | `PREVIOUS_DOMINATES` |
| 9 | `dominance == EQUAL` et `adoptable(current)` et `current.state == previous_state` | `previous_state` | PREVIOUS | `False` | `EQUAL_SAME_STATE` |
| 10 | `dominance == EQUAL` et `adoptable(current)` et `current.state != previous_state` | `previous_state` | CONFLICT | `False` | `STATE_CONFLICT` |
| 11 | `dominance == EQUAL` et non `adoptable(current)` | `previous_state` | PREVIOUS | `False` | `EQUAL_CURRENT_NOT_PROVEN` |
| 12 | aucune des gardes 1–11 | `previous_state` | PREVIOUS | `False` | `NO_PROVEN_DOMINANCE` |

L'étape 12 est la garde de clôture : « aucune des gardes 1–11 » est, par construction, exhaustive et disjointe des précédentes. Elle capte en pratique `compatibility == INSUFFICIENT` avec `dominance ∈ {UNKNOWN, NEITHER}`.

**Propriétés démontrées** :

1. **Exclusivité** : 3, 4 et 5 sont mutuellement exclusives (`NOT_COMPARABLE`, `UNKNOWN`, `INSUFFICIENT` + raison de conflit) ; 6/7 disjointes par `adoptable` ; 8, 9/10/11 et 12 disjointes par `dominance` ; 9/10/11 disjointes par `adoptable` puis par égalité d'état.
2. **`EQUAL_SAME_STATE` n'affirme une égalité que si elle est réelle** : `adoptable(current)` **et** `current.state == previous_state`.
3. **`STATE_CONFLICT` exige deux états explicitement exploitables et différents** : `dominance == EQUAL` et `adoptable(current)` et `current.state != previous_state`.
4. **Un état courant non adoptable n'est jamais qualifié de conflit** : étapes 7 et 11, source `PREVIOUS`, raison dédiée (`EQUAL_CURRENT_NOT_PROVEN` est la correction de R8).
5. **`CONFLICT` n'est produit que par une divergence prouvée** (étapes 5 et 10). `NOT_COMPARABLE`, `UNKNOWN` et `INSUFFICIENT` produisent `PREVIOUS` (conservation), jamais `CONFLICT` (R9).
6. **`changed` est défini partout.** Il vaut `True` uniquement quand le nouvel état consolidé diffère de l'état antérieur (étape 1, et étape 6 avec inégalité) ; `False` dans tous les autres cas, y compris quand `state is None`.
7. `enrich` ne recalcule **jamais** la relation et ne décide **jamais** du statut d'un Finding.

### C.4.6 Cas littéraux d'`enrich` (`ENRICH_CASES`, 1..14)

| # | previous_state | relation (compat / dominance / reason) | current adoptable ? | state | source | changed | reason |
|---|---|---|---|---|---|---|---|
| 1 | `None` | UNKNOWN / UNKNOWN / `R_PREVIOUS_UNKNOWN` | oui (CLOSED explicite attribué) | CLOSED | CURRENT | True | `PREVIOUS_UNKNOWN_CURRENT_EXPLICIT` |
| 2 | `None` | UNKNOWN / UNKNOWN / `R_PREVIOUS_UNKNOWN` | non (NOT_LISTED) | None | UNKNOWN | False | `PREVIOUS_UNKNOWN_NO_PROOF` |
| 3 | OPEN | NOT_COMPARABLE / NEITHER / `R_PROTOCOL_MISMATCH` | oui | OPEN | PREVIOUS | False | `INCOMPATIBLE_RELATION` |
| 4 | OPEN | UNKNOWN / UNKNOWN / `R_TECHNIQUE_UNKNOWN` | oui | OPEN | PREVIOUS | False | `RELATION_UNKNOWN` |
| 5 | OPEN | INSUFFICIENT / UNKNOWN / `R_COMPLETENESS_CONFLICT` | oui (CLOSED) | OPEN | CONFLICT | False | `COMPLETENESS_CONFLICT` |
| 6 | OPEN | COMPARABLE / CURRENT_DOMINATES / `R_CURRENT_UPGRADE` | oui (CLOSED) | CLOSED | CURRENT | True | `CURRENT_DOMINATES` |
| 7 | CLOSED | COMPARABLE / CURRENT_DOMINATES / `R_CURRENT_UPGRADE` | oui (CLOSED) | CLOSED | CURRENT | False | `CURRENT_DOMINATES` |
| 8 | OPEN | COMPARABLE / CURRENT_DOMINATES / `R_CURRENT_UPGRADE` | non (NOT_LISTED) | OPEN | PREVIOUS | False | `CURRENT_NOT_PROVEN` |
| 9 | CLOSED | COMPARABLE / PREVIOUS_DOMINATES / `R_CURRENT_DOWNGRADE` | oui (OPEN) | CLOSED | PREVIOUS | False | `PREVIOUS_DOMINATES` |
| 10 | CLOSED | COMPARABLE / EQUAL / `R_SAME_TECHNIQUE_COMPLETE` | oui (CLOSED) | CLOSED | PREVIOUS | False | `EQUAL_SAME_STATE` |
| 11 | OPEN | COMPARABLE / EQUAL / `R_SAME_TECHNIQUE_COMPLETE` | oui (CLOSED) | OPEN | CONFLICT | False | `STATE_CONFLICT` |
| 12 | OPEN | COMPARABLE / EQUAL / `R_SAME_TECHNIQUE_COMPLETE` | non (NOT_LISTED) | OPEN | PREVIOUS | False | `EQUAL_CURRENT_NOT_PROVEN` |
| 13 | OPEN | INSUFFICIENT / UNKNOWN / `R_SCOPE_DISJOINT` | oui (CLOSED) | OPEN | PREVIOUS | False | `NO_PROVEN_DOMINANCE` |
| 14 | OPEN | INSUFFICIENT / NEITHER / `R_BOTH_INCOMPLETE` | oui (CLOSED) | OPEN | PREVIOUS | False | `NO_PROVEN_DOMINANCE` |

Les 14 cas couvrent les 12 étapes (l'étape 6 est couverte deux fois, cas 6 et 7, pour les deux valeurs de `changed`). Un test d'inventaire vérifie `{1..14}` et l'unicité de `(source, changed, reason)` par étape.

### C.4.7 `direction` (projection, pas de seconde source)

`technique_relation` est la seule source de vérité. Si une projection de présentation `direction` existe : `SAME→SAME`, `CURRENT_UPGRADE→UPGRADE`, `CURRENT_DOWNGRADE→DOWNGRADE`, `INCOMPATIBLE/UNKNOWN→UNKNOWN`. Aucun champ `direction` persisté ni comparé.

## C.5 Complétude, attribution, preuve locale

### C.5.1 Trois axes indépendants

| Axe | Porté par | Signification | Ce qu'il ne prouve pas |
|---|---|---|---|
| **Complétude du run** | `ScanContextBase.completeness`, recopiée dans `PortObservation.run_completeness` | le run a atteint ses conditions de terminaison et sa couverture est certifiée (§C.7) | la validité d'une observation de port prise isolément |
| **Attribution locale** | `PortObservation.attribution` | le port est nommé par un `<port protocol portid>` cohérent, unique, dans le scope | la complétude du run |
| **Preuve d'état** | `PortObservation.state_origin` + `state` | un état explicite et lisible a été observé pour ce port | qu'un port non listé soit fermé |

**Une observation locale explicite issue d'un run globalement incomplet reste exploitable comme observation** : elle est conservée, transmise, utilisable. Elle ne devient pas, à elle seule, une preuve de clôture : les conditions de §C.6 restent exigées. C'est la réponse explicite à B2.

### C.5.2 Conflit complétude / preuve individuelle

Quand un côté est `COMPLETE` et l'autre non **et** que le côté non complet porte une observation attribuée, la relation vaut `R_COMPLETENESS_CONFLICT` avec `dominance = UNKNOWN` (étapes 15 et 17 de §C.4.3). Aucune source n'est privilégiée automatiquement : ni la complétude globale contre la preuve locale, ni la preuve locale contre la complétude globale. Le comportement provisoire de L3 est conservateur et **réversible** : `enrich` conserve l'état précédent, `assess_verify_closure` n'autorise aucune clôture, tout est signalé. Ce comportement **ne modifie aucun statut et n'écrit aucun stockage** ; il ne constitue pas une décision produit.

### C.5.3 Options soumises (C27)

Voir `D.C27` en §D.C27 : trois politiques, leur effet exact sur les étapes 15/17, leurs conséquences. **Une seule est spécifiée par ce plan** (C, conservatrice) ; A et B ne sont pas implémentées et ne peuvent pas l'être sans décision propriétaire puis révision documentaire.

## C.6 VERIFY — décision pure à deux dimensions

### C.6.1 Objets distincts, jamais substituables

| Niveau | Type | Rôle | Interdit |
|---|---|---|---|
| **Observation** | `PortObservation.state` | ce que le contrôle courant a observé pour ce port | être ignorée au motif que la consolidation conserve autre chose |
| **Consolidation** | `EnrichedState.state` | projection historique décidée par `enrich` | servir de preuve de clôture **ou être une entrée de la décision** |
| **Statut du Finding** | `FindingStatus` (L4/CLI) | cycle de vie | être modifié par L3 |

`enriched` n'est **pas** un paramètre de `assess_verify_closure()`. La tentation de lire `enriched.state` comme preuve est supprimée structurellement, pas par convention.

### C.6.2 Signature

```text
assess_verify_closure(
    *,
    finding_key: FindingKey,
    context: AuditSessionContext | SentinelCycleContext,
    observation: PortObservation,
    previous: PortObservation | None = None,
    relation: ObservationRelation | None = None,
) -> VerifyAssessment
```

- `FindingKey(session_id, finding_id, target_ip, protocol, target_port)` — value object interne à L3, immuable. **Le contrat public `Finding`/`FindingStatus` n'est pas modifié** ; `FindingKey` est construit par l'appelant à partir d'un `Finding` existant.
- **Ordre d'évaluation.** Les 12 vérifications de §C.6.3 sont évaluées **d'abord**, toutes, sans court-circuit. Si l'une échoue, `compare()` n'est **pas** appelé, `relation` vaut `None`, et la fonction ne peut donc pas lever sur un port courant incohérent (V13). Si les 12 passent, la relation est **recalculée** : `computed = compare(previous, observation, finding_key.target_port)` ; si `relation` est fourni et diffère de `computed`, `ValueError` — la cohérence n'est jamais supposée par le type (R4).
- `previous.subject_port != finding_key.target_port` ⇒ `ValueError` : la précondition de `compare()` s'applique, c'est une erreur d'intégration, jamais un verdict.
- `observation` de type `HostObservation` ⇒ `TypeError`.

`VerifyAssessment` (frozen) :

```text
finding_key: FindingKey
observation: PortObservation
relation: ObservationRelation | None   # recalculée ; None si la preuve n'est pas établie
checks: tuple[tuple[ClosureCheck, bool], ...]   # 12 entrées, toutes évaluées
first_failure: ClosureCheck | None
evidence_assessment: EvidenceAssessment          # PROVEN | NOT_PROVEN
status_eligibility: StatusEligibility            # ELIGIBLE | NOT_ELIGIBLE | OWNER_DECISION_REQUIRED
status_effect: StatusEffect                      # NONE (constante en L3)
blockers: frozenset[Blocker]
```

`evidence_assessment` et `status_eligibility` sont **indépendantes** : la seconde n'est jamais déduite de la première par une simple négation, et la première n'est jamais dégradée par une règle de cycle de vie.

### C.6.3 Vérifications de preuve (`ClosureCheck`, 12, toutes évaluées)

`evidence_assessment = PROVEN` si et seulement si les 12 vérifications passent. `first_failure` est la première défaillance dans cet ordre (information, jamais un court-circuit).

| # | Vérification | Échec ⇒ code |
|---|---|---|
| 1 | `finding_key.protocol == TCP` **et** `finding_key.target_port is not None` | `NOT_PORT_SCOPED_FINDING` |
| 2 | `isinstance(context, AuditSessionContext)` (jamais un contexte Sentinel) | `CONTEXT_NOT_AUDIT_SESSION` |
| 3 | `context.session_id == finding_key.session_id` | `SESSION_MISMATCH` |
| 4 | `origin_matches_context(observation.origin, context)` (contexte, technique, scope, protocole du sujet) | `ORIGIN_CONTEXT_MISMATCH` |
| 5 | `observation.origin.subject.target == finding_key.target_ip` | `TARGET_MISMATCH` |
| 6 | `observation.origin.subject.protocol == finding_key.protocol` | `PROTOCOL_MISMATCH` |
| 7 | `observation.origin.subject.port == finding_key.target_port == observation.subject_port` | `PORT_MISMATCH` |
| 8 | `scope_contains(context.requested_scope, finding_key.target_port) is True` | `PORT_OUT_OF_SCOPE` |
| 9 | `observation.attribution == ATTRIBUTED` | `PORT_NOT_ATTRIBUTED` |
| 10 | `observation.state_origin == EXPLICIT_PORT_ELEMENT` | `STATE_NOT_EXPLICIT` |
| 11 | `observation.state == CLOSED` | `STATE_NOT_CLOSED` |
| 12 | `observation.run_completeness == COMPLETE == context.completeness` | `RUN_NOT_COMPLETE` |

Ces 12 vérifications portent **uniquement** sur des faits intrinsèques à l'observation et à son rattachement. Aucune règle de cycle de vie, aucune décision propriétaire, aucune dominance n'y figure. La vérification 1 est évaluée en premier, ce qui garantit que `target_port` est exploitable par les vérifications 7 et 8.

### C.6.4 Éligibilité de statut (`StatusEligibility`, décision ordonnée)

| Valeur | Définition |
|---|---|
| `ELIGIBLE` | une règle **déjà approuvée** couvre exactement ce cas. En L3, aucun effet n'est appliqué (`status_effect = NONE`) |
| `NOT_ELIGIBLE` | une règle approuvée **écarte** ce cas, ou la preuve est insuffisante |
| `OWNER_DECISION_REQUIRED` | aucune règle approuvée ne couvre ni n'écarte ce cas : l'arbitrage est réservé au propriétaire |

Premier cas vrai :

| # | Garde | `status_eligibility` |
|---|---|---|
| E1 | `evidence_assessment == NOT_PROVEN` | NOT_ELIGIBLE |
| E2 | `relation.technique_relation == CURRENT_UPGRADE` | OWNER_DECISION_REQUIRED |
| E3 | `relation.reason == R_PREVIOUS_UNKNOWN` (`previous is None`) | OWNER_DECISION_REQUIRED |
| E4 | `relation.reason == R_COMPLETENESS_CONFLICT` | OWNER_DECISION_REQUIRED |
| E5 | `relation.reason ∈ {R_TARGET_MISMATCH, R_PROTOCOL_MISMATCH}` | NOT_ELIGIBLE |
| E6 | `relation.technique_relation == CURRENT_DOWNGRADE` | NOT_ELIGIBLE |
| E7 | `relation.technique_relation == SAME` **et** `relation.completeness_relation == BOTH_COMPLETE` | ELIGIBLE |
| E8 | `relation.technique_relation == SAME` **et** `relation.completeness_relation == PREVIOUS_INCOMPLETE` | NOT_ELIGIBLE |
| E9 | aucune des gardes E1–E8 | NOT_ELIGIBLE |

E2 à E9 ne sont atteintes que si la preuve est établie : E1 s'applique d'abord et `relation is not None` dès que la preuve est `PROVEN`. Les gardes E2–E9 peuvent donc déréférencer `relation` sans test de nullité supplémentaire.

**Invariant** : si `evidence_assessment == PROVEN`, alors la vérification 12 impose `observation.run_completeness == COMPLETE`, donc `completeness_relation ∈ {BOTH_COMPLETE, PREVIOUS_INCOMPLETE}` (le côté courant est complet par construction). E9 n'est donc atteignable que par les branches restantes (`CURRENT_INCOMPLETE` défensif, `INCOMPATIBLE`, `UNKNOWN`) et reste implémentée en défense.

### C.6.5 Blockers (`Blocker`, accumulés indépendamment)

| Blocker | Condition | Nature |
|---|---|---|
| `EVIDENCE_NOT_PROVEN` | `evidence_assessment == NOT_PROVEN` | technique |
| `D07_UPGRADE_AUTOMATIC_FORBIDDEN` | `relation.technique_relation == CURRENT_UPGRADE` | **décision approuvée** (D-07) |
| `C28_TARGETED_VERIFIED_RULE` | `relation.technique_relation == CURRENT_UPGRADE` | **arbitrage réservé** par V2.1 §15.A.6 |
| `C26_NO_PERSISTED_PREVIOUS` | `relation.reason == R_PREVIOUS_UNKNOWN` | **proposition** en attente |
| `C27_COMPLETENESS_CONFLICT` | `relation.reason == R_COMPLETENESS_CONFLICT` | **proposition** en attente |
| `PREVIOUS_NOT_SAME_SUBJECT` | `relation.reason ∈ {R_TARGET_MISMATCH, R_PROTOCOL_MISMATCH}` | technique |
| `TECHNIQUE_DOWNGRADE_CANNOT_CLOSE` | `relation.technique_relation == CURRENT_DOWNGRADE` | V2.1 §4.4 cas 2 |
| `PREVIOUS_RUN_NOT_COMPLETE` | `relation.completeness_relation == PREVIOUS_INCOMPLETE` | technique |
| `RELATION_NOT_CLOSING` | E9 atteint | technique |

Les huit blockers dérivés de la relation ne sont évalués que si `relation is not None` ; hors ce cas, seul `EVIDENCE_NOT_PROVEN` est retenu, et `status_eligibility = NOT_ELIGIBLE` (E1).

`status_effect = NONE` **toujours** en L3 : le module ne connaît ni `Finding` ni `FindingStatus` et n'écrit rien.

### C.6.6 Le cas `previous is None`, sans ambiguïté

| Question | Réponse en 3.3-CLEAN |
|---|---|
| Le contrôle courant fournit-il une preuve technique ? | **oui**, si les 12 vérifications passent : `evidence_assessment = PROVEN`. La technique antérieure est inconnue, mais cela n'invalide aucune observation du run courant |
| Cette preuve peut-elle autoriser une transition réelle ? | **non décidé** : `status_eligibility = OWNER_DECISION_REQUIRED`, blocker `C26_NO_PERSISTED_PREVIOUS` |
| L3 modifie-t-il le statut ? | **non** : `status_effect = NONE` |
| Que fait le CLI ? | **rien de nouveau** : `cli.py` reste byte-identique par défaut |

La 3.2 répondait « `NOT_PROVEN` » à la première question, ce qui était faux et contredisait sa propre affirmation de cohérence. La présente révision sépare les deux réponses (R1).

### C.6.7 Ce que la fonction ne fait pas

- Elle ne lit jamais `enriched.state` (pas de paramètre).
- Elle ne déduit jamais une clôture d'une absence de `<port>`, d'un agrégat `<extraports>`, d'un run incomplet, d'une technique `UNKNOWN` ou de `previous=None`.
- Elle ne convertit jamais un `closed` CONNECT en clôture d'un Finding issu d'un scan SYN (D-07) : elle signale `OWNER_DECISION_REQUIRED`.
- Elle ne décide ni C26, ni C27, ni C28.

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

Ce comportement est **lu dans le code**, pas exécuté : aucune validation XML réelle n'a été réalisée par cette mission (§H.3).

### C.7.2 Certification d'un run par cible

```text
certify_tcp_run(raw: RawNmapResult,
                requested_scope: str,
                requested_targets: tuple[str, ...]) -> RunCertificate
```

```text
process_finished: bool          # rc0 + XML parsable + un seul runstats/finished exit="success"
coverage_certified: bool        # tous les critères 1..7 ci-dessous
per_target: Mapping[str, TargetCoverage]
degradation: tuple[CertificationDefect, ...]
```

`process_finished` et `coverage_certified` sont **deux booléens distincts** : un run peut être terminé sans certifier sa couverture (hôte down, comptabilité incohérente, XML tronqué après un `runstats` complet).

Critères cumulatifs (**tous** requis pour `coverage_certified`) :

1. XML bien formé ; racine `nmaprun` avec `scanner`, `version`, `xmloutputversion` ; au moins un `scaninfo[@protocol="tcp"]`, tous d'accord sur `numservices` (entier > 0), `type` cohérent avec `-sS`/`-sT` effectivement transmis ; `scaninfo/@type="ping"` n'est **jamais** une preuve.
2. `returncode == 0`, `timed_out is False`, `launch_error is None`, un seul `runstats/finished` avec `exit="success"` **présent**, `runstats/hosts` avec `total`, `up`, `down` entiers ≥ 0 et `total == up + down`.
3. Chaque cible demandée a **exactement une** adresse correspondante dans le document. Adresse dupliquée ⇒ `AMBIGUOUS` ; absente ⇒ `HOST_ABSENT` ; `status/@state="down"` ⇒ `HOST_DOWN`. Ni `HOST_ABSENT` ni `HOST_DOWN` ne constitue un ensemble de ports fermés.
4. Pour chaque cible `UP` : `n_port_explicites(tcp) + Σ(extraports/@count) == numservices` **et** `numservices == |requested_scope ∩ tcp|`. Cette comptabilité est **par hôte** (correction N12) ; un total agrégé multi-hôtes ne certifie rien.
5. Chaque `<port>` : `protocol="tcp"`, `portid` entier dans `requested_scope`, unique, avec un enfant `<state state reason reason_ttl>` (les trois attributs). Un `<port>` hors scope, dupliqué ou sans ces attributs ⇒ `coverage_certified = False`.
6. Aucun `<extraports>` sans `state`/`count` valides ; `count` entier ≥ 0.
7. `nmaprun/@args`, s'il est présent, corrobore l'argv effectivement transmis. Contradiction ⇒ `technique_effective = UNKNOWN` et `completeness = INCOMPLETE` (jamais une certification silencieuse).

`<extraports>` **n'attribue jamais** un état à un numéro de port : même avec une comptabilité équilibrée, un port non listé reste `NOT_OBSERVED` avec `attribution = NOT_LISTED`. `extrareasons/@ports`, s'il est présent, ne vaut attribution individuelle qu'après vérification que la liste est complète, disjointe, du bon protocole, dans le scope, et que sa cardinalité égale le `count` associé ; sinon `AMBIGUOUS`. Cette vérification est optionnelle et n'est **jamais** supposée acquise.

### C.7.3 Hôtes, discovery et OS — matrice

| Cause | `process_finished` | `coverage_certified` | Observations produites |
|---|---|---|---|
| `launch_error` non nul | False | False | aucune |
| `timed_out` | False | False | uniquement les `<port>` complets et attribuables déjà parsés, `run_completeness = TIMEOUT` |
| `rc != 0` | False | False | idem, `run_completeness = FAILED` |
| XML mal formé | False | False | aucune (pas de parse partiel silencieux) |
| `runstats` absent | False | False | aucune (le run n'a pas déclaré sa terminaison) |
| cible absente | True si `runstats` success | False | aucune pour cette cible (`HOST_ABSENT`) |
| cible `down` | True si `runstats` success | False | aucune pour cette cible (`HOST_DOWN`) |
| comptabilité incohérente | True | False | uniquement les ports explicitement attribués |
| critères 1–7 satisfaits | True | True | ports explicites + `NOT_OBSERVED` pour les autres |

Sous-scans hôte :

| Run | Résultat | `Completeness` | Observation |
|---|---|---|---|
| discovery `-sn`, rc0, `runstats` complet, `hosts up=0` | zéro hôte | COMPLETE | aucune `HostObservation` ; distinct d'une absence de résultat |
| discovery `-sn`, rc0, `runstats` présent mais `hosts` absent | non certifiable | INCOMPLETE | aucune |
| discovery `-sn`, XML absent, timeout, rc≠0 | échec | FAILED/TIMEOUT | aucune |
| OS, rc0, `host/os/osmatch/@name` présent | match | COMPLETE | `HostObservation(os_outcome = MATCHED)` |
| OS, rc0, `host/os` présent sans `osmatch` exploitable | pas de match | COMPLETE (sous-scan terminé) | `HostObservation(os_outcome = NO_MATCH)` — **pas** un échec |
| OS, rc≠0 / timeout | échec | FAILED/TIMEOUT | aucune `HostObservation` |
| aucun sous-scan OS demandé | — | — | `os_outcome = NOT_ATTEMPTED` |

`host/os/portused` n'est jamais utilisé comme preuve d'état de port ni comme preuve de match.

### C.7.4 Fixtures et vérificateur structurel

**Inventaire unique : 24 fixtures `F01`–`F24`.** Cette table est la seule source ; un test d'inventaire vérifie que les identifiants couvrent exactement `{F01..F24}`. Chaque fixture est :

1. validée par `assert_nmap_dtd_shape` (vérificateur interne, ci-dessous) ;
2. passée à `certify_tcp_run` avec une attente paramétrée `(process_finished, coverage_certified, per_target)`.

| ID | Fixture | `process_finished` | `coverage_certified` | `per_target` / attente | Famille `SINGLE_HOST_TCP_FIXTURES` |
|---|---|---|---|---|---|
| F01 | `<port>` fermé explicite | True | True | `CERTIFIED` | oui |
| F02 | `<extraports>` sans `extrareasons` | True | True | `CERTIFIED` | oui |
| F03 | `extrareasons` sans `ports` | True | True | `CERTIFIED` | oui |
| F04 | ports listés + `count` exact | True | True | `CERTIFIED` | oui |
| F05 | `count` trop grand | True | False | `CERTIFIED` refusé | oui |
| F06 | `count` trop petit | True | False | `CERTIFIED` refusé | oui |
| F07 | port du scope absent, couvert exactement par l'agrégat | True | True | `CERTIFIED` ; le port reste `NOT_OBSERVED` + `NOT_LISTED`, jamais `CLOSED` | oui |
| F08 | cible absente | True | False | `HOST_ABSENT` | non |
| F09 | cible `down` | True | False | `HOST_DOWN` | non |
| F10 | XML tronqué | False | False | aucune observation | non |
| F11 | XML mal formé | False | False | aucune observation | non |
| F12 | `scaninfo` contredisant l'argv | False | False | `technique_effective = UNKNOWN` | non |
| F13 | `<port>` dupliqué | True | False | `CERTIFIED` refusé | oui |
| F14 | `<port>` hors scope | True | False | `CERTIFIED` refusé | oui |
| F15 | `<port>` sans `<state>` complet | True | False | `CERTIFIED` refusé | oui |
| F16 | deux `scaninfo` TCP concordants | True | True | `CERTIFIED` | oui |
| F17 | deux `scaninfo` TCP discordants | True | False | `CERTIFIED` refusé | oui |
| F18 | OS sans `osmatch` | True | False (pas de run TCP certifié) | `os_outcome = NO_MATCH` | non |
| F19 | `host/os` absent | True | False (pas de run TCP certifié) | `os_outcome = NOT_ATTEMPTED` | non |
| F20 | discovery `-sn`, zéro hôte, `runstats` présent | True | False (hors TCP) | COMPLETE, aucune `HostObservation` | non |
| F21 | discovery `runstats` sans `hosts` | False | False | INCOMPLETE | non |
| F22 | `runstats` absent | False | False | aucune observation | non |
| F23 | deux cibles dont une absente | True | False | une `CERTIFIED`, une `HOST_ABSENT` | non |
| F24 | `runstats/hosts` incohérent (`total != up + down`) | False | False | aucun run certifié | non |

**Famille `SINGLE_HOST_TCP_FIXTURES`** — exactement `{F01, F02, F03, F04, F05, F06, F07, F13, F14, F15, F16, F17}` (12 fixtures), c'est-à-dire : exactement un `<host>`, tous les `<port>` en `tcp`, une seule cible demandée égale à cet hôte, `runstats/hosts` présent, attributs racine présents. F12 est exclue parce que son `scaninfo` est incohérent avec l'argv, ce qui relève du critère 7 et non de la famille ; F08, F09, F10, F11, F18–F24 sont exclues pour les raisons indiquées dans la table.

**`assert_nmap_dtd_shape(fixture)` est un vérificateur structurel interne, pas un validateur DTD complet.** Il vérifie hors ligne le **sous-ensemble** utilisé par les parseurs et les fixtures : `nmaprun` (`scanner`, `version`, `xmloutputversion`, enfants `scaninfo*`, `verbose`, `debugging`, hôtes, `runstats`) ; `host` (`status` puis `address`+) ; `status` (`state`, `reason`, `reason_ttl`) ; `ports` (`extraports*` puis `port*`) ; `port` (`protocol`, `portid` + `state`) ; `state` (`state`, `reason`, `reason_ttl`) ; `runstats` (`finished` puis `hosts`) ; `finished` (`time`, `elapsed`) ; `hosts` (`total` et, s'ils sont présents, `up`/`down`). Il ne couvre **pas** l'ordre complet des enfants de `nmaprun`, les éléments optionnels non listés, les valeurs énumérées de `reason`, ni les contraintes inter-éléments de la DTD officielle. Aucune conformité complète à la DTD n'est revendiquée (N15).

- Aucune DTD externe n'est téléchargée. Un validateur externe peut être utilisé **en plus** ; son absence ne change pas le verdict : le vérificateur interne est la référence.
- Toute fixture non conforme à `assert_nmap_dtd_shape` fait échouer la suite.

### C.7.5 Cohérence croisée avec `_check_tcp_xml` — implication unique

La 3.2 affirmait une équivalence. Elle est **indémontrable** (R13) : `_check_tcp_xml` est plus permissif sur les attributs racine, `runstats/hosts`, les attributs `<state>` et l'appartenance au scope, et plus fragile en multi-hôtes (`up_hosts[0]`). Formulation retenue, exacte et non artificielle :

- Sur la famille `SINGLE_HOST_TCP_FIXTURES` (§C.7.4), propriété testée : **`coverage_certified is True` ⇒ `_check_tcp_xml` ne lève pas**. L'implication inverse **n'est pas** affirmée.
- Les critères qui rendent `certify_tcp_run` strictement plus strict sont énumérés et testés un par un, avec le résultat attendu de `_check_tcp_xml` :

| Critère plus strict | Fixture | `certify_tcp_run` | `_check_tcp_xml` |
|---|---|---|---|
| attributs racine absents | variante de F01 | refuse | accepte (ne les lit pas) |
| `runstats/hosts` incohérent | F24 | refuse | accepte (ne le lit pas) |
| `<state>` sans `reason`/`reason_ttl` | F15 | refuse | accepte |
| `numservices` ≠ cardinalité du scope TCP demandé | F14 (port hors scope) | refuse | accepte |
| `<port>` dupliqué | F13 | refuse | refuse |

- Les fixtures multi-hôtes (F23) sont **exclues** de ce test et documentées comme divergence connue (choix de `up_hosts[0]`). Divergence assumée, non masquée.

### C.7.6 Une seule exécution

`cmd → run_process_raw(...) → RawNmapResult` **une seule fois**, puis un unique parse XML alimentant à la fois les Findings (fonctions publiques inchangées) et le contexte. Les tests comptent les appels : exactement un `run_process_raw` par scan, aucun second lancement pour obtenir le contexte.

`ScanInterrupted` : `run_process_raw` la **propage** et ne retourne aucun `RawNmapResult` (contrat L1) ; les scanners peuvent la capturer pour produire l'exception de cancellation existante et un contexte `CANCELLED`, puis la ré-élever. Aucun `RawNmapResult` n'est fabriqué. `RawNmapResult.cancelled` n'est jamais positionné par `run_process_raw`.

## C.8 UDP — message exact (B10)

État réel lu dans `detect/udp_scan.py` : `UDP scan complete — {n} open port(s) found.` (ligne 145) et `UDP scan complete — no confirmed open UDP ports on {target}.` (ligne 147). Les deux revendiquent une complétude non prouvée sans gate SCAN-01.

- Constante unique `UDP_SCAN_FINISHED_MSG = "UDP scan finished — SCAN-01 gate unavailable; coverage not certified."`.
- Les **deux** branches affichent cette constante (marquage de couleur éventuel, texte identique) ; aucun message variant lié au nombre de ports.
- `ScanContextBase.completeness` UDP ∈ {`INCOMPLETE`, `UNKNOWN`} ; **jamais `COMPLETE`**.
- Findings et signatures publiques inchangés ; aucun scan supplémentaire.
- Tests : égalité stricte sur les deux branches ; `completeness is not COMPLETE` ; absence des mots `complete`/`certified` dans le message affiché ; Findings identiques ; XML invalide ≠ résultat vide.

## C.9 Préservation et intégrité Git (B6–B9)

Cette section est **une seule procédure** : une liste de chemins exacte (§C.9.1), un répertoire de travail unique (§C.9.2), deux scripts de manifeste (§C.9.3, §C.9.4), un parseur de statut (§C.9.6), une capture paramétrée (§C.9.5) et une vérification unique (§C.9.7) — cinq scripts, chacun fourni intégralement et sans variante concurrente. Il n'existe **aucune** variante concurrente : les mêmes noms de fichiers, les mêmes formats et les mêmes commandes servent aux deux phases.

### C.9.1 Listes de chemins (exactes, sans préfixe)

**Créables / modifiables par L3 (12 chemins) :**

```text
core/scan_context.py
core/scan_comparability.py
core/scan_context_README.md
detect/tcp_scan.py
detect/udp_scan.py
recon/device_fingerprint.py
tests/test_scan_context.py
tests/test_scan_comparability.py
tests/test_tcp_scan.py
tests/test_udp_scan.py
tests/test_device_fingerprint.py
agent-exchange/tool-01/TOOL-01-L3-HANDOFF-DELIVERY.md
```

**Conditionnel (uniquement si le propriétaire décide `D.C26 = B`) :** `cli.py`, `tests/test_verify.py`.

**Interdit :** tout autre chemin, y compris tout autre chemin sous `agent-exchange/`. Le contrôle ne doit **jamais** utiliser `startswith("agent-exchange/")` ni une expression équivalente. Les restrictions s'appliquent à des **chemins exacts**, jamais à un préfixe global.

**Seul fichier nouveau autorisé dans `agent-exchange/` :** `agent-exchange/tool-01/TOOL-01-L3-HANDOFF-DELIVERY.md`, et **seulement s'il est absent au préflight** selon trois sources : `test ! -e`, `git ls-files --error-unmatch` en échec, aucune entrée correspondante dans `git status --porcelain=v1 -z --untracked-files=all`. S'il existe, est indexé ou apparaît : **arrêt**, rapport au propriétaire.

### C.9.2 Répertoire de travail unique

Le répertoire est créé par `mktemp -d`, jamais réutilisé, jamais supposé libre ; tout échec arrête la procédure. Il est **hors du dépôt** et ne contient que des copies et des scripts.

```bash
set -euo pipefail
REPO=/home/anonymous/sentinelX
P=$(mktemp -d "${TMPDIR:-/tmp}/sentinelx-tool01-l3.XXXXXXXX") \
  || { echo "ARRET: création du répertoire temporaire impossible" >&2; exit 1; }
[ -n "$P" ] && [ -d "$P" ] && [ -w "$P" ] \
  || { echo "ARRET: répertoire temporaire invalide" >&2; exit 1; }
[ -z "$(ls -A "$P")" ] \
  || { echo "ARRET: répertoire temporaire non vide" >&2; exit 1; }
```

Disposition, identique pour les deux phases :

```text
$P/hash_untracked.py        script de §C.9.3 (copié depuis ce document)
$P/check_manifest.py        script de §C.9.4
$P/parse_status.py          script de §C.9.6
$P/capture.sh               script de §C.9.5
$P/verify.sh                script de §C.9.7
$P/allowed.txt              liste exacte des chemins autorisés (une amorce, jamais lue par les contrôles)
$P/allowed.jsonl            whitelist normative (JSON Lines, base64)
$P/before/<14 fichiers>     capture initiale
$P/after/<14 fichiers>      capture finale
```

Les quatorze fichiers de chaque phase portent les **mêmes noms** : `head`, `branch`, `refs`, `status.z`, `unstaged.patch`, `staged.patch`, `staged-names.z`, `untracked.z`, `untracked.jsonl`, `cli.py`, `stash`, `digests`, `protected.list`, `protected.sha256`. Aucun `.tsv` n'existe : le manifeste est JSON Lines et le statut est NUL-délimité.

**Amorçage de la whitelist.** `allowed.txt` contient exactement les douze chemins de §C.9.1 (un par ligne, aucun blanc, aucun commentaire), plus les deux chemins conditionnels si et seulement si `D.C26 = B`. Il sert uniquement à produire `allowed.jsonl` ; les contrôles ne lisent que ce dernier.

```bash
python3 - "$P" <<'PY'
import base64, json, pathlib, sys
root = pathlib.Path(sys.argv[1])
paths = [line.strip() for line in (root / "allowed.txt").read_text("utf-8").splitlines()
         if line.strip()]
with (root / "allowed.jsonl").open("w", encoding="utf-8") as handle:
    for path in paths:
        raw = path.encode("utf-8")
        handle.write(json.dumps({"path_b64": base64.b64encode(raw).decode("ascii")}) + "\n")
PY
```

La whitelist est en JSON Lines, une entrée `{"path_b64": "<base64 exact des octets du chemin>"}` par ligne. Ce format est **le seul accepté** : un chemin « un par ligne en UTF-8 » ne peut pas représenter de façon non ambiguë un nom contenant un retour à la ligne, une tabulation ou des octets non UTF-8, et cette ambiguïté serait une tolérance silencieuse sur les chemins (défaut B).

### C.9.3 `hash_untracked.py` — fourni intégralement

Le manifeste est un **JSON Lines** dont les chemins sont encodés en base64 des octets réels. Aucun format séparé par espaces ou tabulations n'est utilisé : espaces, tabulations, retours à la ligne et octets non UTF-8 restent exacts et non ambigus.

```text
Entrée  : $P/<phase>/untracked.z  (git ls-files --others --exclude-standard -z)
Sortie  : $P/<phase>/untracked.jsonl
Une ligne par chemin, triée par octets : path_b64, kind, mode, size, sha256 | link_target_b64
```

```python
#!/usr/bin/env python3
"""Build an exact manifest of the paths read from a NUL-delimited listing.

Usage:
    hash_untracked.py <repo-root> <paths.z> > manifest.jsonl

<paths.z> comes from:
    git --no-optional-locks -C <repo> ls-files --others --exclude-standard -z
or from an equivalent --untracked-files=all listing. The listing must be
NUL-terminated and must not contain an aggregated directory entry.

One JSON object per line, sorted by raw path bytes:
    path_b64, kind, mode, size, sha256            (kind == "file")
    path_b64, kind, mode, size, link_target_b64   (kind == "symlink")

Paths travel as base64 of the raw bytes, so spaces, tabs, newlines and
non-UTF-8 bytes survive unchanged; no space-, tab- or line-separated format
is used anywhere, and no directory prefix is ever whitelisted.

Concurrency assumptions, stated honestly:
  * the repository is not modified by another process while the manifest is
    being built (the caller must ensure this; nothing here can lock the tree);
  * for a regular file, lstat() -> open(O_NOFOLLOW) -> fstat() rejects a path
    that was replaced by a different inode or by a symbolic link in between;
  * the content read is hashed, then size and mtime_ns are re-read from the
    open descriptor, which rejects a file modified while it was being read.
  * Residual gap: a writer that appends before the read starts, or that
    rewrites the same inode and restores size and mtime, is not detectable
    from the manifest alone. This tool produces a faithful snapshot of what
    it read; it is not a defense against a hostile local filesystem writer.
"""
import base64
import hashlib
import json
import os
import stat
import sys

CHUNK = 1 << 20


def fail(message: str) -> "None":
    raise SystemExit("ARRET: " + message)


def b64(data: bytes) -> str:
    return base64.b64encode(data).decode("ascii")


def check_relative(raw: bytes) -> None:
    """Reject anything that could escape <repo-root> or denote a directory."""
    text = raw.decode("utf-8", "surrogateescape")
    if raw.endswith(b"/") or text.endswith("\\"):
        fail("aggregated directory entry in listing: " + repr(raw))
    if os.path.isabs(text) or (len(text) > 1 and text[1] == ":"):
        fail("absolute path in listing: " + repr(raw))
    parts = text.replace("\\", "/").split("/")
    if any(part in ("", ".", "..") for part in parts):
        fail("non-canonical path in listing: " + repr(raw))


def parse_listing(listing_path: str) -> list:
    with open(listing_path, "rb") as handle:
        data = handle.read()
    if data == b"":
        return []
    if not data.endswith(b"\0"):
        fail("listing is not NUL-terminated: " + listing_path)
    fields = data.split(b"\0")
    fields.pop()  # empty field produced by the final NUL
    seen = set()
    for raw in fields:
        if raw == b"":
            fail("empty path entry inside listing")
        check_relative(raw)
        if raw in seen:
            fail("duplicate path in listing: " + repr(raw))
        seen.add(raw)
    return sorted(seen)


def build_record(root: str, raw: bytes) -> dict:
    text = raw.decode("utf-8", "surrogateescape")
    full = os.path.join(root, text)
    try:
        before = os.lstat(full)
    except OSError as exc:
        fail("cannot lstat " + repr(raw) + ": " + str(exc))

    mode = stat.S_IMODE(before.st_mode)
    if stat.S_ISLNK(before.st_mode):
        try:
            target = os.readlink(os.fsencode(full))
        except OSError as exc:
            fail("cannot readlink " + repr(raw) + ": " + str(exc))
        return {
            "path_b64": b64(raw),
            "kind": "symlink",
            "mode": oct(mode),
            "size": before.st_size,
            "link_target_b64": b64(target),
        }
    if stat.S_ISDIR(before.st_mode):
        fail("aggregated directory entry: " + repr(raw))
    if not stat.S_ISREG(before.st_mode):
        fail("unsupported file type: " + repr(raw))

    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_BINARY", 0)
    try:
        descriptor = os.open(full, flags)
    except OSError as exc:
        fail("cannot open " + repr(raw) + ": " + str(exc))
    try:
        opened = os.fstat(descriptor)
        if (opened.st_dev, opened.st_ino) != (before.st_dev, before.st_ino):
            fail("path replaced between lstat and open: " + repr(raw))
        if not stat.S_ISREG(opened.st_mode):
            fail("path is no longer a regular file: " + repr(raw))
        digest = hashlib.sha256()
        total = 0
        while True:
            chunk = os.read(descriptor, CHUNK)
            if not chunk:
                break
            total += len(chunk)
            digest.update(chunk)
        closed = os.fstat(descriptor)
    finally:
        os.close(descriptor)

    if total != opened.st_size or closed.st_size != opened.st_size:
        fail("size changed while reading: " + repr(raw))
    if closed.st_mtime_ns != opened.st_mtime_ns:
        fail("mtime changed while reading: " + repr(raw))

    return {
        "path_b64": b64(raw),
        "kind": "file",
        "mode": oct(mode),
        "size": total,
        "sha256": digest.hexdigest(),
    }


def main(argv: list) -> int:
    if len(argv) != 3:
        fail("usage: hash_untracked.py <repo-root> <paths.z>")
    root, listing = argv[1], argv[2]
    if not os.path.isdir(root):
        fail("repo root is not a directory: " + root)
    if not os.path.isfile(listing):
        fail("listing not found: " + listing)
    for raw in parse_listing(listing):
        record = build_record(root, raw)
        print(json.dumps(record, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
```

**Ce que le script refuse** (arrêt explicite, code de sortie non nul) : listing absent ou non terminé par NUL ; entrée vide au milieu du listing ; chemin absolu, non canonique ou contenant `..` ; chemin dupliqué ; répertoire agrégé ; type non pris en charge (socket, FIFO, périphérique) ; fichier disparu entre le listing et `lstat` ; inode remplacé entre `lstat` et `open` ; fichier dont la taille ou le `mtime_ns` change pendant la lecture.

**Ce qu'il ne prétend pas faire.** Il produit un instantané fidèle de ce qu'il lit. Il ne verrouille pas l'arborescence et ne protège pas contre un écrivain local hostile : un processus qui réécrit le même inode en restaurant taille et `mtime` n'est pas détecté par le manifeste. Cette limite est écrite dans l'en-tête du script et reprise en §C.9.8.

### C.9.4 `check_manifest.py` — fourni intégralement

Vérifie que chaque entrée antérieure existe encore à l'identique, et que tout nouveau chemin figure dans la whitelist exacte.

```text
Entrée  : $P/before/untracked.jsonl  $P/after/untracked.jsonl  $P/allowed.jsonl
Sortie  : PASS unique et code 0 si tout est conforme ; sinon un motif par écart et code 1
```

```python
#!/usr/bin/env python3
"""Compare two manifests and enforce an exact whitelist.

Usage:
    check_manifest.py <before.jsonl> <after.jsonl> <allowed.jsonl>

All three files are JSON Lines. Manifest records are produced by
hash_untracked.py. The whitelist holds one object per line:

    {"path_b64": "<base64 of the exact path bytes>"}

Base64 is required: a line-oriented text whitelist cannot represent every
legal file name (newlines, tabs, leading/trailing spaces, non-UTF-8 bytes)
unambiguously, and that ambiguity would be a silent tolerance on paths.

Every check is strict:
  * malformed JSON, non-object lines, unknown/missing keys, non-canonical
    base64, unsupported kind, wrong value types and duplicates are errors;
  * every entry present before must still exist with the same kind, mode,
    size and SHA-256 (or the same link target);
  * every entry that appears only after must be in the whitelist, byte-exact;
  * any error yields exit status 1 and no PASS line.
Exit status 0 and exactly one PASS line only when all checks succeeded.
"""
import base64
import binascii
import json
import re
import sys

FILE_KEYS = frozenset({"path_b64", "kind", "mode", "size", "sha256"})
LINK_KEYS = frozenset({"path_b64", "kind", "mode", "size", "link_target_b64"})
MODE_RE = re.compile(r"\A0o[0-7]{1,6}\Z")
SHA_RE = re.compile(r"\A[0-9a-f]{64}\Z")


def fail(message: str) -> "None":
    raise SystemExit("ARRET: " + message)


def decode_path(value, origin: str) -> bytes:
    """Strict, canonical base64 -> raw path bytes."""
    if not isinstance(value, str):
        fail(origin + ": path_b64 is not a string")
    try:
        raw = base64.b64decode(value.encode("ascii"), validate=True)
    except (binascii.Error, UnicodeEncodeError):
        fail(origin + ": path_b64 is not valid base64")
    if base64.b64encode(raw).decode("ascii") != value:
        fail(origin + ": path_b64 is not canonical base64")
    if raw == b"":
        fail(origin + ": empty path")
    if raw.startswith(b"/") or b"\0" in raw:
        fail(origin + ": absolute or NUL-bearing path: " + repr(raw))
    parts = raw.replace(b"\\", b"/").split(b"/")
    if any(part in (b"", b".", b"..") for part in parts):
        fail(origin + ": non-canonical path: " + repr(raw))
    return raw


def check_record(record, origin: str) -> bytes:
    if not isinstance(record, dict):
        fail(origin + ": line is not a JSON object")
    raw = decode_path(record.get("path_b64"), origin)
    kind = record.get("kind")
    if kind == "file":
        expected = FILE_KEYS
    elif kind == "symlink":
        expected = LINK_KEYS
    else:
        fail(origin + ": unsupported kind: " + repr(kind))
    if set(record) != expected:
        fail(origin + ": unexpected or missing keys: " + repr(sorted(record)))
    mode = record["mode"]
    if not isinstance(mode, str) or not MODE_RE.match(mode):
        fail(origin + ": invalid mode: " + repr(mode))
    size = record["size"]
    if not isinstance(size, int) or isinstance(size, bool) or size < 0:
        fail(origin + ": invalid size: " + repr(size))
    if kind == "file":
        if not isinstance(record["sha256"], str) or not SHA_RE.match(record["sha256"]):
            fail(origin + ": invalid sha256")
    else:
        target = decode_path(record["link_target_b64"], origin)
        if len(target) != size:
            fail(origin + ": link target length does not match size")
    return raw


def load_manifest(path: str) -> dict:
    rows = {}
    with open(path, "rb") as handle:
        for number, line in enumerate(handle, 1):
            origin = path + ":" + str(number)
            if not line.strip():
                fail(origin + ": blank line in JSON Lines input")
            try:
                record = json.loads(line.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                fail(origin + ": malformed JSON: " + str(exc))
            raw = check_record(record, origin)
            if raw in rows:
                fail(origin + ": duplicate entry: " + repr(raw))
            rows[raw] = record
    return rows


def load_allowed(path: str) -> set:
    allowed = set()
    with open(path, "rb") as handle:
        for number, line in enumerate(handle, 1):
            origin = path + ":" + str(number)
            if not line.strip():
                fail(origin + ": blank line in whitelist")
            try:
                record = json.loads(line.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                fail(origin + ": malformed JSON: " + str(exc))
            if not isinstance(record, dict):
                fail(origin + ": whitelist line is not a JSON object")
            if set(record) != {"path_b64"}:
                fail(origin + ": whitelist accepts path_b64 only: " + repr(sorted(record)))
            raw = decode_path(record["path_b64"], origin)
            if raw in allowed:
                fail(origin + ": duplicate whitelist entry: " + repr(raw))
            allowed.add(raw)
    return allowed


def main(argv: list) -> int:
    if len(argv) != 4:
        fail("usage: check_manifest.py <before.jsonl> <after.jsonl> <allowed.jsonl>")
    before = load_manifest(argv[1])
    after = load_manifest(argv[2])
    allowed = load_allowed(argv[3])

    errors = []
    for raw in sorted(before):
        if raw not in after:
            errors.append("disappeared: " + repr(raw))
        elif after[raw] != before[raw]:
            errors.append("changed: " + repr(raw))
    new_allowed = 0
    for raw in sorted(after):
        if raw in before:
            continue
        if raw not in allowed:
            errors.append("new path not whitelisted: " + repr(raw))
        else:
            new_allowed += 1

    for message in errors:
        print(message, file=sys.stderr)
    if errors:
        print("NON PROUVE: " + str(len(errors)) + " discrepancy(ies)", file=sys.stderr)
        return 1

    print(
        "PASS: "
        + str(len(before))
        + " preserved entrie(s), "
        + str(new_allowed)
        + " new whitelisted path(s), 0 unexpected path(s)"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
```

**Aucune tolérance** : JSON mal formé, ligne non-objet, clés inconnues ou manquantes, base64 invalide ou non canonique, chemin absolu ou `..`, `kind` non pris en charge, `mode`/`size`/`sha256` de type incorrect, entrée dupliquée, entrée whitelist portant une clé autre que `path_b64` — tout est une erreur. Un chemin autorisé qui **disparaît** reste une erreur : la whitelist autorise l'apparition d'un chemin, jamais la perte d'un autre.

### C.9.5 Capture — une seule procédure, deux phases

`capture.sh` est le **seul** code de capture. Il est appelé deux fois, avec la même liste de fichiers et les mêmes formats ; la seule différence est le répertoire de sortie.

```bash
#!/usr/bin/env bash
# One capture code path, used twice: capture.sh <repo> <workdir> before|after
# Read-only against the repository: no add, no reset, no checkout, no restore,
# no stash, no clean. Outputs land in <workdir>/<phase>/ with identical names
# and identical formats for both phases.
set -euo pipefail

usage() { echo "usage: capture.sh <repo-root> <workdir> <before|after>" >&2; exit 2; }
[ "$#" -eq 3 ] || usage
REPO=$1
P=$2
PHASE=$3
case "$PHASE" in before|after) ;; *) usage ;; esac

[ -d "$REPO" ] || { echo "ARRET: repo root missing: $REPO" >&2; exit 1; }
[ -e "$REPO/.git" ] || { echo "ARRET: not a git worktree: $REPO" >&2; exit 1; }
[ -d "$P" ] || { echo "ARRET: workdir missing: $P" >&2; exit 1; }

D="$P/$PHASE"
mkdir -p "$D"
G() { git --no-optional-locks -C "$REPO" "$@"; }

G rev-parse HEAD > "$D/head"
G rev-parse --abbrev-ref HEAD > "$D/branch"
G for-each-ref --format='%(refname) %(objectname)' > "$D/refs"
G status --porcelain=v1 -z --untracked-files=all > "$D/status.z"
G diff --binary > "$D/unstaged.patch"
G diff --cached --binary > "$D/staged.patch"
G diff --cached --name-status -z > "$D/staged-names.z"
G ls-files --others --exclude-standard -z > "$D/untracked.z"
python3 "$P/hash_untracked.py" "$REPO" "$D/untracked.z" > "$D/untracked.jsonl"
cp -p "$REPO/cli.py" "$D/cli.py"

# Absent stash and empty stash must be distinguishable without masking errors.
if G rev-parse --verify --quiet 'stash@{0}' > "$D/stash"; then
    :
else
    : > "$D/stash"
fi

sha256sum "$D/status.z" "$D/unstaged.patch" "$D/staged.patch" "$D/staged-names.z" \
    > "$D/digests"

printf '%s\n' \
    cli.py \
    core/dependencies.py \
    docs/IMPLEMENTATION-TRACKING.md \
    docs/MASTER-REFERENCE.md \
    tests/test_cli_doctor.py \
    tests/test_dependencies.py \
    > "$D/protected.list"
: > "$D/protected.sha256"
while IFS= read -r rel; do
    [ -n "$rel" ] || continue
    if [ -e "$REPO/$rel" ] || [ -L "$REPO/$rel" ]; then
        ( cd "$REPO" && sha256sum -- "$rel" ) >> "$D/protected.sha256"
    else
        # Recorded, not hidden: verify.sh compares the two snapshots.
        printf 'ABSENT  %s\n' "$rel" >> "$D/protected.sha256"
    fi
done < "$D/protected.list"

echo "capture: $PHASE -> $D"
```

Points durs, tous imposés par le script :

- `git --no-optional-locks` sur **toutes** les lectures : aucune écriture de verrou d'index, aucun rafraîchissement implicite.
- **Aucune** opération d'index : ni `add`, ni `reset`, ni `checkout`, ni `restore`, ni `stash`, ni `clean`. Le script ne fait que lire et copier.
- `status.z` est produit avec `--porcelain=v1 -z --untracked-files=all` : NUL-délimité, chemins exacts, aucun répertoire agrégé.
- `stash` distingue « aucun stash » (fichier vide) de « stash présent » (identifiant d'objet), sans masquer une erreur Git : `--verify --quiet` renvoie 1 quand la référence n'existe pas, et ce cas est traité explicitement.
- `protected.sha256` enregistre une ligne `ABSENT  <chemin>` si un fichier protégé manque, au lieu d'échouer : la disparition est **enregistrée**, puis détectée par comparaison, jamais avalée.
- `cli.py` est copié à l'identique (`cp -p`) dans chaque phase ; la comparaison finale se fait contre cette copie.

### C.9.6 Parseur de statut (B7)

**Ordre des champs, vérifié expérimentalement** sur un dépôt jetable sous `/tmp` (git 2.x, Linux, 2026-11-29), et non déduit de mémoire :

```text
R  ren2.txt\0ren.txt\0        # git mv ren.txt ren2.txt
```

Le **premier** champ de chemin est la **destination** (le chemin qui existe après le changement), le **second** est la **source** (le chemin qui existait avant). Dans la même expérience, `git status` a produit `R` mais jamais `C` : la détection de copie n'est pas exécutée par `status` dans cette version. Le parseur traite malgré tout `C`, et le refuse : une copie est un événement interdit, quelle que soit sa provenance.

```python
#!/usr/bin/env python3
"""Parse and validate two `git status --porcelain=v1 -z` snapshots.

Usage:
    parse_status.py <before.z> <after.z> <allowed.jsonl>

Field order, measured on a throwaway repository (git 2.x, Linux, 2026-11-29)
and not taken from memory:

    XY<space><path>\\0            ordinary entry
    XY<space><new>\\0<old>\\0     R (rename) and C (copy)

The first path field is the destination (the path that exists after the
change), the second is the source (the path that existed before). In the same
experiment `git status` emitted R but never C, because status does not run
copy detection there; C stays handled and rejected defensively.

Rules enforced on <after.z>:
  * no deletion: D is refused in column X and in column Y;
  * no rename and no copy: R and C are refused in either column, after both
    path fields have been consumed, with source and destination in the
    message;
  * no path may disappear relative to <before.z>;
  * column X is identical for every path present in both snapshots (the index
    was not touched);
  * column Y may change only for a whitelisted path;
  * a path present only after must be whitelisted and must not be staged
    (its X must be ' ' or '?', never A/M/D/R/C).
A <before.z> that already carries D, R or C is refused: such a state cannot
be re-verified later and must be reviewed before the mission starts.

Exit status 0 and exactly one PASS line only when every rule held; 1 otherwise.
"""
import base64
import binascii
import json
import sys
from pathlib import Path


def fail(message: str) -> "None":
    raise SystemExit("ARRET: " + message)


def decode_path(value, origin: str) -> bytes:
    if not isinstance(value, str):
        fail(origin + ": path_b64 is not a string")
    try:
        raw = base64.b64decode(value.encode("ascii"), validate=True)
    except (binascii.Error, UnicodeEncodeError):
        fail(origin + ": path_b64 is not valid base64")
    if base64.b64encode(raw).decode("ascii") != value:
        fail(origin + ": path_b64 is not canonical base64")
    if raw == b"":
        fail(origin + ": empty path")
    if raw.startswith(b"/") or b"\0" in raw:
        fail(origin + ": absolute or NUL-bearing path: " + repr(raw))
    parts = raw.replace(b"\\", b"/").split(b"/")
    if any(part in (b"", b".", b"..") for part in parts):
        fail(origin + ": non-canonical path: " + repr(raw))
    return raw


def load_allowed(path: str) -> set:
    allowed = set()
    with open(path, "rb") as handle:
        for number, line in enumerate(handle, 1):
            origin = path + ":" + str(number)
            if not line.strip():
                fail(origin + ": blank line in whitelist")
            try:
                record = json.loads(line.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                fail(origin + ": malformed JSON: " + str(exc))
            if not isinstance(record, dict) or set(record) != {"path_b64"}:
                fail(origin + ": whitelist line must hold path_b64 only")
            raw = decode_path(record["path_b64"], origin)
            if raw in allowed:
                fail(origin + ": duplicate whitelist entry: " + repr(raw))
            allowed.add(raw)
    return allowed


INITIAL_FORBIDDEN = "pre-flight state already carries D/R/C"


def parse_porcelain_z(path_text: str, *, reject_forbidden: bool = True) -> dict:
    """Single cursor, single loop, explicit NUL handling, no second index.

    With reject_forbidden=False the structural parse is identical, but D/R/C
    are recorded instead of refused: a pre-flight snapshot that already holds
    one of them is reported for review, not blamed on the current mission.
    """
    data = Path(path_text).read_bytes()
    if data == b"":
        return {}
    if not data.endswith(b"\0"):
        fail(path_text + ": snapshot is not NUL-terminated")

    fields = data.split(b"\0")
    fields.pop()  # empty field produced by the final NUL

    rows = {}
    cursor = 0
    while cursor < len(fields):
        record = fields[cursor]
        cursor += 1

        if len(record) < 3:
            fail("status record too short: " + repr(record))
        if record[2:3] != b" ":
            fail("status record is not 'XY<space><path>': " + repr(record))
        xy_bytes = record[:2]
        if not xy_bytes.isascii():
            fail("status columns are not ASCII: " + repr(record))
        xy = xy_bytes.decode("ascii")
        if xy[0] == "?" or xy[1] == "?":
            if xy != "??":
                fail("status column '?' must appear on both sides: " + repr(record))

        destination = record[3:]
        if destination == b"":
            fail("status record with an empty path: " + repr(record))

        source = None
        if "R" in xy or "C" in xy:
            if cursor >= len(fields):
                fail("rename/copy without source field: " + repr(record))
            source = fields[cursor]
            cursor += 1
            if source == b"":
                fail("rename/copy with an empty source field: " + repr(record))

        if reject_forbidden and ("D" in xy or "R" in xy or "C" in xy):
            if "D" in xy:
                if source is None:
                    fail("deletion forbidden: " + repr(xy) + " " + repr(destination))
                fail(
                    "deletion forbidden: "
                    + repr(xy)
                    + " "
                    + repr(source)
                    + " -> "
                    + repr(destination)
                )
            fail(
                "rename/copy forbidden: "
                + repr(xy)
                + " "
                + repr(source)
                + " -> "
                + repr(destination)
            )

        if destination in rows:
            fail("duplicate status entry: " + repr(destination))
        rows[destination] = xy
    return rows


def main(argv: list) -> int:
    if len(argv) != 4:
        fail("usage: parse_status.py <before.z> <after.z> <allowed.jsonl>")
    before = parse_porcelain_z(argv[1], reject_forbidden=False)
    initial = sorted(
        raw for raw, xy in before.items() if xy[0] in "DRC" or xy[1] in "DRC"
    )
    if initial:
        for raw in initial:
            print(
                INITIAL_FORBIDDEN + ": " + repr(before[raw]) + " " + repr(raw),
                file=sys.stderr,
            )
        print("ARRET: review the pre-flight state before proceeding", file=sys.stderr)
        return 1

    after = parse_porcelain_z(argv[2])
    allowed = load_allowed(argv[3])

    errors = []

    for raw in sorted(before):
        if raw not in after:
            errors.append("disappeared from status: " + repr(raw))
            continue
        if after[raw][0] != before[raw][0]:
            errors.append(
                "index column changed: "
                + repr(raw)
                + " "
                + before[raw]
                + " -> "
                + after[raw]
            )
        elif after[raw][1] != before[raw][1] and raw not in allowed:
            errors.append(
                "worktree column changed on a non-whitelisted path: "
                + repr(raw)
                + " "
                + before[raw]
                + " -> "
                + after[raw]
            )
    for raw in sorted(after):
        if raw in before:
            continue
        if raw not in allowed:
            errors.append("new status entry not whitelisted: " + repr(raw))
        elif after[raw][0] not in " ?":
            errors.append(
                "new path is staged (index touched): " + repr(raw) + " " + after[raw]
            )

    for message in errors:
        print(message, file=sys.stderr)
    if errors:
        print("NON PROUVE: " + str(len(errors)) + " discrepancy(ies)", file=sys.stderr)
        return 1

    print(
        "PASS: "
        + str(len(before))
        + " pre-existing entrie(s) without D/R/C, "
        + str(len(set(after) - set(before)))
        + " new whitelisted path(s)"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
```

Le parseur tient ses exigences d'une seule structure de contrôle : **un curseur, une boucle**, un avancement explicite après chaque champ consommé, aucune référence à un second index. Le second champ n'est lu que pour `R`/`C`, et il est consommé **avant** l'émission de l'erreur, de sorte qu'un enregistrement suivant ne peut pas être lu à la place de la source.

**Cas testés** (tous exécutés, §H.3) : statut normal ; `D` en X ; `D` en Y ; `AD` ; `MD` ; `R` en X ; `C` en X ; `RM` ; `RD` ; `R` en Y ; `C` en Y ; renommage sans champ source ; nom contenant des espaces ; nom contenant un retour à la ligne ; deux enregistrements consécutifs (absence de désynchronisation) ; NUL final absent ; enregistrement trop court ; séparateur absent ; `?` dans une seule colonne ; champ de chemin vide ; instantané vide. Résultats : §H.3.

### C.9.7 Vérification finale — huit propriétés, un seul script

`verify.sh` évalue **toutes** les propriétés, rapporte chaque échec et ne renvoie 0 que si les huit tiennent.

```bash
#!/usr/bin/env bash
# Checks all eight preservation properties against the two snapshots.
# Usage: verify.sh <repo-root> <workdir> <allowed.jsonl> [--c26-b]
# Read-only. Every property is evaluated; the exit status is 1 if any failed.
set -euo pipefail

usage() { echo "usage: verify.sh <repo-root> <workdir> <allowed.jsonl> [--c26-b]" >&2; exit 2; }
[ "$#" -ge 3 ] && [ "$#" -le 4 ] || usage
REPO=$1
P=$2
ALLOWED=$3
MODE=${4:-}

B="$P/before"
A="$P/after"
FAILED=0

fail() { echo "NON PROUVE: $*" >&2; FAILED=1; }
ok() { echo "PASS: $*"; }

for phase_dir in "$B" "$A"; do
    [ -d "$phase_dir" ] || fail "snapshot directory missing: $phase_dir"
    for name in head branch refs status.z unstaged.patch staged.patch \
                staged-names.z untracked.z untracked.jsonl cli.py stash \
                digests protected.list protected.sha256; do
        [ -f "$phase_dir/$name" ] || fail "snapshot file missing: $phase_dir/$name"
    done
done
[ -f "$ALLOWED" ] || fail "whitelist missing: $ALLOWED"
if [ "$FAILED" -ne 0 ]; then
    echo "NON PROUVE: incomplete snapshots, no further check is meaningful" >&2
    exit 1
fi

# 1. Staging identical, byte for byte.
if cmp -s "$B/staged.patch" "$A/staged.patch" \
   && cmp -s "$B/staged-names.z" "$A/staged-names.z"; then
    ok "staging identical (patch and name-status)"
else
    fail "staged patch or name list differs"
fi

# 2. HEAD and branch unchanged.
if cmp -s "$B/head" "$A/head"; then
    ok "HEAD unchanged"
else
    fail "HEAD changed"
fi
if cmp -s "$B/branch" "$A/branch"; then
    ok "branch unchanged"
else
    fail "branch changed"
fi

# 3. References unchanged.
if cmp -s "$B/refs" "$A/refs"; then
    ok "references unchanged"
else
    fail "refs changed"
fi

# 4. Stash preserved exactly as found (absent stays absent).
if cmp -s "$B/stash" "$A/stash"; then
    ok "stash state preserved"
else
    fail "stash state changed"
fi

# 5. Protected files unchanged.
if cmp -s "$B/protected.sha256" "$A/protected.sha256" \
   && cmp -s "$B/protected.list" "$A/protected.list"; then
    ok "protected files byte-identical"
else
    fail "a protected file changed, disappeared or appeared"
fi

# 6 and 7. Pre-existing untracked entries preserved, no new path off-whitelist.
if python3 "$P/check_manifest.py" "$B/untracked.jsonl" "$A/untracked.jsonl" "$ALLOWED"; then
    ok "untracked manifest preserved, whitelist exact"
else
    fail "untracked manifest check failed"
fi

# 8. No deletion, no rename, no copy, index untouched.
if python3 "$P/parse_status.py" "$B/status.z" "$A/status.z" "$ALLOWED"; then
    ok "status: no D/R/C, index untouched, no unexpected path"
else
    fail "status check failed"
fi

# cli.py: byte identity by default; structural protocol only under D.C26 = B.
if [ "$MODE" = "--c26-b" ]; then
    echo "INFO: D.C26 = B, cli.py byte identity is not applicable; the conditional" >&2
    echo "INFO: insertion-only reconstruction remains to be proven separately." >&2
elif cmp -s "$B/cli.py" "$REPO/cli.py"; then
    ok "cli.py byte-identical"
else
    fail "cli.py is not byte-identical"
fi

if [ "$FAILED" -ne 0 ]; then
    echo "NON PROUVE: at least one preservation property failed" >&2
    exit 1
fi
ok "all eight preservation properties hold"
```

| # | Propriété | Contrôle | Échec |
|---|---|---|---|
| 1 | staging identique octet par octet | `cmp` sur `staged.patch` et `staged-names.z` | index modifié pendant la mission |
| 2 | `HEAD` et branche inchangés | `cmp` sur `head`, `branch` | commit, `reset` ou changement de branche |
| 3 | références inchangées | `cmp` sur `refs` | création/suppression de branche ou de tag |
| 4 | stash préservé selon son état initial | `cmp` sur `stash` | stash créé, appliqué ou supprimé |
| 5 | fichiers protégés inchangés | `cmp` sur `protected.sha256` et `protected.list` | modification, disparition ou réapparition |
| 6 | tous les fichiers non suivis préexistants préservés | `check_manifest.py` | entrée modifiée ou disparue |
| 7 | aucun nouveau chemin hors whitelist | `check_manifest.py` + `parse_status.py` | chemin non autorisé |
| 8 | aucune suppression, aucun renommage, aucun index touché | `parse_status.py` | `D`, `R`, `C` ou colonne X modifiée |

**`cli.py` — preuve principale (cas par défaut).** `cmp -s "$P/before/cli.py" "$REPO/cli.py"` doit réussir. `cli.py` byte-identique prouve : présence de tous les blocs L2, ordre inchangé, contexte inchangé, aucune suppression, aucun déplacement, aucune modification L3. C'est strictement plus fort qu'une recherche de hunks. La présence de `_verify_control`, `run_tcp_control` et du chemin `closed → SUCCESS` peut être vérifiée en plus par `grep -c`, à titre **diagnostique seulement**.

**`cli.py` — protocole conditionnel, non applicable par défaut.** Il ne s'applique **que** si le propriétaire décide `D.C26 = B`. Il n'est pas exécuté par `verify.sh` (qui se contente alors de ne pas exiger l'identité byte à byte) et doit être prouvé séparément :

1. diff `before/cli.py` → `cli.py` final par `difflib.SequenceMatcher(autojunk=False)` sur les lignes ; **toutes** les opcodes doivent être `equal` ou `insert` ; tout `replace` ou `delete` ⇒ **NON PROUVÉ** ;
2. reconstruction depuis `before/cli.py` en appliquant les insertions aux offsets d'opcode, puis comparaison du SHA-256 au `cli.py` final ; écart ⇒ **NON PROUVÉ** ;
3. chaque insertion est encadrée par deux lignes `equal` non vides ; une insertion en tête ou en queue de fichier est refusée ;
4. si L3 doit modifier ou supprimer une ligne existante, le patch n'est pas composé d'insertions pures : **arrêt**, rapport au propriétaire, aucune annonce de préservation.

Ce protocole prouve une propriété **structurelle** du diff — insertions pures et reconstruction byte-identique — et l'absence de modification des lignes L2. Il ne prouve **pas** la correction sémantique du code inséré : ce n'est pas une preuve fonctionnelle, et il ne doit pas être présenté comme telle. Sous `D.C26 = B`, le comportement VERIFY du CLI change réellement : c'est une déviation produit explicite, pas une préservation.

### C.9.8 Ce que ces contrôles ne prouvent pas

Ils prouvent la **non-altération** d'un instantané et l'absence de nouveau chemin hors liste. Ils ne prouvent ni l'origine, ni la légitimité, ni l'intention des modifications déjà présentes au préflight, ni la correction sémantique du contenu produit. Ils ne remplacent pas la revue de code, et ils ne détectent pas un écrivain concurrent qui restaure taille et `mtime` (§C.9.3).

**Distinction de responsabilité.** Les contrôles de §C.9.5 et §C.9.7 sont ceux d'une **future implémentation L3**. La présente mission documentaire ne les a **pas** exécutés sur le dépôt SentinelX : elle a seulement vérifié la non-altération du dépôt (`git status --porcelain`, `git diff --cached` vide, `git rev-parse HEAD`, `sha256sum` des documents de référence) et testé les scripts sur des dépôts jetables sous `/tmp` (§H.3).

## C.10 Windows (B12)

Windows reste **dans le périmètre V1** conformément à D-08 : aucune fonctionnalité L3 n'est déclarée exclue de Windows. L3 n'ajoute aucune primitive POSIX (`pwd`, `geteuid`, `/proc`, `getxattr`, `effective_ids`) et aucun code spécifique à une plateforme ; la couche est purement typée et XML. Les scripts Python de §C.9 n'utilisent que `os`, `stat`, `hashlib`, `json`, `base64` et `pathlib` : `os.O_NOFOLLOW` et `os.O_BINARY` sont lus par `getattr(..., 0)`, donc leur absence sur une plateforme ne casse pas l'import.

La **validation réelle** sous Windows est `[DIFFÉRÉE]` si l'environnement n'est pas disponible : cette différée porte sur la **preuve d'exécution**, jamais sur l'inclusion produit. Un test vérifie l'importabilité des modules sans appel POSIX (mocks de `os.geteuid`/`pwd` en échec si appelés).

## C.11 Écarts de représentation assumés (vs V2.1)

| Élément V2.1 | Représentation 3.3-CLEAN | Justification | Effet sémantique |
|---|---|---|---|
| `port_covered_before/now: bool \| UNKNOWN` (V2.1 §7.2) | `CoverageValue(TRUE, FALSE, UNKNOWN)` | B3 exige un type concret pour les trois valeurs ; `bool \| None` ne distingue pas `False` de « inconnu » de façon sûre | aucun : bijection |
| `target_match`, `protocol_match: bool` (V2.1 §4.2) | `MatchValue(TRUE, FALSE, UNKNOWN)` | un `bool` ne peut pas exprimer l'absence de précédent (cas 1) | aucun : ajout du seul état manquant |
| `comparison: …` (V2.1 §4.2) | `compatibility: …` (V2.1 §7.2) | V2.1 lui-même renomme le champ entre ses sections 4.2 et 7.2 ; 7.2 est retenu | aucun |
| `PortState` (V2.1 §6.2) | `ObservedPortState` dans `core/scan_context.py`, distinct de `detect.tcp_scan.PortState` | A1 possède son propre enum avec `UNCERTAIN` ; le réutiliser créerait une régression A1 | aucun : mapping explicite, A1 intact |
| `ObservationOrigin` porte `protocol`, `state`, `completeness`, `scope_signature` (V2.1 §5.1) | `ObservationOrigin` = provenance + `subject` typé ; `protocol` dérivé du `PortSubject` ; `state`/`run_completeness` portés par l'observation ; `scope_signature` = copie du contexte | B4 : éviter la duplication décisionnelle et le port forcé pour OS/discovery | aucun : même information, une seule source de vérité par champ (§C.3.4) |
| `requested/effective techniques` dans le contexte (V2.1 §5.1) | conservés, avec invariants I1–I5 | la distinction demandé/effectif est nécessaire pour représenter une dégradation | aucun |

Ces écarts sont des **choix de représentation**, pas des changements de décision. Ils sont listés pour que la revue puisse les refuser explicitement.

## C.12 Tests

Les tests sont **prescrits par cette section** ; aucun test L3 n'a été exécuté par la présente mission. §C.12 est la **seule source d'inventaire** ; §E en est une projection sans valeur ajoutée.

| Fichier | Contenu |
|---|---|
| `tests/test_scan_context.py` | enums et immuabilité ; copie défensive d'`options` ; scopes (`1-1024,22,1023-1025 → 1-1025`) ; mapping XML→états ; `HostObservation` sans port et `PortObservation` avec port obligatoire (refus croisé) ; `subject_port` et `protocol` dérivés ; invariants I1–I8 ; `origin_matches_context` (cas conforme et quatre divergences) ; `AuditSessionContext.session_id` requis / `network_id=None` ; `SentinelCycleContext.network_id` requis ; certification par cible (24 fixtures `F01`–`F24`, §C.7.4) ; `assert_nmap_dtd_shape` sur chaque fixture ; implication `certify` ⇒ `_check_tcp_xml` sur `SINGLE_HOST_TCP_FIXTURES` et tableau des critères plus stricts ; une seule exécution ; `ScanInterrupted` propagée sans `RawNmapResult` ; absence d'appel POSIX |
| `tests/test_scan_comparability.py` | `CASE_ROWS` 1..19 (§C.4.4) + inventaire `{1..19}` ; `ENRICH_CASES` 1..14 (§C.4.6) + inventaire `{1..14}` ; invariance d'état de `compare` ; disjonction et exhaustivité des 16 gardes ; `CoverageValue`/`MatchValue` concrets ; `ValueError` sur `subject_port` incohérent ; projection `direction` ; **`VERIFY_CASES` V1..V17** (§C.12.1) + inventaire `{V1..V17}` ; `assess_verify_closure` sans paramètre `enriched` ; `status_effect is NONE` dans tous les cas ; aucun import de `Finding`/`FindingStatus` |
| `tests/test_verify.py` | **inchangé** par défaut (aucun `VERIFY_CASE` n'y est ajouté). Modifié seulement si `D.C26 = B` |
| `tests/test_tcp_scan.py` | adaptateur sur fixtures conformes ; `CLOSED` uniquement depuis `<port>` explicite ; absence et `extraports` jamais `CLOSED` ; complétude de run et attribution testées séparément ; fonction publique inchangée ; A1 non régressé ; un seul `run_process_raw` |
| `tests/test_udp_scan.py` | jamais `COMPLETE` ; message exact sur les deux branches ; absence de revendication de complétude ; Findings identiques ; XML invalide ≠ `[]` silencieux |
| `tests/test_device_fingerprint.py` | fixtures existantes corrigées (attributs racine et `runstats` requis) ; `OS_NO_MATCH` avec `portused` ; `host/os` absent ; discovery `-sn` zéro hôte ; rc/timeout séparés ; une seule exécution |

### C.12.1 `VERIFY_CASES` (V1..V17) — spécification de test

Dix-sept cas, tous sur observations injectées (`fakes only`, V2.1 §12). Un test d'inventaire vérifie que les identifiants couvrent exactement `{V1..V17}`. Sauf mention, le contexte est un `AuditSessionContext` de session `S`, le Finding porte `target_ip = T`, `protocol = TCP`, `target_port = 443`, l'observation courante est `EXPLICIT_PORT_ELEMENT`, `ATTRIBUTED`, `CLOSED`, `run_completeness = COMPLETE`, et le contexte est `COMPLETE` sur le scope contenant 443.

| # | Entrée (écart par rapport au cas de base) | Attendu |
|---|---|---|
| V1 | précédent explicite `OPEN`, technique `TCP_SYN`, `COMPLETE`, `ATTRIBUTED` | `evidence = PROVEN` ; `eligibility = ELIGIBLE` (E7) ; `status_effect = NONE` ; `blockers = {}` ; `enrich` retourne `state = OPEN`, `source = CONFLICT`, raison `STATE_CONFLICT` **et cette valeur n'est pas utilisée** |
| V2 | précédent explicite `CLOSED`, `COMPLETE`, `ATTRIBUTED` | `PROVEN` ; `ELIGIBLE` (E7) ; `NONE` ; `blockers = {}` |
| V3 | précédent `TCP_CONNECT` complet `OPEN` | `PROVEN` ; `OWNER_DECISION_REQUIRED` (E2) ; `blockers = {D07_UPGRADE_AUTOMATIC_FORBIDDEN, C28_TARGETED_VERIFIED_RULE}` |
| V4 | précédent `TCP_SYN` complet, courant `TCP_CONNECT` complet explicite `CLOSED` | `PROVEN` ; `NOT_ELIGIBLE` (E6) ; `TECHNIQUE_DOWNGRADE_CANNOT_CLOSE` |
| V5 | précédent de technique `UNKNOWN` (non `None`) | `PROVEN` ; `NOT_ELIGIBLE` (E9) ; `RELATION_NOT_CLOSING` |
| V6 | courant `INCOMPLETE` avec `<port closed>` explicite attribué | `NOT_PROVEN` (vérification 12) ; `NOT_ELIGIBLE` ; `EVIDENCE_NOT_PROVEN` ; invariant : jamais `ELIGIBLE` |
| V7 | `previous = None`, courant complet explicite `CLOSED` | `PROVEN` ; `OWNER_DECISION_REQUIRED` (E3) ; `{C26_NO_PERSISTED_PREVIOUS}` |
| V8 | Finding `protocol="udp"` (ou `target_port = None`) | `NOT_PROVEN` ; `NOT_PORT_SCOPED_FINDING` ; `relation is None` |
| V9 | courant `CLOSED` mais `attribution = NOT_LISTED` | `NOT_PROVEN` ; `PORT_NOT_ATTRIBUTED` |
| V10 | `context.session_id` ≠ `finding_key.session_id` | `NOT_PROVEN` ; `SESSION_MISMATCH` |
| V11 | `origin.subject.target` ≠ `finding_key.target_ip` | `NOT_PROVEN` ; `TARGET_MISMATCH` |
| V12 | `origin.subject.protocol = UDP` vs Finding `TCP` | `NOT_PROVEN` ; `PROTOCOL_MISMATCH` |
| V13 | `origin.subject.port` ≠ `finding_key.target_port` | `NOT_PROVEN` ; `PORT_MISMATCH` ; `relation = None` (comparaison non exécutée, aucun `ValueError`) |
| V14 | `context` = `SentinelCycleContext` | `NOT_PROVEN` ; `CONTEXT_NOT_AUDIT_SESSION` |
| V15 | `relation` fourni ≠ relation recalculée (12 vérifications satisfaites) | `ValueError` (cohérence jamais supposée) |
| V16 | `previous` d'une autre cible (ou d'un autre protocole) | `PROVEN` ; `NOT_ELIGIBLE` (E5) ; `PREVIOUS_NOT_SAME_SUBJECT` |
| V17 | `origin.context_id` ≠ `context.context_id` (provenance étrangère) | `NOT_PROVEN` ; `ORIGIN_CONTEXT_MISMATCH` |

V1 et V2 diffèrent par l'état antérieur, pas par la preuve : ils montrent que `compare` ne lit jamais `state` et que `ELIGIBLE` ne dépend pas de l'égalité des états. V6, V8–V14 et V17 vérifient que `relation is None` n'empêche ni la décision ni l'absence d'exception.

### C.12.2 Commande de tests ciblés — unique

Cette commande est la **seule** version normative. Elle n'est citée ailleurs que par renvoi à §C.12.2, jamais recopiée : une seconde copie serait une seconde source.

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
    tests/test_cli_doctor.py
```

- **Un seul** `HOME` temporaire, supprimé par `trap`. **Aucune** construction `bash -c` : elle n'est pas nécessaire, donc elle n'existe pas.
- Cinq fichiers de tests L3/adaptateurs + dix régressions ciblées. **Aucun** doublon, **aucune** suite complète, **aucun** `tests/test_verify.py`.
- `tests/test_verify.py` n'est ajouté à cette liste **que** si `D.C26 = B` autorise sa modification ; par défaut il reste inchangé et non exécuté par cette commande, puisque les cas VERIFY sont couverts par `tests/test_scan_comparability.py`.
- Aucun scan réseau réel, aucun privilège, aucune élévation.

## C.13 Critères d'acceptation (C1–C25, démontrables uniquement)

Chaque critère est vérifiable par un artefact nommé. **Aucun ne dépend d'une décision non tranchée** : C26, C27 et C28 sont des arbitrages (§D), pas des critères. La branche conditionnelle `D.C26 = B` n'est pas un critère : elle n'est évaluée que si le propriétaire l'a décidée, et elle reste, même alors, une preuve structurelle.

| # | Critère | Preuve |
|---|---|---|
| C1 | Enums, dataclasses `frozen`/`slots`, collections immuables, `options` copiées et limitées aux options sémantiques | `test_scan_context.py` |
| C2 | `HostObservation` refuse un sujet port ; `PortObservation` refuse un sujet hôte ; `subject_port` et `protocol` dérivés uniques | `test_scan_context.py` |
| C3 | Scopes canoniques compacts, inclusion sans expansion, scope invalide → `UNKNOWN` | `test_scan_context.py` |
| C4 | `compare` pure, sans lecture de `state` (test d'invariance) | `test_scan_comparability.py` |
| C5 | 16 gardes disjointes et exhaustives ; `CASE_ROWS` `{1..19}` complet ; aucune cellule non résolue | `CASE_ROWS` + inventaire |
| C6 | `previous=None` évalué en premier, sans appel à `S`/`T`/`C` ; `cov_now` calculée, `cov_before = UNKNOWN` | test dédié (espion) + cas 1 |
| C7 | Couvertures calculées indépendamment : une signature courante invalide n'efface pas `in(prev)` | cas 5 + test dédié |
| C8 | `CoverageValue`/`MatchValue` sont des enums concrets ; aucune colonne `bool`/`str` | test de type |
| C9 | `enrich` ne recalcule pas la relation, ne décide pas du statut ; 12 étapes exclusives ; `ENRICH_CASES` `{1..14}` | `ENRICH_CASES` + inventaire |
| C10 | `EQUAL_SAME_STATE` ⇔ égalité réelle ; `STATE_CONFLICT` ⇔ deux états adoptables différents ; état non adoptable ⇒ `CURRENT_NOT_PROVEN`/`EQUAL_CURRENT_NOT_PROVEN` ; `CONFLICT` seulement aux étapes 5 et 10 | cas 5, 8, 11, 12 |
| C11 | `assess_verify_closure` n'accepte pas `enriched` et lit `observation.state` | signature + V1 |
| C12 | Aucune clôture dérivée d'une absence de `<port>`, d'`extraports`, d'un run incomplet, d'une technique `UNKNOWN` ou de `previous=None` | V5/V6/V7 + fixtures F07/F02 |
| C13 | D-07 : `CURRENT_UPGRADE` ne produit jamais de transition automatique (`blockers` contient `D07_UPGRADE_AUTOMATIC_FORBIDDEN`, éligibilité non `ELIGIBLE`) | V3 |
| C14 | `status_effect` vaut `NONE` dans tous les cas L3 ; aucun import de `Finding`/`FindingStatus` dans les deux modules | test d'import + V1..V17 |
| C15 | Concordance session/cible/protocole/port/contexte/provenance prouvée par des tests négatifs distincts | V10–V14, V17 |
| C16 | Complétude certifiée **par cible** ; `process_finished` distinct de `coverage_certified` ; comptabilité par hôte | fixtures F08, F09, F22, F23, F24 |
| C17 | `CLOSED` uniquement depuis `<port><state state="closed">` explicite ; `extraports` non attribuable | fixtures F01, F07 |
| C18 | Fixtures conformes au vérificateur structurel interne ; aucune validation externe requise ; limites du vérificateur documentées | `assert_nmap_dtd_shape` |
| C19 | Cohérence croisée : sur `SINGLE_HOST_TCP_FIXTURES`, `coverage_certified` ⇒ `_check_tcp_xml` passe ; aucune équivalence affirmée | test dédié + tableau §C.7.5 |
| C20 | UDP : message exact unique, aucun `COMPLETE`, aucune revendication de couverture | `test_udp_scan.py` |
| C21 | Une seule exécution `run_process_raw` par scan ; Findings identiques aux fonctions publiques actuelles | compteur d'appels + régression |
| C22 | A1 non régressé ; `detect.tcp_scan.PortState`/`HostTcpObservation` inchangés | régressions A1 |
| C23 | Aucun changement de `Finding`, `FindingStatus`, `scan_outcomes`, schéma, `database.py`, `platform_runtime.py`, `process_control.py`, `storage_paths.py`, `user_paths.py` | `git diff` |
| C24 | `cli.py` byte-identique | `cmp` de §C.9.7 ; sinon **NON PROUVÉ** |
| C25 | Git : `HEAD`/branche/références inchangés ; staging byte-identique ; aucune suppression ni renommage ; chemins hors listes inchangés ; handoff seul nouveau fichier de `agent-exchange/` ; manifeste antérieur préservé | `verify.sh` de §C.9.7 |

## C.14 Risques et conditions d'arrêt

**Risques et mitigations :**

| Risque | Mitigation |
|---|---|
| régression A1 (`PortState`, `HostTcpObservation`) | types distincts, adaptateurs, régressions A1 (C22) |
| deux gates TCP divergents | C19 : implication unique documentée, aucune équivalence |
| surpromesse UDP | C20 : message unique, `completeness != COMPLETE` |
| provenance fictive depuis `session["profile"]` | interdit : `technique_effective` vient du XML corroboré par l'argv |
| immuabilité factice | C1 : `FrozenInstanceError`, copie défensive, mapping non référencé |
| modification de contrat public | C21, C23 |
| `cli.py` modifié par effraction | C24, C25, `verify.sh` |
| confusion preuve / éligibilité | C11, C13, C14 |

**Arrêt immédiat et rapport au propriétaire si :** modification de `Finding`/`FindingStatus`/`scan_outcomes`/schéma/persistance/fonctions publiques ; implémentation du gate SCAN-01 ; UDP déclaré `COMPLETE` ; technique antérieure déduite d'un profil ; `RawNmapResult` fabriqué après `ScanInterrupted` ; scan réel ou élévation de privilège ; suppression, renommage ou staging modifié ; `cli.py` non byte-identique sans `D.C26 = B` ; handoff présent au préflight ; règle VERIFY introduite sans décision ; test A1/VERIFY échouant sans explication ; `coverage_certified` calculé sur un agrégat multi-hôtes.

## C.15 Estimation

Seule table d'estimation du document. Elle porte sur l'**implémentation L3**, pas sur la rédaction.

| Zone | Ampleur |
|---|---|
| `core/scan_context.py` | ~350–450 lignes |
| `core/scan_comparability.py` | ~300–380 lignes |
| README module | ~25 lignes |
| Adaptateurs scanners (3 fichiers) | ~160–230 lignes ajoutées |
| `cli.py` | **0** par défaut ; ~40–60 si `D.C26 = B` |
| Tests | ~750–950 lignes |
| **Total** | **~1 585–2 035 lignes**, sans refactorisation |

## C.16 Prompt destiné à l'implémenteur

> **Contexte.** Branche `a4-arena`, HEAD `095f023...` au moment de la rédaction ; L0 (`43fea29`) et L1 (`095f023`) livrés ; L2 présent en modifications locales non commitées (`cli.py`, `core/dependencies.py`, `tests/test_cli_doctor.py`, `tests/test_dependencies.py`). Capturer l'état réel avant toute édition ; ne jamais remplacer le préflight par ces valeurs.
>
> **Décisions acquises.** D-01 à D-12, sans extension. **D-07 interdit seulement la transition automatique CONNECT→SYN vers `VERIFIED`.** Windows reste V1 (D-08). `D.C26`, `D.C27`, `D.C28` ne sont **pas** tranchées : ne pas les trancher, les signaler.
>
> **À produire.** `core/scan_context.py` (types, scopes, invariants, certification XML par cible, adaptateurs), `core/scan_comparability.py` (`compare`, `enrich`, `assess_verify_closure` purs, `status_effect = NONE`), adaptateurs TCP/UDP/discovery/OS, message UDP corrigé. **Aucune persistance, aucun scan réel, aucune écriture de statut, aucun commit.**
>
> **Interdits.** Modifier `Finding`, `FindingStatus`, `scan_outcomes`, le schéma, `core/database.py`, `platform_runtime.py`, `process_control.py`, les fonctions publiques des scanners. Modifier `cli.py` ou `tests/test_verify.py` sans décision propriétaire `D.C26 = B`. Ajouter tout autre fichier sous `agent-exchange/` que le handoff exact, et seulement s'il est absent au préflight. Déduire une technique du profil. Déduire `CLOSED` d'une absence, d'un agrégat ou d'un `portused`. Relancer Nmap pour le contexte. Utiliser `enriched.state` comme preuve. Confondre `evidence_assessment` et `status_eligibility`.
>
> **Ordre.** (0) préflight Git complet (§C.9.5, phase `before`) + lecture V2.1 §4/§5/§6/§7/§13 + code A1/VERIFY ; (1) types, scopes, contextes, invariants ; (2) certification XML par cible + 24 fixtures + vérificateur structurel ; (3) `compare`/`enrich` + `CASE_ROWS`/`ENRICH_CASES` ; (4) `assess_verify_closure` + `VERIFY_CASES` ; (5) adaptateurs (une seule exécution) ; (6) message UDP ; (7) commande de §C.12.2 + capture `after` + `verify.sh`.
>
> **Rapport.** Commandes exécutées, résultat exact, preuves C1–C25, statut des décisions `D.C26`/`D.C27`/`D.C28`, résultat de `verify.sh` (`PASS` ou `NON PROUVÉ`), limites, absence de commit/push. Le seul fichier nouveau autorisé est `agent-exchange/tool-01/TOOL-01-L3-HANDOFF-DELIVERY.md`.

---

# D. Arbitrages propriétaire

Aucune de ces décisions n'est tranchée par ce document. L'implémenteur ne les applique pas. Aucune n'est un critère d'acceptation.

### D.C26 — Restriction générale du VERIFY réel avant L4 (proposition, **non** D-07)

**Question.** Sans persistance d'observation antérieure, `previous = None` et la technique antérieure est `UNKNOWN`. Faut-il :

- **A (recommandé par ce plan, aligné sur V2.1 §4.4 cas 5, mais non approuvé)** : le contrôle est non concluant pour le cycle de vie ; `evidence_assessment = PROVEN` si les 12 vérifications passent, mais `status_eligibility = OWNER_DECISION_REQUIRED` et blocker `C26_NO_PERSISTED_PREVIOUS` ; aucune fermeture réelle avant L4. `cli.py` reste byte-identique ; L3 ne livre que la fonction pure.
- **B** : déviation produit explicite — un `CLOSED` courant, complet, explicitement attribué et prouvé autorise la clôture malgré une technique antérieure `UNKNOWN`. Sous B, E3 produirait `ELIGIBLE` ; `cli.py` devrait être modifié (insertion d'un garde amont, `closed → SUCCESS` conservé) et le protocole d'insertions pures de §C.9.7 s'appliquerait, avec `tests/test_verify.py` modifié.
- **C** : une source de provenance antérieure **déjà existante**, vérifiable et spécifique au Finding (à nommer par le propriétaire). Si aucune n'est identifiée, C est inapplicable.

**Conséquences.** A conserve strictement le comportement actuel et ne livre aucune clôture nouvelle ; B modifie le comportement fonctionnel de VERIFY (donc doit être une décision explicite, jamais une « préservation ») ; C ne peut être retenue que sur un fait vérifié.

**En l'absence d'arbitrage**, le plan applique E3 (`OWNER_DECISION_REQUIRED`), `status_effect = NONE`, `cli.py` inchangé. Ce n'est pas une décision produit : c'est l'absence de décision, rendue explicite.

### D.C27 — Politique de fusion quand complétude globale et preuve locale divergent

Cas direct : précédent SYN globalement `INCOMPLETE` mais explicitement attribué pour le port, courant CONNECT `COMPLETE` et attribué pour le même port (cas 17 de §C.4.4), et le symétrique (cas 15).

| Politique | Effet sur `compare` (étapes 15/17) | Effet sur `enrich` | Effet sur VERIFY | Conséquence |
|---|---|---|---|---|
| **A — précédent dominant** | dominance `PREVIOUS_DOMINATES`, raison inchangée | état précédent conservé | aucune clôture issue du courant | référence stable ; l'observation la plus récente ne devient jamais consolidée, même meilleure techniquement |
| **B — courant dominant si preuve locale** | dominance `CURRENT_DOMINATES`, raison inchangée | état courant adopté si `adoptable` | clôture possible si §C.6.3 satisfait | consolidation sensible aux preuves par port ; un run globalement incomplet peut faire évoluer l'état consolidé |
| **C — aucune dominance automatique (spécifiée par ce plan)** | dominance `UNKNOWN`, `R_COMPLETENESS_CONFLICT` | état précédent conservé, `COMPLETENESS_CONFLICT` | `status_eligibility = OWNER_DECISION_REQUIRED`, blocker `C27_COMPLETENESS_CONFLICT` | aucune perte silencieuse, aucune inférence ; conflit signalé jusqu'à arbitrage |

**Statut exact.** C est le **seul comportement spécifié** par cette révision : la procédure §C.4.3 et les cas 15/17 l'implémentent, et les tests n'attendent rien d'autre. A et B sont des **variantes non spécifiées** : elles ne sont ni implémentées, ni testées, et ne pourraient l'être qu'après décision propriétaire **puis** révision documentaire des étapes 15/17, de `enrich`, des cas littéraux 15/17, des `VERIFY_CASES` correspondants et des critères C9/C10.

C est un choix de comportement **interne à la fonction pure**, pas une décision produit approuvée. En L3, il ne modifie aucun statut et n'écrit aucun stockage — ce qui n'implique pas un « coût d'erreur nul » en général, seulement l'absence d'effet observable en L3.

### D.C28 — VERIFY CONNECT→SYN : verdict ciblé — **arbitrage déjà réservé par V2.1 §15.A.6**

Cet arbitrage n'est **pas** une proposition de ce plan. V2.1 §15.A.6 le liste parmi les décisions bloquantes : « Règle de VERIFY pour upgrade CONNECT→SYN : quand un contrôle ciblé plus fort peut terminer le Finding en VERIFIED ». Il reste **non tranché**.

D-07 couvre uniquement l'interdiction de la transition **automatique** ; elle ne décide pas si un `VERIFIED` ciblé, sous conditions explicitement approuvées, est admissible. Le repère local `C28` n'existe que pour les références croisées : il n'ajoute aucune décision et n'a aucune autorité propre. L3 se contente de signaler `D07_UPGRADE_AUTOMATIC_FORBIDDEN` et `C28_TARGETED_VERIFIED_RULE` avec `OWNER_DECISION_REQUIRED`.

---

# E. Tests ajoutés ou modifiés

Projection de §C.12 — **aucune valeur d'inventaire n'est répétée ici** : les comptes, identifiants de cas et contenus font foi en §C.12, §C.4.4, §C.4.6, §C.7.4 et §C.12.1.

| Fichier | Statut | Rattachement |
|---|---|---|
| `tests/test_scan_context.py` | **Nouveau** | C1–C3, C16–C19, C21 |
| `tests/test_scan_comparability.py` | **Nouveau** | C4–C15 |
| `tests/test_verify.py` | **Inchangé** par défaut ; modifié **seulement si `D.C26 = B`** | C11–C15 |
| `tests/test_tcp_scan.py` | **Modifié** | C17, C21, C22 |
| `tests/test_udp_scan.py` | **Modifié** | C20 |
| `tests/test_device_fingerprint.py` | **Modifié** | C16, C18, C21 |

**Tests supprimés : aucun.** Aucune assertion affaiblie. Les tests existants qui affirment le texte `UDP scan complete` sont **remplacés** par l'assertion du nouveau message exact : c'est un changement d'attente exigé par B10, pas un contournement.

---

# F. Conformité à TOOL-01 V2.1

Référentiel vérifié : SHA-256 `27105adbdfb782935a8d59cce91882f1b426620cbe5cb29ece1dfb02d29bda5a`.

| Exigence V2.1 | Révision 3.3-CLEAN | Verdict |
|---|---|---|
| V2.1 §4.1 données par observation (`protocol`, `effective_technique`, `port`, `state`, `completeness`, `scope`, `origin_ref`, timestamp) | `PortObservation` + `ObservationOrigin` + `PortSubject` couvrent tous les champs ; `protocol` dérivé du sujet | conforme |
| V2.1 §4.2 `ObservationRelation` (9 champs + `reason`) | 10 champs, `target_match`/`protocol_match` restaurés, `reason` enum stable | conforme (+ tri-état justifié §C.11) |
| V2.1 §4.2 `compare` pure ; `enrich` reçoit la relation et ne la recalcule pas | imposé et testé | conforme |
| V2.1 §4.3 port comparé sans égalité des scopes globaux ; sous-scope | cas 19 (`CURRENT_SUBSET` → `COMPARABLE`) | conforme |
| V2.1 §4.3 SYN/CONNECT non « égaux » | `R_CURRENT_UPGRADE`/`R_CURRENT_DOWNGRADE`, dominance opposée | conforme |
| V2.1 §4.3 port hors périmètre ou non attribué → `INSUFFICIENT`/`UNKNOWN`, jamais fermé | étapes 7 et 10 ; C12 | conforme |
| V2.1 §4.3 protocole différent → incomparable | étape 3, scope forcé `UNKNOWN` | conforme |
| V2.1 §4.3 contexte absent/incomplet → `UNKNOWN`/`INSUFFICIENT`, aucune absence déduite | étapes 1, 8, 16 | conforme |
| V2.1 §4.4 cas 1 (FULL→port unique) | cas 19 + V1 | conforme |
| V2.1 §4.4 cas 2 (SYN→CONNECT) | cas 13 + V4 (jamais de clôture) | conforme |
| V2.1 §4.4 cas 3 (CONNECT→SYN) | cas 12 + V3 + `D.C28` (arbitrage réservé) | conforme, décision non présumée |
| V2.1 §4.4 cas 4 (protocole différent) | cas 3 | conforme |
| V2.1 §4.4 cas 5 (contexte inconnu/incomplet) | cas 1/8/16 + V7 + `D.C26` | conforme, décision non présumée |
| V2.1 §5.1 contextes Audit/Sentinel, `session_id` vs `network_id`, `run_session_id` non inventé | §C.3.3, invariants I8 | conforme (T01/T02) |
| V2.1 §5.2 contexte hôte obligatoire même `ports=[]` ; observations par port enfants | `HostObservation` distincte, aucun port forcé, aucun contexte inventé | conforme (T14 préparé) |
| V2.1 §5.3 scopes compacts, fusion d'intervalles sans expansion | `normalize_ports`/`scope_contains` | conforme (T03) |
| V2.1 §6.1 `RawNmapResult` non cassant, wrappers internes | adaptateur interne, signatures publiques inchangées | conforme |
| V2.1 §6.2 états exacts (`Technique`, `Completeness`, `PortState`) | enums §C.3.1 ; distinction avec `detect.tcp_scan.PortState` | conforme |
| V2.1 §6.2 `-sn` rc0/runstats/hosts up=0 = `COMPLETE` distinct d'un XML absent | matrice §C.7.3 (fixtures F20, F21) | conforme (T10) |
| V2.1 §6.2 OS rc≠0/timeout vs rc0 sans match | matrice §C.7.3 + `OsOutcome` (F18) | conforme (T11) |
| V2.1 §6.3 gate UDP : aucun `COMPLETE` sans SCAN-01 ; `extraports` valide sans `extrareasons` | §C.8 + §C.7.2 (F02, F03) | conforme (T09) |
| V2.1 §7.1 trois questions distinctes | §C.5.1 | conforme |
| V2.1 §7.3 aucune dégradation d'une observation supérieure ; pas de rang inter-protocoles | étapes 13/14/15 ; `T` ne classe jamais TCP vs UDP/OS/discovery | conforme |
| V2.1 §7.4 VERIFY lié au Finding et à la session ; `verify_ports ⊆ initial_scope` ; protocole/scope inconnu → `PARTIAL`/`UNKNOWN`, aucun `VERIFIED` automatique | `FindingKey`, vérifications 1–8, éligibilité E1–E9 | conforme |
| V2.1 §12 L3 : « fakes only » | aucun test d'intégration CLI ; V1–V17 sur observations injectées | conforme |
| V2.1 §12 L3 : gate SCAN-01 = dépendance UDP `COMPLETE` | non implémenté, non contourné | conforme |
| V2.1 §13 T01–T11 | couverts par les tests listés | conforme |
| V2.1 §15.A.6 arbitrage VERIFY upgrade | `D.C28`, non tranché, repère local seulement | conforme |
| O-07/O-08 (provenance conservée, comparaisons incompatibles bloquées) | `enrich` conservateur, `NOT_COMPARABLE` explicite | conforme |
| O-11/D-08 Windows V1 | §C.10 | conforme |
| D-10 version Nmap hors comparabilité | `tool_version` diagnostique, jamais dans la relation | conforme |
| Contrats publics (`List[Finding]`, `scan_outcomes` 4 colonnes, T20 JSON) | aucun changement | conforme |

**Écarts assumés et documentés** : §C.11 (représentations `CoverageValue`/`MatchValue`/`ObservedPortState`, provenance non dupliquée décisionnellement). Aucun écart de périmètre, aucune décision ajoutée ou modifiée.

**Point de vigilance pour la revue.** V2.1 §12 liste « VERIFY » parmi les fichiers du lot L3. Cette révision l'interprète comme « la fonction de décision utilisée par VERIFY, testée avec fakes », conformément au « fakes only » de la même ligne et à l'absence de persistance avant L4. Un câblage CLI en L3 relèverait de `D.C26 = B`, pas d'une lecture implicite.

---

# G. Matrice de cohérence interne

Chaque domaine est vérifié sur cinq plans : définition normative, implémentation prévue, test associé, critère d'acceptation, conformité V2.1.

| Domaine | Contrôles | Verdict | Preuve |
|---|---|---|---|
| **VERIFY** | preuve technique (12 vérifications) · éligibilité (E1–E9) · C26 · D-07 · C28 | cohérent : deux dimensions indépendantes, `status_effect = NONE`, blockers disjoints par condition | §C.6, V1–V9, C11–C15 |
| **Finding** | session · cible · protocole · port · contexte · provenance | cohérent : six vérifications distinctes, une par identité, plus le rattachement d'origine | §C.6.3 (3–7), V10–V14, V17, C15 |
| **`compare`** | table décisionnelle · valeurs de retour · cas littéraux | cohérent : 16 étapes disjointes/exhaustives, 19 cas instanciés, 17 `ReasonCode`, couvertures indépendantes | §C.4.3–C.4.4, C5–C8 |
| **`enrich`** | adoptabilité · dominance · raisons · `source` · `changed` | cohérent : 12 étapes exclusives, 14 cas, 12 raisons, `CONFLICT` seulement sur divergence prouvée | §C.4.5–C.4.6, C9–C10 |
| **C27** | comportement provisoire · options · tests | cohérent : une seule procédure spécifiée (C) ; A/B explicitement non spécifiées, non testées | §C.4.3 (étapes 15/17), §D.C27 |
| **Contextes** | Audit/Sentinel · OS/discovery · source de vérité | cohérent : `protocol` nullable, invariants I1–I8, table de source de vérité, `origin_matches_context` | §C.3.3–C.3.4, C1–C2 |
| **XML** | processus · couverture · cible · port · agrégats · exceptions | cohérent : `process_finished` ≠ `coverage_certified`, comptabilité par hôte, 24 fixtures nommées, 12 dans la famille, vérificateur structurel limité, implication unique | §C.7, C16–C19 |
| **Git** | scripts fournis · chemins exacts · staging · L2 | cohérent : cinq scripts exécutables, `mktemp` unique, whitelist JSONL exacte, une capture pour deux phases, `cli.py` byte-identique par défaut | §C.9, C24–C25 |
| **Tests** | cas paramétrés · inventaires · chemins conditionnels | cohérent : `CASE_ROWS` `{1..19}`, `ENRICH_CASES` `{1..14}`, `VERIFY_CASES` `{V1..V17}`, `F01..F24`, commande unique en §C.12.2, `tests/test_verify.py` inchangé par défaut partout | §C.12, §E |
| **V2.1** | sections pertinentes · aucune décision étendue | cohérent : 4, 5, 6, 7, 12, 13, 15 couvertes ; D-01 à D-12 non rouvertes | §F |

**Contrôles de non-régression documentaire** (résultats mesurés en §H.3) :

1. Chaque `ClosureCheck` a un code d'échec nommé, un cas de test et un critère (12 codes, 12 vérifications).
2. Chaque `ReasonCode` apparaît dans au moins un cas littéral ; chaque `EnrichReasonCode` apparaît dans exactement une étape et au moins un cas.
3. Chaque étape de `compare` est atteinte par au moins un cas littéral (mapping §C.4.4) ; chaque étape d'`enrich` aussi (§C.4.6).
4. Chaque `Blocker` a une condition, une nature (approuvée / réservée / proposition / technique) et un cas de test.
5. Aucun critère C1–C25 ne dépend de `D.C26`, `D.C27` ou `D.C28`.
6. Tous les chemins conditionnels (`cli.py`, `tests/test_verify.py`) sont décrits de façon identique en §C.2.4, §C.9.1, §C.12, §C.13 (C24), §C.16 et §E.
7. Aucune occurrence de `enriched` comme entrée de `assess_verify_closure`, ni de `state` lu par `compare`.
8. Aucune revendication de conformité DTD complète, ni d'équivalence `_check_tcp_xml` ⇔ `coverage_certified`.
9. Une seule commande de tests, en §C.12.2 ; les autres sections y renvoient sans la recopier.
10. Une seule version de chaque tableau normatif ; aucun tableau d'inventaire en double.
11. Toutes les références `§` internes pointent vers une section existante.

---

# H. Confirmations, limites et rapport

### H.1 Fichiers

**Un seul fichier écrit dans le dépôt** : `agent-exchange/tool-01/TOOL-01-L3-AUDIT-Freebuff-3.3-CLEAN.md` (celui-ci). Aucun autre fichier créé, modifié, renommé ou supprimé — en particulier ni `TOOL-01-L3-AUDIT-Freebuff.md` (resté `f60d84b5…bb842`), ni `TOOL-01-L3-IMPLEMENTATION-PLAN.md` (resté `55d1810…48a4a4`), ni `TOOL-01-ARCHITECTURE-PROPOSAL-V2.1.md` (resté `27105ad…bda5a`).

Les cinq scripts de §C.9 sont **fournis dans ce document**, pas créés dans le dépôt. Les fichiers temporaires de vérification ont été créés sous `/tmp` uniquement.

### H.2 Périmètre et Git

- Aucun code source modifié (`cli.py`, `detect/*`, `core/*`, `recon/*`, `sentinel/*`, `reports/*`, `cleanup/*`) ; aucun test créé ou modifié dans le dépôt ; aucun schéma, aucune migration, aucune persistance.
- Aucun document canonique modifié (`docs/MASTER-REFERENCE.md`, `docs/IMPLEMENTATION-TRACKING.md` restent dans leur état préexistant).
- Aucun commit, push, changement de branche, tag, stash, `reset`, `checkout`, `restore` ou `clean` ; **aucune opération d'index** (`git diff --cached` vide avant et après).
- `HEAD` inchangé : `095f02358239bf627ddedb95a2b5a71460f88305`, branche `a4-arena`.
- Aucun scan réseau, aucun `sudo`/`setcap`/`NMAP_PRIVILEGED`, aucune suite générale TOOL-01, aucune implémentation L3 commencée.

### H.3 Vérifications réellement exécutées, et celles qui ne le sont pas

**Exécuté par cette mission (hors dépôt, sous `/tmp` uniquement) :**

| Vérification | Méthode | Résultat |
|---|---|---|
| Syntaxe des scripts Python | `python3 -m py_compile` sur `hash_untracked.py`, `check_manifest.py`, `parse_status.py` | passée |
| Syntaxe des scripts shell | `bash -n` sur `capture.sh`, `verify.sh` | passée |
| Parseur `-z` : 23 assertions (statuts, `D`/`R`/`C` en X et Y, `AD`, `MD`, `RM`, `RD`, espaces, retour à la ligne, NUL absent, enregistrement court, séparateur absent, `?` d'un seul côté, chemin vide, instantané vide, absence de désynchronisation, contenu du message de renommage) | harnais d'assertions important `parse_status.py` | 23/23 conformes |
| `parse_status.py` : 9 scénarios de validation (inchangé, nouveau autorisé, nouveau refusé, disparition, chemin indexé, colonne X modifiée, colonne Y hors whitelist, colonne Y autorisée, état initial porteur de `D/R/C`) | exécution en sous-processus | 9/9 conformes |
| `hash_untracked.py` : 6 assertions (exécution nominale, types fichier et lien symbolique, répertoire agrégé, NUL absent, doublon, traversée `..`) | exécution sur arborescence jetable | 6/6 conformes |
| `check_manifest.py` : 10 assertions (identique, modification, absence de PASS en cas d'échec, disparition, disparition malgré nouveau chemin autorisé, nouveau non autorisé, nouveau autorisé, clés manquantes, base64 invalide, clé surnuméraire dans la whitelist) | exécution en sous-processus | 10/10 conformes |
| Bout en bout `capture.sh` + `verify.sh` sur dépôt jetable | 7 exécutions : 1 conforme, 5 violations (suppression, renommage, chemin non autorisé, `cli.py` modifié, staging touché), 1 retour à l'état conforme | PASS attendu, puis `NON PROUVÉ` attendu pour chaque violation |
| Non-altération du dépôt SentinelX | `git rev-parse HEAD`, `git rev-parse --abbrev-ref HEAD`, `git status --porcelain=v1 --untracked-files=all`, `git diff --cached`, `sha256sum` des trois documents | inchangés |
| Ordre des champs `git status --porcelain=v1 -z` | dépôt jetable, `git mv` puis lecture octet par octet | `R  <destination>\0<source>\0` |

Total des assertions exécutées sur les scripts : **48** (23 parseur + 9 validation + 6 manifeste d'entrée + 10 vérification de manifeste).

**Documenté mais non exécuté — à ne pas lire comme un résultat :**

1. **Aucun test L3 n'a été exécuté.** Les tests de §C.12 sont prescrits, pas réalisés ; la commande de §C.12.2 n'a pas été lancée (les modules qu'elle cible n'existent pas encore). Aucun résultat de test L3 n'est annoncé.
2. **Aucune validation XML réelle** sur une sortie Nmap : les critères sont spécifiés à partir du code existant. Le vérificateur structurel interne ne couvre qu'un sous-ensemble de la DTD (§C.7.4).
3. **`_check_tcp_xml`** : comportement **lu** dans `detect/tcp_scan.py`, non exécuté. L'implication de §C.7.5 n'est pas vérifiée expérimentalement.
4. **Aucune vérification Windows** ; validation réelle différée (D-08), sans exclusion du périmètre.
5. **Aucun scan réseau**, aucune élévation de privilège.
6. Les constats portent sur l'état du dépôt au **2026-11-29** (HEAD `095f023`) ; tout préflight d'implémentation doit les revérifier.

**Le plan n'est pas approuvé** et ne vaut pas autorisation de commencer L3. La recopie de la partie normative dans `TOOL-01-L3-IMPLEMENTATION-PLAN.md` n'a pas été faite : elle requiert une autorisation distincte du propriétaire.

### H.4 Empreinte du présent document

Un document ne peut pas contenir sa propre empreinte. Le SHA-256, le nombre de lignes et la taille en octets sont mesurés après écriture et consignés dans le rapport de transmission ; ils se recomposent par :

```bash
sha256sum agent-exchange/tool-01/TOOL-01-L3-AUDIT-Freebuff-3.3-CLEAN.md
wc -l -c agent-exchange/tool-01/TOOL-01-L3-AUDIT-Freebuff-3.3-CLEAN.md
tail -c 1 agent-exchange/tool-01/TOOL-01-L3-AUDIT-Freebuff-3.3-CLEAN.md | od -An -c
```

---

*Document de planification (révision 3.3-CLEAN). Aucun code, test, schéma, document canonique, commit, push ou branche modifié. Aucun scan réseau. L3 n'a pas été commencé. Ce plan n'est pas approuvé ; C26, C27 et C28 restent non tranchés.*
