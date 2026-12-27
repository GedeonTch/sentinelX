# SENTINELX-V1-NETLAB-INSTALLATION-VALIDATION-01 — Rapport d'installation et de validation

- **Date :** 2026-12-27
- **Agent :** opencode-agent
- **Spécification normative :** `agent-exchange/SENTINELX-V1-DESIGN-FINAL-CORRECTIONS-01-REPORT.md`
- **Base exacte :** `origin/a4.arena` = `9b2f9e9bd32609cf4a7d3d2051cc3606f78c4189`
- **Branche :** `feature/netlab-v1-packaging-interactive-cli-01`
- **Commits :**
  1. `734040f477291e01c63ae9dbe735220fc877592d` — `feat(packaging): add installable sentinelx-netlab package`
  2. `2ea5d7604336732580cc2059bd0502bcd4ed0903` — `feat(cli): add professional interactive netlab shell`
- **HEAD poussé :** `2ea5d7604336732580cc2059bd0502bcd4ed0903` (`git ls-remote origin refs/heads/feature/netlab-v1-packaging-interactive-cli-01` identique)
- **Wheel final :** `/tmp/opencode/netlab-v1-packaging-interactive-cli-01/dist/sentinelx-0.1.0-py3-none-any.whl`
- **SHA-256 wheel :** `bc913efcf72abc93e965b3180f14b99c6687cd59290bd9d063a7f0f863438bc3`

## 1. Environnement constaté

| Élément | Valeur |
|---|---|
| Distribution | Linux Mint 22.1 Xia (base Ubuntu 24.04 noble), noyau Linux 7.0.0-43-generic x86_64 |
| Python système | `/usr/bin/python3` 3.12.3 |
| Python pipx / venv final | 3.12.3 |
| Nmap | 7.94SVN (bannière/doctor `7.94`, binaire `/usr/bin/nmap`) |
| Pager | `less` 590 (`/usr/bin/less`) |
| Outils de build | venv temporaire `/tmp/opencode/sx-build-venv` (`build` 1.6.1, `setuptools` 68.1.2, `wheel`) |
| pipx avant mission | absent |
| PATH avant/après | inchangé ; contenait déjà `/home/anonymous/.local/bin` |
| `~/.netlab` réel | 128 Mo de données utilisateur préexistantes ; snapshot avant/après identique (`REAL_NETLAB_UNCHANGED=yes`), aucune donnée réelle modifiée |

## 2. Installation de pipx au niveau utilisateur (sans root/sudo)

- pipx 1.22.0 et ses dépendances (`argcomplete`, `filelock`, `packaging`, `platformdirs`, `userpath`, `click`) ont été installés dans un venv utilisateur dédié : `/home/anonymous/.local/share/pipx-venv`.
- Lien créé dans un répertoire déjà présent dans `PATH` : `/home/anonymous/.local/bin/pipx` → `/home/anonymous/.local/share/pipx-venv/bin/pipx`.
- **Aucune modification de `PATH`** n'a été nécessaire ; aucune écriture root/sudo, aucun mot de passe stocké.
- `command -v pipx` → `/home/anonymous/.local/bin/pipx` ; `pipx --version` → `1.22.0` (rc 0).
- Le venv partagé pipx a été mis à jour hors ligne vers pip 26.3.1 depuis le wheelhouse local (pipx l'exigeait).
- **Avertissement pipx :** un `sentinel` préexistant était déjà dans le PATH à `/home/anonymous/.venvs/yt-dlp/bin/sentinel` (installation éditable préexistante). Pipx a créé `/home/anonymous/.local/bin/sentinel` (symlink vers le venv pipx) mais le PATH place le venv yt-dlp avant `~/.local/bin` ; `sentinel --help` fonctionne dans les deux cas (rc 0). `sentinelx-netlab` n'était pas présent avant et se résout bien vers `/home/anonymous/.local/bin/sentinelx-netlab` → `/home/anonymous/.local/share/pipx/venvs/sentinelx/bin/sentinelx-netlab`.

## 3. Construction du wheel final

```text
cd /tmp/opencode/netlab-v1-packaging-interactive-cli-01
rm -rf dist build *.egg-info
/tmp/opencode/sx-build-venv/bin/python -m build --wheel --no-isolation
```

- Code de sortie : **0** — `Successfully built sentinelx-0.1.0-py3-none-any.whl`.
- Contenu vérifié par `unzip -l` (rc 0) : `cli.py`, `netlab_command.py`, `netlab_interactive.py`, `knowledge/config.yaml`, `sentinelx-0.1.0.dist-info/entry_points.txt` (`sentinel = sentinel.command:main`, `sentinelx-netlab = netlab_command:main`), pas de `config.yaml` racine.
- `METADATA` : `Version: 0.1.0`, `Typer<0.30,>=0.12`, `Provides-Extra: dev`, `pytest>=8.0; extra == "dev"`.
- Preuves : `/tmp/opencode/v1-evidence-pre/final-build.out`, `final-wheel-list.txt`, `final-wheel.sha256`.

## 4. Installation réelle du wheel final via pipx

Première tentative avec le backend uv de pipx : échec réseau DNS transitoire (`Failed to download pygments==2.21.1`, rc 1). Un wheelhouse local complet a été préparé par `pip download`, puis l'installation a été rejouée hors ligne avec le backend pip :

```text
pipx install --backend pip --skip-maintenance --pip-args "--no-index --find-links /tmp/opencode/wheelhouse" \
  /tmp/opencode/netlab-v1-packaging-interactive-cli-01/dist/sentinelx-0.1.0-py3-none-any.whl
```

- Code de sortie : **0**.
- Sortie : `installed package sentinelx 0.1.0, installed using Python 3.12.3`, applications `sentinel` et `sentinelx-netlab`.
- Venv pipx : `/home/anonymous/.local/share/pipx/venvs/sentinelx` (Python 3.12.3).
- `pipx list` : `package sentinelx 0.1.0, installed using Python 3.12.3`.
- `python -m pip show pytest` dans le venv pipx : `Package(s) not found: pytest` (code 1 attendu ; les extras dev ne sont pas installés).
- Preuves : `/tmp/opencode/v1-evidence-pre/pipx-install-wheel-3.out`, `pipx-install.out`, `wheelhouse-download.out`.

## 5. Validation du binaire installé hors dépôt

Toutes les commandes ci-dessous ont été exécutées depuis `/tmp` (hors dépôt) avec des `HOME` isolés sous `/tmp/opencode/v1-evidence-install/`.

| Vérification | Commande / preuve | Code de sortie |
|---|---|---|
| Résolution PATH | `command -v sentinelx-netlab` → `/home/anonymous/.local/bin/sentinelx-netlab` ; `readlink -f` → `/home/anonymous/.local/share/pipx/venvs/sentinelx/bin/sentinelx-netlab` | 0 |
| `--version` | `sentinelx-netlab --version` → `NetLab version 0.1.0` (`v1-evidence-install/version.out`) | 0 |
| `--help` | `sentinelx-netlab --help` → `Usage: sentinelx-netlab [OPTIONS] COMMAND [ARGS]...` (`help.out`) | 0 |
| `doctor` | `sentinelx-netlab doctor` → tableau `NetLab environment check`, python 3.12.3, nmap 7.94 (binaire `7.94SVN`), `.netlab` absent signalé sans création (`doctor.out`) | 0 |
| Import module | `venv/bin/python -c "import netlab_interactive"` depuis `/tmp` | 0 |
| Ressource packagée | `importlib.resources.files("knowledge").joinpath("config.yaml").read_text(encoding="utf-8")` → longueur 884 (`resources.out`) | 0 |
| Config utilisateur | `sentinelx-netlab config set lab.scope 192.168.1.0/24` → `Config updated: lab.scope = 192.168.1.0/24` ; `$HOME/.netlab/lab_config.yaml` mode `0600` ; `config show` relit `192.168.1.0/24` (`config-set.out`, `config-show.out`) | 0 |
| Absence de config utilisateur dans site-packages | `find …/site-packages -name config.yaml -o -name lab_config.yaml` → seul `knowledge/config.yaml` | 0 |
| `sentinel` | `sentinel --help` (PATH) et `venv/bin/sentinel --help` → `Usage: sentinel [OPTIONS] COMMAND [ARGS]...` (`sentinel-path-help.out`, `sentinel-pipx-help.out`) | 0 |
| Version source | `/usr/bin/python3 cli.py --version` (sans egg-info) → `NetLab version 0.1.0-dev` ; bannière source → `v0.1.0-dev` | 0 |
| Rétrocompatibilité source | `python3 cli.py --help` → `Usage: netlab [OPTIONS] COMMAND [ARGS]...` | 0 |

### Validation TTY installée (PTY réel, hors dépôt)

Script `/tmp/opencode/install_pty_validate.py`, preuves `/tmp/opencode/v1-evidence-install/pty-summary.json` et `*.txt` :

| Scénario | Résultat observé | Code |
|---|---|---|
| REPL installé : bannière + prompt + `help` + `config show` + `doctor` + `exit` | rc 0 ; `SentinelX NetLab  v0.1.0` ; prompt rouge `sentinel\x1b[31mX\x1b[0m >` ; `Usage: netlab` ; `No configuration found.` ; `NetLab environment check` ; historique mode `0600` contenant `help/config show/doctor/exit` | 0 |
| `NO_COLOR=1` installé | aucun octet ANSI, prompt `sentinelX > `, bannière `v0.1.0` | 0 |
| Complétion `doc<Tab>` | `doctor` | 0 |
| Complétion `findings l<Tab>` | `findings list` | 0 |
| Complétion `netlab sentinel whitelist add-h<Tab>` | `add-host` | 0 |
| Pager `findings list` (8×100, base copiée) | écran alternatif `\x1b[?1049h`, `Security Findings`, `q` retour prompt | 0 |
| Comparaison direct vs REPL `doctor` installé | `INSTALLED_A8_DOCTOR_MATCH True`, 4017 caractères, rc 0/0 (`/tmp/opencode/v1-evidence-pre/a8_b7_robust.out`) | 0 |

## 6. Désinstallation et préservation des données (A10)

Test isolé pour ne pas perturber l'installation réelle finale :

- `PIPX_HOME=/tmp/opencode/pipx-uninstall-test`, `PIPX_BIN_DIR=/tmp/opencode/pipx-uninstall-bin`, HOME=`/tmp/opencode/pipx-uninstall-home`, données factices `.netlab/marker.txt` et `.netlab/sessions/test.txt`.
- Installation hors ligne puis `pipx uninstall sentinelx` → code **0**, `uninstalled sentinelx!`.
- Fichiers `.netlab` factices intacts après désinstallation.
- Snapshot du vrai `~/.netlab` (128 Mo) avant/après toutes les opérations : `diff` vide → `REAL_NETLAB_UNCHANGED=yes`.

## 7. Vérifications complémentaires

| Vérification | Résultat | Code |
|---|---|---|
| Venv propre hors dépôt `/tmp/opencode/sx-final-venv` : installation hors ligne du wheel final + wheelhouse | `Successfully installed … sentinelx-0.1.0` ; `--version` = `0.1.0` ; `--help` OK ; import OK ; ressource 884 ; config set/show OK ; `sentinel --help` OK ; pytest absent | 0 (rc 1 attendu pour `pip show pytest`) |
| Hygiène Git | branche `feature/netlab-v1-packaging-interactive-cli-01`, exactement 2 commits au-dessus de `9b2f9e9`, poussés sans force ; `git status` du worktree ne montre que les livrables non suivis `.sxag/`, handoffs et rapports | 0 |
| Workspace principal `/home/anonymous/sentinelX` | six modifications locales préexistantes et fichiers non suivis préservés ; aucune modification ajoutée par ce lot | — |

## 8. Réserves / critères non exécutés

1. **A9 :** installation `pipx install . --python python3.11` sur Ubuntu 22.04 **NOT RUN** — hôte Linux Mint 22.1 (Ubuntu 24.04) avec Python 3.12.3 uniquement. L'installation réelle et la validation ont été faites avec Python 3.12.3.
2. **A12 :** installation hors ligne Python 3.11 **NOT RUN** — équivalent Python 3.12 hors ligne validé avec wheelhouse local (venv propre et pipx).
3. **B22 / B35 :** tests `sudo`/UID 0 **NOT RUN** — pas de sudo/root autorisé ; preuves unitaires seulement.
4. **B36 :** Ctrl+C pendant un vrai `netlab scan` avec `pgrep nmap` vide **NOT RUN** — aucune cible lab autorisée utilisée ; preuves unitaires de gestion d'interruption seulement.
5. **B37 / A15 :** 533 tests ciblés + 49 tests interactifs + 77 tests de fiabilité passent ; la base `9b2f9e9` présente déjà 2 échecs dans `tests/test_device_fingerprint.py` avec Rich 15.0.0 (reproduits hors modifications). Une tentative de suite élargie avec `--ignore=tests/test_device_fingerprint.py` sous timeout 540 s a été interrompue par le timeout à 45 % (`SUITE_TIMEOUT_RC=124`). La suite complète n'est pas déclarée PASS.
6. Le wheel final et les trois rapports `agent-exchange/` restent des artefacts non suivis dans le worktree ; seuls les deux commits exacts demandés ont été poussés.
