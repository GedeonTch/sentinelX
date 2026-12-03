# SENTINELX — TOOL-01 — Plan d'implémentation L3 (révision 3.2)

> **Continuité de version.** La révision 3.2 remplace le plan 3.1 après revue croisée des réserves B1–B12. Les décisions propriétaires existantes restent inchangées ; les propositions ci-dessous sont clairement séparées et ne valent pas approbation.

**Destinataires :** propriétaire SentinelX, ChatGPT, modèle implémenteur
**Nature :** plan de transmission — **aucune implémentation L3 réalisée**
**Date :** 2026-11-29
**Branche :** `a4-arena`
**Référentiel unique :** `TOOL-01-ARCHITECTURE-PROPOSAL-V2.1.md`, SHA-256 `27105adbdfb782935a8d59cce91882f1b426620cbe5cb29ece1dfb02d29bda5a`

## 0. Portée et statut des éléments

**État du livrable :** proposition documentaire révision 3.2, prête pour revue indépendante ; elle n'est ni approuvée ni autorisation de démarrer L3. Les arbitrages C26/C27/C28 restent à la décision du propriétaire.

| Catégorie | Portée dans ce plan |
|---|---|
| **Décisions déjà approuvées** | D-01 à D-12, telles que consignées dans le plan L2 et alignées avec TOOL-01 V2.1 ; elles ne sont ni rouvertes ni étendues. |
| **Corrections techniques nécessaires** | Règles déterministes de comparabilité, traitement XML/complétude, vérifications de préservation Git et tests proposés pour rendre l'exécution contrôlable. Ces détails n'ajoutent pas de décision produit. |
| **Propositions soumises au propriétaire** | Toute règle de cycle de vie VERIFY qui n'est pas couverte par D-07, et toute politique de dominance où les faits ne permettent pas une preuve ordonnée. C26, C27 et C28 sont marquées explicitement et ne doivent pas être implémentées avant arbitrage. |

### Révision 3.2 — registre des réserves B1–B12

| Réserve | Traitement |
|---|---|
| B1 | `compare`, `enrich` et VERIFY ont des responsabilités distinctes ; VERIFY peut lire l'observation courante, sans prendre `enrich.state` pour une preuve suffisante ; cas de test détaillés §6.2.7 et §6.4. |
| B2 | La complétude du run, l'attribution locale d'un port et la preuve d'état sont indépendantes ; conflit explicite SYN/CONNECT proposé à arbitrage C27, pas de préférence automatique par complétude globale. |
| B3 | Table de vérité normalisée, `previous=None` premier, `UNKNOWN` avant complétude, coverage typée `CoverageValue` (TRUE/FALSE/UNKNOWN), raisons stables sans doublons. |
| B4 | Modèle minimal : contexte de run, observation hôte sans port, observation port avec `subject_port`; contrats publics inchangés. |
| B5 | Gate TCP défini par XML réel, scope demandé et attribution exacte ; aucune absence de `<port>` ne signifie CLOSED ; extraports agrégés non attribuables par défaut. |
| B6–B9 | Contrôles Git restreints au chemin handoff explicitement autorisé, statuts porcelain complets, preuve forte des hunks L2 et conservation du staging initial. |
| B10 | Message UDP exact, identique au test, sans revendication de couverture certifiée. |
| B11 | D-07 limité à CONNECT→SYN ; la restriction plus large est une proposition séparée C26. |
| B12 | Windows reste V1 selon D-08 ; validation Windows réelle L3 différée, sans exclusion du périmètre produit. |

---

## 1. Lot identifié après L2

Le lot qui suit L2 dans la V2.1 est **L3 — types contexte et relations**.

**Citation exacte (V2.1 §12, ligne 504) :**

> « **L3 — types contexte et relations** | `core/scan_context.py`, `core/scan_comparability.py`, scanners/TCP/UDP/discovery/OS/VERIFY ; contextes typés AuditSession vs SentinelCycle ; `RawNmapResult`; relation observation `compatibility + scope + direction + dominance`. | Régression VERIFY et A1 ; cas Nmap ambigus. | tests des 5 cas VERIFY §4.4, SYN↔CONNECT, scope inclusion, inconnu/incomplet, 0 hosts, OS no match vs rc failure; fakes only. | SCAN-01 gate UDP pour UDP COMPLETE ; règles VERIFY OWNER pour upgrade. »

**Lignes de périmètre associées :** §4.1-4.4, §5.1-5.3, §6.2-6.3, §7.1-7.4, §13 T01-T11, §12 L3.

> Les lots « L3 » des propositions V1/V2 (ancienne découpe) **ne s'appliquent pas**.

---

## 2. Décisions acquises et implications L3

Les **D-01 à D-12** restent verrouillées.

| ID | Décision | Implication L3 |
|---|---|---|
| D-01 | Contextes et observations dans des tables séparées append-only | **L3 ne persiste rien** ; persistance = L4 |
| D-02 | `scan_outcomes` reste strictement à quatre colonnes | Aucun changement de table/API |
| D-03 | Opérations persistantes refusées par défaut sous root ; doctor autorisé en lecture seule | Aucun impact ; aucune écriture L3 |
| D-04 | DEC-05 : aucune commande creds sous root | Aucun impact |
| D-05 | Doctor strictement read-only : aucun mkdir, probe ou écriture automatique | Aucun impact |
| D-06 | Absence enum4linux-ng = SMB indisponible seulement | Aucun impact |
| **D-07** | **VERIFY CONNECT→SYN ne passe jamais automatiquement à `VERIFIED`** | D-07 interdit le passage automatique ; il ne décide pas les autres transitions ni un verdict ciblé explicitement approuvé. |
| D-08 | Windows reste dans V1 ; disponibilité par fonctionnalité, priorité Linux | Types purs, aucun POSIX non gardé ; validation réelle différable mais périmètre maintenu |
| D-09 | D2 exclu V1 ; D1 facultatif, externe, jamais auto ; Nmap/Scapy indépendants | Aucune activation de privilège |
| D-10 | Version Nmap hors clé de comparabilité | Absente de la clé ; version interne diagnostic seulement |
| D-11 | `--relearn` requiert confirmation et ne dégrade jamais | Hors L3 (L5) |
| D-12 | Aucune purge automatique des observations | Aucun effacement de contexte |

### 2.1 VERIFY, preuve courante et portée de D-07

Il faut distinguer trois objets qui ne se substituent pas l'un à l'autre :

1. **État de l'observation** : ce que rapporte le contrôle courant pour ce port (`OPEN`, `CLOSED`, etc.), y compris la qualité de l'attribution et de la preuve XML.
2. **État consolidé** : projection choisie par `enrich(previous_state, current, relation)` pour préserver ou consolider les observations. Ce n'est pas une décision de cycle de vie.
3. **Statut du Finding** : décision du VERIFY portant sur un Finding donné, selon son contrat et les décisions approuvées.

Responsabilités normatives :

- `compare()` détermine les dimensions de comparabilité, de couverture et la relation entre observations ; il ne lit jamais leurs états.
- `enrich()` consolide les états observés et ne décide jamais si le Finding est clos/`VERIFIED`.
- VERIFY prend la décision de statut. Il **peut et doit examiner directement `current.state`** et ses preuves associées même si `enrich()` conserve `previous_state` à cause d'une dominance `EQUAL`/conflit. Il ne traite toutefois pas `current.state=CLOSED` comme preuve suffisante à lui seul.

Le parcours actuel n'a pas encore de persistance d'observation antérieure L4. `previous=None` donne la relation `PREVIOUS_UNKNOWN` ; `session["profile"]` reste une configuration, jamais preuve de technique. L'observation courante demeure néanmoins distincte, disponible pour VERIFY ; l'absence de précédent n'efface pas son état ni ses preuves.

**Règle approuvée D-07, sans extension :** si la relation est CONNECT→SYN (`CURRENT_UPGRADE`), la transition ne peut pas automatiquement faire passer le Finding à `VERIFIED`. D-07 ne tranche ni l'ouverture précédente→fermeture courante à technique égale, ni la fermeture observée en l'absence de contexte précédent. Ces cas dépendent du contrat VERIFY existant et des règles de preuve ci-dessous ; une restriction globale doit être séparément approuvée (C26).

**C26 — proposition indépendante soumise au propriétaire :** « Aucun VERIFY réel ne peut produire `VERIFIED` avant L4 et l'existence d'une provenance persistée. » Ce n'est ni D-07 ni une décision approuvée. Les options et conséquences sont développées ci-dessous ; l'implémenteur ne la traite pas comme normative tant qu'elle n'est pas approuvée.

**Conditions techniques pour examiner une clôture :** la décision VERIFY porte sur le Finding exact et requiert cible/protocole/port/session concordants, résultat de processus/XML interprétable, port couvert et attribué individuellement, état courant explicitement `closed`, technique effective courante prouvée et contrôle complet pour tout verdict qui exige complétude. Ni `enrich.state`, absence de `<port>`, `<extraports>` agrégé, profil ou privilège ne peuvent remplacer ces preuves.

V2.1 §4.4 établit qu'un contrôle même-technique complet peut conclure sur le Finding ; la règle de statut pour `CURRENT_UPGRADE` nécessite arbitrage propriétaire avant intégration. En production L3, le précédent est `None` ; la technique antérieure est donc UNKNOWN et aucun code ne peut affirmer SAME. Le plan ne présume pas que `session.profile` ou une preuve ambiguë dans une Finding constitue cette identité. Il faut obtenir décision sur le comportement du cycle de vie avant d'intégrer une nouvelle garde au CLI réel.

**C26 — arbitrage indépendant requis pour le VERIFY réel avant L4 (proposition, pas décision) :** sans persistance antérieure, faut-il (A) appliquer la règle V2.1 §4.4 cas 5 : technique antérieure UNKNOWN ⇒ contrôle non concluant/`PARTIAL`, aucune fermeture ; (B) approuver une déviation au cas 5 permettant qu'un `CLOSED` courant complet et explicitement prouvé clôture malgré l'identité de technique antérieure UNKNOWN ; ou (C) identifier une source de provenance antérieure déjà existante, vérifiable et spécifique au Finding. L'option B est une modification fonctionnelle explicite à évaluer par le propriétaire, pas une « préservation historique » présumée. Le plan recommande A comme alignement à V2.1, sans l'attribuer à D-07. Le propriétaire tranche avant modification du statut réel. D'ici là, écrire les tests purs/injectés et garder l'intégration CLI de statut inchangée.

**Tests nécessaires** (détails §6.2.7, §6.4) : OPEN précédent→CLOSED courant à même technique prouvée ; même technique réellement prouvée ; technique différente ; technique inconnue ; observation courante incomplète ; `previous=None`. Test dédié vérifie que `enrich` conserve l'état à `EQUAL`/différence tandis que VERIFY examine directement la fermeture courante, sans contourner les conditions de preuve.

---

## 3. État réel du dépôt (préflight de rédaction, à revérifier avant L3)

| Élément | Valeur vérifiée |
|---|---|
| Branche | `a4-arena` |
| HEAD observé | `095f02358239bf627ddedb95a2b5a71460f88305` (snapshot de rédaction ; préflight L3 doit revérifier) |
| L0 | commit de référence `43fea292ff4dd5429c92d1a3d2899d60b40f87f5` |
| L1 | commit de référence `095f02358239bf627ddedb95a2b5a71460f88305` |
| L2 | **accepté techniquement, non commité** |
| L2 modifié | `cli.py`, `core/dependencies.py`, `tests/test_cli_doctor.py`, `tests/test_dependencies.py` |
| Stash | `stash@{0}` intact |
| Préexistant | docs canoniques modifiés avant la mission ; plusieurs documents `agent-exchange/` non suivis et protégés ; le plan L3 existe non suivi, seule cible documentaire de cette mission |
| Push | aucun durant la mission de rédaction ; à revérifier au préflight L3 |
| Handoff L3 autorisé | `agent-exchange/tool-01/TOOL-01-L3-HANDOFF-DELIVERY.md` : **absent du worktree et de l'index** (vérifié) |
| Staging | index et patch staged vides au préflight observé ; à revalider avant L3 |
| Fichiers L3 futurs | absents lors du préflight de rédaction ; l'implémenteur revérifie chaque chemin exact avant toute création |

**Préservation L2 :** le snapshot complet `cli.py`, le patch de base et ses ancres doivent être conservés selon §8.4. Seule une vérification par reconstruction du patch-base et comparaison d'ordre/contexte/ancres peut prouver la non-altération ; l'inclusion de lignes/hunks seule n'est pas suffisante.

---

## 4. Objectif et périmètre exact de L3

### 4.1 Objectif

Introduire la couche de contexte/comparabilité :

- types explicites `Technique`, `Completeness`, `ObservedPortState` ;
- contextes `AuditSessionContext` vs `SentinelCycleContext` ;
- signature de scope compacte ;
- relation d'observation multidimensionnelle ;
- `compare()` pure et `enrich()` séparé ;
- adaptateurs scanners TCP/UDP/discovery/OS et garde VERIFY D-07 ;
- **aucune** persistance, aucun scan réel, aucun changement de contrat public.

### 4.2 Inclus

- `core/scan_context.py` : enums, dataclasses immuables, scopes, adaptateurs.
- `core/scan_comparability.py` : `compare`/`enrich` purs.
- Adaptateurs internes `detect/tcp_scan.py`, `detect/udp_scan.py`, `recon/device_fingerprint.py`.
- Intégration VERIFY : relation ciblée, lecture distincte de `current.state` et garde D-07. Les politiques de clôture non déjà décidées sont isolées en C26 et ne sont pas tranchées par ce plan.
- Tests unitaires, tests injectés, tests CLI, régressions ciblées.

### 4.3 Exclu

- Persistance, tables, migrations, SQLite (L4).
- `scan_outcomes`, `Finding`, `FindingStatus`, schéma, pipeline public.
- `core/database.py`, `core/platform_runtime.py`, `core/process_control.py`, `core/storage_paths.py`.
- Gate UDP SCAN-01 ; tout `COMPLETE` UDP.
- Toute nouvelle règle VERIFY au-delà de D-07 sans décision propriétaire distincte ; C26 est une proposition en attente.
- Rapports (L6), baseline/relearn (L5), D1/D2, tests Windows réels ; Windows reste dans le périmètre V1, voir §7.
- Scan réseau, `sudo`, `setcap`, `NMAP_PRIVILEGED`.

### 4.4 Fichiers

**Créer :** `core/scan_context.py`, `core/scan_comparability.py`, `core/scan_context_README.md`, `tests/test_scan_context.py`, `tests/test_scan_comparability.py`.

**Modifier (ciblé) :** `detect/tcp_scan.py`, `detect/udp_scan.py`, `recon/device_fingerprint.py`, `cli.py`, `tests/test_tcp_scan.py`, `tests/test_udp_scan.py`, `tests/test_device_fingerprint.py`, `tests/test_verify.py`.

**Protégés :** `core/database.py`, `core/finding.py`, `core/platform_runtime.py`, `core/process_control.py`, `core/storage_paths.py`, `core/user_paths.py`, `sentinel/*`, `reports/*`, `cleanup/*`, `docs/*`, `agent-exchange/*`, autres tests.

---

## 5. État actuel du code

| Élément | État | Référence |
|---|---|---|
| `detect/tcp_scan.py` | `PortState` (OPEN/CLOSED/FILTERED/UNCERTAIN), `HostTcpObservation`, `_parse_host_tcp_states`, `_check_tcp_xml`, `_planned_port_count`, `_recorded_port_states`, `TcpPortScanResult`, `tcp_scan_port_state` | ~76-260, ~487-620 |
| `_parse_tcp_xml_with_states` | retourne `(List[Finding], Dict[int,str])` ; seuls `open` produisent un Finding | ~640 |
| `detect/udp_scan.py` | `_run_nmap_udp` via `subprocess.run` ; `_parse_udp_xml` retourne `[]` sur XML invalide ; aucune preuve de complétude ; message actuel « UDP scan complete » à remplacer selon §6.5 | ~156-270 |
| `recon/device_fingerprint.py` | `_run_nmap` perd rc/timeout en `None` ; `DiscoveryFailed` ; `_has_os_match` distingue « pas de match » | ~164-235, ~368-430 |
| `cli.py` VERIFY | `_verify_control` → `tcp_scan_port_state` ; `closed` → `SUCCESS` → `VERIFIED` ; filtered/inconnu → `PARTIAL` | ~1586-1770 |
| `RawNmapResult` | disponible L1, non utilisé par les scanners | `core/process_control.py` |
| A1 | `sentinel/monitor.py`/`sentinel_manager.py` utilisent `detect.tcp_scan.PortState`/`HostTcpObservation` | `monitor.py:37-102, 290-334` |

**Conséquence :** L3 définit des types **distincts** de `detect.tcp_scan.PortState` (qui a `UNCERTAIN`) et mappe explicitement, sans modifier A1.

---

## 6. Conception détaillée

### 6.1 `core/scan_context.py` — types, immuabilité, options

**Enums :**

```text
Technique: TCP_CONNECT, TCP_SYN, UDP, OS, DISCOVERY, UNKNOWN
Completeness: COMPLETE, INCOMPLETE, FAILED, TIMEOUT, CANCELLED, UNKNOWN
ObservedPortState: OPEN, CLOSED, FILTERED, OPEN_OR_FILTERED, NOT_OBSERVED, UNAVAILABLE
ScopeRelation: EQUAL, CURRENT_SUBSET, PREVIOUS_SUBSET, OVERLAP, DISJOINT, UNKNOWN
TechniqueRelation: SAME, CURRENT_UPGRADE, CURRENT_DOWNGRADE, INCOMPATIBLE, UNKNOWN
CompletenessRelation: BOTH_COMPLETE, PREVIOUS_INCOMPLETE, CURRENT_INCOMPLETE, BOTH_INCOMPLETE, UNKNOWN
Compatibility: COMPARABLE, NOT_COMPARABLE, INSUFFICIENT, UNKNOWN
Dominance: CURRENT_DOMINATES, PREVIOUS_DOMINATES, EQUAL, NEITHER, UNKNOWN
```

**Immuabilité réelle :**

- `@dataclass(frozen=True, slots=True)` sur tous les types.
- Champs de collection **immuables** : `tuple`, `frozenset`, `MappingProxyType` ; **jamais** `list`/`dict` exposés.
- `options` : construction par **copie défensive** du mapping d'entrée, normalisation/tri, puis `MappingProxyType(dict(copie))` — ou, au choix, `tuple[tuple[str, str], ...]` canonique. Le mapping d'origine n'est jamais référencé. Contenu limité aux options sémantiques (`-Pn`, `-sV`, profil, timeout) ; **jamais** l'environnement complet, un secret, un chemin ou des capacités. `privilege_hint` est un champ séparé, non utilisé dans la clé de comparabilité.
- `__post_init__` valide les champs, refuse les valeurs mutables (`list`/`dict`/`set`) et normalise les collections en types immuables ; aucun défaut mutable.
- Tests : mutation d'attribut → `FrozenInstanceError` ; mutation de la collection d'origine après construction → aucune modification du contexte ; tentative de mutation de `options` → `TypeError`.

**Modèle minimal (pas d'abstraction supplémentaire) :**

```text
ScanContextBase: contexte d'exécution (context_id, timestamps, module, protocole,
                 scope demandé, techniques demandée/effective, options sémantiques,
                 complétude globale, raisons de dégradation, version outil interne)
AuditSessionContext: base + session_id obligatoire ; network_id=None
SentinelCycleContext: base + network_id, cycle_id ; run_session_id optionnel
ObservationOrigin: context_id, subject (host ou port), protocol, technique effective,
                   état, complétude, scope_signature, timestamp ; aucun port imposé
HostObservation: context_id, target, host_state, origin_ref ; aucun subject_port
PortObservation: context_id, target, protocol, subject_port obligatoire, state,
                 validité locale, preuve XML, origin_ref, timestamp
```

`ObservationOrigin` est la provenance minimale requise par V2.1, sans champ `subject_port` obligatoire. Le contexte porte l'état global du run ; une `HostObservation` n'a pas de champ port ; seule une `PortObservation` expose `subject_port`. `compare()`/`enrich()` du présent lot acceptent exclusivement des observations de port. OS et discovery restent des observations hôte ; aucun port sentinelle artificiel, valeur 0 ou `None` n'est affecté à leur place. Les contrats publics existants restent inchangés et leurs adaptateurs internes produisent ces types internes.

**Scopes :** `normalize_ports`, `scope_signature` (plages fusionnées, ex. `1-1024,1433,3306`), `scope_contains` par intervalles, sans expansion.

**Mapping d'états :** `<state state="open">`→OPEN, `closed`→CLOSED, `filtered`→FILTERED, `open|filtered`→OPEN_OR_FILTERED, état non reconnu→UNAVAILABLE. Aucun élément `<port>` pour un port inclus dans le scope → état/attribution locale UNKNOWN et aucune observation port explicite ; coverage scope reste TRUE. Un élément absent ne donne jamais CLOSED. Un agrégat `<extraports>` ne crée pas de `PortObservation`.

### 6.2 `core/scan_comparability.py` — spécification formelle

#### 6.2.1 Entrées / sorties

**Types d'observation :** `PortObservation` est immuable et porte `context_id`, `target`, `protocol`, `subject_port: int`, `technique`, `state`, `completeness` de l'observation/run, `port_validity`, `scope_signature`, `timestamp`, `origin_ref` et `explicit_state_proof`. `HostObservation` n'est pas une entrée de ces fonctions.

**Contrat `previous: PortObservation | None` :** `compare(previous, current, subject_port)` retourne immédiatement `PREVIOUS_UNKNOWN` quand `previous is None`; cette priorité précède tout examen de couverture, complétude ou technique. Résultat exact : `compatibility=UNKNOWN`, `port_covered_before=UNKNOWN`, `port_covered_now` dérivé exclusivement du scope demandé courant (TRUE si le scope inclut le port, FALSE s'il l'exclut, UNKNOWN si scope invalide/inconnu), `scope_relation=UNKNOWN`, `technique_relation=UNKNOWN`, `completeness_relation=UNKNOWN`, `dominance=UNKNOWN`, `reason="PREVIOUS_UNKNOWN"`. La validité/attribution de l'observation courante est un champ séparé ; cette relation seule ne décide d'aucun statut VERIFY.

**Sortie `ObservationRelation`** (immuable) :

```text
compatibility: Compatibility
port_covered_before: CoverageValue
port_covered_now: CoverageValue
scope_relation: ScopeRelation
technique_relation: TechniqueRelation
completeness_relation: CompletenessRelation
dominance: Dominance
reason: ReasonCode  # enum stable, non localisé
```

En Python, les deux colonnes de couverture sont strictement du type enum concret `CoverageValue` (`TRUE`, `FALSE`, `UNKNOWN`), pas `bool | None` et pas chaînes. Chaque tableau emploie ces membres de façon explicite.

`compare(...)` est pure et compare comparabilité technique, scope et couverture individuelle ; elle ne lit jamais `state` ni n'infère d'état à partir d'une absence. `enrich(previous_state, current, relation)` est pure, ne recalcule pas `relation` et ne décide pas du statut du Finding.

#### 6.2.2 Complétude, validité locale et preuve de port

Trois axes indépendants, aucun substituable à un autre :

- **Complétude globale** (`ScanContextBase.completeness`) dit si le run/la portée globale a atteint les conditions de terminaison prévues ; une erreur, timeout, annulation ou XML partiel interdit de déclarer le run complet.
- **Validité/attribution individuelle** (`PortObservation.port_validity`) dit si l'observation nomme précisément le port et provient d'un élément XML `<port protocol="tcp|udp" portid="N"><state .../></port>` cohérent avec `scaninfo` et le scope. Elle peut être exploitable comme observation d'état même si le scan global est incomplet, mais ne devient pas automatiquement preuve suffisante de cycle de vie.
- **Preuve technique d'état** dit si l'état explicite est connu et fiable pour la question posée ; CLOSED exige un élément `<port>` explicite, une exécution valide et une attribution non ambiguë. Un agrégat `extraports` ne permet pas d'attribuer un état à un port précis en absence de liste `extrareasons/@ports` exacte et vérifiée.

**Ordre déterministe des sorties.** `compare` prend le premier cas correspondant : (1) `previous is None`; (2) identité cible; (3) protocole; (4) technique UNKNOWN; (5) scope inconnu; (6) scope DISJOINT; (7) port hors scope; (8) complétude UNKNOWN; (9) technique incompatible; (10) deux runs complets — couverture/attribution puis comparabilité technique; (11) un run complet/un incomplet — comparer `port_validity`, puis C27; (12) deux runs non complets. La première condition fixe le `ReasonCode`. `compare` ne lit jamais `state`, mais lit `port_validity` qui est un attribut de qualité d'observation distinct de l'état observé.

**Fonctions `S`, `C`, `T` :**

- `S`: comparaison mathématique des ensembles de ports compacts. Scope absent/invalide → UNKNOWN ; égaux→EQUAL ; courant inclus strictement→CURRENT_SUBSET ; précédent inclus strictement→PREVIOUS_SUBSET ; intersection vide→DISJOINT ; sinon OVERLAP.
- `C`: `COMPLETE` est complet ; `INCOMPLETE/FAILED/TIMEOUT/CANCELLED` sont non complets pour les relations ; une complétude UNKNOWN donne `UNKNOWN` et est évaluée avant toute branche de dominance. La cause exacte reste dans le contexte global (les états FAILED/TIMEOUT/CANCELLED ne deviennent pas le même fait).
- `T`: même technique connue→SAME ; TCP CONNECT→SYN→CURRENT_UPGRADE ; TCP SYN→CONNECT→CURRENT_DOWNGRADE ; protocole autre ou technique non applicable→INCOMPATIBLE ; technique inconnue→UNKNOWN (et priorité de raison `TECHNIQUE_UNKNOWN`).

`port_covered_before/current` décrit exclusivement l'appartenance du port au **scope demandé** : TRUE si la portée demandée est valide et inclut ce port, FALSE si la portée valide l'exclut, UNKNOWN si portée inconnue/invalide. L'attribution et validité de résultat sont distinctes dans `PortObservation.port_validity` : seul un élément `<port>` explicite, valide et cohérent donne preuve individuelle. Par conséquent, absence de `<port>` dans un port inclus au scope conserve coverage=TRUE mais attribution/état UNKNOWN ; ce n'est jamais CLOSED. Un port exclu du scope est coverage=FALSE, ce qui prouve seulement qu'il n'était pas demandé.

**Table de vérité de comparaison :** `S/T/C` sont calculés uniquement après le retour anticipé `previous=None`. `reason` est enum stable (codes montrés ci-dessous). Colonnes de couverture rendent l'évaluation locale visible.

| # | Premier cas correspondant | couverture avant | couverture courante | compatibility | scope | technique | complétude | dominance | reason |
|---|---|---|---|---|---|---|---|---|---|
| 1 | previous=None (retour anticipé) | UNKNOWN | scope courant (TRUE/FALSE/UNKNOWN) | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | PREVIOUS_UNKNOWN |
| 2 | cible différente | scope évalué | scope évalué | NOT_COMPARABLE | UNKNOWN | UNKNOWN | C si connu | NEITHER | TARGET_MISMATCH |
| 3 | protocole différent | évaluée | évaluée | NOT_COMPARABLE | S si calculable | INCOMPATIBLE | C si connu | NEITHER | PROTOCOL_MISMATCH |
| 4 | technique UNKNOWN après identité/protocole | évaluée | évaluée | UNKNOWN | S si calculable | UNKNOWN | C si connu | UNKNOWN | TECHNIQUE_UNKNOWN |
| 5 | scope requis inconnu/invalide | évaluée | évaluée | UNKNOWN | UNKNOWN | T | C | UNKNOWN | SCOPE_UNKNOWN |
| 6 | scopes valides DISJOINT | FALSE/TRUE selon chaque scope | FALSE/TRUE selon chaque scope | INSUFFICIENT | DISJOINT | T | C | UNKNOWN | SCOPE_DISJOINT |
| 7 | scope valide exclut le port comparé | FALSE/TRUE selon scope | FALSE/TRUE selon scope | INSUFFICIENT | S | T | C | UNKNOWN | PORT_OUT_OF_SCOPE |
| 8 | complétude UNKNOWN après identité/protocole/scope connus | TRUE | TRUE | UNKNOWN | S | T | UNKNOWN | UNKNOWN | COMPLETENESS_UNKNOWN |
| 9 | même protocole, technique incompatible | TRUE | TRUE | NOT_COMPARABLE | S | INCOMPATIBLE | C | NEITHER | TECHNIQUE_INCOMPATIBLE |
| 10 | deux COMPLETE, état/attribution port absent ou ambigu | TRUE | TRUE | INSUFFICIENT | S | T | BOTH_COMPLETE | UNKNOWN | PORT_NOT_ATTRIBUTED |
| 11 | deux COMPLETE, port attribué, technique SAME | TRUE | TRUE | COMPARABLE | S | SAME | BOTH_COMPLETE | EQUAL | SAME_TECHNIQUE_COMPLETE |
| 12 | deux COMPLETE, TCP CONNECT→SYN | TRUE | TRUE | COMPARABLE | S | CURRENT_UPGRADE | BOTH_COMPLETE | CURRENT_DOMINATES | CURRENT_UPGRADE |
| 13 | deux COMPLETE, TCP SYN→CONNECT | TRUE | TRUE | COMPARABLE | S | CURRENT_DOWNGRADE | BOTH_COMPLETE | PREVIOUS_DOMINATES | CURRENT_DOWNGRADE |
| 14 | précédent COMPLETE, courant non complet, sans observation locale courante valide | TRUE | TRUE | INSUFFICIENT | S | T | CURRENT_INCOMPLETE | PREVIOUS_DOMINATES | CURRENT_INCOMPLETE |
| 15 | précédent COMPLETE, courant non complet, observation port courante explicitement valide | TRUE | TRUE | INSUFFICIENT | S | T | CURRENT_INCOMPLETE | UNKNOWN | COMPLETENESS_CONFLICT |
| 16 | précédent non complet sans preuve locale précédente, courant COMPLETE et localement valide | TRUE | TRUE | INSUFFICIENT | S | T | PREVIOUS_INCOMPLETE | CURRENT_DOMINATES | PREVIOUS_INCOMPLETE |
| 17 | précédent non complet avec preuve locale précédente, courant COMPLETE | TRUE | TRUE | INSUFFICIENT | S | T | PREVIOUS_INCOMPLETE | UNKNOWN | COMPLETENESS_CONFLICT |
| 18 | deux non complets (quelque soit validité locale) | TRUE | TRUE | INSUFFICIENT | S | T | BOTH_INCOMPLETE | NEITHER | BOTH_INCOMPLETE |

**C27 — choix propriétaire requis quand complétude globale et preuve locale de port entrent en conflit.** Cas direct demandé : SYN globalement INCOMPLETE mais explicitement attribué au port, suivi de CONNECT COMPLETE avec preuve locale pour le même port. Le cas symétrique (précédent COMPLETE, courant INCOMPLETE avec preuve locale) obéit au même principe : la complétude globale, seule, ne décide pas de la fiabilité individuelle.

- **A — conserver l'observation précédente** : quand les deux états sont localement explicites, ne pas remplacer le précédent par la nouvelle observation tant que le rapport de fiabilité n'est pas décidé. Préserve une référence stable, mais peut empêcher l'état le plus récent de devenir consolidé.
- **B — choisir la mesure courante si preuve locale valide** : actualiser l'état consolidé depuis l'entrée `<port>` explicite et cohérente même si le run global est incomplet. Rend la consolidation sensible aux preuves par port, mais peut exposer à un résultat local correct dans un run autrement incomplet.
- **C — ne pas fusionner automatiquement** (comportement provisoire déterministe) : garder l'état précédent, signaler `COMPLETENESS_CONFLICT` et laisser VERIFY examiner `current.state` selon ses propres critères. Évite la perte silencieuse et les fausses déductions, au prix d'une consolidation non résolue jusqu'à arbitrage.

Le plan retient uniquement C comme comportement provisoire technique de L3, sans prétendre que c'est une politique produit approuvée. Jusqu'à décision C27, dès qu'un côté possède une preuve locale explicite et que l'autre côté possède un run global complet, mais l'autre état est localement explicite (cas lignes 15 ou 17), la relation est `COMPLETENESS_CONFLICT`; `enrich` conserve le précédent et n'adopte pas le courant. Si le côté non-complet n'a pas de preuve locale, la complétude du côté opposé peut dominer, selon lignes 14/16. Aucun cas ne déduit CLOSED depuis agrégat/omission. Toute décision VERIFY sur le conflit demeure séparée et suit §2.1.

**Codes fermés de `ReasonCode` (compare) :** `PREVIOUS_UNKNOWN`, `TARGET_MISMATCH`, `PROTOCOL_MISMATCH`, `TECHNIQUE_UNKNOWN`, `SCOPE_UNKNOWN`, `SCOPE_DISJOINT`, `PORT_OUT_OF_SCOPE`, `PORT_NOT_ATTRIBUTED`, `COMPLETENESS_UNKNOWN`, `TECHNIQUE_INCOMPATIBLE`, `SAME_TECHNIQUE_COMPLETE`, `CURRENT_UPGRADE`, `CURRENT_DOWNGRADE`, `CURRENT_INCOMPLETE`, `PREVIOUS_INCOMPLETE`, `COMPLETENESS_CONFLICT`, `BOTH_INCOMPLETE`. Codes fermés de `EnrichReasonCode` : `PREVIOUS_UNKNOWN_CURRENT_EXPLICIT`, `PREVIOUS_UNKNOWN_NO_PROOF`, `PREVIOUS_DOMINATES`, `CURRENT_DOMINATES`, `CURRENT_NOT_PROVEN`, `EQUAL_SAME_STATE`, `STATE_CONFLICT`, `NO_PROVEN_DOMINANCE`. La cause de comparaison reste portée par `EnrichedState.relation_used.reason`, elle n'est jamais copiée dans l'enum d'enrichissement. Le test paramétré assure une et une seule raison par cas. Ordre exact : previous-none, cible, protocole, technique UNKNOWN, scope UNKNOWN, scope DISJOINT, port hors scope, complétude UNKNOWN, technique incompatible, vérification couverture/attribution, puis table de cas complets/incomplets. `COMPLETENESS_CONFLICT` est réservé à C27.

#### 6.2.3 Dominance technique : applicable seulement sans conflit de qualité

| Complétude | Technique | Dominance |
|---|---|---|
| les deux `COMPLETE` | `SAME` | `EQUAL` |
| les deux `COMPLETE` | `CURRENT_UPGRADE` | `CURRENT_DOMINATES` |
| les deux `COMPLETE` | `CURRENT_DOWNGRADE` | `PREVIOUS_DOMINATES` |
| les deux `COMPLETE` | `INCOMPATIBLE`/`UNKNOWN` | `NEITHER`/`UNKNOWN` |
| précédent `COMPLETE`, courant non, sans preuve locale courante valide | technique comparable | `PREVIOUS_DOMINATES` |
| précédent `COMPLETE`, courant non, preuve locale courante explicite | toute | C27 : `UNKNOWN` jusqu'à arbitrage |
| précédent non `COMPLETE`, courant `COMPLETE`, sans preuve locale précédente valide | technique comparable | `CURRENT_DOMINATES` |
| précédent non `COMPLETE`, courant `COMPLETE`, preuve locale précédente explicite | toute | C27 : `UNKNOWN` jusqu'à arbitrage |
| les deux non `COMPLETE` | toute | `NEITHER` |
| complétude `UNKNOWN` | toute | `UNKNOWN` |
| `NOT_COMPARABLE` | toute | `NEITHER` |
| précédent `None` | toute | `UNKNOWN` |

La dominance est **locale au port** et n'est pas un ordre automatique fondé sur la seule complétude globale. La technique ne classe jamais TCP vs UDP/OS/discovery. Les conflits C27 bloquent toute dominance avant arbitrage.

#### 6.2.4 `direction` et `technique_relation`

`technique_relation` est **la seule source de vérité**. Si le code expose une `direction` de présentation, elle est une **projection pure** :

```text
SAME → SAME ; CURRENT_UPGRADE → UPGRADE ; CURRENT_DOWNGRADE → DOWNGRADE ;
INCOMPATIBLE/UNKNOWN → UNKNOWN
```

Aucun champ `direction` n'est persisté ni comparé ; aucune double source de vérité.

#### 6.2.5 `enrich()` — consolidation uniquement

**Type `EnrichedState`** (frozen): `state: ObservedPortState | None`, `source: PREVIOUS | CURRENT | CONFLICT | UNKNOWN`, `changed: bool`, `relation_used: ObservationRelation`, `reason: EnrichReasonCode`.

`enrich(previous_state, current_port_observation, relation)` ne fait que produire l'état consolidé et ne décide pas du statut du Finding.

| # | Première condition correspondante | État consolidé | source | changed | raison |
|---|---|---|---|---:|---|
| 1 | relation.reason = PREVIOUS_UNKNOWN et état courant explicitement attribué/valide | état courant | CURRENT | courant diffère de previous_state (ou True si previous_state=None) | PREVIOUS_UNKNOWN_CURRENT_EXPLICIT |
| 2 | relation.reason = PREVIOUS_UNKNOWN et aucune preuve locale courante valide | état précédent (ou None) | PREVIOUS/UNKNOWN | False | PREVIOUS_UNKNOWN_NO_PROOF |
| 3 | relation.reason = COMPLETENESS_CONFLICT (C27), incompatible ou NOT_COMPARABLE | état précédent (ou None) | PREVIOUS/UNKNOWN/CONFLICT | False | NO_PROVEN_DOMINANCE |
| 4 | dominance PREVIOUS_DOMINATES | état précédent | PREVIOUS | False | PREVIOUS_DOMINATES |
| 5 | dominance EQUAL et état courant égal à précédent | état précédent | PREVIOUS | False | EQUAL_SAME_STATE |
| 6 | dominance EQUAL et états explicites différents | état précédent | CONFLICT | False | STATE_CONFLICT |
| 7 | dominance CURRENT_DOMINATES et état courant explicitement attribué/valide | état courant | CURRENT | courant diffère de précédent | CURRENT_DOMINATES |
| 8 | dominance CURRENT_DOMINATES mais aucune preuve locale courante valide | état précédent (ou None) | PREVIOUS/UNKNOWN | False | CURRENT_NOT_PROVEN |
| 9 | autres cas UNKNOWN/INSUFFICIENT/NEITHER | état précédent (ou None) | PREVIOUS/UNKNOWN | False | NO_PROVEN_DOMINANCE |

L'ordre est exclusif : la raison PREVIOUS_UNKNOWN est traitée en premier parce que `compare(None,...)` retourne immédiatement cette relation ; elle ne tombe pas dans le cas générique UNKNOWN. Tous les retours sont définis et `enrich` ne recalcule pas la relation.

**Règles par état :**

- `OPEN`, `CLOSED`, `FILTERED` ne sont consolidés depuis le courant que si l'élément `<port>` est explicite et valide, avec preuve locale. Si la relation bloque la consolidation (UNKNOWN/INSUFFICIENT/conflict), l'état courant reste disponible distinctement et ne doit pas être discrètement promu en état consolidé.
- `CLOSED` n'est jamais créé depuis `NOT_OBSERVED`, `UNAVAILABLE`, `<extraports>` agrégé, XML invalide, timeout, protocole différent ou port simplement absent.
- `FILTERED` ne devient jamais `CLOSED`; seules les observations explicitement `closed` représentent CLOSED.
- `NOT_OBSERVED`/`UNAVAILABLE` ne remplacent aucun état concret.
- En cas `EQUAL` avec états différents, conserver l'état consolidé précédent et retourner `STATE_CONFLICT`. **VERIFY peut indépendamment examiner `current.state`** selon §2.1/§6.4 ; la conservation par enrich ne masque pas l'observation courante.
- Aucun effet sur d'autres ports, aucune purge ; fermeture de cycle de vie seulement dans VERIFY sous ses propres critères.

#### 6.2.6 Cinq cas VERIFY V2.1

| Cas | Relation si contexte connu | Observation/consolidation | Limite normative |
|---|---|---|---|
| 1. Initial scope 1 030 ports → VERIFY 1 port | CURRENT_SUBSET ; couverture du seul port contrôlé évaluée des deux côtés | Les autres ports ne changent pas ; VERIFY examine l'état courant du port selon §2.1 | Aucun verdict depuis la simple différence de scopes |
| 2. Initial SYN → VERIFY CONNECT | CURRENT_DOWNGRADE si les deux observations complètes et prouvées | `enrich` conserve le SYN précédent ; contrôle inférieur ne le remplace pas | `PARTIAL`/non-concluant selon contrat ; aucune fermeture par absence |
| 3. Initial CONNECT → VERIFY SYN | CURRENT_UPGRADE si preuves et couverture valides | Observation courante SYN est visible ; consolidation suit relation | D-07 interdit uniquement le VERIFIED automatique sur cette transition |
| 4. Protocoles différents | NOT_COMPARABLE | Aucune fusion TCP↔UDP | Aucun verdict de fermeture |
| 5. Contexte inconnu/incomplet | UNKNOWN/INSUFFICIENT | Conserver l'état consolidé ; si observation courante explicite mais run global incomplet, garder preuve locale distincte | Ne pas déclarer VERIFIED sans règles et preuves satisfaites |

#### 6.2.7 Tests fonctionnels VERIFY ajoutés

Chaque test porte séparément assertions sur l'observation, la consolidation et le statut du Finding :

1. **OPEN précédent → CLOSED courant, même technique prouvée** : `compare` donne `EQUAL`; `enrich` garde OPEN + `STATE_CONFLICT`; VERIFY lit et expose `current.state`; statut testé selon le contrat propriétaire existant, sans élargissement.
2. **Même technique réellement prouvée** : XML des deux runs établit la technique ; aucun profil ou flag demandé n'est substitut.
3. **Technique différente** : CONNECT→SYN ne produit pas `VERIFIED` automatiquement (D-07) ; SYN→CONNECT garde la preuve supérieure et reste non concluant.
4. **Technique inconnue** : relation UNKNOWN ; aucune clôture.
5. **Observation courante globalement incomplète mais localement explicite** : comparaison signale l'incomplétude et garde `port_validity` séparé ; ni enrich ni VERIFY n'en font une clôture vérifiée sans les critères complets.
6. **`previous=None`** : `PREVIOUS_UNKNOWN`, coverage avant UNKNOWN ; le helper reçoit `current.state` séparément ; le statut réel n'est pas changé tant que C26 n'est pas tranché.
7. **Conflit EQUAL** : conservation de l'état consolidé antérieur ne cache pas `current.state` à VERIFY ; l'état courant seul n'est pas une preuve suffisante.

#### 6.2.8 Résultat des décisions en suspens

Les tests purs, la conservation par `enrich`, le transport direct de `current.state` vers VERIFY et le garde D-07 sont déterministes. Le comportement CLI réel de `previous=None` dépend de C26. Le résultat CONNECT→SYN dépend de C28. La fusion de preuves locales lorsque la complétude globale diffère relève de C27. Les tests injectés couvrent le code de relation ; les assertions de cycle de vie ne sont fixées qu'après arbitrages.

### 6.3 `RawNmapResult` — flux unique et preuve

**Flux imposé (une seule exécution) :**

```text
cmd → run_process_raw(cmd, timeout, should_stop, env) → RawNmapResult
        (UNE exécution ; aucun second lancement)
          ├─ parse XML une fois → findings (fonctions publiques inchangées)
          └─ adaptateur → ScanContext + ObservationOrigin
```

- Les fonctions publiques `tcp_scan`, `udp_scan`, `fingerprint` conservent signatures et retours. Un chemin interne `*_with_context` exécute **une fois** et partage le même `RawNmapResult` entre findings et contexte.
- Interdiction de relancer Nmap pour obtenir le contexte : les tests comptent les appels (`run_process_raw` appelé exactement une fois par scan).
- `RawNmapResult` fournit : `argv_redacted`, `returncode`, `stdout`, `stderr_redacted`, `timed_out`, `cancelled`, `launch_error`, `duration`.

**Gate XML TCP : la notion imprécise de « table complète » est remplacée par des critères contrôlables.**

Pour déclarer une observation de run TCP `COMPLETE`, il faut cumulativement :

1. XML bien formé, racine `nmaprun`, `scaninfo` TCP cohérent avec le type de scan réellement exécuté et scope demandé valide/canonique.
2. `returncode == 0`, un seul `runstats/finished` avec `exit="success"`, un `runstats/hosts` présent et des compteurs non négatifs cohérents (`total=up+down`).
3. Pour chaque cible demandée, correspondance d'adresse sans ambiguïté. Seule une cible `up` peut porter une observation d'état port. Cible absente/dupliquée/down : résultats port indisponibles pour cette cible et couverture cible non certifiée ; cela ne nie pas que le processus ait terminé.
4. Sous `host/ports`, chaque entrée `<port>` respecte `protocol`, `portid` et un enfant `<state>` valide ; aucun port dupliqué ni hors scope/protocole demandé. Ces éléments attribuent des observations individuelles.
5. La couverture exhaustive du run est prouvée par les éléments attribués plus les comptes `<extraports>` exactement compatibles avec le nombre de ports du scope transmis et avec `scaninfo/@numservices`. Toute ambiguïté donne run incomplet/inconnu.

**Sémantique XML réelle et règle impérative d'absence :**

- DTD Nmap (référence : `https://nmap.org/book/app-nmap-dtd.html`) : `nmaprun` requiert `scanner="nmap"`, `version` et `xmloutputversion`; ordre d'enfants `scaninfo*`, `verbose`, `debugging`, éléments run, puis `runstats` final. Le squelette de fixture valide inclut ces attributs/éléments même si un test ne les utilise pas. `host` requiert `status` puis au moins un `address`; `status` requiert `state`, `reason`, `reason_ttl`. `runstats` exige `<finished>` puis `<hosts>` ; `finished` requiert `time`, `elapsed`, `hosts` requiert `total`. `ports` suit `<extraports*>` puis `<port*>`; `<extraports>` requiert `state/count`, mais zéro `extrareasons` est permis ; `extrareasons/@ports` est facultatif. Un `port` requiert `protocol`, `portid`, un `<state>` ; `state` requiert `state`, `reason`, `reason_ttl`. Les fixtures/tests doivent respecter tous ces attributs/order, sans inventer `extrareasons`/`ports` obligatoires.
- `scaninfo/@numservices` doit être un entier valide ; le parseur `@services` produit un ensemble unique de ports correspondant au scope demandé réellement passé à Nmap (sous-ensembles par protocoles différents ne sont jamais fusionnés). Les ports `<port>` individuels sont uniques et dans ce scope. Comptes absents, invalides, contradictoires ou majorés → couverture UNKNOWN/INCOMPLETE.
- `extraports/@count` indique un nombre agrégé d'états; à défaut de `extrareasons/@ports` exact et entièrement validé, il ne permet pas d'assigner cet état à un numéro de port. Même avec un compte global équilibré, le port non listé reste individuellement UNKNOWN.
- Un état CLOSED par port exige un élément `<port ...><state state="closed" .../></port>` individuel explicite et cohérent. `extraports state="closed"`, une somme de counts ou l'absence de `<port>` ne constituent **jamais, à eux seuls, une preuve individuelle que ce port est CLOSED**.
- Le scope global peut être certifié complet par `numservices == nombre de ports du scope`, `len(port explicites) + sum(extraports.count) == numservices`, sans doublons/incohérences et selon les valeurs valides. `extrareasons/@ports`, s'il est présent, ne permet une attribution individuelle qu'après validation que les listes sont complètes, disjointes, correspondent au protocole/scope et couvrent exactement les counts associés ; sinon l'attribution reste inconnue. Cette certification ne transforme pas les ports agrégés en états individuels.

**Hôtes absents/down et données partielles :**

- Une IP demandée absente de `<host>` n'est ni un hôte down individuel ni un ensemble de ports closed. `runstats/hosts` donne uniquement les comptes globaux ; correspondance par adresse requise. Le lot L3 ne transforme pas les absences de host en observations négatives.
- `<host><status state="down" ...>` n'apporte aucune observation de port. Les attributs DTD `reason` et `reason_ttl` sont requis dans les fixtures.
- `finished exit="error"`, rc non nul, timeout, annulation, XML malformé/coupé, éléments requis absents ou contradictions interdisent de certifier une couverture globale complète. Le champ de résultat doit distinguer `process_finished` de `coverage_certified`; un run process-finished n'est pas nécessairement scan-complete.
- Une entrée `<port>` explicite, bien formée et attribuable peut rester une observation locale exploitable même dans un run globalement incomplet. La validité port ne rend pas le run complet et ne décide pas seule le Finding ; voir §2.1 et C26.

**Preuve XML de technique :**

| Technique | Preuve exigée | Absence/ambiguïté |
|---|---|---|
| TCP SYN / CONNECT | `scaninfo protocol="tcp" type="syn"/"connect"` cohérent avec argv effectif | contradiction/absence → UNKNOWN |
| UDP | `scaninfo protocol="udp"`; run jamais COMPLETE sans gate SCAN-01 | absent → UNKNOWN, couverture non certifiée |
| OS | élément `host/os` de l'hôte cible + runstats success/rc0 pour résultat terminé | `host/os` absent : tentative non prouvée ; pas de `osmatch` seul n'établit pas la tentative |
| Discovery `-sn` | argv effectif avec `-sn`, rc0, runstats `finished` success et `hosts` présents/cohérents | runstats absents/incohérents → INCOMPLETE; zéro hôte valide seulement si preuve XML complète |

`scaninfo/@type="ping"` n'existe pas dans la DTD Nmap et ne doit jamais servir de preuve. `nmaprun/@args` peut corroborer argv ; contradiction → UNKNOWN. Flags demandés, profil, privilèges et stderr ne prouvent pas l'exécution.

**Fixtures synthétiques requises sans scan**, conformes à la DTD officielle : port `<port>` fermé explicite; `<extraports>` sans `<extrareasons>`; `extrareasons` sans `ports`; ports listés + count agrégé exact; counts incohérents; port absent de `<port>`; hôte absent/down; XML malformed/tronqué; scope vs scaninfo différent; ports dupliqués; OS no-match avec `portused`; OS element absent; discovery zéro hôte avec runstats; args contradictoires; runstats manquants; scaninfo SYN/CONNECT contradictoire. Chaque test vérifie séparément complétude de run et preuve/validité port.

**Mapping des erreurs :**

| Cause observée | Complétude | Remarque |
|---|---|---|
| `launch_error` non nul | FAILED | outil indisponible |
| `timed_out=True` | TIMEOUT | résultat du run non complet ; si stdout XML partiel est présent, seules les entrées port individuelles entièrement parseables/attribuables restent observations locales, pas preuve de complétude ni de clôture |
| `ScanInterrupted` | *(aucune valeur)* | **exception propagée, aucun `RawNmapResult`** ; `CANCELLED` seulement à la frontière qui capture explicitement (voir ci-dessous) |
| `returncode != 0` | FAILED (état du run) | aucune complétude ; stdout partiel n'est exploitable que pour des éléments `<port>` individuellement valides et attribuables, sans permettre une clôture VERIFIED |
| XML malformé / runstats absent / hôte down / couverture globale non prouvée | INCOMPLETE | les entrées port explicitement valides peuvent rester locales ; jamais CLOSED par omission |
| rc0 + XML DTD/interprétation valides + scope concordant + runstats success + couverture globale prouvée par ports explicites/extraports | COMPLETE | TCP ; aucun état individuel déduit des agrégats |
| UDP rc 0 + XML bien formé | INCOMPLETE/UNKNOWN | gate SCAN-01 absent |
| `-sn` argv réel + rc 0 + `finished` + `hosts` cohérents (même 0 hôte) | COMPLETE | invocation et achèvement prouvés ; distinct d'un XML absent |
| OS rc 0 + `host/os` sans `osmatch` | COMPLETE, `os_succeeded=false` | aucun OS inventé ; `osclass` interdit sous `os` ; pas de preuve sans `host/os` |
| OS rc≠0/timeout | FAILED/TIMEOUT | distinct de « pas de match » |

**`ScanInterrupted` — frontière supérieure :**

- `run_process_raw` **propage** `ScanInterrupted` (contrat L1) et **ne retourne jamais** de `RawNmapResult` dans ce cas. Le champ `RawNmapResult.cancelled` n'est jamais positionné par `run_process_raw` (toujours `False`).
- Les scanners peuvent capturer `ScanInterrupted` **uniquement** pour le traduire en `TcpScanCancelled`/`UdpScanCancelled`/`DiscoveryCancelled` existants et/ou produire un `CancelledContext` (`completeness=CANCELLED`) via une fabrique dédiée, puis **re-élever** l'exception ou retourner l'exception de cancellation du scanner. Ils ne fabriquent pas de `RawNmapResult`.
- L'adaptateur de contexte accepte un `RawNmapResult` réel ; le contexte `CANCELLED` est construit séparément, après capture explicite, sans prétendre qu'un résultat de processus existe.
- Tests : `ScanInterrupted` traverse `run_process_raw` et l'adaptateur ; aucun objet résultat n'est retourné ; la frontière produit `CANCELLED` sans avaler l'exception ; le chemin d'arrêt Sentinel reste inchangé.

`stderr` reste un diagnostic : il n'est jamais parsé comme version, technique ou complétude.

### 6.4 VERIFY — production, injecté, pur

- **Pur :** `compare`/`enrich` sur observations synthétiques (les 5 cas §6.2.6).
- **Injecté :** helper VERIFY avec `previous_observation` explicite (fake) + `current_observation` ; pour chaque résultat, distinguer explicitement ce que garantit le code technique et ce qui dépend d'une règle produit :
  - technique identique prouvée + OPEN précédent + CLOSED courant explicitement prouvé → VERIFY peut lire le CLOSED courant malgré `STATE_CONFLICT`; le comportement de statut existant est exercé sans élargissement non autorisé ;
  - `CURRENT_UPGRADE` CONNECT→SYN → pas de passage automatique à VERIFIED (D-07) ;
  - `CURRENT_DOWNGRADE`, UNKNOWN, observation incomplète/incompatible → pas de preuve suffisante créée par `enrich`; aucune clôture par absence.
- **CLI réel L3 non modifié :** `_run_verify` sans contexte persistant ⇒ `previous=None` ⇒ relation `PREVIOUS_UNKNOWN`; le code de statut existant reste la référence jusqu'à C26. L3 peut exposer la relation et `current.state` au helper, mais ne modifie pas le comportement de statut réel sans approbation explicite. Aucune technique n'est déduite de `session.profile`. CONNECT→SYN ne peut pas automatiquement clore (`D-07`).
- **Preuve spécifique au Finding :** `(session_id, finding.id, target_ip, protocol, target_port)` ; mise à jour de statut uniquement sur ce Finding ; aucun autre port/Finding ; aucune preuve globale.
- **L4** apportera la persistance nécessaire à la résolution réelle inter-exécutions (technique identique prouvée). L3 ne l'anticipe pas et ne fabrique aucune provenance.

### 6.5 UDP — résolution de la contradiction

Le message actuel « UDP scan complete » est **incompatible** avec un contexte `INCOMPLETE`/`UNKNOWN` sans gate SCAN-01. Résolution :

- Distinguer **exécution terminée** et **complétude prouvée**.
- Émettre exactement le message : `UDP scan finished — SCAN-01 gate unavailable; coverage not certified.` ; aucun second message variant lié au nombre de ports.
- Le contexte reste `INCOMPLETE`/`UNKNOWN` ; **jamais `COMPLETE`** ; le message dit explicitement que la couverture n'est pas certifiée.
- Les Findings et leur contrat restent inchangés ; aucun scan supplémentaire.
- Test : comparer le message complet à la chaîne exacte ci-dessus ; vérifier `completeness != COMPLETE`, qu'aucun résultat/texte ne prétend à une couverture complète/certifiée, et que les Findings sont identiques.

### 6.6 Préservation et intégrité Git (règles exécutables)

**Whitelist L3 explicite** (seuls chemins autorisés à apparaître comme nouveaux/modifiés) :

```text
core/scan_context.py
core/scan_comparability.py
core/scan_context_README.md
detect/tcp_scan.py
detect/udp_scan.py
recon/device_fingerprint.py
cli.py
tests/test_scan_context.py
tests/test_scan_comparability.py
tests/test_tcp_scan.py
tests/test_udp_scan.py
tests/test_device_fingerprint.py
tests/test_verify.py
agent-exchange/tool-01/TOOL-01-L3-HANDOFF-DELIVERY.md
```

**Fichiers protégés / préexistants** (doivent rester inchangés par L3) :

```text
core/database.py, core/finding.py, core/platform_runtime.py,
core/process_control.py, core/storage_paths.py, core/user_paths.py,
sentinel/*, reports/*, cleanup/*, docs/*,
core/dependencies.py, tests/test_cli_doctor.py, tests/test_dependencies.py,
tous les tests non listés dans la whitelist, tous les fichiers préexistants de agent-exchange/
```

- **L2 non-cli :** `core/dependencies.py`, `tests/test_cli_doctor.py`, `tests/test_dependencies.py` doivent avoir un `git diff HEAD -- <fichier>` **byte-identique** avant/après.
- **L2 `cli.py` :** L3 peut uniquement insérer du contenu ; preuve par snapshot complet pré-L3, diff pur insertions et reconstruction exacts (§8.4). Aucun changement L2 supprimé, réécrit ou déplacé.
- **Inventaire de base :** avant toute exécution L3, enregistrer status porcelain complet, `HEAD`, hash des patches staged, unstaged, inventaire chemin→SHA-256 de tous les fichiers non suivis et statut exact des chemins autorisés. Ne jamais faire `reset`, `checkout`, `restore`, `clean`, `stash pop/drop`, ni vider le staging.
- **Staged :** l'état initial peut être non vide. Capturer `git diff --cached --binary` et son SHA-256, l'inventaire `--cached --name-status -z` et les statuts XY. Au final, le patch staged et l'inventaire/statuts doivent être byte-identiques à l'état initial. Les changements de travail L3 restent unstaged. Ne jamais ajouter au staging, unstager ou modifier/supprimer un élément staged préexistant.
- **Porcelain :** parser `git status --porcelain=v1 -z --untracked-files=all`, en lisant les deux colonnes XY et les champs de chemin NUL (un renommage/copie possède un chemin source additionnel). Interdire tout statut contenant `D`, tout `R`/`C` et toute modification hors whitelist dans l'une ou l'autre colonne. Les statuts de base peuvent subsister seulement si la paire XY et le chemin (ou paire source/destination) correspondent exactement au snapshot initial. Ne pas tester seulement le premier caractère.
- **Fichiers préexistants non suivis :** manifeste chemin→SHA-256 avant/après ; chaque fichier initial doit exister et garder son empreinte. Pour la mission de rédaction 3.2, seul le plan lui-même est la cible documentaire modifiée. Pour l'implémentation L3 future, le plan sera protégé byte-à-byte.
- **Whitelist L3 future :** seuls les chemins de code/tests énumérés §4.4 peuvent être ajoutés/modifiés ; le seul nouveau document autorisé dans le dépôt est exactement `agent-exchange/tool-01/TOOL-01-L3-HANDOFF-DELIVERY.md`. Aucune règle de préfixe `agent-exchange/` n'est autorisée. Le handoff doit être absent au préflight (`test ! -e ...` et absence des entrées exactes dans index/status); s'il existe déjà ou est tracké, arrêt et demande au propriétaire.
- **Plan présentement révisé :** `agent-exchange/tool-01/TOOL-01-L3-IMPLEMENTATION-PLAN.md` existe déjà, non suivi au préflight ; il s'agit du seul document modifié par cette mission de planification, mais ce statut ne crée aucune permission pour une future implémentation L3 de le modifier.
- **Diff protégé/préexistant :** vérifier SHA-256 contenu/mode et statut Git pour chaque fichier ; tous les documents `agent-exchange/` préexistants sont inchangés en exécution L3. `docs/` et stash restent intacts.

---

## 7. Compatibilité

- **Linux :** types purs, adaptateurs XML, aucun privilège, aucun scan réel en test.
- **Windows :** reste inclus au périmètre V1 selon D-08, disponible par fonctionnalité ; aucune primitive POSIX non gardée. Validation réelle Windows de L3 `[DEFERRED]` si l'environnement n'est pas disponible ; cette différée de validation ne constitue pas une exclusion produit/support V1.
- **Dégradés :** UDP sans gate → `INCOMPLETE`/`UNKNOWN` ; contexte absent → `UNKNOWN` ; OS rc≠0/timeout ≠ rc0 sans match ; `-sn` 0 hôte ≠ XML absent ; A1 inchangé.

---

## 8. Tests et validation

Les tests décrits sont **à exécuter par l'implémenteur après autorisation L3** ; ce plan n'a exécuté aucun test produit ni suite TOOL-01. La commande prévue ci-dessous est ciblée et ne doit pas être étendue à une suite générale par la mission de planification.

### 8.1 Tests L3

Les tests ci-dessous sont prescrits à l'implémentation L3 après autorisation explicite. Ils n'ont pas été exécutés durant la mission de rédaction du plan. Une fixture minimale suit cette structure DTD (attributs/attributs requis illustratifs) :

```xml
<nmaprun scanner="nmap" version="7.95" xmloutputversion="1.05">
  <scaninfo type="connect" protocol="tcp" numservices="1" services="22"/>
  <verbose level="0"/><debugging level="0"/>
  <host><status state="up" reason="user-set" reason_ttl="0"/>
    <address addr="192.0.2.10" addrtype="ipv4"/>
    <ports><port protocol="tcp" portid="22">
      <state state="closed" reason="conn-refused" reason_ttl="0"/>
    </port></ports>
  </host>
  <runstats><finished time="1" elapsed="0.01" exit="success"/>
    <hosts up="1" down="0" total="1"/>
  </runstats>
</nmaprun>
```

Les horodatages et attributs sont synthétiques, aucun scan n'est exécuté. Le validateur DTD est utilisé contre la DTD Nmap officielle en environnement de test quand disponible ; si indisponible, inscrire explicitement « validation DTD non exécutée » et limiter la preuve aux assertions de structure et au parser XML (ne jamais annoncer DTD-validé).

| Fichier | Cas |
|---|---|
| `tests/test_scan_context.py` | enums/dataclasses immuables ; copie défensive ; scopes compacts ; mappings ; `RawNmapResult`→contexte ; `session_id`≠`network_id` ; HostObservation sans `subject_port`, PortObservation avec port obligatoire ; Windows mocké sans POSIX et périmètre V1 documenté |
| `tests/test_scan_comparability.py` | les 18 lignes de §6.2.2 chacune au moins une fois ; priorités `previous=None`→identité→protocole→technique UNKNOWN→scope→complétude UNKNOWN→compatibilité/couverture→dominance ; `CoverageValue` enum concret ; raison unique par premier cas ; `S`/`T`/`C` ; C27 ; `enrich` EQUAL état différent ; inclusions/disjoint ; D-10 |
| `tests/test_tcp_scan.py` | adaptateur contexte sur fixtures conformes Nmap ; port CLOSED explicite seulement ; ports absents/extraports ne deviennent pas CLOSED ; couverture run vs validité port testées séparément ; fonction publique inchangée ; A1 non régressé ; un seul appel `run_process_raw` |
| `tests/test_udp_scan.py` | jamais `COMPLETE` sans SCAN-01 ; message exact `UDP scan finished — SCAN-01 gate unavailable; coverage not certified.` ; contexte non complet ; aucune affirmation de couverture complète ; Findings inchangés ; XML invalide ≠ résultat vide |
| `tests/test_device_fingerprint.py` | remplacer/corriger fixtures non DTD-valides existantes (nmaprun sans attributs requis `scanner`, `version`, `xmloutputversion`; runstats/attributs requis manquants) ; OS_NO_MATCH avec `portused`, OS_MATCH_NO_CLASS avec `line` et attributs racine requis, discovery `-sn` zero hosts avec runstats complets, argv mismatch, runstats absents, host missing/down, XML absent/malformed, scaninfo contradictoire ; rc/timeout séparés ; une seule exécution |
| `tests/test_verify.py` | pur/injecté/CLI distincts ; OPEN précédent→CLOSED courant (observation conservée + current visible) ; mêmes techniques ; techniques différentes ; UNKNOWN ; observation locale valide malgré run incomplet ; `previous=None`; conflit EQUAL ; D-07 sans extension ; tests de statut conditionnés à C26/C28 |

### 8.1bis Matrice minimale ligne de vérité → test

Le plan prescrit au fichier `tests/test_scan_comparability.py` un test paramétré `CASE_ROWS` dont chaque élément porte `case_id=1..18`, les deux `PortObservation`, `subject_port`, et le tuple attendu `(coverage_before, coverage_now, compatibility, scope_relation, technique_relation, completeness_relation, dominance, reason)`. Un second test d'inventaire vérifie que `{case_id}` == `set(range(1,19))`; ainsi aucune ligne n'est oubliée ni dupliquée. Les cas 1, 2, 3, 5, 9, 10, 11, 12, 13, 14, 15, 16, 17 et 18 sont obligatoires indépendamment des arbitrages C27/C28 ; les assertions de verdict VERIFY restent séparées dans `tests/test_verify.py`.

### 8.2 Régressions ciblées (liste exhaustive, harmonisée avec §8.3)

- `tests/test_sentinel_manager.py`
- `tests/test_sentinel_baseline_reliability.py`
- `tests/test_sentinel_presentation.py`
- `tests/test_sentinel_stop_during_scan.py`
- `tests/test_platform_runtime.py`
- `tests/test_process_control.py`
- `tests/test_dependencies.py`
- `tests/test_cli_doctor.py`
- `tests/test_storage_paths.py`
- `tests/test_database_paths.py`

### 8.3 Commandes exactes (mêmes fichiers que §8.2)

```bash
HOME=$(mktemp -d /tmp/sentinelx-l3-XXXXXX) \
  bash -c "umask 022 && cd /home/anonymous/sentinelX && \
  venv/bin/python -m pytest --tb=short -q \
  tests/test_scan_context.py tests/test_scan_comparability.py \
  tests/test_tcp_scan.py tests/test_udp_scan.py \
  tests/test_device_fingerprint.py tests/test_verify.py \
  tests/test_sentinel_manager.py tests/test_sentinel_baseline_reliability.py \
  tests/test_sentinel_presentation.py tests/test_sentinel_stop_during_scan.py \
  tests/test_platform_runtime.py tests/test_process_control.py \
  tests/test_dependencies.py tests/test_cli_doctor.py \
  tests/test_storage_paths.py tests/test_database_paths.py"
```

**Pas de suite complète en L3.** Elle sera exécutée une seule fois à la fin de TOOL-01.

### 8.4 Inventaire Git explicite (staged, unstaged, HEAD, manifeste, whitelist)

Le préflight observé lors de la rédaction comprend des changements préexistants non liés à L3 : `cli.py`, `core/dependencies.py`, `tests/test_cli_doctor.py`, `tests/test_dependencies.py`, `docs/MASTER-REFERENCE.md`, `docs/IMPLEMENTATION-TRACKING.md` modifiés ; plusieurs documents sous `agent-exchange/` non suivis. Ils sont protégés et ne sont pas autorisés par simple appartenance à `agent-exchange/`. Le handoff autorisé est absent au préflight observé ; son état doit être revérifié au futur préflight.


**Avant implémentation — snapshot immuable, sans effets Git :**

```bash
set -eu
mkdir -p /tmp/opencode/tool-01-l3-preflight
P=/tmp/opencode/tool-01-l3-preflight

git rev-parse HEAD > "$P/head-before"
git status --porcelain=v1 -z --untracked-files=all > "$P/status-before.z"
git diff --binary > "$P/unstaged-before.patch"
git diff --cached --binary > "$P/staged-before.patch"
sha256sum "$P/unstaged-before.patch" "$P/staged-before.patch" > "$P/patch-hashes-before"
git diff --cached --name-status -z > "$P/staged-names-before.z"
git diff HEAD --name-status -z > "$P/head-names-before.z"
git ls-files --others --exclude-standard -z > "$P/untracked-before.z"
# Untracked paths hash individually using Python/os.scandir + SHA-256; support spaces/newlines.
# Capture protected L2 files and all pre-existing agent-exchange paths, with path+type+mode+SHA.
# Record whether handoff is absent and whether the L3 plan is tracked/untracked.
```

Le snapshot doit être archivé hors du dépôt dans `/tmp/opencode`, en gardant les chemins NUL-delimited. Le script de hash doit ouvrir chaque fichier par chemin exact; il ne doit jamais parser la sortie d'une commande séparée par espaces.

**Après implémentation :** reprendre exactement les mêmes commandes et produire les artefacts `*-after`. Les validations sont :

1. `HEAD` identique ; comparer byte-à-byte les patches staged before/after et l'inventaire `--cached --name-status -z` ; staging initial possiblement non vide conservé tel quel. L'absence d'une modification staged nouvelle est contrôlée aussi par `git diff --cached`.
2. Parser les statuts `--porcelain=v1 -z` en X/Y + chemin NUL. Rejeter suppression dans l'une ou l'autre colonne ; renames/copies rejetés après consommation de leurs deux noms. Les statuts initiaux hors whitelist doivent être byte-identiques; les seuls changements de statut admis sont des worktree modifications/ajouts aux chemins exacts whitelistés. Les nouveaux fichiers doivent être explicitement listés plus bas.
3. Manifeste untracked chemin exact→type/mode/SHA-256 ; chemins préexistants inchangés, y compris les fichiers `agent-exchange/`; nouveaux chemins uniquement ceux explicitement autorisés. L'index séparé est comparé indépendamment par patch et name-status.
4. Handoff exact absent au préflight (`test ! -e ...` et `git ls-files --error-unmatch` négatif), puis fichier régulier non symlink; tout autre nouveau chemin dans `agent-exchange/`, quel que soit son préfixe, échoue.
5. L2 non-CLI inchangé octet-à-octet ; fichiers protégés et documents canoniques en contenu + statut identiques.
6. `cli.py` : contrôle snapshot/diff-insertions/reconstruction ci-dessous. Une recherche textuelle ou inclusion de lignes/hunks ne prouve rien.

**Validateur de statut porcelain NUL (à appliquer au snapshot avant/après) :**

```python
from pathlib import Path

def parse_porcelain_z(path):
    fields = Path(path).read_bytes().split(b"\\0")
    rows, i = {}, 0
    while i < len(fields) and fields[i]:
        record = fields[i]
        if len(record) < 4 or record[2:3] != b" ":
            raise AssertionError(f"invalid porcelain record: {record!r}")
        xy = record[:2].decode("ascii")
        dest = record[3:].decode("utf-8", "surrogateescape")
        i += 1
        src = None
        if "R" in xy or "C" in xy:
            if i >= len(fields) or not fields[i]:
                raise AssertionError("rename/copy missing source")
            src = fields[i].decode("utf-8", "surrogateescape")
            i += 1
            raise AssertionError(f"rename/copy forbidden: {src!r} -> {dest!r}")
        if "D" in xy:
            raise AssertionError(f"deletion forbidden: {xy} {dest!r}")
        if dest in rows:
            raise AssertionError(f"duplicate status path: {dest!r}")
        rows[dest] = xy
    return rows

before = parse_porcelain_z("/tmp/opencode/tool-01-l3-preflight/status-before.z")
after = parse_porcelain_z("/tmp/opencode/tool-01-l3-preflight/status-after.z")
WORKTREE = {
    "core/scan_context.py", "core/scan_comparability.py", "core/scan_context_README.md",
    "detect/tcp_scan.py", "detect/udp_scan.py", "recon/device_fingerprint.py", "cli.py",
    "tests/test_scan_context.py", "tests/test_scan_comparability.py", "tests/test_tcp_scan.py",
    "tests/test_udp_scan.py", "tests/test_device_fingerprint.py", "tests/test_verify.py",
    "agent-exchange/tool-01/TOOL-01-L3-HANDOFF-DELIVERY.md",
}
NEW_ALLOWED = {
    "core/scan_context.py", "core/scan_comparability.py", "core/scan_context_README.md",
    "tests/test_scan_context.py", "tests/test_scan_comparability.py",
    "agent-exchange/tool-01/TOOL-01-L3-HANDOFF-DELIVERY.md",
}
for path, xy in before.items():
    if path not in WORKTREE:
        assert after.get(path) == xy, f"pre-existing status changed: {path}"
    else:
        assert after.get(path, "  ")[0] == xy[0], f"index status changed: {path}"
for path, xy in after.items():
    if path not in before:
        assert path in NEW_ALLOWED and xy == "??", f"new path unauthorized/staged: {path} {xy}"
    elif path in WORKTREE:
        assert xy[0] == before[path][0], f"staged state changed: {path}"
```

Ce parseur vérifie les chemins/stats mais ne remplace pas la comparaison byte-identique du patch staged, de la liste indexée et des hashes untracked. La whitelist porte sur des chemins explicites ; aucune vérification `startswith("agent-exchange/")` n'est permise.

**Contrôle vérifiable des modifications L2 préexistantes de `cli.py` :**

Avant toute édition, copier byte-à-byte `cli.py` vers le snapshot externe (`cli-before.py`), garder SHA-256 + mode + taille, et vérifier que cette copie est exactement le résultat du `git diff HEAD -- cli.py` préflight appliqué au blob `HEAD` (reconstruction patch-base; les hashs du blob HEAD, patch et fichier sont conservés). Après les changements L3 :

1. Produire le diff exact entre `cli-before.py` et le `cli.py` final (`diff -u` ou un patch Git no-index) et valider qu'il s'agit **uniquement d'insertions L3** : aucune ligne/caractère supprimé ou remplacé du fichier snapshot, aucun déplacement de bloc ; chaque insertion est située entre ancres de contexte qui existaient dans le snapshot.
2. Appliquer ce patch d'insertions à une copie du snapshot (dans `/tmp/opencode`, jamais sur le dépôt), puis comparer octet-à-octet et SHA-256 le résultat reconstruit avec le `cli.py` final. Tout écart fait échouer le contrôle.
3. Contrôler que chaque insertion appartient à une zone L3 autorisée (§4.2) et que le snapshot L2 entier demeure identique, en même ordre et contexte puisqu'il est l'entrée inchangée du patch. Les tests/presence de hunk sont des diagnostics supplémentaires, pas la preuve principale.
4. Si L3 doit remplacer/supprimer une ligne du snapshot ou que le patch ne peut pas être représenté comme insertions pures, déclarer **NON PROUVÉ/ARRÊT**, demander au propriétaire une stratégie de fusion explicite ; ne pas annoncer « L2 préservé ».

Cette procédure peut établir que `cli.py` final = snapshot exact pré-L3 + ajouts uniquement si le diff est réellement composé d'insertions pures et si la reconstruction byte-identique réussit. Elle ne valide ni l'intention métier ni l'origine des changements L2 préflight, et ne doit pas être annoncée « L2 préservé » si une étape échoue.

**Limite de démonstration :** une comparaison de travail ne prouve pas l'origine propriétaire ou le caractère légitime d'un changement déjà présent au préflight. Elle démontre seulement la non-altération du snapshot, sans revendiquer davantage.

---

## 9. Critères d'acceptation

| # | Critère | Preuve |
|---|---|---|
| C1 | Types `Technique`/`Completeness`/`ObservedPortState`, contextes Audit/Sentinel, `ObservationOrigin` sans port forcé, HostObservation sans `subject_port`, PortObservation avec port obligatoire | tests + lecture |
| C2 | Scopes compacts et inclusion sans expansion | `test_scan_context` |
| C3 | `compare` et `enrich` séparés et purs ; `ReasonCode`/`EnrichReasonCode` séparés ; priorités déterministes ; `previous=None` anticipé | `test_scan_comparability` |
| C4 | Table §6.2.2 testée ligne par ligne sans doublons, colonnes coverage explicites, `previous=None` premier, UNKNOWN technique/complétude avant dominance, `ReasonCode` stable et `CoverageValue` enum Python concret | tests |
| C5 | `direction` = projection pure de `technique_relation` ; pas de double source de vérité | tests |
| C6 | 5 cas VERIFY V2.1 §4.4 analysés selon §6.2.6 ; cas importants associés à tests unitaires et injections | tests |
| C7 | **D-07** interdit que CONNECT→SYN produise automatiquement `VERIFIED`; tout verdict explicite éventuel attend C28 | tests VERIFY + décision propriétaire |
| C8 | `compare`/`enrich` exposent correctement l'observation courante ; `enrich` peut conserver l'état antérieur à EQUAL sans masquer `current.state`; interfaces prêtes pour VERIFY | tests unitaires/injectés |
| C9 | Preuve VERIFY spécifique au Finding (session/cible/protocole/port/id) | tests |
| C10 | `RawNmapResult` : **une seule exécution** par invocation et partage findings/contexte | tests (compteur d'appels) |
| C11 | Preuve exacte : `scaninfo` cohérent ; XML conforme à DTD ; run completion, portée demandée et couverture port séparées ; extraports non attribués ; aucun port absent déclaré CLOSED | fixtures |
| C12 | Mapping des erreurs + `ScanInterrupted` propagée, aucun `RawNmapResult` fabriqué, `CANCELLED` à la frontière | tests |
| C13 | UDP : aucun état `COMPLETE` sans gate ; message exact requis ; aucune revendication de couverture certifiée ; Findings inchangés | `test_udp_scan` |
| C14 | Fixtures Nmap DTD-valides et comptes scope/port/extraports vérifiés ; OS, discovery 0-host, host absent/down, XML absent/incomplet, contradictions | tests DTD/fixtures |
| C15 | Dataclasses réellement immuables ; copie défensive + `MappingProxyType`/tuple ; `options` sans env/secrets | `test_scan_context` |
| C16 | A1 non régressé ; fonctions publiques inchangées | tests A1 + scanners |
| C17 | Aucun changement schéma/`scan_outcomes`/`Finding`/pipeline/`database.py` | `git diff` |
| C18 | Non-altération démontrée des changements L2 dans `cli.py` par snapshot exact + diff d'insertions pures + reconstruction hash ; L2 non-cli byte-identique | scripts §8.4, sinon NON PROUVÉ |
| C19 | Manifeste par chemin/hash ; porcelain XY : suppressions staged/unstaged, renommages (source et destination), modifications non autorisées ; staging final identique au staging initial | scripts §8.4 |
| C20 | Aucun scan réel/`sudo`/`setcap`/`NMAP_PRIVILEGED` ; mocks/fakes uniquement | revue/tests |
| C21 | Aucun commit/push/branche changée ; documents préexistants de `agent-exchange/` préservés ; seul handoff exact créable en L3 si absent au préflight | inventaire Git |
| C22 | `EnrichedState` et `EnrichReasonCode` distincts de `ObservationRelation/ReasonCode` ; consolidation testée et séparée du cycle de vie VERIFY | tests |
| C23 | Fixtures XML conformes à DTD réelle ; run completeness, port attribution, extraports, host missing/down, absence de `<port>` distincts | tests DTD/fixtures |
| C24 | Aucun comportement de statut VERIFY n'est changé par L3 sans C26/C28 ; le code existant reste intact ; D-07 est respecté | tests de non-régression + décisions propriétaires |
| C25 | `agent-exchange/tool-01/TOOL-01-L3-HANDOFF-DELIVERY.md` est le seul chemin nouveau autorisé ; absence du fichier et de l'entrée index au préflight, sinon arrêt | `git ls-files`, porcelain exact |
| C26 | Proposition indépendante : aucun VERIFY réel ne produit `VERIFIED` avant L4 ; choix A/B/C en §2.1 ; non normative sans validation | décision propriétaire |
| C27 | Arbitrage de politique produit pour preuves locales explicites lorsque complétude globale diffère ; options A/B/C en §6.2.2 ; comportement provisoire = conservation + conflit, non décision produit | décision propriétaire si le comportement produit doit être figé |
| C28 | Arbitrage spécifique VERIFY CONNECT→SYN : D-07 interdit VERIFIED automatique ; décider si un VERIFIED ciblé est possible sous conditions explicitement approuvées, ou si résultat PARTIAL | décision propriétaire avant intégration du cycle de vie |

---

## 10. Risques et conditions d'arrêt

### Risques

1. **Régression A1** : modifier `detect.tcp_scan.PortState`/`HostTcpObservation`. *Mitigation : types distincts, adaptateurs, tests A1.*
2. **Politique VERIFY non résolue** : modifier le statut réel VERIFY sans arbitrage C26/C28. Ces points sont des propositions, pas des décisions acquises.
3. **Seconde exécution Nmap** : contexte obtenu par un second run. *Interdit ; compteur d'appels.*
4. **Surpromesse UDP** : état `COMPLETE` ou claim de couverture certifiée sans gate. *Corrigé §6.5.*
5. **Provenance fictive** : déduire la technique précédente du profil. *Interdit ; `UNKNOWN` en L3.*
6. **Immuabilité factice** : `frozen=True` avec champs `list/dict` mutables. *Corrigé §6.1.*
7. **Contrat public** : retour des scanners modifié. *Interdit.*
8. **Windows** : POSIX non gardé ; Windows reste V1 selon D-08. *Tests réels différés si indisponible, sans retirer la fonction du périmètre.*
9. **Débordement L4/L5** : persistance/baseline. *Hors L3 → arrêt.*

### Conditions d'arrêt

- Modifier `Finding`, `FindingStatus`, `scan_outcomes`, le schéma, `core/database.py`, `platform_runtime.py`, `process_control.py`, les fonctions publiques des scanners.
- Ajouter une persistance/migration (L4) ou implémenter le gate SCAN-01.
- Déclarer UDP `COMPLETE`.
- Déduire une technique antérieure du profil. Toute évolution du verdict VERIFY doit respecter D-07 et les décisions C26/C28 ; aucune règle n'est présumée.
- Fabriquer un `RawNmapResult` après une `ScanInterrupted` (l'exception doit se propager ; `CANCELLED` seulement à la frontière qui capture explicitement).
- Exécuter un scan/`sudo`/`setcap`/`NMAP_PRIVILEGED`.
- Modifier les changements L2 préexistants de `cli.py`, `docs/`, ou créer un chemin non autorisé sous `agent-exchange/` (seul le handoff exact, absent au préflight, est admis).
- Introduire C26 ou C28 sans validation, ou trancher arbitrairement un cas VERIFY que le contrat propriétaire ne couvre pas.
- Nouvel échec A1/VERIFY non expliqué.

---

## 11. Estimation du diff

| Zone | Ampleur |
|---|---|
| `core/scan_context.py` | ~300-400 lignes |
| `core/scan_comparability.py` | ~220-300 lignes |
| README module | ~20-30 lignes |
| Adaptateurs scanners | ~150-220 lignes ajoutées |
| `cli.py` (garde D-07) | ~40-80 lignes additives |
| Tests | ~600-800 lignes |
| **Total** | **~1 330-1 830 lignes**, sans refactorisation large |

---

## 12. Prompt complet destiné à l'implémenteur

> **Contexte.** Le snapshot observé lors de la rédaction était la branche `a4-arena`, HEAD `095f023...`; les valeurs historiques ne remplacent jamais le préflight réel de l'implémenteur. L0/L1 livrés ; L2 présent en modifications locales non commitées. Capturer l'état réel avant toute édition, garder tout staged initial et préserver `docs/`, les fichiers existants de `agent-exchange/` et `stash@{0}`.
>
> **Décisions acquises.** D-01 tables append-only (L4) ; D-02 `scan_outcomes` 4 colonnes ; D-03 opérations persistantes refusées sous root, doctor read-only autorisé ; D-04 DEC-05 ; D-05 doctor sans mkdir/probe/écriture automatique ; D-06 enum4linux-ng absent = SMB indisponible seulement ; **D-07 interdit exclusivement VERIFY CONNECT→SYN automatique vers `VERIFIED`** ; D-08 Windows V1 par fonctionnalité, priorité Linux ; D-09 D2 exclu, D1 facultatif/externe/jamais automatique, Nmap et Scapy indépendants ; D-10 version Nmap hors comparabilité ; D-11 `--relearn` confirmé sans dégradation ; D-12 aucune purge automatique.
>
> **Objectif L3.** `core/scan_context.py` (types immuables, scopes, adaptateurs), `core/scan_comparability.py` (`compare`/`enrich` purs), adaptateurs TCP/UDP/discovery/OS, garde VERIFY D-07. **Aucune persistance, aucun scan réel, aucun commit.**
>
> **Règles critiques.** (a) Ne jamais déduire la technique antérieure du profil ; `previous=None` reste `PREVIOUS_UNKNOWN` mais VERIFY reçoit `current.state`. (b) D-07 interdit uniquement CONNECT→SYN automatiquement `VERIFIED`. (c) C26 (restriction générale) et C28 (transition CONNECT→SYN spécifique) sont propositions distinctes, non normatives sans validation. (d) C27 conflits de complétude globale/proof locale est soumis à arbitrage. (e) Une seule exécution Nmap ; preuve par XML/argv/résultat réel. (f) UDP jamais `COMPLETE` sans SCAN-01 gate ; message exact de §6.5. (g) Aucun `<port>` absent ou extraports agrégé ne devient CLOSED. (h) L2 préserver par contrôle reconstructible §8.4 ; staging initial conservé, pas effacé. (i) Windows reste V1 ; validation réelle différée si nécessaire.
>
> **Fichiers autorisés.** `core/scan_context.py`, `core/scan_comparability.py`, `core/scan_context_README.md`, `detect/tcp_scan.py`, `detect/udp_scan.py`, `recon/device_fingerprint.py`, `cli.py`, `tests/test_scan_context.py`, `tests/test_scan_comparability.py`, `tests/test_tcp_scan.py`, `tests/test_udp_scan.py`, `tests/test_device_fingerprint.py`, `tests/test_verify.py`.
>
> **Protégés.** `core/database.py`, `core/finding.py`, `core/platform_runtime.py`, `core/process_control.py`, `core/storage_paths.py`, `core/user_paths.py`, `sentinel/*`, `reports/*`, `cleanup/*`, `docs/*`, tous les fichiers préexistants de `agent-exchange/` dont le plan, autres tests.
>
> **Ordre.** (0) préflight + inventaires Git + lecture V2.1 §4/§5/§6/§7/§13 + code A1/VERIFY ; (1) types/scopes ; (2) `compare`/`enrich` + table de vérité ; (3) adaptateur TCP une seule exécution ; (4) UDP/discovery/OS ; (5) garde VERIFY D-07 ; (6) tests + rapport.
>
> **Tests obligatoires.** La commande exacte de §8.3. Pas de suite générale TOOL-01. Puis §8.4 : manifeste par chemin/hash, porcelain XY, staging final identique au staging initial, fichiers protégés inchangés, contrôle reconstruction/contexte L2. Aucun mock présenté comme scan réel.
>
> **Rapport de livraison.** Seul chemin `agent-exchange/` nouveau autorisé : `agent-exchange/tool-01/TOOL-01-L3-HANDOFF-DELIVERY.md`, à condition qu'il soit absent/non tracké au préflight. Rapporter état Git, commandes, preuves C1-C28, décisions pendantes, limites, résultat exact du contrôle L2 (PASS ou NON PROUVÉ) et absence de commit/push.
>
> **Conditions d'arrêt.** Toute modification de `Finding`, `FindingStatus`, `scan_outcomes`, schéma, persistance, `database.py`, `platform_runtime.py`, `process_control.py`, fonctions publiques des scanners, changements L2 préexistants de `cli.py`, ou règle VERIFY non couverte par les décisions acquises ; toute introduction de C26/C27/C28 sans validation ; tout `RawNmapResult` fabriqué après une `ScanInterrupted` ; tout scan/`sudo`/`setcap`/`NMAP_PRIVILEGED` ; tout commit/push ; tout test A1/VERIFY échouant sans explication : **arrête-toi et signale-le au propriétaire**.

---

*Révision documentaire uniquement. Aucun code, test, schéma, document canonique, commit ou branche modifié. Aucun scan réseau. L3 n'a pas été commencé.*
