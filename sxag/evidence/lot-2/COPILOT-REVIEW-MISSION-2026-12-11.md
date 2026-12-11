# SXAG — Lot 2 : mission de revue independante Copilot (2026-12-11)

**Tu es le reviewer independant du Lot 2. Tu ne acceptes pas le lot.** Tu rends
un verdict technique par tache. L'acceptation appartient au proprietaire.

Contrat : `ECC-IMPLEMENTATION-CONTRACT-C8.md`, A1,
SHA-256 `a7f9e07f2943f61497de7c4b7bcf9a6e617993fb096e8ac1459c8c32e0e36639`.
Ne pas utiliser `6bbdb1ac...`.

Depot : `/home/anonymous/sentinelX`, branche `a4-arena`,
HEAD `7247806046692b281eee58b774d68d6b38f89d0b`.

## Taches bornees

| # | Tache | Verdict attendu |
|---|---|---|
| R1 | Verifier les SHA-256 des trois fichiers de code et l'absence de modification de `sxag/core/` | `PASS` / `FAIL` |
| R2 | Lire `sxag/normalize/view.py` : cinq membres, tri par `id`, omission de `core_release_id` si version non etablie, aucun champ invente | `PASS` / `FAIL` |
| R3 | Executer `python3 -m pytest tests/test_sxag_core_manifest.py tests/test_sxag_normalize_view.py -q` | `PASS` / `FAIL` |
| R4 | Verifier AC1–AC5 sur les preuves et, si possible, par execution independante | `PASS` / `FAIL` / `BLOCKED` |
| R5 | Verifier qu'aucun fichier n'est cree et que la couche ne peut pas ecrire | `PASS` / `FAIL` |
| R6 | Verifier que C8, A1, les manifestes, descripteurs et documents du Lot 1 sont inchanges | `PASS` / `FAIL` |
| R7 | Verifier que D6 est consignee dans le contrat du lot et que D7 n'est pas declenchee | `PASS` / `FAIL` |

## Commandes de controle

```bash
cd /home/anonymous/sentinelX
sha256sum sxag/normalize/__init__.py sxag/normalize/view.py tests/test_sxag_normalize_view.py
git diff --name-only 7247806 -- sxag/core
git status --porcelain -- sxag/core
python3 -m pytest tests/test_sxag_core_manifest.py tests/test_sxag_normalize_view.py -q
sha256sum agent-exchange/ecc-core-editor-adapters/ECC-IMPLEMENTATION-CONTRACT-C8.md
```

Empreintes attendues :

```text
eb76407aa12067363c25eef5f30a730ffa4305754afae4c71829746b9ed82de1  sxag/normalize/__init__.py
e9b47fe5f1840a5a6d01dcee8044d73cd3fddbd0612440f4eb504187bd617bd1  sxag/normalize/view.py
33e780433d45fc6f69af9912387bec3d4e21db2750f4897b8a4662dc44c0d90b  tests/test_sxag_normalize_view.py
a7f9e07f2943f61497de7c4b7bcf9a6e617993fb096e8ac1459c8c32e0e36639  ECC-IMPLEMENTATION-CONTRACT-C8.md
view_hash = 057a9234ca40bdd68f8454944aa1a9ff591258a072e0a0d3b61192986a9951f3
```

## Interdits pour le reviewer

- Modifier un fichier du depot.
- Prononcer l'acceptation du Lot 2.
- Utiliser le working tree comme source de digest : seule la lecture
  `git cat-file blob <commit>:<path>` fait foi.
- Reutiliser une preuve d'un autre commit ou d'une autre version.
