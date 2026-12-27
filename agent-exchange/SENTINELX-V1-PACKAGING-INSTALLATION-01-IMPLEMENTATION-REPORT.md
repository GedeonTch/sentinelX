# SENTINELX-V1-PACKAGING-INSTALLATION-01 — Rapport d'implémentation (Ticket A)

- **Date :** 2026-12-27
- **Agent :** opencode-agent
- **Spécification normative :** `agent-exchange/SENTINELX-V1-DESIGN-FINAL-CORRECTIONS-01-REPORT.md` (Ticket A, A1–A16)
- **Base exacte :** `origin/a4.arena` = `9b2f9e9bd32609cf4a7d3d2051cc3606f78c4189`
- **Branche :** `feature/netlab-v1-packaging-interactive-cli-01`
- **Commit Ticket A :** `734040f477291e01c63ae9dbe735220fc877592d` — `feat(packaging): add installable sentinelx-netlab package`
- **Commit final (Ticket B inclus) :** `2ea5d7604336732580cc2059bd0502bcd4ed0903`
- **Worktree :** `/tmp/opencode/netlab-v1-packaging-interactive-cli-01`
- **Wheel final :** `dist/sentinelx-0.1.0-py3-none-any.whl` — SHA-256 `bc913efcf72abc93e965b3180f14b99c6687cd59290bd9d063a7f0f863438bc3`

## 1. Résumé des modifications

- `config.yaml` déplacé vers `knowledge/config.yaml`, déclaré dans `[tool.setuptools.package-data]` (`knowledge = ["*.json", "config.yaml"]`).
- Lecture des coefficients de scoring via `importlib.resources.files("knowledge").joinpath("config.yaml").read_text(encoding="utf-8")` dans `core/risk_scorer.py` et `sentinel/sentinel_manager.py`.
- Configuration utilisateur `~/.netlab/lab_config.yaml` via `storage_paths.lab_config_path()` et `require_persistent_operation`, avec écriture privée atomique et refus root/symlink/propriétaire étranger. Aucune écriture de données utilisateur dans `site-packages`.
- `core/storage_paths.py` : ajout de `lab_config_path()` et `cli_history_path()` (résolution seule, sans `mkdir`).
- `pyproject.toml` : conservation de `sentinel = "sentinel.command:main"`, ajout de `sentinelx-netlab = "netlab_command:main"`, `py-modules = ["cli", "netlab_command", "netlab_interactive"]`, `Typer>=0.12,<0.30`, `pytest` déplacé dans `[project.optional-dependencies] dev = ["pytest>=8.0"]`, pas de nouveau backend de build.
- `cli.py` : `VERSION` unique via `importlib.metadata.version("sentinelx")` avec repli `PackageNotFoundError` → `"0.1.0-dev"`, partagée par `--version`, bannière et diagnostics.
- `requirements.txt` : `typer>=0.12,<0.30`, suppression de `pytest` à l'exécution.
- `README.md` : procédures d'installation pipx, désinstallation, `setcap` externe (administration uniquement), développement/tests et mode interactif.
- `tests/test_packaging.py` (9 tests) et correction de l'exemple documenté `auto_scan` dans `tests/test_cli_help.py`.

## 2. Critères d'acceptation A1–A16

| Critère | Verdict | Preuve / commande | Code de sortie | Réserve |
|---|---|---|---|---|
| A1 — `python -m build --wheel --no-isolation` produit un wheel sans erreur | **PASS** | `/tmp/opencode/sx-build-venv/bin/python -m build --wheel --no-isolation` dans le worktree final ; `Successfully built sentinelx-0.1.0-py3-none-any.whl` ; sortie sauvegardée `/tmp/opencode/v1-evidence-pre/final-build.out` | 0 | Avertissement non bloquant de setuptools sur les données de package ; build réussi. |
| A2 — Le wheel contient `netlab_command.py` et `netlab_interactive.py` | **PASS** | `unzip -l dist/sentinelx-0.1.0-py3-none-any.whl` → `netlab_command.py` (844 o), `netlab_interactive.py` (22087 o) ; `/tmp/opencode/v1-evidence-pre/final-wheel-list.txt` | 0 (unzip) | — |
| A3 — Le wheel contient `knowledge/config.yaml` | **PASS** | `unzip -l …` → `knowledge/config.yaml` (893 o) ; aucun `config.yaml` racine dans le wheel | 0 (unzip) | — |
| A4 — `sentinelx-netlab --help` fonctionne depuis un venv propre hors dépôt | **PASS** | Depuis `/tmp` avec HOME isolé : `/home/anonymous/.local/bin/sentinelx-netlab --help` et `/tmp/opencode/sx-final-venv/bin/sentinelx-netlab --help` ; sortie `Usage: sentinelx-netlab [OPTIONS]…` | 0 | Validé sur Python 3.12.3 (voir A9 pour Python 3.11). |
| A5 — `import netlab_interactive` depuis le venv installé | **PASS** | `/home/anonymous/.local/share/pipx/venvs/sentinelx/bin/python -c "import netlab_interactive"` (cwd `/tmp`) et `sx-final-venv/bin/python -c` → `import_ok` | 0 | — |
| A6 — `netlab config set lab.scope 192.168.1.0/24` écrit dans `~/.netlab/lab_config.yaml`, jamais dans `site-packages` | **PASS** | Depuis `/tmp`, HOME=`/tmp/opencode/v1-evidence-install/home-config` : `sentinelx-netlab config set lab.scope 192.168.1.0/24` → `Config updated: lab.scope = 192.168.1.0/24` ; fichier créé `$HOME/.netlab/lab_config.yaml` mode `0600`, contenu `lab:\n  lab.scope: 192.168.1.0/24` ; `find` ne trouve que `site-packages/knowledge/config.yaml` | 0 | Le nom installé est `sentinelx-netlab` ; `netlab` est le préfixe documentaire/REPL. |
| A7 — `netlab config show` lit `~/.netlab/lab_config.yaml` ; coefficients via `importlib.resources` | **PASS** | `sentinelx-netlab config show` sur le même HOME → tableau `lab.scope | 192.168.1.0/24` ; `core.risk_scorer._load_config()` → `base_severity.critical=90`, `confidence_factor.probable=0.85`, `exposure_factor.external=1.15` ; `tests/test_risk_scorer.py` inclus dans les 533 tests ciblés | 0 | — |
| A8 — Comportement identique direct vs REPL pour `doctor`, `scan`, `findings` | **PASS** | Comparaison PTY avec normalisation ANSI/espaces : `doctor` source direct vs REPL `doctor` et `netlab doctor` → identique (4017 car., rc 0/0) ; `findings list --session session-pager-001` → identique (4872 car., rc 0/0) ; `scan --target not_a_target` → identique (131 car., rc direct 1 / REPL 0 car la session REPL absorbe `SystemExit`) ; comparaison équivalente sur le wheel installé (`INSTALLED_A8_DOCTOR_MATCH True`, 4017 car.) ; preuves `/tmp/opencode/v1-evidence-pre/a8_b7_robust.out` et `a8_remaining.out` | 0 (doctor/findings les deux modes ; scan direct 1, REPL 0 attendu) | Comparaison sur cible invalide pour `scan` afin d'éviter un scan réseau réel ; le code de sortie direct diffère du REPL car la session REPL intercepte `SystemExit` et continue, la sortie affichée est identique. |
| A9 — `pipx install . --python python3.11` sur Ubuntu 22.04 | **NOT RUN** | Environnement disponible : Linux Mint 22.1 Xia (base Ubuntu 24.04 noble), Python 3.12.3, pas de Python 3.11. Installation pipx réelle réalisée sur Python 3.12.3 (voir rapport de validation). | — | Environnement exact Ubuntu 22.04/Python 3.11 non disponible ; à rejouer sur le lab cible. |
| A10 — `pipx uninstall sentinelx` → `~/.netlab/` préservé | **PASS** | Test isolé avec `PIPX_HOME=/tmp/opencode/pipx-uninstall-test`, `PIPX_BIN_DIR=/tmp/opencode/pipx-uninstall-bin`, HOME=`/tmp/opencode/pipx-uninstall-home` (marqueur + session factices) : installation puis `pipx uninstall sentinelx` → `uninstalled sentinelx!`, fichiers `.netlab` intacts ; snapshot réel `~/.netlab` inchangé avant/après | 0 | Test isolé pour ne pas désinstaller l'installation réelle finale ; l'installation réelle reste en place. |
| A11 — `--version` et bannière affichent la même `VERSION` (`0.1.0` installé, `0.1.0-dev` source) | **PASS** | Installé : `sentinelx-netlab --version` → `NetLab version 0.1.0` ; bannière REPL installée → `SentinelX NetLab  v0.1.0` ; source sans egg-info : `/usr/bin/python3 cli.py --version` → `NetLab version 0.1.0-dev` ; bannière source `/usr/bin/python3` → `SentinelX NetLab  v0.1.0-dev` | 0 | — |
| A12 — Installation hors ligne depuis wheel + wheels de dépendances Python 3.11 | **NOT RUN** | Équivalent hors ligne exécuté sur Python 3.12 : `/tmp/opencode/sx-final-venv/bin/python -m pip install --no-index --find-links /tmp/opencode/wheelhouse dist/sentinelx-0.1.0-py3-none-any.whl` → `Successfully installed … sentinelx-0.1.0`, puis `--version`/`config set` OK. Roue pipx également installée hors ligne via wheelhouse local. | 0 (équivalent 3.12) | Version Python 3.11 non disponible ; à rejouer sur le lab cible. |
| A13 — `pytest` absent d'un `pip install dist/*.whl` propre (sans extra dev) | **PASS** | `/tmp/opencode/sx-final-venv/bin/python -m pip show pytest` → `WARNING: Package(s) not found: pytest` (rc 1) ; venv pipx : `python -m pip show pytest` → absent ; `METADATA` contient uniquement `Requires-Dist: pytest>=8.0; extra == "dev"` | 1 attendu (package absent) | — |
| A14 — `nmap_privileges.py` ne pose aucune capability — `setcap` absent | **PASS** | `grep -n setcap core/nmap_privileges.py` → aucune sortie (rc 1) ; `git diff 9b2f9e9 HEAD -- core/nmap_privileges.py` → 0 ligne ; seule occurrence `setcap` hors fichier : commentaire `core/platform_runtime.py:6` (« jamais sudo ou setcap ») | 1 attendu (absent) | — |
| A15 — Tests existants passent après modifications | **PASS (ciblé)** | `HOME=/tmp/opencode/test-home-targeted umask 022 /home/anonymous/sentinelX/venv/bin/python -m pytest -q --tb=short tests/test_packaging.py tests/test_netlab_interactive.py tests/test_cli_help.py tests/test_cli.py tests/test_cli_coherence.py tests/test_cli_doctor.py tests/test_storage_paths.py tests/test_risk_scorer.py tests/test_creds_cli.py tests/test_sentinel_whitelist_cli.py tests/test_t24_recon_cli.py` → **533 passed** ; `tests/test_sentinel_baseline_reliability.py` → **77 passed** | 0 | Suite complète non verte sur la base dans ce venv : 2 tests préexistants de `tests/test_device_fingerprint.py` échouent déjà à `9b2f9e9` avec Rich 15.0.0 (libellés de progression) ; voir réserve ci-dessous. |
| A16 — `knowledge/config.yaml` lisible via `importlib.resources` depuis un venv propre | **PASS** | Depuis `/tmp` : `sx-final-venv/bin/python -c "import importlib.resources as r; print(len(r.files('knowledge').joinpath('config.yaml').read_text(encoding='utf-8')))"` → `884` ; même test dans le venv pipx → `884` | 0 | — |

## 3. Tests et preuves exécutés (Ticket A)

| Commande | Résultat | Code |
|---|---|---|
| `HOME=/tmp/opencode/test-home-a /home/anonymous/sentinelX/venv/bin/python -m pytest tests/test_packaging.py -q --tb=short` | `9 passed` | 0 |
| `/tmp/opencode/sx-build-venv/bin/python -m build --wheel --no-isolation` | wheel `sentinelx-0.1.0-py3-none-any.whl` construit | 0 |
| `unzip -l dist/sentinelx-0.1.0-py3-none-any.whl` | modules top-level + `knowledge/config.yaml` + entry points présents | 0 |
| Venv propre hors dépôt `/tmp/opencode/sx-final-venv` : install roue hors ligne, `--version`, `--help`, import, ressource, config, `sentinel --help` | tous OK ; pytest absent ; `sentinelx-netlab --version` = `0.1.0` | 0 |
| Liste ciblée de 11 fichiers de tests (voir A15) | `533 passed` | 0 |
| `tests/test_sentinel_baseline_reliability.py` | `77 passed` | 0 |

## 4. Invariants et hygiène

- Aucun changement de pipeline, aucune logique métier ajoutée dans les modules d'entrée.
- `risk_score` reste calculé uniquement dans `core/risk_scorer.py` (vérification `grep` : seules des affectations `None` ou lectures hors scorer).
- SQLite reste utilisé via la couche DB existante ; aucune nouvelle base ou écriture SQLite dans le packaging.
- Aucune écriture de données utilisateur dans `site-packages` ; `knowledge/config.yaml` est la ressource packagée.
- Aucun `setcap`, aucune élévation de privilèges, aucune installation automatique de Nmap.
- Le point d'entrée `sentinel` fonctionne toujours (`sentinel --help` rc 0 depuis le venv pipx et depuis le venv propre).
- `python3 cli.py --help` reste rétrocompatible (rc 0).
- Six modifications locales préexistantes du workspace principal `/home/anonymous/sentinelX` intactes ; `~/.netlab` réel (128 Mo) inchangé (snapshot avant/après identique).
- Deux commits exacts sur la branche, poussés sans force : `734040f…` puis `2ea5d76…`.

## 5. Réserves et points pour la revue Kiro

1. **A9 / A12 :** environnement exact Ubuntu 22.04 + Python 3.11 + hors ligne non disponible ici ; preuves équivalentes fournies sur Linux Mint 22.1 Xia (Ubuntu 24.04) + Python 3.12.3, y compris installation hors ligne via wheelhouse local. À rejouer sur le lab cible.
2. **A15 :** la suite complète n'est pas verte sur la base `9b2f9e9` dans le venv de travail : `tests/test_device_fingerprint.py::TestOperationalMessages::test_pass_one_progress_label_is_operational` et `test_pass_two_progress_label_is_operational` échouent déjà à la base avec Rich 15.0.0 (comportement de rendu de `Progress`). Aucun test modifié pour masquer ce point ; 533 tests ciblés + 77 tests de fiabilité de baseline passent après modifications. Une tentative de suite élargie avec `--ignore=tests/test_device_fingerprint.py` sous timeout 540 s a été interrompue par le timeout à 45 % (`SUITE_TIMEOUT_RC=124`, preuve `/tmp/opencode/v1-evidence-pre/full-suite-excl-preexisting.out`) ; elle n'est pas utilisée comme preuve PASS. Voir le rapport interactif pour le détail de l'exécution élargie.
3. `dist/` et les rapports `agent-exchange/` restent non suivis dans le worktree (livrables de mission et artefact de build), conformément aux deux commits exacts demandés.
