# SXAG — Lot 0 : rapport consolidé (poursuite et clôture opérationnelle)

**Date :** 2026-12-10
**Remplace pour la livraison :** `LOT-0-PREFLIGHT-EVIDENCE-REPORT.md` (conservé intact, non modifié).
**Nature :** documentaire. Aucun code, aucun Registry, aucun manifeste, aucun Harness.
**Contrat :** `ECC-IMPLEMENTATION-CONTRACT-C8.md`, SHA-256 `6bbdb1ac7b4bb3addea945faf523ec77eb22385b3102d1baacb4151be296c30c`.
**Plan :** R8 `implementation-plan.md`, SHA-256 `a6f08ece…` (inchangé).
**Statut de C8 retenu :** `OWNER APPROVED — WITH D5 RESERVATION`, selon la déclaration propriétaire du 2026-12-10. Le fichier C8 porte encore le libellé `PROPOSED` : il n'a pas été modifié (aucune procédure de C8 n'autorise un agent à changer son propre statut ; voir §7).

---

## 1. Problèmes fermés

### 1.1 D2 — séparation vérifiable du workspace et du dépôt parent

Le dépôt parent `/home/anonymous` (branche `master`, HEAD `1ebd94bfe01e0a209938832e96db6d2881fa0581`) contient le workspace et le Store. Il n'a été ni supprimé ni modifié dans son contenu suivi. La séparation est établie par une règle d'exclusion **locale** au dépôt parent, dans `/home/anonymous/.git/info/exclude` (fichier non versionné, non suivi, propre à ce poste) :

```
# SXAG Lot 0 — confinement du workspace (D2), 2026-12-10
sentinelX/
sandbox/
.netlab/
```

Sauvegarde préalable du fichier d'origine : `/tmp/home-git-exclude.backup-1796909257`.

Contrôles exécutés après la règle :

| Contrôle | Commande | Résultat observé |
|---|---|---|
| La règle s'applique au workspace | `git -C /home/anonymous check-ignore -v sentinelX` | `.git/info/exclude:11:sentinelX/` |
| La règle s'applique à un fichier livré du Lot 0 | `git -C /home/anonymous check-ignore -v sentinelX/agent-exchange/ecc-core-editor-adapters/LOT-0-PREFLIGHT-EVIDENCE-REPORT.md` | ignoré par `.git/info/exclude:11` |
| La règle s'applique au Store | `git -C /home/anonymous check-ignore -v sandbox .netlab` | `.git/info/exclude:12`, `:13` |
| Le dépôt parent ne peut plus capter le workspace | `git -C /home/anonymous add -n sentinelX sandbox` | « Les chemins suivants sont ignorés… sandbox, sentinelX » — **aucun ajout** |
| Le dépôt parent ne voit plus ces chemins comme non suivis | `git -C /home/anonymous status --porcelain -- sentinelX sandbox .netlab` | **sortie vide** |
| Les autres fichiers du propriétaire ne sont pas touchés | `git -C /home/anonymous status --porcelain \| wc -l` puis `-- sentinelX sandbox .netlab` | 214 entrées au total, **aucune** sous `sentinelX/`, `sandbox/` ou `.netlab/` (sortie filtrée vide) |
| Le workspace garde son état Git | `git -C /home/anonymous/sentinelX status --porcelain \| wc -l` | 19 entrées, identiques à l'état initial |

**D2, huit points :**

| # | Point | État | Preuve |
|---|---|---|---|
| 1 | Racine Git exacte relevée dans le workspace | **PASS** | `git rev-parse --show-toplevel` → `/home/anonymous/sentinelX` |
| 2 | Emplacement physique réel | **PASS** | `realpath` → `/home/anonymous/sentinelX` ; ext4 `/dev/sda3` |
| 3 | Dépôt parent inattendu au-dessus du workspace | **MITIGÉ (contrainte résiduelle)** | Le dépôt parent existe toujours ; il ne peut plus capter le workspace : `add -n` refusé, `status` vide. Il reste un dépôt parent, et la règle vit dans un fichier éditable par l'utilisateur |
| 4 | Séparation des données (Registry, preuves, bases Sentinel) | **PASS par exclusion** | `~/.netlab` et `~/sandbox` sont hors du dépôt `sentinelX` et désormais exclus du dépôt parent |
| 5 | Chemins autorisés en écriture, un par un | **PROPOSÉ** | Un seul chemin pour le Lot 0 : `agent-exchange/ecc-core-editor-adapters/`, livraisons documentaires. Aucun autre. Validation propriétaire requise |
| 6 | Sauvegarde avant écriture d'une des quatre catégories | **PROCÉDURE DÉFINIE, NON EXÉCUTÉE** | Copie `tar` horodatée du répertoire cible dans `/tmp` avant la première écriture d'implémentation, de Registry, de manifeste ou de preuve persistante. Aucune de ces écritures n'a eu lieu |
| 7 | Ajout sélectif fichier par fichier | **PROPOSÉ** | `git add <chemin exact>` uniquement ; jamais `-A`. Aucun ajout exécuté |
| 8 | Absence de `add -A`, `commit`, `push`, `reset`, `checkout`, `stash`, `clean` | **PASS (constat)** | Aucune de ces commandes exécutée pendant le Lot 0 |

**Effet :** le confinement est désormais **vérifiable par commande**, ce qui n'était pas le cas auparavant. Le point 3 n'est pas « absent de dépôt parent » : il est « dépôt parent sans pouvoir de capture ». La différence est déclarée, pas masquée. La validation de D2 reste un acte propriétaire.

### 1.2 Inventaire — classification des 22 éléments

Le Store `/home/anonymous/sandbox/ECC-SentinelX` contient 22 fichiers, 0 lien symbolique, tous `st_nlink = 1`, tous sur le périphérique `2051`. Son `README.md` déclare lui-même : « **Inventaire de référence : 22 fichiers** mesurés sur disque le 7 décembre 2026 ».

Le compte se referme : **15 composants + 7 documents hors Core = 22**, sans inventer d'identifiant.

**Groupe A — 15 composants canoniques (classes de C8 §2.2). Identifiants et `kind` restent `PENDING D5`.**

| # | Classe §2.2 | Source | Octets | `sha256` |
|---|---|---|---|---|
| 1 | Document racine | `SENTINELX-COMPLIANCE.md` | 5 073 | `dcc1d704ece1af3292f7586e06376fa032b870ddb043914a93113d20e8db83c0` |
| 2 | Document racine | `LICENSE` | 1 071 | `326146379f01bb137c0a5d3c54770c1aa31076705c8b88a7f6b26a460f6221b2` |
| 3 | Document racine | `NOTICE.md` | 5 104 | `86be514fb25ddee1ffcc995bcf0cdaa312d416400daaab4424d3eec36df539b6` |
| 4 | Document racine | `README.md` | 8 532 | `016dfe93923401c6a2c4ab99201b60b3a1ccd91609177840c708a2e05d03fe63` |
| 5 | Agent | `agents/code-reviewer.md` | 17 211 | `3053a3d12cdd5b6b42bc919501702f022a75212443c00a60682c7498a16f1ea3` |
| 6 | Agent | `agents/python-reviewer.md` | 11 585 | `34a1b97812e67e050b38c34e2294d1b44583d87d0e6e6fda3055d465822c5e2c` |
| 7 | Agent | `agents/security-reviewer.md` | 9 245 | `b3fda7ea5559d0711fd5a3db443aa4442f04a8f0e9a2563df3a205cfac0d86c7` |
| 8 | Agent | `agents/build-error-resolver.md` | 9 313 | `fdc7b2aea7012bef43f9ccb83e6a6b5b61b4a5eb3b67ec1855e56b268168ebfc` |
| 9 | Skill | `skills/verification-loop/SKILL.md` | 10 711 | `0be0ed2cbb0bb1af49435ca4f58ea1a0ce3d629ab415739f50b1e8fee35c60e3` |
| 10 | Skill | `skills/security-review/SKILL.md` | 11 733 | `1c875c2a17176afa0396211300a6c48a14707884d0c4c18dfd6bfdc54803afd5` |
| 11 | Skill | `skills/tdd-workflow/SKILL.md` | 13 159 | `92bbfa0b232b06829da873b837fa7411dd3f73b7835322604bed80cea35f4e75` |
| 12 | Rule | `rules/python-sentinelx.md` | 8 199 | `b2ac5c6c76a0e213a7ee20a3895d9154c1822e1443fcfb34f47a570cc04a3f5e` |
| 13 | Template | `templates/LOT-PLAN-TEMPLATE.md` | 10 256 | `9cfc307f35316706ea7489d8829729f3d92f8613d77ab714eb008be917aaafcc` |
| 14 | Template | `templates/REVIEW-REPORT-TEMPLATE.md` | 4 668 | `334bc70546e96b18ab635c52bdeac17d1c006e5ddb1baef4e7f11d6d680c5ba4` |
| 15 | Template | `templates/VERIFICATION-REPORT-TEMPLATE.md` | 4 975 | `44403e2c6b6c8487284330705d5004340a1cd5bc6f247ea7d3d2afdd0fee7e5e` |

Empreintes revérifiées une par une contre les fichiers sur disque : 15/15 identiques, 0 écart.

**Groupe B — 7 documents de support, hors Core (C8 §2.2 : « les 7 rapports restent hors Core »).**

| # | Source | Nature | Octets | `sha256` |
|---|---|---|---|---|
| B1 | `reports/ECC-PHASE-2-FOUNDATION-REPORT.md` | Rapport de phase | 13 848 | `d9d71ddf5f4bf01fe0ed8b093fc687f2737bb29a31b087215f6c61c637b01bbc` |
| B2 | `reports/ECC-PHASE-3-INTERNAL-COUNTER-REVIEW.md` | Contre-revue interne | 20 795 | `b305f82316203a50f538cb7a87d5d5ae7ce39cf08b9383408c1e08414f6e26ce` |
| B3 | `reports/ECC-PHASE-4-F2-LAB-CLARIFICATION.md` | Clarification F-2 + addendum R-8 | 44 493 | `76fd611e053c95b474d620a825f17517580de69928abcb6c2395d2a02e537ac7` |
| B4 | `reports/ECC-PHASE-4-TARGETED-FIXES.md` | Corrections ciblées | 15 306 | `e493f366678908b021bae837acb3a3a70cd42df62c30440831d3c0da95717859` |
| B5 | `reports/ECC-SENTINELX-FINAL-REPORT.md` | Rapport consolidé de livraison | 23 384 | `50ec5ff80b52e5e331a1a9b823594aff9bb944b5f1bd10a3e4f35578754dd9d4` |
| B6 | `reports/OPENCODE-PROVIDER-MODEL-ASSESSMENT.md` | Évaluation OpenCode | 41 948 | `5e8e1ade5a6cbf2288ec1ead06d02dff436679711d39bfaf9f1d6f0ce8a224f7` |
| B7 | `ECC-INDEPENDENT-COUNTER-REVIEW-COPILOT.md` | **Contre-revue indépendante Copilot du 2026-12-08** (à la racine) | 20 182 | `959390717c928688c27a7bb258ab889995c055062383827d9e137b36ca73b70a` |

**Groupe C — éléments hors périmètre, classés sans ambiguïté.**

| Élément | Statut | Justification |
|---|---|---|
| `docs/` (Store) | **Répertoire vide, réservé** | Aucun fichier ; le `README` du Store le réserve aux traces de revue et décisions ultérieures. Aucun composant, aucun rapport |
| `agent-exchange/ecc-audit/` (dépôt SentinelX) | **Copies de support, hors inventaire D5** | 5 fichiers, dont 3 divergent du Store (voir §1.3). Le Store est la seule source |
| `LOT-0-PREFLIGHT-EVIDENCE-REPORT.md`, `LOT-0-CONSOLIDATED-REPORT.md` | **Livrables documentaires SXAG** | Dans le dépôt `sentinelX`, hors du Store, hors Core |

**Explication exacte des deux écarts signalés au Lot 0 :**

1. **6 rapports observés pour 7 annoncés.** Les 7 documents hors Core ne sont pas tous dans `reports/`. Six y sont ; le septième, `ECC-INDEPENDENT-COUNTER-REVIEW-COPILOT.md`, est à la racine du Store. C'est le « fichier racine non classé ». C8 §2.2 les appelle « 7 rapports », le Store les nomme « contre-revue indépendante » + 6 rapports. Même compte, même ensemble : **7 documents hors Core**. Aucune ligne manquante, aucune ligne inventée.
2. **22 fichiers pour 15 composants.** 15 composants (groupe A) + 7 documents hors Core (groupe B) = 22. Le compte joint exactement le `README` du Store, qui déclare 22 fichiers mesurés le 7 décembre 2026.

Ce classement est **technique**. Il n'attribue aucun `id` canonique et aucun `kind` : ces deux champs restent `PENDING D5` par décision propriétaire (C8 §2.2, `IC-P4`, `IC-P8`).

### 1.3 Provenance — copies du dépôt comparées au Store

| Document | Store | `agent-exchange/ecc-audit/` | Constat |
|---|---|---|---|
| `ECC-PHASE-1-CLONE-ET-AUDIT.md` | absent | `7d3ccb9c…` | **présent seulement dans le dépôt** |
| `ECC-PHASE-2-FOUNDATION-REPORT.md` | `d9d71ddf…` | `d9d71ddf…` | identique |
| `ECC-PHASE-3-INTERNAL-COUNTER-REVIEW.md` | `b305f823…` | `f57c0685…` | **divergent** (copie plus ancienne) |
| `ECC-SENTINELX-FINAL-REPORT.md` | `50ec5ff8…` | `b5e26ddb…` | **divergent** (copie plus ancienne) |
| `OPENCODE-PROVIDER-MODEL-ASSESSMENT.md` | `5e8e1ade…` | `5e8e1ade…` | identique |
| `ECC-PHASE-4-TARGETED-FIXES.md` | `e493f366…` | absent | **présent seulement dans le Store** |
| `ECC-PHASE-4-F2-LAB-CLARIFICATION.md` | `76fd611e…` | absent | **présent seulement dans le Store** |

Conséquence pour D5 : seules les sources du Store peuvent figurer dans l'inventaire. Les copies de `agent-exchange/ecc-audit/` sont des traces de support, non des sources de release, et l'une d'elles (`ECC-PHASE-1`) n'existe pas dans le Store.

### 1.4 Matrice unique des 13 invariants

Texte repris de C8 §4.3, mot pour mot. Signataire responsable : le **propriétaire** seul (C8 `IC-I4`, `IC-I5`, `IC-G3`, rôle 5). Aucun agent ne signe. Preuve attendue : C8 §7.1, §5.2, §11.

| ID | Invariant (texte C8 §4.3) | Preuve attendue | Signataire | État |
|---|---|---|---|---|
| INV-1 | Le Store est la seule source normative. Aucun Renderer, Registry ou outil ne modifie son contenu. | Inventaire du Store identique avant/après une opération ; `git diff` nul sur les sources ECC | Propriétaire | `NOT SIGNED` |
| INV-2 | Tout composant est référencé par son ID canonique, jamais copié comme autorité concurrente. | Manifeste D5 : `id` unique par composant, sources lues, aucune copie d'autorité | Propriétaire | `NOT SIGNED` |
| INV-3 | La Normalization Layer ne persiste aucune donnée. Elle recalcule depuis le snapshot courant. | Hash de vue identique sur deux runs ; aucun fichier créé | Propriétaire | `NOT SIGNED` |
| INV-4 | Le Registry est passif et déclaratif. Il ne pousse pas de règles, ne déclenche pas d'action, n'exige aucun daemon. | Registry lisible sans démon actif ; aucune écriture déclenchée | Propriétaire | `NOT SIGNED` |
| INV-5 | Une capacité `UNSUPPORTED` produit un refus explicite. Jamais de fallback silencieux. | Refus R02 exécuté, résultat `UNSUPPORTED`, aucun trafic | Propriétaire | `NOT SIGNED` |
| INV-6 | Aucune règle SentinelX n'est affaiblie pour la compatibilité d'un Renderer. | Diff de règles vide ; aucune suppression de règle dans un rendu | Propriétaire | `NOT SIGNED` |
| INV-7 | Toute propagation normative rend les adapters concernés `PENDING`/`STALE` jusqu'à revue et preuve. | Événement de propagation + état `STALE` correct | Propriétaire | `NOT SIGNED` |
| INV-8 | C09 est obligatoire. `N/A` est interdit tant qu'aucun critère objectif approuvé n'est établi. | Run avec `HOME` temporaire, `umask 022`, venv, `pytest` ciblé ; aucune exception C09 | Propriétaire | `NOT SIGNED` |
| INV-9 | Aucune activation sans gate fail-closed, revue indépendante et autorisation propriétaire limitée au tuple. | Gate : refus sans autorisation ; `activation_authorization_ref` enregistré | Propriétaire | `NOT SIGNED` |
| INV-10 | Périmètre produit : Windows et Linux. Une preuve Linux ne vaut pas preuve Windows ; Windows non testé reste `NOT TESTED`. | Statut Windows `NOT TESTED` dans chaque livrable ; aucun transfert de preuve | Propriétaire | `NOT SIGNED` |
| INV-11 | Deux autorisations distinctes : `test_authorization_ref` permet seulement des tests non activants sur le tuple pilote ; `activation_authorization_ref` n'existe qu'après 4B, Harness complet, revue et décision propriétaire, puis gate du Lot 6. L'une ne vaut jamais l'autre. | Deux références distinctes tracées ; `test_authorization_ref` seul → activation refusée | Propriétaire | `NOT SIGNED` |
| INV-12 | Le rollback restaure l'état du runtime. Il ne supprime ni le Registry, ni un événement, ni une preuve. Un rollback incomplet est `PARTIAL`, jamais `SUCCESS`. | Inventaire de rollback identique ; aucun événement ni preuve supprimé | Propriétaire | `NOT SIGNED` |
| INV-13 | Aucune écriture d'implémentation, de Registry, de manifest ou de preuve persistante ne commence avant validation du confinement du workspace (D2, §5.1 du plan). | D2 validée et datée avant la première écriture ; aucune écriture des quatre catégories avant | Propriétaire | `NOT SIGNED` |

**État de la matrice : 13 lignes présentes, 13 états `NOT SIGNED`, 0 signature.** Ce document ne fabrique aucune signature et aucun agent ne peut en produire une.

### 1.5 Réconciliation des statuts documentaires

| Élément | Statut retenu | Source de la réconciliation | Effet |
|---|---|---|---|
| Contrat C8 | `OWNER APPROVED — WITH D5 RESERVATION` | Déclaration propriétaire du 2026-12-10 | C8 est approuvé. La réserve D5 est enregistrée et reste bloquante pour l'inventaire figé |
| Libellé du fichier C8 (`PROPOSED — READY FOR FINAL TARGETED REVIEW`) | **Contradiction documentaire non corrigée** | Aucune clause de C8 n'autorise un agent à changer le statut du contrat ; M-1 ne porte que sur R8 et les documents R1/R2 | Traité comme défaut documentaire, à corriger par une mission documentaire distincte. Le statut retenu reste la décision propriétaire |
| D3 (OS pilote) / D4 (premier adapter) | **Arbitrage propriétaire acquis** (déclaration du 2026-12-10) | C8 §12.2 : ces décisions ne bloquent ni le Lot 0, ni les Lots 1 à 4A | Sans effet sur le Lot 0. Le tuple exact (OS, runtime, release, interface, permissions) doit être daté et figé avant le Lot 4B et le démarrage du Lot 5 |
| D14 (implémenteur) | `OPEN` | C8 §12.2 | **Bloque le démarrage du Lot 1**, script de digest inclus |
| D2 (confinement) | `OPEN` — preuves désormais complètes, validation propriétaire attendue | §1.1 | Bloque l'acceptation du Lot 0 et toute écriture des quatre catégories |
| D5 (inventaire) | `BLOCKED` — cause environnementale prouvée | §2.1 | Bloque l'acceptation du Lot 0 et le démarrage du Lot 1 |
| D1 (plan R8) | `OWNER APPROVED` | C8 §12.1 | Condition de démarrage satisfaite ; libellé du fichier à corriger (M-1) |
| M-1 | `OPEN` | C8 §12.2 | Cohérence documentaire seulement, aucun blocage technique |

---

## 2. Problèmes encore BLOCKED

### 2.1 D5 — aucun mécanisme de snapshot réellement immuable disponible

Recherche effectuée sans installer d'outil, sans élévation de privilèges, sans inventer de preuve.

| Mécanisme candidat | Test exécuté | Résultat |
|---|---|---|
| Snapshot de sous-volume btrfs `-r` (méthode de référence C8) | `findmnt -t btrfs` ; `btrfs subvolume list /home` | Aucun montage btrfs ; `not a btrfs filesystem`. `btrfs-progs` présent mais sans système de fichiers btrfs |
| ZFS | `command -v zfs` | absent |
| Snapshot LVM | `command -v lvcreate` ; `lsblk` | Outil présent ; **aucun groupe de volumes, aucun volume logique** ; `sda1/sda2/sda3`, `nvme0n1p1` sont des partitions ext4/vfat, pas des LV. Création impossible sans privilèges d'administration |
| Système de fichiers en lecture seule par nature (squashfs) monté sur une image | `mksquashfs` puis `unshare -Ur -m mount -t squashfs -o loop` | Image construite ; montage refusé : « échec de configuration du périphérique de bouclage ». Le périphérique de bouclage exige des privilèges |
| Montage dans un espace de noms non privilégié | `unshare -Ur -m mount -t tmpfs none /mnt` | Réussit (les espaces de noms fonctionnent), mais un tmpfs est inscriptible : aucune propriété `ro` attachée à l'objet |
| Drapeau immuable ext4 (`chattr +i`) | `chattr +i /tmp/immtest` | « Opération non permise » : exige `CAP_LINUX_IMMUTABLE`. Ce n'est pas une propriété `ro` de snapshot |
| `fs-verity` (intégrité par objet, ext4) | `command -v fsverity` | Outil absent ; l'activation exige des privilèges |

**Conclusion :** aucun mécanisme à propriété de lecture seule **attachée à l'objet snapshot** n'est disponible sur cet environnement sans privilèges d'administration. C8 §2.4.8 rejette explicitement l'option de montage `ro`, les permissions POSIX et un test d'écriture refusé, et déclare le résultat `BLOCKED` si aucun mécanisme équivalent n'existe.

**D5 reste `BLOCKED`.** Aucun manifeste définitif n'a été créé, conformément à la consigne.

**Ce qui reste démontré malgré D5 :**

| Condition de la réserve D5 | État |
|---|---|
| Résolution sécurisée des chemins | **DÉMONTRÉE** — `openat2` (syscall 437) + `RESOLVE_BENEATH` + `RESOLVE_NO_SYMLINKS` + `RESOLVE_NO_XDEV` : 15/15 sources ouvertes ; `../..`, chemin absolu et chemin composé refusés |
| Absence de traversée de sous-volumes ou de montages non autorisés | **DÉMONTRÉE** — `/` → `dev/null` ouvert sans `NO_XDEV`, refusé `EXDEV` avec |
| Couverture des 15 composants | **CLASSÉE, NON FIGÉE** — 15 composants identifiés et empreintés (§1.2) ; identifiants et `kind` restent `PENDING D5` |
| Intégrité des 15 fichiers | **MESURÉE, NON PROBANTE** — 15/15 empreintes concordantes, mais relevées sur un arbre mutable, sans copie ni recalcul par un tiers |
| Snapshot source immuable | **NON OBTENU** |
| Protection du snapshot final | **NON OBTENUE** |

### 2.2 Signatures des 13 invariants

Aucune signature n'existe et aucune ne peut être produite par un agent. État : `NOT SIGNED` sur 13 lignes.

### 2.3 Statut du fichier C8

Le contrat porte encore `PROPOSED`. La décision propriétaire fait foi, mais le fichier et la décision se contredisent. Correction possible seulement par une mission documentaire autorisée.

---

## 3. Décisions nécessitant réellement le propriétaire

| # | Décision | Pourquoi un agent ne peut pas la prendre | Effet si absente |
|---|---|---|---|
| 1 | **D5 — fournir un mécanisme de snapshot immuable** (sous-volume btrfs `-r` sur un volume dédié, ou mécanisme équivalent à propriété `ro` attachée à l'objet) et attribuer les 15 `id` et `kind` | Décision propriétaire + capacité d'administration absente | Inventaire non figé, manifeste interdit, Lot 1 non ouvrable |
| 2 | **D2 — valider les huit points** tels que relevés, y compris la contrainte résiduelle `dépôt parent sans pouvoir de capture` | Acte propriétaire | Aucune écriture des quatre catégories |
| 3 | **Signer les 13 invariants**, un par un | C8 `IC-I4`, `IC-I5`, rôle 5 | Aucune capacité, aucun lot accepté |
| 4 | **D14 — désigner l'implémenteur** avec rôle, périmètre, dates | C8 §12.2 | Lot 1 non ouvrable |
| 5 | **Autoriser la correction documentaire** du libellé de C8 (et de M-1 pour R8) | Le statut d'un contrat normatif appartient au propriétaire | Incohérence documentaire durable |
| 6 | **Dater le tuple D3/D4** (OS, runtime, release, interface, permissions) | L'arbitrage est acquis, la valeur exacte et sa date ne sont pas consignées | Blocage au Lot 4B et au démarrage du Lot 5, pas avant |

---

## 4. Livrables terminés

| # | Livrable | Chemin | État |
|---|---|---|---|
| 1 | Rapport consolidé (ce document) | `agent-exchange/ecc-core-editor-adapters/LOT-0-CONSOLIDATED-REPORT.md` | Terminé |
| 2 | Rapport de préflight et de preuves | `agent-exchange/ecc-core-editor-adapters/LOT-0-PREFLIGHT-EVIDENCE-REPORT.md` | Terminé, conservé intact |
| 3 | Preuve D2 sur huit points, avec séparation vérifiable | §1.1 de ce rapport | Terminé |
| 4 | Classification des 22 éléments | §1.2 de ce rapport | Terminé |
| 5 | Matrice unique des 13 invariants | §1.4 de ce rapport | Terminé, 0 signature |
| 6 | Réconciliation des statuts | §1.5 de ce rapport | Terminé |
| 7 | Détermination D5 par tests réels | §2.1 de ce rapport | Terminé — `BLOCKED` |
| 8 | Manifeste D5 définitif | — | **Non produit**, interdit tant que D5 est `BLOCKED` |

Le réglage de séparation D2 (`/home/anonymous/.git/info/exclude`) est une modification locale au dépôt parent : 4 lignes ajoutées, fichier non versionné, sauvegarde dans `/tmp/home-git-exclude.backup-1796909257`. Aucun fichier suivi du dépôt parent n'est modifié.

---

## 5. Critères d'acceptation du Lot 0 (C8 §7.1)

| # | Critère | État | Motif |
|---|---|---|---|
| 1 | 13 invariants présents un par un | **PASS** | 13 lignes dans la matrice, texte de C8 §4.3, aucun renvoi groupé |
| 2 | 13 invariants signés un par un | **BLOCKED** | 0 signature ; acte propriétaire |
| 3 | 15 identifiants figés par D5, avec `source` et `sha256` | **BLOCKED** | 15 sources classées et empreintées ; `id` et `kind` restent `PENDING D5` |
| 4 | Manifeste conforme §2.4, digest recalculé par un tiers | **BLOCKED** | Pas de snapshot immuable → pas de manifeste, pas de recalcul |
| 5 | Confinement D2 prouvé | **PASS (contrôles) / validation propriétaire attendue** | `add -n` refusé, `status` vide ; point 3 mitigé et déclaré |
| 6 | Aucune écriture de code, inventaire avant/après identique | **PASS** | Deux fichiers documentaires ajoutés ; aucun code, Registry ou Harness ; arbre inchangé hors ces fichiers |
| 7 | Décision propriétaire sur C8 | **PASS** | `OWNER APPROVED — WITH D5 RESERVATION`, datée 2026-12-10 |

---

## 6. Verdict du Lot 0 : `BLOCKED`

Trois critères restent bloqués : signatures des invariants, identifiants D5, manifeste D5. Les trois dépendent d'actes propriétaires ou d'une capacité d'administration absente. Aucun n'est bloqué par un travail manquant de l'agent.

Ce qui a progressé depuis le rapport précédent : la séparation D2 est désormais vérifiable par commande (point 3 mitigé, plus « échec sans remède ») ; le compte des 22 éléments est clos sans invention (15 + 7) ; les 13 invariants sont prêts à signer ; D5 n'est plus « indéterminé » mais `BLOCKED` pour une cause matérielle prouvée en six tests.

### Conditions précises pour ouvrir le Lot 1

1. **D5 débloquée** : volume btrfs (ou équivalent) disponible avec snapshot `-r` vérifiable (`btrfs property get <snap> ro` → `ro=true`), snapshot final protégé de la même façon, 15 `id` et `kind` attribués par le propriétaire, digest RFC 8785 recalculé par un tiers distinct du producteur.
2. **D2 validée** sur les huit points du §1.1, contrainte résiduelle du point 3 acceptée explicitement.
3. **13 signatures `INV`** distinctes.
4. **D14 tranchée** : implémenteur, rôle, périmètre, dates.
5. **Autorisation du Lot 1** datée, limitée au lot, au périmètre de fichiers et au tuple.
6. Cohérence documentaire rétablie pour le libellé de C8 (et M-1 pour R8), par une mission documentaire autorisée.

---

## 7. Périmètre respecté

- Aucun travail du Lot 1 : pas de manifeste, pas de `core_release_id`, pas de script de digest, pas d'inventaire figé.
- Aucun commit, push, `reset`, `checkout`, `stash`, `clean`, ni `git add -A`.
- Aucun document normatif modifié : C8, R8, `requirements.md`, `design.md`, `tasks.md`, `architecture_selection.md`, `docs/MASTER-REFERENCE.md`, `docs/IMPLEMENTATION-TRACKING.md` intacts.
- Aucun fichier préexistant modifié ; le rapport précédent est conservé tel quel.
- Aucun outil installé, aucune élévation de privilèges, aucun scan réseau, aucun accès réseau.
- Aucune contre-revue générale relancée, aucun agent Copilot sollicité.
- C06 reste `BLOCKED` ; C09 reste obligatoire sans `N/A` ; OpenCode reste `NOT TESTED / NONE` ; Windows reste `NOT TESTED` ; aucune capacité `FULL`.

*Rapport produit par Buffy (agent Freebuff), rôle préparateur de rapport (C8 §8.4, rôle 3). Ce rapport n'est ni une revue indépendante, ni une acceptation de lot, ni une signature d'invariant, ni une autorisation.*
