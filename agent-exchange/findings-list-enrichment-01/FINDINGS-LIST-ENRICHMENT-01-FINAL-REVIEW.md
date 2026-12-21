# FINDINGS-LIST-ENRICHMENT-01 — Revue finale

**Branche :** `findings-list-enrichment-01/impl`
**Base :** `8d08f5886b23171e66f21421fb799dae9ff23242`
**HEAD revu :** `d090879b35e46f121c8524d579b7850e3e84ebdf`
**Commit de correction finale :** `4cf6a803ba57544ee79b9c737632e91bfac51f82`
**Verdict :** PASS

---

## 1. Vérification D1 — rendu compact sous 160 colonnes

- `_render_findings_table` et `_render_security_block` utilisent
  `_render_findings_compact` quand la largeur du terminal est inférieure à
  `_WIDE_FINDINGS_TABLE_MIN_WIDTH = 160`.
- Rendu texte vérifié via un `Console` Rich en mémoire à 80 et 120 colonnes :
  - identifiant complet `FD-XXXXXXXX` visible ;
  - sévérité, Confiance, Module, Cible/Port, Service, Statut visibles ;
  - `Version: … | CVE(s): …` sur la deuxième ligne ;
  - `CVSS max (external): … | Score (SentinelX): …` sur la troisième ligne.
- Les lignes longues passent à la ligne. Aucune valeur n'est coupée.
- `_render_inventory_block` reste inchangée.

**Défaut supplémentaire corrigé (D6) :** à 160 colonnes, le tableau large
utilisait `overflow="ellipsis"` par défaut. Avec un service et une version
réalistes (`Apache httpd`, `Apache 2.4.49`), les deux CVE étaient tronquées en
`CVE-2021-4…`, et des valeurs longues (Module, Cible) étaient tronquées de la
même façon. Correctifs dans `4cf6a80` :
- `CVE(s)` : `min_width=15` et `overflow="fold"` ;
- `Module`, `Cible`, `Service`, `Version` : `overflow="fold"` ;
- `ID` : `min_width=12`, `max_width=12`, `no_wrap=True` ;
- tableaux larges : `padding=(0, 0)` pour tenir dans 160 colonnes sans
  dépassement.
- Vérifié en mémoire à 160 colonnes : largeur maximale ≤ 160, en-tête
  `Score (SentinelX)` complet, ID complet, CVE complètes, aucune ellipse.

## 2. Vérification D2 — tests 80, 120 et 160 colonnes

- Aucun `COLUMNS=160`, `env=` ou `Console(width=160)` dans les tests
  préexistants de `tests/test_cli.py` (vérifié par recherche).
- Les six tests préexistants élargis tournent de nouveau à 80 colonnes et
  vérifient l'ID complet.
- `TestFindingsListEnrichment` contient 29 tests (27 au HEAD revu, plus 2
  tests de régression D3/D6).
- Tests de lisibilité à 80, 120 et 160 colonnes pour les deux rendus et pour
  `findings list` ; tests des cas `None`, `""`, `0.0`, CVE multiples et
  échappement.
- Deux tests ajoutés dans `4cf6a80` :
  - `test_wide_tables_keep_multiple_cves_at_160_columns` reproduit la
    troncature des CVE à 160 colonnes ;
  - `test_detail_escapes_cve_markup` reproduit l'interprétation du balisage
    Rich dans le détail Finding.

## 3. Vérification D3 — échappement de `cve_refs`

- `_render_findings_table`, `_render_findings_compact` et
  `_render_security_block` : `escape(", ".join(f.cve_refs))`.
- **Défaut supplémentaire corrigé (D6) :** `_render_finding_detail` injectait
  `', '.join(f.cve_refs)` sans `escape()` ; la valeur `[red]X[/red]`
  s'affichait `X`. Elle est maintenant échappée et s'affiche littéralement.
- Tests d'échappement présents pour les deux tableaux (80/120/160) et pour
  le détail.

## 4. Vérification D4 — libellés CVSS max (external) / Score (SentinelX)

- En-têtes larges : `CVSS max (external)` et `Score (SentinelX)`.
- Rendu compact : `CVSS max (external):` et `Score (SentinelX):`.
- Détail Finding : `CVSS max (external):` et `Score (SentinelX):`.
- Note de pied du détail : `CVSS max (external): external reference score`
  et `Score (SentinelX): SentinelX risk score (calculated by risk_scorer)`.
- Test du détail : la valeur CVSS est sur sa ligne et la valeur Score sur la
  sienne.

## 5. Vérification D5 — statistiques du rapport

Statistiques vérifiées avec `git diff --numstat` :
- `8d08f58..e15a008` : `cli.py` +14 / -1 ; `tests/test_cli.py` +249 / -8
  (conforme au rapport de livraison).
- `0654e68..f591139` : `cli.py` +97 / -25 ; `tests/test_cli.py` +182 / -87 ;
  rapport de livraison +30 / -13 (conforme au rapport de correction).
- `8d08f58..f591139` : `cli.py` +98 / -13 ; `tests/test_cli.py` +339 / -3
  (conforme au rapport de correction).
- Total `9.8` / `Score` distincts, pas de calcul de `risk_score` dans
  `cli.py`, aucune recherche réseau au rendu, aucun changement de CVE.

## 6. Tests exécutés

Commande (HOME isolé, `umask 022`) :
```
HOME=$(mktemp -d) venv/bin/python -m pytest tests/test_cli.py -q --tb=short
```
Résultat final après correction : **137 passed in 347.93s**, code de sortie 0.
- Test ciblé `-k TestFindingsListEnrichment` : 29 passed.
- Avant correction finale : 135 passed (HEAD `d090879`).
- `git diff --check` : code de sortie 0.

## 7. Périmètre et protections

- Fichiers modifiés dans `4cf6a80` : `cli.py`, `tests/test_cli.py` uniquement.
- Aucun merge vers `a4-arena` (`8d08f58`) ou `main`.
- Worktree TOOL-01 `kind-comet` non modifié par cette mission.
- Aucune modification de `_render_inventory_block`, du scoring ou de la KB CVE.

## 8. Réserves non bloquantes

- La lisibilité est vérifiée sur la sortie texte d'un `Console` Rich en
  mémoire, pas sur un terminal visuel réel.
- À 160 colonnes, les tableaux larges utilisent un espacement horizontal nul
  et les valeurs longues sans espace peuvent être repliées à l'intérieur d'un
  mot (`overflow="fold"`) au lieu d'être tronquées.
- Les numéros de ligne cités dans le rapport de correction peuvent avoir
  légèrement changé après l'ajout de lignes dans `4cf6a80` ; les fonctions
  concernées sont inchangées.
