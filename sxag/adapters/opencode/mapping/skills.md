# Mapping skills Core -> OpenCode

Les trois skills Core restent des sources normatives dans `sxag/core/skills/`.
Leur texte est charge comme instruction par `{file:...}`.

| Identifiant Core | Source Core | Cle OpenCode | Mecanisme |
|---|---|---|---|
| `sx-skill-security-review` | `skills/security-review/SKILL.md` | `instructions[]` | `{file:sxag/core/skills/security-review/SKILL.md}` |
| `sx-skill-tdd-workflow` | `skills/tdd-workflow/SKILL.md` | `instructions[]` | `{file:sxag/core/skills/tdd-workflow/SKILL.md}` |
| `sx-skill-verification-loop` | `skills/verification-loop/SKILL.md` | `instructions[]` | `{file:sxag/core/skills/verification-loop/SKILL.md}` |

## Pourquoi ce mapping

La decouverte native de skills a ete testee sur OpenCode 2.4.5 et 2.5.1 :
un repertoire `.opencode/skills/<id>/SKILL.md` et la cle de configuration
`skills` n'ont pas produit d'entree observable via `/api/skill`. Le mecanisme
natif n'est donc pas revendique.

Le texte des skills est neanmoins expose, une seule fois, comme instruction.
Cette voie garantit que le contenu est charge sans dependre d'une decouverte
non demontree. Elle ne rend pas les skills invocables par l'outil `skill` :
cette capacite reste `UNSUPPORTED / NONE` dans le manifeste.

## Etat

`PARTIAL / FUNCTIONAL` pour le chargement du texte ; `UNSUPPORTED / NONE`
pour l'invocation native. Aucune duplication : chaque `SKILL.md` apparait une
seule fois dans `instructions[]`, et aucun repertoire `.opencode/skills/`
n'est cree.
