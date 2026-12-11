# SXAG — provenance D5 et migration sélective vers GitHub

**Date : 2026-12-11. Statut : `CANDIDATE ANCHOR — PENDING INDEPENDENT REVIEW / OWNER DECISION`.**

Ce document traite uniquement la provenance D5. Il ne modifie ni le contrat C8,
ni le manifeste, ni le descripteur approuvé, ni le Core.

## 1. Référence approuvée conservée

| Élément | Valeur |
|---|---|
| Descripteur approuvé | `sxag/manifest/releases/core-0.1.0-155b30c1ea70454bdfbee046308119f021b30e365f808d2896bec60fd2696d26.json` |
| SHA-256 du descripteur | `98c9e0b6501ed99eb594bc66f749a4a8335afd29d630d4fce03441f18a92c792` |
| Ancre `C` | `7247806046692b281eee58b774d68d6b38f89d0b` |
| `root_tree` de `C` | `041484d7283231846bf3134eb7fe6d4fe24ed69a` |
| `core_subtree` de `C` | `4ba293388054fed633418e787cc7ef233f34ee8e` |
| `manifest_digest` | `155b30c1ea70454bdfbee046308119f021b30e365f808d2896bec60fd2696d26` |
| État de publication | `NOT PUBLISHED` ; aucun tag, aucune GitHub Release |

Le descripteur approuvé est **inchangé**. Son ancre `C` reste la référence
historique approuvée. Il n'est ni réécrit, ni remplacé par ce document.

## 2. Ancre de la migration sélective

La branche `sxag/migration-2026-12-11` part de la référence distante vérifiée
`origin/a4-arena = 818d7b4fa4e04cd5a35352ff5f481d758dc8472e`. Elle n'inclut
pas les 25 commits locaux qui précèdent `C` sur `a4-arena`.

Le premier commit de la branche importe les octets exacts du Core :

| Élément | Valeur |
|---|---|
| Ancre candidate `C'` | `2eb14017e1de231bd10bdad66b584b25e56b8292` |
| `root_tree` de `C'` | `1bb73feecfa93fe97c7bfe82c25f4f1ebf58a8f9` |
| `core_subtree` de `C'` | `4ba293388054fed633418e787cc7ef233f34ee8e` |
| Correspondance `core_subtree` | **identique** à `C` |
| Blobs du Core | **15/15** identiques au manifeste approuvé |
| `manifest_digest` | `155b30c1ea70454bdfbee046308119f021b30e365f808d2896bec60fd2696d26` |

Le contenu normatif du Core est donc préservé octet par octet. Seuls l'ancre
`commit` et le `root_tree` changent, parce que l'historique sélectif diffère.

## 3. Ce qui reste vérifiable sur la branche

```sh
# Ancre candidate et sous-arbre du Core
git cat-file -e 2eb14017e1de231bd10bdad66b584b25e56b8292^{commit}
git rev-parse 2eb14017e1de231bd10bdad66b584b25e56b8292:sxag/core
# attendu : 4ba293388054fed633418e787cc7ef233f34ee8e

# Manifeste canonique
sha256sum sxag/manifest/core-manifest.v1.json
# attendu : 155b30c1ea70454bdfbee046308119f021b30e365f808d2896bec60fd2696d26

# Les 15 blobs
python3 sxag/tools/core_manifest.py verify \
  --commit 2eb14017e1de231bd10bdad66b584b25e56b8292 \
  --manifest sxag/manifest/core-manifest.v1.json
```

## 4. Ce qui n'est pas vérifiable sur la branche

Le champ `commit = 7247806` et le champ `root_tree = 041484d7…` du descripteur
approuvé ne sont **pas résolubles** depuis la branche de migration : le commit
`7247806` n'y est pas ancêtre, et ses 25 commits parents ne sont pas publiés.
Ils restent vérifiables dans le dépôt local d'origine, où `C` existe encore.

Trois solutions étaient possibles :

1. Publier `7247806` et ses 25 ancêtres : refusé, car cela annulerait la
   migration sélective et publierait des travaux hors SXAG.
2. Modifier le descripteur approuvé : refusé, car cela change sa référence
   approuvée sans preuve indépendante ni décision propriétaire.
3. Conserver le descripteur approuvé intact et proposer une **ancre candidate**
   séparée, vérifiable sur la branche : c'est la solution retenue.

## 5. Descripteur candidat

| Élément | Valeur |
|---|---|
| Fichier | `sxag/manifest/releases/candidates/core-0.1.0-155b30c1ea70454bdfbee046308119f021b30e365f808d2896bec60fd2696d26-anchor-2eb1401.json` |
| SHA-256 | `b81b0c20a01bb56b85000f7401180fd8e554cf7bec0e14792c41d75564edecdf` |
| Ancre | `C' = 2eb14017e1de231bd10bdad66b584b25e56b8292` |
| `root_tree` | `1bb73feecfa93fe97c7bfe82c25f4f1ebf58a8f9` |
| `core_subtree` | `4ba293388054fed633418e787cc7ef233f34ee8e` |
| `core_release_id` | `core:0.1.0:155b30c1ea70454bdfbee046308119f021b30e365f808d2896bec60fd2696d26` |
| État | `NOT PUBLISHED — CANDIDATE ANCHOR, PENDING INDEPENDENT REVIEW / OWNER DECISION` |

Le `core_release_id` reste identique parce que la formule ne dépend que de la
version et du digest du manifeste, pas du commit. Le descripteur candidat n'est
pas le descripteur canonique et ne doit pas être substitué sans décision.

## 6. Décision propriétaire nécessaire

Une nouvelle preuve indépendante doit recalculer, depuis `C'` :

1. les 15 `sha256` des blobs ;
2. le `manifest_digest` sur les octets canoniques ;
3. le `core_subtree` et sa correspondance avec `4ba2933…` ;
4. la reconstruction du `core_release_id`.

Après cette preuve, le propriétaire peut :

- **accepter l'ancre candidate** et promouvoir le descripteur candidat ;
- **conserver l'ancre `C`** et documenter que sa vérification distante exige un
  accès au dépôt local ou la publication des 25 commits, ce qui reste hors de
  cette migration ;
- **refuser les deux** et laisser la release `NOT PUBLISHED`.

Aucune de ces décisions n'est prise ici. Aucun tag, aucune GitHub Release et
aucun push vers `main` n'est effectué.
