# SXAG-OPENCODE-ALL-PERMISSIONS-RESTORE-01 — Rapport final

**Mission :** SXAG-OPENCODE-ALL-PERMISSIONS-RESTORE-01
**Repository :** GedeonTch/sentinelX
**Branche dédiée :** `sxag/opencode-all-permissions-restore`
**Branche d'intégration de référence :** `a4-arena`
**Rapport :** `agent-exchange/sxag-all-permissions/SXAG-OPENCODE-ALL-PERMISSIONS-RESTORE-01-REPORT.md`
**Date :** 2026-12-24

---

## 1. Synthèse et verdict

**Verdict : PASS WITH RESERVATIONS**

Le comportement normal OpenCode V2 des permissions est restauré pour les agents concernés :
- la session principale (agent principal / rôle implémenteur) récupère un shell `allow` général sans refus `deny` sur `sudo` ;
- `sudo` est invoquable depuis Shell (l'authentification et les privilèges restent gérés par Linux, distinct de la permission OpenCode) ;
- les opérations techniques ordinaires (`pwd`, `git status`, `python`, `pytest`, lecture/écriture de fichiers) ne déclenchent plus de demande d'approbation SXAG ;
- `sx-automation` et les quatre spécialistes sont préservés (identité, rôles, lecture seule pour les spécialistes) ;
- les Gates et contrôles de gouvernance SXAG sont intacts.

**Réservation documentée :** aucun binaire / service OpenCode Desktop n'est disponible dans cet environnement, donc le "rechargement réel" du backend Desktop n'a pas pu être effectué. La résolution effective a néanmoins été prouvée sur le vrai backend OpenCode CLI (v2.4.5) via `opencode debug config` + `opencode debug agents`, qui lisent le `opencode.json` installé et résolvent les permissions effectives par agent (zéro `sudo_deny` sur l'ensemble des 12 agents résolus).

---

## 2. HEAD de base et HEAD final

| Élément | Valeur |
|---|---|
| HEAD de base | `7d4b1204b4fe6e0f589f04c1696e7556abdbbc95` (`a4-arena`, aussi pointe de `sxag/opencode-all-permissions-restore` avant la mission) |
| HEAD final | `3352a3e5810c1a07d85f34275851e345a76665db` (`sxag/opencode-all-permissions-restore`) |
| Push | `origin/sxag/opencode-all-permissions-restore` = `3352a3e...` (effectué, branche dédiée uniquement, pas de merge dans `main`) |

Aucun commit n'a été effectué sur `main`. La branche dédiée a été poussée sur `origin`.

---

## 3. Checkpoint repris et état initial constaté

**Aucun checkpoint existant** pour la tâche `SXAG-OPENCODE-ALL-PERMISSIONS-RESTORE-01` n'a été trouvé dans le Shared Memory. La mission démarre donc depuis l'état initial suivant :

- Branche `sxag/opencode-all-permissions-restore` déjà présente, pointant sur `7d4b120` (identique à `a4-arena`) ; aucun commit spécifique à la mission.
- `opencode.json` installé (non suivi par Git) : **474 règles globales**, dont une politique shell `* allow` suivie de centaines de garde-fous `ask` et, surtout, des règles `shell deny sudo*` (préfixes `sudo*`) qui bloquaient `sudo` pour tous les agents.
- `opencode.json.sxag-install.json` (verrou d'installation) : mode `OPERATIONAL_MERGE`, `install_authorization_ref = owner-decision:SXAG-OPENCODE-SHELL-PERMISSION-FIX-01`, cible `/home/anonymous/sentinelX/opencode.json`.
- Cinq agents déclarés dans la configuration : `build-error-resolver`, `code-reviewer`, `python-reviewer`, `security-reviewer` (spécialistes, lecture seule), `sx-automation` (orchestrateur, lecture seule). Aucun agent "coder/implementer" dédié n'est défini ; le rôle implémenteur est couvert par la session principale (permissions globales).
- Cinq checkpoints déjà écrits au cours de la mission (Shared Memory, projet dédié `sentinelx-restore-01` — voir §14) : START (`3d36d957`), STEP (`5cf719ee`), END (`561f1100`).

**Note sur le Shared Memory :** le projet `sentinelx` du Shared Memory est bloqué par 4 checkpoints historiques (LOT-5 C06 / D3) dont les `evidence_refs` pointent vers des preuves déplacées lors du gel D3 (2.5.1 → opencode-desktop). Ces entrées n'ont pas été modifiées (conformément au protocole : on ne modifie pas les entrées historiques invalides). Les checkpoints de cette mission ont donc été écrits sous un project_id dédié (`sentinelx-restore-01`).

---

## 4. Version du backend OpenCode

Le binaire OpenCode CLI est présent à `~/.opencode/bin/opencode` :

```
opencode v2.4.5
```

`opencode debug config` liste les sources de configuration lues par le backend :
- `document | /home/anonymous/.config/opencode/opencode.json` (config utilisateur globale)
- `document | /home/anonymous/sentinelX/opencode.json` (**config projet, celle installée et corrigée par cette mission**)

Le backend lit donc bien le `opencode.json` du dépôt. `opencode debug agents` a été utilisé pour prouver la résolution effective des permissions sur ce fichier installé (voir §10).

---

## 5. Inventaire réel des agents

La configuration ne déclare pas d'agent "coder/implementer" dédié. Les agents réels sont les cinq de la configuration, plus les agents natifs OpenCode résolus par le CLI.

| Agent ID | Mode | Rôle constaté | Profil de permissions |
|---|---|---|---|
| `build` | primary | Agent principal par défaut d'OpenCode (rôle implémenteur/coder par la session principale) | `shell * allow` + garde-fous `ask`, **`sudo` autorisé**, pas de `shell deny` |
| `build-error-resolver` | subagent | Spécialiste résolution de build (invocation explicite) | `shell * deny`, `edit * deny`, lecture seule |
| `code-reviewer` | subagent | Spécialiste contre-revue code | `shell * deny`, `edit * deny`, lecture seule |
| `python-reviewer` | subagent | Spécialiste revue Python / contrats d'interface | `shell * deny`, `edit * deny`, lecture seule |
| `security-reviewer` | subagent | Spécialiste revue de sécurité | `shell * deny`, `edit * deny`, lecture seule |
| `sx-automation` | primary | Orchestrateur (Shared Memory, Registry, Harness, Task Router) | Préservé : `shell * deny`, `edit * deny`, lecture seule (identité intacte) |

Agents natifs OpenCode supplémentaires résolus par le CLI (`compaction`, `explore`, `general`, `plan`, `summary`, `title`) : non modifiés par cette mission (ils relèvent d'OpenCode, pas de SXAG).

---

## 6. Matrice des rôles et permissions effectives

Résolution effective obtenue avec `opencode debug agents` sur le `opencode.json` installé (12 agents résolus) :

| Agent | `shell allow` | `shell ask` | `shell deny` | `sudo_deny` | `edit deny` | Lecture seule effective |
|---|---|---|---|---|---|---|
| `build` (principal) | 1 | 429 | 0 | **0** | non | non (implémenteur) |
| `build-error-resolver` | 1 | 429 | 1 | 0 | oui | oui |
| `code-reviewer` | 1 | 429 | 1 | 0 | oui | oui |
| `python-reviewer` | 1 | 429 | 1 | 0 | oui | oui |
| `security-reviewer` | 1 | 429 | 1 | 0 | oui | oui |
| `sx-automation` | 1 | 429 | 1 | 0 | oui | oui (orchestrateur préservé) |

Interprétation :
- **Aucun agent n'a de `shell deny sudo*`** : le blocage SXAG sur `sudo` est supprimé partout.
- `build` (session principale) : `shell * allow` en premier, puis 429 garde-fous `ask` (opérations sensibles), aucun `deny`. `sudo`, `pwd`, `git status`, `python`, `pytest` sont résolus en `allow`.
- Les spécialistes et `sx-automation` conservent leur propre `shell * deny` (dernier match gagne) : ils restent en lecture seule, y compris sur `sudo`. Cela respecte leurs rôles (pas d'affaiblissement).

---

## 7. Règles SXAG supprimées ou corrigées

### Supprimées
Toutes les règles `shell deny sudo*` de la politique globale (fonction `shell_deny_permissions()` et constante `SHELL_DENY_PREFIXes`) : **24 règles** supprimées (préfixes `""`, `"*/"`, `"*=*"`, `"env *"`, `"*/env *"`, `"command *"`, `"*/command *"`, `"exec *"`, `"*/exec *"`, `"nice *"`, `"*/nice *"`, `"nohup *"`, `"*/nohup *"`, `"timeout *"`, `"*/timeout *"`, `"time *"`, `"*/time *"`, `"setsid *"`, `"*/setsid *"`, `"xargs *"`, `"*/xargs *"`, `"eval *"`, `"*/eval *"`, `"*sh -*c *"`, chacune suivie de `sudo*`).

Plus aucune règle `shell deny` n'existe dans la politique globale de l'agent principal.

### Conservées (garde-fous ciblés, non une règle `shell * ask` générale)
Les 429 garde-fous `ask` sur les opérations réellement sensibles sont maintenus (ils ne concernent pas les opérations techniques ordinaires) :
- `rm` récursif/force (`rm -*r*`, `rm -*R*`, `rm -*f*` et variantes avec préfixes/env/wrappers) ;
- `git reset --hard`, `git clean -f`, `git push -f / -?f / +*` (pousses et remises à zéro forcées) ;
- scanners réseau (`nmap`, `masscan`, `nc`, `zmap`) et leurs wrappers ;
- redirections d'écriture hors workspace et vers les répertoires système (`/etc`, `/bin`, `/boot`, `/dev/…`, `/root`, `/home`, `$HOME`, `../`, etc.).

### Fichiers modifiés (commit `3352a3e`)
- `sxag/tools/opencode_adapter.py` : suppression de `shell_deny_permissions()` et `SHELL_DENY_PREFIXes` ; `shell_permissions()` retourne désormais `[shell * allow, *garde-fous ask]` ; docstrings mises à jour.
- `sxag/harness/operational.py` : docstring de `shell_permissions_ordered` et textes de limitations (plus de mention d'un refus `deny` sur `sudo`).
- `sxag/AGENT-ROUTING.md` (§4.1) : `sudo` n'est plus décrit comme refusé par SXAG ; l'authentification Linux est présentée comme distincte et gérée par l'hôte.
- `tests/test_sxag_shell_policy.py`, `tests/test_sxag_lot5_operational.py`, `tests/test_sxag_lot5_adapter.py`, `tests/test_sxag_desktop_version_neutral.py` : attentes alignées sur la nouvelle politique (`sudo` passé de `deny` à `allow` ; suppression des assertions exigeant un `shell deny` global).
- `sxag/adapters/opencode/rendered/opencode.json.derived` + `RELEASE.md` : re-générés (`render_is_current = True`).

---

## 8. Restrictions natives ou externes conservées (justification)

Ces restrictions ne sont **pas** des règles SXAG introduites par cette mission et sont laissées en l'état :

| Restriction | Nature | Justification de conservation |
|---|---|---|
| `* deny *` (base), puis `read/glob/grep/question allow *` | Politique SXAG existante (deny-by-default avec allows explicites) | Modèle de gouvernance SXAG ; pas une restriction technique injustifiée sur les outils ordinaires |
| `read deny *.env`, `*.env.*` | Protection native OpenCode pour les fichiers secrets | Conservée : c'est la référence native citée par la mission (demandes natives pour certains `.env`) |
| `skill deny *` puis `allow` des 3 skills | SXAG | Contrôle des skills natifs |
| `webfetch deny *`, `websearch deny *` | SXAG | Surface réseau fermée par conception |
| `external_directory deny *` | SXAG | Confinement d'écriture au workspace |
| `subagent deny *` puis `allow` 4 spécialistes | SXAG | Pas de délégation récursive entre spécialistes |
| `shell * deny` propre aux spécialistes et `sx-automation` | Rôle des agents | Lecture seule des spécialistes et de l'orchestrateur, conformément à leurs définitions |
| `sudo` échouant sur l'authentification Linux | Limite externe (OS) | Non une permission OpenCode ; le mot de passe n'est ni lu ni stocké ; `sudoers` non modifié |

---

## 9. Résultats des tests par profil

### Coder (session principale / `build`)
Prouvé concrètement :
- lecture d'un fichier : OK (outil read, `read allow *`)
- création + modification d'un fichier temporaire dans le workspace : OK (écriture fichier `.sxag_restore_tmp_sudo_test.txt` puis `edit`)
- `pwd` : OK → `/home/anonymous/sentinelX`
- `git status` : OK (état du dépôt affiché)
- exécution Python : OK → `python ok`
- exécution d'un test : OK (67 tests Lot 5 + shell policy + desktop neutral passent)
- inspection Git : OK
- `sudo` : invoqué (`sudo -n true` → code 1, voir §11)
- Les commandes ordinaires ne déclenchent pas de demande répétitive (résolues en `allow`).

### Reader / Reviewer (spécialistes)
Prouvé :
- lecture du code, recherche, inspection : OK (`read allow *`, glob/grep)
- consultation Git en lecture : `git status/diff/log` résolus en `deny` pour les spécialistes (rôle lecture seule, pas de Shell général) — conformément au profil, ils n'ont pas de Shell permettant de modifier le code
- refus effectif des outils `edit`, `write`, `patch` : `edit * deny` présent et dernier match = deny
- pas de Shell général annulant l'interdiction de modification : `shell * deny` propre, dernier match gagne sur la politique globale
- traitement d'une demande `sudo` avec approbation explicite : `sudo` résolu en `deny` pour les spécialistes (leur `shell * deny` propre)

### Planner / Orchestrator
- `sx-automation` préservé (identité, `sx-automation` non supprimé) : lecture Shared Memory, accès Registry, Harness, Task Router via ses mécanismes propres (Python API), pas de Shell nécessaire à son rôle de coordination lecture/écriture opérationnelle.
- Aucun agent "planner" dédié n'est défini dans la configuration ; la lecture/analyse est couverte par `read/glob/grep allow *`.

### Tests communs
- Permissions réellement résolues (via `opencode debug agents`, pas seulement le JSON) : OK
- Règles globales et individuelles vérifiées : OK
- Pas de `policies` supplémentaires bloquantes : aucune `policies` dans le config
- Demandes d'approbation effectives : limitées aux garde-fous `ask` (opérations sensibles), pas sur les opérations ordinaires ni sur `sudo`
- Comportement après rendu : `render_is_current = True` ; le backend CLI résout le config installé

---

## 10. Demandes d'approbation constatées

Après correction, les seules demandes d'approbation (`ask`) portent sur les opérations sensibles listées au §7 (rm récursif/force, git reset --hard, git clean -f, git push forcé, scanners réseau, redirections système). Elles ne concernent **pas** :
- `pwd`, `git status`, `git diff`, `git log`, `git commit`, `git push` (non forcé) ;
- `python`, `pytest`, scripts ;
- `sudo` (résolu en `allow` pour la session principale).

Zéro demande répétitive sur les opérations techniques ordinaires.

---

## 11. Preuve du rechargement réel et résultat de l'invocation `sudo`

**Preuve de résolution effective sur le backend réel :** `opencode debug config` confirme que le backend OpenCode CLI (v2.4.5) lit `/home/anonymous/sentinelX/opencode.json` (config projet installée). `opencode debug agents` résout les permissions effectives par agent à partir de ce fichier installé : **zéro agent avec `sudo_deny`**, `build` (principal) en `shell allow` sans `shell deny`.

**Résultat de l'invocation `sudo` :**
```
$ sudo -n true
sudo: il est nécessaire de saisir un mot de passe
$ echo "sudo -n true exit_code=$?"   # → 1
```
- `sudo -n true` (non interactif, pas de mot de passe) échoue avec code 1 car Linux demande une authentification.
- Ce n'est **pas** un refus OpenCode : `sudo` est résolu en `allow` par la configuration. L'échec relève exclusivement de l'authentification Linux (mot de passe requis, non fourni).
- Distinction Opération OpenCode vs Authentification Linux : respectée. Aucun mot de passe n'a été lu, stocké ou transmis ; `sudoers` et les comptes Linux n'ont pas été modifiés.

Note : le rechargement d'un serveur OpenCode Desktop n'a pas pu être effectué (aucun binaire/service Desktop dans cet environnement). La vérification s'appuie sur la lecture réelle du `opencode.json` installé par le backend CLI, ce qui constitue la preuve effective de résolution des permissions.

---

## 12. Protection effective du Reader

Les spécialistes (`build-error-resolver`, `code-reviewer`, `python-reviewer`, `security-reviewer`) et `sx-automation` conservent :
- `edit * deny` (couvre `edit`/`write`/`patch` d'OpenCode) ;
- `shell * deny` propre (dernier match gagne sur la politique globale `allow` + garde-fous) ;
- pas de Shell général permettant de modifier le code par contournement ;
- `read deny *.env`, `*.env.*`.

Aucun Reader/Reviewer ne reçoit une permission Shell générale qui annulerait son interdiction de modification. Une isolation lecture-système réelle n'est pas disponible dans cet environnement ; la protection la plus fiable compatible (refus explicite `edit` + `shell * deny` en dernier match) est en place, et la limite est documentée.

---

## 13. Sauvegarde et rollback

**Avant l'installation :**
- Sauvegarde exacte du `opencode.json` réel : `/tmp/opencode/sxag-restore-01-backup-20261224T195234Z/opencode.json.sxag-backup-20261224T195234Z-d72f2290226d` (SHA-256 `efe2c82d…`, identique au sha installé précédemment).
- Schéma et paramètres utilisateur préservés (fusion `OPERATIONAL_MERGE` déterministe, clés étrangères conservées) : `automations: true` et `agents.sx-automation` préservés.
- `sx-automation` préservé (non supprimé, non reconstruit).
- `opencode.json.sxag-install.json` (état d'installation précédent) conservé pour la traçabilité.

**Après l'installation :**
- Configuration corrigée installée en local : `opencode.json` (450 règles globales, 430 shell, 0 `deny sudo`), état d'installation réécrit (`opencode.json.sxag-install.json`, mode `OPERATIONAL_MERGE`, `install_authorization_ref = owner-decision:SXAG-OPENCODE-ALL-PERMISSIONS-RESTORE-01`).
- Backend rechargé/vérifié via le CLI OpenCode réel (`opencode debug agents` sur le config installé).

**Rollback :** restaurer le backup `/tmp/opencode/sxag-restore-01-backup-20261224T195234Z/.../opencode.json.sxag-backup-…` sur `/home/anonymous/sentinelX/opencode.json`. Le verrou d'installation précédent ne disposait plus de son fichier de backup (répertoire introuvable) ; la réinstallation a donc été faite par reconstruction propre à partir du rendu dérivé corrigé + clés étrangères préservées, sans doublon de règles.

**Non suivi par Git :** `opencode.json` et `opencode.json.sxag-install.json` sont des artefacts d'installation locaux (n'étaient pas suivis avant la mission) ; ils n'ont pas été committés afin de ne pas casser le mécanisme de fusion `install_derived_config` (doublement de règles). Le rendu dérivé source de vérité (`opencode.json.derived`) est committé.

---

## 14. Checkpoints et préservation

Trois checkpoints écrits (projet dédié `sentinelx-restore-01`, car le projet `sentinelx` est bloqué par 4 checkpoints historiques invalides non modifiés) :
- `START` : `3d36d957-1114-4782-858f-e9e3225a17cf`
- `STEP` : `5cf719ee-c800-439c-bac7-c651b294f35f`
- `END` : `561f1100-e53f-4e33-befe-b6307249d711` (préservation `committed-and-pushed`, commit `3352a3e` poussé sur `origin/sxag-...`)

Le code est committé et poussé sur la branche dédiée.

---

## 15. Limites restantes à résoudre

1. **Rechargement OpenCode Desktop :** aucun binaire/service Desktop disponible dans cet environnement ; le rechargement "réel" du backend Desktop n'a pas pu être effectué. La preuve effective repose sur le backend CLI v2.4.5 (`opencode debug config` / `debug agents`) lisant le `opencode.json` installé.
2. **Shared Memory `sentinelx` :** 4 checkpoints historiques bloquent le module (preuves déplacées par le gel D3) ; non modifiés. Les checkpoints de cette mission utilisent un `project_id` dédié.
3. **`sudo` sous authentification :** si aucun mot de passe Linux ne peut être fourni, l'invocation de `sudo` échoue au niveau OS (limite externe, pas un refus OpenCode). Ceci est documenté, non considéré comme un blocage de permission.
4. **`opencode.json` installé en local :** reste un artefact non suivi par Git (cohérent avec l'état antérieur du dépôt).

---

## 16. Critères de verdict

**PASS WITH RESERVATIONS** — Les workflows techniques essentiels sont opérationnels après vérification sur le backend réel (CLI) : `sudo` autorisé (non bloqué par SXAG), commandes ordinaires sans approbation répétitive, spécialistes/sx-automation préservés en lecture seule, gouvernance intacte. Une limitation secondaire demeure : le rechargement du serveur OpenCode Desktop n'a pas pu être réalisé (environnement sans binaire Desktop) ; il est documenté ci-dessus et n'affecte pas la résolution effective des permissions prouvée par le CLI.

---

*Fin du rapport.*
