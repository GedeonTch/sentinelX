# agent-exchange — Index des communications et archives

**Nature :** coffre de communication entre agents. Pas un journal d'activité, pas un suivi de tickets.

**Correspondance de chemin** : le protocole de routage des agents, anciennement `agent-exchange/SENTINELX-AGENT-ROUTING-ARCHITECTURE.md`, réside désormais dans `docs/SENTINELX-AGENT-ROUTING-ARCHITECTURE.md` (chemin canonique).

**Règles** :
1. Ce dossier ne se substitue jamais à `docs/IMPLEMENTATION-TRACKING.md` pour l'état des tickets.
2. Un document `COMPLETED` ne se modifie plus ; toute correction produit un addendum ou une révision (`-R2`), et l'ancien passe `SUPERSEDED` avec pointeur.
3. Un document `SUPERSEDED` a toujours un successeur nommé.
4. L'autorité produit reste `docs/MASTER-REFERENCE.md` ; aucune pièce de ce dossier ne prend cette autorité, sauf si elle reproduit une décision propriétaire dont la source canonique est `MASTER-REFERENCE` §5.

---

## Gouvernance documentaire

| Pièce | Type | Statut | Date | Autorité | Remplace / remplacé par |
|---|---|---|---|---|---|
| `PROJECT-DOCUMENTATION-GOVERNANCE-AUDIT.md` | AUDIT | COMPLETED | 2026-12-03 | aucune | — |
| `PROJECT-DOCUMENTATION-GOVERNANCE-RESOLUTION-PLAN.md` | PLAN | COMPLETED | 2026-12-03 | aucune — VALIDATED_WITH_PATCHES par GPT-6.2 Sol | — |
| ~~`SENTINELX-AGENT-ROUTING-ARCHITECTURE.md`~~ | PLAN | SUPERSEDED | 2026-11-29 | — | **déplacé vers `docs/SENTINELX-AGENT-ROUTING-ARCHITECTURE.md`** (chemin canonique, 2026-12-04) |

---

## TOOL-01 — Architecture et référentiels

| Pièce | Type | Statut | Date | Autorité | Remplace / remplacé par |
|---|---|---|---|---|---|
| `tool-01/TOOL-01-ARCHITECTURE-PROPOSAL.md` | PLAN | SUPERSEDED | — | aucune | → V2 |
| `tool-01/TOOL-01-ARCHITECTURE-PROPOSAL-V2.md` | PLAN | SUPERSEDED | — | aucune | → V2.1 |
| `tool-01/TOOL-01-ARCHITECTURE-PROPOSAL-V2.1.md` | PLAN | COMPLETED | — | aucune — référentiel V2.1 (SHA `27105a…`) | — |
| `tool-01/TOOL-01-V1-TO-V2-CHANGELOG.md` | NOTE | COMPLETED | — | aucune | — |
| `tool-01/TOOL-01-V2-TO-V2.1-CHANGELOG.md` | NOTE | COMPLETED | — | aucune | — |
| `tool-01/TOOL-01-V2.1-OWNER-SUMMARY.md` | NOTE | COMPLETED | — | aucune | — |
| `tool-01/TOOL-01-V2.1-REVIEW-RESPONSE-MATRIX.md` | REVIEW | COMPLETED | — | aucune | — |
| `tool-01/TOOL-01-REVIEW-RESPONSE-MATRIX.md` | REVIEW | SUPERSEDED | — | aucune | → V2.1-REVIEW-RESPONSE-MATRIX |
| `tool-01/TOOL-01-ANTIGRAVITY-REVIEW-V2.md` | REVIEW | COMPLETED | — | aucune | — |

---

## TOOL-01 — Plans et décisions par lot

| Pièce | Type | Statut | Date | Autorité | Remplace / remplacé par |
|---|---|---|---|---|---|
| `tool-01/TOOL-01-L1-IMPLEMENTATION-PLAN.md` | PLAN | SUPERSEDED | — | aucune | → livraisons L1 |
| `tool-01/TOOL-01-L1-OWNER-DECISIONS.md` | DECISIONS | COMPLETED | — | aucune — arbitrages A.1–A.7 (A.2/A.4 couverts ; A.1/A.3/A.5/A.6/A.7 ouverts) | — |
| `tool-01/TOOL-01-L2-IMPLEMENTATION-PLAN.md` | PLAN | SUPERSEDED | — | aucune | → livraisons L2 |
| `tool-01/TOOL-01-L3-IMPLEMENTATION-PLAN.md` | PLAN | OPEN | 2026-11-29 | aucune — L3 non autorisé (C26/C27/C28 ouverts) | — |
| `tool-01/TOOL-01-L3-IMPLEMENTATION-DECISIONS.md` | DECISIONS | OPEN | — | aucune — six contrats internes ; décision propriétaire requise | — |
| `tool-01/TOOL-01-L3-LOT-2-IMPLEMENTATION-SPEC.md` | SPEC | OPEN | 2026-12-03 | aucune — spécification technique, non autorisée | — |

---

## TOOL-01 — Livraisons

| Pièce | Type | Statut | Date | Autorité | Remplace / remplacé par |
|---|---|---|---|---|---|
| `tool-01/TOOL-01-L0-HANDOFF-DELIVERY.md` | DELIVERY | COMPLETED | — | aucune | — |
| `tool-01/TOOL-01-L0-IMPLEMENTATION-STATE.md` | NOTE | COMPLETED | — | aucune | — |
| `tool-01/TOOL-01-L1-HANDOFF-DELIVERY.md` | DELIVERY | SUPERSEDED | — | aucune — doublon SHA de L1-IMPLEMENTATION-DELIVERY | → TOOL-01-L1-IMPLEMENTATION-DELIVERY.md |
| `tool-01/TOOL-01-L1-IMPLEMENTATION-DELIVERY.md` | DELIVERY | COMPLETED | — | aucune — livraison canonique L1 | — |
| `tool-01/TOOL-01-L1-IMPLEMENTATION_DELIVERY.md` | DELIVERY | SUPERSEDED | — | aucune — quasi-doublon (1 ligne diffère ; empreintes auto-référentielles invérifiables) | → TOOL-01-L1-IMPLEMENTATION-DELIVERY.md |
| `tool-01/TOOL-01-L2-HANDOFF_DELIVERY.md` | DELIVERY | SUPERSEDED | — | aucune — doublon SHA de L2-IMPLEMENTATION_DELIVERY | → TOOL-01-L2-IMPLEMENTATION_DELIVERY.md |
| `tool-01/TOOL-01-L2-IMPLEMENTATION_DELIVERY.md` | DELIVERY | COMPLETED | — | aucune — livraison canonique L2 | — |

---

## TOOL-01 — Audits L3

| Pièce | Type | Statut | Date | Autorité | Remplace / remplacé par |
|---|---|---|---|---|---|
| `tool-01/TOOL-01-L3-AUDIT-Freebuff.md` | AUDIT | SUPERSEDED | — | aucune | → R2.2 |
| `tool-01/TOOL-01-L3-AUDIT-Freebuff-3.3-CLEAN.md` | AUDIT | SUPERSEDED | — | aucune | → R2.2 |
| `tool-01/TOOL-01-L3-AUDIT-Freebuff-3.3-CLEAN-R1.md` | AUDIT | SUPERSEDED | — | aucune | → R2.2 |
| `tool-01/TOOL-01-L3-AUDIT-Freebuff-3.3-CLEAN-R2.md` | AUDIT | SUPERSEDED | — | aucune | → R2.2 |
| `tool-01/TOOL-01-L3-AUDIT-Freebuff-3.3-CLEAN-R2.1.md` | AUDIT | SUPERSEDED | — | aucune | → R2.2 |
| `tool-01/TOOL-01-L3-AUDIT-Freebuff-3.3-CLEAN-R2.2.md` | AUDIT | COMPLETED | 2026-11-29 | aucune — variante de référence L3 | — |
| `tool-01/TOOL-01-L3-ARCHITECTURE-TARGETED-AUDIT.md` | AUDIT | COMPLETED | 2026-12-03 | aucune — audit ciblé lot 2, périmètre distinct | — |
| `tool-01/TOOL-01-PRIVILEGE-LAUNCH-AUDIT.md` | AUDIT | COMPLETED | — | aucune — cité dans TRACKING | — |
| `tool-01/TOOL-01-NETWORK-ID-STABILITY-ADDENDUM.md` | NOTE | COMPLETED | — | aucune — cité dans TRACKING | — |

---

## SCAN-01 — Preuves de terrain et revues

| Pièce | Type | Statut | Date | Autorité |
|---|---|---|---|---|
| `scan-01/AGENT-EXCHANGE.md` | NOTE | OPEN | 2026-11-27 | aucune — note de coordination |
| `scan-01/ANTIGRAVITY-REVIEW.md` | REVIEW | COMPLETED | 2026-11-27 | aucune |
| `scan-01/CROSS-REVIEW.md` | REVIEW | COMPLETED | 2026-11-27 | aucune |
| `scan-01/SCAN-01-A01-A02-SENTINELX-192.168.1.213-20261127.md` | AUDIT | COMPLETED | 2026-11-27 | aucune |
| `scan-01/SCAN-01-A05-LOCAL-20261126.md` | AUDIT | COMPLETED | 2026-11-26 | aucune |
| `scan-01/SCAN-01-A05-REASSESS-20261126.md` | AUDIT | COMPLETED | 2026-11-26 | aucune |
| `scan-01/SCAN-01-ARP-DISCOVERY-192.168.1.0-20261127.md` | AUDIT | COMPLETED | 2026-11-27 | aucune |
| `scan-01/SCAN-01-AUDIT-FIABILITE-PREUVES-20261127.md` | AUDIT | COMPLETED | 2026-11-27 | aucune |
| `scan-01/SCAN-01-BILAN-SCENARIOS-A-H-20261127.md` | AUDIT | COMPLETED | 2026-11-27 | aucune |
| `scan-01/SCAN-01-CONSOLIDATION-DEFAUTS-CONFIRMES-20261127.md` | AUDIT | COMPLETED | 2026-11-27 | aucune |
| `scan-01/SCAN-01-HOST-INVENTORY-ADDENDUM.md` | NOTE | COMPLETED | 2026-11-27 | aucune |
| `scan-01/SCAN-01-HOST-READINESS.md` | NOTE | COMPLETED | 2026-11-27 | aucune |
| `scan-01/SCAN-01-LAB-INVENTORY_Mistral.md` | NOTE | COMPLETED | 2026-11-27 | aucune — données réseau privé (plan d'adressage local) |
| `scan-01/SCAN-01-OWNER-VALIDATION-PLAN.md` | PLAN | OPEN | 2026-11-27 | aucune |
| `scan-01/SCAN-01-PRIVILEGE-FIREWALL-REVIEW.md` | REVIEW | COMPLETED | 2026-11-27 | aucune |
| `scan-01/SCAN-01-REPRISE-192.168.1.0-20261127.md` | NOTE | COMPLETED | 2026-11-27 | aucune |
| `scan-01/SCAN-01-REPRISE-192.168.3.0-20261126.md` | NOTE | COMPLETED | 2026-11-26 | aucune |
| `scan-01/SCAN-01-SUITE-APRES-A01-A02-20261127.md` | NOTE | COMPLETED | 2026-11-27 | aucune |
| `scan-01/SCAN-01-UDP-DISCOVERY-192.168.1.213-20261127.md` | AUDIT | COMPLETED | 2026-11-27 | aucune |

---

## SENTINEL-NETID-01

| Pièce | Type | Statut | Date | Autorité |
|---|---|---|---|---|
| `sentinel-netid-01/DEEPSEEK-DESIGN.md` | SPEC | SUPERSEDED | — | aucune — proposition non approuvée à l'époque ; l'implémentation est désormais livrée et intégrée (voir `sentinel-netid-01/IMPLEMENTATION-REPORT.md`) |
| `sentinel-netid-01/CHECKPOINT.md` | NOTE | COMPLETED | 2026-12-20 | aucune — checkpoint de travail (v2) |
| `sentinel-netid-01/SENTINEL-NETID-01-IMPLEMENTATION-REPORT.md` | REPORT | COMPLETED | 2026-12-20 | aucune — verdict technique initial `PARTIAL` (préservé) ; intégration avec réserves acceptées par le propriétaire (merge `c2f6f4b`), voir `integration/A4-ARENA-NETID-CLIUX-INTEGRATION-REPORT.md` |

---

## SENTINEL-NOTIF-01

| Pièce | Type | Statut | Date | Autorité |
|---|---|---|---|---|
| `sentinel-notif-01/SENTINEL-NOTIF-01-IMPLEMENTATION-SPEC.md` | SPEC | COMPLETED | 2026-12-05 | aucune — implémenté et accepté par le propriétaire le 2026-12-05 (commit `9321143`) ; mise à jour après livraison, non plus une proposition |

---

## SENTINEL-MONITOR — Conception de l'usage de `sudo` (étude)

| Pièce | Type | Statut | Date | Autorité |
|---|---|---|---|---|
| `sentinel-monitor/SENTINEL-MONITOR-DISCOVERY-SUDO-DESIGN-01-REPORT.md` | DESIGN | COMPLETED | 2026-12-23 | aucune — étude de conception read-only, aucun code, aucune décision approuvée |

---

## A2-01 / DEC-11 — Identifiants courts `FD-XXXXXXXX` pour Findings

| Pièce | Type | Statut | Date | Autorité |
|---|---|---|---|---|
| `a2-01/A2-01-DEC-11-IMPLEMENTATION-01-REPORT.md` | REPORT | COMPLETED | 2026-12-25 | aucune — implémentation DEC-11 Option 1 (`9c8953b`), intégrée à `a4-arena` par le merge `02591f1` (2026-12-26) ; verdict `PASS WITH RESERVATIONS` ; clôture documentaire par le propriétaire sur la branche `a2-01/dec-11-final-closure-01` (commit `ec10707`, **non intégrée à `a4-arena`**) |

---

## D6 / D6-C3 — Politique des ports filtrés (option C3)

| Pièce | Type | Statut | Date | Autorité |
|---|---|---|---|---|
| `d6/D6-C3-IMPLEMENTATION-01-REPORT.md` | REPORT | COMPLETED | 2026-12-24 | aucune — implémentation option C3 |
| `d6/D6-C3-FINAL-CLOSURE-01-REPORT.md` | CLOSURE | COMPLETED | 2026-12-25 | décision propriétaire — `CLOSED — PASS` (acceptation approuvée le 2026-12-25) |
| `d6/D6-C3-FINAL-INTEGRATION-REPORT.md` | REPORT | COMPLETED | 2026-12-25 | aucune — intégration à `a4-arena` par le merge `1a63663` |

---

## SCO-03 — Ports 512–514 (DEC-08)

| Pièce | Type | Statut | Date | Autorité |
|---|---|---|---|---|
| `sco-03/SCO-03-PORTS-KB-COVERAGE-IMPROVEMENT-01-REPORT.md` | REPORT | COMPLETED | 2026-12 | aucune — amélioration KB (29→72 entrées) |
| `sco-03/SCO-03-REVIEW-CORRECTIONS-01-REPORT.md` | REPORT | COMPLETED | 2026-12 | aucune — corrections après revue |
| `sco-03/SCO-03-REVIEW-CORRECTIONS-VERIFICATION-02-REPORT.md` | REVIEW | COMPLETED | 2026-12 | aucune — contre-vérification indépendante `PASS` |
| `sco-03/SCO-03-FINAL-CLOSURE-REPORT.md` | CLOSURE | COMPLETED | 2026-12-25 | aucune — `CLOSED — PASS WITH RESERVATIONS` ; intégré à `a4-arena` (merge `3621e35`) ; réserve R-09 conservée (KB non branchée sur le pipeline de production) |

---

## NETLAB-SCAN-MODES — Modes `--services` / `--os` et `auto_scan`

| Pièce | Type | Statut | Date | Autorité |
|---|---|---|---|---|
| `scan-modes/NETLAB-SCAN-MODES-DESIGN-01-DESIGN.md` | DESIGN | COMPLETED | 2026-12 | aucune |
| `scan-modes/NETLAB-SCAN-MODES-DESIGN-01-REQUIREMENTS.md` | SPEC | COMPLETED | 2026-12 | aucune |
| `scan-modes/NETLAB-SCAN-MODES-DESIGN-01-TASKS.md` | PLAN | COMPLETED | 2026-12 | aucune |
| `scan-modes/NETLAB-SCAN-MODES-IMPL-01-CODE-REVIEW.md` | REVIEW | COMPLETED | 2026-12 | aucune — verdict `APPROVED` |
| `scan-modes/code-review.json` | REVIEW | COMPLETED | 2026-12 | aucune — artefact de revue (`verdict: APPROVED`) |
| `scan-modes/NETLAB-SCAN-MODES-FINAL-INTEGRATION-REPORT.md` | CLOSURE | COMPLETED | 2026-12-25 | aucune — `CLOSED — PASS WITH RESERVATIONS` ; intégré à `a4-arena` (merge `02666af`) |

---

## SCAN-SUDO-01 — Élévation de privilèges ciblée pour `nmap`

| Pièce | Type | Statut | Date | Autorité |
|---|---|---|---|---|
| `scan-sudo/SCAN-SUDO-01-REPORT.md` | REPORT | COMPLETED | 2026-12-20 | aucune — livraison ; le rapport indique « non intégré » à sa date de rédaction (état antérieur à l'intégration `6c0b746`, à ne pas confondre avec l'état courant) |
| `scan-sudo/SCAN-SUDO-01-INDEPENDENT-REVIEW.md` | REVIEW | COMPLETED | 2026-12-20 | aucune — revue indépendante initiale (verdict `FAIL`), corrigée par le commit `632402b` |
| `scan-sudo/SCAN-SUDO-01-REAL-LINUX-VALIDATION.md` | REVIEW | COMPLETED | 2026-12-20 | aucune — validation réelle Linux/Tty, lève la réserve `[MOCK]` |
| `scan-sudo/SCAN-SUDO-01-CHECKPOINTS.md` | NOTE | COMPLETED | 2026-12-20 | aucune — checkpoints Shared Memory |
| Intégration | — | COMPLETED | 2026-12-20 | merge `6c0b746` dans `a4-arena` ; verdict final `PASS` ; réserves non bloquantes (3e passe Copilot non rejouée) ; acceptation propriétaire non prononcée |

---

## T20 / T24 / T25 / T23-B / CONFIDENCE-CLI / CLI-UX-01

| Pièce | Type | Statut | Date | Autorité |
|---|---|---|---|---|
| `t20/T20-IMPLEMENTATION-REPORT.md` | REPORT | COMPLETED | 2026-12 | aucune |
| `t20/T20-INDEPENDENT-REVIEW-AND-FINALIZATION.md` | REVIEW | COMPLETED | 2026-12-18 | aucune — contre-revue indépendante `PASS` (13+ critères) ; intégration à `a4-arena` par le merge `23a8d04` (2026-12-20) |
| `t24/T24-VALIDATION-REPORT.md` | REVIEW | COMPLETED | 2026-12-18 | aucune — validation technique `PASS WITH RESERVATIONS` (177 tests) ; intégration à `a4-arena` par le merge `c7ed823` (2026-12-21) ; acceptation propriétaire non prononcée |
| `t25/T25-VALIDATION-REPORT.md` | REVIEW | COMPLETED | 2026-12-06 | aucune — validation `PASS WITH RESERVATIONS` ; acceptée par le propriétaire le 2026-12-06 |
| `t23-b-silent-event-state/T23-B-SILENT-EVENT-STATE-REPORT.md` | REPORT | COMPLETED | 2026-12-24 | aucune — intégration à `a4-arena` par le merge `d9509ab` ; verdict `PASS` |
| `confidence-cli/CONFIDENCE-CLI-FINAL-REVIEW.md` | REVIEW | COMPLETED | 2026-12-17 | aucune — contre-revue `PASS` |
| `confidence-cli/CONFIDENCE-CLI-INTEGRATION-REPORT.md` | REPORT | COMPLETED | 2026-12-17 | aucune — acceptation propriétaire le 2026-12-17 ; intégration `85870ac`/`7fe08ed` |
| `cli-ux-01/CLI-UX-01-IMPLEMENTATION-PLAN.md` | PLAN | COMPLETED | 2026-12 | aucune |
| `cli-ux-01/CLI-UX-01-IMPLEMENTATION-REPORT.md` | REPORT | COMPLETED | 2026-12 | aucune |
| `cli-ux-01/CLI-UX-01-B-CLOSURE-REPORT.md` | REPORT | COMPLETED | 2026-12 | aucune |
| `cli-ux-01/CLI-UX-01-B-FINAL-POLISH-REPORT.md` | REPORT | COMPLETED | 2026-12 | aucune |
| `cli-ux-01/CLI-UX-01-PLAN-INTEGRATION-REPORT.md` | REPORT | COMPLETED | 2026-12 | aucune |
| Intégration CLI-UX-01-B | — | COMPLETED | 2026-12 | merge `6d051a4` dans `a4-arena` ; `CLOSED` ; réserves préexistantes (2 tests Rich progress sous Rich 15.0.0) |

---

## FINDINGS-LIST-ENRICHMENT-01

| Pièce | Type | Statut | Date | Autorité |
|---|---|---|---|---|
| `findings-list-enrichment-01/FINDINGS-LIST-ENRICHMENT-01-REPORT.md` | REPORT | COMPLETED | 2026-12-20 | aucune — livraison initiale |
| `findings-list-enrichment-01/FINDINGS-LIST-ENRICHMENT-01-CORRECTION-REPORT.md` | REPORT | COMPLETED | 2026-12-20 | aucune — corrections après revue indépendante initiale `FAIL` |
| `findings-list-enrichment-01/FINDINGS-LIST-ENRICHMENT-01-FINAL-REVIEW.md` | REVIEW | COMPLETED | 2026-12-20 | aucune — revue finale `PASS` ; intégration à `a4-arena` par le merge `70fcf95` (2026-12-20) ; acceptation propriétaire non prononcée |

---

## VERIFY-01 / FINALIZATION

| Pièce | Type | Statut | Date | Autorité |
|---|---|---|---|---|
| `verify-01/VERIFY-01-IMPLEMENTATION-01-REPORT.md` | REPORT | COMPLETED | 2026-12 | aucune |
| `verify-01/VERIFY-01-CLOSURE-PROOF-FIX-01-REPORT.md` | REPORT | COMPLETED | 2026-12 | aucune |
| `verify-01/VERIFY-01-CLOSURE-PROOF-FIX-VERIFICATION-01-REPORT.md` | REVIEW | COMPLETED | 2026-12 | aucune — contre-vérification indépendante `PASS WITH RESERVATIONS` |
| `verify-01/VERIFY-01-FINAL-CLOSURE-REPORT.md` | CLOSURE | COMPLETED | 2026-12 | aucune — `CLOSED — PASS WITH RESERVATIONS` |
| `finalization/SENTINELX-VERIFY01-SCO03-FINALIZATION-01-REPORT.md` | REPORT | COMPLETED | 2026-12-25 | aucune — finalisation conjointe VERIFY-01 + SCO-03 (VERIFY-01 `CLOSED — PASS WITH RESERVATIONS` ; SCO-03 `CLOSED — PASS WITH RESERVATIONS`, intégré `3621e35`) |

---

## Intégrations A4-ARENA (rapports consolidés)

| Pièce | Type | Statut | Date | Autorité |
|---|---|---|---|---|
| `integration/A4-ARENA-PASS-BRANCHES-INTEGRATION-REPORT.md` | REPORT | COMPLETED | 2026-12-21 | aucune — consolidation des branches `PASS`/`PASS WITH RESERVATIONS` : REP-01, FINDINGS-LIST-ENRICHMENT-01, CLI-01, SCAN-SUDO-01, SCAN-01 Lots 1–3 (intégrées `8ea9ffb`/`70fcf95`/`5f21969`/`6c0b746`/`8ae0a85`) ; SENTINEL-NETID-01 et TOOL-01 explicitement exclus de cette mission |
| `integration/A4-ARENA-NETID-CLIUX-INTEGRATION-REPORT.md` | REPORT | COMPLETED | 2026-12 | aucune — intégration SENTINEL-NETID-01 (`c2f6f4b`) + CLI-UX-01-B (`6d051a4`) avec réserves |
| `integration/NETID-CLIUX-FINAL-CLOSURE-REPORT.md` | CLOSURE | COMPLETED | 2026-12 | aucune — clôture finale NETID + CLI-UX-01-B |
| `integration/FINAL-DOCUMENTATION-CLEANUP-REPORT.md` | REPORT | COMPLETED | 2026-12 | aucune — harmonisation documentaire post-intégration |
| `integration/T24-INTEGRATION-REPORT.md` | REPORT | COMPLETED | 2026-12-21 | aucune — intégration de la validation T24 (merge `c7ed823`) |
| `integration/TOOL-01-FINAL-INTEGRATION-REPORT.md` | REPORT | COMPLETED | 2026-12-22 | aucune — intégration finale TOOL-01 (merge `a76d9e8`) ; **réserves maintenues** (DTD NON PROUVÉ, C26/C28 `OWNER_DECISION_REQUIRED`, D1/Windows `[LAB]/[DEFERRED]`, revue externe non réalisée, aucun scan réel) ; TOOL-01 global non accepté |

---

## Doublons stricts et rapports concurrents identifiés (aucun fichier supprimé)

| Doublon / rapport concurrent | Description |
|---|---|
| `tool-01/TOOL-01-L1-HANDOFF-DELIVERY.md` ↔ `tool-01/TOOL-01-L1-IMPLEMENTATION-DELIVERY.md` | Doublon SHA strict (mêmes contenus) ; le premier est `SUPERSEDED`, le second est la livraison canonique |
| `tool-01/TOOL-01-L2-HANDOFF_DELIVERY.md` ↔ `tool-01/TOOL-01-L2-IMPLEMENTATION_DELIVERY.md` | Doublon SHA strict (mêmes contenus) ; le premier est `SUPERSEDED`, le second est la livraison canonique |
| `scan-01/ANTIGRAVITY-REVIEW.md` ↔ `scan-01/CROSS-REVIEW.md` ↔ `scan-01/SCAN-01-GLOBAL-INDEPENDENT-REVIEW-GLM53.md` | Revues concurrentes de SCAN-01 (différents reviseurs/étapes) ; toutes conservées |
| `a2-01/A2-01-DEC-11-IMPLEMENTATION-01-REPORT.md` ↔ clôture sur branche `a2-01/dec-11-final-closure-01` | Rapport d'implémentation présent dans le dépôt `a4-arena` ; le rapport de clôture (`ec10707`) et le rapport de revue (`7fab22a`) résident sur des branches **non intégrées** à `a4-arena` au moment de cette réconciliation — chemins `agent-exchange/a2-01/A2-01-DEC-11-IMPLEMENTATION-REVIEW-01-REPORT.md` (revue) et `agent-exchange/a2-01/A2-01-DEC-11-FINAL-CLOSURE-01-REPORT.md` (clôture) **non présents** dans l'arbre `a4-arena` |
| `scan-sudo/SCAN-SUDO-01-REPORT.md` (état « non intégré ») ↔ intégration `6c0b746` | Le rapport de livraison indique « non intégré » à sa date de rédaction ; l'intégration a eu lieu par la suite (rapport d'intégration consolidé `integration/A4-ARENA-PASS-BRANCHES-INTEGRATION-REPORT.md`) — à ne pas confondre les deux états |
| Chemins référencés mais **absents** de l'arbre `a4-arena` (chemins sur branches non intégrées) : `agent-exchange/rep-01/REP-01-REPORT.md`, `agent-exchange/cli-01/CLI-01-REPORT.md`, `agent-exchange/FOUR-TICKETS-GLOBAL-REPORT.md`, `agent-exchange/a2-02/A2-02-REPORT.md`, `agent-exchange/cred-03/CRED-03-REPORT.md`, `agent-exchange/sco-01/SCO-01-DEC-09-FINAL-CLOSURE-01-REPORT.md`, `agent-exchange/sco-02/SCO-02-DEC-07-CLOSURE-01-REPORT.md`, `agent-exchange/os-01/` | Référence dans les rapports d'intégration et de clôture DEC mais non suivies par le dépôt `a4-arena` ; à réintégrer si le propriétaire autorise la fusion des branches de clôture correspondantes |

---

## CVE-SAFETY-01

| Pièce | Type | Statut | Date | Autorité |
|---|---|---|---|---|
| `CVE-SAFETY-01-PHASE1-FREEBUFF-DELIVERY.md` | DELIVERY | COMPLETED | 2026-12-16 | aucune — livraison Phase 1 |
| `CVE-SAFETY-01-PHASE2-FREEBUFF-DELIVERY.md` | DELIVERY | COMPLETED | 2026-12-16 | aucune — livraison Phase 2A (PARTIAL close by 2B) |
| `CVE-SAFETY-01-PHASE2B-FREEBUFF-IMPLEMENTATION.md` | DELIVERY | COMPLETED | 2026-12-16 | aucune — livraison Phase 2B |
| `CVE-SAFETY-01-PHASE3-FREEBUFF-IMPLEMENTATION.md` | DELIVERY | COMPLETED | 2026-12-16 | aucune — livraison Phase 3 |
| `CVE-SAFETY-01-GLOBAL-COUNTER-REVIEW-DEEPSEEK.md` | REVIEW | COMPLETED | 2026-12-17 | aucune — contre-revue indépendante, verdict PASS WITH RESERVATIONS |
| `CVE-SAFETY-01-OWNER-CLOSURE.md` | CLOSURE | COMPLETED | 2026-12-17 | décision propriétaire — `CLOSED WITH RESERVATIONS` |
| `SENTINELX-CVE-CLOSE-INTEGRATE-CLEANUP-01-REPORT.md` | REPORT | COMPLETED | 2026-12-17 | aucune — rapport de mission (clôture, intégration, nettoyage) |

## SXAG / ECC — Rapports et contrats (voir `docs/IMPLEMENTATION-TRACKING.md` § SXAG pour les statuts de lots)

| Pièce | Type | Statut | Date | Autorité |
|---|---|---|---|---|
| `SXAG-LOT5-BLOCKED-RECONCILIATION.md` | NOTE | COMPLETED | 2026-12-17 | aucune — réconciliation du lot 5, `BLOCKED` |
| `SXAG-LOT5-C06-FINAL-EXECUTION-PREPARATION.md` | REPORT | COMPLETED | 2026-12-17 | aucune — préparation de l'exécution C06 (scénario non exécuté par l'agent) |
| `SXAG-LOT5-C06-PREEXISTING-COMPONENTS-INVESTIGATION.md` | REPORT | COMPLETED | 2026-12-17 | aucune — investigation en lecture seule |
| `SXAG-LOT5-C06-PRIVILEGED-SCRIPT.md` | NOTE | COMPLETED | 2026-12-16 | aucune — script préparé et validé statiquement, non exécuté |
| `SXAG-LOT5-C06-RUN-48BCECA-ANALYSIS.md` | REPORT | COMPLETED | 2026-12-17 | aucune — analyse du run C06 `48bcecae` (`EXPECTED NEGATIVE DETECTION`) |
| `SXAG-LOT5-DESKTOP-2.5.1-DELIVERY.md` | DELIVERY | COMPLETED | 2026-12-16 | aucune — livraison technique `PARTIAL`, non activée |
| `SXAG-LOT5-DESKTOP-2.5.1-VALIDATION.md` | REVIEW | COMPLETED | 2026-12-16 | aucune — validation réelle `PARTIAL`, preuves `FUNCTIONAL` |
| `SXAG-OPENCODE-NATIVE-SKILLS-IMPLEMENTATION.md` | REPORT | COMPLETED | 2026-12-17 | aucune — mission `SXAG-OPENCODE-SKILLS-01` |
| `SXAG-OPENCODE-OPERATIONAL-INTEGRATION-01-REPORT.md` | REPORT | COMPLETED | 2026-12-20 | aucune — mission `SXAG-OPENCODE-OPERATIONAL-INTEGRATION-01` |
| `SXAG-TASK-ROUTER-01-REPORT.md` | REPORT | COMPLETED | 2026-12-17 | aucune — politique de routage des missions et des agents |
| `ecc-core-editor-adapters/` (18 pièces) | CONTRAT/REPORT/NOTE | COMPLETED | 2026-12 | aucune — statuts des lots et RunResults dans `docs/IMPLEMENTATION-TRACKING.md` § SXAG / ECC ; inclut le contrat `ECC-IMPLEMENTATION-CONTRACT-C8.md` (`OWNER APPROVED — A1 APPLIED`), `LOT-4B-CLOSURE-2026-12-17.md` (décision propriétaire `CLOSED WITH RESERVATIONS`), `D3-DESKTOP-FREEZE-2.5.1.md` et avenant `D3-DESKTOP-FREEZE-2.5.1-ADDENDUM-2026-12-22.md` |
| `sxag-agent-architecture/SXAG-OPENCODE-AGENT-ORCHESTRATION-ARCHITECTURE-STUDY-01-REPORT.md` | NOTE | COMPLETED | 2026-12 | aucune — étude de l'orchestration des agents OpenCode |
| `sxag-operational-setup/` (5 pièces) | REPORT/NOTE | COMPLETED | 2026-12-22 | aucune — missions `SXAG-FINAL-UNBLOCK-AND-ACTIVATION-02` et `SXAG-INTEGRATION-FULL-ACTIVATION-01` ; statuts `BLOCKED`/RunResults conservés, aucune activation `FULL` |
| `validation/D2-8-C04-SCOPE-CORRECTION-REPORT.md` | REPORT | COMPLETED | 2026-12 | aucune — correction du périmètre D2-8/C04 (`APPROVED`, zero findings) |

---

*Index mis à jour le 2026-12-26 (réconciliation NETLAB-DOCUMENTATION-RECONCILIATION-01). Toute pièce ajoutée doit recevoir une ligne dans cet index à sa création. L'état opérationnel des tickets fait foi dans `docs/IMPLEMENTATION-TRACKING.md`.*
