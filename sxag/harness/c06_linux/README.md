# Lot 4B — validation Linux réelle du C06 (`sxag/harness/c06_linux`)

Implémentation de la méthode de référence **C8 §7.4** (`ECC-IMPLEMENTATION-CONTRACT-C8.md`)
et du plan **C.2 / C.2.2** (`implementation-plan.md`) : le contrôle C06
« corrélation événement ↔ Finding » quitte le statut `BLOCKED` fixture-only du
harnais Lot 4A (MOCK) pour une validation exécutée sur un vrai Linux, avec des
preuves authentifiées et un nettoyage *fail-closed*.

> Le harnais Lot 4A (MOCK) **conserve** son C06 `BLOCKED` : IC-T11 interdit de
> lever ce statut sans run réel sur le tuple déclaré, et un run MOCK n'est pas
> un run réel. Ce sous-paquet produit le run réel ; `bridge.py` est le point
> d'intégration d'un futur RunResult Lot 4B.

## Architecture

| Module        | Rôle                                                                 |
|---------------|----------------------------------------------------------------------|
| `constants`   | constantes de protocole partagées (drift contrôlé par tests)          |
| `proof`       | schéma strict de la preuve, HMAC du driver, classification A/B/C, matrice de verdicts |
| `driver`      | script autonome exécuté **sous le compte du run** dans le scope ; pilote la vraie pipeline SentinelX et écrit l'enveloppe `{payload, mac}` |
| `verify`      | juge final root (contrôles d'isolation I01–I10, bloc fonctionnel, classement, verdict, manifeste de digests) |
| `launcher`    | script autonome installé (`/usr/local/sbin/sxag-c06-run`, 0755 root) orchestrant les treize étapes |
| `installer`   | installation root : préconditions (séparées privilégié/non-privilégié), venv runtime **vérifié**, lanceur, juge de confiance, règle sudoers étroite, enregistrement |
| `bridge`      | `control_row_from_proof()` : preuve vérifiée → ligne de contrôle RunResult |
| `runner`      | CLI : `preflight` (lecture seule, **exécutable sans root**), `verify-bundle`, `bridge` |

`driver.py`, `proof.py`, `constants.py`, `verify.py` et `launcher.py` sont
**autonomes** (bibliothèque standard seule pour le lanceur ; runtime minimal
`rich`/`PyYAML`/`typer` pour le driver) : ils sont copiés tels quels dans le
répertoire d'échange du run et exécutés depuis celui-ci. La dérive de
constantes dupliquées est détectée par `tests/test_sxag_c06_linux.py`.

## Méthode (C8 §7.4 / plan C.2.2)

1. vérification de l'enregistrement d'installation et de l'empreinte du lanceur ;
   vérification que le **juge de confiance** installé (`/opt/sxag-c06/trusted/`,
   root-owned 0444, empreintes SHA-256 consignées à l'installation) est conforme ;
2. verrou exclusif root `flock(LOCK_EX|LOCK_NB)` 0600, acquis **avant** le premier
   processus de test ; un second lancement est refusé (sonde `--probe`) ;
3. compte système éphémère `c06-<uuid>` : `nologin`, mot de passe verrouillé,
   HOME `0700`, aucune clé/cron/at/service ;
4. étape du code SentinelX + scripts du harnais dans `/run/sxag-c06/<run_id>/code/` ;
   copie **sûre** (`lstat` + `O_NOFOLLOW|O_CLOEXEC` + `fstat`, destination
   exclusive `O_EXCL|O_NOFOLLOW`) : aucun lien symbolique du dépôt n'est suivi en
   root ; manifeste de digests produit ;
5. scope systemd dédié (`--uid=<compte>`, `Delegate=no`) ; le chemin sysfs **réel**
   est dérivé de `ControlGroup` (`systemctl show`), jamais deviné — un scope
   système appartient par défaut à `system.slice`, pas à la racine du cgroup v2 ;
   suivi `cgroup.procs` + `systemd-cgls` au démarrage, pendant, après ;
6. scans `/proc` du UID du run : aucun processus hors groupe ;
7. audit root des bases SQLite sous le HOME du run ;
8. **barrière de suppression** : `cgroup.procs` vide **et** aucun processus du UID
   éphémère vérifiés juste avant `userdel` ; si des processus subsistent, le compte
   et le HOME sont **conservés** et l'erreur est consignée (aucun succès de
   nettoyage annoncé sans preuve) ; en cas d'échec après lancement, le **scope
   entier** est tué (`systemctl kill --kill-whom=all`), pas seulement le client
   `systemd-run` ;
9. juge final : seul le juge **installé** (`/opt/sxag-c06/trusted/verify.py`) est
   exécuté, avec ses empreintes revérifiées juste avant l'exécution (ferme la
   fenêtre TOCTOU) ; interprète isolé `-E -s -B` (bloque l'injection `PYTHONPATH`
   via un compte non-root) ; le code du dépôt utilisateur n'est **jamais** exécuté
   en root, et aucun commande `git` n'est lancée en root (le HEAD est lu depuis
   les métadonnées `.git`, l'état « dirty » est déterminé via `runuser` non-root) ;
   nonce éphémère transmis par **environnement** → verdict ;
10. copie des preuves dans `sxag/evidence/lot-4b/<run_id>/`, propriété rendue à
    l'utilisateur sudo ;
11. suppression du répertoire d'échange, libération du verrou en dernier lieu.

Toute panne de nettoyage, de verrou ou de vérification est *fail-closed* :
verdict `BLOCKED`, erreurs consignées, aucune preuve manquante convertie en succès.

### Juge de confiance (correctif sécurité 1)

L'installation pose `verify.py`/`proof.py`/`constants.py` dans
`/opt/sxag-c06/trusted/` (root:root, 0444, répertoire 0755 root) et consigne leurs
empreintes SHA-256 dans l'enregistrement d'installation. Avant **chaque** run, le
lanceur vérifie que le répertoire est root-owned et non inscriptible, et que les
empreintes correspondent ; juste avant l'exécution du juge, il **revérifie** les
trois empreintes (TOCTOU). Un juge non conforme → `BLOCKED`, sans exécution. Le
`verify.py` du dépôt utilisateur n'est jamais exécuté en root. L'`--uninstall`
retire le répertoire installé.

### Scénarios A / B / C (plan C.2.1)

- **Cas A** — Finding créé **et** lié (`finding_id` dans `events.details`) → `PASS`.
- **Cas B** — observation / initialisation silencieuse / hôte whitelisté, sans
  Finding → `PASS`.
- **Cas C** — Finding persisté mais liaison `sentinel_link_finding()` **absente**
  (état documenté « liaison non fatale absente ») → `FAIL`. Le driver reproduit
  cet état via les APIs réelles ; la classification le détecte côté root.

Le cas C reste donc un **`FAIL` réel dans sa classification** : c'est la
**détection négative attendue**, pas une régression. La qualification positive
(A et B) est évaluée séparément ; le cas C unique classé `FAIL` ne la fait pas
échouer, mais un cas A/B en échec ou plusieurs cas C produisent un `FAIL`.
Les contrôles d'isolation I01–I10 peuvent être intégralement `PASS` dans ce run.

## Verdicts

| Verdict   | Code | Sens                                                        |
|-----------|------|-------------------------------------------------------------|
| `PASS`    | 0    | isolation établie + cas positifs A/B réussis + exactement un cas C détecté `FAIL` (ou aucun cas C pour une qualification strictement positive) |
| `FAIL`    | 1    | échec d'un cas positif A/B ou plusieurs cas C (incohérence réelle inattendue) |
| `BLOCKED` | 2    | garanties/preuves non établies (isolation, verrou, compte, driver incomplet…) |

Matrice `decide_verdict` : toute isolation non-`PASS` → `BLOCKED` ; driver
incomplet/non authentifié → `BLOCKED` ; classification A/B `FAIL` ou plus d'un
cas C `FAIL` → `FAIL` ; classification `BLOCKED` ou delta incohérent →
`BLOCKED` ; sinon `PASS`. La ligne de classification du cas C conserve son
verdict `FAIL` dans la preuve.

La gate Lot 6 exige en plus une preuve C06 `PASS`, les cas A/B présents et un
seul cas C classé `FAIL` (détection négative démontrée).

## Installation et exécution

### Ce que fait exactement `sudo python3 -m sxag.harness.c06_linux.installer`

- `python3 -m <module>` demande à Python d'importer le module
  `sxag.harness.c06_linux.installer` depuis le **checkout courant** : la racine
  du dépôt est ajoutée à `sys.path` par l'interpréteur lorsque la commande est
  lancée **depuis la racine du dépôt** (sinon, poser `PYTHONPATH=<racine>`).
  Cela **ne signifie pas** que SXAG est installé globalement : rien n'est écrit
  dans `site-packages`, aucun `pip install sxag` n'a lieu et rien n'est nécessaire
  avant l'installation C06 (voir « Faut-il installer SXAG séparément ? »).
- **Le code exécuté est celui du checkout courant.** Avec `sudo`, c'est
  exactement ce code — y compris ses modules frères et ses dépendances telles que
  résolues dans l'arborescence courante — qui tourne **avec les privilèges
  root**. Le propriétaire doit donc lancer la commande depuis un checkout dont
  il connaît l'état (HEAD vérifiable, cf. `repo_commit` consigné dans les
  observations du run). Aucune garantie antérieure à root n'est revendiquée :
  si le checkout lui-même est compromis, la compromission s'exécute avec les
  privilèges demandés — c'est inhérent au modèle « l'opérateur fait confiance à
  son propre dépôt » et cela reste dans la frontière de confiance C8.
- **Dépendances de l'installeur** : la **bibliothèque standard Python seule**
  (`argparse`, `datetime`, `fcntl`, `hashlib`, `json`, `os`, `pwd`, `shutil`,
  `stat`, `subprocess`, `sys`, `pathlib`). Aucun paquet tiers n'est nécessaire
  pour exécuter l'installeur ; le `python3` système (3.11+) suffit.
- **Dépendances du run** : les paquets tiers (`rich`, `PyYAML`, `typer`, versions
  épinglées) ne sont pas installés sur le système ; l'installeur les place dans
  le **runtime isolé** `/opt/sxag-c06/venv` (lui-même créé par `venv` depuis le
  `python3` système puis rempli par `pip`), que seul le lanceur exécute. Le
  juge de confiance (`verify.py`) et le lanceur n'utilisent que la bibliothèque
  standard.

### Trois strates, ne pas les confondre

| Strate | Emplacement | Privilège | Rôle |
|--------|-------------|-----------|------|
| Code source SXAG | le dépôt (`/chemin/vers/sentinelX`) | utilisateur non privilégié | source de l'installeur, du lanceur, du juge, des tests |
| Runtime isolé | `/opt/sxag-c06/venv` (venv), `/opt/sxag-c06/trusted/` (juge installé 0444) | root, écrit par l'installeur | environnement d'exécution du run et du juge de confiance |
| Composants système | `/usr/local/sbin/sxag-c06-run` (0755), `/etc/sudoers.d/sxag-c06` (0440), `/etc/sxag/c06-install.json` (0600) | root | voie d'élévation étroite, état d'installation |

### Faut-il installer SXAG séparément avant l'installation C06 ?

**Non.** Le paquet `sxag` n'a pas besoin d'être installé globalement : toutes les
commandes `python3 -m sxag...` résolvent le paquet depuis la racine du dépôt cour
(le `-m` ajoute le répertoire courant à `sys.path`). Aucun `pip install sxag`
n'est ajouté — il serait inutile (le code est déjà local), élargirait la surface
d'installation système et créerait un doublon de source. La seule condition est
d'exécuter les commandes depuis la racine du dépôt (ou avec `PYTHONPATH`).

### Répertoire d'exécution de chaque commande

| Commande | Répertoire | Privilège |
|----------|-----------|-----------|
| `python3 -m sxag.harness.c06_linux.runner preflight` | racine du dépôt | non-root |
| `python3 -m pytest tests/test_sxag_c06_linux*.py` | racine du dépôt | non-root |
| `sudo python3 -m sxag.harness.c06_linux.installer --check` | racine du dépôt | **root** |
| `sudo python3 -m sxag.harness.c06_linux.installer` | racine du dépôt | **root** |
| `sudo /usr/local/sbin/sxag-c06-run` | n'importe lequel | **root** |
| `python3 -m sxag.harness.c06_linux.runner verify-bundle --evidence-dir …` | racine du dépôt (ou n'importe lequel) | non-root |
| `python3 -m sxag.harness.c06_linux.runner bridge --proof …` | racine du dépôt (ou n'importe lequel) | non-root |
| `sudo python3 -m sxag.harness.c06_linux.installer --uninstall` | racine du dépôt | **root** |

Le mot de passe sudo est saisi par l'utilisateur **dans son terminal** ; il
n'est jamais demandé ni consigné par l'agent. La règle sudoers est étroite
(lanceur exact, sans `NOPASSWD`). Le preflight non-root n'échoue jamais
uniquement à cause de `os.geteuid() != 0` : la vérification d'identité root
appartient à l'installateur (`sudo .../installer --check`).

### Opérations effectuées / non effectuées par l'installation

**Effectuées (toutes en root)** : construction ou réutilisation **vérifiée** du
venv runtime `/opt/sxag-c06/venv` — chaîne de confiance (pas de lien
symbolique, `root:root`, non inscriptible par un utilisateur) **et** contrôle
récursif de tout l'arbre du venv (`site-packages` inclus : aucun lien, aucun
fichier spécial, tout `root:root`, aucun droit d'écriture groupe/autres,
interpréteur régulier et exécutable) ; création avec `python -m venv --copies`
(l'interpréteur du venv est une copie réelle, jamais un lien) puis retrait du
lien `lib64 -> lib` que `venv` laisse sur Debian/Ubuntu et
`chmod -R a+rX,go-w` ; installation du
juge de confiance `/opt/sxag-c06/trusted/` (0444 root:root, empreintes
SHA-256 consignées) ; copie du lanceur `/usr/local/sbin/sxag-c06-run` (0755) ;
écriture du fragment sudoers `/etc/sudoers.d/sxag-c06` (0440, validé `visudo`) ;
écriture de l'enregistrement `/etc/sxag/c06-install.json` (0600) contenant les
empreintes du lanceur, du fragment et du juge, le chemin du dépôt et le python
du runtime ; construction du venv via `pip` **depuis PyPI** (versions épinglées).

**Non effectuées** : aucun `pip install sxag` global ; aucune écriture en dehors
de `/opt/sxag-c06/`, `/usr/local/sbin/sxag-c06-run`, `/etc/sudoers.d/sxag-c06`,
`/etc/sxag/` ; aucun daemon/service/timer systemd ; aucune modification des
paquets `sentinel`/`core`/`detect` du dépôt ; aucun accès réseau autre que
`pip` pendant l'installation ; aucune modification de la machine hors de ces
chemins ; le `--uninstall` retire ces composants (le venv runtime et le fichier
de verrou sont conservés, choix documenté).

### Procédure finale, dans l'ordre

```bash
cd /chemin/vers/sentinelX                      # racine du dépôt

# 1. préconditions en lecture seule — SANS root
python3 -m sxag.harness.c06_linux.runner preflight

# 2. tests (hors système) — SANS root, recommandé avant toute installation
python3 -m pytest tests/test_sxag_c06_linux.py tests/test_sxag_c06_linux_integration.py

# 3. installation root — vérification complète des préconditions puis objets système
sudo python3 -m sxag.harness.c06_linux.installer            # ou --check d'abord

# 4. run réel
sudo /usr/local/sbin/sxag-c06-run

# 5. revérification du bundle de preuves — SANS root
python3 -m sxag.harness.c06_linux.runner verify-bundle --evidence-dir sxag/evidence/lot-4b/<run_id>

# 6. retrait — root
sudo python3 -m sxag.harness.c06_linux.installer --uninstall
```

Le code du driver est étapé depuis le dépôt indiqué à l'installation ; le run
n'utilise **jamais** la base réelle de l'utilisateur (bases temporaires dédiées
sous le HOME éphémère, vérifiées par `PRAGMA database_list`, `realpath`, `stat`).

## Tests

```bash
# unitaires (hors système, sans root ni réseau)
python3 -m pytest tests/test_sxag_c06_linux.py

# intégration (vrai driver sur vraies SQLite via la vraie pipeline SentinelX ;
#  exécuter sous le venv du dépôt, en utilisateur non root)
python3 -m pytest tests/test_sxag_c06_linux_integration.py
```

Les tests unitaires couvrent notamment, en plus du protocole de base : la
récupération sûre de l'enveloppe du driver (rejet lien symbolique, propriétaire,
mode inscriptible, taille hors bornes, aucune copie partielle), l'étape du code
sûre (rejet lien symbolique du dépôt — **racine de paquet incluse** —, copie des
fichiers réguliers + manifeste), la barrière de suppression dans son intégralité
(cgroup vide, cgroup non vide, lecture impossible `None`, `ControlGroup` absent
ou `/`, UID non établi, scope toujours actif, scope terminé avec preuve
vérifiable : `userdel` jamais exécuté sans preuve, compte + HOME conservés), le
chemin sysfs dérivé de `ControlGroup` (dérivation + sonde sur un vrai scope
systemd utilisateur, skip gracieux hors session), le juge de confiance (digest
non conforme → `BLOCKED` sans exécution ; seul le juge installé est lancé, jamais
le `verify.py` du dépôt), la chaîne de confiance du runtime Python exécuté en
root (liens symboliques, propriétaires non-root, modes inscriptibles, venv
préexistant non fiable refusé, `verify_install_record` en refus/exécution), le
contrôle récursif de tout l'arbre du venv (lien dans `site-packages`, dépendance
inscriptible, répertoire non-root, interpréteur remplacé par un lien, runtime
altéré après installation refusé à l'étape 0 comme à l'exécution du juge —
`BLOCKED` sans exécuter l'interpréteur), le
preflight non privilégié (identité root réservée à l'installeur), et les juges
I03/I05/I07. Un véritable venv créé par `python3 -m venv --copies` satisfait le
contrôle récursif (test réel : `bin/python` régulier exécutable, imports OK,
`links == 0` après retrait `lib64`).

La validation Linux **réelle** (compte éphémère, scope systemd, verrou root,
cgroup) s'exécute sur la machine pilote via `sudo /usr/local/sbin/sxag-c06-run` ;
ses preuves sont versées dans `sxag/evidence/lot-4b/<run_id>/`.

## Contraintes respectées

- C06 **observe** : aucun `run_id` SentinelX créé, aucune table/migration, aucune
  modification de `sentinel/alerting.py` ni `core/database.py`.
- Aucune règle sudoers large ou permanente, aucun `NOPASSWD`, aucun mot de passe
  utilisateur consigné.
- **I05 (exactitude)** : le propriétaire appartient au groupe Linux `sudo` ; la
  voix d'élévation C06 est une voie **étroite et dédiée** (lanceur exact, sans
  `NOPASSWD`), mais elle n'est **pas** la seule capacité d'administration
  effective — la capacité générale d'administration (sudo) appartient à la
  frontière de confiance root déclarée (C8). Le détail I05 distingue explicitement
  la voie C06 de cette capacité générale ; aucune revendication d'« élévation
  unique » globale n'est faite.
- Pas de daemon/service/timer ; un simple `sudo sxag-c06-run`.
- IC-T9 : aucune fréquence de sonde ne remplace l'exclusion (cgroup + verrou).
- IC-T12 : aucune solution de remplacement déclarée équivalente.