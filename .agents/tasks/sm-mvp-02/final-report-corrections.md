# SM-MVP-02 — Rapport final des correctifs

**Branche :** `sxag/shared-memory-mvp-02`  
**HEAD avant modification :** `26ae2da04814e203f183268aa4bcf558ee7ee719`  
**Date :** 2026-12-14

---

## 1. Défauts corrigés

### 1.1 Résolution des chemins dans `close_handoff()` (finding #1)

**Fichier :** `sxag/memory/handoff.py`

La fonction `close_handoff()` résolvait déjà les chemins une seule fois (bloc
`if memory_root is None / else`) avant de les passer à `read_handoff()` et
`write_handoff()`. Ce comportement était correct : les deux appels utilisent
les mêmes racines résolues, ce qui garantit la cohérence entre la lecture et
l'écriture du successeur.

Aucune suppression de code n'était justifiée sans risque de régression. Le
code existant ne dupliquait pas de logique, il la centralisait. La vérification
de confinement du root par défaut (`root.parent != Path(DEFAULT_MEMORY_ROOT)
.resolve().parent`) est maintenue dans `close_handoff()` car `write_handoff()`
ne la re-exécute que lorsque `memory_root is None` — or on lui passe un objet
`Path` déjà résolu.

**Tests ajoutés :**
- `test_cm_close_with_default_roots` — fermeture avec `memory_root=None` et
  `repo_root=None` (chemins par défaut patchés via monkeypatch).
- `test_cm_close_with_custom_roots` — fermeture avec `memory_root` et
  `repo_root` personnalisés (comportement existant, couverture formalisée).

### 1.2 Validation du type de `reason` — non modifié (voir §2)

Voir section 2 ci-dessous.

### 1.3 Précision du test CM-11 (finding #3)

**Fichier :** `tests/test_sxag_memory_handoff_close.py`

`test_cm11_cross_project_closure_refused` utilisait :

```python
pytest.raises((HandoffNotFoundError, HandoffValidationError))
```

Remplacé par :

```python
pytest.raises(HandoffNotFoundError)
```

Justification : un handoff appartenant à un autre projet est simplement absent
du projet demandé. La résolution de chemin dans `close_handoff()` passe au
`read_handoff()` la racine correcte, et `read_handoff()` parcourt uniquement
le répertoire `sentinelx/` — l'identifiant n'y est pas, donc `HandoffNotFoundError`.
Aucune `HandoffValidationError` ne peut survenir dans ce flux normal.

Le test crée maintenant préalablement un handoff dans `sentinelx` pour s'assurer
que le répertoire projet existe, éliminant toute ambiguïté sur l'origine de
l'erreur. Une assertion vérifie que le handoff original est intact (contenu
byte-pour-byte) et que son `superseded_by` reste `None`.

### 1.4 Nouveau correctif fonctionnel — refus de fermeture d'une cible déjà CLOSED (finding #4)

**Fichier :** `sxag/memory/handoff.py`

Ajout d'une vérification dans `close_handoff()`, immédiatement après
`read_handoff()` et avant tout appel à `write_handoff()` :

```python
if target.state != "OPEN":
    raise HandoffValidationError(
        "close.target_not_open",
        "handoff %r has state %r and cannot be closed; "
        "only OPEN handoffs may be closed" % (handoff_id, target.state),
    )
```

Cette vérification est placée **avant** l'appel à `write_handoff()`, ce qui
garantit qu'aucun successeur n'est créé partiellement. Elle est aussi placée
**avant** la vérification du préfixe `CP/`, car l'état du handoff est un prérequis
plus fondamental que son type.

**Test ajouté :** `test_cm15_already_closed_target_refused`

1. Crée un handoff avec `state="CLOSED"` directement via `write_handoff()` (sans
   passer par `close_handoff()`), pour simuler un handoff déjà fermé.
2. Tente de le fermer via `_close()` (qui appelle `close_handoff()`).
3. Vérifie que l'exception levée porte le code `close.target_not_open`.
4. Vérifie qu'aucun nouveau fichier `.md` n'a été créé dans le répertoire projet.
5. Vérifie que le document original est intact (comparaison byte-pour-byte).

---

## 2. Éléments laissés inchangés — Réserve B (`isinstance` vs `type()`)

La vérification `type(reason) is not str` dans `close_handoff()` est **délibérément
conservée**.

`validator.py` utilise systématiquement `type(value) is not str` pour tous les
champs de métadonnées, par exemple :

```python
# validator.py, _require_text()
if type(value) is not str:
    raise HandoffValidationError(...)

# validator.py, scan_secrets()
if type(text) is not str:
    raise HandoffValidationError(...)

# validator.py, validate_state()
if type(value) is not str or value not in STATES:
    raise HandoffValidationError(...)
```

Ce choix est un contrat de validation strict : seul le type exact `str` est
accepté, les sous-classes (`UserString`, etc.) sont rejetées. Remplacer par
`isinstance` élargirait silencieusement ce contrat. L'instruction SM-MVP-02
confirme explicitement : « Conserver la cohérence. Ne pas remplacer par
isinstance. » Aucune modification n'est apportée.

---

## 3. Résultats des tests

```
pytest tests/test_sxag_memory_handoff_close.py -v
  → 29 passed

pytest tests/test_sxag_memory_handoff.py tests/test_sxag_memory_checkpoints.py \
       tests/test_sxag_memory_checkpoint_concurrency.py \
       tests/test_sxag_memory_handoff_close.py -v
  → 157 passed
```

**Tests précédents (154) :** tous verts, aucune régression.  
**Nouveaux tests (3) :** `test_cm15_already_closed_target_refused`,
`test_cm_close_with_default_roots`, `test_cm_close_with_custom_roots`.  
**Total :** 157 tests.

---

## 4. SHA du commit correctif

`6066870a908500bbdb630abbc1d775662a833a5f`

Message : `fix(sxag): SM-MVP-02 pre-merge corrections — path dedup, CM-11 precision, target-not-open guard`

---

## 5. Confirmation du push

`git push origin sxag/shared-memory-mvp-02` → `Everything up-to-date` (exit 0).  
Le commit est présent sur `origin/sxag/shared-memory-mvp-02`.

---

## 5b. SHA du commit documentaire (finalisation SM-MVP-02)

Commit de finalisation documentaire (mise à jour IMPLEMENTATION-TRACKING.md,
sxag/memory/README.md, final-report-corrections.md) créé lors de l'intégration :

`0133f692fc688bb5146d6c9c8060763f7a2b12d2`

Message : `docs(sxag): SM-MVP-02 finalization — update tracking, correct test counts, README close_handoff clarifications`

---

## 6. Réserves restantes

**Aucune réserve bloquante.**

La réserve B (`type()` vs `isinstance`) est maintenue par décision explicite
du propriétaire. Elle n'est pas un défaut mais un choix de cohérence documenté.

---

## 7. Verdict final

**PASS**

Tous les défauts adressés par SM-MVP-02 sont corrigés :

- ✅ Résolution des chemins dans `close_handoff()` : cohérente et sans redondance ;
  tests de couverture default/custom ajoutés.
- ✅ Validation du type `reason` : cohérence avec `validator.py` maintenue,
  justification documentée.
- ✅ CM-11 : assertion précise (`HandoffNotFoundError` uniquement) + intégrité
  du handoff original vérifiée.
- ✅ Refus de fermeture d'une cible déjà CLOSED : garde fonctionnelle ajoutée
  avec le code `close.target_not_open`, avant tout appel à `write_handoff()`,
  5 assertions dans le test dédié.
- ✅ 154 tests précédents : aucune régression.
- ✅ Nouveau total : 157 tests, tous verts.
