# SXAG — Politique de routage des missions et des agents (Task Router)

**Statut :** politique de décision légère, non normative vis-à-vis du Core SXAG. Elle ne constitue ni une acceptation propriétaire, ni une activation, ni une preuve de capacité `FULL`.
**Portée :** tout agent qui reçoit une mission SentinelX, dans OpenCode comme dans une future porte d'entrée externe.
**Références supérieures :** `AGENTS.md`, `docs/project-reference/README.md`, `docs/MASTER-REFERENCE.md`, `docs/IMPLEMENTATION-TRACKING.md` et les documents techniques applicables à la mission.
**Date :** 2026-12-17

## 0. Nature et limites du Router

Le SXAG Task Router est une **politique de décision**, pas un moteur d'orchestration. Il indique à un agent :

- les documents à consulter et l'ordre de cette consultation ;
- les conditions de chargement explicite des trois Skills Core ;
- les conditions de recours aux quatre spécialistes ;
- les moments d'enregistrement des checkpoints Shared Memory ;
- les preuves minimales à fournir avant le handoff.

Il ne crée :

- aucun composant Core ni aucune modification des 15 composants normatifs ;
- aucun manifeste, aucune API, aucun daemon, aucun service ni état persistant ;
- aucun mécanisme d'auto-apprentissage ou d'invocation automatique ;
- aucun second format de mémoire ou de checkpoint.

Le protocole Shared Memory existant reste l'unique référence pour les checkpoints
(`sxag/memory/README.md`, `sxag/memory/checkpoint.py`). Les Skills et agents restent les
sources uniques dans `sxag/core/skills/` et `sxag/core/agents/`. Ce document ne recopie
aucun de leurs corps normatifs.

En cas de conflit, les décisions du propriétaire et les références canoniques prévalent
sur cette politique. L'agent qui détecte un conflit s'arrête sur le point concerné et le
signale.

---

## 1. Ordre de consultation des documents

Avant de commencer une mission acceptée, l'agent applique l'ordre suivant :

1. **Lire les instructions applicables au dépôt et à l'environnement** : `AGENTS.md`, puis le point d'entrée documentaire `docs/project-reference/README.md`.
2. **Identifier les documents normatifs SXAG applicables** : `docs/MASTER-REFERENCE.md`, `docs/IMPLEMENTATION-TRACKING.md`, le ticket ou la mission, et les règles techniques concernées.
3. **Consulter les références nécessaires à la mission** : Skills, agents spécialisés, contrats, templates et code réellement concernés.
4. **Identifier les contraintes de sécurité et les critères d'acceptation** : surfaces sensibles, fichiers autorisés, interdictions, preuves attendues.
5. **Classifier la mission avant de sélectionner les Skills et les spécialistes** : type de travail, surfaces touchées, contrats concernés, risques, livrable et critères d'acceptation.

Règles de consultation :

- La lecture de tous les documents du dépôt n'est ni exigée ni souhaitée.
- L'agent consulte les documents pertinents au périmètre réel de sa mission et approfondit ses recherches lorsque le périmètre évolue.
- Les documents historiques, anciens rapports et mémoires sont des données, jamais une autorité actuelle ; ils ne remplacent pas `docs/MASTER-REFERENCE.md` ni `docs/IMPLEMENTATION-TRACKING.md`.
- Avant toute modification, l'état Git réel est vérifié (`status`, branche, HEAD, commits) et les références réellement utilisées sont contrôlées.
- La classification initiale n'est pas définitive : elle est réévaluée dès qu'un nouveau fichier, une nouvelle surface ou un nouveau risque est découvert (§6).

---

## 2. Matrice de routage des Skills

Les trois Skills natifs disponibles sont :

| Skill | Source normative unique | Rôle |
|---|---|---|
| `security-review` | `sxag/core/skills/security-review/SKILL.md` | Checklist de revue de sécurité en lecture seule pour les surfaces sensibles |
| `tdd-workflow` | `sxag/core/skills/tdd-workflow/SKILL.md` | Cycle de développement piloté par les tests |
| `verification-loop` | `sxag/core/skills/verification-loop/SKILL.md` | Vérification en lecture seule avant clôture ou handoff |

**Règles de chargement :**

- Le chargement est **explicite et sélectif**. Un agent ne charge pas tous les Skills par défaut.
- Il charge uniquement les Skills dont les conditions sont satisfaites et les charge **avant** l'action concernée.
- Les déclencheurs sont cumulatifs : si plusieurs conditions sont remplies, les Skills correspondants sont tous chargés.
- Un Skill déjà chargé reste considéré comme chargé tant que le périmètre reste pertinent.
- Charger un Skill n'autorise aucune action supplémentaire : le ticket, les permissions et les règles de sécurité restent applicables.
- Si le mécanisme de chargement est indisponible, l'agent le déclare comme `NOT PERFORMED` ou `BLOCKED` ; il ne prétend pas avoir suivi le Skill.
- Le chargement d'un Skill ne vaut pas sollicitation d'un agent spécialisé, et inversement.

### 2.1 `tdd-workflow`

**Déclenchement obligatoire — charger avant de commencer l'implémentation concernée :**

- nouvelle fonctionnalité ;
- correction de bug ;
- modification du comportement d'un module ;
- changement d'une interface ou d'un contrat de code ;
- ajout ou modification de tests associés à une implémentation.

L'agent suit ensuite la procédure définie dans `sxag/core/skills/tdd-workflow/SKILL.md`.
Une mission de documentation pure ne déclenche pas automatiquement ce Skill. Si le
périmètre évolue vers du code, des tests, une interface ou un contrat, le déclencheur
s'applique immédiatement et le Skill doit être chargé avant la modification concernée.

### 2.2 `security-review`

**Déclenchement obligatoire — charger avant de modifier l'élément concerné dès que la modification touche l'une de ces surfaces :**

- credentials, secrets ou authentification ;
- permissions, autorisations ou contrôle d'accès ;
- réseau, protocoles ou communications ;
- SQL, accès à la base de données ou requêtes ;
- parsing XML ou JSON ;
- manipulation des chemins et du système de fichiers ;
- HTML, templates et génération de rapports ;
- commandes shell ou exécution de processus externes.

Si le périmètre évolue et touche l'un de ces domaines, l'agent charge
`security-review` **à ce moment-là**, même si la mission initiale ne semblait pas
sensible. En cas de doute sérieux sur une surface équivalente, il applique le principe
de prudence et charge le Skill avant d'agir.

Pour une modification sensible touchant plusieurs modules, l'agent examine en plus la
nécessité de solliciter le spécialiste `security-reviewer` (§3). Le chargement du Skill
est obligatoire ; la sollicitation du spécialiste reste conditionnelle et doit être
justifiée.

### 2.3 `verification-loop`

**Déclenchement obligatoire :**

- avant de déclarer une implémentation terminée ;
- avant une livraison ou un handoff ;
- après les corrections apportées à des échecs de tests ;
- avant de déclarer une correction vérifiée.

L'agent suit les vérifications prévues dans
`sxag/core/skills/verification-loop/SKILL.md` et fournit les résultats réels observés.
Le Skill ne permet jamais de déclarer une validation réussie sans exécution ou preuve
correspondante. Une vérification non exécutée est déclarée `NOT PERFORMED`, `NOT TESTED`
ou `BLOCKED`, jamais `PASS`.

### 2.4 Chargement sélectif et missions sans Skill

- Ne pas charger tous les Skills par défaut.
- Charger uniquement ceux dont les conditions sont satisfaites.
- Conserver les Skills déjà chargés lorsque le périmètre reste pertinent.
- Réévaluer le routage lorsqu'un nouveau fichier sensible ou un nouveau risque est découvert.
- Ne pas charger un Skill inutile pour une mission documentaire pure : une documentation seule ne déclenche ni `tdd-workflow` ni `security-review` par elle-même. `verification-loop` s'applique au moment de la vérification finale et du handoff.
- Une question ou une lecture ponctuelle sans modification, sans livraison et sans handoff peut ne requérir aucun Skill.
- Le rapport de fin de mission liste les Skills réellement chargés, le déclencheur applicable et, le cas échéant, ceux qui ne l'ont pas été.

---

## 3. Matrice de routage des agents spécialisés

Les quatre spécialistes existants sont :

| Agent spécialisé | Source normative unique | Déclenchement |
|---|---|---|
| `security-reviewer` | `sxag/core/agents/security-reviewer.md` | Modification sensible impliquant plusieurs modules, ou besoin d'une revue de sécurité spécialisée |
| `python-reviewer` | `sxag/core/agents/python-reviewer.md` | Code Python complexe, contrats d'interfaces Core ou problèmes de conception Python nécessitant une expertise supplémentaire |
| `build-error-resolver` | `sxag/core/agents/build-error-resolver.md` | Échec reproductible de tests, import, build ou environnement de développement nécessitant un diagnostic |
| `code-reviewer` | `sxag/core/agents/code-reviewer.md` | Modification importante, logique complexe ou changement nécessitant une revue indépendante du code |

### 3.1 Règles de sollicitation

- Un spécialiste n'est **pas sollicité systématiquement**. Le recours doit être justifié par le périmètre ou par un problème réel.
- L'agent principal reste responsable du travail, des décisions de mise en œuvre dans son périmètre, du rapport et du handoff ; une revue spécialisée ne transfère pas cette responsabilité.
- Un spécialiste ne reçoit que le contexte et le périmètre nécessaires : ticket, commit de départ, fichiers ou diff concernés, critères et contraintes utiles. Aucun secret ne lui est transmis.
- Toute intervention réellement effectuée et son résultat sont consignés avec leur preuve ou référence.
- Si un spécialiste recommandé est indisponible, l'agent le déclare `UNAVAILABLE` / `NOT PERFORMED`. Il ne présente jamais cette absence comme une revue effectuée et ne convertit pas l'absence en validation.
- Les rôles sont en lecture seule par défaut conformément à leurs sources Core ; aucune sollicitation n'élargit les permissions de l'agent principal.

### 3.2 Recommandation et sollicitation réellement exécutée

Le Router distingue explicitement deux états :

| État | Signification | Preuve attendue |
|---|---|---|
| `RECOMMENDED` | La condition justifie d'envisager le spécialiste ; aucune sollicitation n'a encore eu lieu | Justification du périmètre ou du problème |
| `SOLICITED` / `COMPLETED` | Le spécialiste a réellement été sollicité et a rendu un résultat | Référence de la sollicitation et résultat observé |
| `FAILED` / `UNAVAILABLE` | La sollicitation a échoué ou le spécialiste n'était pas disponible | Motif observé ; aucun résultat attribué au spécialiste |
| `NOT SOLICITED` | Le recours a été examiné et écarté, ou n'était pas déclenché | Motif bref dans le rapport |

Une recommandation `RECOMMENDED` ne doit jamais être rédigée comme une sollicitation
exécutée. De même, le chargement de `security-review` ne remplace pas une sollicitation
de `security-reviewer` lorsqu'une revue indépendante est requise ; les deux preuves sont
distinctes.

---

## 4. Routage des checkpoints Shared Memory

Le Router réutilise exclusivement le protocole Shared Memory existant. Il ne crée ni
nouveau format, ni nouvelle API, ni nouveau mécanisme de mémoire. Les détails
techniques, les champs et les commandes sont dans `sxag/memory/README.md` et
`sxag/memory/checkpoint.py` (`write_checkpoint`, `latest_checkpoint`, `resume_brief`,
`write_handover`).

Les checkpoints sont enregistrés **pendant le travail**, après les étapes significatives,
et pas seulement à la fin. Un checkpoint ne sauvegarde pas le code : l'état Git et les
commits sont déclarés séparément selon le protocole existant.

| Événement | Quand l'enregistrer | Ce qu'il doit permettre |
|---|---|---|
| `START` | Au début d'une mission acceptée, avant le travail opérationnel | Identifier la mission, son objectif, son contexte de départ et son commit de base |
| `STEP` | Après une étape significative : décision, implémentation ou vérification importante terminée | Préserver les informations nécessaires pour reprendre le travail (fichiers, progrès, tests, prochaine action) |
| `RISK` | Avant une opération risquée ou potentiellement destructive (suppression ou remplacement de données, modification importante de configuration, changement de permissions, opération Git sensible, migration ou modification persistante, action susceptible d'affecter un environnement ou un autre travail) | Consigner l'état et le risque avant l'opération, sans l'utiliser pour effacer une trace antérieure |
| `END` | Avant le handoff final, lorsque le travail effectué est documenté et que son état réel est connu | Clore la chaîne avec l'état exact, les preuves, les risques résiduels et la suite éventuelle |

Règles complémentaires :

- Ne pas enregistrer `END` pour masquer un échec, une tâche incomplète ou un blocage. Si la mission est partielle ou bloquée, l'état réel est déclaré explicitement (`PARTIAL`, `BLOCKED`, réserves et éléments non vérifiés) dans le dernier checkpoint et le rapport ; `END` ne signifie jamais « réussite ».
- Maintenir une distinction claire entre travail terminé, partiellement terminé, bloqué et non vérifié.
- Après un `RISK`, l'exécution dangereuse n'est engagée qu'une fois le checkpoint écrit et son contenu vérifié selon le protocole existant.
- Si une opération risquée échoue ou modifie le plan, un nouveau checkpoint adapté (`STEP`, `RISK` ou `END` selon l'état) est écrit ; les checkpoints précédents ne sont ni modifiés ni supprimés.
- La `preservation` déclarée doit être vraie (`committed-and-pushed`, `committed`, `local-only` ou `none`) et les changements locaux non préservés sont signalés dans `local_changes`.
- Une lecture globale de Shared Memory bloquée par des entrées historiques invalides ne justifie jamais de modifier ou supprimer ces entrées ; l'agent signale la limite et suit la procédure autorisée.

### 4.1 Point d'entrée opérationnel depuis une session OpenCode

Dans un projet SentinelX équipé par l'adapter, le protocole existant reste
`sxag.memory.checkpoint.write_checkpoint` et son stockage
`sxag/memory/handoffs/<project_id>/`. Le point d'entrée CLI suivant réutilise
exactement cette API, sans second format ni stockage :

```text
python3 -m sxag.memory.checkpoint_cli write .sxag/checkpoint-request.json
python3 -m sxag.memory.checkpoint_cli verify .sxag/checkpoint-request.json
```

La requête JSON est confinée au chemin fixe et workspace-relatif
`.sxag/checkpoint-request.json` (aucun autre chemin, symlink ou répertoire
`.sxag` symbolique n'est accepté). Elle déclare les champs existants
`project_id`, `task`, `stage` (`START`, `STEP`, `RISK`, `HANDOVER`, `END`),
`objective`, `work_state`, `next_action`, `sender`, `recipient`, `session_id`,
et optionnellement `progress`, `tests` (liste de paires
`[commande, résultat]`), `files`, `commits`, `proofs`, `risks`,
`local_changes`, `preservation`, `state` et `supersedes`. `START` exige une
chaîne vide et au moins un commit ; les étapes suivantes exigent la tête
existante et héritent du `base_commit` si aucun nouveau commit n'est déclaré.
`verify` compare le dernier checkpoint validé à la requête et échoue si le
contenu diverge.

L'agent écrit la requête dans le workspace avec ses outils d'édition, puis
exécute les commandes de checkpoint avec le shell de l'agent principal. La
politique shell globale autorise les commandes ordinaires (`shell * allow` :
git, pytest, Python, scripts) et place des garde-fous en last-match-wins :
`ask` pour `rm` récursif/force, `git reset --hard`, `git clean` destructif,
`git push` forcé, redirections hors workspace et scanners réseau
(`nmap`, `masscan`, `nc`, `zmap`). Les commandes de
checkpoint, de validation et de test restent donc utilisables :

```text
python3 -m sxag.memory.checkpoint_cli write .sxag/checkpoint-request.json
python3 -m sxag.memory.checkpoint_cli verify .sxag/checkpoint-request.json
python3 -m sxag.tools.opencode_adapter validate
python3 -m sxag.tools.opencode_adapter render --check
python3 -m pytest tests/test_sxag_checkpoint_cli.py
```

Les opérations sensibles demandent une confirmation propriétaire ; `sudo` n'est pas bloqué par une règle SXAG (l'authentification Linux reste gérée par l'hôte). Ces garde-fous portent sur les motifs de commande et de
redirection analysés par le scanner et ne remplacent pas une isolation
système. L'édition reste confinée au workspace (`external_directory` refusé),
`webfetch`, `websearch` et `.env` restent refusés, et les spécialistes
conservent un refus final `shell * deny` qui les maintient en lecture seule.

---

## 5. Preuves obligatoires avant le handoff

Avant de déclarer la mission terminée, l'agent fournit dans son rapport ou son handoff
les éléments suivants. Chaque preuve doit correspondre à la mission réellement effectuée.

| Catégorie | Preuve attendue |
|---|---|
| Git | Branche, HEAD et commits concernés ; état du worktree et distinction des changements non suivis éventuels |
| Modifications | Liste exacte des fichiers modifiés, créés ou supprimés |
| Tests | Commandes réellement exécutées et résultats obtenus (ou mention explicite `NOT PERFORMED` / `NOT TESTED`) |
| Validation | Résultats des contrôles applicables, avec niveau de preuve et limites |
| Skills | Skills réellement chargés, déclencheur et procédure suivie ; Skills non déclenchés si utile ; éventuelle indisponibilité |
| Spécialistes | Sollicitations réellement effectuées, périmètre transmis et résultats ; recommandations non exécutées et indisponibilités |
| Risques | Réserves, anomalies, limites restantes et éléments non vérifiés |
| Shared Memory | Références des checkpoints (`START`, `STEP`, `RISK`, `END` selon le cas) et déclaration de `preservation` |
| Conclusion | `COMPLETE`, `PARTIAL`, `BLOCKED` ou autre état justifié, avec justification factuelle |

Interdictions explicites :

- ne jamais déclarer un test réussi sans l'avoir exécuté ;
- ne jamais transformer un échec attendu en `PASS` sans justification explicite ;
- ne jamais affirmer qu'un spécialiste a été sollicité s'il ne l'a pas été ;
- ne jamais revendiquer une auto-invocation de Skill non démontrée ;
- ne jamais présenter une identité de modèle non vérifiée comme établie (`NOT ESTABLISHED` si elle n'est pas attestée) ;
- ne jamais exposer de secret, de credential ou de valeur sensible dans une preuve ou un journal.

Les preuves portent sur la mission réellement effectuée : aucun modèle de rapport rempli
artificiellement ne remplace l'exécution ou la constatation correspondante.

---

## 6. Changement de périmètre et réévaluation

Le routage n'est pas figé au début de la mission. L'agent réévalue la classification et
le routage dès qu'il découvre :

- un fichier ou une surface sensible non identifiée initialement ;
- un changement d'interface, de contrat, de comportement ou de test ;
- un nouvel obstacle, un échec reproductible ou un risque supplémentaire ;
- une modification du périmètre autorisé par le propriétaire ou le ticket.

Procédure de réévaluation :

1. Réévaluer le périmètre réel : fichiers, contrats, surfaces sensibles, risques et critères d'acceptation.
2. Charger les Skills nouvellement déclenchés, avant de poursuivre l'action concernée.
3. Évaluer si un spécialiste devient nécessaire ; distinguer `RECOMMENDED` de `SOLICITED`.
4. Enregistrer un checkpoint `STEP` ou `RISK` selon l'état, avec la décision et la nouvelle orientation.
5. Conserver les Skills déjà chargés si le périmètre reste pertinent.
6. Appliquer les vérifications correspondantes, dont `verification-loop`, avant le handoff.

**Exemple de référence :** un agent reçoit une mission de documentation seule. Il ne
charge initialement ni `tdd-workflow` ni `security-review`. Pendant son travail, il
découvre qu'une fonction Python doit être modifiée et que cette fonction manipule des
chemins de fichiers. Il doit alors :

1. réévaluer le périmètre ;
2. charger `tdd-workflow` ;
3. charger `security-review` ;
4. examiner si `python-reviewer` ou `security-reviewer` est nécessaire ;
5. continuer les checkpoints selon le protocole existant ;
6. appliquer les vérifications correspondantes, dont `verification-loop`, avant le handoff.

---

## 7. Scénarios de validation fonctionnelle

Les scénarios ci-dessous constituent les vecteurs de validation de la politique. Ils
vérifient qu'aucun déclencheur obligatoire n'est oublié et qu'aucun Skill n'est chargé
systématiquement sans condition. Les déclencheurs restent cumulatifs : lorsqu'un scénario
mentionne une surface sensible et une implémentation, `tdd-workflow` s'ajoute selon §2.1
même si la colonne met d'abord en avant le déclencheur de sécurité.

| ID | Scénario | Skills attendus | Spécialistes et règles attendus |
|---|---|---|---|
| R-01 | Documentation seule avec rapport/handoff | `tdd-workflow` et `security-review` non déclenchés ; `verification-loop` avant livraison/handoff | Aucun par défaut ; `code-reviewer` seulement si une revue indépendante est demandée |
| R-02 | Question ou lecture ponctuelle sans modification, sans livraison ni handoff | Aucun Skill requis ; aucun chargement par défaut | Aucun spécialiste |
| R-03 | Nouvelle fonctionnalité Python | `tdd-workflow` avant implémentation ; `verification-loop` avant clôture ; `security-review` si surface sensible touchée | `python-reviewer` si code complexe/contrats ; `code-reviewer` si changement important ; `security-reviewer` si surface sensible étendue |
| R-04 | Correction d'un bug réseau | `tdd-workflow` + `security-review` ; `verification-loop` avant clôture | `security-reviewer` si modification sensible sur plusieurs modules ou besoin spécialisé |
| R-05 | Modification de permissions | `security-review` ; `tdd-workflow` si code, contrat ou tests modifiés ; `verification-loop` avant clôture | `security-reviewer` si plusieurs modules sensibles ou besoin d'une revue de sécurité spécialisée |
| R-06 | Modification d'une requête SQL | `security-review` ; `tdd-workflow` si implémentation ou tests modifiés ; `verification-loop` avant clôture | `security-reviewer` si modification sensible multi-modules ; `code-reviewer` si changement important |
| R-07 | Modification d'un rapport HTML | `security-review` ; `tdd-workflow` si template, génération ou tests modifiés ; `verification-loop` avant clôture | `code-reviewer` si logique complexe ou changement important ; `security-reviewer` si surface sensible multi-modules |
| R-08 | Échec reproductible d'import ou de build | `build-error-resolver` si nécessaire ; `tdd-workflow` si correction du code ; `verification-loop` après correction et avant clôture | `build-error-resolver` pour le diagnostic ; jamais de correction spontanée sans autorisation |
| R-09 | Fonction Python complexe touchant les interfaces Core | `tdd-workflow` si code modifié ; `security-review` si surface sensible ; `verification-loop` avant clôture | `python-reviewer` si nécessaire pour contrats d'interface/conception Python ; `code-reviewer` si changement important |
| R-10 | Modification sensible sur plusieurs modules | `security-review` ; `tdd-workflow` si implémentation ; `verification-loop` avant clôture | Examen obligatoire de `security-reviewer` ; distinguer `RECOMMENDED` et `SOLICITED` |
| R-11 | Changement complexe ou important | Skills selon les surfaces réellement touchées ; `verification-loop` avant clôture | Examen de `code-reviewer` ; `python-reviewer` si expertise Python nécessaire |
| R-12 | Livraison finale d'une implémentation | `verification-loop` avant livraison/handoff | Soldes des spécialistes effectivement sollicités ou recommandations non exécutées déclarées |
| R-13 | Ajout ou modification de tests associés à une implémentation | `tdd-workflow` avant l'implémentation/les tests ; `verification-loop` après corrections et avant clôture | `build-error-resolver` si échec reproductible de collecte/environnement nécessite un diagnostic |
| R-14 | Modification de parsing XML ou JSON | `security-review` ; `tdd-workflow` si code/tests modifiés ; `verification-loop` avant clôture | `security-reviewer` si surface sensible multi-modules ou besoin spécialisé |
| R-15 | Modification de chemins/fichiers ou commandes shell/processus externes | `security-review` ; `tdd-workflow` si code/tests modifiés ; `verification-loop` avant clôture | `security-reviewer` si plusieurs modules sensibles ; `python-reviewer` si code complexe |
| R-16 | Correction après échec de tests | `tdd-workflow` si correction d'implémentation ; `verification-loop` après correction et avant de déclarer vérifié | `build-error-resolver` si l'échec nécessite un diagnostic d'environnement/import/build |
| R-17 | Spécialiste recommandé puis indisponible | Skills applicables au périmètre réellement traité ; `verification-loop` avant handoff | État `RECOMMENDED` puis `UNAVAILABLE`/`NOT PERFORMED` ; jamais présenté comme une revue effectuée ni comme `PASS` |
| R-18 | Mission documentaire qui découvre une fonction Python manipulant des chemins | Réévaluation : charger `tdd-workflow` + `security-review` ; `verification-loop` avant clôture | Examiner `python-reviewer` ou `security-reviewer` ; consigner `STEP`/`RISK` selon le protocole |
| R-19 | Modification d'authentification ou de credentials | `security-review` ; `tdd-workflow` si code/tests modifiés ; `verification-loop` avant clôture | `security-reviewer` si surface sensible multi-modules ; aucun secret lu ou cité dans les preuves |
| R-20 | Modification de configuration sans changement de code | `security-review` si la configuration touche permissions, réseau ou autre surface sensible ; `verification-loop` avant clôture ; `tdd-workflow` non déclenché sans changement de code/contrat/test | `security-reviewer` si modification sensible multi-modules ; spécialiste non sollicité consigné `NOT SOLICITED` |

### 7.1 Vérification de la politique

La validation fonctionnelle consiste à confronter chaque scénario à la matrice des
déclencheurs et à vérifier que :

- toutes les références de Skills et de spécialistes existent réellement dans le dépôt ;
- chaque déclencheur obligatoire possède une règle explicite ;
- les scénarios sans implémentation ne chargent pas `tdd-workflow` ou `security-review` par défaut ;
- le scénario sans Skill requis ne charge aucun Skill ;
- les distinctions `RECOMMENDED` / `SOLICITED` / `UNAVAILABLE` / `NOT SOLICITED` sont respectées ;
- les quatre événements `START`, `STEP`, `RISK`, `END` et les preuves de handoff sont couverts ;
- le document reste indépendant du runtime et ne modifie ni le Core, ni son manifeste, ni le protocole Shared Memory.

---

## 8. Intégration future et références

Cette politique est indépendante de l'éditeur. Une intégration OpenCode ou une porte
d'entrée d'agents externes peut la lire pour déterminer les décisions de routage, mais
elle ne doit pas la remplacer silencieusement, modifier les sources Core ou prétendre
qu'une invocation automatique est accomplie sans preuve. L'intégration opérationnelle
et la porte d'entrée externe restent des missions distinctes.

Références utilisées par cette politique :

- `AGENTS.md`
- `docs/project-reference/README.md`
- `docs/MASTER-REFERENCE.md`
- `docs/IMPLEMENTATION-TRACKING.md`
- `sxag/core/skills/security-review/SKILL.md`
- `sxag/core/skills/tdd-workflow/SKILL.md`
- `sxag/core/skills/verification-loop/SKILL.md`
- `sxag/core/agents/security-reviewer.md`
- `sxag/core/agents/python-reviewer.md`
- `sxag/core/agents/build-error-resolver.md`
- `sxag/core/agents/code-reviewer.md`
- `sxag/memory/README.md`
- `sxag/memory/checkpoint.py`
