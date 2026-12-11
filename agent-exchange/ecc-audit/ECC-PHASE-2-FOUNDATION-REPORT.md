# ECC Phase 2 — Rapport de fondation (L0 et L1)

**Date :** 2026-12-05
**Périmètre autorisé :** L0 (fondation) et L1 (première adaptation). **L2 à L6 non démarrés.**
**Environnement de travail :** `~/sandbox/ECC-SentinelX` (hors dépôt SentinelX).
**Référence amont :** `~/sandbox/ECC-upstream`, commit `4adeee6732a12d1540f49a4d50a38ce8c97f9a53`, version 2.2.3 — non modifié.
**Statut :** livré pour revue du propriétaire. Aucune acceptation prononcée par l'agent.

---

## 1. Résumé

Le lot L0 est complet : le répertoire indépendant existe, porte la licence MIT d'origine et
un `NOTICE.md` rattachant chaque fichier dérivé à un commit amont précis, et il fixe par
écrit les règles de conformité avec la gouvernance SentinelX.

Le lot L1 est complet : le skill `verification-loop` a été réécrit pour SentinelX (Python,
lecture seule, procédure §11, vocabulaire PASS/FAIL/NOT PERFORMED, suppression de tout
automatisme), et un modèle de rapport de vérification a été créé.

Rien n'a été installé, exécuté, copié dans le dépôt principal, ni commité. Aucun agent,
hook, plugin, serveur MCP ni installateur d'ECC n'est présent.

---

## 2. Lot L0 — Fondation

### 2.1 Actions réalisées

| # | Action | Preuve |
|---|---|---|
| 1 | Vérification que `~/sandbox/ECC-SentinelX` n'existait pas avant création | `[ -e ~/sandbox/ECC-SentinelX ]` → `ABSENT` |
| 2 | Création de l'arborescence (`skills/`, `templates/`, `docs/`, `reports/`) | `find ~/sandbox/ECC-SentinelX` |
| 3 | Copie de `LICENSE` depuis le clone amont, sans modification | sha256 identique de part et d'autre |
| 4 | Rédaction de `NOTICE.md` : dépôt, commit, version, date, licence, tableau des dérivés, exclusions | fichier présent, 51 lignes |
| 5 | Rédaction de `SENTINELX-COMPLIANCE.md` : règles §4, interdits, rôles, preuve, §11 | fichier présent, 91 lignes |
| 6 | Rédaction de `README.md` : objet, non-objectifs, structure, règles d'usage | fichier présent, 87 lignes |

### 2.2 Licence et provenance

| Élément | Valeur constatée |
|---|---|
| Licence amont | MIT — `Copyright (c) 2026 Affaan Mustafa` |
| sha256 `LICENSE` amont | `326146379f01bb137c0a5d3c54770c1aa31076705c8b88a7f6b26a460f6221b2` |
| sha256 `LICENSE` ECC-SentinelX | identique (octet pour octet) |
| Commit épinglé | `4adeee6732a12d1540f49a4d50a38ce8c97f9a53` (2026-11-19) |
| Version amont | 2.2.3 |

Le commit est épinglé dans `NOTICE.md` et rappelé dans l'en-tête du skill adapté
(`metadata.origin_commit`), de sorte qu'un composant isolé reste traçable même sorti du
répertoire.

### 2.3 Règles de conformité établies

`SENTINELX-COMPLIANCE.md` couvre :

- la table des 8 règles non négociables de `docs/MASTER-REFERENCE.md` §4 et leur
  conséquence opérationnelle pour un composant ECC ;
- les interdits absolus (installation, hooks, plugins, MCP, configuration, services,
  Git mutante, secrets, réseau spontané, décision autonome) ;
- la séparation des rôles (l'implémenteur ne signe pas sa livraison) ;
- la preuve obligatoire et le vocabulaire PASS / FAIL / NOT PERFORMED / NOT APPLICABLE ;
- le contrôle d'impact documentaire ;
- la procédure de validation §11 (`HOME` isolé, `umask 022`) ;
- la contrainte d'environnement constatée (`pytest` seul, `ruff`/`mypy`/`pylint` absents).

### 2.4 Absence d'installation et d'exécution du runtime ECC

| Contrôle | Résultat |
|---|---|
| `pip` / `npm` / `npx` / `uv` exécuté | non |
| `install.sh` / `install.ps1` exécuté | non |
| Hook, plugin, MCP chargé | non |
| `node_modules` créé | non |
| Fichier d'ECC copié hors périmètre | non (seul `LICENSE` et le skill `verification-loop`, explicitement sélectionnés) |

---

## 3. Lot L1 — Adaptation de `verification-loop`

### 3.1 Source et nature de l'adaptation

Source : `skills/verification-loop/SKILL.md` (commit épinglé), 3 972 octets.
Résultat : `skills/verification-loop/SKILL.md`, 233 lignes, 10 519 octets.
Réécriture complète, pas une copie : la structure de phases est conservée, le contenu est
remplacé.

### 3.2 Écarts par rapport à l'original, et leur raison

| Élément de l'original ECC | Traitement | Raison |
|---|---|---|
| `npm run build`, `pnpm build` | supprimé | SentinelX est un outil Python sans étape de build |
| `npx --no-install tsc`, `pyright .` | remplacé par `mypy` si présent, sinon `NOT PERFORMED` | `npx` interdit ; `tsc`/`pyright` sans objet ; `mypy` absent du venv |
| `ruff check .` | conditionnel, **sans** `--fix` | `ruff` absent ; installation interdite ; `--fix` écrirait dans le dépôt |
| `npm run test -- --coverage`, seuil 80 % | remplacé par la procédure §11 du projet | la politique de test appartient à SentinelX |
| `grep "sk-"` / `api_key` sur tout le dépôt | restreint au **diff** | évite le bruit et toute lecture inutile |
| `git diff HEAD~1 --name-only` | `git status` + `git diff` relatifs au commit de départ consigné | ne suppose pas un historique linéaire |
| « Fix critical ones before continuing » | supprimé : constat seulement | aucune correction sans décision du propriétaire |
| « Continuous Mode » (`/verify` toutes les 15 min) | supprimé | interdiction de tout automatisme et de toute planification |
| « Integration with Hooks » | supprimé | les hooks sont interdits |
| cible « Claude Code / PR » | cible « dépôt SentinelX / revue indépendante » | le flux SentinelX n'utilise ni l'un ni l'autre |
| — (ajout) | mode lecture seule, invariants §4, `HOME` isolé, `umask 022`, `NOT PERFORMED`, section « écarts assumés » | conformité §4 et §11, traçabilité de l'adaptation |

### 3.3 Suppression des automatismes et directives dangereuses

| Automatisme / directive présent dans l'original | Statut |
|---|---|
| Correction automatique (« fix before continuing ») | supprimé |
| Vérification périodique en boucle | supprimé |
| Intégration de hooks (exécution à chaque édition) | supprimé |
| `npx` (téléchargement implicite de paquets) | supprimé |
| Commande de build modifiant l'arbre | supprimé |
| Lecture large du dépôt à la recherche de secrets | restreinte au diff |
| Installation d'outil manquant | remplacée par `NOT PERFORMED` |

Aucune instruction du skill n'autorise une action non approuvée : le skill décrit des
commandes de constat, et rappelle en tête de chaque phase ce qu'il est interdit de faire.

### 3.4 Compatibilité avec les méthodes SentinelX

| Règle SentinelX | Traduction dans le skill | Vérifié |
|---|---|---|
| §4.1 `ZERO print()` hors logger | grep dédié, occurrences qualifiées | oui (présent) |
| §4.2 `ZERO import sqlite3` hors `core/database.py` | grep dédié | oui |
| §4.3 `ZERO risk_score` hors `core/risk_scorer.py` | grep dédié | oui |
| §4.4 confirmation avant action réseau | contrôle explicite en phase 5 | oui |
| §4.6 typage complet | lecture de diff imposée si `mypy` absent | oui |
| §11 procédure de validation | commande recopiée à l'identique | oui |
| §12 autorité du propriétaire | « ne conclut pas à l'acceptation » | oui |

### 3.5 Modèle de rapport de vérification

`templates/VERIFICATION-REPORT-TEMPLATE.md` (103 lignes) impose : identification et commit,
préconditions Git, tableau des phases avec statut et preuve, **commandes exactes avec code
de sortie**, tableau des constats avec qualification vérifié/déclaré/non vérifié, contrôle
de conformité (installation, écritures, Git, secrets, réseau, décision, test neutralisé),
impact documentaire, **limites explicites**, statut et suite. Il interdit en tête toute
inscription de secret.

---

## 4. Fichiers créés

Tous sous `~/sandbox/ECC-SentinelX`. Aucun fichier existant n'a été modifié.

| Fichier | Lignes | Octets | sha256 (12 premiers) |
|---|---|---|---|
| `LICENSE` | — | 1 071 | `326146379f01` |
| `NOTICE.md` | 51 | 2 808 | `4c84aa007013` |
| `README.md` | 87 | 4 379 | `fbee8314c45f` |
| `SENTINELX-COMPLIANCE.md` | 91 | 4 812 | `065789bcd31b` |
| `skills/verification-loop/SKILL.md` | 233 | 10 519 | `01d0aeaad8ba` |
| `templates/VERIFICATION-REPORT-TEMPLATE.md` | 103 | 3 850 | `24eadce3d720` |
| `reports/ECC-PHASE-2-FOUNDATION-REPORT.md` | ce fichier | — | — |
| `reports/OPENCODE-PROVIDER-MODEL-ASSESSMENT.md` | 540 | 39 927 | `6610747a6a6e` |

Les fichiers vides de structure (`docs/`) sont réservés aux traces de revue ; aucun contenu
n'y a été écrit.

---

## 5. Vérifications effectuées

| Vérification | Commande | Résultat |
|---|---|---|
| Licence identique à l'amont | `sha256sum` sur les deux `LICENSE` | identique |
| Aucun motif interdit en position d'instruction | `grep -rn -e 'npx ' -e 'curl \| sh' -e 'compileall' -e '--fix'` | 6 occurrences, **toutes** des interdictions ou des descriptions d'écart (fichiers `SENTINELX-COMPLIANCE.md:26`, `SKILL.md:38,39,40,224,225`) |
| Vocabulaire `NOT PERFORMED` présent | `grep -c` | 13 occurrences dans le skill |
| Procédure §11 présente | `grep -c 'umask 022'` | 3 occurrences ; `HOME=` 2 occurrences |
| Mode lecture seule rappelé | `grep -c 'lecture seule'` | 4 occurrences |
| Aucune commande Git mutante prescrite | inspection des blocs de code du skill | seuls `status`, `diff`, `rev-parse`, `log`, `show` |
| Aucun secret dans les livrables | recherche manuelle des motifs de clé | aucun (les clés OpenCode n'ont jamais été affichées ni recopiées) |
| Dépôt SentinelX non modifié par cette phase | `git status --porcelain` | seuls ajouts non suivis dans `agent-exchange/ecc-audit/` ; aucun fichier suivi modifié par cette phase |

**Ce qui n'a pas été vérifié :** le skill n'a pas été appliqué à un vrai lot SentinelX. Il
n'existe donc aucune preuve d'exécution de bout en bout ; sa validité opérationnelle reste
à démontrer sur le premier lot qui l'utilisera.

---

## 6. Difficultés et réserves

### 6.1 Réserves

1. **Le skill n'est pas exercé.** Il est cohérent sur le papier, mais aucun lot réel ne l'a
   traversé. La première utilisation doit être traitée comme un test de la procédure, avec
   consignation des frictions.
2. **Le typage et le lint sont structurellement absents** (`mypy`, `ruff`, `pylint` non
   installés, installation interdite). Deux phases sur sept seront donc presque toujours
   `NOT PERFORMED` ; la revue de diff porte seule la charge. C'est un appauvrissement réel
   par rapport à l'original ECC, assumé et documenté.
3. **Le seuil de couverture de 80 % de l'original a été abandonné** : SentinelX n'a pas de
   politique de couverture écrite. En inventer une aurait créé une règle non approuvée.
4. **La frontière « vérification » / « revue indépendante »** est décrite mais pas outillée :
   rien n'empêche techniquement un agent de remplir lui-même le rapport et de le présenter
   comme une revue. Cela reste une règle de gouvernance, contrôlée par le propriétaire.
5. **`docs/` est vide** : aucune trace de revue, aucune décision consignée. C'est volontaire
   en l'absence de décision du propriétaire.

### 6.2 Difficultés rencontrées

- **Localisation de la configuration OpenCode** : la recherche récursive sur `$HOME` a
  dépassé le délai imparti (arborescence très volumineuse). Résolu par vérification de
  chemins candidats explicites, qui a trouvé `~/.config/opencode/opencode.json` du premier
  coup. Aucun scan réseau, aucune exploration hors des chemins attendus.
- **Extraction sans exposer de secret** : le fichier contient 12 clés en clair. L'extraction
  a été faite par script avec masquage par nom de clé **et** par forme de valeur, et les
  URLs réduites à `schéma://hôte`. Aucune clé n'est apparue dans une sortie, un rapport ou
  ce document.
- **Vérification documentaire** : les 59 identifiants de modèle correspondent à des modèles
  réels chez leurs éditeurs, mais **aucun n'est joint directement** : les 12 fournisseurs
  sont des passerelles. La vérification distingue donc systématiquement ce que dit
  l'éditeur et ce que déclare la configuration.
- **Deux modèles par défaut non résolus** : `opencode/deepseek-v4.1-flash-free` et
  `opencode/mimo-v2.6-flash-free` référencent un fournisseur absent du fichier. Non
  élucidable sans exécution, donc classé non confirmé.

---

## 7. Ce qui n'a pas été fait

| Élément | Raison |
|---|---|
| L2 à L6 (`python-reviewer`, `security-reviewer`, `security-review`, `tdd-workflow`, `build-error-resolver`, `planner`, `architect`, `code-reviewer`) | non autorisé avant revue du propriétaire |
| Installation d'ECC, d'un plugin, d'un hook, d'un MCP, d'une dépendance | interdit |
| Modification de `opencode.json`, des credentials ou des variables d'environnement | interdit |
| Appel API réel, test d'authentification, requête payante | interdit |
| Commit, push, reset, checkout, stash | interdit |
| Modification d'un fichier suivi de SentinelX | interdit |
| Lancement d'agents autonomes supplémentaires | interdit |

---

## 8. Demande de décision

Le propriétaire est invité à statuer sur :

1. **Validation du lot L1** : le skill adapté et le modèle de rapport sont-ils conformes, ou
   faut-il ajuster le périmètre des phases (notamment remplacer le typage/lint absents par
   un contrôle supplémentaire) ?
2. **Emplacement définitif** de `ECC-SentinelX` : `~/sandbox/ECC-SentinelX` convient-il, ou
   le déplacer avant que du contenu ne s'y accumule ?
3. **Ouverture de L2** (agents de revue) et ordre des composants.
4. **Export des rapports** : conserver la copie dans `agent-exchange/ecc-audit/` du dépôt
   SentinelX, ou la retirer pour respecter strictement le confinement hors dépôt ?

Aucune de ces décisions n'a été prise par l'agent. La Phase 2 n'est pas déclarée achevée :
elle est **livrée pour revue**.
