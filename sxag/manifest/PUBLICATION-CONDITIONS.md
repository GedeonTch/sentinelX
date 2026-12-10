# Conditions de publication du Core et protections du remote

**Statut : document de conditions. Aucune publication, aucun push, aucun tag n'a ete effectue. Aucune protection n'est active, et aucune n'est presentee comme active.**

## 1. Remote et reference

| Element | Valeur observee le 2026-12-10 |
|---|---|
| Remote unique | `origin` → `https://github.com/GedeonTch/sentinelX.git` |
| Branche courante | `a4-arena` |
| HEAD | `b763ca1c18160b76ea0683a1e88cfdf45eb1734a` |
| Format d'objet | `sha1` |
| Branche par defaut | `NOT VERIFIED` |
| Tags de release | aucun tag SXAG observe |

Le Core ne vit que sous `sxag/core/` dans ce depot. Aucun depot separe, aucun submodule, aucun chemin absolu.

## 2. Objet de release

| Element | Regle |
|---|---|
| Manifeste | `sxag/manifest/core-manifest.v1.json`, octets canoniques RFC 8785 |
| Descripteur | `sxag/manifest/releases/<core_release_id>.json`, treize membres, `commit` inclus |
| Tag | `sxag-core-v<version>`, cree apres le commit `C`, jamais deplace |
| Objet joint a la release GitHub | le descripteur, avec son `manifest_digest` |
| Recalcul | Copilot, depuis un clone neuf, avant acceptation |

## 3. Protections proposees, non actives

| # | Protection | Effet | Verifiable depuis un clone ? | Etat |
|---|---|---|---|---|
| 1 | Interdire `push --force` et la suppression de la branche par defaut | Empeche le remplacement d'historique par un acteur ordinaire | Non : reglage GitHub | `NON ACTIVE` |
| 2 | Revue obligatoire avant fusion sur la branche par defaut | Empeche un commit direct non revu | Non | `NON ACTIVE` |
| 3 | Controles de statut obligatoires | Empeche une fusion sans verification | Non | `NON ACTIVE` |
| 4 | Creation et suppression des tags restreintes | Empeche le deplacement d'un tag de release | Partiellement : `git ls-remote --tags` montre les tags, pas les regles | `NON ACTIVE` |
| 5 | Actions tierces epinglees par SHA de commit, `permissions: contents: read` | Reduit la surface d'execution | Oui, dans les fichiers de workflow | `NON ACTIVE` |
| 6 | Aucune reecriture d'historique sur la branche par defaut | Rend une reecriture visible | Non : seule la comparaison du commit consigne la detecte | `NON ACTIVE` |

L'activation de ces protections est une action du proprietaire sur GitHub (A1-7). Tant qu'elles ne sont pas actives, la seule garantie est la detection : l'identifiant `C` est consigne hors du manifeste, et un historique reecrit ne reproduit pas `C`.

## 4. Avertissement explicite

Git n'est pas une protection physique contre la reecriture d'historique. `commit --amend`, `rebase`, `filter-branch` et `push --force` produisent un autre commit. L'amendement A1 le declare : le depot permet la detection, jamais l'empechement.

## 5. Checklist avant publication

1. Commit `C` cree par un acteur autorise, contenant `sxag/core/` et `.gitattributes`.
2. Les etapes 1 a 7 de D5-G executees depuis `C`, avec les sorties conservees.
3. Manifeste final identique au candidat, `manifest_digest` recalcule.
4. Descripteur ecrit avec `commit`, `manifest_digest`, `core_release_id`, `author`, `reviewer` absent tant que le recalcul n'est pas fait.
5. Recalcul independant par Copilot, rapport date conserve sous `sxag/evidence/`.
6. Tag `sxag-core-v<version>` cree apres le recalcul, jamais avant.
7. Acceptation du Lot 0 par le proprietaire.
