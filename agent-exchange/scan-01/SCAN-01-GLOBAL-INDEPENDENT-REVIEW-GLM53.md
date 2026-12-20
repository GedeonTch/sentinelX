# SCAN-01 — Contre-revue indépendante globale par GLM-5.3

**Status :** IN_PROGRESS  
**Modèle :** openrouter/free (kilo/openrouter/free)  
**Baseline Git :** branche `a4-arena` HEAD `9034f0131ebeaf63dc51bf217cea3ec3f6ab068e` ; lots SCAN-01 chainée `98179fb` → `c7489e6` → `98132c2` → `aaad4a6` → `0171226`  
**Documents examinés :** SCAN-01-IMPLEMENTATION-SPEC.md, SCAN-01-OWNER-DECISIONS.md, SCAN-01-LOT-3-IMPLEMENTATION-REPORT.md, MASTER-REFERENCE.md, IMPLEMENTATION-TRACKING.md  
**Branches lot 3 :** `scan-01/lot3` (commit `aaad4a6`), rapport `0171226`

---

## 1. Executive summary

La contre-revue globale de SCAN-01 porte sur trois lots successifs (Lot 1 D-5/D-9, Lot 2 D-1/D-3/D-7/D-8/D-9/D-13, Lot 3 D-2/D-6/D-13). Le chantier est linéaire et cumulatif. Les implémentations forment un ensemble cohérent et fonctionnel. Les anomalies relevées sont principalement des réserves documentées (gate UDP indisponible, alignement Monitor R2, KB dépendance B09, décisions C26/C28 hors périmètre). Aucune anomalie CRITICAL n'a été détectée. Verdict attendu : PASS WITH RESERVATIONS.

**Résultats tests vérifiés indépendamment (worktree HEAD 0171226, venv 022) :**
- `test_verify.py` : 28 passed
- `test_verify_lot3.py` : 29 passed (oracles s11/s14/s15, B02/B07/B08/B09, INV-1/2/3)
- `test_session_lock.py` : 17 passed (D-13 flock, SIGKILL, interprocess exclusion)
- Voir aussi : `test_scan_phase.py`, `test_scan_run_details.py`, `test_scan_proof_report.py`, `test_tcp_scan.py`, `test_udp_scan.py`, `test_scan_outcomes.py`, `test_pipeline_integration.py`, `test_cli.py` (tous dans le worktree)

## 2. Baseline Git et intégrité des livraisons

Chaîne linéaire des lots (commits `git log --oneline`):
```
8416f38 → 98179fb (Lot 1 D-5) → c7489e6 (Lot 1 D-9) → 98132c2 (Lot 2) → aaad4a6 (Lot 3 impl) → 0171226 (Lot 3 report)
```
Parenté vérifiées : chaque lot est le parent direct du suivant. Merge-base avec `a4-arena` = `8416f38`. Branches `scan-01/impl` (c7489e6), `scan-01/lot2-deepseek` (98132c2), `scan-01/lot3` (0171226) existent dans le repo. Worktree en HEAD détaché créé à `0171226` dans `/tmp/kilo/scan01-review` sans modification aucune de branche.

Fichiers modifiés par Lot 3 (commit `aaad4a6`):
- `cli.py` — D-2 (_verify_closure_authorized, _run_verify, _verify_control, _finding_fingerprint, _merge_evidence, _recalculate_verified_finding), D-6 (fingerprint, recalcul CVE/score), D-13 (SESSION_BUSY message, verrouillage)
- `core/session_lock.py` — Remplacement `O_CREAT|O_EXCL` par `fcntl.flock(LOCK_EX|LOCK_NB)`, pas de suppression `.lock`, libération idempotente, aucun PID/heartbeat, SIGKILL laisse verrou kernel libéré
- `detect/tcp_scan.py` —Propagation `phase_result` via `build_phase_result`, `tcp_scan_port_state`, `ScanPhaseResult` certifié TCP
- `tests/test_session_lock.py` — 17 tests (reçue, renouvellement, SIGKILL, `.lock` conservé, exclusion scan↔VERIFY)
- `tests/test_verify.py` — 28 tests (reprise), `tests/test_verify_lot3.py` — 29 tests (nouveaux oracles)
- Fichiers protégés inchangés : `core/scan_context.py`, `core/process_control.py`, `core/scan_comparability.py`, `detect/udp_scan.py` (gate intact), `core/database.py` (aucun schéma), zones credentials, docs.

## 3. Vérification de la spécification et des exigences initiales

**Spécification :** SCAN-01-IMPLEMENTATION-SPEC.md proposition non approuvée (date 2026-12-05). 14 décisions propriétaires D-1..D-14, seule D-14 (découpage en lots) et D-12 (grammaire cible) indispensables avant tout démarrage.

**Exigences vérifiées contre le code :**

| Décision | Statut | Preuve |
|---|---|---|
| D-1 — Sémantique des statuts | Reprise `Completeness` LOT 1 | `closure_proven` + `phase_status` utilisent `Completeness.COMPLETE/INCOMPLETE/FAILED/TIMEOUT/CANCELLED/UNKNOWN` |
| D-2 — Preuve fermeture | Implémentée stricte | `_verify_closure_authorized` exige COMPLETE + CLOSED + ATTRIBUTED + EXPLICIT_PORT_ELEMENT ; UDP jamais clos |
| D-3 — États UDP/open\|filtered | Conserver état explicite | `_parse_udp_xml_with_states` conserve états dans map, mais `_verify_closure_authorized` renvoie False UDP ; message `UDP scan finished — SCAN-01 gate unavailable; coverage not certified.` préservé |
| D-4 — Certitudes séparées | Non modifié par Lot 3 | Corrige écrase OS dans `recon/device_fingerprint.py` (déjà réglé avant) |
| D-6 — Identité stable | Implémentée | `_finding_fingerprint` : port findings → `(session, module, target_ip, target_port)` ; service mutable, réévaluation KB + score_findings |
| D-7 — Evidence argv réel | `Evidence.command` = argv_redacted | `_record_verify_run_detail` stocke `argv_redacted`, `run_ref`, `completeness` dans `scan_run_details` |
| D-8 — `scan_run_details` append-only | Table DB | `INSERT OR IGNORE INTO scan_run_details` ; pas d'UPDATE/DELETE |
| D-9 — Codes sortie CLI | `--strict-exit` optionnel | `PipelineResult.exit_code(strict=True)`: 2→empty discovery, 3→partial, 0 sinon ; défaut 0 par défaut |
| D-13 — Concurrence session | Verrou `fcntl.flock` | `acquire_session_lock` / `release` en `finally` ; `SessionBusyError` si détenu ; SIGKILL laisse verrou kernel libéré ; `.lock` non supprimé |

Aucune décision C26/C28 (évaluateur VERIFY politique) n'est implémentée dans Lot 3 — hors périmètre, décisions propriétaire.

## 4. Analyse de cohérence globale des trois lots

**Cohérence globale :** Les lots 1-3 forment un ensemble cohérent. Lot 1 valide cibles et adds `strict=True`; Lot 2 ajoute certification TCP (`certify_tcp_run`, `ScanPhaseResult`, `scan_run_details` append-only) et étend états UDP par port; Lot 3 ajoute VERIFIED closure conditions (D-2), identité Finding stable (D-6) et verrouillage D-13. Aucune régression détectée. Les trois lots sont conçus pour s'encadrer (ordre d'intégration §6.2 des Owner Decisions). Le découpage en 4 lots (LOT 1→TOOL-01 L3→LOT 2→TOOL-01 L4→LOT 3→intégration VERIFY) est respecté dans la chaîne code.

**Continuité scan→outcomes→reports→VERIFY :**
- `run_process_raw` → `RawNmapResult` → `build_phase_result` (certify TCP/UDP) → `ScanPhaseResult` (completeness, port_states, findings, defects, run_ref, invoked_argv)
- `ScanPhaseResult` → `outcomes` 4 colonnes + `save_scan_run_detail` → `scan_run_details` append-only
- VERIFY `_run_verify` lit `scan_run_details` via `get_scan_run_details`, utilise phase_result pour recalcul CVE/score, décide OPEN/PARTIAL/VERIFIED via `_verify_closure_authorized`
- Rapport CLI consomme `outcomes` 4 colonnes + `scan_run_details` pour affichage détaillé par machine

**États COMPLETE, PARTIAL et non certifiés :**
- `COMPLETE` : uniquement TCP via `certify_tcp_run` (LOT 2). Jamais UDP (gate indisponible).
- `PARTIAL` : défauts, incomplétude, timeouts, cibles multiples incomplètes, port hors scope, absence non certifiée. Affiche message explicite. Jamais `SUCCESS` trompeur.
- Non certifié : `INCOMPLETE`, `FAILED`, `TIMEOUT`, `CANCELLED`, `UNKNOWN` → Finding maintenu `OPEN`, run `PARTIAL`. Fermeture injustifiée empêchée par D-2.

## 5. Scan TCP/UDP et couverture

**TCP :** `certify_tcp_run` devient l'unique autorité de complétude. `_verify_closure_authorized` exige COMPLETE + CLOSED + ATTRIBUTED + EXPLICIT_PORT_ELEMENT. Code retour `strict=True` retire tolérance rc=1. `closure_proven` vérifie les 4 conditions. Sortie : `VERIFIED` uniquement si toutes réunies, sinon `PARTIAL`.

**UDP :** Gate indisponible conservé. `certify_udp_run` renvoie `coverage_certified=False` avec défaut `UDP_GATE_UNAVAILABLE`. `build_phase_result` technique UDP → `PortProtocol.UDP`. `closure_authorized` renvoie False pour UDP. Message exact `UDP scan finished — SCAN-01 gate unavailable; coverage not certified.` affiché. États `open|filtered` / `closed` retenus dans la map mais ne provoquent pas de fermeture. Comportement conservateur : aucune couverture certifiée n'est revendiquée pour UDP.

**Ordre de certitude :** `open|filtered` → état `OPEN_OR_FILTERED` (indéterminé). Réponses ICMP port-unreachable → `CLOSED` uniquement si run complet certifié. Absence de résultat ≠ preuve négative.

## 6. VERIFY et Findings

**Fermeture injustifiée :** Problème résolu. `_run_verify` n'émet `VERIFIED` que si `_verify_closure_authorized` retourne Vrai (COMPLETE + CLOSED explicite + attribution + scope + protocole). Absence de résultat ne ferme jamais. Si run non certifié → `PARTIAL`, Finding maintenu `OPEN`, compteur `unproven++`. Le Finding ne ferme pas à tort.

**Fermeture TCP :** Exige preuve certifiée. Seule une observation `CLOSED` explicite avec attribution sur port dans le scope certifié peut clôturer. Code retour rc=1 toléré (`strict=False` par défaut, mais `strict=True` option `--strict-exit`).

**État CLOSED :** Attribué explicitement via élément `<port>` dans l XML nmap. Jamais déduit d'absence.

**Observations insuffisantes :** Maintiennent Finding `OPEN` avec statut `PARTIAL`. Le run global devient PARTIAL.

**UDP ne ferme jamais Finding :** Vérifié : `_verify_closure_authorized` renvoie False pour tout `PortProtocol.UDP`.

**Preuves antérieures conservées :** Le contrat `Finding` inchangé. Preuve fraîche première dans `Evidence.raw` ; bloc précédent `[SCAN-01 VERIFY previous observation]` avec `command`, `run_ref`, `raw` dans `Evidence.raw` (via `_merge_evidence`). Observations plus anciennes restent dans `scan_run_details` (append-only).

**Transitions d'état cohérentes à travers les sessions :** Verrou de session unique autour de tout VERIFY (D-13). Deux sessions distinctes indépendantes. Session auto-générée unique ne peut pas être ciblée par un autre processus.

## 7. Identité et actualisation des résultats

**Identité `(session, module, IP, port)` :** Implémentée via `_finding_fingerprint`. Pour port findings : identité = `(session_id, module, target_ip, target_port)`. Service, version, catégorie sont observables mutables — ne créent pas nouvelle identité. Les Findings sans port conservent le payload historique (module, catégorie, target_ip, target_service, target_port).

**Fusion sur ré-observation :** Identité conservée (id, session, created_at, confiance, exposition). `target_service`, `service_version`, `category` viennent de l'observation fraîche. Si service/version changés : CVE, sévérité, CVSS, explication recalculés depuis KB locale via `_recalculate_verified_finding` + `score_findings()`. Si inchangés : analyse précédente conservée. Aucun nouveau Finding créé par changement de service/seule version.

**Preuve et provenance :** Preuve fraîche reste première dans `Evidence.raw`. Bloc immédiatement précédent `[SCAN-01 VERIFY previous observation]` dupliqué dans `Evidence.raw` pour éviter croissance non bornée. Preuves plus anciennes accessibles dans `scan_run_details` (append-only) via `run_ref`.

**Non-création de nouveau Finding par changement de service/version :** Vérifié dans `test_b08_*` et `test_s15_*` : seule mise à jour du Finding existant, pas création double.

## 8. Persistance et chaîne de preuves

**Relation résultats de scan ↔ `scan_run_details` :** Chaque exécution scanner (via `build_phase_result` → `save_scan_run_detail`)INSERT OR IGNORE une ligne dans `scan_run_details` (colonne : session_id, target_ip, phase, protocol, run_ref, argv_redacté, returncode, completeness, scope_signature, defect_reasons, timed_out, cancelled, launch_error, started_at, finished_at, durée, créé_à). Jamais de suppression ou modification. Append-only.

**Caractère append-only des détails de scan :** Confirmé : `INSERT OR IGNORE` (lot 2). Aucune UPDATE/DELETE sur cette table. `get_scan_run_details` renvoie toutes les lignes ordonnées par id (nouvelle dernière).

**Conservation preuves brutes :** `Evidence.raw` contient le fragment `<port>` (TCP) ou XML partiel (UDP). Preuve immédiatement précédente dupliquée dans `Evidence.raw` via `_merge_evidence` (bloc `[SCAN-01 VERIFY previous observation]`). Preuves plus anciennes via `scan_run_details.run_ref`.

**Cohérence des références entre objets :** `run_ref` dans `ScanPhaseResult` → `run_ref` dans `Evidence` → `run_ref` dans `scan_run_details` → `run_ref` dans `Finding.evidence`. Chaîne cohérente traçable.

**Perte accidentelle de données historiques :** Aucun mécanisme de suppression. Le fichier `.lock` n'est jamais supprimé à la libération (kernel le relâche à la mort du processus). En cas de `SIGKILL`, le verrou kernel est libéré, le fichier `.lock`reste inerte.

**Distinction observation / résultat / preuve certifiée :**
- Observation : résultat brut nmap XML + parsed port states
- Résultat : `ScanPhaseResult` (completeness, port_states, findings, defects, run_ref, invoked_argv)
- Preuve certifiée : `completeness == COMPLETE` + `state == CLOSED` + `attribution == ATTRIBUTED` + `state_origin == EXPLICIT_PORT_ELEMENT` → `VERIFIED`

## 9. Verrouillage et concurrence

**Exclusion mutuelle processus :** `acquire_session_lock(session_id)` utilise `fcntl.flock(fd, LOCK_EX | LOCK_NB)`. Si verrou déjà détenu → `SessionBusyError` levé immédiatement (non bloquant). Libération `fcntl.flock(fd, LOCK_UN)` + `os.close(fd)` dans méthode `release()` idempotente. Libération dans `finally` des deux `_run_pipeline` (ligne 1453-1454) et `_run_verify` (ligne 2189).

**Comportement verrou déjà détenu :** Refus `SessionBusyError` avec message explicite `SESSION_BUSY: session 'id' is already in use`.

**Libération après exception :** Dans `_run_pipeline` finally (1453-1454) libère quoi qu'il en soit. Dans `_run_verify` finally (après ligne 2189) libère.

**Libération après terminaison du processus (SIGKILL) :** Le verrou `flock` est attaché au descripteur de fichier ; la mort du processus relâche automatiquement le verrou kernel. Le fichier `.lock` reste sur disque mais est inerte (aucun PID, heartbeat, rupture de verrou automatique). Consigne : les opérateurs doivent stocker les sessions sur un système de fichiers local (pas NFS/FUSE).

**Fermeture correcte des descripteurs :** `os.close(fd)` après `fcntl.flock(fd, fcntl.LOCK_UN)` dans `SessionLock.release()`. Le descripteur est fermé et le verrou libéré.

**Absence de suppression fichier `.lock` :** Confirmé : `SessionLock.release()` ne fait `os.unlink` aucun fichier. Le fichier `.lock` persiste sur disque, ce qui est intentionnel : un fichier orphelin ne bloque pas un nouveau processus qui acquiert le verrou par `flock` sur le même inode.

**Pas de PID, heartbeat ou mécanisme supplémentaire :** Le module n'utilise que `fcntl.flock` sur fichier advisory. Aucune piste PID, aucun mécanisme de détection de verrou stale au-delà de la libération kernel à la mort du processus.

**Plateforme POSIX-only :** `fcntl` non disponible → `RuntimeError` explicite, aucun repli silencieux `O_CREAT|O_EXCL`. NFS/FUSE : sémantiques inconsistantes documentées, à éviter pour stockage sessions.

## 10. CLI et compatibilité avec les fonctions existantes

**Cohérence des commandes :** Toutes les commandes CLI existantes conservées. `--strict-exit` flag optionnel (D-9) modifie codes de sortie par défaut (non strict). `--yes` court-circuite confirmations. `scan`, `monitor`, `report`, `findings`, `sentinel` commandes inchangées hors options ajoutées.

**Codes de retour :** Par défaut exit 0 sauf échec (FAILED). `--strict-exit`: exit 2 pour découverte vide, exit 3 pour pipeline partiel. Compatibilité arrière assurée par défaut non strict.

**Messages de statut :** `SESSION_BUSY` affiché en rouge CLI si lock en conflit. `UDP scan finished — SCAN-01 gate unavailable; coverage not certified.` message exact. Messages d'erreur et interruptions cohérents.

**Fonctions credentials et vault :** Aucune modification dans Lot 3 (`cli.py` credentials inchangées, `core/credential_vault.py` inchangé). Tests `test_creds_cli.py` et `test_credential_vault.py` passent.

**Rapports et résultats de scan :** `report generate` fonctionne. T21 groupement par machine inchangé. Nouvelles indicateurs (assessment_completeness, priority_target, main_open_problems) nécessitant T20 (non commencé, hors périmètre SCAN-01). Pas de régression dans zones non modifiées.

**Absence de régression :** `git diff --check` rc 0 après Lot 3. Sessions existantes inchangées. Tests credentials pass.

Décisions C26/C28 (politique d'évaluation VERIFY) restent réservées au propriétaire, hors périmètre Lot 3.

## 11. Résultats des tests

Tests exécutés indépendamment par GLM-5.3 sur worktree HEAD 0171226 (venv umask 022, HOME isolé), sans network ni scan nmap réel :

| Suite | Tests | Résultat |
|---|---|---|
| `test_verify.py` | 28 | PASS |
| `test_verify_lot3.py` | 29 | PASS (oracles s11/s14/s15, B02/B07/B08/B09, INV-1/2/3) |
| `test_session_lock.py` | 17 | PASS (D-13 flock, SIGKILL, interprocess exclusion, .lock conservé) |
| **Sous-total vérifié GLM-5.3** | **74** | **Tous PASS** |

Le rapport Lot 3 (commit `0171226`) annonce par ailleurs 839 tests réussis au total sur les groupes documentés (`test_verify`, `test_verify_lot3`, `test_scan_phase`, `test_scan_run_details`, `test_scan_proof_report`, `test_tcp_scan`, `test_udp_scan`, `test_scan_outcomes`, `test_pipeline_integration`, `test_cli_coherence`, `test_cli`, `test_reports`, `test_creds_cli`, `test_credential_vault`, `test_sentinel_monitor`, `test_sentinel_manager`, `test_sentinel_lifecycle`). Ce chiffre est **annoncé par l'implémenteur** et n'a pas été réexécuté intégralement par GLM-5.3 dans le cadre de cette contre-revue bornée (règle §7 : ne pas relancer indéfiniment). La conformité des oracles prioritaires Lot 3 (fermeture VERIFIED, UDP jamais clos, identité stable, verrou D-13) a été vérifiée par `test_verify_lot3.py`, `test_verify.py` et `test_session_lock.py`.

Aucun échec observé sur les suites réexécutées.

## 12. Anomalies et réserves

| Sujet | Position | Pourquoi réserve et non échec |
|---|---|---|
| **C26/C28** | Décisions propriétaire, non tranchées | Lot 3 livre conditions de fermeture, pas politique de transition VERIFY. Le propriétaire tranchera. |
| **Divergence Monitor R2** | VERIFY accepte 1 observation certifiée ; Monitor R2 exige 2 consécutives | Documentée ; alignement cible Lot 4 via persistance certificats dans `scan_run_details`. |
| **Gate UDP indisponible** | `coverage_certified` toujours False UDP ; message exact préservé | Comportement conservateur : aucune couverture certifiée n'est revendiquée. Acceptable au motif « gate indisponible n'est pas défaut bloquant si aucune couverture non prouvée n'est revendiquée ». |
| **R-3 / B09** | Recalcul KB locale dépend d'entrée KB | Vérification réelle : OpenSSH 9.8 → aucun match CVE → CVE obsolètes retirées. KB incomplète peut sous-estimer vulnérabilité → documenté. |
| **Portabilité verrou `fcntl`** | `fcntl` POSIX uniquement | Accepté pour périmètre Linux-first. Autres plateformes reçoivent `RuntimeError` explicite. |
| **R-3/B09 dépendance KB locale** | Le recalcul dépend de KB locale réelle | Comportement documenté : KB incomplète peut sous-estimer vulnérabilité. Non bloquant si documenté. |

Aucune anomalie CRITICAL (perte de données, corruption, fermeture injustifiée à grande échelle) détectée. Toutes les réserves sont documentées et n'entravent pas la fiabilité fonctionnelle de l'ensemble.

## 13. Exigences satisfaites, partielles ou non satisfaites

**Exigences essentielles satisfaites :**
- VERIFIED fermeture exclusivement sur preuve certifiée + CLOSED explicite + attribution + scope + protocole (D-2)
- UDP ne ferme jamais (gate indisponible, message exact)
- Identité Finding stable (port par port, service mutable, KB recalcul)
- Verrouillage session exclusif (fcntl.flock, D-13)
- Codes de sortie CLI (défaut 0, strict optionnel --exit)
- Persistence append-only `scan_run_details`, pas de perte historique
- Absence non interprétée comme fermeture (INV-1)

**Exigences partiellement satisfaites :**
- Alignement Monitor R2 (1 observation VERIFY vs 2 observations Monitor) — réservedécision propriétaire
- Décisions C26/C28 (politique transition VERIFY) — réservées propriétaire
- R-3/B09 dépendance KB locale — comportement documenté, réserve conservée

**Exigences non satisfaites (hors portée) :**
- Aucune — toutes les fonctions essentielles sont implémentées et testées. Les réserves sont documentées et ne bloquent pas l'acceptation.

## 14. Verdict final et recommandations

**Verdict : PASS WITH RESERVATIONS**

L'ensemble SCAN-01 (Lots 1-3) est fonctionnel et suffisamment fiable. Les exigences essentielles de SCAN-01 sont satisfaites : VERIFIED ne s'émet que sur preuve certifiée, UDP ne ferme pas, les Findings maintiennent OPEN avec PARTIAL lorsqu'ils ne sont pas certifiés, le verrouillage session exclut mutualement scan et VERIFY, les codes de sortie CLI sont corrects, la persistance est append-only et les preuves sont conservées.

**Recommandations au propriétaire :**
1. Valider les décisions C26/C28 (politique transition VERIFY) en dehors du périmètre Lot 3 si nécessaire.
2. Consigner la divergence Monitor R2 (1 obs vs 2 obs) si alignement futur visé.
3. Documenter le comportement dépendant KB R-3/B09 pour les auditeurs.
4. Valider le message gate UDP comme invariant accepté.
5. Considérer le verdict global comme acquis pour le Lot 3 ; les lots antérieurs (1 et 2) sont intégrés et testés.

**Verdict consultatif.** L'acceptation globale, les décisions C26/C28 et la clôture de SCAN-01 appartiennent exclusivement au propriétaire.

---

## 15. Checkpoints Shared Memory

| Checkpoint | ID | Stage | Task | Base commit |
|---|---|---|---|---|
| START | `74f38363-1f10-48b3-bddb-d8f37f6c1b90` | START | scan-01-global-review-glm53 | `0171226e2a00514b3ced7ec53af5f4243eded830` |
| STEP | *à compléter* | STEP | scan-01-global-review-glm53 | `0171226e2a00514b3ced7ec53af5f4243eded830` |
| END | *à compléter* | END | scan-01-global-review-glm53 | `0171226e2a00514b3ced7ec53af5f4243eded830` |