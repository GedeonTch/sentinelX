# SENTINELX — RÉSOLUTION DES CONSTATS DE GOUVERNANCE DOCUMENTAIRE
## Politique de `agent-exchange/`, protocole de mise à jour documentaire et plan de mise en œuvre

**Nature :** proposition de résolution. Aucun fichier existant n'a été modifié, aucun index créé, aucun `CLAUDE.md` créé, aucun protocole modifié, aucun code touché, aucun doublon supprimé, aucune opération Git exécutée (ni `add`, ni commit, ni changement de branche, ni stash). Aucune suite de tests produit lancée.
**Date de vérification :** 3 décembre 2026, 19 h 07 UTC.
**Branche / HEAD observés :** `a4-arena` / `095f023` (`feat(tool-01): add L1 platform runtime and raw Nmap result`).
**Agent :** Freebuff « Buffy » (Freebuff Desktop 0.0.206). La version exacte du modèle de langage sous-jacent n'est pas exposée par l'environnement (limite reprise de l'audit §12.4, non comblée par une estimation).
**Document de référence :** `agent-exchange/PROJECT-DOCUMENTATION-GOVERNANCE-AUDIT.md`, 390 lignes, 43 341 octets, SHA-256 `3c9fd05e6485730cb0e8e408a284213646030908a031687e8fff43a7a4bb9adb`.
**Statut du présent document :** `OPEN` — proposition. Il ne vaut ni approbation, ni autorisation d'exécution. Les seules décisions exécutables sont celles que le propriétaire désignera explicitement.

> **Nature des énoncés.** Ce document distingue en permanence quatre registres, rappelés par un préfixe ou une colonne :
> **[ACQUIS]** décision propriétaire déjà en vigueur, non rouverte ici ; **[RÈGLE PROPRIÉTAIRE]** règle énoncée dans la mission du 2026-12-03 ; **[PROPOSITION Freebuff]** choix technique proposé, sans autorité ; **[À ARBITRER]** point réservé au propriétaire (récapitulé en §11).

---

## 1. Résumé exécutif

La mission ne demande pas de construire une organisation documentaire : elle demande de rendre l'organisation existante **applicable et durable**. Le diagnostic de l'audit tient en une phrase : *la discipline individuelle des agents est élevée, l'infrastructure de continuité est absente*. Le plan en découle : **combler les quatre trous critiques, formaliser deux règles de comportement, et ne rien créer d'autre.**

**Ce que ce plan contient, en volume :**

| Livrable | Nombre | Nature |
|---|---|---|
| Fichier nouveau utile | **1** — `agent-exchange/README.md` (index) | 1 page, mis à jour par lot |
| Adaptateur nouveau | **1** — `CLAUDE.md` (3 lignes de pointeur) | contenu normatif nul |
| Documents existants retouchés | **8** (dont 6 avec un changement réellement normatif) | retouches ciblées, aucune réécriture |
| Protocoles nouveaux | **0** | le protocole existant (§5 et §6 du routage) est complété |
| Registres de décisions nouveaux | **0** | `MASTER-REFERENCE` §5 reçoit un index, pas un registre |
| Modèles de mission nouveaux | **0** | §13 du routage reste le modèle de livraison |
| Documents supprimés | **0** | doublons archivés et indexés, jamais supprimés sans autorisation |
| Opérations Git exécutées par cette mission | **0** | méthode décrite en §8, exécution réservée au propriétaire |

**Les quatre GAP CRITIQUES de l'audit, et leur sort dans ce plan :**

1. **`agent-exchange/` non versionné** (53 fichiers, 2,0 Mo). → §3 fixe ce qui mérite d'exister, §8 fixe ce qui mérite d'être commité, et dans quel ordre. La règle du propriétaire — *coffre de communication, pas journal* — devient le critère de tri : on ne versionne pas « tout », on versionne **ce qui a une valeur de décision, de preuve ou de reprise**.
2. **Statut de TOOL-01 faux** dans `IMPLEMENTATION-TRACKING.md`. → §7 et §9.5 séparent strictement *les faits Git* (corrigeables par un agent) de *l'acceptation* (propriétaire). Le suivi peut déclarer « L0 et L1 commités, L2 non commité, L3 non autorisé » sans prononcer une acceptation que personne n'a donnée.
3. **Double source de vérité steering / MASTER.** → §9.2. Le steering ne devient pas un document ennemi : il reste une excellente référence d'architecture, et perd seulement sa prétention à porter les tickets et l'ordre de développement. Correction de 2 lignes + 1 décision propriétaire.
4. **`DEC-xx` cités sans catalogue.** → §9.4. On n'invente rien : on inscrit dans `MASTER-REFERENCE` §5 un **index des identifiants** avec, pour chacun, le statut réel (« non instruite ») et le document source. Un identifiant non défini cesse d'être un piège dès qu'il est déclaré non défini.

**Les deux règles de comportement**, qui sont le cœur opérationnel de la mission :

- **§3–§4** : `agent-exchange/` reçoit une politique d'écriture (6 cas autorisés, 6 interdits) et un cycle de vie (`OPEN` → `IN_PROGRESS` → `COMPLETED` / `SUPERSEDED`) ;
- **§5–§6** : la mise à jour documentaire devient une **étape du protocole existant**, avec une preuve exigée par document examiné, et une **matrice de proportionnalité** pour qu'une correction d'une ligne ne déclenche pas sept vérifications.

**Coût de maintenance :** environ 40 lignes ajoutées aux documents canoniques, 1 page d'index, 3 lignes d'adaptateur. Aucun document de gouvernance supplémentaire.

**Ce que ce plan refuse explicitement :** transformer `agent-exchange/` en second suivi de tickets (§3.1) ; créer un registre parallèle de décisions (§7, §9.4) ; dupliquer le protocole dans `docs/` (§7.4) ; créer un modèle de mission (§7.5) ; imposer un front-matter ou un lint documentaire (§7.9) ; supprimer un audit ou une preuve (§4.4).

---

## 2. Décisions du propriétaire déjà établies

Cette section existe pour qu'aucune décision acquise ne soit rouverte par inadvertance. **Rien de ce qui suit n'est rediscuté dans ce document.**

### 2.1 Décisions propriétaire antérieures, en vigueur [ACQUIS]

| Référence | Contenu | Source canonique | Traitement ici |
|---|---|---|---|
| **DEC-02** (2026-11-13) | Ordre de la feuille de route V2.2 approuvé ; la présence d'un ticket ne vaut pas autorisation | `MASTER-REFERENCE` §5, `project-reference/README.md` §B | Préservé. Aucun ticket réordonné |
| **DEC-03** (Option A) | Libellés exacts de preuve / historique de port | `MASTER-REFERENCE` §5, `docs/SENTINEL-TCP-STATES.md` §7.3 | Préservé |
| **DEC-05** (2026-11-21) | Refus des trois commandes `creds` sous root ; aucune migration automatique ; aucun changement de schéma/KDF/format ; DEC-05 partiellement tranchée | `MASTER-REFERENCE` §5 | Préservé. Les questions ouvertes restent ouvertes (§11, D6) |
| **D-01 à D-12** (TOOL-01) | Décisions d'implémentation acquises, non rouvertes | `TOOL-01-L1-IMPLEMENTATION-PLAN.md` §1, repris par L2/L3 | Préservées telles quelles. Ce plan ne les cite que pour mémoire |
| **A1, D5, D1** | Décisions A1 approuvées ; D5-B et D1 implémentées et acceptées | `MASTER-REFERENCE` §5 | Préservées |
| **T22 périmètre V1** | FTP, SNMP, SSH-password, SMB | `MASTER-REFERENCE` §5 | Préservé |
| **Hiérarchie d'autorité** | Propriétaire > `MASTER-REFERENCE` > `IMPLEMENTATION-TRACKING` > paquet V2.2 (limites DEC-02) > historique et propositions sans autorité | `docs/project-reference/README.md` §B | **Conservée sans changement** — c'est le socle sur lequel ce plan s'appuie |
| **Périmètre de `core/scan_context.py`** | Appartient à TOOL-01 **L3, lot 1** (précision du propriétaire, 2026-12-03) | Mission du 2026-12-03, §4.D | Enregistré comme fait ; conséquence en §9.8 |

### 2.2 Règles énoncées par le propriétaire dans cette mission (2026-12-03) [RÈGLE PROPRIÉTAIRE]

Ces règles sont **nouvelles dans leur formulation**, pas dans leur intention. Elles deviennent la base de §3 à §6. Elles sont citées ici de façon numérotée pour être opposables.

| ID | Règle |
|---|---|
| **RG-1** | `agent-exchange/` est un **coffre de communication entre agents**, pas un journal obligatoire d'activité. |
| **RG-2** | Écriture autorisée seulement si la communication apporte une valeur réelle : audit/revue, demande d'aide technique importante, problème difficile transmis, point d'arrêt précis pour reprise, décision ou transmission technique importante, remise de travail. |
| **RG-3** | Interdits : compte rendu systématique, journal quotidien, copie de documents déjà canoniques, fichier créé pour prouver qu'un agent a travaillé. |
| **RG-4** | Les progrès ordinaires et l'état officiel des tickets restent dans `IMPLEMENTATION-TRACKING.md`. |
| **RG-5** | Conservation par défaut : audits terminés, rapports de livraison, transmissions à valeur historique. Marquage `COMPLETED` / `SUPERSEDED`, avec date, agent et ticket. |
| **RG-6** | Pas de suppression automatique à la fin d'une tâche. Suppression **proposée** uniquement pour brouillons sans valeur ou doublons stricts, après vérification du contenu et des références. Aucune suppression de décision, preuve, audit ou rapport historique sans autorisation. |
| **RG-7** | Chaque implémentation se termine par une **vérification systématique de l'impact documentaire**, proportionnée, avec mise à jour dans le périmètre autorisé et mention des documents contrôlés sans modification. |
| **RG-8** | Une livraison dont les documents indispensables restent obsolètes **n'est pas correctement livrée**. |
| **RG-9** | Chaque agent lit les références avant de travailler, identifie le ticket et le lot autorisés, vérifie les décisions approuvées, examine l'état Git, respecte son périmètre, ne transforme jamais une proposition en décision, exécute les tests autorisés, vérifie l'état Git après intervention, fournit un rapport vérifiable, signale limites et points non résolus. |
| **RG-10** | Les décisions réservées au propriétaire ne peuvent pas être prises par un agent. |
| **RG-11** | `AGENTS.md` reste le point d'entrée commun lorsque l'environnement le reconnaît ; `MASTER-REFERENCE` reste la référence produit ; le steering ne doit pas devenir une source concurrente ; `IMPLEMENTATION-TRACKING` reste la référence de progression. |
| **RG-12** | Le protocole de routage existant est préservé ; D-01 à D-12 ne sont pas rouvertes ; l'acceptation SMB-01 n'est pas inventée ; les `DEC-xx` non résolues ne sont ni inventées ni promues `APPROVED`. |

### 2.3 Propositions techniques de Freebuff (sans autorité) [PROPOSITION Freebuff]

| ID | Proposition | Section |
|---|---|---|
| P-01 | Index unique `agent-exchange/README.md` portant ticket, pièce de référence, statut, date, autorité, successeur | §3.6, §7.1 |
| P-02 | Statuts portés par l'index pour l'existant, et inline pour les documents futurs seulement (aucune réécriture des 53 fichiers) | §3.6 |
| P-03 | Nommage normalisé applicable aux **nouveaux** documents uniquement ; pas de renommage rétroactif (les SHA et les renvois existants seraient invalidés) | §3.5 |
| P-04 | « Étape 7bis — contrôle d'impact documentaire » insérée dans le protocole existant, sans nouvel agent ni nouveau protocole | §5.5 |
| P-05 | Matrice de proportionnalité R0–R3 : 2, 4 puis 7 documents selon le risque | §5.1 |
| P-06 | Bloc « Impact documentaire » ajouté au modèle de rapport §13 du protocole | §5.5 |
| P-07 | `CLAUDE.md` de 3 lignes, pointeur pur, zéro contenu normatif | §7.2 |
| P-08 | Versionnement en 3 commits classés, sur branche dédiée, doublons archivés sous leur nom canonique | §8 |
| P-09 | Index des identifiants `DEC-xx` dans `MASTER-REFERENCE` §5, avec statut « non instruite » pour les six non définies | §9.4 |
| P-10 | Bloc « Ticket actif » de 6 lignes en tête de `IMPLEMENTATION-TRACKING.md` | §7.3 |

### 2.4 Ce qui reste réservé au propriétaire

Récapitulé en **§11** (7 décisions, D1 à D7). Aucune n'est préemptée dans ce document.

---

## 3. Politique officielle proposée pour `agent-exchange/`

### 3.1 Nature et non-but [RÈGLE PROPRIÉTAIRE RG-1, RG-4]

`agent-exchange/` est un **coffre de communication et d'archive de décision**. Il n'est :

- **pas** un journal d'activité (aucune trace d'exécution obligatoire) ;
- **pas** un suivi de tickets (l'état officiel est dans `IMPLEMENTATION-TRACKING.md`) ;
- **pas** une source d'autorité produit (l'autorité est `MASTER-REFERENCE` + décisions du propriétaire) ;
- **pas** un espace de brouillons permanent (les brouillons sans valeur ne sont pas commités, §8.5).

Un document d'`agent-exchange/` peut être **cité comme preuve ou comme contexte**, jamais comme décision, sauf s'il reproduit une décision propriétaire dont la source canonique est `MASTER-REFERENCE` §5.

### 3.2 Critères d'écriture

**Six cas autorisés** (RG-2) :

| # | Cas | Exemple réel du dépôt |
|---|---|---|
| AE-1 | Audit ou revue terminée, avec constats et preuves | `PROJECT-DOCUMENTATION-GOVERNANCE-AUDIT.md`, `TOOL-01-L3-AUDIT-Freebuff-3.3-CLEAN-R2.2.md` |
| AE-2 | Demande d'aide sur une difficulté technique importante | `scan-01/AGENT-EXCHANGE.md` |
| AE-3 | Problème difficile à résoudre, transmis avec son état | `scan-01/SCAN-01-CONSOLIDATION-DEFAUTS-CONFIRMES-20261127.md` |
| AE-4 | Point d'arrêt précis permettant la reprise par un autre agent | `tool-01/TOOL-01-L0-IMPLEMENTATION-STATE.md` |
| AE-5 | Décision ou transmission technique importante | `tool-01/TOOL-01-L1-OWNER-DECISIONS.md` |
| AE-6 | Remise de travail (rapport de livraison, passation) | `tool-01/TOOL-01-L1-IMPLEMENTATION-DELIVERY.md` |

**Six interdits** (RG-3) :

| # | Interdit | Alternative correcte |
|---|---|---|
| AE-X1 | Compte rendu systématique de chaque opération | Rien. Le rapport de livraison suffit, une fois par lot |
| AE-X2 | Journal quotidien ou horodaté d'activité | Aucun |
| AE-X3 | Copie d'un document canonique déjà disponible | Lien vers le document canonique |
| AE-X4 | Fichier créé pour démontrer qu'un agent a travaillé | Aucun |
| AE-X5 | Second suivi de tickets, même partiel | `IMPLEMENTATION-TRACKING.md` |
| AE-X6 | Nouvelle variante d'un document existant sans indiquer laquelle remplace laquelle | Mise à jour du document, ou nouvelle révision avec `SUPERSEDED` explicite sur l'ancienne |

### 3.3 Types de documents

| Type | Convention | Statut à la création | Conservation |
|---|---|---|---|
| `AUDIT` | Constat en lecture seule, avec preuves | `COMPLETED` | Permanente |
| `REVIEW` | Revue indépendante d'un diff, d'un plan ou d'un audit | `COMPLETED` | Permanente |
| `PLAN` | Plan d'implémentation d'un lot | `OPEN` | Permanente (devient `SUPERSEDED` si remplacé) |
| `DELIVERY` | Rapport de livraison au format §13 du protocole | `COMPLETED` | Permanente |
| `DECISIONS` | Note d'arbitrages soumise au propriétaire | `OPEN` | Permanente |
| `SPEC` | Spécification technique d'un lot | `OPEN` | Permanente |
| `HANDOFF` | Passation à un autre agent | `COMPLETED` à la remise | Permanente |
| `NOTE` | Communication ponctuelle de valeur (AE-2, AE-3) | `OPEN` | Permanente si elle contient une preuve ou un constat |

Un `DELIVERY` et un `HANDOFF` **ne sont pas deux documents** : une livraison transmise à un autre agent reste un `DELIVERY` (voir §3.5 sur les doublons).

### 3.4 Métadonnées minimales [RÈGLE PROPRIÉTAIRE RG-5 + PROPOSITION P-02]

Tout **nouveau** document d'`agent-exchange/` commence par un bloc de 7 lignes :

```markdown
**Date :** AAAA-MM-JJ
**Agent / modèle :** <nom> (<environnement, version si connue>)
**Ticket / lot :** <TICKET-ID> / <lot>
**Type :** AUDIT | REVIEW | PLAN | DELIVERY | DECISIONS | SPEC | HANDOFF | NOTE
**Statut :** OPEN | IN_PROGRESS | COMPLETED | SUPERSEDED
**Autorité :** aucune (proposition) | décision propriétaire du <date> (source : <fichier §section>)
**Entrées :** <fichiers examinés, avec SHA-256 si un engagement de contenu est pris>
```

Deux champs sont **obligatoires et non négociables** : `Statut` et `Autorité`. Un document sans `Autorité : aucune` explicite est traité comme une proposition — c'est déjà la règle de `project-reference/README.md` §B(5), elle devient visible sur la pièce elle-même.

**L'existant n'est pas réécrit** pour ajouter ce bloc : les 53 documents actuels reçoivent leur statut dans l'index (§3.6). Réécrire un audit terminé pour y ajouter un en-tête modifierait son SHA-256, donc invaliderait les références qui le citent — exactement le risque que ce plan veut supprimer.

### 3.5 Nommage [PROPOSITION P-03]

**Règle pour les nouveaux documents :**

```text
<TICKET>-L<lot>-<TYPE>[-<RÉVISION>].md        (pièces d'un lot)
<TICKET>-<TYPE>.md                            (pièces de ticket)
<SUJET>-<TYPE>.md                             (pièces transverses)
```

Contraintes : majuscules, tirets uniquement (**pas de `_`**), vocabulaire de `TYPE` limité à §3.3, révision en `R1`, `R2`, `R2.1`.

**Le renommage rétroactif est refusé.** Trois raisons vérifiées :

1. `docs/IMPLEMENTATION-TRACKING.md:626` cite deux noms de fichiers exacts ;
2. les rapports de livraison citent les SHA-256 de leurs entrées : renommer ne change pas le SHA mais rompt le renvoi par nom ;
3. les documents se citent entre eux (`TOOL-01-L1-OWNER-DECISIONS.md` cite 7 SHA de documents voisins).

L'index (§3.6) porte donc la correspondance nom historique → pièce de référence, sans toucher aux fichiers.

### 3.6 Statuts et index [PROPOSITION P-01, P-02]

Quatre statuts seulement, sans sous-état :

| Statut | Sens | Transition autorisée |
|---|---|---|
| `OPEN` | Produit, non traité par le propriétaire ou non exécuté | → `IN_PROGRESS`, `SUPERSEDED`, `COMPLETED` |
| `IN_PROGRESS` | Travail en cours, pièce encore modifiable | → `COMPLETED`, `SUPERSEDED` |
| `COMPLETED` | Terminé, ne sera plus modifié (audit, livraison, revue) | → `SUPERSEDED` uniquement |
| `SUPERSEDED` | Remplacé par une pièce identifiée | statut final |

**Règle d'or :** un document `COMPLETED` n'est **jamais** édité. Une correction produit un nouveau document ou une révision, et l'ancien passe `SUPERSEDED` avec un pointeur. C'est ce qui rend l'historique utilisable.

`SUPERSEDED` **exige** un successeur nommé. Un statut `SUPERSEDED` sans successeur est une erreur d'index.

**L'index** (`agent-exchange/README.md`, à créer, §7.1) est un tableau unique :

| Colonne | Contenu |
|---|---|
| Ticket | `TOOL-01`, `SCAN-01`, `SENTINEL-NETID-01`, `GOUVERNANCE` |
| Pièce | nom exact du fichier |
| Type | §3.3 |
| Statut | §3.6 |
| Date | date du document |
| Autorité | `aucune` / `décision propriétaire` |
| Remplace / remplacé par | liens croisés |

Il porte aussi **4 lignes de règles** : ce dossier n'est pas un suivi de tickets ; un document `COMPLETED` ne se modifie pas ; une pièce `SUPERSEDED` a toujours un successeur ; l'autorité reste `MASTER-REFERENCE`.

### 3.7 Transmission à un autre agent [RÈGLE PROPRIÉTAIRE RG-2 (AE-6) + PROPOSITION]

Une transmission est valide si elle permet à un agent qui n'a **aucun** historique de conversation de reprendre. Contenu minimal, 6 points :

1. ticket, lot, branche, HEAD observé ;
2. ce qui est fait, avec preuves (commit, SHA-256, sortie de commande) ;
3. ce qui reste à faire, dans l'ordre ;
4. l'état Git exact (modifié / non suivi / protégé) ;
5. les décisions en attente et ce qui ne doit pas être rouvert ;
6. le prochain point d'arrêt et l'autorisation nécessaire.

Une transmission qui ne contient pas les points 1, 4 et 6 n'est pas une transmission : c'est un résumé, et elle ne sera pas indexée comme `HANDOFF`.

### 3.8 Clôture

La clôture d'une communication est un acte **unique et daté**, pas un entretien :

- l'auteur (ou l'agent qui reprend) écrit une dernière ligne `**Clôture :** AAAA-MM-JJ — <résultat> — <successeur éventuel>` ;
- l'index passe le statut à `COMPLETED` ou `SUPERSEDED` ;
- si la clôture contient une décision propriétaire, celle-ci est reportée dans `MASTER-REFERENCE` §5 **avant** la clôture, sinon la clôture renvoie à une décision non enregistrée.

Aucune clôture ne supprime de contenu. Un document clos reste intégralement lisible.

### 3.9 Doublons, brouillons, suppression [RÈGLE PROPRIÉTAIRE RG-6]

| Cas | Traitement proposé | Autorisation |
|---|---|---|
| Doublon strict (SHA-256 identique) | Conserver **un** nom canonique, marquer l'autre `SUPERSEDED` avec pointeur, **ne pas supprimer** dans un premier temps | Propriétaire (§11, D5) |
| Quasi-doublon (différence cosmétique ou d'un champ) | Conserver la version la plus récente comme canonique, l'autre `SUPERSEDED` | Propriétaire |
| Variantes successives d'un audit (R1, R2, R2.2) | Toutes conservées, la dernière `COMPLETED`, les autres `SUPERSEDED` | Aucune (index seulement) |
| Brouillon sans preuve ni décision, jamais cité | Candidat à la non-conservation ; suppression **uniquement** sur autorisation | Propriétaire |
| Document cité par `TRACKING`, `MASTER` ou un autre document | **Jamais supprimable**, même en doublon | Interdit |

**Aucune suppression n'est exécutée par ce plan.** La procédure décrite en §8.5 permet de ne pas versionner un brouillon, ce qui est suffisant sans rien détruire.

### 3.10 Classification de l'existant (53 fichiers au 2026-12-03)

Vérifié par inventaire complet (`find agent-exchange -type f`).

| Groupe | Fichiers | Nb | Classe | Statut proposé |
|---|---|---|---|---|
| Protocole | `SENTINELX-AGENT-ROUTING-ARCHITECTURE.md` | 1 | Référence opérationnelle (à valider) | `OPEN` → `COMPLETED` après validation propriétaire |
| Gouvernance | `PROJECT-DOCUMENTATION-GOVERNANCE-AUDIT.md` ; le présent plan | 2 | Audit terminé ; plan en cours | `COMPLETED` ; `OPEN` |
| TOOL-01 référentiel | `ARCHITECTURE-PROPOSAL.md`, `-V2.md`, `-V2.1.md` ; `V1-TO-V2-CHANGELOG.md` ; `V2-TO-V2.1-CHANGELOG.md` ; `V2.1-OWNER-SUMMARY.md` ; `V2.1-REVIEW-RESPONSE-MATRIX.md` ; `REVIEW-RESPONSE-MATRIX.md` ; `ANTIGRAVITY-REVIEW-V2.md` | 9 | V2.1 = référentiel unique (SHA `27105a…`) ; V1/V2 et matrice V2 = remplacés ; change-logs et revue = historique | V2.1 `COMPLETED` ; V1, V2, matrice V2 `SUPERSEDED` → V2.1 ; autres `COMPLETED` |
| TOOL-01 plans | `L1-IMPLEMENTATION-PLAN.md` ; `L2-IMPLEMENTATION-PLAN.md` ; `L3-IMPLEMENTATION-PLAN.md` (rév. 3.2) ; `L3-IMPLEMENTATION-DECISIONS.md` ; `L3-LOT-2-IMPLEMENTATION-SPEC.md` | 5 | L1/L2 exécutés ; L3 non approuvé (C26/C27/C28 en attente) | L1/L2 `SUPERSEDED` par les livraisons ; L3 `OPEN` |
| TOOL-01 livraisons | `L0-HANDOFF-DELIVERY.md` ; `L0-IMPLEMENTATION-STATE.md` ; 3 fichiers L1 ; 2 fichiers L2 | 7 | Rapports de livraison + état | `COMPLETED` ; 2 doublons stricts + 1 quasi-doublon `SUPERSEDED` |
| TOOL-01 audits L3 | `L3-AUDIT-Freebuff.md` ; `-3.3-CLEAN.md` ; `-CLEAN-R1.md` ; `-CLEAN-R2.md` ; `-CLEAN-R2.1.md` ; `-CLEAN-R2.2.md` ; `L3-ARCHITECTURE-TARGETED-AUDIT.md` | 7 | Variantes successives d'un même audit | R2.2 `COMPLETED` ; les 6 autres `SUPERSEDED` → R2.2 (sauf `ARCHITECTURE-TARGETED-AUDIT`, périmètre distinct : `COMPLETED`) |
| TOOL-01 audits annexes | `PRIVILEGE-LAUNCH-AUDIT.md` ; `NETWORK-ID-STABILITY-ADDENDUM.md` | 2 | Audits cités par `TRACKING:626` | `COMPLETED` |
| TOOL-01 arbitrages | `L1-OWNER-DECISIONS.md` | 1 | Note d'arbitrages A.1–A.7 ; A.2 et A.4 déjà couverts par L0 | `COMPLETED` (les arbitrages restants sont toujours ouverts) |
| SCAN-01 | 19 fichiers (scans labo, revues croisées Antigravity/DeepSeek, registre de défauts, plan de validation propriétaire, inventaire hôte) | 19 | Preuves de terrain et revues | `COMPLETED`, sauf `AGENT-EXCHANGE.md` (note de coordination) et `SCAN-01-OWNER-VALIDATION-PLAN.md` (plan) en `OPEN` |
| SENTINEL-NETID-01 | `DEEPSEEK-DESIGN.md` | 1 | Proposition de conception non approuvée | `OPEN` |
| **Total** | | **54** | dont le présent document ; **53** avant sa création | |

**Doublons vérifiés le 2026-12-03 :**

| Paire | SHA-256 | Verdict |
|---|---|---|
| `TOOL-01-L1-HANDOFF-DELIVERY.md` ≡ `TOOL-01-L1-IMPLEMENTATION-DELIVERY.md` | identiques (`ebcb624d…`) | Doublon strict |
| `TOOL-01-L2-HANDOFF_DELIVERY.md` ≡ `TOOL-01-L2-IMPLEMENTATION_DELIVERY.md` | identiques (`0f169c62…`) | Doublon strict |
| `TOOL-01-L1-IMPLEMENTATION_DELIVERY.md` (souligné) vs les deux précédents | 207 lignes chacun, **une seule ligne diffère** : le champ « Rapport : SHA-256 » (§10) | **Quasi-doublon** — et fait notable : chaque fichier déclare l'empreinte de l'autre, aucune des deux valeurs ne correspond au fichier qui la contient (`8e55b19a…` et `6295261d…` vs fichiers `ebcb624d…` et `6a527580…`) |

Ce dernier point est un **exemple parfait du problème que ce plan traite** : trois copies d'un même rapport, deux empreintes auto-référentielles invérifiables, et aucune indication de laquelle fait foi. L'index résout le problème sans toucher aux fichiers.

---

## 4. Cycle de vie des communications

### 4.1 États et transitions

```text
        (valeur réelle : AE-1..AE-6)
                  │
                  ▼
                OPEN ──────────────► SUPERSEDED ◄──────────┐
                  │                        ▲               │
                  ▼                        │               │
            IN_PROGRESS ───────────────────┘               │
                  │                                        │
                  ▼                                        │
              COMPLETED ───────────────────────────────────┘
              (jamais édité : correction = nouvelle pièce ou révision)
```

Règles de transition :

| Transition | Qui | Condition | Trace |
|---|---|---|---|
| création → `OPEN` | l'auteur | un des cas AE-1..AE-6 | bloc de métadonnées §3.4 |
| `OPEN` → `IN_PROGRESS` | l'agent qui reprend | travail effectif commencé | ligne dans le document + index |
| `IN_PROGRESS` → `COMPLETED` | l'auteur ou le repreneur | livrable remis, preuves présentes | ligne `**Clôture :**` |
| `OPEN`/`IN_PROGRESS` → `SUPERSEDED` | l'auteur de la pièce qui remplace | successeur nommé | index, colonne « remplacé par » |
| `COMPLETED` → `SUPERSEDED` | idem | successeur nommé, jamais une suppression | index |

Un document **ne recule jamais** : `COMPLETED` → `OPEN` est interdit. Si le contenu doit être corrigé, une révision est créée (`-R2`) et l'ancienne passe `SUPERSEDED`.

### 4.2 Qui fait quoi

| Acte | Responsable | Ne peut pas |
|---|---|---|
| Créer une communication | l'agent qui détient l'information | créer une pièce sans cas AE-1..AE-6 |
| Clore | l'auteur, ou l'agent qui a repris et terminé | clore en supprimant du contenu |
| Marquer `SUPERSEDED` | l'auteur de la pièce qui remplace | marquer sans successeur |
| Mettre à jour l'index | l'agent qui ajoute ou clôt une pièce | réécrire une pièce `COMPLETED` |
| Supprimer | **personne**, sans autorisation propriétaire | toute suppression autonome |

### 4.3 Conservation

| Catégorie | Conservation | Justification |
|---|---|---|
| Audits et revues terminés | Permanente | preuve de l'état du code à une date |
| Rapports de livraison | Permanente | preuve d'exécution, opposable |
| Plans approuvés et exécutés | Permanente | reconstitue l'intention, utile en cas de régression |
| Plans non approuvés | Permanente mais `OPEN` | ne pas laisser croire qu'ils sont exécutés |
| Transmissions `HANDOFF` | Permanente | continuité entre agents |
| Propositions remplacées | Permanente, `SUPERSEDED` | montre pourquoi une option a été écartée |
| Brouillons sans preuve ni décision, jamais cités | Non versionnés (§8.5) | aucun risque de perte d'information |

### 4.4 Cas particuliers du dépôt

- **L'audit de gouvernance et ce plan :** l'audit est `COMPLETED` et ne doit plus être modifié, y compris pour corriger un numéro de ligne périmé. Si une correction est nécessaire, elle prend la forme d'un addendum daté.
- **`TOOL-01-L3-AUDIT-Freebuff-3.3-CLEAN-R2.2.md` :** devient la variante de référence des audits L3. Ce choix est un **fait d'index**, pas une décision produit ; il ne vaut ni approbation du plan L3, ni autorisation d'implémentation.
- **`SENTINELX-AGENT-ROUTING-ARCHITECTURE.md` :** reste `OPEN` tant que le propriétaire ne l'a pas validé. Il peut être cité comme protocole proposé, jamais comme autorité produit (§9.1).
- **SCAN-01 :** contient des adresses privées et des empreintes matérielles de laboratoire. Ce ne sont pas des secrets, mais voir §8.3.

---

## 5. Protocole de mise à jour documentaire après implémentation

### 5.1 Principe de proportionnalité

La vérification documentaire est **proportionnée au changement**. Elle ne consiste jamais à « relire la documentation » : elle consiste à répondre, document par document, à une question fermée.

| Niveau de risque (protocole §4.1) | Documents à examiner | Effort attendu |
|---|---|---|
| **R0** — reformulation, commentaire, doc sans impact | aucun | néant |
| **R1** — correctif local, test isolé | la spécification du ticket + `IMPLEMENTATION-TRACKING.md` | 2 vérifications |
| **R2** — multi-fichiers, comportement observable | + `MASTER-REFERENCE.md` + documentation technique du module | 4 vérifications |
| **R3** — contrat, persistance, sécurité, architecture | + `README.md` + références de décisions + communications ouvertes d'`agent-exchange/` | 7 vérifications |

Un agent qui examine un document et ne le modifie pas doit pouvoir dire **pourquoi** — c'est l'objet de §5.4.

### 5.2 Moment 1 — avant l'implémentation

Dans le préflight (Étape 1 du protocole : exploration en lecture seule), l'agent produit une **carte d'impact documentaire** de 7 lignes maximum, recopiée telle quelle dans le rapport de livraison :

```text
## Carte d'impact documentaire (avant implémentation)
1. docs/IMPLEMENTATION-TRACKING.md ......... à modifier (statut du lot)
2. docs/<SPEC DU TICKET> ................... à vérifier (comportement couvert ?)
3. docs/MASTER-REFERENCE.md ................ non concerné (aucune décision produit)
4. docs/<DOC TECHNIQUE DU MODULE> .......... à modifier (contrat d'appel)
5. README.md ............................... à vérifier (usage CLI modifié ?)
6. Références de décisions ................. non concerné (aucune décision nouvelle)
7. agent-exchange/ (communications ouvertes) à vérifier (<fichier cité>)
```

Verdicts autorisés : `à modifier`, `à vérifier`, `non concerné`. Un verdict `non concerné` **doit** être justifié en une demi-ligne (« aucune décision produit »). C'est ce qui empêche la déclaration creuse : on ne peut pas écrire « non concerné » sans énoncer le critère.

### 5.3 Moment 2 — pendant l'implémentation

Trois déclencheurs obligent à noter l'impact **au moment où il apparaît**, pas à la fin :

| Déclencheur | Ce qui doit être noté immédiatement |
|---|---|
| Changement de **comportement** observable (sortie CLI, message, code retour) | document technique du module + `README.md` si l'usage change |
| Changement d'**interface** (signature, option CLI, format de sortie, schéma) | `MASTER-REFERENCE` §4/§7 si le contrat est documenté, sinon doc du module |
| Changement de **contrainte** documentée (limite, dépendance, prérequis) | doc technique + éventuellement la spec du ticket |

La note est une ligne dans le brouillon de rapport (`Impact : <fichier> — <raison>`). Elle évite la reconstruction de mémoire en fin de lot, qui est la principale source d'oubli.

**Une décision propriétaire n'est jamais « notée pour plus tard » :** si l'implémentation révèle qu'une décision est nécessaire, l'agent s'arrête (règle 3 du protocole) et ne documente rien à sa place.

### 5.4 Moment 3 — à la livraison

Sept contrôles, chacun avec une **preuve exigée**. C'est le cœur anti-« documentation vérifiée ».

| # | Document | Question fermée | Preuve exigée dans le rapport | Preuve refusée |
|---|---|---|---|---|
| D1 | `docs/IMPLEMENTATION-TRACKING.md` | Le statut, le lot, les preuves et l'état Git du lot sont-ils à jour ? | diff (`+/−` lignes) ou « inchangé car … » | « à jour » |
| D2 | Spécification du ticket | Le comportement livré contredit-il la spec ? | citation de la section conforme, ou écart déclaré | « conforme » |
| D3 | `docs/MASTER-REFERENCE.md` | Une décision, un contrat ou une règle architecturale change-t-il ? | « aucune décision produit » ou référence §5 modifiée | « pas touché » |
| D4 | Documentation technique du module | Les entrées, sorties et limites documentées correspondent-elles au code ? | section et lignes vérifiées | « relu » |
| D5 | `README.md` | L'usage décrit (commande, option, résultat) est-il encore exact ? | ligne concernée ou « usage inchangé » | « inchangé » |
| D6 | Références de décisions | Une décision a-t-elle été **approuvée** par le propriétaire pendant ce lot ? | référence explicite, ou « aucune » | « rien à signaler » |
| D7 | Communications ouvertes d'`agent-exchange/` | Une transmission ouverte est-elle concernée ? | fichier et statut, ou « aucune communication ouverte sur ce périmètre » | « sans objet » |

**Trois phrases sont inacceptables** dans un rapport de livraison : « documentation vérifiée », « docs à jour », « pas d'impact documentaire » — sans les sept lignes ci-dessus. La première est une conclusion sans preuve ; les deux autres sont des affirmations sans examen.

### 5.5 Où intégrer la procédure (protocole existant, sans nouveau protocole)

Quatre insertions dans `agent-exchange/SENTINELX-AGENT-ROUTING-ARCHITECTURE.md` [PROPOSITION P-04, P-06] :

**(a) Nouvelle « Étape 7bis — Contrôle d'impact documentaire »**, entre l'Étape 7 (rapport et décision) et l'Étape 8 (opérations Git). Texte proposé :

```markdown
### Étape 7bis — Contrôle d'impact documentaire

**Agent : l'implémenteur du lot** (aucun agent supplémentaire n'est requis).

Avant de remettre le rapport, l'implémenteur reprend la carte d'impact documentaire
de l'Étape 1 et la complète selon §5.4 (sept contrôles, une preuve par contrôle).
Il met à jour, dans son périmètre autorisé, les documents dont le contenu est devenu faux,
et indique ceux qu'il a contrôlés sans modification, avec la raison.

Contraintes :
- ne pas modifier un document hors périmètre sans autorisation ;
- ne jamais créer de décision : une décision nouvelle s'arrête au propriétaire ;
- ne pas toucher aux documents `COMPLETED` d'`agent-exchange/` : une correction y prend
  la forme d'un addendum daté ;
- une livraison dont un document indispensable reste obsolète est PARTIAL, pas DONE.
```

**(b) Nouvelle règle 15** dans la liste des 14 règles communes (§6 du protocole) :

```markdown
15. **Impact documentaire.** Toute livraison identifie les documents concernés, les met à jour
    dans son périmètre et déclare, avec preuve, ceux qu'elle a contrôlés sans modification.
    Une documentation indispensable restée fausse rend la livraison incomplète.
```

**(c) Bloc « 5bis. Impact documentaire »** dans le modèle de rapport §13, entre « 5. Critères d'acceptation » et « 6. Revue indépendante » :

```text
## 5bis. Impact documentaire
- Carte d'impact (Étape 1) : <fichier: verdict>
- Documents modifiés : <fichier> — <lignes> — <raison>
- Documents contrôlés sans modification : <fichier> — <raison>
- Décisions propriétaire nouvelles : aucune / <référence>
- Communications agent-exchange concernées : aucune / <fichier> (<statut>)
```

**(d) Une ligne** dans le prompt de dispatch d'implémentation (§8.3) :

```text
Documents à examiner après implémentation : IMPLEMENTATION-TRACKING, spec du ticket,
MASTER-REFERENCE, doc technique du module, README si l'usage change, références de décisions,
communications ouvertes d'agent-exchange. Preuve exigée pour chacun (§5.4 du protocole).
```

### 5.6 Ce qui n'est PAS exigé

- Aucune vérification documentaire pour un niveau R0.
- Aucune mise à jour des documents **historiques** (`historical-references/`, paquet V2.2) : ce sont des archives, pas des documents courants.
- Aucun rapport documentaire séparé : le bloc `5bis` du rapport de livraison suffit.
- Aucun document nouveau pour un lot : si un doc manque, il est créé dans le périmètre autorisé ; sinon la spécification du ticket suffit.
- Aucune vérification des 53 fichiers d'`agent-exchange/` à chaque lot : seules les communications **ouvertes** et **citées** sont concernées.

---

## 6. Checklist commune des agents

Checklist unique, utilisable par tout agent, à recopier dans le rapport. Elle reprend les règles RG-9 et les sept contrôles de §5.4, et n'ajoute aucune obligation nouvelle.

### 6.1 Avant de travailler

| # | Vérification | Preuve minimale |
|---|---|---|
| 1 | J'ai lu `AGENTS.md`, `docs/project-reference/README.md`, `MASTER-REFERENCE`, `IMPLEMENTATION-TRACKING` | les 4 chemins cités + version/SHA si engagement |
| 2 | Le ticket et le lot autorisés sont identifiés | ID + référence de l'autorisation propriétaire (date, message) |
| 3 | Les décisions approuvées applicables sont connues | §5 de `MASTER-REFERENCE` consulté ; décisions citées |
| 4 | L'état Git réel est relevé | `git status --porcelain -uall`, branche, HEAD |
| 5 | Les fichiers protégés et non suivis sont identifiés | liste par chemin, pas un résumé |
| 6 | La carte d'impact documentaire est établie (§5.2) | 7 lignes, verdicts justifiés |

### 6.2 Pendant

| # | Vérification | Preuve minimale |
|---|---|---|
| 7 | Le périmètre de fichiers est respecté | diff par chemin vs liste autorisée |
| 8 | Les modifications préexistantes sont préservées | comparaison avant/après par chemin |
| 9 | Les changements de comportement/interface/contrainte sont notés au fil de l'eau | lignes `Impact :` |
| 10 | Aucune proposition n'est transformée en décision | toute décision nouvelle = arrêt + question |
| 11 | Aucune opération Git administrative sans autorisation | `git status` final sans commit/stash inattendu |

### 6.3 À la livraison

| # | Vérification | Preuve minimale |
|---|---|---|
| 12 | Les 7 contrôles documentaires sont renseignés (§5.4) | une ligne par document, avec preuve ou raison |
| 13 | Les tests autorisés sont exécutés et rapportés | commande exacte, code retour, PASS/FAIL |
| 14 | Le rapport suit le format §13 du protocole, bloc `5bis` inclus | rapport complet |
| 15 | Les limites et points non résolus sont déclarés | liste explicite, y compris `[MOCK]`/`[DEFERRED]`/`[NOT RUN]` |
| 16 | L'index d'`agent-exchange/` est mis à jour si une pièce a été ajoutée ou close | ligne d'index ajoutée/modifiée |

### 6.4 Ce qui rend la checklist invérifiable

Ces formulations, seules, ne constituent **pas** une preuve et doivent être refusées par le reviewer :

- « documentation vérifiée / à jour » ;
- « tests passent » sans commande ni code retour ;
- « workspace propre » sans `git status --porcelain` recopié ;
- « revue faite » sans reviewer nommé et verdict ;
- « décision approuvée » sans date et référence.

---

## 7. Modifications nécessaires aux documents existants

Aucune n'est exécutée dans cette mission. Chaque ligne indique le fichier exact, la section, le changement minimal, le motif, le risque et l'autorisation nécessaire.

### 7.1 Vue d'ensemble

| # | Fichier | Section / ligne | Changement minimal | Motif | Risque | Autorisation |
|---|---|---|---|---|---|---|
| M1 | `agent-exchange/README.md` **(nouveau)** | — | index de 1 page (§3.6) + 4 règles | 53 pièces sans index ; 7 audits L3 concurrents ; 3 doublons | faible : nouveau fichier | [PROPOSITION P-01] |
| M2 | `CLAUDE.md` **(nouveau, racine)** | — | 3 lignes de pointeur | Claude Code ne lit pas `AGENTS.md` | quasi nul (contenu normatif zéro) | [PROPOSITION P-07] |
| M3 | `AGENTS.md` | après l. 9 | +3 lignes : pointeur protocole + règle d'impact documentaire | protocole invisible ; RG-7 absente du point d'entrée | faible | propriétaire (contenu normatif) |
| M4 | `agent-exchange/SENTINELX-AGENT-ROUTING-ARCHITECTURE.md` | §5 (nouvelle Étape 7bis), §6 (règle 15), §13 (bloc 5bis), §8.3 (1 ligne), en-tête (statut) | §5.5 | rendre RG-7 exécutable sans nouveau protocole | moyen : document non validé, cité nulle part | propriétaire (D1) |
| M5 | `docs/IMPLEMENTATION-TRACKING.md` | l. 64 ; l. 294 ; l. 311 ; l. 347 ; nouveau bloc après l. 70 ; légende de statut | 6 retouches (§7.3) | statuts faux, workspace faux, travail non déclaré, vocabulaire hétérogène | **moyen** : document canonique, déjà modifié non commité | propriétaire pour les statuts d'acceptation ; **agent** pour les faits Git |
| M6 | `docs/MASTER-REFERENCE.md` | §5 (nouvel index des identifiants), §6.3 (ligne TOOL-01) | ~14 lignes | `DEC-xx` indéfinis ; TOOL-01 absent du §6.3 | faible (ajout, aucune décision promue) | propriétaire (D3) |
| M7 | `.cursor/rules/sentinelX.mdc` | l. 12 | remplacer « source of truth » + inversion d'autorité | autorité concurrente pour tout agent Cursor | **faible mais normatif** | propriétaire (D2) |
| M8 | `README.md` | l. 72 et l. 74 | corriger « Travaux restants sur T22 : SMB » ; renvoyer les tickets vers `TRACKING` | contradiction interne + nomenclature abandonnée | faible | propriétaire (vitrine) |
| M9 | `.kiro/steering/sentinelX.md` | l. 4 (statut) ; l. 452-471 (ordre #001–#020) | neutraliser la prétention à porter les tickets | source périmée présentée comme vérité | **moyen** : 677 lignes de contenu de qualité, ne pas réécrire | propriétaire (D2) |
| M10 | `.kiro/skills/impl-tracking.md` | l. 9-31 | remplacer la duplication par un pointeur vers `TRACKING` | duplication mot pour mot = divergence garantie | faible | propriétaire (document Kiro) |

**Numéros de ligne :** ceux observés le 2026-12-03, à jour des modifications non commitées. L'audit citait `README.md:71` et `TRACKING:62` ; les lignes ont dérivé de +1 et +2 dans l'intervalle. Un agent doit **rechercher le texte**, pas la ligne.

### 7.2 Textes proposés (les plus normatifs)

**M2 — `CLAUDE.md` (3 lignes, contenu normatif nul) :**

```markdown
@AGENTS.md

Puis lire `docs/project-reference/README.md` (hiérarchie d'autorité et procédure agents).
```

**M3 — `AGENTS.md`, ajout après la ligne sur les documents historiques :**

```markdown
Le protocole d'exécution (rôles, étapes, revue, format de rapport, contrôle d'impact
documentaire) est `agent-exchange/SENTINELX-AGENT-ROUTING-ARCHITECTURE.md`. Il organise
le travail ; il ne fait pas autorité sur le produit, qui reste `docs/MASTER-REFERENCE.md`.
```

**M7 — `.cursor/rules/sentinelX.mdc`, ligne 12, remplacement :**

```markdown
Full context: `.kiro/steering/sentinelX.md` (architecture stable et règles de couche).
Authority on product decisions: `docs/MASTER-REFERENCE.md`; on ticket status:
`docs/IMPLEMENTATION-TRACKING.md`. If this file conflicts with either, they win.
```

**M8 — `README.md`, lignes 72 et 74 :**

```markdown
**Travaux restants sur T22** (à mettre à jour à chaque lot) : voir `docs/IMPLEMENTATION-TRACKING.md`.

Détail des tickets et statuts : `docs/IMPLEMENTATION-TRACKING.md`. Documentation complémentaire :
`docs/SENTINEL-FINDINGS.md`, `docs/SENTINEL-LIFECYCLE.md`, `docs/SENTINEL-NOTIFICATIONS.md`,
`docs/T22-CREDENTIALS.md`.
```

### 7.3 M5 — les six retouches de `IMPLEMENTATION-TRACKING.md`

| Retouche | Emplacement | Changement | Autorisation |
|---|---|---|---|
| M5a | après le bloc « État général du projet » (fin l. 70) | nouveau bloc `## Ticket actif` (§7.6) | agent (faits Git) |
| M5b | l. 64 | « Workspace : propre » → état réel constaté (6 modifiés, 2 non suivis + `agent-exchange/`) | agent (fait vérifiable) |
| M5c | l. 311 | « proposition, non autorisé » → « L0 `43fea29` et L1 `095f023` commités ; L2 non commité ; L3 non autorisé (aucun mandat de démarrage ; C26/C27/C28 ouverts — conflit sur le caractère bloquant de C26 signalé en §9.5) ; acceptation propriétaire non prononcée » | agent pour les faits ; **propriétaire** pour l'acceptation |
| M5d | l. 347 | idem : « CLI-01 non autorisé ; TOOL-01 en cours, L3 non autorisé (C26/C27/C28 ouverts) » | idem |
| M5e | après l. 294 | remonter les questions ouvertes (SMB-01, DEC-04/11/12/14/16/17) dans un bloc « Questions au propriétaire », sans les trancher | agent (mise en forme) ; aucune décision |
| M5f | en-tête « Format des tâches » | ajouter la légende unique de statut (§7.7) | agent |

### 7.4 Ce qui n'est PAS fait

- **Pas de copie du protocole dans `docs/`.** Déplacer ou dupliquer `SENTINELX-AGENT-ROUTING-ARCHITECTURE.md` créerait exactement le conflit d'autorité dénoncé en C4. Il est complété **là où il est**, puis indexé.
- **Pas de `docs/AGENT-EXECUTION-PROTOCOL.md`.** Le protocole existe (522 lignes). Un second fichier produirait deux vérités.
- **Pas de `AGENT-MISSION-TEMPLATE.md`.** Le §13 du protocole est déjà le modèle de rapport de livraison, en 9 sections. Le brief de mission, lui, est fourni par le propriétaire à chaque fois : il n'a pas à être normalisé.
- **Pas de fichier d'instructions par modèle.** `AGENTS.md` couvre Codex, Cursor, Copilot et OpenCode ; un adaptateur Claude suffit.

### 7.5 Remplacements refusés (et pourquoi)

| Proposition écartée | Raison |
|---|---|
| Second registre de décisions | `MASTER-REFERENCE` §5 suffit ; il manque un index (§9.4) |
| Front-matter YAML sur les 53 documents | réécrirait des `COMPLETED` et invaliderait leurs SHA |
| Lint documentaire en CI | aucun bénéfice démontré à l'échelle actuelle (1 propriétaire, ~6 agents, 3 tickets actifs) |
| Génération automatique de l'index | l'index doit porter des jugements (canonique, remplacé par, autorité) qu'un script ne peut pas produire |
| Suppression des 7 audits L3 | ce sont des preuves de revue ; `SUPERSEDED` suffit |
| Fusion de `agent-exchange/` dans `docs/` | mélangerait communications et références canoniques ; l'espace d'échange a un cycle de vie distinct |

### 7.6 Texte proposé pour le bloc « Ticket actif »

```markdown
## Ticket actif

Ticket      : TOOL-01 — L3 (non autorisé ; C26/C27/C28 en attente de décision propriétaire — voir §9.5)
Branche     : a4-arena — HEAD 095f023
Autorisation: L0 et L1 (commits 43fea29, 095f023) ; L2 livré non commité ; L3 non autorisé
En cours    : aucun lot actif autorisé ; core/scan_context.py (L3 lot 1) présent, non suivi
Prochain arrêt : décision propriétaire sur C26/C27/C28 et sur le sort de L2 non commité
Dernière vérification : 2026-12-03 (agent Freebuff) — faits Git, aucune acceptation prononcée
```

### 7.7 Légende unique de statut (à insérer dans `TRACKING`)

| État | Sens | Ne signifie pas |
|---|---|---|
| `proposé` | idée ou analyse documentée | autorisé |
| `spécifié` | spec écrite et relue | approuvé |
| `approuvé` | décision propriétaire explicite et datée | implémenté |
| `implémenté` | code présent (commit identifié) | vérifié |
| `vérifié techniquement` | tests exécutés, preuves fournies | accepté |
| `accepté propriétaire` | acceptation explicite, datée, par le propriétaire | figé |
| `remplacé` | une autre pièce fait foi | supprimé |

Règle : un ticket ne peut jamais afficher un état supérieur à celui justifié par une preuve. « Acceptation à confirmer » n'est **pas** un état de cette table : c'est une **question au propriétaire** (M5e), et elle doit figurer dans le bloc des questions, avec sa date d'ouverture.

---

## 8. Stratégie de versionnement et de conservation

### 8.1 Principes [RÈGLE PROPRIÉTAIRE RG-5, RG-6 + PROPOSITION P-08]

1. **Git conserve l'historique utile, pas chaque note.** Le critère n'est pas « le fichier existe », c'est « le fichier porte une décision, une preuve ou une reprise ».
2. **Classer avant d'`add`.** Aucun `git add agent-exchange` global : le tri précède le versionnement.
3. **Ne rien supprimer pour versionner.** Un brouillon se laisse hors Git ; il ne s'efface pas.
4. **Un commit = une catégorie**, pour que l'historique reste lisible et qu'un revert reste possible.
5. **L'index référence des SHA-256**, donc il se met à jour à chaque ajout, pas à chaque modification de contenu.

### 8.2 Classification avant `git add`

| Classe | Contenu | Décision | Justification |
|---|---|---|---|
| **A — Décision et preuve** | audit de gouvernance, ce plan, protocole de routage, plans L1/L2/L3, notes d'arbitrages (`L1-OWNER-DECISIONS`), livraisons L0/L1/L2, revues indépendantes, `PRIVILEGE-LAUNCH-AUDIT`, `NETWORK-ID-STABILITY-ADDENDUM`, `SENTINEL-NETID-01/DEEPSEEK-DESIGN` | **Versionner** | sans elles, aucune décision n'est opposable ni reconstructible |
| **B — Preuve de terrain** | les 19 fichiers `scan-01/` | **Versionner**, sous réserve du contrôle §8.3 | preuves de défauts confirmés, citées par `TRACKING` |
| **C — Référentiel de travail** | `ARCHITECTURE-PROPOSAL-V2.1` (+ V1/V2 et change-logs), `L3-IMPLEMENTATION-DECISIONS`, `L3-LOT-2-IMPLEMENTATION-SPEC`, matrice de réponse V2.1 | **Versionner** | ce sont les référentiels que les lots futurs citeront par SHA |
| **D — Doublon ou quasi-doublon** | `L1-HANDOFF-DELIVERY`, `L2-HANDOFF_DELIVERY`, `L1-IMPLEMENTATION_DELIVERY` (souligné) | **Versionner une seule fois par contenu**, indexer les autres comme `SUPERSEDED` | conserver la trace du doublon sans dupliquer le contenu dans Git |
| **E — Brouillon sans valeur** | à identifier au cas par cas ; **aucun cas avéré à ce jour** | **Ne pas versionner** | aucun intérêt historique démontré |
| **F — Non documentaire** | tout fichier binaire ou temporaire d'`agent-exchange/` | **Ne pas versionner** | aucun |

**Constat :** l'inventaire ne révèle **aucun brouillon sans valeur** dans les 53 fichiers. Tous relèvent de A, B, C ou D. Le tri consiste donc à **choisir un nom canonique par contenu**, pas à exclure des fichiers.

### 8.3 Contrôle préalable à tout `git add`

| Contrôle | Méthode | Résultat au 2026-12-03 |
|---|---|---|
| Secrets | motifs `password = "…"`, `BEGIN … PRIVATE KEY`, tokens | **aucune correspondance** dans `agent-exchange/` |
| Données personnelles | noms, e-mails, identifiants | non détectés dans les en-têtes examinés |
| Données de laboratoire | adresses privées et empreintes MAC (`192.168.1.0/24`, `192.168.57.0/24`) | **présentes** dans `scan-01/` — ce sont des preuves de test sur réseau privé, pas des secrets ; à commiter en connaissance de cause |
| Fichiers volumineux | > 1 Mo | aucun fichier individuel de cette taille (total 2,0 Mo) |
| Références sortantes | chemins hors dépôt | `/home/anonymous/Téléchargements/...` cité dans `docs/project-reference/README.md`, pas dans `agent-exchange/` |

Le point « données de laboratoire » est le seul qui demande un **accord explicite** : commiter `scan-01/` inscrit durablement le plan d'adressage du réseau local du propriétaire dans l'historique Git. Ce n'est pas un secret, mais c'est une décision qui lui appartient (§11, D4).

### 8.4 Méthode d'exécution proposée (non exécutée)

```bash
# 1. Branche dédiée, créée depuis HEAD sans toucher au working tree
git checkout -b docs/agent-exchange-archive

# 2. Commit 1 — décisions, preuves, référentiels (classes A et C)
git add agent-exchange/SENTINELX-AGENT-ROUTING-ARCHITECTURE.md \
        agent-exchange/PROJECT-DOCUMENTATION-GOVERNANCE-AUDIT.md \
        agent-exchange/PROJECT-DOCUMENTATION-GOVERNANCE-RESOLUTION-PLAN.md \
        agent-exchange/tool-01/ agent-exchange/sentinel-netid-01/
git commit -m "docs(agent-exchange): archive decision, delivery and review records"

# 3. Commit 2 — preuves de terrain (classe B), après accord du propriétaire
git add agent-exchange/scan-01/
git commit -m "docs(agent-exchange): archive SCAN-01 lab evidence and cross-reviews"

# 4. Commit 3 — index (après les deux précédents, pour référencer des chemins stables)
git add agent-exchange/README.md
git commit -m "docs(agent-exchange): add authority index for exchange records"

# 5. Vérification
git status --porcelain -uall      # seules les modifications préexistantes doivent rester
git show --stat HEAD~2..HEAD
```

**Précautions obligatoires :**

- `git checkout -b` **ne modifie pas** le working tree : les 6 fichiers modifiés et `core/scan_context.py` restent intacts. Aucun `stash`, aucun `reset`, aucun `clean`.
- Les `git add` sont **par chemin**, jamais `git add agent-exchange` : cela permettrait de retirer un fichier de l'index avant commit si la classification se révélait fausse.
- Les doublons ne sont **pas** exclus de Git par cette méthode : ils sont commités une fois puis marqués `SUPERSEDED` dans l'index. Supprimer physiquement un doublon reste une décision propriétaire (§11, D5).
- Aucun `push` : l'historique distant n'est pas concerné par cette mission.

### 8.5 Après versionnement

- L'index est la seule pièce à mettre à jour lors d'un ajout : une ligne + éventuellement un statut.
- Un document `COMPLETED` ne change plus ; une correction produit un addendum, ce qui laisse un diff lisible dans Git.
- Le bloc « Ticket actif » de `TRACKING` reste la référence d'état : `agent-exchange/` ne le remplace jamais (RG-4).

---

## 9. Résolution détaillée des huit constats de l'audit

Pour chacun : fait vérifié le 2026-12-03, solution, justification, fichiers, risques, décision éventuelle.

### 9.1 — Constat 10.1 : `agent-exchange/` doit-il être versionné ?

**Fait vérifié.** 53 fichiers, 2,0 Mo, tous en `??`. Aucun commit contenant `agent-exchange/` n'est ancêtre de `HEAD`. `.gitignore` ne l'exclut pas.

**Solution [PROPOSITION].** Versionner **par classification** (§8.2), sur branche dédiée `docs/agent-exchange-archive`, en 3 commits, sans `push`. Ne pas versionner l'espace entier comme un bloc indistinct.

**Justification.** Le risque C1 n'est pas « le dossier n'est pas dans Git » : c'est « les décisions et preuves ne sont pas dans Git ». Versionner 2,0 Mo sans tri rendrait l'historique illisible et reproduirait le problème des 7 audits concurrents. La règle du propriétaire (§2.2, RG-1 à RG-3) fournit le critère de tri : seule la valeur de décision, de preuve et de reprise justifie la conservation.

**Fichiers.** `agent-exchange/` (53 → 54), plus `agent-exchange/README.md` (M1).

**Risques.** (a) commiter sur `a4-arena` mélangerait documentation et L2 non commité → branche dédiée ; (b) `scan-01/` inscrit le plan d'adressage privé → accord explicite (§8.3) ; (c) un `git add` large pourrait inclure un fichier indésirable → `add` par chemin.

**Décision propriétaire.** Oui : autorisation de créer la branche et de commiter (**D4**).

### 9.2 — Constat 10.2 : quelle autorité pour `.kiro/steering/sentinelX.md` ?

**Fait vérifié.** `.cursor/rules/sentinelX.mdc:12` déclare le steering « source of truth » et lui donne priorité en cas de conflit. `README.md:74` y renvoie pour les tickets. Le steering (677 lignes, v1.1) contient un ordre `#001`–`#020` (l. 452-471) qui n'est plus la nomenclature utilisée, et n'évoque ni SMB-01, ni TOOL-01, ni `DEC-0*`, ni D5.

**Solution [PROPOSITION].** Trois actes, aucun retrait de contenu :
1. `M7` : corriger `.cursor/rules/sentinelX.mdc:12` (autorité produit → `MASTER-REFERENCE`, statut → `IMPLEMENTATION-TRACKING`) ;
2. `M9` : dans `.kiro/steering/sentinelX.md`, neutraliser la prétention à porter les tickets — une note en l. 4 et un avertissement au-dessus de l'ordre l. 452 indiquant qu'il s'agit d'un **ordre historique**, remplacé par DEC-02 et le suivi ;
3. `M8` : `README.md:74` renvoie vers `TRACKING` au lieu du steering.

**Justification.** Le steering est la meilleure référence d'**architecture stable** du dépôt (vision, pipeline, Finding, scoring, règles de couche). Le supprimer ou le réécrire détruirait une valeur réelle. Ce qui doit disparaître, c'est l'**assertion d'autorité**, pas le contenu. Deux lignes suffisent, et RG-11 fixe la cible.

**Fichiers.** `.cursor/rules/sentinelX.mdc`, `.kiro/steering/sentinelX.md`, `README.md`.

**Risques.** Modifier 677 lignes serait une réécriture : la solution se limite à **deux insertions** et **une ligne remplacée**. Risque résiduel : un agent Kiro qui a mémorisé l'ancienne règle — atténué par l'avertissement en tête du steering.

**Décision propriétaire.** Oui : statut du steering (**D2**). C'est la seule décision qui ne peut pas être prise techniquement.

### 9.3 — Constat 10.3 : `A.1–A.7`, `D-01–D-12`, `O-01–O-14` sont-elles acquises ?

**Fait vérifié.** `TOOL-01-L1-IMPLEMENTATION-PLAN.md` §1 liste D-01 à D-12 comme « acquises et non rouvertes ». `TOOL-01-L1-OWNER-DECISIONS.md` documente A.1–A.7 : A.2 et A.4 sont couverts par L0, A.1/A.3/A.5/A.6/A.7 restent ouverts. Aucune de ces références n'apparaît dans `MASTER-REFERENCE` §5.

**Solution [PROPOSITION].** Ne pas les promouvoir et ne pas les rouvrir :
- `MASTER-REFERENCE` §5 reçoit une sous-section « **Décisions externes au registre** » listant, en une ligne chacune, `D-01…D-12` (statut : acquises, source : plan L1 §1) et `A.1…A.7` (statut : A.2/A.4 couverts, les cinq autres ouverts, source : note d'arbitrages) ;
- aucune de ces lignes ne porte le mot « approuvée » sans référence datée à une décision propriétaire.

**Justification.** Le risque C5 est un risque de **lecture**, pas de statut : un agent qui voit `DEC-04` dans une colonne « Dépend de » doit pouvoir trouver ce que c'est. Un index qui dit « acquise, source X » supprime l'ambiguïté sans rien décider. Inscrire `D-01…D-12` comme « approuvées » dans §5 serait exactement la promotion que RG-12 interdit.

**Fichiers.** `docs/MASTER-REFERENCE.md` §5 (M6).

**Risques.** Faible : ajout de lignes, aucun statut créé. Risque réel : qu'un lecteur confonde « indexées » et « approuvées » → chaque ligne porte explicitement `source` et `statut`, et l'intitulé de la sous-section dit « externes au registre ».

**Décision propriétaire.** Oui, sur la formulation (**D3**) : accepte-t-il que ces identifiants soient **indexés sans être promus**, ou préfère-t-il les laisser hors de `MASTER-REFERENCE` ?

### 9.4 — Constat 10.4 : définir `DEC-04, DEC-11, DEC-12, DEC-14, DEC-16, DEC-17`

**Fait vérifié.** `TRACKING:294` les déclare « non résolues (ne pas trancher dans ce suivi) » et les utilise comme dépendances (`REP-01 → DEC-16`, `OS-01 → DEC-12`, `A2-01 → DEC-11`, `D6 → DEC-04`). `MASTER-REFERENCE` n'en définit aucune. Leurs seules définitions sont dans le paquet V2.2, étiqueté PROPOSITION, auquel `project-reference/README.md` §B(5) refuse toute autorité.

**Solution [PROPOSITION].** **Ne pas les définir.** Inscrire dans `MASTER-REFERENCE` §5 une table « Identifiants de décision non instruites » : identifiant, tickets qui en dépendent, statut `non instruite`, document source (paquet V2.2, sans autorité). Une ligne par identifiant.

**Justification.** Définir `DEC-04` obligerait à extraire d'un document sans autorité une décision que le propriétaire n'a pas prise — c'est précisément l'invention interdite par RG-12. En revanche, laisser six identifiants sans aucune trace oblige chaque agent à fouiller un document non autoritaire pour interpréter un document canonique. L'index résout le second problème sans créer le premier.

**Fichiers.** `docs/MASTER-REFERENCE.md` §5 (M6) ; `TRACKING:294` conservé, éventuellement complété d'un renvoi à l'index.

**Risques.** Qu'un agent lise « indexée » comme « tranchée » → le statut `non instruite` est explicite et répété ; une dépendance vers une décision non instruite devient visiblement un **blocage**, ce qui est l'effet recherché.

**Décision propriétaire.** Oui (**D3**) : indexer sans définir, ou définir maintenant (une ligne chacune, sous sa responsabilité).

### 9.5 — Constat 10.5 : statut de TOOL-01 (L0/L1/L2/L3)

**Fait vérifié.** `TRACKING:311` et `:347` disent « proposition, non autorisé ». Réalité : `43fea29` (L0) et `095f023` (L1) sur `a4-arena` ; L2 livré non commité (6 fichiers, +941/−31) ; L3 planifié (rév. 3.2) et non autorisé ; `core/scan_context.py` (606 l.) et `tests/test_scan_context.py` (726 l.) présents, non suivis. **Fait nouveau depuis l'audit :** le protocole de routage §12.3 cite « le plan L3, révision 3.1 », alors que le plan sur disque est en **révision 3.2**. Deux documents décrivent donc deux états du même plan. **Fait nouveau, à ne pas trancher ici :** le protocole de routage §12.3 (qui cite le plan en révision 3.1) affirme que C26 bloque le démarrage de L3, tandis que `TOOL-01-L3-ARCHITECTURE-TARGETED-AUDIT.md` (l. 179) affirme que C26/C27/C28 « ne bloquent pas la livraison de L3 ». Ce plan constate le conflit ; seul le propriétaire peut dire quel document fait foi sur ce point.

**Solution [PROPOSITION].** Séparer deux écritures :
- **faits Git** (correction par l'agent, aucun arbitrage) : L0/L1 commités (`43fea29`, `095f023`), L2 livré non commité, L3 non autorisé, `scan_context.py` non suivi ;
- **acceptation** (propriétaire) : la formule « accepté » n'est écrite qu'après une décision explicite. Tant qu'elle n'existe pas, le suivi porte `implémenté` / `vérifié techniquement`, jamais `accepté propriétaire`.

Corriger aussi la référence de révision dans le protocole (§12.3 : 3.1 → 3.2) — ou dans le plan, selon laquelle est la bonne ; le fait doit être signalé, pas deviné.

**Justification.** Un statut faux oblige le prochain agent soit à bloquer inutilement, soit à réimplémenter L0/L1. Cette séparation permet de corriger le suivi **immédiatement**, sans attendre un arbitrage, et sans usurper l'acceptation.

**Fichiers.** `docs/IMPLEMENTATION-TRACKING.md` (l. 311, 347 ; bloc `Ticket actif`), `docs/MASTER-REFERENCE.md` §6.3, `agent-exchange/SENTINELX-AGENT-ROUTING-ARCHITECTURE.md` §12.3.

**Risques.** Faible sur les faits (vérifiables par `git log`). Moyen sur la formulation d'acceptation : une tournure ambiguë (« accepté techniquement ») pourrait être lue comme une acceptation produit → le vocabulaire de §7.7 est normatif.

**Décision propriétaire.** Oui pour l'acceptation (**D6**), non pour les faits.

### 9.6 — Constat 10.6 : `SMB-01` est-il accepté ?

**Fait vérifié.** `TRACKING:294` porte « acceptation propriétaire à confirmer (aucune acceptation explicite retrouvée) » depuis 2026-11-14, repris l. 347. Le code est intégré et poussé (`6274446`). Aucune acceptation n'existe dans les documents.

**Solution [PROPOSITION].** **Ne rien inventer.** Déplacer la mention dans le bloc « Questions au propriétaire » (M5e), avec sa date d'ouverture (2026-11-14) et l'état factuel du code. Le tableau garde `implémenté` et signale la question. Si le propriétaire répond, la réponse est enregistrée avec sa date.

**Justification.** Un « à confirmer » vieux de trois semaines n'est pas un statut : c'est une question qui n'a jamais été posée. La sortir du tableau de statuts et la poser explicitement est la seule action conforme à RG-12. Écrire « accepté » serait une invention ; la laisser indéfiniment dans une colonne « Statut » maintient la confusion.

**Fichiers.** `docs/IMPLEMENTATION-TRACKING.md` (l. 294, 347).

**Risques.** Qu'un lecteur conclue à une régression de statut → le bloc de questions indique explicitement « code intégré et poussé ; seule l'acceptation formelle manque ».

**Décision propriétaire.** Oui (**D6**) : accepter, refuser, ou maintenir la question avec une échéance.

### 9.7 — Constat 10.7 : doublons L1/L2 et 7 audits L3

**Fait vérifié.** Deux paires SHA-identiques + **un quasi-doublon** découvert le 2026-12-03 : trois fichiers L1 de 207 lignes, dont deux identiques et un troisième qui ne diffère que par la ligne « Rapport : SHA-256 » — et dont les deux valeurs déclarées ne correspondent à aucun des fichiers présents. 7 audits L3 sans indication de celui qui fait foi.

**Solution [PROPOSITION].**
1. **Aucune suppression.** L'index désigne un nom canonique par contenu, marque les autres `SUPERSEDED` avec pointeur.
2. Canoniques proposés : `TOOL-01-L1-IMPLEMENTATION-DELIVERY.md`, `TOOL-01-L2-IMPLEMENTATION_DELIVERY.md`, `TOOL-01-L3-AUDIT-Freebuff-3.3-CLEAN-R2.2.md`.
3. Les SHA auto-référentiels invérifiables sont **signalés dans l'index** (« empreinte déclarée invérifiable : le fichier se cite lui-même ») plutôt que corrigés, car corriger réécrirait un rapport de livraison `COMPLETED`.

**Justification.** RG-6 interdit la suppression non autorisée ; l'index suffit à lever l'ambiguïté, qui est le vrai problème (I7/I8). Réécrire un rapport pour corriger son empreinte modifierait une preuve — exactement ce que la politique de conservation veut éviter.

**Fichiers.** `agent-exchange/README.md` (M1) ; aucun fichier de livraison modifié.

**Risques.** Faible. Risque de confusion résiduel tant que les fichiers existent : atténué par la colonne « remplacé par » de l'index.

**Décision propriétaire.** Oui (**D5**) si une suppression physique est souhaitée ; non si l'archivage indexé suffit.

### 9.8 — Constat 10.8 : à quel lot appartient `core/scan_context.py` ?

**Fait vérifié.** Le fichier (606 l.) et ses tests (726 l.) sont non suivis, absents de `docs/` (`grep 'scan_context'` → 0 occurrence), et cités uniquement par des propositions TOOL-01. **Précision propriétaire du 2026-12-03 :** ils appartiennent à **TOOL-01 L3, lot 1**.

**Solution [PROPOSITION].** Déclarer le fait, sans rien commiter :
- `TRACKING` (bloc `Ticket actif`) : « `core/scan_context.py` et `tests/test_scan_context.py` — TOOL-01 L3 lot 1 — présents, non suivis, lot non autorisé » ;
- `MASTER-REFERENCE` §6.3 : ligne TOOL-01 « L0/L1 commités ; L2 livré non commité ; L3 lot 1 préparé (fichiers non suivis) ; L3 non autorisé ».

**Justification.** L'attribution au lot 1 supprime l'ambiguïté d'appartenance (§10.8 de l'audit) mais **aggrave** le risque de perte : le lot n'étant pas autorisé, le fichier reste hors Git tant qu'aucune décision de préservation n'est prise, indépendamment du sort de C26. Le déclarer est le minimum ; le protéger est une décision distincte.

**Fichiers.** `docs/IMPLEMENTATION-TRACKING.md`, `docs/MASTER-REFERENCE.md` §6.3.

**Risques.** **Élevé si non traité** : `git clean -fd` ou un `checkout` détruit 1 332 lignes de travail. Le déclarer ne le protège pas ; seule une décision le protège.

**Décision propriétaire.** Oui (**D7**) : conserver ces fichiers hors Git en connaissance de cause, ou autoriser un commit de préservation (sur branche dédiée, sans intégration), ou les déplacer hors du workspace.

---

## 10. Ordre d'exécution recommandé

Ordonné par **risque décroissant de perte**, puis par dépendance. Chaque étape est indépendante et réversible.

| # | Action | Dépend de | Autorisation | Effort | Réversible |
|---|---|---|---|---|---|
| **1** | Rédiger `agent-exchange/README.md` (M1) et `CLAUDE.md` (M2) | rien | proposition — création de fichiers neufs | 30 min | oui (suppression) |
| **2** | Corriger les **faits Git** dans `TRACKING` : M5a, M5b, M5c (faits seulement), M5d, M5e, M5f | §9.5, §9.6, §9.8 (analyse) | agent — faits vérifiables | 30 min | oui (diff) |
| **3** | Compléter le protocole (M4) : Étape 7bis, règle 15, bloc 5bis, ligne §8.3, correction de la référence 3.1→3.2 | validation du protocole (D1) | propriétaire | 20 min | oui |
| **4** | `AGENTS.md` (M3) : pointeur protocole + règle d'impact | étape 3 | propriétaire | 5 min | oui |
| **5** | Corriger l'autorité : M7, M8, M9 | D2 | propriétaire | 20 min | oui |
| **6** | `MASTER-REFERENCE` §5 : index des identifiants + décisions externes (M6) ; §6.3 ligne TOOL-01 | D3 | propriétaire | 25 min | oui |
| **7** | `TRACKING` : bloc `Ticket actif`, vocabulaire d'acceptation | D6 | propriétaire | 15 min | oui |
| **8** | Versionner `agent-exchange/` en 3 commits sur branche dédiée (§8.4) | D4, D5 | propriétaire | 20 min | oui (branche locale) |
| **9** | `TRACKING` : mise à jour de l'index après commit (SHA réels) | étape 8 | agent | 10 min | oui |

**Deux lots, pas neuf décisions :**

- **Lot 0 — sans arbitrage (étapes 1, 2 et la partie factuelle de 9)** : ne touche à aucune décision, ne crée aucune norme, ne modifie que des faits vérifiables. Peut être autorisé immédiatement.
- **Lot 1 — après arbitrage (étapes 3 à 8)** : contient les trois décisions structurantes (D1 protocole, D2 autorité, D3 index des décisions) et le versionnement (D4/D5).

**Ce qui ne doit pas être fait dans cet ordre :** versionner (8) avant de corriger les faits (2) inscrirait dans l'historique des documents dont les statuts canoniques sont faux ; corriger l'autorité (5) avant de valider le protocole (3) laisserait `AGENTS.md` pointer vers un protocole non validé.

---

## 11. Décisions qui nécessitent encore l'arbitrage du propriétaire

| # | Question | Options | Recommandation | Constat lié |
|---|---|---|---|---|
| **D1** | Le protocole `SENTINELX-AGENT-ROUTING-ARCHITECTURE.md` (v1.0, statut « proposition ») est-il **validé** — et dans quelle version, avant ou après l'ajout de l'Étape 7bis ? | (a) valider v1.0 puis publier v1.1 avec l'Étape 7bis ; (b) valider directement v1.1 ; (c) laisser en proposition | **(b)** : une seule validation, un seul document opposable. Tant qu'il reste « proposition », `AGENTS.md` ne peut que le citer comme proposition | 9.5, §7.4 |
| **D2** | Statut du steering `.kiro/steering/sentinelX.md` | (a) architecture stable, autorité produit à `MASTER-REFERENCE` ; (b) steering canonique, MASTER subordonné ; (c) statu quo | **(a)**. Le steering ne connaît ni SMB-01, ni TOOL-01, ni aucun `DEC-xx` ; il ne peut pas être la référence produit | 9.2 |
| **D3** | Traitement des identifiants `DEC-04/11/12/14/16/17` et des décisions externes `A.1–A.7`, `D-01–D-12`, `O-01–O-14` | (a) indexer **sans promouvoir** (statut « non instruite » / « acquise, source X ») ; (b) définir maintenant, une ligne chacune ; (c) ne rien inscrire | **(a)** : supprime le piège de lecture sans créer de décision | 9.3, 9.4 |
| **D4** | Versionner `agent-exchange/` : quelle branche, quels commits, autorisation de `git add`/commit ? | (a) branche `docs/agent-exchange-archive`, 3 commits (§8.4) ; (b) commit unique sur `a4-arena` ; (c) rester hors Git | **(a)**. Le commit unique sur `a4-arena` mélangerait documentation et L2 non commité | 9.1 |
| **D5** | Doublons L1/L2 et 7 audits L3 | (a) archiver + indexer, aucune suppression ; (b) supprimer les doublons stricts après vérification ; (c) ne rien faire | **(a)** d'abord. La suppression peut suivre, une fois l'index en place et les références vérifiées | 9.7 |
| **D6** | Acceptation de `SMB-01` et de TOOL-01 L0/L1/L2 | (a) accepter explicitement, avec date ; (b) maintenir la question avec échéance ; (c) refuser et rouvrir | À trancher. Aucune acceptation ne peut être écrite sans réponse ; la question doit quitter la colonne « Statut » | 9.5, 9.6 |
| **D7** | Sort de `core/scan_context.py` + `tests/test_scan_context.py` (L3 lot 1, 1 332 lignes non suivies, lot non autorisé (C26/C27/C28 ouverts)) | (a) les laisser non suivis et déclarés ; (b) commit de préservation sur branche dédiée, sans intégration ; (c) les sortir du workspace | **(b)** : un lot non autorisé peut le rester des semaines ; 1 332 lignes non suivies sont à la merci d'un `git clean` | 9.8 |

**Aucune de ces sept décisions n'est prise dans ce document.**

---

## 12. Critères d'acceptation de la future mise en œuvre

La mise en œuvre sera considérée comme correcte si **tous** les critères suivants sont vérifiables par un tiers, sans lire l'historique de conversation.

### 12.1 Sur la politique

| # | Critère | Vérification |
|---|---|---|
| C1 | `agent-exchange/README.md` existe et indexe **toutes** les pièces du dossier | `find agent-exchange -type f` vs lignes de l'index : aucune pièce absente |
| C2 | Chaque ligne d'index porte ticket, type, statut, date, autorité, remplaçant | lecture de l'index |
| C3 | Aucun document `COMPLETED` n'a été réécrit | `git diff` sur les pièces concernées : vide |
| C4 | Aucun doublon n'a été supprimé sans décision | `git status` et inventaire : tous présents |
| C5 | Aucun fichier créé hors M1 et M2 | `git status --porcelain` |

### 12.2 Sur le protocole

| # | Critère | Vérification |
|---|---|---|
| C6 | L'Étape 7bis, la règle 15 et le bloc `5bis` existent dans le protocole | lecture des §5, §6, §13 |
| C7 | Un rapport de livraison produit avec ce protocole contient les 7 contrôles documentaires | rapport de test sur un lot fictif |
| C8 | Aucun second protocole, modèle de mission ou registre n'a été créé | `git status` + inventaire `docs/` |

### 12.3 Sur les faits

| # | Critère | Vérification |
|---|---|---|
| C9 | Le statut TOOL-01 dans `TRACKING` correspond à `git log` | `git log --oneline \| grep tool-01` vs lignes 311/347 |
| C10 | L'état du workspace déclaré correspond à `git status --porcelain -uall` | comparaison ligne à ligne |
| C11 | Le blob « Ticket actif » nomme un ticket, un lot, une branche, un HEAD, une autorisation, un prochain arrêt | lecture |
| C12 | « Acceptation à confirmer » n'apparaît plus dans une colonne « Statut » | recherche du texte |

### 12.4 Sur l'autonomie d'un agent froid

Test de reprise, à exécuter par un agent **sans** historique de conversation, en lecture seule :

1. Peut-il nommer le ticket actif, son lot et son autorisation, sans ouvrir `agent-exchange/` ? *(attendu : oui, via `TRACKING`)*
2. Peut-il dire ce qui est modifié et non suivi dans le workspace ? *(attendu : oui)*
3. Peut-il distinguer une décision approuvée d'une proposition, pour `DEC-11` et pour A.5 ? *(attendu : oui, via l'index §5)*
4. Peut-il trouver le protocole d'exécution depuis `AGENTS.md` en un seul saut ? *(attendu : oui)*
5. Peut-il identifier, pour TOOL-01 L3, la pièce qui fait foi parmi 7 audits ? *(attendu : oui, via l'index)*

Si l'une de ces cinq réponses est « non », la mise en œuvre n'est pas terminée.

### 12.5 Sur la non-bureaucratie

| # | Critère | Vérification |
|---|---|---|
| C13 | Aucun document ne demande un compte rendu par opération | relecture des ajouts : aucun `journal`, `log quotidien`, `rapport systématique` |
| C14 | Le nombre de documents normatifs n'a pas augmenté | inventaire `AGENTS.md` + `docs/` + `CLAUDE.md` = +1 adaptateur seulement |
| C15 | La vérification documentaire est proportionnée | la matrice §5.1 existe et distingue R0/R1/R2/R3 |

---

## Annexe A — Preuves de vérification et limites

### A.1 Commandes exécutées le 2026-12-03 (lecture seule)

| Commande | Résultat |
|---|---|
| `git branch --show-current` ; `git log --oneline -3` | `a4-arena` ; `095f023`, `43fea29`, `163a73c` |
| `git status --porcelain` | 6 modifiés, 3 chemins non suivis (`agent-exchange/` — 54 fichiers, `core/scan_context.py`, `tests/test_scan_context.py`) — **diffère de l'audit** (52 `??`, « 4 non suivis ») : +2 fichiers d'`agent-exchange/` depuis l'audit, dont le présent plan |
| `find agent-exchange -type f \| wc -l` | 53 avant rédaction du présent document (31 `tool-01`, 19 `scan-01`, 1 `sentinel-netid-01`, 2 racine) ; 54 après |
| `du -sh agent-exchange` | 2,0 Mo |
| `sha256sum` sur les livraisons L1/L2 | 2 paires identiques ; 1 quasi-doublon de 207 lignes dont seule la ligne d'empreinte diffère |
| `diff -u` sur les deux L1 | 1 hunk, 1 ligne |
| `grep -rliE "password…=…"` et `BEGIN … PRIVATE KEY` dans `agent-exchange/` | aucune correspondance |
| `grep -n` sur `README.md`, `TRACKING`, `MASTER`, `.cursor`, `.kiro` | lignes citées §§7 et 9 |
| `cat .gitignore` ; `git branch -a` | `agent-exchange/` non ignoré ; 9 branches locales + 3 distantes |
| `ls CLAUDE.md` | absent |

### A.2 Documents examinés

`agent-exchange/PROJECT-DOCUMENTATION-GOVERNANCE-AUDIT.md` (intégral) ; `AGENTS.md` (intégral, 11 l.) ; `docs/project-reference/README.md` (intégral) ; `docs/MASTER-REFERENCE.md` (§1-§6) ; `docs/IMPLEMENTATION-TRACKING.md` (l. 1-120, 280-369) ; `README.md` (l. 55-144) ; `.cursor/rules/sentinelX.mdc` (intégral) ; `.kiro/skills/impl-tracking.md` (intégral) ; `agent-exchange/SENTINELX-AGENT-ROUTING-ARCHITECTURE.md` (intégral, 522 l.) ; `TOOL-01-L3-IMPLEMENTATION-PLAN.md` (l. 1-80) ; `TOOL-01-L3-IMPLEMENTATION-DECISIONS.md` (début) ; `TOOL-01-L1-OWNER-DECISIONS.md` (l. 1-45) ; `TOOL-01-L1-IMPLEMENTATION-PLAN.md` (l. 1-40) ; inventaire complet des 53 fichiers d'`agent-exchange/`.

### A.3 Limites

1. **Aucune modification, aucun test, aucune opération Git.** Ce document est une proposition ; les commandes de §8.4 sont décrites, non exécutées.
2. **Les 31 fichiers de `tool-01/` n'ont pas tous été lus intégralement** — les conclusions sur leur statut reposent sur l'inventaire complet, les en-têtes, les SHA-256 et les références croisées.
3. **Le statut exact de chaque document `scan-01/`** (qui fait foi parmi les 19) n'a pas été déterminé pièce par pièce : il appartient à l'index (M1), pas à ce plan.
4. **La version du modèle n'est pas exposée** par l'environnement (`FREEBUFF_APP_VERSION=0.0.206` est la seule valeur connue). Aucune valeur n'est avancée sans preuve.
5. **Numéros de ligne** : ceux du 2026-12-03, sur un workspace déjà modifié non commité. Ils dérivent à chaque retouche ; les agents doivent rechercher le texte.
6. **Aucun arbitrage n'a été rendu** : les sept décisions de §11 restent ouvertes, y compris celles dont ce plan recommande une option.
7. **Évolution externe postérieure à la vérification (19 h 07 UTC) :** trois commits ont été ajoutés sur `a4-arena` par un tiers pendant la revue — `f0baff3` (L2 doctor), `db3c25a` (L3 lot 1 : `core/scan_context.py` + `tests/test_scan_context.py`, désormais suivis), `d5837cd` (mise à jour du suivi). L'état Git décrit en §9 et en annexe A est celui observé à la date de vérification (HEAD `095f023`) ; le suivi canonique actuel (`TRACKING:64-80`) formule d'ailleurs TOOL-01 comme « L3 non autorisé/partiel », sans blocage par C26, ce qui confirme la correction de §9.5.

— *Fin du document. Aucune mise en œuvre n'a été commencée.*
