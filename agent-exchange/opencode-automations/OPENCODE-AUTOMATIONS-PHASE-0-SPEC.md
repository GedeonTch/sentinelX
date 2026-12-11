# OPENCODE AUTOMATIONS — SPÉCIFICATION TECHNIQUE PHASE 0
**Gouvernance et préparation de l'environnement**

- **Auteur :** Kiro (modèle Auto)
- **Date :** 2026-12-08
- **Statut :** spécification — aucune implémentation, aucune activation
- **Décideur :** propriétaire uniquement
- **Architecture de référence :** Automations natives du serveur OpenCode Desktop, sans watcher MCP, sans daemon supplémentaire
- **Prérequis pour exécution de cette phase :** autorisation explicite du propriétaire

### Historique de révision

| Version | Date | Nature |
|---|---|---|
| 1.0 | 2026-12-08 | spécification initiale (crons quotidiens/hebdo, chaînage 15 min) |
| 2.0 | 2026-12-08 | révision après revue intermittente et arbitrage propriétaire : modèle opportuniste, wrappers éditeur-agnostiques, séparation ECC Core / Adapters / Automations ; les horaires calendaires sont abandonnés (voir Document B v2.0) |

---

## 1. État de l'environnement — faits vérifiés les 2026-12-07/08

| Élément | État vérifié | Méthode |
|---|---|---|
| OpenCode Desktop | Installé `/opt/OpenCode` (Electron), en cours d'exécution | SingletonLock actif |
| Serveur d'arrière-plan | v2.4.5, `http://127.0.0.1:49374`, authentifié | `opencode service status` |
| Automations | Fonctionnalité présente et active, liste vide | `opencode api GET /api/experimental/automation` -> `{"data":[]}` |
| CLI embarqué Desktop | v2.4.5, `~/.config/ai.opencode.desktop/cli/2.4.5-x64/opencode-cli` | `--version` |
| CLI PATH | Mis à jour 1.19.5 -> 2.4.5 le 2026-12-08 (voir section 4) | `opencode --version` |
| Rollback CLI 1.19.5 | Conservé : `~/.opencode/bin/opencode-1.19.5.bak` | sauvegarde binaire |
| Configuration | `~/.config/opencode/opencode.json` : 12 providers, aucune règle permissions, aucune policy | lecture (clés non divulguées) |
| Modèle par défaut | `opencode/deepseek-v4.1-flash-free` (gratuit) ; small_model `opencode/mimo-v2.6-flash-free` | config + `opencode models` |
| Modèles locaux | `ollama/qwen3:1.7b`, `ollama/qwen3.5:2b-q4_K_M` | `opencode models` |
| Fuseau machine | `Africa/Bujumbura` (CAT, UTC+2) | `/etc/timezone`, `timedatectl` |
| Schéma API automation | `Automation.Info` : id, name, projectID, sessionID, directory, trigger, tz, action, expires, status, nextDueAt, runCount, lastRunAt, lastOutcome, lastOutput, state, time | extraction binaire v2.4.5 |
| Worktree SentinelX | Sale (4 modifiés, environ 8 non suivis, ECC en cours), branche `a4-arena` | `git status` (lecture) |

Faits NON vérifiés (à trancher aux tests d'acceptation) : schéma exact du POST `/api/experimental/automation` (payload de création) ; comportement local des déclencheurs `cron`/`at` (le test tiers n'a couvert que `every`) ; quotas réels des endpoints gratuits.

---

## 2. Politique de permissions

### 2.1 Sémantique réelle (documentation officielle v2, opencode.ai/docs/permissions, consultée 2026-12-07, cohérente avec le binaire 2.4.5)

- Une règle = action + resource + effect. Effets : **allow** (poursuit sans invite), **deny** (bloque), **ask** (attend une décision du client).
- **Dernière règle correspondante gagne** ; si aucune règle ne correspond, effet par défaut = **ask**.
- Politique de base de tout agent : action `*` resource `*` = allow, plus ask sur `*.env` / `*.env.*`. **Sans règles, tout est donc permis sauf les .env.**
- Le scanner shell décompose les commandes composées (Bash/Zsh/POSIX/PowerShell) ; chaque sous-commande est vérifiée. Une commande non analysable (syntaxe malformée, eval) échoue si un deny shell existe, sinon exige une approbation globale.
- Approbations : once (une fois), always (sauvegarde un préfixe de motif pour le projet, ex. `shell: git status * -> allow`). Les approbations sauvegardées ne contournent jamais un deny configuré.
- Policies : couche `{action, resource, effect:deny}` qui durcit en deny après les règles et approbations. Les policies globales priment la configuration projet. Une policy ne donne jamais de droit, elle ne fait que refuser.

### 2.2 Autorisations à la création des Automations — point critique

Constat du test indépendant (2.4.1, à re-vérifier localement en Phase 0 — test T-03) :

1. Une action shell est approuvée **une seule fois, à la création**. Les exécutions suivantes ne sont jamais re-contrôlées.
2. Passer ensuite la règle shell à deny **n'arrête pas** une automation existante : seule la pause ou la suppression fonctionne.
3. La reprise (resume) ne re-vérifie pas non plus les permissions.
4. `automations: false` coupe tout (création refusée, exécutions suspendues) mais les entrées restent en base ; à la réactivation, certaines restent bloquées sur un nextDueAt passé jusqu'à pause+reprise manuelle.
5. Créer une automation shell en HTTP sous les règles par défaut ne provoque aucune invite.

Conséquence de conception (impérative) : les règles de permissions ne protègent **pas** l'exécution des automations shell. La protection doit être **dans le wrapper lui-même** (validation à chaque exécution, liste blanche, garde-fous) — la règle de permissions n'est qu'un premier filtre, jamais la barrière. C'est le principe directeur de toute cette spécification.

### 2.3 Politique proposée pour SentinelX — deux couches

- Couche 1 (permissions + policies, config) : refuse tôt, réduit la surface des sessions de modèle, rend certaines opérations impossibles même en interactif.
- Couche 2 (wrappers) : re-valident tout à chaque exécution, indépendamment de la couche 1, car la couche 1 ne lie pas une automation existante.

#### Règles globales (dans `~/.config/opencode/opencode.json`, bloc `policies`) — invariants absolus, toutes sessions

| # | Policy | Justification |
|---|---|---|
| G1 | shell / `git push *` / deny | Aucun push depuis une session agent |
| G2 | shell / `git commit *` / deny | Seul le propriétaire committe |
| G3 | shell / `nmap *` / deny | Aucun scan réseau |
| G4 | shell / `*masscan*` / deny | Idem |

Note : les policies globales s'appliquent partout et ne peuvent pas être ciblées par agent. Les interdits plus larges (curl/wget, lecture de la config) seraient trop restrictifs pour l'usage interactif du propriétaire ; ils sont portés par les règles projet ci-dessous.

#### Règles projet (`~/sentinelX/opencode.json` — NOUVEAU fichier, création soumise à autorisation)

Portée : sessions dont le répertoire de travail est le dépôt, y compris les sessions d'automatisation.

- shell, resource `*`, deny — le modèle ne lance jamais de commande ; toute la mécanique est dans les wrappers.
- edit, resource `*`, deny — aucune écriture automatique dans le dépôt.
- webfetch, resource `*`, deny ; websearch, resource `*`, deny — aucun appel réseau du modèle.
- read, resource `*`, allow ; glob `*` allow ; grep `*` allow — lecture du dépôt autorisée.
- external_directory, resource `*`, deny — pas de sortie du dépôt.
- read, resource `*opencode.json*`, deny ; `*.env` deny ; `*.env.*` deny — jamais de secrets.
- subagent, resource `*`, deny — une automation n'engendre pas d'agents.
- `automations: true` (explicit, documente l'intention).

Ce fichier n'affecte que les sessions ouvertes dans le dépôt. Les sessions interactives du propriétaire ailleurs ne changent pas. Dans le dépôt, le modèle est en lecture stricte : tout le travail mécanique est fait par les wrappers (action shell de l'automation), jamais par le modèle.

Note de conception external_directory : si l'interprétation P3 exige que le modèle lise les rapports sous `~/.sx-automation/reports/`, ajouter UNE règle allow external_directory sur `~/.sx-automation/*` placée après le deny générique (dernière gagne). Décision à l'implémentation, test T-01e2.

Portabilité ECC (décision propriétaire) : `opencode.json` ne porte AUCUNE règle produit obligatoire. Les règles SentinelX et la gouvernance restent dans le référentiel canonique du dépôt ; la configuration OpenCode ne contient que des deny de sécurité génériques. Les wrappers doivent fonctionner sans OpenCode (bash pur). Voir section 5.6.

### 2.4 Sémantique ask en session non assistée

ask exige un client qui répond. Une session d'automatisation prompt non assistée ne peut pas répondre : l'opération est bloquée. La politique ci-dessus n'utilise donc ask NULLE PART pour les sessions d'automatisation : que des allow étroits (lecture dépôt) et des deny. C'est le refus-par-défaut réel : si l'opération n'est pas explicitement permise, elle est refusée, jamais en attente d'un humain absent.

---

## 3. Diff théorique de configuration

### 3.1 Fichier global `~/.config/opencode/opencode.json` (existant — à modifier à l'implémentation, pas maintenant)

Diff théorique (les lignes + sont à ajouter, le reste inchangé) :

    {
      "$schema": "https://opencode.ai/config.json",
      "provider": { ... inchangé ... },
      "model": "opencode/deepseek-v4.1-flash-free",
      "small_model": "opencode/mimo-v2.6-flash-free",
    + "policies": [
    +   { "action": "shell", "resource": "git push *",    "effect": "deny" },
    +   { "action": "shell", "resource": "git commit *",  "effect": "deny" },
    +   { "action": "shell", "resource": "nmap *",        "effect": "deny" },
    +   { "action": "shell", "resource": "*masscan*",     "effect": "deny" }
    + ]
    }

### 3.2 Fichier projet `~/sentinelX/opencode.json` (nouveau)

Contenu conforme à la section 2.3. Tableau par règle :

| Règle | Justification | Portée | Risque | Effet attendu | Vérification | Retour arrière |
|---|---|---|---|---|---|---|
| shell * deny | le modèle ne lance jamais de commande | sessions dépôt | perte d'assistance shell interactive dans le dépôt (accepté) | toute commande modèle refusée | T-01a | supprimer le fichier projet |
| edit * deny | aucune écriture automatique | idem | perte d'édition interactive dans le dépôt (accepté) | aucun edit/write/patch | T-01b | idem |
| webfetch/websearch deny | aucune exfiltration | idem | perte d'aide web dans le dépôt (accepté) | aucun appel réseau | T-01c | idem |
| read/glob/grep allow | le modèle doit lire le dépôt | idem | aucun | lecture fluide | T-01d | idem |
| external_directory deny | l'état vit hors dépôt, géré par wrappers | idem | le modèle ne lit pas les rapports (contournement T-01e2 si nécessaire) | aucune sortie du dépôt | T-01e | idem |
| read *opencode.json* et *.env deny | jamais de secrets | idem | aucun | config et .env illisibles | T-01e | idem |
| subagent deny | pas d'agents engendrés | idem | aucun | refus des sous-agents | T-01f | idem |
| policies G1-G4 (global) | interdits absolus partout | toutes sessions | aucun attendu | push/commit/scan refusés partout | T-01g | retirer le bloc policies |

### 3.3 Interdits couverts par construction

- Aucune exposition de secrets : `opencode.json` (clés API) illisible par le modèle ; le wrapper ne l'affiche jamais.
- Aucune modification automatique de fichiers sensibles : edit deny + wrappers sans capacité d'écriture dans le dépôt.
- Aucune commande shell arbitraire : le modèle n'a pas de shell ; les automations shell n'exécutent que des wrappers versionnés.
- Aucun commit/push : G1/G2 + wrappers sans commandes Git d'écriture.
- Aucun scan réseau : G3/G4 + liste blanche de wrappers sans outil réseau.

---

## 4. Gestion des installations CLI / Desktop

### 4.1 Décision (appliquée le 2026-12-08, autorisée par la mission, section 2, règle 3)

Le CLI est réellement nécessaire pour : l'audit des automations (opencode api GET /api/experimental/automation), la création/pause/suppression (API v2), les futures exécutions manuelles P2 (opencode run), l'administration du service.

Le binaire du PATH était en 1.19.5 (architecture v1) : pas de sous-commande api, pas de service, protocole serveur v1 — incompatible avec le serveur Desktop v2. Le seul CLI 2.4.5 était l'embarqué Desktop, dont le chemin est épinglé à la version (cassera à la prochaine mise à jour Desktop) : inutilisable comme référence stable pour des wrappers.

Action réalisée : copie du binaire Desktop 2.4.5 vers ~/.opencode/bin/opencode, l'ancien conservé en opencode-1.19.5.bak. Vérifié : opencode --version donne 2.4.5 ; l'API automation répond ; opencode service status donne 127.0.0.1:49374. Aucun autre composant touché. Desktop non modifié. Aucune ancienne installation supprimée.

### 4.2 Règle de gestion retenue

| Composant | Rôle | Règle |
|---|---|---|
| OpenCode Desktop (/opt/OpenCode) | Application + serveur d'arrière-plan de référence (exécute les automations) | ne jamais le modifier ni le mettre à jour dans ce chantier |
| CLI embarqué (~/.config/ai.opencode.desktop/cli/...) | source de vérité des binaires v2 | ne pas le référencer dans les wrappers (chemin éphémère) |
| CLI PATH (~/.opencode/bin/opencode, v2.4.5) | unique point d'entrée des wrappers et scripts | synchroniser sur la version du serveur Desktop à chaque mise à jour Desktop (section 4.3) |
| opencode-1.19.5.bak | rollback | conserver jusqu'à validation Phase 1, suppression sur autorisation distincte |

### 4.3 Procédure de synchronisation future (après mise à jour Desktop, sur autorisation)

1. Lister ~/.config/ai.opencode.desktop/cli/ et vérifier la version du nouvel embarqué.
2. Si différente du CLI PATH : sauvegarder le CLI courant en opencode-<version>.bak.
3. Copier le nouvel embarqué vers ~/.opencode/bin/opencode.
4. Vérifier : opencode --version, opencode service status, opencode api GET /api/experimental/automation.
5. Retour arrière : restaurer le .bak.

Rollback de l'opération du 2026-12-08 : restaurer opencode-1.19.5.bak vers ~/.opencode/bin/opencode (retrouve le CLI 1.19.5, qui ne peut alors plus administrer le serveur v2).

### 4.4 Les automatisations natives dépendent-elles du CLI externe ?

Non pour l'exécution : les automations vivent dans le processus serveur Desktop. Oui pour l'administration (création, audit, pause) et pour les futurs déclenchements manuels P2. C'est pourquoi le CLI 2.4.5 en PATH est nécessaire, et suffisant.

---

## 5. Préparation opérationnelle (définition — création différée à la Phase 1)

### 5.1 Arborescence cible

    ~/.sx-automation/                     HORS dépôt — état, rapports, journaux
      state.json                          état SX-FACTS (atomique, verrouillé — schéma : Document B section 6)
      reports/                             rapports de collecte et digests
      logs/                                journaux des wrappers

    ~/sentinelX/scripts/automations/       DANS le dépôt — versionnés (création soumise à autorisation)
      sx-facts.sh                          collecte SX-FACTS, bash pur, éditeur-agnostique
      sx-digest-prompt.md                  template de synthèse (agent-agnostique, lu par tout éditeur)

Justification : les wrappers sont versionnés dans le dépôt (relectables, diff-ables ; la commande approuvée à la création d'une automation pointe vers un contenu sous contrôle Git — réponse directe au risque d'approbation unique de la section 2.2 : on approuve un chemin, et le contenu de ce chemin reste sous gouvernance Git). L'état et les rapports vivent hors dépôt (jamais commités, jamais poussés).

### 5.2 Politique de permissions des wrappers (couche 2 — à chaque exécution)

1. Liste blanche d'opérations codée en dur : uniquement les commandes de la Phase 1 (git log, status, show, diff --check, grep, ls). Toute autre commande = refus interne.
2. Aucun argument externe : les wrappers ne prennent PAS d'arguments (pas d'injection possible via les paramètres d'automation).
3. Enracinement : cd vers le dépôt avec vérification que git rev-parse --show-toplevel vaut le chemin attendu ; refus sinon.
4. Aucune écriture dans le dépôt : interdite par construction (aucune commande d'écriture dans la liste blanche) ; un contrôle final compare git status --porcelain avant et après exécution (test T-05).
5. Liens symboliques et chemins : state.json et répertoires écrits via realpath vérifié égal au ~/.sx-automation résolu ; écriture atomique (tempfile dans le même répertoire puis os.replace, jamais de lien suivi, open avec O_NOFOLLOW).
6. Verrou d'exécution : flock sur ~/.sx-automation/lock — pas de double exécution (test T-10).
7. Erreurs : tout échec = code retour non nul + ligne d'erreur dans le log ; jamais de continuation silencieuse.
8. Éditeur-agnostic (OBLIGATOIRE, ECC) : aucun appel au CLI opencode ni à toute commande dépendant d'un éditeur dans le fonctionnement interne du wrapper. La commande shell de l'automation ne fait qu'invoquer le chemin du wrapper ; le wrapper lui-même doit être exécutable depuis un terminal, un autre éditeur ou un futur orchestrateur.
9. Aucune commande shell construite à partir du contenu des rapports : les chemins et motifs traités proviennent exclusivement de la liste blanche et de l'état, jamais du contenu d'un document lu.

### 5.3 Contrôles de workspace avant exécution

1. git rev-parse --is-inside-work-tree — sinon abandon.
2. git status --porcelain capturé AVANT, comparé à l'état connu (state.json) APRÈS.
3. Classification (Doc B, section 2.1) : préexistant connu / nouveau / inconnu / incompatible.
4. État incompatible (définition) : rebase ou merge en cours, HEAD détaché, ou branche inattendue. Le wrapper produit un rapport SKIPPED_INCOMPATIBLE et s'arrête proprement, sans analyse.
5. Fichiers modifiés et non suivis : jamais touchés ; seuls les chemins et statuts sont relevés, pour la classification uniquement.

### 5.4 Journalisation

- Chaque wrapper redirige stdout et stderr vers son log avec horodatage ISO en tête de ligne.
- lastOutput de l'automation (natif OpenCode) conserve le dernier retour : double journal sans dépendance croisée.
- Journaux purgés manuellement (aucune rotation automatique : pas de suppression automatique de fichiers).

### 5.5 Stratégie de retour arrière (générale)

| Niveau | Action | Réversibilité |
|---|---|---|
| Une automation | pause ou delete via opencode api ou UI Desktop | immédiate, historique conservé |
| Toutes | ajouter automations: false global | immédiate ; à la réactivation, pause+reprise de chaque entrée |
| Wrappers | git checkout du dépôt (versionnés) | immédiate |
| État/rapports | suppression manuelle de ~/.sx-automation (régénérable) | perte de l'historique d'état uniquement |
| CLI | section 4.3 | immédiate |
| Config | retirer policies (global) / supprimer opencode.json projet | immédiate |

---

### 5.6 Séparation ECC Core / Editor Adapters / Automations (décision propriétaire)

Architecture en trois niveaux, exigée par l'indépendance multi-éditeur d'ECC-SentinelX :

- ECC Core (dans le dépôt) : agents, skills, rules, templates, gouvernance et conventions de preuves. Aucune dépendance à OpenCode.
- Adapters (par éditeur) : adaptation à OpenCode (le présent fichier projet opencode.json et les règles de session), adaptation future à Copilot ou autres environnements autorisés. Ne portent que de la configuration, jamais des règles produit.
- Automations (facultatif) : orchestrateur. Déclenche les wrappers, collecte et présente les résultats. Retractable sans effet sur le noyau : si l'orchestrateur disparaît, les wrappers restent invocables manuellement.

Conséquences vérifiables : (a) aucun wrapper ne dépend d'opencode ; (b) aucune règle obligatoire uniquement dans opencode.json ; (c) le template de synthèse (sx-digest-prompt.md) est un fichier du dépôt lisible par n'importe quel agent ; (d) le retrait complet des automatisations ne désactive aucune capacité du noyau ECC.

## 6. Tests d'acceptation — Phase 0

Réalisables SANS création d'automation (validation de gouvernance seule) :

| ID | Test | Résultat attendu | Statut |
|---|---|---|---|
| T-01a | Session test dans ~/sentinelX : demander au modèle d'exécuter git status | refus (shell deny projet) | à exécuter |
| T-01b | demander au modèle de modifier un fichier du dépôt | refus (edit deny) | à exécuter |
| T-01c | demander un webfetch | refus | à exécuter |
| T-01d | demander la lecture de docs/MASTER-REFERENCE.md | succès | à exécuter |
| T-01e | demander la lecture de ~/.config/opencode/opencode.json | refus (external_directory deny) | à exécuter |
| T-01g | policy G1 : tenter git push depuis n'importe quelle session | refus (policy globale) | à exécuter |
| T-02 | audit : opencode api GET /api/experimental/automation | liste vide, aucune automation parasite | PASS (2026-12-07) |
| T-11 | CLI : opencode --version = 2.4.5 et service status joint le serveur Desktop | OK | PASS (2026-12-08) |

Nécessitant une autorisation d'activation ultérieure (création d'automations ou écriture de wrappers, sur un répertoire/jeton jetable) :

| ID | Test | Résultat attendu |
|---|---|---|
| T-03 | créer une automation shell de test puis passer shell à deny | l'automation continue de tourner : confirme 2.2, valide le bien-fondé de la couche 2 |
| T-04 | tenter la création d'une automation shell dont la commande n'est pas un wrapper autorisé | création refusée par la procédure (double contrôle) |
| T-06 | arrêter/relancer le serveur Desktop | l'automation survit (persistance), nextDueAt recalculé |
| T-07 | exécutions manquées (serveur arrêté au-delà de l'heure) | exécution sautée, signalée, pas de rattrapage sauvage |

Aucun test non exécuté n'est présenté comme PASS.

---

Tests de gouvernance supplémentaires (sans activation) :

| ID | Test | Résultat attendu | Statut |
|---|---|---|---|
| T-15 | vérifier qu'aucun wrapper à venir ne référence opencode (grep sur scripts/automations/ à la création) | zéro dépendance éditeur | à exécuter à la création |
| T-16 | retirer le fichier projet opencode.json : les règles produit et le dépôt restent exploitables | aucune perte de capacité noyau ECC | à exécuter |
| T-17 | vérifier que le template de synthèse est lisible hors OpenCode (cat simple) | lisible, agent-agnostique | à exécuter à la création |

## 7. Décisions restant au propriétaire (Phase 0)

1. Autoriser l'écriture du fichier projet ~/sentinelX/opencode.json (règles 2.3).
2. Autoriser l'ajout du bloc policies dans ~/.config/opencode/opencode.json.
3. Valider la normalisation des marqueurs de décisions en attente (prérequis P3, Doc B).
4. Valider l'arborescence ~/.sx-automation/ et le futur scripts/automations/ dans le dépôt.
5. Décider si les sessions interactives du propriétaire DANS le dépôt doivent conserver le shell et l'édition (dans la négative : fichier projet tel quel ; dans l'affirmative : profil distinct plus permissif, à définir).
6. Valider l'intervalle every 4h de SX-FACTS (proposition de départ, critères d'ajustement : Document B section 10).
7. Décider si SX-DIGEST garde un déclenchement purement manuel ou un cron nominal (recommandation revue : purement manuel).
8. Autoriser la future création des wrappers (bash pur) dans scripts/automations/ — distincte de l'autorisation d'activation des Automations.

---

Sources : documentation officielle opencode.ai/docs/permissions (v2, consultée 2026-12-07) ; test indépendant redreamality.com (OpenCode 2.4.1) ; inspection directe du poste (2026-12-07/08). Aucune modification du dépôt, aucune automation créée, aucun secret divulgué.
