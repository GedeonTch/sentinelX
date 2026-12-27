# SENTINELX-V1-INTERACTIVE-CLI-01 — Rapport d'implémentation (Ticket B)

- **Date :** 2026-12-27
- **Agent :** opencode-agent
- **Spécification normative :** `agent-exchange/SENTINELX-V1-DESIGN-FINAL-CORRECTIONS-01-REPORT.md` (Ticket B, B1–B45)
- **Base exacte :** `origin/a4.arena` = `9b2f9e9bd32609cf4a7d3d2051cc3606f78c4189`
- **Branche :** `feature/netlab-v1-packaging-interactive-cli-01`
- **Commit Ticket B :** `2ea5d7604336732580cc2059bd0502bcd4ed0903` — `feat(cli): add professional interactive netlab shell`
- **Commit Ticket A :** `734040f477291e01c63ae9dbe735220fc877592d`
- **Worktree :** `/tmp/opencode/netlab-v1-packaging-interactive-cli-01`

## 1. Résumé des modifications

- `netlab_command.py` : routage seul, sans vérification bloquante.
  - aucun argument + stdin et stdout TTY → `netlab_interactive.run_interactive()` ;
  - tout argument → `cli.app()` direct ;
  - aucun argument hors TTY → `cli.app()` direct (aide, sortie 2).
- `netlab_interactive.py` : REPL professionnel au-dessus de l'application Typer existante.
  - Bannière locale en lecture seule : version, plateforme, privilèges (`effective_uid()`), Nmap (`check_external_tool("nmap")`), scope (`_read_config()`), et exactement `Storage Mode` / `Storage Access` / `Data Directory` via `_resolve_storage_info()` (aucun `PROVISIONAL`).
  - Prompt `sentinelX > ` avec X rouge (`\001\033[31m\002`) si couleur autorisée ; version sans ANSI si `NO_COLOR`, `TERM=dumb`/vide ou stdout non TTY.
  - `readline` stdlib + `shlex.split` ; accepte `netlab <cmd>` et les commandes nues ; `help`, `help <cmd>`, `exit`/`quit` ; délégation `cli.app(args=args, prog_name="netlab", standalone_mode=True)`.
  - Gestion de `SystemExit`, `ScanInterrupted`, `KeyboardInterrupt` (`Commande interrompue.`), exceptions inattendues limitées au type (`type(exc).__name__`), jamais `str(exc)`.
  - Historique `~/.netlab/cli_history` : longueur 500, `set_auto_history(False)`, filtrage des lignes commençant par espace et des options sensibles sur la ligne brute, sauvegarde atomique mode `0600` (`O_NOFOLLOW`/`O_EXCL`, fichier temporaire + `os.replace`), refus root/symlink/non-fichier/propriétaire étranger, lecture protégée `(OSError, UnicodeDecodeError)`.
  - Complétion dérivée de `typer.main.get_command(cli.app)` (commandes, sous-commandes, options Click/Typer), préfixe `netlab` normalisé, `netlab <Tab>` au niveau racine, délimiteurs `" \t\n"`, binding `tab: complete`.
  - Pager : ajout uniquement de `console_scope(new_console)` dans `core/logger.py` (restauration en `finally`) ; liste blanche `findings list/show/explain`, `sentinel findings list/show`, `sentinel notifications list`, `sentinel whitelist list`, `sentinel status`, `config show` ; TTY complet + `less` présent + sortie > hauteur terminal ; capture via `Console(...)` sous `console_scope`, `subprocess.Popen([less, "-R"], stdin=PIPE, env={… LESSSECURE=1})` sans shell ; `BrokenPipeError`, `KeyboardInterrupt` (`terminate()` + `wait()`), `OSError`, `finally` ; repli affichage direct sinon.
  - Aucun `print()`, `eval`, `shell=True`, SQLite ni logique métier.
- `core/logger.py` : **ajout uniquement** de `console_scope()` (le reste du fichier est inchangé par rapport à `9b2f9e9`).
- `README.md` : documentation du mode interactif, historique/confidentialité, complétion, pager, `NO_COLOR`.
- `tests/test_netlab_interactive.py` : 49 tests unitaires (routage, prompt, bannière/stockage, bannière read-only, historique, complétion, parsing/aide/dispatch/exceptions, pager, `console_scope`).

## 2. Critères d'acceptation B1–B45

Légende : **PASS** = preuve exécutée avec commande/code de sortie ; **NOT RUN** = non exécutable dans l'environnement sans sudo/lab, avec preuve unitaire ou revue fournie ; **FAIL** = aucun.

| Critère | Verdict | Preuve / commande | Code de sortie | Réserve |
|---|---|---|---|---|
| B1 — `sentinelx-netlab` sur TTY complet → REPL + bannière | **PASS** | PTY `netlab_command.py` sans argument, TERM xterm-256color : bannière `SentinelX NetLab  v0.1.0` puis prompt ; preuve `/tmp/opencode/v1-evidence-pre/b1b.txt` ; idem binaire installé `/tmp/opencode/v1-evidence-install/installed_repl.txt` | 0 | — |
| B2 — `sentinelx-netlab > out.txt` → pas de REPL, pas de blocage | **PASS** | `HOME=… python netlab_command.py > b2.out 2> b2.err </dev/null` → aide 70 lignes, aucune invite REPL, termine immédiatement | 2 | Sortie 2 attendue par Typer/Click sans commande. |
| B3 — `echo "x" \| sentinelx-netlab` → pas de REPL, pas de blocage | **PASS** | `printf 'x\n' \| HOME=… python netlab_command.py` → aide 70 lignes, aucune bannière/prompt | 2 | — |
| B4 — `sentinelx-netlab scan --target X` → mode direct, pas de REPL | **PASS** | `netlab_command.py --version` → `NetLab version 0.1.0` ; `netlab_command.py scan --help` → `Usage: netlab_command.py scan` ; test unitaire routage `main_calls_direct_app_for_args_or_non_tty` | 0 | Test avec `--help`/`--version` pour ne pas lancer de scan réseau réel. |
| B5 — Prompt `sentinelX > ` avec X rouge sur terminal couleur | **PASS** | PTY brut contient `sentinel\x1b[31mX\x1b[0m >` (source et binaire installé) ; `_prompt()` vérifié par test unitaire | 0 | Inspection visuelle confirmée par capture PTY. |
| B6 — `NO_COLOR=1` → prompt et bannière sans ANSI | **PASS** | PTY `NO_COLOR=1` : `has_esc=False`, prompt `sentinelX > `, bannière sans ANSI (`b6.txt`) ; binaire installé `installed_nocolor.txt` ; test unitaire `test_banner_no_color_emits_zero_ansi_even_on_forced_color_console` | 0 | — |
| B7 — `netlab doctor` dans REPL → sortie identique au mode direct | **PASS** | Comparaison PTY normalisée direct vs REPL `netlab doctor` : `SOURCE_B7_netlab_doctor_MATCH True`, 4017 car., rc 0/0 ; binaire installé : `INSTALLED_A8_DOCTOR_MATCH True`, 4017 car. ; preuve `/tmp/opencode/v1-evidence-pre/a8_b7_robust.out` | 0 | — |
| B8 — `doctor` sans préfixe → identique à `netlab doctor` | **PASS** | `SOURCE_B8_doctor_vs_netlab_doctor_MATCH True` (4017 car.) ; test unitaire `_parse_input` (`doctor` et `netlab doctor` → `["doctor"]`) | 0 | — |
| B9 — `exit` / `quit` → sortie propre + historique sauvegardé | **PASS** | PTY `exit` : rc 0, historique `config show\nexit\n` ; PTY `quit` : rc 0, historique mode `0600` `config show\nquit\n` (`/tmp/opencode/v1-evidence-pre/b7_b9.out` et `b9quit`) | 0 | — |
| B10 — Ctrl+D → sortie propre + historique sauvegardé | **PASS** | PTY `config show` puis `\x04` : rc 0, `cli_history` créé mode `0600`, contenu `config show\n` | 0 | — |
| B11 — Ctrl+C sur prompt → nouvelle invite, session continue | **PASS** | PTY `\x03` sur prompt, puis prompt suivant + `exit` : rc 0, deux invites affichées, sortie propre (`b11.txt`) | 0 | — |
| B12 — Ctrl+C pendant `netlab doctor` → session continue | **PASS** | PTY avec faux `nmap` lent : `doctor`, `^C`, retour invite `sentinelX > `, `exit` → rc 0 ; aucun processus enfant `fakebin` restant (`b12b.txt`) | 0 | Test avec faux nmap pour rendre l'interruption déterministe localement, sans réseau ni sudo. |
| B13 — Aide et erreurs affichent `Usage: netlab ...` | **PASS** | PTY `help`, `help scan`, `foobar` : contient `Usage: netlab`, `Usage: netlab scan`, `No such command 'foobar'` (`b13_b16.txt`) | 0 | — |
| B14 — `help` → aide principale | **PASS** | PTY `help` → aide `Usage: netlab [OPTIONS] COMMAND [ARGS]...` ; test `test_help_delegates_to_typer_with_netlab_prog_name` | 0 | — |
| B15 — `help scan` → aide de `scan` | **PASS** | PTY `help scan` → `Usage: netlab scan [OPTIONS]` et options `--target` etc. | 0 | — |
| B16 — Commande inconnue → message Typer + session continue | **PASS** | PTY `foobar` → `No such command 'foobar'.` puis prompt et `exit` propre ; rc 0 | 0 | — |
| B17 — `ScanInterrupted` interceptée → message propre, session continue | **PASS** | Test unitaire `test_dispatch_interrupts_and_unexpected_exception_show_type_only` : `ScanInterrupted` → `Commande interrompue.` ; test `dispatch_absorbs_system_exit_and_keyboard_interrupt` | 0 (pytest) | Preuve unitaire mock (critère le demande) ; non exécuté sur un scan réel. |
| B18 — Aucun `str(exc)` brut en cas d'exception | **PASS** | Test unitaire avec `RuntimeError("SUPER_SECRET_VALUE")` : sortie contient `RuntimeError`, ne contient pas `SUPER_SECRET_VALUE` ; revue de `_dispatch_direct`/`_dispatch` | 0 (pytest) | — |
| B19 — Flèches haut/bas dans le REPL | **PASS** | PTY session après historique : `\x1b[A` rappelle `config show`, `\x1b[B` redescend sur ligne vide, `exit` propre (`b19_arrows.txt`, `B19_UP_DOWN_RC 0 0`) | 0 | — |
| B20 — Historique persiste entre deux sessions | **PASS** | Session 1 écrit `config show`, session 2 nouveau processus : flèche haut rappelle et exécute `config show` → `No configuration found.` ; historique fichier mode 0600 (`b19_session1.txt`, `b19_session2.txt`) | 0 | — |
| B21 — `~/.netlab/cli_history` permissions `0o600` | **PASS** | `stat` sur fichiers créés : `0o600` (b10, b9quit, installed_repl) ; tests unitaires `test_history_saved_private_and_persisted`, `test_history_file_is_bounded_to_last_500_entries` | 0 (tests) | — |
| B22 — Historique absent sous root | **NOT RUN** | `sudo sentinelx-netlab` non exécuté (pas de sudo/root autorisé dans cet environnement). Preuve unitaire : `test_history_absent_under_root` (is_effective_root=True, uid=0) → `_setup_history()` + `_save_history()` ne créent pas `.netlab` ; revue des retours précoces `is_effective_root()` | — | Exécution sudo réelle à faire sur le lab/admin. |
| B23 — Ligne avec `--password` non enregistrée | **PASS** | Test unitaire `test_history_filter_secrets_empty_and_space_prefix` : lignes `--password`, `--TOKEN`, `--api-key`, `--community`, `--passwd`, `--passphrase` et préfixe espace rejetées ; seule `doctor` enregistrée ; regex appliquée à la ligne brute avant `strip()` | 0 (pytest) | Filtre best-effort documenté ; l'historique reste en clair. |
| B24 — Réponses aux prompts non enregistrées | **PASS** | PTY `passive-recon`, réponse `n` au prompt, `exit` : `cli_history` contient uniquement `passive-recon\nexit\n`, jamais `n` ; mode `0600` (`b24.txt`, `/tmp/opencode/v1-evidence-pre/home-b24/.netlab/cli_history`) | 0 | — |
| B25 — `doc<Tab>` → `doctor` | **PASS** | PTY réel complétion : `doc<Tab>` affiche `doctor` (`completion_probe2.py` → `raw_present True`, `b25_doc_tab.txt`) | 0 | — |
| B26 — `findings l<Tab>` → `list` | **PASS** | PTY `findings l<Tab>` → `findings list` (`raw_present True`, `b26_findings_l_tab.txt`) | 0 | — |
| B27 — `netlab doc<Tab>` → `doctor` | **PASS** | PTY `netlab doc<Tab>` → `netlab doctor` (`raw_present True`, `b27_netlab_doc_tab.txt`) | 0 | — |
| B28 — `scan --t<Tab>` → `--target` | **PASS** | PTY `scan --t<Tab>` → `scan --target` (`raw_present True`, `b28_scan_target_tab.txt`) | 0 | — |
| B29 — `netlab sentinel whitelist add-h<Tab>` → `add-host` | **PASS** | PTY → `netlab sentinel whitelist add-host` (`raw_present True`, `b29_whitelist_addh_tab.txt`) | 0 | — |
| B30 — `findings list` sur TTY + `less` disponible → pager si sortie > hauteur | **PASS** | PTY 8 lignes×100 colonnes, base session-pager-001 : écran alternatif `\x1b[?1049h` détecté, `Security Findings` affiché, `q` retourne au prompt, rc 0 (`b30_pager.txt`) ; binaire installé idem (`installed_pager.txt`) | 0 | — |
| B31 — `findings list` avec sortie redirigée → affichage direct | **PASS** | `HOME=/tmp/opencode/pager-home python netlab_command.py findings list --session session-pager-001 > b31.out` : 108 lignes, aucune séquence d'écran alternatif, rc 0 (`b31.out`) | 0 | — |
| B32 — `scan` dans le REPL n'active pas le pager | **PASS** | PTY `scan --help` puis `scan` sans cible : aucune séquence `\x1b[?1049h`, aide et message d'erreur directs (`b32_scan_no_pager.txt`) ; `scan` absent de `_PAGER_WHITELIST` (revue) | 0 | Testé via aide/erreur de scan pour éviter un scan réseau réel. |
| B33 — Ctrl+C pendant pager `findings list` → retour propre au prompt | **PASS** | PTY `findings list …`, `Ctrl+C` : écran alternatif activé puis retour `sentinelX > exit`, `pgrep -x less` vide après, rc 0 (`b33_pager_ctrlc.txt`) | 0 | — |
| B34 — Bannière `Storage Mode / Storage Access / Data Directory` corrects utilisateur normal | **PASS** | PTY home existant (`.netlab` mode 0700) : `Storage Mode : PERSISTENT`, `Storage Access : AVAILABLE`, `Data Directory : <home>/.netlab` ; aucune mention PROVISIONAL (`b1b.txt`) | 0 | — |
| B35 — Sous UID 0, bannière `VOLATILE / RESTRICTED / N/A — root` | **NOT RUN** | `sudo sentinelx-netlab` non exécuté. Preuve unitaire : `test_storage_info_root` et `test_banner_root_is_red_and_restricted` → `VOLATILE`, `RESTRICTED`, `N/A — root (persistent ops refused)` | — | Exécution sudo réelle à faire sur le lab/admin. |
| B36 — Ctrl+C pendant `netlab scan` → `pgrep nmap` vide après retour | **NOT RUN** | Aucun scan réseau réel vers une cible lab autorisée n'a été lancé dans cet environnement. Preuves partielles uniquement : `test_dispatch_absorbs_system_exit_and_keyboard_interrupt` et gestion `ScanInterrupted`/`KeyboardInterrupt` dans `_dispatch_direct` et `_dispatch_with_pager`. | — | **Non marqué PASS** ; à exécuter sur cible lab autorisée avec vérification `pgrep nmap` vide. |
| B37 — Tests existants passent | **PASS (ciblé)** | Liste ciblée 11 fichiers : `533 passed` ; `tests/test_netlab_interactive.py` seul : `49 passed` ; `tests/test_sentinel_baseline_reliability.py` : `77 passed` | 0 | Même réserve que A15 : 2 échecs préexistants à la base `9b2f9e9` dans `tests/test_device_fingerprint.py` avec Rich 15.0.0 ; suite complète non utilisée comme preuve PASS. |
| B38 — Avec `~/.netlab/` absent, bannière `PERSISTENT / AVAILABLE / ... (not yet created)` | **PASS** | PTY home temporaire sans `.netlab` : `Storage Mode : PERSISTENT`, `Storage Access : AVAILABLE`, `Data Directory : <home>/.netlab (not yet created)` (`b38b.txt`) ; unité `test_storage_info_absent_home_not_created` | 0 | Après `exit`, l'historique crée `.netlab/` comme prévu ; la bannière elle-même n'écrit pas (B39). |
| B39 — Aucune création répertoire/écriture SQLite/chmod pendant bannière | **PASS** | `strace -f -e trace=openat,mkdir,mkdirat,chmod,fchmod,fchmodat,unlink,unlinkat,rename,renameat,connect` sur `_print_banner()` avec HOME vide : aucun `O_CREAT`, aucun `mkdir/chmod`, aucun `sqlite`/`connect`, `.netlab` reste absent (`b39.strace`) ; test unitaire `test_banner_is_read_only` | 0 | — |
| B40 — `findings list` avec `less` absent → affichage direct | **PASS** | PTY `PATH=/usr/bin/true`, 8 lignes×100 colonnes, session-pager-001 : aucune séquence écran alternatif, `Security Findings` affiché, rc 0 (`b40_no_less.txt`) | 0 | — |
| B41 — Sortie ≤ hauteur terminal → affichage direct sans pager | **PASS** | PTY 40 lignes×100 colonnes avec 1 finding court : aucune séquence écran alternatif, `Security Findings` affiché, rc 0 (`b41_short.txt`) | 0 | Critère demandait un test unitaire mock ; preuve PTY fonctionnelle fournie en plus. |
| B42 — Nmap absent → REPL démarre avec avertissement visible | **PASS** | PTY `PATH=<dossier vide>` : bannière `Nmap : absent — scan indisponible`, REPL ouvert et commandes locales accessibles (`b42b_b43b.txt`) | 0 | — |
| B43 — Nmap absent → `doctor`, `whois`, `config show` accessibles ; `scan` échoue avec message existant | **PASS** | Même PTY : `config show` → `No configuration found.` ; `whois --help` → `Usage: netlab whois` ; `doctor` → `NetLab environment check` ; `scan --target 127.0.0.1 --yes` → `nmap not found. Run 'netlab doctor'…` / `nmap executable unavailable` ; aucune séquence pager (`b42b_b43b.txt`) | 0 | `whois` testé via `--help` pour éviter une requête réseau externe ; le message d'échec scan existant est bien affiché. |
| B44 — `main()` n'appelle pas `environment_ready()` pour bloquer le démarrage | **PASS** | Revue `netlab_command.py` : seul test `_is_interactive_terminal()` puis import paresseux ; test `test_main_uses_repl_only_for_no_args_on_tty_without_env_block` qui fait lever `environment_ready` passe | 0 (pytest) | — |
| B45 — `netlab <Tab>` propose les commandes top-level | **PASS** | PTY `netlab <Tab><Tab>` : liste affichée contenant `doctor`, `scan`, `sentinel`, `help`, `config`, `findings`, `cleanup`, `exit`, `quit`, etc. (`b45_netlab_tab.txt`) ; test unitaire `test_completion_netlab_space_lists_top_level` | 0 | Options injectées `--install-completion`/`--show-completion` conservées et documentées comme acceptables (décision déléguée). |

## 3. Tests unitaires et vérifications

| Commande | Résultat | Code |
|---|---|---|
| `HOME=/tmp/opencode/test-home-b /home/anonymous/sentinelX/venv/bin/python -m pytest tests/test_netlab_interactive.py -q --tb=short` | `49 passed` | 0 |
| `HOME=/tmp/opencode/test-home-targeted umask 022 … pytest -q --tb=short` (11 fichiers CLI/storage/packaging/risk) | `533 passed` | 0 |
| `HOME=/tmp/opencode/test-home-targeted … pytest tests/test_netlab_interactive.py -q` | `49 passed` | 0 |
| Matrice PTY `/tmp/opencode/v1_pty_validate.py` + `completion_probe2.py` + `more_probes.py` + `b7_b9_probe.py` + `b19_arrows.py` | B1–B16, B19–B21, B24–B34, B38–B45 vérifiés ; preuves `/tmp/opencode/v1-evidence-pre/` | 0 |
| Comparaison A8/B7 : `/tmp/opencode/a8_b7_robust.py` | `SOURCE_B7_netlab_doctor_MATCH True`, `SOURCE_B8_doctor_vs_netlab_doctor_MATCH True`, `INSTALLED_A8_DOCTOR_MATCH True` | 0 |
| `strace` bannière seule `/tmp/opencode/v1-evidence-pre/b39.strace` | aucune création/écriture/chmod/SQLite/connexion | 0 |
| Hygiène : `python -m py_compile`, `git diff --check`, grep `print/eval/shell=True/sqlite3`, grep `setcap` | OK (seule occurrence `print` : `real_console.print`, commentaires ; aucun `eval`/`shell=True`/`sqlite3`) | 0 |

## 4. Revue sécurité (lecture seule)

- **Historique :** fichier `0600`, écriture via fichier temporaire `O_WRONLY|O_CREAT|O_EXCL|O_NOFOLLOW` + `fsync` + `os.replace`, vérification symlink/non-fichier/propriétaire avant lecture, sauvegarde et remplacement ; aucun `chmod` après coup ; pas d'historique sous root ; 500 entrées max ; réponses aux prompts hors historique via `set_auto_history(False)` ; filtrage best-effort des options sensibles documenté comme non infaillible.
- **Pager :** liste blanche stricte de commandes de consultation ; TTY requis ; `less -R` via argv sans shell, `LESSSECURE=1`, aucun fichier temporaire, pas de `Console.pager()` ni redirection globale de `stdout` ; `console_scope` restaure le console en `finally`.
- **Exceptions :** aucune fuite de `str(exc)` vers l'utilisateur ; seul `type(exc).__name__` est affiché.
- **Invariants :** aucun changement de pipeline, `risk_score` uniquement dans `core/risk_scorer.py`, SQLite uniquement via la couche existante, aucun `sudo`/TUI/scan automatique, aucune écriture `site-packages`.

## 5. Réserves et points pour la revue Kiro

1. **B22 / B35 :** exécution `sudo` non réalisable ici (pas de sudo/root autorisé) ; logique couverte par tests unitaires seulement. À exécuter sur le lab/admin.
2. **B36 :** Ctrl+C pendant un vrai `netlab scan` avec vérification `pgrep nmap` vide non exécuté faute de cible lab autorisée ; **NOT RUN**, gestion d'interruption couverte unitairement. À exécuter sur cible lab autorisée.
3. **B37 / A15 :** 533 tests ciblés + 49 tests interactifs + 77 tests de fiabilité passent ; deux échecs préexistants à `9b2f9e9` dans `tests/test_device_fingerprint.py` avec Rich 15.0.0 ne sont pas causés par ce lot (reproduits sur `git archive 9b2f9e9`). Une tentative de suite élargie avec `--ignore=tests/test_device_fingerprint.py` sous timeout 540 s a été interrompue par le timeout à 45 % (`SUITE_TIMEOUT_RC=124`). La suite complète n'est pas déclarée PASS.
4. `whois` en B43 a été vérifié via `whois --help` pour ne pas lancer de requête réseau externe ; `scan` a échoué avant toute requisête réseau grâce à `PATH` sans nmap.
5. Deux commits exacts sur la branche, poussés sans force ; le rapport d'installation et les trois rapports `agent-exchange/` restent des livrables non suivis afin de ne pas modifier l'historique des deux commits.
