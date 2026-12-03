# TOOL-01 L3 — Six décisions d’implémentation pour Sol

Base : R2.2, notamment C.3–C.7. Les règles ci-dessous fixent les six contrats internes ; les exemples sont des oracles à tester, pas des résultats de test. Le mandat de code reste à autoriser.

## 1. XML : à quel port peut-on attribuer quel état ?

Pour une interrogation `(cible, protocole, port)`, distinguer l’identité du port, la source de l’information et sa valeur. Matrice de projection (première ligne applicable) :

| Situation | Attribution | StateOrigin | ObservedPortState |
|---|---|---|---|
| Cible ou port certainement non demandé | `NOT_REQUESTED` | `ABSENT` | `NOT_OBSERVED` |
| Arbre inexploitable, cible non identifiable de façon unique, ou éléments concurrents pour ce port | `AMBIGUOUS` | `ABSENT` | `NOT_OBSERVED` |
| Élément TCP unique, sujet identifié, état explicite `open`, `closed`, `filtered`, `open\|filtered` et structure valide | `ATTRIBUTED` | `EXPLICIT_PORT_ELEMENT` | respectivement `OPEN`, `CLOSED`, `FILTERED`, `OPEN_OR_FILTERED` |
| Même port identifié, état `unfiltered`, non pris en charge, absent ou structure de l’état incomplète | `ATTRIBUTED` | `EXPLICIT_PORT_ELEMENT` | `UNAVAILABLE` |
| Aucun élément individuel, port dans le scope, comptabilisé seulement par `extraports` | `NOT_LISTED` | `EXTRA_PORTS_AGGREGATE` | `NOT_OBSERVED` |
| Inventaire interprétable, cible absente/down ou port non listé sans couverture agrégée établie | `NOT_LISTED` | `ABSENT` | `NOT_OBSERVED` |

Les lignes sans élément individuel sont des **projections à la demande**, jamais des émissions XML individuelles. Un hôte absent d’un inventaire lisible se distingue d’un inventaire illisible. Scope inconnu : ne pas conclure `NOT_REQUESTED` ; même un élément identifiable ne prouve pas l’appartenance au scope. Un port explicitement hors demande est un défaut de certification, pas une preuve sur la demande. Une identité de port valide ne répare pas un état mal formé. Les défauts structurels et les valeurs non reconnues restent signalés au certificateur.

**Réussite :** `443/unfiltered` conserve son attribution ; `enrich` ne peut pas adopter sa valeur. **Échec de preuve :** même `extrareasons/@ports="443"` avec un compte exact ne fournit pas `CLOSED`. **Tests :** une fixture par ligne et par état, dont F01–F04, F07, F15 ; ajouter état inconnu, doublon, hors demande, scope inconnu et agrégat avec liste exacte. Vérifier le triplet entier et l’absence de handle individuel issu d’un agrégat.

## 2. VERIFY : conserver TRUE, FALSE et UNKNOWN jusqu’au verdict

**Contrat proposé en remplacement du tuple booléen de C.6 :** `VerifyAssessment.checks` contient exactement douze `MatchValue`, dans l’ordre C.6. `TRUE` = condition établie ; `FALSE` = condition contredite ; `UNKNOWN` = information nécessaire indisponible. Une absence expressément testée est décidable (une clé sans port échoue au contrôle 1) ; elle ne prouve pas une inégalité entre deux ports (contrôle 7). Ne jamais convertir ces enums en booléens par vérité implicite.

| Contrôles R2.2 | Interprétation |
|---|---|
| 1–2 : clé TCP à port valide ; variante audit | Tests de forme/type sur objets typés : TRUE ou FALSE. Un handle d’hôte est rejeté avant l’évaluation. |
| 3–7 : session, origine/technique, cible, protocole, port | Comparer les faits connus ; différence établie → FALSE ; opérande nécessaire inconnu → UNKNOWN. Deux absences ne correspondent pas. |
| 8 : port dans la demande **et** dans le scope effectif | Deux appartenances indépendantes ; conjonction : un FALSE suffit, deux TRUE sont nécessaires, sinon UNKNOWN. Port absent ou signature absente/non canonique → appartenance UNKNOWN. |
| 9–12 : attribution, origine explicite, état CLOSED, run complet | Tester les valeurs attestées. `NOT_LISTED`, origine agrégée, `OPEN`, `INCOMPLETE` contredisent respectivement ces exigences. État `UNAVAILABLE`/`NOT_OBSERVED` → 11 UNKNOWN ; complétude `UNKNOWN` → 12 UNKNOWN ; copie connue contradictoire → FALSE et défaut de liaison. |

Pour ces conjonctions, appliquer la même règle qu’au contrôle 8. Collecter les douze résultats ; `first_failure` = premier rang **différent de TRUE**, sinon `None`. Pour FALSE garder le motif négatif C.6 ; pour UNKNOWN enregistrer `CHECK_UNKNOWN:<rang>` (pas `PORT_OUT_OF_SCOPE` sans exclusion établie). Preuve `PROVEN` ssi tous TRUE **et** liaison courante valide. Un historique invalide bloque l’éligibilité, pas une preuve courante déjà établie. Conserver séparément l’inclusion des demandes : dépassement → `REQUEST_SCOPE_EXCEEDS_INITIAL`, indécidable → `REQUEST_SCOPE_UNKNOWN`, historique réellement absent → non évaluée. Les priorités C.6 et l’effet `NONE` restent applicables.

**Réussite :** V18, même technique, demande réduite à 443, deux liaisons valides : douze TRUE, `PROVEN/ELIGIBLE`. **Échec :** demande contenant 443, scope effectif inconnu : contrôle 8 UNKNOWN, `NOT_PROVEN/NOT_ELIGIBLE`, même avec `CLOSED`. **Tests :** neuf couples de valeurs du contrôle 8 ; port absent (1 FALSE, 7/8 UNKNOWN), cycle sans session (2 FALSE, 3 UNKNOWN), scope excluant le port, état OPEN vs indisponible, V25–V27. Vérifier vecteur, premier rang, preuve, éligibilité et tous les motifs, y compris en cas de défauts simultanés.

## 3. D-07 : une limite du verdict, sans branche CLI en L3

`assess_verify_closure` évalue les observations brutes injectées. Un CONNECT→SYN attesté ajoute `D07` ; si tout le reste est valide, retourner `PROVEN / OWNER_DECISION_REQUIRED`, blockers `{D07,C28}`. Si un défaut indépendant bloque la comparaison, conserver `D07` lorsque la direction est établie, avec les motifs du défaut ; pas de C28. **Tout retour**, même `ELIGIBLE`, a `status_effect=NONE`. Aucun appel d’écriture de statut. D-07 reste la décision approuvée ; seule sa démonstration change par rapport au plan 3.2.

**Réussite :** V01 conserve la preuve de fermeture courante sans clôturer le Finding. **Échec :** V02, scope effectif antérieur disjoint : `PROVEN / NOT_ELIGIBLE`, `{D07, REL:R_SCOPE_DISJOINT}`. **Tests :** V01–V06, V18 et V27 par injection dans `tests/test_scan_comparability.py` ; vérifier effet et absence d’écriture. Régression `tests/test_verify.py` inchangée. Ces tests ne démontrent pas une garde dans la CLI livrée : ni branchement ni modification de `cli.py` en L3.

## 4. ProducerSnapshot : vérifier aussi l’identité de l’entrée extérieure

La frontière de confiance fournit `trusted` et sélectionne `expected` indépendamment des entrées présentées. Exiger `trusted.active is expected`. Dans la table du bon type de reçu, résoudre par identité, puis exiger **`trusted.current[current.receipt] is current`** ; idem **`trusted.history[previous.receipt] is previous`** si historique fourni. Reçu inconnu ou autorité absente → `CUR:issuer` / `HIST:issuer`. Reçu connu, enveloppe distincte → nouveau motif `CUR:entry` / `HIST:entry`, même si chaque champ est identique. Conserver en plus les différences de composants effectivement établies (ajustement des oracles V11–V16/V22 lorsqu’ils présentent une copie modifiée).

L’identité extérieure ne dispense pas des contrôles C.6 : request, chaîne, reçu, contexte, handle et observation par `is` ; clé/sujet par valeur canonique ; `handle.producer_context is entry.context`, `handle.observation is entry.observation`, origine et copie de complétude fidèles. Exiger le reçu historique `expected.initial` et l’ordre strict de chaîne. Historique attendu mais omis → `HIST:ref`, jamais C26. Si aucun historique n’est attendu, une entrée présentée n’est pas ignorée. Copier les **conteneurs** lors de la publication, garder les **instances** et leurs références fortes ; ni égalité structurelle ni `id()` sérialisé.

**Réussite :** extraire la ligne publiée et la présenter à la demande active conserve la liaison. **Échec :** copie champ pour champ avec le reçu original → `CUR:entry` seul, pas de preuve courante ; clone historique seul → `HIST:entry`, preuve courante préservée mais inéligible. **Tests :** ces deux clones, reçu neuf, autre demande du même Finding, deux Findings de même sujet, omission d’un historique connu, mutation du dictionnaire source après publication. Vérifier les motifs exacts et le rejet d’un snapshot choisi par le présentateur à la frontière d’appel.

## 5. TCP : terminaison, complétude du run et certificat de cible

`process_finished` exige retour normal rc=0, arbre lisible et unique `finished exit="success"`. `per_target[t].certified` exige les préconditions communes de C.7.2 (invocation liée, terminaison, technique, scope et compteurs globaux valides), **puis** les contrôles propres à `t` : hôte UP unique non expiré, éléments valides, appartenance, unicité et compte exact par hôte. `coverage_certified = commun_valide ET cibles_demandées_non_vides ET toutes_certifiées`. Le contexte TCP est `COMPLETE` ssi ce dernier booléen est vrai ; sinon appliquer la cause R2.2 (dont `INCOMPLETE` sur défaut local d’un run terminé). Chaque observation copie **la complétude du contexte**. Un défaut global invalide tous les certificats sans effacer une présence connue ; un défaut local n’invalide que sa cible. Aucun total entre hôtes ne compense un manque local.

**Réussite :** F23 : A a un `443/CLOSED` explicite, B est absente. Run terminé, couverture globale fausse ; A `UP/certified`, B `ABSENT/non certifiée`. A conserve son élément, son origine et son attribution ; sa copie `INCOMPLETE` fait échouer le contrôle 12. **Échec :** contradiction commune argv/XML : même A n’est pas certifiée. **Tests :** F01, F02 (couverture sans état individuel), F10, F22, F23 dans les deux ordres, puis B dupliquée ou expirée ; vérifier présence, défauts, certificats, copies et verdict VERIFY séparément. Une copie `COMPLETE` inventée pour A doit être refusée avant publication.

## 6. Flux d’objets : un seul résultat par invocation

| Producteur → consommateur | Objets transmis et invariant |
|---|---|
| Point d’appel → adaptateur interne | Former `InvocationEvidence` depuis l’argv effectivement transmis. Retourner ensemble cette projection et **son** `RawNmapResult`. Les chemins Finding existant et contexte reçoivent le même raw ; pas de seconde invocation. Propager `ScanInterrupted` sans fabriquer de résultat. |
| Adaptateur → émetteur | `certify_tcp_run(raw, invocation) → RunCertificate` ; construire le contexte du sous-run avec ses identifiants fournis explicitement. Depuis ce contexte, le certificat et le même XML, construire l’observation et vérifier `origin_matches_context` et la copie de complétude. OS/discovery produisent des observations hôte seulement. |
| Émetteur → coordinateur | Émettre une seule fois `ObservationHandle(context, observation)` par émission. Le coordinateur conserve l’instance dans la chaîne du sujet/Finding. Lui seul publie l’historique à la production conjointe, réserve la demande avant contrôle, puis lie le handle effectivement retourné à cette demande (§4). |
| Coordinateur → comparaison/consolidation | Fournir `pair=(chain_token, previous, current, diagnostic, chain_view)` ; `compare(pair, port) → bound` ; `enrich(pair, bound, prior) → enriched`. Exiger `bound.pair is pair` et le reçu antérieur exact si fourni. Seule une vue ultérieure peut intégrer `enriched.next_receipt`. Pas de recalcul de relation dans `enrich`. |
| Coordinateur → VERIFY | `assess_verify_closure(expected=demande, current=entrée, previous=historique_ou_None, trusted=snapshot)`. Le coordinateur joint au snapshot, dans un champ interne `verify_pair: ObservationPair` gelé, la paire construite depuis sa chaîne à l’émission du résultat. Après validation des deux liaisons et des sujets, VERIFY exige `pair.previous is previous.handle`, `pair.current is current.handle` et `pair.chain_token is expected.chain` avant `compare(pair, port)`. Écart → `CUR:ref`, aucune relation. Sans historique, pas de comparaison. Cette extension interne évite de reconstruire une chaîne depuis deux observations. VERIFY ne lit ni projection enrichie ni « dernier scan ». |

**Réussite :** deux invocations entrelacées sur le même port gardent chacune leur raw, contexte, observation, handle et demande. **Échec :** passer à `enrich` la relation de l’autre paire → `ValueError`, aucun reçu ; présenter l’autre handle à VERIFY → liaison refusée. **Tests :** fake comptant les appels, assertions `is` à chaque passage, entrelacement de deux Findings, E25/E26, handle hôte → `TypeError`, interruption sans émission. Aucun registre global, cache implicite, nouveau champ de Finding, changement de persistance, de schéma ou d’API publique.

## Décisions propriétaire — un seul examen

| Objet | Décision demandée |
|---|---|
| Mandat technique | Adopter R2.2 avec les six précisions ci-dessus : en particulier le triplet XML (§1), les douze valeurs ternaires et motifs (§2), l’identité des entrées et les oracles de copie (§4), la portée des défauts (§5) et le transport explicite (§6). Ces modifications des contrats internes ne sont pas des changements de statut produit. |
| Écarts au plan 3.2 encore soumis à accord dans R2.2 §B | Ratifier ensemble les lignes « Oui » : preuve D-07 injectée et chemins CLI protégés, retrait de `privilege_hint`, relation/scopes et reçus, certification sans attribution agrégée, traitement local/OS et absence de certificat hors TCP, protection Git aux deux bornes, ordre et réception C1–C25. Aucun assouplissement de D-07. |
| Preuve DTD | Retenir la réception avec preuve DTD officielle locale ; si indisponible, volet **non prouvé**. Une réception avec cette réserve nécessite un accord explicite. |
| C26 / C27 / C28 | Pour L3 seul : laisser le cycle de vie sans historique (C26) et la suite manuelle d’un upgrade valide (C28) ouverts ; retenir C27-C, conflit de qualité sans dominance. Aucun effet de statut, aucune préférence implicite. |
| Autorisation de démarrage | Désigner Sol, confirmer la base R2.2 + ce fichier et le responsable de la vérification indépendante prévue par R2.2. Après autorisation et préflight de préservation : **premier lot = types immuables, scopes et invariants de `core/scan_context.py` avec tests ciblés dans `tests/test_scan_context.py`**. |
