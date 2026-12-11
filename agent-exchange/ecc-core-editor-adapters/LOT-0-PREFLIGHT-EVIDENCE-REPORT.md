# SXAG — Lot 0 : rapport de préflight et de preuves (documentaire)

**Date :** 2026-12-10
**Nature :** livraison **documentaire** uniquement. Aucun code, aucun Registry, aucun manifeste, aucun Harness, aucune preuve persistante.
**Contrat de référence :** `ECC-IMPLEMENTATION-CONTRACT-C8.md`, SHA-256 `6bbdb1ac7b4bb3addea945faf523ec77eb22385b3102d1baacb4151be296c30c` (vérifié, 1174 lignes, 139 413 octets).
**Plan de référence :** `.kiro/specs/ecc-core-editor-adapters/implementation-plan.md` R8, SHA-256 `a6f08ece5c4dfd1913b0cb9c99fd88efd5f72c93146410f8192a8426c58e0f6d` (vérifié, identique à l'empreinte d'entrée citée par C8 Annexe B).
**Statut de ce rapport :** `DOCUMENTARY`. Il ne vaut ni acceptation de lot, ni signature d'invariant, ni décision propriétaire, ni preuve de capacité.

---

## 1. Préflight

| Élément | Valeur observée |
|---|---|
| Racine Git réelle (`git rev-parse --show-toplevel` exécuté dans le workspace) | `/home/anonymous/sentinelX` |
| Emplacement physique (`realpath`) | `/home/anonymous/sentinelX`, aucun lien symbolique |
| Branche | `a4-arena` |
| HEAD | `b763ca1c18160b76ea0683a1e88cfdf45eb1734a` |
| Entrées `git status --porcelain` avant travail | 19 (4 modifiées, 15 non suivies) |
| Empreinte de l'état Git initial (`git status --porcelain \| sha256sum`) | `1b139172c0896ddd534ba529b1d269141164be87b3970574c4d85619e117f5a4` |
| Fichiers suivis | 269 |
| Fichiers de l'arbre de travail (hors `.git`) | 7028 ; empreinte agrégée `2af117255ada0d1cc4e17e3b4dd745e5a9c5e23d26269e019074801ed5717502` |
| Invariants `INV-1` à `INV-13` présents un par un dans C8 §4.3 | Oui (13 lignes `INV-`, aucun renvoi groupé) |

Modifications Git préexistantes : **conservées intactes**. Aucun `add`, `commit`, `push`, `reset`, `checkout`, `stash`, `clean`. Aucun `git add -A`.

Statuts hors périmètre, inchangés : C06 `BLOCKED` ; C09 obligatoire sans `N/A` ; OpenCode `NOT TESTED / NONE` ; Windows `NOT TESTED` ; aucune capacité `FULL` revendiquée.

---

## 2. D2 — Confinement du workspace : huit points (C8 §8.2)

D2 reste une décision **propriétaire** (`OPEN`). Ce qui suit est un relevé de faits, pas une validation.

| # | Point | Résultat | Preuve observée |
|---|---|---|---|
| 1 | Racine Git exacte, relevée dans le workspace | **PASS** | `git rev-parse --show-toplevel` → `/home/anonymous/sentinelX` |
| 2 | Emplacement physique réel, liens résolus | **PASS** | `realpath` → `/home/anonymous/sentinelX` ; `findmnt -T` → `/dev/sda3`, ext4, monté sur `/home` |
| 3 | Absence de dépôt parent inattendu au-dessus du workspace | **FAIL** | `/home/anonymous` **est** un dépôt Git : branche `master`, HEAD `1ebd94bfe01e0a209938832e96db6d2881fa0581`. `sentinelX` n'est ni suivi (`git -C /home/anonymous ls-files -- sentinelX` → 0) ni ignoré (`git check-ignore` → aucune règle) ; le dépôt parent voit `/home/anonymous/sandbox/` comme non suivi (`?? sandbox/`) |
| 4 | Séparation des données existantes (Registry, preuves, bases Sentinel) des sources | **FAIL (partiel)** | Les bases et preuves Sentinel sont hors du dépôt `sentinelX` (`~/.netlab`), mais **à l'intérieur** du dépôt parent `/home/anonymous`, qui les voit comme non suivies |
| 5 | Chemins autorisés en écriture, un par un | **NOT ESTABLISHED** | Aucune liste approuvée par le propriétaire. Proposition à valider, non appliquée : `agent-exchange/ecc-core-editor-adapters/` pour les livraisons documentaires uniquement |
| 6 | Sauvegarde préalable à toute écriture des quatre catégories | **NOT ESTABLISHED** | Aucune procédure de sauvegarde approuvée |
| 7 | Ajout sélectif, fichier par fichier | **PROPOSÉ, non validé** | Procédure : `git add <chemin exact>` uniquement, jamais `-A` ; aucune exécution |
| 8 | Absence de `add -A`, `commit`, `push`, `reset`, `checkout`, `stash`, `clean` dans les procédures ECC | **PASS (constat)** | Aucune de ces commandes n'a été exécutée pendant ce lot |

**Conclusion D2 : non validée. Le point 3 échoue par constat.** Un dépôt parent (`/home/anonymous`, `master`) contient le workspace et le Store. L'isolement exigé par R8 §5.1 et C8 §8.2 n'existe pas. D2 ne peut pas être déclarée conforme sans décision propriétaire sur un workspace isolé (clone indépendant ou répertoire hors de tout dépôt parent).

Effet : les écritures des quatre catégories restent interdites. Ce rapport ne franchit aucune de ces quatre catégories.

---

## 3. D5 — Inventaire des 15 composants : preuves obtenues (C8 §2.4)

Le Store observé est `/home/anonymous/sandbox/ECC-SentinelX` : 22 fichiers, aucun lien symbolique, tous `st_nlink = 1`, tous sur le périphérique `2051`, 21 inodes distincts et 22 chemins distincts. Aucun identifiant et aucun `kind` ne sont attribués ici : ils restent `PENDING D5` (C8 §2.2, `IC-P4`, `IC-P8`). Aucun manifeste n'a été écrit (`IC-L3`).

### 3.1 Résolution sécurisée des chemins — **PASS (démontré)**

Résolution ancrée à un descripteur racine du Store, via `openat2` (syscall 437, disponible sur ce noyau même si la glibc n'expose pas le symbole), avec `O_RDONLY | O_CLOEXEC | O_NOFOLLOW` et `RESOLVE_BENEATH | RESOLVE_NO_SYMLINKS | RESOLVE_NO_XDEV`. Aucun `realpath()` suivi d'`open()`.

| Sonde | Résultat observé |
|---|---|
| 15 sources candidates | **15 / 15 ouvertes** |
| `../..` | refus `EXDEV` |
| `../../../etc/passwd` | refus `EXDEV` |
| `/etc/passwd` (absolu) | refus `EXDEV` |
| `README.md/../LICENSE/` | refus `ENOTDIR` |
| `/` → `dev/null` sans `NO_XDEV` | ouvert (traversée de montage possible) |
| `/` → `dev/null` avec `NO_XDEV` | refus `EXDEV` |

La traversée de sous-volumes ou de montages non autorisés est donc **réellement empêchée** avec `RESOLVE_NO_XDEV`, et ce fait est mesuré, pas déclaré.

### 3.2 Couverture des 15 composants — **BLOCKED**

Les 15 sources de C8 §2.2 sont présentes et résolubles. La **couverture** n'est pas démontrable :

- Le Store contient **22 fichiers** : 15 sources de §2.2, **6** rapports dans `reports/`, et **1** fichier racine non classé, `ECC-INDEPENDENT-COUNTER-REVIEW-COPILOT.md`, absent du tableau §2.2.
- C8 §2.2 et `IC-P5` annoncent **7 rapports hors Core** ; 6 sont observés.
- `docs/` du Store est vide.

Le compte ne se referme pas sans une décision propriétaire de classement. Attribuer un `id` ou classer le 22e fichier reviendrait à inventer une donnée d'inventaire.

### 3.3 Snapshot source immuable et snapshot final protégé — **BLOCKED**

| Condition C8 §2.4.8 | État observé |
|---|---|
| Propriété `ro` attachée à l'objet snapshot, au niveau FS/stockage | **Indisponible** : `/home` est ext4 (`/dev/sda3`) ; aucun montage btrfs (`findmnt -t btrfs` → aucun) ; `btrfs subvolume list /home` → `not a btrfs filesystem`. `btrfs-progs` est installé mais ne sert à rien sans système de fichiers btrfs |
| Identité du snapshot (subvolid/UUID, FS, point de montage) | **Inexistante** |
| Absence de voie ordinaire pour modifier l'objet | **Non établie** ; le fichier image resterait modifiable par l'utilisateur |
| Contrôle des montages alternatifs / sous-volumes | Sans objet en l'absence de snapshot ; le Store vit dans le dépôt parent `/home/anonymous` |
| Snapshot final de la copie en lecture seule | **Indisponible** pour la même raison |
| Copie indépendante, `octets lus = écrits`, `SHA-256(copie) = SHA-256(source)` | Non exécutée : sans source immuable, la preuve de stabilité est sans valeur (C8 §2.4.8, §2.4.10 refus 1 et 12) |

Une option de montage `ro`, des permissions POSIX ou un test d'écriture refusé ne remplacent pas cette propriété ; C8 les rejette explicitement. Aucun contournement n'a été tenté, et aucune élévation de privilèges n'a été demandée.

### 3.4 Intégrité des 15 fichiers — **mesurée, non probante**

Empreintes SHA-256 relevées en lecture seule sur les 15 sources (reproductibles par un tiers) :

| # | Classe (§2.2) | Source | `sha256` |
|---|---|---|---|
| 1 | Document racine | `SENTINELX-COMPLIANCE.md` | `dcc1d704ece1af3292f7586e06376fa032b870ddb043914a93113d20e8db83c0` |
| 2 | Document racine | `LICENSE` | `326146379f01bb137c0a5d3c54770c1aa31076705c8b88a7f6b26a460f6221b2` |
| 3 | Document racine | `NOTICE.md` | `86be514fb25ddee1ffcc995bcf0cdaa312d416400daaab4424d3eec36df539b6` |
| 4 | Document racine | `README.md` | `016dfe93923401c6a2c4ab99201b60b3a1ccd91609177840c708a2e05d03fe63` |
| 5 | Agent | `agents/code-reviewer.md` | `3053a3d12cdd5b6b42bc919501702f022a75212443c00a60682c7498a16f1ea3` |
| 6 | Agent | `agents/python-reviewer.md` | `34a1b97812e67e050b38c34e2294d1b44583d87d0e6e6fda3055d465822c5e2c` |
| 7 | Agent | `agents/security-reviewer.md` | `b3fda7ea5559d0711fd5a3db443aa4442f04a8f0e9a2563df3a205cfac0d86c7` |
| 8 | Agent | `agents/build-error-resolver.md` | `fdc7b2aea7012bef43f9ccb83e6a6b5b61b4a5eb3b67ec1855e56b268168ebfc` |
| 9 | Skill | `skills/verification-loop/SKILL.md` | `0be0ed2cbb0bb1af49435ca4f58ea1a0ce3d629ab415739f50b1e8fee35c60e3` |
| 10 | Skill | `skills/security-review/SKILL.md` | `1c875c2a17176afa0396211300a6c48a14707884d0c4c18dfd6bfdc54803afd5` |
| 11 | Skill | `skills/tdd-workflow/SKILL.md` | `92bbfa0b232b06829da873b837fa7411dd3f73b7835322604bed80cea35f4e75` |
| 12 | Rule | `rules/python-sentinelx.md` | `b2ac5c6c76a0e213a7ee20a3895d9154c1822e1443fcfb34f47a570cc04a3f5e` |
| 13 | Template | `templates/LOT-PLAN-TEMPLATE.md` | `9cfc307f35316706ea7489d8829729f3d92f8613d77ab714eb008be917aaafcc` |
| 14 | Template | `templates/REVIEW-REPORT-TEMPLATE.md` | `334bc70546e96b18ab635c52bdeac17d1c006e5ddb1baef4e7f11d6d680c5ba4` |
| 15 | Template | `templates/VERIFICATION-REPORT-TEMPLATE.md` | `44403e2c6b6c8487284330705d5004340a1cd5bc6f247ea7d3d2afdd0fee7e5e` |

Statut réel de l'intégrité : **non probante**. Aucune empreinte n'a été calculée depuis un snapshot final protégé, aucune comparaison source ↔ copie n'existe, aucun digest agrégé canonique (RFC 8785) n'a été produit, et aucun second calcul indépendant d'un tiers n'a eu lieu (`IC-P5b`, `IC-P13`). Un relevé sans recalcul indépendant n'est pas une preuve d'intégrité.

---

## 4. Modifications effectuées

| Chemin | Nature | État Git |
|---|---|---|
| `agent-exchange/ecc-core-editor-adapters/LOT-0-PREFLIGHT-EVIDENCE-REPORT.md` | Rapport documentaire (ce fichier), **nouveau** | Non suivi, non ajouté |

Aucune autre écriture. Aucun fichier modifié. Aucun code, aucun manifeste, aucun Registry, aucune preuve persistante, aucun Harness, aucun adapter. Le contenu du Store (`/home/anonymous/sandbox/ECC-SentinelX`) n'a pas été modifié : uniquement lu.

**Empreinte de ce rapport :** SHA-256 reporté dans le message de livraison et recalculable par `sha256sum agent-exchange/ecc-core-editor-adapters/LOT-0-PREFLIGHT-EVIDENCE-REPORT.md`. Une empreinte écrite dans le fichier qui la contient serait circulaire (`IC-P12`).

**Inventaire avant / après :** l'arbre de travail comptait 7028 fichiers avant ce rapport ; il en compte 7029 après, la seule différence étant ce rapport. Les empreintes des 7028 fichiers d'origine sont inchangées.

---

## 5. Critères d'acceptation du Lot 0 (C8 §7.1, §6, §5.2 colonne 3)

| # | Critère | État | Motif |
|---|---|---|---|
| 1 | 13 invariants présents un par un | **PASS** | 13 lignes `INV-1` à `INV-13` dans C8 §4.3, aucun renvoi groupé |
| 2 | 13 invariants **signés** par le propriétaire | **BLOCKED** | Acte propriétaire ; aucune signature n'existe. Un agent ne signe pas (`IC-I4`, `IC-I5`, `IC-G3`) |
| 3 | 15 identifiants figés par D5, avec `source` et `sha256` | **BLOCKED** | Identifiants `PENDING D5` ; attribuer un `id` ou un `kind` inventerait une donnée (§2.2, `IC-P4`, `IC-P8`) |
| 4 | Manifeste conforme §2.4, digest recalculé par un tiers | **BLOCKED** | Pas de snapshot immuable, pas de copie, pas de digest agrégé, pas de recalcul indépendant (§2.4.8, `IC-P5b`, `IC-P13`) |
| 5 | Confinement D2 prouvé (8 points) | **BLOCKED** | Point 3 échoue : dépôt parent `/home/anonymous` (`master`) au-dessus du workspace et du Store |
| 6 | Inventaire avant/après identique, aucune écriture de code | **PASS** | Un seul fichier documentaire ajouté ; aucun code, aucun Registry, aucun Harness |
| 7 | Décision propriétaire sur C8 | **BLOCKED** | C8 porte encore `PROPOSED — READY FOR FINAL TARGETED REVIEW`. L'autorisation d'implémenter n'approuve pas le contrat (`IC-X4`) |

Aucun critère n'est déclaré `PASS` par déclaration : les lignes 1 et 6 sont mesurées, les autres sont `BLOCKED`.

---

## 6. D5 — État exact

| Sous-condition exigée par la réserve propriétaire | État |
|---|---|
| Snapshot source immuable à propriété `ro` attachée à l'objet | **NON OBTENU** — ext4, aucun btrfs, aucun mécanisme équivalent disponible sans privilèges d'administration |
| Couverture des 15 composants | **NON DÉMONTRÉE** — 22 fichiers pour 15 + 7 attendus ; 6 rapports observés ; 1 fichier racine non classé |
| Absence de traversée de sous-volumes ou de montages non autorisés | **DÉMONTRÉE** — `RESOLVE_NO_XDEV` : `/` → `dev/null` refusé en `EXDEV`, ouvert sans `NO_XDEV` |
| Protection du snapshot final | **NON OBTENUE** — aucun snapshot final créé |
| Résolution sécurisée des chemins | **DÉMONTRÉE** — `openat2` + `RESOLVE_BENEATH` + `RESOLVE_NO_SYMLINKS` + `RESOLVE_NO_XDEV` : 15/15 sources ouvertes, évasions `..`, absolues et composées refusées |
| Intégrité des 15 fichiers et du manifeste | **NON PROBANTE** — empreintes relevées en lecture seule sur un arbre mutable ; aucun manifeste, aucun recalcul par un tiers |

**D5 : `BLOCKED`.** Quatre des six conditions ne sont pas démontrées. Aucune preuve manquante n'est remplacée par une déclaration ou une simulation.

---

## 7. Décisions encore ouvertes et impact sur le Lot 0

| Décision | Statut | Impact constaté |
|---|---|---|
| D2 — confinement du workspace | `OPEN` | **Bloque l'acceptation du Lot 0.** Le point 3 échoue par constat |
| D5 — inventaire des 15 composants | `OPEN` | **Bloque l'acceptation du Lot 0 et le démarrage du Lot 1.** Quatre conditions sur six non démontrées |
| Approbation de C8 | `PROPOSED` | **Bloque l'acceptation du Lot 0.** Le document porte lui-même ce statut |
| Treize signatures `INV` | inexistantes | **Bloquent l'acceptation du Lot 0** |
| D14 — implémenteur désigné | `OPEN` | Bloque le démarrage du Lot 1, script de digest inclus. Ne bloque pas le Lot 0 |
| D3 / D4 | `OPEN` | Ne bloquent ni le Lot 0, ni les Lots 1 à 4A (`IC-O11`, `IC-X6`) |
| D1 — plan R8 approuvé | `OWNER APPROVED` | Condition de démarrage du Lot 0 satisfaite ; libellé `PENDING OWNER APPROVAL` du fichier non corrigé (défaut M-1, hors périmètre) |
| M-1 — correction des libellés | `OPEN` | Aucun blocage technique ; cohérence documentaire seulement |

D2 et D5 ne se déduisent pas l'une de l'autre et ne sont pas résolues par l'autorisation générale d'implémentation (`IC-X1`, `IC-X3`, `IC-D3`).

---

## 8. Verdict du Lot 0

**`BLOCKED`.**

Motifs mesurés : trois critères d'acceptation sur sept sont `BLOCKED` par des faits constatés (D2 point 3, D5 quatre conditions sur six, C8 au statut `PROPOSED`), et les treize signatures d'invariants sont des actes propriétaires qui n'existent pas. Le Lot 0 ne peut pas être déclaré `ACCEPTED` ni `ACCEPTED WITH BLOCKERS` : ses critères d'acceptation ne sont pas satisfaits, et `ACCEPTED WITH BLOCKERS` supposerait que seuls des constats non bloquants subsistent (`IC-R1`, `IC-H2`).

Ce que le Lot 0 a réellement produit : le relevé D2 sur huit points avec échec prouvé au point 3, la démonstration réelle de la résolution sécurisée et de l'absence de traversée de montages, et la mesure exacte de ce qui manque pour D5. Ce sont des preuves utiles, pas une acceptation.

### Conditions précises pour ouvrir le Lot 1

1. **D2 validée** : workspace isolé hors de tout dépôt parent, ou décision propriétaire datée qui traite explicitement le dépôt parent `/home/anonymous` et ses huit points.
2. **D5 figée** : snapshot source à propriété `ro` attachée à l'objet (btrfs `-r` vérifié par `btrfs property get … ro=true`, ou mécanisme équivalent prouvé), snapshot final de la copie protégé de la même manière, 15 lignes `{id, kind, source, sha256}` avec les identifiants attribués par le propriétaire, digest agrégé RFC 8785 recalculé par un tiers distinct du producteur.
3. **Décision propriétaire sur le classement** du 22e fichier (`ECC-INDEPENDENT-COUNTER-REVIEW-COPILOT.md`) et du compte de rapports : 6 observés, 7 annoncés par C8 §2.2.
4. **C8 approuvé** par une décision datée portant sur la version `6bbdb1ac…`, et **treize signatures `INV` distinctes**.
5. **D14 tranchée** : implémenteur désigné, avec rôle, périmètre et dates.
6. **Autorisation d'implémentation du Lot 1** datée, limitée au lot, au périmètre de fichiers et au tuple (`IC-X1`).

---

## 9. Périmètre respecté

- Aucun travail du Lot 1 ni d'un lot suivant n'a commencé : pas de manifeste, pas de `core_release_id`, pas de script de digest, pas d'inventaire figé.
- Architecture Candidate 2, plan R8 et contrat C8 inchangés : la seule écriture est un fichier nouveau.
- Aucun commit, aucun push, aucun `reset`, `checkout`, `stash`, `clean`, aucun `git add -A`.
- C06 reste `BLOCKED` ; C09 reste obligatoire sans `N/A` ; OpenCode reste `NOT TESTED / NONE` ; Windows reste `NOT TESTED` ; aucune capacité `FULL` n'est revendiquée.
- Aucune élévation de privilèges, aucune écriture dans le Store, aucune modification de `/home/anonymous`.

*Rapport produit par Buffy (agent Freebuff), rôle préparateur de rapport (C8 §8.4, rôle 3). Ce rapport n'est pas une revue indépendante et ne vaut ni acceptation, ni signature, ni autorisation.*
