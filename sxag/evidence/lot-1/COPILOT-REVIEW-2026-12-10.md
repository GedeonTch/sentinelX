# SXAG — Revue indépendante du Lot 1

Date : 2026-12-10  
Reviewer : Copilot, rôle 4 (D14)  
Périmètre : Core Component Store — livrables non commités de l'arbre de travail  
Verdict technique : **PASS**

Ce verdict vérifie les contrôles du Lot 1 et ne constitue ni une acceptation propriétaire du lot, ni une autorisation d'implémentation ultérieure.

## 1. Référence et méthode

Commit `C` : `7247806046692b281eee58b774d68d6b38f89d0b`  
Tree racine : `041484d7283231846bf3134eb7fe6d4fe24ed69a`  
Sous-arbre `sxag/core` : `4ba293388054fed633418e787cc7ef233f34ee8e`  
Branche du dépôt de travail : `a4-arena`; HEAD = `C`.

Le dépôt de travail contenait les livrables Lot 1 non commités, ainsi que d'autres modifications préexistantes hors périmètre. Avant tout calcul, les SHA-256 des fichiers d'entrée du Lot 1 ont été consignés ci-dessous. Un clone distinct sans hardlinks a été créé depuis le dépôt local, puis vérifié en checkout détaché à `C` :

```text
git clone --no-hardlinks --no-checkout /home/anonymous/sentinelX /tmp/sxag-lot1-review-XXXXXX/repo
git -C /tmp/sxag-lot1-review-XXXXXX/repo checkout --detach 7247806046692b281eee58b774d68d6b38f89d0b
```

Avant la copie des livrables non commités dans ce clone :

```text
HEAD       7247806046692b281eee58b774d68d6b38f89d0b
TREE       041484d7283231846bf3134eb7fe6d4fe24ed69a
CORE_TREE  4ba293388054fed633418e787cc7ef233f34ee8e
git status --porcelain=v1 | wc -l   0
```

Les seuls fichiers ajoutés au clone pour les essais étaient les copies des livrables non commités, après consignation de leurs empreintes. Le commit `C` est local : `git branch -r --contains C` ne retourne aucune branche distante et `git rev-list --left-right --count origin/a4-arena...C` retourne `0 25`. Le recalcul ci-dessous porte bien sur les objets Git de `C`, mais le clone propre a été créé depuis le dépôt local, pas depuis GitHub.

## 2. Manifeste et 15 composants

Le manifeste final `sxag/manifest/core-manifest.v1.json` fait 2 476 octets et est octet-identique au manifeste candidat. Sa structure est conforme, ses entrées sont classées par `id`, et la sérialisation canonique UTF-8 correspond octet par octet au résultat JCS pour ce manifeste (clés et valeurs ASCII, sans valeur numérique).

Digest agrégé recalculé : **`155b30c1ea70454bdfbee046308119f021b30e365f808d2896bec60fd2696d26`**.

Les 15 sources du tree correspondent exactement aux 15 chemins du manifeste. Chaque hash ci-dessous a été recalculé sur les octets de `git cat-file blob C:sxag/core/<source>` et concorde avec le manifeste :

| Source | Octets | SHA-256 recalculé |
|---|---:|---|
| `agents/build-error-resolver.md` | 9 313 | `fdc7b2aea7012bef43f9ccb83e6a6b5b61b4a5eb3b67ec1855e56b268168ebfc` |
| `agents/code-reviewer.md` | 17 211 | `3053a3d12cdd5b6b42bc919501702f022a75212443c00a60682c7498a16f1ea3` |
| `agents/python-reviewer.md` | 11 585 | `34a1b97812e67e050b38c34e2294d1b44583d87d0e6e6fda3055d465822c5e2c` |
| `agents/security-reviewer.md` | 9 245 | `b3fda7ea5559d0711fd5a3db443aa4442f04a8f0e9a2563df3a205cfac0d86c7` |
| `SENTINELX-COMPLIANCE.md` | 5 073 | `dcc1d704ece1af3292f7586e06376fa032b870ddb043914a93113d20e8db83c0` |
| `LICENSE` | 1 071 | `326146379f01bb137c0a5d3c54770c1aa31076705c8b88a7f6b26a460f6221b2` |
| `NOTICE.md` | 5 104 | `86be514fb25ddee1ffcc995bcf0cdaa312d416400daaab4424d3eec36df539b6` |
| `README.md` | 8 532 | `016dfe93923401c6a2c4ab99201b60b3a1ccd91609177840c708a2e05d03fe63` |
| `rules/python-sentinelx.md` | 8 199 | `b2ac5c6c76a0e213a7ee20a3895d9154c1822e1443fcfb34f47a570cc04a3f5e` |
| `skills/security-review/SKILL.md` | 11 733 | `1c875c2a17176afa0396211300a6c48a14707884d0c4c18dfd6bfdc54803afd5` |
| `skills/tdd-workflow/SKILL.md` | 13 159 | `92bbfa0b232b06829da873b837fa7411dd3f73b7835322604bed80cea35f4e75` |
| `skills/verification-loop/SKILL.md` | 10 711 | `0be0ed2cbb0bb1af49435ca4f58ea1a0ce3d629ab415739f50b1e8fee35c60e3` |
| `templates/LOT-PLAN-TEMPLATE.md` | 10 256 | `9cfc307f35316706ea7489d8829729f3d92f8613d77ab714eb008be917aaafcc` |
| `templates/REVIEW-REPORT-TEMPLATE.md` | 4 668 | `334bc70546e96b18ab635c52bdeac17d1c006e5ddb1baef4e7f11d6d680c5ba4` |
| `templates/VERIFICATION-REPORT-TEMPLATE.md` | 4 975 | `44403e2c6b6c8487284330705d5004340a1cd5bc6f247ea7d3d2afdd0fee7e5e` |

Tree controls: 15 lignes; modes `100644`; 15 blobs distincts; 15 IDs, sources et SHA-256 distincts; aucun lien symbolique ni submodule. `.gitattributes` contient `sxag/core/** -text`.

## 3. Descripteur de release — 13 membres exacts

Le fichier existe sous le nom `core-0.1.0-155b30c1ea70454bdfbee046308119f021b30e365f808d2896bec60fd2696d26.json`, SHA-256 **`98c9e0b6501ed99eb594bc66f749a4a8335afd29d630d4fce03441f18a92c792`**. Les clés de premier niveau sont exactement celles attendues, sans membre manquant ni supplémentaire :

| Membre | Vérification |
|---|---|
| `descriptor_version` | chaîne `"1"` — PASS |
| `core_release_id` | `core:0.1.0:155b30c1ea70454bdfbee046308119f021b30e365f808d2896bec60fd2696d26`; formule reconstruite — PASS |
| `version` | `"0.1.0"`; non vide, non composée d'espaces, ASCII imprimable, sans `:` — PASS |
| `manifest_digest` | correspond au digest recalculé — PASS |
| `manifest` | chemin présent; 2 476 octets; version `"1"`; 15 entrées; SHA-256 égal au digest publié — PASS |
| `entry_count` | entier `15` — PASS |
| `commit` | `C` résolu; son tree contient les 15 sources — PASS |
| `root_tree` | `041484d7283231846bf3134eb7fe6d4fe24ed69a` — PASS |
| `core_subtree` | `4ba293388054fed633418e787cc7ef233f34ee8e` — PASS |
| `repository` | racine, remote, branche, format `sha1` et préfixe `sxag/core` cohérents avec le dépôt de travail — PASS |
| `integrity` | 15 fichiers/modes/blobs/IDs/sources/digests; `working_tree_used: false`; cohérent avec les objets recalculés — PASS |
| `provenance` | objet présent avec producteur, reviewer, propriétaire, attribution de version, autorisation référencée et date — PASS |
| `publication` | `NOT PUBLISHED`, `push: NONE`, aucun tag/asset, protections non actives — PASS |

La valeur de `core_release_id` conserve les deux `:`; seuls les `:` du nom de fichier sont remplacés par des `-`.

## 4. Rejeu B1–B4

Commandes exécutées depuis le clone, après copie des livrables non commités :

```sh
python3 sxag/tools/core_manifest.py release-id --commit 7247806046692b281eee58b774d68d6b38f89d0b --version 0.1.0
python3 sxag/tools/core_manifest.py release-id --commit 7247806 --version 0.1.0
python3 sxag/tools/core_manifest.py verify --commit 7247806
python3 sxag/tools/core_manifest.py inventory --commit 7247806
git diff --name-only 7247806 -- sxag/core
python3 -m pytest tests/test_sxag_core_manifest.py -q
```

- **B1 — PASS :** les deux processus ont produit exactement `core:0.1.0:155b30c1ea70454bdfbee046308119f021b30e365f808d2896bec60fd2696d26`.
- **B2 — PASS :** `verify` rapporte 15 entrées, mode `100644`, 15 blobs distincts, le digest attendu et `RESULT PASS`. `inventory` rapporte les mêmes 15 chemins, tailles et SHA-256.
- **B3 — PASS :** `git diff --name-only C -- sxag/core` est vide; compte `0`.
- **B4 — PASS pour le consommateur simulé :** `ConsumerView.write_component("README.md", b"x")` lève `ReadOnlyViolation`. Le SHA-256 de `sxag/core/README.md` avant et après est inchangé : `016dfe93923401c6a2c4ab99201b60b3a1ccd91609177840c708a2e05d03fe63`.
- **Tests — PASS :** `17 passed in 0.62s`.

Après les essais, le clone n'avait aucun diff ni statut de modification sous `sxag/core/`.

## 5. Nommage portable et état réel du Core

Le nom du descripteur fait 80 octets, respecte `[A-Za-z0-9][A-Za-z0-9._-]*.json`, ne contient aucun caractère interdit Windows, espace ou point final, et n'est pas un nom réservé. Les 15 sources sont des chemins POSIX relatifs sans `..`, `\` ni `./` initial. Le test local de portabilité passe.

**Windows runtime : `NOT TESTED`.** Les règles et tests locaux ne sont pas une exécution réelle sur Windows.

Vérification complémentaire de l'arbre de travail actuel : 15 fichiers réguliers, 15 SHA-256 égaux au manifeste, 15 inodes distincts, aucun lien symbolique détecté; `git status --porcelain -- sxag/core` et `git diff C -- sxag/core` sont vides.

**Limite B4 :** la protection démontrée est une garde logique Python pour l'interface simulée, pas une permission du système de fichiers ni une barrière contre un autre processus, un accès direct ou du code contournant l'API. Elle détecte/refuse le chemin testé; elle ne rend pas les objets physiquement immuables. Ne pas la présenter comme une isolation ou une garantie système.

## 6. Écarts et limites

- Écart documentaire non bloquant pour les contrôles B1–B4 : `sxag/manifest/PUBLICATION-CONDITIONS.md` §1 indique encore HEAD `b763ca1c...`, alors que `C` courant est son descendant `7247806...`. Son §5, étape 4, parle de champs `author` et `reviewer` au niveau du descripteur, alors que le descripteur conforme utilise l'objet `provenance` parmi ses 13 membres. À harmoniser avant publication.
- Le recalcul a été effectué dans un clone propre distinct, mais créé depuis le dépôt local car `C` n'est pas dans les refs distantes suivies; l'absence de publication est conforme au descripteur. Aucune protection GitHub distante n'a été vérifiée.
- Aucun run Windows, aucune publication, aucun tag et aucune protection GitHub active n'ont été vérifiés ou revendiqués.
- Le contrôle B4 ne teste pas l'impossibilité d'écriture par des acteurs hors de `ConsumerView`.
- La suite générale du dépôt n'a pas été exécutée; seule la suite ciblée des 17 tests l'a été.

## 7. SHA-256 des entrées de revue

Empreintes consignées avant les calculs/rejeux :

| Fichier reçu/consulté | SHA-256 |
|---|---|
| `sxag/tools/core_manifest.py` | `b71dee26ab5bbe9a7bb0d0df3a50dd1bc877dcdcd0a2914ba514f27ebcfec2d0` |
| `sxag/manifest/core-manifest.v1.json` | `155b30c1ea70454bdfbee046308119f021b30e365f808d2896bec60fd2696d26` |
| `sxag/manifest/core-manifest.v1.candidate.json` | `155b30c1ea70454bdfbee046308119f021b30e365f808d2896bec60fd2696d26` |
| `sxag/manifest/d5-g-release-evidence.v1.json` | `3db162e1ab4224bb6d24de7d950bd74041ce8242bf71a550e08e5d0c5f569b13` |
| `sxag/manifest/releases/core-0.1.0-155b30c1ea70454bdfbee046308119f021b30e365f808d2896bec60fd2696d26.json` | `98c9e0b6501ed99eb594bc66f749a4a8335afd29d630d4fce03441f18a92c792` |
| `sxag/manifest/CANDIDATE.md` | `56770ce9203635e31d468c5655f680f897110c11f9a6f2e59156a766e94ffe8a` |
| `sxag/manifest/PUBLICATION-CONDITIONS.md` | `66bf730fc65582bddda4a0f9ef25eb7e222a8cb9e69532286962da8d94546374` |
| `sxag/evidence/lot-1/core-inventory.v1.json` | `2f82625a10450bc4802ed5180373009cb84833a1182aba63bcc95c4c3171079e` |
| `sxag/evidence/lot-1/LOT-1-EVIDENCE-2026-12-10.md` | `bcbb9e673bf84652f2f3bf226a93f816176481ec8212e8b7b0ec660dc4f7f8ea` |
| `sxag/evidence/lot-1/LOT-1-REPORT-2026-12-10.md` | `55da0c14be550b667cabd864a2b90313e6bcf8cef66b74e7a1f223eda25ace7b` |
| `sxag/evidence/lot-1/COPILOT-REVIEW-MISSION-2026-12-10.md` | `5b2ac58e3bf5046cc5f1bbf2fbd36d25f54f2726ce2e0ec8d6cba1b657f1f58d` |
| `tests/test_sxag_core_manifest.py` | `e64e5f608c46bb9953b2b300e50cf6a7898ac185e33d4e420e61394d4a3758e6` |
| `agent-exchange/ecc-core-editor-adapters/ECC-IMPLEMENTATION-CONTRACT-C8.md` (référence) | `a7f9e07f2943f61497de7c4b7bcf9a6e617993fb096e8ac1459c8c32e0e36639` |

## 8. Confirmation de lecture seule

Aucun outil, test, manifeste, descripteur ou fichier de `sxag/core/` n'a été modifié. Aucun commit, tag ou push n'a été créé. Le seul fichier créé par cette revue est le présent rapport autorisé.

Modèle : **Auto**; le modèle concret est sélectionné dynamiquement et n'est pas exposé.
