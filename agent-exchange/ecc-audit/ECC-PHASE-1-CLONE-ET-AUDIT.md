> **Export** — copie du document Freebuff « SENTINELX — ECC : clonage et audit isolé (Phase 1) », révision 3, exportée le 2026-12-05 dans `agent-exchange/ecc-audit/`. Le contenu de l'étude est repris sans modification ; seul ce bloc d'export est ajouté.

# SENTINELX — ECC : clonage et audit isolé (Phase 1)

**Statut du document :** étude technique — **proposition**, aucune décision produit.
**Autorité :** le propriétaire. Ce document ne modifie ni `docs/MASTER-REFERENCE.md`, ni `docs/IMPLEMENTATION-TRACKING.md`, ni le dépôt SentinelX (aucun fichier modifié, aucun commit).
**Date :** 2026-12-05.
**Conventions :** chaque affirmation est marquée **[VÉRIFIÉ]** (preuve par chemin, commande ou sortie), **[HYPOTHÈSE]** (lecture non exécutée) ou **[PROPOSITION]** (recommandation de l'agent).

---

## 1. Empreinte du clone et commit examiné

**[VÉRIFIÉ]** Clone isolé, hors du dépôt SentinelX, obtenu par :

```bash
mkdir -p ~/sandbox
git clone --depth 1 https://github.com/affaan-m/ECC.git ~/sandbox/ECC-upstream
```

| Élément | Valeur observée |
|---|---|
| Emplacement | `~/sandbox/ECC-upstream` (répertoire absent avant le clone ; aucun autre projet écrasé) |
| URL origin (fetch/push) | `https://github.com/affaan-m/ECC.git` |
| Branche | `main`, suit `origin/main` (`remotes/origin/HEAD -> origin/main`) |
| HEAD / SHA | `4adeee6732a12d1540f49a4d50a38ce8c97f9a53` |
| Commit | `haelyra <49814733+haelyra@users.noreply.github.com>`, Thu Nov 19 20:13:45 2026 -0500 — *Merge pull request #4052 from affaan-m/repair/combined-postmerge-20261119* |
| Version projet | `VERSION` → `2.2.3` (cohérent avec `package.json` et `.opencode/package.json`) |
| Licence | MIT — `Copyright (c) 2026 Affaan Mustafa` (`LICENSE`) |
| État Git | `git status --porcelain` vide → arbre propre, aucune modification locale |
| Profondeur | dépôt **shallow** (`--depth 1`), **aucun tag** présent |
| Installation | `node_modules` **absent** — aucune installation npm effectuée |
| Volume | 4 951 fichiers matérialisés par le clone |

**Conséquences pour la reproductibilité.**

- L'analyse est reproductible en récupérant exactement `4adeee67` (`git checkout 4adeee6732a12d1540f49a4d50a38ce8c97f9a53`).
- **[LIMITE]** Le clone shallow ne contient pas l'historique complet ni les tags : impossible de vérifier ici la signature des commits, l'antériorité réelle du SHA, ni l'existence d'éventuels tags de release. Toute affirmation sur l'historique du projet est donc hors périmètre de cette étude.
- **[VÉRIFIÉ]** Aucune commande d'installation, aucun hook, aucun plugin, aucun MCP n'a été exécuté pendant la mission. Seuls la lecture, `git` en lecture seule et des recherches de motifs ont été utilisés.

---

## 2. Architecture générale d'ECC

**[VÉRIFIÉ]** ECC est un référentiel d'instructions et d'outillages pour agents de code, multi-harness, distribué principalement sous forme de fichiers Markdown et de scripts Node.js. Le point commun est un catalogue unique (`agents/`, `skills/`, `rules/`, `commands/`) décliné vers de nombreux harnais par des répertoires de configuration dédiés.

```
ECC (racine)
├── AGENTS.md, CLAUDE.md, SOUL.md, agent.yaml   instructions méta pour agents
├── README.md (118 Ko), the-shortform/longform/security-guide.md
├── agents/        72 agents Markdown (10 448 lignes) — frontmatter name/description/tools/model
├── skills/        328 répertoires (660 fichiers, 8,2 Mo) — SKILL.md + références/scripts
├── commands/      99 commandes slash Markdown (catalogue commun)
├── rules/         21 familles de langages/technos (python, common, web, …)
├── hooks/         hooks.json + hooks.metadata.json (catalogue Claude Code)
├── scripts/       416 fichiers, dont 64 entrées scripts/hooks/ (runtime Node)
├── .opencode/     adapter OpenCode complet (config, prompts, tools, plugins, instructions)
├── .claude/ .cursor/ .codex/ .gemini/ .kiro/ .kimi/ …  déclinaisons par harnais
├── mcp-configs/   mcp-servers.json (une trentaine de serveurs) + .mcp.json
├── ecc2/          plan de contrôle Rust « ECC 2.0 », alpha
├── docker/ (333 f.), pi/ (223 f.), docs/ (1 550 f., 19 Mo), tests/ (646 f.)
└── package.json / package-lock.json / yarn.lock / pyproject.toml
```

**Lecture architecturale.**

1. **Le contenu est le produit.** L'essentiel de la valeur est du texte de prompt structuré (agents, skills, rules) ; le code exécutable est concentré dans `scripts/` et `.opencode/plugins/`.
2. **Un seul catalogue, N adaptateurs.** Chaque harnais a son dossier (`.claude`, `.cursor`, `.codex`, `.opencode`, `.kiro`, `.gemini`, `.kimi`, `.hermes`, `.zed`, `.qwen`…). Les agents sont soit recopiés, soit convertis par script (`scripts/build-opencode-agents.js`, `gemini-adapt-agents.js`, `qwen-adapt-agents.js`, `agent-convert.js`).
3. **Deux runtimes distincts.** `scripts/hooks/` est le runtime des hooks Claude Code (64 scripts, déclenchés par `hooks/hooks.json`) ; `.opencode/plugins/` est un runtime TypeScript différent, avec un sous-ensemble de hooks. Les deux ne sont pas interchangeables.
4. **ECC 2.0 (`ecc2/`)** est un plan de contrôle Rust (TUI, SQLite, daemon, worktrees) explicitement **alpha** selon son propre README — hors périmètre SentinelX.
5. **Poids documentaire disproportionné** : `docs/` (1 550 fichiers, 19 Mo) et `tests/` (646 fichiers) représentent l'essentiel du volume mais peu de la valeur transférable.

---

## 3. Inventaire des fonctionnalités (ce qui existe réellement)

### 3.1 Agents (72 fichiers)

**[VÉRIFIÉ]** 72 agents dans `agents/`, tous au format Markdown + frontmatter :

- `model:` → **62 `sonnet`**, 6 `haiku`, 4 `opus` (noms de modèles Anthropic codés en dur).
- `tools:` → combinaisons de `Read, Grep, Glob, Bash` (29 agents, lecture seule), `Read, Write, Edit, Bash, Grep, Glob` (20 agents, écriture), quelques agents avec `WebSearch/WebFetch` ou des outils MCP (`mcp__playwright__*`, `mcp__context7__*`).
- Tous embarquent un bloc **« Prompt Defense Baseline »** (7 lignes anti-injection, anti-exfiltration) placé avant le prompt métier.

Répartition réelle : ~40 reviewers/build-resolvers par langage (Go, Java, Kotlin, Rust, PHP, Ruby, C#, Swift, Dart/Flutter, C++, F#, Vue, React, TypeScript, Django, FastAPI, database, MLE…), quelques agents transverses (`architect`, `planner`, `code-reviewer`, `security-reviewer`, `tdd-guide`, `doc-updater`, `build-error-resolver`, `refactor-cleaner`, `e2e-runner`, `spec-miner`, `silent-failure-hunter`, `performance-optimizer`), des agents métiers (`marketing-agent`, `chief-of-staff`, `opensource-forker/packager/sanitizer`, `agent-evaluator`, `gan-*`, `loop-operator`, `homelab-architect`, `network-architect`).

### 3.2 Skills (328 répertoires)

**[VÉRIFIÉ]** Structure : `skills/<id>/SKILL.md` + `references/`, `templates/`, `scripts/`, `agents/`. Métadonnées `name`, `description`, `license`, `metadata.origin` (`ECC`, `community`).

Thèmes réellement présents, par volume approximatif :

| Famille | Exemples |
|---|---|
| Ingénierie logicielle | `tdd-workflow`, `verification-loop`, `security-review`, `coding-standards`, `contract-first`, `error-handling`, `e2e-testing`, `git-workflow`, `docs-governance` |
| Revue / qualité | `conventional-commit-review`, `issue-review`, `module-regression`, `module-governance`, `plankton-code-quality`, `delivery-gate`, `skill-comply` |
| Sécurité | `security-review`, `security-scan`, `agent-security-hardening`, `web-perimeter-owasp-2025-audit`, `gateguard`, `safety-guard`, `defi-amm-security`, `llm-trading-agent-security` |
| Mémoire / apprentissage | `continuous-learning` (**déprécié**), `continuous-learning-v2`, `unified-memory`, `knowledge-ops`, `context-and-decisions`, `strategic-compact` |
| Orchestration / agents | `orch-*`, `team-*`, `autonomous-loops`, `agent-harness-construction`, `agent-eval`, `eval-harness`, `parallel-execution-optimizer` |
| Langages / frameworks | `python-patterns`, `python-testing`, `django-*`, `fastapi-patterns`, `golang-*`, `rust-*`, `kotlin-*`, `react-*`, `vue-patterns`, `springboot-*`… |
| Réseau / infra | `network-bgp-diagnostics`, `network-config-validation`, `network-interface-health`, `netmiko-ssh-automation`, `cisco-ios-patterns`, `homelab-*` |
| Métier / hors périmètre SentinelX | marketing, `brand-*`, `investor-*`, `content-engine`, `seo`, `x-api`, `healthcare-*`, `ito-*`, `prediction-market-*`, `video-*`, `manim-video`, `remotion-video-creation`, `social-publisher`, `esign-field-placement` |

### 3.3 Commandes, règles, workflows

- **99 commandes** `commands/*.md` (slash-commands) ; **≈35** répliquées dans `.opencode/commands/`.
- **`rules/`** : 21 familles (`common`, `python`, `golang`, `rust`, `typescript`, `web`, `react`, …). `rules/python/` contient `coding-style.md`, `patterns.md`, `security.md`, `testing.md`, `fastapi.md`, `hooks.md` ; `rules/common/` contient `agents.md`, `code-review.md`, `coding-style.md`, `development-workflow.md`, `git-workflow.md`, `hooks.md`, `patterns.md`, `performance.md`, `security.md`, `testing.md`.
- **`workflows/`** : un seul workflow réel (`orch-review.workflow.js`) + README.
- **`hooks/`** : `hooks.json` (catalogue Claude Code, matchers `Bash`/`Write`/`Edit`/`.*`), `hooks.metadata.json` (identifiants, descriptions, empreintes), déclinaisons `antigravity`, `codex`, `qoder`, `hermes`, `memory-persistence`.
- **`scripts/`** : installateurs (`install-apply.js`, `install-guided.js`, `install-plan.js`), audits (`harness-audit.js`, `platform-audit.js`, `operator-readiness-dashboard.js`), gestion de sessions (`sessions-cli.js`, `session-inspect.js`), mémoire (`memory.js`, `memory-mcp.mjs`), skills (`skills-health.js`, `skill-create-output.js`), coordination (`orchestrate-worktrees.js`, `worktree-lifecycle.js`), plus 64 scripts de hooks.

### 3.4 Points d'extension « produits »

- **AgentShield** : **absent du dépôt** sous forme de code. Il est référencé depuis `skills/security-scan/SKILL.md` et `commands/security-scan.md` comme paquet npm externe (`npx ecc-agentshield`, `npm install -g ecc-agentshield`, dépôt `github.com/affaan-m/agentshield`).
- **ECC Memory Vault** : binaire `ecc-memory-mcp` distribué par le paquet npm `ecc-universal`, non présent dans le clone.
- **ECC 2.0 (`ecc2/`)** : Rust, alpha, 21 fichiers source, `Cargo.toml`.

---

## 4. Évaluation réelle de l'intégration OpenCode

**[VÉRIFIÉ]** L'adaptateur OpenCode est réel et documenté, mais **partiel** : il ne transporte pas le catalogue de hooks Claude Code.

### 4.1 Ce que déclare `.opencode/opencode.json`

| Élément | Contenu observé |
|---|---|
| `default_agent` | `build` |
| `instructions` | 14 fichiers : `AGENTS.md`, `CONTRIBUTING.md`, `instructions/INSTRUCTIONS.md` + 11 `skills/*/SKILL.md` (`tdd-workflow`, `security-review`, `coding-standards`, `frontend-patterns`, `frontend-slides`, `backend-patterns`, `e2e-testing`, `verification-loop`, `api-design`, `strategic-compact`, `eval-harness`) |
| `skills.paths` | `["../skills"]` |
| `agent` | 1 agent primaire (`build`) + 25 sous-agents, chacun avec `mode: subagent`, `prompt: {file:prompts/agents/*.txt}` et une matrice `tools` (`write`/`edit` à `false` pour la plupart des reviewers) |
| `command` | ≈35 commandes avec `template: {file:commands/*.md}` et `subtask: true` pour les commandes déléguées |
| `permission` | `"mcp_*": "ask"` uniquement |

**[VÉRIFIÉ]** Aucun `model` n'est assigné par agent dans `opencode.json` : le frontmatter `model: sonnet|haiku|opus` des `agents/*.md` **n'est pas repris** par l'adaptateur OpenCode. Le choix de modèle reste donc au harnais, pas au catalogue.

### 4.2 Le plugin : ce qui est réellement porté

**[VÉRIFIÉ]** `.opencode/plugins/ecc-hooks.ts` (368 lignes) expose deux surfaces : une fabrique V1 (compatibilité, utilisée par les tests) et un export par défaut V2 `{ id, setup(ctx) }` réellement chargé par OpenCode 2.x.

Hooks V2 effectivement enregistrés (`ecc-runtime.ts`, lignes 642-652) :

```
file.edited, tool.execute.before, tool.execute.after, session.created,
session.idle, session.deleted, file.watcher.updated, todo.updated,
shell.env, experimental.session.compacting, permission.ask
```

Comportements réellement implémentés : formatage `npx prettier --write <fichier>` après édition, `npx tsc --noEmit` pour les projets TypeScript, avertissement `console.log` (audit `fs` + regex), suivi d'exécution de skills (`skill-run-tracker.js`), injection d'environnement de shell, événements de session, évaluation de permission (refus par défaut en cas d'erreur de traitement).

### 4.3 Ce qui n'est **pas** porté (écart majeur)

**[VÉRIFIÉ]** `hooks/hooks.json` déclare ~10 hooks `PreToolUse`, 2 `UserPromptSubmit`, 4 `Stop`, etc., adossés à des scripts de `scripts/hooks/` : `gateguard-fact-force.js`, `hookify-runtime.js`, `config-protection.js`, `mcp-health-check.js`, `context-gate.js`, `suggest-compact.js`, `doc-file-warning.js`, `governance-capture.js`, `observe-runner.js`, `session-end.js`, `evaluate-session.js`, `cost-tracker.js`, `format-typecheck`, `desktop-notify`, `plan-canvas-*`.

Ces scripts sont conçus pour le harnais Claude Code : ils résolvent leur racine via `CLAUDE_PLUGIN_ROOT` / `CLAUDE_CONFIG_DIR` (~/.claude) et passent par `plugin-hook-bootstrap.js` / `lifecycle-hook-bootstrap.js`. **Aucun n'est appelé par l'adaptateur OpenCode.** Les fonctions suivantes sont donc absentes en OpenCode : GateGuard (blocage du premier accès en écriture), Hookify (règles locales), protection des fichiers de configuration lint/format, health-check MCP, context gate, persistance de session/mémoire, suivi de coûts, notifications bureau.

### 4.4 Autres limitations observées

- **[VÉRIFIÉ]** Le README OpenCode stipule que sans `.opencode/dist/` compilé (`node scripts/build-opencode.js`), OpenCode « détecte les slash-commands mais ignore silencieusement les hooks et outils du plugin ».
- **[VÉRIFIÉ]** L'adaptateur lance des binaires tiers (`npx prettier`, `npx tsc`) via `child_process.spawn`, résolus dans le projet courant : dépendance implicite à un projet Node.
- **[VÉRIFIÉ]** `INSTALLATION.md`/`MIGRATION.md` revendiquent une « parité complète » des hooks ; le code montre une **couverture partielle** (11 événements, sous-ensemble fonctionnel). Les affirmations marketing du dépôt ne doivent pas être reprises comme des faits.
- **[VÉRIFIÉ]** L'installateur cible aussi `opencode` (`installs` → `OPENCODE_CONFIG_DIR`, `XDG_CONFIG_HOME/opencode` ou `~/.config/opencode`), donc une installation ECC modifierait la configuration OpenCode de l'utilisateur — exclu par cette mission.

---

## 5. Audit de sécurité (code externe non approuvé)

### 5.1 Méthode

**[VÉRIFIÉ]** Audit **statique uniquement** : lecture des installateurs, des hooks, du plugin OpenCode, des configs MCP, des `SKILL.md` et des agents ; recherches de motifs (`fetch`, `http`, `axios`, `curl`, `| sh`, `homedir`, `telemetry`, motifs de clés) ; aucune exécution. Un script non exécuté ne peut pas être certifié sûr au runtime : les conclusions sont donc bornées au code lu.

### 5.2 Résultats par surface

| # | Surface | Constat | Preuve | Niveau |
|---|---|---|---|---|
| 1 | `install.sh` | Simple wrapper bash : détection du vrai shell, résolution du chemin réel, `npm install --ignore-scripts --no-audit --no-fund` si `node_modules` absent, puis `exec node scripts/install-apply.js`. Pas de `curl \| sh`, pas de téléchargement de binaire. | `install.sh` (1-47) | Faible |
| 2 | `scripts/install-apply.js` | Installateur Node : 19 cibles (`claude`, `claude-project`, `cursor`, `antigravity`, `codex`, `copilot`, `gemini`, **`opencode`**, `codebuddy`, `joycode`, `qwen`, `zed`, `hermes`, `openclaw`, `kimi`, `adal`, `grok`, `mistral-vibe`…). Écrit dans `~/.claude`, `~/.config/opencode`, `~/.codex`, `~/.qwen`, `./.cursor`, `./.agents`, `./.github`… Hooks soumis à un consentement explicite (`--enable-hooks`, `--consent-hooks`, `--trust`). | `install-apply.js` help, `scripts/lib/install-manifests.js:8` | **Élevé** (portée système) |
| 3 | Réseau depuis les hooks | Aucun appel réseau dans `scripts/hooks/*.js` ni dans `.opencode/plugins/**` : les occurrences de `https://` sont des commentaires ou des liens de documentation. | `grep -rn "fetch(\|http\|axios\|curl"` | Faible |
| 4 | Écritures hors workspace | Les hooks persistent de l'état local dans le `HOME` : `~/.claude/metrics/costs.jsonl` (coûts), état de session, skills appris (`~/.claude/skills/learned/`), règles locales lues depuis `<projet>/.claude/hookify.*.local.md`. Aucune exfiltration observée statiquement. | `cost-tracker.js:7`, `evaluate-session.js:92`, `hookify-runtime.js:285-374` | Moyen |
| 5 | `hooks/hooks.json` | Hooks écrits en `node -e "…"` d'une seule ligne, avec résolution de racine extrêmement dense (recherche dans les caches de plugins Claude). Illisible, donc difficile à auditer et à maintenir ; toute divergence silencieuse est plausible. | `hooks/hooks.json` | Moyen |
| 6 | GateGuard / Hookify / config-protection | Hooks **bloquants** : refus du premier `Edit/Write` par fichier, évaluation de règles locales du projet, blocage de la modification des configs de lint/format. Volonté défensive, mais ce sont des points d'exécution automatique dans le harnais. | `hooks.metadata.json`, `scripts/hooks/gateguard-fact-force.js`, `hookify-runtime.js` | Moyen |
| 7 | MCP | `.mcp.json` : `npx -y chrome-devtools-mcp@1.10.1` (version épinglée). `mcp-configs/mcp-servers.json` : une trentaine de serveurs, plusieurs **non épinglés** (`@modelcontextprotocol/server-*`, `firecrawl-mcp`, `@upstash/context7-mcp@latest`), des endpoints HTTP distants, des placeholders `YOUR_*_HERE`. Aucun serveur n'est lancé par défaut, mais `npx -y` = exécution de code tiers depuis le registre npm à la première utilisation. | `.mcp.json`, `mcp-configs/mcp-servers.json` | **Élevé** si activé |
| 8 | AgentShield | **Code absent du clone.** Utilisé via `npx ecc-agentshield` / `npm i -g ecc-agentshield` (dépôt externe). Propose `scan --fix` (mutation de configuration), `--opus` (appel modèle), et une GitHub Action tierce. Non auditable ici. | `skills/security-scan/SKILL.md:32-124`, `commands/security-scan.md:25` | **Élevé** (chaîne d'approvisionnement) |
| 9 | Plugin OpenCode | Exécute `npx prettier --write` et `npx tsc --noEmit` sur les fichiers édités (résolution par gestionnaire de paquets du projet). Le code contient une défense explicite contre les commandes chaînées (`prettier --write x.ts & curl evil.co`). Refus par défaut si l'évaluation de permission lève une erreur. | `.opencode/plugins/lib/ecc-runtime.ts:199,320,613` | Moyen |
| 10 | Secrets dans le dépôt | Aucun secret réel : le scan de motifs (`AKIA…`, `sk-ant-…`, `ghp_…`, clés privées PEM) ne renvoie que des fixtures de test (`tests/…`) et des exemples de documentation. `.env.example` ne contient que des placeholders. | scan de motifs | Faible |
| 11 | `curl \| sh` | Aucune occurrence exécutable par un script du dépôt ; les occurrences sont des consignes de sécurité (agents/skills) ou de la documentation (`MIGRATION.md` montre l'installateur OpenCode officiel). | `grep -rn "curl.*\| *sh"` | Faible |
| 12 | Injection de prompt | Les agents embarquent un bloc « Prompt Defense Baseline » (anti-injection, anti-fuite). Les skills `tdd-workflow` traitent explicitement les `*.plan.md` comme **données non fiables** et refusent `curl \| sh`. Point positif. À l'inverse, les instructions « MUST BE USED », « Use PROACTIVELY », « Automatically activated » sont des **directives d'auto-invocation** qui, dans un autre harnais, imposent des comportements non sollicités. | `agents/*.md`, `skills/tdd-workflow/SKILL.md:27-37` | Moyen |
| 13 | Autonomie et Git | Plusieurs agents exécutent des opérations Git : `gan-generator` (`git commit`), `opensource-forker`/`opensource-packager` (commit/push de release), `loop-operator`/`autonomous-loops` (boucles autonomes). `agent-evaluator` et `commit-reviewer` sont au contraire explicitement en lecture seule. | `agents/gan-generator.md:42,56`, `agents/opensource-forker.md:151` | **Élevé** (gouvernance) |
| 14 | Dépendances | Node : `@iarna/toml`, `ajv`, `js-yaml`, `sql.js`, `zod` (épinglées) ; dev : `typescript`, `eslint`, `express`, `@x402/*`. Python (`pyproject.toml`) : paquet `llm-abstraction` (deps `anthropic`, `openai`) — sans rapport avec les skills, utile seulement au sous-projet LLM. Aucune dépendance native déclarée côté Node. | `package.json`, `pyproject.toml` | Faible |
| 15 | Téléchargements/exécutions secondaires | `scripts/auto-update.js` fait un `git pull` puis réinstalle les cibles gérées (spawn) : opération réseau + écriture hors workspace, à autorisation explicite. `scripts/grok-install.js`, `scripts/uninstall.js`, `scripts/repair.js` modifient des installations. | `scripts/auto-update.js` | Moyen |

### 5.3 Synthèse du risque

**[VÉRIFIÉ]** Aucune preuve statique d'exfiltration de données, de backdoor ou de secret embarqué dans le clone examiné. Le risque réel d'ECC pour SentinelX n'est **pas** un code malveillant identifié, mais :

1. **la portée d'écriture de l'installateur** (HOME + 19 harnais) ;
2. **l'exécution automatique de code tiers** (`npx -y` non épinglés, AgentShield externe) ;
3. **des hooks bloquants opaques** (une ligne illisible par hook) ;
4. **des agents autonomes** capables de commit/push ;
5. **une mémoire/learning qui écrit hors du dépôt** et pourrait concurrencer les références canoniques.

**[PROPOSITION]** Pour SentinelX, la seule posture acceptable en phase 2 est : **copie sélective de fichiers Markdown**, sans installateur, sans hook, sans MCP, sans binaire externe, avec attribution MIT et épinglage du commit source.

---

## 6. Composants recommandés — évaluation détaillée

Légende des décisions : **Conserver** (valeur claire, adaptation mineure) · **Adapter** (intéressant, réécriture nécessaire) · **Écarter**.

### 6.1 `python-reviewer` — **Adapter**

| Critère | Évaluation |
|---|---|
| Nom | `python-reviewer` |
| Source | `agents/python-reviewer.md` (107 l.), `agents/python-reviewer.txt` dans `.opencode/prompts/agents/` ; entrée `python-reviewer` dans `.opencode/opencode.json` (tools `read`/`bash`, `write`/`edit` = false) |
| Fonction | Revue Python : sécurité (injection SQL/commande, traversal, `eval/exec`, secrets, crypto faible, `yaml.load`), gestion d'erreurs (`except: pass`), typage, idiomes, concurrence, style PEP 8 ; exécute `git diff -- '*.py'` puis ruff/mypy/pylint/black si présents. |
| Dépendances | Modèle `sonnet` (frontmatter, non repris par OpenCode) ; outils `Read/Grep/Glob/Bash` ; ruff/mypy/pylint **non installés** dans le venv SentinelX (`venv/bin` ne contient que `pytest` parmi les outils listés) ; aucune dépendance npm. |
| Intérêt SentinelX | **Très élevé.** Le cœur produit est Python 3.11+ ; la checklist recoupe directement les règles non négociables (`ZERO print()`, typage obligatoire, `sqlite3` confiné à `core/database.py`, pas de calcul de score hors `core/risk_scorer.py`) — qu'il faut **ajouter**, ECC ne les connaît pas. |
| Conflits | « MUST BE USED for Python projects » (auto-invocation) ; commandes de lint non disponibles ; format de sortie non aligné sur les verdicts SentinelX ; ignore les contrats `Finding`, la politique de tests ciblés et le pipeline DISCOVER→VERIFY. |
| Adaptation | Retirer les directives d'auto-invocation et la ligne `model:` ; ajouter les 8 règles architecturales de `MASTER-REFERENCE.md` §4 ; remplacer ruff/mypy par `python -m py_compile` + `pytest --collect-only` + lecture ciblée (ou déclarer les outils optionnels) ; restreindre à la lecture ; production d'un rapport au format SentinelX (fichier:ligne, sévérité, preuve). |
| Décision proposée | **Adapter** (≈1 j) |

### 6.2 `security-reviewer` + skill `security-review` — **Adapter**

| Critère | Évaluation |
|---|---|
| Nom | `security-reviewer` (agent) et `security-review` (skill) |
| Source | `agents/security-reviewer.md` (117 l.), `skills/security-review/SKILL.md` (511 l.) ; prompt OpenCode `.opencode/prompts/agents/security-reviewer.txt` ; dans `opencode.json`, cet agent a **`write: true`, `edit: true`** |
| Fonction | Détection de vulnérabilités web (OWASP Top 10), secrets, validation d'entrées, auth, dépendances ; checklist de patterns avec sévérités ; protocole d'urgence. La skill fournit la checklist détaillée et des exemples TypeScript/`zod`. |
| Dépendances | Modèle `sonnet` ; `npm audit`, `eslint-plugin-security` (non pertinents pour SentinelX) ; skill = texte pur. |
| Intérêt SentinelX | **Élevé mais décalé.** La structure (OWASP, sévérités, protocole d'urgence) est réutilisable ; le contenu technique est centré web/JS alors que SentinelX est un CLI réseau Python manipulant XML nmap, sous-processus, coffre de credentials, sessions SSH/SMB, rapports Jinja2. |
| Conflits | Accès écriture accordé au reviewer (viole « aucun accès automatique en écriture au code ») ; commandes npm ; « Success Metrics » et « emergency » impliquent des actions ; la skill mentionne l'agent comme auto-déclenché. |
| Adaptation | Réécrire le périmètre : injection de commandes (`subprocess` argv, jamais `shell=True`), parsing XML non fiable (entités externes, XXE), traversal sur chemins de rapports/vault, gestion des secrets et du keyring, permissions fichiers, confirmation `(y/n)` avant action réseau, interdiction d'exécution root (`DEC-05`), absence de scan spontané. Lecture seule stricte. |
| Décision proposée | **Adapter** (≈1,5 j) — l'agent **et** la checklist, fusionnés en un seul document pour éviter la duplication agent/skill. |

### 6.3 `architect` — **Conserver (contenu) / ne pas dupliquer le rôle**

| Critère | Évaluation |
|---|---|
| Nom | `architect` |
| Source | `agents/architect.md` (220 l.), tools `Read/Grep/Glob` (lecture seule), `model: opus` ; prompt `.opencode/prompts/agents/architect.txt` |
| Fonction | Analyse de l'état, exigences, proposition de conception, arbitrage (Pros/Cons/Alternatives/Decision), modularité, scalabilité, ADR. |
| Dépendances | Modèle `opus` (Claude) ; lecture seule ; aucun outil externe. |
| Intérêt SentinelX | Moyen. La trame « Trade-Off Analysis » et la structure ADR sont utiles, mais le rôle d'architecte est **déjà défini** par `docs/SENTINELX-AGENT-ROUTING-ARCHITECTURE.md` §2/§7.1 (Opus 4.8, propose mais ne décide pas). |
| Conflits | « Use PROACTIVELY when … making architectural decisions » — un agent ECC pourrait se croire autorisé à trancher ; vocabulaire « Decision: final choice » contraire à « aucune décision architecturale automatique ». |
| Adaptation | Ne garder, si le propriétaire le souhaite, que la **trame de proposition** (sections à remplir), intégrée comme checklist du rôle Opus existant ; supprimer toute formule de décision. |
| Décision proposée | **Adapter** en trame courte (≈0,25 j) — **pas** d'agent autonome supplémentaire. |

### 6.4 `planner` — **Adapter (trame)**

| Critère | Évaluation |
|---|---|
| Nom | `planner` |
| Source | `agents/planner.md` (221 l.), lecture seule, `model: opus` |
| Fonction | Découpage d'un plan : exigences, analyse d'architecture, étapes (chemins, dépendances, complexité, risques), ordre d'implémentation, critères de succès, format de plan Markdown. |
| Dépendances | Aucune (lecture seule). |
| Intérêt SentinelX | Moyen-élevé : la trame de plan (étapes → fichiers → tests → risques) ressemble à ce que la gouvernance attend à l'Étape 2, mais **sans** les éléments obligatoires SentinelX (niveau R, carte d'impact documentaire, autorisation propriétaire, whitelist de fichiers). |
| Conflits | « Automatically activated for planning tasks » ; absence de la notion d'autorisation ; le plan produit n'est pas rattaché à un ticket. |
| Adaptation | Réécrire la trame pour y injecter : fiche de ticket (Étape 0), carte d'impact documentaire, niveau R0–R3, fichiers autorisés, conditions d'arrêt. |
| Décision proposée | **Adapter** (≈0,5 j), fusionné avec la trame `architect` en un seul document « plan de lot ». |

### 6.5 `tdd-guide` + skill `tdd-workflow` — **Adapter**

| Critère | Évaluation |
|---|---|
| Nom | `tdd-guide`, skill `tdd-workflow` |
| Source | `agents/tdd-guide.md` (100 l., `write`/`edit`/`bash` = true), `skills/tdd-workflow/SKILL.md` (594 l.) |
| Fonction | Cycle RED→GREEN→REFACTOR, couverture ≥ 80 %, types de tests, cas limites, handoff depuis un `*.plan.md` traité comme entrée non fiable. |
| Dépendances | `npm test`, `npm run test:coverage`, Playwright (E2E) — inadaptés ; aucun paquet Python requis. |
| Intérêt SentinelX | Moyen. La discipline RED/GREEN et le traitement « plan = données non fiables » sont excellents. Mais SentinelX pratique déjà des tests ciblés pytest et **réserve la suite complète** ; le seuil « 80 % partout » n'est pas une exigence du projet et créerait une règle concurrente. |
| Conflits | Accès écriture ; seuil de couverture importé ; commandes npm ; « MUST »/« ALWAYS » sur des pratiques non adoptées (ex. E2E Playwright). |
| Adaptation | Conserver le cycle et la section « plan non fiable » ; remplacer les commandes par le protocole §11 de `MASTER-REFERENCE.md` (`HOME` isolé, `umask 022`, pytest ciblé) ; supprimer le seuil chiffré au profit d'« exigence explicite du ticket » ; retirer l'écriture. |
| Décision proposée | **Adapter** (≈0,5 j) en **checklist**, pas en agent. |

### 6.6 `code-reviewer` — **Conserver (cœur) avec adaptation ciblée**

| Critère | Évaluation |
|---|---|
| Nom | `code-reviewer` |
| Source | `agents/code-reviewer.md` (323 l.), tools `Read/Grep/Glob/Bash` (lecture seule), `model: sonnet` |
| Fonction | Revue par gravité CRITICAL→LOW, filtrage par confiance (« >80 % sûr »), **Pre-Report Gate** en 4 questions (ligne exacte, mode de défaillance concret, contexte lu, sévérité défendable), preuve obligatoire pour HIGH/CRITICAL, format de rapport + tableau de synthèse, addendum « revue de code généré par IA » (régressions, frontières de confiance, dérive d'architecture, coût). |
| Dépendances | Aucune (texte). |
| Intérêt SentinelX | **Le plus élevé du catalogue.** Le Pre-Report Gate et l'exigence de preuve correspondent exactement à la règle SentinelX « les rapports doivent être vérifiés contre le code » et à la culture anti-faux-positif du projet. |
| Conflits | Section « Approval Criteria » : `Approve` / `Warning` / `Block` → un agent ECC pourrait se croire autorisé à approuver une livraison. Références à `CLAUDE.md`, JSDoc, limites de taille de fichiers JS. |
| Adaptation | Remplacer les verdicts par le vocabulaire SentinelX `CONFORME` / `CONFORME AVEC RÉSERVES` / `NON CONFORME` + mention explicite « verdict technique, non acceptation produit » ; citer `AGENTS.md`, `MASTER-REFERENCE.md` et la spec du ticket au lieu de `CLAUDE.md` ; conserver le reste quasi tel quel. |
| Décision proposée | **Conserver** le cœur (≈0,5 j d'adaptation) |

### 6.7 `doc-updater` — **Écarter (réécriture complète nécessaire)**

| Critère | Évaluation |
|---|---|
| Nom | `doc-updater` |
| Source | `agents/doc-updater.md` (116 l., `write`/`edit`/`bash` = true, `model: haiku`) |
| Fonction | Génère `docs/CODEMAPS/*` (index, frontend, backend, database, integrations, workers) via `npx tsx scripts/codemaps/generate.ts`, `madge`, `jsdoc2md` ; met à jour READMEs. |
| Dépendances | Chaîne Node/TS (madge, jsdoc2md, tsx) ; `model: haiku`. |
| Intérêt SentinelX | Faible en l'état : l'outillage est JS, les codemaps n'existent pas dans SentinelX, et la gouvernance documentaire (MASTER-REFERENCE, TRACKING, carte d'impact 7bis) est déjà définie et plus exigeante. |
| Conflits | Écriture de documentation sans périmètre autorisé ; modèle d'arborescence étranger ; aucun contrôle d'impact documentaire. |
| Adaptation | Ne réutiliser que l'**idée** « doc dérivée du code réel ». Un agent Doc Updater SentinelX devrait être réécrit sur nos documents, avec écriture limitée aux fichiers autorisés et interdiction de créer une décision. |
| Décision proposée | **Écarter** le fichier ; garder le besoin pour un futur ticket SentinelX. |

### 6.8 `build-error-resolver` — **Adapter (réécriture ciblée)**

| Critère | Évaluation |
|---|---|
| Nom | `build-error-resolver` |
| Source | `agents/build-error-resolver.md` (123 l., `write`/`edit`/`bash` = true) |
| Fonction | Résolution d'erreurs de build **TypeScript/JS** : `tsc --noEmit`, webpack, Next.js, imports manquants, table de correctifs minimaux, interdiction de refactorisation. |
| Dépendances | Chaîne TypeScript. |
| Intérêt SentinelX | Moyen : la **discipline** (« minimal diffs », « no architecture changes ») est précieuse ; le contenu est inutilisable tel quel (SentinelX n'a pas de build TS). |
| Conflits | Écriture ; périmètre JS ; aucun contrôle d'autorisation. |
| Adaptation | Réécrire pour Python : `ImportError`/`ModuleNotFoundError`, erreurs de collecte pytest, imports circulaires, `py_compile`, erreurs d'environnement venv, `umask 022`. Interdire la modification hors fichiers autorisés et exiger un ticket. |
| Décision proposée | **Adapter** (≈0,5 j) — utile pour les régressions d'import et de collecte. |

### 6.9 AgentShield — **Écarter (phase 1)**

| Critère | Évaluation |
|---|---|
| Nom | AgentShield (`ecc-agentshield`) |
| Source | **Aucun code dans le clone.** Références : `skills/security-scan/SKILL.md`, `commands/security-scan.md`, `.opencode/commands/security-scan.md`, mentions dans `README.md`, `SPONSORS.md`, guides. Paquet externe `github.com/affaan-m/agentshield` / npm. |
| Fonction déclarée | Audit de configuration d'agent (`.claude/`) : secrets, listes d'autorisation, MCP risqués, injection dans les hooks, agents sur-permissionnés ; sorties text/json/markdown/html ; `--fix` pour corrections « sûres ». |
| Dépendances | `npx`/`npm i -g` (réseau), modèle optionnel (`--opus`), GitHub Action tierce. |
| Intérêt SentinelX | Potentiellement réel : SentinelX construit précisément un environnement d'agents et devra auditer ses propres configs/hooks/permissions. Mais l'outil n'est pas auditable dans ce clone. |
| Conflits | Installation réseau, `npx` non épinglé dans la skill, `--fix` qui mute la configuration, action CI tierce, gouvernance « aucun outil non approuvé ». |
| Adaptation | Si retenu plus tard : version **épinglée**, exécution en environnement isolé, `scan` seul (jamais `--fix`), sortie brute conservée comme preuve, audit préalable du paquet. **Aucune décision en phase 1.** |
| Décision proposée | **Écarter** pour la phase 2 ; réévaluer comme ticket séparé. |

### 6.10 Skill `verification-loop` — **Adapter (le meilleur apport structurel)**

| Critère | Évaluation |
|---|---|
| Nom | `verification-loop` |
| Source | `skills/verification-loop/SKILL.md` (150 l.), chargée par défaut dans `.opencode/opencode.json` (`instructions`) |
| Fonction | Six phases : build, type check, lint, tests + couverture, grep sécurité, revue du diff → **rapport PASS/FAIL**. Gère explicitement `set -o pipefail` pour ne pas masquer le code retour derrière `tail`/`sed`, et évite le SIGPIPE. |
| Dépendances | Aucune (texte) ; commandes npm/pyright à remplacer. |
| Intérêt SentinelX | **Élevé.** Correspond au « Rapport final vérifiable » et à la procédure §11 de `MASTER-REFERENCE.md`. Le détail `pipefail` est exactement l'exigence de préservation du code retour de la gouvernance. |
| Conflits | Commandes JS/TS ; notion de « before creating a PR » sans autorisation Git ; ne connaît pas l'isolation `HOME`/`umask 022` ni la règle « tests ciblés seulement ». |
| Adaptation | Réécrire la phase 1-6 avec : `git rev-parse HEAD`, `git status --porcelain`, `git diff --check`, pytest ciblé (`HOME` isolé, `umask 022`), absence de `print()` vérifiée, imports `sqlite3` confinés, confirmation réseau. Conserver la structure et l'exigence de code retour. |
| Décision proposée | **Adapter** (≈1 j) — c'est la **première brique** à produire. |

### 6.11 Synthèse des composants candidats

| Nom | Source | Décision | Effort |
|---|---|---|---|
| `code-reviewer` | `agents/code-reviewer.md` | Conserver (adaptation ciblée) | 0,5 j |
| `verification-loop` | `skills/verification-loop/` | Adapter | 1 j |
| `python-reviewer` | `agents/python-reviewer.md` | Adapter | 1 j |
| `security-reviewer` + `security-review` | `agents/security-reviewer.md`, `skills/security-review/` | Adapter | 1,5 j |
| `tdd-workflow` | `skills/tdd-workflow/` | Adapter | 0,5 j |
| `build-error-resolver` | `agents/build-error-resolver.md` | Adapter (réécriture Python) | 0,5 j |
| `planner` + `architect` | `agents/planner.md`, `agents/architect.md` | Adapter en trames | 0,75 j |
| `doc-updater` | `agents/doc-updater.md` | Écarter | 0 |
| AgentShield | externe (npm) | Écarter (réévaluer) | 0 |

---

## 7. Composants inutiles pour SentinelX

| Composant | Volume / source | Motif d'exclusion |
|---|---|---|
| Agents de langages hors Python | ~40 fichiers `agents/*-reviewer.md`, `*-build-resolver.md` (Go, Java, Kotlin, Rust, PHP, Ruby, C#, Swift, Dart/Flutter, C++, F#, Vue, React, TS, Django, FastAPI, database, MLE) | SentinelX est un produit Python unique ; aucun besoin, coût de maintenance et de contexte. |
| Agents métier | `marketing-agent`, `chief-of-staff`, `seo-specialist`, `homelab-architect`, `network-architect`, `healthcare-reviewer`, `opensource-*`, `gan-*`, `agent-evaluator`, `spec-miner`, `silent-failure-hunter`, `performance-optimizer`, `refactor-cleaner` | Hors périmètre produit ; certains dupliquent des rôles déjà attribués. |
| ~290 skills hors sujet | marketing/brand/investor/content, verticales (healthcare, defi, prediction-market, x402, ito), vidéo/manim/remotion, social, homelab, `*-patterns` de 25 langages | Aucune valeur pour un CLI d'audit réseau Python ; volume de contexte ingérable. |
| `rules/` (21 familles) | `rules/common`, `rules/python`, 19 autres | `rules/common` duplique `AGENTS.md`/`MASTER-REFERENCE.md` ; seul `rules/python/*` apporte un complément, et il est moins précis que nos règles non négociables. |
| `hooks/` et `scripts/hooks/` (64 scripts) | `hooks/hooks.json`, `scripts/hooks/*` | Conçus pour Claude Code (résolution `~/.claude`, `CLAUDE_PLUGIN_ROOT`), non portés par l'adaptateur OpenCode, non auditables à l'exécution ici ; hooks bloquants opaques. |
| `.opencode/plugins/` | `ecc-hooks.ts`, `ecc-runtime.ts` (~650 l.), 9 outils TS | Exécute `npx prettier`/`npx tsc` sur un projet Python (sans effet utile), dépend de `.opencode/dist` compilé, et n'apporte aucun contrôle conforme à notre gouvernance. |
| `mcp-configs/` | `mcp-servers.json`, `.mcp.json` | Une trentaine de serveurs `npx -y`/HTTP non épinglés ; aucun besoin identifié ; surface d'attaque et coût de contexte. |
| `ecc2/` | Rust, 21 fichiers, alpha | Plan de contrôle concurrent de nos outils ; non GA selon son propre README. |
| `docker/` (333 f.), `pi/` (223 f.), `plugins/`, `legacy-command-shims/`, `scaffolds/`, `examples/`, `assets/` | — | Empaquetage multi-harnais, sans rapport avec SentinelX. |
| Déclinaisons par harnais | `.claude/`, `.cursor/`, `.codex/`, `.gemini/`, `.kiro/`, `.kimi/`, `.qwen/`, `.zed/`, `.hermes/`, `.openclaw/`, `.adal/`, `.trae/`, `.antigravity-plugin/`, `.codex-plugin/`, `.grok-plugin/`, `.qoder-plugin/`, `.pr/` | SentinelX n'utilise qu'OpenCode + ses points d'entrée existants. |
| `docs/` (1 550 f., 19 Mo) et `tests/` (646 f.) | — | Documentation et tests du projet ECC lui-même ; seul intérêt : guides de sécurité, dont les principes sont déjà couverts. |
| `continuous-learning` (v1) | `skills/continuous-learning/` | Explicitement **déprécié** par ECC lui-même au profit de `continuous-learning-v2`. |
| Mémoire (`unified-memory`, `memory.js`, `memory-mcp.mjs`, `knowledge-ops`, `context-and-decisions`) | — | Créerait une seconde mémoire opérationnelle en concurrence avec `MASTER-REFERENCE.md` et `IMPLEMENTATION-TRACKING.md`, qui sont la seule source de vérité. |
| Boucles autonomes | `autonomous-loops`, `continuous-agent-loop`, `orch-*`, `team-*`, `loop-operator`, `workflows/orch-review.workflow.js` | Contredit « un seul agent responsable par ticket », « aucune acceptation automatique », « aucun accès automatique en écriture ». |

---

## 8. Conflits avec la gouvernance SentinelX

| # | Règle SentinelX (référence) | Élément ECC | Nature du conflit | Traitement proposé |
|---|---|---|---|---|
| 1 | Le propriétaire est l'autorité finale ; aucun agent n'accepte une livraison (`MASTER-REFERENCE.md` §12, `SENTINELX-AGENT-ROUTING-ARCHITECTURE.md` §2) | `code-reviewer` : « Approval Criteria — Approve » ; `security-reviewer` : « Success Metrics » ; agents « MUST BE USED » | Vocabulaire d'approbation produit dans un artefact technique | Remplacer par `CONFORME` / `CONFORME AVEC RÉSERVES` / `NON CONFORME` + mention « verdict technique » |
| 2 | Un ticket = **un** agent responsable, désigné (`ROUTING` §1) | `PROACTIVELY`, « Automatically activated », 25 sous-agents, `orchestrate`, `team-*`, `orch-*` | Auto-invocation et orchestration non sollicitées | Supprimer toute formule d'auto-déclenchement ; l'invocation reste explicite |
| 3 | Aucun accès automatique en écriture au code | `security-reviewer`, `tdd-guide`, `build-error-resolver`, `doc-updater`, `refactor-cleaner`, `database-reviewer` : `write`/`edit` = true dans `opencode.json` | Écriture accordée par défaut | Tous les composants retenus = **lecture seule** |
| 4 | Aucune opération Git destructive/administrative sans autorisation (`ROUTING` §5 Étape 8) | `gan-generator` (`git commit`), `opensource-forker/packager` (commit/push), `auto-update.js` (`git pull`) | Git automatique | Écarter ces agents ; conserver la règle « Git non destructif par défaut » |
| 5 | Documents canoniques = seule source de vérité ; aucune décision automatique | Mémoire ECC (`~/.claude`, `.ecc/memory`), `continuous-learning` (skills appris), `knowledge-ops` | Création d'une seconde mémoire décisionnelle | Écarter tout mécanisme de mémoire ; `MASTER-REFERENCE` reste canonique |
| 6 | Rapports vérifiés contre le code ; pas de faux positif (`ROUTING` §6.9-10) | `code-reviewer` (Pre-Report Gate), `verification-loop` (pipefail) | **Convergence** — pas un conflit | À conserver et à citer comme apport |
| 7 | Aucune exécution de scan réseau spontanée ; confirmation `(y/n)` (`MASTER-REFERENCE.md` §4) | Skills `network-*`, `netmiko-ssh-automation`, `security-bounty-hunter`, `osint-investigation`, hooks `pre-bash` | Commandes actives réseau | Écarter les skills ; rappeler l'interdiction dans le reviewer sécurité adapté |
| 8 | Aucune acceptation automatique d'un ticket ; whitelist de fichiers, niveau R, carte d'impact documentaire (`ROUTING` §5) | Aucun agent ECC ne connaît ticket, whitelist, R0–R3, 7bis | Absence totale de ces garde-fous | Ajouter un préambule de conformité commun à tous les composants retenus |
| 9 | Français pour la documentation produit ; READMEs pédagogiques par module (`MASTER-REFERENCE.md` §4.7) | Contenu ECC en anglais, exemples JS | Décalage de langue et de stack | Traduire/réécrire les composants retenus |
| 10 | Aucun outil non approuvé ; pas de dépendance implicite | `npx prettier/tsc`, `npx ecc-agentshield`, MCP `npx -y` | Exécution de code tiers | Aucun de ces mécanismes dans la sélection |

**Conclusion de la phase E :** aucune règle SentinelX n'est remplacée. Les composants retenus sont **du texte de prompt** ; ils sont subordonnés aux documents canoniques et doivent être précédés d'un préambule de conformité qui rappelle : autorité du propriétaire, lecture seule, verdict ≠ acceptation, Git interdit sans autorisation, pas de scan réseau spontané.

---

## 9. Architecture ECC-SentinelX proposée

**[PROPOSITION]** Structure cible, à créer **uniquement après approbation du propriétaire**, hors du dépôt principal ou dans un répertoire explicitement autorisé (aucune création effectuée en phase 1) :

```
ECC-SentinelX/
├── LICENSE                  # MIT upstream + attribution
├── NOTICE.md                # provenance exacte : dépôt, commit, fichiers dérivés
├── README.md                # (fr) périmètre, non-objectifs, mode d'emploi
├── governance/
│   └── CONFORMITE.md        # préambule commun : autorité, lecture seule, verdicts, Git, réseau
├── agents/
│   ├── code-reviewer.md
│   ├── python-reviewer.md
│   ├── security-reviewer.md
│   └── build-error-resolver.md
├── skills/
│   ├── verification-loop/SKILL.md
│   ├── security-review/SKILL.md
│   └── tdd-workflow/SKILL.md
├── templates/
│   ├── review-report.md     # format de constat + tableau de synthèse
│   ├── verification-report.md
│   └── lot-plan.md          # trame planner/architect fusionnée
└── security/
    └── AUDIT-ECC-4adeee67.md  # cette étude, épinglée au commit
```

**Non-objectifs explicites :** aucun `hooks/`, aucun `scripts/`, aucun `install.sh`, aucun plugin OpenCode, aucun MCP, aucun runtime de mémoire, aucune boucle autonome, aucune commande slash modifiant le dépôt.

### 9.1 Évaluation fichier par fichier

| Élément proposé | Presque tel quel ? | Réécriture | Instructions de harnais à supprimer | Outil / modèle requis | Permission supplémentaire | Doublon SentinelX |
|---|---|---|---|---|---|---|
| `agents/code-reviewer.md` | **Oui, ~80 %** | Verdicts, références `CLAUDE.md`, exemples JS | « MUST BE USED », `model: sonnet`, `CLAUDE.md`, JSDoc/limites de taille JS | Aucun (texte) ; modèle = celui du rôle reviewer (Grok 4.7 / Astra selon `ROUTING` §3) | Aucune (lecture seule) | Partiel : absente aujourd'hui ; complète `ROUTING` §6 (Étape 6) |
| `agents/python-reviewer.md` | Non, ~50 % | Ajouter les 8 règles non négociables, `Finding`, pipeline, tests ciblés | « MUST BE USED for Python projects », `model: sonnet` | `python -m py_compile`, `pytest --collect-only` (présents) ; ruff/mypy **absents** → optionnels | Aucune (lecture seule) | Non (aucun reviewer Python dédié dans SentinelX) |
| `agents/security-reviewer.md` | Non, ~30 % | Réécrire pour CLI réseau Python (subprocess, XML, vault, permissions, DEC-05) | « Use PROACTIVELY », `model: sonnet`, `npm audit`, `eslint-plugin-security` | Aucun outil installé requis | Aucune ; **retirer** `write`/`edit` accordés par ECC | Non |
| `skills/security-review/SKILL.md` | Non, ~40 % | Exemples Python, ajout cas réseau/credentials | Exemples `zod`/TypeScript, mentions « ECC » | Aucun | Aucune | Complémentaire de la skill sécurité proposée pour nos modules |
| `skills/verification-loop/SKILL.md` | **Oui, structure ~70 %** | Commandes : pytest ciblé, `HOME` isolé, `umask 022`, `git diff --check` | npm/pnpm, `pyright`, « before creating a PR » | pytest (déjà dans `venv`) | Aucune (lecture/verdict) | Recoupe `MASTER-REFERENCE.md` §11 → à **référencer**, pas à remplacer |
| `skills/tdd-workflow/SKILL.md` | Non, ~35 % | Cycle RED/GREEN conservé ; seuil 80 % et commandes npm retirés ; ajout politique de tests ciblés | `npm test`, Playwright, « coverage 80 % » | pytest | Aucune | Partiel : politique de tests déjà dans `TRACKING`/`ROUTING` |
| `agents/build-error-resolver.md` | Non, ~20 % | Réécrire en « résolveur d'erreurs Python » | `tsc`, webpack, Next.js, `model: sonnet` | `python -m py_compile`, pytest | Aucune (diagnostic) ; correction = ticket séparé | Non |
| `templates/lot-plan.md` (depuis `planner.md` + `architect.md`) | Non, ~30 % | Injecter fiche de ticket, R0–R3, carte d'impact, whitelist, conditions d'arrêt | « Automatically activated », « Decision: final choice », `model: opus` | Aucun | Aucune | **Oui** : duplique `ROUTING` §5 (Étapes 0-2) → à présenter comme **annexe** de ce document |
| `governance/CONFORMITE.md` | **Nouveau** | Rédaction intégrale | — | Aucun | Aucune | Non (préambule nécessaire à tous les fichiers) |
| `NOTICE.md` / `LICENSE` | Nouveau (copie MIT) | — | — | Aucun | Aucune | Obligation légale de la licence MIT |

### 9.2 Préambule de conformité (contenu imposé)

**[PROPOSITION]** Tout fichier de `ECC-SentinelX/` commence par un bloc court rappelant :

1. `docs/MASTER-REFERENCE.md` et `AGENTS.md` priment sur ce fichier ;
2. l'agent **ne modifie aucun fichier** sans ticket autorisé ;
3. un verdict `CONFORME` / `CONFORME AVEC RÉSERVES` / `NON CONFORME` est **technique**, jamais une acceptation produit ;
4. aucune opération Git (commit, push, reset, stash) sans autorisation explicite ;
5. aucun scan réseau, aucune commande offensive spontanée ;
6. aucun secret, token ou credential dans un rapport ;
7. en cas de contradiction avec un document canonique, **le document canonique gagne** et l'agent s'arrête.

### 9.3 Licence et attribution

**[VÉRIFIÉ]** ECC est sous MIT (`LICENSE`, « Copyright (c) 2026 Affaan Mustafa »), qui autorise la copie et la modification sous réserve de conserver l'avis de copyright et la permission. **[PROPOSITION]** `ECC-SentinelX/LICENSE` doit contenir le texte MIT upstream intact, et `NOTICE.md` préciser : dépôt source, URL, commit `4adeee6732a12d1540f49a4d50a38ce8c97f9a53`, version 2.2.3, liste des fichiers dérivés, date de reprise, nature des modifications.

---

## 10. Estimation de l'effort d'adaptation

**[PROPOSITION]** Estimations en jours-homme, pour un agent seul, sans revue indépendante incluse.

| Lot | Contenu | Effort | Risque |
|---|---|---|---|
| L0 | Mise en quarantaine : `LICENSE`, `NOTICE.md`, `governance/CONFORMITE.md`, README de provenance | 0,5 j | Faible |
| L1 | `templates/verification-report.md` + skill `verification-loop` adaptée (tests ciblés, `HOME` isolé, `umask 022`, `pipefail`) | 1 j | Faible |
| L2 | `agents/code-reviewer.md` adapté + template de rapport | 0,5 j | Faible |
| L3 | `agents/python-reviewer.md` + règles non négociables + `Finding` | 1 j | Moyen (risque de dupliquer `AGENTS.md`) |
| L4 | `agents/security-reviewer.md` + `skills/security-review/SKILL.md` | 1,5 j | Moyen (périmètre sécurité à cadrer avec DEC-05) |
| L5 | `skills/tdd-workflow` + `agents/build-error-resolver` | 1 j | Faible |
| L6 | `templates/lot-plan.md` (planner/architect fusionnés) | 0,75 j | Moyen (recouvrement avec `ROUTING`) |
| **Total** | | **≈ 6,25 j** | |
| + | Revue indépendante (rôle reviewer `ROUTING` §6, contrôle contre le code réel) | 0,5–1 j | — |
| + | Contrôle d'impact documentaire (7bis) + carte d'impact | 0,25 j | — |

**Lecture :** l'effort dominant n'est pas la copie (immédiate) mais **la suppression des instructions ECC incompatibles** et **l'injection des règles SentinelX**, qui exigent de relire `MASTER-REFERENCE.md` et `ROUTING` à chaque fichier.

**[HYPOTHÈSE]** L'estimation suppose que le propriétaire approuve la sélection telle quelle ; toute extension du périmètre (ex. reprise d'un reviewer supplémentaire) ajoute ~0,5 j par composant.

---

## 11. Dépendances et coûts

| Élément | Nécessaire pour la sélection retenue ? | Coût / dépendance |
|---|---|---|
| Node.js / npm / `npx` | **Non** | Aucune installation ; aucun `package.json` hérité |
| Python (ruff, mypy, pylint) | Non (optionnel) | Non installés dans `venv` (seul `pytest` est présent) → les reviewers doivent fonctionner sans eux |
| pytest | Oui (déjà présent) | Aucun ajout |
| MCP server | **Non** | Aucun serveur, aucun `npx -y`, aucune clé |
| AgentShield | **Non** | Paquet npm externe + audit de chaîne d'approvisionnement si réévalué |
| Modèles | Ceux déjà routés par `ROUTING` §3 | Aucun nouveau fournisseur ; coût = consommation existante des rôles reviewer/architecte |
| Licences | MIT | Aucune obligation financière ; attribution obligatoire |
| Stockage | ~10 fichiers Markdown (< 100 Ko) | Négligeable |
| Maintenance | Relecture à chaque évolution de `MASTER-REFERENCE.md`/`ROUTING` | ~0,25 j par évolution majeure de gouvernance |
| Coût d'opportunité | Le temps agent passé sur ECC n'est pas passé sur `SCAN-01`/TOOL-01 | À arbitrer par le propriétaire |

---

## 12. Recommandation finale

### 12.1 Constat central

**[VÉRIFIÉ]** ECC est un **catalogue de prompts** vaste (72 agents, 328 skills, 99 commandes, 64 hooks, 19 harnais) dont la valeur pour SentinelX se concentre dans **cinq ou six documents** : la revue de code (Pre-Report Gate + preuve), la boucle de vérification (pipefail, rapport PASS/FAIL), la revue Python, la revue sécurité, la discipline TDD et le résolveur d'erreurs. Le reste est volumineux, orienté JS/web ou métier, et son runtime (hooks, plugin, installateur, MCP) est **incompatible ou inutile** pour un CLI Python audité.

**[VÉRIFIÉ]** L'intégration OpenCode existe mais est partielle : 11 événements portés contre 64 scripts de hooks Claude non portés ; elle exige un build `.opencode/dist` et exécute `npx prettier`/`npx tsc`.

### 12.2 Décision de fin de mission

**À conserver** (valeur claire, adaptation mineure) :

1. `agents/code-reviewer.md` — Pre-Report Gate, filtrage par confiance, preuve obligatoire pour HIGH/CRITICAL, format de rapport.
2. `skills/verification-loop/SKILL.md` — structure en phases, `pipefail`, rapport PASS/FAIL.

**À adapter** (intéressant, changements nécessaires) :

3. `agents/python-reviewer.md` — checklist Python + règles non négociables SentinelX.
4. `agents/security-reviewer.md` + `skills/security-review/SKILL.md` — réécriture pour CLI réseau Python, lecture seule.
5. `skills/tdd-workflow/SKILL.md` — cycle RED/GREEN, sans seuil importé ni commandes npm.
6. `agents/build-error-resolver.md` — version Python (imports, collecte pytest).
7. `agents/planner.md` + `agents/architect.md` — uniquement comme **trames** fusionnées dans une annexe de `ROUTING`.

**À écarter** (inutiles, redondants ou incompatibles) :

8. AgentShield (code absent, `npx` externe, `--fix` mutant) — réévaluation en ticket séparé seulement.
9. `agents/doc-updater.md` (outillage JS, aucun codemap dans SentinelX, gouvernance documentaire concurrente).
10. Les 64 hooks, le plugin OpenCode, l'installateur, les `mcp-configs`, `ecc2/`, la mémoire ECC, les boucles autonomes.
11. ~40 agents de langages hors Python, ~290 skills hors sujet, `rules/` (hors un éventuel emprunt à `rules/python/`), les 18 déclinaisons de harnais, `docs/` et `tests/` d'ECC.

### 12.3 Limites de cette étude

- Audit **statique** : aucun hook, plugin, installateur ou MCP n'a été exécuté ; le comportement au runtime n'est pas certifié.
- Clone **shallow** : historique, tags et signatures non vérifiables ; l'analyse est garantie seulement pour le SHA `4adeee67`.
- AgentShield, ECC Memory Vault et le paquet npm `ecc-universal` **n'ont pas été inspectés** (absents du clone) ; leurs descriptions sont reprises telles quelles comme **[HYPOTHÈSE]**.
- Les tests d'ECC (542 fichiers `.test.js`) n'ont pas été exécutés : la qualité interne du projet n'est pas évaluée ici, seulement sa structure et son contenu.
- Aucune mesure de performance, de coût en tokens ou de qualité réelle des prompts n'a été réalisée.

### 12.4 Ce qui est attendu du propriétaire

**[PROPOSITION]** Trois décisions suffisent pour lancer la phase 2 :

1. **Valider ou corriger** la sélection (conserver / adapter / écarter).
2. **Désigner l'emplacement** de `ECC-SentinelX/` (nouveau dépôt dédié, sous-répertoire hors dépôt principal, ou `agent-exchange/` dans un ticket séparé) — aucune création n'a été faite.
3. **Nommer l'agent responsable** de l'adaptation et le reviewer indépendant, conformément à `ROUTING` §5 (Étapes 3-6).

Aucune copie définitive, aucune modification de SentinelX, aucun commit n'a été effectué dans cette phase.
