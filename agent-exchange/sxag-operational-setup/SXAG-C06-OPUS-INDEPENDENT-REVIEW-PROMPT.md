# SXAG-C06 — Prompt de revue indépendante pour Claude Opus

**Date :** 2026-12-23
**Destinataire :** Claude Opus (reviewer indépendant)
**Émetteur :** préparation `SXAG-C06-INDEPENDENT-REVIEW-PREPARATION-OPUS`
**Rapport de référence à lire d'abord :** `agent-exchange/sxag-operational-setup/SXAG-C06-TECHNICAL-CHECKPOINT.md`

---

## 1. Rôle et indépendance

Tu es Claude Opus, reviewer technique indépendant. Tu ne reprends pas les conclusions du rapport comme des instructions : tu dois les vérifier toi-même dans les fichiers et le bundle réel. Tu n'as pas participé à l'implémentation C06. Ton verdict technique n'est ni une acceptation de lot, ni une autorisation d'activation.

Tu dois commencer par une **analyse indépendante** et présenter un **plan d'implémentation** avant toute modification de code.

---

## 2. Mission

Analyser le blocage C06 actuel, confirmer ou infirmer la contradiction entre :

- le run réel combiné A+B+C qui produit un verdict global `FAIL` à cause du cas C construit ;
- les exigences de `verify_c06_bundle()` et de la gate d'activation Lot 6 qui exigent un bundle sémantiquement `PASS` avec `cases_c >= 1` et toutes les classifications `PASS`.

Puis proposer une solution technique conforme, et un plan de nettoyage des fonctionnalités C06 volumineuses et sans importance demandé par le propriétaire.

---

## 3. État Git et périmètre de travail

- Worktree : `/home/anonymous/sentinelx-c06-qualification-lot6-ready-03`
- Branche : `sxag/c06-qualification-lot6-ready-03`
- HEAD et `origin/a4-arena` : `2923ad72eeb8929c37c8fbd2673ca2a942569b98`
- Aucune modification suivie n'existe dans ce worktree ; seuls les livrables documentaires et `.sxag/` sont locaux/non suivis.
- Le dépôt principal `/home/anonymous/sentinelX` n'est pas le dépôt de travail ; ne pas l'utiliser ni l'altérer.
- Aucun nouveau run privilégié, aucune écriture dans le Registry réel et aucune activation ne sont autorisés dans cette phase d'analyse.

---

## 4. Fichiers et extraits à lire pour comprendre le bug

### Point de départ
1. `agent-exchange/sxag-operational-setup/SXAG-C06-TECHNICAL-CHECKPOINT.md` (rapport vérifié de préparation).
2. `agent-exchange/sxag-operational-setup/SXAG-FINAL-UNBLOCK-AND-ACTIVATION-02-C06-EXECUTION-ADDENDUM-2026-12-23.md` (exécution réelle du 2026-12-23, bundle `5170363a…`).

### Code du harnais C06
3. `sxag/harness/c06_linux/driver.py` : `expected_event_count = 7` (l. 193), scénarios A/B/C (l. 363-423), `scenario_claims` (l. 479-503).
4. `sxag/harness/c06_linux/proof.py` : schéma strict (l. 172-279), `classify_event()` (l. 282-415, notamment cas C l. 368-390), `decide_verdict()` (l. 418-457).
5. `sxag/harness/c06_linux/verify.py` : `build_isolation()` (l. 701-713), `build_functional()` (l. 716-747), `build_classifications()` (l. 750-771), assemblage du verdict (l. 818-936).
6. `sxag/harness/c06_linux/constants.py` (l. 57-138) : membres stricts et verdicts.
7. `sxag/harness/c06_linux/README.md` (l. 33-106) : méthode, scénarios A/B/C, verdict global `FAIL` par conception.
8. `sxag/harness/c06_linux/runner.py` : CLI `preflight`, `verify-bundle`, `bridge`.
9. `sxag/harness/c06_linux/bridge.py` et `sxag/harness/controls/c06_finding.py`.

### Adaptateur, gate et tests
10. `sxag/tools/opencode_adapter.py` : `verify_c06_bundle()` (l. 1204-1324), `evaluate_activation_gate()` (l. 1562-1770, exigence C06 l. 1711-1718).
11. `tests/test_sxag_c06_linux.py` : cas C et matrice (l. 671-685, 751-759, 833-874), pont (l. 2193-2203).
12. `tests/test_sxag_c06_linux_integration.py` : 7 événements (l. 233-243), classement réel A=3 B=3 C=1 FAIL (l. 269-296), juge bout-en-bout (l. 359-381).
13. `tests/test_sxag_lot6_activation.py` : fixture PASS/FAIL (l. 213-308), non-conversion FAIL→PASS et gate `BLOCKED` (l. 519-543).

### Contrat et plan
14. `agent-exchange/ecc-core-editor-adapters/ECC-IMPLEMENTATION-CONTRACT-C8.md` : §7.3 (l. 675-711), §7.4 C06 (l. 713-782), §11 (l. 920-952).
15. `.kiro/specs/ecc-core-editor-adapters/implementation-plan.md` : C.2 / C.2.1 (l. 803-846), C.2.2 (l. 848-930).
16. `agent-exchange/ecc-core-editor-adapters/ECC-IMPLEMENTATION-CONTRACT-C8-AMENDMENT-A1.md` : vérifier que A1 n'altère pas C06 (l. 423, 486, 560).

### Bundle réel à inspecter (lecture seule)
17. `sxag/evidence/lot-5/opencode-desktop/c06-privileged/20261223T042235Z/bundle/c06-linux-proof.json`
18. `.../bundle/verdict.json`
19. `.../bundle/manifest.json`
20. Les autres fichiers du bundle utiles à la vérification (`driver-evidence.json`, `driver.log`, `launcher-observations.json`, `scratch/db-snapshot/*`, `manifest.json`).

Le bundle `5170363a-2cd5-4f88-9b2a-decb4eb34375` est brut `FAIL` (code 1) : I01–I10 `PASS`, driver code 0, 7/7 événements, 4 Findings, 3 A `PASS`, 3 B `PASS`, 1 C `FAIL`. C'est une détection négative attendue, jamais un `PASS` à convertir.

---

## 5. Faits déjà établis (à vérifier, pas à subir)

- Le driver combiné produit 7 événements : 3 A, 3 B, 1 C.
- Le cas C est construit sans `sentinel_link_finding()` ; `classify_event()` le classe `FAIL`.
- `decide_verdict()` propage toute classification `FAIL` en verdict global `FAIL`.
- `verify_c06_bundle()` exige `verdict == "PASS"`, toutes les classifications `PASS`, et `cases_a/b/c >= 1`.
- La gate exige `verify_c06_bundle().result == "PASS"` et `verify_c11_evidence().result == "PASS"`.
- Aucun bundle positif `PASS` n'existe ; le bundle réel disponible est `FAIL` et le bundle historique `48bcecae…` est également `FAIL`.

---

## 6. Contraintes d'immuabilité absolues

Tu ne dois **jamais**, dans cette mission d'analyse et dans toute implémentation ultérieure sans décision propriétaire explicite :

1. convertir un verdict `FAIL` en `PASS` ;
2. modifier les bundles historiques ou le bundle réel `5170363a…` ;
3. affaiblir `decide_verdict()` ou `verify_c06_bundle()` pour faire passer un `FAIL` ;
4. supprimer le scénario négatif C ou le rendre inopérant ;
5. traiter une fixture, un test `MOCK` ou une lecture de code comme preuve `FUNCTIONAL` ;
6. modifier le Registry réel, promouvoir une release `CURRENT`, déclencher une activation ou déclarer `FULL` sans autorisation propriétaire stricte ;
7. modifier les handoffs historiques ou fabriquer des preuves ;
8. prétendre qu'un run `FAIL` est une validation C06 `PASS`.

Toute évolution de contrat doit être explicite, tracée et approuvée par le propriétaire.

---

## 7. Dix questions d'analyse obligatoires

Réponds à chacune avec preuves (fichiers, lignes, sorties) :

1. La contradiction entre run A+B+C `FAIL` et gate exigeant `PASS` est-elle réelle dans le code et le contrat, ou s'agit-il d'une mauvaise interprétation ?
2. Le cas C est-il un scénario de test négatif, une exigence fonctionnelle de gate, ou les deux selon C8 §7.4 / C.2.1 ? Où exactement le contrat tranche-t-il ?
3. Le bundle `5170363a…` démontre-t-il la détection attendue ou un échec fonctionnel ? Peut-on l'utiliser comme preuve pour la gate, et à quelles conditions strictes ?
4. Comment concilier l'exigence `verify_c06_bundle == PASS` avec l'exécution conjointe A+B+C dans le driver actuel ?
5. La piste « deux bundles » (positif `PASS` + négatif `FAIL`) est-elle suffisante ? Quels rôles, liens et contrôles de cohérence faut-il pour qu'elle ne permette aucune conversion ni confusion ?
6. Quelles alternatives techniques existent au-delà de « deux bundles » (séparation des modes de run, preuve composite certifiée, vérificateur de paire positive/négative, nouveau type de preuve, autre) ? Compare-les sur sécurité, simplicité, conformité C8 et effort.
7. Quelles modifications minimales de contrat, de code, de schémas et de tests sont nécessaires ? Peut-on éviter de modifier le code ou faut-il une évolution contrôlée ?
8. Quelles garanties et quels tests empêchent toute régression (notamment : `FAIL` jamais converti en `PASS`, cas C toujours détecté, bundles historiques intacts, gate bloquée sur preuve manquante) ?
9. Quelles fonctionnalités C06 alourdissent SXAG et sont réellement sans importance ? Propose un inventaire précis et un plan de retrait sans casser le contrat, les preuves ni la sécurité.
10. Quel plan d'implémentation ordonné, avec risques, rollback, critères d'acceptation et décisions propriétaire requises, proposes-tu ?

---

## 8. Piste « deux bundles » à évaluer sans s'y limiter

Analyse au minimum :
- un bundle **positif** sans cas C, produit par un mode/run distinct, qui peut être `PASS` ;
- un bundle **négatif** avec cas C construit, qui reste `FAIL` et sert de preuve de détection ;
- un mécanisme de gate qui exige explicitement les deux artefacts, vérifie leur cohérence (même tuple, même commit/version, liens croisés) et ne convertit jamais le `FAIL` brut en `PASS` ;
- les implications sur les arguments fixes du lanceur sudo, le verrou, le compte éphémère, les schémas stricts et la reproductibilité.

Ne t'arrête pas à cette seule piste : explore aussi les solutions qui évitent de multiplier les runs ou qui simplifient le harnais.

---

## 9. Demande propriétaire de simplification / nettoyage C06

Le propriétaire demande de retirer les fonctionnalités C06 qui alourdissent SXAG et sont sans importance. Avant toute suppression :
- inventorie les composants, modules, tests, scripts, preuves et documentation C06 ;
- classe chaque élément : indispensable au contrat C8 / utile à la vérification / duplication / non essentiel ;
- identifie ce qui peut être retiré ou simplifié sans supprimer la détection du cas C, les preuves historiques, les garanties d'isolation, les vérificateurs et les tests de non-conversion ;
- présente le plan de nettoyage et attends validation avant de toucher au code.

---

## 10. Méthode et livrables attendus de ta part

Commence par une **analyse indépendante** (lecture réelle des fichiers et du bundle), puis présente :

1. ton verdict motivé sur l'existence de la contradiction ;
2. tes réponses aux 10 questions ;
3. les alternatives techniques comparées ;
4. ton plan d'implémentation détaillé (fichiers, schémas, tests, migrations/contrat, risques, rollback) ;
5. le plan de nettoyage C06 ;
6. la liste des décisions propriétaire requises.

**Ne modifie aucun code avant d'avoir présenté ce plan et obtenu une autorisation explicite.**

---

## 11. Format de preuve attendu

- Cite les chemins exacts, numéros de lignes et empreintes SHA-256 recalculées.
- Sépare faits vérifiés, hypothèses et décisions proposées.
- Marque `[FIXTURE]`, `[MOCK]`, `[NOT RUN]`, `[NOT TESTED]`, `NOT VERIFIED` lorsque applicable.
- Ne présente jamais une fixture ou une analyse documentaire comme preuve fonctionnelle réelle.
- Rappelle explicitement que toute modification de contrat ou d'activation reste soumise au propriétaire.

---

## 12. Critères de sortie et interdictions finales

Ta réponse est complète seulement si :
- la contradiction est confirmée ou infirmée avec preuves directes ;
- les 10 questions ont une réponse ;
- au moins la piste « deux bundles » et une alternative indépendante sont évaluées ;
- le plan d'implémentation et le plan de nettoyage sont présentés avant toute modification ;
- aucun verdict `FAIL` n'est converti en `PASS` ;
- aucune preuve historique, aucun handoff ni le Registry réel ne sont modifiés ;
- le cas C et les garanties de non-conversion restent préservés.
