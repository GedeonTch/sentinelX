# SCO-01 — Validation du libellé « CVSS » vs `risk_score`

**Statut du diagnostic :** NOT REPRODUCED  
**Agent :** Build (ne pas interrompre Kiro)  
**Dépôt :** `GedeonTch/sentinelX`  
**Branche de référence :** `origin/a4-arena` (tête de travail : `feature/scan-modes-01`, devant `origin/a4-arena` de 1 commit)  
**Date :** 2026-12-25  
**Livrable :** `agent-exchange/sco-01/SCO-01-CVSS-LABEL-VALIDATION-01-REPORT.md`

---

## 1. Objectif

Vérifier si l'anomalie SCO-01 existe encore dans SentinelX V1 : une sortie présenterait `risk_score` (score de risque interne calculé par `core/risk_scorer.py`) sous le libellé erroné « CVSS » (réservé au `cvss_score` issu de la correspondance CVE).

Mission : diagnostic ciblé uniquement. Aucun changement de code, aucune modification des rapports existants, aucun merge vers `a4-arena` ou `main`, suite générale de pytest non relancée.

---

## 2. Sources consultées

| Fichier | Rôle dans le diagnostic |
|---|---|
| `AGENTS.md` | Protocole d'exécution et checkpoints obligatoires |
| `docs/MASTER-REFERENCE.md` | Décisions verrouillées, architecture, règle « ZERO calcul risk_score hors core/risk_scorer.py » |
| `docs/project-reference/roadmap-v2.2-final/docs-proposees/PLAN-tickets-global.md` | Ticket SCO-01 (§4.4) et décision ouverte DEC-09 (§3) |
| `core/finding.py` | Contrat central `Finding` : champs `cvss_score` (CVE) et `risk_score` (interne, exclusif à `risk_scorer.py`) |
| `core/risk_scorer.py` | Seul calculateur de `risk_score` ; `cvss_score` n'y est jamais écrit |
| `detect/service_detection.py` | Enrichissement CVE : renseigne `cvss_score`, ne touche pas à `risk_score` |
| `reports/templates/report.html` | Gabarit HTML du rapport |
| `reports/generator.py` | Génération HTML et JSON ; sérialisation des Findings |
| `tests/test_reports.py` | Tests existants sur la distinction `cvss_score` / `risk_score` |
| `tests/test_risk_scorer.py` | Tests existants sur le calcul de `risk_score` |

---

## 3. Méthode

Lecture des sources, puis un **test de rendu ciblé** avec des valeurs volontairement différentes :
- `cvss_score = 5.0` (score CVE)
- `risk_score = 37.5` (score interne)

Le test rend un rapport HTML et un rapport JSON pour un unique Finding `tcp_scan` ouvert, puis vérifie que chaque valeur apparaît sous son propre libellé, et qu'il n'y a pas de croisement (5.0 pas sous « Current risk », 37.5 pas sous « CVSS score »).

Script : `/tmp/opencode/sco_01_render_check.py` (pas de modification du dépôt, suite pytest non lancée).

---

## 4. Preuves et résultats

### 4.1 Sources — code

#### `core/finding.py`
- Ligne 200 : `cvss_score: Optional[float] = None` — score provenant de la correspondance CVE.
- Ligne 203 : `risk_score: Optional[float] = None` — commentaire « set by core/risk_scorer.py ONLY, never here ».
- Ligne 11 (docstring de module) : `risk_score is NEVER calculated here — set by core/risk_scorer.py only`.

#### `core/risk_scorer.py`
- Ligne 6 : « This is the ONLY file that calculates risk_score. »
- Ligne 113 : `risk_score = min(100, base_severity × confidence_factor × exposure_factor)`.
- Le score de base utilise `finding.cvss_score × 10` quand `cvss_score` est connu (lignes 136-137), mais `risk_score` est une métrique distincte de `cvss_score`.

#### `detect/service_detection.py`
- Ligne 19 : « ZERO risk_score calculation — that stays in core/risk_scorer.py ».
- Ligne 500 : `new_cvss = cve_entry.get("cvss_score")` — seul `cvss_score` est renseigné par l'enrichissement CVE.

#### `reports/generator.py`
- Ligne 379 : `payload["current_risk_score"] = finding.risk_score if is_open else None` (JSON).
- Ligne 380 : `payload["risk_scope"] = "current" if is_open else "historical_only"` (JSON).
- `cvss_score` transmis tel quel via `finding.to_dict()` (JSON, ligne 377).

#### `reports/templates/report.html`
- Ligne 941-943 : `Current risk` affiche `{{ "%.1f"|format(f.risk_score) }} / 100`.
- Ligne 948-949 : `CVSS score` affiche `{{ f.cvss_score }}` (uniquement si `f.cvss_score is not none`).

### 4.2 Tests de rendu ciblé (résultats réels)

Fichiers générés dans `/tmp/sco-01-render-*/` (répertoire temporaire, pas de modification du dépôt) :

| Vérification | Résultat |
|---|---|
| `generate_report` renvoie `True` | PASS |
| Libellé « CVSS score » présent dans le HTML | PASS |
| Valeur CVSS `5.0` présente dans le HTML | PASS |
| Libellé « Current risk » présent dans le HTML | PASS |
| Valeur risque `37.5` présente dans le HTML | PASS |
| Bloc HTML `CVSS score` extrait avec la valeur `5.0` | PASS |
| Bloc HTML `Current risk` extrait avec la valeur `37.5 / 100` | PASS |
| `5.0` n'apparaît pas sous « Current risk » | PASS |
| `37.5` n'apparaît pas sous « CVSS score » | PASS |
| JSON `current_risk_score == 37.5` | PASS |
| JSON `cvss_score == 5.0` | PASS |
| JSON `risk_scope == current` | PASS |

Extrait du HTML généré (preuve directe) :

```html
<div class="fk">Current risk</div>
<div class="fv">
  37.5 / 100
</div>
...
<div class="fk">CVSS score</div>
<div class="fv mono">5.0</div>
```

### 4.3 Tests existants couvrant la distinction

- `tests/test_reports.py` :
  - `TestJsonReport.test_json_distinguishes_current_and_historical_state` (l.135-164) : vérifie `current_risk_score` vs `cvss_score` vs `risk_scope` dans le JSON.
  - `TestHtmlReport.test_html_shows_risk_score_when_set` (l.312-321) : affiche le score, rejette « Global Network Risk Score ».
  - `TestHtmlReport.test_html_distinguishes_open_verified_and_inventory` (l.322-341) : distingue états et rejette « Global Network Risk Score ».
  - `TestSection01Indicators.test_seven_indicators_are_visible_in_section_01` (l.1225-1248) : affiche `80.0` sous « Main Open Problems ».
- `tests/test_risk_scorer.py` : 7 cas de référence + invariants de formule, dont `test_cvss_base_takes_priority_over_severity_enum` (l.226-231) qui confirme que `cvss_score` et le score de risque sont des entrées distinctes.

---

## 5. Décision

**NOT REPRODUCED** : aucune sortie ne présente `risk_score` sous le libellé « CVSS ». Le libellé « CVSS » est réservé exclusivement au vrai `cvss_score` (gabarit HTML ligne 949, JSON clé `cvss_score`). Le `risk_score` porte son propre libellé distinct (« Current risk » dans le HTML, `current_risk_score` dans le JSON).

Aucun fichier et aucun chemin n'est concerné par une mauvaise association.

---

## 6. Recommandation de clôture

Conformément à la demande et sans modifier DEC-09 à la place du propriétaire, je recommande :

1. **Clôturer SCO-01 sans modification de code.** L'anomalie n'est plus présente dans l'état actuel de `origin/a4-arena` (le libellé est déjà correct).
2. **Appliquer DEC-09** tel que consigné dans le plan de tickets (§3, table des décisions ouvertes) :
   - conserver le label **CVSS** pour le véritable `cvss_score` ;
   - utiliser **« Score de risque (interne) »** (déjà réalisé via « Current risk » / `current_risk_score`) pour `risk_score` ;
   - ne jamais confondre les deux métriques.

---

## 7. Restrictions respectées

- Diagnostic ciblé uniquement : aucun changement de code, aucune modification des rapports existants.
- DEC-09 n'est pas modifiée (recommandation uniquement, décision réservée au propriétaire).
- SCAN-01 et NETLAB-SCAN-MODES non touchés.
- Aucun merge vers `a4-arena` ou `main`.
- Suite générale de pytest non relancée (uniquement le test de rendu ciblé ci-dessus).

---

## 8. Limite signalée (Shared Memory)

Le protocole de checkpoints AGENTS.md n'a pas pu être écrit : la création d'un checkpoint `START` pour la tâche `sco-01` sur le projet `sentinelx` échoue car l'état existant de Shared Memory contient des métadonnées de projet avec des références de fichiers manquantes (`HandoffValidationError: reference.missing` sur `evidence_refs`). Conformément à AGENTS.md, ces entrées historiques invalides n'ont été ni modifiées ni supprimées. Le diagnostic repose exclusivement sur la lecture des sources et le test de rendu ciblé exécuté.

---

## 9. Conclusion

SCO-01 : **NOT REPRODUCED** → clôture recommandée sans modification de code, sous réserve de l'application de DEC-09 par le propriétaire.
