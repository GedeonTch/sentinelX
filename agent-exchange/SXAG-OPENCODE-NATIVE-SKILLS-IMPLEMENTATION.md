# SXAG-OPENCODE-SKILLS-01 — Skills natifs OpenCode Desktop 2.5.1

**Date :** 2026-12-17  
**Mission :** `SXAG-OPENCODE-SKILLS-01`  
**Branche de travail :** `sxag/opencode-native-skills`  
**Base :** `e3d707ab87db7aba1e263a5872f48a03df40198a` (`sxag/lot-5-desktop-2.5.1-validation`)  
**Commit d'implémentation :** `2838c830438cda2d226acb0db0354afdda1e9ba2` (poussé sur `origin/sxag/opencode-native-skills`)  
**Acteur :** `agent:deepseek`  
**Modèle déclaré par l'environnement d'exécution :** `opencode/deepseek-v4.1-flash-free` (DeepSeek V4.1 Flash 1214 Free) ; identité du modèle non attestée cryptographiquement par le harnais (`NOT ESTABLISHED` comme preuve d'exécution).  
**Statut global :** `PARTIAL` — mécanisme natif démontré avec preuve `FUNCTIONAL` ; aucune activation, aucune capacité `FULL`, aucun merge vers `main`.

Ce rapport ne modifie pas le contenu normatif des trois Skills Core, ne touche pas aux preuves historiques du Lot 4B ou du Lot 5 et ne déclare ni acceptation propriétaire ni activation de l'adapter. `activation_authorization_ref` reste `null` et `lifecycle` reste `PENDING`.

---

## 1. Objet et méthode

La mission consistait à rendre les trois Skills Core SXAG découvrables et chargeables à la demande par le mécanisme natif d'OpenCode Desktop 2.5.1, sans second système ni copie des sources :

- `sx-skill-security-review` → ID natif `security-review` ;
- `sx-skill-tdd-workflow` → ID natif `tdd-workflow` ;
- `sx-skill-verification-loop` → ID natif `verification-loop`.

La méthode suivie a été empirique puis vérifiée dans un projet isolé :

1. Confirmation sur le backend du service Desktop 2.5.1 installé (`http://127.0.0.1:49374`, `opencode v2.5.1`, CLI SHA-256 `68a16c6e3c1ee6d1872bfdc8d5f42aeedfed863cfff3fc4a69e895678d9e025b`) du schéma natif :
   - clé `skills: ["./sxag/core/skills"]` dans `opencode.json` ;
   - découverte par `GET /api/skill?location[directory]=<projet>` ;
   - corps retourné égal au contenu du `SKILL.md` après le frontmatter, sans transformation ;
   - chargement explicite par l'outil natif `skill` et par `POST /api/experimental/session/<id>/skill` ;
   - message de session natif de type `skill` ;
   - permissions évaluées dans l'ordre, dernière règle correspondante gagnante.
2. Mise à jour du renderer, du manifeste, des mappings, du README, du rendu dérivé, des tests et du harnais de vérification.
3. Démonstration réelle dans un sandbox `/tmp/opencode/sxag-native-skills-*` contenant uniquement :
   - un lien symbolique `sxag -> <dépôt>/sxag` (lecture des sources Core, aucune copie) ;
   - une copie du seul `opencode.json` dérivé à la racine du projet.
   Aucun répertoire `.opencode/skills/` ni `.opencode/agents/` n'est créé. Le sandbox est supprimé après la collecte.
4. Persistance des preuves isolées dans `sxag/evidence/lot-5/desktop-2.5.1/native-skills/`, sans modifier les preuves existantes.

Le mot de passe du service Desktop n'est jamais inclus dans les preuves.

---

## 2. Modifications apportées

| Fichier | Modification |
|---|---|
| `sxag/tools/opencode_adapter.py` | Constantes `SKILLS_CONFIG` et `SKILL_IDS` ; helper `_skill_permissions()` ordonné `deny skill *` puis trois `allow` ; validation stricte du jeu exact des trois IDs Core ; ajout de `"skills": ["./sxag/core/skills"]` au rendu ; retrait des Skills de `instructions[]` ; permissions globales et d'agents mises à jour sans toucher aux autres restrictions. |
| `sxag/adapters/opencode/manifest.json` | Nouvel `adapter_release_id` ; capacité `skills.native` passée à `PARTIAL` avec `evidence_level: FUNCTIONAL`, preuve `sxag/evidence/lot-5/desktop-2.5.1/native-skills` ; `loading_mechanism`, `instructions.load`, `permissions.declared`, `desktop.integration` et `limitations` alignés. |
| `sxag/adapters/opencode/mapping/skills.md` | Mapping natif des trois Skills, clé `skills[]`, permissions ordonnées et état `PARTIAL / FUNCTIONAL`. |
| `sxag/adapters/opencode/mapping/agents.md` | Permissions d'agents : `skill` limité aux trois IDs, restrictions conservées, état de preuve inchangé pour l'invocation d'agent. |
| `sxag/adapters/opencode/README.md` | Documentation du vecteur unique, des 15 composants et de la limite d'auto-invocation. |
| `sxag/adapters/opencode/rendered/opencode.json.derived` | Rendu régénéré : `skills`, 9 entrées `instructions[]` (dont `RELEASE.md`), permissions skill ordonnées. |
| `sxag/adapters/opencode/rendered/RELEASE.md` | Rendu régénéré avec le nouvel `adapter_release_id`. |
| `tests/test_sxag_lot5_adapter.py` | Attentes mises à jour (9 instructions / 8 références Core, `skills`, permissions globales et agents) ; ajout du test de refus d'un jeu de Skills Core inattendu. |
| `sxag/harness/desktop.py` | `load_project()` expose la clé projet `skills` résolue par le backend. |
| `sxag/harness/operational.py` | `expected_instruction_texts()` exclut les Skills ; `inspect_adapter_loading()` vérifie `skills`, l'ordre et la liste blanche des permissions `skill` pour la configuration globale, `build` et les quatre agents ; ajout de `expected_skill_permissions()` et `skill_permissions_ordered()`. |
| `sxag/harness/functional.py` | Limitation mise à jour ; tuple de permissions aligné ; C02 et C12 intègrent les contrôles `skill` natifs. |
| `sxag/harness/native_skills.py` | Nouveau harnais reproductible de collecte des preuves natives (découverte, comparaison exacte, chargement API et outil, refus d'un skill tiers, absence d'injection automatique, permissions résolues). |
| `tests/test_sxag_lot5_operational.py` | Tests de l'extraction exacte du corps, de l'ordre et de la liste blanche des permissions, et de l'intégrité de la preuve native. |

**Sources Core non modifiées :**

| Skill | SHA-256 du `SKILL.md` source |
|---|---|
| `security-review` | `1c875c2a17176afa0396211300a6c48a14707884d0c4c18dfd6bfdc54803afd5` |
| `tdd-workflow` | `92bbfa0b232b06829da873b837fa7411dd3f73b7835322604bed80cea35f4e75` |
| `verification-loop` | `0be0ed2cbb0bb1af49435ca4f58ea1a0ce3d629ab415739f50b1e8fee35c60e3` |

**Identifiants de release :**

- `core_release_id` : `core:0.1.0:155b30c1ea70454bdfbee046308119f021b30e365f808d2896bec60fd2696d26` (inchangé) ;
- `adapter_release_id` : `adapter:opencode-desktop-2.5.1:0.1.0:4c5cbfc511f7cfe8a55b2f7057f07ad6e8d837ea9bbefaf9b6e11152ca999a53` ;
- `config_sha256` du rendu : `301fc5e1c3ad82c7864ebe5d13db53d7a8c953e15b245e75434e8549da1ec44d`.

---

## 3. Permissions

La permission globale et celles des quatre agents SXAG appliquent la même liste ordonnée :

```json
[
  {"action": "skill", "resource": "*", "effect": "deny"},
  {"action": "skill", "resource": "security-review", "effect": "allow"},
  {"action": "skill", "resource": "tdd-workflow", "effect": "allow"},
  {"action": "skill", "resource": "verification-loop", "effect": "allow"}
]
```

Les agents conservent en plus `{"action": "subagent", "resource": "*", "effect": "deny"}` et les restrictions globales suivantes restent en place : `edit`, `shell`, `webfetch`, `websearch`, `subagent`, `external_directory` et lecture des fichiers `*.env` / `*.env.*`.

**Résolution observée sur le backend Desktop 2.5.1 :**

| Portée | Règles `skill` résolues | Ordre / liste blanche | Restrictions |
|---|---|---|---|
| Global | 4 règles attendues | conformes | toutes présentes |
| `build` (primaire) | 4 règles attendues + `deny skill browser` ajouté par le défaut built-in | conformes | toutes présentes |
| `build-error-resolver` | 4 règles attendues (global + agent) + `deny skill browser` | conformes | toutes présentes après fusion |
| `code-reviewer` | idem | conformes | toutes présentes après fusion |
| `python-reviewer` | idem | conformes | toutes présentes après fusion |
| `security-reviewer` | idem | conformes | toutes présentes après fusion |

Les quatre agents sont résolus en `mode: subagent`, avec des permissions déclarées identiques (`skill` + `subagent deny`) et des permissions effectives fusionnées conservant les refus globaux. OpenCode réévalue les règles dans l'ordre : aucun `allow` hors des trois IDs n'est présent, et aucun `deny` postérieur ne neutralise les trois `allow`.

**Enforcement empirique dans une session réelle :**

- les appels outil `skill` pour `security-review`, `tdd-workflow` et `verification-loop` terminent en `status: completed` avec le bon `input: {"id": "<id>"}` ;
- l'appel outil `skill` pour le skill built-in `browser` est refusé par `{"type": "permission.rejected", "message": "Permission denied: skill"}`, avec contenu vide ;
- l'enforcement à l'intérieur de l'exécution propre à chaque agent subagent n'est pas revendiqué (`NOT TESTED`) ; les permissions des quatre agents sont inspectées et résolues, et l'enforcement outil est prouvé dans la session primaire `build`.

---

## 4. Résultats réels des trois Skills

**Preuve :** `sxag/evidence/lot-5/desktop-2.5.1/native-skills/native-skills-evidence.json`  
**Manifeste :** `sxag/evidence/lot-5/desktop-2.5.1/native-skills/manifest.json`  
**SHA-256 de la preuve :** `a010e9e981739617422cb884dc74d2da4d3c50a84ce97715dd5cbf276c47f927`  
**Run ID :** `e8c989c5-46e6-45c3-93d9-a68222aee373`  
**Statut de vérification :** `FUNCTIONAL` — `all_checks_ok: true` (13/13 contrôles).

### 4.1 Découverte native et comparaison exacte avec le Core

La requête `GET /api/skill?location[directory]=<sandbox>` a nécessité 3 tentatives de découverte (scan asynchrone) et retourné les built-ins `opencode`, `report`, `browser` ainsi que les trois Skills SXAG. Ces derniers sont retournés une seule fois chacun ; le chemin retourné résout vers le fichier Core dans le sandbox via le lien symbolique.

| Skill | Chemin découvert | Taille corps | SHA-256 corps Core = contenu API | Fichier Core SHA-256 | Égalité exacte |
|---|---|---:|---|---|---|
| `security-review` | `/tmp/opencode/sxag-native-skills-85pvc2fw/sxag/core/skills/security-review/SKILL.md` | 10914 | `5f2bab336e1e1c14fa5a0c47593106621e114bf59e51046d86d64ad2f3ed8ec6` | `1c875c2a17176afa0396211300a6c48a14707884d0c4c18dfd6bfdc54803afd5` | oui |
| `tdd-workflow` | `/tmp/opencode/sxag-native-skills-85pvc2fw/sxag/core/skills/tdd-workflow/SKILL.md` | 12142 | `998a91bdeb15d00bf970993a534a2df4debc5aa8a5134267b607cd2aa696054a` | `92bbfa0b232b06829da873b837fa7411dd3f73b7835322604bed80cea35f4e75` | oui |
| `verification-loop` | `/tmp/opencode/sxag-native-skills-85pvc2fw/sxag/core/skills/verification-loop/SKILL.md` | 9815 | `daf830b7c4dbfaa3c07d4e2c696abb0cef5937183b02a112ad0303ad408f99bc` | `0be0ed2cbb0bb1af49435ca4f58ea1a0ce3d629ab415739f50b1e8fee35c60e3` | oui |

La comparaison est effectuée octet pour caractère avec le corps extrait du `SKILL.md` après frontmatter : `raw.split("---", 2)[2][1:]` (un seul saut de ligne initial retiré), qui est exactement la représentation retournée par le backend. Aucune ligne du contenu normatif n'est modifiée.

### 4.2 Chargement explicite par l'API native de session

Session `ses_d7e821a54ffeOHRuDviomVTc6k`, créée avec `initial_messages_count = 0` et `initial_skill_messages = 0`. La requête `POST /api/experimental/session/<id>/skill` avec `{"id": "<skill>", "resume": false}` produit un message natif `type: "skill"` par Skill, chacun ajoutant exactement un message.

| Skill | Message ID | Type | `skill` / `name` | Longueur texte | SHA-256 texte = corps Core | Égalité |
|---|---|---|---|---:|---|---|
| `security-review` | `msg_2817de5bd001BzTPOVtABl0u1c` | `skill` | `security-review` | 10914 | `5f2bab336e1e1c14fa5a0c47593106621e114bf59e51046d86d64ad2f3ed8ec6` | oui |
| `tdd-workflow` | `msg_2817de5ce0011Lxny6OPFnw4vs` | `skill` | `tdd-workflow` | 12142 | `998a91bdeb15d00bf970993a534a2df4debc5aa8a5134267b607cd2aa696054a` | oui |
| `verification-loop` | `msg_2817de5e300107hP2ndeTu5Ep9` | `skill` | `verification-loop` | 9815 | `daf830b7c4dbfaa3c07d4e2c696abb0cef5937183b02a112ad0303ad408f99bc` | oui |

### 4.3 Chargement explicite par l'outil natif `skill`

Trois sessions réelles `build` distinctes ont demandé explicitement l'outil `skill` pour chaque identifiant. Chaque appel s'est terminé avec `status: completed`, l'entrée `{"id": "<id>"}` et un contenu d'outil préfixé par `<skill_content name="<id>">\n# Skill: <id>\n`, contenant le corps Core non modifié et les métadonnées de répertoire Core attendues (`truncated: false`).

| Skill | Session | Statut outil | Entrée | Taille sortie outil | SHA-256 sortie outil | Corps Core présent non modifié | Préfixe / répertoire |
|---|---|---|---:|---:|---|---|---|
| `security-review` | `ses_d7e821a10ffe3PIEGBl0JaF49V` | `completed` | `{"id": "security-review"}` | 11254 | `4e3b92c0919675d8fdbf8e83ba636098e011805244bce6fc4b10524179ac680f` | oui (offset 64) | oui / oui |
| `tdd-workflow` | `ses_d7e82080bffe05pk8PcFaSLwGC` | `completed` | `{"id": "tdd-workflow"}` | 12473 | `cfc3b61b94e54ca6915c3d2742ec92278c418b87777a6e8f577fc6a810ec8772` | oui (offset 58) | oui / oui |
| `verification-loop` | `ses_d7e81eda7ffedtWZfnsea6RGtP` | `completed` | `{"id": "verification-loop"}` | 10161 | `686ba363619ecb98835ad1ec456658ce3b75d31683158c1ec04b6e309249aed9` | oui (offset 68) | oui / oui |

### 4.4 Absence d'injection automatique

- Le rendu ne place plus aucun Skill dans `instructions[]` : 9 entrées, aucune référence `skills/`, et 8 références Core (documents, rule, templates).
- À la création de la session `ses_d7e81c201ffegZBQZuaaLagmX4`, `initial_messages_count = 0` et `initial_skill_messages = 0`.
- Après un prompt simple sans demande de Skill (`"Reponds uniquement par OK. N'utilise aucun outil et ne charge aucun skill."`), l'issue est `succeeded`, les types de messages sont `user`, `assistant`, `idle`, avec :
  - `skill_messages = 0` ;
  - `skill_tool_calls = 0` ;
  - aucun bloc `<skill_content` dans les messages ;
  - aucun marqueur de première ligne des trois corps Core présent.
- Limite de portée : le prompt système interne du provider n'est pas exposé par l'API ; l'absence d'injection automatique est établie par la configuration (`skills` hors `instructions[]`) et par l'absence de tout contenu Skill dans les messages de session avant demande explicite.

### 4.5 Refus d'un skill hors liste blanche

Avec le même projet isolé, l'outil `skill` appelé sur `browser` (skill built-in découvert par `/api/skill` mais non autorisé) retourne :

```json
{
  "status": "error",
  "input": {"id": "browser"},
  "error": {"type": "permission.rejected", "message": "Permission denied: skill"},
  "content": []
}
```

La session se termine `succeeded` après que l'agent a rapporté le refus réel sans contenu chargé.

---

## 5. Tests et validations

| Vérification | Résultat |
|---|---|
| `venv/bin/python -m pytest tests/test_sxag_lot5_*.py -q` | `47 passed` |
| `venv/bin/python -m sxag.tools.opencode_adapter validate` | `status: OK`, `lifecycle: PENDING`, `activation_authorization_ref: null`, release `…4c5cbfc5…` |
| `venv/bin/python -m sxag.tools.opencode_adapter render --check` | `current: true` |
| `git diff --check` | aucun problème |
| Harnais natif `venv/bin/python -m sxag.harness.native_skills --actor-ref agent:deepseek` | `all_checks_ok: true`, `verification_status: FUNCTIONAL` |
| Preuve native liée à l'adapter | SHA-256 preuve = manifeste = `a010e9e981739617422cb884dc74d2da4d3c50a84ce97715dd5cbf276c47f927` |

Les tests ajoutés couvrent : extraction exacte du corps des trois `SKILL.md`, ordre `last-match-wins` et refus d'un `allow` hors liste blanche, intégrité et complétude de la preuve native liée au `adapter_release_id`.

---

## 6. Limites et non-revendications

- **`PARTIAL` :** la découverte, le chargement explicite (outil `skill` et API native), la comparaison exacte au Core et le refus hors liste blanche sont prouvés sur le backend Desktop 2.5.1 ; **l'auto-invocation n'est pas activée ni revendiquée**.
- **UI Electron non scriptée :** la mention directe `@<id>` dans l'UI n'est pas testée séparément ; les chemins prouvés sont l'outil natif `skill` et l'API de session.
- **Prompt système interne non observable :** l'absence d'injection automatique est établie par la configuration et les messages de session, pas par une capture de requête provider.
- **Enforcement par agent :** les permissions des quatre agents sont résolues et inspectées ; l'invocation effective de chaque agent subagent n'est pas exécutée dans cette mission (`NOT TESTED`).
- **Built-ins OpenCode :** `/api/skill` retourne aussi `opencode`, `report` et `browser` ; la politique SXAG les refuse par défaut. Le refus est prouvé empiriquement pour `browser`.
- **Aucune activation :** `adapter_release_id` reste `PENDING`, `activation_authorization_ref` reste `null`, aucune capacité `FULL` n'est produite, aucun merge vers `main` n'est effectué.
- **Preuves historiques intactes :** les RunResult et preuves Lot 4B / Lot 5 existants (dont `5645e0e6-8db7-44db-a892-32b768c7e850`) ne sont pas réécrits ; C06 et C11 y restent `BLOCKED`.
- **Shared Memory :** les checkpoints de cette mission sont consignés séparément ; des handoffs historiques non suivis invalides dans le projet `sentinelx` empêchent la lecture globale normale du projet. Ils n'ont pas été modifiés ni supprimés.

---

## 7. Statut et suite

```text
skills.native            : PARTIAL / FUNCTIONAL
SXAG-OPENCODE-SKILLS-01  : PARTIAL (livraison technique, sans activation)
BLOCKED                  : aucun blocage résiduel du mécanisme natif dans le périmètre démontré
```

**Décision propriétaire attendue :** examiner la démonstration native et décider séparément de l'activation de l'adapter, de l'auto-invocation éventuelle et de la suite du Lot 5 / Lot 6. Le présent livrable ne réalise aucune de ces décisions.
