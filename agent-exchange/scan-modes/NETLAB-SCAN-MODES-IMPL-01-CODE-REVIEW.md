# NETLAB-SCAN-MODES-IMPL-01 — Code review

**Ticket :** NETLAB-SCAN-MODES-IMPL-01 (implémentation)  
**Branche :** `feature/scan-modes-01`  
**Base :** `origin/a4-arena` (`b7add93`)  
**Objet :** revue du code livré pour T01 à T10  
**Verdict :** APPROVED

## Périmètre revu

- `detect/tcp_scan.py` — T01 (`PROFILE_FLAGS` sans `-sV`, `SERVICE_DETECTION_FLAGS`),
  T02 (`enable_service_detection` sur `tcp_scan()`), T03
  (`run_service_detection_pass()`, `_run_nmap_svc()`).
- `recon/device_fingerprint.py` — T04 (`run_os_detection()`, messages sudo et
  timeout de `_run_nmap_os()`).
- `cli.py` — T05 (`PipelineResult.active_ips`, étapes `services_detection` et
  `os_detection` du pipeline, helpers), T06 (`--services` / `--os`), T07
  (`netlab auto_scan`).
- `tests/test_tcp_scan.py`, `tests/test_device_fingerprint.py`,
  `tests/test_cli.py` — T08.
- `detect/README.md`, `recon/README.md`, `detect/README_scan_modes.md` — T09/T10.

## Conformité aux décisions approuvées

- D-SCAN-MODES-01 : aucun profil standard ne contient `-sV` ni
  `--version-intensity` ; les capacités restent activables (`--services`,
  `auto_scan`, `enable_service_detection`).
- D-SCAN-MODES-02 : `netlab scan <target> [--services] [--os]`, options
  combinables et attachées à `scan` ; aucune option globale `--os`
  (vérifié par test et par appel CLI rejeté).
- D-SCAN-MODES-03 : commande dédiée `auto_scan` ; workflow standard →
  présentation → proposition `-sV` → proposition `-O` indépendante ; refus ou
  échec de `-sV` laisse la proposition `-O` ; aucun résultat standard n'est
  perdu ; Ctrl-C et mode non interactif respectés (exit 130).
- D-SCAN-MODES-04 : timeout OS fixe 60 s, non configurable ; sur timeout,
  échec signalé, XML tronqué jamais parsé, hôte et résultats conservés.

## Vérifications effectuées

- Suites : `pytest tests/test_cli.py tests/test_tcp_scan.py
  tests/test_device_fingerprint.py tests/test_pipeline_integration.py -q`
  → 429 passed (référence avant changement : 380 passed).
- `grep print(` sur `detect/tcp_scan.py`, `recon/device_fingerprint.py`,
  `cli.py` → aucun résultat.
- `grep sqlite3` d'import sur les mêmes fichiers → aucun résultat.
- `grep risk_score\s*=` sur les modules scanners → aucun calcul hors
  `core/risk_scorer.py`.
- `PROFILE_FLAGS` vérifié sans `-sV` par assertion et par test.
- `netlab scan --help` affiche `--services` et `--os` ; `netlab auto_scan
  --help` fonctionne ; `netlab --os <ip>` est rejeté.

## Findings de revue

| ID | Sévérité | Statut | Description |
|---|---|---|---|
| CF-01 | HIGH | RESOLVED (par conception, vérifié en revue) | Aucun prompt interne dans `run_service_detection_pass()` : le consentement est pris par l'appelant (pipeline batch ou prompt `auto_scan`), conformément à F-08. Le paramètre `auto_confirm` reste présent et documenté comme inutilisé. |
| CF-02 | HIGH | RESOLVED (par conception, vérifié en revue) | `svc_findings` (UUIDs neufs issus de `_parse_tcp_xml_with_states`) ne sont jamais persistés : `_merge_service_versions()` enrichit `all_tcp_findings` via `dataclasses.replace()` et l'étape finale persiste les identifiants d'origine. `auto_scan` re-persiste uniquement les Findings enrichis originaux après re-enrichissement/re-scoring. Aucun enregistrement orphelin (NF-01). |
| CF-03 | HIGH | RESOLVED (par conception, vérifié en revue) | `run_os_detection()` retourne `Optional[str]` et n'expose jamais `DiscoveryFailed` ; le pipeline `--os` et `auto_scan` testent `os_xml is None` avant tout parsing. Timeout 60 s fixe, messages distincts sudo/timeout (D-SCAN-MODES-04). |
| CF-04 | MEDIUM | RESOLVED (par conception, vérifié en revue) | `active_step` positionné à `"services_detection"` puis `"os_detection"` avant chaque nouvelle phase, et `_SCAN_CONFIRM_LABELS` contient le libellé lisible `services_detection` (NF-02). L'étape `--os` n'a pas de prompt supplémentaire : le flag explicite vaut consentement, conformément au DESIGN §3. |
| CF-05 | MEDIUM | RESOLVED (par conception, vérifié en revue) | `_run_nmap_svc()` accepte un code de sortie non nul dès que stdout est exploitable (XML partiel valide de `-sV`), et remonte `TcpScanFailed` sur stdout vide, nmap absent ou timeout (F-05). |
| CF-06 | MEDIUM | RESOLVED (par conception, vérifié en revue) | `auto_scan` passe à `_update_os_findings()` la collection fusionnée `all_findings` — la valeur de retour de `_run_pipeline()` enrichie des résultats des passes approfondies — et non `result.current_findings` (F-07, NF-03). |
| CF-07 | NIT | ACCEPTED | Les messages de `_run_nmap_svc()` restent en anglais, comme ceux des runners voisins (`_run_nmap_tcp_strict`) ; les messages orientés utilisateur des nouvelles étapes sont en français via `display()`. Aucun impact correctif. |

Aucun finding bloquant ouvert. La boucle de revue est close au verdict
APPROVED à la première itération.
