# SENTINELX — AUDIT DE GOUVERNANCE DOCUMENTAIRE
## Organisation du projet et continuité du travail entre agents

**Nature :** audit **strictement READ-ONLY**. Aucun document existant, aucun code, aucun ticket, aucune décision, aucune branche, aucun commit n'a été modifié. Le présent rapport est la **seule** création de cette mission.
**Date :** 3 décembre 2026
**Branche observée :** `a4-arena` — HEAD `095f023` (`feat(tool-01): add L1 platform runtime and raw Nmap result`)
**Auditeur :** agent Freebuff « Buffy » (Freebuff Desktop 0.0.206) — voir §12 pour la limite sur la version exacte du modèle.
**Périmètre :** documentation et organisation documentaire uniquement. Aucun audit produit, code, sécurité ou performance.

---

## 1. Verdict exécutif

**La base documentaire de SentinelX est meilleure que la moyenne des projets à agents multiples : elle possède déjà un point d'entrée, une hiérarchie d'autorité écrite et un suivi opérationnel avec preuves.** Ce socle ne doit pas être refait.

Il est cependant **actuellement inopérant pour un agent qui arrive sans historique de conversation**, pour quatre raisons vérifiées :

1. **Le dossier `agent-exchange/` — qui contient toutes les décisions, plans et rapports de TOOL-01, SCAN-01 et SENTINEL-NETID-01 — n'est pas versionné sur la branche active.** 52 fichiers, 1,9 Mo, tous en `??` dans `git status`. Les seuls commits qui l'ont jamais contenu (« Agent host session … ») ne sont atteignables depuis aucune branche actuelle. Un agent qui clone le dépôt ne voit **rien** de cet espace de travail.
2. **Le statut de TOOL-01 dans les documents canoniques est faux.** `docs/IMPLEMENTATION-TRACKING.md:311` et `:347` disent « proposition, non autorisé », alors que `43fea29` (L0) et `095f023` (L1) sont commités sur `a4-arena`, qu'un rapport de livraison L2 existe, et que `core/scan_context.py` (606 lignes) + `tests/test_scan_context.py` (726 lignes) sont présents mais non suivis.
3. **Deux documents se déclarent source de vérité, avec des contenus divergents.** `.cursor/rules/sentinelX.mdc:12` déclare `.kiro/steering/sentinelX.md` « source of truth » ; `README.md:74` y renvoie pour les tickets « #001 à #020 » ; or `AGENTS.md:6` et `docs/project-reference/README.md` désignent `docs/MASTER-REFERENCE.md`. Le steering (677 lignes, v1.1, août 2026) ignore l'intégralité des tickets réels (SMB-01, A1, D5, D1, CRED-01, TOOL-01, SCAN-01, DEC-xx).
4. **Il n'existe aucun registre de décisions résolvable.** Le suivi cite `DEC-04`, `DEC-11`, `DEC-12`, `DEC-14`, `DEC-16`, `DEC-17` comme dépendances bloquantes, mais aucun document canonique ne les définit : leurs seules définitions sont dans un paquet étiqueté **PROPOSITION** auquel `AGENTS.md` refuse explicitement toute autorité.

### Réponses directes aux cinq questions du critère de réussite

| # | Question | Réponse |
|---|---|---|
| 1 | La documentation permet-elle à un nouvel agent de travailler sans historique ? | **Partiellement non.** Les règles et l'état des tickets *livrés* sont exploitables ; le ticket actif, l'autorisation en cours, le travail non commité et le protocole de mission ne le sont pas. |
| 2 | Quelles informations risquent d'être oubliées ? | Le travail TOOL-01 L0→L3 (non versionné), les arbitrages A.1–A.7, l'existence du protocole de routage, le contenu des `DEC-xx`, l'état réel du workspace (6 fichiers modifiés, 4 non suivis). |
| 3 | Quels documents manquent réellement ? | **Aucun document de fond.** Il manque : le versionnement de `agent-exchange/`, un bloc « ticket actif » en tête du suivi, un index des `DEC-xx`, un index de `agent-exchange/`, et un adaptateur `CLAUDE.md`. |
| 4 | Comment imposer les mêmes règles aux différents agents ? | Un seul contenu normatif (`docs/project-reference/README.md` + `MASTER-REFERENCE` + `IMPLEMENTATION-TRACKING`), atteint par `AGENTS.md` (Codex, Cursor, Copilot, OpenCode) et par un pointeur de 3 lignes pour Claude Code. |
| 5 | Quelle organisation minimale suffit ? | **Zéro nouveau document de gouvernance.** Cinq corrections documentaires (§8) + le versionnement de l'espace d'échange. |

**Aucune bureaucratie nouvelle n'est nécessaire. Le problème n'est pas l'absence de documents : c'est la non-versionnement, la péremption de statut et la concurrence d'autorité.**

---

## 2. Inventaire des documents existants

### 2.1 Socle de gouvernance (racine et `docs/`)

| Chemin | Fonction réelle | Autorité | Statut | Renvoie vers | Chevauchement | Risque d'obsolescence |
|---|---|---|---|---|---|---|
| `AGENTS.md` (11 lignes) | Instructions permanentes minimales : ordre de lecture + interdiction des documents historiques | Dépositaire du protocole d'entrée | **Versionné**, à jour (2026-11-22) | `docs/project-reference/README.md`, `MASTER-REFERENCE`, `IMPLEMENTATION-TRACKING` | Aucun contenu dupliqué | Faible. Ne mentionne **pas** `agent-exchange/` |
| `docs/project-reference/README.md` (107 l.) | **Point d'entrée central** : table des références, hiérarchie d'autorité (§B), procédure agents (§C), découvrabilité (§D), intégrité SHA (§E) | Canonique pour la *navigation* | Versionné, 2026-11-22 | MASTER, TRACKING, paquet V2.2, historique | §D recoupe partiellement `AGENTS.md` | Moyen : §D liste des fichiers « absents » qui le restent (l. 80) |
| `docs/MASTER-REFERENCE.md` (383 l.) | **Référence produit** : vision, état du dépôt, bases SQLite, 8 règles architecturales, décisions verrouillées (§5), feuille de route (§6), specs T20/T21/T23-B | **Canonique** (`:3-4`) | Versionné ; **modifié non commité** | `ARENA.md` (absent du dépôt), `docs/SENTINEL-TCP-STATES.md`, TRACKING | Recoupe steering §A–§H (vision, pipeline, Finding, scoring) | **Élevé** : §2 est un snapshot daté 2026-11-10 + une note 2026-11-26 (l. 37) ; ne connaît ni TOOL-01 L0/L1/L2, ni `scan_context.py` |
| `docs/IMPLEMENTATION-TRACKING.md` (722 l.) | **Suivi officiel** : règles agents (l. 9-31), format de tâche (l. 33-52), état général (l. 54-74), tâches terminées, tâche en cours, partiels, table V2.2, DEC-05, différé | **Canonique pour l'état** | Versionné ; **modifié non commité** (+90 l.) | MASTER, PLAN V2.2, `agent-exchange/` (une seule fois, l. 626) | « Règles de travail » dupliquées à l'identique dans `.kiro/skills/impl-tracking.md` | **Critique** : statut TOOL-01 faux (l. 311, 347), « Workspace : propre » (l. 62) faux |
| `docs/SENTINEL-TCP-STATES.md` (280 l.) | Spécification technique **canonique** de DEC-03 / D1 | Canonique (référencé par MASTER §5) | Versionné | MASTER §5, A1 | Copie de travail dans le paquet V2.2 | Moyen (copies) |
| `docs/SENTINEL-FINDINGS.md` (63), `SENTINEL-LIFECYCLE.md` (294), `SENTINEL-NOTIFICATIONS.md` (128) | Spécifications techniques par domaine | Techniques, subordonnées | Versionnés | MASTER | — | Faible |
| `docs/T22-CREDENTIALS.md` (448), `docs/T24-RECON.md` (197) | Spécifications de tickets | Techniques | Versionnés | MASTER, TRACKING | — | Faible |
| `docs/project-reference/dec-05-cred-01-preparation.md` (312 l.) | **Proposition** de travail DEC-05 / CRED-01 | **Aucune** (l. 16 du README le dit explicitement) | Versionné | MASTER §5 | Beaucoup avec MASTER §5 (DEC-05 y est aussi résumée) | **Élevé** : les deux versions divergent déjà (MASTER est plus récent) |
| `README.md` racine (174 l.) | Vitrine produit + cadre légal + état des modules | Non normatif | Versionné, 2026-11-23 | steering (l. 15, 74), `docs/*` | Duplique l'état d'avancement de TRACKING | **Élevé** : contredit TRACKING (l. 71 vs l. 124) |
| `LICENSE` (référencé l. 168) | Licence | — | **Absent du dépôt** (README pointe vers la branche `main`) | — | — | Moyen |

### 2.2 Points d'entrée outils / agents

| Chemin | Fonction | Versionné | Contenu normatif propre |
|---|---|---|---|
| `.kiro/steering/sentinelX.md` (677 l., v1.1, août 2026) | Instructions Kiro/Cursor : vision, principes, pipeline, périmètre V1, stack, règles architecturales, Finding, scoring, schéma SQLite, CLI, **ordre de 20 tickets #001-#020**, workflow, Definition of Done | Oui | **Oui, massif — et divergent** |
| `.cursor/rules/sentinelX.mdc` (55 l.) | Garde-fous Cursor condensés + assertion « steering = source of truth » (l. 12) | Oui | Condensé du steering |
| `.kiro/skills/impl-tracking.md` (44 l.) | Règles de suivi pour Kiro | Oui | **Duplication mot pour mot** des règles de `TRACKING` l. 9-31 |
| `.kiro/specs/{A1_cve_matching,A2_sentinel_baseline,A4_pipeline_cli,018_artifact_detector,019_restore}/` | Specs Kiro (requirements/design/tasks) | Oui | Oui, mais **orphelines** : aucun document ne les référence ; elles ne correspondent à aucun ticket actif |
| `AGENTS.md` | Point d'entrée générique (Codex, Cursor, Copilot agent, OpenCode) | Oui | Oui (minimal, bon) |
| `CLAUDE.md`, `GEMINI.md`, `.github/copilot-instructions.md`, `opencode.json`, `.cursorrules` | Adaptateurs éventuels | **Absents** | — |

### 2.3 Espace d'échange `agent-exchange/` (52 fichiers, 1,9 Mo, **non versionné**)

| Chemin | Fonction | Statut Git |
|---|---|---|
| `SENTINELX-AGENT-ROUTING-ARCHITECTURE.md` (522 l., v1.0, 29/11/2026) | **Protocole d'exécution complet** : hiérarchie d'autorité (l. 28), registre de modèles (l. 43), matrice de routage (l. 80), procédure de ticket en 7 étapes (l. 115), 14 règles communes (l. 203), prompts de rôle (l. 222), **modèle de rapport de livraison en 9 sections (l. 453-510)**, règle finale de dispatch (l. 512) | **Non suivi** (`??`) |
| `tool-01/` (31 fichiers) | Propositions V1/V2/V2.1, 2 change-logs, 2 matrices de réponse, revue Antigravity, note d'arbitrages A.1–A.7, plans L1/L2/L3, livraisons L0/L1/L2, **7 variantes d'audit L3**, addendum réseau, audit privilèges | **Non suivi** |
| `scan-01/` (20 fichiers) | Rapports de scan labo, revue croisée Antigravity/DeepSeek, registre d'issues D1–N10, plan de validation propriétaire | **Non suivi** |
| `sentinel-netid-01/DEEPSEEK-DESIGN.md` | Conception SENTINEL-NETID-01 | **Non suivi** |

**Preuve du non-versionnement :** `git status --porcelain -uall` renvoie 52 lignes `?? agent-exchange/…` ; `git log --all --oneline -- agent-exchange` ne renvoie que 10 commits « Agent host session … », dont aucun n'est ancêtre de `HEAD` (`git merge-base --is-ancestor` → échec ; `git branch -a --contains` → vide).

**Doublons stricts (SHA-256 identiques) :**
- `tool-01/TOOL-01-L1-HANDOFF-DELIVERY.md` ≡ `tool-01/TOOL-01-L1-IMPLEMENTATION-DELIVERY.md`
- `tool-01/TOOL-01-L2-HANDOFF_DELIVERY.md` ≡ `tool-01/TOOL-01-L2-IMPLEMENTATION_DELIVERY.md`

Trois conventions de nommage coexistent pour la même pièce (`-HANDOFF-DELIVERY`, `-IMPLEMENTATION-DELIVERY`, `-HANDOFF_DELIVERY`), plus `TOOL-01-L1-IMPLEMENTATION_DELIVERY.md`.

### 2.4 Hors périmètre documentaire (constaté, non audité)

`cli_README.md`, `core/*_README.md`, `detect/*_README.md`, `recon/*_README.md`, `knowledge/ports_README.md` : READMEs pédagogiques **volontairement ignorés par Git** (`.gitignore` l. 9-12) — cohérent avec la règle projet, aucune action.
`.github/workflows/tests.yml` : seule automatisation présente ; ne vérifie aucune règle documentaire.

---

## 3. Cartographie des sources d'autorité

### 3.1 Les huit rôles demandés, et qui les remplit réellement

| # | Rôle | Document qui le remplit | Qualité |
|---|---|---|---|
| 1 | Référence produit | `docs/MASTER-REFERENCE.md` §1, §4, §10 | **Bon** |
| 2 | Suivi officiel du développement | `docs/IMPLEMENTATION-TRACKING.md` | **Bon dans la forme, faux dans l'état** (§4, C2) |
| 3 | Registre des décisions approuvées | `docs/MASTER-REFERENCE.md` §5 (deux tables) | **Incomplet** : `DEC-04/11/12/14/16/17` cités mais non définis |
| 4 | Spécifications techniques | `docs/SENTINEL-TCP-STATES.md`, `T22`, `T24`, `SENTINEL-*`, `MASTER` §7-§9 | **Bon** |
| 5 | Instructions permanentes agents | `AGENTS.md` → `docs/project-reference/README.md` §C | **Bon** (concis, correct) |
| 6 | Protocole d'implémentation et de revue | `agent-exchange/SENTINELX-AGENT-ROUTING-ARCHITECTURE.md` | **Excellent sur le fond, invisible et sans autorité formelle** |
| 7 | Modèle de mission | **Partiellement** : §13 du protocole (l. 453-510) fournit un modèle de *rapport de livraison* ; aucun modèle de *brief de mission* | **Partiel** |
| 8 | Historique des livraisons et audits | `agent-exchange/tool-01/`, `scan-01/` + sections correspondantes de TRACKING | **Riche mais non versionné et sans index** |

### 3.2 Hiérarchie déclarée vs hiérarchie pratiquée

**Déclarée** (`docs/project-reference/README.md` §B) : (1) décisions du propriétaire > (2) `MASTER-REFERENCE` > (3) `IMPLEMENTATION-TRACKING` > (4) paquet V2.2 dans les limites de DEC-02 > (5) historique et propositions sans autorité. **Cette hiérarchie est claire et suffisante.**

**Pratiquée** — trois dérives vérifiées :

**D1 — Autorité concurrente.** `.cursor/rules/sentinelX.mdc:12` affirme : « Full context: `.kiro/steering/sentinelX.md` (**source of truth**) ». `README.md:74` renvoie au steering pour « le détail des tickets (#001 à #020) ». Or le steering :
- est daté d'août 2026, avant SMB-01, A1, CRED-01, D5, D1, TOOL-01, SCAN-01 ;
- ignore totalement `SMB-01`, `TOOL-01`, `DEC-0*`, `D5` (`grep` : zéro occurrence) ;
- propose un ordre de développement en 20 tickets `#001`–`#020` (l. 452-471) qui **n'est plus la nomenclature utilisée** (`T14`–`T26`, `SMB-01..05`, `A1`, `D5`, `D1`, `CRED-01`, `TOOL-01`).

Un agent Cursor qui suit sa règle `alwaysApply` lit donc une source concurrente, périmée, qui se présente comme la vérité.

**D2 — Autorité non référencée.** Le protocole de routage, seule pièce qui dit *qui fait quoi, qui revoit, quand s'arrêter*, est cité **nulle part** dans `AGENTS.md`, `docs/project-reference/README.md` ou `MASTER-REFERENCE`. Une seule mention incidente existe dans `TRACKING:626`. Un agent conforme au chemin d'entrée officiel ne peut pas savoir qu'un protocole existe.

**D3 — Autorité implicite du non-versionné.** Les arbitrages `A.1`–`A.7` (`TOOL-01-L1-OWNER-DECISIONS.md`), les « 12 décisions acquises » `D-01`–`D-12` (`TOOL-01-L1-IMPLEMENTATION-PLAN.md` §1) et les décisions `O-01`–`O-14` (V2.1 §1) sont présentés comme **acquis et non rouverts**. Ils ne figurent ni dans `MASTER-REFERENCE` §5 ni dans `TRACKING`. Ce sont donc, de fait, des décisions propriétaire **hors du registre canonique** — et hors de Git.

---

## 4. Lacunes identifiées et risques concrets

### GAP CRITIQUE

**C1 — `agent-exchange/` intégralement non versionné sur la branche active.**
52 fichiers, 1,9 Mo, dont : le protocole d'exécution, les 7 arbitrages ouverts de TOOL-01, les rapports de livraison L0/L1/L2, la revue croisée SCAN-01 et son registre de 20 issues confirmées, la conception SENTINEL-NETID-01.
*Risque concret :* un `git clone`, un `git clean -fd`, un changement de poste ou une restauration de branche **détruit l'historique de décision du projet**. Aucun diff, aucune revue, aucune preuve SHA-256 opposable. Le propriétaire perd la traçabilité qu'il exige par ailleurs (les rapports TOOL-01 calculent eux-mêmes des SHA-256 de leurs entrées, mais le rapport lui-même n'est pas versionné). C'est la lacune la plus grave de l'audit.

**C2 — Statut canonique de TOOL-01 faux et contredit par Git.**
- `TRACKING:311` : « **Audité en lecture seule le 2026-11-26** … **proposition, non autorisé** ».
- `TRACKING:347` : « CLI-01 et **TOOL-01 restent ouverts et non autorisés** ».
- `MASTER-REFERENCE` §6.3 : TOOL-01 n'apparaît pas comme en cours.
- Réalité Git : `43fea29 feat(tool-01): add L0 storage path and root-policy foundations` (15 fichiers, +1326/−219) et `095f023 feat(tool-01): add L1 platform runtime and raw Nmap result` (7 fichiers, +1037/−46) sont sur `a4-arena`. Un rapport L2 « RAPPORT DE LIVRAISON » daté 2026-11-29 existe. Des plans L3 et 7 audits L3 existent.
*Risque concret :* le prochain agent lit « non autorisé » et **soit bloque inutilement, soit réimplémente L0/L1**, soit conclut que le dépôt est incohérent et s'arrête. Aucune des deux issues n'est acceptable.

**C3 — Travail en cours non déclaré, y compris du code non suivi.**
- `core/scan_context.py` (606 lignes) et `tests/test_scan_context.py` (726 lignes) : **non suivis**, cités uniquement dans des propositions TOOL-01 non autorisées (`ARCHITECTURE-PROPOSAL-V2/V2.1`, audits L3). Absents de `TRACKING` et de `MASTER-REFERENCE` (`grep 'scan_context'` → zéro occurrence dans `docs/`).
- 6 fichiers modifiés non commités (`cli.py`, `core/dependencies.py`, `tests/test_cli_doctor.py`, `tests/test_dependencies.py`, + les deux docs canoniques) : +941/−31. Ces modifications correspondent à **L2 Doctor** (rapport `TOOL-01-L2-IMPLEMENTATION_DELIVERY.md`, critère C13 : « Aucun commit »).
- `TRACKING:62` affirme : « Workspace : **propre** après le commit D1 ». **Faux.**
*Risque concret :* un agent qui suit la règle n°5 de `TRACKING` (« préserver l'existant ») ne peut pas savoir *quoi* préserver : le suivi ne mentionne ni `scan_context.py`, ni les 6 fichiers modifiés. Perte de travail ou écrasement au premier `checkout`/`stash`.

**C4 — Deux documents se déclarent référence officielle, avec des contenus divergents.**
`MASTER-REFERENCE:3-4` (« référence officielle du produit pour tous les agents »), `docs/project-reference/README.md` §B (canonique), contre `.cursor/rules/sentinelX.mdc:12` (« steering = source of truth ») et `README.md:74` (renvoi au steering pour les tickets).
Divergences constatées, pas seulement théoriques : nomenclature des tickets (`#001-#020` vs `T14-T26/SMB/A1/D5/TOOL-01`), périmètre livré, statut Sentinel.
*Risque concret :* selon l'outil utilisé, deux agents travaillent sur deux réalités. C'est exactement le scénario que l'audit devait écarter.

**C5 — Les `DEC-xx` sont cités comme dépendances bloquantes sans catalogue.**
`TRACKING:290-292` : « **Décisions non résolues (ne pas trancher dans ce suivi)** : DEC-04, DEC-11, DEC-12, DEC-14, DEC-16, DEC-17 ». Le tableau V2.2 les utilise comme colonne « Dépend de » (`REP-01 → DEC-16`, `OS-01 → DEC-12`, `A2-01 → DEC-11`, `D6 → DEC-04`…).
*Vérification :* `MASTER-REFERENCE` ne contient que 6 occurrences de `DEC-0x` (DEC-02, DEC-03, DEC-05) ; **aucune définition de DEC-04, DEC-11, DEC-12, DEC-14, DEC-16, DEC-17**. Leurs seules définitions sont dans `roadmap-v2.2-final/docs-proposees/PLAN-tickets-global.md`, document qui porte la mention **PROPOSITION** et auquel `AGENTS.md:9` et `docs/project-reference/README.md` §B(5) refusent toute autorité actuelle.
*Risque concret :* un agent ne peut pas savoir ce qu'il doit attendre, ni si une décision est déjà prise. Il lira un document sans autorité pour interpréter un document canonique.

### GAP IMPORTANT

**I1 — Le protocole d'exécution n'est atteignable par aucun point d'entrée.** Cf. D2. Contenu très complet (14 règles, séparation des rôles, arrêt en cas d'incohérence, `[MOCK]/[LAB]/[DEFERRED]/[NOT RUN]`, modèle de rapport) mais invisible.

**I2 — Vocabulaire de statut hétérogène, sans légende unique.** Coexistent : `[ ]`, `[-]`, `[x]` ; « Proposition » ; « **proposition, non autorisé** » ; « **Acceptée par le propriétaire en principe — inscription documentaire, non commencée** » ; « **Accepté … — implémentation non autorisée** » ; « implémenté, accepté avec réserves (Arena : PASS WITH RESERVATIONS) » ; « **acceptation propriétaire à confirmer** » ; « Conforme à T22, sans ticket » ; « Verrouillée ».
Cas concret : `SMB-01` porte « acceptation propriétaire à confirmer (aucune acceptation explicite retrouvée) » depuis le 2026-11-14 (`TRACKING:294`), et la phrase est reprise en l. 347. Un état « à confirmer » daté de trois semaines n'est pas un statut : c'est une question au propriétaire non remontée.
*Risque :* un agent lit « accepté » là où le propriétaire n'a pas accepté, ou bloque sur un « à confirmer » définitif.

**I3 — `README.md` racine se contredit et pointe vers une source périmée.**
- `:71` « **Travaux restants sur T22** : SMB » ; `:124` décrit SMB 2/3 comme **implémenté** avec `--service smb`. Contradiction interne.
- `:74` « Détail des tickets : `.kiro/steering/sentinelX.md` (identifiants #001 à #020) » : renvoie à la nomenclature abandonnée, et n'oriente pas vers `TRACKING`.
- `:67` statut Sentinel « Partiel » sans lien vers `SENTINEL-*` consolidé.
*Risque :* première lecture d'un agent ou d'un contributeur = information fausse.

**I4 — Aucun adaptateur pour Claude Code.** `AGENTS.md` couvre Codex, Cursor, Copilot coding agent et OpenCode ; Claude Code lit `CLAUDE.md` (ou des imports `@`). `docs/project-reference/README.md:80` le reconnaît explicitement : « Les outils correspondants nécessitent donc encore un **chargement explicite** ». Or Claude intervient comme architecte/reviewer dans le protocole (l. 28-38).
*Risque :* l'agent architecte travaille sans le cadre d'autorité.

**I5 — Aucun « ticket actif » identifiable.** La section `## Tâche en cours` de `TRACKING` (l. 201-237) contient `CONFIDENCE-CLI`, dont le commit `85870ac` est **antérieur** à `3657498`, et dont la clôture est « soumise à revue Kiro (non tracée) » : ce n'est pas le travail en cours. Le travail réel (TOOL-01 L2/L3 + `scan_context.py`) n'apparaît nulle part. Le bloc « État général » (l. 54-74) donne HEAD et tests, pas *ce qui est autorisé maintenant*.

**I6 — Revue : règle écrite, traçabilité absente.** Le protocole impose un reviewer indépendant et interdit l'auto-validation (l. 28-38, 115-200). Les rapports livrés disent « revue Kiro **non tracée** », « revue Kiro CONFORME (**rapportée, non reproduite par Arena**) », « **avis Nova favorable sur la base des rapports transmis** » (`TRACKING:294`). La règle existe, la preuve manque. Un agent suivant ne peut pas distinguer revue faite et revue déclarée.

**I7 — Sept audits L3 concurrents, sans index.** `TOOL-01-L3-AUDIT-Freebuff.md`, `-Freebuff-3.3-CLEAN.md`, `-CLEAN-R1.md`, `-CLEAN-R2.md`, `-CLEAN-R2.1.md`, `-CLEAN-R2.2.md`, plus `TOOL-01-L3-ARCHITECTURE-TARGETED-AUDIT.md`. Rien n'indique lequel fait foi, ni lequel le propriétaire a lu. Même problème pour `ARCHITECTURE-PROPOSAL` V1/V2/V2.1 (le plan L1 doit préciser « V2.1, SHA `27105a…` ; les « L1 » des propositions V1 et V2 ne s'appliquent pas » — une désambiguïsation nécessaire *parce que* l'index manque).

**I8 — Doublons binaires de rapports de livraison.** Cf. §2.3 : deux paires SHA-identiques sous deux noms. Coût de maintenance sans bénéfice ; risque de divergence future entre deux copies supposées identiques.

### AMÉLIORATION UTILE

**A1 — Bloc « ticket actif » en tête de `TRACKING`** (5 lignes : ticket, lot, branche, HEAD, autorisation, prochain arrêt). Corrige I5 et une partie de C2 à coût quasi nul.
**A2 — Légende unique de statut** (7 états, une ligne chacun) : `proposé` → `spécifié` → `approuvé` → `implémenté` → `vérifié techniquement` → `accepté propriétaire` → `remplacé/obsolète`. Corrige I2.
**A3 — Index `DEC-xx`** dans `MASTER-REFERENCE` §5 : ID, intitulé, statut, document de référence. Corrige C5 sans créer de registre concurrent.
**A4 — Index `agent-exchange/README.md`** : par ticket, la pièce qui fait foi + date. Corrige I7/I8/I1.
**A5 — `CLAUDE.md` de 3 lignes** important `AGENTS.md` et `docs/project-reference/README.md`. Corrige I4 ; contenu normatif zéro, donc pas de divergence possible.
**A6 — Pointeur `agent-exchange/` dans `AGENTS.md`** (1 phrase). Corrige I1/D2.
**A7 — SHA-256 systématique** : la pratique existe déjà et fonctionne bien (les rapports TOOL-01 listent les SHA de leurs entrées ; les livraisons L1/L2 listent les preuves C1–C12). Il suffit de l'étendre aux transmissions inter-agents.

### NON NÉCESSAIRE

**N1 — Un second registre de décisions.** `MASTER-REFERENCE` §5 suffit ; il manque un index, pas un registre.
**N2 — `agent-exchange/AGENT-MISSION-TEMPLATE.md`.** Le §13 du protocole (`SENTINELX-AGENT-ROUTING-ARCHITECTURE.md:453-510`) **est déjà** ce modèle, en 9 sections (Résumé, Périmètre, Preuves, Tests, Critères, Revue indépendante, Risques/limites, Git, Demande au propriétaire). Créer un second fichier produirait deux modèles à maintenir.
**N3 — `docs/AGENT-EXECUTION-PROTOCOL.md`.** Le protocole existe (522 lignes, l. 1-522). Il faut le **versionner et le référencer**, pas le réécrire ailleurs : une copie dans `docs/` créerait immédiatement le conflit d'autorité que cet audit dénonce (C4).
**N4 — Un fichier d'instructions par modèle** (`GEMINI.md`, `.cursorrules`, `opencode.json`, `.github/copilot-instructions.md`, `ARENA.md`). `AGENTS.md` est déjà lu par Codex, Cursor, Copilot et OpenCode ; un adaptateur Claude suffit. Multiplier les fichiers, c'est multiplier les divergences normatives — le risque exact constaté en C4.
**N5 — Front-matter YAML, lint documentaire, CI de gouvernance, génération automatique d'index.** Aucun bénéfice opérationnel démontré à l'échelle actuelle (un propriétaire, ~6 agents, 3 tickets actifs).
**N6 — Supprimer le paquet `roadmap-v2.2-final/`.** Sa conservation avec SHA vérifiés est un choix documenté et cohérent (`README` §E). Ne pas toucher.

---

## 5. Risques de perte de contexte entre agents

Évaluation du parcours réel d'un agent qui arrive froid, en suivant strictement `AGENTS.md`.

| Étape | Le peut-il ? | Preuve / blocage |
|---|---|---|
| Comprendre ce qu'est SentinelX et ses limites | **Oui** | `MASTER-REFERENCE` §1, §4, §10 |
| Trouver les décisions faisant autorité | **Oui** | `MASTER-REFERENCE` §5 |
| Savoir quelle décision est *proposée* vs *approuvée* | **Non, partiellement** | C5 : `DEC-04/11/12/14/16/17` indéfinis ; arbitrages A.1–A.7 et D-01–D-12 hors registre |
| Connaître l'état réel du développement | **Non** | C2, C3 : TOOL-01 faux, workspace « propre » faux |
| Identifier le ticket actif | **Non** | I5 : `## Tâche en cours` = CONFIDENCE-CLI, clos ; TOOL-01 L2/L3 absent |
| Identifier les fichiers protégés | **Partiellement** | `MASTER-REFERENCE` §5 (décisions), `.cursor` (règles) ; aucun inventaire des fichiers « réservés à ce lot » |
| Connaître les modifications déjà en cours | **Non** | C3 : 6 fichiers modifiés + 4 non suivis, non déclarés |
| Savoir quels tests sont attendus | **Oui** | `TRACKING` format « Proof », `MASTER` §11 (procédure `umask 022`, HOME isolé) |
| Savoir qui doit faire la revue | **Oui sur le principe, non en pratique** | Protocole l. 28-38 (rôles) mais I6 (aucune trace) |
| Savoir quand s'arrêter et demander | **Oui sur le principe, invisible** | Protocole l. 203-220 (règles 3, 13, 14) non référencé par le chemin d'entrée |
| Livrer un résultat exploitable par l'agent suivant | **Oui, si le modèle est connu** | §13 du protocole ; sinon la pratique réelle (TOOL-01) est bonne mais non versionnée |

**Synthèse :** 4 oui francs, 3 partiels, **4 non**. Les quatre « non » correspondent exactement aux quatre GAP CRITIQUES. La documentation *de fond* tient ; c'est la documentation *de situation* qui manque.

**Point aggravant :** la qualité des livraisons individuelles est élevée (les rapports TOOL-01 L1/L2 fournissent critère par critère, SHA d'entrée, commandes exactes, limites, Git). Le problème n'est pas la discipline des agents : c'est que **cette discipline ne survit pas au défaut de versionnement** et que le protocole qui la codifie est hors du radar.

---

## 6. Évaluation de la compatibilité avec les environnements d'agents

### 6.1 Mécanismes réellement applicables (vérifiés dans le dépôt)

| Outil | Fichier reconnu automatiquement | Présent | Conséquence |
|---|---|---|---|
| Codex / GPT (CLI, cloud) | `AGENTS.md` | **Oui** | Fonctionne |
| Cursor | `.cursor/rules/*.mdc` (`alwaysApply: true`) + `AGENTS.md` | **Oui** | Fonctionne, **mais le contenu mdc désigne une autorité concurrente** (C4) |
| GitHub Copilot (coding agent) | `AGENTS.md` (et `.github/copilot-instructions.md`) | `AGENTS.md` oui ; instructions Copilot **non** | Fonctionne via `AGENTS.md` ; le second fichier n'apporterait rien |
| Kiro | `.kiro/steering/*.md`, `.kiro/skills/*.md` | **Oui** | Fonctionne, **mais steering périmé** et skill dupliquant `TRACKING` |
| Claude / Claude Code | `CLAUDE.md` (avec imports `@`) | **Non** | **Chargement manuel obligatoire** — non fiable |
| OpenCode | `AGENTS.md` | Oui | Fonctionne |
| Agents à workspace personnalisé (Arena, Antigravity, DeepSeek…) | Aucun standard ; reçoivent le protocole par prompt | — | Fonctionne **si** le dispatch suit le protocole l. 512 |

### 6.2 Verdict par outil

- **Codex, Copilot, OpenCode** : corrects via `AGENTS.md`. **Rien à créer.**
- **Cursor** : mécanisme correct, **contenu fautif** (C4). Correction de 1 ligne, pas de nouveau fichier.
- **Kiro** : mécanisme correct, **contenu périmé**. Le steering doit devenir un document d'*architecture stable* (vision, pipeline, Finding, scoring, règles de couche) — ce qu'il fait très bien — et **cesser de prétendre porter les tickets et l'ordre de développement**. Ses l. 452-471 (`#001`–`#020`) et sa l. 4 doivent être corrigées ou neutralisées par le propriétaire.
- **Claude** : **seul manque réel**. Un `CLAUDE.md` de 3 lignes réduit le problème à zéro sans dupliquer de norme.
- **Claude/Kiro duplication** : `.kiro/skills/impl-tracking.md` reproduit mot pour mot les règles de `TRACKING:9-31`. Deux copies = une divergence garantie à terme. Le skill peut rester, mais doit **renvoyer** au lieu de **reproduire** (c'est déjà presque le cas : l. 3-6 dit que le fichier canonique est `TRACKING`, puis en duplique le contenu — contradiction interne).

### 6.3 Ce qu'il ne faut pas faire

- Ne pas créer `GEMINI.md`, `opencode.json`, `.cursorrules`, `.github/copilot-instructions.md` : doublons sans lecteur.
- Ne pas déplacer le protocole dans `docs/` en le réécrivant : le versionner là où il est, ou le déplacer **sans réécriture**, avec une seule référence.
- Ne pas mettre de contenu normatif dans un adaptateur : uniquement des pointeurs.

---

## 7. Organisation documentaire cible proposée

**Principe : un contenu normatif unique, trois points d'entrée qui pointent, un espace d'échange versionné, un index.** Rien d'autre.

```
RACINE
  AGENTS.md ................ instructions minimales + pointeur agent-exchange (5 lignes ajoutées)
  CLAUDE.md ................ 3 lignes de pointeur (NOUVEAU, contenu normatif nul)
  README.md ................ vitrine ; corrigé (T22, renvoi tickets) ; non normatif

docs/
  project-reference/README.md ... point d'entrée unique (inchangé, + 1 ligne agent-exchange)
  MASTER-REFERENCE.md ........... produit + décisions (canonique) ; + index DEC-xx
  IMPLEMENTATION-TRACKING.md .... état (canonique) ; + bloc « ticket actif » + légende statut
  SENTINEL-*.md, T22, T24 ....... spécifications techniques (inchangées)
  project-reference/roadmap-v2.2-final/ ... paquet PROPOSITION conservé (inchangé)
  project-reference/historical-references/ . historique sans autorité (inchangé)

.kiro/steering/sentinelX.md .... architecture stable uniquement (périmètre V1, pipeline,
                                 Finding, scoring, règles de couche) — retirer tickets/ordre
.cursor/rules/sentinelX.mdc .... garde-fous ; corriger l. 12 (« source of truth » → MASTER)
.kiro/skills/impl-tracking.md .. pointeur vers TRACKING (retirer la duplication)

agent-exchange/ ................ VERSIONNÉ, un index en tête
  README.md .................... index : ticket → pièce qui fait foi → date (NOUVEAU)
  SENTINELX-AGENT-ROUTING-ARCHITECTURE.md ... protocole + modèle de rapport (§13)
  tool-01/ scan-01/ sentinel-netid-01/ ...... pièces de travail
```

**Coût de maintenance :** 1 index de ~1 page (mis à jour à chaque livraison, soit ~1 fois par lot) + 5 lignes dans `AGENTS.md` + 3 lignes de `CLAUDE.md`. Aucun document supplémentaire à rédiger.

**Ce que cette cible n'introduit pas :** aucun registre de décisions parallèle, aucun protocole dupliqué, aucun modèle de mission dupliqué, aucun fichier par modèle, aucune automatisation.

---

## 8. Documents à créer, modifier ou conserver sans changement

### 8.1 À CRÉER (3 éléments, dont 1 seul document)

| Élément | Pourquoi | Lacune corrigée | Emplacement | Lecteurs | Coût |
|---|---|---|---|---|---|
| `agent-exchange/README.md` (index) | Sans index, 52 fichiers de décisions sont indiscernables ; 7 audits L3 concurrents | C1, I1, I7, I8 | `agent-exchange/README.md` | tous | 1 page, mise à jour par lot |
| `CLAUDE.md` (3 lignes de pointeur) | Claude Code ne lit pas `AGENTS.md` ; Claude est architecte/reviewer dans le protocole | I4 | racine | Claude Code uniquement | quasi nul |
| **Versionnement de `agent-exchange/`** | Le contenu existe déjà ; il manque Git | C1 | branche dédiée | tous | un commit, pas un document |

> **Cette section ne crée aucun `AGENTS.md` nouveau (il existe), aucun protocole, aucun modèle de mission.**

### 8.2 À MODIFIER (5 retouches ciblées, aucune réécriture)

| Document | Modification | Lacune | Ampleur |
|---|---|---|---|
| `docs/IMPLEMENTATION-TRACKING.md` | (a) bloc « Ticket actif » (ticket, lot, branche, HEAD, autorisation, prochain arrêt) en tête de la l. 54 ; (b) corriger TOOL-01 l. 311 et 347 ; (c) corriger « Workspace : propre » l. 62 ; (d) déclarer `scan_context.py` et les 6 fichiers modifiés ; (e) légende unique de statut ; (f) remonter SMB-01 « acceptation à confirmer » en question propriétaire | C2, C3, I2, I5 | +25/-5 lignes |
| `docs/MASTER-REFERENCE.md` | §5 : index `DEC-xx` (ID, intitulé, statut, doc de référence) ; §6.3 : ligne TOOL-01 en cours | C5, C2 | +12 lignes |
| `AGENTS.md` | 1 phrase : `agent-exchange/SENTINELX-AGENT-ROUTING-ARCHITECTURE.md` = protocole d'exécution, non autoritaire sur le produit | I1, D2 | +2 lignes |
| `.cursor/rules/sentinelX.mdc` | l. 12 : remplacer « source of truth » par « référence d'architecture ; autorité = `docs/MASTER-REFERENCE.md` » | C4 | 1 ligne |
| `README.md` | l. 71 (T22/SMB contradictoire) ; l. 74 (renvoi tickets vers `TRACKING`) | I3 | 2 lignes |
| `.kiro/skills/impl-tracking.md` | l. 9-31 : remplacer la duplication par un pointeur | divergence garantie | −20 lignes |

*(Le tableau ci-dessus liste 6 documents ; les modifications (a)–(f) du suivi comptent pour une seule intervention.)*

### 8.3 À CONSERVER SANS CHANGEMENT

| Document | Justification |
|---|---|
| `docs/project-reference/README.md` | Hiérarchie d'autorité (§B) correcte et suffisante ; procédure agents (§C) correcte. **Ne pas réécrire.** |
| `agent-exchange/SENTINELX-AGENT-ROUTING-ARCHITECTURE.md` | Meilleure pièce de gouvernance du dépôt. À versionner et référencer, **pas** à remplacer. Son §13 est le modèle de livraison — ne pas en créer un second. |
| `docs/SENTINEL-*.md`, `docs/T22-CREDENTIALS.md`, `docs/T24-RECON.md` | Spécifications techniques cohérentes, référencées, stables. |
| `docs/project-reference/roadmap-v2.2-final/` | Conservation intégrale avec SHA : choix documenté, cohérent. |
| `docs/project-reference/historical-references/` | Sans autorité, clairement étiqueté. Le maintien est un choix assumé. |
| `.kiro/steering/sentinelX.md` (corps §A–§J) | Vision, principes, pipeline, Finding, scoring : **contenu de référence de grande qualité**. Seuls les ticket/ordre (§L–§O) posent problème. |
| `.kiro/specs/*` | Inutilisés mais inoffensifs ; ne pas supprimer sans décision. |

---

## 9. Ordre de mise en œuvre recommandé

Ordonné par **risque décroissant de perte**, chaque étape étant indépendante et réversible.

1. **Versionner `agent-exchange/`** (branche dédiée, sans mélange avec `a4-arena`). *Sans cela, tout le reste peut disparaître.* — préalable à tout.
2. **Déclarer l'état réel du workspace** dans `TRACKING` : TOOL-01 L0/L1 commités, L2 non commité, `scan_context.py` non suivi, 6 fichiers modifiés. *Empêche l'écrasement.* Aucune décision produit nécessaire : ce sont des faits Git.
3. **Trancher l'autorité** (décision propriétaire, §10.2) puis corriger `.cursor/rules/sentinelX.mdc:12`, `README.md:71` et `:74`. *Empêche deux agents de travailler sur deux réalités.*
4. **Bloc « ticket actif » + légende de statut** dans `TRACKING`. *Rend le prochain agent autonome.*
5. **Index `DEC-xx`** dans `MASTER-REFERENCE` §5. *Débloque la lecture des dépendances.*
6. **Index `agent-exchange/README.md`** + résolution des doublons L1/L2 et des 7 audits L3.
7. **`CLAUDE.md`** de 3 lignes.
8. *(Optionnel)* Réduire `.kiro/steering` à son architecture stable.

Étapes 1–2 : quelques minutes, aucun arbitrage. Étapes 3–8 : après décisions du propriétaire.

---

## 10. Éléments nécessitant une décision du propriétaire

| # | Décision | Options | Recommandation |
|---|---|---|---|
| 10.1 | `agent-exchange/` doit-il être versionné ? | (a) commit intégral ; (b) commit des seules pièces de gouvernance + index ; (c) rester hors Git | **(a)**, sur branche dédiée. C'est l'unique remède au GAP C1 |
| 10.2 | Quelle autorité pour `.kiro/steering/sentinelX.md` ? | (a) `MASTER-REFERENCE` seul canonique, steering = architecture stable ; (b) steering canonique, MASTER subordonné ; (c) statu quo | **(a)**. Le steering ne connaît ni SMB-01, ni A1, ni D5, ni TOOL-01, ni aucun `DEC-xx` |
| 10.3 | Les décisions `A.1–A.7`, `D-01–D-12`, `O-01–O-14` sont-elles acquises ? | (a) les inscrire dans `MASTER-REFERENCE` §5 avec leur statut ; (b) les laisser dans `agent-exchange` ; (c) les considérer comme des propositions | **(a)**. Elles sont déjà traitées comme acquises par les implémentations L0/L1 — les laisser hors registre est le risque C5 |
| 10.4 | Définir `DEC-04, DEC-11, DEC-12, DEC-14, DEC-16, DEC-17` | (a) les définir dans `MASTER-REFERENCE` (une ligne chacune) ; (b) les requalifier en « à instruire » | **(a)** ou **(b)**, mais pas de troisième option : aujourd'hui elles bloquent des tickets sans exister |
| 10.5 | Statut de TOOL-01 L0/L1/L2 | (a) L0/L1 acceptés, L2 accepté, L3 autorisé ; (b) L0/L1 acceptés, L2 en revue ; (c) autre | À trancher — le suivi ne peut pas rester sur « proposition, non autorisé » |
| 10.6 | `SMB-01` : accepté ou non ? | (a) accepter et clore ; (b) maintenir « à confirmer » avec une échéance | **(a)** ou une question explicite. « À confirmer » depuis le 14/11 n'est pas un statut |
| 10.7 | Doublons de rapports L1/L2 et 7 audits L3 | (a) supprimer les copies SHA-identiques, indexer le reste ; (b) tout conserver | **(a)** pour les doublons stricts ; conserver les révisions d'audit mais les indexer |
| 10.8 | `core/scan_context.py` (606 l.) : à quel lot appartient-il ? | (a) L4 ; (b) travail préparatoire à conserver hors suivi ; (c) à supprimer | À trancher — un fichier de production non suivi et non déclaré est un risque de perte et de confusion |

**Aucune de ces décisions n'a été prise ni préemptée par cet audit.**

---

## 11. Conclusion

SentinelX souffre d'un paradoxe documentaire précis : **la discipline individuelle est élevée, l'infrastructure de continuité est absente.** Les agents produisent des rapports avec SHA-256, preuves par critère, limites et état Git — puis ces rapports vivent hors de Git, et le document censé dire « où en est le projet » dit le contraire de ce que montre `git log`.

Les cinq corrections de §8.2 (≈40 lignes au total) et un `git add agent-exchange/` suffisent à rendre le projet lisible par n'importe quel agent, sans historique de conversation, sans créer un seul document de gouvernance supplémentaire.

Le seul point qui ne peut pas être résolu techniquement est le **§10.2** : tant que deux documents se déclarent source de vérité, aucun protocole ne protégera deux agents d'aboutir à deux conclusions différentes.

---

## 12. Métadonnées du rapport

**Éléments examinés** (lecture effective, contenu intégral ou par sections ciblées) :

- Gouvernance : `AGENTS.md` ; `docs/project-reference/README.md` ; `docs/MASTER-REFERENCE.md` (intégral) ; `docs/IMPLEMENTATION-TRACKING.md` (l. 1-449, 685-722 + diffs) ; `README.md` racine.
- Points d'entrée : `.cursor/rules/sentinelX.mdc` ; `.kiro/steering/sentinelX.md` (intégral) ; `.kiro/skills/impl-tracking.md`.
- Espace d'échange : `agent-exchange/SENTINELX-AGENT-ROUTING-ARCHITECTURE.md` (l. 1-230, 453-522) ; `agent-exchange/scan-01/AGENT-EXCHANGE.md` (intégral) ; `agent-exchange/tool-01/TOOL-01-L1-OWNER-DECISIONS.md` (l. 1-60) ; `TOOL-01-L1-IMPLEMENTATION-PLAN.md` (l. 1-50) ; `TOOL-01-L1-HANDOFF-DELIVERY.md` (l. 1-45) ; `TOOL-01-L2-IMPLEMENTATION_DELIVERY.md` (en-tête + critères) ; `TOOL-01-L0-IMPLEMENTATION-STATE.md` (en-tête).
- Inventaire complet des 140+ fichiers `.md` du dépôt (hors `venv/` et READMEs ignorés).
- Git : `git status --porcelain -uall`, `git log --oneline -10`, `git log --stat -2`, `git diff` (MASTER, TRACKING), `git branch -a`, `git branch --contains`, `git merge-base --is-ancestor`, `git log --all -- agent-exchange`.
- Intégrité : comparaison SHA-256 de tous les `.md` de `agent-exchange/` et `docs/` (détection des doublons stricts).

**Limites de l'audit :**

1. **Audit documentaire uniquement.** Aucun test exécuté, aucun code analysé en profondeur, aucune validité technique des tickets évaluée. Les statuts de test cités proviennent des documents, non d'une ré-exécution.
2. **`agent-exchange/` non exhaustif.** Les 31 fichiers de `tool-01/` n'ont pas tous été ouverts intégralement (lecture ciblée : en-têtes, plans, livraisons, arbitrages). Seules les conclusions portant sur leur statut et leur versionnement sont exhaustives — elles reposent sur l'inventaire complet et sur les SHA-256.
3. **Historique non exploitable.** `.git` local ; les 10 commits « Agent host session … » contenant `agent-exchange/` ne sont ancêtres d'aucune branche active, donc l'historique de l'espace d'échange n'a pas pu être reconstitué.
4. **Version exacte du modèle non exposée.** L'environnement Freebuff n'expose pas l'identifiant du modèle sous-jacent (`env` ne contient aucune variable de modèle ; `.freebuff/` ne contient que `project-id`). **Agent : Buffy (Freebuff Desktop 0.0.206).** La version exacte du modèle de langage utilisé ne peut pas être certifiée par l'agent lui-même : toute valeur avancée ici serait une affirmation non vérifiable. Cette limite est signalée plutôt que comblée par une estimation.
5. **Aucune recherche web.** Toutes les conclusions proviennent du dépôt.
6. **Le rapport lui-même n'est pas versionné** au moment de sa création, pour la même raison que C1 — et ne peut pas l'être sans décision du propriétaire (§10.1).
