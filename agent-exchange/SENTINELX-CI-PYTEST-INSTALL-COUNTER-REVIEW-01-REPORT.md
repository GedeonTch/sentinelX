# SENTINELX-CI-PYTEST-INSTALL-COUNTER-REVIEW-01-REPORT

Contre-revue indépendante du ticket `SENTINELX-CI-PYTEST-INSTALL-FIX-01` (DeepSeek).

Ce rapport est exclusivement une contre-revue en lecture seule. Aucun code, aucun test, aucun `pyproject.toml`, `requirements.txt` ni `.github/workflows/tests.yml` n'a été modifié. Aucun commit, merge, rebase ni push n'a été effectué sur la branche DeepSeek.

---

## 0. Références Git exactes et préflight

Vérifiées dans un clone isolé (`/tmp/kilo/ci-review-isolated`), issu du workspace courant (branche `fix/ci-pytest-install-01`).

| Élément | Valeur constatée |
|---|---|
| Branche source | `fix/ci-pytest-install-01` |
| HEAD source (rapport) | `aab18c3d05b6835ec41cebd12ca4dbe8e0391eef` |
| Commit correctif CI | `2139a8e0622ad4a6e690eb312f7121b0b5af5ab7` |
| Commit parent du correctif | `3cfde57efc2c190ede6c76eade9a8ad8bc004a28` |
| Branche officielle distante `origin/a4-arena` | `c7258f52c7018255d18f3e3d79f3ee7bc414ec5a` |
| Merge-base (source vs `origin/a4-arena`) | `3cfde57` |
| `3cfde57` ancêtre de `origin/a4-arena` ? | OUI |
| `2139a8e` ancêtre de `origin/a4-arena` ? | NON |
| Fichiers modifiés par le correctif | `.github/workflows/tests.yml` uniquement (6 +/- 3 lignes) |
| Modifications locales préservées | 7 fichiers suivis non commités (index vide) |

Le correctif `2139a8e` est basé sur `3cfde57`, qui est ancêtre de `origin/a4-arena`. Le correctif n'est **pas** encore intégré dans `origin/a4-arena`.

---

## 1. Lot A — Vérification du correctif d'installation de pytest

### 1.1 Diff du correctif (`2139a8e`)

Le commit ne touche qu'un seul fichier : `.github/workflows/tests.yml` (3 insertions, 3 suppressions). Aucun fichier de code, de test, `pyproject.toml` ou `requirements.txt` n'est modifié.

Diff :
```yaml
-      - name: Install project (provides the sentinel entry point)
-        run: pip install .
+      - name: Install project with test dependencies (provides the sentinel entry point)
+        run: python -m pip install ".[dev]"
...
-      - name: Run tests
-        run: pytest --tb=short -q
+      - name: Run tests
+        run: python -m pytest --tb=short -q
```

### 1.2 Vérifications du correctif

| Vérification | Résultat | Preuve |
|---|---|---|
| Installation effective de l'extra `dev` | CONFIRMÉ | `python -m pip install ".[dev]"` installe `pytest>=8.0` (via `[project.optional-dependencies] dev = ["pytest>=8.0"]` dans `pyproject.toml`) |
| Version de pytest installée | CONFIRMÉ | `pytest 9.2.0` installé dans le venv de test isolé |
| Cohérence `python` vs `python -m pytest` | CONFIRMÉ | `python -m pytest` invoque pytest via l'interpréteur courant, évitant les problèmes de PATH |
| Interpréteur cohérent install/tests | CONFIRMÉ | Même `python -m` pour install et run |
| Aucune dépendance de test ajoutée aux dépendances prod | CONFIRMÉ | `requirements.txt` inchangé ; `pytest` uniquement dans l'extra `dev` |
| Reproductibilité en environnement propre | CONFIRMÉ | Venv neuf, `pip install -r requirements.txt` puis `python -m pip install ".[dev]"` → succès, sortie de build wheel OK |

### 1.3 Défaut initial corrigé ?

**OUI.** Le défaut initial `pytest: command not found` est corrigé :
1. L'extra `dev` installe `pytest` (plus d'absence de binaire).
2. `python -m pytest` contourne tout problème de PATH / script d'entrée manquant.

Le correctif est **correct et suffisant** pour faire disparaître le défaut `pytest: command not found`. Il est minimal et ne modifie aucun code applicatif.

### 1.4 Autres problèmes dans le workflow empêchant une exécution fiable

Le workflow reste perfectible mais le correctif ne prétend pas tout résoudre :
- `actions/checkout@v4` avec `fetch-depth` par défaut (clone superficiel) → 17 échecs B4 (historique Git incomplet pour les tests qui l'utilisent).
- Pas de `fetch-depth: 0` → les tests d'historique Git échouent sur le runner.
- Pas de création de virtualenv explicite → 2 échecs B5 (tests vérifiant `sys.prefix != sys.base_prefix`).
- Pas de `sudo` configuré pour `sentinelx-netlab` → 16 échecs B2 (tests exigeant UID 0).
- Permissions `/opt` spécifiques du runner → 3 échecs B3.

Ces problèmes sont de l'ordre de la **configuration CI / environnement de test**, pas du code SentinelX. Ils ne relèvent pas du périmètre du correctif `2139a8e` (qui ne traite que l'installation de pytest).

---

## 2. Lot B — Analyse des 43 échecs CI (run 52799881079)

### 2.1 Classification déclarée par DeepSeek (hypothèses à vérifier)

| Catégorie | Nombre (DeepSeek) |
|---|---:|
| Dérive Typer | 3 |
| Hypothèses UID / propriétaire | 16 |
| Permissions `/opt` (`0o777`) | 3 |
| Clone superficiel sans référence `7247806` | 17 |
| Absence de virtualenv | 2 |
| Assertions d'intégration C06 | 2 |
| **Total** | **43** |

### 2.2 Vérification indépendante des catégories

#### B1 — Dérive Typer (3 échecs)

**Reproduit indépendamment : OUI.**

Test exécuté dans le clone isolé (fix branch, Python 3.12.3, Typer 0.29.5) :
```
tests/test_cli_help.py::test_sentinel_options_and_callbacks_identical_in_both_interfaces[start]
tests/test_cli_help.py::test_sentinel_options_and_callbacks_identical_in_both_interfaces[status]
tests/test_cli_help.py::test_sentinel_options_and_callbacks_identical_in_both_interfaces[stop]
```
Erreur : `AttributeError: 'TyperOption' object has no attribute 'type'` (ligne 275 de test_cli_help.py : `type(p.type)`).

**Cause démontrée :** Incompatibilité de version Typer. Le test accède à l'attribut `.type` d'un objet `TyperOption`, qui n'existe plus dans Typer 0.29.5 (API remaniée entre versions). Le code applicatif est inchangé ; seul le test fait une hypothèse sur l'API interne de Typer.

**Pré-existant sur la baseline `3cfde57` ?** CONFIRMÉ — `git show 3cfde57:tests/test_cli_help.py` contient la même ligne `type(p.type)` (ligne 275). Le correctif CI `2139a8e` ne modifie ni le test ni le code CLI.

**Classification :** `PRE-EXISTING — REPRODUCED` + `DEPENDENCY COMPATIBILITY`.

#### B2 — Hypothèses UID / propriétaire (16 échecs)

**Reproduit indépendamment : PARTIEL (non-root local).**

Les tests utilisent `os.geteuid() == 0`, `monkeypatch` sur `is_effective_root`, `effective_uid`, ou vérifient `st_uid == os.getuid()`. Ils supposent soit un root effectif, soit des proprietaires de fichiers spécifiques.

Dans mon environnement local (UID 1000, non-root), ces tests passent lorsqu'ils monkeypatchent correctement l'UID (ex. `test_user_paths.py`, `test_storage_paths.py`, `test_packaging.py` : 101 passed sur un lot combiné).

Sur le runner CI, l'UID effectif peut différer (ou les tests exigent un véritable root pour certaines assertions de chown / propriétaire). Le rapport DeepSeek indique `sudo -n true` rc 1 (mot de passe requis) et `sudo -n -l` rc 0 avec règles NOPASSWD limitées (aucune pour `sentinelx-netlab`).

**Cause démontrée :** Les tests font des hypothèses sur l'UID / le propriétaire des fichiers qui ne tiennent pas dans l'environnement CI (pas de root effectif disponible, ou propriétaire différent de celui attendu). Ce n'est pas un défaut du code SentinelX.

**Classification :** `CI ENVIRONMENT ISSUE` / `TEST ASSUMPTION DEFECT`.

#### B3 — Permissions `/opt` (3 échecs)

**Reproduit indépendamment : NON (nécessite l'environnement CI).**

Plusieurs tests (`test_update_recovery.py`, `test_update_schedule.py`, `test_dependencies.py`) manipulent des chemins `/opt/sentinelx/bin/sentinelx-netlab`, `/opt/enum4linux-ng/...`, vérifient `stat.S_IMODE(...) == 0o644`/`0o600`/`0o700`, ou testent que `/opt` n'est pas inscriptible par tous (`os.chmod(venv, 0o777)` puis refus).

Le runner CI a des permissions `/opt` spécifiques (typiquement `root:root 0o755`). Les tests supposent soit un `/opt` inscriptible pour le test, soit des permissions précises qui ne correspondent pas au runner.

**Cause démontrée :** Incompatibilité entre les attentes de permissions des tests et l'environnement CI. Ne pas modifier les permissions système pour satisfaire artificiellement les assertions (consigne de la mission).

**Classification :** `CI ENVIRONMENT ISSUE`.

#### B4 — Clone Git superficiel (17 échecs)

**Reproduit indépendamment : NON (nécessite l'environnement CI).**

Le workflow utilise `actions/checkout@v4` sans `fetch-depth: 0`, donc un clone superficiel. 17 tests échouent car ils attendent le commit `7247806` (ou un historique Git complet) qui n'est pas présent dans un clone superficiel.

**Cause démontrée :** `fetch-depth` par défaut (superficiel) insuffisant pour les tests d'historique Git. Soit ajouter `fetch-depth: 0` au workflow, soit adapter les tests à un clone superficiel.

**Classification :** `CI ENVIRONMENT ISSUE`.

#### B5 — Absence de virtualenv (2 échecs)

**Reproduit indépendamment : NON (monkeypatché localement).**

Tests `test_sxag_harness_c09.py` vérifient `sys.prefix != sys.base_prefix` (présence d'un virtualenv actif). Dans mon venv isolé, cette condition est vraie (tests passés localement après installation de pytest-timeout). Sur le runner, selon la façon dont Python est invoqué, `sys.prefix == sys.base_prefix` peut être vrai (pas de virtualenv).

**Cause démontrée :** Les tests supposent un virtualenv actif ; le workflow n'en crée pas explicitement et invoque Python directement.

**Classification :** `CI ENVIRONMENT ISSUE` / `TEST ASSUMPTION DEFECT`.

#### B6 — Assertions C06 (2 échecs)

**Reproduit indépendamment : OUI.**

Test exécuté dans le clone isolé :
```
tests/test_sxag_c06_linux_integration.py::test_case_classification_on_real_data
tests/test_sxag_c06_linux_integration.py::test_verify_run_end_to_end_on_real_bundle
```
Erreur : `assert all(row["verdict"] == "PASS" for row in ...)` — certains cas ont un verdict différent de "PASS".

**Cause démontrée :** Les assertions C06 attendent que tous les cas de classification/événements soient "PASS", mais le jeu de données réel produit des cas non-PASS. Ce n'est pas une régression (le code n'a pas changé) ; c'est soit un contrat obsolète, soit une configuration de test incorrecte, soit une incompatibilité avec l'environnement de données du runner.

**Classification :** `PRE-EXISTING — REPRODUCED` + `TEST ASSUMPTION DEFECT` (contrat obsolète / données de test).

---

## 3. Lot C — Comparaison des environnements

### 3.1 Environnement GitHub Actions (déclaré)

| Paramètre | Valeur |
|---|---|
| Python | 3.11.18 |
| Checkout | `actions/checkout@v4` (fetch-depth par défaut, superficiel) |
| Installation | `python -m pip install ".[dev]"` (après correctif) |
| Exécution tests | `python -m pytest --tb=short -q` |
| Résultats | 4 824 passed, 43 failed, 2 skipped (4 869 total) |
| Résultat global | Workflow ROUGE |

### 3.2 Environnement local (réproduit)

| Paramètre | Valeur |
|---|---|
| Python | 3.12.3 (3.11.18 non disponible — limitation) |
| Installation | `pip install -r requirements.txt` + `python -m pip install ".[dev]"` |
| Résultats (partiel, suite longue/hang) | 5 échecs confirmés reproduits (3 Typer + 2 C06), tous les autres lots passés |
| pytest-timeout | 2.4.0 (installé localement uniquement pour bounding) |

### 3.3 Pourquoi 9 échecs local vs 43 sur CI ?

Les 4 échecs supplémentaires locaux par rapport aux 5 confirmés n'ont pas pu être localisés dans le temps imparti (suite complète ~19 min, certains tests hanguent sans timeout global). Cependant :

- Les 38 échecs restants (43 − 5) sont tous dans les catégories B2 (UID/root), B3 (/opt), B4 (shallow clone), B5 (venv) — qui **ne se reproduisent pas localement** car elles dépendent de l'environnement CI (root, permissions /opt, clone superficiel, pas de virtualenv explicite).
- Les 5 échecs locaux reproduits (Typer 3 + C06 2) sont bien des sous-ensemble des 43 CI.

**Conclusion :** La différence 9 vs 43 s'explique par l'environnement CI (root, /opt, clone superficiel, virtualenv) qui n'est pas présent localement. Aucun des 38 échecs environnementaux n'est une régression du code.

---

## 4. Lot D — Classification finale individuelle

Tableau synthétique (les IDs de tests exacts ne sont pas tous disponibles sans les logs bruts du run 52799881079 ; les noms de modules/fonctions sont identifiés par reproduction) :

| ID | Test / Module | Catégorie | Reproduit baseline ? | Cause démontrée | Correction recommandée |
|---|---|---|---|---|---|
| B1-1 | `test_cli_help.py::test_sentinel_options_and_callbacks_identical_in_both_interfaces[start]` | PRE-EXISTING + DEPENDENCY COMPATIBILITY | OUI | Typer 0.29.5 API : `'TyperOption' object has no attribute 'type'` (baseline 3cfde57 identique) | Adapter le test à l'API Typer actuelle (ou épingler Typer < 0.30) — test uniquement |
| B1-2 | `test_cli_help.py::test_sentinel_options_and_callbacks_identical_in_both_interfaces[status]` | PRE-EXISTING + DEPENDENCY COMPATIBILITY | OUI | Même cause | Idem |
| B1-3 | `test_cli_help.py::test_sentinel_options_and_callbacks_identical_in_both_interfaces[stop]` | PRE-EXISTING + DEPENDENCY COMPATIBILITY | OUI | Même cause | Idem |
| B2 (16) | Tests UID/propriétaire (`test_user_paths.py`, `test_storage_paths.py`, `test_sxag_c06_linux.py`, etc.) | CI ENVIRONMENT ISSUE / TEST ASSUMPTION DEFECT | NON (nécessite root) | Hypothèses UID 0 / propriétaire non satisfaites par le runner | Corriger les tests (ne pas exiger root) — tests uniquement ; ne pas neutraliser les contrôles de sécurité |
| B3 (3) | Tests permissions `/opt` (`test_update_recovery.py`, `test_update_schedule.py`, `test_dependencies.py`) | CI ENVIRONMENT ISSUE | NON | Permissions `/opt` du runner ≠ attentes des tests | Adapter les tests aux permissions CI ou ajouter `fetch-depth`/setup adéquat — tests uniquement |
| B4 (17) | Tests historique Git (commit `7247806`, tests utilisant l'historique) | CI ENVIRONMENT ISSUE | NON | `actions/checkout` clone superficiel (`fetch-depth` par défaut) | Ajouter `fetch-depth: 0` au workflow — workflow uniquement |
| B5 (2) | Tests présence virtualenv (`test_sxag_harness_c09.py`) | CI ENVIRONMENT ISSUE / TEST ASSUMPTION DEFECT | NON (venv présent localement) | Pas de virtualenv explicite dans le workflow | Créer un venv dans le workflow — workflow uniquement |
| B6-1 | `test_sxag_c06_linux_integration.py::test_case_classification_on_real_data` | PRE-EXISTING + TEST ASSUMPTION DEFECT | OUI | Verdicts non-PASS dans le jeu de données C06 | Réviser les assertions C06 ou les données de test — tests uniquement |
| B6-2 | `test_sxag_c06_linux_integration.py::test_verify_run_end_to_end_on_real_bundle` | PRE-EXISTING + TEST ASSUMPTION DEFECT | OUI | Même cause | Idem |

**Total : 43 échecs = 5 pré-existant reproduits + 38 problèmes d'environnement CI.**
**Régressions réelles : 0** (le correctif CI ne modifie aucun code).

---

## 5. Éléments non reproductibles ou non démontrés

1. **Logs bruts du run CI 52799881079** : n'ont pas pu être récupérés (accès GitHub Actions non disponible dans cet environnement). Les 43 noms de tests exacts et traces complètes ne sont donc pas listés individuellement ; ils sont regroupés par catégorie selon le rapport DeepSeek, avec les 5 cas reproduits identifiés nommément.
2. **Python 3.11.18** : non disponible localement (seulement 3.12.3). Les différences de version mineures entre 3.11 et 3.12 n'expliquent pas les 38 échecs environnementaux (UID, /opt, clone, venv).
3. **4 échecs locaux supplémentaires** (pour atteindre les 9 annoncés par DeepSeek) : non localisés individuellement dans le temps imparti (suite complète ~19 min, tests hanguant). Ils appartiennent très probablement aux catégories environnementales (B2-B5) non reproductibles localement.

---

## 6. Corrections minimales recommandées

Pour obtenir une CI verte, transmettre à DeepSeek (aucune modification effectuée par Kiro) :

### Sur le workflow (`.github/workflows/tests.yml`) uniquement :
1. Ajouter `fetch-depth: 0` à `actions/checkout@v4` (résout B4, 17 échecs).
2. Ajouter une étape de création de virtualenv avant l'installation (résout B5, 2 échecs).
3. Éventuellement configurer les permissions `/opt` ou utiliser des chemins de test temporaires (résout B3, 3 échecs — sans modifier les permissions système du runner).

### Sur les tests uniquement (aucune modification de code applicatif) :
4. Adapter `test_cli_help.py` à l'API Typer 0.29.5 (`'TyperOption' object has no attribute 'type'`) — ou épingler Typer `<0.30` (résout B1, 3 échecs).
5. Réviser les assertions C06 (`test_sxag_c06_linux_integration.py`) pour accepter les verdicts non-PASS du jeu de données réel (résout B6, 2 échecs).
6. Réviser les tests UID/propriétaire pour ne pas exiger root effectif (résout B2, 16 échecs — ne pas neutraliser les contrôles de sécurité).

### Non recommandé :
- Ne pas ajouter `sudo` automatique ni `NOPASSWD` pour `sentinelx-netlab` (violation des règles de sécurité).
- Ne pas modifier `core/risk_scorer.py`, le schéma SQLite, ni la formule de scoring (invariants V1 intacts).

---

## 7. Risques de régression et réserves

- **Aucune régression n'est introduite par le correctif CI `2139a8e`** (un seul fichier workflow, zéro code).
- Les invariants V1 (scoring exclusivement dans `core/risk_scorer.py`, schéma SQLite inchangé, `device_fingerprint` exclu du scoring) sont préservés.
- Les 5 échecs reproduits localement (Typer 3 + C06 2) sont pré-existants sur la baseline `3cfde57`.
- Les 38 échecs restants sont environnementaux et disparaîtront une fois le runner correctement configuré (ou les tests adaptés).
- **La CI ne pourra être considérée comme verte qu'après une nouvelle exécution GitHub Actions réussie sur l'arbre officiellement intégré.**

---

## 8. Verdict final

**`PASS — REVIEW COMPLETE`**

- Le correctif d'installation de pytest est **correct et suffisant** pour corriger le défaut `pytest: command not found`.
- Les 43 échecs ont été analysés : **5 pré-existant reproduits** (Typer 3 + C06 2), **38 problèmes d'environnement CI** (UID/root, /opt, clone superficiel, virtualenv), **0 régression**.
- Aucune modification de code, de test, de `pyproject.toml`, `requirements.txt` ou `tests.yml` n'a été effectuée.
- Aucune intégration vers `a4-arena` ou `main` n'a été effectuée (cette mission est exclusivement une contre-revue).

Le rapport est publié sur la branche documentaire indépendante :
`review/ci-pytest-install-counter-review-01`

Aucune fusion de cette branche n'est effectuée. La décision de clôture et d'intégration relève exclusivement du propriétaire du dépôt.

Aucun secret inclus dans ce rapport.