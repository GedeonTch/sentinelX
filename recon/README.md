# Recon — découverte et empreintes

Ce dossier porte l'étape DISCOVER du pipeline SentinelX. Les modules
produisent des `Finding` d'inventaire (`Category.NETWORK`), sans affichage
direct (`display()` via `core/logger.py`), sans accès SQLite direct et sans
calcul de score.

| Module | Rôle | Entrée CLI |
|---|---|---|
| `device_fingerprint.py` | découverte des hôtes actifs + empreinte OS | `netlab scan`, `netlab auto_scan` |
| `dns_enum.py` | énumération DNS/RDAP-WHOIS (standalone) | `netlab whois` |
| `passive_recon.py` | sources locales passives (standalone) | `netlab passive-recon` |

## device_fingerprint.py

### Passe OS du DISCOVER : `fingerprint()`

`fingerprint(target, session_id, auto_confirm)` exécute la découverte
standard : un scan ping (`nmap -sn`) pour lister les hôtes actifs, puis une
passe OS (`nmap -O --osscan-guess`) par hôte. Cette passe OS fait partie du
contrat DISCOVER historique : elle alimente l'inventaire des hôtes
(`service_version` du Finding `device_fingerprint`) et le contexte d'actifs
utilisé par l'enrichissement CVE.

- Échec de découverte (nmap absent, XML invalide) → `DiscoveryFailed` : le
  pipeline marque DISCOVER en échec, il ne fabrique jamais un « réseau vide »
  à partir d'un outil cassé.
- Refus du consentement → `DiscoveryCancelled` : aucun trafic n'est envoyé.
- `sudo` indisponible sur Linux pour `-O` : l'hôte reste découvert, le champ
  OS reste vide et l'échec est compté (`os_detection_failures`) pour marquer
  DISCOVER partiel — jamais présenté comme un OS inconnu vérifié.

### Passe OS supplémentaire : `run_os_detection()`

Depuis NETLAB-SCAN-MODES-IMPL-01, une seconde fonction publique existe pour
l'étape approfondie `--os` de `netlab scan` et pour `netlab auto_scan` :

```python
def run_os_detection(ip: str) -> Optional[str]
```

- **Wrapper public** : il enveloppe `_run_nmap_os()` et n'est jamais appelé
  directement sur `_run_nmap_os` depuis `cli.py`.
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

### Distinction entre les deux passes OS

| | Passe OS du DISCOVER (`fingerprint()`) | Passe OS approfondie (`run_os_detection()`) |
|---|---|---|
| Déclencheur | tout `netlab scan` / `auto_scan` | `--os` explicite ou acceptation du prompt `-O` de `auto_scan` |
| Moment | pendant DISCOVER, avant DETECT | après le scan standard persisté |
| Timeout | 60 s | 60 s (identique, D-SCAN-MODES-04) |
| Échec | DISCOVER partiel, hôte conservé | étape `os_detection` échouée, **tous** les résultats précédents conservés |
| Sortie | `FingerprintFindings` (List[Finding]) | XML brut, ou `None` |

L'échec de la passe approfondie ne dégrade jamais le scan déjà réalisé :
l'hôte, ses ports et ses findings restent en base, seule l'étape
`os_detection` est signalée en échec.

### Cycle de vie des données

Le Finding `device_fingerprint` d'un hôte est mis à jour (et non dupliqué)
lorsque la passe `-O` réussit : le pipeline appelle
`cli._update_os_findings()`, qui remplace le Finding existant via
`dataclasses.replace()` en conservant son identifiant d'origine, ou en crée
un si aucun n'existe encore pour cette IP.
