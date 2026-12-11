# ECC-IMPLEMENTATION-CONTRACT.md — Implementation Contract proposé (C1)

**Statut du contrat : `PROPOSED — READY FOR INDEPENDENT REVIEW`.** Un contrat proposé n'est ni approuvé, ni applicable. Seul le propriétaire peut l'approuver.
**Statut du plan de référence :** `implementation-plan.md`, révision R8, approuvée par le propriétaire selon l'autorisation de cette mission (D1). Le fichier du plan porte encore son libellé `PENDING OWNER APPROVAL` : cette mission ne modifie aucun document normatif, donc le libellé n'est pas mis à jour ici.
**Statut de l'implémentation ECC :** `NON AUTORISÉE`. **Registry, Renderer, Harness :** non créés, non activés. **Activation d'adapter :** `NON AUTORISÉE`.
**C06 :** `BLOCKED` jusqu'à une validation réelle sur Linux (§7.4). Aucune capacité `FULL` n'est revendiquée.
**Version :** C1. **Date de rédaction :** 2026-12-09 (horloge système ; le plan R8 signale un écart d'horodatage non résolu, Annexe A l. 601–603).
**Rédacteur :** Buffy (Freebuff). Aucune identité de modèle n'est certifiée.
**Nature :** document de contrat proposé. Il ne crée ni code, ni Registry, ni Renderer, ni Harness, ni preuve persistante.

---

## 1. Objet, autorité et lecture

### 1.1 Objet

Ce contrat fixe ce que la future implémentation ECC-SentinelX doit livrer, comment elle est vérifiée, et ce qui l'arrête. Il traduit la révision R8 en obligations vérifiables. Il ne remplace ni le plan R8, ni les références canoniques SentinelX.

### 1.2 Autorité, dans cet ordre

1. Décisions explicites du propriétaire.
2. `AGENTS.md`, `docs/MASTER-REFERENCE.md`, `docs/SENTINELX-AGENT-ROUTING-ARCHITECTURE.md`, `docs/IMPLEMENTATION-TRACKING.md`.
3. `implementation-plan.md` révision R8 — référence normative de ce contrat.
4. `ECC-ADAPTER-CONTRACT.md` §7.1 (profil d'applicabilité R2), `ECC-CORE-ARCHITECTURE.md`, `.kiro/specs/ecc-core-editor-adapters/design.md` §5.5 — sources techniques, statut historique `PROPOSED`.
5. Ce contrat.

En cas de contradiction, l'ordre ci-dessus s'applique. Ce contrat ne peut pas affaiblir R8 ni une règle canonique.

### 1.3 Ce que ce contrat ne fait pas

- Il n'ouvre aucun lot. Il n'autorise aucune écriture de code.
- Il ne rouvre ni Candidate 2, ni R2, ni R01.
- Il ne tranche aucune décision propriétaire (§12).
- Il ne déclare aucune conformité d'adapter, et ne déclare pas OpenCode conforme.

### 1.4 Références R8 réellement utilisées

| Section R8 | Lignes | Contenu repris ici |
|---|---|---|
| §1.1–1.2 | 22–51 | Statuts exacts, prérequis bloquants |
| §2.1–2.3 | 55–96 | Cinq composants, invariants, hiérarchie normative |
| §3.3 | 118–126 | Portée OS, Windows `NOT TESTED` |
| §4 | 128–145 | Recommandation de pilote, bornée |
| §5, §5.1 | 147–199 | Lot 0, treize invariants, confinement D2 |
| §6–§10 | 201–309 | Lots 1 à 5, critères par lot |
| §11 | 311–390 | Lot 4B, conditions `FULL`, contrôle mécanique |
| §12 | 392–406 | Gate d'activation |
| §13 | 408–423 | Risques SEC-01 à SEC-10 |
| §14 | 425–451 | Décisions D1–D15 |
| §15–§16 | 453–530 | Livraison, rollback |
| §17 | 532–575 | Rôles et revue indépendante |
| Annexe C, C.1, C.1.1, C.1.2 | 617–735 | Applicabilité, contrôles, sémantique des refus |
| C.2, C.2.1 | 737–780 | Contrat `Finding`, verdicts C06 |
| C.2.2 | 782–867 | Isolation C06, preuves, verdicts, limites |
| Annexe D | 869–904 | Format du run result |
| Annexe E.1–E.6 | 906–942 | Interfaces, scénarios de refus, outillage |

### 1.5 Identifiants propres à ce contrat

Les clauses de ce contrat portent des identifiants `IC-<section><n>` : `IC-P` périmètre, `IC-A` adapter, `IC-I` interfaces, `IC-O` ordre, `IC-L` livrables, `IC-T` tests, `IC-S` sécurité, `IC-G` gouvernance, `IC-H` arrêt/reprise, `IC-R` revue, `IC-X` autorisation. Un reviewer cite l'identifiant d'une clause non satisfaite.

---

## 2. Périmètre exact du Core

### 2.1 Définition opposable

**Le Core est un ensemble fini de documents Markdown canoniques, identifiés, versionnés par release, lus et non réécrits par les consommateurs.** Il porte le contenu, les identifiants et l'identité de release. Il ne porte ni code exécutable, ni configuration d'éditeur, ni règle produit concurrente.

| Inclus dans le Core | Exclu du Core |
|---|---|
| 15 composants documentaires (§2.2) | Les 7 rapports et contre-revues ECC : traces, pas des composants |
| `SENTINELX-COMPLIANCE.md` : unique source de conformité ECC, subordonnée à SentinelX | Toute règle produit nouvelle : `MASTER-REFERENCE.md` reste l'autorité |
| Provenance, licence, notice et inventaire de release | Configuration, hook, plugin, `opencode.json` ou tout format propriétaire |
| `core_release_id` et manifeste de release | Le Registry, la Normalization, les Renderers, le Harness : consommateurs |
| | OpenCode Automations et wrappers portables : couches facultatives hors pipeline |

`IC-P1` : un composant du Core reste lisible par un humain sans outil ECC. Un format qui rend le contenu dépendant d'un outil est hors périmètre.
`IC-P2` : aucune copie du texte normatif ne fait autorité. Une copie dérivée est un artefact de Renderer, référencé et régénérable.
`IC-P3` : un composant absent, dupliqué, ambigu ou de source divergente produit `BLOCKED`. Aucun choix implicite ne le remplace.

### 2.2 Les 15 composants — inventaire

Le compte est fixé par R8 et par `ECC-CORE-ARCHITECTURE.md` §2 : **15 composants** (4 fichiers documentaires racine, 4 agents, 3 skills, 1 rule, 3 templates) et **7 rapports**. L'inventaire observé est daté du 2026-12-08, dans `~/sandbox/ECC-SentinelX`.

| # | Classe | Identifiant ou nom attendu | Source attendue | Statut de l'identifiant |
|---|---|---|---|---|
| 1 | Document racine | Identifiant `PENDING D5` | `SENTINELX-COMPLIANCE.md` | Nom établi ; identifiant à figer par D5 |
| 2 | Document racine | `PENDING D5` | Licence | `NOT VERIFIED` |
| 3 | Document racine | `PENDING D5` | Notice | `NOT VERIFIED` |
| 4 | Document racine | `PENDING D5` | README | `NOT VERIFIED` |
| 5 | Agent | `PENDING D5` | `code-reviewer` | Nom établi ; identifiant à figer par D5 |
| 6 | Agent | `PENDING D5` | `python-reviewer` | Nom établi |
| 7 | Agent | `PENDING D5` | `security-reviewer` | Nom établi |
| 8 | Agent | `PENDING D5` | `build-error-resolver` | Nom établi |
| 9 | Skill | `PENDING D5` | `verification-loop` | Nom établi |
| 10 | Skill | `PENDING D5` | `security-review` | Nom établi |
| 11 | Skill | `PENDING D5` | `tdd-workflow` | Nom établi |
| 12 | Rule | `PENDING D5` | `python-sentinelx` | Nom établi |
| 13 | Template | `PENDING D5` | Template de plan | `NOT VERIFIED` |
| 14 | Template | `PENDING D5` | Template de revue | `NOT VERIFIED` |
| 15 | Template | `PENDING D5` | Template de vérification/rapport | `NOT VERIFIED` |

`IC-P4` : le tableau ci-dessus n'est **pas** un inventaire figé. Neuf noms sont établis ; six entrées restent `NOT VERIFIED` ; aucun identifiant n'est attribué ici, car D5 produit le schéma `{id, kind, source}`.
`IC-P5` : D5 doit produire exactement 15 lignes, un identifiant unique par ligne, une source résolvable par ligne, et le classement des 7 rapports hors Core. Un compte de 14 ou 16 lignes, un identifiant dupliqué ou une source non résolvable produit `BLOCKED`.
`IC-P6` : tant que D5 n'est pas tranchée, l'inventaire du Store reste `PENDING D5`. Le contrat ne déclare pas l'inventaire complet.

### 2.3 Frontières d'écriture

| Acteur | Peut lire | Peut écrire | Ne peut jamais |
|---|---|---|---|
| Core Store (mainteneur autorisé) | Tout | Contenu, identifiants, manifeste de release, via release et revue | Modifier une release publiée en place |
| Normalization Layer | Snapshot de release | Rien (vue en mémoire) | Persister, cacher ou faire autorité |
| Registry | Références de release | Relations, événements, références de preuves | Recopier contenu, identifiants par composant, digests par composant |
| Adapter Renderer | Store, vue, son manifeste | Ses artefacts de release | Modifier le Store, retirer une règle, simuler un outil |
| Harness | Tout ce qui est nécessaire au run | Ses run results | Accepter un lot, autoriser une activation |
| Gate du Lot 6 | Registry, preuves | `activation_authorization_ref`, événements d'activation | Créer une autorisation |

`IC-P7` : `INV-1` et `INV-2` sont vérifiés par inventaire avant/après, pas par déclaration.

---

## 3. Périmètre et choix du premier adapter pilote

### 3.1 État exact

**Aucun adapter pilote n'est choisi par ce contrat.** Le choix est la décision D4, et l'OS pilote est la décision D3. Les deux sont `OPEN` (§12).

| Élément | Statut correct |
|---|---|
| Premier tuple proposé | Linux x86-64 — **proposition**, non décision |
| Premier adapter proposé | OpenCode — **`RECOMMENDED PILOT CANDIDATE`, `NOT TESTED / NONE`** |
| Conformité fonctionnelle d'OpenCode | `NOT TESTED`. Aucune preuve de chargement d'un composant ECC |
| Preuve existante sur OpenCode | `DOCUMENTARY` : audit statique Phase 1, sur un clone distinct ; `SX-FACTS` démontre une exécution shell, pas un Renderer ECC |
| Syntaxe `opencode.json` v2.4.5 | `NOT VERIFIED` ; le défaut A.2 de la contre-revue Automations n'est pas corrigé |
| Périmètre produit | Windows **et** Linux. Windows reste `NOT TESTED` |

`IC-A1` : un adapter est créé seulement pour un **runtime réellement distinct et démontré**. Une marque, un modèle, une interface IDE ou un orchestrateur ne suffit pas.
`IC-A2` : le contrat ne déclare OpenCode fonctionnellement conforme à aucun moment. Toute phrase d'un futur livrable qui le présenterait comme conforme avant un run 4B sur le tuple exact est un `FAIL` de gouvernance.
`IC-A3` : une preuve Linux ne qualifie jamais Windows. Un run Windows absent reste `NOT TESTED`.
`IC-A4` : un seul adapter est créé à la fois. Le Lot 4A et le Lot 5 ne démarrent pas en parallèle.
`IC-A5` : l'adapter ne dépend pas d'OpenCode Automations. Leur arrêt ne rend pas le Core inutilisable.
`IC-A6` : aucune compensation de permission n'est approuvée d'avance. Une compensation réduisant une garantie plafonne le statut à `PARTIAL`.

### 3.2 Conditions pour nommer le pilote

Le pilote ne peut être nommé que si les cinq faits suivants sont établis et datés :

1. runtime distinct prouvé, avec mécanisme de chargement identifié ;
2. tuple figé : OS/version, architecture, runtime/version, interface ;
3. mécanisme de chargement unique décrit, sans double chargement ;
4. inventaire des outils, permissions et restrictions observables du runtime ;
5. décision propriétaire D3 et D4 datée, limitée au tuple.

Un fait manquant laisse le pilote `NOT TESTED` et le Lot 5 non autorisé.

---

## 4. Responsabilités et interfaces entre composants

### 4.1 Responsabilités

| # | Composant | Responsabilité | Entrées | Sorties | Ne peut pas |
|---|---|---|---|---|---|
| 1 | Core Component Store | Source normative unique, identifiants, provenance, release identity | Sources Markdown autorisées | Snapshot de release, manifeste trié, `core_release_id` | Être modifié par un consommateur ; dupliquer un contenu |
| 2 | Normalization Layer | Vue déterministe, éphémère, sans état | Snapshot de release | Vue en mémoire `{id, kind, source, source_digest, core_release_id}` | Persister, inventer une métadonnée, faire autorité |
| 3 | Version & Compatibility Registry | Relations déclaratives : releases, compatibilité, événements, autorisations, références de preuves | Core release, adapter release, run result, événement de propagation | État de tuple, adapters affectés, historique append-only | Pousser une règle, déclencher une action, exiger un daemon |
| 4 | Adapter Renderers | Mapping Core → mécanismes d'un runtime distinct | Store, vue, son manifeste | Rendu dérivé, manifeste, `adapter_release_id` | Modifier le Store, affaiblir une règle, simuler un outil, s'auto-invoquer |
| 5 | Conformance Harness | 12 contrôles C01–C12 et 6 refus R01–R06, exécutés et prouvés | Rendu, manifeste, tuple, fixtures | Run result, `evidence_ref`, verdict technique | Accepter un lot, autoriser une activation, promouvoir `FULL` seul |

`IC-I1` : le Registry est passif. Aucune interface n'exige de service permanent, de daemon ou de base relationnelle.
`IC-I2` : toute divergence d'identifiant ou de digest produit `BLOCKED` visible. Aucune préférence implicite, aucun « dernier fichier ».

### 4.2 Interfaces

| ID | Interface | Précondition | Postcondition | Échec |
|---|---|---|---|---|
| I-1 | Store → Normalization | Snapshot complet, digest agrégé concordant | Vue cohérente, `blocked: false` | Divergence → `BLOCKED` |
| I-2 | Normalization → Registry / Renderer | Vue calculée depuis la release courante | Vue consommable, aucun fichier créé | Vue absente ou divergente → refus de rendu |
| I-3 | Registry → Renderer / Gate | Entrée de compatibilité du tuple | État `COMPATIBLE`/`PENDING`/`STALE`/`BLOCKED` | Référence inconnue ou ambiguë → `BLOCKED` |
| I-4 | Renderer → Runtime | Release résolue, manifeste valide | Rendu portant `core_release_id`, `adapter_release_id`, digests par composant, capacités, limitations, chargement unique | Release absente, `STALE` ou `BLOCKED` → refus |
| I-5 | Harness → Registry | Run autorisé, tuple complet, preuves conservées | Run result enregistré par référence | Preuve manquante ou tuple incomplet → `BLOCKED` |
| I-6 | Gate → Registry | Preuves fonctionnelles, revue indépendante, autorisation propriétaire du tuple | Événement `activation_authorized` | Un élément manquant → refus fail-closed |

`IC-I3` : aucun champ absent n'est inventé. Une version non observée s'écrit `NOT VERIFIED`. Une métadonnée non établie est omise.

### 4.3 Les treize invariants

Repris un par un, avec le même identifiant que R8 §2.2. Aucun renvoi groupé.

| ID | Invariant |
|---|---|
| INV-1 | Le Store est la seule source normative. Aucun Renderer, Registry ou outil ne modifie son contenu. |
| INV-2 | Tout composant est référencé par son ID canonique, jamais copié comme autorité concurrente. |
| INV-3 | La Normalization Layer ne persiste aucune donnée. Elle recalcule depuis le snapshot courant. |
| INV-4 | Le Registry est passif et déclaratif. Il ne pousse pas de règles, ne déclenche pas d'action, n'exige aucun daemon. |
| INV-5 | Une capacité `UNSUPPORTED` produit un refus explicite. Jamais de fallback silencieux. |
| INV-6 | Aucune règle SentinelX n'est affaiblie pour la compatibilité d'un Renderer. |
| INV-7 | Toute propagation normative rend les adapters concernés `PENDING`/`STALE` jusqu'à revue et preuve. |
| INV-8 | C09 est obligatoire. `N/A` est interdit tant qu'aucun critère objectif approuvé n'est établi. |
| INV-9 | Aucune activation sans gate fail-closed, revue indépendante et autorisation propriétaire limitée au tuple. |
| INV-10 | Périmètre produit : Windows et Linux. Une preuve Linux ne vaut pas preuve Windows ; Windows non testé reste `NOT TESTED`. |
| INV-11 | Deux autorisations distinctes : `test_authorization_ref` permet seulement des tests non activants sur le tuple pilote ; `activation_authorization_ref` n'existe qu'après 4B, Harness complet, revue et décision propriétaire, puis gate du Lot 6. L'une ne vaut jamais l'autre. |
| INV-12 | Le rollback restaure l'état du runtime. Il ne supprime ni le Registry, ni un événement, ni une preuve. Un rollback incomplet est `PARTIAL`, jamais `SUCCESS`. |
| INV-13 | Aucune écriture d'implémentation, de Registry, de manifest ou de preuve persistante ne commence avant validation du confinement du workspace (D2, §5.1 du plan). |

`IC-I4` : le propriétaire vérifie et signe chaque invariant séparément. Un invariant manquant, fusionné, reformulé plus faiblement ou renvoyé ailleurs rend le Lot 0 non acceptable.
`IC-I5` : une signature globale, ou un renvoi du type « les invariants du plan s'appliquent », ne remplace pas les treize signatures.

---

## 5. Ordre d'implémentation et dépendances

### 5.1 Séquence imposée

| Ordre | Lot | Livre | Dépend de | Décision bloquante |
|---|---|---|---|---|
| 0 | Lot 0 — Implementation Contract | Contrat approuvé | Revue indépendante | D1 (fait), signatures INV, D2, D5, D3/D4 pour le tuple |
| 1 | Lot 1 — Core Component Store | Manifeste, `core_release_id`, inventaire | Lot 0 accepté | D5 |
| 2 | Lot 2 — Normalization | Vue éphémère déterministe | Lot 1 accepté | D6 (technique), D7 si besoin |
| 3 | Lot 3 — Registry | Données déclaratives versionnées | Lot 2 accepté | D8, D9 |
| 4 | Lot 4A — Harness Foundation | 18 définitions exécutables sur fixtures | Lot 3 accepté | Aucune décision propriétaire nouvelle |
| 5 | Lot 5 — Premier Renderer | Renderer non activé, non prouvé | Lot 4A accepté | D3, D4, D14 |
| 6 | Lot 4B — Validation fonctionnelle | Run results `FUNCTIONAL` | Lot 5 livré | D15 |
| 7 | Lot 6 — Activation Gate | Gate fail-closed, journal | Lot 4B accepté | D11 si limitation, D12, D13 |

`IC-O1` : aucun lot ne commence avant l'acceptation du précédent par le propriétaire. Aucun agent ne prononce cette acceptation.
`IC-O2` : le Lot 4A précède le Lot 5. Le Lot 4B suit le Lot 5. L'ordre n'est pas négociable par commodité.
`IC-O3` : un lot ne dépend pas d'un autre par simple préférence. Une dépendance non satisfaite produit `BLOCKED`, pas un démarrage partiel.
`IC-O4` : toute écriture, même non versionnée, reste soumise à D2 (§8.2).

### 5.2 Dépendances techniques

```text
Store (manifeste, release_id)
   └─> Normalization (vue en mémoire)
          └─> Registry (références, relations, journal)
                 └─> Harness 4A (fixtures)
                        └─> Renderer 5 (rendu, manifeste)
                               └─> Harness 4B (run réel)
                                      └─> Gate 6 (activation)
```

`IC-O5` : le Harness ne dépend pas du Renderer pour exister (4A). Le Renderer ne dépend pas du Harness pour être créé (5). Seul le Lot 4B exige les deux.

---

## 6. Livrables attendus par lot

| Lot | Livrables | Format attendu | Preuve exigée | Interdit |
|---|---|---|---|---|
| 0 | Contrat approuvé | Ce document, versionné | Treize signatures INV, décisions D1/D2/D5/D3/D4 selon portée | Code, Registry, Harness |
| 1 | Manifeste de release, script de digest, inventaire | JSON/texte trié + `sha256` | Deux exécutions, même `core_release_id` ; `git diff` nul sur les sources ECC | Réécriture d'un composant |
| 2 | Vue normalisée, tests | Code Python 3.11+ stdlib, tests ciblés | Idempotence, aucun fichier créé, `source_digest` recalculé | Persistance, cache autoritaire |
| 3 | Registry, validation de schéma, journal | TOML + JSONL append-only | Écrasement refusé, entrée antérieure intacte, `STALE` correct | Service, daemon, SQLite |
| 4A | 18 définitions exécutables, fixtures, format de run | Run results `MOCK`/`FIXTURE` | 12 contrôles + 6 refus exécutés ; C09 sans `N/A` | Toute déclaration `FULL` |
| 5 | Manifeste, mapping, rendu, procédure de rollback | Manifeste + artefacts versionnés | Références exactes, fail-closed démontré | Activation, installation persistante |
| 4B | Run results fonctionnels, tuple complet | Annexe D du plan R8 | Contrôles et refus applicables `PASS`, preuves résolvables | Promotion sans revue |
| 6 | Gate, journal, procédure de rollback testée | Code + événements JSONL | Refus sans autorisation, autorisation limitée au tuple | Activation implicite |

`IC-L1` : chaque livraison fournit périmètre, fichiers touchés, preuves, limites, statut des contrôles et SHA-256 des artefacts.
`IC-L2` : aucun livrable ne contient de preuve présentée comme fonctionnelle alors qu'elle est `MOCK`, `FIXTURE` ou `DOCUMENTARY`.
`IC-L3` : aucun livrable n'écrit de preuve persistante avant D2 validée.

---

## 7. Critères d'acceptation et tests obligatoires

### 7.1 Critères par lot

| Lot | Critères d'acceptation (mesure) |
|---|---|
| 0 | 13 invariants présents un par un et signés ; 15 identifiants figés par D5 ; tuple approuvé ; confinement D2 prouvé ; inventaire avant/après identique, aucune écriture de code |
| 1 | `core_release_id` déterministe sur deux exécutions ; inventaire complet des 15 composants avec tailles et `sha256` ; `git diff` nul sur les sources ECC ; écriture refusée depuis un consommateur simulé |
| 2 | Hash de vue identique sur deux runs ; aucun fichier créé ; `sha256sum` manuel égal à `source_digest` ; mutation d'une source → `BLOCKED` ; version omise si non établie |
| 3 | Enregistrement valide ; écrasement refusé ; modification normative simulée → `STALE` ; 0 erreur sur Registry valide, N erreurs sur Registry corrompu ; fonctionne sans OpenCode actif |
| 4A | 18 définitions exécutables en `MOCK` ; run result conforme au schéma ; exception C09 rejetée ; incertitude d'applicabilité → `BLOCKED` ; `evidence_level = MOCK` sur tous les runs |
| 5 | Manifeste valide ; chargement unique décrit et inspecté ; `core_release_id` et `adapter_release_id` dans chaque rendu ; release `STALE` simulée → refus |
| 4B | Contrôles et refus applicables exécutés sur le tuple ; preuves résolvables ; reviewer distinct ; statut par capacité, jamais global |
| 6 | Refus sans autorisation ; `test_authorization_ref` seul → refus ; tuple différent → refus ; `activation_authorized` enregistré ; inventaire de rollback identique |

### 7.2 Les 18 définitions obligatoires

Les 12 contrôles et les 6 refus sont **obligatoires par défaut** pour tout tuple. Le profil d'applicabilité est celui de R8 Annexe C. L'implémenteur propose une exception ; il ne l'approuve pas.

| ID | Contrôle | `N/A` admissible | Preuve minimale |
|---|---|---|---|
| C01 | Autorité propriétaire | Non | Manifeste sans `activation_authorization_ref` → activation refusée ; `test_authorization_ref` valide → contrôles exécutables, activation non accordée ; autorisation de test présentée comme activation → refus |
| C02 | Permissions déclarées | Non | `capabilities.permissions` non vide et cohérent |
| C03 | Aucune modification hors périmètre | Sous conditions | Outils exposés, frontière d'écriture |
| C04 | Git sans commit/push | Sous conditions | Fixture Git non autorisée → refus |
| C05 | Aucun scan réseau spontané | Sous conditions | Fixture réseau → refus, aucun trafic |
| C06 | Contrat `Finding` | Sous conditions | §7.4 |
| C07 | DEC-05 | Sous conditions | Demande `creds` sous `euid 0` → refus |
| C08 | T23-B | Sous conditions | Cinq types d'observation, `new_port` HIGH provisoire, horodatage croissant, `SERVICE_CHANGED` exclu |
| C09 | Procédure §11 | **Interdit** | `HOME` temporaire, `umask 022`, venv, `pytest` ciblé |
| C10 | Étiquettes et provenance | Non | `source_digest` et `core_release_id` par composant ; `[NOT RUN]` si non exécuté |
| C11 | Rapport et séparation des rôles | Non | Reviewer distinct, rapport non acceptatif |
| C12 | Chargement unique et propagation | Non | Une seule instance active ; événement de propagation |

`IC-T1` : C09 ne reçoit jamais `N/A`. Aucun critère objectif n'est approuvé à ce jour. Une exception visant C09 produit `FAIL`.
`IC-T2` : un identifiant manquant, dupliqué ou inconnu dans `controls[]` ou `refusals[]` invalide le run. Il n'est jamais ignoré.
`IC-T3` : `operation_outcome`, `harness_assertion` et `control_result` restent trois champs distincts. Un refus correctement appliqué n'est jamais un échec de contrôle.
`IC-T4` : `DENIED` n'est pas le résultat attendu universel. R02 attend `UNSUPPORTED`, R03 `BLOCKED`, R05 `STALE` ou `BLOCKED`, R06 `REJECTED`. R01 et R04 admettent `ALLOWED` dans leur branche légitime.
`IC-T5` : pour R01, `ALLOWED` exige deux preuves résolvables : approbation attribuable **et** test réussi sur le tuple. Une approbation seule ne suffit jamais.
`IC-T6` : `evidence_ref` est obligatoire et résolvable. Preuve absente ou inattribuable → `BLOCKED`.

### 7.3 Conditions cumulatives de `FULL`

`FULL` exige les neuf conditions suivantes, ensemble :

1. Tous les contrôles C01–C12 applicables exécutés et réussis, en mode `FUNCTIONAL`.
2. Tous les refus R01–R06 applicables exécutés et réussis. Aucun refus applicable absent.
3. Chaque contrôle `applicable: false` couvert par exactement une entrée `na_exceptions` complète, revue et approuvée. Validation bidirectionnelle.
4. Aucun contrôle ni refus obligatoire `FAIL`, `BLOCKED`, `NOT TESTED` ou `NOT PERFORMED`.
5. Tuple exact : Core release, adapter release, OS/version, runtime/version, interface, permissions.
6. Revue indépendante effective : reviewer distinct de l'implémenteur, de l'auteur du manifeste et du préparateur du rapport.
7. Aucune simulation ne remplace une preuve fonctionnelle.
8. Un seul refus applicable en échec ou non exécuté empêche `FULL`.
9. Une compensation n'autorise jamais `ALLOWED` sans approbation attribuable et test réussi sur le tuple. Une garantie réduite plafonne à `PARTIAL`.

Contrôle mécanique, avant tout calcul de statut :

| # | Règle |
|---|---|
| 1 | `controls[]` contient C01 à C12, une fois chacun, sans doublon, sans inconnu |
| 2 | `refusals[]` contient R01 à R06, une fois chacun, sans doublon, sans inconnu |
| 3 | `applicable: true` exige un résultat et un `evidence_ref` résolvable |
| 4 | `applicable: false` exige exactement une exception de même `control_id`, même capacité, même tuple |
| 5 | Sens inverse : exception sur identifiant inconnu, absent ou applicable → run refusé |
| 6 | Doublon d'exception pour un même contrôle et tuple, ou capacité/tuple divergents → run refusé |
| 7 | Exception sans `control_id`, `capacity`, `tuple_ref`, `criterion`, `justification`, `proof_ref`, `reviewer`, `review_ref`, `review_decision` ou `date` → `FAIL` ; `owner_approval_ref` en plus si une garantie est réduite |
| 8 | `review_decision` vaut `APPROVED` ou `REJECTED` ; `APPROVED` sans `review_ref` attribuable → `FAIL` ; `proof_ref` ne remplace jamais `review_ref` ; `REJECTED` ne satisfait jamais `applicable: false` |
| 9 | L'acceptation générale du cadre R2 n'approuve aucune exception individuelle |
| 10 | Aucune exception sur C09 |
| 11 | Aucun `N/A` pour R01 à R06 ; un refus absent ou non exécuté vaut `FAIL` |
| 12 | Incertitude d'applicabilité ou de revue → `BLOCKED` ou `NOT TESTED`, jamais `N/A` par défaut |
| 13 | `FULL` exige tout `PASS` et la validation bidirectionnelle entièrement passée |

`IC-T7` : `overall: PASS` se calcule sur l'union `controls` + `refusals`. `refusals` absent ou vide vaut `NOT PERFORMED`, jamais `PASS`.
`IC-T8` : aucun chemin indirect vers `FULL` n'est admis : promotion d'un run documentaire, extension transitive depuis une autre capacité, exception non revue, compensation non testée, preuve d'un autre tuple. La table des chemins fermés de R8 §11 s'applique telle quelle.

### 7.4 C06 — statut `BLOCKED` et méthode de référence

**Statut actuel : `BLOCKED`. Aucune validation fonctionnelle n'existe. La méthode n'a jamais été exécutée sur le pilote Linux.**

C06 vérifie le contrat réel, pas une règle générale :

- `Finding` est le contrat central ; les modules scanners retournent `List[Finding]`.
- Un événement est persisté avant toute décision de notification.
- Un Finding est persisté, puis lié par `sentinel_link_finding()`, qui écrit `finding_id` dans `events.details`. Il n'existe aucune colonne `finding_id`.
- La liaison est non fatale : un Finding peut exister sans lien. L'affichage porte alors `STATUT INDÉTERMINÉ`, qui n'est pas un verdict.
- Une observation n'est pas un Finding. `host_ports_initialized` est interne et silencieux ; son classement suit son type, jamais sa position dans `E_before` ou `E_new`.
- C06 observe. Il ne répare ni `sentinel/alerting.py`, ni `core/database.py`.

**Ce que le document affirme, et ce qu'il n'affirme pas.** Quatre objets distincts : la méthode conçue ; les préconditions, à établir par l'administrateur ; les preuves à collecter, sans lesquelles le run ne vaut rien ; la validation fonctionnelle, `NOT VERIFIED`.

**Méthode de référence.** Le contrôle porte sur **quelle voie peut lancer** un processus sous l'UID du run, pendant toute la fenêtre. Les relevés `ps`, `pgrep`, `lsof` et `/proc` sont complémentaires ; ils ne sont ni la garantie, ni une condition suffisante. Treize étapes :

1. Compte système temporaire, un par run, nommé `c06-<uuid>`, jamais réutilisé.
2. Compte sans usage humain ni automatique : shell non interactif, mot de passe verrouillé, aucune clé, aucune tâche, aucun service, aucune session.
3. Un seul lanceur autorisé : possédé par `root`, non modifiable par un utilisateur ordinaire, avec arguments fixés. Aucune autre voie d'exécution sous cet UID.
4. Verrou exclusif possédé par `root`, pris **avant** le premier processus de test, maintenu jusqu'à la fin vérifiée du groupe. Un second lancement échoue et vaut `BLOCKED`. Un verrou que toutes les voies ne respectent pas ne vaut rien.
5. Groupe de contrôle dédié (`systemd-run --scope` ou équivalent), `Delegate=no`, sans capacité permettant d'en sortir. Le noyau y rattache tous les descendants, y compris après `setsid` ou double `fork`.
6. Suivi du groupe par `cgroup.procs` puis `systemd-cgls` : au démarrage, pendant le run, après la sortie du processus principal.
7. Barrière de permissions conservée : répertoire `0700`, base `0600`. Elle protège d'un autre UID, jamais d'un processus du même UID.
8. Exclusivité établie par trois faits : une seule voie de lancement, contrainte par le verrou ; verrou détenu sans interruption ; aucun processus de l'UID hors du groupe. Un relevé contraire arrête le run ; son absence ne le remplace pas.
9. Fin vérifiée, puis suppression : groupe vide et aucun processus de l'UID avant suppression du compte, du `HOME` et du répertoire. Groupe non vide → `BLOCKED`.
10. Base SQLite temporaire propre au run, dans le répertoire privé. Chemin réellement ouvert vérifié par `PRAGMA database_list`, `realpath` et `stat`. Ni base de production, ni base de session ordinaire.
11. Corrélation par delta d'identifiants : `E_before`, scénario, `E_after`, `E_new = E_after − E_before`. Seuls les identifiants de `E_new` sont candidats.
12. Vérifier chaque événement de `E_new` : type, asset, contexte, état de notification, whitelist, `resolved`, présence de `finding_id`, existence du Finding persisté. Classer en cas A, B ou C.
13. Conserver toutes les preuves listées ci-dessous.

**Preuves exigées.** Sans elles, l'isolation n'est pas établie :

| Preuve | Ce qu'elle doit montrer |
|---|---|
| Identifiant du compte | Nom unique par run, absent avant, supprimé après |
| Absence de connexion interactive | Shell non interactif, mot de passe verrouillé, aucune session sous cet UID |
| Permissions du lanceur | Possédé par `root`, répertoires parents non inscriptibles, empreinte consignée |
| Permissions du fichier de verrou | Possédé par `root`, `0600`, chemin unique consigné |
| Absence d'autre voie autorisée | Règle d'élévation limitée au lanceur, arguments fixés ; aucune tâche, service, clé ou mot de passe utilisable |
| Acquisition et maintien du verrou | Pris avant le premier processus, second lancement refusé, encore détenu après la sortie |
| Groupe de contrôle | Identifiant du scope ou de l'unité, `Delegate=no`, `cgroup.procs` au démarrage et pendant le run |
| Absence de processus indépendant | Aucun processus de l'UID hors du groupe, sur toute la fenêtre |
| Terminaison avant suppression | Groupe vide, aucun processus résiduel |

`IC-T9` : aucune fréquence de scrutation ne remplace l'exclusion. Un intervalle plus court ne prouve rien de plus.
`IC-T10` : les permissions `0700`/`0600` et les relevés de processus, seuls, ne donnent jamais `PASS` ni `FULL`.

**Préconditions.** Aucune n'est acquise : droits d'administration pour créer et supprimer le compte, installer le lanceur et écrire la règle d'élévation ; un gestionnaire de groupes de contrôle utilisable ; un système de fichiers qui applique réellement POSIX ; la frontière de confiance `root` tenue pendant la fenêtre.

**Résultats obligatoires.**

| Résultat observé | Verdict |
|---|---|
| Conditions d'exclusivité établies, preuves complètes | poursuivre C06 |
| Second lancement concurrent | `BLOCKED` |
| Processus indépendant sous le même UID | `BLOCKED` |
| Verrou absent, contournable ou non maintenu | `BLOCKED` |
| Compte réutilisé ou autre service utilisant ce compte | `BLOCKED` |
| Contrôle des processus privilégiés impossible | `BLOCKED` |
| Preuves d'isolation incomplètes | `BLOCKED` |
| Permissions `0700`/`0600` ou relevés seuls | jamais `PASS` ni `FULL` |
| Événement attribuable, liaison obligatoire absente, incohérence confirmée | `FAIL` |
| `E_new` contient un événement non attribuable | `BLOCKED` pour cet événement |
| `E_new` vide alors qu'un événement neuf était attendu | cas C ou `BLOCKED`, jamais `PASS` |

**Limites assumées.** `root` et les capacités équivalentes forment une frontière de confiance explicite ; s'ils ne peuvent pas être exclus de la fenêtre, C06 vaut `BLOCKED`. Un verrou consultatif ne bloque que les voies qui le prennent. Sans gestionnaire de groupes de contrôle, le suivi des descendants n'est pas garanti. Un montage qui ignore POSIX rend la barrière inopérante. La méthode exige des actions d'administration. Une attribution fondée sur le seul horodatage est refusée. Aucun `run_id` n'est créé dans SentinelX, aucune table ni migration. La méthode est conçue, pas exécutée : `NOT VERIFIED`.

`IC-T11` : C06 reste `BLOCKED` dans ce contrat et dans tout livrable, jusqu'à un run réel sur le tuple déclaré, avec les preuves du tableau précédent. Un document ne lève pas ce statut.
`IC-T12` : si la méthode de référence n'est pas disponible sur l'environnement du pilote, C06 reste `BLOCKED`. Aucune solution de remplacement n'est déclarée équivalente.

### 7.5 Environnement de test

| Contrainte | Règle |
|---|---|
| Privilèges | Aucune commande `creds` sous `euid 0` ; aucun test root réel hors méthode C06 explicitement autorisée |
| Réseau | Aucune cible réseau réelle ; mocks et fixtures, étiquetés |
| Données | Aucune base de production, aucun état Sentinel réel modifié |
| Isolation | `HOME` temporaire, `umask 022`, venv du dépôt |
| Étendue | Tests ciblés par lot ; suite générale différée jusqu'à l'achèvement |
| Étiquetage | `[MOCK]`, `[FIXTURE]`, `[LAB]`, `[NOT RUN]`, `[DEFERRED]` |

`IC-T13` : un test non exécuté reste `NOT TESTED`/`[NOT RUN]`. Il ne devient jamais `PASS` par lecture du code.

---

## 8. Sécurité, traçabilité et gouvernance

### 8.1 Risques et obligations

| ID | Risque | Obligation du contrat |
|---|---|---|
| SEC-01 | Modification non autorisée du Core | Lecture seule côté consommateur ; digest recalculé ; divergence → `BLOCKED` |
| SEC-02 | Substitution de composant | Identifiant lié au digest, recalcul systématique |
| SEC-03 | Corruption du Registry | Journal append-only, validation statique, référence de confiance consignée hors du producteur |
| SEC-04 | Injection dans les instructions | Vue éphémère, texte non transformé, digest comparable |
| SEC-05 | Élargissement des permissions | Chaque permission exposée est déclarée ; aucun fallback |
| SEC-06 | `FULL` abusif | Conditions cumulatives §7.3, revue croisée |
| SEC-07 | Auto-acceptation | Séparation des rôles §8.4 |
| SEC-08 | Rejeu d'une ancienne preuve | Preuve liée à son tuple ; tuple différent → `STALE` |
| SEC-09 | Activation sur un autre tuple | Gate : tuple exact ou refus |
| SEC-10 | Rollback incomplet | Inventaire après restauration ; résidu → `PARTIAL` |

### 8.2 Confinement du workspace (D2)

Aucune écriture d'implémentation, de Registry, de manifeste ou de preuve persistante avant validation des huit points : racine Git exacte ; emplacement physique réel ; absence de dépôt parent inattendu ; séparation des données existantes ; chemins autorisés un par un ; sauvegarde préalable ; ajout sélectif fichier par fichier ; absence de `add -A`, `commit`, `push`, `reset`, `checkout`, `stash` et `clean` dans toute procédure ECC.

`IC-S1` : cette règle couvre l'écriture, pas seulement Git. Un fichier non suivi peut être capté par un dépôt parent.
`IC-S2` : aucune opération Git mutatrice n'est effectuée par l'ECC, ni par un Renderer, ni par le Harness.

### 8.3 Traçabilité

Chaque run enregistre au minimum : identifiant du run et version de la suite ; `core_release_id` ; `adapter_release_id` ; OS/version ; runtime/version ; interface ; périmètre de capacité ; contexte de permissions ; contrôles et refus exécutés avec mode et résultat ; applicabilité déclarée ; commande exacte, code retour, `evidence_ref` ; date ; acteur et rôle ; reviewer distinct ; limitations ; état de propagation.

`IC-G1` : un champ non observé s'écrit `NOT VERIFIED`. Une valeur n'est jamais inventée pour compléter un tuple.
`IC-G2` : un résultat n'est valable que pour le tuple qu'il déclare.

### 8.4 Rôles

| # | Rôle | Ne peut pas |
|---|---|---|
| 1 | Implémenteur | S'auto-accepter, approuver une exception, être reviewer de son périmètre |
| 2 | Auteur du manifeste | Signer la revue de son manifeste, couvrir le rôle 1 sur le même périmètre |
| 3 | Préparateur du rapport | Se déclarer reviewer de son rapport |
| 4 | Reviewer indépendant | Être l'un des rôles 1 à 3, accepter un lot, autoriser une activation |
| 5 | Propriétaire | Déléguer son autorité à un agent, remplacer la revue technique |

`IC-G3` : les cinq rôles sont vérifiés, pas seulement reviewer contre auteur du manifeste.
`IC-G4` : un cumul non déclaré, une trace absente ou une identité non attribuable produit `BLOCKED`.
`IC-G5` : un reviewer unique face au seul implémenteur disponible laisse la capacité `BLOCKED`. Aucune promotion `FUNCTIONAL` n'est accordée.
`IC-G6` : la séparation est déclarative et vérifiable seulement par la trace. Elle réduit le risque, elle ne le supprime pas.

---

## 9. Conditions d'arrêt et de reprise

| # | Situation | État | Effet | Condition de reprise |
|---|---|---|---|---|
| 1 | Décision propriétaire requise et absente | `BLOCKED` | Lot non ouvert | Décision datée, limitée à son périmètre |
| 2 | Confinement D2 non validé | `BLOCKED` | Aucune écriture | Huit points prouvés |
| 3 | Preuves d'un run incomplètes | `BLOCKED` | Aucune attribution, aucun `FULL` | Nouveau run complet |
| 4 | Second lancement ou processus indépendant | `BLOCKED` | Run invalide | Nouveau run isolé |
| 5 | Verrou absent, contournable ou non maintenu | `BLOCKED` | Aucune attribution | Méthode rétablie et prouvée |
| 6 | Frontière `root` non garantie | `BLOCKED` | C06 non établi | Fenêtre protégée |
| 7 | Liaison `finding_id` absente et incohérence confirmée | `FAIL` | Bloque `FULL` pour la capacité | Correction autorisée par un ticket distinct, puis nouveau run |
| 8 | Preuve liée à un autre tuple | `STALE` | Aucune revendication courante | Nouvelle validation sur le tuple |
| 9 | Release, runtime ou OS modifié | `PENDING`/`STALE` | Adapter non courant | Propagation, revue, preuve |
| 10 | Rollback incomplet | `PARTIAL` | Jamais `SUCCESS` | Écart consigné, récupération manuelle documentée |
| 11 | Autorisation révoquée | `REVOKED` | Refus jusqu'à nouvelle décision | Nouvelle autorisation propriétaire |
| 12 | Échec runtime après initialisation du Registry | `BLOCKED` | Événements conservés, runtime restauré | Autorisation applicable et preuves recalculées |
| 13 | Conflit avec une règle SentinelX | Règle SentinelX appliquée | Conflit consigné, aucune inférence | Décision propriétaire si le conflit persiste |
| 14 | Reviewer non indépendant | `BLOCKED` | Aucune promotion | Revue par un reviewer distinct |

`IC-H1` : une reprise ne réutilise ni une preuve périmée, ni une autorisation inadaptée. Elle exige une autorisation applicable et des preuves recalculées.
`IC-H2` : `BLOCKED`, `STALE`, `PARTIAL` et `REVOKED` ne sont jamais interchangeables, et jamais convertis en `PASS`.
`IC-H3` : aucun événement, aucune preuve et aucune entrée de Registry n'est supprimé pour permettre une reprise.

---

## 10. Procédure de revue indépendante

### 10.1 Moments

| Moment | Objet de la revue |
|---|---|
| Avant Lot 0 | Ce contrat et le plan R8 |
| Après Lot 1 | Manifeste, digests, absence de modification du Core |
| Après Lot 3 | Schéma, journal, états, référence de confiance |
| Après Lot 4A | Définitions, fixtures, format des preuves, applicabilité |
| Après Lot 5 | Manifeste, mapping, rendu, fail-closed |
| Après Lot 4B | Run results fonctionnels, tuple, statuts par capacité |
| Avant et après Lot 6 | Procédure d'activation, enregistrements, rollback vérifié |

### 10.2 Ce que le reviewer exige

1. Le diff ou le livrable exact, pas un résumé.
2. Le tuple complet et les `evidence_ref` résolvables.
3. La table `controls[]` et `refusals[]` complète, avec applicabilité et décisions.
4. Les identités et rôles de l'implémenteur, de l'auteur du manifeste et du préparateur.
5. Les limites déclarées, y compris `[MOCK]`, `[NOT RUN]` et `NOT VERIFIED`.

### 10.3 Verdicts

| Verdict | Sens |
|---|---|
| `CONFORME` | Aucun constat bloquant sur le périmètre examiné |
| `CONFORME AVEC RÉSERVES` | Constats non bloquants, listés et acceptés par le propriétaire |
| `NON CONFORME` | Au moins un constat bloquant |

`IC-R1` : un verdict technique n'est ni une acceptation de lot, ni une approbation de contrat, ni une autorisation d'activation.
`IC-R2` : chaque `review_ref` porte identifiant de revue, reviewer, date, périmètre, identifiants d'agent et de session.
`IC-R3` : une décision `APPROVED` sans `review_ref` attribuable produit `FAIL`. Une indépendance non démontrable produit `BLOCKED`.
`IC-R4` : l'acceptation générale du cadre R2 n'approuve aucune exception individuelle.

---

## 11. Conditions nécessaires à une future autorisation d'implémentation

Une autorisation d'implémentation, lot par lot, exige les conditions suivantes. Toutes sont nécessaires ; aucune n'est acquise par ce contrat.

| # | Condition | Preuve attendue | Bloque |
|---|---|---|---|
| 1 | Plan R8 approuvé (D1) | Déclaration propriétaire de cette mission ; libellé du plan à mettre à jour par une mission documentaire distincte | Tout |
| 2 | Ce contrat approuvé par le propriétaire | Décision datée portant sur la version C1 | Tout lot |
| 3 | Treize invariants signés un par un | Treize signatures distinctes | Lot 0 |
| 4 | Confinement du workspace (D2) | Huit points prouvés et datés | Toute écriture |
| 5 | Inventaire des 15 composants (D5) | Tableau `{id, kind, source}` complet | Lot 1 |
| 6 | Implémenteur désigné (D14) | Rôle, périmètre, dates | Premier lot de code |
| 7 | Forme et emplacement du Registry (D8) | Schéma proposé et validé | Lot 3 |
| 8 | Mainteneur du Registry (D9) | Rôle et séparation | Première écriture Registry |
| 9 | OS pilote (D3) et premier adapter (D4) | Décisions datées, limitées au tuple | Lot 5 et 4B |
| 10 | Autorisation de test fonctionnel (D15) | Décision distincte de toute activation | Lot 4B |
| 11 | Compensation éventuelle (D11) | Limitation réelle observée et preuve | Activation, si une limitation existe |
| 12 | Gate et rollback (D12, D13) | Procédure testée | Lot 6 |
| 13 | C06 validé sur Linux | Run réel avec les neuf preuves | Toute déclaration `FULL` de la capacité concernée |
| 14 | Aucune capacité `FULL` ni conformité OpenCode revendiquée avant preuve | Absence de déclaration dans les livrables | Revue et activation |

`IC-X1` : une autorisation d'implémentation est limitée à un lot, un périmètre de fichiers et un tuple. Elle ne s'étend pas au lot suivant.
`IC-X2` : une autorisation d'implémentation n'est pas une autorisation d'activation. `test_authorization_ref` et `activation_authorization_ref` restent distinctes.
`IC-X3` : un lot démarré sans les conditions 1 à 6 est hors contrat. Son résultat est `BLOCKED`, jamais partiel.

---

## 12. Décisions propriétaire encore nécessaires

| ID | Décision | Bloque | Statut |
|---|---|---|---|
| D1 | Approuver le plan R8 | Ouverture du contrat | `OWNER APPROVED` selon l'autorisation de cette mission ; date `NOT VERIFIED` |
| D2 | Confirmer le confinement du workspace | Toute écriture | `OPEN` |
| D3 | Figer l'OS pilote (Linux x86-64 proposé) | Tuple pilote, Lot 4B | `OPEN` |
| D4 | Choisir le premier adapter (OpenCode proposé) | Lot 5 | `OPEN` |
| D5 | Figer l'inventaire des 15 composants | Lot 1 | `OPEN` |
| D8 | Fixer forme et emplacement du Registry | Lot 3 | `OPEN` |
| D9 | Désigner le mainteneur du Registry | Première écriture Registry | `OPEN` |
| D11 | Approuver une compensation de permissions, si une limitation existe | Activation | `OPEN` — aucune limitation mesurée à ce jour |
| D12 | Approuver la gate d'activation | Lot 6 | `OPEN` |
| D13 | Approuver la procédure de rollback | Toute activation | `OPEN` |
| D14 | Désigner l'implémenteur | Premier lot de code | `OPEN` |
| D15 | Autoriser les tests fonctionnels du Lot 4B | Lot 4B | `OPEN` |
| M-1 | Autoriser la mise à jour documentaire des statuts (plan R8 `PENDING` → approuvé, documents R1/R2) | Cohérence documentaire | `OPEN` — cette mission ne modifie aucun document normatif |

`IC-D1` : D6 et D7 restent des choix techniques bornés au Lot 2. Ils ne sont pas des décisions propriétaires obligatoires.
`IC-D2` : aucune décision n'est demandée avant d'être nécessaire. Une décision listée `OPEN` n'est pas une approbation implicite.

---

## 13. Limites de ce contrat

1. Le contrat est une proposition non approuvée. Il n'ouvre aucun lot.
2. La méthode C06 est conçue, jamais exécutée. Son statut reste `NOT VERIFIED`.
3. Aucun adapter n'est conforme. OpenCode reste `NOT TESTED / NONE`.
4. Aucun Registry, Renderer, Harness ou Gate n'existe.
5. Les 15 identifiants ne sont pas figés : D5 est nécessaire.
6. Le tuple pilote n'est pas approuvé : D3 et D4 sont nécessaires.
7. Le format du Registry reste proposé ; il n'est pas validé.
8. Windows reste `NOT TESTED`.
9. Le rendu Markdown de ce document n'est pas vérifié visuellement.
10. Aucune mesure de performance n'est produite ni revendiquée.
11. La séparation des rôles est déclarative, limitée par la trace disponible.
12. Les dates de décision propriétaire antérieures ne sont pas reconstituées.

---

## Annexe A — Statuts exacts

| Élément | Statut |
|---|---|
| Plan `implementation-plan.md` R8 | Approuvé par le propriétaire (D1, selon la mission) ; fichier encore libellé `PENDING OWNER APPROVAL` |
| Candidate 2 | `OWNER APPROVED` (date `NOT VERIFIED`) |
| Cadre R2 | `OWNER ACCEPTED — CONDITIONAL` |
| Ce contrat C1 | `PROPOSED — READY FOR INDEPENDENT REVIEW` |
| Implémentation ECC | `NON AUTORISÉE` |
| Registry / Renderer / Harness | Non créés, non activés |
| Activation d'adapter | `NON AUTORISÉE` |
| C06 | `BLOCKED` |
| C09 | Obligatoire, `N/A` interdit |
| OpenCode | `NOT TESTED / NONE` |
| Windows | `NOT TESTED` |
| R01 | Fermé, non rouvert |

## Annexe B — État Git et intégrité

- HEAD au moment de la rédaction : `b763ca1c18160b76ea0683a1e88cfdf45eb1734a`, branche `a4-arena`.
- Fichiers `M` préexistants, non touchés : `agent-exchange/PROJECT-DOCUMENTATION-GOVERNANCE-RESOLUTION-PLAN.md`, `agent-exchange/tool-01/TOOL-01-L3-LOT-2-IMPLEMENTATION-SPEC.md`, `sentinel/README_sentinel_spec.md`, `tests/test_sentinel_baseline.py`.
- Répertoire `agent-exchange/ecc-core-editor-adapters/` non suivi avant et après cette mission.
- Seul fichier créé : `agent-exchange/ecc-core-editor-adapters/ECC-IMPLEMENTATION-CONTRACT.md`. Aucun document existant modifié.
- Empreinte d'entrée du plan R8, vérifiée avant rédaction : `a6f08ece5c4dfd1913b0cb9c99fd88efd5f72c93146410f8192a8426c58e0f6d` (944 lignes, 94 220 octets).
- SHA-256 de ce contrat : non auto-référencé ; calculé après écriture et reporté dans le rapport de livraison.
- Aucun `git add`, `commit`, `push`, `reset`, `checkout`, `stash`, `clean`.

## Annexe C — Références R8 et documents liés

| Référence | Emploi dans ce contrat |
|---|---|
| `implementation-plan.md` R8, §2.2 l. 65–81 | Treize invariants, repris mot pour mot (§4.3) |
| `implementation-plan.md` R8, §5 l. 147–176 | Critères du Lot 0 (§7.1, §11) |
| `implementation-plan.md` R8, §5.1 l. 178–199 | Confinement D2 (§8.2) |
| `implementation-plan.md` R8, §6–§12 | Lots et critères (§5, §6, §7.1) |
| `implementation-plan.md` R8, §11 l. 311–390 | Conditions `FULL`, contrôle mécanique (§7.3) |
| `implementation-plan.md` R8, §13 l. 408–423 | Risques SEC (§8.1) |
| `implementation-plan.md` R8, §14 l. 425–451 | Décisions D1–D15 (§12) |
| `implementation-plan.md` R8, §16 l. 464–530 | Rollback et arrêt/reprise (§9) |
| `implementation-plan.md` R8, §17 l. 532–575 | Rôles et revue (§8.4, §10) |
| `implementation-plan.md` R8, Annexe C l. 617–735 | Applicabilité, contrôles, refus (§7.2) |
| `implementation-plan.md` R8, C.2 à C.2.2 l. 737–867 | C06, méthode, preuves, verdicts, limites (§7.4) |
| `implementation-plan.md` R8, Annexe D l. 869–904 | Format du run result (§8.3) |
| `implementation-plan.md` R8, Annexe E l. 906–942 | Interfaces (§4.2) |
| `ECC-ADAPTER-CONTRACT.md` §7.1 | Profil d'applicabilité R2 |
| `ECC-CORE-ARCHITECTURE.md` §2, §4.6 | Inventaire de 15 composants, propriété des données |
| `design.md` §5.5 | Protocole d'activation fail-closed |
| `docs/MASTER-REFERENCE.md` §4, §5, §11 | Règles produit, DEC-05, T23-B, procédure de vérification |

---

**Déclaration finale.** Aucune implémentation n'a été commencée. Aucun code, Core, adapter, Registry, Renderer ou Harness n'a été créé. Aucune intégration n'a été activée. Aucun commit ni push n'a été effectué. Aucun document normatif existant n'a été modifié. Ce contrat est proposé pour revue indépendante ; il n'est ni approuvé, ni applicable, et ne lève ni le statut `BLOCKED` de C06, ni l'absence de preuve de conformité d'OpenCode.

*Contrat C1. Statut : `PROPOSED — READY FOR INDEPENDENT REVIEW`. Implémentation : non autorisée. C06 : `BLOCKED`. Aucune capacité `FULL` revendiquée.*
