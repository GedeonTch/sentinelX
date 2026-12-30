![SentinelX](docs/assets/sentinelx-banner.png)

# SentinelX

**Observer. Comprendre. Protéger.**

SentinelX est une plateforme modulaire de cybersécurité qui évolue avec ses besoins : de l'audit réseau en labo jusqu'à une plateforme unifiée et intelligente.

![Status](https://img.shields.io/badge/status-en%20d%C3%A9veloppement-blue)
![Python](https://img.shields.io/badge/python-3.11%2B-blue)
![License](https://img.shields.io/badge/license-GPL--3.0-blue)

---

## ⚠️ Cadre légal

SentinelX est conçu **exclusivement** pour des réseaux et systèmes que vous possédez, ou pour lesquels vous détenez une autorisation écrite explicite. Toute autre utilisation est illégale. La référence produit est `docs/MASTER-REFERENCE.md`. Le document `.kiro/steering/sentinelX.md` est un guide d'orientation propre à l'environnement Kiro, subordonné à la référence produit.

---

## Vision

Comprendre comment une attaque fonctionne est le prérequis pour savoir s'en défendre. Chaque fonctionnalité offensive a son pendant défensif — commande d'attaque, technique de détection, méthode de remédiation. SentinelX est déterministe par conception : aucune IA ne décide qu'une vulnérabilité existe. La détection reste basée sur des règles ; l'IA n'arrive qu'en explication, jamais en détection.

## Écosystème — quatre produits, un moteur commun

| Version | Produit | Rôle | Statut |
|---|---|---|---|
| **V1** | **NetLab** — Laboratoire réseau | Audit et tests réseau en environnement contrôlé : reconnaissance, détection, scoring, reporting | 🔵 En développement |
| **V2** | **Insight** — Intelligence & analyse | L'IA au service des résultats : explications enrichies, priorisation, alertes, Zone Apprentissage | ⚪ Planifiée après V1 |
| **V3** | **Nexus** — Plateforme unifiée | Interface graphique et API unifiées, gestion centralisée, tableaux de bord | ⚪ Planifiée après V2 |
| — | **Sentinel** — Moteur de surveillance | Cœur de la détection, présent dans toutes les versions — de la surveillance basique à intelligente | 🔵 Basique en V1 |

*Premier un outil. Puis une intelligence. Puis une plateforme. Un jour, un SOC.*

## Le pipeline central

```
DISCOVER → DETECT → ASSESS → EXPLAIN → LEARN → REMEDIATE → VERIFY
```

| Étape | Rôle | Modules V1 principaux |
|---|---|---|
| DISCOVER | Identifier les actifs et services exposés | `device_fingerprint` (pipeline) ; `dns_enum` et `passive_recon` sont des commandes autonomes, non appelées par `scan` |
| DETECT | Trouver les faiblesses et mauvaises configurations | `tcp_scan`, `udp_scan`, `service_detection`, `smb_enum`, `misconfig_detection`, `default_creds` (FTP, SNMP, SSH par mot de passe et SMB sur sélection explicite) |
| ASSESS | Calculer le score de risque de chaque Finding | `risk_scorer` (formule inspirée CVSS, documentée), `assessment` |
| EXPLAIN | Produire une explication en 3 angles | Base de connaissances locale (`knowledge/`) ; IA en V2 uniquement |
| LEARN | Former l'utilisateur de façon interactive | Zone Apprentissage — V2 uniquement |
| REMEDIATE | Appliquer les corrections | Manuel en V1 / scripts automatisés en V2+ |
| VERIFY | Rescanner et confirmer le correctif | `netlab findings rescan --session <id>` |

## Statut actuel — V1 NetLab

Pour l'état courant du développement (branche, HEAD, tests), voir `docs/IMPLEMENTATION-TRACKING.md`.

| Domaine | Statut | Détail |
|---|---|---|
| Contrat Finding et base SQLite par session | ✅ Implémenté | `core/finding.py`, `core/database.py` |
| Dépendances et `netlab doctor` | ✅ Implémenté | `core/dependencies.py` vérifie `nmap` et `enum4linux-ng` ; `arp`, `ip` et `avahi-browse` sont optionnels et signalés avec leur effet |
| Scoring | ✅ Implémenté | `core/risk_scorer.py` |
| CLI | ✅ Implémenté | `cli.py` : scan, findings, report, sentinel, creds, config, cleanup |
| Reconnaissance et découverte | ✅ Implémenté | `recon/` |
| Détection réseau et misconfigurations | ✅ Implémenté | `detect/` : TCP, UDP, SMB, misconfigurations |
| VERIFY (`findings rescan`) | ✅ Implémenté | Voir la section VERIFY |
| Rapports | 🟡 Partiel | HTML et JSON. PDF non pris en charge en V1 |
| Identifiants par défaut (T22) | 🟡 Partiel | FTP, SNMP, SSH (mot de passe), SMB (session, `--dict` requis) ; coffre chiffré local. Voir la section dédiée |
| Sentinel | 🟡 Partiel | `start`, `status`, `stop`, `report`, baseline et notifications. Points ouverts dans `docs/SENTINEL-*.md` |
| Nettoyage de labo | 🟡 Partiel | Commande `cleanup` présente |
| LEARN (Zone Apprentissage) | ⚪ V2 | Hors V1 |
| REMEDIATE automatisé | ⚪ V2+ | Hors V1 |

**Travaux restants sur T22** (à mettre à jour à chaque lot) : voir `docs/IMPLEMENTATION-TRACKING.md`.

Détail des tickets et statuts : `docs/IMPLEMENTATION-TRACKING.md`. Documentation complémentaire : `docs/SENTINEL-FINDINGS.md`, `docs/SENTINEL-LIFECYCLE.md`, `docs/SENTINEL-NOTIFICATIONS.md`, `docs/T22-CREDENTIALS.md`.

## Commandes principales (V1)

Les commandes ci-dessous utilisent le préfixe `netlab`, nom de la CLI principale. Le point d'entrée installé est `sentinelx-netlab` : avec des arguments il exécute la commande directement, sans argument sur un terminal complet (stdin et stdout TTY) il ouvre le shell interactif. Le point d'entrée `sentinel` et `python3 cli.py` restent disponibles.

| Commande | Rôle |
|---|---|
| `netlab doctor` | Vérifie l'environnement : Python, `nmap`, `enum4linux-ng` ; `arp`, `ip`, `avahi-browse` (optionnels, effet affiché si absents). Affiche la source et le chemin effectif d'`enum4linux-ng` (configuration utilisateur, override, PATH) |
| `netlab scan` | Lance le scan d'une cible autorisée, avec confirmation avant trafic actif |
| `netlab whois <ip ou domaine>` | Enregistrements DNS (A, MX, NS, TXT, CNAME), PTR, et données d'enregistrement RDAP + WHOIS : titulaire, serveurs de noms, contacts administratif, technique, facturation et abus (nom, organisation, adresse, téléphone, e-mail), identifiants du registre ; données publiques affichées, aucune donnée brute, rien n'est sauvegardé |
| `netlab passive-recon [--network <CIDR, ip ou 192.168.1>]` | Sources locales : cache ARP (`arp -n`, repli `ip neigh`) et `/etc/hosts`. mDNS (`avahi-browse`) seulement après confirmation, refus par défaut. Aucun scan actif |
| `netlab smb_enum --target <ip>` | Enumération SMB via `enum4linux-ng`, avec confirmation |
| `netlab creds_check --target <ip>` | Vérification explicite des identifiants par défaut (`--service ftp\|snmp\|ssh\|smb`, `--dict`, `--profile`) ; SSH par mot de passe seulement sur `--service ssh`, premier contact accepté et mémorisé (TOFU), changement de clé bloquant ; SMB sur `--service smb` avec `--dict` (session seulement) |
| `netlab creds list` / `netlab creds show <id>` | Consultation du coffre chiffré ; `show` exige une confirmation et un terminal interactif |
| `netlab findings list\|show\|explain\|rescan` | Consultation des Findings et revérification (`rescan --session <id>`) |
| `netlab report generate --session <id> --format html\|json` | Génération d'un rapport |
| `netlab sentinel start\|status\|stop\|report\|findings` | Surveillance et consultation des Findings Sentinel |
| `netlab sentinel whitelist list\|add-host\|remove-host\|add-mac\|remove-mac\|add-port\|remove-port` | Administration de la whitelist Sentinel (hôtes, MAC, ports) ; fichier local `~/.netlab/baseline_whitelist.yaml` |
| `netlab config show\|set`, `netlab cleanup` | Configuration et nettoyage des artefacts de labo |
| `netlab tools show` / `netlab tools set-path enum4linux-ng <chemin>` | Affiche ou enregistre le chemin d'une installation existante d'`enum4linux-ng` (validation par `--help`, sans installation ni modification des permissions) |
| `netlab update check\|fetch\|apply` | Vérifie la branche distante suivie sans fetch, récupère explicitement la branche distante, puis applique uniquement une mise à jour Git fast-forward. Voir `docs/REPOSITORY-UPDATE-CHECKER.md` |
| `netlab update schedule enable\|disable\|status` | Active, désactive ou consulte la vérification hebdomadaire non destructive du dépôt (timer `systemd --user`, lundi 09:00 heure locale, `Persistent=true`). Voir `docs/REPOSITORY-UPDATE-CHECKER.md` |

## Mise à jour du dépôt Git (Repository Update Checker)

Le groupe `netlab update` compare le dépôt Git courant à la branche distante
suivie par sa branche locale. Il ne met jamais à jour un package pipx ou un
wheel : la mise à jour du dépôt Git et celle du package installé sont deux
opérations distinctes.

```bash
netlab update check
netlab update fetch
netlab update apply
```

- `check` est strictement non destructif : il utilise `git ls-remote` et
  n'exécute jamais `git fetch`. Il affiche dépôt, branche locale, remote,
  branche distante, SHA local, SHA distant, statut et action recommandée.
- `fetch` est explicite : il met à jour la référence remote-tracking de la
  branche sélectionnée sans modifier le HEAD local ni les fichiers du workspace.
- `apply` est explicite et strictement fast-forward : il vérifie toutes les
  préconditions (branche non détachée, upstream identifié, référence récupérée,
  historique local ancêtre du distant, aucun changement suivi, aucune opération
  Git en cours, aucun fichier non suivi en conflit) et refuse sinon. Il n'utilise
  jamais stash, reset, clean, checkout forcé, rebase ou merge non fast-forward.

Statuts de `check` : `UP TO DATE`, `UPDATE AVAILABLE`, `LOCAL AHEAD`,
`DIVERGED`, `NO UPSTREAM`, `NETWORK ERROR`, `UNKNOWN`. Sans upstream configuré,
fournir explicitement `--remote` et `--branch` ensemble ; aucune branche
historique n'est imposée et aucune bascule automatique n'est effectuée.

### Vérification hebdomadaire (timer utilisateur)

```bash
netlab update schedule enable
netlab update schedule status
netlab update schedule disable
```

- `enable` installe le service et le timer `systemd --user`
  `sentinelx-update-check.service` / `sentinelx-update-check.timer` et active
  le timer. Le service exécute uniquement `sentinelx-netlab update check
  --scheduled` : lecture seule (`git ls-remote`), sans `fetch`, `apply`, `pull`,
  `merge`, `rebase`, `reset` ni installation de package.
- Fréquence : une seule ligne `OnCalendar=Mon *-*-* 09:00:00` (lundi 09:00,
  heure locale) avec `Persistent=true` pour un rattrapage unique au prochain
  démarrage du gestionnaire utilisateur. Aucune vérification quotidienne ni au
  démarrage de SentinelX.
- `status` affiche l'état du timer, le prochain lancement, la date du dernier
  contrôle réussi, le dernier résultat et le dépôt contrôlé.
- `disable` retire le timer et ses unités sans supprimer l'historique sous
  `~/.netlab/update_check/`. Aucun `sudo`, aucun `linger`, aucun service système.
- Rattrapage réseau unique : si une vérification hebdomadaire échoue en
  `NETWORK ERROR`, un état `RETRY_PENDING` est enregistré et un sondage léger
  toutes les 5 minutes (sans `git ls-remote`, sur l'hôte/port du remote
  configuré) attend le retour du serveur Git. Dès qu'il répond, une seule
  vérification en lecture seule est exécutée, marquée consommée avant son
  exécution et protégée par verrou. Jamais de deuxième rattrapage pour la même
  échéance ; une erreur d'authentification ne planifie aucun rattrapage ;
  `disable` annule tout rattrapage en attente et retire le sondage.

Documentation complète (sorties, préconditions, refus, erreurs réseau, timer
hebdomadaire, limites et réserves tags/releases/signatures/checksums) :
`docs/REPOSITORY-UPDATE-CHECKER.md`.

## Whitelist Sentinel (V1)

Les commandes `netlab sentinel whitelist` administrent le fichier local
`~/.netlab/baseline_whitelist.yaml` sans lancer de scan réseau. `list` ne crée
pas le fichier ; une écriture crée les répertoires nécessaires et remplace le
fichier de façon atomique.

```bash
netlab sentinel whitelist list
netlab sentinel whitelist add-host 192.168.1.10
netlab sentinel whitelist remove-host 192.168.1.10
netlab sentinel whitelist add-mac AA:BB:CC:DD:EE:FF
netlab sentinel whitelist remove-mac AA:BB:CC:DD:EE:FF
netlab sentinel whitelist add-port 192.168.1.10 8080
netlab sentinel whitelist remove-port 192.168.1.10 8080
```

- Les IP sont validées et stockées sous forme canonique ; les MAC sont
  normalisées en minuscules séparées par `:` ; les ports doivent être compris
  entre 1 et 65535.
- Un ajout déjà présent est idempotent ; le retrait d'une entrée absente renvoie
  un code de sortie 1 avec un message explicite.
- Les autres entrées et le quota `sentinel_max_alerts_per_hour` sont préservés ;
  le quota est affiché par `list` mais n'est pas modifiable par ces commandes.
- Un fichier absent ou vide (zéro octet, ou {}) représente une whitelist vide valide.
- Un fichier YAML illisible ou invalide est signalé et n'est jamais remplacé.

## Identifiants par défaut (T22)

- **Périmètre actuel** : FTP, SNMP, SSH par mot de passe (`--service ssh` uniquement ; aucune commande distante) et SMB 2/3 avec NTLM (`--service smb` uniquement, session seule, sans partage ni énumération). SMB exige `--dict` : aucun candidat n'est intégré, et sans dictionnaire la commande affiche un message explicite. Telnet, HTTP, HTTPS et RDP sont hors V1. Détails : `docs/T22-CREDENTIALS.md`.
- **Cible** : une seule adresse IPv4 par exécution. Chaque service demande sa propre confirmation ; il n'existe pas d'option `--yes` pour cette commande.
- **Budgets** : 3 tentatives par service, 2 par compte (1 pour SNMP), 10 au total. Intervalle de 2 secondes entre tentatives. Délai maximal de 10 secondes par tentative FTP et de 5 secondes par requête SNMP.
- **Coffre chiffré** : `~/.netlab/credentials/vault.enc`, chiffrement AES-256-GCM, dérivation de clé scrypt. Seuls les identifiants acceptés y sont enregistrés. La phrase de passe doit faire **4 à 1024 caractères** (politique assouplie, sans exigence de diversité), et l'écriture du coffre est vérifiée avant tout trafic réseau.
- **Dictionnaire** : `--dict` remplace entièrement le catalogue intégré, sans fusion. Le fichier est validé en totalité avant tout test.
- **Résultats** :
  - `SUCCESS` : identifiant accepté. Enregistré dans le coffre, et Finding seulement si le catalogue le qualifie.
  - `READ_UNPROVEN` (SNMP) : l'agent a répondu, mais la lecture n'est pas démontrée. Non enregistré, pas de Finding, sortie 1.
  - `NO_MATCH` : rejet explicite par le service.
  - `TIMEOUT`, `INCONCLUSIVE`, `INACCESSIBLE`, `ERROR`, `LOCKED`, `ANONYMOUS_ACCESS` : résultats non concluants. Ils ne sont jamais assimilés à un identifiant invalide, et un accès anonyme n'est jamais considéré comme un identifiant par défaut.
- **Validation** : les tests utilisent des simulations sans trafic réel. La validation sur matériel ou labo réel reste à faire séparément.

## Stack technique (V1)

- **Langage** : Python 3.11+ (`requires-python >=3.11`), cross-platform Windows + Linux
- **CLI** : [Typer](https://typer.tiangolo.com/)
- **Affichage terminal** : [Rich](https://github.com/Textualize/rich)
- **Persistance** : SQLite (stdlib), un fichier par session
- **Coffre chiffré (T22)** : `cryptography`, `portalocker`
- **Autres dépendances** (`requirements.txt`) : `scapy`, `dnspython`, `python-whois`, `jinja2` (rapports HTML), `pyyaml`, `packaging`
- **Outils externes** : `nmap`, `enum4linux-ng`, vérifiés par `netlab doctor` ; optionnels : `arp` (ou `ip`) et `avahi-browse` pour `passive-recon`. Détails de la reconnaissance passive et de `whois` : `docs/T24-RECON.md`

## Valeurs

- **Éthique** — usage légal et responsable uniquement
- **Sécurité** — conçu pour la défense et la résilience
- **Modulaire** — chaque module est indépendant et extensible
- **Transparent** — explications claires, traçabilité totale (aucun score sans formule visible)
- **Apprenant** — apprentissage continu et amélioration

## Installation

Prérequis : Python 3.11+ (3.11 ou 3.12 recommandé), `pipx` pour une installation
utilisateur isolée, et `nmap` installé par le gestionnaire de paquets du système.
`nmap` n'est jamais installé automatiquement par SentinelX.

### Installation utilisateur avec pipx

Depuis la racine du dépôt, construire le wheel puis l'installer :

```bash
python3 -m pip install --user build
python3 -m build --wheel --no-isolation
pipx install ./dist/sentinelx-*.whl --python python3.12
sentinelx-netlab --help
```

Sur Ubuntu 22.04, remplacer `python3.12` par `python3.11`. Depuis PyPI, quand
le paquet sera publié, utiliser `pipx install sentinelx`.

Mise à jour d'une installation locale (pipx ne suit pas un wheel local avec
`pipx upgrade`) :

```bash
python3 -m build --wheel --no-isolation
pipx install ./dist/sentinelx-*.whl --python python3.12 --force
# ou : pipx reinstall sentinelx --python python3.12
```

Installation hors ligne (exemple pour Python 3.11 sur manylinux x86_64) :
construire le wheel et télécharger les dépendances sur une machine connectée,
puis installer sur la cible avec :

```bash
pipx install ./dist/sentinelx-*.whl --python python3.11 \
  --pip-args="--no-index --find-links ./offline-wheels/"
```

Les dépendances système (`nmap`, `enum4linux-ng` si nécessaire) ne sont pas
gérées par pip et doivent être installées séparément.

### Configuration et données utilisateur

La configuration utilisateur est stockée dans `~/.netlab/lab_config.yaml`
(`netlab config set ...` / `netlab config show`). Le chemin d'une installation
existante d'`enum4linux-ng` se configure avec
`netlab tools set-path enum4linux-ng ~/enum4linux-ng/enum4linux-ng.py` et se
consulte avec `netlab tools show`. La validation exécute seulement `--help` et
n'installe rien. La résolution utilise, dans l'ordre : configuration utilisateur,
variable d'environnement `ENUM4LINUX_NG_PYTHON`/`ENUM4LINUX_NG_SCRIPT`, puis
`PATH`. Les coefficients de scoring
sont une ressource packagée (`knowledge/config.yaml`) et ne sont jamais
modifiés dans `site-packages`. Le répertoire `~/.netlab/` contient aussi les
sessions, rapports, baseline Sentinel, coffre de credentials et historique CLI.

### Mode interactif (`sentinelx-netlab`)

Lancé sans argument sur un terminal complet, `sentinelx-netlab` affiche une
bannière locale en lecture seule (version, plateforme, privilèges, Nmap, scope
et lignes `Storage Mode` / `Storage Access` / `Data Directory`) puis invite avec
`sentinelX > `. Si Nmap est absent, le shell démarre quand même avec
l'avertissement `absent — scan indisponible` ; les commandes locales restent
accessibles et `netlab scan` échoue avec son message habituel. En redirection,
en pipe ou hors TTY, le REPL ne démarre jamais : l'aide est affichée et la
commande se termine sans bloquer.

```text
sentinelX > help
sentinelX > help scan
sentinelX > netlab doctor
sentinelX > config show
sentinelX > exit
```

- Les commandes s'acceptent avec ou sans préfixe `netlab` ; `help`, `help <commande>`,
  `exit`/`quit` et Ctrl+D quittent proprement. Ctrl+C annule la ligne ou la
  commande en cours et rend la main au prompt. Les erreurs inattendues
  n'affichent que le type d'exception, jamais son message brut.
- La complétion Tab (stdlib `readline`) propose commandes, sous-commandes et
  options dérivées de l'application Typer ; le préfixe `netlab` est normalisé
  et `netlab <Tab>` propose les commandes de premier niveau.
- L'historique est conservé dans `~/.netlab/cli_history` (mode `0600`, 500
  dernières entrées, jamais créé sous root). Les réponses aux prompts ne sont
  pas enregistrées ; les lignes commençant par un espace et les lignes
  contenant une option sensible (`--password`, `--passwd`, `--passphrase`,
  `--secret`, `--token`, `--api-key`/`--api_key`, `--community`) sont ignorées
  par un filtre best-effort. L'historique reste en clair : n'y saisissez pas de
  secret. Un fichier symbolique ou appartenant à un autre utilisateur est refusé.
- Le pager `less -R` (`LESSSECURE=1`, sans shell) n'est utilisé que sur un TTY
  complet, si `less` est présent et si la sortie dépasse la hauteur du terminal,
  pour les seules commandes de consultation : `findings list|show|explain`,
  `sentinel findings list|show`, `sentinel notifications list`,
  `sentinel whitelist list`, `sentinel status` et `config show`. Tous les autres
  cas (redirection, sortie courte, `less` absent, commande hors liste blanche)
  affichent directement le résultat.
- `NO_COLOR=1` (ou `TERM=dumb`/vide) supprime le rouge du prompt et les styles
  ANSI de la bannière.

### Désinstallation sans perte de données

```bash
pipx uninstall sentinelx
```

La désinstallation retire uniquement l'environnement pipx et le binaire
`sentinelx-netlab`. Le répertoire `~/.netlab/` est conservé.

### Privilèges Nmap (optionnel, action administrateur externe)

`core/nmap_privileges.py` gère uniquement l'usage de `sudo` pour les commandes
Nmap privilégiées et ne pose jamais aucune capability. Donner des capabilities
à Nmap est une action d'administration système optionnelle, externe à
SentinelX, à exécuter manuellement si vous le souhaitez :

```bash
sudo setcap cap_net_raw,cap_net_admin+eip "$(command -v nmap)"
```

SentinelX ne lance jamais `setcap`, ne demande jamais de mot de passe sudo et
n'active aucun scan automatique.

### Développement

```bash
python3 -m venv venv
source venv/bin/activate
pip install -e ".[dev]"
pytest
```

## VERIFY

`netlab findings rescan --session <id>` vérifie les Findings de la session originale sans créer une nouvelle session. Le contrôle est ciblé selon le module : TCP et UDP rescannent le port concerné ; les misconfigurations utilisent la règle nécessaire, par exemple TCP 80 et 443 pour `http_no_https`, ou UDP 161 pour `snmp_exposed`.

### Certification de la couverture

Une conclusion négative n'est acceptée que si le scan de contrôle est certifié complet. Pour TCP, `certify_tcp_run()` produit un `ScanPhaseResult` `COMPLETE` ; les runs `INCOMPLETE`, `FAILED`, `TIMEOUT`, `CANCELLED`, `UNKNOWN` ou `PARTIAL` ne prouvent aucune absence. Pour UDP, le gate de complétude reste indisponible : `coverage_certified=False` et le message `UDP scan finished — SCAN-01 gate unavailable; coverage not certified.` est conservé. Aucune couverture UDP n'est revendiquée.

### Fermeture prudente des Findings

Un Finding encore observé reste `OPEN`. Un Finding de port absent ne devient `VERIFIED` que si le run TCP est `COMPLETE`, si le port appartient au scope certifié et si l'état `CLOSED` est explicite, attribué et issu d'un élément `<port>` (`ATTRIBUTED`, `EXPLICIT_PORT_ELEMENT`). Pour un Finding de règle (misconfiguration), la fermeture exige en plus que tous les ports du scope du contrôle soient explicitement `OPEN` ou `CLOSED` sur ce run certifié. Une absence non prouvée conserve le Finding `OPEN` et produit `PARTIAL`. Un Finding UDP ne se ferme jamais tant que le gate est indisponible. Un contrôle échoué, annulé, incomplet ou non supporté conserve l'ancien statut et produit `PARTIAL` ou `FAILED`. VERIFY ne crée jamais automatiquement `REMEDIATED`, et les Findings `ACCEPTED` sont exclues par défaut.

### Identité, CVE et preuves

Un Finding de port est identifié par `(session, module, IP, port)` ; le service et la version sont des observations mutables. Une observation fraîche met à jour le même Finding, puis recalcule CVE, sévérité, CVSS et explication depuis la base de connaissances locale avant le scoring, sans créer de doublon. La preuve fraîche reste en tête de `Evidence.raw` ; l'observation précédente est conservée dans un bloc `[SCAN-01 VERIFY previous observation]`, et les observations plus anciennes restent dans `scan_run_details`, table append-only (`INSERT OR IGNORE`, aucune mise à jour ni suppression) portant `run_ref`, argv expurgé et complétude.

Le matching utilise un fingerprint stable dérivé du contexte de session et de l'identité de la Finding ; l'UUID généré à la détection ne sert pas à reconnaître une Finding lors d'un rescan.

### Verrouillage de session

Un verrou interprocessus `fcntl.flock(LOCK_EX | LOCK_NB)` protège chaque session : scan et VERIFY partagent le même verrou, et une session déjà utilisée produit `SESSION_BUSY`. Le fichier `.lock` n'est jamais supprimé ; le descripteur est fermé sur tous les chemins de libération, et un `SIGKILL` laisse le noyau libérer le verrou (aucun PID ni heartbeat). `fcntl` étant POSIX, les autres plateformes reçoivent une `RuntimeError` explicite ; stocker les sessions sur un système de fichiers local (pas NFS/FUSE).

### Codes de sortie

Pour `netlab scan`, le comportement par défaut ne renvoie un code non nul qu'en cas d'échec (`FAILED` → 1). L'option `--strict-exit` active des codes distincts : `2` pour une découverte vide, `3` pour un pipeline partiel, `0` sinon. Ces codes sont opt-in pour préserver la compatibilité des automatisations existantes.

## Licence

GNU General Public License v3.0 (GPL-3.0). Le texte complet est dans le fichier [`LICENSE`](LICENSE) de la branche `main`.

> Note : la branche `a4-arena` (commit `22831668`) ne contient pas encore ce fichier ; le lien ne fonctionne donc qu'à partir de `main` ou après intégration de `a4-arena`.

## Auteur

Développé par [Gédéon](https://github.com/GedeonTch) — étudiant en cybersécurité et développement informatique.
