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
| `installer`   | installation root : préconditions, venv runtime, lanceur, règle sudoers étroite, enregistrement |
| `bridge`      | `control_row_from_proof()` : preuve vérifiée → ligne de contrôle RunResult |
| `runner`      | CLI : `preflight`, `verify-bundle`, `bridge`                          |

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

Un run réel contenant le cas C construit rend donc un verdict global `FAIL` par
conception : c'est une **détection démontrée**, pas une régression. Les
contrôles d'isolation I01–I10 peuvent être intégralement `PASS` dans ce run.

## Verdicts

| Verdict   | Code | Sens                                                        |
|-----------|------|-------------------------------------------------------------|
| `PASS`    | 0    | toutes les isolation + validations fonctionnelles démontrées |
| `FAIL`    | 1    | échec fonctionnel (cas C confirmé, incohérence)              |
| `BLOCKED` | 2    | garanties/preuves non établies (isolation, verrou, compte,driver incomplet…) |

Matrice `decide_verdict` : toute isolation non-`PASS` → `BLOCKED` ; driver
incomplet/non authentifié → `BLOCKED` ; toute classification `FAIL` → `FAIL` ;
toute classification `BLOCKED` ou delta incohérent → `BLOCKED` ; sinon `PASS`.

## Installation et exécution (root requis)

L'installation et le run nécessitent **root**. Le mot de passe sudo est saisi par
l'utilisateur **dans son terminal** ; il n'est jamais demandé ni consigné par
l'agent. La règle sudoers est étroite (lanceur exact, sans `NOPASSWD`).

```bash
# 1. préconditions en lecture seule (sans root)
python3 -m sxag.harness.c06_linux.runner preflight

# 2. installation root (lanceur + règle sudoers + venv runtime + enregistrement)
sudo python3 -m sxag.harness.c06_linux.installer

# 3. run réel (voix d'élévation étroite, arguments fixés)
sudo /usr/local/sbin/sxag-c06-run

# 4. revérification d'un bundle de preuves
python3 -m sxag.harness.c06_linux.runner verify-bundle --evidence-dir sxag/evidence/lot-4b/<run_id>

# 5. retrait (lanceur + fragment sudoers + enregistrement)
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
sûre (rejet lien symbolique du dépôt, copie des fichiers réguliers + manifeste),
la barrière de suppression (processus résiduels → `userdel` jamais exécuté ;
nettoyage qui conserve compte + HOME), le chemin sysfs dérivé de `ControlGroup`
(dérivation + sonde sur un vrai scope systemd utilisateur, skip gracieux hors
session), le juge de confiance (digest non conforme → `BLOCKED` sans exécution ;
seul le juge installé est lancé, jamais le `verify.py` du dépôt), et les juges
I03/I05/I07.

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