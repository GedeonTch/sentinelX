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

## 14. Exemple de configuration cible JSONC (proposition initiale — SUPERSEDÉE PAR L'ERRATUM §17)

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

---

## 17. ERRATUM CIBLÉ — CORRECTIONS NORMATIVES DE L'ÉTUDE

**Date :** 2026-12-24  
**Portée :** correction de l'interprétation des modes OpenCode, de la délégation, des identifiants d'agents et des permissions.  
**Statut :** cet erratum fait autorité sur toute formulation contradictoire des sections 2, 4, 5, 6, 7, 14, 15 et 16.  
**Important :** l'exemple JSONC de la section 14 est une proposition initiale non exécutable et est **supersédé** par les corrections ci-dessous. Il ne doit pas être appliqué tel quel.

### 17.1 Agents natifs : correction de l'inventaire

OpenCode V2 fournit déjà les agents natifs suivants, même lorsqu'ils ne sont pas déclarés explicitement dans `opencode.json` :

| ID natif | Mode natif | Fonction |
|---|---|---|
| `build` | `primary` | Développement, édition et exécution des commandes |
| `plan` | `primary` | Analyse et planification, avec restrictions d'édition |
| `general` | `subagent` | Travail général délégué |
| `explore` | `subagent` | Exploration en lecture seule |

Une entrée `agents.build` ou `agents.plan` dans la configuration constitue une surcharge de l'agent natif correspondant ; son absence dans le fichier ne signifie pas que l'agent natif n'existe pas.

Les modes `general` et `explore` ne sont pas des modes `primary` par défaut et ne doivent pas être présentés comme des choix natifs ordinaires du menu principal.

Le mode d'un agent détermine où il peut être exécuté. Il ne lui accorde pas, à lui seul, des permissions techniques plus élevées. Les permissions restent déterminées séparément par les règles globales, les règles propres à l'agent et les politiques applicables.

Référence : https://opencode.ai/docs/agents/

### 17.2 Architecture corrigée des agents

L'architecture retenue pour la suite de l'étude est :

| Agent / ID canonique | Mode | Sélection directe | Délégation par Sx-automation | Responsabilité |
|---|---|---:|---:|---|
| `sx-automation` | `primary` | Oui | — | Orchestration des missions SXAG |
| `build` (natif) | `all` | Oui | Oui | Implémentation, commandes et tests |
| `plan` (natif) | `primary` | Oui | Non | Analyse et planification directe |
| `code-reviewer` (existant) | `subagent` | Non | Oui | Contre-revue générale |
| `python-reviewer` (existant) | `subagent` | Non | Oui | Contre-revue Python |
| `security-reviewer` (existant) | `subagent` | Non | Oui | Revue de sécurité statique |
| `security-tester` (à créer seulement si approuvé) | `subagent` | Non | Oui | Tests de sécurité exécutables en environnement isolé |

Les identifiants `review` et `security-tester` utilisés dans la proposition initiale ne doivent pas être considérés comme des agents déjà présents. Le dépôt contient déjà `code-reviewer`, `python-reviewer` et `security-reviewer`.

Pour éviter les doublons :
- utiliser `code-reviewer` et `python-reviewer` pour la revue indépendante ;
- conserver `security-reviewer` pour l'analyse de sécurité en lecture seule ;
- ne créer un agent distinct `security-tester` que si l'exécution de tests actifs est réellement nécessaire et si son environnement isolé est défini.

Le rôle du Security Tester ne doit pas être attribué implicitement à `security-reviewer` : une checklist de revue statique et l'exécution de tests de sécurité sont deux responsabilités différentes.

### 17.3 Correction du mode Plan

Le mode `primary` permet à Plan d'être sélectionné directement, mais ne permet pas de le lancer avec l'outil de délégation `subagent`.

En conséquence :
- Plan reste `primary` ;
- Sx-automation ne tente pas de déléguer à l'agent natif `plan` ;
- pour une mission de planification reçue via Sx-automation, celui-ci réalise la préparation avec ses capacités propres et les composants SXAG disponibles ;
- lorsque l'utilisateur souhaite le comportement spécifique de l'agent natif Plan, il peut le sélectionner directement ;
- si une délégation automatique de planification devient ultérieurement indispensable, elle nécessitera un agent distinct en mode `subagent`, avec un identifiant et une responsabilité non redondants. Cette création n'est pas décidée par le présent erratum.

La ligne de la section 5 indiquant que Plan peut être délégué par Sx-automation est donc annulée.

### 17.4 Correction du droit de délégation de Sx-automation

Sx-automation doit pouvoir lancer les sous-agents autorisés. Sa règle initiale `subagent: deny *` bloquait précisément cette capacité.

La résolution correcte consiste à placer le refus général avant les exceptions nominatives :

```jsonc
"agents": {
  "sx-automation": {
    "mode": "primary",
    "permissions": [
      { "action": "subagent", "resource": "*", "effect": "deny" },
      { "action": "subagent", "resource": "build", "effect": "allow" },
      { "action": "subagent", "resource": "code-reviewer", "effect": "allow" },
      { "action": "subagent", "resource": "python-reviewer", "effect": "allow" },
      { "action": "subagent", "resource": "security-reviewer", "effect": "allow" }
    ]
  }
}
```

N'ajouter `security-tester` à cette liste que si cet agent distinct est effectivement créé, déclaré dans le Registry et autorisé dans le périmètre de la mission.

La règle `subagent` contrôle les agents enfants que le parent est autorisé à lancer. Elle ne doit pas être confondue avec le mode de l'agent enfant.

Les agents enfants doivent avoir leur propre configuration de permissions. Ils ne reçoivent pas automatiquement une copie restreinte des permissions du parent. Les règles globales s'appliquent d'abord, puis les règles propres à l'agent peuvent les affiner ; la dernière règle correspondante l'emporte.

### 17.5 Permissions corrigées par responsabilité

**Build (`build`, mode `all`)**
- conserver les capacités natives de développement ;
- autoriser explicitement les outils d'édition et Shell nécessaires à l'implémentation et aux tests ;
- autoriser les Skills nécessaires, notamment `tdd-workflow` et, lorsque pertinent, `verification-loop` ;
- ne pas lui accorder automatiquement la délégation récursive : Build n'a pas besoin de lancer d'autres sous-agents dans le workflow cible ;
- préserver les contrôles du dépôt et les décisions réservées au propriétaire.

Le mode `all` permet à Build d'être sélectionné directement ou lancé par Sx-automation. Il ne signifie pas que Build doit recevoir toutes les permissions sans distinction.

**Plan (`plan`, mode `primary`)**
- conserver les restrictions natives d'édition des fichiers du projet ;
- autoriser la lecture, la recherche et l'analyse ;
- ne pas ajouter `shell: allow *`, car une commande Shell pourrait modifier les fichiers indirectement ;
- définir, si nécessaire, une liste limitée de commandes de diagnostic non modificatrices ; toute commande hors périmètre reste contrôlée ;
- ne pas lui attribuer de délégation automatique.

Une permission `edit: deny` ne suffit pas à garantir la lecture seule si Shell peut modifier le système de fichiers. Une garantie forte exige un workspace réellement non modifiable ou une isolation au niveau OS.

**Sx-automation (`sx-automation`, mode `primary`)**
- autoriser explicitement les sous-agents nommés à la section 17.4 ;
- autoriser les Skills d'orchestration nécessaires, après vérification de leur usage réel ;
- conserver la lecture et les opérations de coordination ;
- ne pas lui accorder Shell ou l'édition générale du code simplement pour compenser une intégration manquante ;
- lui accorder uniquement les opérations de Shared Memory, Registry, Harness et Task Router effectivement nécessaires.

Les checkpoints et handoffs doivent être écrits via les interfaces Shared Memory/SXAG prévues. Si le mécanisme installé écrit directement des fichiers, limiter les droits d'édition aux chemins de mémoire opérationnelle nécessaires, par exemple `sxag/memory/**`, et non à l'ensemble du dépôt. Si le mécanisme repose sur des outils MCP ou des actions dédiées, autoriser ces outils précis plutôt que d'ouvrir l'édition générale.

La permission `execute` montrée dans l'exemple initial n'est pas une action standard à supposer disponible dans OpenCode V2. Ne la conserver que si l'adapter installé démontre explicitement qu'il s'agit d'une action personnalisée valide ; sinon, la retirer.

**Review (`code-reviewer` et `python-reviewer`, mode `subagent`)**
- lecture, recherche et inspection autorisées ;
- édition du code interdite ;
- délégation récursive interdite ;
- Shell reste désactivé pour le profil strictement lecteur ;
- ces spécialistes examinent le diff, le code et les preuves de tests fournis ; l'exécution des tests est confiée à Build ou à un environnement de vérification séparé.

Il ne faut pas prétendre qu'un Reviewer a exécuté une suite de tests s'il n'a fait qu'examiner les résultats transmis.

**Security Reviewer (`security-reviewer`, mode `subagent`)**
- conserver son rôle de revue statique en lecture seule ;
- ne pas lui attribuer des tests réseau actifs si ses permissions interdisent Shell ;
- autoriser uniquement les Skills réellement nécessaires, par exemple `security-review`.

**Security Tester (`security-tester`, mode `subagent`, si créé)**
- il doit pouvoir exécuter les outils de test nécessaires ; un `shell: deny` global rendrait sa mission impossible ;
- une règle `edit: deny` n'empêche pas les modifications indirectes via Shell ;
- avant de lui accorder une liberté Shell étendue, l'exécution doit être réellement isolée au niveau OS/VM/conteneur : sources montées en lecture seule, répertoire de résultats séparé et périmètre réseau limité aux cibles explicitement autorisées ;
- une simple allowlist de commandes OpenCode améliore le contrôle, mais ne constitue pas à elle seule une frontière d'isolation fiable ;
- tant que l'isolation effective n'est pas démontrée, ne pas revendiquer simultanément une exécution Shell générale et une impossibilité garantie de modifier le code.

### 17.6 Skills et règles globales

Les blocages de Skills de la configuration initiale contredisent l'utilisation prévue des Skills.

Les droits doivent être accordés au niveau du rôle :
- Build : `tdd-workflow`, et `verification-loop` si son workflow l'utilise ;
- Review : `verification-loop` seulement si nécessaire ;
- Security Reviewer / Security Tester : `security-review` selon la mission ;
- Sx-automation : Skills d'orchestration effectivement nécessaires.

Si une règle générale `skill: deny *` est conservée, les exceptions nominatives doivent être placées après elle dans les règles effectives de chaque agent concerné.

Ne pas imposer une permission globale `*: deny` uniquement pour reconstruire ensuite une longue liste d'exceptions par agent. Préférer le comportement natif OpenCode lorsqu'aucune restriction SXAG justifiée n'est nécessaire, puis appliquer des restrictions explicites et ciblées aux seuls agents qui en ont besoin.

Examiner aussi les `policies` et les restrictions de plugins séparément des permissions ordinaires : une permission `allow` ne suffit pas à neutraliser un refus dur provenant d'une autre couche.

### 17.7 Workflow corrigé

Le workflow de référence devient :

1. L'utilisateur sélectionne Sx-automation pour une mission orchestrée.
2. Sx-automation consulte les règles, le Registry, le Task Router et le dernier checkpoint pertinent.
3. Il prépare une mission bornée et écrit le checkpoint/handoff requis.
4. Il délègue l'implémentation à Build (`all`, utilisé comme sous-agent).
5. Build écrit le code et exécute les tests dans son périmètre autorisé.
6. Sx-automation vérifie les preuves et déclenche `code-reviewer` et/ou `python-reviewer` selon la nature du changement.
7. Il déclenche `security-reviewer` pour une revue statique des surfaces sensibles.
8. Il déclenche un `security-tester` distinct uniquement lorsqu'un test actif est nécessaire et que son sandbox est opérationnel.
9. Sx-automation confronte les rapports, preuves et résultats, applique les Gates SXAG et rend compte à l'utilisateur.
10. Il écrit le checkpoint END avec le résultat réel, les réserves et les références de preuve.

Review et Security Tester peuvent travailler en parallèle uniquement lorsque leurs entrées sont stables et qu'ils ne modifient pas les mêmes artefacts. La revue du correctif final doit intervenir après les changements de Build.

### 17.8 Rectifications de formulations antérieures

Les formulations suivantes sont remplacées :

- « Sx-automation n'est pas sélectionnable directement » → **Faux** : son mode `primary` le rend sélectionnable directement.
- « General et Explore sont primary par défaut » → **Faux** : ce sont des sous-agents natifs.
- « Plan peut être délégué par Sx-automation » → **Faux en mode primary** : Plan reste sélectionnable directement, sans délégation automatique.
- « Les permissions sont élargies par le mode primary » → **Faux** : le mode et les permissions sont deux dimensions distinctes.
- « Sx-automation peut lever temporairement ses propres deny » → **Non démontré et non retenu** : il doit disposer à l'avance des permissions requises pour ses opérations autorisées ; il ne contourne pas une règle par simple décision du modèle.
- « Security Tester peut tester avec Shell deny » → **Faux** : l'exécution de tests requiert les outils d'exécution nécessaires.
- « edit deny garantit l'absence de modification » → **Faux si Shell reste disponible** : une isolation réelle est nécessaire pour garantir cette propriété.

### 17.9 Conditions préalables à une future implémentation

Avant toute implémentation, établir encore :

1. Les IDs exacts des agents présents dans le Registry et dans la configuration réelle.
2. La correspondance entre `code-reviewer`, `python-reviewer`, `security-reviewer` et les libellés fonctionnels Review / Security Reviewer.
3. La décision de créer ou non un agent distinct `security-tester`.
4. La méthode réelle d'accès de Sx-automation aux APIs Shared Memory, Registry, Harness et Task Router.
5. La possibilité d'isoler Security Tester au niveau OS/VM/conteneur.
6. La résolution effective des règles globales, des règles par agent, des Skills et des `policies` après reload.

Aucune configuration ne doit être installée sur la seule base de cet erratum. La future mission d'implémentation devra effectuer les tests effectifs de délégation et de permissions.

### 17.10 Conclusion corrigée

L'architecture reste recommandée dans son principe :

- Sx-automation (`primary`) est le point d'entrée conseillé pour les missions orchestrées ;
- Build (`all`) reste sélectionnable directement et peut être délégué ;
- Plan (`primary`) reste accessible directement, mais n'est pas délégué par Sx-automation ;
- les spécialistes de revue existants restent des sous-agents en lecture seule ;
- un Security Tester distinct peut être ajouté pour les tests actifs, sous condition d'isolation réelle ;
- les permissions de délégation de Sx-automation doivent autoriser explicitement les IDs nécessaires ;
- la gouvernance SXAG, les Gates et les décisions réservées au propriétaire restent inchangées.

Cette recommandation décrit une architecture cible corrigée. Elle ne prouve pas encore que la délégation et les permissions fonctionnent en exécution ; cette preuve appartient à une mission d'implémentation et de validation distincte.


### 17.11 Précision sur les permissions natives OpenCode V2

Il faut distinguer les règles effectivement chargées et les valeurs par défaut propres aux agents intégrés.

- Dans le moteur générique de permissions V2, si aucune règle ne correspond à l'action et à la ressource demandées, le résultat est `ask`.
- Les agents intégrés possèdent toutefois des comportements et permissions par défaut documentés. Par exemple, Build est présenté comme agent de développement avec accès aux outils et à l'extérieur du workspace autorisés par défaut, tandis que Plan conserve des restrictions d'édition des fichiers ordinaires du projet.
- Les règles globales sont évaluées avant les règles propres à l'agent ; les règles sont combinées et la dernière correspondance l'emporte.
- Les permissions configurées par SXAG peuvent donc modifier le comportement natif de Build ou Plan, même si leur mode reste inchangé.

Ne pas généraliser une politique `allow` universelle à tous les agents, et ne pas généraliser non plus le fallback `ask` sans tenir compte des règles par défaut du built-in concerné.

Pour RESTORE-01, l'agent doit comparer les permissions effectives avant et après les règles SXAG sur la version installée, puis retirer les restrictions SXAG qui causent les blocages techniques injustifiés. Il ne doit ni reconstruire artificiellement une liste gigantesque de règles `allow`, ni supposer qu'une permission absente est toujours autorisée.

Références :
- https://opencode.ai/docs/permissions/
- https://opencode.ai/docs/agents/

### 17.12 Délégation non récursive des agents spécialisés

Le principe de délégation à un seul niveau doit être rendu effectif par les permissions, pas seulement écrit dans les prompts.

Sx-automation est le seul orchestrateur de l'architecture cible et reçoit les autorisations nominatives décrites en 17.4.

Les agents suivants ne doivent pas déléguer à leur tour dans le workflow initial :

- Build (`build`, utilisé comme sous-agent ou sélectionné directement) ;
- Plan (`plan`) ;
- `code-reviewer` ;
- `python-reviewer` ;
- `security-reviewer` ;
- `security-tester`, s'il est créé.

Pour chacun de ces agents, prévoir une règle propre explicite `subagent: deny` sur `*`, sauf décision d'architecture ultérieure documentée et approuvée.

Cette restriction empêche les boucles et la prolifération de sous-agents. Elle ne doit pas être confondue avec le mode de l'agent : Build peut rester `all` (sélection directe et délégation par Sx-automation) tout en n'ayant pas lui-même le droit de lancer des enfants.

Avant de retenir ces règles, vérifier qu'aucune capacité nécessaire à un workflow existant ne dépend d'une délégation récursive. Si une dépendance est découverte, la documenter et demander une décision plutôt que d'ouvrir récursivement tous les agents.


### 17.13 Corrections explicites des sections 6, 8 et 12

Les descriptions initiales ci-dessous sont remplacées par les règles suivantes et ne doivent pas être reprises dans une future implémentation :

**Section 6 — tous les sous-agents ne sont pas en lecture seule.**

La phrase initiale indiquant que « chaque sous-agent opère en lecture seule dans son domaine » est incorrecte.

Les permissions dépendent du rôle :
- Build est un agent d'implémentation et doit pouvoir écrire le code et exécuter les tests dans son workspace.
- `code-reviewer` et `python-reviewer` restent en lecture seule.
- `security-reviewer` reste une revue statique en lecture seule.
- `security-tester`, s'il est créé, a besoin des capacités d'exécution nécessaires, mais uniquement dans un environnement isolé dont les limites OS/réseau sont prouvées.
- Sx-automation coordonne et délègue ; il n'a pas besoin de droits généraux de modification du code pour orchestrer.

**Section 8 — les checkpoints ne doivent pas être supposés accessibles par écriture générale.**

Shared Memory, Registry, Harness et Task Router doivent être utilisés via les interfaces SXAG prévues. Sx-automation reçoit les droits exacts nécessaires à ces interfaces. Il ne faut pas ouvrir `edit: allow *` uniquement pour lui permettre d'écrire un checkpoint si l'API Shared Memory ou un outil dédié existe déjà.

**Section 12 — menu Desktop corrigé.**

Le menu principal attendu expose uniquement les agents sélectionnables :

| Agent dans le menu | Mode |
|---|---|
| Build | `all` |
| Plan | `primary` |
| Sx-automation | `primary` |

`Review`, `Security Tester`, `code-reviewer`, `python-reviewer` et `security-reviewer` ne doivent pas apparaître dans le menu principal lorsqu'ils sont déclarés en mode `subagent`. Ils sont appelés par Sx-automation via la délégation.

Le diagramme de menu de la section 12 est donc une illustration initiale erronée et est remplacé par ce tableau. Le mode `subagent` signifie que l'agent est disponible pour être appelé par un parent autorisé ; il ne signifie pas qu'il figure dans la sélection principale.

### 17.14 Clarification sur les sous-agents appelables et la profondeur

La délégation est contrôlée par la permission `subagent` du parent, dont la ressource est l'ID exact de l'agent enfant. La permission du parent ne change pas le mode de l'enfant.

Dans la configuration cible :
- Sx-automation autorise nominativement Build, code-reviewer, python-reviewer, security-reviewer et, après sa création éventuelle, security-tester ;
- Build, Plan et les spécialistes ne lancent pas eux-mêmes de sous-agents dans le workflow de base ;
- Plan n'est pas un enfant de Sx-automation et demeure sélectionnable directement ;
- seuls les agents déclarés dans un mode compatible avec l'exécution en sous-agent peuvent être invoqués par l'outil de délégation.

La profondeur maximale du workflow standard est donc un niveau : Sx-automation → spécialiste. Les exceptions exigent une décision d'architecture distincte, motivée et testée.

Référence : https://opencode.ai/docs/tools/


### 17.15 Réserve documentaire à résoudre : mode `all` et outil `subagent`

La documentation officielle consultée présente une divergence à ne pas masquer :

- La page **Agents** définit `all` comme un mode qui permet à un agent d'être utilisé comme agent principal ou comme sous-agent.
- La page **Tools / Subagent** précise que seuls les agents en mode `subagent` peuvent être utilisés par l'outil `subagent`.

Références consultées le 2026-12-24 :
- https://opencode.ai/docs/agents/ — sections Modes et Built-ins.
- https://opencode.ai/docs/tools/ — section Automation / Subagent.

La cible `build: all` reste donc une hypothèse à vérifier sur le binaire réellement utilisé (OpenCode Desktop/CLI installé), et non une propriété considérée comme déjà prouvée par l'étude documentaire.

La future validation devra tester sur la version installée :
1. que `build` reste visible et sélectionnable comme agent principal ;
2. que Sx-automation peut effectivement appeler l'ID `build` avec l'outil `subagent` ;
3. que l'enfant démarre avec son propre contexte et ses permissions effectives prévues ;
4. que le résultat revient au parent sans boucle ni délégation récursive.

Si la version installée refuse `build` en mode `all` comme enfant, ne pas contourner le runtime et ne pas marquer l'architecture PASS. Étudier alors un agent de travail distinct, par exemple `build-worker` en mode `subagent`, partageant explicitement les instructions, Skills et critères du profil Build. Le Build natif reste en mode `primary` pour l'usage direct. Cette solution de repli devra éviter la duplication divergente des prompts et des politiques.

Aucune décision définitive entre ces deux options ne doit être prise sur la seule base du texte documentaire : l'essai de délégation sur la version réellement installée tranche.

### 17.16 Portée de la preuve

Le rapport est une étude documentaire et une inspection de configuration. Il ne prouve pas :
- qu'un agent `all` est réellement délégable par la version installée ;
- que la permission `subagent` résout les IDs comme prévu dans le backend installé ;
- que les permissions et politiques des enfants sont effectives après rechargement ;
- que le sandbox de Security Tester est en place ;
- que les appels Shared Memory décrits dans les schémas sont déjà accessibles à Sx-automation avec le profil de permissions proposé.

Ces points sont des critères de validation runtime obligatoires pour la future mission d'implémentation. Le rapport corrigé ne doit pas être utilisé comme configuration exécutable avant cette validation.
