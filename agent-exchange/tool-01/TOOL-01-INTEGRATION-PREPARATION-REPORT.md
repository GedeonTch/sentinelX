# TOOL-01 — Rapport de préparation d'intégration dans `a4-arena`

**Date :** 2026-12-22  
**Agent :** Freebuff (intégration Git, résolution des conflits, validation)  
**Mission :** `TOOL-01-INTEGRATION-PREPARATION-01`  
**Branche source :** `tool-01/completion` — HEAD vérifié `9f3e411f87fa2a211f53ff08574bbbc332b96101`  
**Branche cible :** `origin/a4-arena` — `961bcbf91f160e75552270a3aece9829525640c3` au préflight, puis avancée pendant la campagne à `8e006e42bebee64ecaa8240df42e201c7c869ac5` (intégrations NETID + CLI-UX-01-B et documentation) ; la candidate est mise à jour sur ce HEAD courant  
**Branche candidate :** `tool-01/integration-candidate` (worktree isolé `.worktrees/tool-01-integration-candidate`, merges normaux : `483387c` pour la source, `0af12ab` pour la nouvelle base `8e006e4`)  
**PR :** #6 (ouverte) — **aucune fusion vers `a4-arena` ni `main`**  
**Verdict :** **READY WITH RESERVATIONS**

---

## 1. HEAD source et HEAD cible exacts

| Élément | Valeur |
|---|---|
| `origin/a4-arena` au préflight | `961bcbf91f160e75552270a3aece9829525640c3` (2026-12-21 23:34:57 +0200) |
| `origin/a4-arena` courant (après avance pendant la campagne) | `8e006e42bebee64ecaa8240df42e201c7c869ac5` — 16 commits NETID + CLI-UX-01-B + docs depuis `961bcbf` |
| `origin/tool-01/completion` | `9f3e411f87fa2a211f53ff08574bbbc332b96101` (2026-12-22 00:33:12 +0200) — **conforme au HEAD annoncé** |
| Base commune initiale (`git merge-base` source/a4-arena) | `8d08f5886b23171e66f21421fb799dae9ff23242` |
| Cible retenue pour le worktree | `origin/a4-arena` = `961bcbf` au démarrage, puis mise à jour vers le HEAD courant `8e006e4` (jamais un ancien HEAD conservé comme base finale) |
| Branche candidate | `tool-01/integration-candidate` créée depuis `origin/a4-arena` |
| Commit de merge initial (source) | `483387c` (parents : `961bcbf`, `9f3e411`) |
| Commit de merge de mise à jour de base | `0af12ab` (parents : `3e81742`, `8e006e4`) |
| PR #6 | `state=OPEN` ; non fusionnée |

**Intégrations déjà présentes dans `a4-arena` avant la mission (préservées) :** SCAN-01, SCAN-SUDO-01, CLI-01, REP-01, FINDINGS-LIST-ENRICHMENT-01, T20 (`23a8d04`), SXAG, CONFIDENCE-CLI. NETID et CLI-UX-01-B ne figurent pas dans les commits observés entre `8d08f58` et `961bcbf` au moment du préflight ; aucun code de ces tickets n'a été retiré.

---

## 2. Inventaire des commits TOOL-01 depuis la base commune

| SHA | Sujet |
|---|---|
| `79ef193` | fix(tool-01): resolve enum4linux-ng from PATH with explicit overrides |
| `528c95f` | feat(tool-01): production adapters and trust coordinator for one-run evidence (L3 lots 4–5) |
| `449a635` | feat(tool-01): append-only context and observation persistence (L4) |
| `a3bf636` | feat(tool-01): baseline write paths record their evidence (L5) |
| `162173c` | feat(tool-01): a reduced relearn preserves unseen reliable hosts (L5) |
| `23a772f` | feat(tool-01): minimal technical coverage in the HTML report (L6) |
| `9670041` | docs(tool-01): document Nmap file capabilities and D1 as diagnostic only (L7) |
| `ee59325` | docs(tool-01): record the completion report and tracking status |
| `8bd1064` | docs(tool-01): record PR #6, pushed HEAD and SXAG checkpoints |
| `9f3e411` | docs(tool-01): record a4-arena divergence and PR #6 conflict status |

Diff source (base commune → `9f3e411`) : 27 fichiers, +5779 / −99. Les lots L0–L2 et L3 lots 1–3 déjà acceptés dans `a4-arena` ne sont pas réécrits par la branche.

---

## 3. Analyse des trois écarts et recommandations

### Écart A — Modules hors whitelist L3

**Fichiers concernés :** `core/scan_adapters.py` (931 lignes), `core/scan_coordinator.py` (304 lignes), `tests/test_scan_adapters.py` (578 lignes), `tests/test_scan_coordinator.py` (285 lignes).  
La whitelist L3 lue dans `TOOL-01-L3-IMPLEMENTATION-PLAN.md` (§4.2 / ligne 800) autorise `core/scan_context.py`, `core/scan_comparability.py`, `core/scan_context_README.md`, `detect/tcp_scan.py`, `detect/udp_scan.py`, `recon/device_fingerprint.py`, `cli.py` et certains tests ; elle ne contient pas ces deux modules ni leurs tests.

**Vérifications effectuées :**
- `core/scan_adapters.py` : couche pure, aucun `sqlite3`, aucun `subprocess`, aucun `print()`, aucune I/O ; importe uniquement `core.process_control` (`RawNmapResult`) et `core.scan_context`. Responsabilités : un seul `RawNmapResult` par invocation, technique lue depuis `argv`, complétude copiée d'un certificat, absence ≠ preuve, UDP jamais `COMPLETE`, projection des observations en lignes de stockage. Il fournit `technique_from_argv()` utilisé par la garde D-07 de `cli.py` et par les adaptateurs `tcp_scan_with_context`, `udp_scan_with_context`, `discovery_with_context`, `os_with_context`.
- `core/scan_coordinator.py` : couche pure, aucun `sqlite3`, aucune I/O, aucune mutation de statut ; seul écrivain des chaînes par Finding, publie l'historique au moment de la production et produit un `ProducerSnapshot` réel. Il répond directement à la réserve n° 1 du lot 3 accepté (« absence de producteur réel de `ProducerSnapshot` »).
- Effets sur l'architecture existante : les modules sont additifs. Les fonctions historiques `tcp_scan()`, `udp_scan()`, `discovery()`, `os_detection()` restent inchangées ; les nouveaux adaptateurs sont des chemins dédiés (`*_with_context`) et ne sont pas branchés dans le pipeline CLI de `a4-arena`. La garde D-07 dans `cli.py` est additive.

**Conclusion :** ces fichiers sont **fonctionnellement nécessaires** aux lots L3 4–5 (adaptateurs de production et producteur de `ProducerSnapshot`). Les supprimer viderait ces lots de leur livrable. Leur présence dépasse toutefois la whitelist L3 et doit être ratifiée.

**Recommandation :** **ACCEPTER / ratifier** l'ajout de `core/scan_adapters.py`, `core/scan_coordinator.py` et de leurs deux fichiers de tests comme périmètre explicite des lots L3 4–5. Aucune alternative ne permet de livrer les lots 4–5 sans ces modules.

### Écart B — Colonne `observation_json`

**Fichier principal :** `core/database.py` (tables `scan_contexts`, `sentinel_scan_contexts`, `sentinel_observations` ; API append-only).

**Vérifications effectuées :**
- **Caractère additif :** les trois tables sont créées par `CREATE TABLE IF NOT EXISTS` dans `_create_sentinel_context_tables` et le chemin session ; aucune colonne n'est ajoutée par `ALTER TABLE` destructif, aucun `DROP`, `DELETE` ou `UPDATE` n'est ajouté sur les tables existantes (`assets`, `baseline`, `events`, `scan_outcomes`). `scan_outcomes` conserve exactement ses quatre colonnes (`target_ip`, `module`, `outcome`, `open_ports`) et son UPSERT. `baseline` ne reçoit aucune contrainte `UNIQUE` supplémentaire.
- **Compatibilité anciennes bases SQLite :** une base d'avant L4 ne possède ni `sentinel_scan_contexts` ni `sentinel_observations` ; les lectures détectent l'absence de table et renvoient `None` (pre-L4 distingué de « aucune observation »). À la première écriture, les tables vides sont créées avec `observation_json`, sans toucher aux assets, à la baseline ni aux événements. Les écritures sont `INSERT OR IGNORE` avec un identifiant déterministe (`obs_` + UUID5 de la clé naturelle) ; un cycle et ses observations sont validés dans une seule transaction (`save_sentinel_cycle`, `_append_sentinel_cycle`), un échec n'écrit rien.
- **Colonne absente d'une table existante :** il n'existe **aucun fallback** `PRAGMA table_info` / `ALTER TABLE` pour `observation_json`. Sonde exécutée sur une table `sentinel_observations` existante sans cette colonne : lecture → `OperationalError: no such column: observation_json` ; écriture → `OperationalError: table sentinel_observations has no column named observation_json`. Ce cas ne peut toutefois pas provenir d'une base `a4-arena` ou antérieure à L4, puisque la table elle-même n'existait pas avant `449a635` ; il ne concernerait qu'une base intermédiaire créée par une version précédente de la branche.
- **Conservation des données :** aucune réécriture destructive ; les tests `test_scan_outcomes_keeps_its_four_columns`, `test_scan_outcomes_upsert_is_unchanged`, `test_baseline_gets_no_unique_constraint`, `test_an_old_database_gains_empty_tables_on_init`, `test_missing_sentinel_tables_read_as_none`, `test_context_and_observation_round_trip` (fidélité de `observation_json`) sont présents dans `tests/test_scan_context_store.py`.

**Conclusion :** migration réellement additive et compatible avec les anciennes bases pour le chemin réel (table créée avec la colonne). Réserve documentée : absence de migration défensive si une table `sentinel_observations` préexistait sans la colonne ; ce scénario n'est pas couvert par les tests.

**Recommandation :** **ACCEPTER AVEC RÉSERVE** la colonne `observation_json` et la ratifier. Réserve non bloquante : ajouter ultérieurement une garde `PRAGMA table_info` + `ALTER TABLE ... ADD COLUMN observation_json TEXT NOT NULL DEFAULT '{}'` si le propriétaire veut couvrir une base intermédiaire hypothétique.

### Écart C — Tests legacy D-11/T16

Trois tests legacy ont été **renommés et réécrits** dans `tests/test_sentinel_baseline_reliability.py`, et une assertion d'un quatrième test existant a aussi été ajustée. Tous concernent la sémantique `--relearn` à couverture réduite (D-11/T16 : un `--relearn` confirmé ne dégrade jamais ; l'absence de découverte n'est pas une suppression).

| # | Test | Comportement antérieur | Comportement attendu après D-11/T16 | Preuve que la régression n'est pas masquée | Recommandation |
|---|---|---|---|---|---|
| 1 | `test_host_that_disappeared_is_pruned_when_unreferenced` → `test_host_not_seen_in_reduced_relearn_is_preserved` | Après un relearn à un seul hôte, l'hôte non vu était supprimé des `assets` et ses ports retirés. | L'hôte non vu reste dans `assets` et conserve ses ports (`192.168.1.11:80`). | `sentinel/baseline.py` fusionne désormais les entrées fiables non vues avant `replace=True` (`preserved_entries`, raison `HOST_UNOBSERVED`) ; `tests/test_baseline_evidence.py::TestReducedRelearnPreservesReliableHosts` couvre le cas dédié. | **ACCEPTER** |
| 2 | `test_retired_host_with_event_is_kept_and_marked_inactive` → `test_reduced_relearn_preserves_host_referenced_by_an_event` | L'hôte non vu référencé par un événement était marqué inactif (`active=0`) et compté comme historique (`known_hosts=1`, `active_hosts=1`). | L'hôte reste actif et reste une machine de baseline (`active=1`, `active_hosts=2`, `known_hosts=2`) ; l'événement pointe toujours le même asset. | Même fusion D-11/T16 ; aucune observation fabriquée pour l'hôte préservé (il garde ses observations antérieures). | **ACCEPTER** |
| 3 | `test_host_retired_but_kept_by_an_event_is_not_a_machine` → `test_reduced_relearn_keeps_a_host_with_an_event_as_a_machine` | L'hôte porteur d'événement était retiré des machines (`known_hosts=1`, `active_hosts=1`). | L'hôte reste une machine (`known_hosts=2`, `active_hosts=2`) et l'asset n'est pas supprimé. | Même fusion ; le test vérifie aussi la conservation de la ligne `assets`. | **ACCEPTER** |
| 4 | `test_host_returning_reuses_its_asset_without_double_count` (assertion seule modifiée) | Après relearn réduit, `known_hosts == 1` avant le retour de l'hôte. | `known_hosts == 2` (l'hôte non vu est préservé), puis retour à 2 sans doublon après le second apprentissage. | Cohérent avec la fusion ; non réécrit dans le rapport de complétion (qui mentionne deux tests), mais **fait partie du même changement sémantique** et doit être couvert par la ratification. | **ACCEPTER** |

**Conclusion :** ces modifications ne masquent pas une régression : elles inversent des attentes qui contredisaient directement D-11/T16 et sont accompagnées du changement correspondant dans `sentinel/baseline.py` et des nouveaux tests de `tests/test_baseline_evidence.py`. Le rapport de complétion et `docs/IMPLEMENTATION-TRACKING.md` mentionnent « deux tests » ; le diff réel montre **trois tests renommés plus une assertion dans un quatrième test**. Cette différence est signalée au propriétaire pour que la ratification porte sur l'ensemble.

**Recommandation :** **ACCEPTER** les trois tests renommés et l'ajustement du quatrième, sous ratification explicite de la sémantique D-11/T16.

---

## 4. Revue technique indépendante

### 4.1 Revue Copilot Code Review — NON RÉALISÉE (bloquée)

- Appel API vérifié : `gh pr view 6 --json reviews,latestReviews` → `reviews: []`, `latestReviews: []` ; `requested_reviewers` reste vide après tentative.
- Blocage déjà consigné sur la PR #6 : `POST /repos/GedeonTch/sentinelX/pulls/6/requested_reviewers` avec `copilot-pull-request-reviewer[bot]` puis `copilot-pull-request-reviewer` → `422 Reviews may only be requested from collaborators` ; résolution GraphQL du bot → `Could not resolve user`.
- `gh pr edit 6 --add-reviewer copilot-pull-request-reviewer` (tenté pendant la mission) n'a ajouté aucun reviewer effectif (`requested_reviewers=[]`).
- **Aucune revue Copilot n'est présentée comme `PASS`.** Action propriétaire : activer Copilot code review sur le dépôt puis demander la revue depuis l'UI de la PR #6.

### 4.2 Revue GLM-5.4 / DeepSeek V4.1 Flash — NON RÉALISÉE (indisponible ici)

- Aucun identifiant d'API ni CLI de revue IA correspondant n'est disponible dans cet environnement (`opencode` présent sur le système n'est pas le CLI IA de revue — son binaire est une application de rendu). Aucune revue externe n'est simulée ni déclarée `PASS`.

### 4.3 Revue technique alternative réalisée

**Reviewer :** Freebuff — agent d'intégration (distinct de l'implémenteur du lot de complétion `tool-01/completion`, qui n'est pas ce même travail d'intégration).  
**Modèle / endpoint :** Freebuff (agent de codage).  
**Périmètre examiné :** diff `8d08f58..9f3e411` et diff candidat `961bcbf..483387c` ; fichiers : `cli.py`, `detect/udp_scan.py`, `detect/tcp_scan.py`, `detect/smb_enum.py`, `core/dependencies.py`, `core/database.py`, `core/scan_adapters.py`, `core/scan_coordinator.py`, `sentinel/baseline.py`, `sentinel/baseline_evidence.py`, `reports/generator.py`, `reports/technique_projection.py`, `reports/templates/report.html`, `tests/test_cli.py`, `tests/test_smb_enum.py`, `tests/test_verify.py`, `tests/test_scan_adapters.py`, `tests/test_scan_coordinator.py`, `tests/test_scan_context_store.py`, `tests/test_baseline_evidence.py`, `tests/test_sentinel_baseline_reliability.py`.

**Constats et verdict interne : `CONFORME AVEC RÉSERVES`**

- **Sécurité des commandes et adaptateurs :** aucun `shell=True`, aucun `print()`, aucun `sqlite3` hors `core/database.py` dans les nouveaux modules ; technique lue depuis l'`argv` réel ; refus d'un `argv` sans technique explicite (`invocation_from_argv`) ; absence ≠ preuve ; UDP jamais `COMPLETE`. **Réserve R-1 (moyenne)** : `detect/udp_scan.py::build_udp_command` / `udp_scan_with_context` construisent une commande `nmap -sU` sans `build_nmap_command(..., privileged=True)` ; le chemin adaptateur ne bénéficie donc pas du sudo ciblé de SCAN-SUDO-01 (le chemin historique `udp_scan()`/`_udp_command` le conserve). Ce chemin adaptateur n'est pas branché dans le pipeline CLI actuel. **Solution proposée :** faire passer `build_udp_command` par `build_nmap_command(privileged=True)` et traiter `SudoUnavailable` dans `udp_scan_with_context` en contexte `FAILED`, avec test adapté. La validation de cible (`validate_target`) a été ajoutée au chemin `udp_scan_with_context` dans le candidat.
- **Séparation TCP/UDP :** sélecteurs `-sS/-sT/-sU/-sn/-O` lus strictement ; `Technique.UDP` mappée sur `PortProtocol.UDP` ; UDP sans gate SCAN-01 ne produit jamais `COMPLETE` ; les deux constantes de message (`UDP_COMPLETENESS_UNAVAILABLE_MESSAGE` et `UDP_GATE_MESSAGE`) ont le libellé exact attendu.
- **Persistance SQLite :** tables nouvelles, écritures `INSERT OR IGNORE`, transaction atomique, aucun UPSERT destructif ; réserve R-2 (colonne `observation_json` sans fallback si table existante sans colonne — voir Écart B).
- **Intégrité des preuves et observations :** `ProducerSnapshot` réel fourni par le coordinateur ; observations append-only ; `observation_json` porte `state_origin`, `attribution`, `run_completeness`, `technique` ; une observation de couverture inférieure n'efface pas la précédente ; aucune observation fabriquée pour un hôte préservé.
- **D-07 / D-11 / T16 / T20 :** garde D-07 additive et inerte sans technique d'origine enregistrée ; aucun passage automatique CONNECT→SYN vers `VERIFIED` ; `_verify_closure_authorized` de SCAN-01 reste la preuve stricte de fermeture ; D-11/T16 implémentés par fusion avant `replace=True` ; contrat JSON T20 inchangé (testé).
- **Compatibilité bases et API :** `_generate_html` et `_build_machines` acceptent les deux nouveaux paramètres optionnels (`scan_run_details` SCAN-01 et `scan_contexts`/`technique_by_target` TOOL-01) ; les anciens appels restent valides ; `scan_outcomes` inchangé ; `get_scan_contexts` additive.
- **Effets des nouveaux modules sur l'architecture :** couches pures et séparées ; pas de cycle d'import ; pas de dépendance à la base ou au réseau ; les fonctions historiques ne sont pas remplacées.

---

## 5. Conflits identifiés et résolutions effectuées

| Fichier | Nature du conflit | Résolution |
|---|---|---|
| `cli.py` | HEAD (a4-arena) ajoutait `_merge_evidence`, `_verify_closure_authorized`, `_recalculate_verified_finding`, `_record_verify_run_detail` (D-6/SCAN-01) au même endroit où TOOL-01 ajoutait `_control_technique`, `_d07_refuses_automatic_closure` et l'appel D-07 dans `_verify_control`. | **Conservation des deux blocs.** Toutes les fonctions SCAN-01/D-6 restent en place ; les deux fonctions TOOL-01 et l'appel D-07 sont ajoutés. Aucune fonctionnalité supprimée. |
| `detect/udp_scan.py` | Imports divergents (`Dict/List/Optional/Tuple` côté a4-arena, `dataclass` côté TOOL-01) et message final divergent (`UDP_COMPLETENESS_UNAVAILABLE_MESSAGE` vs `UDP_GATE_MESSAGE` conditionnel). | Fusion des imports (`dataclass` + `Dict, List, Optional, Tuple`) ; conservation de la logique SCAN-01/SCAN-SUDO de `udp_scan()` et des fonctions `UDP_COMPLETENESS_UNAVAILABLE_MESSAGE` + `UDP_GATE_MESSAGE` (même libellé exact) ; message conditionnel TOOL-01 conservé. Ajout de `validate_target(target)` dans le nouveau `udp_scan_with_context`. |
| `reports/generator.py` | HEAD ajoutait `scan_run_details` (preuves SCAN-01 D-8) ; TOOL-01 ajoutait `scan_contexts` et la projection technique. | Conservation des deux : import unique des deux fonctions de base, lecture des deux sources en HTML, passage des deux paramètres à `_generate_html` et `_build_machines` ; `tcp_proof`/`udp_proof` conservés et `technique` ajouté ; docstring mise à jour sans doublon. |
| `tests/test_cli.py` | HEAD utilisait `cli.typer.confirm` (CLI-01) et `_resolve_tool_path` ; TOOL-01 utilisait `_enum4linux_command` et `detect.smb_enum.typer.confirm`. | Conservation de `cli.typer.confirm` (CLI-01) ; remplacement des mocks de résolveur par `detect.smb_enum._enum4linux_command` avec `_SMB_COMMAND` (nouveau résolveur portable). Toutes les occurrences restantes de `_resolve_tool_path` du fichier migrées de la même façon. |
| `tests/test_smb_enum.py` | HEAD avait supprimé la confirmation dans `smb_enum.py` (CLI-01 option B) ; TOOL-01 gardait des mocks `detect.smb_enum.typer.confirm` et `_resolve_tool_path`. | Conservation de la sémantique CLI-01 (test « confirmation déplacée dans la CLI » conservé, plus de patch `detect.smb_enum.typer.confirm`) ; mocks migrés vers `_enum4linux_command` / `_PATH_COMMAND` / `_command_or_none`. Le test TOOL-01 obsolète `test_user_cancel_returns_empty` n'est pas réintroduit. |
| `tests/test_verify.py` (hors marqueur, adaptation après échec) | Le nouveau test `TestD07Guard::test_guard_is_inert_for_a_real_control` utilisait `_tcp_result([], {23: "closed"})` sans `phase_result`, ce qui ne satisfait plus la preuve stricte SCAN-01 (`_verify_closure_authorized`) et produisait `PARTIAL` au lieu de `SUCCESS`. | Le mock fournit désormais `phase_result=_certified_tcp_phase(23)` comme les autres tests `a4-arena`. Le test prouve toujours l'inactivité de D-07, dans le contrat SCAN-01 conservé. Aucun assouplissement de la preuve de fermeture. |
| `detect/smb_enum.py` (2e fusion, base `8e006e4`) | Nouveau conflit : la base `a4-arena` issue de CLI-UX-01-B réintroduisait `typer.confirm` dans le module et des messages français ; la candidate portait CLI-01 option B (confirmation dans `cli.smb_enum_cmd`) et le résolveur TOOL-01 `_enum4linux_command`. | **Conservation du HEAD candidat** : confirmation uniquement dans la CLI (un seul prompt, pas de prompt module), résolveur `_enum4linux_command` conservé ; **messages français CLI-UX-01-B conservés** (`Analyse SMB en cours sur ...`, `Analyse SMB terminée — ...`, y compris `aucun partage ou information de domaine`). |
| `tests/test_smb_enum.py` (2e fusion) | 7 blocs conflictuels : côté `a4-arena`, patchs `_resolve_tool_path` + `detect.smb_enum.typer.confirm` ; côté candidat, patch `_enum4linux_command` sans confirmation module. | **HEAD candidat retenu pour les 7 blocs** (`_enum4linux_command`, aucun `typer.confirm`) ; assertions françaises issues de CLI-UX conservées. |

**Conflits sans marqueur (auto-fusion) vérifiés :** `core/database.py`, `core/dependencies.py`, `detect/smb_enum.py`, `detect/tcp_scan.py`, `recon/device_fingerprint.py`, `sentinel/baseline.py`, `reports/templates/report.html`, `docs/IMPLEMENTATION-TRACKING.md` ; lors de la 2e fusion : `cli.py`, `core/database.py`, `detect/tcp_scan.py`, `detect/udp_scan.py`, `recon/device_fingerprint.py`, `sentinel/baseline.py`, `tests/test_cli.py`, `docs/IMPLEMENTATION-TRACKING.md`. Les fonctionnalités `a4-arena` (SCAN-01, SCAN-SUDO-01, CLI-01, REP-01, T20, SXAG) et les intégrations NETID/CLI-UX-01-B (`resolve_network_identity`, messages français, tests `tests/test_sentinel_netid.py`) restent présentes ; les changements TOOL-01 correspondants sont additifs.

**Observation sur la base `8e006e4` :** l'intégration NETID/CLI-UX-01-B dans `a4-arena` avait réintroduit un `typer.confirm` dans `detect/smb_enum.py` (provoquant potentiellement deux confirmations, CLI puis module) et un patch de test associé (`87f42bc`). La candidate rétablit le contrat CLI-01 (confirmation unique à la frontière CLI) tout en conservant les libellés français CLI-UX-01-B ; ce point est à vérifier lors de la revue de la PR #6.

---

## 6. Fichiers modifiés dans la branche candidate

Par rapport à `origin/a4-arena` courant (`8e006e4`), la candidate modifie 28 fichiers (les 27 fichiers ci-dessous, dont le rapport de complétion source, plus le présent rapport) :

- **Nouveaux :** `core/scan_adapters.py`, `core/scan_coordinator.py`, `sentinel/baseline_evidence.py`, `reports/technique_projection.py`, `docs/NMAP-CAPABILITIES.md`, `tests/test_baseline_evidence.py`, `tests/test_scan_adapters.py`, `tests/test_scan_context_store.py`, `tests/test_scan_coordinator.py`, `tests/test_technique_projection.py`, `agent-exchange/tool-01/TOOL-01-COMPLETION-REPORT.md`.
- **Modifiés :** `cli.py`, `core/database.py`, `core/dependencies.py`, `detect/smb_enum.py`, `detect/tcp_scan.py`, `detect/udp_scan.py`, `docs/IMPLEMENTATION-TRACKING.md`, `recon/device_fingerprint.py`, `reports/generator.py`, `reports/templates/report.html`, `sentinel/baseline.py`, `tests/test_cli.py`, `tests/test_dependencies.py`, `tests/test_sentinel_baseline_reliability.py`, `tests/test_smb_enum.py`, `tests/test_verify.py`.
- **Ajouté par ce rapport :** `agent-exchange/tool-01/TOOL-01-INTEGRATION-PREPARATION-REPORT.md`.

`git diff --check` : RC 0. `opencode.json` n'est pas suivi par Git et n'est inclus dans aucun commit ; aucune permission temporaire n'est publiée.

---

## 7. Résultats des tests

Exécution dans le worktree candidat avec `/home/anonymous/sentinelX/venv/bin/python -m pytest`, `HOME` isolé (`mktemp -d`), `umask 022`, `-p no:cacheprovider`. Aucun scan réseau réel : fixtures XML et mocks. Charge système élevée pendant la campagne (plusieurs suites d'autres agents en cours).

### 7.1 Branche candidate `tool-01/integration-candidate` (`483387c`)

| Commande | Résultat |
|---|---|
| `pytest tests/test_smb_enum.py tests/test_udp_scan.py tests/test_cli.py -k "SmbEnum or Doctor"` | **26 passed**, 360 deselected, RC 0 |
| `pytest tests/test_smb_enum.py tests/test_udp_scan.py tests/test_tcp_scan.py tests/test_verify.py tests/test_scan_adapters.py tests/test_scan_coordinator.py tests/test_technique_projection.py` | **1 failed, 477 passed** — échec unique `TestD07Guard::test_guard_is_inert_for_a_real_control` (mock sans preuve SCAN-01) ; corrigé dans `tests/test_verify.py`, puis `pytest tests/test_verify.py` : **33 passed**, RC 0 |
| `pytest tests/test_dependencies.py tests/test_platform_runtime.py tests/test_cli_doctor.py tests/test_reports.py tests/test_report_nvd_links.py` | **190 passed**, RC 0 (16 min 50 s) |
| `pytest tests/test_cli.py -k "SmbEnum or Doctor"` | **14 passed**, 130 deselected, RC 0 |
| `pytest tests/test_baseline_evidence.py tests/test_sentinel_baseline_reliability.py tests/test_scan_context_store.py` | **118 passed** in 551.99 s (9 min 11 s), RC 0 |
| `pytest tests/test_sentinel_baseline.py tests/test_sentinel_manager.py` | **112 passed** in 853.61 s (14 min 13 s), RC 0 |
| `pytest tests/test_scan_context.py tests/test_scan_comparability.py tests/test_scan_outcomes.py` | **417 passed** in 349.08 s (5 min 49 s), RC 0 |

Le groupe baseline/context/store initial de 647 tests collectés a été scindé en trois exécutions en raison de la charge système ; les 647 tests ont tous été exécutés et réussis (118 + 112 + 417 = 647). Les tests `tests/test_scan_comparability.py` et `tests/test_baseline_evidence.py` couvrent respectivement la comparabilité L3 et l'évidence baseline L5 ; aucun échec.

**Échec nouveau analysé :** aucun échec ne subsiste après adaptation. L'échec `TestD07Guard` venait de l'interaction entre le nouveau test TOOL-01 et la preuve stricte SCAN-01 conservée, pas d'une régression produit ; la correction ne modifie que le mock de test.

### 7.2 Comparaison avec la base `a4-arena` et la branche source

Même sélection `tests/test_smb_enum.py tests/test_udp_scan.py tests/test_cli.py -k "SmbEnum or Doctor"` :

| Base | Commit testé | Résultat |
|---|---|---|
| `a4-arena` (base) | `961bcbf` | **26 passed**, 356 deselected, RC 0 |
| `tool-01/completion` (source) | `9f3e411` | **22 passed**, 316 deselected, RC 0 |
| Candidat combiné | `483387c` | **26 passed**, 360 deselected, RC 0 |

La candidate conserve les 26 tests de la base (aucune perte liée à la résolution des conflits) et ajoute les tests/résolveur TOOL-01. Résultats de référence de la source déjà documentés dans `TOOL-01-COMPLETION-REPORT.md` (522, 134, 77, 19, 113, 11, 77, 284, 10) et rappelés ici comme référence de la branche source, non réexécutés intégralement sur `9f3e411` pendant cette mission en dehors de la sélection ci-dessus.

*Note : la comparaison exacte de `tests/test_verify.py` entre source/base n'a pas été relancée intégralement sur les deux branches ; le candidat exécute 33 tests `test_verify` (28 de base + 5 D-07) avec succès.*

### 7.3 Après mise à jour de la base à `origin/a4-arena` `8e006e4` (merge `0af12ab`)

Tests relancés sur les fichiers touchés par la fusion NETID/CLI-UX-01-B et par le conflit `smb_enum` :

| Commande | Résultat |
|---|---|
| `pytest tests/test_smb_enum.py tests/test_udp_scan.py tests/test_tcp_scan.py tests/test_sentinel_netid.py tests/test_scan_confirmations.py tests/test_device_fingerprint.py` | **477 passed** in 403.74 s (6 min 43 s), RC 0 |
| `pytest tests/test_cli.py -k "smb"` | **14 passed**, 130 deselected, in 228.02 s (3 min 48 s), RC 0 |
| `pytest tests/test_sentinel_baseline_reliability.py tests/test_baseline_evidence.py` | **96 passed** in 553.29 s (9 min 13 s), RC 0 |

---

## 8. Réserves restantes

1. **Ratification propriétaire requise :** Écart A (modules hors whitelist), Écart B (`observation_json`), Écart C (trois tests renommés + une assertion dans un quatrième test) — aucune décision propriétaire n'est prise dans ce rapport.
2. **Revue indépendante externe non réalisée :** Copilot inaccessible (`422`, reviewer non résolvable) et GLM-5.4/DeepSeek non disponibles ici. Seule la revue technique alternative Freebuff ci-dessus a été effectuée ; elle n'est pas un `PASS` externe.
3. **R-1 (moyenne) :** le chemin adaptateur `udp_scan_with_context` / `build_udp_command` n'applique pas le sudo ciblé de SCAN-SUDO-01 (`build_nmap_command(privileged=True)`). Le chemin de production historique `udp_scan()` reste inchangé. Correctif proposé en §4.3. À traiter ou accepter explicitement avant fusion.
4. **R-2 :** pas de migration défensive `observation_json` pour une table `sentinel_observations` préexistante sans cette colonne (sonde : `OperationalError` en lecture et écriture). Sans objet pour une base `a4-arena` antérieure (table absente), mais cas intermédiaire non couvert par test.
5. **Réserves TOOL-01 maintenues :** DTD du lot 2 NON PROUVÉ ; C26/C28 `OWNER_DECISION_REQUIRED` ; D1 et Windows non validés en laboratoire (`[LAB]` / `[DEFERRED]`) ; aucun scan réseau réel dans les tests.
6. **Tests non rejoués intégralement :** suite complète du dépôt non exécutée dans cette mission (tests ciblés seulement, conformément à la mission et à la charge système) ; tous les groupes baseline/evidence/reliability/store/context/manager/outcomes/adapters/coordinator/verify/projection/SMB/CLI/deps/doctor/reports collectés pour la mission ont passé sur la candidate ; `tests/test_verify.py` adapté uniquement pour le mock D-07 ; la comparaison base/source porte sur la sélection indiquée.
7. **Documentation :** `docs/IMPLEMENTATION-TRACKING.md` de la branche indiquait avant ce rapport que la résolution des conflits était réservée au propriétaire ; une note de préparation est ajoutée dans le commit de documentation de la candidate (sans modifier les statuts d'acceptation). `docs/MASTER-REFERENCE.md` n'est pas modifié (aucune décision produit nouvelle).
8. **OpenCode :** `opencode.json` est préservé, non suivi et absent des commits ; la configuration durcie est restaurée après les opérations ayant nécessité l'élargissement temporaire (permissions `git *`, `python3 -m pytest *`, `HOME=* python3 -m pytest *`, `/tmp/opencode`, `/tmp/opencode/**` retirées). Aucune permission supplémentaire n'a été ajoutée pendant la mission.
9. **Base cible avancée pendant la campagne :** `origin/a4-arena` est passé de `961bcbf` à `8e006e4` (NETID + CLI-UX-01-B). La candidate a été mise à jour par merge normal `0af12ab` (sans force-push) et les tests ciblés ont été rejoués. La PR #6 devra être relue sur ce nouveau HEAD ; la base `8e006e4` contient la double confirmation SMB potentielle décrite en §5, que la candidate corrige.

---

## 9. Verdict de préparation

**READY WITH RESERVATIONS**

La branche candidate `tool-01/integration-candidate` (merge `483387c` puis mise à jour de base `0af12ab`, HEAD `origin/a4-arena` = `8e006e4`, source `origin/tool-01/completion` = `9f3e411`) résout les conflits sans perte de fonctionnalité `a4-arena` (y compris NETID et CLI-UX-01-B), compile, passe les suites ciblées exécutées et conserve les résultats de la base sur la sélection de comparaison. Les réserves R-1 (sudo UDP sur le nouveau chemin adaptateur), R-2 (fallback `observation_json`), l'absence de revue externe indépendante et la ratification des trois écarts par le propriétaire empêchent de qualifier la candidate de `READY FOR OWNER RATIFICATION` sans réserve.

**Aucun merge vers `a4-arena` ou `main`, aucune clôture de TOOL-01, aucune modification des branches sources, aucun force-push, aucune suppression de branche.** La branche candidate est conservée localement ; sa publication éventuelle sur `origin/tool-01/integration-candidate` ne modifie pas la branche cible.
