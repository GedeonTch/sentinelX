# Recon — découverte et empreintes

Ce dossier porte l'étape DISCOVER du pipeline SentinelX. Les modules
produisent des `Finding` d'inventaire (`Category.NETWORK`), sans affichage
direct (`display()` via `core/logger.py`), sans accès SQLite direct et sans
calcul de score.

| Module | Rôle | Entrée CLI |
|---|---|---|
| `device_fingerprint.py` | découverte des hôtes actifs (IP, MAC, hostname) | `netlab scan`, `netlab auto_scan` |
| `dns_enum.py` | énumération DNS/RDAP-WHOIS (standalone) | `netlab whois` |
| `passive_recon.py` | sources locales passives (standalone) | `netlab passive-recon` |

## device_fingerprint.py

### Découverte des hôtes : `fingerprint()`

`fingerprint(target, session_id, auto_confirm)` exécute **une seule passe de
découverte** et construit les Findings d'inventaire à partir du XML :

- cible IPv4 directement connectée à une interface locale (route directe sans
  passerelle) : `nmap -sn -PR -n -oX - <target>`, lancé via `sudo` pour le
  seul processus Nmap lorsque SentinelX n'est pas root, afin de lire les
  réponses ARP et d'extraire IP, MAC et hostname du même XML ;
- cible routée/distante, IPv6 ou hostname : `nmap -sn -oX - <target>` sans
  privilèges ; une adresse RFC1918 n'est jamais suffisante pour forcer ARP ;
- le choix de la commande est centralisé dans `build_discovery_command()` et
  réutilise `core/nmap_privileges.py` (`build_nmap_command`).

OS detection n'est **pas** lancée par `fingerprint()` : aucun `-O` n'est
exécuté pendant DISCOVER, aucun OS n'est inventé et les hôtes découverts sont
conservés avec `service_version == ""`. Le statut DISCOVER ne dépend donc
d'aucun timeout OS.

- Échec de découverte (nmap absent, XML invalide, code retour non nul) →
  `DiscoveryFailed` : le pipeline marque DISCOVER en échec, il ne fabrique
  jamais un « réseau vide » à partir d'un outil cassé. Un XML valide sans
  hôte actif est un résultat vide légitime, distinct d'un échec.
- Refus du consentement → `DiscoveryCancelled` : aucun trafic n'est envoyé.
- `sudo` indisponible ou refusé pour l'ARP local : erreur explicite
  (`SudoUnavailable` / message dédié, `DiscoveryFailed` pour `fingerprint()`,
  contexte `FAILED` non certifié pour `discovery_with_context()`) — jamais un
  faux succès vide.
- `FingerprintFindings` reste une sous-classe de `list` ; elle ne porte plus
  d'attribut `os_detection_failures`.

### Passe OS explicite : `run_os_detection()`

L'identification OS est une passe séparée, déclenchée uniquement par
`netlab scan --os` ou par l'acceptation du prompt `-O` de `netlab auto_scan`
(`auto_scan --yes` conserve l'acceptation automatique, un refus n'appelle
jamais Nmap `-O`) :

```python
def run_os_detection(ip: str) -> Optional[str]
```

- **Wrapper public** : il enveloppe `_run_nmap_os()` et n'est jamais appelé
  directement sur `_run_nmap_os` depuis `cli.py`.
- **Une passe par hôte actif**, après le scan standard persisté.
- **Jamais d'exception** : `DiscoveryFailed` (timeout, erreur nmap) est
  attrapée ici. L'appelant reçoit `None` et n'a pas besoin d'importer
  `DiscoveryFailed`.
- **Timeout fixe de 60 secondes** (décision D-SCAN-MODES-04) : non
  configurable en V1. Sur timeout, un message dédié est affiché
  (« Identification OS : timeout (60 s) pour <ip> — résultats précédents
  conservés. ») et la fonction retourne `None`.
- **`sudo` requis mais indisponible** : message dédié (« Identification OS
  impossible : sudo requis mais indisponible. ») et retour `None`.
- **Jamais de XML tronqué parsé** : sur timeout, seul `None` remonte ;
  l'appelant ne parse que ce qui est complet.

### Répartition DISCOVER / OS

| | Découverte (`fingerprint()`) | Passe OS (`run_os_detection()`) |
|---|---|---|
| Déclencheur | tout `netlab scan` / `auto_scan` | `--os` explicite ou acceptation du prompt `-O` de `auto_scan` |
| Commande | `nmap -sn [-PR -n] -oX - <target>` | `nmap -O --osscan-guess -oX - <ip>` (via `sudo` ciblé) |
| Moment | pendant DISCOVER, avant DETECT | après le scan standard persisté |
| Timeout | 300 s (découverte) | 60 s (D-SCAN-MODES-04) |
| Échec | `DiscoveryFailed` ou contexte `FAILED` | étape `os_detection` échouée, **tous** les résultats précédents conservés |
| Sortie | `FingerprintFindings` (List[Finding]) | XML brut, ou `None` |

L'échec de la passe OS ne dégrade jamais DISCOVER ni le scan déjà réalisé :
l'hôte, ses ports et ses findings restent en base, seule l'étape
`os_detection` est signalée en échec.

### Cycle de vie des données

Le Finding `device_fingerprint` d'un hôte est mis à jour (et non dupliqué)
lorsque la passe `-O` explicite réussit : le pipeline appelle
`cli._update_os_findings()`, qui remplace le Finding existant via
`dataclasses.replace()` en conservant son identifiant d'origine, ou en crée
un si aucun n'existe encore pour cette IP.
