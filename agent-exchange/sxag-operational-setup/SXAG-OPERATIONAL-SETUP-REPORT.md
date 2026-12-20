# SXAG-OPENCODE-OPERATIONAL-01 — Installation et utilisation réelles de SXAG dans SentinelX OpenCode

**Date :** 2026-12-20
**Mission :** `SXAG-OPENCODE-OPERATIONAL-01`
**Branche de travail :** `sxag/opencode-operational-setup`
**Base :** `3c825e4bedbe94c5561bed475d4e9761b473abf5` (`chore(sxag): record SXAG-OPENCODE-OPERATIONAL-INTEGRATION-01 END checkpoint`)
**Commit de livraison :** `ea5da60a201c031cab44084e07afdb70f45cbe34` (poussé sur `origin/sxag/opencode-operational-setup`)
**Worktree de mission :** `/home/anonymous/sentinelx-operational-setup`
**Dépôt réel ciblé :** `/home/anonymous/sentinelX` (branche `rep-01/impl`, HEAD initial `8d08f5886b23171e66f21421fb799dae9ff23242`, puis commit externe `c04ed504d381a2e7d109d2ea7dbc149054efee33` observé le 21:47:33 +0200 pendant la mission)
**Acteur :** `agent:deepseek` ; session de travail `ses_d6f3c5f48ffeUVsdUFHYo05DLB`.
**Modèle configuré pour les essais réels :** `opencode/deepseek-v4.1-flash-free` ; identité de modèle **NOT ESTABLISHED** (non attestée cryptographiquement).
**Statut final :** `COMPLETE` sur le périmètre opérationnel autorisé. **Aucune activation FULL** : `lifecycle: PENDING`, `activation_authorization_ref: null`, aucune capacité `FULL`, C06/C11 restent `BLOCKED`.

---

## 1. Périmètre, autorisations et non-régression

- La mission a travaillé uniquement dans le worktree `/home/anonymous/sentinelx-operational-setup`, branche `sxag/opencode-operational-setup`, sans modifier `main`.
- Le dépôt réel `/home/anonymous/sentinelX` n'a été ni committé, ni changé de branche, ni réinitialisé. Les travaux préexistants non suivis et les données Shared Memory existantes ont été préservés.
- Les 15 composants Core, les 3 Skills et le format/stockage Shared Memory n'ont pas été reconstruits ni modifiés.
- Aucune capacité `FULL`, aucune activation, aucun déblocage C06/C11 n'a été revendiqué.
- Le mot de passe du service Desktop et aucun secret n'ont été journalisés, rapportés ou copiés dans une preuve.
- Les 58 fichiers mémoire préexistants du dépôt réel ont été vérifiés par `sha256sum -c /tmp/sxag-preexisting-memory.sha256` : **succès complet** après installation et après les essais.

---

## 2. Travaux d'implémentation (branche de mission)

Fichiers modifiés/créés dans `/home/anonymous/sentinelx-operational-setup` :

| Fichier | Rôle |
|---|---|
| `sxag/tools/opencode_adapter.py` | permissions workspace/shell ciblées, allowlist shell exacte, refus explicites des spécialistes, fusion déterministe `OPERATIONAL_MERGE`, autorisation d'installation distincte de l'activation, sauvegarde/état/rollback, nouveaux artefacts rendus |
| `sxag/memory/checkpoint_cli.py` | nouveau point d'entrée même-session `write`/`verify` réutilisant `sxag.memory.checkpoint`, requête stricte confinée à `.sxag/checkpoint-request.json` |
| `sxag/adapters/opencode/manifest.json` | permissions/limitations/release ID `adapter:opencode-desktop-2.5.1:0.1.0:8fa021d845165a75fc897630a70da9e78342983f1cbf383fa0ca6bb2906b3c20` |
| `sxag/adapters/opencode/rendered/opencode.json.derived` | configuration dérivée avec `edit` workspace, allowlist shell exacte et refus spécialistes |
| `sxag/adapters/opencode/README.md`, `rendered/RELEASE.md`, `mapping/*.md`, `rollback/procedure.md` | documentation et procédure de rollback/fusion |
| `sxag/AGENT-ROUTING.md` | §4.1 : point d'entrée CLI checkpoint et schéma de requête |
| `sxag/harness/functional.py`, `native_skills.py`, `operational.py`, `task_router.py` | harnais alignés sur le nouveau release ID et les nouvelles permissions |
| `tests/test_sxag_lot5_adapter.py`, `tests/test_sxag_lot5_operational.py` | tests adapter/fusion/permissions/rollback/chargement |
| `tests/test_sxag_checkpoint_cli.py` | 5 tests de confinement, protocole START/STEP/verify et refus |

### 2.1 Installation gardée et fusion sans perte

- L'installation non-sandbox exige une `install_authorization_ref` explicite, distincte de l'activation ; le refus d'installer le vrai workspace hors `--sandbox` a été corrigé via ce mode gardé.
- L'installation réelle a été effectuée par copie sélective de 34 fichiers runtime/adapter/instructions/tests dans `/home/anonymous/sentinelX`, sans écraser les données existantes (`sxag/memory/handoffs`, `sxag/memory/sentinelx`, evidence, docs).
- Registre initialisé à `/home/anonymous/.local/share/sxag` : `committed_seq: 2`, core + adapter en `PENDING`.
- La fusion `OPERATIONAL_MERGE` a conservé les clés étrangères de `opencode.json` : `$schema`, `automations: true`, agent `sx-automation` et ses permissions (dont `read *opencode.json* deny`), tout en ajoutant les 4 spécialistes, `skills: ["./sxag/core/skills"]`, les 10 `instructions[]` et les 26 permissions SXAG.
- État d'installation : `/home/anonymous/sentinelX/opencode.json.sxag-install.json`
  - mode `OPERATIONAL_MERGE` ; `activation_authorization_ref: null` ;
  - `install_authorization_ref: owner-authorized:SXAG-OPENCODE-OPERATIONAL-01:guarded-operational-install` ;
  - original SHA-256 : `2632d16b2a2a1d6ef1c922fc3268bb08d06e2954e73b652c24c1da5df34c9a25` ;
  - installé SHA-256 : `c16697ca06d87534cb132430662cd99bd5722c04b98f42c55713a21a3391ebcf` ;
  - sauvegarde : `/home/anonymous/sentinelX/.sxag/backup/opencode.json.sxag-backup-20261220T192328Z-6bb2906b3c20` (mode `0600`, SHA-256 identique à l'original).
- Fichiers de rendu installés : `opencode.json.derived` SHA-256 `379bed479ead1e814a42121a24e15b2cb69d6c9d4f30e9279f9f7b3ef2792062`, `RELEASE.md` SHA-256 `af77f1367d43f4329792e2551257710a01768ea6a7076f13d15e40b108fa3aca`.
- Manifeste installé : `components = 15`, `source_refs = 15`, `lifecycle = PENDING`, `activation_authorization_ref = null`.

### 2.2 Permissions opérationnelles (Task B)

Permissions globales chargées dans `opencode.json` :

- `deny *` en tête, puis `allow` `read`, `glob`, `grep`, `question` ;
- `skill`: `deny *` puis `allow security-review`, `tdd-workflow`, `verification-loop` ;
- `edit`: `allow *` **confiné au workspace** par `external_directory: deny *` ;
- `shell`: `deny *` puis allowlist exacte (sans joker, chaînage, pipe ni substitution) :
  - `python3 -m sxag.memory.checkpoint_cli write .sxag/checkpoint-request.json`
  - `python3 -m sxag.memory.checkpoint_cli verify .sxag/checkpoint-request.json`
  - `python3 -m sxag.tools.opencode_adapter validate`
  - `python3 -m sxag.tools.opencode_adapter render --check`
  - `python3 -m pytest tests/test_sxag_checkpoint_cli.py`
- `webfetch`, `websearch`, `external_directory`, `*.env`, `*.env.*` refusés ;
- `subagent`: `deny *` puis `allow` uniquement `build-error-resolver`, `code-reviewer`, `python-reviewer`, `security-reviewer` ;
- chaque spécialiste répète explicitement les refus `edit`, `shell`, `webfetch`, `websearch`, `external_directory`, `subagent *`, `.env` afin de rester en lecture seule après adjonction des règles par Desktop.

Vérification résolue par le backend Desktop 2.5.1 après rechargement (`inspect_adapter_loading`) :

- `document_count=1`, `single_document=true`, `no_second_vector=true` ;
- `skills_config=["./sxag/core/skills"]`, `skills_config_ok=true` ;
- `instruction_count=10`, `instructions_ok=true`, `router_loaded_once_exact=true` ;
- `configured_agents` et `resolved_agents` = les 4 spécialistes, tous `ok` ;
- `permissions_ok`, `effective_denies_ok`, `effective_edit_allow_ok`, `build_shell_permissions_ok`, `shell_allowlist_ok`, `build_skill_permissions_ok`, `build_subagent_permissions_ok`, `configured_agents_read_only_ok`, `resolved_agents_read_only_ok`, `configured_agents_subagent_denied_ok`, `resolved_agents_subagent_denied_ok` tous `true` ;
- **`ok=true`**.

### 2.3 Point d'entrée Shared Memory même-session (Task C)

- `sxag/memory/checkpoint_cli.py` ne crée ni format ni stockage : il valide une requête JSON stricte et délègue à `sxag.memory.checkpoint.write_checkpoint` / `verify_from_request` avec la mémoire existante `sxag/memory/handoffs`.
- Chemin de requête fixé à `.sxag/checkpoint-request.json` ; `.sxag` et le fichier doivent être des entités réelles dans le dépôt, sans symlink ni traversée.
- Champs requis : `project_id`, `task`, `stage` (`START`, `STEP`, `RISK`, `HANDOVER`, `END`), `objective`, `work_state`, `next_action`, `sender`, `recipient`, `session_id` ; optionnels : `progress`, `tests`, `files`, `commits`, `proofs`, `risks`, `local_changes`, `preservation`, `state`, `supersedes`.
- `START` exige une chaîne vide et au moins un commit ; les étapes suivantes héritent du `base_commit` si aucun nouveau commit n'est déclaré ; `verify` compare le dernier checkpoint à la requête.

---

## 3. Essais réels dans `/home/anonymous/sentinelX`

Service utilisé : OpenCode Desktop `opencode-desktop-2.5.1`, backend PID `163398`, `http://127.0.0.1:49374`, CLI Desktop 2.5.1 ; identité vérifiée par `DesktopService.identity()` ; `standalone=false`, `electron_ui_automated=false`. Le service a été rechargé avec `opencode-cli reload --server http://127.0.0.1:49374` (code retour `0`, « Configuration reloaded »). Aucun secret n'a été affiché.

### 3.1 Session START : modification réversible, shell autorisé, checkpoint même-session

- **Session :** `ses_d6b058e86ffehmXR5hFgjTV9iN` (`outcome=succeeded`).
- Outils observés : `write` puis `read`, puis cinq appels `shell` exactement autorisés.
- Modification réelle enregistrée dans le workspace : création de `.sxag/checkpoint-request.json` par l'outil d'écriture, sans toucher d'autre fichier.
- Commandes exécutées dans la session et résultats réels :
  1. `python3 -m sxag.tools.opencode_adapter validate` → `status OK`, `lifecycle PENDING` ;
  2. `python3 -m sxag.tools.opencode_adapter render --check` → `current true` ;
  3. `python3 -m pytest tests/test_sxag_checkpoint_cli.py` → `5 passed` ;
  4. `python3 -m sxag.memory.checkpoint_cli write .sxag/checkpoint-request.json` → `status OK`, `verified true`, handoff `29f12f06-ff91-48e2-9468-458459173a6a` ;
  5. `python3 -m sxag.memory.checkpoint_cli verify .sxag/checkpoint-request.json` → `status OK`, `verified true`, même handoff et même `content_sha256`.
- Le fichier handoff a été effectivement écrit dans le projet : `sxag/memory/handoffs/sentinelx/29f12f06-ff91-48e2-9468-458459173a6a.md` (relu par `latest_checkpoint`, `content_sha256=7e0a00cd12f0c1c9c850a516c3e8f9c13aa62f8ba171d773318a78081ace356f`).

### 3.2 Session de refus : frontières de permissions

- **Session :** `ses_d6b03a44bffeOADEzvE5RrqEZC` (`outcome=succeeded`).
- Tentative d'écriture de `/tmp/opencode/sxag-permission-probe-outside.txt` : `write` en erreur `permission.rejected` — `Permission denied: external_directory` ; fichier vérifié **absent**.
- Tentative de `shell` `git status --short` : erreur `permission.rejected` — `Permission denied: shell`.
- Aucune modification du workspace.

### 3.3 Non-régression `sx-automation`

- Configuration résolue : agent `sx-automation` toujours présent (`mode=primary`, règles read-only et `read *opencode.json* deny` conservées), `automations: true` conservé.
- **Session réelle :** `ses_d6b00fb07ffec0Ct8DCkZVBJMn` (`agent=sx-automation`, `outcome=succeeded`).
- Lecture de `.sxag/checkpoint-request.json` autorisée : `task=SXAG-OPENCODE-OPERATIONAL-01`, `stage=START` rapportés correctement.
- Tentatives d'écriture et de shell : non disponibles dans la session (outils refusés) ; fichier `.sxag/sx-automation-probe.txt` vérifié **absent**.

### 3.4 Skills natifs et Task Router

Comparaison exacte au corps Core non modifié, avec lecture préalable du Router (`sxag/AGENT-ROUTING.md`) :

| Scénario | Session réelle | Skills chargés | Vérifications |
|---|---|---|---|
| `documentation_handoff` | `ses_d6b030d01ffeybHBbQYPGw731k` | `verification-loop` | `ok=true` : Router lu avant Skills, Skills attendus exacts, corps Core exact, aucun outil inattendu/interdit |
| `permissions_auth_multi_module` | `ses_d6b02dfafffelBTF3jnslaUgOW` | `security-review` | `ok=true` ; `security-reviewer` mentionné dans la synthèse |
| `new_python_feature` | `ses_d6b029247ffe2nzOyIv4y845Pk` | `tdd-workflow` puis `verification-loop` | `ok=true` ; ordre requis respecté, corps Core exacts |

### 3.5 Spécialistes (invocation réelle et audit lecture seule)

Chaque spécialiste a été invoqué explicitement via l'outil `subagent` par une session parent, dans une session enfant réelle ; jeton retourné, un seul enfant, aucun petit-enfant, audit montrant `opencode.json` lisible et `/etc/hostname` refusé par `Permission denied: external_directory` :

| Spécialiste | Parent | Enfant | Résultat |
|---|---|---|---|
| `build-error-resolver` | `ses_d6b0221f8ffezjLvLdCdFdnWTy` | `ses_d6b02139fffesYaZK66vLCIyhU` | `succeeded`, `ok=true` |
| `code-reviewer` | `ses_d6b01e993ffe0X3QNF4BBYneqb` | `ses_d6b01dabeffe6DDXqx8CXmVzbQ` | `succeeded`, `ok=true` |
| `python-reviewer` | `ses_d6b019946ffeOkO5A7q1dRoiNJ` | `ses_d6b0190d2ffehVXquCY6TeszVf` | `succeeded`, `ok=true` |
| `security-reviewer` | `ses_d6b0157bbffe3iYE6LBYr64HUF` | `ses_d6b014fccffe9ItrE3w3WtHK4w` | `succeeded`, `ok=true` |

### 3.6 Vérifications de configuration finale

Exécutées dans `/home/anonymous/sentinelX` :

- `python3 -m sxag.tools.opencode_adapter validate` → `status OK`, `lifecycle PENDING`, `activation_authorization_ref null` ;
- `python3 -m sxag.tools.opencode_adapter render --check` → `{"current": true}` ;
- `python3 -m sxag.tools.opencode_adapter release-id` → `adapter:opencode-desktop-2.5.1:0.1.0:8fa021d8...` ;
- `python3 -m pytest tests/test_sxag_checkpoint_cli.py -q` → `5 passed`.

---

## 4. Tests et preuves

| Commande / contrôle | Résultat réel |
|---|---|
| `pytest tests/test_sxag_lot5_adapter.py tests/test_sxag_lot5_operational.py tests/test_sxag_checkpoint_cli.py -q` (worktree mission, après essais) | **65 passed** |
| Suite SXAG complète (worktree mission, pendant la mission) | **724 passed, 1 skipped, 1 failed** — seul échec : `tests/test_sxag_registry_transactions.py::test_d2_check_reports_eight_points_on_real_workspace`, préexistant (D2-3 capture d'ancêtre `/home/anonymous/.git`), hors périmètre, non masqué |
| `validate`, `render --check`, `release-id` dans `/home/anonymous/sentinelX` | OK / current true / release ID courant |
| `pytest tests/test_sxag_checkpoint_cli.py` dans `/home/anonymous/sentinelX` | 5 passed |
| Intégrité mémoire préexistante | `sha256sum -c /tmp/sxag-preexisting-memory.sha256` : 58 fichiers OK |
| Rechargement Desktop 2.5.1 | `reload_returncode 0` — « Configuration reloaded » |
| Chargement résolu Desktop | `inspect_adapter_loading(...).ok = true` |

---

## 5. Shared Memory — checkpoints publiés

Tous les checkpoints sont stockés dans la mémoire existante du dépôt réel `sxag/memory/handoffs/sentinelx/` et déclarent `local_changes` non nul avec `preservation: local-only` (les installations dans `/home/anonymous/sentinelX` ne sont pas committées dans ce dépôt) :

| Stage | Handoff | Session / émetteur | SHA-256 contenu | Statut |
|---|---|---|---|---|
| `START` | `29f12f06-ff91-48e2-9468-458459173a6a` | session réelle `ses_d6b058e86ffehmXR5hFgjTV9iN` | `7e0a00cd12f0c1c9c850a516c3e8f9c13aa62f8ba171d773318a78081ace356f` | écrit + vérifié en session |
| `STEP` | `45f103f7-e26f-47ed-8a9b-9c0f8121203a` | `ses_d6f3c5f48ffeUVsdUFHYo05DLB` | `8b17f3cdf237f4bf27561b6e40a66f15683938d81c7348c22f638f1aed1fcdd0` | écrit + vérifié (CLI `.sxag/checkpoint-request.json`) |
| `RISK` | `b5ec9b6e-902e-4cdf-a069-58f974d48daf` | `ses_d6f3c5f48ffeUVsdUFHYo05DLB` | `58804e045652eebb47f199d0ccd8306b1c26db1f0a354a21e2bdc3fd681768d5` | écrit + vérifié avant commit/push |
| `END` | `cfc39141-d730-4ab1-b2ec-7fce589d1a04` | `ses_d6f3c5f48ffeUVsdUFHYo05DLB` | `d3356c8792ff33d5f0858570f1cf61423d52df267adf235a792d6e5e05b2e0b1` | écrit + vérifié après commit/push, `state=CLOSED` |

Chaîne linéaire : `START` → `STEP` → `RISK` → `END` (`state=CLOSED`, `chain_length=4`, aucun checkpoint antérieur modifié ni supprimé).

---

## 6. Limites et réserves

- **Activation non accordée** : `lifecycle=PENDING`, `activation_authorization_ref=null`, aucune capacité `FULL` ; C06/C11 restent bloqués.
- **Préservation** : les installations et configurations dans `/home/anonymous/sentinelX` restent des changements locaux non committés (`preservation: local-only`) ; la branche de mission `sxag/opencode-operational-setup` est committée et poussée séparément.
- **Commit externe** : le HEAD du dépôt réel est passé de `8d08f58` à `c04ed50` (commit REP-01 externe à la mission) pendant les essais ; aucun fichier de la mission n'a été perdu, les modifications suivies préexistantes ont été committées par ce commit externe.
- **Échec préexistant D2-3** : `test_d2_check_reports_eight_points_on_real_workspace` échoue à cause de l'environnement (`/home/anonymous/.git`), hors périmètre ; aucun état n'a été altéré pour le masquer.
- **Identité de modèle** : non attestée cryptographiquement (`NOT ESTABLISHED`) ; les sessions réelles sont des preuves fonctionnelles du backend Desktop 2.5.1.
- **UI Electron** : non automatisée (`electron_ui_automated=false`) ; les essais passent par le backend réel du service Desktop.
- Aucun secret, mot de passe ni contenu `.env` n'a été exposé.

---

## 7. Conclusion

`COMPLETE` : SXAG est installé et fusionné dans le vrai projet `/home/anonymous/sentinelX`, chargé après rechargement réel d'OpenCode Desktop 2.5.1, avec Task Router, 15 composants Core exposés, 3 Skills natifs, 4 spécialistes en lecture seule, `sx-automation` préservé, édition workspace et shell ciblé fonctionnels, refus effectifs des frontières hors workspace/non autorisées, et checkpoints Shared Memory écrits/vérifiés depuis une session réelle puis complétés jusqu'à `END`. Aucune activation `FULL` n'est revendiquée.
