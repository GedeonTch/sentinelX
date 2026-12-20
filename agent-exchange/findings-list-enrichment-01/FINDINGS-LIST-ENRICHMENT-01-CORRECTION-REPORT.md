# FINDINGS-LIST-ENRICHMENT-01 — Rapport de correction

**Branche :** `findings-list-enrichment-01/impl`
**Base de correction :** `0654e6883eca7188829104205e2edfa86e447660`
**Commit de correction (code, tests, rapport de livraison) :** `f591139d864e275cc4c3d1cce7d1462c9da6dc2d`
**Rapport de revue de référence :** `FINDINGS-LIST-ENRICHMENT-01-INDEPENDENT-REVIEW.md` (verdict FAIL)
**Modèle :** NOT ESTABLISHED

---

## 1. Défauts traités

### D1 — Lisibilité et identifiants à 80 et 120 colonnes (corrigé)

Fichier `cli.py` :

- Ajout de `_WIDE_FINDINGS_TABLE_MIN_WIDTH = 160` (ligne 2625), `_console_width()`
  (2628), `_format_cvss_max()` (2635), `_format_sentinelx_score()` (2640).
- `_render_findings_table` (2645) et `_render_security_block` (2790) : sous
  160 colonnes, le tableau 11 colonnes n'est plus utilisé. Le rendu passe par
  `_render_findings_compact` (2748) : trois lignes par Finding.
  1. Identifiant complet `FD-XXXXXXXX`, sévérité, Confiance, Module,
     Cible/Port, Service, Statut.
  2. `Version: … | CVE(s): …`
  3. `CVSS max (external): … | Score (SentinelX): …`
- Les lignes trop longues passent à la ligne. Aucun champ n'est tronqué ou
  supprimé silencieusement. L'identifiant complet reste visible à 80 et
  120 colonnes.
- Le tableau large (160 colonnes et plus) garde les colonnes `Version`,
  `CVE(s)`, `CVSS max (external)`, `Score (SentinelX)`. `no_wrap=True` est
  posé sur les deux en-têtes de score pour éviter leur découpage. `Module`,
  `Version`, `CVE(s)` peuvent passer à la ligne.
- `_render_inventory_block` (2834) reste inchangée.

### D2 — Tests 80/120/160 et masquage de régression (corrigé)

Fichier `tests/test_cli.py` :

- Suppression des `env={"COLUMNS": "160"}` et des `Console(width=160)` ajoutés
  pour faire passer les tests préexistants (`_list_saved_findings`,
  `_list_findings_in_memory`, `test_findings_list_with_findings`,
  `test_security_block_shows_confidence_column`,
  `test_flat_findings_table_shows_confidence_column`). Ces tests tournent de
  nouveau à la largeur par défaut (80 colonnes) et vérifient l'ID complet.
- `TestFindingsListEnrichment` (1199) : 27 tests.
  - `test_security_block_readable_at_all_widths` (1368) et
    `test_flat_table_readable_at_all_widths` (1378) vérifient à 80, 120 et
    160 colonnes : ID complet, sévérité, confiance, module, service, version
    (ou `—`), toutes les CVE (ou `—`), statut, CVSS max (ou `—`), Score (ou
    `—`), et les libellés `Version`, `CVE(s)`, `CVSS max (external)`,
    `Score (SentinelX)`.
  - `test_findings_list_cli_readable_at_80_and_120_columns` (1389) et
    `test_findings_list_cli_readable_at_160_columns` (1406) vérifient la
    sortie réelle de la commande `findings list`.
  - Cas `None` et `""` renforcés : le tiret cadratin est vérifié dans la
    bonne cellule / le bon libellé (`Version: —`, `CVE(s): —`,
    `CVSS max (external): —`, `Score (SentinelX): —`).
  - `test_detail_has_distinct_cvss_and_score_lines` vérifie que `9.8` est sur
    la ligne `CVSS max (external):` et `72.3` sur la ligne
    `Score (SentinelX):`.

### D3 — Échappement de `cve_refs` (corrigé)

- `cli.py` `_render_findings_table` (2675), rendu compact (2779) et
  `_render_security_block` (2827) : `escape(", ".join(f.cve_refs))`. Test
  `test_security_block_escapes_cve_markup` (1296) et
  `test_flat_table_escapes_cve_markup` (1304) vérifient que `[red]X[/red]`
  s'affiche littéralement à 80, 120 et 160 colonnes.

### D4 — Libellés CVSS max / Score (corrigé)

- En-têtes de tableaux : `CVSS max (external)` et `Score (SentinelX)`
  (`cli.py:2662-2664`, `2814-2816`).
- Rendu compact : `CVSS max (external):` et `Score (SentinelX):`
  (`cli.py:2785-2786`).
- Détail Finding : `CVSS max (external):` (2891) et
  `Score (SentinelX):` (2888) ; note de pied clarifiée (2897).

### D5 — Statistiques du rapport de livraison (corrigé)

- `FINDINGS-LIST-ENRICHMENT-01-REPORT.md` corrigé : statistiques réelles de
  `e15a008` (`cli.py` +14 / -1 ; `tests/test_cli.py` +249 / -8) et note sur
  la correction.

## 2. Statistiques Git vérifiées

- Correction seule (`0654e68..f591139`) :
  - `cli.py` : +97 / -25
  - `tests/test_cli.py` : +182 / -87
  - `FINDINGS-LIST-ENRICHMENT-01-REPORT.md` : +30 / -13
- Branche complète depuis la base (`8d08f58..f591139`) :
  - `cli.py` : +98 / -13
  - `tests/test_cli.py` : +339 / -3

## 3. Tests exécutés et résultats

Commandes exécutées avec HOME isolé et `umask 022` :

- Tests ciblés Findings (`pytest tests/test_cli.py -k "FindingsList or FindingsShow"`) :
  45 passed après corrections finales (run intermédiaire : 44 passed, 1 failed
  sur un en-tête coupé, corrigé par `no_wrap=True`).
- Suite du fichier (`pytest tests/test_cli.py -q`) :
  **135 passed in 228.66s — 0 failed**, code de sortie 0.
  Avant correction : 131 passed. 4 tests net ajoutés.
- `git diff --check` : code de sortie 0, aucune erreur d'espacement.
- Vérifications directes de rendu (80, 120, 160 colonnes) : ID complet,
  champs enrichis et libellés présents dans les deux fonctions et dans
  `findings list`.

## 4. Contraintes respectées

- Fichiers de production et tests touchés : `cli.py`, `tests/test_cli.py`
  uniquement (plus rapports dans `agent-exchange/findings-list-enrichment-01/`).
- Aucun calcul de `risk_score` dans `cli.py`.
- Aucune logique CVE modifiée, aucune recherche réseau au rendu.
- Aucun changement TOOL-01 (`tool-01/completion` non modifié).
- Aucun merge dans `a4-arena` ou `main`.
- Aucune modification de `_render_inventory_block`.

## 5. Statut

Corrections commitées sur `findings-list-enrichment-01/impl` (commit de code
`f591139`) et poussées. Le présent rapport est commité séparément. Arrêt après
publication ; seconde revue indépendante Freebuff attendue.
