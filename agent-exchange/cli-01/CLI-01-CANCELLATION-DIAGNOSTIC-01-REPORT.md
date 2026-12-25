# CLI-01-CANCELLATION-DIAGNOSTIC-01 REPORT

## 1. Vue d'ensemble de la mission

| Champ | Valeur |
|-------|--------|
| ID | CLI-01-CANCELLATION-DIAGNOSTIC-01 |
| Dépôt | GedeonTch/sentinelX |
| Branche | `cli-01/cancellation-diagnostic-01` |
| Base | HEAD réel de `origin/a4-arena` = `b7add939ec5583292e8a87c4f56a82bb651ba794` |
| Type | Diagnostic READ-ONLY |
| Livrable | Ce rapport uniquement (aucun code implémenté) |
| Verdict attendu | Proposition de contrat prête pour décision propriétaire |

**Restrictions respectées :** aucune modification de `cli.py`, des modules SMB (`detect/smb_enum.py`) ou des tests. Aucune fusion vers `a4-arena` ou `main`. L'ancienne branche `cli-01/impl` a été inspectée (historique vérifié) mais n'a pas été réutilisée.

## 2. Problématique

Après `SMB enumeration cancelled`, la CLI peut afficher `No SMB findings`, parce que `run_smb_enum()` retourne `[]` dans les deux situations (annulation et énumération terminée sans résultat). L'information d'annulation serait perdue, rendant indistinguibles l'annulation utilisateur et l'absence de résultat.

## 3. Comportement actuel dans le code (preuves)

### 3.1 `detect/smb_enum.py` — `run_smb_enum()` conserve un contrat à trois états

`run_smb_enum(target_ip, session_id) -> Optional[List[Finding]]` (détect/smb_enum.py:138) documente et retourne explicitement trois états distincts :

| Retour | Signification | Message affiché |
|--------|---------------|-----------------|
| `None` | Échec / impossible de démarrer (outil absent, timeout, sortie non-nulle, export illisible) | rouge explicite via `_report_failure()` / `display` |
| `[]` | Énumération terminée avec succès, aucun Finding | `[yellow]Analyse SMB terminée — aucun partage ou information de domaine...[/yellow]` |
| `List[Finding]` | Énumération avec résultat(s) | `[green]Analyse SMB terminée — N résultat(s).[/green]` |

Le module ne **demande jamais de confirmation** (docstring : "The caller is responsible for obtaining user confirmation... This function never asks for confirmation itself."). Il n'y a aucun `typer.confirm` dans `detect/smb_enum.py`.

La fonction de commodité `smb_enum()` (détect/smb_enum.py:110) fait `return run_smb_enum(...) or []` et **écrase délibérément** la distinction `None` vs `[]` pour les appelants qui n'ont pas besoin de différencier échec et absence de résultat (documenté dans sa docstring). C'est le seul point résiduel où l'information d'échec est aplatie, mais il est isolé et documenté.

### 3.2 `cli.py` — `smb_enum_cmd` (option B déjà appliquée)

La confirmation a été déplacée hors du module de détection, à la frontière CLI (`cli.py:578-612`) :

```python
    confirmed = typer.confirm(
        f"[smb_enum] Enumerate SMB shares, users and domain on {target}?"
    )
    if not confirmed:
        display("[yellow]SMB enumeration cancelled.[/yellow]")
        try:
            close_session(session_id, status="cancelled")
        except Exception:
            pass
        return                      # <-- retour anticipé : run_smb_enum() N'EST PAS APPELÉ

    findings = run_smb_enum(target, session_id)

    if findings is None:            # échec distinct
        ...
        return                      # <-- retour anticipé : _render_smb_results() N'EST PAS APPELÉ

    if findings:
        findings = score_findings(findings)
        save_findings(findings)
    close_session(session_id, status="completed")
    _render_smb_results(target, findings, session_id)
```

`_render_smb_results` (cli.py:713) :

```python
def _render_smb_results(target, findings, session_id):
    if not findings:                # [] seulement, succès vide
        display(f"[yellow]No SMB findings for {target}.[/yellow]")
        ...
```

### 3.3 Conclusion sur le comportement actuel

Les trois situations sont **déjà distinguées** dans la sortie CLI de `origin/a4-arena` :

1. **Annulation utilisateur** → `"SMB enumeration cancelled."`, session `cancelled`, `run_smb_enum()` jamais appelé, `_render_smb_results()` jamais appelé.
2. **Échec d'exécution** → message rouge explicite, session `failed`, `_render_smb_results()` jamais appelé.
3. **Énumération réussie sans résultat** → `"No SMB findings for {target}."`, session `completed`.

Le problème rapporté (« après `SMB enumeration cancelled`, la CLI affiche `No SMB findings` ») **ne se reproduit pas** dans le code actuel de `origin/a4-arena`, car l'option B est déjà en place : l'annulation est interceptée avant tout appel à `run_smb_enum()`.

## 4. Fonctions, appels et tests concernés

### Fonctions et appels (production)

| Emplacement | Rôle |
|-------------|------|
| `detect/smb_enum.py:110` `smb_enum()` | Wrapper de commodité ; `run_smb_enum(...) or []` (aplatit `None` → `[]`, documenté) |
| `detect/smb_enum.py:138` `run_smb_enum()` | Cœur de l'énumération ; contrat 3 états (`None` / `[]` / `List[Finding]`) |
| `cli.py:578-588` `smb_enum_cmd` | Confirmation utilisateur (`typer.confirm`) + retour anticipé sur annulation |
| `cli.py:590` | `findings = run_smb_enum(target, session_id)` — unique consommateur direct de `run_smb_enum()` |
| `cli.py:592-597` | Traitement de l'échec (`findings is None`) |
| `cli.py:599-612` | Traitement du succès (vide ou avec résultats) + `_render_smb_results()` |
| `cli.py:713-718` `_render_smb_results()` | Affiche `"No SMB findings for {target}."` quand `findings` est vide |

### Tests concernés (tous passent : 13/13)

- `tests/test_smb_enum.py::TestRunSmbEnumOutcome` — 5 tests : succès avec résultats, succès vide (`[]`), échec (`None`), outil absent, appel direct sans subprocess.
- `tests/test_cli.py::TestSmbEnumCancellation` — 4 tests (option B) : annulation ne lance pas enum4linux-ng, pas de message "No SMB findings" après annulation, énumération vide affiche "No SMB findings", erreur d'exécution distincte du résultat vide.
- `tests/test_cli.py::TestSmbEnumCliOutcomes` — 3 tests : résultats rendus une fois, succès vide affiche le message normal, échec affiche l'erreur rouge et jamais "No SMB findings".

### Suivi documentaire

- `docs/IMPLEMENTATION-TRACKING.md#L886` : entrée CLI-01 statuant le problème comme "non autorisée ; contrat à décider (option A : troisième état ; option B : confirmation déplacée hors `run_smb_enum`)".
- `docs/IMPLEMENTATION-TRACKING.md#L241` mentionne déjà `CLI-01 (confirmation SMB unique côté CLI)`, cohérent avec l'option B appliquée dans le code.

## 5. Où l'information d'annulation est (était) perdue

Dans la conception **avant option B** (si la confirmation résidait à l'intérieur de `run_smb_enum()`) :

- L'annulation utilisateur intervenait à l'intérieur de `run_smb_enum()`.
- Pour rester cohérent avec sa signature `List[Finding]`, l'annulation retournait `[]`.
- `[]` est identique au retour d'une énumération réussie sans résultat → l'information d'annulation est perdue, et la CLI ne peut plus distinguer les deux cas → affiche à tort `"No SMB findings"`.

Dans le code actuel (`origin/a4-arena`), ce point de perte a été éliminé par le déplacement de la confirmation à la frontière CLI (option B). Le seul reste potentiel est le wrapper `smb_enum()` (`or []`), qui aplatit l'échec `None` en `[]`, mais il est réservé aux appelants qui ne veulent pas cette distinction.

## 6. Comparaison des deux options identifiées

| Critère | Option A — troisième état de retour | Option B — confirmation hors de `run_smb_enum()` |
|---------|-------------------------------------|--------------------------------------------------|
| Principe | `run_smb_enum()` retourne un état distinct (échec / vide / succès) via un type dédié ou une valeur sentinelle | La confirmation est gérée par l'appelant (CLI) ; l'annulation n'atteint jamais `run_smb_enum()` |
| Modification de `run_smb_enum()` | Oui (contrat de retour changé) | Non (contrat déjà 3 états conservé) |
| Modification de `cli.py` | Oui (gestion du nouvel état) | Oui (déjà fait : confirmation + retour anticipé) |
| Impact sur `smb_enum()` wrapper | Oui (`or []` à revoir) | Non (inchangé, documenté) |
| Impact sur les tests | Beaucoup de tests à réécrire (nouveau type de retour) | Déjà couverts (TestSmbEnumCancellation, TestRunSmbEnumOutcome) |
| Risque de régression | Élevé (touche le contrat du module de détection et tous ses consommateurs) | Faible (changement localisé à la frontière CLI) |
| État dans `origin/a4-arena` | Non implémenté | Déjà implémenté et vérifié (13/13 tests passent) |

## 7. Impacts sur les consommateurs, les tests, la CLI et les contrats internes

- **Consommateurs de `run_smb_enum()`** : un seul consommateur direct en production (`cli.py:590`), qui gère déjà les trois états. Le wrapper `smb_enum()` est un consommateur indirect qui choisit délibérément d'ignorer la distinction.
- **CLI** : déjà conforme — annulation, échec et succès vide produisent trois sorties distinctes. Aucun changement nécessaire.
- **Tests** : déjà couverts et verts. Aucun test à ajouter pour résoudre l'ambiguïté, sous option B.
- **Contrat interne** : `run_smb_enum()` documente déjà `None` / `[]` / `List[Finding]`. Le contrat est cohérent avec l'implémentation.

## 8. Recommandation

**Option B (confirmation déplacée hors de `run_smb_enum()`)** est l'option la moins risquée et est recommandée :

1. Elle est déjà implémentée dans `origin/a4-arena` (confirmation dans `cli.py::smb_enum_cmd`, retour anticipé sur annulation avant tout appel à `run_smb_enum()`).
2. Elle ne modifie pas le contrat de `run_smb_enum()` (trois états préservés), donc aucun impact sur les consommateurs existants.
3. Elle est localisée à la frontière CLI, ce qui limite la surface de régression.
4. Elle est déjà couverte par les tests (13/13 passent), donc aucune régression fonctionnelle n'est à craindre.

L'option A (troisième état de retour) est plus invasive : elle change le contrat de retour du module de détection, impacte `cli.py`, le wrapper `smb_enum()` et de nombreux tests, pour un bénéfice fonctionnel nul puisque l'option B résout déjà l'ambiguïté.

**Proposition de contrat (pour décision propriétaire) :** ratifier l'option B comme contrat CLI-01, c'est-à-dire : la confirmation utilisateur appartient à la frontière CLI (`cli.py`), jamais à `run_smb_enum()` ; l'annulation retourne avant l'énumération et ne peut jamais produire `"No SMB findings"` ; `run_smb_enum()` conserve son contrat `None` / `[]` / `List[Finding]`. Il est suggéré de mettre à jour `docs/IMPLEMENTATION-TRACKING.md#L886` en conséquence (passer de "contrat à décider" à "option B adoptée").

Ce rapport est purement diagnostique : **aucune implémentation n'est autorisée ni réalisée**.

## 9. Tests nécessaires (déjà existants, non modifiés)

Aucun nouveau test n'est requis sous l'option B. Les tests existants couvrent déjà la distinction :

- `tests/test_cli.py::TestSmbEnumCancellation` (annulation vs message "No SMB findings")
- `tests/test_cli.py::TestSmbEnumCliOutcomes` (succès vide, échec, rendu)
- `tests/test_smb_enum.py::TestRunSmbEnumOutcome` (trois états de `run_smb_enum()`)

Résultat observé lors de ce diagnostic : `pytest -q tests/test_smb_enum.py::TestRunSmbEnumOutcome tests/test_cli.py::TestSmbEnumCancellation tests/test_cli.py::TestSmbEnumCliOutcomes` → **13 passed**.

## 10. Fichiers concernés

- `cli.py` — `smb_enum_cmd` (lignes ~553-612), confirmation et retour anticipé ; `_render_smb_results` (lignes ~713-718) — **non modifié** (READ-ONLY)
- `detect/smb_enum.py` — `run_smb_enum()` (ligne 138), contrat 3 états ; `smb_enum()` wrapper (ligne 110) — **non modifié** (READ-ONLY)
- `tests/test_cli.py` — `TestSmbEnumCancellation`, `TestSmbEnumCliOutcomes` — **non modifiés** (READ-ONLY)
- `tests/test_smb_enum.py` — `TestRunSmbEnumOutcome` — **non modifié** (READ-ONLY)
- `docs/IMPLEMENTATION-TRACKING.md#L886` — entrée CLI-01 (statut à mettre à jour par le propriétaire, non modifié ici)

---

*Rapport généré dans le cadre de la mission CLI-01-CANCELLATION-DIAGNOSTIC-01. Aucune modification de code n'a été effectuée. Le contrat reste à la décision du propriétaire.*
