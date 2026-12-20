# SXAG — statut de la branche de migration GitHub

**Branche :** `sxag/migration-2026-12-11`
**Base distante vérifiée :** `origin/a4-arena = 818d7b4fa4e04cd5a35352ff5f481d758dc8472e`
**Date :** 2026-12-11
**Objet :** migration sélective des travaux SXAG acceptés ; Lot 2 accepté avec réserves (mise à jour du 2026-12-11).
**Interdits maintenus :** aucun `git add -A`, aucun `git push --force`, aucun
push vers `main`, aucun tag, aucune GitHub Release.

## 1. Contenu accepté

| Groupe | État |
|---|---|
| Core canonique `sxag/core/` (15 fichiers) | Accepté ; `core_subtree` `4ba2933…e8e` identique au descripteur approuvé |
| Contrat C8 + amendement A1 | Approuvés ; SHA-256 `a7f9e07f…6639` et `84901394…5cf34` |
| Plan R8 | `OWNER APPROVED` ; SHA-256 `93c59d1a…7d05` |
| Manifeste, descripteur, outil et tests du Lot 1 | Acceptés ; manifeste `155b30c1…6d26`, descripteur `98c9e0b6…c792` |
| Preuves Lots 0 et 1 | Acceptées ; revue Copilot `PASS` |
| Lot 2 — Normalization | `ACCEPTED WITH RESERVATIONS` par décision propriétaire du 2026-12-11 ; voir `sxag/evidence/lot-2/LOT-2-OWNER-ACCEPTANCE-2026-12-11.md` |

Le descripteur approuvé garde son ancre historique
`7247806046692b281eee58b774d68d6b38f89d0b`. Voir
`sxag/evidence/provenance/D5-PROVENANCE-2026-12-11.md`.

## 2. Lot 2 — état courant et historique WIP

**État courant : `ACCEPTED WITH RESERVATIONS`**, par décision propriétaire du
2026-12-11. L'interprétation AC5/IC-I3 acceptée est consignée dans
`sxag/evidence/lot-2/LOT-2-OWNER-ACCEPTANCE-2026-12-11.md`.

Le marqueur WIP est conservé comme trace de l'état antérieur à cette décision ;
il est supersédé et ne décrit plus l'état courant. La réserve de forme entre
les cinq membres de C8 §4.1 et l'omission de `core_release_id` lorsque la
version est `None` est acceptée explicitement. Windows reste `NOT TESTED`.

## 3. Provenance D5

| Ancre | Commit | `root_tree` | `core_subtree` | État |
|---|---|---|---|---|
| Approuvée `C` | `7247806…d0b` | `041484d7…d69a` | `4ba29338…e8e` | Conservée, non publiée |
| Candidate `C'` | `2eb1401…292` | `1bb73fe…8f9` | `4ba29338…e8e` | `PASS WITH RESERVATIONS` (revue indépendante complémentaire DeepSeek) ; décision de promotion propriétaire en attente |

Le descripteur approuvé est inchangé. Un descripteur candidat est fourni sous
`sxag/manifest/releases/candidates/`. Aucune substitution, aucun tag et aucune
release ne sont effectués.

## 4. Exclusions

Ne sont pas présents sur cette branche :

- les 25 commits locaux qui précèdent `C` sur `a4-arena` ;
- les fichiers personnels ou sensibles (`.agents/`, `.vscode/`,
  `opencode.json`, `nohup.out`, `.config.kiro`) ;
- les travaux hors SXAG (TOOL-01, SCAN-01, ECC audit, automations, SX-FACTS,
  docs de gouvernance préexistantes) ;
- les fichiers ignorés (`__pycache__/`, `.pytest_cache/`, `venv/`, `*.db`,
  `.env`).

## 5. Protections GitHub vérifiées

| Élément | État au 2026-12-11 |
|---|---|
| Protection de `a4-arena` | `NON ACTIVE` — API 404 |
| Protection de `main` | `NON ACTIVE` — API 404 |
| Secret scanning | Activé |
| Push protection | Activé |
| Tags SXAG | Aucun |
| GitHub Release | Aucune |

La branche de migration est poussée comme branche dédiée, sans toucher
`a4-arena` ni `main`.

## 6. Commits de contenu

| Commit | Objet |
|---|---|
| `2eb1401` | Core baseline et manifeste candidat |
| `6facf52` | Contrat C8, A1 et plan R8 |
| `3b12e61` | Manifeste, descripteur et outillage Lot 1 |
| `687f8e4` | Preuves Lots 0 et 1 |
| `11ef945` | Statuts candidat et publication alignés |
| `b2ffa57` | Lot 2 WIP |

Le présent fichier et la preuve de provenance sont ajoutés dans le commit de
statut de migration.


## 7. Mise à jour des statuts après les revues du 2026-12-11

- Le Lot 2 est désormais `ACCEPTED WITH RESERVATIONS` par décision propriétaire ; le marqueur WIP précédent est historique.
- La revue DeepSeek V4.1 Flash Free de `C′`, effectuée depuis un clone public neuf, rend `PASS WITH RESERVATIONS`. Elle constitue une preuve indépendante complémentaire ; elle ne modifie pas la désignation Copilot du rôle reviewer D14 et ne vaut pas décision propriétaire de promotion.
- Le descripteur candidat, le descripteur historique approuvé et le statut `NOT PUBLISHED` restent inchangés. Aucun tag ni aucune GitHub Release ne sont créés.
