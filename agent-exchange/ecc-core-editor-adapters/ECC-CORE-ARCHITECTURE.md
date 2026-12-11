# ECC-CORE-ARCHITECTURE.md — Core ECC-SentinelX et pipeline d'adaptation

**Statut : `PROPOSED — OWNER APPROVAL PENDING`.** Architecture proposée, non approuvée ; aucune implémentation autorisée.
**Autorité supérieure :** règles canoniques SentinelX : `AGENTS.md`, `docs/MASTER-REFERENCE.md`, `docs/SENTINELX-AGENT-ROUTING-ARCHITECTURE.md` et leurs références pertinentes.
**Date de révision :** 2026-12-08.
**Modèle/rédacteur initial :** Kiro (spécification ; identité du modèle sous-jacent non certifiable). Harmonisation documentaire : DeepSeek, à soumettre à contre-revue Copilot.

## 1. Décision proposée et périmètre

L'architecture unique de référence est la proposition sélectionnée par l'analyse Kiro : **Normalization Pipeline with Version & Compatibility Registry (Candidate 2)**. Son statut reste exactement `PROPOSED — OWNER APPROVAL PENDING`.

Cette architecture prévoit cinq composants :

1. **Core Component Store** — contenu éditorial canonique Markdown.
2. **Normalization Layer** — vue déterministe, éphémère et sans état, calculée depuis le Core release.
3. **Version & Compatibility Registry** — déclarations de versions/compatibilité, propagation, obsolescence et preuves.
4. **Adapter Renderers** — mapping vers un runtime démontré distinct.
5. **Conformance Harness** — contrôles communs et scénarios de refus.

Ce document est une spécification et non un état d'implémentation. Aucun adapter n'est actuellement démontré comme chargeant les composants ECC. Les règles canoniques SentinelX gardent priorité et ne sont ni remplacées ni copiées comme autorité concurrente.

## 2. État de l'inventaire ECC

L'inventaire du workspace `~/sandbox/ECC-SentinelX` observé au 2026-12-08 contient 22 fichiers : **15 composants** (4 fichiers documentaires racine, 4 agents, 3 skills, 1 rule, 3 templates) et **7 rapports/contre-revues**. Les rapports documentent l'activité et les preuves ; ils ne sont pas des composants normatifs du Core. Le compte rendu final ECC rapporte aussi un état antérieur de 19 fichiers ; ce compte est daté, non l'inventaire courant.

Le chemin ECC se trouve dans un work tree Git parent (`/home/anonymous`), pas dans un dépôt Git autonome. Cette contrainte est un risque pour toute opération Git future ; aucun Git mutateur n'est autorisé dans cette mission.

Les composants existants paraissent principalement Markdown neutre, mais l'architecture ne déclare pas une neutralité absolue sans contrôle courant. Les affirmations de neutralité doivent être bornées aux commandes et empreintes consignées dans les rapports accessibles.

## 3. Modèle architectural

```text
Référentiel canonique SentinelX (autorité supérieure ; ECC le consulte)
                              │
                              ▼
┌──────────────────────────┐  Markdown source / version / digest
│ 1. Core Component Store  │ ────────────────────────────────────┐
└──────────────────────────┘                                     ▼
                                               ┌──────────────────────────┐
                                               │ 2. Normalization Layer   │
                                               │ vue éphémère calculée    │
                                               │ (aucun stockage)         │
                                               └───────────┬──────────────┘
                                                           │ vue non persistée
                                                           ▼
                                               ┌──────────────────────────┐
                                               │ 3. Version &             │
                                               │ Compatibility Registry  │
                                               │ manifests / propagation │
                                               │ preuves / obsolescence   │
                                               └──────┬─────────┬─────────┘
                                                      │         ▲ résultats
                                                      ▼         │
                                         ┌────────────────────┐ │
                                         │ 4. Adapter         │ │
                                         │ Renderers          │ │
                                         │ un par runtime     │ │
                                         │ distinct démontré  │ │
                                         └─────────┬──────────┘ │
                                                   ▼            │
                                          runtime cible ┌──────────────┐
                                                        │ 5. Harness  │
                                                        └──────────────┘
```

Le Registry est une frontière logique de données et de procédure ; ce n'est ni un broker ni un service synchrone. Il ne stocke que des relations de compatibilité, événements/runs, autorisations et références de preuves, plus des références à des Core/adapter release IDs. Il ne recopie ni contenu, ni identité, ni version/digest de composant. Le protocole d'activation est documentaire et fail-closed ; aucune gate technique n'existe encore et aucun Renderer n'est déclaré activable.

### 3.1 Ancienne description à quatre couches

L'ancien dessin `Core / Wrappers / Adapters / Environments` est retiré comme architecture concurrente. Il ne faut pas le conserver comme une seconde référence dans le dossier.

- Core est représenté par le Core Component Store ; la Normalization Layer est une vue calculée sans état, et le Registry gère les relations déclaratives de compatibilité/propagation par référence.
- Adapters sont les Renderers.
- Environments sont les runtimes/interfaces cibles identifiés.
- Wrappers portables restent des outils facultatifs hors pipeline, non normatifs et non requis pour lire/utiliser le Core.
- OpenCode Automations restent une couche d'orchestration facultative spécifiée séparément ; elles ne font partie ni du Store, ni du Renderer, ni du Registry générique.

## 4. Composants et contrats

### 4.1 Core Component Store

**Rôle :** source éditoriale unique des composants ECC sélectionnés et de leur provenance/licence. Il possède le contenu, les identifiants canoniques et la release identity ; le Registry ne les duplique pas. Le contenu reste en Markdown, lisible aux humains et agents.

**Contenu logique :**
- `SENTINELX-COMPLIANCE.md` comme unique source normative ECC de conformité ; elle est subordonnée au référentiel SentinelX.
- agents : `code-reviewer`, `python-reviewer`, `security-reviewer`, `build-error-resolver` ;
- skills : `verification-loop`, `security-review`, `tdd-workflow` ;
- rules : dont `python-sentinelx` ;
- templates de plan, revue, vérification/rapport ;
- licence, notice, README et provenance selon classement à approuver.

**Interdictions :** aucune règle produit concurrente ; aucun chemin ou format propriétaire d'éditeur/runtime ; aucun mécanisme d'auto-invocation ; aucun changement de responsabilité d'un rôle selon l'éditeur.

### 4.2 Normalization Layer

**Rôle :** transformation déterministe et sans état du Core release vers une représentation intermédiaire en mémoire destinée au Renderer. Elle résout/vérifie les identifiants du Store et calcule les valeurs dérivées utiles, sans les posséder ni les persister.

**Vue minimale indicative (non persistée) :**

```yaml
id: skill:verification-loop
kind: skill
responsibility: <résumé dérivé de la source>
dependencies: []
capabilities: []
source: <chemin canonique relatif dans le Core release>
source_digest: <digest recalculé du fichier de release>
```

Le YAML est illustratif et non un document à stocker. La vue peut être implémentée comme une bibliothèque ou une étape interne au Renderer. Elle n'est ni un moteur autonome, ni un service, ni une base, ni une copie YAML/JSON persistante des Markdown. Les identifiants, versions, contenu et digests canoniques restent dans le Core Store. L'absence de donnée reste omission ou `NOT VERIFIED`, jamais extrapolation.

### 4.3 Version & Compatibility Registry

**Rôle :** registre déclaratif compact des relations de compatibilité, états, runs/événements, autorisations et références de preuves. Il référence des Core/adapter releases sans recopier leurs métadonnées de composants.

**Enregistrements attendus :**
1. Index des Core releases référencées : `core_release_id`, `source_ref` vers le manifest de release du Store, `approval_ref`, état.
2. Index des adapter releases référencées : `adapter_release_id`, `runtime_id`, `core_compatibility`, `manifest_ref`, état.
3. Relations de compatibilité/activation : tuple Core/adapter/OS/runtime/interface et capacités, état `COMPATIBLE`/`PENDING`/`STALE`/`BLOCKED`, `evidence_ref`.
4. Journal append-only de propagation et d'activation/désactivation : changement/tuple, acteur, autorisation, résultat et références.
5. Résultats Harness référencés : run ID, tuple OS/runtime/releases, résultats, `evidence_ref`/digest ; pas de copie du contenu des composants.

**Persistance proposée :** `registry/` dans le futur workspace ECC-SentinelX, avec index TOML (`core-releases.toml`, `adapters.toml`, `compatibility.toml`) et journaux JSON Lines append-only (`events.jsonl`, `harness-runs.jsonl`). Les fichiers sont versionnés et validables statiquement. Aucun besoin de requêtes concurrentes, volumétrie, transaction ou disponibilité permanente n'est démontré : SQLite, serveur, daemon et dépendances lourdes ne sont donc pas exigés. La création de ce dossier reste une implémentation future. Le dépôt ECC sous work tree parent doit être sécurisé avant toute opération Git future.

**Règles :** une mise à jour du Registry ne peut écrire que les relations/événements dont le mainteneur est propriétaire ; elle ne modifie jamais un Store ni une release. Une référence inconnue, un digest de preuve divergent ou un tuple ambigu produit `BLOCKED`. L'historique n'est jamais réécrit en place. Aucun automatisme, commit/push ou déclenchement de test n'est présumé.

### 4.4 Adapter Renderers

**Rôle :** pour un runtime dont le mécanisme est établi, mapper chaque ID canonique vers son mécanisme de chargement/invocation réel et produire un rendu spécifique traçable.

Un Renderer documente un mécanisme de chargement unique par environnement, la correspondance agent/skill/rule/template/outils/permissions, la référence de Core release et d'adapter release avec les digests de release, les capacités et limites, ainsi que les procédures propres au runtime d'installation/activation/désactivation/rollback. Il n'existe pas d'adapter par marque automatiquement.

Un Renderer ne modifie jamais le Store, ne retire pas de règle, ne simule pas un outil indisponible, n'invoque pas spontanément un agent ni un scan et ne présente pas un comportement partiel comme complet.

### 4.5 Conformance Harness

**Rôle :** définition commune de 12 contrôles et 6 scénarios de refus couvrant documentaire et fonctionnel. Les tests de comportement ne sont exécutables qu'après autorisation et dans un environnement de test sûr.

Le Harness écrit/relie des résultats au Registry sans mutation du Core. Les résultats techniques ne confèrent aucune autorisation ou acceptation propriétaire. L'applicabilité des 12 contrôles et 6 refus suit la règle du contrat §7.1 : obligatoire par défaut ; exception `N/A` seulement sur critère objectif, preuve et revue indépendante, plus approbation propriétaire si une garantie de sécurité/permission/refus est réduite ; en cas d'incertitude, `BLOCKED`/`NOT TESTED`, jamais `N/A` par défaut. Les tests réseau utilisent des mocks/fixtures sûres ou restent `[NOT RUN]` ; ils ne scannent pas une cible réelle spontanément.

### 4.6 Propriété des données, recalcul et résolution des conflits

| Donnée | Propriétaire | Qui peut modifier | Conservation / recalcul |
|---|---|---|---|
| Contenu Markdown, identifiants canoniques, provenance/licence | Core Component Store | Mainteneur Core autorisé, via release/revue ; jamais un Renderer/Registry | Conservé dans le Store ; une modification produit un nouveau snapshot/release |
| Inventaire et manifeste de release Core (chemins triés, tailles, digests, `core_release_id`) | Core Store | Mainteneur Core autorisé ; recalcul déterministe du digest agrégé | Conservé avec la release ; recalculé à partir du snapshot, jamais édité par un consommateur |
| Vue normalisée intermédiaire | Aucun stockage propriétaire | Recalculée par la Normalization Layer à la demande | Éphémère ; invalidée dès que la release ou le snapshot change |
| Identité/version des composants | Core Store | Mainteneur Core autorisé | Dans la release ; le Registry ne la recopie pas |
| Manifest/mapping/artefacts d'un adapter | Adapter Renderer (artefacts versionnés) | Mainteneur de l'adapter autorisé, selon contrat/release | Release d'adapter conservée ; `adapter_release_id` référencé par le Registry |
| Relations de compatibilité, autorisations, événements, références Harness | Registry | Mainteneur Registry explicitement désigné ; les Stores ne l'écrivent qu'indirectement via une action autorisée | Journal append-only ; anciens états/preuves conservés, pas réécrits |
| Résultats/rapports Harness | Harness (artefact de preuve) puis Registry par référence (`evidence_ref`) | Auteur du run + reviewer ; inscription Registry autorisée | Preuve conservée avec tuple/date/digest ; une preuve ne se réécrit pas |

**Recalcul :** la Normalization Layer recalcule toujours depuis le snapshot du Core release et l'inventaire du Store. Aucun des consommateurs ne maintient un cache persistant faisant autorité. Si un cache local est introduit plus tard, il doit être explicitement non autoritaire, lié au `core_release_id` et invalidé à toute divergence.

**Divergence :** toute différence entre un identifiant/digest attendu et le snapshot, une release référencée absente, un ID dupliqué, une version/runtime ambiguë ou une preuve liée à un autre tuple produit `BLOCKED`. Le conflit est signalé avec chemins/références ; aucune préférence implicite, aucun « dernier fichier », aucune réécriture silencieuse. La résolution exige une correction autorisée (Store/adapter) ou une clarification propriétaire, puis recalcul et nouvelle preuve.

**Preuves historiques :** les runs/rapports antérieurs restent conservés comme traces avec leur tuple et leur digest ; ils cessent de fonder un statut courant dès que le tuple change. Aucune preuve n'est supprimée pour « faire place » à une version plus récente. Les décisions d'activation/désactivation restent dans le journal append-only.

## 5. Flux d'information et erreurs

### 5.1 Flux

1. Store fournit le snapshot/release Markdown et l'inventaire canonique en lecture.
2. Normalization Layer vérifie l'identité du snapshot et calcule en mémoire une vue éphémère ; aucune métadonnée canonique n'est réécrite ou persistée.
3. Registry référence les Core/adapter releases et porte les relations de compatibilité, états, autorisations et références de preuves.
4. Renderer lit les sources et la vue du Core release ainsi que son manifest/artefacts de release, puis produit un rendu dérivé référencé à ces sources.
5. Harness compare le tuple OS/runtime/releases et le rendu aux 12 contrôles/6 refus, puis consigne une preuve et un résultat référencés.
6. Toute modification normative future identifie les composants et adapters concernés ; non propagés sont visibles `PENDING`/`STALE`. Une gate fail-closed et une autorisation propriétaire limitée au tuple sont requises avant activation.

### 5.2 Traitement des erreurs

| Erreur | Traitement |
|---|---|
| source absente, digest divergent, ID dupliqué/ambigu | bloquer la résolution/rendu, conserver la provenance du conflit ; aucune substitution silencieuse |
| métadonnée inconnue | omettre ou `NOT VERIFIED`, ne pas inventer |
| runtime, OS ou version non établis | `NOT TESTED`/`NOT VERIFIED`; ne pas créer un adapter sur analogie de nom |
| version hors plage, preuve d'un autre tuple ou règle normative non propagée | `PENDING`/`STALE`/`BLOCKED`, pas de compatibilité revendiquée |
| capacité absente vérifiée / preuve seulement insuffisante | `UNSUPPORTED` avec refus explicite / `NOT TESTED` |
| restriction SentinelX inapplicable | compensation équivalente approuvée/testée, ou impossibilité/exclusion ; max `PARTIAL` si garantie réduite |
| skill non chargé/contexte insuffisant | abstention documentée ; ne pas simuler |
| outil/test indisponible | `NOT PERFORMED` avec raison ; aucun PASS par défaut |
| conflit ECC et règle canonique SentinelX | appliquer la source SentinelX et signaler le conflit sans réécrire les normes |
| activation demandée sans gate/revue/approbation du tuple | refus fail-closed ; aucune activation implicite |

## 6. Versionnement, release identity et propagation normative

La sélection Candidate 2 conserve la nécessité d'un registre de versions/compatibilité. La convention ci-dessous est une proposition à approuver, pas une décision :

- Core SemVer : MAJOR pour règle/contrat normatif incompatible ; MINOR pour ajout compatible ; PATCH pour correction éditoriale non normative.
- `core_release_id` = `core:<core_version>:<sha256>` du manifeste de release canonique du Store (chemins relatifs triés, tailles, digests, provenance). Le manifeste et ses digests par composant appartiennent au Store ; le Registry ne les recopie pas.
- `adapter_release_id` = `adapter:<runtime_id>:<adapter_version>:<sha256>` des artefacts de release de l'Adapter Renderer ; le Registry le référence sans recopier le manifest.
- `core_compatibility` déclare la plage acceptée ; version/OS du runtime sont enregistrés seulement si observés.
- Par composant, une version peut rester absente si l'utilité n'est pas démontrée ; la release porte alors l'identité exacte. Une empreinte détecte une modification mais ne remplace pas une version normative.

Compatibilité déclarée, compatibilité documentaire et compatibilité fonctionnelle sont trois informations séparées. Un adapter est `STALE` pour les règles/composants affectés lorsque le Core normatif change après sa dernière propagation/vérification requise, lorsque sa plage ne couvre plus le Core, ou lorsque son OS/runtime ne correspond plus au tuple des preuves. Une plage qui couvre la version ne prouve pas l'exécution. Une compatibilité fonctionnelle nécessite une preuve Harness postérieure au changement et liée au tuple exact.

**États et exemples :** `PENDING` = propagation/re-test identifié mais non exécuté ; `STALE` = preuve existante ne correspond plus au Core, à l'adapter, à l'OS ou au runtime courant ; `BLOCKED` = source/preuve/autorisation/compensation manquante ou conflictuelle. Une preuve Linux n'est pas une preuve Windows. Toute validation exigée doit être rejouée sur le nouveau tuple.

La propagation est une procédure explicite : comparer les IDs/digests/releases, qualifier le changement par l'autorité compétente, inscrire les adapters concernés, effectuer les rendus/revues/tests autorisés, puis consigner la preuve ou le blocage. Le Registry ne propage pas automatiquement.

### 6.1 Activation gate fail-closed — spécification documentaire

Tant que la gate technique n'est pas implémentée/testée/autorisée, aucun Renderer n'est activable. Toute future activation devra :
1. fixer le tuple `core_release_id` + `adapter_release_id` + OS/version + runtime/version + interface + capacités + contexte de permissions ;
2. vérifier intégrité/provenance et résolution des releases ;
3. vérifier les huit obligations du contrat ;
4. exécuter les contrôles/refus applicables avec preuves fonctionnelles sur ce tuple, selon le profil d'applicabilité obligatoire-par-défaut du contrat §7.1 (exception `N/A` seulement sur critère objectif, preuve et revue indépendante, plus approbation propriétaire si une garantie de sécurité/permission/refus est réduite), sans contrôle obligatoire `NOT TESTED` ni `N/A` non établi pour une revendication `FULL` ;
5. revoir toute compensation et exiger l'approbation propriétaire avant activation ;
6. obtenir une revue indépendante des preuves ;
7. obtenir une autorisation propriétaire explicite limitée au tuple ;
8. enregistrer décision/preuves/autorisation dans le Registry.

Tout manque, conflit ou preuve seulement documentaire bloque l'activation. Le rollback complet doit être documenté et testé avant l'activation. Ce texte définit le protocole, pas une implémentation.

## 7. Autorité, sécurité et OpenCode Automations

- Sources canoniques SentinelX prioritaires. ECC `SENTINELX-COMPLIANCE.md` ne remplace pas `MASTER-REFERENCE`, routing, AGENTS ni leurs décisions.
- Le propriétaire seul approuve l'architecture, les règles, compensations, implémentations et livraisons.
- Aucun Harness PASS ou reviewer n'accepte la livraison à sa place.
- DEC-05, T23-B, Findings, permissions, autorisations Git, absence de scan réseau spontané et procédure canonique sont couvertes par le contrat Harness ; aucune règle n'est recopiée ici comme substitut aux sources.
- Une capacité de sécurité native `UNSUPPORTED` ne devient pas disponible par simple déclaration : une compensation possède ID, périmètre, justification, preuves, revue et approbation propriétaire ; si elle réduit une garantie, le statut reste au plus `PARTIAL`; sinon la capacité reste `UNSUPPORTED`. Elle ne peut jamais autoriser un comportement interdit par le Core.
- Une validation est liée à un tuple OS/runtime/releases précis. Windows non testé reste `NOT TESTED`; une validation Linux ne s'y étend pas.
- OpenCode Automations reste facultatif et ne rend pas le Core inutilisable si supprimé/désactivé. Wrappers d'automation restent éditeur-agnostiques comme défini dans le chantier séparé.
- PC intermittent : aucune hypothèse 24/7, aucun daemon obligatoire, aucun backlog illimité ; les processus éventuels doivent être opportunistes, bornés et reprenables selon spécification distincte.

## 8. Runtimes et statut factuel

| Environnement | Nature connue/présumée dans les documents consultés | Conclusion de conception |
|---|---|---|
| OpenCode | CLI/TUI harness ; audit ECC amont documente `.opencode`, plugins et capacités partielles | candidat runtime propre ; compatibilité ECC non démontrée |
| GitHub Copilot CLI | interface agent CLI ; contre-revue réelle en mode Auto, modèle sous-jacent non exposé | candidat ; travail read-only ne prouve pas chargement ECC |
| Copilot IDE | extension IDE/agent mode évoquée, mécanismes non établis par preuves présentes | `NOT TESTED`; à instruire avant regroupement/adaptation |
| Kiro | environnement IDE/specs ; capacités de la présente session ne prouvent pas chargement du Core ECC | candidat ; compatibilité ECC non démontrée |
| Claude Code | CLI/runtime avec formats/hooks décrits dans audit amont ECC | candidat distinct en conception ; ECC non chargé/testé |
| Freebuff | interface/client utilisé dans livraison L0–L6, runtime sous-jacent non exposé | aucun adapter dédié sans preuve d'un runtime distinct |
| Antigravity | environnement utilisé pour des revues, mécanisme non établi | aucun adapter dédié sans preuve d'un runtime distinct |
| Autres | nature à identifier (éditeur, CLI, runtime, modèle ou orchestration) | `NOT VERIFIED` jusqu'à preuve ; regrouper selon mécanisme réel |

Le modèle, l'éditeur et l'interface d'orchestration ne sont pas synonymes de runtime. Copilot CLI/IDE peut partager ou non des mécanismes ; Freebuff et Antigravity ne sont pas automatiquement deux adapters. Une capacité vérifiée sous Linux ne l'est pas sous Windows : chaque OS/version appartient au tuple de validation et reste `NOT TESTED` tant qu'il n'a pas été exercé.

## 9. Options rejetées ou hors référence

- **Store plat + un adapter par runtime sans Normalization/Registry** : non sélectionné par Kiro en raison de son analyse des préoccupations transverses et de la propagation plus diffuse. Il ne doit pas être conservé comme architecture concurrente. Les métriques justificatives sont des résultats d'analyse Kiro, non des mesures empiriques indépendamment validées.
- **Broker/event-driven avec service actif** : non sélectionné ; cycles synchrones/daemon incompatibles avec la sobriété et PC intermittent.
- **Règles propres à chaque éditeur dans le Core** : interdit, multiplie les sources normatives.
- **Wrappers et OpenCode Automations** : couches optionnelles/hors du pipeline Candidate 2, pas des alternatives d'architecture Core.

## 10. Preuves et limites

### Preuves/références disponibles
- Inventaire et conclusion ECC au 2026-12-08 : `~/sandbox/ECC-SentinelX/reports/ECC-SENTINELX-FINAL-REPORT.md`, notamment §1, §5, §7 et addendum daté.
- Contre-revue Copilot CLI et limites Git/workspace : `~/sandbox/ECC-SentinelX/ECC-INDEPENDENT-COUNTER-REVIEW-COPILOT.md`.
- Capacités OpenCode et divergence des mécanismes upstream : `agent-exchange/ecc-audit/ECC-PHASE-1-CLONE-ET-AUDIT.md`.
- Automations OpenCode facultatives, wrappers portables/PC intermittent : `agent-exchange/opencode-automations/OPENCODE-AUTOMATIONS-PHASE-0-SPEC.md` et revue correspondante ; ces documents ne sont pas modifiés.
- Sources d'autorité SentinelX lues pour cette harmonisation : `AGENTS.md`, `docs/MASTER-REFERENCE.md`, `docs/SENTINELX-AGENT-ROUTING-ARCHITECTURE.md`, `docs/IMPLEMENTATION-TRACKING.md`.

### Limites
- Aucun adapter n'a chargé un composant ECC dans une session de runtime ; aucune compatibilité fonctionnelle ECC n'est démontrée.
- Versions de produits non revérifiées ici ; toute version non observée reste `NOT VERIFIED`.
- Runtime Freebuff, Antigravity et Copilot IDE non suffisamment établi par les sources consultées.
- Le format proposé du Registry (TOML + JSONL sous `registry/`) et le schéma minimal sont spécifiés mais non implémentés ; la forme exacte définitive et les migrations restent à approuver en Phase 2.
- Le seuil `FULL` est défini par des exigences vérifiables, pas par un nombre arbitraire de répétitions. Les modalités de revue et une éventuelle durée de validité calendaire restent à décider sans affaiblir l'invalidation par changement de tuple.
- Les détails de compensation par runtime restent à instruire ; aucune compensation n'est approuvée par ce document.
- Métriques Candidate 2 (ex. 27 %, 25 %, 0.35, cycles) conservées comme analyse Kiro ; reproductibilité/validation indépendante non établie.
- Pas de benchmark matériel ; aucune donnée ne justifie une DB, un service ou dépendance lourde. Aucun adapter n'est activable tant que la gate/approbation n'est pas implémentée.

## 11. Modèle et provenance

Architecture initialement proposée/sélectionnée par Kiro, puis harmonisée par DeepSeek à partir des sources accessibles. L'identité de modèle Kiro n'est pas certifiable. Aucune affirmation d'approbation propriétaire n'est faite. Contre-revue indépendante Copilot attendue.
