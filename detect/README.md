# Detect — détection des faiblesses exposées

Ce dossier porte l'étape DETECT du pipeline SentinelX :
`DISCOVER → DETECT → ASSESS → EXPLAIN → LEARN → REMEDIATE → VERIFY`.
Chaque module produit des objets `Finding` (`core/finding.py`), jamais un
affichage direct : l'affichage passe par `core/logger.py` (`display()`), la
persistance par `core/database.py`, le score par `core/risk_scorer.py`.

| Module | Rôle | Entrée CLI |
|---|---|---|
| `tcp_scan.py` | ports TCP ouverts, états de ports certifiés | `netlab scan` |
| `udp_scan.py` | ports UDP ouverts | `netlab scan` |
| `service_detection.py` | enrichissement CVE à partir des versions | pipeline (ASSESS) |
| `misconfig_detection.py` | mauvaises configurations de services | pipeline |
| `default_creds.py` | identifiants par défaut (dictionnaire) | `netlab creds_check` |
| `smb_enum.py` | partages Windows (standalone, confirmation obligatoire) | `netlab smb_enum` |

## tcp_scan.py — scan TCP standard

### Commande nmap standard (sans `-sV`)

Depuis NETLAB-SCAN-MODES-IMPL-01 (décision D-SCAN-MODES-01), le scan TCP
standard n'embarque plus la détection de versions :

```
nmap -T3 -oX - -p <ports> <cible>
```

`PROFILE_FLAGS` ne contient plus que le timing et la technique :

```python
PROFILE_FLAGS = {
    "normal":     ["-T3"],
    "stealth":    ["-sS", "-T2"],
    "aggressive": ["-T4"],
}
```

`--version-intensity` est retiré en même temps que `-sV` : ce réglage n'a de
sens qu'avec `-sV`.

### Pourquoi `-sV` est-il optionnel ?

- **Performance** : la détection de versions relance des sondes sur chaque
  port ouvert et rallonge nettement le scan d'un réseau entier.
- **Visibilité réseau** : moins de sondes signifie moins de trafic généré sur
  le laboratoire audité.
- **Trade-off conscient** : sans version, l'enrichissement CVE reste possible
  sur le nom de service (`target_service`), mais les règles CVE qui exigent une
  version confirmée (`version_gte` / `version_lte`) ne matchent plus. C'est un
  choix délibéré : moins de faux positifs plutôt qu'une version devinée.
- Les capacités ne sont pas supprimées : elles deviennent activables à la
  demande, par `--services` ou par `netlab auto_scan`.

### Activer la détection de versions

Deux chemins, jamais automatiques :

1. **Sur un scan complet** : `tcp_scan(..., enable_service_detection=True)`
   ajoute `SERVICE_DETECTION_FLAGS[profil]` à la commande nmap. La commande
   reste certifiée SCAN-01 : mêmes états de ports, mêmes garanties d'intégrité.
2. **En passe ciblée** : `run_service_detection_pass(target, session_id,
   open_ports=[...], profile=..., auto_confirm=True)` ne re-sonde que les
   ports TCP **déjà connus ouverts** par le scan standard. Elle ne refait
   jamais la découverte complète du gamme de ports.

```python
SERVICE_DETECTION_FLAGS = {
    "normal":     ["-sV", "--version-intensity", "5"],
    "stealth":    ["-sV", "--version-intensity", "3"],
    "aggressive": ["-sV", "--version-intensity", "7"],
}
```

### `run_service_detection_pass()` — contrat précis

- **Entrée** : `target` (IP déjà validée), `session_id`, `open_ports`
  (liste triée de numéros de ports ouverts), `profile`, `auto_confirm`
  (inutilisé : conservé pour la compatibilité d'API, le consentement est
  pris par l'appelant).
- **Sortie** : `List[Finding]` avec `service_version` renseignée ; `[]`
  immédiatement si `open_ports` est vide, sans lancer nmap.
- **Consentement** : aucune invite `typer.confirm()` interne. Le pipeline a
  déjà obtenu le consentement groupé ; un prompt interne provoquerait une
  double question.
- **Pas de certification SCAN-01** : c'est une passe d'enrichissement, pas
  une preuve de couverture. La source de vérité des états de ports reste le
  scan standard.
- **Politique de sortie nmap** (`_run_nmap_svc`) : un code de sortie non nul
  **avec** un stdout exploitable est accepté — `nmap -sV` sort avec 1 quand
  certaines sondes ne répondent pas, tout en produisant un XML valide pour
  les services identifiés. Un stdout vide, un nmap absent ou un timeout
  (300 s) remonte `TcpScanFailed`.

### Findings TCP sans `-sV`

Sans détection de versions, un Finding TCP garde `service_version = ""`
(ou la valeur minimale déduite du numéro de port par nmap) et une confiance
`Confidence.POSSIBLE` quand le nom de service vient seulement de la table des
ports. L'enrichissement CVE versionné attendra la passe `-sV`.

## Modules voisins

- `udp_scan.py` : même contrat de Finding, protocole UDP, consentement groupé
  séparé du consentement TCP.
- `service_detection.py` : `enrich_findings()` associe les CVE de la base
  locale aux services et versions observés ; il ne scanne jamais.
- `misconfig_detection.py` : règles déterministes sur les Findings déjà
  produits ; aucune action réseau propre.
