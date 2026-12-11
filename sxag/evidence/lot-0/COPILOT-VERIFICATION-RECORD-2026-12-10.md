# Lot 0 — verification independante Copilot : enregistrement (2026-12-10)

**Statut : `TRANSMITTED RESULT — NOT THE REVIEWER'S ORIGINAL DOCUMENT`.**

## 1. Avertissement de nature

Ce fichier n'est pas le rapport de Copilot. Il enregistre le resultat transmis par le proprietaire, pour que la reference existe dans le depot. Le texte original de Copilot n'a pas ete recu par l'agent : il n'est ni recopie, ni paraphrasé comme s'il venait du reviewer.

Ce que ce fichier ajoute : une reference resolvable. Ce qu'il n'ajoute pas : la parole du reviewer.

## 2. Resultat transmis

| Element | Valeur |
|---|---|
| Acteur | Copilot, reviewer independant (C8 §8.4, role 4 ; D14) |
| Objet examine | Lot 0, methode `D5-G` |
| Commit examine | `7247806046692b281eee58b774d68d6b38f89d0b` |
| Methode declaree | clone propre du depot, recalcul des 15 `sha256` depuis les blobs du commit, recalcul du `manifest_digest` sur les octets canoniques |
| Resultat | `PASS` |
| Date | 2026-12-10 |
| Ecart signale | aucun, selon la transmission |
| Source de cette ligne | proprietaire, decision du 2026-12-10 |

## 3. Ce que le resultat couvre

1. Les 15 composants de `sxag/core/` sont presents, en mode `100644`, dans le tree du commit.
2. Les 15 `sha256` recalcules sont identiques a ceux du manifeste.
3. Le `manifest_digest` recalcule est identique a la valeur publiee.
4. Le calcul vient d'un acteur distinct du producteur (`IC-G5`, C8 §2.4.4 etape 5).

## 4. Ce que le resultat ne couvre pas

1. Aucune release : rien n'est publie, aucun tag n'existe.
2. Aucun adapter, aucun Registry, aucun Harness, aucune capacite `FULL`.
3. Aucun avis sur le Lot 1 : la revue du Lot 1 est un acte distinct, a venir.
4. Aucune immuabilite : Git permet la detection, pas l'empechement.

## 5. Action restante

Deposer le document original de Copilot dans ce dossier, a cote de ce fichier, sans modifier le present enregistrement. Le verdict `PASS` du 2026-12-10 reste inchange ; ce fichier ne le reinterprete pas.

---

*Enregistrement produit par Buffy (Freebuff), role 3 — preparateur de rapport. Il ne remplace pas le reviewer et ne signe rien.*
