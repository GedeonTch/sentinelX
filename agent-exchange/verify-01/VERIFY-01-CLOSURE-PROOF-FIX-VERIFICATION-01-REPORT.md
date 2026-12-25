# VERIFY-01-CLOSURE-PROOF-FIX-VERIFICATION-01 — Rapport de contre-vérification indépendante

**Verdict : PASS WITH RESERVATIONS**

## 0. Synthèse et recommandation

| Champ | Valeur |
|-------|--------|
| ID | VERIFY-01-CLOSURE-PROOF-FIX-VERIFICATION-01 |
| Dépôt | `GedeonTch/sentinelX` |
| Branche cible | `verify-01/closure-proof-fix-01` |
| HEAD cible attendu | `ad896eabb43589169ab9008ae99de695e0f88fbe` |
| HEAD cible réel | `ad896eabb43589169ab9008ae99de695e0f88fbe` (vérifié sur `origin`) |
| HEAD de référence avant correction | `e6640fedb7f2415600577e7cd15291fd567de9dc` |
| Branche reviewer | `verify-01/closure-proof-fix-verification-01` |
| Type | Contre-vérification indépendante, lecture seule sur la branche cible |
| Verdict | **PASS WITH RESERVATIONS** |

**Recommandation.** La correction empêche réellement qu'un Finding `sentinel.new_port` soit marqué `VERIFIED` lorsque les observations du scanner et le certificat de phase sont contradictoires ou insuffisants. Le chemin d'exécution complet a été examiné, le défaut initial reproduit sur la base `e6640fed` et confirmé disparu sur `ad896eab`. Les six exigences du contrôle de preuve sont bien imposées par la branche dédiée `sentinel.new_port`, qui ne peut pas être contournée par la branche générique. Les invariants (risk_score, preuves, modules voisins, non-régression) sont respectés. La seule réserve est l'absence de validation Nmap réelle (limitation déclarée, non bloquante). Aucun défaut bloquant n'a été trouvé.

## 1. Périmètre, méthode et environnement

- Documents lus : `AGENTS.md`, `docs/MASTER-REFERENCE.md`, `docs/IMPLEMENTATION-TRACKING.md`, `sxag/AGENT-ROUTING.md`.
- Code examiné : `cli.py` (`_verify_closure_authorized`, `_verify_control`, `_run_verify`), `core/scan_phase.py` (`closure_proven`, `expand_scope`), `core/scan_context.py` (`is_valid_port`, `PortProtocol`, `Completeness`, `Attribution`, `StateOrigin`, `ObservedPortState`), `tests/test_verify_sentinel.py`.
- Méthode : lecture du diff complet `e6640fed..ad896eab`, reproduction indépendante sur archives/worktrees propres, exécution des 5 suites requises, vérification des scénarios du tableau de non-régression par le code et par les tests.
- Environnement isolé : worktrees `/tmp/opencode/verify-01-closure-fix-wt` (cible) et `/tmp/vfy-base-wt` (base), venv principal, `HOME` temporaire, `umask 022`.
- Limites : aucune validation Nmap réelle en laboratoire autorisé (voir §10). Une seule passe de revue.

## 2. Vérification Git

- HEAD réel de `origin/verify-01/closure-proof-fix-01` = `ad896eabb43589169ab9008ae99de695e0f88fbe` (identique au HEAD attendu). ✓
- `e6640fedb7f2415600577e7cd15291fd567de9dc` existe et est ancêtre de `ad896eab`. ✓
- Diff `e6640fed..ad896eab` :

```text
A  agent-exchange/verify-01/VERIFY-01-CLOSURE-PROOF-FIX-01-REPORT.md
M  cli.py
A  sxag/memory/handoffs/sentinelx/... (4 checkpoints, non code)
M  tests/test_verify_sentinel.py
```

- `cli.py` : +41 lignes (import de `is_valid_port` + branche dédiée `sentinel.new_port` dans `_verify_closure_authorized` + contrôle de contradiction dans `_verify_control` + propagation du `phase_result`).
- `tests/test_verify_sentinel.py` : +70 lignes (3 nouveaux tests).
- **Aucun changement hors périmètre** dans le diff de code : pas de modification de scoring, de modèle Finding, de DETECT, ni de contrat VERIFY global. Les handoffs sont de la mémoire locale, pas du code. Le rapport de livraison est documentation.
- La branche cible n'a pas été modifiée par cette revue (lecture seule).

## 3. Reproduction du défaut initial

### Scénario A — scanner `closed`, certificat `OPEN`, certificat par ailleurs valide

Construction : `TcpPortScanResult.states[8080] = "closed"`, `phase_result.port_states[8080].state = OPEN`, `completeness=COMPLETE`, scope `{8080}`, attribution `ATTRIBUTED`, origine `EXPLICIT_PORT_ELEMENT`, cible et protocole cohérents.

| Code | `_verify_closure_authorized` | `_run_verify` | Statut stocké |
|------|------------------------------|---------------|---------------|
| Base `e6640fed` | **True** | **VERIFIED** | VERIFIED |
| Cible `ad896eab` | **False** | **PARTIAL** | OPEN |

Sur la base, la branche dédiée `sentinel.new_port` n'existait pas : `sentinel.new_port` tombait dans la branche générique « misconfiguration/rule Findings », qui renvoie `True` dès que la course est `COMPLETE` et que tous les ports du scope sont explicitement observés (OPEN ou CLOSED), **sans exiger `closure_proven()` pour le port concerné**. Le certificat disant `OPEN` n'empêchait pas l'autorisation. Sur la cible, la branche dédiée exige `closure_proven(phase_result, 8080)`, qui renvoie `False` car l'état certifié est `OPEN` et non `CLOSED`. **Défaut reproduit sur la base, disparu sur la cible.**

### Scénario B — scanner `open`, certificat `CLOSED` (contradiction inverse)

| Code | `_verify_control` | `_run_verify` | Statut stocké |
|------|-------------------|---------------|---------------|
| Base `e6640fed` | SUCCESS (still present, finding open) | SUCCESS | OPEN |
| Cible `ad896eab` | **PARTIAL** (contradiction détectée) | **PARTIAL** | OPEN |

Sur la base, le contrôle renvoyait un succès « port ouvert » sans tenir compte du certificat `CLOSED`. Sur la cible, le nouveau contrôle de contradiction (`certificate.state is ObservedPortState.CLOSED` alors que le scanner dit `open`) renvoie `PARTIAL` avec le détail « … is open in scanner states but CLOSED in the certified phase result », et aucun détail de run n'est enregistré. **Contradiction correctement détectée.**

## 4. Examen du chemin d'exécution complet

### 4.1 `_verify_closure_authorized()` (cli.py ~l.1881)

Exigences vérifiées pour `sentinel.new_port` (branche dédiée ajoutée avant la branche générique) :

1. **Preuve de phase présente et valide** : `phase_result is None` → `False` ; puis `closure_proven(phase_result, target_port)` exige `Completeness.COMPLETE`, état `CLOSED`, attribution `ATTRIBUTED`, origine `EXPLICIT_PORT_ELEMENT`. ✓
2. **Cible cohérente** : `phase_result.target != original.target_ip` → `False`. ✓
3. **Protocole TCP** : `phase_result.protocol is not PortProtocol.TCP` → `False`. ✓
4. **`target_port` valide** : `target_port is None or not is_valid_port(target_port)` → `False`. ✓
5. **Port dans le scope effectif** : `expand_scope(phase_result.scope_signature)` puis `target_port not in scope` → `False`. ✓
6. **Preuve `closure_proven()` concluante** : appelée en retour final. ✓

La branche dédiée est placée **avant** la branche générique (misconfiguration/rule Findings), de sorte qu'aucune chute générique ne peut court-circuiter ces exigences pour `sentinel.new_port`. Les autres modules (`tcp_scan`, `udp_scan`, `misconfig_detection.*`, inconnus) gardent leur traitement existant.

### 4.2 `_verify_control()` (cli.py ~l.2095)

Pour `sentinel.new_port` :

- port absent → `PARTIAL` (« Sentinel new_port Finding has no port »). ✓
- `run_tcp_control` non `SUCCESS` → propagation. ✓
- `port_state == "closed"` → `SUCCESS`, findings=[] avec `phase_result`. ✓
- `port_state != "open"` → `PARTIAL` (état inconnu). ✓
- **Nouveau** : si le scanner dit `open` mais le certificat dit `CLOSED` → `PARTIAL` avec le détail de contradiction (pas de `still_present`). ✓
- `port_state == "open"` : exige une observation TCP courante soutenant le Finding (sinon `PARTIAL`) ; construit le Finding `OPEN` avec `risk_score=None` et `phase_result` propagé. ✓

Le `phase_result` de l'outcome de succès est maintenant celui déjà récupéré (variable `phase_result`), et non un second `tcp_result.get("phase_result")` ; cohérence préservée.

### 4.3 Absence de contournement générique

- `sentinel.new_port` est traité par la branche dédiée et ne retombe jamais dans la branche générique (qui est réservée aux `misconfig_detection.*`).
- `new_host`, `mac_change` et les modules inconnus sont traités comme avant : `_verify_control` renvoie `PARTIAL` / « Unsupported module » ; ils ne passent pas par la branche dédiée.
- UDP est rejeté au niveau de `_verify_closure_authorized` (`phase_result.protocol is PortProtocol.UDP` → `False`) et dans la branche dédiée (TCP requis).
- `closure_proven` est la seule porte d'entrée à `VERIFIED` pour `new_port`, et elle exige l'état `CLOSED` certifié. Aucune autre branche ne peut l'accorder.

## 5. Cas de non-régression

| Scanner | Certificat | Résultat attendu | Résultat observé | Couverture |
|---|---|---|---|---|
| CLOSED | OPEN | PARTIAL, jamais VERIFIED | PARTIAL / OPEN | `test_r01_sentinel_new_port_closed_state_with_open_certificate_never_verifies` + reproduction |
| OPEN | CLOSED | PARTIAL, jamais still_present conclusif | PARTIAL / OPEN | `test_sentinel_new_port_open_state_with_closed_certificate_is_partial` + reproduction |
| CLOSED | CLOSED, preuve valide | VERIFIED autorisé | VERIFIED | `test_sentinel_new_port_certified_closed_is_verified_with_proof` |
| OPEN | OPEN, preuve valide | Finding toujours présent | still_present (OPEN) | `test_sentinel_new_port_still_open_is_still_present_and_keeps_sentinel_invariants` |
| État absent | CLOSED | Jamais VERIFIED | PARTIAL | `test_sentinel_new_port_closed_state_absent_from_certificate_never_verifies` |
| Port hors scope | CLOSED | Jamais VERIFIED | PARTIAL | paramétrisé `out-of-scope` |
| Scan incomplet | CLOSED | Jamais VERIFIED | PARTIAL | paramétrisé `incomplete` |
| Preuve agrégée ou non attribuée | CLOSED | Jamais VERIFIED | PARTIAL | paramétrisé `extraports-aggregate`, `unattributed` |
| Certificat absent ou invalide | N'importe lequel | Jamais VERIFIED | PARTIAL | `test_sentinel_new_port_closed_without_phase_proof_never_verifies` |
| Port filtré | CLOSED | PARTIAL | PARTIAL | `test_sentinel_new_port_filtered_is_partial_and_nonconclusive` |
| Mauvaise cible | CLOSED | PARTIAL | PARTIAL | paramétrisé `wrong-target` |

Tous les scénarios sont couverts par la suite existante, y compris les 3 nouveaux tests du fix. Aucun cas critique manquant n'a été identifié ; aucun test supplémentaire n'a été ajouté dans la branche de contre-vérification.

## 6. Invariants vérifiés

- **`risk_score` reste `None`** : le fix conserve `risk_score=None` dans `_verify_control` (construction du Finding OPEN) ; `_verify_closure_authorized` ne modifie pas le score ; les tests assertent `stored.risk_score is None`. ✓
- **Données et preuves Sentinel originales non réécrites** : `_run_verify` exclut les Findings `sentinel.*` de `current_to_persist` ; le Finding stocké conserve son `evidence.raw/command/run_ref` et son `id` (tests). Le cas `open` copie l'observation dans un nouveau Finding courant, mais ce courant n'est pas persisté pour les sentinel. ✓
- **`new_host`, `mac_change`, modules inconnus** : inchangés, restent `PARTIAL` / « Unsupported module » ; le fix ne touche pas leurs branches. ✓
- **Aucun changement involontaire** : le diff de code est limité à `cli.py` (imports + 2 fonctions) et `tests/test_verify_sentinel.py`. La branche générique (misconfiguration) est inchangée. ✓

## 7. Tests exécutés

Commande : `pytest tests/test_verify_sentinel.py tests/test_verify.py tests/test_verify_lot3.py tests/test_scan_phase.py tests/test_session_lock.py` (worktree cible, `HOME` temporaire, `umask 022`).

**Résultat : 128 passed en 105.62 s, 0 échec.**

Les 5 fichiers requis sont tous verts. Les 3 nouveaux tests du fix (`test_r01_...`, `test_sentinel_new_port_open_state_with_closed_certificate_is_partial`, `test_sentinel_new_port_closed_state_absent_from_certificate_never_verifies`) passent et couvrent précisément les contradictions et l'absence d'état.

## 8. Constats

Aucun défaut bloquant ni amélioration requise n'a été identifié. La correction est complète et correcte sur le chemin d'exécution examiné.

**Réserves (non bloquantes) :**

- **Réservation R-LAB** : les tests unitaires ne remplacent pas une validation Nmap réelle. Aucun laboratoire autorisé n'était disponible dans cette mission ; la limite est consignée ici et ne bloque pas la revue, conformément à la consigne. La reproduction a été faite par construction d'objets (`ScanPhaseResult`, `TcpPortScanResult`) et par appel direct des fonctions, pas par un scan réel.
- **Réservation R-SCOPE** : cette revue est une contre-vérification ciblée du fix VERIFY-01-CLOSURE-PROOF-FIX-01. Elle ne couvre pas l'ensemble du pipeline VERIFY ni les autres modules ; elle ne remplace pas une revue globale du pipeline.

## 9. Recommandation et verdict

**Verdict : PASS WITH RESERVATIONS.**

La réserve unique est l'absence de validation Nmap réelle en laboratoire autorisé (R-LAB), consignée comme limite non bloquante. Sur le plan technique, la correction est correcte et complète :

- le défaut initial est reproduit sur la base et disparu sur la cible ;
- les six exigences du contrôle de preuve sont imposées par la branche dédiée ;
- aucune branche générique ne peut les contourner ;
- les invariants sont respectés ;
- la non-régression est verte (128 tests) et les 9 scénarios du tableau sont couverts.

Aucune modification de la branche cible, aucun merge, aucun `push --force`. L'acceptation finale et toute intégration restent réservées à une décision distincte du propriétaire SentinelX.

## 10. Annexes

### 10.1 Commandes et résultats clés

```text
$ git ls-remote origin verify-01/closure-proof-fix-01
ad896eabb43589169ab9008ae99de695e0f88fbe  refs/heads/verify-01/closure-proof-fix-01

$ git merge-base --is-ancestor e6640fed... ad896eab... && echo YES
YES

$ pytest tests/test_verify_sentinel.py tests/test_verify.py tests/test_verify_lot3.py \
        tests/test_scan_phase.py tests/test_session_lock.py
128 passed in 105.62s

$ git diff e6640fed..ad896eab --name-status
M  cli.py
M  tests/test_verify_sentinel.py
A  agent-exchange/verify-01/VERIFY-01-CLOSURE-PROOF-FIX-01-REPORT.md
A  sxag/memory/handoffs/sentinelx/... (4 checkpoints)
```

Reproduction (extraits) :

```text
BASE : auth=True  ; _run_verify -> VERIFIED ; stored=VERIFIED
FIX  : auth=False ; _run_verify -> PARTIAL  ; stored=OPEN

BASE (open/closed) : outcome=SUCCESS, still_present
FIX  (open/closed) : outcome=PARTIAL, "open in scanner states but CLOSED in the certified phase result"
```

### 10.2 Checkpoints Shared Memory

- START : `f3ebd0cb-92b0-48ff-a17e-b7c2f6ad826b`
- STEP : `ed0515ac-872d-4ab2-b80e-9e42f0f65863`
- RISK : à consigner avant le commit/push
- END : à consigner après le commit/push (avec le SHA final)

Checkpoints locaux (mémoire partagée), non committés sur la branche de revue.

### 10.3 Historique de la branche reviewer

- Base : `ad896eabb43589169ab9008ae99de695e0f88fbe` (HEAD cible, vérifié).
- Ce rapport sera ajouté en commit fast-forward sur `verify-01/closure-proof-fix-verification-01` (branche à créer depuis `ad896eab`), sans `--force`, puis poussé sur `origin`. Le SHA final sera consigné dans le checkpoint END et le message de commit.

---

*Rapport de contre-vérification indépendante généré dans le cadre de la mission VERIFY-01-CLOSURE-PROOF-FIX-VERIFICATION-01. Aucun changement sur la branche cible. L'acceptation finale appartient au propriétaire SentinelX.*
