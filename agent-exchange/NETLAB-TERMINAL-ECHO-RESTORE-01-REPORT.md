# DELIVERY REPORT — NETLAB-TERMINAL-ECHO-RESTORE-01

## 1. Résumé

- **Objet :** garantir que l'écho et les attributs `termios` du terminal sont
  restaurés après une opération interactive ou externe (scan, prompt `sudo`
  natif, timeout, erreur, exception, Ctrl+C ou sortie anormale d'un enfant).
- **Cause racine :** `sudo` (et certains pagers) modifie la discipline de ligne
  du terminal, notamment en désactivant `ECHO` pendant la lecture du mot de
  passe sur `/dev/tty`. Si l'enfant est tué par un timeout, interrompu ou sort
  anormalement avant d'avoir restauré le terminal, le processus parent hérite
  d'un terminal sans écho. Le timeout DISCOVER déclenché par le spinner écrasant
  le prompt `/dev/tty` (voir `NETLAB-DISCOVER-NMAP-TIMEOUT-01-REPORT.md`) en
  était un déclencheur réel.
- **Correctif :** ajout d'un garde réutilisable `terminal_state_guard()` dans
  `core/terminal_state.py`, qui capture un instantané complet des attributs
  `termios` avant l'opération et les restaure exactement dans un `finally`
  (donc `BaseException`-safe), après validation de l'identité du descripteur.
- **Commit fonctionnel B :** `eb91cff747c1b036cda19a4ad08ad27f5c2fd272`
  (`fix(terminal): restore termios state after interactive and external operations`).
- **Branche :** `fix/netlab-discovery-terminal-state-01`.
- **Base :** `9cf74165398760f2624c8585bd1c49b7ce790ce4`.
- **Agent / modèle / endpoint :** OpenCode — DeepSeek V4.1 Flash 1214 Free
  (`opencode/deepseek-v4.1-flash-free`).
- **Verdict :** `PASS WITH RESERVATIONS` (voir section 8).

---

## 2. Correctif et périmètre

### Fichiers du commit B

- `core/terminal_state.py` — nouveau garde POSIX :
  - capture `termios.tcgetattr()` complet (tous les modes locaux, d'entrée, de
    sortie, vitesse, caractères de contrôle), sans supposer `ECHO=True` ni de
    valeurs par défaut ;
  - capture depuis `stdin`, `stdout`, `stderr` s'ils sont des TTY, avec repli
    sur `/dev/tty` lorsque les flux sont redirigés ;
  - mémorise l'identité du descripteur (`st_dev`, `st_ino`, `st_rdev`) et
    vérifie `isatty` + `fstat` avant toute restauration ;
  - restauration via `termios.tcsetattr(..., TCSANOW, snapshot.attrs)` dans un
    `finally` imbriqué, y compris sur `BaseException` ; ne masque jamais
    l'exception ou le résultat d'origine ;
  - aucun `stty sane`, aucun vidage/flush de l'entrée en attente, no-op propre
    sans terminal ou hors POSIX.
- `core/process_control.py` — `run_process()` enveloppé par le garde ; timeout,
  arrêt par `should_stop`, nettoyage de groupe de processus et codes de retour
  existants inchangés.
- `netlab_command.py` — entrée directe CLI et lancement REPL enveloppés.
- `netlab_interactive.py` — `_dispatch()` (pager ou direct) enveloppé, sans
  modifier le dispatch, les commandes ou la gestion d'erreurs existante.
- `detect/udp_scan.py` — chemin legacy `subprocess.run` de `_run_nmap_udp()`
  enveloppé par le même garde.
- `tests/test_terminal_state.py` — tests unitaires du garde : attributs non
  par défaut restaurés exactement (y compris `ECHO` volontairement désactivé),
  `BaseException`, descripteur fermé, descripteur réutilisé pour un autre TTY,
  entrée CLI directe, absence totale de terminal.
- `tests/test_repl_terminal_state.py` — tests PTY réels couvrant succès, échec,
  sortie enfant, timeout, exception, `BaseException`, `KeyboardInterrupt`,
  prompt `sudo` natif avec authentification, timeout au prompt `sudo`, et vrai
  Ctrl+C suivi de l'exécution/écho d'une commande suivante.

### Exclusions explicites

- Aucune modification du timeout OS 60 s, du timeout DISCOVER 300 s, des modes
  V1, de la séparation DISCOVER/DETECT/OS, des exclusions du scan standard, des
  IDs/scoring/confiance/sévérité, du schéma SQLite, des commandes existantes ou
  de la politique d'annulation.
- Aucun changement de politique `sudo`, aucun `NOPASSWD`, aucun `sudo -E`,
  aucune nouvelle dépendance.
- Les autres appels `subprocess.run` hors périmètre Nmap/REPL/CLI direct
  (`sentinel/baseline.py`, `recon/passive_recon.py`, `detect/smb_enum.py`,
  `core/dependencies.py`, `sxag`) n'ont pas été modifiés.

---

## 3. Tests ajoutés

### Garde unitaire et entrée directe

Commande :

```bash
pytest tests/test_terminal_state.py tests/test_repl_terminal_state.py -q
```

Résultat final après amendement du commit B : **16 passed en 1,79 s**, exit 0.

Le test réel Ctrl+C cherche désormais des marqueurs PTY sans fin de ligne
(`BLOCK_READY`, `DISPATCH_RETURNED`, `HELPER_DONE`) avec un timeout de 10 s :
le PTY émet `\r\n`, et attendre `\n` forçait auparavant chaque lecture à
consommer tout le timeout de 5 s, ce qui a provoqué un échec de timing sous la
forte charge I/O de la suite complète. `tests/test_repl_terminal_state.py`
rejoué 3 fois donne **10 passed** à chaque exécution (~1,4 s).

Cas couverts :

| Cas | Vérification |
|---|---|
| Attributs non par défaut | restauration exacte, sans forcer `ECHO=True` |
| `BaseException` | restauration dans `finally` puis propagation |
| Descripteur fermé | aucun crash, aucune modification d'un autre terminal |
| Descripteur réutilisé | identité `dev/ino/rdev` vérifiée, autre TTY intact |
| Entrée CLI directe | `netlab_command.main()` restaure après `app()` |
| Sans terminal | no-op propre |
| Succès / échec / sortie enfant / timeout / exception | état exact restauré et commande suivante écho + exécutable |
| Prompt `sudo` natif | ECHO désactivé par l'enfant, puis authentification et restauration |
| Timeout au prompt `sudo` | prompt visible, enfant tué, état exact restauré |
| Vrai Ctrl+C | processus PTY réel interrompu, état restauré, commande suivante exécutée |

### Régressions ciblées

- `tests/test_netlab_interactive.py`, `tests/test_process_control.py`,
  `tests/test_process_control_stop_children.py`,
  `tests/test_netlab_discover_sudo_prompt.py`, `tests/test_scan_sudo.py`,
  `tests/test_sentinel_stop_during_scan.py` : **116 passed**.
- `tests/test_terminal_state.py`, `tests/test_repl_terminal_state.py` :
  **16 passed en 1,79 s** après amendement.
- `tests/test_terminal_state.py`, `tests/test_repl_terminal_state.py`,
  `tests/test_process_control.py`, `tests/test_process_control_stop_children.py` :
  **26 passed en 4,09 s** après amendement.
- Tests ciblés DISCOVER du commit A : **197 passed** (voir rapport A).
- `git diff --check 9cf7416..HEAD` : propre.
- Suite complète : `4747 passed, 10 failed, 2 skipped` (42 min 09 s sous forte
  charge I/O) ; les 10 échecs sont triés en section 8.

---

## 4. Validations réelles B1 / B2 / B3

### Environnement et isolation

- Linux `7.0.0-44-generic` x86_64, Python `3.12.3`, Nmap `7.94SVN`, sudo
  `1.9.15p5`.
- Application exécutée en `uid=1000`/`euid=1000` ; seuls les processus
  `/usr/bin/sudo nmap` (`uid=1000`, `euid=0`) et leur enfant `nmap` (`uid=0`,
  `euid=0`) sont élevés. Aucun lancement de SentinelX sous root.
- `HOME` isolé : `/tmp/opencode/netlab-real-validation/home` et
  `/tmp/opencode/netlab-real-validation-a1-retry/home` ; aucun fichier de
  session réel `~/.netlab` touché.
- Mot de passe `sudo` fourni uniquement par saisie interactive du propriétaire
  au prompt natif ; jamais placé dans un script, une commande, un argument, une
  variable d'environnement, un fichier, un journal ou un rapport. Les journaux
  caviardés et l'auto-contrôle `secret_self_check_clean` sont négatifs.

### B1 — après un scan terminé

Après chaque scan réel (A1 `.7` en reprise, A2 `.0/24`, A3 `auto_scan .7`, B3
`.7` avec authentification fraîche), le harnais a vérifié :

- égalité exacte de `termios` avec la référence REPL ;
- saisie de `doctor --help` : commande **échoée**, exécutée, sortie d'aide
  produite, puis prompt REPL à nouveau disponible.

Segments de preuve : `A1_single_target_retry_cmd0_echo.log`,
`A1_A2_A3_REPL_cmd1_echo.log`, `A1_A2_A3_REPL_cmd2_echo.log`,
`B3_after_sudo_auth_cmd0_echo.log` sous
`/tmp/opencode/netlab-real-validation-a1-retry/segments/` et
`/tmp/opencode/netlab-real-validation/segments/`.

### B2 — timeout réel au prompt `sudo` natif, sans mot de passe

- Fraîcheur vérifiée : `sudo -k` rc 0, `sudo -n -v` rc 1.
- Commande réelle lancée par le code de production
  `core.process_control.run_process()` avec timeout de 2 s :
  `/usr/bin/sudo nmap -sn -PR -n -oX - 192.168.57.7` (argv construit par
  `build_discovery_command`).
- Processus observés : `netlab_command`/sonde en `uid=euid=1000`,
  `/usr/bin/sudo nmap …` en `uid=1000`/`euid=0`.
- Aucun mot de passe saisi ; `sudo` est volontairement laissé au prompt natif
  puis tué par le timeout pendant que `ECHO` est désactivé.
- Sortie PTY réelle :

```text
B2_ARGV=/usr/bin/sudo nmap -sn -PR -n -oX - 192.168.57.7
[sudo] password for anonymous: B2_TIMEOUT_RAISED elapsed=2.011
B2_TERMIOS_EXACT=True
B2_NEXT_INPUT> after-timeout-ok
B2_READ=after-timeout-ok
B2_COMMAND_EXECUTED
```

- `B2_TERMIOS_EXACT=True` compare l'instantané complet avant/après ; l'entrée
  `after-timeout-ok` est échoée, relue, et la commande suivante s'exécute ;
  code de sortie de la sonde : `0` ; `termios` identique à la fermeture.

### B3 — authentification `sudo` interactive fraîche puis scan

- Fraîcheur vérifiée : `sudo -k` rc 0, `sudo -n -v` rc 1.
- Commande REPL réelle : `scan --target 192.168.57.7 --yes`.
- Prompt natif `[sudo] password for anonymous:` visible, `ECHO` désactivé par
  `sudo`, saisie propriétaire, puis :
  - `Découverte terminée — 1 hôte(s) actif(s) trouvé(s).`
  - `discover [OK]`, `tcp_scan [OK] 1/1 hosts scanned`,
    `udp_scan [OK] 1/1 hosts scanned`, `RÉSULTAT : SUCCESS`
- Session isolée `session-7d34c4d1`, `discover_status=OK`, `status=completed`,
  `uid=1000`, `gid=1000`, mode `0644` ; 6 findings de sécurité + 1 observation
  d'inventaire annoncés ; `scan_outcomes` TCP/UDP `completed` ;
  `scan_run_details` 2 lignes `returncode=0`, `timed_out=0`.
- Après la commande : `termios` exactement restauré ; `doctor --help` échoé et
  exécuté.

### Empreintes et privilèges des données

Toutes les bases de session créées dans les `HOME` isolés étaient possédées par
`anonymous:anonymous` (`uid=1000`, `gid=1000`), mode `0644` ; aucun fichier
root-owned dans les données de session. Processus SentinelX toujours
`uid=euid=1000`.

---

## 5. Commandes et état Git

```bash
git show --stat --oneline eb91cff747c1b036cda19a4ad08ad27f5c2fd272
# commit B uniquement : core/terminal_state.py, core/process_control.py,
# detect/udp_scan.py, netlab_command.py, netlab_interactive.py + 2 tests
git diff --check 9cf7416..HEAD
```

- Commit B distinct du commit A `9edfc22` : aucun chevauchement de fichiers
  fonctionnels entre les deux commits.
- Aucun rebase, aucun merge/cherry-pick vers `a4-arena`.
- Workspace principal préexistant non modifié par cette mission.

---

## 6. Impact documentaire

- `core/terminal_state.py` : nouveau module documenté par sa docstring et ses
  tests ; aucun changement de contrat public existant.
- `core/process_control.py`, `netlab_command.py`, `netlab_interactive.py`,
  `detect/udp_scan.py` : enveloppe du garde, comportements existants conservés.
- `docs/IMPLEMENTATION-TRACKING.md` et `docs/MASTER-REFERENCE.md` : non modifiés
  par cette mission ; aucune nouvelle décision produit.
- Le présent rapport est indépendant du rapport DISCOVER ; aucun document
  `agent-exchange/` existant n'a été modifié.

---

## 7. Vérification statique et hygiène

- AST de tous les fichiers Python du dépôt : `AST OK`.
- `mypy`, `ruff`, `pylint` : absents du venv, **NOT PERFORMED** (aucune
  installation).
- Motifs de secrets dans le diff : aucun ; aucun fichier `.env`, coffre,
  credential ou clé privée dans le diff.
- `shell=True`, `os.system`, `eval`/`exec`/désérialisation, SQL concaténé :
  aucun dans le diff.
- Aucune dépendance ajoutée (`requirements.txt`/`pyproject.toml` inchangés).
- Limite de lecture : les seules occurrences de `geteuid`/`getuid` dans le diff
  concernent les tests existants ou le garde de terminal ; aucune élévation ou
  changement de permission de fichier de production.

---

## 8. Réserves et verdict

1. **Suite complète :** `4747 passed, 10 failed, 2 skipped` sous `HOME` isolé
   et `TERM=dumb` (42 min 09 s). Triage : 1 échec du nouveau test Ctrl+C
   ci-dessus, corrigé dans le commit B amendé et rejoué 10/10 ; 4 tests
   `test_sentinel_presentation.py` sensibles à `NO_COLOR=1`, reproduits à
   l'identique sur la base `9cf7416` (8 passed sans `NO_COLOR=1`) ; 2 tests
   `test_sxag_c06_linux_integration.py` reproduits à l'identique sur la base
   `9cf7416` ; 1 test `test_sxag_registry_transactions.py::test_d2...` lié au
   worktree imbriqué sous le dépôt principal et rejoué **1 passed** sur clone
   isolé ; 2 tests `test_sentinel_lifecycle.py::test_ctrl_c_common_finalization`
   victimes du timeout de 12 s sous charge I/O et rejoués **2 passed** isolément
   (code `sentinel/` non modifié).
2. **Portée du garde :** il protège les chemins REPL, CLI directe, `run_process`
   et le chemin legacy UDP ciblés par le ticket. Les autres appels externes
   hors de ces chemins ne sont pas couverts, conformément au périmètre autorisé
   et à l'interdiction de modifier les autres comportements `sudo`.
3. **Limite POSIX :** un `SIGKILL` du processus parent lui-même ne peut pas
   exécuter de `finally` ; le garde couvre les retours, timeouts, exceptions,
   `BaseException`, Ctrl+C et terminaisons d'enfants. Il ne remplace pas une
   remise à zéro globale `stty sane`, volontairement interdite.
4. **Validation réelle :** limitée au laboratoire autorisé `192.168.57.0/24`,
   avec `HOME` isolé et saisie interactive propriétaire ; aucune donnée réelle
   `~/.netlab` modifiée par le harnais. Le scénario B2 n'a pas utilisé de mot de
   passe ; B3 a utilisé une authentification fraîche interactive.
5. **Intégration :** branche non fusionnée dans `a4-arena` ; décision
   d'intégration et de mise à jour documentaire réservée au propriétaire.
6. **Contrôles non exécutés :** `mypy`/`ruff`/`pylint` absents du venv
   (`NOT PERFORMED`) ; aucun scan réseau hors cible autorisée ; aucune revue
   humaine indépendante ajoutée par cette mission.

**Verdict technique : `PASS WITH RESERVATIONS`** — le garde restaure exactement
l'état `termios` dans les tests PTY et les validations réelles B1/B2/B3, sans
régression ciblée et avec les échecs de la suite complète triés sans les
masquer ; les réserves ci-dessus, dont l'absence d'intégration et les contrôles
non exécutés, restent soumises à la revue et à la décision du propriétaire.
