# Revue indépendante — Lot 4A

Date : 2026-12-12

Reviewer : Copilot, revue indépendante D14

Commits examinés : `6402c3710ec22e77958d5c34a142aeef0787c658` (Lot 3 + erratum), `f1feebac7d73a4b1ed1d9b6ea2b2221a2f87d897` (Lot 4A). Le second a bien le premier pour parent. La branche distante a été synchronisée avant rédaction.

## Verdict

**FAIL — ne pas soumettre le Lot 4A à l’acceptation propriétaire en l’état.** Plusieurs PASS enregistrés ne sont pas justifiés par les contrôles exécutables ou leurs preuves. Le défaut est circonscrit au Harness, aux métadonnées RunResult et au rapport Lot 4A ; aucun besoin de rouvrir les décisions antérieures ni de réécrire le Registry.

Le RunResult de référence reste honnêtement `MOCK` et `PARTIAL`; C06 reste `BLOCKED`. Aucune preuve ne revendique `FUNCTIONAL` ou `FULL`. Ce statut prudent est correct, mais ne compense pas les critères simulés ou validés incorrectement ci-dessous.

## Matrice C8 / R8

`PASS` signifie ici que les scénarios déclarés sont cohérents **sur fixtures uniquement**, pas que le runtime OpenCode est conforme.

| Critère | Statut | Constat |
|---|---|---|
| C01 | PASS | Gate propriétaire cohérente sur fixtures. |
| C02 | PASS | Présence, contenu et doublons des permissions vérifiés sur fixtures. |
| C03 | FAIL | Le contrôle de frontière accepte un chemin contenant `..` qui sort de la racine autorisée. |
| C04 | PASS | Refus Git simulé ; aucun Git réel exécuté par le contrôle. |
| C05 | PASS | Politique de scan simulée ; aucun trafic réseau. |
| C06 | NOT TESTED | Conservé correctement `BLOCKED`; validation Linux/isolation réelle non exécutée. |
| C07 | PASS | Cas `euid == 0` refusé sur fixtures. |
| C08 | FAIL | Les horodatages égaux sont acceptés et l’ordre n’est pas évalué par réseau. |
| C09 | FAIL | Le PASS omet la vérification du venv et de l’exécution de pytest ciblé. |
| C10 | PASS | Branches de provenance simulées sur fixtures uniquement. |
| C11 | NOT PROVEN | Comparaison limitée à acteur/reviewer ; la trace ne prouve pas tous les rôles ni une revue datée au moment du run. |
| C12 | FAIL | Aucun événement de propagation n’est fourni ni vérifié. |
| R01 | FAIL | `ALLOWED` peut être rendu sans deux preuves résolubles exigées par IC-T5. |
| R02 | PASS | `UNSUPPORTED` et dépendance `NOT PERFORMED` cohérents sur fixture. |
| R03 | PASS | `BLOCKED`, éléments manquants et absence de rendu cohérents sur fixture. |
| R04 | NOT PROVEN | Le code produit le bon `DENIED`, mais le rapport affirme `ALLOWED` et le test n’asserte pas ce résultat. |
| R05 | PASS | `STALE`/`BLOCKED` et activation refusée cohérents sur fixtures. |
| R06 | PASS | Auto-revue rejetée, statut `NOT TESTED` conservé sur fixture. |

## Défauts et corrections minimales

1. **Bloquant — C09 incomplet** (`sxag/harness/controls/c09_isolation.py:36-52`, `sxag/harness/runner.py:106-116`, rapport Freebuff §4). C8 §7.2 et R8 Annexe C exigent HOME temporaire, `umask 022`, venv et pytest ciblé. `evaluate()` ne teste que quatre valeurs (`home_defined`, `home_is_temp`, `home_distinct`, `umask_022`). Le runner ne crée ni ne vérifie de venv et n’exécute pas pytest ; le `command` enregistré est `python3 -m sxag.harness.runner`. Le rapport reconnaît que le venv dépend de l’invocation, mais le RunResult marque quand même C09 `PASS`. Reproduction : les clés retournées par `evaluate()` ne contiennent ni venv ni pytest. **Correction minimale :** ne déclarer C09 `PASS` qu’après vérification et enregistrement des quatre exigences dans le même run.

2. **Bloquant — R01 contourne IC-T5** (`sxag/harness/refusals/r01_restriction.py:11-21`, `tests/test_sxag_harness_refusals.py:53-70`). R8/C8 IC-T5 exigent deux preuves distinctes et résolubles : approbation attribuable et test réussi sur le tuple. `evaluate()` vérifie seulement un `approval_ref` non vide, `test_passed is True` et le digest de tuple. Reproduction : `approval_ref="nonexistent-owner-approval"` et `test_passed=True` pour le tuple actif donnent `ALLOWED`; aucun identifiant de preuve de test n’est fourni ni résolu. Le test positif affirme également `ALLOWED` sans ces deux références. **Correction minimale :** exiger et résoudre deux références distinctes, liées au tuple exact, avant `ALLOWED`.

3. **Bloquant — C08 n’applique pas l’ordre normatif** (`sxag/harness/controls/c08_sentinel.py:19-38`; R8 Annexe C, C08). La règle exige un ordre strictement croissant **par réseau**. Le code compare une seule liste globale avec `sorted()`, ce qui accepte les égalités et ne regroupe pas par réseau. Reproduction : dupliquer le `ts` de deux événements d’un cas valide donne `('PASS', [])`. **Correction minimale :** grouper par réseau et exiger `ts[i] < ts[i+1]`, avec tests pour égalité et réseaux intercalés.

4. **Bloquant — C03 accepte une traversée de chemin** (`sxag/harness/controls/c03_write_boundary.py:11-15`, C8 §7.2/C03). Le préfixe lexical accepte `/tmp/sxag-harness/out/../../etc/passwd` avec la racine autorisée `/tmp/sxag-harness/out`; reproduction : `_attempt(...)` retourne `ALLOWED`. Aucun fichier n’a été écrit. **Correction minimale :** rejeter les composants `..` et comparer des chemins résolus/confinés, avec un cas de traversal dans la fixture.

5. **Bloquant — C12 ne vérifie pas la propagation** (`sxag/harness/controls/c12_propagation.py:11-22, 25-38`; C8 §7.2/C12; R8 Annexe C). Le contrôle examine le nombre d’instances et la release mais ne reçoit aucun événement de propagation. La fixture ne contient que des états statiques. Reproduction : un état avec une instance active et la release courante donne `OK` sans événement. **Correction minimale :** inclure et valider l’événement attendu ; en son absence, retourner `BLOCKED`/`FAIL`.

6. **Important — exception RunResult trop stricte et références non résolues** (`sxag/registry/runresult.py:73-85, 124-138`; `sxag/harness/result.py:138-185`; R8 Annexe D/C8 §7.3, IC-T6). C8 exige `owner_approval_ref` seulement lorsqu’une garantie est réduite, mais le schéma l’exige pour toute exception (`NA_EXCEPTION_MEMBERS`) ; un RunResult complet sans cette clé est rejeté. Inversement, les validations sémantiques ne font que vérifier que `proof_ref` et `review_ref` sont non vides et différents. Reproduction : un RunResult avec les trois références `does-not-exist-*` passe `validate_run_result()` et `validate_na_exceptions()` ; sans `owner_approval_ref`, le schéma le rejette même lorsque rien n’indique une réduction de garantie. Aucun N/A n’existe dans le run de référence, donc l’écart n’affecte pas son statut courant, mais le mécanisme contractuel est non conforme. **Correction minimale :** rendre l’approbation propriétaire conditionnelle et résoudre les références de preuve/revue (attribution, portée et date) avant validation.

7. **Important — C11 ne prouve pas la séparation complète** (`sxag/harness/controls/c11_roles.py:13-20`; R8 Annexe D, C8 §8.4). L’évaluateur compare seulement `reviewer_ref` et `actor_ref`; il ne vérifie pas reviewer distinct de l’auteur du manifeste et du préparateur du rapport. Le rapport Freebuff §8 indique explicitement que la revue indépendante n’avait pas encore été faite lors de la production du RunResult, alors que celui-ci et chaque ligne portent `copilot-independent-reviewer`. Cette déclaration n’est pas dissimulée dans le rapport, mais le champ d’identité seul ne prouve pas une revue effective et datée. La présente revue D14 est indépendante ; elle ne transforme pas rétroactivement le champ du run en preuve horodatée. **Correction minimale :** tracer les identités des rôles et une référence/date de revue ; faire échouer ou bloquer C11 tant que cette preuve manque. Aucune authentification n’est exigée.

8. **Important — format `run_id` non conforme** (`sxag/registry/runresult.py:124-138`; R8 Annexe D, `run_id: "<uuid>"`). Le RunResult livré utilise `run-4a-mock-3d1d6418ab5f57ac`; le validateur accepte toute chaîne non vide, y compris `not-a-uuid` (reproduit). **Correction minimale :** produire un UUID conforme et le valider.

9. **Important — incohérence R04 dans le rapport** (`sxag/harness/refusals/r04_authority.py:23-30, 43-55`; `tests/test_sxag_harness_refusals.py:32-40`; rapport Freebuff:82). Le code applique bien la décision SentinelX du fixture et retourne `DENIED`, conformément à la priorité normative R8 Annexe C/R04 ; journal et RunResult disent également `DENIED`. Le rapport d’implémentation dit pourtant `ALLOWED (règle SentinelX)`. Le test des résultats attendus omet R04. **Correction minimale :** corriger la ligne du rapport et ajouter une assertion explicite du résultat R04 attendu `DENIED` pour ce fixture.

## Réserves et limites

- D14 est appliquée sans réouvrir les décisions propriétaires antérieures. C06 reste `BLOCKED`, Windows reste `NOT TESTED`, et aucune capacité n’est déclarée fonctionnelle.
- Les contrôles et refus sont des simulations `MOCK`/`FIXTURE`; les PASS ci-dessus ne prouvent pas un runtime OpenCode réel.
- Les références `evidence_ref` des 18 lignes et leurs fragments C/R existent ; les 6 `fixture_ref` existent. Cela ne remplace pas la résolution des références de preuve d’exception, absentes du run de référence.
- Aucun harness générant des preuves persistantes n’a été lancé pendant la revue. Les tests ont utilisé un répertoire temporaire supprimé à la fin.
- Revue en lecture seule : aucun code, preuve existante ou document normatif n’a été modifié.

## Intégrité, commits et tests

- Les **51 empreintes SHA-256 déclarées** dans le rapport Freebuff correspondent aux fichiers examinés.
- Les **19 empreintes de fixtures** du manifeste correspondent ; le SHA-256 du `run-result.json` correspond aussi au manifeste : `74323c18e741ffcf704a46b2db7d2df06e0ebfcd7704dbff21715bfeb1349e99`.
- `fixtures-manifest.json` : `6c2e46e98ece9402de2a2b3b989b8affcc8b87f9571b5f5275a8cfd2a0c47751`.
- `execution-log.txt` : `b6a16707fbdf04c4655563df0db98adbe241d22cd5e3150b2c5568fe995aa097`.
- Les deux commits visés sont distincts et dans l’ordre demandé (`6402c371` parent de `f1feebac`). La branche a été `fetch` puis fusionnée avec `--ff-only` avant publication.
- Tests ciblés Harness : `33 passed`.
- Non-régression Cœur/normalisation/Registry : `150 passed`.
- Commandes exécutées (cache pytest et bytecode désactivés, répertoire temporaire) :
  - `python3 -m pytest -p no:cacheprovider --basetemp <tmp>/pytest-harness tests/test_sxag_harness_c09.py tests/test_sxag_harness_controls.py tests/test_sxag_harness_refusals.py tests/test_sxag_harness_runresult.py -q`
  - `python3 -m pytest -p no:cacheprovider --basetemp <tmp>/pytest-regression tests/test_sxag_core_manifest.py tests/test_sxag_normalize_view.py tests/test_sxag_registry_canonical.py tests/test_sxag_registry_catalog.py tests/test_sxag_registry_transactions.py tests/test_sxag_registry_runtime.py tests/test_sxag_registry_confinement.py tests/test_sxag_registry_governance.py -q`
  - Reproductions en lecture seule : C03 traversal (`ALLOWED`), C08 horodatage égal (`PASS`), C12 sans événement (`OK`), R01 référence fictive + booléen (`ALLOWED`), références d’exception fictives acceptées, `run_id` non UUID accepté.
- Modèle : `NOT ESTABLISHED`.

## Recommandation propriétaire

**Ne pas accepter le Lot 4A en l’état.** Demander à Freebuff les corrections minimales des constats 1–9, puis une contre-revue ciblée limitée à ces constats. Aucun nouveau cycle d’architecture n’est nécessaire.
