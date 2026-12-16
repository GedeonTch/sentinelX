# SENTINEL-NETID-01 — Checkpoint de travail (v1)

**Date :** 2026-12-16
**Agent :** Agnes-3.0-flash (OpenCode / Sapiens AI)
**Worktree :** `/home/anonymous/sentinelX-sentinel-netid-01`
**Branche :** `sentinel-netid-01/impl`
**Base (démarrage) :** `8416f387b810ca6ac61c958f3a3db30fe6c5de16` (HEAD de `a4-arena`, confirmé à jour)

## État Git vérifié

- Dépôt : `/home/anonymous/sentinelX` (worktree principal SXAG : `a352c19` sur `sxag/lot-5-desktop-2.5.1-validation`, **non touché**)
- Branche de livraison : `sentinel-netid-01/impl` (nouvelle, créée pour cette mission)
- HEAD de travail : `8416f38` (worktree isolé, `git status --porcelain` vide au départ)
- Aucune implémentation locale ni distante de SENTINEL-NETID-01 trouvée (aucun commit, branche ou worktree y relatif)
- Aucun `stash` local ; `agent-exchange/` non suivi mais préexistant (non modifié ici)

## Défaut confirmé présent (code de référence)

- `sentinel/baseline.py:58-79` — `compute_network_id()` : `SHA-256(f"{cidr}|{gw_ip}|{gw_mac}".lower())[:12]` ; une MAC vide hache une valeur distincte.
- `sentinel/baseline.py:165-188` — `detect_network_identity()` : `gateway_mac=""` si `_get_arp_mac()` (cache ARP / `ip neigh`) ne fournit pas une MAC fiable.
- `sentinel/sentinel_manager.py:138-166` — `start()` : calcul de `network_id` **avant** `network_lock()`, `reserve_sentinel_session_file()`, `init_sentinel_db()`, `Owner()`. Une identité incomplète poursuit donc déjà sous une clé créatrice.
- `core/database.py:1874-1895` — `sentinel_has_conflicting_baseline()` : consultation limitée à la DB courante (ouverte via `get_sentinel_connection` qui **crée** le stockage), jamais inter-DB.
- `core/database.py:2130-2143` — `_sentinel_read_snapshot()` : helper read-only strict déjà existant (`mode=ro`, `query_only`, `BEGIN`, pas de DDL ni WAL).
- `sentinel/lifecycle.py:164-205` — `network_lock()` : appelle `storage_paths.ensure_directory()` (crée le répertoire de contrôle) avant de verrouiller → **ne doit pas être appelé pour une identité UNKNOWN**.
- `sentinel/lifecycle.py:242-274` — `Owner.__init__` → `db.sentinel_control_register()` : écrit persistant sous un ID → **ne doit pas être appelé pour une identité UNKNOWN**.

## Tests de référence exécutés (baseline, sans modification de code)

Commande (worktree isolé, `venv` de `/home/anonymous/sentinelX`, `HOME` par défaut mais patché `tmp_path` via fixtures existantes) :

```bash
/home/anonymous/sentinelX/venv/bin/python -m pytest tests/test_sentinel_baseline.py -q -p no:cacheprovider
# → 38 passed in 82.48s

/home/anonymous/sentinelX/venv/bin/python -m pytest \
  tests/test_sentinel_manager.py tests/test_sentinel_lifecycle.py tests/test_sentinel_baseline_reliability.py \
  -q -p no:cacheprovider
# → 2 failed, 247 passed in 924.82s
#   FAILED tests/test_sentinel_lifecycle.py::test_two_real_cli_processes_stop_inflight_and_restart (timeout test barrier)
#   FAILED tests/test_sentinel_lifecycle.py::test_stop_during_wait_not_full_interval (timeout test barrier)
#   → échecs d'environnement (barrières de temps de subprocess), préexistants, non liés au ticket ; re-vérifiés après implémentation
```

## Périmètre d'implémentation confirmé (fichiers réellement concernés)

| Fichier | Rôle attendu |
|---|---|
| `sentinel/baseline.py` | `compute_network_id()` (inchangé), `detect_network_identity()` (inchangé), **nouveau : résolveur d'identité + classification KNOWN/UNKNOWN** |
| `sentinel/sentinel_manager.py` | `start()` : appel du résolveur **avant** `network_lock` / `init_sentinel_db` / `Owner` ; arrêt propre en état UNKNOWN |
| `tests/test_sentinel_netid.py` (nouveau) | Tests de régression des 12 scénarios obligatoires, `HOME` temporaire isolé, effets de bord vérifiés |
| `agent-exchange/sentinel-netid-01/SENTINEL-NETID-01-IMPLEMENTATION-REPORT.md` | Rapport de livraison |

## Décisions d'implémentation (conformes au périmètre de la mission §6)

- **R1** : algorithme `compute_network_id()` inchangé, identité complète → comportement identique à aujourd'hui.
- **R2** : nouvel état `UNKNOWN` ; aucun hash de triplet vide n'est créé, ni DB, ni baseline, ni session, ni owner, ni lock persistant ; arrêt propre avec diagnostic.
- **R3** : réutilisation d'une identité existante **uniquement** par correspondance exacte de triplet (CIDR + gateway IP + gateway MAC) sur une base existante en lecture seule via `_sentinel_read_snapshot()` ; aucune heuristique CIDR+IP seule, aucune MAC inconnue, aucun "plus récent", aucun "unique".
- **R4** : aucune sonde ARP active, aucun seuil de confirmation ; une MAC observée différemment dans une seule lecture du cache ARP reste UNKNOWN, jamais CHANGED.
- **R5** : aucune migration, aucun nouveau champ SQLite, aucun renommage/migration de base, aucun changement de contrat `session_id`, aucun changement du système de persistance A2.

## Blocages potentiels signalés à l'avance (à préciser dans le rapport final)

- La réutilisation fiable d'une identité existante **quand seule la MAC manque** mais que le reste du triplet (CIDR, gateway IP) correspond exactement à une base existante unique **ne peut pas être démontrée** avec les seules données historiquement persistées (limite identifiée par la conception `DEEPSEEK-DESIGN.md` §1). Ce cas restera `UNKNOWN` dans cette livraison : c'est le comportement sûr conservateur exigé.
- `CHANGED` fiable (vraie nouvelle passerelle, observation fiable et non contradictoire) peut produire un nouvel `network_id` **uniquement** si la MAC nouvelle est complète et fiable ; l'ancienne base reste intacte.
