# SENTINELX — TOOL-01 L3 — LOT 3 : clarification C27 et contrat consolidé

**Date :** 2026-12-05
**Agent / modèle :** Kiro (Auto, sélection dynamique)
**Ticket / lot :** TOOL-01 / L3 LOT 3
**Type :** DECISIONS (clarification soumise au propriétaire)
**Statut :** OPEN — proposition ; aucun arbitrage prononcé ici
**Autorité :** aucune. Ce document identifie une contradiction documentaire, propose une
formulation de C27 et consolide le contrat LOT 3 sur des décisions déjà approuvées ou à
approuver. Rien ici ne vaut décision propriétaire.
**Entrées :** R2.2 (`TOOL-01-L3-AUDIT-Freebuff-3.3-CLEAN-R2.2.md`, SHA `074e1b56…`),
plan L3 rév. 3.2, `TOOL-01-L3-IMPLEMENTATION-DECISIONS.md` §6 (ligne C26/C27/C28),
`docs/MASTER-REFERENCE.md`, `docs/IMPLEMENTATION-TRACKING.md` (HEAD 98f6992),
livrables LOT 1 (`db3c25a`) et LOT 2 (`98f6992`).

---

## 1. Références et autorité

| Source | Nature | Ce qu'elle dit de C27 |
|---|---|---|
| R2.2 §C.4.3 (lignes 15/17), §C.4.5, §C.6 | proposition (audit) | « Le plan retient uniquement C comme comportement provisoire technique de L3, sans prétendre que c'est une politique produit approuvée » |
| Plan L3 3.2 §6.2.2 | proposition (plan) | C27 = arbitrage à rendre ; C retenu comme comportement provisoire |
| `TOOL-01-L3-IMPLEMENTATION-DECISIONS.md`, tableau des décisions | **demande de décision** | « retenir C27-C, conflit de qualité sans dominance » — formulé comme décision à soumettre, pas comme décision rendue |
| `docs/MASTER-REFERENCE.md` | référence canonique produit | **aucune occurrence de C27** (vérifié par grep) |
| `docs/IMPLEMENTATION-TRACKING.md` | référence canonique progression | **aucune occurrence de C27** (vérifié) ; « décisions R2.2/C26-C28 à trancher » |
| Brief de mission convergence (2026-12-03, communication propriétaire) | instruction de mission, non enregistrée canoniquement | « C27 : choix C retenu » — au titre des arbitrages à préserver |

---

## 2. La contradiction documentaire

Deux lectures coexistent :

1. **Lecture « C27 tranché »** : le brief de convergence du 2026-12-03 énonce « C27 : choix C
   retenu » ; R2.2 et le plan 3.2 implémentent déjà C comme comportement technique.
2. **Lecture « C27 non tranché »** : ni `MASTER-REFERENCE` ni `IMPLEMENTATION-TRACKING`
   (les seules références canoniques) n'enregistrent C27 ; le document de décisions le porte
   comme demande ; R2.2 lui-même dénie à C le statut de politique produit.

**Constat.** Le « choix C retenu » du 2026-12-03 n'a jamais été **enregistré dans une
référence canonique**. Selon la hiérarchie d'autorité du projet, une communication de
mission n'est pas une décision enregistrée : elle n'est ni datée dans `MASTER-REFERENCE`
§5, ni visible pour un agent froid. Le propre périmètre approuvé pour le LOT 3 cite
« C27 doit être clarifié avant de figer le contrat » : le propriétaire lui-même traite
C27 comme ouvert.

**Conclusion factuelle.** C27-C est **retenu comme comportement technique provisoire de
L3** (proposition cohérente de R2.2, non contestée), mais **aucune décision produit C27
n'est enregistrée**. Il faut soit la formuler et l'approuver, soit l'expliciter comme
provisoire à perpétuité — ce qui serait une fausse garantie.

---

## 3. Analyse C27

### 3.1 Le problème

Un run nmap peut être **globalement incomplet** (terminaison non prouvée : hôte manquant,
comptabilité en échec, timeout partiel) tout en ayant produit un élément `<port>`
**individuellement valide** pour le port qui nous intéresse. Inversement, un run complet
porte une preuve de terminaison mais son état local pour ce port peut être moins frais.
Que faire quand les deux états locaux sont explicites et divergent, et que la complétude
globale diffère entre les deux côtés ?

### 3.2 Les deux notions en jeu

- **Preuve locale explicite** (par port) : l'observation porte
  `attribution = ATTRIBUTED`, `state_origin = EXPLICIT_PORT_ELEMENT`,
  `state ∈ {OPEN, CLOSED, FILTERED, OPEN_OR_FILTERED}`. Le port est nommé par un
  élément `<port>` valide, cohérent avec le scope et le protocole. Livré conceptuellement
  au LOT 2 (la certification ne l'attribue jamais depuis un agrégat).
- **Couverture globale incomplète** (par run) : `producer_context.completeness ≠ COMPLETE`
  (`INCOMPLETE`, `FAILED`, `TIMEOUT`, `CANCELLED`) — la terminaison et la comptabilité
  du run entier ne sont pas prouvées, pour cause globale ou propre à une cible.

Ces deux axes sont **indépendants** : un port peut être localement prouvé dans un run
incomplet ; un run complet peut ne pas lister le port (`NOT_LISTED`).

### 3.3 Les trois options

| Option | Comportement | Conséquences |
|---|---|---|
| **A — conserver l'observation établie** | tant que la fiabilité relative n'est pas décidée, le précédent n'est jamais remplacé par l'observation d'un run incomplet | référence stable ; l'état le plus récent ne devient jamais consolidé ; un OPEN périmètre peut masquer un CLOSED réel |
| **B — adopter la mesure courante si preuve locale valide** | l'état consolidé suit l'élément `<port>` explicite même si le run global est incomplet | consolidation réactive ; un élément correct dans un run autrement dégradé devient la vérité ; la complétude globale n'a plus de rôle de garde |
| **C — ne pas fusionner automatiquement** | quand un côté a une preuve locale explicite et l'autre un run complet avec état localement explicite : `R_COMPLETENESS_CONFLICT`, dominance `UNKNOWN`, `enrich` conserve, `observed_disagreement` exposé ; VERIFY examine `current.state` selon ses propres contrôles | aucune perte silencieuse ; aucun faux « plus fiable » ; la consolidation reste non résolue jusqu'à arbitrage ; VERIFY reste seul juge, sous ses conditions cumulatives |

### 3.4 Ce que propose R2.2

Option **C**, comme comportement provisoire technique : lignes 15/17 de la table de
comparaison (`R_COMPLETENESS_CONFLICT`, dominance `UNKNOWN`, compatibilité
`INSUFFICIENT`) ; `enrich` → `QUALITY_CONFLICT` (conserver) ; blockers VERIFY
`QUALITY_C27` + `REL:R_COMPLETENESS_CONFLICT` ; **« C27 qualifie la consolidation
seulement »** — C27 ne rend jamais un downgrade éligible et n'autorise jamais une
transition. Les lignes 14/16 (côté incomplet **sans** preuve locale) restent régies par
la complétude : le côté complet domine (`CURRENT_INCOMPLETE`/`PREVIOUS_INCOMPLETE`).

### 3.5 Conséquences sur les trois fonctions du LOT 3

- **`compare`** : cas 15 (précédent complet attribué OPEN → courant incomplet attribué
  CLOSED) et 17 (symétrique) produisent `R_COMPLETENESS_CONFLICT`, dominance `UNKNOWN`,
  compatibilité `INSUFFICIENT` ; cas 14/16/18 inchangés.
- **`enrich`** : `QUALITY_CONFLICT` → conserver la valeur du reçu (ou du précédent
  adoptable), `observed_disagreement = True`, `source = PREVIOUS` ;
  `projection_changed` calculé contre le reçu entrant, jamais contre l'état brut.
- **`assess_verify_closure`** : `previous=None` prioritaire ; sinon blockers
  `QUALITY_C27` + `REL:R_COMPLETENESS_CONFLICT` ; vérdict `NOT_ELIGIBLE` (V05, V06) ;
  le contrôle intrinsèque 12 exige par ailleurs le run courant `COMPLETE`, donc un
  CLOSED courant issu d'un run incomplet ne clôt jamais un Finding, quelle que soit
  l'option C27. `status_effect = NONE` sur tous les retours.

### 3.6 Tests et cas limites garantissant le comportement

| Oracle | Exigence |
|---|---|
| CASE_ROWS 15 et 17 | relation exacte, dominance UNKNOWN, raison `R_COMPLETENESS_CONFLICT` |
| CASE_ROWS 14, 16, 18 | la complétude domine quand le côté incomplet est sans preuve locale — C27 ne s'applique **pas** à ces lignes |
| E05, E15 | `enrich` conserve, `QUALITY_CONFLICT`, désaccord exposé (vrai en E05, faux en E15) |
| V05, V06 | blockers `QUALITY_C27` + `REL:R_COMPLETENESS_CONFLICT`, `NOT_ELIGIBLE`, `status_effect=NONE` |
| V04 | un downgrade reste `NOT_ELIGIBLE` même avec conflit de complétude — C27 ne sauve jamais un downgrade |
| Mutation : le côté incomplet perd sa preuve locale | la relation quitte `R_COMPLETENESS_CONFLICT` pour la dominance de complétude (14/16) |
| Invariance : `state` remplacé par une sentinelle dans les entrées | aucune dimension de `compare` ne change (pureté) |
| Espion | `enrich` n'appelle jamais `compare` |

---

## 4. Formulation proposée pour C27 (à soumettre au propriétaire)

> **C27 — Conflit entre complétude globale et preuve locale.**
> Lorsque, pour un même sujet port, une observation porte une preuve locale explicite
> (port individuellement attribué, origine explicite, état concluant) et que la complétude
> globale des deux côtés diffère, SentinelX ne choisit automatiquement aucune des deux
> mesures. La relation est `COMPLETENESS_CONFLICT`, sans dominance ; la consolidation
> conserve la valeur établie et expose séparément le désaccord observé ; aucune fermeture
> de Finding ne peut résulter de ce conflit seul. La décision de fermeture demeure
> réservée au VERIFY, sous ses conditions cumulatives (dont un run courant complet) ;
> tant que ces conditions ne sont pas réunies, le résultat est non concluant.
> Ce choix n'accorde aucune préférence implicite à la complétude globale ni à la preuve
> locale : il interdit uniquement la fusion silencieuse.

**Exemple concret.** Un scan SYN est interrompu par le host-timeout de nmap après avoir
explicitement enregistré `443/closed` pour la cible A (preuve locale valide, run
incomplet). Un contrôle CONNECT ultérieur, complet, enregistre `443/closed`. Les deux
s'états locaux sont explicites et concordants : consolidation possible sans conflit
(conflit = divergence). Si au contraire le run complet avait montré `443/open` : pas de
fusion — la valeur consolidée reste celle du reçu précédent, le désaccord est exposé,
et aucune fermeture (ni aucune réouverture automatique) n'est déduite de l'un ou l'autre
côté. Le juge de la fermeture reste VERIFY, qui exigera un run complet pour l'état
qu'il retient.

**Situations où SentinelX refuse de conclure** :
1. les deux états locaux explicites divergent avec complétudes globales différentes
   (le cas C27 lui-même) ;
2. un côté sans preuve locale (état déduit, absent ou agrégé) — la complétude du côté
   opposé domine, mais l'état consolidé ne change pas sans preuve locale ;
3. tout run non complet pour l'état que VERIFY voudrait retenir (contrôle 12) ;
4. technique effective inconnue, protocoles ou cibles différents, scopes disjoints —
   hors du champ C27 mais même verdict : non concluant.

---

## 5. Contrat consolidé du LOT 3

Base : décisions déjà approuvées (périmètre du 2026-12-05) + lots 1 et 2 acceptés.

### 5.1 Périmètre

- **Créer** `core/scan_comparability.py` : `compare`, `enrich`, `assess_verify_closure`,
  types de transport (`ObservationHandle`, `PortHandle`, `ChainToken`, `ObservationPair`,
  `BoundRelation`, `ChainView`, `PreviousConsolidatedState`, `EnrichedState`,
  `ControlRequest`, `CurrentControlEntry`, `HistoryEntry`, `ProducerSnapshot`,
  `CurrentReceipt`, `HistoryReceipt`, `ControlKey`, `VerifyAssessment`).
- **Créer** `tests/test_scan_comparability.py` : CASE_ROWS 1–23, ENRICH_CASES E01–E26,
  VERIFY_CASES V01–V27, avec inventaire des IDs (aucune ligne oubliée ni dupliquée).
- **Aucune** modification de `detect/*`, `recon/*`, `cli.py`, `tests/test_verify.py`,
  `core/scan_context.py` (stable, accepté).

### 5.2 Règles du contrat

1. Pureté totale : aucun I/O, aucun état global, aucune écriture de statut ; espions en
   test (zéro appel `compare` depuis `enrich`).
2. Identité stricte : handles, jetons, reçus, requêtes et paires à égalité d'objet
   (`eq=False`, liaison par `is`) ; `CUR:entry`/`HIST:entry` pour un clone à champs
   identiques ; `CUR:issuer`/`HIST:issuer` pour un émetteur inconnu.
3. Douze contrôles ternaires `MatchValue` (TRUE/FALSE/UNKNOWN), collecte sans
   court-circuit, `first_failure` = premier rang ≠ TRUE, motifs `CHECK_UNKNOWN:<rang>`.
4. `compare` ne lit jamais `state` (invariance testée) ; `enrich` ne recalcule pas la
   relation ; `assess_verify_closure` reçoit `trusted` choisi par la frontière de
   confiance, jamais par le demandeur.
5. D-07 : CONNECT→SYN attesté → `PROVEN / OWNER_DECISION_REQUIRED`, blockers
   `{D07, C28}` ; tout retour `status_effect = NONE`.
6. C26 (cycle de vie sans historique) et C28 (verdict ciblé CONNECT→SYN) :
   **explicitement reportés** à l'intégration VERIFY réelle ; représentés dans le code
   par `OWNER_DECISION_REQUIRED + C26` (V09) et `+ C28` (V01) ; aucune préférence tranchée.
7. C27 : selon la formulation du §4 — comportement C, conflit sans dominance, consolidation
   conservatrice, jamais d'effet de statut. En LOT 3, C27 est purement représentationnel
   (`status_effect=NONE`).
8. Transport : une seule émission de handle par invocation ; `verify_pair` gelé dans le
   snapshot ; une seule ligne `current` par requête active ; historique réservé avant contrôle.
9. Oracles fermés : aucune ligne ne peut être omise ; les oracles sont recopiés depuis
   R2.2 §C.4.4, §C.4.6 et §C.6 sans réinterprétation.

### 5.3 Critères d'acceptation du LOT 3

| # | Critère | Preuve |
|---|---|---|
| A1 | Oracles CASE_ROWS/E01–E26/V01–V27 complets, IDs inventoriés | test paramétré + inventaire |
| A2 | Pureté (espions : zéro I/O, zéro `compare` dans `enrich`) | tests espions |
| A3 | `status_effect=NONE` sur tout retour, aucune écriture | inspection + test |
| A4 | D-07 par injection (V01) : jamais de `VERIFIED` automatique | V01 vert |
| A5 | C27 : cas 15/17, E05/E15, V05/V06 exactement conformes | oracles verts |
| A6 | Identité stricte : E25/E26, V11–V17, V22 | oracles verts |
| A7 | Invariance d'état et de version d'outil dans `compare` | mutation de champ |
| A8 | Régressions : `tests/test_verify.py` inchangé et vert ; suites LOT 1/2 toujours vertes | commandes ciblées |
| A9 | Aucun fichier hors `scan_comparability.py` + son test modifié | diff/whitelist |

Commande ciblée prévue : `venv/bin/python -m pytest tests/test_scan_comparability.py
tests/test_scan_context.py tests/test_verify.py --tb=short -q` (aucune suite générale).

### 5.4 Explicitement reportés (hors LOT 3)

- Intégration VERIFY réelle dans `cli.py` (après C26, C28, et idéalement L4).
- Adaptateurs scanners (LOT 4) et preuve DTD (à exiger ou déroger à la réception du LOT 4).
- L4 (persistance des observations), L5–L7.
- Toute décision produit sur C26/C28.

---

## 6. Décisions demandées au propriétaire (un seul examen)

| # | Objet | Décision demandée |
|---|---|---|
| D-C27 | Politique C27 | Approuver la formulation du §4 (choix C définitif : conflit sans dominance, consolidation conservatrice, fermeture réservée au VERIFY complet) — **ou** la maintenir provisoire et le dire explicitement dans `MASTER-REFERENCE` §5 |
| D-mandat | Contrat LOT 3 | Approuver le contrat du §5 (périmètre deux fichiers, oracles fermés, fakes only, `status_effect=NONE`) et autoriser le démarrage |
| D-impl | Désignation | Confirmer l'implémenteur (précédent : GPT-6.2 Sol) et le contre-reviseur (précédent : Antigravity) |

*Tant que D-C27 et D-mandat ne sont pas rendues, le LOT 3 ne démarre pas. Aucune de ces
décisions n'est présumée par le présent document.*
