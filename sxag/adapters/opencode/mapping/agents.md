# Mapping agents Core -> OpenCode

Ce document decrit le mapping, il ne recopie aucun corps normatif. Les corps
restent dans `sxag/core/agents/` et sont charges par reference `{file:...}`.

| Identifiant Core | Source Core | Cle OpenCode | Mode | Chargement |
|---|---|---|---|---|
| `sx-agent-build-error-resolver` | `agents/build-error-resolver.md` | `agents.build-error-resolver` | `subagent` | `agents.<id>.system = {file:sxag/core/agents/build-error-resolver.md}` |
| `sx-agent-code-reviewer` | `agents/code-reviewer.md` | `agents.code-reviewer` | `subagent` | `agents.<id>.system = {file:sxag/core/agents/code-reviewer.md}` |
| `sx-agent-python-reviewer` | `agents/python-reviewer.md` | `agents.python-reviewer` | `subagent` | `agents.<id>.system = {file:sxag/core/agents/python-reviewer.md}` |
| `sx-agent-security-reviewer` | `agents/security-reviewer.md` | `agents.security-reviewer` | `subagent` | `agents.<id>.system = {file:sxag/core/agents/security-reviewer.md}` |

## Regles de mapping

- Chaque agent est declare une seule fois, dans le vecteur unique
  `opencode.json`.
- `mode: subagent` interdit une selection implicite comme agent principal :
  l'invocation est explicite.
- Aucun fichier n'est copie dans `.opencode/agents/`. Ce repertoire est absent
  du projet de test ; le rendre present creerait un second mecanisme de
  chargement.
- Les permissions d'agent refusent `subagent` et limitent l'outil `skill` aux
  seuls identifiants `security-review`, `tdd-workflow` et `verification-loop`
  (refus generique `skill *`, puis trois `allow` explicites). Les restrictions
  globales `edit`, `shell`, `webfetch`, `websearch`, `external_directory` et
  fichiers `.env` restent en place. Cette declaration est resolue et inspectee
  sur le backend ; l'invocation d'un agent n'est pas revendiquee comme preuve
  d'enforcement de toutes ses actions.
- Le texte du system prompt est resolu par OpenCode au chargement. La preuve
  fonctionnelle compare le texte resolu au fichier Core, sans transformation.

## Etat

`PARTIAL / FUNCTIONAL` pour le chargement des quatre agents : presence,
mode, description et texte resolu verifies sur le backend Desktop 2.5.1. Aucune
invocation d'agent n'est executee ; l'enforcement des permissions reste
`NOT TESTED`.
