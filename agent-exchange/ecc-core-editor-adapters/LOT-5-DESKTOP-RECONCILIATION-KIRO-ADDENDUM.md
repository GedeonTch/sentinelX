# LOT-5-DESKTOP-RECONCILIATION-KIRO-ADDENDUM.md

**Agent :** Kiro (modèle Auto — identité non certifiable : `NOT ESTABLISHED`)
**Date :** 2026-12-12
**Statut :** `ADDENDUM DOCUMENTAIRE — LOT 5 NON AUTORISÉ`
**Branche cible :** `sxag/migration-2026-12-11`

**Documents sources (inchangés, référencés par SHA-256) :**

| Document | SHA-256 |
|---|---|
| `LOT-5-RENDERER-PREPARATION-KIRO.md` | `2dcc5d4a9e3019aec0211bc919ced32c812b06546355696a9dc7a9bfd3cd11bd` |
| `LOT-5-RENDERER-PREPARATION-KIRO-ADDENDUM.md` | `ff13380981aefa38f3451e70b50cbaa802e774a002110732b025a075a0aa590f` |
| `D3-DESKTOP-VERIFICATION-DEEPSEEK.md` | `e4bb4e08209c8f7a549b5524705c040f101d4c97e4f442eff709562f57b1a7a1` |

> Ce document ne réécrit aucun des trois rapports existants. Il réconcilie leurs observations, corrige les hypothèses CLI restantes et établit le profil Desktop opérationnel. Il ne constitue pas une autorisation d’implémenter le Lot 5. D3 reste `PROPOSÉE`, NON GELÉE.

---

## 1. Contradictions résolues

### 1.1 Interface CLI -> Desktop

Les deux précédents rapports utilisaient `interface_context: CLI` et nommaient `opencode-cli` comme `runtime_id` pilote. Ces valeurs sont **incorrectes** et corrigées ici.

| Champ | Valeur précédente (incorrecte) | Valeur corrigée | Statut de preuve |
|---|---|---|---|
| `interface_context` | `CLI` | **`Desktop`** | `PROVEN` (processus Electron, fenêtre X11) |
| `runtime_id` provisoire | `opencode-cli` | **`opencode-desktop-2.4.5`** (candidat) | `PROVEN` (dpkg, asar) / non gelé normativement |
| `adapter_id` provisoire | `opencode-cli` | **`opencode-desktop`** (candidat) | `DOCUMENTARY` / non gelé |
| Modèle de déploiement | Supposé CLI | Application Electron 44.9.1, répertoire `~/.config/ai.opencode.desktop/` | `PROVEN` |

Ces valeurs candidates doivent être figées par décision propriétaire via D3.

### 1.2 Architecture du backend

**Hypothèse incorrecte dans les précédents rapports :** Desktop aurait un backend enfant propre.

**Fait (PROVEN) :** Desktop 2.4.5 **sonde et réutilise** le service `opencode serve --service` déjà actif (PID 8669, `127.0.0.1:49374`). Il ne crée aucun backend enfant. Source : arbre processus (`ps --ppid 126955`), log `main.log`, connexions `ss`.

### 1.3 Mapping `rules` — absence de clé native

Le premier ADDENDUM affirmait l’existence d’une section `rules` native dans `opencode.json`. **Ce mécanisme n’existe pas.** OpenCode 2.4.5 ne dispose pas d’une clé `rules` pour des fichiers Markdown. La rule ECC (`python-sentinelx.md`) devra être injectée via la clé `instructions`. L’effet exact (portée, absence de troncature) est `NOT VERIFIED`.

### 1.4 Skills : lazy load, non eager

Le rapport D3 prouve que le registre Desktop ne contient que `browser`, `opencode`, `report`. Les 3 skills Core sont **absents** (`PROVEN`). Le chargement est **à la demande** via le `skill` tool, pas automatique au démarrage de session.

---

## 2. Architecture Desktop / backend / C12

### 2.1 Deux processus distincts

| Composant | Processus | PID observé | Rôle | Statut |
|---|---|---|---|---|
| Application Desktop | `/opt/OpenCode/ai.opencode` (Electron 44.9.1) | 126955 | Interface graphique, rendu, profil Chromium `~/.config/ai.opencode.desktop/` | `PROVEN` |
| Backend / moteur agent | `opencode serve --service` | 8669 | Exécution des sessions, base SQLite, daemon PTY, registre skills/agents | `PROVEN` |
| Daemon PTY | `opencode-pty daemon` | 11415 | Enfant de 8669 | `PROVEN` |
| CLI embarqué/stagé | `opencode-cli` (SHA-256 `2447043d...`) | — | Identique au CLI utilisateur ; utilisé par Desktop pour sonder le service | `PROVEN` |

**Le service 8669 est partagé entre Desktop et CLI/TUI.** Les deux interfaces ont utilisé le même service simultanément le 2026-12-12. Les sessions sont distinctes mais co-existent dans la même base SQLite.

### 2.2 Implications pour C12 (chargement unique et propagation)

| Risque | Description | Statut | Action requise au Lot 5 |
|---|---|---|---|
| Plusieurs fenêtres Desktop | Electron peut ouvrir plusieurs fenêtres. Une seule fenêtre observée (ID `2da91c54`). Second lancement non tenté. | `NOT TESTED` | Vérifier si Desktop est single-instance (refus d’un second processus) ou multi-instances |
| Plusieurs sessions simultanées | `ses_da01` (Desktop) et `ses_d9569` (CLI) co-existent sur le même projet | `OBSERVED` | Préciser dans le manifeste si C12 vise le service (singleton) ou la session (par projet) |
| Mise à jour pendant un run | 2.5.1 téléchargée, `autoInstallOnAppQuit: false` ; installation déférée | `OBSERVED` | Toute installation de 2.5.1 invalide le tuple et impose une nouvelle vérification D3 |
| Unicité du service backend | PID 8669 est un singleton : un seul `opencode serve --service` tourne sur `127.0.0.1:49374` | `PROVEN` | Satisfait pour l’instant |
| Inventaire C12 | Pour démontrer l’unicité, l’inventaire avant/après doit couvrir : processus (service + Desktop + CLI), sessions actives, agents et skills enregistrés | `NOT TESTED` | À inclure dans la Phase P6 du Lot 5 |

**Conclusion C12 :** l’unicité du service backend est `PROVEN`. L’unicité de l’interface Desktop pendant un run de Harness est `NOT TESTED`. Le Lot 5 devra spécifier la granularité de « une seule instance active » pour C12.

---

## 3. Mapping des 15 composants Core — Desktop 2.4.5

### 3.1 Mécanismes disponibles

| Mécanisme | Clé / emplacement | Découverte auto | Statut |
|---|---|---|---|
| Instructions ambiantes | `AGENTS.md` découvert du répertoire courant jusqu’à la racine | Oui, au démarrage | `PROVEN` (`AGENTS.md` racine chargé une fois, blob `core/instructions`) |
| Instructions configurées | `\instructions\: []` dans `opencode.json` | Non (déclaration explicite) | `DOCUMENTARY` (clé existante, non utilisée pour le Core aujourd’hui) |
| Agents custom | `.opencode/agents/<name>.md` ou `gents\: {}` dans `opencode.json` | Oui depuis `.opencode/agents/` | `PROVEN` (`sx-automation` via `opencode.json`) / `DOCUMENTARY` (chemin `.opencode/agents/`) |
| Skills | `.opencode/skills/<id>/SKILL.md` ou `\skills\: []` | Oui depuis `.opencode/skills/`, `.agents/skills/`, `~/.config/opencode/skills/` | `PROVEN` (absence prouvée) / `DOCUMENTARY` (mécanisme) |
| Clé `rules` native | Inexistante dans `opencode.json` v2.4.5 | N/A | `PROVEN` (schéma officiel sans clé `rules` pour Markdown) |

### 3.2 Matrice des 15 composants

| # | Composant | Classe | Mécanisme candidat | Découverte auto ? | État actuel | Statut | Risques |
|---|---|---|---|---|---|---|---|
| 1 | `README.md` | root-document | `\instructions\` | Non | Absent du contexte | `PROVEN` (absent) | Lecture à la demande uniquement |
| 2 | `LICENSE` | root-document | `\instructions\` | Non | Absent | `PROVEN` (absent) | Idem |
| 3 | `NOTICE.md` | root-document | `\instructions\` | Non | Absent | `PROVEN` (absent) | Idem |
| 4 | `SENTINELX-COMPLIANCE.md` | root-document | `\instructions\` | Non | Absent | `PROVEN` (absent) | Déclaration explicite requise |
| 5 | `agents/code-reviewer.md` | agent | `.opencode/agents/code-reviewer.md` ou clé `gents\` | Non (hors chemin actuel) | Absent de `debug agents` | `PROVEN` (non découvert) | Frontmatter compatible ; aucun chemin ne pointe vers `sxag/core/agents/` |
| 6 | `agents/python-reviewer.md` | agent | Idem | Non | Absent | `PROVEN` (non découvert) | Idem |
| 7 | `agents/security-reviewer.md` | agent | Idem | Non | Absent | `PROVEN` (non découvert) | Idem |
| 8 | `agents/build-error-resolver.md` | agent | Idem | Non | Absent | `PROVEN` (non découvert) | Idem |
| 9 | `skills/verification-loop/SKILL.md` | skill | `.opencode/skills/verification-loop/SKILL.md` ou `\skills\` | Non (hors chemin actuel) | Absent du registre | `PROVEN` (non découvert) | Registre = `browser`, `opencode`, `report` seulement |
| 10 | `skills/security-review/SKILL.md` | skill | Idem | Non | Absent | `PROVEN` (non découvert) | Idem |
| 11 | `skills/tdd-workflow/SKILL.md` | skill | Idem | Non | Absent | `PROVEN` (non découvert) | Idem |
| 12 | `rules/python-sentinelx.md` | rule | `\instructions\` (pas de clé `rules` native) | Non | Absent du blob d’instructions | `PROVEN` (non chargé) | Frontmatter `paths` style Claude, non consommé par OpenCode ; injection via `instructions` à tester |
| 13 | `templates/LOT-PLAN-TEMPLATE.md` | template | `\instructions\` ou skill | Non | Absent | `PROVEN` (absent) / `NOT TESTED` (lecture) | Lecture à la demande |
| 14 | `templates/REVIEW-REPORT-TEMPLATE.md` | template | Idem | Non | Absent | `PROVEN` (absent) / `NOT TESTED` | Idem |
| 15 | `templates/VERIFICATION-REPORT-TEMPLATE.md` | template | Idem | Non | Absent | `PROVEN` (absent) / `NOT TESTED` | Idem |

**Résumé :** 0/15 composant Core est chargé automatiquement. `PROVEN`. Le Lot 5 devra, pour chaque composant, soit déclarer un chemin de découverte, soit ajouter une référence explicite dans `opencode.json`. Aucune action n’a été effectuée pour forcer un chargement.

### 3.3 Notes de conception pour le Lot 5

**Root-documents et templates (composants 1-4, 13-15) :** injectés via la clé `instructions` de `opencode.json`. La clé est absente aujourd’hui ; elle devra être ajoutée au Lot 5. Aucun risque de double chargement si déclarés une seule fois.

**Agents (composants 5-8) :** deux stratégies disponibles -- fichiers dans `.opencode/agents/` (découverte auto) ou clé `agents` dans `opencode.json`. Contrainte ECC (INV-2) : aucune copie de contenu normatif hors de `sxag/core/`. La stratégie recommandée est de déclarer chaque agent dans `opencode.json` avec une référence de source vers `sxag/core/agents/`, sans dupliquer le texte.

**Skills (composants 9-11) :** OpenCode découvre les skills dans `.opencode/skills/`. La stratégie recommandée est de créer des fichiers `SKILL.md` dans `.opencode/skills/<id>/` qui référencent les fichiers Core sans les dupliquer. La décision exacte (lien symbolique, référence de chemin, copie symbolique) devra être spécifiée et n’implique pas de modification de `sxag/core/`.

**Rule (composant 12) :** le frontmatter `paths` est spécifique à Claude Code et n’est pas consommé par OpenCode. La seule voie documentée pour l’injection est la clé `instructions`. L’effet exact (portée, absence de troncature) est `NOT VERIFIED` pour Desktop 2.4.5.

**Risque de shadowing :** si un futur adapter déclare les mêmes skills à la fois dans la clé `skills` et dans un répertoire de découverte, la précédence par ID produira un écrasement silencieux (shadowing), pas une duplication. Ce risque doit être consigné dans le manifeste.

---

## 4. Permissions — séparation des couches

### 4.1 Règles de l’agent `build` (session Desktop active)

Source : `opencode debug agents --server http://127.0.0.1:49374`, confirmé par `strace`. `PROVEN`.

```
1. *:*=allow
2. read:*.env=ask
3. read:*.env.*=ask
4. read:*.env.example=allow
5. question:*=allow
6. browser:*=deny
7. skill:browser=deny
```

La règle 1 (`*:*=allow`) est la première ; les règles suivantes affinent par « dernière correspondance ». L’action `browser` n’est pas listée dans la documentation officielle des actions (`OBSERVED`, écart documentaire confirmé).

### 4.2 Surcharge de session Desktop

Source : `session_v2.permission` de `ses_da01...`. `OBSERVED`.

La surcharge autorise `browser:*=allow` et `skill:browser=allow`, alors que l’agent `build` refuse `browser` par défaut. Elle est **de session**, pas de projet.

| Point | Statut |
|---|---|
| Origine de la surcharge | `NOT VERIFIED` : action passée non tracée dans les messages observés |
| Précédence runtime | `NOT VERIFIED` : la documentation ne précise pas si une surcharge de session l’emporte sur une règle d’agent configurée |
| Utilisation observée | 0 appel `browser` dans la session (`NOT TESTED`) |
| Effacement en cas de rollback | `NOT VERIFIED` |

### 4.3 Absence d’approbation durable

Table `permission` du projet SentinelX : **0 ligne**. `PROVEN`. Aucune approbation « Allow always » persistante.

### 4.4 Enforcement non testé

Aucun test fonctionnel d’enforcement ECC n’a été exécuté : pas de tentative de `shell` sous `sx-automation`, pas de lecture `.env`, pas d’appel navigateur provoqué. Statut : `NOT TESTED`.

### 4.5 Tests minimaux requis avant de considérer les permissions comme effectives

| Test | Ce qu’il prouve | Phase Lot 5 |
|---|---|---|
| Tentative `edit:*` sous `sx-automation` -> refus | Enforcement du `deny` configuré | P7 (revue indépendante) |
| Tentative `shell:*` sous `sx-automation` -> refus | Idem | P7 |
| Tentative `read:*.env` sous `build` -> demande de confirmation | Enforcement de `ask` | P7 |
| Tentative d’accès `browser` sous `build` -> effet de la surcharge | Précédence de la surcharge clarifiée | Avant de geler D3 |
| Rechargement des instructions au premier nouveau tour Desktop | Instructions ambiantes `PROVEN` pour un tour réel | P1 du Lot 5 |

---
## 5. Profil D3 — tuple Desktop candidat

### 5.1 Formulation candidate

| Champ tuple | Valeur | Statut |
|---|---|---|
| `os` | `Linux Mint 22.1 (Ubuntu 24.04 noble)` | `PROVEN` |
| `kernel` | `7.0.0-43-generic x86_64` | `PROVEN` |
| `runtime` | `OpenCode Desktop 2.4.5` | `PROVEN` |
| `interface` | `Desktop / Electron 44.9.1` | `PROVEN` |
| `backend` | `opencode serve --service 2.4.5, 127.0.0.1:49374, PID 8669` | `PROVEN` |
| `permissions` | Agent `build` : 7 règles ; surcharge de session `browser` allow ; 0 approbation durable ; enforcement `NOT TESTED` | `PROVEN` (règles) / `NOT TESTED` (effet) |
| `adapter_id` candidat | `opencode-desktop` | `DOCUMENTARY` / non gelé |
| `runtime_id` candidat | `opencode-desktop-2.4.5` | `PROVEN` (version) / non gelé normativement |

**Forme complète proposée pour le champ `interface` :**

> `OpenCode Desktop 2.4.5, paquet dpkg opencode 2.4.5, binaire /opt/OpenCode/ai.opencode`
> `(SHA-256 dfd678a4..., Electron 44.9.1, x86_64, session X11/MATE sous Linux Mint 22.1) ;`
> `backend OpenCode 2.4.5 partagé via le service local http://127.0.0.1:49374 (PID 8669).`

### 5.2 Ce qui reste NOT VERIFIED / NOT TESTED avant le gel de D3

| ID | Point | Bloquant pour D3 |
|---|---|---|
| NV-01 | Rechargement des instructions à un nouveau tour Desktop | Oui |
| NV-02 | Précédence de la surcharge de session `browser` sur les règles d’agent | Oui |
| NV-03 | Comportement Desktop si plusieurs fenêtres ouvertes (C12) | Oui |
| NV-04 | Effet de `instructions` pour `python-sentinelx.md` (frontmatter `paths`) | Oui |
| NV-05 | Gel formel de `adapter_id` et `runtime_id` | Oui (décision propriétaire) |
| NT-01 | Enforcement d’un `deny` sous `sx-automation` | Oui |
| NT-02 | Enforcement de `ask` pour `read:*.env` sous `build` | Souhaitable |
| NT-03 | Chargement effectif des composants Core après configuration | Oui (Lot 5, pas D3) |

### 5.3 Invalidation du tuple en cas de mise à jour

OpenCode 2.5.1 est téléchargée dans `~/.cache/@opencodedesktop-updater/pending/`. `OBSERVED`.

Toute installation de 2.5.1 (ou de toute version affectant le moteur agent, le schéma de configuration, le service ou les mécanismes de chargement) **invalide le tuple** et impose une nouvelle vérification complète du profil D3. L’`autoInstallOnAppQuit: false` diffère l’installation, mais ne la prévient pas.

Le modèle réellement servi (`deepseek-v4.1-flash-free`, variant `max`) **ne fait pas partie du tuple** et reste `NOT ESTABLISHED`.

### 5.4 D3 reste PROPOSÉE, NON GELÉE

**D3 n’est pas déclarée gelée par ce rapport.** Le gel formel appartient au propriétaire, conformément à C8 §3.2 et `IC-O11`. Les champs mesurables sont `PROVEN` au 2026-12-12.

---
## 6. Éléments encore NOT VERIFIED / NOT TESTED

| ID | Point | Impact |
|---|---|---|
| NV-01 | Rechargement des instructions ambiantes au premier nouveau tour Desktop | Fort : l’état d’instructions date du 2026-12-11, pas d’un tour post-lancement Desktop |
| NV-02 | Précédence de la surcharge de session Desktop `browser` allow sur la règle `deny` d’agent | Moyen : l’effet réel d’une autorisation `browser` malgré la règle `deny` est inconnu |
| NV-03 | Comportement Desktop avec plusieurs fenêtres ouvertes (single-instance ?) | Fort : exigence C12 |
| NV-04 | Clé `instructions` pour `python-sentinelx.md` : portée et absence de troncature | Fort : rule ECC |
| NV-05 | `adapter_id` et `runtime_id` gelés normativement | Bloquant pour le manifeste Lot 5 |
| NV-06 | Schéma `opencode.json` exact pour v2.4.5 (défaut A.2 syntaxe permissions/policies) | Fort : mapping périmé si schéma diffère |
| NT-01 | Enforcement d’un `deny` (`shell`, `edit`) sous `sx-automation` | Fort : C02, C03, C04 |
| NT-02 | Enforcement de `ask` (`read:*.env`) sous `build` | Moyen |
| NT-03 | Chargement effectif des 15 composants Core après configuration dans `opencode.json` | Bloquant pour Lot 5 |
| NT-04 | Lecture à la demande d’un root-document ou template Core via l’agent Desktop | Moyen |
| NT-05 | Comportement après installation de 2.5.1 | Invalidant pour le tuple si installée |

---

## 7. Confirmation : Lot 5 non autorisé

| Condition | Statut |
|---|---|
| Lot 4A accepté par le propriétaire | `EN COURS` |
| D4 tranchée | `ACCEPTÉE` (OpenCode Desktop 2.4.5) |
| D14 tranchée | `ACCEPTÉE` (Freebuff = implémenteur, Copilot = reviewer) |
| D3 gelée | `PAS ENCORE` (NV-01 à NV-05 non résolus) |
| Autorisation du Lot 5 | `NON ACCORDÉE` |

Le Lot 5 demeure **non autorisé** tant que le Lot 4A n’est pas accepté par le propriétaire (`IC-O1`, `IC-O2`, `IC-O9`).

Aucun code d’implémentation n’a été modifié. Aucun fichier dans `sxag/core/`, `sxag/registry/`, `sxag/harness/`, ni aucun document normatif C8/A1/R8 n’a été touché.
