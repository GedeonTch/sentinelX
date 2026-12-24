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
| `sentinel-netid-01/DEEPSEEK-DESIGN.md` | SPEC | OPEN | — | aucune — proposition non approuvée |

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

---

## OS-01

| Pièce | Type | Statut | Date | Autorité |
|---|---|---|---|---|
| `os-01/OS-01-DEC-12-CLOSURE-REPORT.md` | REPORT | COMPLETED | 2026-12-24 | aucune — rapport de clôture documentaire ; décision propriétaire DEC-12 enregistrée dans `docs/MASTER-REFERENCE.md` §5 |

---

*Index mis à jour le 2026-12-24 par DeepSeek V4.1 Flash (clôture documentaire DEC-12 / OS-01). Toute pièce ajoutée doit recevoir une ligne dans cet index à sa création.*
