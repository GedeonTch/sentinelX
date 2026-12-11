# D5-G — preuve de preparation du Lot 0 (2026-12-10)

**Statut : `D5 = BLOCKED`.** Les 15 composants sont presents et leurs empreintes sont mesurees. Aucun commit ne contient `sxag/core/`, donc l'etape 2 de `D5-G` echoue. Aucun manifeste de release, aucun descripteur, aucun `core_release_id` n'existe.

## 1. Environnement mesure

| Element | Valeur |
|---|---|
| Racine Git | `/home/anonymous/sentinelX` |
| Remote `origin` | `https://github.com/GedeonTch/sentinelX.git` |
| Branche | `a4-arena` |
| HEAD | `b763ca1c18160b76ea0683a1e88cfdf45eb1734a` |
| Format d'objet | `sha1` |
| `.gitattributes` | cree par cette mission : une ligne, `sxag/core/** -text` |
| Arbre Git temporaire de controle | `/tmp/sxag-tree-check` (depot jetable, hors depot SentinelX) |
| Tree racine du controle | `3b53551f1ff6b8ed9ef4e961fd7853c79ae5b82e` |
| Tree du sous-arbre `sxag/core` | `4ba293388054fed633418e787cc7ef233f34ee8e` |

Le depot temporaire a ete cree par `git init` dans `/tmp`, alimente par `tar` depuis `sxag/core`, puis `git add sxag/core` et `git write-tree`. Il ne partage aucun objet avec le depot SentinelX : les identifiants de blob ci-dessous sont donc calcules independamment.

## 2. Les 15 composants

| # | `id` | `kind` | `source` (relatif a `sxag/core/`) | Octets | `oid` du blob |
|---|---|---|---|---|---|
| 1 | `sx-agent-build-error-resolver` | `agent` | `agents/build-error-resolver.md` | 9313 | `be658b1a085680c1e4032e199930bbace7912dbd` |
| 2 | `sx-agent-code-reviewer` | `agent` | `agents/code-reviewer.md` | 17211 | `2287ca87eebb70eec6b0ac4928fa62805d296147` |
| 3 | `sx-agent-python-reviewer` | `agent` | `agents/python-reviewer.md` | 11585 | `497de2043f4dcbaa1c005c0b5201cea4fb46b470` |
| 4 | `sx-agent-security-reviewer` | `agent` | `agents/security-reviewer.md` | 9245 | `a79722e1788857f57b3475724a16ca8dbfd549c8` |
| 5 | `sx-doc-compliance` | `root-document` | `SENTINELX-COMPLIANCE.md` | 5073 | `24261ae95be810dbf9d616366a51f3a9195d8f25` |
| 6 | `sx-doc-license` | `root-document` | `LICENSE` | 1071 | `b832b6f642312312367c07688dc7426db40a82ed` |
| 7 | `sx-doc-notice` | `root-document` | `NOTICE.md` | 5104 | `fab4f5c64f8e8112007b86d3576fcdb0c6083829` |
| 8 | `sx-doc-readme` | `root-document` | `README.md` | 8532 | `70a610f2ea82c56a250ce7733de4322768a33656` |
| 9 | `sx-rule-python-sentinelx` | `rule` | `rules/python-sentinelx.md` | 8199 | `a32c001f46169190c759b6973852941d59f9b333` |
| 10 | `sx-skill-security-review` | `skill` | `skills/security-review/SKILL.md` | 11733 | `82cbf79314e4fe4a3ec2cbbfd66bd7e38587d0c4` |
| 11 | `sx-skill-tdd-workflow` | `skill` | `skills/tdd-workflow/SKILL.md` | 13159 | `d95bb863f49d2b705c6c1b3f1fa3b4217cf076c0` |
| 12 | `sx-skill-verification-loop` | `skill` | `skills/verification-loop/SKILL.md` | 10711 | `e196ca26f264d505113b18d949c7ee05937f137b` |
| 13 | `sx-template-lot-plan` | `template` | `templates/LOT-PLAN-TEMPLATE.md` | 10256 | `abf4fded1a0bd6bba1a4cab33175c8360df85aed` |
| 14 | `sx-template-review-report` | `template` | `templates/REVIEW-REPORT-TEMPLATE.md` | 4668 | `20c66486c5610df7409061e81fc2bdacd1cf4b5a` |
| 15 | `sx-template-verification-report` | `template` | `templates/VERIFICATION-REPORT-TEMPLATE.md` | 4975 | `4b89c8ecfe7ed830cfd652c5502a0d0ea7dd8a9d` |

## 3. Empreintes SHA-256

| 1 | `agents/build-error-resolver.md` | `fdc7b2aea7012bef43f9ccb83e6a6b5b61b4a5eb3b67ec1855e56b268168ebfc` |
| 2 | `agents/code-reviewer.md` | `3053a3d12cdd5b6b42bc919501702f022a75212443c00a60682c7498a16f1ea3` |
| 3 | `agents/python-reviewer.md` | `34a1b97812e67e050b38c34e2294d1b44583d87d0e6e6fda3055d465822c5e2c` |
| 4 | `agents/security-reviewer.md` | `b3fda7ea5559d0711fd5a3db443aa4442f04a8f0e9a2563df3a205cfac0d86c7` |
| 5 | `SENTINELX-COMPLIANCE.md` | `dcc1d704ece1af3292f7586e06376fa032b870ddb043914a93113d20e8db83c0` |
| 6 | `LICENSE` | `326146379f01bb137c0a5d3c54770c1aa31076705c8b88a7f6b26a460f6221b2` |
| 7 | `NOTICE.md` | `86be514fb25ddee1ffcc995bcf0cdaa312d416400daaab4424d3eec36df539b6` |
| 8 | `README.md` | `016dfe93923401c6a2c4ab99201b60b3a1ccd91609177840c708a2e05d03fe63` |
| 9 | `rules/python-sentinelx.md` | `b2ac5c6c76a0e213a7ee20a3895d9154c1822e1443fcfb34f47a570cc04a3f5e` |
| 10 | `skills/security-review/SKILL.md` | `1c875c2a17176afa0396211300a6c48a14707884d0c4c18dfd6bfdc54803afd5` |
| 11 | `skills/tdd-workflow/SKILL.md` | `92bbfa0b232b06829da873b837fa7411dd3f73b7835322604bed80cea35f4e75` |
| 12 | `skills/verification-loop/SKILL.md` | `0be0ed2cbb0bb1af49435ca4f58ea1a0ce3d629ab415739f50b1e8fee35c60e3` |
| 13 | `templates/LOT-PLAN-TEMPLATE.md` | `9cfc307f35316706ea7489d8829729f3d92f8613d77ab714eb008be917aaafcc` |
| 14 | `templates/REVIEW-REPORT-TEMPLATE.md` | `334bc70546e96b18ab635c52bdeac17d1c006e5ddb1baef4e7f11d6d680c5ba4` |
| 15 | `templates/VERIFICATION-REPORT-TEMPLATE.md` | `44403e2c6b6c8487284330705d5004340a1cd5bc6f247ea7d3d2afdd0fee7e5e` |

`manifest_digest` du manifeste candidat : `155b30c1ea70454bdfbee046308119f021b30e365f808d2896bec60fd2696d26`.

## 4. Controles executes

| # | Controle D5-G | Commande | Resultat |
|---|---|---|---|
| 1 | Racine et depot | `git rev-parse --show-toplevel` ; `git remote get-url origin` | `/home/anonymous/sentinelX` ; `https://github.com/GedeonTch/sentinelX.git` |
| 2 | Format d'objet | `git rev-parse --show-object-format` | `sha1` ; aucune longueur de hash codee en dur |
| 3 | Resolution du commit `C` | `git ls-tree -r HEAD -- sxag/core` | **vide** : aucun commit ne contient le prefixe ; `C` inexistant |
| 4 | Compte du perimetre | `git ls-tree -r "$TREE" -- sxag/core \| wc -l` | `15` |
| 5 | Modes | `git ls-tree -r "$TREE" -- sxag/core \| awk '{print $1}' \| sort \| uniq -c` | `15 100644`, aucun `120000`, `160000` ni `100755` |
| 6 | Blobs distincts | `git ls-tree -r "$TREE" -- sxag/core \| awk '{print $3}' \| sort -u \| wc -l` | `15` |
| 7 | Empreintes depuis les objets | `git cat-file blob <oid> \| sha256sum` | 15 valeurs du §3 |
| 8 | Egalite objets / arbre de travail | comparaison des 15 couples | aucun ecart |
| 9 | Unicite des `id`, `source`, `sha256`, `oid` | controle du generateur | 15 valeurs distinctes pour chacune des quatre colonnes |
| 10 | Canonicalite du manifeste | `json.dumps(..., separators=(",",":"), sort_keys=True)` puis comparaison des octets | conforme RFC 8785 pour ce contenu sans nombre ni caractere a echapper |

## 5. Etat des huit etapes de `D5-G`

| # | Etape | Etat | Motif |
|---|---|---|---|
| 1 | Verifier racine, remote, format | `DONE` | Sorties du §1 |
| 2 | Resoudre le commit `C` | `BLOCKED` | Aucun commit ne contient `sxag/core/` |
| 3 | Refuser un clone partiel | `NOT EXECUTED` | Sans `C`, aucun objet a verifier |
| 4 | Lister le perimetre | `DONE — sur arbre temporaire` | 15 lignes `100644 blob` |
| 5 | Controler compte, modes, liens, submodules | `DONE — sur arbre temporaire` | Aucun mode autre que `100644` |
| 6 | Calculer les 15 `sha256` | `DONE — sur arbre temporaire` | §3 |
| 7 | Ecrire manifeste et descripteur | `PARTIAL — manifeste candidat seulement` | Descripteur impossible sans `commit` |
| 8 | Recalcul independant | `NOT EXECUTED` | Copilot, apres le commit |

## 6. Commandes exactes utilisees (A1-8 : commande ad hoc consignee)

```sh
cd /home/anonymous/sentinelX
mkdir -p sxag/core/agents sxag/core/skills/verification-loop sxag/core/skills/security-review \
         sxag/core/skills/tdd-workflow sxag/core/rules sxag/core/templates
for f in SENTINELX-COMPLIANCE.md LICENSE NOTICE.md README.md \
  agents/code-reviewer.md agents/python-reviewer.md agents/security-reviewer.md agents/build-error-resolver.md \
  skills/verification-loop/SKILL.md skills/security-review/SKILL.md skills/tdd-workflow/SKILL.md \
  rules/python-sentinelx.md templates/LOT-PLAN-TEMPLATE.md \
  templates/REVIEW-REPORT-TEMPLATE.md templates/VERIFICATION-REPORT-TEMPLATE.md; do
  cp -p "/home/anonymous/sandbox/ECC-SentinelX/$f" "sxag/core/$f"
done
# controle d'egalite octet par octet avec le Store historique
diff -r /home/anonymous/sandbox/ECC-SentinelX/agents sxag/core/agents && echo IDENTIQUE
cd /tmp/sxag-tree-check && git init -q . && cd /home/anonymous/sentinelX && tar -cf - sxag/core | (cd /tmp/sxag-tree-check && tar -xf -)
cd /tmp/sxag-tree-check && git add sxag/core && git write-tree
git ls-tree -r "$TREE" -- sxag/core
git cat-file blob <oid> | sha256sum
```

La copie n'a lu aucun octet hors du Store historique, n'a modifie aucun fichier suivi, et n'a utilise ni `sudo`, ni montage, ni `git add` dans le depot SentinelX.

## 7. Conditions de refus applicables aujourd'hui

Le resultat est `BLOCKED` pour les motifs 1, 2 et 13 de C8 revise par A1 §2.4.10 : `C` est absent du depot (`sxag/core/` non suivi), et l'etape de resolution ne peut pas aboutir. Les autres conditions ne sont pas evaluees : elles exigent un commit.

## 8. Ce que cette preuve ne prouve pas

1. Elle ne prouve pas que le contenu publie correspond au manifeste : aucune publication n'existe.
2. Elle ne prouve pas la reproductibilite par un tiers : le recalcul par Copilot n'a pas eu lieu.
3. Elle ne prouve aucune immuabilite : l'arbre de travail peut changer, et un commit ulterieur produira d'autres empreintes si un octet change.
4. Elle ne fixe pas la `version` : c'est un choix du mainteneur, hors de cette mission.

## 9. Conditions restantes avant l'acceptation du Lot 0

1. Un acteur autorise commite `sxag/core/` et `.gitattributes` (aucun commit dans cette mission).
2. Le producteur execute D5-G depuis `C` et fige le manifeste final.
3. Le mainteneur choisit la `version` et le descripteur est ecrit.
4. Copilot recalcule depuis un clone neuf et consigne son rapport.
5. Le proprietaire prononce l'acceptation du Lot 0.
