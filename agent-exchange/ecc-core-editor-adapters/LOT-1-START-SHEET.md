# SXAG — Fiche de demarrage du Lot 1 (non demarre)

**Statut : `PREPARED — NOT STARTED` (2026-12-10).** Ce document ne prepare qu'une fiche. Aucun travail du Lot 1 n'est commence : aucune ligne de code, aucun script, aucun manifeste final, aucun commit.

**Source unique :** `ECC-IMPLEMENTATION-CONTRACT-C8.md` §5.2 (ligne Lot 1) et §7.1 (ligne Lot 1). Aucun critere n'est ajoute ni abaisse ici.

## 1. Objectif

Produire le Core Component Store : un manifeste trie et canonique des 15 composants, un script de calcul de digest reproductible, un `core_release_id` deterministe, et un inventaire `{chemin, taille, sha256}` lie au commit de reference.

Le Lot 1 ne cree ni Registry, ni Renderer, ni Harness, ni Gate. Il ne publie aucune release.

## 2. Fichiers concernes

| Prefixe | Contenu prevu | Etat |
|---|---|---|
| `sxag/tools/` | script de digest (calcul des 15 `sha256` et du `manifest_digest`) | a creer |
| `sxag/manifest/` | manifeste final, descripteur de release, `core_release_id` | partiel : manifeste candidat et descripteur de preuve existent |
| `sxag/core/` | 15 composants, **lecture seule** | fige par le commit `7247806` |
| `sxag/evidence/lot-1/` | preuves du lot | a creer |

Le prefixe `sxag/core/` ne change pas pendant le Lot 1. Tout ecart produit `BLOCKED` (`B3`).

## 3. Premier livrable executable

**Un script de digest, executable en une commande, sans privilege.** Entree : le depot et un commit. Sortie : les 15 couples `{source, sha256}` lus par `git cat-file`, le manifeste canonique RFC 8785, le `manifest_digest`, et un code de sortie non nul si un octet diverge.

Premier test attendu, sur le commit deja fige : `7247806046692b281eee58b774d68d6b38f89d0b` doit produire `155b30c1ea70454bdfbee046308119f021b30e365f808d2896bec60fd2696d26`. Ce test est deja mesurable : la valeur attendue existe.

## 4. Criteres d'acceptation (C8 §7.1, ligne Lot 1)

| # | Critere | Mesure |
|---|---|---|
| B1 | `core_release_id` deterministe sur deux executions | deux executions independantes rendent la meme chaine `core:<version>:<digest>` |
| B2 | Inventaire complet des 15 composants, chemins, tailles, `sha256`, digest agrege concordant | tableau trie ; digest recalcule egal au publie |
| B3 | `git diff` nul sur les sources ECC | `git diff 7247806 -- sxag/core` vide |
| B4 | Ecriture refusee depuis un consommateur simule | tentative depuis un mock → refus, aucune ecriture |

## 5. Role de Freebuff

Implementeur (D14, role 1). Il ecrit le script, produit l'inventaire et le manifeste final, execute les deux calculs, consigne les preuves. Il ne s'auto-accepte pas, n'approuve aucune exception et ne peut pas etre reviewer de son perimetre (`C8 §8.4`).

## 6. Role de Copilot

Reviewer independant (D14, role 4). Il recalcule depuis un clone propre, compare octet par octet, et rend un verdict technique `CONFORME`, `CONFORME AVEC RESERVES` ou `NON CONFORME`. Il ne cloture pas le lot et n'autorise aucune activation.

## 7. Dependances et autorisations restantes

| # | Element | Etat a ce jour |
|---|---|---|
| 1 | Lot 0 accepte par le proprietaire | **NON SATISFAIT** — verdict technique rendu, acceptation non prononcee |
| 2 | D2 validee | `SATISFAITE AVEC RESERVE` |
| 3 | D5 figee avec `sha256` | `SATISFAITE` — commit `7247806`, recalcul Copilot `PASS` |
| 4 | D14 tranchee | `SATISFAITE` — Freebuff implementeur, Copilot reviewer, proprietaire approbateur ; perimetre de fichiers et dates a ecrire |
| 5 | Autorisation du Lot 1, datee, limitee au lot, au perimetre et au tuple | **NON SATISFAIT** — non demandee |
| 6 | `version` du Core choisie | **NON SATISFAIT** — `NOT ASSIGNED` ; sans elle, B1 n'est pas mesurable |

Les elements 1 et 5 sont des actes du proprietaire. L'element 6 est un choix du mainteneur. Aucun ne se deduit d'une autorisation generale (`IC-X1`, `IC-X4`).

## 8. Ce que cette fiche ne fait pas

1. Elle n'ouvre pas le Lot 1.
2. Elle ne cree aucun fichier sous `sxag/tools/` ou `sxag/evidence/lot-1/`.
3. Elle ne choisit pas la `version`.
4. Elle n'anticipe ni le Lot 2, ni D6, ni D7.
