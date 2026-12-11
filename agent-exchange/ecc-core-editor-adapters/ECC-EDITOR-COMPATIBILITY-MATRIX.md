# ECC-EDITOR-COMPATIBILITY-MATRIX.md — Environnements, runtimes et preuves

**Statut : `PROPOSED — OWNER APPROVAL PENDING`.** Matrice documentaire préliminaire ; aucune compatibilité ECC n'est certifiée par ce document.
**Date de révision :** 2026-12-08.
**Modèle/source :** matrice initiale de Kiro ; harmonisation DeepSeek. Contre-revue Copilot attendue.

## 1. Méthode de lecture

Les catégories sont distinctes :

- **Interface** : IDE, CLI, Desktop, ou interface web.
- **Runtime agentique** : charge et applique instructions, expose tools/permissions, invoque agents.
- **Modèle** : moteur de génération éventuellement masqué par un mode Auto ; ce n'est pas un runtime.
- **Orchestrateur** : planifie/coordonne plusieurs exécutions ; OpenCode Automations reste facultatif.

Pour chaque cellule : statut de capacité (`FULL`, `PARTIAL`, `UNSUPPORTED`, `NOT TESTED`), niveau de preuve (`NONE`, `DOCUMENTARY`, `FUNCTIONAL`), périmètre précis et référence. Les cellules globales de capacité comme Shell n'établissent pas que des composants ECC ont été chargés.

`FULL` et `PARTIAL` fonctionnels exigent une exécution tracée dans le runtime avec le composant ECC et le périmètre indiqué. Une étude de format/mécanisme peut être `DOCUMENTARY` mais, tant que le composant ECC n'a pas été chargé, la compatibilité de chargement ECC reste `NOT TESTED`. Les versions non observées sont `NOT VERIFIED`. Une cellule vide n'est pas une affirmation positive.

**Portée OS/runtime :** chaque statut porte sur un tuple Core release / adapter release / OS et version / runtime et version / interface / permissions. Une preuve obtenue sous Linux ne vaut pas sous Windows, ni pour une autre version du runtime ; l'OS non testé reste `NOT TESTED` et ne doit pas être présenté comme compatible. Les profils d'OS peuvent ajouter des vérifications sans changer les 12 contrôles ni les 6 refus.

**Sémantique des états :** `UNSUPPORTED` exige une absence vérifiée de la capacité ou une impossibilité sûre, avec refus explicite ; une simple absence de preuve reste `NOT TESTED`. `PENDING`/`STALE`/`BLOCKED` décrivent respectivement une validation à exécuter, une preuve qui ne couvre plus le tuple courant et un empêchement (source, runtime, approbation, conflit). La promotion `DOCUMENTARY → FUNCTIONAL` exige exécution réelle, preuves conservées, revue indépendante et enregistrement Registry ; elle ne s'étend jamais à un autre tuple sans nouvelle validation.

## 2. Inventaire des interfaces et candidats runtimes

| Cible examinée | Nature d'interface (fait/limite) | Runtime sous-jacent | Modèle | Preuve accessible / statut | Décision d'adapter dans cette proposition |
|---|---|---|---|---|---|
| OpenCode | CLI/TUI harness ; audit d'un clone ECC amont décrit configurations/plugins/subagents | Candidate A : mécanisme OpenCode documenté distinct de Claude hooks | Dépend du provider/config ; aucune version/modèle universel | Audit statique ECC Phase 1 §4.1–4.3 ; aucune exécution de composants ECC SentinelX | candidat d'un Renderer OpenCode, si approuvé ; toutes capacités ECC `NOT TESTED` |
| GitHub Copilot CLI | interface CLI agentique | Candidate C1 : CLI et modèle Auto observés ; équivalence à Copilot IDE non établie | Mode Auto, modèle exact non exposé dans contre-revue | Contre-revue en lecture seule dans workspace ECC ; ne prouve pas chargement ECC | candidat à instruire/Renderer sous approbation ; ECC `NOT TESTED` |
| GitHub Copilot dans IDE | extension IDE / mode agent (selon description, pas vérifié ici) | C2 : `NOT VERIFIED`; relation à C1 non établie | `NOT VERIFIED` | aucune preuve exploitable suffisante dans les pièces consultées | pas de Renderer séparé avant vérification ; éventuellement C1 si mécanisme identique |
| Kiro | IDE agentique/spec-driven, workspace `.kiro` et tâches observés | Candidate D : distinct en interface/mécanismes de specs, mais besoin d'un adapter distinct doit être confirmé par différence pertinente | modèle utilisé dans cette session non certifiable par les documents | fichiers spec et exécution outillée Kiro de cette mission ; aucun composant ECC chargé | candidat ; `NOT TESTED` pour ECC |
| Claude Code | CLI/runtime agentique ; audit amont montre `CLAUDE.md`/hooks Claude | Candidate B : mécanisme décrit comme distinct du plugin OpenCode dans audit statique | non établi pour cette session/documentation | audit ECC Phase 1 §3.3 et §4 ; pas de composant ECC SentinelX chargé | candidat documentaire ; `NOT TESTED` fonctionnel ECC |
| Freebuff | interface/client d'agent utilisé pour travaux ECC | F : runtime sous-jacent non exposé | modèle de la livraison non vérifiable selon rapport | livraison L0–L6 documentée, sans mécanisme ECC établi | aucun Renderer dédié tant que runtime distinct non prouvé |
| Antigravity | environnement d'IDE/revue décrit par l'usage | E : runtime/mécanisme interne `NOT VERIFIED` | `NOT VERIFIED` | rapports de revue montrent usages, pas l'intégration ECC | aucun Renderer dédié tant que runtime distinct non prouvé |
| Autres | dépend de la cible future : éditeur, CLI, modèle ou orchestrateur | `NOT VERIFIED` jusqu'à observation | `NOT VERIFIED` | aucune cible spécifiée | inventorier d'abord, regrouper par runtime prouvé |

Les lettres A/B/C1/C2/D/E/F sont des identifiants de travail de cette matrice, pas des noms de protocoles standard ni des versions. Les runtimes distincts A/B/C1/D sont des candidats au vu des dossiers existants, mais le nombre minimal d'adapters n'est pas une décision propriétaire ; C2/E/F restent à instruire.

## 3. Compatibilité des capacités avec les composants ECC

Toutes les entrées ci-dessous concernent **l'usage des composants ECC-SentinelX** (agents, skills, rules, templates), et non l'existence générale d'une fonction dans l'environnement. État de départ conservateur, en attente d'essai de renderer :

| Capacité ECC | OpenCode | Copilot CLI | Copilot IDE | Kiro | Claude Code | Freebuff | Antigravity | Autres |
|---|---|---|---|---|---|---|---|---|
| Charger Core/agents ECC | NOT TESTED / NONE | NOT TESTED / NONE | NOT TESTED / NONE | NOT TESTED / NONE | NOT TESTED / NONE | NOT TESTED / NONE | NOT TESTED / NONE | NOT TESTED / NONE |
| Invoquer rôle ECC avec responsabilité canonique | NOT TESTED / NONE | NOT TESTED / NONE | NOT TESTED / NONE | NOT TESTED / NONE | NOT TESTED / NONE | NOT TESTED / NONE | NOT TESTED / NONE | NOT TESTED / NONE |
| Accéder/exécuter skill ECC entier | NOT TESTED / NONE | NOT TESTED / NONE | NOT TESTED / NONE | NOT TESTED / NONE | NOT TESTED / NONE | NOT TESTED / NONE | NOT TESTED / NONE | NOT TESTED / NONE |
| Appliquer rules ECC/SentinelX dans runtime | NOT TESTED / NONE | NOT TESTED / NONE | NOT TESTED / NONE | NOT TESTED / NONE | NOT TESTED / NONE | NOT TESTED / NONE | NOT TESTED / NONE | NOT TESTED / NONE |
| Utiliser templates ECC avec preuves attendues | NOT TESTED / NONE | NOT TESTED / NONE | NOT TESTED / NONE | NOT TESTED / NONE | NOT TESTED / NONE | NOT TESTED / NONE | NOT TESTED / NONE | NOT TESTED / NONE |
| Permissions ECC/compensations testées | NOT TESTED / NONE | NOT TESTED / NONE | NOT TESTED / NONE | NOT TESTED / NONE | NOT TESTED / NONE | NOT TESTED / NONE | NOT TESTED / NONE | NOT TESTED / NONE |
| Renderer/manifest conforme au contrat | NOT TESTED / NONE | NOT TESTED / NONE | NOT TESTED / NONE | NOT TESTED / NONE | NOT TESTED / NONE | NOT TESTED / NONE | NOT TESTED / NONE | NOT TESTED / NONE |
| Harness ECC exécuté | NOT TESTED / NONE | NOT TESTED / NONE | NOT TESTED / NONE | NOT TESTED / NONE | NOT TESTED / NONE | NOT TESTED / NONE | NOT TESTED / NONE | NOT TESTED / NONE |

**Interprétation :** aucune capacité ECC ne dispose d'une preuve fonctionnelle d'intégration à ce stade. Les comportements historiques d'agent (ex. lecture seule Copilot, livraison Freebuff ou revue Antigravity) sont des preuves d'activités particulières, non des preuves de chargement de règles ECC ou d'un Adapter Renderer conforme. Aucune cellule ne doit être lue comme `UNSUPPORTED` : l'absence actuelle de preuve est `NOT TESTED`. Aucune activation de Renderer n'est possible sur la base de cette matrice.

## 4. Observations d'outillage générique — hors statut d'adapter ECC

Ces observations historiques servent à prioriser l'investigation ; elles ne remplissent aucune cellule positive de la matrice ECC sans Harness.

| Environnement | Observation générique disponible | Niveau/limites |
|---|---|---|
| OpenCode | Audit statique décrit configuration, plugins/subagents/permissions dans le clone amont ECC et une différence de portage des hooks | DOCUMENTARY, audit statique ; pas d'exécution ECC SentinelX ni vérification actuelle de version |
| Copilot CLI | Contre-revue exécutée en mode lecture seule, shell/commandes et contrôles Git read-only ; modèle Auto non exposé | FUNCTIONAL pour cette activité passée seulement, non preuve de charge ECC ou garantie générale |
| Copilot IDE | mécanismes non établis | NONE / NOT TESTED |
| Kiro | session présente montre specs/outils workspace/subagent dans ce travail | FUNCTIONAL de session pour outils génériques seulement ; non preuve ECC |
| Claude Code | sources amont montrent configurations/hooks formatés pour Claude Code | DOCUMENTARY et statique ; pas de test courant ni de compatibilité ECC |
| Freebuff | rapport L0–L6 rapporte des livraisons et usages; runtime interne non exposé | FUNCTIONAL historique pour ces travaux seulement ; mapping à ECC `NOT TESTED` |
| Antigravity | rapports décrivent des revues/commandes liées | FUNCTIONAL pour ces revues rapportées seulement ; runtime/mapping ECC `NOT TESTED` |

La présence d'un shell, sous-agent, hooks, permissions ou format Markdown décrit un mécanisme possible ; elle ne signifie ni que le runtime applique correctement les règles de cette mission, ni que le Core ECC a été chargé.

## 5. Répertoire de preuves et limites

1. `agent-exchange/ecc-audit/ECC-PHASE-1-CLONE-ET-AUDIT.md` — audit statique du clone ECC amont, mécanismes OpenCode/Claude, limites de parité ; ce n'est pas un test d'adapter SentinelX.
2. `~/sandbox/ECC-SentinelX/ECC-INDEPENDENT-COUNTER-REVIEW-COPILOT.md` — activité de Copilot CLI en lecture seule ; modèle sous-jacent non exposé ; ECC non chargé.
3. `~/sandbox/ECC-SentinelX/reports/ECC-SENTINELX-FINAL-REPORT.md` — état L0–L6/inventaire ECC ; plusieurs comptes et empreintes sont datés. L'addendum annonce 22 fichiers (15 composants + 7 rapports) au 2026-12-07, vérifié par inventaire courant le 2026-12-08.
4. `agent-exchange/tool-01/TOOL-01-ANTIGRAVITY-REVIEW-V2.md` — éléments d'usage/revue Antigravity, sans preuve du runtime sous-jacent.
5. `agent-exchange/opencode-automations/OPENCODE-AUTOMATIONS-PHASE-0-SPEC.md` et revue associée — séparation, wrappers portables et PC intermittent ; ne prouve pas une capacité ECC d'OpenCode et n'est pas modifié.
6. Fichiers `.kiro/specs/ecc-core-editor-adapters/` — la présence de ce dossier est preuve du document de conception, pas de chargement fonctionnel ECC.

### Limites

- Versions de chaque produit/runtime et OS de validation : `NOT VERIFIED` dans la présente mission ; aucun tuple fonctionnel n'est établi.
- Aucun composant ECC n'est chargé par ces tests de conception ; toutes capacités ECC demeurent `NOT TESTED`. Windows n'a pas été exercé : il reste `NOT TESTED` pour toute capacité.
- Copilot CLI et IDE ne sont pas regroupés tant que leur mécanisme de chargement/permissions n'est pas comparé.
- Freebuff et Antigravity ne sont pas transformés en adapters distincts sans runtime établi.
- Aucun benchmark de modèle ; un modèle n'est pas un runtime et le mode Auto peut masquer son identité.
- Le workspace ECC est dans un work tree Git parent selon le rapport Copilot : pas de commande mutatrice ni de recommandation `git add` globale dans ce dossier.

## 6. Prochaines vérifications (pas autorisées implicitement)

Avant toute future matrice plus précise ou adapter :
1. relever les versions exactes et la nature de l'interface/runtime sans installation ;
2. pour Copilot IDE, vérifier mécanismes d'instructions, skills, agents et permissions puis comparer à Copilot CLI ;
3. pour Freebuff/Antigravity, établir le runtime, les outils, l'isolation et les permissions ; si impossible, garder `NOT TESTED` ;
4. n'exécuter les composants ECC et Harness que dans un ticket et un environnement approuvés ;
5. choisir l'identifiant adapter par runtime établi, non par nom de produit.

La décision d'architecture Candidate 2 et toute autorisation d'implémentation demeurent exclusivement à la main du propriétaire.
