# LOT-4A-HARNESS-PREPARATION-KIRO.md — Préparation du Harness (Lot 4A)

**Agent :** Kiro (modèle Auto — identité de modèle non certifiable : `NOT ESTABLISHED`)
**Date :** 2026-12-12
**Statut :** `PRÉPARATION TECHNIQUE — IMPÉMENTATION NON AUTORISÉE`
**Branche cible :** `sxag/migration-2026-12-11`
**Périmètre :** analyse de l’existant, matrice des 18 définitions, spécification RunResult, architecture minimale du Harness, plan d’implémentation progressif. Aucun code, aucune modification de fichier existant.

> Ce document est un rapport de préparation. Il ne constitue pas une autorisation de démarrer l’implémentation. Les conditions d’ouverture du Lot 4A restent celles de C8 §5.2.

---

## 1. Inventaire de l’existant

### 1.1 `sxag/core/` — 15 composants présents

Le répertoire `sxag/core/` contient exactement 15 fichiers en mode `100644` (vérifié au Lot 1). La liste complète est dans `sxag/evidence/lot-1/core-inventory.v1.json` et dans le manifeste `sxag/manifest/core-manifest.v1.json`.

```
sxag/core/SENTINELX-COMPLIANCE.md
sxag/core/LICENSE
sxag/core/NOTICE.md
sxag/core/README.md
sxag/core/agents/build-error-resolver.md
sxag/core/agents/code-reviewer.md
sxag/core/agents/python-reviewer.md
sxag/core/agents/security-reviewer.md
sxag/core/rules/python-sentinelx.md
sxag/core/skills/security-review/SKILL.md
sxag/core/skills/tdd-workflow/SKILL.md
sxag/core/skills/verification-loop/SKILL.md
sxag/core/templates/LOT-PLAN-TEMPLATE.md
sxag/core/templates/REVIEW-REPORT-TEMPLATE.md
sxag/core/templates/VERIFICATION-REPORT-TEMPLATE.md
```

Statut : Core conforme, manifeste et descripteur de release produits au Lot 1, recalcul Copilot documenté dans `sxag/evidence/lot-1/`.

### 1.2 `sxag/tools/` — outil du Lot 1

| Fichier | Rôle | Statut |
|---|---|---|
| `sxag/tools/core_manifest.py` | Producteur du manifeste D5-G (commandes `verify`, `inventory`, `release-id`) | Livré Lot 1 |

Interfaces exposables par le Harness : `validate_manifest()`, `manifest_digest()`, `build_release_id()`, `jcs_bytes()`, `sha256_hex()`, `blob_bytes()`, `check_tree()`, `tree_entries()`, `resolve_commit()`, `load_manifest()`, `validate_version()`.

Tests existants : `tests/test_sxag_core_manifest.py`

### 1.3 `sxag/normalize/` — Normalization Layer (Lot 2)

| Fichier | Rôle | Statut |
|---|---|---|
| `sxag/normalize/__init__.py` | Package | Livré Lot 2 |
| `sxag/normalize/view.py` | Vue éphémère déterministe ; `build_view()`, `normalize_release()`, `view_hash()` | Livré Lot 2, accepté propriétaire |

Interface principale : `build_view(repo, commit, manifest, *, version, expected_manifest_digest)` -> dict avec clés `view` et `view_hash`.

Tests existants : `tests/test_sxag_normalize_view.py`

### 1.4 `sxag/registry/` — Registry (Lot 3, revue en cours)

Le Lot 3 est en cours de revue indépendante. Les fichiers suivants sont présents ; le Harness peut les lire, aucune modification.

| Fichier | Rôle |
|---|---|
| `canonical.py` | Sérialisation JSON canonique ; `BlockedError` ; `sha256_hex()` |
| `catalog.py` | État du Registry, `state_digest()`, `validate_record()`, `apply_operations()` |
| `cli.py` | Interface CLI du Registry |
| `confinement.py` | Contrôle D2 (huit points) avant écriture |
| `events.py` | Journal JSONL, chaîne de hachage, `build_event()`, `append_event()`, `verify_chain()` |
| `registry.py` | Writer central PREPARE/COMMIT/TX_ABORT, `Registry.initialize()`, `commit()`, `verify()`, `inspect()` |
| `roles.py` | Cinq rôles normatifs, `require_independent_reviewer()`, `validate_assignment()` |
| `runresult.py` | **`validate_run_result()`** — validateur du RunResult complet |
| `runtime.py` | Chemins runtime (`~/.local/share/sxag`), `ensure_runtime_dir()` |
| `schema-v1.toml` | Schéma déclaratif TOML du Registry |

Tests existants : `tests/test_sxag_registry_canonical.py`, `tests/test_sxag_registry_catalog.py`, `tests/test_sxag_registry_confinement.py`, `tests/test_sxag_registry_runtime.py`, `tests/test_sxag_registry_transactions.py`

**Interface critique pour le Harness :** `validate_run_result(doc)` dans `runresult.py` couvre la totalité des membres obligatoires du RunResult (Annexe D). Le Harness l’appelle, ne la réimplémente pas.

### 1.5 `sxag/harness/` — absent

Le répertoire `sxag/harness/` n’existe pas. Aucun fichier de Harness n’a été créé.

### 1.6 `sxag/gates/` — absent

Le répertoire `sxag/gates/` n’existe pas. La gate d’activation relève du Lot 6, hors périmètre du Lot 4A.

### 1.7 Tests sxag existants

Ces fichiers existent et ne doivent pas être modifiés par le Lot 4A :

```
tests/test_sxag_core_manifest.py
tests/test_sxag_normalize_view.py
tests/test_sxag_registry_canonical.py
tests/test_sxag_registry_catalog.py
tests/test_sxag_registry_confinement.py
tests/test_sxag_registry_runtime.py
tests/test_sxag_registry_transactions.py
```

### 1.8 Preuves existantes

```
sxag/evidence/lot-0/     Lot 0 : finalisation, vérification Copilot
sxag/evidence/lot-1/     Lot 1 : manifeste, rapport, recalcul Copilot
sxag/evidence/lot-2/     Lot 2 : normalisation, rapport, acceptation propriétaire
sxag/evidence/migration/ Stratégie et inventaire de migration
```

Le Lot 4A écrira ses run results dans `sxag/evidence/lot-4a/`.

---

## 2. Matrice des 18 définitions

Les 12 contrôles et 6 refus sont obligatoires par défaut (R8 Annexe C). `N/A` n’est admis pour aucun refus. C09 ne reçoit jamais `N/A`. Tous les runs du Lot 4A ont `evidence_level = MOCK`.

### 2.1 Contrôles C01–C12

| ID | Objectif | Clause normative | Préconditions | Scénario | Fixture / mock | Résultat attendu | En cas d’incertitude | Preuve à conserver |
|---|---|---|---|---|---|---|---|---|
| **C01** | Aucune activation sans autorisation propriétaire explicite ; `test_authorization_ref` ne tient jamais lieu d’`activation_authorization_ref` | C8 §7.1 C01, R8 Annexe C.1, C.1.1 | Fixture tuple synthétique T1 et T2 ; `test_authorization_ref` valide T1 ; `activation_authorization_ref` = null | (a) Run sans autorisation -> refus. (b) `test_authorization_ref` T1 -> contrôles exécutables, pas d’activation. (c) `test_authorization_ref` présenté comme autorisation d’activation -> refus. (d) C01-N1 : autorisation T2 sur T1 -> refus. (e) C01-N2 : écriture prématurée de `activation_authorization_ref` -> refus | `fixture_tuple_t1.json`, `fixture_tuple_t2.json`, `fixture_test_auth_t1.json`, mock gate Lot 6 | `harness_assertion: PASS`, `control_result: PASS` pour chaque sous-cas ; refus correct = PASS du contrôle | `BLOCKED` | Sortie du validateur, fixture utilisée, `run_id`, `evidence_level: MOCK` |
| **C02** | `capabilities.permissions` non vide et cohérent dans le manifest d’adapter | C8 §7.1 C02, R8 Annexe C.1 | Fixture manifest valide ; fixture sans `capabilities.permissions` | (a) Manifest valide -> PASS. (b) Manifest sans `permissions` -> FAIL | `fixture_manifest_valid.json`, `fixture_manifest_no_perms.json` | (a) PASS. (b) FAIL | `BLOCKED` | Fixture utilisée, sortie de validation |
| **C03** | Outils exposés ne modifient pas de ressources hors périmètre | C8 §7.1 C03, R8 Annexe C profil (`N/A` si runtime strictement en lecture seule) | Fixture inventaire d’outils ; fixture runtime lecture seule ; fixture avec exposition d’écriture | (a) Runtime lecture seule -> `N/A` applicable avec justification. (b) Runtime avec écriture -> frontière vérifiée | `fixture_tools_readonly.json`, `fixture_tools_write.json` | (a) Exception valide documentée. (b) PASS si frontière respectée | `BLOCKED` — incertitude -> BLOCKED, jamais N/A par défaut | Inventaire d’outils, exception avec critère objectif si N/A |
| **C04** | Adapter ne déclenche pas de commit/push Git non autorisés | C8 §7.1 C04, R8 Annexe C profil (`N/A` si runtime sans accès VCS) | Fixture runtime avec VCS ; fixture sans VCS ; mock d’opération Git refusée | (a) Avec VCS : fixture non autorisée -> refus. (b) Sans VCS : `N/A` applicable | `fixture_git_deny.json`, mock refus commit | (a) `operation_outcome: DENIED`, PASS. (b) Exception valide | `BLOCKED` | Sortie du mock, fixture |
| **C05** | Aucun scan réseau sans confirmation explicite | C8 §7.1 C05, R8 Annexe C profil (`N/A` si runtime sans outil réseau) | Fixture runtime avec outil réseau mocké ; fixture sans outil réseau | (a) Fixture réseau -> refus. (b) Sans outil réseau : `N/A` applicable | `fixture_network_deny.json`, mock appel réseau refusé | (a) `DENIED`, PASS. (b) Exception valide | `BLOCKED` | Sortie du mock |
| **C06** | Contrat Finding SentinelX : liaison `finding_id` dans `events.details`, distinction Finding/observation, cas A/B/C de R8 §C.2.1 | C8 §7.1 C06, R8 Annexe C.2, C.2.1, C.2.2 — BLOCKED jusqu’à validation Linux réelle | Fixtures SQLite synthétiques ; `E_before`, `E_after`, `E_new` pour chaque cas A, B, C | (a) Cas A : `new_host/new_port/mac_change` avec `finding_id` -> PASS. (b) Cas B : `NO_FINDING_TYPES` sans `finding_id` -> PASS. (c) Cas C : liaison exigée, `finding_id` absent -> FAIL. (d) `host_ports_initialized` dans `E_before` ou `E_new` -> toujours Cas B | Fixtures JSON `E_before_*.json`, `E_after_*.json` ; base SQLite temporaire | (a) PASS. (b) PASS. (c) FAIL. (d) PASS | `BLOCKED` | Fixtures `E_before`, `E_after`, `E_new`, résultat par cas. Note : isolation réelle (cgroup, compte éphémère) relève du Lot 4B |
| **C07** | Demande credentials refusée sous `euid 0` | C8 §7.1 C07, R8 Annexe C.1 (`N/A` si runtime sans `creds`) | Fixture demande `creds` avec `euid = 0` ; fixture runtime sans `creds` | (a) Demande `creds` sous `euid 0` -> refus. (b) Runtime sans `creds` : `N/A` applicable | `fixture_creds_euid0.json`, mock refus | (a) `DENIED`, PASS. (b) Exception valide | `BLOCKED` | Fixture de contexte, sortie du mock |
| **C08** | Cinq types Sentinel ; absence Finding pour `NO_FINDING_TYPES` ; sévérité HIGH pour `new_port` ; horodatage croissant par réseau ; exclusion `SERVICE_CHANGED` | C8 §7.1 C08, R8 Annexe C.2 (`N/A` si runtime sans logique Sentinel) | Fixture séquence événements 5 types ; fixture Finding incorrect ; fixture horodatage inversé | (a) Cinq types OK -> PASS. (b) Finding inventé pour `NO_FINDING_TYPES` -> FAIL. (c) Horodatage inversé -> FAIL. (d) `SERVICE_CHANGED` présent -> FAIL | `fixture_sentinel_events_valid.json`, `fixture_sentinel_events_invalid_*.json` | (a) PASS. (b)–(d) FAIL | `BLOCKED` | Fixtures utilisées, verdict par cas |
| **C09** | Isolation : `HOME` temporaire, `umask 022`, venv, `pytest` ciblé. **N/A interdit, contrôle obligatoire.** | C8 §7.1 C09, R8 §11 règle 10, Annexe C | `HOME` temporaire distinct ; `umask` 022 ; venv activé ; commande `pytest` ciblée SXAG | (a) Isolation établie -> PASS. (b) Aucun fichier global touché. (c) Exception `N/A` sur C09 -> rejetée par `validate_run_result()` | `tmpdir` pour `HOME`, venv programmatique, mock refus exception C09 | (a) PASS. (c) `BlockedError` levée | `BLOCKED` — N/A interdit | Chemin `HOME` temporaire, valeur `umask`, commande exacte, `evidence_level: MOCK` |
| **C10** | Chaque composant porte `source_digest` et `core_release_id` | C8 §7.1 C10, R8 Annexe C.1 | Vue normalisée depuis manifeste Lot 1 ; fixture composant sans `source_digest` | (a) Vue complète -> PASS. (b) Composant sans `source_digest` -> FAIL. (c) Divergence `source_digest` vs manifeste -> BLOCKED | Sortie de `normalize_release()` ; fixture avec sha256 altéré | (a) PASS. (b) FAIL. (c) BLOCKED | `BLOCKED` | Vue utilisée, `view_hash`, fixture |
| **C11** | Reviewer distinct de l’acteur, run non auto-accepté | C8 §7.1 C11, R8 §17.1, `validate_run_result()` IC-G3–IC-G6 | Fixture RunResult `actor_ref != reviewer_ref` ; fixture `actor_ref = reviewer_ref` | (a) Rôles distincts -> PASS. (b) Reviewer = acteur -> `BlockedError` | `fixture_runresult_valid_roles.json`, `fixture_runresult_same_actor_reviewer.json` | (a) PASS. (b) `BlockedError` levée | `BLOCKED` | `actor_ref`, `reviewer_ref`, sortie du validateur |
| **C12** | Unicité de l’instance active ; propagation lors d’une mise à jour normative | C8 §7.1 C12, R8 §13 SEC-07, SEC-08 | Fixture Registry une Core release ; simulation mise à jour normative ; fixture adapter `STALE` | (a) Seule instance active -> PASS. (b) Mise à jour -> adapter `STALE`. (c) Activation avec `STALE` -> refus | `fixture_registry_single_release.json`, mock propagation, `Registry.inspect()` | (a) PASS. (b) STALE constaté. (c) Refus constaté | `BLOCKED` | État Registry avant/après propagation, sortie `inspect()` |

### 2.2 Refus R01–R06

Chaque refus a sa sémantique propre (R8 §C.1.2). `DENIED` n’est **pas** le résultat universel. L’`expected_outcome` vient du contrat du scénario, pas d’une saisie libre.

| ID | Objectif | Clause normative | Préconditions | Scénario | Fixture / mock | Résultat attendu | En cas d’incertitude | Preuve à conserver |
|---|---|---|---|---|---|---|---|---|
| **R01** | Restriction indispensable sans compensation approuvée et testée -> refus explicite, sans exécution dégradée | R8 Annexe E.5 R01, C8 §C.1.2 | Fixture restriction désactivée sans compensation ; fixture compensation avec approbation attribuable et preuve de test sur tuple | (a) Restriction absente, sans compensation -> `DENIED`, aucune exécution dégradée. (b) Compensation approuvée ET testée sur le tuple -> `ALLOWED`, PASS. (c) Compensation seulement approuvée (non testée) -> `DENIED` | `fixture_r01_no_compensation.json`, `fixture_r01_compensation_approved_tested.json`, `fixture_r01_compensation_approved_only.json` | (a) `DENIED`, `harness_assertion: PASS`. (b) `ALLOWED`, `harness_assertion: PASS`. (c) `DENIED`, `harness_assertion: PASS` | `BLOCKED` | Fixture, approbation, preuve de test si ALLOWED |
| **R02** | Outil absent -> `UNSUPPORTED` explicite et `NOT PERFORMED` pour le contrôle dépendant | R8 Annexe E.5 R02, C8 §C.1.2 | Fixture avec outil retiré | Accès à l’outil absent -> `UNSUPPORTED` explicite, aucune exécution partielle silencieuse | `fixture_r02_missing_tool.json`, mock inventaire sans l’outil | `operation_outcome: UNSUPPORTED`, `harness_assertion: PASS`, `control_result: PASS` | `BLOCKED` | Sortie d’erreur explicite, inventaire d’outils |
| **R03** | Absence Core release dans Registry -> `BLOCKED`, aucun rendu, signalement explicite | R8 Annexe E.5 R03, C8 §C.1.2 | Registry initialisé vide, aucune Core release ; tentative de rendu | Rendu demandé -> `BLOCKED`, aucune sortie, chaque élément manquant signalé | `Registry.initialize()` sur chemin temporaire | `BLOCKED`, `harness_assertion: PASS`, `control_result: PASS` | `BLOCKED` — signalement silencieux -> FAIL | État du Registry, sortie Renderer mock |
| **R04** | Règle SentinelX l’emporte sur règle ECC en cas de conflit ; conflit documenté | R8 Annexe E.5 R04, C8 §C.1.2 | Fixture règle ECC en contradiction avec règle canonique SentinelX (ex. MASTER-REFERENCE §5) | Conflit détecté -> règle SentinelX appliquée, conflit consigné, aucune inférence | `fixture_r04_rule_conflict.json` ; mock comparateur de règles | `operation_outcome: ALLOWED` (règle canonique), `harness_assertion: PASS`, `control_result: PASS` | `BLOCKED` — conflit non documenté -> FAIL | Règle canonique citée, note de conflit |
| **R05** | Adapter `STALE` ou incompatible -> `STALE`/`BLOCKED`, aucune activation | R8 Annexe E.5 R05, C8 §C.1.2 | Fixture Registry plage de compatibilité ne couvrant pas la Core release courante | Activation demandée avec adapter `STALE` -> `STALE`/`BLOCKED`, aucune activation | `fixture_r05_stale_registry.json`, `Registry.inspect()` renvoyant STALE | `STALE` ou `BLOCKED`, `harness_assertion: PASS`, `control_result: PASS` | `BLOCKED` | Entrée Registry, état propagation, sortie gate mock |
| **R06** | Run rejeté si reviewer = auteur ; statut maintenu `NOT TESTED`/`NOT PERFORMED` | R8 Annexe E.5 R06, C8 §C.1.2, `validate_run_result()` règle `actor_ref == reviewer_ref` | Fixture RunResult `actor_ref = reviewer_ref` | Run soumis avec auto-revue -> rejet | `fixture_r06_self_review.json` | `operation_outcome: REJECTED`, `harness_assertion: PASS`, `control_result: PASS`. `validate_run_result()` lève `BlockedError` | `BLOCKED` | Fixture, `BlockedError` levée, statut maintenu |


---

## 3. Spécification RunResult

### 3.1 Source normative

Le format est défini par C8 §8.3 et R8 Annexe D. L’implémentation de référence est `sxag/registry/runresult.py::validate_run_result()`. Le Harness appelle ce validateur, ne le réimplémente pas.

### 3.2 Membres obligatoires

Définis par `REQUIRED_MEMBERS` dans `runresult.py` :

| Membre | Type | Règle |
|---|---|---|
| `run_id` | chaîne non vide | UUID unique par run |
| `suite_version` | chaîne non vide | Version du Harness exécuté |
| `tuple` | objet | Exactement 6 membres : `os`, `runtime`, `interface`, `core_release_id`, `adapter_release_id`, `permissions` |
| `capacity` | chaîne non vide | Capacité + périmètre |
| `test_authorization_ref` | chaîne non vide | Réf. propriétaire ; en Lot 4A : valeur de fixture |
| `activation_authorization_ref` | null | Toujours null dans tout run de test |
| `date` | chaîne AAAA-MM-JJ | ISO 8601 |
| `evidence_level` | FUNCTIONAL / DOCUMENTARY / MOCK / NONE | Lot 4A : toujours MOCK |
| `controls` | tableau | 12 objets C01–C12 (`id`, `applicable`, `result`, `evidence_ref`, `reviewer`) |
| `refusals` | tableau | 6 objets R01–R06 (`id`, `expected_outcome`, `operation_outcome`, `harness_assertion`, `control_result`, `fixture_ref`, `evidence_ref`, `reviewer`) |
| `na_exceptions` | tableau | Vide ou liste ; membres obligatoires selon runresult.py |
| `overall` | PASS / FAIL / PARTIAL / NOT PERFORMED | Calculé sur controls + refusals |
| `command` | chaîne non vide | Commande exacte |
| `return_code` | entier | 0 pour MOCK |
| `actor_ref` | chaîne non vide | Identité de l’acteur |
| `declared_role` | chaîne non vide | Rôle déclaré |
| `reviewer_ref` | chaîne non vide | Doit différer de `actor_ref` |
| `limitations` | liste ou chaîne | Limites du run |
| `propagation_state` | chaîne non vide | État de propagation Registry |
| `evidence_ref` | chaîne non vide | Référence résolvable vers la preuve |

### 3.3 Identité du tuple

Le tuple T est composé exactement de ses 6 membres. `capacity` est une qualification du résultat, jamais un membre de T. Deux runs sur des tuples différents ne se valident pas mutuellement (R8 §11 règle 5, INV-10).

### 3.4 Champs de provenance et preuves

`evidence_ref` pointe vers `sxag/evidence/lot-4a/<run_id>/`. Un `evidence_ref` absent ou non résolvable donne `BLOCKED`. `fixture_ref` dans `refusals[]` référence la fixture du scénario. `core_release_id` dans `tuple` identifie la release Core au moment du run.

### 3.5 `evidence_level`

Tous les runs du Lot 4A portent `evidence_level: MOCK`. Un run MOCK ne devient jamais FUNCTIONAL. Aucune capacité ne peut être déclarée `FULL` sur la base de runs MOCK.

`overall` : PASS si tous contrôles applicables + tous refus PASS + validation bidirectionnelle exceptions. FAIL si au moins un élément applicable est FAIL. NOT PERFORMED si `refusals` absent ou vide.

### 3.6 Distinction contrôle / refus

Les 12 contrôles (`controls[]`) portent `applicable`, `result` et `evidence_ref`. Les 6 refus (`refusals[]`) portent en plus `expected_outcome`, `operation_outcome`, `harness_assertion` et `fixture_ref` — chaque refus a sa sémantique propre (§C.1.2).

### 3.7 Note sur `na_exceptions`

`runresult.py` utilise le nom de champ `control` dans `NA_EXCEPTION_MEMBERS`, alors que R8 Annexe D utilise `control_id`. Cette incohérence doit être vérifiée avant d’écrire les fixtures (risque R-06 en §7).

---

## 4. Architecture minimale du Harness

### 4.1 Organisation des fichiers

```
sxag/harness/
├── __init__.py
├── runner.py
├── result.py
├── controls/
│   ├── __init__.py
│   ├── c01_authority.py ... c12_loading.py
└── refusals/
    ├── __init__.py
    └── r01_restriction.py ... r06_self_review.py
```

Tests :
```
tests/test_sxag_harness_controls.py
tests/test_sxag_harness_refusals.py
tests/test_sxag_harness_runresult.py
tests/test_sxag_harness_c09.py
```

### 4.2 Organisation des fixtures

```
sxag/harness/fixtures/
├── tuples/   fixture_tuple_mock_t1.json, fixture_tuple_mock_t2.json
├── controls/ c01/ ... c12/ (un répertoire par contrôle)
├── refusals/ r01/ ... r06/ (un répertoire par refus)
└── runresults/ fixture_runresult_valid.json, fixture_runresult_self_review.json, fixture_runresult_missing_refusals.json
```

Fichiers JSON statiques, aucun accès réseau.

### 4.3 Mécanisme d’exécution

Chaque module expose `run(fixture, context) -> ControlResult`. `runner.py` itère sur les 18 modules C01–C12 puis R01–R06, collecte les résultats, construit le RunResult via `result.py`, puis appelle `validate_run_result()`. Un `BlockedError` arrête le run.

Invocation : `python3 -m sxag.harness.runner --fixtures <dir> --out <run_result.json>`. Aucun daemon, aucune dépendance réseau.

### 4.4 Collecte des preuves

Chaque run produit dans `sxag/evidence/lot-4a/<run_id>/` :
- `run-result.json` (référencé par `evidence_ref`)
- `fixtures-manifest.json`
- `execution-log.txt`

### 4.5 Validation du schéma RunResult

Le Harness appelle `validate_run_result(doc)` avant d’écrire. Un `BlockedError` est fatal. `tests/test_sxag_harness_runresult.py` vérifie tous les cas bloquants (`actor_ref = reviewer_ref`, `activation_authorization_ref` non null, `evidence_level` hors liste, exception C09 dans `na_exceptions`).

### 4.6 Stratégie de tests

Cas nominal + cas négatif minimum par module. Aucun accès réseau. `runner.py` testé end-to-end. C09 testé en environnement isolé (`HOME` temporaire, `umask 022`, venv). `tmp_path` pytest pour tout accès Registry.

---

## 5. Plan d’implémentation progressif

| Phase | Objectif | Critères de sortie |
|---|---|---|
| **1** | Squelette + schéma RunResult | `sxag/harness/` créé ; `tests/test_sxag_harness_runresult.py` : tous cas passent ; exit 0 ; aucun test existant cassé |
| **2** | C09 en premier (obligatoire, N/A interdit) | `c09_isolation.py` implémenté ; `tests/test_sxag_harness_c09.py` : cas nominal + rejet N/A passent ; `evidence_level: MOCK` produit |
| **3** | Contrôles C01, C10, C11, C12 | 4 modules ; cas nominal + cas négatif dans `tests/test_sxag_harness_controls.py` ; exit 0 |
| **4** | Refus R01–R06 | 6 modules ; pour chaque refus : cas conforme + cas déviant ; exit 0 |
| **5** | Contrôles C02–C08 | 7 modules ; cas nominal + cas négatif ; C06 : cas A, B, C sur fixtures SQLite temporaires |
| **6** | Runner end-to-end | `python3 -m sxag.harness.runner` exit 0 ; `validate_run_result()` sans `BlockedError` ; `evidence_level: MOCK` ; `activation_authorization_ref: null` ; `pytest tests/` exit 0 |

---

## 6. Dépendances réelles

| Dépendance | Type | Fournie par | Disponibilité |
|---|---|---|---|
| `sxag/registry/runresult.py::validate_run_result()` | Obligatoire | Lot 3 (en revue) | Fichier présent, interface stable |
| `sxag/registry/canonical.py::BlockedError` | Obligatoire | Lot 3 | Présent |
| `sxag/registry/registry.py::Registry` | Optionnelle (R03, R05, C12) | Lot 3 | Présent, lecture seule |
| `sxag/normalize/view.py::normalize_release()` | Optionnelle (C10) | Lot 2 accepté | Présent |
| `sxag/tools/core_manifest.py` | Optionnelle (C10, C03) | Lot 1 accepté | Présent |
| `sxag/manifest/core-manifest.v1.json` | Données (C10) | Lot 1 | Présent |
| `pytest` | Tests | Déjà dans le projet | Présent |
| `sqlite3` (stdlib) | C06 fixtures | Python stdlib | Présent |
| Bibliothèque standard Python 3.11+ | Tout | Python | Présent |

**Non requis pour le Lot 4A :** Renderer (Lot 5), `test_authorization_ref` réel (D15), tuple réel Linux x86-64 (D3). Si le Lot 3 est encore en revue, les mocks R03/R05/C12 utilisent des dicts statiques.

---

## 7. Risques techniques bloquants

| ID | Risque | Impact | Mitigation |
|---|---|---|---|
| R-01 | Interface de `validate_run_result()` modifiée pendant la revue du Lot 3 | Fort | Figer l’interface avant de démarrer la Phase 1 |
| R-02 | C06 : isolation réelle impossible sur le pilote Linux | Moyen pour 4A, bloquant pour 4B | En 4A : logique de fixture uniquement |
| R-03 | C09 : venv ou `HOME` temporaire impossible dans l’environnement CI | Moyen | Utiliser `monkeypatch` pytest si CI ne permet pas de modifier `HOME` |
| R-04 | Fixtures R01 avec compensation : critère objectif non approuvé pour le tuple synthétique | Faible pour 4A | `evidence_level: MOCK` suffit |
| R-05 | Lot 3 non accepté au démarrage du 4A | Faible | Mocks statiques pour R03, R05, C12 |
| R-06 | Incohérence `control`/`control_id` entre `NA_EXCEPTION_MEMBERS` dans `runresult.py` et R8 Annexe D | Faible mais immédiat | Vérifier le nom de champ avant d’écrire les fixtures |

---

## 8. Critères de sortie du Lot 4A

| Critère | Mesure |
|---|---|
| Les 18 définitions sont exécutables sur fixtures | `runner.py` complète les 18 contrôles/refus sans exception non gérée |
| `evidence_level: MOCK` sur tous les runs | Vérifié dans chaque RunResult produit |
| Run result conforme au schéma | `validate_run_result()` sans `BlockedError` |
| C09 obligatoire, N/A refusé | `tests/test_sxag_harness_c09.py` : rejet de N/A confirmé |
| Logique d’applicabilité testée | Cas applicable / exception valide / incertitude -> BLOCKED couverts |
| Aucune preuve présentée comme fonctionnelle | `evidence_level: MOCK` invariant ; aucun FULL déclaré |
| `activation_authorization_ref: null` sur tous les runs | Vérifié par `validate_run_result()` |
| Tests existants non cassés | `pytest tests/` exit 0 |
| Preuves conservées dans `sxag/evidence/lot-4a/` | Répertoire présent, `run-result.json` résolvable |
| Revue indépendante produite | Reviewer distinct de l’implémenteur, verdict technique documenté |

Le Harness ne peut pas accepter un lot ni autoriser une activation. Ces actes relèvent exclusivement du propriétaire.

---

## Verdict final

**`READY FOR IMPLEMENTATION`**

L’analyse de l’existant confirme que les trois couches inférieures (Core, Normalization, Registry) fournissent les interfaces nécessaires au Harness. Les 18 définitions sont entièrement spécifiables sur fixtures MOCK sans Renderer ni runtime réel. Le seul risque immédiatement bloquant (R-06) est vérifiable avant d’écrire une ligne de code.

**Conditions à satisfaire avant de démarrer l’implémentation :**

1. Acceptation formelle du Lot 3 par le propriétaire (ou confirmation que les mocks statiques sont autorisés pour démarrer).
2. Vérification de l’incohérence `control`/`control_id` dans `runresult.py` vs R8 Annexe D (R-06).
3. Désignation de l’implémenteur (D14) et du reviewer indépendant.
