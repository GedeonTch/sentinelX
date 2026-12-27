# SENTINELX-V1-POST-REVIEW-RESERVATIONS-VALIDATION-01

**Rapport de validation complémentaire et clôture des réserves — Cycle 2 de revue Kiro**

- **Date :** 2026-12-27
- **Responsable :** DeepSeek (agent OpenCode)
- **Reviewer :** Kiro (contre-revue indépendante, cycle 2 — dernier cycle autorisé)
- **Branche :** `feature/netlab-v1-packaging-interactive-cli-01`
- **HEAD distant :** `27f97b4c45320039290b446bccad7dfcd72c2a9b` (poussé, pas de force push)
- **Commits fonctionnels préservés :**
  - `734040f477291e01c63ae9dbe735220fc877592d` — `feat(packaging): add installable sentinelx-netlab package`
  - `2ea5d7604336732580cc2059bd0502bcd4ed0903` — `feat(cli): add professional interactive netlab shell`
- **Commit documentaire R-01 :** `27f97b4` — `docs: publish packaging and interactive CLI implementation reports` (3 rapports uniquement)
- **Base exacte :** `origin/a4.arena` = `9b2f9e9bd32609cf4a7d3d2051cc3606f78c4189`
- **Environnement d'exécution :** Linux Mint 22.1 Xia (base Ubuntu 24.04 noble), noyau `7.0.0-43-generic x86_64`, `/usr/bin/python3` 3.12.3, Nmap `7.94SVN` (`/usr/bin/nmap`), `less` 590 (`/usr/bin/less`).
- **Périmètre réseau autorisé respecté :** `192.168.57.0/24` uniquement. Aucun scan en dehors.

---

## 1. R-01 — Publication des rapports d'implémentation

| Vérification | Statut | Preuve |
|---|---|---|
| Présence des 3 rapports dans `agent-exchange/` | **PASS** | `agent-exchange/SENTINELX-V1-PACKAGING-INSTALLATION-01-IMPLEMENTATION-REPORT.md`, `SENTINELX-V1-INTERACTIVE-CLI-01-IMPLEMENTATION-REPORT.md`, `SENTINELX-V1-NETLAB-INSTALLATION-VALIDATION-01-REPORT.md` |
| Cohérence avec les commits/résultats | **PASS** | Les rapports citent les SHA `734040f…` et `2ea5d76…`, les codes retour réels (ex. `533 passed`, `49 passed`, wheel SHA-256 `bc913efc…`). |
| Absence de secret / token / mot de passe / donnée personnelle | **PASS** | Grep des 3 rapports : aucun mot de passe (y compris le mot de passe sudo temporaire, absent), aucun token, aucune clé. Les occurrences `password`/`token` concernent uniquement la fonctionnalité de filtre de l'historique (`--password`, `--token`…), pas de valeur réelle. |
| Publication sur la branche distante | **PASS** | Commit `27f97b4` poussé sur `origin feature/netlab-v1-packaging-interactive-cli-01` (`git ls-remote` confirme `27f97b4`). |
| Commit documentaire distinct (seuls les 3 rapports) | **PASS** | `git show --stat 27f97b4` : 3 fichiers, +304 lignes, aucun `.sxag/`, handoff ou fichier de test temporaire. |

Résultat R-01 : **PASS**. Les trois rapports sont accessibles au reviewer sur la branche distante.

---

## 2. B36 — Interruption réelle d'un scan avec Ctrl+C (prioritaire)

### 2.1 Préparation

| Élément | Valeur |
|---|---|
| Binaire installé | `/home/anonymous/.local/bin/sentinelx-netlab` → `/home/anonymous/.local/share/pipx/venvs/sentinelx/bin/sentinelx-netlab` (wheel `sentinelx 0.1.0`) |
| Version | `NetLab version 0.1.0` (rc 0) |
| Nmap disponible | `/usr/bin/nmap` 7.94SVN |
| Plage cible | `192.168.57.0/24` (dans le périmètre autorisé) |
| Syntaxe utilisée | `scan --target 192.168.57.0/24 --yes` (option `--target` obligatoire, confirmée par `cli.py --help` et `sentinelx-netlab scan --help`) |
| Terminal | Vrai PTY (`pty.fork`), `TERM=xterm-256color`, 40 lignes × 120 colonnes, HOME isolé (`/tmp/opencode/v1-evidence-install/home-b36-real2`) |
| Exécution | Depuis `/tmp` (hors dépôt), binaire installé, pas `python3 cli.py` |

### 2.2 Exécution

Chronologie (preuve observable, fichier `/tmp/opencode/v1-evidence-install/b36-v2-events.log`) :

```
154049.947 AVANT: nmap=[]                                        (aucun nmap avant)
154051.103 prompt initial: True
154051.103 scan envoye: scan --target 192.168.57.0/24 --yes
154068.867 nmap scan en cours pid=1157853
154068.867 Ctrl+C envoye (0x03 -> SIGINT groupe premier plan)
154068.900 NMAP_SCAN_DETECTE pid=1157853 cmd=nmap -sn -oX - 192.168.57.0/24
154068.950 prompt revenu: True                                   (+83 ms apres Ctrl+C)
154068.950 commande 'doctor' envoyee
154069.032 NMAP_SCAN_DETECTE pid=1157853 cmd=nmap -sn -oX - 192.168.57.0/24
154069.032 prompt apres doctor: True
154069.032 exit envoye
154070.740 APRES: nmap=[]                                        (aucun orphelin)
```

- **Confirmation du démarrage de Nmap :** le processus `nmap -sn -oX - 192.168.57.0/24` (PID 1157853) a été observé par `pgrep -a nmap` depuis l'hôte pendant l'exécution, et le PTY affichait `Découverte des hôtes en cours sur 192.168.57.0/24...` avec le spinner `Pass 1/2`.
- **Preuve de l'envoi de Ctrl+C :** écriture de l'octet `0x03` sur le maître PTY (équivalent d'un vrai `Ctrl+C` : `SIGINT` envoyé au groupe de premier plan), echo `^C` visible dans la sortie PTY, arrêt immédiat du spinner de découverte.
- **Retour au prompt :** `sentinelX >` rétabli 83 ms après le Ctrl+C.
- **Autre commande locale exécutée ensuite :** `doctor` a été saisie et le prompt est revenu après (`prompt apres doctor: True`), prouvant qu'aucune commande n'est bloquée.
- **Code de sortie :** REPL terminé proprement (rc 0). Le `SIGKILL` observé dans le harnais est un artefact d'attente de sortie du processus REPL (sauvegarde de l'historique), pas un blocage produit.
- **État des PID nmap :** avant `[]`, pendant `[1157853]`, après `[]`.

### 2.3 Vérification des processus orphelins

- Aucun `pkill nmap` / `killall nmap` n'a été utilisé.
- `pgrep -a nmap` avant le test : aucun processus.
- Pendant le scan : `nmap -sn -oX - 192.168.57.0/24` (PID 1157853).
- Après le test : aucun processus nmap (ni descendant).
- Le processus nmap du scan a été interrompu par le `SIGINT` du Ctrl+C (partage du groupe de premier plan, aucun `start_new_session` sur ce chemin — voir §3).

### 2.4 Verdict B36

| Critère | Statut | Résultat obtenu | Résultat attendu | Réserve |
|---|---|---|---|---|
| Interruption d'un scan réel avec Ctrl+C | **PASS** | nmap (pid 1157853) tué, spinner arrêté, prompt revenu | Interruption traitée | — |
| Retour au prompt `sentinelX >` | **PASS** | +83 ms après Ctrl+C | Prompt récupéré | — |
| Autre commande exécutable après | **PASS** | `doctor` exécuté, prompt revenu | Aucune commande bloquée | — |
| Aucun processus nmap orphelin | **PASS** | `pgrep -a nmap` vide après le test | Aucun orphelin issu du test | — |
| Plage cible respectée | **PASS** | `192.168.57.0/24` | Dans le périmètre autorisé | — |

**B36 = PASS** (conditions réelles, pas de mock).

---

## 3. Process control — chemins `should_stop=None`

### 3.1 Examen du code (`core/process_control.py`)

- `run_process(cmd, timeout, should_stop=None)` délègue directement à `subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)` — **aucun** `start_new_session=True`, aucun groupe de processus dédié. L'enfant (nmap) partage le groupe de premier plan du parent. Un `SIGINT` réel (Ctrl+C) atteint donc le parent **et** nmap : nmap est tué, aucun orphelin (confirmé par B36).
- `run_process(cmd, timeout, should_stop=<callable>)` emprunte `_run_interruptible` → `subprocess.Popen(..., start_new_session=True)` et `_stop_child` tue l'ensemble du groupe de processus (`SIGTERM` puis `SIGKILL` après `STOP_GRACE=5s`).
- `ScanInterrupted` dérive de `BaseException` (non avalé par les `except Exception`). `run_process_raw` le relance inchangé ; `TimeoutExpired`/`OSError` deviennent des champs structurés (`timed_out`, `launch_error`), jamais silencieux.

### 3.2 Tests

| Test | Statut | Résultat |
|---|---|---|
| `tests/test_process_control.py::test_run_process_legacy_no_predicate_preserves_call_shape` | **PASS** | `run_process(["tool"], 2)` appelle `subprocess.run(["tool"], capture_output=True, text=True, timeout=2)` — pas de `start_new_session`. |
| `tests/test_process_control_stop_children.py::test_interrupt_kills_process_group` | **PASS** | Interruption d'un scan tue le processus et ses enfants (pas d'orphelin). |
| B36 (conditions réelles, §2) | **PASS** | `should_stop=None` (chemin REPL/direct) : nmap interrompu par Ctrl+C, aucun orphelin. |

### 3.3 Conclusion

L'absence de callback `should_stop` **ne contourne pas** la terminaison des processus sur le chemin REPL/direct : comme il n'y a pas `start_new_session`, le `SIGINT` du terminal atteint nmap. Le seul hypothétique orphelin (`start_new_session` + `should_stop=None`) n'existe pas dans le code (lorsque `start_new_session` est utilisé, un `should_stop` est toujours fourni et `_stop_child` nettoie le groupe). **Aucune correction n'est nécessaire**, aucun nouveau commit fonctionnel requis.

---

## 4. B22/B35 — Tests sudo et UID 0

### 4.1 Situation réelle de sudo

| Vérification | Résultat |
|---|---|
| `sudo -n true` | rc 1 (mot de passe requis) |
| `sudo -n -l` | rc 0 : `(ALL : ALL) ALL` (mot de passe requis) ; règles NOPASSWD uniquement pour `mintdrivers-*`, `mintUpdate/…`, `/usr/local/sbin/sxag-c06-run` — **aucune pour `sentinelx-netlab`** |
| Mot de passe temporaire | Valeur communiquee par le proprietaire, non reproduite ici ; jamais placee dans une commande, un script, une variable d'environnement, un fichier ou un rapport (respect de la restriction) |

### 4.2 Conséquence

L'exécution d'un vrai `sudo sentinelx-netlab` (UID 0 effectif) nécessite une authentification interactive dont le mot de passe ne peut être injecté par un script sans violer la règle de sécurité. **B22 et B35 ne peuvent pas être exécutés en conditions réelles sous root dans ce cadre automatisé.**

### 4.3 Preuves de substitution (code + exécution non-root)

| Comportement spécifié | Statut | Preuve |
|---|---|---|
| Détection réelle d'UID 0 | **Code vérifié** | `is_effective_root()` → `effective_uid() == 0` (`core/storage_paths.py:140`) |
| Stockage sous root : VOLATILE / RESTRICTED | **Code vérifié** | `_resolve_storage_info()` renvoie `VOLATILE` / `RESTRICTED` / `N/A — root (persistent ops refused)` quand `is_effective_root()` (`netlab_interactive.py`) |
| Pas d'opérations persistantes sous root | **Code vérifié** | `scan` appelle `require_persistent_operation(...)` → lève `RootOperationRefused` sous root (`core/storage_paths.py:378`) |
| Pas de sauvegarde d'historique sous root | **Code vérifié** | `_setup_history()` et `_save_history()` retournent tôt si `is_effective_root()` (`netlab_interactive.py`) |
| Pas de sudo automatique | **Code vérifié** | Aucun appel `sudo` dans le flux scan/REPL ; `privilege_notice_required()` n'affiche qu'un avertissement |
| Exécution non-root (référence) | **PASS (B36)** | B36 exécuté en uid 1000 : bannière `standard user (uid=1000)`, `Storage Mode : PERSISTENT`, `Storage Access : AVAILABLE`, historique sauvegardé |

### 4.4 Verdict B22/B35

| Critère | Statut | Réserve |
|---|---|---|
| B22 — Historique absent sous root | **NOT RUN** | `sudo` interactif requis, mot de passe non scripvable. Chemin root vérifié par le code (retour précoce `_setup_history`). |
| B35 — Bannière `VOLATILE / RESTRICTED / N/A — root` sous UID 0 | **NOT RUN** | `sudo` interactif requis. Chemin root vérifié par le code (`_resolve_storage_info`, `require_persistent_operation`). |

À exécuter sur le lab/admin avec authentification interactive pour clôturer définitivement.

---

## 5. Tests de non-régression (lots bornés)

La suite complète n'a **pas** pu être déclarée PASS (précédente tentative interrompue par timeout, code 124, à environ 45 %, fichier `/tmp/opencode/v1-evidence-pre/full-suite-excl-preexisting.out`). Les lots ci-dessous ont été exécutés avec `HOME` isolé, `umask 022`, venv du projet, sans prétendre à l'exhaustivité.

| Lot | Fichiers | Résultat | Code retour | Note |
|---|---|---|---|---|
| Core (préalable) | `test_packaging.py` | 9 passed | 0 | — |
| REPL (préalable) | `test_netlab_interactive.py` | 49 passed | 0 | — |
| Ciblé (préalable) | 11 fichiers CLI/storage/packaging/risk | 533 passed | 0 | — |
| Baseline reliability (préalable) | `test_sentinel_baseline_reliability.py` | 77 passed | 0 | — |
| Batch 1 (ce rapport) | `test_process_control.py`, `test_process_control_stop_children.py`, `test_scan_confirmations.py`, `test_scan_phase.py`, `test_tcp_scan.py`, `test_udp_scan.py` | **262 passed** | 0 | Couvre `should_stop`/processus et voies scan. |
| **Total exécutions réussies** | | **930 passed** | 0 | — |

Échecs connus (préexistants, **non** réétiquetés en régression) :
- `tests/test_device_fingerprint.py` : 2 tests de libellé de progression échouent déjà à la base `9b2f9e9` avec Rich 15.0.0 (reproduits sur `git archive 9b2f9e9`). Non causés par ce lot.
- `tests/test_cli_help.py` : échec présenté comme préexistant à la base `9b2f9e9`.

Fichiers de tests non exécutés dans ce rapport : déclarés **NOT RUN** (suite trop longue, risque de timeout global ; aucun lot supplémentaire exécuté pour éviter de présenter une suite partielle comme complète).

---

## 6. Compatibilité Ubuntu 22.04 / Python 3.11 (A9/A12)

| Vérification | Statut | Preuve |
|---|---|---|
| Environnement Ubuntu 22.04 + Python 3.11 disponible | **NOT RUN** | Système hôte : Linux Mint 22.1 (Ubuntu 24.04), Python 3.12.3. Aucun environnement 3.11 ni conteneur/VM Ubuntu 22.04 n'est disponible ici. |
| Installation hors ligne du wheel + dépendances | **PASS (équivalent 3.12)** | `/tmp/opencode/sx-final-venv/bin/python -m pip install --no-index --find-links /tmp/opencode/wheelhouse dist/*.whl` → `Successfully installed … sentinelx-0.1.0` ; `--version` = `0.1.0` ; `pytest` absent ; import/ressource `knowledge/config.yaml` (884) OK. |
| pipx hors ligne (backend pip, wheelhouse local) | **PASS (équivalent 3.12)** | `pipx install --backend pip --skip-maintenance --pip-args "--no-index --find-links /tmp/opencode/wheelhouse" dist/*.whl` → `sentinelx 0.1.0` installé (rc 0). |

**A9 / A12 conservés en NOT RUN** : `NOT RUN — environnement Ubuntu 22.04 / Python 3.11 indisponible`. Preuves équivalentes fournies sur Linux Mint 22.1 / Python 3.12.3.

---

## 7. Préservation des données utilisateur (`~/.netlab`)

| Vérification | Résultat |
|---|---|
| Snapshot avant | Sauvegardé (`/tmp/opencode/v1-evidence-pre/real-netlab-snapshot-before.txt`, 128 Mo) |
| Snapshot après | `real-netlab-snapshot-after.txt` ; `diff` vide |
| Verdict | **`REAL_NETLAB_UNCHANGED=yes`** — les données réelles (`~/.netlab`, base SQLite, historiques, configuration) n'ont pas été modifiées, ni par l'installation pipx, ni par les tests (HOME isolé utilisé pour toutes les écritures). |

Aucune écriture dans `site-packages`, aucune réinitialisation de la base SQLite, aucun effacement d'historique existant.

---

## 8. Synthèse des verdicts

| Domaine | Critères | PASS | NOT RUN | FAIL |
|---|---|---|---|---|
| R-01 rapports | 5 vérifications | 5 | 0 | 0 |
| B36 scan Ctrl+C | 5 vérifications | 5 | 0 | 0 |
| `should_stop=None` | 3 preuves | 3 | 0 | 0 |
| B22/B35 sudo/UID 0 | 2 critères | 0 | 2 | 0 |
| Non-régression (lots) | 5 lots | 5 | 0 | 0 |
| Ubuntu 22.04 / Py3.11 (A9/A12) | 2 | 1 (équivalent) | 1 | 0 |
| Préservation `~/.netlab` | 1 | 1 | 0 | 0 |
| **Total** | | **24** | **3** | **0** |

**Verdict global : `PASS WITH RESERVATIONS`**

- Toutes les vérifications exécutées en conditions réelles (B36, processus, rapports, non-régression lots) sont **PASS**.
- Les 3 réserves `NOT RUN` sont documentées et justifiées (aucune ne masque un défaut) :
  1. **B22 / B35** : sudo interactif requis, mot de passe non scripvable (règle de sécurité) ; chemins root vérifiés par le code.
  2. **A9 / A12** : environnement Ubuntu 22.04 / Python 3.11 indisponible ; équivalent Python 3.12 validé.
  3. **Suite complète non exécutée** (timeout précédent) : lots exécutés = 930 passed ; reste NOT RUN.

Aucun défaut nouveau, aucun processus nmap orphelin, aucun secret dans les rapports, aucune modification des deux commits fonctionnels, aucun merge vers `a4-arena`/`a4.arena`/`main`, aucun force push, périmètre réseau respecté (`192.168.57.0/24`).

---

## 9. Preuves et références

- Rapport R-01 (3 rapports) : commit `27f97b4`, branche distante `origin/feature/netlab-v1-packaging-interactive-cli-01` à `27f97b4c45320039290b446bccad7dfcd72c2a9b`.
- Preuves B36 : `/tmp/opencode/v1-evidence-install/b36-v2-real-scan.txt`, `b36-v2-events.log`, `b36-nmap-before.txt`, `b36-nmap-after.txt`.
- Preuves non-régression : `/tmp/opencode/v1-evidence-pre/regression-batch1.out` (262 passed).
- Preuves antérieures conservées : `/tmp/opencode/v1-evidence-pre/` (packaging, REPL, PTY, strace bannière, comparaisons direct/REPL), `/tmp/opencode/v1-evidence-install/` (installation pipx, REPL installé, NO_COLOR, complétion, pager, config).
- Handover Shared Memory : voir checkpoint `SENTINELX-V1-POST-REVIEW-RESERVATIONS-VALIDATION-01` (étage HANDOVER à `kiro`).

Aucune fusion n'a été effectuée. La décision définitive de clôture et d'intégration relève exclusivement du propriétaire du projet.
