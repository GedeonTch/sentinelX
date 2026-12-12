# D3-D4-PILOT-RECONNAISSANCE-DEEPSEEK.md — Reconnaissance du pilote SXAG (D3 / D4)

**Statut du rapport : `RECONNAISSANCE — PROPOSITION SEULEMENT`.** Ce rapport prépare les décisions propriétaires D3 (OS et tuple pilote) et D4 (premier Adapter Renderer). Il ne tranche aucune décision, n'autorise aucun lot, ne crée aucun Adapter et ne modifie ni le Core, ni le Registry, ni le Harness, ni C8/A1/R8. Conformément à C8 §3.1 : l'OpenCode proposé ci-dessous est un **candidat**, pas un choix validé ; aucune conformité fonctionnelle n'est déclarée (C8 `IC-A2`).
**Date :** 2026-12-12. **Mission :** reconnaissance technique indépendante, en parallèle de la préparation du Harness Lot 4A (Kiro).
**Références :** `ECC-IMPLEMENTATION-CONTRACT-C8.md` (§3.1, §3.2, §4.1, §5.2, §5.3, §7), `ECC-IMPLEMENTATION-CONTRACT-C8-AMENDMENT-A1.md`, plan R8 `.kiro/specs/ecc-core-editor-adapters/implementation-plan.md` (§3, §4, Annexe B), `ECC-EDITOR-COMPATIBILITY-MATRIX.md`, `sxag/core/`, `sxag/evidence/migration/`.
**Statuts employés :** `PROVEN` (mesuré directement sur cette machine ou dans cette session), `OBSERVED` (constaté dans un fichier/config), `NOT VERIFIED` (non établi), `NOT AVAILABLE` (absent de l'environnement), `NOT TESTED` (aucune exécution ECC réelle).

---

## 1. Environnement effectivement observé

Mesures exécutées en lecture seule le 2026-12-12 (aucune installation, aucune modification de configuration). Aucun composant ECC n'a été chargé au cours de cette mission.

### 1.1 Système hôte (tuple matériel/OS)

| Élément | Valeur mesurée | Statut | Preuve |
|---|---|---|---|
| Distribution | Linux Mint 22.1 « Xia », `VERSION_CODENAME=xia`, `UBUNTU_CODENAME=noble` (base Ubuntu 24.04 LTS) | `PROVEN` | `/etc/os-release` |
| Noyau | `7.0.0-43-generic` | `PROVEN` | `uname -r` |
| Architecture | `x86_64` | `PROVEN` | `uname -m` |
| Python | 3.12.3 (système et venv du dépôt) | `PROVEN` | `python3 --version` ; `venv/bin/python --version` |
| Git | 2.43.0 | `PROVEN` | `git --version` |
| Locale | `fr_FR.UTF-8` | `PROVEN` | environnement shell |
| Windows | — | `NOT AVAILABLE` sur cet hôte → `NOT TESTED` pour toute capacité (INV-10, INV-13 du périmètre produit Windows + Linux) | aucun binaire/boot observable depuis cette session |

### 1.2 Runtimes d'agents réellement installés (binaires présents)

| Runtime | Version observée | Binaire | Type de runtime | Statut |
|---|---|---|---|---|
| **OpenCode** | `v2.4.5` | `~/.opencode/bin/opencode` | Harness agentique CLI/TUI + Desktop (entrées `opencode-desktop.desktop`, `ai.opencode.desktop.desktop`) | `PROVEN` |
| **Kiro** | `1.5.49` (commit `a2108536b733d3d511bab39ebd8939f4c753c2fe`) | `/usr/bin/kiro` (`kiro.desktop`) | IDE agentique (Electron) ; Kiro **CLI absent** | `PROVEN` ; CLI `NOT AVAILABLE` |
| **Claude Code** | `2.1.339` | `~/.local/bin/claude` | CLI agentique (`~/.claude/ide` présent — intégration IDE `NOT VERIFIED`) | `PROVEN` |
| GitHub Copilot CLI | `1.0.125` | `~/.local/bin/copilot` | CLI agentique — hors comparaison (limite 3 candidats) | `PROVEN` |
| VS Code | non relevée | `/usr/bin/code` | IDE — hors comparaison | `PROVEN` |
| Freebuff | `NOT VERIFIED` | `/usr/bin/freebuff` | client d'agent, runtime interne non exposé (matrice, candidat F) — hors comparaison | `OBSERVED` |

**Absences vérifiées** (`command -v`, toutes `NOT AVAILABLE`) : `kiro-cli`, `antigravity`, `windsurf`, `cursor` (binaire ; résidu `~/.cursor`), `gemini` (binaire ; résidu `~/.gemini`), `codex`, `aider`. Les résidus de configuration sans binaire ne prouvent aucune disponibilité de runtime.

**Distinction modèle / runtime :** le modèle génératif utilisé par chaque runtime n'est pas un runtime. L'identité exacte des modèles servis dans chaque outil est `NOT VERIFIED` depuis cette session (C8 §1.5 : aucune identité de modèle n'est certifiée).

### 1.3 Artefacts de runtime présents dans le dépôt (branche `a4-arena`)

| Artefact | Observation | Statut |
|---|---|---|
| `AGENTS.md` (racine) | chargé par OpenCode dans la présente session (preuve en §4.1) | `PROVEN` (chargement) |
| `CLAUDE.md` (racine) | suivi par Git ; contenu : `@AGENTS.md` + renvoi vers `docs/project-reference/README.md` | `OBSERVED` |
| `.kiro/steering/sentinelX.md`, `.kiro/skills/impl-tracking.md` | canaux Kiro déjà utilisés dans ce dépôt | `OBSERVED` |
| `.kiro/specs/ecc-core-editor-adapters/` | spécification active ECC (dont `implementation-plan.md` R8, 94 352 octets) | `OBSERVED` |
| `opencode.json` (racine) | clés `$schema`, `agents` (1 agent : `sx-automation`), `automations` (booléen) — canaux OpenCode déjà utilisés | `OBSERVED` |
| `~/.config/opencode/opencode.json` | clés `$schema`, `model`, `provider`, `small_model` ; **aucune clé `permissions`** | `OBSERVED` |
| `~/.config/opencode/AGENTS.md` | absent → repli `~/.claude/CLAUDE.md` engagé (docs OpenCode + preuve session) | `PROVEN` (absence) |
| `~/.kiro/` | `steering/` vide, `skills/` vide ; sessions, settings, powers, specs présents | `OBSERVED` |
| `~/.claude/` | `CLAUDE.md`, `plugins/`, `projects/`, `settings.json`, `sessions/` présents | `OBSERVED` |
| `.claude/` dans le dépôt | absent | `PROVEN` (absence) |
| Branche `sxag/migration-2026-12-11` | `AGENTS.md` présent ; **`CLAUDE.md` absent de cette branche** | `OBSERVED` (`git ls-tree`) |

### 1.4 Distinction des environnements

| Environnement | Définition | Statut |
|---|---|---|
| Développement | ce poste : Linux Mint 22.1 x86_64, OpenCode 2.4.5 / Kiro 1.5.49 / Claude Code 2.1.339 installés | `PROVEN` |
| Test fonctionnel prévu | le même poste, sous autorisation D15 (C8 §11 ligne 14), pour les runs Lot 4B | proposition, `NOT TESTED` |
| Environnement qualifiable | aucun aujourd'hui : le gel du tuple (D3) n'est pas prononcé et aucun run 4B n'existe | `NOT TESTED` |

**C06 reste `BLOCKED`** (C8 §7.4, `IC-T9` à `IC-T12`) : la méthode de référence n'a jamais été exécutée ; elle exige des droits d'administration et un gestionnaire de groupes de contrôle dont la disponibilité sur ce poste est `NOT VERIFIED`. Ce rapport ne déclare C06 validé à aucun moment.

---

## 2. Candidats disponibles

Limite de comparaison : **trois candidats** (mission §4), choisis parmi les runtimes `PROVEN` présents et cohérents avec le plan R8 :

1. **OpenCode v2.4.5** — candidat proposé par C8/R8 (« `RECOMMENDED PILOT CANDIDATE`, `NOT TESTED / NONE` »), présent, et runtime de la présente session (preuves de chargement directement observables).
2. **Kiro IDE 1.5.49** — candidat D de la matrice, présent, déjà utilisé dans ce dépôt (steering, skills, specs ECC).
3. **Claude Code 2.1.339** — « alternative crédible » nommée par R8 §4, présent, mécanisme `CLAUDE.md`/agents/skills documenté.

Hors comparaison, faits consignés : Copilot CLI 1.0.125 (candidat C1 de la matrice ; équivalence IDE non établie), freebuff (runtime interne non exposé), VS Code (éditeur, pas un runtime agentique ECC distinct documenté), résidus sans binaire (`NOT AVAILABLE`). Aucun de ces environnements n'est écarté définitivement : ils restent à instruire si le propriétaire le décide.

---

## 3. Tableau comparatif

Critères : mission §4 (1 à 7) + éléments de tuple. Toute capacité ECC (chargement d'un composant du Core, rendu, Harness) reste `NOT TESTED` pour les trois candidats.

| Critère | OpenCode 2.4.5 | Kiro IDE 1.5.49 | Claude Code 2.1.339 |
|---|---|---|---|
| 1. Runtime réellement distinct | `PROVEN` — harness de cette session, binaire propre | `PROVEN` — IDE installé, produit distinct ; exécution depuis cette session `NOT TESTED` | `PROVEN` — binaire distinct installé ; exécution depuis cette session `NOT TESTED` |
| 2. Mécanisme de chargement identifiable | `PROVEN` + documenté : `AGENTS.md` global/projet, repli `CLAUDE.md`, skills, agents, plugins | Documenté : steering (4 modes), `AGENTS.md` natif, skills Agent Skills, agents personnalisés (`resources`) | Documenté : hiérarchie `CLAUDE.md`, `AGENTS.md` natif (v2.1.277+), sous-agents, skills, règles `.claude/rules/`, hooks |
| 3. Consommer le Core sans le modifier | Possible par conception : `skills` peut pointer vers `sxag/core/skills/`, lecture seule des Markdown ; `OBSERVED` (mécanisme documenté), `NOT TESTED` | Possible par conception : skills Agent Skills importés/référencés, steering référencant le Core ; `NOT TESTED` | Possible par conception : sous-agents (format identique aux agents du Core, frontmatter `name`/`description`), skills SKILL.md, règles ; `NOT TESTED` |
| 4. Mécanisme de rendu adapté | Skills + agents déclarés en config ; artefacts dérivés possibles (IC-P2) ; `NOT TESTED` | Steering (toujours/conditionnel/manuel/auto) + skills, rendu interactif IDE ; runs autonomes impossibles (CLI absente) ; `NOT TESTED` | Sous-agents + skills + règles à périmètre de chemins, hooks d'application ; `NOT TESTED` |
| 5. Absence de double chargement | Risque identifié : canaux multiples (`AGENTS.md` + repli `CLAUDE.md` + sources compat `.claude/skills`, `.agents/skills`) — l'adapter devra désigner **un** canal unique ; règles de précédence documentées ; `NOT TESTED` | Risque maîtrisable : `AGENTS.md` « toujours inclus » + steering `always` ; choisir un seul canal ; `NOT TESTED` | Risque maîtrisé par conception : `CLAUDE.md` racine importe déjà `@AGENTS.md` (chargement unique documenté) ; `NOT TESTED` |
| 6. Indépendance vis-à-vis d'OpenCode Automations | Satisfaisable : Automations est une couche séparée (`opencode.json` : `automations` présent dans ce dépôt) ; l'adapter n'y recourra pas (`IC-A5`) ; `NOT TESTED` | Satisfaisable : aucune dépendance à OpenCode Automations ; `NOT TESTED` | Satisfaisable : aucune dépendance ; `NOT TESTED` |
| 7. Compatibilité avec les frontières C8 (§4.1) | Permissions `allow/deny/ask` par action (dont `skill`, `subagent`, `external_directory`) — garanties lecture seule exprimables ; renderer = producteur d'artefacts dérivés ; `NOT TESTED` | Permissions et hooks Kiro ; renderer équivalent ; frontières à prouver en 4B ; `NOT TESTED` | Permissions/hooks, règles scopées ; frontières à prouver en 4B ; `NOT TESTED` |
| Tuple D3 disponible | OS + version + archi + runtime + interface observables aujourd'hui | idem (interface = IDE) | idem (interface = CLI) |
| Mode headless / autonome | Session agent (ce rapport en est une) ; headless documenté, `NOT TESTED` ici | `NOT AVAILABLE` localement (CLI absente) | CLI ; headless documenté, `NOT TESTED` ici |

---

## 4. Preuves de mécanismes de chargement

### 4.1 OpenCode v2.4.5

- **Preuve en session (`PROVEN`)** : la présente session s'exécute dans OpenCode v2.4.5. Son contexte d'instructions contient littéralement `Instructions from: /home/anonymous/sentinelX/AGENTS.md` et `Instructions from: /home/anonymous/.claude/CLAUDE.md`. Le repli `CLAUDE.md` (utilisateur) s'applique parce que `~/.config/opencode/AGENTS.md` n'existe pas (`PROVEN` absence) — comportement conforme à la documentation.
- **Documentation officielle** (opencode.ai, pages `docs/rules`, `docs/permissions`, `docs/skills`, consultées le 2026-12-12) :
  - `AGENTS.md` : chargement du fichier global `~/.config/opencode/AGENTS.md` puis de chaque `AGENTS.md` du workspace vers le home ; découverte des fichiers imbriqués pendant l'exploration ; ordre d'assemblage documenté (prompt système → outils → MCP/skills → `AGENTS.md` → contexte date/environnement) ; repli `CLAUDE.md` dans tout répertoire sans `AGENTS.md`, le `AGENTS.md` du répertoire gagnant — donc ici, le `CLAUDE.md` racine du dépôt n'est **pas** chargé par OpenCode (pas de double chargement à la racine).
  - Skills : sources `.opencode/skills` (projet) et `~/.config/opencode/skills` (global), **sources de compatibilité `.claude/skills` et `.agents/skills`**, plus tableau `skills` de configuration pouvant pointer directement vers un répertoire tel que `sxag/core/skills/` ; chargement à la demande via l'outil `skill` ; action de permission `skill` (allow/deny/ask).
  - Permissions : règles ordonnées `allow`/`deny`/`ask` par action (`read`, `edit`, `shell`, `skill`, `subagent`, `external_directory`), politique par défaut (allow + demande sur `.env`) — aucune clé `permissions` observée dans les configs du dépôt et de l'utilisateur → politique par défaut applicable, application réelle `NOT VERIFIED`.
  - Agents personnalisés : clé `agents` de `opencode.json` — un agent `sx-automation` existe dans le dépôt (`OBSERVED`).
- **Syntaxe `opencode.json` v2.4.5** : le défaut A.2 de la contre-revue Automations (R8 §4, point 4) n'est pas corrigé à ce jour — la syntaxe reste `NOT VERIFIED` pour un usage ECC.

### 4.2 Kiro IDE 1.5.49

- **Preuve d'installation (`PROVEN`)** : `/usr/bin/kiro`, version `1.5.49` (commit `a2108536…`), entrée bureau `kiro.desktop`. Preuve d'usage dans le dépôt : `.kiro/steering/sentinelX.md`, `.kiro/skills/impl-tracking.md`, `.kiro/specs/ecc-core-editor-adapters/` (`OBSERVED`).
- **Documentation officielle** (kiro.dev, page `docs/steering` — « Page updated: December 11, 2026 » ; page `docs/skills` — « December 9, 2026 » ; consultées le 2026-12-12) :
  - Steering : workspace `.kiro/steering/` et global `~/.kiro/steering/` ; modes d'inclusion `always`, `fileMatch`, `manual`, `auto` ; conflit : le workspace prime sur le global.
  - **`AGENTS.md` : support natif (IDE, CLI, Web, Mobile)** — « toujours inclus », découvert aussi dans les sous-répertoires du workspace ; les fichiers `AGENTS.md` ne supportent pas les modes d'inclusion.
  - Agent Skills : standard ouvert (agentskills.io) ; `.kiro/skills/` (workspace) et `~/.kiro/skills/` (global) ; workspace prime sur global ; **les agents personnalisés ne chargent ni steering ni skills par défaut** — il faut les déclarer explicitement (`resources: ["file://.kiro/steering/**/*.md"]`, `skill://.kiro/skills/*/SKILL.md`).
  - Le répertoire `sxag/core/skills/` contient trois `SKILL.md` au format standard (frontmatter `name`/`description`) → chargeables par Kiro sans modification du Core ; `NOT TESTED`.
- **Limites** : Kiro CLI absente de la machine (`NOT AVAILABLE`) → pas d'exécution headless/autonome locale ; l'IDE est interactif. Le chargement réel d'un composant ECC dans une session Kiro : `NOT TESTED`.

### 4.3 Claude Code 2.1.339

- **Preuve d'installation (`PROVEN`)** : `~/.local/bin/claude`, version `2.1.339`. Configuration utilisateur présente : `~/.claude/CLAUDE.md`, `plugins/`, `projects/`, `settings.json` (`OBSERVED`).
- **Documentation officielle** (code.claude.com, page `docs/en/memory`, consultée le 2026-12-12) :
  - Hiérarchie `CLAUDE.md` (politique gérée → utilisateur `~/.claude/CLAUDE.md` → projet → local), fichiers imbriqués chargés à la demande.
  - **`AGENTS.md` natif depuis v2.1.277** (plugin intégré `cc-plugin-agents-md@builtin`) : lu par défaut **uniquement en l'absence de `CLAUDE.md` projet dans le répertoire courant ou au-dessus**. Sur `a4-arena`, un `CLAUDE.md` racine suivi par Git existe et contient `@AGENTS.md` → Claude Code lirait `CLAUDE.md`, avec `AGENTS.md` inclus **par l'import** (chargement unique documenté : « an `AGENTS.md` that your `CLAUDE.md` imports or symlinks to isn't read twice »). Sur la branche `sxag/migration-2026-12-11`, qui ne contient pas `CLAUDE.md`, le canal natif `AGENTS.md` s'engagerait. **Cette divergence entre arbres de travail est consignée comme obstacle (§7).**
  - Sous-agents `.claude/agents/*.md` : format frontmatter `name`/`description` — identique au format observé des quatre agents du Core (`sxag/core/agents/*.md`, frontmatter `name`, `description`, `license`, `metadata`) → consommables sans modification du Core ; `NOT TESTED`.
  - Skills standard SKILL.md, règles `.claude/rules/` scopées par chemins (`paths`), hooks d'application — mécanismes de rendu candidats ; `NOT TESTED`.
- Version 2.1.339 ≥ 2.1.277 → capacité `AGENTS.md` `PROVEN` au niveau de la version ; engagement réel dans ce dépôt `NOT TESTED`.

---

## 5. Proposition D3 — OS et tuple pilote

Proposition soumise au propriétaire ; **aucun gel n'est prononcé** (D3 doit être approuvée avant le gel du tuple et le démarrage du Lot 4B — C8 §3.2, `IC-O11` ; D3 ne bloque jamais le démarrage du Lot 5).

| Segment du tuple | Valeur proposée | Statut |
|---|---|---|
| OS | Linux Mint 22.1 « Xia » (`UBUNTU_CODENAME=noble`, base Ubuntu 24.04 LTS) | `PROVEN` |
| Noyau | `7.0.0-43-generic` | `PROVEN` |
| Architecture | `x86_64` | `PROVEN` |
| Runtime | OpenCode `v2.4.5` (si D4 retient OpenCode) | `PROVEN` |
| Interface | harness agentique CLI/TUI (session autonome) ; le client exact (TUI, Desktop, extension) utilisé par le propriétaire est `NOT VERIFIED` et devra être figé avec le tuple | `PARTIELLEMENT ÉTABLI` |
| Permissions | politique OpenCode par défaut observée (aucune règle `permissions` déclarée) ; à figer au gel | `OBSERVED` |
| Périmètre produit | Windows + Linux ; Windows `NOT AVAILABLE` ici → `NOT TESTED` (INV-10) | conforme C8 |

Environnements : développement = ce poste (`PROVEN`) ; test fonctionnel prévu = ce poste, sous D15 (`NOT TESTED`) ; environnement qualifiable = aucun tant que D3/D4 ne sont pas prononcées et qu'aucun run 4B n'existe. **C06 : `BLOCKED`** — aucune validation fonctionnelle revendiquée (C8 §7.4).

---

## 6. Proposition D4 — premier Adapter Renderer

Analyse par candidat, sans décision :

| Candidat | Simplicité de mise en œuvre (constat) | Respect de l'architecture editor-agnostic (constat) | Limites principales |
|---|---|---|---|
| **OpenCode** | La plus directe aujourd'hui : formats du Core nativement consommables (skills standard via tableau `skills` → `sxag/core/skills/`, agents via config, `AGENTS.md` déjà chargé — preuve en session) ; runtime de cette reconnaissance | Core inchangé (Markdown pur) ; l'adapter produit des artefacts dérivés référencés (`core_release_id` + `adapter_release_id`) ; mécanismes standards partagés avec les autres runtimes | Multi-canaux de chargement (désigner un canal unique) ; syntaxe `opencode.json` v2.4.5 à vérifier (défaut A.2) ; ne pas coupler à Automations (`IC-A5`) ; OpenCode Desktop : version client `NOT VERIFIED` |
| **Kiro** | Moyenne : steering/skills simples mais agents personnalisés exigeant des `resources` explicites ; IDE interactif seulement | Bon : standard Agent Skills + `AGENTS.md` natif ; Core inchangé | Pas de CLI locale (`NOT AVAILABLE`) → pas de runs autonomes ; rendu dépendant d'une session IDE ; chargement réel `NOT TESTED` |
| **Claude Code** | Directe : sous-agents du Core au format natif, skills standard, `@AGENTS.md` déjà en place sur `a4-arena` | Bon : mécanismes standards ; Core inchangé | Comportement `CLAUDE.md`/`AGENTS.md` divergent selon l'arbre (`a4-arena` vs branche migration) ; hooks nécessaires pour un application stricte ; `NOT TESTED` |

**Proposition** (au propriétaire de trancher) :

1. **D4 : OpenCode comme premier Adapter Renderer** — cohérent avec R8 §4 (`RECOMMENDED PILOT CANDIDATE`, jamais validé), présence et preuves de chargement les plus fortes aujourd'hui, et mécanismes de rendu declaratifs existants. Toute conformité reste `NOT TESTED` et ne pourra être établie que par le Lot 5 puis les runs 4B sur le tuple gelé (C8 §5.2, `IC-A2`).
2. **Claude Code en candidat secondaire documenté** (alternative crédible R8 §4) — à instruire seulement après le pilote (`IC-A4` : un seul adapter à la fois ; Lot 4A et Lot 5 ne démarrent pas en parallèle).
3. **Kiro en environnement de rendu interactif complémentaire**, non retenu comme premier adapter tant que la CLI est absente — ce constat est réversible si Kiro CLI est installée un jour (installation soumise à autorisation).
4. Quel que soit le candidat : l'adapter consommera le Core **exclusivement en lecture** (IC-P1, INV-1/INV-2), décrira **un** mécanisme de chargement unique (C8 §3.2, fait 3), n'utilisera **pas** OpenCode Automations (`IC-A5`), et toute compensation de permission plafonnerait à `PARTIAL` (`IC-A6`).

---

## 7. Obstacles techniques réels

| # | Obstacle | Nature | Statut |
|---|---|---|---|
| 1 | Aucune preuve fonctionnelle ECC sur aucun candidat (aucun composant jamais chargé) | bloquant pour toute déclaration de conformité ; levier : Lots 5/4B | `NOT TESTED` |
| 2 | OpenCode : risque de double chargement multi-canaux (`AGENTS.md`, repli `CLAUDE.md`, sources compat `.claude/skills`/`.agents/skills`) | conception à verrouiller en Lot 5 (un seul canal, précédence documentée) | `NOT TESTED` |
| 3 | Syntaxe `opencode.json` v2.4.5 : défaut A.2 de la contre-revue Automations non corrigé (R8 §4) | vérification requise avant tout manifeste d'adapter | `NOT VERIFIED` |
| 4 | Kiro CLI absente → pas d'exécution autonome/headless locale | limite de mode d'exécution (l'IDE reste utilisable) | `NOT AVAILABLE` |
| 5 | Divergence `CLAUDE.md` racine : présent (avec `@AGENTS.md`) sur `a4-arena`, absent de la branche `sxag/migration-2026-12-11` → comportement Claude Code différent selon l'arbre de travail | divergence de canal de chargement à consigner avant tout run | `OBSERVED` |
| 6 | Windows indisponible sur cet hôte | INV-10 : toute preuve Linux ne vaut pas Windows | `NOT AVAILABLE` / `NOT TESTED` |
| 7 | Méthode C06 : droits d'administration et gestionnaire de groupes de contrôles requis, disponibilité non vérifiée | C06 reste `BLOCKED` | `NOT VERIFIED` |
| 8 | Client OpenCode exact (TUI/Desktop/autre) non observable depuis la session ; modèles servis `NOT VERIFIED` | à figer au moment du gel du tuple | `NOT VERIFIED` |
| 9 | Freebuff présent (`/usr/bin/freebuff`) mais runtime interne non exposé | hors adapter tant que le runtime distinct n'est pas prouvé (`IC-A1`) | `NOT VERIFIED` |

---

## 8. Décisions propriétaires encore nécessaires

Conformément à C8 §12 et au plan R8 (aucune de ces décisions n'est prise par ce rapport) :

| # | Décision | Conditionne | Référence |
|---|---|---|---|
| 1 | **D3** — approuver, ajuster ou rejeter le tuple proposé en §5 (OS, version, noyau, architecture, runtime/version, interface, permissions à figer) | gel du tuple pilote, puis démarrage du Lot 4B ; jamais le démarrage du Lot 5 | C8 §3.2, §11 ligne 6, `IC-O11` |
| 2 | **D4** — désigner le premier Adapter Renderer (OpenCode proposé, non validé) | démarrage du Lot 5, puis 4B | C8 §3.1, §11 ligne 7 |
| 3 | Trancher si le **gel du tuple** est retenu comme critère d'acceptation du Lot 5 (condition éventuelle de D3 sur ce lot, jamais une condition de démarrage) | portée exacte de D3 sur le Lot 5 | C8 `IC-O11`, §5.2 |
| 4 | **D15** — autorisation de test fonctionnel (tuple, opérations, absence d'activation), après livraison du Lot 5 | démarrage du Lot 4B | C8 §11 ligne 14, R8 |
| 5 | Figer le **client/interface exact(e)** d'OpenCode (TUI, Desktop, autre) et le contexte de permissions pour les runs | complétude du tuple avant 4B | C8 §7.3 condition 5 |
| 6 | Autoriser ou non une installation future (ex. Kiro CLI) si le propriétaire veut instruire un second candidat | ouverture d'une instruction supplémentaire | hors périmètre actuel |

---

## Recommandation courte

**Candidat le plus simple à mettre en œuvre : OpenCode v2.4.5** — présent et exécutant cette mission (`PROVEN`), chargement `AGENTS.md` prouvé en session, formats du Core (skills/agents) consommables sans modification du Core, recommandation déjà bornée par R8 §4. **Architecture editor-agnostic : mieux respectée par un adapter purement déclaratif** (artefacts dérivés référencés au `core_release_id`, canaux standards type Agent Skills, communs aux trois candidats) — le Core reste inchangé et réversible. **Risques principaux** : multi-canaux de chargement OpenCode à verrouiller, syntaxe `opencode.json` à vérifier, absence de Kiro CLI, Windows `NOT TESTED`. **Encore nécessaire avant D3/D4** : décision sur l'interface exacte et les permissions à figer ; puis, après D4 et le Lot 5, un run 4B réel sous D15 — aucune conformité fonctionnelle n'est établie par ce rapport (`NOT TESTED`), et C06 demeure `BLOCKED`.

---

## Provenance du rapport

| Élément | Valeur |
|---|---|
| Modèle exécutant | **GLM-5.3-Flash** (provider `z-ai/glm-5.3-flash`), via OpenCode v2.4.5 |
| Intitulé de mission | « MISSION DEEPSEEK » — l'intitulé ne correspond pas au modèle exécutant ; écart déclaré tel quel, aucune identité de modèle certifiée (convention C8 §1) |
| Sources officielles | opencode.ai `docs/rules`, `docs/permissions`, `docs/skills` (consultées 2026-12-12) ; kiro.dev `docs/steering` (page à jour 2026-12-11), `docs/skills` (2026-12-09) (consultées 2026-12-12) ; code.claude.com `docs/en/memory` (consultée 2026-12-12) |
| Mesures locales | `uname`, `/etc/os-release`, `command -v`, `--version` par binaire, `git ls-tree/status/rev-list`, lectures de fichiers (lecture seule) |
| Publication | en attente : le rapport `LOT-4A-HARNESS-PREPARATION-KIRO.md` n'est pas encore présent sur `origin/sxag/migration-2026-12-11` (vérifié 2026-12-12) — la publication de ce fichier (commit `docs(sxag): add D3 D4 pilot reconnaissance`, push sans force) reste à effectuer après celle du rapport Kiro |
