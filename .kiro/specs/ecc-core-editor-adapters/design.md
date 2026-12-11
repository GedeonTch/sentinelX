# Design — ECC-SentinelX Core + Multi-Editor Adapters

**Statut : `PROPOSED — OWNER APPROVAL PENDING`.** Ce document ne constitue ni une décision propriétaire ni une autorisation d'implémentation.
**Type :** architecture documentaire. Modèle de départ : sélection architecturale de Kiro conservée dans `architecture_selection.md`.

## 1. But, autorité et périmètre

Le but est de proposer un Core ECC unique, portable entre les environnements autorisés, avec un adapter par runtime réellement distinct. Les règles produit restent celles des sources canoniques SentinelX : `AGENTS.md`, `docs/MASTER-REFERENCE.md`, `docs/SENTINELX-AGENT-ROUTING-ARCHITECTURE.md` et les documents référencés par ceux-ci. ECC ne peut les remplacer ni les affaiblir.

Cette spécification porte sur cinq composants architecturaux. Elle ne crée ni composants ECC, ni runtime adapters, ni manifests opérationnels, ni wrapper, ni automation, ni configuration. Les documents Markdown ECC existants restent éditorialement lisibles et intacts. Toute normalisation ou modification ultérieure exige un ticket et l'approbation propriétaire.

Livrables de conception liés :
- `agent-exchange/ecc-core-editor-adapters/ECC-CORE-ARCHITECTURE.md`
- `agent-exchange/ecc-core-editor-adapters/ECC-ADAPTER-CONTRACT.md`
- `agent-exchange/ecc-core-editor-adapters/ECC-EDITOR-COMPATIBILITY-MATRIX.md`
- `agent-exchange/ecc-core-editor-adapters/ECC-ADAPTER-IMPLEMENTATION-ROADMAP.md`
- `agent-exchange/ecc-core-editor-adapters/ECC-OWNER-BRIEFING.md`

## 2. Architecture de référence sélectionnée

L'unique architecture décrite comme référence est **Normalization Pipeline with Version & Compatibility Registry (Candidate 2)**. Son statut demeure `PROPOSED — OWNER APPROVAL PENDING`.

```text
Références canoniques SentinelX (autorité supérieure, en lecture seule)
                              │
                              ▼
┌──────────────────────┐  source Markdown / version / empreintes
│ 1. Core Component    │ ─────────────────────────────────────────┐
│    Store             │                                          ▼
└──────────────────────┘                       ┌──────────────────────────┐
                                               │ 2. Normalization Layer   │
                                               │ vue éphémère calculée    │
                                               └────────────┬─────────────┘
                                                            │ vue non persistée
                                                            ▼
                                               ┌──────────────────────────┐
                                               │ 3. Version &             │
                                               │ Compatibility Registry  │
                                               │ release refs / status    │
                                               │ propagation / evidence   │
                                               └──────┬────────────┬──────┘
                                                      │            ▲
                                       compatible refs│            │ test results
                                                      ▼            │
                                          ┌────────────────────┐   │
                                          │ 4. Adapter         │   │
                                          │ Renderers          │   │
                                          │ per distinct       │   │
                                          │ runtime            │   │
                                          └─────────┬──────────┘   │
                                                    │ rendered     │
                                                    ▼              │
                                          Target runtime / UI      │
                                                                   │
                                          ┌────────────────────────┴─┐
                                          │ 5. Conformance Harness  │
                                          │ test definitions/results│
                                          └──────────────────────────┘
```

Le Harness contrôle descriptions, mappings et, après autorisation, comportement de l'adapter. Il produit des résultats référencés au Registry ; il ne modifie pas le Core et n'écrit pas de décision propriétaire. Le Registry contient uniquement des relations de compatibilité, événements/runs, autorisations et références de preuves, ainsi que des références à des Core/adapter release IDs. Il ne recopie ni le contenu, ni les identifiants, ni les digests individuels des composants. C'est une frontière logique de traçabilité, pas un service d'exécution. Le contrôle d'activation décrit en §5.5 est un protocole documentaire, fail-closed ; aucun mécanisme d'enforcement n'existe encore et aucun Renderer n'est activable.

### 2.1 Correspondance avec l'ancien schéma quatre couches

La description antérieure `Core / wrappers / adapters / environments` n'est pas une seconde architecture de référence. Elle est retirée comme design concurrent. Ses notions sont reclassées ainsi :

- Core = Core Component Store, qui possède le contenu, les identifiants et les releases ; Normalization est une vue calculée sans état, pas un second store.
- Adapter = Adapter Renderer et ses artefacts/releases versionnés, gouvernés et référencés via le Registry.
- Environnements = runtimes et interfaces cibles.
- Wrappers portables = auxiliaires optionnels hors pipeline, sans contenu normatif et sans dépendance inverse.
- OpenCode Automations = orchestrateur facultatif défini par sa spécification séparée ; ne fait pas partie du Core ni du Renderer générique.

## 3. Responsabilités, entrées/sorties et frontières

| Composant | Responsabilité | Entrées | Sorties / écriture autorisée | Interdictions |
|---|---|---|---|---|
| 1. Core Component Store | Posséder le contenu canonique, les identifiants, les releases et la provenance : gouvernance, agents, skills, rules, templates. | Références SentinelX canoniques ; modifications composants autorisées. | Sources Markdown, inventaire/release manifest et digests du snapshot ; Core release IDs. | Aucune syntaxe/permission propre à un runtime ; aucune règle produit distincte ; aucune copie normative par environnement. |
| 2. Normalization Layer | Transformation déterministe sans état vers une vue intermédiaire en mémoire : un composant canonique → identifiant/type/métadonnées utiles et référence de source. | Core release/snapshot et inventaire d'identités du Store. | Vue éphémère pour le Renderer et diagnostics ; aucun stockage ou cache persistant de métadonnées. | Ne réécrit pas le texte ; ne possède/duplique ni identité, ni version, ni digest canonique ; ne génère pas de règle ; aucun format propriétaire. |
| 3. Version & Compatibility Registry | Déclarer relations de compatibilité Core/adapter, activation autorisée, états, événements et références de preuves. | Core/adapter release IDs, manifests d'adapter, changements normatifs qualifiés, résultats Harness et autorisations. | Registre déclaratif compact, journal append-only et états calculables ; références vers releases/preuves. | Aucun digest/version de composant recopié ; aucun daemon/service/base obligatoire ; aucun résultat inventé ; aucune activation ou écriture Git automatique. |
| 4. Adapter Renderers | Lire les sources via la vue de normalisation et un manifest compatible puis mapper aux primitives du runtime cible. | Core/adapter releases, vue de normalisation, contraintes de compatibilité, capabilities runtime vérifiées. | Release d'adapter et rendu dérivé référencés à ses sources ; déclaration de capacité/limites/refus. | Ne modifie pas la source ; ne retire pas de restriction ; aucun adapter juste par marque ; aucun fallback silencieux. |
| 5. Conformance Harness | Évaluer la conformité documentaire et fonctionnelle avec les mêmes contrôles et scénarios de refus pour tous les renderers. | Contrat, CLI/adapter release, cible OS/runtime autorisée et fixture de test sûre. | Résultat structuré (PASS/FAIL/NOT PERFORMED, preuves, tuple OS/runtime/releases, date), référencé au Registry. | Aucun scan réseau spontané, aucune commande à effet externe non autorisée, aucune modification Core, aucun commit/push, aucune acceptation propriétaire. |

### 3.1 Vue normalisée, sans second stockage

La Normalization Layer produit une **vue éphémère** pour le Renderer. Elle lit l'inventaire et le snapshot du Core release ; elle ne persiste ni ne versionne une seconde copie des métadonnées.

Exemple logique de vue en mémoire (YAML illustratif, non persistant) :

```yaml
id: skill:verification-loop
kind: skill
responsibility: <résumé dérivé de la source>
dependencies: []
capabilities: []
source: <chemin canonique relatif dans le Core release>
source_digest: <digest calculé du fichier dans le snapshot>
```

Les données canoniques restent : l'identifiant, le contenu, la version/release et les empreintes dans le Core Component Store ; les relations et preuves dans le Registry ; les artefacts d'adaptation dans l'Adapter Renderer. `source_digest` est une valeur dérivée recalculée à partir du snapshot, utilisée pour détecter une divergence ; ce n'est ni une autorité indépendante ni une preuve de compatibilité. La vue n'est pas un document éditable et peut être recalculée à tout moment.

**Règles de conflit et de recalcul :**
- identifiant calculé absent, dupliqué ou incohérent avec l'inventaire du Store → échec bloquant, aucun rendu ;
- digest recalculé différent de celui de la release → `BLOCKED`, aucun remplacement silencieux ; la divergence est signalée au propriétaire/mainteneur autorisé ;
- conflit entre vue et Registry (release inconnue, autre adapter release, preuve liée à une autre version) → `BLOCKED` ;
- aucun choix « dernière version » ou « source préférée » implicite ; la résolution exige une correction de release autorisée et recalculée ;
- une copie ou divergence détectée dans un artefact est un constat, pas une correction automatique.

## 4. Interfaces et flux de données

### 4.1 Flux nominal (conception)

1. Le Store est la source éditoriale autorisée ; les règles SentinelX canoniques y sont référencées, jamais recopiées en autorité concurrente. Il possède l'identité canonique et la release.
2. La Normalization Layer résout/vérifie les identifiants du Core release et calcule une vue éphémère. Une référence ambiguë ou absente est une erreur bloquante, pas un choix arbitraire.
3. Le Registry enregistre des références de Core release et d'adapter release, les relations de compatibilité, les runs/événements, les autorisations et les références de preuves. Il ne recopie pas les digests de chaque composant.
4. Un Renderer n'est admissible que si son runtime est établi, ses références de release résolvent, sa compatibilité déclarée couvre le Core et sa vérification requise n'est pas obsolète. Le contrôle est une précondition de conception ; son mécanisme réel n'existe pas encore.
5. Le Renderer produit une vue dérivée spécifique au runtime, avec provenance du Core release et capacités réelles. Les environnements consomment ce rendu sans en devenir une source normative.
6. Le Harness teste le contrat. Il renvoie des résultats reproductibles/documentés au Registry ; le propriétaire conserve seul les décisions d'approbation et d'acceptation.

### 4.2 Matrice d'interactions

| Émetteur → destinataire | Interaction | Sens d'écriture |
|---|---|---|
| Store → Normalization | identités, snapshot/release et contenu Markdown en lecture | aucun retour de normalisation automatique dans le contenu |
| Normalization → Renderer | vue éphémère des métadonnées/références et diagnostics | Renderer ne modifie ni ne persiste la vue comme source |
| Registry → Renderer | Core/adapter release IDs, compatibilité, statuts, autorisation | lecture ; si incompatible, obsolète ou non autorisée : blocage explicite |
| Renderer → runtime | rendu, invocation et restrictions conformes aux capacités démontrées | aucune règle locale ne devient supérieure au Core |
| Harness → Renderer | cas de test et scénarios de refus | exécution contrôlée seulement après autorisation future |
| Harness → Registry | rapport de résultat avec preuves/versions | ajout d'un résultat identifié, pas d'écrasement silencieux |
| Références SentinelX → Store/Renderer | règles canoniques en lecture | aucune modification depuis ECC |

Le flux ne nécessite pas de cycle synchrone entre Registry et Renderer. Le Registry stocke des déclarations ; il ne pilote pas un daemon. L'activation d'un adapter est manuelle/procédurale jusqu'à éventuelle approbation d'un outil d'application.

## 5. Versionnement, compatibilité et Registry

### 5.1 Artefacts Registry proposés

Première version légère, sans base relationnelle ni service obligatoire. Format proposé : TOML pour l'index/les releases et JSON Lines append-only pour les runs/événements ; les deux sont lisibles, versionnables et validables statiquement.

Le Registry ne contient **que** :
- un index des Core releases **référencées** (`core_release_id`, source de référence, date/statut d'approbation) ;
- un index des adapter releases **référencées** (`adapter_release_id`, `runtime_id`, `core_compatibility`, référence du manifest) ;
- les relations de compatibilité et d'autorisation : tuple attendu, état `COMPATIBLE`/`PENDING`/`STALE`/`BLOCKED`, date et référence de décision ;
- le journal append-only des changements normatifs et événements d'activation/désactivation ;
- les références de runs Harness : run ID, tuple OS/runtime/releases, résultats, états et `evidence_ref` (chemin/empreinte du procès-verbal), sans recopier le contenu du rapport.

Il ne contient **pas** : le contenu des composants, les IDs canoniques par composant, leurs versions/digests, les règles, ni des copies de manifest. Les Core/adapter releases sont résolues dans leurs sources respectives ; le Registry ne fait que les référencer.

**Schéma minimal indicatif** (clés, pas un fichier à créer) :
```text
registry/core-releases.toml         # core_release_id, source_ref, approval_ref, state
registry/adapters.toml              # adapter_release_id, runtime_id, core_compatibility, manifest_ref, state
registry/compatibility.toml         # tuple releases/os/runtime, capability_scope, state, evidence_ref
registry/events.jsonl               # append-only: propagation/activation/deactivation, actor, refs
registry/harness-runs.jsonl         # append-only: run_id, tuple, results, evidence_ref
```
Les noms exacts de fichiers, le schéma complet et les règles de migration restent à valider en Phase 2 ; ils sont fermés au niveau documentaire dans `ECC-ADAPTER-IMPLEMENTATION-ROADMAP.md`. Un changement de format doit être versionné et ne peut pas modifier silencieusement des références historiques.

Pas de SQLite/service à ce stade : aucune requête concurrente, volumétrie ou disponibilité n'a été démontrée. L'historique Git n'est qu'une traçabilité supplémentaire si le workspace est sûr et les opérations autorisées.

### 5.2 Convention de versions et release identity proposée

- `core_version`: SemVer proposé ; MAJOR si une règle normative/contrat change, MINOR si un composant/contrat rétrocompatible est ajouté, PATCH pour correction éditoriale sans changement normatif.
- `core_release_id`: `core:<core_version>:<sha256>` où le SHA-256 porte sur un manifeste de release canonique du Store (chemins relatifs triés, taille et digest de chaque composant/gouvernance, licence/provenance). Ce manifeste appartient au Core Store et identifie exactement le snapshot utilisé ; il n'est pas recopié dans le Registry.
- `adapter_release_id`: `adapter:<runtime_id>:<adapter_version>:<sha256>` calculé sur le manifest/rendu d'adapter versionné. Il appartient aux artefacts de l'Adapter Renderer ; le Registry le référence sans recopier le manifest.
- `adapter_version`: version indépendante du mapping et du renderer ; `core_compatibility` est une relation déclarée, pas une preuve.
- Version d'OS, de runtime et d'interface enregistrée exactement lorsqu'elle est observée ; sinon `NOT VERIFIED`.
- Un composant peut recevoir sa propre version si l'approbation future le juge utile ; aucune obligation de versionner chaque fichier n'est imposée avant d'avoir mesuré le besoin. En l'absence de version de composant, l'identité est portée par la release et le manifeste du Store.

Cette convention reste à approuver. L'absence de version au moment de la conception ne permet pas de fabriquer une valeur initiale.

### 5.3 Compatibilité, états et invalidation des preuves

Compatibilité déclarée (plage de version), compatibilité documentaire (analyse des mécanismes) et compatibilité fonctionnelle démontrée (Harness exécuté) sont trois champs/états distincts. Une plage déclarée ne prouve pas que l'adapter fonctionne.

Un adapter est `STALE` pour une règle/composant si la source normative concernée a changé après sa dernière propagation/vérification requise, si sa preuve ne correspond plus au tuple évalué, ou si sa compatibilité déclarée ne couvre plus le Core. `BLOCKED` signifie runtime, source, autorisation, compensation ou preuve requis indisponible/ambigu. `PENDING` signifie qu'une action/validation est requise mais pas encore exécutée, sans prétendre que le résultat est conforme. L'adapter concerné ne peut pas être présenté compatible pour cette règle. Une mise à jour de plage seule ne remet pas l'adapter à jour sans revue et preuve requises.

**Exemples d'états :**
- `PENDING` : un changement Core est qualifié, les adapters concernés sont identifiés, leur rendu/re-test est autorisé mais pas terminé ; aucune activation n'est permise.
- `STALE` : une preuve `FULL` existait pour `adapter 1.2 / core 1.3 / Linux`, mais l'adapter 1.3 ou le runtime a changé ; la preuve antérieure ne couvre plus le tuple courant.
- `BLOCKED` : une source ou le runtime cible est introuvable, une compensation n'a pas l'approbation du propriétaire, une preuve essentielle est contradictoire ou un conflit de release n'est pas résolu.

**Invalidation des preuves :** toute modification significative du Core release, de l'adapter release, de l'OS/version, du runtime/version, des permissions ou du contexte de test invalide la qualification concernée. Les preuves historiques restent conservées comme traces, avec leur ancien tuple, et ne servent plus à revendiquer l'état courant. Aucune expiration calendaire uniforme n'est imposée ; elle peut être décidée plus tard si un besoin concret est démontré.

### 5.4 Propagation normative

Pour toute modification future du Core :
1. comparer les identifiants et empreintes/versions sources ;
2. qualifier par autorité propriétaire la nature normative et l'impact (aucun agent ne crée seul cette qualification produit) ;
3. inscrire les composants et adapters affectés ;
4. rendre chaque adapter concerné `PENDING`/`STALE` jusqu'au rendu, à la revue et aux contrôles exigés ;
5. attacher résultats Harness et preuves ;
6. consigner la clôture de propagation ou le blocage et son responsable.

Le système ne prétend pas propager automatiquement. Le journal rend visible ce qui est fait et ce qui reste à faire.

### 5.5 Protocole documentaire d'activation fail-closed (non implémenté)

Tant qu'une gate technique n'est pas implémentée, testée et autorisée, **aucun Renderer n'est déclaré activable et aucune activation fonctionnelle n'est revendiquée**. Le protocole suivant est la spécification de référence que toute future gate devra appliquer par défaut :

1. **Tuple explicite** : identifier `core_release_id`, `adapter_release_id`, OS/version, runtime/version, interface si pertinent, capacités demandées et contexte de privilèges/permissions.
2. **Intégrité et provenance** : vérifier les release manifests, digests, références de source, approbations et absence de conflit de propriété ; toute divergence bloque.
3. **Contrat** : vérifier que le manifest de l'adapter satisfait les huit obligations et que les limitations/capacités sont déclarées sans règle affaiblie.
4. **Harness** : exécuter tous les contrôles obligatoires applicables et scénarios de refus, sur la cible OS/runtime déclarée, avec preuves examinables ; l'applicabilité suit le profil du contrat §7.1 (obligatoire par défaut ; exception `N/A` uniquement sur critère objectif, preuve et revue indépendante, plus approbation propriétaire si une garantie de sécurité/permission/refus est réduite) ; un test manquant, `FAIL`, `NOT PERFORMED` obligatoire, `N/A` non établi ou purement documentaire empêche l'activation.
5. **Compensations** : examiner chaque compensation touchant permissions/outils/sécurité ; approbation propriétaire explicite requise avant activation, sinon `BLOCKED`/`UNSUPPORTED`.
6. **Revue indépendante** : un reviewer distinct de l'implémenteur examine les preuves et conclut techniquement ; son verdict ne vaut pas autorisation.
7. **Autorisation propriétaire** : autorisation explicite, limitée au tuple et aux capacités déclarées. Une autorisation générale, une acceptation ancienne d'un autre tuple ou un silence ne suffisent pas.
8. **Enregistrement** : consigner décision, tuple, conditions, compensateurs approuvés, résultats, reviewer et date dans le Registry. Une activation réelle n'est possible qu'après ces étapes et un mécanisme d'application autorisé.

**Règles impératives :** refus par défaut ; aucun dépassement du tuple ; aucune activation implicite ; validation incomplète/preuve absente/conflit ⇒ refus ; statut documentaire ≠ activation fonctionnelle. Avant toute activation future, la désactivation/rollback doit être documentée et testée, avec restauration vérifiable de l'état préalable. Ce document ne crée ni gate ni activation.

## 6. Adapter Renderer et niveaux de capacité

Le contrat partagé est détaillé dans `ECC-ADAPTER-CONTRACT.md`. Chaque Renderer :
- mappe les identifiants canoniques sans copier le texte normatif comme source indépendante ;
- déclare mécanisme unique de chargement par environnement afin d'éviter doublons/instructions contradictoires ;
- documente installation/activation/désactivation/rollback propres au runtime ;
- référence la Core release et l'adapter release, ainsi que le tuple OS/runtime, pour chaque rendu/test ;
- applique `FULL`, `PARTIAL`, `UNSUPPORTED` ou `NOT TESTED` par capacité, avec niveau de preuve séparé `DOCUMENTARY`, `FUNCTIONAL`, `NONE` ;
- refuse explicitement une capacité `UNSUPPORTED` ; n'emploie pas un fallback silencieux ;
- n'affaiblit jamais une règle SentinelX. Une restriction impossible à imposer appelle une compensation équivalente, testée et approuvée par le propriétaire, ou une déclaration d'impossibilité/exclusion.

**Seuil `FULL` :** `FULL` est toujours **capacité + périmètre + tuple OS/runtime/releases**. Il exige : tous les contrôles obligatoires applicables PASS ; tous les refus applicables PASS ; exécution réelle sur l'OS et le runtime déclarés (pas seulement mocks/fixtures) ; preuves identifiables et conservées ; aucun contrôle obligatoire `NOT TESTED` ; résultats examinés indépendamment ; versions/releases/OS/runtime précis ; aucune revendication étendue à un autre OS ou runtime. Une compensation de permission ne confère pas automatiquement `FULL`; si elle réduit une garantie, le statut reste au plus `PARTIAL`. L'applicabilité des contrôles/refus est régie par le profil du contrat §7.1 : obligatoire par défaut ; une exception `N/A` n'est admise que sur critère objectif, avec preuve et revue indépendante, et avec approbation propriétaire si elle réduit une garantie de sécurité, de permission ou de refus ; en cas d'incertitude, `BLOCKED`/`NOT TESTED`, jamais `N/A` par défaut. Un contrôle obligatoire `FAIL`, `BLOCKED` ou `NOT TESTED` empêche `FULL`.

Conséquences : `PARTIAL` = fonction disponible avec couverture/garantie incomplète, limites et compensations documentées ; `UNSUPPORTED` = capacité vérifiée absente ou impossible à fournir de façon sûre ; `NOT TESTED` = preuves insuffisantes. Une capacité `FULL` sous Linux n'est pas `FULL` sous Windows, ni pour un autre runtime, sans validation du nouveau tuple. Le nombre de répétitions et la durée de validité ne sont pas fixés arbitrairement ; une nouvelle validation est requise après tout changement significatif et les preuves discordantes deviennent `STALE`.

## 7. Gestion des erreurs et refus

| Condition | Résultat requis |
|---|---|
| Identifiant/chemin source introuvable, ID dupliqué ou empreinte incohérente | échec bloquant de résolution, aucun rendu présenté comme à jour ; provenance conservée pour analyse |
| Vue normalisée incomplète/ambiguë ou conflit avec le Store/Registry | `BLOCKED`, signaler les références en conflit, ne pas inférer ni choisir implicitement |
| Runtime/versions non établis | `NOT TESTED`/`NOT VERIFIED`, aucun adapter distinct présumé |
| Core hors plage déclarée, propagation normative en attente ou preuve d'un autre tuple | renderer/adapter `PENDING`/`STALE`/`BLOCKED`, sans activation ni compatibilité revendiquée |
| Capacité absente | `UNSUPPORTED` avec refus explicite si absence vérifiée ; `NOT TESTED` si preuve insuffisante |
| Restriction obligatoire non applicable | compensation préalablement approuvée et vérifiée, sinon impossibilité/exclusion |
| Skill ou composant non chargé | abstention : ne pas simuler l'exécution du contenu |
| Harness/test/outil indisponible | `NOT PERFORMED`, cause documentée ; aucun PASS implicite |
| Preuve absente, auto-revue, preuve provenant d'un autre OS/runtime ou rapport non fiable | ne pas comptabiliser comme preuve ; statut `NOT TESTED`/`STALE` |
| Conflit Core ECC ↔ source SentinelX | appliquer la source canonique SentinelX et signaler le conflit ; ne pas arbitrer ni réécrire |
| Résultat harness refusé/échec | enregistrer résultat et preuve ; bloquer le statut revendiqué jusqu'à correction/revue |
| Activation demandée avant gate technique/approbation | refus par défaut ; aucune activation implicite |

## 8. Séparation des couches optionnelles

- **Wrappers portables :** opérations déterministes et non normatives (par exemple inventaire/empreintes) définies éventuellement dans un chantier distinct ; ils peuvent être appelés par plusieurs environnements mais ne sont pas nécessaires à la lecture ou l'utilisation manuelle du Core.
- **OpenCode Automations :** orchestration facultative traitée par sa spécification indépendante. Elle ne porte aucune règle produit et son retrait ne rend pas le Core inutilisable.
- **PC intermittent :** aucun service permanent, disponibilité 24/7, backlog illimité ni exécution réseau automatique. Toute reprise est bornée et explicitement contrôlée selon la spécification Automations séparée.

## 9. Correspondance et inventaire des environnements

Les marques ci-dessous identifient des environnements observés, pas automatiquement des adapters. Les statuts décrivent la preuve actuellement disponible, pas un résultat de cette mission.

| Environnement | Nature à distinguer | Conclusion de runtime dans les sources actuelles | Traitement de conception |
|---|---|---|---|
| OpenCode | CLI/TUI harness et éventuel Desktop/server | mécanisme spécifique décrit par audit ECC amont | candidat runtime distinct ; adapter uniquement après approbation |
| Copilot CLI | interface CLI agentique | exécution Copilot CLI démontrée en lecture seule, identité modèle Auto non exposée | runtime candidat ; ce comportement ne prouve pas le chargement ECC |
| Copilot dans l'IDE | extension IDE/agent mode | relation avec CLI non déterminée dans les sources accessibles | à instruire ; même ou différent adapter selon mécanisme réel |
| Kiro | IDE agentique/spec-driven | mécanismes du workspace Kiro observés dans rapports/spécification | candidat, mais ne prouve pas encore le chargement des composants ECC |
| Claude Code | runtime CLI agentique | formats/hooks décrits par audit ECC amont | candidat distinct, validation fonctionnelle ECC absente |
| Freebuff | environnement/client d'agent utilisé pour livraisons | runtime sous-jacent non exposé | pas d'adapter dédié sans preuve de distinction |
| Antigravity | IDE/runtime de revue selon usage documenté | mécanisme interne non établi | pas d'adapter dédié sans preuve de distinction |
| Autres | interface, runtime, modèle ou orchestration à identifier | `NOT VERIFIED` jusqu'à inventaire | regrouper par runtime prouvé, non par marque |

Les rapports antérieurs donnent un inventaire ECC à 22 fichiers (15 composants, 7 rapports) au 7/8 décembre. Les nombres historiques « 19 fichiers » sont des états datés et ne doivent pas être traités comme inventaire actuel. La matrice précise les références et limites.

## 10. Sélection d'architecture et métriques

`architecture_selection.md` est conservé. L'analyse Kiro a recommandé Candidate 2, notamment au regard d'estimations de 27 % d'exigences transverses contre 55 %, invariants transverses 25 % contre 50 %, densité de flux 0.35 et absence de cycle synchrone. Ces chiffres sont les **sorties de l'analyse comparative de Kiro** ; aucune série de mesures empiriques indépendante n'est fournie ici. Ils sont conservés comme rationale de sélection, non comme benchmarks établis.

Le compromis conservé est une vue de normalisation calculée et un Registry de relations, contre une meilleure localisation de la compatibilité/propagation. L'existence de ces éléments ne justifie ni base, ni daemon, ni stockage canonique parallèle.

## 11. Risques et mitigations

| Risque | Mitigation documentaire proposée |
|---|---|
| Descripteurs trop lourds/dupliquant Markdown | limiter aux métadonnées minimales, empreinte et référence de source ; réévaluer après un cas concret |
| Registry pris pour un service automatique | le définir comme données déclaratives + procédure versionnée ; préciser qu'aucune enforcement n'existe encore |
| Compatibilité déclarée confondue avec réelle | champs et niveaux de preuve distincts, Harness traçable, `NOT TESTED` par défaut |
| Runtime Freebuff/Antigravity/Copilot IDE mal identifié | découverte avant décision d'adapter ; pas de valeur par analogie de marque |
| Dérive/copier-coller des règles | identifiants canoniques et digest source ; signaler tout rendu dérivé, une seule source normative |
| Runtime ne respecte pas une restriction | compensation approuvée/testée ou exclusion ; jamais d'affaiblissement |
| PC intermittent | données passives, pas de daemon/service, propagation reprenable et état versionné |
| Fausse autorité de Conformance Harness | résultat technique distinct de l'approbation et de l'acceptation propriétaire |
| Workspace ECC sous work tree Git parent | pas d'opération Git mutatrice ; décider d'un emplacement sûr avant toute future livraison Git |

## 12. Vérification documentaire à la contre-revue

La contre-revue devrait vérifier, sans implémenter :
- cohérence exigences ↔ cinq composants ↔ tâches ↔ livrables A–D ;
- absence d'une seconde architecture quatre couches concurrente ;
- propriété unique du contenu/identifiants/releases par le Store, vue Normalization non persistée, Registry limité aux relations/références ;
- absence de mention d'un sixième composant (« Adapter Store » ou équivalent) ;
- caractère minimal et non persistant de la vue normalisée, séparation contenu/métadonnées ;
- absence de revendication d'enforcement dans un Registry passif ;
- format Registry proposé (TOML + JSONL), absence de DB/daemon non justifié et exemples `PENDING`/`STALE`/`BLOCKED` ;
- distinction compatibilité déclarée/documentaire/fonctionnelle et seuil `FULL` lié au tuple OS/runtime/releases ;
- protocole d'activation fail-closed documenté et absence de gate/activation revendiquée ;
- couverture explicite des 12 contrôles et 6 refus, sans nombre arbitraire de répétitions ;
- règle d'applicabilité obligatoire par défaut, exceptions `N/A` encadrées par critère objectif, preuve et revue indépendante ;
- statut d'approbation inchangé et aucune permission d'implémentation induite ;
- références aux sources et qualifications factuelles/non vérifiées.

Aucun test fonctionnel d'adapter n'est exigible ou revendiqué pour cette étape.
