# SXAG — Lot 0 : rapport definitif D5-G et cloture (2026-12-10)

**Statut : `LOT 0 FINALIZATION REPORT`.** D5-G est execute sur un commit reel, le calcul independant a reussi, et les sept criteres d'acceptation de C8 §7.1 sont satisfaits, avec deux reserves nommees. A la date initiale du rapport (2026-12-10), le Lot 0 n'etait pas encore accepte : l'acceptation est un acte du proprietaire.

> **Mise a jour 2026-12-11.** Le proprietaire a accepte le Lot 0 avec les deux reserves declarees, choisi la version `0.1.0` et autorise le Lot 1. Le verdict technique et les mesures de ce rapport restent inchanges ; seul le statut d'acceptation est mis a jour.

## 1. References figees

| Element | Valeur |
|---|---|
| Depot | `/home/anonymous/sentinelX` ; racine Git exacte verifiee |
| Remote `origin` | `https://github.com/GedeonTch/sentinelX.git` |
| Branche | `a4-arena` |
| Format d'objet | `sha1` |
| Commit `C` | `7247806046692b281eee58b774d68d6b38f89d0b` |
| Commit parent | `b763ca1c18160b76ea0683a1e88cfdf45eb1734a` |
| Tree racine de `C` | `041484d7283231846bf3134eb7fe6d4fe24ed69a` |
| Sous-arbre `C:sxag/core` | `4ba293388054fed633418e787cc7ef233f34ee8e` |
| Manifeste | `sxag/manifest/core-manifest.v1.candidate.json`, 2476 octets, 15 entrees |
| `manifest_digest` | `155b30c1ea70454bdfbee046308119f021b30e365f808d2896bec60fd2696d26` |
| Descripteur de preuve | `sxag/manifest/d5-g-release-evidence.v1.json` |
| Version | `NOT ASSIGNED` |
| `core_release_id` | non forme (`null`) |
| Etat de publication | `NOT PUBLISHED` |

## 2. Les huit etapes de D5-G

| # | Etape | Commande | Etat | Resultat |
|---|---|---|---|---|
| 1 | Verifier racine, remote, format | `git rev-parse --show-toplevel` ; `git remote get-url origin` ; `git rev-parse --show-object-format` | `DONE` | racine exacte, remote unique, `sha1` |
| 2 | Resoudre le commit `C` | `git rev-parse --verify "7247806^{commit}"` | `DONE` | `7247806046692b281eee58b774d68d6b38f89d0b` |
| 3 | Refuser un clone partiel | `git rev-list --objects --missing=print "$C" \| grep -c '^?'` | `DONE` | `0` objet manquant |
| 4 | Lister le perimetre | `git ls-tree -r "$C" -- sxag/core` | `DONE` | 15 lignes |
| 5 | Compte, modes, liens, submodules | `git ls-tree -r "$C" -- sxag/core \| awk '{print $1}' \| sort \| uniq -c` | `DONE` | `15 100644` ; 0 lien, 0 submodule |
| 6 | Calculer les 15 `sha256` | `git cat-file blob "$C:sxag/core/<source>" \| sha256sum` | `DONE` | 15/15 identiques au manifeste |
| 7 | Ecrire manifeste et descripteur | manifeste canonique + descripteur de preuve | `DONE — descripteur de preuve sans version` | digest reproduit ; `core_release_id` non forme |
| 8 | Recalcul independant | Copilot, clone propre | `PASS` | recalcul concordant |

## 3. Preuves d'integrite du commit

| Controle | Resultat |
|---|---|
| Fichiers dans `C` | 20, tous en `A`, tous dans le perimetre autorise |
| Fichiers etrangers au perimetre | 0 |
| Fichiers sous `sxag/core` | 15 |
| Modes | 15 x `100644` ; aucun `120000`, `160000`, `100755` |
| Blobs distincts | 15 |
| `id` distincts | 15 |
| `source` distinctes | 15 |
| `sha256` distincts | 15 |
| Transformation Git des octets | aucune : `.gitattributes` porte `sxag/core/** -text` |
| Correspondance manifeste / blobs | 15/15, octet par octet |
| Digest recalcule sur les octets canoniques | `155b30c1ea70454bdfbee046308119f021b30e365f808d2896bec60fd2696d26` |
| Fichiers suivis deja modifies, hors commit | 4, inchanges |
| Index apres commit | vide |

## 4. Verification independante

| Element | Valeur |
|---|---|
| Acteur | Copilot, reviewer independant (D14, C8 §8.4 role 4) |
| Distinction du producteur | oui : le producteur est Freebuff (role 1) |
| Methode | clone propre, `git cat-file` sur les blobs de `C`, recalcul du digest canonique |
| Resultat | `PASS` (2026-12-10) |
| Rapport dans ce depot | non conserve : resultat transmis par le proprietaire |

Reproduction locale par le producteur, pour controle de coherence seulement : clone temporaire de `C` sous `/tmp`, 15/15 empreintes identiques, digest identique, clone supprime ensuite. Ce calcul ne remplace pas la verification independante (C8 §2.4.4 etape 5).

## 5. Critere par critere — C8 §7.1, ligne Lot 0

| # | Critere exact de C8 §7.1 | Etat | Preuve |
|---|---|---|---|
| 1 | 13 invariants presents un par un | `SATISFAIT` | C8 §4.3, 13 lignes `INV-1` a `INV-13`, aucun renvoi groupe |
| 2 | 13 invariants signes | `SATISFAIT` | 13 approbations individuelles enregistrees le 2026-12-10 (dossier §4.2) ; A1-5 etablit que l'approbation ecrite suffit, sans signature cryptographique |
| 3 | 15 identifiants figes par D5, avec `source` et `sha256` | `SATISFAIT` | 15 `id`, 5 `kind`, 15 `source`, 15 `sha256` calcules depuis les blobs de `C` |
| 4 | Manifeste conforme a §2.4, digest recalcule par un tiers | `SATISFAIT` | manifeste JCS, 15 entrees triees, digest externe ; recalcul Copilot `PASS` |
| 5 | Confinement D2 prouve | `SATISFAIT AVEC RESERVE` | option A, `OWNER ACCEPTED WITH RESERVATION` ; risque residuel du depot parent declare |
| 6 | Inventaire avant/apres identique, aucune ecriture de code | `SATISFAIT` | aucun code applicatif ; ajout limite a `sxag/` et `.gitattributes` |
| 7 | (condition d'ouverture) contrat C8 approuve | `SATISFAIT` | `OWNER APPROVED — A1 APPLIED`, 2026-12-10 |

Les criteres de C8 §7.1 ne mentionnent ni D3 ni D4 : ils ne sont pas exiges ici, et l'arbitrage proprietaire les place plus tard.

## 6. Verdict

**Les sept criteres mesurables sont satisfaits.** Deux reserves sont nommees, aucune n'est bloquante au sens de C8 §7.1 :

1. **D2 avec reserve.** Le depot parent `/home/anonymous` existe toujours. L'exclusion est une mitigation, pas un isolement. Le proprietaire a accepte cette reserve.
2. **Rapport Copilot non archive dans le depot.** Le resultat `PASS` est transmis, mais aucun fichier de ce depot ne le porte. Une copie est necessaire pour que la preuve soit resolvable depuis le depot.

Deux elements restent ouverts et ne bloquent pas le Lot 0 :

- `version` = `NOT ASSIGNED`, donc `core_release_id` non forme et aucune release declaree ;
- les six protections GitHub sont `NON ACTIVES`.

**Verdict technique : `CONFORME — AVEC DEUX RESERVES DECLAREES`.** Ce verdict n'est pas une acceptation (C8 `IC-R1`, `IC-O8`). Seul le proprietaire accepte le Lot 0.

## 7. Blocages reellement restants

| # | Blocage | Effet | Action minimale |
|---|---|---|---|
| 1 | Aucune acceptation du Lot 0 | Le Lot 1 ne demarre pas (`IC-O1`) | Decision proprietaire datee |
| 2 | Aucune autorisation du Lot 1 | Le Lot 1 ne demarre pas | Decision datee, limitee au lot, au perimetre et au tuple |
| 3 | `version` non choisie | `core_release_id` impossible ; critere B1 du Lot 1 non mesurable | Choix du mainteneur, documente |
| 4 | Rapport Copilot non archive | Preuve non resolvable depuis le depot | Deposer le rapport sous `sxag/evidence/lot-0/` |
| 5 | C06 `BLOCKED` | Aucune declaration `FULL` pour la capacite concernee ; effet au Lot 4B | Run reel Linux avec les neuf preuves |
| 6 | Protections GitHub non actives | Detetction seule, pas d'empechement | Action proprietaire sur GitHub |

## 8. Ce que ce rapport ne prouve pas

1. Il ne prouve pas l'immuabilite : un commit ulterieur ou une reecriture d'historique produit un autre `C`. Git permet la detection, pas l'empechement.
2. Il ne prouve pas la conformite fonctionnelle du Core ni d'aucun adapter. Aucun code SXAG n'existe.
3. Il ne leve pas C06 : aucun run Linux reel n'a eu lieu.
4. Il ne declare aucune release et n'approuve aucune version.
5. Il ne remplace pas l'acceptation du proprietaire.

## 9. Etat Git de cette mission

| Element | Avant | Apres |
|---|---|---|
| HEAD | `7247806046692b281eee58b774d68d6b38f89d0b` | inchange : aucun commit dans cette mission |
| Branche | `a4-arena` | identique |
| Index | vide | vide |
| Fichiers suivis modifies (` M`) | 4 | 4, non touches |
| Entrees non suivies | 14 | 14 + les fichiers produits par cette mission |
| `git add`, commit, push, tag | aucun | aucun |

---

*Rapport produit par Buffy (agent Freebuff), role 1 (implementeur) et role 3 (preparateur de rapport). Il ne s'auto-accepte pas et ne signe rien.*
