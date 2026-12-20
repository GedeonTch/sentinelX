# LOT-5-RENDERER-PREPARATION-KIRO-ADDENDUM.md

**Agent :** Kiro (modèle Auto — identité non certifiable : `NOT ESTABLISHED`)
**Date :** 2026-12-12
**Statut :** `ADDENDUM DOCUMENTAIRE — LOT 5 NON AUTORISÉ`
**Document source :** `LOT-5-RENDERER-PREPARATION-KIRO.md`, commit `4e85fad3c0374ed636f90c99548e5b829c81d3f9`
**Branche cible :** `sxag/migration-2026-12-11`

> Le document source reste inchangé (déjà référencé par son commit). Ce fichier est un addendum séparé. Il ne modifie ni C8, ni A1, ni R8, ni le Lot 4A.

---

## 1. Trois corrections obligatoires

### 1.1 Correction A — Statut du Registry (Lot 3)

**Incohérence dans le document source :** §7.1 présentait le Lot 3 comme « en revue ».

**Statut correct :** Le Lot 3 est `ACCEPTÉ AVEC RÉSERVES` par le propriétaire.

| Élément | Valeur corrigée |
|---|---|
| `sxag/registry/` | Présent et accepté avec réserves |
| Revue Copilot Lot 3 | Complétée |
| Statut Registry | `ACCEPTED WITH RESERVATIONS` |
| Impact sur Lot 5 | Registry disponible pour l’enregistrement de l’`adapter_release_id` dès l’ouverture du Lot 5 |

Les réserves éventuelles du Lot 3 ne bloquent pas le Lot 5 : l’enregistrement de l’`adapter_release_id` utilise la procédure PREPARE/COMMIT de `sxag/registry/registry.py` telle que livrée.

### 1.2 Correction B — D14 (implémenteur et reviewer)

**Incohérence dans le document source :** §1.2 indiquait « D14 à confirmer ».

**Statut correct :** D14 est tranchée.

| Rôle | Acteur |
|---|---|
| Implémenteur (R8 §17.1 rôle 1) | Freebuff |
| Reviewer indépendant (R8 §17.1 rôle 4) | Copilot |
| Auteur du manifest (R8 §17.1 rôle 2) | À déclarer nommément par l’implémenteur |
| Préparateur du rapport (R8 §17.1 rôle 3) | Auteur du run Lot 5 |
| Approbateur propriétaire (R8 §17.1 rôle 5) | Propriétaire |

Rappel contractuel (R8 §17.1) : l’auteur du manifest ne peut pas être reviewer du run qui l’évalue. Freebuff (implémenteur) ne s’auto-accepte jamais. Copilot (reviewer) est distinct de Freebuff.

### 1.3 Correction C — D3 (tuple pilote)

**Incohérence dans le document source :** §3.1 indiquait `interface_context: CLI` et ne mentionnait pas D3.

**Statut correct de D3 :**

| Élément | Valeur |
|---|---|
| D3 | Proposée, acceptée en principe par le propriétaire — **pas encore définitivement gelée** |
| Tuple candidat | Linux Mint 22.1, base Ubuntu 24.04 noble, kernel 7.0.0-43-generic, x86_64, OpenCode Desktop 2.4.5 |
| Interface pilote | **Desktop** (prioritaire, remplace CLI comme cible principale) |
| Permissions effectives | `NOT VERIFIED` — à vérifier sur le tuple exact |
| Impact sur Lot 5 | `interface_context` = `Desktop` dans le manifeste |
| Impact sur Lot 4B | D3 doit être définitivement gelée avant le Lot 4B |

D3 ne conditionne jamais le démarrage du Lot 5 (C8 §5.2 colonne 1) : le Lot 5 peut avancer avec le tuple candidat non gelé.

---

## 2. Interface Desktop 2.4.5 : analyse mécanique

### 2.1 Distinction CLI / Desktop

OpenCode 2.4.5 propose trois interfaces : CLI/TUI, Desktop (application native Electron/Tauri) et Web. Ces interfaces **partagent le même moteur « Core »** et le même schéma de configuration `opencode.json(c)`.

| Point | CLI 2.4.5 | Desktop 2.4.5 | Statut de la différence |
|---|---|---|---|
| Moteur agent | Identique | Identique | DOCUMENTARY — sources officielles |
| Chargement de `opencode.json(c)` | Oui | Oui | DOCUMENTARY |
| Chargement de `AGENTS.md` | Oui | Oui | DOCUMENTARY |
| Chargement des agents `opencode.json` | Oui | Oui | DOCUMENTARY |
| Chargement des skills | Oui | Oui | DOCUMENTARY |
| Chargement des rules | Via `instructions` | Via `instructions` | DOCUMENTARY |
| Chemin de config global | `~/.config/opencode/` | `~/.config/opencode/` | DOCUMENTARY |
| Chemin de config projet | `opencode.json(c)` ou `.opencode/opencode.json(c)` | Idem | DOCUMENTARY |
| Procédé de découverte des skills | Identique | Identique | DOCUMENTARY |
| Navigateur intégré (v2.4.0+) | Non | Oui | DOCUMENTARY |
| Interface graphique à onglets | Non | Oui | DOCUMENTARY |
| Thèmes visuels | Non | Oui (35+ thèmes depuis v2.4.3) | DOCUMENTARY |
| Automations (v2.4.3+) | Partiel | Oui — volet dédié | DOCUMENTARY |

**Conclusion préliminaire DOCUMENTARY :** le mapping des 15 composants Core vers les mécanismes de chargement de `opencode.json` est **identique** pour CLI et Desktop. La distinction pilote porte sur les **permissions effectives** (Desktop peut avoir des politiques de sécurité différentes pour les accès système), la **procédure d’inspection** (inventaire de l’interface graphique) et le **contexte d’éxecution** (processus Electron vs processus CLI). Ces points restent `NOT VERIFIED` sur Desktop 2.4.5.

### 2.2 Version 2.4.5 — changelog vérifié

La version 2.4.5 a été publiée le 4 décembre 2026. Le changelog officiel ([opencode.ai/changelog](https://opencode.ai/changelog)) ne liste pas les notes détaillées de cette version dans la première page visible ; les versions adjacentes (2.4.4 du 3 déc., 2.4.6 du 8 déc.) ne montrent pas de changement de schéma de configuration.

| Élément | Statut |
|---|---|
| Notes détaillées de v2.4.5 | `NOT VERIFIED` — non disponibles dans le changelog paginé visible |
| Schéma `opencode.json` v2.4.5 | `NOT VERIFIED` — défaut A.2 (permissions/policies) toujours non vérifié |
| Régression de comportement entre 2.4.4 et 2.4.5 | `NOT TESTED` |

Priorité en Phase P1 : vérifier le schéma sur `opencode.ai/config.json` pour la version 2.4.5 exacte.

---

## 3. Mapping réorienté Desktop 2.4.5

### 3.1 Mécanismes de chargement OpenCode 2.4.5 (sources officielles)

Sources : documentation officielle [opencode.ai/docs/config](https://opencode.ai/docs/config), [opencode.ai/docs/agents](https://opencode.ai/docs/agents), [opencode.ai/docs/skills](https://opencode.ai/docs/skills), [opencode.ai/docs/instructions](https://opencode.ai/docs/instructions).

| Mécanisme | Clef `opencode.json(c)` | Fichiers auto-découverts | Niveau de preuve |
|---|---|---|---|
| Instructions générales | `instructions: []` | `AGENTS.md`, `CLAUDE.md` | DOCUMENTARY |
| Agents custom | `agents: {}` ou `.opencode/agents/<name>.md` | `~/.config/opencode/agents/`, `.opencode/agents/` | DOCUMENTARY |
| Skills | `skills: []` | `~/.config/opencode/skills/`, `.opencode/skills/`, `.agents/skills/` | DOCUMENTARY |
| Rules / instructions | `instructions: []` | `AGENTS.md` et fichiers déclarés | DOCUMENTARY |
| Permissions | `permissions: []` ou `agents.<id>.permissions` | — | DOCUMENTARY |

### 3.2 Matrice des 15 composants Core — Desktop 2.4.5

| # | Composant Core | Classe | Mécanisme d’injection OpenCode Desktop 2.4.5 | Clef / emplacement dans `opencode.json(c)` | Contrainte ECC | Niveau de preuve |
|---|---|---|---|---|---|---|
| 1 | `SENTINELX-COMPLIANCE.md` | root-document | `instructions` array ou `AGENTS.md` découvert | `instructions: [sxag/core/SENTINELX-COMPLIANCE.md]` | Lecture seule ; un seul chargement ; ne réécrit pas le fichier | DOCUMENTARY |
| 2 | `LICENSE` | root-document | `instructions` array | `instructions: [sxag/core/LICENSE]` | Lecture seule ; contexte | DOCUMENTARY |
| 3 | `NOTICE.md` | root-document | `instructions` array | `instructions: [sxag/core/NOTICE.md]` | Lecture seule | DOCUMENTARY |
| 4 | `README.md` | root-document | `instructions` array | `instructions: [sxag/core/README.md]` | Lecture seule | DOCUMENTARY |
| 5 | `agents/code-reviewer.md` | agent | Fichier agent Markdown dans `.opencode/agents/` ou `agents` objet | `.opencode/agents/code-reviewer.md` ou `agents: { code-reviewer: {...} }` | Mode `subagent`, invocation explicite uniquement ; pas d’auto-invocation | DOCUMENTARY |
| 6 | `agents/python-reviewer.md` | agent | Idem | `.opencode/agents/python-reviewer.md` | Idem | DOCUMENTARY |
| 7 | `agents/security-reviewer.md` | agent | Idem | `.opencode/agents/security-reviewer.md` | Idem | DOCUMENTARY |
| 8 | `agents/build-error-resolver.md` | agent | Idem | `.opencode/agents/build-error-resolver.md` | Idem | DOCUMENTARY |
| 9 | `skills/verification-loop/SKILL.md` | skill | `SKILL.md` dans `.opencode/skills/verification-loop/` | Découvert auto depuis `.opencode/skills/` | Texte complet chargé par `skill` tool ; pas de troncature silencieuse | DOCUMENTARY |
| 10 | `skills/security-review/SKILL.md` | skill | Idem | `.opencode/skills/security-review/SKILL.md` | Idem | DOCUMENTARY |
| 11 | `skills/tdd-workflow/SKILL.md` | skill | Idem | `.opencode/skills/tdd-workflow/SKILL.md` | Idem | DOCUMENTARY |
| 12 | `rules/python-sentinelx.md` | rule | `instructions` array (OpenCode n’a pas de section `rules` native ; les « rules » ECC sont injectées comme instructions) | `instructions: [sxag/core/rules/python-sentinelx.md]` | Portée et conservation de la règle ; précédence exacte à établir | DOCUMENTARY |
| 13 | `templates/LOT-PLAN-TEMPLATE.md` | template | `instructions` array ou référence depuis un skill | `instructions: [sxag/core/templates/LOT-PLAN-TEMPLATE.md]` | Catégories de rapport présentes | DOCUMENTARY |
| 14 | `templates/REVIEW-REPORT-TEMPLATE.md` | template | Idem | `instructions: [sxag/core/templates/REVIEW-REPORT-TEMPLATE.md]` | Exigences de preuve présentes | DOCUMENTARY |
| 15 | `templates/VERIFICATION-REPORT-TEMPLATE.md` | template | Idem | `instructions: [sxag/core/templates/VERIFICATION-REPORT-TEMPLATE.md]` | Format requis présent | DOCUMENTARY |

**Note sur les `rules` :** OpenCode 2.4.5 ne dispose pas d’une clé de configuration native `rules` dans `opencode.json` pour des fichiers Markdown arbitraires. Les « rules » ECC (ici `python-sentinelx.md`) sont injectées via la clé `instructions`, exactement comme les root-documents. Ce point doit être vérifié pour confirmer la précédence et l’absence de troncature (`NOT VERIFIED`).

**Note sur les skills :** OpenCode Desktop découvre automatiquement `.opencode/skills/` depuis le répertoire de travail jusqu’à la racine. Le contenu de `SKILL.md` est chargé à la demande via le `skill` tool (chargement paresseux). Le Renderer ECC devra soit placer les skills dans `.opencode/skills/`, soit les référencer via la clé `skills` dans `opencode.json`. La stratégie exacte reste `NOT VERIFIED` pour Desktop 2.4.5.

### 3.3 Chargement des instructions et de `AGENTS.md`

OpenCode Desktop charge :
1. `~/.config/opencode/AGENTS.md` (global) si présent.
2. Tous les `AGENTS.md` du répertoire de travail vers la racine du projet.
3. Les fichiers déclarés dans `instructions`.

Pour le Renderer ECC : le `SENTINELX-COMPLIANCE.md` (et les autres root-documents) sont injectés via `instructions`, pas via `AGENTS.md`. L’utilisation de `AGENTS.md` comme vecteur est possible mais doit être évaluée (risque de double chargement si le projet porte déjà un `AGENTS.md`). Statut : `NOT VERIFIED` pour Desktop.

### 3.4 Comportement du processus Desktop et runtime sous-jacent

| Point | Description | Statut |
|---|---|---|
| Processus principal | Application Electron ; le moteur agent tourne dans un processus backend | DOCUMENTARY |
| Runtime sous-jacent | Bun (bundlé avec le binaire OpenCode) | DOCUMENTARY |
| Partage de configuration avec CLI | Même `opencode.json(c)` et même répertoire `~/.config/opencode/` | DOCUMENTARY |
| Session Desktop vs session CLI | Sessions indépendantes ; même store de données par défaut | DOCUMENTARY |
| Instance unique pendant C12 | À vérifier : Desktop peut lancer plusieurs fenêtres. C12 exige une seule instance active pendant le run. | NOT VERIFIED |
| Permissions effectives (Electron sandbox) | À établir : Electron peut restreindre certains accès système | NOT VERIFIED |
| `euid` sous Desktop | À vérifier : le processus Electron s’exécute-t-il sous le même UID que l’utilisateur ? | NOT VERIFIED |
| Installation Linux (.deb, .rpm, AppImage) | Disponibles. AppImage est portable et ne nécessite pas de privilèges d’installation | DOCUMENTARY |

---

## 4. Points NOT VERIFIED et NOT TESTED

| ID | Point | Impact sur Lot 5 | Impact sur Lot 4B |
|---|---|---|---|
| NV-01 | Notes détaillées de v2.4.5 et éventuelles régressions | Moyen | Moyen |
| NV-02 | Schéma `opencode.json` exact pour v2.4.5 (défaut A.2) | Fort : mapping périmé si schéma diffère | Fort |
| NV-03 | Mécanisme de chargement des skills sous Desktop (lazy load vs eager) | Fort : stratégie de placement des skills | Fort |
| NV-04 | Précédence et troncature de la clé `instructions` pour les rules ECC | Fort : règle python-sentinelx | Fort |
| NV-05 | Prévention du double chargement sous Desktop (fenêtres multiples) | Fort : violation C12 potentielle | Fort |
| NV-06 | Permissions effectives dans le processus Electron (sandbox) | Fort : C02, C03, C04, C05, C07 | Bloquant pour `FULL` |
| NV-07 | `euid` du processus Desktop sous Linux Mint 22.1 | Moyen : C07/DEC-05 | Fort |
| NV-08 | Comportement de `AGENTS.md` vs `instructions` pour `SENTINELX-COMPLIANCE.md` | Moyen | Moyen |
| NV-09 | D3 définitivement gelée (tuple complet Linux Mint 22.1 / Desktop 2.4.5) | Nul (Lot 5 indifférent) | Bloquant |
| NV-10 | Permissions effectives sur Linux Mint 22.1, kernel 7.0.0-43-generic | Nul | Fort |

---

## 5. Conséquences sur les phases P1àP7

| Phase | Modification par rapport au document source |
|---|---|
| **P1** | Vérifier le schéma `opencode.json` v2.4.5 sur Desktop (pas seulement CLI). Statuer le défaut A.2. Vérifier le mécanisme de chargement des skills sous Desktop (NV-03). |
| **P2** | Mapping à produire pour Desktop : utiliser `instructions` pour root-documents, rules, templates ; utiliser `.opencode/agents/` pour les agents ; utiliser `.opencode/skills/` ou `skills` array pour les skills. Définir la stratégie de prévention du double chargement pour Desktop (NV-05). |
| **P3** | Procédure de rollback à décrire pour Desktop : suppression des fichiers dans `.opencode/agents/`, `.opencode/skills/`, et nettoyage de `opencode.json`. |
| **P4** | Manifeste : corriger `interface_context` = `Desktop`, `runtime_id` = identifier précis du Desktop 2.4.5 (NV-02 à résoudre avant). |
| **P5** | Inchangé. |
| **P6** | Test fail-closed : vérifier que l’interface Desktop signale le blocage (NV-05 à traiter). |
| **P7** | Revue indépendante Copilot : vérifier spécifiquement NV-05 (instances multiples) et NV-06 (permissions Electron). |

---

## 6. Conséquences pour D3 et le futur Lot 4B

| Point | État |
|---|---|
| D3 proposée | Acceptée en principe : Linux Mint 22.1, Ubuntu 24.04 noble, kernel 7.0.0-43-generic, x86_64, OpenCode Desktop 2.4.5 |
| D3 définitivement gelée | `PAS ENCORE` — les permissions effectives restent à vérifier (NV-06, NV-07, NV-10) |
| D3 bloque-t-elle le Lot 5 | Non (C8 §5.2 colonne 1) : le Lot 5 peut avancer avec le tuple candidat |
| D3 bloque-t-elle le Lot 4B | Oui : D3 doit être définitivement gelée avant le Lot 4B (C8 §5.2 ligne 4B) |
| Prérequis pour geler D3 | Vérification des permissions effectives du tuple (NV-06, NV-07, NV-10) et décision propriétaire |
| D15 (autorisation test fonctionnel) | Distincte de D3 ; exigée pour le Lot 4B, pas pour le Lot 5 |

---

## 7. Confirmation : Lot 5 non autorisé

| Condition | Statut |
|---|---|
| Lot 4A accepté par le propriétaire | `EN COURS` — Freebuff implémente, non encore accepté |
| D4 tranchée | `ACCEPTÉE` |
| D14 tranchée | `ACCEPTÉE` (Freebuff = implémenteur, Copilot = reviewer) |
| Autorisation du Lot 5 | `NON ACCORDÉE` — Lot 4A non encore accepté |

**Le Lot 5 demeure non autorisé** tant que le Lot 4A n’est pas accepté par le propriétaire (`IC-O1`, `IC-O2`, `IC-O9`).

Aucun code d’implémentation n’a été modifié par cette mission. Aucun fichier dans `sxag/core/`, `sxag/registry/`, `sxag/harness/`, ni aucun document normatif C8/R8 n’a été touché.
