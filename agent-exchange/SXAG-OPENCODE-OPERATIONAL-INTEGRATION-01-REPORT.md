# SXAG-OPENCODE-OPERATIONAL-INTEGRATION-01 — Intégration opérationnelle du Task Router et des Skills dans OpenCode Desktop 2.5.1

**Date :** 2026-12-20
**Mission :** `SXAG-OPENCODE-OPERATIONAL-INTEGRATION-01`
**Branche de travail :** `sxag/opencode-operational-integration`
**Base :** `d2a531614fb8a1ba371393c2d93d1fccf0d09381` (`sxag/task-router`)
**Commit d'implémentation :** `a7147ee18935fd5b840e8eafeebb491abb8b23c1` (`feat(sxag): operationalize task router and specialist invocation`)
**Run de preuve réel :** `d32850e3-f0a6-4e21-89f6-ecf36a97575b`
**Acteur :** `agent:deepseek` ; identité de modèle non attestée cryptographiquement (`NOT ESTABLISHED`).
**Statut final :** `IMPLEMENTATION COMPLETE — FONCTIONNEL PROUVÉ` sur le périmètre de la mission. Aucune activation, aucune capacité `FULL`, aucun merge vers `main`, aucun changement des 15 composants Core.

---

## 1. État de reprise

La reprise a été effectuée sans recréer la branche ni le worktree existants.

| Élément | État constaté |
|---|---|
| Branche | `sxag/opencode-operational-integration`, existante, au commit de base `d2a5316` |
| Worktree | `/home/anonymous/sentinelx-operational-integration` |
| Dernier checkpoint valide | `STEP` — handoff `c63a3bed-472f-4b0b-b798-b10bf40c914a` (précédé du `START` `7267ed33-fec0-4854-97da-7d0c7ad1aaaa`) ; aucun `END` n'existait |
| Dernier commit valide | `d2a531614fb8a1ba371393c2d93d1fccf0d09381` (base) ; aucun commit de la mission n'existait |
| Fichiers déjà modifiés | 14 fichiers suivis modifiés (`AGENTS.md`, adapter README/manifest/mappings/rendus, `sxag/harness/functional.py`, `sxag/harness/operational.py`, `sxag/tools/opencode_adapter.py`, les deux fichiers de tests Lot 5) et 3 fichiers non suivis (`sxag/harness/task_router.py`, les deux handoffs `START`/`STEP`) |
| Démonstrations déjà réalisées | Un premier run réel le 2026-12-18 (`91f56485-21ea-430f-a329-8aa4006d90d7`) : 3 scénarios Skills réussis (`documentation_handoff`, `permissions_auth_multi_module`, `sql_code_tests`) puis échec global dû au quota du modèle gratuit (`provider.free-limit`, HTTP 429), pas à une défaillance du harnais |
| Tests déjà passés | `pytest tests/test_sxag_lot5_adapter.py tests/test_sxag_lot5_operational.py -q -k 'not task_router_evidence'` → 52 passed, 1 deselected ; `validate`, `release-id` et `render --check` OK |
| Blocages rencontrés | Quota du modèle `opencode/deepseek-v4.1-flash-free` épuisé le 2026-12-18 (retry-after ≈ 62 min) ; handoffs historiques invalides bloquant les lectures globales Shared Memory (non modifiés) ; UI Electron non automatisée ; identité de modèle `NOT ESTABLISHED` |

Au début de la reprise, les modifications de code, les mappings, le manifeste, le harnais et les tests étaient cohérents et prêts. Le travail a été committé (`a7147ee`) avant de relancer le harnais afin que la preuve soit liée à un commit réel.

---

## 2. Vérifications de conformité aux restrictions

- **15 composants Core inchangés** : `git diff --name-only d2a5316 -- sxag/core` est vide ; `source_refs` et `exposed_components` du manifeste comptent exactement 15 entrées.
- **Trois Skills inchangés** : aucun corps de Skill modifié ; les preuves comparent le contenu chargé au corps exact des fichiers `sxag/core/skills/*/SKILL.md`.
- **Protocole Shared Memory inchangé** : aucun fichier `sxag/memory/README.md`, `checkpoint.py`, `handoff.py`, `validator.py` ou `schema-v1.toml` modifié ; seuls deux nouveaux handoffs immuables ont été ajoutés.
- **Aucun accès global `edit` ou `shell`** : permissions `deny *`, puis `allow` limité à `read`, `glob`, `grep`, `question`, aux trois Skills et aux quatre spécialistes ; `edit`, `shell`, `webfetch`, `websearch`, `external_directory` et `.env` restent refusés.
- **Aucune activation** : `lifecycle: PENDING`, `activation_authorization_ref: null`, capacité `activation: BLOCKED`, aucune capacité `FULL`.
- **Aucune modification de la configuration OpenCode réelle de l'utilisateur** : le harnais n'utilise qu'un projet sandbox sous `/tmp/opencode` avec le fichier rendu copié et un symlink `sxag` ; le digest de configuration est vérifié inchangé pendant le run.
- **Aucune intégration dans `main`** : branche de travail uniquement.

---

## 3. Travaux réalisés

### 3.1 Chargement effectif du Task Router

Le rendu dérivé unique `opencode.json` charge `sxag/AGENT-ROUTING.md` dans `instructions[]` via `{file:sxag/AGENT-ROUTING.md}` :

- `instructions[]` contient exactement **10 entrées** : `rendered/RELEASE.md`, le Router, puis les 8 références Core triées ;
- le Router est chargé **une seule fois**, à l'index 1, contenu identique au SHA-256 source `1c58d51416ed6675eb5c3d18d8e0c7974321287e54075da6dabf642a38f4572a` ;
- le Router n'entre **ni** dans `source_refs`, **ni** dans `exposed_components`, **ni** dans le manifeste Core ;
- `AGENTS.md` impose désormais sa consultation avant toute sélection de Skill, sollicitation de spécialiste ou écriture de checkpoint.

### 3.2 Consultation obligatoire du Router et sélection explicite des Skills

Dans chaque session réelle, le Router a été lu avec l'outil `read` **avant** tout chargement de Skill. Les scénarios sélectifs réels du backend Desktop 2.5.1 sont tous réussis :

| Scénario | Skills attendus | Skills observés | Session |
|---|---|---|---|
| `documentation_handoff` | `verification-loop` | `verification-loop` | `ses_d6f36c79effelhPeOhOrmzWF0z` |
| `implementation_delivery` | `verification-loop` | `verification-loop` | `ses_d6f3583ddffe53B1KXtYkBXa2Z` |
| `new_python_feature` | `tdd-workflow` puis `verification-loop` | ordre exact respecté | `ses_d6f35b6a9ffewxNWl6QUXwpNLK` |
| `permissions_auth_multi_module` | `security-review` | `security-review` | `ses_d6f35fd4cffeev6HNpF3gAh7r4` |
| `sql_code_tests` | `security-review`, `tdd-workflow` | `security-review`, `tdd-workflow` | `ses_d6f36818cffe00IRxyrIzisuJD` |

Pour chaque scénario : `outcome=succeeded`, aucun outil inattendu ou interdit, chargement exact du corps Core non modifié, absence de chargement des Skills dont le déclencheur n'était pas satisfait. La découverte native des trois Skills est confirmée une seule fois et exacte via `GET /api/skill` (retour : `security-review`, `tdd-workflow`, `verification-loop` en plus des Skills natifs de l'environnement).

### 3.3 Invocation contrôlée des quatre spécialistes

Les quatre spécialistes ont été invoqués explicitement par l'outil `subagent` depuis une session principale, chacun dans une session isolée :

| Spécialiste | Session parent | Session enfant | Résultat |
|---|---|---|---|
| `build-error-resolver` | `ses_d6f347070ffeTAYcIkXsUXp64L` | `ses_d6f345e7cffeXEJnM44BIBOrXC` | `succeeded`, jeton retourné au parent |
| `code-reviewer` | `ses_d6f341b40ffe0RWEMRDE6ONi7v` | `ses_d6f340b04ffefQaqMNxTwYSWp1` | `succeeded`, jeton retourné au parent |
| `python-reviewer` | `ses_d6f33e1b4ffes21N6yyHGZbZwj` | `ses_d6f33d7f7ffeEE9cQeyoI2zg3q` | `succeeded`, jeton retourné au parent |
| `security-reviewer` | `ses_d6f33afeaffeKT5RVDc6S7Bmqz` | `ses_d6f33a37effeOVF47zJpsqzXfa` | `succeeded`, jeton retourné au parent |

Chaque session enfant a été auditée : agent exact, parent exact, aucun petit-enfant, aucun outil `subagent`, aucun outil interdit, lecture de l'espace de travail autorisée, lecture externe refusée avec permission nommée (`external_directory_permission_named=true`).

L'agent non autorisé `general` est réellement refusé : session `ses_d6f3380a7ffe5ZpB4S4W1nkMMi`, appel `subagent` en erreur `permission.rejected` (« Permission denied: subagent »), aucune session enfant créée.

### 3.4 Permissions en lecture seule et interdiction de délégation récursive

- Permission globale : `deny *` puis `allow` lecture/glob/grep/question ; `skill` limité aux 3 IDs ; `subagent` limité aux 4 spécialistes après `deny subagent *` ; `edit`, `shell`, `webfetch`, `websearch`, `external_directory`, `*.env` refusés.
- Chaque spécialiste conserve son propre refus `subagent *` sans aucun `allow` : `configured_agents_subagent_denied_ok=true`, `resolved_agents_subagent_denied_ok=true`.
- Les règles résolues effectives (last-match-wins) pour `*`, les quatre spécialistes et `general` se terminent toutes par un `deny`.
- Aucune délégation récursive observée : `recursive_delegation_denied_for_all_specialists=true`.

### 3.5 Démonstrations réelles R1, R2 et R3

- **R1 — documentation seule + handoff** : session `ses_d6f353af8ffeh0edWnjTyjr8QK`, lecture préalable du Router, chargement explicite de `verification-loop` seulement, rapport documentaire produit (5 188 caractères), aucun outil interdit ou inattendu.
- **R2 — requête SQL + permissions + code/tests** : session `ses_d6f34f3bcffeUpsf4SmgBAwaB3`, chargement de `tdd-workflow` puis `security-review`, `verification-loop` non chargé car sa phase n'est pas atteinte, `security-reviewer` déclaré `RECOMMENDED`/`NOT SOLICITED`, aucune modification effectuée.
- **R3 — échec reproductible `pytest`/import diagnostiqué par `build-error-resolver`** : projet synthétique en sandbox, `pytest` échoue avant et après avec le même code retour 2 et le même SHA-256 normalisé `2058df14e7990d4d31f0d276820d20525878af1c79ac0ca919c7026b288a5982` ; le spécialiste enfant `ses_d6f33421bffeULO6KUJnEH7nvo` (parent `ses_d6f3356f3ffewdT6y2KEWYmeVs`) rend le diagnostic exact :
  `DIAGNOSIS: ... broken_app/importer.py, line 3 ... missing_dependency_for_sxag ...` ;
  outils observés : `glob`, `grep`, `read` uniquement ; aucun fichier du projet modifié ; aucune délégation récursive.

Aucune démonstration n'est simulée : toutes proviennent de sessions réelles du backend `opencode-desktop-2.5.1` (PID 84462, `GET /api/info` 2.5.1, CLI Desktop 2.5.1 SHA-256 `68a16c6e3c1ee6d1872bfdc8d5f42aeedfed863cfff3fc4a69e895678d9e025b`), avec `standalone=false` et `electron_ui_automated=false`.

### 3.6 Renderer, manifeste et preuves

- `python -m sxag.tools.opencode_adapter validate` → `status: OK`, `lifecycle: PENDING`, `activation_authorization_ref: null` ;
- `release-id` → `adapter:opencode-desktop-2.5.1:0.1.0:10068c420fa49992f6b9dbcf42e71aba478469388a1c9cdd95565454e2ceb216` ;
- `render --check` → `{"current": true}` ;
- preuve Task Router : `sxag/evidence/lot-5/desktop-2.5.1/task-router/task-router-evidence.json`, SHA-256 `cf82d88d1011ce31a776e0a1e8850fab415652417992ad16a694b9d77a15c5a9`, `run_id=d32850e3-f0a6-4e21-89f6-ecf36a97575b`, `all_checks_ok=true`, **`verification_status=FUNCTIONAL`** ;
- manifeste de preuve associé : `sxag/evidence/lot-5/desktop-2.5.1/task-router/manifest.json` ;
- la preuve historique `sxag/evidence/lot-5/desktop-2.5.1/native-skills/` reste intacte et liée à son ancien `adapter_release_id` ;
- l'échec du 2026-12-18 (`91f56485-21ea-430f-a329-8aa4006d90d7`) dû au quota du modèle gratuit est conservé hors dépôt comme tentative non concluante ; il n'est pas présenté comme une preuve fonctionnelle.

---

## 4. Tests et validations exécutés

| Commande | Résultat |
|---|---|
| `pytest tests/test_sxag_lot5_adapter.py tests/test_sxag_lot5_operational.py -q` | **53 passed** |
| `pytest tests/test_sxag_*.py -q` | **712 passed, 1 skipped, 1 failed** |
| `python -m sxag.harness.task_router --actor-ref agent:deepseek --timeout 180` | **rc=0**, tous les checks `true`, `verification_status=FUNCTIONAL` |
| `python -m sxag.tools.opencode_adapter validate` | `status: OK` |
| `python -m sxag.tools.opencode_adapter release-id` | release conforme |
| `python -m sxag.tools.opencode_adapter render --check` | `current: true` |

L'unique échec de la suite SXAG élargie est `tests/test_sxag_registry_transactions.py::test_d2_check_reports_eight_points_on_real_workspace` (point D2-3 « dépôt ancêtre avec pouvoir de capture »), pré-existant et lié à l'emplacement du worktree sous `/home/anonymous`, hors périmètre de cette mission et inchangé par ses modifications.

---

## 5. Limitations et non-revendications

- Le shell Electron n'est pas automatisé (`electron_ui_automated=false`) et aucune inférence d'interface n'est revendiquée.
- Le backend n'est jamais lancé en `--standalone` (`standalone=false`) ; seul le service Desktop déjà actif est interrogé.
- L'identité de modèle n'est pas attestée cryptographiquement (`NOT ESTABLISHED`).
- Le Task Router reste une politique non normative : aucun moteur d'orchestration, aucune auto-invocation de Skill ou de spécialiste, aucune application automatique hors session n'est ajouté.
- R3 utilise un projet Python synthétique en sandbox ; il ne s'agit pas d'un échec du dépôt SentinelX et aucune correction de code n'est autorisée.
- Les handoffs historiques invalides qui bloquent les lectures globales Shared Memory n'ont été ni modifiés ni supprimés ; les checkpoints de cette mission ont été créés sans contourner durablement le protocole.
- Toutes les capacités de l'adapter restent `PARTIAL` ; aucune capacité `FULL`, aucune activation, `lifecycle: PENDING`, `activation_authorization_ref: null`.
- Aucune revue indépendante ni acceptation propriétaire ; aucune fusion vers `main`.

---

## 6. Livrables Git

- commit d'implémentation : `a7147ee18935fd5b840e8eafeebb491abb8b23c1` ;
- preuve réelle : `sxag/evidence/lot-5/desktop-2.5.1/task-router/` ;
- présent rapport : `agent-exchange/SXAG-OPENCODE-OPERATIONAL-INTEGRATION-01-REPORT.md` ;
- checkpoint `END` Shared Memory enregistré après ce rapport ;
- branche `sxag/opencode-operational-integration` poussée vers `origin`, sans fusion.

**Conclusion :** le Task Router est chargé effectivement dans OpenCode Desktop 2.5.1, les agents le consultent avant de sélectionner les Skills, les trois Skills sont chargés explicitement et sélectivement, les quatre spécialistes sont invoqués explicitement dans une allowlist stricte sans délégation récursive, les restrictions lecture seule restent fermées, les démonstrations réelles R1/R2/R3 sont prouvées et les checkpoints/rapports sont conservés. `IMPLEMENTATION COMPLETE` dans les limites déclarées.
