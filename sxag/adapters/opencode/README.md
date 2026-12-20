# Adapter OpenCode — SXAG Lot 5

Renderer declaratif minimal pour le runtime OpenCode Desktop 2.5.1
(`runtime_id = opencode-desktop-2.5.1`). Il n'est **pas active**, ne declare aucune capacite `FULL` et ne modifie aucun composant de
`sxag/core/`.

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
projet actif par OpenCode Desktop 2.5.1. Aucun fichier n'est copie dans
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
- les restrictions `edit`, `shell`, `webfetch`, `websearch`,
  `external_directory` et lecture `.env` restent fermees. Une session enfant de
  specialiste est en lecture seule.

## Preuves reelles

La preuve fonctionnelle historique de decouverte et de chargement explicite
des Skills natifs est conservee intacte dans
`sxag/evidence/lot-5/desktop-2.5.1/native-skills/` (elle reste liee a son
`adapter_release_id` historique) et decrite dans
`agent-exchange/SXAG-OPENCODE-NATIVE-SKILLS-IMPLEMENTATION.md`.

La preuve operationnelle du Task Router et des specialistes est conservee dans
`sxag/evidence/lot-5/desktop-2.5.1/task-router/` : sessions reelles du backend
Desktop 2.5.1, chargement du Router et des Skills, scenarios selectifs,
invocation explicite des quatre specialistes, refus d'un agent non autorise
(`general`), absence de delegation recursive, lecture externe refusee et
demonstrations R1 documentaire, R2 SQL/permissions, R3 echec reproductible
`pytest`/import. Aucun fichier Core n'est modifie par ces runs.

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
python3 -m sxag.tools.opencode_adapter rollback --state <cible>.sxag-install.json
```

`install` exige `--sandbox` : aucune installation hors test n'est autorisee au
Lot 5. Le rollback restaure l'octet original et supprime son etat.

## Limites

- Aucune activation : `activation_authorization_ref` reste `null`.
- Le tuple observe est le backend du service Desktop 2.5.1 installe
  (`service.json` 2.5.1, `http://127.0.0.1:49374`, CLI Desktop SHA-256
  `68a16c6e3c1ee6d1872bfdc8d5f42aeedfed863cfff3fc4a69e895678d9e025b`).
  Le shell Electron n'est pas scripte (`electron_ui_automated: false`) ;
  aucune inference d'interface n'est revendiquee.
- Le Task Router est une politique non normative : aucun moteur
  d'orchestration, aucune auto-invocation et aucune application automatique
  hors session d'agent ne sont revendiques.
- Les specialistes sont invoques explicitement par l'outil `subagent` dans une
  session principale ; les agents conservent `subagent deny *` et aucune
  delegation recursive n'est permise.
- L'ecriture est refusee en tout point (`deny edit` global), y compris dans le
  projet : la frontiere est *fail-closed* et ne repose sur aucune exception.
- Les trois skills sont decouverts et charges explicitement sur le backend
  Desktop 2.5.1 ; l'auto-invocation n'est pas activee et l'UI Electron n'est
  pas testee.
- L'identite de modele n'est pas attestee cryptographiquement
  (`NOT ESTABLISHED`).
- C06 reste `BLOCKED` ; l'installation privilegiee exige une autorisation
  proprietaire.
- Aucune revue independante ; le manifeste reste `PENDING`.
