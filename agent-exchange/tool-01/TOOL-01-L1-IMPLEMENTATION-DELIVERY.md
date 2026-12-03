# TOOL-01 / L1 — RAPPORT DE LIVRAISON

**Date :** 2026-11-29
**Branche :** `a4-arena`
**HEAD :** `163a73ceb9d20bc295b1f7f4a27169c0081ea7a3`
**Stash :** `stash@{0}: On a4-arena: preserve Arena working tree before sync e9c6077` (intact)

---

## 1. Résumé des modifications

### 1.1 État initial relevé (Étape 0 — préflight)

- `agent-exchange/tool-01/TOOL-01-L1-IMPLEMENTATION-PLAN.md` : SHA-256 `4e25955d7a1cc6fd203174c198d34d11d0f47070588e592a7380c1df2f28ab83` — **OK**.
- `agent-exchange/tool-01/TOOL-01-ARCHITECTURE-PROPOSAL-V2.1.md` : SHA-256 `27105adbdfb782935a8d59cce91882f1b426620cbe5cb29ece1dfb02d29bda5a` — **OK**.
- Branche `a4-arena` / HEAD `163a73ceb9d20bc295b1f7f4a27169c0081ea7a3` — conforme au plan.
- Git : aucun fichier staged, aucun commit, aucun reset/clean/checkout effectué, `stash@{0}` intact.

### 1.2 Travail réalisé (Étapes 1 à 6)

- **Étape 1** — `core/platform_runtime.py` (nouveau) : snapshot `CapabilitySnapshot` (uids, uid/euid, CapEff/CapPrm/CapBnd/CapInh/CapAmb, NoNewPrivs, ping_group_range, nmap_file_capabilities, errors) ; lecture de `/proc/self/status` ; fallback `os.getuid`/`os.geteuid` si `/proc` est indisponible ; champs absents ou malformés → `None` + `errors`.
- **Étape 2** — file capabilities en lecture seule : `detect_file_capabilities(path)` → `True`/`False`/`None` ; Windows → `None` sans appel POSIX ; absence via `ENODATA`/`ENOATTR` ; aucune activation (D-09).
- **Étape 3** — environnement contrôlé des sous-processus : `build_tool_env(binary_path, base_env=None)` ; Linux : résolution du HOME via `storage_paths.resolve_home()` **avant** filtrage `SUDO_*` ; filtrage `LD_*`, `LD_PRELOAD`, `PYTHON*`, `SUDO_*` ; PATH binaire + entrées personnalisées + systèmes validés ; TMPDIR conservé ; locale `C.UTF-8` si installée sinon `C` ; jamais `NMAP_PRIVILEGED`. Windows : variables système conservées, aucune primitive POSIX.
- **Étape 4** — exécution brute : `RawNmapResult` (§6.1 V2.1) ; `run_process_raw(cmd, timeout, *, should_stop=None, env=None)` réutilise `run_process` (aucune duplication de Popen/timeout/`_stop_child`) ; timeout → `timed_out=True` ; `OSError` → `launch_error` ; `ScanInterrupted` propagée sans être capturée ; durée mesurée. `run_process(..., *, env=None)` rétrocompatible (héritage de l'environnement si `env is None`).
- **Étape 5** — sondes de version `rc=0` + stdout : `VersionProbe(returncode, stdout, stderr, timed_out)` ; `_probe_version` via `build_tool_env` ; `_version_from_probe` : `rc=0` + stdout uniquement (stderr jamais parsé) ; `_detect_version` ; `_detect_ng_version` (`ENUM4LINUX_NG_PYTHON ENUM4LINUX_NG_SCRIPT --help`).
- **Étape 6** — tests, régression et rapport : commandes ci-dessous.

## 2. Correspondance des critères C1–C12 et preuves

| Critère | Résultat | Preuve |
|---|---|---|
| C1 | ✅ **Confirmé** | `core/platform_runtime.py` (nouveau, typé, sans `print`, sans `sqlite3`) + `core/platform_runtime_README.md` (nouveau, court, français) ; présents à l'état Git. |
| C2 | ✅ **Confirmé** | `tests/test_platform_runtime.py` : parsing complet / partiel / malformé / absent de `/proc/self/status`. |
| C3 | ✅ **Confirmé** | `tests/test_platform_runtime.py` : file caps True/False/None, Windows sans appel POSIX, absence via ENODATA/ENOATTR, aucune activation. |
| C4 | ✅ **Confirmé** | `tests/test_platform_runtime.py` : filtrage Linux, chemins personnalisés préservés, HOME résolu avant filtrage `SUDO_*`, absence de `NMAP_PRIVILEGED` dans l'env. |
| C5 | ✅ **Confirmé** | `tests/test_platform_runtime.py` : environnement Windows mocké, variables système conservées, aucun appel POSIX. |
| C6 | ✅ **Confirmé** | `tests/test_process_control.py` : succès / code non nul / timeout / binaire absent / durée / env personnalisé. |
| C7 | ✅ **Confirmé** | `tests/test_process_control.py` : `run_process_raw` réutilise `run_process`, `ScanInterrupted` propagée, `run_process` rétrocompatible (forme d'appel historique préservée). |
| C8 | ✅ **Confirmé** | `tests/test_dependencies.py` : `rc=0` + stdout → version ; `rc!=0` + stderr linker → `None` ; stderr version-like → `None` ; env contrôlé transmis. |
| C9 | ✅ **Confirmé** | Aucune modification du contrat `Finding`, de `scan_outcomes`, du schéma SQLite, d'`EXTERNAL_TOOLS`, de `check_netlab_dir`, d'`core/user_paths.py`, de `cli.py` ou d'un scanner par cette mission. |
| C10 | ✅ **Confirmé** | Régressions L0 : batch ciblé + suite complète exécutés, **0 échec**. |
| C11 | ✅ **Confirmé** | Aucun commit, aucune modification de branche, aucun fichier protégé touché par cette mission. |
| C12 | ✅ **Confirmé** | Ce rapport livré (`agent-exchange/tool-01/TOOL-01-L1-HANDOFF-DELIVERY.md` / `agent-exchange/tool-01/TOOL-01-L1-IMPLEMENTATION-DELIVERY.md`). |

## 3. Fichiers modifiés et nouveaux

### 3.1 Fichiers modifiés par cette mission (L1)

| Fichier | Statut |
|---|---|
| `core/process_control.py` | Modifié |
| `core/dependencies.py` | Modifié |
| `tests/test_dependencies.py` | Modifié |

### 3.2 Fichiers nouveaux créés par cette mission (L1)

| Fichier | Statut |
|---|---|
| `core/platform_runtime.py` | Nouveau |
| `core/platform_runtime_README.md` | Nouveau |
| `tests/test_platform_runtime.py` | Nouveau |
| `tests/test_process_control.py` | Nouveau |

### 3.3 Fichiers L0 préservés (non touchés par cette mission)

`core/database.py`, `core/storage_paths.py`, `core/user_paths.py`, `core/finding.py`, `cli.py`, `sentinel/*`, `reports/*`, `cleanup/*`, `detect/*`, `recon/*`, `docs/*`, `tests/test_storage_paths.py`, `tests/test_database_paths.py`, `tests/test_sentinel_lifecycle.py`, `tests/test_user_paths.py`, `tests/test_creds_security.py`.

## 4. Tests exécutés — commandes et résultats exacts

### 4.1 Tests ciblés L1 (HOME isolé, `umask 022`)

```
HOME=$(mktemp -d /tmp/sentinelx-l1-XXXXXX) \
  bash -c "umask 022 && cd /home/anonymous/sentinelX && \
  venv/bin/python -m pytest --tb=short -q \
  tests/test_platform_runtime.py tests/test_process_control.py \
  tests/test_dependencies.py tests/test_storage_paths.py \
  tests/test_database_paths.py tests/test_sentinel_stop_during_scan.py"
```

**Résultat : 107 passed in 5.33s**

### 4.2 Suite complète (HOME isolé + `SENTINEL_TEST_EXECUTABLE`, `umask 022`)

```
HOME=$(mktemp -d /tmp/sentinelx-l1-full-XXXXXX) \
  SENTINEL_TEST_EXECUTABLE=/home/anonymous/sentinelX/venv/bin/sentinel \
  bash -c "umask 022 && cd /home/anonymous/sentinelX && \
  venv/bin/python -m pytest --tb=short -q"
```

**Résultat : 2527 passed in 1051.82s**

### 4.3 Vérifications syntaxiques / diff

- `python3 -m py_compile` sur les fichiers L1 modifiés et créés : **OK**.
- `git diff --check` : **OK**.

## 5. Régressions L0 recherchées et résultats

- Batch ciblé L0 inclus dans le lot 4.1 (`tests/test_storage_paths.py`, `tests/test_database_paths.py`, `tests/test_sentinel_stop_during_scan.py`) : **passés**.
- Suite complète : **2527 passed / 0 failed** — **aucune régression L0**, tous les tests antérieurs au lot L1 restent au vert.

## 6. Limites et validations terrain restantes

1. **Windows réel** (Npcap / admin) : `[DEFERRED]` — V1 fonctionnelle, priorité Linux.
2. **File capabilities réelles** (D1) : `[LAB]` — aucune activation `setcap`, aucune preuve terrain.
3. **Comportement Nmap réel** : `[LAB]` — aucun scan réseau exécuté dans ce lot.
4. **Tests mockés** : preuves unitaires ; non une validation terrain Nmap.
5. Aucun `sudo` automatique, aucun `setcap`, aucun scan réseau, aucun `NMAP_PRIVILEGED` posé dans ce lot.

## 7. `git diff --check`

**OK** — aucun problème de whitespace.

## 8. État Git final

```
Branche : a4-arena
HEAD    : 163a73ceb9d20bc295b1f7f4a27169c0081ea7a3
Stash   : stash@{0}: On a4-arena: preserve Arena working tree before sync e9c6077 (intact)

Modifications unstaged (16 fichiers) :
 M cleanup/artifact_detector.py
 M cleanup/restore.py
 M cli.py
 M core/database.py
 M core/dependencies.py
 M core/process_control.py
 M docs/IMPLEMENTATION-TRACKING.md
 M docs/MASTER-REFERENCE.md
 M reports/generator.py
 M reports/sentinel_report.py
 M sentinel/lifecycle.py
 M sentinel/sentinel_manager.py
 M sentinel/whitelist.py
 M tests/test_database_paths.py
 M tests/test_dependencies.py
 M tests/test_sentinel_lifecycle.py

Fichiers non suivis (5) :
 ?? agent-exchange/
 ?? core/platform_runtime.py
 ?? core/storage_paths.py
 ?? tests/test_platform_runtime.py
 ?? tests/test_process_control.py
 ?? tests/test_storage_paths.py
```

- Aucun commit, push, merge, rebase, reset ou changement de branche effectué.
- Aucun fichier préexistant supprimé.

## 9. Inventaire du diff complet

Diff unstaged (16 fichiers suivis) :

```
 cleanup/artifact_detector.py     |   5 +-
 cleanup/restore.py               |   8 +-
 cli.py                           |  45 +++++++--
 core/database.py                 | 170 ++++++++++++++++++++++-----------
 core/dependencies.py             | 203 ++++++++++++++++++++++---------------
 core/process_control.py          | 101 ++++++++++++++++++-
 docs/IMPLEMENTATION-TRACKING.md  |  90 ++++++++++++++++-
 docs/MASTER-REFERENCE.md         |   11 ++-
 reports/generator.py             |   10 +-
 reports/sentinel_report.py      |    3 +
 sentinel/lifecycle.py            |   24 +++--
 sentinel/sentinel_manager.py    |    7 ++
 sentinel/whitelist.py            |   89 ++++++++++++++------
 tests/test_database_paths.py     |  200 +++++++++++++++++++++++-------
 tests/test_dependencies.py       |  151 +++++++++++++++++++++++-------
 tests/test_sentinel_lifecycle.py |  18 +++-
 16 files changed, 864 insertions(+), 271 deletions(-)
```

Fichiers nouveaux non suivis :

- `core/platform_runtime.py` (helper plateforme L1)
- `core/platform_runtime_README.md` (documentation L1)
- `tests/test_platform_runtime.py` (tests L1)
- `tests/test_process_control.py` (tests L1)
- `core/storage_paths.py`, `tests/test_storage_paths.py` (L0 préservé, non suivis)
- `agent-exchange/` (documents d'échange)

## 10. SHA-256 des livrables

- Rapport : `8e55b19a61914e2411e961e96447953045293570ae8ce5fd8879b96f43a081c3`
- Artefacts livrés :
  - `core/platform_runtime.py` : `f0f726a786f51bcfd2ff1f57216936efc4710e5217f1e88d1167502677037f94`
  - `core/platform_runtime_README.md` : `bce79cf700c64c0b7cd863c4c1a9522982237686de9907ca24a2b891650ad483`
  - `tests/test_platform_runtime.py` : `84d67cb9deb4a133d3877a8e5eb844292f68db68250946bfccaa7d0444b81989`
  - `tests/test_process_control.py` : `29067ae9e9944632f9035f6705a0b15b981ad75b929873f6e03ffdf60322b3c4`

## 11. Conclusion

Le lot **TOOL-01 L1** est implémenté conformément au plan approuvé :

- helper plateforme, snapshot privilèges, file caps read-only, env contrôlé : **OK** (C1–C5).
- `RawNmapResult` + `run_process_raw` + rétrocompatibilité `run_process` : **OK** (C6–C7).
- Sondes de version `rc=0` + stdout : **OK** (C8).
- Aucun contrat, schéma, outil doctor ou scanner modifié : **OK** (C9).
- Aucune régression L0, suite complète : **2527 passed / 0 failed** : **OK** (C10).
- Aucun commit, aucun fichier protégé touché : **OK** (C11).
- Livraison et rapport : **OK** (C12).

**L1 est livré. Arrêt après livraison, conformément aux conditions d’arrêt. Aucun commit effectué. Aucun L2 démarré.**
