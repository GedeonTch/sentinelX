# NETLAB-DISCOVER-ARP-AND-OS-SEPARATION-01 — Rapport de correction D1/D2

**Mission :** corriger D1 (découverte ARP privilégiée sur réseau IPv4 directement connecté) et D2 (séparer DISCOVER de la détection OS `-O`) sur une branche isolée.
**Branche :** `netlab/discover-arp-os-separation-01`
**Base :** `origin/a4-arena` `070e77856aa98dd2fd2858f93af58f606dc48597` (`docs(netlab-scan): close NETLAB-SCAN-VALIDATION-DEFECTS-INTEGRATION-AND-CLOSURE-01`)
**Worktree :** `/home/anonymous/sentinelX/.worktrees/netlab-discover-arp-os-separation-01`
**Date :** 2026-12-26
**Verdict :** **`PASS WITH RESERVATIONS`** — code, tests et documentation livrés sur la branche isolée ; **validation réelle sudo/ARP interactive sur `192.168.1.0/24` non exécutée** et déclarée `NOT VERIFIED`.

---

## 1. Diagnostic initial

### D1 — Découverte sans ARP privilégiée sur le réseau local

- `fingerprint()` construisait la découverte avec `nmap -sn` non privilégié ; aucun `-PR` n'était demandé et l'élévation éventuelle ne couvrait pas la découverte ARP.
- Sur un réseau IPv4 directement connecté, Nmap a besoin de privilèges pour lire les réponses ARP et donc pour extraire les adresses MAC : sans cela, la découverte est incomplète ou échoue silencieusement.
- `core/nmap_privileges.py` ne déclarait que `-sS`, `-sU`, `-O` ; le flag `-PR` n'était ni déclaré privilégié ni annoncé dans `PRIVILEGED_NMAP_NOTICE`.
- Une indisponibilité ou un refus de `sudo` ne produisait pas systématiquement un échec explicite de la découverte.

### D2 — Détection OS automatique couplée à DISCOVER

- `fingerprint()` appelait automatiquement `_run_nmap_os()` après la découverte et affichait une progression « Pass 2/2 — Identification du système ».
- Un timeout ou un échec OS pouvait dégrader le statut DISCOVER ou masquer des hôtes découverts ; `FingerprintFindings` portait `os_detection_failures` et `cli.py` transformait DISCOVER en `partial`.
- L'identification OS n'est pourtant une passe explicite (`netlab scan --os`, acceptation du prompt `-O` de `auto_scan`) avec un timeout fixe de 60 s.

---

## 2. Référence technique Sentinel Monitor

Référence consultée : `origin/a4.arena` (`1305b788f37323c7e2b4dbfdd420b2b87c89f584`), utilisée **uniquement comme référence technique**, sans fusion ni modification de cette branche.

- `sentinel/monitor.py::_classify_host()` décide du caractère local via `ip route get` : une route directe sans `via`, avec `dev` et `src` cohérents, est classée `l2_direct`.
- `origin/a4.arena:recon/device_fingerprint.py` sépare l'extraction détaillée des hôtes actifs (`_host_address_details()` / `_parse_active_hosts_detailed()`) pour récupérer IP, MAC et hostname depuis le XML Nmap.
- Ces éléments ont inspiré la sémantique « local uniquement si la cible est directement connectée » et l'extraction XML, mais l'implémentation locale reste dans le dépôt cible sans reprendre `origin/a4.arena` tel quel.

---

## 3. Choix de classification locale / distante

### 3.1 Décision de localité (D1)

La classification est pure et sans sous-processus :

- lecture de `/proc/net/route` (routes IPv4, décodage little-endian) et de `/sys/class/net/<iface>/operstate` ;
- une route est directe si elle est `UP`, sans `RTF_GATEWAY`, sans passerelle, avec une interface non `down` et hors `lo`/loopback ;
- une cible IPv4 est locale **seulement** si son CIDR (adresse seule, réseau CIDR ou plage) est entièrement contenu dans une route directe locale ;
- excluent donc `-PR` : cible routée/distante, IPv6, hostname, simple adresse RFC1918 non rattachée à une route directe, et supernet débordant la route directe.

Conséquence : une adresse RFC1918 n'est jamais suffisante pour forcer ARP ; la décision dépend de la topologie réelle de l'hôte.

### 3.2 Commandes construites

- **Cible IPv4 locale :** `build_discovery_command(target)` appelle `build_nmap_command` avec `privileged=True` ; sur Linux non root, argv construit :
  `['/usr/bin/sudo', 'nmap', '-sn', '-PR', '-n', '-oX', '-', target]`.
  Seul le processus Nmap est élevé via `sudo` ; ni l'application ni Python/SQLite n'est lancé en root. Aucun `sudo -S`, aucun mot de passe stocké.
- **Cible routée/distante, IPv6 ou hostname :** `nmap -sn -oX - <target>`, sans `sudo` et sans `-PR`.
- **Échec `sudo` :** `SudoUnavailable` est propagée par `_run_nmap_ping` avec un message explicite contenant « sudo » et « ARP », sans lancer Nmap ; `fingerprint()` échoue en `DiscoveryFailed` et `discovery_with_context()` marque le contexte `FAILED`/non certifié (`active_ips=[]`, `coverage_certified=False`) — jamais de faux succès vide.
- **Extraction XML :** parseur permissif (sans exiger `<runstats>`), extraction IP/MAC/hostname ; XML invalide ⇒ `DiscoveryFailed`, XML valide vide ⇒ liste vide légitime.
- **Evidence :** `fingerprint()` réécrit `finding.evidence.command` avec la commande de découverte effective (locale avec `-PR -n`, distante sans) sans changer la signature `_parse_host()`.

### 3.3 Séparation DISCOVER / OS (D2)

- `fingerprint()` n'appelle jamais `_run_nmap_os()`, ne construit aucun `-O` et n'affiche plus de progression « Pass 2/2 — Identification du système ».
- Les hôtes découverts sont conservés avec `service_version == ""` ; aucun OS n'est inventé.
- `FingerprintFindings` reste une sous-classe de `list` mais ne porte plus `os_detection_failures` ; `cli.py` marque DISCOVER `ok` dès qu'il y a des hôtes, indépendamment de l'OS.
- `run_os_detection()` reste le wrapper public de `_run_nmap_os()` : timeout fixe 60 s non configurable, retour `None` sans exception, message dédié si `sudo` indisponible.
- `netlab scan --os` et le parcours explicite `auto_scan` restent opérationnels :
  - `auto_scan` sans acceptation : aucun appel Nmap `-O` ;
  - `auto_scan` avec acceptation (y compris `auto_scan --yes`) : une seule passe OS explicite par hôte actif, après le scan standard ;
  - scan standard : aucun `-O`.
- Documentation module `recon/README.md` réécrite en conséquence.

---

## 4. Fichiers modifiés

| Fichier | Nature |
|---|---|
| `recon/device_fingerprint.py` | D1/D2 : classification routes directes IPv4, commande de découverte privilégiée locale, échecs `sudo` explicites, extraction IP/MAC/hostname, suppression de l'OS automatique et de `os_detection_failures`, preuve `evidence.command` |
| `core/nmap_privileges.py` | `PRIVILEGED_NMAP_FLAGS` ajoute `-PR` ; `PRIVILEGED_NMAP_NOTICE` et docstring mis à jour |
| `cli.py` | Suppression de la logique `os_detection_failures` ; DISCOVER `ok` avec hôtes ; `auto_scan`/`--os` conservés |
| `recon/README.md` | Documentation de la passe DISCOVER/ARP et de la séparation OS explicite |
| `tests/test_netlab_discover_arp_os_separation.py` | Nouveau : 37 tests dédiés D1/D2 |
| `tests/test_device_fingerprint.py` | Adaptation des tests à la découverte sans OS automatique |
| `tests/test_cli_coherence.py` | Adaptation des tests du pipeline DISCOVER |
| `docs/IMPLEMENTATION-TRACKING.md` | Section de suivi de la mission sur branche isolée |
| `docs/MASTER-REFERENCE.md` | Note factuelle de livraison sur branche isolée (aucune décision créée) |
| `agent-exchange/netlab-scan/NETLAB-DISCOVER-ARP-AND-OS-SEPARATION-01-REPORT.md` | Ce rapport |
| `sxag/memory/handoffs/netlab-discover-arp-os-separation-01/` | Checkpoints Shared Memory de la tâche |

Aucun fichier de `sentinel/monitor.py`, `main`, `a4-arena` ou `a4.arena` n'est modifié par cette branche. `tests/test_netlab_scan_validation_defects.py` (18 tests D-01..D-05) est inchangé.

---

## 5. Références Git

| Élément | SHA |
|---|---|
| Base `origin/a4-arena` | `070e77856aa98dd2fd2858f93af58f606dc48597` |
| Référence technique `origin/a4.arena` | `1305b788f37323c7e2b4dbfdd420b2b87c89f584` |
| `main` / `origin/main` (inchangée) | `8366722f742fcab0c76881b3b74629025b84eb44` |
| Commit code/tests/documentation module | `f2e10beb78ca388bf43dd7a36b05e1f1566377a5` |
| Commit documentation/rapport de cette livraison | commit de tête de `netlab/discover-arp-os-separation-01` introduisant ce rapport |

Branche poussée sans force : `netlab/discover-arp-os-separation-01`. Aucun merge vers `a4-arena`, `a4.arena` ou `main`.

---

## 6. Tests et résultats

Environnement : `/home/anonymous/sentinelX/venv/bin/python -m pytest`, `HOME` isolé `chmod 700`, `umask 022`, depuis le worktree isolé.

| Suite | Commande | Résultat |
|---|---|---|
| D1/D2 + non-régression | `pytest tests/test_netlab_discover_arp_os_separation.py tests/test_device_fingerprint.py tests/test_cli_coherence.py tests/test_netlab_scan_validation_defects.py -q` | **175 passed** (122 s) — 37 + 63 + 57 + 18 |
| Privilèges, confirmations, adaptateurs, validation de cible | `pytest tests/test_scan_sudo.py tests/test_scan_confirmations.py tests/test_scan_adapters.py tests/test_target_validation.py -q` | **121 passed** (30 s) — 37 + 15 + 35 + 34 |
| Outcomes, interruption, Sentinel baseline | `pytest tests/test_scan_outcomes.py tests/test_sentinel_stop_during_scan.py tests/test_sentinel_baseline.py tests/test_sentinel_baseline_reliability.py -q` | **170 passed** (161 s) — 38 + 17 + 38 + 77 |
| CLI | `pytest tests/test_cli.py -q` | **195 passed** (61 s) |
| **Total final** | | **661 passed, 0 failed** |

Couverture explicite des 37 tests dédiés :

- classification directe/réseau CIDR/plage/hôte unique, cible routée, publique, supernet débordant, IPv6, hostname, parseur `/proc/net/route` little-endian et exclusion gateway/down/loopback ;
- `-PR` déclaré privilégié et annoncé ; commande locale `sudo nmap -sn -PR -n -oX -` (non root) et sans sudo si root ; commandes non privilégiées pour routé/IPv6 ;
- exécution exacte de la commande locale avec forwarding de l'arrêt ; absence de sudo pour cible distante ; `sudo` absent et refus mot de passe ⇒ échec explicite sans lancer Nmap ; échec `fingerprint()`/`discovery_with_context()` ;
- extraction IP/MAC/hostname, XML valide vide vs XML invalide, preuve `evidence.command` locale avec `-PR -n`, absence de résultat ⇒ `DiscoveryFailed`, interruption propagée sans résultat fabriqué ;
- `fingerprint()` n'appelle jamais `_run_nmap_os`, aucune progression « Pass 2/2 », aucun attribut `os_detection_failures`, timeout OS fixe 60 s conservé, `run_os_detection()` retourne `None` en échec ;
- pipeline standard sans OS, `auto_scan` refusé sans appel `run_os_detection`/`-O`, `auto_scan --yes` avec une passe OS par hôte actif, `scan --os` toujours fonctionnel.

Non-régression D-01..D-05 : les 18 tests de `tests/test_netlab_scan_validation_defects.py` passent inchangés.

---

## 7. Validation réelle sudo/ARP — `NOT VERIFIED`

La validation réelle demandée sur `192.168.1.0/24` avec terminal interactif et `sudo` natif **n'a pas pu être exécutée** dans l'environnement de cette session. Preuves observées (fichiers `/tmp/opencode/netlab-discover-arp-os-01/`) :

- `tty` ⇒ `pas un tty` : aucun terminal interactif disponible pour saisir un mot de passe dans le prompt `sudo` natif ;
- `sudo -n true` ⇒ `sudo: il est nécessaire de saisir un mot de passe` (`rc=1`) : `sudo` non mis en cache et non utilisable sans interaction ;
- routes réelles de l'hôte : `192.168.1.0/24` n'apparaît pas comme route directe ; elle est joignable via `172.20.10.1 dev wlo1 src 172.20.10.4`. La seule route directe observée est `172.20.10.0/28 dev wlo1 src 172.20.10.4` ;
- classification réelle observée (sans exécuter de scan privilégié) :
  - `192.168.1.0/24` ⇒ `direct=False`, commande `['nmap', '-sn', '-oX', '-', '192.168.1.0/24']` ;
  - `192.168.1.10` ⇒ `direct=False` ;
  - `172.20.10.4` ⇒ `direct=True`, commande `['/usr/bin/sudo', 'nmap', '-sn', '-PR', '-n', '-oX', '-', '172.20.10.4']` ;
  - `2001:db8::1` et `lab-host.example` ⇒ `direct=False`.

Conséquences honnêtes :

- aucune exécution Nmap réelle privilégiée, aucun ARP réel, aucune validation réelle de `192.168.1.0/24` n'est revendiquée ;
- la classification réelle confirme qu'une cible routée comme `192.168.1.0/24` depuis cet hôte ne doit **pas** recevoir `-PR` ; le cas local `172.20.10.0/28` est correctement classé et sa commande attendue est vérifiée, mais son exécution sudo réelle n'a pas eu lieu ;
- les 661 tests sont des tests déterministes (mocks, doubles, faux exécutables) et ne constituent pas une validation réseau réelle.

À refaire dans un terminal interactif sur un réseau IPv4 directement connecté autorisé : lancer la découverte locale, saisir le mot de passe dans le prompt `sudo` natif, vérifier l'extraction MAC/hostname et l'absence de faux succès vide si `sudo` est refusé.

---

## 8. Absence de `-O` automatique

Confirmée par le code, la documentation et les tests :

- `fingerprint()` ne référence plus `_run_nmap_os` ni `-O` et n'affiche plus de passe 2/2 ;
- le pipeline standard et `auto_scan` refusé ne construisent aucun `-O` ;
- `auto_scan --yes` / acceptation explicite exécutent une seule passe OS par hôte actif après le scan standard ;
- `netlab scan --os` passe par `run_os_detection()` et conserve le timeout fixe de 60 s ;
- DISCOVER reste `ok` avec les hôtes découverts et `service_version == ""` même si la passe OS échoue ou expire.

---

## 9. Réserves

- **R-01 — Validation réelle sudo/ARP sur `192.168.1.0/24` : `NOT VERIFIED`.** Bloquée par l'absence de TTY interactif et le refus `sudo -n` ; de plus la route réelle vers `192.168.1.0/24` n'est pas directe depuis cet hôte, donc ce réseau n'aurait pas déclenché `-PR` ici. Aucun contournement (`sudo -S`, mot de passe stocké ou outil non interactif) n'a été tenté.
- **R-02 — Validation réelle Nmap privilégié (`sudo`/ARP) non exécutée** : seuls les argv, la classification et les réponses simulées sont vérifiés ; le comportement réel de `sudo` natif et de Nmap reste à confirmer en laboratoire.
- **R-03 — Aucune campagne multi-plateforme** (Windows/macOS) ; la classification `/proc/net/route` + sysfs est spécifique Linux et hors Linux la découverte reste non privilégiée par ce chemin.
- **R-04 — Branche isolée non intégrée** : aucune décision propriétaire, aucun merge vers `a4-arena`/`a4.arena`/`main`.

---

## 10. Verdict factuel

**`PASS WITH RESERVATIONS`.**

- D1 et D2 corrigés dans le worktree isolé, avec 37 tests dédiés et adaptation des tests existants ;
- 661 tests ciblés passent, dont les 18 tests de non-régression D-01..D-05 inchangés ;
- documentation module et suivi mis à jour, rapport livré, branche poussée sans force ;
- `main` et les autres worktrees non modifiés ;
- réserve bloquante non résolue : **validation réelle sudo/ARP interactive non exécutée**, déclarée `NOT VERIFIED`, sans présentation de mocks comme preuve réelle.
