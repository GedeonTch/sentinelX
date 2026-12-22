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
  l'invocation est explicite et justifiee selon `sxag/AGENT-ROUTING.md`.
- Aucun fichier n'est copie dans `.opencode/agents/`. Ce repertoire est absent
  du projet de test ; le rendre present creerait un second mecanisme de
  chargement.
- Les permissions globales appliquent le refus `subagent *` puis autorisent
  explicitement les quatre seuls IDs `build-error-resolver`, `code-reviewer`,
  `python-reviewer` et `security-reviewer`. Le droit `subagent` n'est donc pas
  ouvert par defaut ; un agent non liste comme `general` reste refuse.
- Chaque agent conserve individuellement son refus
  `{"action": "subagent", "resource": "*", "effect": "deny"}` et aucune
  autorisation `subagent` : un specialiste ne peut pas deleguer recursivement.
- Les permissions d'agent limitent l'outil `skill` aux seuls identifiants
  `security-review`, `tdd-workflow` et `verification-loop` (refus generique
  `skill *`, puis trois `allow` explicites). Chaque agent redefinit aussi
  explicitement en fin de liste les refus `edit`, `shell`, `webfetch`,
  `websearch`, `external_directory`, `subagent *` et lecture `.env` : les
  allowlists globales d'edition workspace et de shell SXAG restent sans effet
  dans une session enfant de specialiste, qui demeure en lecture seule.
- Le texte du system prompt est resolu par OpenCode au chargement. La preuve
  fonctionnelle compare le texte resolu au fichier Core, sans transformation.

## Etat

`PARTIAL / FUNCTIONAL` pour le chargement et l'invocation explicite des quatre
agents : presence, mode, description et texte resolu verifies sur le backend
backend OpenCode Desktop ; les quatre specialistes ont ete invoques explicitement dans des
sessions isolees par l'outil `subagent`, avec creation de session enfant,
identifiant d'agent exact, resultat retourne au parent, lecture seule
verifiee, lecture externe refusee et absence de delegation recursive. Le refus
d'un agent non autorise (`general`) est verifie. Preuve :
`sxag/evidence/lot-5/opencode-desktop/task-router/`. L'UI Electron et une
orchestration automatique ne sont pas revendiquees.
