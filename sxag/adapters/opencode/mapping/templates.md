# Mapping templates Core -> OpenCode

Les trois templates sont charges comme documents d'instruction, par le meme
vecteur unique `opencode.json`.

| Identifiant Core | Source Core | Cle OpenCode |
|---|---|---|
| `sx-template-lot-plan` | `templates/LOT-PLAN-TEMPLATE.md` | `instructions[]` |
| `sx-template-review-report` | `templates/REVIEW-REPORT-TEMPLATE.md` | `instructions[]` |
| `sx-template-verification-report` | `templates/VERIFICATION-REPORT-TEMPLATE.md` | `instructions[]` |

## Regles de mapping

- Un template est un document de reference, pas un agent ni un skill.
- Le charger dans `instructions[]` preserve son texte integral et evite une
  troncature silencieuse.
- Aucun template n'est copie hors de `sxag/core/templates/`.
- Les categories et exigences de preuve restent celles du fichier Core ; le
  rendu ne les reecrit pas.
- Dans `instructions[]`, les templates suivent `RELEASE.md`, le Task Router
  non normatif (`sxag/AGENT-ROUTING.md`) et les documents/rule Core, dans
  l'ordre trie des identifiants.
- Le chargement des documents reste en lecture seule ; les permissions
  globales d'edition workspace et la politique shell de l'agent principal ne
  modifient ni le contenu ni le role normatif de ces sources.

## Etat

`PARTIAL / FUNCTIONAL` pour le chargement des trois textes (inclus dans les 10
entrees chargees sur le backend OpenCode Desktop). Leur utilisation effective
par un agent n'est pas testee.
