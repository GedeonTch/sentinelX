# SXAG Lot 5 — préparation de l'exécution finale C06

**Date :** 2026-12-17
**Branche :** `sxag/lot-5-desktop-2.5.1-validation`
**Base avant livraison :** `62f0be5b1d12cf285ece8de7abb92a813a64ab80`
**Script adapté :** `scripts/sxag-c06-privileged-validation.sh`
**SHA-256 du script livré :** `90bda660d3f6a29458849fb26321ed12844fc933c45b48fc3bd8c41375ca1ab1`
**Statut :** préparation terminée — scénario privilégié **non exécuté** par l'agent
**Portée :** vérification et réutilisation de l'installation Lot 4B préexistante uniquement. Ce document ne déclare aucune validation C06, aucune acceptation de lot, aucune activation, aucun merge et aucune capacité `FULL`.

## 1. Résultat

Le wrapper vérifie désormais que l'installation C06 préexistante (Lot 4B) est conforme, la réutilise sans la modifier et collecte automatiquement les preuves du run. Il n'invoque plus l'installateur d'installation, ne lance jamais `--uninstall` ni `--rebuild-venv` et ne supprime ni les composants préexistants ni les comptes résiduels `c06-*`.

À ce stade, **C06 reste `BLOCKED`** dans le RunResult immuable `5645e0e6-8db7-44db-a892-32b768c7e850` tant que le propriétaire n'a pas exécuté le scénario réel et revu le bundle produit. Le manifeste scellé (`9dbd9cc1…`), le RunResult (`165e796d…`) et les anciennes preuves Lot 5 n'ont pas été modifiés.

## 2. Commandes exactes réservées au propriétaire

Depuis le compte utilisateur normal (`anonymous`), jamais via `sudo bash` :

```bash
cd /home/anonymous/sentinelX && bash scripts/sxag-c06-privileged-validation.sh --plan
```

```bash
cd /home/anonymous/sentinelX && bash scripts/sxag-c06-privileged-validation.sh --execute
```

- `--plan` (mode par défaut) exécute uniquement des contrôles non privilégiés : préflight C06, tests ciblés et vérification des métadonnées de l'installation existante. Il n'appelle **jamais** `sudo`, n'ouvre pas les fichiers root-only, affiche les quatre commandes privilégiées exactes et s'arrête avec `NOT_EXECUTED` (code 0).
- `--execute` demande une confirmation interactive (`C06`) puis réalise la vérification complète, le préflight root et le run C06 réel. Le mot de passe sudo est saisi par le propriétaire dans son terminal et n'est jamais lu, capturé ni journalisé par le script.

Les seules commandes privilégiées exécutées par `--execute` sont exactement ces quatre commandes :

```text
sudo -- /usr/bin/cat -- /etc/sudoers.d/sxag-c06
sudo -- /usr/bin/cat -- /etc/sxag/c06-install.json
sudo -- python3 -m sxag.harness.c06_linux.installer --check
sudo -- /usr/local/sbin/sxag-c06-run
```

Les deux `sudo cat` sont strictement en lecture seule ; les originaux ne sont jamais modifiés.

## 3. Déroulement contrôlé de `--execute`

1. **Métadonnées non privilégiées :** vérifie le lanceur `/usr/local/sbin/sxag-c06-run` (`0755 root:root`, SHA-256 `d52e4e79…`), le juge de confiance `/opt/sxag-c06/trusted` (`0755 root:root` contenant exactement `constants.py`, `proof.py`, `verify.py` en `0444 root:root` avec les empreintes attendues), l'arbre `/opt/sxag-c06/venv` (`root:root`, sans lien symbolique ni fichier spécial) et les métadonnées des deux fichiers root-only (`0440 root:root` et `0600 root:root`).
2. **Fichiers root-only :** capture les contenus par les deux `sudo cat` dans `<preuves>/existing-install-sudoers.txt` et `<preuves>/existing-install-record.json` (`0600`, répertoire de preuves `0700`). Le helper non privilégié `tools/verify_existing_install.py` vérifie ensuite, sans modifier les originaux :
   - le fragment sudoers octet par octet contre le template attendu pour `anonymous` (345 octets, SHA-256 `6d442578…`) ;
   - l'enregistrement : clés exactes, `magic=sxag-c06-install-record-v1`, `version=1`, `suite_version=4b.1`, chemins et hashs lanceur/sudoers/trusted, `runtime_python`/`runtime_venv`, `sudo_rule_user=anonymous`, `installed_by_uid=0`, `installed_at` ISO avec fuseau ;
   - `repo_path` accepté pour `/home/anonymous/sentinelX-lot4b` : répertoires du paquet sans lien symbolique et SHA-256 exacts des cinq fichiers C06 du dépôt référencé (`constants.py`, `driver.py`, `launcher.py`, `proof.py`, `verify.py`).
3. **Préflight root :** `installer --check` doit renvoyer `check=ok` avec le `driver.py` du checkout courant.
4. **Run C06 réel :** lance `/usr/local/sbin/sxag-c06-run` via sudo. Le lanceur crée et retire lui-même son compte système éphémère et son scope systemd selon sa logique fail-closed documentée ; aucun OpenCode Desktop n'est lancé en root. Le wrapper conserve `launcher-summary.json`, vérifie le bundle natif avec `runner verify-bundle`, en crée une copie dédiée dans `<preuves>/bundle/`, revérifie cette copie et contrôle que les preuves Lot 5 protégées n'ont pas changé.
5. **Statuts :** code `0` = `PASS`, code `1` = `FAIL`, code `2` = `BLOCKED`. Un `FAIL` du lanceur (notamment la détection attendue du cas C) reste un `FAIL` et n'est jamais converti en `PASS`. Toute vérification essentielle en échec arrête le script en `BLOCKED` avec un motif précis, sans réparation automatique, réinstallation, désinstallation ou suppression de compte.

## 4. Preuves produites

Répertoire par défaut, horodaté en UTC et jamais écrasé (mode `0700`, lisible par le compte courant) :

```text
/home/anonymous/sentinelX/sxag/evidence/lot-5/desktop-2.5.1/c06-privileged/<YYYYMMDDTHHMMSSZ>/
```

Contenu : `plan.txt`, `transcript.log`, `metadata.txt`, `commands/NN-<label>/` (`command.txt`, `stdout.txt`, `stderr.txt`, `exit-code.txt`, `meta.txt`), `preflight.json`, `existing-installation-metadata.json`, `existing-install-sudoers.txt`, `existing-install-record.json`, `existing-installation-check.json`, `installer-check.json`, `launcher-summary.json`, `verify-native.json`, `verify-copy.json`, `protected-hashes-*.txt`, `sealed-manifest-*.json`, `tools/verify_manifest.py`, `tools/verify_existing_install.py`, `bundle/`, `summary.txt` et `summary.json`.

Bundle natif du lanceur, dans le dépôt référencé par l'installation :

```text
/home/anonymous/sentinelX-lot4b/sxag/evidence/lot-4b/<run_id>/
```

## 5. Vérifications réalisées sans privilège

| Contrôle | Résultat |
|---|---|
| `bash -n scripts/sxag-c06-privileged-validation.sh` | rc 0 |
| `shellcheck -x scripts/sxag-c06-privileged-validation.sh` | rc 0, aucun avertissement |
| `--plan` complet (avec tests ciblés) | rc 0, `NOT_EXECUTED`, `METADATA_PASS`, `protected=PASS` (manifeste 16/16), `178 passed, 1 skipped`, aucun `sudo`, aucune lecture root-only ; preuves dans `/tmp/opencode/c06-final-plan-check/20261216T231133Z/` |
| Phase `metadata` du helper sur le système réel | `PASS`, aucun fichier root-only lu |
| Phase `full` du helper sur contenus synthétiques conformes | `PASS`, hashs et contenus exacts validés ; contenus réels root-only toujours **`NOT VERIFIED`** jusqu'à `--execute` |
| Contenu synthétique altéré | `BLOCKED` avec motif précis (sudoers non conforme) |
| Simulation lanceur rc 1 / verdict `FAIL` | statut conservé `FAIL` (non converti en `PASS`) |
| Empreintes protégées avant/après | manifeste `9dbd9cc18121dd690810bb949aca16c1dbc6a32605ee14aeb414adde42d3f56d` et RunResult `165e796d92d93027848d88da425801bb8c40f70c35b13b2beed5c244bb22e1d5` inchangés ; 16/16 fichiers du manifeste valides |

Aucune commande `sudo`, `--execute`, installation, désinstallation, reconstruction de venv ou suppression de compte n'a été exécutée pendant cette préparation. Les contenus réels de `/etc/sudoers.d/sxag-c06` et `/etc/sxag/c06-install.json` restent **`NOT VERIFIED`** et seront contrôlés par le wrapper lors du `--execute` du propriétaire.

## 6. Suite propriétaire

1. Relire le script et ce rapport, puis lancer la commande `--plan` ci-dessus.
2. Si le plan est conforme, lancer la commande `--execute` ci-dessus et saisir `C06` à la confirmation.
3. Si le script s'arrête en `BLOCKED`, lire `final_reason`, `summary.txt` et `commands/` ; aucune réparation automatique n'est tentée.
4. Revoir le bundle (`verdict.json`, `c06-linux-proof.json`, les neuf preuves) et les `summary.*` avant toute décision sur le statut C06. Un `PASS` du lanceur n'est ni une acceptation de lot ni une activation.

**C06 reste `BLOCKED` tant que le run réel et ses preuves n'ont pas été produits et revus par le propriétaire.**
