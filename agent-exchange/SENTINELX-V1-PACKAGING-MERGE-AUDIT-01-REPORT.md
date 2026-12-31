# SENTINELX-V1-PACKAGING-MERGE-AUDIT-01 — Rapport d'audit technique post-intégration

**Rôle :** reviewer indépendant
**Date :** 2026-12-31
**Branche de publication :** `review/packaging-merge-audit-01`
**Périmètre :** audit en lecture seule de l'intégration de Packaging / Interactive CLI dans `a4-arena` (merge `5ee0c53`). Aucun changement de code, aucun changement de test, aucun correctif, aucun commit sur `a4-arena`, `main` ou `a4.arena`.

---

## 0. Synthèse et verdict

**Verdict : `PASS WITH RESERVATIONS`**

- Aucune perte fonctionnelle identifiée dans l'intégration. Les trois conflits ont été résolus en conservant `a4-arena` (HEAD) sans supprimer de contenu fonctionnel de la branche source.
- Constat majeur (documentaire, non fonctionnel) : le rapport d'intégration (§4) décrit le diff `3cfde57..5ee0c53` comme « 18 fichiers, +2553/−45 ». En réalité, **`git diff 3cfde57 5ee0c53` est vide** : l'arbre de `5ee0c53` est **identique octet pour octet** à celui de `3cfde57` (`tree 506277b6dc580b9f855394dd79f3ce780b0d299c`). Le chiffre « 18 fichiers, +2553/−45 » correspond en fait à `git diff 9b2f9e9 18abefc` (effet net de la branche source depuis le merge-base).
- Les changements Packaging / Interactive CLI étaient **déjà présents dans `a4-arena`** avant `5ee0c53`, via les commits équivalents `52f6aa6` (packaging), `2603ad8` (Interactive CLI) et les commits documentaires `6ed34ab`, `e9cd7ee`, `6bc120b`. Le merge `5ee0c53` ajoute donc la lignée Git de la branche source mais **ne modifie aucun contenu** (merge neutre en contenu, parents `3cfde57` et `18abefc`).
- Validations exécutées sur un worktree isolé au HEAD distant vérifié `c7258f5` : **489 tests ciblés PASS, 0 échec**, wheel construit et installé dans un venv propre, entry points, TTY et non-TTY vérifiés en conditions réelles.
- Réserves : inexactitude du rapport d'intégration à corriger (mission documentaire distincte) ; deux suites supplémentaires hors périmètre ciblé ont expiré en timeout ; comportement root/sudo (UID 0), Ubuntu 22.04/Python 3.11, suite complète et désinstallation pipx non vérifiés.

---

## 1. Préflight Git

Commandes exécutées dans le workspace principal (`/home/anonymous/sentinelX`), le 2026-12-31 :

- `git fetch --all --prune` : OK.
- État du workspace principal : branche `a4-arena`, HEAD local `5ee0c53` (2 commits de retard sur `origin/a4-arena` après le fetch — `origin/a4-arena` est à `c7258f5`).
- **7 fichiers suivis modifiés locaux préservés** : `core/database.py`, `core/storage_paths.py`, `docs/IMPLEMENTATION-TRACKING.md`, `docs/MASTER-REFERENCE.md`, `sentinel/baseline.py`, `sentinel/sentinel_manager.py`, `tests/test_sentinel_netid.py`.
- SHA-256 du diff local des 7 fichiers : `cee8334dfce47fc695bdc59570a06ae7fc02668671929940ca2990dd7f818400` — identique avant et après l'audit (seul ajout : les checkpoints Shared Memory non suivis de cette mission).
- Aucun `reset --hard`, `git clean`, `stash`, rebase, merge ou force push.
- Worktree isolé créé pour l'audit : `/tmp/sx-packaging-merge-audit/wt`, HEAD détaché sur `origin/a4-arena` (`c7258f5`), arbre propre. La branche de publication `review/packaging-merge-audit-01` a été créée dans ce worktree uniquement.

---

## 2. Historique et merge-base vérifiés

| Référence | SHA vérifié | Statut |
|---|---|---|
| Base `a4-arena` avant intégration | `3cfde57efc2c190ede6c76eade9a8ad8bc004a28` | Confirmé |
| Branche source `feature/netlab-v1-packaging-interactive-cli-01` | `18abefc0a06936cfc8df4a1086e50e1d6247183a` | Inchangé après fetch |
| Merge-base (`3cfde57` vs `18abefc`) | `9b2f9e9bd32609cf4a7d3d2051cc3606f78c4189` | Confirmé |
| Commit d'intégration `5ee0c53` | Parents : `3cfde57` + `18abefc` | Confirmé |
| `origin/a4-arena` après fetch | `c7258f52c7018255d18f3e3d79f3ee7bc414ec5a` | 3 commits après `5ee0c53` |

Vérifications d'ascendance (`git merge-base --is-ancestor ... origin/a4-arena`) :

- `5ee0c53` : **ANCESTOR** — présent dans l'ascendance de `origin/a4-arena`.
- `3cfde57`, `9b2f9e9`, `734040f`, `2ea5d76`, `18abefc` : **ANCESTOR** — les commits fonctionnels Packaging (`734040f`) et Interactive CLI (`2ea5d76`) sont bien intégrés dans l'ascendance.
- `52f6aa6`, `2603ad8`, `eb91cff`, `feb888b` (correctif Auto Scan scoring/CVE) : **ANCESTOR**.

Commit `5ee0c53` : `merge(feature): integrate V1 packaging and interactive CLI (734040f, 2ea5d76) into a4-arena HEAD 3cfde57`. `git show --stat` de ce merge commit est vide (aucun changement d'arbre).

### 2.1 Commits postérieurs au merge

`git log --stat 5ee0c53..origin/a4-arena` :

- `d52c99f` — `docs(v1): integrate operational validation report` (`docs/IMPLEMENTATION-TRACKING.md`, `docs/MASTER-REFERENCE.md`, rapport `agent-exchange/SENTINELX-V1-OPERATIONAL-VALIDATION-01-REPORT.md`).
- `03cf6db` — `docs(v1): add documentation integration report for operational validation` (1 rapport).
- `c7258f5` — `docs(v1): finalize integration report with final HEAD` (1 rapport).

Contrôle : `git diff --stat 5ee0c53 origin/a4-arena -- ':!docs/*' ':!agent-exchange/*' ':!*.md'` est **vide**. Les modifications postérieures n'ont pas modifié le code audité.

### 2.2 Lignées Packaging déjà présentes dans `a4-arena`

L'historique montre que la même livraison avait déjà été appliquée sur `a4-arena` le 2026-12-27 :

- `52f6aa6` — `feat(packaging): add installable sentinelx-netlab package`
- `2603ad8` — `feat(cli): add professional interactive netlab shell`
- `6ed34ab`, `e9cd7ee`, `6bc120b` — rapports d'implémentation / validation
- `eb91cff` — `fix(terminal): restore termios state after interactive and external operations` (2026-12-30)

Tous sont ancêtres de `3cfde57`. Les fichiers fonctionnels portent les **mêmes contenus** que la branche source (voir §4), aux évolutions `a4-arena` ultérieures près.

---

## 3. Lot A — Audit des trois conflits

### A1. `README.md` — `INTENTIONALLY RETAINED FROM BASE` (aucune perte)

- Résolution : version `a4-arena` (HEAD) conservée.
- Comparaison `5ee0c53` vs `18abefc` : le diff va de la version intégrée vers la source avec **2 lignes modifiées et 74 lignes supprimées** — c'est-à-dire que la version intégrée **contient tout le contenu de la version source**, plus 74 lignes supplémentaires propres à `a4-arena` (groupes `netlab update check|fetch|apply` / `schedule`, documentation `docs/REPOSITORY-UPDATE-CHECKER.md`, `netlab tools show|set-path`, résolution `enum4linux-ng`).
- La seule divergence textuelle est la ligne `netlab doctor` : la version `a4-arena` est plus précise (affiche source et chemin effectif d'`enum4linux-ng`) et ne supprime pas d'information fonctionnelle de la source.
- Vérifié dans le README intégré (`origin/a4-arena`) :
  - installation (prérequis Python 3.11+, `pipx`, `nmap` ; construction wheel et installation `pipx install ./dist/sentinelx-*.whl` ; mise à jour locale ; installation hors ligne ; désinstallation `pipx uninstall sentinelx` sans perte de `~/.netlab/` ; développement `pip install -e ".[dev]"` et `pytest`) : **présente** ;
  - commandes et exemples Packaging (`sentinelx-netlab`, entry point `sentinel`, `python3 cli.py`, `knowledge/config.yaml` comme ressource packagée, configuration utilisateur `~/.netlab/lab_config.yaml`, historique CLI dans `~/.netlab/`) : **présents** ;
  - mode interactif : bannière en lecture seule, prompt `sentinelX > `, `help`, `help <commande>`, `netlab <commande>` ou commande nue, `exit`/`quit`/Ctrl+D, Ctrl+C, complétions Tab dérivées de l'application Typer, historique `~/.netlab/cli_history` (0600, 500 entrées, filtré, jamais créé sous root), pager `less -R` (`LESSSECURE=1`, sans shell, liste blanche), `NO_COLOR`/`TERM=dumb` : **cohérents avec le code**.
- Conclusion : aucune documentation fonctionnelle importante de la branche source n'a disparu. Les suppressions apparentes sont des ajouts `a4-arena` absents de la source.

### A2. `netlab_command.py` — `PRESERVED` + `INTENTIONALLY RETAINED FROM BASE`

- Diff `5ee0c53` vs `18abefc` : **unique différence**, l'enveloppe `with terminal_state_guard():` autour du routage (présente dans `a4-arena`, absente de la source). Tout le reste est identique.
- Contenu intégré vérifié :
  - `_is_interactive_terminal()` = `sys.stdin.isatty() and sys.stdout.isatty()` (TTY complet exigé) ;
  - routage pur, sans logique métier : `sys.argv <= 1` et TTY complet → import différé de `netlab_interactive.run_interactive()` ; sinon import différé de `cli.app` et exécution directe (avec ou sans arguments) ;
  - `terminal_state_guard()` importé depuis `core.terminal_state` et appliqué autour de tout le routage, y compris l'appel REPL et l'appel CLI direct.
- Comportement observé sur le binaire installé (venv propre, `HOME` temporaire) :
  - `sentinelx-netlab config set ...` / `config show`, `--help`, `--version` → routage direct, code de sortie attendu ;
  - sans argument et stdin/stdout non TTY (pipe, `/dev/null`) → aide Typer complète, code de sortie 2, aucun démarrage de REPL, aucun blocage ;
  - sans argument sur PTY complet → REPL.
- Gestion des commandes inconnues : vérifiée en PTY réel, `nosuchcmd` produit le message Typer « No such command 'nosuchcmd'. » puis rend la main au prompt `sentinelX >`.
- Gestion des erreurs : dans `netlab_interactive._dispatch`, `SystemExit`, `ScanInterrupted`, `KeyboardInterrupt` et `Exception` sont interceptés ; une exception inattendue n'affiche que `type(exc).__name__` (jamais `str(exc)`).
- **Conclusion : la résolution du conflit n'a supprimé aucun changement de la branche source nécessaire à Packaging. `terminal_state_guard()` est correctement utilisé (vérifié par lecture et par tests).**

### A3. `netlab_interactive.py` — `PRESERVED` + `INTENTIONALLY RETAINED FROM BASE`

- Diff `5ee0c53` vs `18abefc` : **unique différence**, l'enveloppe `with terminal_state_guard():` autour de l'appel `_dispatch_with_pager` / `_dispatch_direct` dans `_dispatch` (présente dans `a4-arena`, absente de la source). Tout le reste du module (708 lignes) est identique.
- Inspection du module intégré :
  - boucle interactive `run_interactive()` : `input(_prompt())`, `EOFError` → sortie propre, `KeyboardInterrupt` à l'invite → nouvelle ligne et continuation, `finally: _save_history()` ;
  - prompt : `sentinelX > ` avec `X` en rouge ANSI via marqueurs readline ; repli `_PROMPT_NOCOLOR = "sentinelX > "` si `NO_COLOR` présent, `TERM` vide/`dumb` ou stdout non TTY ;
  - entrées : `shlex.split`, préfixe `netlab` optionnel, lignes vides ignorées, syntaxe invalide → message, `exit`/`quit`, `help [commande]` délégué à Typer, `help` seul → `--help` ;
  - historique : chemin `storage_paths.cli_history_path()` (`~/.netlab/cli_history`), refus si UID effectif 0, inspection symlink/type/propriétaire avant lecture et avant remplacement, création privée `0o600` (`O_NOFOLLOW|O_EXCL`), écriture atomique temporaire + `fsync` + `os.replace`, plafond 500 en mémoire et à l'écriture, `set_auto_history(False)` et filtre des options sensibles (`--password`, `--passwd`, `--passphrase`, `--secret`, `--token`, `--api-key`, `--community`), convention ligne commençant par un espace, lecture UTF-8 `surrogateescape` ;
  - complétion : table construite depuis `typer.main.get_command(cli.app)` (commandes, sous-commandes et options réelles), préfixe `netlab` normalisé, pseudo-commandes `netlab`/`help`/`exit`/`quit`, `tab: complete`, délimiteurs espace/tab seulement ;
  - interruption Ctrl+C : `KeyboardInterrupt` absorbé, retour au prompt ; le REPL ne contient aucune logique de terminaison de processus (déléguée à `core/process_control.py`) ; `terminal_state_guard()` autour de chaque dispatch restaure termios après opération interactive ou externe ;
  - fermeture propre : `exit`/`quit`/EOF, sauvegarde d'historique, code de sortie 0 observé ;
  - longues sorties : liste blanche de commandes lecture seule (`findings list/show/explain`, `sentinel findings list/show`, `sentinel notifications list`, `sentinel whitelist list`, `sentinel status`, `config show`), TTY complet requis, `less -R` en argv sans shell avec `LESSSECURE=1`, affichage direct si sortie ≤ hauteur du terminal ou `less` absent, aucune utilisation de `Console.pager()` ;
  - stdin/stdout non TTY : le REPL n'est jamais lancé (`netlab_command.py`), et le pager est désactivé hors TTY complet ;
  - zéro `print()` dans le module (tout passe par `core.logger.display()` / `console_scope`).
- Vérifié en conditions réelles sur le binaire installé (PTY via `pty.openpty`) :
  - bannière « SentinelX NetLab v0.1.0 », `Session type : INTERACTIVE`, plateforme, privilèges, Nmap, scope, `Storage Mode : PERSISTENT`, `Storage Access : AVAILABLE`, `Data Directory` ;
  - prompt `sentinel\x1b[31mX\x1b[0m > ` (rouge conservé sur TTY couleur), `help` affiche l'aide Typer `Usage: netlab ...`, `config show` affiche la table, `exit` rend la main avec code 0 ;
  - `NO_COLOR=1` sur PTY : prompt `sentinelX > ` sans aucune séquence ANSI ;
  - fichier `~/.netlab/cli_history` créé avec mode `0600`, contenant les lignes saisies.
- **Conclusion : le fonctionnement réel du CLI n'a pas régressé.**

---

## 4. Lot B — Audit des autres fichiers intégrés

Comparaison `5ee0c53` vs `18abefc` et inspection de l'arbre intégré :

| Fichier | État intégré vs source | Constat |
|---|---|---|
| `core/logger.py` | **IDENTIQUE** | Ajout `console_scope()` présent (utilisé par le pager du REPL) |
| `core/risk_scorer.py` | **IDENTIQUE** | Lecture de `knowledge/config.yaml` via `importlib.resources.files("knowledge").joinpath("config.yaml")` ; aucun `Path(__file__)` ; `_CONFIG` chargé avec les clés `base_severity`, `confidence_factor`, `exposure_factor` (vérifié à l'import depuis le venv installé) ; formule, coefficients, seuil de confiance `>= 0.7`, exclusion `INVENTORY_MODULES` (`device_fingerprint`) inchangés |
| `core/storage_paths.py` | **IDENTIQUE** | `LAB_CONFIG_FILE_NAME = "lab_config.yaml"`, `CLI_HISTORY_FILE_NAME = "cli_history"`, `lab_config_path()` et `cli_history_path()` résolues à l'appel sous `netlab_home()`, sans création ni écriture ; refus root existant conservé |
| `knowledge/config.yaml` | **IDENTIQUE** | Renommage `config.yaml` → `knowledge/config.yaml` effectif des deux côtés ; aucun `config.yaml` nu dans l'arbre ni dans le wheel ; seules références restantes : `knowledge/config.yaml` (ressource) et `lab_config.yaml` (config utilisateur) |
| `pyproject.toml` | **IDENTIQUE** | `name = sentinelx`, `version = 0.1.0`, `requires-python >= 3.11`, `py-modules = [cli, netlab_command, netlab_interactive]`, `scripts` (`sentinel`, `sentinelx-netlab`), `package-data` (`knowledge/*.json`, `config.yaml`, templates et assets de rapports), `dev = [pytest>=8.0]` |
| `requirements.txt` | **IDENTIQUE** | Aucun `pytest` en dépendance runtime ; bornes de versions identiques (dont `smbprotocol==1.17.0` épinglé avec commentaire) |
| `sentinel/sentinel_manager.py` | **IDENTIQUE** | `_load_interval()` lit `knowledge/config.yaml` via `importlib.resources`, repli `_DEFAULT_INTERVAL` conservé |
| `tests/test_packaging.py` | **IDENTIQUE** | 9 tests |
| `tests/test_netlab_interactive.py` | **IDENTIQUE** | 49 tests |
| `cli.py` | Différent (base `a4-arena` plus récente) | La version intégrée contient les changements Packaging : `VERSION` via `importlib.metadata.version("sentinelx")` avec repli `"0.1.0-dev"` ; `config_set` intercepte les refus `RootOperationRefused`/`StoragePermissionError`/`StoragePathError` ; `_read_config()` lit `storage_paths.lab_config_path()` (`~/.netlab/lab_config.yaml`) avec inspection symlink/type/propriétaire ; `_write_config()` refuse root, crée/inspecte le répertoire et la cible via `storage_paths`, écriture atomique `mkstemp` + `fsync` + `os.replace`, jamais dans `site-packages`. Elle contient en plus les évolutions `a4-arena` postérieures : `auto_scan` (outcomes `EMPTY`/`CANCELLED`, preuve D-8 `_persist_scan_run_detail`), `tools show/set-path`, `update check|fetch|apply|schedule`, etc. Aucun hunk Packaging de la source n'est absent de la version intégrée |
| `tests/test_cli_help.py` | Différent (base plus récente) | La version intégrée contient les paramétrisations Packaging plus la branche `auto_scan` déjà présente sur `a4-arena` ; 66 tests passent |
| Rapports `agent-exchange/` | Présents des deux côtés | Les 4 rapports de la source sont présents dans `a4-arena` (via `6ed34ab`, `e9cd7ee`, `6bc120b`) ; `a4-arena` contient en plus le rapport d'intégration `SENTINELX-V1-PACKAGING-INTERACTIVE-CLI-A4-ARENA-INTEGRATION-01-REPORT.md` |

Contrôles transverses :

- **Aucun fichier présent dans l'arbre source `18abefc` n'est absent de l'arbre intégré `5ee0c53`** (`comm -23` sur les deux listes de fichiers = 0).
- `git diff --check` propre ; aucun marqueur de conflit résiduel dans `README.md`, `netlab_command.py`, `netlab_interactive.py`.
- **Divergence installé / dépôt** : les fichiers du wheel installé dans le venv propre sont **identiques par SHA-256** au worktree `origin/a4-arena` pour `cli.py`, `netlab_command.py`, `netlab_interactive.py`, `core/logger.py`, `core/risk_scorer.py`, `core/storage_paths.py`, `sentinel/sentinel_manager.py`, `knowledge/config.yaml`.
- **Compatibilité `importlib.resources`** : vérifiée dans le venv installé (`importlib.resources.files("knowledge").joinpath("config.yaml")` retourne le contenu attendu ; `core.risk_scorer._CONFIG` chargé depuis la ressource empaquetée).
- **Localisation des fichiers de configuration / chemins utilisateur** : configuration utilisateur et historique dans `~/.netlab/` ; aucune écriture dans `site-packages` ; refus root `require_persistent_operation` conservé pour l'écriture de configuration et le refus root de l'historique.
- **Correctifs Auto Scan et CVE** : `feb888b` (`fix(scoring): rebuild auto_scan score after -sV and keep unknown CVE applicability POSSIBLE`) est ancêtre de `origin/a4-arena` ; les tests ciblés correspondants passent (§5).
- **Règle « ZERO calcul risk_score hors `core/risk_scorer.py` »** : aucun nouveau site de calcul introduit par l'intégration ; `core/risk_scorer.py` inchangé.

---

## 5. Lot C — Validation technique indépendante (worktree isolé, HEAD `c7258f5`)

Environnement : Python 3.12.3, pytest 9.1.1, typer 0.29.5, rich 15.0.0 (venv propre pour le wheel). Les tests ciblés ont été exécutés depuis le worktree isolé (`/tmp/sx-packaging-merge-audit/wt`, détaché sur `origin/a4-arena` = `c7258f5`, arbre propre) avec `PYTHONPATH` pointant sur ce worktree. Aucun test n'a été modifié.

### 5.1 Tests réellement exécutés

| Suite | Commande | Résultat |
|---|---|---|
| Packaging | `pytest tests/test_packaging.py -q` | **9 passed** |
| Interactive CLI | `pytest tests/test_netlab_interactive.py -q` | **49 passed** |
| Terminal state (REPL + cœur) | `pytest tests/test_repl_terminal_state.py tests/test_terminal_state.py -q` | **16 passed** (10 + 6) |
| Risk scorer | `pytest tests/test_risk_scorer.py -q` | **47 passed** |
| Storage paths | `pytest tests/test_storage_paths.py -q` | **25 passed** |
| Auto Scan post-enrichment scoring | `pytest tests/test_auto_scan_post_enrichment_scoring.py -q` | **13 passed** |
| CVE DB phase 2B | `pytest tests/test_cve_db_phase2b.py -q` | **66 passed** |
| CVE DB quality | `pytest tests/test_cve_db_quality.py -q` | **37 passed** |
| CLI help / exemples documentés | `pytest tests/test_cli_help.py -q` | **66 passed** |
| Service detection | `pytest tests/test_service_detection.py -q` | **109 passed** |
| Scan outcomes | `pytest tests/test_scan_outcomes.py -q` | **38 passed** |
| Scan run details | `pytest tests/test_scan_run_details.py -q` | **14 passed** |
| **Total ciblé exécuté** | | **489 passed, 0 failed** |

Remarque : `test_cli_help.py` passe intégralement (66/66) dans cet environnement avec typer 0.29.5, contrairement aux 3 échecs préexistants mentionnés dans le rapport d'intégration (leur cause n'a pas été investiguée ; ce n'est pas un échec de l'intégration).

### 5.2 Suites supplémentaires — non comptabilisées

| Suite | Résultat | Constat |
|---|---|---|
| `tests/test_cli_coherence.py` | **Timeout** (100 s) ; ~38 tests passés avant arrêt, aucun échec | Blocage sur `test_explicit_os_environment_failure_keeps_hosts[error0]` ; hors périmètre ciblé, cause non investiguée |
| `tests/test_sentinel_baseline_reliability.py` | **Timeout** (200 s) ; 73 tests passés avant arrêt, aucun échec | Blocage sur un test de la classe `TestB6ActiveAndHistory`/`TestKnownHostsIdentity` ; hors périmètre ciblé, cause non investiguée |

Ces deux suites ne sont pas comptées comme PASS ni comme FAIL ; elles ne couvrent pas directement Packaging / Interactive CLI / terminal state.

### 5.3 Packaging — résultats réels

- Construction du wheel depuis le worktree `origin/a4-arena` : `python3 -m pip wheel --no-deps --no-build-isolation -w /tmp/sx-packaging-merge-audit/dist .`
  - `sentinelx-0.1.0-py3-none-any.whl`, **2 360 238 octets**, SHA-256 `b33346a815647767e0ea06cb875685a27666ec771fb4b4000064449b35206ca1`.
- Contenu du wheel (78 entrées, vérifié par inspection de l'archive) :
  - `netlab_command.py`, `netlab_interactive.py`, `knowledge/config.yaml`, templates et assets de rapports : **présents** ;
  - `entry_points.txt` : `sentinel = sentinel.command:main`, `sentinelx-netlab = netlab_command:main` ;
  - `Requires-Dist` : dépendances runtime uniquement, `pytest>=8.0` marqué `extra == 'dev'` ;
  - aucun `config.yaml` nu à la racine du wheel.
- Installation dans un **environnement virtuel propre** (`python3 -m venv /tmp/sx-packaging-merge-audit/venv`, puis `pip install sentinelx-0.1.0-py3-none-any.whl`) : succès, toutes les dépendances résolues (sentinelx 0.1.0, typer 0.29.5, rich 15.0.0, scapy 2.8.0, smbprotocol 1.17.0, etc.).
- Entry points installés : `venv/bin/sentinelx-netlab` et `venv/bin/sentinel` présents et exécutables.
- `sentinelx-netlab --version` → `NetLab version 0.1.0`, code de sortie 0.
- `sentinelx-netlab --help` → aide complète (75 lignes), code de sortie 0.
- `sentinel --help` → aide inchangée, code de sortie 0.
- Non-TTY (déjà décrit) : sans argument avec stdin pipe ou `/dev/null` → aide complète (74 lignes), code de sortie 2, aucun REPL, aucun blocage. Avec arguments (`config set`, `config show`, `--version`, `--help`) → exécution directe.
- TTY réel (PTY) : bannière, prompt `sentinelX > ` couleur et `NO_COLOR` sans ANSI, `help`, `config show`, commande inconnue (erreur Typer + retour prompt), `exit` code 0, historique `~/.netlab/cli_history` en mode `0600`.
- `HOME` temporaire utilisé pour toutes les vérifications d'écriture ; `~/.netlab/lab_config.yaml` créé en mode `600` ; aucune écriture dans `site-packages`.
- Divergence installé / dépôt : aucune (hashes identiques, voir §4).

### 5.4 Contrôles par inspection uniquement (non exécutés)

- Comportement sous root / sudo (UID 0) : bannière `VOLATILE/RESTRICTED`, refus d'historique, refus des opérations persistantes — **non exécuté** (sudo interactif requis, mot de passe non scripvable) ; vérifié par lecture du code seulement.
- Ubuntu 22.04 / Python 3.11 : **non exécuté** (Python 3.12.3 disponible uniquement).
- Désinstallation pipx sans perte de `~/.netlab/` : **non exécutée**.
- Suite complète du dépôt : **non exécutée** (timeout constaté sur deux suites supplémentaires, voir §5.2).

---

## 6. Analyse des pertes éventuelles (classification)

| Changement de la branche source | Classification | Justification |
|---|---|---|
| `README.md` : documentation installation, Packaging, Interactive CLI | `PRESERVED` | Tout le contenu source est présent dans la version intégrée (diff intégré→source = suppressions uniquement) |
| `README.md` : ligne `doctor` et sections `update`/`tools`/`enum4linux-ng` | `INTENTIONALLY RETAINED FROM BASE` | Documentation `a4-arena` plus complète, conservée à juste titre |
| `netlab_command.py` : routage REPL/CLI, TTY complet, import différé | `PRESERVED` | Identique à la source hors ajout `terminal_state_guard` |
| `netlab_command.py` : enveloppe `terminal_state_guard()` | `INTENTIONALLY RETAINED FROM BASE` | Correctif terminal `a4-arena` (`eb91cff`), nécessaire et correct |
| `netlab_interactive.py` : REPL complet (boucle, prompt, historique, complétion, pager, interruptions, EOF, non-TTY) | `PRESERVED` | Identique à la source hors ajout `terminal_state_guard` |
| `netlab_interactive.py` : enveloppe `terminal_state_guard()` dans `_dispatch` | `INTENTIONALLY RETAINED FROM BASE` | Correctif terminal `a4-arena`, nécessaire et correct |
| `cli.py` : version via `importlib.metadata`, `_read_config`/`_write_config` dans `~/.netlab/lab_config.yaml`, refus root, écriture atomique | `PRESERVED` | Hunds présents dans la version intégrée ; version intégrée plus récente par ailleurs |
| `cli.py` : correctifs `a4-arena` postérieurs (Auto Scan `EMPTY`/`CANCELLED`, preuve D-8, `tools`, `update`) | `INTENTIONALLY RETAINED FROM BASE` | Évolutions `a4-arena` conservées, compatibles |
| `core/logger.py` (`console_scope`), `core/risk_scorer.py`, `core/storage_paths.py`, `knowledge/config.yaml`, `pyproject.toml`, `requirements.txt`, `sentinel/sentinel_manager.py`, `tests/test_packaging.py`, `tests/test_netlab_interactive.py` | `PRESERVED` | Contenu identique entre source et intégré |
| `tests/test_cli_help.py` : cas `auto_scan` supplémentaire | `INTENTIONALLY RETAINED FROM BASE` | Présent sur `a4-arena`, conservé |
| 4 rapports `agent-exchange/` de la source | `PRESERVED` | Déjà présents dans `a4-arena` (commits documentaires équivalents) |
| Diff annoncé `3cfde57..5ee0c53` = 18 fichiers, +2553/−45 | `DIVERGENCE — NEEDS OWNER REVIEW` | Affirmation inexacte du rapport d'intégration : le diff réel `3cfde57..5ee0c53` est vide ; le chiffre correspond à `9b2f9e9..18abefc`. Divergence **documentaire** : aucun impact fonctionnel, correction du rapport recommandée dans une mission distincte |
| Correctifs Auto Scan / CVE (`feb888b`) | `PRESERVED` | Ancêtre vérifié de `origin/a4-arena`, tests ciblés PASS |

**Aucun élément classé `LOST — FUNCTIONAL IMPACT`.**

---

## 7. Réserves et recommandations

1. **Corriger le rapport d'intégration** `agent-exchange/SENTINELX-V1-PACKAGING-INTERACTIVE-CLI-01-INTEGRATION-REPORT.md` (§4) : le diff `3cfde57..5ee0c53` est vide (arbre identique) ; la description « 18 fichiers, +2553/−45 » doit être rattachée à `9b2f9e9..18abefc` ou reformulée pour indiquer que les changements étaient déjà présents dans `a4-arena` (`52f6aa6`, `2603ad8`) et que `5ee0c53` est un merge neutre en contenu. Mission corrective documentaire distincte, sans modification de code.
2. **Ne pas réintégrer Packaging** : aucune action de code n'est nécessaire. Aucun défaut fonctionnel n'a été trouvé.
3. **Réserves non levées** (héritées, non requalifiées par cet audit) : comportement root/sudo (B22/B35), Ubuntu 22.04/Python 3.11 (A9/A12), désinstallation pipx, suite complète du dépôt.
4. **Tests supplémentaires** : `test_cli_coherence.py` et `test_sentinel_baseline_reliability.py` ont expiré en timeout dans cet environnement (aucun échec avant arrêt) ; à rejouer dans un environnement dédié si nécessaire. Ils ne concernent pas Packaging / Interactive CLI / terminal state.
5. **Aucune modification de code ou de test effectuée** ; les 7 modifications locales du workspace principal sont intactes (SHA-256 du diff identique `cee8334...`). Aucun commit sur `a4-arena`, `main` ou `a4.arena`.

---

## 8. Verdict

**`PASS WITH RESERVATIONS`**

- Intégration fonctionnellement complète : aucune perte de fonctionnalité de la branche source, les trois conflits ont été résolus sans régression (contenu source présent, `terminal_state_guard` conservé et actif).
- 489 tests ciblés PASS sur le worktree isolé au HEAD distant vérifié `c7258f5` (Packaging 9, Interactive CLI 49, terminal state 16, scoring/CVE/Auto Scan, CLI help, service detection, outcomes, run details).
- Wheel construit, installé en venv propre, entry points, `--help`, `--version`, configuration utilisateur, comportement TTY et non-TTY vérifiés en conditions réelles.
- Réserve principale : le rapport d'intégration décrit un diff qui n'existe pas (`3cfde57..5ee0c53` est vide) ; à corriger dans une mission documentaire distincte.
- Aucune autorisation de modifier le code ou de réintégrer Packaging n'est donnée par cette mission.
