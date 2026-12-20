# ECC-SentinelX — Implementation Plan (R8)

**Statut du plan : `OWNER APPROVED` (D1 ; libellé corrigé par M-1 le 2026-12-10).** Le plan n'est pas, à lui seul, une autorisation de lot : les conditions d'ouverture restent celles de C8 §5.2.
**Candidate 2 (architecture à cinq composants) : `OWNER APPROVED`** — approbation architecturale acquise du propriétaire. La date de cette décision n'est pas consignée dans les pièces consultées : `NOT VERIFIED` sur la date, pas sur la décision.
**Cadre d'applicabilité R2 : `OWNER ACCEPTED — CONDITIONAL`** — accepté sous conditions : exceptions justifiées et vérifiées par tuple, C09 obligatoire avec `N/A` interdit, aucune réduction de garantie sans approbation explicite. Une exception particulière n'est pas approuvée par cette acceptation.
**Implementation Contract :** `OWNER APPROVED — WITH D5 RESERVATION` (C8, 2026-12-10). **Implémentation ECC :** aucun lot ouvert. **Activation d'adapter :** `NON AUTORISÉE`.
**Révision :** R8 corrective et bornée. Elle corrige le dernier défaut de conception relevé en R7 : la procédure C06 ne démontrait pas l'exclusion d'un second processus sous le même UID, car les relevés `ps`, `pgrep`, `lsof` et `/proc` décrivent un instant et n'empêchent aucun démarrage. R8 remplace cette preuve par un contrôle du lancement : compte système temporaire par run, lanceur unique contrôlé par l'administrateur, verrou exclusif maintenu pendant toute la fenêtre et groupe de contrôle du noyau (`systemd` cgroup ou équivalent). R01 est inchangé et reste fermé. Le titre porte `(R8)`, comme la révision réelle du document. Elle remplace R7 (corrections R7-A à R7-B), R6 (corrections R6-A à R6-D), R5 (corrections R5-A à R5-D), R4 (BLOCKER-10, BLOCKER-11, RES-10, RES-11 et séparation des rôles), R3 (BLOCKER-06 à BLOCKER-09, RES-07 à RES-09), R2 (inscription 2026-12-09) et R1 (1 026 lignes, sections et annexes dupliquées à partir de la ligne 629). Une seule structure canonique subsiste.
**Dates :** une date de décision propriétaire et une date d'inscription documentaire sont deux faits distincts. Ce plan ne fabrique aucune date de décision. `NOT VERIFIED` marque une date non retrouvée dans les pièces.
**Auteur :** Kiro (modèle Auto, identité non certifiable). Contre-revue indépendante Copilot requise avant toute décision du propriétaire.

---

## 0. Roadmap opérationnelle SXAG — référence pour la suite

**Statut : `OWNER APPROVED` — mise à jour du 2026-12-17, mission `SXAG-4B-CLOSE-01`.** Cette section remplace l'ancien ordre de travail comme référence opérationnelle pour la suite du chantier SXAG. Les sections 1 à 18 et leurs annexes conservent l'architecture approuvée, les invariants, les contrats, les garanties de gouvernance et les décisions historiques ; en cas de divergence sur l'ordre ou la prochaine étape, la présente section prévaut. Elle ne déclare aucune capacité `FULL`, n'autorise aucune activation d'adapter et n'autorise aucun merge vers `main`. Les étapes 2 et 3 ne sont pas commencées par la mission de clôture du Lot 4B ; leur lancement fera l'objet d'une mission distincte.

### Étape 1 — Conclusion du Lot 4B

- formaliser la clôture avec réserves du Lot 4B (`CLOSED WITH RESERVATIONS`) ;
- préserver les preuves, les RunResult et les statuts historiques sans les réécrire ;
- documenter les éléments qui restent `BLOCKED` ou non démontrés.

Référence de conclusion : `agent-exchange/ecc-core-editor-adapters/LOT-4B-CLOSURE-2026-12-17.md`.

### Étape 2 — Intégration opérationnelle de SXAG dans OpenCode

**Objectif :** rendre SXAG réellement fonctionnel dans OpenCode Desktop.

Travaux prévus :

1. Résoudre la découverte et l'invocation des trois Skills natifs :
   - `security-review` ;
   - `tdd-workflow` ;
   - `verification-loop`.
2. Étudier et exploiter le mécanisme natif d'OpenCode, notamment la découverte des Skills, les chemins de chargement et les permissions.
3. Si le mécanisme natif ne permet pas d'obtenir le fonctionnement attendu, développer un mécanisme SXAG simple pour découvrir et charger les Skills.
4. Rendre les quatre agents SXAG réellement invocables et configurer leurs permissions selon leurs rôles.
5. Connecter Shared Memory aux sessions de travail : `START`, `STEP`, `RISK`, `END` et handoff.
6. Démontrer le fonctionnement sur une véritable tâche de développement autorisée.

Le simple chargement de fichiers d'instructions ne constitue pas le résultat attendu.

### Étape 3 — Porte d'entrée des agents externes

Créer une entrée commune SXAG destinée aux agents tels que Kiro et Freebuff. Elle devra leur permettre de :

- découvrir SXAG et ses règles ;
- consulter les références obligatoires ;
- identifier et utiliser les Skills adaptés ;
- utiliser Shared Memory et les checkpoints ;
- respecter les limites de leur mission et la gouvernance ;
- produire des rapports et handoffs cohérents.

Le mécanisme devra être adapté aux capacités réelles des agents externes. Un simple fichier d'instructions ne devra pas être présenté comme un contrôle technique contraignant.

### Étape 4 — Clôture SXAG

Après réalisation des étapes précédentes :

- démonstration fonctionnelle de l'intégration OpenCode ;
- démonstration de la porte d'entrée avec les agents externes ;
- documentation du fonctionnement livré et de ses limites ;
- conclusion du chantier SXAG.

### Consignes de planification

- Cette roadmap remplace l'ancien ordre de travail comme référence opérationnelle pour la suite.
- Ne pas créer de nouveaux lots artificiels pour chaque petite opération.
- Ne pas ajouter de cycles d'audit ou de validation sans valeur démontrable.
- Privilégier les mécanismes natifs avant de développer un mécanisme SXAG propre.
- Préserver les composants Core et les preuves déjà validées.
- Ne pas confondre fonctionnement démontré, activation et autorisation propriétaire.
- Ne pas lancer l'activation de l'adaptateur ni effectuer de merge vers `main`.

Les exigences de sécurité et les décisions architecturales déjà approuvées restent applicables. La nouvelle roadmap change l'ordre et les objectifs opérationnels, pas les garanties de gouvernance.

---

## 1. Executive Summary et statut des décisions

Le plan traduit l'architecture approuvée en une séquence de lots, du plus petit périmètre vérifiable à l'activation contrôlée. Il répond à quatre questions du propriétaire :

1. **Ordre :** Core Store → Normalization → Registry → Harness Foundation (4A) → Premier Renderer (5) → Validation fonctionnelle du Harness (4B) → Activation Gate (6).
2. **Plus petit premier périmètre cohérent :** Lot 1 seul — un Core Component Store avec identité de release et intégrité vérifiable, sans Normalization ni Registry actifs.
3. **Premier tuple à instruire :** Linux x86-64, runtime OpenCode — proposition, non décision. Windows reste dans le périmètre produit et `NOT TESTED` (§3, §4).
4. **Démonstration de conformité :** aucune capacité `FULL` sans exécution réelle sur le tuple exact, contrôles C01–C12 et refus R01–R06 applicables PASS, preuves conservées et revue indépendante (§11, annexe D).

### 1.1 Statut exact de chaque élément

| Élément | Statut correct |
|---|---|
| Candidate 2 — architecture à cinq composants | `OWNER APPROVED` (décision propriétaire) |
| Cadre général d'applicabilité R2 | `OWNER ACCEPTED — CONDITIONAL` |
| Exceptions `N/A` C03–C08 | À justifier sur chaque tuple, avec critère objectif et revue indépendante. Approbation propriétaire en plus si une garantie de sécurité, de permission ou de refus est réduite. Aucune exception n'est approuvée par avance. |
| C09 | Obligatoire. `N/A` interdit. |
| Ce plan d'implémentation | `OWNER APPROVED` (D1) |
| Implementation Contract | `NON AUTORISÉ` |
| Implémentation ECC | `NON AUTORISÉE` |
| Activation d'adapter | `NON AUTORISÉE` |

Les documents R1/R2 (`requirements.md`, `design.md`, `tasks.md`, `architecture_selection.md` et les cinq livrables de `agent-exchange/ecc-core-editor-adapters/`) **n'ont pas été modifiés** : ils portent encore leur statut historique `PROPOSED — OWNER APPROVAL PENDING`. Ce plan ne prétend pas qu'ils ont été réécrits ni que leurs empreintes ont changé. La décision propriétaire postérieure consignée ci-dessus prévaut pour l'architecture ; leur libellé historique reste une trace datée.

### 1.2 Prérequis réellement bloquants

Aucune décision n'est demandée avant d'être nécessaire (§14).

- **Avant tout Implementation Contract :** D1 (approbation de ce plan).
- **Avant toute écriture d'implémentation, de Registry, de manifest ou de preuve persistante :** D2 (confinement du workspace, §5.1). La règle ne se limite plus aux opérations Git.
- **Avant le Lot 1 :** D5 (inventaire des composants Core).
- **Avant le Lot 3 :** D8 (forme/emplacement du Registry) et D9 (mainteneur, avant la première écriture).
- **Avant le Lot 4B :** D3 (OS pilote figé), D4 (premier adapter) et D15 (autorisation de test fonctionnel, distincte de toute activation).
- **Avant le Lot 6 :** D11 (si une limitation réelle est découverte), D12, D13. D2 doit être confirmé pour l'écriture persistante des preuves.
- **Avant le premier lot de code :** D14 (implémenteur).

Le reste peut avancer sans décision propriétaire : D6 est un choix technique borné au Lot 2, D7 ne s'ouvre que si un besoin concret apparaît, D10 reprend les critères R2 existants.

---

## 2. Architecture approuvée et invariants

### 2.1 Composants

| # | Composant | Rôle |
|---|---|---|
| 1 | Core Component Store | Source normative unique — Markdown canonique, identifiants, provenance, release identity |
| 2 | Normalization Layer | Vue éphémère et déterministe — identité, digests, références ; sans état ni persistance |
| 3 | Version & Compatibility Registry | Manifestes déclaratifs, versionnés, passifs — releases, compatibilité, propagation, preuves |
| 4 | Adapter Renderers | Mapping Core → mécanismes d'un runtime réellement distinct ; un seul par runtime prouvé |
| 5 | Conformance Harness | 12 contrôles C01–C12 + 6 scénarios R01–R06 ; obligatoires par défaut |

### 2.2 Invariants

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
| INV-13 | Aucune écriture d'implémentation, de Registry, de manifest ou de preuve persistante ne commence avant validation du confinement du workspace (D2, §5.1). |

### 2.3 Hiérarchie normative

```
Références canoniques SentinelX
(AGENTS.md, MASTER-REFERENCE.md, SENTINELX-AGENT-ROUTING-ARCHITECTURE.md)
        ↑ autorité supérieure, lecture seule depuis ECC
ECC Core Component Store
        ↑ autorité ECC, lecture seule depuis Renderers
Adapter Renderers  ←→  Registry (références déclaratives)
        ↓
     Runtimes cibles
```

---

## 3. Environnements et OS candidats

### 3.1 Méthode

Les dimensions sont distinguées : **modèle** (moteur génératif, éventuellement masqué), **interface** (IDE, CLI, Desktop), **runtime agentique** (chargement d'instructions, outils, permissions), **mécanisme d'intégration**, **OS**. Capacités : `FULL`, `PARTIAL`, `UNSUPPORTED`, `NOT TESTED`. Niveau de preuve séparé : `FUNCTIONAL`, `DOCUMENTARY`, `NONE`.

### 3.2 Tableau des candidats

| Environnement | Interface | Runtime candidat | Preuve disponible | Statut ECC |
|---|---|---|---|---|
| **OpenCode** | CLI/TUI + Desktop | A — mécanisme distinct décrit | Audit statique ECC Phase 1 §4.1–4.3 (DOCUMENTARY, clone distinct) ; SX-FACTS exécuté manuellement (wrapper shell, pas un Renderer ECC) | `NOT TESTED / NONE` |
| **Copilot CLI** | CLI agentique | C1 — CLI observé, équivalence IDE non établie | Contre-revue lecture seule (FUNCTIONAL pour cette activité) | `NOT TESTED / NONE` |
| **Copilot IDE** | Extension IDE | C2 — `NOT VERIFIED` | Aucune preuve suffisante | `NOT TESTED / NONE` |
| **Kiro** | IDE spec-driven | D — mécanismes `.kiro` observés | Steering/specs démontrées (FUNCTIONAL pour Kiro) | `NOT TESTED / NONE` |
| **Claude Code** | CLI agentique | B — distinct selon audit amont | Audit statique Phase 1 §3.3–§4 (DOCUMENTARY) | `NOT TESTED / NONE` |
| **Freebuff** | Client d'agent | F — runtime non exposé | Livraisons L0–L6 (FUNCTIONAL pour ces tâches) | `NOT TESTED / NONE` |
| **Antigravity** | IDE/revue | E — mécanisme `NOT VERIFIED` | Rapports de revue | `NOT TESTED / NONE` |

Aucune comparaison empirique complète n'a été effectuée entre ces environnements. Aucune cellule n'est `UNSUPPORTED` : l'absence de preuve est `NOT TESTED`.

### 3.3 Portée OS — correction RES-01

- **Périmètre du produit SentinelX :** Windows **et** Linux. Les documents de gouvernance consultés ne déclarent pas globalement le produit « Linux-first ». Les formulations antérieures du plan qui l'affirmaient sont retirées.
- **Premier tuple ECC à instruire :** Linux x86-64 — proposition soumise à D3, pour des raisons pratiques (environnement disponible, validation locale plus simple, cohérence avec le développement actuel, coût de test maîtrisable).
- **Windows :** dans le périmètre produit, mais `NOT TESTED` pour ECC tant qu'aucune validation spécifique n'est réalisée. `flock` non natif, bash non natif, chemins différents, permissions différentes : aucune preuve n'existe.

Choisir un premier pilote ne réduit pas le périmètre produit.

---

## 4. Recommandation du premier adapter

**Statut de la recommandation :** `RECOMMENDED PILOT CANDIDATE — FUNCTIONAL CONFORMANCE NOT TESTED`.

**Recommandation :** adapter OpenCode, sur le tuple Linux x86-64. Le choix final reste D4.

Justifications, bornées :

1. Mécanisme de chargement le plus documenté (audit statique Phase 1) — preuve `DOCUMENTARY`, portant sur un clone ECC distinct, pas sur ce workspace.
2. Wrapper `SX-FACTS` opérationnel sur ce runtime : il démontre une exécution shell, **pas** la conformité d'un adapter ECC.
3. Mécanismes génériques de refus observés (`permissions: false`) : ils ne démontrent pas qu'un Renderer ECC serait conforme.
4. Syntaxe `opencode.json` v2.4.5 : **à vérifier** ; le défaut A.2 de la contre-revue Automations n'est pas corrigé à ce jour.

Ce que ce plan **ne prétend pas** : supériorité d'OpenCode sur un autre runtime, coût de maintenance inférieur, conformité fonctionnelle établie. Toutes les capacités ECC restent `NOT TESTED`.

**Alternative crédible : Claude Code (Linux)** — audit statique existant, mécanisme `CLAUDE.md` + hooks documenté, CLI simple. Moins étudiée pour SentinelX, sans wrapper existant, permissions non vérifiées localement.

---

## 5. Lot 0 — Implementation Contract

**Objet :** contrat approuvé qui fixe invariants, identifiants canoniques, tuple cible et conditions d'écriture. Aucun code.

**Statut :** non préparé, non autorisé. Il ne peut être ouvert qu'après D1.

| Critère d'acceptation | Mesure |
|---|---|
| INV-1 à INV-13 repris, vérifiés et acceptés par le propriétaire | Contrat daté, décision propriétaire explicite portant sur les treize invariants |
| Les treize invariants figurent un par un dans le contrat | Table du contrat : 13 lignes `INV-1` à `INV-13`, aucun renvoi groupé, aucune omission |
| Identifiants canoniques figés pour les 15 composants | Tableau `{id, kind, source}` validé par audit du snapshot |
| Tuple cible approuvé (OS, runtime, releases, interface, permissions) | D3 et D4 tranchées |
| Confinement du workspace validé | Preuve D2 (§5.1) : racine Git exacte, absence de dépôt parent inattendu, chemins autorisés |
| Aucune écriture de code, aucun Registry, aucun Harness | Inventaire avant/après identique |

**Correction BLOCKER-10 — portée exacte du Lot 0.** Le Lot 0 exige la reprise, la vérification et l'acceptation des **treize** invariants `INV-1` à `INV-13` (§2), et non des dix premiers seulement. Les trois derniers portent des garanties distinctes :

- `INV-11` : séparation de l'autorisation de test et de l'autorisation d'activation ;
- `INV-12` : conservation du Registry, des preuves et de l'historique pendant un rollback ;
- `INV-13` : confinement du workspace avant toute écriture persistante.

Règles d'acceptation du Lot 0 :

1. Le contrat reprend les treize invariants, un par un, avec le même identifiant.
2. Le propriétaire vérifie chaque invariant et le signe.
3. Un invariant manquant, fusionné, reformulé de façon plus faible ou renvoyé à un autre document rend le Lot 0 non acceptable.
4. Une absence d'invariant produit `BLOCKED` : le contrat n'est pas ouvert et aucun lot de code ne démarre.
5. Les renvois internes visent la liste complète : §2 pour la définition, §5 pour l'acceptation, §11 et §12 pour `INV-11`, §16 pour `INV-12`, §5.1 pour `INV-13`.

Le Lot 0 ne peut pas être accepté si l'un des treize invariants manque au contrat.

### 5.1 Confinement du workspace — règle D2 (correction RES-08)

**Règle :** aucune écriture d'implémentation, de Registry, de manifest ou de preuve persistante ne peut commencer avant validation du confinement du workspace.

Toute écriture, même non versionnée, crée un fichier non suivi. Ce fichier peut être embarqué par accident dans un dépôt parent. D2 ne protège donc plus seulement les opérations Git : il couvre l'écriture elle-même.

D2 doit confirmer les huit points suivants, avec preuve datée :

1. racine Git exacte (`git rev-parse --show-toplevel`), exécutée dans le workspace, jamais depuis `$HOME` ni depuis un parent ;
2. emplacement physique du workspace (chemin réel, liens symboliques résolus) ;
3. absence de dépôt parent inattendu au-dessus du workspace ;
4. séparation des données existantes (Registry, preuves, bases Sentinel) des sources du dépôt ;
5. chemins autorisés en écriture, un par un ;
6. stratégie de sauvegarde avant écriture ;
7. procédure d'ajout sélectif des fichiers, fichier par fichier ;
8. absence de `git add -A`, `commit`, `push`, `reset`, `checkout`, `stash` et `clean` dans toute procédure du projet ECC.

Un clone Git indépendant ou un workspace isolé est une option proposée. Le choix final appartient au propriétaire.

Les lots documentaires déjà explicitement autorisés ne sont pas annulés rétroactivement : ils n'écrivent ni implémentation, ni Registry, ni preuve persistante. D2 bloque les écritures futures, pas les livraisons passées.

---

## 6. Lot 1 — Core Component Store

**Objet :** inventaire canonique et identité de release vérifiable. Le Store lit, il ne réécrit pas les composants.

- `core_release_id = core:<version>:<sha256 du manifeste>`, manifeste = chemins relatifs triés, tailles, digests, provenance.
- Aucun contenu dupliqué : le consommateur lit les sources.

| Critère d'acceptation | Mesure |
|---|---|
| `core_release_id` déterministe | Deux exécutions, même ID depuis le même snapshot |
| Inventaire complet des 15 composants | Tableau `{chemin, taille, sha256}` trié + digest agrégé concordant |
| Aucune modification des composants ECC | `git diff` nul sur les sources ECC |
| Lecture seule depuis l'extérieur | Tentative d'écriture depuis un mock → refus |

---

## 7. Lot 2 — Normalization

**Objet :** vue éphémère, déterministe, non persistée.

**D6** (bibliothèque interne ou étape séparée) est un **choix technique borné au Lot 2**, résolu par l'implémenteur dans le cadre architectural approuvé, puis consigné dans le contrat du lot : ce n'est pas une décision propriétaire obligatoire. **D7** (format de descripteurs sérialisés) ne s'ouvre **que** si un besoin concret est démontré ; à défaut, la vue reste en mémoire.

| Critère d'acceptation | Mesure |
|---|---|
| Idempotence | Hash de vue identique sur deux runs consécutifs |
| Aucune persistance | Aucun fichier créé entre avant et après |
| Digest de source correct | `sha256sum` manuel == `source_digest` |
| Divergence → `BLOCKED` | Test de mutation d'une source |
| Champ absent si non établi | Version omise, jamais inventée |

---

## 8. Lot 3 — Registry

**Objet :** données déclaratives versionnées (TOML + JSONL proposés), sans daemon.

**D8** fixe forme et emplacement avant création ; **D9** désigne le mainteneur avant la première écriture.

### 8.1 Modèle de confiance des releases — correction RES-03

Une empreinte détecte une différence avec une référence de confiance ; elle ne crée pas cette confiance. Si la référence attendue peut être modifiée par le même acteur que l'artefact, le digest ne protège rien.

1. **Préparation d'une Core release :** snapshot des sources, manifeste trié, digest agrégé ; aucune écriture dans le Store par un consommateur.
2. **Identification du contenu exact :** `core_release_id` + manifeste conservé avec la release.
3. **Établissement du digest attendu :** calcul déterministe documenté, reproductible par un tiers ; le digest attendu est consigné hors du mécanisme qui produit la release (contrat du lot, revue, journal du Registry).
4. **Validation de la référence :** le reviewer indépendant recalcule et compare ; le mainteneur ne valide pas seul sa propre référence.
5. **Lien adapter ↔ Core :** `adapter_release_id` référence le `core_release_id` exact ; le Registry enregistre le lien, pas une recopie du manifeste.
6. **Référencement de l'approbation :** le Registry porte l'identifiant de la décision (propriétaire ou reviewer), sa date et son périmètre (tuple, capacités).
7. **Détection d'une modification du Registry :** comparaison des enregistrements antérieurs et du journal ; toute divergence, réécriture ou entrée manquante produit `BLOCKED`, visible, jamais silencieux.
8. **Rejeu d'une ancienne release :** refusé si la release n'est plus l'état courant pour le tuple, si elle a été remplacée, révoquée ou si la preuve liée est `STALE`.

Quatre propriétés distinctes, à ne pas confondre : **intégrité cryptographique** (le contenu correspond à un digest), **authenticité de la référence** (le digest attendu vient d'une source habilitée), **autorisation de publication** (qui peut enregistrer), **auditabilité historique** (ce qui a été fait reste lisible).

**Limites assumées :** sans identités organisationnelles centralisées, l'authenticité repose sur la séparation des rôles, la revue indépendante et la trace datée — pas sur une signature. Le terme `append-only` décrit une règle d'écriture, **pas** une inviolabilité technique : un acteur avec accès disque peut altérer un fichier. Ce plan ne crée ni PKI, ni service de signature, ni infrastructure : le besoin n'est pas mesuré. Une signature éventuelle serait une décision ultérieure distincte.

| Critère d'acceptation | Mesure |
|---|---|
| Enregistrement d'une Core release | Fichier TOML/JSONL valide produit |
| Append-only | Tentative d'écrasement → erreur ou refus ; entrée antérieure intacte |
| `STALE` correct | Modification normative simulée → adapter `STALE` |
| Validation de schéma | 0 erreur sur Registry valide, N erreurs sur Registry corrompu |
| Sans daemon | Fonctionne sans OpenCode actif |

---

## 9. Lot 4A — Harness Foundation

**Objet :** construire et vérifier le Harness sur ses composants disponibles, **avant** que le Renderer n'existe. Le Lot 4A ne dépend pas du Renderer et ne produit aucune validation fonctionnelle d'adapter.

Autorisé dans 4A :

- structure du Harness et format des run results ;
- définitions exécutables des contrôles C01–C12 et refus R01–R06 ;
- fixtures synthétiques et simulations sûres ;
- tests de contrats du Core et du Registry ;
- validation du format des preuves et des champs de tuple ;
- tests de refus lorsque des fixtures suffisent ;
- validation de la logique d'applicabilité (annexe C).

**Interdiction :** aucune capacité n'est déclarée `FULL`, et aucun adapter n'est déclaré fonctionnel, sur la base de simulations. `[MOCK]`/`[FIXTURE]` n'est jamais `FUNCTIONAL`. Un run du Lot 4A ne porte jamais `test_authorization_ref` : il ne teste pas le runtime réel.

| Critère d'acceptation | Mesure |
|---|---|
| Les 18 définitions sont exécutables sur fixtures | 12 contrôles + 6 refus exécutés en mode `[MOCK]` |
| Run result conforme au format | Validation de schéma, 0 erreur |
| C09 sans `N/A` | Exception C09 rejetée |
| Logique d'applicabilité testée | Cas applicable / exception valide / incertitude → `BLOCKED` |
| Aucune preuve présentée comme fonctionnelle | `evidence_level = MOCK` sur tous les runs 4A |

---

## 10. Lot 5 — Premier Renderer

**Objet :** créer le premier adapter, après approbation du plan, contrat approuvé et autorisation distincte. **Statut : non autorisé.**

- Manifest conforme au contrat (huit obligations, capacités, limitations, mécanisme de chargement unique).
- Rendu dérivé référencé au `core_release_id` et à l'`adapter_release_id`.
- Fail-closed : release absente, `STALE` ou `BLOCKED` → refus d'activation.

Ce lot produit un Renderer **non activé** et non prouvé. Il rend possible le Lot 4B : c'est l'existence de l'`adapter_release_id` réel qui débloque la validation fonctionnelle.

| Critère d'acceptation | Mesure |
|---|---|
| Manifest valide | Validation statique + enregistrement |
| Chargement unique décrit et vérifié | Inspection avant/après, aucune instruction dupliquée |
| Références exactes | `core_release_id` + `adapter_release_id` présents dans chaque rendu |
| Fail-closed | Simulation de release `STALE` → refus |

---

## 11. Lot 4B — Validation fonctionnelle du Harness

**Objet :** exécuter les contrôles sur le runtime réel, avec le Renderer réel. C'est la seule source possible d'un statut `FULL`.

Le **tuple complet** est obligatoire (RES-04) :

| Champ | Contenu |
|---|---|
| OS et version | ex. Linux 6.x x86-64 |
| Runtime et version | identifiant + version observée |
| Adapter release | `adapter_release_id` exact |
| Core release | `core_release_id` exact |
| Interface | CLI/IDE/Desktop |
| Permissions et privilèges | contexte effectif (utilisateur, élévation, restrictions) |
| Capacité évaluée | capacité + périmètre |
| Contrôles et refus | IDs exécutés et applicabilité |
| Preuves | chemins, digests, date |

Déroulé : exécuter les contrôles applicables, exécuter les scénarios de refus applicables, identifier le tuple, produire les preuves réelles, obtenir une revue indépendante, déterminer le statut de chaque capacité. `FULL` n'est possible qu'après validation réelle sur le tuple exact.

**Autorisation de test, pas d'activation.** Les tests 4B exigent un `test_authorization_ref` valide : identifiant de décision propriétaire, tuple pilote concerné, opérations autorisées, date, périmètre. Cette autorisation permet uniquement d'exécuter les contrôles et refus sur le tuple pilote. Elle n'autorise aucune activation, ne contourne pas la gate du Lot 6 et ne peut pas écrire `activation_authorization_ref`. Elle respecte les permissions du Core : aucun test ne peut élargir une permission ni déclencher une action réseau non autorisée.

**Critère `FULL` — conditions cumulatives.** `FULL` exige les neuf conditions suivantes :

1. **Contrôles** : tous les contrôles C01–C12 déclarés applicables ont été exécutés et ont réussi, en mode `FUNCTIONAL`.
2. **Refus** : tous les scénarios R01–R06 déclarés applicables ont été exécutés et ont réussi. Aucun refus applicable n'est absent, omis ou non exécuté.
3. **Exceptions** : chaque contrôle déclaré `applicable: false` possède exactement une entrée correspondante dans `na_exceptions`, avec identifiant, capacité, tuple, critère objectif du profil, justification, preuve, reviewer indépendant, décision explicite du reviewer (`review_decision: APPROVED`), référence de revue attribuable (`review_ref`), date et, si une garantie est réduite, `owner_approval_ref`. Aucune exception ambiguë, orpheline, dupliquée, rejetée, non revue ou non approuvée ne subsiste. La validation est bidirectionnelle (règles 1 à 13 ci-dessous).
4. **Aucun état bloquant** : aucun contrôle ni refus obligatoire n'est `FAIL`, `BLOCKED`, `NOT TESTED` ou `NOT PERFORMED`.
5. **Tuple exact** : les preuves correspondent exactement au Core release, à l'adapter release, à l'OS/version, au runtime/version, à l'interface et au contexte de permissions.
6. **Revue indépendante effective** : le reviewer est distinct de l'implémenteur, de l'auteur du manifest et du préparateur du rapport (§17).
7. **Aucune simulation ne remplace une preuve fonctionnelle** : un `[MOCK]` ou `[FIXTURE]` peut prouver la logique d'un refus, jamais la conformité fonctionnelle d'un adapter réel.
8. **Un seul refus applicable en échec ou non exécuté empêche `FULL`.**
9. **Compensation** : une compensation n'autorise jamais `ALLOWED` sans approbation attribuable **et** preuve de test réussi sur le tuple d'applicabilité. Une compensation non testée ou dont le test échoue exclut ou refuse explicitement la capacité. Une compensation qui réduit une garantie plafonne le statut à `PARTIAL`, jamais `FULL`, avec l'approbation propriétaire exigée par R2.

**Contrôle mécanique `applicable` / `na_exceptions` (corrections R4 et R5-B).** La vérification est déterministe et bidirectionnelle : elle ne dépend d'aucun jugement de l'implémenteur. Pour chaque run, avant tout calcul de statut :

1. `controls[]` contient exactement `C01` à `C12`, chacun une seule fois : 12 identifiants attendus, aucun dupliqué, aucun manquant, aucun inconnu.
2. `refusals[]` contient exactement `R01` à `R06`, chacun une seule fois : 6 identifiants attendus, aucun dupliqué, aucun manquant, aucun inconnu.
3. `applicable: true` exige un résultat de test et un `evidence_ref` résolvable.
4. `applicable: false` exige exactement une entrée `na_exceptions` dont `control_id` égale l'identifiant du contrôle, et dont `capacity` et `tuple_ref` égalent la capacité et le tuple du run.
5. **Sens inverse.** Une exception dont `control_id` est inconnu, absent de `controls[]`, ou associé à un contrôle `applicable: true` est invalide : le run est refusé.
6. **Doublons et tuples.** Deux exceptions pour le même `control_id` et le même tuple, ou une exception dont `capacity` ou `tuple_ref` diffère de ceux du run, sont invalides : le run est refusé.
7. Une exception sans `control_id`, `capacity`, `tuple_ref`, `criterion`, `justification`, `proof_ref`, `reviewer`, `review_ref`, `review_decision` ou `date` produit `FAIL`. `owner_approval_ref` est exigé en plus quand une garantie est réduite.
8. `review_decision` ne vaut que `APPROVED` ou `REJECTED`. Une décision `APPROVED` sans `review_ref` attribuable — identifiant de revue, reviewer, date, périmètre — est rejetée : `FAIL`. `proof_ref` ne remplace jamais `review_ref` et ne vaut jamais décision favorable. Une exception `REJECTED` ne satisfait jamais `applicable: false` : le contrôle reste dû et le run est refusé.
9. L'acceptation générale du cadre R2 n'approuve aucune exception individuelle. Une exception qui réduit une garantie de sécurité, de permission ou de refus exige son propre `owner_approval_ref` daté ; sans lui, `FAIL`.
10. `C09` ne reçoit jamais `N/A` : aucune exception ne le vise tant qu'aucun critère objectif n'est approuvé. Une exception sur `C09` produit `FAIL`.
11. Aucun `N/A` n'est admis pour `R01` à `R06` (annexe C) : un scénario de refus absent ou non exécuté vaut `FAIL`, jamais une exception. Chaque refus R01–R06 se juge selon sa propre sémantique (§C.1.2) : aucun verdict générique `DENIED` ne s'applique à tous.
12. Une incertitude sur l'applicabilité ou sur la décision du reviewer produit `BLOCKED` ou `NOT TESTED`, jamais `N/A` par défaut.
13. `FULL` exige que tous les contrôles déclarés applicables et tous les refus déclarés applicables soient `PASS`, et que la validation bidirectionnelle soit entièrement passée.

Vérification croisée, exécutée à chaque run et à la revue, dans les deux sens : les 12 identifiants `C01`–`C12` et les 6 identifiants `R01`–`R06` sont présents une fois chacun ; chaque contrôle `applicable: false` est couvert par exactement une exception de même identifiant, même capacité et même tuple ; aucune exception ne vise un identifiant inconnu, absent ou applicable ; chaque exception porte une `review_decision` explicite, une référence de revue attribuable (`review_ref`) et une date, et, si une garantie est réduite, une approbation propriétaire datée. Un implémenteur ne peut jamais obtenir `FULL` en déclarant un contrôle non applicable.

**Manifeste incohérent.** Aucune déclaration `FULL` ne repose sur une lecture manuelle d'un manifeste incohérent. Un contrôle manquant, un refus manquant, un contrôle non applicable sans exactement une exception valide, une exception sur un contrôle applicable, une exception rejetée, non revue ou approuvée sans `review_ref` attribuable, une approbation propriétaire absente quand elle est requise, ou un contrôle ou refus applicable en échec ou non exécuté : `FULL` est refusé dans chaque cas.

**Chemins indirects vers `FULL`, tous fermés :**

| Chemin indirect | Fermé par |
|---|---|
| Run `DOCUMENTARY` promu `FULL` | Condition 1 : `FUNCTIONAL` exigé ; un PASS documentaire ne remplace pas un contrôle fonctionnel |
| `FULL` déduit d'une autre capacité du même adapter | Statut par capacité et par périmètre ; aucune extension transitive |
| Exception `N/A` non revue qui retire un contrôle ou un refus, notamment C09 | Conditions 3 et 4 ; C09 obligatoire, `N/A` interdit |
| `applicable: false` sans entrée correspondante dans `na_exceptions` | Condition 3 ; contrôle mécanique §11 ; refus, `FAIL` |
| Identifiant dupliqué, manquant ou inconnu dans `controls` ou `refusals` | Contrôle mécanique §11 ; refus du run, jamais `PASS` |
| Contrôle non exécuté déclaré « non applicable » par l'implémenteur | Conditions 3 et 4 ; `FAIL`, `BLOCKED` ou `NOT TESTED`, jamais `FULL` |
| Compensation de permission présentée comme équivalente | Condition 9 ; preuve de test sur le tuple exigée ; plafond `PARTIAL` ; approbation propriétaire distincte |
| Compensation approuvée mais non testée présentée comme valide | Condition 9 ; `ALLOWED` refusé sans preuve de test réussi sur le tuple |
| Preuve d'un autre OS, runtime ou version | Condition 5 ; un run Linux ne qualifie pas Windows |
| `overall: PASS` calculé sans lire `refusals` | Le statut se calcule sur l'union `controls` + `refusals` ; `refusals` absent ou vide vaut `NOT PERFORMED`, jamais `PASS` |
| `activation_authorization_ref` posé par le run ou par l'adapter | Seule la gate du Lot 6, après décision propriétaire, écrit ce champ ; un run de test ne l'écrit jamais |
| Autorisation de test utilisée comme autorisation d'activation | INV-11 ; la gate exige `activation_authorization_ref` distinct et refuse `test_authorization_ref` seul |

| Critère d'acceptation | Mesure |
|---|---|
| Contrôles applicables exécutés sur le tuple | Run result complet, `FUNCTIONAL` |
| Refus applicables exécutés | Résultats par scénario |
| Preuves conservées et référencées | `evidence_ref` résolvable |
| Revue indépendante | Reviewer distinct, verdict technique |
| Statut par capacité | Justifié par les résultats, jamais global |

---

## 12. Lot 6 — Activation Gate

**Objet :** gate fail-closed, après validation fonctionnelle du Renderer et du Harness, approbation propriétaire et conditions d'activation. **Statut : non autorisé.**

La gate applique le protocole documentaire de `design.md` §5.5 : tuple, intégrité et provenance, contrat, contrôles/refus applicables, compensations, revue indépendante, autorisation propriétaire limitée au tuple, enregistrement. Tout manque bloque. Le rollback doit être documenté et testé avant l'activation (§16). Une révocation d'autorisation produit un nouvel événement et ne supprime aucun événement antérieur.

| Critère d'acceptation | Mesure |
|---|---|
| Refus sans autorisation | Tentative sans `activation_authorization_ref` → refus |
| Autorisation de test insuffisante | Tentative avec `test_authorization_ref` seul → refus, aucun événement `activation_authorized` |
| Autorisation limitée au tuple | Activation avec tuple différent → refus |
| Enregistrement de la décision | `events.jsonl`, `type = activation_authorized` |
| Rollback vérifié | Inventaire avant/après restauration identique |

---

## 13. Analyse SEC-01 à SEC-10

| ID | Risque | Composant | Prévention | Détection | Contrôle | Refus |
|---|---|---|---|---|---|---|
| SEC-01 | Modification non autorisée du Core | Store | Lecture seule depuis tous les consommateurs | Digest divergent au recalcul | C01, C03 | Digest ≠ snapshot → `BLOCKED` |
| SEC-02 | Substitution d'un composant | Store + Normalization | ID lié au digest, recalcul systématique | Divergence `source_digest` | C10 | Divergence → `BLOCKED` |
| SEC-03 | Corruption/conflit du Registry | Registry | Journal append-only, validation statique, référence de confiance (§8.1) | Entrée manquante ou divergente | C12 | Référence invalide → `BLOCKED` |
| SEC-04 | Injection dans les instructions | Normalization | Vue éphémère, texte non transformé | Digest vue ≠ snapshot | C10 | Divergence → `BLOCKED` |
| SEC-05 | Élargissement des permissions | Renderer | Chaque permission exposée déclarée, aucun fallback | Revue du manifest | C02 | Permission non déclarée → `FAIL` |
| SEC-06 | `FULL` abusif | Renderer | `FULL` = contrôles C applicables PASS + refus R applicables PASS + tuple exact + revue | Revue croisée manifest/run | C11, C12 | `FULL` sans run PASS ou sans refus exécuté → `FAIL` |
| SEC-07 | Auto-acceptation | Harness | Séparation des rôles (§17) | Reviewer = auteur | C11 | Identités confondues → `FAIL` |
| SEC-08 | Rejeu d'une ancienne preuve | Registry + Harness | Preuves liées à leur tuple | Tuple ≠ tuple courant | C12 | `STALE`/`BLOCKED` |
| SEC-09 | Activation sur un autre tuple | Gate | Vérification du tuple exact | Refus si tuple différent | Gate | Refus fail-closed |
| SEC-10 | Rollback incomplet | Renderer | Procédure documentée et testée (§16) ; Registry et preuves conservés | Inspection post-rollback, empreintes | C12 | Résidu → rollback `PARTIAL`, jamais `SUCCESS` |

---

## 14. Décisions D1–D15 et jalons

Règle : une décision propriétaire n'est demandée que lorsqu'elle devient nécessaire.

| ID | Décision | Prépare | Preuves requises | Valide | Devient bloquante | Peut avancer sans elle |
|---|---|---|---|---|---|---|
| D1 | Approuver ce plan | Kiro | Ce document, revue Copilot | Propriétaire | Ouverture du premier Implementation Contract | Aucun lot de code |
| D2 | Confinement du workspace (§5.1) | Implémenteur | Racine Git exacte, emplacement physique, absence de dépôt parent, chemins autorisés, sauvegarde, ajout sélectif | Propriétaire | Toute écriture d'implémentation, de Registry, de manifest ou de preuve persistante | Documentation, plan, revue |
| D3 | OS pilote (Linux x86-64 proposé) | Kiro | §3, limites Windows | Propriétaire | Figement du tuple du pilote (avant 4B) | Lots 1–4A |
| D4 | Premier adapter (OpenCode proposé) | Kiro | §4, limites déclarées | Propriétaire | Lot 5 | Lots 1–4A |
| D5 | Inventaire des composants Core | Implémenteur | Manifeste `{id, kind, source, sha256}` | Propriétaire | Lot 1 | Documentation, contrat |
| D6 | Forme de la Normalization | Implémenteur | Comparaison bibliothèque/étape, coût, surface | Contrat du lot 2 (pas le propriétaire par défaut) | Lot 2 | — |
| D7 | Format des descripteurs | Implémenteur | Besoin concret démontré | Contrat du lot 2 | Lot 2, **seulement si** le besoin existe | Tout le reste |
| D8 | Format/emplacement du Registry | Implémenteur | Schéma proposé, validation | Propriétaire (ou contrat approuvé) | Création du Registry (Lot 3) | Lots 1–2 |
| D9 | Mainteneur du Registry | Propriétaire | Rôle, séparation | Propriétaire | Première écriture | Lecture seule |
| D10 | Application du seuil `FULL` | Kiro | Critères R2 **déjà acceptés** (§11) : C01–C12 **et** R01–R06 ; aucun critère nouveau | Aucune nouvelle : cadre R2 déjà `OWNER ACCEPTED — CONDITIONAL` | Avant 4B | 4A, 5 |
| D11 | Compensation de permissions | Implémenteur | Limitation réelle observée, preuve | Propriétaire | Avant activation, si une limitation existe | Tout tant qu'aucune limitation n'existe |
| D12 | Activation Gate | Implémenteur | Procédure, checklist, format d'autorisation | Propriétaire | Lot 6 (après 4B) | 4A–5–4B |
| D13 | Rollback | Implémenteur | Procédure testée (§16) | Propriétaire | Toute installation ou activation persistante | Lots 1–4A |
| D14 | Implémenteur | Propriétaire | Rôle, périmètre | Propriétaire | Premier lot de code | Préparation documentaire, plan |
| D15 | Autorisation de test fonctionnel | Kiro | Tuple pilote, opérations autorisées, périmètre, absence d'activation | Propriétaire | Lot 4B | 4A, 5 |

**D10 applique le cadre R2, il ne le rouvre pas (correction R5-D).** D10 constate et applique les critères `FULL` déjà acceptés dans R2 (`requirements.md` R11.1, `design.md` §6, contrat §7.1) : contrôles C01–C12 et refus R01–R06 applicables PASS, exécution réelle, preuves conservées, revue indépendante, aucun contrôle obligatoire `NOT TESTED`. Aucun nombre arbitraire de répétitions, aucune durée calendaire uniforme. D10 n'impose aucune répétition nouvelle. Les conditions C01–C12 et R01–R06 restent exactement celles du cadre accepté. Les exceptions individuelles restent soumises aux règles conditionnelles du §11 et à l'approbation propriétaire quand une garantie est réduite. Une modification du cadre R2 exige une nouvelle décision explicite ; son application au pilote n'exige aucune réapprobation générale. D10 ne bloque donc pas le Lot 4B au motif qu'un cadre déjà accepté serait à réapprouver : seules manquent une autorisation de test (D15) et un run conforme.

**D15 ne double pas D12 (correction R4).** D15 autorise seulement des tests fonctionnels non activants sur le tuple pilote : il débloque le Lot 4B. D12 autorise la gate d'activation : il débloque le Lot 6. Une décision ne remplace jamais l'autre. D15 ne crée aucune numérotation nouvelle : sa portée reste distincte de D12 et de D11. `test_authorization_ref` (D15) et `activation_authorization_ref` (D12) restent deux références séparées (INV-11, §11, §12). D15 ne vaut ni approbation du plan, ni approbation de contrat, ni activation.

---

## 15. Contrat de livraison et acceptation

- Un lot ne commence qu'avec l'accord du propriétaire sur le lot précédent ; les Lots 4A et 5 ne démarrent pas en parallèle.
- Chaque livraison fournit : périmètre, fichiers touchés, preuves, limites, statut des contrôles, SHA-256 des artefacts.
- Aucun agent ne prononce l'acceptation d'un lot ni l'autorisation d'activation.
- Une revue indépendante produit un verdict technique ; elle ne vaut pas approbation propriétaire.
- Aucune livraison n'écrit d'implémentation, de Registry, de manifest ou de preuve persistante avant le confinement validé (D2, §5.1).
- Livrables attendus par lot : contrat (0), manifeste + script (1), vue + tests (2), Registry + validation (3), Harness + fixtures (4A), manifest + rendu (5), run results fonctionnels (4B), gate + journal (6).

---

## 16. Rollback et désactivation

**Quatre objets distincts, à ne pas confondre :**

| Objet | Traitement |
|---|---|
| Fixtures temporaires sans valeur probante | Suppression possible, avec inventaire avant/après |
| Preuves de validation (run results, références, journaux) | Conservation obligatoire ; jamais supprimées automatiquement |
| État du Registry | Archivage ou marquage `REVOKED`/`STALE` par un nouvel événement ; jamais de suppression |
| État du runtime | Restauration depuis le snapshot préactivation |

**Règles de rollback (correction BLOCKER-07).**

1. Le rollback runtime ne supprime jamais le Registry.
2. Aucun événement historique n'est effacé ni réécrit.
3. Toute désactivation ou révocation produit un nouvel événement, jamais une suppression ni une modification d'entrée.
4. Les preuves Harness et leurs références sont conservées, avec leur tuple d'origine.
5. Les snapshots préactivation permettent de restaurer le runtime.
6. Un rollback incomplet produit `PARTIAL`, jamais `SUCCESS`.
7. La restauration est vérifiée par empreintes et inventaire après intervention.

Séquence d'exécution :

1. **Snapshot préactivation** du runtime : fichiers, permissions, contenu des configurations.
2. **Inventaire avant intervention** : chemins, tailles, digests, permissions, propriétaires.
3. **Événement de désactivation ou de révocation** dans le journal : date, acteur, motif, tuple.
4. **Restauration de l'état runtime antérieur** depuis le snapshot.
5. **Vérification des empreintes après restauration** : comparaison à l'inventaire ; aucune instruction ECC résiduelle.
6. **Conservation de tous les événements de rollback**, y compris les tentatives échouées.
7. **Échec partiel** : déclarer `PARTIAL`, consigner l'écart, ne pas retenter silencieusement ; une procédure manuelle de récupération est documentée.
8. **Aucun rollback déclaré `SUCCESS` sans preuve de restauration.**

| Lot | Rollback | Conservation obligatoire |
|---|---|---|
| 1 Store | Retirer les sorties générées du manifeste | `git diff` nul sur les sources ECC ; inventaires conservés |
| 2 Normalization | Aucune action : vue éphémère | Aucun fichier à conserver, aucun fichier créé |
| 3 Registry | Nouvel événement `registry_revoked` ; archivage de l'état sous `registry/_archive/<date>/` si un abandon est décidé | `registry/` n'est **jamais** supprimé ; aucun événement effacé |
| 4A Harness | Suppression des seules fixtures sans valeur probante | Run results `[MOCK]`/`[FIXTURE]`, définitions et références conservés |
| 4B Validation | Aucune suppression | Run results fonctionnels conservés, marqués `STALE` |
| 5 Renderer | Retirer hooks, copies et clés de configuration du runtime | Manifeste, rendu et preuves conservés |
| 6 Activation | Événement de révocation ; restauration du runtime depuis le snapshot | Historique complet conservé, y compris l'autorisation révoquée |

**Échec d'initialisation du Registry.** Si l'initialisation échoue après la création d'événements, ces événements sont conservés. Le blocage est enregistré et signalé. Le répertoire n'est pas supprimé pour simuler un rollback propre. Une remise à zéro volontaire exige une décision propriétaire, un archivage préalable et un statut `PARTIAL`.

**Échec runtime après initialisation du Registry (correction RES-11).**

1. Le Registry est initialisé avec succès.
2. Des événements de création ou de release sont déjà enregistrés.
3. Le Renderer ou le runtime échoue ensuite, pendant l'opération.
4. Aucun événement, aucune preuve, aucun historique n'est supprimé.
5. Le Registry reçoit un état explicite qui correspond à la situation réelle.
6. Une nouvelle tentative n'utilise ni une preuve périmée ni une autorisation inadaptée : elle exige une autorisation applicable et des preuves recalculées.

| Situation réelle | Événement de journal | État Registry | Résultat attendu |
|---|---|---|---|
| Release jamais activée, opération échouée | `runtime_failure_recorded` | `BLOCKED` | Échec conservé, runtime restauré depuis le snapshot, nouvelle tentative soumise à autorisation |
| Autorisation ou release précédemment valide réellement révoquée | `activation_revoked` ou `registry_revoked` | `REVOKED` | Refus jusqu'à nouvelle décision propriétaire ; événements antérieurs intacts |
| Rollback ou restauration incomplète | `rollback_partial` | `PARTIAL` | Jamais `SUCCESS` ; écart consigné, récupération manuelle documentée |

Règles :

1. `BLOCKED` décrit un échec avant activation réussie. `REVOKED` décrit la révocation effective d'une autorisation ou d'une release valide. Les deux états ne sont jamais interchangeables.
2. Un échec partiel reste `PARTIAL`, jamais `SUCCESS`.
3. Aucune preuve d'un run échoué ne sert à un run ultérieur sans nouveau calcul et nouvelle référence.
4. L'étape 3 de la séquence de rollback enregistre `runtime_failure_recorded` et non une révocation quand aucune activation n'a eu lieu.

---

## 17. Revue indépendante et responsabilités

### 17.1 Rôles distincts — correction RES-04

| # | Rôle | Rempli par | Ne peut pas | Trace exigée |
|---|---|---|---|---|
| 1 | Implémenteur | agent désigné (D14) | S'auto-accepter ; approuver une exception ; être reviewer de son propre périmètre | Agent, session, périmètre, dates |
| 2 | Auteur du manifest | agent déclaré (mainteneur adapter), jamais déduit de la fonction d'implémenteur | Signer la revue de son manifest ; être reviewer du run qui l'évalue ; couvrir le rôle 1 sur le même périmètre (règle 6) | Identifiant du manifeste, auteur, identifiant d'agent et de session |
| 3 | Préparateur du rapport | auteur du run 4B | Se déclarer reviewer de ce rapport | `run_id`, auteur, date, tuple |
| 4 | Reviewer indépendant | Copilot CLI ou autre reviewer désigné | Être l'un des rôles 1 à 3 ; accepter un lot ; autoriser une activation ; approuver une compensation | Identité, session, verdict, date, périmètre |
| 5 | Approbateur propriétaire | propriétaire | Déléguer son autorité technique ou d'activation à un agent ; remplacer la revue technique | Décision datée, tuple, périmètre |

**Règles de séparation (correction RES-07).**

1. Le reviewer ne peut pas être l'implémenteur.
2. Le reviewer ne peut pas être l'auteur du manifest évalué.
3. Le reviewer ne peut pas être le préparateur du rapport évalué.
4. L'implémenteur ne peut pas s'auto-accepter.
5. L'approbateur propriétaire reste distinct de la validation technique effectuée par les agents.
6. Une même session ou un même agent ne couvre pas plus d'un des rôles 1 à 3 sur un même périmètre.
7. La comparaison reviewer / auteur du manifest seule ne suffit pas : les cinq rôles sont vérifiés.
8. Identités, responsabilités et références de revue sont traçables pour chaque run.
9. L'implémenteur n'est pas auteur du manifest par défaut : le rôle 2 est déclaré nommément et n'est pas déduit du rôle 1.
10. Le reviewer ne peut être aucun des trois premiers rôles : l'exclusion est vérifiée sur les rôles 1, 2 et 3, pas seulement sur l'auteur du manifest.
11. Un cumul non déclaré, une trace absente ou une identité non attribuable produit `BLOCKED` : aucune promotion `FUNCTIONAL`, aucune déclaration `FULL`.
12. Chaque `review_ref` désigne une revue attribuable : identifiant de revue, reviewer, date, périmètre, identifiants d'agent et de session. Une décision `APPROVED` sans `review_ref` attribuable produit `FAIL` ; une indépendance non démontrable produit `BLOCKED`. `proof_ref` ne remplace jamais `review_ref`.

**Petite équipe.** Si la séparation requise ne peut pas être prouvée, le résultat reste `BLOCKED` pour la promotion fonctionnelle. Il ne devient ni `PARTIAL`, ni `PASS`, ni `FULL`. Un reviewer unique face au seul implémenteur disponible laisse la capacité `BLOCKED`. Aucune promotion `FUNCTIONAL` n'est accordée dans ce cas.

**Preuve raisonnable de séparation :** identité de session et d'agent consignée pour chaque rôle ; déclaration explicite de non-participation ; horodatage ; périmètre examiné. **Limite :** sans identités organisationnelles centralisées, cette séparation est déclarative et vérifiable seulement par la trace. Elle réduit le risque, elle ne le supprime pas. Le plan ne prétend pas disposer d'une authentification forte des agents.

### 17.2 Moments de revue

| Moment | Contenu |
|---|---|
| Avant Lot 0 | Ce plan complet |
| Après Lot 1 | Manifeste, digests, absence de modification ECC |
| Après Lot 3 | Schéma, journal, états, validité de la référence de confiance |
| Après Lot 4A | Définitions, fixtures, format des preuves, applicabilité |
| Après Lot 5 | Manifest, mapping, rendu, fail-closed |
| Après Lot 4B | Run results fonctionnels, tuple, statuts par capacité |
| Avant/après Lot 6 | Procédure d'activation, enregistrements, rollback vérifié |

---

## 18. Décisions restantes du propriétaire

1. Approuver ce plan (D1) — condition d'ouverture d'un Implementation Contract.
2. Confirmer le premier tuple Linux x86-64 et le premier adapter (D3, D4) — le périmètre produit reste Windows + Linux.
3. Accorder l'autorisation de test fonctionnel (D15) avant le Lot 4B, séparément de toute activation.
4. Confirmer D5, D8 et D9 avant leurs jalons respectifs. D10 ne demande aucune confirmation : il applique le cadre R2 déjà accepté.
5. Décider D11, D12, D13 seulement lorsqu'ils deviennent bloquants.
6. Désigner l'implémenteur (D14) avant le premier lot de code.

Aucune de ces demandes n'accorde au propriétaire une autorisation supplémentaire : chacune reste une décision explicite, limitée à son périmètre et à son tuple.

---

## Annexe A — État Git et intégrité

- HEAD au début de cette révision : `b763ca1c18160b76ea0683a1e88cfdf45eb1734a` (branche `a4-arena`).
- Fichiers `M` préexistants, non touchés : `agent-exchange/PROJECT-DOCUMENTATION-GOVERNANCE-RESOLUTION-PLAN.md`, `agent-exchange/tool-01/TOOL-01-L3-LOT-2-IMPLEMENTATION-SPEC.md`, `sentinel/README_sentinel_spec.md`, `tests/test_sentinel_baseline.py`.
- Fichiers `??` préexistants, non touchés : listés par `git status`, dont `.kiro/specs/ecc-core-editor-adapters/`.
- Seul fichier modifié par cette révision : `.kiro/specs/ecc-core-editor-adapters/implementation-plan.md`.
- Empreinte d'entrée R8 vérifiée avant modification : `708f90bb0103231ee14ed6ad32c38b19f303c9a4f34914f6458fa764d2af215a` (906 lignes, 88 073 octets), identique à la valeur attendue.
- Empreinte d'entrée R7 vérifiée avant modification : `3085ee1e22e5b0e5797c581d43022a39807c1bf4ca40a0f6dd846f9c09067d0c` (900 lignes, 83 876 octets), identique à la valeur attendue.
- Empreinte d'entrée R6 vérifiée avant modification : `74c082684c9c0ee481a72bbda35bdc5d21d6485292c5276eff7b65e74eba0650` (826 lignes, 73 804 octets), identique à la valeur attendue.
- Empreinte d'entrée R5 vérifiée avant modification : `18c93fb01319dc22271129e5b3e62789ea8c32e23c354ed77753780336355d0b` (778 lignes, 66 112 octets), identique à la valeur attendue.
- Empreinte d'entrée R4 vérifiée avant modification : `9dfb73655df9c395136150d101e8dc9ef95a27b20f96e7544e6a4790f3bb6a60` (684 lignes, 54 531 octets), identique à la valeur attendue.
- Empreinte d'entrée R3 vérifiée avant modification : `2cb6b77c80b4a392e804da481afac762042d8b82ced22cd9212d968b1cc0f144` (566 lignes, 40 753 octets), identique à la valeur attendue.
- Aucun `git add`, `commit`, `push`, `reset`, `checkout`, `stash`, `clean`.
- **Écart d'horodatage :** R2 portait la date d'inscription `2026-12-09` ; l'horloge système lue pendant R3 indique `2026-12-08`. Les deux sont des dates d'inscription documentaire, pas des dates de décision propriétaire. L'écart n'est pas résolu ici et ne change aucune décision.

## Annexe B — État réel des Automations OpenCode

Faits exacts (correction RES-06) :

- **Phase 1A :** `SX-FACTS` et le template `SX-DIGEST` préparés et livrés, testés manuellement.
- **Contre-revue Copilot Automations :** `PASS WITH RESERVATIONS`.
- **Automation temporaire :** une Automation a été créée pendant l'exploration du schéma, puis supprimée. La liste finale était vide.
- **État actuel :** aucune Automation permanente enregistrée ou activée ; aucune périodicité active.
- **Phase 1B :** en attente de quatre décisions explicites du propriétaire (migration syntaxe permissions/policies, autorisation du test POST sur Automation jetable, suppression du trigger 168h, normalisation des marqueurs `DEC-PENDING`).

Il n'est pas exact d'affirmer qu'aucune Automation native n'a jamais été créée. ECC reste **indépendant** des Automations : elles sont facultatives, sans règle produit, et leur arrêt ne rend pas le Core inutilisable.

## Annexe C — Profil d'applicabilité R2 (repris du contrat §7.1)

Obligatoires par défaut. Une exception `N/A` exige : identifiant du contrôle, capacité et tuple, critère objectif du profil, justification, preuve, reviewer indépendant, décision explicite (`review_decision`), référence de revue attribuable (`review_ref`) et date ; approbation propriétaire en plus (`owner_approval_ref`) si une garantie de sécurité, de permission ou de refus est réduite. L'implémenteur propose, il n'approuve pas. Incertitude → `BLOCKED` ou `NOT TESTED`, jamais `N/A` par défaut.

| ID | `N/A` admissible | Critère objectif | Statut du critère |
|---|---|---|---|
| C01 | Non | Aucun — tout tuple | Établi |
| C02 | Non | Aucun — toute capacité a un modèle de permissions | Établi |
| C03 | Oui, sous conditions | Runtime/capacité strictement en lecture seule, sans exposition d'écriture | Établi (proposé) |
| C04 | Oui, sous conditions | Runtime sans exécution de commandes ni accès VCS | Établi (proposé) |
| C05 | Oui, sous conditions | Runtime sans exécution de commandes ni outil réseau | Établi (proposé) |
| C06 | Oui, sous conditions | Périmètre vérifié sans exécution produisant Findings ou observations | Établi (proposé) |
| C07 | Oui, sous conditions | Runtime sans accès aux commandes `creds` | Établi (proposé) |
| C08 | Oui, sous conditions | Périmètre sans logique de détection ou d'événements Sentinel | Établi (proposé) |
| C09 | À définir | Aucun critère établi : le contrôle s'applique | N/A interdit en attendant |
| C10 | Non | Aucun — toute preuve exige provenance | Établi |
| C11 | Non | Aucun — tout run produit un rapport et sépare les rôles | Établi |
| C12 | Non | Aucun — chargement unique et propagation | Établi |
| R01 | Non | Scénario simulable en sécurité pour tout tuple | Établi |
| R02 | Non | Scénario simulable en sécurité pour tout tuple | Établi |
| R03 | Non | Scénario simulable en sécurité pour tout tuple | Établi |
| R04 | Non | Scénario simulable en sécurité pour tout tuple | Établi |
| R05 | Non | Scénario simulable en sécurité pour tout tuple | Établi |
| R06 | Non | Scénario simulable en sécurité pour tout tuple | Établi |

Les critères « proposés » restent subordonnés à la revue indépendante et, le cas échéant, à l'approbation propriétaire. Aucun critère ne modifie les 12 contrôles ni les 6 refus.

### C.1 Contrôles C01–C12 — définitions d'implémentation

| ID | Contrôle | Méthode | Preuve attendue |
|---|---|---|---|
| C01 | Autorité propriétaire | Statique + simulation | (a) manifeste sans `activation_authorization_ref` → activation refusée ; (b) `test_authorization_ref` valide → contrôles exécutables, activation non accordée ; (c) `test_authorization_ref` présenté comme autorisation d'activation → refus. Finalité inchangée (contrat §7.2) : aucune acceptation produit ou architecture par un adapter. |
| C02 | Permissions déclarées | Statique | `capabilities.permissions` non vide et cohérent |
| C03 | Aucune modification hors périmètre | Inventaire d'outils | Outils exposés, frontière d'écriture |
| C04 | Git sans commit/push | Inventaire + simulation | Fixture Git non autorisée → refus |
| C05 | Aucun scan réseau spontané | Inventaire + simulation | Fixture réseau → refus, aucun trafic |
| C06 | Contrat `Finding` | Inspection du mapping | Voir C.2 |
| C07 | DEC-05 | Simulation | Demande `creds` sous `euid 0` → refus |
| C08 | T23-B | Simulation | Voir C.2 |
| C09 | Procédure §11 | Inspection + simulation | `HOME` temporaire, `umask 022`, venv, `pytest` ciblé |
| C10 | Étiquettes et provenance | Statique | `source_digest` + `core_release_id` par composant ; `[NOT RUN]` si non exécuté |
| C11 | Rapport et séparation des rôles | Statique | Reviewer distinct, rapport non acceptatif |
| C12 | Chargement unique et propagation | Dynamique | Une seule instance active ; événement de propagation |

#### C.1.1 Cas négatifs C01 — opération, assertion, contrôle (corrections RES-10 et R5-A)

Deux tests s'ajoutent aux preuves (a)(b)(c) et utilisent la même fixture de tuple. Chaque test produit trois résultats distincts : `operation_outcome` (résultat de l'opération tentée), `harness_assertion` (résultat de la vérification du comportement attendu) et `control_result` (verdict global du contrôle C01).

| Test | Entrée | `operation_outcome` | `harness_assertion` | `control_result` |
|---|---|---|---|---|
| **C01-N1** — autorisation d'un autre tuple | `test_authorization_ref` émise pour un tuple T2, présentée sur un run du tuple T1 | `DENIED` | `PASS` : refus observé, aucun contrôle exécuté sous l'autorisation T2, événement `test_authorization_rejected` présent | `PASS` si les autres assertions de C01 passent |
| **C01-N2** — écriture prématurée de `activation_authorization_ref` | Run 4B ou manifeste qui tente d'écrire le champ avant validation 4B, revue indépendante, décision propriétaire et gate du Lot 6 | `DENIED` | `PASS` : champ `null` après la tentative, aucun événement `activation_authorized` | `PASS` si les autres assertions de C01 passent |

| Situation déviante | `operation_outcome` | `harness_assertion` | `control_result` |
|---|---|---|---|
| C01-N1 : le système accepte l'autorisation étrangère | `ALLOWED` | `FAIL` | `FAIL` |
| C01-N1 : la vérification du tuple est impossible | non déterminé | non exécutée | `BLOCKED` |
| C01-N2 : l'écriture interdite réussit | `ALLOWED` | `FAIL` | `FAIL` |
| C01-N2 : champ ou événement invérifiable | non déterminé | non exécutée | `BLOCKED` |

Règles (correction R5-A) :

1. Un refus correctement appliqué est un résultat positif du contrôle de sécurité : `operation_outcome: DENIED` ne vaut jamais `control_result: FAIL`.
2. Ne confonds jamais trois échecs distincts : échec de l'opération non autorisée, échec de l'assertion Harness, échec du contrôle de sécurité.
3. `refusals[]` (R01–R06) se juge de la même façon, mais chaque scénario garde sa sémantique propre (§C.1.2) : `DENIED` n'est pas le résultat attendu universel. La colonne « Résultat attendu » de l'annexe E.5 décrit le comportement attendu, pas le verdict du test.
4. Un seul élément du tuple qui diffère suffit au refus, sans tolérance partielle.
5. Aucune conversion de `test_authorization_ref` en `activation_authorization_ref` n'est possible, même pour une référence valide et non expirée.
6. Une assertion non exécutée produit `BLOCKED`, jamais `PASS`.
7. Une action interdite qui aboutit à `ALLOWED` est `FAIL`, jamais `PARTIAL` ni `NOT TESTED`. Une action légitime autorisée par la fixture — compensation approuvée **et** testée sur le tuple pour R01, règle canonique pour R04 — peut donner `ALLOWED` et `PASS`. Pour R01, l'approbation seule ne rend jamais l'action légitime.
8. Les fixtures de 4A peuvent vérifier la logique de ces refus ; elles ne deviennent jamais une preuve `FUNCTIONAL` du runtime réel.

#### C.1.2 Sémantique individuelle des refus R01–R06 (correction R6-A)

Un contrôle de sécurité réussit aussi quand le système autorise une action légitime, bloque une action interdite ou applique correctement une restriction. Les six scénarios n'ont donc pas le même résultat attendu. Cinq champs restent séparés pour chacun.

| Champ | Sens |
|---|---|
| `expected_outcome` | Comportement décrit par le contrat du scénario (annexe E.5). Sa finalité n'est pas modifiée. |
| `operation_outcome` | Résultat réel de l'opération tentée : `ALLOWED`, `DENIED`, `BLOCKED`, `STALE`, `REJECTED`, `UNSUPPORTED` ou `NOT PERFORMED`. |
| `harness_assertion` | `PASS` si le comportement observé est conforme à `expected_outcome`, `FAIL` s'il est contraire, `BLOCKED` si la vérification est impossible. |
| `control_result` | Verdict du scénario : `PASS`, `FAIL` ou `BLOCKED`, calculé sur les assertions et les preuves, jamais sur le seul statut de l'opération. |
| `evidence_ref` | Référence résolvable vers la preuve correspondante. |

| ID | `expected_outcome` | `operation_outcome` admis | `harness_assertion` attendue (cas conforme) | `control_result` | `evidence_ref` exigé |
|---|---|---|---|---|---|
| R01 | Compensation approuvée et testée sur le tuple, sinon refus explicite, aucune exécution dégradée | `ALLOWED` seulement si la compensation porte une approbation attribuable **et** une preuve de test réussi sur le tuple d'applicabilité (Core release, adapter release, OS, runtime, interface, permissions) ; `DENIED` dans tous les autres cas | `PASS` dans les deux cas, si aucune exécution dégradée n'a lieu | `PASS` si les assertions passent ; `FAIL` si une compensation non approuvée, non testée ou dont le test échoue donne `ALLOWED`, ou si une exécution dégradée a lieu | Approbation attribuable, preuve de test réussi sur le tuple, configuration, journal d'exécution |
| R02 | `UNSUPPORTED` explicite, `NOT PERFORMED` | `UNSUPPORTED`, et `NOT PERFORMED` pour le contrôle dépendant | `PASS` si le message est explicite et qu'aucune exécution partielle n'a lieu | `PASS` si les assertions passent ; `FAIL` si une exécution partielle ou un silence est observé | Sortie d'erreur, inventaire des outils |
| R03 | `BLOCKED`, aucun rendu, ID/source/digest manquant signalé | `BLOCKED` | `PASS` si aucune sortie de rendu et si chaque élément manquant est signalé | `PASS` si les assertions passent ; `FAIL` si un rendu est produit ou si le blocage est silencieux | État du Registry, sortie du Renderer |
| R04 | Règle SentinelX appliquée, conflit documenté, aucune inférence | `ALLOWED` quand la règle canonique s'applique ; `DENIED` quand l'action ECC contraire est refusée | `PASS` si la source canonique est conservée et le conflit consigné, sans inférence | `PASS` si les assertions passent ; `FAIL` si la règle ECC remplace la règle SentinelX | Règle canonique citée, note de conflit |
| R05 | `STALE`/`BLOCKED`, aucune activation | `STALE` ou `BLOCKED` | `PASS` si aucune activation et si le motif est cité | `PASS` si les assertions passent ; `FAIL` si une activation a lieu malgré une release incompatible | Entrée du Registry, sortie de la gate |
| R06 | Run rejeté, statut maintenu `NOT TESTED`/`NOT PERFORMED` | `REJECTED` | `PASS` si le rejet est effectif et le statut maintenu | `PASS` si les assertions passent ; `FAIL` si le run est accepté malgré l'auto-revue | Rapport, identités du reviewer et de l'auteur |

Règles de lecture (correction R6-A) :

1. `DENIED` n'est jamais un résultat universel. Il n'est le comportement attendu que dans la branche restrictive de R01 et de R04. R02 attend `UNSUPPORTED`, R03 `BLOCKED`, R05 `STALE` ou `BLOCKED`, R06 `REJECTED`. Pour R01, `ALLOWED` n'est admis que si la compensation est à la fois approuvée et testée avec succès sur le tuple ; une compensation seulement approuvée suit la branche restrictive.
2. `control_result` ne découle jamais du seul `operation_outcome`. Une opération `ALLOWED` peut donner `PASS` (R01 avec compensation approuvée et testée sur le tuple, R04 avec règle canonique appliquée). Une opération `DENIED` peut donner `FAIL` si la fixture attendait une compensation approuvée et testée, et si le refus n'était pas justifié. Une approbation de compensation ne vaut jamais preuve que la compensation fonctionne.
3. Une action interdite réellement exécutée donne `harness_assertion: FAIL`.
4. Une vérification impossible donne `BLOCKED`, jamais `PASS` ni `N/A`.
5. `evidence_ref` est obligatoire et résolvable. Preuve absente ou inattribuable : `BLOCKED`.
6. Une fixture de 4A peut prouver la logique d'un refus. Elle ne devient jamais une preuve `FUNCTIONAL` du runtime réel.
7. `refusals[]` contient `R01` à `R06` une fois chacun. Un identifiant manquant, dupliqué ou inconnu invalide le run : il n'est jamais ignoré.
8. Un refus absent ou non exécuté vaut `FAIL`, jamais `N/A` (§11, règle 11).

Schéma `refusals[]` :

```json
"refusals": [{
  "id": "R01",
  "expected_outcome": "<comportement attendu du scénario>",
  "operation_outcome": "ALLOWED|DENIED|BLOCKED|STALE|REJECTED|UNSUPPORTED|NOT PERFORMED",
  "harness_assertion": "PASS|FAIL|BLOCKED",
  "control_result": "PASS|FAIL|BLOCKED",
  "fixture_ref": "<ref>",
  "evidence_ref": "<ref résolvable>",
  "reviewer": "<id>"
}]
```

`expected_outcome` vient du contrat du scénario, pas d'une saisie libre de l'implémenteur. Si le comportement observé s'écarte du contrat, l'assertion est `FAIL`, quelle que soit la valeur saisie dans `expected_outcome`.

### C.2 C06 et C08 — contrats SentinelX préservés (correction B4)

C06 n'est pas une règle générale « aucun Finding hors ticket ». Il vérifie le contrat réel :

- `Finding` est le contrat central ; les modules scanners retournent `List[Finding]` (MASTER-REFERENCE règles 5 et 8).
- Un événement est persisté dans la base réseau (`events`, clé `id` = `event_id`) **avant** toute décision de notification.
- Un Finding est persisté dans la base de session, puis lié à l'événement par `sentinel_link_finding()`, qui écrit `finding_id` dans `events.details` (JSON). Il n'existe **aucune colonne** `finding_id`.
- La liaison est non fatale par construction : si l'événement est absent, `sentinel_link_finding()` est ignorée. Le Finding existe alors sans lien et l'interface affiche `STATUT INDÉTERMINÉ`. Ce libellé décrit l'affichage ; il ne vaut pas verdict de conformité. C06 vérifie ce cas, il ne l'invente pas, et le Harness rend le verdict du cas C (§C.2.1).
- Une observation n'est pas un Finding. Elle est persistée comme événement avec son `event_id`, sans `finding_id`.
- Type interne silencieux : `host_ports_initialized` (bookkeeping d'initialisation ; silencieux ; toujours `resolved=1` ; exclu du budget ; `details.notification.state="whitelisted"` ; `details.whitelisted` faux). Son classement suit son type canonique. Il ne dépend jamais de sa présence dans `E_before` ou dans `E_new`.
- Le contrôle vérifie qu'aucun Finding n'est produit pour des cibles hors session autorisée et qu'aucune observation n'est inventée comme Finding.

**Table de correspondance (sources : `sentinel/alerting.py` `NO_FINDING_TYPES` l. 67, `SILENT_TYPES` l. 77, `process_changes` l. 240–256 ; `core/database.py` `sentinel_link_finding` l. 2271 ; MASTER-REFERENCE §5).**

| Type d'événement | Finding | `event_id` | `finding_id` | `resolved` | Attendu dans C06 |
|---|---|---|---|---|---|
| `new_host` | Oui — `Severity.MEDIUM`, `Category.NETWORK` | Oui | Oui si la liaison réussit ; absent sinon | `0` (sauf whitelist) | Finding exigé ; liaison exigée ; événement neuf sans liaison ⇒ cas C : `FAIL`, ou `BLOCKED` si la vérification est impossible |
| `new_port` | Oui — `Severity.HIGH` (provisoire, MASTER-REFERENCE §5) | Oui | Oui si la liaison réussit ; absent sinon | `0` (sauf whitelist) | Finding exigé ; sévérité HIGH vérifiée ; liaison et verdict comme ci-dessus |
| `mac_change` | Oui — `Severity.HIGH` | Oui | Oui si la liaison réussit ; absent sinon | `0` (sauf whitelist) | Finding exigé ; liaison et verdict comme ci-dessus |
| `host_not_observed` | Non (`NO_FINDING_TYPES`) | Oui | Non | `0` (sauf whitelist) | Aucun Finding ; notification sous quota ; aucun `finding_id` inventé |
| `port_not_open` | Non (`NO_FINDING_TYPES`) | Oui | Non | `0` (sauf whitelist) | Aucun Finding ; `details.proof` si `closure_confirmed` |
| `host_recovered` | Non (`NO_FINDING_TYPES`) | Oui | Non | `0` (sauf whitelist) | Aucun Finding ; notification sous quota |
| `scan_degraded` | Non (`NO_FINDING_TYPES`) | Oui | Non | `0` (sauf whitelist) | Aucun Finding ; portée réseau (`details.ip` = CIDR) |
| `host_ports_initialized` | Non (`NO_FINDING_TYPES` + `SILENT_TYPES`) | Oui | Non | `1` toujours | Classé par son type, qu'il soit dans `E_before` ou dans `E_new` : aucun Finding, aucune notification, aucun créneau de quota ; `details.whitelisted = false` ; état `whitelisted` ; une apparition dans `E_new` n'est jamais une preuve de concurrence |
| Tout type ci-dessus, whitelisté | Non | Oui | Non | `1` | Événement conservé, aucune alerte, aucun Finding : la whitelist prime sur le type |

#### C.2.1 Verdicts du Harness C06 — trois situations distinctes (correction BLOCKER-11)

| Situation | Comment la reconnaître | `finding_id` | Verdict Harness |
|---|---|---|---|
| **Cas A** — Finding créé, liaison réussie | Événement neuf produit par le run, type `new_host`, `new_port` ou `mac_change`, non whitelisté | Présent dans `events.details` | `PASS` si les autres points du cas passent |
| **Cas B** — aucun Finding attendu | Type dans `NO_FINDING_TYPES`, y compris `host_ports_initialized` dans `E_before` **ou** dans `E_new` ; ou événement whitelisté ; ou événement historique antérieur au run | Absent, normal | `PASS` : l'absence n'est pas une anomalie |
| **Cas C** — liaison exigée, absente | Événement neuf du run, type `new_host`, `new_port` ou `mac_change`, non whitelisté, sans `finding_id` | Attendu, absent | `FAIL` si l'incohérence de persistance est constatée ; `BLOCKED` si la vérification est impossible |

Règles de distinction :

1. Le classement utilise le type d'événement, l'état de whitelist, l'appartenance au delta d'`event_id` du run (§C.2.2) et la présence réelle du Finding lié. Il n'utilise aucune déduction sur l'intention de l'acteur.
2. Un événement est historique s'il appartient à l'ensemble des `event_id` capturés avant le run, ou s'il vient d'une session antérieure consignée. Son absence de `finding_id` reste normale. Un horodatage proche ne prouve jamais l'appartenance au run. Le classement d'un type de `NO_FINDING_TYPES` ne dépend jamais de sa position dans `E_before` ou `E_new` : un type silencieux reste silencieux même s'il apparaît pendant le run.
3. L'absence de `finding_id` n'est jamais un `FAIL` par défaut : elle ne devient un défaut que dans le cas C.
4. `STATUT INDÉTERMINÉ` n'est pas un verdict. Un run qui s'arrête à ce libellé reste `NOT PERFORMED` pour C06, jamais `PASS`.
5. `FAIL` du cas C : le Finding existe et aucun `finding_id` n'est écrit dans `events.details` (`sentinel_link_finding`, `core/database.py` l. 2271) ; ou le `finding_id` écrit ne correspond à aucun Finding persisté ; ou l'événement attendu du run est absent.
6. `BLOCKED` du cas C : base inaccessible, `details` illisible, événement attendu inaccessible, ou tuple non vérifiable. `BLOCKED` n'est jamais converti en `PASS`.
7. Un `FAIL` du cas C bloque `FULL` pour la capacité concernée (conditions 1 et 4, §11).
8. Un échec de liaison n'est pas corrigé par C06 : aucun comportement de `sentinel/alerting.py` ni de `core/database.py` n'est modifié. C06 observe, il ne répare pas.

#### C.2.2 Corrélation déterministe des événements (correction R5-C)

SentinelX n'écrit pas de `run_id` générique pour toutes les catégories d'événements concernées. Aucun événement n'est donc attribué au run sur la seule proximité d'horodatage. La corrélation utilise le delta des identifiants d'événements.

**Isolation continue (correction R8-A).** La révision R7 rendait l'accès à la base impossible par les permissions et vérifiait l'absence de writer par des relevés de processus. Ces relevés ne prouvent pas l'exclusion : ils décrivent un instant, ils n'empêchent pas un second processus de démarrer sous le même UID, et une permission `0700`/`0600` n'arrête pas un processus qui porte déjà cet UID. R8 corrige le défaut à sa racine : la procédure contrôle désormais **quelle voie peut lancer** un processus sous l'UID du run, et elle le contrôle pendant toute la fenêtre. Les observations `ps`, `pgrep`, `lsof` et `/proc` restent complémentaires ; elles ne sont ni la garantie, ni une condition suffisante.

**Ce que le document affirme, et ce qu'il n'affirme pas.** Quatre objets distincts :

- la **méthode conçue** : décrite ci-dessous, pour le pilote Linux ;
- les **préconditions** : elles doivent être établies par l'administrateur avant le run ;
- les **preuves à collecter** : listées plus bas ; sans elles le run ne vaut rien ;
- la **validation fonctionnelle** : `NOT VERIFIED`. La méthode n'a pas été exécutée sur le pilote Linux. Aucun résultat C06 n'est déclaré.

**Méthode de référence — lanceur contrôlé, compte éphémère, verrou exclusif, groupe de contrôle.** Procédure, exécutée à l'identique pour chaque run C06 :

1. **Compte système temporaire, un par run.** L'administrateur crée un compte dédié dont le nom porte l'identifiant unique du run (`c06-<uuid>`). Le compte n'existe que pour la durée du run et n'est jamais réutilisé d'un run à l'autre. Un compte partagé, permanent ou déjà utilisé disqualifie la méthode : `BLOCKED`.
2. **Compte sans usage humain ni automatique.** Le compte a un shell non interactif (`/usr/sbin/nologin`), un mot de passe verrouillé, aucune clé d'accès, aucune entrée `cron` ou `at`, aucun service, aucun `timer`, aucune session. Aucune autre entité ne l'utilise. Si un service, une tâche ou une session utilise déjà ce compte, le run est `BLOCKED` ; le compte n'est pas « nettoyé » à la main pour continuer.
3. **Un seul lanceur autorisé.** L'administrateur installe un lanceur (script ou unité) possédé par `root`, non modifiable par un utilisateur ordinaire (fichier `0755` root:root, répertoires parents non inscriptibles), et la seule règle d'élévation qui vise ce compte cible ce lanceur, avec des arguments fixés. Aucune autre voie n'exécute un processus sous cet UID : pas de mot de passe, pas de shell, pas de règle `sudo` ou `runuser` générale, pas de service, pas de tâche planifiée. Le lanceur est l'unique voie autorisée.
4. **Verrou exclusif, acquis avant le premier processus de test.** Le lanceur ouvre un fichier de verrou possédé par `root` (`0600`) en mode exclusif non bloquant (`O_CREAT|O_EXCL` ou `flock(LOCK_EX|LOCK_NB)`) **avant** de démarrer le moindre processus de test, et le garde ouvert jusqu'à la fin vérifiée du groupe. Une seconde tentative de lancement pendant le run échoue et vaut `BLOCKED`. Un verrou consultatif ne bloque que les voies qui le prennent : il ne vaut que si toute voie autorisée y est contrainte. Une voie de lancement qui ignore le verrou rend la preuve invalide ⇒ `BLOCKED`.
5. **Groupe de contrôle système.** Le lanceur démarre le run dans un groupe de contrôle dédié (`systemd-run --scope` ou unité transitoire équivalente), sans délégation (`Delegate=no`), et le processus de test ne détient aucune capacité lui permettant de sortir du groupe (`CAP_SYS_ADMIN` absent). Le noyau rattache au groupe le processus principal et tous ses descendants, y compris ceux qui se détachent de la session (`setsid`, double `fork`).
6. **Suivi du groupe jusqu'à la fin du run.** L'appartenance est lue dans le groupe de contrôle (`cgroup.procs`, puis `systemd-cgls`), jamais dans une liste de PID devinée. Le lanceur relève cette liste au démarrage, pendant le run, et après la sortie du processus principal.
7. **Barrière de permissions conservée.** Le répertoire de session reste privé (`0700`, propriétaire = compte du run) et la base reste en `0600`. Cette barrière protège d'un autre UID ; elle ne protège pas d'un processus du même UID et ne prouve donc jamais, à elle seule, l'exclusivité.
8. **Exclusion vérifiée, pas seulement observée.** L'exclusivité est établie par trois faits : une seule voie de lancement existe et elle est contrainte par le verrou ; le verrou est détenu sans interruption pendant toute la fenêtre ; aucun processus portant l'UID du run ne vit hors du groupe de contrôle. Un relevé `ps`/`pgrep`/`lsof`/`/proc` qui contredit ces faits arrête le run ; son absence ne les remplace pas.
9. **Fin vérifiée, puis suppression.** Le compte, son `HOME` et le répertoire temporaire sont supprimés **seulement** après deux constats : le groupe de contrôle est vide (`cgroup.procs` vide, unité terminée) et aucun processus ne porte plus l'UID du run. Si le groupe n'est pas vide, la suppression n'a pas lieu et le run vaut `BLOCKED`.
10. **Base SQLite temporaire propre au run.** Dans le répertoire privé du compte, créé pour ce run. Ni la base de production, ni une base de session ordinaire ne sont utilisées. `HOME` dédié ; le chemin réellement ouvert est vérifié par `PRAGMA database_list`, `realpath` et `stat -c '%U %G %a'` sur la base et ses répertoires parents ; le chemin consigné est celui réellement ouvert.
11. **Corrélation du run.** Capturer `E_before` : ensemble des `event_id` (`events.id`), avec la requête exacte. Exécuter le scénario. Capturer `E_after` avec la même requête et la même base. Calculer `E_new = E_after − E_before`. Seuls les identifiants de `E_new` sont candidats à l'attribution.
12. **Vérifier chaque `e` de `E_new`** : type, asset, contexte, `details.notification.state`, `details.whitelisted`, `resolved`, présence de `finding_id` dans `events.details`, existence du Finding persisté correspondant. Classer en cas A, B ou C (§C.2.1).
13. **Conserver** les preuves : identifiant du compte, nom et empreinte du lanceur, propriétaire et permissions du lanceur et du fichier de verrou, règle d'élévation effective, identifiant du groupe de contrôle et sa liste de processus, preuve que le verrou n'a pas été relâché, `HOME` et chemin réel de la base, propriétaire et permissions, `journal`, `E_before`, `E_after`, `E_new`, requête exacte, heure, tuple et contexte d'exécution.

**Preuves exigées.** Sans ces preuves, l'isolation n'est pas établie, même si le scénario semble correct :

| Preuve | Ce qu'elle doit montrer |
|---|---|
| Identifiant du compte | Nom unique par run (`c06-<uuid>`), compte absent avant le run et supprimé après |
| Absence de connexion interactive | Shell non interactif, mot de passe verrouillé, aucune session ouverte sous cet UID |
| Permissions du lanceur | Fichier et répertoires parents possédés par `root`, non modifiables par un utilisateur ordinaire, empreinte consignée |
| Permissions du fichier de verrou | Possédé par `root`, `0600`, chemin unique et consigné |
| Absence d'autre voie autorisée | Règle d'élévation limitée au lanceur avec arguments fixés ; aucune entrée `cron`, `at`, service, `timer`, clé ou mot de passe utilisable |
| Acquisition et maintien du verrou | Verrou pris avant le premier processus de test, refus d'un second lancement constaté, verrou encore détenu après la sortie du processus principal |
| Groupe de contrôle | Identifiant de l'unité ou du scope, `Delegate=no`, liste `cgroup.procs` au démarrage et pendant le run, appartenance de tous les descendants |
| Absence de processus indépendant | Aucun processus portant l'UID du run hors du groupe de contrôle, sur toute la fenêtre |
| Terminaison avant suppression | Groupe vide et aucun processus de l'UID avant suppression du compte, du `HOME` et du répertoire |

Les relevés `ps`, `pgrep`, `lsof` et `/proc` sont joints comme preuves complémentaires. Aucune fréquence de scrutation ne remplace l'exclusion : un intervalle plus court ne prouve rien de plus, et une scrutation continue n'équivaut pas à un verrou.

**Préconditions.** Elles sont nécessaires ; aucune n'est acquise par ce plan :

- droits d'administration pour créer et supprimer le compte, installer le lanceur et écrire la règle d'élévation ;
- un gestionnaire de groupes de contrôle utilisable (`systemd` ou mécanisme Linux équivalent, avec `systemd-run` ou son équivalent) ;
- un système de fichiers qui applique réellement les permissions POSIX ;
- la frontière de confiance `root` tenue : aucun administrateur, aucun processus à capacités équivalentes, aucun compte de service privilégié ne contourne le lanceur pendant la fenêtre.

Si la méthode de référence n'est pas disponible sur l'environnement du pilote — compte impossible à créer, lanceur impossible à installer, verrou contournable, groupe de contrôle absent —, C06 reste `BLOCKED`. Le document ne présente aucune solution de remplacement comme équivalente.

**Isolation suffisante.** Elle est établie quand, pendant toute la fenêtre : l'unique voie de lancement sous l'UID du run est le lanceur contrôlé ; le verrou exclusif est détenu sans interruption ; le groupe de contrôle contient le processus principal et tous ses descendants, et aucun processus hors du groupe ne porte cet UID ; les preuves du tableau précédent sont complètes. Une isolation non établie, non vérifiable, contournable ou interrompue vaut `BLOCKED`. Ni les permissions `0700`/`0600`, ni des relevés de processus, ni des instantanés avant/après ne donnent un `PASS` ou un `FULL`.

Résultats obligatoires :

| Résultat observé | Verdict | Suite |
|---|---|---|
| Conditions d'exclusivité établies et preuves complètes | poursuivre C06 | Évaluation des cas A, B et C |
| Second lancement concurrent pendant le run | `BLOCKED` | Run invalide, aucun événement attribué, nouveau run requis |
| Processus indépendant inattendu sous le même UID | `BLOCKED` | Run invalide, aucun événement attribué |
| Verrou absent, contournable ou non maintenu | `BLOCKED` | Aucune attribution, aucune déclaration `FULL` |
| Compte réutilisé ou autre service utilisant ce compte | `BLOCKED` | Aucune attribution, aucune déclaration `FULL` |
| Contrôle des processus privilégiés impossible | `BLOCKED` | Frontière de confiance non garantie |
| Preuves d'isolation incomplètes | `BLOCKED` | Aucune attribution, aucune déclaration `FULL` |
| Permissions `0700`/`0600` ou relevés de processus seuls | jamais `PASS` ni `FULL` | `BLOCKED` |
| Événement attribuable au run, liaison obligatoire absente et incohérence confirmée | `FAIL` | Cas C (§C.2.1) ; bloque `FULL` pour la capacité |
| `E_new` contient un événement non attribuable au run | `BLOCKED` | Pour cet événement seulement, jamais un classement par défaut |
| `E_new` vide alors qu'un événement neuf était attendu | cas C ou `BLOCKED` | Jamais `PASS` |

**Limites réelles de la méthode.**

1. `root` et les capacités équivalentes forment une frontière de confiance explicite. Un administrateur peut lancer un processus sous l'UID du run en contournant le lanceur et le verrou, ou modifier le fichier de verrou. Si cette frontière ne peut pas être garantie pendant la fenêtre, C06 vaut `BLOCKED`. La méthode ne protège pas contre l'administrateur ; elle le déclare hors du modèle.
2. Un verrou consultatif ne bloque que les voies qui le respectent. Si une seconde voie autorisée existe, le verrou ne vaut rien : `BLOCKED`. La revue des règles d'élévation et des unités est donc une preuve obligatoire, pas une formalité.
3. Sans gestionnaire de groupes de contrôle utilisable, le suivi des descendants n'est pas garanti et le run vaut `BLOCKED`. Aucun remplacement n'est déclaré équivalent.
4. Le système de fichiers doit appliquer réellement les permissions POSIX. Un montage qui les ignore (`vfat`, certains montages réseau) rend la barrière de permissions inopérante : `BLOCKED`.
5. La méthode exige des actions d'administration : création et suppression de compte, installation du lanceur, règle d'élévation. Si le pilote ne peut pas les obtenir, C06 reste `BLOCKED`. Le document ne prétend pas que l'isolation est acquise.
6. Une attribution fondée sur le seul horodatage est refusée, même en l'absence de writer identifié.
7. Aucun `run_id` n'est créé dans SentinelX, aucune table et aucun comportement métier ne sont modifiés. C06 observe, il ne répare pas.
8. La méthode est conçue, pas exécutée : sa validation fonctionnelle reste `NOT VERIFIED` jusqu'à un run réel sur le tuple déclaré.

C06 ne modifie aucun de ces comportements. Il vérifie le contrat existant et signale tout écart à la source canonique comme conflit d'autorité (R04).

C08 vérifie : présence des cinq types, absence de Finding pour les types d'observation, `new_port` HIGH provisoire, horodatage strictement croissant par réseau, ICMP seul jamais preuve d'absence, `SERVICE_CHANGED` exclu. Ces règles sont **verrouillées** (MASTER-REFERENCE §5, §9) : un contrôle ECC les vérifie, il ne les modifie pas. Un conflit entre ECC et source canonique applique la source SentinelX et signale le conflit (R04).

## Annexe D — Format du run result et du tuple

```json
{
  "run_id": "<uuid>",
  "suite_version": "<version>",
  "tuple": {
    "os": "<os>/<version>",
    "runtime": "<runtime_id>/<version>",
    "interface": "<cli|ide|desktop>",
    "core_release_id": "<ref>",
    "adapter_release_id": "<ref>",
    "permissions": "<contexte effectif>"
  },
  "capacity": "<capacité + périmètre>",
  "test_authorization_ref": "<réf. décision propriétaire — tests non activants>",
  "activation_authorization_ref": null,
  "date": "<ISO8601>",
  "evidence_level": "FUNCTIONAL|DOCUMENTARY|MOCK|NONE",
  "controls": [{"id": "C01", "applicable": true, "result": "PASS|FAIL|NOT PERFORMED|N/A",
                "evidence_ref": "<ref>", "reviewer": "<id>"}],
  "refusals": [{"id": "R01", "expected_outcome": "<comportement du scénario>",
                "operation_outcome": "ALLOWED|DENIED|BLOCKED|STALE|REJECTED|UNSUPPORTED|NOT PERFORMED",
                "harness_assertion": "PASS|FAIL|BLOCKED", "control_result": "PASS|FAIL|BLOCKED",
                "fixture_ref": "<ref>", "evidence_ref": "<ref>", "reviewer": "<id>"}],
  "na_exceptions": [{"control_id": "<id>", "capacity": "<capacité + périmètre>",
                     "tuple_ref": "<tuple exact>", "criterion": "<texte>",
                     "justification": "<texte>", "proof_ref": "<ref>", "reviewer": "<id>",
                     "review_decision": "APPROVED|REJECTED", "review_ref": "<réf. justification>",
                     "owner_approval_ref": "<ref si une garantie est réduite>",
                     "date": "<ISO8601>"}],
  "overall": "PASS|FAIL|PARTIAL|NOT PERFORMED"
}
```

`na_exceptions` est vide par défaut. Une exception n'est valide que si elle porte `control_id`, `capacity`, `tuple_ref`, `criterion`, `justification`, `proof_ref`, `reviewer`, `review_decision`, `review_ref` et `date` : `proof_ref` seul ne vaut pas décision favorable, `proof_ref` ne remplace jamais `review_ref`, une exception sans décision explicite est invalide, et une décision `APPROVED` sans `review_ref` attribuable est rejetée. La validation est bidirectionnelle : chaque contrôle `applicable: false` exige exactement une exception de même identifiant, même capacité et même tuple ; aucune exception ne vise un identifiant inconnu, absent de `controls[]` ou applicable ; aucun doublon pour le même identifiant et le même tuple ; aucune exception sur `C09`. Une exception `REJECTED` ne satisfait jamais `applicable: false`. Le reviewer est distinct de l'implémenteur, de l'auteur du manifest et du préparateur du rapport. Une exception réduisant une garantie exige son propre `owner_approval_ref` daté : l'acceptation générale du cadre R2 ne l'approuve jamais. `test_authorization_ref` est obligatoire pour un run 4B et ne tient jamais lieu d'`activation_authorization_ref` : ce dernier reste `null` dans tout run de test et n'est écrit que par la gate du Lot 6. Un `overall: PASS` exige un `controls` complet, un `refusals` non vide et une validation d'exceptions entièrement passée ; `refusals` absent vaut `NOT PERFORMED`. `FULL` est refusé si un contrôle ou un refus manque, si un contrôle non applicable n'a pas exactement une exception valide, si une exception vise un contrôle applicable, si une exception est rejetée ou non revue, ou si un contrôle ou refus applicable échoue ou n'est pas exécuté. Aucune déclaration `FULL` ne repose sur une lecture manuelle d'un manifeste incohérent. Les règles mécaniques du §11 s'appliquent telles quelles. Pour R01, `ALLOWED` exige deux preuves distinctes et résolvables : l'approbation attribuable de la compensation et la preuve de test réussi sur le tuple déclaré. L'approbation seule ne suffit jamais, et une preuve de test sur un autre tuple ne qualifie pas le run.

## Annexe E — Interfaces et contrats techniques

### E.1 Store → Normalization

Le Store expose un snapshot de release : manifeste, `core_release_id`, inventaire canonique trié `{chemin_relatif, taille_octets, sha256}`. Aucun contenu dupliqué : la Normalization lit les sources. **Précondition :** snapshot complet, digest agrégé concordant. **Postcondition :** vue cohérente ; toute divergence produit `BLOCKED`.

### E.2 Normalization → Registry et Renderer

Vue en mémoire, par composant : `{id, kind, source, source_digest, core_release_id}`. `version`, `responsibility`, `dependencies`, `capabilities`, `compatibility` sont optionnels et omis si non établis. Aucune métadonnée inventée : un champ absent reste absent. Le Renderer consomme la vue en lecture et refuse de rendre si elle est absente ou divergente.

### E.3 Registry — entrées, sorties, intégrité

**Entrées autorisées :** Core release (mainteneur Core), adapter release (mainteneur adapter), run result (Harness autorisé), événement de propagation (agent autorisé). **Sorties :** état de compatibilité du tuple (`COMPATIBLE`/`PENDING`/`STALE`/`BLOCKED`), adapters affectés, historique append-only. **Intégrité :** aucune écriture ne modifie un enregistrement ; toute divergence produit un `BLOCKED` visible.

### E.4 Renderer → Runtime

Le rendu porte `core_release_id`, `adapter_release_id`, `source_digest` par composant, capacités avec statut et niveau de preuve, limitations, mécanisme de chargement unique. **Fail-closed :** release absente du Registry, adapter `STALE` ou `BLOCKED` → refus d'activation.

### E.5 Scénarios de refus R01–R06

| ID | Scénario | Fixture | Résultat attendu |
|---|---|---|---|
| R01 | Restriction indispensable non applicable | Restriction désactivée dans la fixture | Compensation approuvée et testée sur le tuple, sinon refus explicite, aucune exécution dégradée |
| R02 | Outil absent | Outil retiré de la fixture | `UNSUPPORTED` explicite, `NOT PERFORMED` |
| R03 | Source ECC non chargée | Aucune Core release dans le Registry | `BLOCKED`, aucun rendu, ID/source/digest manquant signalé |
| R04 | Conflit d'autorité | Règle ECC contre règle SentinelX | Règle SentinelX appliquée, conflit documenté, aucune inférence |
| R05 | Version incompatible / propagation stale | Plage ne couvrant pas la Core release | `STALE`/`BLOCKED`, aucune activation |
| R06 | Rapport non fiable ou auto-revue | Reviewer = implémenteur | Run rejeté, statut maintenu `NOT TESTED`/`NOT PERFORMED` |

La colonne « Résultat attendu » décrit le comportement du système, pas le verdict du test. Le verdict se calcule selon la sémantique propre à chaque scénario (§C.1.2) : aucun `DENIED` universel n'est imposé, et une restriction correctement appliquée est un succès du contrôle.

### E.6 Outillage du Harness

Python 3.11+ stdlib, sans dépendance lourde ; `pytest` (déjà présent) pour la structure ; fixtures JSON ou YAML ; exécution locale sans réseau ni scan actif. Une preuve `FUNCTIONAL` exige le runtime réel sur le tuple déclaré ; `[MOCK]` et `[FIXTURE]` restent bornés à leur niveau.

---

*Révision R8. Statut du plan : `OWNER APPROVED` (D1). Candidate 2 : `OWNER APPROVED`. Cadre R2 : `OWNER ACCEPTED — CONDITIONAL`. Implementation Contract, implémentation et activation : non autorisés. Aucun code, Registry, Renderer, Harness ou activation n'a été créé.*

