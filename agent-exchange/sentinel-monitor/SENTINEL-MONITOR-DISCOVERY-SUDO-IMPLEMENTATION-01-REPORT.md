# SENTINEL-MONITOR-DISCOVERY-SUDO-IMPLEMENTATION-01 — Rapport d'implémentation

**Date :** 2026-12-26  
**Repo :** `GedeonTch/sentinelX`  
**Branche dédiée :** `sentinel-monitor/discovery-sudo-implementation-01`  
**Branche d'intégration visée :** `a4-arena` (non fusionnée)  
**Rapport de conception de référence :** `agent-exchange/sentinel-monitor/SENTINEL-MONITOR-DISCOVERY-SUDO-DESIGN-01-REPORT.md` (`982a7fd`)  
**Verdict : PASS WITH RESERVATIONS** (tests simulés PASS ; validation Linux réelle avec sudo interactif et réseau L2 réel non exécutée)

---

## 1. HEAD de départ et commit final

- **HEAD de départ (`origin/a4-arena`) :** `982a7fd15a575b06f179f384be3dc117c32b2f97` (`982a7fd docs(sentinel-monitor): add SENTINEL-MONITOR-DISCOVERY-SUDO-DESIGN-01 design report`)
- **Worktree isolé :** `.worktrees/sentinel-monitor-discovery-sudo-implementation-01`
- **Branche :** `sentinel-monitor/discovery-sudo-implementation-01`
- **Commit d'implémentation et de tests :** `480cccf94bc7d7766485f4a8bb8231d5f2f6cb10` (`480cccf feat(sentinel-monitor): use privileged Nmap ARP discovery`)
- **Commit de publication du rapport :** HEAD final de la branche, ajouté au-dessus du commit d'implémentation (le hash final est visible dans `git log` et dans le message de livraison).
- **Aucune fusion** sur `a4-arena`, `main` non modifiée, branche `sco-03/review-corrections-verification-02` et ses modifications non committées non touchées.

---

## 2. Fichiers modifiés

| Fichier | Nature | Contenu |
|---|---|---|
| `recon/device_fingerprint.py` | modifié | Nouveau helper `_host_address_details(host)` et nouveau parseur `_parse_active_hosts_detailed(xml, require_complete=...)`. `_extract_mac_hostname()` réutilise le helper (plus de duplication du parsing des adresses/hostname). `_parse_active_hosts()` et `_run_nmap_ping()` historiques (non privilégié) conservés pour le pipeline. |
| `sentinel/monitor.py` | modifié | `DiscoveredHost`, `ActiveHostList`, `_never_stop`, `_run_privileged_discovery`, `_get_active_hosts` basé sur la découverte Nmap privilégiée. `check_network()` exploite les MAC du XML, marque les hôtes connus absents `NOT_OBSERVED`, force `-Pn` sur les scans TCP et conserve le fallback legacy (liste simple ou échec de découverte). |
| `sentinel/baseline.py` | modifié | `_run_nmap_ping()` passe par la découverte privilégiée. `learn_baseline()` lit IP/MAC dans le XML Nmap via `_parse_active_hosts_detailed(..., require_complete=False)` et utilise la MAC du XML (fallback `_get_arp_mac()` si MAC absente). |
| `tests/fake_nmap.py` | modifié | Ajout d'un faux `sudo` shell transparent dans `fake-bin` pour les tests de processus (interruption). |
| `tests/test_sentinel_monitor_discovery_sudo.py` | ajouté | 27 tests ciblés de la mission. |
| `agent-exchange/sentinel-monitor/SENTINEL-MONITOR-DISCOVERY-SUDO-IMPLEMENTATION-01-REPORT.md` | ajouté | Ce rapport. |
| `core/nmap_privileges.py` | **non modifié** | Mécanisme existant réutilisé tel quel. |

---

## 3. Fonctionnement avant / après

### Avant

- `sentinel/monitor.py::_get_active_hosts()` appelait `recon.device_fingerprint._run_nmap_ping()` non privilégié (`nmap -sn -oX - <cidr>`) puis `_parse_active_hosts()` qui ne gardait que les IP.
- Les hôtes locaux qui répondent uniquement en ARP étaient invisibles.
- Les hôtes connus absents du ping déclenchaient une sonde Scapy individuelle `arp_probe(ip)` par IP et par cycle, plus `_get_arp_mac(ip)` pour `mac_change`.
- Sans `CAP_NET_RAW`, Scapy retournait `ERROR` et la récupération/MAC étaient aveugles.
- La baseline utilisait le même ping non privilégié et `_get_arp_mac()` pour la MAC.

### Après

- `sentinel/monitor.py::_get_active_hosts()` appelle `_run_privileged_discovery()` qui construit la commande via `build_nmap_command(..., privileged=True)` et l'exécute via le runner Nmap existant `recon.device_fingerprint._run_nmap()`.
- Un seul parsing XML (`_parse_active_hosts_detailed`) extrait pour chaque hôte `up` : IPv4, MAC, hostname. `_extract_mac_hostname()` partage le même helper d'extraction.
- `ActiveHostList` reste une `list` d'IP (compatibilité des appelants/tests existants) et expose `.hosts` avec les enregistrements `DiscoveredHost(ip, mac, hostname)`.
- `check_network()` en mode privilégié :
  - n'exécute plus de sonde Scapy individuelle ni `_get_arp_mac()` sur le chemin normal ;
  - calcule `mac_change` uniquement à partir de la MAC du XML ; une MAC absente (`""`) signifie « inconnue » et n'est jamais comparée comme un changement ;
  - marque les hôtes connus absents de la découverte `ArpProbeStatus.NOT_OBSERVED` (les hôtes routés restent protégés par `_is_l2_direct()` dans `sentinel_manager.py`) ;
  - lance les scans TCP découverts avec `skip_host_discovery=True` (`-Pn`), car la présence est déjà établie par la passe de découverte (un hôte ARP-only ne doit pas être écarté par le scan TCP) ;
  - détecte `new_host` et `mac_change` comme avant, et laisse `sentinel_manager` produire `host_not_observed` / `host_recovered` avec la même sémantique.
- `sentinel/baseline.py` apprend la baseline via la même découverte privilégiée et récupère la MAC depuis le XML.
- **Fallback legacy conservé :** si un appelant/test mocke `_get_active_hosts()` avec une simple `list` (sans attribut `.hosts`) ou si la découverte échoue, `check_network()` garde le chemin ARP Scapy + `_get_arp_mac()` existant. En cas d'échec de découverte, le contrat `ScanFailedError` / `ScanDegradedError` existant s'applique ; zéro hôte valide (`<nmaprun>` valide, zéro hôte) retourne une `ActiveHostList` vide, distincte de `None` (échec).
- `ScanInterrupted` (`BaseException`) n'est pas capturé par `_get_active_hosts()` et se propage.

---

## 4. Commande Nmap réellement construite

Base passée à `build_nmap_command(..., privileged=True)` :

```python
["nmap", "-sn", "-PR", "-n", "-oX", "-", target_network]
```

Sur Linux non-root (UID ≠ 0), la commande retournée et exécutée est exactement :

```python
["/usr/bin/sudo", "nmap", "-sn", "-PR", "-n", "-oX", "-", "192.168.1.0/24"]
```

Sur root, non-Linux ou Windows, `build_nmap_command` retourne la commande sans préfixe (comportement existant inchangé). Aucun `sudo -S`, `sudo -E`, `shell=True`, mot de passe, `setcap` ou écriture `/etc/sudoers` n'est introduit.

---

## 5. Utilisation de sudo

- Le seul processus élevé est le processus **Nmap** de découverte : `build_nmap_command(cmd, privileged=True)` préfixe la liste par le `sudo` résolu par le mécanisme existant (`core/nmap_privileges.py`, non modifié).
- **Sentinel Monitor (Python), SQLite, baseline, événements, scans TCP** restent sous l'UID normal.
- **Chemin monitor :** `_get_active_hosts()` fournit toujours un prédicat d'arrêt (`should_stop` ou `_never_stop`) à `_run_nmap()`, ce qui utilise `core/process_control._run_interruptible()` (`Popen` avec stdout/stderr sur fichiers temporaires, **stdin non redirigé**). Le prompt natif de sudo s'affiche donc dans le terminal, le cache sudo est géré par le système (aucune durée codée en dur), et une demande d'arrêt arrête le processus enfant (`terminate()` puis `kill()`).
- **Chemin baseline :** `sentinel.baseline._run_nmap_ping()` appelle `_run_privileged_discovery(target)` sans prédicat ; `_run_nmap()` garde le chemin historique `subprocess.run(capture_output=True)` (stdin hérité, vérifié : le fd 0 de l'enfant pointe sur la même ressource que le parent). Le comportement existant des tests baseline est préservé.
- Aucun mot de passe n'est stocké ni transmis ; aucun mécanisme personnalisé de renouvellement ou de conservation du cache sudo n'a été ajouté.
- Échec de sudo (authentification refusée, absence de terminal, fichier `sudo` absent), Nmap absent, code de sortie non nul, timeout, XML malformé/incomplet : `_get_active_hosts()` retourne `None` (jamais un réseau vide), avec affichage de l'erreur et application des contrats `ScanFailedError` / `ScanDegradedError`.

---

## 6. Preuve que Sentinel Monitor et ses données restent sous l'UID normal

- Aucune modification de `core/nmap_privileges.py`, `core/user_paths.py`, `core/storage_paths.py`, `core/database.py`, des politiques DEC-05 ou des commandes credentials.
- Le code n'élève que le sous-processus Nmap via la liste `sudo nmap ...` ; le processus Python n'est jamais relancé ni exécuté sous sudo.
- Test ciblé `test_only_discovery_nmap_uses_sudo_and_python_uid_is_unchanged` : vérifie que la commande de découverte commence par `/usr/bin/sudo`, que la commande TCP Nmap n'utilise pas `sudo`, et que `os.geteuid()` ainsi que `storage_paths.effective_uid()` sont inchangés avant/après.
- Suites de garanties exécutées : `tests/test_scan_sudo.py` (37 tests : refus root, DEC-05 credentials, stockage utilisateur, non-élévation du ping public), ainsi que `tests/test_user_paths.py`, `tests/test_database_paths.py`, `tests/test_storage_paths.py`, `tests/test_creds_security.py` (**70 passed**).
- Les données SQLite et `~/.netlab/sentinel/` restent écrites par le processus Python sous l'UID normal ; le sous-processus Nmap n'écrit que sur stdout/tempfiles du processus parent.

---

## 7. Tests exécutés et résultats

Environnement : Linux, UID 1000 `anonymous`, Python 3.12.3 (venv `/home/anonymous/sentinelX/venv`), HOME temporaire, `umask 022`, `core/nmap_privileges.py` inchangé.

### 7.1 Tests ciblés (nouveaux)

`tests/test_sentinel_monitor_discovery_sudo.py` — **27 passed**.

| Exigence | Test(s) ciblé(s) |
|---|---|
| Construction de la commande | `test_discovery_command_is_exact_and_uses_existing_elevation` |
| Élévation | `test_discovery_command_is_exact_and_uses_existing_elevation`, `test_only_discovery_nmap_uses_sudo_and_python_uid_is_unchanged` |
| Identité du processus principal | `test_only_discovery_nmap_uses_sudo_and_python_uid_is_unchanged` |
| Parsing XML IP/MAC/hostname | `test_xml_parser_returns_ip_mac_and_hostname_in_one_pass` |
| Nouveau hôte / changement MAC | `test_new_host_and_mac_change_use_nmap_xml_without_scapy` |
| Hôte connu sans réponse IP classique (ARP) | `test_known_host_without_classic_ip_answer_is_recovered_via_arp` |
| MAC absente | `test_absent_mac_in_xml_is_never_a_mac_change` |
| Sudo refusé / absence TTY | `test_refused_authentication_or_missing_tty_is_explicit_failure`, `test_missing_sudo_binary_fails_without_running_nmap` |
| XML invalide/incomplet | `test_malformed_or_incomplete_xml_is_rejected`, `test_malformed_or_incomplete_xml_is_failed_discovery` |
| Zéro hôte valide distinct de l'échec | `test_valid_zero_host_answer_is_distinct_from_discovery_failure`, `test_empty_valid_xml_is_zero_hosts_not_failure` |
| Timeout | `test_timeout_is_explicit_failure_not_empty_network` |
| Interruption / arrêt du processus enfant | `test_scan_interrupted_propagates_through_discovery`, `test_interruption_kills_discovery_child_process` |
| `host_not_observed` / `host_recovered` | `test_absent_known_host_and_recovery_keep_host_transition_semantics` |
| Baseline MAC XML | `test_baseline_learning_uses_privileged_discovery_and_xml_mac` |
| Non-régression commande/erreurs | `test_non_zero_exit_discards_stdout_xml`, `test_missing_nmap_is_explicit_failure` |

### 7.2 Non-régression pertinente

Commande exécutée :

```bash
python -m pytest --tb=short -q \
  tests/test_sentinel_monitor.py \
  tests/test_sentinel_arp_probe.py \
  tests/test_sentinel_manager.py \
  tests/test_sentinel_stop_during_scan.py \
  tests/test_scan_sudo.py \
  tests/test_device_fingerprint.py \
  tests/test_sentinel_baseline.py \
  tests/test_sentinel_baseline_reliability.py \
  tests/test_baseline_evidence.py \
  tests/test_c3_port_states.py \
  tests/test_target_validation.py \
  tests/test_scan_confirmations.py \
  tests/test_sentinel_persistence.py \
  tests/test_sentinel_persistence_fix.py \
  tests/test_sentinel_netid.py \
  tests/test_sentinel_monitor_discovery_sudo.py
```

**Résultat final : `562 passed, 2 warnings in 546.65s (0:09:06)`, code de sortie `0`** (journal : `/tmp/sentinelx-regression-final.log`). Les 2 warnings sont des `DeprecationWarning` préexistants dans `detect/tcp_scan.py:297`, sans lien avec cette mission.

Suites individuelles déjà vérifiées pendant la mise au point : `test_sentinel_monitor.py` 35 passed, `test_sentinel_arp_probe.py` 21 passed, `test_sentinel_stop_during_scan.py` 17 passed, `test_scan_sudo.py` 37 passed, `test_device_fingerprint.py` 63 passed.

**Échec détecté puis corrigé :** `tests/test_sentinel_baseline_reliability.py::TestB7PingFailures::test_unexpected_programming_error_is_not_masked` échouait parce que `_run_privileged_discovery()` imposait le runner interruptible `Popen` même sans prédicat, alors que la baseline doit conserver le chemin historique `subprocess.run` (patché par ce test). Correction : le prédicat de repli `_never_stop` est maintenant fourni uniquement par `_get_active_hosts()` (monitor) ; `_run_privileged_discovery()` transmet `should_stop` tel quel, donc la baseline sans prédicat garde `subprocess.run`. Après correction : `test_sentinel_monitor_discovery_sudo.py` + `TestB7PingFailures` = **30 passed**.

### 7.3 Garanties UID / stockage / credentials

`tests/test_user_paths.py`, `tests/test_database_paths.py`, `tests/test_storage_paths.py`, `tests/test_creds_security.py` — **70 passed**.

### 7.4 Nature des tests

- Tests **simulés** : mocks de `run_process`, faux XML Nmap, faux binaires `nmap`/`sudo` dans `tests/fake_nmap.py`, appels à `_compute_host_transitions()` et SQLite temporaire.
- Aucun scan réel de `192.168.1.0/24` n'a été lancé. Aucun prompt sudo interactif réel n'a été validé.
- Une exécution non voulue via le vrai `sudo` système s'est produite dans le test baseline défaillant avant correction ; l'environnement de test a refusé sudo immédiatement (`sudo: The "no new privileges" flag is set...`), Nmap n'a pas été lancé et la découverte a échoué explicitement, sans réseau vide. Après correction, ce test passe par le mock `subprocess.run` attendu.

---

## 8. Réserves

1. **Validation sudo réelle non exécutée :** le prompt natif, la réutilisation du cache, son expiration et le refus en absence de TTY ne sont couverts que par simulation et par inspection du chemin d'exécution (`Popen` sans redirection stdin + prédicat d'arrêt pour le monitor ; `subprocess.run` à stdin hérité pour la baseline). Validation sur un poste Linux réel avec terminal requise.
2. **Validation réseau L2 réelle non exécutée :** récupération MAC depuis le XML Nmap réel, hôte ARP-only, nouveau hôte et changement MAC sur un vrai segment Ethernet restent à confirmer en laboratoire (réseau isolé, pas `192.168.1.0/24`).
3. **Réseaux routés :** `-PR` est demandé pour tous les CIDR, conformément à la conception. Nmap moderne traite `-PR` comme ARP implicite pour le segment local et conserve ses sondes IP par défaut pour les cibles routées ; aucune régression de commande n'a été introduite. Les MAC absentes du XML pour un hôte routé ne sont jamais interprétées comme un changement MAC. Ce comportement repose sur la documentation/version Nmap (7.94SVN présente sur la machine) et mérite une vérification sur une topologie routée réelle.
4. **Tests d'interruption :** l'arrêt du processus enfant est prouvé avec le faux `nmap` (PID suivi et vérifié mort) ; l'arrêt d'un vrai `sudo nmap` pendant le prompt ou pendant un scan réel n'a pas été testé.
5. **Machines sans TTY / services :** le chemin d'échec explicite est couvert par les codes de retour sudo/nmap et par les tests simulés ; un lancement réel en service/cron n'a pas été testé.

---

## 9. Points nécessitant une validation Linux réelle

1. Lancer Sentinel Monitor depuis un terminal sur un réseau de laboratoire isolé, vérifier le prompt sudo au premier cycle puis l'absence de prompt pendant le cache, puis le nouveau prompt après expiration.
2. Tester refus de mot de passe, absence de TTY (`setsid`/service), sudo absent et Nmap absent : vérifier message explicite, aucun hôte inventé, aucun événement `host_not_observed`/`host_recovered` erroné.
3. Tester Ctrl+C / `should_stop` pendant le prompt sudo et pendant la découverte : vérifier l'arrêt propre du processus `sudo nmap` et la propagation de `ScanInterrupted`.
4. Sur un réseau Ethernet de laboratoire : vérifier MAC dans le XML, détection `new_host`, `mac_change`, hôte ARP-only (répond en ARP sans ICMP), et absence de faux `mac_change` quand la MAC n'est pas dans le XML.
5. Après plusieurs cycles, vérifier que le processus Python, SQLite et `~/.netlab/sentinel/` restent détenus par l'UID utilisateur normal, et que `sudo netlab sentinel monitor start` reste refusé.
