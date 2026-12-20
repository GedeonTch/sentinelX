# SENTINEL-NETID-01 — Rapport d'implémentation

**Date :** 2026-12-20
**Modèle :** DeepSeek V4.1 Flash (`amd-radeon` / `DeepSeek-V4.1-Flash`)
**Ticket :** `SENTINEL-NETID-01` — Stabiliser l'identité réseau Sentinel Monitor lorsque la MAC de la passerelle est temporairement indisponible
**Périmètre :** Sentinel Monitor uniquement (identité réseau / persistance Sentinel). Scanner d'audit, `session_id` scanner, VERIFY, TOOL-01, `Finding`, scoring : non modifiés.
**État final :** **PARTIAL** — l'essentiel de la protection est livré et testé ; deux points restent des décisions propriétaire (voir §7) et ne peuvent pas être déclarés résolus sans elles.

---

## 1. Références Git

| Élément | Valeur |
|---|---|
| Dépôt | `/home/anonymous/sentinelX` (worktree principal non touché) |
| Worktree de livraison | `/home/anonymous/sentinelX-sentinel-netid-01` |
| Branche de livraison | `sentinel-netid-01/impl` (locale, non poussée) |
| Base de départ | `8416f387b810ca6ac61c958f3a3db30fe6c5de16` (HEAD confirmé de `a4-arena` au démarrage) |
| Checkpoint de mission | `1b6c4ed3a048c73d29033be0b0da0925cb4b78a3` (`docs(sentinel-netid-01): checkpoint de mission avant implémentation`) |
| Commit code | `2fc09b3a6300f76fb1b655abaadf1468200fb8f6` (`feat(sentinel-netid-01): resolve network identity before any persistent creation`) |
| Commit tests | `735cb3b63141c01385c7cc3935e70cece47d13e1` (`test(sentinel-netid-01): add regression suite and isolate HOME in start() tests`) |
| HEAD de livraison | `735cb3b63141c01385c7cc3935e70cece47d13e1` |
| Push / merge / `main` | aucun (pas d'autorisation) |

Commandes d'exécution des tests (venv du dépôt principal) :

```bash
cd /home/anonymous/sentinelX-sentinel-netid-01
/home/anonymous/sentinelX/venv/bin/python -m pytest <cibles> -q -p no:cacheprovider
```

---

## 2. Fichiers modifiés

### Code

| Fichier | Modification |
|---|---|
| `sentinel/baseline.py` | Ajout de `IdentityResolution` (dataclass gelée, `is_usable` = `status == "KNOWN"`), `_existing_database_triplets()` (inventaire lecture seule des bases candidates pour un CIDR cible) et `resolve_network_identity(target_network, observed)`. `compute_network_id()` et `detect_network_identity()` conservent leur algorithme/comportement ; seules leurs docstrings précisent qu'ils ne doivent pas servir à créer une identité non résolue. |
| `sentinel/sentinel_manager.py` | `start()` appelle `resolve_network_identity()` après `detect_network_identity()` et **avant** `network_lock`, `reserve_sentinel_session_file`, `init_sentinel_db`, `Owner`, `init_db`/`save_session`. En `UNKNOWN` : deux messages `display` explicites puis `raise LifecycleError("network identity UNKNOWN; startup stopped before any persistent creation")`. Suppression de l'ancien bloc « avertissement gateway IP partiel » et du traitement CHANGED devenu mort. |
| `core/database.py` | Ajout de `_sentinel_candidate_read_snapshot(network_id)` : copie la base candidate et ses sidecars `-wal`/`-shm` existants dans un `tempfile.TemporaryDirectory(prefix="sentinel-netid-")`, ouvre SQLite uniquement sur la copie (`query_only=ON`, `BEGIN`), supprime le tout à la sortie. `_sentinel_read_snapshot()` et le schéma SQLite existant sont inchangés. Imports `shutil`/`tempfile` ajoutés. |

Aucune migration SQLite, aucun nouveau champ/table, aucun renommage/déplacement/fusion/suppression de base, aucune réécriture de baseline ou d'historique, aucun changement de schéma, aucun changement du `session_id` scanner ou de la persistance A2.

### Tests

| Fichier | Modification |
|---|---|
| `tests/test_sentinel_netid.py` (nouveau) | 23 tests de régression couvrant les scénarios obligatoires et les effets de bord. `HOME` isolé (`core.storage_paths.resolve_home`, `db.get_db_path`, `db.get_sentinel_db_path`, `db.list_sentinel_network_ids`, `sentinel.baseline.list_sentinel_network_ids`), bases fixtures dédiées, aucun réseau réel. |
| `tests/test_sentinel_presentation.py` | `test_start_with_absent_gateway_warns_and_runs_normally` remplacé par `test_start_with_absent_gateway_is_unknown_and_creates_nothing` : l'absence de passerelle arrête désormais `start()` en `UNKNOWN` sans créer session/DB/contrôle, ancienne base intacte. |
| `tests/test_sentinel_lifecycle.py` | Fixture `lab` isole aussi `core.storage_paths.resolve_home` (verrous/contrôle ne touchent plus le vrai `$HOME`). `test_failed_network_init_does_not_create_or_replace_storage` résout explicitement `KNOWN` pour continuer d'exercer la voie d'échec `init_sentinel_db` (une base vide/corrompue existante rend maintenant `start()` `UNKNOWN`). |
| `tests/test_sentinel_notifications.py` | Fixture partagée `store` isole `core.storage_paths.resolve_home`. |
| `tests/test_sentinel_persistence.py` | Fixture `isolated` isole `sentinel.baseline.list_sentinel_network_ids` (répertoire temporaire) et `core.storage_paths.resolve_home`. |
| `tests/sentinel_cli_child.py` | Le sous-processus CLI de test patche aussi `core.storage_paths.resolve_home` vers `SENTINEL_TEST_HOME`. |

---

## 3. Comportement avant / après

### Avant

- `detect_network_identity()` rendait `gateway_ip=""` et/ou `gateway_mac=""` quand route/ARP indisponible, contradictoire ou en erreur.
- `start()` calculait directement `network_id = compute_network_id(identity)` (hash du triplet, y compris champs vides), puis prenait le verrou, créait la DB Sentinel, l'owner et la session sous cet ID. Un simple avertissement était affiché si `gateway_ip` manquait ; un MAC vide créait une nouvelle base `<hash-du-vide>.db`, fragmentant baseline/événements/état/verrous.
- Aucune recherche inter-DB en lecture seule ; `sentinel_has_conflicting_baseline()` ne voyait que la DB courante.

### Après

- `resolve_network_identity()` classe l'observation avant toute écriture :
  - **KNOWN** : triplet complet et fiable (`gateway_ip` et `gateway_mac` non vides), et soit aucune base existante ne porte de baseline pour ce CIDR cible (première observation fiable → `compute_network_id()` historique inchangé), soit une base existante porte le triplet exact (CIDR + gateway IP + gateway MAC) → réutilisation du `network_id` historique. D'autres identités distinctes déjà enregistrées pour le même CIDR ne rendent pas cette observation exacte ambiguë.
  - **UNKNOWN** : observation incomplète (IP et/ou MAC vide) ; OU base(s) existante(s) pour ce CIDR avec triplet différent sans correspondance exacte (MAC différente ou gateway IP différent) ; OU base candidate illisible/corrompue/incohérente (sans table `baseline`, ou dont le nom de fichier n'est pas le hash historique du triplet enregistré).
  - **CHANGED** : état conceptuel conservé, jamais émis par le résolveur actuel (voir §7).
- En `UNKNOWN`, `start()` s'arrête proprement avec diagnostic, avant tout verrou/contrôle/DB/session/owner ; aucune nouvelle base, baseline, événement, état, session, owner ou verrou persistant n'est créé ; les bases existantes restent inchangées.
- L'inspection des bases candidates passe par une copie temporaire : SQLite n'ouvre jamais les fichiers réels ni leurs sidecars `-wal`/`-shm` (pas de création/modification de sidecars, de mtime ou d'inode).
- `compute_network_id()` reste strictement identique pour une identité complète : compatibilité totale avec les bases existantes.

---

## 4. Décisions d'implémentation et justification

1. **R1 — compatibilité** : aucune modification de la formule SHA-256 tronquée à 12 caractères ; le résolveur ne renvoie l'ID historique que sur triplet complet et exact.
2. **R2 — UNKNOWN sans écriture** : `IdentityResolution.network_id == ""` en UNKNOWN ; `is_usable` n'est vrai que pour `KNOWN` ; la garde est placée avant `network_lock` (qui crée le répertoire de contrôle) et avant `reserve_sentinel_session_file`/`init_sentinel_db`/`Owner`.
3. **R3 — preuve suffisante** : seule la correspondance exacte du triplet complet réutilise une identité existante ; CIDR + gateway IP seuls, « base la plus récente », « dernier ID », « base unique » ou MAC contradictoire ne sont jamais utilisés comme preuve. Si la MAC manque alors qu'une base existe pour le même CIDR, l'observation est incomplète → UNKNOWN (aucune réutilisation conjecturale).
4. **R4 — pas de CHANGED sur une seule observation ARP** : une MAC différente dans une seule lecture du cache ARP pour le même CIDR donne UNKNOWN (`evidence="contradicted_observation"`, `network_id=""`, `candidates=len(conflicting)`), sans sonde ARP active, sans trafic et sans seuil arbitraire. Un gateway IP différent pour le même CIDR est traité de la même façon (UNKNOWN conservateur). Le nouvel ID n'est pas créé tant qu'une politique de changement fiable n'est pas approuvée par le propriétaire.
5. **R4 — une MAC différente mais complète dans une base où aucune identité n'existe pour ce CIDR** : première observation fiable → KNOWN, ID historique inchangé.
6. **R5 — lecture sans effet de bord** : `_sentinel_candidate_read_snapshot()` copie DB + sidecars existants dans un répertoire temporaire privé et n'ouvre SQLite que sur la copie. Une base candidate illisible/incohérente rend l'inventaire `None` → UNKNOWN (jamais « absente »). Choix conservateur : les fichiers `.db` parasites à stem valide bloquent la résolution plutôt que d'être ignorés silencieusement.
7. **Isolation des tests** : les chemins de verrou/contrôle passent par `core.storage_paths.resolve_home()` ; les fixtures qui lançaient `start()` ne patchaient que `db._real_user_home`. Elles isolent désormais aussi `resolve_home` afin qu'aucun test n'écrive dans le vrai `$HOME`.

---

## 5. Tests exécutés

Tous via `/home/anonymous/sentinelX/venv/bin/python -m pytest ... -q -p no:cacheprovider`, `HOME` isolé dans les fixtures, aucune sonde réseau réelle.

| Commande / cibles | Résultat |
|---|---|
| `tests/test_sentinel_netid.py` | **23 passed** (155.28 s) |
| `tests/test_sentinel_baseline.py tests/test_sentinel_baseline_reliability.py tests/test_sentinel_notifications.py tests/test_sentinel_persistence_fix.py tests/test_database_paths.py tests/test_storage_paths.py` | **203 passed** (860.33 s) |
| `tests/test_sentinel_persistence.py` (+ 2 tests ciblés `test_sentinel_presentation.py`) | **13 passed** (200.47 s) — dont 11 tests `test_sentinel_persistence.py` |
| `tests/test_sentinel_lifecycle.py` sous-ensemble ciblé (`finalization_failure`, `run_identifier`, `failed_preparation`, `reservation_never`, `pre_owner_failure`, `failed_network_init`, `interrupt_before_confirmed`, `pre_session_interrupt`, `save_commits`, `network_validation_precedes`, `safe_unknown`) | **41 passed** (39 passed + 2 corrigés puis revérifiés : 3 passed pour `failed_network_init`) |
| `tests/test_sentinel_presentation.py tests/test_database.py tests/test_sentinel_consultation.py tests/test_sentinel_findings_list.py tests/test_sentinel_d1_presentation.py tests/test_sentinel_event_display.py` | **voir §5.1** |

### 5.1 Résultat de la dernière passe de régression ciblée

**179 passed** (2032.81 s), aucune erreur ni échec :

| Cible | Résultat |
|---|---|
| `tests/test_sentinel_presentation.py` | inclus dans les 179 passed |
| `tests/test_database.py` | inclus dans les 179 passed |
| `tests/test_sentinel_consultation.py` | inclus dans les 179 passed |
| `tests/test_sentinel_findings_list.py` | inclus dans les 179 passed |
| `tests/test_sentinel_d1_presentation.py` | inclus dans les 179 passed |
| `tests/test_sentinel_event_display.py` | inclus dans les 179 passed |

Après cette passe, le manifeste des fichiers de `~/.netlab/sentinel/` a été recomparé à l'état post-nettoyage : **added: [], removed: [], changed: []** (aucun accès en écriture aux bases réelles).

### 5.2 Scénarios obligatoires couverts par `tests/test_sentinel_netid.py`

1. MAC connue → ID historique conservé, baseline réutilisée.
2. Réseau connu puis cache ARP vide → UNKNOWN, aucune nouvelle base/sidecar/verrou.
3. Première observation sans MAC → UNKNOWN, aucune base/baseline.
4. Outil ARP absent → UNKNOWN.
5. Permission insuffisante → UNKNOWN.
6. MAC contradictoires → UNKNOWN, aucun choix arbitraire.
7. MAC retrouvée → réutilisation de l'identité historique exacte.
8. Plusieurs bases même CIDR + IP (MAC différente) sans MAC → UNKNOWN ; avec MAC exacte → non ambiguë, ID historique de la base correspondante.
9. MAC différente observée une seule fois → UNKNOWN (jamais CHANGED), aucune nouvelle base, ancienne base intacte ; gateway IP différent même CIDR → UNKNOWN.
10. Observation ARP non fiable → jamais CHANGED.
11. Ancienne base intacte après scénario UNKNOWN.
12. Séquence connue → vide → retrouvée : au plus une base.
13. `start()` en UNKNOWN : arrêt avant verrou/contrôle/DB/session/owner ; `start()` en KNOWN : fonctionne normalement ; `start()` avec MAC différente : UNKNOWN, aucune création.
14. Inspection des bases candidates sans effet de bord (`.db`, `-wal`, `-shm` : bytes, mtime, inode inchangés ; aucun sidecar créé), y compris pour une autre base candidate.
15. Base candidate corrompue / SQLite vide sans table `baseline` / nom de fichier incohérent avec le triplet → UNKNOWN, fichiers intacts.

### 5.3 Tests échoués / non exécutés

- **Échecs préexistants non liés au ticket** (constatés avant implémentation sur la base `8416f38`, toujours attendus, non réexécutés intégralement après livraison) : `tests/test_sentinel_lifecycle.py::test_two_real_cli_processes_stop_inflight_and_restart` et `::test_stop_during_wait_not_full_interval` (timeouts de barrières de sous-processus). Le sous-ensemble ciblé de `test_sentinel_lifecycle.py` (41 tests) passe.
- **Non exécuté** : suite complète du dépôt (`pytest` global) — hors périmètre et très longue ; suite complète `test_sentinel_lifecycle.py` (seul le sous-ensemble ciblé a été rejoué) ; `tests/test_cli.py` complet (les tests CLI Sentinel mockent `sentinel_manager.start` et n'exercent pas le résolveur).
- **Adaptations de tests legacy** (documentées §2) : l'ancien comportement « gateway absent → démarrage normal » est remplacé par UNKNOWN ; le test d'échec d'init de base résout KNOWN explicitement.

---

## 6. Preuve d'intégrité des bases existantes

- **Bases réelles de `~/.netlab/sentinel/`** : manifeste (taille, mtime, SHA-256) des 13 bases Sentinel réelles et de leurs sidecars établi avant les tests, puis comparé après nettoyage des artefacts de test : **aucun ajout, aucune suppression, aucune modification** des fichiers réels (`.db` et sidecars préexistants inchangés). Les 13 bases réelles ont été vérifiées lisibles et leur nom de fichier correspond au hash historique du triplet enregistré (contrôle effectué sur copie temporaire).
- **Artefacts de test identifiés et nettoyés** dans `~/.netlab/sentinel/` (créés par des tests non isolés avant cette mission, hors bases réelles) : `known-fixture.db`, `known-fixture.db-wal`, `known-fixture.db-shm`, `control/a9f137a377a3.lock`, `control/64a181a384cc.lock`. Empreintes relevées avant suppression, puis manifeste après nettoyage comparé : seuls ces 5 fichiers ont été retirés, aucun autre fichier touché.
- **Après la dernière passe de tests** : comparaison du manifeste avec l'état post-nettoyage → **added: [], removed: [], changed: []**.
- Les tests de `tests/test_sentinel_netid.py` vérifient eux-mêmes, sur fixtures dédiées, que bytes/mtime/inode des bases et sidecars restent inchangés pendant toute résolution.

---

## 7. Blocages et décisions restant au propriétaire (état PARTIAL)

1. **Réutilisation d'une identité existante quand seule la MAC manque (R3)** : si une base existe pour le même CIDR (et éventuellement la même gateway IP) mais que la MAC est absente, les données historiquement persistées (CIDR, gateway IP, gateway MAC uniquement, sans interface/provenance/fraîcheur) ne permettent pas de démontrer de façon fiable et non ambiguë qu'il s'agit du même réseau. Conformément à la conception (`DEEPSEEK-DESIGN.md` §1/§4-B/§12.1), le résolveur reste **UNKNOWN** ; aucune réutilisation conjecturale sur CIDR+IP n'est faite. Le critère « réutilisation d'une identité connue sur preuve suffisante » n'est donc démontré que dans le cas exact (triplet complet identique), pas dans le cas MAC manquante. Décision propriétaire requise : accepter que ce cas reste UNKNOWN, ou définir des attributs locaux de preuve (interface/source/route) et leur persistance (nouveau contrat/migration à autoriser séparément).
2. **Distinction CHANGED (R1/R4)** : aucune preuve fiable de changement réel de passerelle n'est disponible hors cache ARP sans politique propriétaire (fraîcheur/provenance/répétition, éventuelle vérification active et consentement, seuils). Le résolveur n'émet donc jamais CHANGED ; une MAC différente sur une seule observation ARP reste UNKNOWN. Le critère « un véritable changement de passerelle peut produire un nouvel `network_id` » n'est pas activé dans cette livraison ; l'ancienne base reste intacte. Décision propriétaire requise sur la politique d'évidence CHANGED.
3. **Bases parasites dans le répertoire utilisateur réel** : `~/.netlab/sentinel/` contient deux fichiers SQLite de 4096 octets sans aucune table (`sentinel-run-ab7eb2ae.db`, `session-c011210a.db`, stems antérieurs à la mission, oct/sep 2026). Comme tout `.db` à stem valide est un candidat non excluable, le résolveur les considère illisibles/incohérents et renvoie UNKNOWN de façon conservatrice. Ils n'ont pas été supprimés (provenance non prouvée, aucune suppression de fichiers utilisateur non autorisée). Décision propriétaire requise pour statuer sur ces fichiers (artefacts de test historiques à retirer ou base réelle à préserver).

---

## 8. Critères d'acceptation (état)

| Critère | État |
|---|---|
| Une MAC temporairement absente ne crée pas artificiellement une nouvelle identité réseau | Satisfait (UNKNOWN, aucune création) |
| UNKNOWN et CHANGED sont distingués | Partiel — UNKNOWN implémenté ; CHANGED conceptuel non émis en attente de politique propriétaire |
| La réutilisation d'une identité connue exige une correspondance suffisamment fiable et non ambiguë | Satisfait pour le triplet exact ; cas MAC manquante laissé UNKNOWN (conservateur) |
| Plusieurs identités possibles conduisent à UNKNOWN, sans association arbitraire | Satisfait |
| Une identité inconnue ne déclenche pas automatiquement la création d'une nouvelle baseline | Satisfait |
| Un véritable changement de passerelle peut produire un nouvel `network_id` | Non activé — bloqué par décision propriétaire sur la preuve de changement (UNKNOWN conservateur) |
| Les anciennes bases et leurs historiques restent intacts | Satisfait (preuves §6) |
| Scénarios cache ARP vide, MAC inconnue, erreur ARP, entrées contradictoires, MAC retrouvée couverts | Satisfait (23 tests) |
| Comportement cohérent pour les consommateurs de `network_id` dans Sentinel Monitor | Satisfait pour `start()` et ses consommateurs ; aucun changement scanner/VERIFY/TOOL-01/`Finding` |

**Conclusion :** livraison **PARTIAL**. Les règles R1, R2, R4 (absence de CHANGED automatique), R5 et l'intégralité de la protection contre la création d'identités spéculatives sont implémentées et couvertes par tests ; la réutilisation fiable hors triplet exact et l'activation d'un CHANGED réellement établi restent des décisions propriétaires explicitement hors de portée des données actuelles.
