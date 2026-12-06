# T25 — RAPPORT DE VALIDATION INDÉPENDANTE

**Ticket :** T25 — Multi-host : une confirmation par opération réseau
**Commit livré examiné :** `f87b140147efec3f478a630fe4c5d6da06f66a92` (`fix(scan): one consent per module, Ctrl+C 130, stable host order (T25)`, 2026-10-26)
**Branche / HEAD de validation :** `a4-arena` / `97fe2ca386f3d6f73ef5335d3df145205d9aee39`
**Date :** 2026-12-06
**Validateur :** DeepSeek V4.1 Flash (1017) — Coarena
**Nature :** validation technique en lecture seule. **Ce rapport ne prononce pas l'acceptation du ticket** ; la décision appartient au propriétaire.

**Verdict : `PASS_WITH_RESERVATIONS`**

**Mise à jour 2026-12-06 :** le point bloquant DISCOVER a été corrigé par le commit `34a9149ff6a933a8375965e3e2f0e29f6d624507` et contre-vérifié par Copilot (verdict `CONFORME`). Le verdict final reste `PASS_WITH_RESERVATIONS`, limité par les réserves MOCK/Windows/version vérifiée. Voir §14.

Les deux critères sont satisfaits et démontrés par des assertions réelles. Les réserves portent sur la portée de la validation (mocks, HEAD épinglé, absence de suite générale, point d'interprétation sur le consentement DISCOVER), pas sur un défaut fonctionnel constaté.

---

## 1. Périmètre et méthode

Vérifications effectuées :

1. Préflight Git avant exécution.
2. Lecture du chemin réel `scan` → `_run_pipeline` → `_confirm_batch_scan` dans `cli.py`.
3. Lecture des assertions de `tests/test_scan_confirmations.py`, de la classe `TestScan` de `tests/test_cli.py` et du test modifié de `tests/test_cli_coherence.py`.
4. Exécution **exclusive** des trois commandes autorisées, avec `HOME` temporaire et `umask 022`.
5. Contrôle des empreintes et de l'état Git après exécution.

Aucun fichier de code ou de test n'a été modifié. Aucun commit ni push. La suite générale n'a pas été lancée. `tests/test_sentinel_baseline.py` n'a pas été touché.

---

## 2. Préflight Git — avant exécution

| Élément | Valeur |
|---|---|
| Branche | `a4-arena` |
| HEAD | `97fe2ca386f3d6f73ef5335d3df145205d9aee39` |
| Commit T25 dans HEAD | oui (`git merge-base --is-ancestor f87b140 HEAD` → vrai) |
| `origin/a4-arena` | `818d7b4` ; 0 commit côté origin, 18 côté HEAD (18 commits locaux non poussés) |
| Fichiers modifiés | `agent-exchange/PROJECT-DOCUMENTATION-GOVERNANCE-RESOLUTION-PLAN.md`, `agent-exchange/tool-01/TOOL-01-L3-LOT-2-IMPLEMENTATION-SPEC.md`, `sentinel/README_sentinel_spec.md`, `tests/test_sentinel_baseline.py` |
| Fichiers non suivis | `.vscode/settings.json`, `agent-exchange/ecc-audit/*` (3), `agent-exchange/scan-01/*` (2), `agent-exchange/tool-01/TOOL-01-L3-LOT-2-SPEC-VALIDATION.md`, `agent-exchange/tool-01/TOOL-01-L3-LOT-3-C27-CLARIFICATION.md`, `core/scan_comparability.py`, `tests/test_scan_comparability.py`, `nohup.out` |

Ces modifications et fichiers non suivis sont **préexistants** et appartiennent à d'autres travaux (Sol, Opus, Kiro, ECC) ou à une origine non attribuée. Ils n'ont pas été modifiés.

**Limite préexistante :** `tests/test_sentinel_baseline.py:47` contient `mock_get         _db_path` → `SyntaxError`. La collecte de la suite complète échouerait. Ce fichier n'a pas été réparé, conformément aux restrictions.

---

## 3. Inspection du code — faits observés

### 3.1 Consentement global et découverte

- `cli.py:849` — commande `scan` avec l'option `--yes` / `-y`.
- `cli.py:878-887` — si `--yes` est absent, **un seul** `typer.confirm("Start full scan on …")`. Un refus sort en code 0 sans session ni trafic. Un `Ctrl+C` sort en 130.
- `cli.py:999-1000` — `fingerprint(target, session_id, auto_confirm=True)` : la découverte ne redemande **jamais** de consentement. Le commentaire de code l'explicite : « The global consent (or --yes) already covers discovery: no second prompt. »
- `cli.py:132-139` (test) — découverte vide : aucun prompt TCP/UDP.

### 3.2 TCP — un consentement pour tous les hôtes

- `cli.py:1042-1046` — `tcp_accepted = auto_confirm or _confirm_batch_scan("tcp_scan", active_ips, TCP_PORTS, profile)`.
  - `active_ips` est la liste **complète** des hôtes découverts, triés numériquement.
  - Un seul appel de confirmation pour le module TCP, quel que soit le nombre d'hôtes.
- `cli.py:1058-1061` — pour chaque hôte : `tcp_scan(ip, session_id, profile=profile, auto_confirm=True)`. Aucun prompt par hôte.
- `cli.py:930-942` — `_confirm_batch_scan` affiche la liste des hôtes et pose une seule question `[tcp_scan] Lancer le scan sur ces hôtes … ?`.

### 3.3 UDP — consentement séparé, un par module

- `cli.py:1114-1118` — `udp_accepted = auto_confirm or _confirm_batch_scan("udp_scan", active_ips, UDP_PORTS, profile)`.
- `cli.py:1131` — `udp_scan(ip, session_id, profile=profile, auto_confirm=True)` : aucun prompt par hôte.
- Un refus TCP ne décide pas pour UDP : le consentement UDP est demandé séparément (`cli.py:1114`).

### 3.4 `--yes`

- `cli.py:878` — le consentement global est sauté.
- `cli.py:1043` et `cli.py:1115` — `auto_confirm or …` court-circuite les deux confirmations de module.
- `cli.py:1000`, `1061`, `1131` — les modules reçoivent `auto_confirm=True`.

---

## 4. Critère 1 — Une confirmation par opération réseau, pas par hôte

**Énoncé :** une confirmation par opération réseau (DISCOVER, TCP, UDP), et non une confirmation par hôte.

**Verdict : PASS**

**Preuves :**

| Preuve | Fichier / ligne | Ce qu'elle démontre |
|---|---|---|
| Consentement global unique | `cli.py:878-887` | Une seule confirmation avant la découverte ; refus = arrêt sans trafic. |
| Découverte sans second prompt | `cli.py:999-1000` | `fingerprint(..., auto_confirm=True)` : DISCOVER est couvert par le consentement global. |
| Un batch TCP pour `active_ips` | `cli.py:1042-1046` | Un seul prompt TCP pour toute la liste d'hôtes. |
| Aucun prompt TCP par hôte | `cli.py:1058-1061` | `tcp_scan(..., auto_confirm=True)` dans la boucle. |
| Un batch UDP séparé | `cli.py:1114-1118` | Un seul prompt UDP pour toute la liste. |
| Aucun prompt UDP par hôte | `cli.py:1131` | `udp_scan(..., auto_confirm=True)`. |
| **3 hôtes → exactement 3 prompts** | `tests/test_scan_confirmations.py:107-115` | `len(run.prompts) == 3` ; 1 prompt `tcp_scan`, 1 prompt `udp_scan`, aucun prompt « discovery ». |
| **1 hôte → toujours 3 prompts** | `tests/test_scan_confirmations.py:141-149` | Même flux avec un seul hôte : la confirmation n'est donc pas par hôte. |
| **0 hôte → seul le prompt global** | `tests/test_scan_confirmations.py:132-139` | Aucun prompt TCP/UDP si la découverte ne retourne aucun hôte. |
| Refus TCP → UDP encore proposé | `tests/test_scan_confirmations.py:163-171` | Le refus d'un module ne décide pas pour l'autre. |
| Refus UDP → aucun probe UDP | `tests/test_scan_confirmations.py:173-181` | Les hôtes TCP restent « completed », les UDP « cancelled ». |

**Point d'interprétation documenté :** le consentement DISCOVER n'est pas un prompt dédié. C'est le prompt global « Start full scan on … » qui couvre la découverte, conformément au message du commit (`f87b140` : « Global consent before the scan also covers host discovery: no second prompt. »). Le critère est donc satisfait au sens « une confirmation par opération, pas par hôte » ; si le propriétaire exigeait un prompt DISCOVER distinct, ce serait un changement de comportement, pas un défaut de la livraison actuelle.

---

## 5. Critère 2 — `--yes` supprime toutes les confirmations

**Énoncé :** `--yes` supprime toutes les confirmations interactives.

**Verdict : PASS**

**Preuves :**

| Preuve | Fichier / ligne | Ce qu'elle démontre |
|---|---|---|
| Prompt global sauté | `cli.py:878` | `if not yes:` entoure l'unique `typer.confirm` global. |
| Prompts de module court-circuités | `cli.py:1043`, `cli.py:1115` | `auto_confirm or _confirm_batch_scan(...)` : avec `--yes`, `auto_confirm` est vrai, le batch n'est pas appelé. |
| Modules sans prompt interne | `cli.py:1000`, `1061`, `1131` | `auto_confirm=True` transmis à la découverte, TCP et UDP. |
| **`--yes` → zéro prompt** | `tests/test_scan_confirmations.py:220-228` | `run.prompts == []` ; le lecteur de réponses est vide et lève une erreur si un prompt inattendu survient. |
| Tous les modules reçoivent `auto_confirm=True` | `tests/test_scan_confirmations.py:226-227` | Vérification sur chaque appel TCP et UDP. |
| Hôtes triés également sous `--yes` | `tests/test_scan_confirmations.py:228` | La liste UDP est `["192.0.2.9", "192.0.2.10", "192.0.2.30"]`. |

---

## 6. Commandes exécutées et codes retour

Environnement : `HOME=/tmp/sentinelx-t25-j4B50T` (répertoire temporaire, supprimé après exécution), `umask 022`, branche `a4-arena`, HEAD `97fe2ca`.

| # | Commande exacte | Code retour | Résultat |
|---|---|---|---|
| 1 | `venv/bin/python -m pytest -q tests/test_scan_confirmations.py` | **0** | **14 passed** in 84.81s |
| 2 | `venv/bin/python -m pytest -q tests/test_cli.py -k "TestScan"` | **0** | **36 passed, 72 deselected** in 81.79s |
| 3 | `venv/bin/python -m pytest -q tests/test_cli_coherence.py::test_render_failure_does_not_replace_original` | **0** | **3 passed** in 11.93s |

Aucun échec, aucun skip, aucune erreur de collecte sur ces trois cibles.

---

## 7. Qualité des assertions et lacunes des tests

### 7.1 Assertions jugées solides

- **Comptage exact des prompts** dans `tests/test_scan_confirmations.py:111` : `len(run.prompts) == 3` pour 3 hôtes, et `:146` : 3 prompts pour 1 hôte. C'est la démonstration directe du critère « pas par hôte ».
- **Lecteur de réponses strict** (`tests/test_scan_confirmations.py:65-74`) : si un prompt inattendu apparaît, `next(replies)` lève `AssertionError("unexpected extra prompt")`. Ce n'est pas un simple mock permissif.
- **Chemin réel de la CLI** : `cli.app()` est invoqué avec `sys.argv` reconstruit (`:78-85`) ; `typer.confirm` est enveloppé par un spy qui appelle la vraie fonction (`:76`, `:80-81`), et `visible_prompt_func` est remplacé pour simuler la saisie. La logique de prompt Click est donc réellement exécutée.
- **Découverte réelle, frontière nmap mockée** (`:42-50`) : `fingerprint` s'exécute ; seuls `_run_nmap_ping`, `_parse_active_hosts`, `_run_nmap_os` et `_parse_host` sont remplacés.
- **`--yes`** : `run.prompts == []` avec un itérateur vide qui échoue sur tout prompt inattendu (`:221-225`) — assertion forte.
- **Refus et Ctrl+C** : couverture des sorties 0/130, des outcomes `cancelled`/`completed` et du statut de session `partial` (`:152-217`).

### 7.2 Lacunes et limites des tests

1. **Aucun trafic réseau réel.** `nmap`, `tcp_scan` et `udp_scan` sont mockés (`tests/test_scan_confirmations.py:42-54`). La validation porte sur la logique de consentement, pas sur l'exécution réseau.
2. **Pas de vrai TTY.** `visible_prompt_func` est remplacé ; le rendu interactif d'un terminal réel (largeur, couleur, saisie invalide) n'est pas exercé.
3. **Ctrl+C simulé** par une exception levée depuis le lecteur de prompt (`:65-74`), pas par un signal OS réel.
4. **Trois hôtes seulement.** Le contraste 1 hôte / 3 hôtes démontre l'indépendance au nombre d'hôtes, mais il n'y a pas de test de charge avec un grand CIDR.
5. **`tests/test_cli.py::TestScan`** vérifie surtout les appels de modules et `auto_confirm=True` ; le comptage exact des prompts est porté par `test_scan_confirmations.py`, pas par ce fichier. Les deux se complètent ; aucun des deux ne prouve à lui seul l'ensemble.
6. **Le message exact des prompts TCP/UDP** n'est pas asserté au-delà du préfixe `[tcp_scan]` / `[udp_scan]` (`module_prompts`, `:93-94`). Une régression de libellé ne serait pas détectée.
7. **Pas de validation Windows.** Le ticket est cross-platform ; seuls les tests Linux ont été exécutés.
8. **Comportements supplémentaires du commit non couverts par les 2 critères :** sortie 130 sur Ctrl+C et tri numérique des hôtes. Ils sont testés (`TestCtrlC`, `TestHostOrder`, `test_render_failure_does_not_replace_original`) mais ne font pas partie des deux critères T25 ; ils ne sont donc pas formellement validés ici.

---

## 8. Limites de validation

- **[MOCK]** : aucun paquet réseau, aucun nmap réel, aucun scanner réel. La base SQLite est temporaire.
- **[LAB]** : exécution locale Linux, HEAD `97fe2ca`, environnement isolé (`HOME` temporaire, `umask 022`).
- **[NOT RUN]** : suite générale du dépôt — non exécutée, conformément aux restrictions. `tests/test_sentinel_baseline.py:47` est syntaxiquement cassé (préexistant) et empêcherait la collecte complète.
- **[DEFERRED]** : validation Windows ; test de charge multi-hôtes ; TTY réel.
- **HEAD épinglé** : si HEAD avance, les résultats doivent être relus par rapport au nouveau SHA. Le commit `f87b140` est déjà dans HEAD, mais 18 commits locaux ne sont pas poussés.
- **Pas de validation terrain** : aucun trafic réseau réel n'a été généré ; le rapport ne prétend pas valider le comportement réseau de `scan`.

---

## 9. Empreintes des fichiers examinés

| Fichier | SHA-256 (avant = après) |
|---|---|
| `cli.py` | `31320615ab8ad365d69cbb4467b4c28a8bf6d7e99ed2cc68a50b4dac62965855` |
| `tests/test_scan_confirmations.py` | `3d6a842d723344c4f1bac05840739ae4ce870253f80c160395f49cdfd2024a7d` |
| `tests/test_cli.py` | `2250ae97a246aac451deecd2580b50bc379c235f4e36cc5ecf05655ea3fd413d` |
| `tests/test_cli_coherence.py` | `e4818196f3c11c2529205aa288d7200e86a4cebbee2afe769e0222df765a00a4` |
| HEAD | `97fe2ca386f3d6f73ef5335d3df145205d9aee39` |
| Commit T25 | `f87b140147efec3f478a630fe4c5d6da06f66a92` |

Les quatre fichiers examinés sont **inchangés** avant et après l'exécution.

---

## 10. État Git après exécution

**Identique à l'état initial.**

Fichiers modifiés (préexistants, non touchés) :

- `agent-exchange/PROJECT-DOCUMENTATION-GOVERNANCE-RESOLUTION-PLAN.md`
- `agent-exchange/tool-01/TOOL-01-L3-LOT-2-IMPLEMENTATION-SPEC.md`
- `sentinel/README_sentinel_spec.md`
- `tests/test_sentinel_baseline.py`

Fichiers non suivis (préexistants, non touchés) :

- `.vscode/settings.json`
- `agent-exchange/ecc-audit/ECC-PHASE-1-CLONE-ET-AUDIT.md`
- `agent-exchange/ecc-audit/ECC-PHASE-2-FOUNDATION-REPORT.md`
- `agent-exchange/ecc-audit/OPENCODE-PROVIDER-MODEL-ASSESSMENT.md`
- `agent-exchange/scan-01/SCAN-01-IMPLEMENTATION-SPEC.md`
- `agent-exchange/scan-01/SCAN-01-OWNER-DECISIONS.md`
- `agent-exchange/tool-01/TOOL-01-L3-LOT-2-SPEC-VALIDATION.md`
- `agent-exchange/tool-01/TOOL-01-L3-LOT-3-C27-CLARIFICATION.md`
- `core/scan_comparability.py`
- `tests/test_scan_comparability.py`
- `nohup.out`

Seul fichier créé par cette mission : `agent-exchange/t25/T25-VALIDATION-REPORT.md`.

**Note `git diff --check` :** rc 2, uniquement à cause d'espaces de fin de ligne préexistants dans `agent-exchange/tool-01/TOOL-01-L3-LOT-2-IMPLEMENTATION-SPEC.md` (fichier de Kiro, hors périmètre). Aucun des quatre fichiers examinés n'apparaît dans le diff.

---

## 11. Verdict

### `PASS_WITH_RESERVATIONS`

- **Critère 1 — confirmation par opération, pas par hôte : PASS.** Trois prompts pour 3 hôtes, trois prompts pour 1 hôte, aucun prompt de découverte séparé ; TCP et UDP ont chacun un batch unique. Preuves dans `cli.py:878-887`, `999-1000`, `1042-1061`, `1114-1131` et `tests/test_scan_confirmations.py:107-181`.
- **Critère 2 — `--yes` supprime toutes les confirmations : PASS.** `run.prompts == []` et `auto_confirm=True` transmis à chaque module. Preuves dans `cli.py:878`, `1043`, `1115` et `tests/test_scan_confirmations.py:220-228`.

**Réserves (aucune ne remet en cause les deux critères) :**

1. Validation [MOCK] : aucun trafic réseau réel, aucun TTY réel, Ctrl+C simulé.
2. Validation épinglée à HEAD `97fe2ca` ; pas de suite générale (fichier de test cassé préexistant).
3. Le consentement DISCOVER est porté par le prompt global, pas par un prompt dédié : conformité au design du commit, mais interprétation à confirmer par le propriétaire.
4. Pas de validation Windows ni de test de charge multi-hôtes.
5. Les comportements Ctrl+C 130 et tri des hôtes, également livrés par `f87b140`, ne font pas partie des deux critères et ne sont pas formellement validés ici.

---

## 12. Mise à jour du tracking proposée (non appliquée)

Conformément à la restriction « ne modifier aucune autre section du tracking », **aucune modification n'a été appliquée**. Proposition à valider par le propriétaire :

- Cocher les deux cases de validation T25 (`docs/IMPLEMENTATION-TRACKING.md` l.347-350) avec la preuve : `PASS_WITH_RESERVATIONS`, 53 tests ciblés verts, rapport `agent-exchange/t25/T25-VALIDATION-REPORT.md`.
- Conserver le statut `[-]` (« validation technique effectuée ; acceptation propriétaire à prononcer ») jusqu'à la décision du propriétaire.
- Ne pas modifier les sections TOOL-01, SCAN-01 ou autres.

---

## 13. Demande au propriétaire

- **Acceptation technique recommandée : OUI**, sous réserve de lecture des limites ci-dessus.
- **Acceptation produit : à prononcer par le propriétaire**, pas par le validateur.
- Points à confirmer :
  1. ~~Le consentement DISCOVER porté par le prompt global satisfait-il le critère, ou faut-il un prompt dédié ?~~ **Résolu** : un consentement DISCOVER dédié a été ajouté (commit `34a9149`) et validé par Copilot (`CONFORME`).
  2. Faut-il valider également Windows et un CIDR plus large avant clôture ?
  3. Faut-il faire réparer `tests/test_sentinel_baseline.py` avant une campagne générale ultérieure ?

---

*Fin du rapport. Validation en lecture seule ; aucun code, test ou tracking modifié ; aucun commit ni push.*

---

## 14. Addendum — vérification finale puis résolution (2026-12-06)

**Condition propriétaire ajoutée :** le consentement DISCOVER doit être **limité à l'opération de découverte**.

**Constat initial (avant correctif) : NON SATISFAIT.**

| Preuve | Fichier / ligne | Observation |
|---|---|---|
| Prompt de découverte dédié existant mais supprimé | `recon/device_fingerprint.py:87-91` | `fingerprint()` sait demander `[device_fingerprint] Start host discovery on <target>?` lorsque `auto_confirm=False`. |
| Appel avec `auto_confirm=True` | `cli.py:1000` | Le prompt de découverte dédié est court-circuité. |
| Seul consentement avant la découverte | `cli.py:878-880` | `Start full scan on <target> with profile ...?` — consentement **global pour l'ensemble du scan**, pas un consentement limité à DISCOVER. |
| Test qui entérine la conception | `tests/test_scan_confirmations.py:111-115` | 3 prompts (global, TCP, UDP) et `assert not any("discovery" in p.lower() ...)` : aucun prompt DISCOVER. |

**Conséquence initiale :** le critère 1 (« une confirmation par opération réseau : DISCOVER / TCP / UDP ») n'était **pas démontré** sous la condition de clôture du propriétaire, car le consentement DISCOVER n'était pas limité à la découverte : c'était un consentement global de scan. Le critère 2 (`--yes`) restait **PASS**. Le verdict initial de clôture était donc **BLOQUÉ**.

**Correctif appliqué — commit `34a9149ff6a933a8375965e3e2f0e29f6d624507` :**

- `recon/device_fingerprint.py` : `confirm_discovery(target)` porte le prompt `[device_fingerprint] Start host discovery on <target>?` ; `fingerprint()` l'utilise quand `auto_confirm=False`.
- `cli.py` : `scan()` appelle `confirm_discovery(target)` **avant la création de session** ; refus = exit 0 sans session ni trafic ; `Ctrl+C` = exit 130 sans session. `_run_pipeline` appelle `fingerprint(auto_confirm=True)` seulement après ce consentement, ou avec `--yes`.
- TCP et UDP conservent chacun un batch unique pour tous les hôtes ; aucun prompt par hôte.
- Tests adaptés : séquence exacte DISCOVER/TCP/UDP, cas 1 hôte et 3 hôtes, 0 hôte, refus, `Ctrl+C`, `--yes`.

**Contre-revue Copilot (2026-12-06) :** `CONFORME` — aucun constat ; le correctif peut être commité en isolant ses fichiers des autres modifications locales.

**Tests ciblés après correctif :** **98 passed** — 44 `tests/test_device_fingerprint.py`, 14 `tests/test_scan_confirmations.py`, 36 `TestScan` (`tests/test_cli.py`), 3 `test_render_failure_does_not_replace_original`, 1 `tests/test_pipeline_integration.py`. HOME temporaire, `umask 022`.

**Verdict final de clôture : `PASS_WITH_RESERVATIONS`.** Le blocage DISCOVER est levé. Les réserves maintenues sont : [MOCK] aucun trafic réseau réel ; Windows non validé ; validation limitée au HEAD/version vérifiée ; suite générale non exécutée. Aucune réserve fonctionnelle ne subsiste sur les deux critères.

Le présent addendum ne modifie ni le code, ni les tests, ni le tracking.
