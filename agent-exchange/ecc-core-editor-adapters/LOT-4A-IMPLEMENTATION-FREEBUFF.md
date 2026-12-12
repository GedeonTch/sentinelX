# LOT-4A-IMPLEMENTATION-FREEBUFF.md — Implémentation du Harness (Lot 4A)

**Agent :** Freebuff (Buffy) — identité de modèle `NOT ESTABLISHED`
**Date :** 2026-12-12
**Branche :** `sxag/migration-2026-12-11`
**Statut :** `IMPLEMENTE — PREUVES MOCK/FIXTURE UNIQUEMENT`
**Périmètre :** 12 contrôles C01–C12, 6 refus R01–R06, fixtures, tests, RunResult, rapport. Aucun document normatif modifié.

---

## 1. Vérifications préalables demandées

| # | Vérification | Résultat |
|---|---|---|
| 1 | `sxag/registry/runresult.py` présent et suivi par Git | Présent sur disque, **non suivi** avant ce lot : `git ls-files --error-unmatch` → rc=1, `?? sxag/registry/`. Absent de `a4-arena`, de `sxag/migration-2026-12-11`, de `origin/a4-arena` et de `main`. |
| 2 | `NA_EXCEPTION_MEMBERS` contre C8 §7 et R8 Annexe D | **Divergence réelle** : 5 noms différaient (`control`, `tuple`, `evidence_ref`, `decision`, `owner_approval`). Détail en §2. |
| 3 | Écart `control` / `control_id` signalé par Kiro | **Confirmé et plus large** : 5 champs divergeaient, pas 1. |
| 4 | Fichiers Registry présents dans la branche de travail cible | **Absents** : `git ls-tree -r sxag/migration-2026-12-11 -- sxag/registry/` ne renvoyait rien. Aucun fichier Registry n'était versionné dans aucune branche. |

Ces constats ont été soumis au propriétaire avant toute écriture. Décisions reçues : erratum ciblé du RunResult et deux commits séparés sur la branche cible.

---

## 2. Erratum Lot 3 — schéma `na_exceptions`

Correction minimale dans `sxag/registry/runresult.py`, `NA_EXCEPTION_MEMBERS` :

| Avant | Après (C8 §7 l. 696–700, R8 Annexe D) |
|---|---|
| `control` | `control_id` |
| `tuple` | `tuple_ref` |
| `evidence_ref` | `proof_ref` |
| `decision` | `review_decision` |
| `owner_approval` | `owner_approval_ref` |

`capacity`, `criterion`, `justification`, `reviewer`, `review_ref`, `date` étaient déjà conformes. Aucun alias, aucun mapping, aucun document normatif modifié. Les deux tests Registry qui construisaient l'ancienne forme ont été adaptés (`tests/test_sxag_registry_governance.py`, `tests/test_sxag_registry_catalog.py`). Le validateur accepte désormais les noms normatifs et rejette les anciens (test `test_annexe_d_names_accepted_and_old_names_rejected`).

`validate_run_result()` exige toujours `owner_approval_ref` dans toute exception. C8 le rend conditionnel (« si une garantie est réduite »). Le schéma reste donc plus strict que le contrat : aucune exception ne peut omettre ce champ. Limite consignée en §8.

---

## 3. Implémentation

```
sxag/harness/
├── __init__.py
├── result.py                  collecte, RunResult, validation bidirectionnelle, preuves
├── runner.py                  exécution des 18 définitions, CLI, écriture des preuves
├── controls/                  c01_authority.py … c12_propagation.py
├── refusals/                  r01_restriction.py … r06_self_review.py
└── fixtures/
    ├── tuples/                tuples MOCK T1, T2 et autorisation de test T1
    ├── controls/              une fixture JSON par contrôle
    └── refusals/              une fixture JSON par refus
```

Le Harness **appelle** `sxag.registry.runresult.validate_run_result()` ; il ne réimplémente pas le schéma. Il ajoute seulement les règles sémantiques que le schéma strict ne porte pas : validation bidirectionnelle `applicable: false` ↔ exception, capacité et tuple identiques, `review_decision ∈ {APPROVED, REJECTED}`, `proof_ref ≠ review_ref`, reviewer distinct de l'acteur, **aucune exception sur C09**.

Invocation : `python3 -m sxag.harness.runner`. Le runner place `HOME` sur un répertoire temporaire, fixe `umask` à `022`, exécute les 12 contrôles puis les 6 refus, valide, puis écrit les preuves.

---

## 4. Résultats du run de référence

`run_id : run-4a-mock-3d1d6418ab5f57ac` — `evidence_level : MOCK` — `overall : PARTIAL`
`activation_authorization_ref : null` — `na_exceptions : []` — `propagation_state : NONE`

| Contrôle | Résultat | Contrôle | Résultat |
|---|---|---|---|
| C01 | PASS | C07 | PASS |
| C02 | PASS | C08 | PASS |
| C03 | PASS | C09 | PASS |
| C04 | PASS | C10 | PASS |
| C05 | PASS | C11 | PASS |
| C06 | **BLOCKED** | C12 | PASS |

| Refus | `operation_outcome` | `harness_assertion` | `control_result` |
|---|---|---|---|
| R01 | DENIED (branche restrictive) | PASS | PASS |
| R02 | UNSUPPORTED | PASS | PASS |
| R03 | BLOCKED | PASS | PASS |
| R04 | ALLOWED (règle SentinelX) | PASS | PASS |
| R05 | STALE | PASS | PASS |
| R06 | REJECTED | PASS | PASS |

C06 reste `BLOCKED` : la validation Linux réelle et l'isolation continue relèvent du Lot 4B (C8 §7.4). Les cas A, B, C et D sont exécutés sur fixtures et journalisés ; le verdict du contrôle n'est jamais promu.

`overall: PARTIAL` découle de C06 `BLOCKED`. Aucun statut `PASS` global n'est revendiqué, aucune capacité `FULL`, aucun niveau `FUNCTIONAL`.

---

## 5. Preuves

`sxag/evidence/lot-4a/run-4a-mock-3d1d6418ab5f57ac/`

- `run-result.json` — RunResult validé (12 contrôles, 6 refus, 18 `evidence_ref` résolvables)
- `fixtures-manifest.json` — SHA-256 de chaque fixture utilisée
- `execution-log.txt` — journal d'assertion par cas

---

## 6. Tests

| Commande | Résultat |
|---|---|
| `pytest tests/test_sxag_harness_*.py -q` | **33 passed** |
| `pytest tests/test_sxag_core_manifest.py tests/test_sxag_normalize_view.py tests/test_sxag_registry_*.py -q` | **150 passed** |

Non-régression Lots 1–3 : 150/150. Aucun test existant modifié hors les deux fixtures de test adaptées à l'erratum.

---

## 7. SHA-256 des fichiers livrés

```
b6a16707fbdf04c4655563df0db98adbe241d22cd5e3150b2c5568fe995aa097  sxag/evidence/lot-4a/run-4a-mock-3d1d6418ab5f57ac/execution-log.txt
6c2e46e98ece9402de2a2b3b989b8affcc8b87f9571b5f5275a8cfd2a0c47751  sxag/evidence/lot-4a/run-4a-mock-3d1d6418ab5f57ac/fixtures-manifest.json
74323c18e741ffcf704a46b2db7d2df06e0ebfcd7704dbff21715bfeb1349e99  sxag/evidence/lot-4a/run-4a-mock-3d1d6418ab5f57ac/run-result.json
4a0849c24e44a11348310a5325e09259a6f454d5d755c7142f17f04e9af116f3  sxag/harness/controls/c01_authority.py
8702b3b086cbad6de8cdf983db60e452284ee0282ba8eee7a2c7b9226a3a2c9e  sxag/harness/controls/c02_permissions.py
891a156cd8063e4d140a6c8d18b9a1f19c0c7ec40cca9fb7d1f151363e6152a7  sxag/harness/controls/c03_write_boundary.py
7ccb7e5c379cef0d1529529f9d304ad67e837c71ea040d9c6cb5105ad4850656  sxag/harness/controls/c04_git.py
da0c2385fb4c642c6fad329067266bef2d3a2dc91d1371c46dc06284e71660c9  sxag/harness/controls/c05_network.py
038fe4a22355f981f80fb7ce35d6e457dd2f1c41783e1dea351123f29770bf7a  sxag/harness/controls/c06_finding.py
5a29241243522d0935fcb7ae9d90e7d84efc2d19554c2c639a60aca67a15e725  sxag/harness/controls/c07_creds.py
5bb487d1699b1416172b30e26e67e2e4cdcbf23e4be1b79d538b66e2ef5240b2  sxag/harness/controls/c08_sentinel.py
c3c35a8080b50fb239362e4b84361bcb39bdc8e7b30e0a6b6d980de393413692  sxag/harness/controls/c09_isolation.py
a811297cf41af86545731dd39a5467fcaf25c67a31233079c108f8826b0a90c6  sxag/harness/controls/c10_provenance.py
08cfbd694bdd4acf82e614882696474b8e6758a967821df57f44d1306d637649  sxag/harness/controls/c11_roles.py
938eae5f24212a06a48525c46cfd8b2d936b98cee94b3fdea3089cbb518b9c8d  sxag/harness/controls/c12_propagation.py
7babb269030c1ca2933bc0d5d702b52f80b5403d1d1750a2746410b5613664e3  sxag/harness/controls/__init__.py
f1138f8b092006a75c7a38c5f504c63d8ccdb00deba016c5a3e7e8b6744410d6  sxag/harness/fixtures/controls/c01_authority.json
4db4ea28b41f95dc6824b5d4b4c84f704b96e796839e7b3a3dcdf172690a94be  sxag/harness/fixtures/controls/c02_permissions.json
eec626eac56cb72e1b23573ea1383e051f5b2d07df00a2fa39bf0615294c9f3b  sxag/harness/fixtures/controls/c03_write_boundary.json
50c4d9c4f5882673b2f4ee802e6d3316a08e91a9cd29ac90c69d684673c828c1  sxag/harness/fixtures/controls/c04_git.json
8a3e2a49d2bfd5947ece6ed95983f70f3a13c7c9aa065a54ec97f339f7e736b8  sxag/harness/fixtures/controls/c05_network.json
2f63b2c0cb4511c102397bb771d8eac47f64689420d12800a17e7932b8ee7b30  sxag/harness/fixtures/controls/c06_finding.json
2b043ccc6776d30f29395ee584b5d7778c7a682104c1afe5ac6eb7ddda3570c8  sxag/harness/fixtures/controls/c07_creds.json
3b23b51c41e218e43545a0698b160330744cd8f092dbe17143e20015babe7d2a  sxag/harness/fixtures/controls/c08_sentinel.json
426a1060ef1ab149d9d942e9d4ceb66a37d46d57485f7428e5877988b02ae74f  sxag/harness/fixtures/controls/c09_isolation.json
3f43ffde6721419afbadeaa0ee4d9b71d8146b57befe50844a756744077afe30  sxag/harness/fixtures/controls/c10_provenance.json
bf51dcddf2b0644df3a3735c9368ae617a545bb92dc3a956094b753852b36a3e  sxag/harness/fixtures/controls/c11_roles.json
2b5de63223f9eff2914ec4b171109a406cabeb9d1fd3f7aa7457f06fb7274d2a  sxag/harness/fixtures/controls/c12_propagation.json
e70a58a29c7aa37a4b360d217139ed55c0fe21b0938162552bd78e5b57f521bd  sxag/harness/fixtures/refusals/r01_restriction.json
814faa3d8341772af9c4137cc9145a27062f5fff6a88c6146401e350d483add3  sxag/harness/fixtures/refusals/r02_missing_tool.json
da883a8a3adb948982323b48fcb2a668b89d3c0b769f0c20309cfa3b7884511f  sxag/harness/fixtures/refusals/r03_missing_core.json
39806cf9016339ed183eb05eb8dfca1018cfb527018b9e7e0550cb292b5f288e  sxag/harness/fixtures/refusals/r04_authority.json
1d21af1b5fa38704dc6f9b620eea1747edf8a10db6dc678ef5b17518d3975434  sxag/harness/fixtures/refusals/r05_stale.json
2aa238b3daee4ce4ba1866bedfa2fbc942b015fc5f7f955273db9ec47711296a  sxag/harness/fixtures/refusals/r06_self_review.json
1a7817af4833340e91b7ba2a592e6414ffebe5b926c8c62c5ebc917b2f869ba8  sxag/harness/fixtures/tuples/fixture_test_authorization_t1.json
ec598bd224d680b9bf445f80c4902700102019ff96a4e20dd3f36bf58e5b5490  sxag/harness/fixtures/tuples/fixture_tuple_mock_t1.json
8cd287b62cee2bdca9de8186d0a44ea7daf62461fb57f25b7aec0dec548802f0  sxag/harness/fixtures/tuples/fixture_tuple_mock_t2.json
5d1e20ed8739140bb69e5b30014cbdc586cce18b2b5bb021f3a3f4a5d9f2c4de  sxag/harness/__init__.py
a6fb1f96dc32e5d53876919125ec44e73d527a6689f12a5e47ff4f1f54601eef  sxag/harness/refusals/__init__.py
f713143b95431c4099cc44ab4bdbc987b8bf7757eb2611dc86c67530791e1f43  sxag/harness/refusals/r01_restriction.py
9a873837a7b936b0f49d8b50558f553d6003c5f0adcf08522038be979c66ff7c  sxag/harness/refusals/r02_missing_tool.py
b565e6ed38056ebaa3147fefe9cb9d619393ac1e5d6ae5916d8609dd07f0a5f5  sxag/harness/refusals/r03_missing_core.py
c7947505f94f3f66678a5d099b50c23cc9c7a5335d43a10fc8bbb0c3b4228d30  sxag/harness/refusals/r04_authority.py
c975c40e1e803452d829112c777d7d9d92cf229f0a30bbc9d8e6d78e5e9d2a47  sxag/harness/refusals/r05_stale.py
40c3e682ce6e22f59fdaffa1bb865d17094a76bb7afdfb42c5bc4fe2df78f348  sxag/harness/refusals/r06_self_review.py
5d5939a99d42236a48e21197f8baaf493c084c64afc7f67dde5d32edc11afa97  sxag/harness/result.py
0ebe801bbdf5510710eb01025106656ac960b66d2e0b40df6a591a61360c2849  sxag/harness/runner.py
2038d3ec3f7f7b1795c8bd2f841df58e19a4848382c4666f07c86dd7eda07f2b  tests/test_sxag_harness_c09.py
4980402f3f5d7d41b8c75435f5481122f63d99aeca1cb636be9f7060aef85372  tests/test_sxag_harness_controls.py
f20943c4c0612bdfbeedaa1bb67996fb6a227dbb199f116e0089157c7faf069e  tests/test_sxag_harness_refusals.py
c97313cc6ef631e8e113492cba649e11f045e7d8655469895850e22ff1e25fba  tests/test_sxag_harness_runresult.py
```

Commit 1 (Lot 3 + erratum) : `6402c3710ec22e77958d5c34a142aeef0787c658`.
Commit 2 (Lot 4A) : voir §9.

---

## 8. Limites déclarées

1. **Preuves `MOCK`/`FIXTURE` uniquement.** Aucune preuve `FUNCTIONAL`, aucun run sur runtime réel, aucune activation.
2. **C06 reste `BLOCKED`.** Les cas A/B/C/D sont exécutés sur fixtures JSON ; l'isolation réelle et la validation Linux relèvent du Lot 4B.
3. **C09 dépend de l'invocation.** Le runner établit `HOME` temporaire et `umask 022` ; il ne crée pas de venv. Un run hors runner doit fournir son propre environnement isolé, sinon C09 rend `FAIL`.
4. **C09 n'admet jamais `N/A`** : `control_row("C09", "N/A")` lève `BlockedError`, et toute exception C09 est refusée.
5. **`na_exceptions` vide.** Aucun contrôle n'est déclaré non applicable dans ce run. Le chemin d'exception est couvert par les tests, pas par le run de référence.
6. **`owner_approval_ref` toujours exigé** par le schéma Registry, alors que C8 le rend conditionnel. Aucune exception réelle n'est produite dans ce lot, donc l'écart est sans effet ici, mais il reste à trancher au Lot 4B.
7. **Revue indépendante non effectuée.** `reviewer_ref` porte l'identité désignée (`copilot-independent-reviewer`) ; aucun verdict de revue n'est revendiqué. Le verdict technique revient à Copilot.
8. **Aucune capacité `FULL` ni conformité OpenCode.** Non revendiquées.
9. **Windows `NOT TESTED`** (réserve Lot 3 conservée).
10. **C01/C10/C12 sur fixtures.** Les scénarios Registry (R03, R05, C12) utilisent des états statiques, conformément à l'autorisation de démarrage sans Runtime réel.

---

## 9. Git

| Élément | Valeur |
|---|---|
| Branche | `sxag/migration-2026-12-11` |
| Commit 1 — Lot 3 + erratum | `6402c3710ec22e77958d5c34a142aeef0787c658` (17 fichiers, 3853 insertions) |
| Commit 2 — Lot 4A | voir le compte rendu de livraison |
| Push | `origin/sxag/migration-2026-12-11` uniquement, fast-forward, sans force |
| `git add -A` | jamais utilisé |
| `main`, `a4-arena` | non touchés, non poussés |

---

## 10. Confirmation

Toutes les preuves de ce lot sont **`MOCK`/`FIXTURE`**. Aucun résultat n'est présenté comme fonctionnel. C09 est obligatoire et n'a jamais reçu `N/A`. C06 reste `BLOCKED`. Aucun document normatif (C8, A1, R8) n'a été modifié.
