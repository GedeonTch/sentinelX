# Mapping skills Core -> OpenCode

Les trois skills Core restent les sources normatives uniques dans
`sxag/core/skills/`. Aucune copie n'est creee dans `.opencode/skills/`.

Le rendu `opencode.json` declare la cle native `skills` avec le chemin relatif
au repertoire du projet :

```json
"skills": ["./sxag/core/skills"]
```

backend OpenCode Desktop resout ce chemin depuis le repertoire de projet actif
et decouvre chaque `SKILL.md`. Le corps du skill est charge a la demande par
l'outil natif `skill` ou par une mention directe `@<id>` ; il n'est pas injecte
automatiquement dans le contexte et ne figure pas dans `instructions[]`.

| Identifiant Core | Source Core | ID natif decouvert | Cle OpenCode | Mecanisme |
|---|---|---|---|---|
| `sx-skill-security-review` | `skills/security-review/SKILL.md` | `security-review` | `skills[]` | decouverte native depuis `./sxag/core/skills` |
| `sx-skill-tdd-workflow` | `skills/tdd-workflow/SKILL.md` | `tdd-workflow` | `skills[]` | decouverte native depuis `./sxag/core/skills` |
| `sx-skill-verification-loop` | `skills/verification-loop/SKILL.md` | `verification-loop` | `skills[]` | decouverte native depuis `./sxag/core/skills` |

## Declencheurs et chargement selectif

La politique de chargement est `sxag/AGENT-ROUTING.md` (Task Router non
normatif, charge dans `instructions[]` par le meme vecteur unique). Le
chargement reste explicite, selectif et cumulatif :

- documentation seule avec handoff : ni `tdd-workflow` ni `security-review` ;
  `verification-loop` avant le handoff ;
- requete SQL avec code/tests : `tdd-workflow` et `security-review` ;
- permissions/authentification sur plusieurs modules : `security-review` et
  examen de `security-reviewer` ;
- nouvelle fonctionnalite Python : `tdd-workflow` avant implementation puis
  `verification-loop` avant cloture ;
- livraison d'implementation : `verification-loop` avant livraison/handoff.

Le chargement d'un Skill n'autorise aucune action supplementaire et ne vaut
pas sollicitation d'un specialiste. Aucune auto-invocation n'est revendiquee.

## Permissions de l'outil `skill`

La permission globale et les permissions des quatre agents appliquent la meme
liste ordonnee, du refus vers les seules autorisations attendues :

```json
[
  {"action": "skill", "resource": "*", "effect": "deny"},
  {"action": "skill", "resource": "security-review", "effect": "allow"},
  {"action": "skill", "resource": "tdd-workflow", "effect": "allow"},
  {"action": "skill", "resource": "verification-loop", "effect": "allow"}
]
```

OpenCode evalue les regles dans l'ordre, la derniere correspondance gagnant :
tout autre ID de skill reste refuse. Les autres restrictions demeurent
inchangees : les permissions globales autorisent l'edition dans le workspace
et le shell de l'agent principal (`shell * allow`, garde-fous `ask` pour les
operations sensibles et `deny` sudo en last-match-wins) tout en refusant
`external_directory`, `webfetch`, `websearch` et la lecture des fichiers
`*.env` / `*.env.*` ; chaque agent redefinit explicitement ces refus dans ses
propres permissions, avec un `shell * deny` final, pour rester en lecture
seule.

## Preuves et etat

La decouverte native, la lecture du corps exact du fichier Core et le
chargement explicite des trois skills sont verifies sur le backend du service
OpenCode Desktop dans un projet isole par la preuve historique conservee
intacte dans `sxag/evidence/lot-5/desktop-2.5.1/native-skills/` (liee a son
`adapter_release_id` historique) et, pour le contrat version-neutre, par les
nouvelles preuves sous `sxag/evidence/lot-5/opencode-desktop/native-skills/`,
detaillees dans
`agent-exchange/SXAG-OPENCODE-NATIVE-SKILLS-IMPLEMENTATION.md`.

Les cinq scenarios de declenchement selectif et les demonstrations R1/R2 sont
prouves par des sessions reelles du meme backend dans
`sxag/evidence/lot-5/opencode-desktop/task-router/` : lecture prealable du Router,
appels natifs `skill` exacts et absences de chargement des Skills non
declenches.

Etat : `PARTIAL / FUNCTIONAL` pour la decouverte, le chargement explicite et
la selection par declencheurs ; l'auto-invocation et l'UI Electron ne sont pas
revendiquees. Aucune duplication : chaque `SKILL.md` est decouvert une seule
fois par `skills[]`, et aucun repertoire `.opencode/skills/` n'est cree.
