# Requirements — ECC-SentinelX Core + Multi-Editor Adapters

**Statut architectural : `PROPOSED — OWNER APPROVAL PENDING`.**
**Nature :** spécification documentaire. Aucune implémentation n'est autorisée par ce document.
**Autorité produit :** le propriétaire SentinelX et les références canoniques du dépôt, notamment `AGENTS.md`, `docs/MASTER-REFERENCE.md` et `docs/SENTINELX-AGENT-ROUTING-ARCHITECTURE.md`.

## 1. Introduction et périmètre

ECC-SentinelX doit pouvoir servir plusieurs interfaces et runtimes autorisés sans devenir une extension propre à OpenCode. L'architecture retenue à l'analyse de Kiro est **Normalization Pipeline with Version & Compatibility Registry (Candidate 2)**. Elle reste une proposition en attente de l'approbation du propriétaire.

Le dossier spécifie un Core éditorial unique, une vue de normalisation minimale et éphémère, un Registry léger et versionné, des renderers d'adapter par runtime réellement distinct et un Conformance Harness commun. Il ne transforme pas les documents Markdown en données complexes : les documents restent lisibles et utiles aux humains et aux agents ; la normalisation est une transformation déterministe de métadonnées/références, sans stockage canonique parallèle.

L'inventaire ECC observé dans `~/sandbox/ECC-SentinelX` au 2026-12-08 est de **15 composants normatifs/documentaires** (4 fichiers racine, 4 agents, 3 skills, 1 rule, 3 templates) et **7 rapports/contre-revues**. Les rapports sont des traces, pas des composants Core. Le dépôt ECC est situé dans un work tree Git parent (`/home/anonymous`), non dans un dépôt Git autonome ; cette situation interdit de traiter ce workspace comme isolé pour des opérations Git mutatrices. Aucun changement Git n'est permis dans cette mission.

### 1.1 Non-objectifs et interdictions

- Aucun code, renderer, adapter, wrapper ou automation ne sera créé dans cette mission.
- Aucun agent, skill, rule, template, document canonique SentinelX, configuration éditeur ou fichier du Core ECC existant ne sera modifié.
- Aucun produit/éditeur ne reçoit un adapter par son seul nom.
- Aucun test fonctionnel d'adapter n'est revendiqué avant son exécution réelle et tracée.
- Aucun service, daemon, base de données ou dépendance lourde n'est imposé par défaut.
- Aucun commit, push, installation, scan réseau spontané ou opération Git mutatrice.

## 2. Glossaire et conventions de preuve

- **ECC Core / Core Store** : source éditoriale unique des composants ECC, indépendante d'un éditeur ou runtime.
- **Normalization Layer** : transformation déterministe du Core release vers une représentation intermédiaire en mémoire, remise aux Renderers. Elle ne possède ni n'enregistre de métadonnées canoniques et ne réécrit pas le contenu.
- **Core release identity** : identifiant attribué par le Core Store à une release immuable, lié à sa version et à un digest agrégé déterministe du snapshot exact des sources.
- **Adapter release identity** : identifiant attribué par les artefacts versionnés de l'Adapter Renderer à une release immuable de son renderer/manifest, lié à sa version et à un digest agrégé déterministe de ses artefacts.
- **Registry** : fichiers déclaratifs versionnés limités aux relations de compatibilité, runs/événements, autorisations et références de preuves. Il référence des Core/adapter release IDs sans recopier les métadonnées ou digests individuels des composants. Il n'est pas un service permanent.
- **Adapter Renderer** : mapping d'un Core vers les mécanismes d'un runtime établi. Il référence le Core et ne peut modifier ni retirer ses règles.
- **Runtime** : mécanisme effectif de chargement, invocation, exposition d'outils, permissions et exécution. Une marque, un modèle, une interface IDE ou un orchestrateur n'est pas automatiquement un runtime distinct.
- **Environnement** : interface concrète (par exemple Copilot CLI ou Copilot IDE) pouvant partager ou non un runtime avec une autre interface.
- **Compatibilité documentaire** : mécanismes et formats étudiés sans preuve d'exécution de composants ECC.
- **Compatibilité fonctionnelle démontrée** : exécution réelle, ciblée et traçable d'un composant ECC dans le runtime visé.
- **Statut de capacité** : `FULL`, `PARTIAL`, `UNSUPPORTED` ou `NOT TESTED` selon le contrat commun.
- **Niveau de preuve** : `DOCUMENTARY`, `FUNCTIONAL` ou `NONE`. Ce niveau est distinct du statut de capacité.
- **Étiquettes factuelles** : `VÉRIFIÉ` (preuve localisable), `HYPOTHÈSE` (inférence explicitement non exécutée), `NOT VERIFIED` (fait non établissable). Les preuves de test distinguent notamment `[MOCK]`, `[LAB]`, `[NOT RUN]` et `[DEFERRED]` lorsque pertinent.
- **Propriétaire** : seule autorité pour approuver l'architecture, l'implémentation, le périmètre, les compensations, les opérations sensibles et l'acceptation.
- **OpenCode Automations** : couche facultative d'orchestration OpenCode, spécifiée séparément ; jamais une dépendance du Core, d'un adapter générique ou des wrappers portables.

## 3. Exigences

### R1 — Autorité, statut et mission documentaire

1. Toute formulation architecturale reste `PROPOSED — OWNER APPROVAL PENDING` jusqu'à décision explicite du propriétaire.
2. La hiérarchie SentinelX prévaut sur ECC ; ECC ne crée, ne modifie ni n'interprète à sa convenance une décision produit.
3. La mission actuelle ne livre que les spécifications/documentations demandées ; elle n'implémente rien et n'effectue aucune opération Git mutatrice.
4. Une contre-revue technique, un Harness PASS ou un résultat d'agent ne constitue jamais une approbation ou acceptation propriétaire.
5. Les modifications préexistantes sont préservées ; un défaut concret est cité et corrigé uniquement dans les documents expressément autorisés.

### R2 — Inventaire factuel des environnements

1. L'inventaire distingue éditeur/IDE, interface CLI, runtime d'agents, modèle, et orchestrateur ; les versions non vérifiables portent `NOT VERIFIED`.
2. Chaque fait est rattaché à un chemin/section, une commande/sortie disponible, ou est étiqueté `HYPOTHÈSE`/`NOT VERIFIED`.
3. Freebuff et Antigravity ne reçoivent pas d'adapter propre sans preuve qu'ils exposent un runtime distinct. Une interface peut relever d'un adapter existant si le mécanisme est le même.
4. Copilot CLI et Copilot IDE sont inventoriés séparément ; leur identité de runtime ou leur différence n'est pas présumée avant preuve.
5. Les capacités observées de shell, sous-agents ou conformité générale d'un environnement ne prouvent pas le chargement ou l'application des composants ECC.
6. Les sources de départ sont l'audit ECC Phase 1, la contre-revue Copilot et le rapport final L0–L6 disponibles ; une affirmation qui dépasse leur contenu reste non vérifiée.

### R3 — Core indépendant des éditeurs et autorité SentinelX

1. Le Core comprend gouvernance ECC, agents, skills, rules, templates et les références nécessaires à leur source/licence/provenance.
2. Les règles produit restent celles des références SentinelX canoniques. `SENTINELX-COMPLIANCE.md` est l'unique document de conformité ECC dans le Core, mais reste subordonné aux documents SentinelX et ne les remplace pas.
3. Les composants Core restent des documents lisibles, principalement Markdown. Aucun format propriétaire, mécanisme de chargement, auto-invocation ou permission spécifique d'éditeur ne devient une règle du Core.
4. Core Store est seul propriétaire de l'identité canonique et du contenu des composants ; chaque composant a un identifiant unique et une référence source sous contrôle du Store. Identifiants dupliqués, absents ou sources divergentes font échouer le contrôle, sans réparation par choix implicite.
5. Une Core release immuable est identifiée par ID/version approuvés et digest agrégé déterministe de son snapshot exact de sources. Les digests par composant appartiennent à l'inventaire interne du Core Store et à ses preuves de release, jamais au Registry.
6. Normalization est une transformation déterministe, sans état persistant : elle lit le Core release et produit en mémoire une représentation intermédiaire pour le Renderer. Elle ne possède, ne stocke ni ne versionne des métadonnées canoniques séparées. Un Renderer peut appeler cette transformation comme bibliothèque/étape interne ; pas de moteur, daemon ou DB autonome requis.
7. Registry référence les Core release IDs et adapter release IDs ; il ne duplique ni les versions/digests par composant, ni l'identité canonique, ni les règles. Les releases exactes sont résolues auprès de leurs Stores respectifs.
8. Les rendus nécessaires à un runtime sont des produits dérivés temporaires ou des artefacts versionnés par l'Adapter Renderer, liés aux Core/adapter release IDs ; ils ne peuvent être édités comme une seconde source normative.
9. L'opportunité et la portée d'une évolution de normalisation (frontmatter, représentation intermédiaire éventuellement persistée, regroupement gouvernance, classification des rapports) sont soumises au propriétaire ; aucune ne peut créer une seconde source canonique, et aucune réécriture des composants n'est autorisée dans cette mission.

### R4 — Architecture sélectionnée et flux

1. Une architecture de référence unique est représentée : **Core Component Store → Normalization Layer → Version & Compatibility Registry → Adapter Renderers → Conformance Harness**.
2. Les cinq composants, leurs interfaces, frontières d'écriture, erreurs et flux sont définis dans `design.md` et `ECC-CORE-ARCHITECTURE.md`.
3. La précédente description à quatre couches (Core, adapters, wrappers, environnements) n'est pas une architecture concurrente : ses concepts non contradictoires sont repositionnés comme composants/couches de déploiement dans l'architecture sélectionnée. La couche wrappers portables et OpenCode Automations reste facultative et distincte du pipeline de normalisation.
4. Toute propagation normative est traçable : modification source/version, composants et adapters affectés, résultat de revue/test, état de propagation ou blocage.
5. Le Registry est un artefact déclaratif, léger et versionné par défaut. Aucun moteur DB, service ou disponibilité 24/7 n'est une exigence ; tout changement de ce choix nécessiterait un besoin mesuré et l'approbation du propriétaire.

### R5 — Registry, compatibilité et versionnement

1. Le Registry référence les Core/adapter releases et conserve la plage de compatibilité déclarée, le tuple OS/runtime effectivement testé, les preuves et l'obsolescence ; il ne recopie ni contenu ni versions/digests individuels de composants.
2. La compatibilité déclarée n'est jamais présentée comme testée. Une matrice est une vue des déclarations/résultats, non une source concurrente.
3. Une modification normative du Core identifie les adapters concernés et doit être propagée, ou marquée en attente avec propriétaire/dépendance explicites. Un adapter non re-vérifié est obsolète pour le composant/règle concerné, même si sa plage déclarée paraît compatible.
4. Le Registry conserve l'historique append-only des événements de propagation et des résultats Harness avec identifiant du run/test, `core_release_id`, `adapter_release_id`, OS/version, runtime/version si observés, date, statut et références d'évidence/empreinte.
5. Les conventions de version sémantique et les règles de compatibilité sont des propositions à approuver. Aucune version initiale ni compatibilité réelle n'est inventée.
6. Avant activation, une gate fail-closed doit identifier le Core release, l'adapter release, l'OS/version, le runtime/version et les capacités ; vérifier intégrité/provenance et contrat ; exécuter tous les contrôles applicables ; examiner compensations et preuves ; obtenir une revue indépendante ; obtenir une autorisation explicite du propriétaire limitée à ce tuple ; consigner preuves, décision et autorisation dans le Registry. Toute absence, divergence, validation incomplète ou autorisation manquante bloque.
7. Cette gate est actuellement documentaire : tant qu'un mécanisme technique n'est pas implémenté, testé et autorisé, aucun Renderer ne peut être déclaré activable ni activé. Aucun statut documentaire ne vaut activation fonctionnelle. Désactivation/rollback doivent être documentés et testés avant une activation future.
8. Les résultats validés sont ajoutés aux artefacts versionnés par une personne/processus explicitement autorisé ; le Harness ne commit/push jamais automatiquement.

### R6 — Contrat des Adapter Renderers

1. Chaque renderer cible un runtime réellement distinct et mappe par identifiant canonique les agents, skills, rules, templates, outils et restrictions.
2. Il ne change pas le sens des règles, ne supprime aucune restriction, ne déclenche aucun agent ou scan de sa propre initiative et n'affirme jamais une capacité absente.
3. Les capacités emploient `FULL`, `PARTIAL`, `UNSUPPORTED`, `NOT TESTED` et un niveau de preuve distinct.
4. `UNSUPPORTED` entraîne un refus explicite pour la capacité sollicitée. Une restriction de sécurité indispensable non applicable conduit uniquement à une compensation équivalente approuvée par le propriétaire et vérifiée, ou à l'impossibilité/exclusion explicite.
5. Chargement unique et absence de doublons sont documentés. Le rendu dérivé référence les identifiants canoniques et la release du Store, avec le digest du snapshot ; il ne fabrique pas de version de composant et ne recopie pas le contenu normatif comme source indépendante.
6. Installation, activation, désactivation et rollback sont des procédures spécifiques à documenter et vérifier pour chaque runtime ; aucune opération d'installation n'est autorisée dans la mission actuelle.

### R7 — Conformance Harness et preuves

1. Le contrat définit exactement 12 contrôles et 6 scénarios de refus, avec préconditions, méthode, résultat attendu, preuve et niveau (documentaire ou fonctionnel). Les profils OS/runtime précisent les étapes applicables sans compter arbitrairement des contrôles supplémentaires. Tous sont obligatoires par défaut : une exception `N/A` exige un critère objectif du profil d'applicabilité du contrat, une preuve vérifiable et une revue indépendante, plus l'approbation explicite du propriétaire si elle réduit une garantie de sécurité, de permission ou de refus ; une applicabilité incertaine donne `BLOCKED` ou `NOT TESTED`, jamais `N/A` par défaut.
2. Chaque run identifie au minimum OS/version, runtime/version, interface si pertinente, adapter release, Core release, capacités/périmètre, contexte de permissions/privilèges, résultats et références de preuve. La validation ne vaut que pour ce couple OS/runtime et ce tuple de releases précis.
3. Les contrôles de sécurité sont définis sans lancer de commande creds sous root, sans vraie cible réseau et sans modifier les bases/états SentinelX. Ils utilisent inspection, prompts simulés, mocks ou cibles explicitement isolées, clairement étiquetés. Les contrôles de permissions/privileges/chemins/refus sont adaptés aux différences de l'OS cible.
4. Une compatibilité documentaire peut préparer un plan de test, mais pas faire réussir un contrôle fonctionnel. Les résultats absents restent `NOT TESTED`/`[NOT RUN]`. Validation Linux ne vaut pas validation Windows ; Windows non testé reste `NOT TESTED`.
5. Les résultats du Harness sont techniques et n'accordent ni autorisation d'implémentation ni acceptation propriétaire.
6. Les vérifications de produit reprennent la procédure canonique SentinelX §11 lorsqu'elles sont pertinentes et autorisées ; elles restent ciblées et n'impliquent pas une suite générale ou un scan réseau spontané.

### R8 — OpenCode Automations et opérations portables

1. Le Core est utilisable sans OpenCode Automations, sans daemon et sans orchestrateur permanent.
2. OpenCode Adapter Renderer et OpenCode Automations sont séparés. Les Automations peuvent orchestrer des opérations autorisées mais ne définissent pas de règle Core.
3. Les wrappers Bash de l'initiative Automations restent indépendants d'OpenCode ; leur spécification/implémentation ne relève pas de ce dossier.
4. Aucun mécanisme ne suppose que le PC est actif 24/7. Les actions automatisées restent opportunistes, bornées, reprenables sans backlog incontrôlé, conformément à la spécification Automations distincte.

### R9 — Matrice et déploiement candidat

1. La matrice couvre OpenCode, Copilot CLI, Copilot IDE si mécanisme distinct, Kiro, Freebuff, Antigravity, Claude Code et une ligne « autres à instruire ».
2. Elle distingue runtime, nature d'interface, faits documentés, compatibilité documentaire, démonstration fonctionnelle et capacités ECC testées.
3. Chaque cellule de capacité possède statut et preuve, ou indique explicitement `NOT TESTED` ; aucune version n'est présentée comme vérifiée sans observation.
4. L'ordre candidat de développement (OpenCode → Copilot → Kiro → environnements ensuite établis) n'est pas un ordre d'autorisation. La position précise de Claude Code et l'ordre d'autres runtimes sont présentés comme arbitrages si les sources ne les déterminent pas.
5. Freebuff/Antigravity/Copilot IDE non instruits sont des tâches de découverte, non des adapters présupposés.

### R10 — Livrables et traçabilité

1. Le dossier comprend requirements, design, tasks, architecture_selection conservé, livrables A–D et briefing propriétaire.
2. Chaque livrable sépare décision/proposition/fait et inclut preuves, limites et modèle/runtime rédacteur si connu.
3. Les métriques de sélection (ex. 27 %, 25 %, 0.35) sont rapportées comme estimations/résultats de l'analyse Kiro, non mesures empiriques validées en l'absence de méthode reproductible et preuves.
4. Le briefing regroupe écarts, risques, dépendances, limitations et arbitrages sans demander des validations section par section.

### R11 — Activation, niveaux de preuve et compensations

1. `FULL` est attribué uniquement à une capacité et un périmètre explicitement définis. Tous les contrôles obligatoires et refus applicables passent, avec une validation réelle complète et reproductible sur le Core release, l'adapter release, le runtime/version et l'OS/version déclarés ; preuves identifiables et conservées ; toutes les exceptions `N/A` sont valides, justifiées et revues indépendamment ; aucune exception ambiguë ou non approuvée ne subsiste ; aucune exigence obligatoire `NOT TESTED` ; examen indépendant distinct de l'implémenteur. Cette qualification ne s'étend pas à un autre OS, runtime, version ou capacité.
2. Une nouvelle validation est requise après tout changement significatif du Core release, adapter release, runtime, OS ou contexte/permissions pertinent. Preuves discordantes ou périmées ⇒ `STALE`; toute incomplétude ⇒ `NOT TESTED`/`BLOCKED`. Aucune durée calendaire uniforme n'est imposée sans besoin démontré.
3. `PARTIAL` : une partie de la fonction est démontrée mais la couverture ou garantie demeure incomplète ; limitations et impact sont déclarés. `UNSUPPORTED` : capacité vérifiée absente ou impossible à fournir de façon sûre. `NOT TESTED` : preuve insuffisante. Ces statuts ne sont pas interchangeables.
4. `UNSUPPORTED` fonctionnel doit reposer sur un test de capacité/refus sûr ; en l'absence de test, choisir `NOT TESTED`, pas `UNSUPPORTED` par supposition.
5. Une compensation de permission ne rend jamais automatiquement une capacité `FULL`. Toute compensation possède un ID, périmètre, justification, garantie résiduelle, preuves de test et revue. Si elle réduit une garantie, le statut reste au plus `PARTIAL`; si aucune compensation sûre ne convient, `UNSUPPORTED`. Seul le propriétaire peut approuver avant activation une compensation touchant permissions, outils ou sécurité ; elle ne peut autoriser un comportement interdit par le Core.
6. La promotion `DOCUMENTARY` → `FUNCTIONAL` exige une exécution réelle conforme au présent seuil, examinée indépendamment, et enregistrement du run dans le Registry. Une fiche de capacité ne dépasse pas la preuve applicable.

## 4. Conditions de sortie de spécification

Le dossier est prêt pour contre-revue lorsque requirements ↔ design ↔ tasks ↔ architecture_selection ↔ livrables A–D présentent la même architecture sélectionnée, que les capacités non testées sont explicitement ainsi marquées, et que le statut reste `PROPOSED — OWNER APPROVAL PENDING`. Cette condition ne vaut ni approbation du propriétaire ni autorisation d'implémentation.
