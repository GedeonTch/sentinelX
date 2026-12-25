# VERIFY-01-CLOSURE-PROOF-FIX-01 — Rapport de correction

## 1. En-tête de mission

| Élément | Valeur |
|---|---|
| Repository | `GedeonTch/sentinelX` |
| Branche source | `verify-01/implementation-01` |
| HEAD de départ attendu | `e6640fedb7f2415600577e7cd15291fd567de9dc` |
| HEAD réellement vérifié sur `origin/verify-01/implementation-01` | `e6640fedb7f2415600577e7cd15291fd567de9dc` |
| Branche de correction | `verify-01/closure-proof-fix-01` |
| Worktree isolée | `/tmp/opencode/verify-01-closure-fix-wt` |
| Rapport | `agent-exchange/verify-01/VERIFY-01-CLOSURE-PROOF-FIX-01-REPORT.md` |
| Défaut source | `VERIFY-01-INDEPENDENT-REVIEW-01`, constat R-01 |
| Date | 2026-12-25 |

### Disponibilité du rapport indépendant

Le rapport `VERIFY-01-INDEPENDENT-REVIEW-01` a été retrouvé et lu depuis la branche
**locale** `verify-01/independent-review-01`, HEAD
`7df1ac3f16139ca02da55a3d555dda44478c9f74` :

`agent-exchange/verify-01/VERIFY-01-INDEPENDENT-REVIEW-01-REPORT.md`

**La branche `verify-01/independent-review-01` et son rapport ne sont pas publiés sur
`origin`** : `git ls-remote --heads origin refs/heads/verify-01/independent-review-01`
ne retourne aucune référence. Aucun SHA distant ni preuve de publication n'est inventé.
La lecture locale a servi de base à la reproduction du défaut R-01.

### Documents consultés

- `AGENTS.md`, `docs/project-reference/README.md`, `docs/MASTER-REFERENCE.md`,
  `docs/IMPLEMENTATION-TRACKING.md`, `sxag/AGENT-ROUTING.md`.
- `agent-exchange/verify-01/VERIFY-01-IMPLEMENTATION-01-REPORT.md`.
- `agent-exchange/verify-01/VERIFY-01-INDEPENDENT-REVIEW-01-REPORT.md` (référence locale).
- `cli.py`, `core/scan_phase.py`, `core/scan_context.py`, `tests/test_verify_sentinel.py`.

## 2. Constat et cause racine

Le défaut R-01 est confirmé : dans `cli.py::_verify_closure_authorized()`, un Finding
`sentinel.new_port` n'entrait ni dans la branche `tcp_scan`/`udp_scan`, ni dans une
branche dédiée. Il tombait dans la branche générique des Findings de type
misconfiguration, qui accepte tout état certifié `OPEN` ou `CLOSED` dans le scope et
n'appelle pas `closure_proven()`.

Conséquence : avec

- `TcpPortScanResult.states[8080] == "closed"`,
- `phase_result.port_states[8080].state == ObservedPortState.OPEN`,
- un certificat par ailleurs valide (`COMPLETE`, `ATTRIBUTED`,
  `EXPLICIT_PORT_ELEMENT`, bonne cible, scope `"8080"`),

la Finding `sentinel.new_port` passait **`VERIFIED`** et le statut global était
**`SUCCESS`**, alors que le certificat ne prouve pas la fermeture du port.

Un second chemin présentait le même risque de conclusion non fondée : lorsque les états
scanner disaient `open` et que le certificat disait `CLOSED`, `_verify_control()`
retournait `SUCCESS` avec une Finding courante, ce qui produisait un `still_present`
conclusif (`SUCCESS`) sur des sources contradictoires.

## 3. Correction réalisée

### 3.1 `cli.py::_verify_closure_authorized()`

Une branche spécifique `original.module == "sentinel.new_port"` a été ajoutée **avant**
la branche générique des misconfigurations. Elle exige successivement :

1. `phase_result` existe et son `target` correspond à `original.target_ip`
   (vérifications déjà présentes en tête de fonction) ;
2. `phase_result.protocol is PortProtocol.TCP` ;
3. `original.target_port` est un entier de port valide (`is_valid_port`) ;
4. `expand_scope(phase_result.scope_signature)` retourne un scope non nul contenant
   `original.target_port` ;
5. `closure_proven(phase_result, original.target_port)` retourne `True`, ce qui impose
   `Completeness.COMPLETE`, `ObservedPortState.CLOSED`,
   `Attribution.ATTRIBUTED` et `StateOrigin.EXPLICIT_PORT_ELEMENT`.

En cas d'échec d'une seule de ces conditions, la fonction retourne `False`. Le Finding
reste alors `OPEN`, est classé `inconclusive` par `_run_verify()`, et le statut global
devient `PARTIAL` (sauf autre règle globale inchangée). Les Findings
`sentinel.new_port` ne passent plus par la branche générique des misconfigurations.

### 3.2 `cli.py::_verify_control()` — cohérence scanner/certificat en état ouvert

Dans la branche `sentinel.new_port`, lorsque l'état brut du scanner est `open`, le
certificat est consulté pour le port cible. Si
`phase_result.port_states[target_port].state is ObservedPortState.CLOSED`, le contrôle
retourne `PARTIAL` avec `findings=[]` et un détail explicite de contradiction. Aucun
`still_present` conclusif n'est alors produit et aucune preuve de scan n'est enregistrée
pour ce contrôle non concluant.

Cette vérification est limitée à `sentinel.new_port` ; elle ne modifie pas les branches
`tcp_scan`, `udp_scan`, `misconfig_detection.*` ni les modules inconnus.

### 3.3 Invariants et périmètre préservés

Aucune modification de :

- du modèle `Finding` ;
- de `risk_score`, du scoring ou de `core/risk_scorer.py` ;
- des règles de sévérité et de confiance ;
- de l'`evidence` Sentinel originale (conservée, non réécrite) ;
- du pipeline DETECT ;
- du comportement des modules VERIFY existants ;
- du contrat global VERIFY (`verified` / `still_present` / `inconclusive` et statuts
  `SUCCESS` / `FAILED` / `PARTIAL`).

La réouverture `VERIFIED → OPEN` lorsqu'un port `sentinel.new_port` est réellement
observé ouvert reste inchangée. Les tests `new_host`, `mac_change` et module `sentinel.*`
inconnu restent en `PARTIAL` avec le message `Unsupported module: ...`.

Les fichiers de code modifiés sont strictement :

- `cli.py` (import `is_valid_port`, branche `sentinel.new_port` dans
  `_verify_closure_authorized`, contrôle de contradiction ouvert/fermé dans
  `_verify_control`) ;
- `tests/test_verify_sentinel.py` (tests de régression ajoutés).

## 4. Tests de régression

Tests ajoutés à `tests/test_verify_sentinel.py` (20 → 23 tests) :

1. `test_r01_sentinel_new_port_closed_state_with_open_certificate_never_verifies`
   — **R-01** : scanner `closed`, certificat `OPEN`, certificat par ailleurs valide et
   cible/scope corrects. Vérifie : `status == "PARTIAL"`, `verified == []`,
   `still_present == []`, Finding dans `inconclusive`, Finding conservé `OPEN`,
   `risk_score is None`.
2. `test_sentinel_new_port_open_state_with_closed_certificate_is_partial`
   — scanner `OPEN`, certificat `CLOSED`. Vérifie : `_verify_control` retourne
   `PARTIAL` sans Finding, `status == "PARTIAL"`, aucun `still_present` ni `verified`,
   Finding dans `inconclusive`, Finding `OPEN`, `risk_score is None`, aucune ligne
   `scan_run_details`.
3. `test_sentinel_new_port_closed_state_absent_from_certificate_never_verifies`
   — certificat sans état pour le port cible (`port_states={}`), scope annoncé
   `"8080"`. Vérifie : jamais `VERIFIED`, `PARTIAL`, `inconclusive`, Finding `OPEN`,
   `risk_score is None`.

Contrôles obligatoires déjà couverts par les tests existants conservés sans
affaiblissement :

- scanner et certificat tous deux `CLOSED` → `VERIFIED` :
  `test_sentinel_new_port_certified_closed_is_verified_with_proof` ;
- scanner et certificat tous deux `OPEN` → `still_present` :
  `test_sentinel_new_port_still_open_is_still_present_and_keeps_sentinel_invariants` ;
- certificat `INCOMPLETE`, état agrégé (`EXTRA_PORTS_AGGREGATE`), attribution ambiguë
  (`EXTRA_PORTS_AGGREGATE` + `AMBIGUOUS`), hors scope (`scope="22"`), mauvaise cible :
  `test_sentinel_new_port_closed_state_needs_certified_proof` (cas paramétrés) ;
- certificat absent (`phase_result=None`) :
  `test_sentinel_new_port_closed_without_phase_proof_never_verifies` ;
- `new_host`, `mac_change`, module inconnu :
  `test_sentinel_non_port_real_findings_remain_partial_unsupported`,
  `test_unknown_sentinel_module_remains_partial_unsupported` ;
- réouverture `VERIFIED → OPEN` :
  `test_sentinel_new_port_verified_then_still_open_reopens_without_scoring`.

## 5. Validation exécutée

Environnement : `HOME` isolé (`mktemp -d /tmp/sentinelx-test-XXXXXX`), `umask 022`,
interpréteur `/home/anonymous/sentinelX/venv/bin/python -m pytest`. Aucun scan Nmap réel,
aucun `sudo`, aucune VM/laboratoire réel : `tcp_scan_port_state` est remplacé dans les
tests par des `TcpPortScanResult`/`ScanPhaseResult` construits ; la certification, la
persistance DB, le scoring et l'orchestration `_run_verify` sont exercés réellement.

### 5.1 Phase rouge avant correction

Avant la modification de `cli.py`, les nouveaux tests ciblés R-01 et
scanner `OPEN`/certificat `CLOSED` échouaient (`SUCCESS` observé au lieu de `PARTIAL`) :

- `test_r01_sentinel_new_port_closed_state_with_open_certificate_never_verifies` :
  `AssertionError: assert 'SUCCESS' == 'PARTIAL'` ;
- `test_sentinel_new_port_open_state_with_closed_certificate_is_partial` :
  `AssertionError: assert 'SUCCESS' == 'PARTIAL'` (sur `_verify_control`).

### 5.2 Phase verte après correction

| Commande | Résultat |
|---|---|
| `pytest --tb=short -q tests/test_verify_sentinel.py` | **23 passed** (22.16s) |
| `pytest --tb=short -q tests/test_verify_sentinel.py tests/test_verify.py tests/test_verify_lot3.py tests/test_scan_phase.py` | **111 passed** (85.73s) |
| `pytest --tb=short -q tests/test_session_lock.py` | **17 passed** (14.51s) |
| `git diff --check` | **OK** (aucune erreur de whitespace) |

## 6. Limites et réserves

- Aucun scan Nmap réel, aucun `sudo`, aucun laboratoire : la validation est unitaire et
  d'intégration au niveau frontière scanner. Les mocks ne constituent pas une validation
  en laboratoire réel.
- Le rapport/branche de revue indépendant `verify-01/independent-review-01` n'est pas
  disponible sur `origin` ; seule la référence locale `7df1ac3` a été lue.
- La **contre-vérification indépendante** demandée au §8 de la mission (agent différent
  de l'implémenteur, branche `verify-01/closure-proof-fix-verification-01`, rapport
  `VERIFY-01-CLOSURE-PROOF-FIX-VERIFICATION-01-REPORT.md`) n'est pas réalisée par cet
  implémenteur et reste à effectuer après livraison.
- Aucune acceptation propriétaire ni intégration n'est présumée.

## 7. Git et livraison

- **Branche** : `verify-01/closure-proof-fix-01`, créée depuis le HEAD exact
  `e6640fedb7f2415600577e7cd15291fd567de9dc` de `origin/verify-01/implementation-01`.
- **HEAD de départ** : `e6640fedb7f2415600577e7cd15291fd567de9dc`.
- **Aucune modification** de `a4-arena`, `main` ou `verify-01/implementation-01`.
- **Aucun merge**, aucun `push --force`, aucune réécriture d'historique.
- **Commit de correction (code + tests)** : `e6b2746c724408a499d3e2a103cd41cf794a1c97`.
- **Commit de livraison (rapport + checkpoints)** : commit ajouté au-dessus du commit de
  correction.
- **HEAD final de branche** : commit de clôture ajoutant le checkpoint `END` au-dessus du
  commit de livraison ; SHA vérifié par `git rev-parse HEAD` et
  `git ls-remote origin refs/heads/verify-01/closure-proof-fix-01`.
- **Checkpoints Shared Memory** : `START` = `aa1ef12d-7c74-448f-958f-0bf826028015`,
  `STEP` = `aa969086-d1c9-4c51-9b40-757be2c5b7f4`, `RISK` =
  `f7db32fd-9586-4e77-a2a3-bad732b775fb` (START/STEP/RISK ajoutés au commit de
  livraison), `END` ajouté au commit de clôture.

## 8. Verdict

**PASS WITH RESERVATIONS** côté implémenteur : le défaut R-01 est corrigé, la
contradiction `states="closed"` / certificat `OPEN` ne permet plus `VERIFIED` et reste
`OPEN` / `inconclusive` / `PARTIAL`, et la contradiction inverse
`states="open"` / certificat `CLOSED` ne produit plus de `still_present` conclusif. Les
tests ciblés et la non-régression VERIFY passent. Réserve unique : la contre-vérification
indépendante prévue par la mission reste à conduire par un autre agent ; aucun
laboratoire réseau réel n'a été utilisé.
