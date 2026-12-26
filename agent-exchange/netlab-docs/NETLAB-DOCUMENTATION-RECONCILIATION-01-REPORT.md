# NETLAB-DOCUMENTATION-RECONCILIATION-01 — Rapport de livraison

**Mission :** NETLAB-DOCUMENTATION-RECONCILIATION-01 (réconciliation documentaire NetLab V1, DOC-01 → DOC-06)
**Branche de travail :** `docs/netlab-reconciliation-01`
**Date :** 2026-12-26
**Base (vérifiée au démarrage) :** `origin/a4-arena` HEAD = `982a7fd15a575b06f179f384be3dc117c32b2f97` (`docs(sentinel-monitor): add SENTINEL-MONITOR-DISCOVERY-SUDO-DESIGN-01 design report`, 2026-12-26 15:15 +0200)

---

## 1. SHA de départ et de fin

| Champ | Valeur |
|---|---|
| **SHA de départ (base vérifiée)** | `982a7fd15a575b06f179f384be3dc117c32b2f97` |
| **SHA final (HEAD de `docs/netlab-reconciliation-01`)** | *(à renseigner au commit de cette livraison — le commit d'un fichier ne peut pas contenir son propre SHA ; le SHA final est celui du commit de ce rapport, à vérifier par `git rev-parse HEAD` après le commit)* |
| **Fichier(s) modifié(s)** | voir §5 (liste exacte) |
| **Aucun changement de code, de schéma SQLite ni de périmètre V1** | ✅ confirmé — modifications strictement documentaires |
| **`main` inchangée** | ✅ `8366722f742fcab0c76881b3b74629025b84eb44` (non modifiée par cette mission) |
| **Aucune fusion vers `a4-arena` ni vers `main`** | ✅ (publication limitée à `origin/docs/netlab-reconciliation-01`) |

---

## 2. Résultat par sous-mission

### DOC-01 — Réconciliation de `docs/MASTER-REFERENCE.md`

| Point | État initial | Correction apportée | Preuve |
|---|---|---|---|
| §2 « État réel du dépôt » | `HEAD 9034f01…`, `2024–2026 passed à HEAD 3657498`, note du 2026-12-03 (dernier lot TOOL-01 `db3c25a`) — obsolète | Remplacé par `HEAD 982a7fd` (2026-12-26) ; mesures de tests qualifiées « historiques » ; liste des intégrations récentes vérifiées (merges) ; `cli.py.rej` signalé absent à cette base | `git log`, `git merge-base --is-ancestor` sur chaque merge |
| §2 « Modifications locales (non vérifiées) : aucune pour CONFIDENCE-CLI… » | Ancien bloc obsolète | Absorbé dans le nouvel « État courant » de §2 | — |
| §2 « Fichiers non suivis (préservés) : `.vscode/`, `cli.py.rej` » | `cli.py.rej` plus présent | Réécrit : workspace préexistant non attribué ; `cli.py.rej` absent à cette base | `ls` de l'arborescence |
| §5 — ligne D6 (`DEC-04`) | « DEC-04 examinée au moment du ticket » | « clôturé avec l'option C3 — D6-C3 intégré le 2026-12-25 (merge `1a63663`) ; DEC-04 tranchée de fait, entérinement formel non consigné » | `agent-exchange/d6/D6-C3-FINAL-INTEGRATION-REPORT.md`, `docs/IMPLEMENTATION-TRACKING.md` ligne D6 |
| §5bis — table « Identifiants non instruits » | DEC-07, DEC-09, DEC-11, DEC-12 listés « non instruites » ; DEC-04 et DEC-16 aussi | DEC-07/09/11/12 retirées de la table « non instruites » et inscrites dans une nouvelle sous-section « Décisions instruites par le propriétaire » avec date, option, références (branches/commits) et détails ; DEC-04 marquée « instruite de fait » (clôture D6-C3) ; DEC-08/DEC-14/DEC-16/DEC-17 conservées « non instruites » (avec notes de statut des tickets concernés) | Branches `sco-02/dec-07-closure-01` (`89cd894`), `sco-01/dec-09-final-closure-01` (`32cc5b6`), `a2-01/dec-11-final-closure-01` (`ec10707`), `docs/dec-12-closure` (`6bd97d3`) — **non intégrées à `a4-arena`**, vérifiées par `git fetch` + `git show` ; décision DEC-11/A2-01 corroborée par le merge `02591f1` (présent dans `a4-arena`) |
| §6.1 « Tickets livrés » | N'incluait que les tickets historiques (T14–T23-B) ; T20, SCAN-01, SENTINEL-NOTIF-01, SENTINEL-NETID-01 figurant encore sous §6.3 « non implémentés » (contradictoire) | Ajout d'une série de lignes §6.1 couvrant : T23-B-SILENT-EVENT-STATE-01, CONFIDENCE-CLI, CVE-SAFETY-01, T20, T25, T24, SCAN-01, SENTINEL-NOTIF-01, SENTINEL-NETID-01, CLI-UX-01-B, D6/D6-C3, SCO-03, A2-01/DEC-11, NETLAB-SCAN-MODES-01, REP-01, CLI-01, SCAN-SUDO-01, FINDINGS-LIST-ENRICHMENT-01, TOOL-01, VERIFY-01, SENTINEL-MONITOR-DISCOVERY-SUDO-DESIGN-01 — chaque ligne distinguant expressément **intégration**, **validation technique** et **acceptation propriétaire** (non prononcée quand l'est) | `git log` (dates, messages), rapports cités |
| §6.2 « Tickets partiellement livrés » | T24 et T25 listés « non vérifiés indépendamment » | T24 et T25 retirées de §6.2 (désormais §6.1 avec statut de validation technique exact) ; seule T22 conservée en §6.2 (validation critique par critère toujours nécessaire) ; note T22 ajoutée (politique de phrase de passe 4–1024, sans réouverture de DEC-05) | `agent-exchange/t24/T24-VALIDATION-REPORT.md`, `agent-exchange/t25/T25-VALIDATION-REPORT.md` |
| §6.3 « Tickets non implémentés » | Contenaient T20, SCAN-01, SENTINEL-NOTIF-01, SENTINEL-NETID-01 (obsolète) | Remplacé par un constat : **aucun ticket V1 non implémenté ne subsiste parmi ceux suivis ici** ; les points ouverts sont désormais des **décisions/réserves à trancher** (DEC-04, DEC-08, DEC-14, DEC-16, DEC-17, T24 `Exposure.UNKNOWN`, réserves C26/C28 SCAN-01/TOOL-01) et des **validations/acceptations propriétaires non prononcées** (T24, CLI-01, REP-01, SCAN-SUDO-01, FINDINGS-LIST-ENRICHMENT-01, TOOL-01 global) | §5bis, §6.1, §6.6 ci-dessus |
| §6.5 « Ordre de la feuille de route » | « 🔒 Ordre validé ; **aucun ticket autorisé**. T24 et T25 partiellement livrés » (obsolète) | Réécrit : ordre validé, chaque ticket reste soumis à autorisation d'implémentation explicite du propriétaire (consignée dans `IMPLEMENTATION-TRACKING.md`) ; état au 2026-12-26 de T24/T25/SCAN-01 explicité (intégration `8ae0a85` de SCAN-01 mentionnée) | — |
| §6.6 « TOOL-01 — État des lots » | L3 lots 2+ marqués « non autorisé » ; pas de mention de l'intégration finale | Tableau complété (L3 lot 2 `98f6992`, lot 3 `22f6b7a`, lots 4-5/L4/L5/L6/L7, portabilité `79ef193`, docs `ee59325`) ; **intégration finale `a76d9e8` (2026-12-22)** ajoutée avec les ratifications A/B/C (acceptées 2026-12-22) et les réserves maintenues (DTD NON PROUVÉ, C26/C28 `OWNER_DECISION_REQUIRED`, D1/Windows `[LAB]/[DEFERRED]`, écart B, revue externe non réalisée, aucun scan réel) ; acceptation de TOOL-01 global **non prononcée** explicitement conservée | `agent-exchange/integration/TOOL-01-FINAL-INTEGRATION-REPORT.md` |
| §9 T23-B — réserves acceptées | « `host_ports_initialized` utilise `state="whitelisted"` pour contourner le quota (solution propre reportée) » (obsolète) | Réserve barrée et marquée **superseded** par l'implémentation approuvée `state="silent"` (commit `08ee34a`, intégré par le merge `d9509ab`, rapport `agent-exchange/t23-b-silent-event-state/T23-B-SILENT-EVENT-STATE-REPORT.md`) ; réserve `_classify_host`/`dev` conservée | — |
| §12 « Provenance des vérifications » | « C'est particulièrement important pour T24, T25 et T22 » (T24/T25 désormais validés) | Réécrit : particulièrement important pour T22 et pour les tickets intégrés dont l'acceptation propriétaire reste non prononcée (T24, CLI-01, REP-01, SCAN-SUDO-01, FINDINGS-LIST-ENRICHMENT-01, TOOL-01 global) | — |

### DOC-02 — Réconciliation de `docs/IMPLEMENTATION-TRACKING.md`

| Point | État initial | Correction apportée | Preuve |
|---|---|---|---|
| En-tête | Aucune mention de réconciliation | Ligne de réconciliation du 2026-12-26 ajoutée (mission, base `982a7fd`, principe « aucune suppression de preuve ni réserve, aucune acceptation inventée ») | — |
| Bloc « État général du projet » | « HEAD à consulter via git log (dernier commit code LOT 3 : 22f6b7a ; vérifié 2026-12-06) » + liste de workspace obsolète (fichiers non suivis précis, `nohup.out`, `cli.py.rej`) | Réécrit : `HEAD de référence : 982a7fd (vérifié le 2026-12-26)` ; mesures de tests qualifiées « historiques, non re-exécutées » ; workspace réécrit de façon générique ; bloc TOOL-01 actualisé (intégration `a76d9e8`, réserves) ; **liste des intégrations récentes (2026-12-17 → 2026-12-26)** ajoutée avec tous les merges vérifiés | `git log` |
| Bloc « Ticket actif » | Décrivait TOOL-01 L3 lots 4-5/L4-L7 comme en attente de revue de la PR #6 (HEAD distant `961bcbf`, 2026-12-21, « non fusionnée ») — obsolète (merge `a76d9e8` réalisé) | Réécrit : **aucun ticket en cours de revue** ; le bloc d'attente PR #6 est conservé pour l'historique mais signalé comme obsolète ; nouveau bloc « Suivi des réserves et décisions propriétaires (non ticket actif) » listant les 5 réserves TOOL-01 maintenues et la prochaine étape (décisions C26/C28, mandat L3, validation TOOL-01 global) | `agent-exchange/integration/TOOL-01-FINAL-INTEGRATION-REPORT.md` |
| Bloc « TOOL-01 — L3 lots 4–5… (préparation d'intégration) » | « Aucune fusion vers `a4-arena` ; les trois écarts restent soumis à ratification propriétaire » — obsolète | Marqué **historique — fusionné par la suite** ; précisant que les trois écarts ont été **ratifiés par le propriétaire le 2026-12-22** (A, B, C) et que la fusion a eu lieu par `a76d9e8` | — |
| Ligne « Prochain arrêt » du bloc TOOL-01 | « revue de la PR #6 (revue externe indépendante toujours non réalisée) et suivi des réserves » | Réécrit : suivi des réserves et décisions C26/C28/mandat L3 ; renvoi au bloc « Ticket actif » (non ticket actif) | — |
| Tableau V2.2 — ligne **REP-01** | « Proposition | DEC-16 » | « **Intégré à `a4-arena` le 2026-12-20** (merge `8ea9ffb`, source `c04ed50`) — verdict `PASS` ; acceptation propriétaire non prononcée ; DEC-16 reste non instruite ; rapport de référence `agent-exchange/rep-01/REP-01-REPORT.md` **chemin non suivi par `a4-arena`** (chemin sur branche non intégrée) » | `agent-exchange/integration/A4-ARENA-PASS-BRANCHES-INTEGRATION-REPORT.md` |
| Tableau V2.2 — ligne **OS-01 / DEC-12** | « Hypothèse ; mesure requise | DEC-12 » | **DEC-12 clôturée (2026-12-24)** — timeout OS Nmap fixe 60 s, non configurable, réouverture conditionnelle ; OS-01 partiellement livré, branches non fusionnées, **non accepté** ; références (branchs `os-01/*` et `docs/dec-12-closure` `6bd97d3`) | `git show origin/docs/dec-12-closure` |
| Tableau V2.2 — ligne **SCO-01 / DEC-09** | « Partiel ; à confirmer | DEC-09 » | **CLOSED — NOT REPRODUCED — DEC-09 APPROVED** (2026-12-25) ; aucun correctif requis ; branche `sco-01/dec-09-final-closure-01` `32cc5b6` (non intégrée) ; rapports référencés (chemins non suivis par `a4-arena`) | `git show origin/sco-01/dec-09-final-closure-01` |
| Tableau V2.2 — ligne **SCO-02 / DEC-07** | « Décision produit | DEC-07 » | **CLOSED — OWNER DECISION : OPTION A** (statu quo, 2026-12-25) ; Findings `INFO+CONFIRMED+OPEN` restent inclus dans le score global ; branche `sco-02/dec-07-closure-01` `89cd894` (non intégrée) | `git show origin/sco-02/dec-07-closure-01` |
| Tableau V2.2 — ligne **A2-01 / DEC-11** | « Proposition ; décision requise | DEC-11 » | **CLOSED — PASS WITH RESERVATIONS** (DEC-11 Option 1 approuvée 2026-12-25) ; implémentation `9c8953b`, revue `7fab22a` (branche `a2-01/dec-11-review-01`), **intégration à `a4-arena` par le merge `02591f1` (2026-12-26)** ; réserve conservée (collision de préfixe improbable) ; rapport présent dans le dépôt : `agent-exchange/a2-01/A2-01-DEC-11-IMPLEMENTATION-01-REPORT.md` | `git show 02591f1` (3 fichiers), `git merge-base --is-ancestor 02591f1 origin/a4-arena` |
| Tableau V2.2 — ligne **CLI-01** | « Proposition non bloquante… non autorisée ; contrat à décider (option A/B) » | **Intégré à `a4-arena` le 2026-12-20** (merge `5f21969`, source `38fa60d`) — **PASS WITH RESERVATIONS** ; **option B retenue** (confirmation unique SMB côté CLI) ; réserves R1/R2 conservées ; acceptation propriétaire non prononcée ; rapport `agent-exchange/cli-01/CLI-01-REPORT.md` (chemin non suivi par `a4-arena`) | `agent-exchange/integration/A4-ARENA-PASS-BRANCHES-INTEGRATION-REPORT.md` |
| Tableau V2.2 — ligne **TOOL-01** | « Livré sur branche — revue requise, TOOL-01 global non accepté… aucune fusion vers `a4-arena`/`main` » | **Intégré à `a4-arena` le 2026-12-22** (merge `a76d9e8`, correction R-1 `58db5e4`) — TOOL-01 global **non accepté** ; réserves maintenues (DTD NON PROUVÉ, C26/C28, D1/Windows, écart B, revue externe non réalisée, aucun scan réel) ; 3 rapports cités | `agent-exchange/integration/TOOL-01-FINAL-INTEGRATION-REPORT.md` |
| Tableau V2.2 — ligne **DOC-02** | « Proposition | — » | **ALREADY SATISFIED** selon le rapport de mission sur la branche `doc-02/impl` `1741413` (**non intégrée à `a4-arena`**) ; chemins/casse de `.cursor/rules/sentinelX.mdc` déjà conformes ; aucune modification de code requise | `git log origin/doc-02/impl` (fetch + vérification) |
| Note « Décisions non résolues » (sous le tableau V2.2) | « DEC-04, DEC-11, DEC-12, DEC-14, DEC-16, DEC-17 » | Réécrite : « DEC-04 (instruite de fait par la clôture D6-C3, entérinement formel non consigné), DEC-08, DEC-14, DEC-16, DEC-17 » + **nouveau paragraphe** listant les décisions instruites/clôturées par le propriétaire (DEC-07, DEC-09, DEC-11, DEC-12) avec les branches de référence (non intégrées) | cf. lignes ci-dessus |
| Section « Tâches terminées » | Pas d'entrée A2-01 ni NETLAB-SCAN-MODES-01 (malgré intégration) | **Deux nouvelles entrées ajoutées** : `### A2-01 — DEC-11 Short ID support for Findings` (CLOSED — PASS WITH RESERVATIONS, intégration `02591f1`, réserve conservée, **et note de réconciliation corrigeant une réserve infondée du rapport de clôture** — le commit `9c8953b` ne contient pas le fichier SXAG cité, vérifié par `git show --stat`) ; `### NETLAB-SCAN-MODES-01 — Modes --services / --os et auto_scan (T01–T10)` (CLOSED — PASS WITH RESERVATIONS, intégration `02666af`, réserves) ; `### T24-INTÉGRATION-01` (intégration `c7ed823`, verdict technique PASS WITH RESERVATIONS, acceptation non prononcée) | `git show --stat 9c8953b`, `agent-exchange/scan-modes/NETLAB-SCAN-MODES-FINAL-INTEGRATION-REPORT.md` |
| Section « Tâche en cours » | « La dernière tâche clôturée est `T20` » | Réécrit : « **Aucune tâche en cours (réconciliation du 2026-12-26). La dernière tâche clôturée est `A2-01`** (DEC-11, CLOSED — PASS WITH RESERVATIONS, décision propriétaire du 2026-12-25, intégrée par le merge `02591f1` le 2026-12-26) » | — |
| Section « T20 — Rapport HTML refonte présentation » | Réserve : « Acceptation finale et fusion vers `a4-arena` réservées au propriétaire » | Réserve réécrite : fusion **réalisée** par le merge `23a8d04` (2026-12-20) ; acceptation propriétaire de T20 non consignée séparément | — |
| Section « T24 » (sous « Tâches partiellement livrées — validation nécessaire ») | `[-]` Code livré, validation critère par critère non effectuée ; 6 critères `[ ]` | **Statut réécrit** : `[x]` Code livré, intégré (`c7ed823`), **validation technique effectuée — PASS WITH RESERVATIONS** (177 tests, `agent-exchange/t24/T24-VALIDATION-REPORT.md`) ; 6 critères passés en `[x]` avec preuves (dont correction `64dda32` pour le critère 1) ; réserves R1–R5 maintenues (R5 = `Exposure.UNKNOWN` manquante, **décision propriétaire requise**) ; **acceptation propriétaire non prononcée** | `git log` (c7ed823, 64dda32), `agent-exchange/t24/T24-VALIDATION-REPORT.md` |
| Section « D6 — Intégration finale » | Présente et à jour | **Bloc `DEC-12` ajouté juste avant** (décision propriétaire 2026-12-24, timeout OS Nmap fixe 60 s, réouverture conditionnelle, références branches OS-01 non fusionnées) | `git show origin/docs/dec-12-closure` |
| Ligne « État de SMB Enumeration » | « CLI-01 et TOOL-01 restent ouverts et non autorisés » | Réécrit : **CLI-01 intégrée** (`5f21969`, PASS WITH RESERVATIONS, acceptation non prononcée) ; **TOOL-01 intégré** (`a76d9e8`) sous réserves, global non accepté ; SMB-01 : « acceptation propriétaire non consignée — statut "acceptation à confirmer" » conservé (réserve valide, non supprimée) | — |

### DOC-03 — Index `agent-exchange/README.md`

- **Index initial :** 54 fichiers nommés sur 148 suivis par Git ; 87 fichiers non nommés (dernière mise à jour de l'index : 2026-12-17, avant la vague d'intégrations de 2026-12-20 → 2026-12-26).
- **Corrections apportées :**
  - `sentinel-netid-01/DEEPSEEK-DESIGN.md` passé de `OPEN — proposition non approuvée` à `SUPERSEDED` (implémentation livrée et intégrée, `c2f6f4b`) ; ajout de `CHECKPOINT.md` et `SENTINEL-NETID-01-IMPLEMENTATION-REPORT.md`.
  - **Sections nouvelles ajoutées** (pièces précédemment non indexées, statuts vérifiés par lecture des rapports et du `git log` correspondants) : SENTINEL-NOTIF-01, SENTINEL-MONITOR (étude de conception), A2-01/DEC-11, D6/D6-C3, SCO-03, NETLAB-SCAN-MODES, SCAN-SUDO-01, T20/T24/T25/T23-B/CONFIDENCE-CLI/CLI-UX-01, FINDINGS-LIST-ENRICHMENT-01, VERIFY-01/FINALIZATION, Intégrations A4-ARENA (rapports consolidés, incluant `TOOL-01-FINAL-INTEGRATION-REPORT.md` et `A4-ARENA-PASS-BRANCHES-INTEGRATION-REPORT.md`), SXAG/ECC (rapports et contrats, avec renvoi vers `docs/IMPLEMENTATION-TRACKING.md` pour les statuts de lots).
  - **Nouvelle section « Doublons stricts et rapports concurrents identifiés (aucun fichier supprimé) »** consignant : (1) les 2 paires de doublons SHA stricts déjà marquées `SUPERSEDED` (`tool-01/TOOL-01-L1-HANDOFF-DELIVERY.md` ↔ `L1-IMPLEMENTATION-DELIVERY.md` ; `tool-01/TOOL-01-L2-HANDOFF_DELIVERY.md` ↔ `L2-IMPLEMENTATION_DELIVERY.md`), (2) les revues concurrentes de SCAN-01 (Antigravity / CROSS-REVIEW / GLM-5.3, toutes conservées), (3) le rapport d'implémentation A2-01 présent dans le dépôt vs. les rapports de revue/clôture sur branches **non intégrées**, (4) le rapport `SCAN-SUDO-01-REPORT.md` indiquant « non intégré » (état antérieur à la fusion `6c0b746`) à ne pas confondre avec l'état courant, (5) **liste des chemins référencés par des rapports d'intégration mais absents de l'arbre `a4-arena`** (`rep-01/`, `cli-01/`, `FOUR-TICKETS-GLOBAL-REPORT.md`, `a2-02/`, `cred-03/`, rapports SCO-01/SCO-02/OS-01 sur branches non intégrées) — **à réintégrer si le propriétaire autorise la fusion des branches de clôture correspondantes**.
  - Pied de page : index remis à jour le 2026-12-26 (réconciliation) ; rappel que l'état opérationnel fait foi dans `docs/IMPLEMENTATION-TRACKING.md`.
- **Aucun fichier n'a été supprimé ni déplacé** (conformément à la règle 2/3 de l'index).

### DOC-04 — Cohérence des points d'entrée

| Fichier | Vérification | Action |
|---|---|---|
| `AGENTS.md` | Hiérarchie (propriétaire > `MASTER-REFERENCE` > `IMPLEMENTATION-TRACKING` > autres), ordre de lecture, protocole de checkpoint, `sxag/AGENT-ROUTING.md` obligatoire | Aucune modification nécessaire (déjà conforme) |
| `CLAUDE.md` | Référence `AGENTS.md` + `docs/project-reference/README.md` | Aucune modification nécessaire |
| `README.md` | Vitrine produit ; mention obsolète « La phrase de passe doit faire au moins 20 caractères » (T22, §Coffre chiffré) — la politique actuelle est **4–1024 caractères** (vérifiée dans `core/credential_vault.py` et `docs/T22-CREDENTIALS.md` §314) | **Correction apportée** : « au moins 20 caractères » → « **4 à 1024 caractères** (politique assouplie, sans exigence de diversité) » |
| `.cursor/rules/sentinelX.mdc` | Autorité (conforme : MASTER-REFERENCE > ce fichier), hiérarchie documentaire cohérente avec `docs/project-reference/README.md` §B | Aucune modification nécessaire |
| `.kiro/steering/sentinelX.md` | v1.1 (août 2026) ; le tableau historique de tickets `#001`–`#020` (§M) est déjà marqué comme ordre historique non normatif, référençant DEC-02 et `docs/IMPLEMENTATION-TRACKING.md` comme sources actuelles | Aucune modification nécessaire (déjà corrigé par l'audit de 2026-12-03, vérifié) |
| `docs/project-reference/README.md` | §D « Points d'entrée réellement présents » : indiquait `CLAUDE.md` comme **absent** du dépôt (obsolète — `CLAUDE.md` est présent et suivi par Git depuis l'audit de gouvernance) | **Correction apportée** : §D réécrit — `CLAUDE.md` et `AGENTS.md` listés comme points d'entrée **présents** (chargement automatique), avec les fichiers réellement absents conservés dans la liste (`GEMINI.md`, `ARENA.md` hors dépôt, `opencode.json`, `.github/copilot-instructions.md`) |

### DOC-05 — Inventaire et vérification des références `DEC-xx`

| Identifiant | Présence / source vérifiée | Statut vérifié | Traitement |
|---|---|---|---|
| DEC-01 (placement canonique spec A1) | Cité dans le plan V2.2 historique (`docs-project-reference/historical-references/docs-proposses/PLAN-tickets-global.md`) | Décidée — spec A1 canonique dans `docs/SENTINEL-TCP-STATES.md` | Non modifiée (pas d'effet sur les tickets suivis ici) |
| DEC-02 (approbation plan/paquet V2.2) | Approuvée 2026-11-13, consignée `docs/MASTER-REFERENCE.md` §5/§6.5 et `docs/project-reference/README.md` §B | Approuvée | Non modifiée |
| DEC-03 (libellé exact D1) | Approuvée (Option A), consignée `docs/MASTER-REFERENCE.md` §5 (A1/D1) et `docs/IMPLEMENTATION-TRACKING.md` (bloc DEC-03) | Approuvée (2026-11-13, Option A) | Non modifiée |
| DEC-04 (politique ports filtrés, D6) | Décision issue du plan V2.2 ; ticket D6 clôturé | **Tranchée de fait** par la clôture D6-C3 (option C3 acceptée 2026-12-25, intégrée `1a63663`) ; entérinement formel non consigné | Marquée « instruite de fait » dans `docs/MASTER-REFERENCE.md` §5 et §5bis, et `docs/IMPLEMENTATION-TRACKING.md` (ligne D6 + note sous le tableau V2.2) |
| DEC-05 (exécution privilégiée des commandes credentials) | Décision propriétaire du 2026-11-21, consignée `docs/MASTER-REFERENCE.md` §5 ; CRED-01 implémenté et accepté avec réserves | Partiellement tranchée (non entièrement clôturée) | Non modifiée (bloc DEC-05 `docs/IMPLEMENTATION-TRACKING.md` inchangé) |
| DEC-06 (SSH : catalogue ou `--dict` seul) | Plan V2.2 (CRED-02) | Constatée « conforme à T22, sans ticket » (CRED-02) | Non modifiée |
| DEC-07 (port `info` CONFIRMED dans le score global, SCO-02) | Plan V2.2 ; décision enregistrée par le propriétaire sur branche `sco-02/dec-07-closure-01` (`89cd894`, 2026-12-25), **non intégrée à `a4-arena`** | **Approuvée — Option A (statu quo), 2026-12-25** | Enregistrée dans `docs/MASTER-REFERENCE.md` §5bis (sous-section « Décisions instruites par le propriétaire ») et `docs/IMPLEMENTATION-TRACKING.md` (ligne SCO-02 du tableau V2.2 + note sous le tableau), **avec référence explicite à la branche non intégrée** ; aucune décision n'est inventée |
| DEC-08 (risque voulu ou non, SCO-03) | Plan V2.2 ; SCO-03 clôturé avec réserves (2026-12-25) indépendamment de DEC-08 | **Non instruite** (le ticket SCO-03 est clos avec réserves ; la question DEC-08 elle-même reste sans décision propriétaire formelle) | Conservée « non instruite » dans `docs/MASTER-REFERENCE.md` §5bis (avec note : SCO-03 clôturé indépendamment de DEC-08) et `docs/IMPLEMENTATION-TRACKING.md` |
| DEC-09 (distinction CVSS / `risk_score`, SCO-01) | Plan V2.2 ; décision enregistrée par le propriétaire sur branche `sco-01/dec-09-final-closure-01` (`32cc5b6`, 2026-12-25), **non intégrée à `a4-arena`** | **Approuvée, 2026-12-25** (diagnostic `NOT REPRODUCED`, aucun correctif requis) | Enregistrée dans `docs/MASTER-REFERENCE.md` §5bis et `docs/IMPLEMENTATION-TRACKING.md` (ligne SCO-01 du tableau V2.2), avec référence explicite à la branche non intégrée |
| DEC-10 (réseau `192.168.57.0/24`, NET-01) | Plan V2.2 (C-1 / NET-01) | **Non reproduit, sans ticket de code** (constat propriétaire, hors code) | Non modifiée (cohérente avec `docs/MASTER-REFERENCE.md` §5 — NET-01) |
| DEC-11 (A2-01 — identifiants courts `FD-XXXXXXXX`) | Plan V2.2 ; décision enregistrée par le propriétaire (Option 1, 2026-12-25) sur les branches `a2-01/dec-11-implementation-01` (intégrée), `a2-01/dec-11-review-01` (non intégrée) et `a2-01/dec-11-final-closure-01` (non intégrée) | **Approuvée — Option 1, 2026-12-25 ; implémentation intégrée à `a4-arena` par le merge `02591f1` (2026-12-26) ; clôture documentaire `PASS WITH RESERVATIONS`** | Retirée de la table « non instruites » ; enregistrée dans la nouvelle sous-section « Décisions instruites par le propriétaire » de `docs/MASTER-REFERENCE.md` §5bis (avec détail complet) ; entrée A2-01 ajoutée dans `docs/IMPLEMENTATION-TRACKING.md` § « Tâches terminées » |
| DEC-12 (timeout OS Nmap, OS-01) | Plan V2.2 ; décision enregistrée par le propriétaire sur la branche `docs/dec-12-closure` (`6bd97d3`, 2026-12-24), **non intégrée à `a4-arena`** | **Clôturée — 2026-12-24** (timeout fixe 60 s, non configurable, réouverture conditionnelle) | Retirée de la table « non instruites » ; enregistrée dans `docs/MASTER-REFERENCE.md` §5bis et dans un nouveau bloc `### DEC-12` de `docs/IMPLEMENTATION-TRACKING.md` (justification, limites, condition de réouverture, références branches OS-01 non fusionnées) |
| DEC-14 (plan TOOL-01) | Plan V2.2 / plan TOOL-01 | **Non instruite** (TOOL-01 intégré mais non accepté globalement ; C26/C28 `OWNER_DECISION_REQUIRED`) | Conservée « non instruite » |
| DEC-16 (formulation du libellé, REP-01) | Plan V2.2 | **Non instruite** (REP-01 intégrée `8ea9ffb` le 2026-12-20, mais la décision DEC-16 proprement dite n'est pas documentée comme approuvée séparément) | Conservée « non instruite » (avec note : REP-01 intégrée) |
| DEC-17 (plan TOOL-01) | Plan V2.2 / plan TOOL-01 | **Non instruite** | Conservée « non instruite » |

**Aucune décision n'a été inventée par cette mission.** Les décisions DEC-07, DEC-09, DEC-11 et DEC-12 proviennent de commits documentaires **du propriétaire** sur des branches de clôture distinctes (vérifiées par `git fetch` + `git show`), et sont citées avec leur référence de branche/commit exacte, le fait qu'elles **ne sont pas intégrées** à `a4-arena` étant explicitement signalé.

### DOC-06 — Inventaire de classification `PUBLIC` / `INTERNAL` / `REVIEW_REQUIRED`

- Inventaire produit dans **`agent-exchange/netlab-docs/NETLAB-DOCUMENTATION-CLASSIFICATION-01-RECONCILIATION-01-PROPOSED.md`** (créé par cette mission) — classification **proposée**, non appliquée ; aucune pièce n'a été déplacée ni supprimée.
- **Données de labo réelle identifiées et signalées** (récapitulatif — détail complet dans l'inventaire) :
  - `agent-exchange/scan-01/` (20 pièces) — adresses réseau privées réelles (`192.168.1.0/24`, `192.168.57.0/24`, `192.168.3.0/24`, `192.168.56.x`, `192.168.122.x`), adresses MAC réelles (captures `UFW BLOCK` dans `SCAN-01-PRIVILEGE-FIREWALL-REVIEW.md`), noms de machines labo (`Mistral`, `Metasploitable`, `Kali`), préfixe labo `192.168.56.` (`SCAN-01-OWNER-VALIDATION-PLAN.md`) → **REVIEW_REQUIRED**.
  - `agent-exchange/scan-sudo/SCAN-SUDO-01-REAL-LINUX-VALIDATION.md` — cible labo réelle (`192.168.57.7`, `vboxnet1`), informations d'environnement (utilisateur `anonymous`, noyau, version Nmap) → **REVIEW_REQUIRED**.
  - `agent-exchange/sentinel-netid-01/CHECKPOINT.md` — chemins de worktree local (`/home/anonymous/sentinelX-sentinel-netid-01`) → **REVIEW_REQUIRED**.
  - Plusieurs pièces de `agent-exchange/integration/`, `agent-exchange/ecc-core-editor-adapters/`, `agent-exchange/SXAG-LOT5-*`, `agent-exchange/sxag-operational-setup/` — chemins locaux (`/home/anonymous/...`, `/tmp/...`), informations de run (identifiants de run, statuts `BLOCKED` conservés) → **REVIEW_REQUIRED** (à examiner individuellement avant toute diffusion publique).
  - `docs/project-reference/historical-references/` (documents historiques) — chemins locaux et états de workspace antérieurs → **REVIEW_REQUIRED**.
- **Données personnelles** : aucun e-mail personnel, numéro de téléphone ou nom de personne (hors l'identifiant GitHub public `GedeonTch`, lien public existant dans `README.md`) n'a été identifié dans `docs/` ou `agent-exchange/` au cours de cette vérification.
- **`VM-LAB-A`** (nom de VM labo, mentionné dans la décision DEC-12, rapport sur la branche `docs/dec-12-closure` non intégrée) : signalé comme donnée à examiner si cette branche est intégrée.

---

## 3. Corrections apportées — synthèse par fichier

| Fichier | Corrections |
|---|---|
| `docs/MASTER-REFERENCE.md` | §2 réécrit (HEAD `982a7fd`, intégrations récentes, `cli.py.rej` absent) ; §5 ligne D6 mise à jour ; §5bis restructuré (table « non instruites » nettoyée, nouvelle sous-section « Décisions instruites par le propriétaire » avec DEC-07/09/11/12 et détails) ; §6.1 étendu (19 nouveaux tickets intégrés/statués) ; §6.2 limité à T22 (T24/T25 retirées) ; §6.3 réécrit (plus aucun ticket « non implémenté ») ; §6.5 réécrit (état au 2026-12-26) ; §6.6 complété (lots L2/L3/4-5 + intégration `a76d9e8` + réserves) ; §9 réserve `whitelisted` → superseded ; §12 réécrit ; en-tête annoté (réconciliation 2026-12-26) |
| `docs/IMPLEMENTATION-TRACKING.md` | En-tête annoté ; bloc « État général » réécrit (HEAD `982a7fd`, liste des intégrations récentes) ; bloc « Ticket actif » réécrit (plus de ticket actif, suivi des réserves TOOL-01) ; bloc « préparation d'intégration TOOL-01 » marquée historique ; tableau V2.2 — lignes REP-01, OS-01/DEC-12, SCO-01/DEC-09, SCO-02/DEC-07, A2-01/DEC-11, CLI-01, TOOL-01, DOC-02 actualisées ; note « Décisions non résolues » réécrite ; section « Tâches terminées » : nouvelles entrées A2-01, NETLAB-SCAN-MODES-01, T24-INTÉGRATION-01 ; section « Tâche en cours » réécrite (dernière clôture = A2-01) ; section T20 réserve réécrite (fusion réalisée) ; section T24 statut réécrit (validé techniquement, intégré, acceptation non prononcée) ; nouveau bloc `### DEC-12` ajouté ; ligne « État de SMB Enumeration » réécrite |
| `agent-exchange/README.md` | Section `sentinel-netid-01` mise à jour (SUPERSEDED + nouvelles pièces) ; sections nouvelles : SENTINEL-NOTIF-01, SENTINEL-MONITOR, A2-01/DEC-11, D6/D6-C3, SCO-03, NETLAB-SCAN-MODES, SCAN-SUDO-01, T20/T24/T25/T23-B/CONFIDENCE-CLI/CLI-UX-01, FINDINGS-LIST-ENRICHMENT-01, VERIFY-01/FINALIZATION, Intégrations A4-ARENA, SXAG/ECC ; nouvelle section « Doublons stricts et rapports concurrents identifiés (aucun fichier supprimé) » ; pied de page remis à jour (2026-12-26) |
| `README.md` | Politique de coffre : « au moins 20 caractères » → « 4 à 1024 caractères (politique assouplie) » |
| `docs/project-reference/README.md` | §D réécrit — `CLAUDE.md` et `AGENTS.md` désormais listés comme points d'entrée **présents** (non « absents ») |
| `agent-exchange/netlab-docs/NETLAB-DOCUMENTATION-CLASSIFICATION-01-RECONCILIATION-01-PROPOSED.md` | **Fichier créé** — inventaire de classification proposé (DOC-06) |
| `agent-exchange/netlab-docs/NETLAB-DOCUMENTATION-RECONCILIATION-01-REPORT.md` | **Fichier créé** — ce rapport de livraison |

---

## 4. Constat de l'audit de gouvernance du 2026-12-03 déjà corrigé avant cette mission

Vérifiés comme **déjà traités** (non repris par cette mission, conformément à l'instruction de ne pas redonner l'audit du 2026-12-03) :

- **C1** (`agent-exchange/` non versionné par Git) : `agent-exchange/` est désormais versionné (148 fichiers suivis par Git sur `a4-arena`) — correction apportée par une mission antérieure (vérifié : `git ls-files agent-exchange | wc -l` = 148 à la base `982a7fd`).
- **C4 / lignes d'autorité obsolètes dans `.cursor/rules/sentinelX.mdc` et `.kiro/steering/sentinelX.md`** : le tableau historique de tickets `#001`–`#020` de `.kiro/steering/sentinelX.md` (§M) est déjà marqué comme ordre historique non normatif, référençant DEC-02 et `docs/IMPLEMENTATION-TRACKING.md` ; vérifié lors de la revue DOC-04, aucune correction supplémentaire nécessaire.
- **`CLAUDE.md` absent** (constat de l'audit) : `CLAUDE.md` est présent et suivi par Git à la base `982a7fd` — correction apportée par une mission antérieure ; la section `D` de `docs/project-reference/README.md` (qui le listait encore comme absent) est corrigée par cette mission (DOC-04).
- **§5bis (index DEC-xx) absent** : présent dans `docs/MASTER-REFERENCE.md` (constaté, non créé par cette mission) — cette mission le réconcilie et l'étend (DEC-07/09/11/12 instruites), sans le créer.
- **Bloc « Ticket actif » absent** : présent dans `docs/IMPLEMENTATION-TRACKING.md` (constaté, non créé par cette mission) — cette mission le réconcilie (TOOL-01 désormais intégré, non plus « en attente de revue PR #6 »).

Les constats C1/C4/`CLAUDE.md`/§5bis/« Ticket actif » de l'audit de 2026-12-03 sont donc **déjà traités ou rendus obsolètes par l'état de `a4-arena` à la base `982a7fd`** ; cette mission ne les redonne pas.

---

## 5. Fichiers modifiés (liste exacte)

1. `docs/MASTER-REFERENCE.md`
2. `docs/IMPLEMENTATION-TRACKING.md`
3. `agent-exchange/README.md`
4. `README.md`
5. `docs/project-reference/README.md`
6. `agent-exchange/netlab-docs/NETLAB-DOCUMENTATION-CLASSIFICATION-01-RECONCILIATION-01-PROPOSED.md` *(nouveau)*
7. `agent-exchange/netlab-docs/NETLAB-DOCUMENTATION-RECONCILIATION-01-REPORT.md` *(nouveau — ce rapport)*

**Aucun autre fichier n'est modifié.** Vérification requise au commit : `git diff --name-only` doit restituer exactement cette liste.

---

## 6. Vérifications documentaires demandées (résultats)

| Vérification | Résultat |
|---|---|
| Liens internes / références de fichiers existants | Vérifié par lecture : les chemins `agent-exchange/...` cités dans `docs/MASTER-REFERENCE.md` et `docs/IMPLEMENTATION-TRACKING.md` existent **sauf** ceux explicitement signalés « chemin non suivi par `a4-arena` au moment de cette réconciliation » (pièces sur branches non intégrées — cf. §F de l'inventaire DOC-06) ; aucun chemin inventé |
| Cohérence MASTER-REFERENCE ↔ IMPLEMENTATION-TRACKING ↔ agent-exchange | Vérifié : statuts A2-01/DEC-11, D6, SCO-03, NETLAB-SCAN-MODES-01, T24, T25, CLI-01, REP-01, SCAN-SUDO-01, FINDINGS-LIST-ENRICHMENT-01, TOOL-01, DEC-07/09/12 cohérents entre les deux documents canoniques et les rapports cités ; aucune contradiction subsistante détectée |
| Anciens SHAs / branches / affirmations obsolètes | §2 de MASTER-REFERENCE (`9034f01`/`3657498`/`db3c25a`) corrigé (`982a7fd`) ; bloc « Ticket actif » de TRACKING (PR #6 `961bcbf` obsolète) corrigé (TOOL-01 intégré `a76d9e8`) ; ligne D6/TRACKING « DEC-04 examinée au moment du ticket » corrigée (clôturée) ; lignes SCO-01/SCO-02/OS-01/A2-01/CLI-01/REP-01/TOOL-01/DOC-02 du tableau V2.2 corrigées ; §6.3 MASTER (T20/SCAN-01/SENTINEL-NOTIF-01/SENTINEL-NETID-01 « non implémentés ») corrigé ; §6.5 MASTER (« aucun ticket autorisé ») corrigé ; §6.6 MASTER (L3 lots 2+ « non autorisé ») complété ; §9 MASTER (réserve `whitelisted`) corrigé (superseded) ; §2 MASTER (`cli.py.rej` absent à cette base) corrigé ; `README.md` (politique coffre 20 caractères) corrigé ; `docs/project-reference/README.md` §D (`CLAUDE.md` « absent ») corrigé |
| Décisions non résolues toujours explicites | ✅ DEC-04 (instruite de fait, entérinement formel non consigné), DEC-08, DEC-14, DEC-16, DEC-17, T24 `Exposure.UNKNOWN`, réserves C26/C28 (SCAN-01 / TOOL-01) — toutes explicitement maintenues comme ouvertes/non tranchées dans `docs/MASTER-REFERENCE.md` §5bis/§6.3/§6.6 et `docs/IMPLEMENTATION-TRACKING.md` (notes sous le tableau V2.2, bloc DEC-12, ligne D6, ligne TOOL-01) |
| Aucune réserve supprimée ni transformée en acceptation | ✅ Toutes les réserves existantes (DTD NON PROUVÉ, C26/C28, D1/Windows, réserve R-09 SCO-03, réserves R1–R5 T24, réserves NETID R1–R3, réserves CLI-01 R1/R2, réserves SCAN-SUDO, réserve A2-01 collision de préfixe) sont **conservées textuellement** ; aucune n'a été « levée » ni transformée en acceptation ; l'acceptation propriétaire n'est **jamais** déduite de la simple présence d'un commit ou d'un test ; les tickets intégrés sans acceptation expresse (T24, CLI-01, REP-01, SCAN-SUDO-01, FINDINGS-LIST-ENRICHMENT-01, TOOL-01 global, NETLAB-SCAN-MODES-01) sont tous explicitement marqués « **acceptation propriétaire non prononcée** » |
| Diff limité aux documents autorisés | ✅ 7 fichiers (5 existants modifiés + 2 nouveaux sous `agent-exchange/netlab-docs/`), aucun code, aucun schéma SQLite, aucun changement fonctionnel, aucune suppression de rapport ou d'historique |

---

## 7. Décisions propriétaire respectées et points nécessitant arbitrage

**Respectées (non réouvertes) :** DEC-02, DEC-03 (Option A), DEC-05 (bloc intouché), D5-B, D1 (DEC-03 Option A), T23-B (5 nouveaux types, `new_port` HIGH, `SERVICE_CHANGED` exclu, ICMP seul jamais preuve d'absence), T22 scope V1 (FTP/SNMP/SSH-password/SMB), T21 critère 7, D3 (gel du tuple OpenCode Desktop 2.5.1 + avenant 2026-12-22), D6 indépendant, A1 (V4, fermeture individuelle, validation XML commune, R7), DQ-01/DQ-02/DQ-SMB/DQ-SMB-share.

**Nouveaux arbitrages / points nécessitant décision du propriétaire (explicitement signalés, non tranchés par cette mission) :**
1. **Intégration des branches de clôture non fusionnées** : `a2-01/dec-11-final-closure-01` (A2-01/DEC-11), `sco-01/dec-09-final-closure-01` (SCO-01/DEC-09), `sco-02/dec-07-closure-01` (SCO-02/DEC-07), `docs/dec-12-closure` (OS-01/DEC-12), `doc-02/impl` (DOC-02) — les décisions y sont déjà consignées par le propriétaire mais les **rapports de clôture correspondants ne sont pas dans l'arbre `a4-arena`** ; à arbitrer : fusion de ces branches (et de leurs rapports) vers `a4-arena`.
2. **DEC-04** : entérinement formel de la tranchement de fait (clôture D6-C3, option C3) — à formaliser si le propriétaire le souhaite.
3. **DEC-08** : reste sans décision propriétaire (SCO-03 clôturé avec réserves indépendamment).
4. **DEC-14, DEC-16, DEC-17** : restent sans décision propriétaire (TOOL-01 global non accepté ; REP-01 intégrée mais DEC-16 proprement non tranchée).
5. **T24 — `Exposure.UNKNOWN`** : contrat `Finding` — à trancher (décision propriétaire requise, mentionnée dans `docs/T24-RECON.md` §Exposition).
6. **TOOL-01 global — C26/C28 (`OWNER_DECISION_REQUIRED`) et mandat L3 (R2.2 + six décisions, limitation VERIFY)** : restants à trancher.
7. **Acceptations propriétaires non prononcées** (T24, CLI-01, REP-01, SCAN-SUDO-01, FINDINGS-LIST-ENRICHMENT-01, TOOL-01 global, NETLAB-SCAN-MODES-01) : à trancher si le propriétaire souhaite formellement les accepter.
8. **OS-01** : partiellement livré, branches non fusionnées, **non accepté** (indépendamment de la clôture de DEC-12) — à trancher.
9. **Classification `PUBLIC` / `INTERNAL` / `REVIEW_REQUIRED`** (DOC-06) : proposition à arbitrer par le propriétaire ; aucune application (déplacement/suppression) n'a été effectuée.
10. **SMB-01** : « acceptation à confirmer » (constat antérieur, conservé) — toujours sans acceptation propriétaire explicite retrouvée.

---

## 8. Résultat final de la vérification de cohérence (DOC-01 → DOC-06)

La cohérence entre `docs/MASTER-REFERENCE.md`, `docs/IMPLEMENTATION-TRACKING.md`, `agent-exchange/README.md` et les rapports cités est **rétablie à la base `982a7fd`** :

- Les statuts de tous les tickets intégrés récents (A2-01, D6, SCO-03, NETLAB-SCAN-MODES-01, T20, T24, T25, SCAN-SUDO-01, CLI-01, REP-01, FINDINGS-LIST-ENRICHMENT-01, TOOL-01, SENTINEL-NOTIF-01, SENTINEL-NETID-01, T23-B silent state, VERIFY-01) sont désormais reflétés de manière cohérente dans les deux documents canoniques, avec la distinction explicite entre **intégration** (toujours vérifiée par `git merge-base --is-ancestor`), **validation technique** (rapport de revue/validation) et **acceptation propriétaire** (non prononcée quand l'est — jamais déduite).
- Les identifiants DEC-xx sont tous traités : instruites (DEC-07, DEC-09, DEC-11, DEC-12 — décisions du propriétaire, sur branches non intégrées, explicitement signalées), tranchées de fait (DEC-04), ou conservées non instruites (DEC-08, DEC-14, DEC-16, DEC-17) — aucune décision inventée.
- L'index `agent-exchange/README.md` est actualisé et consigne les doublons/rapports concurrents (sans suppression) et les chemins de rapports absents de l'arbre `a4-arena` (pièces sur branches non intégrées).
- Les points d'entrée (`AGENTS.md`, `CLAUDE.md`, `README.md`, `.cursor/rules/sentinelX.mdc`, `.kiro/steering/sentinelX.md`, `docs/project-reference/README.md`) sont cohérents ; les 2 incohérences détectées (politique de coffre dans `README.md`, `CLAUDE.md` « absent » dans `docs/project-reference/README.md` §D) sont corrigées.
- L'inventaire `PUBLIC`/`INTERNAL`/`REVIEW_REQUIRED` (DOC-06) est produit comme **proposition** ; les données de labo réelle (adresses réseau privées, MAC, noms de machines labo, chemins locaux, informations d'environnement) sont signalées sans aucune diffusion nouvelle ni modification de fichier concerné.

---

## 9. Verdict final

**`PASS WITH RESERVAS`** — réconciliation documentaire réussie sur `a4-arena` `982a7fd` ; corrections ciblées et vérifiables ; aucune décision inventée, aucune réserve supprimée ou transformée en acceptation.

**Réserves / points restant à l'arbitrage du propriétaire (non bloquants pour la livraison de ce rapport, mais à trancher séparément) :**
- Fusion (ou non) des branches de clôture non intégrées (DEC-07/09/11/12, DOC-02) vers `a4-arena` — décision du propriétaire.
- DEC-04 (entérinement formel), DEC-08, DEC-14, DEC-16, DEC-17 — décisions non prononcées.
- T24 `Exposure.UNKNOWN` ; TOOL-01 global (C26/C28, mandat L3) ; acceptations non prononcées (T24, CLI-01, REP-01, SCAN-SUDO-01, FINDINGS-LIST-ENRICHMENT-01, NETLAB-SCAN-MODES-01, TOOL-01 global) ; OS-01 non accepté ; SMB-01 « acceptation à confirmer ».
- Classification `PUBLIC`/`INTERNAL`/`REVIEW_REQUIRED` (DOC-06) : proposition à arbitrer ; aucune application effectuée.

Aucune de ces réserves n'est corrigée par cette mission documentaire (strictement hors périmètre : aucun code, aucun schéma, aucune décision inventée, aucune suppression).

---

*Fichier publié dans le cadre de la mission NETLAB-DOCUMENTATION-RECONCILIATION-01, branche `docs/netlab-reconciliation-01`, base `origin/a4-arena` `982a7fd`. Publication de cette livraison limitée à `origin/docs/netlab-reconciliation-01` ; aucune fusion vers `a4-arena` ni vers `main`.*
