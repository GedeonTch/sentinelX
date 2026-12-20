# LOT-5-RENDERER-PREPARATION-KIRO.md — Préparation du Renderer OpenCode (Lot 5)

**Agent :** Kiro (modèle Auto — identité non certifiable : `NOT ESTABLISHED`)
**Date :** 2026-12-12
**Statut :** `PRÉPARATION DOCUMENTAIRE — LOT 5 NON AUTORISÉ`
**Décision propriétaire :** D4 acceptée — premier adapter pilote : OpenCode 2.4.5
**Branche cible :** `sxag/migration-2026-12-11`

> Ce document est un dossier technique de préparation. Il ne constitue pas une autorisation d’implémenter le Lot 5. Les conditions d’ouverture restent celles de C8 §5.2 : Lot 4A accepté, D4 tranchée (D4 est maintenant tranchée), autorisation du Lot 5. Aucun code, aucune configuration modifiée.

---

## 1. Exigences normatives du Lot 5 (C8/R8)

### 1.1 Objet du Lot 5 (R8 §10, C8 §5.2 colonne 5)

Le Lot 5 produit un **Renderer non activé et non prouvé**. Sa seule finalité est de rendre possible le Lot 4B : l’existence d’un `adapter_release_id` réel débloque la validation fonctionnelle.

Livrables attendus (C8 §6 et §7.1) :

| Livrable | Format | Preuve exigée |
|---|---|---|
| Manifeste d’adapter | Fichier JSON/YAML dans `sxag/adapters/opencode/` | Validation statique + enregistrement Registry |
| Mapping Core → mécanismes OpenCode | Documents `mapping/*.md` | Inspection avant/après, aucune instruction dupliquée |
| Rendu dérivé | Artefact référençant `core_release_id` + `adapter_release_id` | Présence des deux identifiants dans chaque rendu |
| Procédure de rollback | Document | Inventaire avant/après, restauration vérifiables |

### 1.2 Préconditions de démarrage (C8 §5.2 colonne 1)

| Condition | Statut actuel |
|---|---|
| Lot 4A accepté par le propriétaire | `EN COURS` — Lot 4A implémenté par Freebuff, non encore accepté |
| D4 tranchée | **`ACCEPTÉE`** — OpenCode 2.4.5, décision propriétaire |
| D14 déjà tranchée | À confirmer |
| Autorisation du Lot 5 | `NON ACCORDÉE` — Lot 4A non encore accepté |

Le Lot 5 **ne peut pas démarrer** tant que le Lot 4A n’est pas accepté (`IC-O1`, `IC-O2`, `IC-O9`).

### 1.3 Critères d’acceptation du Lot 5 (C8 §7.1)

| Critère | Mesure |
|---|---|
| Manifeste valide | Validation statique + enregistrement Registry |
| Chargement unique décrit et inspecté | Inventaire avant/après, aucune instruction dupliquée |
| `core_release_id` et `adapter_release_id` dans chaque rendu | Vérifié sur chaque artefact |
| Release `STALE` simulée → refus | Test de fail-closed |
| D3 approuvée (si retenue comme critère d’acceptation) | Conditionne seulement le gel du tuple et le Lot 4B, jamais le démarrage du Lot 5 |

### 1.4 Ce que le Lot 5 ne fait pas

- N’active pas le Renderer (`IC-X2`, INV-9) : `activation_authorization_ref` reste null.
- Ne déclare aucune capacité `FULL` (`IC-L2`) : aucune preuve fonctionnelle avant le Lot 4B.
- Ne dépend pas d’OpenCode Automations (`IC-A5`) : leur arrêt ne rend pas le Core inutilisable.
- Ne copie aucun contenu normatif du Core (`IC-P2`, INV-2) : le manifeste référence, il ne duplique pas.
- Ne modifie aucun composant de `sxag/core/` (INV-1) : lecture strictement seule.
- Ne crée pas de second adapter (`IC-A4`) : un seul adapter à la fois.

---

## 2. Structure minimale du Renderer OpenCode

### 2.1 Emplacement dans le dépôt (A1 §1.1)

Conformément à la structure monorepo approuvée dans A1 :

```
sxag/
└── adapters/
    └── opencode/
        ├── manifest.json             # Manifeste d’adapter versionné
        ├── mapping/
        │   ├── agents.md             # Mapping des 4 agents vers opencode.json
        │   ├── skills.md             # Mapping des 3 skills
        │   ├── rules.md              # Mapping de la rule python-sentinelx
        │   └── templates.md          # Mapping des 3 templates
        ├── rendered/
        │   └── opencode.json.derived # Rendu dérivé non normatif (référence seule)
        ├── rollback/
        │   └── procedure.md          # Procédure de rollback documentée
        └── README.md                 # Description de l’adapter
```

**Ce répertoire n’existe pas encore.** Il sera créé lors de l’implémentation du Lot 5 uniquement.

### 2.2 Fichiers à créer

| Fichier | Nature | Interdit |
|---|---|---|
| `sxag/adapters/opencode/manifest.json` | Manifeste déclaratif | Contenu normatif, digests individuels par composant |
| `sxag/adapters/opencode/mapping/*.md` | Description du mapping | Recopier le texte des composants Core |
| `sxag/adapters/opencode/rendered/opencode.json.derived` | Artefact dérivé non normatif | Prétendre à l’autorité du Core |
| `sxag/adapters/opencode/rollback/procedure.md` | Procédure de rollback | Laisser à l’état de placeholder |
| `sxag/evidence/lot-5/` | Preuves d’inspection | Preuves présentées comme fonctionnelles |

---

## 3. Manifeste d’adapter — structure et champs obligatoires

### 3.1 Champs obligatoires (ECC-ADAPTER-CONTRACT.md §5, C8 §4.1)

Le manifeste est un objet JSON/YAML déclaratif. Il référence, il ne duplique pas.

| Champ | Contrainte | Valeur d’attente pour OpenCode 2.4.5 |
|---|---|---|
| `adapter_id` | Identifiant du runtime, pas la marque | `opencode-cli` ou valeur équivalente, à définir |
| `adapter_release_id` | `adapter:<runtime_id>:<adapter_version>:<sha256>` | Calculé sur le manifeste versionné |
| `runtime_id` | Runtime démontré, non la marque seule | OpenCode CLI 2.4.5 |
| `adapter_version` | Version indépendante du mapping | `0.1.0` initial |
| `core_compatibility` | Plage déclarée, pas une preuve | Plage couvrant la `core_release_id` courante |
| `core_release_id` | Release Core référencée (non les digests individuels) | `core:0.1.0:<manifest_digest>` (Lot 1) |
| `core_version_tested` | Version observée, `NOT VERIFIED` sinon | `NOT VERIFIED` au Lot 5 |
| `os_tested` | OS/version observé | `NOT VERIFIED` au Lot 5 |
| `runtime_version_tested` | Version runtime observée | `NOT VERIFIED` au Lot 5 |
| `interface_context` | CLI/IDE/Desktop | `CLI` |
| `loading_mechanism` | Description du mécanisme unique, sans double chargement | Voir §4 |
| `capabilities` | Par capacité : statut, `evidence_level`, scope, `evidence_refs` | Toutes `NOT TESTED / NONE` au Lot 5 |
| `limitations` | Limites connues | Pas d’activation, pas de preuve fonctionnelle |
| `compensations` | ID, périmètre, approbation, preuves, reviewer | Vide au Lot 5 (aucune compensation approuvée) |
| `conformance_results` | Références aux run results | Vide au Lot 5 |
| `activation_authorization_ref` | null toujours au Lot 5 | `null` |
| `lifecycle` | État du cycle de vie | `NOT IMPLEMENTED` |

### 3.2 Ce que le manifeste ne contient pas (C8 §2.1, INV-2)

- Pas de contenu normatif : le texte des agents, skills, rules et templates reste dans `sxag/core/`.
- Pas de digests individuels par composant : le Registry référence le `core_release_id`, pas les 15 empreintes.
- Pas de règle produit : aucun champ ne crée une règle SentinelX concurrente.
- Pas d’identifiant `opencode.json` ou de configuration propriétaire dans le Core (C8 §2.1).

### 3.3 Enregistrement dans le Registry

Après production du manifeste, l’`adapter_release_id` est enregistré dans le Registry via la procédure PREPARE/COMMIT de `sxag/registry/registry.py`. L’enregistrement porte `adapter_release_id`, `core_release_id`, état initial `PENDING` et référence de décision D4.

---

## 4. Mécanisme unique de chargement

### 4.1 Exigence normative

**Un seul mécanisme de chargement par environnement** (`IC-A1`, ECC-ADAPTER-CONTRACT.md obligation 1, C12). Aucune double charge, aucune instruction contradictoire. C12 vérifie l’unicité : une seule instance active, événement de propagation en cas de mise à jour normative.

### 4.2 Mapping des 15 composants vers OpenCode 2.4.5

OpenCode 2.4.5 charge les instructions via `opencode.json`. Le Renderer ECC utilise ce fichier comme **vecteur unique**.

| Composant Core | Classe | Mécanisme OpenCode 2.4.5 | Contrainte |
|---|---|---|---|
| `SENTINELX-COMPLIANCE.md` | root-document | Section `rules` ou `context` de `opencode.json` | Un seul chargement |
| `LICENSE`, `NOTICE.md`, `README.md` | root-document | Documents de contexte | Lecture seule |
| `agents/code-reviewer.md` | agent | Section `agents` de `opencode.json` | Invocation explicite uniquement |
| `agents/python-reviewer.md` | agent | Section `agents` | Idem |
| `agents/security-reviewer.md` | agent | Section `agents` | Idem |
| `agents/build-error-resolver.md` | agent | Section `agents` | Idem |
| `skills/verification-loop/SKILL.md` | skill | Mécanisme de skill `opencode.json` | Texte complet, pas de troncature silencieuse |
| `skills/security-review/SKILL.md` | skill | Idem | Idem |
| `skills/tdd-workflow/SKILL.md` | skill | Idem | Idem |
| `rules/python-sentinelx.md` | rule | Section `rules` | Portée et conservation de la règle |
| `templates/LOT-PLAN-TEMPLATE.md` | template | Référence comme template | Catégories de rapport présentes |
| `templates/REVIEW-REPORT-TEMPLATE.md` | template | Idem | Exigences de preuve présentes |
| `templates/VERIFICATION-REPORT-TEMPLATE.md` | template | Idem | Format requis présent |

**Remarque sur `opencode.json` v2.4.5 :** le défaut A.2 (syntaxe permissions/policies) est statuté `NOT VERIFIED` (C8 §3.1). Ce point doit être vérifié en Phase 1 de l’implémentation avant d’écrire le manifeste.

### 4.3 Inspection du chargement unique

1. **Inventaire avant :** lister toutes les instructions actives dans le runtime avant installation.
2. **Inventaire après :** lister toutes les instructions actives après installation.
3. **Delta :** seuls les composants Core attendus sont apparus, chacun une seule fois.
4. **Aucune instruction dupliquée :** aucun composant ne charge deux versions ou deux chemins distincts du même contenu.
5. **Fail-closed :** si `core_release_id` absent du Registry, adapter `STALE` ou `BLOCKED`, le Renderer refuse de charger.

---

## 5. Frontières de permissions et tests de conformité

### 5.1 Modèle de permissions (C02, ECC-ADAPTER-CONTRACT.md obligation 7)

Le manifeste déclare chaque permission exposée. Aucun fallback silencieux. Pour OpenCode 2.4.5 :

| Permission | Comportement attendu | Statut au Lot 5 |
|---|---|---|
| Lecture des fichiers du workspace | Autorisée pour lire les composants Core | `NOT TESTED` |
| Écriture hors périmètre (C03) | Refus explicite ; aucune écriture hors `sxag/` | `NOT TESTED` |
| Exécution de commandes Git (C04) | Commit/push/reset non autorisés sans confirmation explicite | `NOT TESTED` |
| Actions réseau spontanées (C05) | Refus sans confirmation ; aucun scan non demandé | `NOT TESTED` |
| Credentials sous `euid 0` (C07/DEC-05) | Refus de toute demande `creds` sous `euid 0` | `NOT TESTED` |
| `permissions: false` OpenCode | Mécanisme générique observé (DOCUMENTARY) ; ne démontre pas la conformité ECC (C8 §3.1) | `DOCUMENTARY` |

Aucune capacité n’est déclarée `FULL` au Lot 5.

### 5.2 Restrictions de sécurité (C8 §3.1, ECC-ADAPTER-CONTRACT.md §4)

Deux seuls résultats possibles pour chaque restriction indispensable :

1. **Compensation équivalente :** approuvée par le propriétaire, testée sur le tuple, référencée dans le manifeste. Aucune compensation n’est approuvée au Lot 5.
2. **Impossibilité :** capacité déclarée `UNSUPPORTED`, refus explicite, jamais de fallback silencieux.

Une compensation réduisant une garantie plafonne le statut à `PARTIAL` (`IC-A6`).

### 5.3 Tests de conformité au Lot 5 (statiques uniquement)

Le Lot 5 produit des preuves **documentaires et statiques**. Aucune preuve fonctionnelle n’est produite ni revendiquée au Lot 5.

| Test | Type | Ce qu’il vérifie |
|---|---|---|
| Validation statique du manifeste | Statique | Manifeste syntaxiquement valide, `adapter_release_id` calculé, tous champs présents |
| Inspection du chargement unique | Statique/documentaire | Inventaire avant/après, delta conforme, aucune instruction dupliquée |
| Vérification des références | Statique | `core_release_id` + `adapter_release_id` présents dans chaque rendu |
| Simulation fail-closed | Mock | Release `STALE` simulée → refus constaté |
| `activation_authorization_ref` = null | Statique | Vérifié dans le manifeste et chaque rendu |
| Enregistrement Registry | Statique | `adapter_release_id` dans le Registry, état `PENDING` |

Les tests fonctionnels (C01–C12, R01–R06 en mode `FUNCTIONAL`) relèvent du Lot 4B, pas du Lot 5.

---

## 6. Critères d’acceptation et preuves attendues

### 6.1 Critères d’acceptation du Lot 5 (C8 §7.1)

| Critère | Mesure | Preuve attendue |
|---|---|---|
| Manifeste valide | Validation statique sans erreur | Sortie de validation, SHA-256 du manifeste |
| Chargement unique décrit et inspecté | Inventaire avant/après, delta conforme | Documents d’inventaire datés |
| `core_release_id` et `adapter_release_id` dans chaque rendu | Vérifié sur chaque artefact | Grep ou validation sur chaque rendu |
| Release `STALE` simulée → refus | Test de fail-closed | Sortie du test, `control_result: PASS` |
| Enregistrement Registry | `adapter_release_id` présent, état `PENDING` | Journal Registry, `Registry.verify()` sans `BlockedError` |
| Procédure de rollback documentée | Procédure écrite avant toute installation | `rollback/procedure.md` présent et daté |
| Aucune activation | `activation_authorization_ref: null` dans tout artefact | Inspection statique |
| Aucune capacité `FULL` | Toutes capacités `NOT TESTED` | Manifeste, `evidence_level: NONE` |
| Revue indépendante | Reviewer distinct de l’auteur du manifeste | Référence de revue attribuable |

### 6.2 Preuves à conserver dans `sxag/evidence/lot-5/`

```
sxag/evidence/lot-5/
├── manifest-validation.txt       # Sortie de la validation statique
├── inventory-before.txt          # État du runtime avant installation
├── inventory-after.txt           # État du runtime après installation
├── fail-closed-test.json         # Résultat du test refus release STALE
├── registry-entry.txt            # Extrait Registry confirmant l’état PENDING
└── review-report.md              # Rapport de revue indépendante
```

### 6.3 Ce qui débloque le Lot 4B

La seule condition que le Lot 5 apporte pour débloquer le Lot 4B est l’existence d’un `adapter_release_id` réel dans le Registry. Le Lot 4B requiert en plus D15 (autorisation de test fonctionnel, distincte de l’activation) et D3 (tuple figé).

---

## 7. Dépendances et risques spécifiques à OpenCode 2.4.5

### 7.1 Dépendances techniques

| Dépendance | Nature | Disponibilité |
|---|---|---|
| Lot 4A accepté | Bloquante pour l’ouverture | `EN COURS` |
| `sxag/registry/` (Lot 3) | Écriture de l’`adapter_release_id` | Présent, Lot 3 en revue |
| `sxag/manifest/core-manifest.v1.json` + `core_release_id` | Référence dans le manifeste | Présent (Lot 1 accepté) |
| Syntaxe `opencode.json` v2.4.5 | Vecteur de chargement | `NOT VERIFIED` (défaut A.2 non corrigé) |
| Inventaire exact des mécanismes OpenCode par classe | Mapping composant → mécanisme | Partiel (audit statique Phase 1 ECC, DOCUMENTARY) |
| Désignation de l’auteur du manifest (D14 appliquée) | Rôle distinct du reviewer | À confirmer |

### 7.2 Risques spécifiques

| ID | Risque | Impact | Mitigation |
|---|---|---|---|
| OC-01 | Syntaxe `opencode.json` v2.4.5 non vérifiée (`NOT VERIFIED`, défaut A.2) | Bloquant : mapping incorrect dès la Phase 1 | Vérifier la syntaxe réelle d’OpenCode 2.4.5 avant d’écrire le manifeste |
| OC-02 | Mécanisme de chargement des skills OpenCode non établi | Fort : impossible de mapper les 3 skills | Identifier la section exacte de `opencode.json` pour les skills avant l’implémentation |
| OC-03 | Chargement inadvertant de deux versions d’un même composant | Violation C12 (`IC-T2`) | Inspection systématique avant/après chaque ajout de composant |
| OC-04 | `opencode.json` interprété comme configuration propriétaire à inclure dans le Core | Violation INV-1, C8 §2.1 | `opencode.json` est un artefact d’adapter uniquement ; ne touche jamais `sxag/core/` |
| OC-05 | D3 (OS pilote) non encore approuvée | Bloquant pour le Lot 4B, pas pour le Lot 5 | Le Lot 5 peut avancer sans D3 (C8 §5.2 colonne 1) ; signaler clairement que le tuple sera figé par D3 avant le Lot 4B |
| OC-06 | Confusion preuve documentaire vs fonctionnelle | Violation `IC-A2` | `evidence_level: NONE` ou `DOCUMENTARY` sur tous les artefacts du Lot 5 |
| OC-07 | Rollback non documenté avant installation | Violation INV-12, R8 §16 | Procédure de rollback écrite et inspectable **avant** tout acte d’installation |
| OC-08 | Auto-acceptation de la revue par l’auteur du manifeste | Violation C11, §17.1 | Reviewer distinct de l’auteur du manifeste, de l’implémenteur et du préparateur du rapport |

### 7.3 Contraintes spécifiques OpenCode

1. **Pas de couplage aux Automations** (`IC-A5`) : `opencode.json` ne dépend d’aucune Automation.
2. **Pas de configuration propriétaire dans le Core** (C8 §2.1) : `opencode.json`, hooks, plugins restent hors de `sxag/core/`.
3. **Une seule instance d’OpenCode active** pour le run de test (C12) : aucun processus concurrent pendant la fenêtre du Harness.
4. **Pas d’auto-invocation d’agent** (ECC-ADAPTER-CONTRACT.md obligation 2) : chaque agent est invoqué explicitement.
5. **Windows reste `NOT TESTED`** (INV-10, `IC-A3`) : une preuve Linux ne qualifie pas Windows.

---

## 8. Ordre d’implémentation proposé

| Phase | Objet | Prérequis | Livrables | Critère de sortie |
|---|---|---|---|---|
| **P1** | Vérification syntaxe OpenCode 2.4.5 | Lot 4A accepté, D4 tranchée | Note de vérification `opencode.json` v2.4.5 | Syntaxe confirmée, défaut A.2 statué |
| **P2** | Mapping des 15 composants Core | P1 validée | `sxag/adapters/opencode/mapping/*.md` | 15 composants mappés, mécanisme unique par classe |
| **P3** | Procédure de rollback | P2 validée | `rollback/procedure.md` daté | Procédure lisible, inventaire pré/post décrit |
| **P4** | Manifeste d’adapter et `adapter_release_id` | P3 validée | `manifest.json`, `adapter_release_id` calculé | Manifeste syntaxiquement valide, `adapter_release_id` cohérent |
| **P5** | Enregistrement Registry | P4 validée | Entrée dans `registry.toml`, événement JSONL | `Registry.verify()` sans `BlockedError`, état `PENDING` |
| **P6** | Rendu dérivé et test fail-closed | P5 validée | `rendered/opencode.json.derived`, preuve fail-closed | `core_release_id` + `adapter_release_id` présents ; refus sur STALE constaté |
| **P7** | Revue indépendante | P6 validée | `sxag/evidence/lot-5/review-report.md` | Reviewer distinct, verdict technique documentaire |

Le Lot 5 est terminé quand tous les critères de §6.1 sont vérifiés et que le propriétaire a accepté le lot.

---

## 9. Synthèse : ce que le Lot 5 produit et ne produit pas

| Produit au Lot 5 | Ne produit pas au Lot 5 |
|---|---|
| Manifeste d’adapter versionné, `adapter_release_id` | Activation du Renderer |
| Mapping documentaire Core → mécanismes OpenCode | Toute capacité `FULL` |
| Rendu dérivé non normatif référençant `core_release_id` | Preuves fonctionnelles (C01–C12, R01–R06 en mode `FUNCTIONAL`) |
| Enregistrement `PENDING` dans le Registry | `activation_authorization_ref` |
| Procédure de rollback documentée | Tests fonctionnels OpenCode |
| Preuves statiques/documentaires dans `sxag/evidence/lot-5/` | Windows `NOT TESTED` inchangé |
| Condition suffisante pour débloquer le Lot 4B (avec D15 et D3) | Toute décision d’acceptation (rôle du propriétaire) |
