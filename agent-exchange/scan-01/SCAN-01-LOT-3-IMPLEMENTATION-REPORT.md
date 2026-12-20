# SCAN-01 — Lot 3 — Rapport d'implémentation

**Objet** : VERIFY et identité des Findings — décisions D-2, D-6 et D-13.

**Statut final** : `PASS` (voir §13).

**Modèle** : DeepSeek V4.1 Flash 1214 Free (provider `opencode`), exécuté dans
OpenCode Code Mode.

**Date** : 2026-12-16.

---

## 1. Modèle et cadre d'exécution

| Élément | Valeur |
|---|---|
| Modèle | DeepSeek V4.1 Flash 1214 Free (`opencode/deepseek-v4.1-flash-free`) |
| Dépôt de référence | `/home/anonymous/sentinelX` |
| Worktree de travail | `/home/anonymous/sentinelX-scan-01-lot3` |
| Branche de livraison | `scan-01/lot3` |
| Base technique | `98132c294a33cd7b8101f2cfd8162d3f92707b22` (SCAN-01 Lot 2, branche `scan-01/lot2-deepseek`) |

Aucun réseau réel, aucun laboratoire et aucun scan nmap réel n'ont été utilisés
pour la validation : les contrôles sont remplacés à la frontière des scanners,
tandis que la certification, la base de connaissances, le scoring, la
persistance et l'orchestration VERIFY restent réels.

Le Lot 2 n'a pas été réimplémenté : la certification TCP
(`ScanPhaseResult`, `closure_proven`, `certify_tcp_run`) et `scan_run_details`
sont réutilisés tels quels. Aucun second système de certification ni validateur
dupliqué n'a été introduit.

---

## 2. État Git de départ

| Élément | Valeur |
|---|---|
| HEAD de `scan-01/lot2-deepseek` | `98132c294a33cd7b8101f2cfd8162d3f92707b22` |
| Message | `feat(scan): add phase proof chain and run details (SCAN-01 Lot 2)` |
| Worktree créé depuis | `98132c2` |
| Branche créée | `scan-01/lot3` |

Le worktree de Lot 3 est isolé. Les branches `main`, `scan-01/impl` et
`scan-01/lot2-deepseek` n'ont pas été modifiées. Aucun merge, rebase, reset,
clean, stash ni force-push n'a été exécuté.

---

## 3. Livraison

| Élément | Valeur |
|---|---|
| Branche | `scan-01/lot3` |
| Commit d'implémentation | `aaad4a696eb22bb5bd965cfdcc3eacfaa998c90f` |
| Parent | `98132c294a33cd7b8101f2cfd8162d3f92707b22` |
| Push | branche poussée sur `origin/scan-01/lot3` (implémentation) ; le présent rapport est le commit de documentation poussé au-dessus |

---

## 4. Fichiers modifiés

| Fichier | Nature | Justification |
|---|---|---|
| `cli.py` | modifié | D-2 (fermeture prouvée), D-6 (identité, fusion, recalcul CVE, preuve), D-13 (verrou VERIFY), affichage `SESSION_BUSY` |
| `core/session_lock.py` | modifié | D-13 : remplacement de `O_CREAT\|O_EXCL` par `fcntl.flock` exclusif non bloquant |
| `detect/tcp_scan.py` | modifié (additif) | Propagation de `phase_result` par `tcp_scan_port_state`, sans quoi VERIFY ne peut pas consommer la certification Lot 2 |
| `tests/test_session_lock.py` | réécrit | Nouveau contrat `flock`, fichier `.lock` conservé, `SIGKILL`, interprocess, exclusion scan/VERIFY |
| `tests/test_verify.py` | adapté | Les fermetures positives exigent désormais une preuve certifiée ; aucune attente d'absence-comme-preuve n'est conservée |
| `tests/test_verify_lot3.py` | créé | Oracles permanents s11/s14/s15, B02/B07/B08/B09, INV-1/2/3 |
| `agent-exchange/scan-01/SCAN-01-LOT-3-IMPLEMENTATION-REPORT.md` | créé | Présent rapport |

Fichiers protégés **non modifiés** (vérifié par `git status` et `git diff`) :

- `core/scan_context.py`, `core/process_control.py`, `core/scan_comparability.py` ;
- `detect/udp_scan.py` (gate UDP intacte, message exact préservé) ;
- `core/database.py` (aucun changement de schéma ni de structure de persistance) ;
- les zones credentials de `cli.py` et `core/credential_vault.py` ;
- `docs/` et les documents canoniques ou de suivi.

---

## 5. D-2 — Fermeture d'un Finding de port

### 5.1 Règle implémentée

Un Finding de port (`tcp_scan`) ne peut passer à `VERIFIED` que si **toutes**
les conditions suivantes sont réunies :

1. le contrôle VERIFY a produit un `ScanPhaseResult` réel (run certifié Lot 2) ;
2. le protocole du run est TCP ;
3. la cible du run est exactement `finding.target_ip` ;
4. le port du Finding appartient au scope effectif du run
   (`expand_scope(phase_result.scope_signature)`) ;
5. `closure_proven(phase_result, port)` est vrai, c'est-à-dire :
   - `completeness == COMPLETE` ;
   - état `CLOSED` ;
   - `Attribution.ATTRIBUTED` ;
   - `StateOrigin.EXPLICIT_PORT_ELEMENT` (élément `<port>` explicite, jamais un
     agrégat `extraports`).

La fonction centrale est `cli.py::_verify_closure_authorized`. Elle réutilise
`closure_proven` et `expand_scope` du Lot 2 ; elle n'ajoute aucune second
validateur de complétude.

### 5.2 Comportements négatifs

Restent `OPEN`, avec un run VERIFY `PARTIAL` lorsque l'absence n'est pas
prouvée :

- run `INCOMPLETE`, `FAILED`, `TIMEOUT`, `CANCELLED` ou `UNKNOWN` ;
- port absent des états du run ;
- port hors du scope effectif ;
- preuve non attribuée (`NOT_LISTED`, `AMBIGUOUS`) ou agrégée ;
- état `FILTERED` ou `OPEN_OR_FILTERED` ;
- XML tronqué ou exécution sans preuve certifiée ;
- simple absence de Finding courant sans certification.

Aucun nouveau statut n'a été créé. Le Finding conserve son statut d'origine et
le run global est `PARTIAL`, jamais `SUCCESS` trompeur.

### 5.3 Règles de misconfiguration

Les Findings de règle (`misconfig_detection.*`) ne sont pas des identités de
port. Leur absence n'est acceptée que si un contrôle TCP **COMPLET et certifié**
a observé **tous** les ports du scope comme éléments explicites `ATTRIBUTED` en
`OPEN` ou `CLOSED`. Une règle adossée à UDP (`snmp_exposed`) ne ferme jamais.

### 5.4 UDP

La gate UDP reste indisponible. Aucune fermeture UDP n'est mécaniquement
possible, même sur un `CLOSED` explicite forgé : `_verify_closure_authorized`
refuse tout `PortProtocol.UDP`. Le message exact est préservé :

> `UDP scan finished — SCAN-01 gate unavailable; coverage not certified.`

`detect/udp_scan.py` n'a pas été modifié.

---

## 6. D-6 — Identité stable, mise à jour et recalcul

### 6.1 Identité

Pour un Finding de port, l'identité est
`(session_id, module/protocole, target_ip, target_port)`. Le service, la
version et la catégorie sont des observations mutables et ne créent plus une
nouvelle identité. TCP et UDP restent distincts (le module fait partie de la
clé). Les Findings sans port conservent exactement l'ancienne identité
(module, catégorie, IP, port, service) : leur comportement n'a pas été changé.

### 6.2 Fusion sur ré-observation

Lorsqu'un Finding identique est ré-observé :

- l'`id`, la session, `created_at`, la confiance et l'exposition d'origine sont
  conservés ;
- `target_service`, `service_version` et `category` viennent de l'observation
  fraîche ;
- si le service ou la version a changé, les CVE, la sévérité, le CVSS et
  l'explication sont recalculés depuis la base de connaissances locale réelle,
  puis `score_findings()` recalculé ; les anciennes CVE obsolètes sont retirées
  (si la nouvelle version n'a aucun match, la liste devient vide) ;
- si le service et la version n'ont pas changé, l'analyse précédente est
  conservée ;
- aucun nouveau Finding n'est créé du seul fait d'un changement de service ou
  de version, et aucun `VERIFIED` n'est prononcé pour ce seul changement.

### 6.3 Preuve et provenance

Le contrat `Finding` et le schéma SQLite n'ont pas été modifiés. La preuve
fraîche reste première dans `Evidence.raw` ; la preuve immédiatement précédente
est conservée dans un bloc clairement délimité
`[SCAN-01 VERIFY previous observation]` avec son `command`, son `run_ref` et son
`raw`. Les observations plus anciennes restent accessibles dans la table
append-only `scan_run_details` via leurs `run_ref`. Aucune preuve n'est
supprimée silencieusement.

---

## 7. VERIFY — avant / après

| Aspect | Avant Lot 3 | Après Lot 3 |
|---|---|---|
| Fermeture | Toute absence après un contrôle « réussi » pouvait produire `VERIFIED`, y compris sur `open\|filtered` UDP ou run non certifié | `VERIFIED` uniquement sur preuve certifiée + `CLOSED` explicite + attribution + scope + protocole ; sinon `PARTIAL` |
| UDP `open\|filtered` | Pouvait fermer (B02) | Finding maintenu `OPEN`, run `PARTIAL` |
| Changement de service/version | Ancien Finding `VERIFIED` + nouveau Finding `OPEN` ; CVE/sévérité figées | Même Finding mis à jour, CVE/sévérité/CVSS/explication recalculés |
| Preuve | Preuve d'origine recopiée, observation fraîche perdue | Preuve fraîche + bloc précédent + ligne `scan_run_details` |
| Concurrence | Aucun verrou VERIFY | Verrou de session unique autour de tout le VERIFY, exclusion mutuelle avec le scan |
| Session occupée | Erreur générique `VERIFY failed` | Message explicite `SESSION_BUSY` et code de sortie 1 |

---

## 8. Scénarios et oracles

| Oracle | Test(s) permanent(s) | Résultat |
|---|---|---|
| s11 — fermeture certifiée | `test_s11_complete_explicit_closed_run_verifies_port_finding`, `test_s11_cli_verify_reports_success_only_for_certified_closure` | PASS |
| s11/INV-1 — absence non prouvée | `test_inv1_plain_closed_state_without_certificate_never_closes`, `test_inv1_aggregate_state_never_closes`, `test_inv1_filtered_port_never_closes` | PASS |
| D-2 — run non complet | `test_d2_non_complete_run_never_closes` (INCOMPLETE/FAILED/TIMEOUT/CANCELLED/UNKNOWN) | PASS |
| D-2 — attribution/scope/cible/protocole | `test_d2_unattributed_state_never_closes`, `test_d2_out_of_scope_port_never_closes`, `test_d2_missing_scope_signature_never_closes`, `test_d2_absent_port_state_never_closes`, `test_d2_wrong_target_never_closes`, `test_d2_tcp_finding_rejects_udp_proof` | PASS |
| s14/B02 — UDP `open\|filtered` | `test_s14_b02_udp_open_or_filtered_keeps_finding_open_and_partial`, `test_s14_cli_udp_open_or_filtered_is_partial_not_verified` | PASS |
| UDP — aucun `CLOSED` ne ferme | `test_udp_explicit_closed_run_still_cannot_close`, `test_udp_gate_message_is_preserved_verbatim` | PASS |
| INV-3 — `OPEN_OR_FILTERED` | `test_inv3_open_or_filtered_udp_never_concludes_either_way` | PASS |
| B08 — identité | `test_b08_fingerprint_ignores_service_and_version_but_not_module_or_port`, `test_non_port_fingerprint_keeps_the_historic_service_identity`, `test_b08_service_change_on_the_same_port_updates_one_finding` | PASS |
| s15/B07/B09 — version fraîche | `test_s15_b07_b09_fresh_version_without_kb_match_drops_old_cves`, `test_s15_fresh_version_matching_kb_applies_new_cves`, `test_s15_no_new_finding_is_created_solely_by_a_version_change` | PASS |
| Misconfiguration | `test_misconfig_absence_requires_a_complete_certified_control`, `test_misconfig_absence_on_complete_certified_control_can_verify` | PASS |

Vérification réelle de la base de connaissances : `OpenSSH 9.8` n'a aucun match
(les CVE obsolètes sont donc retirées) ; `OpenSSH 6.0` correspond à l'entrée
`CVE-2016-6515` (sévérité haute, CVSS 7.8), appliquée par le recalcul.

---

## 9. D-13 — Verrou advisory `fcntl.flock`

### 9.1 Contrat

- chemin inchangé : `<base de données de session>.lock` ;
- acquisition `fcntl.flock(fd, LOCK_EX | LOCK_NB)` : exclusive et non bloquante ;
- un verrou déjà tenu produit `SessionBusyError`, jamais une attente silencieuse ;
- libération explicite (`LOCK_UN` puis `close`) sur tous les chemins normaux et
  d'exception, `release()` idempotent ;
- le fichier `.lock` n'est **jamais** supprimé à la libération (supprimer un
  fichier de verrou pendant qu'un autre processus l'attend casse l'exclusion) ;
- aucun PID, heartbeat ni auto-récupération : un fichier orphelin après
  `SIGKILL` est inerte, le kernel relâche le verrou à la mort du processus ;
- plateforme sans `fcntl` : `RuntimeError` explicite, aucun repli faible
  silencieux ; limite NFS/FUSE documentée.

### 9.2 Portée

Le même verrou protège le scan et VERIFY sur une session :

- `_run_pipeline` acquiert le verrou avant toute écriture de session lorsque
  l'identifiant de session est choisi par l'appelant (le seul cas où un autre
  processus peut le connaître), puis le libère dans son `finally` ;
- `_run_verify` acquiert un unique verrou autour de l'opération complète
  (lecture, contrôles, recalculs, écritures) et le libère dans son `finally` ;
- aucun double acquis et aucun deadlock : les contrôles VERIFY n'acquièrent pas
  le verrou ; le pipeline n'appelle jamais VERIFY ;
- deux sessions distinctes restent indépendantes.

### 9.3 Tests

`tests/test_session_lock.py` (17 tests, PASS) couvre :

- second acquis refusé (`SessionBusyError`) ;
- réacquisition après libération normale ;
- libération sur exception ;
- `SIGKILL` d'un processus détenteur : le verrou kernel est libéré, le fichier
  `.lock` reste présent ;
- fichier `.lock` obsolète sans blocage ;
- `.lock` non supprimé à la libération ;
- exclusion mutuelle scan ↔ VERIFY ;
- sessions distinctes indépendantes ;
- tests interprocess réels (sous-processus Python, pas seulement des mocks).

---

## 10. Résultats exacts des suites

Campagne finale exécutée avec `/usr/bin/python3 -m pytest -q` dans le worktree
`/home/anonymous/sentinelX-scan-01-lot3`, sur le code final.

| Suite | Résultat |
|---|---|
| `tests/test_verify.py` | 28 passed |
| `tests/test_verify_lot3.py` | 29 passed |
| `tests/test_scan_phase.py` | 26 passed |
| `tests/test_scan_run_details.py` | 14 passed |
| `tests/test_session_lock.py` | 17 passed |
| `tests/test_scan_proof_report.py` | 3 passed |
| `tests/test_tcp_scan.py` | 142 passed |
| `tests/test_udp_scan.py` | 26 passed |
| `tests/test_scan_outcomes.py` | 38 passed |
| `tests/test_pipeline_integration.py` | 1 passed |
| `tests/test_cli_coherence.py` | 54 passed |
| `tests/test_reports.py` (85) + `tests/test_creds_cli.py` (27) + `tests/test_credential_vault.py` (31) | 143 passed |
| `tests/test_cli.py` | 111 passed |
| `tests/test_sentinel_monitor.py` (35) + `tests/test_sentinel_manager.py` (74) | 109 passed |
| `tests/test_sentinel_lifecycle.py` | 98 passed |

Total : **839 tests passés, aucun échec** sur le code final.

Aucune suite Sentinel Monitor n'a été modifiée. Les suites
`tests/test_creds_cli.py` et `tests/test_credential_vault.py` passent, ce qui
confirme la préservation des contrats credentials.

Note d'honnêteté : une exécution antérieure de `tests/test_sentinel_lifecycle.py`
sous charge système élevée (load average ~16 sur 4 cœurs, mémoire sous pression)
a produit des timeouts de barrières de test sur quatre tests, puis sur un autre
lors d'une seconde exécution ; chaque test concerné passe isolément et la
réexécution complète finale sur le code livré donne **98 passed**. Ces timeouts
sont des attentes de synchronisation de sous-processus, sans assertion liée au
Lot 3 ; aucune régression fonctionnelle n'a été observée.

---

## 11. Préservation credentials et contrats TOOL-01

- Les fonctions credentials de `cli.py` (`_require_unprivileged_credentials`,
  `_credential_error`, `_open_credential_vault`) et
  `core/credential_vault.py` n'ont pas été touchées.
- Les tests `tests/test_creds_cli.py` et `tests/test_credential_vault.py`
  passent.
- Les contrats TOOL-01 consommés en lecture seule (`core/scan_context.py`,
  `core/process_control.py`, `core/scan_comparability.py`) n'ont pas été
  modifiés. L'évaluateur `assess_verify_closure` n'est pas branché : C26/C28
  restent des décisions propriétaire non tranchées, avec
  `OWNER_DECISION_REQUIRED` et `status_effect=NONE`. Le Lot 3 livre les
  préconditions de fermeture, pas la politique de transition.
- Aucun changement de schéma ni de structure de persistance dans
  `core/database.py`.

---

## 12. Décisions restantes et réserves

1. **C26/C28** : l'évaluateur de politique VERIFY n'est pas branché. Le Lot 3
   ne convertit aucune décision propriétaire non prise en autorité de fermeture
   implicite.
2. **Divergence Monitor R2** : VERIFY accepte une seule observation certifiée,
   alors que Sentinel Monitor exige deux observations consécutives. Divergence
   documentée ; alignement cible au Lot 4 via la persistance des certificats
   dans `scan_run_details`.
3. **Gate UDP** : indisponible ; aucune fermeture UDP possible, message exact
   conservé. Aucune gate n'a été inventée ni modifiée.
4. **R-3 / B09** : le recalcul dépend de la base de connaissances locale. La
   vérification réelle montre qu'OpenSSH 9.8 n'a aucun match, donc les CVE
   obsolètes sont retirées conformément à D-6 ; si la KB est incomplète, ce
   comportement peut sous-estimer une vulnérabilité et doit rester documenté.
5. **Portabilité du verrou** : `fcntl.flock` est POSIX. Les plateformes sans
   `fcntl` échouent explicitement ; NFS/FUSE doivent être évités pour le
   stockage des sessions.
6. **Preuve D-6** : seule la preuve immédiatement précédente est dupliquée dans
   `Evidence.raw` pour éviter une croissance non bornée ; les preuves plus
   anciennes restent dans `scan_run_details` (append-only).
7. **Verrou des sessions auto-générées** : le pipeline ne prend le verrou que
   lorsque la session est explicitement nommée. Un identifiant auto-généré est
   unique et ne peut pas être ciblé par un autre processus ; VERIFY, qui exige
   toujours une session existante, prend toujours le verrou.
8. Aucune revendication d'acceptation globale SCAN-01 : ce rapport couvre
   uniquement le Lot 3.

---

## 13. État Git final et statut

| Élément | Valeur |
|---|---|
| Branche | `scan-01/lot3` |
| Commit | `aaad4a696eb22bb5bd965cfdcc3eacfaa998c90f` (implémentation) ; le présent rapport est le commit de documentation au-dessus |
| Parent | `98132c2` |
| Worktree | propre après commit du rapport |
| Push | `origin/scan-01/lot3` à jour (implémentation poussée ; rapport poussé au-dessus) |
| Fichiers protégés | inchangés |
| Branches `main`, `scan-01/impl`, `scan-01/lot2-deepseek` | inchangées |

**Statut final : `PASS`.**

Le Lot 3 est implémenté, testé et livré sur sa branche dédiée. Les décisions
C26/C28 restent hors périmètre et ne sont pas revendiquées comme tranchées.
Toute acceptation globale de SCAN-01 reste du ressort du propriétaire.
