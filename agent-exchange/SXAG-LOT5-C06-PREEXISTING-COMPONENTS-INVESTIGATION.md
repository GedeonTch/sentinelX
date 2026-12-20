# SXAG Lot 5 — C06 : investigation des composants préexistants

**Date de l'investigation :** 2026-12-17 (heure locale de la machine, UTC+02:00)  
**Branche examinée :** `sxag/lot-5-desktop-2.5.1-validation`  
**HEAD examiné :** `e7bf609bb3a3e938424cb5650e47573b2f1fb1db`  
**Script propriétaire examiné :** `scripts/sxag-c06-privileged-validation.sh`  
**SHA-256 du script :** `d1a89564ac745f6581bc8f2e934882f2b9b210fd327da6184c6fccaaae7e690b`  
**Statut de la mission :** investigation **en lecture seule**, terminée (un écart de procédure `sudo -V` / `sudo -l` est consigné en §2.3)  
**Recommandation finale :** **`PROCEED WITH OWNER CONDITIONS`**

> **Portée et non-revendication.** Ce rapport ne déclare aucune validation C06, n'accepte aucun lot, ne réalise aucun merge, aucune activation et aucune capacité `FULL`. Le RunResult immuable `5645e0e6-8db7-44db-a892-32b768c7e850` conserve `C06 = BLOCKED` et `C11 = BLOCKED`. Aucun composant système n'a été créé, modifié, déplacé ou supprimé par l'agent. Aucune commande `--uninstall`, `--execute`, installateur ou lanceur C06 n'a été exécutée.

---

## 1. Résumé exécutif

Les quatre composants C06 préexistants forment une installation **cohérente et attribuable à la validation Lot 4B C06** :

- `/usr/local/sbin/sxag-c06-run` — lanceur root, `0755 root:root`, SHA-256 `d52e4e79…`, **identique au fichier du dépôt HEAD et du worktree Lot 4B** ;
- `/etc/sudoers.d/sxag-c06` — fragment sudoers, `0440 root:root`, 345 octets, contenu **non lisible sans élévation** ; sa taille correspond exactement au template de l'installateur pour l'utilisateur `anonymous` ;
- `/etc/sxag/c06-install.json` — enregistrement d'installation, `0600 root:root`, 940 octets, contenu **non lisible sans élévation** ; sa taille correspond exactement au modèle JSON de l'installateur pour `repo_path=/home/anonymous/sentinelX-lot4b` et l'horodatage d'installation observé ;
- `/opt/sxag-c06/trusted` — juge de confiance, `0755 root:root`, contenant exactement `constants.py`, `proof.py` et `verify.py` en `0444 root:root`, avec les mêmes SHA-256 que le dépôt et le worktree Lot 4B.

Les journaux d'authentification montrent des installations répétées depuis `/home/anonymous/sentinelX-lot4b` entre le 2026-12-13 22:23 et le 2026-12-14 00:13, puis un run de référence `e1b85a1f-431e-4253-8dd3-3b56ce37c487` à 00:16. **Aucun `--uninstall` n'apparaît dans les journaux d'authentification.** Le rapport de clôture Lot 4B documente la conservation des comptes/HOMEs des runs 3 et 4, mais ne documente pas de désinstallation des quatre composants.

Le `--uninstall` documenté est **déterministe mais destructif** : il supprime les quatre chemins fixes, dont le répertoire `trusted` entier, **sans vérifier le magic/hash de l'enregistrement d'installation ni la provenance des fichiers**. Il conserve `/opt/sxag-c06/venv` et `/run/lock/sxag-c06-run.lock`, et **ne supprime pas** les deux comptes résiduels `c06-346022b1729e` et `c06-1cdbd873e08f`, ni leurs HOMEs.

La provenance est établie à un **haut niveau de confiance** ; le contenu exact des deux fichiers root-only reste **`NOT VERIFIED`**. La désinstallation n'est pas « sûre par défaut », mais elle est **raisonnablement encadrable** par les conditions de la section 10. C'est pourquoi la recommandation est `PROCEED WITH OWNER CONDITIONS`, et non `SAFE TO PROCEED` ni `BLOCKED`.

---

## 2. Périmètre, méthode et limites

### 2.1 Commandes read-only utilisées

L'investigation a utilisé uniquement des lectures et des contrôles non privilégiés :

- `git status`, `git diff`, `git log`, `git show`, `git rev-parse` ;
- `stat`, `file`, `readlink`, `namei`, `ls`, `find`, `wc`, `sha256sum`, `cmp`, `diff` ;
- `getfacl`, `getfattr`, `getcap`, `lsattr` ;
- lecture des journaux `/var/log/auth.log` et `/var/log/auth.log.1` (lisibles par le groupe `adm`, dont l'utilisateur fait partie) ;
- lecture du code `sxag/harness/c06_linux/installer.py`, `constants.py`, `launcher.py`, `verify.py`, `proof.py`, `README.md` ;
- lecture des preuves Lot 4B et Lot 5, du rapport de clôture et du rapport de livraison du script ;
- `pgrep`, `ps`, `getent passwd`, `systemctl list-units` ;
- `bash -n`, `shellcheck -x`, `pytest` ciblé, `runner preflight`, vérification read-only du manifeste scellé.

### 2.2 Interdictions respectées

N'ont **pas** été exécutés :

- `python3 -m sxag.harness.c06_linux.installer --uninstall` ;
- `python3 -m sxag.harness.c06_linux.installer` (installation) ;
- `/usr/local/sbin/sxag-c06-run` (lanceur) ;
- `bash scripts/sxag-c06-privileged-validation.sh --execute` ;
- toute commande `sudo` exécutant une action privilégiée (les seules invocations `sudo -V` et `sudo -l`, sans exécution de commande root, sont consignées en §2.3) ; toute modification de `/etc`, `/usr/local`, `/opt`, permissions, propriétaires ou sudoers ;
- toute installation/téléchargement de dépendance, tout `apt`, `pip`, `dnf`, `yum` ;
- toute suppression, tout déplacement, tout `chmod`, tout `chown`.

### 2.3 Écart de procédure consigné

Deux consultations **`sudo -V`** et **`sudo -l`** ont été lancées par erreur pendant la collecte, alors que la mission interdisait toute commande `sudo`. Elles n'ont exécuté ni installateur, ni lanceur, ni `--uninstall` ; elles n'ont ouvert aucune session root visible dans `/var/log/auth.log` et n'ont modifié aucun composant C06. Elles sont signalées ici pour transparence. **Elles ne constituent pas la preuve principale** de l'état des composants et ne remplacent pas les vérifications root-only. Aucune autre commande `sudo` n'a été lancée.

### 2.4 Limites de preuve

- Les contenus de `/etc/sudoers.d/sxag-c06` (`0440 root:root`) et `/etc/sxag/c06-install.json` (`0600 root:root`) sont **illisibles sans élévation**. Ils sont marqués **`NOT VERIFIED`**.
- Les dates de modification et de naissance (`mtime`, `birth`) **ne sont pas une preuve de provenance**. Elles sont utilisées comme indices convergents, jamais comme preuve unique.
- Les hashs des fichiers root-only ne peuvent pas être calculés par l'agent. Les hashs « attendus » cités dans ce rapport proviennent soit du rapport de clôture Lot 4B, soit d'un **modèle** reconstruit à partir du code de l'installateur ; ils sont explicitement distingués des hashs réellement mesurés.
- L'absence de processus, de verrou ou d'unité systemd a été observée à un instant donné ; elle ne prouve pas l'absence d'un usage futur ou d'un usage par un autre acteur root.
- Le contenu des HOMEs des deux comptes résiduels est illisible (`0700`, propriétaires `c06-*`) et n'a pas été inspecté.

---

## 3. État Git et livraison examinée

| Élément | Valeur observée |
|---|---|
| Branche | `sxag/lot-5-desktop-2.5.1-validation` |
| HEAD | `e7bf609bb3a3e938424cb5650e47573b2f1fb1db` |
| Upstream | `origin/sxag/lot-5-desktop-2.5.1-validation` au même commit |
| Arbre suivi | **propre** (`git diff` et `git diff --cached` vides) |
| Fichiers non suivis | 72 entrées non suivies d'autres travaux (`.agents/`, `.kiro/`, `.vscode/`, `agent-exchange/`, `sxag/evidence/lot-4b/`, etc.) ; le script et le code C06 suivis sont propres |
| Script | `scripts/sxag-c06-privileged-validation.sh`, `0755 anonymous:anonymous`, 55 092 octets |
| SHA-256 du script | `d1a89564ac745f6581bc8f2e934882f2b9b210fd327da6184c6fccaaae7e690b` |
| `bash -n` | `rc=0` |
| `shellcheck -x` | `rc=0` |
| Commits de livraison du script | `ca1aa3f` (script), `9e0b86b` (STEP), `e7bf609` (END) |

### 3.1 Preuves protégées

| Preuve | SHA-256 | État |
|---|---|---|
| `sxag/evidence/lot-5/desktop-2.5.1/manifest.json` | `9dbd9cc18121dd690810bb949aca16c1dbc6a32605ee14aeb414adde42d3f56d` | 16/16 fichiers vérifiés, 0 erreur |
| `sxag/evidence/lot-5/desktop-2.5.1/functional/5645e0e6-8db7-44db-a892-32b768c7e850/run-result.json` | `165e796d92d93027848d88da425801bb8c40f70c35b13b2beed5c244bb22e1d5` | `overall=PARTIAL`, C06/C11 `BLOCKED` |
| `sxag/evidence/lot-5/desktop-2.5.1/operational-be20bd8d-8763-467d-ad9e-6bfb6d4acbbf/operational-evidence.json` | `eb6065d53e64481f6ea9e177ce9cb3691964227914a792a8ab07886bf7da8eca` | inchangé |
| `sxag/evidence/lot-5/desktop-2.5.1/c06/preflight.json` | `7a77e77f78748ba3b1057788f223699bd6bd13b9cff05f6ae970b314618c9416` | inchangé |
| `sxag/evidence/lot-5/desktop-2.5.1/c06/pytest.txt` | `8bfb55e60ae3c0d30e75a6318ae4b7186a5f38e3ed17fee359aab88e0f6a212e` | inchangé |
| `sxag/evidence/lot-5/functional/run-result.json` | `f43640632f142586addf8714a7ab54a6057b967cb47b0b0d72b34fe49d0138d3` | inchangé |

Le manifeste scellé et le RunResult immuable n'ont pas été modifiés par cette investigation. Le RunResult confirme `C06 = BLOCKED`, `C11 = BLOCKED`, `reviewer = NOT VERIFIED` ; aucun statut n'est réécrit.

### 3.2 Worktree Lot 4B

| Élément | Valeur observée |
|---|---|
| Chemin | `/home/anonymous/sentinelX-lot4b` |
| Branche | `sxag/lot-4b-c06-linux` |
| HEAD | `19a479df986b5fccb673f0cb97d779f6e2fe94bc` |
| Commit technique C06 | `920d2db29dd9f11bfb22504dee5b11721364ac6b` |
| Code C06 | `installer.py`, `launcher.py`, `verify.py`, `proof.py`, `constants.py` **identiques octet pour octet** au checkout courant |
| Rapport de clôture | `agent-exchange/ecc-core-editor-adapters/C06-LINUX-VALIDATION-CLOSURE-2026-12-14.md` |
| Run de référence | `e1b85a1f-431e-4253-8dd3-3b56ce37c487` |
| Preuves Lot 4B | non suivies, conservées dans `sxag/evidence/lot-4b/` |

---

## 4. État détaillé des quatre composants

### 4.1 Tableau de synthèse

| Composant | Type | Mode | Propriétaire | Taille | `mtime` | `birth` | Hash / état |
|---|---|---:|---|---:|---|---|---|
| `/usr/local/sbin/sxag-c06-run` | fichier régulier | `0755` | `root:root` | 88 767 | 2026-12-14 00:13:34 +0200 | 2026-12-13 23:03:48 +0200 | SHA-256 `d52e4e79857bb1f7c653660ff7cef4ab812aa1f8d6d2653c58250991b866d799` — **mesuré**, identique au dépôt et au worktree Lot 4B |
| `/etc/sudoers.d/sxag-c06` | fichier régulier | `0440` | `root:root` | 345 | 2026-12-14 00:13:34 +0200 | 2026-12-13 23:03:48 +0200 | **contenu `NOT VERIFIED`** ; taille exacte du template installateur pour `anonymous` ; hash attendu par la clôture Lot 4B `6d442578e13ca57cc947154bcfb1cf537ac39490202fcd2a0ea763c3d900baa1` (non revérifié) |
| `/etc/sxag/c06-install.json` | fichier régulier | `0600` | `root:root` | 940 | 2026-12-14 00:13:34 +0200 | 2026-12-14 00:13:34 +0200 | **contenu `NOT VERIFIED`** ; taille exacte du modèle JSON pour `repo_path=/home/anonymous/sentinelX-lot4b` et `installed_at=2026-12-13T22:13:34.228790+00:00` (hash du modèle : `d933d913f615aef903db14d9a147d2a3d2f4b42998a86f5f8b487730683eb406`, **ce n'est pas le hash réel**) |
| `/opt/sxag-c06/trusted` | répertoire | `0755` | `root:root` | 4 096 | 2026-12-14 00:13:34 +0200 | 2026-12-13 23:03:48 +0200 | contient exactement 3 fichiers réguliers `0444 root:root` ; hashs mesurés identiques au dépôt et au worktree Lot 4B |

### 4.2 Lanceur `/usr/local/sbin/sxag-c06-run`

- Fichier régulier, **pas un lien symbolique**, un seul lien matériel.
- Mode `0755 root:root` ; parents `/`, `/usr`, `/usr/local`, `/usr/local/sbin` tous `root:root` et non inscriptibles par groupe/autres.
- Taille 88 767 octets ; type `Python script, Unicode text, UTF-8 text executable`.
- Shebang `#!/usr/bin/env python3` ; `SUITE_VERSION = "4b.1"` ; `INSTALL_RECORD_MAGIC = "sxag-c06-install-record-v1"`.
- SHA-256 mesuré : `d52e4e79857bb1f7c653660ff7cef4ab812aa1f8d6d2653c58250991b866d799`.
- `cmp` avec `sxag/harness/c06_linux/launcher.py` : **identique** (`rc=0`) ; `cmp` avec le fichier du worktree Lot 4B : **identique**.
- Aucun bit setuid/setgid ; `getcap` ne retourne aucune capacité ; `lsattr` montre seulement le flag `e` (extent), pas de flag immutable/append.
- Le lanceur vérifie l'enregistrement d'installation, l'empreinte du lanceur, l'empreinte du fragment sudoers, les empreintes du juge de confiance et l'arbre complet du venv avant d'exécuter le juge. Il refuse les arguments non autorisés, sauf `--probe` (sonde de verrou) ; le run normal est sans argument.

### 4.3 Fragment sudoers `/etc/sudoers.d/sxag-c06`

- Fichier régulier, **pas un lien symbolique**.
- Mode `0440 root:root` ; parent `/etc/sudoers.d` `0755 root:root`.
- Taille 345 octets ; `mtime` 2026-12-14 00:13:34 +0200 ; `birth` 2026-12-13 23:03:48 +0200.
- **Contenu illisible sans élévation : `NOT VERIFIED`.**
- La taille 345 correspond **exactement** au template de `install_sudoers()` pour `rule_user=anonymous` :

  ```text
  # SXAG Lot 4B — C06 : voie d'élévation étroite (lanceur uniquement).
  # Généré par sxag.harness.c06_linux.installer — ne pas modifier à la main.
  # Pas de NOPASSWD : le mot de passe sudo est saisi par l'utilisateur dans son
  # terminal et n'est jamais demandé ni consigné par l'agent.
  anonymous ALL=(root) /usr/local/sbin/sxag-c06-run
  ```

  Le hash de ce template est `6d442578e13ca57cc947154bcfb1cf537ac39490202fcd2a0ea763c3d900baa1` ; c'est le hash attendu par le rapport de clôture Lot 4B, mais **l'agent ne l'a pas revérifié sur le fichier**.
- La consultation `sudo -l` (écart de procédure, section 2.3) affiche la règle active `(root) /usr/local/sbin/sxag-c06-run`, sans `NOPASSWD`. Elle affiche aussi `(ALL : ALL) ALL` pour `anonymous`, car l'utilisateur appartient au groupe `sudo` : la règle C06 n'est pas, pour cet utilisateur, l'unique voie d'administration.
- Le fragment est inclus par la configuration sudoers globale ; `visudo -c` global n'a pas été exécuté par l'agent (voir `NOT VERIFIED`).

### 4.4 Enregistrement `/etc/sxag/c06-install.json`

- Fichier régulier, **pas un lien symbolique**.
- Mode `0600 root:root` ; parent `/etc/sxag` `0755 root:root`.
- Taille 940 octets ; `mtime` et `birth` 2026-12-14 00:13:34 +0200.
- **Contenu illisible sans élévation : `NOT VERIFIED`.**
- Le modèle reconstruit à partir de `write_install_record()` avec :
  - `repo_path = /home/anonymous/sentinelX-lot4b` ;
  - `installed_at = 2026-12-13T22:13:34.228790+00:00` (mtime local 00:13:34.228790 +0200) ;
  - `launcher_sha256 = d52e4e79…` ;
  - `sudoers_sha256 = 6d442578…` ;
  - `trusted_sha256` = les trois hashs mesurés ;
  - `sudo_rule_user = anonymous` ;

  produit **exactement 940 octets** (hash du modèle `d933d913…`). Cette concordance de taille est un indice fort, **pas une preuve** : le contenu réel et son hash n'ont pas été lus.
- L'enregistrement est utilisé par le lanceur pour vérifier les empreintes avant chaque run ; s'il est supprimé, le lanceur refuse de s'exécuter.

### 4.5 Juge de confiance `/opt/sxag-c06/trusted`

- Répertoire `0755 root:root`, **pas un lien symbolique**.
- Contient exactement trois fichiers réguliers, aucun fichier supplémentaire :

| Fichier | Mode | Taille | SHA-256 mesuré |
|---|---:|---:|---|
| `constants.py` | `0444 root:root` | 4 877 | `9e969b33603a04e5ff17a0f1ded94672a7e23aeff4eea4f08dd3ca72d3f4bd24` |
| `proof.py` | `0444 root:root` | 20 044 | `f8fd688b87b8c330442ab8889ef0223c1c474c2b3cb7a3f46b5997d98fa5cf2b` |
| `verify.py` | `0444 root:root` | 45 968 | `0da034c32f12242f2992a18711f7bb04c894a2abc861a15bdfd535300b8a2010` |

- Les trois hashs sont **identiques** aux fichiers du dépôt HEAD et du worktree Lot 4B.
- Aucun bit setuid/setgid ; aucune capacité ; `lsattr` montre seulement le flag `e` ; pas de flag immutable/append.
- Le lanceur vérifie le propriétaire, le mode, l'absence de lien et les empreintes de ces trois fichiers avant chaque run, puis les revérifie juste avant l'exécution du juge.

### 4.6 Résidus associés (hors des quatre composants)

| Élément | État observé | Conséquence |
|---|---|---|
| `/opt/sxag-c06/venv` | répertoire `0755 root:root`, 2 226 fichiers, 189 répertoires, 0 lien, 0 fichier spécial, tout `root:root`, aucun droit d'écriture groupe/autres ; Python 3.12.3 ; `pip check` OK | **conservé par `--uninstall`** ; réutilisé par l'installateur si la confiance passe |
| `/run/lock/sxag-c06-run.lock` | **absent** | `lock_held()` retourne faux ; `--uninstall` le conserve (chemin listé dans `kept`) |
| `/run/sxag-c06` | **absent** | aucun staging résiduel observé |
| Unités systemd `c06-*` | aucune unité chargée | aucun scope C06 actif observé |
| Processus C06 | aucun processus du lanceur ou des comptes `c06-*` observé | pas de run en cours |
| `c06-346022b1729e` | UID/GID 1001, HOME `/home/c06-346022b1729e` `0700`, shell `/usr/sbin/nologin`, créé 2026-12-13 23:04:57 | **non supprimé par `--uninstall`** ; résidu du run 3 |
| `c06-1cdbd873e08f` | UID/GID 1002, HOME `/home/c06-1cdbd873e08f` `0700`, shell `/usr/sbin/nologin`, créé 2026-12-13 23:19:38 | **non supprimé par `--uninstall`** ; résidu du run 4 |

Les deux comptes résiduels sont documentés par le rapport de clôture Lot 4B comme conservés après des barrières de suppression non franchies (runs 3 et 4). Ils n'ont aucun processus observé, aucun shell interactif et aucun HOMEs lisible par l'utilisateur. Leur statut `shadow` verrouillé est rapporté par les observations du lanceur, mais **n'a pas été revérifié indépendamment** (lecture `/etc/shadow` impossible sans élévation).

---

## 5. Provenance et niveau de confiance

### 5.1 Chronologie établie par les journaux

| Date/heure locale | Événement observé dans `/var/log/auth.log` |
|---|---|
| 2026-12-13 22:22:14 | `sudo … installer --check`, PWD `/home/anonymous/sentinelX-lot4b` |
| 2026-12-13 22:23:38 | `sudo … installer` (installation), même PWD |
| 2026-12-13 22:46:08 | `sudo … installer --check` |
| 2026-12-13 22:46:25 | `sudo … installer --rebuild-venv` |
| 2026-12-13 22:47:07 | `sudo … installer --rebuild-venv` |
| 2026-12-13 23:03:48 | `sudo … installer` (installation finale de la soirée) |
| 2026-12-13 23:04:57 | `sudo /usr/local/sbin/sxag-c06-run` ; création du compte `c06-346022b1729e` |
| 2026-12-13 23:19:19 | `sudo … installer --check` ; puis `installer` à 23:19:29 (réinstallation) |
| 2026-12-13 23:19:37 | `sudo /usr/local/sbin/sxag-c06-run` ; création du compte `c06-1cdbd873e08f` |
| 2026-12-13 23:29:10 | `sudo … installer --check` puis `installer` (réinstallation) |
| 2026-12-13 23:29:28 | `sudo /usr/local/sbin/sxag-c06-run` ; création puis suppression du compte `c06-a91db8450332` |
| 2026-12-14 00:13:18 | `sudo … installer --check` |
| 2026-12-14 00:13:25 | `sudo … installer` (installation finale) |
| 2026-12-14 00:16:23 | `sudo /usr/local/sbin/sxag-c06-run` ; run de référence `e1b85a1f…` ; compte supprimé à 00:16:30 |
| 2026-12-14 00:32:17 | copie root du fichier de libération `release-e1b85a1f….json` de `/run/sxag-c06/` vers les preuves Lot 4B |
| 2026-12-14 00:35:44 | rapport de clôture Lot 4B (mtime) |

**Aucune ligne `--uninstall` n'apparaît dans `/var/log/auth.log` ni dans `/var/log/auth.log.1`.** Le dernier événement d'installation est celui de 00:13:25 ; les composants portent le `mtime` 00:13:34, soit la fin de cette installation. Le run de référence a eu lieu après, sans réinstallation.

### 5.2 Faits et indices

**Faits mesurés :**

1. Les hashs du lanceur et des trois fichiers du juge sont **identiques** au dépôt HEAD `e7bf609`, au worktree Lot 4B `19a479d` et au commit technique `920d2db`.
2. Les tailles du fragment sudoers (345) et de l'enregistrement (940) correspondent **exactement** aux modèles produits par l'installateur pour `anonymous` et `repo_path=/home/anonymous/sentinelX-lot4b`.
3. Les journaux d'authentification tracent toutes les installations et tous les runs vers `/home/anonymous/sentinelX-lot4b`.
4. Les `birth`/`mtime` des composants encadrent les installations de 23:03:48 et 00:13:25.
5. Le rapport de clôture Lot 4B cite les mêmes hashs pour le lanceur, le juge et le sudoers, et le run de référence `e1b85a1f…`.
6. Aucun `--uninstall` n'est journalisé.
7. Aucun processus, verrou, scope ou unité C06 n'est actif au moment de l'investigation.
8. Le checkout courant n'a pas été modifié par l'agent ; les fichiers suivis sont propres.

**Hypothèses :**

- **H1 (haute confiance) :** les quatre composants sont les artefacts de l'installation Lot 4B C06 réalisée depuis `/home/anonymous/sentinelX-lot4b`, et non des artefacts de la mission Lot 5 actuelle.
- **H2 (confiance moyenne) :** l'installation finale est celle de 2026-12-14 00:13:25, et les composants n'ont pas été remplacés depuis par un acteur root. Les hashs et `mtime` le suggèrent, mais un acteur root aurait pu réinstaller des fichiers identiques.
- **H3 (confiance faible) :** les composants ont été laissés en place après la clôture Lot 4B, probablement par oubli de retour arrière plutôt que par décision explicite. Le rapport de clôture documente la conservation des comptes 3/4, mais ne documente pas la conservation des quatre composants ; l'absence d'`--uninstall` est compatible avec un oubli.
- **H4 (inconnue) :** l'utilisateur ou un autre acteur peut encore avoir besoin de ces composants pour un usage Lot 4B/Lot 5. Aucun processus ni unité ne l'indique, mais l'intention n'est pas prouvable par les fichiers.

### 5.3 Niveau de confiance synthétique

| Question | Niveau | Justification |
|---|---|---|
| Les composants proviennent-ils du travail Lot 4B C06 ? | **Élevé** | hashs identiques, journaux d'installation, rapport de clôture, tailles modèles |
| Les composants sont-ils ceux de l'installation finale de 00:13:25 ? | **Moyen** | `mtime`/`birth` et absence d'installation ultérieure ; contenu root-only non lu |
| Les composants sont-ils encore nécessaires ? | **Inconnu** | aucun usage actif observé, mais aucune preuve d'inutilité |
| Leur conservation était-elle intentionnelle ? | **Faible / inconnu** | aucun `--uninstall` ; rapport de clôture muet sur les quatre composants |
| L'agent actuel les a-t-il créés ou modifiés ? | **Non** | aucune commande d'élévation, aucun `chmod`/`chown`, aucune écriture système |

---

## 6. Comportement exact de `--uninstall`

### 6.1 Point d'entrée

La commande documentée est :

```bash
cd /home/anonymous/sentinelX
sudo python3 -m sxag.harness.c06_linux.installer --uninstall
```

Elle doit être lancée par le propriétaire, en compte normal, depuis un checkout connu. **Elle n'a pas été exécutée par l'agent.**

Dans `installer.py::main()` :

1. `os.geteuid()` doit être `0`, sinon le programme affiche une erreur et retourne `3` ;
2. `rule_user` est `SUDO_USER` ou l'utilisateur courant ;
3. `repo` est `--repo` ou `default_repo()` (`parents[3]` du fichier `installer.py`) ;
4. le dépôt doit contenir `sxag/harness/c06_linux/launcher.py`, sinon retour `3` ;
5. si `--uninstall` est présent, `uninstall()` est appelé **avant** `preflight_checks()`. Aucun préflight (outils, cgroup, sudoers.d, `/run/lock`, fichiers du dépôt) n'est exécuté dans ce mode ;
6. les erreurs `RuntimeError` sont converties en JSON et retour `3` ; les autres exceptions (`OSError`, `IsADirectoryError`, etc.) ne sont pas capturées et peuvent produire une traceback.

### 6.2 Actions ordonnées de `uninstall()`

| Ordre | Action | Condition | Effet |
|---:|---|---|---|
| 1 | `lock_held()` | vérifie `/run/lock/sxag-c06-run.lock` | si le verrou est tenu ou illisible, `RuntimeError` et **aucune suppression** |
| 2 | `SUDOERS_PATH.unlink()` | si `path.exists()` | supprime `/etc/sudoers.d/sxag-c06` |
| 3 | `LAUNCHER_PATH.unlink()` | si `path.exists()` | supprime `/usr/local/sbin/sxag-c06-run` |
| 4 | `INSTALL_RECORD_PATH.unlink()` | si `path.exists()` | supprime `/etc/sxag/c06-install.json` |
| 5 | `shutil.rmtree(TRUSTED_DIR)` | si `TRUSTED_DIR.is_dir()` | supprime **tout** `/opt/sxag-c06/trusted`, y compris d'éventuels fichiers supplémentaires |
| 6 | vérification `SUDOERS_PATH.exists()` | après suppression | si le fragment est toujours présent, `RuntimeError` |
| 7 | `visudo -c` | global | si la configuration globale est invalide, `RuntimeError` **après** les suppressions |
| 8 | retour JSON | — | `{"uninstall": "ok", "removed": [...], "kept": {"runtime_venv": "...", "lock_file": "..."}}` |

### 6.3 Éléments supprimés

- `/etc/sudoers.d/sxag-c06` ;
- `/usr/local/sbin/sxag-c06-run` ;
- `/etc/sxag/c06-install.json` ;
- `/opt/sxag-c06/trusted` (récursivement, avec tout son contenu).

### 6.4 Éléments conservés

- `/opt/sxag-c06/venv` (runtime Python et paquets) ;
- `/run/lock/sxag-c06-run.lock` (même s'il est absent, il est listé dans `kept`) ;
- `/etc/sxag` (répertoire vide après suppression de l'enregistrement) ;
- `/opt/sxag-c06` (répertoire parent, contenant encore `venv`) ;
- `/usr/local/sbin` et son autre fichier `proc.sh` ;
- les comptes `c06-346022b1729e` et `c06-1cdbd873e08f`, leurs groupes et leurs HOMEs ;
- `/run/sxag-c06` s'il existe (staging) ;
- les preuves Lot 4B/Lot 5, les bundles, les journaux, le cache pip et les éventuels fichiers de preuve.

### 6.5 Idempotence et conditions d'échec

- **Idempotence partielle :** une deuxième exécution ne supprime plus rien (les chemins sont absents), mais elle exécute encore `visudo -c` et retourne `uninstall=ok` si la configuration globale est valide.
- **Verrou :** si un run C06 tient le verrou, la désinstallation est refusée avant toute suppression. Si le verrou est absent, `lock_held()` retourne faux.
- **Fichier sudoers :** si `unlink()` échoue (permissions, répertoire, montage), l'exception n'est pas convertie en `RuntimeError` par `main()` ; la sortie peut être une traceback et l'état peut être partiel.
- **Répertoire `trusted` :** `is_dir()` suit un lien symbolique ; `shutil.rmtree()` refuse un lien symbolique et peut échouer. Sur l'état actuel, c'est un répertoire régulier.
- **`visudo -c` global :** peut échouer à cause d'un autre fragment sudoers invalide, **après** que les quatre composants C06 ont été supprimés. Il n'y a pas de rollback.
- **Absence de confirmation :** `--uninstall` ne demande pas de confirmation, ne propose pas de `--dry-run`, ne sauvegarde pas les fichiers et n'affiche pas de diff avant suppression.
- **Absence de contrôle de provenance :** `uninstall()` ne lit pas le magic, la version, les hashs ou le `repo_path` de l'enregistrement ; il ne vérifie pas que les fichiers appartiennent à C06. Il supprime ce qui existe aux chemins fixes.
- **Absence de contrôle de version :** un enregistrement d'une autre version C06, ou un fichier déposé manuellement aux mêmes chemins, serait supprimé de la même façon.
- **Absence de contrôle des comptes :** `--uninstall` ne supprime aucun compte, aucun HOME, aucun scope systemd, aucun staging. Les résidus des runs 3 et 4 restent.

---

## 7. Risques de suppression accidentelle

### 7.1 Risques intrinsèques

| Risque | Probabilité sur l'état actuel | Impact | Mitigation possible |
|---|---|---|---|
| Suppression d'un fichier qui n'appartient pas à C06 mais occupe un chemin fixe | Faible (fichiers attendus, hashs conformes) | Moyen à élevé | vérifier le contenu root-only et les hashs avant exécution |
| `rmtree` du répertoire `trusted` contenant des fichiers supplémentaires | Faible (exactement 3 fichiers observés) | Moyen | vérifier la liste exacte avant exécution |
| Suppression partielle puis échec `visudo` | Faible (configuration globale vraisemblablement valide) | Moyen | accepter qu'un échec `visudo` survienne après suppression ; inspecter sans relancer aveuglément |
| Course avec un run C06 qui démarre après `lock_held()` | Très faible (aucun run/verrou actif) | Moyen | vérifier l'absence de processus/verrou juste avant |
| Suppression d'un lien symbolique ou d'un montage | Très faible (aucun lien observé) | Variable | vérifier `namei`/`readlink` avant |
| Suppression d'une autre installation C06 ou d'une version différente | Faible (un seul enregistrement, hashs cohérents) | Moyen | vérifier le magic/version/hash de l'enregistrement |
| Perte de l'enregistrement ou du fragment sans sauvegarde | Certaine (pas de backup) | Faible à moyen | copier les fichiers root-only avant, si le propriétaire le souhaite |
| `--rebuild-venv` supprime le venv sans contrôle de confiance | Hors `--uninstall` ; non utilisé par le wrapper | Moyen | ne pas utiliser `--rebuild-venv` sans décision explicite |

### 7.2 Facteurs qui réduisent le risque sur cette machine

- Les quatre chemins contiennent exactement les artefacts attendus ; le lanceur et le juge ont les hashs du dépôt et du worktree Lot 4B.
- Le répertoire `trusted` ne contient **que** les trois fichiers attendus, tous `0444 root:root`.
- Aucun lien symbolique n'a été observé sur les quatre chemins.
- Les répertoires parents sont `root:root` et non inscriptibles par groupe/autres.
- Aucun processus, verrou, scope ou unité C06 n'est actif.
- Le fragment sudoers est actif et la règle C06 est visible dans la politique sudo ; cela suggère que le fichier est bien formé.
- Le rapport de clôture Lot 4B cite les mêmes hashs et le même run de référence.

### 7.3 Facteurs qui augmentent le risque

- **Aucun contrôle de provenance dans `uninstall()`** : le code supprime les chemins fixes sans lire l'enregistrement.
- **`rmtree` est récursif** : tout contenu supplémentaire dans `trusted` serait perdu.
- **Pas de sauvegarde, pas de confirmation, pas de dry-run.**
- **`visudo -c` après suppression** : un échec peut laisser la machine dans un état partiel, sans rollback.
- **Contenu root-only non vérifié** : l'agent ne peut pas prouver que le fragment sudoers et l'enregistrement sont exactement ceux attendus.
- **Résidus non couverts** : les comptes 3/4 et leurs HOMEs restent après `--uninstall` ; ils ne sont pas un risque de suppression, mais un risque d'état résiduel.

---

## 8. Risques d'installation et de dépendances

### 8.1 Exécution root du code du checkout

L'installateur est exécuté par `sudo python3 -m sxag.harness.c06_linux.installer` depuis le checkout courant. Il exécute donc **le code Python du checkout avec les privilèges root**. Le wrapper vérifie que le module est importé depuis le checkout courant et que `driver.py` est celui du checkout, mais il **n'exige pas un arbre Git propre** : il enregistre `git_dirty` et continue.

Sur cette machine :

- l'arbre **suivi** est propre au HEAD `e7bf609` ;
- de nombreux fichiers **non suivis** existent (autres travaux) ;
- le code C06 suivi est propre et identique au worktree Lot 4B.

**Condition propriétaire :** exécuter l'installation depuis un checkout connu, au HEAD `e7bf609`, sans fichier non suivi susceptible de masquer le paquet `sxag` (le wrapper vérifie le chemin du module et le préflight, mais cette vérification n'est pas une signature cryptographique du checkout).

### 8.2 Écrasement des chemins fixes

L'installateur :

- copie le lanceur par `shutil.copyfile()` vers `/usr/local/sbin/sxag-c06-run`, puis `chmod 0755`/`chown root:root` ;
- remplace les trois fichiers de `trusted` (unlink puis copie) et laisse les éventuels fichiers supplémentaires ;
- écrit le fragment sudoers directement, puis `chmod 0440`/`chown root:root` et `visudo -c -f` ;
- écrit l'enregistrement via un fichier temporaire puis `os.replace()`.

Il **n'y a pas de sauvegarde ni de rollback interne** en cas d'échec après l'installation du lanceur ou du juge. Le wrapper tente un `--uninstall` après un échec d'installation, mais l'installateur seul peut laisser un état partiel.

### 8.3 pip, PyPI et intégrité

- L'installateur crée le venv avec `python -m venv --copies`, retire le lien `lib64`, installe les paquets avec `pip install -q` et applique `chmod -R a+rX,go-w`.
- Les versions épinglées sont `rich==15.0.0`, `PyYAML==6.0.3`, `typer==0.27.2`.
- **Les dépendances transitives ne sont pas épinglées** : `annotated-doc`, `markdown-it-py`, `mdurl`, `Pygments`, `shellingham` sont résolues par pip.
- **Aucun hash de paquet n'est vérifié** : pas de `--require-hashes`, pas de `--no-deps`, pas de contrainte d'index, pas de lockfile avec hashs.
- Le venv actuel contient `pip 24.0` et les versions installées ; `pip check` ne signale aucune rupture. Les métadonnées `INSTALLER` indiquent `pip` ; il n'y a pas de `direct_url.json`.
- **Le venv préexistant est réutilisé** si `runtime_tree_trust()` passe et si l'import de `rich`, `yaml`, `typer` réussit. C'est le cas actuel : 2 226 fichiers, 189 répertoires, 0 lien, 0 fichier spécial, tout `root:root`, aucun droit d'écriture groupe/autres. L'installation ne devrait donc pas retélécharger les paquets, sauf si le venv est jugé non fiable ou si `--rebuild-venv` est utilisé.
- **Le contrôle de confiance du venv vérifie l'ownership, les modes, l'absence de liens et l'interpréteur, pas les hashs des paquets.** Un paquet altéré mais root-owned, non inscriptible et de version correcte passerait le contrôle. C'est un risque résiduel de chaîne d'approvisionnement.
- **`--rebuild-venv` est destructif** : `shutil.rmtree(RUNTIME_VENV)` est exécuté après seulement la vérification que le venv et `/opt/sxag-c06` ne sont pas des liens symboliques, **sans vérifier l'ownership ni la confiance de l'arbre**. Le wrapper n'utilise pas cette option, mais le propriétaire ne doit pas la lancer à la légère.

### 8.4 Règle sudoers et surface du lanceur

- La règle C06 est étroite : `anonymous ALL=(root) /usr/local/sbin/sxag-c06-run`, sans `NOPASSWD`.
- Le lanceur n'accepte aucun argument, sauf `--probe` (sonde de verrou) ; les autres arguments sont refusés. Le run normal est sans argument.
- Le lanceur exécute le juge installé (`/opt/sxag-c06/trusted/verify.py`) et le driver depuis le staging, avec des chemins et des hashs vérifiés.
- **Le lanceur est un gros script Python exécuté en root** : toute vulnérabilité du lanceur ou du juge deviendrait une vulnérabilité root. Les hashs et les contrôles d'intégrité réduisent le risque de substitution, pas le risque de bug.
- Pour `anonymous`, la règle C06 n'ajoute pas une capacité d'administration : l'utilisateur a déjà `(ALL : ALL) ALL` via le groupe `sudo`. Pour un autre `rule_user`, la règle accorderait une voie d'exécution root supplémentaire.
- Le wrapper vérifie `rule_user == current_user`, `repo == REPO_ROOT`, `runtime_python` sous `/opt/sxag-c06/venv` et `launcher.path == /usr/local/sbin/sxag-c06-run`.

### 8.5 Réseau, espace disque, autres effets

- Le wrapper n'invoque ni `apt`, ni `dnf`, ni `pip`, ni `curl`, ni `wget`. Le seul accès réseau possible est `pip` pendant l'installation, si le venv doit être construit ou reconstruit.
- L'installation écrit uniquement dans `/opt/sxag-c06/`, `/usr/local/sbin/sxag-c06-run`, `/etc/sudoers.d/sxag-c06` et `/etc/sxag/`.
- Aucun daemon, service, timer ou tâche `at` n'est créé par l'installateur. Le lanceur crée un scope systemd éphémère pendant le run et le supprime.
- Espace disque : `/` a environ 99 Go libres, `/home` environ 13 Go libres ; le venv et les preuves tiennent dans l'espace disponible.
- Le wrapper crée un répertoire de preuves `0700` sous `sxag/evidence/lot-5/desktop-2.5.1/c06-privileged/<timestamp>/` et refuse les chemins de preuves protégés.

---

## 9. Vérifications de sécurité du script propriétaire

### 9.1 Contrôles statiques

| Contrôle | Résultat |
|---|---|
| SHA-256 du script | `d1a89564ac745f6581bc8f2e934882f2b9b210fd327da6184c6fccaaae7e690b` — conforme au rapport de livraison |
| `bash -n` | `rc=0` |
| `shellcheck -x` | `rc=0`, aucun avertissement |
| Refus d'exécution en root | `EUID == 0` → message d'erreur, exit 2 |
| Un seul point d'exécution sudo | `run_cmd` → `sudo -- "${cmd[@]}"` |
| Quatre commandes privilégiées | `installer --check`, `installer`, `sxag-c06-run`, `installer --uninstall` |
| `sudo -S` / `SUDO_ASKPASS` | absents |
| `sudo opencode` / `sudo ai.opencode` | absents |
| `apt` / `dnf` / `yum` / `pip` dans le wrapper | absents |
| `eval` / `shell=True` / `os.system` | absents du wrapper et des scripts C06 examinés |
| Mot de passe sudo | jamais lu, capturé ou journalisé ; stdin attaché au terminal |
| Preuves protégées | hashs avant/après + manifeste scellé 16/16 |
| Répertoire de preuves | `0700`, timestampé, jamais écrasé, chemins protégés refusés |
| Nettoyage | trap `EXIT INT TERM` ; `--uninstall` tenté après toute tentative d'installation |

### 9.2 Ordre d'exécution

1. Refus si root.
2. Résolution du dépôt, création du répertoire de preuves, trap de nettoyage.
3. Sélection de Python (venv du dépôt si présent, sinon `python3`), vérification ≥ 3.11.
4. Écriture du helper de manifeste et du plan.
5. Métadonnées : `git rev-parse`, `git branch`, `git status`, `sha256sum` du script, `id`, `uname`, version Python, disponibilité de `sudo`, import du module C06 et vérification du chemin.
6. Preuves protégées avant : hashs des 6 chemins + manifeste scellé 16/16.
7. **Détection des quatre composants préexistants** : si l'un existe, `BLOCKED` **avant tout sudo**.
8. Préflight non privilégié : `check=ok`, `failed=0`.
9. Tests ciblés : `178 passed, 1 skipped` (ou `--skip-tests`).
10. En mode `--plan` : vérification des preuves après, statut `NOT_EXECUTED` si tout est bon.
11. En mode `--execute` : confirmation interactive (`C06`), puis `installer --check`, `installer`, `sxag-c06-run`, `verify-bundle` natif, copie dédiée, `verify-bundle` copie, `--uninstall`, preuves après, statut final.

### 9.3 Ce que le script vérifie bien

- Il **ne lance aucun sudo** si un composant préexiste, si une preuve protégée est absente/altérée, si le manifeste échoue, si le préflight échoue ou si les tests échouent.
- Il vérifie que le module C06 est importé depuis le checkout courant et que `driver.py` est celui du checkout.
- Il vérifie que l'installation retourne `install=ok`, `rule_user == current_user`, `repo == REPO_ROOT`, `runtime_python` sous le venv et `launcher.path` attendu.
- Il vérifie que le lanceur retourne un JSON valide, un verdict cohérent avec le code de sortie, et un bundle natif existant.
- Il revérifie le bundle natif et sa copie avec `verify-bundle`, et vérifie que le verdict revérifié correspond au verdict du lanceur.
- Il vérifie les preuves protégées avant et après, y compris le manifeste scellé 16/16.
- Il tente l'`--uninstall` après toute tentative d'installation, y compris en cas d'échec ou d'interruption.
- Il conserve un `FAIL` du lanceur comme `FAIL` ; il ne le convertit pas en `PASS`.

### 9.4 Limites du script

- Il **ne lit pas** le contenu root-only de l'enregistrement ou du fragment sudoers ; il se contente de vérifier leur existence dans `check_preexisting_components()`.
- Il **n'exige pas** un arbre Git propre ; il enregistre `git_dirty` et continue.
- Il **ne vérifie pas** les hashs des paquets du venv ; il s'appuie sur `runtime_tree_trust()` et sur les versions.
- Il **ne vérifie pas** que les quatre chemins sont absents après `--uninstall` ; il se fie au JSON `uninstall=ok` de l'installateur.
- Il **ne vérifie pas** les comptes résiduels `c06-*` ; il ne les considère pas comme des composants préexistants.
- Il **ne vérifie pas** `visudo -c` global lui-même ; c'est l'installateur qui le fait.
- `--yes` saute la confirmation interactive ; le rapport de livraison le déconseille.
- Le script peut être lancé depuis un checkout dont les fichiers non suivis ne sont pas maîtrisés ; le contrôle du chemin du module et le préflight réduisent ce risque, sans le supprimer.

### 9.5 Test `--plan` antérieur

Le rapport de livraison documente un test `--plan --skip-tests` :

- `rc=2`, `FINAL STATUS: BLOCKED` sur les composants préexistants ;
- preuves protégées `PASS` avant/après ;
- manifeste 16/16 vérifié ;
- 14 commandes capturées ;
- arrêt **avant tout sudo**.

Le répertoire de preuve de ce test (`/tmp/opencode/c06-plan-final/20261216T035659Z/`) n'était plus présent au moment de l'investigation ; le test n'a donc pas été rejoué. Les contrôles courants `preflight`, `pytest`, `bash -n`, `shellcheck` et manifeste passent, et le code de garde préexistante est inchangé au HEAD.

---

## 10. Éléments non vérifiables et recommandation finale

### 10.1 Éléments `NOT VERIFIED`

| Élément | Raison | Conséquence |
|---|---|---|
| Contenu exact de `/etc/sudoers.d/sxag-c06` | `0440 root:root`, illisible sans élévation | hash et règle exacte non prouvés par l'agent ; la taille et la politique sudo active sont des indices |
| Contenu exact de `/etc/sxag/c06-install.json` | `0600 root:root`, illisible sans élévation | magic, version, `repo_path`, hashs et `installed_at` non lus ; la taille 940 est un indice |
| Hash réel du fragment sudoers | fichier illisible | le hash `6d442578…` vient du rapport de clôture, pas d'un calcul de l'agent |
| Hash réel de l'enregistrement | fichier illisible | le hash `d933d913…` est celui d'un **modèle**, pas du fichier |
| `visudo -c` global | nécessite root ; non exécuté | la validité globale de la configuration sudoers n'est pas prouvée |
| Statut `shadow` verrouillé des comptes `c06-*` | `/etc/shadow` illisible | le statut est rapporté par les observations Lot 4B, pas revérifié |
| Contenu des HOMEs `c06-*` | `0700`, propriétaires `c06-*` | contenu inconnu ; non inspecté |
| Provenance exacte du venv | pas de hashs de paquets, pas de `direct_url.json` | versions et trust vérifiés, intégrité de contenu non prouvée |
| Absence d'un usage futur des composants | intention non observable | un acteur root pourrait réutiliser les composants |
| Intention de conservation | pas de document explicite | hypothèse H3 (oubli probable) non prouvée |

### 10.2 Recommandation

**`PROCEED WITH OWNER CONDITIONS`**

La provenance est suffisamment établie et l'état observé est suffisamment propre pour que la désinstallation soit **envisageable**, mais elle ne doit pas être exécutée « à l'aveugle » : `--uninstall` supprime des chemins fixes sans contrôle de provenance et conserve des résidus. Les conditions suivantes sont **obligatoires** avant toute exécution.

#### Conditions préalables (lecture seule, propriétaire)

1. **Lire et vérifier les deux fichiers root-only** avant suppression :
   - `/etc/sxag/c06-install.json` : confirmer `magic = "sxag-c06-install-record-v1"`, `version = 1`, `launcher_sha256 = d52e4e79…`, `sudoers_sha256 = 6d442578…`, `trusted_sha256` = les trois hashs mesurés, `repo_path = /home/anonymous/sentinelX-lot4b` (ou le checkout attendu), `sudo_rule_user = anonymous`.
   - `/etc/sudoers.d/sxag-c06` : confirmer la règle unique `anonymous ALL=(root) /usr/local/sbin/sxag-c06-run`, sans `NOPASSWD`, et le hash `6d442578…`.
   - Si l'un de ces éléments diffère, **ne pas désinstaller** : passer en `BLOCKED — OWNER INVESTIGATION REQUIRED`.

2. **Confirmer qu'aucun run C06 n'est actif** : aucun processus `/usr/local/sbin/sxag-c06-run`, aucun compte `c06-*` avec processus, aucun scope/unité `c06-*`, aucun verrou `/run/lock/sxag-c06-run.lock` tenu, aucun staging `/run/sxag-c06` en cours.

3. **Confirmer qu'aucun autre usage ne dépend des composants** : pas d'autre tâche Lot 4B/Lot 5 en cours, pas de script ou de service utilisant `/usr/local/sbin/sxag-c06-run` ou `/etc/sudoers.d/sxag-c06`, pas de besoin de conserver l'installation pour une comparaison ultérieure.

4. **Confirmer que `/opt/sxag-c06/trusted` ne contient que les trois fichiers attendus** (`constants.py`, `proof.py`, `verify.py`) et aucun fichier ajouté manuellement. Si des fichiers supplémentaires existent, les sauvegarder ou les déplacer avant `--uninstall`.

5. **Accepter les résidus** : `--uninstall` conserve `/opt/sxag-c06/venv`, `/run/lock/sxag-c06-run.lock` (s'il existe), `/etc/sxag`, `/opt/sxag-c06`, les deux comptes `c06-346022b1729e` et `c06-1cdbd873e08f` et leurs HOMEs. La suppression de ces comptes/HOMEs est une **décision séparée**, non couverte par `--uninstall` et non recommandée dans cette procédure.

#### Exécution (propriétaire uniquement)

6. Se placer dans le checkout connu `e7bf609`, en compte normal, sans `PYTHONPATH` dirigé vers un autre dépôt, et lancer la commande documentée :

   ```bash
   cd /home/anonymous/sentinelX
   sudo python3 -m sxag.harness.c06_linux.installer --uninstall
   ```

   Ne pas utiliser `sudo bash`, ne pas modifier le script, ne pas utiliser `--rebuild-venv`.

7. Vérifier la sortie JSON :
   - `uninstall = ok` ;
   - `removed` contient exactement les quatre chemins attendus (ou moins si certains étaient déjà absents) ;
   - `kept` contient `runtime_venv` et `lock_file`.

8. Vérifier après coup :
   - `/etc/sudoers.d/sxag-c06`, `/usr/local/sbin/sxag-c06-run`, `/etc/sxag/c06-install.json`, `/opt/sxag-c06/trusted` sont absents ;
   - `visudo -c` global est valide (si l'`--uninstall` a retourné une erreur `visudo` après suppression, ne pas relancer aveuglément : inspecter la configuration) ;
   - les preuves protégées et le manifeste scellé sont inchangés ;
   - les deux comptes `c06-*` sont toujours présents et n'ont pas de processus.

9. Relancer le wrapper en mode plan :

   ```bash
   bash scripts/sxag-c06-privileged-validation.sh --plan
   ```

   Attendre `NOT_EXECUTED` (et non `BLOCKED` sur composants préexistants) avant d'envisager `--execute`.

#### Conditions d'arrêt

Passer à **`BLOCKED — OWNER INVESTIGATION REQUIRED`** si :

- le contenu root-only ne correspond pas aux hashs/magic attendus ;
- un fichier supplémentaire est présent dans `trusted` et ne peut pas être sauvegardé ;
- un run, un verrou, un scope ou un processus C06 est actif ;
- un autre usage des composants est identifié ;
- `visudo -c` global est déjà invalide avant l'opération ;
- l'`--uninstall` échoue partiellement ou laisse un état incohérent ;
- le propriétaire n'accepte pas les résidus (venv, lock, comptes 3/4).

### 10.3 Conclusion

L'installation C06 préexistante est **cohérente avec le travail Lot 4B** et ne montre pas de signe d'altération : hashs conformes, tailles conformes, chemins attendus, aucun processus actif. La désinstallation est **techniquement réalisable** et **raisonnablement encadrée** par les conditions ci-dessus, mais elle reste une opération destructive sur des chemins fixes, sans contrôle de provenance interne et sans rollback.

En conséquence :

- **ne pas** exécuter `--uninstall` sans les vérifications root-only et les confirmations ci-dessus ;
- **ne pas** considérer la désinstallation comme « safe by default » ;
- **ne pas** supprimer les comptes `c06-*` dans le cadre de cette procédure ;
- **ne pas** déclarer C06 validé, ni merger, ni activer, ni revendiquer une capacité `FULL`.

**C06 reste `BLOCKED` jusqu'à un run Linux privilégié réel autorisé, produit et revu par le propriétaire.**

---

## Annexe A — Commandes read-only principales

```text
git status --porcelain=v1
git diff --stat
git diff --cached --stat
git rev-parse HEAD
git log --oneline --decorate -12
git -C /home/anonymous/sentinelX-lot4b rev-parse HEAD
git show HEAD:sxag/harness/c06_linux/launcher.py | sha256sum
stat -c '%n|%F|%a|%U:%G|%s|%y|%w' <composants>
sha256sum <composants et fichiers du dépôt>
cmp -s <fichier installé> <fichier du dépôt>
readlink -f <composants>
namei -l <composants>
getfacl -p <composants>
getfattr -d -m- <composants>
getcap <composants>
lsattr -d <composants>
find /opt/sxag-c06/venv -type l
find /opt/sxag-c06/venv \( ! -user root -o ! -group root \)
find /opt/sxag-c06/venv -perm /022
/opt/sxag-c06/venv/bin/python -m pip check
/opt/sxag-c06/venv/bin/python -m pip list --format=freeze
venv/bin/python -m pytest -q tests/test_sxag_c06_linux.py tests/test_sxag_c06_linux_integration.py
venv/bin/python -m sxag.harness.c06_linux.runner preflight
bash -n scripts/sxag-c06-privileged-validation.sh
shellcheck -x scripts/sxag-c06-privileged-validation.sh
grep -aE 'sxag|installer|sxag-c06-run|user(add|del)' /var/log/auth.log /var/log/auth.log.1
```

## Annexe B — Checkpoints Shared Memory

| Stage | Handoff ID | Base |
|---|---|---|
| START | `551aec03-fdb4-4490-a23f-8f68954df637` | `e7bf609bb3a3e938424cb5650e47573b2f1fb1db` |
| STEP (inspection des composants) | `77d498ba-f9a4-4034-ab4b-7c5b209fdc82` | `e7bf609bb3a3e938424cb5650e47573b2f1fb1db` |
| STEP (analyse `--uninstall`, risques et rédaction du rapport) | `89b1e816-e603-4f16-8ac9-e5588a664331` | `e7bf609bb3a3e938424cb5650e47573b2f1fb1db` |
| END | `6ddff023-26f6-4e65-ab3b-15129c022056` | `5b46886999ca0bb4bfb63f6afa27091e92edf509` |

## Annexe C — Références

- `scripts/sxag-c06-privileged-validation.sh`
- `agent-exchange/SXAG-LOT5-C06-PRIVILEGED-SCRIPT.md`
- `agent-exchange/SXAG-LOT5-BLOCKED-RECONCILIATION.md`
- `sxag/harness/c06_linux/installer.py`
- `sxag/harness/c06_linux/constants.py`
- `sxag/harness/c06_linux/launcher.py`
- `sxag/harness/c06_linux/README.md`
- `/home/anonymous/sentinelX-lot4b/agent-exchange/ecc-core-editor-adapters/C06-LINUX-VALIDATION-CLOSURE-2026-12-14.md`
- `sxag/evidence/lot-4b/e1b85a1f-431e-4253-8dd3-3b56ce37c487/`
- `sxag/evidence/lot-5/desktop-2.5.1/manifest.json`
- `sxag/evidence/lot-5/desktop-2.5.1/functional/5645e0e6-8db7-44db-a892-32b768c7e850/run-result.json`
- `docs/IMPLEMENTATION-TRACKING.md` (Lot 4B C06 et Lot 5 R2)
