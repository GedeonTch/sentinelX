# Adapter OpenCode — SXAG Lot 5

Renderer declaratif minimal pour le runtime OpenCode Desktop
(`runtime_id = opencode-desktop`, contrat fonctionnel version-neutre). Il n'est **pas active**, ne declare aucune capacite `FULL` et ne modifie aucun composant de
`sxag/core/`. Les versions observees du service, de l'API et du CLI sont enregistrees dans chaque tuple de RunResult ; aucune egalite de version n'est presupposee.

## Contenu

```text
sxag/adapters/opencode/
  manifest.json                  manifeste declaratif et release immuable
  mapping/                       description du mapping des 15 composants
  rendered/                      artefacts derives non normatifs
  rollback/procedure.md          installation et retour arriere
  README.md                      ce document
```

## Vecteur unique de chargement

Le seul vecteur est un fichier `opencode.json` a la racine du projet. Il
utilise l'expansion `{file:...}` pour les documents, les templates, la rule et
le system prompt des agents. Les trois skills utilisent la cle native `skills`
avec le chemin relatif `./sxag/core/skills`, resolu depuis le repertoire de
projet actif par le backend OpenCode Desktop. Aucun fichier n'est copie dans
`.opencode/agents/`, `.opencode/skills/` ou un autre repertoire de chargement.
Aucune dependance aux OpenCode Automations n'est introduite.

Les 15 composants Core sont exposes :

- 4 agents via `agents.<id>.system` ;
- 4 documents racine, 1 rule et 3 templates via `instructions[]` ;
- 3 skills via `skills: ["./sxag/core/skills"]`, decouverts sous leurs IDs
  natifs `security-review`, `tdd-workflow` et `verification-loop`.

`instructions[]` contient exactement 10 entrees chargees une seule fois :
`rendered/RELEASE.md` (derive non normatif), `sxag/AGENT-ROUTING.md` (Task
Router, politique non normative) puis les 8 documents/rule/templates Core tries.
Le Router n'est pas un 16e composant Core : il reste hors de `source_refs`,
`exposed_components` et du manifeste Core.

Les skills ne figurent pas dans `instructions[]` : leur corps est charge a la
demande par l'outil natif `skill` ou une mention directe `@<id>`, sans
injection automatique. La permission `skill` est refusee par defaut puis
autorisee explicitement pour ces trois IDs seulement, y compris dans les
permissions des quatre agents.

## Task Router, Skills et specialistes

Le Task Router est la source unique de la politique de routage dans
`sxag/AGENT-ROUTING.md`. Son chargement dans `instructions[]` le rend lisible
par l'agent, mais il reste **non normatif** : il ne cree ni moteur
d'orchestration, ni etat, ni API, ni second format de memoire, et ne remplace
jamais `AGENTS.md`, `docs/MASTER-REFERENCE.md`,
`docs/IMPLEMENTATION-TRACKING.md` ni les decisions du proprietaire.

Relation avec les Skills et les specialistes :

- le chargement des Skills est explicite et selectif, pilote par les
  declencheurs cumulatifs du Router (§2) : documentation seule avec handoff =
  `verification-loop` seulement ; requete SQL avec code/tests =
  `tdd-workflow` + `security-review` ; permissions/authentification sur
  plusieurs modules = `security-review` et examen de `security-reviewer` ;
  nouvelle fonctionnalite Python = `tdd-workflow` puis `verification-loop` ;
  livraison d'implementation = `verification-loop` ;
- les quatre specialistes restent des agents `subagent` ; leur invocation est
  explicite et justifiee. Le Router distingue `RECOMMENDED`, `SOLICITED`,
  `UNAVAILABLE` et `NOT SOLICITED` ; le chargement d'un Skill ne vaut jamais
  sollicitation d'un specialiste ;
- les permissions globales appliquent `{"action": "subagent", "resource": "*",
  "effect": "deny"}` puis autorisent explicitement les quatre seuls IDs
  `build-error-resolver`, `code-reviewer`, `python-reviewer` et
  `security-reviewer` ;
- les quatre agents conservent leur propre refus `subagent *` : aucune
  delegation recursive n'est autorisee ;
- l'edition est autorisee dans le workspace du projet uniquement
  (`edit * allow`, `external_directory * deny` et lecture `.env` refusee) ;
- le shell de l'agent principal est autorise (`shell * allow`) avec des
  garde-fous evalues en last-match-wins : `ask` pour `rm` recursif/force,
  `git reset --hard`, `git clean` destructif, `git push` force, redirections
  hors workspace et scanners reseau (`nmap`, `masscan`, `nc`, `zmap`), puis
  `deny` pour `sudo` (y compris via wrappers, `env`, assignations et `sh -c`) ;
  les commandes ordinaires (git, pytest, Python, scripts) sont autorisees ;
- `webfetch`, `websearch`, `external_directory` et `.env` restent refuses ;
- chaque agent specialiste redefinit explicitement les refus `edit`, `shell`,
  `webfetch`, `websearch`, `external_directory`, `subagent *` et `.env`, avec
  un `shell * deny` final qui neutralise la politique shell globale : une
  session enfant de specialiste reste en lecture seule.

### Checkpoints Shared Memory en session

Le point d'entree `sxag/memory/checkpoint_cli.py` reutilise exclusivement
`sxag/memory/checkpoint.py` et le stockage existant
`sxag/memory/handoffs/<project_id>/`. La requete est confinee au chemin fixe
`.sxag/checkpoint-request.json` du workspace. Les commandes de checkpoint
restent utilisables avec le shell de l'agent principal (sans allowlist
separee) :

```text
python3 -m sxag.memory.checkpoint_cli write .sxag/checkpoint-request.json
python3 -m sxag.memory.checkpoint_cli verify .sxag/checkpoint-request.json
```

## Preuves reelles

La preuve fonctionnelle historique de decouverte et de chargement explicite
des Skills natifs est conservee intacte dans
`sxag/evidence/lot-5/desktop-2.5.1/native-skills/` (elle reste liee a son
`adapter_release_id` historique) et decrite dans
`agent-exchange/SXAG-OPENCODE-NATIVE-SKILLS-IMPLEMENTATION.md`.

Les preuves du Task Router et des specialistes sont conservees dans
`sxag/evidence/lot-5/opencode-desktop/task-router/` (et les preuves historiques
`sxag/evidence/lot-5/desktop-2.5.1/task-router/` restent intactes) : sessions
reelles du backend OpenCode Desktop, chargement du Router et des Skills,
scenarios selectifs, invocation explicite des quatre specialistes, refus d'un
agent non autorise (`general`), absence de delegation recursive, lecture
externe refusee et demonstrations R1 documentaire, R2 SQL/permissions, R3 echec
reproductible `pytest`/import. Aucun fichier Core n'est modifie par ces runs.

La mise en service operationnelle `SXAG-OPENCODE-OPERATIONAL-01` (fusion
gardee dans une configuration projet existante, permissions edit workspace et
politique shell allow/ask/deny, point d'entree checkpoints Shared Memory en
session et essai reel sur le backend OpenCode Desktop) est consignee dans
`agent-exchange/sxag-operational-setup/SXAG-OPERATIONAL-SETUP-REPORT.md`.
Les preuves historiques restent byte-identiques et liees a leurs
`adapter_release_id` d'epoque ; le manifeste courant porte un identifiant
recalcule.

## Identifiants de release

Le manifeste porte :

- `core_release_id` de la release Core 0.1.0 ;
- `adapter_release_id` calcule selon
  `adapter:<runtime_id>:<adapter_version>:<sha256>`.

Le `sha256` couvre la forme canonique du manifeste sans son propre champ
`adapter_release_id`, plus chaque artefact statique (README, mapping,
procedure de rollback). Les artefacts `rendered/` contiennent l'identifiant et
sont exclus du digest pour eviter une circularite ; ils sont verifies par
`render --check`.

## Outil

```bash
python3 -m sxag.tools.opencode_adapter validate
python3 -m sxag.tools.opencode_adapter release-id
python3 -m sxag.tools.opencode_adapter render --check
python3 -m sxag.tools.opencode_adapter gate --registry-root <runtime>
python3 -m sxag.tools.opencode_adapter install \
  --target <chemin absolu> --registry-root <runtime> --sandbox
python3 -m sxag.tools.opencode_adapter install \
  --target <projet>/opencode.json --registry-root <runtime> \
  --install-authorization-ref <reference explicite distincte de l'activation>
python3 -m sxag.tools.opencode_adapter rollback --state <cible>.sxag-install.json
```

`--sandbox` reste le chemin de test hermetique qui remplace la cible par le
rendu derive. L'installation dans un projet reel hors `--sandbox` exige
`--install-authorization-ref` non vide, distinct de l'activation
(`activation_authorization_ref` reste `null`) : elle fusionne de maniere
deterministe le rendu dans `opencode.json` en preservant `$schema`,
`automations`, `agents.sx-automation`, les autres cles/agents et les regles
etrangeres, sauvegarde l'octet original et enregistre le mode et la reference
d'installation dans `<cible>.sxag-install.json`. Le rollback restaure l'octet
original exact et supprime son etat.

## Limites

- Aucune activation : `activation_authorization_ref` reste `null`.
- Le tuple observe est le backend du service OpenCode Desktop actif
  (`service.json` local, URL loopback, PID) ; les versions observees du
  service, de l'API et du CLI ainsi que l'empreinte SHA-256 du CLI sont
  enregistrees dans chaque tuple de RunResult. Le shell Electron n'est pas
  scripte (`electron_ui_automated: false`) ; aucune inference d'interface
  n'est revendiquee et aucune egalite de version n'est affirmee.
- Le Task Router est une politique non normative : aucun moteur
  d'orchestration, aucune auto-invocation et aucune application automatique
  hors session d'agent ne sont revendiques.
- Les specialistes sont invoques explicitement par l'outil `subagent` dans une
  session principale ; les agents conservent `subagent deny *` et aucune
  delegation recursive n'est permise. Leurs permissions d'agent refusent
  explicitement `edit`, `shell`, `webfetch`, `websearch`,
  `external_directory` et `.env` : ils restent en lecture seule.
- L'edition est autorisee dans le workspace du projet uniquement et le shell
  de l'agent principal est autorise (`shell * allow`) avec des garde-fous
  `ask` (rm recursif/force, git reset --hard, git clean destructif, git push
  force, redirections hors workspace, scanners reseau) et `deny` sudo en
  last-match-wins. Ces garde-fous portent sur les motifs de commande et de
  redirection analyses par le scanner OpenCode et ne remplacent pas une
  isolation systeme ; toute ecriture externe via les outils de fichiers et
  tout acces `.env` restent refuses.
- Les trois skills sont decouverts et charges explicitement sur le backend
  OpenCode Desktop ; l'auto-invocation n'est pas activee et l'UI Electron
  n'est pas testee.
- L'identite de modele n'est pas attestee cryptographiquement
  (`NOT ESTABLISHED`).
- C06 reste `BLOCKED` dans le RunResult immuable ; un bundle C06 PASS externe
  verifie par la gate Lot 6 est exige, et l'installation systeme privilegiee
  exige une autorisation proprietaire distincte de l'installation de l'adapter
  dans un projet.
- Le RunResult immuable conserve `reviewer_ref = NOT VERIFIED` et C11
  `BLOCKED` ; la revue independante est une attestation externe verifiee par la
  gate Lot 6. Le manifeste reste `PENDING`.
