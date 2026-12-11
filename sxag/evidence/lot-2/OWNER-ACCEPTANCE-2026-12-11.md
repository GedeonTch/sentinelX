# SXAG — Décision propriétaire : acceptation du Lot 2

**Date : 2026-12-11. Statut : `ACCEPTED WITH RESERVATIONS`.**

Ce document archive la décision du propriétaire. Il ne modifie ni le contrat C8
ni son amendement A1, ni les composants Core, ni les outils du Lot 1. Il ne
prononce aucune acceptation nouvelle : il enregistre celle du propriétaire.

## 1. Objet accepté

| Élément | Valeur |
|---|---|
| Lot | Lot 2 — Normalization Layer |
| Résultat technique | accepté |
| Revue indépendante AC5 | acceptée ; `sxag/evidence/lot-2/COPILOT-REVIEW-AC5-FINAL-2026-12-11.md` |
| SHA-256 de la revue finale | `43154c3c1f571cd134f8a7bdcc12e80c57d6871e627bb2cd50fe0e787053328f` |
| Tests Lot 1 + Lot 2 | `37 passed` |
| Réouverture de l'implémentation | non autorisée |
| `sxag/core/` et `sxag/tools/core_manifest.py` | intacts |
| C8 A1 | inchangé, `a7f9e07f2943f61497de7c4b7bcf9a6e617993fb096e8ac1459c8c32e0e36639` |

## 2. Interprétation contractuelle acceptée

| Cas | Forme de l'entrée |
|---|---|
| Version établie | cinq membres : `{id, kind, source, source_digest, core_release_id}` |
| Version non établie (`None`) | quatre membres ; `core_release_id` omis |
| Valeur de substitution | aucune ; aucune version n'est inventée |
| `""`, blancs, valeur malformée, type non textuel | `BLOCKED` |

L'omission de `core_release_id` pour une version non établie est l'exception
acceptée au schéma nominal de cinq membres de C8 §4.1. Elle ne s'étend à aucune
autre entrée.

## 3. Réserves conservées

1. Windows : `NOT TESTED` (`INV-10`). Aucune compatibilité Windows n'est
   revendiquée.
2. Le libellé de C8 §4.1 nomme cinq membres et ne formule pas l'exception à
   quatre membres. L'interprétation du §2 est acceptée, mais C8 n'est pas
   modifié par cette acceptation.
3. Aucune release n'est publiée : état `NOT PUBLISHED`, aucun tag, aucune
   GitHub Release.
4. Le descripteur approuvé conserve son ancre historique
   `7247806046692b281eee58b774d68d6b38f89d0b`. Son accessibilité depuis une
   branche sélective n'est pas résolue par cette acceptation (voir
   `sxag/evidence/migration/GITHUB-MIGRATION-STRATEGY-2026-12-11.md`).

## 4. Historique de revue préservé

| Étape | Fichier | SHA-256 | Statut |
|---|---|---|---|
| Revue initiale `FAIL` sur AC5 | `sxag/evidence/lot-2/COPILOT-REVIEW-2026-12-11.md` | `7e559cacc55e2747891f20a64f88ffcbff0505928769ab58b3b20f1217f7f3a2` | conservée comme historique, pas verdict final |
| Contre-vérification ciblée | `sxag/evidence/lot-2/COPILOT-REVIEW-AC5-FINAL-2026-12-11.md` | `43154c3c1f571cd134f8a7bdcc12e80c57d6871e627bb2cd50fe0e787053328f` | verdict final, accepté |

Le premier verdict `FAIL` n'est ni supprimé ni présenté comme le verdict final.

## 5. Artefacts du Lot 2 à l'acceptation

| Fichier | SHA-256 |
|---|---|
| `sxag/normalize/view.py` | `ec2cfe64c5c6a8473a816f82e66faac8a770b7d5654f3cbf842d3d3bb56436c9` |
| `sxag/normalize/__init__.py` | `196c2c356a094656429d77be9bf1862a3c1c16b213801d57890500d7d0407473` |
| `tests/test_sxag_normalize_view.py` | `b6a3a645b2c91873ae6dbe6b6fcc9b1aa71fe4bc533f3c2a5568b8b3c8d7c4be` |
| `sxag/evidence/lot-2/LOT-2-NORMALIZATION-CONTRACT.md` | `67060379f5fae5864ea8cee75874baccddf44d3c77bee4f771cf0f788a330668` |
| `sxag/evidence/lot-2/LOT-2-EVIDENCE-2026-12-11.md` | `8606322cf1704e14e2c13dabb240037fd74409ac89c867f5993641123c086f91` |

L'addendum daté qui enregistre cette décision est publié séparément dans
`sxag/evidence/lot-2/LOT-2-REPORT-2026-12-11-ADDENDUM.md`. Le rapport
`LOT-2-REPORT-2026-12-11.md` n'est pas réécrit ; son contenu technique et son
SHA-256 restent inchangés.

## 6. Ce que cette acceptation n'accorde pas

1. Aucune autorisation de fusion dans `a4-arena` ou `main`.
2. Aucun tag, aucune GitHub Release, aucune publication de release.
3. Aucune ouverture des lots suivants (Registry, Harness, Renderer).
4. Aucune validation Windows.
5. Aucune modification de C8 A1 ni du Core.
