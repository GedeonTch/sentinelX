# SENTINELX-CI-PYTEST-INSTALL-FIX-01 — Rapport de correction

**Date :** 2026-12-30  
**Mission :** `SENTINELX-CI-PYTEST-INSTALL-FIX-01`  
**Branche :** `fix/ci-pytest-install-01` (publiée sur `origin`)  
**Base vérifiée :** `3cfde57efc2c190ede6c76eade9a8ad8bc004a28` (`a4-arena`)  
**Commit de correction / SHA source final testé :** `2139a8e0622ad4a6e690eb312f7121b0b5af5ab7`  
**Workflow réel :** https://github.com/GedeonTch/sentinelX/actions/runs/52799881079 (run `52799881079`)  
**Verdict :** `PASS WITH RESERVATIONS`

La cause de l'échec `pytest: command not found` (exit 127) est corrigée et vérifiée en local ainsi que dans le workflow GitHub Actions réel. Le job CI reste rouge pour des échecs de tests préexistants et environnementaux, hors périmètre de cette correction et documentés ci-dessous ; ils ne sont ni masqués, ni désactivés, ni transformés en succès artificiel.

---

## 1. Cause exacte

`pyproject.toml` déclare le groupe de dépendances de développement existant :

```toml
[project.optional-dependencies]
dev = ["pytest>=8.0"]
```

Or le workflow `.github/workflows/tests.yml` (à la base `3cfde57`) exécutait uniquement :

```yaml
- name: Install dependencies
  run: pip install -r requirements.txt

- name: Install project (provides the sentinel entry point)
  run: pip install .

- name: Run tests
  run: pytest --tb=short -q
```

`requirements.txt` ne contient volontairement que les dépendances d'exécution et exclut `pytest` (contrat vérifié par `tests/test_packaging.py::test_requirements_exclude_pytest_and_cap_typer`). Ni `pip install -r requirements.txt` ni `pip install .` n'installent l'extra `dev` ; `pytest` n'était donc jamais installé dans le runner.

Preuves de la panne d'origine :

- Run GitHub Actions de base `52766144118` sur `a4-arena @ 3cfde57` : `pytest: command not found`, `Process completed with exit code 127`.
- Reproduction locale propre dans `/tmp/opencode/ci-repro-base` (Python 3.12.3) après `pip install -r requirements.txt` puis `pip install .` : `python -m pytest --version` échoue avec `No module named pytest` (code de sortie 1) et aucun exécutable `pytest` n'est présent dans le venv.

---

## 2. Fichiers modifiés et justification

### Commit de correction `2139a8e`

| Fichier | Modification | Justification |
|---|---|---|
| `.github/workflows/tests.yml` | Remplacement de `pip install .` par `python -m pip install ".[dev]"` (étape renommée en « Install project with test dependencies (provides the sentinel entry point) ») et de `pytest --tb=short -q` par `python -m pytest --tb=short -q`. | Utilise l'extra `dev` déjà déclaré dans `pyproject.toml`, installe le paquet SentinelX avec son point d'entrée dans le même environnement, et exécute pytest via l'interpréteur courant sans installation globale ni modification de `requirements.txt`/`pyproject.toml`. |

### Commit de rapport

| Fichier | Modification | Justification |
|---|---|---|
| `agent-exchange/SENTINELX-CI-PYTEST-INSTALL-FIX-01-REPORT.md` | Ajout du présent rapport. | Traçabilité documentaire de la mission. |

Aucun autre fichier n'est modifié par la branche. En particulier :

- aucun changement à `pyproject.toml`, `requirements.txt`, `core/risk_scorer.py`, au schéma SQLite ou aux règles de détection ;
- aucun changement fonctionnel NetLab ;
- aucun test modifié, réduit, désactivé ou contourné.

Le diff de la branche par rapport à `3cfde57` est limité à `.github/workflows/tests.yml` (commit de correction) puis à ce rapport.

---

## 3. Méthode d'installation des dépendances de test

Le workflow conserve l'étape :

```yaml
- name: Install dependencies
  run: pip install -r requirements.txt
```

puis installe le projet avec l'extra de développement existant :

```yaml
- name: Install project with test dependencies (provides the sentinel entry point)
  run: python -m pip install ".[dev]"
```

et exécute :

```yaml
- name: Run tests
  run: python -m pytest --tb=short -q
```

Aucune dépendance n'est ajoutée globalement et aucune définition de dépendance n'est dupliquée. L'installation se fait dans l'environnement Python du workflow, qui fournit aussi `sentinel` et `sentinelx-netlab`.

---

## 4. Validation locale en environnement propre

Environnement de validation : venv neuf `/tmp/opencode/ci-validate`, Python 3.12.3, HOME temporaire isolé pour la suite, `umask 022`.

Installation effectuée depuis le worktree de la branche :

```bash
python -m pip install -r requirements.txt
python -m pip install ".[dev]"
```

Résultats observés :

| Vérification | Résultat |
|---|---|
| `python -m pytest --version` | `pytest 9.2.0` (code 0) |
| `pytest --version` | `pytest 9.2.0` (code 0) |
| Installation de `sentinelx` | `sentinelx 0.1.0` dans le venv de validation |
| `sentinelx-netlab --help` | code 0 |
| `sentinelx-netlab --version` | `NetLab version 0.1.0` (code 0) |
| `sentinel --help` | code 0 |
| `git diff --check` | code 0, aucune erreur |

### Suite complète locale

Commande exécutée dans le worktree avec le Python du venv, HOME temporaire et `umask 022` :

```bash
python -m pytest --tb=short -q
```

- **Code de sortie :** `1`
- **Résultat exact :** `9 failed, 4858 passed, 2 skipped, 2 warnings in 1702.61s (0:28:22)`
- **Total exécuté :** 4869 tests (9 échecs + 4858 réussis + 2 ignorés).

Les 9 échecs locaux (tous sur des tests inchangés par cette mission) :

- `tests/test_cli_help.py` (3) : `AttributeError: 'TyperOption' object has no attribute 'type'` avec `typer 0.29.5`.
- `tests/test_sentinel_presentation.py` (4) : assertions de rendu Rich/TTY en échec dans l'environnement local (`rich 15.0.0`) ; reproduits isolément (`4 failed, 43 passed`).
- `tests/test_sxag_c06_linux_integration.py` (2) : `test_case_classification_on_real_data` et `test_verify_run_end_to_end_on_real_bundle` échouent sur des assertions de classification de données réelles ; présents aussi dans le run CI.

---

## 5. Workflow GitHub Actions réel

Le workflow `tests.yml` a été déclenché sur la branche publiée `fix/ci-pytest-install-01` via `workflow_dispatch`, au SHA `2139a8e0622ad4a6e690eb312f7121b0b5af5ab7`.

- **URL :** https://github.com/GedeonTch/sentinelX/actions/runs/52799881079
- **ID du run :** `52799881079`
- **Événement :** `workflow_dispatch`
- **Statut :** `completed`
- **Conclusion du run :** `failure`
- **SHA testé :** `2139a8e0622ad4a6e690eb312f7121b0b5af5ab7`

### Résultat de chaque job

| Job | ID | Conclusion | Détail |
|---|---|---|---|
| `test` | `163434357279` | `failure` | Étapes d'installation réussies ; `Run tests` exécute réellement 4869 tests et échoue sur 43 échecs préexistants/environnementaux. |

Détail des étapes du job `test` :

| Étape | Conclusion |
|---|---|
| Set up job | success |
| Run actions/checkout@v4 | success |
| Run actions/setup-python@v5 | success (CPython 3.11.18) |
| Install dependencies | success (`pip install -r requirements.txt`) |
| Install project with test dependencies (provides the sentinel entry point) | success (`Successfully installed iniconfig-2.3.1 pluggy-1.7.0 pytest-9.2.0 sentinelx-0.1.0`) |
| Run tests | failure (`python -m pytest --tb=short -q` exécuté ; `pytest` trouvé et lancé) |
| Post Run actions/setup-python@v5 | skipped |
| Post Run actions/checkout@v4 | success |
| Complete job | success |

Le run prouve donc que la correction d'installation fonctionne : `pytest` est installé, la commande `python -m pytest --tb=short -q` démarre, et les tests s'exécutent réellement.

### Résultat exact de la suite CI

- **Commande :** `python -m pytest --tb=short -q`
- **Résultat exact :** `43 failed, 4824 passed, 2 skipped in 174.86s (0:02:54)`
- **Total exécuté :** 4869 tests (43 échecs + 4824 réussis + 2 ignorés).
- **Aucun `pytest: command not found`** dans le run corrigé.

---

## 6. Échecs préexistants / environnementaux documentés

Le job CI final reste en échec (`failure`) sur 43 tests. Ces échecs ne sont pas introduits par la correction : la branche ne modifie qu'un fichier de workflow CI, sans toucher aux tests ni au code applicatif. Ils se répartissent ainsi :

| Catégorie | Fichiers / nombre | Cause observée dans le runner GitHub Actions |
|---|---|---|
| Dérive de dépendance Typer | `tests/test_cli_help.py` : 3 | `typer 0.29.5` : `TyperOption` n'expose plus l'attribut `type` attendu par le test. Également présent en local. |
| Hypothèses d'uid / propriétaire | `tests/test_netlab_interactive.py` : 3 ; `tests/test_packaging.py` : 1 ; `tests/test_tool_enum4linux_path.py` : 12 | Les tests simulent `effective_uid=1000` alors que les fichiers créés dans le runner appartiennent à un autre uid (les logs montrent `uid=1001` vs `effective uid=1000`) ; les contrôles de sécurité de SentinelX refusent alors l'écriture ou signalent un stockage indisponible. |
| Hypothèse sur `/opt` | `tests/test_sxag_c06_linux.py` : 3 | `/opt` est en mode `0o777` sur le runner hébergé, ce qui déclenche le refus fail-closed du runtime (`inscriptible par groupe/autres`). |
| Clone superficiel | `tests/test_sxag_core_manifest.py` : 6 ; `tests/test_sxag_normalize_view.py` : 11 | `actions/checkout` par défaut ne récupère qu'un commit ; le commit de référence fixe `7247806046692b281eee58b774d68d6b38f89d0b` est absent (`fatal: bad object` / `Needed a single revision`). |
| Absence de virtualenv active | `tests/test_sxag_harness_c09.py` : 2 | Le job utilise le Python de `setup-python` hors venv ; le contrôle C09 attend `prefix != base_prefix` et obtient `pytest_virtualenv_active=False`. |
| Assertions d'intégration C06 | `tests/test_sxag_c06_linux_integration.py` : 2 | `test_case_classification_on_real_data` et `test_verify_run_end_to_end_on_real_bundle` échouent sur des assertions de classification ; présents aussi dans la suite locale. |

Total : 3 + 16 + 3 + 17 + 2 + 2 = **43 échecs**, correspondant au résumé CI exact.

Ces points n'ont pas été corrigés dans cette mission, conformément au périmètre minimal demandé (installation de pytest via l'extra `dev`, sans modification de tests ni de code fonctionnel). Ils restent à traiter dans des tickets dédiés.

---

## 7. Réservations

1. **Conclusion du workflow :** le job `test` demeure `failure` malgré la correction, à cause des 43 échecs préexistants/environnementaux listés ci-dessus. La correction d'installation est validée, mais le workflow n'est pas encore vert.
2. **Différence local / CI :** validation locale sous Python 3.12.3 dans un venv (uid 1000, clone complet) ; workflow CI sous Python 3.11.18 sans venv, clone superficiel, uid/propriétaire du runner différent et `/opt` en `0o777`. Les nombres d'échecs diffèrent donc (9 en local, 43 en CI) pour un même total de 4869 tests.
3. **Shared Memory bloquée :** les checkpoints n'ont pas pu être enregistrés. `latest_checkpoint` / `write_checkpoint` échouent avec `HandoffValidationError: reference.missing` en raison de quatre entrées historiques de `sxag/memory/handoffs/sentinelx/` référençant des fichiers de preuve absents. Conformément à `sxag/AGENT-ROUTING.md`, ces entrées n'ont été ni modifiées ni supprimées. La préservation est assurée par le commit et la publication Git de la branche ; aucun checkpoint n'est revendiqué.
4. **Mouvement externe de `origin/a4-arena` :** la base de travail était bien `3cfde57efc2c190ede6c76eade9a8ad8bc004a28` au démarrage. Pendant la mission, `origin/a4-arena` a avancé de manière externe jusqu'à `c7258f52c7018255d18f3e3d79f3ee7bc414ec5a`. La branche n'a pas été rebasée, fusionnée ni intégrée ; `main` et `a4-arena` n'ont pas été modifiés par cette mission.
5. **Absence de relance après le commit de rapport :** le workflow réel a été exécuté sur le commit de correction `2139a8e`. Le commit de rapport est purement documentaire et ne modifie aucun code exécuté par les tests.

---

## 8. Handover

- **Branche publiée :** `fix/ci-pytest-install-01` (`origin/fix/ci-pytest-install-01`)
- **Commit de correction (SHA source final testé) :** `2139a8e0622ad4a6e690eb312f7121b0b5af5ab7`
- **Rapport :** `agent-exchange/SENTINELX-CI-PYTEST-INSTALL-FIX-01-REPORT.md`
- **Run GitHub Actions :** https://github.com/GedeonTch/sentinelX/actions/runs/52799881079 (`52799881079`)
- **Résultat tests CI :** `43 failed, 4824 passed, 2 skipped in 174.86s` — 4869 tests exécutés ; installation pytest validée ; job `test` en `failure` sur échecs préexistants/environnementaux.
- **Résultat tests locaux :** `9 failed, 4858 passed, 2 skipped in 1702.61s` — 4869 tests exécutés ; code de sortie 1.
- **Intégration :** aucun merge, aucune intégration dans `a4-arena` ni `main` ; branche isolée publiée uniquement pour revue/intégration ultérieure par la procédure officielle.
- **Préservation :** travail commité et poussé sur la branche isolée ; checkpoints Shared Memory non écrits en raison du blocage documenté ci-dessus.
