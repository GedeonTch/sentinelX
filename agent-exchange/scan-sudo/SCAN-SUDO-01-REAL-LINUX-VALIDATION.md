# SCAN-SUDO-01 — Validation réelle Linux / terminal TTY

**Date :** 2026-12-20
**Branche :** `scan/privileged-nmap-sudo-01`
**HEAD validé :** `2199fea323141827fcc6d9ee953c28a8bb9be0f4` (identique à `origin/scan/privileged-nmap-sudo-01`)
**Base :** `8d08f58`
**Objet :** valider en Linux réel l'élévation `sudo` ciblée des seuls processus Nmap
(`-sU`, `-O`, `-sS`) sur l'hôte de lab unique `192.168.57.7`, puis statuer sur le
verdict `PASS WITH RESERVATIONS` existant.

---

## 1. Verdict synthétique

| Domaine | Verdict | Synthèse |
|---|---|---|
| Environnement | **PASS** | Linux Mint 22.1 (Xia), kernel `7.0.0-43-generic` x86_64, Nmap `7.94SVN`, Python 3.12.3, `sudo` 1.9.15p5, cible lab `192.168.57.7` joignable via `vboxnet1`. |
| Utilisateur | **PASS** | Toutes les validations exécutées en uid/euid 1000 (`anonymous`), avec `HOME` isolé sous `/tmp/opencode/scan-sudo-lab/` ; aucune donnée de validation dans le `~/.netlab` réel. |
| UDP | **PASS** | `udp_scan` réel : `sudo nmap -sU … 192.168.57.7`, code 0, 1 port ouvert confirmé (123), sortie XML/parseur OK, aucune erreur présentée comme succès. |
| OS | **PASS** | `fingerprint` réel : `sudo nmap -O --osscan-guess …`, code 0, `os_detection_failures=0`, empreinte « Linux 4.15 - 5.8 », 1 finding. |
| TCP | **PASS** | `tcp_scan` réel : profil `stealth` (`sudo nmap -sS -sV --version-intensity 3 -T2`) code 0, 1 port ouvert ; profils `normal`/`ping` sans aucun `sudo`. |
| Processus | **PASS** | Parent SentinelX `cli.py`/driver en euid 1000 ; seuls `sudo nmap` et l'enfant `nmap` sont root ; aucun `sudo -E`, aucun `shell=True`, aucun sudo pour Python/SQLite/Vault. |
| Terminal | **PASS** | Validation en vrai pseudo-terminal (`pty`, `TERM=xterm-256color`) : warning `PRIVILEGED_NMAP_NOTICE`, panneau, sorties Nmap lisibles, pas de balisage Rich littéral ni OSC/BEL parasites, prompt sudo unique par invocation. |
| DEC-05 | **PASS** | Lancement direct `scan` en root refusé (code 1, message exact) ; `creds list` refusé en root ; refus `sudo netlab scan` conservé. |
| Régressions | **PASS** | `pytest tests/test_scan_sudo.py tests/test_udp_scan.py tests/test_device_fingerprint.py tests/test_tcp_scan.py` = **243 passed** ; `FORCE_COLOR=1` sur `test_scan_sudo.py` = **32 passed** ; tests ciblés politiques/DEC-05 = **2 passed** ; `git diff --check` propre. |
| Corrections | **PASS** | **Aucune correction de code nécessaire** : aucun défaut réel reproduit pendant la validation ; worktree propre, aucun commit de code ajouté. |

**Verdict final : PASS.** La réserve de validation réelle (`[MOCK]`, `[DEFERRED]`)
est levée. Note de processus non bloquante : la troisième passe Copilot n'a pas
été rejouée (hors périmètre de cette mission, API indisponible lors du cycle
antérieur) ; aucun merge vers `a4-arena` ou `main` n'a été effectué.

---

## 2. Environnement de validation

| Élément | Valeur constatée |
|---|---|
| Système | Linux 7.0.0-43-generic x86_64 — Linux Mint 22.1 (Xia) |
| Nmap | 7.94SVN |
| Sudo | 1.9.15p5 ; authentification par mot de passe requise ; `sudo -n true` échoue hors cache TTY |
| Python | 3.12.3 (`/home/anonymous/.venvs/yt-dlp/bin/python` ; module `pty` disponible, `/usr/bin/script` disponible) |
| Utilisateur | `anonymous`, uid=1000, euid=1000, groupes `sudo`, `wireshark`, `libvirt`, `docker`, `kvm` |
| Cible unique | `192.168.57.7` via `vboxnet1` `192.168.57.1/24` ; ping 2/2 ; ports TCP 22 ouvert, 80/443/3389/8080/8443 fermés |
| Code | worktree `/home/anonymous/.local/share/opencode/worktree/20b92a/tidy-planet`, branche `scan/privileged-nmap-sudo-01`, HEAD `2199fea` = `origin`, worktree propre avant mission |
| Isolation des données | `HOME=/tmp/opencode/scan-sudo-lab/home*` pour toutes les validations émettrices de données ; `core.storage_paths.netlab_home()` résout bien vers ce `HOME` isolé |
| Mot de passe sudo | Fourni par le propriétaire, transmis au harnais TTY via stdin (variable d'environnement transitoire), jamais écrit dans un script, un fichier, un argument ou ce rapport ; journaux PTY caviardés et vérifiés sans occurrence. |

### Intégrité des données persistantes réelles

- Empreinte `~/.netlab` prise avant validation :
  `1708f7d080d787a6bc9abaae47b4eca48e357eb780263f3a7b5cd60e96ef7a3a`.
- Pendant la mission, `~/.netlab/sessions` a reçu des créations continues de
  sessions **externes à cette validation** (cible `192.168.1.50`, profil
  `normal`, statut `failed`, environ une session toutes les ~1,6 s), visibles
  dans la table des processus sans processus SentinelX correspondant dans notre
  session shell. L'empreinte réelle a donc changé pour cette raison externe.
- Contrôle ciblé : **aucune** session du `~/.netlab` réel ne cible
  `192.168.57.7`, ne porte un identifiant `scan-sudo-lab*` ou les identifiants
  de session de validation (`session-d0e6d226`, `session-97c2e955`,
  `session-5a793dbd`) ; **aucun** fichier root-owned créé dans `~/.netlab`.
- Les bases créées par les validations (ex. `session-d0e6d226.db`) sont dans
  `HOME` isolé, propriétaire `anonymous:anonymous`, uid 1000, mode 644.
- Conclusion : SentinelX n'a pas altéré les données persistantes réelles ; le
  changement d'empreinte observé est attribuable à une activité tierce
  concurrente, non au code validé.

---

## 3. Preuves par fonctionnalité

### 3.1 UDP `-sU` (réel, sans mock)

- Commande réelle lancée par `_run_nmap_udp` :
  `/usr/bin/sudo nmap -sU --version-intensity 5 -T3 -oX - -p 53,67,68,69,123,137,138,139,161,162,500,514,520,1194,1900,4500,5353 192.168.57.7`
- Processus échantillonnés (`ps -eo pid,ppid,euid,uid,user,stat,args`) :
  - driver SentinelX `python module_driver.py udp` : **euid 1000, uid 1000** ;
  - `/usr/bin/sudo nmap -sU …` : **euid 0, uid 0**, root, enfant direct du
    driver uid 1000 ;
  - `nmap -sU …` : **euid 0, uid 0**, root, enfant de `sudo`.
- Résultat : code sortie 0, `answers_ok=1` (un seul prompt sudo TTY),
  `UDP scan complete — 1 open port(s) found.`, 1 finding UDP (port 123 confirmé
  en base isolée) ; aucune balise `<state>` manquante (gate UDP non déclenché).
- Contrôle négatif TTY (mauvais mot de passe, 3 essais) : code 1,
  `nmap UDP scan failed (exit 1): sudo: 3 saisies de mots de passe incorrectes`,
  `UdpScanFailed`, aucune ligne « UDP scan complete », aucun faux succès.
- Contrôle négatif sans TTY : échec explicite
  `sudo: a terminal is required to read the password…`,
  `UdpScanFailed`, aucun faux succès.

### 3.2 Détection OS `-O` (réel, sans mock)

- Commande réelle : `/usr/bin/sudo nmap -O --osscan-guess -oX - 192.168.57.7`.
- Processus : driver `python module_driver.py os` euid 1000 ; `sudo nmap -O …`
  euid 0 ; `nmap -O …` euid 0, arbre parent-enfant conforme.
- Résultat : code 0, un prompt TTY, `Device fingerprint complete — 1 finding(s).`,
  `os_detection_failures=0`, empreinte `Linux 4.15 - 5.8`, 1 finding
  `device_fingerprint` enregistré en base isolée.
- Pass 1 (`nmap -sn`) est resté non privilégié (aucun `sudo`).

### 3.3 TCP `-sS` et profils non privilégiés

- Profil `stealth` réel :
  `/usr/bin/sudo nmap -sS -sV --version-intensity 3 -T2 -oX - -p 22,80,443,8080 192.168.57.7` ;
  code 0, un prompt TTY, 1 port ouvert, `sudo`/`nmap` root enfants du driver
  euid 1000.
- Profil `normal` réel :
  `nmap -sV --version-intensity 5 -T3 -oX - -p 22,80,443,8080 192.168.57.7`
  exécuté **sans `sudo`**, euid 1000, code 0, 1 finding.
- Ping `-sn` réel : aucun `sudo` échantillonné, XML valide contenant la cible.
- Pipeline CLI complet profil `normal` en TTY réel :
  warning affiché, panneau, OS/TCP/UDP exécutés, `RÉSULTAT : SUCCESS`,
  session `session-d0e6d226` en HOME isolé ; seuls `sudo nmap -O` et
  `sudo nmap -sU` root, `cli.py` restant euid 1000.
- Pipeline CLI complet profil `normal` avec échec d'authentification en TTY :
  `RÉSULTAT : PARTIAL`, `discover [PARTIAL]` (OS indisponible),
  `udp_scan [FAILED]`, avertissement final « 2 étapes en échec ou partiellement
  exécutées » — aucun faux succès.
- Pipeline CLI complet avec `sudo` absent du `PATH` : mêmes étapes `PARTIAL` /
  `FAILED`, message « Opération Nmap privilégiée impossible : sudo est
  introuvable. », aucun faux succès ; le TCP `normal` reste fonctionnel.
- Remarque : une première passe pipeline `stealth` complète a été interrompue
  par la fenêtre de 240 s du harnais pendant le TCP `-T2` sur 1034 ports (les
  preuves processus OS et TCP stealth y étaient déjà capturées) ; le profil
  `stealth` a été validé de bout en bout sur ports ciblés, et le pipeline
  complet sur profil `normal`. Aucun défaut produit n'est en cause.

### 3.4 Processus et élévation ciblée

- Parent SentinelX (`cli.py` ou driver d'import) : **euid 1000 / uid 1000**
  dans tous les scénarios non root.
- Seuls les processus `sudo nmap …` et `nmap …` correspondant aux opérations
  privilégiées (`-sU`, `-O`, `-sS`) apparaissent en **euid 0 / uid 0**.
- Aucun processus `sudo python`, `sudo sqlite`, `sudo` pour le Vault ou les
  rapports n'a été observé ; l'application n'est jamais lancée en `sudo`.
- Contrôles statiques : aucun `shell=True` ni `sudo -E` dans le code de
  production (`core/`, `detect/`, `recon/`, `cli.py`, `reports/`, `sentinel/`,
  `cleanup/`, `knowledge/`) ; seules occurrences : commentaires de
  `core/nmap_privileges.py`. `build_nmap_command` renvoie une liste argv et
  refuse par `ValueError` toute commande non-Nmap.

### 3.5 Terminal / TTY réel

Harnais : module Python `pty`, allocation d'un vrai pseudo-terminal, terminal
`TERM=xterm-256color`, taille/echo gérés par `sudo`. Aucun `mock`, aucun faux
binaire `sudo` ou `nmap`.

- Warning `PRIVILEGED_NMAP_NOTICE` affiché en jaune au démarrage de `scan()`,
  exact et lisible (« …Ne lancez pas sudo netlab scan. »), absent des scénarios
  root.
- Panneau `NetLab Scan` (cible, profil, auto) et étapes du pipeline rendus
  lisiblement.
- Sorties Nmap (résultats OS/TCP/UDP, messages d'échec) lisibles.
- Analyse ANSI : séquences CSI Rich uniquement (couleurs/progression), **0
  séquence OSC, 0 BEL**, aucun balisage brut `[yellow]`, `[red]`, `[cyan]`,
  `[dim]`, `[green]`, `[bold]`, `[/…]` visible dans le texte rendu. Les seuls
  caractères de contrôle restants sont des `0x8` (retour arrière) produits par
  l'effacement de l'écho masqué du mot de passe par `sudo`.
- Prompt sudo : une seule réponse par prompt dans les scénarios valides ;
  échec d'authentification après 3 essais sans poursuite ni succès factice.
- Journaux PTY : mot de passe absent de tous les fichiers (vérification
  binaire `grep` sur `/tmp/opencode/scan-sudo-lab` et le dépôt = aucune
  occurrence).

### 3.6 DEC-05 et refus root

- `sudo` + `cli.py scan --target 192.168.57.7 --yes` en TTY réel :
  euid 0 constaté, code 1, message exact :
  « Opération persistante SentinelX refusée avec les privilèges root. Relancez
  SentinelX sans sudo. (scan et persistance de session) ».
- `sudo` + `cli.py creds list` en TTY réel : code 1,
  « Les commandes creds ne peuvent pas être exécutées avec les privilèges root.
  Relancez SentinelX sans sudo. ».
- Test `test_sudo_netlab_scan_is_still_refused` et
  `test_creds_are_still_refused_under_root` : **2 passed**.
- `core/storage_paths.py` et `core/user_paths.py` non modifiés sur la branche.

### 3.7 Régressions rejouées pendant cette mission

| Commande | Résultat |
|---|---|
| `pytest -q tests/test_scan_sudo.py tests/test_udp_scan.py tests/test_device_fingerprint.py tests/test_tcp_scan.py` | **243 passed** (2,80 s), exit 0 |
| `FORCE_COLOR=1 pytest -q tests/test_scan_sudo.py` | **32 passed** (0,50 s), exit 0 |
| `pytest -q tests/test_scan_sudo.py -k "sudo_netlab_scan or ordinary or stealth or udp_scan_uses_sudo or os_detection_uses_sudo"` | **9 passed**, exit 0 |
| `pytest -q tests/test_scan_sudo.py -k "sudo_netlab_scan or creds"` | **2 passed**, exit 0 |
| `git diff --check` | propre, aucun avertissement |
| `git status --short --branch` | branche propre, HEAD = `origin` avant ajout du présent rapport |

### 3.8 Corrections

Aucune correction de code n'a été effectuée : aucun défaut réel n'a été
reproduit pendant la validation réelle (UDP, OS, TCP stealth, profils non
privilégiés, gestion des échecs sudo, TTY, DEC-05, processus, données). Les
contrats acceptés sont conservés (warning, gate UDP, statut partiel OS,
`sudo netlab scan` refusé, refus root/DEC-05, stockage utilisateur intact).

---

## 4. Limites et notes

1. La troisième passe Copilot n'a pas été rejouée (interdiction de nouvelle
   revue dans cette mission ; indisponibilité API lors du cycle antérieur) :
   réserve de processus, sans impact sur les preuves réelles ci-dessus.
2. Une activité externe concurrente a créé des sessions dans le `~/.netlab`
   réel (cible `192.168.1.50`) pendant la mission ; les validations ont toutes
   utilisé un `HOME` isolé et n'ont produit aucune écriture dans le `~/.netlab`
   réel, aucun fichier root-owned, aucune session ciblant `192.168.57.7`.
3. Aucun rebase, aucune fusion vers `a4-arena` ou `main`, aucun force-push.
   Seul le présent rapport de validation est ajouté et poussé sur la branche
   existante.

**Verdict final : PASS.**
