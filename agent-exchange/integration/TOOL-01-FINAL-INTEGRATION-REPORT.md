# TOOL-01 — Rapport d'intégration finale dans `a4-arena`

**Date :** 2026-12-22  
**Agent :** Freebuff (intégration finale, correction R-1, validation)  
**Mission :** `TOOL-01-FINAL-FIX-AND-INTEGRATION`  
**Branche source :** `tool-01/completion` — HEAD vérifié `9f3e411f87fa2a211f53ff08574bbbc332b96101`  
**Branche candidate :** `tool-01/integration-candidate` — HEAD poussé `29adbb7480457bc903d499474b9ec73b20161c7a`  
**Branche cible :** `a4-arena` — HEAD avant intégration `ea1d2aef26b1f38284fb3bec115ca97d8729b860`  
**Merge d'intégration :** `a76d9e83630be617e7a314c118e14f6f399d7944` (parents : `ea1d2ae`, `29adbb7`)  
**Commit de documentation (ce rapport et suivi) :** HEAD final de `a4-arena` après publication — voir vérification de push en fin de rapport et `git rev-parse HEAD`  
**Verdict :** **PASS WITH RESERVATIONS**

---

## 1. SHA source, candidate et cible

| Élément | SHA |
|---|---|
| Source `origin/tool-01/completion` | `9f3e411f87fa2a211f53ff08574bbbc332b96101` |
| Candidate `tool-01/integration-candidate` (avant intégration) | `29adbb7480457bc903d499474b9ec73b20161c7a` |
| Cible `origin/a4-arena` avant intégration | `ea1d2aef26b1f38284fb3bec115ca97d8729b860` |
| Merge normal d'intégration dans `a4-arena` | `a76d9e83630be617e7a314c118e14f6f399d7944` |
| Commit candidat de correction R-1 | `58db5e4371521cd70fba4e36b12237b8980998d6` |
| Base connue au préflight de cette mission | `a4-arena` `2b6d8a7`, source `9f3e411`, candidate `49efd3e` — la cible a avancé pendant la mission (`2b6d8a7` → `ea1d2ae`, documentaire) et a été reprise par merge normal dans la candidate (`29adbb7`), sans rebase ni force-push |

Le merge `a76d9e8` a deux parents : `ea1d2ae` (cible) et `29adbb7` (candidate). L'arbre du merge est identique à celui de la candidate testée (`git diff --stat tool-01/integration-candidate HEAD` vide avant le commit documentaire).

---

## 2. Ratifications propriétaires enregistrées

Les quatre décisions explicites du propriétaire sont appliquées sans nouvelle demande d'approbation :

| Écart / réserve | Décision propriétaire | Mise en œuvre |
|---|---|---|
| **A** — `core/scan_adapters.py`, `core/scan_coordinator.py` et leurs tests hors whitelist L3 | **ACCEPTÉ** | Modules et tests intégrés (lots L3 4–5) |
| **B** — colonne additive `observation_json` dans `sentinel_observations` | **ACCEPTÉ AVEC RÉSERVE** | Colonne et tables additives intégrées ; la réserve de fallback absent est maintenue et documentée |
| **C** — trois tests renommés et assertion du quatrième test selon D-11/T16 | **ACCEPTÉ** | `tests/test_sentinel_baseline_reliability.py` intégré avec les quatre ajustements |
| **R-1** — sudo ciblé absent du nouveau chemin UDP adaptateur | **CORRECTION AUTORISÉE** | Corrigée dans `58db5e4` puis intégrée dans `a76d9e8` |

---

## 3. Commits d'intégration et inventaire

### 3.1 Source TOOL-01 (`8d08f58..9f3e411`)

`79ef193` portabilité enum4linux-ng ; `528c95f` L3 lots 4–5 ; `449a635` L4 ; `a3bf636` L5 évidence ; `162173c` L5 D-11/T16 ; `23a772f` L6 projection HTML ; `9670041` L7 documentation Nmap ; `ee59325`, `8bd1064`, `9f3e411` documentation.

### 3.2 Candidate `tool-01/integration-candidate`

- `483387c` merge initial de `9f3e411` sur `961bcbf` (conflits `cli.py`, `detect/udp_scan.py`, `reports/generator.py`, `tests/test_cli.py`, `tests/test_smb_enum.py`, adaptation `tests/test_verify.py`).
- `0af12ab` merge de la base `8e006e4` (NETID + CLI-UX-01-B ; conflits `detect/smb_enum.py` et `tests/test_smb_enum.py` résolus en gardant CLI-01 et les messages français CLI-UX-01-B).
- `58db5e4` **correction R-1** (`detect/udp_scan.py`, `tests/test_scan_adapters.py`, `tests/test_scan_sudo.py`).
- `e944a04` merge `a4-arena` `2b6d8a7` (documentaire).
- `29adbb7` merge `a4-arena` `ea1d2ae` (documentaire SXAG) — HEAD poussé de la candidate.
- `49efd3e`, `3e81742` rapports de préparation et suivi.

### 3.3 Intégration dans `a4-arena`

- `a76d9e8` merge normal `--no-ff` de `tool-01/integration-candidate` dans `a4-arena` (`ea1d2ae` + `29adbb7`).
- Commit documentaire final : ce rapport + mise à jour `docs/IMPLEMENTATION-TRACKING.md`, poussé en fast-forward sur `origin/a4-arena`.

Aucun merge vers `main`, aucun rebase, aucun force-push, aucune branche source supprimée.

---

## 4. Correction R-1 et nouveaux tests

### 4.1 Code modifié (`detect/udp_scan.py`)

- `build_udp_command` appelle désormais `build_nmap_command(_udp_base_command(...), privileged=True)`. Les options UDP (`-sU`, profil, `-oX -`, `-p <ports>`, cible) sont conservées ; `SudoUnavailable` est propagée si le privilège ciblé est requis mais indisponible.
- `udp_scan_with_context` :
  - construit la commande via `build_udp_command` et exécute donc le chemin privilégié ciblé SCAN-SUDO-01 ;
  - capture `SudoUnavailable` et retourne une `UdpScanEvidence` avec `context.completeness == FAILED`, `degradation_reasons` contenant `SCAN01_GATE_UNAVAILABLE` et `SUDO_UNAVAILABLE`, `findings=[]`, `observations=()`, `launch_error == "SudoUnavailable"`, sans lancer de processus et sans annoncer de succès ou de complétude ;
  - conserve la preuve de commande : en exécution normale, `raw.argv_redacted` reflète l'argv réellement exécuté, préfixe `sudo` ciblé compris ; en refus de privilège, l'argv Nmap prévu (sans préfixe `sudo` non exécuté) est conservé avec `launch_error` explicite ;
  - ne parse pas de XML vide pour les échecs et ne produit jamais `COMPLETE` sans gate SCAN-01 ;
  - distingue un refus de privilège (`FAILED`, `launch_error`/sortie non nulle) d'une absence de réponse réseau (`open|filtered`, `INCOMPLETE` avec gate SCAN-01).
- Le chemin historique `udp_scan()` / `_udp_command` / `_run_nmap_udp` n'a pas été modifié.

### 4.2 Tests ajoutés et adaptés

Dans `tests/test_scan_sudo.py` (fixtures SCAN-SUDO-01 `linux_non_root`, `no_sudo` réutilisées) :
- construction de `build_udp_command` avec préfixe `/usr/bin/sudo` ciblé et arguments UDP exacts, sans `-E` ;
- exécution du contexte UDP par le chemin ciblé, `argv_redacted` réel avec `sudo`, technique UDP, complétude `INCOMPLETE` (jamais `COMPLETE`), raison `SCAN01_GATE_UNAVAILABLE` ;
- indisponibilité de sudo → `FAILED`, aucun processus lancé, `findings=[]`, `observations=()`, `launch_error == "SudoUnavailable"` ;
- distinction refus de privilège (`FAILED`) vs absence de réponse réseau (`open|filtered` → `INCOMPLETE`, pas `FAILED`) ;
- échec non nul du chemin privilégié → `FAILED`, pas de résultat réseau vide.

Adaptation dans `tests/test_scan_adapters.py` : le test existant de production UDP simule un processus déjà privilégié (`effective_uid=0`) pour exécuter le faux nmap sans invite `sudo` interactive ; les nouveaux tests de privilège couvrent le vrai chemin ciblé.

---

## 5. Résultats des validations

Commandes exécutées dans la candidate `29adbb7` (arbre identique au merge `a76d9e8` avant documentation), avec `/home/anonymous/sentinelX/venv/bin/python -m pytest`, `HOME` isolé, `umask 022`, `-p no:cacheprovider`. Aucun scan réseau réel.

| Groupe | Fichiers | Résultat |
|---|---|---|
| 1 | `tests/test_scan_adapters.py`, `tests/test_scan_coordinator.py`, `tests/test_scan_context_store.py`, `tests/test_verify.py`, `tests/test_baseline_evidence.py`, `tests/test_sentinel_baseline_reliability.py`, `tests/test_technique_projection.py` | **212 passed** in 636.23 s (10 min 36 s), RC 0 |
| 2 | `tests/test_smb_enum.py`, `tests/test_tcp_scan.py`, `tests/test_udp_scan.py`, `tests/test_scan_sudo.py` | **421 passed** in 6.27 s, RC 0 |
| 3 | `tests/test_cli.py`, `tests/test_dependencies.py`, `tests/test_reports.py` | **298 passed, 1 failed** in 679.57 s (11 min 19 s), RC 1 |
| 4 (compatibilité) | `tests/test_sentinel_netid.py`, `tests/test_scan_confirmations.py`, `tests/test_device_fingerprint.py`, `tests/test_scan_context.py`, `tests/test_scan_comparability.py`, `tests/test_scan_outcomes.py` | **510 passed** in 485.07 s (8 min 05 s), RC 0 |
| Pré-test R-1 | `tests/test_scan_sudo.py`, `tests/test_scan_adapters.py` (sélection ciblée) | **26 passed** in 157.16 s, RC 0 |

**Total des groupes de validation : 1441 passed, 1 failed.** Toutes les suites demandées par la mission ont été exécutées. La suite complète du dépôt n'a pas été lancée et n'est pas annoncée comme telle.

### 5.1 Échec unique analysé et prouvé préexistant

`tests/test_cli.py::TestScan::test_scan_cancelled_by_user_exits_zero` échoue car il attend la chaîne anglaise `"cancelled"` dans la sortie, alors que CLI-UX-01-B affiche `« Découverte des hôtes annulée. »`. Ce n'est pas un test modifié par TOOL-01 ni par R-1.

Preuve sur la base cible : dans un worktree détaché sur `origin/a4-arena` = `ea1d2ae`, la commande ciblée `pytest tests/test_cli.py::TestScan::test_scan_cancelled_by_user_exits_zero` échoue avec le même message (`1 failed in 1.86s`, RC 1). L'échec est donc préexistant à l'intégration TOOL-01, lié à l'alignement de test CLI-UX-01-B, et n'est pas corrigé ici pour ne pas élargir le périmètre hors TOOL-01/R-1.

### 5.2 Points de conformité vérifiés

- **Séparation TCP/UDP** : tests `test_scan_adapters.py`, `test_tcp_scan.py`, `test_udp_scan.py`, `test_scan_sudo.py`, `test_scan_context.py` réussis.
- **Gate de complétude SCAN-01** : `test_scan_adapters.py` (UDP jamais `COMPLETE`), `test_verify.py`, `test_scan_context.py`, tests R-1 réussis.
- **Sudo ciblé SCAN-SUDO-01** : `test_scan_sudo.py` et nouveaux tests R-1 réussis ; le chemin historique `udp_scan()` reste inchangé.
- **D-07** : tests D-07 de `test_verify.py` et `test_scan_coordinator.py` réussis ; aucun passage automatique CONNECT→SYN vers `VERIFIED`.
- **D-11/T16** : `test_baseline_evidence.py` et `test_sentinel_baseline_reliability.py` réussis.
- **Compatibilité anciennes bases SQLite** : `test_scan_context_store.py` réussi.
- **Observations append-only** : `test_scan_context_store.py` et `test_scan_coordinator.py` réussis.
- **Projection HTML T20 inchangée** : `test_reports.py` et `test_technique_projection.py` réussis (l'unique échec du groupe 3 est le test CLI de localized message préexistant).
- **Portabilité `enum4linux-ng`** : `test_smb_enum.py` et `test_dependencies.py` réussis.
- **Absence de double confirmation SMB** : `test_smb_enum.py` et les tests SMB de `test_cli.py` réussis ; le prompt module réintroduit par la base `8e006e4` n'est pas présent dans la candidate (confirmation unique côté CLI).

---

## 6. Revue indépendante

- **Copilot Code Review — NON RÉALISÉE.** Nouvelle tentative pendant cette mission : `gh pr view 6` indique `reviewRequests=[]`, `latestReviews=[]`, `reviews=[]` ; `gh pr edit 6 --add-reviewer copilot-pull-request-reviewer` n'ajoute aucun reviewer (`reviewRequests=[]` après la commande, tête `9f3e411`). Le blocage historique `422 Reviews may only be requested from collaborators` reste la cause documentée. État GitHub après l'intégration : PR #6 `state=MERGED`, `mergedAt=2026-12-22T00:49:10Z`, tête source `9f3e411` ; aucun merge manuel de PR n'a été demandé par cet agent. Aucune revue Copilot n'est présentée comme `PASS`.
- **GLM-5.4 / DeepSeek V4.1 Flash — NON RÉALISÉE** (aucun accès API/CLI de revue disponible dans cet environnement).
- **Revue technique Freebuff — réalisée séparément**, sans verdict externe inventé : le diff final, les résolutions de conflits, R-1 et les résultats de tests ont été vérifiés par l'agent d'intégration. Constat technique : `CONFORME AVEC RÉSERVES` (réserves §7). Cette revue interne ne remplace pas une revue indépendante externe.

---

## 7. Réserves restantes

1. **Revue indépendante externe non réalisée** : Copilot inaccessible à la demande (`reviewRequests=[]`) et GLM/DeepSeek indisponibles ; la réserve de revue externe est maintenue.
2. **Écart B — réserve maintenue** : `observation_json` est additif et accepté avec réserve ; aucune migration défensive `PRAGMA table_info` + `ALTER TABLE` n'est ajoutée pour une table `sentinel_observations` préexistante sans cette colonne. Ce cas ne provient pas d'une base `a4-arena` antérieure à L4 (table absente), mais reste non couvert.
3. **DTD du lot 2** : **NON PROUVÉ**, réserve acceptée et maintenue ; non déclaré conforme.
4. **C26 / C28** : `OWNER_DECISION_REQUIRED`, maintenus ouverts ; aucune décision inventée.
5. **D1 et Windows** : non validés en laboratoire, maintenus `[LAB]` / `[DEFERRED]` ; non déclarés conformes.
6. **Validation** : suite complète du dépôt non exécutée ; tests ciblés seulement, sans scan réseau réel. Un échec préexistant sur `origin/a4-arena` (`test_scan_cancelled_by_user_exits_zero`) subsiste et est hors périmètre TOOL-01/R-1 (prouvé sur la base).
7. **PR #6** : GitHub la signale désormais `MERGED` après l'intégration (tête source `9f3e411`, `mergedAt` `2026-12-22T00:49:10Z`) ; aucun merge manuel de PR ni clôture de TOOL-01 global n'est prononcé par ce rapport au-delà de l'intégration technique autorisée dans `a4-arena`.
8. **Conflit CLI-UX-01-B sur `detect/smb_enum.py`** : la base `a4-arena` `8e006e4` contenait une confirmation module réintroduite ; la candidate et le merge conservent CLI-01 (confirmation unique dans `cli.smb_enum_cmd`) et les messages français CLI-UX-01-B. Point à vérifier lors de la revue de la PR #6.

---

## 8. HEAD final exact et vérification du push

- **HEAD d'intégration (merge normal sur `a4-arena`)** : `a76d9e83630be617e7a314c118e14f6f399d7944`.
- **HEAD final exact vérifié après le push initial de `a4-arena`** : `9e99109e1c52fe7b7262327a16a769dfd6eea06f` (commit de documentation contenant ce rapport et `docs/IMPLEMENTATION-TRACKING.md` ; `git rev-parse HEAD` local = `git ls-remote origin refs/heads/a4-arena` = `9e99109e1c52fe7b7262327a16a769dfd6eea06f`).
- **Mise à jour factuelle PR #6** : un commit documentaire ultérieur ajoute l'état GitHub `MERGED` de la PR #6 ; le HEAD final courant est vérifié par `git rev-parse HEAD` / `git ls-remote origin refs/heads/a4-arena` lors de la livraison.
- **Push** : `a4-arena` poussée en **fast-forward** depuis `ea1d2ae`; vérification observée : `HEAD local == origin/a4-arena`, `main` inchangée (`8366722`), `tool-01/completion` inchangée (`9f3e411`), candidate conservée (`29adbb7`).
- **Aucun merge vers `main`**, aucun push forcé, aucune suppression de branche source.

**Verdict final : `PASS WITH RESERVATIONS`**
