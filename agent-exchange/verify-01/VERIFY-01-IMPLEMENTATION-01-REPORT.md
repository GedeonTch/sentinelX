# VERIFY-01-IMPLEMENTATION-01 — Rapport d'implémentation

## 1. Cadrage

- **Mission** : implémenter le support VERIFY des Findings `sentinel.*` réellement vérifiables, sans modifier le contrat VERIFY, le scoring, le modèle `Finding`, les règles de sévérité/confiance, le pipeline DETECT ni les comportements des modules déjà supportés.
- **Branche de travail** : `verify-01/implementation-01` (worktree isolé `/tmp/opencode/verify-01-impl-wt`).
- **Base réelle** : `origin/a4-arena` = `b7add939ec5583292e8a87c4f56a82bb651ba794`.
- **HEAD de départ réel** : `b7add939ec5583292e8a87c4f56a82bb651ba794`.
- **Diagnostic consulté sans merge** : `origin/verify-01/diagnostic-01` (`1edbc5b`), `agent-exchange/verify-01/VERIFY-01-DIAGNOSTIC-01-REPORT.md`.
- **Documents de cadrage consultés** : `docs/project-reference/README.md`, `docs/MASTER-REFERENCE.md`, `docs/IMPLEMENTATION-TRACKING.md`, `sxag/AGENT-ROUTING.md`, `docs/SENTINELX-AGENT-ROUTING-ARCHITECTURE.md`, `docs/SENTINEL-TCP-STATES.md`, `agent-exchange/t23-b-silent-event-state/T23-B-SILENT-EVENT-STATE-REPORT.md`.

Le diagnostic identifiait correctement la cause racine : dans `cli.py::_verify_control()`, tout module autre que `tcp_scan`, `udp_scan` et `misconfig_detection.*` tombait sur le fallback `PARTIAL` avec `detail="Unsupported module: <module>"` et `findings=[]`.

La recommandation large du diagnostic (répondre `SUCCESS` avec la Finding d'origine pour tous les `sentinel.*`) n'a pas été appliquée telle quelle : elle aurait déclaré persistante/vérifiée une observation sans contrôle réel et aurait créé un faux positif. L'implémentation retient uniquement le type disposant d'un mécanisme de contrôle fiable existant.

## 2. Inventaire exhaustif des modules `sentinel.*`

### 2.1 Source de production

Dans `sentinel/alerting.py`, `_make_finding()` construit `module=f"sentinel.{change.change_type}"`. `_make_finding()` n'est appelé qu'après les filtres whitelist et `NO_FINDING_TYPES`/`SILENT_TYPES`. Les types d'événements émis par `sentinel/monitor.py` et `sentinel/sentinel_manager.py` sont donc répartis en deux ensembles.

### 2.2 Findings `sentinel.*` réellement produits

| Module `sentinel.*` | Type source | `target_port` | Classification | Justification |
|---|---|---:|---|---|
| `sentinel.new_port` | `new_port` (ouverture TCP confirmée dans un scan complet, état `OPEN`) | `change.port` (entier) | **A — vérifiable de façon fiable** | La Finding porte l'identité cible + port. Le contrôle TCP certifié existant (`tcp_scan_port_state` + preuve `ScanPhaseResult`) permet de confirmer l'état ouvert ou de prouver la fermeture explicite sur un run COMPLETE/ATTRIBUTED/EXPLICIT_PORT_ELEMENT. Aucun nouveau contrôle n'est inventé. |
| `sentinel.new_host` | `new_host` (hôte répondant au ping/ARP mais absent de la baseline) | `None` | **B — pas vérifiable actuellement** | Aucun contrôle certifié existant ne prouve qu'un hôte est revenu à l'état attendu (absence de réponse ping/ARP non probante, cible injoignable ≠ remédiation). `target_port=None`, pas de baseline structurée dans la Finding. |
| `sentinel.mac_change` | `mac_change` (MAC ARP courante différente de la MAC baseline) | `None` | **B — pas vérifiable actuellement** | La Finding contient la MAC dans du texte (`evidence.raw`) mais pas de champ structuré de MAC baseline attendue ; le contrôle TCP n'observe pas la MAC ; aucun contrôle ARP/baseline certifié n'existe dans le chemin VERIFY. |

### 2.3 Types d'observation sans Finding (catégorie C)

Ces types sont émis comme événements/observations Sentinel dans `NO_FINDING_TYPES` et ne passent jamais par `_make_finding()` / `save_finding()`. Ils ne produisent donc aucun module `sentinel.*` réel dans les Findings.

| Type d'observation | Comportement | Statut Finding | Classification |
|---|---|---|---|
| `host_not_observed` | événement/observation, quota T23-A | aucun Finding | **C — informatif/historique** |
| `port_not_open` | événement/observation, preuve D5-B éventuelle dans `details.proof` | aucun Finding | **C — informatif/historique** |
| `host_recovered` | événement/observation | aucun Finding | **C — informatif/historique** |
| `scan_degraded` | observation réseau dégradée | aucun Finding | **C — informatif/historique** |
| `host_ports_initialized` | initialisation, également dans `SILENT_TYPES` | aucun Finding | **C — informatif/historique** |

Tout module `sentinel.*` inconnu/futur (`sentinel.future_observation`, ou un `sentinel.<observation>` forgé/historique) reste sur le fallback `PARTIAL` avec le message exact `Unsupported module: <module>`, sans appeler de scanner.

À noter : `device_fingerprint` est une observation d'inventaire (hors préfixe `sentinel.*`), déjà exclue de la boucle VERIFY (`skipped`) et sans lien avec cette mission.

### 2.4 Synthèse A/B/C

- **A** : `sentinel.new_port` — implémenté.
- **B** : `sentinel.new_host`, `sentinel.mac_change` — laissés explicitement en `PARTIAL — Unsupported module`, documentés ci-dessus.
- **C** : `host_not_observed`, `port_not_open`, `host_recovered`, `scan_degraded`, `host_ports_initialized` — jamais producteurs de Findings ; un module forgé de cette famille reste en `PARTIAL — Unsupported module`.

## 3. Implémentation réalisée

### 3.1 Fichiers modifiés

| Fichier | Nature |
|---|---|
| `cli.py` | Implémentation du contrôle VERIFY `sentinel.new_port` et préservation des invariants Sentinel dans `_run_verify`. |
| `tests/test_verify_sentinel.py` | Nouveaux tests ciblés (20 tests) du comportement `sentinel.*` et anti-faux-positifs. |
| `agent-exchange/verify-01/VERIFY-01-IMPLEMENTATION-01-REPORT.md` | Présent rapport. |

Aucune modification de `core/finding.py`, `core/risk_scorer.py`, `detect/tcp_scan.py`, `detect/udp_scan.py`, `detect/misconfig_detection.py`, `sentinel/*`, `core/database.py` ni des données historiques.

### 3.2 `cli.py::_verify_control()`

- `run_tcp_control()` accepte un paramètre interne optionnel `include_port_state=False`. Quand il vaut `True`, le dictionnaire de retour contient la clé additive `port_state` (`open`/`closed`). Pour les modules existants (`tcp_scan`, `misconfig_detection.*`), l'appel reste sans ce paramètre : le dictionnaire retourné est identique à l'existant.
- Nouvelle branche `module == "sentinel.new_port"`, placée avant le fallback des modules non supportés :
  1. `target_port` absent → `PARTIAL`, `findings=[]`, détail explicite mentionnant le port ; aucun scanner appelé.
  2. Appel du contrôle TCP existant via `run_tcp_control(str(target_port), include_port_state=True)` → `tcp_scan_port_state(target_ip, session_id, profile=session["profile"], ports=str(port), auto_confirm=True)`. Aucun nouveau scanner ni nouvelle technique.
  3. Si l'état est `filtered`, `unknown`, refusé par le garde D-07 ou en erreur d'exécution : le comportement existant est conservé (`PARTIAL` ou `FAILED`), jamais un verdict de fermeture.
  4. Si l'état est `closed` : retour `SUCCESS` avec `findings=[]` et `phase_result`. La fermeture n'est acceptée que par `_verify_closure_authorized()`, qui exige une preuve COMPLETE, cible correcte, port dans le scope, état explicite `EXPLICIT_PORT_ELEMENT`, provenance `ATTRIBUTED`, état `CLOSED` (ou OPEN/CLOSED pour la branche règle). L'absence de Finding n'est jamais une preuve en soi.
  5. Si l'état est `open` : une observation `tcp_scan` courante correspondant exactement à `target_ip` + `target_port` et portant une `evidence.raw` non vide est requise. Sans elle → `PARTIAL` non définitif, sans fabrication de preuve. Avec elle, une Finding sentinel courante est construite par `dataclasses.replace()` à partir de l'originale : `id`, `module="sentinel.new_port"`, `target_ip`, `target_port`, `severity`, `confidence`, `exposure`, `category`, `explanation`, `cve_refs`, `remediation_cmd` sont préservés ; `evidence` reçoit `raw`/`command`/`run_ref` de l'observation TCP ; `status=OPEN` ; `risk_score=None`. Retour `SUCCESS`, `findings=[current]`, détail mentionnant `open`, `phase_result`.
- Les branches `sentinel.new_host`, `sentinel.mac_change` et tout autre `sentinel.*` tombent toujours sur le fallback inchangé `{"state": "PARTIAL", "findings": [], "detail": f"Unsupported module: {module}"}`.

### 3.3 `cli.py::_run_verify()`

- Les Findings courantes `sentinel.*` restent enregistrées dans `current_by_fingerprint` pour la décision de présence, mais sont ignorées de la boucle de recalcul/persistance/scoring (`current_to_persist`). Cela préserve l'invariant T23-B / C4 : `risk_score=None`, jamais scorées, et l'`evidence` d'origine, la sévérité, les CVE et l'explication ne sont pas réécrites par VERIFY.
- La preuve du contrôle TCP reste enregistrée dans `scan_run_details` via `_record_verify_run_detail(session_id, outcome.get("phase_result"))` lorsque l'état du contrôle est `SUCCESS` (même mécanisme D-6/D-8 que les autres modules).
- Si un `sentinel.new_port` est observé encore présent :
  - il est classé `still_present`, pas `verified` ;
  - s'il était `VERIFIED`, seul son statut est remis à `OPEN` via `update_finding_status()` (aucune modification de preuve ni de score) ;
  - s'il était `OPEN`, il reste `OPEN`.
- Si un `sentinel.new_port` est fermé avec preuve certifiée complète : `_verify_closure_authorized()` autorise la fermeture via la branche « règle » existante (port explicite attribué), puis `update_finding_status(..., VERIFIED)` et ajout à `verified`.
- Les modules B/C restent `inconclusive` avec statut global `PARTIAL` (ou `FAILED`/`SUCCESS` selon les règles existantes de combinaison des outcomes, inchangées).

Aucun changement au contrat global `_run_verify` (`verified` / `still_present` / `inconclusive`, statuts globaux `SUCCESS`/`FAILED`/`PARTIAL`), au modèle `Finding`, aux règles de sévérité/confiance, au score global ou au pipeline DETECT.

## 4. Comportements attendus (PASS / FAIL / PARTIAL)

| Cas | `_verify_control` | `_run_verify` | État DB | Preuve `scan_run_details` |
|---|---|---|---|---|
| `sentinel.new_port` ouvert + observation TCP courante valide | `SUCCESS`, `findings=[Finding sentinel.new_port courante]`, détail `open` | `still_present`, non `verified`, global `SUCCESS` si aucun autre échec | reste `OPEN` (ou `VERIFIED` → `OPEN`), `risk_score=None`, preuve d'origine conservée | ligne écrite avec `run_ref`/phase du contrôle |
| `sentinel.new_port` fermé sur run COMPLETE + port explicite ATTRIBUTED + cible/scope corrects | `SUCCESS`, `findings=[]`, `phase_result` certifié | `verified`, global `SUCCESS` | `VERIFIED`, `risk_score=None`, preuve d'origine conservée | ligne écrite |
| `sentinel.new_port` fermé sans preuve (pas de `phase_result`, incomplet, aggregate, non attribué, hors scope, mauvaise cible) | `SUCCESS` sans Finding, ou `PARTIAL` selon le cas | non concluant (`PARTIAL`/`inconclusive`), jamais `VERIFIED` | reste `OPEN` | absente si contrôle non `SUCCESS` |
| `sentinel.new_port` `filtered`, état inconnu, refus D-07, port absent, ouvert sans observation TCP | `PARTIAL`, `findings=[]` | `PARTIAL`/`inconclusive` | reste `OPEN` | aucune |
| `sentinel.new_port` cible injoignable (`TcpScanFailed`) / erreur d'exécution | `FAILED`, `findings=[]` | `FAILED` si seul, sinon `PARTIAL`, `inconclusive` | reste `OPEN` | aucune |
| `sentinel.new_host`, `sentinel.mac_change`, module `sentinel.*` inconnu/observation C forgée | `PARTIAL`, `findings=[]`, `detail="Unsupported module: sentinel.<type>"`, aucun scanner | `PARTIAL`/`inconclusive` | reste `OPEN` | aucune |

Rappel de sémantique : au niveau du contrôle, `SUCCESS` signifie que le contrôle a pu conclure (avec ou sans Finding courante) ; `FAILED` signifie erreur d'exécution ; `PARTIAL` signifie non concluant. Au niveau `_run_verify`, `still_present` signifie que la condition est toujours observée, `verified` qu'elle a disparu avec preuve certifiée, `inconclusive` qu'aucun verdict fiable n'est possible. Une absence de Finding ou une erreur ne produit jamais `verified`/PASS.

## 5. Tests et preuves d'exécution

Environnement : `HOME` isolé (`mktemp -d /tmp/sentinelx-test-XXXXXX`), `umask 022`, interpréteur `/home/anonymous/sentinelX/venv/bin/python -m pytest`.

### 5.1 Nouveaux tests `tests/test_verify_sentinel.py` (20 tests)

- `test_sentinel_new_port_control_open_returns_current_sentinel_evidence` : appelle réellement `tcp_scan_port_state` avec `profile="sentinel"`, `ports="8080"`, `auto_confirm=True` ; vérifie `SUCCESS`, détail `open`, `phase_result`, Finding courante `sentinel.new_port`, `OPEN`, `risk_score=None`, evidence TCP fraîche.
- `test_sentinel_new_port_still_open_is_still_present_and_keeps_sentinel_invariants` : `still_present`, pas `verified`, ni nouvelle Finding ; DB conserve l'originale (`OPEN`, sévérité HIGH, `risk_score=None`, evidence d'origine inchangée) ; ligne `scan_run_details` complète.
- `test_sentinel_new_port_verified_then_still_open_reopens_without_scoring` : un Finding `VERIFIED` réobservé redevient `OPEN` sans scoring.
- `test_sentinel_new_port_certified_closed_is_verified_with_proof` : fermeture certifiée complète → `verified`, DB `VERIFIED`, `risk_score=None`, preuve d'origine conservée, ligne `scan_run_details`.
- `test_sentinel_new_port_closed_state_needs_certified_proof` (5 cas paramétrés : incomplet, `EXTRA_PORTS_AGGREGATE`, non attribué, hors scope, mauvaise cible) : jamais `VERIFIED`.
- `test_sentinel_new_port_closed_without_phase_proof_never_verifies` : pas de `phase_result` → `PARTIAL`.
- `test_sentinel_new_port_filtered_is_partial_and_nonconclusive` : filtré → `PARTIAL`, `inconclusive`, aucune preuve enregistrée.
- `test_sentinel_new_port_unknown_state_is_partial_and_nonconclusive` : état inconnu → `PARTIAL`.
- `test_sentinel_new_port_open_state_without_tcp_observation_is_partial` : anti-faux-positif, état `open` sans observation TCP correspondante → `PARTIAL`, ni `still_present` ni `verified`.
- `test_sentinel_new_port_unreachable_target_is_failed_and_non_definitive` : `TcpScanFailed` → contrôle `FAILED`, résultat `FAILED`, `inconclusive`, Finding `OPEN`, aucune preuve.
- `test_sentinel_new_port_check_error_is_failed_and_non_definitive` : `RuntimeError` → contrôle `FAILED`, non définitif.
- `test_sentinel_new_port_without_port_is_partial_and_does_not_scan` : `target_port=None` → `PARTIAL`, aucun appel scanner.
- `test_sentinel_non_port_real_findings_remain_partial_unsupported` (`new_host`, `mac_change`) : message exact `Unsupported module: sentinel.<type>`, aucun scanner, `PARTIAL`, Finding inchangée.
- `test_unknown_sentinel_module_remains_partial_unsupported` : module `sentinel.future_observation` → même fallback exact.
- `test_mixed_sentinel_new_port_and_new_host_verify_independently` : dans une même session, `new_port` fermé certifié passe `VERIFIED` tandis que `new_host` reste `OPEN`/`inconclusive`, statut global `PARTIAL`.

### 5.2 Résultats d'exécution

| Commande | Résultat |
|---|---|
| `pytest -q tests/test_verify_sentinel.py` | **20 passed** |
| `pytest -q tests/test_verify.py tests/test_verify_lot3.py` | **62 passed** (non-régression modules existants) |
| `pytest -q tests/test_verify_sentinel.py tests/test_verify.py tests/test_verify_lot3.py` | **82 passed** (20 nouveaux + 62 non-régression) |
| Suite élargie sentinel / risque / preuves (`test_sentinel_alerting.py`, `test_sentinel_persistence.py`, `test_sentinel_persistence_fix.py`, `test_sentinel_monitor.py`, `test_sentinel_manager.py`, `test_risk_scorer.py`, `test_scan_run_details.py`, `test_scan_phase.py`, `test_scan_proof_report.py`) | **305 passed** (902.14s, 0:15:02) |
| `git diff --check` | **OK** (aucune erreur de whitespace) |

### 5.3 Limites des tests

- Aucun scan réseau réel, aucun `sudo`, aucune VM/laboratoire : les tests remplacent le contrôle au niveau `detect.tcp_scan.tcp_scan_port_state` avec des `ScanPhaseResult` construits. La logique de certification/fermeture (`_verify_closure_authorized`, `closure_proven`), la persistance DB, le scoring et l'orchestration `_run_verify` sont exercés réellement.
- Les tests existants de parsing XML/certification TCP restent la référence pour la production réelle des preuves.
- Les comportements `sentinel.new_host` et `sentinel.mac_change` ne sont pas vérifiables de façon fiable avec les mécanismes actuels ; ils restent volontairement `PARTIAL` et nécessiteraient une décision/architecture ultérieure (contrôle ARP/baseline structuré).

## 6. Git, commits et checkpoints

- **Branche** : `verify-01/implementation-01` — aucune modification directe de `a4-arena` ou `main`, aucun merge, aucune réécriture d'historique.
- **HEAD de départ** : `b7add939ec5583292e8a87c4f56a82bb651ba794`.
- **Commit d'implémentation (code + tests)** : `68a09c5b1d45002dac326c42e4e3fd2670f70310`.
- **Commit de livraison (rapport + checkpoints START/STEP/RISK)** : commit qui ajoute ce rapport au-dessus de `68a09c5`, `HEAD` de branche avant l'ajout du checkpoint `END` de clôture.
- **HEAD final de branche** : commit de clôture ajoutant le checkpoint `END` au-dessus du commit de livraison ; identique à `origin/verify-01/implementation-01` après push, vérifié par `git rev-parse HEAD` et `git ls-remote origin refs/heads/verify-01/implementation-01`.
- **Push** : `verify-01/implementation-01` uniquement (pas de push ni de merge vers `a4-arena`/`main`).
- **Checkpoints Shared Memory** (dans `sxag/memory/handoffs/sentinelx/`) : `START` = `9cf1f503-f506-4882-b32d-6854d1251122`, `STEP` = `0b89fb81-74f8-4df5-8c6d-d02e1fdd2e3e`, `RISK` = `c5d0592d-b7da-4ba1-8c06-a741096e4241`, `END` = checkpoint de clôture ajouté au commit final.

## 7. Verdict

**PASS WITH RESERVATIONS**. Le support `sentinel.new_port` est implémenté avec les mécanismes certifiés existants et couvert par 20 nouveaux tests anti-faux-positifs ; les 62 tests VERIFY existants et 305 tests sentinel/risque/preuves passent sans régression. Les types non fiables restent explicitement `PARTIAL — Unsupported module`. Réserves : pas de validation en laboratoire réel avec `sudo`/nmap, `sentinel.new_host`/`sentinel.mac_change` non vérifiables sans nouveau contrôle, revue indépendante non réalisée.
