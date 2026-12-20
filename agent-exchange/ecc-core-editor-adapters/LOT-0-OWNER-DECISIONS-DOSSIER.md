# SXAG — Lot 0 : dossier consolidé des décisions propriétaire

**Système :** SXAG — SentinelX Agent Governance
**Dépôt :** `/home/anonymous/sentinelX`, branche `a4-arena`, HEAD `b763ca1c18160b76ea0683a1e88cfdf45eb1734a`
**Date :** 2026-12-10
**Contrat applicable :** `ECC-IMPLEMENTATION-CONTRACT-C8.md`, SHA-256 **`a7f9e07f2943f61497de7c4b7bcf9a6e617993fb096e8ac1459c8c32e0e36639`** (révision A1 du 2026-12-10), statut `OWNER APPROVED — A1 APPLIED`, méthode D5 : `D5-G`. Amendement appliqué : `ECC-IMPLEMENTATION-CONTRACT-C8-AMENDMENT-A1.md`, SHA-256 **`849013941a9963d536ca124944ad07b993e026ab54e9d897f60a016d1885cf34`**. Révisions précédentes, conservées comme référence historique : C8 M-1 `d51286c41f83e4c9720ef27e05aef07cc77e1c6fdd78d391867507712870ad02`, C8 initial `6bbdb1ac7b4bb3addea945faf523ec77eb22385b3102d1baacb4151be296c30c`
**Plan :** R8 `implementation-plan.md`, SHA-256 **`93c59d1aa441901163078c24059f6e19ca1cdf6f9ef9059b2b35bc7a44ac7d05`** (révision M-1 du 2026-12-10), statut `OWNER APPROVED`. Révision précédente : `a6f08ece5c4dfd1913b0cb9c99fd88efd5f72c93146410f8192a8426c58e0f6d`
**Nature :** dossier de décision et de suivi du Lot 0. Aucun code NetLab n'est modifié. Les 15 composants du Core sont suivis par Git sous `sxag/core/`, au commit `7247806046692b281eee58b774d68d6b38f89d0b`. Aucun push, aucun tag.
**Statut de ce dossier : `D5-G COMPLETE — LOT 0 ACCEPTED WITH RESERVATIONS` (mise à jour 2026-12-11).** Les huit arbitrages A1-1 à A1-8 sont enregistrés au §0, A1 est appliqué, les 15 composants sont figés par le commit `C`, et la vérification indépendante Copilot a rendu `PASS`. Les sept critères de C8 §7.1 sont satisfaits, avec deux réserves nommées (§12). À la date initiale du dossier (2026-12-10), le Lot 0 n'était pas encore accepté : l'acceptation est un acte du propriétaire, prononcé depuis.

> **Mise à jour post-acceptation (2026-12-11).** Le propriétaire a accepté le Lot 0 avec les deux réserves déclarées (D2 et rapport Copilot original non archivé), choisi la version `0.1.0`, formé le `core_release_id` et autorisé le Lot 1. Le Lot 1 a ensuite été accepté après la revue Copilot `PASS`. Les formulations « AWAITING OWNER ACCEPTANCE », « NON PRONONCÉ » et « aucune acceptation du Lot 0 » qui subsistent dans le corps du dossier décrivent l'état historique du 2026-12-10 ; elles ne sont plus l'état courant. Aucun push, tag ou release n'est créé par cette mise à jour.

**Ce que ce dossier n'est pas :** il ne crée aucune révision du contrat, n'approuve aucun digest et ne signe aucun invariant par procédé cryptographique.

---

## 0. Registre des décisions enregistrées (2026-12-10)

Source : décision propriétaire du 2026-12-10 approuvant l'ensemble des propositions du présent dossier. Aucune consultation générale nouvelle n'a eu lieu.

| Réf. | Objet | Décision enregistrée | Portée | Blocage levé ? |
|---|---|---|---|---|
| `OWNER/2026-12-10/D2` | Confinement du dépôt | Option A — `OWNER ACCEPTED WITH RESERVATION` ; risque résiduel du dépôt parent conservé ; complément A1-3 approuvé (confinement porté par le préfixe `sxag/`) | Preuves du §1 ; aucune modification supplémentaire de `.git/info/exclude` | Oui, avec réserve déclarée |
| `OWNER/2026-12-10/D5` | Inventaire du Core | Méthode `S1` retenue, puis remplacée par la méthode Git native `D5-G` (amendement A1) | §2.4 ; §12 ; C8 §2.4 révisé | **Oui** — commit `C` = `7247806046692b281eee58b774d68d6b38f89d0b`, recalcul indépendant Copilot `PASS` ; `version` non assignée |
| `OWNER/2026-12-10/A1` | Amendement A1 | Huit arbitrages A1-1 à A1-8 approuvés ; A1 appliqué à C8 ; aucun C9 créé | §11.4 ; C8 révisé | Non : `D5-G` reste à exécuter |
| `OWNER/2026-12-10/IDS` | Identifiants canoniques | 15 `id` et les 5 `kind` proposés au §3 approuvés | §3 ; aucun `sha256` définitif | Partiellement : noms figés, empreintes non |
| `OWNER/2026-12-10/INV` | 13 invariants | 13 approbations individuelles, texte de C8 §4.3, une entrée par invariant ; A1-5 confirme que l'approbation écrite suffit | §4.2 | Oui, sans signature cryptographique |
| `OWNER/2026-12-10/D14` | Implémenteur | Implémenteur : Freebuff ; reviewer indépendant : Copilot ; propriétaire : approbation et acceptation des jalons | §5.4 | Oui |
| `OWNER/2026-12-10/M1` | Cohérence documentaire | Corrections de libellé autorisées et appliquées | §6 | Oui |
| `OWNER/2026-12-10/D3D4` | Tuple | Non tranché dans cette décision | §7 | Sans effet avant le Lot 4B |

**Nature des approbations.** Ce sont des décisions du propriétaire consignées dans un document. Elles ne sont pas des signatures cryptographiques. Aucune clé, aucun certificat, aucune signature numérique n'a été produite, et aucune n'est revendiquée.

**Identité du modèle.** L'identifiant du modèle sous-jacent de Freebuff et de Copilot n'est pas exposé à l'agent. Il reste `NOT ESTABLISHED` ; le dossier ne l'invente pas.

---

## 1. D2 — Confinement du dépôt : huit points

### 1.0 Faits établis

| Fait | Constat mesuré |
|---|---|
| Dépôt parent | `/home/anonymous` **est** un dépôt Git : branche `master`, HEAD `1ebd94bfe01e0a209938832e96db6d2881fa0581`. Il contient le workspace et le Store |
| Workspace | `/home/anonymous/sentinelX`, racine Git réelle, aucun lien symbolique, ext4 `/dev/sda3` |
| Store | `/home/anonymous/sandbox/ECC-SentinelX`, sous le même dépôt parent |
| Données existantes | `~/.netlab` (bases Sentinel), `~/sandbox`, hors du dépôt `sentinelX` |
| Règles ajoutées | Trois lignes dans `/home/anonymous/.git/info/exclude` : `sentinelX/`, `sandbox/`, `.netlab/` (précédées de deux lignes de commentaire datées) |
| Fichier modifié | `.git/info/exclude` seulement : non versionné, non suivi, propre au poste, 3 règles + 2 lignes de commentaire ajoutées |
| Sauvegarde | `/tmp/home-git-exclude.backup-1796909257`, 269 octets, copie exacte du fichier avant modification, présente |
| Résultat `check-ignore` | `.git/info/exclude:11:sentinelX/` ; `:12:sandbox/` ; `:13:.netlab/` ; un fichier livré du Lot 0 est reconnu ignoré |
| Résultat `git add -n` (parent) | « Les chemins suivants sont ignorés : sandbox, sentinelX » — **aucun ajout** |
| Résultat `git status` (parent, filtré) | `-- sentinelX sandbox .netlab` → **sortie vide** ; total non filtré 214 entrées, aucune sous ces trois chemins |
| État du workspace | inchangé : 19 entrées `--porcelain`, empreinte `1b139172…`, HEAD `b763ca1…` |

### 1.1 Les huit points

| # | Exigence (C8 §8.2) | Preuve réellement obtenue | Résultat | Risque résiduel | Décision demandée |
|---|---|---|---|---|---|
| 1 | Racine Git exacte, relevée dans le workspace, jamais depuis `$HOME` | `git -C /home/anonymous/sentinelX rev-parse --show-toplevel` → `/home/anonymous/sentinelX` | **PASS** | Aucun | Prendre acte |
| 2 | Emplacement physique réel, liens symboliques résolus | `realpath` → `/home/anonymous/sentinelX` ; `findmnt -T` → `/dev/sda3` ext4 | **PASS** | Aucun | Prendre acte |
| 3 | Absence de dépôt parent inattendu au-dessus du workspace | Dépôt parent **présent** (`/home/anonymous`, `master`). Capture rendue impossible : `add -n` refusé, `status` filtré vide, `check-ignore` actif | **MITIGÉ** | La règle vit dans un fichier éditable par l'utilisateur ; un `git add -f` la contourne ; le dépôt parent reste un dépôt parent | **Choisir entre A et B (§1.2)** |
| 4 | Séparation des données existantes des sources du dépôt | `~/.netlab` et `~/sandbox` hors du dépôt `sentinelX` et exclus du dépôt parent | **PASS par exclusion** | Même limite qu'au point 3 : exclusion, pas déplacement physique | Prendre acte ou choisir B |
| 5 | Chemins autorisés en écriture, un par un | Un seul chemin utilisé : `agent-exchange/ecc-core-editor-adapters/`, livraisons documentaires | **PROPOSÉ** | Aucune liste approuvée à ce jour | **Valider la liste** |
| 6 | Sauvegarde avant toute écriture d'une des quatre catégories | Procédure définie : copie `tar` horodatée du répertoire cible dans `/tmp` avant la première écriture d'implémentation, Registry, manifeste ou preuve persistante. Aucune de ces écritures n'a eu lieu | **PROCÉDURE DÉFINIE, NON EXÉCUTÉE** | La procédure n'est pas encore prouvée par une exécution | **Valider la procédure** |
| 7 | Ajout sélectif, fichier par fichier | Procédure : `git add <chemin exact>` uniquement ; jamais `-A`. Aucun ajout exécuté | **PROPOSÉ** | Aucun ajout n'a encore eu lieu | **Valider la procédure** |
| 8 | Absence de `add -A`, `commit`, `push`, `reset`, `checkout`, `stash`, `clean` | Aucune de ces commandes exécutée pendant le Lot 0 | **PASS (constat)** | Dépend de la discipline, pas d'un verrou technique | **Valider la règle** |

### 1.2 Limite résiduelle de confinement, dite explicitement

Le point 3 n'est **pas** « aucun dépôt parent ». Il est « dépôt parent sans pouvoir de capture par défaut ». Trois différences concrètes :

1. La règle d'exclusion est un fichier local modifiable ; trois commandes (`git add -f`, suppression de la règle, `core.excludesFile` différent) la neutralisent.
2. `git add -A` reste interdit par procédure, pas par le système.
3. Le Store reste physiquement dans `/home/anonymous`, donc dans le même dépôt parent par nature.

### 1.3 Décision demandée : A ou B

| Option | Contenu | Coût | Effet sur D2 |
|---|---|---|---|
| **A — Accepter la mitigation actuelle** | Règles d'exclusion locales + procédures des points 5 à 8 validées. D2 est réputée conforme sous réserve déclarée | Nul : déjà en place | D2 = `VALIDATED WITH RESERVATION` ; les écritures des quatre catégories restent soumises aux autres conditions |
| **B — Exiger un isolement plus strict** | Workspace et Store déplacés hors de tout dépôt parent (clone indépendant, ou répertoire hors `/home/anonymous`). Décision d'emplacement propriétaire | Déplacement de fichiers, mise à jour des chemins, nouvelle preuve D2 sur huit points | D2 = `VALIDATED` sans réserve de capture |

**Recommandation technique, non décisionnelle :** l'option A suffit à empêcher une capture accidentelle, seule situation que D2 vise selon R8 §5.1 (« un fichier non suivi peut être embarqué par accident dans un dépôt parent »). L'option B supprime aussi la capture volontaire.

**Décision enregistrée (2026-12-10, `OWNER/2026-12-10/D2`) : option A — `OWNER ACCEPTED WITH RESERVATION`.**

Conséquences enregistrées :

1. D2 n'est **pas** déclaré sans réserve. Le libellé exact est `OWNER ACCEPTED WITH RESERVATION`.
2. Le risque résiduel du dépôt parent `/home/anonymous` est conservé tel quel : `git add -f`, suppression de la règle ou `core.excludesFile` différent neutralisent l'exclusion.
3. `.git/info/exclude` n'est **pas** modifié davantage ; les trois règles et la sauvegarde `/tmp/home-git-exclude.backup-1796909257` restent en l'état.
4. Les procédures des points 5 à 8 sont validées comme règles de travail : un seul chemin d'écriture (`agent-exchange/ecc-core-editor-adapters/`), sauvegarde `tar` horodatée avant la première écriture d'implémentation, `git add <chemin exact>` seulement, jamais `-A`.
5. `INV-13` reste satisfait : D2 est validé et daté avant toute écriture des quatre catégories.

---

## 2. D5 — Snapshot immuable et manifeste

**Section partiellement historique.** Les §2.1 à §2.3 décrivent la méthode `S1` par image Btrfs. L'amendement A1 la remplace : elles restent comme trace, ne portent plus d'obligation et ne demandent plus de décision d'administrateur. La méthode active est au §2.4.

### 2.1 Faits mesurés

| Fait | Mesure |
|---|---|
| Système de fichiers du Store | **ext4** (`/dev/sda3`, monté sur `/home`). `/` est aussi ext4 (`/dev/sda2`) |
| btrfs | **Aucun** montage btrfs (`findmnt -t btrfs` → vide). `btrfs-progs` v6.6.3 présent, sans système de fichiers btrfs : `btrfs subvolume list /home` → `not a btrfs filesystem` |
| ZFS | **Absent** (`command -v zfs` → rien) |
| LVM | `lvcreate` présent ; `lsblk` ne montre **aucun groupe de volumes ni volume logique** (`sda1/sda2/sda3`, `nvme0n1p1` sont des partitions) |
| Snapshot de volume | Impossible sans privilèges d'administration |
| Système de fichiers en lecture seule par nature | `mksquashfs` disponible ; montage de l'image refusé : « échec de configuration du périphérique de bouclage ». Le périphérique de bouclage exige des privilèges |
| Espaces de noms non privilégiés | `unshare -Ur -m` fonctionne (`mount -t tmpfs` réussit), mais un tmpfs est inscriptible : aucune propriété `ro` attachée à l'objet |
| Drapeau immuable ext4 | `chattr +i` → « Opération non permise » : exige `CAP_LINUX_IMMUTABLE` |
| `fs-verity` | Outil absent ; l'activation exige des privilèges |
| Second périphérique | `/mnt/ssd` (`nvme0n1p1`) est aussi ext4 : pas plus de snapshot |
| Résolution sécurisée | **Disponible et démontrée** : `openat2` (syscall 437), `RESOLVE_BENEATH` + `RESOLVE_NO_SYMLINKS` + `RESOLVE_NO_XDEV`, 15/15 sources ouvertes, évasions refusées |

**Conclusion :** aucun mécanisme dont la propriété de lecture seule est attachée à l'objet snapshot n'est disponible sur cet environnement, sans privilèges d'administration. C8 §2.4.8 rejette l'option de montage `ro`, les permissions POSIX et un test d'écriture refusé. **D5 = `BLOCKED`.** Aucun digest n'est approuvé et aucun manifeste n'existe.

**Décision enregistrée (2026-12-10, `OWNER/2026-12-10/D5`) : méthode `S1` retenue** — image Btrfs dédiée, préparée et montée par un administrateur, sans repartitionner le disque. La procédure exacte est au §2.3. **L'image n'existe pas.** Aucune commande d'administration n'a été lancée, aucun `sudo` n'a été utilisé, aucune élévation n'a été demandée. D5 restait `BLOCKED` à cette date ; l'amendement A1 a remplacé cette méthode (§2.4, §12).

### 2.2 Solutions réellement envisageables

| # | Solution | Ce qu'elle apporte | Ressources et privilèges requis | Délai de preuve |
|---|---|---|---|---|
| S1 | Volume btrfs dédié, hébergé dans un fichier image **monté par l'administrateur** | Méthode de référence de C8 : `btrfs subvolume snapshot -r`, `btrfs property get <snap> ro` → `ro=true`, snapshots source et final traçables | Création de l'image : `mkfs.btrfs` sur un fichier de quelques centaines de Mo. Montage : **privilèges d'administration** (bouclage + montage). Espace disque : 97 % de `/home` est utilisé, **15 Go libres** — prévoir un volume sur `/mnt/ssd` ou un disque externe | Une session d'administration : création, montage, un snapshot, une vérification `ro` |
| S2 | Partition btrfs dédiée, formatée par l'administrateur | Même garanties, sans fichier image ni bouclage | **Privilèges d'administration**, une partition libre (aucune ne l'est aujourd'hui), sauvegarde préalable | Une session d'administration |
| S3 | Environnement dédié mis à disposition (machine, conteneur privilégié, VM) avec btrfs et les droits nécessaires | Isole aussi le risque de capture du point 3 : le workspace peut y être recréé hors de tout dépôt parent | Accès à un second environnement ; mêmes besoins btrfs ; transport des 22 fichiers du Store (copie, pas déplacement) | Une session de mise en place |
| S4 | Autre mécanisme démontrant les mêmes garanties que C8 §2.4.8 | À évaluer par le propriétaire et l'administrateur ; le contrat admet un mécanisme équivalent **seulement** s'il satisfait les quatre contrôles de §2.4.8 (identité du snapshot, `ro` réelle sur l'objet, absence de voie ordinaire de modification, contrôle des montages alternatifs) | Dépend du mécanisme choisi ; toute variante fondée sur une option de montage `ro` est déjà rejetée | À définir après choix |

**Ce qui n'est pas demandé au propriétaire :** approuver un digest non vérifié, approuver un manifeste partiel, ou accepter le contournement du snapshot.

**Ce qui est demandé au propriétaire :** choisir S1, S2, S3 ou S4, et fournir l'accès administratif correspondant. Après quoi les preuves D5 se produisent en une séquence courte : snapshot source `-r`, copie indépendante vérifiée octets/tailles/SHA-256, snapshot final `-r`, digest RFC 8785, recalcul par un tiers distinct.

### 2.3 Procédure administrateur — méthode S1 (image Btrfs dédiée)

**État : `NOT EXECUTED`.** Procédure destinée à l'administrateur. L'agent ne l'exécute pas : elle exige le droit de monter un périphérique de bouclage.

**Emplacement.** `/mnt/ssd/sxag-core-2026-12-10.btrfs`. Motifs : `/mnt/ssd` (`/dev/nvme0n1p1`, ext4) a **41 Go libres** ; `/home` est à **97 %** (15 Go libres) et ne doit pas porter l'image. Le Store occupe **396 Ko** pour 22 fichiers.

**Taille nécessaire.** Image de **1 GiB**. Le minimum Btrfs est d'environ 114 MiB ; 1 GiB couvre la source, la copie et deux snapshots en lecture seule avec une marge large. Ne pas descendre sous 256 MiB.

| # | Étape | Commande exacte (administrateur) | Preuve à conserver |
|---|---|---|---|
| 1 | Créer le fichier image | `fallocate -l 1G /mnt/ssd/sxag-core-2026-12-10.btrfs` | `ls -l`, `df -h /mnt/ssd` avant et après |
| 2 | Formater en Btrfs | `mkfs.btrfs -L SXAG-CORE /mnt/ssd/sxag-core-2026-12-10.btrfs` | Sortie complète, UUID du système de fichiers |
| 3 | Point de montage | `mkdir -p /srv/sxag-core` puis `mount -o loop,noatime /mnt/ssd/sxag-core-2026-12-10.btrfs /srv/sxag-core` | `findmnt -T /srv/sxag-core -o TARGET,SOURCE,FSTYPE,OPTIONS` |
| 4 | Sous-volume source | `btrfs subvolume create /srv/sxag-core/src` | `btrfs subvolume list /srv/sxag-core` |
| 5 | Copier les 22 fichiers, sans lien symbolique | `cp -a --reflink=never /home/anonymous/sandbox/ECC-SentinelX/. /srv/sxag-core/src/` puis `sync` | `find /srv/sxag-core/src -type f \| wc -l` = **22** ; `find /srv/sxag-core/src -type l` = 0 |
| 6 | Vérifier la couverture des 15 composants | Boucle sur les 15 chemins exacts du §3 : `for f in SENTINELX-COMPLIANCE.md LICENSE NOTICE.md README.md agents/code-reviewer.md agents/python-reviewer.md agents/security-reviewer.md agents/build-error-resolver.md skills/verification-loop/SKILL.md skills/security-review/SKILL.md skills/tdd-workflow/SKILL.md rules/python-sentinelx.md templates/LOT-PLAN-TEMPLATE.md templates/REVIEW-REPORT-TEMPLATE.md templates/VERIFICATION-REPORT-TEMPLATE.md; do test -f "/srv/sxag-core/src/$f" \|\| echo "MANQUANT $f"; done` | Aucune ligne `MANQUANT` ; liste des 15 chemins |
| 7 | Snapshot source en lecture seule | `btrfs subvolume snapshot -r /srv/sxag-core/src /srv/sxag-core/snap-src-20261210` | `btrfs subvolume show /srv/sxag-core/snap-src-20261210` |
| 8 | Preuve `ro` attachée à l'objet | `btrfs property get -ts /srv/sxag-core/snap-src-20261210 ro` | Sortie exacte `ro=true` |
| 9 | Preuve de refus d'écriture par le noyau | `touch /srv/sxag-core/snap-src-20261210/PREUVE` puis `rm /srv/sxag-core/snap-src-20261210/LICENSE` | Les deux échouent : `Read-only file system` ; `LICENSE` toujours présent |
| 10 | Contrôle des sous-volumes et des montages alternatifs | `btrfs subvolume list -a /srv/sxag-core` ; `findmnt -R /srv/sxag-core` ; `mount \| grep -i sxag` ; `lsblk -f` | Un seul point de montage inscriptible ; le snapshot apparaît en `-r` ; aucun second montage |
| 11 | Inventaire et empreintes sur le snapshot source | `cd /srv/sxag-core/snap-src-20261210 && find . -type f -print0 \| sort -z \| xargs -0 sha256sum` | Fichier de 22 empreintes |
| 12 | Copie indépendante depuis le snapshot | `btrfs subvolume create /srv/sxag-core/src-final` puis `cp -a --reflink=never /srv/sxag-core/snap-src-20261210/. /srv/sxag-core/src-final/` | Tailles et `sha256sum` des deux arbres comparés |
| 13 | Snapshot final en lecture seule | `btrfs subvolume snapshot -r /srv/sxag-core/src-final /srv/sxag-core/snap-final-20261210` ; `btrfs property get -ts /srv/sxag-core/snap-final-20261210 ro` | `ro=true` pour le snapshot final |
| 14 | Recalcul indépendant | Un tiers distinct de l'implémenteur recalcule les 15 `sha256` sur `/srv/sxag-core/snap-final-20261210` et compare à l'étape 11 | Rapport du tiers : identique ou écart |
| 15 | Démontage | `umount /srv/sxag-core` ; `losetup -d` si un périphérique subsiste ; `sha256sum /mnt/ssd/sxag-core-2026-12-10.btrfs` | `findmnt -T /srv/sxag-core` vide ; empreinte de l'image |
| 16 | Conservation des preuves | Copier les sorties des étapes 1 à 15 dans `agent-exchange/ecc-core-editor-adapters/evidence/d5-20261210/` ; garder l'image | Empreinte de l'image, UUID, `property get`, table des montages, 22 empreintes |

**Ce que cette procédure produit pour D5 :**

1. Un snapshot dont la lecture seule est attachée à l'objet (`ro=true`), pas à une option de montage.
2. Un inventaire des 15 composants avec `{id, kind, source, sha256}` figé sur un arbre immuable.
3. Un digest agrégé recalculable, donc vérifiable par un tiers.

**Ce que l'agent fera après l'exécution :** calculer les 15 `sha256` définitifs depuis `snap-final-20261210`, produire le digest RFC 8785, remplir la colonne SHA-256 du §3. Aucune de ces valeurs n'est produite avant.

**Limites, dites explicitement :**

- L'image vit sur ext4 ; sa protection repose sur le snapshot Btrfs interne et sur la conservation du fichier image, pas sur l'immuabilité du support.
- Si l'image change après l'étape 15, l'empreinte de l'image change : la conserver et la comparer suffit à le détecter.
- Un accès administrateur peut toujours contourner `ro` ; C8 §2.4.8 accepte cette limite pour tout mécanisme non matériel.
- Les étapes 12 et 14 exigent une personne ou un agent distinct de l'implémenteur, sinon `IC-G5` s'applique et le résultat reste `BLOCKED`.
### 2.4 Méthode retenue après A1 — `D5-G`, contenu identifié par un commit Git

**Statut : méthode approuvée, exécution `DONE` le 2026-12-10 sur le commit `7247806` (§12).** Les §2.1 à §2.3 restent dans ce dossier comme trace de la méthode `S1`. Elles ne portent plus d'obligation : l'amendement A1 les remplace.

| # | Étape `D5-G` | Commande | État |
|---|---|---|---|
| 1 | Vérifier racine, remote, format d'objet | `git rev-parse --show-toplevel` ; `git remote get-url origin` ; `git rev-parse --show-object-format` | Fait |
| 2 | Résoudre le commit `C` | `git rev-parse --verify "<ref>^{commit}"` | Fait depuis le 2026-12-10 : `7247806046692b281eee58b774d68d6b38f89d0b` |
| 3 | Refuser un clone partiel | `git rev-list --objects --missing=print "$C" \| grep -c '^?'` = `0` | Non exécuté |
| 4 | Lister le périmètre | `git ls-tree -r -z "$C" -- sxag/core` | Fait sur un arbre temporaire : 15 lignes |
| 5 | Contrôler compte, modes, liens, submodules | 15 lignes, toutes `100644 blob` | Fait sur un arbre temporaire |
| 6 | Calculer les 15 `sha256` | `git cat-file blob "$C:sxag/core/<source>" \| sha256sum` | Fait sur un arbre temporaire |
| 7 | Écrire manifeste et descripteur | manifeste candidat seulement | Partiel : descripteur impossible sans `commit` |
| 8 | Recalcul indépendant | Copilot, clone neuf, `git cat-file` | Non exécuté |

**Aucun privilège, aucun montage, aucune image disque.** Le dépôt conserve son format Git natif (`sha1`) ; aucun passage à Git SHA-256 n'est demandé. Le manifeste ne contient aucun hash Git : il contient 15 SHA-256 calculés séparément. Le commit est consigné dans le descripteur, jamais dans le manifeste.

**Limite déclarée.** Git n'est pas une protection physique contre la réécriture d'historique. Un acteur qui peut réécrire l'historique produit un autre commit. La garantie est la détection par comparaison de `C` consigné, jamais l'empêchement (`IC-P26`).

---

## 3. Proposition des 15 identifiants canoniques

**Statut de cette section : `OWNER APPROVED`.** Les 15 `id` et les cinq `kind` sont approuvés. Les `sha256` de la colonne sont mesurés sur l'arbre de travail et contrôlés contre un arbre Git temporaire (§11.5) ; ils ne sont pas opposables, parce que `D5-G` exige une lecture depuis les objets d'un commit `C`, et que ce commit n'existe pas.

**Schéma proposé, à valider ou corriger :** `sx-<classe>-<nom>`, ASCII minuscules, tirets simples, sans espace. **Liste close de `kind` proposée :** `root-document`, `agent`, `skill`, `rule`, `template`.

| # | ID proposé | Kind proposé | Source exacte | SHA-256 | Justification (rôle dans le Core) | Référence |
|---|---|---|---|---|---|---|
| 1 | `sx-doc-compliance` | `root-document` | `SENTINELX-COMPLIANCE.md` | `MESURÉ — NON OPPOSABLE (§11.5)` | Unique source de conformité ECC, subordonnée à SentinelX | R8 §5 l. 157 ; C8 §2.1, §2.2 l. 192 |
| 2 | `sx-doc-license` | `root-document` | `LICENSE` | `MESURÉ — NON OPPOSABLE (§11.5)` | Licence d'origine, condition de provenance | R8 §5 l. 157 ; C8 §2.2 l. 193 |
| 3 | `sx-doc-notice` | `root-document` | `NOTICE.md` | `MESURÉ — NON OPPOSABLE (§11.5)` | Provenance, commit amont épinglé, détail des modifications | R8 §5 l. 157 ; C8 §2.2 l. 194 |
| 4 | `sx-doc-readme` | `root-document` | `README.md` | `MESURÉ — NON OPPOSABLE (§11.5)` | Inventaire de référence, structure du Store | R8 §5 l. 157 ; C8 §2.2 l. 195 |
| 5 | `sx-agent-code-reviewer` | `agent` | `agents/code-reviewer.md` | `MESURÉ — NON OPPOSABLE (§11.5)` | Procédure de revue de code, rôle reviewer | R8 §5 l. 157 ; C8 §2.2 l. 196 |
| 6 | `sx-agent-python-reviewer` | `agent` | `agents/python-reviewer.md` | `MESURÉ — NON OPPOSABLE (§11.5)` | Revue Python propre à SentinelX | R8 §5 l. 157 ; C8 §2.2 l. 197 |
| 7 | `sx-agent-security-reviewer` | `agent` | `agents/security-reviewer.md` | `MESURÉ — NON OPPOSABLE (§11.5)` | Revue de sécurité, contrôles DEC-05 et permissions | R8 §5 l. 157 ; C8 §2.2 l. 198 |
| 8 | `sx-agent-build-error-resolver` | `agent` | `agents/build-error-resolver.md` | `MESURÉ — NON OPPOSABLE (§11.5)` | Diagnostic d'erreurs Python sans installation d'outil | R8 §5 l. 157 ; C8 §2.2 l. 199 |
| 9 | `sx-skill-verification-loop` | `skill` | `skills/verification-loop/SKILL.md` | `MESURÉ — NON OPPOSABLE (§11.5)` | Boucle de vérification C09 : `HOME` temporaire, `umask 022`, venv, `pytest` ciblé | R8 §5 l. 157 ; C8 §2.2 l. 200 |
| 10 | `sx-skill-security-review` | `skill` | `skills/security-review/SKILL.md` | `MESURÉ — NON OPPOSABLE (§11.5)` | Checklist de sécurité applicable aux livraisons | R8 §5 l. 157 ; C8 §2.2 l. 201 |
| 11 | `sx-skill-tdd-workflow` | `skill` | `skills/tdd-workflow/SKILL.md` | `MESURÉ — NON OPPOSABLE (§11.5)` | Cycle TDD adapté, sans automatisme décisionnel | R8 §5 l. 157 ; C8 §2.2 l. 202 |
| 12 | `sx-rule-python-sentinelx` | `rule` | `rules/python-sentinelx.md` | `MESURÉ — NON OPPOSABLE (§11.5)` | Règles Python de SentinelX : `print`, `sqlite3`, `risk_score`, typage | R8 §5 l. 157 ; C8 §2.2 l. 203 |
| 13 | `sx-template-lot-plan` | `template` | `templates/LOT-PLAN-TEMPLATE.md` | `MESURÉ — NON OPPOSABLE (§11.5)` | Plan de lot réutilisable, traçabilité des livrables | R8 §5 l. 157 ; C8 §2.2 l. 204 |
| 14 | `sx-template-review-report` | `template` | `templates/REVIEW-REPORT-TEMPLATE.md` | `MESURÉ — NON OPPOSABLE (§11.5)` | Format de rapport de revue, reviewer distinct | R8 §5 l. 157 ; C8 §2.2 l. 205 |
| 15 | `sx-template-verification-report` | `template` | `templates/VERIFICATION-REPORT-TEMPLATE.md` | `MESURÉ — NON OPPOSABLE (§11.5)` | Format de rapport de vérification, preuves résolvables | R8 §5 l. 157 ; C8 §2.2 l. 206 |

**Questions soumises — réponses enregistrées (2026-12-10, `OWNER/2026-12-10/IDS`) :**

| # | Question | Réponse enregistrée |
|---|---|---|
| 1 | Schéma `sx-<classe>-<nom>` retenu ? | **Oui, retenu sans modification** |
| 2 | Liste close des cinq `kind` retenue ? | **Oui** : `root-document`, `agent`, `skill`, `rule`, `template` |
| 3 | Les 15 `id` acceptés, corrigés ou renommés ? | **Les 15 acceptés tels quels** ; aucune correction, aucun renommage |
| 4 | Statut des identifiants | **`OWNER APPROVED`** pour les 15 `id` et les 5 `kind`. Les `sha256` restent `NON CALCULÉ` |

**Conséquence :** les noms canoniques sont désormais fixés par décision, pas par convention d'agent. L'inventaire opposable reste incomplet : les empreintes définitives exigent le commit `C`. **Aucun `sha256` définitif n'est calculé ici.**

**Ne pas confondre :** cette proposition n'est ni un manifeste, ni une décision D5. Elle ne devient un inventaire qu'après validation propriétaire **et** production des empreintes depuis un snapshot final protégé.

---

## 4. Matrice unique des 13 invariants

Texte repris de C8 §4.3, mot pour mot. Responsable de la signature : le **propriétaire** seul (C8 `IC-I4`, `IC-I5`, rôle 5 ; `IC-G3`). Une approbation générale — y compris celle de C8 — ne vaut pas signature individuelle (`IC-I5`, `IC-G1`).

| ID | Formulation exacte (C8 §4.3) | Preuve exigée | Responsable de la signature | État actuel | Décision attendue |
|---|---|---|---|---|---|
| INV-1 | Le Store est la seule source normative. Aucun Renderer, Registry ou outil ne modifie son contenu. | Inventaire du Store identique avant/après une opération ; `git diff` nul sur les sources ECC | Propriétaire | `NOT SIGNED` | Signer ou refuser |
| INV-2 | Tout composant est référencé par son ID canonique, jamais copié comme autorité concurrente. | Manifeste D5 : `id` unique par composant ; aucune copie d'autorité | Propriétaire | `NOT SIGNED` | Signer ou refuser |
| INV-3 | La Normalization Layer ne persiste aucune donnée. Elle recalcule depuis le snapshot courant. | Hash de vue identique sur deux runs ; aucun fichier créé | Propriétaire | `NOT SIGNED` | Signer ou refuser |
| INV-4 | Le Registry est passif et déclaratif. Il ne pousse pas de règles, ne déclenche pas d'action, n'exige aucun daemon. | Registry lisible sans démon actif ; aucune écriture déclenchée | Propriétaire | `NOT SIGNED` | Signer ou refuser |
| INV-5 | Une capacité `UNSUPPORTED` produit un refus explicite. Jamais de fallback silencieux. | Refus R02 exécuté, résultat `UNSUPPORTED`, aucun trafic | Propriétaire | `NOT SIGNED` | Signer ou refuser |
| INV-6 | Aucune règle SentinelX n'est affaiblie pour la compatibilité d'un Renderer. | Diff de règles vide ; aucune suppression de règle dans un rendu | Propriétaire | `NOT SIGNED` | Signer ou refuser |
| INV-7 | Toute propagation normative rend les adapters concernés `PENDING`/`STALE` jusqu'à revue et preuve. | Événement de propagation ; état `STALE` correct | Propriétaire | `NOT SIGNED` | Signer ou refuser |
| INV-8 | C09 est obligatoire. `N/A` est interdit tant qu'aucun critère objectif approuvé n'est établi. | Run avec `HOME` temporaire, `umask 022`, venv, `pytest` ciblé ; aucune exception C09 | Propriétaire | `NOT SIGNED` | Signer ou refuser |
| INV-9 | Aucune activation sans gate fail-closed, revue indépendante et autorisation propriétaire limitée au tuple. | Gate : refus sans autorisation ; `activation_authorization_ref` enregistré | Propriétaire | `NOT SIGNED` | Signer ou refuser |
| INV-10 | Périmètre produit : Windows et Linux. Une preuve Linux ne vaut pas preuve Windows ; Windows non testé reste `NOT TESTED`. | Statut Windows `NOT TESTED` dans chaque livrable | Propriétaire | `NOT SIGNED` | Signer ou refuser |
| INV-11 | Deux autorisations distinctes : `test_authorization_ref` permet seulement des tests non activants sur le tuple pilote ; `activation_authorization_ref` n'existe qu'après 4B, Harness complet, revue et décision propriétaire, puis gate du Lot 6. L'une ne vaut jamais l'autre. | Deux références distinctes tracées ; `test_authorization_ref` seul → activation refusée | Propriétaire | `NOT SIGNED` | Signer ou refuser |
| INV-12 | Le rollback restaure l'état du runtime. Il ne supprime ni le Registry, ni un événement, ni une preuve. Un rollback incomplet est `PARTIAL`, jamais `SUCCESS`. | Inventaire de rollback identique ; aucun événement ni preuve supprimé | Propriétaire | `NOT SIGNED` | Signer ou refuser |
| INV-13 | Aucune écriture d'implémentation, de Registry, de manifest ou de preuve persistante ne commence avant validation du confinement du workspace (D2, §5.1 du plan). | D2 validée et datée avant la première écriture ; aucune écriture des quatre catégories avant | Propriétaire | `NOT SIGNED` | Signer ou refuser |

**Bilan avant décision : 13 lignes, 13 `NOT SIGNED`.** Le tableau du §4.1 garde l'état mesuré au Lot 0, avant la décision propriétaire.

### 4.2 Registre des approbations individuelles (2026-12-10)

Décision `OWNER/2026-12-10/INV`. Texte repris mot pour mot de C8 §4.3. Une entrée par invariant ; aucune approbation groupée (`IC-I4`, `IC-I5`).

| ID | Texte exact approuvé (C8 §4.3) | Référence d'approbation | État |
|---|---|---|---|
| INV-1 | Le Store est la seule source normative. Aucun Renderer, Registry ou outil ne modifie son contenu. | `OWNER/2026-12-10/INV/1` | `OWNER APPROVED` |
| INV-2 | Tout composant est référencé par son ID canonique, jamais copié comme autorité concurrente. | `OWNER/2026-12-10/INV/2` | `OWNER APPROVED` |
| INV-3 | La Normalization Layer ne persiste aucune donnée. Elle recalcule depuis le snapshot courant. | `OWNER/2026-12-10/INV/3` | `OWNER APPROVED` |
| INV-4 | Le Registry est passif et déclaratif. Il ne pousse pas de règles, ne déclenche pas d'action, n'exige aucun daemon. | `OWNER/2026-12-10/INV/4` | `OWNER APPROVED` |
| INV-5 | Une capacité `UNSUPPORTED` produit un refus explicite. Jamais de fallback silencieux. | `OWNER/2026-12-10/INV/5` | `OWNER APPROVED` |
| INV-6 | Aucune règle SentinelX n'est affaiblie pour la compatibilité d'un Renderer. | `OWNER/2026-12-10/INV/6` | `OWNER APPROVED` |
| INV-7 | Toute propagation normative rend les adapters concernés `PENDING`/`STALE` jusqu'à revue et preuve. | `OWNER/2026-12-10/INV/7` | `OWNER APPROVED` |
| INV-8 | C09 est obligatoire. `N/A` est interdit tant qu'aucun critère objectif approuvé n'est établi. | `OWNER/2026-12-10/INV/8` | `OWNER APPROVED` |
| INV-9 | Aucune activation sans gate fail-closed, revue indépendante et autorisation propriétaire limitée au tuple. | `OWNER/2026-12-10/INV/9` | `OWNER APPROVED` |
| INV-10 | Périmètre produit : Windows et Linux. Une preuve Linux ne vaut pas preuve Windows ; Windows non testé reste `NOT TESTED`. | `OWNER/2026-12-10/INV/10` | `OWNER APPROVED` |
| INV-11 | Deux autorisations distinctes : `test_authorization_ref` permet seulement des tests non activants sur le tuple pilote ; `activation_authorization_ref` n'existe qu'après 4B, Harness complet, revue et décision propriétaire, puis gate du Lot 6. L'une ne vaut jamais l'autre. | `OWNER/2026-12-10/INV/11` | `OWNER APPROVED` |
| INV-12 | Le rollback restaure l'état du runtime. Il ne supprime ni le Registry, ni un événement, ni une preuve. Un rollback incomplet est `PARTIAL`, jamais `SUCCESS`. | `OWNER/2026-12-10/INV/12` | `OWNER APPROVED` |
| INV-13 | Aucune écriture d'implémentation, de Registry, de manifest ou de preuve persistante ne commence avant validation du confinement du workspace (D2, §5.1 du plan). | `OWNER/2026-12-10/INV/13` | `OWNER APPROVED` |

**Bilan après décision : 13 entrées, 13 `OWNER APPROVED`, 0 signature cryptographique, 0 signature inventée.** Les approbations sont des décisions écrites, pas des signatures numériques. C8 `IC-I4` exige treize signatures : le dossier constate la forme retenue, une approbation individuelle consignée, et laisse au propriétaire le soin de dire si une signature cryptographique est requise en plus. Le reviewer indépendant peut le vérifier. **A1-5 tranche la question :** l'approbation écrite individuelle suffit ; aucune signature cryptographique n'est exigée, et aucune n'est inventée.

---

## 5. D14 — Désignation de l'implémenteur

### 5.1 Responsabilité exacte prévue par D14

| Élément | Contenu (C8 §12.2 ligne D14, §11 condition 8) |
|---|---|
| Responsable de la décision | Propriétaire |
| Premier jalon où elle est nécessaire | Lot 1, **script de digest inclus** |
| Ce qu'elle bloque | Démarrage du Lot 1 et tout lot de code |
| Preuve attendue | **Rôle, périmètre, dates** |

L'implémenteur est le rôle 1 de C8 §8.4. Il ne peut pas s'auto-accepter, approuver une exception, ni être reviewer de son propre périmètre.

### 5.2 Compétences et conditions requises

1. Python 3.11+ **stdlib uniquement** pour le Lot 1 (hachage, sérialisation canonique).
2. RFC 8785 (JCS) : sérialisation canonique reproductible octet par octet.
3. Discipline de preuve : commande exacte, sortie, code retour, `evidence_ref`.
4. Linux, sans réseau, sans installation d'outil.
5. Lecture seule du Store ; aucune réécriture de ses sources.
6. Séparation des rôles : l'implémenteur ne révise pas son propre périmètre (`IC-G5`).
7. Capacité à consigner des preuves datées et attribuables (`IC-G2`, `IC-G4`).

### 5.3 Candidats déjà disponibles

| Candidat | Nature | Avantages | Limites |
|---|---|---|---|
| **C1 — Propriétaire (humain)** | Rôle 5 | Autorité, connaissance du produit, peut trancher les cas ambigus | Cumul de rôles : s'il implémente, il ne peut pas être reviewer ; la revue indépendante reste nécessaire. Charge de travail |
| **C2 — Agent Buffy (Freebuff)** | Agent déjà utilisé pour les livrables documentaires du Lot 0 | Connaît C8, a produit les preuves D2/D5, a démontré `openat2` et les mesures d'empreintes. Disponible immédiatement | Ne peut jamais réviser son propre périmètre → exige un reviewer distinct, sinon `IC-G5` : capacité `BLOCKED`. Aucune signature, aucune acceptation |
| **C3 — Copilot CLI** | Agent ayant produit la contre-revue indépendante du 2026-12-08 | Position d'indépendance déjà établie vis-à-vis du producteur | S'il devient implémenteur, il perd cette position pour le même périmètre. Capacité d'exécution dans ce dépôt `NOT TESTED`. Un seul reviewer disponible face à un seul implémenteur → `IC-G5` |
| **C4 — Aucun candidat désigné** | État actuel | — | `D14 = OPEN` : le Lot 1 ne peut pas démarrer. Aucun contournement |

### 5.4 Décision propriétaire nécessaire

**Décision enregistrée (2026-12-10, `OWNER/2026-12-10/D14`) :**

| Rôle | Titulaire | Portée |
|---|---|---|
| Implémenteur | **Freebuff** | Lot 1 : manifeste, `core_release_id`, script de digest, dans le périmètre autorisé |
| Reviewer indépendant | **Copilot** | Revue du travail de Freebuff ; ne révise pas son propre périmètre |
| Propriétaire | **Le propriétaire** | Approbation et acceptation des jalons ; signature des invariants ; autorisation de chaque lot |

**Séparation des rôles :** l'implémenteur et le reviewer sont deux acteurs distincts. `IC-G5` est satisfait sur le principe. La désignation ne prouve pas la capacité d'exécution de Copilot dans ce dépôt : elle reste `NOT TESTED`.

**Éléments non couverts :**

- Le **périmètre de fichiers** exact du Lot 1 n'est pas encore écrit ; il doit l'être avant la première écriture.
- Les **dates** d'exécution ne sont pas fixées.
- L'**identité du modèle** sous-jacent de Freebuff et de Copilot n'est pas exposée à l'agent : `NOT ESTABLISHED`. Le dossier ne la déclare pas.

**Conséquence :** D14 est enregistrée. Le Lot 1 reste fermé par les autres conditions du §8.1.

---

## 6. M-1 — Cohérence documentaire : corrections minimales proposées

**APPLIQUÉ le 2026-12-10** (décision `OWNER/2026-12-10/M1`). Libellés corrigés, aucune règle normative ni aucun critère d'acceptation modifié. Aucune approbation déjà donnée n'a été redemandée.

| Document | Empreinte avant | Empreinte après |
|---|---|---|
| C8 | `6bbdb1ac7b4bb3addea945faf523ec77eb22385b3102d1baacb4151be296c30c` | `d51286c41f83e4c9720ef27e05aef07cc77e1c6fdd78d391867507712870ad02` |
| R8 | `a6f08ece5c4dfd1913b0cb9c99fd88efd5f72c93146410f8192a8426c58e0f6d` | `93c59d1aa441901163078c24059f6e19ca1cdf6f9ef9059b2b35bc7a44ac7d05` |

Les empreintes antérieures restent citées : C8 les porte dans son pied de page, R8 garde son texte, et ce dossier les conserve comme références historiques. Les numéros de ligne du tableau §6.2 sont périmés après les insertions ; le tableau §6.3 donne les remplacements réellement effectués.

### 6.1 Libellés obsolètes constatés

| Document | Emplacement | Libellé actuel | Contredit |
|---|---|---|---|
| C8 | ligne 3 (en-tête) | `PROPOSED — READY FOR FINAL TARGETED REVIEW` | Décision `OWNER APPROVED — WITH D5 RESERVATION` |
| C8 | §12.1 l. 990 | `PROPOSED — READY FOR FINAL TARGETED REVIEW ; approbation propriétaire en attente` | idem |
| C8 | §12.1 l. 992 | `Implémentation ECC — NON AUTORISÉE` | Implémentation SXAG autorisée sous conditions de lot |
| C8 | §12.3 l. 1075 | `Statut PROPOSED conservé` | idem |
| C8 | Annexe A l. 1111 | `PROPOSED — READY FOR FINAL TARGETED REVIEW` | idem |
| C8 | Annexe A l. 1120 | `Implémentation ECC — NON AUTORISÉE` | idem |
| C8 | pied de page l. 1174 | `Statut : PROPOSED… Implémentation : non autorisée` | idem |
| R8 | ligne 3 | `Statut du plan : PENDING OWNER APPROVAL` | D1 `OWNER APPROVED` |
| R8 | §tableau l. 30 | `PENDING OWNER APPROVAL` | idem |
| R8 | pied de page l. 943 | `Statut du plan : PENDING OWNER APPROVAL` | idem |

### 6.2 Corrections minimales proposées

| # | Fichier | Ligne | Remplacement proposé |
|---|---|---|---|
| 1 | C8 | 3 | Statut : `OWNER APPROVED — WITH D5 RESERVATION` (décision du 2026-12-10) ; réserve D5 active |
| 2 | C8 | 990 | `OWNER APPROVED — WITH D5 RESERVATION` ; réserve D5 sur l'inventaire |
| 3 | C8 | 992 | Conditions d'ouverture de chaque lot requises ; aucun lot ouvert au 2026-12-10 |
| 4 | C8 | 1075 | `Statut PROPOSED conservé jusqu'au 2026-12-10` ; remplacé par `OWNER APPROVED — WITH D5 RESERVATION` (M-1) |
| 5 | C8 | 1111 | idem ligne 2 |
| 6 | C8 | 1120 | idem ligne 3 : conditions d'ouverture, aucun lot ouvert |
| 7 | C8 | 1174 | `Statut : OWNER APPROVED — WITH D5 RESERVATION. D5 : BLOCKED. C06 : BLOCKED. Aucune capacité FULL.` |
| 8 | R8 | 3 | `Statut du plan : OWNER APPROVED (D1)` |
| 9 | R8 | 30 | `OWNER APPROVED (D1)` |
| 10 | R8 | 943 | `Statut du plan : OWNER APPROVED (D1)` |

**Portée :** dix lignes de libellé, aucun changement de règle, aucun changement de critère, aucune nouvelle révision de contrat. C8 §12.3 exige lui-même que ces corrections passent par une mission documentaire distincte (défaut M-1).

**Effet si non appliqué :** aucun blocage technique. La décision propriétaire fait foi. Le risque est documentaire : un reviewer qui lit le fichier seul peut conclure à tort que C8 n'est pas approuvé.

### 6.3 Corrections réellement effectuées

| # | Fichier | Texte remplacé | Texte appliqué | Vérifié |
|---|---|---|---|---|
| 1 | C8 en-tête | `PROPOSED — READY FOR FINAL TARGETED REVIEW` + « un contrat proposé n'est ni approuvé, ni applicable » | `OWNER APPROVED — WITH D5 RESERVATION` (2026-12-10) + renvoi à la réserve D5 et à §5.2 | Oui |
| 2 | C8 §12.1 | ligne « Contrat C8 » : statut proposé, approbation en attente | statut approuvé, réserve D5 sur l'inventaire et le manifeste | Oui |
| 3 | C8 §12.1 | `Implémentation ECC — NON AUTORISÉE` | conditions d'ouverture de chaque lot ; aucun lot ouvert | Oui |
| 4 | C8 §12.3 | ligne 3 : « statut PROPOSED conservé » | « conservé jusqu'au 2026-12-10 », remplacé par M-1 | Oui |
| 5 | C8 Annexe A | ligne « Ce contrat C8 » | statut approuvé, réserve D5 active | Oui |
| 6 | C8 Annexe A | `Implémentation ECC — NON AUTORISÉE` | aucun lot ouvert | Oui |
| 7 | C8 pied de page | statut proposé, implémentation non autorisée | statut approuvé, D5 `BLOCKED`, aucun lot ouvert, empreinte précédente citée | Oui |
| 8 | R8 en-tête | `PENDING OWNER APPROVAL` + « plan candidat, pas une autorisation » | `OWNER APPROVED` (D1), corrigé par M-1 ; renvoi à C8 §5.2 | Oui |
| 9 | R8 tableau §1 | `PENDING OWNER APPROVAL` | `OWNER APPROVED` (D1) | Oui |
| 10 | R8 pied de page | `PENDING OWNER APPROVAL` | `OWNER APPROVED` (D1) | Oui |
| 11 | R8 en-tête, ligne 5 | contrat `NON AUTORISÉ`, implémentation `NON AUTORISÉE` | contrat approuvé avec réserve, aucun lot ouvert, activation toujours non autorisée | Oui |

**Contrôles :** nombre de lignes inchangé (C8 1174, R8 944), aucun libellé `PENDING OWNER APPROVAL` restant dans R8, une seule mention de l'ancien libellé `PROPOSED` dans C8 (ligne historique du §12.3), empreintes calculées avant et après.

**Ce qui n'a pas changé :** les 13 invariants, les 15 composants, les critères d'acceptation §7.1, les conditions §5.2, les règles C06 et C09, le périmètre produit, les 16 clauses D1 à D15 dans leur texte.

---

## 7. État général (statuts exacts)

| Élément | Statut |
|---|---|
| Candidate 2 (architecture à cinq composants) | `OWNER APPROVED` |
| Cadre d'applicabilité R2 | `OWNER ACCEPTED — CONDITIONAL` |
| Plan R8 | `OWNER APPROVED` (D1) ; libellé du fichier obsolète (M-1, §6) |
| Contrat C8 | `OWNER APPROVED — A1 APPLIED` (2026-12-10) ; méthode `D5-G` active |
| D3 / D4 | Arbitrage propriétaire acquis ; tuple exact à dater avant le Lot 4B et le Lot 5 |
| D2 | **`OWNER ACCEPTED WITH RESERVATION`** (2026-12-10) ; risque résiduel du dépôt parent `/home/anonymous` conservé |
| D5 | **`SATISFAITE AVEC RÉSERVE`** — commit `C` `7247806046692b281eee58b774d68d6b38f89d0b`, 15 `sha256` et digest `155b30c1…6d26` recalculés depuis les blobs, vérification Copilot `PASS` ; réserve : `version` `NOT ASSIGNED`, donc aucun `core_release_id` et aucune publication |
| D14 | **Enregistrée le 2026-12-10** : Freebuff implémenteur, Copilot reviewer, propriétaire approbateur. Périmètre de fichiers et dates non fixés. Identité du modèle `NOT ESTABLISHED` |
| C06 | `BLOCKED` jusqu'à validation réelle sur Linux |
| C09 | Obligatoire, `N/A` interdit |
| OpenCode | `NOT TESTED / NONE` |
| Windows | `NOT TESTED` |
| Implémentation SXAG | Autorisée, soumise aux conditions d'ouverture de chaque lot |
| Registry, Renderer, Harness, Gate | Non créés, non activés |
| Capacité `FULL` | Aucune revendiquée |

---

## 8. Checklist d'ouverture du Lot 1

Reprise stricte de C8 §5.2 (ligne Lot 1, colonne 1) et §7.1 (ligne Lot 1). Aucun critère n'est abaissé.

### 8.1 Conditions obligatoires de démarrage

| # | Condition (C8 §5.2, Lot 1) | Type | État |
|---|---|---|---|
| A1 | Lot 0 **accepté par le propriétaire** | Décision propriétaire | **SATISFAITE le 2026-12-11** — acceptation `ACCEPTED WITH RESERVATIONS` ; la ligne « NON SATISFAITE » ci-contre est l'état historique du 2026-12-10 |
| A2 | **D2 validée** | Décision propriétaire | **SATISFAITE AVEC RÉSERVE** — option A enregistrée le 2026-12-10 (§1.3) |
| A3 | **D5 figée avec `sha256`** | Décision + preuve technique | **SATISFAITE** — commit `C` `7247806` ; 15 `sha256` calculés depuis les blobs ; digest `155b30c1…6d26` ; Copilot `PASS` (§12) |
| A4 | **D14 tranchée** | Décision propriétaire | **SATISFAITE** — Freebuff implémenteur, Copilot reviewer, propriétaire approbateur (2026-12-10) ; périmètre et dates à écrire |
| A5 | **Autorisation du Lot 1** datée, limitée au lot, au périmètre de fichiers et au tuple | Décision propriétaire | **NON SATISFAITE** — aucune autorisation de Lot 1 reçue |

### 8.2 Critères d'acceptation du Lot 1 (constatés après travaux, C8 §7.1)

| # | Critère | Type | Preuve attendue |
|---|---|---|---|
| B1 | `core_release_id` déterministe sur deux exécutions | Preuve technique | Deux exécutions, même identifiant depuis le même snapshot |
| B2 | Inventaire complet des 15 composants, chemins, tailles et `sha256` | Preuve technique | Tableau trié + digest agrégé concordant |
| B3 | `git diff` nul sur les sources ECC | Preuve technique | `git diff` vide sur le Store |
| B4 | Écriture refusée depuis un consommateur simulé | Preuve technique | Tentative depuis un mock → refus |

### 8.3 Ce qui bloque l'acceptation du Lot 0 (C8 §7.1, critères du Lot 0)

| # | Critère du Lot 0 | État | Cause |
|---|---|---|---|
| C1 | 13 invariants présents un par un | **PASS** | 13 lignes, texte de C8 §4.3 |
| C2 | 13 invariants signés | **PASS (A1-5)** | 13 approbations individuelles enregistrées (§4.2) ; A1-5 établit que l'approbation écrite suffit, sans signature cryptographique |
| C3 | 15 identifiants figés par D5, avec `source` et `sha256` | **SATISFAIT** | 15 `id`, 5 `kind`, 15 `source`, 15 `sha256` calculés depuis les blobs de `C` (§12.2) |
| C4 | Manifeste conforme §2.4, digest recalculé par un tiers | **SATISFAIT** | manifeste canonique, digest externe, recalcul Copilot `PASS` du 2026-12-10 ; descripteur de preuve écrit (§12) |
| C5 | Confinement D2 prouvé | **SATISFAIT AVEC RÉSERVE** | `OWNER ACCEPTED WITH RESERVATION` (2026-12-10) ; risque résiduel du dépôt parent conservé (§1.2) |
| C6 | Aucune écriture de code, inventaire avant/après | **PASS** | Aucun code applicatif ; ajout de `sxag/` (15 documents du Core, manifeste candidat, preuve) et de `.gitattributes` |
| C7 | Décision propriétaire sur C8 | **PASS** | `OWNER APPROVED — A1 APPLIED` (2026-12-10) |

### 8.4 Ce qui peut avancer sans ouvrir le Lot 1

| Élément | Pourquoi il est indépendant | Nature |
|---|---|---|
| Choix D2 (A ou B) et validation des procédures 5 à 8 | Décision et configuration, aucun code SXAG | Décision propriétaire |
| Arbitrage des 15 `id` et des 5 `kind` | Documentaire, aucun manifeste | Décision propriétaire |
| Publication du commit `C` contenant `sxag/core/` et `.gitattributes` | Action Git, aucun code SXAG | Acteur autorisé, hors agent |
| 13 signatures d'invariants | Décision pure | Propriétaire |
| D14 | Décision pure | Propriétaire |
| Corrections M-1 (§6) | Dix lignes de libellé, aucun critère modifié | Mission documentaire autorisée |
| Relecture de ce dossier | Revue | Propriétaire |

---

## 9. Décisions qui nécessitent réellement le propriétaire

| # | Décision | Référence | Effet si absente |
|---|---|---|---|
| 1 | D2 : option A (mitigation acceptée avec réserve) ou option B (isolement strict) | §1.3 ; C8 §8.2 | Aucune écriture des quatre catégories ; Lot 0 non acceptable |
| 2 | D5 : autoriser le commit `C` puis le recalcul indépendant (méthode `D5-G` déjà approuvée) | §2.4 ; C8 §2.4.8 révisé | `BLOCKED` ; Lot 1 non ouvrable |
| 3 | Valider ou corriger les 15 `id` et la liste des 5 `kind` | §3 ; C8 §2.2, `IC-P4` | Inventaire non figé |
| 4 | Signer les 13 invariants, un par un | §4 ; C8 `IC-I4`, `IC-I5` | `SATISFAITE` : 13 approbations écrites, A1-5 tranché |
| 5 | D14 : désigner l'implémenteur (rôle, périmètre, dates) | §5 ; C8 §12.2 | Lot 1 non ouvrable |
| 6 | Autoriser la mission documentaire M-1 | §6 ; C8 §12.3 | `SATISFAITE` : corrections appliquées |
| 7 | Dater le tuple D3/D4 (OS, runtime, release, interface, permissions) | C8 §12.2 | Blocage au Lot 4B et au Lot 5 seulement |

Ces sept décisions sont enregistrées au §0 le 2026-12-10, et les huit arbitrages A1-1 à A1-8 le sont aussi. La septième, le tuple D3/D4, n'est pas tranchée et n'a d'effet qu'avant le Lot 4B.

Ce dossier ne prend aucune décision à la place du propriétaire. Il consigne les siennes et en suit l'effet. Aucune n'est déduite d'une autorisation générale.

---

## 10. Contraintes respectées

- Un seul amendement appliqué : A1. Aucun C9 créé, aucune réécriture intégrale de C8.
- Aucun nouvel audit général, aucun scan, aucun élargissement architectural.
- 15 composants copiés depuis le Store historique sans modification d'octet : `diff -r` vide sur les quatre répertoires et les quatre fichiers racine.
- Aucun commit, aucun push, aucun tag, aucun `git add` dans le dépôt SentinelX.
- Les quatre fichiers suivis déjà modifiés (` M`) ne sont pas touchés : `agent-exchange/PROJECT-DOCUMENTATION-GOVERNANCE-RESOLUTION-PLAN.md`, `agent-exchange/tool-01/TOOL-01-L3-LOT-2-IMPLEMENTATION-SPEC.md`, `sentinel/README_sentinel_spec.md`, `tests/test_sentinel_baseline.py`.
- Code NetLab inchangé : aucun fichier de `core/`, `sentinel/`, `detect/`, `recon/`, `tests/`, `docs/` n'est modifié.
- Toutes les commandes Git ciblent `/home/anonymous/sentinelX` ; le dépôt parent n'est jamais utilisé pour une opération SXAG.
- Aucun `sudo`, aucun montage, aucune image disque, aucun service.
- C06 `BLOCKED`, C09 obligatoire sans `N/A`, OpenCode `NOT TESTED / NONE`, aucune capacité `FULL`.
- Aucune protection GitHub modifiée, aucune n'est présentée comme active.

---

## 11. Suivi d'implémentation et état du Lot 0

### 11.1 État du Lot 0

**Verdict technique : `CONFORME — AVEC DEUX RÉSERVES DÉCLARÉES`** (2026-12-10). Les sept critères de C8 §7.1 sont satisfaits. Le détail et les réserves sont au §12. Ce verdict n'est pas une acceptation.

| Critère §7.1 | État | Détail |
|---|---|---|
| C1 — 13 invariants présents un par un | `PASS` | 13 lignes, texte de C8 §4.3 |
| C2 — 13 invariants signés | `PASS (A1-5)` | 13 approbations écrites individuelles ; aucune signature cryptographique exigée |
| C3 — 15 identifiants figés avec `source` et `sha256` | `PASS` | 15 `id`, 5 `kind`, 15 `source`, 15 `sha256` lus depuis les blobs de `C` |
| C4 — manifeste et digest recalculé par un tiers | `PASS` | manifeste canonique, descripteur de preuve, recalcul Copilot `PASS` |
| C5 — confinement D2 prouvé | `SATISFAIT AVEC RÉSERVE` | Option A + complément A1-3 ; risque résiduel du dépôt parent conservé |
| C6 — aucune écriture de code | `PASS` | Aucun code applicatif ; 15 documents du Core copiés, conformément à A1 |
| C7 — décision propriétaire sur C8 | `PASS` | `OWNER APPROVED — A1 APPLIED` |

### 11.2 Dépendances d'administration

**Aucune.** L'amendement A1 supprime les cinq éléments du §11.2 précédent : image Btrfs, montage, snapshots `-r`, preuve `ro=true`, session administrateur. La méthode `D5-G` ne demande ni privilège, ni périphérique, ni service.

### 11.3 Préconditions restantes avant le Lot 1

| # | Précondition | État |
|---|---|---|
| 1 | D2 validée | `SATISFAITE AVEC RÉSERVE` |
| 2 | D14 tranchée | `SATISFAITE` (périmètre et dates à écrire) |
| 3 | D5 figée avec `sha256` | **`SATISFAITE`** — commit `C` `7247806`, digest et 15 empreintes recalculés, Copilot `PASS` |
| 4 | Lot 0 accepté | **`SATISFAITE le 2026-12-11`** — `ACCEPTED WITH RESERVATIONS` |
| 5 | Autorisation datée du Lot 1, avec périmètre de fichiers | **`SATISFAITE le 2026-12-11`** — Lot 1 autorisé puis accepté |
| 6 | Reviewer indépendant opérationnel dans ce dépôt | **`SATISFAITE`** — revue Copilot `PASS` |

**Conclusion au 2026-12-10 : cinq préconditions sur six étaient remplies, dont trois avec réserve nommée ; l'acceptation du Lot 0, l'autorisation du Lot 1 et le choix de la `version` restaient attendus.** **État au 2026-12-11 :** ces trois actes ont été prononcés ; le Lot 1 est accepté et le Lot 2 est en WIP.

### 11.4 Amendement A1 — appliqué

| # | Point | État |
|---|---|---|
| 1 | Statut de A1 | `APPROVED — APPLIED` (2026-12-10), document séparé, SHA-256 `849013941a9963d536ca124944ad07b993e026ab54e9d897f60a016d1885cf34` |
| 2 | Contrat C8 | `OWNER APPROVED — A1 APPLIED`, 1 158 lignes, SHA-256 `a7f9e07f2943f61497de7c4b7bcf9a6e617993fb096e8ac1459c8c32e0e36639` |
| 3 | Blocs appliqués | 15 blocs sur 15, plus 3 éditions de cohérence (§1.5, statuts §12.1 et Annexe A, déclaration finale) |
| 4 | Structure monorepo | `sxag/core/` créé ; `sxag/manifest/` et `sxag/evidence/lot-0/` créés ; `sxag/tools/`, `sxag/adapters/`, `sxag/registry/`, `sxag/harness/`, `sxag/gates/` non créés |
| 5 | Méthode D5 | `D5-G` : commit Git, `git cat-file`, aucun privilège |
| 6 | `IC-P20`, `IC-P21` | `SUPERSEDED` ; `IC-P22` à `IC-P26` actives |
| 7 | `IC-I4` | A1-5 : approbation écrite suffisante, sans signature cryptographique |
| 8 | `D5` | `SATISFAITE AVEC RÉSERVE` : commit `C` `7247806`, Copilot `PASS`, `version` `NOT ASSIGNED` (§12) |
| 9 | C9 | Aucun C9 créé |

L'amendement A1 ne supprime aucune garantie de contenu : les 15 composants restent identifiés, comptés, uniques, empreintés, recalculés et liés à une version de release. Il retire une contrainte d'exploitation, déclarée comme telle (A1-1, A1-2).

### 11.5 Les 15 composants préparés

Source historique : `/home/anonymous/sandbox/ECC-SentinelX`. Destination : `sxag/core/`. Copie avec `cp -p`, octets identiques, contrôle `diff -r` vide.

| # | `id` | `kind` | `source` | Octets | SHA-256 |
|---|---|---|---|---|---|
| 1 | `sx-agent-build-error-resolver` | `agent` | `agents/build-error-resolver.md` | 9313 | `fdc7b2aea7012bef43f9ccb83e6a6b5b61b4a5eb3b67ec1855e56b268168ebfc` |
| 2 | `sx-agent-code-reviewer` | `agent` | `agents/code-reviewer.md` | 17211 | `3053a3d12cdd5b6b42bc919501702f022a75212443c00a60682c7498a16f1ea3` |
| 3 | `sx-agent-python-reviewer` | `agent` | `agents/python-reviewer.md` | 11585 | `34a1b97812e67e050b38c34e2294d1b44583d87d0e6e6fda3055d465822c5e2c` |
| 4 | `sx-agent-security-reviewer` | `agent` | `agents/security-reviewer.md` | 9245 | `b3fda7ea5559d0711fd5a3db443aa4442f04a8f0e9a2563df3a205cfac0d86c7` |
| 5 | `sx-doc-compliance` | `root-document` | `SENTINELX-COMPLIANCE.md` | 5073 | `dcc1d704ece1af3292f7586e06376fa032b870ddb043914a93113d20e8db83c0` |
| 6 | `sx-doc-license` | `root-document` | `LICENSE` | 1071 | `326146379f01bb137c0a5d3c54770c1aa31076705c8b88a7f6b26a460f6221b2` |
| 7 | `sx-doc-notice` | `root-document` | `NOTICE.md` | 5104 | `86be514fb25ddee1ffcc995bcf0cdaa312d416400daaab4424d3eec36df539b6` |
| 8 | `sx-doc-readme` | `root-document` | `README.md` | 8532 | `016dfe93923401c6a2c4ab99201b60b3a1ccd91609177840c708a2e05d03fe63` |
| 9 | `sx-rule-python-sentinelx` | `rule` | `rules/python-sentinelx.md` | 8199 | `b2ac5c6c76a0e213a7ee20a3895d9154c1822e1443fcfb34f47a570cc04a3f5e` |
| 10 | `sx-skill-security-review` | `skill` | `skills/security-review/SKILL.md` | 11733 | `1c875c2a17176afa0396211300a6c48a14707884d0c4c18dfd6bfdc54803afd5` |
| 11 | `sx-skill-tdd-workflow` | `skill` | `skills/tdd-workflow/SKILL.md` | 13159 | `92bbfa0b232b06829da873b837fa7411dd3f73b7835322604bed80cea35f4e75` |
| 12 | `sx-skill-verification-loop` | `skill` | `skills/verification-loop/SKILL.md` | 10711 | `0be0ed2cbb0bb1af49435ca4f58ea1a0ce3d629ab415739f50b1e8fee35c60e3` |
| 13 | `sx-template-lot-plan` | `template` | `templates/LOT-PLAN-TEMPLATE.md` | 10256 | `9cfc307f35316706ea7489d8829729f3d92f8613d77ab714eb008be917aaafcc` |
| 14 | `sx-template-review-report` | `template` | `templates/REVIEW-REPORT-TEMPLATE.md` | 4668 | `334bc70546e96b18ab635c52bdeac17d1c006e5ddb1baef4e7f11d6d680c5ba4` |
| 15 | `sx-template-verification-report` | `template` | `templates/VERIFICATION-REPORT-TEMPLATE.md` | 4975 | `44403e2c6b6c8487284330705d5004340a1cd5bc6f247ea7d3d2afdd0fee7e5e` |

**Manifeste candidat :** `sxag/manifest/core-manifest.v1.candidate.json`, 2476 octets, `manifest_digest` `155b30c1ea70454bdfbee046308119f021b30e365f808d2896bec60fd2696d26`. Il n'est pas un manifeste de release : `CANDIDATE.md` le précise, aucun descripteur n'existe, et aucun `core_release_id` n'est formé.

**Contrôles d'arbre**, exécutés dans un dépôt Git temporaire hors du dépôt SentinelX : 15 lignes exactement, 15 modes `100644`, 15 blobs distincts, 15 `id` distincts, 15 `source` distinctes, aucun lien symbolique, aucun submodule. Tree du sous-arbre `sxag/core` : `4ba293388054fed633418e787cc7ef233f34ee8e`. La preuve détaillée est dans `sxag/evidence/lot-0/D5-G-PREPARATION-2026-12-10.md`.

### 11.6 État de `D5-G`

| # | Étape | État |
|---|---|---|
| 1 | Racine, remote, format d'objet | Fait : `/home/anonymous/sentinelX`, `https://github.com/GedeonTch/sentinelX.git`, `sha1` |
| 2 | Résoudre `C` | Fait : `7247806046692b281eee58b774d68d6b38f89d0b` |
| 3 | Refuser un clone partiel | Fait : 0 objet manquant |
| 4 | Lister le périmètre | Fait depuis `C` : 15 lignes |
| 5 | Contrôles du tree | Fait depuis `C` : 15 modes `100644`, aucun lien ni submodule |
| 6 | 15 `sha256` | Fait depuis les blobs de `C` : 15/15 identiques au manifeste |
| 7 | Manifeste et descripteur | Fait : manifeste canonique et descripteur de preuve `d5-g-release-evidence.v1.json` ; `core_release_id` non formé, `version` `NOT ASSIGNED` |
| 8 | Recalcul indépendant | `PASS` — Copilot, clone propre, 2026-12-10 |

Le fichier `.gitattributes` a été créé à la racine du dépôt avec une seule ligne, `sxag/core/** -text`, pour que les octets stockés restent les octets écrits.

### 11.7 Publication et protections du remote

| Élément | Valeur |
|---|---|
| Remote unique | `origin` → `https://github.com/GedeonTch/sentinelX.git` |
| Branche | `a4-arena` |
| Branche par défaut | `NOT VERIFIED` |
| Tag de release | `sxag-core-v<version>`, aucun tag créé |
| Protections GitHub | **`NON ACTIVES`** ; six protections décrites, aucune présentée comme active |
| Objet joint à la release | le descripteur, jamais le manifeste seul |

Détail et checklist : `sxag/manifest/PUBLICATION-CONDITIONS.md`. Aucun paramètre GitHub n'a été consulté ni modifié. Git n'est pas présenté comme une protection physique contre la réécriture d'historique.

### 11.8 État Git de la mission

| Élément | Avant | Après |
|---|---|---|
| HEAD | `b763ca1c18160b76ea0683a1e88cfdf45eb1734a` | `7247806046692b281eee58b774d68d6b38f89d0b` (commit `C`) |
| Branche | `a4-arena` | identique |
| Fichiers suivis modifiés (` M`) | 4 | 4, non touchés |
| Entrées non suivies (`??`) | 15 | 17, puis 14 après le commit |
| `git add`, commit, push, tag | aucun | un `git add` sélectif et un commit `C` ; aucun push, aucun tag |
| C8 | `d51286c4…0ad02` | `a7f9e07f2943f61497de7c4b7bcf9a6e617993fb096e8ac1459c8c32e0e36639` |
| A1 | `f019f26d…7593a` | `849013941a9963d536ca124944ad07b993e026ab54e9d897f60a016d1885cf34` |


---

---

## 12. Clôture D5-G et verdict du Lot 0 (2026-12-10)

### 12.1 Références figées

| Élément | Valeur |
|---|---|
| Commit `C` | `7247806046692b281eee58b774d68d6b38f89d0b` |
| Tree racine de `C` | `041484d7283231846bf3134eb7fe6d4fe24ed69a` |
| Sous-arbre `C:sxag/core` | `4ba293388054fed633418e787cc7ef233f34ee8e` |
| `manifest_digest` | `155b30c1ea70454bdfbee046308119f021b30e365f808d2896bec60fd2696d26` |
| Vérification indépendante | Copilot, `PASS`, 2026-12-10 |
| `version` | `NOT ASSIGNED` |
| `core_release_id` | non formé |
| Publication | `NOT PUBLISHED` |

Preuves : `sxag/manifest/d5-g-release-evidence.v1.json`, `sxag/manifest/CANDIDATE.md`, `sxag/evidence/lot-0/LOT-0-FINALIZATION-2026-12-10.md`. Le rapport de préparation `D5-G-PREPARATION-2026-12-10.md` reste dans le dépôt comme trace de l'état antérieur au commit ; il est périmé sur un point : `C` existe désormais.

### 12.2 Les sept critères du Lot 0

| # | Critère C8 §7.1 | Statut |
|---|---|---|
| 1 | 13 invariants présents un par un | `SATISFAIT` |
| 2 | 13 invariants approuvés | `SATISFAIT` — approbations écrites individuelles (A1-5) |
| 3 | 15 `id` avec `source` et `sha256` | `SATISFAIT` — depuis les blobs de `C` |
| 4 | Manifeste §2.4 et digest recalculé par un tiers | `SATISFAIT` — Copilot `PASS` |
| 5 | Confinement D2 prouvé | `SATISFAIT AVEC RÉSERVE` — option A, risque du dépôt parent déclaré |
| 6 | Inventaire avant/après, aucune écriture de code | `SATISFAIT` |
| 7 | Contrat C8 approuvé | `SATISFAIT` — `OWNER APPROVED — A1 APPLIED` |

### 12.3 Réserves acceptées et blocages réels

**Réserves acceptées :** D2 limité à une mitigation ; rapport Copilot non archivé dans ce dépôt.

**Blocages réels au 2026-12-10 :** aucune acceptation du Lot 0 ; aucune autorisation du Lot 1 ; `version` non choisie, donc `core_release_id` impossible ; C06 `BLOCKED` jusqu'à un run Linux réel ; protections GitHub `NON ACTIVES`.

**État au 2026-12-11 :** Lot 0 accepté avec réserves ; version `0.1.0` choisie ; `core_release_id` formé ; Lot 1 autorisé puis accepté après revue Copilot `PASS` ; Lot 2 en WIP `PENDING INDEPENDENT REVIEW / OWNER ACCEPTANCE`. C06 et les protections GitHub restent inchangés.

### 12.4 Rappels de statut, inchangés

| Élément | Statut |
|---|---|
| D14 | Freebuff implémenteur, Copilot reviewer, propriétaire approbateur ; périmètre de fichiers et dates à écrire |
| M-1 | Corrections de libellé appliquées ; R8 porte `OWNER APPROVED` |
| D3 / D4 | Arbitrage acquis, tuple non daté ; effet au Lot 4B et au Lot 5 seulement |
| C06 | `BLOCKED` jusqu'à validation réelle sur Linux |
| C09 | Obligatoire, `N/A` interdit |
| 13 invariants | 13 approbations écrites, aucune signature cryptographique revendiquée |
| Capacité `FULL` | Aucune revendiquée |

---

*Dossier produit par Buffy (agent Freebuff), rôle préparateur de rapport (C8 §8.4, rôle 3). Il consigne les décisions du propriétaire ; il n'en prend aucune, ne signe aucun invariant et n'approuve aucun digest. Décisions enregistrées le 2026-12-10 ; A1 appliqué ; `D5-G` exécuté sur le commit `7247806`. Verdict technique : les sept critères du Lot 0 sont satisfaits, avec deux réserves déclarées. Le Lot 0 n'est pas accepté. Aucun Lot 1 ouvert.*
