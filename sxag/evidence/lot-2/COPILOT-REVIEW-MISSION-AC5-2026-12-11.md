# SXAG — Lot 2 : mission de re-revue ciblee AC5 (2026-12-11)

Reviewer : Copilot. Implementeur : Freebuff. Proprietaire : seul accepteur.
Verdict precedent : `FAIL` sur AC5 (`COPILOT-REVIEW-2026-12-11.md`).

Cette revue est ciblee. Ne pas refaire l'audit general du Lot 2. Verifier le
defaut AC5, le correctif, les nouveaux tests et la non-regression AC1–AC4.

## Contexte du defaut

| Entree | Comportement avant | Regle C8 |
|---|---|---|
| `version=None` | omission de `core_release_id`, pas de `BLOCKED` | AC5, `IC-I3` : correct |
| `version=""` | omission, pas de `BLOCKED` | §2.4.5, `IC-P18` : FAUX |
| `version="   "` | omission, pas de `BLOCKED` | §2.4.5, `IC-P18` : FAUX |

## Correctif applique

`sxag/normalize/view.py` definit `resolve_version(version)` :

```text
None   -> None : omission AC5, vue a quatre membres, pas de BLOCKED
str    -> validate_version(version) du Lot 1 (C8 §2.4.5), version renvoyee telle quelle
autre  -> BlockedError
```

`build_view` utilise `resolve_version` ; aucune chaine vide ou blanche n'est
convertie en `None`. Le schema des cinq membres est inchange.

## Taches de re-revue

| Tache | Verification | Attendu |
|---|---|---|
| R1 | `version=None` | 15 entrees, 4 membres, pas de `BLOCKED`, hash stable |
| R2 | `version=""` | `BlockedError`, aucun resultat partiel |
| R3 | `version="   "` (et `"\t"`, `"\n"`, `" \t \n "`) | `BlockedError` |
| R4 | `version="0.1.0"` et version malformee (`"1:0"`, `"0.1.0é"`, types non `str`) | `0.1.0` -> 5 membres ; les autres -> `BlockedError` |
| R5 | AC1–AC4 sans refonte | hash `057a9234…51f3` pour `0.1.0` ; 15/15 digests ; `FILE_DELTA=0` ; mutation -> `BlockedError` |
| R6 | Absence de normalisation silencieuse, de version inventee, de persistance, de modification du Core | conforme |

## Commandes de controle

```text
cd /home/anonymous/sentinelX
PYTHONDONTWRITEBYTECODE=1 python3 -m pytest \
  tests/test_sxag_core_manifest.py tests/test_sxag_normalize_view.py -q
# 37 passed

git diff --stat 7247806 -- sxag/core
git status --porcelain -- sxag/core
# 0 ligne chacune
```

## Empreintes a verifier

| Fichier | SHA-256 |
|---|---|
| `sxag/normalize/view.py` | `ec2cfe64c5c6a8473a816f82e66faac8a770b7d5654f3cbf842d3d3bb56436c9` |
| `sxag/normalize/__init__.py` | `196c2c356a094656429d77be9bf1862a3c1c16b213801d57890500d7d0407473` |
| `tests/test_sxag_normalize_view.py` | `b6a3a645b2c91873ae6dbe6b6fcc9b1aa71fe4bc533f3c2a5568b8b3c8d7c4be` |
| `sxag/evidence/lot-2/LOT-2-EVIDENCE-2026-12-11.md` | `8606322cf1704e14e2c13dabb240037fd74409ac89c867f5993641123c086f91` |
| `sxag/evidence/lot-2/LOT-2-REPORT-2026-12-11.md` | `faa1af46ae46a09681ec1b34785d33c65aae804ca0e73de688ba0c4a5fe6decf` |

## Sortie attendue

Un verdict `PASS`, `FAIL` ou `BLOCKED` par tache R1–R6, les preuves observees,
et l'etat AC1–AC5. Copilot ne peut pas accepter le lot : l'acceptation reste un
acte du proprietaire (IC-O1).
