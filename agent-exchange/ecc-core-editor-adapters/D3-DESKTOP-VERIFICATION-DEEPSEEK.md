# D3-DESKTOP-VERIFICATION-DEEPSEEK.md — Vérification d'OpenCode Desktop 2.4.5 (D3)

**Statut du rapport : `VÉRIFICATION DESKTOP — PROPOSITION DE TUPLE, GEL NON DÉCLARÉ`.**

Le propriétaire a confirmé que **OpenCode Desktop 2.4.5 sous Linux Mint 22.1 x86_64 est l'interface pilote prioritaire de SXAG**. Ce rapport vérifie uniquement Desktop, sur la machine cible, et complète les deux champs restants du tuple D3 : l'**interface exacte** et les **permissions effectives**. Il ne rouvre pas D4, ne compare aucun nouveau candidat, ne modifie ni le Core, ni le Registry, ni le Harness, ni C8/A1/R8, et ne revendique aucune conformité ECC fonctionnelle (`IC-A2`). **Le gel formel de D3 reste une décision exclusive du propriétaire.**

**Date :** 2026-12-12. **Méthode :** lecture seule (processus, fichiers, état local SQLite en lecture seule, CLI de diagnostic officielle, schéma et pages officielles). Aucune installation, aucune mise à jour, aucun changement de configuration, aucun test fonctionnel ECC, aucun test d'isolation C06.
**Références :** `D3-TUPLE-VERIFICATION-DEEPSEEK.md` (commit `72d5b6b`, SHA-256 `7116317adf2b55a415e4a34e983b86233910be0d561069b5ab2fcc61685b4aeb`), `D3-D4-PILOT-RECONNAISSANCE-DEEPSEEK.md`, `LOT-5-RENDERER-PREPARATION-KIRO-ADDENDUM.md` (commit `5eb4848`), C8 §3.2/§5.2/§7, plan R8 §4.
**Statuts employés strictement :** `PROVEN` (mesure directe/reproductible), `OBSERVED` (constat dans un état/configuration existant), `DOCUMENTARY` (établi uniquement par documentation), `NOT VERIFIED` (non établi), `NOT TESTED` (test non exécuté), `BLOCKED` (obstacle empêchant la vérification).

---

## 1. Verdict global

| Question de mission | Réponse | Statut |
|---|---|---|
| Desktop 2.4.5 fonctionne-t-il sur l'hôte ? | **Oui.** Application Electron lancée, fenêtre active, renderer et services Electron présents ; paquet dpkg `opencode` 2.4.5. | `PROVEN` |
| Quel backend utilise-t-il ? | Le **service OpenCode v2.4.5 déjà actif** (`opencode serve --service`, PID 8669, `http://127.0.0.1:49374`), et non un backend propre. | `PROVEN` |
| Quelles permissions lui sont effectivement appliquées ? | Agent de session `build` : 7 règles effectives (allow global, `.env` en `ask`, `question` allow, `browser`/`skill:browser` deny). S'y ajoute une **surcharge de session Desktop** `browser` allow (2 règles) dont la précédence runtime n'est pas testée. Aucune approbation durable en base. | `PROVEN` (règles agent) / `OBSERVED` (surcharge) / `NOT TESTED` (enforcement) |
| Comment charge-t-il les instructions ? | `AGENTS.md` racine chargé **une fois** ; `CLAUDE.md` racine ignoré (car `AGENTS.md` existe) ; `~/.claude/CLAUDE.md` chargé littéralement (`@RTK.md` non développé) ; aucun fichier imbriqué. | `PROVEN` |
| Quels composants SXAG pourront être mappés ? | Les **15 composants Core** sont présents mais **aucun n'est chargé par découverte automatique** : 4 agents, 3 skills et 1 rule ne sont pas dans les registres runtime ; les 4 docs racine et 3 templates sont accessibles seulement à la demande. | `PROVEN` (absence runtime) / `NOT TESTED` (lecture à la demande) |
| Quelle formulation exacte de D3 est justifiée ? | Interface **OpenCode Desktop 2.4.5 (Electron 44.9.1, x86_64)**, backend service OpenCode 2.4.5 partagé sur `127.0.0.1:49374`, projet `/home/anonymous/sentinelX`. Voir §7. | `PROVEN` (interface/backend) ; tuple non gelé |

**Conclusion :** Desktop 2.4.5 est techniquement opérationnel et apte à porter l'interface du tuple D3. Aucune conformité ECC fonctionnelle n'est établie ; les points d'enforcement, de rechargement d'instructions à un nouveau tour et de précédence de la surcharge de session restent `NOT TESTED`/`NOT VERIFIED`.

---

## 2. Identification exacte de Desktop

| Élément | Valeur mesurée | Statut |
|---|---|---|
| Paquet système | `opencode` **2.4.5**, architecture `amd64`, mainteneur OpenCode, installé via dpkg dans `/opt/OpenCode/` | `PROVEN` (`dpkg -s opencode`) |
| Application | `/opt/OpenCode/ai.opencode`, ELF 64-bit LSB pie, x86-64, **228 826 440 octets**, stripped | `PROVEN` (`file`, `stat`) |
| SHA-256 application | `dfd678a4f8b10c377c6254734dd2e753436cdfe129f862b3831553e181c2b87e` | `PROVEN` (`sha256sum`) |
| Build ID application | `250bc0f8e9443b3363fbabdc954636b974bb6622` | `PROVEN` (`file`) |
| Version applicative | `@opencode/desktop` **2.4.5** (`resources/app.asar/package.json`, `main: ./out/main/index.js`) | `PROVEN` (lecture asar) |
| Version Electron | **44.9.1** (`Electron/44.9.1` dans le binaire ; annotation crashpad `ver=44.9.1`) | `PROVEN` |
| Version Chrome embarquée | `152.0.7977.167` | `PROVEN` (`strings`) |
| CLI embarqué | `/opt/OpenCode/resources/opencode-cli`, **272 410 800 octets**, SHA-256 `2447043d446e3de367d76f2b9b46983d317c53ec058e020178b13ec096c02181`, BuildID `588d7307f333293c728b74df19b7323c20736899`, version 2.4.5 | `PROVEN` |
| CLI stagé par Desktop | `~/.config/ai.opencode.desktop/cli/2.4.5-x64/opencode-cli`, **même SHA-256 et même taille** que le CLI embarqué | `PROVEN` |
| Coïncidence avec le CLI utilisateur | `/home/anonymous/.opencode/bin/opencode` a **le même SHA-256** `2447043d…` et le même BuildID `588d7307…` que le CLI embarqué | `PROVEN` |
| Répertoire de données Desktop | `~/.config/ai.opencode.desktop/` (profil Electron dédié, distinct de `~/.config/opencode/`) | `PROVEN` |
| État de lancement | **Lancé** : PID principal 126955, démarré le 2026-12-12 à 18:15:21, parent `mintmenu` (2776) → `systemd --user` (2372) | `PROVEN` (`ps`, `pstree`) |
| Fenêtre | ID `0x03c00004`, titre `Guardian C6 contract: D5 protected release copy · OpenCode`, 1280×736, maximisée sur un écran 1366×768 | `PROVEN` (`wmctrl`, `window-state-*.json`) |
| Identifiant de fenêtre applicatif | `2da91c54-7c90-40d9-aa72-99e847cc240b` (`--opencode-window`, `window-state-2da91c54-….json`) | `PROVEN` |
| Premier lancement | `firstLaunchPending: false`, `packaged: true` (argument du renderer) | `PROVEN` |
| Tentative de lancement par la mission | `gtk-launch ai.opencode.desktop` a échoué (`pas d'application ai.opencode.desktop`) ; l'application était **déjà lancée** par le menu MATE. Aucun lancement attribuable à cette mission. | `OBSERVED` |
| Mise à jour | L'auto-updater interne a détecté **2.5.1** et l'a téléchargée dans `~/.cache/@opencodedesktop-updater/pending/opencode-desktop-linux-amd64.deb` ; `autoInstallOnAppQuit: false` ; version en cours **2.4.5**, aucune installation effectuée. | `OBSERVED` |

**Note :** le paquet Desktop et le CLI utilisateur sont deux installations distinctes, mais elles partagent le **même binaire CLI 2.4.5** (SHA-256 identique) et le **même service**. C'est un fait mesuré, pas une déduction CLI.

---

## 3. Arbre des processus et backend

### 3.1 Arbre observé

```text
systemd(1)───systemd --user(2372)───mintmenu(2776)───ai.opencode(126955, main Electron)
                                                        ├─ ai.opencode(126963, zygote --no-zygote-sandbox)
                                                        │    └─ ai.opencode(127074, GPU process, X11)
                                                        ├─ ai.opencode(126964, zygote)
                                                        │    └─ ai.opencode(126966, zygote)
                                                        │         └─ ai.opencode(127098, renderer)
                                                        ├─ ai.opencode(127077, network service)
                                                        └─ (threads)
systemd(1)───opencode serve --service(8669)───opencode-pty daemon(11415)
```

Le crashpad handler Desktop (PID 127218) est rattaché à `systemd --user` (2372), avec les annotations `_productName=OpenCode`, `_version=2.4.5`, `ver=44.9.1`, `lsb-release=Linux Mint 22.1`.

### 3.2 Backend : service existant, pas de backend Desktop

| Preuve | Constat | Statut |
|---|---|---|
| Processus backend enfant de Desktop | **Aucun** : les seuls descendants de 126955 sont les processus Electron (zygotes, GPU, réseau, renderer). Aucun `opencode serve`, aucun `opencode-pty` enfant de Desktop. | `PROVEN` (`ps --ppid`, `pstree`) |
| Service actif | PID **8669** : `/home/anonymous/.opencode/bin/opencode serve --service`, parent `systemd(1)`, démarré à **16:07:05**, soit **2 h 08 avant** Desktop (18:15:21). | `PROVEN` |
| Écoute | `127.0.0.1:49374` appartient à PID 8669 (`ss -tlnp`). | `PROVEN` |
| Connexions Desktop | Le processus principal 126955 a plusieurs connexions **ESTAB** vers `127.0.0.1:49374` (fd 87, 107, 116) ; le network service 127077 également (fd 31). | `PROVEN` (`ss -tnp`) |
| Fichier d'état du service | `~/.local/state/opencode/service.json` : `{id: ad307ebb-…, version: 2.4.5, url: http://127.0.0.1:49374, pid: 8669, password: <non reproduit>}` | `PROVEN` (lecture lecture seule) |
| Journal Desktop | `main.log` : « starting v2 background service » ; « v2 CLI executable resolved { bundled: '/opt/OpenCode/resources/opencode-cli', packaged: true } » ; « v2 CLI background service ready { version: '2.4.5', runningVersion: '2.4.5', probed: true, url: 'http://127.0.0.1:49374', port: '49374' } ». | `PROVEN` (log officiel Desktop) |
| Daemon PTY | PID 11415, enfant de 8669, `opencode-pty daemon --runtime-dir ~/.local/state/opencode/pty --name a13a1302-…`, version package `0.6.0-3a781ac5ff8bc189`. | `PROVEN` |
| Communication | HTTP local (`http://127.0.0.1:49374`) avec authentification par mot de passe du service ; le CLI de diagnostic explicite exige `OPENCODE_PASSWORD` pour ce serveur. | `PROVEN` |

**Réponses aux hypothèses de la mission :**

- **Backend propre ?** Non. Desktop **sonde et réutilise** le service déjà actif ; aucun processus backend n'est créé par Desktop.
- **Connexion au service déjà actif ?** Oui, PID 8669 sur `127.0.0.1:49374`.
- **Réutilisation d'une session CLI existante ?** Desktop affiche une session **stockée dans la base partagée du service** (`ses_da01…`, créée le 2026-12-10 14:17:11), qui n'est **pas** la session CLI active (`ses_d9569…`). L'interface de création de cette session n'est pas enregistrée : `NOT VERIFIED`.
- **Environnement distinct ?** Pas de backend distinct ; l'interface Electron et son profil (`~/.config/ai.opencode.desktop/`) sont distincts, mais le moteur, la base de sessions et le daemon PTY sont ceux du service 8669.

### 3.3 Session Desktop

| Élément | Valeur | Statut |
|---|---|---|
| Session affichée (corrélation titre fenêtre ↔ base ↔ `session list --server`) | `ses_da01d2877ffe9Piu66Gi6qT7xI` | `OBSERVED` |
| Titre | `C6 contract: D5 protected release copy` (le préfixe « Guardian » du titre de fenêtre est un libellé d'espace de travail, non utilisé comme preuve) | `PROVEN` |
| Répertoire | `/home/anonymous/sentinelX` | `PROVEN` (base + `core/environment`) |
| Agent de session | `build` | `OBSERVED` (colonne `agent` de `session_v2`) |
| Modèle de session (déclaré) | `{"id":"deepseek-v4.1-flash-free","providerID":"opencode","variant":"max"}` | `OBSERVED` |
| Dernier tour réel | **2026-12-11 18:30:27** (dernier message assistant) ; 313 messages, 9 messages utilisateur | `PROVEN` |
| Ouverture Desktop | `time_updated` = **2026-12-12 18:16:04**, sans nouveau message : Desktop a rouvert la session, pas rejoué un tour. | `OBSERVED` |
| Répertoire de travail du processus principal | `/home/anonymous` (cwd du main Electron) ; le **répertoire de session** est `/home/anonymous/sentinelX` (`core/environment`). | `PROVEN` |

**Nuance importante :** l'état d'instructions ci-dessous date du **dernier tour du 2026-12-11**, pas d'un nouveau tour exécuté après le lancement Desktop du 2026-12-12. Le rechargement effectif à un nouveau tour Desktop est `NOT TESTED` (voir §9).

---

## 4. Permissions : documentées, configurées, effectives

### 4.1 C1 — Permissions documentées

Sources officielles consultées le 2026-12-12 : page `https://opencode.ai/docs/permissions/` et schéma `https://opencode.ai/config.json` (copie locale du 2026-12-12, 79 194 octets, relue).

- Règles **ordonnées** `{action, resource, effect}` ; **la dernière règle correspondante gagne** ; effets `allow`, `deny`, `ask` ; aucune correspondance → `ask`.
- Précédence documentée : configuration de priorité inférieure d'abord, règles globales ensuite, **règles d'agent en dernier**. Les règles d'agent sont ajoutées, pas substituées.
- Politique de base de tout agent : `*:*=allow`, `read:*.env=ask`, `read:*.env.*=ask`, `read:*.env.example=allow`.
- `build` ajoute `question:*=allow` ; `plan` ajoute `question` allow et `edit:*=deny` sauf `~/.opencode/plan/*` ; `general` refuse `question` et `subagent` ; `explore` refuse tout sauf une allowlist ; `title`, `summary` refusent tout ; `compaction` garde la base.
- Approbations durables : « Allow always » enregistre des règles `allow` **durables et limitées au projet** ; elles ne surpassent jamais un `deny` configuré.
- Couche `policies` : refus dur managé, appliqué **après** règles et approbations ; ne peut jamais accorder.
- **Écart documentaire confirmé :** l'action `browser` et la règle `skill:browser` apparaissent dans les règles effectives, mais **`browser` n'est pas listée dans la table des actions** de la page Permissions (qui liste `read`, `edit`, `glob`, `grep`, `shell`, `subagent`, `skill`, `question`, `webfetch`, `websearch`, `generate_image`, `external_directory`, MCP, `execute`). Écart de documentation, `OBSERVED`.
- Aucune page Desktop spécifique de permissions n'a été localisée (l'URL `/docs/desktop/` essayée renvoie 404) ; le modèle appliqué est celui du runtime/service partagé, que Desktop utilise. Statut global de cette sous-section : `DOCUMENTARY` (modèle) / `NOT VERIFIED` (absence de page Desktop dédiée).

### 4.2 C2 — Permissions configurées

| Source | Contenu pertinent | Statut |
|---|---|---|
| `~/.config/opencode/opencode.json` (global) | `$schema`, `model` (`opencode/deepseek-v4.1-flash-free`), `providers`, `agents.title` (petit modèle). **Aucune** clé `permissions`, `policies`, `instructions`, `skills` au niveau global. | `OBSERVED` |
| `/home/anonymous/sentinelX/opencode.json` (projet) | `$schema`, `agents` (un seul agent `sx-automation`), `automations: true`. **Aucun `permissions` ni `policies` au niveau racine.** | `OBSERVED` |
| Agent projet `sx-automation` | `mode: primary`, description read-only, **14 règles configurées** : `read/glob/grep:*=allow` ; `edit/shell/webfetch/websearch/subagent/external_directory/skill:*=deny` ; `read:*.env=deny` ; `read:*.env.*=deny` ; `read:*opencode.json*=deny` ; `execute:*=deny`. | `OBSERVED` |
| Policies | Aucune policy déclarée dans les sources de configuration. | `PROVEN` (absence) |
| Approbations durables | Table `permission` de la base : **0 ligne**. Aucune approbation projet durable. | `PROVEN` (lecture seule SQLite) |
| Surcharge de session Desktop | `session_v2.permission` de `ses_da01…` : `[{"action":"browser","resource":"*","effect":"allow"},{"action":"skill","resource":"browser","effect":"allow"}]`. Le `kv` contient une autorisation de plugin navigateur liée à cette session. | `OBSERVED` |
| Réglages UI Desktop | Aucun fichier de configuration déclaratif de permissions dans `~/.config/ai.opencode.desktop/` ; recherche de `auto-approve`, `always-allow`, `permission` dans `Preferences` et le stockage local : **aucune occurrence**. Audit non exhaustif du profil Chromium. | `OBSERVED` / `NOT VERIFIED` (réglages UI cachés) |
| Sources de configuration vues par le backend Desktop | `opencode debug config --server http://127.0.0.1:49374` : 4 sources — global `opencode.json`, répertoire global, projet `sentinelX/opencode.json`, `~/.opencode`. Aucune clé `permissions`/`policies`/`instructions`/`skills`. | `PROVEN` |

### 4.3 C3 — Permissions effectivement appliquées

Mesure officielle : `opencode debug agents --server http://127.0.0.1:49374`, exécuté depuis `/home/anonymous/sentinelX`, avec traçage `strace -f -e connect` : **une connexion à `127.0.0.1:49374`** a été capturée (PID 129114, `connect(...49374...) = EINPROGRESS`). La liste renvoyée contient l'agent projet `sx-automation`, ce qui confirme le contexte SentinelX servi par le backend Desktop.

**Agents disponibles dans le backend Desktop :** `build`, `compaction`, `explore`, `general`, `plan`, `summary`, `sx-automation`, `title`. **Aucun** des quatre agents Core (`build-error-resolver`, `code-reviewer`, `python-reviewer`, `security-reviewer`) n'y figure.

**Agent `build` — 7 règles effectives (agent de la session Desktop) :**

```text
*:*=allow ; read:*.env=ask ; read:*.env.*=ask ; read:*.env.example=allow ;
question:*=allow ; browser:*=deny ; skill:browser=deny
```

**Agent `sx-automation` — 20 règles effectives (4 de base + 14 du projet + 2 navigateur) :**

```text
base : *:*=allow ; read:*.env=ask ; read:*.env.*=ask ; read:*.env.example=allow
projet : read:*=allow ; glob:*=allow ; grep:*=allow ;
         edit:*=deny ; shell:*=deny ; webfetch:*=deny ; websearch:*=deny ;
         subagent:*=deny ; external_directory:*=deny ; skill:*=deny ;
         read:*.env=deny ; read:*.env.*=deny ; read:*opencode.json*=deny ; execute:*=deny
ajout : browser:*=deny ; skill:browser=deny
```

**Correction de décompte :** le rapport précédent indiquait « 21 règles effectives » pour `sx-automation`. Le fichier de mesure source (`dbg-agents.json`) en contenait déjà **20**, et la mesure Desktop en donne **20** ; il s'agissait d'une erreur de comptage, sans différence de contenu. Le rapport précédent n'est pas modifié ; la correction est consignée ici.

**Agent de la session Desktop :** `build` (colonne `agent`). La surcharge de session autorise `browser` alors que l'agent `build` le refuse par défaut : elle est donc **distincte** des règles d'agent. Aucune utilisation d'outil navigateur n'a été observée dans cette session (0 partie `session_part` mentionnant `browser`), donc l'effet pratique de la surcharge n'est pas démontré. La **précédence exacte** de cette surcharge n'est pas documentée et n'a pas été testée : `NOT VERIFIED`.

**Effets et priorité :**

- `*:*=allow` est la première règle ; les règles plus spécifiques (`read:*.env=ask`, `browser:*=deny`) sont **après** et gagnent par « dernière correspondance ».
- `ask` n'a déclenché aucune demande visible pendant la mission ; cohérent avec `*:*=allow` de `build` et l'absence d'action `ask` rencontrée.
- **Enforcement réel non testé :** aucun refus n'a été provoqué (pas de `shell` sous `sx-automation`, pas de lecture `.env`, pas de navigateur). Statut `NOT TESTED` ; aucun test fonctionnel ECC n'a été exécuté.

**Différences configuration/runtime :**

1. `browser`/`skill:browser` : présents dans les règles effectives, absents de la table documentée (écart de doc).
2. Surcharge de session Desktop `browser` allow : absente de la vue `debug agents`, présente dans la base ; précédence non vérifiée.
3. Aucune approbation durable projet ; la surcharge est **de session**, pas projet.

---

## 5. Chargement des 15 composants Core dans Desktop

### 5.1 Méthode et preuve d'état

La session Desktop `ses_da01…` possède un `instruction_state` (epoch 3388, `through_seq` 3388) et cinq blobs `core/*`. Le blob `core/instructions` (hash `62af75dba890…`, 1 153 octets) contient **exactement deux entrées** :

1. `/home/anonymous/.claude/CLAUDE.md` — contenu littéral `@RTK.md` (8 octets) ;
2. `/home/anonymous/sentinelX/AGENTS.md` — contenu complet (1 010 octets).

Le marqueur `AGENTS.md — SentinelX` apparaît **une seule fois** ; `@AGENTS.md` (contenu du `CLAUDE.md` racine) est **absent** ; le contenu `RTK - Rust Token Killer` est **absent de tous les blobs**. Le blob `core/environment` confirme `Working directory: /home/anonymous/sentinelX`.

### 5.2 Les 15 composants

| # | Composant | Emplacement | Mécanisme observé | Chargé dans le contexte Desktop ? | Statut | Limitation |
|---|---|---|---|---|---|---|
| 1 | `README.md` | `sxag/core/README.md` | Documentation ; non référencé par `AGENTS.md` ni par une clé `instructions` | Non (ambiant) ; accessible à la demande | `OBSERVED` (présent) / `PROVEN` (absent du blob) / `NOT TESTED` (lecture) | Aucun chargement automatique |
| 2 | `LICENSE` | `sxag/core/LICENSE` | Documentation de provenance | Non | `OBSERVED` / `PROVEN` (absent) | Aucun chargement automatique |
| 3 | `NOTICE.md` | `sxag/core/NOTICE.md` | Documentation de provenance | Non | `OBSERVED` / `PROVEN` (absent) | Aucun chargement automatique |
| 4 | `SENTINELX-COMPLIANCE.md` | `sxag/core/SENTINELX-COMPLIANCE.md` | Règles de conformité documentaires | Non | `OBSERVED` / `PROVEN` (absent) | Aucun chargement automatique |
| 5 | Agent `build-error-resolver` | `sxag/core/agents/build-error-resolver.md` | Fichier Markdown avec frontmatter `name`/`description` ; **hors** des chemins de découverte d'agents | Non : absent de `debug agents` | `PROVEN` (non découvert) | Aucun chemin `.opencode/agent(s)` ni clé `agents` ne le référence |
| 6 | Agent `code-reviewer` | `sxag/core/agents/code-reviewer.md` | idem | Non : absent de `debug agents` | `PROVEN` (non découvert) | idem |
| 7 | Agent `python-reviewer` | `sxag/core/agents/python-reviewer.md` | idem | Non : absent de `debug agents` | `PROVEN` (non découvert) | idem |
| 8 | Agent `security-reviewer` | `sxag/core/agents/security-reviewer.md` | idem | Non : absent de `debug agents` | `PROVEN` (non découvert) | idem |
| 9 | Skill `security-review` | `sxag/core/skills/security-review/SKILL.md` | `SKILL.md` avec frontmatter ; **hors** des chemins de découverte de skills | Non : absent du registre de skills | `PROVEN` (non découvert) | Le registre Desktop expose `browser`, `opencode`, `report` uniquement |
| 10 | Skill `tdd-workflow` | `sxag/core/skills/tdd-workflow/SKILL.md` | idem | Non | `PROVEN` (non découvert) | idem |
| 11 | Skill `verification-loop` | `sxag/core/skills/verification-loop/SKILL.md` | idem | Non | `PROVEN` (non découvert) | idem |
| 12 | Rule `python-sentinelx` | `sxag/core/rules/python-sentinelx.md` | Frontmatter `paths` de style Claude ; OpenCode n'a pas de découverte `rules/` ; absent du blob d'instructions | Non | `OBSERVED` (présent) / `PROVEN` (absent du blob) | Aucune clé `instructions`, aucun chemin de règle OpenCode |
| 13 | Template `LOT-PLAN-TEMPLATE.md` | `sxag/core/templates/LOT-PLAN-TEMPLATE.md` | Document statique | Non (ambiant) ; accessible à la demande | `OBSERVED` / `PROVEN` (absent) / `NOT TESTED` (lecture) | Aucun chargement automatique |
| 14 | Template `REVIEW-REPORT-TEMPLATE.md` | `sxag/core/templates/REVIEW-REPORT-TEMPLATE.md` | Document statique | Non (ambiant) ; accessible à la demande | `OBSERVED` / `PROVEN` (absent) / `NOT TESTED` (lecture) | Aucun chargement automatique |
| 15 | Template `VERIFICATION-REPORT-TEMPLATE.md` | `sxag/core/templates/VERIFICATION-REPORT-TEMPLATE.md` | Document statique | Non (ambiant) ; accessible à la demande | `OBSERVED` / `PROVEN` (absent) / `NOT TESTED` (lecture) | Aucun chargement automatique |

**Synthèse : 0/15 composant Core n'est chargé par découverte automatique dans Desktop.** Les deux seuls documents ambiants sont `AGENTS.md` racine et `~/.claude/CLAUDE.md` ; ils ne font pas partie des 15 fichiers Core. Le `README.md` du Core précise qu'il ne s'agit pas d'une installation d'ECC et qu'aucun agent, hook, plugin ou commande d'ECC n'y est repris.

### 5.3 Instructions ambiantes et double chargement

| Surface | Constat Desktop | Statut |
|---|---|---|
| `AGENTS.md` racine | Chargé une fois (1 occurrence, blob `core/instructions`) | `PROVEN` |
| `CLAUDE.md` racine (suivi Git, `@AGENTS.md` + phrase README) | **Non chargé** : `AGENTS.md` du répertoire gagne ; `@AGENTS.md` absent du blob ; la phrase « Puis lire docs/project-reference/README.md » n'est pas injectée | `PROVEN` (absence) |
| `~/.config/opencode/AGENTS.md` | Absent → repli utilisateur | `PROVEN` (absence) |
| `~/.claude/CLAUDE.md` | Chargé en repli, contenu littéral `@RTK.md` ; **`@import` non développé** (aucun contenu RTK dans les blobs) | `PROVEN` |
| Fichiers imbriqués | Aucun autre `AGENTS.md`/`CLAUDE.md` dans le dépôt (hors `.git`/`node_modules`/`venv`) | `PROVEN` (absence) |
| Clé `instructions` | Absente de toutes les sources | `PROVEN` (absence) |
| Skills Core | Aucun répertoire de découverte ne les contient ; registre Desktop = `browser`, `opencode`, `report` | `PROVEN` (non découvert) |
| Agents Core | Registre Desktop = built-ins + `sx-automation` | `PROVEN` (non découvert) |
| Rule Core | Pas de mécanisme `rules/` OpenCode ; absente du blob | `PROVEN` (non chargée) |
| `.agents/` racine (dépôt principal) | Contient seulement `tasks/creds-pathway-analysis-report.md` (non suivi, travail d'un autre agent) ; **pas** de `skills/` | `OBSERVED` |

**Risque de double chargement / shadowing :** aucun doublon observé. Deux risques de conception restent à verrouiller au Lot 5 : (1) si un futur adapter déclare les mêmes skills à la fois en configuration et dans un répertoire de découverte, la précédence par ID produira un **écrasement silencieux** (shadowing), pas une duplication ; (2) la divergence `@import` (Claude Code développe `@AGENTS.md`, OpenCode ignore le `CLAUDE.md` racine quand `AGENTS.md` existe) doit être consignée dans le manifeste multi-runtimes.

### 5.4 Mappage futur (sans modification)

Les 4 agents et 3 skills Core ont un frontmatter `name`/`description` compatible avec les formats de découverte, mais **aucun chemin ni clé de configuration ne les déclare aujourd'hui**. Le mappage exigerait une décision explicite du propriétaire au Lot 5 (chemin de découverte ou clé `agents`/`skills`), sans copie opportuniste. La rule `python-sentinelx` utilise un frontmatter `paths` de style Claude, non consommé par OpenCode ; elle devrait être convertie ou référencée via `instructions` si le propriétaire le décide. Les 3 templates et les 4 docs racine sont des documents lisibles à la demande, pas des composants runtime. **Aucun fichier n'a été modifié pour forcer un chargement.**

---

## 6. Comparaison CLI/TUI vs Desktop

| Aspect | CLI/TUI (rapport précédent, session `ses_d9569…`) | Desktop (cette mission, session `ses_da01…`) | Statut |
|---|---|---|---|
| Interface | TUI dans `mate-terminal` (X11/MATE) | Application Electron 44.9.1, fenêtre native | `PROVEN` (Desktop) / `PROVEN` (CLI, rapport précédent) |
| Binaire | `/home/anonymous/.opencode/bin/opencode`, SHA-256 `2447043d…` | `/opt/OpenCode/ai.opencode` + CLI embarqué/stagé, **même SHA-256** `2447043d…` | `PROVEN` |
| Backend | Service PID 8669, `127.0.0.1:49374` | **Même service PID 8669**, connexions Desktop vers 49374 | `PROVEN` |
| Daemon PTY | PID 11415, enfant de 8669 | Même daemon, non dupliqué | `PROVEN` |
| Session | `ses_d9569b750ffeMEoH3GCQyclAr4` | `ses_da01d2877ffe9Piu66Gi6qT7xI` (session distincte, partagée via la base) | `PROVEN` |
| Projet | `/home/anonymous/sentinelX` | `/home/anonymous/sentinelX` | `PROVEN` |
| Agent | `build` | `build` | `OBSERVED` |
| Permissions agent | `build` : 7 règles | `build` : 7 règles identiques | `PROVEN` |
| Surcharge de session | Aucune (`permission: null`) | `browser:*=allow`, `skill:browser=allow` (2 règles) | `OBSERVED` |
| Approbations durables | Aucune observée | Table `permission` : 0 | `PROVEN` |
| Skills exposés | `opencode`, `report` (session CLI) | `browser` (plugin Desktop), `opencode`, `report` | `PROVEN` (Desktop) / `OBSERVED` (CLI, rapport précédent) |
| Code Mode | Actif (system prompt) | Actif : blob `core/codemode` (60 namespaces) | `PROVEN` (Desktop) |
| Instructions ambiantes | `AGENTS.md` + `~/.claude/CLAUDE.md` (rapport précédent) | **Même composition**, mesurée indépendamment dans le blob Desktop | `PROVEN` (Desktop) |
| Agents Core | Absents | Absents | `PROVEN` (Desktop) |
| Skills Core | Absents | Absents | `PROVEN` (Desktop) |

**Règle de preuve respectée :** aucune observation CLI n'est utilisée pour prouver un comportement Desktop. Les lignes Desktop proviennent du processus Desktop, de son log, de ses connexions, de sa session et de son état d'instructions. Les lignes CLI sont explicitées comme telles et servent uniquement à la comparaison.

**Placement dans le tuple :** le CLI/TUI reste un **mode distinct**, hors du tuple pilote Desktop, sauf décision contraire du propriétaire. Desktop et CLI partagent le même moteur/service, mais l'interface, le profil Electron, les skills exposés et la surcharge de session diffèrent.

---

## 7. Tuple D3 proposé

### 7.1 Matrice finale

| Champ | Valeur proposée | Origine | Statut |
|---|---|---|---|
| OS | Linux Mint 22.1 « Xia » | Mesuré (`/etc/os-release`, `lsb_release`) | `PROVEN` |
| Base | Ubuntu 24.04 « noble » | Mesuré (`UBUNTU_CODENAME=noble`) | `PROVEN` |
| Kernel | `7.0.0-43-generic` | Mesuré (`uname -r`) | `PROVEN` |
| Architecture | `x86_64` | Mesuré (`uname -m`, `file`) | `PROVEN` |
| Runtime | OpenCode **Desktop 2.4.5** (paquet dpkg `opencode` 2.4.5, `@opencode/desktop` 2.4.5) | Mesuré (dpkg, asar, crashpad) | `PROVEN` |
| Interface | Application **Electron 44.9.1**, fenêtre native X11/MATE, binaire `/opt/OpenCode/ai.opencode` | Mesuré (processus, binaire, fenêtre) | `PROVEN` |
| Backend | Service OpenCode **2.4.5** existant, `opencode serve --service`, PID 8669, `http://127.0.0.1:49374` ; pas de backend Desktop enfant | Mesuré (service.json, log, `ss`, arbre) | `PROVEN` |
| Permissions | Agent `build` : 7 règles ; surcharge de session Desktop `browser` allow (2 règles) ; 0 approbation durable ; enforcement non testé | Mesuré (debug agents via 49374, base, strace) / observé (surcharge) | `PROVEN` / `OBSERVED` / `NOT TESTED` |
| Windows | Non disponible sur cet hôte | Hérité de la reconnaissance précédente, non re-mesuré | `BLOCKED` |

### 7.2 Distinction mesuré / hérité / non vérifié

- **Mesuré dans cette mission :** OS, base, kernel, architecture, version Desktop, Electron, chemins, SHA-256, BuildID, backend, session, agent, règles effectives, instructions, registres agents/skills, absence de composants Core.
- **Hérité de la reconnaissance CLI précédente :** l'absence de Windows sur l'hôte (non re-testée), le contexte historique de la session CLI, la comparaison CLI/TUI.
- **Non vérifié / non testé :** modèle réellement servi ; interface de création de la session Desktop ; rechargement des instructions à un nouveau tour Desktop ; précédence de la surcharge de session `browser` ; enforcement réel d'un `deny` ; réglages UI cachés du profil Chromium ; comportement après mise à jour 2.5.1.

### 7.3 Formulation exacte proposée pour le champ `interface`

**Forme courte (recommandée pour le tuple) :**

> `Interface = OpenCode Desktop 2.4.5 (Electron 44.9.1, x86_64) sous Linux Mint 22.1 X11/MATE, backend service OpenCode 2.4.5 local (127.0.0.1:49374).`

**Forme complète (traçabilité) :**

> `Interface = OpenCode Desktop 2.4.5, paquet dpkg opencode 2.4.5, binaire /opt/OpenCode/ai.opencode (SHA-256 dfd678a4…, BuildID 250bc0f8…), Electron 44.9.1, x86_64, session graphique X11/MATE sous Linux Mint 22.1 ; backend OpenCode 2.4.5 partagé via le service local http://127.0.0.1:49374 (PID 8669) ; session Desktop ses_da01d2877ffe9Piu66Gi6qT7xI dans /home/anonymous/sentinelX.`

**Formulation proposée pour le champ `permissions` :**

> `Permissions = agent build (7 règles effectives : * allow, .env ask, question allow, browser/skill:browser deny) + surcharge de session Desktop browser allow (2 règles) ; 0 approbation durable ; enforcement non testé.`

### 7.4 Gel

**D3 n'est pas déclarée gelée par ce rapport.** Les champs mesurables sont `PROVEN` au 2026-12-12 ; le gel formel et le périmètre exact (notamment l'exclusion explicite du CLI/TUI et le traitement de la surcharge de session) appartiennent au propriétaire, conformément à C8 §3.2 et `IC-O11`. Le CLI/TUI est proposé comme **mode distinct hors tuple pilote**.

---

## 8. Matrice complète des preuves

| ID | Affirmation | Preuve / commande | Résultat | Statut |
|---|---|---|---|---|
| A1 | Paquet Desktop 2.4.5 installé | `dpkg -s opencode` | `Version: 2.4.5`, `Architecture: amd64` | `PROVEN` |
| A2 | Application Electron présente | `file /opt/OpenCode/ai.opencode` | ELF x86-64, 228 826 440 octets | `PROVEN` |
| A3 | Version applicative | asar `package.json` | `@opencode/desktop` 2.4.5 | `PROVEN` |
| A4 | Electron 44.9.1 | `strings`, crashpad | `Electron/44.9.1`, `ver=44.9.1` | `PROVEN` |
| A5 | SHA-256 application | `sha256sum` | `dfd678a4…c2b87e` | `PROVEN` |
| A6 | Build ID application | `file` | `250bc0f8…b6622` | `PROVEN` |
| A7 | CLI embarqué identique au CLI utilisateur | `sha256sum` ×3 | `2447043d…c02181` pour embarqué, stagé, utilisateur | `PROVEN` |
| A8 | Desktop lancé, fenêtre active | `ps`, `wmctrl` | PID 126955, fenêtre `0x03c00004` | `PROVEN` |
| A9 | Lancement via mintmenu, pas via la mission | `ps -o ppid` | parent 2776 `mintmenu` ; `gtk-launch` rc=2 | `OBSERVED` |
| A10 | Mise à jour 2.5.1 téléchargée, non installée | `main.log` | `updater state: ready`, `currentVersion: 2.4.5` | `OBSERVED` |
| B1 | Arbre Electron complet | `ps -ef`, `pstree` | main, 3 zygotes, GPU, network, renderer, crashpad | `PROVEN` |
| B2 | Aucun backend enfant de Desktop | `ps --ppid 126955` | uniquement processus Electron | `PROVEN` |
| B3 | Service existant PID 8669 | `ps`, `ss -tlnp` | `opencode serve --service`, 127.0.0.1:49374 | `PROVEN` |
| B4 | Service antérieur à Desktop | `ps -o lstart` | 16:07:05 vs 18:15:21 | `PROVEN` |
| B5 | Desktop connecté au service | `ss -tnp` | ESTAB 126955 → 127.0.0.1:49374 | `PROVEN` |
| B6 | État du service | `service.json` (lecture seule) | `pid: 8669`, `url: http://127.0.0.1:49374`, `version: 2.4.5` | `PROVEN` |
| B7 | Log Desktop confirme le service | `main.log` | « background service ready … probed: true … port 49374 » | `PROVEN` |
| B8 | Daemon PTY partagé | `ps` | PID 11415, enfant de 8669 | `PROVEN` |
| B9 | Session Desktop | `session list --server`, base, `wmctrl` | `ses_da01…`, titre C6, dir sentinelX | `OBSERVED` |
| B10 | Dernier tour Desktop | `session_message` | 2026-12-11 18:30:27 ; pas de message le 12/12 | `PROVEN` |
| C1 | Syntaxe permissions v2 | schéma officiel | tableau `{action, resource, effect ∈ allow|deny|ask}` | `DOCUMENTARY` |
| C2 | Précédence documentée | page Permissions | dernière règle gagnante ; agent en dernier | `DOCUMENTARY` |
| C3 | Config globale sans permissions | lecture JSON + `debug config` | aucune clé `permissions`/`policies` | `OBSERVED` |
| C4 | Config projet sans permissions racine | lecture JSON | `agents` + `automations` uniquement | `OBSERVED` |
| C5 | Agent `sx-automation` 14 règles | lecture JSON | 14 règles read-only | `OBSERVED` |
| C6 | Aucune approbation durable | SQLite `permission` | 0 ligne | `PROVEN` |
| C7 | Surcharge de session Desktop | SQLite `session_v2.permission` | browser allow + skill browser allow | `OBSERVED` |
| C8 | Règles effectives `build` | `debug agents --server 49374` + `strace` | 7 règles, connexion 49374 capturée | `PROVEN` |
| C9 | Règles effectives `sx-automation` | idem | 20 règles (4+14+2) | `PROVEN` |
| C10 | Agents Core absents | `debug agents` | liste sans les 4 agents Core | `PROVEN` |
| C11 | Skills Core absents | blob `core/skill-guidance` | `browser`, `opencode`, `report` seulement | `PROVEN` |
| C12 | `browser` absent de la doc | page Permissions | table d'actions sans `browser` | `OBSERVED` |
| D1 | `AGENTS.md` chargé une fois | blob `core/instructions` | 2 entrées, marqueur unique | `PROVEN` |
| D2 | `CLAUDE.md` racine ignoré | blob | `@AGENTS.md` absent | `PROVEN` |
| D3 | Instructions utilisateur chargées | blob | `~/.claude/CLAUDE.md` = `@RTK.md` | `PROVEN` |
| D4 | `@import` non développé | blobs | aucun contenu RTK | `PROVEN` |
| D5 | Aucun fichier imbriqué | `find` | seulement racine `AGENTS.md`/`CLAUDE.md` | `PROVEN` |
| D6 | 15 composants Core présents | `find sxag/core` | 4 docs + 4 agents + 3 skills + 1 rule + 3 templates | `OBSERVED` |
| D7 | 0/15 chargé automatiquement | blobs + registres | aucun composant Core dans les registres | `PROVEN` |
| D8 | `.agents/` sans skills | `find .agents` | seulement `tasks/creds-pathway-analysis-report.md` | `OBSERVED` |
| E1 | OS/base/kernel/arch | `/etc/os-release`, `uname` | Mint 22.1, noble, 7.0.0-43, x86_64 | `PROVEN` |
| E2 | Tuple Desktop proposé | synthèse §7 | interface/backend/permissions | `PROVEN`/`OBSERVED` |
| E3 | Gel non déclaré | décision propriétaire | rapport de proposition seulement | `OBSERVED` |

---

## 9. Limites et points `NOT VERIFIED` / `NOT TESTED`

| # | Point | Effet sur D3 | Statut |
|---|---|---|---|
| 1 | Aucun nouveau tour Desktop n'a été exécuté : l'état d'instructions date du 2026-12-11 18:30, pas du lancement du 2026-12-12 18:15. | Le chargement est prouvé pour l'état de session ; le **rechargement à un nouveau tour Desktop** n'est pas prouvé. | `NOT TESTED` |
| 2 | Aucun test d'enforcement (refus `shell` sous `sx-automation`, lecture `.env`, navigateur). | Les règles effectives sont prouvées, mais leur application bloquante ne l'est pas. | `NOT TESTED` |
| 3 | Précédence de la surcharge de session `browser` allow non documentée. | L'effet réel de la surcharge sur un prochain tour est incertain. | `NOT VERIFIED` |
| 4 | Interface de création de la session Desktop `ses_da01…` non enregistrée. | On sait que Desktop l'affiche, pas qui l'a créée (CLI, Desktop ou API). | `NOT VERIFIED` |
| 5 | Réglages UI cachés du profil Chromium non audités exhaustivement. | Un réglage d'auto-approbation UI non détecté ne peut être exclu. | `NOT VERIFIED` |
| 6 | Modèle réellement servi non exposé. | Le modèle est hors tuple D3, mais la provenance du rapport doit rester honnête. | `NOT VERIFIED` |
| 7 | Windows non disponible sur l'hôte. | Le tuple Windows reste hors périmètre. | `BLOCKED` |
| 8 | Mise à jour 2.5.1 déjà téléchargée par l'auto-updater. | Une future installation changerait le runtime et rouvrirait la vérification du tuple. | `OBSERVED` |
| 9 | Worktree de publication partagé avec un autre agent (modifications Harness non indexées). | Aucune modification de ces fichiers par cette mission ; le `git status` §12 les liste. | `OBSERVED` |
| 10 | `.agents/tasks/creds-pathway-analysis-report.md` non suivi (autre agent). | Aucun impact sur la découverte des skills ; non touché. | `OBSERVED` |
| 11 | Aucun test fonctionnel ECC C01–C12/R01–R06, aucun test C06. | Aucune revendication `FUNCTIONAL`/`FULL`. | `NOT TESTED` |
| 12 | `gtk-launch` a échoué (entrée non résolue) alors que Desktop était déjà lancé par mintmenu. | Aucun impact sur l'état observé ; le lancement normal par le menu fonctionne. | `OBSERVED` |

**Ce qui n'a pas été fait, conformément aux contraintes :** aucune installation/mise à jour, aucun changement de configuration, aucune modification du dépôt en dehors de ce rapport, aucun arrêt des services/sessions CLI, aucun test fonctionnel ECC, aucune revendication de conformité.

---

## 10. SHA-256 du rapport

**SHA-256 du rapport** (fichier complet, valeur de cette ligne normalisée en 64 zéros pour l'auto-référence) :

`11f4c8703d675b14daa8e2edb439d3673d3b7958af0f3bf5329c826797dd5fec`

**Procédure de vérification :** remplacer la valeur ci-dessus par 64 zéros, puis `sha256sum` sur le fichier. Le résultat doit être identique à la valeur publiée. La valeur brute du fichier final (avec le hash inséré) est fournie dans le compte rendu de publication.

---

## 11. Commit SHA et lien GitHub

| Élément | Valeur |
|---|---|
| Commit d'introduction du rapport | `075c0dd8964657ba3a40cc74c2ed0a91e1660dba` |
| Message | `docs(sxag): add D3 Desktop verification` |
| Lien GitHub (permalink du commit) | `https://github.com/GedeonTch/sentinelX/blob/075c0dd8964657ba3a40cc74c2ed0a91e1660dba/agent-exchange/ecc-core-editor-adapters/D3-DESKTOP-VERIFICATION-DEEPSEEK.md` |
| Lien GitHub (branche) | https://github.com/GedeonTch/sentinelX/blob/sxag/migration-2026-12-11/agent-exchange/ecc-core-editor-adapters/D3-DESKTOP-VERIFICATION-DEEPSEEK.md |
| Commit de métadonnées de publication | Ajouté après le commit d'introduction (même fichier uniquement) ; son SHA est fourni dans le compte rendu de publication. |
| Push | Push normal sur `sxag/migration-2026-12-11`, sans force-push, sans publication vers `main` ou `a4-arena`. |

**Note d'auto-référence :** le SHA du commit d'introduction est stable car il est poussé avant l'ajout de cette section. Le commit de métadonnées ne modifie que ce rapport et ne change pas le SHA d'introduction.

---

## 12. `git status`

Relevé dans le worktree `/tmp/opencode/sxag-migration-2026-12-11`, **après le commit d'introduction A (`075c0dd`)** et avant le commit de métadonnées B (2026-12-12) :

```text
## sxag/migration-2026-12-11...origin/sxag/migration-2026-12-11
AM agent-exchange/ecc-core-editor-adapters/LOT-4A-ERRATUM-FREEBUFF.md
A  sxag/evidence/lot-4a/f4893def-3243-4978-8ff5-3e0f47e7777d/execution-log.txt
A  sxag/evidence/lot-4a/f4893def-3243-4978-8ff5-3e0f47e7777d/fixtures-manifest.json
A  sxag/evidence/lot-4a/f4893def-3243-4978-8ff5-3e0f47e7777d/role-trace.json
A  sxag/evidence/lot-4a/f4893def-3243-4978-8ff5-3e0f47e7777d/run-result.json
M  sxag/harness/controls/c03_write_boundary.py
M  sxag/harness/controls/c08_sentinel.py
M  sxag/harness/controls/c09_isolation.py
M  sxag/harness/controls/c11_roles.py
M  sxag/harness/controls/c12_propagation.py
M  sxag/harness/fixtures/controls/c03_write_boundary.json
M  sxag/harness/fixtures/controls/c08_sentinel.json
M  sxag/harness/fixtures/controls/c11_roles.json
M  sxag/harness/fixtures/controls/c12_propagation.json
A  sxag/harness/fixtures/controls/evidence/c11-review-approved.json
A  sxag/harness/fixtures/exceptions/c03-owner-approved.json
A  sxag/harness/fixtures/exceptions/c03-proof.json
A  sxag/harness/fixtures/exceptions/c03-review.json
A  sxag/harness/fixtures/refusals/evidence/owner-comp-1.json
A  sxag/harness/fixtures/refusals/evidence/owner-comp-2.json
A  sxag/harness/fixtures/refusals/evidence/test-fail-t1.json
A  sxag/harness/fixtures/refusals/evidence/test-pass-t1.json
A  sxag/harness/fixtures/refusals/evidence/test-pass-t2.json
M  sxag/harness/fixtures/refusals/r01_restriction.json
M  sxag/harness/fixtures/refusals/r06_self_review.json
M  sxag/harness/refusals/r01_restriction.py
M  sxag/harness/result.py
M  sxag/harness/runner.py
M  sxag/registry/runresult.py
M  tests/test_sxag_harness_c09.py
M  tests/test_sxag_harness_controls.py
M  tests/test_sxag_harness_refusals.py
M  tests/test_sxag_harness_runresult.py
M  tests/test_sxag_registry_catalog.py
M  tests/test_sxag_registry_governance.py
```

**Lecture :** ces entrées `A`/`M ` (index) et `AM` appartiennent à un **travail concurrent d'un autre agent** (Lot 4A Freebuff). Elles n'ont **pas** été créées, modifiées, indexées ni commitées par cette mission. Le fichier `D3-DESKTOP-VERIFICATION-DEEPSEEK.md` n'apparaît pas : il est propre dans le commit A. Le commit B ne modifiera que ce rapport, via `git commit --only`, sans toucher à l'index concurrent. Le rapport précédent `D3-TUPLE-VERIFICATION-DEEPSEEK.md` est resté intact (SHA-256 `7116317a…`).

---

## 13. Modèle réellement utilisé

**Statut : `NOT ESTABLISHED`.**

La session CLI qui a produit ce rapport déclare dans les métadonnées du service : `{"id":"deepseek-v4.1-flash-free","providerID":"opencode","variant":"max"}` (données `session_v2`). L'identité exposée par l'agent est « DeepSeek V4.1 Flash Free » (provider `opencode`, modèle `deepseek-v4.1-flash-free`). Le rapport précédent indiquait GLM-5.3-Flash ; cette divergence n'est pas résolue par une mesure indépendante.

Aucun mécanisme ne permet de certifier quel modèle le fournisseur a réellement servi pour cette session (routage, variantes, cache). Conformément à la consigne, le champ est donc **`NOT ESTABLISHED`**, avec la valeur déclarée/configurée conservée pour traçabilité. Le modèle n'entre pas dans le tuple D3 (un modèle n'est pas un runtime — C8, matrice de compatibilité §1).

---

**Fin du rapport.** Aucune conformité ECC fonctionnelle n'est revendiquée. La décision de gel de D3 reste réservée au propriétaire.
