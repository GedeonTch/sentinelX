# SENTINELX — TOOL-01 L3
## Audit architectural ciblé — rapport

**Date** : 2026-11-30  
**Périmètre** : audit READ-ONLY, strictement ciblé sur les cinq points demandés (A–E)  
**Base documentaire** : TOOL-01-L3-IMPLEMENTATION-PLAN.md (rév. 3.2), TOOL-01-L3-AUDIT-Freebuff-3.3-CLEAN-R2.2.md, TOOL-01-L3-IMPLEMENTATION-DECISIONS.md  
**État du code observé** : `core/scan_context.py` lot 1 livré (types purs, 602 lignes) ; `core/scan_comparability.py` absent ; `tests/test_scan_context.py` / `tests/test_scan_comparability.py` absents ; `certify_tcp_run` / `RunCertificate` / `InvocationEvidence` absents de `scan_context.py` ; aucun commit L3 appliqué.

---

## 1. Verdict exécutif

L'architecture et les interfaces prévues sont **cohérentes et suffisantes pour avancer**. Aucun BLOCKER n'est identifié.

La couche L3 repose sur des contrats internes bien délimités : types purs immuables, fonctions pures sans I/O, séparation stricte entre comparaison, consolidation et décision VERIFY. Ces propriétés rendent la chaîne traçable et testable sans persistance.

Quatre points FOLLOW-UP méritent attention avant ou pendant les prochains lots : un gap entre `scan_context.py` lot 1 et les composants de certification (attendus dans le même lot selon R2.2) ; une dépendance implicite entre `InvocationEvidence` et les adaptateurs ; un contrat `enrich` qui transporte la paire mais pas le reçu entrant dans la signature visible ; et l'absence de tests de non-régression A1 dans la liste de régressions du plan.

**Recommandation : poursuivre l'implémentation.** Les points suivants sont à vérifier à la stabilisation du lot de types.

---

## 2. BLOCKER — aucun

Aucun blocage technique démontré.

---

## 3. FOLLOW-UP

### FU-01 — `certify_tcp_run`, `RunCertificate`, `InvocationEvidence` absents de `scan_context.py` lot 1

**Fichier et symboles** : `core/scan_context.py` (602 lignes actuelles) ; `certify_tcp_run`, `RunCertificate`, `InvocationEvidence`.

**Fait observé** : R2.2 §C.2.2 et §C.7.2 placent `certify_tcp_run` et les types associés dans `core/scan_context.py`. Le lot 1 livré contient uniquement les types, les enums, les scopes et `origin_matches_context`. Ces trois composants sont absents.

**Conséquence pratique** : les adaptateurs `detect/tcp_scan.py`, `detect/udp_scan.py` et `recon/device_fingerprint.py` ne peuvent pas être implémentés tant que `certify_tcp_run` n'existe pas, car c'est le point d'entrée qui produit le `RunCertificate` dont chaque observation copie la complétude (§C.3.5). Sans ce composant, le flux `RawNmapResult → contexte → observation` reste interrompu à mi-chemin.

**Correction minimale** : livrer `InvocationEvidence`, `RunCertificate`, `TargetCoverage` (déjà présent), `certify_tcp_run` et les types `CertificationDefect` (déjà présent) dans le même lot que les types purs, ou dans un sous-lot immédiatement suivant, avant d'attaquer les adaptateurs scanners. R2.2 §C.7 en décrit le contrat en détail ; aucun changement architectural n'est requis.

**Lot concerné** : lot 1 en cours / lot 2 (adaptateurs).

---

### FU-02 — `enrich()` : signature visible vs contrat de paire liée

**Fichier et symboles** : `core/scan_comparability.py` (à créer) ; `enrich()`.

**Fait observé** : le plan 3.2 §6.2.5 décrit `enrich(previous_state, current_port_observation, relation)`. R2.2 §C.4.5 remplace cette signature par `enrich(pair: ObservationPair, relation: BoundRelation, prior: PreviousConsolidatedState | None) -> EnrichedState`. La signature du plan 3.2 et celle de R2.2 sont incompatibles ; `enrich` selon R2.2 reçoit la paire entière, vérifie `relation.pair is pair`, et exige que `prior` soit membre exact des reçus de la chaîne.

**Conséquence pratique** : si l'implémenteur utilise la signature du plan 3.2 (qui a une présence documentaire plus ancienne), il manquera les vérifications d'identité de paire, rendant impossible la détection d'un mélange d'objets de paires différentes. R2.2 §C.4.5 est la référence normative retenue dans IMPLEMENTATION-DECISIONS §Mandat technique.

**Correction minimale** : implémenter `enrich` avec la signature R2.2 (`pair`, `relation`, `prior`). Aucun changement architectural ; il s'agit uniquement d'appliquer la version la plus récente du contrat. L'implémenteur doit utiliser R2.2 §C.4.5 comme seule référence pour la signature.

**Lot concerné** : lot `scan_comparability.py`.

---

### FU-03 — Régressions A1 absentes de la liste des tests ciblés

**Fichier et symboles** : `tests/test_scan_comparability.py` (plan §8.3, §8.2) ; `sentinel/monitor.py` lignes 37–102 et 290–334.

**Fait observé** : la section §8.2 du plan liste les régressions ciblées à exécuter. `tests/test_sentinel_manager.py` y figure. `tests/test_sentinel_monitor.py` aussi. Mais le plan §5 indique explicitement que A1 utilise `detect.tcp_scan.PortState` et `HostTcpObservation`, et que L3 introduit des types distincts (`ObservedPortState` ≠ `PortState`, pas d'`UNCERTAIN`). La commande §8.3 inclut `test_sentinel_manager.py` mais n'inclut pas `tests/test_sentinel_monitor.py` directement dans le premier groupe — ce fichier n'est pas dans la liste d'appel `pytest` de §8.3.

**Conséquence pratique** : si un adaptateur introduit une dépendance accidentelle entre `ObservedPortState` et `PortState`, ou modifie un import utilisé par A1, `test_sentinel_monitor.py` ne sera pas exécuté dans la commande prescrite et la régression ne sera pas détectée immédiatement.

**Correction minimale** : ajouter `tests/test_sentinel_monitor.py` à la commande §8.3, ou vérifier à la réception que son exécution séparée confirme zéro régression. Aucun changement de code requis.

**Lot concerné** : phase de test L3.

---

### FU-04 — `ScanInterrupted` : frontière de capture dans les adaptateurs

**Fichier et symboles** : `recon/device_fingerprint.py` (`_run_nmap`, `_run_nmap_ping`, `_run_nmap_os`) ; plan §6.3, R2.2 §C.7.2.

**Fait observé** : `_run_nmap` appelle `run_process` (pas `run_process_raw`). Les adaptateurs L3 devront appeler `run_process_raw`, qui propage `ScanInterrupted`. Le plan §6.3 précise que les scanners peuvent capturer `ScanInterrupted` uniquement pour le traduire en exception scanner et construire un `CancelledContext` séparé, puis ré-élever. `_run_nmap` capture actuellement `Exception` (via le retour `None` implicite) ; la migration vers `run_process_raw` devra veiller à ne pas avaler `ScanInterrupted`, qui dérive de `BaseException`.

**Conséquence pratique** : si l'adaptateur `device_fingerprint` copie le pattern `except Exception` existant autour du nouvel appel `run_process_raw`, il capturera les `OSError` et `TimeoutExpired` mais laissera passer `ScanInterrupted`. C'est le comportement correct — mais le contrat doit être explicitement appliqué. Aucun risque d'introduction involontaire si l'implémenteur lit §6.3.

**Correction minimale** : vérifier à la revue de chaque adaptateur qu'aucun `except Exception` ou `except BaseException` n'enveloppe l'appel `run_process_raw` de manière à convertir `ScanInterrupted` en `None` ou en `RawNmapResult`. Le test prescrit (§8.1 `test_device_fingerprint.py` : `ScanInterrupted` traverse `run_process_raw`) est suffisant comme garde.

**Lot concerné** : lot adaptateurs (tcp_scan, udp_scan, device_fingerprint).

---

## 4. NON-BLOCKING

### NB-01 — `_check_tcp_xml` versus critères de certification L3

**Fichier** : `detect/tcp_scan.py` lignes ~550–640 ; R2.2 §C.7.1.

**Fait observé** : R2.2 §C.7.1 documente en détail ce que `_check_tcp_xml` vérifie réellement (8 conditions). Il note explicitement ce qu'il ne vérifie pas : attributs racine `scanner`/`version`/`xmloutputversion`, `runstats/hosts total/up/down`, `scaninfo/@type` ou `@services` vs argv, appartenance du port au scope, présence des attributs `<state reason reason_ttl>`, unicité d'adresse par cible, comptabilité par cible en multi-hôtes (il ne regarde que `up_hosts[0]`). `certify_tcp_run` appliquera des critères plus stricts. Cette différence est intentionnelle et documentée.

**Conséquence pratique** : aucune. Le contrat public de `tcp_scan` reste inchangé. `certify_tcp_run` est un composant interne de L3 qui s'applique au flux d'observations, pas au flux de Findings publics. L'implication documentée au §F01-F24 (sur les `SINGLE_HOST_TCP_FIXTURES`, `certify` implique `_check_tcp_xml` mais pas l'inverse) est une propriété de test, pas une contrainte d'implémentation.

**Valeur si corrigé** : aucune action requise. À noter dans les tests comme différence de couverture.

---

### NB-02 — Message UDP : deux emplacements à corriger

**Fichier** : `detect/udp_scan.py` lignes ~145–147.

**Fait observé** : deux messages distincts actuels (`UDP scan complete — X open port(s) found.` / `UDP scan complete — no confirmed open UDP ports on {target}.`) doivent être remplacés par le message exact `UDP scan finished — SCAN-01 gate unavailable; coverage not certified.` aux deux emplacements (§6.5, R2.2 §C.8). Les deux sites sont connus et localisés.

**Conséquence pratique** : aucune sur le fonctionnement actuel. La correction est triviale et fait partie du lot L3 normal.

---

## 5. Interfaces et responsabilités

### Flux global — état de cohérence

Le flux prévu est :

```
RawNmapResult
  → InvocationEvidence (au point d'appel, argv attesté)
  → certify_tcp_run() → RunCertificate
  → ScanContextBase (complétude copiée depuis le certificat)
  → ObservationOrigin (copie depuis contexte)
  → PortObservation / HostObservation (run_completeness copiée)
  → ObservationHandle (producteur conserve le lien)
  → ObservationPair (coordinateur)
  → compare(pair, port) → BoundRelation
  → enrich(pair, relation, prior) → EnrichedState (+ next_receipt)
  → assess_verify_closure(...) → VerifyAssessment
```

**Ce qui est présent dans le code** : `RawNmapResult` (dans `core/process_control.py`, livré L1) ; tous les enums et types de base (`ScanContextBase`, `AuditSessionContext`, `SentinelCycleContext`, `ObservationOrigin`, `HostObservation`, `PortObservation`, `TargetCoverage`, `CertificationDefect`, `origin_matches_context`, scopes) dans `core/scan_context.py` lot 1.

**Ce qui est absent et requis pour la suite** :
- `InvocationEvidence` — point d'entrée du flux, lie l'argv attesté au résultat
- `RunCertificate` — sortie de `certify_tcp_run`, source de complétude pour toutes les observations TCP
- `certify_tcp_run()` — la seule fonction autorisée à déduire la complétude depuis le XML
- `ObservationHandle`, `ChainToken`, `ObservationPair` — transporteurs de relations (dans `scan_comparability.py`)
- `compare()`, `enrich()`, `assess_verify_closure()` — cœur de la logique de relation (dans `scan_comparability.py`)
- `ProducerSnapshot`, `ControlRequest`, `HistoryEntry` — couche de provenance VERIFY (dans `scan_comparability.py`)

**Ruptures de flux potentielles** : aucune rupture architecturale. Les interfaces sont clairement définies dans R2.2. La seule question ouverte est l'ordre de livraison : `certify_tcp_run` doit précéder les adaptateurs, et les adaptateurs doivent précéder les tests d'intégration VERIFY.

### Distinction complétude globale / preuve locale

La séparation est correctement conçue à trois niveaux distincts et non substituables :
- `ScanContextBase.completeness` : complétude du run global
- `TargetCoverage.certified` : certification par cible
- `PortObservation.attribution` + `state_origin` : preuve locale du port

Ces trois niveaux sont portés par des champs séparés dans des types séparés. Aucune confusion architecturale identifiée.

### Transmission des preuves et préparation L4

Le contrat L3 ne persiste rien (D-01). Toutes les preuves vivent en mémoire pendant l'exécution. `PreviousConsolidatedState` (le « reçu ») est l'interface prévue pour permettre à L4 d'injecter un état persisté comme `prior` à `enrich()`. Cette interface est propre : `prior: PreviousConsolidatedState | None` accepte `None` (état L3 sans persistance) et une valeur persistée (L4). Aucune modification architecturale n'est requise pour accueillir L4.

---

## 6. Recommandation opérationnelle

**Continuer l'implémentation.**

Ordre suggéré pour la suite immédiate du lot `scan_context.py` :

1. Ajouter `InvocationEvidence`, `RunCertificate` et `certify_tcp_run()` à `core/scan_context.py` (ou dans un fichier séparé autorisé par le plan — vérifier que le plan 3.2 §4.4 liste bien `scan_context.py` comme emplacement). Ces composants doivent être livrés **avant** de toucher aux adaptateurs scanners.

2. Créer `core/scan_comparability.py` avec `ObservationHandle`, `ObservationPair`, `compare()`, `enrich()`, `assess_verify_closure()` et les types de provenance VERIFY. Utiliser la signature R2.2 §C.4.5 pour `enrich`, pas celle du plan 3.2 §6.2.5 (voir FU-02).

3. Modifier les adaptateurs (`detect/tcp_scan.py`, `detect/udp_scan.py`, `recon/device_fingerprint.py`) une fois les deux fichiers ci-dessus stables.

4. Corriger le message UDP aux deux emplacements (`udp_scan.py`) dans le même lot que les adaptateurs.

5. Ajouter `tests/test_sentinel_monitor.py` à la commande de test §8.3 ou l'exécuter séparément à la réception.

**Points à vérifier après stabilisation** :
- Chaque adaptateur appelle `run_process_raw` exactement une fois (compteur de fakes, C10).
- Aucun `except Exception` n'avale `ScanInterrupted` dans les adaptateurs.
- La copie de complétude dans chaque `PortObservation.run_completeness` correspond exactement à `producer_context.completeness` du `RunCertificate` associé.

Les trois arbitrages en attente (C26, C27, C28) ne bloquent pas la livraison de L3. Les tests injectés les couvrent par injection sans toucher au comportement CLI réel. Aucune décision n'est requise de la part du propriétaire pour démarrer les prochains sous-lots.

---

*Audit READ-ONLY. Aucun fichier modifié. Aucun commit. Aucun scan réseau.*
