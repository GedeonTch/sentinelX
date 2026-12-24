# Mapping documents racine et rule -> OpenCode

Ces composants sont charges par le vecteur unique `opencode.json`, dans
`instructions[]`, par expansion `{file:...}`. Aucun corps n'est recopie.

| Identifiant Core | Classe | Source Core | Cle OpenCode |
|---|---|---|---|
| `sx-doc-compliance` | root-document | `SENTINELX-COMPLIANCE.md` | `instructions[]` |
| `sx-doc-license` | root-document | `LICENSE` | `instructions[]` |
| `sx-doc-notice` | root-document | `NOTICE.md` | `instructions[]` |
| `sx-doc-readme` | root-document | `README.md` | `instructions[]` |
| `sx-rule-python-sentinelx` | rule | `rules/python-sentinelx.md` | `instructions[]` |

## Task Router (hors 15 composants Core)

Le Task Router n'est pas un composant Core et n'entre ni dans `source_refs` ni
dans `exposed_components`. Sa source unique reste `sxag/AGENT-ROUTING.md` et il
est charge dans le meme unique vecteur `opencode.json` :

| Source unique | Nature | Cle OpenCode | Position |
|---|---|---|---|
| `sxag/AGENT-ROUTING.md` | politique de decision non normative | `instructions[]` via `{file:sxag/AGENT-ROUTING.md}` | apres `rendered/RELEASE.md`, avant les 8 references Core |

Le Router indique l'ordre de consultation, les declencheurs cumulatifs de
chargement explicite des trois Skills, les conditions de sollicitation des
quatre specialistes et le reuse des checkpoints Shared Memory existants. Il
n'ajoute ni moteur, ni etat, ni Skill supplementaire, ni composant Core. Son
contenu n'est pas recopie ; une seule entree `{file:sxag/AGENT-ROUTING.md}` le
charge.

## Regles de mapping

- OpenCode (versions observees enregistrees dans les preuves) n'expose pas de cle native `rules` dans le schema de
  configuration. Utiliser une cle inexistante serait un faux mecanisme.
- La rule est donc chargee comme document d'instruction, une seule fois.
  Sa portee SentinelX reste definie par son texte, pas par une cle OpenCode
  qui n'existe pas.
- `LICENSE`, `NOTICE.md` et `README.md` sont charges comme documents de
  contexte en lecture seule. Aucun de ces fichiers n'est modifie.
- L'ordre est stable : `RELEASE.md` d'abord, `sxag/AGENT-ROUTING.md` ensuite,
  puis les identifiants Core tries. `instructions[]` contient exactement 10
  entrees (1 release derivee + 1 Router + 8 references Core).
- Aucun fichier n'est copie dans `.opencode/` ; aucune seconde source
  d'instructions n'est creee.
- Le chargement reste en lecture seule ; les permissions globales d'edition
  workspace et la politique shell de l'agent principal (`shell * allow` puis
  garde-fous `ask`/`deny` last-match-wins) ne ajoutent aucune source normative
  et les outils de fichiers refusent toute ecriture externe au workspace.

## Etat

`PARTIAL / FUNCTIONAL` : les 10 textes resolus sont presents une fois dans la
configuration chargee sur le backend OpenCode Desktop, dont le Router exact une
seule fois. L'application de la rule par le modele et l'application autonome
du Router ne sont pas revendiquees ; la preuve d'usage explicite du Router est
dans `sxag/evidence/lot-5/opencode-desktop/task-router/`.
