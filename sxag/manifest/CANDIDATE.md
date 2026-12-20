# Manifeste du Core — candidat verifie, non publie

**Statut : `CANDIDATE — SUPERSEDED` (2026-12-10).** Le manifeste final existe : `sxag/manifest/core-manifest.v1.json`, octets identiques, version `0.1.0`, `core_release_id` `core:0.1.0:155b30c1…6d26`. Ce fichier reste comme trace du Lot 0. Il n'est cite par aucun descripteur. La release reste `NOT PUBLISHED`.

> **Mise a jour 2026-12-11 — etat final.** Le Lot 0 a ete accepte avec les deux reserves declarees, la version `0.1.0` a ete choisie, le `core_release_id` a ete forme, et le Lot 1 a ete autorise puis accepte. Le §5 ci-dessous conserve l'etat historique du 2026-12-10 ; il ne decrit plus l'etat courant. Aucune publication, aucun tag et aucune GitHub Release n'ont ete effectues. Le descripteur approuve conserve son ancre `C = 7247806` ; la migration selective vers GitHub est traitee separement dans `sxag/evidence/provenance/`.

## 1. Reference Git

| Element | Valeur |
|---|---|
| Depot | `/home/anonymous/sentinelX` |
| Branche | `a4-arena` |
| Commit `C` | `7247806046692b281eee58b774d68d6b38f89d0b` |
| Tree racine de `C` | `041484d7283231846bf3134eb7fe6d4fe24ed69a` |
| Sous-arbre `C:sxag/core` | `4ba293388054fed633418e787cc7ef233f34ee8e` |
| Commit parent | `b763ca1c18160b76ea0683a1e88cfdf45eb1734a` |
| Format d'objet | `sha1` |

Le commit `C` contient `sxag/core/` (15 fichiers), `sxag/manifest/`, `sxag/evidence/lot-0/` et `.gitattributes`, et aucun autre chemin.

## 2. Manifeste

| Element | Valeur |
|---|---|
| Fichier | `sxag/manifest/core-manifest.v1.candidate.json` |
| Octets | 2476 |
| Entrees | 15 |
| Schema | `manifest_version = "1"`, serialisation RFC 8785, ordre par `id`, UTF-8 sans BOM, sans fin de ligne |
| `manifest_digest` | `155b30c1ea70454bdfbee046308119f021b30e365f808d2896bec60fd2696d26` |

## 3. Les 15 composants, verifies depuis `C`

| # | `id` | `kind` | `source` | SHA-256 |
|---|---|---|---|---|
| 1 | `sx-agent-build-error-resolver` | `agent` | `agents/build-error-resolver.md` | `fdc7b2aea7012bef43f9ccb83e6a6b5b61b4a5eb3b67ec1855e56b268168ebfc` |
| 2 | `sx-agent-code-reviewer` | `agent` | `agents/code-reviewer.md` | `3053a3d12cdd5b6b42bc919501702f022a75212443c00a60682c7498a16f1ea3` |
| 3 | `sx-agent-python-reviewer` | `agent` | `agents/python-reviewer.md` | `34a1b97812e67e050b38c34e2294d1b44583d87d0e6e6fda3055d465822c5e2c` |
| 4 | `sx-agent-security-reviewer` | `agent` | `agents/security-reviewer.md` | `b3fda7ea5559d0711fd5a3db443aa4442f04a8f0e9a2563df3a205cfac0d86c7` |
| 5 | `sx-doc-compliance` | `root-document` | `SENTINELX-COMPLIANCE.md` | `dcc1d704ece1af3292f7586e06376fa032b870ddb043914a93113d20e8db83c0` |
| 6 | `sx-doc-license` | `root-document` | `LICENSE` | `326146379f01bb137c0a5d3c54770c1aa31076705c8b88a7f6b26a460f6221b2` |
| 7 | `sx-doc-notice` | `root-document` | `NOTICE.md` | `86be514fb25ddee1ffcc995bcf0cdaa312d416400daaab4424d3eec36df539b6` |
| 8 | `sx-doc-readme` | `root-document` | `README.md` | `016dfe93923401c6a2c4ab99201b60b3a1ccd91609177840c708a2e05d03fe63` |
| 9 | `sx-rule-python-sentinelx` | `rule` | `rules/python-sentinelx.md` | `b2ac5c6c76a0e213a7ee20a3895d9154c1822e1443fcfb34f47a570cc04a3f5e` |
| 10 | `sx-skill-security-review` | `skill` | `skills/security-review/SKILL.md` | `1c875c2a17176afa0396211300a6c48a14707884d0c4c18dfd6bfdc54803afd5` |
| 11 | `sx-skill-tdd-workflow` | `skill` | `skills/tdd-workflow/SKILL.md` | `92bbfa0b232b06829da873b837fa7411dd3f73b7835322604bed80cea35f4e75` |
| 12 | `sx-skill-verification-loop` | `skill` | `skills/verification-loop/SKILL.md` | `0be0ed2cbb0bb1af49435ca4f58ea1a0ce3d629ab415739f50b1e8fee35c60e3` |
| 13 | `sx-template-lot-plan` | `template` | `templates/LOT-PLAN-TEMPLATE.md` | `9cfc307f35316706ea7489d8829729f3d92f8613d77ab714eb008be917aaafcc` |
| 14 | `sx-template-review-report` | `template` | `templates/REVIEW-REPORT-TEMPLATE.md` | `334bc70546e96b18ab635c52bdeac17d1c006e5ddb1baef4e7f11d6d680c5ba4` |
| 15 | `sx-template-verification-report` | `template` | `templates/VERIFICATION-REPORT-TEMPLATE.md` | `44403e2c6b6c8487284330705d5004340a1cd5bc6f247ea7d3d2afdd0fee7e5e` |

Les 15 empreintes sont calculees sur les blobs du commit `C`, par `git cat-file blob`, jamais sur l'arbre de travail. Les 15 modes sont `100644`. Aucun lien symbolique, aucun submodule, aucun doublon d'`id`, de `source` ou de `sha256`.

## 4. Verification independante

| Element | Valeur |
|---|---|
| Acteur | Copilot (reviewer independant, D14) |
| Methode | clone propre, recalcul des 15 `sha256` depuis les blobs de `C`, recalcul du digest canonique |
| Resultat | `PASS` (2026-12-10) |
| Rapport conserve dans ce depot | non : resultat transmis par le proprietaire |

Le producteur a reproduit le meme calcul depuis un clone temporaire : 15/15 empreintes et digest identiques. Ce second calcul confirme le resultat, il ne remplace pas la verification independante (C8 §2.4.4 etape 5).

## 5. Ce que ce statut n'accordait pas au 2026-12-10

1. Aucune `version` : `NOT ASSIGNED`. Le choix appartient au mainteneur.
2. Aucun `core_release_id` : la formule `core:<version>:<manifest_digest>` ne se forme pas sans version.
3. Aucune release : etat `NOT PUBLISHED`, aucun tag, aucun push.
4. Aucune protection GitHub active : les six protections restent `NON ACTIVES`.
5. Aucune acceptation du Lot 0 et aucune autorisation du Lot 1 : ce sont des actes du proprietaire.

## 6. Controle independant — commandes exactes

```sh
git clone https://github.com/GedeonTch/sentinelX.git /tmp/sxag-review
cd /tmp/sxag-review
C=7247806046692b281eee58b774d68d6b38f89d0b
git cat-file -e "$C^{commit}"
git ls-tree -r "$C" -- sxag/core | wc -l                      # attendu : 15
git ls-tree -r "$C" -- sxag/core | awk '{print $1}' | sort -u  # attendu : 100644
for f in $(git ls-tree -r --name-only "$C" -- sxag/core); do git cat-file blob "$C:$f" | sha256sum; done
sha256sum sxag/manifest/core-manifest.v1.candidate.json        # attendu : 155b30c1ea70454bdfbee046308119f021b30e365f808d2896bec60fd2696d26
```

Un ecart, un fichier absent du tree, un mode autre que `100644` ou une empreinte divergente produit `BLOCKED`.

## 7. Etat final au 2026-12-11

| Element | Valeur |
|---|---|
| Lot 0 | `ACCEPTED WITH RESERVATIONS` (D2 et rapport Copilot original non archive) |
| Version | `0.1.0` |
| `core_release_id` | `core:0.1.0:155b30c1ea70454bdfbee046308119f021b30e365f808d2896bec60fd2696d26` |
| Lot 1 | `ACCEPTED` ; revue Copilot `PASS` |
| Lot 2 | `ACCEPTED WITH RESERVATIONS` par décision propriétaire du 2026-12-11 ; voir `sxag/evidence/lot-2/LOT-2-OWNER-ACCEPTANCE-2026-12-11.md` |
| Publication | `NOT PUBLISHED` ; aucun tag, aucune GitHub Release |
| Descripteur approuve | inchangé, ancre `C = 7247806046692b281eee58b774d68d6b38f89d0b` |

Les empreintes historiques citees dans `COPILOT-REVIEW-2026-12-10.md` pour ce fichier et pour `PUBLICATION-CONDITIONS.md` correspondent a leur etat avant les corrections documentaires du 2026-12-11. Les constats techniques de la revue ne sont pas modifies.
