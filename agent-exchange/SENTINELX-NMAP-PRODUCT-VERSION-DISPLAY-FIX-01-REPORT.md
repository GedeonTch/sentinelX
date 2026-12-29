# RAPPORT DE CLÔTURE — SENTINELX-NMAP-PRODUCT-VERSION-DISPLAY-FIX-01

- **Mission :** SENTINELX-NMAP-PRODUCT-VERSION-DISPLAY-FIX-01
- **Branche :** `fix/sentinelx-arp-pipeline-nmap-version-01`
- **HEAD de départ :** `92c9c86`
- **Commit livré :** `7136ff6` — `fix(display): separate Nmap product and version labels`
- **Worktree :** `/tmp/opencode/arp-nmap-fix`
- **Publication :** branche poussée sur `origin` (`origin/fix/sentinelx-arp-pipeline-nmap-version-01` = `7136ff6`), sans force, après vérification qu'elle n'existait pas à distance
- **Date :** 2026-12-29
- **Verdict :** **PASS** (périmètre testé ; suite complète non exécutée, voir réserves)

## 1. Changements livrés

Règle appliquée : `Product` lit uniquement `service_product`, `Version` lit
uniquement `service_raw_version`. Le champ historique `service_version` n'est
jamais interprété comme une version réelle ; s'il ne peut pas être séparé de
façon fiable, il est conservé sous le libellé neutre `Legacy service`.

### CLI (`cli.py`)

- `findings list` (table large et compacte) : `Product` et `Version` séparés,
  `Version` vaut `—` si `service_raw_version` est vide ; le produit n'est
  jamais recopié dans `Version`.
- Affichage détaillé (`findings show`) : lignes `Product`, `Version`,
  `Extrainfo`, `Tunnel`, `Method`, `Conf`, `CPE` ; `Legacy service` pour un
  ancien Finding sans champs structurés.
- Les colonnes de tableau sont renommées `Product / Version`.
- Les formats 80, 120 et 160 colonnes restent lisibles ; les versions longues
  ne sont pas tronquées silencieusement.

### Rapport HTML (`reports/templates/report.html`)

- Cellules `Product` et `Version` séparées, alimentées par les seuls champs
  structurés.
- Version absente affichée explicitement `Not available`.
- Valeur historique affichée sous `Legacy service` si elle ne peut pas être
  rattachée à des champs structurés.
- Informations complémentaires conservées (`Extra info`, `Tunnel`, `Method`,
  `Conf`, `CPE`) ; échappement HTML Jinja autoescape conservé.

### Tests

- `tests/test_nmap_product_version_display.py` : nouveau fichier, **15 tests**
  couvrant produit sans version, produit + version, version sans produit,
  produit et version absents, ancien Finding `service_version` seul, rendu CLI
  80/120/160 colonnes, HTML produit/version distincts, échappement HTML de
  caractères spéciaux et absence de `Microsoft Windows RPC` sous `Version`.
- `tests/test_nmap_service_attributes.py` : assertions mises à jour vers les
  libellés `Product` / `Version` et la sémantique corrigée.

### Fichiers modifiés

- `cli.py`
- `reports/templates/report.html`
- `tests/test_nmap_service_attributes.py`
- `tests/test_nmap_product_version_display.py` (nouveau)

## 2. Tests exécutés

Environnement : Python 3.12.3 via `/home/anonymous/sentinelX/venv/bin/python`,
pytest 9.1.1, `umask 022`, `HOME` isolé par exécution.

| Commande (pytest) | Résultat |
|---|---|
| `tests/test_nmap_product_version_display.py` | **15 passed** in 5.39s |
| `tests/test_nmap_product_version_display.py tests/test_nmap_service_attributes.py` | **41 passed** in 11.00s |
| `tests/test_cli.py tests/test_reports.py` | **306 passed** in 266.72s |
| `tests/test_database.py tests/test_tcp_scan.py tests/test_finding.py tests/test_service_detection.py` | **349 passed** in 77.08s |
| `tests/test_scan_outcomes.py tests/test_netlab_discover_arp_os_separation.py tests/test_report_nvd_links.py tests/test_cli_coherence.py tests/test_pipeline_integration.py` | **146 passed** in 286.10s |

Tous les codes de retour pytest sont `0`.

### Non exécuté

- **Suite complète non exécutée** : 4 619 tests collectés ; le coût estimé
  dépasse le budget de ressources de la mission. Aucun résultat synthétique
  ni simulé n'est présenté comme un test réel.

## 3. Réserves et limites

- La suite complète n'a pas été exécutée ; seules les suites ciblées et liées
  ci-dessus ont été validées.
- Aucun scan réseau, aucune modification Nmap, du pipeline ARP/OS, du scoring,
  des confiances, sévérités, identifiants de Findings ni du schéma SQLite.
- Les anciennes bases restent lisibles sans migration (aucun changement de
  schéma dans ce lot) ; une valeur `service_version` non séparable n'est pas
  devinée et reste affichée sous `Legacy service`.
- Aucun merge ni cherry-pick effectué ; l'intégration dans `a4-arena` reste une
  décision distincte du propriétaire.

## 4. État Git final

- Worktree `/tmp/opencode/arp-nmap-fix` : **propre**.
- Branche locale et distante : `fix/sentinelx-arp-pipeline-nmap-version-01`
  sur `7136ff6`.
- `origin/fix/sentinelx-arp-pipeline-nmap-version-01` = `7136ff6a0e0d296c0643095ac4f667e2840e0465`.
- Aucune modification de `a4-arena`, `a4.arena`, `main` ni `OS-01`.
