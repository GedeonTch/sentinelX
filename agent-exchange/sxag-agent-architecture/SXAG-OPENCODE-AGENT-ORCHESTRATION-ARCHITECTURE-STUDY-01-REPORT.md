# SXAG-OPENCODE-AGENT-ORCHESTRATION-ARCHITECTURE-STUDY-01 - Report

## 1. Résumé de l'architecture proposée

Cette étude examine comment organiser les agents OpenCode de façon à ce que **Sx-automation** devienne le point d'entrée habituel pour toutes les missions SentinelX, tout en conservant la possibilité de sélectionner directement **Build** ou **Plan** lorsque l'utilisateur le souhaite.

L'architecture repose sur :

- **Sx-automation** (mode `primary`) comme orchestrateur principal qui comprend la mission, détermine les compétences nécessaires, délègue aux spécialistes appropriés, récupère leurs résultats, contrôle les preuves et présente un compte rendu consolidé.
- **Build** (mode `all`) conservé dans le menu OpenCode pour sélection directe, tout en étant délégable par Sx-automation comme sous-agent.
- **Plan** (mode `primary`) restant accessible directement dans le menu pour l'analyse et la planification.
- **Review** et **Security Tester** en mode `subagent` pour les contre-réves et tests de sécurité spécialisés.
- **Shared Memory** et **checkpoints** comme mécanisme de transmission du contexte entre Sx-automation et les sous-agents.
- **Task Router** (SXAG) pour le routage des skills et la classification des missions.

L'hypothèse de départ est que SXAG est déjà entièrement opérationnel (Shared Memory, Registry, Harness, Gates, Task Router, adapters, checkpoints, spécialistes, mécanismes de traçabilité).

## 2. État réel des agents OpenCode examinés

### Agents natifs OpenCode (tels que installés dans `opencode.json`)

| Agent | Mode | Permissions clés | Observations |
|---|---|---|---|
| `build-error-resolver` | `subagent` | Lecture seule (deny: edit, shell, webfetch, websearch, external_directory, skill, subagent, read *.env/*) | Diagnostic uniquement, ne peut pas modifier ni exécuter de commandes |
| `code-reviewer` | `subagent` | Lecture seule (deny: edit, shell, webfetch, websearch, external_directory, skill, subagent, read *.env/*) | Revue de code en lecture seule, verdict technique uniquement |
| `python-reviewer` | `subagent` | Lecture seule (deny: edit, shell, webfetch, websearch, external_directory, skill, subagent, read *.env/*) | Revue Python, typage, invariants §4 |
| `security-reviewer` | `subagent` | Lecture seule (deny: edit, shell, webfetch, websearch, external_directory, skill, subagent, read *.env/*) | Revue de sécurité, surfaces sensibles |
| `sx-automation` | `primary` | Allow: read, glob, grep ; Deny: edit, shell, webfetch, websearch, subagent, external_directory, skill, read *.env/*, execute | Orchestrateur existant, restrictions fortes en écriture |

### Agents SXAG (définis dans `sxag/core/agents/`)

| Agent | Niveau | Rôle | Capacités |
|---|---|---|---|
| `build-error-resolver` | L5 | Diagnostic d'erreurs d'import, syntaxe, collecte pytest | Lecture seule, correction sur autorisation de ticket seulement |
| `code-reviewer` | L2 | Revue de code, constats de gravité CRITIQUE/HAUTE/MOYENNE/BASSE | Lecture seule, verdict technique CONFORME/CONFORME AVEC RÉSERVES/NON CONFORME |
| `python-reviewer` | L3 | Revue Python, typage, invariants §4 | Lecture seule, contrats Finding, pas d'installation d'outils |
| `security-reviewer` | L4 | Revue de sécurité, surfaces sensibles | Lecture seule, pas de scan réseau, pas de lecture de secrets |

### Skills SXAG (définis dans `sxag/core/skills/`)

| Skill | Niveau | Déclenchement |
|---|---|---|
| `security-review` | L4 | Checklist de sécurité en lecture seule, accompagne `security-reviewer` |
| `tdd-workflow` | L5 | Cycle TDD : test rouge, implémentation minimale, refactorisation, preuve pytest |
| `verification-loop` | L1 | Vérification en lecture seule avant revue ou handoff, format de rapport |

### Observations clés

1. **Tous les agents SXAG existants sont en mode `subagent`** avec des permissions fortement restrictives (lecture seule, pas de shell, pas d'édition, pas de sous-agents).
2. **L'agent `sx-automation` est déjà en mode `primary`** dans `opencode.json` mais avec des restrictions d'écriture très fortes (deny edit/shell/webfetch/websearch/subagent/external_directory).
3. **Aucun agent `Build` natif OpenCode n'est défini dans `opencode.json`** sous ce nom ; `build-error-resolver` est le diagnostic SXAG équivalent.
4. **Aucun agent `Plan` natif OpenCode n'est défini** dans la configuration actuelle ; `Plan` fait référence au workflow de planification (L6 / `templates/LOT-PLAN-TEMPLATE.md`).
5. **Les permissions "deny" s'appliquent indépendamment au niveau de l'enfant** - les permissions du parent ne sont pas automatiquement transmises ni réduites.

## 3. Différences entre agents natifs et agents personnalisés

| Aspect | Agents natifs OpenCode | Agents personnalisés SXAG |
|---|---|---|
| **Définition** | Dans `opencode.json` avec mode et permissions | Dans `sxag/core/agents/` avec description, niveau d'adaptation |
| **Mode** | `primary` ou `subagent` selon configuration | Principalement `subagent` ; `sx-automation` est `primary` |
| **Permissions** | Définies dans `opencode.json`, globales | Définies dans le fichier mdtte de l'agent, appliquées par l'adapter |
| **Portée** | Potentiellement larges (mode `primary`) | Restreintes par conception (lecture seule, pas de commandes) |
| **Transférabilité** | Doit être explicite via configuration | Plus fluide via Shared Memory et checkpoints SXAG |
| **Exemple** | `build-error-resolver` : diagnostic uniquement | `sx-automation` : orchestration avec lecture seule |

## 4. Comparaison des modes `primary`, `subagent` et `all`

### Mode `primary`

- L'agent est le point d'entrée principal dans le menu OpenCode
- Peut être sélectionné directement par l'utilisateur
- Dans la configuration actuelle, `sx-automation` est le seul agent `primary`
- Possède des permissions élargies par rapport au mode `subagent`
- Doit quand même respecter les règles de sécurité du dépôt

### Mode `subagent`

- Non sélectionné directement dans le menu habituel
- Lancé par un agent `primary` comme sous-agent
- Permissions restreintes par défaut (lecture seule dans SXAG)
- Responsable de tâches spécifiques dans le périmètre défini par le parent
- Ne peut pas démarrer de sous-agents à son tour (refus `subagent` dans ses permissions)

### Mode `all`

- L'agent apparaît dans le menu et peut être sélectionné directement
- Peut aussi être délégé par un orchestrateur comme sous-agent
- Permet une double utilisation : travail direct + orchestration
- **Critique pour Build** : le mode `all` permettrait à Build d'être visible dans le menu tout en étant utilisable comme sous-agent par Sx-automation

### Comparaison pour les agents étudiés

| Agent | Mode recommandé | Pourquoi |
|---|---|---|
| **Build** | `all` | Doit être sélectionnable directement par l'utilisateur ET délégable par Sx-automation. Le mode `all` est le seul qui garantit les deux propriétés. |
| **Plan** | `primary` ou `all` | Doit rester accessible directement. `primary` suffit s'il n'a pas besoin d'être délégé ; `all` si l'utilisateur doit aussi pouvoir travailler directement avec. |
| **Sx-automation** | `primary` | Point d'entrée unique des missions orchestrées. Doit rester `primary` pour coordonner les autres agents. |
| **Review** | `subagent` | Contre-revue spécialisée, ne doit pas être sélectionnable directement (risque de prendre en charge des corrections qu'il est censé examiner). |
| **Security Tester** | `subagent` | Tests de sécurité spécialisés, même raison que Review. |

## 5. Matrice des agents et responsabilités

| Agent | Responsabilités principales | Mode | Peut être sélectionné directement | Peut être délégué par Sx-automation |
|---|---|---|---|---|
| **Sx-automation** | Orchestration complète : réception mission, analyse, délégation, récupération résultats, preuves, gates, rapport | `primary` | Non (c'est l'orchestrateur lui-même) | N/A (est l'orchestrateur) |
| **Build** | Implémentation code, modifications, tests, gestion de branches, intégration du résultat | `all` | Oui (dans le menu OpenCode) | Oui, comme sous-agent avec contexte transmis |
| **Plan** | Analyse architecture, préparation de plans, spécifications, identification des risques | `primary` | Oui (dans le menu OpenCode) | Oui, mais secondaire par rapport à Sx-automation |
| **Review** | Revue indépendante du code, identification défauts, analyse régressions, vérification conformité | `subagent` | Non (évité dans menu principal) | Oui, sollicité par Sx-automation |
| **Security Tester** | Tests de sécurité autorisés, analyse surfaces attaque, validation mécanismes défensifs, identification vulnérabilités | `subagent` | Non (évité dans menu principal) | Oui, sollicité par Sx-automation |
| **General** (natif OpenCode) | Agent général, exploration | `primary` par défaut | Oui | Dépend du contexte |
| **Explore** (natif OpenCode) | Exploration du codebase | `primary` par défaut | Oui | Dépend du contexte |

## 6. Architecture de délégation recommandée

### Principe directeur

Sx-automation en mode `primary` orchestre le workflow complet sans jamaisModifier le dépôt directement. Il délègue aux sous-agents en transmettant le contexte via Shared Memory checkpoints. Chaque sous-agent opère en lecture seule dans son domaine de compétence.

### Flux de délégation

```
Sx-automation (primary)
    |
    ├───► Build (all, en tant que sous-agent) — implémentation + tests
    │         Context: mission objective, scope, checkpoint START, base_commit, files concerned
    │
    ├───► Review (subagent) — contre-revue indépendante
    │         Context: diff concerné, base commit, criteria d'acceptation, invariants §4
    │
    └───► Security Tester (subagent) — tests de sécurité si nécessaire
            Context: surface sensible, critères DEC-05, surfaces réseau/coffre/XML, permissions
```

### Conditions de délégation

1. **Contexte complet transmis** via checkpoint Shared Memory (objective, scope, base_commit, files, next_action, criteria d'acceptation, proofs attendus, conditions d'arrêt)
2. **Permissions respectées** : chaque sous-agent conserve ses restrictions inhérentes (lecture seule, pas de shell, pas d'édition)
3. **Pas de délégation circulaire** : Sx-automation ne délègue pas à un agent qui pourrait à son tour solliciter Sx-automation
4. **Limites de profondeur** : Sx-automation peut déléguer directement, mais les sous-agents ne récursivement délèguent pas (sauf exceptions explicites avec autorisation propriétaire)
5. **Checkpoints à chaque étape** : START → étape significative → RISK (si'opération risquée) → END avec état réel et preuves

### Décision unilatérale de Sx-automation

Sx-automation peut décider qu'une délégation est inutile et réaliser directement une tâche simple lorsque son rôle et ses permissions le permettent. Par exemple :
- Vérification rapide de syntaxe AST
- Lecture de fichier ou grep basique
- Vérification de conformité à un invariant mineur

Mais Sx-automation ne peut pas remplacer les spécialistes pour les tâches nécessitant un verdict technique ou une preuve formelle.

## 7. Diagrammes des workflows principaux

### Scénario 1 — Mission de développement (nouvelle fonctionnalité)

```
Utilisateur → Sx-automation (primary)
    |
    ├── Analyse demande + règles dépôt
    ├── Consulte SXAG : Task Router, checkpoints, compétences
    ├── Prépare mission d'implémentation complète
    │     Context: objective, scope, base_commit, files concernés, critères acceptance
    │     → write_checkpoint(START, project_id, task, objective...)
    │
    ├── Délègue à Build (all, sous-agent)
    │     Exécute implémentation + tests (tdd-workflow skill)
    │     Produit code + tests + preuve RED/GREEN
    │     → write_checkpoint(STEP, ...)
    │
    ├── Déclenche Review (subagent) — si surface sensible ou changement important
    │     Reçoit diff + contexte depuis Shared Memory
    │     Produit verdict technique + constats
    │     → write_checkpoint(STEP, ...)
    │
    ├── Déclenche Security Tester (subagent) — si modification touche surfaces sensibles
    │     Exécute checklist security-review
    │     Produit constats de sécurité + verdict
    │     → write_checkpoint(STEP, ...)
    │
    ├── Vérifie rapports et preuves
    │     Cross-check entre implémentation, tests, review, security
    │
    └── Applique gates pertinentes + rend compte à l'utilisateur
        → write_checkpoint(END, state="CLOSED", ...)
```

### Scénario 2 — Mission de correction de bug

```
Sx-automation reçoit bug → Analyse → Reproduit problème
    |
    ├── Délègue à Build : reproduire + corriger
    │     Exécute tests de régression
    │
    ├── Vérifie tests de régression (vérification-loop)
    │
    ├── Délègue à Review : contrôler correctif
    │     Verdict technique + constats
    │
    └── Rend compte final : correction appliquée, tests passent, review OK
```

### Scénario 3 — Mission de vérification de sécurité

```
Sx-automation reçoit demande sécurité
    |
    ├── Délègue à Security Tester
    │     Analyse surfaces d'attaque, tests dans environnements autorisés
    │     Rapport technique + preuves
    │
    ├── Si défaut trouvé : Délègue à Build : corriger
    │     Correction + tests de régression
    │
    ├── Délègue à Review : contre-revue indépendante du correctif
    │
    └── Validation finale : preuves conservées, gates appliquées, rapport consolidé
```

### Scénario 4 — Mission de planification

```
Sx-automation reçoit demande analyse/architecture
    |
    ├── Détermine s'il peut préparer lui-même (analyse quick)
    │     Ou doit déléguer à Plan (primary) :
    │         Plan analyse + prépare plan détaillé
    │         → Retour vers Sx-automation pour orchestration restante
    │
    ├── Selon nature de mission :
    │     • Planification simple → Sx-automation prépare
    │     • Architecture complexe → Sx-automation délègue à Plan
    │     • Besoin de spécifications formelles → Plan + Review
    │
    └── Rend compte : plan ou analyse selon cas
```

### Scénario 5 — Mission mixte (fonctionnalité réseau + test + sécurité + documentation)

```
Sx-automation
    |
    ├── Phase implémentation : Build (all, sous-agent)
    │     → Code réseau + tests unitaires
    │     → write_checkpoint(STEP)
    │
    ├── Phase test : vérification-loop
    │     → Exécute tests existants + nouveaux
    │     → write_checkpoint(STEP)
    │
    ├── Phase sécurité : Security Tester (subagent)
    │     → Analyse surfaces réseau, vérifie protections
    │     → write_checkpoint(STEP)
    │
    ├── Phase revue : Review (subagent)
    │     → Contre-revue du code + tests + sécurité
    │     → write_checkpoint(STEP)
    │
    └── Phase documentation :
         → Produit README de module, documentation utilisateur
         → write_checkpoint(END)
```

## 8. Méthode de transmission du contexte aux sous-agents

### Éléments critiques transmis de Sx-automation à chaque spécialiste

| Élément | Description | Pourquoi indispensable |
|---|---|---|
| **Objectif exact** | But de la mission, résultat attendu | Évite que le sous-agent parte de zéro |
| **Périmètre autorisé** | Fichiers, modules, surfaces touchés | Garantit que le sous-agent ne sort pas de son mandat |
| **Règles SentinelX applicables** | Invariants §4, DEC-05, règles de sécurité | Maintient la conformité pendant la délégation |
| **Checkpoint de départ** | `write_checkpoint(START, ...)` ou dernier `STEP` | Permet la reprise si interruption |
| **Branche et commit de référence** | `git rev-parse HEAD`, branche courante | Point de départ pour toute modification |
| **Fichiers ou composants concernés** | Whitelist de fichiers, paths relatifs | Ciblage précis, pas de recherche aveugle |
| **Travaux déjà réalisés** | Dernier checkpoint, preuves accumulées | Évite répétition de travaux terminés |
| **Tâches interdites** | Liste des actions hors périmètre | Maintient les restrictions de rôle |
| **Critères de réussite** | Conditions d'acceptation, indicateurs de réussite | Permet à Sx-automation d'évaluer le résultat |
| **Preuves attendues** | Type de rapports, format, points de vérification | Sx-automation peut valider la complétude |
| **Conditions d'arrêt** | Quand le sous-agent doit s'arrêter | Évite les délégations indéfinies |
| **Informations de reprise** | session_id, next_action, work_remaining | Permet la continuation après interruption |

### Mécanisme de transmission

1. **Shared Memory checkpoints** : `write_checkpoint()` avant et après chaque délégation
   - `stage="START"` au début de la mission déléguée
   - `stage="STEP"` après chaque étape significative
   - `stage="RISK"` avant opérations risquées
   - `stage="END"` à la fin avec état réel

2. **Fichiers de contexte** : Sx-automation écrit un fichier de contexte JSON ou Markdown dans `sxag/memory/handoffs/` avec :
   - mission, objective, scope, base_commit
   - files concerned, criteria d'acceptation
   - proofs attendus, conditions d'arrêt
   - next_action

3. **Handoffs formels** : Utilisation de `write_handoff()` pour les transferts entre agents majeurs
   - `sender` = Sx-automation, `recipient` = sous-agent
   - `task_ref` décrit la tâche déléguée
   - `evidence_refs` pointe vers les rapports intermédiaires

4. **Résumé verbal** : Sx-automation inclut un résumé concis dans le prompt de démarrage du sous-agent, contenant :
   - "Mission : [objectif]"
   - "Périmètre : [fichiers/modules autorisés]"
   - "Règles : [invariants §4 applicables]"
   - "Départ : [base_commit]"
   - "À faire : [next_action]"
   - "S'arrêter quand : [conditions d'arrêt]"

### Éviter le point zéro et la répétition

- **Checkpoint de reprise** : Si un sous-agent a déjà travaillé sur une partie de la mission (checkpoint existant), Sx-automation le transmet et le sous-agent démarre depuis ce checkpoint plutôt que de zéro.
- **Déclaration de ce qui a été fait** : Chaque checkpoint inclut `work_done` et `tests` pour que le suivant sache ce qui a déjà été validé.
- **Handoffs immutables** : Les anciens checkpoints/handoffs ne sont jamais modifiés ; de nouveauxhandoffs déclarent `supersedes` sur l'ancien.

## 9. Stratégie de Shared Memory et checkpoints

### Convention de checkpoints SXAG (SM-CP-01)

Chaque mission commence par un checkpoint `START` et se termine par un checkpoint `END`. Les checkpoints intermédiaires (`STEP`, `RISK`) sont obligatoires après les étapes significatives.

### Structure d'un checkpoint

```python
write_checkpoint(
    project_id="sentinelx",
    task="SXAG-OPENCODE-AGENT-ORCHESTRATION-ARCHITECTURE-STUDY-01",
    stage="START",  # ou STEP, RISK, END
    objective="Description de l'objectif de la sous-mission",
    work_state="État actuel (ex: 'en attente de délégation')",
    progress=("premier point",),
    tests=(("commande", "résultat"),),
    next_action="prochaine action explicite",
    files=("fichier1.py", "fichier2.py"),  # fichiers concernés
    commits=("sha_depart",),  # base commit
    proofs=("preuve1.md",),  # références de preuves
    risks=("risque1",),  # attention points
    local_changes="none",  # ou "non commités"
    preservation="local-only",  # none, committed, committed-and-pushed
    sender="sx-automation",
    recipient="build-error-resolver",  # ou reviewer, security-tester
    session_id="session-2026-12-24",
)
```

### Flux de checkpoints dans un workflow typique

1. **Sx-automation → Build** :
   - `START` : mission d'implémentation, base_commit, scope, critères acceptance
   - `STEP` : implémentation terminée, tests RED/GREEN passés
   - `END` : code + tests commités, preuve complète

2. **Sx-automation → Review** :
   - `START` : diff à reviewer, base commit, critères d'acceptation, invariants §4
   - `STEP` : revue terminée, constats produits, verdict technique
   - `END` : rapport de revue complet, éventuellement nouvelles contraintes

3. **Sx-automation → Security Tester** :
   - `START` : surfaces à tester, critères DEC-05, environnement autorisé
   - `STEP` :tests de sécurité exécutées, constats de sécurité
   - `END` : rapport de sécurité complet

### Preservation

- `preservation="none"` : par défaut, pas de déclaration de preservation
- `preservation="local-only"` : des modifications locales existent mais ne sont pas commitées ; à déclarer lorsqu'un agent travaille en local sans push
- `preservation="committed"` : des modifications sont commitées en local sur la branche de travail
- `preservation="committed-and-pushed"` : modifications commises et poussées sur le dépôt distant

Sx-automation vérifie la cohérence `preservation` déclarée vs état réel avant de considérer un checkpoint comme valide.

## 10. Permissions requises par rôle

| Rôle | Actions autorisées | Restrictions clés |
|---|---|---|
| **Sx-automation** (primary) | read, glob, grep (toutes ressources) | deny: edit, shell, webfetch, websearch, subagent, external_directory, skill, read *.env/*, execute, *.opencode.json* |
| **Build** (all, sous-agent de Sx-automation) | Hérite des permissions restreintes de Sx-automation + exceptions contrôlées | Doit conserver liberté technique mais dans les limites du ticket ; permissions "deny" s'appliquent indépendamment |
| **Plan** (primary) | read, glob, grep ; selon configuration : edit/shell partielle | Restrictions d'édition cohérentes avec rôle d'analyse/planification |
| **Review** (subagent) | read, grep (lecture seule) | deny: edit, shell, webfetch, websearch, external_directory, skill, subagent, read *.env/*, execute |
| **Security Tester** (subagent) | read, grep, certaines commandes de test dans environnement autorisé | deny: edit, shell (sauf binaires autorisés), webfetch, websearch, external_directory, skill, subagent, read *.env/*, execute |
| **Build en délégation** | Hérite du parent mais Sx-automation peut lever des restrictions temporaires pour des commandes spécifiques | Le refus `shell * deny` de Sx-automation s'applique à moins que Sx-automation ne lève explicitement la restriction pour une commande spécifique |

### Point critique : Comportement réel des permissions des enfants

- **Les permissions du parent ne sont pas automatiquement copiées ni réduites** dans l'enfant
- Chaque agent évalue ses propres permissions pour chaque action
- Sx-automation, en tant que `primary`, peut avoir des permissions élargies, mais lorsqu'il délègue à un `subagent`, les restrictions du subagent s'appliquent
- **Sx-automation peut décider qu'une délégation est inutile et réaliser directement une tâche simple** lorsque son rôle et ses permissions le permettent (ex: vérification AST, grep basique)
- Pour les opérations sensibles (écriture, shell, réseau), Sx-automation doit lever temporairement ses propres restrictions `deny` si elle veut exécuter directement, ce qui est déconseillé sauf cas particuliers justifiés

### Éviter les droits incompatibles

- **Build** : liberté technique élevée pour implémenter et tester, mais dans le périmètre autorisé par le ticket et les critères SXAG
- **Plan** : analyse et planification, sans modification ordinaire du code (modifications seulement sur autorisation de ticket)
- **Review** : lecture, inspection et vérification indépendante ; aucune écriture
- **Security Tester** : outils de test nécessaires dans son périmètre ; pas d'accès au coffre, pas de commandes sous root (DEC-05)
- **Sx-automation** : coordination, Shared Memory, Registry, Harness, Task Router et handoffs. Peut lever ses propres restrictions `deny` pour des tâches simples lorsque nécessaire, mais privilégie la délégation.

Les opérations sensibles réservées au propriétaire (modifications de périmètre V1, changement d'architecture, activation/désactivation de Lot 6, etc.) continuent de relever de la gouvernance SXAG et ne peuvent être déléguées.

## 11. Risques et limitations

### Risques identifiés

1. **Perte de contexte entre les agents** : Si les checkpoints Shared Memory ne sont pas correctement transmis, les sous-agents peuvent redémarrer de zéro ou travailler sur un base commit obsolète.
   - *Atténuation* : Transmission systématique via `write_checkpoint(START, ...)` et `write_handoff()` avant chaque délégation.

2. **Blocs circulaires de délégation** : Un sous-agent pourrait tenter de solliciter Sx-automation ou un autre agent qui sollicite en retour.
   - *Atténuation* : Sx-automation vérifie avant de déléguer qu'aucun cycle n'est possible ; les sous-agents ont `subagent` en `deny` dans leurs permissions.

3. **Permissions enfant non alignées avec le rôle** : Un spécialiste pourrait tenter des actions en dehors de sa fonction normale parce que les permissions du parent ont été lever temporairement.
   - *Atténuation* : Chaque agent évalue indépendamment ses permissions ; Sx-automation ne lève les restrictions `deny` que pour des cas très particuliers et documentés.

4. **Duplication de tests ou de travail** : Sans transmission complète du contexte, deux agents peuvent exécuter les mêmes tests ou modifications.
   - *Atténuation* : Checkpoints systématiques après chaque étape ; `work_done` et `tests` dans chaque checkpoint ; `handoffs` immutables avec `supersedes`.

5. **Sx-automation devient un goulot d'étranglement** : Si Sx-automation doit valider chaque étape manuellement, le workflow perd en efficacité.
   - *Atténuation* : Sx-automation délègue les tâches techniques aux spécialistes et ne valide que les points critiques (gates, verdicts techniques, décision du propriétaire). La vérification automatique via `verification-loop` aide à réduire la charge.

6. **Performances duShared Memory** : Avec de nombreuses délégations, le nombre de checkpoints peut devenir difficile à gérer.
   - *Atténuation* : Regroupement des étapes quand cela est pertinent ; `RISK` checkpoints seulement avant opérations réellement risquées ; nettoyage régulier avec `cleanup.py`.

### Limitations de l'étude actuelle

- Cette étude est **Read Only** : elle n'a pas permis de valider le comportement réel des permissions en exécution, seulement la configuration théorique.
- L'installation réelle n'a pas été testée avec des délégations multiples en séquence ; les comportements observés proviennent de l'analyse des fichiers de configuration et des documents SXAG.
- Certains mécanismes (notamment le passage de permissions du parent à l'enfant en exécution) nécessitent validation en contexte d'exécution réel, ce qui dépasse la portée Read Only de cette mission.

## 12. Expérience utilisateur dans OpenCode Desktop

### Scénario cible : Utilisateur sélectionne Sx-automation pour une mission complète

```
┌─────────────────────────────────────────────────────────────┐
│  OpenCode Desktop - Sélection d'agent                        │
├─────────────────────┬─────────────────────────────────────┤
│ Build              │ Plan                                  │
│ (sélectionnable)   │ (sélectionnable)                      │
├─────────────────────┼─────────────────────────────────────┤
│ Sx-automation      │ Review                                │
│ (mission complète)│ (sous-agent, non dans menu principal) │
├─────────────────────┼─────────────────────────────────────┤
│ Security Tester    │                                       │
│ (sous-agent,      │                                       │
│  non dans menu)    │                                       │
└─────────────────────┴─────────────────────────────────────┘
```

### Avantages de cette configuration

1. **Flux simplifié pour l'utilisateur** : Pour la grande majorité des missions, l'utilisateur sélectionne simplement `Sx-automation` et décrit sa demande. L'orchestrateur s'occupe du reste (détermination des compétences, délégation, récupération des résultats).

2. **Accès direct conservé** : L'utilisateur peut toujours sélectionner `Build` directement lorsqu'il veut travailler en mode implémentation directe, sans passer par l'orchestrateur. De même pour `Plan` lorsqu'il veut analyser ou préparer un plan sans contexte orchestré.

3. **Découverte transparente** : L'utilisateur n'a pas besoin de connaître l'existence de `Review` ou `Security Tester` : Sx-automation décide d'les solliciter en fonction du périmètre. Ces agents n'apparaissent que s'ils sont réellement nécessaires.

4. **Interface maintenue simple** : Seules 4 options dans le menu principal (Build, Plan, Sx-automation, et éventuellement General/Explore). Les spécialistes apparaissent seulement s'ils sont sollicités par Sx-automation.

5. **Résultat consolidé** : À la fin de la mission, l'utilisateur reçoit un rapport unique de Sx-automation qui intègre les résultats de tous les spécialistes impliqués, sans avoir à suivre manuellement chaque étape.

### Inconvénients et compromis

1. **Couche supplémentaire** : Pour des missions très simples (juste un fichier à modifier, pas de tests complexes), l'utilisateur pourrait préférer sélectionner directement `Build` plutôt que de passer par Sx-automation.

2. **Délai de début** : La première étape (analyse de la mission par Sx-automation, détermination du routage) ajoute un léger overhead par rapport à une sélection directe d'agent.

3. **Confiance en l'orchestrateur** : L'utilisateur doit faire confiance au fait que Sx-automation a correctement déterminé les compétences nécessaires. Cependant, l'utilisateur peut toujours :
   - Intervenir manuellement si le workflow ne correspond pas à ses attentes
   - Sélectionner directement Build ou Plan si Sx-automation semble choisir mauvaisement
   - Vérifier les checkpoints Shared Memory à tout moment

4. **Review et Security Tester dans le menu** : Doivent-ils apparaître ? L'étude recommande de les maintenir en mode `subagent` (non dans le menu principal) pour :
   - Éviter qu'utilisateur les sélectionne par erreur quand un simple Build suffirait
   - Préserver leur rôle de contre-revue indépendante (s'ils étaient sélectionnables, l'utilisateur pourrait tenter de "contourner" Sx-automation)
   - Garder l'interface simple et concentrée

### Options pour Review et Security Tester dans le menu

| Option |Avantages | Inconvénients |
|---|---|---|
| **Apparaitre dans le menu** (`all` mode) | Utilisateur peut les solliciter directement si connu | Risque d'utilisation inappropriée ; contreviens à l'objectif de Sx-automation comme orchestrateur unique ; complexifie le menu |
| **Rester en `subagent`** (recommandé) | Maintient l'architecture orchestrée ; interface simple ; empêche utilisation accidentelle | Utilisateur doit passer par Sx-automation pour les solliciter |
| **Apparaitre mais grisée/disponible seulement sur recommandation** | Interface informative sans action directe | Complexité UI ; possibilité de confusion |

**Recommandation** : Maintenir Review et Security Tester en mode `subagent`, non sélectionnables directement dans le menu principal. L'utilisateur les sollicite implicitement via Sx-automation selon les besoins du périmètre.

## 13. Évaluation de la nécessité d'un agent `Main` distinct

### Analyse

La question est de savoir si créer un agent `Main` apporterait une valeur réelle ou créerait un doublon avec `Sx-automation`.

**Arguments en faveur d'un agent `Main`** :
- Point d'entrée "naturel" supplémentaire pour les utilisateurs qui ne souhaitent pas utiliser le nom "Sx-automation" (qui peut évoquer l'automatisation purement technique).
- Séparation potentielle des missions "lourdes" (Main pour l'orchestration complexe) des missions "légères" (Sx-automation pour le routage standard).
- Repose similaire à certains workflows où l'on a à la fois un "gestionnaire de projet" et un "exécuteur technique".

**Arguments contre un agent `Main`** :
- **Doublon fonctionnel** : Sx-automation remplit déjà le rôle d'orchestrateur principal avec toutes les capacités décrites (réception mission, détermination des compétences, délégation, récupération résultats, contrôle preuves, rapport consolidé).
- **Complexité inutile** : Ajouter un autre agent `primary` signifierait :
  - Deux agents `primary` dans le menu, potentiellement en concurrence
  - Deux points d'entrée pour la même chose, confusion pour l'utilisateur
  - Duplication des mécanismes de routage Shared Memory
  - Complexification des permissions et de la gouvernance
- **Contre l'hypothèse SXAG** : L'étude part du principe que SXAG est déjà opérationnel avec ses mécanismes de routage, checkpoints et spécialistes. Créer `Main` irait à contre-courant de cette hypothèse.
- **Aucun besoin fonctionnel démontré** : La mission ne présente aucun cas où Sx-automation ne suffirait pas comme point d'entrée unique, si son architecture de délégation est correctement conçue.

### Conclusion

**Un agent `Main` distinct n'est pas nécessaire**. Sx-automation peut et doit rester le seul orchestrateur `primary` pour toutes les missions SentinelX. La création d'un `Main` créerait un doublon inutile et complexifierait l'interface utilisateur sans apporter de bénéfice fonctionnel réel.

L'alternative envisageable est simplement de renommer ou de rebrander l'interface si le nom "Sx-automation" pose problème, mais pas de créer un agent technique distinct.

## 14. Exemple de configuration cible JSONC (proposition uniquement)

Voici un exemple de configuration JSONC cible, à titre de proposition uniquement pour illustration. **Cette configuration ne doit pas être appliquée pendant cette mission Read Only**.

```jsonc
{
  "$schema": "https://opencode.ai/config.json",
  "_sxag": {
    "activation_authorization_ref": null,
    "adapter_release_id": "adapter:opencode-desktop:0.1.0:...",
    "core_release_id": "core:0.1.0:...",
    "non_normative": true,
    "warning": "Derived artifact. Never grant authority over sxag/core."
  },
  "agents": {
    "build": {
      "description": "Agent natif OpenCode pour le développement, la modification de code, les tests et la gestion de branches.",
      "mode": "all",
      "permissions": [
        { "action": "read", "effect": "allow", "resource": "*" },
        { "action": "glob", "effect": "allow", "resource": "*" },
        { "action": "grep", "effect": "allow", "resource": "*" },
        { "action": "edit", "effect": "allow", "resource": "*" },
        { "action": "shell", "effect": "allow", "resource": "*" },
        { "action": "subagent", "effect": "allow", "resource": "*" },
        { "action": "webfetch", "effect": "allow", "resource": "*" },
        { "action": "websearch", "effect": "allow", "resource": "*" },
        { "action": "external_directory", "effect": "allow", "resource": "*" },
        { "action": "skill", "effect": "allow", "resource": "*" }
      ]
    },
    "plan": {
      "description": "Agent natif OpenCode pour l'analyse architecturale, la préparation de plans et des spécifications.",
      "mode": "primary",
      "permissions": [
        { "action": "read", "effect": "allow", "resource": "*" },
        { "action": "glob", "effect": "allow", "resource": "*" },
        { "action": "grep", "effect": "allow", "resource": "*" },
        { "action": "edit", "effect": "deny", "resource": "*" },
        { "action": "shell", "effect": "allow", "resource": "*" },
        { "action": "subagent", "effect": "deny", "resource": "*" }
      ]
    },
    "sx-automation": {
      "description": "SentinelX orchestration agent : point d'entrée habituel des missions orchestrées. Reçoit la mission, détermine les compétences nécessaires, délègue aux agents appropriés, récupère leurs résultats, contrôle les preuves et présente un compte rendu consolidé à l'utilisateur.",
      "mode": "primary",
      "permissions": [
        { "action": "read", "effect": "allow", "resource": "*" },
        { "action": "glob", "effect": "allow", "resource": "*" },
        { "action": "grep", "effect": "allow", "resource": "*" },
        { "action": "edit", "effect": "deny", "resource": "*" },
        { "action": "shell", "effect": "deny", "resource": "*" },
        { "action": "webfetch", "effect": "deny", "resource": "*" },
        { "action": "websearch", "effect": "deny", "resource": "*" },
        { "action": "subagent", "effect": "deny", "resource": "*" },
        { "action": "external_directory", "effect": "deny", "resource": "*" },
        { "action": "skill", "effect": "deny", "resource": "*" },
        { "action": "read", "effect": "deny", "resource": "*.env*" },
        { "action": "execute", "effect": "deny", "resource": "*" },
        { "action": "*.opencode.json*", "effect": "deny", "resource": "*" }
      ]
    },
    "review": {
      "description": "Spécialiste de contre-revue indépendante du code - identification des défauts, analyse des régressions, vérification des tests.",
      "mode": "subagent",
      "permissions": [
        { "action": "read", "effect": "allow", "resource": "*" },
        { "action": "grep", "effect": "allow", "resource": "*" },
        { "action": "edit", "effect": "deny", "resource": "*" },
        { "action": "shell", "effect": "deny", "resource": "*" },
        { "action": "webfetch", "effect": "deny", "resource": "*" },
        { "action": "websearch", "effect": "deny", "resource": "*" },
        { "action": "external_directory", "effect": "deny", "resource": "*" },
        { "action": "skill", "effect": "deny", "resource": "*" },
        { "action": "subagent", "effect": "deny", "resource": "*" },
        { "action": "read", "effect": "deny", "resource": "*.env*" }
      ]
    },
    "security-tester": {
      "description": "Spécialiste des tests de sécurité - analyse des surfaces d'attaque, tests de sécurité autorisés, identification des vulnérabilités.",
      "mode": "subagent",
      "permissions": [
        { "action": "read", "effect": "allow", "resource": "*" },
        { "action": "grep", "effect": "allow", "resource": "*" },
        { "action": "edit", "effect": "deny", "resource": "*" },
        { "action": "shell", "effect": "deny", "resource": "*" },
        { "action": "webfetch", "effect": "deny", "resource": "*" },
        { "action": "websearch", "effect": "deny", "resource": "*" },
        { "action": "external_directory", "effect": "deny", "resource": "*" },
        { "action": "skill", "effect": "deny", "resource": "*" },
        { "action": "subagent", "effect": "deny", "resource": "*" },
        { "action": "read", "effect": "deny", "resource": "*.env*" }
      ]
    }
  },
  "automations": true,
  "instructions": [
    "{file:sxag/adapters/opencode/rendered/RELEASE.md}",
    "{file:sxag/AGENT-ROUTING.md}",
    "{file:sxag/core/SENTINELX-COMPLIANCE.md}",
    "{file:sxag/core/LICENSE}",
    "{file:sxag/core/README.md}",
    "{file:sxag/core/rules/python-sentinelx.md}",
    "{file:sxag/core/templates/LOT-PLAN-TEMPLATE.md}",
    "{file:sxag/core/templates/REVIEW-REPORT-TEMPLATE.md}",
    "{file:sxag/core/templates/VERIFICATION-REPORT-TEMPLATE.md}"
  ],
  "permissions": [
    { "action": "*", "effect": "deny", "resource": "*" },
    { "action": "read", "effect": "allow", "resource": "*" },
    { "action": "glob", "effect": "allow", "resource": "*" },
    { "action": "grep", "effect": "allow", "resource": "*" },
    { "action": "question", "effect": "allow", "resource": "*" },
    { "action": "skill", "effect": "deny", "resource": "*" },
    { "action": "skill", "effect": "allow", "resource": "security-review" },
    { "action": "skill", "effect": "allow", "resource": "tdd-workflow" },
    { "action": "skill", "effect": "allow", "resource": "verification-loop" }
  ]
}
```

**Note importante** : Cet exemple est une proposition de configuration cible à des fins d'étude seulement. Il ne doit pas être appliqué pendant cette mission Read Only, et toute modification de `opencode.json` est strictement interdite par les restrictions de la mission.

## 15. Liste des changements nécessaires pour une éventuelle mission d'implémentation ultérieure

Si une décision ultérieure du propriétaire validait cette architecture, les changements suivants seraient nécessaires :

### Configuration OpenCode (`opencode.json`)

1. **Modifier le bloc `agents`** pour définir :
   - `build` en mode `all` (sélectionnable directement + délégable)
   - `plan` en mode `primary` (sélectionnable directement)
   - `sx-automation` en mode `primary` (orchestrateur principal)
   - `review` en mode `subagent` (non dans menu principal)
   - `security-tester` en mode `subagent` (non dans menu principal)

2. **Ajuster les permissions** de chaque agent pour conserver la cohérence entre mode et capacités :
   - Build : permissions élargies en mode `all`, restrictions clés conservées en tant que sous-agent de Sx-automation
   - Sx-automation : permissions actuelles maintenues (read/glob/grep allow, tout le reste deny) avec possibilité lève temporaire pour commandes spécifiques

3. **S'assurer que les adapters OpenCode** supportent le chargement dynamique des compétences `security-review`, `tdd-workflow`, `verification-loop` selon les besoins de Sx-automation.

### Nouvelles compétences ou adaptations

4. **Adapter Sx-automation** pour qu'il puisse :
   - Charger sélectivement les skills selon la classification de la mission (via Task Router / SXAG rules)
   - Transmettre le contexte via Shared Memory checkpoints avant chaque délégation
   - Gérer les checkpoints `START`/`STEP`/`RISK`/`END` pour chaque sous-agent
   - Récupérer et consolider les rapports des sous-agents
   - Déclencher Review et Security Tester selon les surfaces touchées

5. **Mettre à jour les templates** existants si nécessaire :
   - Vérifier que `REVIEW-REPORT-TEMPLATE.md` et `VERIFICATION-REPORT-TEMPLATE.md` intègrent les champs requis pour les rapports consolidés par Sx-automation.
   - S'assurer que les champs `project_id`, `task`, `commits`, `proofs` dans les checkpoints sont compatibles avec le format attendu.

### Documentation et formation

6. **Mettre à jour la documentation utilisateur** OpenCode Desktop pour :
   - Expliquer que Sx-automation est le point d'entrée recommandé pour les missions orchestrées
   - Préserver le choix direct de Build et Plan
   - Décrire le workflow type lorsqu'on sélectionne Sx-automation

7. **Documenter les mécanismes de transmission de contexte** :
   - Format des checkpoints Shared Memory
   - Structure des handoffs entre Sx-automation et les sous-agents
   - Liste des champs obligatoires pour chaque type de mission

### Considérations de gouvernance

8. **S'assurer que les opérations sensibles** restent sous gouvernance propriétaire :
   - Aucune modification du périmètre V1 sans décision explicite
   - Aucun changement d'architecture sans autorisation propriétaire
   - Aucune activation/désactivation de Lot 6 sans décision propriétaire

9. **Établir des limites de délégation** :
   - Nombre maximum de niveaux de délégation (recommandé : 1 niveau profond, Sx-automation → sous-agent)
   - Conditions d'arrêt claires pour chaque type d'agent
   - Déclaration de `preservation` requise avant chaque checkpoint `END`

## 16. Recommandation finale motivée

### Réponse aux questions centrales de la décision finale

1. **Sx-automation peut-il réellement devenir le point d'entrée unique des missions orchestrées ?**
   - **Oui**, à condition que son architecture de délégation soit correctement conçue et que les mécanismes de transmission de contexte via Shared Memory fonctionnent comme spécifié. Sx-automation en mode `primary` peut recevoir la mission, déterminer les compétences nécessaires via le Task Router / SXAG rules, déléguer aux spécialistes appropriés, récupérer leurs résultats, appliquer les Gates et produire un compte rendu consolidé. L'utilisateur conserve la possibilité de sélectionner directement Build ou Plan lorsqu'il le souhaite.

2. **Build peut-il être à la fois sélectionnable directement et délégable par Sx-automation ?**
   - **Oui**, mais uniquement si Build est configuré en mode `all`. C'est le seul mode qui garantit à la fois la visibilité dans le menu OpenCode et la capacité d'être lancé par Sx-automation comme sous-agent. Sans mode `all`, Build serait soit sélectionnable directement (mais pas délégable), soit délégable (mais pas dans le menu). Le compromis `all` permet les deux cas d'usage.

3. **Plan doit-il rester `primary` ou devenir `all` ?**
   - **Rester `primary`**. Plan a besoin d'être accessible directement par l'utilisateur pour les missions d'analyse et de planification. Le mode `primary` suffit car Plan n'a pas besoin d'être systématiquement délégé par Sx-automation — il peut être sélectionné directement. Le mode `all` serait un choix optionnel si l'utilisateur doit aussi pouvoir travailler directement avec Plan en parallèle de Sx-automation, mais `primary` est le choix par défaut et le plus cohérent avec l'architecture étudiée.

4. **Review et Security Tester doivent-ils être `subagent` ou `all` ?**
   - **`subagent`**. Ces deux spécialistes doivent rester en mode `subagent` pour plusieurs raisons :
     - Ils ne doivent pas apparaître dans le menu principal (éviter une utilisation accidentelle qui contredit le rôle d'orchestrateur de Sx-automation).
     - Leur rôle est la revue indépendante et les tests de sécurité spécialisés, qui s'intègrent naturellement dans un workflow orchestré par Sx-automation.
     - Les rendre `all` ou sélectionnables directement affaiblirait le principe selon lequel l'utilisateur ne change pas d'agent à chaque étape d'une mission orchestrée.
     - Sx-automation sollicite ces agents selon les besoins du périmètre ; l'utilisateur n'a pas besoin de les sélectionner manuellement.

5. **Un agent `Main` distinct est-il nécessaire ?**
   - **Non**. Sx-automation remplit déjà le rôle d'orchestrateur principal avec toutes les capacités nécessaires. La création d'un agent `Main` créerait un doublon inutile, complexifierait l'interface utilisateur (deux agents `primary` dans le menu) et irait à contre-courant de l'hypothèse SXAG selon laquelle l'orchestration doit être concentrée en un point d'entrée. Aucun besoin fonctionnel démontré ne justifie cette addition.

6. **Comment Sx-automation transmet-il le contexte, les règles et les checkpoints ?**
   - Via **Shared Memory checkpoints** (`write_checkpoint`, `latest_checkpoint`, `resume_brief`) et **handoffs formels** (`write_handoff`, `read_handoff`). Le contexte comprend :
     - Objectif exact et périmètre autorisé
     - Règles SentinelX applicables (invariants §4, DEC-05, etc.)
     - Checkpoint de départ (base_commit, état initial)
     - Fichiers ou composants concernés
     - Travaux déjà réalisés (work_done, tests)
     - Tâches interdites
     - Critères de réussite et preuves attendues
     - Conditions d'arrêt
     - Informations de reprise (session_id, next_action)
   
   Sx-automation écrit un checkpoint `START` avant de déléguer et récupère les checkpoints intermédiaires (`STEP`) et finaux (`END`) de chaque sous-agent. Les handoffs incluent les références de preuves et les summaries de travail accompli.

7. **Comment garantir que les agents ne se bloquent pas mutuellement par leurs permissions ?**
   - Chaque agent évalue **indépendamment** ses propres permissions pour chaque action ; les permissions du parent ne sont pas automatiquement transmises ni réduites.
   - Sx-automation, en tant qu'orchestrateur `primary`, maintient des restrictions `deny` fortes mais peut lever temporairement ces restrictions pour des commandes spécifiques lorsqu'il estime que la délégation n'est pas nécessaire et qu'une exécution directe est plus efficace.
   - **Règle d'or** : Sx-automation privilégie la délégation aux spécialistes mais peut réaliser directement des tâches simples (vérification AST, grep basique, lecture de fichier) lorsqu'il juge cela plus efficace.
   - Les restrictions `subagent: deny` dans les permissions des sous-agents (Review, Security Tester) garantissent qu'ils ne récursivement délèguent pas, empêchant les boucles.
   - Les checkpoints Shared Memory avec déclaration de `preservation` assurent que l'état réel est toujours connu, même si une délégation échoue ou est interrompue.

8. **Quel workflow est le plus fiable pour implémenter, tester, reviewer et valider une fonctionnalité SentinelX ?**
   - Le workflow suivant, tel qu'étudié dans les 5 scénarios de la mission, offre la plus grande fiabilité :
     1. **Sx-automation reçoit la mission** et classe le type de travail
     2. **Build (all, sous-agent)** implémente la fonctionnalité + tests unitaires (skill `tdd-workflow`)
     3. **Vérification-loop** s'exécute automatiquement pour vérifier syntaxe, invariants §4, tests
     4. **Review (subagent)** effectue une contre-revue indépendante si la surface le justifie (modifications importantes, logique complexe, surfaces sensibles)
     5. **Security Tester (subagent)** est sollicité si la modification touche surfaces sensibles (network, credentials, XML non fiable, chemins, permissions, DEC-05)
     6. **Sx-automation vérifie** l'ensemble des rapports et preuves récoltés
     7. **Gates SXAG** sont appliquées (vérification des résultats, conformité aux décisions propriétaires)
     8. **Compte rendu consolidé** présenté à l'utilisateur avec :
         - Résumé de ce qui a été fait
         - Rapports de Build, Review, Security Tester le cas échéant
         - Éventuels reserves ou limites
         - Prochaines actions recommandées
     9. **Checkpoint END** partagé avec état réel et preservation déclaré

   Ce workflow est cyclique mais pas automatique : Sx-automation décide à chaque étape quelles délégations sont nécessaires en fonction du périmètre et des règles SXAG.

10. **Quels changements précis seraient nécessaires pour réaliser cette architecture après validation du rapport ?**
    - Voir la section 14 (configuration cible JSONC propositionnelle) et la section 15 (liste des changements nécessaires).
    - Les changements principaux portent sur la configuration `opencode.json` (modes agents, permissions) et l'adaptation de Sx-automation pour qu'il utilise les mécanismes Shared Memory et Task Router existants.
    - Aucune modification de Core SXAG, de Registry, de Harness ou de Gates n'est nécessaire — ces composants sont déjà supposés opérationnels selon l'hypothèse de la mission.
    - Les adaptations OpenCode seraient nécessaires mais resteraient dans la configuration et la définition des agents, pas dans le Core.

### Recommandation globale

**L'architecture proposée est viable et recommandée**, à condition que :

1. Sx-automation reste en mode `primary` comme point d'entrée unique pour les missions orchestrées.
2. Build soit configuré en mode `all` pour permettre à la fois la sélection directe et la délégation.
3. Plan reste en mode `primary` pour l'accessibilité directe.
4. Review et Security Tester restent en mode `subagent`, non sélectionnables directement dans le menu principal.
5. La transmission de contexte via Shared Memory checkpoints et handoffs soit systématique et complète.
6. Le propriétaire conserve son autorité sur les opérations sensibles (modifications de périmètre, décisions d'architecture, activation de Lot 6).
7. L'utilisateur conserve la possibilité de contourner Sx-automation en sélectionnant directement Build ou Plan lorsqu'il le souhaite.

Cette architecture répond au but de la mission : permettre à l'utilisateur de sélectionner Sx-automation comme point d'entrée habituel pour toutes ses missions SentinelX, sans devoir changer manuellement d'agent à chaque étape, tout en conservant la flexibilité de travailler directement avec Build ou Plan quand le situation l'exige.

---

**Statut** : Rapport d'étude Read Only — aucune implémentation n'a été effectuée. Le présent rapport sert de base à une décision ultérieure du propriétaire.

**Hypothèses validées** : SXAG opérationnel à 100 % (Shared Memory, Registry, Harness, Gates, Task Router, adapters, checkpoints, spécialistes, mécanismes de traçabilité).

**Non vérifié en exécution** : Le comportement réel des permissions en contexte de délégation multi-agent, qui aurait nécessité des tests d'exécution qui dépassent la portée Read Only de cette mission.