# CONFIDENCE-CLI — Contre-revue finale et corrections

**Date :** 2026-12-17
**Branche de travail :** `confidence-cli/final-review`
**Branche de référence :** `origin/a4-arena` (= `5ab687353d3130f3c4c1bcf9b3740702f36d2f50`)
**Résultat :** `PASS`

## 1. État Git de départ

| Élément | Valeur |
|---|---|
| HEAD de départ (`confidence-cli/final-review`) | `5ab687353d3130f3c4c1bcf9b3740702f36d2f50` |
| HEAD distant `origin/a4-arena` | `5ab687353d3130f3c4c1bcf9b3740702f36d2f50` |
| Commit initial `85870ac` | présent dans l'historique de `origin/a4-arena` (`git merge-base --is-ancestor 85870ac origin/a4-arena` → vrai) |
| Worktrees / modifications préexistantes | Dépôt principal sur `confidence-cli/final-review`. Fichiers `cli.py` et `tests/test_cli.py` déjà modifiés (travail de cette mission interrompu précédemment). Fichiers indexés sans rapport (`reports/generator.py`, `reports/templates/report.html`, `tests/test_reports.py`) laissés intacts, non inclus dans les commits. |

### Contenu du commit initial `85870ac`

```
85870ac feat(cli): add confidence column to findings tables
 cli.py            |  4 ++++
 tests/test_cli.py | 54 ++++++++++++++++++++++++++++++++++++++++++++++++------
```

- `_render_findings_table` : ajout de `table.add_column("Confidence")` et de `f.confidence.name` après `Severity`.
- `_render_security_block` : même ajout.

## 2. Contre-revue de l'implémentation

| Point vérifié | Verdict |
|---|---|
| 1. Colonne `Confidence` présente dans les deux tables | ✓ `_render_findings_table` et `_render_security_block` |
| 2. Chaque ligne affiche la valeur réelle de `Finding.confidence` | ✓ `f.confidence.name` dans le tuple de ligne |
| 3. Les trois états `CONFIRMED`, `PROBABLE`, `POSSIBLE` sont rendus | ✓ vérifié sur la sortie réelle |
| 4. Aucun recalcul ni déduction depuis la sévérité | ✓ aucune logique dans les renderers, lecture directe de l'objet |
| 5. Ordre des colonnes et lisibilité | ✓ `Confidence` reste juste après `Severity` dans les deux tables |
| 6. Identifiants et autres colonnes corrects | ✓ `format_finding_id`, `Module`, cible/port, `Service`, `Status`, `Score` inchangés |
| 7. Deux chemins de restitution (table plate et table groupée par machine) | ✓ testés par rendu réel |

Aucun défaut fonctionnel dans l'implémentation de `85870ac`.

## 3. Défauts détectés

1. **Tests insuffisants (bloquant pour la vérification)**
   - `test_flat_findings_table_shows_confidence_column` mockait `_render_grouped_findings` et `_render_findings_table` et ne lisait que les attributs `confidence` des objets transmis. Il ne prouvait pas l'affichage réel.
   - `test_security_block_shows_confidence_column` ne vérifiait que la présence des mots `CONFIRMED` et `POSSIBLE` dans la sortie, sans associer les valeurs aux bons Findings ni vérifier l'en-tête.
2. **Troncature de la colonne `Confidence` à 80 colonnes (défaut d'affichage réel)**
   - Sans `no_wrap`, Rich comprimait la colonne et affichait `Confid…`, `CONFIR…`, `PROBAB…`, `POSSIB…`. Les trois niveaux n'étaient plus lisibles. Reproduction confirmée par rendu d'une `Table` identique avec `no_wrap=False` à `width=80`.

## 4. Corrections appliquées

- `cli.py`
  - `no_wrap=True` sur `Confidence` et `Module` dans `_render_findings_table`.
  - `no_wrap=True` sur `Confidence` et `Module` dans `_render_security_block`.
  - Aucun autre changement. Contrat `Finding`, enum `Confidence`, scoring, `_is_inventory_observation()` et comportement T21 non modifiés.
- `tests/test_cli.py`
  - Ajout de `_capture_rendering()` : rendu avec un vrai `Console` Rich dans un `StringIO` (largeur réglable, sans couleurs).
  - Ajout de `_assert_confidence_rows()` : vérifie que chaque Finding a exactement une ligne, que cette ligne porte sa propre valeur `confidence.name` et aucune des deux autres valeurs.
  - `test_flat_findings_table_shows_confidence_column` réécrit : appel direct de `_render_findings_table` via un vrai rendu à 80 colonnes, vérification de l'en-tête `Confidence` non tronqué et des trois lignes.
  - `test_security_block_shows_confidence_column` réécrit : rendu réel de `netlab findings list` avec `core.logger._console` remplacé par un `Console` sur `StringIO` à 80 colonnes, vérification de l'en-tête et des trois lignes.
  - Les quatre assertions d'ID à `[:7]` de T21 restent inchangées.

## 5. Exemples de sortie réelle

Rendu à 80 colonnes, console sans couleurs.

### Table plate (`_render_findings_table`)

```
                               Findings (3 total)
╭─────────┬────────┬────────────┬──────────┬─────────┬────────┬────────┬───────╮
│ ID      │ Sever… │ Confidence │ Module   │ Target  │ Servi… │ Status │ Score │
├─────────┼────────┼────────────┼──────────┼─────────┼────────┼────────┼───────┤
│ FD-AAA… │ high   │ CONFIRMED  │ tcp_scan │ 192.16… │ smb    │ open   │ —     │
│ FD-BBB… │ high   │ PROBABLE   │ tcp_scan │ 192.16… │ smb    │ open   │ —     │
│ FD-CCC… │ high   │ POSSIBLE   │ tcp_scan │ 192.16… │ smb    │ open   │ —     │
╰─────────┴────────┴────────────┴──────────┴─────────┴────────┴────────┴───────╯
```

### Table groupée (`_render_security_block`, via `_render_grouped_findings`)

```
───────────────────────────────── 192.168.1.1 ──────────────────────────────────
Security Findings (3)
╭──────────┬─────────┬────────────┬──────────┬──────┬─────────┬────────┬───────╮
│ ID       │ Severi… │ Confidence │ Module   │ Port │ Service │ Status │ Score │
├──────────┼─────────┼────────────┼──────────┼──────┼─────────┼────────┼───────┤
│ FD-AAAA… │ high    │ CONFIRMED  │ tcp_scan │ 22   │ smb     │ open   │ —     │
│ FD-BBBB… │ high    │ PROBABLE   │ tcp_scan │ 80   │ smb     │ open   │ —     │
│ FD-CCCC… │ high    │ POSSIBLE   │ tcp_scan │ 443  │ smb     │ open   │ —     │
╰──────────┴─────────┴────────────┴──────────┴──────┴─────────┴────────┴───────╯
Inventory Observations (0)
  No inventory observation recorded for this machine.
```

À 60 colonnes, `Confidence` et ses trois valeurs restent entières dans les deux tables ; les autres colonnes se compriment.

## 6. Tests exécutés

| Commande | Résultat |
|---|---|
| `venv/bin/python -m pytest tests/test_cli.py -q --tb=short` | `108 passed in 273.66s` (exit 0) |
| `venv/bin/python -m pytest tests/test_cli.py -q --tb=short -k "confidence or Confidence or FindingsList or findings_list" -v` | `14 passed, 94 deselected in 19.08s` (exit 0) |
| `git diff --check` | aucune erreur (exit 0) |

Non-régression couverte par la suite `tests/test_cli.py` complète : groupement T21 (`TestFindingsListGroupedByMachine`), séparation Security Findings / Inventory Observations, IDs, tri par sévérité, erreurs base de données.

## 7. Fichiers modifiés

- `cli.py`
- `tests/test_cli.py`
- `docs/IMPLEMENTATION-TRACKING.md`
- `agent-exchange/confidence-cli/CONFIDENCE-CLI-FINAL-REVIEW.md` (créé)

## 8. Commits et push

- Commit : `fix(cli): prevent confidence truncation and verify rendered confidence tables` sur `confidence-cli/final-review`.
- Push : branche `confidence-cli/final-review` poussée vers `origin`. Aucune fusion dans `a4-arena` ni dans `main`.

## 9. Limites

- Le verdict `PASS` porte sur l'implémentation et les tests de restitution des Findings. L'acceptation du ticket reste une décision propriétaire.
- Aucun test sur un vrai terminal interactif ; les rendus sont capturés via `rich.console.Console` sur `StringIO` à 100, 80 et 60 colonnes.
