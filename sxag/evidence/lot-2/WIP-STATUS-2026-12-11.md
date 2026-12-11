# SXAG — Lot 2 : marqueur WIP de la branche de migration

**Statut : `PENDING INDEPENDENT REVIEW / OWNER ACCEPTANCE`.**

Ce fichier marque explicitement les livrables du Lot 2 présents sur la branche
`sxag/migration-2026-12-11` comme **travail en cours**. Il ne prononce aucune
acceptation, aucune publication et aucune autorisation de fusion.

## 1. Périmètre WIP

| Fichier | SHA-256 |
|---|---|
| `sxag/normalize/__init__.py` | `196c2c356a094656429d77be9bf1862a3c1c16b213801d57890500d7d0407473` |
| `sxag/normalize/view.py` | `ec2cfe64c5c6a8473a816f82e66faac8a770b7d5654f3cbf842d3d3bb56436c9` |
| `tests/test_sxag_normalize_view.py` | `b6a3a645b2c91873ae6dbe6b6fcc9b1aa71fe4bc533f3c2a5568b8b3c8d7c4be` |
| `sxag/evidence/lot-2/LOT-2-REPORT-2026-12-11.md` | `faa1af46ae46a09681ec1b34785d33c65aae804ca0e73de688ba0c4a5fe6decf` |
| `sxag/evidence/lot-2/LOT-2-EVIDENCE-2026-12-11.md` | `8606322cf1704e14e2c13dabb240037fd74409ac89c867f5993641123c086f91` |
| `sxag/evidence/lot-2/LOT-2-NORMALIZATION-CONTRACT.md` | `67060379f5fae5864ea8cee75874baccddf44d3c77bee4f771cf0f788a330668` |
| `sxag/evidence/lot-2/COPILOT-REVIEW-2026-12-11.md` | `7e559cacc55e2747891f20a64f88ffcbff0505928769ab58b3b20f1217f7f3a2` |
| `sxag/evidence/lot-2/COPILOT-REVIEW-AC5-FINAL-2026-12-11.md` | `43154c3c1f571cd134f8a7bdcc12e80c57d6871e627bb2cd50fe0e787053328f` |

## 2. Historique de revue

1. Revue indépendante initiale : `FAIL` sur AC5. `version=""` et `version="   "`
   étaient acceptés au lieu de produire `BLOCKED` (C8 §2.4.5, `IC-P18`).
2. Correctif AC5 appliqué : `None` seul permet l'omission de `core_release_id` ;
   toute chaîne fournie passe `validate_version` du Lot 1.
3. Contre-vérification ciblée : `PASS WITH RESERVATIONS`. Les 37 tests passent.
4. Réserve restante : ambiguïté contractuelle entre la forme nominale à cinq
   membres de C8 §4.1 et l'omission AC5/IC-I3 pour `None`. Une clarification du
   contrat ou de l'interface reste nécessaire.
5. Aucune acceptation propriétaire du Lot 2 n'a été prononcée.

Le rapport `LOT-2-REPORT-2026-12-11.md` est conservé à son hash exactement revu
`faa1af46…decf`. Son statut interne `CORRECTION REQUIRED — PENDING INDEPENDENT
REVIEW` est l'état historique de la première revue ; le présent marqueur WIP
fait foi pour la branche.

## 3. Limites

- Windows : `NOT TESTED` (INV-10).
- La vue à quatre membres pour `None` est couverte par AC5/IC-I3, mais C8 §4.1
  nomme cinq membres. La contradiction n'est pas résolue par le code.
- Le lot reste en WIP ; il ne doit pas être présenté comme accepté ni fusionné
  dans une ligne de release sans décision propriétaire.

## 4. Interdictions maintenues

Aucun tag, aucune GitHub Release, aucun push vers `main`, aucun `git push
--force`, aucun `git add -A`. La branche de migration est séparée de
`a4-arena` et ne publie pas les 25 commits locaux antérieurs.
