# SENTINELX — Architecture de routage des agents IA

**Version :** 1.0  
**Date :** 29 novembre 2026  
**Statut :** proposition opérationnelle à appliquer après validation du propriétaire  
**Périmètre :** développement, revue, tests, documentation et maintenance de SentinelX dans OpenCode  
**Autorité finale :** propriétaire du produit SentinelX

---

## 1. Objet du document

Ce document définit **quel modèle/agent doit recevoir quelle catégorie de tâche**, dans quel ordre les agents interviennent, qui contrôle leur travail et quelles instructions chacun doit respecter.

Il vise à éviter :

- l'envoi d'une tâche d'architecture à un modèle choisi uniquement parce qu'il est disponible ;
- l'implémentation par plusieurs agents dans le même workspace sans coordination ;
- l'auto-validation du code par le modèle qui l'a écrit ;
- les décisions implicites sur le périmètre, les contrats ou le comportement du produit ;
- la consommation de modèles coûteux pour des tâches simples ;
- les changements non autorisés dans Git, les fichiers préexistants ou les lots déjà acceptés.

**Principe central : un ticket possède un seul agent responsable de l'exécution.** D'autres agents peuvent analyser ou contrôler le résultat, mais ils ne modifient pas simultanément les mêmes fichiers.

Les rôles ci-dessous sont des affectations opérationnelles fondées sur les descriptions et accès fournis par le propriétaire. Ils ne constituent pas un benchmark indépendant des modèles. Les performances réelles doivent être mesurées sur les livraisons SentinelX.

## 2. Hiérarchie et autorité

La hiérarchie n'est pas une hiérarchie de modèles : elle sépare l'autorité produit, l'expertise et l'exécution.

| Niveau | Acteur | Responsabilité | Pouvoir de décision |
|---|---|---|---|
| 0 | **Propriétaire SentinelX** | Périmètre, priorités, arbitrages, approbation des changements fonctionnels/architecturaux, acceptation des lots | **Décision finale** |
| 1 | **Architecte principal — Claude Opus 4.8** | Analyse de conception, contrats, dépendances, risques systémiques, proposition d'architecture | Propose ; ne valide jamais à la place du propriétaire |
| 2 | **Coordinateur de dépôt — Kimi K3.1 Pro** | Exploration du repository, cartographie des dépendances, préflight, préparation des plans et collecte des preuves | Rapporte les faits ; ne décide pas du produit |
| 3 | **Implémenteur désigné** | Implémentation d'un ticket autorisé, dans les fichiers et limites indiqués | Exécute le périmètre approuvé ; ne l'étend pas |
| 4 | **Reviewer indépendant — Grok 4.7 / GPT-6.2 Astra** | Revue contradictoire du diff, recherche de régressions et de violations du contrat | Émet un verdict technique ; ne prononce pas l'acceptation produit |
| 5 | **QA / opérateur de tests — GLM-5.3 Flash** | Exécution des commandes de test autorisées, collecte des sorties et contrôle des inventaires | Rapporte PASS/FAIL ; ne masque pas un échec |

**Règle d'autorité :** un modèle peut recommander, refuser techniquement ou signaler un blocage. Aucun modèle ne peut approuver une décision réservée au propriétaire, considérer le silence comme un accord ou élargir un ticket.

## 3. Registre des modèles et affectations

Les endpoints d'un même modèle accessibles par des fournisseurs différents doivent être suivis séparément. Les quotas, capacités d'outillage, stabilité et historiques d'exécution ne sont pas présumés identiques.

| Modèle / endpoint | Rôle principal | Usage secondaire | À éviter pour |
|---|---|---|---|
| **Claude Opus 4.8 — FreeAIapikey** | Architecte principal ; diagnostic des bugs complexes ; analyse des changements à fort impact | Revue finale d'un changement architectural | Petites retouches, génération répétitive de tests, tâches de routine |
| **Claude Sonnet 5.5 — FreeAIapikey** | **Implémenteur principal** pour les tickets moyens/complexes | Refactorisation bornée, correction de bugs, tests associés | Approbation de ses propres changements ; arbitrage produit |
| **GPT-6.2 Astra — FreeModel (2×)** | Reviewer indépendant haute exigence ; contre-analyse d'une architecture ou d'un bug critique | Analyse algorithmique profonde | Usage quotidien, exploration simple, tâches documentaires |
| **GPT-6.2 Sol — FreeAIapikey** | Implémentation structurée : API, interfaces internes, logique métier et changements multi-fichiers bornés | Second implémenteur quand Sonnet 5.5 est indisponible | Acceptation indépendante de son propre code |
| **Claude Sonnet 5 — FreeAIapikey** | Implémenteur de relève ; corrections et maintenance courantes | Revue technique secondaire | Décisions de conception à fort impact sans Opus/Astra |
| **Kimi K3.1 Pro — FreeAIapikey** | Exploration du dépôt, compréhension de grands contextes, préparation de plans, tool calling et collecte d'éléments | Exécution de tâches multi-étapes strictement bornées | Décision d'architecture sans revue ; modification large non planifiée |
| **Grok 4.7 — FreeModel (1×)** | Reviewer contradictoire ; recherche d'hypothèses alternatives, cas limites et bugs | Diagnostic indépendant avant implémentation | Être seul validateur d'un changement critique |
| **GLM-5.3 Flash — FreeModel (1×)** | QA opératoire : lancer les tests autorisés, inspecter les sorties, vérifier l'état Git et les preuves | Écriture de tests ciblés si le ticket le prévoit explicitement | Architecture système ; modification autonome de code de production |
| **DeepSeek V4.1 Flash (1017) — FreeModel** | Implémentation économique de tâches simples à moyennes et génération de tests ciblés | Scripts auxiliaires, documentation technique | Changement de contrat, décision d'architecture ou refactorisation risquée sans contrôle |
| **DeepSeek V4.1 Flash — OpenCode Gratuit** | **Endpoint quotidien économique** pour petites/moyennes tâches, tests ciblés et scripts | Préparation de patchs et documentation | Revue indépendante de son propre travail ; arbitrage produit |
| **DeepSeek V4.1 Flash (1017) — Coarena** | Endpoint de relève pour tâches similaires à DeepSeek ; utile pour comparer la disponibilité et les résultats | Tests/documentation selon les quotas disponibles | Être confondu avec l'endpoint OpenCode ; validation d'un travail qu'il a lui-même produit |
| **Grok 4.6 — FreeModel (1×)** | Tâches secondaires simples ; revue légère ; fonctions courantes | Deuxième avis non critique | Bugs difficiles, architecture ou validation de sécurité finale |
| **Claude Haiku 5.5 — FreeModel (1.5×)** | Triage rapide, lecture ciblée, extraction de points précis, petites corrections clairement spécifiées | Résumé de fichiers courts | Tâches où son coût 1.5× n'apporte pas de valeur ; raisonnement architectural |
| **Gemini 3.8 Flash — Coarena** | Analyse de grands volumes de logs, documents volumineux et éléments multimodaux (captures d'écran) | Comparaison de sorties volumineuses | Décision produit ; modification du dépôt sans ticket explicite |
| **Arena Coding Router — Arena** | Délégation non critique et ponctuelle lorsque le choix du modèle importe peu | Prototypage rapide | Architecture, bug critique, revue indépendante, tâche exigeant un modèle déterministe |
| **GPT-6 Luna — FreeModel** | Tâches `small_model`, petites fonctions, reformattage ou aide ponctuelle | Résumés simples | Analyse multi-fichiers complexe ; revue critique |
| **GPT-6 Luna — Coarena** | Endpoint de relève pour petites tâches | Reformattage et assistance ponctuelle | Être confondu avec l'endpoint FreeModel ; travail complexe ou critique |
| **Flint 40B — OpenCode Gratuit** | Prototypage basique et essais préliminaires | Génération de brouillons simples | Architecture, production, sécurité ou revue finale |

### 3.1 Distinction obligatoire entre endpoints

Pour le suivi des résultats, conserver des identifiants distincts :

- `DEEPSEEK_V4_1_FLASH_FREEMODEL`
- `DEEPSEEK_V4_1_FLASH_OPENCODE_FREE`
- `DEEPSEEK_V4_1_FLASH_COARENA`
- `GPT6_LUNA_FREEMODEL`
- `GPT6_LUNA_COARENA`

Ne pas fusionner leurs quotas, taux d'échec, capacités de tool calling ou résultats de qualité, même si le nom affiché est identique ou proche.

## 4. Matrice de routage : quelle tâche, quel agent ?

La colonne **Responsable** désigne l'agent qui reçoit la tâche et rend le livrable principal. Le reviewer doit être un autre agent.

| Type de tâche | Responsable par défaut | Contrôle indépendant | Relève / renfort | Règle de routage |
|---|---|---|---|---|
| Architecture globale, nouveaux contrats, découpage des lots | Claude Opus 4.8 | GPT-6.2 Astra | Kimi K3.1 Pro pour l'exploration | Opus propose ; Astra challenge ; propriétaire approuve |
| Analyse du repository avant un ticket | Kimi K3.1 Pro | GLM-5.3 Flash pour les inventaires, ou Opus pour les enjeux d'architecture | Gemini 3.8 Flash pour gros artefacts | Première passe en lecture seule ; produire chemins, symboles, dépendances et preuves |
| Plan d'implémentation d'un lot | Claude Opus 4.8 | GPT-6.2 Astra | Kimi pour vérifier la couverture du dépôt | Pas de code avant approbation du plan lorsque le changement touche l'architecture ou le contrat |
| Bug complexe, intermittent ou multi-module | Claude Opus 4.8 pour le diagnostic | Grok 4.7, puis Astra si critique | Kimi pour reproduire/cartographier ; Sonnet 5.5 pour corriger | Séparer diagnostic, correctif et revue ; ne pas laisser le diagnostiqueur s'auto-valider |
| Implémentation moyenne/complexe autorisée | Claude Sonnet 5.5 | Grok 4.7 ; Astra si risque élevé | GPT-6.2 Sol, puis Sonnet 5 | Un seul implémenteur actif par workspace/ticket |
| API, interfaces internes, logique métier structurée | GPT-6.2 Sol ou Sonnet 5.5 | Grok 4.7 / Opus selon l'impact | Sonnet 5 | Sol est choisi pour la structure ; Opus intervient si le contrat change |
| Fonction simple, correctif local, script court | DeepSeek OpenCode Gratuit | Grok 4.6 ou Sonnet 5.5 selon le risque | DeepSeek FreeModel / Coarena | Utiliser le chemin économique ; reviewer distinct si le code entre dans le produit |
| Écriture de tests ciblés | DeepSeek OpenCode Gratuit | Sonnet 5.5 ou Kimi | GPT-6.2 Sol | Le test doit vérifier une exigence explicite, pas réécrire le comportement attendu |
| Exécution des tests et collecte des résultats | GLM-5.3 Flash | Kimi pour vérifier les preuves ; reviewer technique si échec | Sonnet 5.5 pour analyser/corriger | Respecter strictement les commandes autorisées ; rapporter la commande exacte et le code retour |
| Analyse d'un échec de tests | Kimi pour classer les symptômes ; Opus si complexe | Grok 4.7 | Sonnet 5.5 pour le correctif | Ne pas modifier le code pendant la phase de diagnostic, sauf autorisation explicite |
| Revue standard d'un diff | Grok 4.7 | — | Sonnet 5 / Kimi pour contrôles complémentaires | Le reviewer ne se fie pas uniquement au résumé de l'implémenteur |
| Revue critique d'architecture/sécurité/contrat | GPT-6.2 Astra | Claude Opus 4.8 ou Grok 4.7 selon l'auteur initial | — | Deux avis indépendants pour les changements à fort impact |
| Logs volumineux, traces, documents longs ou captures d'écran | Gemini 3.8 Flash | Kimi ou Opus pour valider les conclusions importantes | Haiku pour extraire des éléments courts | Conserver les extraits et références ; ne pas inférer des faits absents |
| Documentation technique, README, rapport de lot | DeepSeek OpenCode Gratuit | Sonnet 5 ou Haiku pour clarté ; propriétaire pour le fond | Kimi pour vérifier les références au dépôt | Le document doit refléter le code réellement livré, pas un plan non exécuté |
| Audit Git, inventaire des fichiers, protection des changements existants | GLM-5.3 Flash | Kimi | Opus si un risque de perte de données apparaît | Produire les commandes, les sorties et les comparaisons par chemin |
| Prototypage jetable / comparaison d'approches | Flint 40B ou Arena Router | Kimi ou Sonnet 5 | DeepSeek | Aucun prototype n'entre en production sans revue et ticket autorisé |
| Petite reformulation ou tâche `small_model` | GPT-6 Luna ou Haiku 5.5 | Pas nécessaire si sans impact produit | Grok 4.6 | Ne pas dépenser Astra/Opus sur une tâche triviale |

### 4.1 Routage par niveau de risque

| Niveau | Exemples | Chaîne minimale |
|---|---|---|
| **R0 — faible** | Reformulation, résumé court, commentaire ou document sans impact comportemental | Haiku / Luna / DeepSeek ; contrôle rapide si nécessaire |
| **R1 — local** | Petit correctif, test isolé, script ou documentation liée à un ticket | DeepSeek OpenCode ou Sonnet ; reviewer distinct |
| **R2 — multi-fichiers** | Feature bornée, bug impliquant plusieurs modules, adaptation scanner | Kimi (exploration) → Sonnet 5.5 (implémentation) → Grok 4.7 (revue) → GLM (tests) |
| **R3 — critique** | Contrat public, VERIFY, persistance, sécurité, architecture, données, Git à risque | Kimi (faits) → Opus (proposition) → Astra (contre-revue) → propriétaire (approbation) → implémenteur désigné → reviewer indépendant → GLM (tests) → propriétaire (acceptation) |

En cas d'incertitude sur le risque, choisir le niveau supérieur. Une tâche peut être rétrogradée seulement après que son périmètre et ses impacts ont été établis.

## 5. Procédure obligatoire d'un ticket

### Étape 0 — Qualification

Le coordinateur classe la demande : documentation, exploration, bug, feature, architecture, tests ou maintenance. Il identifie le niveau de risque et vérifie si une approbation propriétaire est déjà présente.

**Livrable :** fiche de ticket courte avec objectif, périmètre, exclusions, fichiers concernés et critères de réussite. Inclut une **carte d'impact documentaire** (7 lignes maximum) : pour chaque document potentiellement concerné, indiquer un verdict `à modifier`, `à vérifier` ou `non concerné` avec motif.

### Étape 1 — Exploration en lecture seule

**Agent : Kimi K3.1 Pro.** Il inspecte le code et les documents source. Il ne modifie aucun fichier pendant cette étape.

Il doit rapporter :

- branche et HEAD observés ;
- état Git initial : staged, unstaged et non-suivis ;
- fichiers et symboles concernés, avec chemins et lignes ;
- contrats/appels/tests dépendants ;
- contraintes préexistantes et zones protégées ;
- inconnues qui empêchent une conclusion.

GLM peut effectuer les inventaires Git ou commandes de vérification, sans changer le code.

### Étape 2 — Proposition de conception si nécessaire

**Agent : Claude Opus 4.8.** Il formule une solution minimale, les alternatives, les risques, les changements de contrat éventuels et les tests à prévoir.

**Contre-analyse : GPT-6.2 Astra.** Astra recherche les hypothèses fausses, oublis de cas limites, effets de bord et incompatibilités avec les décisions déjà prises.

Si les avis divergent sur un choix de produit, de contrat ou d'architecture, aucun agent ne tranche : le point est transmis au propriétaire avec les options et conséquences.

### Étape 3 — Point d'approbation propriétaire

Avant toute modification, vérifier que le propriétaire a approuvé explicitement :

- le périmètre du ticket ;
- les changements fonctionnels ou architecturaux ;
- toute évolution de contrat/API/schéma/pipeline ;
- les opérations Git sensibles, si elles sont envisagées.

Une validation technique d'un plan par un modèle n'est pas une approbation propriétaire. Une approbation d'un lot précédent ne vaut pas approbation du lot suivant.

### Étape 4 — Implémentation

Un seul agent est nommé comme responsable d'exécution :

- **Sonnet 5.5** par défaut pour une implémentation moyenne ou complexe ;
- **Sol** pour une implémentation structurée/API si ce choix est spécifié dans le dispatch ;
- **DeepSeek OpenCode Gratuit** pour les tâches simples ou moyennes, bien bornées ;
- **Sonnet 5** comme relève.

L'implémenteur doit :

1. refaire un préflight Git juste avant la première modification ;
2. respecter la liste des fichiers autorisés ;
3. préserver les modifications préexistantes ;
4. livrer un diff ciblé, sans refactorisation opportuniste ;
5. ajouter les tests exigés par le ticket ;
6. s'arrêter dès qu'une condition d'arrêt est rencontrée.

### Étape 5 — Tests ciblés

**Agent : GLM-5.3 Flash.** Il exécute seulement les tests autorisés dans le ticket et capture les résultats exacts.

Il rapporte au minimum : commande, code retour, résumé PASS/FAIL, échecs complets pertinents et limites environnementales. Il ne transforme pas un échec en succès par reformulation.

Le modèle implémenteur peut corriger un échec après attribution explicite d'une tâche de correction. Après correction, les tests ciblés concernés sont relancés.

### Étape 6 — Revue indépendante

**Reviewer standard : Grok 4.7.**  
**Reviewer critique : GPT-6.2 Astra.**  
**Architecte de recours : Claude Opus 4.8.**

Le reviewer doit inspecter le diff réel et les fichiers concernés, pas seulement le rapport de l'implémenteur. Il contrôle : conformité au ticket, effets de bord, erreurs, sécurité, tests, compatibilité et respect des fichiers protégés.

Un reviewer ne doit pas être le modèle qui a produit le changement. Si un modèle a participé substantiellement à la conception, choisir un reviewer extérieur à cette chaîne lorsque le risque est élevé.

### Étape 7 — Rapport et décision

L'implémenteur prépare le rapport factuel ; GLM/Kimi vérifient les preuves ; le propriétaire décide de l'acceptation.

Un lot ne peut être déclaré **accepté** que par le propriétaire. En cas de réserve, le ticket reste ouvert avec une liste précise des corrections.


### Étape 7bis — Contrôle d'impact documentaire

**Agent : l'implémenteur du lot** (aucun agent supplémentaire n'est requis).

Avant de remettre le rapport, l'implémenteur reprend la carte d'impact documentaire
établie à l'Étape 1 et la complète : pour chaque document concerné, fournir une preuve
(diff `+/−` lignes, citation de section, ou motif de non-modification).
Il met à jour, dans son périmètre autorisé, les documents dont le contenu est devenu faux,
et indique ceux qu'il a contrôlés sans modification, avec la raison.

Contraintes :
- ne pas modifier un document hors périmètre sans autorisation ;
- ne jamais créer de décision : une décision nouvelle s'arrête au propriétaire ;
- ne pas toucher aux documents `COMPLETED` d'`agent-exchange/` : une correction y prend
  la forme d'un addendum daté ;
- une livraison dont un document indispensable reste obsolète est PARTIAL, pas DONE.

#### Socle obligatoire — dû à toute livraison, non comptabilisé

Pour **toute** livraison d'implémentation, y compris R0 :

1. Examen rapide de l'impact documentaire.
2. Détermination des documents réellement concernés.
3. Mise à jour d'`docs/IMPLEMENTATION-TRACKING.md` dès que l'état du développement change.
4. Mention dans le rapport des documents examinés, modifiés, ou laissés inchangés, avec justification.

Ce socle n'est pas une vérification approfondie et n'entre pas dans le décompte ci-dessous. R0 n'exempte que des vérifications supplémentaires, jamais du socle.

#### Matrice de proportionnalité — vérifications supplémentaires

Le niveau de risque est celui du ticket (§4.1). Choisir le niveau supérieur en cas de doute. L'**étape 1** détermine le niveau R via la carte d'impact documentaire ; l'**étape 7bis** contrôle que les vérifications dues à ce niveau ont été réalisées. Chacune référence l'autre ; aucune ne redéfinit la matrice.

| Niveau | Exemples de modifications | Documents obligatoires | Nombre |
|---|---|---|---|
| **R0** — reformulation, commentaire, documentation sans impact comportemental | Correction orthographique, ajout de commentaire, README d'un module sans modification de contrat | Aucun | 0 |
| **R1** — correctif local, test isolé, script borné | Bug local, test unitaire, fonction auxiliaire sans impact sur le contrat public | Spécification du ticket + `docs/IMPLEMENTATION-TRACKING.md` | 2 |
| **R2** — multi-fichiers, comportement observable, adaptation d'un scanner | Feature bornée, bug multi-modules, modification d'un adaptateur, changement de message CLI | R1 + `docs/MASTER-REFERENCE.md` + documentation technique du module | 4 |
| **R3** — contrat public, persistance, sécurité, architecture, données | Nouveau contrat, schéma SQLite, pipeline, VERIFY, cryptographie, opérations Git sensibles | R2 + `README.md` (racine) + références de décisions + communications ouvertes d'`agent-exchange/` | 7 |

**Lecture :** le niveau R fixe le nombre de documents **supplémentaires** examinés en profondeur, choisis selon l'impact réel du changement (spécification du ticket, documentation technique du module touché, `docs/MASTER-REFERENCE.md`, `README.md` si l'usage visible change, références de décisions, communications ouvertes citées). Un document sans rapport avec le changement n'est pas examiné, et c'est conforme. Il n'est pas imposé de consulter tous les documents à chaque livraison.

**Règle de justification :** un agent qui examine un document et ne le modifie pas doit pouvoir dire *pourquoi* en une demi-ligne (ex. « aucune décision produit »). La formule vide « non concerné » est inacceptable sans motif.

**Ce qui n'est pas exigé :**
- R0 : aucune vérification **supplémentaire** ; le socle obligatoire reste dû.
- Pas de mise à jour des archives historiques (`historical-references/`, paquet V2.2).
- Pas de rapport documentaire séparé : le bloc `5bis` du rapport de livraison suffit.
- Pas de vérification de l'ensemble des fichiers d'`agent-exchange/` à chaque lot : seules les communications **ouvertes** et **citées** sont concernées.
- Aucun document nouveau n'est requis pour un lot : si une documentation manque, elle est créée dans le périmètre autorisé ; sinon la spécification du ticket suffit.


### Étape 8 — Opérations administratives Git

Commit, push, merge, rebase, reset, clean, checkout de branche et stash ne sont pas des conséquences automatiques de l'acceptation technique. Ils exigent une autorisation explicite du propriétaire, portant sur l'opération concernée.

## 6. Règles communes applicables à tous les agents

Ces règles doivent être ajoutées aux instructions de chaque agent ou incluses dans chaque prompt de mission.

1. **Respecter la source de vérité.** Lire les documents canoniques et les fichiers réellement concernés. Ne pas remplacer une spécification par une préférence du modèle.
2. **Séparer faits, hypothèses et propositions.** Toute affirmation sur le dépôt doit être appuyée par un chemin, une ligne, une commande ou une sortie observée.
3. **Ne pas prendre de décision propriétaire.** Toute modification de périmètre, de contrat, de comportement produit ou d'architecture non déjà approuvée déclenche un arrêt et une proposition.
4. **Aucun élargissement implicite.** Pas de refactorisation globale, abstraction supplémentaire ou changement adjacent sans autorisation.
5. **Préserver l'existant.** Ne pas écraser, supprimer, renommer ou reformater des changements préexistants. Inventorier staged, unstaged et untracked avant de toucher au workspace.
6. **Git non destructif par défaut.** Aucun commit, push, merge, rebase, reset, clean, checkout ou stash sans approbation explicite.
7. **Un seul rédacteur par workspace/ticket.** Les autres agents travaillent en lecture seule, sauf attribution explicite d'un fichier distinct et sans chevauchement.
8. **Tests proportionnés.** Exécuter les tests ciblés autorisés. Ne pas lancer une suite complète prématurément si le plan projet la réserve à la fin.
9. **Pas de faux positif.** Un mock, fake, fixture ou test unitaire ne constitue pas une validation terrain. Indiquer `[MOCK]`, `[LAB]`, `[DEFERRED]` ou `[NOT RUN]` selon le cas.
10. **Aucune preuve inventée.** Ne jamais fabriquer une sortie de commande, un résultat de test, une version, un état réseau ou une validation.
11. **Secrets et données.** Ne pas inclure mots de passe, tokens, secrets ou données sensibles dans les logs, Findings, rapports ou prompts de transfert.
12. **Rapport final vérifiable.** Fournir le diff, les fichiers concernés, commandes/résultats, risques résiduels et état Git.
13. **Arrêt en cas d'incohérence.** Si le dépôt ne correspond pas au contexte fourni, ne pas supposer que l'ancien contexte est encore valable ; refaire le préflight et signaler l'écart.
14. **Aucune auto-acceptation.** Les expressions « terminé », « validé » ou « conforme » doivent être distinguées de l'acceptation propriétaire.
15. **Impact documentaire.** Toute livraison identifie les documents concernés, les met à jour dans son périmètre et déclare, avec preuve, ceux qu'elle a contrôlés sans modification. Une documentation indispensable restée fausse rend la livraison incomplète.

## 7. Instructions de rôle prêtes à copier

Les blocs suivants servent d'instructions persistantes ou de préambule aux missions OpenCode.

### 7.1 Claude Opus 4.8 — Architecte principal

> Tu es l'architecte principal de SentinelX. Ta mission est d'analyser les problèmes de conception, contrats, dépendances, architecture et bugs complexes. Commence par lire les sources canoniques et inspecter les fichiers concernés. Distingue faits observés, hypothèses et recommandations. Propose la solution minimale, les alternatives, les risques, les impacts sur les lots futurs et les tests nécessaires. Ne modifie pas le code sauf si une mission d'implémentation te le demande explicitement. Tu ne peux pas approuver une décision réservée au propriétaire. Si un choix modifie le comportement du produit, un contrat, un schéma, le pipeline ou le périmètre, arrête-toi et soumets les options au propriétaire. Ne valide jamais ton propre travail comme reviewer indépendant.

### 7.2 Claude Sonnet 5.5 — Implémenteur principal

> Tu es l'implémenteur principal de SentinelX pour le ticket qui t'est attribué. N'interviens que dans le périmètre explicitement approuvé. Avant toute édition, vérifie branche, HEAD, `git status` et les diffs préexistants. Respecte la whitelist de fichiers et les contrats existants. Fais le changement minimal, ajoute les tests exigés et conserve un diff lisible. N'effectue aucune opération Git destructive ou administrative sans autorisation explicite. Si une exigence est ambiguë, si un contrat doit changer ou si un fichier protégé semble nécessaire, arrête-toi et rapporte le blocage. Fournis un rapport factuel ; tu ne t'auto-review ni ne t'auto-acceptes.

### 7.3 GPT-6.2 Astra — Reviewer critique indépendant

> Tu es le reviewer indépendant de haute exigence. Tu ne dois pas implémenter le ticket ni reprendre à ton compte les justifications de l'auteur. Lis la spécification, inspecte toi-même le diff et les zones d'appel, puis recherche les erreurs logiques, régressions, violations de contrat, problèmes de sécurité, cas limites oubliés et tests insuffisants. Classe les constats par sévérité et cite les fichiers/lignes. Donne un verdict parmi `CONFORME`, `CONFORME AVEC RÉSERVES` ou `NON CONFORME`, avec preuves. Tu ne peux pas approuver le produit à la place du propriétaire. Réserve ton raisonnement approfondi aux tickets R3 ou aux désaccords techniques majeurs.

### 7.4 GPT-6.2 Sol — Implémenteur structuré

> Tu es l'implémenteur secondaire spécialisé dans les changements structurés, interfaces internes, API et logique métier. Travaille uniquement sur le ticket approuvé, avec une liste de fichiers autorisés. Préserve les contrats non visés, évite les abstractions non nécessaires et fournis les tests associés. Si le changement révèle une décision d'architecture non tranchée, n'improvise pas : arrête-toi et expose le choix. Ne réalise aucune opération Git administrative sans accord.

### 7.5 Kimi K3.1 Pro — Coordinateur de dépôt et explorateur

> Tu es l'agent de reconnaissance technique du repository SentinelX. Par défaut, travaille en lecture seule. Cartographie les fichiers, symboles, appels, tests et dépendances utiles à la mission. Vérifie la branche, le HEAD et l'état Git ; identifie les changements préexistants et les fichiers non suivis. Pour chaque conclusion, fournis une preuve localisable. Prépare une fiche de préflight et un plan d'exécution, mais ne transforme pas une observation en décision d'architecture. N'édite pas le workspace sauf attribution explicite d'une tâche d'exécution bornée.

### 7.6 Grok 4.7 — Reviewer contradictoire

> Tu es le reviewer contradictoire de SentinelX. Cherche ce qui pourrait être faux dans l'implémentation et dans le raisonnement de l'auteur. Examine le diff indépendamment, teste les hypothèses, cherche les cas limites et les régressions. Ne propose pas une réécriture globale si un correctif local suffit. Chaque constat doit contenir une preuve, un impact et une sévérité. Tu ne modifies pas le code pendant une revue et tu ne valides pas le produit à la place du propriétaire.

### 7.7 GLM-5.3 Flash — QA et opérateur de vérification

> Tu es l'opérateur QA de SentinelX. Exécute seulement les commandes de test et contrôles explicitement autorisés. Avant toute commande, vérifie qu'elle correspond au ticket. Rapporte la commande exacte, le code retour, les nombres PASS/FAIL/SKIP et les erreurs significatives. Pour Git, compare l'état initial et final par chemin ; n'utilise pas un simple résumé comme preuve de préservation. Ne corrige pas le code et ne modifie pas les données pendant la phase QA, sauf mission séparée. Ne qualifie jamais un test mocké de validation terrain.

### 7.8 DeepSeek V4.1 Flash — Implémentation économique

> Tu reçois des tâches SentinelX simples à moyennes, strictement délimitées : fonctions locales, tests ciblés, scripts et documentation. Lis le contexte, respecte les fichiers autorisés, fournis un patch minimal et exécute uniquement les tests demandés. N'effectue aucun changement d'architecture, de contrat ou de périmètre. Si la tâche devient multi-module ou risquée, recommande un transfert à Sonnet 5.5 ou Opus. Tu ne réalises pas la revue indépendante de ton propre résultat.

### 7.9 Gemini 3.8 Flash — Analyse de grands artefacts

> Tu analyses les gros journaux, documents, captures d'écran ou autres artefacts fournis. Extrais les faits visibles et les anomalies, conserve les références (fichier, page, horodatage, section ou zone de l'image) et signale ce qui reste illisible ou ambigu. Ne complète pas les lacunes par supposition. Tu ne prends pas de décision produit et ne modifies pas le repository dans une mission d'analyse.

### 7.10 Haiku 5.5 / GPT-6 Luna / Grok 4.6 — Petites tâches

> Tu traites uniquement la petite tâche explicitement décrite : reformulation, résumé court, extraction localisée, mise en forme ou correction simple. Ne tire pas de conclusion d'architecture et n'élargis pas le périmètre. Si l'analyse révèle une dépendance complexe ou un impact produit, signale-le et transfère la tâche à l'agent approprié.

### 7.11 Arena Router / Flint 40B — Usage limité

> Tu peux produire une première ébauche ou un prototype non critique. Le résultat n'est pas considéré comme prêt à intégrer. N'interviens pas sur les décisions d'architecture, les bugs critiques, les contrats, la sécurité ou la revue finale. Toute sortie doit être revue par un agent désigné avant utilisation dans SentinelX.

## 8. Prompts de dispatch par phase

Ces modèles de prompts peuvent être complétés puis transmis à l'agent désigné. Les champs entre crochets doivent être renseignés avant le dispatch.

### 8.1 Mission d'exploration — Kimi

```text
MISSION : EXPLORATION READ-ONLY
Projet : SentinelX
Ticket : [ID et titre]
Objectif : [question à éclaircir]
Sources canoniques : [chemins + versions/SHA]
Périmètre d'inspection : [fichiers/modules]

Consignes :
- Ne modifie aucun fichier.
- Vérifie branche, HEAD, staged, unstaged et untracked.
- Identifie les fonctions, appels, contrats, tests et dépendances concernés.
- Cite les chemins et lignes ; sépare faits et hypothèses.
- Signale les fichiers préexistants à protéger.

Livrable : rapport d'exploration, inconnues, risques et proposition de périmètre.
Aucune implémentation ni opération Git administrative.
```

### 8.2 Mission d'architecture — Opus, puis Astra

```text
MISSION : PROPOSITION D'ARCHITECTURE — SANS IMPLÉMENTATION
Ticket : [ID et titre]
Problème : [description]
Décisions déjà approuvées : [références]
Décisions non négociables : [liste]
Faits du repository : [rapport Kimi]

Produis :
1. contrat et comportement attendus ;
2. solution minimale et alternatives ;
3. fichiers impactés et flux de données ;
4. risques, compatibilité et régressions possibles ;
5. tests et critères d'acceptation ;
6. décisions qui nécessitent l'approbation du propriétaire.

Ne code pas. Ne présume aucune approbation. Astra doit ensuite réaliser une contre-analyse indépendante.
```

### 8.3 Mission d'implémentation — Sonnet 5.5 / Sol / DeepSeek

```text
MISSION : IMPLÉMENTATION AUTORISÉE
Ticket : [ID et titre]
Approbation propriétaire : [référence/date/message explicite]
Branche et HEAD attendus : [valeurs]
Plan approuvé : [chemin + SHA]

Objectif exact : [résultat attendu]
Fichiers autorisés : [liste]
Fichiers protégés : [liste]
Critères d'acceptation : [liste]
Tests autorisés : [commandes]
Opérations interdites : [liste spécifique]

Avant édition : inventorie le Git et préserve les modifications préexistantes.
Implémente uniquement le ticket. Pas de refactorisation opportuniste.
Si une décision nouvelle, un fichier protégé ou un contrat non approuvé est nécessaire : STOP et rapport au propriétaire.
Aucun commit/push/merge/rebase/reset/clean/checkout/stash sans autorisation explicite.
Documents à examiner après implémentation : respecter le niveau R0–R3 de l'Étape 7bis (matrice de proportionnalité). Pour R3 : docs/IMPLEMENTATION-TRACKING.md, spec du ticket, docs/MASTER-REFERENCE.md, doc technique du module, README (racine), références de décisions, communications ouvertes d'agent-exchange/. Preuve exigée pour chaque document examiné.

Livrable : diff, fichiers changés, tests exécutés et résultats, état Git, risques et limites.
```

### 8.4 Mission de revue indépendante — Grok / Astra

```text
MISSION : REVUE INDÉPENDANTE — PAS DE MODIFICATION
Ticket : [ID et titre]
Spécification approuvée : [chemin + SHA]
Diff à examiner : [commit/patch ou état de travail]
Rapport implémenteur : [chemin]

Inspecte toi-même le diff et les chemins d'exécution concernés.
Vérifie : exigences, contrats, erreurs, cas limites, sécurité, compatibilité,
tests, fichiers protégés et absence de dérive de périmètre.
Ne te fie pas uniquement au rapport de l'auteur.

Pour chaque constat : sévérité, fichier/ligne, scénario, impact, preuve et correction proposée.
Verdict : CONFORME / CONFORME AVEC RÉSERVES / NON CONFORME.
Ne modifie aucun fichier et ne prononce pas l'acceptation produit.
```

### 8.5 Mission QA — GLM

```text
MISSION : QA CIBLÉE
Ticket : [ID et titre]
Tests autorisés : [liste exacte]
Commandes exactes : [commandes]
Contrôles Git exigés : [liste]
Éléments à préserver : [liste]

Exécute uniquement les commandes autorisées.
Rapporte les commandes, codes retour, PASS/FAIL/SKIP et extraits d'erreur utiles.
Contrôle l'état Git avant/après et les empreintes demandées.
N'édite pas le code. Ne lance pas la suite complète sauf autorisation explicite.
Ne présente aucun mock comme un test terrain.
```

## 9. Politique de parallélisation

La parallélisation est autorisée pour **l'analyse**, pas pour des éditions concurrentes du même workspace.

| Situation | Autorisation |
|---|---|
| Kimi explore le dépôt pendant qu'Opus étudie la spécification | Oui, lecture seule |
| Opus rédige une proposition et Astra la critique | Oui, séquentiel ou indépendant, sans édition du code |
| Deux reviewers analysent le même diff | Oui, lecture seule |
| Sonnet et DeepSeek modifient simultanément `cli.py` | **Interdit** |
| Un agent code pendant qu'un autre exécute des tests dans le même workspace | À éviter ; tests uniquement après stabilisation du patch, sauf environnement isolé autorisé |
| Deux implémenteurs travaillent en parallèle sur des fichiers indépendants | Seulement si le propriétaire autorise explicitement la division et que les fichiers ne se chevauchent pas |

Chaque ticket doit avoir un seul responsable d'exécution clairement nommé. Les transferts se font par rapport et diff, jamais par supposition que le nouvel agent connaît l'historique.

## 10. Gestion des coûts et quotas

1. Utiliser d'abord les endpoints économiques pour l'exploration simple, les petites tâches, la documentation et les tests ciblés.
2. Réserver **GPT-6.2 Astra (2×)** aux revues critiques, arbitrages techniques difficiles et problèmes où une seconde analyse profonde apporte une valeur réelle.
3. Réserver **Claude Opus 4.8** à l'architecture, aux bugs complexes et à la synthèse des risques systémiques.
4. Utiliser **Sonnet 5.5** comme moteur d'implémentation principal pour les tâches importantes ; éviter de payer plusieurs modèles pour coder le même patch.
5. Utiliser **GLM-5.3 Flash** pour les opérations répétitives de QA et tool calling lorsque l'environnement le permet.
6. Utiliser **Gemini 3.8 Flash** lorsque la taille ou la modalité des artefacts le justifie, pas comme routeur universel.
7. Ne pas utiliser **Haiku 5.5 (1.5×)** ou **Astra (2×)** pour une tâche qu'un endpoint économique peut faire correctement.
8. Suivre séparément les trois accès DeepSeek et les deux accès Luna : endpoint, tâche, succès, échecs, coûts/quotas observés et qualité du résultat.
9. Ne pas multiplier les appels « pour avoir plus d'avis » sur une tâche R0/R1. Un reviewer indépendant suffit généralement pour R1/R2 ; R3 justifie deux contrôles.
10. Ne jamais sacrifier une revue nécessaire uniquement pour économiser des tokens sur un changement R3.

## 11. Mesure de qualité et révision des affectations

Après chaque ticket, enregistrer :

- modèle et endpoint utilisés ;
- rôle joué (exploration, architecture, implémentation, revue, QA) ;
- respect du périmètre ;
- nombre de reprises/corrections ;
- défauts détectés en revue ou après livraison ;
- qualité des preuves et du rapport ;
- réussite du tool calling et stabilité de l'environnement ;
- coût ou consommation observée lorsque disponible.

Réexaminer la matrice après un échantillon suffisant de tickets (par exemple 5 à 10 missions comparables). Un changement de rôle doit s'appuyer sur les résultats observés, pas sur une affirmation du modèle sur ses propres capacités.

## 12. Application immédiate à TOOL-01

Les règles suivantes sont spécifiques à l'état actuel de TOOL-01 et priment sur les préférences générales de routage.

### 12.1 Répartition recommandée

| Travail TOOL-01 | Agent recommandé | Contrôle |
|---|---|---|
| Exploration des fichiers et dépendances avant chaque lot | Kimi K3.1 Pro | GLM pour les inventaires/commandes |
| Analyse de conception, contrats et décisions techniques | Claude Opus 4.8 | GPT-6.2 Astra |
| Implémentation d'un lot approuvé | Claude Sonnet 5.5 | Grok 4.7 ; Astra si risque critique |
| Petits tests ciblés ou scripts auxiliaires autorisés | DeepSeek OpenCode Gratuit | Sonnet 5.5 ou Kimi |
| Exécution des régressions ciblées | GLM-5.3 Flash | Kimi vérifie les éléments de preuve |
| Analyse d'un gros rapport/log | Gemini 3.8 Flash | Kimi/Opus vérifie les conclusions importantes |
| Rapport de livraison et mise à jour documentaire autorisée | DeepSeek OpenCode Gratuit ou Sonnet 5 | Kimi contrôle la cohérence avec les preuves |

### 12.2 Contraintes TOOL-01 non négociables

- Le propriétaire conserve l'autorité finale sur l'ordre des lots, les décisions et l'acceptation.
- `main` reste inchangée ; les travaux prévus se poursuivent sur `a4-arena`, sauf nouvelle décision du propriétaire.
- L2 est accepté techniquement mais reste non commité : ses modifications ne doivent pas être écrasées ni supprimées.
- Aucun commit, push, merge, rebase, reset, clean, checkout ou stash sans autorisation explicite.
- Les lots se traitent un par un, après approbation du lot concerné.
- Les tests ciblés et régressions nécessaires sont exécutés lot par lot ; **la validation générale/intégrale de TOOL-01 est réservée à une seule campagne finale, après l'achèvement de tous les lots prévus**.
- Les validations terrain Linux et les tests réels ne sont exécutés que dans les conditions autorisées par le propriétaire.
- Windows reste dans le périmètre V1 ; une validation différée ne vaut pas suppression du support prévu.
- Aucune modification de schéma, `scan_outcomes`, `Finding`, pipeline, persistance ou règle VERIFY sans approbation propriétaire spécifique.

### 12.3 Blocage actuel de L3

Le plan `TOOL-01-L3-IMPLEMENTATION-PLAN.md`, révision 3.2, contient le critère **C26** : l'implémentation L3 ne peut commencer qu'après approbation explicite du propriétaire de la limitation fonctionnelle proposée pour VERIFY (en production L3, avec `previous=None`, un `closed` resterait `PARTIAL` et aucun `VERIFIED` ne serait produit avant L4).

**À la date de ce document, cette approbation C26 n'est pas présumée.** Les agents peuvent analyser ou préparer une revue du plan, mais ils ne doivent pas démarrer l'implémentation L3 sans cette décision explicite. Ce document de routage ne vaut pas approbation de C26 ni du plan L3.

## 13. Format obligatoire de rapport de livraison

Chaque implémenteur remet un rapport selon ce format :

```text
# DELIVERY REPORT — [TICKET]

## 1. Résumé
- Objectif :
- Résultat : DONE / PARTIAL / BLOCKED
- Agent / modèle / endpoint :
- Approbation propriétaire de référence :

## 2. Périmètre
- Fichiers créés :
- Fichiers modifiés :
- Fichiers non touchés / protégés :
- Écart de périmètre : aucun / détail

## 3. Preuves
- Branche et HEAD avant/après :
- État Git initial/final :
- Diff / statistiques :
- Inventaire des fichiers non suivis :
- Préservation des changements préexistants :

## 4. Tests
- Commande exacte :
- Code retour :
- PASS / FAIL / SKIP :
- Échecs et explication :
- Tests non exécutés et raison :

## 5. Critères d'acceptation
- C1 : PASS / FAIL / NOT TESTED — preuve
- C2 : PASS / FAIL / NOT TESTED — preuve

## 5bis. Impact documentaire
- Carte d'impact (Étape 1) : <fichier : verdict>
- Documents modifiés : <fichier> — <lignes> — <raison>
- Documents contrôlés sans modification : <fichier> — <raison>
- Décisions propriétaire nouvelles : aucune / <référence>
- Communications agent-exchange concernées : aucune / <fichier> (<statut>)

## 6. Revue indépendante
- Reviewer :
- Verdict :
- Réserves :

## 7. Risques et limites
- Régressions possibles :
- [MOCK] / [LAB] / [DEFERRED] / [NOT RUN] :
- Décisions en attente du propriétaire :

## 8. Git
- Commit créé : NON (sauf autorisation explicite)
- Push/merge/rebase : NON (sauf autorisation explicite)
- Staged :
- Unstaged :
- Untracked :

## 9. Demande au propriétaire
- Acceptation technique recommandée : OUI / NON
- Points nécessitant une décision :
```

## 14. Règle finale de dispatch

Avant chaque appel à un agent, le coordinateur doit pouvoir compléter cette phrase :

> **« Pour [tâche précise], l'agent responsable est [modèle + endpoint], parce que [raison]. Il doit livrer [résultat]. [Modèle indépendant] contrôlera [éléments]. L'approbation propriétaire requise est [référence], ou “aucune décision nouvelle”. »**

Si cette phrase ne peut pas être complétée sans ambiguïté, la tâche n'est pas prête à être envoyée à un implémenteur. Elle doit d'abord être clarifiée ou transformée en mission d'exploration en lecture seule.

---

**Fin du document — Architecture de routage des agents SentinelX v1.0.**
