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

## Etat

`PARTIAL / FUNCTIONAL` pour le chargement des trois textes. Leur utilisation
effective par un agent n'est pas testee.
