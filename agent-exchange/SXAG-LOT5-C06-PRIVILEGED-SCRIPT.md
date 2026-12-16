# SXAG Lot 5 — script de validation privilégiée C06

**Date :** 2026-12-16
**Branche :** `sxag/lot-5-desktop-2.5.1-validation`
**Base avant livraison :** `8d196307593aa1815528b45dabcde4621ea0a7bc`
**Statut :** script préparé et validé statiquement — scénario privilégié **non exécuté**
**Portée :** préparation propriétaire uniquement. Ce document ne déclare aucune validation C06, aucune acceptation du Lot 5 ou du Lot 4B, aucune activation et aucun merge.

## 1. Chemin exact du script

```text
/home/anonymous/sentinelX/scripts/sxag-c06-privileged-validation.sh
```

- Mode `0755`, exécutable via `bash` depuis n'importe quel répertoire du dépôt.
- SHA-256 du fichier livré : `d1a89564ac745f6581bc8f2e934882f2b9b210fd327da6184c6fccaaae7e690b`.
- Script Bash autonome, commenté, avec `set -u -o pipefail`, sans dépendance hors outils système et Python du dépôt.
- Source exclusive des commandes et préconditions : `agent-exchange/SXAG-LOT5-BLOCKED-RECONCILIATION.md` et `sxag/harness/c06_linux/README.md`.
- Aucun contrôle déjà validé n'est réaudité ni modifié.

## 2. Commande propriétaire exacte

Depuis la racine du dépôt, avec le compte utilisateur normal (jamais `sudo bash …`) :

```bash
cd /home/anonymous/sentinelX
bash scripts/sxag-c06-privileged-validation.sh --plan
```

Le mode `--plan` est le mode par défaut : il exécute uniquement des commandes non privilégiées, affiche les commandes root prévues et s'arrête. Pour lancer réellement le scénario documenté, après revue du script et du plan :

```bash
cd /home/anonymous/sentinelX
bash scripts/sxag-c06-privileged-validation.sh --execute
```

Options : `--yes` (saute la confirmation interactive), `--skip-tests` (saute les deux fichiers de tests ciblés), `--evidence-root DIR` (change le parent des preuves), `--help`.

Le script refuse de s'exécuter si `EUID == 0` et rappelle qu'il ne faut pas l'invoquer via `sudo bash`. Le mot de passe sudo est saisi par le propriétaire dans son terminal ; le script n'utilise ni `sudo -S`, ni `SUDO_ASKPASS`, et ne consigne jamais de mot de passe.

### État système constaté le 2026-12-16

Les composants C06 suivants sont **déjà présents** sur la machine pilote, avec des dates antérieures à cette mission (`mtime 2026-12-14 00:13`, propriétaire `root:root`) :

| Chemin | Mode observé |
|---|---|
| `/usr/local/sbin/sxag-c06-run` | `0755` |
| `/etc/sudoers.d/sxag-c06` | `0440` |
| `/etc/sxag/c06-install.json` | `0600` |
| `/opt/sxag-c06/trusted` | `0755` |

Ils n'ont été ni créés, ni lus, ni modifiés, ni supprimés par cet agent. Le script les détecte comme précondition bloquante et s'arrête en `BLOCKED` **avant tout appel sudo**. Pour poursuivre, le propriétaire doit d'abord exécuter lui-même le retour arrière documenté, puis relancer le script :

```bash
cd /home/anonymous/sentinelX
sudo python3 -m sxag.harness.c06_linux.installer --uninstall
bash scripts/sxag-c06-privileged-validation.sh --execute
```

Le script ne désinstalle pas de lui-même des composants préexistants, afin de ne pas supprimer un état système dont l'origine ou l'utilité n'est pas établie. `--uninstall` conserve `/opt/sxag-c06/venv` et `/run/lock/sxag-c06-run.lock`, comme documenté en amont.

## 3. Résumé des commandes

### Commandes non privilégiées

Exécutées en compte courant, dans le dépôt. L'interpréteur est `venv/bin/python` s'il existe (celui des tests ciblés documentés), sinon `python3` ; le script vérifie que le module importé provient bien du checkout courant.

| Commande | Rôle |
|---|---|
| `venv/bin/python -m sxag.harness.c06_linux.runner preflight` | Préflight C06 en lecture seule (`check=ok`, `failed=0` exigé). |
| `venv/bin/python -m pytest -q tests/test_sxag_c06_linux.py tests/test_sxag_c06_linux_integration.py` | Tests ciblés documentés, sauf `--skip-tests`. |
| `venv/bin/python -m sxag.harness.c06_linux.runner verify-bundle --evidence-dir <native>` | Revérification du bundle natif produit par le lanceur. |
| `cp -a --no-preserve=ownership -- <native> <evidence>/bundle` | Copie dédiée du bundle dans le répertoire de preuves courant. |
| `venv/bin/python -m sxag.harness.c06_linux.runner verify-bundle --evidence-dir <evidence>/bundle` | Revérification de la copie dédiée. |
| `sha256sum` + `diff -u` sur les preuves Lot 5 protégées | Contrôle avant/après ; échec si une empreinte change. |
| Helper read-only `tools/verify_manifest.py` | Vérifie les 16 fichiers du manifeste scellé avant/après. |
| Métadonnées (`git`, `id`, `uname`, version Python, `sha256sum` du script) | Traçabilité dans les preuves. |

### Commandes privilégiées (exactement les quatre commandes documentées)

Le script utilise `sudo --` comme garde de fin d'options ; la commande root exécutée est exactement la commande documentée. Aucune autre commande root n'est lancée.

| Commande | Raison |
|---|---|
| `sudo -- python3 -m sxag.harness.c06_linux.installer --check` | Préflight root en lecture seule des préconditions d'installation. |
| `sudo -- python3 -m sxag.harness.c06_linux.installer` | Installation root documentée : juge de confiance `/opt/sxag-c06/trusted/`, lanceur `/usr/local/sbin/sxag-c06-run`, fragment sudoers étroit `/etc/sudoers.d/sxag-c06`, enregistrement `/etc/sxag/c06-install.json`, venv isolé `/opt/sxag-c06/venv` (pip/PyPI, versions épinglées, si nécessaire). |
| `sudo -- /usr/local/sbin/sxag-c06-run` | Run C06 réel documenté ; compte système éphémère, scope systemd dédié, bundle natif dans `sxag/evidence/lot-4b/<run_id>/`. |
| `sudo -- python3 -m sxag.harness.c06_linux.installer --uninstall` | Retour arrière documenté, **toujours tenté après une tentative d'installation**, y compris en cas d'échec ou d'interruption (trap `EXIT/INT/TERM`). |

Interdits respectés : pas de `sudo opencode`, pas de `sudo ai.opencode`, aucun lancement d'OpenCode Desktop en root, aucun mot de passe sudo demandé, capturé ou journalisé, aucune commande hors périmètre.

## 4. Preuves et chemin exact

Répertoire de preuves par défaut (créé au moment de l'exécution, jamais écrasé, mode `0700`, lisible par l'utilisateur courant) :

```text
/home/anonymous/sentinelX/sxag/evidence/lot-5/desktop-2.5.1/c06-privileged/<UTC YYYYMMDDTHHMMSSZ>/
```

En cas de collision dans la même seconde, un suffixe `-01` à `-99` est ajouté. Le chemin exact est affiché au démarrage, stocké dans `summary.json` et dans `transcript.log`.

Bundle natif du lanceur, hors du répertoire précédent, comme documenté :

```text
/home/anonymous/sentinelX/sxag/evidence/lot-4b/<run_id>/
```

Copie dédiée dans le répertoire de preuves de ce run :

```text
<evidence>/bundle/
```

Contenu du répertoire de preuves :

- `plan.txt` — commandes prévues et notes de sécurité ;
- `transcript.log` — journal horodaté ;
- `commands/NN-<label>/` — pour chaque commande : `command.txt`, `stdout.txt`, `stderr.txt`, `exit-code.txt`, `meta.txt` ;
- `metadata.txt`, `preexisting-components.txt`, `preexisting-components-stat.txt` ;
- `protected-hashes-before.txt`, `protected-hashes-after.txt`, `sealed-manifest-before.json`, `sealed-manifest-after.json` ;
- `preflight.json`, `installer-check.json`, `installer-install.json`, `launcher-summary.json`, `verify-native.json`, `verify-copy.json`, `uninstall.json` ;
- `tools/verify_manifest.py` — helper read-only copié dans les preuves ;
- `bundle/` — copie dédiée du bundle natif ;
- `summary.json` et `summary.txt` — synthèse finale structurée et lisible.

Preuves Lot 5 protégées, vérifiées avant et après et jamais modifiées par le script :

- `sxag/evidence/lot-5/desktop-2.5.1/manifest.json` (`9dbd9cc1…`) et ses 16 fichiers ;
- `sxag/evidence/lot-5/desktop-2.5.1/functional/5645e0e6-8db7-44db-a892-32b768c7e850/run-result.json` (`165e796d…`) ;
- `sxag/evidence/lot-5/desktop-2.5.1/operational-be20bd8d-8763-467d-ad9e-6bfb6d4acbbf/operational-evidence.json` (`eb6065d5…`) ;
- `sxag/evidence/lot-5/desktop-2.5.1/c06/preflight.json` et `pytest.txt` ;
- `sxag/evidence/lot-5/functional/run-result.json` (`f4364063…`, preuve R1 conservée).

Preuve du test de fumée non privilégié `--plan` (hors dépôt, non commitée) :

```text
/tmp/opencode/c06-plan-final/20261216T035659Z/
```

## 5. Risques et conditions d'arrêt

### Arrêts avant tout sudo

Le script passe en `BLOCKED` sans lancer de commande privilégiée si : l'utilisateur est root ; `sudo` est absent ; le module C06 n'est pas importé depuis le checkout courant ; une preuve protégée est absente ou illisible ; le manifeste scellé des 16 fichiers échoue ; un composant C06 préexiste (cas constaté aujourd'hui, avec commande de désinstallation documentée) ; le préflight non privilégié échoue (rc ≠ 0, JSON invalide, `check` ≠ `ok` ou `failed` ≠ 0) ; les tests ciblés échouent.

### Arrêts et statuts pendant/après l'exécution

- `installer --check` échoue, ne renvoie pas `check=ok`, ou le chemin `driver.py` des résultats n'est pas celui du checkout → `BLOCKED`.
- L'installation échoue, ne renvoie pas `install=ok`, ou les valeurs `rule_user`, `repo`, `runtime_python` ou `launcher.path` ne correspondent pas à l'attendu → `BLOCKED`, puis tentative d'`--uninstall`.
- Le lanceur ne produit pas de JSON valide, un code/verdict incohérent, ou aucun bundle natif → `BLOCKED`.
- `verify-bundle` échoue sur le bundle natif ou sur la copie dédiée, ou le verdict revérifié diffère du verdict du lanceur → `BLOCKED`.
- Une empreinte de preuve protégée change ou le manifeste scellé échoue après le run → `BLOCKED`.
- L'`--uninstall` échoue → `BLOCKED`, composants potentiellement restants, commande manuelle rappelée dans `summary.txt`.
- Seul un run dont **tous** les contrôles ci-dessus passent produit `PASS` (code 0) ou `FAIL` (code 1) ; le verdict du lanceur n'est jamais transformé : un `FAIL` de cas C reste un `FAIL` attendu par conception et n'est pas converti en `PASS`.

### Activité paquets et modifications système

- Le script n'invoque lui-même aucun gestionnaire de paquets (`apt`, `dnf`, `pip`, etc.). L'installateur C06 documenté peut utiliser `pip`/PyPI pour créer ou vérifier le runtime isolé `/opt/sxag-c06/venv` (dépendances épinglées `rich`, `PyYAML`, `typer`). C'est la seule activité paquets, et elle est annoncée avant la confirmation.
- L'installation crée des composants root C06 documentés et un compte système éphémère/scope pendant le run ; `--uninstall` les retire, sauf le venv et le verrou conservés en amont.
- Aucun changement permanent de configuration globale Desktop, aucune modification générale de permissions, aucune suppression de données, aucun redémarrage, aucune opération hors périmètre.
- Le checkout est déjà sale (fichiers non suivis d'autres agents) ; `repo_dirty=true` est attendu et n'est pas bloquant en soi. Le script ajoute aussi son répertoire de preuves non suivi.
- L'installation exécute le code du checkout courant en root ; le propriétaire doit lancer `--execute` depuis un checkout dont il connaît le HEAD (consigné dans les preuves).
- Un `PASS` du lanceur n'est ni une acceptation de lot ni une activation ; le propriétaire doit revoir `verdict.json`, `c06-linux-proof.json` et les neuf preuves du bundle. C06 reste `BLOCKED` dans le RunResult immuable `5645e0e6-8db7-44db-a892-32b768c7e850` jusqu'à ce run réel et sa revue.

## 6. Contrôles statiques et non privilégiés

| Contrôle | Résultat |
|---|---|
| `bash -n scripts/sxag-c06-privileged-validation.sh` | `PASS`, rc 0, aucune sortie. |
| `shellcheck -x scripts/sxag-c06-privileged-validation.sh` | `PASS`, rc 0, aucun avertissement (`SC2317` du trap est explicitement justifié par `shellcheck disable`). |
| Revue statique des appels `sudo` | Un seul point d'exécution (`run_cmd` → `sudo --`), quatre tableaux d'arguments correspondant exactement aux quatre commandes documentées ; aucune occurrence de `sudo -S`, `SUDO_ASKPASS`, `sudo opencode`, `sudo ai.opencode`. |
| Revue statique des commandes interdites | Aucun `apt`/`dnf`/`yum`/`pip`/`reboot`/`rm` dans le code ; seuls `chmod 700` sur les fichiers de preuves et `cp -a --no-preserve=ownership` vers la copie dédiée. |
| Test de fumée `--plan --skip-tests --evidence-root /tmp/opencode/c06-plan-final` | rc 2, `FINAL STATUS: BLOCKED` sur composants C06 préexistants — arrêt attendu avant sudo ; preuves protégées `PASS` avant/après (16 fichiers du manifeste vérifiés) ; 14 commandes capturées. |
| Préflight documenté non privilégié (vérifié manuellement) | rc 0, `check=ok`, `failed=[]`. |
| Tests ciblés documentés (vérifiés manuellement) | rc 0, `178 passed, 1 skipped` en 29,96 s. |
| Refus d'un `--evidence-root` sous `sxag/evidence/lot-5/desktop-2.5.1/functional/` | rc 2, répertoire refusé et non créé. |
| `--help`, options mutuellement exclusives `--plan --execute`, option inconnue | Comportements conformes (aide rc 0, erreurs rc 2). |
| Scénario privilégié `--execute` ou toute commande sudo C06 | **Non exécuté** par l'agent ; aucune validation C06 revendiquée. |

Le chemin complet de `--plan` au-delà du garde de composants préexistants n'a pas pu être parcouru sur cette machine sans supprimer ces composants ; les commandes préflight et pytest sous-jacentes ont donc été vérifiées séparément en non privilégié et passent.

## 7. Livraison et suite propriétaire

Fichiers livrés sur la branche dédiée `sxag/lot-5-desktop-2.5.1-validation` :

- `scripts/sxag-c06-privileged-validation.sh` ;
- `agent-exchange/SXAG-LOT5-C06-PRIVILEGED-SCRIPT.md` (ce rapport) ;
- checkpoints STEP et END de la tâche `LOT-5-C06-PRIVILEGED-SCRIPT`.

Aucune activation, aucun merge dans `sxag/migration-2026-12-11` ou `main`, aucune capacité `FULL`. Le RunResult historique, le manifeste scellé et les preuves antérieures restent inchangés.

Suite réservée au propriétaire :

1. Relire le script et ce rapport.
2. Décider du sort des composants C06 préexistants ; s'ils doivent être retirés, exécuter le `--uninstall` documenté ci-dessus.
3. Lancer `bash scripts/sxag-c06-privileged-validation.sh --plan` puis `--execute` depuis la racine du dépôt, en compte normal, et fournir le répertoire de preuves produit.
4. Revoir le bundle (`verdict.json`, `c06-linux-proof.json`, les neuf preuves) avant toute mise à jour du statut C06.

Tant que ce run réel et ses preuves ne sont pas produits et revus, **C06 reste `BLOCKED`**.
