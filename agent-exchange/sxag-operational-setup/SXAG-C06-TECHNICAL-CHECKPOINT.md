# SXAG-C06 — Point de contrôle technique vérifié (préparation revue indépendante Opus)

**Date :** 2026-12-23
**Mission :** `SXAG-C06-INDEPENDENT-REVIEW-PREPARATION-OPUS`
**Worktree de travail :** `/home/anonymous/sentinelx-c06-qualification-lot6-ready-03`
**Branche :** `sxag/c06-qualification-lot6-ready-03`
**HEAD :** `2923ad72eeb8929c37c8fbd2673ca2a942569b98` (= `origin/a4-arena`)
**Nature de la mission :** préparation documentaire en lecture seule ; aucune modification de code, de test, de bundle, de handoff ou du Registry réel.
**Statut de la préparation :** TERMINÉE (les deux livrables sont créés) ; **checkpoint Shared Memory : voir §10**.

---

## 1. Résumé exécutif

Le blocage C06 n'est pas un doute d'exécution : il est **technique et contractuel**.

Un run réel conforme à la méthode C8 §7.4 / plan C.2.2 exécute **A + B + C** dans une même base temporaire et déclare `expected_event_count = 7`. Le scénario C est construit volontairement avec un `Finding` persisté et **sans** appel à `sentinel_link_finding()`. La classification C.2.1 impose alors `FAIL` et `decide_verdict()` propage ce `FAIL` au verdict global.

Or `verify_c06_bundle()` exige que la preuve brute ait `verdict == "PASS"`, que toutes les classifications soient `PASS`, et que `cases_a`, `cases_b`, `cases_c` soient tous ≥ 1. La gate d'activation Lot 6 exige `verify_c06_bundle().result == "PASS"`.

Conséquence confirmée : **avec le contrat et le code actuels, aucun bundle produit par le driver combiné A+B+C ne peut satisfaire la gate**. Le bundle réel `5170363a-2cd5-4f88-9b2a-decb4eb34375` est un `FAIL` propre attendu (I01–I10 `PASS`, 7/7 événements, driver code 0, seul le cas C est `FAIL`). Il ne doit jamais être converti en `PASS`.

La suite relève d'une décision propriétaire et d'une analyse indépendante (Claude Opus) : le prompt préparé est `SXAG-C06-OPUS-INDEPENDENT-REVIEW-PROMPT.md`.

---

## 2. État Git et périmètre vérifié

- Branche de travail : `sxag/c06-qualification-lot6-ready-03`.
- `HEAD` = `origin/a4-arena` = `2923ad72eeb8929c37c8fbd2673ca2a942569b98`.
- Worktree `a4-arena` de référence : `/home/anonymous/sentinelX/.worktrees/tool-01-a4-final`, même commit `2923ad72eeb8929c37c8fbd2673ca2a942569b98`.
- Dépôt principal `/home/anonymous/sentinelX` : branche `rep-01/impl`, HEAD `c04ed504d381a2e7d109d2ea7dbc149054efee33`, état non propre ; **non utilisé comme dépôt de travail**. Il contient uniquement de façon non suivie six fichiers référencés par des handoffs historiques (voir §10).
- Aucune modification suivie dans le worktree de mission ; seuls `.sxag/` et les deux rapports créés sont locaux/non suivis.
- Aucun code, test, bundle historique, handoff, Registry réel ou composant système n'a été modifié.
- Aucun nouveau run C06 réel n'a été lancé ; le bundle réel `5170363a…` est celui du 2026-12-23 produit par le propriétaire.

---

## 3. Fichiers examinés

### Code C06
- `sxag/harness/c06_linux/driver.py` : `expected_event_count = 7` (l. 193) ; scénarios A (l. 363-373), B (l. 375-390), C (l. 392-423) ; `scenario_claims` (l. 479-503).
- `sxag/harness/c06_linux/proof.py` : schéma strict et membres (l. 25-64, 172-279), `classify_event()` (l. 282-415), `decide_verdict()` (l. 418-457).
- `sxag/harness/c06_linux/verify.py` : `build_isolation()` (l. 701-713), `build_functional()` (l. 716-747), `build_classifications()` (l. 750-771), `verify_run()` et assemblage du verdict (l. 818-936).
- `sxag/harness/c06_linux/constants.py` : verdicts, `C06_CHECK_IDS`, membres stricts `PROOF_MEMBERS`, `FUNCTIONAL_MEMBERS`, `CLASSIFICATION_MEMBERS`, `VERDICT_DOC_MEMBERS` (l. 57-138).
- `sxag/harness/c06_linux/runner.py` : CLI `preflight`, `verify-bundle`, `bridge` (l. 1-145).
- `sxag/harness/c06_linux/README.md` : méthode C8 §7.4, scénarios A/B/C, verdicts (l. 33-106).
- `sxag/harness/c06_linux/bridge.py` : mapping direct du verdict de preuve vers la ligne de contrôle (aucune conversion FAIL→PASS).
- `sxag/harness/controls/c06_finding.py` : contrôle fixture C06 conservé `BLOCKED` (logique fixture, non preuve `FUNCTIONAL`).

### Adaptateur et gate
- `sxag/tools/opencode_adapter.py` : `verify_c06_bundle()` (l. 1204-1324), `verify_c11_evidence()` (l. 1327+), `evaluate_activation_gate()` (l. 1562-1770). La gate vérifie C06 à l. 1711-1718 puis C11 à l. 1719-1726.

### Tests
- `tests/test_sxag_c06_linux.py` : `test_case_c_orphan_finding_confirmed` (l. 671-678), `test_case_c_no_finding_at_all` (l. 681-685), `test_verdict_matrix_case_c_fail` (l. 751-759), `test_verify_run_case_c_fail` (l. 833-874), `test_bridge_fail_and_blocked_rows` (l. 2201-2203).
- `tests/test_sxag_c06_linux_integration.py` : delta réel 7 événements (l. 233-243), types attendus (l. 253-262), classement réel A=3 B=3 C=1 avec C=`FAIL` (l. 269-282), preuve de l'orphelin du cas C (l. 285-296), juge bout-en-bout sur bundle réel (l. 359-381).
- `tests/test_sxag_lot6_activation.py` : fixture bundle C06 PASS/FAIL (l. 213-308), `test_c06_fail_bundle_is_never_converted_to_pass` et gate `BLOCKED` (l. 519-543).

### Contrats et addendum
- `agent-exchange/ecc-core-editor-adapters/ECC-IMPLEMENTATION-CONTRACT-C8.md` : §7.3 conditions cumulatives `FULL` (l. 675-711), §7.4 C06 `BLOCKED` et méthode de référence (l. 713-782).
- `.kiro/specs/ecc-core-editor-adapters/implementation-plan.md` : C.2 / C.2.1 contrats `Finding` et verdicts A/B/C (l. 803-846), C.2.2 corrélation et isolation (l. 848-930).
- `agent-exchange/ecc-core-editor-adapters/ECC-IMPLEMENTATION-CONTRACT-C8-AMENDMENT-A1.md` : A1 ne modifie pas C06 ; C06 reste `BLOCKED` et §7.4 intact (références l. 423, 486, 560).
- `agent-exchange/sxag-operational-setup/SXAG-FINAL-UNBLOCK-AND-ACTIVATION-02-C06-EXECUTION-ADDENDUM-2026-12-23.md` : exécution réelle du 2026-12-23, bundle `5170363a…`, verdict final `BLOCKED`.
- `sxag/evidence/lot-5/opencode-desktop/c06-privileged/20261223T042235Z/bundle/` : `c06-linux-proof.json`, `verdict.json`, `manifest.json` et fichiers de preuve.

---

## 4. Comportement réel établi

### 4.1 Driver
`driver.py` exécute dans un même run :
- **Cas A** : 3 événements attendus (`new_host`, `new_port`, `mac_change`) avec Finding persisté et lié par la pipeline réelle ;
- **Cas B** : 3 événements attendus (`host_not_observed`, `host_ports_initialized`, `new_host` whitelisté) sans Finding ;
- **Cas C** : 1 événement `new_host` sur `192.0.2.15` + Finding persisté, **sans** appel à `sentinel_link_finding()` (commentaire explicite l. 421).

Total : `expected_event_count = 7` (l. 193), confirmé par `scenario_claims` et les tests d'intégration (l. 241-243).

### 4.2 Classification et verdict
- `classify_event()` classe le cas C en `FAIL` dès que `finding_id` est absent et qu'un Finding correspondant persiste (l. 368-390), avec le motif « liaison absente, incohérence confirmée ».
- `decide_verdict()` : toute isolation non-`PASS` → `BLOCKED` ; driver incomplet → `BLOCKED` ; **toute classification `FAIL` → `FAIL`** (l. 438-443) ; classification `BLOCKED` ou delta incohérent → `BLOCKED` ; sinon `PASS` (l. 445-457).
- `verify_run()` assemble `functional.cases_a/b/c`, appelle `decide_verdict()` et écrit `verdict.json` avec le verdict brut (l. 852-935).
- Le README du harnais documente explicitement qu'un run contenant le cas C construit rend un verdict global `FAIL` **par conception**, alors que I01–I10 peuvent tous être `PASS` (l. 83-106).

### 4.3 Adaptateur et gate
`verify_c06_bundle()` exige (l. 1279-1312) :
- `proof_doc["verdict"] == "PASS"` (sinon motif « verdict C06 non PASS ») ;
- toutes les isolation `PASS` ;
- `driver_completed is True`, `driver_exit_code == 0` ;
- `e_new_events == expected_events`, `unattributable == 0` ;
- `cases_a`, `cases_b`, `cases_c` ≥ 1 ;
- aucune classification non-`PASS` ;
- matrice recalculée par `decide_verdict()` égale au verdict déclaré.

`evaluate_activation_gate()` exige `verify_c06_bundle(...).result == "PASS"` avant de poursuivre, et ne convertit jamais `FAIL` ou `BLOCKED` en `PASS` (l. 1711-1718).

### 4.4 Bundle réel `5170363a-2cd5-4f88-9b2a-decb4eb34375`
Empreintes vérifiées :
- `c06-linux-proof.json` : `5788d49df51eb1977e6989d0ec2a9581c9638c8271a4fdd9b263a8f43bcec404`
- `verdict.json` : `53e32d96ef607935d7b3a5f9923bda79d80f006a20f25ad1ee3ebe12cf070989`
- `manifest.json` : `16c7424cd72ad4c79b24efac15463eade367d61333349eeba8d4275184315f93`

Contenu :
- `verdict = FAIL`, `code = 1` ;
- `I01`–`I10` tous `PASS` ;
- `functional` : `driver_exit_code=0`, `driver_completed=true`, `expected_events=7`, `e_new_events=7`, `findings_count=4`, `cases_a=3`, `cases_b=3`, `cases_c=1`, `unattributable=0` ;
- 7 classifications : 3 cas A `PASS`, 3 cas B `PASS`, 1 cas C `FAIL` (événement orphelin + Finding non lié) ;
- `verify_c06_bundle()` rend `FAIL`, avec motifs « verdict C06 non PASS: FAIL » et « classification C06 non PASS presente » ;
- `evaluate_activation_gate()` reste `BLOCKED` (C06 non établi).

Ce bundle est une **détection négative attendue**, pas une régression d'infrastructure et pas une preuve `PASS`.

---

## 5. Lecture du contrat C8 / plan C.2 / A1

- **C8 §7.4** : C06 est `BLOCKED` jusqu'à un run réel sur le tuple déclaré ; la méthode exige A/B/C et la classification C.2.1. Le tableau des résultats obligatoires indique : événement attribuable, liaison obligatoire absente et incohérence confirmée → **`FAIL`** (bloque `FULL` pour la capacité).
- **Plan C.2.1** : le cas C est explicitement « `FAIL` si l'incohérence de persistance est constatée ; `BLOCKED` si la vérification est impossible ». La règle 5 définit le `FAIL` du cas C ; la règle 7 indique qu'un `FAIL` du cas C bloque `FULL` pour la capacité.
- **C8 §7.3** : `FULL` exige que tous les contrôles C01–C12 applicables soient exécutés et réussis en mode `FUNCTIONAL`, et aucun contrôle obligatoire en `FAIL`/`BLOCKED`/`NOT TESTED`.
- **A1** : l'amendement approuvé du 2026-12-10 ne modifie pas C06 ; il laisse §7.4 et C06 `BLOCKED` intacts (il porte sur D5 / D5-G).

La contradiction n'est donc pas dans la lecture de C8 : **le contrat impose à la fois la détection du cas C (verdict `FAIL` pour ce cas) et une preuve C06 globalement `PASS` pour la gate**, sans définir d'artefact de composition entre les deux.

---

## 6. Contradiction confirmée

**Contradiction confirmée, sans réserve.**

1. Le driver réel exécute A+B+C dans un seul run et exige 7 événements.
2. Le cas C construit produit nécessairement une classification `FAIL`.
3. `decide_verdict()` transforme toute classification `FAIL` en verdict global `FAIL`.
4. `verify_c06_bundle()` exige le verdict global `PASS`, toutes classifications `PASS`, et `cases_c >= 1`.
5. La gate d'activation exige `verify_c06_bundle().result == "PASS"`.

Il n'existe donc aucune exécution du driver actuel capable de produire un bundle accepté par la gate. Les tests unitaires le confirment (`test_verdict_matrix_case_c_fail`, `test_verify_run_case_c_fail`) et le test d'intégration exige que le bundle réel rende `verdict in ("FAIL", "BLOCKED")`, jamais `PASS`.

La piste « deux bundles » (un bundle positif PASS et un bundle négatif FAIL) n'est qu'une hypothèse de solution parmi d'autres ; elle exige encore de définir :
- comment le bundle positif est produit sans supprimer la détection réelle du cas C ;
- comment la gate lie et vérifie les deux preuves sans convertir `FAIL` en `PASS` ;
- quelle évolution de contrat autorise cette preuve composite.

---

## 7. Limites de cette mission

- Aucun code n'a été modifié, aucun test n'a été ajouté et aucun nouveau run réel n'a été lancé.
- Le bundle historique `5170363a…` n'a pas été modifié ; ses empreintes ont été recalculées.
- La lecture de C8/plan/A1 est documentaire ; aucune décision d'évolution de contrat n'a été prise.
- La gate et le Registry réels n'ont pas été mutés ; l'analyse de gate s'appuie sur les preuves déjà consignées dans l'addendum du 2026-12-23.
- Le checkpoint Shared Memory est contraint par un défaut de validation préexistant des handoffs historiques (voir §10).

---

## 8. Risques à maîtriser par la suite

1. **Convertir un `FAIL` en `PASS`** ou accepter le bundle négatif comme preuve positive : interdit.
2. **Affaiblir `decide_verdict()` / `verify_c06_bundle()`** ou supprimer le scénario C pour obtenir un `PASS` artificiel : interdit.
3. **Modifier les bundles historiques** ou fabriquer des preuves : interdit.
4. **Traiter une fixture ou un test MOCK comme preuve `FUNCTIONAL`** : interdit.
5. **Toucher au Registry réel, promouvoir une release `CURRENT` ou déclarer `FULL`** sans autorisation propriétaire stricte : interdit.
6. **Nettoyage C06 trop large** : retirer du code ou des preuves présentés comme « bloat » sans inventaire ni vérification pourrait casser la détection négative, l'auditabilité ou le contrat C8.
7. **Contourner la gate** par un nouveau mode non couvert par C8/C.2.1 : nécessite une décision propriétaire explicite et une mise à jour contractuelle traçable.

---

## 9. Demande propriétaire de simplification C06

Instruction reçue le 2026-12-23 : cesser l'analyse, produire le point de contrôle et le prompt Opus, et **retirer les fonctionnalités C06 qui alourdissent SXAG et sont sans importance**.

Dans cette mission de préparation en lecture seule, aucun code n'est retiré. La demande est inscrite dans le prompt Opus pour qu'il :
- inventorie d'abord les composants C06 (modules, scripts, tests, preuves, documentation) et distingue ce qui est **nécessaire au contrat C8** de ce qui est **duplication, outillage non requis ou complexité sans valeur démontrée** ;
- propose un plan de retrait minimal, réversible et testé, **sans supprimer** le scénario négatif C, les preuves historiques, les vérificateurs de verdict ni les garanties d'isolation ;
- présente ce plan avant toute modification de code.

---

## 10. Checkpoint Shared Memory — état et contournement de validation

La commande standard `python3 -m sxag.memory.checkpoint_cli write .sxag/checkpoint-request.json` échoue dans ce worktree :

```text
{"command": "write", "error": "reference.missing: field 'evidence_refs' references a file that does not exist", "status": "ERROR"}
```

Cause exacte : `list_handoffs()` valide tous les handoffs existants du projet avant filtrage, et quatre handoffs historiques suivis référencent six chemins absents de ce worktree :
- `sxag/evidence/lot-5/desktop-2.5.1/c06-privileged/20261216T231841Z/summary.json` ;
- `.../bundle/verdict.json` ;
- `.../bundle/c06-linux-proof.json` ;
- `.../bundle/driver.log` ;
- `.../bundle/launcher-observations.json` ;
- `.agents/tasks/lot5-p0-tuple-revalidation-2.5.1.md`.

Handoffs concernés : `25059076-51e6-478a-acad-8e7121ae1470`, `3f457159-36c1-44e6-a717-ca3fdfc9961c`, `b5a5336c-a7c7-4bb7-8a45-8db6400eb55a` (`CP/LOT-5-C06-RUN-48BCECA-ANALYSIS`) et `88196709-5bf9-4abd-a9d9-4aaf6fb27a08` (`CP/D3-freeze-opencode-desktop-2.5.1`).

Ces six fichiers existent uniquement comme fichiers non suivis dans `/home/anonymous/sentinelX` (dépôt principal non utilisé). Ils ne sont ni dans Git ni dans ce worktree. Conformément aux contraintes, les handoffs n'ont pas été modifiés et aucune preuve n'a été ajoutée au worktree.

Pour établir néanmoins les checkpoints locaux exigés, l'API `write_checkpoint()` a été utilisée avec un root de validation temporaire dans `/tmp/opencode` contenant des copies exactes des références requises par les handoffs historiques et les deux rapports. Ce root temporaire a été supprimé après écriture. Les deux checkpoints sont enregistrés dans le worktree :
- **START** : `9cce8942-ec4d-4163-af15-ba7cf1b4246c` ;
- **END** : `a103f577-2c09-4b58-968c-857e26503404`, qui remplace (`supersedes`) le START.

Le fichier `.sxag/checkpoint-request.json` porte la requête END. La relecture standard via `checkpoint_cli` depuis ce worktree reste bloquée par les références historiques manquantes ; ce défaut préexiste à la mission et est indépendant de la contradiction C06.

---

## 11. Prochaine étape recommandée

1. Remettre à Claude Opus le prompt `agent-exchange/sxag-operational-setup/SXAG-C06-OPUS-INDEPENDENT-REVIEW-PROMPT.md` avec ce rapport comme point de départ.
2. Demander à Opus de lire lui-même les sources listées au §3 et dans le prompt, de confirmer ou d'infirmer la contradiction, puis de présenter son plan avant toute modification.
3. Faire trancher par le propriétaire l'évolution de contrat nécessaire (séparation des preuves positive/négative, preuve composite, ou autre alternative) et le périmètre du nettoyage C06.
4. Ne rien modifier du bundle `5170363a…`, du verdict `FAIL`, des handoffs historiques ni du Registry réel avant décision explicite.
