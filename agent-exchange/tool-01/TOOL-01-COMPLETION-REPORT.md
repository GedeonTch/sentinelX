# TOOL-01 — Rapport de complétion (L3 lots 4–5, L4, L5, L6, L7)

**Date :** 2026-12-21
**Branche de travail :** `tool-01/completion`
**Base :** `origin/a4-arena` = `8d08f58` (au moment de la création de la branche)
**Commits de la branche :** `79ef193` → `9670041` (7 commits, voir §2), puis
les commits de documentation et de suivi (`ee59325`, `8bd1064`, suivants)
**Publication :** `origin/tool-01/completion` (poussée, `8bd1064` + suivi) ; PR
https://github.com/GedeonTch/sentinelX/pull/6 (vers `a4-arena`, non fusionnée)
**Statut :** `IMPLEMENTATION COMPLETE — REVIEW REQUIRED`
**Fusion vers `a4-arena` / `main` :** non effectuée ; décision réservée au propriétaire.

---

## 1. Objet

Terminer TOOL-01 après les lots déjà acceptés :

- L0 `43fea29`, L1 `095f023`, L2 `f0baff3` ;
- L3 lots 1 `db3c25a`, 2 `98f6992`, 3 `22f6b7a` — acceptés individuellement, non
  réécrits, non re-audités.

Périmètre complété sur cette branche : correction de portabilité
`enum4linux-ng`, L3 lots 4–5 (adaptateurs de production et coordinateur de
confiance), L4 (persistance append-only), L5 (évidence des chemins baseline et
fusion `--relearn`), L6 (projection technique des rapports), L7 (documentation
des capacités Nmap / D1).

Contraintes respectées :

- aucun merge vers `a4-arena` ni `main` ;
- aucune réouverture de SCAN-SUDO-01, SENTINEL-NETID-01, FINDINGS-LIST-ENRICHMENT-01 ;
- D-07 : la garde VERIFY CONNECT→SYN est additive dans `cli.py`, le comportement
  de `_run_verify` sans contexte persistant reste `PREVIOUS_UNKNOWN` ;
- D-11/T16 : `--relearn` confirmé à couverture inférieure ne purge plus les
  hôtes/ports fiables non vus ;
- D-12 : aucune purge automatique des observations ;
- contrat JSON T20 inchangé (clés exactes imposées par test) ;
- DEC-05 inchangée (aucune commande `creds` sous root) ;
- UDP jamais `COMPLETE` sans gate SCAN-01.

---

## 2. Commits

| SHA | Titre | Contenu |
|---|---|---|
| `79ef193` | `fix(tool-01): resolve enum4linux-ng from PATH with explicit overrides` | Résolution portable d'`enum4linux-ng` (`shutil.which`, overrides `ENUM4LINUX_NG_PYTHON` / `ENUM4LINUX_NG_SCRIPT`), même résolveur pour `doctor` et `detect/smb_enum.py`. |
| `528c95f` | `feat(tool-01): production adapters and trust coordinator for one-run evidence` | L3 lots 4–5 : `core/scan_adapters.py`, `core/scan_coordinator.py`, branchement TCP/UDP/discovery/OS, `ProducerSnapshot` réel, garde D-07 additive. |
| `449a635` | `feat(tool-01): append-only context and observation persistence (L4)` | Tables `scan_contexts`, `sentinel_scan_contexts`, `sentinel_observations` ; API append-only ; transaction atomique contexte + observations. |
| `a3bf636` | `feat(tool-01): baseline write paths record their evidence (L5)` | `sentinel/baseline_evidence.py` ; évidence de `learn_baseline`, `store_recovered_host_baseline`, `sentinel_replace_baseline`, `sentinel_upsert_baseline_entries`. |
| `162173c` | `feat(tool-01): a reduced relearn preserves unseen reliable hosts (L5)` | Fusion avant `replace=True` : hôtes fiables non vus préservés (D-11/T16), `HOST_UNOBSERVED`, aucune observation fabriquée. |
| `23a772f` | `feat(tool-01): minimal technical coverage in the HTML report (L6)` | `reports/technique_projection.py` (allow-list), bloc « Technical coverage » par machine dans le HTML, T20 intact. |
| `9670041` | `docs(tool-01): document Nmap file capabilities and D1 as diagnostic only (L7)` | `docs/NMAP-CAPABILITIES.md` ; T19 renforcé (CapBnd/CapInh/CapAmb/NoNewPrivs, file cap ≠ CapEff). |

---

## 3. Livraisons par lot

### 3.1 `enum4linux-ng` — portabilité (commit `79ef193`)

- `core/dependencies.py` : `Enum4linuxNgCommand`, `resolve_enum4linux_ng()`,
  `enum4linux_ng_status_detail()`, `_resolve_tool_path()`.
- Plus aucun chemin `/home/anonymous` codé en dur.
- Résolution par `shutil.which` ; overrides explicites `ENUM4LINUX_NG_PYTHON`
  et `ENUM4LINUX_NG_SCRIPT` ; arguments `-A -oJ` conservés.
- `detect/smb_enum.py` utilise le même résolveur.
- Absence d'`enum4linux-ng` = SMB `INDISPONIBLE` seulement (D-06) ; distinction
  absent / échec d'exécution / résultat vide.

### 3.2 L3 lot 4 — adaptateurs de production (commit `528c95f`)

- `core/scan_adapters.py` : un seul `RawNmapResult` par invocation, technique
  lue depuis argv, absence ≠ preuve, complétude copiée et jamais inventée,
  `certify_host_run` / `certify_tcp_run` / `discovery_with_context`.
- `detect/tcp_scan.py`, `detect/udp_scan.py`, `recon/device_fingerprint.py` :
  branches de production servant le contexte et les observations.
- `tests/test_scan_adapters.py` (35 tests).

### 3.3 L3 lot 5 — coordinateur et garde D-07 (commit `528c95f`)

- `core/scan_coordinator.py` : `ProducerSnapshot` réel, coordination des
  résultats d'une invocation, aucune preuve fabriquée.
- `cli.py` : garde D-07 additive uniquement (aucune transition automatique
  CONNECT→SYN vers `VERIFIED`).
- `tests/test_scan_coordinator.py` (15 tests) et `TestD07Guard` dans
  `tests/test_verify.py` (5 tests).

### 3.4 L4 — persistance append-only (commit `449a635`)

- `core/database.py` : `scan_contexts` (base de session), `sentinel_scan_contexts`
  et `sentinel_observations` (base Sentinel).
- Écritures `INSERT OR IGNORE` append-only ; aucun UPSERT destructif ;
  `scan_outcomes` à quatre colonnes inchangé ; aucune contrainte `UNIQUE`
  ajoutée à `baseline`.
- `save_sentinel_cycle()` / `_append_sentinel_cycle()` : contexte et
  observations dans la même transaction ; FK vers le contexte parent.
- Contexte hôte conservé avec `ports=[]` (zéro port ouvert = observation).
- `tests/test_scan_context_store.py` (21 tests).

### 3.5 L5 — évidence baseline et fusion `--relearn` (commits `a3bf636`, `162173c`)

- `sentinel/baseline_evidence.py` : `build_baseline_context()`,
  `build_host_observations()`, `COMPLETENESS_RANK`, `dominant_observations()`
  (rang `COMPLETE > INCOMPLETE > UNKNOWN > TIMEOUT > FAILED > CANCELLED`,
  égalité ⇒ plus récent ; identités jamais fusionnées).
- `learn_baseline` : complétude réelle (`HOST_RETAINED`, `HOST_DEFERRED`,
  `HOST_UNOBSERVED`) ; une observation de couverture inférieure n'efface jamais
  une observation antérieure plus fiable.
- `store_recovered_host_baseline` : contexte et observations atomiques sur le
  chemin événement (`BEGIN IMMEDIATE`) et sur le chemin legacy.
- D-11/T16 : avant `replace=True`, les hôtes du baseline précédent non vus par
  la nouvelle découverte sont **préservés** (ports, MAC, `last_scan`) au lieu
  d'être purgés ; la confirmation `--relearn` ne transforme pas une absence de
  découverte en suppression. Aucune observation n'est fabriquée pour eux.
- `tests/test_baseline_evidence.py` (19 tests, dont 3 dédiés T16) ;
  `tests/test_sentinel_baseline_reliability.py` (77 tests).

### 3.6 L6 — projection technique des rapports (commit `23a772f`)

- `reports/technique_projection.py` : allow-list stricte
  (`technique_effective`, `protocol`, `effective_scope` compacté, `completeness`,
  label, `degraded`, `degradation_reason`, seule option `technique_flag`).
- `reports/generator.py` : contextes lus pour le HTML uniquement.
- `reports/templates/report.html` : bloc « Technical coverage » par module.
- Jamais d'UID, CapEff/CapBnd, chemin local, variable d'environnement, preuve de
  privilège ou secret ; session legacy sans contextes ⇒ aucun bloc.
- Contrat JSON T20 inchangé, vérifié par test sur l'ensemble exact des clés.
- `tests/test_technique_projection.py` (11 tests).

### 3.7 L7 — documentation D1 (commit `9670041`)

- `docs/NMAP-CAPABILITIES.md` : ce que `doctor` lit (file caps, CapEff/Prm/Bnd/
  Inh/Amb, NoNewPrivs, `ping_group_range`, options), pourquoi une capacité de
  fichier n'est qu'un indice, D1 externe/facultatif/jamais automatique, D2 exclu,
  DEC-05 inchangée, validation réelle `[LAB]`.
- `tests/test_dependencies.py` : `CapabilitySnapshot` complet mocké ; une
  capacité de fichier n'est jamais promue en capacité effective (T19).

---

## 4. Écarts et points à ratifier par le propriétaire

1. **Whitelist L3 (§6.6) dépassée.** Les fichiers `core/scan_adapters.py`,
   `core/scan_coordinator.py`, `tests/test_scan_adapters.py` et
   `tests/test_scan_coordinator.py` ne figurent pas dans la whitelist L3 du
   plan (`agent-exchange/tool-01/TOOL-01-L3-IMPLEMENTATION-PLAN.md` §6.6).
   Ils ont été créés pour les lots 4–5 (adaptateurs et coordinateur de
   confiance), qui n'avaient pas de liste de fichiers propre dans le plan.
   Aucun fichier protégé L2 n'a été modifié. **Décision propriétaire requise**
   pour ratifier ces ajouts ou demander un redécoupage.
2. **Colonne additive `observation_json`.** `sentinel_observations` reprend les
   colonnes ratifiées et ajoute `observation_json` pour conserver fidèlement
   `state_origin`, `attribution`, `run_completeness` et `technique`. Migration
   additive, aucune perte, aucun backfill. **À ratifier.**
3. **Tests legacy L5 réécrits.** Deux assertions antérieures à TOOL-01
   (`test_host_that_disappeared_is_pruned_when_unreferenced` et
   `test_host_retired_but_kept_by_an_event_is_not_a_machine`) attendaient la
   purge d'un hôte non vu lors d'un `--relearn` à `active_ips` réduit. D-11/T16
   les supersède : les tests ont été renommés/réécrits et citent la décision.
   **À ratifier avec la sémantique D-11/T16.**
4. **L6 limité au HTML.** La projection technique n'ajoute aucune clé au JSON
   T20 ; le contrat exact est imposé par test. Si le propriétaire souhaite la
   projection dans le JSON, une décision explicite est nécessaire.
5. **D1 reste `[LAB]`.** `doctor` affichait déjà les indices depuis L2 ; L7
   ajoute la documentation et renforce T19. Aucune validation réelle de D1
   n'a été effectuée, D1 n'est pas annoncé supporté.
6. **Environnement :** `python` n'existe pas dans ce shell ; tous les tests ont
   été exécutés avec `python3` / `/home/anonymous/.local/bin/pytest`.

---

## 5. Tests exécutés

Tous les tests ci-dessous ont été exécutés sur `tool-01/completion` avec
`/home/anonymous/.local/bin/pytest` (Python 3.12). Aucun scan réseau réel :
fixtures XML et mocks uniquement.

| Commande | Résultat |
|---|---|
| `pytest tests/test_baseline_evidence.py` | 19 passed |
| `pytest tests/test_sentinel_baseline_reliability.py` | 77 passed |
| `pytest tests/test_sentinel_baseline.py tests/test_sentinel_manager.py tests/test_scan_context_store.py` | 134 passed |
| `pytest tests/test_scan_context.py tests/test_scan_comparability.py tests/test_scan_adapters.py tests/test_scan_coordinator.py tests/test_scan_context_store.py tests/test_verify.py tests/test_scan_outcomes.py` | 522 passed |
| `pytest tests/test_reports.py tests/test_report_nvd_links.py` | 113 passed |
| `pytest tests/test_technique_projection.py` | 11 passed |
| `pytest tests/test_dependencies.py tests/test_platform_runtime.py tests/test_cli_doctor.py` | 77 passed |
| `pytest tests/test_sentinel_baseline.py tests/test_sentinel_baseline_reliability.py tests/test_sentinel_manager.py tests/test_sentinel_persistence.py tests/test_sentinel_persistence_fix.py tests/test_sentinel_monitor.py` | 270 passed |
| `pytest tests/test_smb_enum.py tests/test_cli_doctor.py tests/test_dependencies.py tests/test_platform_runtime.py` | 284 passed |
| `pytest tests/test_cli.py -q -k "SmbEnum or Doctor"` | 10 passed, 98 deselected |

---

## 6. Couverture de la matrice T01–T23

| ID | Statut | Preuve |
|---|---|---|
| T01 | Couvert (lot 1 accepté) | `tests/test_scan_context.py` |
| T02 | Couvert | `sentinel/baseline_evidence.py`, `tests/test_baseline_evidence.py` |
| T03 | Couvert (lot 1 accepté) | `normalize_ports` / `tests/test_scan_context.py` |
| T04–T08 | Couverts (lot 3 accepté) | `tests/test_scan_comparability.py`, `tests/test_verify.py` |
| T09 | Couvert | UDP sans gate jamais `COMPLETE` ; `tests/test_scan_adapters.py`, `tests/test_scan_context.py` |
| T10 | Couvert | `certify_host_run` / discovery 0 hôte complet : `tests/test_scan_adapters.py` |
| T11 | Couvert | OS rc≠0/timeout vs rc0 sans match : `tests/test_scan_adapters.py` |
| T12 | Inchangé | `scan_outcomes` quatre colonnes : `tests/test_scan_outcomes.py`, `tests/test_scan_context_store.py` |
| T13 | Couvert | migration additive/idempotente : `tests/test_scan_context_store.py` |
| T14 | Couvert | contexte hôte + scope avec `ports=[]` : `tests/test_baseline_evidence.py` |
| T15 | Couvert | replace/upsert/recovery, fusion avant DELETE+INSERT, transaction atomique : `tests/test_baseline_evidence.py`, `tests/test_sentinel_baseline_reliability.py` |
| T16 | Couvert | `--relearn` à `active_ips` réduit : `tests/test_baseline_evidence.py::TestReducedRelearnPreservesReliableHosts` |
| T17 | Couvert (L2) | `tests/test_dependencies.py` (options, rc, chemin custom) |
| T18 | Couvert (L2) | `tests/test_cli_doctor.py` (doctor sans écriture) |
| T19 | Couvert | `tests/test_platform_runtime.py`, `tests/test_dependencies.py` (CapBnd/NoNewPrivs/CapAmb/CapInh, file cap ≠ CapEff) |
| T20 | Couvert | Windows : aucun appel POSIX non gardé ; `tests/test_platform_runtime.py` |
| T21 | Couvert (L2) | Scapy indépendant : `tests/test_dependencies.py` |
| T22 | Inchangé | DEC-05 / chemins root : tests credentials existants non modifiés |
| T23 | Couvert | projection minimale sans UID/cap/paths/env : `tests/test_technique_projection.py` |

---

## 7. Réserves et éléments non validés

1. **Aucune validation en laboratoire** de D1 (file caps → SYN/ARP/`-O` réels),
   ni de Windows/Npcap (`[DEFERRED]`, D-08), ni d'un scan réseau réel : les
   tests utilisent des fixtures XML et des mocks.
2. **Réserve DTD du lot 2** : NON PROUVÉ, acceptée et maintenue ; non rouverte.
3. **C26/C28** restent `OWNER_DECISION_REQUIRED` (aucune décision inventée).
4. **UDP** : jamais `COMPLETE` sans gate SCAN-01 ; le gate appartient à
   SCAN-01, non réimplémenté ici.
5. **`sentinel_manager._rebuild_transition_state`** est un chemin de lecture
   (reconstruction en mémoire depuis les événements) : aucune écriture de
   baseline, donc aucune évidence supplémentaire à produire.
6. **Flakiness préexistante** de la suite lifecycle, non attribuée à cette
   branche.
7. **Revue Copilot** : demandée après push ; corrections éventuelles à
   republier avant décision propriétaire.

---

## 8. Non-régression vérifiée

- **A1 / états TCP** : `tests/test_sentinel_baseline*.py`,
  `tests/test_scan_outcomes.py` ; aucun statut de Finding modifié par
  comparaison ou enrichissement.
- **DEC-05** : aucune commande `creds` modifiée ; refus root inchangé.
- **D-07** : `TestD07Guard` (5 tests) ; `_run_verify` sans contexte persistant
  reste `PREVIOUS_UNKNOWN`.
- **T20** : ensemble exact des clés JSON vérifié ; `tests/test_reports.py`
  (113 passed).
- **`scan_outcomes`** : schéma et API à quatre colonnes inchangés.
- **Baseline** : aucune contrainte `UNIQUE` ajoutée ; aucune purge
  automatique d'observation (D-12).

---

## 9. État Git et revue

- Branche `tool-01/completion` poussée sur `origin` (`git ls-remote` vérifié).
  Elle contient les 7 commits d'implémentation, le commit de documentation
  `ee59325`, le commit de suivi `8bd1064` consignant les identifiants de
  checkpoints et la PR, et ce complément de suivi (conflits avec `a4-arena`).
- `origin/a4-arena` a avancé au-delà de la base `8d08f58` (dernier HEAD distant
  observé le 2026-12-21 : `961bcbf`, après intégration de SXAG, REP-01,
  FINDINGS-LIST-ENRICHMENT-01, CLI-01, SCAN-SUDO-01, SCAN-01 et SXAG lot 6).
  La PR #6 est donc en état `CONFLICTING` sur `cli.py`, `detect/udp_scan.py`,
  `reports/generator.py`, `tests/test_cli.py` et `tests/test_smb_enum.py`
  (vérifié par `git merge-tree`). Aucun merge ni rebase n'a été effectué : la
  décision et l'éventuelle résolution de conflits appartiennent au propriétaire.
- Aucun push vers `main`, aucun merge vers `a4-arena`.
- Pull request ouverte vers `a4-arena` (revue requise, merge interdit) :
  https://github.com/GedeonTch/sentinelX/pull/6
- **Revue Copilot : demande non déposable par l'API.** Les tentatives
  `POST /pulls/6/requested_reviewers` avec
  `copilot-pull-request-reviewer[bot]` puis `copilot-pull-request-reviewer`
  répondent `422 Reviews may only be requested from collaborators`, et la
  résolution GraphQL du bot échoue (`Could not resolve user`). La revue Copilot
  n'est donc pas activée/accessible pour ce dépôt au moment de la livraison.
  Action propriétaire : activer Copilot code review sur le dépôt puis demander
  la revue depuis l'UI de la PR #6 (« Reviewers » → Copilot). Le fait est
  consigné en commentaire sur la PR. Les corrections éventuelles seront
  publiées sur la même branche.

---

## 10. Checkpoints SXAG

| Étape | ID |
|---|---|
| START | `a574949a-2259-4ce0-851c-c09283ca3ee5` |
| STEP | `d3e58c92-7bf5-4fc9-a590-2f4eaa80968f` |
| RISK | `57cc82f2-4707-47f7-905b-3ee70460ac66` |
| END | `6129dd13-fd3d-4fab-a575-e0afe1726935` |

Tâche `CP-TOOL-01-COMPLETION`, chaîne vérifiée
(`python3 -m sxag.memory.checkpoint_cli verify`, `chain_length = 4`). Les
handoffs sont écrits dans `sxag/memory/handoffs/sentinelx/` du dépôt principal.
La requête `.sxag/checkpoint-request.json` a été restaurée à son contenu
d'origine après écriture.

---

## 11. Fichiers modifiés (inventaire)

- `core/dependencies.py`, `detect/smb_enum.py` (`79ef193`)
- `core/scan_adapters.py` (nouveau), `core/scan_coordinator.py` (nouveau),
  `detect/tcp_scan.py`, `detect/udp_scan.py`, `recon/device_fingerprint.py`,
  `cli.py` (`528c95f`)
- `core/database.py` (`449a635`, `a3bf636`)
- `sentinel/baseline.py`, `sentinel/baseline_evidence.py` (nouveau)
  (`a3bf636`, `162173c`)
- `reports/generator.py`, `reports/templates/report.html`,
  `reports/technique_projection.py` (nouveau) (`23a772f`)
- `docs/NMAP-CAPABILITIES.md` (nouveau) (`9670041`)
- Tests : `tests/test_dependencies.py`, `tests/test_smb_enum.py`,
  `tests/test_cli.py`, `tests/test_scan_adapters.py` (nouveau),
  `tests/test_scan_coordinator.py` (nouveau), `tests/test_verify.py`,
  `tests/test_scan_context_store.py` (nouveau),
  `tests/test_baseline_evidence.py` (nouveau),
  `tests/test_sentinel_baseline_reliability.py`,
  `tests/test_technique_projection.py` (nouveau), `tests/test_reports.py`
  (vérification uniquement, inchangé).
- Documentation : ce rapport, `docs/IMPLEMENTATION-TRACKING.md`.
