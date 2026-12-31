# SENTINELX-CI-GREEN-REMEDIATION-01 — Rapport de remédiation CI

**Date :** 2026-12-31

**Mission :** `SENTINELX-CI-GREEN-REMEDIATION-01`

**Branche :** `fix/ci-green-remediation-01` (publiée sur `origin`)

**Base vérifiée :** `c7258f52c7018255d18f3e3d79f3ee7bc414ec5a` (`origin/a4-arena`)

**Commit de correction / SHA source final testé :** `71797201fce7e399b3484041bf2b8e84a2c830d8`

**Run de base en échec :** https://github.com/GedeonTch/sentinelX/actions/runs/52799881079 (`52799881079`)

**Workflow réel final :** https://github.com/GedeonTch/sentinelX/actions/runs/52936165558 (`52936165558`)
**Verdict :** `PASS — CI GREEN`

Le job GitHub Actions réel `test` du workflow `Tests` est `success` au SHA `71797201fce7e399b3484041bf2b8e84a2c830d8` : **4868 passed, 2 skipped, 0 failed in 137.04s**. Les 43 échecs du run de référence sont éliminés sans désactivation de test, sans `xfail`, sans affaiblissement des contrôles de sécurité et sans modification de `a4-arena` ni de `main`.

---

## 1. Préflight Git et références

Travail effectué dans un worktree isolé, sans toucher au workspace principal ni à ses modifications locales.

| Élément | Valeur vérifiée |
|---|---|
| Workspace principal | `/home/anonymous/sentinelX` — conservé intact (7 fichiers suivis modifiés préexistants, 98 entrées non suivies) |
| Fichiers suivis préexistants préservés | `core/database.py`, `core/storage_paths.py`, `docs/IMPLEMENTATION-TRACKING.md`, `docs/MASTER-REFERENCE.md`, `sentinel/baseline.py`, `sentinel/sentinel_manager.py`, `tests/test_sentinel_netid.py` |
| Worktree isolé | `/tmp/opencode/ci-green-remediation-01` |
| Branche de travail | `fix/ci-green-remediation-01` |
| `origin/a4-arena` | `c7258f52c7018255d18f3e3d79f3ee7bc414ec5a` (inchangé) |
| `origin/main` | `8366722f742fcab0c76881b3b74629025b84eb44` (inchangé) |
| Branche de correctif antérieure | `origin/fix/ci-pytest-install-01` = `aab18c3d05b6835ec41cebd12ca4dbe8e0391eef` |
| Commit d'installation pytest validé | `2139a8e0622ad4a6e690eb312f7121b0b5af5ab7` — **pas** ancêtre de `c7258f5` (`git merge-base --is-ancestor` code 1) |
| Branche de contre-revue Kiro | `origin/review/ci-pytest-install-counter-review-01` = `ce164b77f3c1b9286a3faa4e878308e110b7c61c` |
| Base de la branche de remédiation | `c7258f5` ; `git rev-list --left-right --count origin/a4-arena...HEAD` = `0 3` avant le commit de rapport |
| Branche distante publiée | `origin/fix/ci-green-remediation-01` = `71797201fce7e399b3484041bf2b8e84a2c830d8` au moment du run final |

Commandes de constat : `git rev-parse`, `git merge-base`, `git rev-list --left-right --count`, `git status --porcelain=v1`, `git ls-remote --heads origin fix/ci-green-remediation-01`, `git -C /home/anonymous/sentinelX status --porcelain=v1`, `git diff --check`.

Le correctif d'installation pytest de `2139a8e` a été repris par des modifications équivalentes dans le workflow de cette branche, car `2139a8e` n'est pas dans l'historique de `c7258f5`. Les deux garanties validées sont conservées à l'identique : `python -m pip install ".[dev]"` et `python -m pytest --tb=short -q`. `requirements.txt` reste sans `pytest` ; `pyproject.toml` reste inchangé avec `dev = ["pytest>=8.0"]`.

---

## 2. Preuves directes du run de base et réconciliation avec la contre-revue

### 2.1 Run GitHub Actions de base `52799881079`

- **SHA testé :** `2139a8e0622ad4a6e690eb312f7121b0b5af5ab7` sur `fix/ci-pytest-install-01`.
- **Job `test` :** `163434357279`, conclusion `failure`.
- **Commande exécutée :** `python -m pytest --tb=short -q`.
- **Résultat exact :** `43 failed, 4824 passed, 2 skipped in 174.86s (0:02:54)` — 4869 tests.
- **Environnement observé dans les tracebacks :** Python `3.11.18`, utilisateur du runner `uid=1001`, `/opt` en mode `0o777`, checkout superficiel sans le commit `7247806046692b281eee58b774d68d6b38f89d0b`, aucun virtualenv actif (`sys.prefix == sys.base_prefix`).

Preuves extraites directement via :

```bash
gh run view 52799881079 --json databaseId,headSha,status,conclusion,jobs,url,createdAt,updatedAt,event,headBranch
gh run view 52799881079 --log-failed
```

Le log complet des 43 échecs est conservé hors dépôt dans `/tmp/opencode/ci-run-52799881079-failed.log` ; les 43 noms exacts et leurs erreurs sont reproduits section 3.

### 2.2 Réconciliation des diagnostics de la contre-revue Kiro

La contre-revue `ce164b77` a été lue intégralement, puis confrontée aux logs bruts et aux reproductions directes. Plusieurs de ses hypothèses étaient incomplètes ou erronées et ne sont pas reprises telles quelles :

| Point de la contre-revue | Constat direct de cette mission |
|---|---|
| UID/propriétaire : « tests exigent root/sudo » ; fichiers cités `test_user_paths.py`, `test_storage_paths.py`, `test_sxag_c06_linux.py` | Cause réelle : les fixtures remplacent `effective_uid()` par la constante `1000`, alors que les fichiers du runner appartiennent à `uid=1001`. Les 16 échecs sont dans `test_netlab_interactive.py` (3), `test_packaging.py` (1) et `test_tool_enum4linux_path.py` (12). Aucun sudo ni root n'est requis. |
| `/opt` : « permissions typiques root:root 0755 » ; fichiers cités `test_update_recovery.py`, `test_update_schedule.py`, `test_dependencies.py` | Cause réelle : `/opt` est en mode **`0o777`** sur le runner hébergé ; les 3 échecs sont dans `test_sxag_c06_linux.py` (`build_runtime_venv_*`). Le fake lstat masque l'ownership mais conserve le mode réel de `/opt`. |
| Clone superficiel : commit `7247806` absent | Confirmé ; 17 échecs exactement dans `test_sxag_core_manifest.py` (6) et `test_sxag_normalize_view.py` (11). |
| Absence de virtualenv | Confirmé ; 2 échecs dans `test_sxag_harness_c09.py` (`pytest_virtualenv_active=False`). |
| C06 : « verdicts non-PASS du jeu de données » à accepter/ajuster largement | Cause réelle : un seul événement B `host_ports_initialized` a un verdict `FAIL` parce que `proof.py` attendait encore `notification.state == "whitelisted"`, alors que le comportement applicatif T23-B (`08ee34a`) émet désormais `state == "silent"`. Les assertions d'intégration n'ont pas été affaiblies. |
| « 4 échecs locaux supplémentaires non localisés » | Non reproduits comme défauts applicatifs : les essais locaux supplémentaires sont des sensibilités d'environnement de test (longueur de chemin temporaire, `TERM`/`NO_COLOR`, course de rafraîchissement Rich Live), décrites section 5.3. |

---

## 3. Analyse par catégorie et inventaire exact des 43 échecs

| Catégorie | Fichiers concernés | Nombre |
|---|---|---:|
| C1 — UID / propriétaire | `test_netlab_interactive.py` (3), `test_packaging.py` (1), `test_tool_enum4linux_path.py` (12) | 16 |
| C2 — Permissions `/opt` | `test_sxag_c06_linux.py` (3) | 3 |
| C3 — Clone Git superficiel | `test_sxag_core_manifest.py` (6), `test_sxag_normalize_view.py` (11) | 17 |
| C4 — Virtualenv absent | `test_sxag_harness_c09.py` (2) | 2 |
| D1 — API Typer | `test_cli_help.py` (3) | 3 |
| D2 — État `silent` C06 | `test_sxag_c06_linux_integration.py` (2) | 2 |
| **Total** | | **43** |

### C1 — Hypothèses UID / propriétaire : 16 échecs

**Tests exacts en échec (16) :**

1. `tests/test_netlab_interactive.py::test_storage_info_normal_existing_home` — `'UNAVAILABLE' != 'AVAILABLE'`, détail `N/A — storage unavailable (propriétaire uid=1001, uid effectif 1000)`.
2. `tests/test_netlab_interactive.py::test_history_saved_private_and_persisted` — `assert path.is_file()` faux (historique non écrit).
3. `tests/test_netlab_interactive.py::test_history_file_is_bounded_to_last_500_entries` — `assert 0 == 500`.
4. `tests/test_packaging.py::test_write_config_targets_user_home_and_preserves_other_sections` — `StoragePermissionError: Écriture refusée (configuration) : .../.netlab : détenu par uid=1001 gid=1001 (utilisateur effectif uid=1000)`.
5. `tests/test_tool_enum4linux_path.py::test_set_path_absolute_path_is_saved_and_used` — `Création refusée ... /home : mode 0o755 sans droit d'écriture pour l'utilisateur effectif`, exit 1.
6. `tests/test_tool_enum4linux_path.py::test_set_path_expands_tilde` — même refus de création, exit 1.
7. `tests/test_tool_enum4linux_path.py::test_configuration_persists_across_process_restart` — même refus de création, exit 1.
8. `tests/test_tool_enum4linux_path.py::test_user_configuration_has_priority_over_env_and_path` — `'ENVIRONMENT OVERRIDE' == 'USER CONFIGURATION'` faux.
9. `tests/test_tool_enum4linux_path.py::test_missing_configured_file_is_reported_and_old_config_preserved` — `_set_path(...).exit_code == 0` faux (1 == 0).
10. `tests/test_tool_enum4linux_path.py::test_configured_missing_file_is_not_silently_replaced` — `'INVALID' == 'NOT FOUND'` faux.
11. `tests/test_tool_enum4linux_path.py::test_non_executable_file_is_not_available` — `'INVALID' == 'NOT EXECUTABLE'` faux.
12. `tests/test_tool_enum4linux_path.py::test_missing_python_dependency_is_reported` — `'INVALID' == 'DEPENDENCIES MISSING'` faux.
13. `tests/test_tool_enum4linux_path.py::test_python_script_uses_sibling_venv_interpreter` — refus de sauvegarde de configuration, exit 1.
14. `tests/test_tool_enum4linux_path.py::test_doctor_and_smb_enum_share_the_same_resolution` — `_set_path(...).exit_code == 0` faux (1 == 0).
15. `tests/test_tool_enum4linux_path.py::test_set_path_probes_only_help_without_network` — refus de sauvegarde de configuration, exit 1.
16. `tests/test_tool_enum4linux_path.py::test_set_path_preserves_other_configuration` — `Écriture refusée ... /home/.netlab : détenu par uid=1001 gid=1001 (utilisateur effectif uid=1000)`, exit 1.

**Tracebacks représentatifs (extraits du log CI brut) :**

```text
tests/test_netlab_interactive.py:145: in test_storage_info_normal_existing_home
    assert repl._resolve_storage_info() == (
E   AssertionError: assert ('PERSISTENT'...fectif 1000)') == ('PERSISTENT'...ist0/.netlab')
E     At index 1 diff: 'UNAVAILABLE' != 'AVAILABLE'
E     +     'N/A — storage unavailable (propriétaire uid=1001, uid effectif 1000)'

tests/test_packaging.py:80: in test_write_config_targets_user_home_and_preserves_other_sections
    cli._write_config("lab.scope", "192.168.1.0/24")
core/storage_paths.py:590: in ensure_directory
    raise StoragePermissionError(
E   core.storage_paths.StoragePermissionError: Écriture refusée (configuration) : .../.netlab : détenu par uid=1001 gid=1001 (utilisateur effectif uid=1000).

tests/test_tool_enum4linux_path.py:87: in test_set_path_absolute_path_is_saved_and_used
    assert result.exit_code == 0, result.stdout
E   AssertionError: Could not save configuration: Création refusée (configuration des outils) :
E   .../home : mode 0o755 sans droit d'écriture pour l'utilisateur effectif.
```

**Cause démontrée :** les fixtures des trois fichiers remplacent `effective_uid()` par `lambda: 1000`. Sur le runner, `tmp_path` et le HOME isolé appartiennent à l'utilisateur réel `uid=1001`. Les contrôles de sécurité de `core/storage_paths.py` détectent logiquement le propriétaire étranger par rapport à l'UID simulé et refusent l'écriture ou déclarent le stockage indisponible. En local (`uid=1000`), ces mêmes tests passent à la base ; une simulation d'UID effectif `1001` face à des fichiers `uid=1000` reproduit exactement `StoragePermissionError`.

**Correction :** remplacer `lambda: 1000` par `lambda: os.geteuid()` dans les fixtures des trois fichiers. Aucun contrôle de sécurité n'a été modifié ; les tests de propriétaire étranger explicites (par exemple UID `4242`) et de refus sous root restent en place.

---

### C2 — Permissions `/opt` spécifiques au runner : 3 échecs

**Tests exacts en échec (3) :**

1. `tests/test_sxag_c06_linux.py::test_build_runtime_venv_reuses_only_trusted_preexisting`
2. `tests/test_sxag_c06_linux.py::test_build_runtime_venv_pip_specs_are_distinct_argv`
3. `tests/test_sxag_c06_linux.py::test_build_runtime_venv_import_probe_checks_real_versions`

**Tracebacks exacts :**

```text
tests/test_sxag_c06_linux.py:2580: in test_build_runtime_venv_reuses_only_trusted_preexisting
    state = installer.build_runtime_venv(False)
sxag/harness/c06_linux/installer.py:325: in build_runtime_venv
    raise RuntimeError(
E   RuntimeError: venv runtime préexistant non fiable: /opt (inscriptible par groupe/autres (mode 0o777)) — relancer avec --rebuild-venv

tests/test_sxag_c06_linux.py:2620: in test_build_runtime_venv_pip_specs_are_distinct_argv
    installer.build_runtime_venv(True)
E   RuntimeError: venv runtime créé non fiable: /opt (inscriptible par groupe/autres (mode 0o777))

tests/test_sxag_c06_linux.py:2673: in test_build_runtime_venv_import_probe_checks_real_versions
    installer.build_runtime_venv(True)
E   RuntimeError: venv runtime créé non fiable: /opt (inscriptible par groupe/autres (mode 0o777))
```

**Cause démontrée :** `_fake_lstat_root` masque l'ownership en `root:root` pour les chemins factices mais conserve `info.st_mode` réel. Sur GitHub Actions, `/opt` est `0o777` ; `runtime_tree_trust()` refuse donc `/opt` comme inscriptible par groupe/autres. En local, `/opt` est `0755 root:root`, d'où des tests qui passent hors CI. Aucune permission système `/opt` n'a été modifiée.

**Correction :** dans `_fake_lstat_root` uniquement (fixture de test), modéliser un `/opt` système fiable en retirant les bits d'écriture groupe/autres du mode fictif lorsque `str(path) == "/opt"` (`mode &= ~0o022`). Les tests négatifs de `runtime_tree_trust` et `venv_tree_trust` continuent d'appliquer leurs `mode_override` et conservent leurs assertions de refus ; le code applicatif `installer.py` garde intacte sa logique fail-closed.

---

### C3 — Clone Git superficiel sans commit historique : 17 échecs

**Tests exacts en échec (17) :**

- `tests/test_sxag_core_manifest.py::test_inventory_covers_15_components_with_sizes_and_sha256`
- `tests/test_sxag_core_manifest.py::test_verify_matches_every_blob_of_the_commit`
- `tests/test_sxag_core_manifest.py::test_release_id_from_two_separate_processes_is_identical`
- `tests/test_sxag_core_manifest.py::test_core_sources_have_no_diff_since_the_reference_commit`
- `tests/test_sxag_core_manifest.py::test_consumer_cannot_write_any_component`
- `tests/test_sxag_core_manifest.py::test_consumer_can_read_but_not_write`
- `tests/test_sxag_normalize_view.py::test_view_hash_is_identical_on_two_runs`
- `tests/test_sxag_normalize_view.py::test_view_hash_is_identical_across_two_processes`
- `tests/test_sxag_normalize_view.py::test_view_creates_no_file`
- `tests/test_sxag_normalize_view.py::test_view_opens_no_file_for_writing`
- `tests/test_sxag_normalize_view.py::test_manual_sha256sum_equals_source_digest`
- `tests/test_sxag_normalize_view.py::test_version_omitted_when_none`
- `tests/test_sxag_normalize_view.py::test_version_established_adds_release_identity`
- `tests/test_sxag_normalize_view.py::test_view_shape_and_order_match_the_manifest`
- `tests/test_sxag_normalize_view.py::test_view_is_json_serializable_without_extra_members`
- `tests/test_sxag_normalize_view.py::test_view_hash_rejects_non_conforming_rows`
- `tests/test_sxag_normalize_view.py::test_core_store_and_manifest_are_unchanged`

**Tracebacks représentatifs (log CI brut) :**

```text
sxag/tools/core_manifest.py:83: in _git
    raise BlockedError(
E   sxag_core_manifest.BlockedError: commande git en echec:
    git ls-tree -r -z 7247806046692b281eee58b774d68d6b38f89d0b -- sxag/core
    -> fatal: not a tree object

E   AssertionError: BLOCKED: commande git en echec:
    git rev-parse --verify 7247806046692b281eee58b774d68d6b38f89d0b^{commit}
    -> fatal: Needed a single revision

tests/test_sxag_normalize_view.py:297: in test_core_store_and_manifest_are_unchanged
E   AssertionError: fatal: bad object 7247806046692b281eee58b774d68d6b38f89d0b
```

**Cause démontrée :** `actions/checkout@v4` sans `fetch-depth` effectue un clone superficiel à 1 commit ; le commit historique requis `7247806046692b281eee58b774d68d6b38f89d0b` n'est pas présent. Reproduit directement par un clone local `--depth 1` : `git cat-file -t 7247806046692b281eee58b774d68d6b38f89d0b` échoue (`could not get object info`) et le clone ne contient qu'un commit, alors que le worktree complet le résout (`commit`).

**Correction :** ajouter `fetch-depth: 0` à `actions/checkout@v4` dans `.github/workflows/tests.yml`. Aucune assertion Git supprimée ni contournée. Le workflow expose aussi `.venv/bin` dans `GITHUB_PATH`, afin que les sous-processus `python3` des tests d'historique utilisent le même interpréteur virtuel avec les dépendances installées.

---

### C4 — Absence de virtualenv actif : 2 échecs

**Tests exacts en échec (2) :**

1. `tests/test_sxag_harness_c09.py::test_isolation_passes_with_bound_evidence`
2. `tests/test_sxag_harness_c09.py::test_single_run_id_reaches_child_proof_and_run_result`

**Tracebacks exacts :**

```text
tests/test_sxag_harness_c09.py:93: in test_isolation_passes_with_bound_evidence
    assert checks == {
E   AssertionError: assert {'home_define...2': True, ...} == {'home_define...2': True, ...}
E     Differing items:
E     {'pytest_virtualenv_active': False} != {'pytest_virtualenv_active': True}

tests/test_sxag_harness_c09.py:471: in test_single_run_id_reaches_child_proof_and_run_result
    assert c09["result"] == "PASS"
E   AssertionError: assert 'FAIL' == 'PASS'
```

**Cause démontrée :** le job utilisait le Python de `setup-python` sans virtualenv ; `sys.prefix == sys.base_prefix`. Les contrôles C09 exigent un virtualenv actif (`pytest_virtualenv_active=True`). Reproduction locale en venv neuf : les deux tests passent (`2 passed in 1.09s` avec `/tmp/opencode/ci-green-venv`).

**Correction :** le workflow crée `.venv` (`python -m venv .venv`), ajoute `$PWD/.venv/bin` à `GITHUB_PATH`, vérifie `sys.prefix != sys.base_prefix` et imprime `sys.executable`, puis toutes les étapes suivantes utilisent ce même interpréteur. Aucun test C09 n'a été assoupli.

---

### D1 — Dérive API Typer 0.29.5 : 3 échecs

**Tests exacts en échec (3) :**

1. `tests/test_cli_help.py::test_sentinel_options_and_callbacks_identical_in_both_interfaces[start]`
2. `tests/test_cli_help.py::test_sentinel_options_and_callbacks_identical_in_both_interfaces[status]`
3. `tests/test_cli_help.py::test_sentinel_options_and_callbacks_identical_in_both_interfaces[stop]`

**Traceback exact :**

```text
tests/test_cli_help.py:277: in test_sentinel_options_and_callbacks_identical_in_both_interfaces
    assert options(nested) == options(standalone)
tests/test_cli_help.py:275: in <listcomp>
    type(p.type), getattr(p.type, "min", None), getattr(p.type, "max", None),
E   AttributeError: 'TyperOption' object has no attribute 'type'
```

**Cause démontrée :** avec `typer==0.29.5` (installé par `typer>=0.12,<0.30`), les objets `TyperOption` n'exposent plus l'attribut Click historique `.type`. Le test d'introspection échouait avant même de comparer les deux interfaces. Reproduit en local sur `c7258f5` dans le venv neuf : les 3 tests échouent avec la même trace `AttributeError` (log de reproduction de base : `5 failed` au total avec les 2 échecs C06).

**Correction :** dans `tests/test_cli_help.py`, introduire `option_type(p)` qui lit `p.type_descriptor.annotation` et `p.type_descriptor.validation_annotation` (plus `min`/`max`) quand `type_descriptor` existe, avec repli sur `p.type` pour les versions antérieures. La comparaison stricte reste intégrale sur `name`, `opts`, `secondary_opts`, `required`, `default`, type/métadonnées et `help`, et le callback `__wrapped__` reste comparé. Aucun épinglage de Typer ni changement de code CLI.

---

### D2 — Contrat C06 obsolète pour l'état `silent` : 2 échecs

**Tests exacts en échec (2) :**

1. `tests/test_sxag_c06_linux_integration.py::test_case_classification_on_real_data`
2. `tests/test_sxag_c06_linux_integration.py::test_verify_run_end_to_end_on_real_bundle`

**Tracebacks exacts :**

```text
tests/test_sxag_c06_linux_integration.py:278: in test_case_classification_on_real_data
    assert all(row["verdict"] == "PASS" for row in by_case["B"])
E   assert False

tests/test_sxag_c06_linux_integration.py:377: in test_verify_run_end_to_end_on_real_bundle
    assert all(row["verdict"] == "PASS" for row in proof_doc["event_classifications"])
E   assert False
```

**Cause démontrée :** l'événement `host_ports_initialized` est un type silencieux (`SILENT_TYPES`). Le commit applicatif `08ee34acb2b544d2eb829c002b67457b30772dee` (« introduce state=silent for host_ports_initialized events ») a intentionnellement remplacé `notification.state = "whitelisted"` par `"silent"` dans `sentinel/alerting.py` (T23-B). Or `sxag/harness/c06_linux/proof.py::classify_event` exigeait encore `notification_state == "whitelisted"` pour les types silencieux. Sur le bundle réel, l'inspection directe donne : cas A = 3 PASS, cas B = 3 dont un seul FAIL (`host_ports_initialized`, raison `état de notification 'silent' attendu 'whitelisted' (type silencieux)`), cas C = 0, non attribuable = 0. Les assertions d'intégration ne sont donc pas le défaut : le validateur de preuve était en retard sur le contrat applicatif.

**Correction :**

- `sxag/harness/c06_linux/proof.py` : pour `event_type in SILENT_TYPES`, exiger désormais `notification_state == "silent"` (message « attendu 'silent' »). Les autres contrôles (`resolved == 1`, `whitelisted is False`, absence de Finding, rejet d'un état incorrect) restent inchangés.
- `tests/test_sxag_c06_linux.py` : mettre à jour les fixtures unitaires du cas silencieux vers `notification_state="silent"` et ajouter le test de non-régression `test_case_b_silent_wrong_notification_state_fails`, qui vérifie qu'un état `"whitelisted"` est refusé avec la raison `attendu 'silent'`.
- Aucun fichier de fixture JSON ni manifeste de preuve n'a été modifié, afin de préserver les digests et l'intégrité des bundles existants.
- Les deux tests d'intégration C06 n'ont pas été modifiés et retrouvent leur verdict PASS sur les données réelles.

---

## 4. Fichiers modifiés, justifications et commits

### 4.1 Modifications

| Fichier | Modification | Justification / sécurité | Commit |
|---|---|---|---|
| `.github/workflows/tests.yml` | `fetch-depth: 0` ; création de `.venv` et ajout de `$PWD/.venv/bin` à `GITHUB_PATH` ; vérification `sys.prefix != sys.base_prefix` ; conservation de `python -m pip install -r requirements.txt`, `python -m pip install ".[dev]"` et `python -m pytest --tb=short -q`. | Résout C3 (historique Git complet) et C4 (venv réellement actif, même interpréteur pour les sous-processus `python3`) ; préserve intégralement le correctif validé d'installation pytest et ne touche pas `requirements.txt`. | `f4615ff` |
| `tests/test_cli_help.py` | Helper `option_type()` basé sur `type_descriptor` avec repli `.type`. | Compatibilité Typer 0.29.5 sans réduire la comparaison stricte des options entre interfaces imbriquée et autonome. | `ef75108` |
| `tests/test_netlab_interactive.py` | Fixture `isolated_home` : `effective_uid` = `os.geteuid()` au lieu de `1000`. | Supprime l'hypothèse d'UID du runner ; contrôles de propriété et de permissions applicatifs inchangés. | `ef75108` |
| `tests/test_packaging.py` | Fixture HOME isolé : `effective_uid` = `os.geteuid()` au lieu de `1000`. | Même cause C1 ; le test de packaging vérifie toujours le refus d'écriture hors propriétaire. | `ef75108` |
| `tests/test_tool_enum4linux_path.py` | Fixture HOME isolé : `effective_uid` = `os.geteuid()` au lieu de `1000`. | Même cause C1 pour les 12 tests de configuration enum4linux ; aucune assertion métier retirée. | `ef75108` |
| `tests/test_sxag_c06_linux.py` | `_fake_lstat_root` modélise `/opt` fiable (`mode &= ~0o022` pour `/opt` uniquement) ; fixtures `host_ports_initialized` en `silent` ; ajout du test de rejet de l'état `whitelisted`. | Isole les tests du mode `0o777` du runner sans toucher au `/opt` système ni affaiblir `runtime_tree_trust` ; fige la non-régression du contrat `silent`. | `7179720` |
| `sxag/harness/c06_linux/proof.py` | `classify_event` attend `notification.state == "silent"` pour `SILENT_TYPES` au lieu de `"whitelisted"`. | Aligne le validateur C06 sur le comportement applicatif T23-B déjà livré ; conserve tous les verdicts FAIL/BLOCKED et contrôles de cohérence. | `7179720` |
| `agent-exchange/SENTINELX-CI-GREEN-REMEDIATION-01-REPORT.md` | Ajout du présent rapport. | Traçabilité documentaire de mission. | Commit de rapport publié sur la branche |

**Aucun changement** à `requirements.txt`, `pyproject.toml`, `a4.arena`, au schéma SQLite, à `core/risk_scorer.py`, aux règles de détection, à `core/storage_paths.py` ni à `sentinel/alerting.py`. Aucune nouvelle dépendance. `git diff --check` est propre.

### 4.2 Commits sur `fix/ci-green-remediation-01` (base `c7258f5`)

| SHA | Message | Portée |
|---|---|---|
| `f4615ff07389ddf7a6ab69693bc24e3d01a8fccf` | `fix(ci): use full history and active venv in Tests workflow` | `.github/workflows/tests.yml` |
| `ef751087d0369499aafd995451c6136a836104d5` | `test(ci): remove hardcoded UID and Typer attribute assumptions` | `tests/test_cli_help.py`, `tests/test_netlab_interactive.py`, `tests/test_packaging.py`, `tests/test_tool_enum4linux_path.py` |
| `71797201fce7e399b3484041bf2b8e84a2c830d8` | `fix(c06): align silent event classification with T23-B state` | `sxag/harness/c06_linux/proof.py`, `tests/test_sxag_c06_linux.py` |

Diff code/tests par rapport à `c7258f5` : 7 fichiers, `+51 / -12` lignes (`git diff --numstat` : workflow +18/-4 ; proof +2/-2 ; test_cli_help +12/-2 ; netlab +1/-1 ; packaging +1/-1 ; test_sxag_c06 +16/-1 ; enum4linux +1/-1).

---

## 5. Validation locale en environnement propre

### 5.1 Venv neuf et versions

Venv de validation créé hors dépôt :

```bash
/usr/bin/python3 -m venv /tmp/opencode/ci-green-venv
/tmp/opencode/ci-green-venv/bin/python -m pip install ".[dev]"
```

Versions observées dans `/tmp/opencode/ci-green-venv` :

| Élément | Version |
|---|---|
| Python | `3.12.3` (`/tmp/opencode/ci-green-venv/bin/python`, `prefix != base_prefix`) |
| `sentinelx` | `0.1.0` |
| `pytest` | `9.2.0` |
| `typer` | `0.29.5` |
| `rich` | `15.0.0` |
| `PyYAML` | `6.0.5` |
| `pydantic` | `2.14.4` |
| `cryptography` | `46.0.7` |
| `paramiko` | `5.1.0` |
| `scapy` | `2.8.0` |
| `portalocker` | `3.2.0` |
| `smbprotocol` | `1.17.0` |
| `python-whois` | `0.9.6` |
| `dnspython` | `2.9.2` |
| `jinja2` | `3.1.6` |
| `packaging` | `26.4` |

`pytest` n'est présent que via l'extra `dev` ; `requirements.txt` reste inchangé et ne contient pas `pytest`.

### 5.2 Reproduction ciblée avant / après

Sur la base `c7258f5` avec le venv neuf :

- **D1 + D2 :** `5 failed in 14.75s` — les 3 tests Typer (`AttributeError: 'TyperOption' object has no attribute 'type'`) et les 2 tests d'intégration C06 (`assert False` sur `verdict == "PASS"`).
- **C4 :** les 2 tests `test_sxag_harness_c09.py` passent en venv (`2 passed in 1.09s`), confirmant que l'absence de venv est la cause CI.
- **C1 :** les tests UID passent en local `uid=1000` (fixture `1000` coïncide avec l'utilisateur) ; la simulation d'un effectif `1001` sur des fichiers `uid=1000` reproduit `StoragePermissionError`. Le log CI montre directement `uid=1001` et `utilisateur effectif uid=1000`.
- **C2 :** `/opt` local est `0755 root:root` ; le log CI montre `/opt (inscriptible par groupe/autres (mode 0o777))`.
- **C3 :** commit `7247806046692b281eee58b774d68d6b38f89d0b` résolu (`commit`) dans le clone complet ; absent d'un clone `--depth 1` (`could not get object info`, 1 commit).

Après corrections, la suite ciblée des 9 fichiers concernés a été exécutée avec HOME isolé et `umask 022` :

```bash
umask 022 && HOME=/tmp/opencode/target-home \
  /tmp/opencode/ci-green-venv/bin/python -m pytest \
  tests/test_cli_help.py tests/test_netlab_interactive.py tests/test_packaging.py \
  tests/test_tool_enum4linux_path.py tests/test_sxag_c06_linux.py \
  tests/test_sxag_c06_linux_integration.py tests/test_sxag_harness_c09.py \
  tests/test_sxag_core_manifest.py tests/test_sxag_normalize_view.py \
  -q --tb=short
```

**Résultat :** `380 passed, 1 skipped in 75.79s` — code de sortie `0`.

### 5.3 Suite complète locale

Après les corrections, la suite complète a été exécutée dans le venv neuf avec un environnement isolé cohérent : `TMPDIR`, `HOME` et `--basetemp` placés sous un même répertoire temporaire court sur tmpfs, `NO_COLOR`/`TERM`/`COLUMNS`/`LINES` retirés de l'environnement ambiant et `_TYPER_FORCE_DISABLE_TERMINAL=1` comme dans le runner CI.

```bash
cd /tmp/opencode/ci-green-remediation-01
umask 022
rm -rf /dev/shm/cg && mkdir -p /dev/shm/cg/tmp/home
env -u NO_COLOR -u TERM -u COLUMNS -u LINES \
  _TYPER_FORCE_DISABLE_TERMINAL=1 \
  HOME=/dev/shm/cg/tmp/home \
  TMPDIR=/dev/shm/cg/tmp \
  /tmp/opencode/ci-green-venv/bin/python -m pytest \
  --basetemp=/dev/shm/cg/tmp/bt --tb=short -q
```

**Résultat exact :** `4868 passed, 2 skipped, 2 warnings in 329.69s (0:05:29)` — code de sortie `0`, 0 échec sur 4870 tests exécutés. Log conservé hors dépôt : `/tmp/opencode/local-full-final2.log`.

Les deux avertissements sont préexistants et localisés dans `detect/tcp_scan.py:298` (`DeprecationWarning` Scapy sur l'évaluation booléenne d'un élément XML dans `test_c3_port_states.py`) ; ils ne proviennent d'aucun fichier modifié.

Le répertoire de `--basetemp` doit rester sous `tempfile.gettempdir()` (donc sous `TMPDIR`) car les contrôles C09 vérifient que `HOME` et `tmp_path` sont confinés sous le répertoire temporaire du système. Un essai antérieur avec `HOME`, `TMPDIR` et `--basetemp` dans trois arborescences distinctes a produit trois échecs C09 `home_is_temp=False` / `pytest_home_is_temp=False`, artefact de l'invocation locale et non une régression du code. De même, des essais locaux avec un chemin temporaire très long ou un environnement `TERM=dumb`/`NO_COLOR=1` hérité du shell ont montré des sensibilités de tests de présentation/chemins non modifiés ; l'environnement final ci-dessus, équivalent aux conditions du runner, donne un résultat entièrement vert.

### 5.4 Contrôles de non-régression par domaine

Un run ciblé de non-régression couvrant les domaines exigés (CLI et CLI interactive, Credential Vault, sécurité credentials T22, scoring Auto Scan/CVE, état terminal, stockage/permissions, packaging, plus C06) a été exécuté dans le même venv et le même type d'environnement isolé :

```bash
cd /tmp/opencode/ci-green-remediation-01
umask 022
rm -rf /dev/shm/cg-dom && mkdir -p /dev/shm/cg-dom/home
env -u NO_COLOR -u TERM -u COLUMNS -u LINES \
  _TYPER_FORCE_DISABLE_TERMINAL=1 \
  HOME=/dev/shm/cg-dom/home TMPDIR=/dev/shm/cg-dom \
  /tmp/opencode/ci-green-venv/bin/python -m pytest \
  --basetemp=/dev/shm/cg-dom/bt --tb=short -q \
  tests/test_cli.py tests/test_cli_coherence.py tests/test_cli_doctor.py \
  tests/test_cli_help.py tests/test_netlab_interactive.py \
  tests/test_terminal_state.py tests/test_repl_terminal_state.py \
  tests/test_credential_vault.py tests/test_credential_dictionary.py \
  tests/test_creds_cli.py tests/test_creds_security.py tests/test_ssh_creds.py \
  tests/test_smb_creds.py tests/test_default_creds.py \
  tests/test_auto_scan_post_enrichment_scoring.py tests/test_risk_scorer.py \
  tests/test_cve_db_phase2b.py tests/test_cve_db_quality.py tests/test_assessment.py \
  tests/test_storage_paths.py tests/test_user_paths.py tests/test_database_paths.py \
  tests/test_database.py tests/test_packaging.py tests/test_dependencies.py \
  tests/test_sxag_c06_linux.py
```

**Résultat exact :** `1255 passed, 1 skipped in 171.63s (0:02:51)` — code de sortie `0`, 0 échec. Log conservé hors dépôt : `/tmp/opencode/domain-regression.log`.

| Domaine vérifié | Fichiers de test couverts | Résultat |
|---|---|---|
| CLI et CLI interactive | `test_cli.py`, `test_cli_coherence.py`, `test_cli_doctor.py`, `test_cli_help.py`, `test_netlab_interactive.py` | inclus dans `1255 passed, 1 skipped` |
| État terminal | `test_terminal_state.py`, `test_repl_terminal_state.py` | inclus |
| Credential Vault | `test_credential_vault.py`, `test_credential_dictionary.py`, `test_creds_cli.py` | inclus |
| Sécurité credentials T22 | `test_creds_security.py`, `test_ssh_creds.py`, `test_smb_creds.py`, `test_default_creds.py` | inclus |
| Scoring Auto Scan / CVE | `test_auto_scan_post_enrichment_scoring.py`, `test_risk_scorer.py`, `test_cve_db_phase2b.py`, `test_cve_db_quality.py`, `test_assessment.py` | inclus |
| Stockage et permissions | `test_storage_paths.py`, `test_user_paths.py`, `test_database_paths.py`, `test_database.py`, `test_sxag_c06_linux.py` | inclus |
| Packaging / dépendances | `test_packaging.py`, `test_dependencies.py` | inclus |

Le seul fichier de code applicatif modifié, `sxag/harness/c06_linux/proof.py`, concerne la classification de preuve C06 ; aucune logique CLI, vault, credentials, scoring, base de données, stockage ou packaging n'a été modifiée. Les contrôles de sécurité de propriétaire/permissions, `geteuid()`/`sudo`, et les assertions Git restent inchangés.

### 5.5 Vérifications statiques et hygiène

| Contrôle | Résultat |
|---|---|
| Syntaxe AST de tous les `.py` (hors venv/caches) | `AST OK` (code 0) |
| `mypy` | `NOT PERFORMED` — absent du venv (`MYPY ABSENT`), installation interdite pendant la vérification |
| `ruff` | `NOT PERFORMED` — absent (`RUFF ABSENT`) |
| `pylint` | `NOT PERFORMED` — absent (`PYLINT ABSENT`) |
| Invariants §4 sur les fichiers modifiés | Aucun nouveau `print()` hors CLI/scripts, aucun nouvel import `sqlite3` hors `core/database.py`, aucun nouveau `risk_score` hors `core/risk_scorer.py` ; occurrences préexistantes des tests qualifiées légitimes |
| Secrets dans le diff | `AUCUN MOTIF DANS LE DIFF` (`git diff c7258f5..HEAD -U0` filtré) |
| `git diff --check` | Code 0, aucune erreur |
| Acceptation cible | `NOT APPLICABLE` — mission CI/tests, aucune cible réseau réelle |

---

## 6. Workflow GitHub Actions réel final

Déclenchement sur la branche publiée :

```bash
git push -u origin fix/ci-green-remediation-01
gh workflow run tests.yml --ref fix/ci-green-remediation-01
gh run view 52936165558 --json status,conclusion,jobs,url,headSha,createdAt,updatedAt
gh run view 52936165558 --log
```

- **URL :** https://github.com/GedeonTch/sentinelX/actions/runs/52936165558
- **ID du run :** `52936165558`
- **Événement :** `workflow_dispatch`
- **SHA testé :** `71797201fce7e399b3484041bf2b8e84a2c830d8`
- **Statut / conclusion du run :** `completed` / `success`
- **Job `test` :** ID `163890756681`, URL https://github.com/GedeonTch/sentinelX/actions/runs/52936165558/job/163890756681, conclusion **`success`**

### Étapes du job `test`

| # | Étape | Conclusion | Preuve |
|---:|---|---|---|
| 1 | Set up job | success | — |
| 2 | Run actions/checkout@v4 | success | clone avec `fetch-depth: 0` |
| 3 | Run actions/setup-python@v5 | success | CPython `3.11.18` |
| 4 | Create and activate virtual environment | success | `python -m venv .venv` + `$PWD/.venv/bin` dans `GITHUB_PATH` |
| 5 | Verify virtual environment | success | `Python 3.11.18` ; `/home/runner/work/sentinelX/sentinelX/.venv/bin/python` |
| 6 | Install dependencies | success | `python -m pip install -r requirements.txt` |
| 7 | Install project with test dependencies (provides the sentinel entry point) | success | `python -m pip install ".[dev]"` ; `pytest-9.2.0`, `sentinelx-0.1.0` installés |
| 8 | Run tests | success | `python -m pytest --tb=short -q` |
| 9 | Post Run actions/setup-python@v5 | success | — |
| 10 | Post Run actions/checkout@v4 | success | — |
| 11 | Complete job | success | — |

### Versions installées dans le job CI (log réel)

`Python 3.11.18` ; `typer 0.29.5`, `rich 15.0.0`, `PyYAML 6.0.5`, `pytest 9.2.0`, `cryptography 46.0.7`, `paramiko 5.1.0`, `scapy 2.8.0`, `portalocker 3.2.0`, `smbprotocol 1.17.0`, `python-whois 0.9.6`, `dnspython 2.9.2`, `jinja2 3.1.6`, `packaging 26.4`, `sentinelx 0.1.0`.

### Résultat exact de la suite CI

- **Commande :** `python -m pytest --tb=short -q`
- **Résultat exact :** **`4868 passed, 2 skipped in 137.04s (0:02:17)`**
- **Échecs :** **0**
- **Total exécuté :** 4870 tests (4868 réussis + 2 ignorés).
- **Code de sortie du job :** `success`.

### Comparatif base → final

| Mesure | Base `52799881079` @ `2139a8e` | Final `52936165558` @ `7179720` |
|---|---|---|
| Python | 3.11.18 | 3.11.18 |
| Checkout | superficiel par défaut | `fetch-depth: 0` |
| Virtualenv | aucun | `.venv` créé et vérifié |
| Installation | `python -m pip install ".[dev]"` | `pip install -r requirements.txt` puis `python -m pip install ".[dev]"` |
| Tests exécutés | 4869 | 4870 (+1 test de non-régression C06 ajouté) |
| Échecs | 43 | **0** |
| Réussis | 4824 | **4868** |
| Ignorés | 2 | 2 |
| Durée | 174.86s | 137.04s |
| Job `test` | failure | **success** |

Arithmétique : 4824 réussis de base + 43 échecs corrigés + 1 nouveau test de non-régression = 4868 réussis ; 4869 + 1 = 4870 tests.

---

## 7. Différences local / CI et réserves

1. **Python :** venv local en `3.12.3` (seul interpréteur disponible localement) ; runner CI réel en `3.11.18`, qui est l'environnement de référence du verdict. Les dépendances de test et de production observées sont identiques en versions majeures/mineures (`typer 0.29.5`, `rich 15.0.0`, `pytest 9.2.0`, etc.).
2. **Environnement système :** local `uid=1000`, `/opt` `0755 root:root` ; runner CI `uid=1001`, `/opt` `0o777`. Les corrections de fixtures modélisent ces écarts sans modifier le système ni les contrôles de sécurité.
3. **Environnement local de test :** le run local final donne les mêmes comptes que la CI (`4868 passed, 2 skipped`) mais avec `2 warnings` supplémentaires liés à Python 3.12/Scapy (`detect/tcp_scan.py:298`), absents du run CI en Python 3.11.18. L'invocation locale doit utiliser un `HOME`, un `TMPDIR` et un `--basetemp` cohérents sous un même répertoire temporaire court, sans `NO_COLOR`/`TERM` ambiants, pour satisfaire les contrôles C09 et les tests de présentation ; ces contraintes sont documentées section 5.3. Aucun test n'a été modifié pour ces sensibilités d'environnement.
4. **Shared Memory bloquée :** aucun checkpoint n'a pu être écrit. `latest_checkpoint` / `write_checkpoint` échouent avec `HandoffValidationError: reference.missing` à cause de quatre entrées historiques de `sxag/memory/handoffs/sentinelx/` référençant des fichiers de preuve absents. Ces fichiers historiques n'ont été ni modifiés ni supprimés ; la préservation du travail est assurée par les commits et la publication Git sur la branche. Aucun checkpoint n'est revendiqué.
5. **Portée du workflow final :** le run `52936165558` porte sur le SHA de correction `7179720`. Le commit de rapport est purement documentaire et ne modifie aucun code exécuté par les tests.
6. **Intégration :** aucun merge, rebase, force-push ou modification de `a4-arena`, `main` ou du workspace principal. La branche `fix/ci-green-remediation-01` est publiée pour revue/intégration ultérieure selon la décision du propriétaire.

---

## 8. Handover et reproductibilité

- **Branche publiée :** `origin/fix/ci-green-remediation-01`
- **Base :** `origin/a4-arena` = `c7258f52c7018255d18f3e3d79f3ee7bc414ec5a`
- **Commits de correction testés :** `f4615ff`, `ef75108`, `71797201fce7e399b3484041bf2b8e84a2c830d8`
- **Rapport :** `agent-exchange/SENTINELX-CI-GREEN-REMEDIATION-01-REPORT.md`
- **Run réel final :** https://github.com/GedeonTch/sentinelX/actions/runs/52936165558 — job `test` **success**, `4868 passed, 2 skipped in 137.04s`, 0 échec.
- **Verdict :** **`PASS — CI GREEN`**

Reproduction du contrôle CI réel après checkout de la branche :

```bash
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip install ".[dev]"
python -m pytest --tb=short -q
```

Prérequis Git : clone complet (contenant `7247806046692b281eee58b774d68d6b38f89d0b`), ou `git fetch --unshallow`.

Reproduction ciblée des catégories sur la base `c7258f5` (avant correction) :

```bash
# D1 + D2 (nécessite typer 0.29.5 et le bundle C06 réel)
python -m pytest tests/test_cli_help.py \
  tests/test_sxag_c06_linux_integration.py -q --tb=short
# Attendu sur base : 5 failed (3 Typer + 2 C06)

# C4 : doit passer dans un venv actif, échouer hors venv
python -m pytest tests/test_sxag_harness_c09.py -q --tb=short

# C3 : vérifier la présence de l'historique
git cat-file -t 7247806046692b281eee58b774d68d6b38f89d0b
```
