# DOCUMENTATION-RECONCILIATION-STUDY-01 — Étude de réconciliation documentaire

**Date de l'audit :** 2026-12-25
**Dépôt :** `GedeonTch/sentinelX`
**Branche de travail :** `docs/reconciliation-study-01`
**Base de référence :** `origin/a4-arena` = `b7add939ec5583292e8a87c4f56a82bb651ba794` (2026-12-24)
**Nature :** audit **READ-ONLY**. Aucun document existant n'est modifié, déplacé, supprimé ou requalifié par cette mission.
**Livrable :** ce rapport uniquement.
**Verdict de l'étude :** `PASS` — l'autorité par type d'information est déterminée, l'état réel des tickets est établi, les contradictions à corriger sont inventoriées, ce qui reste historique est délimité, et la méthode de réconciliation préserve décisions et preuves.

---

## 0. Résumé exécutif

La documentation de SentinelX n'est pas incohérente par accident : elle est le produit de trois couches qui ont divergé.

1. **`docs/MASTER-REFERENCE.md` est resté figé sur l'état de novembre 2026.** Son §2 déclare `HEAD = 9034f01` (2026-11-11) alors que `origin/a4-arena` est à `b7add93` (2026-12-24). Son §6.3 classe encore comme « non implémentés » des tickets livrés, acceptés ou intégrés : T20, SCAN-01, SENTINEL-NOTIF-01, SENTINEL-NETID-01. Son §6.6 déclare TOOL-01 « L3 lots 2+ non autorisé » alors que ces lots et L4–L7 sont intégrés dans `a76d9e8`.
2. **`docs/IMPLEMENTATION-TRACKING.md` contient l'état récent, mais se contredit lui-même.** Il déclare TOOL-01 « aucune fusion vers `a4-arena` » (§Ticket actif) puis « intégré dans `a4-arena`, merge `a76d9e8` » (§Intégration finale). Il dit « aucune tâche en cours » tout en gardant un ticket actif. Il qualifie REP-01 et CLI-01 de « propositions non autorisées » alors que leurs commits sont dans `origin/a4-arena`.
3. **Les décisions propriétaires les plus récentes vivent sur des branches non fusionnées.** DEC-07, DEC-09, DEC-11 et DEC-12 sont documentées comme approuvées ou closes dans des rapports de clôture datés du 2026-12-24/25 (`sco-01/*`, `sco-02/*`, `a2-01/*`, `docs/dec-12-closure`), mais `MASTER-REFERENCE` §5bis les déclare encore « non instruites ». Aucun de ces rapports n'est dans `origin/a4-arena`.

Le résultat pratique est qu'un agent froid ne peut pas répondre de façon fiable à trois questions simples : **quelle décision fait autorité, quel ticket est réellement livré, et quelle branche est la source de vérité**. Le présent rapport fournit ces réponses, puis un plan en six lots pour les inscrire sans perte.

**Cinq constats structurants :**

- **L'autorité doit être définie par type d'information, pas par un ordre global.** Le produit et les décisions appartiennent à `MASTER-REFERENCE` §5 ; l'état des tickets appartient à `IMPLEMENTATION-TRACKING` ; les contrats techniques appartiennent aux spécifications `docs/SENTINEL-*.md`, `T22`, `T24-RECON` ; les rapports de mission appartiennent à `agent-exchange` et ne font jamais statut.
- **« Intégré » n'est pas « accepté ».** T20, T24, REP-01, CLI-01 et TOOL-01 sont intégrés dans `a4-arena` sans acceptation propriétaire globale consignée. A2-01 est accepté documentairement mais son implémentation `9c8953b` n'est pas dans `a4-arena`. Ces deux situations doivent rester distinctes.
- **Les réserves ne doivent jamais être converties en PASS.** NETID reste `PARTIAL` malgré son intégration ; SCAN-01 reste `OWNER ACCEPTED WITH RESERVATIONS` ; TOOL-01 conserve C26/C28 et la réserve DTD ; les deux échecs Rich de CLI-UX-01 restent des réserves d'environnement.
- **Trois preuves citées par le rapport d'intégration n'existent dans aucun historique Git** : `agent-exchange/rep-01/REP-01-REPORT.md`, `agent-exchange/FOUR-TICKETS-GLOBAL-REPORT.md`, `agent-exchange/cli-01/CLI-01-REPORT.md`. La décision d'intégration reste vérifiable par les commits, mais sa chaîne de preuve documentaire est incomplète.
- **La réconciliation est faisable sans réécrire l'histoire.** Elle consiste à annoter, déplacer et indexer, jamais à supprimer ni à requalifier une décision. Les documents historiques et le paquet V2.2 restent en place, clairement non autoritaires.

---

## 1. Méthode et périmètre

### 1.1 Sources canoniques consultées

| Document | Rôle revendiqué | Lecture |
|---|---|---|
| `AGENTS.md` | instructions permanentes agents | intégrale |
| `docs/project-reference/README.md` | point d'entrée et hiérarchie | intégrale |
| `docs/MASTER-REFERENCE.md` | décisions, périmètre, feuille de route | intégrale |
| `docs/IMPLEMENTATION-TRACKING.md` | état opérationnel des tickets | intégrale (1 559 lignes) |
| `sxag/AGENT-ROUTING.md` | politique de routage non normative | intégrale (en-tête et sections) |
| `docs/SENTINELX-AGENT-ROUTING-ARCHITECTURE.md` | protocole d'exécution | en-tête, §5, §6, §13 |
| `agent-exchange/README.md` | index de l'espace d'échange | intégrale |
| `agent-exchange/PROJECT-DOCUMENTATION-GOVERNANCE-AUDIT.md` | audit documentaire antérieur | sections 2 à 12 |
| `agent-exchange/PROJECT-DOCUMENTATION-GOVERNANCE-RESOLUTION-PLAN.md` | plan de résolution antérieur | sections 7 à 12 |

Les deux documents de gouvernance antérieurs sont traités comme **entrées de travail**, pas comme décisions approuvées. Leurs propositions ne sont pas reprises comme acquises ; elles sont citées lorsqu'elles convergent avec les faits vérifiés.

### 1.2 Vérifications Git exécutées

Toutes les affirmations de statut de ce rapport ont été confrontées à Git :

- `git rev-parse origin/a4-arena`, `git rev-parse origin/main` ;
- `git merge-base --is-ancestor <commit> origin/a4-arena` pour chaque commit cité ;
- `git log --oneline --all`, `git diff --stat origin/a4-arena...<branche>` ;
- `git ls-tree -r --name-only origin/a4-arena` pour vérifier l'existence réelle des rapports cités ;
- `git log --all --diff-filter=A -- <chemin>` pour rechercher les preuves disparues ;
- `git worktree list` et `git status --porcelain` pour ne pas confondre l'état du checkout principal avec la base canonique.

### 1.3 Limites de l'étude

- Aucun test n'a été réexécuté : cette étude est documentaire. Les résultats de tests cités proviennent des rapports de livraison et sont signalés comme tels.
- Les décisions propriétaires du 2026-12-24/25 sont connues par les rapports de clôture, qui sont des preuves de mission. Elles ne sont **pas** promues dans le registre canonique par cette étude ; le Lot 2 devra le faire après vérification du propriétaire.
- Le worktree principal `/home/anonymous/sentinelX` contenait, au moment de l'audit, des modifications et fichiers non suivis produits par d'autres missions (`cli.py`, `recon/device_fingerprint.py`, rapports de diagnostic). Ils n'ont été ni lus comme canoniques, ni modifiés. L'audit utilise un worktree isolé créé depuis `origin/a4-arena`.

---

## 2. Inventaire documentaire

### 2.1 Socle canonique et points d'entrée

| Fichier | Lignes | Nature | Autorité |
|---|---:|---|---|
| `AGENTS.md` | 49 | instructions agents | normative pour la procédure, non autoritaire sur le produit |
| `CLAUDE.md` | 3 | pointeur | aucun contenu normatif |
| `README.md` | 192 | vitrine produit | non normative |
| `docs/project-reference/README.md` | 109 | point d'entrée, hiérarchie | normative pour la navigation |
| `docs/MASTER-REFERENCE.md` | 425 | référence maître | **canonique** pour le produit et les décisions |
| `docs/IMPLEMENTATION-TRACKING.md` | 1 559 | suivi opérationnel | **canonique** pour l'état des tickets |
| `docs/SENTINELX-AGENT-ROUTING-ARCHITECTURE.md` | 583 | protocole d'exécution | statut auto-déclaré « proposition » |
| `sxag/AGENT-ROUTING.md` | 390 | politique de routage | non normative |

### 2.2 Spécifications techniques

| Fichier | Lignes | Domaine |
|---|---:|---|
| `docs/SENTINEL-FINDINGS.md` | 63 | contrat Finding |
| `docs/SENTINEL-LIFECYCLE.md` | 294 | cycle de vie Sentinel |
| `docs/SENTINEL-NOTIFICATIONS.md` | 128 | notifications |
| `docs/SENTINEL-TCP-STATES.md` | 280 | états TCP, preuve de fermeture |
| `docs/T22-CREDENTIALS.md` | 453 | périmètre credentials V1 |
| `docs/T24-RECON.md` | 197 | spécification reconnaissance T24 |
| `docs/NMAP-CAPABILITIES.md` | 144 | capacités Nmap |
| `docs/project-reference/dec-05-cred-01-preparation.md` | 312 | proposition de travail DEC-05/CRED-01 |

### 2.3 Paquet de référence et historique

| Emplacement | Fichiers Markdown | Statut |
|---|---:|---|
| `docs/project-reference/roadmap-v2.2-final/` | 10 | **PROPOSITION**, sauf l'ordre approuvé par DEC-02 |
| `docs/project-reference/historical-references/` | 22 | **historique, aucune autorité actuelle** |
| `docs/` hors `project-reference` | 10 | canonique ou spécifications techniques |

Le paquet V2.2 contient aussi des diffs, manifestes et sommes SHA-256. Il est conservé intégralement, sans réécriture. Sa présence dans le dépôt ne lui confère aucune autorité : `docs/project-reference/README.md` §B(5) et `MASTER-REFERENCE` §5bis le disent explicitement.

### 2.4 Espace d'échange `agent-exchange/`

| Mesure | Valeur |
|---|---:|
| Fichiers suivis dans `origin/a4-arena` | 128 |
| Fichiers Markdown suivis | 128 |
| Répertoires de tickets | 17 |
| Pièces à la racine | 20 |
| Dernière mise à jour de l'index | 2026-12-17 |

Répartition des pièces suivies : 33 `tool-01`, 21 `scan-01`, 20 racine, 18 `ecc-core-editor-adapters`, 6 `integration`, 5 `sxag-operational-setup`, 5 `cli-ux-01`, 4 `scan-sudo`, 3 `sentinel-netid-01`, 3 `findings-list-enrichment-01`, 2 `t20`, 2 `confidence-cli`, puis 1 chacun pour `validation`, `t25`, `t24`, `t23-b-silent-event-state`, `sxag-agent-architecture`, `sentinel-notif-01`.

**Constat immédiat :** l'index `agent-exchange/README.md` s'arrête au 2026-12-17 et ne couvre ni T20, ni T24, ni T25, ni les clôtures SCO-01/SCO-02/CRED-03/A2-01, ni OS-01/DEC-12, ni D6, ni REP-01, ni les rapports d'intégration de décembre. Il ignore aussi les répertoires `sco-01/`, `sco-02/`, `cred-03/`, `a2-01/`, `d6/`, `os-01/`, `verify-01/`, `rep-01/`, `cli-01/` qui n'existent que sur des branches non fusionnées.

---

## 3. Hiérarchie actuelle et problèmes

### 3.1 Hiérarchie déclarée

`docs/project-reference/README.md` §B déclare l'ordre suivant :

1. décisions explicites du propriétaire ;
2. `docs/MASTER-REFERENCE.md` (décisions et ordre approuvés) ;
3. `docs/IMPLEMENTATION-TRACKING.md` (état réel des livraisons) ;
4. paquet V2.2 (structure des tickets et spécifications, dans les limites de DEC-02) ;
5. documents historiques et propositions (aucune autorité).

`agent-exchange/README.md` ajoute une règle locale : l'autorité produit reste `MASTER-REFERENCE` ; aucune pièce de l'espace d'échange ne prend cette autorité, sauf si elle reproduit une décision propriétaire dont la source canonique est `MASTER-REFERENCE` §5.

### 3.2 Hiérarchie pratiquée

La hiérarchie pratiquée est différente :

- **Les décisions récentes sont dans `agent-exchange`, pas dans `MASTER-REFERENCE`.** Les rapports de clôture SCO-01, SCO-02, A2-01 et DEC-12 enregistrent des décisions propriétaires que `MASTER-REFERENCE` §5bis ignore encore. La règle de l'index est donc contournée de fait.
- **`IMPLEMENTATION-TRACKING` est à la fois la source d'état et une source de décisions.** Il contient des lignes « décision propriétaire », des réserves acceptées et des statuts d'acceptation, alors que sa mission déclarée est de refléter l'état des livraisons.
- **`MASTER-REFERENCE` §6 est utilisé comme feuille de route, mais il est faux sur l'état.** Les agents qui le lisent concluent que T20, SCAN-01, NOTIF et NETID ne sont pas livrés.
- **Les branches non fusionnées portent des documents qui se présentent comme canoniques.** `sco-01/dec-09-final-closure-01` modifie `MASTER-REFERENCE` et `IMPLEMENTATION-TRACKING` dans sa branche ; tant que la branche n'est pas fusionnée, ces modifications ne sont pas visibles dans `origin/a4-arena`.

### 3.3 Causes structurelles

1. **Absence de registre unique des décisions.** `MASTER-REFERENCE` §5 est un registre de fait, mais incomplet : DEC-01, DEC-06, DEC-10, DEC-13 et DEC-15 n'y figurent pas ; DEC-07, DEC-09, DEC-11 et DEC-12 y sont encore « non instruites » alors que des clôtures existent.
2. **Absence de vocabulaire de statut unique.** « Livré », « intégré », « accepté », « clos », « partiel », « proposition » sont employés sans définition stable. Un même ticket peut être `[x]` dans une section et « proposition » dans un tableau.
3. **Absence de règle d'impact documentaire appliquée.** Les livraisons de décembre ont produit des rapports et des commits, mais pas de mise à jour cohérente de `MASTER-REFERENCE` §6 ni de l'index `agent-exchange`.
4. **Branches de clôture non fusionnées.** Les décisions les plus récentes sont dans des branches poussées mais non fusionnées, ce qui crée une troisième couche d'autorité de fait.
5. **Index d'échange incomplet.** L'index a été créé le 2026-12-03 puis mis à jour le 2026-12-17 ; il n'a pas suivi les intégrations de décembre.

---

## 4. Tableau exhaustif des contradictions

Chaque ligne est vérifiée contre `origin/a4-arena` au 2026-12-24. Les références de ligne sont celles des documents à cette date.

### 4.1 Autorité, protocoles et gouvernance

| ID | Sujet | Source A | Source B | Réalité vérifiée | Impact | Lot |
|---|---|---|---|---|---|---|
| A-01 | Statut du protocole d'exécution | `AGENTS.md` l. 17 : le protocole d'exécution est `docs/SENTINELX-AGENT-ROUTING-ARCHITECTURE.md` | Ce document, l. 3-5 : « proposition opérationnelle à appliquer après validation du propriétaire » | Aucune validation propriétaire du protocole n'est enregistrée dans `MASTER-REFERENCE` | Les agents appliquent comme normatif un document qui se déclare proposition | 1 |
| A-02 | Deux documents de routage | `AGENTS.md` l. 8 : `sxag/AGENT-ROUTING.md` obligatoire | `docs/SENTINELX-AGENT-ROUTING-ARCHITECTURE.md` : protocole d'exécution | Les deux existent, avec des statuts différents (non normatif vs proposition) | Ambiguïté sur le document à suivre en cas de divergence | 1 |
| A-03 | Hiérarchie globale vs conflit réel | `docs/project-reference/README.md` §B : ordre global 1→5 | En cas de conflit MASTER §6.3 vs TRACKING, aucun critère par type d'information n'est donné | Les deux documents se contredisent sur T20, SCAN-01, NOTIF, NETID, TOOL-01 | Un agent ne peut pas trancher mécaniquement | 1 |
| A-04 | Décisions dans des branches non fusionnées | `agent-exchange/README.md` règle 4 : seule une décision reproduite depuis MASTER §5 fait autorité | Rapports SCO-01, SCO-02, A2-01, DEC-12 : décisions propriétaires absentes de MASTER §5 | Les décisions existent, mais uniquement sur des branches non fusionnées | Décisions réelles non opposables ; risque de perte | 2 |
| A-05 | Autorité du paquet V2.2 | `docs/project-reference/README.md` §B(4) : structure des tickets et spécifications de référence | `MASTER-REFERENCE` §5bis utilise le paquet V2.2 comme source des DEC, tout en le déclarant sans autorité | Le paquet est PROPOSITION ; seul l'ordre est approuvé par DEC-02 | Les définitions DEC sont lues comme si elles étaient approuvées | 1 |
| A-06 | Règle 4 de l'index d'échange | `agent-exchange/README.md` règle 4 | Les rapports de clôture se présentent comme porteurs de décisions | Contradiction de fait : la règle interdit ce que les rapports font | L'index ne peut pas indexer ses propres décisions | 1 |
| A-07 | Standard de preuve | `MASTER-REFERENCE` §12 : « présence d'un commit ≠ ticket terminé » | `MASTER-REFERENCE` §6.1 : tickets « livrés » sur la seule base de `git show --stat` | Le standard n'est pas appliqué uniformément | Statuts de §6.1 et §6.3 non comparables | 1 |
| A-08 | Points d'entrée obsolètes | `docs/project-reference/README.md` §D : `CLAUDE.md` « absent du dépôt » | `CLAUDE.md` est suivi dans `origin/a4-arena` (3 lignes de pointeur) ; `opencode.json` reste effectivement absent | Le README décrit un état antérieur pour `CLAUDE.md` | Les agents peuvent recréer un fichier déjà présent | 5 |

### 4.2 État du dépôt et du workspace

| ID | Sujet | Source A | Source B | Réalité vérifiée | Impact | Lot |
|---|---|---|---|---|---|---|
| B-01 | HEAD déclaré | `MASTER-REFERENCE` §2 l. 28 : `HEAD = 9034f01` | `origin/a4-arena` = `b7add93` (2026-12-24) | HEAD décalé de plusieurs semaines | Toute lecture de §2 est fausse | 3 |
| B-02 | État TOOL-01 | `MASTER-REFERENCE` §2 l. 35 : L3 lot 1 seulement, lots 2+ à faire | TOOL-01 L3 lots 2-5 et L4-L7 intégrés (`a76d9e8`) | L'état réel est bien plus avancé | Décisions et audits TOOL-01 mal orientés | 3 |
| B-03 | Workspace | `MASTER-REFERENCE` §2 l. 37 : fichiers non suivis `.vscode/`, `cli.py.rej` | Le checkout principal contient aussi des modifications de `cli.py`, `recon/device_fingerprint.py` et de nombreux fichiers non suivis | L'état décrit ne correspond pas au workspace observé | Risque d'écrasement de travail externe | 3 |
| B-04 | HEAD du suivi | `IMPLEMENTATION-TRACKING` l. 57 : HEAD vérifié 2026-12-06, `22f6b7a` | `origin/a4-arena` = `b7add93` | Suivi figé au 2026-12-06 | Les tests et statuts cités ne sont plus ceux de la base | 3 |
| B-05 | Workspace du suivi | `IMPLEMENTATION-TRACKING` l. 64-72 : liste de fichiers non commités de novembre | Le workspace a changé | Liste obsolète | Faux sentiment de maîtrise du workspace | 3 |

### 4.3 `MASTER-REFERENCE` §6 contre la réalité

| ID | Sujet | Source A | Source B | Réalité vérifiée | Impact | Lot |
|---|---|---|---|---|---|---|
| C-01 | T20 | `MASTER-REFERENCE` §6.3 l. 220 : « non implémenté » | `TRACKING` l. 678 : `CLOSED`, merge `23a8d04` | `23a8d04` est dans `origin/a4-arena` | Ticket livré présenté comme non commencé | 3 |
| C-02 | SENTINEL-NOTIF-01 | `MASTER-REFERENCE` §6.3 l. 222 : « non commencée » | `TRACKING` l. 1217 : implémenté et accepté le 2026-12-05, commit `9321143` | `9321143` est dans `origin/a4-arena` | Idem | 3 |
| C-03 | SENTINEL-NETID-01 | `MASTER-REFERENCE` §6.3 l. 223 : « non commencé — implémentation non autorisée » | `TRACKING` l. 724 : intégré avec réserves acceptées, merge `c2f6f4b` | `c2f6f4b` est dans `origin/a4-arena` | Idem | 3 |
| C-04 | SCAN-01 | `MASTER-REFERENCE` §6.3, titre « Tickets non implémentés » | La cellule SCAN-01 dit `LIVRÉ — OWNER ACCEPTED WITH RESERVATIONS` | `8ae0a85` est dans `origin/a4-arena` | Contradiction interne au tableau | 3 |
| C-05 | T24 | `MASTER-REFERENCE` §6.2 l. 181-191 : validation non effectuée | `T24-VALIDATION-REPORT.md` : `PASS WITH RESERVATIONS`, 177 tests | `c7ed823` est dans `origin/a4-arena` | Ticket intégré et validé présenté comme partiel | 3 |
| C-06 | T25 | `MASTER-REFERENCE` §6.2 l. 193-199 et §6.5 l. 253 : partiellement livré | `TRACKING` l. 804 : validé et clos le 2026-12-06, acceptation propriétaire | `f87b140` et `34a9149` sont dans `origin/a4-arena` | Idem | 3 |
| C-07 | TOOL-01 | `MASTER-REFERENCE` §6.6 l. 268-270 : lots 2+ non autorisés, acceptation non prononcée | `TRACKING` l. 228-258 : intégré `a76d9e8` | `a76d9e8` est dans `origin/a4-arena` ; l'acceptation globale reste effectivement non prononcée | Le statut « non autorisé » est faux ; le statut « non accepté » est vrai | 3 |
| C-08 | Tickets livrés omis | `MASTER-REFERENCE` §6.1 « Tickets livrés » | Liste limitée à T17, T16, P2-3/T12, T14, T18, T19, T23-A, D1-D4, B1-B7/C1, T26, T21, T23-B | T20, T22, T24, T25, SCAN-01, SCAN-SUDO-01, NETID, NOTIF, CLI-UX-01, REP-01, FINDINGS-LIST sont absents | La section « livrés » n'est pas exhaustive | 3 |
| C-09 | Ordre de la feuille de route | `MASTER-REFERENCE` §6.5 l. 248-253 : `Confidence CLI → T20` | Les livraisons vont jusqu'à CLI-UX-01 le 2026-12-24 | L'ordre n'a pas été mis à jour | Un agent croit que T20 est le prochain ticket | 3 |
| C-10 | Audit de commits de 2026-11-12 | `MASTER-REFERENCE` §6.4bis : « commits non consignés » | `85870ac` et `9034f01` sont consignés ailleurs (§6.4, §2) | Section historique présentée comme un état courant | Duplication et confusion | 5 |
| C-11 | T22 | `MASTER-REFERENCE` §6.2 : partiellement livré | `README.md` l. 66-72 : FTP, SNMP, SSH, SMB livrés, PDF non pris en charge | Le périmètre V1 est livré ; des réserves subsistent | Statut correct mais formule « partiel » ambiguë | 3 |
| C-12 | Acceptation globale TOOL-01 | `TRACKING` l. 228 : intégré sous réserves | `TRACKING` l. 106 : « TOOL-01 global non accepté » | Les deux sont vrais : intégré, non globalement accepté | La nuance n'est pas explicitée | 3 |

### 4.4 Décisions propriétaire

| ID | Sujet | Source A | Source B | Réalité vérifiée | Impact | Lot |
|---|---|---|---|---|---|---|
| D-01 | DEC-07 | `MASTER-REFERENCE` §5bis l. 145 : non instruite | `SCO-02-DEC-07-CLOSURE-01-REPORT.md` : Option A approuvée le 2026-12-25 | Décision réelle, branche `sco-02/dec-07-closure-01` non fusionnée | Décision non inscrite au registre | 2 |
| D-02 | DEC-09 | `MASTER-REFERENCE` §5bis l. 147 : non instruite | `SCO-01-DEC-09-FINAL-CLOSURE-01-REPORT.md` : approuvée le 2026-12-25 | Décision réelle, branche `sco-01/dec-09-final-closure-01` non fusionnée | Idem | 2 |
| D-03 | DEC-11 | `MASTER-REFERENCE` §5bis l. 148 : non instruite | `A2-01-DEC-11-FINAL-CLOSURE-01-REPORT.md` : acceptée et close documentairement | Décision réelle, implémentation `9c8953b` non fusionnée | Décision et code dans deux états différents | 2 |
| D-04 | DEC-12 | `MASTER-REFERENCE` §5bis l. 149 : non instruite | `OS-01-DEC-12-CLOSURE-REPORT.md` : `CLOSED`, timeout fixe 60 s, 2026-12-24 | Décision réelle, branche non fusionnée | Idem | 2 |
| D-05 | DEC-16 | `MASTER-REFERENCE` §5bis l. 151 : non instruite | `TRACKING` l. 843 : REP-01 « Proposition / DEC-16 » | Le code REP-01 est intégré (`c04ed50`) et le libellé DEC-16 est de fait appliqué | Décision non inscrite, code déjà livré | 2 |
| D-06 | DEC-04 | `MASTER-REFERENCE` §5 l. 102 : « examinée au moment du ticket » | §5bis l. 144 : « non instruite » ; D6 diagnostic recommande C2 | Aucune décision propriétaire, aucune implémentation | D6 reste bloqué ; deux formulations pour un même statut | 2 |
| D-07 | DEC-01, DEC-06, DEC-10, DEC-13, DEC-15 | Absents de `MASTER-REFERENCE` | Le paquet V2.2 les définit ou les déclare résolus | Le registre canonique ne les connaît pas | Un agent qui cite DEC-13 ne trouve aucune entrée | 2 |
| D-08 | DEC-14, DEC-17 | `MASTER-REFERENCE` §5bis : non instruites | Aucune définition canonique | Bloquants cités par TOOL-01/CRED-03 | Dépendances non résolvables | 2 |

### 4.5 Tickets, preuves et traçabilité

| ID | Sujet | Source A | Source B | Réalité vérifiée | Impact | Lot |
|---|---|---|---|---|---|---|
| E-01 | REP-01 | `TRACKING` l. 843 : « Proposition » | `A4-ARENA-PASS-BRANCHES-INTEGRATION-REPORT.md` : `PASS`, `INTEGRATED`, merge `8ea9ffb` | `c04ed50` et `8ea9ffb` sont dans `origin/a4-arena` | Ticket livré présenté comme proposition | 3 |
| E-02 | CLI-01 | `TRACKING` l. 855 : « Proposition non autorisée » | Rapport d'intégration : `PASS_WITH_RESERVATIONS`, `INTEGRATED`, merge `5f21969` | `38fa60d` et `5f21969` sont dans `origin/a4-arena` | Idem | 3 |
| E-03 | CRED-03 | `TRACKING` l. 849 : « Proposition » | `CRED-03-OBSOLETE-CLOSURE-01-REPORT.md` : `CLOSED — OBSOLETE`, décision du 2026-12-25 | Branche de clôture non fusionnée | Statut réel non visible | 2 |
| E-04 | SCO-01, SCO-02 | `TRACKING` l. 845-846 : « Partiel », « Décision produit » | Rapports de clôture : `CLOSED`, décisions DEC-09/DEC-07 | Branches non fusionnées | Idem | 2 |
| E-05 | A2-01 | `TRACKING` l. 847 : « Proposition » | Clôture : `CLOSED — PASS WITH RESERVATIONS`, implémentation `9c8953b` | `9c8953b` n'est pas dans `origin/a4-arena` | Clos documentairement, non livré | 2 |
| E-06 | OS-01 | `TRACKING` l. 844 : « Hypothèse ; mesure requise » | DEC-12 close ; mesure réelle `NOT REPRODUCED` ; correctif `30439f6` | Branche de correctif non fusionnée ; OS-01 non accepté | Statut hybride non expliqué | 2 |
| E-07 | SCAN-SUDO-01 | Aucune entrée dédiée dans `TRACKING` | Rapport d'intégration : `PASS`, `INTEGRATED`, merge `6c0b746` | `faa31cd` et `6c0b746` sont dans `origin/a4-arena` | Ticket livré non suivi | 3 |
| E-08 | FINDINGS-LIST-ENRICHMENT-01 | Aucune entrée dédiée dans `TRACKING` | Rapport d'intégration : `PASS`, `INTEGRATED`, merge `70fcf95` | `a351792` et `70fcf95` sont dans `origin/a4-arena` | Idem | 3 |
| E-09 | Entrée REP-01 absente | `TRACKING` ne contient qu'une ligne de tableau | Aucune section de livraison | La livraison est pourtant intégrée | Preuve de livraison non documentée | 3 |
| E-10 | Preuves citées inexistantes | `A4-ARENA-PASS-BRANCHES-INTEGRATION-REPORT.md` cite `agent-exchange/rep-01/REP-01-REPORT.md`, `FOUR-TICKETS-GLOBAL-REPORT.md`, `agent-exchange/cli-01/CLI-01-REPORT.md` | `git log --all --diff-filter=A` ne trouve aucun de ces trois chemins | Les rapports n'ont jamais existé dans Git | Chaîne de preuve incomplète | 4 |
| E-11 | Rapport CLI-01 mal placé | Branche `cli-01/cancellation-diagnostic-01` sur `origin` = `b7add93` | Le rapport est commité sur `verify-01/diagnostic-01` (`75d1783`) et localement sur `sco-03/...` (`bdfd9a1`) | Branche `cli-01` ne contient pas son rapport | Traçabilité trompeuse | 4 |
| E-12 | Branche D6 vide | Branche `d6/c3-implementation-01` | Elle pointe sur `b7add93`, soit exactement `origin/a4-arena` | Aucun commit, aucun rapport | Le nom suggère une implémentation inexistante | 4 |
| E-13 | Branche SCO-03 mal nommée | Branche `sco-03/ports-kb-coverage-improvement-01` | Elle contient le rapport CLI-01, pas de travail SCO-03 | SCO-03 n'a ni branche ni rapport | Confusion de ticket | 4 |
| E-14 | T24 sans acceptation | `T24-VALIDATION-REPORT.md` : `PASS WITH RESERVATIONS` | Aucune acceptation propriétaire consignée | Intégré `c7ed823`, mais réserve `Exposure.UNKNOWN` ouverte | Ne pas confondre validation et acceptation | 2/3 |
| E-15 | T20 interne | `TRACKING` l. 677 : `[x] CLOSED` | `TRACKING` l. 714 : « acceptation finale et fusion réservées au propriétaire » | La fusion `23a8d04` est déjà faite | Le mot `CLOSED` surinterprète l'état | 3 |
| E-16 | D5 « non poussé » | `TRACKING` l. 839 : `3d17dd7` « (non poussé) » | `3d17dd7` est ancêtre de `origin/a4-arena` | Le commit est poussé | Le suivi sous-estime l'avancement | 3 |
| E-17 | D1 « non poussé » | `TRACKING` l. 840 : `163a73c` « (non poussé) » | `163a73c` est ancêtre de `origin/a4-arena` | Le commit est poussé | Idem | 3 |

### 4.6 Doublons, index et documents secondaires

| ID | Sujet | Source A | Source B | Réalité vérifiée | Impact | Lot |
|---|---|---|---|---|---|---|
| F-01 | Index d'échange figé | `agent-exchange/README.md` : dernière mise à jour 2026-12-17 | Intégrations du 2026-12-20 au 2026-12-24 | 10+ pièces non indexées | L'index n'est plus un index | 4 |
| F-02 | Règle de l'index non appliquée | `agent-exchange/README.md` : « toute pièce ajoutée doit recevoir une ligne » | Plusieurs pièces ajoutées sans ligne | Règle violée | Perte de découvrabilité | 4 |
| F-03 | NETID dupliqué | `TRACKING` l. 718-739 : entrée « Tâches terminées » | `TRACKING` l. 1240-1302 : « Spécification initiale » | Deux entrées pour le même ticket | Risque de mise à jour d'une seule copie | 5 |
| F-04 | CLI-UX-01 à deux chaînes | `TRACKING` l. 742-765 : CLI-UX-01-B `CLOSED` `6d051a4` | `TRACKING` l. 1023-1049 : CLI-UX-01 intégré `b30a4d7` | Deux périmètres différents, mais aucun renvoi explicite | Un lecteur peut croire à deux tickets concurrents | 5 |
| F-05 | TOOL-01 auto-contradictoire | `TRACKING` l. 88-110 : « aucune fusion » | `TRACKING` l. 228-258 : « intégré `a76d9e8` » | Le second est le plus récent et le plus précis | Un agent peut conclure à tort que TOOL-01 n'est pas intégré | 5 |
| F-06 | Tâche en cours | `TRACKING` l. 666-668 : « Aucune tâche en cours » | `TRACKING` l. 88 : « Ticket actif : TOOL-01 » | Contradiction interne | Le prochain agent ne sait pas quoi reprendre | 5 |
| G-01 | README racine | `README.md` l. 65-68 : plusieurs `🟡 Partiel` | Statuts MASTER/TRACKING par ticket | Vision produit volontairement agrégée, non alignée ticket par ticket | Divergence de lecture, non bloquante | 5 |
| G-02 | Steering Kiro | `.kiro/steering/sentinelX.md` §M « Development Order — 20 Tickets » | `MASTER-REFERENCE` §6.5 / DEC-02 | Troisième ordre de développement | Un agent Kiro peut suivre un ordre différent | 5 |
| G-03 | README project-reference | `docs/project-reference/README.md` §D : `CLAUDE.md` absent | `CLAUDE.md` existe et est suivi (3 lignes) | Description obsolète | Confusion sur les points d'entrée | 5 |
| G-04 | Historique tentant | `docs/project-reference/historical-references/` contient d'anciens MASTER/TRACKING | `README` les déclare sans autorité | Les fichiers n'ont pas de bandeau interne « historique » | Risque de citation accidentelle | 5 |

**Total : 8 contradictions d'autorité, 5 d'état du dépôt, 12 MASTER §6, 8 décisions, 17 tickets/preuves, 9 index/secondaires = 59 constats.**

---

## 5. État réel des décisions

Le registre canonique est `docs/MASTER-REFERENCE.md` §5 et §5bis. À la date de l'audit, il est incomplet. Le tableau ci-dessous donne l'état réel, en distinguant **décision enregistrée** et **décision rapportée par une branche non fusionnée**.

| DEC | Objet | Statut canonique actuel | Statut réel vérifié | Preuve / source | Action de réconciliation |
|---|---|---|---|---|---|
| DEC-01 | Emplacement de la spec A1 | Absent | Résolu de fait : `docs/SENTINEL-TCP-STATES.md` | Paquet V2.2 `PLAN` §10, convention `docs/SENTINEL-*` | Inscrire comme résolu dans §5bis |
| DEC-02 | Validation du plan V2.2 | Approuvée (MASTER l. 91 ; README l. 42) | Approuvée le 2026-11-13 | MASTER §5, README §B | Conserver ; rappeler que seul l'ordre est approuvé |
| DEC-03 | Libellé exact de D1 | Approuvée Option A (MASTER l. 101 ; TRACKING l. 827) | Approuvée | MASTER §5, `SENTINEL-TCP-STATES.md` §7.3 | Conserver |
| DEC-04 | Politique D6 (C1/C2/C3) | Non instruite | **Ouverte** : diagnostic complet, recommandation C2, aucune implémentation | `D6-BASELINE-POLICY-DIAGNOSTIC-01-REPORT.md`, `D6-C2-C3-IMPLEMENTATION-FEASIBILITY-01-REPORT.md` | Inscrire « ouverte ; diagnostic disponible ; recommandation C2 non approuvée » |
| DEC-05 | Exécution privilégiée creds | Partiellement tranchée (MASTER l. 109-123) | Partiellement tranchée : refus root, pas de migration, vault inchangé ; questions ouvertes | MASTER §5, TRACKING §DEC-05 | Conserver ; ne pas clore |
| DEC-06 | SSH sans candidats génériques | Absent | Résolu de fait : CRED-02 conforme | MASTER l. 103, paquet V2.2 | Inscrire comme résolu |
| DEC-07 | Port `info` dans le score global | Non instruite | **Approuvée Option A le 2026-12-25** (statu quo) | `SCO-02-DEC-07-CLOSURE-01-REPORT.md`, branche `sco-02/dec-07-closure-01` | Inscrire dans §5 après fusion de la clôture |
| DEC-08 | Règle ports 512–514 | Non instruite | **Ouverte** : aucune décision, aucun travail | MASTER §5bis, TRACKING l. 850 | Conserver ouverte |
| DEC-09 | Libellé « CVSS » | Non instruite | **Approuvée le 2026-12-25** ; diagnostic `NOT REPRODUCED` | `SCO-01-DEC-09-FINAL-CLOSURE-01-REPORT.md` | Inscrire dans §5 après fusion |
| DEC-10 | Réseau `192.168.57.0/24` | Absent | Résolu de fait : NET-01 non reproduit, DEC-10 retiré | MASTER l. 104, paquet V2.2 | Inscrire comme retiré/résolu |
| DEC-11 | Résolution d'identifiants courts | Non instruite | **Approuvée Option 1 le 2026-12-25** ; implémentation `9c8953b` non fusionnée | `A2-01-DEC-11-FINAL-CLOSURE-01-REPORT.md` | Inscrire la décision ; statuer séparément sur la fusion du code |
| DEC-12 | Délai OS Nmap | Non instruite | **Close le 2026-12-24** : timeout fixe 60 s ; OS-01 non accepté | `OS-01-DEC-12-CLOSURE-REPORT.md`, mesure `NOT REPRODUCED` | Inscrire dans §5 après fusion |
| DEC-13 | Révision ARENA §9.6 | Absent | Résolue/superseded par la politique A1 | MASTER l. 105, paquet V2.2 | Inscrire comme superseded |
| DEC-14 | Chemins absolus non portables | Non instruite | **Ouverte** ; aucun correctif canonique | MASTER §5bis, paquet V2.2 | Conserver ouverte |
| DEC-15 | Réserve redémarrages R7 | Absent | Résolue/documentée comme conséquence de R7 | MASTER l. 99, paquet V2.2 | Inscrire comme documentée |
| DEC-16 | Libellé « Affichées » (REP-01) | Non instruite | **De fait appliquée** par `c04ed50` ; aucune décision enregistrée | `8ea9ffb`, `c04ed50` | Faire ratifier et inscrire, ou rouvrir |
| DEC-17 | Normalisation Unicode du coffre | Non instruite | **Ouverte** ; CRED-03 passphrase `BLOCKED`, contrat T22 prévaut | `CRED-03-PASSPHRASE-MESSAGE-FIX-01-REPORT.md` | Conserver ouverte |

**Lecture :** sur 17 identifiants, 2 sont déjà inscrits et approuvés (DEC-02, DEC-03) ; 5 sont absents du registre canonique (DEC-01, DEC-06, DEC-10, DEC-13, DEC-15) ; 4 sont approuvés ou clos mais non inscrits (DEC-07, DEC-09, DEC-11, DEC-12) ; 1 est de fait appliqué sans décision (DEC-16) ; 1 est partiellement tranché (DEC-05) ; 4 restent réellement ouverts (DEC-04, DEC-08, DEC-14, DEC-17).

---

## 6. État réel des tickets

### 6.1 Vocabulaire normalisé proposé

Pour supprimer les ambiguïtés, le suivi doit employer cinq états distincts :

| État | Définition | Vérification |
|---|---|---|
| `NON COMMENCÉ` | aucun code, aucune décision | aucune branche, aucun commit |
| `DIAGNOSTIC` | étude ou mesure livrée, pas de code produit | rapport + branche de diagnostic |
| `INTÉGRÉ` | commit présent dans `origin/a4-arena` | `git merge-base --is-ancestor` |
| `ACCEPTÉ` / `ACCEPTÉ AVEC RÉSERVES` | décision propriétaire explicite et datée | document de décision, pas un rapport d'agent |
| `CLÔTURÉ DOCUMENTAIREMENT` | décision et clôture écrites, mais code éventuel non intégré | rapport de clôture + branche |

`INTÉGRÉ` et `ACCEPTÉ` sont indépendants. Un ticket peut être intégré sans être accepté (T24, REP-01, CLI-01, TOOL-01) ou accepté sans être intégré (A2-01).

### 6.2 Tableau des tickets

| Ticket | Preuve Git | État normalisé | Acceptation propriétaire | Contradiction documentaire |
|---|---|---|---|---|
| T20 | `23a8d04` IN | INTÉGRÉ | Non consignée explicitement ; réserve de `TRACKING` l. 714 | MASTER §6.3 dit non implémenté |
| T21 | `5e2be6b` IN | INTÉGRÉ / ACCEPTÉ | Déviation critère 7 acceptée 2026-11-08 | Aucune |
| T22 | `fafd5ff`, `6ad9a86` IN | INTÉGRÉ, périmètre V1 livré | Accepté avec réserves (MASTER §6.2) | « Partiel » ambigu |
| T23-A | `d5459d3`, `a4ee6a6`, `016df75` IN | INTÉGRÉ | Oui | Aucune |
| T23-B | `3657498` IN | INTÉGRÉ / CLOS | Oui, réserves acceptées | Aucune |
| T24 | `c7ed823` IN | INTÉGRÉ ; validation `PASS WITH RESERVATIONS` | **Non consignée** ; réserve `Exposure.UNKNOWN` | MASTER §6.2 et TRACKING l. 783 disent partiel |
| T25 | `f87b140`, `34a9149` IN | INTÉGRÉ / CLOS | Oui, 2026-12-06 | MASTER §6.2 et §6.5 disent partiel |
| T26 | `ec1d6a2`, `8288cee` IN | INTÉGRÉ | Oui | Aucune |
| SCAN-01 | `8ae0a85` IN | INTÉGRÉ / ACCEPTÉ AVEC RÉSERVES | Oui, 2026-12-17 | MASTER §6.3 le classe « non implémenté » |
| SCAN-SUDO-01 | `6c0b746` IN | INTÉGRÉ / PASS | Non détaillée | **Aucune entrée dans TRACKING** |
| SENTINEL-NETID-01 | `c2f6f4b` IN | INTÉGRÉ AVEC RÉSERVES ; `PARTIAL` conservé | Oui, 3 réserves | MASTER §6.3 dit non commencé |
| SENTINEL-NOTIF-01 | `9321143` IN | INTÉGRÉ / ACCEPTÉ | Oui, 2026-12-05 | MASTER §6.3 dit non commencé |
| SENTINEL-LIST-01 | `187f3f5` IN | INTÉGRÉ / ACCEPTÉ AVEC RÉSERVES | Oui | Aucune |
| SENTINEL-MONITOR R1-R4 | `187f3f5` IN | INTÉGRÉ / ACCEPTÉ AVEC RÉSERVES | Oui, 2 réserves | Aucune |
| CLI-UX-01-B | `6d051a4`, `87f42bc` IN | INTÉGRÉ / CLOS | Oui | Deux chaînes CLI-UX-01 |
| CLI-UX-01 | `b30a4d7` IN | INTÉGRÉ ; réserve d'environnement | Oui, PASS WITH RECORDED RESERVATION | Aucune majeure |
| REP-01 | `c04ed50`, `8ea9ffb` IN | INTÉGRÉ / PASS | **Non consignée** ; DEC-16 non instruite | TRACKING l. 843 dit proposition |
| FINDINGS-LIST-ENRICHMENT-01 | `a351792`, `70fcf95` IN | INTÉGRÉ / PASS | Oui (rapport final) | **Aucune entrée dans TRACKING** |
| CLI-01 | `38fa60d`, `5f21969` IN | INTÉGRÉ / PASS WITH RESERVATIONS | Non consignée ; contrat d'annulation ouvert | TRACKING l. 855 dit non autorisé |
| CONFIDENCE-CLI | `85870ac`, `7fe08ed` IN | INTÉGRÉ / ACCEPTÉ | Oui, 2026-12-17 | Aucune |
| CVE-SAFETY-01 | `0fdb701`, `1707d34`, `7984d36` IN | INTÉGRÉ / CLOS AVEC RÉSERVES | Oui, 2026-12-17 | Aucune |
| A1 | `187f3f5` IN | INTÉGRÉ / ACCEPTÉ AVEC RÉSERVES | Oui, 2 réserves | Aucune |
| D5 | `3d17dd7` IN | INTÉGRÉ / ACCEPTÉ AVEC RÉSERVES | Oui | `TRACKING` dit « non poussé » alors que le commit est dans `origin/a4-arena` |
| D1 | `163a73c` IN | INTÉGRÉ / ACCEPTÉ | Oui, 2026-11-26 | `TRACKING` dit « non poussé » alors que le commit est dans `origin/a4-arena` |
| CRED-01 | IN (historique) | INTÉGRÉ / ACCEPTÉ AVEC RÉSERVES | Oui | Aucune |
| TOOL-01 | `a76d9e8` IN | INTÉGRÉ ; acceptation globale non prononcée | Ratifications A/B/C 2026-12-22 ; C26/C28 ouverts | MASTER §6.6 dit lots 2+ non autorisés |
| A2-01 | `9c8953b` **OUT** | CLÔTURÉ DOCUMENTAIREMENT ; code non intégré | Oui, DEC-11, 2026-12-25 | TRACKING l. 847 dit proposition |
| SCO-01 | Aucun code ; `32cc5b6` OUT | CLÔTURÉ DOCUMENTAIREMENT ; `NOT REPRODUCED` | Oui, DEC-09, 2026-12-25 | TRACKING l. 845 dit partiel |
| SCO-02 | Aucun code ; `89cd894` OUT | CLÔTURÉ DOCUMENTAIREMENT ; Option A | Oui, DEC-07, 2026-12-25 | TRACKING l. 846 dit décision produit |
| CRED-03 | Aucun code ; `23f549a` OUT | CLÔTURÉ DOCUMENTAIREMENT ; obsolète | Oui, 2026-12-25 | TRACKING l. 849 dit proposition |
| OS-01 | `30439f6` OUT ; `f805554` OUT | DEC-12 close ; OS-01 non accepté | Partielle (DEC-12 seulement) | TRACKING l. 844 dit hypothèse |
| D6 | Aucun code ; `60b1afd`, `c823e04` OUT | DIAGNOSTIC ; DEC-04 ouverte | Non | MASTER §5bis non instruite |
| SCO-03 | Aucun travail | NON COMMENCÉ | Non | DEC-08 ouverte |
| VERIFY-01 | `75d1783` OUT | DIAGNOSTIC | Non | TRACKING l. 851 dit décision |
| DOC-02 | `1741413` OUT | NON INTÉGRÉ ; proposition | Non | TRACKING l. 852 dit proposition |
| A2-02 | Aucun code | RÉSOLU DE FAIT | Oui (documentation) | TRACKING l. 853 dit proposition |

### 6.3 Points de vigilance

- **T24** : le rapport de validation dit `PASS WITH RESERVATIONS` et le rapport d'intégration dit `PASS WITH RESERVATIONS`. Aucun document ne dit « accepté par le propriétaire ». Le statut réel est donc **intégré et validé**, pas **accepté**.
- **REP-01** : le code applique exactement le libellé proposé par DEC-16. On ne peut pas en déduire que DEC-16 est approuvée : c'est une implémentation anticipée, à ratifier ou à rouvrir.
- **CLI-01** : le rapport d'intégration le dit `PASS_WITH_RESERVATIONS` et `INTEGRATED`. Le diagnostic d'annulation, lui, constate que le contrat à trois états n'est pas décidé. Les deux sont compatibles : le code est intégré, le sujet de conception reste ouvert.
- **TOOL-01** : l'intégration `a76d9e8` est réelle, les ratifications A/B/C sont réelles, mais C26/C28, la réserve DTD et l'acceptation globale restent ouvertes. Le mot « intégré » ne doit jamais être lu comme « accepté ».
- **A2-01** : la clôture documentaire est réelle, mais `9c8953b` n'est pas dans `origin/a4-arena`. Un utilisateur de la branche canonique ne bénéficie pas de DEC-11.

---

## 7. État des branches et de l'intégration

### 7.1 Base et branche principale

| Élément | Valeur |
|---|---|
| `origin/a4-arena` | `b7add939ec5583292e8a87c4f56a82bb651ba794` (2026-12-24) |
| `origin/main` | `8366722f742fcab0c76881b3b74629025b84eb44` |
| `a4-arena` dans `main` | **non** |
| Dernier commit de `a4-arena` | `docs(sxag): record OpenCode all-mode delegation documentation conflict` |

`a4-arena` est la branche d'intégration de fait. `main` n'a pas reçu les livraisons de décembre. Aucune fusion vers `main` n'est autorisée par les documents.

### 7.2 Branches de livraison fusionnées dans `a4-arena`

| Ticket | Commit(s) vérifié(s) IN | Preuve |
|---|---|---|
| T20 | `23a8d04` | merge T20 |
| T24 | `c7ed823`, `be6772f` | merge T24 + mise à jour de base |
| T25 | `f87b140`, `34a9149` | commits directs |
| SCAN-01 | `8ae0a85` (source `5306003`) | merge `scan-01/lot3` |
| SCAN-SUDO-01 | `6c0b746` (source `faa31cd`) | merge |
| NETID | `c2f6f4b` (source `301c134`) | merge |
| NOTIF | `9321143` | commit direct |
| CLI-UX-01-B | `6d051a4`, `87f42bc` | merge + correctif |
| CLI-UX-01 | `b30a4d7` (source `638fad1`) | merge `--no-ff` |
| REP-01 | `8ea9ffb` (source `c04ed50`) | merge |
| FINDINGS-LIST | `70fcf95` (source `a351792`) | merge |
| CLI-01 | `5f21969` (source `38fa60d`) | merge |
| TOOL-01 | `a76d9e8` (source `29adbb7`, `9f3e411`) | merge |
| CONFIDENCE-CLI | `85870ac`, `7fe08ed` | commit + revue |
| CVE-SAFETY-01 | `0fdb701`, `1707d34`, `7984d36` | commits |
| A1 / D5 / D1 | `187f3f5`, `3d17dd7`, `163a73c` | commits |
| SMB-01..05 | `6274446`, `1641eec`, `ed646fc`, `ac2d6bd` | commits |

### 7.3 Branches poussées mais non fusionnées

| Branche | SHA | Contenu | Décision portée | État |
|---|---|---|---|---|
| `origin/sco-01/dec-09-final-closure-01` | `32cc5b6` | rapport + MASTER + TRACKING | DEC-09 approuvée | à fusionner (Lot 2) |
| `origin/sco-02/dec-07-closure-01` | `89cd894` | rapport + MASTER + TRACKING | DEC-07 Option A | à fusionner (Lot 2) |
| `origin/cred-03/obsolete-closure-01` | `23f549a` | rapport + TRACKING | CRED-03 obsolète | à fusionner (Lot 2) |
| `origin/a2-01/dec-11-final-closure-01` | `ec10707` | rapport + MASTER + TRACKING | DEC-11 acceptée | à fusionner (Lot 2) |
| `origin/a2-01/dec-11-implementation-01` | `9c8953b` | code DEC-11 | — | à statuer (Lot 2/3) |
| `origin/docs/dec-12-closure` | `6bd97d3` | rapport + MASTER + TRACKING + index | DEC-12 close | à fusionner (Lot 2) |
| `origin/os-01/timeout-handling-01` | `30439f6` | correctif ciblé OS-01 | — | à statuer (Lot 3) |
| `origin/os-01/real-vm-measurement-02` | `f805554` | mesure réelle `NOT REPRODUCED` | — | preuve à archiver |
| `origin/d6/baseline-policy-diagnostic-01` | `60b1afd` | diagnostic D6 | — | preuve à archiver |
| `origin/d6/c2-c3-implementation-study-01` | `c823e04` | étude de faisabilité C2/C3 | — | preuve à archiver |
| `origin/verify-01/diagnostic-01` | `75d1783` | rapport VERIFY-01 + rapport CLI-01 | — | à indexer (Lot 4) |
| `origin/doc-02/impl` | `1741413` | travaux DOC-02 | — | à statuer (Lot 3) |

### 7.4 Preuves manquantes et branches mal nommées

- Trois chemins cités par le rapport d'intégration n'existent dans **aucun** commit : `agent-exchange/rep-01/REP-01-REPORT.md`, `agent-exchange/FOUR-TICKETS-GLOBAL-REPORT.md`, `agent-exchange/cli-01/CLI-01-REPORT.md`. La vérification `git log --all --diff-filter=A -- <chemin>` est vide.
- `cli-01/cancellation-diagnostic-01` sur `origin` pointe sur `b7add93` (aucun commit propre). Le rapport CLI-01 a été commité sur `verify-01/diagnostic-01` (`75d1783`) et, localement, sur une branche nommée `sco-03/ports-kb-coverage-improvement-01` (`bdfd9a1`).
- `d6/c3-implementation-01` pointe sur `b7add93` : aucun travail.
- `sco-03/ports-kb-coverage-improvement-01` ne contient aucun travail SCO-03.
- `agent-exchange/rep-01/`, `agent-exchange/cli-01/`, `agent-exchange/sco-01/`, `agent-exchange/sco-02/`, `agent-exchange/cred-03/`, `agent-exchange/a2-01/`, `agent-exchange/d6/`, `agent-exchange/os-01/`, `agent-exchange/verify-01/` ne sont pas suivis dans `origin/a4-arena`.

---

## 8. Architecture documentaire cible

### 8.1 Principe

**Un contenu normatif unique par type d'information, des points d'entrée qui pointent, un espace de preuve versionné et indexé, un historique gelé.**

L'architecture cible ne crée pas de registre parallèle. Elle renforce les documents existants et déplace la charge de la preuve vers les bons fichiers.

### 8.2 Autorité par type d'information

| Type d'information | Document autoritaire | Ne fait pas autorité |
|---|---|---|
| Périmètre produit, architecture, pipeline | `docs/MASTER-REFERENCE.md` §1-4, §10 | README, steering, paquet V2.2 |
| Décision propriétaire (approuvée, close, rouverte) | `docs/MASTER-REFERENCE.md` §5, entrée DEC-xx datée | rapports `agent-exchange`, branches de clôture, V2.2 |
| État d'un ticket (code, commits, tests, réserves, acceptation) | `docs/IMPLEMENTATION-TRACKING.md` | MASTER §6, rapports de mission, index d'échange |
| Contrat technique d'un domaine | `docs/SENTINEL-*.md`, `docs/T22-CREDENTIALS.md`, `docs/T24-RECON.md`, `docs/NMAP-CAPABILITIES.md` | rapports d'implémentation |
| Procédure d'exécution des agents | `docs/SENTINELX-AGENT-ROUTING-ARCHITECTURE.md`, après validation propriétaire | `sxag/AGENT-ROUTING.md` (routage seul) |
| Navigation et ordre de lecture | `docs/project-reference/README.md`, `AGENTS.md`, `CLAUDE.md`, `README.md` | tout document de mission |
| Preuve, diagnostic, revue, rapport | `agent-exchange/<ticket>/` | aucun statut produit |
| Structure des tickets et définitions historiques | `docs/project-reference/roadmap-v2.2-final/` (PROPOSITION) | aucune décision, sauf ordre DEC-02 |
| Versions antérieures et audits | `docs/project-reference/historical-references/` | aucune |

**Règle de conflit :** si deux documents se contredisent, appliquer l'ordre ci-dessus **par type**. Une contradiction entre `MASTER §6` et `TRACKING` se tranche en faveur de `TRACKING` pour l'état, et en faveur de `MASTER §5` pour la décision. Une contradiction entre `TRACKING` et un rapport de mission se tranche en faveur de `TRACKING` après vérification Git.

**Règle d'inscription :** une décision propriétaire ne devient opposable qu'après inscription dans `MASTER §5` avec identifiant, date, source et statut. Un rapport de clôture peut la rapporter, pas la remplacer.

### 8.3 Arborescence cible

```text
RACINE
  AGENTS.md ...................... instructions + pointeurs (concis)
  CLAUDE.md ...................... 3 lignes de pointeur
  README.md ...................... vitrine non normative

docs/
  project-reference/
    README.md ................... point d'entrée + hiérarchie par type
    dec-05-cred-01-preparation.md  proposition de travail
    roadmap-v2.2-final/ ......... PROPOSITION (ordre DEC-02)
    historical-references/ ...... HISTORIQUE gelé, aucune autorité
  MASTER-REFERENCE.md ........... CANONIQUE : produit + décisions (§5, §5bis)
  IMPLEMENTATION-TRACKING.md .... CANONIQUE : état des tickets
  SENTINEL-*.md ................. contrats techniques
  T22-CREDENTIALS.md ............ contrat credentials
  T24-RECON.md .................. spécification reconnaissance
  NMAP-CAPABILITIES.md .......... capacités Nmap
  SENTINELX-AGENT-ROUTING-ARCHITECTURE.md  protocole d'exécution

sxag/
  AGENT-ROUTING.md .............. politique de routage non normative
  memory/ ....................... checkpoints et handoffs

agent-exchange/
  README.md ..................... index exhaustif, mis à jour à chaque pièce
  <ticket>/ ..................... preuves, rapports, diagnostics
  integration/ .................. rapports d'intégration
  documentation/ ................ audits documentaires (dont ce rapport)
```

Aucun nouveau registre de décisions, aucun second protocole, aucun modèle de mission dupliqué.

### 8.4 Cycle de vie des documents

| État | Signification | Règle |
|---|---|---|
| `OPEN` | travail en cours ou décision non tranchée | peut évoluer |
| `COMPLETED` | livraison terminée, preuve figée | ne se réécrit plus ; correction = addendum ou `-R2` |
| `SUPERSEDED` | remplacé | doit pointer vers un successeur nommé |
| `HISTORICAL` | version antérieure, audit ancien | aucune autorité, jamais utilisé pour un statut |
| `PROPOSITION` | document non approuvé | ne peut pas fonder une décision |

### 8.5 Ce qui reste historique

Restent historiques, sans autorité actuelle, et ne doivent pas être « corrigés » :

- `docs/project-reference/historical-references/**` (22 fichiers Markdown) ;
- les versions antérieures de `MASTER-REFERENCE`, `IMPLEMENTATION-TRACKING`, `PLAN-tickets-global` et `SENTINEL-TCP-STATES` dans ce dossier ;
- les audits et rapports de mission antérieurs à leur intégration ;
- les variantes d'audit TOOL-01 L3 (7 versions) et les doublons L1/L2 ;
- les rapports de diagnostic D6, OS-01, VERIFY-01, CLI-01 tant qu'ils ne sont pas intégrés.

Le paquet `roadmap-v2.2-final/` n'est pas historique : c'est une **proposition de référence** conservée pour ses définitions, avec un seul élément approuvé, l'ordre DEC-02.

---

## 9. Plan de réconciliation par lots

Le plan respecte une contrainte : **aucune décision n'est créée, aucune preuve n'est supprimée, aucune réserve n'est convertie en PASS**. Chaque lot est un ensemble de modifications documentaires vérifiables.

### Lot 1 — Autorité

**Objectif :** rendre la hiérarchie opératoire par type d'information et supprimer les ambiguïtés de protocole.

**Entrées :** `docs/project-reference/README.md`, `AGENTS.md`, `docs/SENTINELX-AGENT-ROUTING-ARCHITECTURE.md`, `sxag/AGENT-ROUTING.md`, `agent-exchange/README.md`.

**Actions :**

1. Remplacer l'ordre global de `docs/project-reference/README.md` §B par un tableau « type d'information → document autoritaire → documents non autoritaires ».
2. Ajouter la règle : une décision propriétaire n'est opposable qu'après inscription dans `MASTER §5` avec date et source.
3. Dans `AGENTS.md`, distinguer explicitement :
   - `docs/SENTINELX-AGENT-ROUTING-ARCHITECTURE.md` = protocole d'exécution, à valider par le propriétaire ;
   - `sxag/AGENT-ROUTING.md` = politique de routage non normative.
4. Dans l'en-tête du protocole, remplacer « proposition à appliquer après validation » par le statut réel décidé par le propriétaire (validé v1.1, ou maintenu proposition avec mention explicite).
5. Dans `agent-exchange/README.md`, reformuler la règle 4 : les rapports peuvent **rapporter** une décision, jamais la **créer** ; l'inscription canonique se fait dans `MASTER §5`.

**Critère de sortie :** un agent froid peut dire, pour chaque type d'information, quel document fait foi, sans lire l'historique.

**Séquentiel :** oui, préalable aux autres lots.

### Lot 2 — Décisions propriétaire

**Objectif :** inscrire dans `MASTER §5` et `§5bis` les décisions réelles, sans en inventer.

**Entrées :** branches `sco-01/dec-09-final-closure-01`, `sco-02/dec-07-closure-01`, `cred-03/obsolete-closure-01`, `a2-01/dec-11-final-closure-01`, `docs/dec-12-closure`, `d6/*`, `os-01/*`.

**Actions :**

1. Fusionner ou cherry-picker **uniquement les diffs documentaires** des clôtures SCO-01, SCO-02, CRED-03, A2-01 et DEC-12. Ne pas fusionner les branches entières si elles réintroduisent une base ancienne.
2. Inscrire DEC-07, DEC-09, DEC-11 et DEC-12 dans `MASTER §5` avec date, source et statut.
3. Retirer DEC-07, DEC-09, DEC-11 et DEC-12 de la liste « non instruites » de `§5bis`.
4. Inscrire DEC-01, DEC-06, DEC-10, DEC-13 et DEC-15 comme résolues, retirées ou superseded, avec leur source.
5. Inscrire DEC-04 comme **ouverte** (diagnostic disponible, recommandation C2 non approuvée), DEC-08 ouverte, DEC-14 ouverte, DEC-17 ouverte.
6. Inscrire DEC-16 comme **de fait appliquée, ratification requise** — ou la rouvrir si le propriétaire refuse le libellé.
7. Mettre à jour les lignes de ticket correspondantes dans `TRACKING` (SCO-01, SCO-02, CRED-03, A2-01, OS-01).
8. Statuer séparément sur la fusion de `9c8953b` (DEC-11) : la décision peut être inscrite même si le code n'est pas fusionné, mais le statut du ticket doit dire « code non intégré ».

**Critère de sortie :** aucun identifiant DEC cité comme bloquant n'est absent du registre ; aucune décision approuvée n'est encore marquée « non instruite ».

**Séquentiel :** dépend du Lot 1 ; peut être mené en parallèle du Lot 3 pour les tickets non décisionnels.

### Lot 3 — Statuts de tickets

**Objectif :** rendre `MASTER §6` et `TRACKING` cohérents avec Git, sans confondre intégration et acceptation.

**Entrées :** `MASTER §2`, `§6.1` à `§6.6` ; `TRACKING` en entier ; rapports d'intégration ; `git merge-base`.

**Actions :**

1. Réécrire `MASTER §2` : HEAD `b7add93`, date 2026-12-24, état du workspace réel, TOOL-01 à jour.
2. Restructurer `MASTER §6` en quatre catégories : **livrés et acceptés**, **intégrés sans acceptation globale**, **clos documentairement sans code intégré**, **ouverts**.
3. Déplacer T20, T22, T24, T25, SCAN-01, SCAN-SUDO-01, NETID, NOTIF, CLI-UX-01, REP-01, FINDINGS-LIST, CONFIDENCE-CLI et CVE-SAFETY vers la catégorie appropriée.
4. Dans `TRACKING`, appliquer le vocabulaire normalisé §6.1 de ce rapport.
5. Corriger les lignes REP-01, CLI-01, CRED-03, SCO-01, SCO-02, A2-01, OS-01, D6, SCO-03, VERIFY-01, DOC-02, A2-02.
6. Ajouter les entrées manquantes SCAN-SUDO-01, FINDINGS-LIST-ENRICHMENT-01 et REP-01.
7. Consolider TOOL-01 en une seule section : intégré `a76d9e8`, ratifications A/B/C, C26/C28 ouverts, acceptation globale non prononcée.
8. Supprimer la contradiction « aucune tâche en cours » / « ticket actif TOOL-01 » : soit TOOL-01 est le ticket actif, soit il est clos ; le statut doit être unique.
9. Mettre à jour `§6.5` avec l'ordre réellement suivi et les tickets restants.
10. Mettre à jour `§6.4bis` ou le marquer comme audit historique daté.

**Critère de sortie :** pour chaque ticket, `MASTER §6` et `TRACKING` donnent le même état, et cet état est vérifiable par un commit ou une décision.

**Séquentiel :** dépend du Lot 1 ; les tickets sans décision peuvent être traités en parallèle du Lot 2.

### Lot 4 — Historique et branches

**Objectif :** rendre l'espace d'échange complet, indexé et non trompeur, sans supprimer aucune preuve.

**Entrées :** `agent-exchange/README.md`, branches non fusionnées, rapports manquants.

**Actions :**

1. Mettre à jour `agent-exchange/README.md` avec toutes les pièces du 2026-12-20 au 2026-12-25 : T20, T24, T25, SCO-01, SCO-02, CRED-03, A2-01, OS-01, D6, CLI-01, VERIFY-01, REP-01, SCAN-SUDO-01, FINDINGS-LIST, rapports d'intégration.
2. Indexer les rapports des branches non fusionnées avec la mention « branche non fusionnée, preuve de mission ».
3. Corriger la traçabilité CLI-01 : déplacer ou dupliquer le rapport sur une branche `cli-01/` correctement nommée ; ne pas réécrire l'historique.
4. Documenter que `d6/c3-implementation-01` et `sco-03/ports-kb-coverage-improvement-01` ne contiennent pas le travail que leur nom suggère.
5. Créer, si le propriétaire l'autorise, un inventaire des branches non fusionnées dans `agent-exchange/integration/`.
6. Ne rien supprimer : les doublons et variantes restent, indexés comme `SUPERSEDED` ou `HISTORICAL`.

**Critère de sortie :** aucune pièce de `agent-exchange` n'est absente de l'index ; aucune branche non fusionnée n'est présentée comme intégrée.

**Séquentiel :** l'inventaire peut démarrer en parallèle du Lot 2 ; l'index final dépend du Lot 3.

### Lot 5 — Nettoyage des anciennes références

**Objectif :** supprimer les renvois morts et les affirmations obsolètes dans les documents secondaires.

**Entrées :** `README.md`, `docs/project-reference/README.md` §D, `.kiro/steering/sentinelX.md` §M, `TRACKING` doublons NETID/CLI-UX, `MASTER §6.4bis`.

**Actions :**

1. Corriger `docs/project-reference/README.md` §D : `CLAUDE.md` existe et est suivi ; `opencode.json` reste absent du dépôt (configuration locale non versionnée).
2. Corriger `README.md` pour renvoyer aux statuts de `TRACKING` et non à des agrégats `🟡 Partiel` non datés.
3. Dans `.kiro/steering/sentinelX.md`, remplacer l'ordre « 20 tickets » par un pointeur vers `MASTER §6.5` / `TRACKING`.
4. Fusionner ou référencer les doublons NETID (deux entrées) et clarifier la chaîne CLI-UX-01-B / CLI-UX-01.
5. Marquer `MASTER §6.4bis` comme audit historique daté, ou l'intégrer dans une section historique.
6. Ajouter un bandeau « document historique, aucune autorité » en tête des fichiers de `historical-references/` qui n'en ont pas — sans réécrire leur contenu.

**Critère de sortie :** aucun document actif ne renvoie à un état de novembre 2026 ou à un fichier inexistant.

**Séquentiel :** dépend des Lots 1, 3 et 4.

### Lot 6 — Validation finale

**Objectif :** prouver que la réconciliation est complète et sans perte.

**Actions :**

1. Vérifier que chaque ticket de `TRACKING` a un état unique et une preuve Git ou une décision.
2. Vérifier que chaque DEC cité est défini dans `MASTER §5bis`.
3. Vérifier que `MASTER §6` ne contient plus de ticket livré dans « non implémenté ».
4. Vérifier que chaque rapport de `agent-exchange` est indexé.
5. Vérifier que les réserves sont intactes : NETID 3, SCAN-01 5, TOOL-01 DTD/C26/C28, CLI-UX-01 2, T24 5.
6. Vérifier que les documents historiques n'ont pas été modifiés (`git diff` vide sur `historical-references/`).
7. Vérifier qu'aucune acceptation propriétaire n'a été inventée : chaque « accepté » pointe vers un document daté.
8. Exécuter `git diff --check`, `git status --porcelain`, `git rev-parse HEAD`, `git ls-remote`.

**Critère de sortie :** un tiers peut refaire les vérifications et obtenir le même résultat, sans accéder à la conversation.

**Séquentiel :** dernier lot, après tous les autres.

---

## 10. Matrice de dépendances et parallélisation

| Lot | Dépend de | Peut démarrer en parallèle de | Bloque | Nature |
|---|---|---|---|---|
| 1 — Autorité | — | — | 2, 3, 4, 5 | séquentiel, préalable |
| 2 — Décisions | 1 | 3 (parties non décisionnelles) | 3 (statuts décisionnels), 5 | séquentiel partiel |
| 3 — Statuts | 1 ; 2 pour les tickets à décision | 2 (tickets sans décision) | 4 (index final), 5 | parallélisable par ticket |
| 4 — Historique/branches | 1 ; 3 pour l'index final | 2 (inventaire brut) | 5 | parallélisable |
| 5 — Nettoyage | 1, 3, 4 | — | 6 | séquentiel |
| 6 — Validation | 1, 2, 3, 4, 5 | — | — | séquentiel, final |

**Chemin critique :** 1 → 2 → 3 → 5 → 6. Le Lot 4 peut chevaucher 2 et 3.

**Parallélisation sûre :**

- Lot 2 et Lot 3 peuvent avancer ensemble si le Lot 3 ne touche pas aux statuts qui dépendent d'une décision non inscrite.
- Lot 4a (inventaire factuel des branches) peut démarrer dès le Lot 1.
- Lot 4b (mise à jour de l'index) attend le Lot 3.
- Lot 5 ne doit pas commencer avant que les statuts soient stabilisés, sinon il faudra le refaire.

---

## 11. Fichiers et sections exacts à modifier

| # | Fichier | Section / ligne (2026-12-24) | Changement minimal | Lot |
|---|---|---|---|---|
| M1 | `docs/MASTER-REFERENCE.md` | en-tête l. 3-5 | date de révision, autorité, retirer la dépendance à `ARENA.md` non présent | 1 |
| M2 | `docs/MASTER-REFERENCE.md` | §2 l. 23-46 | HEAD `b7add93`, tests, workspace, TOOL-01 | 3 |
| M3 | `docs/MASTER-REFERENCE.md` | §5 l. 74-124 | ajouter les blocs DEC-07, DEC-09, DEC-11, DEC-12, DEC-16 | 2 |
| M4 | `docs/MASTER-REFERENCE.md` | §5bis l. 128-154 | retirer les DEC closes de « non instruites » ; ajouter DEC-01/06/10/13/15 | 2 |
| M5 | `docs/MASTER-REFERENCE.md` | §6.1 l. 158-177 | compléter la liste des tickets livrés | 3 |
| M6 | `docs/MASTER-REFERENCE.md` | §6.2 l. 179-214 | T24, T25, T22 : statut réel | 3 |
| M7 | `docs/MASTER-REFERENCE.md` | §6.3 l. 216-223 | retirer T20, SCAN-01, NOTIF, NETID ; ne garder que les vrais non implémentés | 3 |
| M8 | `docs/MASTER-REFERENCE.md` | §6.5 l. 245-256 | ordre réellement suivi et tickets restants | 3 |
| M9 | `docs/MASTER-REFERENCE.md` | §6.6 l. 260-270 | TOOL-01 intégré `a76d9e8`, C26/C28 ouverts, acceptation globale non prononcée | 3 |
| M10 | `docs/MASTER-REFERENCE.md` | §12 l. 423 | retirer la mise en garde ciblée T24/T25 devenue obsolète, ou la reformuler | 5 |
| M11 | `docs/IMPLEMENTATION-TRACKING.md` | l. 54-86 | HEAD, tests, workspace, TOOL-01 | 3 |
| M12 | `docs/IMPLEMENTATION-TRACKING.md` | l. 88-110 | supprimer ou requalifier le « ticket actif » contradictoire | 3 |
| M13 | `docs/IMPLEMENTATION-TRACKING.md` | l. 181-262 | consolider TOOL-01 en une section | 3 |
| M14 | `docs/IMPLEMENTATION-TRACKING.md` | l. 666-668 | « tâche en cours » cohérente | 3 |
| M15 | `docs/IMPLEMENTATION-TRACKING.md` | l. 672-714 | T20 : distinguer CLOSED / acceptation | 3 |
| M16 | `docs/IMPLEMENTATION-TRACKING.md` | l. 718-739 et l. 1240-1302 | fusionner ou référencer les deux entrées NETID | 5 |
| M17 | `docs/IMPLEMENTATION-TRACKING.md` | l. 742-765 et l. 1023-1049 | clarifier CLI-UX-01-B vs CLI-UX-01 | 5 |
| M18 | `docs/IMPLEMENTATION-TRACKING.md` | l. 781-817 | T24 et T25 : statut réel | 3 |
| M19 | `docs/IMPLEMENTATION-TRACKING.md` | l. 827 | liste des DEC non résolues | 2 |
| M20 | `docs/IMPLEMENTATION-TRACKING.md` | l. 831-858 | tableau des tickets : statuts réels, y compris D1/D5 « poussés » | 3 |
| M21 | `docs/IMPLEMENTATION-TRACKING.md` | après l. 858 | ajouter SCAN-SUDO-01, FINDINGS-LIST, REP-01 | 3 |
| M22 | `docs/IMPLEMENTATION-TRACKING.md` | l. 860-878 | précisions SMB et état SMB Enumeration | 5 |
| M23 | `docs/project-reference/README.md` | §A l. 11-19 | ajouter le registre DEC et l'index d'échange | 1 |
| M24 | `docs/project-reference/README.md` | §B l. 30-51 | tableau d'autorité par type | 1 |
| M25 | `docs/project-reference/README.md` | §C l. 54-67 | règle d'inscription des décisions | 1 |
| M26 | `docs/project-reference/README.md` | §D l. 71-85 | points d'entrée réels (`CLAUDE.md` suivi ; `opencode.json` non suivi, ne pas le déclarer versionné) | 5 |
| M27 | `docs/project-reference/README.md` | §F l. 103-109 | avertissement renforcé sur les preuves non intégrées | 5 |
| M28 | `AGENTS.md` | l. 8-17 | distinguer protocole et politique de routage | 1 |
| M29 | `docs/SENTINELX-AGENT-ROUTING-ARCHITECTURE.md` | en-tête l. 3-6 | statut validé ou proposition explicite | 1 |
| M30 | `agent-exchange/README.md` | l. 7-11 | reformuler la règle 4 | 1 |
| M31 | `agent-exchange/README.md` | l. 15-132 | ajouter les pièces 2026-12-20 à 2026-12-25 | 4 |
| M32 | `README.md` | l. 65-74 | statuts agrégés renvoyant à `TRACKING` | 5 |
| M33 | `.kiro/steering/sentinelX.md` | §M l. 452-486 | pointer vers `MASTER §6.5` / `TRACKING` | 5 |
| M34 | `docs/project-reference/historical-references/**` | en-tête | bandeau historique, sans réécriture du contenu | 5 |

Aucune ligne de ce tableau n'est exécutée dans la présente mission.

---

## 12. Risques de régression

| # | Risque | Cause | Mitigation |
|---|---|---|---|
| R1 | Réécrire une décision verrouillée | édition manuelle de `MASTER §5` | n'ajouter que des blocs, ne jamais reformuler une ligne existante |
| R2 | Réintroduire une base ancienne | merge complet d'une branche de clôture | cherry-pick des diffs documentaires ou édition minimale |
| R3 | Convertir une réserve en PASS | pression de clôture | checklist des réserves par ticket, vérifiée au Lot 6 |
| R4 | Inventer une acceptation | confusion intégration/acceptation | exiger un document daté pour chaque « accepté » |
| R5 | Perdre une preuve | suppression de doublons | ne rien supprimer ; indexer `SUPERSEDED` / `HISTORICAL` |
| R6 | Casser les liens | renommage/déplacement | conserver les chemins ; ajouter des pointeurs |
| R7 | Fausser l'état d'un ticket | recopie d'un ancien rapport | vérifier chaque commit avec `merge-base --is-ancestor` |
| R8 | Inscrire DEC-11 sans code | clôture documentaire sans fusion `9c8953b` | statut explicite « décision inscrite, code non intégré » |
| R9 | Inscrire DEC-16 sans décision | code REP-01 déjà intégré | mention « de fait appliquée, ratification requise » |
| R10 | Déclarer TOOL-01 accepté | intégration `a76d9e8` | conserver « acceptation globale non prononcée » et C26/C28 |
| R11 | Modifier l'historique | tentation de corriger les anciens MASTER | historique gelé, aucune réécriture |
| R12 | Diverger à nouveau | absence de règle d'impact | appliquer l'Étape 7bis du protocole à chaque livraison |
| R13 | Écraser le travail d'un autre agent | checkout principal partagé | travailler dans un worktree isolé, ne jamais `git checkout` le principal |
| R14 | Date erronée | décisions du 2026-12-25 non encore publiées | conserver la date du rapport source et la mention « branche non fusionnée » |

---

## 13. Critères de réussite

La réconciliation sera considérée comme réussie si les onze critères suivants sont vérifiables par un tiers, sans conversation :

| # | Critère | Vérification |
|---|---|---|
| S1 | Chaque ticket a un état unique dans `TRACKING` | lecture + `grep` |
| S2 | Chaque état est vérifiable par un commit ou une décision | `git merge-base --is-ancestor` + document daté |
| S3 | Aucun ticket livré n'est dans `MASTER §6.3` | lecture croisée |
| S4 | Chaque DEC cité est défini dans `MASTER §5bis` | `grep DEC-` |
| S5 | Chaque décision approuvée est inscrite dans `MASTER §5` avec date et source | lecture |
| S6 | Aucune acceptation n'est inventée | chaque « accepté » pointe vers un document |
| S7 | Les réserves sont intactes | comptage par ticket |
| S8 | Toutes les pièces de `agent-exchange` sont indexées | `find` vs index |
| S9 | Les documents historiques sont inchangés | `git diff` vide sur le dossier |
| S10 | Aucune branche non fusionnée n'est présentée comme intégrée | inventaire + index |
| S11 | `git diff --check` est propre et le commit ne contient que les fichiers attendus | commande + `git show --stat` |

**Critère de PASS de la présente étude :** les cinq questions du mandat ont une réponse explicite :

1. **Quelle autorité pour quel type d'information ?** §8.2.
2. **Quel est l'état réel des tickets ?** §6.2.
3. **Quelles contradictions corriger ?** §4 (59 constats).
4. **Qu'est-ce qui reste historique ?** §8.5.
5. **Quelle méthode de réconciliation sans perte ?** §9 et §10.

---

## 14. Conclusion

SentinelX dispose déjà de la matière documentaire nécessaire. Le problème n'est pas l'absence de documents, mais la **superposition de trois états** : un MASTER figé, un TRACKING récent mais contradictoire, et des décisions récentes dans des branches non fusionnées.

La réconciliation proposée ne réécrit pas l'histoire. Elle :

- fixe l'autorité par type d'information (Lot 1) ;
- inscrit les décisions réelles sans en inventer (Lot 2) ;
- aligne les statuts sur Git sans confondre intégration et acceptation (Lot 3) ;
- indexe les preuves et les branches sans en supprimer (Lot 4) ;
- nettoie les renvois morts (Lot 5) ;
- vérifie l'ensemble par des critères tiers (Lot 6).

Le point le plus urgent est le **Lot 2** : quatre décisions propriétaires (DEC-07, DEC-09, DEC-11, DEC-12) et une clôture (CRED-03) existent réellement mais ne sont pas dans le registre canonique. Tant qu'elles restent sur des branches non fusionnées, un agent qui lit `MASTER` conclut à tort qu'elles n'existent pas.

Le second point urgent est le **Lot 3** : `MASTER §6` présente comme non livrés des tickets intégrés (T20, T24, T25, SCAN-01, NOTIF, NETID, REP-01, CLI-01). C'est la source la plus directe de décisions erronées.

Enfin, la règle à retenir pour l'avenir est simple : **une décision se prouve par un document daté, un statut se prouve par un commit, une réserve ne se convertit jamais en PASS.** Si cette règle est appliquée, les trois couches redeviendront une seule.

---

## Annexe A — Preuves Git utilisées

```text
origin/a4-arena = b7add939ec5583292e8a87c4f56a82bb651ba794
origin/main     = 8366722f742fcab0c76881b3b74629025b84eb44
a4-arena n'est pas ancêtre de main

Commits IN  : 98179fb c7489e6 98132c2 aaad4a6 0171226 5306003 faa31cd 38fa60d
              a351792 c04ed50 85870ac 7fe08ed 23a8d04 187f3f5 3d17dd7 163a73c
              6274446 c2f6f4b b30a4d7 6d051a4 87f42bc 9321143 a76d9e8 58db5e4
              9f3e411 29adbb7 64dda32 c7ed823 301c134 2e167b3 638fad1 f87b140
              34a9149 5e2be6b 3657498 ec1d6a2 8288cee a351792 70fcf95 6c0b746
              8ae0a85 8ea9ffb 5f21969
Commits OUT : 152ec41 9c8953b 32cc5b6 89cd894 23f549a 6bd97d3 30439f6
              60b1afd c823e04 f805554 75d1783 1741413
```

## Annexe B — Documents non intégrés au 2026-12-24

```text
agent-exchange/sco-01/SCO-01-DEC-09-FINAL-CLOSURE-01-REPORT.md      (32cc5b6)
agent-exchange/sco-01/SCO-01-CVSS-LABEL-VALIDATION-01-REPORT.md     (32cc5b6)
agent-exchange/sco-02/SCO-02-DEC-07-CLOSURE-01-REPORT.md            (89cd894)
agent-exchange/cred-03/CRED-03-OBSOLETE-CLOSURE-01-REPORT.md        (23f549a)
agent-exchange/a2-01/A2-01-DEC-11-FINAL-CLOSURE-01-REPORT.md        (ec10707)
agent-exchange/a2-01/A2-01-DEC-11-IMPLEMENTATION-01-REPORT.md       (9c8953b)
agent-exchange/os-01/OS-01-DEC-12-CLOSURE-REPORT.md                 (6bd97d3)
agent-exchange/os-01/OS-01-TIMEOUT-HANDLING-01-REPORT.md            (30439f6)
agent-exchange/os-01/OS-01-REAL-VM-MEASUREMENT-02-REPORT.md         (f805554)
agent-exchange/d6/D6-BASELINE-POLICY-DIAGNOSTIC-01-REPORT.md        (60b1afd)
agent-exchange/d6/D6-C2-C3-IMPLEMENTATION-FEASIBILITY-01-REPORT.md  (c823e04)
agent-exchange/verify-01/VERIFY-01-DIAGNOSTIC-01-REPORT.md          (75d1783)
agent-exchange/cli-01/CLI-01-CANCELLATION-DIAGNOSTIC-01-REPORT.md   (75d1783 / bdfd9a1)
```

## Annexe C — Preuve de non-modification

Cette étude n'a modifié aucun document existant. Le seul fichier créé est le présent rapport. Les checkpoints Shared Memory de la mission sont des fichiers locaux non versionnés dans le worktree isolé ; ils ne font pas partie du commit.

Commandes de vérification prévues après commit :

```bash
git diff --check
git show --stat --oneline HEAD
git rev-parse HEAD
git status --porcelain=v1
```

---

*Rapport rédigé par DeepSeek V4.1 Flash dans le cadre de la mission DOCUMENTATION-RECONCILIATION-STUDY-01. Aucune décision propriétaire n'est créée ou modifiée par ce document.*
