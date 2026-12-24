# SCO-02 — Diagnostic du global risk score (Findings `severity = INFO`, `confidence = CONFIRMED`)

**Verdict :** DIAGNOSTIC COMPLETE  
**Agent :** Build (ne pas interrompre Kiro)  
**Dépôt :** `GedeonTch/sentinelX`  
**Branche de référence :** `origin/a4-arena` (HEAD `b7add93`)  
**Branche de travail :** `sco-02/diagnostic-01`  
**Livrable :** `agent-exchange/sco-02/SCO-02-DIAGNOSTIC-01-REPORT.md`  
**Date :** 2026-12-25  
**Base du diagnostic :** travail en lecture seule, aucun changement de code / test / configuration, suite générale non relancée.

---

## 1. Objectif

Diagnostiquer le comportement actuel du **global risk score** concernant les Findings ayant `severity = INFO` et `confidence = CONFIRMED` (le ticket SCO-02 porte sur leur inclusion dans le calcul du score global). Établir précisément ce que fait le code, vérifier la conformité au contrat documenté, et préparer la décision propriétaire **DEC-07** sans la prendre à la place du propriétaire.

---

## 2. Constat terminologique important (status vs confidence)

Dans le modèle SentinelX (`core/finding.py`), il existe **deux enums distincts** :

| Champ | Enum | Valeurs | Rôle |
|---|---|---|---|
| `status` | `FindingStatus` | `OPEN`, `VERIFIED`, `REMEDIATED`, `ACCEPTED` | Cycle de vie du finding |
| `confidence` | `Confidence` | `CONFIRMED` (1.00), `PROBABLE` (0.85), `POSSIBLE` (0.60) | Niveau de confiance |

Il n'existe **pas** de `status = CONFIRMED` dans le code. `CONFIRMED` est une valeur de `Confidence`. Le cas visé par SCO-02 correspond donc concrètement à :

- `severity = Severity.INFO`
- `confidence = Confidence.CONFIRMED` (1.00)
- `status = FindingStatus.OPEN` (un finding actif, non vérifié/remédié/accepté)

Ce diagnostic utilise cette sémantique réelle du code.

---

## 3. Sources consultées

- `AGENTS.md` (protocole et restrictions)
- `docs/MASTER-REFERENCE.md` (règle « ZERO calcul risk_score hors core/risk_scorer.py » ; index DEC-07 §5bis lié à SCO-02)
- `docs/project-reference/roadmap-v2.2-final/docs-proposees/PLAN-tickets-global.md` (ticket SCO-02 §4.4 ; DEC-07 §3)
- `core/finding.py` — contrat central `Finding`
- `core/risk_scorer.py` — seul calculateur de `risk_score` et du `get_global_score`
- `reports/generator.py` — indicateurs HTML (`_compute_worst_current_threat`, `_compute_main_open_problems`, `_compute_priority_target`, `_count_by_severity`, `_compute_highest_severity`)
- `tests/test_risk_scorer.py` — tests existants de scoring
- Test ciblé exécuté : `/tmp/opencode/sco_02_global_score_check.py` (pas de modification du dépôt)

---

## 4. Tracé du chemin des Findings (création → global risk score)

### 4.1 Création / enrichissement
- `detect/service_detection.py` renseigne `cvss_score`, `severity`, `confidence` via l'enrichissement CVE ; **ne calcule jamais `risk_score`** (l.19 : « ZERO risk_score calculation — that stays in core/risk_scorer.py »).
- `core/finding.py` : `risk_score: Optional[float] = None` à l'origine (l.203), set exclusivement par `core/risk_scorer.py`.

### 4.2 Calcul du score unitaire — `core/risk_scorer.py`
| Fonction | Ligne | Rôle pour un Finding INFO+CONFIRMED+OPEN |
|---|---|---|
| `calculate_score()` | 109 | Base = sévérité INFO → 5 (car pas de `cvss_score`) ; × confidence 1.00 × exposure 1.00 = **5.0** |
| `score_findings()` | 177 | Attribue `risk_score = 5.0` (nouvel objet, original non muté) ; n'exclut pas l'INFO |
| `is_inventory_observation()` | 104 | Vrai uniquement pour `module == "device_fingerprint"` ; un `tcp_scan` INFO n'est pas inventory |

### 4.3 Score global — `core/risk_scorer.py`
| Fonction | Ligne | Filtres appliqués | Résultat pour INFO+CONFIRMED+OPEN |
|---|---|---|---|
| `get_global_score()` | 207 | `status == OPEN` ✓ ; `risk_score is not None` ✓ ; `confidence >= 0.7` (CONFIRMED=1.00) ✓ ; `not inventory` ✓ | **INCLUS**, score 5.0 |

### 4.4 Indicateurs de rapport — `reports/generator.py`
| Fonction | Ligne | Comportement pour INFO+CONFIRMED+OPEN |
|---|---|---|
| `_compute_worst_current_threat()` | 321 | Filtre status open + pas inventory + risk_score not None → **inclus** (5.0) |
| `_compute_main_open_problems()` | 620 | Trie les open par `risk_score` desc → **inclus** dans le top des problèmes ouverts |
| `_compute_priority_target()` | 605 | IP du plus haut `risk_score` parmi open scorés → peut désigner une IP dont le seul finding est INFO (5.0) |
| `_count_by_severity()` | 312 | Compte l'INFO parmi les open security findings |
| `_compute_highest_severity()` | 587 | Retourne INFO si c'est la plus haute sévérité présente |

**Où `severity` est interprété :** `calculate_score()` l.136-141 (base via `_CONFIG["base_severity"][severity.value]` quand pas de `cvss_score`), et `_compute_highest_severity()` / `_count_by_severity()` dans `generator.py`.
**Où `status` est interprété :** `get_global_score()` l.226 (`f.status == FindingStatus.OPEN`), `_compute_worst_current_threat()` l.323-324, et les tris de `generator.py`.
**Où `confidence` est interprété :** `get_global_score()` l.228 (`float(f.confidence) >= 0.7`), et `calculate_score()` l.146-149 (facteur de confiance).

---

## 5. Comportement exact actuel (résultats des tests ciblés)

Test exécuté avec `severity=INFO`, `confidence=CONFIRMED`, `status=OPEN`, `module=tcp_scan`, pas de `cvss_score`, exposure INTERNAL :

| # | Cas | Résultat obtenu | Interprétation |
|---|---|---|---|
| 1 | `calculate_score()` | `5.0` | base INFO=5 × 1.00 × 1.00 |
| 2 | `score_findings()` → `risk_score` | `5.0` (original non muté : `None`) | score attribué |
| 3 | `get_global_score([INFO seul])` | **`5.0`** | **INCLUS** dans le score global |
| 4 | `get_global_score([HIGH=70, INFO=5])` | `70.0` | le max gagne ; l'INFO est présent mais ne tire pas le max vers le haut |
| 5 | `get_global_score([INFO+CONFIRMED+VERIFIED])` | `None` | exclu car `status != OPEN` |
| 6 | `get_global_score([INFO+POSSIBLE+OPEN])` | `None` | exclu car `confidence < 0.7` |
| 7 | `get_global_score([INFO+CONFIRMED+OPEN tcp_scan, inventory])` | `5.0` | l'inventaire est ignoré, l'INFO tcp_scan reste inclus |

**Constat :** un Finding `severity=INFO`, `confidence=CONFIRMED`, `status=OPEN` est **inclus** dans le calcul du global risk score, avec une valeur de 5.0 (le plancher de la sévérité INFO).

---

## 6. Conformité au contrat documenté

**Oui, le comportement est conforme au contrat documenté actuel.**

- La docstring de `get_global_score()` (`core/risk_scorer.py` l.208-215) indique : *« Global score = highest risk_score among all OPEN findings with confidence >= 0.7 (i.e. CONFIRMED or PROBABLE) »*. Un finding INFO+CONFIRMED+OPEN remplit toutes ces conditions, donc il est inclus conformément à ce contrat.
- Aucun document ne stipule d'exclure spécifiquement la sévérité INFO du score global.
- La règle « ZERO calcul risk_score hors core/risk_scorer.py » est respectée : tout le calcul est centralisé dans `core/risk_scorer.py`.

**Néanmoins**, l'inclusion d'un finding INFO (score plancher 5.0) signifie qu'un réseau ne présentant que des observations mineures INFO affiche un global score de **5.0** (non nul), ce qui peut être interprété à tort comme un risque effectif alors qu'aucune vulnérabilité significative n'a été détectée.

---

## 7. Cohérence entre les différents calculs de risque

**Oui, le comportement est cohérent** : tous les chemins de calcul incluent les Findings INFO+CONFIRMED+OPEN. Il n'existe aucun chemin qui les exclut spécifiquement.

- `core/risk_scorer.py:get_global_score()` → inclus (5.0)
- `reports/generator.py:_compute_worst_current_threat()` → inclus (5.0)
- `reports/generator.py:_compute_main_open_problems()` → inclus (top problèmes ouverts)
- `reports/generator.py:_compute_priority_target()` → inclus (peut désigner l'IP comme prioritaire)
- `reports/generator.py:_count_by_severity()` / `_compute_highest_severity()` → l'INFO compte et peut être la sévérité la plus haute affichée

Il n'y a donc pas d'incohérence entre le calcul du score global (risk_scorer) et les indicateurs de rapport (generator) : tous traitent l'INFO+CONFIRMED+OPEN de la même manière (inclusion).

---

## 8. Cas de tests existants et cas non couverts

### Tests existants (`tests/test_risk_scorer.py`)
- `test_case_7_info_finding_probable_external` (l.189-200) : vérifie `calculate_score` pour INFO+PROBABLE+EXTERNAL = 4.89, **mais pas `get_global_score`**.
- `test_score_is_always_positive` (l.218-224) : vérifie `calculate_score` > 0 pour INFO+POSSIBLE+INTERNAL, **pas le global score**.
- `test_global_score_is_worst_open_finding` (l.318-327) : utilise des sévérités LOW/CRITICAL/MEDIUM, **pas INFO**.
- Aucun test ne vérifie explicitement l'inclusion ou l'exclusion d'un Finding `severity=INFO` dans `get_global_score`.

### Cas non couverts (identifiés)
1. `get_global_score` avec un **seul** Finding `INFO+CONFIRMED+OPEN` → attendu 5.0 (non couvert).
2. Vérification explicite qu'un Finding `severity=INFO` contribue au score global (ou devrait en être exclu) → non couvert.
3. Interaction INFO + findings plus graves sur `get_global_score` (max) → partiellement couvert par le principe « worst case », mais pas avec INFO en particulier.
4. Cohérence entre `get_global_score` (risk_scorer) et `_compute_worst_current_threat` (generator) pour un finding INFO isolé → non couvert par un test commun.

---

## 9. Effet d'inclure ou d'exclure les Findings `INFO + CONFIRMED`

| Option | Effet sur le score global | Conséquence fonctionnelle |
|---|---|---|
| **Inclure (statut quo actuel)** | Un réseau avec seulement des observations INFO affiche un score de **5.0** (non nul). Mélangé avec des findings plus graves, l'INFO ne change pas le max (worst case). | Un score de 5.0 peut être interprété à tort comme un risque effectif alors qu'il s'agit d'une simple observation d'information. Le rapport affiche un « Worst Current Threat » non nul sans vulnérabilité significative. |
| **Exclure (severity == INFO)** | Un réseau avec seulement des observations INFO affiche un score de **None** (aucun risque significatif). Mélangé avec des findings plus graves, aucun changement (l'INFO ne tirait déjà pas le max vers le haut). | Le score global reflète uniquement les faiblesses de sécurité réelles (LOW et plus). Mieux aligné avec la sémantique « INFO = observation d'information, pas une vulnérabilité ». |
| **Exclure uniquement si c'est le seul type de finding** | Comportement hybride complexe. | Difficile à documenter et à tester ; incohérent avec le principe « never an average / worst case ». Déconseillé. |

---

## 10. Options possibles pour DEC-07 (à soumettre au propriétaire)

**DEC-07** est identifié dans `docs/MASTER-REFERENCE.md` §5bis et `PLAN-tickets-global.md` §3 comme la décision liée à SCO-02 (« Port `info` ouvert dans le score global », recommandation actuelle : « non, comme `device_fingerprint` (inventaire) »).

| Option | Décision | Modification nécessaire | Conséquence sur le score global |
|---|---|---|---|
| **A — Maintenir l'inclusion** (statut quo) | Conserver le comportement actuel : INFO+CONFIRMED+OPEN inclus (score 5.0). | Aucune. | Score de 5.0 pour un réseau ne contenant que des observations INFO. |
| **B — Exclure la sévérité INFO du score global** | Exclure explicitement `severity == INFO` de `get_global_score()` (et des indicateurs cohérents de `generator.py`). | Modifier `core/risk_scorer.py:get_global_score()` (ajouter un filtre `f.severity != Severity.INFO`) et vérifier la cohérence avec `_compute_worst_current_threat()` dans `reports/generator.py`. Un test ciblé devrait être ajouté. | Score = `None` si seuls des INFO existent ; aucun changement quand des findings plus graves sont présents (worst case inchangé). |
| **C — Exclure INFO uniquement quand isolé** | Comportement hybride. | Modification complexe de `get_global_score()` ; logique difficile à maintenir. | Déconseillé : incohérent avec le contrat « worst case, never an average ». |

**Décision propriétaire nécessaire :** avant toute implémentation, le propriétaire doit trancher entre l'option A (statut quo, conforme au contrat actuel) et l'option B (exclure INFO, plus aligné avec la sémantique « observation d'information »). Ce diagnostic ne prend pas cette décision à sa place.

---

## 11. Preuves (fichiers, fonctions, lignes)

| Preuve | Fichier | Fonction / ligne |
|---|---|---|
| Contrat `risk_score` exclusif à `risk_scorer.py` | `core/risk_scorer.py` | l.6, l.35 (docstring) |
| `risk_score` jamais calculé dans `Finding` | `core/finding.py` | l.11, l.202-203 |
| Enrichissement CVE ne touche pas à `risk_score` | `detect/service_detection.py` | l.19, l.575 (commentaire) |
| Score unitaire INFO → base 5 | `core/risk_scorer.py` | l.136-141 |
| Filtre global (OPEN, conf >= 0.7, pas inventory) | `core/risk_scorer.py` | l.223-230 (`get_global_score`) |
| Incohérence terminologique status/confidence | `core/finding.py` | l.53-70 (`Confidence`), l.85-98 (`FindingStatus`) |
| Indicateur HTML cohérent (inclus) | `reports/generator.py` | l.321-330 (`_compute_worst_current_threat`) |
| Test ciblé exécuté (résultats §5) | `/tmp/opencode/sco_02_global_score_check.py` | — (hors dépôt, lecture seule) |
| Tests existants non couverts | `tests/test_risk_scorer.py` | l.189-200, l.318-327 (pas de cas INFO isolé sur global score) |

---

## 12. Restrictions respectées

- Aucune modification de code, test ou configuration. ✅
- Aucune modification des règles de scoring. ✅
- Décision DEC-07 **non prise** (options présentées, décision réservée au propriétaire). ✅
- Aucun merge vers `a4-arena` ou `main` (branche `sco-02/diagnostic-01` créée sur `origin/a4-arena`, travail dans worktree séparé). ✅
- Aucune modification des données Shared Memory pour contourner une erreur de métadonnées. ✅ (aucun checkpoint écrit)
- Une seule passe de diagnostic ; pas de boucle de vérification. ✅

---

## 13. Conclusion et proposition de DEC-07

**Le comportement actuel est établi et conforme au contrat documenté :** les Findings `severity=INFO`, `confidence=CONFIRMED`, `status=OPEN` sont **inclus** dans le calcul du global risk score, avec un score de 5.0 (plancher INFO). Le comportement est cohérent entre `core/risk_scorer.py:get_global_score()` et les indicateurs de `reports/generator.py`.

**Proposition de décision DEC-07 (à valider par le propriétaire, non appliquée ici) :**

> Exclure les Findings de sévérité `INFO` du calcul du score global réseau (`get_global_score` et indicateurs cohérents dans `reports/generator.py`), de sorte qu'un réseau ne présentant que des observations d'information affiche un score global de `None` (aucun risque significatif) plutôt que 5.0. Conserver l'inclusion des sévérités LOW et supérieures.

Si le propriétaire préfère le statu quo, l'option A (maintenir l'inclusion, conforme au contrat actuel) reste valide sans modification de code.

Le diagnostic est **DIAGNOSTIC COMPLETE**. Le rapport est prêt à être commité et poussé sur la branche `sco-02/diagnostic-01` (rapport uniquement).
