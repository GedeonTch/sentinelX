# SXAG — Lot 1 : mission de revue independante (a transmettre a Copilot)

**Destinataire :** Copilot, reviewer independant (C8 §8.4 role 4 ; D14).
**Emetteur :** proprietaire SXAG (mission transmise par l'intermediaire de Buffy).
**Date :** 2026-12-10.
**Objet examine :** Lot 1, Core Component Store.
**Statut du lot :** `DELIVERED — PENDING INDEPENDENT REVIEW`. Aucune acceptation n'est prononcee.

## 0. Limites de la mission

1. Perimetre borne : `sxag/core/`, `sxag/manifest/`, `sxag/tools/`, `sxag/evidence/lot-1/`, `tests/test_sxag_core_manifest.py`. Aucun autre fichier.
2. Aucune modification : la revue est en lecture seule. Ne pas editer le depot, ne pas committer, ne pas pousser.
3. `sxag/core/` ne doit pas etre modifie. Une modification invalide la revue.
4. Aucun avis sur le Lot 2, sur D6, sur D7 ni sur un adapter. Aucune capacite `FULL` n'est evaluee ici.
5. Ne pas rouvrir les decisions deja approuvees (Lot 0 accepte avec reserves, D2, version `0.1.0`, D14, M-1, D3/D4).

## 1. Reference a verifier

| Element | Valeur attendue |
|---|---|
| Depot | `https://github.com/GedeonTch/sentinelX.git` |
| Branche | `a4-arena` |
| Commit `C` | `7247806046692b281eee58b774d68d6b38f89d0b` |
| Tree racine | `041484d7283231846bf3134eb7fe6d4fe24ed69a` |
| Sous-arbre `sxag/core` | `4ba293388054fed633418e787cc7ef233f34ee8e` |
| Version | `0.1.0` |
| `manifest_digest` | `155b30c1ea70454bdfbee046308119f021b30e365f808d2896bec60fd2696d26` |
| `core_release_id` | `core:0.1.0:155b30c1ea70454bdfbee046308119f021b30e365f808d2896bec60fd2696d26` |
| Descripteur | `sxag/manifest/releases/core-0.1.0-155b30c1ea70454bdfbee046308119f021b30e365f808d2896bec60fd2696d26.json` |
| SHA-256 du descripteur | `98c9e0b6501ed99eb594bc66f749a4a8335afd29d630d4fce03441f18a92c792` |
| Manifeste | `sxag/manifest/core-manifest.v1.json`, 2476 octets |

**Note sur l'etat non commite.** Le commit `C` contient `sxag/core/`, le manifeste candidat et les preuves du Lot 0. Les livrables du Lot 1 (outil, manifeste final, descripteur, preuves, tests) ne sont pas encore commites : aucun commit n'a ete autorise apres `C`. La revue porte donc sur l'arbre de travail, ancree sur `C` pour les octets du Core. Le reviewer doit le dire dans son verdict.

## 2. Preparation

```sh
git clone https://github.com/GedeonTch/sentinelX.git /tmp/sxag-lot1-review
cd /tmp/sxag-lot1-review
git checkout 7247806046692b281eee58b774d68d6b38f89d0b
git rev-parse HEAD
git status --porcelain | wc -l          # attendu : 0
```

Recopier ensuite, depuis le poste du proprietaire, les livrables non commites du Lot 1 : `sxag/tools/`, `sxag/manifest/core-manifest.v1.json`, `sxag/manifest/releases/`, `sxag/evidence/lot-1/`, `tests/test_sxag_core_manifest.py`. Consigner le SHA-256 de chaque fichier recu avant tout calcul.

## 3. Tache 1 — recalculer le manifeste et le digest depuis les objets de `C`

```sh
git ls-tree -r 7247806046692b281eee58b774d68d6b38f89d0b -- sxag/core | wc -l    # 15
git ls-tree -r 7247806046692b281eee58b774d68d6b38f89d0b -- sxag/core | awk '{print $1}' | sort -u  # 100644
for f in $(git ls-tree -r --name-only 7247806046692b281eee58b774d68d6b38f89d0b -- sxag/core); do
  printf '%s  %s\n' "$(git cat-file blob 7247806046692b281eee58b774d68d6b38f89d0b:$f | sha256sum | cut -d' ' -f1)" "$f"
done
sha256sum sxag/manifest/core-manifest.v1.json
```

Attendu : 15 empreintes identiques au manifeste, et `155b30c1…6d26` pour le manifeste. Recalculer aussi le digest canonique avec un outil distinct de celui du producteur : JSON trie, sans espace, UTF-8 sans BOM, sans fin de ligne.

## 4. Tache 2 — verifier les 13 membres du descripteur

Le descripteur doit porter exactement ces 13 membres, ni plus ni moins :

`descriptor_version`, `core_release_id`, `version`, `manifest_digest`, `manifest`, `entry_count`, `commit`, `root_tree`, `core_subtree`, `repository`, `integrity`, `provenance`, `publication`.

Controles exiges :

1. `core_release_id == "core:" + version + ":" + manifest_digest`, exactement.
2. `commit` se resout dans le depot et son tree contient les 15 `source`.
3. `root_tree` et `core_subtree` sont egaux a `git rev-parse` sur ce commit.
4. `entry_count` vaut 15 et `manifest.entries` aussi.
5. `manifest.file` designe un fichier present, de 2476 octets, dont le SHA-256 vaut `155b30c1…6d26`.
6. `version` est non vide, non composee d'espaces, ASCII imprimable, sans `:`.
7. `publication.state` vaut `NOT PUBLISHED`, et aucun tag, aucun push n'est revendique.
8. La valeur de `core_release_id` garde ses `:` ; seul le nom du fichier utilise des `-`.

Signaler tout membre manquant, en trop, ou de type inattendu comme `BLOCKED`.

## 5. Tache 3 — rejouer B1 a B4

| # | Critere | Commande ou geste | Attendu |
|---|---|---|---|
| B1 | Identifiant deterministe | `python3 sxag/tools/core_manifest.py release-id --commit 7247806 --version 0.1.0` puis une seconde fois | deux sorties identiques, egales a `core:0.1.0:155b30c1…6d26` |
| B2 | Inventaire complet et digest concordant | `python3 sxag/tools/core_manifest.py verify --commit 7247806` | `RESULT PASS`, 15 entrees, digest attendu |
| B3 | Sources ECC inchangees | `git diff --name-only 7247806 -- sxag/core` | sortie vide |
| B4 | Ecriture refusee depuis un consommateur simule | appeler `ConsumerView.write_component("README.md", b"x")` ; puis comparer l'empreinte de `README.md` | exception `ReadOnlyViolation` ; empreinte inchangee `016dfe93…3fe63` |

Executer B1 dans deux processus distincts : c'est la condition de C8 §2.4.4 etape 5.

## 6. Tache 4 — portabilite des chemins Windows et Linux

1. Le nom du descripteur ne contient aucun caractere `<>:"/\|?*`, aucun caractere de controle, aucun espace ni point final, et n'est pas un nom reserve Windows (`CON`, `NUL`, `COM1`, `LPT1`...).
2. Le nom suit `[A-Za-z0-9][A-Za-z0-9._-]*.json` et mesure moins de 255 octets.
3. Les 15 `source` du manifeste sont des chemins relatifs POSIX, sans `..`, sans `\`, sans `/` initial.
4. Verifier que `descriptor_filename()` reproduit le nom du fichier present, et que le fichier contient bien le `core_release_id` avec `:`.

Aucun run Windows n'a eu lieu. Le dire dans le verdict : `NOT TESTED` sur Windows, verifie par regle et par test local.

## 7. Tache 5 — tests et integrite des 15 composants

```sh
python3 -m pytest tests/test_sxag_core_manifest.py -q
```

Attendu : `17 passed`, code de sortie 0. Copier la sortie complete.

Verifier ensuite : 15 lignes sous `sxag/core/`, 15 `id` distincts, 15 `source` distinctes, 15 `sha256` distincts, 15 blobs distincts, aucun mode autre que `100644`, aucun lien symbolique, aucun submodule, `sxag/core/** -text` dans `.gitattributes`.

## 8. Verdict attendu

Un seul verdict, avec preuves :

| Verdict | Sens |
|---|---|
| `PASS` | toutes les taches passent, aucune divergence d'octet, aucun membre manquant |
| `FAIL` | un controle applicable echoue, par exemple une empreinte divergente ou un `core_release_id` qui ne se reconstruit pas |
| `BLOCKED` | un controle n'est pas verifiable : commit non resoluble, livrable manquant, etat non commite impossible a etayer |

Le verdict doit citer : commit examine, SHA-256 des fichiers recus, sorties des commandes, ecarts trouves, et les limites. Un verdict technique n'est ni une acceptation de lot, ni une autorisation (`IC-R1`).

## 9. Preuves a joindre

1. Sortie de `git rev-parse HEAD` et `git status --porcelain` apres checkout.
2. Les 15 empreintes recalculees et le digest recalcule.
3. Table de controle des 13 membres, une ligne par membre.
4. Sorties de B1 (deux fois), B2, B3, B4.
5. Sortie de `pytest`.
6. Controles de portabilite.
7. Verdict et limites.

Deposer le rapport sous `sxag/evidence/lot-1/`, nomme `COPILOT-REVIEW-2026-12-10.md`. Ne pas modifier les fichiers examines.
