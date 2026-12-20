# ECC-IMPLEMENTATION-CONTRACT-C8-AMENDMENT-A1.md — Amendement ciblé A1

**Statut : `APPROVED — APPLIED` (2026-12-10).** Les huit arbitrages A1-1 à A1-8 ont été approuvés par le propriétaire, et les quinze blocs de remplacement du §3 ont été appliqués au contrat C8. L'amendement reste un document séparé : C8 est le document de base, A1 est sa révision ciblée. Aucun C9 n'est créé. Le Core SXAG est intégré au dépôt SentinelX, et la méthode D5 par image Btrfs est remplacée par la méthode Git native `D5-G`.

**Document cible :** `ECC-IMPLEMENTATION-CONTRACT-C8.md`, SHA-256 d'entrée `d51286c41f83e4c9720ef27e05aef07cc77e1c6fdd78d391867507712870ad02`, 1 174 lignes, statut d'entrée `OWNER APPROVED — WITH D5 RESERVATION`. Après application : statut `OWNER APPROVED — A1 APPLIED`, 1 158 lignes, SHA-256 `a7f9e07f2943f61497de7c4b7bcf9a6e617993fb096e8ac1459c8c32e0e36639` (voir §11). Dépôt SentinelX, HEAD `b763ca1c1816` (`docs(credentials): finalize vault policy and CLI documentation`), format d'objet Git `sha1`.

**Ce que A1 remplace, et rien de plus :** §2.2 (phrase d'inventaire observé), §2.4.1 (`source`), §2.4.2 règles 1 et 5, §2.4.4 étape 1, §2.4.5 (membre `commit`), §2.4.6, §2.4.8 à §2.4.11, §7.3 règle 14, §11 ligne 5, §12.2 ligne D5, §13, en-tête. Toutes les autres sections restent inchangées, mot pour mot.

**Ce que A1 ne fait pas :** aucun nouveau dépôt, aucun submodule, aucune réécriture intégrale, aucune modification de R8 ni de R8 §6, aucune modification du code NetLab, aucun commit, aucun push, aucune revue générale, aucune suppression de garantie sans soumission explicite (§6).

---

## 1. Structure monorepo proposée

### 1.1 Racine unique et préfixe

Tout le SXAG vit sous le préfixe `sxag/` du dépôt SentinelX. Ce préfixe évite quatre collisions réelles : le dépôt porte déjà un paquet Python `core/`, un répertoire `templates/`, un répertoire `scripts/` et un répertoire `docs/`. Aucun de ces chemins n'est déplacé.

```text
sentinelx/                                   racine Git (git rev-parse --show-toplevel)
├── sxag/
│   ├── core/                                SEULE source normative du Core (15 fichiers)
│   │   ├── SENTINELX-COMPLIANCE.md
│   │   ├── LICENSE
│   │   ├── NOTICE.md
│   │   ├── README.md
│   │   ├── agents/
│   │   │   ├── code-reviewer.md
│   │   │   ├── python-reviewer.md
│   │   │   ├── security-reviewer.md
│   │   │   └── build-error-resolver.md
│   │   ├── skills/
│   │   │   ├── verification-loop/SKILL.md
│   │   │   ├── security-review/SKILL.md
│   │   │   └── tdd-workflow/SKILL.md
│   │   ├── rules/python-sentinelx.md
│   │   └── templates/
│   │       ├── LOT-PLAN-TEMPLATE.md
│   │       ├── REVIEW-REPORT-TEMPLATE.md
│   │       └── VERIFICATION-REPORT-TEMPLATE.md
│   ├── manifest/
│   │   ├── core-manifest.v1.json            15 entrées, sérialisation RFC 8785
│   │   └── releases/<core_release_id>.json  descripteur, un fichier par release
│   ├── tools/
│   │   ├── sxag-digest.py                   producteur du manifeste (Lot 1)
│   │   └── sxag-verify.py                   vérificateur pour tiers (Lot 1)
│   ├── adapters/<adapter>/                  un répertoire par adapter, indépendants
│   ├── registry/                            données déclaratives (Lot 3)
│   ├── harness/                             Conformance Harness (Lot 4A)
│   ├── gates/                               gate d'activation (Lot 6)
│   └── evidence/                            preuves datées, run results, recalculs
├── agent-exchange/ecc-core-editor-adapters/ contrats C1–C8, A1, 7 rapports (hors Core)
├── core/  sentinel/  detect/  recon/  tests/  docs/  scripts/  templates/   code NetLab, inchangé
```

### 1.2 Ce qu'un clone complet récupère

| Élément exigé par la mission | Chemin dans le dépôt | Statut |
|---|---|---|
| Core (15 composants) | `sxag/core/` | à créer (copie du Store, §1.4) |
| Agents (4) | `sxag/core/agents/` | idem |
| Skills (3) | `sxag/core/skills/` | idem |
| Rules (1) | `sxag/core/rules/` | idem |
| Templates (3) | `sxag/core/templates/` | idem |
| Adapters | `sxag/adapters/` | à créer au Lot 5 |
| Registry | `sxag/registry/` | à créer au Lot 3 |
| Conformance Harness | `sxag/harness/` | à créer au Lot 4A |
| Manifeste de release | `sxag/manifest/` | à créer au Lot 0, avec D5 |

Un `git clone` du dépôt donne tout cela sans configuration locale, sans variable d'environnement, sans chemin absolu, sans accès administrateur. Les sept rapports ECC restent hors du Core, à leur emplacement actuel, et ne sont donc jamais décrits par le manifeste : le préfixe décrit est `sxag/core/`, rien d'autre (§2.2).

### 1.3 Règles de chemin

1. Tout chemin du Core est relatif au préfixe `sxag/core/` et écrit en POSIX.
2. Aucun chemin absolu, aucune variable d'environnement, aucun `~`, aucun `$HOME` dans un manifeste, un descripteur ou un script.
3. Aucun lien symbolique dans `sxag/core/` : le mode Git `120000` est refusé (§2.5).
4. Aucun submodule : `.gitmodules` ne couvre jamais `sxag/`, et le tree ne porte aucun mode `160000`.
5. Le dépôt est identifié par `git rev-parse --show-toplevel` et par l'URL du remote consignée dans le descripteur. Un clone d'un autre dépôt produit `BLOCKED`.

### 1.4 Reprise du Store existant

Le Store actuel `/home/anonymous/sandbox/ECC-SentinelX` reste intact et devient historique. Les 15 composants sont copiés une seule fois vers `sxag/core/`, avec leurs octets exacts, et deviennent la seule source normative. Aucune double maintenance : après la copie, le Store sandbox n'est plus cité comme source par aucun manifeste. Les sept rapports restent dans `agent-exchange/ecc-core-editor-adapters/`.

Cette copie est une écriture d'implémentation au sens de D2 : elle n'a lieu qu'après validation des huit points de D2 (§8.2, inchangé) et autorisation propriétaire.

---

## 2. D5 révisé — méthode `D5-G`, contenu identifié par un commit Git

### 2.1 Principe

Un digest ne vaut que si deux acteurs indépendants lisent les mêmes octets et si la source ne peut pas changer sous la lecture. Git fournit cette propriété sans privilège et sans périphérique : le contenu est stocké par objet adressé par son hash, et un commit désigne un tree figé. La méthode `D5-G` lit les octets **des objets du commit**, jamais du working tree.

Ce que `D5-G` remplace : le snapshot de sous-volume Btrfs, le montage par image de bouclage, la copie de release, le second snapshot en lecture seule, la résolution `openat2`, et les 16 étapes d'administration de la méthode S1.

Ce que `D5-G` conserve : les 15 identifiants et 5 `kind` approuvés, le schéma `{id, kind, source, sha256}`, la sérialisation RFC 8785, l'ordre par `id`, le digest externe, la formule `core_release_id = core:<version>:<manifest_digest>` fixée par R8 §6, et le recalcul indépendant par un tiers distinct du producteur.

### 2.2 Entrées et identité

| Élément | Règle |
|---|---|
| Commit de référence `C` | Identifiant complet produit par `git rev-parse --verify <ref>^{commit}`. Longueur native du dépôt (`git rev-parse --show-object-format` : `sha1` ou `sha256`). Aucune longueur codée en dur dans un manifeste ou un script |
| Préfixe décrit | `sxag/core` exactement. Le manifeste, le descripteur, `sxag/evidence/` et les 7 rapports sont hors préfixe : aucun champ du manifeste ne décrit son propre fichier (§2.4.3 conservé) |
| Chemin d'une entrée | `source` relatif à `sxag/core/` ; chemin complet dans le dépôt : `sxag/core/<source>` |
| Octets d'une entrée | `git cat-file blob <C>:sxag/core/<source>`. Aucune autre voie |
| Type d'une entrée | mode Git `100644` obligatoire. `120000` (lien symbolique), `160000` (submodule) et `100755` sont refusés |
| Identité d'une entrée | `sha256` = SHA-256 des octets du blob |
| Unicité | 15 `id` distincts, 15 `source` distinctes, 15 blobs distincts, comparaison octet par octet, sans repli de casse |

Le format de hash du dépôt Git n'est **pas** imposé au manifeste. Le manifeste ne contient aucun hash Git : il contient 15 SHA-256 calculés séparément, plus un `source` relatif. Le commit est consigné dans le descripteur, pas dans le manifeste.

### 2.3 Procédure de calcul `D5-G`

| # | Étape | Commande exacte | Preuve à conserver |
|---|---|---|---|
| 1 | Vérifier la racine et le dépôt | `git rev-parse --show-toplevel` ; `git remote get-url origin` ; `git rev-parse --show-object-format` | Sortie des trois commandes |
| 2 | Résoudre le commit | `git rev-parse --verify "<ref>^{commit}"` | Identifiant complet `C` |
| 3 | Refuser un clone partiel | `git rev-list --objects --missing=print "$C" \| grep -c '^?'` doit valoir `0` ; refuser un dépôt cloné avec `--filter=blob:none` sans `git fetch --refetch` | Sortie `0` |
| 4 | Lister le périmètre | `git ls-tree -r -z "$C" -- sxag/core` | Liste triée des 15 lignes `100644 blob <oid>\t<sxag/core/...>` |
| 5 | Contrôler compte, modes, symlinks, submodules | 15 lignes exactement ; aucun mode autre que `100644` ; `git ls-tree "$C" -- sxag \| grep -c '^160000'` = `0` | Sortie des contrôles |
| 6 | Calculer les 15 SHA-256 | `git cat-file blob "$C:sxag/core/<source>" \| sha256sum` pour chaque `source`, ou `git cat-file --batch` pour une passe unique | 15 lignes `sha256  sxag/core/<source>` |
| 7 | Écrire le manifeste et le descripteur | `sxag/tools/sxag-digest.py --commit "$C" --version "<version>"` (Lot 1) ou commande ad hoc consignée mot pour mot (§6, A1-8) | `core-manifest.v1.json`, `manifest_digest`, `core_release_id`, descripteur |
| 8 | Recalcul indépendant | Acteur distinct : clone neuf, `git cat-file` uniquement, recomparaison octet par octet (§2.6) | Rapport du tiers : identique ou écart |

Les étapes 1 à 6 ont été exécutées sur ce dépôt pour valider la méthode : `git cat-file blob b763ca1c1816:README.md | sha256sum` et `sha256sum README.md` donnent `041d1cd21da583caa0fd06e09795b5750f7fc6e2363d82ec9699a438b04cbc4b` ; `git ls-tree -r HEAD -- README.md` donne une ligne `100644 blob 16d8b0d9d498de04fbe57609437242d7f721e87c`. Le dépôt ne porte aucun `.gitattributes` à ce jour.

### 2.4 Descripteur de release

Un fichier par release : `sxag/manifest/releases/<core_release_id>.json`. Le nom du fichier ne remplace aucune valeur : les membres sont la référence.

| Membre | Type | Règle |
|---|---|---|
| `release_version` | chaîne | `"1"` pour ce schéma de descripteur |
| `version` | chaîne | Version du Core, quatre conditions de §2.4.5 |
| `commit` | chaîne | Identifiant complet du commit décrit, format natif du dépôt |
| `repository` | chaîne | URL du remote `origin`, sans identifiant ni jeton |
| `manifest_path` | chaîne | `sxag/manifest/core-manifest.v1.json`, ou copie figée de la release |
| `manifest_digest` | chaîne | 64 hexadécimaux minuscules, SHA-256 des octets canoniques du manifeste |
| `core_release_id` | chaîne | `core:<version>:<manifest_digest>` |
| `entry_count` | nombre | `15` |
| `date` | chaîne | `AAAA-MM-JJ` |
| `author` | chaîne | Acteur qui a produit le manifeste |
| `reviewer` | chaîne | Acteur distinct qui a recalculé (§2.6) |
| `review_ref` | chaîne | Référence de la preuve de recalcul |
| `tag` | chaîne ou absente | Nom du tag publié, si un tag existe. Jamais inventé |

Le descripteur est un objet JSON canonique RFC 8785, UTF-8 sans BOM, sans fin de ligne ajoutée par l'outil. Il n'est jamais membre du manifeste et il n'est jamais décrit par lui.

### 2.5 Contrôles du tree

Ces contrôles remplacent les contrôles de système de fichiers de §2.4.6 et §2.4.8.

1. `sxag/core` existe dans le tree de `C`.
2. `git ls-tree -r "$C" -- sxag/core` rend exactement 15 lignes, toutes en mode `100644 blob`.
3. Aucune ligne en mode `120000` ni `160000` sous `sxag/core`.
4. `.gitmodules`, s'il existe, ne couvre aucun chemin sous `sxag/`, et `git ls-tree "$C" -- sxag` ne contient aucune ligne `commit`.
5. Chaque `source` correspond à exactement une ligne du tree, octet par octet, casse comprise.
6. Les 15 blobs (`oid`) sont distincts : deux entrées de contenu identique sont refusées, ce qui conserve l'exigence « un composant compte une fois » d'`INV-2`.
7. Les 15 `id` sont distincts : comparaison d'octets, sans repli de casse.

Aucun contrôle ne dépend d'un inode, d'un `st_dev`, d'un point de montage, d'un chemin absolu, d'un horodatage ou du nom d'hôte. Un tiers sur une autre machine, avec un clone complet, refait les sept contrôles et obtient les mêmes résultats.

### 2.6 Recalcul indépendant par Copilot

| # | Étape du reviewer | Ce qu'elle prouve |
|---|---|---|
| 1 | `git clone <repository> /tmp/sxag-review` puis `cd` dans le clone | Le contenu vient des objets publiés, pas d'une copie locale |
| 2 | `git cat-file -e "<C>^{commit}"` | Le commit existe dans le dépôt publié |
| 3 | Refaire les contrôles 1 à 7 de §2.5 | Le périmètre, les modes et l'unicité sont conformes |
| 4 | Recalculer les 15 `sha256` par `git cat-file blob` | Les empreintes du manifeste correspondent aux octets du commit |
| 5 | Re-sérialiser les entrées reçues selon RFC 8785 et comparer les octets | Le manifeste est canonique, pas seulement logiquement égal |
| 6 | Recalculer `manifest_digest` et reconstruire `core_release_id` | Le descripteur est cohérent |
| 7 | Consigner le rapport avec date, acteur, commit, digest observé | La preuve est attribuable et datée |

Ce que ce recalcul prouve : le contenu publié correspond au manifeste, et le manifeste est reproductible. Ce qu'il ne prouve pas : qu'un acteur disposant de l'accès en écriture au dépôt n'a pas réécrit l'historique avant le clone (§2.7). Aucune capacité `FULL` n'est revendiquée par ce recalcul.

La capacité Copilot à exécuter ces commandes dans ce dépôt n'a pas été testée : statut `NOT TESTED`. Le recalcul reste exigé ; seul son exécutant est à confirmer.

### 2.7 Nature de la garantie, et limites

Le manifeste décrit exactement les octets stockés dans les objets du commit `C`. Git adresse le contenu par son hash : changer un octet produit un autre blob, donc un autre tree, donc un autre commit, donc un autre `manifest_digest` et un autre `core_release_id`. Une modification du contenu produit toujours une nouvelle identité de release.

**Aucune immuabilité physique n'est revendiquée.** Un acteur qui peut réécrire l'historique (`commit --amend`, `rebase`, `filter-branch`, `push --force`) peut produire un autre commit qui se présente comme le remplaçant de `C`. La protection est la **détection** : l'identifiant `C` est consigné hors du manifeste (descripteur, preuve datée, future entrée de Registry), et un historique réécrit ne reproduit pas `C`. Ce n'est pas un empêchement, et cette limite est déclarée, jamais niée.

Deux commits distincts peuvent produire le même `core_release_id` : c'est le cas lorsqu'un commit ne change aucun octet sous `sxag/core` (par exemple une modification du code NetLab). Ce cas est admis et tracé : le descripteur consigne le commit utilisé, et l'historique montre les deux. Une `version` déjà publiée ne se réutilise jamais avec un `manifest_digest` différent (§2.4.5, conservé).

La frontière de confiance administrateur reste déclarée : un accès administrateur au dépôt distant ou à l'hébergeur peut contourner ces contrôles. `D5-G` réduit la surface (aucun privilège local, aucun montage, aucun service) sans supprimer cette frontière.

### 2.8 Conditions de refus

Le résultat est `BLOCKED` si l'un de ces cas se produit :

1. `C` absent, non résoluble, ambigu, ou ne désigne pas un commit.
2. Le dépôt courant n'est pas le dépôt SentinelX attendu (racine ou URL de remote différente de celle du descripteur).
3. Un octet est lu depuis le working tree, une extraction, `git archive`, un `git show` filtré, `cp`, ou tout autre chemin que `git cat-file blob` / `git cat-file --batch`.
4. `sxag/core` est absent du tree de `C`.
5. Le nombre de blobs sous `sxag/core` n'est pas 15.
6. Un mode n'est pas `100644`, ou un lien symbolique, un submodule ou un `.gitmodules` couvrant le préfixe est présent.
7. Une `source` ne correspond à aucune ligne du tree, ou correspond avec une casse différente.
8. Deux entrées partagent le même blob, le même `id`, ou le même chemin.
9. Un `sha256` recalculé diffère des octets du blob.
10. Une règle `.gitattributes` applique `filter`, `ident` ou `working-tree-encoding` sous `sxag/core/**`, ou `text` n'y est pas désactivé.
11. Le manifeste n'est pas canonique : ordre, RFC 8785, encodage, membre supplémentaire, digest interne (§2.4.7 conservé).
12. Le descripteur est incohérent : `core_release_id` non reconstruit, `version` invalide ou réutilisée avec un autre `manifest_digest`, ou `commit` absent.
13. Une précondition est impossible à vérifier : `git` absent, objet manquant, clone partiel, accès au dépôt distant indisponible.

### 2.9 Règle de fichiers Git

Un fichier `.gitattributes` à la racine du dépôt porte une ligne unique :

```text
sxag/core/** -text
```

Motif : `text=auto` normalise les fins de ligne à l'ajout et changerait les octets stockés par rapport aux octets écrits ; `filter`, `ident` et `working-tree-encoding` changent les octets stockés ou extraits. `-text` stocke les octets tels quels. Le manifeste reste calculé sur les octets du blob, donc cette règle protège la correspondance entre le fichier écrit et le fichier publié.

### 2.10 Clauses remplacées et clauses ajoutées

| Identifiant | Statut | Exigence historique | Remplacé par | Effet |
|---|---|---|---|---|
| `IC-P19` | `SUPERSEDED BY IC-P20` (inchangé) | Fenêtre gelée déclarée | `IC-P20`, puis `IC-P22` | Aucune obligation active |
| `IC-P20` | `SUPERSEDED BY IC-P22` (A1) | Copie de release, fichiers indépendants, second snapshot en lecture seule, calcul depuis ce snapshot | `IC-P22` | Aucune obligation active |
| `IC-P21` | `SUPERSEDED BY IC-P23` (A1) | Snapshot `ro` attaché à l'objet, résolution `openat2` | `IC-P23` | Aucune obligation active |
| `IC-P22` | **ACTIVE** | — | — | Le contenu du Core est identifié par un commit ; lecture uniquement par objets Git |
| `IC-P23` | **ACTIVE** | — | — | 15 blobs réguliers `100644` sous `sxag/core`, aucun lien, aucun submodule |
| `IC-P24` | **ACTIVE** | — | — | Unicité sans inode : `id`, chemins et blobs distincts |
| `IC-P25` | **ACTIVE** | — | — | Le descripteur lie `version`, `manifest_digest`, `core_release_id` et `commit` |
| `IC-P26` | **ACTIVE** | — | — | Aucune immuabilité physique revendiquée ; réécriture d'historique détectable, non empêchée |

---

## 3. Blocs de remplacement, prêts à appliquer

Chaque bloc indique la section visée et son texte de remplacement intégral. Aucun autre passage n'est touché.

### 3.1 En-tête (ligne 3)

Remplacer le paragraphe de statut par :

> **Statut du contrat : `OWNER APPROVED — A1 APPLIED` (2026-12-10).** L'amendement A1 remplace la méthode D5 par image Btrfs par la méthode `D5-G` : contenu identifié par un commit Git, lecture par objets, aucun privilège local. `D5` reste `BLOCKED` tant qu'aucun commit ne contient les 15 composants sous `sxag/core/`. L'approbation du contrat n'ouvre aucun lot, ne fige aucun tuple et n'autorise aucune activation. Les conditions d'ouverture restent celles de §5.2.

### 3.2 §2.2, phrase d'inventaire observé

Remplacer : « L'inventaire observé est daté du 2026-12-08, dans `~/sandbox/ECC-SentinelX`. »

Par : « L'inventaire observé est daté du 2026-12-08 dans le Store historique `~/sandbox/ECC-SentinelX`. À partir de D5-G, la source opposable des 15 composants est le préfixe `sxag/core/` du dépôt SentinelX, à un commit identifié. »

### 3.3 §2.4.1, règle du membre `source`

Remplacer la cellule `source` par :

> Chemin relatif POSIX depuis `sxag/core/` : pas de chemin absolu, pas de `..`, pas de `\`, pas de `./` en tête, préfixe `sxag/core/` implicite. Aucune normalisation Unicode n'est exigée ni appliquée : la chaîne est comparée octet par octet à une ligne du tree du commit (§2.4.6). Écrire les chemins en NFC reste une recommandation de lisibilité, sans effet bloquant (§2.4.7).

### 3.4 §2.4.2, règle 1

> | 1 | **Compte et unicité.** Exactement 15 entrées, 15 `id` distincts, 15 `source` présentes dans le tree du commit sous `sxag/core/`, 15 blobs distincts (§2.4.6). Une entrée de moins, de plus, un `id` dupliqué, un `kind` hors liste, une `source` absente du tree ou un alias de chemin → `BLOCKED` |

### 3.5 §2.4.2, règle 5

> | 5 | **`sha256` individuel.** Calculé sur les octets exacts de l'objet Git `blob` désigné par `<commit>:sxag/core/<source>`, obtenus par `git cat-file blob` ou `git cat-file --batch` uniquement. Aucune normalisation de fin de ligne, aucun retrait de BOM, aucune normalisation Unicode, aucun nettoyage d'espaces : un BOM et un saut de ligne final font partie des octets empreintés. Le working tree, une extraction, une archive et une copie locale ne sont jamais lus. Une modification d'un octet sous `sxag/core/` produit un autre blob, donc une autre identité de release |

### 3.6 §2.4.4, étape 1

> | 1 | Recalculer chaque `sha256` sur les octets de l'objet `blob` désigné par `<commit>:sxag/core/<source>`, et comparer à `entry.sha256` | Commit non résoluble, chemin absent du tree, mode autre que `100644`, lien symbolique, submodule, blob manquant ou empreinte divergente → `BLOCKED` |

### 3.7 §2.4.5, contrôle de cohérence supplémentaire

Ajouter une ligne au tableau des six contrôles :

> | 7 | `commit` est présent dans le descripteur, se résout en un commit du dépôt désigné, et son tree contient les 15 `source` | `commit` absent, non résoluble, ou tree incomplet → `BLOCKED` |

Et ajouter après la règle de stabilité :

> `commit` n'entre pas dans la formule `core_release_id` : deux commits qui ne changent aucun octet sous `sxag/core/` partagent le même identifiant, et le descripteur consigne lequel a servi. Une `version` déjà publiée ne se réutilise jamais avec un `manifest_digest` différent.

### 3.8 §2.4.6 — texte intégral de remplacement

> #### 2.4.6 Unicité et identité des chemins sources
>
> `IC-P5` exige 15 sources résolubles. Cette exigence ne suffit pas : deux chemins peuvent désigner le même contenu, un lien peut contourner un comptage. L'identité se vérifie donc dans le tree du commit, pas dans une chaîne écrite ni dans un inode local.
>
> | # | Étape de vérification, dans cet ordre | Échec |
> |---|---|---|
> | 1 | Identifier le dépôt : `git rev-parse --show-toplevel` et URL du remote `origin`, consignées dans le descripteur. Le préfixe décrit est `sxag/core` | Dépôt différent de celui du descripteur → `BLOCKED` |
> | 2 | Rejeter une `source` qui n'est pas un chemin relatif POSIX, ou qui contient `..`, une barre oblique inverse ou `./`, ou qui commence par `/` | Forme interdite → `BLOCKED` |
> | 3 | Exiger que `sxag/core/<source>` soit une ligne du tree de `<commit>`, correspondance octet par octet, casse comprise | `source` absente du tree → `BLOCKED` |
> | 4 | Vérifier que chaque ligne correspondante est un `blob` en mode `100644`, et qu'aucun mode `120000`, `160000` ni `100755` n'existe sous `sxag/core` | Mode non conforme, lien ou submodule → `BLOCKED` |
> | 5 | Comparer les 15 `oid` de blob deux à deux ; deux entrées de contenu identique partagent le même `oid` et sont refusées | Deux `oid` égaux → `BLOCKED` |
> | 6 | Comparer les 15 `source` deux à deux, octet par octet, casse comprise | Égalité, ou égalité après repli de casse → `BLOCKED` |
> | 7 | Comparer les 15 `id` deux à deux, octet par octet, sans repli de casse | `id` dupliqué → `BLOCKED` |
>
> Le relevé — commit, 15 chemins, 15 `oid`, 15 couples `{source, sha256}` — est conservé avec le descripteur de release, hors manifeste. Un relevé absent, partiel ou non reproductible produit `BLOCKED`.
>
> Deux `id` distincts sur le même contenu ne sont jamais acceptés, même avec des `kind` différents : un composant compte une fois.
>
> `IC-P16` : 15 `id` distincts, 15 `source` distinctes et présentes sous `sxag/core/` dans le tree du commit, et 15 blobs distincts. Un doublon d'`id`, un alias de chemin, une source hors préfixe, un mode non conforme ou une preuve d'unicité incomplète produisent `BLOCKED`. Aucun identifiant et aucune source ne sont inventés par ce contrat.
>
> `IC-P24` : l'unicité et l'identité des composants sont établies dans les objets du commit, sans inode, sans `st_dev`, sans point de montage et sans chemin absolu. Un contrôle qui dépend de l'état local d'une machine n'est pas une preuve reproductible et produit `BLOCKED`.

### 3.9 §2.4.8 — texte intégral de remplacement

> #### 2.4.8 Stabilité des sources — contenu identifié par un commit Git
>
> Un digest calculé sur des octets qu'un acteur peut changer sans changer l'identité de la source ne prouve rien. `D5-G` remplace le snapshot de système de fichiers par l'objet Git.
>
> **1. Source : le commit.** `C` est l'identifiant complet produit par `git rev-parse --verify "<ref>^{commit}"`, dans le format d'objet natif du dépôt (`git rev-parse --show-object-format`). Aucune longueur de hash n'est codée en dur. `C` est consigné dans le descripteur de release.
>
> **2. Périmètre décrit.** `sxag/core` uniquement. Le manifeste, le descripteur, `sxag/evidence/` et les sept rapports sont hors de ce préfixe. Aucun champ du manifeste ne décrit son propre fichier.
>
> **3. Lecture.** Les octets d'un composant sont obtenus par `git cat-file blob "<C>:sxag/core/<source>"`, ou par `git cat-file --batch` pour une passe unique. Sont interdits comme source de calcul : le working tree, `git checkout`, une extraction, `git archive`, une copie locale, `cp`, et tout `git show` dont la sortie est filtrée ou transformée.
>
> **4. Aucune transformation.** Ni filtre `clean`/`smudge`, ni `ident`, ni `working-tree-encoding`, ni conversion de fin de ligne, ni normalisation Unicode. Les octets du blob sont l'autorité. Le fichier `.gitattributes` porte `sxag/core/** -text` et aucune règle `filter`, `ident` ou `working-tree-encoding` sous ce préfixe.
>
> **5. Contrôles du tree**, exécutés sur `C` :
> 1. `sxag/core` existe dans le tree.
> 2. `git ls-tree -r "$C" -- sxag/core` rend exactement 15 lignes, toutes en mode `100644 blob`.
> 3. Aucun mode `120000`, `160000` ni `100755` sous `sxag/core`.
> 4. `.gitmodules`, s'il existe, ne couvre aucun chemin sous `sxag/`.
> 5. Chaque `source` correspond à exactement une ligne du tree, octet par octet, casse comprise.
> 6. Les 15 `oid` de blob sont distincts.
> 7. Les 15 `id` sont distincts.
>
> **6. Intégrité.** `entry.sha256` est le SHA-256 des octets du blob. Le calcul ne demande aucun privilège, aucun montage et aucun service, et se refait sur toute machine disposant d'un clone complet.
>
> **7. Indisponibilité.** Si le commit n'existe pas, si le dépôt est un clone partiel sans les objets requis, ou si `git` est absent, le résultat est `BLOCKED`. Aucune extraction locale ne remplace les objets du commit.
>
> `IC-P22` : chaque `sha256` et chaque `manifest_digest` de §2.4 sont calculés uniquement depuis les objets du commit `C` désigné dans le descripteur de release. Le working tree, une extraction, une archive ou une copie locale ne sont jamais une source de calcul. Un commit non résoluble, un objet manquant, un clone partiel ou une lecture hors objets produit `BLOCKED`.
>
> `IC-P23` : les 15 composants sont des `blob` réguliers en mode `100644` sous `sxag/core/` dans le tree de `C`. Un lien symbolique (`120000`), un submodule (`160000`), un mode exécutable (`100755`), un `.gitmodules` couvrant le préfixe ou un fichier hors préfixe produit `BLOCKED`.

### 3.10 §2.4.9 — texte intégral de remplacement

> #### 2.4.9 Nature de la garantie
>
> Le manifeste décrit exactement les octets stockés dans les objets du commit `C`. Git adresse le contenu par son hash : changer un octet sous `sxag/core/` produit un autre blob, donc un autre tree, donc un autre commit, donc un autre `manifest_digest` et un autre `core_release_id`. Une modification du contenu produit toujours une nouvelle identité de release ; une release ne conserve jamais son identité après modification d'un composant.
>
> **Aucune immuabilité physique n'est revendiquée.** Un acteur qui peut réécrire l'historique du dépôt peut produire un commit différent. La protection est la détection : `C` est consigné hors du manifeste, dans le descripteur, la preuve datée et la future entrée de Registry, et un historique réécrit ne reproduit pas `C`. Cette limite est déclarée, jamais niée.
>
> La frontière de confiance administrateur — accès en écriture au dépôt distant ou à l'hébergeur — reste explicitement déclarée. Aucun mécanisme ordinaire ne la couvre. Toute précondition impossible à vérifier produit `BLOCKED`.
>
> `IC-P26` : ce contrat ne revendique aucune immuabilité physique du contenu. Une réécriture d'historique est détectable par comparaison de l'identifiant de commit consigné, jamais empêchée par le dépôt. Une affirmation d'immuabilité, ou une preuve présentée comme une garantie d'empêchement, produit `BLOCKED` en revue.

### 3.11 §2.4.10 — texte intégral de remplacement

Le résultat est `BLOCKED` si l'un de ces cas se produit :

1. `C` est absent, non résoluble, ambigu, ou ne désigne pas un commit.
2. Le dépôt courant n'est pas le dépôt attendu : racine ou URL de remote différente de celle du descripteur.
3. Un octet est lu hors des objets du commit : working tree, extraction, `git archive`, copie locale, sortie filtrée.
4. `sxag/core` est absent du tree de `C`.
5. Le nombre de blobs sous `sxag/core` n'est pas exactement 15.
6. Un mode n'est pas `100644`, ou un lien symbolique, un submodule, un mode `100755` ou un `.gitmodules` couvrant le préfixe est présent.
7. Une `source` ne correspond à aucune ligne du tree, ou correspond avec une casse différente.
8. Deux entrées partagent le même blob, le même `id` ou le même chemin.
9. Un `sha256` recalculé diffère des octets du blob, ou le blob est illisible.
10. Une règle `.gitattributes` applique `filter`, `ident` ou `working-tree-encoding` sous `sxag/core/**`, ou `text` n'y est pas désactivé.
11. Le manifeste n'est pas canonique au sens de §2.4.7 : ordre, sérialisation, encodage, membre supplémentaire, digest interne.
12. Le descripteur est incohérent : `core_release_id` non reconstruit, `version` invalide ou réutilisée avec un autre `manifest_digest`, `commit` absent.
13. Une précondition est impossible à vérifier : `git` absent, objet manquant, clone partiel, dépôt distant inaccessible.
14. Un acteur présente le commit comme une garantie d'empêchement d'écriture, ou présente une copie locale comme preuve d'intégrité.

Un verrou coopératif, un horodatage, un nom de branche, un tag seul, une copie locale, une somme de contrôle consignée sans recalcul et une égalité de hash Git présentée comme un SHA-256 ne suffisent jamais.

### 3.12 §7.3, règle 14

> | 14 | Tout composant cité par le run porte un `sha256` recalculé depuis les objets du commit de référence et concordant avec le manifeste ; identifiant sans empreinte, empreinte divergente, source absente du tree, commit non résoluble, ou manifeste non conforme à §2.4 (ordre, sérialisation JCS, encodage, digest externe) → `BLOCKED` |

### 3.13 §11, ligne 5

> | 5 | Inventaire des 15 composants (D5) avec `sha256` | Propriétaire | Lot 0 | Acceptation du Lot 0 ; démarrage du Lot 1 | 15 lignes `{id, kind, source, sha256}` conformes à §2.4, calculées depuis les objets d'un commit identifié, digest recalculé par un tiers distinct |

### 3.14 §12.2, ligne D5

> | D5 | Figer l'inventaire des 15 composants | Propriétaire | Lot 0 | Acceptation du Lot 0 ; démarrage du Lot 1 | 15 lignes `{id, kind, source, sha256}` conformes à §2.4, descripteur lié à un commit, digest recalculé par un tiers | `OPEN` — méthode `D5-G` (A1) ; `BLOCKED` tant qu'aucun commit ne contient les 15 composants |

### 3.15 §13, limite ajoutée

Ajouter un point :

> L'amendement A1 ne revendique aucune immuabilité physique et ne remplace pas une signature. Il remplace une contrainte d'administration par une contrainte de contenu : l'identité vient du commit, la preuve vient du recalcul. Un acteur qui peut réécrire l'historique reste hors de portée de ces contrôles ; seule la détection est garantie.

---

## 4. Autres simplifications comparées

Chaque ligne répond à un seul critère de la mission : dépendance à une machine, stockage extérieur inutile, service ou privilège évitable, configuration manuelle répétitive, chemin local.

| # | Exigence C8 | Problème | Alternative intégrée | Garantie conservée | Réduction | Décision |
|---|---|---|---|---|---|---|
| 1 | §2.4.8, `IC-P20`, `IC-P21` : snapshot Btrfs `ro`, copie de release, second snapshot | Privilège d'administration, périphérique de bouclage, image de 1 GiB sur `/mnt/ssd`, 16 étapes, impossible à rejouer sur un autre poste | `D5-G` : objets du commit, lecture `git cat-file` | Contenu figé, toute modification donne une nouvelle identité, recalcul par un tiers | **Oui** : plus de lecture seule au niveau du système de fichiers. Soumis au propriétaire (A1-1, A1-2) | Requise |
| 2 | §2.4.6 étapes 1, 3, 4 : racine absolue, `realpath`, confinement par préfixe | Chemin absolu propre à une machine, non reproductible | Préfixe relatif `sxag/core` + correspondance exacte avec le tree | Confinement : aucune source hors préfixe | Non | Incluse dans A1 |
| 3 | §2.4.6 étape 5, `IC-P16` : couples `(st_dev, st_ino)` | Les inodes changent à chaque clone : un tiers ne peut pas reproduire la preuve | 15 `oid` distincts + 15 chemins distincts + 15 `id` distincts | Unicité, un composant compte une fois, doublon refusé | Non : règle plus stricte et reproductible | Incluse dans A1 (A1-4) |
| 4 | `IC-P21` : résolution `openat2` avec `RESOLVE_BENEATH` | API Linux seulement, appel système par `ctypes`, non testable sur Windows (`INV-10`) | Résolution par tree Git, identique sur toutes les plateformes | Rejet des liens et des sorties de préfixe | Non pour le cas d'usage ; l'API disparaît avec la copie locale | Incluse dans A1 |
| 5 | §2.4.4 étape 5 : second calcul par un acteur distinct | Manuel, répétitif, non versionné | `sxag/tools/sxag-verify.py` versionné + clone neuf par le reviewer | Séparation producteur / reviewer (`IC-G3`) | Non | Lot 1 |
| 6 | §8.2 D2 : confinement du workspace, règles dans `.git/info/exclude` du dépôt parent | Configuration locale non versionnée, dépendante de `/home/anonymous` et d'un dépôt parent | Confinement porté par le préfixe `sxag/`, données hors arbre suivi (`~/.local/share/sxag`), contrôle `git status` sur liste blanche | Les huit points D2 restent vérifiés, capture du dépôt parent évitée autrement | **Oui** : la preuve ne dépend plus d'un fichier non versionné. D2 est une décision propriétaire | Requise (A1-3) |
| 7 | §2.2 : inventaire observé dans `~/sandbox/ECC-SentinelX` | Chemin local, hors dépôt, absent après un clone | Sources dans `sxag/core/`, Store sandbox archivé | Provenance conservée par `NOTICE.md` et l'historique | Non | Incluse dans A1 |
| 8 | Publication distante absente du contrat | Aucun remote nominal, aucune règle de release | GitHub SentinelX comme remote unique, tags de release, protections décrites (§4.1) | Traçabilité de la publication | Non | A1-6 |

### 4.1 Publication distante, protections décrites

Le dépôt GitHub SentinelX est le remote unique. Aucun push, aucune modification de paramètre GitHub, aucune protection revendiquée active.

| Élément | Règle proposée | Vérifiable depuis un clone ? |
|---|---|---|
| Branche par défaut | Aucun `push --force`, aucune suppression. Revue obligatoire. Contrôles de statut obligatoires | Non : se constate dans les paramètres GitHub |
| Tags de release `sxag-core-v<version>` | Création et suppression restreintes ; un tag publié ne se déplace pas | Partiellement : `git ls-remote --tags` montre les tags, pas les règles |
| Objet de release | Le descripteur `sxag/manifest/releases/<core_release_id>.json` est joint à la release, avec son digest | Oui, par recalcul |
| Workflows | Actions tierces épinglées par SHA de commit ; `permissions: contents: read` par défaut | Oui, dans les fichiers de workflow |
| Historique | Aucune réécriture sur la branche par défaut ; toute réécriture constatée rend la release `STALE` | Non : seule la comparaison du commit consigné détecte une réécriture |

Aucune de ces protections n'est active à ce jour, et aucune n'est présentée comme telle. Leur activation est une action propriétaire sur GitHub (A1-7).

---

## 5. Garanties préservées

| # | Garantie | Emplacement après A1 | Effet de A1 |
|---|---|---|---|
| 1 | Candidate 2, architecture à cinq composants | §2.1, §4.1, §4.2 | Aucun |
| 2 | Cadre d'applicabilité R2 | §7.2, §7.3, R8 Annexe C | Aucun |
| 3 | D3 / D4 et interprétation progressive | `IC-O11`, `IC-D6`, §12.2 | Aucun |
| 4 | D14, implémenteur désigné | §11 ligne 8, §12.2 | Aucun |
| 5 | C06 `BLOCKED` et méthode de référence | §7.4 | Aucun, texte intact |
| 6 | C09 obligatoire, `N/A` interdit | §7.3 règles 10 et 11, `INV-8` | Aucun |
| 7 | 15 identifiants et 5 `kind` approuvés | §2.2, §2.4.1, dossier §3 | Aucun : seuls les `sha256` restent à produire |
| 8 | 13 invariants, `IC-I4`, `IC-I5` | §4.3 | Aucun, texte intact |
| 9 | Indépendance des adapters | §2.3, §4.1, §4.2, §6 | Aucun |
| 10 | Autorisations par lot, `IC-X1` à `IC-X6` | §5.1, §5.2, §11 | Aucun |
| 11 | D2, huit points de confinement | §8.2 | Aucun dans A1 ; complément proposé en A1-3, non appliqué |
| 12 | Registry passif, `append-only` déclaratif, sans daemon | `INV-4`, §2.3, R8 §8.1 | Aucun |
| 13 | Aucune capacité `FULL`, aucun `N/A`, aucune revendication Windows | §7.3, §13 | Aucun |
| 14 | Recalcul indépendant avant acceptation | §2.4.4, `IC-P13`, `IC-G3` | Renforcé : le reviewer part d'un clone neuf |
| 15 | Ordre des lots et jalons | §5.1, §5.2, §12.2 | Aucun |

A1 supprime une contrainte d'exploitation, pas une garantie de contenu : les 15 composants restent identifiés, comptés, uniques, empreintés, recalculés et liés à une version de release.

---

## 6. Écarts soumis au propriétaire

| # | Écart | Pourquoi il exige une décision | Si refusé |
|---|---|---|---|
| A1-1 | Remplacer la méthode D5 S1 (image Btrfs) par `D5-G` (commit Git) | Change la méthode approuvée le 2026-12-10 et retire l'exigence de snapshot `ro` attaché à l'objet | D5 reste `BLOCKED` et Lot 0 reste non acceptable |
| A1-2 | Retirer `IC-P20` et `IC-P21` du corps actif du contrat | Ces clauses portent une garantie de lecture seule au niveau du système de fichiers ; sa suppression est une réduction de garantie déclarée | Aucun amendement applicable : la méthode Git ne satisfait pas `IC-P21` |
| A1-3 | Compléter D2 par un confinement porté par le dépôt | D2 est une décision propriétaire ; la preuve actuelle dépend d'un fichier non versionné du dépôt parent | D2 reste inchangée, avec son risque résiduel déclaré |
| A1-4 | Remplacer `(st_dev, st_ino)` par l'identité des blobs | Change `IC-P16` et §2.4.6 ; la règle devient plus stricte et reproductible | La preuve d'unicité reste non reproductible par un tiers |
| A1-5 | Statut de `IC-I4` : « signature » des 13 invariants | Question ouverte depuis l'enregistrement des décisions : approbation écrite suffisante, ou signature cryptographique exigée | Sans réponse, l'acceptation du Lot 0 reste non prononçable |
| A1-6 | Accepter le risque de réécriture d'historique | Aucune protection de dépôt distant n'est active ni vérifiable depuis un clone | La détection reste la seule garantie ; à déclarer comme telle |
| A1-7 | Activer les protections GitHub (branche, tags, workflows) | Action sur un service distant, hors dépôt, non réalisable sans le propriétaire | Publication sans protection ; le descripteur reste vérifiable, l'historique non protégé |
| A1-8 | Autoriser la production de D5 avant le Lot 1 | D5 exige un outil de digest, et `IC-D5` exige D14 avant tout script de digest. Soit le script est autorisé sous D14 pendant le Lot 0, soit une commande ad hoc est consignée mot pour mot dans la preuve | D5 reste bloquée par une dépendance circulaire |

Aucune de ces décisions n'est prise ici. Aucune n'est présentée comme acquise.

---

## 7. Conditions permettant de poursuivre le Lot 0

| # | Condition | Acteur | Preuve | Bloque |
|---|---|---|---|---|
| 1 | Approuver A1 et ses écarts A1-1 à A1-8 | Propriétaire | Décision datée et limitée à A1 | Toute application |
| 2 | Valider D2, huit points, selon §8.2 | Propriétaire | Preuve datée | La copie des composants |
| 3 | Copier les 15 composants vers `sxag/core/`, avec leurs octets exacts, `git add` fichier par fichier | Implémenteur désigné (D14) | `git status` sur liste blanche ; 15 fichiers | L'existence du commit |
| 4 | Committer et publier le commit `C` | Acteur autorisé à committer, hors agent | `git rev-parse HEAD` | D5-G |
| 5 | Produire le manifeste, `manifest_digest`, `core_release_id` et le descripteur depuis `C` | Implémenteur (D14) ou commande ad hoc consignée | Fichiers + `sha256sum` des fichiers produits | L'inventaire |
| 6 | Recalculer indépendamment depuis un clone neuf | Copilot, acteur distinct | Rapport daté, identique ou écart | L'acceptation du Lot 0 |
| 7 | Trancher A1-5, signature des 13 invariants | Propriétaire | Décision datée | L'acceptation du Lot 0 |
| 8 | Trancher D14 : rôle, périmètre de fichiers, dates | Propriétaire | Décision datée | Étapes 3 et 5 |
| 9 | Autoriser le Lot 1, périmètre et dates | Propriétaire | Décision datée, limitée | Démarrage du Lot 1 |

Tant que les étapes 1 à 6 ne sont pas faites, D5 reste `BLOCKED` et le Lot 0 reste non acceptable. Aucune de ces étapes n'exige `sudo`, un montage, une image disque, un second dépôt ou une configuration locale.

---

## 8. Effet sur les statuts

| Élément | Statut actuel | Après approbation de A1 |
|---|---|---|
| Contrat C8 | `OWNER APPROVED — WITH D5 RESERVATION` | `OWNER APPROVED — A1 APPLIED` |
| Méthode D5 | S1 (Btrfs), `BLOCKED`, `NOT EXECUTED` | `D5-G` (commit Git), `BLOCKED` jusqu'à l'existence du commit `C` |
| D5 | `BLOCKED` | `BLOCKED` puis `OPEN` dès que `C` existe |
| Lot 0 | Non acceptable | Non acceptable jusqu'aux étapes 1 à 7 du §7 |
| `IC-P20`, `IC-P21` | Actives | `SUPERSEDED`, conservées pour la traçabilité |
| `IC-P22` à `IC-P26` | Inexistantes | Actives |
| 15 identifiants, 5 `kind` | `OWNER APPROVED` | Inchangés |
| 13 invariants | Approuvés un par un, `IC-I4` ouvert | Inchangés |
| Candidate 2, R2, D3/D4, D14, C06, C09 | Inchangés | Inchangés |

---

## 9. Preuves de préparation

| # | Contrôle | Commande | Résultat observé |
|---|---|---|---|
| 1 | Racine et HEAD | `git rev-parse --show-toplevel` ; `git rev-parse HEAD` | `/home/anonymous/sentinelX` ; `b763ca1c1816…` |
| 2 | Format d'objet | `git rev-parse --show-object-format` | `sha1` |
| 3 | Absence de `.gitattributes` | `cat .gitattributes` | fichier absent |
| 4 | Lecture par objet | `git cat-file blob HEAD:README.md \| sha256sum` | `041d1cd2…cbc4b`, identique à `sha256sum README.md` |
| 5 | Forme du tree | `git ls-tree -r HEAD -- README.md` | `100644 blob 16d8b0d9…\tREADME.md` |
| 6 | Modes présents dans HEAD | `git ls-tree -r HEAD \| awk '{print $1}' \| sort \| uniq -c` | 269 lignes, toutes `100644` |
| 7 | État Git préservé | `git status --porcelain \| wc -l` | 19 entrées, identiques à l'état d'entrée |
| 8 | Contrat C8 non modifié | `sha256sum ECC-IMPLEMENTATION-CONTRACT-C8.md` | `d51286c4…0ad02` |

Le répertoire `agent-exchange/ecc-core-editor-adapters/` est actuellement non suivi par Git (`??` dans `git status`). Conséquence directe : aucun commit ne contient les 15 composants, donc `D5-G` n'est pas exécutable aujourd'hui. C'est la seule raison pour laquelle D5 reste `BLOCKED`, et elle se lève par un commit, pas par un privilège.

---

## 10. Limites de cet amendement

1. A1 n'est ni approuvé, ni appliqué, ni revu par un tiers. Statut `PREPARED — NOT APPLIED`.
2. Aucun commit, aucun push, aucun tag n'a été créé. Aucun paramètre GitHub n'a été consulté ni modifié.
3. La capacité Copilot à exécuter le recalcul dans ce dépôt est `NOT TESTED`.
4. Aucune valeur `sha256` des 15 composants n'est produite ici : elles exigent le commit `C`.
5. A1 ne modifie ni R8, ni R8 §6, ni le code NetLab, ni les sept rapports, ni les contrats C1 à C7.
6. A1 ne supprime pas la frontière de confiance administrateur : elle reste déclarée en §2.7 et `IC-P26`.
7. A1 ne rend pas le Lot 0 acceptable : il rend D5 exécutable sans privilège, sous réserve des décisions du §6.

---

## 11. Enregistrement de l'application (2026-12-10)

**Décision propriétaire :** les huit arbitrages A1-1 à A1-8 sont approuvés. A1 devient un amendement approuvé du contrat C8. Aucun C9 n'est créé ; C8 reste le document de base et porte la mention `OWNER APPROVED — A1 APPLIED`.

### 11.1 Portée exacte des huit arbitrages enregistrés

| Réf. | Arbitrage | Portée enregistrée |
|---|---|---|
| A1-1 | Méthode D5 remplacée | `D5-G` : contenu identifié par un commit Git, octets lus par `git cat-file`, aucun privilège, aucun montage, aucun service |
| A1-2 | `IC-P20` et `IC-P21` retirées du corps actif | Statut `SUPERSEDED BY IC-P22` / `SUPERSEDED BY IC-P23` ; texte conservé pour la traçabilité, aucune obligation active |
| A1-3 | Confinement D2 complété par le préfixe `sxag/` | D2 reste `OWNER ACCEPTED WITH RESERVATION` ; le risque résiduel du dépôt parent reste déclaré |
| A1-4 | Identité par blobs, pas par inodes | `IC-P16` et `§2.4.6` : 15 `oid` distincts, 15 `source` distinctes, 15 `id` distincts ; aucun `st_dev`, `st_ino`, ni chemin absolu |
| A1-5 | Statut de `IC-I4` | L'approbation écrite individuelle suffit ; aucune signature cryptographique n'est exigée, aucune n'est inventée |
| A1-6 | Risque de réécriture d'historique accepté | Détection par l'identifiant de commit consigné ; aucune immuabilité physique revendiquée (`IC-P26`) |
| A1-7 | Protections GitHub | Décrites seulement ; aucune n'est active, aucune n'est présentée comme active |
| A1-8 | Production de D5 avant le Lot 1 | La commande ad hoc est consignée mot pour mot dans la preuve ; aucun script de digest n'est créé avant l'autorisation du Lot 1 |

### 11.2 Blocs appliqués au contrat C8

| Bloc | Section visée | Appliqué |
|---|---|---|
| 3.1 | En-tête, statut | Oui |
| 3.2 | §2.2, phrase d'inventaire observé | Oui |
| 3.3 | §2.4.1, règle du membre `source` | Oui |
| 3.4 | §2.4.2, règle 1 | Oui |
| 3.5 | §2.4.2, règle 5 | Oui |
| 3.6 | §2.4.4, étape 1 | Oui |
| 3.7 | §2.4.5, contrôle 7 et paragraphe `commit` | Oui |
| 3.8 | §2.4.6, texte intégral | Oui |
| 3.9 | §2.4.8, texte intégral | Oui |
| 3.10 | §2.4.9, texte intégral | Oui |
| 3.11 | §2.4.10, liste intégrale | Oui |
| 3.12 | §7.3, règle 14 | Oui |
| 3.13 | §11, ligne 5 | Oui |
| 3.14 | §12.2, ligne D5 | Oui |
| 3.15 | §13, limite ajoutée | Oui, point 21 |

Trois éditions de cohérence ont été nécessaires, en plus des quinze blocs, parce que le texte amendé les rendait fausses : le compte des clauses au §1.5 (97 identifiants, 94 actives, 3 remplacées), les deux lignes de statut de C8 au §12.1 et à l'Annexe A, et la phrase de la déclaration finale qui déclarait encore le contrat non approuvé. Le registre §2.4.11 a été réécrit pour porter les huit clauses. Aucune autre section n'a été modifiée.

### 11.3 Ce qui reste inchangé dans C8

Les sections §1.1 à §1.12, §2.1, §2.3, §2.4.1 à §2.4.3 (sauf la règle `source`), §2.4.7, §3 à §6, §7.1, §7.2, §7.4, §7.5, §8 à §10, §12.1 (sauf la ligne de statut de C8), §12.3 à §12.7, les Annexes A à C et la Déclaration finale restent inchangées. Les points 16 à 20 du §13 décrivent la méthode S1 remplacée : ils sont conservés comme trace historique de C8, et ne portent plus d'obligation.

### 11.4 Effet immédiat

| Élément | Avant A1 | Après A1 |
|---|---|---|
| Contrat C8 | `OWNER APPROVED — WITH D5 RESERVATION` | `OWNER APPROVED — A1 APPLIED` |
| Méthode D5 | S1, image Btrfs, 16 étapes, administrateur | `D5-G`, commit Git, 8 étapes, aucun privilège |
| D5 | `BLOCKED` par absence de snapshot | `BLOCKED` tant qu'aucun commit ne contient `sxag/core/` |
| `IC-P20`, `IC-P21` | Actives | `SUPERSEDED`, conservées |
| `IC-P22` à `IC-P26` | Inexistantes | Actives |
| Lot 0 | Non acceptable | Non acceptable : D5-G n'est pas exécutée |
| `IC-I4` | Ouverte | Approbation écrite suffisante, sans signature cryptographique |
| 15 `id` et 5 `kind` | `OWNER APPROVED` | Inchangés |

Aucune valeur `sha256` n'est produite par l'application elle-même : elle exige le commit `C`. Aucun manifeste de release n'est figé, aucun descripteur n'est publié, aucune capacité `FULL` n'est revendiquée.


*Amendement A1 au contrat C8. Statut : `APPROVED — APPLIED` (2026-12-10). Cible : C8 `d51286c4…0ad02`, HEAD `b763ca1c…`. D5 : `BLOCKED` tant qu'aucun commit ne contient `sxag/core/`. Aucune capacité `FULL` revendiquée. Aucune immuabilité physique revendiquée.*
