# ECC-OWNER-BRIEFING.md — Dossier harmonisé soumis au propriétaire

**Destinataire :** propriétaire SentinelX. **Aucune décision propriétaire prise par les agents.**
**Statut architectural : `PROPOSED — OWNER APPROVAL PENDING`.**
**Date :** 2026-12-08.
**Spécification sélectionnée :** `Normalization Pipeline with Version & Compatibility Registry (Candidate 2)`, issue de l'analyse de Kiro et conservée sans réouverture.
**Rédaction initiale des documents :** Kiro, identité du modèle sous-jacent non certifiable. **Harmonisation documentaire :** DeepSeek. **Contre-revue indépendante Copilot :** à faire ; aucun verdict n'est anticipé.

## 1. Synthèse exécutive

Le dossier a été harmonisé pour présenter une seule architecture de référence, Candidate 2, en cinq composants :

1. **Core Component Store** — sources éditoriales uniques en Markdown.
2. **Normalization Layer** — vue éphémère, déterministe et sans état des identifiants/métadonnées utiles ; aucun stockage parallèle ni remplacement systématique du Markdown.
3. **Version & Compatibility Registry** — références de releases et état déclaratif, versionné et léger, pour compatibilités, obsolescence, propagation et résultats du Harness.
4. **Adapter Renderers** — mapping vers les mécanismes d'un runtime établi réellement distinct.
5. **Conformance Harness** — 12 contrôles et 6 scénarios de refus communs.

Le document de design antérieur décrivait quatre couches concurrentes. Ce schéma est retiré comme architecture de référence ; ses notions utiles (wrappers portables, environnements, OpenCode Automations) sont replacées comme auxiliaires optionnels, non normatifs et hors du pipeline. `architecture_selection.md` et sa conclusion Candidate 2 ont été préservés ; un addendum daté clarifie le statut en attente, la portée non empirique des métriques et la portée limitée de la détection de copies par empreintes.

**Aucune implémentation n'a eu lieu.** Aucun adapter ne possède de preuve de chargement fonctionnel des composants ECC SentinelX. La matrice est volontairement conservatrice : capacités ECC marquées `NOT TESTED`; des observations génériques d'outils ou des livraisons historiques ne prouvent pas un adapter ECC.

## 2. État Git, périmètre et préservation

- Le dépôt SentinelX est sur `a4-arena`, HEAD `b763ca1c18160b76ea0683a1e88cfdf45eb1734a` au moment du travail. Son index initial était vide. Des modifications et fichiers non suivis préexistants figuraient déjà dans le workspace ; ils n'ont pas été inclus dans l'édition.
- Les fichiers ECC concernés étaient initialement non suivis. Les seules écritures de cette mission portent sur `requirements.md`, `design.md`, `tasks.md`, `architecture_selection.md` (addendum R1) et les cinq livrables, briefing inclus. `.config.kiro` a été identifié mais laissé inchangé.
- Aucun fichier SentinelX canonique, code, configuration d'éditeur, agent/skill/rule/template ECC existant ou document OpenCode Automations n'a été modifié.
- Le chemin fourni `/home/anonymous/sandbox/ECC-SentinelX` n'est pas un dépôt Git autonome : `git rev-parse --show-toplevel` indique `/home/anonymous`. La contre-revue Copilot déjà présente dans ce workspace a également confirmé le risque d'ajout accidentel du répertoire ECC par une opération Git globale. Ce risque a été documenté ; aucune commande mutatrice Git, aucun commit/push et aucune opération d'installation n'ont été exécutés.
- Empreintes des neuf documents cibles : voir §10 et le rapport final. Les SHA-256 de préflight ont été vérifiés avant modification ; les valeurs finales ont été recalculées après la dernière écriture.

## 3. Documents harmonisés

1. `.kiro/specs/ecc-core-editor-adapters/requirements.md` — exigences R1–R11, glossaire, limites et seuils de preuve ; clarifie autorité, propriété des releases, Normalization sans état, Registry de références, capacités, inventaire, activation fail-closed et livrables.
2. `.kiro/specs/ecc-core-editor-adapters/design.md` — source de référence détaillée des cinq composants, interfaces, flux, écritures, release identity, propagation, erreurs, Registry TOML/JSONL proposé, protocole d'activation documentaire et architecture quatre couches retirée.
3. `.kiro/specs/ecc-core-editor-adapters/tasks.md` — plan documentaire avec composants, objectifs, dépendances, livrables, tests/contrôles, acceptation et gouvernance ; corrections R1 tracées ; Renderers explicitement tous non commencés et hors de la mission.
4. `.kiro/specs/ecc-core-editor-adapters/architecture_selection.md` — conclusions Candidate 2 conservées ; addendum R1 sur la propriété des données, I7' fail-closed et la proportionnalité de la Normalization.
5. `agent-exchange/ecc-core-editor-adapters/ECC-CORE-ARCHITECTURE.md` — architecture normative proposée et inventaire corrigé.
6. `agent-exchange/ecc-core-editor-adapters/ECC-ADAPTER-CONTRACT.md` — huit obligations, statuts, manifeste logique, exactement 12 contrôles et 6 refus.
7. `agent-exchange/ecc-core-editor-adapters/ECC-EDITOR-COMPATIBILITY-MATRIX.md` — distinction interface/runtime/modèle/orchestration ; matrice ECC conservatrice ; preuves génériques séparées.
8. `agent-exchange/ecc-core-editor-adapters/ECC-ADAPTER-IMPLEMENTATION-ROADMAP.md` — phases et dépendances conditionnelles, aucun adapter présumé fonctionnel ni autorisé.
9. `agent-exchange/ecc-core-editor-adapters/ECC-OWNER-BRIEFING.md` — présent document consolidé.

## 4. Contradictions résolues et corrections justifiées

### 4.1 Une architecture de référence

- `design.md` ne décrit plus quatre couches concurrentes ; il adopte les cinq composants de Candidate 2, sans sixième « Adapter Store ».
- La Normalization Layer est une **vue déterministe et éphémère** calculée depuis le Core release ; elle ne possède ni ne persiste de métadonnées canoniques et ne duplique pas les Markdown en YAML/JSON.
- Le Core Component Store possède contenu, identifiants canoniques et release identity ; le Registry référence seulement les releases et porte relations, états, autorisations et références de preuves.
- Le Registry est une **frontière logique de données et procédure**, pas un service runtime. La gate d'activation est un **protocole documentaire fail-closed** : tant qu'elle n'est pas implémentée/testée/autorisée, aucun Renderer n'est activable.
- Les wrappers portables et OpenCode Automations sont hors du pipeline : auxiliaires facultatifs. L'arrêt d'OpenCode Automations ne rend pas ECC inutilisable.

### 4.2 Inventaire et responsabilités

- Le workspace ECC observé contient 22 fichiers au dernier inventaire : **15 composants** et **7 rapports/contre-revues**. Les comptes historiques de 19 fichiers sont datés et explicitement désambiguïsés.
- Les rapports ne sont pas assimilés à des composants Core.
- `SENTINELX-COMPLIANCE.md` reste la source unique de conformité ECC, subordonnée aux références canoniques SentinelX ; elle n'en est pas une copie de remplacement.

### 4.3 Compatibilité sans affirmation excessive

- Les cellules décrivent désormais l'utilisation des composants ECC, pas seulement la présence de shell, sous-agents, Markdown, permissions ou hooks dans un outil.
- Toutes les capacités de chargement/intégration ECC commencent `NOT TESTED / NONE` ; les preuves historiques de tâches Copilot CLI, Freebuff ou Antigravity restent bornées à ces tâches.
- Copilot CLI et Copilot IDE sont distincts en inventaire, mais il n'est pas décidé s'ils sont un ou deux runtimes. Freebuff et Antigravity n'ont pas d'adapter dédié sans preuve de runtime distinct.
- Les statuts de capacité et le niveau de preuve sont séparés. `FULL`/`PARTIAL` au sens fonctionnel requièrent un essai de capacité ECC, pas un mécanisme décrit théoriquement.
- Chaque statut est lié à un tuple Core release / adapter release / OS / runtime / interface / permissions. Une validation Linux ne vaut pas Windows ; un OS non exercé reste `NOT TESTED`. `UNSUPPORTED` n'est employé que si l'absence est vérifiée.

### 4.4 Tâches et phases

- `tasks.md` décrit le travail de spécification effectué, pas des adapters implémentés. Les futures phases sont bloquées par les décisions propriétaire, la validation du Registry proposé et la découverte de runtime appropriée.
- La roadmap impose l'ordre de dépendance Store → Normalization → Registry/compatibilité → contrat Renderer → Harness → matrice/manifests → un Renderer autorisé à la fois ; le périmètre OS/runtime initial reste un choix propriétaire.
- L'ordre OpenCode → Copilot → Kiro → autres reste un ordre candidat, jamais une autorisation. La position de Claude Code et le nombre final d'adapters ne sont pas tranchés.

### 4.5 Corrections R2 (clôture ciblée)

- **R2-A — Normalization.** La table initiale des composants de `architecture_selection.md` a été alignée sur l'addendum R1 : le Core Component Store possède contenu, identifiants et release identity ; la Normalization Layer est une transformation déterministe, sans état ni contenu normatif, et n'est pas un second Component Store ; le Registry conserve uniquement relations, états et références ; les Renderers utilisent sa sortie. Les cinq composants sont conservés. `design.md` §3 et `ECC-CORE-ARCHITECTURE.md` §4.2 étaient déjà cohérents.
- **R2-B — Applicabilité.** Les 12 contrôles et 6 scénarios de refus sont désormais obligatoires par défaut. Le contrat §7.1 fixe les critères objectifs de non-applicabilité, les exigences minimales d'une exception `N/A` (critère, preuve, reviewer indépendant, décision/date, approbation propriétaire si une garantie de sécurité/permission/refus est réduite) et les conséquences sur `FULL`. Un contrôle `FAIL`/`BLOCKED`/`NOT TESTED` obligatoire empêche `FULL` ; une incertitude donne `BLOCKED`/`NOT TESTED`, jamais `N/A` par défaut. Les critères de C01–C08, C10–C12 et R01–R06 sont établis ou universels ; le critère de C09 reste à définir et le contrôle y demeure obligatoire. Le nombre 12/6 est inchangé.
- **R2-C — OBS.** Les six observations OBS-01 à OBS-06 sont effectivement traitées ; la correspondance exacte (observation → sections de preuve → statut) figure dans le rapport R2. Aucune inversion interne n'a été trouvée : les documents ne contiennent pas de table OBS→section, et l'inversion relevée appartient à la seconde revue Copilot externe, qui n'a pas autorité. Aucun document n'a été réécrit pour R2-C.

## 5. Décisions techniques conservées (propositions, pas approbations)

- Candidate 2, cinq composants, reste `PROPOSED — OWNER APPROVAL PENDING`.
- Le Core Component Store possède le contenu Markdown, les identifiants canoniques et la release identity (`core_release_id` calculé sur un manifeste de release : chemins triés, tailles, digests, provenance). Les composants n'ont pas besoin d'une version individuelle tant que l'utilité n'est pas démontrée.
- La Normalization Layer est une vue déterministe, sans état ni persistance ; elle peut être une bibliothèque ou une étape interne du Renderer. Aucun stockage parallèle, aucune conversion manuelle systématique.
- Registry proposé comme index TOML (`core-releases.toml`, `adapters.toml`, `compatibility.toml`) et journaux JSONL append-only (`events.jsonl`, `harness-runs.jsonl`) sous `registry/` dans le futur workspace. Il référence les releases sans recopier contenu, versions ou digests de composants. Aucune justification actuelle pour SQLite, daemon, service central ou dépendances lourdes ; création non réalisée.
- `core_release_id` et `adapter_release_id` sont proposés comme identités immuables ; `core_compatibility` reste une relation déclarée, pas une preuve. Compatibilité déclarée, documentaire et fonctionnelle ne sont pas confondues.
- Un changement normatif qualifié par l'autorité compétente déclenche traçage de propagation ; un adapter touché reste `PENDING`/`STALE` jusqu'à mise à jour, revue et preuve requises. Un conflit (ID dupliqué, digest divergent, release/vue/Registry incohérent, preuve d'un autre tuple) produit `BLOCKED` sans résolution implicite. Le Registry ne propage rien automatiquement.
- Un renderer ne modifie pas Core, n'affaiblit pas de restriction et ne simule pas une capacité absente. Pour une restriction indispensable impossible à appliquer : compensation avec ID, périmètre, justification, preuves et revue, approuvée par le propriétaire avant activation, ou impossibilité/exclusion. Une garantie réduite reste au plus `PARTIAL`.
- `FULL` est défini par des exigences vérifiables pour une capacité et un tuple : tous les contrôles/refus applicables passent, exécution réelle sur l'OS/runtime déclarés, preuves conservées, aucune exception `N/A` ambiguë ou non approuvée, aucun contrôle obligatoire `NOT TESTED`, revue indépendante. Aucun nombre arbitraire de répétitions ni expiration calendaire uniforme n'est imposé ; toute modification significative invalide la preuve (`STALE`).
- Applicabilité des contrôles/refus : obligatoire par défaut ; exception `N/A` seulement sur critère objectif du profil du contrat §7.1, avec preuve, revue indépendante et, si une garantie de sécurité/permission/refus est réduite, approbation propriétaire. Aucun implémenteur ne peut exclure seul un test pour obtenir `FULL` ; une incertitude donne `BLOCKED`/`NOT TESTED`.
- Les estimations Kiro — notamment exigences transverses 27 % contre 55 %, invariants 25 % contre 50 %, densité 0.35, zéro cycle — sont conservées dans `architecture_selection.md` comme **sorties de l'analyse de Kiro**. Méthode reproductible et validation empirique indépendante non établies ; elles ne sont pas présentées comme mesures observées.

## 6. Couverture des exigences et limites

| Domaine | Couverture dans le dossier | Limite/preuve encore manquante |
|---|---|---|
| Autorité SentinelX/propriétaire | Références explicites dans requirements, architecture, contrat, tâches | Aucune approbation de Candidate 2 ni des futures compensations encore prononcée |
| Core/Markdown/ID canonique | Store propriétaire du contenu/IDs/release ; Normalization déterministe et éphémère ; références source/digest | Choix exact du manifeste de release et modifications de composants futurs non approuvés |
| Versions/compatibilité/propagation | Release identity proposée, Registry TOML/JSONL, états `PENDING`/`STALE`/`BLOCKED` et invalidation détaillés | Registry non implémenté ; sémantique SemVer fine, migrations et propriétaire de maintenance à confirmer |
| Activation | Protocole documentaire fail-closed en 8 étapes ; aucun Renderer activable sans gate | Gate technique, désactivation/rollback et autorisations concrètes non implémentés/testés |
| Adapters et permissions | huit obligations, capacités/statuts, tuple OS/runtime, refus et lifecycle prévus | aucun runtime testé avec un composant ECC ; compensations et rollback spécifiques non approuvés |
| Conformance | C01–C12 et R01–R06 explicitement décrits ; applicabilité obligatoire par défaut encadrée (contrat §7.1) ; seuil `FULL` vérifiable | définitions non exécutées ; critère `N/A` de C09 à définir ; preuve opérationnelle impossible avant adapters/autorisation |
| Environnements | sept environnements + autres, nature/runtime/modèle distingués ; OS dans le tuple | Copilot IDE, Freebuff, Antigravity et plusieurs versions sont non vérifiés ; Windows non testé ; l'identité runtime doit être instruite |
| Automations/wrappers/ressources | indépendance OpenCode Automations, wrappers hors pipeline, PC intermittent, zéro daemon obligatoire | spécification Automations reste séparée et n'a pas été modifiée ; aucune mesure de coût réelle du Registry/Harness |
| Compatibilité fonctionnelle | explicitement `NOT TESTED` pour l'intégration ECC dans tous les environnements | absence totale de preuve de chargement ECC ; aucune promesse fonctionnelle |
| Workspace/Git | risque du work tree parent signalé ; aucune opération mutatrice | emplacement sûr à déterminer avant livraison Git future |

## 7. 12 contrôles et 6 refus prévus

Le contrat répertorie exactement :

- **C01–C12 :** autorité propriétaire ; permissions ; changements hors ticket ; Git non autorisé ; scans spontanés ; contrat Finding ; DEC-05 ; T23-B ; procédure canonique §11 ; étiquettes/provenance ; rapports/séparation reviewer-acceptation ; capacités unsupported/chargement unique/propagation.
- **R01–R06 :** restriction indispensable non applicable ; outil absent ; skill/source ECC non chargé ; contexte incomplet/conflit d'autorité ; versions incompatibles/propagation stale ; rapport non fiable ou auto-revue.

Le plan de test exige jeux sûrs, mocks/fixtures ou abstention `[NOT RUN]`; aucun test ne lance une commande creds root ou un scan réel non autorisé. Un résultat Harness est un constat technique, jamais l'acceptation propriétaire.

## 8. Arbitrages à soumettre au propriétaire

1. Approuver ou refuser Candidate 2 ; jusqu'à cette décision, aucune implémentation.
2. Approuver le Core unique `SENTINELX-COMPLIANCE.md` et son rapport d'autorité avec les sources SentinelX.
3. Valider la Normalization comme vue éphémère et décider si un Renderer a réellement besoin d'une représentation intermédiaire persistée ; par défaut, aucune.
4. Valider le format Registry proposé (TOML + JSONL sous `registry/`), son schéma minimal et son propriétaire de maintenance ; toute évolution/migration reste à approuver.
5. Approuver `core_release_id`/`adapter_release_id`, le versionnement Core/adapter et la règle de compatibilité ; confirmer le seuil `FULL` vérifiable, le profil d'applicabilité des contrôles/refus (contrat §7.1) et les modalités de revue indépendante. Aucune durée calendaire uniforme n'est imposée.
6. Choisir le périmètre OS/runtime initial de la première implémentation ; les plateformes non retenues restent `NOT TESTED` et ne peuvent être revendiquées.
7. Décider la compensation et l'approbation des permissions impossibles à garantir dans un runtime ; les adapters ne peuvent trancher.
8. Autoriser séparément la découverte runtime Copilot IDE, Freebuff et Antigravity ; décider après preuves si C1/C2 partagent un runtime et s'il existe des runtimes distincts E/F.
9. Arbitrer ordre candidat, position de Claude Code et nombre initial d'adapters ; aucune priorité d'implémentation ne vaut autorisation.
10. Choisir un emplacement Git sûr pour ECC avant tout `add`/commit/push ; l'actuel chemin est sous un work tree parent.
11. Toute autorisation de phase, fichiers, test, installation, activation/rollback ou opération Git devra être explicite et séparée.

## 9. Procédure suggérée pour la contre-revue Copilot

Revoir en lecture seule :
1. architecture unique et cohérence des cinq composants entre requirements/design/A–D ;
2. propriété Store/Normalization/Registry, release identity et absence de sixième composant ;
3. absence de conversion Markdown systématique ou Registry disproportionné ;
4. distinctions interface/runtime/modèle/orchestration ; tuple OS/runtime et preuves limitées à leur portée ;
5. exactitude des 12 contrôles/six refus, sûreté des tests et autorité de SentinelX ;
6. seuil `FULL` vérifiable et statuts `UNSUPPORTED`/`NOT TESTED` non interchangeables ;
7. protocole d'activation fail-closed sans prétention de gate implémentée ;
8. règle de propagation/obsolescence, exemples `PENDING`/`STALE`/`BLOCKED` et invalidation ;
9. dépendances tasks/roadmap sans hypothèse d'adapter opérationnel ;
10. statut exact `PROPOSED — OWNER APPROVAL PENDING`, absence d'autorisation implicite et SHA-256 listés ci-dessous.

Copilot doit rapporter verdict technique et réserves, sans modifier les fichiers pendant la revue et sans accepter le produit à la place du propriétaire.

## 10. SHA-256 des livrables

Calculés après les dernières modifications des livrables, le 2026-12-08. L'empreinte du présent briefing est communiquée dans le rapport final afin d'éviter une auto-référence circulaire.

| Livrable | Chemin | SHA-256 |
|---|---|---|
| Requirements | `.kiro/specs/ecc-core-editor-adapters/requirements.md` | `fc4c725e28efa93a78135c399d098201d3137ff75527b0036b927cfe67baf2ae` |
| Design | `.kiro/specs/ecc-core-editor-adapters/design.md` | `64f121bcbc8743757efe8797f76d573ff7dfbab6835f859130fedc5f60824769` |
| Tasks | `.kiro/specs/ecc-core-editor-adapters/tasks.md` | `e16045137404e4b46f2829efe51b7e648f95ec62487cf02936040bcb22ec7a1f` |
| Sélection d'architecture avec addendum daté | `.kiro/specs/ecc-core-editor-adapters/architecture_selection.md` | `280457a7baca4efa7175ead486c059af4aaa146dee599edac7e94057f6503ae0` |
| Architecture Core | `agent-exchange/ecc-core-editor-adapters/ECC-CORE-ARCHITECTURE.md` | `21427d5287cef9ee6e815fd750aedf5990cdc0a5e023e0b9c5d61673990cc2b0` |
| Contrat Adapter | `agent-exchange/ecc-core-editor-adapters/ECC-ADAPTER-CONTRACT.md` | `0aae20e42608647ba9a0e09c5958912a1522f3b8236ccfe98d699e7950b25cac` |
| Matrice compatibilité | `agent-exchange/ecc-core-editor-adapters/ECC-EDITOR-COMPATIBILITY-MATRIX.md` | `9a5744fe264821750fc59d5487842fa04939f544d5fdc49196b6d85abfa48fd1` |
| Roadmap | `agent-exchange/ecc-core-editor-adapters/ECC-ADAPTER-IMPLEMENTATION-ROADMAP.md` | `c8c2d8b1717b8079630cf749b4910c0c5bcc80c8a89ddccfd1a1d4a2b8a0385d` |
| Briefing | `agent-exchange/ecc-core-editor-adapters/ECC-OWNER-BRIEFING.md` | Voir rapport final (empreinte après cette écriture) |

## 11. État de mission

- Documents harmonisés : requirements, design, tasks, `architecture_selection.md` (addendum), livrables A–D, briefing.
- Corrections R1 tracées : BLOCKER-01, RES-01 à RES-06, OBS-01 à OBS-06.
- Corrections R2 tracées : harmonisation de la table Normalization (`architecture_selection.md`) ; règle d'applicabilité C01–C12/R01–R06 (`ECC-ADAPTER-CONTRACT.md` §7.1) ; vérification OBS-01..06 sans réécriture.
- Architecture toujours `PROPOSED — OWNER APPROVAL PENDING`.
- **Aucun adapter, Core, wrapper, automation, renderer, Registry physique, installation ou test fonctionnel n'a été créé/exécuté.**
- Aucun commit/push effectué ; aucun document canonique SentinelX n'a été modifié.
- Contre-revue indépendante Copilot de ce dossier révisé reste à réaliser.
