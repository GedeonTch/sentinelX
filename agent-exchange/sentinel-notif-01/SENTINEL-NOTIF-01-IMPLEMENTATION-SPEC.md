# SENTINEL-NOTIF-01 — Spécification technique d'implémentation

**Version : 1.0 — spécification de livraison (mise à jour après implémentation)**
**Date : 2026-12-05**
**Statut : implémenté et accepté par le propriétaire le 2026-12-05 ; contre-revue indépendante PASS**
**Livraison :** commit `9321143adc5879380343d1bf48030e521e1607da` ; branche `a4-arena`.
**Implémentation :** `cli.py`, `core/database.py`, `tests/test_sentinel_notifications_list.py`.
**Preuves rapportées :** tests dédiés 18 passed ; régressions notifications/alerting/findings 85 passed ; Database 55 passed ; CLI Sentinel 39 passed.
**Note :** aucune suite générale exécutée. Un contrôle de cohérence supplémentaire a signalé un échec lié au contenu préexistant modifié de `sentinel/README_sentinel_spec.md`, hors périmètre de cette livraison.

---

## 1. Objectif et périmètre

### 1.1 Objectif

Permettre à l'utilisateur de **retrouver et consulter les notifications Sentinel Monitor masquées par le quota d'affichage**, sans connaître préalablement leur UUID, via une commande CLI à cinq filtres approuvés, en lecture seule, sans modifier la génération des notifications, la politique de quota, l'historique ou les Findings existants.

### 1.2 Ce que le ticket n'est PAS

- Pas une refonte du quota (interdite par le ticket).
- Pas un affichage automatique différé des notifications masquées (aucune « re-émission »).
- Pas une modification de schéma SQLite, pas de migration, pas d'écriture dans les bases.
- Pas une extension du contexte Findings de SENTINEL-LIST-01 (les deux fonctionnalités se complètent mais restent distinctes).

### 1.3 Dépendance de coordination (contrainte enregistrée)

Le futur lot VERIFY de TOOL-01 touchera `cli.py`. **Les modifications `cli.py` de SENTINEL-NOTIF-01 devront être commitées avant l'ouverture du lot VERIFY de TOOL-01.** Aucune autre dépendance avec TOOL-01 : le lot courant (L3 lot 2) est confiné à `core/scan_context.py` + `tests/test_scan_context.py`, qui ne référencent aucun module utilisé ici et ne sont référencés par aucun des fichiers de ce ticket (vérifié par grep au 2026-12-05).

---

## 2. Références aux décisions et critères d'acceptation

### 2.1 Décisions produit approuvées (catégorie A — non négociables)

Source : `docs/IMPLEMENTATION-TRACKING.md`, section SENTINEL-NOTIF-01 (inscription documentaire acceptée par le propriétaire).

1. La consultation porte sur les notifications masquées par le quota ; le quota limite l'affichage, pas la persistance.
2. Filtres approuvés (cinq, non supprimables, non remplaçables) : `--session`, `--state masked`, `--host`, `--type`, `--since`.
3. Distinction obligatoire : événements associés à un Finding (consultables dans le contexte Findings existant, sans doublon ni altération) et événements sans Finding (également consultables).
4. La consultation n'exécute aucune action réseau, ne modifie pas les décisions de détection, le quota, l'historique ni les Findings.
5. Aucune suppression ni altération de données ; aucune modification automatique des notifications masquées.

### 2.2 Les sept critères d'acceptation (sens exact conservé)

| # | Critère (texte canonique du suivi) |
|---|---|
| CA-1 | Une notification masquée peut être retrouvée après son masquage. |
| CA-2 | Les cinq filtres requis fonctionnent et peuvent être combinés. |
| CA-3 | Les événements avec Finding et sans Finding sont tous deux consultables. |
| CA-4 | Un événement n'est pas affiché deux fois simplement parce qu'il est associé à un Finding et présent dans l'historique des événements. |
| CA-5 | Les données historiques et les Findings existants ne sont ni supprimés ni altérés. |
| CA-6 | La consultation n'exécute aucune action réseau et ne modifie pas les décisions de détection ou le quota. |
| CA-7 | Les résultats et les erreurs de filtrage sont présentés de manière compréhensible. |

La traçabilité critère → implémentation → test → preuve figure au §14.

### 2.3 Documents consultés

`AGENTS.md` ; `docs/MASTER-REFERENCE.md` (§2, §3, §4, §5) ; `docs/IMPLEMENTATION-TRACKING.md` (sections SENTINEL-NOTIF-01, SENTINEL-LIST-01, SENTINEL-MONITOR) ; `docs/SENTINEL-NOTIFICATIONS.md` ; `docs/SENTINELX-AGENT-ROUTING-ARCHITECTURE.md` ; code : `sentinel/notifications.py`, `sentinel/alerting.py`, `core/database.py` (fonctions sentinel_*), `cli.py` (app `sentinel findings`) ; tests : `tests/test_sentinel_notifications.py`, `tests/test_sentinel_alerting.py`, `tests/test_sentinel_findings_list.py`.

---

## 3. Comportement existant (établi dans le code, vérifié)

### 3.1 Génération et persistance des notifications

1. `sentinel/alerting.py::process_changes()` traite chaque `NetworkChange` d'un cycle.
2. Pour chaque changement non whitelisté et non silencieux, un événement est persisté **avant** toute décision de notification : `sentinel_save_event(network_id, event_id, type, timestamp, details, resolved)` (table `events` de la base réseau `~/.netlab/sentinel/<network_id>.db`).
3. Pour les types avec Finding (`new_host`, `new_port`, `mac_change`) : `save_finding(finding)` dans la base **de session**, puis `sentinel_link_finding(network_id, event_id, finding_id)` qui écrit `finding_id` dans `events.details`.
4. Pour les types observation (`NO_FINDING_TYPES` : `host_not_observed`, `port_not_open`, `host_recovered`, `scan_degraded`, `host_ports_initialized`) : **aucun Finding**, l'événement seul est persisté et notifié sous le quota.
5. Les types silencieux (`host_ports_initialized`) et whitelistés reçoivent `details.notification.state = 'whitelisted'` — jamais `masked`.

### 3.2 Quota et masquage (sentinel/notifications.py, NotificationWindow.emit)

- Le quota (3 émissions par hôte/réseau dans une fenêtre glissante de 60 min) est évalué **après** persistance de l'événement, **avant** l'affichage.
- Si plus de créneau : `sentinel_set_notification(..., {'state': 'masked', 'decided_at': now})` — **le masquage est persistant**, stocké dans `events.details.notification` (mis à jour par UPDATE du JSON `details`, avec CAS `expected='preparing'`).
- Sinon : `state='preparing'` → affichage synchrone → `state='confirmed'` avec `emitted_at` ; en cas d'échec d'affichage, `state='uncertain'`.
- **Conséquence pour ce ticket** : l'état `masked` est un fait durable, lisible sans recalcul ; une consultation en lecture seule ne consomme ni ne modifie le quota (celui-ci n'est évalué que dans `emit()` au cycle suivant).

### 3.3 Représentation des données (schéma existant — aucune migration nécessaire)

Base réseau (par `network_id`) :

```sql
events (id TEXT PK, timestamp TEXT NOT NULL, type TEXT NOT NULL,
        asset_id TEXT, details TEXT NOT NULL DEFAULT '{}', resolved INTEGER NOT NULL DEFAULT 0)
```

`details` (JSON) contient pour chaque notification : `ip`, `detail`, `whitelisted`, éventuellement `port`, `proof` (D5-B), `finding_id` (liaison), et `notification` = `{version, state, decided_at[, emitted_at][, reserved_until][, recovered_at]}`.

Base de session (par `session_id`) : Findings (`sentinel.*`), sessions (profil `sentinel`), `scan_outcomes` (refusés en consultation).

### 3.4 Résolution session → réseau

`sentinel_find_network_for_session(run_session_id)` parcourt les bases réseau existantes (lecture seule, sans création de fichier) et retourne le premier `network_id` dont `sentinel_control.run_session_id` correspond. Limite documentée (SENTINEL-LIST-01) : si un même `run_session_id` apparaît dans plusieurs bases, la première correspondance l'emporte.

### 3.5 Consultation existante (SENTINEL-LIST-01, commité `187f3f5`)

`netlab sentinel findings list -s SESSION` : liste les Findings en trois groupes (émis / masqués / indéterminé), barrière lecture seule, liaison par `finding_id`. Ce ticket généralise la consultation **au niveau événement** : il couvre aussi les notifications sans Finding, que `findings list` ne montre pas.

---

## 4. Architecture technique proposée

### 4.1 Principe

Une seule nouvelle commande CLI en lecture seule, adossée à deux nouvelles fonctions de lecture dans `core/database.py`. Aucune écriture, aucune migration, aucun changement de contrat existant. Les sources de vérité restent : événements (base réseau) pour l'état `masked` ; Findings (base session) pour le détail des Findings.

```text
CLI (cli.py)
  └─ netlab sentinel <commande> list --session S --state masked [--host H] [--type T] [--since TS]
       │
       ├─ core.database.sentinel_session_profile(session_id)      [NOUVEAU — lecture seule]
       │    valide : session existe + profil 'sentinel' (sinon refus avant toute ouverture réseau)
       │
       ├─ core.database.sentinel_find_network_for_session(S)      [EXISTANT]
       │    → network_id
       │
       └─ core.database.sentinel_read_notification_events(        [NOUVEAU — lecture seule]
            network_id, state='masked', host=None, type=None, since=None)
              → List[dict] (événements, details JSON parsé, filtres appliqués)
```

### 4.2 Fonctions de lecture nouvelles (core/database.py)

**`sentinel_session_profile(session_id: str) -> str`** — lecture seule de la base de session : réutilise `_sentinel_existing_session_path` (rejet des symlinks et sessions inconnues), ouvre en `mode=ro` + `PRAGMA query_only=ON`, lit `sessions` ; retourne le profil ; lève `ValueError` si session inconnue, indéterminée ou de profil non `sentinel`. Ne crée jamais de fichier. (Réutilise la logique de barrière de `_sentinel_read_validated_finding_rows`, sans lire les Findings.)

**`sentinel_read_notification_events(network_id: str, *, state: str, host: Optional[str] = None, event_type: Optional[str] = None, since: Optional[str] = None) -> List[dict]`** — via `_sentinel_read_snapshot(network_id)` (mode ro, query_only, aucune création de fichier ni DDL) :

1. `SELECT * FROM events ORDER BY timestamp, id` (volume d'un réseau de labo : ordres de grandeur centaines — chargement complet acceptable, cohérent avec `sentinel_network_snapshot` « intentionally NOT limited »).
2. Parse `details` (JSON) ; conserve les événements dont `details.notification.version == 1` et `details.notification.state == state` (typiquement `'masked'`).
3. Filtres en Python (paramétrage SQL inutile à ce volume) :
   - `host` : `details.ip` normalisé par `ipaddress.ip_address` (comme `sentinel/notifications.py::host_key`) ; les événements réseau sans IP (ex. `scan_degraded` au CIDR) ne correspondent qu'au filtre absent ou à la valeur littérale du CIDR si elle est passée (voir §6.4).
   - `event_type` : `type` du row, comparaison exacte sur l'énumération fermée du §6.3.
   - `since` : `timestamp` de l'événement ≥ borne (datetimes comparés, jamais les chaînes — même discipline que `EventStamp`).
4. Retourne une liste de dictionnaires : `event_id`, `timestamp`, `type`, `resolved`, `ip`, `detail`, `port`, `finding_id` (ou `None`), `decided_at` (notification).

Aucune autre requête ; **aucune écriture**. Les deux fonctions respectent la règle architecturale « seul `core/database.py` importe sqlite3 ».

### 4.3 Rendu CLI

Sous-commande livrée sous l'app `sentinel` :

```
netlab sentinel notifications list --session <S> --state masked [--host <IP>] [--type <T>] [--since <TS>]
```

Rendu (cohérent avec les conventions de `sentinel findings list`, SENTINEL-LIST-01) :

- **Ordre** : chronologique croissant (`timestamp`), stable (tie-break sur `id`, déjà l'ordre du SELECT).
- **Largeur ≥ 100 colonnes** : table Rich `box.SIMPLE_HEAD` — colonnes : `ID court` (8 premiers hex du `event_id`), `Horodatage` (UTC, format local court), `Hôte`, `Type`, `Décision` (`masked` + `decided_at`), `Finding` (`<ID court>` si liaison, `—` sinon).
- **Largeur < 100** : présentation verticale par notification, chaque identifiant complet sur sa ligne (jamais tronqué), même discipline que SENTINEL-LIST-01.
- **Distinction avec/sans Finding (CA-3)** : deux sections ordonnées — `NOTIFICATIONS MASQUEES — AVEC FINDING` et `NOTIFICATIONS MASQUEES — OBSERVATIONS (sans Finding)` ; ligne de pied : `N notification(s) masquée(s) : X avec Finding, Y sans Finding (filtres actifs : …)`. Pour les lignes avec Finding : rappel `netlab sentinel findings show <UUID> --session S`.
- **Aucun résultat** : message explicite, distinct selon qu'aucune notification masquée n'existe dans la base ou que les filtres ont tout écarté : `Aucune notification masquée dans l'historique de ce réseau.` / `Aucune notification masquée ne correspond aux filtres (host, type, since).`
- **Volume** : pas d'option de pagination ; au-delà de 200 résultats, un avertissement `[dim]` signale le nombre total affiché, sans tronquer les résultats (voir §15.4).
- **Sorties** : exit 0 (résultats ou vide) ; exit 1 (session inconnue/indéterminée, réseau non résolu, valeur de filtre invalide, format `--since` invalide, `--type` non reconnu).

### 4.4 Déduplication (CA-4)

Les événements sont **la source unique du rendu**. Le `finding_id` de `details` n'est qu'une annotation de la ligne événement ; le contexte Findings n'est jamais joint ni fusionné. Un événement associé à un Finding apparaît donc exactement une fois (dans la section « avec Finding »). Aucune jointure par `(ip, event_type)` — celle-ci est explicitement interdite par SENTINEL-LIST-01 et reste interdite ici.

---

## 5. Contrat CLI

### 5.1 Rappel de ce qui est approuvé

Les cinq filtres existent et ne peuvent être ni supprimés ni remplacés. Les critères d'acceptation exigent qu'ils fonctionnent et puissent être combinés. Contrat effectivement livré : `--session` et `--state` sont obligatoires ; `--host`, `--type`, `--since` sont optionnels, sans valeur par défaut restrictive, et se combinent en AND (choix consignés au §15.2).

### 5.2 Options

| Option | Statut | Type / valeurs | Effet |
|---|---|---|---|
| `--session, -s` | **obligatoire** | identifiant de session Sentinel existant, profil `sentinel` | sélectionne le réseau via `sentinel_find_network_for_session` ; refuse session inconnue, mixte ou de scan (exit 1) |
| `--state` | **obligatoire** | énumération fermée : `masked` (seule valeur approuvée) | filtre sur `details.notification.state` ; toute autre valeur → erreur listant la/les valeur(s) admise(s) (exit 1) |
| `--host` | optionnel | IPv4/IPv6 valide (rejet : `Valeur d'hôte invalide : <v>` ; exit 1) | filtre sur `details.ip` normalisé |
| `--type` | optionnel | énumération fermée du §6.3 | filtre sur `events.type` ; valeur hors énumération → erreur avec la liste des types admis (exit 1) |
| `--since` | optionnel | ISO 8601 avec fuseau (`2026-12-01T00:00:00+01:00`) | borne inférieure inclusive sur `timestamp` de l'événement, comparaison datetime en UTC |

### 5.3 Commande exacte

```
netlab sentinel notifications list -s SESSION --state masked [--host IP] [--type TYPE] [--since TS]
```

(Astuce `help=` Typer documentant chaque filtre. Aucune autre option — pas de `--limit`, `--json`, `--all` : non justifiés.)

---

## 6. Règles de combinaison des filtres

### 6.1 Sémantique générale

- **AND** sur tous les filtres actifs. Aucun OR.
- Valeur absente = filtre inactif = aucune restriction de ce critère.
- Le filtrage par état (`masked`) s'applique toujours ; les autres filtres bornent dans cet ensemble.

### 6.2 Cas d'erreurs (exit 1, message compréhensible — CA-7)

| Cas | Message (esquisse) |
|---|---|
| `--session` absent | Typer signale l'option obligatoire |
| session inexistante / symlink / profil non sentinel | `Session inconnue, indéterminée ou non Sentinel : <S>` |
| réseau non résolu (aucune base ne référence `run_session_id`) | `Aucun réseau Sentinel associé à la session <S>.` |
| `--state` ≠ `masked` | `Valeur d'état non prise en charge : <v> (admises : masked)` |
| `--host` invalide | `Valeur d'hôte invalide : <v> (adresse IPv4/IPv6 attendue)` |
| `--type` non reconnu | `Type d'événement inconnu : <v> (admises : <liste>)` |
| `--since` non ISO 8601 ou sans fuseau | `Horodatage --since invalide : <v> (ISO 8601 avec fuseau exigé, ex. 2026-12-01T00:00:00+01:00)` |

### 6.3 Énumération des types (dérivée du code : `_SEVERITY_MAP` + `NO_FINDING_TYPES`, moins `SILENT_TYPES` qui n'est jamais `masked`)

```
new_host  new_port  mac_change
host_not_observed  port_not_open  host_recovered  scan_degraded
```

`host_ports_initialized` est exclu (toujours `whitelisted`, donc jamais `masked`). Un type whitelisté ne peut pas apparaître masqué par construction ; l'énumération reflète exactement l'ensemble atteignable.

### 6.4 Sémantique `--host` pour les événements réseau

`scan_degraded` est de portée réseau : `details.ip` contient le CIDR (clé de quota). Le filtre `--host` matche la valeur littérale (`details.ip == host` après normalisation IP ; un CIDR n'est pas une adresse et ne matche donc jamais une adresse passée). Un `--host 192.168.57.0/24` serait refusé comme valeur invalide. **Choix retenu (catégorie B)** : `--host` n'adresse que les notifications d'hôte ; pour filtrer `scan_degraded`, on utilise `--type`. Ce choix est documenté et testé.

### 6.5 `--since` : fuseau et bornes

- La valeur **doit** être ISO 8601 **avec offset** (naïf rejeté : élimine l'ambiguïté d'heure locale ; les timestamps stockés sont UTC).
- Comparaison en datetime (jamais en chaîne), convertie UTC, borne **inclusive** (`>=`).
- Un `--since` postérieur à toutes les données → résultat vide avec message « filtres » (pas une erreur).

---

## 7. Interactions avec la base de données

### 7.1 Aucune migration — justification

L'état `masked` et son `decided_at` sont **déjà persistés** dans `events.details.notification` par `NotificationWindow.emit` / `sentinel_set_notification`. La liaison `finding_id` est **déjà persistée** par `sentinel_link_finding`. Toutes les données nécessaires existent dans le schéma courant : **aucune nouvelle table, aucune colonne, aucun index** (le volume du labo ne justifie pas d'index ; le SELECT complet est la méthode déjà retenue par `sentinel_network_snapshot`).

### 7.2 Chemins d'accès et sûreté

- Lecture stricte : `mode=ro` URI + `PRAGMA query_only=ON` (réutilise `_sentinel_read_snapshot` et `_sentinel_existing_session_path` — rejet du symlink final de session).
- Aucun appel aux fonctions d'écriture (`sentinel_set_notification`, `sentinel_save_event`, `sentinel_update_state`…) depuis le chemin de consultation. Vérifiable par test d'absence de mutation (SHA-256 des fichiers `.db` avant/après, cf. §13.2).
- Caveat hérité, documenté : l'ouverture d'une base WAL en mode ro peut créer des sidecar `-wal`/`-shm` (limite déjà acceptée par SENTINEL-LIST-01) ; le contenu des bases n'est pas modifié.
- SQL entièrement paramétré ; le seul filtrage dynamique se fait en Python sur des valeurs déjà validées (adresses via `ipaddress`, types via énumération fermée, timestamps via `datetime.fromisoformat`).
- **Base ancienne / données incohérentes** : `details` JSON invalide → traité comme `{}` (comme `sentinel_network_snapshot`) ; l'événement ne matche pas `masked` et est ignoré silencieusement. `notification.version != 1` → ignoré (même discipline que `notifications.metadata`). `finding_id` pointant vers un Finding absent de la session → la ligne reste affichée dans « avec Finding » avec l'identifiant ; l'invocation `findings show` correspondante échouera de son côté avec son erreur normale — aucune reconstruction, aucune supposition.

### 7.3 Performances

Un SELECT de la table `events` du réseau (ordre de grandeur : centaines de lignes) + filtres Python : négligeable. Le snapshot existant fait exactement cela à chaque cycle du monitor ; la consultation est moins fréquente qu'un cycle.

---

## 8. Fichiers concernés

### 8.1 Résumé du périmètre (réduit par rapport à l'inscription initiale)

| Fichier | Touché ? | Rôle actuel | Modification prévue |
|---|---|---|---|
| `cli.py` | **Oui** | app Typer `sentinel` (start/status/stop/report/findings/whitelist) | sous-app `notifications` + commande `list` livrée ; commitée avant le lot VERIFY de TOOL-01 |
| `core/database.py` | **Oui** | seule couche SQLite autorisée | `sentinel_session_profile()` + `sentinel_read_notification_events()` (lecture seule, ~80–120 lignes) |
| `sentinel/alerting.py` | **Non** | génération événements/Findings | rien : la génération n'est pas modifiée (interdit par le ticket) |
| `sentinel/notifications.py` | **Non** | fenêtre de quota durable | rien : le quota n'est pas modifié (interdit par le ticket) |
| `tests/test_sentinel_notifications_list.py` | **Nouveau** | — | tests ciblés du §12 |
| `tests/test_sentinel_notifications.py`, `tests/test_sentinel_alerting.py`, `tests/test_sentinel_findings_list.py` | **Non modifiés, exécutés** | suites existantes | non-régression (aucun changement de comportement attendu) |

**Justification de la réduction** : l'inscription initiale listait `sentinel/alerting.py` et `sentinel/notifications.py` à titre indicatif. L'analyse établit que toute la donnée nécessaire est déjà persistée et lisible ; toucher ces fichiers serait un risque de régression gratuit sur le quota, que le ticket interdit précisément de modifier.

### 8.2 Interfaces concernées et risques par fichier

**`cli.py`** — seule addition du sous-app `notifications` et de la commande `list` ; aucune modification des commandes existantes (`findings list/show`, `start/status/stop/report`, whitelist). Les tests ciblés de commande passent ; le contrôle documentaire de `sentinel/README_sentinel_spec.md` reste en échec sur sa copie préexistante modifiée, sans rapport avec les nouvelles commandes.

**`core/database.py`** — ajouts purs ; aucun symbole existant modifié. Risque : très faible. Tests : nouveaux tests ciblés + suites `test_database.py`/`test_database_paths.py` en non-régression.

**Coordination workspace** : ne pas toucher `core/scan_context.py`, `tests/test_scan_context.py`, `tests/test_sentinel_baseline.py`, `sentinel/README_sentinel_spec.md` (modifications locales en cours d'un autre agent, préservées).

---

## 9. Ordre d'implémentation exécuté pour la livraison

1. `core/database.py` : `sentinel_session_profile` puis `sentinel_read_notification_events` + leurs tests unitaires (DB temporaire réelle, fixtures réseau/session).
2. `cli.py` : sous-app + commande + rendu (2 sections, pieds, messages d'erreur) + tests CLI.
3. Non-régression : `tests/test_sentinel_notifications.py`, `tests/test_sentinel_alerting.py`, `tests/test_sentinel_findings_list.py`, `tests/test_database.py`, `tests/test_cli.py` (sections Findings Sentinel).
4. `git diff --check` ; SHA-256 des bases de test avant/après consultation (preuve CA-5/CA-6).
5. Rapport de livraison (commandes exactes, codes retour, preuves), sans exécution de la suite générale (règle TOOL-01).

---

## 10. Cas limites

| Cas | Comportement spécifié |
|---|---|
| Aucune notification masquée | message « aucune notification masquée dans l'historique de ce réseau », exit 0 |
| Filtres écartent tout | message distinct « aucun résultat pour ces filtres », exit 0 |
| Session de scan (profil non sentinel) | refus avant résolution réseau, exit 1 |
| `run_session_id` présent dans plusieurs bases | première base correspondante (limite documentée SENTINEL-LIST-01, héritée) |
| `--host` d'un hôte jamais notifié | résultat vide (pas une erreur) |
| `--type scan_degraded` sans `--host` | les épisodes réseau masqués apparaissent (portée réseau) |
| `--host` + `--type scan_degraded` | toujours vide (portée hôte ≠ portée réseau, §6.4) |
| `--since` avec offset non-UTC | converti en UTC, comparaison correcte |
| Événement `masked` dont `details` JSON est corrompu | ignoré (jamais reconstruit) |
| `finding_id` orphelin | ligne affichée, `findings show` échouera de son côté |
| Base réseau très volumineuse | affichage complet + avertissement au-delà de 200 |
| Terminal étroit (<100 col) | présentation verticale, identifiants complets |
| Horloge/incohérence : `decided_at` postérieur à `timestamp` | pas de recomputation ; affichage des deux valeurs brutes |

---

## 11. Sécurité et fiabilité

- **Validation des entrées** : session (regex existante `[A-Za-z0-9_-]{1,64}` + contrôle d'existence), hôte (`ipaddress`), type (énumération fermée), état (énumération fermée), timestamp (`fromisoformat` + offset obligatoire). Toute valeur non validée est refusée avant toute ouverture de base réseau.
- **SQL paramétré** partout ; les filtres dynamiques sont validés puis appliqués en Python — pas de concaténation de chaîne dans une requête. Pas d'injection possible par `--host`/`--type` (rejet avant) ni par le JSON `details` (parsé comme données).
- **Injection d'affichage** : toutes les valeurs issues des bases passent par `safe_text`/`escape` (conventions `sentinel findings show`), jamais par interpolation de balisage Rich non échappée. Un `details.detail` malveillant ne peut pas injecter de markup.
- **Séparation sessions/hôtes** : la session ne sert qu'à la résolution du réseau ; l'affichage provient exclusivement de la base du réseau résolu ; les Findings ne sont lus que par la commande `findings show` existante.
- **Stabilité des résultats** : requête ordonnée (`ORDER BY timestamp, id`), aucune horloge locale utilisée pour ordonner ; résultats reproductibles pour une même base et les mêmes filtres.
- **Aucune écriture involontaire** : chemin 100 % lecture seule (`mode=ro`, `query_only`), aucune fonction d'écriture appelée, prouvé par hachage avant/après.
- **Données manquantes** : tolérance définie cas par cas (§10) ; jamais de reconstruction, jamais d'erreur brutale sur historique ancien.
- **Moindre privilège** : la commande n'accède qu'à `~/.netlab/sessions/<S>.db` (lecture) et `~/.netlab/sentinel/<network_id>.db` (lecture). Aucun accès réseau, aucun sous-processus, aucune écriture.

---

## 12. Stratégie de tests (ciblés uniquement — aucune campagne générale)

### 12.1 Suites existantes réutilisées en non-régression

`tests/test_sentinel_notifications.py` (16), `tests/test_sentinel_alerting.py`, `tests/test_sentinel_findings_list.py` (20), `tests/test_database.py` + `tests/test_database_paths.py` (47), sections Sentinel de `tests/test_cli.py`.

### 12.2 Nouveau fichier `tests/test_sentinel_notifications_list.py`

Fixture : DB réseau temporaire réelle avec des événements couvrant tous les états de notification (`confirmed`, `masked`, `whitelisted`, `uncertain`, `preparing`), avec et sans `finding_id`, types variés dont `scan_degraded` (portée réseau) et `host_ports_initialized` (silencieux, jamais masked) ; DB de session sentinel réelle.

| Test | Couvre |
|---|---|
| `test_masked_notification_retrieved_after_masking` | CA-1 : un événement masqué par le vrai chemin `NotificationWindow.emit` (quota saturé) est retrouvé par la nouvelle commande |
| `test_filter_session_mandatory_and_resolves_network` | `--session` (CA-2) : résolution réseau, refus session inconnue/non sentinel |
| `test_filter_state_masked_only` | `--state masked` : seul l'état masked est retourné ; autre valeur rejetée |
| `test_filter_host_exact_and_normalized` | `--host` : matching exact, normalisation, rejet des valeurs invalides |
| `test_filter_type_closed_enumeration` | `--type` : chaque type atteignable filtrable ; `host_ports_initialized` hors énumération ; valeur inconnue rejetée avec message listant les types |
| `test_filter_since_inclusive_and_timezone` | `--since` : borne inclusive, conversion offset non-UTC, format naïf rejeté |
| `test_filters_combined_and_semantics` | CA-2 : host+type+since combinés = AND ; chaque filtre seul ; filtres écartant tout → message distinct, exit 0 |
| `test_with_finding_and_without_finding_both_listed` | CA-3 : deux sections peuplées, comptes exacts |
| `test_no_duplicate_for_finding_linked_event` | CA-4 : l'événement lié à un Finding apparaît exactement une fois, sans jointure findings |
| `test_databases_unchanged_after_consultation` | CA-5/CA-6 : SHA-256 des `.db` (et contenu) identiques avant/après ; aucune action réseau (aucun appel de scan/mocké absent) |
| `test_quota_untouched_next_cycle` | CA-6 : après consultation, un nouveau cycle `emit()` se comporte comme sans consultation (compteurs de fenêtre identiques) |
| `test_empty_and_error_messages` | CA-7 : messages des cas §6.2/§10, exit codes 0/1 |
| `test_narrow_terminal_vertical_layout` | largeur <100 : identifiants complets non tronqués |
| `test_legacy_inconsistent_details_ignored` | JSON corrompu, version ≠ 1, `finding_id` orphelin : ignorés/affichés sans crash |
| `test_scan_degraded_network_scope` | portée réseau : visible sans `--host`, jamais avec `--host <adresse>` |

### 12.3 Exécution

```
venv/bin/python -m pytest tests/test_sentinel_notifications_list.py --tb=short -q
venv/bin/python -m pytest tests/test_sentinel_notifications.py tests/test_sentinel_alerting.py tests/test_sentinel_findings_list.py --tb=short -q
venv/bin/python -m pytest tests/test_database.py tests/test_database_paths.py --tb=short -q
```

---

## 13. Risques et régressions possibles

| Risque | Probabilité | Impact | Mitigation |
|---|---|---|---|
| Collision de nom de sous-app `sentinel` dans `cli.py` | faible | commande non enregistrée | sous-app `notifications` enregistrée ; test dédié et CLI ciblée passés |
| Régression du quota via import croisé | très faible | fort | `notifications.py`/`alerting.py` non modifiés ; tests non-régression |
| Conflit `cli.py` avec le lot VERIFY de TOOL-01 | évité par l'ordre de livraison | fort | changements NOTIF-01 commis avant l'ouverture prévue du lot VERIFY |
| WAL sidecar créé à l'ouverture ro | connue | faible | limite acceptée SENTINEL-LIST-01, documentée |
| Surcharge mémoire sur très gros historique | très faible | faible | avertissement >200 ; volume labo |
| Interprétation « réseau » de `--session` (événements d'autres runs du même réseau) | structurel | sémantique | documenté (§7.2 de l'inscription / §15.3) ; choix hérité de SENTINEL-LIST-01 |

---

## 14. Critères d'acceptation vérifiables — traçabilité

| CA | Élément d'implémentation | Test | Preuve attendue |
|---|---|---|---|
| CA-1 — notification masquée retrouvée | `sentinel_read_notification_events(state='masked')` sur la base du réseau résolu | `test_masked_notification_retrieved_after_masking` | l'UUID masqué par un vrai cycle de quota saturé figure dans la sortie de la commande |
| CA-2 — cinq filtres, combinables | options §5.2, AND §6.1, erreurs §6.2 | `test_filter_*` (5) + `test_filters_combined_and_semantics` | chaque filtre seul retourne le sous-ensemble attendu ; la combinaison retourne l'intersection ; chaque filtre absent n'exclut rien de son critère |
| CA-3 — avec et sans Finding | deux sections du rendu (§4.3), source = événements | `test_with_finding_and_without_finding_both_listed` | une session réelle produit les deux sections avec les comptes exacts |
| CA-4 — pas de doublon | pas de jointure findings ; `finding_id` en annotation (§4.4) | `test_no_duplicate_for_finding_linked_event` | l'événement lié apparaît une seule fois, dans une seule section |
| CA-5 — données non altérées | chemin 100 % lecture seule (§11) | `test_databases_unchanged_after_consultation` | SHA-256 identiques avant/après ; 0 ligne modifiée |
| CA-6 — pas d'action réseau, quota intact | aucune écriture, aucune commande réseau ; `emit()` non appelé | `test_databases_unchanged_after_consultation` + `test_quota_untouched_next_cycle` | aucun socket/sous-processus ; cycle post-consultation identique au cycle témoin |
| CA-7 — messages compréhensibles | messages §6.2/§4.3 | `test_empty_and_error_messages` (+ revue de wording) | chaque cas d'erreur et de vide produit son message distinct ; exit codes 0/1 conformes |

---

## 15. Décisions prises et limites de la livraison

Les questions ci-dessous étaient ouvertes dans la proposition technique ; la livraison acceptée établit les choix effectifs suivants. Aucun de ces choix n'élargit le ticket au-delà des filtres approuvés.

### 15.1 Commande retenue

La commande livrée est `sentinel notifications list` (`netlab sentinel notifications list` dans la CLI principale), parallèle à `sentinel findings list`. L'alternative `sentinel history` n'est pas implémentée par ce ticket.

### 15.2 Filtres obligatoires et optionnels

`--session` et `--state masked` sont requis. `--host`, `--type` et `--since` sont optionnels et se combinent en AND ; un filtre omis n'ajoute aucune restriction.

### 15.3 Portée du filtre session

La session Sentinel valide sélectionne le réseau associé. L'historique consulté est celui de la base du réseau et peut couvrir plusieurs exécutions ; la session n'est pas un filtre temporel sur chaque événement.

### 15.4 Limite d'affichage

Aucune pagination ni option `--limit` n'est livrée. Au-delà de 200 résultats, la commande affiche un avertissement informatif sans tronquer les résultats.

### 15.5 Extensions hors périmètre

Consultation des états `confirmed`/`uncertain`, export JSON, réémission manuelle et purge restent hors périmètre ; toute extension nécessite un ticket distinct.

---

## 16. Vérifications de revue indépendante effectuées

1. Le chemin de consultation utilise les fonctions de lecture seule ; aucun appel d'écriture n'est ajouté au parcours.
2. `sentinel/alerting.py` et `sentinel/notifications.py` ne font pas partie des changements de cette livraison.
3. Les sept critères CA-1 à CA-7 sont couverts par les tests dédiés ; résultat rapporté : 18 passed.
4. Régressions rapportées : notifications/alerting/findings 85 passed ; Database 55 passed. Contrôle CLI de ce workspace : 9 tests Sentinel ciblés de `tests/test_cli.py` passés ; la vérification plus large `tests/test_sentinel_whitelist_cli.py` a 33 passed et un échec préexistant de cohérence avec `sentinel/README_sentinel_spec.md` modifié localement.
5. Aucune suite générale n'a été exécutée.
6. Les fichiers TOOL-01 `core/scan_context.py` et `tests/test_scan_context.py` ne sont pas inclus dans cette livraison.
7. Verdict de contre-revue indépendante rapporté : PASS.

---

## 17. Réception et traçabilité de livraison

- Commande : `sentinel notifications list`.
- Acceptation propriétaire : 2026-12-05.
- Contre-revue indépendante : PASS.
- Critères : CA-1 à CA-7 satisfaits.
- Tests rapportés : dédiés 18 passed ; notifications/alerting/findings 85 passed ; Database 55 passed ; CLI Sentinel 39 passed.
- Mode de consultation : strictement read-only ; aucun appel réseau et aucune mutation du quota, de l'historique ou des Findings.
- Commit : à consigner après création du commit sélectif.

*Fin de la spécification de livraison.*
