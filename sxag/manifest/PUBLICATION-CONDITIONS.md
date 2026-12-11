# Conditions de publication du Core et protections du remote

**Statut : document de conditions. Aucune publication, aucun push, aucun tag n'a ete effectue. Aucune protection n'est active, et aucune n'est presentee comme active.**

## 1. Remote et reference

| Element | Valeur observee le 2026-12-11 |
|---|---|
| Remote unique | `origin` → `https://github.com/GedeonTch/sentinelX.git` |
| Branche courante | `a4-arena` |
| HEAD | `7247806046692b281eee58b774d68d6b38f89d0b` (`C`) |
| Format d'objet | `sha1` |
| Branche par defaut | `main` (verifie le 2026-12-11) |
| Tags de release | aucun tag SXAG observe (local et remote, 2026-12-11) |
| Protections de branche | `NON ACTIVES` — API GitHub 404 « Branch not protected » sur `a4-arena` et `main` |
| Secret scanning / push protection | actives sur le depot public (verifie le 2026-12-11) |

Le Core ne vit que sous `sxag/core/` dans ce depot. Aucun depot separe, aucun submodule, aucun chemin absolu.

## 2. Objet de release

| Element | Regle |
|---|---|
| Manifeste | `sxag/manifest/core-manifest.v1.json`, octets canoniques RFC 8785 |
| Descripteur | `sxag/manifest/releases/<core_release_id avec ':' remplaces par '-'>.json`, treize membres, `commit` inclus |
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

**Verification du 2026-12-11.** L'API GitHub renvoie `404 Branch not protected` pour `a4-arena` et pour `main` : aucune des six protections de branche n'est active. Le depot est public ; `secret_scanning` et `secret_scanning_push_protection` sont actives. Aucun tag SXAG n'existe. Ces constats ne modifient aucune protection et ne constituent pas une autorisation de publication.

## 4. Avertissement explicite

Git n'est pas une protection physique contre la reecriture d'historique. `commit --amend`, `rebase`, `filter-branch` et `push --force` produisent un autre commit. L'amendement A1 le declare : le depot permet la detection, jamais l'empechement.

## 5. Checklist avant publication

1. Commit `C` cree par un acteur autorise, contenant `sxag/core/` et `.gitattributes`. Etat : fait, `C` = `7247806046692b281eee58b774d68d6b38f89d0b`.
   Le nom du fichier descripteur ne contient aucun `:` : `core:0.1.0:<digest>` devient `core-0.1.0-<digest>.json`. La valeur de `core_release_id` garde ses `:` et n'est pas modifiee.
2. Les etapes 1 a 7 de D5-G executees depuis `C`, avec les sorties conservees.
3. Manifeste final identique au candidat, `manifest_digest` recalcule.
4. Descripteur ecrit avec `commit`, `manifest_digest`, `core_release_id` et le membre `provenance` (producer, reviewer, owner, autorisation, date), treize membres au total ; aucun champ `author` ou `reviewer` separe.
5. Recalcul independant par Copilot, rapport date conserve sous `sxag/evidence/`. Etat : fait, `COPILOT-REVIEW-2026-12-10.md` et `COPILOT-VERIFICATION-RECORD-2026-12-10.md`.
6. Tag `sxag-core-v<version>` cree apres le recalcul, jamais avant. Etat : aucun tag cree ; interdit dans la migration selective du 2026-12-11.
7. Acceptation du Lot 0 par le proprietaire. Etat : fait, `ACCEPTED WITH RESERVATIONS` (2026-12-10).
8. Ne pas publier de GitHub Release dans la migration selective. Etat : aucune release ; descripteur `NOT PUBLISHED`.
