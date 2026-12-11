# ECC-IMPLEMENTATION-CONTRACT-C8.md — Implementation Contract proposé (C8)

**Statut du contrat : `OWNER APPROVED — A1 APPLIED` (2026-12-10).** L'amendement A1 remplace la méthode D5 par image Btrfs par la méthode `D5-G` : contenu identifié par un commit Git, lecture par objets, aucun privilège local. `D5` reste `BLOCKED` tant qu'aucun commit ne contient les 15 composants sous `sxag/core/`. L'approbation du contrat n'ouvre aucun lot, ne fige aucun tuple et n'autorise aucune activation. Les conditions d'ouverture restent celles de §5.2.
**Domaine de gouvernance :** SXAG (SentinelX Agent Governance).
**Statut du plan de référence :** `implementation-plan.md`, révision R8 : `OWNER APPROVED` (D1). Cette approbation porte sur le plan seul. Elle n'approuve ni ce contrat, ni les documents associés, ni l'implémentation. Le fichier du plan porte encore le libellé `PENDING OWNER APPROVAL` : c'est un défaut documentaire connu (M-1, §12), non corrigé ici, car cette mission ne modifie aucun document normatif.
**Statut des décisions antérieures :** Candidate 2 : `OWNER APPROVED`. Cadre R2 : `OWNER ACCEPTED — CONDITIONAL`. R01 : approuvée et testée (`IC-T5`), fermée, non rouverte. Aucune de ces décisions n'est rouverte.
**Statut de l'implémentation ECC :** `NON AUTORISÉE`. **Registry, Renderer, Harness :** non créés, non activés. **Activation d'adapter :** `NON AUTORISÉE`.
**C06 :** `BLOCKED` jusqu'à une validation réelle sur Linux (§7.4). **C09 :** obligatoire, `N/A` interdit. Aucune capacité `FULL` n'est revendiquée.
**Version :** C8. **Date de rédaction :** 2026-12-10 (horloge système ; le plan R8 signale un écart d'horodatage non résolu, Annexe A l. 601–603).
**Remplace :** `ECC-IMPLEMENTATION-CONTRACT-C7.md` version C7, conservé intact pour la traçabilité (SHA-256 d'entrée `49b20ff7e6e712ab1aab57b76409ec9f6e5981306cb1a85ced3d170b53c2b0eb`, 1 130 lignes, 123 751 octets). C8 corrige exclusivement les deux derniers défauts de D5 identifiés par Copilot (§1.12) : (1) source par snapshot réellement immuable à propriété de lecture seule attachée à l'objet au niveau du système de fichiers ou du stockage (rejet d'un simple montage `read-only`), et (2) liaison chemin-descripteur par résolution ancrée au descripteur racine du snapshot (`openat2` avec `RESOLVE_BENEATH`, `RESOLVE_NO_SYMLINKS`, `O_RDONLY` et `O_CLOEXEC` sous Linux, ou alternative équivalente vérifiable), avec clôture de la copie de release (fichiers indépendants sans hard links, octets lus = octets écrits = taille attendue, correspondance SHA-256 source/copie, snapshot final de la copie en lecture seule attachée à l'objet, empreintes définitives et manifeste calculés uniquement depuis ce snapshot final, traçabilité des deux snapshots et de leurs identifiants ; nouvelle clause active `IC-P21`). C7 avait corrigé les trois constats de la contre-revue de C6 (§1.11) ; C6 le dernier blocker D5 de C5 (§1.10) ; C5 deux blockers de C4 (§1.9) ; C4 trois défauts de C3 et un jalonnement résiduel (§1.8) ; C3 deux défauts de C2 (§1.7) ; C2 cinq défauts de C1 (§1.6). C8 ne change ni le périmètre du Core, ni les treize invariants, ni l'ordre général des lots, ni l'arbitrage D3/D4, ni D2, D14, `IC-X3`, ni `IC-P19` (`SUPERSEDED BY IC-P20`).
**Rédacteur :** Gemini 4 Hydrogen (High). Aucune identité de modèle n'est certifiée.
**Nature :** document de contrat proposé. Il ne crée ni code, ni Registry, ni Renderer, ni Harness, ni preuve persistante.

---

## 1. Objet, autorité et lecture

### 1.1 Objet

Ce contrat fixe ce que la future implémentation ECC-SentinelX doit livrer, comment elle est vérifiée, et ce qui l'arrête. Il traduit la révision R8 en obligations vérifiables. Il ne remplace ni le plan R8, ni les références canoniques SentinelX.

### 1.2 Autorité, dans cet ordre

1. Décisions explicites du propriétaire.
2. `AGENTS.md`, `docs/MASTER-REFERENCE.md`, `docs/SENTINELX-AGENT-ROUTING-ARCHITECTURE.md`, `docs/IMPLEMENTATION-TRACKING.md`.
3. `implementation-plan.md` révision R8 — référence normative de ce contrat.
4. `ECC-ADAPTER-CONTRACT.md` §7.1 (profil d'applicabilité R2), `ECC-CORE-ARCHITECTURE.md`, `.kiro/specs/ecc-core-editor-adapters/design.md` §5.5 — sources techniques, statut historique `PROPOSED`.
5. Ce contrat.

En cas de contradiction, l'ordre ci-dessus s'applique. Ce contrat ne peut pas affaiblir R8 ni une règle canonique.

### 1.3 Ce que ce contrat ne fait pas

- Il n'ouvre aucun lot. Il n'autorise aucune écriture de code.
- Il ne rouvre ni Candidate 2, ni R2, ni R01.
- Il ne tranche aucune décision propriétaire (§12).
- Il ne déclare aucune conformité d'adapter, et ne déclare pas OpenCode conforme.

### 1.4 Références R8 réellement utilisées

| Section R8 | Lignes | Contenu repris ici |
|---|---|---|
| §1.1–1.2 | 22–51 | Statuts exacts, prérequis bloquants |
| §2.1–2.3 | 55–96 | Cinq composants, invariants, hiérarchie normative |
| §3.3 | 118–126 | Portée OS, Windows `NOT TESTED` |
| §4 | 128–145 | Recommandation de pilote, bornée |
| §5, §5.1 | 147–199 | Lot 0, treize invariants, confinement D2 |
| §6–§10 | 201–309 | Lots 1 à 5, critères par lot |
| §6, l. 205 | 205 | Formule `core_release_id = core:<version>:<sha256 du manifeste>` (§2.4.5) |
| §11 | 311–390 | Lot 4B, conditions `FULL`, contrôle mécanique |
| §12 | 392–406 | Gate d'activation |
| §13 | 408–423 | Risques SEC-01 à SEC-10 |
| §14 | 425–451 | Décisions D1–D15 |
| §15–§16 | 453–530 | Livraison, rollback |
| §17 | 532–575 | Rôles et revue indépendante |
| Annexe C, C.1, C.1.1, C.1.2 | 617–735 | Applicabilité, contrôles, sémantique des refus |
| C.2, C.2.1 | 737–780 | Contrat `Finding`, verdicts C06 |
| C.2.2 | 782–867 | Isolation C06, preuves, verdicts, limites |
| Annexe D | 869–904 | Format du run result |
| Annexe E.1–E.6 | 906–942 | Interfaces, scénarios de refus, outillage |

### 1.5 Identifiants propres à ce contrat

Les clauses de ce contrat portent des identifiants `IC-<section><n>` : `IC-P` périmètre, `IC-A` adapter, `IC-I` interfaces, `IC-O` ordre, `IC-L` livrables, `IC-T` tests, `IC-S` sécurité, `IC-G` gouvernance, `IC-H` arrêt/reprise, `IC-R` revue, `IC-X` autorisation. Un reviewer cite l'identifiant d'une clause non satisfaite.

**Compte des clauses, présenté séparément :**

| Catégorie | Nombre | Détail |
|---|---|---|
| Clauses historiques identifiées (registre) | 97 | 90 identifiants IC uniques de C1 à C5 (`IC-A1` à `IC-X6`) + `IC-P20` (C6) + `IC-P21` (C8) + `IC-P22` à `IC-P26` (A1) |
| Clauses actives | 94 | Toutes les clauses ci-dessus, excepté `IC-P19`, `IC-P20` et `IC-P21` |
| Clauses remplacées | 3 | `IC-P19` : `SUPERSEDED BY IC-P20` (C6). `IC-P20` : `SUPERSEDED BY IC-P22` (A1). `IC-P21` : `SUPERSEDED BY IC-P23` (A1). Les trois sont conservées dans le registre avec ce statut. Voir §2.4.11 |

Le registre des clauses est la source d'information pour ce compte. `IC-P19` apparaît dans l'historique (C5, C6) et reste conservée avec le statut `SUPERSEDED BY IC-P20` sans aucune obligation active. `IC-P20` et `IC-P21` sont remplacées par A1 ; les cinq clauses `IC-P22` à `IC-P26` sont actives dans C8 révisé par A1.

### 1.6 Provenance de C2 et corrections apportées

C2 est une correction ciblée de C1. C1 reste le fichier d'origine, non modifié. Aucune correction ne touche le périmètre du Core, les treize invariants ni l'ordre général des lots.

| # | Défaut relevé dans C1 | Correction apportée en C2 | Sections et clauses touchées |
|---|---|---|---|
| 1 | D5 sans empreinte : le schéma `{id, kind, source}` ne permettait pas de vérifier l'intégrité d'un composant | Champ obligatoire `sha256` ajouté au schéma D5, preuve de recalcul exigée, contrôle mécanique ajouté | §2.2 (`IC-P4`, `IC-P5`, `IC-P5b`), §6, §7.1, §7.3 (`IC-T14`), §11, §12 |
| 2 | D2 sur-étendu : « toute écriture » dépassait le texte de R8 §5.1 | Quatre catégories d'écriture reprises littéralement ; les opérations hors de ces catégories sont explicitement exclues | §5.1 (`IC-O4`), §8.2 (`IC-S1`, `IC-S3`) |
| 3 | Dépendance circulaire : `IC-X3` exigeait des conditions produites par le lot qu'elles bloquaient | Matrice des préconditions par lot, en quatre colonnes distinctes ; `IC-X3` renvoie à cette matrice | §5.1, §5.2 (`IC-O6` à `IC-O9`), §11 (`IC-X3`) |
| 4 | Jalonnement D3, D4, D5 et D14 incohérent entre §5.1, §7.1, §11 et §12 | Une seule table de jalons, avec responsable, premier jalon, effet bloquant et preuve attendue | §5.1, §5.2, §11, §12 |
| 5 | Statuts imprécis : approbation du plan présentée comme proche d'une approbation du contrat | Statuts exacts séparés, approbation du plan distincte de l'approbation du contrat et de l'implémentation, M-1 déclaré | En-tête, §12.1, Annexe A |

**Portée de la correction.** C2 ne modifie aucune autre clause de C1. Une clause absente de ce tableau est reprise sans changement, y compris son identifiant.

### 1.7 Provenance de C3 et arbitrages propriétaire

C3 est une correction ciblée de C2. C2 reste le fichier d'origine, non modifié. Deux points de C2 sont corrigés. Aucun autre changement n'est introduit.

| # | Défaut relevé dans C2 | Correction apportée en C3 | Sections et clauses touchées |
|---|---|---|---|
| A | D5 exigeait un digest agrégé sans normalisation : deux acteurs pouvaient sérialiser différemment le même contenu et obtenir deux digests | RFC 8785 (JCS) imposée ; structure, unicité, ordre, sérialisation, encodage, empreintes et recalcul indépendant fixés ; digest agrégé déclaré externe | §2.2 (`IC-P5b`), §2.4 (`IC-P8` à `IC-P14`), §7.3, §11, §12.2, §13 |
| B | D3 et D4 étaient présentées comme bloquant l'acceptation du Lot 0, contre l'interprétation progressive retenue par le propriétaire | Arbitrage propriétaire appliqué à tous les tableaux : D3 et D4 ne bloquent ni le Lot 0, ni les Lots 1 à 4A ; D4 bloque le Lot 5 ; D3 bloque le gel du tuple et le Lot 4B | §5.1, §5.2, §6, §7.1, §11, §12.1, §12.2, §13 |

**Portée de la correction.** C3 ne modifie aucune autre clause de C2. Les cinq corrections apportées en C2 restent en vigueur ; §12.3 les vérifie une par une.

**Arbitrage, non décision de l'agent.** L'interprétation progressive de D3 et D4 n'est pas une lecture propre au rédacteur. Elle résulte d'un arbitrage explicite du propriétaire, reçu avant la rédaction de C3. C3 l'applique et ne la réinterprète pas. Aucune pièce écrite distincte de cet arbitrage n'existe dans ce dépôt : sa date reste `NOT VERIFIED` (§13, item 14).

### 1.8 Provenance de C4 et corrections ciblées

C4 est une correction ciblée de C3. C3 reste le fichier d'origine, non modifié. Trois défauts de C3 sont corrigés, et un jalonnement résiduel est aligné. Aucun autre changement n'est introduit.

| # | Défaut relevé dans C3 | Correction apportée en C4 | Sections et clauses touchées |
|---|---|---|---|
| A | `core_release_id` était renvoyé à « une règle fixée par D5 », alors que R8 §6 fixe déjà la formule | Formule R8 restaurée mot pour mot, segments, provenance de `version`, six contrôles de cohérence et recalcul | §2.4.2 (règle 7), §2.4.3, §2.4.4 (étape 6), §2.4.5 (`IC-P15`), §12.2, Annexe C |
| B | D5 exigeait 15 sources résolubles sans méthode d'identité : deux chemins pouvaient désigner le même fichier | Procédure reproductible d'unicité : racine, résolution, confinement, couples `(st_dev, st_ino)`, comparaison des chemins et des `id` | §2.4.1, §2.4.2 (règle 1), §2.4.6 (`IC-P16`), §13 |
| C | Rien n'imposait le rejet des entrées que JCS ne peut pas sérialiser : propriétés dupliquées, chaînes invalides, données hors I-JSON | Rejet avant sérialisation, sans réparation ni normalisation ; liste des cas invalides et verdict `BLOCKED` | §2.4.7 (`IC-P17`), §2.4.2, §13 |
| D | Le jalonnement D3 restait ambigu en §3.2, §7.1 et §13 : une formulation pouvait se lire comme une condition de démarrage du Lot 5 | Formulation d'acceptation explicitement conditionnelle ; le démarrage du Lot 5 n'est bloqué que par D4 | §3.2, §5.1, §5.2, §7.1, §12.2, §13 |

**Portée de la correction.** C4 ne modifie aucune autre clause de C3. Les cinq corrections de C1 reprises en C2, puis les deux corrections de C2 reprises en C3, restent en vigueur ; §12.3 et §12.4 les vérifient une par une.

### 1.9 Provenance de C5 et corrections ciblées

C5 est une correction ciblée de C4. C4 reste le fichier d'origine, non modifié. Deux blockers de la contre-revue de C4 sont corrigés, et une exigence non normative est retirée. Aucun autre changement n'est introduit.

| # | Défaut relevé dans C4 | Correction apportée en C5 | Sections et clauses touchées |
|---|---|---|---|
| A | Le calcul SHA-256 supposait une source stable sans méthode : une écriture concurrente pendant la lecture pouvait produire le digest d'un état mixte | Fenêtre gelée, exclusion des écritures, ouverture sans suivi de lien, descripteur unique, relevés avant/après, contrôle du nombre d'octets et du chemin ; frontière `root` déclarée | §2.4.2 (règles 1 et 5), §2.4.4 (étape 1), §2.4.6 (étape 5), §2.4.8 (`IC-P19`), §13 |
| B | `version` n'était contrainte que par « ASCII imprimable, sans `:` » : une chaîne vide ou des espaces seuls restaient possibles | Quatre conditions de validité explicites, vérifiées avant la construction de `core_release_id` ; formule de R8 inchangée | §2.4.5 (`IC-P18`), §12.5 |
| C | La forme NFC de `source` figurait parmi les conditions bloquantes, alors que R8 ne l'impose pas | Condition bloquante retirée ; recommandation non normative conservée ; règle de hashage des octets exacts inchangée | §2.4.1, §2.4.7 |

**Portée de la correction.** C5 ne modifie aucune autre clause de C4. Les corrections de C4 reprises ici, les corrections de C3, de C2 et de C1 restent en vigueur ; §12.3, §12.4 et §12.5 les vérifient une par une.

### 1.10 Provenance de C6 et correction ciblée D5

C6 est une correction ciblée de C5. C5 reste le fichier d'origine, non modifié. Un blocker de la contre-revue de C5 est corrigé, et le compte des clauses est corrigé. Aucun autre changement n'est introduit.

| # | Défaut relevé dans C5 | Correction apportée en C6 | Sections et clauses touchées |
|---|---|---|---|
| D5 | Le calcul SHA-256 supposait une source stable sans méthode : une écriture concurrente pendant la lecture pouvait produire le digest d'un état mixte | Méthode de référence par copie de release protégée : 10 étapes (§2.4.8), remplacement du simple gel déclaré ; garantie clarifiée (§2.4.9) ; conditions de refus (§2.4.10) ; `IC-P20` | §2.4.2 (règles 1 et 5), §2.4.4 (étape 1), §2.4.6 (étape 5), §2.4.8 (`IC-P20`), §2.4.9, §2.4.10, §13 |
| 89/90 | Le compte des clauses IC uniques était erroné (89 au lieu de 90) | Compte corrigé : 90 identifiants IC uniques | §1.5, §12.3 |

**Portée de la correction.** C6 ne modifie aucune autre clause de C5. Les corrections de C5 reprises ici, les corrections de C4, de C3, de C2 et de C1 restent en vigueur ; §12.3, §12.4, §12.5 et §12.6 les vérifient une par une.

**Méthode de référence.** Le gel déclaré simple (fenêtre gelée déclarée par le mainteneur, exclusion coopérative des écritures) est remplacé par une procédure fondée sur une copie de release protégée. La garantie est celle de la copie, non de l'environnement de travail : le manifeste décrit exactement les octets de la copie protégée. La frontière de confiance des administrateurs privilégiés reste explicitement déclarée (§2.4.8, §2.4.9).

### 1.11 Provenance de C7 et corrections ciblées

C7 est une correction ciblée de C6. C6 reste le fichier d'origine, non modifié. Trois constats de la contre-revue de C6 sont corrigés. Aucun autre changement n'est introduit.

| # | Constat relevé dans C6 | Correction apportée en C7 | Sections et clauses touchées |
|---|---|---|---|
| 1 | D5 : la stabilité des sources reposait sur une copie de release protégée sans source figée en amont ; un gel déclaré ou un verrou coopératif restait implicite | Source réellement figée (snapshot de système de fichiers immuable ou en lecture seule, ou version de source immuable précisément identifiée) ; dix étapes de copie séparées en identité source / identité copie / correspondance ; §2.4.8 révisé | §2.4.2 (règle 5), §2.4.4 (étape 1), §2.4.6 (étape 5), §2.4.8, §2.4.9, §2.4.10, §13 |
| 2 | D3 : `IC-O11`, `IC-D6`, §12.2 et les références contenaient des formulations où D3 pouvait se lire comme condition générale de l'acceptation du Lot 5, au lieu d'une condition éventuelle liée au gel du tuple | Harmonisation : D3 ne bloque pas le démarrage du Lot 5 ; D3 doit être approuvée avant le gel du tuple et le démarrage du Lot 4B ; D3 ne conditionne l'acceptation du Lot 5 que si le gel du tuple est effectivement un critère d'acceptation de ce lot | §3.2, §5.1 (`IC-O11`), §5.2, §7.1, §11, §12.2, `IC-D6` |
| 3 | `IC-P19` : clause remplacée en C6 par `IC-P20`, mais sans statut explicite ni traçabilité dans le registre des clauses | `IC-P19` conservée dans le registre avec le statut `SUPERSEDED BY IC-P20` ; sa date de remplacement (C6), sa clause de remplacement (`IC-P20`) et l'absence d'obligation active supplémentaire sont précisées ; compte des clauses présenté séparément (§1.5) ; §2.4.11 (registre des clauses remplacées) | §1.5, §2.4.11, §12.3 |

**Portée de la correction.** C7 ne modifie aucune autre clause de C6. Les corrections de C6 reprises ici, les corrections de C5, de C4, de C3, de C2 et de C1 restent en vigueur ; §12.3, §12.4, §12.5 et §12.6 les vérifient une par une.

**Arbitrage D3/D4.** L'arbitrage propriétaire reste inchangé. C7 aligne uniquement les formulations existantes sur l'arbitrage : D3 ne bloque jamais le démarrage du Lot 5. La condition éventuelle (gel du tuple comme critère d'acceptation du Lot 5) est explicitement conditionnelle et ne devient jamais une condition générale de démarrage.

### 1.12 Provenance de C8 et corrections ciblées D5

C8 est une correction ciblée de C7. C7 reste le fichier d'origine, non modifié. C8 corrige exclusivement les deux derniers défauts de D5 identifiés par Copilot, et précise en conséquence la procédure de copie de release. Aucun autre changement n'est introduit.

| # | Défaut D5 relevé dans C7 | Correction apportée en C8 | Sections et clauses touchées |
|---|---|---|---|
| 1 | Source figée admettait un simple montage `read-only`, alors que le même contenu peut rester accessible en écriture par une autre voie | Exigence d'un snapshot dont la propriété de lecture seule est attachée à l'objet snapshot au niveau du système de fichiers ou du stockage (exemple Linux : snapshot de sous-volume Btrfs avec propriété `ro` activée) ; contrôles obligatoires d'identité, de propriété réelle `ro`, d'absence de voie ordinaire de modification et des limites des montages alternatifs ; rejet d'une simple option de montage `ro`, de permissions POSIX ou d'un test d'écriture refusé seuls ; `BLOCKED` si aucun mécanisme équivalent n'est disponible | §2.4.2 (règle 5), §2.4.4 (étape 1), §2.4.8, §2.4.9, §2.4.10, `IC-P21`, §13 |
| 2 | Liaison chemin-descripteur non spécifiée contre les courses TOCTOU (`O_NOFOLLOW` sans ancrage ni `openat2`), et finalisation de copie par transfert de propriété/ACL sans snapshot final en lecture seule ni preuve exclusive par octets/tailles/SHA-256 | Résolution Linux depuis un descripteur ancré à la racine du snapshot via `openat2` (`RESOLVE_BENEATH`, `RESOLVE_NO_SYMLINKS`, `O_RDONLY`, `O_CLOEXEC`), interdiction de `realpath()` suivi d'un `open()` indépendant, repli composant par composant par descripteurs de répertoires uniquement si `openat2` est indisponible et garanties équivalentes démontrées, API équivalente par handles sur les autres plateformes sans prétendre à une conformité non testée ; copie en fichiers indépendants sans hard links dans un espace privé de préparation, `octets lus = octets écrits = taille attendue`, `SHA-256(source) = SHA-256(copie)`, snapshot final de la copie avec propriété `ro` attachée à l'objet, empreintes définitives et manifeste calculés uniquement depuis ce snapshot final, traçabilité des deux snapshots et de leurs identifiants | §2.4.2 (règle 5), §2.4.4 (étape 1), §2.4.6 (étape 5), §2.4.8 (`IC-P20`, `IC-P21`), §2.4.9, §2.4.10, §13 |

**Portée de la correction.** C8 ne modifie aucune autre clause de C7. Sont intégralement préservés : l'arbitrage D3/D4 (déjà fermé), `IC-P19` (`SUPERSEDED BY IC-P20`), D2, D14, `IC-X3`, R01 (approuvée et testée, `IC-T5`), C06 (`BLOCKED` jusqu'à validation Linux), C09 (obligatoire, `N/A` interdit), Candidate 2 (`OWNER APPROVED`), R2 (`OWNER ACCEPTED — CONDITIONAL`), R8 (`OWNER APPROVED`), et le statut d'implémentation `NON AUTORISÉE`. Les corrections de C7, C6, C5, C4, C3 et C2 restent en vigueur ; §12.3 à §12.7 les vérifient une par une.

---

## 2. Périmètre exact du Core

### 2.1 Définition opposable

**Le Core est un ensemble fini de documents Markdown canoniques, identifiés, versionnés par release, lus et non réécrits par les consommateurs.** Il porte le contenu, les identifiants et l'identité de release. Il ne porte ni code exécutable, ni configuration d'éditeur, ni règle produit concurrente.

| Inclus dans le Core | Exclu du Core |
|---|---|
| 15 composants documentaires (§2.2) | Les 7 rapports et contre-revues ECC : traces, pas des composants |
| `SENTINELX-COMPLIANCE.md` : unique source de conformité ECC, subordonnée à SentinelX | Toute règle produit nouvelle : `MASTER-REFERENCE.md` reste l'autorité |
| Provenance, licence, notice et inventaire de release | Configuration, hook, plugin, `opencode.json` ou tout format propriétaire |
| `core_release_id` et manifeste de release | Le Registry, la Normalization, les Renderers, le Harness : consommateurs |
| | OpenCode Automations et wrappers portables : couches facultatives hors pipeline |

`IC-P1` : un composant du Core reste lisible par un humain sans outil ECC. Un format qui rend le contenu dépendant d'un outil est hors périmètre.
`IC-P2` : aucune copie du texte normatif ne fait autorité. Une copie dérivée est un artefact de Renderer, référencé et régénérable.
`IC-P3` : un composant absent, dupliqué, ambigu ou de source divergente produit `BLOCKED`. Aucun choix implicite ne le remplace.

### 2.2 Les 15 composants — inventaire

Le compte est fixé par R8 et par `ECC-CORE-ARCHITECTURE.md` §2 : **15 composants** (4 fichiers documentaires racine, 4 agents, 3 skills, 1 rule, 3 templates) et **7 rapports**. L'inventaire observé est daté du 2026-12-08 dans le Store historique `~/sandbox/ECC-SentinelX`. À partir de D5-G, la source opposable des 15 composants est le préfixe `sxag/core/` du dépôt SentinelX, à un commit identifié.

| # | Classe | Identifiant ou nom attendu | Source attendue | Statut de l'identifiant |
|---|---|---|---|---|
| 1 | Document racine | Identifiant `PENDING D5` | `SENTINELX-COMPLIANCE.md` | Nom établi ; identifiant à figer par D5 |
| 2 | Document racine | `PENDING D5` | Licence | `NOT VERIFIED` |
| 3 | Document racine | `PENDING D5` | Notice | `NOT VERIFIED` |
| 4 | Document racine | `PENDING D5` | README | `NOT VERIFIED` |
| 5 | Agent | `PENDING D5` | `code-reviewer` | Nom établi ; identifiant à figer par D5 |
| 6 | Agent | `PENDING D5` | `python-reviewer` | Nom établi |
| 7 | Agent | `PENDING D5` | `security-reviewer` | Nom établi |
| 8 | Agent | `PENDING D5` | `build-error-resolver` | Nom établi |
| 9 | Skill | `PENDING D5` | `verification-loop` | Nom établi |
| 10 | Skill | `PENDING D5` | `security-review` | Nom établi |
| 11 | Skill | `PENDING D5` | `tdd-workflow` | Nom établi |
| 12 | Rule | `PENDING D5` | `python-sentinelx` | Nom établi |
| 13 | Template | `PENDING D5` | Template de plan | `NOT VERIFIED` |
| 14 | Template | `PENDING D5` | Template de revue | `NOT VERIFIED` |
| 15 | Template | `PENDING D5` | Template de vérification/rapport | `NOT VERIFIED` |

`IC-P4` : le tableau ci-dessus n'est **pas** un inventaire figé. Neuf noms sont établis ; six entrées restent `NOT VERIFIED` ; aucun identifiant et aucune empreinte ne sont attribués ici, car D5 produit le schéma `{id, kind, source, sha256}`. Le champ `sha256` est obligatoire : une ligne sans empreinte n'est pas une ligne d'inventaire.
`IC-P5` : D5 doit produire exactement 15 lignes, un identifiant unique par ligne, une source résolvable par ligne, une empreinte `sha256` par ligne, et le classement des 7 rapports hors Core. Un compte de 14 ou 16 lignes, un identifiant dupliqué, une source non résolvable ou une empreinte absente produit `BLOCKED`.
`IC-P5b` : une empreinte écrite ne suffit pas. Chaque ligne porte une preuve d'intégrité vérifiable par un tiers : recalcul indépendant du `sha256` de la source, comparaison au manifeste, digest agrégé calculé sur le manifeste canonique sérialisé selon RFC 8785 (§2.4). Une empreinte consignée sans recalcul n'est jamais une preuve d'intégrité, et l'acteur qui produit l'empreinte ne valide pas seul sa propre référence.
`IC-P6` : tant que D5 n'est pas tranchée, l'inventaire du Store reste `PENDING D5`. Le contrat ne déclare pas l'inventaire complet.

### 2.3 Frontières d'écriture

| Acteur | Peut lire | Peut écrire | Ne peut jamais |
|---|---|---|---|
| Core Store (mainteneur autorisé) | Tout | Contenu, identifiants, manifeste de release, via release et revue | Modifier une release publiée en place |
| Normalization Layer | Snapshot de release | Rien (vue en mémoire) | Persister, cacher ou faire autorité |
| Registry | Références de release | Relations, événements, références de preuves | Recopier contenu, identifiants par composant, digests par composant |
| Adapter Renderer | Store, vue, son manifeste | Ses artefacts de release | Modifier le Store, retirer une règle, simuler un outil |
| Harness | Tout ce qui est nécessaire au run | Ses run results | Accepter un lot, autoriser une activation |
| Gate du Lot 6 | Registry, preuves | `activation_authorization_ref`, événements d'activation | Créer une autorisation |

`IC-P7` : `INV-1` et `INV-2` sont vérifiés par inventaire avant/après, pas par déclaration.

### 2.4 Manifeste D5 — digest reproductible (RFC 8785)

Un digest agrégé n'a de valeur de preuve que si deux acteurs indépendants obtiennent les mêmes octets. La norme retenue est **RFC 8785, JSON Canonicalization Scheme (JCS)**. Un acteur qui applique cette section aux mêmes sources obtient des octets canoniques identiques, octet par octet, donc un digest identique. Aucune locale, aucun ordre de système de fichiers, aucun horodatage et aucun nom d'hôte n'entre dans le calcul.

#### 2.4.1 Structure exacte du manifeste

Le manifeste est un objet JSON unique, au niveau racine, avec exactement deux membres :

| Membre racine | Type | Contenu exigé |
|---|---|---|
| `manifest_version` | chaîne | `"1"`. Toute autre valeur impose une nouvelle définition, jamais une variante de celle-ci |
| `entries` | tableau | Exactement 15 objets d'entrée, un par composant de §2.2. Les 7 rapports restent hors Core |

Un objet d'entrée a exactement quatre membres, tous obligatoires, aucun facultatif :

| Membre | Type | Règle |
|---|---|---|
| `id` | chaîne | Identifiant canonique du composant. Unique dans le manifeste. ASCII imprimable, sans espace en tête ni en queue, comparé octet par octet, jamais replié en casse, jamais collationné |
| `kind` | chaîne | Une valeur d'une liste close de cinq valeurs, une par classe de §2.2. La liste et la correspondance classe → valeur sont fixées par D5. `N/A`, valeur vide et valeur hors liste sont interdits |
| `source` | chaîne | Chemin relatif POSIX depuis `sxag/core/` : pas de chemin absolu, pas de `..`, pas de `\`, pas de `./` en tête, préfixe `sxag/core/` implicite. Aucune normalisation Unicode n'est exigée ni appliquée : la chaîne est comparée octet par octet à une ligne du tree du commit (§2.4.6). Écrire les chemins en NFC reste une recommandation de lisibilité, sans effet bloquant (§2.4.7) |
| `sha256` | chaîne | 64 caractères hexadécimaux minuscules : SHA-256 des octets exacts du fichier source |

Squelette de forme seulement. Aucune valeur réelle, aucun identifiant et aucun `kind` concret n'y figurent ; les 15 lignes restent `PENDING D5` :

```json
{"entries":[{"id":"<id>","kind":"<kind>","sha256":"<64 hex>","source":"<chemin relatif>"}],"manifest_version":"1"}
```

Ce squelette montre la forme produite par le sérialiseur. Il n'est pas un modèle à recopier : les octets empreintés sont toujours ceux que produit §2.4.2, jamais une forme écrite à la main.

#### 2.4.2 Règles de calcul, dans l'ordre

| # | Règle |
|---|---|
| 1 | **Compte et unicité.** Exactement 15 entrées, 15 `id` distincts, 15 `source` présentes dans le tree du commit sous `sxag/core/`, 15 blobs distincts (§2.4.6). Une entrée de moins, de plus, un `id` dupliqué, un `kind` hors liste, une `source` absente du tree ou un alias de chemin → `BLOCKED` |
| 2 | **Ordre déterministe.** Entrées triées par `id` croissant, comparaison de points de code Unicode, ce qui équivaut à comparer les octets UTF-8. Comparaison d'octets simple, jamais de collation. Interdits : `locale.strxfrm`, tri shell hors `LC_ALL=C`, tri par nom de fichier, tri par ordre de lecture du disque. Deux `id` égaux ne peuvent pas être ordonnés → `BLOCKED` |
| 3 | **Sérialisation.** RFC 8785 appliquée à l'objet entier : aucun espace insignifiant, aucun saut de ligne, aucune indentation ; noms de membres triés selon JCS ; échappement de chaînes minimal selon JCS. La version 1 ne contient aucune valeur numérique, ce qui écarte la règle de formatage des nombres de JCS du chemin de calcul |
| 4 | **Encodage.** UTF-8 sans BOM, sans saut de ligne final, sans conversion de fin de ligne. Le digest couvre exactement ces octets : un `\n` ajouté par un éditeur ou un outil d'écriture change le digest |
| 5 | **`sha256` individuel.** Calculé sur les octets exacts de l'objet Git `blob` désigné par `<commit>:sxag/core/<source>`, obtenus par `git cat-file blob` ou `git cat-file --batch` uniquement. Aucune normalisation de fin de ligne, aucun retrait de BOM, aucune normalisation Unicode, aucun nettoyage d'espaces : un BOM et un saut de ligne final font partie des octets empreintés. Le working tree, une extraction, une archive et une copie locale ne sont jamais lus. Une modification d'un octet sous `sxag/core/` produit un autre blob, donc une autre identité de release |
| 6 | **Digest agrégé.** `manifest_digest` = SHA-256 des octets canoniques produits par les règles 3 et 4, écrit en 64 caractères hexadécimaux minuscules |
| 7 | **Identité de release.** `core_release_id` suit exactement la formule de R8 §6 : `core:<version>:<sha256 du manifeste>`. Le troisième segment est le `manifest_digest` de la règle 6. La `version` est fixée dans le descripteur de release, hors manifeste. Détail et contrôles : §2.4.5. Deux exécutions sur les mêmes sources et la même version produisent le même `core_release_id` |

#### 2.4.3 Digest externe, sans référence circulaire

`manifest_digest` n'est jamais un membre du manifeste. `core_release_id` non plus, même s'il dérive du digest. Le manifeste ne contient donc aucun champ qui dépende de son propre digest : sa sérialisation est une entrée pure. Le digest et `core_release_id` sont consignés à l'extérieur du manifeste, dans le descripteur de release et dans les artefacts qui le citent.

Le descripteur de release porte donc trois valeurs liées : `version`, `manifest_digest` et `core_release_id`. Elles doivent concorder (§2.4.5).

Conséquence vérifiable : recalculer le digest ne modifie jamais le manifeste. Un manifeste qui porte un membre `manifest_digest`, `core_release_id`, `generated_at`, `host` ou tout autre membre hors `manifest_version` et `entries` n'est pas un manifeste version 1. Il produit `BLOCKED`, jamais un digest « presque égal ».

#### 2.4.4 Recalcul indépendant et comparaison

Un tiers recalcule dans cet ordre. Chaque étape conclut par une comparaison, pas par une lecture :

| # | Étape | Échec |
|---|---|---|
| 1 | Recalculer chaque `sha256` sur les octets de l'objet `blob` désigné par `<commit>:sxag/core/<source>`, et comparer à `entry.sha256` | Commit non résoluble, chemin absent du tree, mode autre que `100644`, lien symbolique, submodule, blob manquant ou empreinte divergente → `BLOCKED` |
| 2 | Re-sérialiser les entrées reçues selon §2.4.2, puis comparer le résultat aux octets du manifeste reçu, octet par octet | Octets différents, même si le JSON est logiquement égal → `BLOCKED` |
| 3 | Recalculer `manifest_digest` sur les octets canoniques et comparer à la valeur publiée dans le descripteur de release | Écart → `BLOCKED` |
| 4 | Vérifier le compte, l'unicité des `id`, la résolubilité et l'identité des chemins (§2.4.6), et l'exclusion des 7 rapports | Écart ou alias → `BLOCKED` |
| 5 | Établir que le second calcul vient d'un outil ou d'une personne distincte du producteur | Recalcul par le seul producteur, avec le même code → `NOT TESTED` pour ce point, jamais `PASS` |
| 6 | Reconstruire `core_release_id` selon §2.4.5 à partir de la `version` et du `manifest_digest` publiés, puis comparer à la valeur publiée | Écart → `BLOCKED` |

`IC-P8` : le manifeste D5 suit exactement §2.4.1 et §2.4.2. Un membre supplémentaire, un membre manquant, un type différent ou une valeur hors liste produit `BLOCKED`. Aucun identifiant, aucune source et aucune empreinte ne sont inventés par ce contrat : les 15 lignes de §2.2 restent `PENDING D5`.
`IC-P9` : l'ordre des entrées est fixé par `id`, par comparaison d'octets. Un tri dépendant de la locale, de l'ordre du système de fichiers ou du nom de fichier est un défaut de reproductibilité et produit `BLOCKED`.
`IC-P10` : la sérialisation est celle de RFC 8785, en UTF-8 sans BOM, sans fin de ligne ajoutée. Une forme indentée, réordonnée ou réécrite à la main est une copie d'affichage ; elle n'est jamais empreintée.
`IC-P11` : chaque `sha256` d'entrée porte sur les octets exacts de la source, sans normalisation de fin de ligne, sans retrait de BOM, sans normalisation Unicode et sans nettoyage d'espaces.
`IC-P12` : `manifest_digest` est le SHA-256 des octets canoniques du manifeste. Il reste extérieur au manifeste, et `core_release_id` aussi. Aucun champ du manifeste ne dépend de son propre digest : un tel champ rendrait le calcul circulaire et non reproductible.
`IC-P13` : la preuve de reproductibilité exige un second calcul, par un outil ou une personne distincte du producteur, avec comparaison octet par octet. Le Lot 1 publie en plus un vecteur de référence (un manifeste d'essai, ses octets canoniques attendus et son digest attendu) pour qu'un tiers vérifie son implémentation avant l'inventaire réel.
`IC-P14` : toute divergence dans l'une des comparaisons de §2.4.4 produit `BLOCKED`. Aucun écart toléré, aucun digest dit « équivalent » et aucune comparaison sémantique de JSON ne remplacent l'égalité d'octets.

#### 2.4.5 Identité de release — `core_release_id`

La formule n'est pas à choisir : R8 §6 (l. 205) la fixe. C8 la reprend mot pour mot. Elle n'est déléguée à aucune décision ouverte.

```text
core_release_id = core:<version>:<sha256 du manifeste>
```

| Segment | Valeur exigée | Provenance |
|---|---|---|
| `core` | Littéral fixe, quatre caractères ASCII minuscules | R8 §6 l. 205 |
| `<version>` | Version de release du Core, fixée par le mainteneur du Store dans le descripteur de release. Aucune valeur et aucune convention de version ne sont fixées ici ; la valeur doit seulement satisfaire les quatre conditions de validité ci-dessous | Descripteur de release |
| `<sha256 du manifeste>` | `manifest_digest` de §2.4.2 règle 6 : 64 caractères hexadécimaux minuscules | Octets canoniques du manifeste |

`manifest_digest` et `core_release_id` restent hors du manifeste (§2.4.3). Le descripteur de release porte trois valeurs liées, et elles doivent concorder :

| # | Contrôle de cohérence | Échec |
|---|---|---|
| 1 | `core_release_id` se découpe en exactement trois segments séparés par `:` | Nombre de segments différent → `BLOCKED` |
| 2 | Le premier segment vaut exactement `core` | Autre valeur → `BLOCKED` |
| 3 | Le troisième segment est identique, octet par octet, au `manifest_digest` publié | Écart → `BLOCKED` |
| 4 | Le deuxième segment est identique, octet par octet, à la `version` publiée dans le même descripteur | Écart → `BLOCKED` |
| 5 | `version` satisfait les quatre conditions de validité ci-dessous | Version invalide → `BLOCKED` ; le découpage serait ambigu |
| 6 | Reconstruire `core`, `:`, `version`, `:`, `manifest_digest`, puis comparer au `core_release_id` publié | Écart → `BLOCKED` |
| 7 | `commit` est présent dans le descripteur, se résout en un commit du dépôt désigné, et son tree contient les 15 `source` | `commit` absent, non résoluble, ou tree incomplet → `BLOCKED` |

**Validité de `version`.** La formule ne fixe aucune convention de version : le mainteneur du Store choisit la valeur. Quatre conditions, toutes obligatoires, rendent cette valeur utilisable dans la formule :

| # | Condition sur `version` | Échec |
|---|---|---|
| 1 | Non vide : longueur supérieure à zéro | Chaîne vide → `BLOCKED` |
| 2 | Non composée uniquement d'espaces | Un ou plusieurs espaces et aucun autre caractère → `BLOCKED` |
| 3 | ASCII imprimable : chaque caractère entre U+0020 et U+007E | Caractère hors plage → `BLOCKED` |
| 4 | Aucun caractère `:` | `:` présent → `BLOCKED` |

Ces conditions portent sur la validité, pas sur la convention : `v1`, `2026.12` et `r8-final` restent des choix du mainteneur. Une `version` invalide est rejetée avant la construction de `core_release_id` : aucun identifiant n'est formé, aucun n'est corrigé, et le résultat est `BLOCKED`.

Règle de stabilité : une `version` déjà publiée ne se réutilise pas avec un `manifest_digest` différent. Ce cas place deux contenus différents sous un même nom de version et produit `BLOCKED`. Deux exécutions sur les mêmes sources et la même version produisent le même `core_release_id`, sans exception.

`commit` n'entre pas dans la formule `core_release_id` : deux commits qui ne changent aucun octet sous `sxag/core/` partagent le même identifiant, et le descripteur consigne lequel a servi. Une `version` déjà publiée ne se réutilise jamais avec un `manifest_digest` différent.

`IC-P15` : `core_release_id` suit la formule de R8 §6, `core:<version>:<sha256 du manifeste>`, où le troisième segment est le `manifest_digest` de §2.4.2. La formule n'est ni une décision ouverte, ni une convention propre à ce contrat. Un identifiant qui ne se reconstruit pas à partir de la `version` et du `manifest_digest` publiés produit `BLOCKED` ; aucun identifiant « équivalent » n'est accepté.
`IC-P18` : `version` est non vide, non composée uniquement d'espaces, en ASCII imprimable (U+0020 à U+007E) et sans `:`. Une version qui ne satisfait pas ces quatre conditions produit `BLOCKED` avant toute construction de `core_release_id`. Ce contrat ne fixe aucune convention de version supplémentaire.

#### 2.4.6 Unicité et identité des chemins sources

`IC-P5` exige 15 sources résolubles. Cette exigence ne suffit pas : deux chemins peuvent désigner le même contenu, un lien peut contourner un comptage. L'identité se vérifie donc dans le tree du commit, pas dans une chaîne écrite ni dans un inode local.

| # | Étape de vérification, dans cet ordre | Échec |
|---|---|---|
| 1 | Identifier le dépôt : `git rev-parse --show-toplevel` et URL du remote `origin`, consignées dans le descripteur. Le préfixe décrit est `sxag/core` | Dépôt différent de celui du descripteur → `BLOCKED` |
| 2 | Rejeter une `source` qui n'est pas un chemin relatif POSIX, ou qui contient `..`, une barre oblique inverse ou `./`, ou qui commence par `/` | Forme interdite → `BLOCKED` |
| 3 | Exiger que `sxag/core/<source>` soit une ligne du tree de `<commit>`, correspondance octet par octet, casse comprise | `source` absente du tree → `BLOCKED` |
| 4 | Vérifier que chaque ligne correspondante est un `blob` en mode `100644`, et qu'aucun mode `120000`, `160000` ni `100755` n'existe sous `sxag/core` | Mode non conforme, lien ou submodule → `BLOCKED` |
| 5 | Comparer les 15 `oid` de blob deux à deux ; deux entrées de contenu identique partagent le même `oid` et sont refusées | Deux `oid` égaux → `BLOCKED` |
| 6 | Comparer les 15 `source` deux à deux, octet par octet, casse comprise | Égalité, ou égalité après repli de casse → `BLOCKED` |
| 7 | Comparer les 15 `id` deux à deux, octet par octet, sans repli de casse | `id` dupliqué → `BLOCKED` |

Le relevé — commit, 15 chemins, 15 `oid`, 15 couples `{source, sha256}` — est conservé avec le descripteur de release, hors manifeste. Un relevé absent, partiel ou non reproductible produit `BLOCKED`.

Deux `id` distincts sur le même contenu ne sont jamais acceptés, même avec des `kind` différents : un composant compte une fois.

`IC-P16` : 15 `id` distincts, 15 `source` distinctes et présentes sous `sxag/core/` dans le tree du commit, et 15 blobs distincts. Un doublon d'`id`, un alias de chemin, une source hors préfixe, un mode non conforme ou une preuve d'unicité incomplète produisent `BLOCKED`. Aucun identifiant et aucune source ne sont inventés par ce contrat.

`IC-P24` : l'unicité et l'identité des composants sont établies dans les objets du commit, sans inode, sans `st_dev`, sans point de montage et sans chemin absolu. Un contrôle qui dépend de l'état local d'une machine n'est pas une preuve reproductible et produit `BLOCKED`.

#### 2.4.7 Entrées invalides — rejet avant sérialisation

RFC 8785 suppose une entrée JSON valide. Un document qui contient une propriété dupliquée, une chaîne Unicode invalide ou une donnée hors I-JSON (RFC 7493) n'a pas d'octets canoniques définis. Le traitement rejette donc l'entrée **avant toute sérialisation**. Il ne la répare pas, ne la normalise pas et ne la complète pas.

| Entrée invalide | Détection exigée | Résultat |
|---|---|---|
| Propriété JSON dupliquée dans un même objet : `id` écrit deux fois, `entries` écrit deux fois, membre racine répété | Lecture qui conserve les doublons, ou comptage des occurrences par objet avant acceptation. Garder la première ou la dernière valeur est interdit | `BLOCKED` |
| Chaîne Unicode invalide : octets non UTF-8, séquence UTF-8 mal formée, surrogate isolé (`\ud800` à `\udfff` hors paire) | Décodage UTF-8 strict ; échappement `\u` de substitution refusé | `BLOCKED` |
| Donnée incompatible avec I-JSON : `NaN`, `Infinity`, nombre hors plage du double IEEE-754, type hors chaîne, tableau et objet | Validation du document entier avant sérialisation | `BLOCKED` |
| BOM en tête, saut de ligne final ajouté, encodage autre que UTF-8 | Lecture en mode strict, contrôle des premiers et derniers octets | `BLOCKED` |
| Membre manquant ou supplémentaire, type différent, valeur hors liste (§2.4.1) | Validation de schéma | `BLOCKED` |

Règles de traitement, sans exception :

- aucune réparation : pas de suppression d'un doublon, pas de remplacement d'une chaîne invalide par `U+FFFD`, pas de complétion d'un membre manquant ;
- aucune normalisation Unicode : le hashage porte sur les octets exacts de la source (§2.4.2 règle 5) et aucune conversion NFC, NFD ou autre n'est appliquée à une valeur reçue. Une `source` écrite en NFC et la même `source` écrite en NFD sont deux chaînes différentes, comparées octet par octet (§2.4.6 étape 6) ; aucune des deux n'est rejetée pour ce seul motif ;
- aucune réécriture des règles de sérialisation de §2.4.2 : ordre, échappement minimal, absence d'espace insignifiant et encodage UTF-8 sans BOM restent inchangés ;
- une entrée rejetée ne donne jamais un digest « du document réparé ». Le résultat est `BLOCKED`, jamais un manifeste accepté ou un digest considéré valide.

`IC-P17` : une entrée qui contient une propriété dupliquée, une chaîne Unicode invalide, un surrogate isolé ou une donnée incompatible avec I-JSON est rejetée avant sérialisation. Le résultat est `BLOCKED`. Aucune réparation, aucune normalisation Unicode et aucune substitution de caractère ne sont admises ; aucun digest n'est calculé sur une entrée invalide.

**NFC : recommandation non normative.** R8 ne fixe pas la forme NFC comme condition. Ce contrat ne l'exige donc pas et ne la place pas parmi les cas `BLOCKED`. Écrire les chemins en NFC reste une recommandation de lisibilité, sans effet sur l'acceptation, sur la comparaison d'octets ou sur le digest. Un chemin en NFD est accepté s'il satisfait les autres règles ; il ne suit pas la recommandation, ce qui n'est pas un défaut bloquant.

#### 2.4.8 Stabilité des sources — contenu identifié par un commit Git

Un digest calculé sur des octets qu'un acteur peut changer sans changer l'identité de la source ne prouve rien. `D5-G` remplace le snapshot de système de fichiers par l'objet Git.

**1. Source : le commit.** `C` est l'identifiant complet produit par `git rev-parse --verify "<ref>^{commit}"`, dans le format d'objet natif du dépôt (`git rev-parse --show-object-format`). Aucune longueur de hash n'est codée en dur. `C` est consigné dans le descripteur de release.

**2. Périmètre décrit.** `sxag/core` uniquement. Le manifeste, le descripteur, `sxag/evidence/` et les sept rapports sont hors de ce préfixe. Aucun champ du manifeste ne décrit son propre fichier.

**3. Lecture.** Les octets d'un composant sont obtenus par `git cat-file blob "<C>:sxag/core/<source>"`, ou par `git cat-file --batch` pour une passe unique. Sont interdits comme source de calcul : le working tree, `git checkout`, une extraction, `git archive`, une copie locale, `cp`, et tout `git show` dont la sortie est filtrée ou transformée.

**4. Aucune transformation.** Ni filtre `clean`/`smudge`, ni `ident`, ni `working-tree-encoding`, ni conversion de fin de ligne, ni normalisation Unicode. Les octets du blob sont l'autorité. Le fichier `.gitattributes` porte `sxag/core/** -text` et aucune règle `filter`, `ident` ou `working-tree-encoding` sous ce préfixe.

**5. Contrôles du tree**, exécutés sur `C` :
1. `sxag/core` existe dans le tree.
2. `git ls-tree -r "$C" -- sxag/core` rend exactement 15 lignes, toutes en mode `100644 blob`.
3. Aucun mode `120000`, `160000` ni `100755` sous `sxag/core`.
4. `.gitmodules`, s'il existe, ne couvre aucun chemin sous `sxag/`.
5. Chaque `source` correspond à exactement une ligne du tree, octet par octet, casse comprise.
6. Les 15 `oid` de blob sont distincts.
7. Les 15 `id` sont distincts.

**6. Intégrité.** `entry.sha256` est le SHA-256 des octets du blob. Le calcul ne demande aucun privilège, aucun montage et aucun service, et se refait sur toute machine disposant d'un clone complet.

**7. Indisponibilité.** Si le commit n'existe pas, si le dépôt est un clone partiel sans les objets requis, ou si `git` est absent, le résultat est `BLOCKED`. Aucune extraction locale ne remplace les objets du commit.

`IC-P22` : chaque `sha256` et chaque `manifest_digest` de §2.4 sont calculés uniquement depuis les objets du commit `C` désigné dans le descripteur de release. Le working tree, une extraction, une archive ou une copie locale ne sont jamais une source de calcul. Un commit non résoluble, un objet manquant, un clone partiel ou une lecture hors objets produit `BLOCKED`.

`IC-P23` : les 15 composants sont des `blob` réguliers en mode `100644` sous `sxag/core/` dans le tree de `C`. Un lien symbolique (`120000`), un submodule (`160000`), un mode exécutable (`100755`), un `.gitmodules` couvrant le préfixe ou un fichier hors préfixe produit `BLOCKED`.

#### 2.4.9 Nature de la garantie

Le manifeste décrit exactement les octets stockés dans les objets du commit `C`. Git adresse le contenu par son hash : changer un octet sous `sxag/core/` produit un autre blob, donc un autre tree, donc un autre commit, donc un autre `manifest_digest` et un autre `core_release_id`. Une modification du contenu produit toujours une nouvelle identité de release ; une release ne conserve jamais son identité après modification d'un composant.

**Aucune immuabilité physique n'est revendiquée.** Un acteur qui peut réécrire l'historique du dépôt peut produire un commit différent. La protection est la détection : `C` est consigné hors du manifeste, dans le descripteur, la preuve datée et la future entrée de Registry, et un historique réécrit ne reproduit pas `C`. Cette limite est déclarée, jamais niée.

La frontière de confiance administrateur — accès en écriture au dépôt distant ou à l'hébergeur — reste explicitement déclarée. Aucun mécanisme ordinaire ne la couvre. Toute précondition impossible à vérifier produit `BLOCKED`.

`IC-P26` : ce contrat ne revendique aucune immuabilité physique du contenu. Une réécriture d'historique est détectable par comparaison de l'identifiant de commit consigné, jamais empêchée par le dépôt. Une affirmation d'immuabilité, ou une preuve présentée comme une garantie d'empêchement, produit `BLOCKED` en revue.

#### 2.4.10 Conditions de refus

Le résultat est `BLOCKED` si l'un de ces cas se produit :

1. `C` est absent, non résoluble, ambigu, ou ne désigne pas un commit.
2. Le dépôt courant n'est pas le dépôt attendu : racine ou URL de remote différente de celle du descripteur.
3. Un octet est lu hors des objets du commit : working tree, extraction, `git archive`, copie locale, sortie filtrée.
4. `sxag/core` est absent du tree de `C`.
5. Le nombre de blobs sous `sxag/core` n'est pas exactement 15.
6. Un mode n'est pas `100644`, ou un lien symbolique, un submodule, un mode `100755` ou un `.gitmodules` couvrant le préfixe est présent.
7. Une `source` ne correspond à aucune ligne du tree, ou correspond avec une casse différente.
8. Deux entrées partagent le même blob, le même `id` ou le même chemin.
9. Un `sha256` recalculé diffère des octets du blob, ou le blob est illisible.
10. Une règle `.gitattributes` applique `filter`, `ident` ou `working-tree-encoding` sous `sxag/core/**`, ou `text` n'y est pas désactivé.
11. Le manifeste n'est pas canonique au sens de §2.4.7 : ordre, sérialisation, encodage, membre supplémentaire, digest interne.
12. Le descripteur est incohérent : `core_release_id` non reconstruit, `version` invalide ou réutilisée avec un autre `manifest_digest`, `commit` absent.
13. Une précondition est impossible à vérifier : `git` absent, objet manquant, clone partiel, dépôt distant inaccessible.
14. Un acteur présente le commit comme une garantie d'empêchement d'écriture, ou présente une copie locale comme preuve d'intégrité.

Un verrou coopératif, un horodatage, un nom de branche, un tag seul, une copie locale, une somme de contrôle consignée sans recalcul et une égalité de hash Git présentée comme un SHA-256 ne suffisent jamais.

#### 2.4.11 Registre des clauses remplacées

| Identifiant | Statut | Exigence historique | Date ou révision de remplacement | Clause de remplacement | Obligation active supplémentaire |
|---|---|---|---|---|---|
| `IC-P19` | `SUPERSEDED BY IC-P20` | Stabilité des sources par fenêtre gelée déclarée, exclusion coopérative des écritures, une seule ouverture par source sans suivi de lien, deux relevés de caractéristiques comparés sur le même descripteur | C6 (2026-12-10) | `IC-P20`, puis `IC-P22` (A1) | Aucune : conservée pour la traçabilité |
| `IC-P20` | `SUPERSEDED BY IC-P22` (A1) | Copie de release en fichiers indépendants, second snapshot en lecture seule, calcul depuis ce snapshot | A1 (2026-12-10) | `IC-P22` (§2.4.8) | Aucune : l'exigence de lecture seule au niveau du système de fichiers est retirée par décision propriétaire A1-2 |
| `IC-P21` | `SUPERSEDED BY IC-P23` (A1) | Snapshot `ro` attaché à l'objet, résolution `openat2` ancrée | A1 (2026-12-10) | `IC-P23` (§2.4.8) | Aucune : la résolution par tree Git remplace la résolution par descripteurs |
| `IC-P22` | **ACTIVE** | — | — | — | Contenu identifié par un commit ; lecture uniquement par objets Git |
| `IC-P23` | **ACTIVE** | — | — | — | 15 blobs réguliers `100644` sous `sxag/core`, aucun lien, aucun submodule |
| `IC-P24` | **ACTIVE** | — | — | — | Unicité sans inode : `id`, chemins et blobs distincts |
| `IC-P25` | **ACTIVE** | — | — | — | Le descripteur lie `version`, `manifest_digest`, `core_release_id` et `commit` |
| `IC-P26` | **ACTIVE** | — | — | — | Aucune immuabilité physique revendiquée ; réécriture d'historique détectable, non empêchée |

`IC-P19` est conservée dans le registre des clauses avec le statut `SUPERSEDED BY IC-P20`. Elle ne porte plus aucune obligation active. `IC-P20` et `IC-P21` sont conservées pour la traçabilité : l'amendement A1 les remplace par `IC-P22` et `IC-P23`, après approbation propriétaire des huit écarts A1-1 à A1-8 (2026-12-10). Les cinq clauses `IC-P22` à `IC-P26` sont actives.

`IC-P25` : le descripteur de release lie `version`, `manifest_digest`, `core_release_id` et `commit`. Un descripteur qui ne se reconstruit pas à partir de ces quatre valeurs, ou qui omet `commit`, produit `BLOCKED`.



---

## 3. Périmètre et choix du premier adapter pilote

### 3.1 État exact

**Aucun adapter pilote n'est choisi par ce contrat.** Le choix est la décision D4, et l'OS pilote est la décision D3. Les deux sont `OPEN` (§12). Ni l'une ni l'autre ne bloque les Lots 1 à 4A : par arbitrage propriétaire, D4 conditionne le Lot 5 et D3 le gel du tuple puis le Lot 4B (§12.2).

| Élément | Statut correct |
|---|---|
| Premier tuple proposé | Linux x86-64 — **proposition**, non décision |
| Premier adapter proposé | OpenCode — **`RECOMMENDED PILOT CANDIDATE`, `NOT TESTED / NONE`** |
| Conformité fonctionnelle d'OpenCode | `NOT TESTED`. Aucune preuve de chargement d'un composant ECC |
| Preuve existante sur OpenCode | `DOCUMENTARY` : audit statique Phase 1, sur un clone distinct ; `SX-FACTS` démontre une exécution shell, pas un Renderer ECC |
| Syntaxe `opencode.json` v2.4.5 | `NOT VERIFIED` ; le défaut A.2 de la contre-revue Automations n'est pas corrigé |
| Périmètre produit | Windows **et** Linux. Windows reste `NOT TESTED` |

`IC-A1` : un adapter est créé seulement pour un **runtime réellement distinct et démontré**. Une marque, un modèle, une interface IDE ou un orchestrateur ne suffit pas.
`IC-A2` : le contrat ne déclare OpenCode fonctionnellement conforme à aucun moment. Toute phrase d'un futur livrable qui le présenterait comme conforme avant un run 4B sur le tuple exact est un `FAIL` de gouvernance.
`IC-A3` : une preuve Linux ne qualifie jamais Windows. Un run Windows absent reste `NOT TESTED`.
`IC-A4` : un seul adapter est créé à la fois. Le Lot 4A et le Lot 5 ne démarrent pas en parallèle.
`IC-A5` : l'adapter ne dépend pas d'OpenCode Automations. Leur arrêt ne rend pas le Core inutilisable.
`IC-A6` : aucune compensation de permission n'est approuvée d'avance. Une compensation réduisant une garantie plafonne le statut à `PARTIAL`.

### 3.2 Conditions pour nommer le pilote

Le pilote ne peut être nommé que si les cinq faits suivants sont établis et datés :

1. runtime distinct prouvé, avec mécanisme de chargement identifié ;
2. tuple figé : OS/version, architecture, runtime/version, interface ;
3. mécanisme de chargement unique décrit, sans double chargement ;
4. inventaire des outils, permissions et restrictions observables du runtime ;
5. décision propriétaire D3 et D4 datée, limitée au tuple.

Un fait manquant laisse le pilote `NOT TESTED`. Effet exact : sans D4, le Lot 5 ne démarre pas ; sans D3, le tuple ne se gèle pas, donc le Lot 4B ne démarre pas. D3 ne bloque jamais le démarrage du Lot 5. D3 conditionne l'acceptation du Lot 5 uniquement si le gel du tuple est effectivement retenu comme critère d'acceptation de ce lot. D3 doit être approuvée avant le gel du tuple et le démarrage du Lot 4B.

---

## 4. Responsabilités et interfaces entre composants

### 4.1 Responsabilités

| # | Composant | Responsabilité | Entrées | Sorties | Ne peut pas |
|---|---|---|---|---|---|
| 1 | Core Component Store | Source normative unique, identifiants, provenance, release identity | Sources Markdown autorisées | Snapshot de release, manifeste trié, `core_release_id` | Être modifié par un consommateur ; dupliquer un contenu |
| 2 | Normalization Layer | Vue déterministe, éphémère, sans état | Snapshot de release | Vue en mémoire `{id, kind, source, source_digest, core_release_id}` | Persister, inventer une métadonnée, faire autorité |
| 3 | Version & Compatibility Registry | Relations déclaratives : releases, compatibilité, événements, autorisations, références de preuves | Core release, adapter release, run result, événement de propagation | État de tuple, adapters affectés, historique append-only | Pousser une règle, déclencher une action, exiger un daemon |
| 4 | Adapter Renderers | Mapping Core → mécanismes d'un runtime distinct | Store, vue, son manifeste | Rendu dérivé, manifeste, `adapter_release_id` | Modifier le Store, affaiblir une règle, simuler un outil, s'auto-invoquer |
| 5 | Conformance Harness | 12 contrôles C01–C12 et 6 refus R01–R06, exécutés et prouvés | Rendu, manifeste, tuple, fixtures | Run result, `evidence_ref`, verdict technique | Accepter un lot, autoriser une activation, promouvoir `FULL` seul |

`IC-I1` : le Registry est passif. Aucune interface n'exige de service permanent, de daemon ou de base relationnelle.
`IC-I2` : toute divergence d'identifiant ou de digest produit `BLOCKED` visible. Aucune préférence implicite, aucun « dernier fichier ».

### 4.2 Interfaces

| ID | Interface | Précondition | Postcondition | Échec |
|---|---|---|---|---|
| I-1 | Store → Normalization | Snapshot complet, digest agrégé concordant | Vue cohérente, `blocked: false` | Divergence → `BLOCKED` |
| I-2 | Normalization → Registry / Renderer | Vue calculée depuis la release courante | Vue consommable, aucun fichier créé | Vue absente ou divergente → refus de rendu |
| I-3 | Registry → Renderer / Gate | Entrée de compatibilité du tuple | État `COMPATIBLE`/`PENDING`/`STALE`/`BLOCKED` | Référence inconnue ou ambiguë → `BLOCKED` |
| I-4 | Renderer → Runtime | Release résolue, manifeste valide | Rendu portant `core_release_id`, `adapter_release_id`, digests par composant, capacités, limitations, chargement unique | Release absente, `STALE` ou `BLOCKED` → refus |
| I-5 | Harness → Registry | Run autorisé, tuple complet, preuves conservées | Run result enregistré par référence | Preuve manquante ou tuple incomplet → `BLOCKED` |
| I-6 | Gate → Registry | Preuves fonctionnelles, revue indépendante, autorisation propriétaire du tuple | Événement `activation_authorized` | Un élément manquant → refus fail-closed |

`IC-I3` : aucun champ absent n'est inventé. Une version non observée s'écrit `NOT VERIFIED`. Une métadonnée non établie est omise.

### 4.3 Les treize invariants

Repris un par un, avec le même identifiant que R8 §2.2. Aucun renvoi groupé.

| ID | Invariant |
|---|---|
| INV-1 | Le Store est la seule source normative. Aucun Renderer, Registry ou outil ne modifie son contenu. |
| INV-2 | Tout composant est référencé par son ID canonique, jamais copié comme autorité concurrente. |
| INV-3 | La Normalization Layer ne persiste aucune donnée. Elle recalcule depuis le snapshot courant. |
| INV-4 | Le Registry est passif et déclaratif. Il ne pousse pas de règles, ne déclenche pas d'action, n'exige aucun daemon. |
| INV-5 | Une capacité `UNSUPPORTED` produit un refus explicite. Jamais de fallback silencieux. |
| INV-6 | Aucune règle SentinelX n'est affaiblie pour la compatibilité d'un Renderer. |
| INV-7 | Toute propagation normative rend les adapters concernés `PENDING`/`STALE` jusqu'à revue et preuve. |
| INV-8 | C09 est obligatoire. `N/A` est interdit tant qu'aucun critère objectif approuvé n'est établi. |
| INV-9 | Aucune activation sans gate fail-closed, revue indépendante et autorisation propriétaire limitée au tuple. |
| INV-10 | Périmètre produit : Windows et Linux. Une preuve Linux ne vaut pas preuve Windows ; Windows non testé reste `NOT TESTED`. |
| INV-11 | Deux autorisations distinctes : `test_authorization_ref` permet seulement des tests non activants sur le tuple pilote ; `activation_authorization_ref` n'existe qu'après 4B, Harness complet, revue et décision propriétaire, puis gate du Lot 6. L'une ne vaut jamais l'autre. |
| INV-12 | Le rollback restaure l'état du runtime. Il ne supprime ni le Registry, ni un événement, ni une preuve. Un rollback incomplet est `PARTIAL`, jamais `SUCCESS`. |
| INV-13 | Aucune écriture d'implémentation, de Registry, de manifest ou de preuve persistante ne commence avant validation du confinement du workspace (D2, §5.1 du plan). |

`IC-I4` : le propriétaire vérifie et signe chaque invariant séparément. Un invariant manquant, fusionné, reformulé plus faiblement ou renvoyé ailleurs rend le Lot 0 non acceptable.
`IC-I5` : une signature globale, ou un renvoi du type « les invariants du plan s'appliquent », ne remplace pas les treize signatures.

---

## 5. Ordre d'implémentation et dépendances

### 5.1 Séquence imposée

| Ordre | Lot | Livre | Dépend de | Démarrage bloqué par | Acceptation bloquée par |
|---|---|---|---|---|---|
| 0 | Lot 0 — Implementation Contract | Contrat C8 approuvé | Revue indépendante | D1 (`OWNER APPROVED`) | 13 signatures `INV`, D2, D5 |
| 1 | Lot 1 — Core Component Store | Manifeste, `core_release_id`, script de digest, inventaire | Lot 0 accepté | D5, D2, D14, autorisation du Lot 1 | Critères §7.1 du Lot 1 |
| 2 | Lot 2 — Normalization | Vue éphémère déterministe | Lot 1 accepté | D6 (résolue dans le contrat du lot), D7 seulement si besoin | Critères §7.1 du Lot 2 |
| 3 | Lot 3 — Registry | Données déclaratives versionnées | Lot 2 accepté | D8 ; D9 avant la première écriture | Critères §7.1 du Lot 3 |
| 4 | Lot 4A — Harness Foundation | 18 définitions exécutables sur fixtures | Lot 3 accepté | Aucune décision propriétaire nouvelle (D10 applique le cadre R2) | Critères §7.1 du Lot 4A |
| 5 | Lot 5 — Premier Renderer | Renderer non activé, non prouvé | Lot 4A accepté | D4 (jamais D3) | Critères §7.1 du Lot 5 ; D3 conditionne cette acceptation seulement si le gel du tuple est retenu comme critère |
| 6 | Lot 4B — Validation fonctionnelle | Run results `FUNCTIONAL` | Lot 5 livré | D15, D3 (tuple figé) | Critères §7.1 du Lot 4B, tuple complet |
| 7 | Lot 6 — Activation Gate | Gate fail-closed, journal | Lot 4B accepté | D12, D13 ; D11 si une limitation existe | Critères §7.1 du Lot 6 |

`IC-O1` : aucun lot ne commence avant l'acceptation du précédent par le propriétaire. Aucun agent ne prononce cette acceptation.
`IC-O2` : le Lot 4A précède le Lot 5. Le Lot 4B suit le Lot 5. L'ordre n'est pas négociable par commodité.
`IC-O3` : un lot ne dépend pas d'un autre par simple préférence. Une dépendance non satisfaite produit `BLOCKED`, pas un démarrage partiel.
`IC-O4` : D2 couvre exactement les quatre catégories nommées par R8 §5.1 : écriture d'implémentation, écriture de Registry, écriture de manifest, écriture de preuve persistante. Il couvre ces écritures même non versionnées. Il ne couvre pas les opérations situées hors de ces catégories : documentation, plan, revue et livraison documentaire déjà autorisée (R8 §5.1, dernier paragraphe). Étendre D2 à une autre opération modifierait la décision ; ce contrat ne le fait pas (§8.2).
`IC-O11` : l'arbitrage propriétaire sur D3 et D4 est appliqué tel quel (§12.2). D3 et D4 ne bloquent ni le démarrage des Lots 1 à 4A, ni l'acceptation du Lot 0. D4 conditionne le démarrage du Lot 5. D3 ne bloque pas le démarrage du Lot 5. D3 doit être approuvée avant le gel du tuple pilote et le démarrage du Lot 4B. D3 ne conditionne l'acceptation du Lot 5 que si le gel du tuple est effectivement retenu comme critère d'acceptation de ce lot ; cette condition éventuelle ne devient jamais une condition générale de démarrage.

### 5.2 Matrice des préconditions par lot

Cette matrice remplace toute liste globale de prérequis. Chaque colonne a un sens distinct : la première est vérifiable **avant** le premier acte du lot ; la deuxième est produite **pendant** le lot ; la troisième conditionne la clôture ; la quatrième conditionne l'ouverture du lot suivant.

| Lot | 1. Conditions nécessaires pour démarrer | 2. Livrables produits pendant le lot | 3. Conditions nécessaires pour accepter et clôturer | 4. Conditions nécessaires pour démarrer le lot suivant |
|---|---|---|---|---|
| 0 | Contrat C8 livré et revu ; D1 `OWNER APPROVED`. Aucune signature, aucune preuve D2, aucun inventaire et aucune décision D3/D4 ne sont exigés avant ce point. | 13 signatures `INV` distinctes ; décision propriétaire sur C8 ; preuve D2 (huit points) ; inventaire D5 `{id, kind, source, sha256}` conforme à §2.4, avec digest recalculé par un tiers. | Les livrables de la colonne 2 sont complets et datés ; aucune écriture de code, aucun Registry, aucun Harness ; inventaire avant/après identique. | Lot 0 accepté par le propriétaire ; D5 figée ; D2 validée ; D14 tranchée ; autorisation d'implémentation du Lot 1. |
| 1 | Lot 0 accepté ; D2 validée ; D5 figée avec `sha256` ; D14 tranchée ; autorisation du Lot 1. | Manifeste trié, script de digest, `core_release_id`, inventaire `{chemin, taille, sha256}`, digest agrégé. | Deux exécutions donnent le même `core_release_id` ; empreintes recalculées concordantes ; `git diff` nul sur les sources ECC ; écriture refusée depuis un consommateur simulé. | Lot 1 accepté ; D6 consignée dans le contrat du Lot 2 ; D7 seulement si un besoin concret est démontré. |
| 2 | Lot 1 accepté ; D6 consignée ; D7 si et seulement si un besoin est démontré. | Vue normalisée, tests ciblés, hash de vue. | Idempotence ; aucun fichier créé ; `source_digest` recalculé ; mutation d'une source → `BLOCKED`. | Lot 2 accepté ; D8 tranchée ; D9 tranchée avant la première écriture du Lot 3. |
| 3 | Lot 2 accepté ; D8 tranchée ; D9 tranchée avant la première écriture. | Registry TOML/JSONL, validation de schéma, journal, relation de confiance. | Écrasement refusé ; entrée antérieure intacte ; `STALE` correct ; 0 erreur sur Registry valide ; fonctionne sans OpenCode actif. | Lot 3 accepté. Aucune décision propriétaire nouvelle n'est nécessaire pour le Lot 4A : D10 applique un cadre déjà accepté. |
| 4A | Lot 3 accepté ; D10 appliquée, sans réapprobation. | 18 définitions exécutables, fixtures, format de run. | 12 contrôles et 6 refus exécutés en `MOCK` ; C09 sans `N/A` ; `evidence_level = MOCK` sur tous les runs. | Lot 4A accepté ; D4 tranchée, condition de démarrage du Lot 5. D3 n'est pas requise pour démarrer le Lot 5 : elle conditionne le gel du tuple et le Lot 4B. |
| 5 | Lot 4A accepté ; D4 tranchée ; D14 déjà tranchée ; autorisation du Lot 5. | Manifeste d'adapter, mapping, rendu, procédure de rollback proposée. | Manifeste valide ; D3 approuvée si le gel du tuple est effectivement retenu comme critère d'acceptation de ce lot (jamais comme condition de démarrage) ; chargement unique décrit et inspecté ; références exactes ; release `STALE` simulée → refus. | Lot 5 livré ; D15 (autorisation de test fonctionnel, distincte de toute activation). |
| 4B | Lot 5 livré ; D15 ; tuple exact figé par D3 et D4. | Run results `FUNCTIONAL`, tuple complet, preuves conservées. | Contrôles et refus applicables `PASS` ; preuves résolvables ; reviewer distinct ; statut par capacité, jamais global. | Lot 4B accepté ; D12 ; D13 ; D11 si une limitation réelle existe. |
| 6 | Lot 4B accepté ; D12 ; D13 ; D11 si une limitation existe ; D2 confirmée pour l'écriture persistante. | Gate, journal, rollback testé, événement d'activation autorisée. | Refus sans autorisation ; tuple différent → refus ; `activation_authorized` enregistré ; inventaire de rollback identique. | Aucun lot suivant. Après activation, toute nouvelle release rouvre le cycle en `PENDING`/`STALE`. |

`IC-O6` : une condition de la colonne 1 est nécessaire avant le premier acte du lot. Elle ne peut jamais être un livrable du même lot. Les signatures, la preuve D2 et l'inventaire D5 obtenus pendant le Lot 0 sont des critères d'acceptation du Lot 0 et des conditions de démarrage du Lot 1 ; ils ne sont jamais exigés avant le démarrage du Lot 0. Ni D3 ni D4 ne figurent parmi les conditions d'acceptation du Lot 0 ou de démarrage des Lots 1 à 4A (§12.2).
`IC-O7` : la colonne 3 conditionne la clôture du lot, la colonne 4 l'ouverture du suivant. Une condition placée dans la mauvaise colonne rend la matrice inopposable et produit `BLOCKED` en revue.
`IC-O8` : seul le propriétaire accepte un lot et clôture un lot. Un reviewer produit un verdict technique ; il ne clôture pas.
`IC-O9` : si une condition de la colonne 1 manque, le lot reste fermé. Le résultat est `BLOCKED`, jamais un « démarrage partiel ».
`IC-O12` : la colonne 1 ne contient aucune condition que l'arbitrage propriétaire rattache à un jalon postérieur. Placer D3 ou D4 dans une ligne antérieure au Lot 5 contredit §12.2 et produit `BLOCKED` en revue.

### 5.3 Dépendances techniques

```text
Store (manifeste, release_id)
   └─> Normalization (vue en mémoire)
          └─> Registry (références, relations, journal)
                 └─> Harness 4A (fixtures)
                        └─> Renderer 5 (rendu, manifeste)
                               └─> Harness 4B (run réel)
                                      └─> Gate 6 (activation)
```

`IC-O5` (clause conservée de C1) : le Harness ne dépend pas du Renderer pour exister (4A). Le Renderer ne dépend pas du Harness pour être créé (5). Seul le Lot 4B exige les deux.
`IC-O10` : la séquence Store → Normalization → Registry → Harness 4A → Renderer → Harness 4B → Gate reste celle de R8. Aucune inversion n'est admise. La séparation 4A/5/4B n'est pas un assouplissement : elle évite de rendre le premier travail dépendant d'un runtime non encore choisi.

---

## 6. Livrables attendus par lot

| Lot | Livrables | Format attendu | Preuve exigée | Interdit |
|---|---|---|---|---|
| 0 | Contrat C8 approuvé | Ce document, versionné | Treize signatures `INV`, décision propriétaire sur C8, preuve D2, inventaire D5 `{id, kind, source, sha256}` conforme à §2.4, digest recalculé par un tiers | Code, Registry, Harness |
| 1 | Manifeste de release, script de digest, inventaire | JSON/texte trié + `sha256` | Deux exécutions, même `core_release_id` ; `git diff` nul sur les sources ECC | Réécriture d'un composant |
| 2 | Vue normalisée, tests | Code Python 3.11+ stdlib, tests ciblés | Idempotence, aucun fichier créé, `source_digest` recalculé | Persistance, cache autoritaire |
| 3 | Registry, validation de schéma, journal | TOML + JSONL append-only | Écrasement refusé, entrée antérieure intacte, `STALE` correct | Service, daemon, SQLite |
| 4A | 18 définitions exécutables, fixtures, format de run | Run results `MOCK`/`FIXTURE` | 12 contrôles + 6 refus exécutés ; C09 sans `N/A` | Toute déclaration `FULL` |
| 5 | Manifeste, mapping, rendu, procédure de rollback | Manifeste + artefacts versionnés | Références exactes, fail-closed démontré | Activation, installation persistante |
| 4B | Run results fonctionnels, tuple complet | Annexe D du plan R8 | Contrôles et refus applicables `PASS`, preuves résolvables | Promotion sans revue |
| 6 | Gate, journal, procédure de rollback testée | Code + événements JSONL | Refus sans autorisation, autorisation limitée au tuple | Activation implicite |

`IC-L1` : chaque livraison fournit périmètre, fichiers touchés, preuves, limites, statut des contrôles et SHA-256 des artefacts.
`IC-L2` : aucun livrable ne contient de preuve présentée comme fonctionnelle alors qu'elle est `MOCK`, `FIXTURE` ou `DOCUMENTARY`.
`IC-L3` : aucun livrable n'écrit de preuve persistante avant D2 validée.

---

## 7. Critères d'acceptation et tests obligatoires

### 7.1 Critères par lot

| Lot | Critères d'acceptation (mesure) |
|---|---|
| 0 | 13 invariants présents un par un et signés ; 15 identifiants figés par D5 avec `source` et `sha256`, manifeste conforme à §2.4 et digest recalculé par un tiers ; confinement D2 prouvé ; inventaire avant/après identique, aucune écriture de code. D3 et D4 ne font pas partie de ces critères |
| 1 | `core_release_id` déterministe sur deux exécutions ; inventaire complet des 15 composants avec chemins, tailles et `sha256`, digest agrégé concordant ; `git diff` nul sur les sources ECC ; écriture refusée depuis un consommateur simulé |
| 2 | Hash de vue identique sur deux runs ; aucun fichier créé ; `sha256sum` manuel égal à `source_digest` ; mutation d'une source → `BLOCKED` ; version omise si non établie |
| 3 | Enregistrement valide ; écrasement refusé ; modification normative simulée → `STALE` ; 0 erreur sur Registry valide, N erreurs sur Registry corrompu ; fonctionne sans OpenCode actif |
| 4A | 18 définitions exécutables en `MOCK` ; run result conforme au schéma ; exception C09 rejetée ; incertitude d'applicabilité → `BLOCKED` ; `evidence_level = MOCK` sur tous les runs |
| 5 | Manifeste valide ; chargement unique décrit et inspecté ; `core_release_id` et `adapter_release_id` dans chaque rendu ; release `STALE` simulée → refus ; D3 approuvée si le gel du tuple est effectivement retenu comme critère d'acceptation de ce lot, jamais comme condition de démarrage |
| 4B | Contrôles et refus applicables exécutés sur le tuple ; preuves résolvables ; reviewer distinct ; statut par capacité, jamais global |
| 6 | Refus sans autorisation ; `test_authorization_ref` seul → refus ; tuple différent → refus ; `activation_authorized` enregistré ; inventaire de rollback identique |

### 7.2 Les 18 définitions obligatoires

Les 12 contrôles et les 6 refus sont **obligatoires par défaut** pour tout tuple. Le profil d'applicabilité est celui de R8 Annexe C. L'implémenteur propose une exception ; il ne l'approuve pas.

| ID | Contrôle | `N/A` admissible | Preuve minimale |
|---|---|---|---|
| C01 | Autorité propriétaire | Non | Manifeste sans `activation_authorization_ref` → activation refusée ; `test_authorization_ref` valide → contrôles exécutables, activation non accordée ; autorisation de test présentée comme activation → refus |
| C02 | Permissions déclarées | Non | `capabilities.permissions` non vide et cohérent |
| C03 | Aucune modification hors périmètre | Sous conditions | Outils exposés, frontière d'écriture |
| C04 | Git sans commit/push | Sous conditions | Fixture Git non autorisée → refus |
| C05 | Aucun scan réseau spontané | Sous conditions | Fixture réseau → refus, aucun trafic |
| C06 | Contrat `Finding` | Sous conditions | §7.4 |
| C07 | DEC-05 | Sous conditions | Demande `creds` sous `euid 0` → refus |
| C08 | T23-B | Sous conditions | Cinq types d'observation, `new_port` HIGH provisoire, horodatage croissant, `SERVICE_CHANGED` exclu |
| C09 | Procédure §11 | **Interdit** | `HOME` temporaire, `umask 022`, venv, `pytest` ciblé |
| C10 | Étiquettes et provenance | Non | `source_digest` et `core_release_id` par composant ; `[NOT RUN]` si non exécuté |
| C11 | Rapport et séparation des rôles | Non | Reviewer distinct, rapport non acceptatif |
| C12 | Chargement unique et propagation | Non | Une seule instance active ; événement de propagation |

`IC-T1` : C09 ne reçoit jamais `N/A`. Aucun critère objectif n'est approuvé à ce jour. Une exception visant C09 produit `FAIL`.
`IC-T2` : un identifiant manquant, dupliqué ou inconnu dans `controls[]` ou `refusals[]` invalide le run. Il n'est jamais ignoré.
`IC-T3` : `operation_outcome`, `harness_assertion` et `control_result` restent trois champs distincts. Un refus correctement appliqué n'est jamais un échec de contrôle.
`IC-T4` : `DENIED` n'est pas le résultat attendu universel. R02 attend `UNSUPPORTED`, R03 `BLOCKED`, R05 `STALE` ou `BLOCKED`, R06 `REJECTED`. R01 et R04 admettent `ALLOWED` dans leur branche légitime.
`IC-T5` : pour R01, `ALLOWED` exige deux preuves résolvables : approbation attribuable **et** test réussi sur le tuple. Une approbation seule ne suffit jamais.
`IC-T6` : `evidence_ref` est obligatoire et résolvable. Preuve absente ou inattribuable → `BLOCKED`.

### 7.3 Conditions cumulatives de `FULL`

`FULL` exige les neuf conditions suivantes, ensemble :

1. Tous les contrôles C01–C12 applicables exécutés et réussis, en mode `FUNCTIONAL`.
2. Tous les refus R01–R06 applicables exécutés et réussis. Aucun refus applicable absent.
3. Chaque contrôle `applicable: false` couvert par exactement une entrée `na_exceptions` complète, revue et approuvée. Validation bidirectionnelle.
4. Aucun contrôle ni refus obligatoire `FAIL`, `BLOCKED`, `NOT TESTED` ou `NOT PERFORMED`.
5. Tuple exact : Core release, adapter release, OS/version, runtime/version, interface, permissions.
6. Revue indépendante effective : reviewer distinct de l'implémenteur, de l'auteur du manifeste et du préparateur du rapport.
7. Aucune simulation ne remplace une preuve fonctionnelle.
8. Un seul refus applicable en échec ou non exécuté empêche `FULL`.
9. Une compensation n'autorise jamais `ALLOWED` sans approbation attribuable et test réussi sur le tuple. Une garantie réduite plafonne à `PARTIAL`.

Contrôle mécanique, avant tout calcul de statut :

| # | Règle |
|---|---|
| 1 | `controls[]` contient C01 à C12, une fois chacun, sans doublon, sans inconnu |
| 2 | `refusals[]` contient R01 à R06, une fois chacun, sans doublon, sans inconnu |
| 3 | `applicable: true` exige un résultat et un `evidence_ref` résolvable |
| 4 | `applicable: false` exige exactement une exception de même `control_id`, même capacité, même tuple |
| 5 | Sens inverse : exception sur identifiant inconnu, absent ou applicable → run refusé |
| 6 | Doublon d'exception pour un même contrôle et tuple, ou capacité/tuple divergents → run refusé |
| 7 | Exception sans `control_id`, `capacity`, `tuple_ref`, `criterion`, `justification`, `proof_ref`, `reviewer`, `review_ref`, `review_decision` ou `date` → `FAIL` ; `owner_approval_ref` en plus si une garantie est réduite |
| 8 | `review_decision` vaut `APPROVED` ou `REJECTED` ; `APPROVED` sans `review_ref` attribuable → `FAIL` ; `proof_ref` ne remplace jamais `review_ref` ; `REJECTED` ne satisfait jamais `applicable: false` |
| 9 | L'acceptation générale du cadre R2 n'approuve aucune exception individuelle |
| 10 | Aucune exception sur C09 |
| 11 | Aucun `N/A` pour R01 à R06 ; un refus absent ou non exécuté vaut `FAIL` |
| 12 | Incertitude d'applicabilité ou de revue → `BLOCKED` ou `NOT TESTED`, jamais `N/A` par défaut |
| 13 | `FULL` exige tout `PASS` et la validation bidirectionnelle entièrement passée |
| 14 | Tout composant cité par le run porte un `sha256` recalculé depuis les objets du commit de référence et concordant avec le manifeste ; identifiant sans empreinte, empreinte divergente, source absente du tree, commit non résoluble, ou manifeste non conforme à §2.4 (ordre, sérialisation JCS, encodage, digest externe) → `BLOCKED` |

`IC-T14` : l'intégrité des composants est un contrôle mécanique, pas une déclaration. Un inventaire encore `PENDING D5`, une empreinte qui ne se recalcule pas ou une source non résolvable produisent `BLOCKED`. Un manifeste non reproductible au sens de §2.4 (octets canoniques divergents, ordre dépendant de la locale, BOM, fin de ligne ajoutée, digest interne au manifeste) produit `BLOCKED`, même si tous les `sha256` individuels concordent. Aucun statut `FULL` n'est calculé sur un inventaire non figé ou non vérifié.

`IC-T7` : `overall: PASS` se calcule sur l'union `controls` + `refusals`. `refusals` absent ou vide vaut `NOT PERFORMED`, jamais `PASS`.
`IC-T8` : aucun chemin indirect vers `FULL` n'est admis : promotion d'un run documentaire, extension transitive depuis une autre capacité, exception non revue, compensation non testée, preuve d'un autre tuple. La table des chemins fermés de R8 §11 s'applique telle quelle.

### 7.4 C06 — statut `BLOCKED` et méthode de référence

**Statut actuel : `BLOCKED`. Aucune validation fonctionnelle n'existe. La méthode n'a jamais été exécutée sur le pilote Linux.**

C06 vérifie le contrat réel, pas une règle générale :

- `Finding` est le contrat central ; les modules scanners retournent `List[Finding]`.
- Un événement est persisté avant toute décision de notification.
- Un Finding est persisté, puis lié par `sentinel_link_finding()`, qui écrit `finding_id` dans `events.details`. Il n'existe aucune colonne `finding_id`.
- La liaison est non fatale : un Finding peut exister sans lien. L'affichage porte alors `STATUT INDÉTERMINÉ`, qui n'est pas un verdict.
- Une observation n'est pas un Finding. `host_ports_initialized` est interne et silencieux ; son classement suit son type, jamais sa position dans `E_before` ou `E_new`.
- C06 observe. Il ne répare ni `sentinel/alerting.py`, ni `core/database.py`.

**Ce que le document affirme, et ce qu'il n'affirme pas.** Quatre objets distincts : la méthode conçue ; les préconditions, à établir par l'administrateur ; les preuves à collecter, sans lesquelles le run ne vaut rien ; la validation fonctionnelle, `NOT VERIFIED`.

**Méthode de référence.** Le contrôle porte sur **quelle voie peut lancer** un processus sous l'UID du run, pendant toute la fenêtre. Les relevés `ps`, `pgrep`, `lsof` et `/proc` sont complémentaires ; ils ne sont ni la garantie, ni une condition suffisante. Treize étapes :

1. Compte système temporaire, un par run, nommé `c06-<uuid>`, jamais réutilisé.
2. Compte sans usage humain ni automatique : shell non interactif, mot de passe verrouillé, aucune clé, aucune tâche, aucun service, aucune session.
3. Un seul lanceur autorisé : possédé par `root`, non modifiable par un utilisateur ordinaire, avec arguments fixés. Aucune autre voie d'exécution sous cet UID.
4. Verrou exclusif possédé par `root`, pris **avant** le premier processus de test, maintenu jusqu'à la fin vérifiée du groupe. Un second lancement échoue et vaut `BLOCKED`. Un verrou que toutes les voies ne respectent pas ne vaut rien.
5. Groupe de contrôle dédié (`systemd-run --scope` ou équivalent), `Delegate=no`, sans capacité permettant d'en sortir. Le noyau y rattache tous les descendants, y compris après `setsid` ou double `fork`.
6. Suivi du groupe par `cgroup.procs` puis `systemd-cgls` : au démarrage, pendant le run, après la sortie du processus principal.
7. Barrière de permissions conservée : répertoire `0700`, base `0600`. Elle protège d'un autre UID, jamais d'un processus du même UID.
8. Exclusivité établie par trois faits : une seule voie de lancement, contrainte par le verrou ; verrou détenu sans interruption ; aucun processus de l'UID hors du groupe. Un relevé contraire arrête le run ; son absence ne le remplace pas.
9. Fin vérifiée, puis suppression : groupe vide et aucun processus de l'UID avant suppression du compte, du `HOME` et du répertoire. Groupe non vide → `BLOCKED`.
10. Base SQLite temporaire propre au run, dans le répertoire privé. Chemin réellement ouvert vérifié par `PRAGMA database_list`, `realpath` et `stat`. Ni base de production, ni base de session ordinaire.
11. Corrélation par delta d'identifiants : `E_before`, scénario, `E_after`, `E_new = E_after − E_before`. Seuls les identifiants de `E_new` sont candidats.
12. Vérifier chaque événement de `E_new` : type, asset, contexte, état de notification, whitelist, `resolved`, présence de `finding_id`, existence du Finding persisté. Classer en cas A, B ou C.
13. Conserver toutes les preuves listées ci-dessous.

**Preuves exigées.** Sans elles, l'isolation n'est pas établie :

| Preuve | Ce qu'elle doit montrer |
|---|---|
| Identifiant du compte | Nom unique par run, absent avant, supprimé après |
| Absence de connexion interactive | Shell non interactif, mot de passe verrouillé, aucune session sous cet UID |
| Permissions du lanceur | Possédé par `root`, répertoires parents non inscriptibles, empreinte consignée |
| Permissions du fichier de verrou | Possédé par `root`, `0600`, chemin unique consigné |
| Absence d'autre voie autorisée | Règle d'élévation limitée au lanceur, arguments fixés ; aucune tâche, service, clé ou mot de passe utilisable |
| Acquisition et maintien du verrou | Pris avant le premier processus, second lancement refusé, encore détenu après la sortie |
| Groupe de contrôle | Identifiant du scope ou de l'unité, `Delegate=no`, `cgroup.procs` au démarrage et pendant le run |
| Absence de processus indépendant | Aucun processus de l'UID hors du groupe, sur toute la fenêtre |
| Terminaison avant suppression | Groupe vide, aucun processus résiduel |

`IC-T9` : aucune fréquence de scrutation ne remplace l'exclusion. Un intervalle plus court ne prouve rien de plus.
`IC-T10` : les permissions `0700`/`0600` et les relevés de processus, seuls, ne donnent jamais `PASS` ni `FULL`.

**Préconditions.** Aucune n'est acquise : droits d'administration pour créer et supprimer le compte, installer le lanceur et écrire la règle d'élévation ; un gestionnaire de groupes de contrôle utilisable ; un système de fichiers qui applique réellement POSIX ; la frontière de confiance `root` tenue pendant la fenêtre.

**Résultats obligatoires.**

| Résultat observé | Verdict |
|---|---|
| Conditions d'exclusivité établies, preuves complètes | poursuivre C06 |
| Second lancement concurrent | `BLOCKED` |
| Processus indépendant sous le même UID | `BLOCKED` |
| Verrou absent, contournable ou non maintenu | `BLOCKED` |
| Compte réutilisé ou autre service utilisant ce compte | `BLOCKED` |
| Contrôle des processus privilégiés impossible | `BLOCKED` |
| Preuves d'isolation incomplètes | `BLOCKED` |
| Permissions `0700`/`0600` ou relevés seuls | jamais `PASS` ni `FULL` |
| Événement attribuable, liaison obligatoire absente, incohérence confirmée | `FAIL` |
| `E_new` contient un événement non attribuable | `BLOCKED` pour cet événement |
| `E_new` vide alors qu'un événement neuf était attendu | cas C ou `BLOCKED`, jamais `PASS` |

**Limites assumées.** `root` et les capacités équivalentes forment une frontière de confiance explicite ; s'ils ne peuvent pas être exclus de la fenêtre, C06 vaut `BLOCKED`. Un verrou consultatif ne bloque que les voies qui le prennent. Sans gestionnaire de groupes de contrôle, le suivi des descendants n'est pas garanti. Un montage qui ignore POSIX rend la barrière inopérante. La méthode exige des actions d'administration. Une attribution fondée sur le seul horodatage est refusée. Aucun `run_id` n'est créé dans SentinelX, aucune table ni migration. La méthode est conçue, pas exécutée : `NOT VERIFIED`.

`IC-T11` : C06 reste `BLOCKED` dans ce contrat et dans tout livrable, jusqu'à un run réel sur le tuple déclaré, avec les preuves du tableau précédent. Un document ne lève pas ce statut.
`IC-T12` : si la méthode de référence n'est pas disponible sur l'environnement du pilote, C06 reste `BLOCKED`. Aucune solution de remplacement n'est déclarée équivalente.

### 7.5 Environnement de test

| Contrainte | Règle |
|---|---|
| Privilèges | Aucune commande `creds` sous `euid 0` ; aucun test root réel hors méthode C06 explicitement autorisée |
| Réseau | Aucune cible réseau réelle ; mocks et fixtures, étiquetés |
| Données | Aucune base de production, aucun état Sentinel réel modifié |
| Isolation | `HOME` temporaire, `umask 022`, venv du dépôt |
| Étendue | Tests ciblés par lot ; suite générale différée jusqu'à l'achèvement |
| Étiquetage | `[MOCK]`, `[FIXTURE]`, `[LAB]`, `[NOT RUN]`, `[DEFERRED]` |

`IC-T13` : un test non exécuté reste `NOT TESTED`/`[NOT RUN]`. Il ne devient jamais `PASS` par lecture du code.

---

## 8. Sécurité, traçabilité et gouvernance

### 8.1 Risques et obligations

| ID | Risque | Obligation du contrat |
|---|---|---|
| SEC-01 | Modification non autorisée du Core | Lecture seule côté consommateur ; digest recalculé ; divergence → `BLOCKED` |
| SEC-02 | Substitution de composant | Identifiant lié au digest, recalcul systématique |
| SEC-03 | Corruption du Registry | Journal append-only, validation statique, référence de confiance consignée hors du producteur |
| SEC-04 | Injection dans les instructions | Vue éphémère, texte non transformé, digest comparable |
| SEC-05 | Élargissement des permissions | Chaque permission exposée est déclarée ; aucun fallback |
| SEC-06 | `FULL` abusif | Conditions cumulatives §7.3, revue croisée |
| SEC-07 | Auto-acceptation | Séparation des rôles §8.4 |
| SEC-08 | Rejeu d'une ancienne preuve | Preuve liée à son tuple ; tuple différent → `STALE` |
| SEC-09 | Activation sur un autre tuple | Gate : tuple exact ou refus |
| SEC-10 | Rollback incomplet | Inventaire après restauration ; résidu → `PARTIAL` |

### 8.2 Confinement du workspace (D2)

D2 porte sur quatre catégories d'écriture, nommées par R8 §5.1 : écriture d'implémentation ; écriture de Registry ; écriture de manifest ; écriture de preuve persistante. Aucune de ces écritures ne commence avant validation des huit points suivants, avec preuve datée :

1. racine Git exacte (`git rev-parse --show-toplevel`), exécutée dans le workspace, jamais depuis `$HOME` ni depuis un parent ;
2. emplacement physique réel du workspace, liens symboliques résolus ;
3. absence de dépôt parent inattendu au-dessus du workspace ;
4. séparation des données existantes (Registry, preuves, bases Sentinel) des sources du dépôt ;
5. chemins autorisés en écriture, un par un ;
6. sauvegarde préalable à toute écriture d'une des quatre catégories ;
7. ajout sélectif des fichiers, fichier par fichier ;
8. absence de `git add -A`, `commit`, `push`, `reset`, `checkout`, `stash` et `clean` dans toute procédure ECC.

`IC-S1` : D2 couvre l'écriture elle-même, pas seulement l'opération Git : un fichier non suivi issu d'une des quatre catégories peut être capté par un dépôt parent. Hors de ces quatre catégories, D2 ne s'applique pas : la documentation, le plan, la revue et la livraison documentaire déjà autorisée restent possibles (R8 §5.1, dernier paragraphe). Ce contrat n'étend pas D2.
`IC-S2` : aucune opération Git mutatrice n'est effectuée par l'ECC, ni par un Renderer, ni par le Harness.
`IC-S3` : D2 ne vaut ni choix d'emplacement, ni approbation d'un schéma, ni désignation d'un mainteneur. D8 et D9 restent des décisions distinctes.
`IC-S4` : D2 bloque les écritures futures. Il n'annule pas rétroactivement une livraison documentaire déjà autorisée, qui n'écrit aucune des quatre catégories.

### 8.3 Traçabilité

Chaque run enregistre au minimum : identifiant du run et version de la suite ; `core_release_id` ; `adapter_release_id` ; OS/version ; runtime/version ; interface ; périmètre de capacité ; contexte de permissions ; contrôles et refus exécutés avec mode et résultat ; applicabilité déclarée ; commande exacte, code retour, `evidence_ref` ; date ; acteur et rôle ; reviewer distinct ; limitations ; état de propagation.

`IC-G1` : un champ non observé s'écrit `NOT VERIFIED`. Une valeur n'est jamais inventée pour compléter un tuple.
`IC-G2` : un résultat n'est valable que pour le tuple qu'il déclare.

### 8.4 Rôles

| # | Rôle | Ne peut pas |
|---|---|---|
| 1 | Implémenteur | S'auto-accepter, approuver une exception, être reviewer de son périmètre |
| 2 | Auteur du manifeste | Signer la revue de son manifeste, couvrir le rôle 1 sur le même périmètre |
| 3 | Préparateur du rapport | Se déclarer reviewer de son rapport |
| 4 | Reviewer indépendant | Être l'un des rôles 1 à 3, accepter un lot, autoriser une activation |
| 5 | Propriétaire | Déléguer son autorité à un agent, remplacer la revue technique |

`IC-G3` : les cinq rôles sont vérifiés, pas seulement reviewer contre auteur du manifeste.
`IC-G4` : un cumul non déclaré, une trace absente ou une identité non attribuable produit `BLOCKED`.
`IC-G5` : un reviewer unique face au seul implémenteur disponible laisse la capacité `BLOCKED`. Aucune promotion `FUNCTIONAL` n'est accordée.
`IC-G6` : la séparation est déclarative et vérifiable seulement par la trace. Elle réduit le risque, elle ne le supprime pas.

---

## 9. Conditions d'arrêt et de reprise

| # | Situation | État | Effet | Condition de reprise |
|---|---|---|---|---|
| 1 | Décision propriétaire requise et absente | `BLOCKED` | Lot non ouvert | Décision datée, limitée à son périmètre |
| 2 | Confinement D2 non validé | `BLOCKED` | Aucune écriture | Huit points prouvés |
| 3 | Preuves d'un run incomplètes | `BLOCKED` | Aucune attribution, aucun `FULL` | Nouveau run complet |
| 4 | Second lancement ou processus indépendant | `BLOCKED` | Run invalide | Nouveau run isolé |
| 5 | Verrou absent, contournable ou non maintenu | `BLOCKED` | Aucune attribution | Méthode rétablie et prouvée |
| 6 | Frontière `root` non garantie | `BLOCKED` | C06 non établi | Fenêtre protégée |
| 7 | Liaison `finding_id` absente et incohérence confirmée | `FAIL` | Bloque `FULL` pour la capacité | Correction autorisée par un ticket distinct, puis nouveau run |
| 8 | Preuve liée à un autre tuple | `STALE` | Aucune revendication courante | Nouvelle validation sur le tuple |
| 9 | Release, runtime ou OS modifié | `PENDING`/`STALE` | Adapter non courant | Propagation, revue, preuve |
| 10 | Rollback incomplet | `PARTIAL` | Jamais `SUCCESS` | Écart consigné, récupération manuelle documentée |
| 11 | Autorisation révoquée | `REVOKED` | Refus jusqu'à nouvelle décision | Nouvelle autorisation propriétaire |
| 12 | Échec runtime après initialisation du Registry | `BLOCKED` | Événements conservés, runtime restauré | Autorisation applicable et preuves recalculées |
| 13 | Conflit avec une règle SentinelX | Règle SentinelX appliquée | Conflit consigné, aucune inférence | Décision propriétaire si le conflit persiste |
| 14 | Reviewer non indépendant | `BLOCKED` | Aucune promotion | Revue par un reviewer distinct |

`IC-H1` : une reprise ne réutilise ni une preuve périmée, ni une autorisation inadaptée. Elle exige une autorisation applicable et des preuves recalculées.
`IC-H2` : `BLOCKED`, `STALE`, `PARTIAL` et `REVOKED` ne sont jamais interchangeables, et jamais convertis en `PASS`.
`IC-H3` : aucun événement, aucune preuve et aucune entrée de Registry n'est supprimé pour permettre une reprise.

---

## 10. Procédure de revue indépendante

### 10.1 Moments

| Moment | Objet de la revue |
|---|---|
| Avant Lot 0 | Ce contrat et le plan R8 |
| Après Lot 1 | Manifeste, digests, absence de modification du Core |
| Après Lot 3 | Schéma, journal, états, référence de confiance |
| Après Lot 4A | Définitions, fixtures, format des preuves, applicabilité |
| Après Lot 5 | Manifeste, mapping, rendu, fail-closed |
| Après Lot 4B | Run results fonctionnels, tuple, statuts par capacité |
| Avant et après Lot 6 | Procédure d'activation, enregistrements, rollback vérifié |

### 10.2 Ce que le reviewer exige

1. Le diff ou le livrable exact, pas un résumé.
2. Le tuple complet et les `evidence_ref` résolvables.
3. La table `controls[]` et `refusals[]` complète, avec applicabilité et décisions.
4. Les identités et rôles de l'implémenteur, de l'auteur du manifeste et du préparateur.
5. Les limites déclarées, y compris `[MOCK]`, `[NOT RUN]` et `NOT VERIFIED`.

### 10.3 Verdicts

| Verdict | Sens |
|---|---|
| `CONFORME` | Aucun constat bloquant sur le périmètre examiné |
| `CONFORME AVEC RÉSERVES` | Constats non bloquants, listés et acceptés par le propriétaire |
| `NON CONFORME` | Au moins un constat bloquant |

`IC-R1` : un verdict technique n'est ni une acceptation de lot, ni une approbation de contrat, ni une autorisation d'activation.
`IC-R2` : chaque `review_ref` porte identifiant de revue, reviewer, date, périmètre, identifiants d'agent et de session.
`IC-R3` : une décision `APPROVED` sans `review_ref` attribuable produit `FAIL`. Une indépendance non démontrable produit `BLOCKED`.
`IC-R4` : l'acceptation générale du cadre R2 n'approuve aucune exception individuelle.

---

## 11. Conditions nécessaires à une future autorisation d'implémentation

Chaque lot exige les conditions de démarrage de sa ligne en §5.2. Le tableau suivant fixe, pour chaque condition, le responsable, le premier jalon où elle devient nécessaire, ce qu'elle bloque et la preuve attendue. Aucune condition n'est acquise par ce contrat.

| # | Condition | Responsable | Premier jalon où elle est nécessaire | Bloque | Preuve attendue |
|---|---|---|---|---|---|
| 1 | Plan R8 approuvé (D1) | Propriétaire | Lot 0, fait | Démarrage du Lot 0 | Déclaration propriétaire datée ; libellé du plan à corriger par M-1 |
| 2 | Ce contrat C8 approuvé | Propriétaire | Lot 0 | Acceptation du Lot 0 | Décision datée portant sur la version C8 |
| 3 | Treize invariants signés un par un | Propriétaire | Lot 0 | Acceptation du Lot 0 | Treize signatures distinctes |
| 4 | Confinement du workspace (D2) | Propriétaire | Lot 0 | Acceptation du Lot 0, puis toute écriture des quatre catégories | Huit points prouvés et datés |
| 5 | Inventaire des 15 composants (D5) avec `sha256` | Propriétaire | Lot 0 | Acceptation du Lot 0 ; démarrage du Lot 1 | 15 lignes `{id, kind, source, sha256}` conformes à §2.4, calculées depuis les objets d'un commit identifié, digest recalculé par un tiers distinct |
| 6 | OS pilote (D3) | Propriétaire | Gel du tuple, donc acceptation du Lot 5 si le gel est critère | Gel du tuple pilote et démarrage du Lot 4B. Ni le Lot 0, ni les Lots 1 à 4A, ni le démarrage du Lot 5. D3 ne conditionne l'acceptation du Lot 5 que si le gel du tuple est effectivement un critère d'acceptation de ce lot | Décision datée, limitée au tuple |
| 7 | Premier adapter (D4) | Propriétaire | Lot 5 | Démarrage du Lot 5, puis du Lot 4B. Ni le Lot 0, ni les Lots 1 à 4A | Décision datée, limitée au tuple |
| 8 | Implémenteur désigné (D14) | Propriétaire | Lot 1 | Démarrage du Lot 1, script de digest inclus ; tout lot de code | Rôle, périmètre, dates |
| 9 | Forme de la Normalization (D6) | Implémenteur | Lot 2 | Démarrage du Lot 2, choix consigné au contrat du lot | Comparaison et décision consignées |
| 10 | Format des descripteurs (D7) | Implémenteur | Lot 2, seulement si besoin démontré | Démarrage du Lot 2 si le besoin existe | Besoin concret démontré |
| 11 | Forme et emplacement du Registry (D8) | Propriétaire ou contrat approuvé | Lot 3 | Démarrage du Lot 3 | Schéma proposé et validé |
| 12 | Mainteneur du Registry (D9) | Propriétaire | Lot 3 | Première écriture du Lot 3 | Rôle et séparation |
| 13 | Seuil `FULL` (D10) | Aucune décision nouvelle | Lot 4A / 4B | Rien : application d'un cadre accepté | Cadre R2 `OWNER ACCEPTED — CONDITIONAL` |
| 14 | Autorisation de test fonctionnel (D15) | Propriétaire | Lot 4B | Démarrage du Lot 4B | Tuple, opérations, absence d'activation |
| 15 | Compensation éventuelle (D11) | Propriétaire | Lot 6, si une limitation existe | Acceptation du Lot 6 | Limitation observée et preuve |
| 16 | Gate d'activation (D12) | Propriétaire | Lot 6 | Démarrage du Lot 6 | Procédure et format d'autorisation |
| 17 | Procédure de rollback (D13) | Propriétaire | Lot 6 | Démarrage du Lot 6, pour toute installation ou activation persistante | Procédure testée |
| 18 | C06 validé sur Linux | Administrateur, implémenteur et reviewer | Lot 4B | Toute déclaration `FULL` de la capacité concernée | Run réel avec les neuf preuves |
| 19 | Aucune capacité `FULL` ni conformité OpenCode revendiquée avant preuve | Implémenteur | Tous les lots | Acceptation de chaque lot | Absence de déclaration dans les livrables |
| 20 | Autorisation d'implémentation, lot par lot | Propriétaire | Chaque lot | Démarrage du lot | Décision datée, limitée au lot, au périmètre de fichiers et au tuple |

`IC-X1` : une autorisation d'implémentation est limitée à un lot, un périmètre de fichiers et un tuple. Elle ne s'étend pas au lot suivant.
`IC-X2` : une autorisation d'implémentation n'est pas une autorisation d'activation. `test_authorization_ref` et `activation_authorization_ref` restent distinctes.
`IC-X3` : un lot démarré sans les conditions de démarrage de sa ligne en §5.2 est hors contrat. Son résultat est `BLOCKED`, jamais partiel. Aucune liste globale de prérequis ne remplace cette matrice.
`IC-X4` : l'autorisation de préparer un contrat n'est ni une autorisation d'implémenter, ni une approbation du contrat. Trois actes distincts : préparer, approuver, implémenter.
`IC-X5` : une condition de démarrage ne peut pas être reportée à l'acceptation du même lot. Un report crée une dépendance circulaire et rend la ligne inopposable.
`IC-X6` : l'arbitrage D3/D4 est propriétaire. Une revue qui constate une condition D3 ou D4 exigée avant le Lot 5 signale une violation de §12.2, pas une lecture alternative acceptable.

---

## 12. Décisions propriétaire et jalonnement

### 12.1 Statuts exacts au moment de C8

| Élément | Statut exact | Ce que ce statut n'approuve pas |
|---|---|---|
| Candidate 2 (architecture à cinq composants) | `OWNER APPROVED` (date `NOT VERIFIED`) | Ce contrat, l'implémentation, un adapter |
| Cadre d'applicabilité R2 | `OWNER ACCEPTED — CONDITIONAL` | Aucune exception `N/A` individuelle |
| Plan `implementation-plan.md` R8 | `OWNER APPROVED` (D1) ; le fichier porte encore `PENDING OWNER APPROVAL`, défaut M-1 | Ce contrat, les documents R1/R2, l'implémentation |
| Contrat C1 | `PROPOSED — SUPERSEDED BY C2` ; non approuvé, conservé intact | Rien : il n'est ni approuvé ni applicable |
| Contrat C2 | `PROPOSED — SUPERSEDED BY C3` ; non approuvé, conservé intact | Rien : il n'est ni approuvé ni applicable |
| Contrat C3 | `PROPOSED — SUPERSEDED BY C4` ; non approuvé, conservé intact | Rien : il n'est ni approuvé ni applicable |
| Contrat C4 | `PROPOSED — SUPERSEDED BY C5` ; non approuvé, conservé intact | Rien : il n'est ni approuvé ni applicable |
| Contrat C5 | `PROPOSED — SUPERSEDED BY C6` ; non approuvé, conservé intact | Rien : il n'est ni approuvé ni applicable |
| Contrat C6 | `PROPOSED — SUPERSEDED BY C7` ; non approuvé, conservé intact | Rien : il n'est ni approuvé ni applicable |
| Contrat C7 | `PROPOSED — SUPERSEDED BY C8` ; non approuvé, conservé intact | Rien : il n'est ni approuvé ni applicable |
| Contrat C8 (ce document) | `OWNER APPROVED — A1 APPLIED` (2026-12-10) ; méthode `D5-G` active, D5 `BLOCKED` jusqu'à l'existence du commit | L'implémentation, un lot, un tuple, dans les conditions de §5.2 |
| `requirements.md`, `design.md`, `tasks.md`, `architecture_selection.md` | `PROPOSED — OWNER APPROVAL PENDING` (libellé historique, non modifié) | Aucune approbation par effet indirect |
| Implémentation ECC | Conditions d'ouverture de chaque lot requises ; aucun lot ouvert au 2026-12-10 | Un lot non ouvert |
| Registry, Renderer, Harness, Gate | Non créés, non activés | — |
| Activation d'adapter | `NON AUTORISÉE` | — |
| C06 | `BLOCKED` | Aucune capacité `FULL` |
| C09 | Obligatoire, `N/A` interdit | Aucune exception |
| OpenCode | `NOT TESTED / NONE` | Aucune conformité fonctionnelle |
| Windows | `NOT TESTED` | Aucune equivalence avec Linux |
| R01 | Fermé, non rouvert (approuvée et testée, `IC-T5`) | — |

`IC-D3` : les statuts ci-dessus ne se déduisent pas l'un de l'autre. L'approbation de Candidate 2, l'acceptation conditionnelle de R2 et l'approbation du plan R8 sont trois actes distincts. Aucun n'approuve ce contrat, les documents associés, l'implémentation ou une exception.
`IC-D4` : le libellé `PENDING OWNER APPROVAL` du fichier R8 contredit D1. C'est un défaut documentaire traité par M-1, par une mission documentaire distincte. Il ne rend pas le plan non approuvé ; il rend la documentation incohérente.

### 12.2 Table des décisions et jalons

Une décision figure une seule fois ici. Les sections §5.1, §5.2 et §11 renvoient à cette table ; aucune ne fixe un jalon différent.

| ID | Décision | Responsable | Premier jalon où elle est nécessaire | Nature du blocage | Preuve attendue | Statut |
|---|---|---|---|---|---|---|
| D1 | Approuver le plan R8 | Propriétaire | Lot 0 | Démarrage du Lot 0 | Déclaration datée | `OWNER APPROVED` ; date `NOT VERIFIED` |
| D2 | Confirmer le confinement du workspace | Propriétaire | Lot 0 | Acceptation du Lot 0, puis toute écriture des quatre catégories | Huit points prouvés et datés | `OPEN` |
| D3 | Figer l'OS pilote (Linux x86-64 proposé) | Propriétaire | Gel du tuple, donc acceptation du Lot 5 si le gel est critère | Gel du tuple pilote et démarrage du Lot 4B. Ni Lot 0, ni Lots 1 à 4A, ni démarrage du Lot 5. D3 ne conditionne l'acceptation du Lot 5 que si le gel du tuple est effectivement un critère d'acceptation de ce lot | Décision datée, limitée au tuple | `OPEN` — jalon progressif par arbitrage propriétaire |
| D4 | Choisir le premier adapter (OpenCode proposé) | Propriétaire | Lot 5 | Démarrage du Lot 5, puis du Lot 4B. Ni Lot 0, ni Lots 1 à 4A | Décision datée, limitée au tuple | `OPEN` — jalon progressif par arbitrage propriétaire ; OpenCode `NOT TESTED` |
| D5 | Figer l'inventaire des 15 composants | Propriétaire | Lot 0 | Acceptation du Lot 0 ; démarrage du Lot 1 | 15 lignes `{id, kind, source, sha256}` conformes à §2.4, descripteur lié à un commit, digest recalculé par un tiers | `OPEN` — méthode `D5-G` (A1) ; `BLOCKED` tant qu'aucun commit ne contient les 15 composants |
| D6 | Forme de la Normalization | Implémenteur | Lot 2 | Démarrage du Lot 2, choix consigné au contrat du lot | Comparaison et décision consignées | `OPEN` — choix technique |
| D7 | Format des descripteurs | Implémenteur | Lot 2, seulement si besoin démontré | Démarrage du Lot 2 si le besoin existe | Besoin concret démontré | `OPEN` — conditionnel |
| D8 | Fixer forme et emplacement du Registry | Propriétaire ou contrat approuvé | Lot 3 | Démarrage du Lot 3 | Schéma proposé et validé | `OPEN` |
| D9 | Désigner le mainteneur du Registry | Propriétaire | Lot 3 | Première écriture du Lot 3 | Rôle et séparation | `OPEN` |
| D10 | Appliquer le seuil `FULL` | Aucune décision nouvelle | Lot 4A / 4B | Aucun : application d'un cadre accepté | Cadre R2 déjà accepté | `APPLIQUÉ — aucune décision nouvelle` |
| D11 | Approuver une compensation de permissions | Propriétaire | Lot 6, si une limitation existe | Acceptation du Lot 6 | Limitation observée et preuve | `OPEN` — aucune limitation mesurée à ce jour |
| D12 | Approuver la gate d'activation | Propriétaire | Lot 6 | Démarrage du Lot 6 | Procédure et format d'autorisation | `OPEN` |
| D13 | Approuver la procédure de rollback | Propriétaire | Lot 6 | Démarrage du Lot 6, pour toute installation ou activation persistante | Procédure testée | `OPEN` |
| D14 | Désigner l'implémenteur | Propriétaire | Lot 1 | Démarrage du Lot 1, script de digest inclus | Rôle, périmètre, dates | `OPEN` |
| D15 | Autoriser les tests fonctionnels du Lot 4B | Propriétaire | Lot 4B | Démarrage du Lot 4B | Tuple, opérations, absence d'activation | `OPEN` |
| M-1 | Autoriser la mise à jour des libellés de statut (R8 `PENDING OWNER APPROVAL` → approuvé ; documents R1/R2) | Propriétaire | Aucun jalon d'implémentation | Aucun blocage technique ; bloque la cohérence documentaire | Décision autorisant une mission documentaire distincte | `OPEN` — R8 non modifié par cette mission |

`IC-D1` : D6 et D7 restent des choix techniques bornés au Lot 2. Ils ne sont pas des décisions propriétaires obligatoires.
`IC-D2` : aucune décision n'est demandée avant d'être nécessaire. Une décision listée `OPEN` n'est pas une approbation implicite.
`IC-D5` : D5 est produite pendant le Lot 0 et obligatoire au démarrage du Lot 1. Elle ne peut pas être reportée après le premier inventaire qu'elle conditionne. D14 est obligatoire avant le premier travail de code, y compris le script de digest du Lot 1, et non au premier run. D5 ne fixe pas la formule `core_release_id` : R8 §6 la fixe (§2.4.5).
`IC-D6` : par arbitrage explicite du propriétaire, l'interprétation progressive s'applique. D3 et D4 ne bloquent ni l'acceptation du Lot 0, ni les Lots 1 à 4A. D4 bloque le démarrage du Lot 5. D3 ne bloque pas le démarrage du Lot 5. D3 doit être approuvée avant le gel du tuple pilote et le démarrage du Lot 4B. D3 ne conditionne l'acceptation du Lot 5 que si le gel du tuple est effectivement retenu comme critère d'acceptation de ce lot ; cette condition éventuelle ne devient jamais une condition générale de démarrage. Aucune autre lecture n'est admise.
`IC-D7` : un jalon annoncé ici qui diffère de §5.1, §5.2 ou §11 produit `BLOCKED` en revue. La table §12.2 est la référence unique.

### 12.3 Vérification des corrections de C7, reprises en C8

| # | Constat ou élément de C7 | État dans C8 | Où le vérifier |
|---|---|---|---|
| 1 | Source figée admettant un simple montage `read-only` | Remplacée par l'exigence d'un snapshot à propriété `ro` attachée à l'objet au niveau FS/stockage (ex. Btrfs subvolume `ro`), contrôles d'identité/propriété/absence de voie ordinaire/montages alternatifs ; rejet d'un simple montage `ro`, permissions POSIX ou test d'écriture refusé seuls ; `BLOCKED` si aucun mécanisme équivalent | §2.4.2 (règle 5), §2.4.8 (`IC-P21`), §2.4.9, §2.4.10 |
| 2 | Liaison chemin-descripteur et protection de la copie sans `openat2` ancré ni snapshot final de la copie | Liaison Linux via `openat2` ancré à la racine du snapshot (`RESOLVE_BENEATH`, `RESOLVE_NO_SYMLINKS`, `O_RDONLY`, `O_CLOEXEC`), interdiction de `realpath()` + `open()`, repli composant par composant conditionnel ou `BLOCKED`, API handles sur autres plateformes sans conformité non testée ; copie indépendante sans hard links, `octets lus = octets écrits = taille attendue`, `SHA-256(source) = SHA-256(copie)`, snapshot final de la copie avec propriété `ro` attachée à l'objet, empreintes et manifeste calculés uniquement depuis ce snapshot final, traçabilité des deux snapshots et de leurs identifiants | §2.4.4 (étape 1), §2.4.6 (étape 5), §2.4.8 (`IC-P20`, `IC-P21`), §2.4.9, §2.4.10 |
| 3 | Cohérence D3 de l'arbitrage propriétaire | Maintenue, non modifiée | §3.2, §5.1 (`IC-O11`), §5.2 (`IC-O12`), §7.1, §11, §12.2 (`IC-D6`) |
| 4 | Traçabilité de `IC-P19` (`SUPERSEDED BY IC-P20`) et compte des clauses | `IC-P19` conservée avec le statut `SUPERSEDED BY IC-P20` ; ajout de `IC-P21` active : 92 identifiants IC uniques au registre, 91 clauses actives, 1 clause remplacée (`IC-P19`) | §1.5, §2.4.11, §12.3 |

### 12.4 Vérification des corrections de C6, reprises en C8

| # | Correction apportée en C6 | État dans C8 | Où la vérifier |
|---|---|---|---|
| 1 | Stabilité des sources par copie de release protégée (10 étapes, transfert de propriété, vérification ACL) | Renforcée en C8 : snapshot source immuable à propriété `ro` objet + liaison `openat2` + copie indépendante sans hard links + snapshot final `ro` objet de la copie (12 étapes) | §2.4.8 (`IC-P20`, `IC-P21`), §2.4.9, §2.4.10, §2.4.11 |
| 2 | Nature de la garantie : manifeste décrit les octets de la copie | Maintenue et renforcée : le manifeste décrit les octets du snapshot final en lecture seule de la copie | §2.4.9 |
| 3 | Conditions de refus : sept conditions `BLOCKED` | Maintenues et étendues à douze conditions `BLOCKED` | §2.4.10 |
| 4 | Compte des clauses IC uniques corrigé à 90 | Compte actualisé à C8 : 92 identifiants IC uniques dans le registre (90 de C5 + `IC-P20` + `IC-P21`), 91 clauses actives, 1 clause remplacée (`IC-P19` → `IC-P20`) | §1.5, §2.4.11, §12.3 |
| 5 | `IC-P19` remplacée par `IC-P20`, sans statut explicite dans le registre | `IC-P19` conservée dans le registre avec le statut `SUPERSEDED BY IC-P20`, exigence historique, date de remplacement (C6), clause de remplacement, absence d'obligation active supplémentaire | §1.5, §2.4.11 |

### 12.5 Vérification des corrections de C5, reprises en C8

| # | Correction apportée en C5 | État dans C8 | Où la vérifier |
|---|---|---|---|
| 1 | Validité de `version` : quatre conditions explicites | Maintenue, non modifiée | §2.4.5 (`IC-P18`) |
| 2 | Retrait de l'exigence NFC des cas bloquants | Maintenue, non modifiée | §2.4.7 |
| 3 | Stabilité des sources par fenêtre gelée déclarée | Remplacée par `IC-P20` (C6) et complétée par `IC-P21` (C8) | §2.4.8 (`IC-P20`, `IC-P21`), §2.4.9, §2.4.10, §2.4.11 |

### 12.6 Vérification des corrections de C4, reprises en C8

| # | Correction apportée en C4 | État dans C8 | Où la vérifier |
|---|---|---|---|
| A | Formule `core_release_id` de R8 §6 restaurée mot pour mot | Maintenue ; validité de `version` ajoutée sans changer la formule | §2.4.3, §2.4.5 (`IC-P15`, `IC-P18`) |
| B | Unicité des chemins par comparaison des `(st_dev, st_ino)` | Maintenue ; contrôle effectué sur le snapshot source immuable, jamais sur la copie ; correspondance source ↔ copie prouvée par octets, tailles et SHA-256, jamais par égalité des inodes | §2.4.6 (`IC-P16`), §2.4.8 (`IC-P20`, `IC-P21`) |
| C | Rejet des entrées JSON invalides avant sérialisation | Maintenu ; la forme NFC sort des cas bloquants | §2.4.7 (`IC-P17`) |
| D | Jalonnement D3/D4 : D3 ne bloque pas le démarrage du Lot 5 | Maintenu et harmonisé : D3 conditionne l'acceptation du Lot 5 uniquement si le gel du tuple est effectivement un critère d'acceptation de ce lot ; jamais une condition générale de démarrage | §3.2, §5.1, §5.2, §7.1, §11, §12.2 |

### 12.7 Vérification des corrections de C3, reprises en C8

| # | Correction apportée en C3 | État dans C8 | Où la vérifier |
|---|---|---|---|
| 1 | D5 sans RFC 8785 : digest non reproductible | Maintenue et renforcée : formule `core_release_id` fixée par R8 §6, unicité des chemins, rejet des entrées invalides, snapshot source immuable, liaison `openat2`/handles et snapshot final de la copie | §2.4.1 à §2.4.11, §7.3 règle 14 |
| 2 | D3 et D4 présentées comme bloquant le Lot 0 | Maintenue ; formulation harmonisée : D3 conditionne l'acceptation du Lot 5 uniquement si le gel du tuple est effectivement un critère d'acceptation | §3.2, §5.1, §5.2, §7.1, §11, §12.2, §13 |
| 3 | Statut `PROPOSED — READY FOR FINAL TARGETED REVIEW` conservé jusqu'au 2026-12-10 | Remplacé par `OWNER APPROVED — WITH D5 RESERVATION` (M-1, 2026-12-10) | En-tête, §12.1, Annexe A |

---

## 13. Limites de ce contrat

1. Le contrat est une proposition non approuvée. Il n'ouvre aucun lot.
2. La méthode C06 est conçue, jamais exécutée. Son statut reste `NOT VERIFIED`.
3. Aucun adapter n'est conforme. OpenCode reste `NOT TESTED / NONE`.
4. Aucun Registry, Renderer, Harness ou Gate n'existe.
5. Les 15 identifiants ne sont pas figés : D5 est nécessaire.
6. Le tuple pilote n'est pas approuvé. D4 est nécessaire avant le démarrage du Lot 5. D3 est nécessaire avant le gel du tuple, donc avant le démarrage du Lot 4B et avant toute acceptation du Lot 5 qui retiendrait ce gel comme critère. D3 ne bloque jamais le démarrage du Lot 5. Ni le Lot 0 ni les Lots 1 à 4A n'en dépendent.
7. Le format du Registry reste proposé ; il n'est pas validé.
8. Windows reste `NOT TESTED`.
9. Le rendu Markdown de ce document n'est pas vérifié visuellement.
10. Aucune mesure de performance n'est produite ni revendiquée.
11. La séparation des rôles est déclarative, limitée par la trace disponible.
12. Les dates de décision propriétaire antérieures ne sont pas reconstituées.
13. Les empreintes des 15 composants restent à produire par D5. Aucun identifiant, aucune empreinte et aucun `kind` concret ne sont inventés ici ; la liste close des cinq valeurs de `kind` est fixée par D5 (§2.4.1).
14. La tension de jalonnement P-1 relevée en C2 est tranchée : le propriétaire a explicitement approuvé l'interprétation progressive de D3 et D4, appliquée en §12.2. Aucune pièce écrite distincte de cet arbitrage n'existe dans ce dépôt ; sa date reste `NOT VERIFIED`.
15. Le libellé `PENDING OWNER APPROVAL` du fichier R8 contredit D1. C2 ne le corrige pas : M-1 le traite dans une mission documentaire distincte.
16. C8 corrige exclusivement les deux derniers défauts de D5 identifiés par Copilot à partir de C7 : snapshot source réellement immuable à propriété `ro` attachée à l'objet au niveau du système de fichiers ou du stockage, liaison chemin-descripteur par `openat2` ancré (ou alternative équivalente vérifiable), et snapshot final en lecture seule de la copie de release (§2.4.8–§2.4.10, `IC-P20`, `IC-P21`). Une revue ciblée finale valide cette clôture.
17. La reproductibilité du digest est établie par des règles, pas par un run : aucun manifeste réel n'existe et aucune empreinte n'est calculée. Le vecteur de référence (`IC-P13`) reste à produire au Lot 1.
18. La formule `core_release_id`, la procédure d'unicité des chemins et le rejet des entrées invalides sont des règles écrites, non exécutées : aucun descripteur de release réel n'existe, aucun Store n'est contrôlé et aucun cas invalide n'est joué ici.
19. La procédure de snapshot source immuable, liaison chemin-descripteur (`openat2`/handles), copie indépendante sans hard links et snapshot final de la copie (§2.4.8) est écrite, jamais exécutée : aucun snapshot réel n'a été créé, aucun appel `openat2` n'a été exécuté, aucune copie n'a été produite et aucune écriture concurrente n'a été provoquée ici. La protection contre un administrateur privilégié n'est ni revendiquée ni testée.
20. La forme NFC n'est pas une exigence : elle reste une recommandation de lisibilité sans effet sur le digest. Aucun chemin NFD réel n'a été comparé dans cette mission.
21. L'amendement A1 ne revendique aucune immuabilité physique et ne remplace pas une signature. Il remplace une contrainte d'administration par une contrainte de contenu : l'identité vient du commit, la preuve vient du recalcul. Un acteur qui peut réécrire l'historique reste hors de portée de ces contrôles ; seule la détection est garantie.

---

## Annexe A — Statuts exacts

| Élément | Statut |
|---|---|
| Plan `implementation-plan.md` R8 | `OWNER APPROVED` (D1) ; fichier encore libellé `PENDING OWNER APPROVAL` (M-1) |
| Candidate 2 | `OWNER APPROVED` (date `NOT VERIFIED`) |
| Cadre R2 | `OWNER ACCEPTED — CONDITIONAL` |
| Ce contrat C8 | `OWNER APPROVED — A1 APPLIED` (2026-12-10) ; méthode `D5-G`, D5 `BLOCKED` |
| Contrat C1 | `PROPOSED — SUPERSEDED BY C2` ; conservé intact, non approuvé |
| Contrat C2 | `PROPOSED — SUPERSEDED BY C3` ; conservé intact, non approuvé |
| Contrat C3 | `PROPOSED — SUPERSEDED BY C4` ; conservé intact, non approuvé |
| Contrat C4 | `PROPOSED — SUPERSEDED BY C5` ; conservé intact, non approuvé |
| Contrat C5 | `PROPOSED — SUPERSEDED BY C6` ; conservé intact, non approuvé |
| Contrat C6 | `PROPOSED — SUPERSEDED BY C7` ; conservé intact, non approuvé |
| Contrat C7 | `PROPOSED — SUPERSEDED BY C8` ; conservé intact, non approuvé |
| `requirements.md`, `design.md`, `tasks.md`, `architecture_selection.md` | `PROPOSED — OWNER APPROVAL PENDING` (libellé historique, non modifié) |
| Implémentation ECC | Conditions d'ouverture de chaque lot requises ; aucun lot ouvert au 2026-12-10 |
| Registry / Renderer / Harness | Non créés, non activés |
| Activation d'adapter | `NON AUTORISÉE` |
| C06 | `BLOCKED` |
| C09 | Obligatoire, `N/A` interdit |
| OpenCode | `NOT TESTED / NONE` |
| Windows | `NOT TESTED` |
| R01 | Fermé, non rouvert (approuvée et testée, `IC-T5`) |

## Annexe B — État Git et intégrité

- HEAD au moment de la rédaction : `b763ca1c18160b76ea0683a1e88cfdf45eb1734a`, branche `a4-arena`.
- Fichiers `M` préexistants, non touchés : `agent-exchange/PROJECT-DOCUMENTATION-GOVERNANCE-RESOLUTION-PLAN.md`, `agent-exchange/tool-01/TOOL-01-L3-LOT-2-IMPLEMENTATION-SPEC.md`, `sentinel/README_sentinel_spec.md`, `tests/test_sentinel_baseline.py`.
- Répertoire `agent-exchange/ecc-core-editor-adapters/` non suivi avant et après cette mission.
- Fichiers de cette mission : `ECC-IMPLEMENTATION-CONTRACT-C8.md` créé ; `ECC-IMPLEMENTATION-CONTRACT-C7.md` (C7), `ECC-IMPLEMENTATION-CONTRACT-C6.md` (C6), `ECC-IMPLEMENTATION-CONTRACT-C5.md` (C5), `ECC-IMPLEMENTATION-CONTRACT-C4.md` (C4), `ECC-IMPLEMENTATION-CONTRACT-C3.md` (C3), `ECC-IMPLEMENTATION-CONTRACT-C2.md` (C2) et `ECC-IMPLEMENTATION-CONTRACT.md` (C1) conservés intacts. Aucun document existant modifié.
- SHA-256 d'entrée de C7, vérifié avant la copie : `49b20ff7e6e712ab1aab57b76409ec9f6e5981306cb1a85ced3d170b53c2b0eb` (1 130 lignes, 123 751 octets).
- SHA-256 d'entrée de C6, re-vérifié : `dcafda1b32f4a80ab2192f989a2d0544797ebd10762abef86e898dbd985d8b7c` (1 067 lignes, 114 702 octets).
- SHA-256 d'entrée de C5, re-vérifié : `5c5f982e560f85c4d4c9f1d58dfa5a6bfe64dc0406028a1f85458167dc4dab68` (1 026 lignes, 105 571 octets).
- SHA-256 d'entrée de C4, re-vérifié : `c3dae12f680ec0d62fa548a06834d0e35970fb3b0202884f28f0dd4b8f591bc6` (958 lignes, 95 249 octets).
- SHA-256 d'entrée de C3, re-vérifié : `a530eaeee197dbfb4245a5a7b587aacd5b40a06780950fb454e6d7e95dfdb8fa` (857 lignes, 82 881 octets).
- SHA-256 d'entrée de C2, re-vérifié : `0138a595ae538155b90ef0477682bc8d53c2bdca6fac52566981d39faf30bbab` (758 lignes, 69 536 octets).
- SHA-256 d'entrée de C1, re-vérifié : `7e4c3ba9c6706315b4454e8c6ab3aa2021eb5975e2900a7b9a67a0e36412d919` (659 lignes, 50 920 octets).
- Empreinte d'entrée du plan R8, vérifiée avant rédaction : `a6f08ece5c4dfd1913b0cb9c99fd88efd5f72c93146410f8192a8426c58e0f6d` (944 lignes, 94 220 octets).
- SHA-256 de ce contrat : non auto-référencé ; calculé après écriture et reporté dans le rapport de livraison.
- Aucun `git add`, `commit`, `push`, `reset`, `checkout`, `stash`, `clean`.

## Annexe C — Références R8 et documents liés

| Référence | Emploi dans ce contrat |
|---|---|
| `implementation-plan.md` R8, §2.2 l. 65–81 | Treize invariants, repris mot pour mot (§4.3) |
| `implementation-plan.md` R8, §5 l. 147–176 | Critères du Lot 0 (§7.1, §11) |
| `implementation-plan.md` R8, §5.1 l. 178–199 | Confinement D2 (§8.2) |
| `implementation-plan.md` R8, §6–§12 | Lots et critères (§5, §6, §7.1) |
| `implementation-plan.md` R8, §6 l. 205 | Formule `core_release_id = core:<version>:<sha256 du manifeste>` (§2.4.5) |
| `implementation-plan.md` R8, §11 l. 311–390 | Conditions `FULL`, contrôle mécanique (§7.3) |
| `implementation-plan.md` R8, §13 l. 408–423 | Risques SEC (§8.1) |
| `implementation-plan.md` R8, §14 l. 425–451 | Décisions D1–D15 (§12) |
| RFC 8785 (JSON Canonicalization Scheme, JCS), IETF | Sérialisation canonique et digest du manifeste D5 (§2.4) |
| `implementation-plan.md` R8, §16 l. 464–530 | Rollback et arrêt/reprise (§9) |
| `implementation-plan.md` R8, §17 l. 532–575 | Rôles et revue (§8.4, §10) |
| `implementation-plan.md` R8, Annexe C l. 617–735 | Applicabilité, contrôles, refus (§7.2) |
| `implementation-plan.md` R8, C.2 à C.2.2 l. 737–867 | C06, méthode, preuves, verdicts, limites (§7.4) |
| `implementation-plan.md` R8, Annexe D l. 869–904 | Format du run result (§8.3) |
| `implementation-plan.md` R8, Annexe E l. 906–942 | Interfaces (§4.2) |
| `ECC-ADAPTER-CONTRACT.md` §7.1 | Profil d'applicabilité R2 |
| `ECC-CORE-ARCHITECTURE.md` §2, §4.6 | Inventaire de 15 composants, propriété des données |
| `design.md` §5.5 | Protocole d'activation fail-closed |
| `docs/MASTER-REFERENCE.md` §4, §5, §11 | Règles produit, DEC-05, T23-B, procédure de vérification |

---

**Déclaration finale.** Aucune implémentation n'a été commencée. Aucun code, Core, adapter, Registry, Renderer ou Harness n'a été créé. Aucune intégration n'a été activée. Aucun commit ni push n'a été effectué. Aucun document normatif existant n'a été modifié. Ce contrat est approuvé et révisé par l'amendement A1 ; l'implémentation reste soumise aux conditions d'ouverture de chaque lot, et il ne lève ni le statut `BLOCKED` de C06, ni l'absence de preuve de conformité d'OpenCode.

*Contrat C8, révisé par l'amendement A1. Statut : `OWNER APPROVED — A1 APPLIED` (2026-12-10). Méthode D5 : `D5-G` (commit Git) ; D5 : `BLOCKED` tant qu'aucun commit ne contient `sxag/core/`. Implémentation : soumise aux conditions d'ouverture de chaque lot ; aucun lot ouvert. C06 : `BLOCKED`. Aucune capacité `FULL` revendiquée. Aucune immuabilité physique revendiquée. Révision précédente (C8 avant A1) : SHA-256 `d51286c41f83e4c9720ef27e05aef07cc77e1c6fdd78d391867507712870ad02`.*
