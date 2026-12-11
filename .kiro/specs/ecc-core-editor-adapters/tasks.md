# Tasks — Harmonisation de la spécification ECC Core + Adapters

**Statut global :** travail documentaire de spécification. L'architecture Candidate 2 reste `PROPOSED — OWNER APPROVAL PENDING`. Les cases cochées ci-dessous indiquent uniquement l'état documentaire préexistant observé ou les vérifications réalisées dans la mission de rédaction ; elles ne signifient ni implémentation ni acceptation propriétaire. Toute implémentation ultérieure nécessite une autorisation distincte.

## Règles d'exécution communes

- Aucun code, adapter, wrapper, configuration, installation, automation, commit ou push.
- Ne pas modifier le Core ECC existant ni les sources canoniques SentinelX.
- Préserver le contenu normatif Markdown ; vue normalisée minimale et non persistante, pas de conversion complète ni de stockage canonique parallèle.
- Une capacité sans exécution ECC réelle reste `NOT TESTED`; séparation obligatoire `DECLARED` / `DOCUMENTARY` / `FUNCTIONAL`.
- Toutes les tâches de découverte demeurent lecture seule. Aucun scan réseau.
- Le Registry est versionné/déclaratif ; pas de DB/service/daemon avant besoin concret et décision propriétaire.
- Les verdicts de reviewers et Harness ne valent jamais approbation du propriétaire.

## Dépendances de conception

```text
A. Établir les références et inventaires factuels
  ├── B. Décrire Core Store et Normalization Layer
  ├── C. Décrire Registry et règles de versions/propagation
  └── D. Décrire contrat des Adapter Renderers
          └── E. Définir les 12 contrôles + 6 refus du Harness
                  ├── F. Construire la matrice preuves/environnements
                  └── G. Construire roadmap conditionnelle
                          └── H. Briefing propriétaire + revue croisée
```

Aucune tâche ne présume d'un adapter fonctionnel. Les cinq composants sont d'abord spécifiés comme contrats ; une phase ultérieure de mise en œuvre ne commence qu'après approbation propriétaire.

## Tâches de la mission documentaire

### A — Sources, inventaire et préflight documentaire

- [x] A1. Lire les sources SentinelX et localiser les spécifications/livrables ECC existants.
  - **Objectif :** identifier l'autorité applicable, les neuf fichiers cibles, le briefing existant et les modifications préexistantes.
  - **Composants :** sources d'autorité, tous les artefacts documentaires.
  - **Dépendances :** aucune.
  - **Livrables :** inventaire des chemins, `git status`, état de l'index et empreintes initiales.
  - **Tests/contrôles :** `git status --porcelain=v1 -uall`, HEAD/index, SHA-256 des seuls documents ciblés.
  - **Acceptation :** références SentinelX lues ; aucune édition avant inventaire ; fichiers ciblés identifiés sans inclure `.config.kiro` ni documents hors périmètre.
  - **Sécurité/gouvernance :** aucun Git mutateur ; protéger tous les changements non liés.

- [x] A2. Confronter les sources factuelles ECC disponibles.
  - **Objectif :** relever inventaire actuel, preuves et limites d'environnements sans présumer de compatibilité.
  - **Composants :** Core Store, renderer/runtime, matrice.
  - **Dépendances :** A1.
  - **Livrables :** références aux rapports ECC Phase 1, rapport L0–L6, contre-revue Copilot, spécification Automations lorsqu'utile.
  - **Tests/contrôles :** inspection de fichiers/sections et distinction `VÉRIFIÉ`/`HYPOTHÈSE`/`NOT VERIFIED`.
  - **Acceptation :** distinguer les 15 composants normatifs des 7 rapports (inventaire 22 fichiers au 2026-12-08) ; mentionner que le workspace ECC se trouve sous un work tree Git parent ; ne pas actualiser les artefacts ECC sources.
  - **Sécurité/gouvernance :** ne pas exécuter de commande d'installation, d'agent target ou de scan réseau.

### B — Architecture Core Store + Normalization Layer

- [x] B1. Définir le Core Component Store indépendant des éditeurs.
  - **Objectif :** établir la source éditoriale unique, la hiérarchie d'autorité et le périmètre de composants.
  - **Composants :** Store.
  - **Dépendances :** A.
  - **Livrables :** `ECC-CORE-ARCHITECTURE.md` §1–3 et `design.md` §2–3 ; propriété du contenu, des identifiants canoniques et de la release identity.
  - **Tests :** revue de références contre `AGENTS.md`, MASTER-REFERENCE et routing architecture ; vérifier qu'aucun consommateur ne revendique la propriété du contenu.
  - **Acceptation :** agents, skills, rules, templates et gouvernance couverts ; les références canoniques SentinelX restent prioritaires ; aucun adapter/Registry n'édite le Store ; le manifeste de release du Store porte chemins triés, tailles, digests et provenance.
  - **Sécurité/gouvernance :** aucun changement aux composants ECC ni aux règles SentinelX ; toute nouvelle release exige une autorisation et un recalcul déterministe.

- [x] B2. Spécifier la Normalization Layer avec granularité minimale.
  - **Objectif :** produire une vue déterministe en mémoire sans persister ni dupliquer le contenu.
  - **Composants :** Normalization Layer.
  - **Dépendances :** B1.
  - **Livrables :** vue normalisée illustrative (non persistée) et règles de résolution de source/digest.
  - **Tests :** vérifier que la vue réfère au snapshot du Core release, recalcule les digests et ne crée aucun stockage parallèle.
  - **Acceptation :** transformation déterministe, sans état, bibliothèque/étape interne au Renderer possible ; identifiants, contenu et digests canoniques restent dans le Store ; aucune base, aucun daemon, aucune réplication Markdown→YAML/JSON ; métadonnées non établies non inventées.
  - **Sécurité/gouvernance :** toute normalisation réelle attend une autorisation/ticket distinct.

### C — Version & Compatibility Registry

- [x] C1. Définir un Registry passif et proportionné.
  - **Objectif :** décrire relations de compatibilité, états, propagation, autorisations et références Harness, sans recopier le Core.
  - **Composants :** Registry.
  - **Dépendances :** B2 et sélection `architecture_selection.md` conservée.
  - **Livrables :** `design.md` §5 et `ECC-CORE-ARCHITECTURE.md` sections Registry ; format proposé `registry/` TOML + JSONL.
  - **Tests :** vérifier couverture de chaque information requise, absence de daemon/DB obligatoire et absence de copie de contenu/version/digest par composant.
  - **Acceptation :** index `core-releases.toml`, `adapters.toml`, `compatibility.toml` et journaux append-only `events.jsonl`, `harness-runs.jsonl` ; références de release Core/adapter, schéma minimal, format-version, validation statique ; aucune compatibilité effective fabriquée ; création du dossier non réalisée.
  - **Sécurité/gouvernance :** aucun gate opérationnel revendiqué avant implémentation ; aucune écriture Git automatique ; un mainteneur désigné ne modifie que ses relations/événements.

- [x] C2. Définir compatibilité, états et propagation normative.
  - **Objectif :** rendre observable une règle propagée, en attente, obsolète ou bloquée.
  - **Composants :** Registry, Normalization Layer, Renderers, Harness.
  - **Dépendances :** C1, D1.
  - **Livrables :** états `PENDING`/`STALE`/`BLOCKED`, règles d'invalidation des preuves, événement de propagation.
  - **Tests :** cas de changement normatif, adapter hors plage, preuve d'un autre tuple, ID dupliqué, digest divergent, preuve absente.
  - **Acceptation :** `DECLARED`, `DOCUMENTARY`, `FUNCTIONAL` séparés ; adapter concerné `STALE`/`PENDING` jusqu'à revue/preuve ; conflit=`BLOCKED` sans choix implicite ; aucun bump initial arbitraire ; aucune expiration calendaire uniforme.
  - **Sécurité/gouvernance :** qualification normative réservée à l'autorité appropriée ; correction via release autorisée et recalcul ; agent ne décide pas produit.

### D — Adapter Renderers et contrat commun

- [x] D1. Définir les obligations du Renderer.
  - **Objectif :** mapper chaque catégorie de composants Core vers primitives réellement présentes.
  - **Composants :** Adapter Renderers.
  - **Dépendances :** B2, C1.
  - **Livrables :** `ECC-ADAPTER-CONTRACT.md` §2–5.
  - **Tests :** revue des mappings agents, skills, rules, templates, outils, permissions et preuves ; vérifier référence de Core release/adapter release et tuple OS/runtime.
  - **Acceptation :** référence canonique, mechanism de chargement unique, statut/limites/preuve, install/activation/rollback à documenter par runtime ; aucun contenu normatif recopié ; aucun adapter par marque seule.
  - **Sécurité/gouvernance :** aucune restriction retirée ; aucun scan ou invocation spontanée ; la gate d'activation reste documentaire et fail-closed.

- [x] D2. Définir statuts et traitement de capacité manquante.
  - **Objectif :** séparer capacité réelle, déclaration et niveau de preuve.
  - **Composants :** Renderers, Registry.
  - **Dépendances :** D1, C2.
  - **Livrables :** `FULL`, `PARTIAL`, `UNSUPPORTED`, `NOT TESTED`; niveau `DOCUMENTARY/FUNCTIONAL/NONE` ; définition du tuple et du seuil `FULL`.
  - **Tests :** revue de cohérence du statut pour capacité générique versus capacité ECC ; cas de compensation réduisant une garantie ; cas de preuve issue d'un autre OS/runtime.
  - **Acceptation :** `FULL` exige le tuple complet, tous les contrôles/refus applicables PASS, exécution réelle sur l'OS/runtime déclarés, preuves conservées, aucun contrôle obligatoire `NOT TESTED`, revue indépendante ; `UNSUPPORTED` donne refus explicite si absence vérifiée ; preuve absente donne `NOT TESTED` ; compensation réduisant une garantie ⇒ au plus `PARTIAL` ; aucune activation implicite.
  - **Sécurité/gouvernance :** l'adapter ne peut pas affaiblir la règle SentinelX ; la promotion `DOCUMENTARY → FUNCTIONAL` exige preuve et autorisation.

### E — Conformance Harness

- [x] E1. Définir exactement les douze contrôles et six scénarios de refus.
  - **Objectif :** permettre une vérification cohérente des futurs Renderers.
  - **Composants :** Harness, Contract, Registry.
  - **Dépendances :** D2, C2 et exigences SentinelX.
  - **Livrables :** table des contrôles/refus dans `ECC-ADAPTER-CONTRACT.md`.
  - **Tests :** vérifier numérotation stable, préconditions, résultat, preuves et niveau documentaire/fonctionnel.
  - **Acceptation :** couverture propriétaire/permissions/hors-périmètre/Git/scans/Findings/DEC-05/T23-B/§11/labels/rapport/UNSUPPORTED et six refus exigés ; le Harness ne s'auto-accepte pas.
  - **Sécurité/gouvernance :** pas d'exécution réelle root, réseau ou données produit ; jeux sûrs, mockés ou non exécutés et étiquetés.

- [x] E2. Définir le format et la destination logique des résultats.
  - **Objectif :** rendre les résultats traçables et non écrasables silencieusement.
  - **Composants :** Harness, Registry.
  - **Dépendances :** E1, C1.
  - **Livrables :** run record avec `core_release_id`, `adapter_release_id`, OS/version, runtime/version, interface, périmètre de capacité, contexte de permissions, date, statut et `evidence_ref`.
  - **Tests :** cohérence des champs avec manifest et matrice ; vérifier qu'un run ne vaut que pour son tuple.
  - **Acceptation :** PASS/FAIL/NOT PERFORMED, preuve horodatée, tuple OS/runtime/releases complet ou `NOT VERIFIED`, aucune activation automatique ; un run Linux ne qualifie pas Windows.
  - **Sécurité/gouvernance :** résultat de test ne vaut pas approbation propriétaire.

### F — Inventaire des environnements et matrice

- [x] F1. Distinguer interface, runtime, modèle et orchestration.
  - **Objectif :** éviter des adapters redondants ou des capacités attribuées par marque.
  - **Composants :** matrice, Registry, Renderer.
  - **Dépendances :** A2, D2.
  - **Livrables :** matrice OpenCode/Copilot CLI/Copilot IDE/Kiro/Freebuff/Antigravity/Claude Code/autres.
  - **Tests :** chaque cellule porte preuve ou `NOT TESTED`; vérifier absence de version inventée ; vérifier que le tuple inclut OS/version et runtime/version.
  - **Acceptation :** distinguer capacités génériques observées et composants ECC effectivement chargés ; Freebuff/Antigravity non dédiés avant runtime établi ; Copilot CLI/IDE séparés jusqu'à preuve de même/différent mécanisme ; `UNSUPPORTED` seulement si absence vérifiée, sinon `NOT TESTED` ; Windows non exercé=`NOT TESTED`.
  - **Sécurité/gouvernance :** lecture seule ; aucun test d'intégration dans cette mission.

- [x] F2. Réviser les statuts factuels existants et les références.
  - **Objectif :** corriger les assertions non étayées dans la matrice.
  - **Composants :** matrice.
  - **Dépendances :** F1.
  - **Livrables :** matrices documentaires et section sources/limites.
  - **Tests :** rapprocher chaque assertion des rapports cités.
  - **Acceptation :** aucune cellule `FULL` ne prétend le chargement ECC sans preuve ; niveau DOC/FUNCTIONAL/NONE distinct ; environnement non déterminé reste `NOT TESTED`.
  - **Sécurité/gouvernance :** conserver faits et dates de source ; ne pas généraliser une session passée à toutes versions.

### G — Roadmap conditionnelle (pas une autorisation)

- [x] G1. Définir les prérequis dans l'ordre d'architecture.
  - **Objectif :** empêcher un renderer avant source/metadata/Registry/contrat/Harness approuvés.
  - **Composants :** Store, Normalization, Registry, Renderer, Harness.
  - **Dépendances :** B–F.
  - **Livrables :** roadmap en phases avec blocs de dépendances explicites.
  - **Tests :** vérifier que chaque tâche indique objectif, composants, dépendances, artefacts, tests, acceptation et sécurité/gouvernance.
  - **Acceptation :** chaque adapter est en état « non commencé » ; aucune dépendance à un adapter déjà fonctionnel ; runtime discovery précède adapter ; le périmètre OS/runtime initial est un choix propriétaire explicite ; aucune activation possible sans gate fail-closed.
  - **Sécurité/gouvernance :** ordre candidat non assimilé à permission ; Owner approval gate explicite ; aucun Renderer activable par simple description documentaire.

- [x] G2. Préserver séparation Automations/wrappers.
  - **Objectif :** garder Core utilisable sans OpenCode ou daemon.
  - **Composants :** OpenCode Renderer, wrappers optionnels, Automations séparées.
  - **Dépendances :** exigences R8 et source Automations distincte.
  - **Livrables :** mention de frontière dans architecture, contrat, roadmap.
  - **Tests :** inspection croisée de dépendances et vocabulaire.
  - **Acceptation :** Core/Renderer ne dépendent pas d'Automations ; wrappers restent éditeur-agnostiques et non normatifs ; PC intermittent traité sans service permanent.
  - **Sécurité/gouvernance :** ne pas modifier le chantier Automations.

### H — Conservation de la sélection et briefing

- [x] H1. Conserver `architecture_selection.md` et ses conclusions.
  - **Objectif :** maintenir l'analyse de Kiro comme provenance de Candidate 2.
  - **Composants :** documents d'autorité de conception.
  - **Dépendances :** B–G.
  - **Livrables :** `architecture_selection.md` conservé avec un addendum R1 (propriété des données, I7' fail-closed, proportionnalité de la Normalization) ; notes d'écarts dans le briefing.
  - **Tests :** empreinte/diff avant-après ; s'assurer que les métriques sont qualifiées comme résultats de l'analyse, non comme validation empirique.
  - **Acceptation :** conclusion Candidate 2 préservée ; l'addendum précise le statut `PROPOSED — OWNER APPROVAL PENDING`, la portée non empiriquement validée des métriques et l'absence de gate implémentée ; aucune conclusion d'origine réécrite.
  - **Sécurité/gouvernance :** ne pas relancer une sélection sans défaut concret.

- [x] H2. Mettre à jour briefing propriétaire consolidé.
  - **Objectif :** réunir arbitrages, limites, dépendances, risques, vérifications et empreintes.
  - **Composants :** les cinq composants et la gouvernance propriétaire.
  - **Dépendances :** B–H1.
  - **Livrables :** `ECC-OWNER-BRIEFING.md`.
  - **Tests :** vérifier cohérence des liens, statuts et SHA-256 après finalisation ; comparer chaque empreinte au fichier final ; vérifier que le briefing ne contient pas sa propre empreinte.
  - **Acceptation :** les arbitrages sont regroupés ; exigences non couvertes signalées ; aucune recommandation formulée comme décision ; les neuf empreintes finales sont exactes ; les décisions R1 closes et les choix encore ouverts sont distingués.
  - **Sécurité/gouvernance :** aucune décision d'architecture ou d'implémentation prononcée par l'auteur.

### I — Revue documentaire indépendante

- [ ] I1. Effectuer une contre-revue Copilot du dossier final.
  - **Objectif :** trouver contradictions, assertions non prouvées, exigences oubliées ou portée d'implémentation implicite.
  - **Composants :** requirements, design, tasks, sélection et livrables A–D.
  - **Dépendances :** H2.
  - **Livrables :** rapport de revue avec constats localisés et verdict technique.
  - **Tests :** audit textuel, checks de cohérence et SHA-256.
  - **Acceptation :** constats explicitement classés ; le verdict n'est pas l'acceptation propriétaire.
  - **Sécurité/gouvernance :** reviewer ne modifie pas le dossier ; tout correctif ultérieur reste dans l'autorisation documentaire présente et ne modifie pas le statut de proposition.

### J — Corrections documentaires R1 (revue Copilot)

- [x] J1. Corriger BLOCKER-01 et les références d'empreintes du briefing.
  - **Objectif :** éliminer l'empreinte erronée de `architecture_selection.md` et les valeurs périmées.
  - **Composants :** briefing.
  - **Dépendances :** H2, tous les fichiers finaux.
  - **Livrables :** table §10 du briefing recalculée après édition ; aucune auto-empreinte du briefing.
  - **Tests :** `sha256sum` des neuf fichiers comparé à la table ; vérifier que chaque valeur correspond au fichier final.
  - **Acceptation :** neuf empreintes exactes ; aucune valeur inventée ou recopiée d'un état antérieur.

- [x] J2. Fermer RES-01 (propriété des données, releases, conflits).
  - **Objectif :** lever l'ambiguïté Store/Normalization/Registry.
  - **Composants :** Store, Normalization, Registry.
  - **Dépendances :** J1.
  - **Livrables :** sections de propriété/release dans `requirements.md`, `design.md`, `ECC-CORE-ARCHITECTURE.md`, `architecture_selection.md`.
  - **Tests :** recherche de doublons de propriété/version et de mentions « Adapter Store ».
  - **Acceptation :** Store possède contenu/IDs/release ; Normalization est une vue éphémère ; Registry ne référence que des releases ; conflit=`BLOCKED` ; aucune résolution implicite.

- [x] J3. Fermer RES-02/RES-03 (gate d'activation et seuil `FULL`).
  - **Objectif :** définir un protocole fail-closed et un seuil vérifiable, non une gate supposée.
  - **Composants :** Renderers, Harness, Registry.
  - **Dépendances :** J2.
  - **Livrables :** protocole en 8 étapes dans `design.md` §5.5 et `ECC-CORE-ARCHITECTURE.md` §6.1 ; seuil `FULL` dans le contrat et la matrice.
  - **Tests :** vérifier qu'aucune activation implicite/promotion documentaire n'est possible ; vérifier l'absence de seuil arbitraire de répétitions.
  - **Acceptation :** tuple complet, intégrité, contrat, Harness, compensations, revue indépendante, autorisation propriétaire limitée, enregistrement ; `FULL` lié au tuple ; compensation réduisant une garantie ⇒ au plus `PARTIAL`.

- [x] J4. Fermer RES-04/RES-05 (OS/runtime et proportionnalité).
  - **Objectif :** empêcher les revendications multi-OS indues et la sur-ingénierie de normalisation.
  - **Composants :** Harness, matrice, Normalization.
  - **Dépendances :** J3.
  - **Livrables :** tuple OS/runtime dans les runs, exemples `NOT TESTED` Windows, vue normalisée sans stockage.
  - **Tests :** vérifier qu'aucune preuve Linux n'est étendue à Windows ; vérifier l'absence de DB/daemon/copie Markdown→YAML/JSON.
  - **Acceptation :** un run ne vaut que pour son tuple ; Windows non exercé=`NOT TESTED` ; profils OS sans modifier 12/6 ; Normalization déterministe et non persistante.

- [x] J5. Fermer RES-06 et OBS-01..06 (Registry et sémantique des états).
  - **Objectif :** préciser format/emplacement/schéma du Registry et lever les ambiguïtés `UNSUPPORTED`/`NOT TESTED`, preuves, promotion et périmètre initial.
  - **Composants :** Registry, matrice, roadmap.
  - **Dépendances :** J3, J4.
  - **Livrables :** `registry/` TOML + JSONL proposé ; exemples PENDING/STALE/BLOCKED ; règles d'invalidation ; périmètre OS/runtime initial à choisir.
  - **Tests :** couverture OBS-01..06 dans les documents ; aucune DB/service non justifié.
  - **Acceptation :** format proposé non implémenté ; états et exemples cohérents ; promotion documentaire → fonctionnelle conditionnée ; première implémentation limitée aux runtimes/OS choisis par le propriétaire.

### K — Corrections documentaires R2 (clôture ciblée)

- [x] K1. Harmoniser la table initiale des composants dans `architecture_selection.md`.
  - **Objectif :** supprimer la contradiction résiduelle avec l'addendum R1 sur la propriété des données.
  - **Composants :** Store, Normalization, Registry, Renderers, Harness.
  - **Dépendances :** J2.
  - **Livrables :** table « Components » alignée sur l'addendum R1 ; aucune réouverture de Candidate 2.
  - **Tests :** recherche de « canonical descriptors »/« normative » attribués à Normalization ; cohérence avec `design.md` §3 et `ECC-CORE-ARCHITECTURE.md` §4.2.
  - **Acceptation :** Store possède contenu/IDs/release ; Normalization sans état ni contenu normatif ; Registry limité aux relations/références ; cinq composants conservés.

- [x] K2. Formaliser l'applicabilité des contrôles C01–C12 et refus R01–R06.
  - **Objectif :** rendre l'applicabilité déterministe et empêcher l'exclusion unilatérale d'un test.
  - **Composants :** Harness, Contract, Registry, Renderers.
  - **Dépendances :** J3, J5, K1.
  - **Livrables :** règle et profil dans `ECC-ADAPTER-CONTRACT.md` §7.1 ; référence dans requirements R7.1/R11.1, design §5.5/§6, architecture Core §6.1, roadmap §3 et briefing.
  - **Tests :** vérifier que chaque C/R reste obligatoire par défaut ; vérifier qu'aucune exception `N/A` n'est applicable sans critère objectif, preuve, revue et, si garantie réduite, approbation propriétaire ; vérifier le nombre 12/6.
  - **Acceptation :** règle par défaut, exigences d'exception, conséquences sur `FULL` et critères restant à définir documentés ; aucun contrôle/refus ajouté ni supprimé ; aucune implémentation.

- [x] K3. Vérifier la correspondance OBS-01..06.
  - **Objectif :** contrôler que les six observations sont réellement traitées et que les références documentaires ne sont pas inversées.
  - **Composants :** requirements, design, tasks, sélection, livrables A–D, briefing.
  - **Dépendances :** K1, K2.
  - **Livrables :** matrice `OBS ID → observation → preuve → statut` dans le rapport R2 ; aucune réécriture des observations.
  - **Tests :** recherche des thèmes (exemples d'états, IDs dupliqués, invalidation, UNSUPPORTED/NOT TESTED, promotion, périmètre initial) dans les neuf documents.
  - **Acceptation :** chaque OBS a une preuve localisée ; aucune incohérence interne détectée ; une éventuelle inversion externe n'est pas corrigée dans les documents sans défaut réel.

## Hors de ces tâches et bloqué par approbation distincte

Les activités suivantes ne font pas partie de la présente livraison documentaire et ne sont pas autorisées implicitement : normaliser réellement les composants; ajouter IDs/frontmatter; créer des manifests ou Registry physiques; implémenter des renderers/adapters; exécuter un Conformance Harness fonctionnel; installer ECC; activer des hooks/plugins/Automations; créer des wrappers; modifier les configurations éditeur; effectuer des commits/push.
