# NOTICE — Provenance et attribution

Ce répertoire contient des composants **dérivés** d'Everything Claude Code (ECC),
adaptés pour SentinelX. Il ne s'agit pas d'une copie de travail du dépôt amont :
ECC n'est ni installé, ni exécuté, ni modifié ici.

## Œuvre d'origine

| Élément | Valeur |
|---|---|
| Projet | Everything Claude Code (ECC) |
| Dépôt | https://github.com/affaan-m/ECC |
| Version au moment de l'audit | 2.2.3 (fichier `VERSION`) |
| Commit épinglé | `4adeee6732a12d1540f49a4d50a38ce8c97f9a53` |
| Date du commit | 2026-11-19 20:13:45 -0500 |
| Sujet du commit | `Merge pull request #4052 from affaan-m/repair/combined-postmerge-20261119` |
| Branche | `main` |
| Licence | MIT — Copyright (c) 2026 Affaan Mustafa |
| Copie locale de référence | `~/sandbox/ECC-upstream` (clone `--depth 1`, arbre propre, jamais modifié) |

Le texte intégral de la licence est conservé à la racine de ce répertoire dans `LICENSE`
(sha256 `326146379f01bb137c0a5d3c54770c1aa31076705c8b88a7f6b26a460f6221b2`,
identique à celui du clone amont).

## Composants dérivés présents ici

| Fichier local | Source amont (commit épinglé) | Nature de la modification |
|---|---|---|
| `skills/verification-loop/SKILL.md` | `skills/verification-loop/SKILL.md` | Adaptation complète : cible Python/SentinelX, suppression des automatismes, ajout du mode lecture seule, des interdictions, de la procédure de test isolée (§11 de `docs/MASTER-REFERENCE.md`) et du vocabulaire PASS / FAIL / NOT PERFORMED. Les écarts sont listés dans le fichier lui-même. |
| `templates/VERIFICATION-REPORT-TEMPLATE.md` | Aucun équivalent amont | Création propre à SentinelX ; le format de sortie de l'original a servi de point de départ conceptuel. |
| `agents/code-reviewer.md` | `agents/code-reviewer.md` | Adaptation ciblée (L2) : verdicts SentinelX `CONFORME` / `CONFORME AVEC RÉSERVES` / `NON CONFORME`, suppression de `MUST BE USED` et de `model:`, références `AGENTS.md`/`MASTER-REFERENCE.md` au lieu de `CLAUDE.md`, checklist réorientée Python et invariants §4, précédée du préambule de conformité. |
| `templates/REVIEW-REPORT-TEMPLATE.md` | Aucun équivalent amont | Création propre à SentinelX (L2) ; le format de synthèse de l'original a servi de point de départ. |
| `agents/python-reviewer.md` | `agents/python-reviewer.md` | Réécriture (L3) : périmètre SentinelX, 8 invariants §4, contrat `Finding`, outils réellement disponibles, `mypy`/`ruff`/`pylint`/`bandit` déclarés absents, verdicts techniques. |
| `rules/python-sentinelx.md` | `rules/python/coding-style.md`, `patterns.md`, `security.md`, `testing.md` | Remplacement (L3) : les règles amont sont remplacées par les règles de SentinelX ; aucun contenu ECC conservé au-delà de l'intention générale. |
| `agents/security-reviewer.md` | `agents/security-reviewer.md` | Réécriture (L4) : surfaces réelles (sous-processus, XML non fiable, chemins, coffre, permissions, DEC-05, confirmation réseau), suppression de l'accès écriture, du `npm audit` et du protocole d'urgence autonome. |
| `skills/security-review/SKILL.md` | `skills/security-review/SKILL.md` | Réécriture (L4) : checklist Python/réseau en 10 sections, contrôles non exécutables déclarés, exemples web supprimés. |
| `skills/tdd-workflow/SKILL.md` | `skills/tdd-workflow/SKILL.md`, `agents/tdd-guide.md` | Adaptation (L5) : cycle RED/GREEN conservé, reprise de plan comme donnée non fiable renforcée, seuil 80 % et commandes npm supprimés, procédure §11 appliquée. |
| `agents/build-error-resolver.md` | `agents/build-error-resolver.md` | Réécriture (L5) : erreurs Python (imports, syntaxe, collecte pytest), diagnostic en lecture seule, correctif minimal sur autorisation seulement. |
| `templates/LOT-PLAN-TEMPLATE.md` | `agents/planner.md`, `agents/architect.md` | Fusion (L6) : trames planner et architect réunies en une seule, avec fiche de ticket, niveau R, whitelist, carte d'impact documentaire, conditions d'arrêt et recommandation sans décision. |
| `README.md`, `NOTICE.md`, `SENTINELX-COMPLIANCE.md` | Aucun équivalent amont | Rédaction propre à SentinelX. |

## Ce qui n'est pas repris

Aucun agent, hook, plugin, serveur MCP, script d'installation, commande `/`, fichier de
règles, ni le runtime `ecc2/` d'ECC n'est présent dans ce répertoire. Aucune dépendance
d'ECC n'est installée ni requise.

## Conformité de la licence MIT

La licence MIT impose de conserver l'avis de copyright et l'avis de permission dans
toutes les copies ou parties substantielles du logiciel. `LICENSE` est conservé à la
racine et n'est jamais modifié. Toute redistribution ultérieure de ce répertoire doit
inclure `LICENSE` et ce `NOTICE.md`.

## Portée de l'engagement

Ce répertoire est un **outil méthodologique documentaire**. Il ne contient aucune
autorisation d'action, aucun identifiant, aucun secret, et aucun mécanisme exécutable
automatique. Toute action reste soumise à l'approbation du propriétaire de SentinelX,
seul décideur conformément à `docs/MASTER-REFERENCE.md` §12.
