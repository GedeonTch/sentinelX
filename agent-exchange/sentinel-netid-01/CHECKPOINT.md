# SENTINEL-NETID-01 — Checkpoint de travail (v2 — implémentation)

**Date :** 2026-12-20
**Agent :** DeepSeek V4.1 Flash (`amd-radeon`)
**Worktree :** `/home/anonymous/sentinelX-sentinel-netid-01`
**Branche :** `sentinel-netid-01/impl` (locale, non poussée)
**Base (démarrage) :** `8416f387b810ca6ac61c958f3a3db30fe6c5de16` (HEAD de `a4-arena`, confirmé à jour)

## État Git

- Checkpoint v1 : `1b6c4ed3a048c73d29033be0b0da0925cb4b78a3`
- Commit code : `2fc09b3a6300f76fb1b655abaadf1468200fb8f6` — `sentinel/baseline.py`, `sentinel/sentinel_manager.py`, `core/database.py`
- Commit tests : `735cb3b63141c01385c7cc3935e70cece47d13e1` — `tests/test_sentinel_netid.py` (nouveau, 23 tests) + adaptation/isolation de `test_sentinel_presentation.py`, `test_sentinel_lifecycle.py`, `test_sentinel_notifications.py`, `test_sentinel_persistence.py`, `sentinel_cli_child.py`
- Rapport : `agent-exchange/sentinel-netid-01/SENTINEL-NETID-01-IMPLEMENTATION-REPORT.md`
- Aucun push, aucun merge, `main` non modifié, worktree principal `/home/anonymous/sentinelX` non touché.

## Implémentation livrée

- `sentinel/baseline.py` : `IdentityResolution`, `_existing_database_triplets()`, `resolve_network_identity()`. KNOWN uniquement sur triplet complet (correspondance exacte ou première observation fiable sans base pour le CIDR). UNKNOWN si observation incomplète, triplet contredit par une base existante (MAC ou IP différente), ou base candidate illisible/incohérente. Jamais CHANGED depuis une seule observation ARP. `compute_network_id()` inchangé.
- `sentinel/sentinel_manager.py` : garde UNKNOWN dans `start()` avant tout verrou/DB/session/owner ; arrêt propre + diagnostic.
- `core/database.py` : `_sentinel_candidate_read_snapshot()` (copie temporaire DB + sidecars, SQLite sur la copie uniquement) ; aucun changement de schéma/migration.
- Tests : `tests/test_sentinel_netid.py` 23 tests (HOME isolé, fixtures dédiées, aucun réseau réel), effets de bord DB/sidecars vérifiés.

## Tests

- `tests/test_sentinel_netid.py` : 23 passed
- `tests/test_sentinel_baseline.py`, `test_sentinel_baseline_reliability.py`, `test_sentinel_notifications.py`, `test_sentinel_persistence_fix.py`, `test_database_paths.py`, `test_storage_paths.py` : 203 passed
- `tests/test_sentinel_persistence.py` (+ 2 tests ciblés présentation) : 13 passed (dont 11 persistence)
- `tests/test_sentinel_lifecycle.py` sous-ensemble ciblé : 41 passed (après correction fixture `failed_network_init`)
- Échecs préexistants non liés : `test_two_real_cli_processes_stop_inflight_and_restart`, `test_stop_during_wait_not_full_interval` (barrières subprocess)
- Dernière passe de régression ciblée : voir rapport §5.1

## Intégrité des bases

- Manifeste SHA-256 des fichiers de `~/.netlab/sentinel/` avant/après : aucune modification des 13 bases réelles ni des sidecars existants.
- Nettoyés (artefacts de test identifiés) : `known-fixture.db*`, `control/a9f137a377a3.lock`, `control/64a181a384cc.lock`.
- Bases parasites `sentinel-run-ab7eb2ae.db`, `session-c011210a.db` (SQLite vides sans table) : non supprimées, rendent la résolution UNKNOWN en environnement réel → décision propriétaire.

## Blocages / état PARTIAL

1. Réutilisation quand seule la MAC manque : impossible à démontrer avec les données historiques → UNKNOWN conservateur (décision propriétaire).
2. CHANGED fiable non activé (pas de politique d'évidence propriétaire) → UNKNOWN conservateur ; l'ancienne base reste intacte.
3. Bases parasites dans `~/.netlab/sentinel/` bloquant la résolution réelle → décision propriétaire.
