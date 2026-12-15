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

## Regles de mapping

- OpenCode 2.4.5/2.5.1 n'expose pas de cle native `rules` dans le schema de
  configuration. Utiliser une cle inexistante serait un faux mecanisme.
- La rule est donc chargee comme document d'instruction, une seule fois.
  Sa portee SentinelX reste definie par son texte, pas par une cle OpenCode
  qui n'existe pas.
- `LICENSE`, `NOTICE.md` et `README.md` sont charges comme documents de
  contexte en lecture seule. Aucun de ces fichiers n'est modifie.
- L'ordre est stable : `RELEASE.md` d'abord, puis les identifiants Core tries.
- Aucun fichier n'est copie dans `.opencode/` ; aucune seconde source
  d'instructions n'est creee.

## Etat

`PARTIAL / FUNCTIONAL` : les cinq textes resolus sont presents une fois dans
la configuration resolue. L'application de la rule par le modele n'est pas
testee ; elle reste `NOT TESTED`.
