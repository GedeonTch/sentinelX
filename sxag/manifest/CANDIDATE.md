# Manifeste candidat du Core — non publie, non opposable

**Statut : `CANDIDATE — NOT A RELEASE` (2026-12-10).** Ce fichier n'est pas un manifeste de release. Il n'est cite par aucun descripteur, ne porte aucun `core_release_id` et ne remplace pas D5.

| Element | Valeur |
|---|---|
| Fichier | `sxag/manifest/core-manifest.v1.candidate.json` |
| Octets | 2476 |
| `manifest_digest` (SHA-256 des octets ci-dessus) | `155b30c1ea70454bdfbee046308119f021b30e365f808d2896bec60fd2696d26` |
| Entrees | 15 |
| Schema | `manifest_version = "1"`, serialisation RFC 8785, ordre par `id`, UTF-8 sans BOM, sans fin de ligne |
| `core_release_id` | **non forme** : la `version` est un choix du mainteneur, et aucun commit ne contient encore `sxag/core/` |
| Descripteur de release | **aucun** : le membre `commit` exigerait un commit existant |

## Pourquoi ce fichier n'est pas encore une preuve

La methode `D5-G` (C8 revise par A1, §2.4.8) exige que chaque `sha256` et le `manifest_digest` soient calcules depuis les objets d'un commit `C`. Aujourd'hui :

1. les 15 composants existent sous `sxag/core/`, mais ils ne sont pas suivis par Git (`??` dans `git status`) ;
2. aucun commit ne contient `sxag/core/` ;
3. il n'existe donc aucun `C`, et l'etape 2 de la procedure D5-G ne peut pas aboutir : resultat `BLOCKED`.

Les octets ci-dessus ont ete calcules sur l'arbre de travail, et controles contre un arbre Git temporaire hors depot (voir `sxag/evidence/lot-0/D5-G-PREPARATION-2026-12-10.md`). Cette egalite est un controle de coherence, pas une preuve de release : l'etape 3 de D5-G interdit de lire le working tree.

## Ce qu'il reste a faire, dans cet ordre

1. Un acteur autorise commite `sxag/core/` et `.gitattributes`, et donne l'identifiant complet `C` (`git rev-parse --verify "HEAD^{commit}"`).
2. Le producteur execute les etapes 1 a 7 de D5-G depuis `C` : `git ls-tree -r -z "$C" -- sxag/core`, puis `git cat-file blob "$C:sxag/core/<source>" | sha256sum`.
3. Si les 15 `sha256` et le `manifest_digest` sont identiques a ce fichier, le manifeste candidat devient `sxag/manifest/core-manifest.v1.json`. Sinon, il est regenere : aucun ecart n'est tolere.
4. Le mainteneur choisit la `version`, puis le descripteur `sxag/manifest/releases/core:<version>:<manifest_digest>.json` est ecrit avec les treize membres de C8 §2.4.4, `commit` inclus.
5. Copilot, acteur distinct, refait le calcul depuis un clone neuf et consigne son rapport. Sans ce rapport, D5 reste `BLOCKED`.

## Controle independant — commandes exactes

```sh
git clone https://github.com/GedeonTch/sentinelX.git /tmp/sxag-review
cd /tmp/sxag-review
C=<commit fourni par le producteur>
git cat-file -e "$C^{commit}"
git ls-tree -r "$C" -- sxag/core | wc -l                      # attendu : 15
git ls-tree -r "$C" -- sxag/core | awk '{print $1}' | sort -u  # attendu : 100644
for f in $(git ls-tree -r --name-only "$C" -- sxag/core); do git cat-file blob "$C:$f" | sha256sum; done
sha256sum sxag/manifest/core-manifest.v1.json                 # attendu : 155b30c1ea70454bdfbee046308119f021b30e365f808d2896bec60fd2696d26
```

Comparaison attendue : les 15 empreintes et le `manifest_digest` doivent etre identiques, octet par octet. Un ecart, un fichier absent du tree, un mode different de `100644`, ou un `sha256` recalcule different produit `BLOCKED`.
