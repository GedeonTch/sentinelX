---
name: verification-loop
description: Vérification en lecture seule d'un travail sur SentinelX (dépôt Python) — préconditions Git, invariants architecturaux, typage, lint, tests isolés, hygiène des secrets, revue de diff — puis rapport PASS / FAIL / NOT PERFORMED. À utiliser en fin de lot, avant une revue indépendante ou lorsque le propriétaire demande une vérification.
license: MIT
metadata:
  origin: ECC
  origin_repository: https://github.com/affaan-m/ECC
  origin_commit: 4adeee6732a12d1540f49a4d50a38ce8c97f9a53
  origin_version: 2.2.3
  adapted_for: SentinelX
  adaptation_phase: L1
---

# Boucle de vérification — adaptation SentinelX

Ce skill dérive de `skills/verification-loop/SKILL.md` d'ECC (MIT, © 2026 Affaan
Mustafa) et a été réécrit pour SentinelX : dépôt Python, procédure de validation propre
au projet, et **aucun automatisme**.

## Principe directeur

La vérification **constate** ; elle ne corrige pas, ne décide pas, n'installe rien et
n'écrit rien. Chaque phase produit une preuve. Une phase non exécutée est déclarée
`NOT PERFORMED`, jamais `PASS`.

## Quand l'appliquer

- En fin de lot ou de ticket, avant de demander une revue.
- Avant une revue indépendante (le reviewer reçoit alors le rapport, pas seulement le diff).
- Quand le propriétaire demande explicitement une vérification.
- Après une correction demandée par le propriétaire, pour la seule zone corrigée.

**Ne jamais** l'appliquer en boucle automatique, sur minuteur, en tâche de fond, ni
« toutes les 15 minutes ». Elle est invoquée, elle ne se planifie pas.

## Interdictions pendant toute la boucle

1. Ne rien installer (`pip`, `npm`, `npx`, `uv`, `apt`, `curl | sh`).
2. Ne rien écrire dans le dépôt : pas de `compileall`/`py_compile` (ils créent des `.pyc`),
   pas de formateur, pas de lint `--fix`, pas de fichier temporaire dans le dépôt.
3. Aucune commande Git mutante : uniquement `status`, `diff`, `rev-parse`, `log`, `show`.
4. Aucun accès réseau, aucun `sudo`, aucune élévation de privilèges.
5. Aucun secret lu, affiché ou journalisé ; aucun appel aux commandes `creds`.
6. Aucune correction appliquée sans décision du propriétaire.
7. Ne jamais neutraliser un test, affaiblir une assertion ou ajouter une suppression de
   lint/typage pour faire passer un contrôle.

Tous les chemins ci-dessous supposent `SENTINELX_REPO` = racine du dépôt SentinelX et
`venv/bin/python` = interpréteur du projet.

## Phase 0 — Préconditions

```bash
cd "$SENTINELX_REPO"
git rev-parse HEAD
git branch --show-current
git status --porcelain=v1
```

Consigner : commit de départ, branche, fichiers modifiés préexistants (à ne pas
s'attribuer), fichiers non suivis. **Aucune conclusion ne peut être tirée sans ce
point de départ** : un diff ultérieur se lit relativement à cet état.

## Phase 1 — Syntaxe et invariants architecturaux (lecture seule)

Contrôle syntaxique sans écrire de `.pyc` (analyse AST) :

```bash
cd "$SENTINELX_REPO"
venv/bin/python - <<'PY'
import ast, pathlib, sys
bad = []
for p in pathlib.Path('.').rglob('*.py'):
    s = str(p)
    if any(x in s for x in ('/venv/', '/.git/', '/node_modules/', '/__pycache__/')):
        continue
    try:
        ast.parse(p.read_text(encoding='utf-8'), filename=s)
    except SyntaxError as e:
        bad.append(f"{s}:{e.lineno}: {e.msg}")
print("\n".join(bad) if bad else "AST OK")
sys.exit(1 if bad else 0)
PY
```

Invariants issus de `docs/MASTER-REFERENCE.md` §4 (recherche en lecture seule) :

```bash
# Règle 1 — print() hors CLI/scripts
grep -rn --include='*.py' -E '^\s*print\(' . | grep -v '/venv/' | grep -v '/tests/'
# Règle 2 — import sqlite3 hors core/database.py
grep -rn --include='*.py' -E '^\s*(import|from)\s+sqlite3' . | grep -v '/venv/' | grep -v 'core/database.py'
# Règle 3 — risk_score hors core/risk_scorer.py
grep -rn --include='*.py' 'risk_score' . | grep -v '/venv/' | grep -v 'core/risk_scorer.py'
```

Chaque occurrence doit être qualifiée : légitime (CLI, test, script) ou violation.
Une violation est `FAIL` et remonte au propriétaire, elle n'est pas corrigée ici.

## Phase 2 — Typage statique

```bash
venv/bin/python -m mypy --version 2>/dev/null || echo "MYPY ABSENT"
```

- Outil présent → exécuter le typage sur le périmètre modifié ; reporter les erreurs.
- Outil absent (état constaté du venv SentinelX) → **`NOT PERFORMED`**, avec la raison
  exacte. Ne pas installer `mypy`. Le contrôle est alors remplacé par la lecture de diff
  de la phase 6 : signatures complètes (paramètres + retour) sur les fonctions touchées.

## Phase 3 — Lint

Idem avec `ruff` (et `pylint` si présent) :

```bash
venv/bin/python -m ruff --version 2>/dev/null || echo "RUFF ABSENT"
venv/bin/python -m pylint --version 2>/dev/null || echo "PYLINT ABSENT"
```

Absent → `NOT PERFORMED`, raison à l'appui, jamais `PASS` implicite.

## Phase 4 — Tests

Appliquer la procédure de `docs/MASTER-REFERENCE.md` §11 : `HOME` isolé, `umask 022`,
interpréteur du venv. Deux seules additions : l'affichage du code de sortie et la suppression
du répertoire temporaire. `pytest` peut créer `.pytest_cache/`, déjà dans `.gitignore` : aucune
modification suivie n'en résulte.

```bash
TESTHOME=$(mktemp -d /tmp/sentinelx-test-XXXXXX)
cd "$SENTINELX_REPO"
HOME=$TESTHOME SENTINEL_TEST_EXECUTABLE=$SENTINELX_REPO/venv/bin/sentinel \
  bash -c "umask 022 && venv/bin/python -m pytest --tb=short -q"
echo "EXIT=$?"
rm -rf "$TESTHOME"
```

Reporter : total, réussis, échoués, ignorés, et le code de sortie réel. Un test échoué
reste un `FAIL` : il ne se désactive pas, ne s'ignore pas, ne se réécrit pas pour passer.
Si la suite complète est trop longue pour le périmètre, exécuter les fichiers de test
concernés **et** le dire explicitement (« suite complète non exécutée »).

## Phase 5 — Hygiène des secrets et des privilèges

```bash
cd "$SENTINELX_REPO"
git diff --stat
git diff --cached --stat
# Recherche de motifs de secrets dans le diff, jamais dans tout le dépôt
git diff -U0 | grep -nEi '(api[_-]?key|secret|token|passwd|password|bearer)\s*[:=]' || echo "AUCUN MOTIF DANS LE DIFF"
```

Contrôler également :

- aucun fichier de credential, coffre, `.env` ou configuration locale dans le diff ;
- aucune nouvelle dépendance ajoutée à `requirements.txt` / `pyproject.toml` sans
  autorisation ;
- aucun contournement de la règle DEC-05 (refus d'exécution des commandes `creds` sous
  root) ;
- aucune nouvelle action réseau sans confirmation `(y/n)` (règle §4.4).

## Phase 6 — Revue de diff

```bash
cd "$SENTINELX_REPO"
git status --porcelain=v1
git diff --stat
git diff --check          # espaces en fin de ligne, marqueurs de conflit
git diff                  # à lire intégralement, fichier par fichier
```

Pour chaque fichier modifié, qualifier :

- le changement est-il dans le périmètre autorisé du ticket ?
- les signatures sont-elles complètes et typées (§4.6) ?
- les erreurs sont-elles gérées, ou avalées ?
- les cas limites (fichier absent, permission refusée, base absente) sont-ils traités ?
- y a-t-il un effet de bord non déclaré (écriture disque, réseau, état global) ?
- l'impact documentaire est-il identifié (§5 : README de module, tracking, spécification) ?

## Phase 7 — Acceptation cible

SentinelX est un outil local : il n'y a ni déploiement, ni staging, ni environnement
cible par défaut. Le statut est donc **`NOT APPLICABLE`**, sauf si le ticket exige une
observation sur une cible réseau réelle — auquel cas elle relève d'une autorisation
distincte du propriétaire et n'est jamais exécutée par cette boucle.

## Format de sortie

Remplir `templates/VERIFICATION-REPORT-TEMPLATE.md`. Format minimal :

```
RAPPORT DE VÉRIFICATION
=======================

Commit de départ :     <sha court> (<branche>)
Périmètre vérifié :    <fichiers / modules>
Préconditions :        <état git initial>

Syntaxe/AST :          [PASS/FAIL/NOT PERFORMED] (preuve)
Invariants §4 :        [PASS/FAIL/NOT PERFORMED] (n occurrences, qualifiées)
Typage :               [PASS/FAIL/NOT PERFORMED] (raison si non exécuté)
Lint :                 [PASS/FAIL/NOT PERFORMED] (raison si non exécuté)
Tests :                [PASS/FAIL/NOT PERFORMED] (X réussis, Y échoués, Z ignorés, exit N)
Secrets/privilèges :   [PASS/FAIL/NOT PERFORMED]
Diff :                 [X fichiers, +A/-B lignes] (revue faite : oui/non)
Impact documentaire :   <documents à mettre à jour, ou aucun>
Acceptation cible :    [NOT APPLICABLE / NOT PERFORMED] (raison)

Statut global :        [PRÊT POUR REVUE / NON PRÊT]
Action proposée :      <à décider par le propriétaire — aucune correction appliquée>
```

Règles de rédaction :

- distinguer **vérifié** (preuve exécutée), **déclaré** (affirmé par un document) et
  **non vérifié** ;
- ne jamais écrire « tout est bon » : lister ce qui n'a pas été contrôlé ;
- ne jamais conclure à l'acceptation : c'est la décision du propriétaire.

## Écarts assumés par rapport à l'original ECC

| Point de l'original | Traitement SentinelX | Raison |
|---|---|---|
| `npm run build`, `pnpm build` | Supprimé | SentinelX est un outil Python sans étape de build. |
| `npx --no-install tsc`, `pyright` | Remplacé par `mypy` si présent, sinon `NOT PERFORMED` | `pyright`/`tsc` sans objet ; `mypy` absent du venv, installation interdite. |
| `ruff check .` | Conservé conditionnellement, sans `--fix` | `ruff` absent du venv ; installation interdite. |
| `npm run test -- --coverage`, seuil 80 % | Remplacé par la procédure §11 du projet, sans seuil imposé | La politique de test est définie par SentinelX, pas par ECC. |
| `grep "sk-"`, `grep "api_key"` sur tout le dépôt | Restreint au **diff** | Évite le bruit et toute lecture inutile de fichiers. |
| `git diff HEAD~1 --name-only` | `git status` + `git diff` relatifs au commit de départ consigné | Plus sûr : ne suppose pas un historique linéaire. |
| « Fix critical ones before continuing » | Supprimé : constat seulement | Aucune correction sans décision du propriétaire. |
| « Continuous Mode » (`/verify` toutes les 15 min) | Supprimé | Interdiction de tout automatisme et de toute planification. |
| « Integration with Hooks » | Supprimé | Les hooks sont interdits pour SentinelX. |
| Cible Claude Code / PR | Cible dépôt SentinelX / revue indépendante | SentinelX n'utilise ni Claude Code ni PR dans ce flux. |
| — (ajout) | Mode lecture seule, invariants §4, `HOME` isolé, `umask 022`, vocabulaire `NOT PERFORMED` | Conformité `docs/MASTER-REFERENCE.md` §4, §11 et gouvernance. |
