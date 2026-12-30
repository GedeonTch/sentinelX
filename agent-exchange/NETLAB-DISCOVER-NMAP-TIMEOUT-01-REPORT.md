# DELIVERY REPORT — NETLAB-DISCOVER-NMAP-TIMEOUT-01

## 1. Résumé

- **Objet :** supprimer le timeout de 300 s observé en DISCOVER Nmap sur la cible
  autorisée `192.168.57.7` et le réseau `192.168.57.0/24` lorsqu'une
  authentification `sudo` native est demandée.
- **Cause racine :** le spinner Rich `Progress` entourant `_run_nmap_ping()`
  redessinait en continu la même sortie terminal pendant que `sudo` attendait son
  mot de passe sur `/dev/tty`. Les rafraîchissements `\x1b[2K`/ANSI écrasaient le
  prompt natif ; la saisie n'était jamais visible et Nmap restait bloqué jusqu'à
  `nmap timed out after 300s`. Le timeout tuait ensuite `sudo` alors que `ECHO`
  était encore désactivé, ce qui laissait le terminal sans écho (traité
  indépendamment par `NETLAB-TERMINAL-ECHO-RESTORE-01`).
- **Correctif :** suppression du live `Progress` autour de `_run_nmap_ping()` dans
  `recon/device_fingerprint.py` ; le message statique existant
  « Découverte des hôtes en cours sur … » est conservé avant l'appel Nmap.
- **Commit fonctionnel A :** `9edfc22b6cb8fe959ce18f8d7be43fd832a763b2`
  (`fix(discover): keep native sudo prompt visible during host discovery`).
- **Branche :** `fix/netlab-discovery-terminal-state-01`.
- **Base :** `9cf74165398760f2624c8585bd1c49b7ce790ce4`.
- **Agent / modèle / endpoint :** OpenCode — DeepSeek V4.1 Flash 1214 Free
  (`opencode/deepseek-v4.1-flash-free`).
- **Verdict :** `PASS WITH RESERVATIONS` (voir section 9).

---

## 2. Périmètre et exclusions

### Modifié dans le commit A

- `recon/device_fingerprint.py` — retrait de l'import et du contexte Rich
  `Progress`/`SpinnerColumn`/`TextColumn` autour de `_run_nmap_ping(target)` ;
  ajout d'un commentaire expliquant la collision avec le prompt `/dev/tty` de
  `sudo`.
- `tests/test_netlab_discover_sudo_prompt.py` — nouveaux tests PTY réels avec
  faux `sudo`/`nmap` pour `.7` et `.0/24` : le prompt natif reste visible au-delà
  de plusieurs cycles de rafraîchissement, l'argv de découverte exact est
  vérifié, la réponse est acceptée et les findings attendus sont produits.
- `tests/test_device_fingerprint.py` et
  `tests/test_netlab_discover_arp_os_separation.py` — tests de progression
  ajustés pour exiger l'absence de live `Progress` et la présence du statut
  statique.

### Strictement inchangé

- Timeout de découverte Nmap (`300 s`), timeout OS (`60 s`), parsing XML,
  `build_discovery_command`, `-PR`, comportement `sudo` ciblé et politique
  d'élévation.
- Modes de scan V1, séparation DISCOVER / DETECT / OS, exclusions du scan
  standard, IDs de findings, scoring, règles de confiance/sévérité, schéma et
  persistance SQLite, commandes existantes et annulation.
- Aucune dépendance ajoutée ; aucun fichier de politique/configuration `sudo`
  modifié ; aucun `NOPASSWD`.

---

## 3. Tests ajoutés et régressions ciblées

### Tests spécifiques du correctif A

Commande :

```bash
pytest tests/test_netlab_discover_sudo_prompt.py \
       tests/test_netlab_discover_arp_os_separation.py \
       tests/test_device_fingerprint.py \
       tests/test_scan_sudo.py \
       tests/test_cli_coherence.py -q
```

Résultat : **197 passed**, exit 0.

Les tests PTY de `test_netlab_discover_sudo_prompt.py` vérifient notamment :

- l'argv privilégié exact pour `192.168.57.7` et `192.168.57.0/24` :
  `/usr/bin/sudo nmap -sn -PR -n -oX - <cible>` ;
- qu'aucun texte de spinner ni séquence `\x1b[2K` n'écrase le prompt pendant
  `0,6 s` après son apparition ;
- que le prompt natif reste visible et qu'une saisie non secrète permet de
  poursuivre ;
- que l'état `termios` est identique avant/après le scénario.

### Vérification statique et hygiène

- `git diff --check 9cf7416..HEAD` : propre.
- AST de tous les fichiers Python du dépôt : `AST OK`.
- `mypy`, `ruff`, `pylint` : absents du venv, donc **NOT PERFORMED** (aucune
  installation).
- Recherche de motifs de secrets dans le diff : aucun motif.
- Recherche de `shell=True`/`os.system`/désérialisation/SQL concaténé ou
  dépendance ajoutée dans le diff : aucun.
- Invariants §4 contrôlés sur les fichiers modifiés : aucun `print()`, aucun
  nouvel import `sqlite3`, aucun nouveau calcul `risk_score`.

### Suite complète

`python -m pytest --tb=short -q` sur la branche complète, avec `HOME` isolé
(`/tmp/opencode/sx-full-test-S9BVdO`, mode 700, `PYTHONDONTWRITEBYTECODE=1`,
`TERM=dumb`) : **4747 passed, 10 failed, 2 skipped, 2 warnings in 2529.10s
(0:42:09)**. Les 10 échecs ont été triés sans être masqués :

- `tests/test_repl_terminal_state.py::test_real_ctrl_c_restores_terminal_and_next_command_executes`
  (test du commit B) : marqueur `\n` cherché alors que le PTY émet `\r\n`, donc
  chaque lecture attendait le timeout de 5 s ; sous la charge de la suite
  complète, le processus n'a pas réagi dans ce délai. Corrigé dans le commit B
  amendé `eb91cff` (marqueurs sans fin de ligne, timeout 10 s) ;
  `test_repl_terminal_state.py` passe 10/10 en ~1,4 s, répété 3 fois, et la
  suite terminal ciblée `test_terminal_state.py` + `test_repl_terminal_state.py`
  donne **16 passed en 1,79 s**.
- 4 tests `test_sentinel_presentation.py` : reproduits à l'identique sur la base
  `9cf7416` avec `NO_COLOR=1` hérité de l'environnement ; 8 passed sur la base
  sans `NO_COLOR=1`. Hors diff.
- 2 tests `test_sxag_c06_linux_integration.py` : reproduits à l'identique sur la
  base `9cf7416` (classification `host_ports_initialized` : notification
  `silent` observée contre `whitelisted` attendu). Hors diff.
- 1 test `test_sxag_registry_transactions.py::test_d2_check_reports_eight_points_on_real_workspace` :
  lié au worktree imbriqué sous `/home/anonymous/sentinelX/.worktrees/...`, vu
  comme dépôt ancêtre non ignoré par `parent_repositories()` ; rejoué sur un
  clone isolé hors de ce worktree : **1 passed**. Hors diff.
- 2 tests `test_sentinel_lifecycle.py::test_ctrl_c_common_finalization[...]` :
  timeout de 12 s pendant la suite complète sous forte charge I/O ; rejoués
  isolément : **2 passed en 13,78 s**. Code `sentinel/` non modifié.

---

## 4. Validation réelle demandée — environnement et isolation

| Élément | Valeur constatée |
|---|---|
| Système | Linux `7.0.0-44-generic` x86_64 |
| Python | `3.12.3` (`/home/anonymous/sentinelX/venv/bin/python`) |
| Nmap | `7.94SVN` |
| Sudo | `1.9.15p5`, authentification par mot de passe |
| Utilisateur de l'application | `anonymous`, uid/euid **1000** |
| Réseau autorisé | `vboxnet1`, `192.168.57.0/24` |
| HOME des validations | isolé sous `/tmp/opencode/netlab-real-validation/home` (et `…-a1-retry/home`) ; aucune écriture dans le `~/.netlab` réel |
| Mot de passe sudo | saisi interactivement par le propriétaire au prompt natif uniquement ; jamais dans un script, argument, environnement, fichier, journal ou rapport |
| Intégrité des sorties | `secret_self_check_clean: true` sur les deux passes ; recherches de secrets dans les transcriptions et segments négatives |

Les deux passes ont contrôlé `sudo -k` (rc 0) puis `sudo -n -v` (rc 1) avant les
scénarios nécessitant une authentification fraîche, afin de garantir qu'aucun
cache sudo préalable ne masquait le prompt natif.

### Privilèges effectifs observés

Échantillonnage `/proc` toutes les 10 ms pendant les scénarios :

- processus `netlab_command.py` : `uid=1000`, `euid=1000` ;
- processus `/usr/bin/sudo nmap …` : `uid=1000`, `euid=0` (binaire setuid
  uniquement) ;
- processus enfant `nmap …` : `uid=0`, `euid=0` ;
- aucun processus `sudo python`, `sudo sqlite` ou application SentinelX lancée
  en root ; aucun `NOPASSWD` ni modification de politique sudo.

### Argv Nmap réellement observés

- Découverte `.7` : `/usr/bin/sudo nmap -sn -PR -n -oX - 192.168.57.7`
- Découverte réseau : `/usr/bin/sudo nmap -sn -PR -n -oX - 192.168.57.0/24`
- UDP privilégié : `/usr/bin/sudo nmap -sU -T3 -oX - -p 53,67,68,69,123,137,138,139,161,162,500,514,520,1194,1900,4500,5353 <hôte>`
- OS : `/usr/bin/sudo nmap -O --osscan-guess -oX - 192.168.57.7`
- TCP non privilégié : `nmap -T3 -oX - -p 1-1024,8080,8443,8888,3389,5432,3306,1433,27017,6379,9200 <hôte>`

---

## 5. Preuves réelles A1 / A2 / A3

### A1 — cible simple `192.168.57.7`

**Premier essai (transparence) :** le prompt natif
`[sudo] password for anonymous:` est apparu mais aucune saisie n'a été reçue
dans la fenêtre de 300 s ; Nmap a donc produit le timeout attendu
`nmap timed out after 300s — skipping`, avec `RÉSULTAT : FAILED` et session
`session-4ab65a03`. Ce timeout était dû à l'absence de saisie propriétaire dans
le délai, pas à une régression du correctif ; l'écho et `termios` ont été
restaurés malgré ce timeout.

**Passe propre de reprise A1**, avec `sudo -k`, `sudo -n -v` rc 1, prompt natif
et saisie interactive du propriétaire :

- commande : `scan --target 192.168.57.7 --yes`
- sortie réelle : `Découverte terminée — 1 hôte(s) actif(s) trouvé(s).`,
  `discover [OK]`, `tcp_scan [OK] 1/1 hosts scanned`,
  `udp_scan [OK] 1/1 hosts scanned`, `RÉSULTAT : SUCCESS`
- session : `session-7ab08298`, `discover_status=OK`, `status=completed`
- persistance isolée : `uid=1000`, `gid=1000`, mode `0644` ;
  6 findings de sécurité + 1 observation d'inventaire annoncés ; 7 entrées
  `findings` en base isolée ; `scan_outcomes` : `tcp_scan` `completed`
  (`open_ports=3`), `udp_scan` `completed` (`open_ports=1`) ;
  `scan_run_details` : 2 lignes, `returncode=0`, `timed_out=0`, `cancelled=0`
- terminal : prompt vu avec `ECHO` désactivé par `sudo`, égalité `termios`
  après la commande, puis `doctor --help` écho + exécution vérifiés.

### A2 — réseau `192.168.57.0/24`

- commande : `scan --target 192.168.57.0/24 --yes`
- prompt natif `[sudo] password for anonymous:` visible, saisie propriétaire,
  puis succès :
  - `Découverte terminée — 4 hôte(s) actif(s) trouvé(s).`
  - `discover [OK] 4 host(s) found`
  - `tcp_scan [OK] 4/4 hosts scanned`
  - `udp_scan [OK] 4/4 hosts scanned`
  - `RÉSULTAT : SUCCESS`
- session : `session-0cd7cea8`, `discover_status=OK`, `status=completed`
- persistance isolée : `uid=1000`, `gid=1000`, mode `0644` ;
  26 findings de sécurité + 4 observations d'inventaire annoncés (30 entrées
  `findings` en base) ; `scan_outcomes` : 8 lignes `completed` pour les 4 hôtes
  (TCP et UDP) ; 8 lignes `scan_run_details` avec `returncode=0`, aucune
  annulation/timeout.
- Les mentions existantes `Preuve udp_scan … : non certifiée (incomplete)` sont
  celles du mécanisme de preuve du produit et n'empêchent pas le statut global
  `SUCCESS` ; elles n'ont pas été modifiées.

### A3 — `auto_scan --target 192.168.57.7 --yes`

- sortie réelle : découverte `1 hôte(s) actif(s) trouvé(s)`, `discover [OK]`,
  `tcp_scan [OK] 1/1`, `udp_scan [OK] 1/1`, puis enrichissement
  `services_detection [OK] 1/1 hosts enriched`,
  `os_detection [OK] 1/1 OS detected`, `RÉSULTAT : SUCCESS`
- session : `session-0670cb2d`, `discover_status=OK`, `status=completed`
- persistance isolée : `uid=1000`, `gid=1000`, mode `0644` ;
  6 findings de sécurité + 1 observation d'inventaire annoncés ; base isolée
  avec 7 entrées `findings` ; `scan_outcomes` : `os_detection`,
  `services_detection`, `tcp_scan`, `udp_scan` tous `completed` ;
  `scan_run_details` : 3 lignes (`services_detection`, `tcp_scan`, `udp_scan`),
  `returncode=0`, `timed_out=0`, `cancelled=0`.

### B1 — écho et commande après chaque scan

Après chacun des scans A1 (reprise), A2, A3 et B3, le harnais PTY a saisi
`doctor --help` : la commande a été **échoée**, exécutée (sortie d'aide), et
l'état `termios` était exactement égal à la référence après chaque opération.
Les journaux complets sont dans
`/tmp/opencode/netlab-real-validation/segments/` et
`/tmp/opencode/netlab-real-validation-a1-retry/segments/`.

---

## 6. Cas d'erreur et timeout lié

Le scénario réel B2 (voir rapport indépendant
`NETLAB-TERMINAL-ECHO-RESTORE-01-REPORT.md`) a tué volontairement un vrai
`sudo nmap -sn -PR -n -oX - 192.168.57.7` en attente de mot de passe après un
timeout de production de 2 s, sans saisir de mot de passe. Le terminal a été
restauré exactement (`B2_TERMIOS_EXACT=True`), l'entrée suivante a été échoée et
relue, et la commande suivante s'est exécutée. Cela confirme que le correctif A
n'a pas déplacé le problème vers une régression d'état terminal.

---

## 7. Commandes et état Git

```bash
# Base et commits
git rev-parse 9cf74165398760f2624c8585bd1c49b7ce790ce4
# 9cf74165398760f2624c8585bd1c49b7ce790ce4
git show --stat --oneline 9edfc22b6cb8fe959ce18f8d7be43fd832a763b2
# commit A uniquement : recon/device_fingerprint.py + 3 fichiers de tests
git diff --check 9cf7416..HEAD
```

- Aucun rebase, aucun merge/cherry-pick vers `a4-arena`.
- Le workspace principal contenait déjà des modifications suivies et des fichiers
  non suivis non liés à cette mission ; il n'a pas été modifié par cette mission.
- Le commit A ne contient que le correctif DISCOVER et ses tests.

### Régressions complémentaires

- `pytest tests/test_netlab_discover_sudo_prompt.py tests/test_netlab_discover_arp_os_separation.py tests/test_device_fingerprint.py tests/test_scan_sudo.py tests/test_cli_coherence.py -q` : **197 passed**, exit 0.
- Suites liées au terminal du commit B : **16 passed** (`test_terminal_state.py`, `test_repl_terminal_state.py`) et **116 passed** sur les suites de régression terminal/processus/scan.
- Suite complète : résultat exact à insérer après terminaison (voir section 9).

---

## 8. Impact documentaire

- `recon/device_fingerprint.py` : comportement et commentaire mis à jour ;
  message statique conservé.
- `tests/*` : attentes de progression ajustées, nouveaux tests PTY ajoutés.
- `docs/IMPLEMENTATION-TRACKING.md` et `docs/MASTER-REFERENCE.md` : non modifiés
  par cette mission ; aucune nouvelle décision produit. Les documents de suivi
  restent à la décision du propriétaire.
- Le présent rapport est une pièce de communication indépendante ; aucun autre
  document `agent-exchange/` existant n'a été modifié.

---

## 9. Réserves et verdict

1. **Suite complète :** `4747 passed, 10 failed, 2 skipped` (42 min 09 s sous
   forte charge I/O) ; les 10 échecs sont triés en section 3 : 1 test ajouté au
   commit B corrigé dans `eb91cff`, 4 tests sensibles à `NO_COLOR=1` reproduits
   sur la base, 3 tests `sxag` préexistants ou liés au worktree imbriqué, 2
   tests `sentinel_lifecycle` dus au timeout de 12 s sous charge et rejoués
   verts isolément.
2. **Validation terrain limitée au laboratoire autorisé** `192.168.57.0/24`,
   sous `HOME` isolé ; aucune donnée réelle `~/.netlab` n'a été touchée par le
   harnais. La reproduction exige une saisie interactive du propriétaire au
   prompt natif `sudo`, volontairement non automatisée.
3. **Premier essai A1 :** timeout de 300 s dû à l'absence de saisie dans le
   délai ; la reprise propre avec authentification fraîche a réussi. Aucun
   échec de découverte n'a été observé après saisie.
4. **Portée :** le correctif cible le spinner DISCOVER ; aucun autre timeout,
   mode de scan, comportement `sudo` ou schéma de persistance n'a été modifié.
5. **Intégration :** branche non fusionnée dans `a4-arena` ; le propriétaire
   décide de l'intégration et de la mise à jour éventuelle du tracking.
6. **Contrôles non exécutés :** `mypy`, `ruff`, `pylint` absents du venv
   (`NOT PERFORMED`), aucune installation effectuée ; aucun scan hors du
   laboratoire autorisé.

**Verdict technique : `PASS WITH RESERVATIONS`** — correctif ciblé, preuves PTY
et validations réelles A1/A2/A3 réussies, régressions ciblées vertes et échecs
de la suite complète triés sans masquer les limites ; les réserves ci-dessus,
dont l'absence d'intégration et les contrôles non exécutés, restent soumises à
la revue et à la décision du propriétaire.
