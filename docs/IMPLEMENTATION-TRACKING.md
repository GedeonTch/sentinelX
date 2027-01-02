# SentinelX — Suivi opérationnel de l'implémentation

**Fichier portable — utilisable par tout agent : Kiro, Arena, Claude, ou autre.**
**Référence pour les décisions et spécifications : `docs/MASTER-REFERENCE.md`.**
**Référence pour T23-B et T21 en détail : `ARENA.md` révision 13 (téléchargements propriétaire).**
**Réconciliation finale V1 du 2027-01-02 (mission SENTINELX-V1-FINAL-RECONCILIATION-AND-TEST-01) :** branche candidate `final/sentinelx-v1-reconciliation-01` basée sur `origin/integrate/ci-green-remediation-01` = `01c93d2` (CI run `52942818441` success, 4868 passed / 2 skipped) ; statuts Packaging/CLI, AUTO-SCAN, ARP/OS, TOOL-01 enum4linux, Update Checker et CI réconciliés avec les preuves Git ; politique définitive du timer Update Checker (lundi 09:00 CAT + secours conditionnel 22:00 CAT) implémentée et testée ; CVE-SAFETY-01 Phase 2B documentée sans nouvelle résolution ; 7 modifications locales du workspace principal préservées et NETID-PROVISIONAL reporté en VNext ; aucune intégration officielle ni acceptation propriétaire inventée.
**Réconciliation documentaire du 2026-12-26 (mission NETLAB-DOCUMENTATION-RECONCILIATION-01) :** statuts des tickets et identifiants DEC-xx réconciliés avec `origin/a4-arena` HEAD `982a7fd` (référence historique de cette mission, remplacée depuis par l'état vérifié ci-dessous) ; blocs obsolètes corrigés ; aucune suppression de preuve ni de réserve, aucune acceptation inventée.
**Clôture T22 du 2026-12-26 (mission T22-CREDENTIALS-V1-INTEGRATION-CLOSURE-01) :** décision propriétaire APPROVED — INTEGRATE AND CLOSE ; correctif `54f475f` intégré par le merge `b46811d` ; verdict final `T22 — CLOSED — PASS`.
**Intégration NETLAB-SCAN-VALIDATION-DEFECTS-FIX-01 du 2026-12-26 (mission NETLAB-SCAN-VALIDATION-DEFECTS-INTEGRATION-AND-CLOSURE-01) :** décision propriétaire APPROVED — INTEGRATE AND CLOSE ; correctifs D-01 à D-05 (`4e3a741`) et preuves de validation intégrés dans `origin/a4-arena` (base `dad635a0`) par le merge non-fast-forward `39b6df43cc6edbdb9e4cc6ecab6787da6cbc6497`, sans conflit ; verdict final `NETLAB-SCAN-VALIDATION-DEFECTS-FIX-01 — INTEGRATED — PASS WITH RESERVATIONS`.
**Livraison NETLAB-DISCOVER-ARP-AND-OS-SEPARATION-01 du 2026-12-26 (branche isolée `netlab/discover-arp-os-separation-01`, base `070e778`) :** correction D1/D2 livrée et testée sur branche dédiée ; aucune décision propriétaire et aucune intégration `a4-arena` à ce stade ; verdict proposé `PASS WITH RESERVATIONS` (validation réelle sudo/ARP interactive non exécutée). **Mise à jour 2027-01-02 : intégrée depuis via `f2e10be` / merge `9a65168` (voir bloc NETLAB-DISCOVER-ARP-AND-OS-SEPARATION-01 ci-dessous).**
**Livraison historique SENTINELX-REPOSITORY-UPDATE-CHECKER-01 du 2026-12-29 (branche isolée `feature/sentinelx-repository-update-checker-01`, base `origin/a4-arena` = `ddd1fa4`, commit `19942b2`) :** Repository Update Checker Git (`netlab update check|fetch|apply`) implémenté, testé et poussé sur branche dédiée ; **non intégré à `a4-arena` à la date de cette livraison** (depuis intégré à `origin/a4-arena` via `9af2a87`/`140fc76`, voir ci-dessous) ; aucune modification du workspace principal ni de la branche de synchronisation locale ; rapport `agent-exchange/SENTINELX-REPOSITORY-UPDATE-CHECKER-01-REPORT.md`.
**Intégration et vérification hebdomadaire SENTINELX-REPOSITORY-UPDATE-CHECKER-INTEGRATION-AND-WEEKLY-SCHEDULE-01 du 2026-12-30 :** Repository Update Checker (`feature/sentinelx-repository-update-checker-01`, HEAD `31c4b02`) intégré dans `a4-arena` local après clôture de la synchronisation locale DeepSeek (`9cf7416`) par le merge `9af2a87` ; travaux locaux non commités préservés (7 fichiers suivis, index vide) ; vérification hebdomadaire non destructive ajoutée (`140fc76`) : `netlab update schedule enable|disable|status`, timer `systemd --user` `sentinelx-update-check.timer` (`OnCalendar=Mon *-*-* 09:00:00`, `Persistent=true`), service exécutant uniquement `update check --scheduled` en lecture seule ; timer activé et vérifié ; rapports `agent-exchange/SENTINELX-REPOSITORY-UPDATE-CHECKER-INTEGRATION-01-REPORT.md` et `agent-exchange/SENTINELX-REPOSITORY-UPDATE-WEEKLY-SCHEDULE-01-REPORT.md` ; réserve : revue indépendante Kiro ciblée du timer à réaliser.

**Rattrapage réseau SENTINELX-UPDATE-CHECK-NETWORK-RECOVERY-01 du 2026-12-30 :** extension `core/update_recovery.py` et option interne `update check --scheduled --retry-probe` ; un échec `NETWORK ERROR` d'une échéance hebdomadaire enregistre `RETRY_PENDING` dans `~/.netlab/update_check/retry_state.json` (0600, répertoire 0700) ; sondage léger toutes les 5 minutes du serveur Git configuré (hôte/port du remote, sans `git ls-remote`) via le timer utilisateur `sentinelx-update-check-retry.timer`, actif uniquement si un rattrapage est en attente ; verrou `flock`, tentative marquée consommée avant l'exécution, une seule vérification Git en lecture seule, aucun deuxième rattrapage, aucune erreur d'authentification rattrapée, `disable` annule le rattrapage ; 28 tests dédiés PASS et suites ciblées PASS ; rapport `agent-exchange/SENTINELX-UPDATE-CHECK-NETWORK-RECOVERY-01-REPORT.md` ; réserve : revue indépendante Kiro ciblée du nouveau mécanisme à réaliser.

**Réconciliation finale V1 du 2027-01-02 — décisions et corrections intégrées au candidat :**
- **Timer Update Checker :** politique définitive lundi 09:00 CAT + secours conditionnel lundi 22:00 CAT (état hebdomadaire `weekly_state.json`, verrou partagé `retry.lock`, `Persistent=true`) implémentée dans `core/update_schedule.py`, `core/update_recovery.py`, `cli.py`, `tests/test_update_schedule.py`, `tests/test_update_schedule_fallback.py` et `docs/REPOSITORY-UPDATE-CHECKER.md` ; 71 tests ciblés PASS.
- **Packaging / Interactive CLI :** note de correction : le merge `5ee0c53` a un arbre identique à `3cfde57` (`git diff 3cfde57 5ee0c53` vide) ; les statistiques « 18 files, +2553/-45 » décrivent `9b2f9e9..18abefc` ; changements fonctionnels déjà présents via `52f6aa6`, `2603ad8`, `eb91cff` ; rapports historiques conservés.
- **Auto Scan CVE/scoring :** `feb888b`, `febc002`, `c292123`, rapport d'intégration `3cfde57` — `INTEGRATED — PASS`.
- **ARP/OS separation :** `f2e10be` intégré via le merge `9a65168` ; validation réelle sudo/ARP `NOT VERIFIED`, acceptation propriétaire non consignée.
- **TOOL-01 enum4linux user path :** `04f87b0`, `4a26461`, `3ddeed7`, `87410c7` intégrés dans `origin/a4-arena` (via `9a65168`) ; revue indépendante Kiro et validation SMB réelle disponibles ; acceptation propriétaire non consignée ; C26/C28 toujours `OWNER_DECISION_REQUIRED`.
- **CI :** remédiation intégrée au candidat via `01c93d2` (patch-id équivalents `f4615ff`/`ef75108`/`7179720`, run `52942818441` success, 4868 passed / 2 skipped) ; rapport formel `SENTINELX-CI-GREEN-INTEGRATION-01` absent (écart documenté) ; `origin/a4-arena` reste rouge avant intégration.
- **CVE-SAFETY-01 Phase 2B :** 7 entrées CONDITIONAL (6 actives + ProFTPD documentaire inactive) documentées dans `docs/CVE-SAFETY-01-PHASE2B-RECONCILIATION.md` ; clôture propriétaire `CLOSED WITH RESERVATIONS` du 2026-12-17 conservée ; aucune nouvelle CVE résolue, aucune acceptation de risque prononcée ; liste nominative des « 5 CONDITIONAL » introuvable (écart documenté).
- **Modifications locales :** 7 fichiers suivis du workspace principal préservés (diff SHA-256 `cee8334dfce47fc695bdc59570a06ae7fc02668671929940ca2990dd7f818400`) ; NETID-PROVISIONAL-BASELINE-01 reporté en VNext (aucune intégration).

---

## Règles de travail des agents

Ces règles s'appliquent à tout agent lisant ou modifiant ce fichier.

1. **Vérifier le dépôt avant de modifier un statut.** `git log`, `git show --stat`, grep sur les sources, exécution des tests. Un rapport d'agent précédent n'est pas une preuve.
2. **`[x]` uniquement quand les critères d'acceptation sont satisfaits et les preuves vérifiées.** Pas seulement "le code existe" ou "les tests passent".
3. **`[-]` pour une tâche en cours.** Préciser ce qui est terminé et ce qui reste.
4. **Conserver les tâches différées, refusées ou annulées.** Ajouter une note avec justification. Ne jamais supprimer silencieusement.
5. **Distinguer : réserve acceptée ≠ défaut connu ≠ tâche terminée.** Une réserve acceptée est documentée mais ne bloque pas la clôture du ticket.
6. **Ne pas considérer un ancien rapport d'agent comme preuve suffisante.**
7. **Ne pas modifier les décisions approuvées** (§5 du MASTER-REFERENCE.md). Ces changements requièrent l'autorisation explicite du propriétaire.
8. **Proof line obligatoire pour chaque sous-tâche `[x]`.** Format : `Proof: ✓ <résultat observé>`.

### Ce que les agents NE peuvent PAS décider seuls

- Modifier le périmètre V1
- Changer l'architecture ou le pipeline
- Modifier une décision déjà approuvée
- Changer l'ordre officiel de la feuille de route
- Ajouter, supprimer, annuler ou différer une tâche
- Considérer une proposition technique comme une décision validée

---

## Format des tâches

```markdown
### TICKET-ID — Titre court

**Objectif :** Une phrase.
**Branche :** `nom-branche`
**Base commit :** `xxxxxxx`
**Fichiers :** `fichier1.py`, `fichier2.py`
**Statut :** [ ] Non commencé / [-] En cours / [x] Terminé (commit `xxxxxxx`)

#### Phase N — Description

- [ ] Sous-tâche
  - Proof: ce qu'il faut vérifier
- [x] Sous-tâche terminée
  - Proof: ✓ résultat observé
```

---

## État général du projet (branche `a4-arena`)

```
Branche   : a4-arena (développement) ; branche candidate finale : final/sentinelx-v1-reconciliation-01.
            HEAD de référence vérifié le 2027-01-02 : base candidate 01c93d2753df6582a0a6a7db3c3a612b48a4159a
            (origin/integrate/ci-green-remediation-01) ; origin/a4-arena = c7258f52c7018255d18f3e3d79f3ee7bc414ec5a ;
            origin/main = 8366722f742fcab0c76881b3b74629025b84eb44.
            La référence historique 982a7fd de la réconciliation du 2026-12-26 n'est plus l'état courant.
Tests     : CI GitHub Actions run 52942818441 sur 01c93d2 (2026-12-31) : success, 4868 passed, 2 skipped, 0 failed.
            Campagne locale complète du candidat final : voir agent-exchange/SENTINELX-V1-FINAL-RECONCILIATION-AND-TEST-01-REPORT.md §8.
            Mesures historiques conservées (non re-exécutées lors des réconciliations) :
            L3 lot 3 : 122 passed (comparabilité) ; 257 passed (scan_context) ;
            285 passed (scan_context + verify) ; D5-B 150 ; présentation 47 ; WL-CLI 2443 ;
            D1 2462 ; L2 52 ; L3 lot 1 125 ; L3 lot 2 257 normal + 257 PYTHONINTMAXSTRDIGITS=0 ;
            intégration TOOL-01 : 1441 passed (1 échec préexistant prouvé sur a4-arena).
            Lifecycle : flakiness préexistante.
Workspace : le workspace principal contient des changements non commités et non suivis
            préexistants, non attribués ici ; ils ne font pas partie de cette livraison.
            Les 7 fichiers suivis modifiés (NETID-PROVISIONAL-BASELINE-01) sont préservés intacts :
            diff SHA-256 cee8334dfce47fc695bdc59570a06ae7fc02668671929940ca2990dd7f818400 (vérifié avant/après mission) ;
            ils ne sont pas intégrés au candidat (décision report VNext, voir rapport final §4).
            Les fichiers non suivis conservés comprennent notamment `.vscode/`,
            `agent-exchange/ecc-audit/`, `agent-exchange/scan-01/`, `agent-exchange/t25/`,
            et divers rapports de missions en cours.
TOOL-01   : L0 43fea29 · L1 095f023 · L2 f0baff3 · L3 lot 1 db3c25a · L3 lot 2 98f6992 · L3 lot 3 22f6b7a
            Lots L3 1, 2 et 3 acceptés individuellement par le propriétaire ; lot 1 ratifié le 2026-12-04,
            lot 2 accepté le 2026-12-05 (contre-revue Antigravity : PASS), lot 3 accepté le 2026-12-06
            (contre-revue Copilot : PASS_WITH_RESERVATIONS).
            TOOL-01 global reste non accepté. L3 lots 4-5, L4, L5, L6 et L7 (79ef193, 528c95f, 449a635,
            a3bf636 + 162173c, 23a772f, 9670041, ee59325) ont été livrés sur la branche tool-01/completion
            puis intégrés dans a4-arena par le merge a76d9e8 (2026-12-22) ; correction R-1 (commit 58db5e4)
            appliquée. Réserves maintenues : DTD lot 2 NON PROUVÉ, C26/C28 OWNER_DECISION_REQUIRED,
            D1/Windows [LAB]/[DEFERRED]. Rapports : agent-exchange/tool-01/TOOL-01-COMPLETION-REPORT.md,
            agent-exchange/integration/TOOL-01-FINAL-INTEGRATION-REPORT.md.
D1        : accepté par le propriétaire le 2026-11-26 (audit Arena 5 : PASS) ; commit 163a73c
SENTINEL-WL-CLI : accepté avec réserves (Arena 5 : PASS WITH RESERVATIONS)
            réserve mineure : `return True` inatteignable dans `remove_mac()`
SMB-01    : intégré et poussé (6274446) ; acceptation propriétaire non consignée (statut « acceptation à confirmer »)
            SMB-02 clôturé ; SMB-03/04/05 commités et poussés
Nettoyage : .vscode/settings.json supprimé dans 6af1f72 (poussé)

Intégrations récentes sur a4-arena (merges vérifiés, 2026-12-17 → 2026-12-30 ; origin/a4-arena = c7258f5 le 2027-01-02) :
CONFIDENCE-CLI (85870ac/7fe08ed, acceptée 2026-12-17) · CVE-SAFETY-01 (caf1078, CLOSED WITH RESERVATIONS 2026-12-17) ·
T20 (23a8d04) · FINDINGS-LIST-ENRICHMENT-01 (70fcf95) · REP-01 (8ea9ffb) · CLI-01 (5f21969) ·
SCAN-SUDO-01 (6c0b746) · SCAN-01 Lots 1–3 (8ae0a85, OWNER ACCEPTED WITH RESERVATIONS 2026-12-17) ·
T24 (c7ed823) · CLI-UX-01-B (6d051a4) · SENTINEL-NETID-01 (c2f6f4b) · SCO-03 (3621e35) ·
NETLAB-SCAN-MODES-01 (02666af) · D6-C3 (1a63663) · T23-B silent event state (d9509ab) ·
A2-01/DEC-11 (02591f1) · T22 (b46811d, CLOSED — PASS, 2026-12-26) · SENTINEL-MONITOR-DISCOVERY-SUDO-DESIGN-01 (982a7fd, étude de conception uniquement) ·
NETLAB-SCAN-VALIDATION-DEFECTS-FIX-01 (39b6df4, INTEGRATED — PASS WITH RESERVATIONS, 2026-12-26) ·
NETLAB-DISCOVER-ARP-AND-OS-SEPARATION-01 (f2e10be via merge 9a65168, INTEGRATED, validation réelle NOT VERIFIED) ·
TOOL-01-ENUM4LINUX-NG-USER-PATH-CONFIG-01 (04f87b0..87410c7 via 9a65168, INTEGRATED, acceptation non consignée) ·
Packaging/Interactive CLI (52f6aa6/2603ad8/eb91cff/18abefc, merge 5ee0c53 à arbre identique à 3cfde57, INTEGRATED — PASS WITH RESERVATIONS) ·
AUTO-SCAN-SCORING-CVE-FIX-01 (feb888b/febc002/c292123/3cfde57, INTEGRATED — PASS) ·
Repository Update Checker + timer + network recovery (19942b2..140fc76, 071249b, 8b149a7/c6e9e45, intégré à origin/a4-arena ; politique 09:00/22:00 conditionnelle dans le candidat final) ·
CI-GREEN REMEDIATION (intégrée au candidat final via 01c93d2, patch-id équivalents f4615ff/ef75108/7179720, CI run 52942818441 success)
```

## Ticket actif

*À la date de cette réconciliation (2026-12-26), il n'y a plus de ticket en cours de revue dans `a4-arena` : la PR #6 (TOOL-01) a été intégrée par le merge `a76d9e8` (2026-12-22), rendant obsolète le bloc d'attente ci-dessous, conservé pour l'historique.*

**TOOL-01-ENUM4LINUX-NG-USER-PATH-CONFIG-01 — correction ciblée (2026-12-28)**
```
branche     : feature/tool-01-enum4linux-user-path-01 (worktree dédié)
base        : origin/a4-arena = 48e78c39b5df1e7e9b30d72e00fdb53dfdb9bb91
statut      : INTEGRATED dans origin/a4-arena (via merge 9a65168, vérifié le 2027-01-02)
commits     : 04f87b0 (code), 4a26461 (checkpoint), 3ddeed7 (guidage doctor), 87410c7 (docs)
fichiers    : core/dependencies.py, cli.py, tests/test_tool_enum4linux_path.py,
              README.md, docs/IMPLEMENTATION-TRACKING.md, docs/MASTER-REFERENCE.md,
              agent-exchange/TOOL-01-ENUM4LINUX-NG-USER-PATH-01-REPORT.md
contenu     : netlab tools set-path enum4linux-ng <chemin> ; netlab tools show ;
              résolveur unique étendu (configuration utilisateur > override env > PATH) ;
              doctor et smb_enum partagent le même résultat ;
              guidage doctor adapté au statut (NOT FOUND / NOT EXECUTABLE / INVALID /
              DEPENDENCIES MISSING), sans promesse d'installation automatique
preuve      : tests ciblés 294 passed (HOME isolé, umask 022) ; scénario réel
              ~/enum4linux-ng/enum4linux-ng.py validé via venv frère (HOME isolé) ;
              revue indépendante Kiro cycle 1 terminée sans anomalie bloquante
              (agent-exchange/TOOL-01-ENUM4LINUX-NG-USER-PATH-INDEPENDENT-REVIEW-01-REPORT.md) ;
              validation SMB réelle autorisée sur 192.168.57.3 : PASS
              (agent-exchange/TOOL-01-REAL-SMB-ENUM-VALIDATION-01-REPORT.md)
limites     : acceptation propriétaire non consignée ; C26/C28 toujours OWNER_DECISION_REQUIRED ;
              aucun scan réseau généralisé hors validation SMB autorisée
```

**Suivi des réserves et décisions propriétaires (non ticket actif) :**

```
Suivi ouvert : TOOL-01 — réserves maintenues après intégration
Réserve 1    : DTD lot 2 NON PROUVÉ — maintenu, non corrigé
Réserve 2    : C26/C28 OWNER_DECISION_REQUIRED — décisions non prononcées
Réserve 3    : D1 et Windows non validés en laboratoire [LAB]/[DEFERRED]
Réserve 4    : Écart B — pas de migration défensive observation_json
Réserve 5    : Revue indépendante externe non réalisée ; aucun scan réseau réel
Prochaine étape : décisions propriétaires sur C26/C28 et le mandat L3 ; validation de TOOL-01 global

Réévaluation du 2027-01-02 (réconciliation finale V1) : aucune décision propriétaire sur C26/C28
n'est consignée dans le dépôt, les refs ou les rapports accessibles ; le code expose
OWNER_DECISION_REQUIRED / C26_NO_PERSISTED_PREVIOUS / C28_TARGETED_VERIFIED_RULE sans décision
inventée. C26/C28 restent ouvertes (SCAN-01 et TOOL-01). Aucune acceptation de TOOL-01 global
ni du correctif enum4linux-ng n'est prononcée.
```

**TOOL-01 — L3 lot 1**
```
périmètre   : core/scan_context.py, tests/test_scan_context.py
              (périmètre confirmé par le propriétaire)
implémenté  : oui — tests ciblés L3 lot 1 : 125 passed (rapporté)
commité     : db3c25a — branche a4-arena (vérifié : git log --oneline -12)
ratifié     : 2026-12-04 — propriétaire. Ratification postérieure à la réalisation ;
              aucune autorisation préalable n'est documentée et aucune n'est reconstituée
accepté     : OUI — accepté individuellement par le propriétaire (ratification 2026-12-04) ;
              cette acceptation limitée au lot 1 ne vaut pas acceptation de TOOL-01 global
note        : tests généraux de TOOL-01 différés à l'achèvement de tous les lots
```

**TOOL-01 — L3 lot 2**
```
périmètre   : core/scan_context.py, tests/test_scan_context.py
              (mêmes fichiers que le lot 1, extension ciblée)
livré       : InvocationEvidence, RunCertificate, certify_tcp_run()
              garde _CERT_INT_STR_LIMIT = sys.get_int_max_str_digits() or 4300
              (désactivation de la limite Python gérée correctement)
implémenté  : oui
tests       : 257 passed (normal) — 257 passed (PYTHONINTMAXSTRDIGITS=0)
              test de régression : véritable sous-processus -X int_max_str_digits=0
              couverture : désactivation limite, XML nominal, numservices 5000 chiffres,
              absence d'exception inattendue
contre-revue: Antigravity — 2026-12-05 — verdict : PASS
commit      : 98f699269582f3d43a0611e58553b99fc2e53e8d — branche a4-arena, présent dans HEAD
accepté     : OUI — accepté individuellement par le propriétaire le 2026-12-05 ;
              cette acceptation limitée au lot 2 ne vaut pas acceptation de TOOL-01 global
réserve     : DTD — NON PROUVÉ, acceptée par le propriétaire pour le lot 2 et maintenue ;
              elle ne rouvre pas rétroactivement cette acceptation
SHA-256     : core/scan_context.py      a78b3fec83de2f7cb0806930ac622555152dcb53b884a8e024366d44180b7588
              tests/test_scan_context.py aea80423b9f36291b144a141569ace556a277b455a80a658273ae34ea8f41d48
note        : tests généraux de TOOL-01 différés à l'achèvement de tous les lots
```

**TOOL-01 — L3 lot 3**
```
périmètre   : core/scan_comparability.py, tests/test_scan_comparability.py
livré       : compare(), enrich(), assess_verify_closure() ;
              CASE_ROWS 1..23, ENRICH_CASES E01..E26, VERIFY_CASES V01..V27 ;
              C27 choix C (R_COMPLETENESS_CONFLICT) ; C26/C28 exposés en
              OWNER_DECISION_REQUIRED sans décision inventée
implémenté  : oui — couche pure : aucune I/O, réseau, base, subprocess ni mutation de statut
tests       : Exécutés le 2026-12-06 :
              122 passed (tests/test_scan_comparability.py)
              257 passed (tests/test_scan_context.py)
              285 passed (tests/test_scan_context.py + tests/test_verify.py),
              dont 28 tests VERIFY exécutés en complément
              Rappelés, non réexécutés dans cette session :
              LOT 1 : 125 tests ; LOT 2 : 257 normal + 257 PYTHONINTMAXSTRDIGITS=0
contre-revue: Copilot — 2026-12-06 — verdict : PASS_WITH_RESERVATIONS
              (verdict transmis par le propriétaire)
commit      : 22f6b7a005424ea004d811e32c46e6fe9fec912f — branche a4-arena,
              commit local non poussé
accepté     : OUI — accepté individuellement par le propriétaire le 2026-12-06 ;
              cette acceptation limitée au lot 3 ne vaut pas acceptation de TOOL-01 global
réserve 1   : absence de producteur réel de ProducerSnapshot — les tests utilisent un
              snapshot fabriqué ; le producteur devra être fourni par le coordinateur
              de confiance lors de l'intégration future
réserve 2   : le sceau Python rend la falsification détectable dans le module, mais ne
              constitue pas une frontière de confiance intra-processus : du code hostile
              exécuté dans le même processus peut accéder aux privés
réserve 3   : C26/C28 non tranchés ; le module les expose sans décision inventée
SHA-256     : core/scan_comparability.py      b177256c8ff7e4ff5a0235c4e9dd8d8aec0805bf50ca2baa69413eb8585788a7
              tests/test_scan_comparability.py cf13af0639123122fb8a518a03050f6a41f03df8244cd644770b361ee04f6ed8
note        : tests généraux de TOOL-01 différés à l'achèvement de tous les lots
```

**TOOL-01 — L3 lots 4–5, L4, L5, L6, L7 (branche `tool-01/completion`)**
```
branche     : tool-01/completion — base origin/a4-arena 8d08f58 ; HEAD poussé 8bd1064 + suivi docs
commits     : 79ef193 portabilité enum4linux-ng
              528c95f L3 lots 4-5 (adaptateurs + coordinateur + garde D-07 additive)
              449a635 L4 (persistance append-only)
              a3bf636 L5 (évidence des chemins baseline)
              162173c L5 (fusion --relearn D-11/T16)
              23a772f L6 (projection technique HTML)
              9670041 L7 (documentation capacités Nmap / D1)
              ee59325 docs (rapport de complétion + suivi)
périmètre   : core/scan_adapters.py, core/scan_coordinator.py (nouveaux),
              detect/tcp_scan.py, detect/udp_scan.py, recon/device_fingerprint.py,
              cli.py (garde D-07 additive), core/database.py,
              sentinel/baseline.py, sentinel/baseline_evidence.py (nouveau),
              reports/generator.py, reports/templates/report.html,
              reports/technique_projection.py (nouveau), docs/NMAP-CAPABILITIES.md
implémenté  : oui — lots livrés sur la branche source, puis intégrés dans a4-arena (voir « Intégration finale » ci-dessous)
tests       : L5 baseline evidence 19 passed ; reliability 77 passed ;
              baseline+manager+context store 134 passed ;
              groupe Sentinel (baseline/reliability/manager/persistence/monitor) 270 passed ;
              scan context/comparabilité/adaptateurs/coordinateur/verify/outcomes 522 passed ;
              rapports 113 passed ; projection technique 11 passed ;
              dépendances/plateforme/doctor 77 passed ;
              SMB/CLI/doctor 284 passed + 10 passed (98 deselected)
              (détail et réserves : agent-exchange/tool-01/TOOL-01-COMPLETION-REPORT.md)
écarts      : (1) fichiers des lots 4-5 hors whitelist §6.6 du plan L3
              (core/scan_adapters.py, core/scan_coordinator.py et leurs tests) —
              ratifié A ACCEPTÉ (propriétaire, 2026-12-22) ;
              (2) colonne additive observation_json dans sentinel_observations —
              ratifié B ACCEPTÉ AVEC RÉSERVE (propriétaire, 2026-12-22) ;
              (3) trois tests legacy renommés + assertion du 4e test selon D-11/T16 —
              ratifié C ACCEPTÉ (propriétaire, 2026-12-22).
réserve     : D1 et Windows non validés en laboratoire ([LAB]/[DEFERRED]) ;
              C26/C28 OWNER_DECISION_REQUIRED ; réserve DTD lot 2 maintenue.
revue       : PR #6 ouverte vers a4-arena (https://github.com/GedeonTch/sentinelX/pull/6) ;
              revue Copilot demandée mais refusée par l'API (reviewer non résolvable /
              422 non-collaborateur) — à déclencher depuis l'UI après activation de
              Copilot code review ; aucune fusion vers a4-arena ou main.
checkpoints : CP-TOOL-01-COMPLETION — START a574949a-2259-4ce0-851c-c09283ca3ee5,
              STEP d3e58c92-7bf5-4fc9-a590-2f4eaa80968f,
              RISK 57cc82f2-4707-47f7-905b-3ee70460ac66,
              END 6129dd13-fd3d-4fab-a575-e0afe1726935 (chaîne vérifiée, 4)
```

Préparation d'intégration (2026-12-22, **historique — fusionnée par la suite**) : branche candidate `tool-01/integration-candidate` créée depuis `origin/a4-arena` = `961bcbf` ; merge normal de `tool-01/completion` = `9f3e411` (commit `483387c`), puis mise à jour de base sur `origin/a4-arena` courant = `8e006e4` (NETID + CLI-UX-01-B, commit de merge `0af12ab`) ; conflits résolus en préservant SCAN-01, SCAN-SUDO-01, CLI-01 (confirmation SMB unique côté CLI), REP-01, T20, SXAG et les messages français CLI-UX-01-B ; `opencode.json` non suivi et non commité. Tests ciblés exécutés sur la candidate (voir rapport). **La fusion vers `a4-arena` a été réalisée par la suite par le merge `a76d9e8` (2026-12-22) ; les trois écarts ont été ratifiés par le propriétaire le 2026-12-22 (A, B, C — voir « Intégration finale » ci-dessous).** Revue Copilot et revue GLM/DeepSeek non réalisées dans cette mission ; revue technique alternative Freebuff avec réserves. Rapport : `agent-exchange/tool-01/TOOL-01-INTEGRATION-PREPARATION-REPORT.md`.

**TOOL-01 — Intégration finale dans `a4-arena` (2026-12-22)**
```
statut      : intégré dans a4-arena — merge normal a76d9e8 (parents ea1d2ae, 29adbb7) ;
              poussé sur origin/a4-arena ; sous réserves explicites ci-dessous
source      : tool-01/completion = 9f3e411 ; candidate = 29adbb7 ; cible avant = ea1d2ae
lots        : L0 43fea29 · L1 095f023 · L2 f0baff3 · L3 lot 1 db3c25a · L3 lot 2 98f6992 ·
              L3 lot 3 22f6b7a · L3 lots 4-5 528c95f · L4 449a635 ·
              L5 a3bf636 et 162173c · L6 23a772f · L7 9670041 · portabilité 79ef193
ratifications : A ACCEPTÉ (scan_adapters/scan_coordinator hors whitelist et tests) ;
              B ACCEPTÉ AVEC RÉSERVE (observation_json additif ; fallback absent non implémenté) ;
              C ACCEPTÉ (trois tests renommés + assertion du 4e test, D-11/T16) ;
              R-1 CORRECTION AUTORISÉE et appliquée
autres      : D-07 (garde additive), D-11/T16, T20 (JSON inchangé), SCAN-01 (gate),
              SCAN-SUDO-01, CLI-01 (confirmation SMB unique côté CLI), REP-01, SXAG,
              NETID, CLI-UX-01-B préservés
correction  : R-1 (commit 58db5e4) — build_udp_command et udp_scan_with_context
              utilisent build_nmap_command(privileged=True) ; SudoUnavailable -> FAILED ;
              preuve argv réel conservée ; aucun COMPLETE sans gate SCAN-01 ;
              chemin historique udp_scan() inchangé ; tests dédiés ajoutés
validation  : tests ciblés 2026-12-22 : 1441 passed, 1 failed préexistant prouvé sur
              origin/a4-arena ea1d2ae (test_cli.py::TestScan::
              test_scan_cancelled_by_user_exits_zero, message français CLI-UX-01-B) ;
              groupes : 212 + 421 + (298 passed + 1 failed préexistant) + 510 passed ;
              aucun échec imputable à TOOL-01 ou R-1 ; suite complète non exécutée
réserves    : DTD lot 2 NON PROUVÉ maintenu ; C26/C28 OWNER_DECISION_REQUIRED maintenus ;
              D1 et Windows non validés en laboratoire [LAB]/[DEFERRED] maintenus ;
              écart B : pas de migration défensive observation_json ;
              revue indépendante externe non réalisée (Copilot reviewRequests=[] /
              latestReviews=[] ; GLM/DeepSeek indisponibles) ; aucun scan réseau réel
rapport     : agent-exchange/integration/TOOL-01-FINAL-INTEGRATION-REPORT.md
```

Prochain arrêt : suivi des réserves ci-dessus et décisions propriétaires sur C26/C28 et le mandat L3. Revue externe indépendante toujours non réalisée ; TOOL-01 global non déclaré conforme. Le suivi opérationnel de ce point est repris dans le bloc « Ticket actif » au début de ce fichier (suivi des réserves, non ticket actif).

Prochain arrêt (historique L3) : décision propriétaire explicite sur le mandat L3 (R2.2 et six précisions de `TOOL-01-L3-IMPLEMENTATION-DECISIONS.md`, C26-C28, portée VERIFY et conditions de preuve DTD). Le NON PROUVÉ DTD accepté pour le lot 2 ne décide pas de l'exigence de preuve pour les lots suivants ; préciser si une preuve DTD ou une dérogation explicite est exigée avant leur autorisation.

---

## Tâches terminées

### SENTINELX-REPOSITORY-UPDATE-CHECKER-01 — Repository Update Checker Git

**Objectif :** vérifier si la branche Git suivie a de nouveaux commits (`check` sans fetch), récupérer les changements distants uniquement sur demande (`fetch`), puis appliquer une mise à jour locale strictement fast-forward lorsque toutes les conditions de sécurité sont réunies (`apply`), en préservant intégralement les modifications locales.
**Branche :** `feature/sentinelx-repository-update-checker-01` | **Base :** `origin/a4-arena` = `ddd1fa414813516b7bcfbaf63de61697796f9bfd` | **commit d'implémentation :** `19942b2`
**Fichiers :** `core/repository_updater.py`, `cli.py`, `tests/test_repository_update_checker.py`, `docs/REPOSITORY-UPDATE-CHECKER.md`, `README.md` (section et ligne de commande)
**Rapport :** `agent-exchange/SENTINELX-REPOSITORY-UPDATE-CHECKER-01-REPORT.md`
**Statut (réconcilié le 2027-01-02) :** `[x]` **IMPLEMENTED, TESTED, PUSHED** sur la branche isolée ; **INTEGRATED** depuis dans `origin/a4-arena` (`9af2a87` merge, `140fc76` schedule, `origin/a4-arena` = `c7258f5`) — voir blocs d'intégration et de réconciliation ci-dessous

- [x] `netlab update check` utilise uniquement `git ls-remote` et n'exécute jamais `git fetch` ; statuts `UP TO DATE`, `UPDATE AVAILABLE`, `LOCAL AHEAD`, `DIVERGED`, `NO UPSTREAM`, `NETWORK ERROR`, `UNKNOWN` ; affichage dépôt, branche locale, remote, branche distante, SHA local, SHA distant, statut, action recommandée
  - Proof: ✓ tests `test_check_never_executes_fetch` et suite `tests/test_repository_update_checker.py` — 35 passed
- [x] `netlab update fetch` explicite, met à jour uniquement la référence remote-tracking sans modifier HEAD ni workspace ; aucune opération merge/rebase
  - Proof: ✓ `test_fetch_updates_tracking_ref_only`, `test_fetch_never_runs_merge_rebase_or_checkout`
- [x] `netlab update apply` strictement fast-forward, 9 préconditions vérifiées avant modification, refus staged/unstaged/divergence/opération en cours/fichier non suivi en conflit, aucune commande destructive
  - Proof: ✓ tests `test_apply_fast_forward_success_preserves_untracked_file`, `test_apply_refuses_staged_changes`, `test_apply_refuses_unstaged_changes`, `test_apply_refuses_diverged_histories`, `test_apply_protects_untracked_files_from_overwrite`, `test_apply_refuses_operation_in_progress` (4 marqueurs), `test_apply_refusal_preserves_full_workspace`, `test_apply_never_runs_forbidden_git_operations`
- [x] Sécurité : `subprocess.run` avec liste d'arguments, sans `shell=True`, timeouts réseau, aucune fuite de secrets dans les sorties
  - Proof: ✓ `test_no_secrets_in_check_fetch_or_apply_outputs` ; URLs/identifiants jamais affichés
- [x] Documentation utilisateur et références maîtres mises à jour sans modifier les décisions clôturées
  - Proof: ✓ `docs/REPOSITORY-UPDATE-CHECKER.md`, `README.md`, `docs/MASTER-REFERENCE.md`, `docs/IMPLEMENTATION-TRACKING.md` ; réserves tags/releases/signatures/checksums documentées ; mise à jour pipx laissée distincte
- [x] Tests ciblés et non-régression CLI exécutés sur worktree isolé, aucun test sur le workspace utilisateur réel
  - Proof: ✓ 35 tests checker ; `tests/test_cli_help.py` + `tests/test_repository_update_checker.py` : 101 passed ; détails dans le rapport

**Réserves / limites :** politiques tags, releases, signatures et checksums non définies (hors périmètre) ; mise à jour du package pipx/wheel distincte et non implémentée ; `apply` utilisera la référence remote-tracking récupérée si le remote avance entre `fetch` et `apply` ; hooks Git locaux hors contrôle du checker. **Intégration finale dans `a4-arena` : effectuée ultérieurement dans `origin/a4-arena` (voir bloc suivant et réconciliation 2027-01-02).**

---

### SENTINELX-REPOSITORY-UPDATE-CHECKER-INTEGRATION-AND-WEEKLY-SCHEDULE-01 — Intégration du checker et vérification hebdomadaire en lecture seule

**Objectif :** intégrer le Repository Update Checker dans `a4-arena` local après clôture de la synchronisation locale DeepSeek, et ajouter une vérification automatique hebdomadaire non destructive du dépôt (`netlab update schedule enable|disable|status`, timer `systemd --user`).
**Branche d'intégration :** `integration/repository-update-checker-01` (worktree isolé `.worktrees/sentinelx-repository-update-integration-01`) | **HEAD local cible initial :** `9cf74165398760f2624c8585bd1c49b7ce790ce4` (`a4-arena`, clôture DeepSeek) | **HEAD source :** `feature/sentinelx-repository-update-checker-01` = `31c4b02c39d009b79b5fef88580cec203e2930f3`
**Commits :** `9af2a87` (merge d'intégration), `140fc76` (programmation hebdomadaire), commit de documentation/rapports suivant
**Fichiers :** `core/repository_updater.py`, `core/update_schedule.py`, `cli.py`, `tests/test_repository_update_checker.py`, `tests/test_update_schedule.py`, `docs/REPOSITORY-UPDATE-CHECKER.md`, `README.md`, `docs/MASTER-REFERENCE.md`, `docs/IMPLEMENTATION-TRACKING.md`, rapports d'intégration et de schedule
**Statut (réconcilié le 2027-01-02) :** `[x]` **INTEGRATED — PASS** dans `origin/a4-arena` (volet A ; `9af2a87`) et **WEEKLY SCHEDULE — PASS WITH RESERVATIONS** (volet B ; `140fc76` ; réserve : revue indépendante Kiro ciblée du timer non réalisée) ; `a4-arena` local de l'époque avancé puis publié par la suite ; **politique définitive du timer dans le candidat final : principal lundi 09:00 CAT + secours conditionnel 22:00 CAT** (voir réconciliation ci-dessous)

- [x] Préflight après synchronisation DeepSeek : rapport `PASS`, HEAD local `9cf7416`, index vide, 7 fichiers suivis modifiés non staged, non suivis préservés, TOOL-01 et ARP/Nmap présents ; branche de correction DeepSeek `fix/netlab-discovery-terminal-state-01` non modifiée
  - Proof: ✓ `agent-exchange/SENTINELX-REPOSITORY-UPDATE-CHECKER-INTEGRATION-01-REPORT.md` §1
- [x] Repository Update Checker intégré (merge `9af2a87`, base locale `9cf7416`) sans perte des modifications locales ; conflit d'adjacence `docs/MASTER-REFERENCE.md` résolu en conservant les deux lignes
  - Proof: ✓ HEAD local `140fc76`, index vide, `git diff --stat` = 7 fichiers locaux (`636 insertions(+), 56 deletions(-)`), `git diff --check` RC 0, aucun marqueur de conflit
- [x] `check`/`fetch`/`apply` conservés (35 tests checker PASS) et non-régression workspace principal : **602 passed** (HOME isolé, `umask 022`)
  - Proof: ✓ `tests/test_repository_update_checker.py` 35 passed ; suite ciblée post-intégration 602 passed
- [x] Programmation hebdomadaire non destructive : `netlab update schedule enable|disable|status`, unités `sentinelx-update-check.service` (`Type=oneshot`, `ExecStart=... update check --scheduled`) et `sentinelx-update-check.timer` (`OnCalendar=Mon *-*-* 09:00:00`, `Persistent=true`), état sous `~/.netlab/update_check/` (0600)
  - Proof: ✓ 23 tests `tests/test_update_schedule.py` PASS ; unités réelles installées dans `~/.config/systemd/user/`
- [x] Timer utilisateur activé et vérifié : `enabled`/`active`, prochaine échéance `Mon 2027-01-04 09:00:00 CAT`, aucun timer quotidien, exécution réelle `Result=success`, résultat `LOCAL AHEAD` enregistré, HEAD et références distantes inchangés, aucun credential dans le journal
  - Proof: ✓ `systemctl --user is-enabled`/`is-active`/`show` ; `systemctl --user start sentinelx-update-check.service` ; `~/.netlab/update_check/last_check.json`
- [ ] Revue indépendante Kiro ciblée du mécanisme hebdomadaire
  - Proof: (à réaliser ; périmètre listé dans `agent-exchange/SENTINELX-REPOSITORY-UPDATE-WEEKLY-SCHEDULE-01-REPORT.md` §8)

**Réserves (mises à jour le 2027-01-02) :** revue indépendante Kiro du timer toujours à faire ; **second horaire 22:00 conditionnel désormais implémenté dans le candidat** (`OnCalendar` 09:00 + 22:00, porte conditionnelle sur `weekly_state.json`, verrou `flock` partagé, `Persistent=true`, aucun doublon) mais **timer réel sur le poste non remplacé** avant intégration/réinstallation ; `systemd --user` requis sans repli `cron` ; package pipx installé actuellement issu d'un état antérieur (ne pas modifier avant intégration) ; reliquat historique local non poussé résorbé par la publication dans `origin/a4-arena`.

---

### SENTINELX-UPDATE-CHECK-NETWORK-RECOVERY-01 — Rattrapage réseau unique de la vérification hebdomadaire

**Objectif :** compléter la vérification hebdomadaire pour qu'un échec `NETWORK ERROR` entraîne exactement un rattrapage Git lorsque le remote redevient accessible, sans doublon ni modification du dépôt.
**Branche :** `feature/sentinelx-update-check-network-recovery-01` | **Base :** `3cfcbb5` (`a4-arena` local) | **Fichiers :** `core/update_recovery.py`, `core/repository_updater.py`, `core/update_schedule.py`, `cli.py`, `tests/test_update_recovery.py`, `docs/REPOSITORY-UPDATE-CHECKER.md`, `README.md`, `docs/MASTER-REFERENCE.md`, `docs/IMPLEMENTATION-TRACKING.md`, rapport
**Rapport :** `agent-exchange/SENTINELX-UPDATE-CHECK-NETWORK-RECOVERY-01-REPORT.md`
**Statut (réconcilié le 2027-01-02) :** `[x]` **IMPLEMENTED, TESTED — PASS WITH RESERVATIONS**, intégré à `origin/a4-arena` (`071249b`, `8b149a7`/`c6e9e45` avec le durcissement `SENTINELX-UPDATE-RECOVERY-IDEMPOTENCY-AND-CRASH-RECOVERY-01`) ; réserve : revue indépendante Kiro ciblée du nouveau mécanisme non réalisée

- [x] Détection `NETWORK ERROR` : état `RETRY_PENDING` pour l'échéance hebdomadaire (`YYYY-Www`), regroupement d'échéances multiples en un seul rattrapage ; succès `UP TO DATE`/`UPDATE AVAILABLE`/`LOCAL AHEAD`/`DIVERGED` → `CHECKED_SUCCESS` sans rattrapage ; erreur d'authentification classifiée `auth` → aucun rattrapage
  - Proof: ✓ tests `test_weekly_success_closes_occurrence_without_retry`, `test_all_success_statuses_do_not_schedule_retry`, `test_weekly_network_error_sets_retry_pending_and_starts_probe`, `test_auth_failure_is_classified_safely_and_never_schedules_retry`, `test_multiple_missed_weeks_are_grouped_into_one_single_retry`
- [x] Sondage réseau léger toutes les 5 minutes actif uniquement si `RETRY_PENDING`, sur le protocole et le port réels du remote (`https` 443, `http` 80, `ssh` 22/port explicite, `git` 9418, dépôt local/`file://`), sans `git ls-remote` pendant les sondages
  - Proof: ✓ `test_remote_target_parsing_uses_protocol_and_port_without_credentials`, `test_local_and_file_remote_targets`, `test_unreachable_probe_makes_no_git_call_and_keeps_state_unchanged`, `test_retry_units_are_5_minute_probe_without_daily_git_check`
- [x] Verrou `flock`, marquage consommé atomique avant exécution, une seule vérification Git en lecture seule, aucun doublon (événements simultanés, redémarrage, plusieurs semaines, remote injoignable après détection, rattrapage déjà consommé)
  - Proof: ✓ `test_network_restored_runs_exactly_one_retry_check_and_completes`, `test_simultaneous_reconnection_events_do_not_duplicate_check`, `test_pending_retry_survives_restart_and_timer_resumes`, `test_remote_unreachable_after_detection_consumes_attempt_without_retry`, `test_already_consumed_retry_never_runs_again`
- [x] Désactivation du schedule : annule le rattrapage en attente (`RETRY_EXHAUSTED`, `SCHEDULE_DISABLED`), retire le timer de sondage, aucun nouveau contrôle ni rattrapage ; contrôle manuel préservé
  - Proof: ✓ `test_disable_schedule_cancels_pending_retry_and_removes_probe`, `test_manual_check_is_preserved_while_retry_is_pending`
- [x] État atomique et permissions restrictives, aucun credential dans l'état/les unités/la sortie, aucun `sudo`, aucun service système, aucune dépendance nouvelle, aucun fetch/apply
  - Proof: ✓ `test_retry_state_and_units_never_contain_remote_credentials`, `test_retry_probe_uses_only_ls_remote_git_network_command`, `tests/test_update_recovery.py` 28 passed ; suites ciblées 190 passed
- [ ] Revue indépendante Kiro ciblée du mécanisme de rattrapage
  - Proof: (à réaliser ; périmètre listé dans `agent-exchange/SENTINELX-UPDATE-CHECK-NETWORK-RECOVERY-01-REPORT.md`)

**Réserves (réconciliées le 2027-01-02) :** revue indépendante Kiro du nouveau mécanisme non réalisée ; panne réseau réelle non simulée sur le timer installé (tests avec état réseau simulé et dépôts temporaires ; en HOME isolé, la politique 09:00/22:00 et le rattrapage sont couverts par 71 tests ciblés PASS, la panne réelle reste `NOT RUN`) ; le timer de sondage reste un timer `systemd --user` actif uniquement pendant `RETRY_PENDING`, non installé sur le poste (`not-found`, état `CHECKED_SUCCESS`).

---

### A2-01 — DEC-11 Short ID support for Findings

**Objectif :** implémenter le support des identifiants courts `FD-XXXXXXXX` pour `netlab findings show` et `netlab sentinel findings show` (décision propriétaire DEC-11, Option 1, 2026-12-25).
**Branche d'implémentation :** `a2-01/dec-11-implementation-01` | **Branche de revue indépendante :** `a2-01/dec-11-review-01` | **Branche de clôture :** `a2-01/dec-11-final-closure-01`
**Base d'implémentation :** `bebf2db` (`a4-arena`) | **Commit d'implémentation :** `9c8953b` | **Commit de revue :** `7fab22a`
**Fichiers modifiés :** `core/database.py` (`sentinel_read_finding()` étendu), `cli.py` (aide de `sentinel_findings_show`)
**Rapport d'implémentation (présent dans le dépôt `a4-arena`) :** `agent-exchange/a2-01/A2-01-DEC-11-IMPLEMENTATION-01-REPORT.md`
**Statut :** `[x]` **CLOSED — PASS WITH RESERVATIONS** (décision propriétaire du 2026-12-25 ; intégration à `a4-arena` par le merge `02591f1`, 2026-12-26)

- [x] Implémentation DEC-11 Option 1 : `sentinel_read_finding()` accepte les UUID complets et les identifiants courts `FD-XXXXXXXX` (8 hexadécimaux, insensible à la casse), sans appel au résolveur générique `resolve_finding_id()` pour Sentinel
  - Proof: ✓ commit `9c8953b` ; contrôles de sécurité préservés (SQLite lecture seule `mode=ro`, `PRAGMA query_only=ON`, profil `sentinel`, filtre `sentinel.*`, exclusion des `scan_outcomes`, sessions mixtes refusées)
- [x] Revue indépendante `PASS WITH RESERVATIONS`
  - Proof: ✓ branche `a2-01/dec-11-review-01` (`7fab22a`)
- [x] Tests de régression : 121 passed, 0 failed
  - Proof: ✓ 31 `tests/test_sentinel_consultation.py` + 20 `tests/test_sentinel_findings_list.py` + 70 `tests/test_cli.py -k findings`
- [x] Intégration à `a4-arena`
  - Proof: ✓ merge `02591f1` (`git merge-base --is-ancestor 02591f1 origin/a4-arena`)
- [x] Clôture documentaire par le propriétaire
  - Proof: ✓ commit `ec10707` sur la branche `a2-01/dec-11-final-closure-01` (**non intégrée à `a4-arena` au moment de cette réconciliation**)

**Réserve conservée :** collision de préfixe `FD-XXXXXXXX` statistiquement improbable (8 hexadécimaux sur 16⁸ combinaisons) ; en cas de collision, erreur d'ambiguïté forçant l'usage de l'UUID complet.
**Note de réconciliation :** la réserve avancée dans le rapport de clôture (présence d'un fichier documentaire hors périmètre dans le commit d'implémentation `9c8953b`) est **infondée** — le commit `9c8953b` ne contient que `cli.py`, `core/database.py` et le rapport d'implémentation ; le fichier en question (`agent-exchange/sxag-agent-architecture/SXAG-OPENCODE-AGENT-ORCHESTRATION-ARCHITECTURE-STUDY-01-REPORT.md`) est un artefact distinct, déjà présent sur `a4-arena` par d'autres commits.

---

### NETLAB-SCAN-MODES-01 — Modes `--services` / `--os` et `auto_scan` (T01–T10)

**Objectif :** ajouter les modes de détection de service et d'OS (`--services`, `--os`) et la commande `auto_scan` sur `netlab scan`, avec revue de code.
**Branche source :** `feature/scan-modes-01` | **Intégration :** merge `02666af` (2026-12-25, 9 commits) | **Ratification :** code review `APPROVED` (T09/T10)
**Fichiers modifiés :** `cli.py`, `detect/tcp_scan.py`, `recon/device_fingerprint.py`, tests ; documentation `detect/README.md`, `detect/README_scan_modes.md`, `recon/README.md` ; conception/revue `agent-exchange/scan-modes/`
**Statut :** `[x]` **CLOSED — PASS WITH RESERVATIONS** ; **INTEGRATED ON `a4-arena`** (rapport `agent-exchange/scan-modes/NETLAB-SCAN-MODES-FINAL-INTEGRATION-REPORT.md`) ; **`main` inchangée**

- [x] T06–T07 : `--services`/`--os` combinables, attachés à `scan` uniquement ; `netlab --os 127.0.0.1` rejeté (code 2) ; `auto_scan` avec workflow standard → présentation → proposition `-sV` → proposition `-O` indépendante
  - Proof: ✓ tests `test_cli.py`, `test_tcp_scan.py`, `test_device_fingerprint.py` — 429 passed sur l'arbre intégré
- [x] T08 : tests ajoutés (429 passed)
- [x] T09 : `detect/README.md` et `recon/README.md` mis à jour
- [x] T10 : `detect/README_scan_modes.md` créé ; revue de code `APPROVED` (`agent-exchange/scan-modes/NETLAB-SCAN-MODES-IMPL-01-CODE-REVIEW.md`, `agent-exchange/scan-modes/code-review.json`)
- [x] Intégration sur `a4-arena` sans conflit (`cli.py` fusionné automatiquement)
  - Proof: ✓ merge `02666af` ; `git merge-base --is-ancestor 02666af origin/a4-arena`
- [x] Préservation des périmètres existants (VERIFY-01, SCO-03, CLI-01, CLI-UX-01, TOOL-01, SCAN-01, SCAN-SUDO-01)
  - Proof: ✓ rapport de clôture §9

**Réserves maintenues :**
- Réserve non bloquante (environnement) : les 2 tests `TestOperationalMessages` dépendent de la capacité de rendu Rich à capter des frames intermédiaires ; échec sous `TERM=dumb` sans `NO_COLOR`, passe avec `TERM=xterm-256color` — préexistant sur `a4-arena`, non introduit par cette intégration.
- Limite de validation : validation par suites automatisées (nmap/sudo simulés) ; **aucun scan Nmap réel ni passe sudo privilégiée exécuté** dans cette mission.
- L'acceptation propriétaire de NETLAB-SCAN-MODES-01 n'est pas consignée séparément dans le dépôt ; le statut `CLOSED — PASS WITH RESERVATIONS` provient du rapport de clôture.

---

### T24-INTÉGRATION-01 — Intégration de la validation finale T24

**Objectif :** intégrer la branche `t24/final-validation` (corrections T24 + rapport de validation) dans `a4-arena`.
**Branche source :** `t24/final-validation` (`64dda32`) | **Intégration :** merge `c7ed823` (2026-12-21) | **Rapport :** `agent-exchange/integration/T24-INTEGRATION-REPORT.md`
**Statut :** `[x]` Intégré ; validation technique `PASS WITH RESERVATIONS` (177 tests ciblés — `agent-exchange/t24/T24-VALIDATION-REPORT.md`) ; acceptation propriétaire non prononcée (voir section T24 ci-dessous).

---

### SENTINEL-MONITOR-SUDO-REAL-VALIDATION-AND-CLOSURE-01 — Intégration dans a4-arena

**Objectif :** valider réellement l'utilisation de `sudo` par Sentinel Monitor pour la découverte ARP privilégiée sur `192.168.1.0/24`, corriger le défaut d'interruption (processus nmap orphelin) et intégrer dans `a4-arena`.
**Branche source :** `sentinel-monitor/discovery-sudo-implementation-01` (`2856215`) | **Intégration :** merge `f7a3dd0d5c0a9bd4e94fa2eeef0d7fd830749231` (non-fast-forward) | **Rapport :** `agent-exchange/sentinel-monitor/SENTINEL-MONITOR-SUDO-REAL-VALIDATION-AND-CLOSURE-01-REPORT.md`
**Statut :** `[x]` **INTEGRATED — PASS WITH RESERVATIONS** (décision propriétaire du 2026-12-26)

- [x] Test A — Première authentification sudo : PASS (prompt natif, auth réussie, 5 hôtes découverts via ARP, Python sous UID 1000)
  - Proof: ✓ rapport de clôture §3 Test A
- [x] Test C — Invalidation (sudo -k) + réauthentification : PASS
  - Proof: ✓ rapport de clôture §3 Test C
- [x] Test D — Absence de TTY / auth refusée : PASS (sudo échoue explicitement, aucun faux résultat vide)
  - Proof: ✓ rapport de clôture §3 Test D
- [x] Test 5 — Découverte IP/MAC réelle : PASS (4 hôtes, 3 MAC, reason="arp-response")
  - Proof: ✓ rapport de clôture §3 Test 5
- [x] Test 6 — Interruption du processus : PASS après correction (ScanInterrupted propagé, aucun processus nmap résiduel)
  - Proof: ✓ rapport de clôture §3 Test 6 + tests test_process_control_stop_children.py
- [x] Correction du défaut : core/process_control.py (start_new_session=True + killpg dans _stop_child)
  - Proof: ✓ merge f7a3dd0 ; test de régression test_process_control_stop_children.py PASS
- [x] Tests automatisés après intégration : 263 passed, 0 failed
  - Proof: ✓ rapport de clôture §5
- [x] Intégration à a4-arena par merge non-fast-forward
  - Proof: ✓ merge f7a3dd0d5c0a9bd4e94fa2eeef0d7fd830749231 ; git merge-base --is-ancestor f7a3dd0d5c0a9bd4e94fa2eeef0d7fd830749231 origin/a4-arena

**Réserves maintenues :**
- Test B — Réutilisation du cache sudo : non réalisable (limitation PTY, pas de /var/run/sudo/ts/). Réserve R1 conservée.
- Suite complète du dépôt non rejouée. Réserve R2 conservée.
- Expiration temporelle (timestamp_timeout) non mesurée (seule l'invalidation forcée par sudo -k a été testée). Réserve R3 conservée.

`main` inchangée.

---

### D3 — Gel du tuple OpenCode Desktop 2.5.1

**Objectif :** Enregistrer les décisions propriétaire et geler le tuple D3 sur OpenCode Desktop 2.5.1, fondé sur les preuves P0 du rapport de revalidation.
**Branche :** `sxag/migration-2026-12-11`
**Document :** `agent-exchange/ecc-core-editor-adapters/D3-DESKTOP-FREEZE-2.5.1.md`
**Statut :** `[x]` GELÉE — décision propriétaire 2026-12-14

- [x] `runtime_id = opencode-desktop-2.5.1` gelé
  - Proof: ✓ décision propriétaire 2026-12-14 ; dpkg 2.5.1, service.json 2.5.1, crashpad 2.5.1, CLI `--version` → v2.5.1 (`PROVEN`)
- [x] `adapter_id = opencode-desktop` gelé
  - Proof: ✓ décision propriétaire 2026-12-14
- [x] Périmètre D3 retenu : Linux, architecture OpenCode Desktop/Electron, backend Desktop actif, permissions effectivement mesurées sur cette version
  - Proof: ✓ rapport P0 `.agents/tasks/lot5-p0-tuple-revalidation-2.5.1.md` — V-01, V-02, V-03, V-04 PASS
- [x] V-05 (`agents{}.source` NOT SUPPORTED) : FAIL circonscrit, conservé tel quel — ne bloque pas D3
  - Proof: ✓ schéma `Config.AgentEncoded`, `additionalProperties: false` ; `source` absente ; rapport P0 §V-05
- [x] Points reportés en Lot 5 P1 documentés explicitement
  - Proof: ✓ `D3-DESKTOP-FREEZE-2.5.1.md` §4 : `instructions[]`, alternative à `source`, troncature `python-sentinelx.md`
- [x] `activation_authorization_ref` : `null` — aucune activation du pilote ou en production
  - Proof: ✓ décision propriétaire 2026-12-14

**Tuple D3 gelé :**
- OS : Linux Mint 22.1 (Xia), Ubuntu 24.04 noble, kernel 7.0.0-43-generic, x86_64
- Runtime : OpenCode Desktop 2.5.1
- Interface : Electron 44.9.1, x86_64 ; backend service 2.5.1 sur 127.0.0.1:49374
- Permissions : agent `build` 7 règles (identiques à 2.4.5) ; surcharge session browser OBSERVED ; 0 approbation durable PROVEN

**Points reportés en Lot 5 P1 :**
- Mécanisme de chargement des composants Core via `instructions[]` et `.opencode/agents/`
- Alternative à `agents{}.source` (tester `system: string` ou fichiers proxy)
- Portée et éventuelle troncature de `instructions[]` pour `python-sentinelx.md`

---

### D3-ADDENDUM-2026-12-22 — Révision du contrat D3 version-neutre (`opencode-desktop`)

**Objectif :** Remplacer la dépendance gelée à `opencode-desktop-2.5.1` par un contrat fonctionnel version-neutre sur le backend OpenCode Desktop actif, sans réécrire le gel historique ni les preuves d'époque.
**Branche :** `sxag/final-unblock-activation-02` (mission `SXAG-FINAL-UNBLOCK-AND-ACTIVATION-02`)
**Documents :** `agent-exchange/ecc-core-editor-adapters/D3-DESKTOP-FREEZE-2.5.1.md` (inchangé) ; `agent-exchange/ecc-core-editor-adapters/D3-DESKTOP-FREEZE-2.5.1-ADDENDUM-2026-12-22.md`
**Statut :** `[x]` CONTRAT D3 RÉVISÉ ET PREUVES RÉELLES PRODUITES (2026-12-22) — C11 externe `PASS` avec réserves ; C06 `BLOCKED` ; activation `BLOCKED`, `activation_authorization_ref` null

- [x] Avenant propriétaire daté ajouté ; gel historique `D3-DESKTOP-FREEZE-2.5.1.md` conservé intact
  - Proof: ✓ `D3-DESKTOP-FREEZE-2.5.1-ADDENDUM-2026-12-22.md` ; `git diff` vide sur le gel historique
- [x] `runtime_id` stable `opencode-desktop` ; versions observées service/API/CLI et empreinte CLI inscrites dans chaque tuple
  - Proof: ✓ harnais version-neutre (`desktop.py`, `functional.py`, `operational.py`, `native_skills.py`, `task_router.py`), manifeste recalé (`adapter_release_id` `cb286ec8…`), RunResult fonctionnel `e3893945-1826-474d-9d83-c66d4d29333d` tuple `tuple:9d6c63ad…` (service/API/CLI observés `2.6.6`, CLI SHA-256 `5328c434…`, `cli_version_matches_backend=true`)
- [x] Anciennes preuves `sxag/evidence/lot-5/desktop-2.5.1/` préservées ; nouvelles preuves distinctes sous `sxag/evidence/lot-5/opencode-desktop/`
  - Proof: ✓ preuves réelles 2.6.6 : opérationnelle `operational-2c66cf23-fa74-4426-9cf3-bd5174e1db5d` (`C03/C04/C05/C07/C08/R04 PASS`, `C06/C11 BLOCKED`), fonctionnelle `functional/e3893945-1826-474d-9d83-c66d4d29333d`, native-skills `1791ec75-9ed1-4cfc-8949-550899ed1261`, task-router `9dc65e39-a1b6-485b-8d68-97725da507c8` (`FUNCTIONAL`) ; preuves historiques inchangées
- [x] C11 : cinq rôles attribués et documentés, RunResult immuable (`PARTIAL`, `reviewer_ref=NOT VERIFIED`, `C06/C11 BLOCKED`), revue indépendante externe `1703f508-4d73-496a-9e87-6a3e3423b578` (session Copilot CLI `108b7982-6c8f-4297-b8fd-467b48cbb37f`, verdict `CONFORME AVEC RÉSERVES`) liée par attestation `independent_review`, `verify_review()` et `verify_c11_evidence()` `PASS`
  - Proof: ✓ `SXAG-FINAL-UNBLOCK-AND-ACTIVATION-02-ROLE-ATTRIBUTION.md`, `c11-independent-review.json`, `c11-role-trace.json`, `c11-verification.json` ; identité de modèle `NOT ESTABLISHED`
- [ ] C06 privilégié réel `--execute` : `BLOCKED` (mot de passe sudo interactif propriétaire requis, jamais lu ni contourné) ; bundle historique `48bcecae-f9b8-4c55-822e-222ee68bc996` `FAIL` conservé intact, jamais converti en `PASS`
  - Proof: ✓ `sudo -n -v` code 1 ; aucun nouveau bundle C06 `PASS`
- [x] Aucune activation, aucune extension de permissions, aucun downgrade/install/uninstall OpenCode
  - Proof: ✓ `activation_authorization_ref` null, `lifecycle` PENDING, `render --check` courant, permissions inchangées ; Registry réel non muté

---

### D3-ADDENDUM-2026-12-23 — Exécution C06 privilégiée réelle (détection négative attendue)

**Objectif :** Enregistrer l'exécution réelle du wrapper C06 par le propriétaire dans un terminal interactif, sans conversion du verdict, et l'impact sur la gate Lot 6.
**Branche :** `sxag/final-unblock-activation-02` (mission `SXAG-FINAL-UNBLOCK-AND-ACTIVATION-02`)
**Document :** `agent-exchange/sxag-operational-setup/SXAG-FINAL-UNBLOCK-AND-ACTIVATION-02-C06-EXECUTION-ADDENDUM-2026-12-23.md`
**Statut :** `[x]` EXÉCUTION PRIVILÉGIÉE RÉELLE EFFECTUÉE (2026-12-23) — verdict brut `FAIL` = détection négative attendue (cas C construit) ; C06 gate reste `BLOCKED` ; verdict final **`BLOCKED`**

- [x] Exécution gardée `scripts/sxag-c06-privileged-validation.sh --execute` confirmée par le propriétaire ; mot de passe sudo saisi uniquement dans le terminal, jamais lu/journalisé/transmis
  - Proof: ✓ wrapper `summary.json` SHA-256 `b5b3236d4b2aa47b6d9298edf835b41e9705fd3d75af4462279559a2eadd0aa4`, préconditions `PASS`, tests C06 `178 passed, 1 skipped`, installation Lot 4B réutilisée sans install/uninstall, preuves protégées `PASS` ; run refusé distinct `20261223T042111Z` conservé `NOT_EXECUTED`/`BLOCKED`
- [x] Nouveau bundle réel distinct `5170363a-2cd5-4f88-9b2a-decb4eb34375` : `FAIL` attendu, I01–I10 `PASS`, driver `exit_code=0`, 7/7 événements, 4 Findings, 0 non attribuable, cas C construit sans `finding_id` ; `verify-bundle` 14 fichiers `PASS`, copie identique au natif ; `verify_c06_bundle()` `FAIL` (motifs `verdict C06 non PASS: FAIL`, `classification C06 non PASS presente`)
  - Proof: ✓ `sxag/evidence/lot-5/opencode-desktop/c06-privileged/20261223T042235Z/` ; preuve SHA-256 `5788d49d…`, manifeste `16c7424c…` ; bundle historique `48bcecae-f9b8-4c55-822e-222ee68bc996` intact et `FAIL`
- [ ] C06 sémantique `PASS` pour la gate Lot 6 : `BLOCKED` — le harnais C06 construit le cas C qui impose `FAIL` par conception ; aucun affaiblissement, aucune conversion `FAIL` → `PASS`, aucune modification du harnais/juge/vérificateur ; décision propriétaire distincte requise pour une évolution de contrat si un `PASS` est exigé
  - Proof: ✓ C11 externe toujours `PASS` (`verify_c11_evidence`, review `1703f508…`, RunResult `293fd287…` inchangé) ; Registry réel non muté (`status=OK`, 2 événements, digest `f2b3303d…`, fichiers inchangés) ; `activation_authorization_ref=null` ; aucune activation

---

### SM-MVP-01 — Shared Memory MVP (memoire partagee entre agents)

**Objectif :** Fournir un mecanisme de handoff structure, immutable et verifiable entre agents, sans daemon ni dependance externe.
**Branche source :** `sxag/shared-memory-mvp-01` | **Branche integration :** `sxag/migration-2026-12-11`
**Commits :** `7c186b2` (MVP initial), `f950808` (C1-C3), `6e719a2` (verrou de remplacement)
**Statut :** `[x]` ACCEPTED — decision proprietaire 2026-12-13

- [x] Module `sxag/memory/handoff.py` : `write_handoff`, `read_handoff`, `list_handoffs`
  - Proof: commit `7c186b2`, 92 tests `test_sxag_memory_handoff.py` passed
- [x] Module `sxag/memory/validator.py` : validation stricte, confinement chemins, hash SHA-256, detection secrets
  - Proof: commit `7c186b2`, tests CA-01 a CA-11 couverts
- [x] Fichiers `sxag/memory/__init__.py`, `schema-v1.toml`
  - Proof: commit `7c186b2`, schema v1 declare
- [x] Corrections post-revue C1-C3 (root par defaut, successeur unique, tests multi-process)
  - Proof: commit `f950808`
- [x] Verrou de remplacement par handoff (O_CREAT | O_EXCL | O_NOFOLLOW)
  - Proof: commit `6e719a2`
- [x] Revue independante Kiro : PASS WITH RESERVATIONS
  - Proof: rapport de revue dans la conversation proprietaire, 2026-12-13
- [x] Integre dans `sxag/migration-2026-12-11` : commit de merge `d148ac1`
  - Proof: origin/sxag/migration-2026-12-11 = d148ac17dcf86a5844c298389bed732c31f3c693

---

### SM-CP-01 — Operational Checkpoints (checkpoints d agents)

**Objectif :** Convention de checkpoint au-dessus du schema v1 pour permettre la continuite et la passation entre agents.
**Branche source :** `sxag/shared-memory-checkpoints` (fast-forwarde vers R3)
**Branche integration :** `sxag/migration-2026-12-11`
**Commits :** `07c5566` (SM-CP-01 initial, 07c556641e9ea539757c41a1f0fbe1c1d647974c), `9f78a5b` (correctif R3, 9f78a5b2faa891591925a37e586c06e98723601d)
**Statut :** `[x]` ACCEPTED WITH RESERVATIONS — decision proprietaire 2026-12-13

- [x] Module `sxag/memory/checkpoint.py` : write_checkpoint, write_handover, latest_checkpoint, list_checkpoints, read_checkpoint, resume_brief
  - Proof: commit `07c5566`, 28 tests `test_sxag_memory_checkpoints.py` passed
- [x] Stages START, STEP, RISK, HANDOVER, END ; chaine via supersedes ; preservation declaratif
  - Proof: tests CP-01 a CP-11 passent
- [x] AGENTS.md mis a jour : protocole de checkpoint obligatoire pour tout agent
  - Proof: commit `07c5566`, test test_cp11_agents_md_documents_checkpointing PASS
- [x] Correctif R3 : verrou de creation initiale par project_id + task_ref pour START concurrent
  - Proof: commit `9f78a5b`, 8 tests `test_sxag_memory_checkpoint_concurrency.py` passed ; 5 passes de courses 8 threads / 8 processus : exactement 1 START, 7 refus checkpoint.start_conflict
- [x] Revue independante Kiro SM-CP-01 : PASS WITH RESERVATIONS
  - Proof: rapport de revue dans la conversation proprietaire, 2026-12-13
- [x] Contre-revue independante Kiro R3 : PASS WITH RESERVATIONS
  - Proof: rapport de contre-revue dans la conversation proprietaire, 2026-12-13
- [x] Non-regression SM-MVP-01 maintenue apres R3
  - Proof: 128 passed (92 handoff + 28 checkpoints + 8 concurrence) sur worktree sxag/migration-2026-12-11 post-merge
- [x] Fast-forward sxag/shared-memory-checkpoints vers 9f78a5b pousse
  - Proof: origin/sxag/shared-memory-checkpoints = 9f78a5b2faa891591925a37e586c06e98723601d
- [x] Integre dans sxag/migration-2026-12-11 : commit de merge d148ac1
  - Proof: origin/sxag/migration-2026-12-11 = d148ac17dcf86a5844c298389bed732c31f3c693

**Reserves acceptees (ne bloquent pas la cloture) :**
- R1 : END non terminal -- write_checkpoint(stage=END) reussit apres un END sans erreur.
- R2 : stage et state restent independants -- stage=END sans state=CLOSED est accepte.
- R3-RES-1 : si os.unlink du verrou echoue dans finally apres ecriture reussie, io.lock_release_failed ; checkpoint ecrit mais verrou residuel (recuperation manuelle documentee dans README).
- R3-RES-2 : coordination limitee aux processus partageant le meme memory_root ; deux worktrees avec chemins differents ne sont pas coordonnes.
- R4 : resume_brief ne produit pas d avertissement pour preservation=committed-and-pushed (contrairement a committed).

**Attribution :** commits portent les trailers Generated with Codebuff et Co-Authored-By: Codebuff. Identite de modele non prouvee independamment.

---

### SM-MVP-02 — Shared Memory : fermeture explicite des handoffs (close_handoff)

**Objectif :** Ajouter `close_handoff()` pour fermer un handoff ouvert de facon explicite et immutable, sans modifier son contenu historique.
**Branche source :** `sxag/shared-memory-mvp-02`
**Base commit :** `75f1ae5` (HEAD de `sxag/migration-2026-12-11`)
**Commit correctif :** `6066870a908500bbdb630abbc1d775662a833a5f`
**Commit documentaire :** `0133f692fc688bb5146d6c9c8060763f7a2b12d2`
**Statut :** `[x]` ACCEPTED — decision proprietaire 2026-12-14 ; integre dans `sxag/migration-2026-12-11` via fast-forward

#### Livraisons

- [x] `close_handoff()` dans `sxag/memory/handoff.py` : fermeture immuable par nouveau handoff state=CLOSED + supersedes ; delegue entierement a `write_handoff()` pour le verrou et la validite
  - Proof: ✓ implementee dans `sxag/memory/handoff.py`, 29 tests dedies dans `test_sxag_memory_handoff_close.py` passed
- [x] Validation de la raison : obligatoire, non vide, max 4000 chars, une seule ligne ; codes `close.empty_reason`, `close.reason_too_long`, `close.multiline_reason`
  - Proof: ✓ tests CM-04, CM-05, CM-06 passed
- [x] Refus des checkpoints CP/ : `close.checkpoint_refused` si task_ref commence par "CP/"
  - Proof: ✓ tests CM-10 passed ; checkpoint.py non modifie
- [x] Export dans `sxag/memory/__init__.py` et `__all__`
  - Proof: ✓ `test_nr_close_handoff_exported_from_package` passed
- [x] Tests SM-MVP-02 : 29 tests dedies dans `tests/test_sxag_memory_handoff_close.py` couvrant CM-01 a CM-15 + non-regression
  - Proof: ✓ 29 passed
- [x] CM-11 corrige : assertion narrowed to `HandoffNotFoundError` uniquement + verification integrite byte-pour-byte du handoff original
  - Proof: ✓ `test_cm11_cross_project_closure_refused` utilise `pytest.raises(HandoffNotFoundError)` ; handoff original intact verifie
- [x] CM-15 : refus de fermeture d une cible deja CLOSED ; code `close.target_not_open` ; aucun successeur cree
  - Proof: ✓ `test_cm15_already_closed_target_refused` passed : exception levee, aucun fichier cree, document original intact
- [x] README Shared Memory (`sxag/memory/README.md`) mis a jour : role, exemple, difference handoff/checkpoint, immutabilite, include_superseded, erreurs possibles + `close.target_not_open`
  - Proof: ✓ section "Fermeture explicite des handoffs (SM-MVP-02)" presente ; erreur `close.target_not_open` documentee
- [x] Non-regression SM-MVP-01 et SM-CP-01 maintenue
  - Proof: ✓ 157 passed (92 handoff + 28 checkpoints + 8 concurrence + 29 close), 0 failed — suite complete Shared Memory

#### Invariants verifies

- schema-v1.toml inchange
- Aucun handoff historique modifie ou supprime
- Pas de second successeur (delegue a write_handoff)
- Concurrence geree par le verrou de remplacement existant
- Isolation projet preservee
- Aucune modification de checkpoint.py

---

### T23-B — Extension des détections Sentinel

**Objectif :** 5 nouveaux types d'événements sans Finding, correction de `new_host` et `new_port`.
**Branche :** `a4-arena` | **Commit d'implémentation :** `08ee34acb2b544d2eb829c002b67457b30772dee` | **Intégration :** merge `d9509ab83c22835de479ebefd37c9ebaa9981fd5` | **Rapport :** `agent-exchange/t23-b-silent-event-state/T23-B-SILENT-EVENT-STATE-REPORT.md` (mise à jour `0dcd1cf27b22429c523c3679e492d4fd47d3fb8b`) | **Auteur :** Arena Code
**Statut :** `[x]` Terminé — **INTÉGRÉ — PASS** (2026-12-24)

- [x] Implémentation conforme à la spec ARENA.md révision 12 (B1/B2/B3)
  - Proof: ✓ commit `08ee34a`, intégré dans `origin/a4-arena` par merge `d9509ab`; rapport corrigé et intégré par `0dcd1cf`; merge CLI-UX-01 `b30a4d7` sans modifier `sentinel/alerting.py` ni `sentinel/notifications.py`.
- [x] Tests : 1960 existants + nouveaux T23-B passent
  - Proof: ✓ suite ciblée post-intégration `102 passed in 1945.32s` (alerting/notifications/findings_list); `git diff --check` clean; `compileall` exit 0.
- [x] Clôture documentaire et intégration CLI-UX-01
  - Proof: ✓ section de clôture ajoutée au rapport T23-B; `docs/IMPLEMENTATION-TRACKING.md` mis à jour; merge CLI-UX-01 `b30a4d7`.
- [x] Final a4-arena integration
  - Proof: ✓ remote `a4-arena` `49d20c6f36f5140767bba45325738c15344c47fe` includes this closure (`788c5bc023ce9e15d34a90a331f9a66920355300`) and preserves concurrent SXAG commits unmodified (not authored or altered by this session).

**Réserves acceptées (ne bloquent pas la clôture) :**
- `_classify_host` ne vérifie pas le champ `dev` explicitement — amélioration secondaire différée.
- Le contournement antérieur de quota par `state="whitelisted"` pour `host_ports_initialized` a été remplacé par l'implémentation approuvée `state="silent"`; les événements whitelist légitimes conservent `state="whitelisted"` (non réservé, non bloquant).

---

### T21 — `findings list` groupé par machine

**Objectif :** Affichage terminal groupé par IP avec blocs Security Findings / Inventory Observations.
**Branche :** `a4-arena` | **Commit :** `5e2be6b` | **Auteur :** Arena Code
**Statut :** `[x]` Terminé

- [x] `_render_grouped_findings` : groupement par `target_ip`, séparateur Rich, blocs Security/Inventory
  - Proof: ✓ commit `5e2be6b` présent dans l'historique (`git log --oneline | grep "5e2be6b"`)
- [x] `device_fingerprint` dans Inventory Observations uniquement, jamais dans Security Findings
  - Proof: ✓ commit message et tests `test_cli.py` section T21
- [x] Déviation critère 7 acceptée par le propriétaire (2026-11-08)
  - Proof: ✓ décision enregistrée dans ARENA.md §8.5 et MASTER-REFERENCE.md §5

---

### T23-A — Monitor UX plain-log + progress line

**Commits :** `d5459d3`, `a4ee6a6`, `016df75` | **Statut :** `[x]` Terminé
- Proof: ✓ git show --stat sur les 3 commits

---

### T26 — WHOIS/RDAP structuré

**Commits :** `ec1d6a2`, `8288cee` | **Statut :** `[x]` Terminé
- Proof: ✓ python-whois 0.9.6, RDAP structuré, git show --stat

---

### T22 — Credentials (périmètre V1 : FTP, SNMP, SSH-password, SMB)

**Statut :** `[x]` **CLOSED — PASS** (décision propriétaire APPROVED — INTEGRATE AND CLOSE, 2026-12-26) ; intégré à `a4-arena` par le merge non-fast-forward `b46811d`.
**Source :** branche `t22/credentials-v1-closure-fix-01`, commit `54f475f949e6c561207740bf6ff694873c722084` | **Base cible :** `origin/a4-arena` `2e19de4d9057bee0d31004da285f4df672a441d5` | **Rapports :** `agent-exchange/t22/T22-CREDENTIALS-V1-CLOSURE-FIX-01-REPORT.md`, `agent-exchange/t22/T22-CREDENTIALS-V1-INTEGRATION-CLOSURE-01-REPORT.md`

- [x] FTP : `_check_ftp_defaults` via `ftplib` (pré-existant)
  - Proof: ✓ présent dans `default_creds.py`, `test_default_creds.py`
- [x] SNMP : `_check_snmp_defaults` via SNMPv1 GET raw (pré-existant)
  - Proof: ✓ présent dans `default_creds.py`, `test_default_creds.py`
- [x] SSH (password only) : `_ssh_session` via `paramiko`
  - Proof: ✓ commit `fafd5ff`, `test_ssh_creds.py` (893 lignes), paramiko 5.1.0 installé
- [x] SMB : session auth via `smbprotocol`
  - Proof: ✓ commit `6ad9a86`, `test_smb_creds.py` (624 lignes), smbprotocol 1.17.0 installé

**Note (mise à jour 2026-12-26) :** les fixtures SSH sont indépendantes de l'umask depuis le correctif `54f475f` ; les 58 tests SSH passent sous `umask 022` et `002`. Les contrôles de sécurité de production du trust store sont inchangés (tests négatifs préservés).

#### Clôture — T22-CREDENTIALS-V1-INTEGRATION-CLOSURE-01 (2026-12-26)

- [x] Correctif SNMP : exactement une requête par communauté/endpoint en cas de `SNMP_NO_RESPONSE` (`RETRIABLE_TIMEOUTS = frozenset({TIMEOUT_BEFORE_PASSWORD})`) ; `TIMEOUT_BEFORE_PASSWORD` FTP conservé
  - Proof: ✓ `detect/default_creds.py:46` ; `test_snmp_no_response_stops_service_after_exactly_one_request` passed (`call_count == 1`)
- [x] Fixtures SSH indépendantes de l'umask ; tests négatifs de sécurité SSH présents et passants
  - Proof: ✓ `tests/test_ssh_creds.py` — 58 passed sous `umask 022` et 58 passed sous `umask 002`
- [x] Intégration à `origin/a4-arena` par merge non-fast-forward, sans conflit et sans réécriture du commit source
  - Proof: ✓ merge `b46811d6f5e46f04b3fc7efb70c6f4179fa230b9` (parents `2e19de4` et `54f475f`)
- [x] Tests après intégration (HOME isolé, umask 022)
  - Proof: ✓ suite T22 de référence : 327 passed, 0 failed ; avec `test_credential_vault.py` : 358 passed, 0 failed ; `git diff --check` propre
- [x] Documentation mise à jour et verdict final enregistré
  - Proof: ✓ `docs/MASTER-REFERENCE.md`, `docs/IMPLEMENTATION-TRACKING.md`, rapport de clôture ; verdict **`T22 — CLOSED — PASS`**

#### Livraison locale — parcours Credentials (phrase maître et résumé) — 2026-12-06

**Base :** branche `a4-arena`, HEAD `7614476` (descendant de `579c4f3`). **Code et tests commités dans `7188c62e16ff815aede9f343f51a237c6bada38d` (commit local) ; documentation dans un commit séparé ; aucun push.**
**Fichiers :** `core/credential_vault.py`, `cli.py`, `tests/test_credential_vault.py`, `tests/test_creds_cli.py`, `docs/T22-CREDENTIALS.md`, `docs/MASTER-REFERENCE.md`, `docs/IMPLEMENTATION-TRACKING.md`.

- [x] Politique de phrase maître : 4–1024 caractères, sans exigence de diversité ; messages distincts pour moins de 4 et plus de 1024 caractères ; validation d'ouverture des coffres existants préservée.
  - Proof: ✓ `tests/test_credential_vault.py` — 31 passed (3 refusé, 4/20/1024 acceptés, coffre ancienne politique ouvert, mauvaise phrase refusée proprement).
- [x] Prompt de création `Vault master passphrase` : politique 4–1024 et irrécupérabilité affichées avant saisie, avertissement non bloquant sous 12 caractères, double saisie conservée, phrase jamais affichée ni journalisée.
  - Proof: ✓ `tests/test_creds_cli.py` — 27 passed.
- [x] Résumé : `[TESTED]`, `[DECLINED BY USER]`, `[NOT TESTED]`, `[PARTIAL/ERROR]` ; message explicite à zéro tentative ; refus volontaire en sortie `0` ; confirmations par service conservées ; aucun `--yes`.
  - Proof: ✓ tests ciblés CLI ; `check_default_creds()` appelé après ouverture du coffre ; erreur technique non transformée en succès.
- [x] Non-régression Credentials : `test_creds_security.py`, `test_default_creds.py`, `test_smb_creds.py` — 208 passed ; `test_ssh_creds.py` — 58 passed (`umask 022`) ; `test_credential_dictionary.py` — 34 passed ; `test_cli.py -k "cred or vault"` — 4 passed.
- [x] Aucun changement du KDF, du salt, d'AES-GCM, de la clé enveloppée ni du format v1 ; aucune réouverture de DEC-05.
- [x] Clôture T22 : correctif `54f475f` intégré par le merge `b46811d` ; suite T22 327 passed (358 avec le coffre), SSH 58 passed sous `umask 022` et `002` ; verdict `T22 — CLOSED — PASS`.
  - Proof: ✓ décision propriétaire APPROVED — INTEGRATE AND CLOSE (2026-12-26) ; `agent-exchange/t22/T22-CREDENTIALS-V1-INTEGRATION-CLOSURE-01-REPORT.md`

---

### NETLAB-SCAN-VALIDATION-DEFECTS-FIX-01 — Correction des défauts D-01 à D-05 (intégré)

**Statut :** `[x]` **INTEGRATED — PASS WITH RESERVATIONS** (décision propriétaire APPROVED — INTEGRATE AND CLOSE, 2026-12-26) ; intégré à `origin/a4-arena` par le merge non-fast-forward `39b6df43cc6edbdb9e4cc6ecab6787da6cbc6497`.
**Source :** branche `netlab-scan/validation-defects-fix-01`, tip `6dc8cb69a3f644631dc7f6cfc35c3aa355b90a06` ; correctifs D-01 à D-05 `4e3a741361b8ee886561cecdf2c5eaaa4fad87a2` | **Base cible :** `origin/a4-arena` `dad635a0f18080a39fa779aa5d995480d491aaec` | **Rapport :** `agent-exchange/netlab-scan/NETLAB-SCAN-VALIDATION-DEFECTS-FIX-01-REPORT.md`

- [x] D-01 : résultat de phase `services_detection` non certifié retourné par `run_service_detection_pass` et persisté dans `scan_run_details` (pipeline + `auto_scan`)
  - Proof: ✓ `detect/tcp_scan.py`, `cli.py` — `TestD1ServicesRunDetail` ; 18 tests dédiés PASS
- [x] D-02 : outcome `EMPTY` enregistré pour un hôte sans port TCP ouvert (y compris mono-hôte)
  - Proof: ✓ `cli.py`, `core/database.py` — tests D-02 PASS
- [x] D-03 : outcomes `cancelled` persistés pour les passes profondes refusées/interrompues et pour une passe services refusée
  - Proof: ✓ `cli.py` — tests D-03 PASS
- [x] D-04 : existence de session vérifiée avant ouverture SQLite dans la génération de rapport (aucune base vide créée)
  - Proof: ✓ `reports/generator.py`, `core/database.py` — `TestD4ReportNoEmptyDb` PASS
- [x] D-05 : exemple documenté `auto_scan` couvert dans `tests/test_cli_help.py`
  - Proof: ✓ `tests/test_cli_help.py` — 66 passed
- [x] Intégration à `origin/a4-arena` par merge non-fast-forward, sans conflit et sans réécriture de l'historique ; correctifs identiques octet pour octet à `4e3a741`
  - Proof: ✓ merge `39b6df43cc6edbdb9e4cc6ecab6787da6cbc6497` (parents `dad635a0` et `6dc8cb69`) ; aucun commit `a4-arena` depuis `982a7fd` n'a touché les six fichiers corrigés
- [x] Tests après intégration (HOME isolé `chmod 700`, `umask 022`)
  - Proof: ✓ 18 tests D-01..D-05 PASS ; suites ciblées CLI/reports/scan run details/TCP/outcomes 594 passed ; ciblés EMPTY/cancelled/auto_scan/DB vide 15 passed ; ciblés D-04/rapports 24 passed ; ciblés `-sS`/`-sU`/`-O`/services 135 passed ; `test_scan_sudo.py` 37 passed
- [x] Documentation mise à jour et verdict final enregistré ; `main` inchangée
  - Proof: ✓ `docs/MASTER-REFERENCE.md`, `docs/IMPLEMENTATION-TRACKING.md`, rapport ; `main` / `origin/main` = `8366722f742fcab0c76881b3b74629025b84eb44`

**Réserves conservées :** Ctrl-C réel pendant Nmap, timeout OS réel, expiration naturelle du cache sudo, validation multi-plateforme, deux échecs préexistants SXAG/C06 (`tests/test_sxag_c06_linux_integration.py`).

---

### NETLAB-DISCOVER-ARP-AND-OS-SEPARATION-01 — Découverte ARP privilégiée locale et séparation DISCOVER / OS (branche isolée)

**Statut (réconcilié le 2027-01-02) :** `[x]` **INTEGRATED** dans `origin/a4-arena` — code et tests `f2e10be` intégrés via le merge `9a65168` (2026-12-29, avec les correctifs de version de service Nmap), vérifié ancêtre du candidat final ; **validation réelle sudo/ARP interactive toujours `NOT VERIFIED`** ; **acceptation propriétaire non consignée** ; `main` inchangée.
**Base :** `origin/a4-arena` `070e77856aa98dd2fd2858f93af58f606dc48597` | **Rapports :** `agent-exchange/SENTINELX-NMAP-PRODUCT-VERSION-AND-ARP-INTEGRATION-01-REPORT.md` (intégration) et `agent-exchange/netlab-scan/NETLAB-DISCOVER-ARP-AND-OS-SEPARATION-01-REPORT.md` (présent sur la branche isolée `netlab/discover-arp-os-separation-01`, absent de `origin/a4-arena` et du candidat)

- [x] D1 : découverte ARP privilégiée uniquement pour une cible IPv4 directement connectée à une interface locale ; `nmap -sn -PR -n -oX -` lancé via `sudo` ciblé sur Nmap, extraction IP/MAC/hostname du XML, échec `sudo` explicite sans faux succès vide ; jamais de `-PR` pour cible routée/distante, IPv6, hostname ou simple RFC1918
  - Proof: ✓ `recon/device_fingerprint.py`, `core/nmap_privileges.py` (`PRIVILEGED_NMAP_FLAGS`/`PRIVILEGED_NMAP_NOTICE`) ; classification réelle observée : `192.168.1.0/24` routé non local, `172.20.10.4` local via `sudo nmap -sn -PR -n -oX -` ; tests dédiés PASS
- [x] D2 : `fingerprint()` limité à la découverte (aucun appel automatique `_run_nmap_os`, aucune progression « Pass 2/2 — Identification du système ») ; hôtes conservés avec `service_version == ""`, DISCOVER `ok` indépendant d'un timeout OS ; `run_os_detection()`, `netlab scan --os` et `auto_scan` explicite (timeout OS fixe 60 s) conservés
  - Proof: ✓ `recon/device_fingerprint.py`, `cli.py`, `recon/README.md` ; `auto_scan` refusé n'appelle jamais Nmap `-O`, accepté exécute une seule passe OS par hôte actif, `auto_scan --yes` conserve l'acceptation ; tests dédiés PASS
- [x] Tests D1/D2, non-régression `tests/test_netlab_scan_validation_defects.py` (18 tests D-01..D-05) et interruption Nmap sans processus orphelin
  - Proof: ✓ 661 passed au total (`test_netlab_discover_arp_os_separation.py` 37, `test_device_fingerprint.py` 63, `test_cli_coherence.py` 57, `test_netlab_scan_validation_defects.py` 18, `test_scan_sudo.py` 37, `test_scan_confirmations.py` 15, `test_scan_adapters.py` 35, `test_target_validation.py` 34, `test_scan_outcomes.py` 38, `test_sentinel_stop_during_scan.py` 17, `test_sentinel_baseline.py` 38, `test_sentinel_baseline_reliability.py` 77, `test_cli.py` 195)
- [ ] Validation réelle sudo/ARP interactive sur `192.168.1.0/24` : **NON EXÉCUTÉE** dans cette campagne (shell sans TTY, `sudo -n` refuse, cible routée via `172.20.10.1`) ; déclarée `NOT VERIFIED` dans le rapport, aucun résultat simulé présenté comme réel

---

### D1–D4 — Event persistence reliable

**Commit :** `d2aa8a2` | **Statut :** `[x]` Terminé
- Proof: ✓ git show --stat

---

### B1–B7/C1 — Baseline learning/relearn reliable

**Commits :** `c80acf6`, `4bc4d5a`, `1ee02c9` | **Statut :** `[x]` Terminé
- Proof: ✓ git show --stat

---

### T19 — SMB enrichment (writable/users/policy)

**Commit :** `9a5dbbf` | **Statut :** `[x]` Terminé
- Proof: ✓ git show --stat

---

### T18 — OS device_fingerprint → CVE matching

**Commit :** `545708d` | **Statut :** `[x]` Terminé
- Proof: ✓ git show --stat

---

### T14 — Migration smb_enum → enum4linux-ng

**Commit :** `e6ff855` | **Statut :** `[x]` Terminé
- Proof: ✓ git show --stat

---

### P2-3 + T12 — CLI standalone + suggestions contextuelles

**Commit :** `3a5ef3a` | **Statut :** `[x]` Terminé
- Proof: ✓ git show --stat

---

### T17 — README `netlab findings rescan`

**Commit :** `1bcb25e` | **Statut :** `[x]` Terminé
- Proof: ✓ git show --stat

---

### T16 — KB lookup CVE-specific

**Commit :** `97f644b` | **Statut :** `[x]` Terminé
- Proof: ✓ git show --stat

---

### CVE-SAFETY-01 — Sécurité de la base CVE locale (Phases 1, 2A, 2B, 3)

**Branche :** `cve-safety-01-phase2b-implementation`
**Commits :** `cdc080a`, `0fdb701`, `343969e`, `1707d34`, `065a256`, `751a026`, `c100cab`, `0c059e1`, `4d8fa92`, `88d22f3`, `e91750e`, `d5a8855`
**Statut :** `[x]` Terminé — `CLOSED WITH RESERVATIONS` (décision propriétaire du 2026-12-17)

- [x] Phase 1 — matching CVE exact, agrégation multi-match, confiance, états de la KB, avertissement CLI.
  - Proof: ✓ diff `cdc080a` ; `109 passed` (`test_service_detection.py`), `58 passed` (`test_knowledge_base.py`), `58 passed` (`test_cli_coherence.py`).
- [x] Phase 2A — provenance et plages de versions vérifiées, corrections de bornes.
  - Proof: ✓ `343969e^` = 11 entrées/17 références ; `343969e` = 11/17 après suppression SNMP et éclatement MySQL ; provenance HTTPS complète.
- [x] Phase 2B — sept CVE vérifiées, réserve ProFTPD documentée, réconciliation 38 CVE.
  - Proof: ✓ KB finale 18 entrées/24 références uniques ; scores recoupés avec l'API NVD 2.0 ; `115 passed` (Phase 2B + qualité + liens NVD).
- [x] Phase 3 — liens NVD dans le rapport HTML, guide de maintenance de la KB.
  - Proof: ✓ `12 passed` (`test_report_nvd_links.py`) ; `85 passed` (`test_reports.py`) ; génération sans appel réseau.
- [x] Contre-revue indépendante globale.
  - Proof: ✓ `agent-exchange/CVE-SAFETY-01-GLOBAL-COUNTER-REVIEW-DEEPSEEK.md` — `PASS WITH RESERVATIONS`, aucune anomalie bloquante ou majeure.
- [x] Clôture propriétaire et réserves acceptées.
  - Proof: ✓ `agent-exchange/CVE-SAFETY-01-OWNER-CLOSURE.md` — `CLOSED WITH RESERVATIONS`.

**Réserves acceptées :** entrée ProFTPD documentaire mais fonctionnellement inactive ; décompte des 38 CVE non vérifiable à la source Kiro ; limites mineures de `_extract_version`, du test `rc3` et du matching `not_affected_versions` ; suite complète non rejouée en contre-revue. Voir le rapport de clôture.

**Réconciliation Phase 2B (Lot D, 2027-01-02) — document dédié `docs/CVE-SAFETY-01-PHASE2B-RECONCILIATION.md` :**
- périmètre réel : `knowledge/cve_db.json` = 18 entrées / 24 références ; **7 entrées Phase 2B CONDITIONAL** (**6 actives** : CVE-2026-137827, CVE-2026-130807, CVE-2024-38475, CVE-2024-39573, CVE-2023-44487, CVE-2023-42115 ; **1 documentaire inactive** : CVE-2020-9273 ProFTPD 1.3.7, `DOCUMENTED RESERVE — NOT ACTIVE`) ;
- la mention « 5 CVE CONDITIONAL » (préflight A-10/mission) n'a **aucune liste nominative vérifiable** dans le dépôt, les refs ou les rapports (document source Kiro `CVE-SAFETY-01-PHASE2B-KIRO-FINAL-IMPLEMENTATION-SCOPE.md` absent) — écart documenté sans invention ;
- preuves externes du 2027-01-02 : API NVD 2.0 indisponible (HTTP 503), enregistrements MITRE consultés pour les 7 CVE, avis éditeurs Apache/Exim/nginx/ProFTPD consultés, **CISA KEV 2026.12.31** : **CVE-2024-38475** et **CVE-2023-44487** présentes, les 5 autres absentes ;
- décision : conserver les 7 entrées `CONDITIONAL` (aucune nouvelle CVE déclarée résolue, aucune dépendance SentinelX concernée, aucune acceptation de risque résiduel prononcée) ; écart de score CVE-2026-130807 et réserves propriétaires maintenus ;
- tests ciblés du 2027-01-02 : `tests/test_cve_db_phase2b.py`, `test_cve_db_quality.py`, `test_report_nvd_links.py`, `test_service_detection.py`, `test_knowledge_base.py`, `test_misconfig_detection.py` → **328 passed**.

---

### CONFIDENCE-CLI — Colonne Confidence dans les tables de findings

**Objectif :** Afficher `Finding.confidence` (CONFIRMED / PROBABLE / POSSIBLE) dans les deux tables de findings de `cli.py`.
**Branche :** `a4-arena` | **Base commit :** `3657498` | **Auteur :** Kiro
**Fichiers :** `cli.py`, `tests/test_cli.py`
**Statut :** `[x]` Implémenté, accepté par le propriétaire le 2026-12-17, intégré dans `a4-arena` (commit initial `85870ac`, contre-revue et corrections `7fe08ed` ; rapport d'intégration : `agent-exchange/confidence-cli/CONFIDENCE-CLI-INTEGRATION-REPORT.md`)

#### Phase 1 — Implémentation `cli.py`

- [x] Colonne `Confidence` après `Severity` dans `_render_findings_table`
  - Proof: ✓ `cli.py` ligne ~1896 : `table.add_column("Confidence")` présent, `f.confidence.name` dans le tuple ligne (`grep -n "Confidence" cli.py`)
- [x] Colonne `Confidence` après `Severity` dans `_render_security_block`
  - Proof: ✓ `cli.py` ligne ~1997 : même ajout (`grep -n "Confidence" cli.py`)

#### Phase 1 — Tests `tests/test_cli.py`

- [x] 4 assertions ID mises à jour avec `[:7]` (Rich tronque l'ID à 7 chars + `…` à 80 col quand la table s'élargit)
  - Proof: ✓ `grep -n "\\[:7\\]" tests/test_cli.py` retourne 4 occurrences
- [x] `test_security_block_shows_confidence_column` ajouté
  - Proof: ✓ présent dans `tests/test_cli.py` ligne ~1072
- [x] `test_flat_findings_table_shows_confidence_column` ajouté
  - Proof: ✓ présent dans `tests/test_cli.py` ligne ~1082
- [x] Suite ciblée : 14/14 passed (`TestFindingsList` + `TestFindingsListGroupedByMachine`)
  - Proof: ✓ pytest, branche a4-arena, post-modification

#### En attente

- [x] Commit (`85870ac`, `feat(cli): add confidence column to findings tables`)
  - Proof: `85870ac` présent dans `origin/a4-arena` (`git branch -r --contains 85870ac`, vérifié 2026-11-12)
- [x] Push vers `origin/a4-arena`
  - Proof: `git branch -r --contains 85870ac` renvoie `origin/a4-arena`

#### Contre-revue finale — branche `confidence-cli/final-review` (2026-12-17)

**Verdict :** `PASS` (implémentation et tests conformes). Rapport : `agent-exchange/confidence-cli/CONFIDENCE-CLI-FINAL-REVIEW.md`.

- [x] Défaut d'affichage réel corrigé : à 80 colonnes, `Confidence` était tronqué en `CONFIR…` / `PROBAB…` / `POSSIB…`.
  - Proof: `no_wrap=True` ajouté sur `Confidence` et `Module` dans `_render_findings_table` et `_render_security_block` (`cli.py`) ; rendus à 60 et 80 colonnes montrent les trois valeurs entières.
- [x] Tests renforcés pour vérifier la sortie réellement rendue des deux tables.
  - Proof: `_capture_rendering()` et `_assert_confidence_rows()` dans `tests/test_cli.py` ; `test_flat_findings_table_shows_confidence_column` et `test_security_block_shows_confidence_column` vérifient l'en-tête `Confidence` et l'association de chaque valeur au bon Finding sur la sortie Rich capturée.
- [x] Validation ciblée et complète du fichier de tests.
  - Proof: `venv/bin/python -m pytest tests/test_cli.py -q --tb=short` → `108 passed in 273.66s` ; sélection Findings → `14 passed`.
- [x] `git diff --check` sans erreur.
  - Proof: exit 0.

#### Acceptation et intégration dans `a4-arena` (2026-12-17)

- [x] Décision propriétaire du 2026-12-17 : ticket `CONFIDENCE-CLI` accepté sur la base de la contre-revue indépendante `PASS` ; intégration dans `a4-arena` et mise à jour documentaire autorisées.
  - Proof: rapport d'intégration `agent-exchange/confidence-cli/CONFIDENCE-CLI-INTEGRATION-REPORT.md`.
- [x] Commit source `7fe08edc58030a13d9d7a1cc43dcbacc893f675d` intégré dans `a4-arena` par fast-forward (`5ab6873` → `7fe08ed`).
  - Proof: `git log --oneline a4-arena` ; HEAD initial `origin/a4-arena` = `5ab687353d3130f3c4c1bcf9b3740702f36d2f50`.
- [x] Validation exécutée après intégration sur `a4-arena` (worktree à `7fe08ed`).
  - Proof: `venv/bin/python -m pytest tests/test_cli.py -q --tb=short` → `108 passed in 193.54s` ; `git diff --check` → aucune erreur.
- [x] Commit d'intégration documentaire sur `a4-arena` et push vers `origin/a4-arena`.
  - Proof: `3014334ff147e70f771abb2a46144eb92b86b04d` (rapport, suivi et référence maître) ; `git ls-remote origin refs/heads/a4-arena` vérifié après push ; `main` inchangée (`8366722`).

---

---

## Tâche en cours

Aucune tâche en cours (réconciliation du 2026-12-26). La dernière tâche clôturée est `A2-01` (DEC-11, statut **CLOSED — PASS WITH RESERVATIONS**, décision propriétaire du 2026-12-25, intégrée à `a4-arena` par le merge `02591f1` le 2026-12-26) — voir la section « A2-01 » ci-dessous et `docs/MASTER-REFERENCE.md` §5bis.

---

### T20 — Rapport HTML refonte présentation

**Objectif :** Compléter le rapport HTML selon la spécification approuvée dans `docs/MASTER-REFERENCE.md` §7 (sept indicateurs Section 01, rendu Section 04 par machine, branding exact).
**Branche :** `t20/html-report-redesign` | **Base commit :** `caf1078` (`origin/a4-arena`, CVE-SAFETY-01 intégré) | **Commit d'implémentation :** `0f723a91658ec583c1f428142e7e68b799c80b0b`
**Fichiers :** `reports/generator.py`, `reports/templates/report.html`, `tests/test_reports.py`
**Commit de merge :** `23a8d04` (merge T20 → `a4-arena`, 2026-12-20)
**Statut :** `[x]` CLOSED — intégré dans `a4-arena` (merge `23a8d04`, 2026-12-20)

#### Indicateurs Section 01

- [x] Highest Severity, Targets with open findings, Priority Target, Main Open Problems ajoutés
  - Proof: ✓ helpers `_compute_highest_severity`, `_compute_targets_with_open_findings`, `_compute_priority_target`, `_compute_main_open_problems` dans `reports/generator.py` ; Worst Current Threat, Assessment Completeness et Discovery State conservés
- [x] Les quatre nouveaux indicateurs excluent Inventory Observations et Findings fermés/résolus
  - Proof: ✓ tests `TestSection01Indicators` ; premier passage 100 passed / 1 failed (assertion de test), assertion corrigée, second passage 101 passed

#### Rendu par machine Section 04

- [x] `_build_findings_by_host()` et blocs par IP : Security Findings, Inventory Observations, Recommendations
  - Proof: ✓ `reports/generator.py`, `reports/templates/report.html` ; tests `TestPerMachineRendering`
- [x] Top 5 + « Voir plus » par machine pour Findings et Recommendations ; inventaire sans sévérité ni score ; détails inline conservés
  - Proof: ✓ tests `TestTopFindings`, `TestRecommendationsPagination`, `TestPerMachineRendering`

#### Branding et contrats

- [x] `--accent: #e02020`, Critical `#ff3b3b`, `X` en `1.2em` rouge, dark/light conservé
  - Proof: ✓ `TestPaletteAndTheme`, captures Firefox sombre et claire dans `/tmp/t20-dark.png` et `/tmp/t20-light.png`
- [x] Contrat JSON strictement inchangé
  - Proof: ✓ génération réelle : clés `report_generated_at`, `session`, `scoring_formula`, `findings_count`, `summary`, `findings` ; `TestJsonContractT20`

#### Validation exécutée

- [x] `venv/bin/python -m pytest tests/test_reports.py -q --tb=short`
  - Proof: ✓ `101 passed in 808.67s (0:13:28)`, RC=0
- [x] Génération HTML et JSON depuis une session synthétique
  - Proof: ✓ `/tmp/t20-report-check/report.html` et `report.json` ; indicateurs et branding présents, 3 blocs machine, Finding fermé exclu de `main-open-problems`
- [x] `git diff --check`
  - Proof: ✓ rc 0
- [x] Rapport de livraison
  - Proof: ✓ `agent-exchange/t20/T20-IMPLEMENTATION-REPORT.md`
- [x] Checkpoints Shared Memory
  - Proof: ✓ START `d5962f00-f468-4bea-b695-5fa7394188ae`, STEP `b9b43543-ae1c-4fae-8255-054232a0721d`, END enregistré après push

**Réserve :** suite complète du dépôt non relancée ; vérification visuelle Firefox limitée au rendu initial sombre/clair (interaction clic couverte par tests Node). **Fusion vers `a4-arena` réalisée** par le merge `23a8d04` (2026-12-20) ; l'acceptation propriétaire de T20 n'est pas consignée séparément dans le dépôt.

---

### SENTINEL-NETID-01 — Stabiliser l'identité réseau Sentinel Monitor

**Objectif :** Résoudre l'identité réseau avant toute création persistante quand la MAC de la passerelle est temporairement indisponible.
**Branche source :** `sentinel-netid-01/impl`
**Branche intégration :** `a4-arena`
**Commit de merge :** `c2f6f4b`
**Statut :** `[x]` Terminé — INTEGRATED WITH OWNER-ACCEPTED RESERVATIONS

- [x] Merge `sentinel-netid-01/impl` (`301c134e6868ea2a0e7ebdf53189ea7aef1c3511`) dans `a4-arena`
  - Proof: ✓ commit `c2f6f4b`, présent dans `origin/a4-arena` (`git merge-base --is-ancestor c2f6f4b origin/a4-arena`)
- [x] 23 tests `tests/test_sentinel_netid.py` passés
  - Proof: ✓ 23 passed dans le rapport d'intégration
- [x] Tests de compatibilité ciblés (baseline, notifications, persistence-fix, database_paths, storage_paths, persistence, présentation ciblés, lifecycle ciblés)
  - Proof: ✓ tous passés (23 + 38 + 77 + 16 + 72 + 11 + 4 + 19 = 260 tests)
- [x] Trois réserves acceptées et conservées, non requalifiées en PASS
  - Proof: ✓ documentées dans `agent-exchange/integration/A4-ARENA-NETID-CLIUX-INTEGRATION-REPORT.md` et `agent-exchange/sentinel-netid-01/SENTINEL-NETID-01-IMPLEMENTATION-REPORT.md`

**Réserves acceptées (ne bloquent pas la clôture) :**
- R1 : l'observation sans MAC suffisamment fiable reste UNKNOWN ; pas de réutilisation conjecturale sur CIDR+IP uniquement
- R2 : le résolveur n'émet pas CHANGED automatiquement ; une MAC différente sur une seule observation ARP reste UNKNOWN
- R3 : les bases SQLite parasites ou incohérentes ne sont pas supprimées automatiquement ; peuvent bloquer la résolution

---

### CLI-UX-01-B — Localisation du refus de découverte et alignement des tests CLI

**Objectif :** Remplacer le message d'annulation anglais par le message opérationnel français dans `cli.py` et aligner les assertions de prompt dans `tests/test_cli.py`.
**Branche source :** `cli-ux-01/closure-fix`
**Branche intégration :** `a4-arena`
**Commit de merge :** `6d051a4`
**Commit de correctif post-merge :** `87f42bc` (import `typer` + mocking `tests/test_smb_enum.py`)
**Statut :** `[x]` Terminé — CLOSED

- [x] Merge `cli-ux-01/closure-fix` (`241a5e519563befbefa65ceead7a9aeca86c8d55`) dans `a4-arena`
  - Proof: ✓ commit `6d051a4`, présent dans `origin/a4-arena` (`git merge-base --is-ancestor 6d051a4 origin/a4-arena`)
- [x] Correction A : message d'annulation français dans `cli.py` (`"Découverte des hôtes annulée."`)
  - Proof: ✓ `cli.py:965`, remplace `"Host discovery cancelled."`
- [x] Correction B : assertion de prompt français dans `tests/test_cli.py`
  - Proof: ✓ `tests/test_cli.py:774-776`, prompt `"[device_fingerprint] Démarrer la découverte d'hôtes sur 192.168.1.1? [y/N]"`
- [x] Alignement `tests/test_scan_confirmations.py` sur le nouveau message français
  - Proof: ✓ `"Découverte des hôtes annulée."` au lieu de `"Host discovery cancelled."`
- [x] Tests ciblés : 777 suites métier + 9 tests CLI filtrés + 203 tests smb_enum
  - Proof: ✓ tous passés, documentés dans le rapport d'intégration
- [x] Conflits de merge résolus dans `detect/smb_enum.py`, `detect/udp_scan.py`, `recon/device_fingerprint.py` sans suppression de fonctionnalité
  - Proof: ✓ messages français de closure-fix conservés + comportement a4-arena préservé

**Réserves restantes (préexistantes, non liées aux corrections) :**
- 2 tests de progression (`test_pass_one_progress_label_is_operational`, `test_pass_two_progress_label_is_operational`) échouent sous Rich 15.0.0, prouvé sur baseline `7525cdf`, indépendamment des corrections CLI-UX-01-B

---

## Tâches non commencées

---

Aucune tâche non commencée dans ce périmètre.

---

## Tâches partiellement livrées — validation nécessaire

---

### T24 — `dns_enum` + `passive_recon` corrections

**Commit livré :** `cf5d821` | **Intégration dans `a4-arena` :** merge `c7ed823` (2026-12-21, rapport `agent-exchange/integration/T24-INTEGRATION-REPORT.md`) | **Validation :** `agent-exchange/t24/T24-VALIDATION-REPORT.md` (177 tests ciblés, verdict **PASS WITH RESERVATIONS**) | **Statut :** `[x]` Code livré, intégré, **validation technique effectuée — PASS WITH RESERVATIONS** ; acceptation propriétaire non prononcée

- [x] Code livré : `dns_enum.py`, `passive_recon.py`, `rdap.py`, `registration.py`, CLI, `dependencies.py`, `vulnerabilities.json`
  - Proof: ✓ commit `cf5d821`, git show --stat ; intégré par le merge `c7ed823`
- [x] Valider : `evidence.command` reflète dnspython (pas `dig`)
  - Proof: ✓ corrigé par `64dda32` (`fix(dns_enum): evidence.command uses dnspython instead of dig`) ; confirmé par le rapport de validation (critère 1 de `T24-VALIDATION-REPORT.md`)
- [x] Valider : WHOIS structuré SOC/pentest + dump brut dans `evidence.raw`
  - Proof: ✓ rapport de validation `T24-VALIDATION-REPORT.md` §Critères ; 177 tests ciblés passés
- [x] Valider : `Confidence` → `PROBABLE` si résultat non autoritaire
  - Proof: ✓ rapport de validation `T24-VALIDATION-REPORT.md`
- [x] Valider : `Exposure` données DNS publiques → `EXTERNAL`
  - Proof: ✓ rapport de validation `T24-VALIDATION-REPORT.md`
- [x] Valider : `passive_recon` filtrage réseau rigoureux, IPv6 système exclue, ARP stale → `PROBABLE`
  - Proof: ✓ rapport de validation `T24-VALIDATION-REPORT.md`
- [x] Valider : `avahi-browse` documenté comme émettant du trafic mDNS
  - Proof: ✓ rapport de validation `T24-VALIDATION-REPORT.md`

**Réserves maintenues (non bloquantes) :** R1 (délai `socket.getaddrinfo` sans borne explicite), R2 (ARP non validé sans `arp` ni `ip`), R3 (Windows non validé pour avahi/ARP), R4 (RDAP/WHOIS réels non testés, fake uniquement), R5 (**`Exposure.UNKNOWN` manquante** — le Finding d'enregistrement devrait idéalement être `UNKNOWN` mais cette valeur n'existe pas dans le contrat actuel — **décision propriétaire requise**). **Validation technique : `PASS WITH RESERVATIONS` (177 tests) ; acceptation propriétaire non prononcée.**

---

### T25 — Multi-host : 1 confirmation par opération

**Commit initial :** `f87b140` | **Correctif DISCOVER :** `34a9149` | **Statut :** `[x]` Validé et clos le 2026-12-06 (rapport : `agent-exchange/t25/T25-VALIDATION-REPORT.md`)

- [x] Code livré : `_confirm_batch_scan(module, ips, ports, profile)`, `--yes`, tests `test_scan_confirmations.py`
  - Proof: ✓ commit `f87b140`, git show --stat (238 lignes de tests)
- [x] Valider : 1 confirmation par opération réseau (DISCOVER / TCP / UDP), pas par hôte
  - Proof: ✓ correctif `34a9149` — consentement DISCOVER dédié (`confirm_discovery`) avant création de session ; TCP et UDP conservent un batch unique pour tous les hôtes ; aucun prompt par hôte. Tests `test_scan_confirmations.py` : 3 prompts pour 1 hôte comme pour 3 hôtes, soit 1 DISCOVER + 1 TCP + 1 UDP ; 0 hôte = 1 prompt DISCOVER.
- [x] Valider : `--yes` court-circuite toutes les confirmations
  - Proof: ✓ `TestYes` : `run.prompts == []` et `auto_confirm=True` transmis à chaque module ; `tests/test_cli.py -k TestScan` 36 passed.

**Contre-revue Copilot (correctif DISCOVER) :** `CONFORME` — 2026-12-06, aucun constat.
**Verdict de validation T25 :** `PASS_WITH_RESERVATIONS` — 98 tests ciblés exécutés après correctif (44 `test_device_fingerprint.py`, 14 `test_scan_confirmations.py`, 36 `TestScan`, 3 cohérence, 1 `test_pipeline_integration.py`).
**Acceptation propriétaire :** 2026-12-06, conformément à l'autorisation conditionnelle de clôture.
**Réserves maintenues :** [MOCK] aucun trafic réseau réel ; Windows non validé ; validation limitée au HEAD/version vérifiée ; suite générale non exécutée.
**Note :** le commit initial `f87b140` reste inchangé ; le correctif DISCOVER est le commit `34a9149`.

---

## Tickets d'audit et compléments SMB — séquence V2.2 (DEC-02)

> Source : `docs/project-reference/roadmap-v2.2-final/docs-proposees/PLAN-tickets-global.md` (version 2.2 ; copie centralisée du paquet V2.2-final). **L'ordre V2.2 est approuvé (DEC-02, 2026-11-13). Le plan porte encore la mention documentaire PROPOSITION, mais son ordre est approuvé dans `docs/MASTER-REFERENCE.md`. La présence d'un ticket dans ce tableau ne vaut pas autorisation implicite d'implémentation. Les statuts individuels font foi. SMB-01 est intégré et poussé (`6274446`), acceptation propriétaire à confirmer ; SMB-02 est clôturé selon les preuves du propriétaire ; SMB-03/04/05 sont commités et poussés ; A1 est commité (`187f3f5`) et accepté avec deux réserves ; D5 est commité (`3d17dd7`) et accepté avec réserves explicites (Arena : PASS WITH RESERVATIONS). Les autres tickets restent soumis à leur autorisation respective.** Aucune case `[x]` n'est ajoutée pour un ticket de correction. Le ticket suivant est désigné à la validation de chaque ticket. Ordre : plan §5. Les documents historiques sont conservés dans `docs/project-reference/historical-references/` sans autorité actuelle.

> **Décisions non résolues (ne pas trancher dans ce suivi)** : DEC-04 (instruite de fait par la clôture D6-C3, entérinement formel non consigné), DEC-08, DEC-14, DEC-16, DEC-17 ; **DEC-05 : décisions propriétaires partiellement enregistrées** (refus des commandes creds sous root, absence de migration automatique, `NETLAB_HOME` hors V1, aucun changement de schéma/format/KDF/verrou) ; **questions opérationnelles encore ouvertes** (voir bloc DEC-05 ci-dessous).
>
> **Décisions instruites / clôturées par le propriétaire (réconciliation du 2026-12-26)** : DEC-07 (approuvée, Option A — statu quo, 2026-12-25, branche `sco-02/dec-07-closure-01`), DEC-09 (approuvée, 2026-12-25, branche `sco-01/dec-09-final-closure-01`), DEC-11 (approuvée, Option 1, 2026-12-25 ; implémentation intégrée à `a4-arena` par le merge `02591f1`, 2026-12-26 ; clôture documentaire sur la branche `a2-01/dec-11-final-closure-01`, non intégrée), DEC-12 (clôturée, 2026-12-24, branche `docs/dec-12-closure`) — détails dans `docs/MASTER-REFERENCE.md` §5bis et blocs DEC ci-dessous.
>
> **DEC-03 : approuvée par le propriétaire — Option A.** Libellés exacts : « Port N closed (2 observations complètes consécutives) » pour un `port_not_open` avec preuve valide ; « Port N not open (historique, preuve absente) » pour un historique sans preuve valide.
>
> **TCP-05 (v1)** : identifiant historique absorbé par **D5** (réalisé). La mention « D1 bloqué par DEC-03 et TCP-05 » appartient au tableau de comparaison v1/v2 du plan ; les dépendances courantes de D1 sont **D5 + DEC-03**, désormais satisfaites.

| Ticket | Anomalie | Priorité | Statut | Dépend de |
|---|---|---|---|---|
| SMB-01 | `smb_enum` : échec d'outil lu comme « aucun résultat » (code retour ignoré ; repli texte) | P1 | **Intégré et poussé : `6274446`** (V2 ; `cli.py`, `detect/smb_enum.py`, `tests/test_cli.py`, `tests/test_smb_enum.py` ; +542/−75) ; tests ciblés 189 passed (rapport d'origine) ; suite complète 2112 passed / 1 failed (échec commun d'environnement `test_installed_standalone_command_exact_session`) ; revue Kiro CONFORME (rapportée, non reproduite par Arena) ; avis Nova favorable sur la base des rapports transmis ; **acceptation propriétaire à confirmer** (aucune acceptation explicite retrouvée) | Étape 0 |
| SMB-02 | Vérification de compatibilité `enum4linux-ng` (version et options), intégrée à SMB-01 | P2 | **Clôturé** selon les preuves disponibles (voir bloc de clôture sous le tableau) | SMB-01 |
| SMB-03 | Reconnaissance SMBv1 dans le JSON `enum4linux-ng` : `smb_dialects: true` (marqueur d'imposition SMBv1) et dict de dialectes booléens (clés `SMB 1.0`, …) | P2 | **Accepté le 2026-11-14 ; commité `1641eec` et poussé** ; revue indépendante Antigravity CONFORME ; tests SMB 145 passed ; tests CLI 7 passed (SMB-related) | SMB-01 (intégré), SMB-02 |
| SMB-04 | Politique de mot de passe : `"None"` / `"none"` (zéro) et `"not set"` (non configuré) font perdre toute la politique (`_extract_password_policy`, `int("None")`) | P2 | **Accepté le 2026-11-15 ; commit distinct `ed646fc`, poussé** ; revue indépendante Antigravity CONFORME (2026-11-15) ; tests ciblés : 175 passed (SMB), 7 passed (CLI SMB) ; suite générale : 2 196 passed, 2 failed (échecs d'environnement préexistants) | SMB-01, SMB-02, SMB-03 |
| A1 | Fiabilisation des états TCP de Sentinel Monitor (ticket parent ; sous-tâches TCP-01 à TCP-03 ; TCP-04 en non-régression) | P1 | **Implémenté, commité `187f3f5` et poussé ; acceptation propriétaire avec deux réserves documentées** ; TCP-01 (`PortState`, `HostTcpObservation`, `_parse_host_tcp_states`) + TCP-02 (transitions state-aware, D-A1) + TCP-03 (25 nouveaux tests) + TCP-04 (non-régression 357 tests) ; corrections post-revue Antigravity appliquées (IP check, single scan, no silent fallback, P7 intra-group, P11 count) ; **audit Arena R1–R4 réalisé et couvert** (visibilité des hôtes différés, quota réseau, récupération atomique sans duplication, régression XML invalide intégrée) ; suites ciblées R1–R4 vertes ; `git diff --check` rc 0 ; réserves : test TTY intermittent (non bloquant) et identités de même CIDR (non corrigée) | — |
| CRED-01 | Coffre et bases sous `Path.home()` ≠ utilisateur réel (sudo) | P1 | **Implémenté et accepté par le propriétaire avec réserves explicites** ; audit Arena : **533 tests ciblés réussis** (`umask 022`) ; refus des trois commandes `creds` sous `euid 0`, résolution par `pwd.getpwuid(os.geteuid())`, validation du vault sans remplacement ; **aucune migration automatique ; aucun changement de schéma/KDF/format** ; **réserves non corrigées** : tests symlink dédiés à `validate_vault_location()`, interruption/création partielle, garde de `open_vault()` bas niveau, coexistence de deux résolveurs, `uid`/`euid` dans `_private`, suite complète du dépôt non exécutée | DEC-05 (partielle) |
| D5 | Preuve de fermeture dans `events.details` (D5-B) | P3 | **Implémenté, accepté avec réserves explicites (Arena : PASS WITH RESERVATIONS) ; commit `3d17dd7` (non poussé)** ; preuve `{observed, consecutive, scan, run}` sur fermeture `CLOSED` explicite uniquement, legacy et autres types sans preuve ; aucun schéma, aucune réécriture ; tests ciblés 150 passed + 47 présentation ; **réserves** : test whitelist non représentatif de la production, couverture partielle des lecteurs de `proof`, `consecutive: 2` codé en dur, sémantique `CLOSED` explicite à entériner ; lifecycle non imputable (flaky reproduit au HEAD de référence) | A1 |
| D1 | Présentation : distinction preuve / historique | P2 | **Accepté par le propriétaire le 2026-11-26 (audit Arena 5 : PASS) ; commit `163a73c` (`feat(sentinel): add D1 proof-aware port labels`, non poussé) ; DEC-03 Option A ; tests ciblés 145 passed, suite complète 2462 passed ; dépendances D5 + DEC-03 résolues ; TCP-05 historique absorbé par D5** | D5, DEC-03 |
| D6 | Politique des ports filtrés à l'apprentissage baseline (hors A1, indépendant) | P2 | **CLOSED — PASS (intégré à `a4-arena` le 2026-12-25, merge `1a63663060ecfa39107c3f8739a55fd87ed4ee7a`, acceptation propriétaire approuvée le 2026-12-25)** : option C3 initialement livrée sur la branche isolée `d6/c3-implementation-01` (implémentation `c035f20`, tête source `d514574`) puis intégrée à `a4-arena` par merge non-fast-forward sans conflit. Implémentation terminée : conservation des états TCP explicites dans `baseline.port_states` (migration additive), transitions `new_port` contextualisées ; C2 non implémenté ; type `new_port` et sévérité HIGH inchangés ; contrats NETLAB-SCAN-MODES préservés. Tests sur l'arbre intégré : `tests/test_c3_port_states.py` 36 passed ; suites ciblées baseline/manager/monitor/alerting/tcp/evidence 473 passed ; Scan Modes 429 passed ; VERIFY-01 128 passed ; SCO-03 39 passed. Rapports : `agent-exchange/d6/D6-C3-IMPLEMENTATION-01-REPORT.md`, `agent-exchange/d6/D6-C3-FINAL-CLOSURE-01-REPORT.md` et `agent-exchange/d6/D6-C3-FINAL-INTEGRATION-REPORT.md`. Base `b7add939ec5583292e8a87c4f56a82bb651ba794` ; détail ci-dessous | DEC-04 |
| TOOL-01 | `netlab doctor` ne vérifie que `--help` | P2 | **Intégré à `a4-arena` le 2026-12-22** (merge `a76d9e8`, source `tool-01/completion` `9f3e411` + candidate `29adbb7` ; correction R-1 `58db5e4`) — **TOOL-01 global non accepté** : L0 `43fea29`, L1 `095f023`, L2 `f0baff3`, L3 lots 1 `db3c25a`, 2 `98f6992`, 3 `22f6b7a` acceptés individuellement (2026-12-04/05/06), puis L3 lots 4-5 `528c95f`, L4 `449a635`, L5 `a3bf636`+`162173c`, L6 `23a772f`, L7 `9670041`, portabilité `79ef193`, docs `ee59325` intégrés avec les ratifications A/B/C acceptées par le propriétaire le 2026-12-22. Réserves maintenues après intégration : DTD lot 2 **NON PROUVÉ** ; C26/C28 `OWNER_DECISION_REQUIRED` ; D1/Windows `[LAB]`/`[DEFERRED]` ; écart B (pas de migration défensive `observation_json`) ; revue indépendante externe non réalisée ; aucun scan réseau réel. Rapports : `agent-exchange/tool-01/TOOL-01-COMPLETION-REPORT.md`, `agent-exchange/tool-01/TOOL-01-INTEGRATION-PREPARATION-REPORT.md`, `agent-exchange/integration/TOOL-01-FINAL-INTEGRATION-REPORT.md`. | SMB-02 |
| REP-01 | « 0 » du rapport = quota de notification 60 min | P2 | **Intégré à `a4-arena` le 2026-12-20** (merge `8ea9ffb`, source `c04ed50`) — verdict `PASS` ; **acceptation propriétaire non prononcée** ; DEC-16 reste non instruite ; **référence `agent-exchange/rep-01/REP-01-REPORT.md` absente de tous les refs et de l'historique — référence obsolète, rapport jamais publié** (constat 2027-01-02) | DEC-16 |
| OS-01 | Timeouts OS Nmap et messages | P2 | **Partiellement livré — validation propriétaire requise** : diagnostic `OS-01-MEASUREMENT-01` (`BLOCKED` pour la mesure réseau réelle ; perte des sorties partielles démontrée hors réseau, branche `os-01/measurement-01` @ `860494e`) ; mesure réelle `OS-01-REAL-VM-MEASUREMENT-02` sur une seule VM (`NOT REPRODUCED — 60s sufficient on tested VM`, 9,10 s, XML valide, `osmatch` 96, `os_detection_failures=0`, branche `os-01/real-vm-measurement-02` @ `f805554`) ; correctif ciblé `OS-01-TIMEOUT-HANDLING-01` (`PASS`, tests synthétiques `18 passed, 57 deselected` ciblés, branche `os-01/timeout-handling-01` @ `c700fba` + `30439f6`, **non fusionné**) ; **DEC-12 clôturée le 2026-12-24** (timeout OS Nmap fixe à 60 s ; ne pas porter à 120 s ; non configurable pour le moment — décision propriétaire enregistrée sur la branche `docs/dec-12-closure`, commit `6bd97d3`) ; OS-01 non accepté, aucune fusion | DEC-12 (clôturée) |
| SCO-01 | Libellé « CVSS » | P2 | **CLOSED — NOT REPRODUCED — DEC-09 APPROVED** (aucun correctif de code requis ; la distinction `cvss_score` (label `CVSS`, données CVE) / `risk_score` (label `Current risk`, clé JSON `current_risk_score`) est déjà correcte dans l'état actuel) ; décision propriétaire DEC-09 approuvée le 2026-12-25 (branche `sco-01/dec-09-final-closure-01` @ `32cc5b6`) ; rapports `agent-exchange/sco-01/SCO-01-CVSS-LABEL-VALIDATION-01-REPORT.md` et `SCO-01-DEC-09-FINAL-CLOSURE-01-REPORT.md` **présents uniquement sur cette branche, absents de `origin/a4-arena` et du candidat final** (constat 2027-01-02) | DEC-09 |
| SCO-02 | Port `info` CONFIRMÉ dans le score global | P2 | **CLOSED — OWNER DECISION : OPTION A** (statu quo maintenu, aucun correctif de code) ; décision propriétaire DEC-07 approuvée le 2026-12-25 (branche `sco-02/dec-07-closure-01` @ `89cd894`) ; diagnostic : les Findings `INFO + CONFIRMED + OPEN` restent inclus dans le global risk score (`core/risk_scorer.py::get_global_score()`, filtre OPEN + confidence ≥ 0.7) ; rapport `agent-exchange/sco-02/SCO-02-DEC-07-CLOSURE-01-REPORT.md` **présent uniquement sur cette branche, absent de `origin/a4-arena` et du candidat final** (constat 2027-01-02) | DEC-07 |
| A2-01 | Résolution d'identifiants incohérente | P2 | **CLOSED — PASS WITH RESERVATIONS** : décision propriétaire DEC-11 Option 1 approuvée le 2026-12-25 ; implémentation `9c8953b` (branches `a2-01/dec-11-implementation-01`), revue indépendante `7fab22a` (branche `a2-01/dec-11-review-01`), clôture documentaire `ec10707` (branche `a2-01/dec-11-final-closure-01`, **non intégrée**) ; **code intégré à `a4-arena` par le merge `02591f1` (2026-12-26)** ; réserve conservée : collision de préfixe `FD-XXXXXXXX` statistiquement improbable (erreur d'ambiguïté forçant l'UUID complet en cas de collision) ; rapport présent dans le dépôt : `agent-exchange/a2-01/A2-01-DEC-11-IMPLEMENTATION-01-REPORT.md` | DEC-11 |
| DOC-01 | HEAD déclaré obsolète, commits non consignés, CONFIDENCE-CLI | P2 | Étape 0 (hors séquence technique) ; **volet suivi réconcilié le 2026-11-21** ; volet `docs/MASTER-REFERENCE.md` non modifié par cette mission | DEC-02 (approuvée) |
| CRED-03 | Message de coffre incomplet | P3 | Proposition | — |
| SCO-03 | Ports 512–514 sans règle | P3 | **CLOSED — PASS WITH RESERVATIONS (intégré à `a4-arena` le 2026-12-25, commit d'intégration `3621e35c0df1b14eb726b5ee38207a30653508e5`)** : code corrigé `2134ed8c08caae2f28c1b202fd4fa5ff99b06ab1` (`sco-03/review-corrections-01` @ `a8a77da53d70ee7471ef721fd3594bc33b70caf2`) ; contre-vérification indépendante `PASS` (`sco-03/review-corrections-verification-02` @ `4f79adad5263c8d72f7e6cfc1380f8978773b499`) ; tests intégrés 39 + 357 = 396 passed ; réserve R-09 maintenue (`knowledge/ports.json` et `knowledge/ports_lookup.py` non connectés au pipeline de production) ; rapport : `agent-exchange/sco-03/SCO-03-FINAL-CLOSURE-REPORT.md` | DEC-08 |
| VERIFY-01 | Findings `sentinel.*` en PARTIAL « Unsupported module » | P3 | Décision | — |
| DOC-02 | Chemins et casse (`.cursor/rules/sentinelX.mdc`) | P3 | **ALREADY SATISFIED** selon le rapport de mission `DOC-02` (branche `doc-02/impl` @ `1741413`, **non intégrée à `a4-arena`**) ; les chemins et la casse attendus dans `.cursor/rules/sentinelX.mdc` sont déjà conformes à `a4-arena` ; aucune modification de code requise | — |
| A2-02 | Nom de commande « rescan findings » (documentation) | P3 | Proposition | — |
| SCAN-01 | Fiabilité des scans TCP/UDP et service/version detection — gestion des timeouts et résultats partiels | Haute / prioritaire (demande propriétaire) ; pas de niveau P1 attribué | **LIVRÉ — ACCEPTÉ PAR LE PROPRIÉTAIRE AVEC RÉSERVES (2026-12-17)** : Lots 1 (`98179fb`, `c7489e6`), 2 (`98132c2`) et 3 (`aaad4a6`, rapport `0171226`) sur `scan-01/lot3` ; contre-revue indépendante GLM-5.3 : `PASS WITH RESERVATIONS`, aucune anomalie CRITICAL ; rapports : `agent-exchange/scan-01/SCAN-01-LOT-3-IMPLEMENTATION-REPORT.md` et `agent-exchange/scan-01/SCAN-01-GLOBAL-INDEPENDENT-REVIEW-GLM53.md` ; **réserves maintenues** : C26/C28 non tranchées, gate UDP indisponible (couverture UDP non certifiée), divergence Monitor R2 (1 observation VERIFY vs 2 Monitor), R-3/B09 dépend de la KB locale, `fcntl` POSIX uniquement (Linux-first) ; tests : 839 annoncés par l'implémenteur, 74 réexécutés par GLM-5.3 (tous PASS) ; détail : §« SCAN-01 — Livraison Lots 1–3 et acceptation propriétaire » | A2-02 (position de séquence historique ; livraison autonome sur `scan-01/lot3`) |
| CLI-01 | Annulation confondue avec « aucun résultat » : après « SMB enumeration cancelled », la CLI affiche « No SMB findings » (`run_smb_enum` retourne `[]` dans les deux cas) | P3 | **Intégré à `a4-arena` le 2026-12-20** (merge `5f21969`, source `38fa60d`) — **PASS WITH RESERVATIONS** ; contrat retenu : **option B** (confirmation déplacée hors `run_smb_enum`, confirmation unique SMB côté CLI) ; réserves R1/R2 conservées (session créée avant le prompt puis fermée `cancelled` ; nom de test trompeur) ; **référence `agent-exchange/cli-01/CLI-01-REPORT.md` absente de tous les refs et de l'historique — référence obsolète ; seul `CLI-01-CANCELLATION-DIAGNOSTIC-01-REPORT.md` existe sur la branche `cli-01/cancellation-diagnostic-01` @ `5a7516b`** (constat 2027-01-02) ; **acceptation propriétaire non prononcée** | SMB-01 (intégré `6274446`) ; décision de contrat |
| CRED-02 | `--service ssh` sans candidat SSH | — | **Conforme à T22, sans ticket** | — |
| NET-01 | Réseau `192.168.57.0/24` | — | **Non reproduite, sans ticket de code** | — |
| SMB-05 | Alignement JSON enum4linux-ng 1.3.10, persistance et restitution SMB standalone (C1-C5, D-SMB-01, D-SMB-02, scoring, tests) | P2 | **Accepté le 2026-11-15 ; commité `ac2d6bd` et poussé** : tests SMB 203 passed, CLI 108 passed, scoring 9 passed, `git diff --check` conforme ; test terrain propriétaire sur Metasploitable2 (35 utilisateurs, 10 résultats, 3 Security Findings scorés 45/70/70, session SQLite persistante) | SMB-01, SMB-02, SMB-03, SMB-04 |

**Précisions SMB-03 / SMB-04 / SMB-05 / D6** : SMB-03 accepté le 2026-11-14, commité `1641eec` et poussé. SMB-04 accepté le 2026-11-15, commité `ed646fc` et poussé. SMB-05 (alignement JSON + persistance + restitution) accepté le 2026-11-15, commité `ac2d6bd` et poussé — voir section SMB-05 ci-dessous. D6 reste indépendant et hors de cette séquence.

**D6 — Implémentation C3 (D6-C3-IMPLEMENTATION-01, 2026-12-24)** : option C3 livrée sur la branche isolée `d6/c3-implementation-01`, créée depuis `origin/a4-arena` `b7add939ec5583292e8a87c4f56a82bb651ba794`. Ajout additif de la colonne `baseline.port_states TEXT NOT NULL DEFAULT '{}'` (migration `PRAGMA table_info` + `ALTER TABLE ADD COLUMN`, répétable). Les états Nmap explicitement attribués à un port sont conservés (`open`, `closed`, `filtered`, `uncertain`, avec l'état brut Nmap éventuel) ; les compteurs `<extraports>` agrégés n'attribuent aucun port. Les `new_port` depuis `filtered`, `uncertain` ou `closed` gardent le type `new_port` et la sévérité HIGH, avec `previous_state`/`current_state` et une preuve contextuelle ; le comportement des ports jamais observés, `OPEN→CLOSED`/`FILTERED` et C2 reste inchangé. Rapport : `agent-exchange/d6/D6-C3-IMPLEMENTATION-01-REPORT.md`. Tests : `tests/test_c3_port_states.py` 36 passed ; suites ciblées baseline/manager/monitor/alerting/tcp_scan/evidence : voir rapport. Aucune fusion vers `a4-arena` ni `main`.

**D6 — Clôture documentaire (D6-C3-FINAL-CLOSURE-01, 2026-12-25)** : statut **CLOSED — PASS**. Acceptation propriétaire approuvée le 2026-12-25. Implémentation terminée ; tests : 36 nouveaux tests et 452 tests ciblés réussis (voir rapport d'implémentation). Réserves techniques conservées : absence de scan Nmap réel, absence d'exécution de la suite complète, migration progressive des anciens baselines. Rapport de clôture : `agent-exchange/d6/D6-C3-FINAL-CLOSURE-01-REPORT.md`. Aucun changement de code, aucun nouveau test, aucune fusion vers `a4-arena` ni `main`.

**DEC-12 — Délai OS Nmap (décision propriétaire 2026-12-24, clôturée)**

- **Décision :** timeout de l'identification OS Nmap **fixe à 60 secondes** pour SentinelX V1 ; ne pas porter à 120 secondes ; ne pas rendre le délai configurable pour le moment. Statut : **`CLOSED` — décision propriétaire enregistrée** (`docs/MASTER-REFERENCE.md` §5bis).
- **Justification :** mesure réelle sur `VM-LAB-A` — identification OS terminée en **9,10 s**, timeout de 60 s non atteint, XML valide, OS identifié (`Microsoft Windows Server 2022`, précision 96, `os_detection_failures=0`). **Limite :** une seule VM testée ; le résultat ne se généralise pas à tous les réseaux.
- **Sorties partielles :** traitées séparément par les tests synthétiques et le correctif ciblé OS-01 (`os-01/timeout-handling-01`, commits `c700fba` + `30439f6`, **non fusionnés**) ; aucun XML tronqué n'est promu en empreinte ; timeout de 60 s inchangé.
- **Condition de réouverture :** disponibilité d'un autre réseau de test autorisé et mesure réelle démontrant qu'un timeout de 60 s est insuffisant ou régulièrement atteint.
- **Rapports (présents uniquement sur leurs branches respectives, absents de `origin/a4-arena` et du candidat final — vérifié le 2027-01-02) :** `agent-exchange/os-01/OS-01-MEASUREMENT-01-REPORT.md` (`os-01/measurement-01` @ `860494e`) ; `agent-exchange/os-01/OS-01-REAL-VM-MEASUREMENT-02-REPORT.md` (`os-01/real-vm-measurement-02` @ `f805554`) ; `agent-exchange/os-01/OS-01-TIMEOUT-HANDLING-01-REPORT.md` (`os-01/timeout-handling-01` @ `30439f6`).
- **OS-01 :** reste partiellement livré ; les branches OS-01 ne sont pas fusionnées ; la clôture de DEC-12 ne vaut pas acceptation d'OS-01.

**D6 — Intégration finale (D6-C3-INTEGRATION-AND-FINAL-CLOSURE-01, 2026-12-25)** : D6-C3 est **intégré à `a4-arena`** par le merge non-fast-forward `1a63663060ecfa39107c3f8739a55fd87ed4ee7a` (parents `f3a2966e1b626a0e581de74ccffb4e4de15f1fe4` et `d5145745b389d455eba9e6a9f16db628da75b536`). Les deux commits source postérieurs à la tête du rapport de clôture (`60c5e3d`, `d514574`) sont documentaires (rapport de clôture, entrée de suivi D6, handoffs SXAG) et conservés. `detect/tcp_scan.py` et `docs/IMPLEMENTATION-TRACKING.md` étaient modifiés des deux côtés et fusionnés automatiquement sans conflit ; les contrats NETLAB-SCAN-MODES (`PROFILE_FLAGS` sans `-sV`, `SERVICE_DETECTION_FLAGS`, `--services`/`--os`, `run_service_detection_pass()`, `run_os_detection()` avec timeout 60 s) et C3 (colonne `baseline.port_states`, migration additive, parsing XML explicite, `new_port` contextualisé) coexistent. Validation sur l'arbre intégré : `tests/test_c3_port_states.py` 36 passed ; suites ciblées C3 473 passed ; Scan Modes 429 passed ; VERIFY-01 128 passed ; SCO-03 39 passed ; SMB/doctor 213 passed ; SCAN-SUDO/confirmations 52 passed ; `git diff --check` propre. Rapport final d'intégration : `agent-exchange/d6/D6-C3-FINAL-INTEGRATION-REPORT.md`. `main` inchangée ; branche source et `feature/scan-modes-01` inchangées.

**Résultats suite générale SMB-04 V2 (2026-11-15)** :
- Commande : `HOME=$TESTHOME SENTINEL_TEST_EXECUTABLE=.../venv/bin/sentinel bash -c "umask 022 && venv/bin/python -m pytest --tb=short -q"`
- Résultat : **2 196 passed, 2 failed** en 3 140,69 s (0:52:20)
- Échec 1 : `tests/test_cli_coherence.py::test_real_cli_subprocess_reports_discover_failure` — `subprocess.TimeoutExpired` après 30 s ; sous-processus CLI qui ne termine pas dans le délai sur cette machine. Échec d'environnement (charge CPU, vitesse) ; test présent à `9034f01` ; non touché par SMB-04 V2. Reproductibilité sur base antérieure non prouvée dans cette session.
- Échec 2 : `tests/test_sentinel_consultation.py::test_installed_standalone_command_exact_session` — entrée `sentinel` non installée (`shutil.which('sentinel')` = None) ; assertion explicite du test. Échec d'environnement connu ; non touché par SMB-04 V2. Présent dans les runs précédents (Arena : « échec commun »).
- Aucun nouvel échec introduit par SMB-04 V2.
- HEAD, `git status` et SHA-256 des fichiers SMB inchangés après l'exécution.

**Clôture SMB-02 (2026-11-13)** : vérification de compatibilité réalisée par le propriétaire sur cible autorisée (Metasploitable 2, `192.168.57.3`) avec `enum4linux-ng` **1.3.10** (tag `f34e7bb`) : `-A -oJ` accepté, JSON généré et valide, énumération complète. Version et options consignées (critère 1 de SMB-01).
- Proof: ✓ rapport du propriétaire (2026-11-13) ; **non reproduit par Arena** ; sortie JSON complète non archivée dans le workspace.
- Constats de la même sortie, transférés à SMB-03 (`"smb_dialects": true`) et SMB-04 (`"None"`, `"none"`, `"not set"`).

**SMB-01 — intégration** : intégré et poussé (`6274446`), acceptation propriétaire non retrouvée ; statut « acceptation à confirmer ». Le conflit potentiel avec CONFIDENCE-CLI (`cli.py`, `tests/test_cli.py`) est résolu : `85870ac` est antérieur à l'intégration.

**Spécification A1** : `docs/SENTINEL-TCP-STATES.md` (canonique, commité `187f3f5`) ; copie de travail du paquet V2.2 dans `docs/project-reference/roadmap-v2.2-final/docs-proposees/`.

**État de SMB Enumeration** : **non déclarée terminée**. SMB-01 (acceptation propriétaire non consignée — statut « acceptation à confirmer »), SMB-02 clôturé, SMB-03/04/05 acceptés et poussés ; **CLI-01 intégrée à `a4-arena` le 2026-12-20 (merge `5f21969`, PASS WITH RESERVATIONS, acceptation propriétaire non prononcée)** ; **TOOL-01 intégré à `a4-arena` le 2026-12-22 (merge `a76d9e8`), sous réserves ; TOOL-01 global non accepté**.

### SCAN-01 — Livraison Lots 1–3 et acceptation propriétaire

**Statut : `OWNER ACCEPTED WITH RESERVATIONS` (2026-12-17).** L'implémentation
globale est acceptée par le propriétaire après contre-revue indépendante
GLM-5.3 (`PASS WITH RESERVATIONS`, aucune anomalie CRITICAL). Les réserves
ci-dessous sont **maintenues et assumées** : elles ne sont pas des défauts
corrigés et ne sont pas closes artificiellement.

| Lot | Commits | Contenu livré |
|---|---|---|
| Lot 1 | `98179fb`, `c7489e6` | D-5 : validation des cibles et durcissement des frontières de scan ; D-9 : codes de sortie stricts optionnels |
| Lot 2 | `98132c2` | Certification TCP (`certify_tcp_run`), `ScanPhaseResult`, `scan_run_details` append-only, preuves de phase, états UDP explicites avec gate non certifié |
| Lot 3 | `aaad4a6` ; rapport `0171226` | D-2 : fermeture VERIFY prudente ; D-6 : identité stable et réactualisation CVE ; D-13 : verrou interprocessus `fcntl.flock` |

**Comportement fonctionnel livré :**

- **Couverture TCP/UDP** : seule une exécution TCP `COMPLETE` certifiée par
  `certify_tcp_run` peut fonder une conclusion négative. UDP reste non certifié
  (`coverage_certified=False`, gate indisponible) ; le message exact
  `UDP scan finished — SCAN-01 gate unavailable; coverage not certified.` est
  conservé. Aucune couverture UDP n'est revendiquée.
- **Fermeture prudente des Findings** : un Finding de port ne devient `VERIFIED`
  que sur run TCP `COMPLETE`, état `CLOSED` explicite, attribution `ATTRIBUTED`,
  origine `EXPLICIT_PORT_ELEMENT` et port dans le scope certifié. Une absence
  non prouvée conserve le Finding `OPEN` et produit `PARTIAL` ; un Finding UDP
  ne se ferme jamais. Les règles de misconfiguration exigent que tous les ports
  de leur scope soient explicitement `OPEN` ou `CLOSED` sur un run certifié.
- **Actualisation CVE et évaluations** : l'identité d'un Finding de port est
  `(session, module, IP, port)` ; le service et la version sont des observations
  mutables. Une observation fraîche met à jour le même Finding, puis recalcule
  CVE, sévérité, CVSS et explication depuis la base de connaissances locale
  avant `score_findings()`, sans créer de doublon.
- **Persistance des preuves** : `scan_run_details` est append-only
  (`INSERT OR IGNORE`, aucune mise à jour ni suppression) et porte `run_ref`,
  argv expurgé, complétude, défauts et horodatages. La preuve fraîche reste en
  tête de `Evidence.raw` ; l'observation précédente est conservée dans un bloc
  délimité `[SCAN-01 VERIFY previous observation]`, les plus anciennes restant
  accessibles via `scan_run_details`.
- **Verrouillage interprocessus** : `fcntl.flock(LOCK_EX | LOCK_NB)` protège une
  session ; un verrou déjà détenu produit `SESSION_BUSY` (`SessionBusyError`).
  Le fichier `.lock` n'est jamais supprimé, le descripteur est fermé sur tous
  les chemins de libération, et un `SIGKILL` laisse le noyau libérer le verrou.
  Aucun PID ni heartbeat. `fcntl` étant POSIX, les autres plateformes reçoivent
  une `RuntimeError` explicite ; les sessions doivent rester sur un système de
  fichiers local (pas NFS/FUSE).
- **Codes de sortie** : par défaut, seul un pipeline `FAILED` renvoie 1 ; les
  autres cas renvoient 0. L'option `--strict-exit` de `scan` ajoute 2 pour une
  découverte vide et 3 pour un pipeline partiel.

**Tests.** L'implémenteur annonce **839 tests passés, aucun échec** sur les
suites documentées. La contre-revue GLM-5.3 a **réexécuté 74 tests**, tous PASS :
`test_verify.py` 28, `test_verify_lot3.py` 29, `test_session_lock.py` 17. Le
chiffre de 839 n'a pas été rejoué intégralement par GLM ; il reste **annoncé par
l'implémenteur**, tandis que les 74 tests réexécutés constituent la vérification
indépendante bornée.

**Réserves maintenues :**

- C26/C28 : décisions propriétaire non tranchées (réévalué le 2027-01-02 :
  aucune décision propriétaire consignée, statut `OWNER_DECISION_REQUIRED`
  maintenu) ; `assess_verify_closure()` n'est pas branché et
  `status_effect=NONE` est conservé.
- Gate UDP indisponible : couverture UDP non certifiée, aucune fermeture UDP.
- Divergence Monitor R2 : VERIFY accepte une observation certifiée, Monitor en
  exige deux consécutives ; alignement futur documenté, non implémenté ici.
- R-3/B09 : le recalcul CVE dépend de la base de connaissances locale ; une KB
  incomplète peut sous-estimer une vulnérabilité.
- `fcntl` : POSIX uniquement, accepté pour le périmètre Linux-first.

**Références :** `agent-exchange/scan-01/SCAN-01-LOT-3-IMPLEMENTATION-REPORT.md`
(statut `PASS` du lot 3) et
`agent-exchange/scan-01/SCAN-01-GLOBAL-INDEPENDENT-REVIEW-GLM53.md` (contre-revue
GLM-5.3, conservée telle que livrée ; son en-tête `IN_PROGRESS` est d'origine,
son verdict §14 est `PASS WITH RESERVATIONS`).

### DEC-05 — Exécution privilégiée des commandes credentials (décision propriétaire 2026-11-21)

- **Refus des trois commandes `creds` sous root** : `creds_check`, `creds list` et `creds show` sont refusés lorsque `os.geteuid() == 0` (sudo ou root direct), avant tout accès/création du vault, toute session de credential testing, toute transmission de credential, tout accès réseau et toute écriture persistante.
- **Migration automatique** : interdite. Aucun déplacement, fusion, écrasement, suppression ou création silencieuse de coffre.
- **`NETLAB_HOME`** : hors périmètre V1.
- **Schéma / format du vault / KDF / verrou** : aucun changement autorisé.
- **Questions encore ouvertes** : validation `SUDO_USER`/`SUDO_UID` ; détection d'un ancien `/root/.netlab` sans second vault ; comportement des autres commandes sous sudo ; propriété/permissions des fichiers créés par des commandes privilégiées ; périmètre exact de `core/user_paths.py` ; procédure manuelle de récupération ; compatibilité Windows/Administrator.
- **Statut** : DEC-05 **partiellement tranchée**, non entièrement clôturée. **CRED-01 est implémenté et accepté par le propriétaire avec réserves explicites** (audit Arena : 533 tests ciblés réussis, `umask 022` ; réserves non corrigées listées dans la ligne CRED-01). Aucune migration automatique ; aucun changement de schéma, KDF ou format du vault.

---

---

### SMB-05 — Alignement JSON enum4linux-ng 1.3.10, persistance et restitution SMB standalone

**Objectif :** corriger les décalages entre la sortie JSON réelle d'enum4linux-ng 1.3.10 et les parseurs SentinelX ; activer la persistance SQLite de `smb_enum_cmd` ; améliorer la restitution CLI et le scoring.
**Branche :** `a4-arena` | **Commit :** `ac2d6bd` | **Base :** `ed646fc` (SMB-04 V2)
**Fichiers :** `detect/smb_enum.py`, `tests/test_smb_enum.py`, `cli.py`, `tests/test_cli.py`
**Statut :** `[x]` **Accepté et commité le 2026-11-15**

#### Corrections de parsing (C1–C5)

- [x] C1 — `_extract_anonymous_session()` : reconnaît `sessions.null` (enum4linux-ng 1.3.10)
  - Proof: ✓ `test_sessions_null_true_recognized`, `test_sessions_null_false_recognized`
- [x] C2/C3 — `_extract_password_policy()` : alias `policy` + sous-sections `domain_password_information` / `domain_lockout_information`
  - Proof: ✓ `test_policy_nested_structure_produces_finding`
- [x] C4 — `_extract_share_accessible()` : interprète `access.mapping: ok/denied` ; jamais de déduction WRITE
  - Proof: ✓ `test_access_mapping_ok_is_accessible`, `test_mapping_ok_never_means_write`
- [x] C5 — `_extract_users()` : extrait `username` depuis les dicts RID-indexés
  - Proof: ✓ `test_users_rid_dict_extracts_usernames`

#### Classification ADMIN$ (D-SMB-02)

- [x] `_classify_share(name, accessible)` : MEDIUM seulement si `accessible=True` ; INFO sinon
  - Proof: ✓ `test_admin_accessible_is_medium`, `test_admin_denied_is_info`, `test_admin_unknown_access_is_info`

#### Persistance et restitution standalone (D-SMB-01)

- [x] `smb_enum_cmd` : session SQLite réelle (`session-xxx`), `save_findings`, `close_session`
  - Proof: ✓ `test_smb_enum_persists_scored_findings`, `save.assert_called_once()`
- [x] `_render_smb_results()` : panel inventaire, Security Findings, session ID coloré, commande `findings show` copiable
  - Proof: ✓ `test_success_with_results_renders_findings_once`

#### Scoring corrigé (P1)

- [x] `findings = score_findings(findings)` — valeur de retour utilisée pour `save_findings` et `_render_smb_results`
  - Proof: ✓ `TestSmbEnumScoring` : 3 tests ; `risk_score` non None sur findings éligibles

#### Formatage des preuves

- [x] `_format_evidence_raw()` : JSON pretty-print jusqu'à 2 000 chars, texte brut jusqu'à 500 chars
  - Proof: ✓ `TestFormatEvidenceRaw` : 6 tests dans `test_cli.py`

#### Tests

- [x] `TestSMBFinalisationParsing` (15 tests), `TestMetasploitable2Fixture` (11 tests), `TestSmbEnumScoring` (3), `TestFormatEvidenceRaw` (6), `test_smb_enum_persists_scored_findings`
  - Proof: ✓ 203 passed (`test_smb_enum.py`), 108 passed (`test_cli.py`) — Antigravity
- [x] Doublons de classes et fixtures supprimés ; `test_tmp_writable_anonymous_is_high` conservé
  - Proof: ✓ `git diff --check` rc 0

**Test terrain (propriétaire, Metasploitable2 `192.168.57.3`, 2026-11-15) :**
- 35 utilisateurs récupérés sous leurs vrais noms
- Password policy : `min_len=5`, `lockout=0`
- 10 résultats : 3 Security Findings (scores 45, 70, 70) et 7 Inventory Observations
- Session SQLite persistante et consultable via `findings show`

**Suite générale (2026-11-15, dernière mesure connue) :** 2 196 passed, 2 failed (deux échecs d'environnement préexistants, non liés à SMB-05).

---

### CLI-UX-01 — Identité SentinelX et cohérence de la restitution CLI

**Objectif :** harmoniser l'expérience CLI de l'ensemble de SentinelX — l'utilisateur interagit avec SentinelX, pas avec Nmap, enum4linux-ng ou les autres outils internes.
**Statut :** `[x]` Terminé — **INTÉGRÉ — PASS WITH RECORDED ENVIRONMENT RESERVATION** (2026-12-24)
**Source :** `cli-ux-01/closure-corrections` @ `638fad11b3fcdaa08572e91d98d618d2689209f8` (implémentation `2e167b3159e4e9228f6cf15a5a384bbe520b8bf6`, corrections R1–R4 `94a1cb4914db2e45a3fd221230239e85db60625b`)
**Intégration :** merge `--no-ff` `b30a4d73a461ee0533faa242976a0a698a3b04da` dans `a4-arena` (base `d9509ab83c22835de479ebefd37c9ebaa9981fd5`)
**Rapport :** `agent-exchange/cli-ux-01/CLI-UX-01-IMPLEMENTATION-REPORT.md`
**Priorité :** non attribuée — à décider par le propriétaire.
**Dépendances :** aucune dépendance technique bloquante identifiée ; l'axe B suppose que les modules modifiés sont stables.

#### Clôture et intégration (2026-12-24)

- [x] Intégration de `cli-ux-01/closure-corrections` (source unique) via merge `--no-ff` `b30a4d7`; `cli-ux-01/implementation-approved` n'a pas été fusionné séparément.
  - Proof: ✓ merge `b30a4d7` (parents `0dcd1cf` et `638fad1`); `git diff --check` clean.
- [x] Préservation de l'implémentation T23-B et des documents de plan CLI-UX-01.
  - Proof: ✓ `sentinel/alerting.py` et `sentinel/notifications.py` inchangés par le merge; les documents de plan et de plan-integration sont toujours présents sur `a4-arena`.
- [x] Tests post-intégration.
  - Proof: ✓ suite CLI-UX-01 `751 passed, 2 failed` (les 2 échecs sont les échecs connus de rendu Rich de progression, préexistant sur `9cfae14` et non causés par ce ticket); `test_cli_coherence.py` `59 passed`; `test_scan_adapters.py` `35 passed`.
- [x] Mise à jour des rapports de livraison.
  - Proof: ✓ section d'intégration ajoutée dans `CLI-UX-01-IMPLEMENTATION-REPORT.md`.
- [x] Final a4-arena integration.
  - Proof: ✓ remote `a4-arena` `49d20c6f36f5140767bba45325738c15344c47fe` includes this closure (`788c5bc023ce9e15d34a90a331f9a66920355300`) and preserves concurrent SXAG commits unmodified (not authored or altered by this session).

**Réserves enregistrées :**
- Les deux échecs de rendu Rich de progression (`test_pass_one_progress_label_is_operational`, `test_pass_two_progress_label_is_operational`) restent une réserve d'environnement; ils sont préexistantes, non corrigées et non masquées.
- R1–R4 (corrections de clôture) restent corrigées et ne sont pas rouvertes.
- La suite complète de 106 fichiers n'a pas été exécutée; aucun scan réseau réel; Windows non validé en laboratoire.

#### Périmètre transversal

Deux axes indépendants mais liés :

**Axe A — Présentation des résultats**

Comportement actuel observé : `smb_enum` produit 3 Security Findings et 7 Inventory Observations, mais la distinction n'est pas suffisamment explicite pour l'utilisateur. Les Findings INFO peuvent provenir de modules SMB (observations légitimes) ou de `device_fingerprint` (inventaire) — ils ne sont pas tous équivalents.

Comportement attendu :
- Séparer visuellement `Security Findings` et `Inventory Observations` dans toutes les commandes standalone.
- Afficher les décomptes réels de chaque catégorie, calculés dynamiquement (jamais codés en dur).
- Rendre chaque résultat consultable par son ID.
- Expliquer clairement Severity, Confidence, Finding State et Score dans `findings show`.
- Ne pas assimiler automatiquement tous les Findings INFO aux observations d'inventaire sans vérifier `finding.module` et `finding.category`.

Contrats à respecter : T21 (groupement par machine), `Finding.module`, `_is_inventory_observation()` de `cli.py`.

**Axe B — Identité produit**

Comportement actuel observé (exemples) :
- `detect/smb_enum.py` l.148 : `"[cyan]Starting enum4linux-ng on {target_ip}...[/cyan]"`
- `detect/smb_enum.py` l.133 : `"[yellow]No output from enum4linux-ng..."` (ancien texte pré-SMB-01, peut subsister dans d'autres messages)
- `recon/device_fingerprint.py` : messages Nmap exposés à l'utilisateur (à vérifier)
- `detect/tcp_scan.py` : messages de progression potentiellement liés à Nmap

Comportement attendu :
- Messages utilisateur formulés du point de vue SentinelX : `"Analyse SMB en cours sur {target}..."` au lieu de `"Starting enum4linux-ng on {target}..."`
- Même principe pour Nmap, enum4linux-ng, et tout outil externe.
- **Conserver impérativement** dans `evidence.command` la commande réelle exécutée.
- **Conserver** le nom de l'outil dans les messages de diagnostic et d'erreur technique (ex. `"enum4linux-ng not found (run 'netlab doctor')"` reste pertinent).
- **Conserver** les messages de débogage et les sorties de `netlab doctor`.

#### Fichiers et fonctions probablement concernés

| Fichier | Élément | Nature |
|---|---|---|
| `detect/smb_enum.py` | `display(f"[cyan]Starting enum4linux-ng on...")` l.~148 | Axe B |
| `detect/smb_enum.py` | `_report_failure()` — messages d'échec | Axe B (distinction user/debug) |
| `cli.py` | `_render_smb_results()` — décomptes Security / Inventory | Axe A |
| `cli.py` | `_render_grouped_findings()`, `_render_security_block()` | Axe A |
| `cli.py` | `_render_finding_detail()` — libellés Severity/Confidence/Score | Axe A |
| `recon/device_fingerprint.py` | Messages utilisateur Nmap | Axe B (à vérifier) |
| `detect/tcp_scan.py` | Messages de progression | Axe B (à vérifier) |

#### Critères d'acceptation

| # | Critère |
|---|---|
| CA-1 | `smb_enum` affiche `Security Findings (N)` et `Inventory Observations (M)` avec N et M calculés |
| CA-2 | `findings show <ID>` affiche Severity / Confidence / Score avec libellés explicatifs |
| CA-3 | Aucun message utilisateur ne contient `enum4linux-ng`, `nmap`, ou un nom d'outil interne — sauf dans les erreurs de diagnostic, `evidence.command`, et `netlab doctor` |
| CA-4 | `evidence.command` conserve la commande réelle exécutée |
| CA-5 | Les tests unitaires mockent `display()` et vérifient l'absence du nom d'outil dans les messages utilisateur normaux |
| CA-6 | Aucune régression T21 (groupement par machine) ni `_render_grouped_findings` |
| CA-7 | `_is_inventory_observation()` reste le seul point de classification inventaire |

#### Tests nécessaires

- Mocks de `display()` vérifiant que les messages nominaux ne contiennent pas de noms d'outils.
- Tests de décompte dynamique Security vs Inventory.
- Tests de non-régression `_render_grouped_findings`, T21, `findings show`.

#### Risques de régression

- **Moyen** : changer les messages de `display()` peut casser des tests qui assertent leur contenu exact (ex. `TestSmbEnumCliOutcomes` vérifie `"FAILED"`, pas le nom de l'outil — risque limité).
- **Faible** : les décomptes dynamiques ne modifient pas la logique de Finding.
- **Nul** : `evidence.command` n'est pas touché par cet axe.

---

---

### SENTINEL-LIST-01 — Accès aux Findings Sentinel masqués par le quota

**Objectif :** permettre à l'utilisateur de retrouver et de consulter les Findings Sentinel dont la notification a été masquée par le quota de 3 notifications/60 min, sans connaître préalablement leur UUID.
**Branche :** `a4-arena` | **Base :** HEAD courant | **Statut :** `[x]` **Commité `187f3f5` et poussé ; corrections R1–R4 appliquées ; acceptation propriétaire avec réserves de sécurité documentées**
**Fichiers :** `cli.py`, `core/database.py`, `sentinel/alerting.py`, `tests/test_sentinel_findings_list.py`

**Contexte :** `save_finding()` persiste le Finding dans la session SQLite ; `sentinel_save_event()` enregistre l'événement dans la DB Sentinel avec `notification.state = "masked"`. Aucune commande CLI ne permettait de lister ces Findings sans leur UUID complet.

**Implémentation réelle :**
- Commande `netlab sentinel findings list -s SESSION_ID` (également `sentinel findings list -s SESSION_ID` en exécutable autonome).
- Résolution automatique session → réseau : `sentinel_find_network_for_session()` lit `sentinel_control.run_session_id` dans les DB Sentinel existantes via une connexion SQLite en lecture seule.
- Trois groupes : `confirmed` (notifications émises), `masked` (masquées par le quota), `indeterminate` (relation non prouvable).
- Corrélation Finding/événement explicite : `sentinel_link_finding()` écrit `finding_id` dans `events.details` juste après `save_finding()`. Aucune correspondance par `(ip, event_type)` n'est utilisée.
- Les anciens événements sans `finding_id` restent `indeterminate` : aucune association n'est supposée.
- Ordre chronologique croissant (`created_at`) à l'intérieur de chaque groupe.
- Affichage : ID court stable et UUID complet. En terminal étroit (< 100 colonnes), présentation verticale par Finding pour que les deux identifiants restent complets ; au-delà, tableau habituel.
- Intégrité : `findings list` utilise la même barrière read-only que `findings show` (une seule ligne de session correspondante, profil `sentinel`, uniquement des Findings `sentinel.*`, aucun `scan_outcomes`). Une session inconnue est refusée avant toute ouverture SQLite. Une session mixte ou de profil invalide est détectée après ouverture d'une connexion SQLite en lecture seule.
- Lecture seule : le contenu principal de la base n'est pas modifié par le chemin d'accès en lecture seule. SQLite peut toutefois créer des fichiers de coordination `-wal` et `-shm` à l'ouverture d'une base WAL, même avec `mode=ro`. Les contrôles de session mixte ou invalide, effectués après ouverture, ne garantissent donc pas l'absence de ces fichiers sidecar.
- La commande `sentinel findings show <UUID> --session <id>` existante est conservée pour la consultation détaillée.
- Aucun changement de schéma SQLite, aucune migration, aucune modification des contrats quota/déduplication/persistance.

**Couverture de régression exécutée :**
- `tests/test_sentinel_findings_list.py` : 20 passed (10 tests existants préservés + R2 création de DB, R3 acceptation/refus list↔show, liaison réelle `finding_id` + résolution session→réseau, R4 largeurs 40/50/120 et trois groupes).
- `SENTINEL_TEST_EXECUTABLE=venv/bin/sentinel tests/test_sentinel_consultation.py` : 31 passed.
- `tests/test_database.py tests/test_database_paths.py` : 47 passed.
- `tests/test_sentinel_alerting.py tests/test_sentinel_notifications.py` : 56 passed.
- `tests/test_sentinel_manager.py` : 51 passed.
- `git diff --check` : rc 0.

**Limites connues :** la résolution session → réseau retient le premier `network_id` correspondant si un même `run_session_id` apparaît dans plusieurs DB ; le lien `finding_id` est non bloquant (un échec d'écriture laisse le Finding en `indeterminate`). Aucune pagination ni reprise rétroactive des anciens événements n'est implémentée (hors périmètre).

**Limites de sécurité des chemins (acceptées et différées par le propriétaire) :**
- Le lien symbolique final du fichier de session est rejeté.
- Les liens symboliques des répertoires parents ne sont pas rejetés actuellement.
- Une exposition structurelle TOCTOU existe entre la validation du chemin et l'ouverture SQLite.
- La détection des hardlinks n'est pas implémentée.

Ces limitations de durcissement des chemins sont consciemment différées ; aucun changement de schéma ni durcissement supplémentaire n'est inclus dans ce ticket.

---

### SENTINEL-MONITOR — Corrections R1–R4 (audit Arena)

**Objectif :** corriger les quatre défauts identifiés par l'audit indépendant sur la baseline partielle, la visibilité des hôtes différés, le quota réseau et la régression XML invalide.
**Branche :** `a4-arena` | **Base :** `519d618a1bffc8a3f65a4de3601ba17894f6d232` | **Statut :** `[x]` **Corrigé, commité `187f3f5` et poussé ; acceptation propriétaire avec deux réserves documentées**
**Fichiers :** `core/database.py`, `sentinel/alerting.py`, `sentinel/baseline.py`, `sentinel/monitor.py`, `sentinel/monitor_view.py`, `sentinel/notifications.py`, `sentinel/sentinel_manager.py`, `tests/test_sentinel_manager.py`, `tests/test_sentinel_presentation.py`, `docs/SENTINEL-TCP-STATES.md`, `docs/IMPLEMENTATION-TRACKING.md`.

**R1 — visibilité des hôtes différés.**
- `status()` expose `initialized_hosts`, `deferred_hosts`, `absent_hosts`, `known_hosts`, `active_hosts` et `host_inventory`.
- Les hôtes différés apparaissent avec l'état `UNKNOWN / DEGRADED` ; ils comptent dans `known_hosts`, jamais dans `active_hosts`.
- Les anciens hôtes conservés seulement pour leur historique apparaissent séparément avec l'état `ABSENT`.
- `display_status()` affiche les IP et leur état, ainsi que les compteurs de différés/absents.
- La reconstruction `sentinel_identity_deferred_ips()` est filtrée par identité et retire toute IP qui possède déjà une ligne de baseline. Une base ancienne sans événement `baseline_initialization`, ou avec un événement historique déjà réconcilié par une baseline, ne signale donc pas à tort un hôte initialisé comme différé.
- `sentinel_identity_machine_counts()` accepte l'ensemble différé explicite ; le fallback utilise désormais la même reconstruction filtrée par identité.

**R2 — portée réseau du quota.**
- `host_summary()` exclut uniquement `baseline_initialization` (bookkeeping interne).
- `scan_degraded` reste un événement de portée réseau (`scope='network'`) avec le CIDR comme clé de quota ; il conserve sa réservation et n'est pas transformé en équipement.
- `MonitorView._host_rows()` exclut les lignes de portée réseau ; les hôtes différés sont ajoutés séparément comme `UNKNOWN / DÉGRADÉ`.
- La séquence de quota sur quatre épisodes dégradés produit bien `confirmed, confirmed, confirmed, masked`.

**R3 — une seule initialisation par hôte différé récupéré.**
- `_do_check()` construit l'événement `host_ports_initialized` avec `stamp.next()`, le persiste atomiquement avec la ligne de baseline via `store_recovered_host_baseline()`, puis marque le changement `event_pre_persisted` avec son `event_id` et son `event_timestamp`.
- `process_changes()` réutilise ces valeurs et **ne réécrit pas** l'événement déjà durable. Il continue à rafraîchir le compteur de notification sans afficher ni budgéter cet événement silencieux.
- Après redémarrage, `_rebuild_transition_state()` lit la baseline et les événements : l'hôte n'est plus différé. Une interruption entre le commit atomique et `process_changes()` ne produit aucune duplication au cycle suivant.
- La transaction reste celle de `store_recovered_host_baseline()` : baseline + événement dans le même `BEGIN IMMEDIATE` / `COMMIT`. Un échec d'écriture de l'événement annule aussi la ligne de baseline.
- L'historique `baseline_initialization` d'origine n'est ni modifié ni supprimé ; la réconciliation se fait par la baseline et par les événements `host_ports_initialized` ultérieurs.

**R4 — régression XML invalide.**
- Le test intégré crée une baseline avec deux hôtes à port 22 ouvert, mocke uniquement `_tcp_run_nmap` (XML invalide pour l'hôte affecté, XML complet pour l'hôte sain), puis exécute réellement `_get_host_tcp_observation()` → `check_network()` → `_do_check()` avec `process_changes()` réel et SQLite isolé.
- Vérifications : `ports is None`, aucun `port_not_open`, aucun `host_ports_initialized` avec liste vide, aucun faux `new_port`/`new_host`, port 22 préservé dans la baseline, réseau `degraded`, `last_check_time` inchangé, hôte sain réellement scanné et traité, aucun faux succès enregistré.

**Validation exécutée (résultats réels, sans suite complète du dépôt) :**
- `python3 -m pytest -q tests/test_sentinel_manager.py` : **73 passed**, 436.56 s.
- `python3 -m pytest -q tests/test_sentinel_baseline_reliability.py` : **77 passed**, 144.23 s.
- `python3 -m pytest -q tests/test_sentinel_notifications.py` : **16 passed**, 248.41 s.
- `python3 -m pytest -q tests/test_sentinel_presentation.py` : **47 passed**, 643.52 s.
- `python3 -m pytest -q tests/test_sentinel_monitor.py` : **35 passed**, 0.36 s.
- `python3 -m pytest -q tests/test_tcp_scan.py` : **133 passed**, 0.73 s.
- `python3 -m pytest -q tests/test_sentinel_persistence.py` : **9 passed**, 144.72 s.
- `python3 -m pytest -q tests/test_sentinel_baseline.py` : **38 passed**, 156.80 s.
- `python3 -m pytest -q tests/test_sentinel_lifecycle.py tests/test_sentinel_stop_during_scan.py tests/test_sentinel_arp_probe.py tests/test_sentinel_findings_list.py` : **156 passed**, 535.60 s.
- `git diff --check` : rc 0.

**Limites connues et réserves (acceptées, non corrigées) :**
- **Réserve 1 — test TTY intermittent** : `test_tty_refresh_without_notification_redraws_frame_in_place` peut échouer de façon intermittente (signature 44 vs 22 : double rendu léger). Cause identifiée : course entre le rafraîchissement automatique de Rich `Live` (`refresh_per_second=1`) et la fenêtre mesurée. **Non bloquant ; correction reportée (niveau test, pas produit).**
- **Réserve 2 — identités partageant un CIDR** : les événements `baseline_initialization` et `host_ports_initialized` ne contiennent pas `gateway_ip`/`gateway_mac`. Dans une base partagée par plusieurs identités, la reconstruction filtre le CIDR mais ne peut pas distinguer deux identités de même CIDR. **Limitation théorique acceptée pour V1 ; non corrigée.**
- Les hôtes absents sont déduits des assets conservés par des événements ; ils ne constituent pas une preuve de présence actuelle et ne sont jamais comptés comme machines actives.
- Aucun changement de schéma SQLite, aucune migration. Commit `187f3f5` poussé. La suite complète du dépôt n'a pas été exécutée ; seules les suites listées ci-dessus l'ont été.

### SENTINEL-NOTIF-01 — Rendre les notifications masquées de Sentinel Monitor consultables

**Objectif :** permettre à l'utilisateur de retrouver et consulter les notifications masquées par le quota, sans modifier leur génération, leur historique, les Findings ou le quota.

**Branche :** `a4-arena` | **Base :** `98f6992` | **Statut :** `[x]` **Implémenté et accepté par le propriétaire le 2026-12-05**
**Contre-revue indépendante :** PASS. **Commit de livraison :** `9321143adc5879380343d1bf48030e521e1607da`.
**Fichiers livrés :** `cli.py`, `core/database.py`, `tests/test_sentinel_notifications_list.py`, `agent-exchange/sentinel-notif-01/SENTINEL-NOTIF-01-IMPLEMENTATION-SPEC.md`, `docs/IMPLEMENTATION-TRACKING.md`.

**Commande livrée :** `sentinel notifications list` (également sous `netlab sentinel notifications list`).

**Filtres :** `--session` et `--state masked` sont requis ; `--host`, `--type` et `--since` sont optionnels. Les cinq filtres peuvent être combinés (AND). La consultation est strictement en lecture seule : elle n'exécute aucune action réseau, n'écrit pas dans les bases et ne modifie ni le quota, ni les décisions de détection, ni les événements ou Findings existants. La table des événements est la source unique ; un lien Finding reste une annotation et n'entraîne aucun doublon.

**Critères d'acceptation — tous satisfaits :**
- [x] Une notification masquée peut être retrouvée après son masquage.
- [x] Les cinq filtres requis fonctionnent et peuvent être combinés.
- [x] Les événements avec Finding et sans Finding sont tous deux consultables.
- [x] Un événement n'est pas affiché deux fois simplement parce qu'il est associé à un Finding et présent dans l'historique des événements.
- [x] Les données historiques et les Findings existants ne sont ni supprimés ni altérés.
- [x] La consultation n'exécute aucune action réseau et ne modifie pas les décisions de détection ou le quota.
- [x] Les résultats et les erreurs de filtrage sont présentés de manière compréhensible.

**Vérifications rapportées pour l'acceptation :** tests dédiés : 18 passed ; régressions notifications/alerting/findings : 85 passed ; régressions Database : 55 passed ; régressions CLI Sentinel : 39 passed (résultat rapporté pour la validation de livraison, décompte non reproduit à l'identique ici). Vérification complémentaire dans ce workspace : 9 tests Sentinel ciblés de `tests/test_cli.py` passent ; `tests/test_sentinel_whitelist_cli.py` donne 33 passed et 1 failed. L'échec `TestNoNetworkAndHelp::test_specification_matches_real_cli_commands` est lié à la copie préexistante modifiée de `sentinel/README_sentinel_spec.md`, qui ne documente plus les commandes whitelist actuelles ; ce fichier est hors périmètre et n'a pas été modifié ici. La suite générale n'a pas été exécutée.

**Spécification :** `agent-exchange/sentinel-notif-01/SENTINEL-NOTIF-01-IMPLEMENTATION-SPEC.md` — mise à jour après livraison, non plus une proposition d'implémentation.

---

### SENTINEL-NETID-01 — Spécification initiale (entrée historique, implémentation intégrée)

**Objectif initial :** empêcher qu'une indisponibilité temporaire de la MAC de passerelle produise un `network_id` différent pour le même réseau physique, sans confondre absence d'information et changement réel de passerelle.

**Base de spécification :** `163a73c` (historique).  
**Branche source livrée :** `sentinel-netid-01/impl` — HEAD `301c134e6868ea2a0e7ebdf53189ea7aef1c3511`.  
**Branche d'intégration :** `a4-arena`.  
**Commit de merge :** `c2f6f4b`.  
**Statut courant :** `[x]` **Intégré avec réserves acceptées par le propriétaire** — voir l'entrée définitive « Tâches terminées » plus haut et le rapport `agent-exchange/integration/A4-ARENA-NETID-CLIUX-INTEGRATION-REPORT.md`.  
**Rapport d'implémentation :** `agent-exchange/sentinel-netid-01/SENTINEL-NETID-01-IMPLEMENTATION-REPORT.md` (verdict technique initial `PARTIAL`, préservé).

> Cette entrée conserve la spécification et le contexte initiaux. Elle ne constitue plus une tâche à implémenter. Le statut opérationnel courant est celui enregistré dans « Tâches terminées » : intégration effectuée, avec trois réserves explicites. Les réserves ne sont pas considérées comme résolues par le merge.

**Contexte initial (audit Arena en lecture seule, 2026-11-26) :** voir `agent-exchange/tool-01/TOOL-01-NETWORK-ID-STABILITY-ADDENDUM.md` et son rapport parent `agent-exchange/tool-01/TOOL-01-PRIVILEGE-LAUNCH-AUDIT.md`.

1. `detect_network_identity` récupérait la MAC de passerelle depuis le cache ARP (`sentinel/baseline.py`).
2. Si la MAC était temporairement indisponible, `gateway_mac` devenait une chaîne vide.
3. `compute_network_id` utilisait cette valeur dans son calcul (`SHA-256("<CIDR>|<gateway_ip>|<gateway_mac>")[:12]`).
4. La MAC vide pouvait donc produire un nouvel identifiant pour le même réseau.
5. Sentinel Monitor risquait alors de créer une seconde base sous `~/.netlab/sentinel/<network_id>.db`, fragmentant l'historique et la baseline.

**Périmètre livré :** Sentinel Monitor et les consommateurs de `network_id` qu'il utilise. L'identité des sessions du scanner d'audit reste basée sur `session_id` et n'a pas été modifiée.

**Hors périmètre conservé :** identité des sessions du scanner ; refonte de `Finding` ; évolution générale de Sentinel Monitor ; privilèges Nmap de TOOL-01 ; SCAN-01.

#### Règles de comportement approuvées et état livré

**Règle 1 — Distinguer UNKNOWN et CHANGED.** L'absence temporaire de MAC n'est pas une preuve de changement. Le résolveur traite les observations insuffisantes en `UNKNOWN`. Il n'émet pas encore `CHANGED` automatiquement ; ce point reste une réserve acceptée.

**Règle 2 — Réutilisation prudente de l'identité connue.** Une identité historique est réutilisée sur correspondance exacte du triplet complet (CIDR, gateway IP, gateway MAC). Si la MAC manque et que la preuve n'est pas suffisante, le résultat reste `UNKNOWN`, sans association conjecturale.

**Règle 3 — Ambiguïté.** Si plusieurs identités peuvent correspondre aux informations disponibles, le résultat reste `UNKNOWN` ; aucune identité n'est attribuée arbitrairement, aucune nouvelle baseline n'est créée et les bases existantes sont préservées.

**Règle 4 — Véritable changement de passerelle.** La création d'un nouvel `network_id` après changement réel n'est pas activée dans cette livraison : une politique d'évidence fiable (fraîcheur, provenance, répétition et seuils) reste à définir. Une observation ARP différente unique reste `UNKNOWN`.

#### État des critères d'acceptation après intégration

| Critère initial | État livré |
|---|---|
| Une MAC temporairement absente ne crée pas artificiellement une nouvelle identité réseau | **Satisfait** — arrêt en `UNKNOWN`, sans création persistante |
| UNKNOWN et CHANGED sont distingués | **Partiel / réservé** — `UNKNOWN` est implémenté ; aucun `CHANGED` automatique |
| La réutilisation d'une identité connue exige une preuve suffisamment fiable | **Partiel / réservé** — triplet complet exact réutilisé ; MAC absente sans preuve suffisante reste `UNKNOWN` |
| Plusieurs identités possibles conduisent à UNKNOWN | **Satisfait** |
| Une identité inconnue ne crée pas automatiquement une nouvelle baseline | **Satisfait** |
| Un véritable changement de passerelle peut produire un nouvel `network_id` | **Non activé / réservé** — politique de preuve non définie |
| Les anciennes bases et leurs historiques restent intacts | **Satisfait** — aucune suppression ou migration automatique |
| Scénarios cache ARP vide, MAC inconnue, erreur ARP, contradictions et MAC retrouvée couverts | **Satisfait** — 23 tests dédiés |
| Comportement cohérent pour les consommateurs de l'identité réseau dans Sentinel Monitor | **Satisfait dans le périmètre livré** — garde appliquée avant création persistante dans `start()` |

#### Réserves acceptées par le propriétaire

1. **MAC absente et preuve insuffisante :** rester en `UNKNOWN`, sans réutilisation conjecturale sur CIDR + IP uniquement.
2. **Changement de passerelle :** aucun `CHANGED` automatique tant qu'une politique d'évidence fiable n'est pas définie et autorisée.
3. **Bases SQLite parasites ou incohérentes :** ne pas les supprimer automatiquement ; elles peuvent bloquer la résolution en `UNKNOWN`.

Ces réserves sont documentées dans le rapport d'intégration. Le statut technique initial `PARTIAL` reste conservé dans le rapport de livraison ; l'intégration avec réserves ne le transforme pas en `PASS`.

#### Notes historiques

- La livraison n'ajoute aucun champ ni migration au schéma SQLite. L'inspection des bases candidates utilise une copie temporaire en lecture seule.
- Ticket distinct de `SENTINEL-NOTIF-01`, de `TOOL-01` et de `SCAN-01`.
- Les tests historiques qui validaient l'ancien comportement ont été adaptés ; 23 tests de régression spécifiques NETID couvrent le comportement livré.
- Les preuves et limites détaillées sont conservées dans le rapport d'implémentation et le rapport d'intégration.

---

### Perspectives Sentinel V2 — Documentation uniquement

Ces éléments sont des **perspectives futures** pour Sentinel V2. Ils ne font pas partie du périmètre de CRED-01 ni d'aucun ticket en cours. Aucune autorisation d'implémentation n'est accordée.

**Axe 1 — Couverture TCP complète et configurable :**
Étudier la surveillance de tous les ports TCP (au-delà de `SENTINEL_TCP_PORTS`), avec des profils de couverture configurables (étendu, ciblé, complet). Points à examiner : impact performance, faux positifs sur plages larges, stockage de baseline, configuration par réseau.

**Axe 2 — Surveillance événementielle / hybride :**
Étudier les technologies complémentaires aux scans périodiques nmap :
- **eBPF** : capture d'événements réseau en espace noyau (connexions, écoutes)
- **auditd** : audit système Linux (exécutions, accès fichiers, connexions)
- **Falco** : détection comportementale temps réel (conteneurs, système)
- **Zeek** : analyse réseau passive (DNS, HTTP, connexions)
- **inotify** : surveillance événementielle du système de fichiers

Ces technologies permettraient une détection quasi-temps-réel en complément des scans périodiques. Architecture cible : Sentinel Monitor comme orchestrateur recevant des événements de ces sources.

---

## SXAG — Lot 4A + Lot 4B C06 — intégration dans la migration

> Entrée d'intégration dans `sxag/migration-2026-12-11`. Elle ne modifie aucun statut V1 et ne clôt pas le Lot 4B complet.

**Intégration Git :** merge `a966d8f8d01b55a84fc3da1f25a6606d2a75bdec` (2026-12-14), parents `d9609da8682068e7ca146134fe1b822b97954c0a` et `19a479df986b5fccb673f0cb97d779f6e2fe94bc` ; poussé sur `sxag/migration-2026-12-11`. Aucun rebase, aucun force-push, aucune modification de `main`.

| Élément | Statut | Référence |
|---|---|---|
| Lot 4A | `ACCEPTED — INTEGRATED` | branche `sxag/lot-4a-traceability-fixes` (HEAD `63dbb13`) ; preuve `sxag/evidence/lot-4a/4ee168c9-4c6c-496d-90e8-f287088b883b/` |
| C06 Linux | `CLOSED — TECHNICAL VALIDATION COMPLETED — INTEGRATED` | branche `sxag/lot-4b-c06-linux` ; commits `920d2db` (technique) et `19a479d` (clôture documentaire) |
| Commit d'intégration | `a966d8f` | merge unique Lot 4A + C06 dans `sxag/migration-2026-12-11` |
| Branche cible | `sxag/migration-2026-12-11` | branche d'intégration de Lot 4A + C06 ; commit d'intégration `a966d8f` |
| Lot 4B complet (constat d'intégration 2026-12-14) | `OPEN — NON VALIDÉ` | l'intégration Git de C06 ne vaut pas conformité C01–C12/R01–R06 |
| Lot 4B complet — statut courant (décision propriétaire 2026-12-17) | `CLOSED WITH RESERVATIONS` | rapport `agent-exchange/ecc-core-editor-adapters/LOT-4B-CLOSURE-2026-12-17.md` ; RunResult `5645e0e6…` et statuts `BLOCKED` conservés |

L'acceptation propriétaire du Lot 4A, la clôture technique de C06 et leur intégration Git sont trois constats distincts. Aucun ne vaut validation fonctionnelle du Lot 4B complet.

> **Mise à jour 2026-12-17 :** la roadmap opérationnelle pour la suite du chantier SXAG est définie dans `.kiro/specs/ecc-core-editor-adapters/implementation-plan.md` §0 (ordre approuvé en quatre étapes). Le Lot 4B est clos avec réserves par décision propriétaire (`SXAG-4B-CLOSE-01`) sur la base des preuves existantes ; voir la section « Lot 4B — Conclusion avec réserves » ci-dessous.

**Tests exécutés sur le commit d'intégration `a966d8f` :** Harness Lot 4A `77 passed` ; C06 `178 passed, 1 skipped` ; Shared Memory SM-MVP-03 R1 `209 passed` ; `verify-bundle` C06 `ok` (14 fichiers, 0 erreur). Le verdict brut C06 reste `FAIL` code 1 attendu (scénario C volontaire).

### Lot 4A — traçabilité

**Objectif :** consolider les preuves Lot 4A et la traçabilité des runs MOCK.
**Branche :** `sxag/lot-4a-traceability-fixes` | **HEAD :** `63dbb13` | **Statut :** `[x]` `ACCEPTED — INTEGRATED`
**Preuve :** `sxag/evidence/lot-4a/4ee168c9-4c6c-496d-90e8-f287088b883b/`
**Tests :** Harness Lot 4A `77 passed` sur le commit d'intégration.

- [x] Lot 4A accepté par le propriétaire
- [x] Intégré dans `sxag/migration-2026-12-11` par le merge `a966d8f`
- [x] Preuves Lot 4A conservées et suivies par Git

### C06 Linux — validation réelle

**Objectif :** valider réellement le mécanisme d'isolation, d'exécution contrôlée, de nettoyage et de production des preuves C06 Linux.
**Branche :** `sxag/lot-4b-c06-linux` | **Commit technique final :** `920d2db` | **Run de référence :** `e1b85a1f-431e-4253-8dd3-3b56ce37c487`
**Date de clôture :** 2026-12-14 | **Statut :** `[x]` `CLOSED — TECHNICAL VALIDATION COMPLETED — INTEGRATED`
**Rapport :** `agent-exchange/ecc-core-editor-adapters/C06-LINUX-VALIDATION-CLOSURE-2026-12-14.md`
**Preuves :** `sxag/evidence/lot-4b/e1b85a1f-431e-4253-8dd3-3b56ce37c487/` (bundle scellé) ; journal `sxag/evidence/lot-4b/release-e1b85a1f-431e-4253-8dd3-3b56ce37c487.json` (copie durable, SHA-256 `6e32b2a2603170ef867366c47f65426c680acf1aea6a487ee6b18026609991db`).
**Git :** intégré dans `sxag/migration-2026-12-11` par le merge `a966d8f` (parents `d9609da` + `19a479d`) ; branche source et rapport de clôture préservés ; aucun rebase, aucune modification de `main`.

- [x] Isolation I01–I10 : PASS (10/10)
  - Proof: ✓ `c06-linux-proof.json` : I01…I10 tous PASS ; scope systemd réel, driver `exit 0`, barrière franchie sur preuves positives, compte/groupe/HOME supprimés.
- [x] Bundle scellé et vérifié sans divergence
  - Proof: ✓ `verify-bundle` : `files_checked: 14`, `errors: []` ; manifeste SHA-256 `4f41c04f4ab669be843165992d0af835412f06954a3507c5ece4bcfe081a5354` ; `launcher-observations.json` couvert ; libération réelle consignée dans le journal root après scellement.
- [x] Scénarios A/B/C classifiés ; C détecté comme négatif attendu
  - Proof: ✓ A=3, B=3, C=1, non attribuables=0 ; verdict brut `FAIL` code 1 attendu (scénario C volontaire), jamais promu en PASS.
- [x] Tests C06 + intégration : 178 passed, 1 skipped
  - Proof: ✓ `pytest tests/test_sxag_c06_linux.py tests/test_sxag_c06_linux_integration.py -q` ; surface 14 fichiers : 404 passed, 1 skipped ; échec D2-3 pré-existant, hors C06.
- [x] Installation root synchronisée avant le run
  - Proof: ✓ lanceur `d52e4e79857bb1f7c653660ff7cef4ab812aa1f8d6d2653c58250991b866d799`, juge `0da034c32f12242f2992a18711f7bb04c894a2abc861a15bdfd535300b8a2010`, proof/constants/sudoers inchangés, venv réutilisé.

**Clarification documentaire :** les mentions « C06 jamais exécutée / NOT VERIFIED » du contrat C8 (§13.2) et des rapports Lot 4A (revue Copilot, D3-D4, implémentation Freebuff) sont antérieures au run de référence. Elles ne sont pas réécrites ; cette entrée enregistre la validation réelle C06 Linux. Le statut de conformité du Lot 4B complet reste inchangé.

**Hors périmètre :** acceptation de l'adapter ECC complet ; validation C01–C12/R01–R06 ; OpenCode Desktop ; activation d'adapter ; Lot 6. L'intégration Git de C06 est réalisée par le merge `a966d8f` ; le Lot 4B complet reste ouvert.

---

### Lot 5 — Adapter OpenCode et preuve FUNCTIONAL minimale

**Objectif :** livrer le premier Renderer (manifeste, mapping des 15 composants, rendu, identifiant de release déterministe, enregistrement Registry `PENDING`, rollback testé) et un chemin Harness `FUNCTIONAL` honnête, sans activation et sans clôture du Lot 4B.
**Branche :** `sxag/lot-5-opencode-adapter`
**Statut :** `[-]` livré technique, preuve `FUNCTIONAL` `PARTIAL`, non activé, en attente de revue indépendante et de décision propriétaire

- [x] Adapter déclaratif sous `sxag/adapters/opencode/` : `manifest.json`, mapping des 15 composants, README, procédure de rollback, artefacts dérivés
  - Proof: ✓ `python3 -m sxag.tools.opencode_adapter validate` → `status: OK`, `lifecycle: PENDING`, `activation_authorization_ref: null` ; release `adapter:opencode-2.4.5:0.1.0:c5f29d640032e963dcdcf326701e81ed8b90bfa339eeacd98fcc3fb869639387` ; aucune capacité `FULL`.
- [x] Digest de release non circulaire et rendu déterministe
  - Proof: ✓ `release-id` et `render --check` (`{"current": true}`) ; le digest couvre le manifeste canonique sans `adapter_release_id` et les artefacts statiques ; les rendus sont vérifiés par `render --check`.
- [x] Gate fail-closed, installation sandbox et rollback réel
  - Proof: ✓ `PENDING` → `TEST_ONLY` ; `STALE` → `STALE` ; Core absent → `BLOCKED` ; activation forgée → `BLOCKED` ; installation refusée sans `--sandbox` et sur `STALE` ; rollback restaure les octets d'origine et supprime état/sauvegarde.
- [x] Tests hermétiques Lot 5
  - Proof: ✓ `python3 -m pytest -q tests/test_sxag_lot5_adapter.py` → `27 passed`.
- [x] Chemin Harness `FUNCTIONAL` sur le moteur/CLI OpenCode 2.4.5 réel
  - Proof: ✓ run `813715e8-1759-4a8d-bab0-de8a4f6052d5` : `evidence_level=FUNCTIONAL`, `suite_version=5.0-functional`, `overall=PARTIAL`, `return_code=0` ; C01/C02/C09/C10/C12 `PASS`, C03–C08/C11 `BLOCKED`, R01/R02/R03/R05/R06 `PASS`, R04 `BLOCKED` ; 12 instructions et 4 agents résolus, single document, aucun second vecteur ; C09 `113 passed, 5 skipped` lié au run ; preuves dans `sxag/evidence/lot-5/functional/`.
- [x] Régression ciblée Harness/Registry/C09
  - Proof: ✓ `pytest -q tests/test_sxag_harness_controls.py tests/test_sxag_harness_c09.py tests/test_sxag_harness_refusals.py tests/test_sxag_harness_runresult.py tests/test_sxag_registry_catalog.py tests/test_sxag_registry_governance.py` → `118 passed`.
- [x] Réconciliation 2.5.1 documentée
  - Proof: ✓ `sxag/evidence/lot-5/reconciliation-2.5.1.md` : state installé 2.5.1, invalidation du shell Desktop 2.4.5, portée exacte de la preuve CLI 2.4.5, conflit d'identifiants D3 descriptifié sans modification des décisions propriétaire.
- [ ] Revue indépendante du Lot 5 et acceptation propriétaire
  - Proof: à produire ; `reviewer_ref = NOT VERIFIED`, `C11 = BLOCKED`, `manifest_author` non attribuable (agent unique).
- [ ] Alignement éventuel des identifiants de release sur D3 (`opencode-desktop-2.5.1` / `opencode-desktop`) et preuve Desktop 2.5.1
  - Proof: conflit documenté dans `sxag/evidence/lot-5/reconciliation-2.5.1.md` ; nécessite décision propriétaire et nouvelle preuve fonctionnelle, non réalisé ici.
- [ ] Lot 4B complet
  - Proof: reste `OPEN — NON VALIDÉ` ; C03–C08, C11 et R04 restent `BLOCKED` ; C06 `BLOCKED` dans ce checkout ; le verdict brut `FAIL` code 1 du scénario C demeure le résultat attendu et jamais converti en `PASS`.

**Limites du run :** preuve au niveau moteur/CLI `--standalone` 2.4.5 (SHA-256 `2447043d…`), shell Desktop 2.4.5 indisponible et Desktop 2.5.1 `NOT VERIFIED` ; compétences chargées en texte (`skills.native = UNSUPPORTED`) ; enforcement des permissions non exécuté ; aucune activation ; aucune capacité `FULL`.

### Lot 5 R2 — Validation réelle OpenCode Desktop 2.5.1

**Objectif :** réconcilier l'adapter avec le tuple D3 gelé et produire les preuves opérationnelles C03–C08/C11/R04 réellement disponibles, sans activation ni merge.
**Branche :** `sxag/lot-5-desktop-2.5.1-validation`, base `a352c19aab5fd120f775a72403455170faf1203b`.
**Statut :** `[-]` livraison technique `PARTIAL`, non activée ; C06 et C11 restent bloqués, acceptation propriétaire non prononcée.

- [x] Manifeste et rendus alignés sur D3
  - Proof: ✓ `adapter_id=opencode-desktop`, `runtime_id=opencode-desktop-2.5.1`, `interface_context=Desktop` ; release `adapter:opencode-desktop-2.5.1:0.1.0:c3dcd8faa674d505a6f78646bea839c2559949873b104d5ecce02a4606cc925a` ; `validate` OK et `render --check` courant ; lifecycle `PENDING`, activation `null`.
- [x] Backend Desktop réel identifié, CLI hérité exclu
  - Proof: ✓ `runtime-observation.json` : Electron `/opt/OpenCode/ai.opencode`, backend `opencode-cli serve --service` 2.5.1 PID 4867, `/api/info` 2.5.1, SHA-256 `68a16c6e…` ; CLI `~/.opencode/bin/opencode` 2.4.5 non utilisé comme preuve.
- [x] Preuves opérationnelles C03/C04/C05/C07/C08/R04
  - Proof: ✓ run `be20bd8d-8763-467d-ad9e-6bfb6d4acbbf`, SHA-256 `eb6065d53e64481f6ea9e177ce9cb3691964227914a792a8ab07886bf7da8eca` : sessions Desktop réelles, Git inchangé, aucun outil réseau/écriture, vrai refus `creds` sous `euid 0`, pipeline Sentinel SQLite réelle ; C03 fail-closed et C05 sans capture réseau globale.
- [x] Nouveau RunResult `FUNCTIONAL`
  - Proof: ✓ run `5645e0e6-8db7-44db-a892-32b768c7e850`, SHA-256 `165e796d92d93027848d88da425801bb8c40f70c35b13b2beed5c244bb22e1d5`, `overall=PARTIAL` : C01–C05/C07–C10/C12 et R01–R06 `PASS`, C06/C11 `BLOCKED`. L'ancien run `813715e8…` est inchangé.
- [x] Régressions préservées et nouvelles gardes
  - Proof: ✓ sélection Harness/Registry/C09/Lot 5 : `161 passed` (145 antérieurs + 16 nouveaux) ; C09 final `113 passed, 5 skipped` ; C06 `178 passed, 1 skipped` ; préflight C06 non root `check=ok`, `failed=0`.
- [ ] C06 validé par un run Linux privilégié sur ce checkout
  - Proof: toujours `BLOCKED` ; commandes propriétaire documentées dans `agent-exchange/SXAG-LOT5-BLOCKED-RECONCILIATION.md`, aucune installation root exécutée et aucun bundle réel présent.
- [ ] C11 satisfait dans le RunResult et acceptation propriétaire
  - Proof: attestation externe `c1f2ede9-2091-48a6-b90c-0e07f71bf5bb` par la session distincte `ses_d835d2181ffems2AFy8ipGdc56`, verdict `CONFORME AVEC RESERVES`, liaison complète et `verify_review()=PASS` ; le RunResult immuable conserve néanmoins `C11=BLOCKED`, `reviewer_ref=NOT VERIFIED` et `manifest_author` non attribuable ; aucune acceptation n'est déduite de la revue externe.

**Rapports :** `agent-exchange/SXAG-LOT5-DESKTOP-2.5.1-VALIDATION.md` et `agent-exchange/SXAG-LOT5-BLOCKED-RECONCILIATION.md`.

> **Mise à jour 2026-12-17 :** les preuves complémentaires C06 `48bcecae-f9b8-4c55-822e-222ee68bc996` et C11 `c1f2ede9-2091-48a6-b90c-0e07f71bf5bb` sont acceptées avec réserves par le propriétaire pour la clôture du Lot 4B. Les cases `[ ]` et statuts `BLOCKED` ci-dessus décrivent le RunResult immuable `5645e0e6-8db7-44db-a892-32b768c7e850` et ne sont pas réécrits.

### Lot 4B — Conclusion avec réserves

**Décision propriétaire :** `CLOSED WITH RESERVATIONS` (clôture avec réserves) — mission `SXAG-4B-CLOSE-01`, 2026-12-17.
**Rapport de conclusion :** `agent-exchange/ecc-core-editor-adapters/LOT-4B-CLOSURE-2026-12-17.md`
**Roadmap canonique :** `.kiro/specs/ecc-core-editor-adapters/implementation-plan.md` §0 — ordre approuvé en quatre étapes : conclusion Lot 4B → intégration opérationnelle SXAG dans OpenCode → porte d'entrée des agents externes → clôture SXAG.

- [x] Décision propriétaire de clôture avec réserves consignée
  - Proof: ✓ décision du 2026-12-17 (`SXAG-4B-CLOSE-01`) : Lot 4B `CLOSED WITH RESERVATIONS` ; aucune capacité `FULL`, aucune activation d'adapter, aucun merge vers `main` et aucune acceptation de périmètre non démontré.
- [x] C06 — run Linux réel `48bcecae-f9b8-4c55-822e-222ee68bc996` accepté avec réserves comme complément de preuve
  - Proof: ✓ verdict launcher brut `FAIL` code 1 = `EXPECTED NEGATIVE DETECTION` (cas C construit volontairement : événement `54d3924b…` et Finding `b582bded…` persistés sans `finding_id` dans `events.details`, C.2.1 règle 5, C8 §7.4), jamais converti en `PASS` ; analyse `agent-exchange/SXAG-LOT5-C06-RUN-48BCECA-ANALYSIS.md` ; I01–I10 `PASS`, driver `exit_code=0`, 14/14 digests, nettoyage vérifié. Réserves : contenu du journal de libération root-only et revérification HMAC `NOT VERIFIED`, `context.finished_at` `NOT ESTABLISHED`, `staging.removed=false` non actualisé.
- [x] C11 — attestation de revue externe `c1f2ede9-2091-48a6-b90c-0e07f71bf5bb` acceptée avec réserves comme preuve complémentaire
  - Proof: ✓ verdict `CONFORME AVEC RESERVES`, session de reviewer distincte `ses_d835d2181ffems2AFy8ipGdc56`, périmètre commit `4aae249…`, liaison `verify_review()=PASS` au RunResult `5645e0e6…` ; réserves : identité du modèle non certifiée, indépendance humaine non établie, auteur du manifeste non attribuable (`NOT VERIFIED:MANIFEST-AUTHOR`), propriétaire non attribuable dans le RunResult.
- [x] Preuves et RunResult historiques préservés sans réécriture
  - Proof: ✓ `5645e0e6-8db7-44db-a892-32b768c7e850` reste `overall=PARTIAL`, C01–C05/C07–C10/C12 et R01–R06 `PASS`, `C06=BLOCKED`, `C11=BLOCKED`, `reviewer_ref=NOT VERIFIED`, `activation_authorization_ref=null`, `propagation_state=PENDING` ; le verdict brut `FAIL` code 1 du run C06 reste `FAIL` et n'est pas transformé en `PASS`.
- [x] Points restant bloqués et limites non démontrées identifiés
  - Proof: ✓ C06 et C11 restent `BLOCKED` dans le RunResult immuable ; aucune capacité `FULL`, activation non autorisée, Lot 6 non ouvert ; limites documentées : UI Electron non scriptée, skills chargés comme textes, enforcement des permissions non exécuté, C03 fail-closed seul, C05 sans capture réseau globale.
- [x] Roadmap canonique SXAG mise à jour avec l'ordre propriétaire en quatre étapes
  - Proof: ✓ `.kiro/specs/ecc-core-editor-adapters/implementation-plan.md` §0 : étape 1 conclusion Lot 4B, étape 2 intégration opérationnelle SXAG dans OpenCode, étape 3 porte d'entrée des agents externes, étape 4 clôture SXAG ; étapes 2 et 3 non commencées dans cette mission.

---

## Différé / hors périmètre

| Item | Raison |
|---|---|
| T23-B : solution propre pour quota `host_ports_initialized` | Réserve acceptée — ticket futur |
| T23-B : vérification champ `dev` dans `_classify_host` | Amélioration secondaire différée |
| D3 (gateway `_get_gateway_ip` fallback) | Ticket séparé, hors T23-B |
| D4 (avertissement ARP REACHABLE) | Amélioration secondaire reportée |
| Global Risk Score composite réseau | Hors V1 — steering §H |
| PDF export | Hors V1 — HTML + impression navigateur |
| Telnet, HTTP/HTTPS, RDP, clés SSH dans T22 | Hors périmètre V1 approuvé |

---

### SENTINELX-V1-OPERATIONAL-VALIDATION-01 — Validation opérationnelle indépendante V1

**Objectif :** valider les comportements opérationnels de SentinelX NetLab V1 qui ne peuvent pas être suffisamment établis par les seuls tests unitaires (Lot A : timer hebdomadaire et Repository Update Checker ; Lot B : B22/B35 sous UID 0 ; Lot C : protocoles V1 en laboratoire).

**Branche de travail :** aucune (lecture seule sur `a4-arena`, extractions read-only via `git archive`) ; intégration documentaire sur `a4-arena`.

**Verdict :** `CLOSED — PASS WITH RESERVATIONS` (acceptation du propriétaire).

**Rapport :** `agent-exchange/SENTINELX-V1-OPERATIONAL-VALIDATION-01-REPORT.md`

**Résultats par lot :**
- Lot A — Timer et rattrapage : `PASS WITH RESERVATIONS`. Timer réel inspecté et actif (`enabled`/`active`, `OnCalendar=Mon 09:00:00`, `Persistent=true`, commande `update check --scheduled` en lecture seule) ; `update check` exécuté pour de bon (`UP TO DATE`, RC=0) ; états JSON vérifiés. Horaire installé lundi 09:00 CAT (écart vs 22:00 CAT attendu, réserve R-1). Scénarios de panne réelle et simulation isolée non exécutés (réserve R-2).
- Lot B — B22/B35 sous UID 0 : `PASS — REAL`. Preuves réelles (exécution par le propriétaire via `sudo` natif). B22 : aucun `~/.netlab/cli_history` créé sous root. B35 : bannière `Storage Mode : VOLATILE`, `Storage Access : RESTRICTED`, `Data Directory : N/A — root`.
- Lot C — Laboratoire protocoles V1 : `NOT RUN` pour les quatre protocoles (FTP, SNMPv1, SSH password, SMB 2/3) — aucun endpoint de laboratoire disponible (réserve R-4).

**Réserves (actualisées le 2027-01-02, mission SENTINELX-V1-FINAL-RECONCILIATION-AND-TEST-01) :**
- R-1 : **politique résolue dans le candidat, déploiement non effectué** — timer principal lundi 09:00 CAT + secours conditionnel lundi 22:00 CAT uniquement si aucune complétion valide de la semaine (`weekly_state.json`, verrou `flock` partagé, `Persistent=true`) implémenté/testé/documenté sur la branche candidate ; le timer réellement installé sur le poste reste l'ancienne unité `OnCalendar=Mon *-*-* 09:00:00` (non modifiée avant intégration/réinstallation pour éviter un second déclenchement inconditionnel avec l'ancien binaire) ; réserve de déploiement maintenue.
- R-2 : tests contrôlés 09:00/22:00 exécutés en HOME isolé (succès 09:00 → 22:00 ignoré sans appel réseau, absence 09:00, échec réseau 09:00 → succès 22:00, échec du secours, redémarrage, concurrence, persistance) ; **panne réseau réelle en conditions réelles : `NOT RUN`**.
- R-3 : résolution du HOME sous `sudo` documentée (stockage résout vers le home de l'utilisateur invoquant) — inchangée, `PASS — REAL` B22/B35 conservé.
- R-4 : endpoints de laboratoire FTP/SNMP/SSH/SMB indisponibles — **`NOT RUN`**.
- R-5 : unités retry vérifiées absentes le 2027-01-02 (`systemctl --user is-enabled/is-active sentinelx-update-check-retry.timer` → `not-found`/`inactive` ; aucune unité retry dans `~/.config/systemd/user/`) ; `~/.netlab/update_check/retry_state.json` = `CHECKED_SUCCESS` (aucun rattrapage en attente) ; réserve d'installation réelle des unités retry maintenue.

**Note :** cette mission ne clôture pas officiellement SentinelX NetLab V1 et n'autorise aucune intégration dans `main`.

---

## Gouvernance finale V1 (2027-01-02)

Voir la synthèse canonique dans `docs/MASTER-REFERENCE.md` §14 et le rapport `agent-exchange/SENTINELX-V1-FINAL-RECONCILIATION-AND-TEST-01-REPORT.md`.

### Décisions déléguées appliquées dans la réconciliation

| Décision | Application | Preuve / statut |
|---|---|---|
| Timer Update Checker | Lundi 09:00 CAT (principal) + lundi 22:00 CAT (secours conditionnel si aucune complétion valide de la semaine locale) | Code/tests/docs candidat (`core/update_schedule.py`, `core/update_recovery.py`, `cli.py`, 71 tests ciblés) — `IMPLEMENTED` / `VALIDATED` sur branche candidate ; déploiement hôte non effectué avant intégration |
| Fichiers locaux du workspace principal | 7 fichiers examinés ; NETID-PROVISIONAL-BASELINE-01 reporté en VNext | Travail incomplet, branche locale non publiée, aucun commit d'implémentation ; originaux préservés (SHA-256 diff `cee8334d…`) |
| CVE CONDITIONAL Phase 2B | 7 entrées KB documentées (6 actives + ProFTPD inactive) ; aucune nouvelle résolution | `docs/CVE-SAFETY-01-PHASE2B-RECONCILIATION.md` ; preuves externes MITRE/avis éditeurs/KEV 2026.12.31 ; mention « 5 CONDITIONAL » non identifiable (écart) |
| CI | Remédiation intégrée au candidat et validée | `01c93d2` (run `52942818441` success, 4868 passed / 2 skipped) ; équivalence patch-id `f4615ff`/`ef75108`/`7179720` ; rapport formel `SENTINELX-CI-GREEN-INTEGRATION-01` absent (écart) |
| Intégration officielle V1 | Non effectuée | Nécessite autorisation propriétaire ; `origin/a4-arena`, `a4-arena` locale et `main` inchangées |
| Clôture V1 | Non effectuée | Après intégration et validation post-intégration |

### Décisions réservées exclusivement au propriétaire

- acceptation d'un risque CVE résiduel confirmé (y compris applicabilité non observable des 7 entrées CONDITIONAL et réserve ProFTPD) ;
- autorisation d'intégration officielle du candidat (merge `a4-arena`/`main`, version/tag) ;
- acceptation finale du produit et de ses réserves (R-1 à R-5, C26/C28, DTD lot 2, GPL v3, etc.) ;
- identification éventuelle d'un périmètre nominatif des « 5 CVE CONDITIONAL » si une décision antérieure non consignée existait.

---

## Annexe — Index des rapports `agent-exchange/` et références absentes (2027-01-02)

**Constat :** 49 fichiers Markdown de premier niveau dans `agent-exchange/` (`README.md` + 48 rapports). Au préflight A-14, 38 des 49 documents n'étaient cités ni dans MASTER-REFERENCE ni dans TRACKING. Après réconciliation : 21 documents (dont `README.md` et les rapports clés Packaging, Update Checker, ARP/Nmap, TOOL-01 enum4linux, validation opérationnelle, Auto Scan officiel) sont référencés dans le corps des deux documents ; les 28 rapports ci-dessous sont rattachés à la traçabilité V1 par la présente annexe, sans alourdir les sections principales. Aucun rapport historique n'est supprimé ni modifié.

### A. Preuves officielles V1 (livraison, intégration, revue, validation)

| Rapport | Rattachement |
|---|---|
| `CVE-SAFETY-01-PHASE1-FREEBUFF-DELIVERY.md` | CVE-SAFETY-01 (section CVE-SAFETY-01) — preuve Phase 1 |
| `CVE-SAFETY-01-PHASE2-FREEBUFF-DELIVERY.md` | CVE-SAFETY-01 — preuve Phase 2/2A |
| `CVE-SAFETY-01-PHASE2B-FREEBUFF-IMPLEMENTATION.md` | CVE-SAFETY-01 + `docs/CVE-SAFETY-01-PHASE2B-RECONCILIATION.md` — preuve Phase 2B (7 entrées CONDITIONAL) |
| `CVE-SAFETY-01-PHASE3-FREEBUFF-IMPLEMENTATION.md` | CVE-SAFETY-01 — preuve Phase 3 |
| `SENTINELX-AUTO-SCAN-SCORING-CVE-FIX-01-REPORT.md` | AUTO-SCAN-SCORING-CVE-FIX-01 — livraison (`feb888b`/`febc002`) |
| `SENTINELX-AUTO-SCAN-SCORING-CVE-FIX-01-INDEPENDENT-REVIEW-REPORT.md` | AUTO-SCAN-SCORING-CVE-FIX-01 — revue indépendante |
| `SENTINELX-AUTO-SCAN-SCORING-CVE-FIX-01-CLOSURE-REPORT.md` | AUTO-SCAN-SCORING-CVE-FIX-01 — clôture (`c292123`) |
| `SENTINELX-NMAP-PRODUCT-VERSION-DISPLAY-FIX-01-REPORT.md` | Nmap product version display fix (intégré avec ARP/OS via `9a65168`) |
| `NETLAB-DISCOVER-NMAP-TIMEOUT-01-REPORT.md` | Correctif timeout DISCOVER Nmap — livraison historique intégrée |
| `NETLAB-TERMINAL-ECHO-RESTORE-01-REPORT.md` | Restauration echo/termios terminal (`terminal_state_guard`, `eb91cff`) |
| `NETLAB-DISCOVERY-AND-TERMINAL-STATE-INDEPENDENT-REVIEW-01-REPORT.md` | Revue indépendante DISCOVER/terminal state |
| `NETLAB-DISCOVERY-TERMINAL-INTEGRATION-AND-PUSH-01-REPORT.md` | Intégration/push DISCOVER + terminal (`9edfc22`, `eb91cff`) |
| `SENTINELX-V1-NETLAB-INSTALLATION-VALIDATION-01-REPORT.md` | Validation installation V1 (prérequis Packaging/CLI) |
| `SENTINELX-V1-DESIGN-FINAL-CORRECTIONS-01-REPORT.md` | Corrections finales de conception V1 |
| `SENTINELX-V1-OPERATIONAL-VALIDATION-01-DOC-INTEGRATION-REPORT.md` | Intégration documentaire validation opérationnelle (`d52c99f`–`c7258f5`) |
| `SENTINELX-CVE-CLOSE-INTEGRATE-CLEANUP-01-REPORT.md` | Clôture/intégration/nettoyage CVE historique |
| `SENTINELX-UPDATE-RECOVERY-IDEMPOTENCY-AND-CRASH-RECOVERY-INDEPENDENT-REVIEW-01-REQUEST.md` | Document de travail — demande de revue indépendante du durcissement update recovery (`c6e9e45`), revue non réalisée |

### B. Rapports exploratoires et documents de travail (hors traçabilité produit directe)

| Rapport | Nature |
|---|---|
| `SENTINELX-V1-PACKAGING-AND-INTERACTIVE-CLI-RECON-01-REPORT.md` | Reconnaissance technique Packaging/CLI (révision v3, antérieure à l'implémentation) |
| `SENTINELX-V1-PACKAGING-INTERACTIVE-CLI-RECON-IMPROVEMENT-01-REPORT.md` | Journal de correction après contre-revue de la reconnaissance Packaging/CLI |
| `PROJECT-DOCUMENTATION-GOVERNANCE-AUDIT.md` | Audit de gouvernance documentaire (lecture seule, SXAG) |
| `PROJECT-DOCUMENTATION-GOVERNANCE-RESOLUTION-PLAN.md` | Plan de résolution de la gouvernance documentaire (SXAG) |
| `SXAG-TASK-ROUTER-01-REPORT.md` | Politique de routage des missions/agents (SXAG) |
| `SXAG-OPENCODE-NATIVE-SKILLS-IMPLEMENTATION.md` | Skills natifs OpenCode Desktop 2.5.1 (SXAG) |
| `SXAG-OPENCODE-OPERATIONAL-INTEGRATION-01-REPORT.md` | Intégration opérationnelle Task Router/Skills (SXAG) |
| `SXAG-LOT5-DESKTOP-2.5.1-DELIVERY.md` | Livraison SXAG Lot 5 Desktop 2.5.1 |
| `SXAG-LOT5-C06-FINAL-EXECUTION-PREPARATION.md` | Préparation exécution finale C06 (voir SXAG-LOT5-C06-RUN-48BCECA-ANALYSIS.md) |
| `SXAG-LOT5-C06-PREEXISTING-COMPONENTS-INVESTIGATION.md` | Investigation composants préexistants C06 |
| `SXAG-LOT5-C06-PRIVILEGED-SCRIPT.md` | Script de validation privilégiée C06 (document de travail) |

### C. Références référencées mais absentes des docs maîtres (8) — statut réconcilié

| Référence | Statut vérifié le 2027-01-02 |
|---|---|
| `agent-exchange/cli-01/CLI-01-REPORT.md` | **ABSENT** de tous les refs et de l'historique — référence obsolète ; seul `CLI-01-CANCELLATION-DIAGNOSTIC-01-REPORT.md` existe sur `cli-01/cancellation-diagnostic-01` @ `5a7516b` |
| `agent-exchange/rep-01/REP-01-REPORT.md` | **ABSENT** de tous les refs et de l'historique — référence obsolète, rapport jamais publié |
| `agent-exchange/os-01/OS-01-MEASUREMENT-01-REPORT.md` | **BRANCHE ISOLÉE UNIQUEMENT** — `os-01/measurement-01` @ `860494e` ; absent de `origin/a4-arena` et du candidat |
| `agent-exchange/os-01/OS-01-REAL-VM-MEASUREMENT-02-REPORT.md` | **BRANCHE ISOLÉE UNIQUEMENT** — `os-01/real-vm-measurement-02` @ `f805554` ; absent de `origin/a4-arena` et du candidat |
| `agent-exchange/os-01/OS-01-TIMEOUT-HANDLING-01-REPORT.md` | **BRANCHE ISOLÉE UNIQUEMENT** — `os-01/timeout-handling-01` @ `30439f6` ; absent de `origin/a4-arena` et du candidat |
| `agent-exchange/sco-01/SCO-01-CVSS-LABEL-VALIDATION-01-REPORT.md` | **BRANCHE ISOLÉE UNIQUEMENT** — `sco-01/dec-09-final-closure-01` @ `32cc5b6` ; absent de `origin/a4-arena` et du candidat |
| `agent-exchange/sco-01/SCO-01-DEC-09-FINAL-CLOSURE-01-REPORT.md` | **BRANCHE ISOLÉE UNIQUEMENT** — `sco-01/dec-09-final-closure-01` @ `32cc5b6` ; absent de `origin/a4-arena` et du candidat |
| `agent-exchange/sco-02/SCO-02-DEC-07-CLOSURE-01-REPORT.md` | **BRANCHE ISOLÉE UNIQUEMENT** — `sco-02/dec-07-closure-01` @ `89cd894` ; absent de `origin/a4-arena` et du candidat |

### D. Autres rapports publiés sur branches isolées ou locaux non suivis (hors arborescence `origin/a4-arena`)

- `agent-exchange/SENTINELX-CI-PYTEST-INSTALL-FIX-01-REPORT.md` — `origin/fix/ci-pytest-install-01` (ancienne branche rouge, remplacée par la remédiation) ;
- `agent-exchange/OWNER-ACCEPTANCE-STATUS-CLEANUP-01-REPORT.md` — `origin/docs/owner-acceptance-status-cleanup-01` ;
- `agent-exchange/documentation/DOCUMENTATION-RECONCILIATION-STUDY-01-REPORT.md` — `origin/docs/reconciliation-study-01` ;
- `agent-exchange/SENTINELX-V1-PACKAGING-MERGE-AUDIT-01-REPORT.md` — `origin/review/packaging-merge-audit-01` @ `3c9040b` (copie locale non suivie dans le workspace principal) ;
- rapports locaux non suivis du workspace principal (dont `SENTINELX-V1-PACKAGING-INTERACTIVE-CLI-01-INTEGRATION-REPORT.md` porteur de la statistique erronée corrigée par la note Packaging, et `agent-exchange/lotB-evidence/*`) : conservés intacts, non intégrés.

## Comment ajouter une nouvelle tâche

Copier et coller ce bloc dans la section appropriée (terminée, en cours, non commencée, etc.) :

```markdown
### TICKET-ID — Titre court

**Objectif :** Une phrase.
**Branche :** `nom-branche`
**Base commit :** `xxxxxxx`
**Fichiers :** `fichier1.py`, `fichier2.py`
**Statut :** [ ] Non commencé / [-] En cours / [x] Terminé (commit `xxxxxxx`)

#### Phase N — Description

- [ ] Sous-tâche
  - Proof: ce qu'il faut vérifier
- [x] Sous-tâche terminée
  - Proof: ✓ résultat observé
```

---

## SXAG / ECC — statut des lots (2026-12-11)

**Source de statut :** décisions propriétaires archivées sous `sxag/evidence/`. Ce tableau est un suivi ; il ne remplace aucune décision ni aucun contrat.

| Lot | Objet | Statut | Référence |
|---|---|---|---|
| Lot 0 | Implementation Contract (C8), version `0.1.0` | `ACCEPTED WITH RESERVATIONS` (2026-12-10) | `sxag/evidence/lot-0/LOT-0-FINALIZATION-2026-12-10.md` |
| Lot 1 | Core Component Store, manifeste et descripteur | `ACCEPTED WITH RESERVATIONS` (2026-12-10) | `sxag/evidence/lot-1/LOT-1-REPORT-2026-12-10.md` |
| Lot 2 | Normalization Layer | `ACCEPTED WITH RESERVATIONS` (2026-12-11) | `sxag/evidence/lot-2/OWNER-ACCEPTANCE-2026-12-11.md` |
| Lot 3 | Registry | `IMPLEMENTED — NOT ACCEPTED` (2026-12-11) | proposition V2.1 (D8-A, D9-A) ; code sous `sxag/registry/` |

- [x] Lot 2 : vue à cinq membres, `core_release_id` omise seulement pour une version non établie (`None`).
  - Proof: `37 passed` sur `tests/test_sxag_core_manifest.py` et `tests/test_sxag_normalize_view.py` ; revue AC5 finale `43154c3c…328f`.
- [x] Lot 2 : valeurs `""`, blanches, malformées ou non textuelles bloquées.
  - Proof: `BlockedError` sur `""`, `"   "`, `"\t"`, `"\n"`, `"1:0"`, `"0.1.0é"`, `0`, `b"0.1.0"`, `["0.1.0"]`.
- [ ] Windows : non testé (`NOT TESTED`).
- [ ] Publication de release : non effectuée (`NOT PUBLISHED`, aucun tag, aucun push de release).

**Réserves ouvertes :** Windows `NOT TESTED` ; C8 §4.1 nomme cinq membres sans formuler l'exception à quatre membres ; accessibilité de l'ancre `C = 7247806` depuis une branche sélective non résolue.

### Lot 3 — Registry (état réel au 2026-12-11)

**Statut :** `IMPLEMENTED — NOT ACCEPTED`. Le code et les tests existent ; aucune écriture persistante n'a été faite dans le Registry ; aucun commit n'a été créé ; aucun tag ni aucune publication.

**Modèle retenu (proposition V2.1) :**

- D8-A : `registry.toml` est le catalogue courant lié au dernier `COMMIT` ; `events.jsonl` est le journal append-only.
- D9-A : writer central unique ; verrou exclusif `registry.lock` ; cinq rôles séparés (`roles.py`).
- Profil de hash propre au Registry : `sha256("SXAG-REGISTRY-EVENT-V1\0" || événement canonique sans event_hash)`. Ce profil n'est pas RFC 8785.
- `PREPARE` porte le delta complet et les digests base/cible ; `COMMIT` référence le `PREPARE` et le digest cible. Le TOML candidat est écrit entre les deux, sans supposer d'atomicité.
- Toute interruption laisse `PREPARE_PENDING` en `BLOCKED`. La reprise passe seulement par `TX_ABORT` ou par `RECOVERY_COMMIT` autorisé, avec un reviewer distinct du writer.

**Fichiers créés (non suivis, aucun commit) :**

```
sxag/registry/__init__.py
sxag/registry/canonical.py      JSON canonique strict ; BlockedError ; refus des floats, BOM et doublons
sxag/registry/events.py         membres d'événement, event_hash, read_journal, verify_chain, append_event (fsync)
sxag/registry/catalog.py        état vide, state_digest, apply_operations, TOML déterministe, parse_catalog
sxag/registry/roles.py          cinq rôles, cumuls déclarés, require_independent_reviewer
sxag/registry/runresult.py      validation Annexe D et C8 §8.3, tuple à six membres
sxag/registry/registry.py       Registry : lock, initialize, commit, verify, inspect, abort_pending, recovery_commit_pending, rebuild_catalog
sxag/registry/confinement.py    d2_preconditions, require_d2_ready
sxag/registry/cli.py            d2-check, inspect, verify, init, commit, abort, recovery-commit, rebuild
sxag/registry/schema-v1.toml    schéma déclaratif v1, comparé aux constantes du code par un test
tests/test_sxag_registry_canonical.py
tests/test_sxag_registry_catalog.py
tests/test_sxag_registry_transactions.py
```

**Tests (observés le 2026-12-11, après correction de `confinement.py`) :**

- `61 passed` — `tests/test_sxag_registry_canonical.py` + `catalog.py` + `transactions.py` (4,47 s).
- `37 passed` — non-régression `tests/test_sxag_core_manifest.py` + `tests/test_sxag_normalize_view.py` (2,61 s).
- Les tests Registry écrivent seulement dans des répertoires temporaires. Ils ne prouvent pas une écriture réelle sur Linux et ne remplacent pas la validation D2.

**Contrôle D2 (`d2-check --root sxag/registry`) :** `ready=false`.

- Prouvés : D2-1 (racine Git = `/home/anonymous/sentinelX`), D2-2, D2-4, D2-5, D2-7, D2-8.
- **D2-3 en échec :** dépôt parent observé au-dessus du workspace : `/home/anonymous/.git`. Ce dépôt doit être retiré, ou son existence doit être acceptée explicitement par le propriétaire, avant toute écriture persistante.
- **D2-6 en attente :** `backup_ref` non fourni. Le propriétaire doit fournir la référence de la sauvegarde préalable.

**Conséquence :** aucune création de `registry.toml`, `events.jsonl` ou `registry.lock` dans le workspace. Les commandes `init`, `commit`, `abort` et `recovery-commit` restent non exécutées hors répertoires temporaires.

**Réserves ouvertes :** D2-3 et D2-6 non levés ; aucune acceptation propriétaire ; Windows `NOT TESTED` ; réserve D2 propriétaire non levée.
