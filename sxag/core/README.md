# ECC-SentinelX

Boîte à outils indépendante, adaptée à SentinelX, construite à partir de composants
sélectionnés d'Everything Claude Code (ECC) lors de la Phase 1.

**Statut : Phase 2 — lots L0 à L6 livrés, en attente de contre-revue indépendante et de la
décision du propriétaire. Aucun composant n'est déclaré accepté par l'agent.**

## Objet

Fournir des procédures de vérification et de revue réutilisables, alignées sur les règles
non négociables et la procédure de validation de SentinelX, sans jamais installer ni
exécuter le runtime d'ECC et sans introduire d'automatisme décisionnel.

## Ce que ce répertoire n'est pas

- Ce n'est pas une installation d'ECC : aucun agent, hook, plugin, MCP, script
  d'installation ou commande `/` d'ECC n'est repris.
- Ce n'est pas un sous-projet de SentinelX : il vit hors du dépôt principal
  (`~/sandbox/ECC-SentinelX`), qui n'est ni modifié ni versionné par ce répertoire.
- Ce n'est pas un exécutant : aucun fichier ici ne lance de commande, ne planifie de
  tâche, ne contacte le réseau, n'écrit dans le dépôt SentinelX et ne prend de décision.
  Les procédures décrivent des commandes que **l'agent ou l'humain autorisé** exécute.
- Ce n'est pas une source d'autorité produit : l'autorité reste
  `docs/MASTER-REFERENCE.md` dans SentinelX.

## Structure

```
ECC-SentinelX/
├── LICENSE                          Licence MIT d'origine, inchangée
├── NOTICE.md                        Provenance, commit épinglé, détail des modifications
├── README.md                        Ce fichier
├── SENTINELX-COMPLIANCE.md          Règles de conformité avec la gouvernance SentinelX
├── ECC-INDEPENDENT-COUNTER-REVIEW-COPILOT.md   Contre-revue indépendante (2026-12-05)
├── agents/
│   ├── code-reviewer.md             Revue de code (L2)
│   ├── python-reviewer.md           Revue Python (L3)
│   ├── security-reviewer.md         Revue de sécurité (L4)
│   └── build-error-resolver.md      Diagnostic d'erreurs Python (L5)
├── rules/
│   └── python-sentinelx.md          Règles Python propres à SentinelX (L3)
├── skills/
│   ├── verification-loop/
│   │   └── SKILL.md                 Boucle de vérification (L1)
│   ├── security-review/
│   │   └── SKILL.md                 Checklist de sécurité (L4)
│   └── tdd-workflow/
│       └── SKILL.md                 Cycle TDD adapté (L5)
├── templates/
│   ├── VERIFICATION-REPORT-TEMPLATE.md   Rapport de vérification (L1)
│   ├── REVIEW-REPORT-TEMPLATE.md         Rapport de revue de code (L2)
│   └── LOT-PLAN-TEMPLATE.md              Plan de lot, planner+architect (L6)
├── docs/
│   └── (réservé : traces de revue, décisions ultérieures)
└── reports/
    ├── ECC-PHASE-2-FOUNDATION-REPORT.md
    ├── OPENCODE-PROVIDER-MODEL-ASSESSMENT.md
    ├── ECC-SENTINELX-FINAL-REPORT.md
    ├── ECC-PHASE-3-INTERNAL-COUNTER-REVIEW.md
    ├── ECC-PHASE-4-TARGETED-FIXES.md
    └── ECC-PHASE-4-F2-LAB-CLARIFICATION.md
```

**Inventaire de référence :** **22 fichiers** mesurés sur disque le 7 décembre 2026. Le détail
(catégories, lignes, octets, SHA-256) est l'addendum R-8 de
`reports/ECC-PHASE-4-F2-LAB-CLARIFICATION.md`. Les inventaires antérieurs (18, 19, 20, 21
fichiers) sont des instantanés datés, exacts à leur date et conservés comme tels.

## Composants

| Composant | Origine | Statut |
|---|---|---|
| `skills/verification-loop/SKILL.md` | `skills/verification-loop/SKILL.md` d'ECC, adapté | Adapté (L1) |
| `templates/VERIFICATION-REPORT-TEMPLATE.md` | Créé pour SentinelX | Nouveau (L1) |
| `agents/code-reviewer.md` | `agents/code-reviewer.md` d'ECC, adapté | Adapté (L2) |
| `templates/REVIEW-REPORT-TEMPLATE.md` | Créé pour SentinelX | Nouveau (L2) |
| `agents/python-reviewer.md` | `agents/python-reviewer.md` d'ECC, réécrit | Adapté (L3) |
| `rules/python-sentinelx.md` | `rules/python/{coding-style,patterns,security,testing}.md` d'ECC, remplacé | Adapté (L3) |
| `agents/security-reviewer.md` | `agents/security-reviewer.md` d'ECC, réécrit | Adapté (L4) |
| `skills/security-review/SKILL.md` | `skills/security-review/SKILL.md` d'ECC, réécrit | Adapté (L4) |
| `skills/tdd-workflow/SKILL.md` | `skills/tdd-workflow/SKILL.md` + `agents/tdd-guide.md` d'ECC | Adapté (L5) |
| `agents/build-error-resolver.md` | `agents/build-error-resolver.md` d'ECC, réécrit | Adapté (L5) |
| `templates/LOT-PLAN-TEMPLATE.md` | `agents/planner.md` + `agents/architect.md` d'ECC, fusionnés | Adapté (L6) |
| `SENTINELX-COMPLIANCE.md` | Créé pour SentinelX | Nouveau (L0) |

Sélection issue de la Phase 1, désormais réalisée : `code-reviewer` conservé dans son cœur
(verdicts et références adaptés), `verification-loop`, `python-reviewer`,
`security-reviewer`, `security-review`, `tdd-workflow` et `build-error-resolver` réécrits
pour SentinelX, `planner` et `architect` fusionnés en une seule trame de plan de lot.
`doc-updater` et AgentShield sont restés écartés en Phase 1 et ne sont pas repris ici.

### État des lots

| Lot | Contenu | État |
|---|---|---|
| L0 | Licence, provenance, conformité, README | Livré |
| L1 | `verification-loop` + modèle de rapport | Livré |
| L2 | `code-reviewer` + modèle de rapport de revue | Livré |
| L3 | `python-reviewer` + règles Python SentinelX | Livré |
| L4 | `security-reviewer` + checklist de sécurité | Livré |
| L5 | `tdd-workflow` + `build-error-resolver` | Livré |
| L6 | Trame de plan de lot (planner + architect) | Livré |

« Livré » signifie produit et documenté, **pas accepté** : la contre-revue indépendante et la
décision du propriétaire restent à faire.

## Comment utiliser les composants

Tout est **déclenché**, jamais planifié. Rien ici ne s'exécute seul : aucun hook, aucun
minuteur, aucune boucle, aucune correction automatique, aucune auto-invocation.

| Besoin | Composant | Sortie |
|---|---|---|
| Vérifier un lot avant revue | `skills/verification-loop/SKILL.md` | `templates/VERIFICATION-REPORT-TEMPLATE.md` |
| Relire un diff (qualité, contrats) | `agents/code-reviewer.md` | `templates/REVIEW-REPORT-TEMPLATE.md` |
| Relire du Python (typage, invariants) | `agents/python-reviewer.md` + `rules/python-sentinelx.md` | `templates/REVIEW-REPORT-TEMPLATE.md` |
| Relire un diff sensible (réseau, coffre, XML) | `agents/security-reviewer.md` + `skills/security-review/SKILL.md` | `templates/REVIEW-REPORT-TEMPLATE.md` |
| Écrire du code testé | `skills/tdd-workflow/SKILL.md` | Preuve RED/GREEN + rapport de vérification |
| Débloquer une erreur d'import ou de collecte | `agents/build-error-resolver.md` | Diagnostic + correctif minimal proposé |
| Préparer un lot | `templates/LOT-PLAN-TEMPLATE.md` | Plan soumis au propriétaire |

Ordre habituel : plan (L6) → implémentation TDD (L5) → vérification (L1) → revue de code
(L2/L3) → revue de sécurité si la surface est sensible (L4) → décision du propriétaire.

Un rapport de revue porte un **verdict technique** (`CONFORME` / `CONFORME AVEC RÉSERVES` /
`NON CONFORME`). Il ne vaut ni acceptation, ni clôture, ni priorisation.

## Règles d'usage

1. Lecture seule sur le dépôt SentinelX : les commandes de la boucle n'écrivent pas
   (pas de `compileall`, pas de formateur, pas de lint `--fix`). Seul `.pytest_cache/`, déjà
   dans `.gitignore`, peut apparaître après une exécution de tests.
2. Aucune installation : pas de `pip install`, `npm install`, `npx`, `uv`, `apt`.
   Un outil absent est déclaré **NOT PERFORMED**, jamais remplacé par une installation.
3. Aucune action Git mutante : `git diff`, `git status`, `git rev-parse` uniquement.
4. Aucune action réseau, aucun `sudo`, aucune modification de configuration.
5. Un constat n'est jamais corrigé sans décision : la boucle rapporte, le propriétaire
   décide.
6. Tests exécutés selon `docs/MASTER-REFERENCE.md` §11 : `HOME` isolé, `umask 022`.

## Maintenance

- Ne jamais modifier `LICENSE`.
- Toute modification d'un fichier dérivé doit être reportée dans `NOTICE.md`
  (tableau des composants) et, si la sémantique change, dans `SENTINELX-COMPLIANCE.md`.
- Toute mise à jour d'ECC doit être revalidée sur un commit épinglé avant reprise d'un
  composant ; le commit actuel reste la référence tant qu'une nouvelle revue n'a pas eu lieu.
