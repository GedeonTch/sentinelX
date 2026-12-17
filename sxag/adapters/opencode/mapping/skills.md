# Mapping skills Core -> OpenCode

Les trois skills Core restent les sources normatives uniques dans
`sxag/core/skills/`. Aucune copie n'est creee dans `.opencode/skills/`.

Le rendu `opencode.json` declare la cle native `skills` avec le chemin relatif
au repertoire du projet :

```json
"skills": ["./sxag/core/skills"]
```

OpenCode Desktop 2.5.1 resout ce chemin depuis le repertoire de projet actif
et decouvre chaque `SKILL.md`. Le corps du skill est charge a la demande par
l'outil natif `skill` ou par une mention directe `@<id>` ; il n'est pas injecte
automatiquement dans le contexte et ne figure plus dans `instructions[]`.

| Identifiant Core | Source Core | ID natif decouvert | Cle OpenCode | Mecanisme |
|---|---|---|---|---|
| `sx-skill-security-review` | `skills/security-review/SKILL.md` | `security-review` | `skills[]` | decouverte native depuis `./sxag/core/skills` |
| `sx-skill-tdd-workflow` | `skills/tdd-workflow/SKILL.md` | `tdd-workflow` | `skills[]` | decouverte native depuis `./sxag/core/skills` |
| `sx-skill-verification-loop` | `skills/verification-loop/SKILL.md` | `verification-loop` | `skills[]` | decouverte native depuis `./sxag/core/skills` |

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
inchangees : refus `subagent`, `edit`, `shell`, `webfetch`, `websearch`,
`external_directory`, et lecture des fichiers `*.env` / `*.env.*`.

## Preuve et etat

La decouverte native, la lecture du corps exact du fichier Core et le
chargement explicite des trois skills sont verifies sur le backend du service
OpenCode Desktop 2.5.1 dans un projet isole. La preuve est conservee dans
`sxag/evidence/lot-5/desktop-2.5.1/native-skills/` et detaillee dans
`agent-exchange/SXAG-OPENCODE-NATIVE-SKILLS-IMPLEMENTATION.md`.

Etat : `PARTIAL / FUNCTIONAL` pour la decouverte et le chargement explicite
natifs ; l'auto-invocation et l'UI Electron ne sont pas revendiquees. Aucune
duplication : chaque `SKILL.md` est decouvert une seule fois par `skills[]`,
et aucun repertoire `.opencode/skills/` n'est cree.
