# Resume public derive - preuve C06

> **Representation derivee, non originale.** Ce resume est expurge des chemins locaux, comptes techniques et identifiants d'execution. Il ne remplace pas le bundle C06 brut, conserve hors du depot public. Les empreintes SHA-256 originales sont conservees ci-dessous pour la tracabilite.

- Run C06 : `3c79f10e-d53f-43c2-bfd1-fcc11325dac6`
- Suite : `4b.1`
- Verdict : `PASS` (code 0)
- Date : `2026-12-23T19:49:18.476811+00:00`
- Commit source C06 : `aebcd8ab95f826c2c53a43465dc35616f412f09a` (propre : `False`)
- Empreinte `c06-linux-proof.json` : `afb15ebaa30a3564991e45211a8803226a4091a4029c648d746ea850692b5a48`
- Empreinte `manifest.json` : `0bf475fb08f337a4f220cc6cc7b36a15f80896b9f98f722278f2a3646d7bf386`
- Verification existante : `verify-bundle` OK, `verify_c06_bundle` = `PASS`, 14 fichiers controles, 0 erreur.

## Isolation

| Controle | Statut |
|---|---|
| I01 | PASS |
| I02 | PASS |
| I03 | PASS |
| I04 | PASS |
| I05 | PASS |
| I06 | PASS |
| I07 | PASS |
| I08 | PASS |
| I09 | PASS |
| I10 | PASS |

## Fonctionnel

| Cle | Valeur |
|---|---|
| `cases_a` | `3` |
| `cases_b` | `3` |
| `cases_c` | `0` |
| `driver_completed` | `True` |
| `driver_exit_code` | `0` |
| `e_new_events` | `6` |
| `expected_events` | `6` |
| `findings_count` | `3` |
| `unattributable` | `0` |

## Classifications

| Evenement | Type | Cas | Verdict |
|---|---|---|---|
| `0b372cbe-e52f-4eeb-a733-524ec283e59c` | `new_host` | A | PASS |
| `451b7760-ff9f-4f80-adcf-4af174864c01` | `new_host` | B | PASS |
| `733a7537-9d74-4a59-8e03-b37d2f041ae6` | `host_ports_initialized` | B | PASS |
| `bc531e13-5d64-4363-8544-eed7a462a8e7` | `new_port` | A | PASS |
| `d9b7f347-864f-41b8-9246-8467019a4826` | `host_not_observed` | B | PASS |
| `ee04f0c4-4c7f-4172-af45-baedda883087` | `mac_change` | A | PASS |

## Ligne de controle RunResult (bridge existant)

`control_row_from_proof()` produit :

```json
{
  "applicable": true,
  "evidence_ref": "sxag/evidence/lot-4b/3c79f10e-d53f-43c2-bfd1-fcc11325dac6/c06-linux-proof.json#C06",
  "id": "C06",
  "result": "PASS",
  "reviewer": "NOT VERIFIED"
}
```

Reference resolvable localement vers la preuve brute : `sxag/evidence/lot-4b/3c79f10e-d53f-43c2-bfd1-fcc11325dac6/c06-linux-proof.json#C06`

## Empreintes SHA-256 des fichiers originaux

| Fichier original (relatif au bundle) | SHA-256 |
|---|---|
| `c06-linux-proof.json` | `afb15ebaa30a3564991e45211a8803226a4091a4029c648d746ea850692b5a48` |
| `driver-evidence.json` | `a537d739f0ed4186de7d514a50f3eb1857c449f520d9fa304cdc7196746061de` |
| `driver.log` | `0a7c29d6414aad10a0d981468c27eee320e6b517662d3ac33ef9e60e5d8dcdea` |
| `launcher-observations.json` | `f82d375cae931487208d7c7b5a0afe6ae55ca9ee44a37dfb99bdda175b7d3d19` |
| `scratch/db-snapshot/c06net3c79f10e.db` | `18393002926298639fe51a02b7311974971c9cfe65068a256018e6f7636904b2` |
| `scratch/db-snapshot/c06sess3c79f10e.db` | `8d445aed503d78180acf6b577a61ed67fbefe88c7c9fea1c6dc977d5d73e31c3` |
| `scratch/db-snapshot/c06sess3c79f10e.db-shm` | `fd4c9fda9cd3f9ae7c962b0ddf37232294d55580e1aa165aa06129b8549389eb` |
| `scratch/db-snapshot/c06sess3c79f10e.db-wal` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `scratch/descendants/desc-0.json` | `c71528042b7bfc8e1f7644ade9cdbc97b997c75e180a628836d15760b18f1dd1` |
| `scratch/descendants/desc-1.json` | `2b84dd284ede941f9b04fdd9f5f46e60d3974c6d885508721e0cdc1f2d1907fe` |
| `scratch/driver-evidence.json` | `a537d739f0ed4186de7d514a50f3eb1857c449f520d9fa304cdc7196746061de` |
| `scratch/e-new-events.json` | `b8b403d49205542b9a2257824559059f17459229caca2f9da26c3d95c165d941` |
| `staging-manifest.json` | `eaddb23749977387f270c2254bc2f2ff70aa65df408a83d38af854b82188aaf9` |
| `verdict.json` | `ada4a4d57ee31730522afaa791e7e5f9d65664010d640b4a5d1a4d848eccfe1f` |
