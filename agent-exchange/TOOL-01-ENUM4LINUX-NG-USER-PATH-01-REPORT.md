# TOOL-01-ENUM4LINUX-NG-USER-PATH-CONFIG-01 — Rapport d'implémentation

**Statut :** `IMPLÉMENTÉ — EN ATTENTE DE REVUE KIRO ET DE VALIDATION DU PROPRIÉTAIRE`
**Branche :** `feature/tool-01-enum4linux-user-path-01` (worktree `.worktrees/tool-01-enum4linux-user-path-01`)
**Base :** `origin/a4-arena` = `48e78c39b5df1e7e9b30d72e00fdb53dfdb9bb91`
**Date :** 2026-12-28
**Responsable :** Freebuff — **Reviewer :** Kiro
**Commit fonctionnel :** `feat(tools): add configurable enum4linux-ng user path` (voir `git log` de la branche)

---

## 1. Diagnostic initial

- HEAD distant réel vérifié : `refs/heads/a4-arena` = `48e78c39b5df1e7e9b30d72e00fdb53dfdb9bb91` (conforme au HEAD communiqué).
- Workspace principal : branche `a4-arena` locale à `9b2f9e9` (9 commits devant / 14 derrière `origin/a4-arena`) avec modifications préexistantes non attribuées (`core/database.py`, `core/storage_paths.py`, `sentinel/*`, docs, rapports non suivis). Aucune de ces modifications n'a été reprise, modifiée ou fusionnée.
- `a4.arena` et `main` non touchées.
- Implémentation TOOL-01 existante : résolveur unique `core/dependencies.py::resolve_enum4linux_ng()` (override `ENUM4LINUX_NG_PYTHON` + `ENUM4LINUX_NG_SCRIPT`, puis `PATH`), consommé par `check_external_tool()`, `check_functions()` (`smb_enum`), `_resolve_tool_path()` et `detect/smb_enum.py::_enum4linux_command()`.
- Configuration utilisateur existante : `~/.netlab/lab_config.yaml` via `core/storage_paths.py::lab_config_path()`, lecture/écriture atomique `0600` dans `cli.py` (`_read_config` / `_write_config`).
- Installation réelle observée :
  - `/home/anonymous/enum4linux-ng/enum4linux-ng` : mode `664`, non exécutable ;
  - `/home/anonymous/enum4linux-ng/enum4linux-ng.py` : mode `775`, shebang `#!/usr/bin/env python3` ;
  - `python3` système : `impacket`/`ldap3` absents (`ModuleNotFoundError: No module named 'impacket'`) ;
  - `venv` frère `/home/anonymous/enum4linux-ng/venv/bin/python` : dépendances présentes, `--help` retourne `ENUM4LINUX - next generation (v1.3.10)` code 0.
  - Aucune permission ni fichier de l'installation n'a été modifié.

## 2. Fichiers modifiés / créés

| Fichier | Nature |
|---|---|
| `core/dependencies.py` | Extension du résolveur unique : lecture config utilisateur, validation réelle `--help`, statuts/sources, interpréteur Python cohérent, persistance atomique `0600`, diagnostic `check_functions` |
| `cli.py` | Commandes `netlab tools set-path` et `netlab tools show` ; affichage du diagnostic `enum4linux-ng` dans `netlab doctor` |
| `tests/test_tool_enum4linux_path.py` | Nouveaux tests (17 tests) couvrant les 15 exigences |
| `README.md` | Documentation des commandes et de l'ordre de résolution |
| `docs/IMPLEMENTATION-TRACKING.md` | Bloc de suivi de la mission |
| `docs/MASTER-REFERENCE.md` | Note en §6.6 (aucune nouvelle décision) |
| `agent-exchange/TOOL-01-ENUM4LINUX-NG-USER-PATH-01-REPORT.md` | Ce rapport |
| `sxag/memory/handoffs/tool-01-enum4linux-user-path-01/` | Checkpoints Shared Memory |

Aucun autre outil n'est modifié : `nmap`, `arp`, `ip`, `avahi-browse`, `risk_score`, pipeline métier inchangés.

## 3. Comportement du résolveur

Résolveur unique étendu : `resolve_enum4linux_ng()` délègue à `inspect_enum4linux_ng()` / `validate_enum4linux_ng_user_path()`.

Ordre de résolution :
1. **Configuration utilisateur** (`~/.netlab/lab_config.yaml`, clé `tools.enum4linux-ng.path`). Prioritaire. Un chemin configuré invalide n'est jamais remplacé silencieusement : la source `USER CONFIGURATION` et l'erreur sont signalées, sans repli override/PATH.
2. **Override environnement** `ENUM4LINUX_NG_PYTHON` + `ENUM4LINUX_NG_SCRIPT` (comportement TOOL-01 conservé ; override partiel non ignoré).
3. **`PATH`** via `shutil.which("enum4linux-ng")`.
4. Aucune recherche récursive dans le HOME ou le système.

Validation d'un chemin configuré (`set-path` et résolution) :
- expansion `~`, résolution absolue ;
- existence, fichier régulier, refus des répertoires et fichiers inexistants ;
- permissions : un fichier non exécutable non-Python n'est jamais déclaré disponible ;
- script Python : exécution directe via shebang si exécutable ; sinon/en cas d'échec, interpréteurs candidats déterministes et non récursifs : `venv/bin/python`, `.venv/bin/python`, `python3` du shebang ;
- sonde réelle `--help` avec `subprocess.run([...], shell=False)`, timeout 5 s, environnement contrôlé `build_tool_env` (aucun réseau, aucune énumération SMB) ;
- code retour 0 obligatoire pour `AVAILABLE` ; `ModuleNotFoundError`/`ImportError` → `DEPENDENCIES MISSING` ;
- aucun `sudo`, aucune réinstallation, aucune modification de permissions, aucun `chmod`.

Statuts : `AVAILABLE`, `NOT FOUND`, `NOT EXECUTABLE`, `INVALID`, `DEPENDENCIES MISSING`.
Sources affichées : `USER CONFIGURATION`, `ENVIRONMENT OVERRIDE`, `PATH`, `NOT FOUND`.

Persistance : `save_enum4linux_ng_user_path()` écrit dans le fichier existant `~/.netlab/lab_config.yaml` (pas de second fichier), fichier temporaire privé `0600` + `fsync` + `os.replace`, sections `sentinel`, `lab`, autres outils préservées. Refus root, symlink et propriétaire étranger via `core/storage_paths.py`. En cas d'échec de validation, la configuration antérieure n'est pas remplacée.

## 4. Syntaxe des commandes

```bash
netlab tools set-path enum4linux-ng ~/enum4linux-ng/enum4linux-ng.py
netlab tools show
netlab doctor
```

`set-path` valide puis affiche le chemin retenu, l'interpréteur utilisé s'il y a lieu, la source et `Status : AVAILABLE` ; code retour 1 et message précis sinon. `tools show` affiche `Managed External Tools`, `Configured Path`, `Effective Path`, l'interpréteur éventuel, `Source` et `Status`. `doctor` affiche un bloc `[OK]/[KO] enum4linux-ng` avec Source, Path, Status et Interpreter ; `smb_enum` consomme exactement le même `resolve_enum4linux_ng()`.

## 5. Tests et résultats

Commande exécutée (HOME isolé, umask 022) :

```bash
THOME=$(mktemp -d /tmp/tool01-tests-XXXXXX)
HOME=$THOME SENTINEL_TEST_EXECUTABLE=/home/anonymous/sentinelX/venv/bin/sentinel \
  bash -c "umask 022 && /home/anonymous/sentinelX/venv/bin/python -m pytest --tb=short -q \
  tests/test_tool_enum4linux_path.py tests/test_dependencies.py tests/test_smb_enum.py \
  tests/test_cli_doctor.py tests/test_packaging.py"
```

Résultat observé : **294 passed**, exit 0 (dont 17 nouveaux tests dans `tests/test_tool_enum4linux_path.py`).

Couverture des 15 exigences :

| # | Exigence | Test |
|---|---|---|
| 1 | Chemin absolu | `test_set_path_absolute_path_is_saved_and_used` |
| 2 | Expansion `~` | `test_set_path_expands_tilde` |
| 3 | Persistance après redémarrage | `test_configuration_persists_across_process_restart` (processus CLI séparé) |
| 4 | Priorité configuration utilisateur | `test_user_configuration_has_priority_over_env_and_path` |
| 5 | Fallback PATH | `test_fallback_to_path_when_not_configured` |
| 6 | Fallback override existant | `test_fallback_to_existing_env_override` |
| 7 | Fichier absent | `test_missing_configured_file_is_reported_and_old_config_preserved`, `test_configured_missing_file_is_not_silently_replaced` |
| 8 | Fichier non exécutable | `test_non_executable_file_is_not_available` |
| 9 | Dépendance Python absente | `test_missing_python_dependency_is_reported` |
| 10 | Mauvais interpréteur | `test_bad_interpreter_is_rejected` |
| 11 | Configuration invalide | `test_invalid_configuration_is_reported_without_path_fallback`, `test_directory_path_is_rejected` |
| 12 | Cohérence doctor / smb_enum | `test_doctor_and_smb_enum_share_the_same_resolution` |
| 13 | Exécution `enum4linux-ng.py --help` | `test_python_script_uses_sibling_venv_interpreter` + scénario réel §6 |
| 14 | Aucune exécution réseau pendant `set-path` | `test_set_path_probes_only_help_without_network` |
| 15 | Autres configurations inchangées | `test_set_path_preserves_other_configuration` |

Étiquettes : tests unitaires `[MOCK]` ; scénario réel ci-dessous `[LAB]` (HOME isolé, installation réelle, aucune cible réseau).

## 6. Preuve du scénario utilisateur réel

Home temporaire isolé contenant un lien vers l'installation réelle (aucune écriture dans le vrai `~/.netlab`) :

```bash
THOME=$(mktemp -d /tmp/tool01-real-XXXXXX)
ln -s /home/anonymous/enum4linux-ng "$THOME/enum4linux-ng"
HOME=$THOME PYTHONPATH=. /home/anonymous/sentinelX/venv/bin/python cli.py \
  tools set-path enum4linux-ng '~/enum4linux-ng/enum4linux-ng.py'
```

Sortie observée (exit 0) :

```text
Path saved for enum4linux-ng
  Configured Path : /home/anonymous/enum4linux-ng/enum4linux-ng.py
  Interpreter     : /home/anonymous/enum4linux-ng/venv/bin/python
  Source          : USER CONFIGURATION
  Status          : AVAILABLE
```

Fichier créé : `$THOME/.netlab/lab_config.yaml`, mode `0600` :

```yaml
tools:
  enum4linux-ng:
    path: /home/anonymous/enum4linux-ng/enum4linux-ng.py
```

`tools show` observé :

```text
Managed External Tools

enum4linux-ng
  Configured Path : /home/anonymous/enum4linux-ng/enum4linux-ng.py
  Effective Path  : /home/anonymous/enum4linux-ng/enum4linux-ng.py
  Interpreter     : /home/anonymous/enum4linux-ng/venv/bin/python
  Source          : USER CONFIGURATION
  Status          : AVAILABLE
```

`doctor` observé (exit 0, extrait) :

```text
[OK] enum4linux-ng
    Configured Path : /home/anonymous/enum4linux-ng/enum4linux-ng.py
    Source : USER CONFIGURATION
    Path   : /home/anonymous/enum4linux-ng/enum4linux-ng.py
    Interpreter : /home/anonymous/enum4linux-ng/venv/bin/python
    Status : AVAILABLE
```

L'outil démarre réellement avec le `venv` frère (dépendances présentes), sans réinstallation, sans changement de `PATH`, sans `chmod` sur `enum4linux-ng.py` ni sur le launcher `664`.

## 7. Sécurité

- `subprocess.run` en tableau d'arguments, `shell=False`, timeout systématique ; aucun `sudo`.
- Aucune écriture hors `~/.netlab/lab_config.yaml` ; écriture atomique `0600` ; refus root/symlink/propriétaire étranger ; aucune modification des fichiers de l'outil.
- Aucun secret manipulé ; aucun chemin codé en dur propre à une machine dans `core/dependencies.py`.
- Sonde limitée à `--help` : aucune énumération SMB, aucun paquet réseau pendant `set-path`.

## 8. Limites et réserves

- Revue Kiro non encore réalisée ; merge vers `a4-arena` non effectué (décision ultérieure du propriétaire).
- Aucune énumération SMB réelle n'a été lancée (pas de cible réseau autorisée dans cette mission) ; la cohérence `doctor`/`smb_enum` est prouvée par le résolveur partagé et les tests `[MOCK]`.
- La reconnaissance d'un interpréteur Python se limite aux emplacements déterministes (`venv/bin`, `.venv/bin`, shebang) ; aucune recherche récursive.
- Windows reste hors du diagnostic par fonction (comportement TOOL-01 existant inchangé).
- La branche locale `a4-arena` du workspace principal contient des modifications préexistantes non liées (ARP / Nmap / autres missions), non touchées.
- Tests ciblés uniquement (294 passed) ; suite complète du dépôt non exécutée.

## 10. Mission complémentaire TOOL-01-DOCTOR-MISSING-TOOL-GUIDANCE-01

**Commit complémentaire :** `3ddeed7` — `feat(cli): show missing tool path setup guidance`
**Périmètre :** messages d'aide de `netlab doctor` uniquement (`cli.py`) ; aucun changement du résolveur (`core/dependencies.py`), de `smb_enum`, du scoring ou du pipeline.
**Fichiers ajoutés/modifiés :** `cli.py`, `tests/test_tool_doctor_guidance.py`, `docs/IMPLEMENTATION-TRACKING.md`, ce rapport.

### 10.1 Comportement

- En-tête du bloc outil : `[OK] enum4linux-ng` si `AVAILABLE`, sinon `[KO] enum4linux-ng — <STATUT>` (`NOT FOUND`, `NOT EXECUTABLE`, `INVALID`, `DEPENDENCIES MISSING`).
- `NOT FOUND` : affiche la commande directamente utilisable `netlab tools set-path enum4linux-ng /chemin/vers/enum4linux-ng.py`, l'exemple `netlab tools set-path enum4linux-ng ~/enum4linux-ng/enum4linux-ng.py`, la précision « Cette commande déclare un outil déjà installé ; elle ne l'installe pas. » puis `Puis relance : netlab doctor`.
- `NOT EXECUTABLE` : indique le problème de permission, précise que SentinelX ne modifie pas les permissions et propose un autre launcher exécutable (script Python `.py`) sans réutiliser le fichier rejeté.
- `INVALID` : indique que le chemin configuré est invalide et montre la commande `set-path` de remplacement.
- `DEPENDENCIES MISSING` : affiche la dépendance Python manquante (détail du résolveur) et précise que `netlab tools set-path` ne télécharge ni n'installe aucune dépendance.
- `AVAILABLE` : aucun message correctif, aucune commande `set-path`.
- Le REPL `sentinelX > netlab doctor` délègue à `cli.app` : le message est identique au CLI direct.
- Aucune installation, aucun téléchargement, aucun `chmod` ; le résolveur n'est pas modifié.

### 10.2 Tests et preuves

- Nouveaux tests : `tests/test_tool_doctor_guidance.py` (11 tests) couvrant les 10 exigences : contenu exact des messages, commande et exemple `~`, états `NOT EXECUTABLE` / `INVALID` / `DEPENDENCIES MISSING`, absence de guidance en `AVAILABLE`, cohérence CLI/REPL, largeurs 80/120/160 colonnes, sortie redirigée sans séquence ANSI. Tous les tests sont `[MOCK]` (résolution injectée), plus un smoke test réel `[LAB]` en HOME isolé.
- Commande exécutée (HOME isolé, umask 022) :

```bash
HOME=$THOME SENTINEL_TEST_EXECUTABLE=/home/anonymous/sentinelX/venv/bin/sentinel \
  bash -c "umask 022 && /home/anonymous/sentinelX/venv/bin/python -m pytest --tb=short -q \
  tests/test_tool_doctor_guidance.py tests/test_tool_enum4linux_path.py tests/test_cli_doctor.py \
  tests/test_dependencies.py tests/test_smb_enum.py tests/test_netlab_interactive.py"
```

Résultat observé : **347 passed**, exit 0.
- Smoke réel `COLUMNS=80 HOME=$THOME python cli.py doctor` : bloc `[KO] enum4linux-ng — NOT FOUND` et guidage affichés sans coupure des lignes de commande ; exit 0.

### 10.3 Limites

- Revue Kiro non encore réalisée ; merge non autorisé.
- Aucune installation automatique ni gestion d'autres outils (hors périmètre).

## 11. Skills, spécialistes et Shared Memory

- Skills chargés : `security-review` (chemins, permissions, sous-processus), `tdd-workflow` (tests avant/avec implémentation), `verification-loop` (vérification finale).
- Spécialistes : `NOT SOLICITED` (revue indépendante déléguée à Kiro par la mission).
- Checkpoints : `sxag/memory/handoffs/tool-01-enum4linux-user-path-01/` (`START`, `STEP`, `END`).
