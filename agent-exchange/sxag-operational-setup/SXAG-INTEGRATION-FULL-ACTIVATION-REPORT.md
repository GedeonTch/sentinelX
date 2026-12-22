# SXAG-INTEGRATION-AND-FULL-ACTIVATION-01 — Rapport d'intégration et d'activation contrôlée

**Date :** 2026-12-22
**Mission :** `SXAG-INTEGRATION-AND-FULL-ACTIVATION-01`
**Autorisation propriétaire de mission :** `SXAG-INTEGRATION-AND-FULL-ACTIVATION-01 / owner-authorized`
**Branche de travail :** `sxag/integration-full-activation`
**Worktree isolé :** `/home/anonymous/sentinelx-integration-full-activation`
**Dépôt réel cible :** `/home/anonymous/sentinelX` (non modifié par cette mission ; une dérive externe de `opencode.json` a été constatée et documentée au §6.2)
**Statut final :** **`BLOCKED`** — intégration et mécanisme Lot 6 livrés et testés ; **activation FULL non accordée** ; C06 et C11 restent bloqués ; Phase 5 d'installation/rechargement non exécutée.

> Aucune capacité `FULL` n'est déclarée. Aucune preuve, aucun statut, aucune autorisation et aucun événement n'ont été fabriqués. Les états `PENDING`, `BLOCKED`, `PARTIAL`, `STALE` et `REVOKED` restent distincts.

---

## 1. Synthèse des livraisons et des blocages

| Élément | État réel | Référence |
|---|---|---|
| Intégration Git `sxag/opencode-operational-setup` | **INTÉGRÉE** | merge `993189cdbc4926c411c05ecdf1f6f8439b73b7ba` |
| Intégration dernier `a4-arena` dans la branche | **INTÉGRÉE** | merge `961bcbf91f160e75552270a3aece9829525640c3` |
| Branche `sxag/integration-full-activation` distante | **POUSSÉE** | `961bcbf91f160e75552270a3aece9829525640c3` |
| `a4-arena` local et distant (avant commit du présent rapport) | **À JOUR, CONTIENT `961bcbf`** | avancée concurrente NETID/CLI-UX jusqu'à `2b6d8a77937a7fbe1de59de20dfea274502aacb1` (20 commits descendants de `961bcbf`) |
| `main` | **INCHANGÉE** | `8366722f742fcab0c76881b3b74629025b84eb44` |
| Lot 6 activation contrôlée et transitions de gouvernance | **IMPLÉMENTÉ ET TESTÉ** | commit `75f14c0cd5e48ee46b5a43fccdc060ecb5aef7bb` |
| C06 plan (`--plan`) | **METADATA_PASS / protected PASS / NOT_EXECUTED** | bundles `20261220T201241Z` et `20261221T215630Z` |
| C06 privilégié réel (`--execute`) | **BLOCKED** — mot de passe sudo interactif requis | `sudo -n -v` code 1 ; aucun nouveau bundle privilégié |
| C11 | **BLOCKED** — rôles non attribuables, pas de nouveau RunResult | ancienne attestation `c1f2ede9-2091-48a6-b90c-0e07f71bf5bb` non réutilisable |
| Registry runtime `/home/anonymous/.local/share/sxag` | **PENDING** — snapshot 2, aucun événement d'activation | adapter `8fa021d8…` PENDING |
| Release ID courante | `adapter:opencode-desktop-2.5.1:0.1.0:8fa021d845165a75fc897630a70da9e78342983f1cbf383fa0ca6bb2906b3c20` | manifeste + rendu courants |
| Backend Desktop observé | **2.6.6** (PID 3438) ≠ cible 2.5.1 | `DesktopService.identity()` refusé |
| Phase 5 installation/rechargement Desktop 2.5.1 | **NON EXÉCUTÉE** — gates bloquées | `/home/anonymous/sentinelX` non modifié par la mission ; dérive externe de `opencode.json` constatée (§6.2) |

---

## 2. Phase 1 — Intégration Git

### 2.1 Travail isolé et historique

- Worktree isolé : `/home/anonymous/sentinelx-integration-full-activation`, branche `sxag/integration-full-activation`.
- Aucun rebase, aucun force-push, aucune réécriture d'historique, aucun merge vers `main`.
- Le dépôt réel `/home/anonymous/sentinelX` n'a été ni committé, ni changé de branche, ni réinitialisé, ni modifié par cette mission.

Merges réalisés (historique conservé) :

| Merge | Commit | Parents | Objet |
|---|---|---|---|
| Intégration SXAG opérationnelle | `993189cdbc4926c411c05ecdf1f6f8439b73b7ba` | `8d08f5886b23171e66f21421fb799dae9ff23242`, `d23c56341bbfb804d73471cd9175297b2e72fbfb` | `merge: integrate SXAG operational setup into a4-arena` |
| Dernier `a4-arena` dans la branche SXAG | `961bcbf91f160e75552270a3aece9829525640c3` | `75f14c0cd5e48ee46b5a43fccdc060ecb5aef7bb`, `58087409a6337ea7dd3f6e759e53058e076ced35` | `merge: integrate latest a4-arena into SXAG full activation branch` |

- `travail SentinelX/SXAG préservé` : aucune suppression dans `993189c^1..993189c` ni dans `5808740..961bcbf` (`git diff --diff-filter=D` vide).
- Répertoires vérifiés présents : `docs/`, `sxag/core/`, `sxag/adapters/opencode/`, `agent-exchange/`, `tests/` (704 fichiers suivis).
- `git diff --check` sur l'arbre de travail : propre (code 0) ; `git diff --check 5808740..961bcbf` : propre (code 0).

### 2.2 Vérifications de la release intégrée

| Commande | Résultat réel |
|---|---|
| `python3 -m sxag.tools.opencode_adapter validate` | `status: OK`, lifecycle `PENDING`, `activation_authorization_ref: null` |
| `python3 -m sxag.tools.opencode_adapter render --check` | `{"current": true}` |
| `python3 -m sxag.tools.opencode_adapter release-id` | `adapter:opencode-desktop-2.5.1:0.1.0:8fa021d845165a75fc897630a70da9e78342983f1cbf383fa0ca6bb2906b3c20` |
| `python3 sxag/tools/core_manifest.py verify --commit 7247806046692b281eee58b774d68d6b38f89d0b` | `RESULT PASS`, 15 entrées, 15 blobs distincts, digest `155b30c1ea70454bdfbee046308119f021b30e365f808d2896bec60fd2696d26` |
| `python3 -m sxag.registry.cli verify --runtime-root /home/anonymous/.local/share/sxag` | `status OK`, 2 événements, `committed_seq 2`, digest `f2b3303d6621f3709a00816ad869c46beac8dc5f829a2734632c6209b76e0d84` |

### 2.3 Publication et intégration `a4-arena`

- `origin/sxag/integration-full-activation` poussée de `2d04679` vers `961bcbf91f160e75552270a3aece9829525640c3` (fast-forward).
- `a4-arena`, ancestrale, fast-forwardée de `58087409a6337ea7dd3f6e759e53058e076ced35` vers `961bcbf91f160e75552270a3aece9829525640c3`, puis poussée.
- Vérification distante (`git ls-remote`) après le push d'intégration :
  - `refs/heads/a4-arena` = `961bcbf91f160e75552270a3aece9829525640c3`
  - `refs/heads/sxag/integration-full-activation` = `961bcbf91f160e75552270a3aece9829525640c3`
  - `refs/heads/main` = `8366722f742fcab0c76881b3b74629025b84eb44` (inchangée)
- **Avancée concurrente ultérieure d'`a4-arena`** : pendant la préparation finale du présent rapport, une autre mission a ajouté 20 commits NETID/CLI-UX au-dessus de `961bcbf` (fast-forward, sans réécriture). `a4-arena` local et `origin/a4-arena` étaient alors à `2b6d8a77937a7fbe1de59de20dfea274502aacb1` ; `961bcbf` reste ancêtre (`git merge-base --is-ancestor 961bcbf a4-arena` vrai, 0 commit de `961bcbf` absent d'`a4-arena`). Aucun travail de cette mission n'a été perdu.
- Le présent rapport est livré par un commit additionnel sur `a4-arena` au-dessus de `2b6d8a7` ; après publication, `HEAD` local et `origin/a4-arena` sont identiques (commit du rapport).

### 2.4 Échec préexistant D2-3

`tests/test_sxag_registry_transactions.py::test_d2_check_reports_eight_points_on_real_workspace` échoue dans cet environnement à cause de la capture d'un dépôt Git ancêtre `/home/anonymous/.git` (point D2-3 préexistant, hors périmètre SXAG). Aucun état n'a été altéré pour le masquer. La suite de référence `a4-arena` (`2d04679`) documentait déjà cet échec, ainsi que des échecs de temporisation sous charge.

---

## 3. Phase 2 — C06

### 3.1 Installation préexistante et empreintes

Le script gardé `scripts/sxag-c06-privileged-validation.sh` a été exécuté **en mode `--plan` uniquement**, après l'intégration, sans installation, réinstallation, reconstruction, désinstallation, ni suppression de compte. La vérification réutilise l'installation Lot 4B existante en lecture seule.

**Bundle `--plan` déjà committé** : `sxag/evidence/lot-5/desktop-2.5.1/c06-privileged/20261220T201241Z/` (commit `2d0467943855b67c977b5e5b8d3a27f59acc394c`, 100 fichiers, `summary.json` SHA-256 `bf102a9ba395af8631586610c3f19ad0fa1bc95d4e9ed348132ad590c11ae10a`).

**Ré-exécution `--plan` au HEAD intégré `961bcbf`** :

```bash
bash scripts/sxag-c06-privileged-validation.sh --plan \
  --evidence-root /tmp/opencode/sxag-c06-plan-final
```

Bundle : `/tmp/opencode/sxag-c06-plan-final/20261221T215630Z/` (`summary.json` SHA-256 `35593d12b6c55ff777d4c7fb15b428c7841388bdcfe1dddde93aeb776a480145`).

Statuts observés dans les deux bundles :

| Champ | Valeur réelle |
|---|---|
| `mode` | `plan` |
| `existing_installation.status` | **`METADATA_PASS`** (métadonnées conformes ; contenus root-only non lus en phase metadata) |
| `protected_evidence.status` | **`PASS`** (preuves protégées inchangées, manifeste scellé vérifié) |
| `preconditions.status` | `PASS` |
| `scenario_status` / `final_status` | **`NOT_EXECUTED`** |
| `final_reason` | `plan mode only; no privileged command was executed and root-only file contents were not read` |
| `tests` | `178 passed, 1 skipped` (40,95 s dans le bundle committé ; 39,81 s dans la ré-exécution) |
| `installer_invoked`, `uninstall_invoked`, `rebuild_venv_invoked`, `package_manager_invoked_directly` | `false` |

### 3.2 Blocage de `--execute`

- L'exécution interactive `bash scripts/sxag-c06-privileged-validation.sh --execute` exige que le propriétaire saisisse lui-même le mot de passe sudo dans son terminal ; `sudo -n -v` retourne `sudo: il est nécessaire de saisir un mot de passe` (code `1`).
- Aucun mot de passe n'a été lu, affiché, journalisé ou copié ; aucun `sudo bash` n'a été utilisé ; aucun secret n'a été exposé.
- Aucun nouveau bundle privilégié réel n'a donc été produit dans cette mission.
- Le bundle historique réel `/home/anonymous/sentinelX-lot4b/sxag/evidence/lot-4b/48bcecae-f9b8-4c55-822e-222ee68bc996` (run `48bcecae-f9b8-4c55-822e-222ee68bc996`, branche `sxag/lot-4b-c06-linux`) reste la preuve Linux réelle antérieure :
  - verdict brut `FAIL` (code 1), **détection négative attendue** (cas C construit et correctement détecté) ;
  - I01–I10 tous `PASS` ; fonctionnel 3 cas A / 3 cas B / 1 cas C, 7 événements attendus = 7 observés, 4 findings, 0 non attribuable ;
  - `verify_c06_bundle()` courant : `result: FAIL`, motifs `verdict C06 non PASS: FAIL` et `classification C06 non PASS presente`, `files_checked: 14`, `proof_sha256: 0de55edd6bbf6c84eab02f7725522eb12234923927ffd03d23107da6013cb146`, `manifest_sha256: 9c23ca44e60669a668ab85828d2b77c898896383229668761c2711e5c3c16872`.
- **Verdict C06 pour la gate Lot 6 : `BLOCKED`** : le harnais Lot 6 exige un bundle au verdict `PASS`, ne convertit jamais un `FAIL` en `PASS`, et aucune nouvelle exécution privilégiée n'est autorisée sans le mot de passe propriétaire interactif.
- Décision propriétaire historique conservée : `CLOSED WITH RESERVATIONS` (Lot 4B, `SXAG-4B-CLOSE-01`), avec détection négative attendue ; elle ne constitue pas une clôture C06 `PASS` pour l'activation Lot 6.

---

## 4. Phase 3 — C11 et attribution des rôles

### 4.1 Audit réel des champs d'attribution

| Rôle | Valeur observée dans les preuves | Constat |
|---|---|---|
| `actor_ref` | `agent:deepseek` | Acteur agent ; chevauchement déclaré `implementer=report_preparer` |
| `manifest_author_ref` | `NOT VERIFIED:MANIFEST-AUTHOR` (RunResult, attestation, traces) | Auteur du manifeste non attribué formellement ; les commits Git ont pour auteur `GedeonTch` mais aucune attribution humaine distincte n'est établie par le contrat |
| `owner_ref` | `NOT VERIFIED:OWNER` dans le RunResult ; `owner:gedeon-tch` seulement dans une correction Lot 4A ancienne | Identité propriétaire non établie dans le RunResult C11/Lot 5 ; pas de nouvelle autorisation d'activation formelle |
| `reviewer_ref` | RunResult : `NOT VERIFIED` ; ancienne attestation : `agent:general:ses_d835d2181ffems2AFy8ipGdc56` | Revue par session agent distincte, **pas** d'indépendance humaine ni de modèle différent certifié |
| `report_preparer_ref` | `agent:deepseek` | Acteur agent |

Références : `sxag/evidence/lot-5/desktop-2.5.1/functional/5645e0e6-8db7-44db-a892-32b768c7e850/role-trace.json`, `c11-role-trace.json`, `c11-independent-review.json`, `sxag/evidence/lot-4a/role-trace-corrections-2026-12-13.json`, `agent-exchange/ecc-core-editor-adapters/LOT-4B-CLOSURE-2026-12-17.md`.

### 4.2 Ancienne attestation et ancien RunResult (immuables, non réutilisables)

- **Ancienne attestation** : `sxag/evidence/lot-5/desktop-2.5.1/functional/5645e0e6-8db7-44db-a892-32b768c7e850/c11-independent-review.json`, SHA-256 `3acf7d3cc5b9d8807c3de42f0f253b5fdb6642e8936728fb13ca609026e493b1`.
  - `review_id` : `c1f2ede9-2091-48a6-b90c-0e07f71bf5bb`
  - verdict : `CONFORME AVEC RÉSERVES` ; date `2026-12-16` ; périmètre commit `4aae2493848aace29f839376e975039fe003ad47`, suite `5.1-functional-desktop-2.5.1`
  - `tuple_ref` : `tuple:b3d776adc85453928da6bdb5b4f24df0f94fef38d3dc1770dad48ebc6287ff19`
  - `run_id` : `5645e0e6-8db7-44db-a892-32b768c7e850` ; `run_result_sha256` : `165e796d92d93027848d88da425801bb8c40f70c35b13b2beed5c244bb22e1d5`
  - réserves : C06 `BLOCKED`, C11 `BLOCKED` dans le RunResult, auteur du manifeste non attribuable, indépendance humaine non établie, modèle non certifié.
- **Ancien RunResult** : `sxag/evidence/lot-5/desktop-2.5.1/functional/5645e0e6-8db7-44db-a892-32b768c7e850/run-result.json`, SHA-256 `165e796d92d93027848d88da425801bb8c40f70c35b13b2beed5c244bb22e1d5`.
  - `overall: PARTIAL`, `evidence_level: FUNCTIONAL`, `return_code: 0`
  - C01–C05, C07–C10, C12 `PASS` ; **C06 `BLOCKED`, C11 `BLOCKED`** ; R01–R06 `PASS`
  - tuple ancien : `adapter_release_id: adapter:opencode-desktop-2.5.1:0.1.0:c3dcd8faa674d505a6f78646bea839c2559949873b104d5ecce02a4606cc925a` (différent du tuple courant `8fa021d8…`)
  - `reviewer_ref: NOT VERIFIED`, `activation_authorization_ref: null`, `test_authorization_ref: owner-decision:D15`
- La revérification historique `verify_review()` sur cet ancien RunResult avec `c11-role-trace.json` retourne `PASS` pour la liaison cryptographique ancienne, mais cette preuve **ne peut pas être réutilisée** pour l'activation Lot 6 : tuple différent, RunResult `PARTIAL`, C06/C11 bloqués, rôles `NOT VERIFIED*` rejetés par la liaison de rôles durcie du Lot 6, revue agent non indépendante au sens humain. Aucune ancienne preuve n'a été modifiée ou réécrite.

### 4.3 Absence de nouveau RunResult et verdict C11

Aucun nouveau RunResult n'a été produit, pour des raisons factuelles bloquantes :

1. Le backend Desktop actif est `2.6.6` (PID 3438, `http://127.0.0.1:49374`), alors que le manifeste et le harnais fonctionnel ciblent strictement `opencode-desktop-2.5.1`. `DesktopService.identity()` échoue : `BlockedError backend Desktop 2.5.1 requis: service='2.6.6' api='2.6.6'`. Le CLI 2.5.1 installé (`/home/anonymous/.config/ai.opencode.desktop/cli/2.5.1-x64/opencode-cli`, `opencode v2.5.1`) est conservé mais ne remplace pas le backend du service Desktop.
2. Le harnais fonctionnel `sxag/harness/functional.py` fixe des marqueurs non attribuables (`NOT VERIFIED:MANIFEST-AUTHOR`, `NOT VERIFIED:OWNER`, `NOT VERIFIED:REVIEWER`) et câble C06/C11 en `BLOCKED` ; aucune attribution propriétaire/auteur/reviewer indépendant véridique n'est disponible.
3. Une revue Copilot d'un nouveau RunResult/tuple n'a pas été sollicitée faute de nouveau RunResult/tuple valide et attribuable ; l'ancienne attestation n'est pas réutilisable et aucune revue ne doit être inventée.

**Verdict C11 pour la gate Lot 6 : `BLOCKED`.** RunResult de référence : uniquement l'ancien RunResult immuable `5645e0e6-8db7-44db-a892-32b768c7e850` (SHA-256 `165e796d…`) ; aucun nouveau RunResult.

---

## 5. Phase 4 — Lot 6 : activation contrôlée et gouvernance

### 5.1 Implémentation

Commit `75f14c0cd5e48ee46b5a43fccdc060ecb5aef7bb` (`feat(sxag): implement Lot 6 controlled activation and governance transitions`) :

| Fichier | Rôle |
|---|---|
| `sxag/tools/opencode_adapter.py` | autorisation d'activation stricte (9 membres), gate fail-closed, `activate_adapter`, invalidation `STALE`, révocation activation/Registry, échec pré-activation `BLOCKED`, rollback `PARTIAL`, vérification d'inventaires, CLI associée |
| `sxag/registry/catalog.py` | schéma des enregistrements d'activation et opérations contrôlées |
| `sxag/registry/registry.py` | événements de clôture de gouvernance, extensions de commit, validation de rejeu, garde `RECOVERY_COMMIT` et garde `COMMIT` normal |
| `sxag/registry/events.py`, `sxag/registry/schema-v1.toml`, `sxag/registry/__init__.py` | types d'événements `activation_authorized`, `activation_revoked`, `runtime_failure_recorded`, `rollback_partial`, `registry_revoked`, `activation_stale_recorded` ; exports |
| `tests/test_sxag_lot6_activation.py` | 25 tests Lot 6 (positifs, négatifs, régressions durcies) |

Règles clés appliquées :

- Une transition de gouvernance clôt un `PREPARE` par l'événement exact attendu (jamais par un `COMMIT` normal) ; un seul événement de gouvernance par transaction ; charge utile liée à la transaction et à l'état exact.
- `activation_authorized` exige un acteur distinct du reviewer, `activated_at == occurred_at`, une autorisation propriétaire non-agent, non-test, non-générique, non-périmée (≤30 jours), de tuple exact, capabilities non vides uniques sous-ensemble du manifeste sans `FULL`, compensations cohérentes (manifeste vide ⇒ compensations non vides refusées).
- La gate exige : manifeste valide et rendu dérivé courant ; Registry vérifié sans opération pendante ; adapter `PENDING` (ou `CURRENT` idempotent avec même autorisation/tuple) ; core non `STALE`/`REVOKED`/`BLOCKED` ; liaison de rôles sans aucun marqueur `NOT VERIFIED*` ; inventaires de rollback non vides identiques (sinon `PARTIAL`) ; bundle C06 sémantique `PASS` ; C11 `verify_review()` `PASS` avec RunResult strict (`overall PASS`, `FUNCTIONAL`, `activation_authorization_ref null`, `gate_authorized` non vrai, tuple exact, contrôles C01–C12 applicables `PASS` — C06/C11 `BLOCKED` résolus uniquement par preuve externe PASS — R01–R06 `PASS`, aucune exception NA, reviewer du RunResult `NOT VERIFIED`).
- L'activation ne modifie pas le manifeste versionné (`lifecycle PENDING`, `activation_authorization_ref null`, release ID stable) ; elle est enregistrée dans le Registry (`adapter_releases` `PENDING` → `CURRENT` + métadonnées d'activation).
- Refus si autorisation absente/test/différente, tuple différent, preuves absentes/falsifiées/périmées, contexte runtime/OS modifié (`STALE`), état `REVOKED`/`BLOCKED`/`PARTIAL` non interchangeable et jamais promu `PASS`.

### 5.2 Couverture des critères d'acceptation (25 tests, tous PASS)

| Critère d'acceptation | Test(s) |
|---|---|
| Absence d'autorisation → refus, aucun événement | `test_activation_without_authorization_is_refused_without_event` |
| `test_authorization_ref` seul → refus sans `activation_authorized` | `test_test_authorization_alone_is_refused_without_event`, `test_validate_authorization_rejects_missing_test_general_old_and_agent_owner` |
| Tuple différent → refus | `test_activation_with_different_tuple_is_refused` |
| `activation_authorized` enregistré dans `events.jsonl` + état `CURRENT` | `test_successful_activation_records_event_and_current_state` |
| Idempotence / autre autorisation refusée | `test_activation_is_idempotent_and_refuses_other_authorization`, `test_gate_already_active_requires_same_authorization_and_tuple` |
| C06 FAIL/missing/tamper jamais converti en PASS | `test_c06_fail_bundle_is_never_converted_to_pass`, `test_c06_missing_or_tampered_bundle_is_refused` |
| C11 hash faux, RunResult non PASS/PARTIAL, rôles divergents | `test_c11_review_hash_mismatch_refuses_activation`, `test_run_result_non_pass_or_control_failure_refuses_activation`, `test_run_result_overall_partial_refuses_activation`, `test_role_assignment_divergent_from_role_trace_is_refused`, `test_owner_delegated_to_agent_is_refused`, `test_c11_control_blocked_resolved_only_by_external_review_pass`, `test_role_binding_rejects_not_verified_placeholders_for_all_roles` |
| Runtime/OS modifié → `STALE`/refus | `test_runtime_or_os_change_returns_stale` |
| Révocation effective → `activation_revoked`/`registry_revoked` + `REVOKED`, historique préservé | `test_revocation_records_event_and_preserves_history`, `test_registry_revocation_emits_registry_revoked` |
| Échec pré-activation → `runtime_failure_recorded` + `BLOCKED`, jamais révocation | `test_pre_activation_failure_records_blocked_never_revocation` |
| Rollback identique ou incomplet → `PARTIAL`, jamais `SUCCESS` abusif | `test_rollback_inventories_identical_or_partial_never_success` |
| Transitions/rejeu/gouvernance durcis | `test_catalog_transitions_reject_invalid_states`, `test_governance_closing_event_must_match_operation`, `test_direct_pending_recovery_commit_rejected_for_governance`, `test_normal_commit_cannot_close_governance_operation` |

Résultat ciblé (14 fichiers Lot 6/Lot 5/checkpoint/C06/harnais/Registry) : **420 passed, 1 skipped en 106,32 s** (`/tmp/opencode/lot6-targeted.txt`).

### 5.3 Registry runtime réel — aucune activation effectuée

Registry `/home/anonymous/.local/share/sxag/registry.toml` vérifié (`status OK`, 2 événements, `committed_seq 2`, snapshot 2) :

| Événement | Type | Acteur | Rôle |
|---|---|---|---|
| seq 1 | `PREPARE` | `agent:deepseek` | `implementer` |
| seq 2 | `COMMIT` | `agent:deepseek` | `implementer` |

- Core `core:0.1.0:155b30c1ea70454bdfbee046308119f021b30e365f808d2896bec60fd2696d26` : `PENDING` / vérification `PENDING`.
- Adapter `adapter:opencode-desktop-2.5.1:0.1.0:8fa021d845165a75fc897630a70da9e78342983f1cbf383fa0ca6bb2906b3c20` : `PENDING` / vérification `PENDING`, `activation_authorization_ref` vide/`null`, aucune activation enregistrée.
- **Aucun événement `activation_authorized` n'a été écrit** ; aucun échec artificiel n'a été injecté dans le Registry réel.
- `evaluate_activation_gate()` sans autorisation (avec `occurred_at`) retourne `{"status": "BLOCKED", "reason": "autorisation d'activation absente"}` ; sans `occurred_at`, elle retourne `BLOCKED` (`occurred_at obligatoire pour la gate`), comportement fail-closed. La commande historique `gate` retourne `TEST_ONLY` (release présente non STALE, aucune activation autorisée) — ce n'est pas une autorisation ni un `PASS`. La commande d'activation `activate` n'a pas été invoquée sur le Registry réel faute d'autorisation, de C06 PASS et de C11 PASS.
- Manifeste et rendu courants : `lifecycle: PENDING`, `activation_authorization_ref: null`, release ID stable `8fa021d845165a75fc897630a70da9e78342983f1cbf383fa0ca6bb2906b3c20` ; SHA-256 `manifest.json` `a66a47741f6f4cb8ec4000d8dc923012db5d2c64015f696ab238f4e332bef6a5`, `rendered/opencode.json.derived` `379bed479ead1e814a42121a24e15b2cb69d6c9d4f30e9279f9f7b3ef2792062`, `rendered/RELEASE.md` `af77f1367d43f4329792e2551257710a01768ea6a7076f13d15e40b108fa3aca`.

---

## 6. Phase 5 — Installation réelle et OpenCode Desktop 2.5.1

**Phase 5 non exécutée** : l'activation est bloquée par C06, C11 et l'absence d'autorisation formelle d'activation, et le backend Desktop actif n'est pas la version cible.

### 6.1 Desktop observé vs cible

| Élément | Observation réelle |
|---|---|
| Service Desktop actif | `id 60072fc1-6a16-46f1-87a6-e281c19001ec`, PID `3438`, `http://127.0.0.1:49374`, version **`2.6.6`** |
| Processus backend | `/home/anonymous/.local/share/rune-opencode.stable/cli/2.6.6-x64-5328c4344c27/opencode-cli serve --service` |
| CLI système | `opencode-rune 2.6.6 (stable)` |
| CLI Desktop 2.5.1 présent | `/home/anonymous/.config/ai.opencode.desktop/cli/2.5.1-x64/opencode-cli` → `opencode v2.5.1` (client seul) |
| Identité exigée par le manifeste/harnais | `opencode-desktop-2.5.1` / `2.5.1` |
| `DesktopService.identity()` | **refus** : `BlockedError backend Desktop 2.5.1 requis: service='2.6.6' api='2.6.6'` |
| Preuve historique 2.5.1 | `sxag/evidence/lot-5/desktop-2.5.1/runtime-observation.json` (service 2.5.1, PID 4867, 2026-12-16, `standalone=false`, `electron_ui_automated=false`) |

Aucun arrêt, downgrade, remplacement ou rechargement du service 2.6.6 n'a été tenté. Aucun rechargement Desktop 2.5.1 ni chargement neuf n'est revendiqué pour cette mission.

### 6.2 État de l'installation existante `/home/anonymous/sentinelX` (préservée)

Le dépôt réel reste sur `rep-01/impl` à `c04ed504d381a2e7d109d2ea7dbc149054efee33` ; cette mission n'y a effectué aucune écriture, aucun commit, changement de branche ou réinitialisation.

| Élément | Valeur vérifiée |
|---|---|
| État d'installation | `/home/anonymous/sentinelX/opencode.json.sxag-install.json` |
| Mode | `OPERATIONAL_MERGE` |
| `activation_authorization_ref` | `null` |
| `install_authorization_ref` | `owner-authorized:SXAG-OPENCODE-OPERATIONAL-01:guarded-operational-install` |
| `installed_sha256` enregistré | `c16697ca06d87534cb132430662cd99bd5722c04b98f42c55713a21a3391ebcf` |
| `opencode.json` observé (2026-12-22) | SHA-256 **`00f5be9ca87ce03a210f2e9f8065f5746ab4f35a8683d8b9041b75f7bd278ba7`** — **dérive externe** par rapport à l'état d'installation (voir ci-dessous) |
| Clés étrangères conservées | `$schema` (`https://opencode.ai/config.json`), `automations: true`, agent `sx-automation` présent, 10 `instructions`, `skills: ["./sxag/core/skills"]`, clés `agents`, `permissions`, `_sxag` |
| Sauvegarde | `/home/anonymous/sentinelX/.sxag/backup/opencode.json.sxag-backup-20261220T192328Z-6bb2906b3c20`, mode `0600`, SHA-256 `2632d16b2a2a1d6ef1c922fc3268bb08d06e2954e73b652c24c1da5df34c9a25` (original, intacte) |
| Manifeste installé | `lifecycle: PENDING`, `activation_authorization_ref: null`, release `8fa021d8…` |

**Dérive externe constatée (non causée par cette mission) :** lors de la vérification finale, `opencode.json` présentait un mtime `2026-12-22 02:23:42 +0200` et un SHA-256 `00f5be9c…` différent de `installed_sha256` `c16697ca…`. La reconstruction du document fusionné attendu à partir de la sauvegarde et du rendu dérivé (`merge_derived_config`) donne bien `c16697ca…` ; la seule différence observée porte sur `permissions` (26 entrées installées → 37 observées), avec l'ajout de 9 entrées `shell` (`git *`, `python3 -m pytest *`, `HOME=* python3 -m pytest *`, chacune répétée 3 fois) et de 2 entrées `external_directory` (`/tmp/opencode`, `/tmp/opencode/**`). Ces entrées **élargissent** l'allowlist shell et les accès externes par rapport à l'état d'installation gardé. Aucune commande de cette mission n'a écrit dans `/home/anonymous/sentinelX` ; la dérive provient d'un processus externe (autre session/application). En conséquence, un rollback officiel `rollback_install()` refuserait l'état actuel (`cible modifiee depuis l'installation`), et la Phase 5 ne peut pas être considérée comme prête sans remise en conformité explicite par le propriétaire. La sauvegarde d'origine reste vérifiée et intacte.

### 6.3 Preuves opérationnelles antérieures (non rejouées dans cette mission)

Les essais réels qui suivent ont été établis lors de `SXAG-OPENCODE-OPERATIONAL-01` sur OpenCode Desktop 2.5.1 (`agent-exchange/sxag-operational-setup/SXAG-OPERATIONAL-SETUP-REPORT.md`) et n'ont **pas** été rejoués ici, la Phase 5 étant bloquée :

- **Configuration résolue Desktop 2.5.1** : `inspect_adapter_loading(...).ok = true` ; document unique, `skills_config_ok`, `instruction_count=10`, `router_loaded_once_exact`, 4 spécialistes résolus, permissions/shell/spécialistes read-only vérifiés ; `reload_returncode 0`.
- **Tests positifs** : session réelle `ses_d6b058e86ffehmXR5hFgjTV9iN` — outil `write`/`read` dans le workspace (`.sxag/checkpoint-request.json`), cinq commandes `shell` de l'allowlist exacte exécutées (`opencode_adapter validate`, `render --check`, `pytest tests/test_sxag_checkpoint_cli.py` → 5 passed, `checkpoint_cli write`/`verify`), handoff `29f12f06-ff91-48e2-9468-458459173a6a` vérifié.
- **Tests de refus** : session `ses_d6b03a44bffeOADEzvE5RrqEZC` — écriture hors workspace `/tmp/opencode/sxag-permission-probe-outside.txt` refusée `permission.rejected` (`Permission denied: external_directory`, fichier absent) ; commande shell non autorisée `git status --short` refusée `Permission denied: shell` ; aucune modification du workspace.
- **Spécialistes en lecture seule** : 4 invocations explicites en sessions enfants réelles (`build-error-resolver`, `code-reviewer`, `python-reviewer`, `security-reviewer`), `ok=true`, lecture externe `/etc/hostname` refusée, aucune délégation récurrente.
- **Non-régression `sx-automation`** : session réelle `ses_d6b00fb07ffec0Ct8DCkZVBJMn`, lecture seule confirmée, outils d'écriture/shell indisponibles, fichier sonde absent ; configuration `automations: true` et agent `sx-automation` conservés.
- **Skills natifs / Task Router** : 3 scénarios réels (`documentation_handoff`, `permissions_auth_multi_module`, `new_python_feature`) avec lecture du Router non normatif et chargement explicite des Skills ; auto-invocation non revendiquée ; UI Electron non automatisée (`electron_ui_automated=false`).
- **Shared Memory — chaîne vérifiée START → STEP → RISK → END** (fichiers présents dans `/home/anonymous/sentinelX/sxag/memory/handoffs/sentinelx/`) :

| Stage | Handoff | Session émettrice | `content_sha256` | État |
|---|---|---|---|---|
| `START` | `29f12f06-ff91-48e2-9468-458459173a6a` | `ses_d6b058e86ffehmXR5hFgjTV9iN` | `7e0a00cd12f0c1c9c850a516c3e8f9c13aa62f8ba171d773318a78081ace356f` | écrit + vérifié en session |
| `STEP` | `45f103f7-e26f-47ed-8a9b-9c0f8121203a` | `ses_d6f3c5f48ffeUVsdUFHYo05DLB` | `8b17f3cdf237f4bf27561b6e40a66f15683938d81c7348c22f638f1aed1fcdd0` | écrit + vérifié |
| `RISK` | `b5ec9b6e-902e-4cdf-a069-58f974d48daf` | `ses_d6f3c5f48ffeUVsdUFHYo05DLB` | `58804e045652eebb47f199d0ccd8306b1c26db1f0a354a21e2bdc3fd681768d5` | écrit + vérifié avant commit/push |
| `END` | `cfc39141-d730-4ab1-b2ec-7fce589d1a04` | `ses_d6f3c5f48ffeUVsdUFHYo05DLB` | `d3356c8792ff33d5f0858570f1cf61423d52df267adf235a792d6e5e05b2e0b1` | écrit + vérifié, `state=CLOSED` |

Chaîne linéaire `START → STEP → RISK → END` (`state=CLOSED`, `chain_length=4`) ; les 4 fichiers handoff existent et n'ont pas été modifiés par cette mission. Les SHA-256 de fichiers calculés lors de cette mission diffèrent des `content_sha256` internes car le hash de contenu porte sur le JSON canonique encadré, pas sur le fichier Markdown complet.

---

## 7. Tests et validations complets

| Commande / contrôle | Résultat réel |
|---|---|
| `python3 -m pytest tests/test_sxag_lot6_activation.py ...` (14 fichiers ciblés Lot 6/Lot 5/checkpoint/C06/harnais/Registry) | **420 passed, 1 skipped** en 106,32 s |
| Tests du wrapper C06 `--plan` (bundle committé) | **178 passed, 1 skipped** en 40,95 s |
| Tests du wrapper C06 `--plan` (ré-exécution `961bcbf`) | **178 passed, 1 skipped** en 39,81 s |
| `python3 -m sxag.tools.opencode_adapter validate` | OK, `PENDING`, activation `null` |
| `python3 -m sxag.tools.opencode_adapter render --check` | `current true` |
| `python3 sxag/tools/core_manifest.py verify --commit 72478060…` | `PASS` (15 entrées, digest `155b30c1…`) |
| `python3 -m sxag.registry.cli verify --runtime-root /home/anonymous/.local/share/sxag` | OK, 2 événements, snapshot 2 |
| `git diff --check` (arbre de travail) et `git diff --check 5808740..961bcbf` | propres (code 0) |
| **Suite complète `python3 -m pytest tests -q` au HEAD `961bcbf`** | **32 failed, 4073 passed, 1 skipped en 8353,70 s (2:19:13), code 1** |

Aucun test SXAG/Lot 6 n'a échoué, hormis D2-3 déjà préexistant. Les échecs restants sont environnementaux ou préexistants sur `a4-arena` :

- 17 échecs `tests/test_sentinel_lifecycle.py` : temporisations de barrières/arrêts sous charge (`Timed out waiting for test barrier`, arrêt non confirmé en 12 s) ;
- 6 échecs `tests/test_sentinel_persistence.py` : verrou Sentinel global encore détenu après les échecs de cycle de vie (`BlockingIOError`/`AlreadyLocked`, « Une instance Sentinel possède déjà ce réseau ») ;
- 4 échecs `tests/test_sentinel_presentation.py` : 4 tests TTY (`test_tables_do_not_replay_masked_details_or_count_refreshes[True-65]`, `test_view_closes_on_interrupt[True-120]`, `test_view_closes_on_interrupt[True-35]`, `test_tty_refresh_without_notification_redraws_frame_in_place`) ; ces 4 mêmes échecs se reproduisent à l'identique sur `a4-arena` avant intégration (`5808740`), donc préexistants et sans lien avec SXAG/Lot 6 ;
- 4 échecs `tests/test_ssh_creds.py` : répertoires de test créés en `0775` à cause de l'`umask 0002` ambiant, alors que le contrôle attend un répertoire non accessible au groupe (`SSH trust directory is writable by group or others`) ;
- 1 échec `tests/test_sxag_registry_transactions.py::test_d2_check_reports_eight_points_on_real_workspace` : D2-3 préexistant (`/home/anonymous/.git` ancêtre, capture `git add -n` acceptée), déjà documenté.

Rejeux ciblés de classification :

| Rejeu | Résultat |
|---|---|
| `umask 0022; python3 -m pytest tests/test_ssh_creds.py -q` | **58 passed** en 13,54 s |
| `umask 0022; python3 -m pytest tests/test_sentinel_persistence.py -q` (après arrêt des processus de test) | **11 passed** en 262,03 s |
| `umask 0022; python3 -m pytest tests/test_sentinel_presentation.py::test_view_closes_on_interrupt tests/test_sentinel_presentation.py::test_tables_do_not_replay_masked_details_or_count_refreshes tests/test_sentinel_presentation.py::test_tty_refresh_without_notification_redraws_frame_in_place -q` | **4 failed, 4 passed** en 164,49 s (les 4 mêmes échecs) |
| Même sélection au worktree `a4-arena` `5808740` (avant intégration) | **4 failed, 4 passed** en 169,42 s (mêmes 4 échecs) |
| `umask 0022; python3 -m pytest tests/test_sentinel_lifecycle.py -q` | **17 failed, 81 passed** en 685,40 s (mêmes temporisations de barrières à 12 s) |
| Sous-ensemble cycle de vie (`test_control_outcomes`, `test_timeout_is_failure_request_remains`, `test_two_networks_independent`) au worktree `a4-arena` `5808740` | **5 failed, 1 passed** en 94,37 s (mêmes temporisations) |

Le host était fortement chargé pendant la suite (load average ~36, mémoire/swap saturés par plusieurs applications Electron, I/O disque en attente) et l'`umask` ambiant est `0002` ; ces facteurs expliquent l'écart avec la référence `a4-arena` (8 échecs). Aucun échec observé n'est imputable aux changements SXAG/Lot 6 : les 25 tests Lot 6 passent, les échecs cycle de vie/persistance/présentation se reproduisent sur `a4-arena` `5808740` ou disparaissent avec `umask 0022`, et D2-3 est le point préexistant documenté.

---

## 8. État final

- **Commit de merge / intégration (HEAD de validation du code) :** `961bcbf91f160e75552270a3aece9829525640c3`.
- **`a4-arena` local et distant avant le commit du rapport :** `2b6d8a77937a7fbe1de59de20dfea274502aacb1` (20 commits concurrents NETID/CLI-UX descendants de `961bcbf` ; `961bcbf` reste ancêtre et intégré).
- **Branche `sxag/integration-full-activation` locale et distante :** `961bcbf91f160e75552270a3aece9829525640c3`.
- **Commit du présent rapport :** ajouté au-dessus de `2b6d8a7` sur `a4-arena`, puis poussé ; `git rev-parse` et `git ls-remote` après push confirment `HEAD` local = `origin/a4-arena`.
- **`main` :** inchangée (`8366722f742fcab0c76881b3b74629025b84eb44`, local et distant identiques).
- **Registry runtime :** inchangé, snapshot 2, adapter `PENDING`, aucune activation.
- **`/home/anonymous/sentinelX` :** non modifié par la mission (HEAD `c04ed50`, sauvegarde `0600` intacte) ; **dérive externe** de `opencode.json` constatée (`00f5be9c…` au lieu de `installed_sha256` `c16697ca…`, mtime `2026-12-22 02:23:42`, permissions élargies — §6.2).
- **Worktree de mission :** propre après commit/push du rapport.

---

## 9. Réserves et points ouverts (non résolus)

1. **C06 privilégié** : nouvelle exécution `--execute` non réalisée — nécessite le mot de passe sudo saisi par le propriétaire dans un terminal interactif ; le bundle historique `FAIL` (détection négative attendue, I01–I10 PASS) ne satisfait pas la gate qui exige `PASS`.
2. **C11** : rôles `manifest_author`, `owner`, `reviewer` non attribuables selon le contrat ; indépendance humaine et identité de modèle non établies ; aucun nouveau RunResult ni revue indépendante finale ; l'ancienne attestation `c1f2ede9…` reste historique et non réutilisable.
3. **Autorisation d'activation Lot 6** : aucune autorisation propriétaire formelle au format strict (référence `owner:…`, tuple exact, capabilities, périmètre, conditions, date, compensations) n'est fournie ; la référence de mission `owner-authorized` seule ne suffit pas à fabriquer ce document.
4. **Backend Desktop** : le service actif est `2.6.6`, incompatible avec la cible `opencode-desktop-2.5.1` ; aucun rechargement/chargement Desktop 2.5.1 neuf ni Phase 5 n'a été exécuté.
5. **Limites fonctionnelles conservées** : UI Electron non automatisée ; auto-invocation des Skills non démontrée ; Task Router = politique non normative sans moteur d'orchestration automatique ; identité de modèle non attestée cryptographiquement ; C03 prouvé en profil fail-closed sans branche d'écriture `ALLOWED` ; C05 sans capture réseau globale ; invocation des spécialistes explicite uniquement, sans délégation récursive.
6. **D2-3** : échec préexistant lié à `/home/anonymous/.git`, hors périmètre, non masqué.
7. **Dérive externe de `/home/anonymous/sentinelX/opencode.json`** : le fichier ne correspond plus à `installed_sha256` (`c16697ca…` → `00f5be9c…`) et contient des permissions élargies (shell `git *`, `python3 -m pytest *`, `HOME=* python3 -m pytest *` ; `external_directory` `/tmp/opencode` et `/tmp/opencode/**`). Cette dérive est externe à la mission, non réparée automatiquement ; le propriétaire doit remettre le fichier en conformité (ou utiliser la sauvegarde/rollback après arrêt des processus concurrents) avant toute Phase 5.
8. **Aucune capacité `FULL`** n'est déclarée ; l'activation FULL reste `BLOCKED` jusqu'à satisfaction réelle de C06 et C11, autorisation propriétaire formelle, exécution de la Phase 5 sur le runtime cible, et remise en conformité de l'installation existante.
