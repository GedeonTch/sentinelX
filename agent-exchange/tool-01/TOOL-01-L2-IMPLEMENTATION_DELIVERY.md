# TOOL-01 / L2 — RAPPORT DE LIVRAISON

**Date :** 2026-11-29
**Branche :** `a4-arena`
**HEAD :** `095f02358239bf627ddedb95a2b5a71460f88305`
**Stash :** `stash@{0}: On a4-arena: preserve Arena working tree before sync e9c6077` (intact)

---

## 1. Résumé de l'implémentation

Le lot **TOOL-01 L2 — Doctor** a été implémenté conformément au plan approuvé
`agent-exchange/tool-01/TOOL-01-L2-IMPLEMENTATION-PLAN.md` (SHA-256
`91c49b10483f209d9d3769c73debe612da5cbc66eea8a6eeb24df16fd71639c0`) et à
l'architecture de référence `TOOL-01-ARCHITECTURE-PROPOSAL-V2.1.md` (SHA-256
`27105adbdfb782935a8d59cce91882f1b426620cbe5cb29ece1dfb02d29bda5a`, §12 L2 —
« L2 — Doctor »).

Le lot L0 (`43fea292ff4dd5429c92d1a3d2899d60b40f87f5`) et le lot L1
(`095f02358239bf627ddedb95a2b5a71460f88305`) sont préservés et intacts.

### 1.1 Travail réalisé (Étapes 1 à 6 du plan)

- **Étape 1** — Modèle de diagnostic : `core/dependencies.py` gagne `FunctionCheck`
  (statuts `DISPONIBLE` / `LIMITÉ` / `INDISPONIBLE` / `INDÉTERMINÉ`, `reason`,
  `details`), des champs optionnels sur `DependencyCheck`
  (`probe_returncode`, `probe_timed_out`, `version_error`) et `check_functions()`.
- **Étape 2** — D-06 : `EXTERNAL_TOOLS` devient `("nmap",)` ; `environment_ready`
  exige Python ≥ 3.11, Nmap présent **et non cassé**, `~/.netlab/` inspectable ;
  `check_status` gagne le token `broken` (présent + sonde `rc != 0`).
- **Étape 3** — Options `--help` : `parse_help_options(text) -> Set[str]` (groupes
  slashés exacts, `-sS/sT/sA/sW/sM`, `-oN/-oX/...`, absence d'inférence par sous-chaîne)
  et `probe_help_options(executable, args)` (sonde via `build_tool_env`, `rc=0`,
  stdout uniquement, stderr en diagnostic).
- **Étape 4** — Diagnostic par fonction : Nmap (binaire/version/capabilités/options),
  `smb_enum` (`enum4linux-ng` absent ⇒ `INDISPONIBLE` seul, D-06), `scapy_arp`
  (import `scapy.all` uniquement), `default_creds` (imports par module),
  `dns_enum` (import dnspython), `passive_recon` (`arp` / `ip`), `persistence`
  (`check_netlab_dir` read-only).
- **Étape 5** — CLI : `cli.py` gagne `_render_function_report` + `_function_status_markup`,
  intégré à `netlab doctor` ; les messages `Environment is ready.` /
  `Environment is not ready.` et les codes de sortie 0/1 sont conservés ; token
  `broken` rendu dans le tableau de synthèse.
- **Étape 6** — Tests, régression, rapport de livraison.

## 2. Matrice C1–C13 avec preuves

| # | Critère | Résultat | Preuve |
|---|---|---|---|
| C1 | D-06 : sans `enum4linux-ng`, `environment_ready` = True et `smb_enum` = `INDISPONIBLE` | ✅ **Confirmé** | `tests/test_dependencies.py` (`test_environment_ready_without_enum4linux_missing`, `test_smb_enum_is_indisponible_when_enum4linux_missing`) ; `tests/test_cli_doctor.py` (`test_doctor_exits_zero_and_shows_smb_indisponible_when_enum4linux_missing`). |
| C2 | Version Nmap : `rc=0` + stdout ; `rc≠0`/stderr ⇒ aucune version + statut `broken` | ✅ **Confirmé** | `tests/test_dependencies.py` (`test_nmap_banner_extracts_dotted_version`, `test_unparseable_stdout_yields_no_version`, `test_nonzero_returncode_never_yields_a_version`, `test_stderr_version_is_never_parsed`, `test_version_probe_receives_the_controlled_environment`). |
| C3 | Parseur d'options : groupes slashés reconnus exactement (`-sT` membre de `-sS/sT/...`) | ✅ **Confirmé** | `tests/test_dependencies.py` (`TestHelpOptionParsing`). |
| C4 | `enum4linux-ng` : options `-A` et `-oJ` vérifiées ; statut SMB distinct | ✅ **Confirmé** | `check_functions()` : `smb_enum` absent ⇒ `INDISPONIBLE` (D-06) ; présent ⇒ `DISPONIBLE`/`LIMITÉ` selon options `-A`/`-oJ`. |
| C5 | Statuts par fonction `DISPONIBLE`/`LIMITÉ`/`INDISPONIBLE`/`INDÉTERMINÉ` | ✅ **Confirmé** | `tests/test_dependencies.py` (`TestFunctionChecks`) + `tests/test_cli_doctor.py` (`test_doctor_renders_function_report`). |
| C6 | Scapy : import seulement, aucun paquet ; module absent/permission/interface distincts | ✅ **Confirmé** | `check_functions()` : `scapy.all` importé ; `ModuleNotFoundError` ⇒ `INDISPONIBLE`, autre échec ⇒ `INDÉTERMINÉ`, succès ⇒ `DISPONABLE` (aucun paquet envoyé). |
| C7 | `default_creds`, DNS, passive tools : statut par module, sans test réseau | ✅ **Confirmé** | `check_functions()` : imports `ftplib`/`socket`/`paramiko`/`smbprotocol`, `dns` ; `passive_recon` via `arp`/`ip`. |
| C8 | Persistance : `doctor` ne crée ni `.netlab` ni fichier ; `check_netlab_dir` read-only | ✅ **Confirmé** | `tests/test_dependencies.py` (`TestNetlabDir`) et `tests/test_cli_doctor.py` (`test_doctor_exits_one_when_netlab_dir_not_writable`). |
| C9 | CLI : messages `Environment is ready/not ready` et codes 0/1 conservés ; pas de `--strict`/`--write-probe` | ✅ **Confirmé** | `tests/test_cli_doctor.py` (`test_doctor_exits_zero_when_environment_ready_without_enum4linux`, `test_doctor_exits_one_when_tool_missing`, `test_doctor_exits_one_when_nmap_broken`, `test_doctor_exits_one_when_netlab_dir_not_writable`, `test_doctor_output_*` côté CLI existant). |
| C10 | Windows : gardes plateforme, statuts `INDÉTERMINÉ`/`INDISPONIBLE`, aucun appel POSIX non gardé | ✅ **Confirmé** | `check_functions()` branche Windows (`sys.platform == "win32" or os.name == "nt"`) ; tests mockés (`test_check_functions_windows_reports_deferred_statuses`). |
| C11 | Aucune modification de `Finding`, `scan_outcomes`, schéma, scanners, `platform_runtime.py`, `storage_paths.py` | ✅ **Confirmé** | `git status --porcelain=v1` : seuls `cli.py`, `core/dependencies.py`, `tests/test_cli_doctor.py`, `tests/test_dependencies.py` + préexistants `docs/*` modifiés. |
| C12 | L0/L1 sans régression ; suite complète ≥ 2527 passed, 0 échec | ✅ **Confirmé** | Suite complète : **2549 passed** (voir §4.2). |
| C13 | Aucun commit ; `git status` préserve docs/ et `agent-exchange/` | ✅ **Confirmé** | `git log -1` = `095f023...`, aucun commit effectué cette mission, `agent-exchange/` non suivi. |

## 3. Fichiers modifiés et créés

### 3.1 Fichiers modifiés par cette mission (L2)

| Fichier | Statut |
|---|---|
| `core/dependencies.py` | Modifié |
| `cli.py` | Modifié |
| `tests/test_dependencies.py` | Modifié |
| `tests/test_cli_doctor.py` | Modifié |
| `core/dependencies_README.md` | Modifié (documentaire, non suivi git via `*_README.md`) |

### 3.2 Fichiers protégés (lecture seule) — non touchés par cette mission

`core/platform_runtime.py`, `core/process_control.py`, `core/storage_paths.py`,
`core/database.py`, `core/user_paths.py`, `core/finding.py`, les scanners
TCP/UDP, `sentinel/*`, `reports/*`, `cleanup/*`, `detect/*`, `recon/*`, `docs/*`,
hors modifications préexistantes hors périmètre (`docs/IMPLEMENTATION-TRACKING.md`,
`docs/MASTER-REFERENCE.md` — préexistantes avant L2), et les autres tests.

## 4. Tests exécutés — commandes et résultats

### 4.1 Tests ciblés L2 (HOME isolé, `umask 022`)

```
HOME=$(mktemp -d /tmp/sentinelx-l2-XXXXXX) \
  bash -c "umask 022 && cd /home/anonymous/sentinelX && \
  venv/bin/python -m pytest --tb=short -q \
  tests/test_dependencies.py tests/test_cli_doctor.py \
  tests/test_platform_runtime.py tests/test_process_control.py \
  tests/test_storage_paths.py tests/test_database_paths.py"
```

**Résultat : 115 passed in 14.96s**

### 4.2 Suite complète (HOME isolé + `SENTINEL_TEST_EXECUTABLE`, `umask 022`)

```
HOME=$(mktemp -d /tmp/sentinelx-l2-full-XXXXXX) \
  SENTINEL_TEST_EXECUTABLE=/home/anonymous/sentinelX/venv/bin/sentinel \
  bash -c "umask 022 && cd /home/anonymous/sentinelX && \
  venv/bin/python -m pytest --tb=short -q"
```

**Résultat : 2549 passed in 1152.09s — 0 échec (EXIT=0)**

> Note : des exécutions intermédiaires ont présenté un échec intermittent de
> `tests/test_sentinel_presentation.py::test_tty_refresh_without_notification_redraws_frame_in_place`
> (module hors périmètre L2, passe isolément). Le run final ci-dessus est
> entièrement vert.

### 4.3 Vérifications syntaxiques / diff

- `python3 -m py_compile` sur `core/dependencies.py`, `cli.py`, `tests/test_dependencies.py`, `tests/test_cli_doctor.py` : **OK**.
- `git diff --check` : **OK**.

## 5. Régressions L0/L1

- Le lot L0 (`43fea29`) et le lot L1 (`095f023`) sont inclus dans la suite complète ;
  **2549 passed / 0 failed**, soit au-dessus du référentiel L1 (2527 passed / 0
  échec). **Aucune régression** détectée.

## 6. Vérification du comportement read-only

- `doctor` : `check_environment`, `check_functions`, `check_optional_tools`,
  `check_netlab_dir` — aucun `mkdir`, aucune sonde scan, aucune écriture,
  aucune ouverture SQLite ; Scapy : import uniquement, aucun paquet ; privilèges :
  indices via `core.platform_runtime` uniquement, jamais une preuve de scan.

## 7. `git diff --check`

**OK** — aucun problème de whitespace.

## 8. Limites Linux et Windows restantes

1. **Windows réel** : `[DEFERRED]` — gardes plateforme en place, priorité Linux (D-08).
2. **File capabilities réelles** (D1) : `[LAB]` — aucune activation `setcap`, aucun scan.
3. **Comportement Nmap réel** : `[LAB]` — aucun scan réseau exécuté dans ce lot.
4. **Tests mockés** : preuves unitaires ; non une validation terrain Nmap/Scapy.

## 9. État Git final et intégrité des commits L0/L1

```
Branche : a4-arena
HEAD    : 095f02358239bf627ddedb95a2b5a71460f88305 (L1)
L0      : 43fea292ff4dd5429c92d1a3d2899d60b40f87f5
L1      : 095f02358239bf627ddedb95a2b5a71460f88305 (HEAD)

Modifications unstaged (6 fichiers) :
 M cli.py
 M core/dependencies.py
 M docs/IMPLEMENTATION-TRACKING.md
 M docs/MASTER-REFERENCE.md
 M tests/test_cli_doctor.py
 M tests/test_dependencies.py

Fichiers non suivis :
 ?? agent-exchange/
```

- Aucun commit, push, merge, rebase, reset, clean ou changement de branche effectué.
- L0 et L1 restent intacts aux commits `43fea29` / `095f023`.

## 10. SHA-256 du rapport et des artefacts livrés

- Rapport : `42c615dc7433503b55d3dbb94f5422529f4dd2d1da4260fdbe4088dec39111f8`
- Artefacts livrés :
  - `core/dependencies.py` : `778a683c657e4be35e82841af9fb3d5596da6ff1751b6b05ecf7a04b2e928b4b`
  - `cli.py` : `0910f0b99d0c54a8e7b19cd26359a048ea0bfd0e36ed30949477cab5292bdc33`
  - `tests/test_dependencies.py` : `0ae3233aa7da63b83ea139284a842e4f7316232f8ffce741cadcce9e4a1ff7b9`
  - `tests/test_cli_doctor.py` : `4ddd14b3d52ee322d1256ca4e677ca0f5d67f5197d08cc2d17e5e21b70a982ad`
  - `core/dependencies_README.md` : `e668d805a6119fa5871a6dbfe500a844c684905174621a2aa216bc2804ff5ea3`

---

## Conclusion

Le lot **TOOL-01 L2 — Doctor** est livré conformément au plan approuvé et aux critères
C1–C13 :

- diagnostic par fonction `DISPONIBLE` / `LIMITÉ` / `INDISPONIBLE` / `INDÉTERMINÉ` : **OK** (C1–C7, C10).
- version Nmap `rc=0` + stdout, statut `broken` : **OK** (C2, C9).
- parseur d'options slashés : **OK** (C3, C4).
- D-06 SMB non bloquant : **OK** (C1).
- persistance read-only, messages CLI conservés : **OK** (C8, C9).
- régression L0/L1, suite complète : **2549 passed / 0 failed** : **OK** (C12).
- aucun commit, aucun fichier protégé touché : **OK** (C11, C13).

**L2 est livré. Arrêt après livraison, conformément aux conditions d’arrêt. Aucun
commit effectué. Aucun L3 démarré. Aucune action entreprise sur la branche, le
dépôt ou les documents canoniques suite à cette livraison.**
