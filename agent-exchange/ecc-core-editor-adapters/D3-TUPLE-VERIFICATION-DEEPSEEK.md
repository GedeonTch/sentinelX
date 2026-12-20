# D3-TUPLE-VERIFICATION-DEEPSEEK.md — Vérification finale du tuple OpenCode (D3)

**Statut du rapport : `VÉRIFICATION — PROPOSITION DE GEL PARTIEL`.** Le propriétaire a accepté la proposition D3 comme environnement cible et D4 : OpenCode 2.4.5 comme premier Adapter Renderer. Ce rapport établit les deux éléments restants du tuple : **l'interface exacte utilisée** et les **permissions effectives**. Il n'ouvre aucun lot, ne modifie ni le Core, ni le Registry, ni le Harness, ni C8/A1/R8, et ne revendique aucune conformité ECC fonctionnelle (`IC-A2`). Le **gel formel du tuple reste une décision propriétaire** : deux champs restent `NOT VERIFIED` (voir §5) et ne permettent pas de déclarer un gel complet.
**Date :** 2026-12-12. **Méthode :** lecture seule (processus, fichiers, CLI de diagnostic officielle, schéma distant) ; aucune installation, aucune modification de configuration, aucun test d'enforcement croisé entre agents.
**Références :** `D3-D4-PILOT-RECONNAISSANCE-DEEPSEEK.md` (2026-12-12), C8 §3.2/§5.2/§7.3, plan R8 §4.
**Statuts employés :** `PROVEN` (mesuré), `OBSERVED` (constaté dans un fichier/config), `NOT VERIFIED` (non établi), `NOT AVAILABLE` (absent), `NOT TESTED` (non exécuté).

---

## 1. Interface exacte utilisée — preuves processus

Relevé `ps -ef`, `/proc/<pid>/{cmdline,exe,cwd}`, `tty`, variables d'environnement de session (2026-12-12, pendant la session de travail).

| Élément | Observation | Statut |
|---|---|---|
| Client interactif | PID 74691 : `opencode -s ses_d9569b750ffeMEoH3GCQyclAr4`, attaché à **pts/1** | `PROVEN` |
| Terminal hôte | parent zsh (PID 7246) → **`/bin/mate-terminal`** (PID 2755) → session MATE | `PROVEN` |
| Bureau | `XDG_SESSION_TYPE=x11`, `XDG_CURRENT_DESKTOP=MATE`, `DISPLAY=:0`, `TERM=xterm-256color`, `COLORTERM=truecolor` | `PROVEN` |
| Marqueurs d'environnement | `OPENCODE=1`, `OPENCODE_TERMINAL=1`, `OPENCODE_SESSION_ID=ses_d9569b750ffeMEoH3GCQyclAr4` (identique au drapeau `-s` du client) | `PROVEN` |
| Service d'arrière-plan | PID 8669 : `opencode serve --service`, parent systemd(1) — mode service, **pas** `--standalone` | `PROVEN` |
| Daemon PTY | PID 11415 : `opencode-pty daemon --runtime-dir ~/.local/state/opencode/pty` (version package `0.6.0-3a781ac5ff8bc189`), enfant du service | `PROVEN` |
| Exécution des outils | shells de mission (zsh) engendrés par le daemon `opencode-pty` (arbre `systemd → opencode serve → opencode-pty → zsh`) | `PROVEN` (`pstree -ps`) |
| Application Desktop (Electron) | **non lancée** : aucun processus `opencode-desktop` ; seule une app Electron tierce (Kiro) tournait | `PROVEN` (absence au moment du relevé) |
| Binaire client | `readlink /proc/74691/exe` = `/home/anonymous/.opencode/bin/opencode` ; ELF 64-bit x86-64, 272 410 800 octets, BuildID `588d7307f333293c728b74df19b7323c20736899`, **SHA-256 `2447043d446e3de367d76f2b9b46983d317c53ec058e020178b13ec096c02181`** ; version `v2.4.5` | `PROVEN` |
| Ancienne version conservée | `~/.opencode/bin/opencode-1.19.5.bak` (214 386 864 octets) — n'est pas le binaire en exécution | `OBSERVED` |
| Répertoire de travail du client | `/home/anonymous/sentinelX` (`/proc/74691/cwd`) | `PROVEN` |

**Conclusion interface :** pour l'exécution observée, l'interface du tuple est **« CLI/TUI interactive d'OpenCode dans un émulateur de terminal (`mate-terminal`), session graphique X11/MATE, service d'arrière-plan `opencode serve --service` actif »** — `PROVEN`. L'application Desktop est installée (entrée `opencode-desktop.desktop`) mais **non utilisée** pendant l'observation. Si le propriétaire utilise aussi le Desktop ou d'autres modes (headless, ACP) à d'autres moments, cette pluralité d'interfaces reste `NOT VERIFIED` depuis cette session et devra être exclue ou couverte explicitement au gel du tuple.

**Champ modèle (hors tuple) :** la configuration déclare un modèle par défaut (`opencode/deepseek-v4.1-flash-free`) et un `small_model` ; le modèle réellement servi dans chaque session n'est pas observable et **n'entre pas dans le tuple D3** (un modèle n'est pas un runtime — C8, matrice de compatibilité §1). Statut : `NOT VERIFIED`, volontairement non gelé.

---

## 2. Permissions effectives — trois niveaux distingués

### 2.1 Permissions documentées (docs officielles, consultées 2026-12-12)

- Règles ordonnées `{action, resource, effect}`, **la dernière règle correspondante gagne** ; effets `allow` / `deny` / `ask` ; aucune correspondance → `ask`.
- Politique de base de tout agent : `*:*=allow`, `read:*.env=ask`, `read:*.env.*=ask`, `read:*.env.example=allow`.
- Actions V2 nommées (`permissions`, `shell`, `subagent` — la V1 utilisait `permission`/`bash`/`task`) ; table d'actions documentée : `read`, `edit`, `glob`, `grep`, `shell`, `subagent`, `skill`, `question`, `webfetch`, `websearch`, `external_directory`, `execute`, MCP `<server>_<tool>`, etc.
- Couche `policies` (refus dur managé) par-dessus les règles ; approbations durables (`allow always`) jamais supérieures à un `deny` configuré.
- **Écart constaté docs/exécution :** l'action `browser` et la règle `skill:browser=deny` apparaissent dans les règles effectives relevées mais sont absentes du tableau d'actions de la page « Permissions » consultée — écart de documentation mineur, `OBSERVED`.

### 2.2 Schéma de configuration OpenCode (vérifié, syntaxe v2.4.5)

Schéma officiel `https://opencode.ai/config.json` téléchargé le 2026-12-12 (79 194 octets) :

- `permissions` → `#/$defs/Permission.Ruleset` = **tableau** de `Permission.Rule` (« Ordered tool permission rules applied to agent tool use »).
- `Permission.Rule` = objet `{action: string, resource: string, effect: Permission.Effect}`, trois membres **obligatoires**, `additionalProperties: false`.
- `Permission.Effect` = énumération **`["allow", "deny", "ask"]`**.
- La forme objet par outil de la V1 (`permission: {edit: ...}`) n'est pas la forme décrite : la syntaxe v2 correcte est bien le tableau ordonné. Les configurations présentes utilisent la forme tableau — conformes (`OBSERVED`).

### 2.3 Permissions configurées (inspection lecture seule)

| Source (liste officielle `opencode debug config`) | Contenu pertinent | Statut |
|---|---|---|
| `~/.config/opencode/opencode.json` (global) | `$schema`, `model`, `small_model`, `provider` (multiples, clés d'API par référence `{file:…}` — aucune clé en clair dans le fichier) ; **aucune clé `permissions`, `policies`, `instructions`, `skills`, `agents`** (hors surcharge interne `agents.title` pour le petit modèle) | `OBSERVED` |
| `~/.config/opencode/opencode.json.bak` | mêmes clés que le global courant | `OBSERVED` |
| `~/.config/opencode/service.json` | fichier d'authentification du service local ; **contenu non reproduit** (secret) ; non pertinent pour les permissions d'outils | `OBSERVED` |
| `/home/anonymous/sentinelX/opencode.json` (projet) | `$schema`, `agents` (un agent `sx-automation`), `automations: true` ; **aucun `permissions` au niveau racine du projet**, aucune `policies` | `OBSERVED` |
| Agent projet `sx-automation` | `mode: primary`, description « SentinelX automation agent (SX-DIGEST): read-only on the repository… », **14 règles configurées** (voir §2.4) | `OBSERVED` |
| Variables d'environnement | aucun `OPENCODE_DISABLE_*` positionné (`OPENCODE_DISABLE_PROJECT_CONFIG`, `OPENCODE_DISABLE_CLAUDE_CODE_PROMPT`, `OPENCODE_DISABLE_CLAUDE_CODE` absents) | `PROVEN` (absence) |

### 2.4 Permissions réellement observées (vue fusionnée en exécution)

Commande officielle `opencode debug agents` (exécutée depuis le workspace du projet) — règles fusionnées par agent, telles que le serveur les applique :

**Agent `build` — agent par défaut, celui de la session courante (7 règles effectives) :**

```text
*:*=allow ; read:*.env=ask ; read:*.env.*=ask ; read:*.env.example=allow ;
question:*=allow ; browser:*=deny ; skill:browser=deny
```

**Agent `sx-automation` — fusion base + config projet (21 règles effectives) :** base par défaut, puis `read/glob/grep:*=allow`, `edit/shell/webfetch/websearch/subagent/external_directory/skill:*=deny`, `read:*.env=deny`, `read:*.env.*=deny`, `read:*opencode.json*=deny`, `execute:*=deny`, `browser:*=deny`, `skill:browser=deny`. Agent primaire strictement en lecture seule, conforme à sa description.

**Autres agents relevés** (règles effectives cohérentes avec la documentation) : `explore` (sous-agent : deny-all puis allowlist `shell/grep/glob/webfetch/websearch/read`), `general` (sous-agent : `question` et `subagent` interdits), `plan` (`edit:*=deny` sauf `~/.opencode/plan/*`), `compaction`/`title`/`summary` (agents internes masqués).

**Agent actif de la session courante :** le client a été lancé sans drapeau `--agent` → agent par défaut `build`. Preuve par contradiction : la session exécute `shell` et des éditions, que `sx-automation` interdit, et l'outil `question` (autorisé pour `build`) est utilisé. Statut : `PROVEN` (par comportement observé + configuration), identification directe côté serveur non lue.

**Enforcement à l'exécution :** la vue fusionnée ci-dessus est `PROVEN` (produite par la CLI officielle du serveur actif) ; le blocage réel d'une action interdite sur un agent autre que celui de la session (par ex. `shell` sous `sx-automation`) n'a **pas** été testé : `NOT TESTED` (hors périmètre, aucune manipulation de configuration autorisée). La politique `ask` par défaut n'a déclenché aucune demande visible pendant la mission — cohérent avec `*:*=allow` de l'agent `build`.

---

## 3. Chargement AGENTS.md et risques de double chargement

| Surface | Constat | Statut |
|---|---|---|
| `AGENTS.md` racine du dépôt | chargé **une fois** dans le contexte de session (ligne « Instructions from: /home/anonymous/sentinelX/AGENTS.md ») | `PROVEN` |
| `CLAUDE.md` racine (suivi Git, contenu `@AGENTS.md`) | **non chargé par OpenCode** : à la racine, `AGENTS.md` gagne (repli `CLAUDE.md` seulement en l'absence d'`AGENTS.md` du répertoire) ; aucun doublon de contenu observé dans le contexte | `PROVEN` (absence de duplication dans la session) |
| `~/.config/opencode/AGENTS.md` (global) | absent → repli utilisateur engagé | `PROVEN` (absence) |
| `~/.claude/CLAUDE.md` | chargé en repli ; contenu littéral `@RTK.md` **injected tel quel** — le contenu de `RTK.md` n'apparaît pas dans le contexte → **l'`@import` de style Claude n'est pas développé par OpenCode** | `OBSERVED` |
| Fichiers imbriqués | aucun autre `AGENTS.md`/`CLAUDE.md` dans tout le dépôt (recherche complète hors `.git`/`node_modules`/`venv`) → rien à découvrir en cours d'exploration | `PROVEN` (absence) |
| Clé `instructions` | absente de toutes les sources de configuration | `PROVEN` (absence) |
| Sources de skills | aucun répertoire projet/global de skills (`.opencode/skills`, `.claude/skills`, `.agents/skills`, `~/.config/opencode/skills` absents) ; seuls les skills intégrés (`opencode`, `report`) sont visibles ; `sxag/core/skills/` **non câblé** (aucune clé `skills`) → les skills du Core ne sont pas chargés automatiquement | `PROVEN` (absence) |
| Plugins | `~/.config/opencode/plugins` absent ; aucun plugin utilisateur déclaré | `PROVEN` (absence) |
| OpenCode Automations | `automations: true` dans la config projet — couche active dans ce dépôt, **sans lien** avec le chargement d'instructions de l'adapter ; l'adapter ne devra pas en dépendre (`IC-A5`) | `OBSERVED` |

**Analyse de risque double chargement :** aucun double chargement du même contenu n'est observé aujourd'hui (un seul canal ambiant : `AGENTS.md` racine + repli utilisateur distinct). Deux risques de conception restent à verrouiller au Lot 5 : (1) si un futur adapter déclare le même contenu sur plusieurs canaux (ex. `skills` en config **et** copie dans `.agents/skills`), la précédence par ID produit un **écrasement silencieux** (shadowing), pas une duplication — un seul canal doit être désigné ; (2) la divergence d'expansion `@import` (Claude Code développe `@AGENTS.md` du `CLAUDE.md` racine, OpenCode ne développe pas et ignore ce fichier) doit être consignée dans le manifeste d'adapter pour éviter un mécanisme de chargement ambigu multi-runtimes.

---

## 4. Tuple D3 — état des champs

| Champ du tuple | Valeur vérifiée | Statut |
|---|---|---|
| OS | Linux Mint 22.1 « Xia » (`UBUNTU_CODENAME=noble`, base Ubuntu 24.04 LTS) | `PROVEN` |
| Noyau | `7.0.0-43-generic` | `PROVEN` |
| Architecture | `x86_64` (binaire ELF x86-64 confirmé par `file`) | `PROVEN` |
| Runtime | OpenCode `v2.4.5`, binaire `/home/anonymous/.opencode/bin/opencode`, SHA-256 `2447043d…c02181`, BuildID `588d7307…36899` | `PROVEN` |
| Interface | TUI/CLI interactive dans `mate-terminal` (X11/MATE), service `opencode serve --service` + daemon `opencode-pty` — pour l'exécution observée ; autres modes éventuels du propriétaire non couverts | `PROVEN` (observé) / pluralité `NOT VERIFIED` |
| Permissions | configuration relevée (aucune règle globale, 14 règles sur l'agent projet `sx-automation`, aucune policy) ; vue fusionnée en exécution prouvée par `opencode debug agents` ; agent de session = `build` (politique de base) | `PROVEN` (état) ; enforcement croisé `NOT TESTED` |
| Windows | non disponible sur cet hôte | `NOT AVAILABLE` / `NOT TESTED` (INV-10) |

**Le tuple n'est pas déclaré gelé par ce rapport.** Les champs mesurables sont `PROVEN` à la date du 2026-12-12 ; le gel formel et son périmètre exact (notamment la formulation du champ « interface » et le traitement des éventuels autres modes d'usage) appartiennent au propriétaire, conformément à C8 §3.2 (fait 2) et `IC-O11` : D3 doit être approuvée avant le gel du tuple et le démarrage du Lot 4B.

---

## 5. Incertitudes restantes

| # | Incertitude | Effet | Statut |
|---|---|---|---|
| 1 | Pluralité d'interfaces : le propriétaire utilise-t-il aussi OpenCode Desktop / headless / ACP à d'autres moments ? | le gel doit nommer l'interface couverte par le tuple (ou des tuples séparés) | `NOT VERIFIED` |
| 2 | Enforcement d'un refus à l'exécution sous un autre agent que `build` (ex. `shell` sous `sx-automation`) | relevant du Lot 4B/5, pas d'un relevé de configuration | `NOT TESTED` |
| 3 | Modèle réellement servi par session (par défaut configuré : `opencode/deepseek-v4.1-flash-free`) | hors tuple D3 (le modèle n'est pas un runtime) | `NOT VERIFIED` |
| 4 | Action `browser` présente dans les règles effectives, absente du tableau de la page « Permissions » consultée | écart de documentation mineur à suivre | `OBSERVED` |
| 5 | Comportement des permissions sous un changement de version du binaire (le `.bak` 1.19.5 témoigne d'une montée de version récente) | toute nouvelle version du runtime rouvre la vérification du tuple | `NOT VERIFIED` |
| 6 | Approbations durables (`allow always`) stockées pour le projet : aucune n'a été observée en configuration, mais leur stockage côté projet n'a pas été audité exhaustivement | à re-vérifier avant le gel si le propriétaire a approuvé des demandes interactives | `NOT VERIFIED` |

---

## Provenance du rapport

| Élément | Valeur |
|---|---|
| Modèle exécutant | **GLM-5.3-Flash** (provider `z-ai/glm-5.3-flash`), via OpenCode v2.4.5 |
| Commandes de preuve | `ps -ef`, `pstree -ps`, `tty`, `readlink /proc/*/exe|cwd`, `file`, `sha256sum`, `env` (filtré), `find`, `cat`/`python3` (lecture JSON), `opencode --version`, `opencode --help`, `opencode debug paths`, `opencode debug config`, `opencode debug agents`, `opencode session list`, `curl` (schéma officiel) |
| Sources officielles | opencode.ai `docs/rules`, `docs/permissions`, `docs/skills` (consultées 2026-12-12) ; schéma `https://opencode.ai/config.json` (téléchargé 2026-12-12) |
| Secrets | aucun secret reproduit (clés d'API par référence `{file:…}` non résolues ; `service.json` mentionné sans contenu) |
| Conformité ECC | aucune capacité ECC testée ; aucune conformité fonctionnelle revendiquée (`IC-A2`) ; C06 demeure `BLOCKED` |
| Publication | commit unique limité à ce rapport, branche `sxag/migration-2026-12-11`, sans force-push |
