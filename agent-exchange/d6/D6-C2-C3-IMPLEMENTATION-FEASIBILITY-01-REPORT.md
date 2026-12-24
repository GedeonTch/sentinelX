# D6-C2-C3-IMPLEMENTATION-FEASIBILITY-01 — Rapport d'étude de faisabilité

## Métadonnées

| Champ | Valeur |
|-------|--------|
| Référence | D6-C2-C3-IMPLEMENTATION-FEASIBILITY-01-REPORT |
| Ticket | D6 (décision DEC-04 : politique des ports `filtered` à l'apprentissage initial de la baseline) |
| Type | Étude technique comparative — **READ-ONLY** |
| Branche d'étude | `d6/c2-c3-implementation-study-01` (créée depuis `origin/a4-arena`, HEAD `b7add939ec5583292e8a87c4f56a82bb651ba794`) |
| Référence upstream | `GedeonTch/sentinelX` `origin/a4-arena` |
| Nature du travail | Lecture seule du code, des tests et de la configuration. **Aucune implémentation C2/C3, aucune migration, aucun changement de schéma, aucun changement de contrat produit.** |
| Branches protégées non touchées | `a4-arena`, `main` |
| Auteur | Kilo (agent logiciel) |
| Date | 2026-12-24 |

---

## 1. Contexte et objectif

D6 est un ticket indépendant, hors A1, dont le périmètre est approuvé mais dont la politique est ouverte (DEC-04). Deux options sont à l'étude :

- **C2** — Exclusion par hôte : un hôte entièrement filtré est exclu du baseline, son identité est conservée, et sa réapparition est un `new_host` (MEDIUM) plutôt qu'une suite de `new_port` (HIGH).
- **C3** — Drapeau : les états incertains (`FILTERED`, `CLOSED`, `OPEN|FILTERED`, etc.) sont conservés au niveau des ports dans le baseline, afin de distinguer un port déjà connu (même filtré) d'un port véritablement nouveau.

Ce rapport étudie précisément comment chacune de ces options pourrait être implémentée sur le code réellement présent dans `a4-arena`, sans rien modifier. Il fournit une matrice de comparaison, les fichiers/fonctions concernés, les impacts SQLite, la rétrocompatibilité, les tests nécessaires, les risques, une estimation de complexité, et une recommandation technique argumentée (sans décision au profit de l'une ou l'autre).

Références contractuelles :
- `docs/project-reference/roadmap-v2.2-final/SPEC-A1-consolidee.md` §11 (D6 — constats L1/L2, options C1/C2/C3)
- `docs/project-reference/roadmap-v2.2-final/PROPOSITION-A1-formalisation-TCP.md` §11 (modèle D6-A/B/C)
- `docs/project-reference/roadmap-v2.2-final/docs-proposees/PLAN-tickets-global.md` (DEC-04, D6 indépendant)

---

## 2. Méthode

L'étude est exclusivement read-only :

1. Lecture du flux d'apprentissage : `learn_baseline()`, `_run_nmap_tcp()`, `parse_sentinel_open_ports()`, `_parse_host_tcp_states()`.
2. Lecture des structures de données : `BaselineEntry`, `HostTcpObservation`, `NetworkState`, `NetworkChange`, `ObservedPortState`/`TcpPortState`.
3. Lecture de la persistance : schéma `baseline` (core/database.py), `sentinel_replace_baseline()`, `store_recovered_host_baseline()`.
4. Lecture de la génération des transitions : `_compute_port_transitions()`, `_rebuild_transition_state()`, `deferred_initialization`, `deferred_ips`.
5. Lecture du cycle de monitoring : `check_network()`, `_get_host_tcp_observation()`.
6. Lecture des constats mesurés L1/L2 et des options C2/C3 dans SPEC §11.
7. Exécution de la suite de tests existante liée au baseline, monitoring et transitions TCP pour vérifier l'état actuel (aucun changement de code).

Aucune implémentation n'a été réalisée. Aucun test n'a été ajouté. Aucun fichier de code n'a été modifié.

---

## 3. Comportement actuel vérifié dans le code (statu quo C1 / D6-A)

### 3.1 Flux d'apprentissage du baseline

`learn_baseline()` (`sentinel/baseline.py:901`) :

1. **Découverte des hôtes actifs** — ping scan via `_run_nmap_ping()` (l.951). Échec ou réseau vide → `False`, baseline inchangée (l.954-961).
2. **Observation TCP par hôte** — pour chaque IP active, `_run_nmap_tcp(ip, "normal", SENTINEL_TCP_PORTS)` puis `parse_sentinel_open_ports(...)` (`sentinel/baseline.py:973-975`).
3. **Stockage** — seuls les ports retournés par `parse_sentinel_open_ports` sont persistés (`sentinel/baseline.py:977-982`). Un hôte dont l'observation TCP est incomplète conserve son baseline antérieur (`retained_entries`, l.986-993) ou est différé (`deferred_ips`, l.998-999).
4. **Transaction unique** — `sentinel_replace_baseline(...)` avec `observation_rows=build_host_observations(...)` (`sentinel/baseline.py:1080-1094`).

### 3.2 Traitement des ports `filtered`

`parse_sentinel_open_ports()` (`detect/tcp_scan.py:1073`) :

- Accepte uniquement le XML d'un scan TCP prouvé complet (un hôte, adresse conforme, port count conforme, scaninfo conforme).
- Retourne `obs.ports` (l.1120), où `obs` vient de `_parse_host_tcp_states()` (l.1117).
- `_parse_host_tcp_states()` (`detect/tcp_scan.py:150`) classe chaque port :
  - `open` → `PortState.OPEN` (l.186-187)
  - `closed` → `PortState.CLOSED` (l.188-189)
  - `filtered` → `PortState.FILTERED` (l.190-191)
  - `open|filtered`, `unfiltered`, `unknown`, etc. → `PortState.UNCERTAIN` (l.192-194)
- Mais `parse_sentinel_open_ports()` ne renvoie que `obs.ports` (l.1120), et `HostTcpObservation.ports` ne contient que les ports `OPEN`. Les ports `FILTERED` / `CLOSED` / `UNCERTAIN` sont **absents** du résultat.

**Conséquence** : un port `filtered` à l'apprentissage est **absent du baseline**. Il n'est pas distingué d'un port `closed` ou simplement non observé. Aucun drapeau n'est stocké.

### 3.3 Persistance du baseline

Schéma `baseline` (`core/database.py:264-278`) :

| Colonne | Type | Défaut | Rôle actuel |
|---------|------|--------|-------------|
| `ports` | TEXT | `'[]'` | Liste des ports ouverts (JSON) |
| `services` | TEXT | `'{}'` | Inerte, toujours `"{}"` (l.271, seul écrivain actif) |

`BaselineEntry` (`sentinel/baseline.py:158`) : `asset_id`, `ip`, `mac`, `ports: List[int]`, `last_scan`. Aucun champ pour les ports filtrés/incertains.

`sentinel_replace_baseline()` (`core/database.py:2292`) remplace toutes les lignes du baseline en une transaction.

### 3.4 Détection des transitions (impact aval)

`_compute_port_transitions()` (`sentinel/sentinel_manager.py:539`) :

- **Chemin état-aware (TCP-02)** : utilise `HostTcpObservation.states` (per-port `PortState`). Un port `OPEN` absent de `known_open` émet `new_port` (l.589-600). Un port `FILTERED`/`UNCERTAIN` réinitialise le compteur sans événement de fermeture (l.623-625, R3).
- **Chemin legacy** : utilise la liste binaire `observed.ports` (ouverts uniquement). Tout port présent dans l'observation courante mais absent du baseline émet `new_port` (l.627-641).

`sentinel/sentinel_manager.py:41` importe `PortState as TcpPortState` depuis `detect.tcp_scan`.

### 3.5 Mécanisme `deferred_ips` / `deferred_initialization`

`_rebuild_transition_state()` (`sentinel/sentinel_manager.py:357`) :

- Les hôtes du baseline commencent `ports_initialized=True` avec leurs ports ouverts (l.381-385).
- Les événements `new_host` sans `initial_ports_known` mettent `ports_initialized=False`, `initial_ports=None`, `open_ports=set()`, et ajoutent l'IP à `deferred_initialization` (l.392-404).
- L'événement `BASELINE_INITIALIZATION_EVENT` restaure `deferred_initialization` (l.405-420).
- `host_ports_initialized` retire l'IP de `deferred_initialization` et marque l'hôte initialisé (l.421-426).

`store_recovered_host_baseline()` (`sentinel/baseline.py:786`) persiste le premier baseline complet d'un hôte précédemment différé, atomiquement avec son événement d'initialisation quand fourni.

### 3.6 Cycle de monitoring

`check_network()` (`sentinel/monitor.py:116`) → `_get_host_tcp_observation()` (`sentinel/monitor.py:286`) qui retourne `HostTcpObservation` avec `ports` et `states`. Les transitions `new_port`/`port_not_open` sont calculées par `_compute_port_transitions()` dans le manager, pas dans le monitor.

### 3.7 Constats mesurés (L1, L2)

Extraits de `SPEC-A1-consolidee.md` §11.1 :

| Cas | Scénario | Résultat production | Référence |
|-----|----------|---------------------|-----------|
| **L1** | 80 ports `filtered` à l'apprentissage, puis le port 80 passe `open` | `learn_baseline` True ; baseline `{192.0.2.10: [22]}` ; `new_port(80)` | `a1_chain_verify.log` |
| **L2** | Hôte entièrement `filtered` à l'apprentissage, puis 22 et 80 `open` | `learn_baseline` True ; baseline `{192.0.2.10: []}` ; `new_port(22)` et `new_port(80)` | idem |
| Modèle `a1_model_spec.py` (cas b) | — | **Refus** (« aucune observation open ni closed ») | **Divergence** : la production accepte |

**Constat clé** (`SPEC §11.1` l.313) : un port `filtered` à l'apprentissage est absent du baseline (`parse_sentinel_open_ports` ne renvoie que les `open`). S'il s'ouvre plus tard, `new_port` HIGH (A1-7, confirmé L1).

**Divergence document/code** : le modèle `a1_model_spec.py` refuse un hôte sans observation `open` ni `closed`, mais le code de production l'accepte avec un baseline vide (`[]`) (SPEC §11.1 l.308-310, correction de la proposition).

**Constat secondaire** (`SPEC §11.1` l.314-315) : `baseline.services` est toujours `"{}"` (`core/database.py:271`), inerte, sans lecteur logique trouvé. L'apprentissage est tout-ou-rien : un hôte sans TCP complet fait refuser tout le réseau (`learn_baseline` l.966-1010).

---

## 4. Proposition technique pour l'implémentation C2 (exclusion par hôte)

### 4.1 Principe

Un hôte dont l'observation TCP est **complete** mais ne contient **aucun port OPEN ni CLOSED** (tous les ports sont `FILTERED`/`UNCERTAIN`) est considéré comme « entièrement filtré ». Il est exclu du baseline utilisable, son identité est conservée (déjà connu, pas un nouvel hôte), et sa réapparition ultérieure avec des ports ouverts est traitée comme `new_host` (MEDIUM) plutôt que comme plusieurs `new_port` (HIGH).

### 4.2 Comment identifier un hôte entièrement filtré sans confondre avec un scan incomplet ou échoué

La distinction repose sur la complétude du scan, pas sur l'absence de ports ouverts :

| Résultat du scan | `parse_sentinel_open_ports` | Interprétation | Action C2 |
|------------------|----------------------------|----------------|-----------|
| XML absent / invalide / incomplet | `None` | État inconnu, scan échoué | Hôte différé (déjà existant), pas d'exclusion C2 |
| XML complet, ≥ 1 port OPEN | `[...]` | Hôte exploitable | Baseline stocké normalement |
| XML complet, ports OPEN et CLOSED mélangés | `[ouverts]` | Hôte partiellement fermé | Baseline stocké normalement (C2 ne s'applique pas : ce n'est pas « entièrement filtré ») |
| XML complet, 0 port OPEN, ≥ 1 port CLOSED | `[]` | Hôte avec ports fermés connus | **Pas entièrement filtré** (des CLOSED existent) → pas d'exclusion C2 |
| XML complet, 0 port OPEN, 0 port CLOSED, tous FILTERED/UNCERTAIN | `[]` | Hôte entièrement filtré | **Exclusion C2** (baseline vide, hôte conservé comme différé) |

**Problème technique** : `parse_sentinel_open_ports()` ne renvoie que `obs.ports` (ouverts). Il ne permet pas de distinguer un `[]` dû à « tous filtrés » d'un `[]` dû à « tous fermés » ou « aucun port ». Pour implémenter C2, il faut accéder aux `states` par port.

**Solution** : introduire, dans le flux de `learn_baseline()`, une seconde lecture des états par port, ou modifier `parse_sentinel_open_ports` (ou ajouter une fonction complémentaire) pour exposer si l'observation complète ne contient **aucun port OPEN ni CLOSED**. Le cycle monitor (`_get_host_tcp_observation`, `sentinel/monitor.py:286`) retourne déjà `states` ; le chemin baseline (`parse_sentinel_open_ports`) les jette.

Approche minimale : ajouter à `learn_baseline()` un appel à `_parse_host_tcp_states()` sur le même XML (déjà récupéré par `_run_nmap_tcp`) pour déterminer si tous les ports attribués sont `FILTERED`/`UNCERTAIN` (aucun OPEN, aucun CLOSED). Cela réutilise le code existant sans modifier le contrat de `parse_sentinel_open_ports`.

### 4.3 Comment conserver l'identité de l'hôte

L'hôte entièrement filtré est déjà connu (a répondu au ping et au scan TCP). Il doit être traité comme un hôte **différé** :

- Ajout à `deferred_ips` dans `learn_baseline()` (comme un hôte sans observation complète aujourd'hui, l.998-999).
- Dans `_rebuild_transition_state()` : `ports_initialized=False`, `initial_ports=None`, `open_ports=set()`, ajouté à `deferred_initialization` (l.414-420).
- L'hôte reste dans `known_hosts` (l.416), donc il ne sera pas signalé comme `new_host` à son premier cycle de monitoring s'il répond au ping (le monitor vérifie `ip in baseline or ip in known`, `sentinel/monitor.py:189`).

### 4.4 Intégration à `deferred_ips`, `deferred_initialization` et aux mécanismes existants

Dans `learn_baseline()` (`sentinel/baseline.py:972-1003`) :

- Après l'appel à `parse_sentinel_open_ports()`, si le résultat est `[]` (complete, pas de port ouvert) ET que l'analyse des états montre qu'aucun port n'est CLOSED (tous FILTERED/UNCERTAIN), classer l'hôte dans une nouvelle liste `entirely_filtered_ips` (ou le traiter comme différé avec un marqueur).
- Ces IPs rejoignent `deferred_ips` pour la cohérence avec l'initialisation événementielle (`_baseline_initialization_event`, `sentinel/baseline.py:1046`).
- Dans `_rebuild_transition_state()`, ils sont déjà gérés comme différés via l'événement `BASELINE_INITIALIZATION_EVENT` (l.405-420) : `ports_initialized=False`, `deferred_initialization`.

### 4.5 Réintégration lorsqu'une observation TCP exploitable devient disponible

Lors d'un cycle de monitoring ultérieur où l'hôte entièrement filtré précédent présente au moins un port OPEN :

1. Le monitor produit `_get_host_tcp_observation()` → `HostTcpObservation` avec `ports` (ouverts) et `states`.
2. `_compute_port_transitions()` voit l'hôte dans `known_hosts` mais `ports_initialized=False` (déjà connu, différé).
3. Le changement est classé `host_ports_initialized` (première initialisation) avec `initial_ports_known=True` et la liste des ports ouverts, **et non** une série de `new_port`.
4. `store_recovered_host_baseline()` persiste le baseline (ports ouverts), atomiquement avec l'événement d'initialisation.
5. L'hôte sort de `deferred_initialization` (`ports_initialized=True`, retiré du set, l.421-426).

**Sévérité** : l'apparition de l'hôte est `new_host` MEDIUM (première fois connu avec des ports), pas `new_port` HIGH par port. Les ports ouverts eux-mêmes ne sont pas des `new_port` car l'hôte était déjà connu (juste pas initialisé).

### 4.6 Événements et niveaux de sévérité produits

| Situation | Événement | Sévérité | Justification |
|-----------|-----------|----------|---------------|
| Hôte entièrement filtré au baseline | Aucun événement de port ; hôte dans `deferred_initialization` | — | Pas de port connu, pas d'alerte |
| Réapparition avec ports ouverts | `host_ports_initialized` (puis baseline) | — | Initialisation légitime d'un hôte connu |
| Détection du cycle de monitoring (hôte connu, pas encore initialisé) | Aucun `new_host` (déjà dans `known_hosts`) | — | Préserve l'identité |
| (Optionnel) Signalement de l'hôte entièrement filtré au démarrage | `host_masked` ou similar | INFO/LOW | Hôte connu mais sans baseline exploitable |

### 4.7 Impact sur les hôtes partiellement filtrés

C2 ne s'applique qu'aux hôtes **entièrement** filtrés (aucun OPEN, aucun CLOSED). Les hôtes partiellement filtrés (mix OPEN/FILTERED ou OPEN/CLOSED) conservent le comportement actuel : seuls les ports OPEN vont au baseline, les ports FILTERED restent absents. Un port FILTERED qui s'ouvre chez un hôte partiellement filtré génère toujours `new_port` HIGH (C2 ne le couvre pas). C'est une limitation assumée de C2 : il traite le cas L2 (filtrage total), pas le cas L1 partiel sur un hôte par ailleurs exploitable.

---

## 5. Proposition technique pour l'implémentation C3 (drapeau / conservation des états par port)

### 5.1 Principe

Conserver, pour chaque port du baseline, son état observé (`OPEN`, `FILTERED`, `CLOSED`, `OPEN|FILTERED`, `UNFILTERED`, `UNCERTAIN`), afin de distinguer :
- un port **déjà connu** (même filtré) qui s'ouvre → pas de `new_port` HIGH, ou un `new_port` avec sévérité réduite / preuve d'incertitude ;
- un port **véritablement nouveau** (jamais observé) → `new_port` HIGH (comportement actuel).

### 5.2 États Nmap à conserver

États effectivement rencontrés et gérés par `_parse_host_tcp_states()` (`detect/tcp_scan.py:186-194`) :

| État Nmap raw | `PortState` | À conserver ? |
|---------------|-------------|---------------|
| `open` | `OPEN` | Oui (déjà stocké) |
| `closed` | `CLOSED` | **Oui (nouveau)** — permet de distinguer un port fermé connu d'un port inconnu |
| `filtered` | `FILTERED` | **Oui (nouveau)** — cœur de C3 |
| `open|filtered` | `OPEN_OR_FILTERED` | **Oui (nouveau)** — incertain |
| `unfiltered` | `UNCERTAIN` (via else, l.192-194) | **Oui (nouveau)** |
| `unknown` | `UNCERTAIN` | **Oui (nouveau)** |
| absent (extraports) | dépend de l'agrégation | À définir (état du groupe extraports) |

**Distinction observé vs inconnu** : un port absent du résultat XML parce que nmap ne l'a pas scanné (hors `expected_ports`) est différent d'un port scanné et marqué `filtered`. La validation de complétude de `parse_sentinel_open_ports` (tous les ports de `expected_ports` attribués exactement une fois) garantit que, pour un scan complet, chaque port du périmètre a un état explicite. Un port non observé (hors périmètre) n'est pas dans `expected`, donc pas dans `states`. C3 conserve uniquement les états des ports du périmètre scanné.

### 5.3 Comment stocker ces informations dans le baseline

`BaselineEntry` (`sentinel/baseline.py:158`) stocke `ports: List[int]` uniquement. Plusieurs options de stockage :

**Option A — `baseline.services` (colonne existante, actuellement `"{}"`, inerte)** :
- Sérialiser un objet `{port: état}` dans `services`, par exemple `{"22": "open", "80": "filtered", "443": "filtered"}`.
- Avantage : pas de modification de schéma, colonne déjà présente.
- Inconvénient : `services` est documenté comme inerte (SPEC §11.1 l.314), sans contrat, sans lecteur. Il faudrait concevoir le contrat (clés, valeurs, sérialisation) et migrer les lecteurs éventuels. Risque de collision avec une future utilisation légitime de `services`.

**Option B — Nouvelle colonne additive (ex. `port_states` TEXT)** :
- Ajouter une colonne `port_states TEXT NOT NULL DEFAULT '{}'` à la table `baseline`.
- Nécessite une migration SQLite (`ALTER TABLE baseline ADD COLUMN ...`).
- Avantage : séparation claire des préoccupations, pas de collision avec `services`.
- Inconvénient : migration de schéma, gestion des anciennes bases sans la colonne.

**Option C — Colonne `observation_json` additive** :
- La branche TOOL-01 lot 4 a introduit `observation_json` (ratifié B ACCEPTÉ AVEC RÉSERVE, IMPLEMENTATION-TRACKING §TOOL-01). Cette colonne pourrait porter les états par port.
- Avantage : mécanisme déjà prévu pour l'évidence d'observation.
- Inconvénient : lié à une branche en cours d'intégration, peut ajouter des dépendances.

**Recommandation technique d'étude** : Option A (`services`) est la plus simple à implémenter sans migration, mais exige de définir et documenter un contrat (actuellement absent). Option B est plus propre schema-wise mais nécessite une migration. Le choix dépend de la volonté du propriétaire de toucher au schéma.

### 5.4 Comparaison des états entre deux scans

Pour chaque port du périmètre `SENTINEL_TCP_PORTS` :

| État baseline | État courant | Interprétation C3 | Action |
|---------------|--------------|-------------------|--------|
| `OPEN` | `OPEN` | Aucun changement | Rien |
| `FILTERED` | `OPEN` | Port connu, état changé | `new_port` possible mais avec preuve que le port était déjà connu (filtré) → sévérité réduite (MEDIUM) ou événement `port_state_changed` |
| `CLOSED` | `OPEN` | Port connu, état changé | Même traitement que FILTERED→OPEN |
| `OPEN` | `CLOSED`/`FILTERED` | Port fermé/filtré | pas de `new_port` |
| absent (jamais observé) | `OPEN` | Véritable nouveau port | `new_port` HIGH (comportement actuel) |
| absent (ancien baseline sans états) | `OPEN` | Impossible de distinguer | Comportement actuel (`new_port` HIGH) — voir §5.7 |

La comparaison se fait dans `_compute_port_transitions()` (`sentinel/sentinel_manager.py:539`), en utilisant `observed.states` (déjà disponible via le chemin état-aware, l.581-625) et les états stockés dans le baseline.

### 5.5 Adaptation de la génération de `new_port` et du calcul de sévérité

Dans `_compute_port_transitions()` (chemin état-aware, l.581-625) :

- Actuellement : un port `OPEN` absent de `known_open` émet `new_port` (l.591-600), quelle que soit son histoire.
- Avec C3 : consulter l'état stocké du port dans le baseline.
  - Si le port était `FILTERED`/`CLOSED`/`UNCERTAIN` → ce n'est pas un port « nouveau ». Émettre un événement de changement d'état (ex. `port_state_changed`) avec sévérité MEDIUM, ou un `new_port` avec une preuve d'incertitude et sévérité réduite.
  - Si le port n'était pas dans le baseline du tout → `new_port` HIGH (comportement actuel, port véritablement nouveau).

Le champ `NetworkChange.evidence` et `closure_confirmed` (déjà présents, monitor.py:68-92) peuvent porter la preuve d'incertitude. Aucun nouveau champ n'est strictement nécessaire, mais un flag `was_previously_observed` pourrait être ajouté pour clarté.

### 5.6 Gestion des anciens baselines sans données d'incertitude

Les baselines existants (avant C3) n'ont que `ports` (ouverts) et `services="{}"`. Aucun état par port n'est stocké.

**Stratégie** :
- Au démarrage, `_rebuild_transition_state()` lit le baseline. Si `services` est `"{}"` (ou la nouvelle colonne est absente/vide), les états par port sont considérés comme **inconnus**.
- Pour un port absent du baseline qui s'ouvre : impossible de savoir s'il était filtré avant. Conserver le comportement actuel (`new_port` HIGH) pour ne pas masquer une véritable ouverture.
- Pour un port présent dans le baseline (ouvert) qui disparaît : comportement actuel.
- Les nouveaux baselines (après C3) contiennent les états ; la comparaison C3 ne s'applique qu'à ces baselines.

Cela signifie que C3 a un **effet progressif** : seuls les hôtes ré-appris après l'implémentation bénéficient de la distinction. Les anciens baselines conservent le comportement actuel jusqu'à leur prochain relearn complet.

### 5.7 Impact sur SQLite, migrations, taille et rétrocompatibilité

| Aspect | Impact |
|--------|--------|
| Schéma SQLite | Option A : aucun (réutilise `services`). Option B/C : `ALTER TABLE ADD COLUMN` (migration additive). |
| Données existantes | `services` est `"{}"` pour toutes les lignes existantes (inerte). Aucune donnée à migrer, mais aucune donnée d'état non plus. |
| Taille de stockage | Augmentation proportionnelle au nombre de ports × hôtes (jusqu'à 1030 ports par hôte, SPEC §D5-A). JSON clairsemé (seulement les ports du périmètre scanné). |
| Rétrocompatibilité | Les anciens lecteurs de `services` (s'il en existe) verraient un nouvel objet JSON. Aucun lecteur logique trouvé aujourd'hui (SPEC §11.1 l.314), donc risque faible mais non nul. Les baselines anciens sont traités comme « sans état » (comportement actuel préservé). |
| Migration | Si Option B/C : script `ALTER TABLE`, gestion de la colonne manquante en lecture (`COALESCE` / valeur par défaut `'{}'`), pas de suppression de colonne. |

---

## 6. Matrice de comparaison obligatoire

| Situation | Comportement actuel (C1/D6-A) | C2 — Exclusion par hôte | C3 — Drapeau par port |
|-----------|------------------------------|-------------------------|-----------------------|
| **Hôte entièrement filtré au baseline** | Accepté, baseline `[]`, hôte différé ou conservé avec baseline vide | Hôte exclu du baseline utilisable, conservé dans `deferred_initialization`, identité préservée | Baseline stocke `[]` pour les ports + états `FILTERED` pour chaque port du périmètre |
| **Hôte partiellement filtré** | Ports OPEN stockés, ports FILTERED absents ; un FILTERED qui s'ouvre → `new_port` HIGH | Inchangé (C2 ne couvre que l'hôte entièrement filtré) | États FILTERED stockés ; un FILTERED qui s'ouvre → événement de changement d'état (sévérité réduite) |
| **Port FILTERED qui devient OPEN** | `new_port` HIGH (port absent du baseline) | Si hôte entièrement filtré : réintégration via `host_ports_initialized` (pas de `new_port` par port). Sinon : inchangé (`new_port` HIGH) | Pas de `new_port` HIGH si l'état FILTERED était stocké → événement `port_state_changed` MEDIUM ou `new_port` avec preuve d'incertitude |
| **Port CLOSED qui devient OPEN** | `new_port` HIGH (port absent du baseline) | Inchangé | Même traitement que FILTERED→OPEN (port connu, changement d'état) |
| **Véritable nouvel hôte** | `new_host` (déjà existant via monitor) | Inchangé | Inchangé |
| **Véritable nouveau port sur hôte connu** | `new_port` HIGH | Inchangé | `new_port` HIGH (port absent du baseline et sans état antérieur) |
| **Scan incomplet ou interrompu** | `parse_sentinel_open_ports` → `None` ; hôte différé ou baseline antérieur conservé | Inchangé (C2 ne s'applique qu'aux scans complets) | Inchangé (pas d'état à stocker sans scan complet) |
| **Ancien baseline sans données d'incertitude** | Comportement actuel (`new_port` HIGH pour tout port ouvert absent) | L'hôte est déjà dans le baseline avec ses ports ; C2 ne s'applique pas rétroactivement | États inconnus (`services="{}"`) → comportement actuel préservé jusqu'au prochain relearn complet |

**Effets secondaires C2** :
- Un hôte entièrement filtré qui réapparaît avec des ports ouverts ne génère plus de `new_port` HIGH par port, mais un `host_ports_initialized` / `new_host` MEDIUM. Réduction du bruit pour L2.
- Les hôtes partiellement filtrés (L1 partiel) ne bénéficient pas de la réduction de bruit.
- Nécessite d'accéder aux `states` par port dans `learn_baseline()` (actuellement écartés par `parse_sentinel_open_ports`).

**Effets secondaires C3** :
- Augmentation de la taille du baseline (états par port).
- Nécessite un contrat pour `services` ou une migration de schéma.
- Effet progressif : seuls les baselines ré-appris après C3 bénéficient de la distinction.
- Complexité accrue dans `_compute_port_transitions()` (comparaison d'états, pas seulement présence/absence).

---

## 7. Fichiers et fonctions à modifier pour chaque option

### 7.1 Pour C2 (exclusion par hôte)

| Fichier | Fonction/élément | Modification |
|---------|------------------|--------------|
| `sentinel/baseline.py` | `learn_baseline()` (l.901) | Détecter l'hôte entièrement filtré (scan complet, 0 OPEN, 0 CLOSED) et le classer dans `deferred_ips` avec un marqueur ; ne pas le stocker comme baseline utilisable |
| `sentinel/baseline.py` | `store_recovered_host_baseline()` (l.786) | Réutilisé tel quel pour la réintégration (hôte différé qui obtient des ports ouverts) |
| `sentinel/sentinel_manager.py` | `_rebuild_transition_state()` (l.357) | Déjà gère les hôtes différés via `BASELINE_INITIALIZATION_EVENT` ; aucune modification structurelle nécessaire si C2 réutilise ce mécanisme |
| `sentinel/sentinel_manager.py` | `_compute_port_transitions()` (l.539) | Aucune modification nécessaire si la réintégration passe par `host_ports_initialized` (déjà géré) |
| `sentinel/monitor.py` | `check_network()` / `_get_host_tcp_observation()` (l.286) | Aucune modification (déjà retourne `states`) |
| `detect/tcp_scan.py` | `parse_sentinel_open_ports()` (l.1073) | Optionnel : exposer si le scan complet ne contient aucun OPEN ni CLOSED (ou ajouter une fonction complémentaire) |
| `core/database.py` | Schéma `baseline` | Aucun changement |
| `core/database.py` | `sentinel_replace_baseline()` | Aucun changement |

**Fichiers touchés (C2)** : principalement `sentinel/baseline.py` ; optionnel `detect/tcp_scan.py`.

### 7.2 Pour C3 (drapeau par port)

| Fichier | Fonction/élément | Modification |
|---------|------------------|--------------|
| `sentinel/baseline.py` | `BaselineEntry` (l.158) | Ajouter un champ pour les états par port (ex. `port_states: Dict[int, str]` ou réutiliser `services`) |
| `sentinel/baseline.py` | `learn_baseline()` (l.901) | Passer les états par port (via `states` de `_parse_host_tcp_states`) au stockage |
| `sentinel/baseline.py` | `store_recovered_host_baseline()` (l.786) | Accepter et stocker les états par port |
| `core/database.py` | Schéma `baseline` (l.264) | Option A : aucun (réutiliser `services`). Option B/C : ajouter une colonne `port_states` |
| `core/database.py` | `sentinel_replace_baseline()` (l.2292) | Stocker/lire les états par port |
| `core/database.py` | `sentinel_get_baseline_entries()` (l.1233) | Décoder les états par port |
| `sentinel/sentinel_manager.py` | `_rebuild_transition_state()` (l.357) | Restaurer les états par port dans `NetworkState` |
| `sentinel/sentinel_manager.py` | `NetworkState` (l.337) | Ajouter un champ pour les états par port par hôte |
| `sentinel/sentinel_manager.py` | `_compute_port_transitions()` (l.539) | Comparer les états ; ne pas émettre `new_port` HIGH pour un port connu (FILTERED/CLOSED) qui s'ouvre |
| `detect/tcp_scan.py` | `parse_sentinel_open_ports()` (l.1073) | Optionnel : exposer `states` (ou ajouter une fonction retournant états + ports) |
| `sentinel/monitor.py` | `_get_host_tcp_observation()` (l.286) | Déjà retourne `states` ; réutilisable |
| `core/scan_context.py` | `ObservedPortState` (l.58) | Déjà définit tous les états nécessaires |

**Fichiers touchés (C3)** : `sentinel/baseline.py`, `core/database.py`, `sentinel/sentinel_manager.py`, optionnel `detect/tcp_scan.py`. Plus large que C2.

---

## 8. Modifications SQLite et migrations

### 8.1 Option A (réutilisation de `services`)

- **Aucune modification de schéma** : la colonne `services TEXT NOT NULL DEFAULT '{}'` existe déjà (`core/database.py:271`).
- **Sérialisation** : stocker un objet JSON `{ "22": "open", "80": "filtered", ... }` dans `services`.
- **Migration des données** : aucune (les lignes existantes ont `services="{}"`, interprétées comme « sans état »).
- **Lecteurs** : aucun lecteur logique de `services` trouvé (SPEC §11.1 l.314), donc faible risque de casse, mais contrat à définir et documenter.

### 8.2 Option B (nouvelle colonne `port_states`)

- **Migration** : `ALTER TABLE baseline ADD COLUMN port_states TEXT NOT NULL DEFAULT '{}'`.
- **SQLite** : `ALTER TABLE ADD COLUMN` est supporté et additif. Aucune ligne à réécrire.
- **Lecture** : `sentinel_get_baseline_entries()` doit décoder la nouvelle colonne (valeur par défaut `'{}'` si absente sur d'anciennes bases — gérée par `COALESCE` ou valeur par défaut de la colonne).
- **Rétrocompatibilité** : les anciennes bases sans la colonne doivent être détectées ; lecture avec fallback `'{}'`.

### 8.3 Option C (colonne `observation_json`)

- Déjà introduite par TOOL-01 lot 4 (ratifié B ACCEPTÉ AVEC RÉSERVE). Réutiliser cette colonne pour les états par port évite une nouvelle migration si la branche est intégrée.
- Dépend de l'intégration de TOOL-01 dans `a4-arena` (en cours, PR #6 non fusionnée au moment de cette étude).

**Recommandation d'étude** : Option A est la plus simple (pas de schéma) mais exige un contrat sur `services`. Option B est la plus propre mais nécessite une migration. Le choix appartient au propriétaire.

---

## 9. Stratégies de rétrocompatibilité

| Préoccupation | Stratégie C2 | Stratégie C3 |
|---------------|--------------|--------------|
| Anciens baselines (avant D6) | Inchangés : les hôtes déjà dans le baseline conservent leurs ports ; C2 ne s'applique qu'aux nouveaux apprentissages d'hôtes entièrement filtrés | États inconnus (`services="{}"`) → comportement actuel préserved (`new_port` HIGH pour tout port ouvert absent) jusqu'au prochain relearn complet |
| Anciens tests | Aucun test ne couvre L1/L2 aujourd'hui ; les tests existants (22 passés) ne régressent pas car `parse_sentinel_open_ports` conserve son contrat | Les tests existants ne régressent pas si `services` reste `"{}"` par défaut et que la lecture des états est optionnelle |
| Contrat `parse_sentinel_open_ports` | Non modifié (encore retourné `None`/`[]`/`[...]`) | Non modifié si les états sont passés par un autre canal |
| `baseline.services` | Inchangé | Changé si Option A (contrat à définir) — risque pour tout lecteur futur |
| Cycle de monitoring | Inchangé (déjà retourne `states`) | Inchangé |
| Déclenchement `new_host` / `new_port` | C2 change la sévérité pour les hôtes entièrement filtrés (HIGH → MEDIUM) | C3 change la sévérité pour les ports connus filtrés qui s'ouvrent (HIGH → MEDIUM ou changement d'état) |

**Principe commun** : aucune des deux options ne casse les anciens baselines. C2 et C3 sont progressifs : ils s'appliquent aux nouveaux baselines ou aux baselines ré-appris. Les anciens conservent le comportement actuel.

---

## 10. Tests unitaires et de régression nécessaires, avec résultats attendus

Aucun nouveau test ne doit être ajouté au dépôt (restriction de la mission). Voici les tests qui seraient nécessaires pour valider chaque option :

### 10.1 Tests C2

| Test | Résultat attendu |
|------|-----------------|
| `test_learn_baseline_entirely_filtered_host_deferred` | Hôte avec scan complet, tous ports FILTERED → `learn_baseline` True ; baseline `{ip: []}` ; IP dans `deferred_ips` |
| `test_learn_baseline_partially_filtered_not_c2` | Hôte avec OPEN + FILTERED → pas d'exclusion C2 ; baseline stocke les OPEN |
| `test_learn_baseline_incomplete_not_c2` | Scan incomplet (`None`) → hôte différé (mécanisme existant), pas d'exclusion C2 |
| `test_reintegrated_filtered_host_not_new_port` | Hôte différé entièrement filtré qui réapparaît avec ports ouverts → `host_ports_initialized`, pas de `new_port` HIGH par port |
| `test_rebuild_transition_state_restores_deferred` | `_rebuild_transition_state` restaure `ports_initialized=False` et `deferred_initialization` pour l'hôte filtré |

### 10.2 Tests C3

| Test | Résultat attendu |
|------|-----------------|
| `test_baseline_stores_port_states` | Baseline stocke `services` (ou nouvelle colonne) avec `{"80": "filtered", "22": "open"}` |
| `test_baseline_reads_port_states` | `sentinel_get_baseline_entries` décode les états par port |
| `test_transition_filtered_to_open_not_new_port_high` | Port FILTERED au baseline, OPEN plus tard → pas de `new_port` HIGH (événement de changement d'état MEDIUM) |
| `test_transition_new_port_still_high` | Port jamais observé, OPEN → `new_port` HIGH (comportement préservé) |
| `test_old_baseline_without_states_falls_back` | Ancien baseline (`services="{}"`) → port ouvert absent traité comme `new_port` HIGH (pas de régression) |
| `test_closed_and_filtered_states_preserved` | États CLOSED et FILTERED distincts, ni l'un ni l'autre ne produit de `new_port` à l'ouverture |

### 10.3 Tests de régression communs

- Suite existante : `tests/test_sentinel_baseline.py`, `tests/test_sentinel_baseline_reliability.py`, `tests/test_tcp_scan.py` (22 tests passés précédemment).
- Vérifier que `parse_sentinel_open_ports` conserve son contrat (`None`/`[]`/`[...]`).
- Vérifier que `_compute_port_transitions` chemin legacy et état-aware fonctionnent encore.

---

## 11. Risques techniques et régressions possibles

### 11.1 Risques C2

| Risque | Gravité | Mitigation |
|--------|---------|------------|
| Confondre « hôte entièrement filtré » avec « scan incomplet » | Haute | Se baser sur la complétude du scan (`parse_sentinel_open_ports` retourne `[]` pas `None`) et sur l'absence de CLOSED |
| Réduire la détection d'une véritable ouverture sur un hôte partiellement filtré | Moyenne | C2 ne s'applique qu'aux hôtes entièrement filtrés ; L1 partiel inchangé |
| Complexité d'accès aux `states` dans `learn_baseline()` | Moyenne | Réutiliser `_parse_host_tcp_states` sur le XML déjà récupéré ; ne pas modifier le contrat de `parse_sentinel_open_ports` |
| Perte de visibilité sur les hôtes filtrés | Basse | Conserver l'hôte dans `known_hosts`/`deferred_initialization` ; signalement optionnel (INFO) |

### 11.2 Risques C3

| Risque | Gravité | Mitigation |
|--------|---------|------------|
| Casser `baseline.services` pour un usage futur non Documenté | Moyenne | Définir et documenter le contrat ; ou utiliser une colonne dédiée (Option B) |
| Migration de schéma oubliée sur certaines bases | Moyenne | Lecture avec fallback `'{}'` ; migration additive uniquement |
| Augmentation de la taille du baseline (1030 ports × hôtes) | Basse | JSON clairsemé, seulement les ports du périmètre scanné |
| Effet progressif incompris (anciens baselines sans états) | Basse | Documenter que seuls les baselines ré-appris bénéficient de C3 |
| Complexité accrue dans `_compute_port_transitions` | Moyenne | Tests unitaires ciblés sur la comparaison d'états |

### 11.3 Risques communs

- Divergence document/code déjà constatée : le modèle refuse l'hôte sans open/closed, la production l'accepte (SPEC §11.1 l.308-310). C2 et C3 doivent s'aligner sur le comportement de production, pas sur le modèle.
- `baseline.services` est toujours `"{}"` sans lecteur (SPEC §11.1 l.314). Toute utilisation de `services` pour C3 nécessite de créer un contrat ex nihilo.

---

## 12. Estimation comparative de complexité et d'étendue

| Critère | C2 — Exclusion par hôte | C3 — Drapeau par port |
|---------|-------------------------|-----------------------|
| Fichiers modifiés | 1-2 (`sentinel/baseline.py`, optionnel `detect/tcp_scan.py`) | 4-6 (`baseline.py`, `database.py`, `sentinel_manager.py`, optionnel `tcp_scan.py`, `monitor.py`) |
| Modification de schéma SQLite | Non | Oui (si Option B/C) ou contrat nouveau (si Option A) |
| Migration de données | Non | Non (additif) ou oui (si nouvelle colonne) |
| Nouveau contrat de données | Non | Oui (si Option A sur `services`) |
| Complexité logique | Faible à moyenne (détection hôte entièrement filtré) | Moyenne à élevée (comparaison d'états, sévérité adaptative) |
| Rétrocompatibilité | Très bonne | Bonne (avec fallback) |
| Couverture du problème | Cas L2 (filtrage total) uniquement | Cas L1 et L2 (filtrage partiel et total) |
| Risque de régression | Faible | Faible à moyenne |

---

## 13. Recommandation technique argumentée (sans décision au profit du propriétaire)

Ce rapport ne tranche pas entre C2 et C3 ; le choix appartient exclusivement au propriétaire de SentinelX. Il apporte les éléments suivants pour éclairer la décision DEC-04.

### 13.1 Quand privilégier C2

- Si la priorité est de réduire immédiatement le bruit sur les **hôtes entièrement filtrés** (scénario L2) : C2 remplace une série de `new_port` HIGH par un `host_ports_initialized` / `new_host` MEDIUM.
- Si l'on souhaite éviter toute modification de schéma SQLite et tout nouveau contrat de données : C2 peut être implémenté principalement dans `sentinel/baseline.py` sans toucher à `core/database.py`.
- Si l'on accepte que C2 ne couvre pas le filtrage partiel (L1) : un port FILTERED sur un hôte par ailleurs exploitable génère toujours `new_port` HIGH.

### 13.2 Quand privilégier C3

- Si la priorité est de couvrir **à la fois L1 et L2** (filtrage partiel et total) : C3 distingue un port connu (FILTERED/CLOSED) d'un port véritablement nouveau.
- Si l'on souhaite conserver une preuve port-par-port de l'incertitude pour des alertes « filtré » futures : C3 stocke les états exploitables ultérieurement.
- Si l'on accepte une migration de schéma (ou l'utilisation de `services` avec un nouveau contrat) et une complexité accrue dans `_compute_port_transitions`.

### 13.3 Éléments objectifs pour la décision

1. **D6 est indépendant hors A1** : ni C2 ni C3 ne bloque A1 (qui garde C1/statu quo). La décision peut être prise dans le ticket D6 sans pression de l'Étape A1.
2. **Divergence modèle/production** : le modèle `a1_model_spec.py` refuse l'hôte sans open/closed, mais la production l'accepte avec baseline vide. C2 et C3 doivent consolider le comportement de production.
3. **`baseline.services` inerte** : actuellement `"{}"`, sans lecteur. L'utiliser pour C3 (Option A) évite une migration mais exige un contrat neuf.
4. **Effet progressif** : C3 ne profite qu'aux baselines ré-appris après implémentation ; C2 profite aux nouveaux hôtes entièrement filtrés détectés à l'apprentissage.
5. **Complexité** : C2 est plus simple et moins risqué ; C3 est plus complet mais plus étendu.

**Synthèse** : si le propriétaire souhaite une solution rapide et à faible risque pour le cas L2 (filtrage total), C2 est préférable. Si le propriétaire souhaite une solution complète couvrant L1 et L2 avec une preuve d'incertitude port-par-port, C3 est préférable, au prix d'une plus grande complexité et d'un éventuel contrat sur `services` ou d'une migration de schéma.

---

## 14. Conclusion et limites

**Verdict de l'étude** : faisable pour les deux options, sans blocage technique identifié. Aucune implémentation n'a été réalisée (mission read-only).

**Limites de l'étude** :
- Basée sur la lecture statique du code à `origin/a4-arena` (`b7add939`). Aucun scan réseau réel n'a été exécuté.
- Les tests existants (22 passés) confirment la stabilité du comportement actuel mais ne couvrent pas L1/L2.
- La divergence entre le modèle `a1_model_spec.py` et la production est documentée (SPEC §11.1) mais non résolue par cette étude.
- L'impact exact sur les performances (taille du baseline avec 1030 ports) n'a pas été mesuré.

**Livrable** : ce rapport, à `agent-exchange/d6/D6-C2-C3-IMPLEMENTATION-FEASIBILITY-01-REPORT.md`, sur la branche `d6/c2-c3-implementation-study-01`.

---

*Fin du rapport.*
