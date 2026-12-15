# Adapter OpenCode — SXAG Lot 5

Renderer declaratif minimal pour le runtime OpenCode 2.4.5. Il n'est **pas
active**, ne declare aucune capacite `FULL` et ne modifie aucun composant de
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
utilise l'expansion `{file:...}` pour les documents et pour le system prompt
des agents. Aucun fichier n'est copie dans `.opencode/agents/`,
`.opencode/skills/` ou un autre repertoire de chargement. Aucune dependance
aux OpenCode Automations n'est introduite.

Les 15 composants Core sont exposes :

- 4 agents via `agents.<id>.system` ;
- 4 documents racine, 1 rule, 3 templates et 3 skills via `instructions[]`.

Les skills sont charges comme textes. Leur decouverte/invocation native n'est
pas demontree et reste `UNSUPPORTED` dans le manifeste.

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
- Le shell Desktop 2.4.5 n'est plus installe sur l'hote ; le binaire CLI
  2.4.5 testé est byte-identique au CLI embarque Desktop 2.4.5 (SHA-256
  `2447043d446e3de367d76f2b9b46983d317c53ec058e020178b13ec096c02181`).
  L'integration Desktop elle-meme reste `NOT VERIFIED`.
- L'enforcement des permissions n'est pas execute ; seules les regles
  resolues sont inspectees.
- Aucune revue independante ; le manifeste reste `PENDING`.
