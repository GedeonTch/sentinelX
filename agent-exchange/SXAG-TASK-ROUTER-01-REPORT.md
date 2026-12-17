# SXAG-TASK-ROUTER-01 — Politique de routage des missions et des agents

**Date :** 2026-12-17
**Mission :** `SXAG-TASK-ROUTER-01`
**Branche de travail :** `sxag/task-router`
**Base :** `491bc46e45d5ae634cf62249f011754bf09dff3e` (`sxag/opencode-native-skills`)
**Commit d'implémentation :** `42ee8e682bd4075cf921bef1549bcaeaeb3d06df` (poussé sur `origin/sxag/task-router`)
**Agent destinataire :** Kiro ; identité de modèle non attestée cryptographiquement (`NOT ESTABLISHED`).
**Statut final :** `IMPLEMENTATION COMPLETE` — politique documentaire et validation fonctionnelle livrées ; aucune activation, aucune capacité `FULL`, aucun merge vers `main`.

---

## 1. Objet et périmètre

Créer et valider le **SXAG Task Router**, politique légère permettant à tout agent de déterminer, pour une mission donnée :

- les documents à consulter et leur ordre de consultation ;
- les Skills à charger et le moment où leur chargement devient obligatoire ;
- les spécialistes à examiner ou à solliciter ;
- les checkpoints Shared Memory à enregistrer (`START`, `STEP`, `RISK`, `END`) ;
- les preuves minimales à fournir avant le handoff ;
- le comportement à adopter lorsque le périmètre évolue.

Travaux réalisés uniquement :

- création de `sxag/AGENT-ROUTING.md` ;
- création de `tests/test_sxag_task_router.py` pour valider les références, les déclencheurs et les scénarios ;
- rédaction du présent rapport ;
- enregistrement des checkpoints Shared Memory selon le protocole existant.

Aucun composant Core, aucun manifeste, aucun protocole Shared Memory, aucun adapter et aucune preuve historique n'ont été modifiés. Aucun moteur d'orchestration, aucune invocation automatique de spécialiste et aucune porte d'entrée externe n'ont été créés.

---

## 2. Contenu créé : `sxag/AGENT-ROUTING.md`

Le document est une politique de décision non normative, indépendante de l'éditeur, utilisable avant le démarrage d'une mission. Il précise explicitement qu'il n'est pas un composant Core, n'ajoute ni daemon, ni état, ni auto-apprentissage, et qu'en cas de conflit les références canoniques et les décisions propriétaire prévalent.

### 2.1 Consultation des documents

Ordre explicite en cinq étapes :

1. Lire les instructions applicables au dépôt et à l'environnement.
2. Identifier les documents normatifs SXAG applicables.
3. Consulter les références nécessaires à la mission.
4. Identifier les contraintes de sécurité et les critères d'acceptation.
5. Classifier la mission avant de sélectionner les Skills et spécialistes.

Le document précise que la lecture de tous les documents n'est pas exigée, que seuls les documents pertinents au périmètre réel sont consultés, que les documents historiques ne sont jamais une autorité actuelle et que l'état Git réel est vérifié avant modification.

### 2.2 Matrice des Skills

| Skill | Déclencheur obligatoire documenté | Moment |
|---|---|---|
| `tdd-workflow` | nouvelle fonctionnalité ; correction de bug ; modification du comportement d'un module ; changement d'interface ou de contrat de code ; ajout/modification de tests associés à une implémentation | avant de commencer l'implémentation concernée |
| `security-review` | credentials, secrets, authentification ; permissions, autorisations, contrôle d'accès ; réseau, protocoles, communications ; SQL, accès base de données, requêtes ; parsing XML/JSON ; chemins et système de fichiers ; HTML, templates, génération de rapports ; commandes shell, processus externes | avant de modifier l'élément concerné, y compris en cas de découverte en cours de mission |
| `verification-loop` | avant de déclarer une implémentation terminée ; avant une livraison ou un handoff ; après corrections d'échecs de tests ; avant de déclarer une correction vérifiée | aux étapes correspondantes, avec résultats réellement observés |

Le chargement est sélectif : pas de chargement de tous les Skills par défaut, conservation des Skills déjà chargés si le périmètre reste pertinent, réévaluation lors d'un nouveau fichier sensible ou d'un nouveau risque, aucun Skill d'implémentation inutile pour une mission documentaire pure. Les déclencheurs sont cumulatifs. Le chargement est explicite et ne vaut pas invocation automatique.

### 2.3 Matrice des spécialistes

| Spécialiste | Déclenchement documenté |
|---|---|
| `security-reviewer` | modification sensible impliquant plusieurs modules, ou besoin d'une revue de sécurité spécialisée |
| `python-reviewer` | code Python complexe, contrats d'interfaces Core ou problèmes de conception Python nécessitant une expertise supplémentaire |
| `build-error-resolver` | échec reproductible de tests, import, build ou environnement de développement nécessitant un diagnostic |
| `code-reviewer` | modification importante, logique complexe ou changement nécessitant une revue indépendante du code |

Règles de sollicitation documentées : pas de sollicitation systématique ; justification obligatoire par le périmètre ou un problème réel ; l'agent principal reste responsable du travail et du handoff ; le spécialiste ne reçoit que le contexte et le périmètre nécessaires ; l'intervention et le résultat sont consignés ; l'indisponibilité est déclarée sans jamais être présentée comme une revue effectuée. Les états `RECOMMENDED`, `SOLICITED`/`COMPLETED`, `FAILED`/`UNAVAILABLE` et `NOT SOLICITED` sont distingués explicitement.

### 2.4 Checkpoints Shared Memory

Le document réutilise exclusivement le protocole existant (`sxag/memory/README.md`, `sxag/memory/checkpoint.py`) sans nouveau format ni nouvelle API :

- `START` au début d'une mission acceptée, avant le travail opérationnel ;
- `STEP` après une étape significative ;
- `RISK` avant une opération risquée ou potentiellement destructive (données, configuration, permissions, Git sensible, migration, environnement ou autre travail) ;
- `END` avant le handoff final, lorsque le travail et son état réel sont documentés, sans jamais masquer un échec, une tâche incomplète ou un blocage.

La distinction entre travail terminé, partiellement terminé, bloqué et non vérifié est explicitée, ainsi que l'obligation d'enregistrer les checkpoints pendant le travail et de déclarer une `preservation` conforme à l'état Git réel.

### 2.5 Preuves de handoff et réévaluation

Le tableau des preuves minimales couvre : Git (branche, HEAD, commits, état du worktree), modifications (liste exacte des fichiers), tests (commandes et résultats), validation (contrôles applicables), Skills (Skills chargés et procédure suivie), spécialistes (sollicitations réelles et résultats), risques, Shared Memory (checkpoints et `preservation`) et conclusion (`COMPLETE`, `PARTIAL`, `BLOCKED` ou état justifié).

Les interdictions sont explicites : pas de test déclaré réussi sans exécution ; pas d'échec attendu transformé en `PASS` sans justification ; pas de spécialiste prétendument sollicité ; pas d'auto-invocation de Skill revendiquée sans preuve ; pas d'identité de modèle non vérifiée présentée comme établie ; aucun secret dans les preuves.

Le changement de périmètre impose une réévaluation en six étapes (réévaluer, charger les Skills nouvellement déclenchés, examiner les spécialistes, enregistrer `STEP`/`RISK`, conserver les Skills pertinents, vérifier avant handoff). L'exemple documentaire → fonction Python manipulant des chemins de fichiers → chargement de `tdd-workflow` et `security-review` → examen de `python-reviewer`/`security-reviewer` → checkpoints → vérifications est présent dans le document.

---

## 3. Références vérifiées

### 3.1 Skills Core

| Skill | Source vérifiée | SHA-256 observé |
|---|---|---|
| `security-review` | `sxag/core/skills/security-review/SKILL.md` | `1c875c2a17176afa0396211300a6c48a14707884d0c4c18dfd6bfdc54803afd5` |
| `tdd-workflow` | `sxag/core/skills/tdd-workflow/SKILL.md` | `92bbfa0b232b06829da873b837fa7411dd3f73b7835322604bed80cea35f4e75` |
| `verification-loop` | `sxag/core/skills/verification-loop/SKILL.md` | `0be0ed2cbb0bb1af49435ca4f58ea1a0ce3d629ab415739f50b1e8fee35c60e3` |

Les noms de frontmatter et les chemins correspondent exactement aux trois Skills référencés dans le Router.

### 3.2 Spécialistes

| Spécialiste | Source vérifiée | Configuration vérifiée |
|---|---|---|
| `security-reviewer` | `sxag/core/agents/security-reviewer.md` | `mode: subagent` dans le rendu dérivé ; nom présent dans le mapping agents |
| `python-reviewer` | `sxag/core/agents/python-reviewer.md` | `mode: subagent` dans le rendu dérivé ; nom présent dans le mapping agents |
| `build-error-resolver` | `sxag/core/agents/build-error-resolver.md` | `mode: subagent` dans le rendu dérivé ; nom présent dans le mapping agents |
| `code-reviewer` | `sxag/core/agents/code-reviewer.md` | `mode: subagent` dans le rendu dérivé ; nom présent dans le mapping agents |

### 3.3 Documents et composants protégés

Les références canoniques (`AGENTS.md`, `docs/project-reference/README.md`, `docs/MASTER-REFERENCE.md`, `docs/IMPLEMENTATION-TRACKING.md`), les Skills, les agents et le protocole Shared Memory existent et sont référencés dans le Router. Les contrôles `git diff --name-only 491bc46 -- sxag/core sxag/manifest sxag/memory/checkpoint.py sxag/memory/handoff.py sxag/memory/validator.py sxag/memory/schema-v1.toml sxag/memory/README.md sxag/adapters/opencode` retournent une sortie vide : aucun composant protégé n'a changé.

---

## 4. Scénarios de validation fonctionnelle

Les 20 scénarios de `sxag/AGENT-ROUTING.md` §7 ont été vérifiés par `tests/test_sxag_task_router.py` et confrontés à la matrice des déclencheurs.

| ID | Scénario | Routage attendu vérifié | Résultat |
|---|---|---|---|
| R-01 | Documentation seule avec rapport/handoff | `tdd-workflow` et `security-review` non déclenchés ; `verification-loop` avant livraison/handoff ; aucun spécialiste par défaut | PASS |
| R-02 | Question ou lecture ponctuelle sans modification, livraison ni handoff | aucun Skill requis ; aucun chargement par défaut ; aucun spécialiste | PASS |
| R-03 | Nouvelle fonctionnalité Python | `tdd-workflow` avant implémentation ; `verification-loop` avant clôture ; `security-review` si surface sensible | PASS |
| R-04 | Correction d'un bug réseau | `tdd-workflow` + `security-review` + `verification-loop` ; `security-reviewer` si multi-modules sensible | PASS |
| R-05 | Modification de permissions | `security-review` ; `tdd-workflow` si code/contrat/tests modifiés ; `verification-loop` ; `security-reviewer` si nécessaire | PASS |
| R-06 | Modification d'une requête SQL | `security-review` ; `tdd-workflow` si implémentation/tests modifiés ; `verification-loop` | PASS |
| R-07 | Modification d'un rapport HTML | `security-review` ; `tdd-workflow` si template/génération/tests modifiés ; `verification-loop` | PASS |
| R-08 | Échec reproductible d'import ou de build | `build-error-resolver` si nécessaire ; `tdd-workflow` si correction ; `verification-loop` | PASS |
| R-09 | Fonction Python complexe touchant les interfaces Core | `tdd-workflow` si code modifié ; `security-review` si surface sensible ; `python-reviewer` si nécessaire ; `verification-loop` | PASS |
| R-10 | Modification sensible sur plusieurs modules | `security-review` ; examen obligatoire de `security-reviewer` ; distinction `RECOMMENDED`/`SOLICITED` | PASS |
| R-11 | Changement complexe ou important | Skills selon surfaces ; examen de `code-reviewer` ; `verification-loop` | PASS |
| R-12 | Livraison finale d'une implémentation | `verification-loop` avant livraison/handoff ; soldes des spécialistes déclarés | PASS |
| R-13 | Ajout/modification de tests associés à une implémentation | `tdd-workflow` avant implémentation/tests ; `verification-loop` ; `build-error-resolver` si diagnostic requis | PASS |
| R-14 | Modification de parsing XML ou JSON | `security-review` ; `tdd-workflow` si code/tests ; `verification-loop` | PASS |
| R-15 | Modification de chemins/fichiers ou commandes shell/processus externes | `security-review` ; `tdd-workflow` si code/tests ; `verification-loop` | PASS |
| R-16 | Correction après échec de tests | `tdd-workflow` si correction d'implémentation ; `verification-loop` après correction ; `build-error-resolver` si diagnostic | PASS |
| R-17 | Spécialiste recommandé puis indisponible | `RECOMMENDED` puis `UNAVAILABLE`/`NOT PERFORMED` ; jamais présenté comme revue effectuée ou `PASS` | PASS |
| R-18 | Mission documentaire découvrant une fonction Python manipulant des chemins | réévaluation ; chargement de `tdd-workflow` et `security-review` ; examen `python-reviewer`/`security-reviewer` ; checkpoints ; `verification-loop` | PASS |
| R-19 | Modification d'authentification ou de credentials | `security-review` ; `tdd-workflow` si code/tests ; `verification-loop` ; `security-reviewer` si multi-modules ; aucun secret dans les preuves | PASS |
| R-20 | Modification de configuration sans changement de code | `security-review` si surface sensible (permissions, réseau) ; `verification-loop` ; `tdd-workflow` non déclenché ; `NOT SOLICITED` si spécialiste non requis | PASS |

Les scénarios R-01/R-02 vérifient l'absence de chargement inutile ; R-03 à R-16 couvrent les déclencheurs obligatoires et les spécialistes conditionnels ; R-17 vérifie la distinction recommandation/indisponibilité ; R-18 vérifie la réévaluation en cours de mission ; R-19 et R-20 complètent les surfaces sensibles et les cas sans changement de code.

---

## 5. Tests et validations exécutés

| Commande | Résultat observé |
|---|---|
| `venv/bin/python -m pytest tests/test_sxag_task_router.py -q` | `46 passed` |
| `venv/bin/python -m pytest tests/test_sxag_task_router.py tests/test_sxag_core_manifest.py tests/test_sxag_memory_checkpoints.py -q` | `91 passed` |
| `git diff --check` | aucun problème |
| `git diff --name-only 491bc46 -- sxag/core sxag/manifest sxag/memory/checkpoint.py sxag/memory/handoff.py sxag/memory/validator.py sxag/memory/schema-v1.toml sxag/memory/README.md sxag/adapters/opencode` | sortie vide — aucun composant protégé modifié |
| Lecture/validation des SHA-256 des trois Skills et quatre agents | empreintes conformes aux sources existantes ; aucune modification |

Le test `tests/test_sxag_task_router.py` vérifie : l'existence de toutes les références, les noms de frontmatter des Skills et spécialistes, la cohérence avec le rendu OpenCode dérivé et le mapping agents, l'ordre de consultation, chaque déclencheur obligatoire, les règles de chargement sélectif, les règles de sollicitation et leurs états distincts, les quatre checkpoints et le protocole Shared Memory, les catégories de preuves, les interdictions, les six étapes de réévaluation et les 20 scénarios.

---

## 6. Checkpoints Shared Memory

Protocole existant utilisé sans modification (`write_checkpoint`, chaîne `supersedes`) :

| Étape | Identifiant | État consigné |
|---|---|---|
| `START` | `5606e553-775e-414b-8447-d9566f999652` | mission démarrée depuis `491bc46`, branche `sxag/task-router`, références vérifiées |
| `STEP` | `1931ad1c-9bd6-4525-848c-4c5c1bb0de6b` | politique et tests rédigés, `46 passed`, `91 passed`, diff protégé vide |
| `RISK` | `e5ed4288-a08c-440e-a937-f1e04775333d` | avant rédaction du rapport, staging, commit et push |
| `END` | enregistré à la clôture avant handoff final | état réel, tests, commits, limites et `preservation` déclarés via le protocole existant |

Les handoffs historiques non suivis invalides présents dans `sxag/memory/handoffs/sentinelx/` bloquent la lecture globale normale de Shared Memory ; ils n'ont été ni modifiés ni supprimés. Les checkpoints de cette mission ont été créés via la chaîne valide des seuls handoffs intègres, sans altérer le protocole.

---

## 7. Limites et non-revendications

- Le Router est une **politique documentaire de décision** : il ne réalise aucune orchestration, aucune invocation automatique, aucun chargement automatique de Skill et aucune surveillance.
- Les scénarios sont des vecteurs de validation de la politique ; ils ne démontrent pas une intégration opérationnelle OpenCode ni une porte d'entrée externe, qui restent des missions ultérieures.
- Aucun spécialiste n'a été sollicité pendant cette mission documentaire (`NOT SOLICITED`) ; le rapport ne prétend à aucune revue spécialisée effectuée.
- Aucun Skill n'a été chargé via un outil natif dans cette mission ; les contrôles ont été exécutés directement par `pytest` et les références ont été vérifiées sur les sources Core. Aucune auto-invocation n'est revendiquée.
- Le test ajouté vérifie la cohérence de la politique et des configurations présentes ; il ne crée pas de moteur de routage et ne remplace pas une revue indépendante.
- Aucune activation d'adapter, aucune capacité `FULL`, aucun merge vers `main`, aucune modification du Core normatif, de son manifeste, des Skills ou du protocole Shared Memory.
- Identité de modèle de l'agent : `NOT ESTABLISHED` (non attestée cryptographiquement).

---

## 8. Références Git et livraison

- **Branche de travail :** `sxag/task-router`, créée depuis `491bc46e45d5ae634cf62249f011754bf09dff3e` (`sxag/opencode-native-skills`).
- **Base commit :** `491bc46e45d5ae634cf62249f011754bf09dff3e`.
- **Fichiers livrés :**
  - `sxag/AGENT-ROUTING.md`
  - `tests/test_sxag_task_router.py`
  - `agent-exchange/SXAG-TASK-ROUTER-01-REPORT.md`
  - checkpoints Shared Memory `START`, `STEP`, `RISK`, `END` sous `sxag/memory/handoffs/sentinelx/`.
- **Commit d'implémentation :** `42ee8e682bd4075cf921bef1549bcaeaeb3d06df`, poussé sur `origin/sxag/task-router` avec sa mise à jour documentaire ; le checkpoint `END` est commité et poussé dans la foulée. Aucun merge vers `main` n'est effectué.

**Conclusion :** politique de routage créée, références et spécialistes vérifiés, 20 scénarios validés, tests réussis, limites déclarées. `IMPLEMENTATION COMPLETE`.
