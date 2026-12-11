# SXAG — Migration GitHub sélective : stratégie et périmètre

**Date : 2026-12-11. Statut : `PROPOSED — NOT EXECUTED IN THIS MISSION`.**

Ce document présente une stratégie vérifiable. Il n'effectue aucun push, aucun
tag, aucune GitHub Release et aucune fusion. La publication reste une décision
du propriétaire.

## 1. État observé

| Élément | Valeur |
|---|---|
| Dépôt local | `/home/anonymous/sentinelX` |
| Branche locale | `a4-arena` |
| HEAD local | `7247806046692b281eee58b774d68d6b38f89d0b` (`C`) |
| `origin/a4-arena` | `818d7b4fa4e04cd5a35352ff5f481d758dc8472e` |
| Commits locaux non publiés avant `C` | 25 (`git rev-list --count origin/a4-arena..7247806`) |
| Branche sélective | `sxag/migration-2026-12-11` |
| Tête de la branche sélective | `a6933e15bbd2b07c48e029e3348275e6bf3f7f99` |
| Écart de la branche sélective | 9 commits au-dessus de `origin/a4-arena`, 50 fichiers |
| Branche sélective sur le remote | oui, `refs/heads/sxag/migration-2026-12-11 = a6933e1` |

La branche sélective a été créée et poussée lors d'une session antérieure. Cette
mission n'a effectué aucun push. Le fait est consigné ici pour que le périmètre
réel soit visible : `a4-arena` et `main` n'ont pas été modifiées.

## 2. Question 1 — publier `C` sans publier les 25 commits

**Réponse : non.** Un commit Git porte ses ancêtres. Toute référence qui rend
`7247806` accessible publie aussi les 25 commits qui le précèdent, et leurs
fichiers. Il n'existe pas de « branche partielle » : un clone superficiel
(`--depth`) ou un dépôt greffé change la résolution de l'objet et ne constitue
pas une preuve reproductible par un tiers. Publier `C` revient donc à annuler la
migration sélective.

Conséquence : la preuve D5 conserve `C = 7247806` comme ancre **locale et
historique**, et la branche sélective utilise une ancre candidate distincte.

## 3. Question 2 — commit de snapshot sur l'état distant

Un commit de snapshot construit sur `818d7b4` contient uniquement les artefacts
sélectionnés et reproduit le contenu du Core octet par octet.

| Élément | Ancre approuvée `C` | Ancre candidate `C'` |
|---|---|---|
| Commit | `7247806046692b281eee58b774d68d6b38f89d0b` | `2eb14017e1de231bd10bdad66b584b25e56b8292` |
| `root_tree` | `041484d7283231846bf3134eb7fe6d4fe24ed69a` | `1bb73feecfa93fe97c7bfe82c25f4f1ebf58a8f9` |
| `core_subtree` | `4ba293388054fed633418e787cc7ef233f34ee8e` | `4ba293388054fed633418e787cc7ef233f34ee8e` |
| Blobs du Core | 15/15 | 15/15 identiques |
| `manifest_digest` | `155b30c1ea70454bdfbee046308119f021b30e365f808d2896bec60fd2696d26` | identique |

Seuls le commit et le `root_tree` changent, parce que l'historique diffère. Le
contenu normatif est identique.

### 3.1 `core_release_id` : inchangé

La formule contractuelle est `core:<version>:<manifest_digest>`. Elle ne dépend
ni du commit ni du `root_tree`. Le `manifest_digest` est identique, la version
`0.1.0` est inchangée. Donc :

```text
core:0.1.0:155b30c1ea70454bdfbee046308119f021b30e365f808d2896bec60fd2696d26
```

Le `core_release_id` reste identique. C'est une conséquence de la formule, pas
une décision.

## 4. Reproductibilité depuis un clone propre (mesurée)

Clone de `https://github.com/GedeonTch/sentinelX.git`, branche
`sxag/migration-2026-12-11`, tête `a6933e1` :

| Contrôle | Résultat |
|---|---|
| `git rev-parse HEAD:sxag/core` | `4ba293388054fed633418e787cc7ef233f34ee8e` — identique à `C` |
| `sha256sum sxag/manifest/core-manifest.v1.json` | `155b30c1…6d26` — identique |
| `core_manifest.py verify --commit 2eb1401` | `RESULT PASS`, 15 entrées, modes `100644` |
| `pytest tests/test_sxag_core_manifest.py tests/test_sxag_normalize_view.py` | **17 échecs, 20 réussites** |

Les 17 échecs ont une cause unique : les deux fichiers de test codent en dur
`COMMIT = "7247806046692b281eee58b774d68d6b38f89d0b"`. Ce commit n'existe pas
dans le clone sélectif. Erreurs observées :

```text
BlockedError: commande git en echec: git ls-tree -r -z 7247806… -- sxag/core -> fatal: not a tree object
BlockedError: commande git en echec: git rev-parse --verify 7247806…^{commit} -> fatal: Une seule révision attendue
AssertionError: fatal: bad object 7247806046692b281eee58b774d68d6b38f89d0b
```

**Conclusion :** l'intégrité du Core est reproductible depuis le clone sélectif ;
la suite de tests ne l'est pas, parce qu'elle dépend de l'ancre `C`.

## 5. Options et conséquences

| Option | Effet | Coût | Verdict |
|---|---|---|---|
| A. Publier `C` et ses 25 ancêtres | Rend les tests reproductibles tels quels | Publie ~130 fichiers hors SXAG | Refusé par la mission |
| B. Réancrer les tests sur `C'` | Rend la suite reproductible depuis le clone sélectif | Modifie 2 fichiers de test acceptés + preuves + descripteur candidat ; nouvelle revue indépendante | **Recommandé, sous décision propriétaire** |
| C. Garder `C` local seulement | Aucun changement | La suite reste non reproductible hors du dépôt local | Acceptable seulement si documenté |

L'option B ne change pas `core_release_id`. Elle change l'ancre des preuves,
donc elle exige une nouvelle vérification indépendante : ce n'est pas un acte
que l'implémenteur peut prononcer.

### 5.1 Fichiers à recalculer si l'option B est autorisée

| # | Fichier | Champ ou section | Valeur actuelle | Valeur cible |
|---|---|---|---|---|
| 1 | `tests/test_sxag_core_manifest.py` | `COMMIT` | `7247806…d0b` | `2eb1401…292` |
| 2 | `tests/test_sxag_normalize_view.py` | `COMMIT` | `7247806…d0b` | `2eb1401…292` |
| 3 | `sxag/manifest/d5-g-release-evidence.v1.json` | `commit`, `root_tree`, reproduction locale | `7247806…`, `041484d7…` | `2eb1401…`, `1bb73fe…` |
| 4 | `sxag/manifest/releases/candidates/…-anchor-2eb1401.json` | déjà sur `C'` | SHA `b81b0c20…ecdf` | à promouvoir ou à conserver candidat |
| 5 | `sxag/evidence/lot-0/LOT-0-FINALIZATION-2026-12-10.md` | références `C`, `root_tree` | `7247806…` | ajout d'une note d'ancre, pas réécriture |
| 6 | `sxag/evidence/lot-1/*`, `lot-2/*` | empreintes et références de commit | mixtes | recalcul après modification |
| 7 | `sxag/manifest/CANDIDATE.md`, `sxag/manifest/PUBLICATION-CONDITIONS.md` | checklist et ancre | `C` | note d'ancre candidate |
| 8 | `core_release_id` | formule | `core:0.1.0:155b30c1…` | **identique** |
| 9 | Descripteur approuvé | 13 membres, `commit`, `root_tree` | `C` | **ne pas modifier** |
| 10 | Revue indépendante | recalcul 15 blobs, digest, `core_subtree`, `core_release_id` | — | nouvelle preuve exigée |

C8, son amendement A1 et les 15 composants Core ne sont pas concernés.

## 6. Périmètre exact d'une publication future

### 6.1 Commits déjà sur la branche (9, base `818d7b4`)

```text
2eb1401 chore(sxag): import accepted core baseline and candidate manifest
6facf52 docs(ecc): add approved C8 contract, A1 amendment and R8 plan
3b12e61 feat(sxag): add verified manifest, release descriptor and Lot 1 tooling
687f8e4 docs(sxag): add Lot 0/1 verification and acceptance evidence
11ef945 docs(sxag): align candidate and publication status with acceptance
b2ffa57 feat(sxag): add Lot 2 normalization WIP pending review
c0dc391 docs(sxag): document D5 provenance and selective migration status
1ba58b8 docs(sxag): finalize post-acceptance status wording
a6933e1 fix(sxag): preserve reviewed Lot 2 report hash
```

50 fichiers, aucun des 25 commits locaux, aucun fichier personnel ou sensible.

### 6.2 Commit de statut proposé (non créé)

Contenu prévu, une fois la décision propriétaire prise :

| État | Fichier |
|---|---|
| Ajout | `sxag/evidence/lot-2/OWNER-ACCEPTANCE-2026-12-11.md` |
| Ajout | `sxag/evidence/migration/MIGRATION-INVENTORY-2026-12-11.md` |
| Ajout | `sxag/evidence/migration/GITHUB-MIGRATION-STRATEGY-2026-12-11.md` |
| Modification | `sxag/evidence/lot-2/LOT-2-REPORT-2026-12-11.md` (statut + §13) |
| Modification | `docs/IMPLEMENTATION-TRACKING.md` (section SXAG) |

Si l'option B est autorisée, le même commit ou un commit séparé ajoute les
fichiers du §5.1. Aucun tag et aucune release ne sont créés par ce commit.

## 7. Divergences à résoudre avant publication

Cinq fichiers de l'arbre de travail principal sont **plus anciens** que la copie
de la branche sélective. La branche porte la mise à jour de statut du
2026-12-11 ; l'arbre principal porte l'état d'avant.

| Fichier | SHA-256 arbre principal | SHA-256 branche |
|---|---|---|
| `sxag/evidence/lot-0/LOT-0-FINALIZATION-2026-12-10.md` | `1776ae1a…580d` | `0ffca904…f7b1` |
| `sxag/evidence/lot-1/LOT-1-REPORT-2026-12-10.md` | `55da0c14…ace7b` | `35755acf…03ea7a` |
| `sxag/manifest/CANDIDATE.md` | `56770ce9…ffe8a` | `d49d631c…5fb37` |
| `sxag/manifest/PUBLICATION-CONDITIONS.md` | `66bf730f…46374` | `9a0cb463…7dca` |
| `agent-exchange/ecc-core-editor-adapters/LOT-0-OWNER-DECISIONS-DOSSIER.md` | `8ba975c1…0513` | `57bdedf7…c6bb` |

Décision requise : aligner l'arbre principal sur la branche, ou conserver les
deux états avec une note. Aucune copie n'a été écrasée dans cette mission.

## 8. Risques

| # | Risque | Effet | Mitigation |
|---|---|---|---|
| 1 | La branche sélective est déjà publique | Le périmètre est visible sur GitHub | Documenté ici ; aucune modification de `a4-arena` ni `main` |
| 2 | Les tests ne passent pas depuis un clone sélectif | Preuve incomplète pour un tiers | Option B, avec nouvelle revue indépendante |
| 3 | Le marqueur `WIP-STATUS` de la branche dit encore « pending acceptance » | Statut public périmé | Remplacé par la décision archivée, dans le commit de statut |
| 4 | L'empreinte du rapport Lot 2 change | La référence `faa1af46…` du marqueur WIP devient historique | Nouvelle empreinte consignée dans l'inventaire |
| 5 | Divergence arbre principal / branche (§7) | Publication ambiguë | Résoudre avant tout nouveau commit |
| 6 | Protections GitHub `NON ACTIVES` | Pas de garde-fou contre un force-push | Action propriétaire sur GitHub |
| 7 | Un push de branche ne publie pas une release | Confusion possible | Aucun tag, aucune release : état `NOT PUBLISHED` maintenu |

## 9. Décisions réservées au propriétaire

1. Accepter ou refuser l'option B (réancrage des tests et des preuves sur `C'`).
2. Choisir l'ancre de référence des preuves : `C` (locale) ou `C'` (publiée).
3. Autoriser la résolution de la divergence du §7.
4. Autoriser le commit de statut et son push sur `sxag/migration-2026-12-11`.
5. Décider si une release est publiée un jour (tag `sxag-core-v0.1.0`).

Aucun de ces points n'est tranché par ce document.
