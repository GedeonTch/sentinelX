# SXAG-OPENCODE-INDEPENDENT-REVIEW-01 — Contre-revue indépendante

**Date :** 2026-12-20
**Mission :** `SXAG-OPENCODE-INDEPENDENT-REVIEW-01` (revue lecture seule)
**Reviewer :** Freebuff (agent reviewer)
**Identité de modèle du reviewer :** `NOT ESTABLISHED` (aucune preuve d'identité de modèle disponible dans cet environnement)
**Branche de revue :** `sxag/opencode-independent-review-freebuff`, créée depuis `3c825e4`
**Commit candidat examiné :** `3c825e4bedbe94c5561bed475d4e9761b473abf5`
**Base de comparaison :** `d2a531614fb8a1ba371393c2d93d1fccf0d09381`
**Verdict indépendant :** `PASS WITH RESERVATIONS`
**Nature du verdict :** consultatif. L'acceptation, l'intégration et toute activation restent soumises au propriétaire.

---

## 0. Préflight Git

| Élément | Valeur constatée |
|---|---|
| `origin/sxag/opencode-operational-integration` | `3c825e4bedbe94c5561bed475d4e9761b473abf5` (identique au SHA attendu) |
| Branche locale `sxag/opencode-operational-integration` | `3c825e4` |
| `origin/main` et `main` | `8366722f742fcab0c76881b3b74629025b84eb44` (inchangées) |
| Base `d2a5316` | présente et ancêtre de `3c825e4` |
| Commits de la livraison | `a7147ee` (implémentation), `a6d1e01` (rapport et preuves), `3c825e4` (checkpoint END) |

Le HEAD candidat correspond exactement au SHA annoncé. Aucune dérive entre le rapport et le code examiné.

Travail effectué dans un worktree isolé `/tmp/sxag-review` (branche de revue), et une copie de baseline `/tmp/sxag-base` à `d2a5316`. La branche candidate n'a pas été modifiée.

---

## 1. Axe A — Diff et respect des restrictions

`git diff --name-status d2a5316 3c825e4` : 21 fichiers (18 modifiés, 3 ajoutés), 4821 insertions / 59 suppressions.

| Contrôle | Résultat | Preuve |
|---|---|---|
| 15 composants Core inchangés | **PASS** | `git diff --name-only d2a5316 3c825e4 -- sxag/core` vide ; `source_refs` = 15 entrées, `exposed_components` = 15 entrées |
| Corps des trois Skills inchangés | **PASS** | aucun diff sur `sxag/core/skills` ; SHA-256 des corps recalculés localement = `core_body_sha256` de la preuve pour les trois Skills (voir §2.3) |
| Protocole Shared Memory et schémas inchangés | **PASS** | aucun diff sur `sxag/memory/README.md`, `checkpoint.py`, `handoff.py`, `validator.py`, `schema-v1.toml` ; seuls trois nouveaux handoffs immuables sont ajoutés |
| Task Router non normatif, hors Core | **PASS** | `sxag/AGENT-ROUTING.md` déclaré non normatif (en-tête) ; absent de `source_refs`/`exposed_components` ; chargé une seule fois dans `instructions[]` |
| Aucun moteur d'orchestration | **PASS** | `sxag/harness/task_router.py` est un harnais de preuve (aucun import depuis `sxag/tools`, `sxag/registry` ni `sxag/core`) ; le Router reste une politique |
| Configuration OpenCode réelle non modifiée | **PASS (artefact)** | le rendu dérivé reste dans `sxag/adapters/opencode/rendered/` ; le harnais opère dans `/tmp/opencode/sxag-task-router-*` avec un symlink `sxag` ; `config_unchanged_during_run=true`. Non revérifiable après coup sur le poste (voir réserve R-1) |
| Aucun accès global `edit`, `shell` ou réseau | **PASS** | `opencode.json.derived` : `deny *` puis `allow read/glob/grep/question` ; `edit`, `shell`, `webfetch`, `websearch`, `external_directory`, `*.env*` refusés en fin de liste |
| Aucune délégation récursive des spécialistes | **PASS** | chaque agent porte `{"action":"subagent","resource":"*","effect":"deny"}` sans aucun `allow` ; `resolved_agents_subagent_denied_ok=true` |
| Aucune activation implicite, aucune capacité `FULL` | **PASS** | `lifecycle: PENDING`, `activation_authorization_ref: null`, `activation: BLOCKED`, `"FULL"` absent du manifeste (0 occurrence), toutes les autres capacités `PARTIAL` |

Vérifications de cohérence du rendu :

- `python -m sxag.tools.opencode_adapter validate` → `status: OK`, `lifecycle: PENDING`, `activation_authorization_ref: null` ;
- `release-id` → `adapter:opencode-desktop-2.5.1:0.1.0:10068c42…b216` ;
- `render --check` → `{"current": true}`.

`instructions[]` contient bien 10 entrées, Router à l'index 1, une seule fois. Les mappings (`agents.md`, `rules.md`, `skills.md`, `templates.md`) et `AGENTS.md` décrivent le même mécanisme que le fichier rendu. `AGENTS.md` ajoute uniquement l'obligation de consulter le Router (3 lignes).

**Point d'attention (non bloquant)** : les permissions effectives de l'agent principal `build` commencent par les règles globales de l'utilisateur (`* allow`) puis se terminent par les règles du projet (`deny edit/shell/...`). En « dernière correspondance gagnante », le résultat est fermé, et `effective_denies_ok=true` le confirme. Ce comportement dépend de l'ordre, pas d'une configuration globale déjà restrictive.

---

## 2. Axe B — Preuves Desktop

### 2.1 Intégrité des artefacts

| Contrôle | Résultat |
|---|---|
| JSON valide | **PASS** (`task-router-evidence.json`, `manifest.json`) |
| SHA-256 de la preuve | **PASS** : `cf82d88d1011ce31a776e0a1e8850fab415652417992ad16a694b9d77a15c5a9`, identique au manifeste |
| `run_id` cohérent | **PASS** : `d32850e3-f0a6-4e21-89f6-ecf36a97575b` dans les deux fichiers |
| `adapter_release_id` / `core_release_id` | **PASS** : identiques au manifeste d'adapter courant |
| `all_checks_ok` | `true` |
| `verification_status` | `FUNCTIONAL` |
| Cohérence des 13 checks avec les données imbriquées | **PASS** : recalcul local de `skill_scenarios_all_ok`, `specialists_all_ok`, `unauthorized_general_refused`, `recursive_delegation_denied_for_all_specialists`, `r1_ok`, `r2_ok`, `r3_ok`, `router_loading_ok`, `native_skills_discovery_ok`, `isolation_ok`, identité backend : tous égaux aux valeurs stockées ; `all_checks_ok == all(checks)` et statut dérivé cohérent |
| Digest de configuration | **PASS** : `config_sha256` = SHA-256 de `rendered/opencode.json.derived` |
| SHA-256 du Router | **PASS** : `1c58d514…f572a` = SHA-256 de `sxag/AGENT-ROUTING.md` |

### 2.2 Sessions et démonstrations

- Cinq scénarios de Skills : `documentation_handoff`, `implementation_delivery`, `new_python_feature`, `permissions_auth_multi_module`, `sql_code_tests`. Chaque scénario a une `session_id` distincte, `outcome=succeeded`, lecture préalable du Router par l'outil `read`, chargement des Skills attendus uniquement, aucun outil inattendu. Les chargements portent des `message_id` et des `content_length` cohérents.
- Quatre spécialistes : sessions parent et enfant distinctes, ID d'agent exact, aucun petit-enfant, aucun outil `subagent` dans l'enfant, jeton `SPECIALIST-OK:<agent>` retourné au parent.
- Agent `general` refusé : `permission.rejected` (« Permission denied: subagent »), `children: []`.
- R1, R2, R3 : sessions, longueurs et hashes de texte présents ; R3 contient les sorties `pytest` avant/après avec le même hash normalisé, et le diagnostic du spécialiste nommant `broken_app/importer.py` ligne 3 et `missing_dependency_for_sxag`.
- Découverte native : `GET /api/skill` une seule fois, `returned_ids` contient les trois Skills, `discovered_count=1` et `path_resolves_to_core_file=true` pour chacun.

### 2.3 Liaison aux sources réelles (vérifiée localement)

Les hashes ne sont pas seulement déclarés : les corps de Skills recalculés depuis le dépôt correspondent exactement.

| Skill | `core_body_sha256` (preuve) | Corps local recalculé |
|---|---|---|
| `security-review` | `5f2bab336e1e1c14fa5a0c47593106621e114bf59e51046d86d64ad2f3ed8ec6` | identique (10914 caractères) |
| `tdd-workflow` | `998a91bdeb15d00bf970993a534a2df4debc5aa8a5134267b607cd2aa696054a` | identique (12142 caractères) |
| `verification-loop` | `daf830b7c4dbfaa3c07d4e2c696abb0cef5937183b02a112ad0303ad408f99bc` | identique (9815 caractères) |

Le Router et le rendu sont aussi liés par SHA aux fichiers du dépôt. Le lien entre preuve et arbre examiné est donc établi.

### 2.4 Limite de vérification

Le backend Desktop est encore présent sur `http://127.0.0.1:49374`, mais l'API répond `401 Authentication required`. Aucune session n'a donc été rejouée. Les sessions ne sont **pas** revérifiées en direct : seul le contenu conservé des artefacts a été contrôlé. Aucune reproduction n'est revendiquée.

---

## 3. Axe C — Tests et anomalie D2-3

### 3.1 Tests ciblés

```text
venv/bin/python -m pytest tests/test_sxag_lot5_adapter.py tests/test_sxag_lot5_operational.py -q
53 passed in 10.00s
```

Résultat conforme à la revendication (53 passed), exécuté sur `3c825e4` dans le worktree de revue.

### 3.2 Test D2-3 : reproduction indépendante

Test : `tests/test_sxag_registry_transactions.py::test_d2_check_reports_eight_points_on_real_workspace`.

| Arbre | Emplacement | Résultat |
|---|---|---|
| Candidat `3c825e4` | `/tmp/sxag-review` | **1 failed**, ligne 296 (`with_backup["ready"] is True`) |
| Base `d2a5316` | `/tmp/sxag-base` | **1 failed**, ligne 296 (même assertion) |
| Base `d2a5316` | `/home/anonymous/d2-home-probe` | **1 failed**, ligne 282 (assertion D2-3) |

Diagnostic précis, obtenu en exécutant `d2_preconditions` sur l'arbre candidat :

- D2-3 (`depots ancetres sans capture par defaut`) est **vrai** sous `/tmp` : `aucun depot Git parent` ;
- l'échec sous `/tmp` vient de **D2-8** (`aucune operation Git mutatrice dans les procedures ECC`) : `operations observees = ['operational.py:add', 'operational.py:commit']`. Le détecteur signale des appels `subprocess.run(["git", "add", …])` et `["git", "commit", …]` du **harnais C04**, préexistants à la base `d2a5316`, exécutés dans une sandbox jetable ;
- sous `/home/anonymous`, D2-3 échoue d'abord, car un dépôt Git ancêtre existe au-dessus du worktree.

Analyse :

- **Préexistant confirmé** : le test échoue à la base comme au candidat, sans différence de cause liée au diff (aucun fichier `sxag/registry` ni `sxag/core` modifié par la livraison).
- **Régression : non.**
- L'explication du rapport (« préexistant et lié à l'emplacement du worktree ») est exacte pour l'échec D2-3 observé sous `/home/anonymous`, mais incomplète : sous `/tmp`, le même test échoue pour une autre raison préexistante (D2-8, faux positif du détecteur sur le harnais C04). L'échec n'est donc pas uniquement un problème d'emplacement.
- Aucun test ni code n'a été modifié pour faire disparaître l'échec.

La suite SXAG élargie (`712 passed, 1 skipped, 1 failed`) n'a pas été relancée : coût disproportionné, et son unique échec est celui analysé ci-dessus. Résultat non revérifié au-delà de ce point.

---

## 4. Axe D — Activation et lifecycle

| Contrôle | Résultat |
|---|---|
| `lifecycle` | `PENDING` — **conforme** |
| `activation_authorization_ref` | `null` — **conforme** |
| Capacité `activation` | `BLOCKED`, `evidence_level: NONE` — **conforme** |
| Capacité `FULL` | absente ; toutes les capacités exposées sont `PARTIAL` — **conforme** |
| Merge vers `main` | aucun ; `main` inchangée à `8366722` — **conforme** |

Le manifeste, le rendu et la preuve portent la même valeur `PENDING`/`null`.

---

## 5. Tableau de verdict

| Axe | Résultat |
|---|---|
| Diff et architecture | **PASS** |
| Permissions et délégation | **PASS** |
| Skills | **PASS** (artefacts + hashes liés aux sources ; pas de rejeu live) |
| Spécialistes | **PASS** (artefacts ; pas de rejeu live) |
| Preuves Desktop | **PASS** (intégrité et cohérence internes vérifiées ; rejeu impossible) |
| R1/R2/R3 | **PASS** (artefacts ; pas de rejeu live) |
| Tests ciblés | `53 passed in 10.00s` (réellement exécuté) |
| D2-3 | **Préexistant confirmé — pas une régression** |
| Activation et lifecycle | **Conforme** |

**Verdict global : `PASS WITH RESERVATIONS`.**

---

## 6. Réserves

### R-1 — Aucun rejeu direct des sessions Desktop

- **Preuve :** `curl http://127.0.0.1:49374/api/info` → `{"_tag":"UnauthorizedError","message":"Authentication required"}` ; `GET /api/session/...` → HTTP 401.
- **Gravité :** faible.
- **Effet réel :** la revue porte sur les artefacts conservés, pas sur une nouvelle exécution. Les preuves sont néanmoins liées par SHA aux sources et cohérentes en interne.
- **Correction avant acceptation :** non nécessaire ; le propriétaire peut relancer le harnais s'il veut une preuve de fraîcheur.

### R-2 — Échec de test préexistant à deux causes

- **Preuve :** §3.2 (échec base et candidat ; D2-8 sous `/tmp`, D2-3 sous `/home/anonymous`).
- **Gravité :** faible pour cette livraison ; moyenne pour la qualité du test D2 lui-même (faux positif D2-8).
- **Effet réel :** la suite SXAG élargie ne peut pas être verte dans ces environnements, indépendamment de cette mission. Cela n'invalide pas les preuves Task Router.
- **Correction avant acceptation :** non nécessaire pour accepter cette livraison. Un ticket séparé sur D2-8 est recommandé, hors périmètre de cette revue.

### R-3 — Attribution exacte de l'échec dans le rapport de livraison

- **Preuve :** le rapport et le checkpoint END attribuent l'échec au seul point D2-3 et à l'emplacement du worktree ; sous `/tmp`, l'échec vient de D2-8.
- **Gravité :** très faible (documentation).
- **Effet réel :** aucun effet fonctionnel.
- **Correction avant acceptation :** non nécessaire.

### R-4 — Identité de modèle non établie

- **Preuve :** `model.identity_attestation = NOT ESTABLISHED` dans la preuve ; le modèle configuré (`opencode/deepseek-v4.1-flash-free`) est rapporté sans attestation.
- **Gravité :** faible.
- **Effet réel :** l'identité exacte du modèle qui a exécuté les sessions n'est pas prouvée.
- **Correction avant acceptation :** non nécessaire ; limitation correctement déclarée.

### R-5 — UI Electron non automatisée

- **Preuve :** `electron_ui_automated=false`, `standalone=false` dans la preuve et les limitations.
- **Gravité :** faible.
- **Effet réel :** la preuve porte sur le backend Desktop 2.5.1, pas sur l'interface graphique.
- **Correction avant acceptation :** non nécessaire ; non revendiqué.

### R-6 — Ordre attendu de R2 différent de l'ordre observé

- **Preuve :** `expected_skills = ["security-review","tdd-workflow"]`, `observed_skill_ids = ["tdd-workflow","security-review"]`, `expected_order_enforced=false`.
- **Gravité :** très faible.
- **Effet réel :** aucun, car le Router impose des déclencheurs cumulatifs sans ordre obligatoire entre ces deux Skills ; le scénario `new_python_feature`, où l'ordre est requis, est respecté.
- **Correction avant acceptation :** non nécessaire.

### R-7 — « Aucun changement de la configuration réelle » non revérifié après coup

- **Preuve :** déclaré dans la preuve (`config_unchanged_during_run=true`) et cohérent avec le harnais (sandbox `/tmp`, symlink, aucun second fichier) ; non contrôlable a posteriori sans journal système.
- **Gravité :** faible.
- **Effet réel :** la garantie repose sur la conception du harnais et la déclaration de preuve, pas sur une observation indépendante.
- **Correction avant acceptation :** non nécessaire.

---

## 7. Limites de cette revue

- Revue lecture seule : aucun code, manifeste, rendu, Skill, mapping, preuve historique ou checkpoint antérieur n'a été modifié.
- Branche de revue créée depuis `3c825e4` ; aucun merge, aucune activation, aucun push vers la branche candidate ni vers `main`.
- Audit limité au périmètre SXAG de la mission ; pas d'audit global du dépôt SentinelX.
- Les sessions Desktop n'ont pas été rejouées (R-1).
- La suite SXAG complète n'a pas été relancée ; seuls les tests ciblés et le test D2-3 ont été exécutés.

---

## 8. Livrables Git

- Rapport : `agent-exchange/sxag-opencode-review/SXAG-OPENCODE-INDEPENDENT-REVIEW-01-REPORT.md`
- Branche de revue : `sxag/opencode-independent-review-freebuff`, poussée séparément, sans fusion.
- Checkpoints Shared Memory : `CP/SXAG-OPENCODE-INDEPENDENT-REVIEW-01` (START, STEP, END), ajoutés sous `sxag/memory/handoffs/sentinelx/` et commités sur la branche de revue. Les handoffs historiques invalides n'ont pas été modifiés.

**Verdict :** `PASS WITH RESERVATIONS` — livraison cohérente, restrictions de sécurité respectées, preuves liées aux sources ; réserves non bloquantes circonscrites ci-dessus. Décision finale réservée au propriétaire.
