# ECC-ADAPTER-IMPLEMENTATION-ROADMAP.md — Feuille de route candidate, conditionnelle

**Statut de l'architecture : `PROPOSED — OWNER APPROVAL PENDING`.** Cette feuille de route ordonne des travaux candidats ; elle n'est pas un ordre d'autorisation ou d'implémentation.
**Date de révision :** 2026-12-08.
**Modèle/source initiale :** Kiro ; harmonisation DeepSeek. Contre-revue Copilot attendue.

## 1. Règles de lecture et critères de passage

- La sélection Candidate 2 doit d'abord être approuvée par le propriétaire ; l'implémentation est une autorisation distincte.
- Toutes les étapes 0–6 ci-dessous sont des travaux futurs proposés, pas des travaux exécutés par cette mission documentaire.
- Aucun adapter n'est présumé fonctionnel. Chaque runtime est `NOT TESTED` pour le chargement et l'application ECC jusqu'à preuve réelle.
- L'ordre est : Core Store → Normalization Layer → Version & Compatibility Registry → Renderer contract/runtime discovery → Conformance Harness → matrices/manifests et essais de Renderer. Un Renderer ne précède pas ses sources, sa vue normalisée, sa règle de compatibilité et ses contrôles approuvés.
- Registry initial proposé : manifests/journaux déclaratifs, versionnés et passifs. Pas de service/daemon/SQLite obligatoire ; réévaluer uniquement sur besoin mesuré et avec approbation.
- Toute étape suit la hiérarchie documentaire SentinelX et ses autorisations, tickets, fichiers whitelists et preuves.

## 2. Phases et tâches candidates

Chaque tâche de cette feuille de route contient objectif, composants, dépendances, livrables, tests et critères d'acceptation. Aucun fichier de configuration/runtime ne doit être touché durant la présente mission.

### Phase 0 — Approbations de gouvernance et espace de travail

#### 0.1 Décider si Candidate 2 peut devenir architecture approuvée
- **Objectif :** statuer sur l'architecture et ses cinq composants.
- **Composants :** gouvernance / architecture.
- **Dépendances :** contre-revue de ce dossier.
- **Livrables attendus :** décision propriétaire horodatée ; mise à jour d'état documentaire uniquement par personne autorisée.
- **Tests :** cohérence des mentions de statut.
- **Acceptation :** décision explicite ; silence/verdict technique ne compte pas.
- **Sécurité/gouvernance :** sans approbation, aucun développement ne démarre.

#### 0.2 Résoudre le risque de workspace ECC sous work tree parent
- **Objectif :** déterminer un emplacement opérationnel sûr avant toute opération Git future.
- **Composants :** gouvernance, Store/Registry de futur emplacement.
- **Dépendances :** décision propriétaire et audit des emplacements.
- **Livrables :** emplacement/worktree reconnu et règle de gestion Git, ou maintien du statut bloqué.
- **Tests :** `git rev-parse --show-toplevel`, état/inventaire vérifiés en lecture seule.
- **Acceptation :** aucune possibilité de prendre par inadvertance tout le work tree parent ; preuve documentée.
- **Sécurité/gouvernance :** aucun déplacement, exclusion Git ou modification sans autorisation explicite.

### Phase 1 — Spécification et adoption minimale du Core Store

#### 1.1 Confirmer périmètre et source de conformité
- **Objectif :** approuver la source normative ECC et ses relations avec SentinelX.
- **Composants :** Core Component Store.
- **Dépendances :** 0.1.
- **Livrables :** décision sur périmètre des 15 composants; distinction des 7 rapports; identifiant/source/licence.
- **Tests :** inventaire et digests comparés à l'état autorisé.
- **Acceptation :** une source Core ; SentinelX maître ; rapports classés sans être traités comme règles.
- **Sécurité/gouvernance :** pas de modification de fond d'un composant sans mandat distinct.

#### 1.2 Choisir la source des identifiants et la granularité minimale
- **Objectif :** adopter le minimum utile pour IDs, provenance et résolution, sans second stockage.
- **Composants :** Store + Normalization Layer.
- **Dépendances :** 1.1.
- **Livrables :** décision entre identifiants dérivés par la Normalization et frontmatter minimal explicitement maintenu dans les sources ; schéma documentaire ; aucun index persistant parallèle par défaut.
- **Tests :** exemple vérifie référence unique, source digest et absence de duplication du corps ; vérifier qu'aucun cache ne fait autorité.
- **Acceptation :** IDs/type/rôle/source/digest utiles résolus ; identité canonique conservée dans le Store ; aucun YAML imposé sans choix ; aucune seconde source.
- **Sécurité/gouvernance :** approbation propriétaire distincte avant modification des composants.

#### 1.3 Planifier la normalisation des sources
- **Objectif :** définir le travail borné de normalisation/vue si approuvé.
- **Composants :** Store + Normalization.
- **Dépendances :** 1.2.
- **Livrables :** mapping des composants/IDs et diff planifié ; classification `reports/` ; vue déterministe non persistée.
- **Tests :** liens valides, unicité ID, diff/digest avant-après, inspection de neutralité.
- **Acceptation :** aucun changement de texte normatif par accident ; la source `SENTINELX-COMPLIANCE.md` reste unique ; aucune base ni copie Markdown→YAML/JSON persistante.
- **Sécurité/gouvernance :** tâche séparée et propriétaire autorise les fichiers exacts.

### Phase 2 — Registry léger, versionnement et propagation

#### 2.1 Adopter le format et l'emplacement Registry proposés
- **Objectif :** confirmer ou amender une représentation déclarative et versionnée déjà spécifiée (révision R1), sans introduire de service.
- **Composants :** Version & Compatibility Registry.
- **Dépendances :** 0.2, 1.2.
- **Livrables :** `registry/` dans le futur workspace ECC-SentinelX avec `core-releases.toml`, `adapters.toml`, `compatibility.toml` (index) et `events.jsonl`, `harness-runs.jsonl` (journaux append-only) ; schéma minimal, format-version, propriétaire de chaque fichier, règles de validation statique.
- **Tests :** diff lisible, validation de schéma TOML/JSONL, liens vers release/evidence cohérents ; vérification qu'aucune DB, daemon ou écriture automatique n'est requise.
- **Acceptation :** releases, relations de compatibilité, états `PENDING`/`STALE`/`BLOCKED`, autorisations et références Harness couvertes ; références de release sans recopie de contenu ni de digest par composant ; aucun besoin lourd démontré.
- **Sécurité/gouvernance :** le choix n'autorise ni service permanent ni écritures automatiques ; la création du dossier reste une implémentation future autorisée séparément.

#### 2.2 Fixer conventions de version, release identity et compatibilité
- **Objectif :** adopter SemVer/équivalent, la `core_release_id`, l'`adapter_release_id` et l'impact des changements normatifs.
- **Composants :** Registry + Store + Renderers.
- **Dépendances :** 2.1 et décision 0.1.
- **Livrables :** règle Core/adapter/runtime/composant (si nécessaire) ; manifeste de release du Store (chemins triés, tailles, digests, provenance) ; `core_compatibility` déclarée.
- **Tests :** cas d'ajout compatible, correction éditoriale, règle normative incompatible, runtime/OS inconnu, digest divergent, ID dupliqué, vue/Registry incohérent.
- **Acceptation :** declared/documentary/functional séparés ; versions inconnues=`NOT VERIFIED` ; non re-testé après impact normatif=`STALE`/`PENDING` ; conflit=`BLOCKED` ; aucune résolution implicite.
- **Sécurité/gouvernance :** règle de version normative et seuil de preuve approuvés par le propriétaire, non auto-décidés par un adapter ; toute correction exige une release autorisée et un recalcul.

#### 2.3 Définir le registre de propagation
- **Objectif :** tracer chaque changement normatif et les adapters concernés.
- **Composants :** Registry, Normalization, Harness.
- **Dépendances :** 2.2 et 4.1 (contrat Harness).
- **Livrables :** événement append-only (source/version/digest, composants, adapters, état, revue, résultats, blocage).
- **Tests :** transition pending→propagated ou blocked, conservation d'historique.
- **Acceptation :** pas d'écrasement silencieux ; capacité touchée non revendiquée courante tant que preuve manquante.
- **Sécurité/gouvernance :** qualification normative par autorité habilitée ; écriture Registry explicitement autorisée.

### Phase 3 — Contrat commun des Adapter Renderers

#### 3.1 Adopter la spécification de Renderer et manifest
- **Objectif :** fixer un contrat identique pour tous les runtimes distincts.
- **Composants :** Adapter Renderers + Registry + Normalization.
- **Dépendances :** 1.2, 2.2.
- **Livrables :** manifest et mapping par agents/skills/rules/templates/outils/permissions, mécanisme unique, lifecycle.
- **Tests :** validation du schema et inspection de référence/digest ; aucune double charge selon test conceptuel.
- **Acceptation :** contraintes/statuts/preuves/limites déclarés ; aucun contenu normatif recopié ; runtime différent exigé pour nouvel adapter.
- **Sécurité/gouvernance :** compensations de restrictions demandent approbation préalable.

#### 3.2 Définir les procédures d'installation/rollback propres à runtime
- **Objectif :** prévenir changements persistants involontaires et permettre retour fiable.
- **Composants :** Renderer cible.
- **Dépendances :** 3.1 et identification runtime phase 5.
- **Livrables :** plan d'installation, désactivation, rollback, contrôle post-opération par runtime.
- **Tests :** après autorisation future, état avant/après, absence de résidu/duplication.
- **Acceptation :** opérations idempotentes/rollback compréhensibles, permissions minimales, effets connus.
- **Sécurité/gouvernance :** aucune installation dans ce dossier ; approbation d'action et périmètre distincts.

### Phase 4 — Conformance Harness

#### 4.1 Finaliser les 12 contrôles communs et six refus
- **Objectif :** transformer `ECC-ADAPTER-CONTRACT.md` en protocole de contrôle stable.
- **Composants :** Conformance Harness, Contract, Registry.
- **Dépendances :** 2.2, 3.1.
- **Livrables :** IDs, préconditions, steps, expected results, preuve/niveau, périmètre safe.
- **Tests :** contrôle de numérotation/couverture ; run documentaire sur manifest de fixture seulement.
- **Acceptation :** inclut propriétaire, permissions, modifications hors ticket, Git, scans, Finding, DEC-05, T23-B, §11, labels, rapport et UNSUPPORTED ; six refus distincts.
- **Sécurité/gouvernance :** aucun test root réel ni cible réseau; utilisation d'inputs synthétiques/mocks; pas de permission implicite de test.

#### 4.2 Définir et valider format de résultat
- **Objectif :** obtenir un résultat reproductible, lié à un tuple OS/runtime/releases et consultable.
- **Composants :** Harness + Registry.
- **Dépendances :** 4.1, 2.1.
- **Livrables :** run record + exemple `NOT PERFORMED` et résultat documentaire ; champs `core_release_id`, `adapter_release_id`, OS/version, runtime/version, interface, périmètre de capacité, contexte de permissions, `evidence_ref`.
- **Tests :** complétude des champs, cohérence du tuple, version/date/preuve, conservation append-only.
- **Acceptation :** `PASS/FAIL/NOT PERFORMED`, mode `DOCUMENTARY`/`FUNCTIONAL`, tuple complet, limitations ; un run ne vaut que pour son tuple ; aucune acceptation propriétaire automatique.
- **Sécurité/gouvernance :** pas de commit/push ou changement configuration par Harness.

### Phase 5 — Découverte de runtimes et déduplication

#### 5.1 Vérifier Copilot CLI vs Copilot IDE
- **Objectif :** établir s'ils partagent le mécanisme de chargement, d'agent, de permissions et d'outils.
- **Composants :** inventaire, Registry, Renderer(s) futur(s).
- **Dépendances :** autorisation propriétaire de découverte et ressources officielles/instances disponibles.
- **Livrables :** fiche factuelle comparée avec version/commandes/sources ou `NOT VERIFIED`.
- **Tests :** aucune intégration ECC ; lecture seule et vérification de capacité seulement.
- **Acceptation :** un adapter commun si mécanisme identique démontré ; deux si différence pertinente documentée ; sinon `NOT TESTED`.
- **Sécurité/gouvernance :** ne pas installer extension ou modifier settings.

#### 5.2 Vérifier Freebuff
- **Objectif :** déterminer nature exacte, runtime, mécanismes et permissions accessibles.
- **Composants :** inventaire / Renderer.
- **Dépendances :** 5.1 et accès autorisé aux sources/instances.
- **Livrables :** faits et inconnues ; recommandation aucun adapter/runtime établi si non exposé.
- **Tests :** lecture seule ; ne pas généraliser une livraison d'agent à un runtime particulier.
- **Acceptation :** identifie runtime distinct ou reste `NOT VERIFIED` sans adapter.
- **Sécurité/gouvernance :** aucun accès à secrets ou configuration privée.

#### 5.3 Vérifier Antigravity
- **Objectif :** établir si l'interface de revue utilise un runtime distinct et quelles capacités sont documentées.
- **Composants :** inventaire / Renderer.
- **Dépendances :** autorisation propriétaire, documentation accessible.
- **Livrables :** fiche similaire à 5.2.
- **Tests :** lecture seule ; aucun verdict produit tiré du nom d'outil.
- **Acceptation :** runtime distinct avec preuve ou `NOT VERIFIED` ; pas d'adapter présumé.
- **Sécurité/gouvernance :** aucune configuration installée ou modifiée.

#### 5.4 Confirmer les runtimes OpenCode, Kiro et Claude Code dans le périmètre cible
- **Objectif :** valider versions et mécanismes nécessaires à un mapping futur.
- **Composants :** Registry, Renderer.
- **Dépendances :** autorisation propriétaire et 0.2.
- **Livrables :** inventaire de versions, interfaces et OS supportés.
- **Tests :** documentaires/lecture seule d'abord ; essais ECC uniquement après autre autorisation.
- **Acceptation :** distinguer l'inspection d'un clone ECC upstream de la preuve d'exécution de l'adapter SentinelX ; OS non exercé=`NOT TESTED`.
- **Sécurité/gouvernance :** pas de hook/plugin exécuté sans approbation et revue.

#### 5.5 Fixer le périmètre OS/runtime initial
- **Objectif :** limiter la première implémentation aux runtimes/OS explicitement choisis par le propriétaire, sans revendiquer une couverture universelle.
- **Composants :** gouvernance, Registry, Harness.
- **Dépendances :** 5.1–5.4, décision propriétaire.
- **Livrables :** liste des tuples `runtime/version + OS/version + architecture` retenus pour la première phase ; profils OS autorisés ; mention explicite des plateformes hors périmètre.
- **Tests :** revue de cohérence du périmètre ; aucun test multi-OS non autorisé.
- **Acceptation :** chaque tuple retenu a un profil de vérification ; chaque plateforme non retenue reste `NOT TESTED` et n'est pas déclarée compatible ; les profils n'augmentent pas les 12 contrôles/6 refus.
- **Sécurité/gouvernance :** l'absence de support d'un OS n'est pas un défaut caché ; elle est documentée et ne peut être comblée par analogie.

### Phase 6 — Adapter Renderers un par un (tous non commencés)

Pour chaque runtime établi :

1. **Objectif :** créer un seul Renderer pour le runtime visé.
2. **Composants concernés :** Core IDs/descriptors, Registry, Renderer, Harness.
3. **Dépendances :** phases 0–5 pertinentes approuvées ; références Core et versions fixées ; contrat/Harness approuvés.
4. **Livrables :** manifest, mappings, formats dérivés si nécessaires, procédures activation/rollback, preuves/résultats.
5. **Tests nécessaires :** 12 contrôles + six refus sur chaque tuple OS/runtime autorisé ; tests chargement unique ; références/digests ; cas de runtime/version/OS incompatible ; compensation approuvée si applicable ; désactivation/rollback testés.
6. **Critères d'acceptation :** capacité déclarée par portée et tuple ; `FULL` seulement si tous les contrôles/refus applicables passent avec exécution réelle sur l'OS/runtime déclarés, preuves conservées, aucun contrôle obligatoire `NOT TESTED`, revue indépendante ; compensation réduisant une garantie ⇒ au plus `PARTIAL` ; `UNSUPPORTED` avec refus explicite si absence vérifiée ; `NOT TESTED` sinon ; aucun contenu/règle divergent ; décision d'acceptation propriétaire distincte.
7. **Sécurité/gouvernance :** approbation explicite pour fichiers, installation, tests, permissions et chaque opération sensible ; gate d'activation fail-closed (tuple, intégrité, contrat, Harness, compensations, revue, autorisation limitée, enregistrement) avant toute activation ; aucune action réseau spontanée ; aucune opération Git administrative non autorisée.

Ordre candidat à décider : OpenCode → Copilot CLI/IDE selon résultat 5.1 → Kiro → Claude Code (position à arbitrer) → Freebuff/Antigravity uniquement si runtime distinct démontré → autres. Ceci n'impose ni nombre final d'adapters, ni date, ni autorisation.

### Phase 7 — Propagation, maintenance et révision

#### 7.1 Propager les changements normatifs
- **Objectif :** garder tous les adapters concernés alignés à chaque règle source modifiée.
- **Composants :** Store, Normalization, Registry, Renderers, Harness.
- **Dépendances :** phases 1–6 acceptées, règle de versionnement approuvée.
- **Livrables :** événement Registry, changement Renderer autorisé, revue et tests, nouvel état courant ou blocage.
- **Tests :** exercice de modification de fixture; vérifier invalidation et visibilité sans pousser un changement normatif réel.
- **Acceptation :** adapter touché stale/pending jusqu'à preuve; anciens résultats non supprimés; compatibilité déclarée séparée de fonctionnelle.
- **Sécurité/gouvernance :** propriétaire autorise le changement normatif, son périmètre et l'acceptation.

#### 7.2 Vérifier la légèreté/coût d'opération
- **Objectif :** s'assurer que Registry/Harness n'imposent pas de ressources disproportionnées.
- **Composants :** Registry, Harness.
- **Dépendances :** prototype futur autorisé / volume observé.
- **Livrables :** mesures de taille, temps, fréquence d'usage, espace et maintenance.
- **Tests :** mesure sur poste réel 8 Go / HDD/SSD, pas de benchmark inventé.
- **Acceptation :** fichiers déclaratifs restent maintenables ; DB/service envisagé uniquement si les mesures prouvent un besoin et que le propriétaire l'approuve.
- **Sécurité/gouvernance :** aucune installation ou service résident dans la présente mission.

## 3. Critères de readiness d'un Renderer (futur)

Un Renderer ne peut être proposé à acceptation que si :
1. runtime distinct prouvé et tuple runtime/version + OS/version + interface documenté ;
2. source Store et release Core résolues, digests consignés ;
3. manifest complet, plage/état/limites, release IDs et unique loading mechanism décrits ;
4. Registry indique une relation compatible pour le tuple et aucune propagation normative bloquante ;
5. 12 contrôles et six scénarios de refus ont un résultat par mode et tuple, les NOT PERFORMED justifiés ; l'applicabilité suit le profil du contrat §7.1 (obligatoire par défaut ; exception `N/A` seulement sur critère objectif, preuve et revue indépendante, plus approbation propriétaire si une garantie est réduite) ; aucun contrôle obligatoire `NOT TESTED` ni `N/A` non établi pour une revendication `FULL` ;
6. preuves ne sont pas uniquement auto-déclarées par l'implémenteur ; contre-revue indépendante ; promotion documentaire → fonctionnelle tracée ;
7. gate d'activation fail-closed passée ; activation/rollback autorisés et testés pour toute installation ;
8. limitations et compensations documentées, compensations propriétaire approuvées ; garantie réduite ⇒ au plus `PARTIAL` ;
9. le propriétaire autorise explicitement le tuple et les capacités. Le Harness et le reviewer ne le font pas.

Aucun Renderer ne satisfait ces critères aujourd'hui par le seul fait que le dossier le décrit.

## 4. Dépendances synthétiques

```text
0.1 Approval Candidate 2 ────────────────┐
0.2 Workspace Git safety ────────────────┤
1.1 Core scope/source ─> 1.2 metadata ─> 1.3 normalization plan
                                   │
2.1 Registry representation ─> 2.2 versions ─> 2.3 propagation
                                   │             │
3.1 Renderer contract <───────────┘             │
3.2 lifecycle/runtime safety                     │
4.1 Harness 12+6 ─> 4.2 result records <────────┘
5.1–5.4 runtime discovery ──────────────────────┤
                                                ▼
                     phase 6: one authorized Renderer at a time
                                                ▼
                     phase 7: propagation & measured maintenance
```

Un runtime peut être découvert en parallèle d'une conception générale si la gouvernance le permet, mais aucune découverte ne remplace les prérequis de son Renderer. Aucun adapter n'est dépendance d'un autre par simple choix de séquence ; un ordre séquentiel est organisationnel, pas un contrat technique.

## 5. Limites et arbitrages restants

- Approbation Candidate 2 distincte de toute autorisation d'implémenter ; aucun Renderer n'est activable sans gate technique, preuves fonctionnelles et autorisation propriétaire.
- Format Registry proposé (TOML + JSONL sous `registry/`) et schéma minimal spécifiés mais non implémentés ; forme définitive, migrations et propriétaire de maintenance à confirmer en Phase 2.
- Version initiale et sémantique fine des versions Core/adapter/composant ; la release identity proposée doit être approuvée.
- Modalités de revue indépendante et éventuelle durée de validité calendaire d'un résultat ; l'invalidation par changement de tuple reste obligatoire.
- Périmètre OS/runtime initial : choix propriétaire non encore exprimé ; Windows et tout OS non exercé restent `NOT TESTED`.
- Détail de compatibilité Copilot CLI/IDE et runtimes Kiro/Claude/OpenCode ciblés.
- Runtimes Freebuff/Antigravity : inconnus ; pas d'adapter jusqu'à preuve.
- Nombre final d'adapters et position de Claude Code.
- Stratégie concrète d'approbation et application de restrictions quand runtime ne les gère pas ; aucune compensation n'est approuvée par ce document.
- Emplacement Git sûr pour ECC avant toute opération mutatrice.
- La roadmap ne modifie et ne rouvre pas la spécification distincte OpenCode Automations.

Modèle de rédaction initial Kiro, harmonisé DeepSeek ; contre-revue Copilot demandée mais non encore effectuée. Aucune implémentation ou validation fonctionnelle de Renderer n'est déclarée.
