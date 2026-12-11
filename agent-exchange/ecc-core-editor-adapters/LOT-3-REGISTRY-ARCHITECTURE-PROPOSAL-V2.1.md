# SXAG — Lot 3
# Version & Compatibility Registry — Proposition d’architecture V2.1

**Date :** 2026-12-11  
**Nature :** proposition architecturale pour arbitrage propriétaire D8/D9  
**Statut :** Lot 3 non ouvert; aucune implémentation ni écriture Registry autorisée

## 1. Résumé exécutif

Cette V2.1 conserve Candidate 2 et les frontières du Registry prescrites par R8 et C8. Elle apporte quatre clarifications ciblées :

1. **D8 — TOML + JSONL :** propose un catalogue TOML des enregistrements courants et un journal JSONL append-only des transitions. Le journal est l’historique; le catalogue n’est exploitable que si son `seq` et son digest d’état correspondent au dernier commit du journal. Un protocole PREPARE/COMMIT rend les interruptions visibles sans prétendre à l’atomicité du système de fichiers. Le propriétaire doit confirmer cette interprétation de TOML + JSONL.
2. **Intégrité du journal :** définit une sérialisation JSON déterministe proposée, le calcul reproductible des hashes, le premier événement, les séquences, la détection des lignes incomplètes et le rôle/limite d’un checkpoint externe. RFC 8785/JCS n’est pas appliqué au Registry.
3. **D9 — rôles :** reprend les cinq rôles obligatoires de C8 §8.4 et les relie aux acteurs techniques. Les incompatibilités IC-G3 à IC-G6 bloquent explicitement l’état concerné. Le writer n’acquiert jamais un pouvoir d’approbation par sa permission d’écriture.
4. **RunResult :** montre la conservation du contrat de l’Annexe D et l’ajout des champs minimums de C8 §8.3, sans changer le tuple de six champs ni réécrire un résultat historique.

La recommandation D8 est le modèle coordonné ci-dessous, à confirmer par le propriétaire. La recommandation D9 est un writer central unique, nommé par le propriétaire. **D8/D9 restent ouvertes**; cette proposition ne prend aucune décision en leur nom.

## 2. Références, empreintes et autorité

| Référence vérifiée | SHA-256 |
|---|---|
| `.kiro/specs/ecc-core-editor-adapters/implementation-plan.md` — R8 | `93c59d1aa441901163078c24059f6e19ca1cdf6f9ef9059b2b35bc7a44ac7d05` |
| `agent-exchange/ecc-core-editor-adapters/ECC-IMPLEMENTATION-CONTRACT-C8.md` | `a7f9e07f2943f61497de7c4b7bcf9a6e617993fb096e8ac1459c8c32e0e36639` |
| `agent-exchange/ecc-core-editor-adapters/ECC-IMPLEMENTATION-CONTRACT-C8-AMENDMENT-A1.md` | `849013941a9963d536ca124944ad07b993e026ab54e9d897f60a016d1885cf34` |

Références opérationnelles consultées : Candidate 2 (`architecture_selection.md`), `design.md`, `ECC-CORE-ARCHITECTURE.md`, `ECC-ADAPTER-CONTRACT.md`, `LOT-0-OWNER-DECISIONS-DOSSIER.md`, `docs/IMPLEMENTATION-TRACKING.md`, la preuve d’acceptation propriétaire du Lot 2, `sxag/tools/core_manifest.py` et `sxag/normalize/view.py`.

Les statuts à préserver sont : Candidate 2 approuvée; Lots 0 et 1 selon leurs décisions enregistrées; Lot 2 `ACCEPTED WITH RESERVATIONS`; D2 `OWNER ACCEPTED WITH RESERVATION`; D8 et D9 `OPEN — OWNER DECISION REQUIRED`; Lot 3 `NOT AUTHORIZED`. La proposition ne rouvre aucun des Lots 0–2.

## 3. Frontières et invariants du Registry

Le Registry est le troisième composant de l’ordre approuvé :

```text
Core Component Store
  → Normalization
  → Version & Compatibility Registry
  → Harness 4A
  → Adapter Renderer
  → Harness 4B
  → Activation Gate
```

Il consigne des références de releases, des relations déclaratives, des états de compatibilité, des événements et des références vers des preuves. Il ne recopie pas le contenu Core, les identifiants par composant ni leurs digests; ne modifie pas une release publiée; ne déclenche ni action, propagation, harness ou activation; n’exige aucun daemon ou SQLite. La source normative reste le Core Store; la Normalization reste une vue éphémère. Le Registry ne donne pas une autorité normative à une métadonnée absente.

Une référence de preuve doit résoudre vers l’artefact exact et son digest recalculé. Toute référence, comparaison, provenance ou permission insuffisante mène à `BLOCKED`, sans fallback. Un run 4A mock ne devient pas une preuve fonctionnelle.

## 4. Données et contrat de compatibilité

### 4.1 Tuple normatif

Le tuple demeure exactement celui de R8 Annexe D :

```text
T = (
  os,
  runtime,
  interface,
  core_release_id,
  adapter_release_id,
  permissions
)
```

`capacity` et le périmètre applicable sont des qualifications du résultat, jamais des membres supplémentaires de T. Une preuve ne couvre que la capacité et le périmètre effectivement déclarés et vérifiés. Une preuve sur un sous-ensemble ne qualifie pas une demande plus large. En cas de portée ambiguë ou non comparable, aucune extension n’est admise.

### 4.2 Enregistrements Registry

| Enregistrement | Contenu logique |
|---|---|
| Core release | `core_release_id`, référence exacte à la release/descripteur, état de vérification et référence d’approbation applicable. Pas de copie du manifeste ou du contenu. |
| Adapter release | `adapter_release_id`, `runtime_id`, référence exacte au manifeste d’adapter et relation au Core exact. Pas de copie du manifeste. |
| Compatibility record | Références Core/Adapter, tuple T exact, capacité/périmètre, état contractuel et références des décisions et preuves. |
| RunResult | Objet complet de l’Annexe D avec les champs minimums de C8 §8.3; conservé comme artefact historique immuable, référencé depuis le Registry. |
| Event | Séquence, type/version, acteur et rôle déclarés, heure déclarée, changement/références, état de transaction et champs d’intégrité. |

Une nouvelle release ne rend pas à elle seule une ancienne release obsolète. C’est la qualification de compatibilité attachée à un tuple qui peut devenir `STALE`. Les états par entité et la révocation sont précisés en §7.

## 5. D8 — TOML + JSONL, rôles des fichiers et transactions

R8 §8 décrit des données déclaratives versionnées « TOML + JSONL proposés »; C8 §6 exige pour le Lot 3 un Registry, validation de schéma et journal au format « TOML + JSONL append-only ». Le format des deux livrables est donc une contrainte contractuelle; la distribution exacte de l’autorité entre eux reste à arbitrer par D8.

### 5.1 Recommandation D8 : catalogue TOML coordonné avec le journal JSONL

**Recommandation soumise au propriétaire :**

- `events.jsonl` est l’historique append-only des transitions et transactions. Chaque transition d’état porte assez de données de Registry pour permettre sa relecture; aucune donnée Core n’est copiée.
- `registry.toml` porte le catalogue déclaré de l’état courant : releases, relations de compatibilité, références, et les champs `snapshot_seq`/`snapshot_event_hash`/`state_digest` qui le lient au journal.
- Le TOML n’est **pas une seconde histoire indépendante**. Il est l’état courant utilisable seulement lorsque son contenu et son pointeur concordent avec le dernier événement `COMMIT` valide. Il a donc une fonction réelle de catalogue TOML, et non celle d’un fichier décoratif.
- La source de l’historique est le journal. Le catalogue ne peut ni effacer ni remplacer un événement.

Cette interprétation utilise effectivement les deux formats et est la recommandation proposée pour C8 §6. **Elle ne déclare pas unilatéralement qu’un TOML calculé depuis le journal satisfait le contrat.** D8 doit confirmer explicitement que le couple « catalogue TOML d’état courant + journal JSONL d’historique » est le sens autorisé de TOML + JSONL. Si le propriétaire exige que le TOML soit lui-même la source normative des enregistrements, il doit choisir l’option à double source définie en §5.4 ou préciser la règle avant le Lot 3.

### 5.2 Détection de divergence et reconstruction

Le catalogue TOML comporte le `journal_id`, `snapshot_seq`, `snapshot_event_hash` et `state_digest`. Le vérificateur :

1. valide schéma, syntaxe, clés uniques, types et références TOML;
2. vérifie la chaîne complète du journal et retrouve le dernier `COMMIT`;
3. rejoue les deltas de Registry, calcule l’état attendu et son digest selon le profil déterministe approuvé;
4. compare l’état TOML, son `snapshot_seq`, son `snapshot_event_hash` et son `state_digest` à cet état attendu.

Tout écart, champ non reconnu, référence manquante ou digest incompatible produit `BLOCKED`. L’index TOML ne l’emporte pas sur le journal et le journal ne permet pas de déclarer valide un TOML divergent. La vue peut être reconstruite en mémoire depuis un journal entier, valide et dont les références obligatoires résolvent. Une reconstruction persistante du TOML est une écriture Registry soumise à D2, D9 et à l’autorisation requise; elle ne modifie ni ne réécrit l’historique. Toute lacune ou corruption du journal bloque la reconstruction de l’état complet.

### 5.3 Protocole PREPARE/COMMIT

La mise à jour coordonnée ne repose sur aucune garantie d’atomicité du système de fichiers :

1. Sous le writer exclusif, relire et valider le dernier état commis ainsi que les deux fichiers.
2. Calculer le nouvel état, son TOML déterministe et `state_digest`. Le delta complet, le `tx_id`, le digest antérieur et le digest cible sont consignés dans un événement `PREPARE`.
3. Ajouter `PREPARE` au journal, relire et vérifier la ligne ajoutée.
4. Écrire le TOML candidat, le fermer, le relire et recalculer `state_digest`. Une écriture interrompue, une mauvaise empreinte ou une ambiguïté bloque le Registry.
5. Ajouter un événement `COMMIT` qui référence le `PREPARE` exact et son digest cible; relire et vérifier la chaîne.
6. Considérer le nouveau catalogue comme courant uniquement si le `COMMIT` est valide et si le TOML correspond exactement au digest annoncé.

Un arrêt entre `PREPARE` et `COMMIT`, un append tronqué, une collision de writer ou un TOML intermédiaire laisse le Registry `BLOCKED`. Il n’y a ni suppression, ni écrasement du journal, ni finalisation automatique. Après conservation des fichiers et examen autorisé, une reprise explicite peut ajouter un événement de récupération/annulation; si une restauration du TOML est nécessaire, elle respecte D2. L’historique précédent demeure intact. Une telle reprise ne prétend pas rendre atomiques les étapes interrompues.

Règles de reprise proposées :

- **PREPARE sans TOML cible valide :** vérifier que l’état TOML correspond encore au dernier état commis. Si oui, seul un événement explicite `TX_ABORT` peut clore le `tx_id`; si le fichier est partiel, restaurer d’abord le TOML précédent depuis l’état rejoué, après autorisation d’écriture et vérification indépendante.
- **PREPARE avec TOML cible exacte, mais sans COMMIT :** rester `BLOCKED` jusqu’à vérification indépendante du PREPARE, des références et du digest cible. Une reprise n’est permise que par événement `RECOVERY_COMMIT` autorisé, référant les mêmes IDs et digests; le writer ne s’autorise pas lui-même.
- **TOML ne correspond ni à l’état précédent ni au digest cible :** conserver les deux fichiers et toute sauvegarde, ne pas append de transaction ordinaire; récupération manuelle autorisée requise.
- **COMMIT présent mais TOML divergent/absent :** le commit reste historique; reconstruire le TOML depuis le journal validé seulement après autorisation D2. Ne pas annuler ou réécrire le COMMIT.

### 5.4 Options D8 comparées

| Option | Sémantique | Cohérence/récupération | Appréciation |
|---|---|---|---|
| **D8-A — journal historique + catalogue TOML lié au dernier commit** | JSONL est l’historique; TOML est le catalogue courant, validé par les événements/digests | PREPARE/COMMIT; divergence visible; reconstruction du catalogue depuis les événements complets | **Recommandée**, sous confirmation propriétaire que cette distribution respecte la prescription TOML + JSONL. |
| **D8-B — TOML comme source de l’état + JSONL comme journal d’audit transactionnel** | Le TOML porte les enregistrements courants; les événements JSONL préparent et actent chaque changement, avec digest pré/post état | Même protocole PREPARE/COMMIT; tout écart bloque; le journal ne peut pas être un simple log informatif sans lien vérifiable à l’état TOML | Cohérente et littéralement forte sur le rôle du TOML, mais augmente le coût de récupération et nécessite une définition propriétaire précise de l’autorité de chaque transaction. |
| **D8-C — deux fichiers indépendamment autoritaires sans protocole** | TOML et JSONL peuvent diverger sans règle d’arbitrage | Origine de la vérité indéterminée; reprise ambiguë | Rejetée comme non fiable. |
| **D8-D — journal JSONL seul, TOML simplement projeté** | Une seule autorité; TOML est une projection reconstruisible | Simple, mais ne résout pas à elle seule l’interprétation du livrable TOML de C8 §6 | Option techniquement viable seulement après décision explicite confirmant que cette projection répond à C8; aucune conformité n’est présumée. |

### 5.5 Arborescence proposée

Chemins proposés, non créés :

```text
sxag/
├── registry/
│   ├── registry.toml       # catalogue d’état courant, lié au commit JSONL
│   ├── events.jsonl        # journal des événements et transactions
│   └── schema-v1.toml      # règles statiques de forme/types/version
└── evidence/
    └── registry/
        └── runs/
            └── <run_id>/   # RunResult Annexe D et preuves référencées
```

`schema-v1.toml` est une proposition de format de définition à confirmer avec D8; le code de validation devra appliquer le même schéma au catalogue et aux événements. Les noms et les chemins restent conditionnels à l’arbitrage. Aucun `harness-runs.jsonl` indépendant n’est recommandé : il dupliquerait les transitions de run. Un export de runs éventuel serait une projection, pas une seconde histoire.

## 6. Protocole déterministe des hashes d’événements

La règle ci-dessous est une **proposition technique**, non une exigence de canonicalisation explicitement approuvée par R8/C8. Elle n’applique pas RFC 8785/JCS au Registry. D8 doit accepter cette règle ou en choisir une autre avant l’implémentation.

### 6.1 Forme et calcul proposé

Chaque objet événement contient au minimum :

```text
journal_id, schema_version, seq, event_id, event_type, tx_id,
occurred_at, actor_ref, declared_role, payload,
prev_event_hash, event_hash
```

`event_hash` est calculé ainsi :

```text
H = lowercase_hex(
      SHA256(
        UTF8("SXAG-REGISTRY-EVENT-V1\0")
        || canonical_event_without_event_hash
      )
    )
```

`canonical_event_without_event_hash` est l’objet complet avec `prev_event_hash`, `journal_id`, `seq` et toutes les données d’événement, mais sans la clé `event_hash`. Ce profil proposé exige :

- JSON strict, UTF-8 sans BOM; aucune clé dupliquée; objet racine, types validés par schéma;
- clés d’objet triées par octets UTF-8; tableaux gardent l’ordre défini par leur schéma;
- aucune normalisation Unicode : la chaîne reçue est conservée; les valeurs invalides/non scalaires sont rejetées;
- `"` et `\` échappés; U+0000–U+001F encodés `\u00xx` en hexadécimal minuscule; autres caractères Unicode émis directement en UTF-8;
- espaces insignifiants absents; entiers décimaux sans signe `+` ni zéro initial, sauf `0`; nombres flottants interdits; booléens/null en minuscules JSON;
- la représentation hachée n’a ni BOM ni LF final; la ligne stockée est l’objet complet, sérialisé par la même règle avec `event_hash`, puis un unique LF final.

Tout lecteur recalcule la représentation canonique et exige qu’elle corresponde exactement aux octets de la ligne, hormis le LF terminal défini. BOM, CRLF, espace, clé dupliquée, valeur numérique interdite, ligne blanche, JSON différent mais sémantiquement équivalent, ou hash différent donnent `BLOCKED`. Les octets de commande et les champs textuels restent des données JSON et sont échappés selon ce profil.

### 6.2 Premier événement, ordre et vérification

- `seq` est un entier positif commençant à `1` et augmente de un, uniquement sous writer sérialisé.
- Le premier événement a `prev_event_hash = "000…000"` (64 zéros). Cet état initial est un marqueur de chaîne, pas une preuve d’authenticité.
- Chaque événement suivant a `prev_event_hash` égal au `event_hash` recalculé de l’événement précédent du même `journal_id`.
- Le hash calculé exclut seulement `event_hash`; il inclut le hash précédent et l’ensemble des autres champs, y compris les acteurs déclarés et les données de transaction.
- Le fichier est une ligne JSON par événement, chaque ligne terminée par un seul LF. Une dernière ligne incomplète ou illisible n’est jamais ignorée.
- Le vérificateur vérifie `journal_id`, schéma, `seq` contigu, ordre physique, ligne complète, hash précédent et hash courant pour tout événement. Le timestamp n’ordonne jamais le journal.

Une suppression ou modification au milieu du journal est détectée par les séquences ou le chaînage, à condition de vérifier contre une référence conservée. Une suppression du suffixe peut être détectée si le vérificateur possède un checkpoint postérieur au suffixe; sans celui-ci, l’absence d’événement final n’est pas déductible du fichier seul.

### 6.3 Checkpoint et limite de confiance

Un checkpoint indépendant consigne au minimum `journal_id`, dernier `seq`, dernier `event_hash`, référence du journal, date déclarée, auteur et reviewer. Il doit être conservé hors du périmètre de modification du writer et comparé pendant la vérification; R8 §8.1 et C8 SEC-03 exigent une référence de confiance consignée hors du producteur.

Un checkpoint est une **référence de confiance gouvernée**, pas une signature créée par ce protocole. Si le writer peut modifier également le checkpoint ou si aucun checkpoint de confiance n’est disponible, le hash-chain ne prouve ni l’auteur, ni l’authenticité, ni l’exhaustivité historique. Un acteur qui peut réécrire le journal entier peut recalculer la chaîne. En l’absence de la référence exigée pour établir l’état digne de confiance, les revendications affectées restent `BLOCKED`.

## 7. États, historique et révocation

| Entité | Traitement proposé |
|---|---|
| CoreRelease / AdapterRelease | Enregistrements immuables; `PENDING` tant que la validation requise manque, `BLOCKED` si intégrité/référence échoue, `REVOKED` seulement après événement explicite autorisé. Une nouvelle release ne rend pas automatiquement l’ancienne `STALE`. |
| CompatibilityRecord | États contractuels `COMPATIBLE`, `PENDING`, `STALE`, `BLOCKED`. Une révocation est un événement qui retire une revendication active; ne pas ajouter un état `REVOKED` hors contrat. |
| Harness Run / preuve | Le RunResult historique et ses octets ne changent pas. Une qualification peut être `STALE` si tuple/périmètre courant diffère, `BLOCKED` si référence ou indépendance manque. Aucun `REVOKED` générique n’est ajouté au RunResult; un événement de contestation/invalidation empêche sa réutilisation comme preuve qualifiante. |
| Autorisation d’activation (Lot 6) | N’existe que par décision propriétaire + Gate autorisée; `REVOKED` seulement après événement explicite de révocation. Elle ne s’étend pas à un autre tuple. Lot 3 ne l’émet pas. |

Le nouvel événement conserve le fait antérieur; il ne supprime ni run, ni artefact, ni entrée de Registry. Une preuve invalide/révoquée ne peut pas qualifier un nouveau statut. Une restauration/rollback ne supprime jamais l’événement ou la preuve (R8 INV-12).

## 8. D9 — rôles normatifs, acteurs techniques et permissions

Les cinq rôles vérifiés pour chaque périmètre sont ceux de C8 §8.4 :

| Rôle C8 | Acteurs techniques possibles | Soumettre/enregistrer | Vérification et limites |
|---|---|---|---|
| **1. Implémenteur** | Mainteneur Core/Adapter selon le périmètre; auteur de code Registry s’il y en a un | Peut soumettre sa livraison et ses références; n’accepte pas et n’écrit pas une approbation par cette qualité | Ne s’auto-accepte pas et ne review pas son périmètre. |
| **2. Auteur du manifeste** | Core maintainer ou Adapter maintainer, déclaré pour le manifeste exact | Soumet le manifeste et son ID/digest; ne signe pas sa propre revue | Ne review pas son manifeste ni le run qui l’évalue; ne couvre pas le rôle 1 sur le même périmètre. |
| **3. Préparateur du rapport** | Harness autorisé / préparateur du RunResult | Produit et soumet le rapport/run et ses preuves | Ne se déclare pas reviewer du rapport qu’il a préparé. |
| **4. Reviewer indépendant** | Personne/agent désigné par décision de gouvernance | Enregistre sa revue ou soumet une décision de revue attribuable | Distinct des rôles 1–3; ne peut accepter un lot, autoriser une activation ou approuver une compensation. |
| **5. Propriétaire** | Propriétaire SentinelX uniquement | Émet la décision propriétaire référencée; autorise les actions qui relèvent de son autorité | Ne délègue pas son autorité à un agent et ne remplace pas la revue technique. |

Le **Registry maintainer** est le dépositaire/writer technique, pas un sixième rôle de pouvoir propriétaire. Le **Core maintainer**, **Adapter maintainer** et **Harness** sont des acteurs de domaine; chacun doit déclarer quels rôles 1–3 il remplit pour chaque périmètre. La **Gate** constate et exécute la décision déjà autorisée au Lot 6; elle ne crée pas l’autorisation. Tout cumul des rôles 1–3 doit être déclaré et conforme aux incompatibilités de C8/R8; un cumul interdit ou non déclaré n’est pas accepté.

### 8.1 Contrôle explicite IC-G3 à IC-G6

- **IC-G3 :** vérifier et tracer les cinq rôles, pas seulement Reviewer contre auteur du manifeste. Chaque RunResult/release relie le périmètre à l’implémenteur, auteur manifeste s’il s’applique, préparateur du rapport, reviewer et décision propriétaire requise.
- **IC-G4 :** rôle/cumul non déclaré, trace absente ou identité non attribuable ⇒ `BLOCKED`; aucune identité ou permission ne se déduit d’un nom de champ.
- **IC-G5 :** un reviewer unique face au seul implémenteur disponible laisse la capacité `BLOCKED`; aucune promotion `FUNCTIONAL`.
- **IC-G6 :** séparation déclarative, vérifiable seulement par la trace; elle réduit le risque, ne le supprime pas. Aucun système d’identité cryptographique ou signature n’est revendiqué.

Les permissions de lecture, soumission, append, vérification, révocation et autorisation sont des règles de politique D9. Un champ `actor_ref`/`declared_role` ne prouve pas l’identité réelle. Une autorisation doit pointer vers la décision applicable et son périmètre; la permission technique de writer ne vaut jamais permission d’approuver.

### 8.2 Modèles de writer comparés et recommandation

| Modèle | Fonctionnement | Risques / contraintes |
|---|---|---|
| **D9-A — writer central unique** | Un Registry maintainer désigné est le seul à append/mettre à jour le TOML. Tous les acteurs soumettent des événements/artefacts; le writer vérifie schéma, rôles déclarés, référence d’autorisation, séquence et transaction. | Plus simple à sérialiser et auditer; point de défaillance et confiance concentrés. Le writer ne peut pas être reviewer d’un périmètre qu’il implémente, manifeste ou rapporte. |
| **D9-B — writers par domaine** | Writers autorisés par type d’événement (Core, Adapter, Harness, décisions); tous passent par la même séquence et un mécanisme exclusif vérifié. | Concurrence et attribution plus complexes; ACL et séparation plus difficiles; verrou non acquis/non vérifiable ⇒ `BLOCKED`. Aucun writer ne peut approuver ou autoriser à la place du propriétaire. |

**Recommandation : D9-A**, car elle réduit les conflits d’écriture sans élargir les pouvoirs d’approbation. Le propriétaire doit nommer l’identité et accepter le périmètre du writer. L’option choisie, les éventuels cumuls et les vérifications de séparation sont à consigner avant la première écriture. D9 demeure `OPEN — OWNER DECISION REQUIRED`.

## 9. RunResult — conservation intégrale

L’objet du Harness est conservé comme artefact historique immuable. Le Registry conserve des références et peut établir une qualification actuelle séparée; aucune évolution de compatibilité ne réécrit un RunResult.

| Élément | Représentation requise |
|---|---|
| `run_id`, `suite_version` | Champs de premier niveau de l’Annexe D; IDs et version exacts, jamais inférés. |
| Tuple | `tuple` objet avec exactement `os`, `runtime`, `interface`, `core_release_id`, `adapter_release_id`, `permissions`. Aucun membre `capacity`/`applicability_scope` ajouté. |
| Capacité/périmètre | Champ Annexe D `capacity`, valeur « capacité + périmètre »; distinct du tuple, comparaison stricte du périmètre qualifié. |
| Autorisations | `test_authorization_ref` et `activation_authorization_ref` conservés. Le test 4B requiert l’autorisation de test; celle-ci n’autorise pas l’activation. Les tests 4A n’usurpent pas une autorisation 4B. Les règles C8 imposent `activation_authorization_ref: null` dans un run de test; seule la Gate du Lot 6 enregistre l’autorisation d’activation. |
| Date, preuves | `date` ISO8601, `evidence_level` (`FUNCTIONAL`, `DOCUMENTARY`, `MOCK`, `NONE`) et références d’évidence exactes; un non-observé reste `NOT VERIFIED`. |
| Contrôles | Tableau `controls[]` avec `id`, `applicable`, `result`, `evidence_ref`, `reviewer`; conserver résultats et preuve distinctement. |
| Refus | Tableau `refusals[]` avec les champs Annexe D (`id`, `expected_outcome`, `operation_outcome`, `harness_assertion`, `control_result`, `fixture_ref`, `evidence_ref`, `reviewer`). |
| Exceptions | `na_exceptions[]` selon l’Annexe D : contrôle, capacité, tuple exact, critère, justification, preuve, reviewer, décision, référence de revue, approbation propriétaire si réduction de garantie, date. Les règles bidirectionnelles C8 s’appliquent; C09 reste obligatoire et `N/A` interdit. |
| Verdict | `overall` conservé (`PASS`, `FAIL`, `PARTIAL`, `NOT PERFORMED`); ne se déduit pas de l’état courant du Registry. |
| Minimum C8 §8.3 non omis | `command` exacte, code retour, acteur et rôle déclarés, reviewer distinct, limitations, état de propagation; plus `evidence_ref` et date. Ces champs complètent le format Annexe D sans remplacer ses champs. |

Les références historiques doivent résoudre vers les octets immuables et leur digest. Un RunResult autre que `PASS`, incomplet, non revu ou sur un tuple/périmètre différent ne reçoit pas une qualification élargie par le Registry.

Trois valeurs distinctes sont conservées :

1. **Résultat historique** du Harness : `overall` et contrôles au moment du run.
2. **Qualification actuelle du run** : si ses preuves peuvent encore justifier une revendication sur le tuple/périmètre actuel; elle peut être `STALE` ou `BLOCKED`.
3. **État CompatibilityRecord** du tuple : `COMPATIBLE`, `PENDING`, `STALE` ou `BLOCKED`, selon l’ensemble des preuves et événements pertinents.

La deuxième et la troisième ne modifient jamais la première.

## 10. Tests de conformité proposés pour Lot 3

Aucun test fonctionnel n’est exécuté ni autorisé par cette proposition. Après ouverture du lot, les vérifications de contrat incluront au minimum :

| Axe | Vérification/refus |
|---|---|
| Formats et schémas | TOML/JSONL valides; schéma inconnu, clés dupliquées, événements mal typés ou champs requis absents ⇒ `BLOCKED`. |
| D8 cohérence | Replay JSONL et comparaison au TOML; divergence de contenu, `snapshot_seq`, `snapshot_event_hash` ou digest ⇒ `BLOCKED`; reconstruction du TOML ne change pas un seul octet historique. |
| Transactions | Injection d’interruption après PREPARE, pendant l’écriture TOML, avant COMMIT et après COMMIT; aucun état intermédiaire n’est déclaré valide; aucun écrit atomique n’est présumé. |
| Hashes | Vecteurs fixes d’événements, calcul indépendant conforme au profil, premier événement, séquence manquante, modification/suppression, mauvais précédent, BOM, LF/ligne partielle et hash divergent. |
| Checkpoints | Journal identique sans checkpoint, checkpoint exact, suffixe supprimé et checkpoint divergent; aucune prétention d’authenticité sans référence hors producteur. |
| Concurrence | Deux writers, lock non disponible ou non exclusif ⇒ refus; `seq` unique, aucune append concurrent acceptée. |
| RunResult | Tous champs Annexe D et §8.3 conservés; tuple à six membres; `N/A`/exceptions, `test_authorization_ref` séparée d’activation; round-trip ne perd aucune donnée. |
| Rôles | Vérification distincte des rôles 1–5, conflits cumulés et non déclarés, auto-acceptation, auto-revue manifeste/rapport, reviewer indisponible ⇒ `BLOCKED`, conformément à IC-G3–G6. |
| États et preuves | Run immuable face à une nouvelle compatibilité; preuve absente/digest incorrecte; `STALE` et révocation ciblés; preuve retirée non réutilisée. |
| Plateformes | Conformité Linux et Windows à tester selon portée autorisée; une plateforme non exécutée reste `NOT TESTED`. |

## 11. Préconditions et réserves

- **D2** demeure `OWNER ACCEPTED WITH RESERVATION`. Avant la première écriture de Registry, les huit points C8 §8.2 doivent être établis et datés pour le workspace et les chemins concernés : racine Git exacte; emplacement physique/liens résolus; dépôt parent; séparation des données; chemins permis un par un; sauvegarde préalable; ajout sélectif; absence des opérations Git mutatrices interdites. Cette révision ne réalise pas un nouvel audit D2 et ne lève pas sa réserve.
- D8 doit fixer la sémantique des deux formats, schéma, chemins, référence/checkpoint de confiance et règle de reconstruction.
- D9 doit nommer le mainteneur et fixer les permissions avant première écriture.
- D14, le périmètre, le reviewer indépendant et les interdictions de cumul de rôles sont à déclarer pour les enregistrements concernés.
- L’ouverture de Lot 3 dépend des conditions C8 §5.2 et d’une autorisation propriétaire explicite. La présente proposition ne constitue ni cette ouverture, ni une permission d’écriture.
- Aucun Registry, répertoire `sxag/registry/`, run, artefact persistant, tag ou release n’est créé par cette proposition.

## 12. Vérification finale de la V1 et journal de changements

### 12.1 Recherche bornée de V1

Recherche finale limitée aux chemins ECC, `agent-exchange`, `sxag/evidence` et à l’historique Git accessible (`--all`) pour ces emplacements, avec recherche de noms et références spécifiques au Lot 3, Registry, proposition et aux journaux mentionnés. **Aucun document V1 complet n’a été retrouvé.** L’historique accessible n’a révélé que des propositions/audits sans rapport avec le Registry (notamment TOOL-01). Le contenu intégral de V1 n’est pas fourni dans la demande.

En conséquence, V2.1 consolide les exigences C1–C4 de la demande, V2 visible dans la conversation et les références R8/C8/A1 accessibles. Elle **n’est pas une migration exhaustive V1→V2.1 vérifiée**. Aucun choix V1 non observé n’est inventé.

### 12.2 Journal traçable des changements depuis la V2 disponible

| Sujet | V2 disponible | V2.1 |
|---|---|---|
| D8/TOML | Un journal unique et des TOML décrits comme projections; la conformité de cette interprétation restait réservée. | Comparaison de quatre modèles; recommandation coordonnée TOML + JSONL avec fonctions explicites, PREPARE/COMMIT, détection et récupération. La conformité n’est pas déclarée avant décision D8. |
| Hash de journal | Chaîne d’événements proposée, sérialisation exacte non entièrement fixée. | Profil déterministe proposé, champs, encodage, ordre, séquences, premier hash, lignes partielles, checkpoints et limites définis; JCS explicitement non présumé. |
| D9 | Rôles techniques et possibilités de writer esquissés sans matrice complète des cinq rôles C8. | Matrice des rôles C8 1–5, acteurs techniques, incompatibilités IC-G3–G6, deux options writer et recommandation D9-A. |
| RunResult | Liste partielle des champs et distinction run/compatibilité. | Correspondance explicite avec Annexe D et champs minimums C8 §8.3; immutabilité historique et séparation des trois niveaux d’état. |

Ce tableau compare la V2 disponible dans l’échange; **il ne prétend pas décrire les différences exactes avec le document V1 introuvable**.

## 13. Décisions soumises au propriétaire

### D8 — Forme et emplacement

**Recommandation :** D8-A coordonné (catalogue `registry.toml` lié au dernier événement commis de `events.jsonl`) et protocole PREPARE/COMMIT. Il donne au TOML une fonction opérationnelle vérifiée, maintient un journal historique unique, détecte les divergences et ne revendique aucune atomicité. Le propriétaire doit confirmer que cette sémantique respecte bien C8 §6; sinon choisir D8-B et préciser l’autorité des transactions TOML/JSONL. Décider également les chemins, schéma, profil de sérialisation, checkpoint externe et récupération autorisée.

### D9 — Mainteneur et writer

**Recommandation :** D9-A, writer central unique pour l’append et le catalogue, avec rôles C8 séparés et contrôlés sur chaque périmètre. Le propriétaire désigne nommément le mainteneur, confirme l’identité attribuable, les droits techniques, les incompatibilités de rôles et les événements qui nécessitent son approbation. La permission d’écriture ne vaut jamais approbation. D9 reste ouverte.

| État requis | Statut |
|---|---|
| D8 | `OPEN — OWNER DECISION REQUIRED` |
| D9 | `OPEN — OWNER DECISION REQUIRED` |
| Ouverture du Lot 3 | `NOT AUTHORIZED` |
| Implémentation | `NOT AUTHORIZED` |
| Écriture persistante Registry | `NOT AUTHORIZED` |

## Verdict

**READY FOR OWNER DECISION** — les options D8/D9, leurs conséquences, le traitement transactionnel, les contrôles d’intégrité et les rôles sont suffisamment précisés pour arbitrage. Réserve de traçabilité maintenue : la V1 complète est introuvable; V2.1 est une consolidation des sources disponibles et non une migration exhaustive vérifiée.

Ce verdict n’ouvre pas le Lot 3 et n’autorise ni implémentation ni écriture Registry.
