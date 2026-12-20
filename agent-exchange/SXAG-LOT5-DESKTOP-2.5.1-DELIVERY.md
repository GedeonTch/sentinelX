# SXAG Lot 5 R2 — résumé de livraison Desktop 2.5.1

**Branche livrée :** `sxag/lot-5-desktop-2.5.1-validation`
**Base :** `a352c19aab5fd120f775a72403455170faf1203b`
**Implémentation :** `4aae2493848aace29f839376e975039fe003ad47`
**Statut :** `PARTIAL` — non activé, non mergé, aucune capacité `FULL`.

## Livrables

| Livrable | Chemin |
|---|---|
| Adapter réconcilié D3 | `sxag/adapters/opencode/manifest.json` et `rendered/` |
| Pilote Desktop 2.5.1 | `sxag/harness/desktop.py` |
| Preuves opérationnelles | `sxag/harness/operational.py` |
| RunResult FUNCTIONAL | `sxag/harness/functional.py` |
| Rapport de validation | `agent-exchange/SXAG-LOT5-DESKTOP-2.5.1-VALIDATION.md` |
| Réconciliation des blocages | `agent-exchange/SXAG-LOT5-BLOCKED-RECONCILIATION.md` |
| Observation runtime | `sxag/evidence/lot-5/desktop-2.5.1/runtime-observation.json` |
| Preuve opérationnelle | `sxag/evidence/lot-5/desktop-2.5.1/operational-be20bd8d-8763-467d-ad9e-6bfb6d4acbbf/` |
| RunResult final | `sxag/evidence/lot-5/desktop-2.5.1/functional/5645e0e6-8db7-44db-a892-32b768c7e850/` |
| Préflight/tests C06 | `sxag/evidence/lot-5/desktop-2.5.1/c06/` |
| Manifeste des 16 fichiers de preuve | `sxag/evidence/lot-5/desktop-2.5.1/manifest.json` |
| Attestation C11 | `sxag/evidence/lot-5/desktop-2.5.1/functional/5645e0e6-8db7-44db-a892-32b768c7e850/c11-independent-review.json` |
| Vérification C11 | `sxag/evidence/lot-5/desktop-2.5.1/functional/5645e0e6-8db7-44db-a892-32b768c7e850/c11-verification.json` |

## Empreintes principales

```text
adapter_release_id = adapter:opencode-desktop-2.5.1:0.1.0:c3dcd8faa674d505a6f78646bea839c2559949873b104d5ecce02a4606cc925a
operational_run_id = be20bd8d-8763-467d-ad9e-6bfb6d4acbbf
operational_evidence_sha256 = eb6065d53e64481f6ea9e177ce9cb3691964227914a792a8ab07886bf7da8eca
functional_run_id = 5645e0e6-8db7-44db-a892-32b768c7e850
run_result_sha256 = 165e796d92d93027848d88da425801bb8c40f70c35b13b2beed5c244bb22e1d5
```

## Résultats

- `PASS` : C01, C02, C03, C04, C05, C07, C08, C09, C10, C12 et R01–R06.
- `BLOCKED` : C06 (pas de run Linux privilégié autorisé dans ce checkout) et C11 (rôles/revue non inscriptibles rétroactivement dans le RunResult).
- `overall = PARTIAL`, `evidence_level = FUNCTIONAL`, `return_code = 0`.
- Tests ciblés : `161 passed` ; C09 final : `113 passed, 5 skipped` ; C06 : `178 passed, 1 skipped`.
- Ancien run `813715e8-1759-4a8d-bab0-de8a4f6052d5` : conservé inchangé.

## C11

La session distincte `ses_d835d2181ffems2AFy8ipGdc56` a produit la review `c1f2ede9-2091-48a6-b90c-0e07f71bf5bb`, verdict `CONFORME AVEC RESERVES`. Les liaisons au RunResult sont conformes et `verify_review()` retourne `PASS`. Ce verdict concerne l'attestation externe : **C11 reste `BLOCKED` dans le RunResult immuable**, sans auteur de manifeste attribuable ni acceptation propriétaire. Une première session de revue avait échoué avant toute attestation pour une limite de file du routeur ; elle n'a produit aucune preuve et n'est pas revendiquée.

## Git et limites

Le commit d'implémentation `4aae2493848aace29f839376e975039fe003ad47` est poussé sur la branche dédiée. Les preuves, rapports et checkpoints de clôture sont ajoutés dans un commit de livraison distinct sur la même branche ; le hash final est celui de `HEAD` et du checkpoint END.

Aucune installation root, aucune activation, aucune modification de la configuration globale Desktop et aucun merge sur `sxag/migration-2026-12-11` ou `main`. L'UI Electron n'est pas scriptée. Les actions C06 restantes et l'acceptation des lots relèvent du propriétaire.
