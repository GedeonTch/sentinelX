# SENTINELX — TOOL-01 : Addendum — stabilité du `network_id` et intégrité des baselines

> **Statut : investigation READ-ONLY terminée — aucune décision ni implémentation.**
> **Date :** 2026-11-26
> **Branche :** `a4-arena` — **HEAD :** `163a73ceb9d20bc295b1f7f4a27169c0081ea7a3`
> **Rapport parent :** `agent-exchange/tool-01/TOOL-01-PRIVILEGE-LAUNCH-AUDIT.md` (670 lignes, SHA-256 `0b2247034e55d1920765000b1d3885fb9cc19e853e7240317e6ad9ffc0cb71d8`, **non modifié**).
> **Périmètre :** stabilité de `network_id` lorsque la MAC de la passerelle est absente ou temporairement indisponible ; conséquences sur la persistance, les baselines et les historiques Sentinel.
> **Hors périmètre :** toute modification de code, schéma, CLI, baseline, données système ; tout scan réseau ; toute création/modification de ticket.

## Conventions

| Marqueur | Sens |
|---|---|
| **[F]** | Fait vérifié dans le code, les tests ou par lecture seule. |
| **[H]** | Hypothèse raisonnable non reproduite en conditions réelles. |
| **[?]** | Non déterminable sans expérimentation (réseau/système), non exécutée ici. |
| **Confiance** | Haute / moyenne / faible. |

---

## 1. Résumé exécutif

### 1.1 Réponse courte

**Oui : une MAC de passerelle temporairement indisponible peut produire un `network_id` différent pour le même réseau, et donc une seconde base Sentinel.**

Le mécanisme est direct et déjà **codé et testé** :

- `network_id = SHA-256(f"{target_network}|{gateway_ip}|{gateway_mac}".lower())[:12]` (`sentinel/baseline.py:58-79`) ;
- `gateway_mac` vaut `""` quand le cache ARP n'a pas d'entrée fiable, quand aucun outil ARP n'est disponible, ou quand les entrées sont contradictoires (`sentinel/baseline.py:343-377`) ;
- `""` **n'est pas une valeur neutre** : c'est une valeur d'identité distincte. Les tests l'affirment explicitement : `test_empty_mac_produces_different_id_from_known_mac` (`tests/test_sentinel_baseline.py:362-365`) et `test_empty_mac_does_not_match_known_mac` (`:194-197`).

### 1.2 Conséquence

Une exécution `sentinel start` lancée au moment où le cache ARP ne contient pas la passerelle crée :

- un `network_id` différent ;
- un **nouveau fichier** `~/.netlab/sentinel/<network_id>.db` ;
- une **nouvelle baseline** (invitation à apprendre) ;
- un historique d'événements séparé.

L'ancienne base n'est ni supprimée ni corrompue : elle devient simplement **invisible** pour cette exécution. C'est une **fragmentation d'historique**, pas une perte de données.

### 1.3 Portée

| Composant | Affecté ? | Pourquoi |
|---|---|---|
| **Sentinel Monitor** (`sentinel start/status/stop`) | **Oui** | utilise `network_id` comme clé de persistance |
| **Commandes `sentinel findings …`** | Indirectement | résolution session → réseau par balayage des bases (`sentinel_find_network_for_session`) |
| **Scanner (`netlab scan`)**, rapports, VERIFY | **Non** | utilisent `session_id`, jamais `network_id` |
| **Baseline réseau** | Oui (fragmentation) | une seconde baseline est créée |
| **Whitelist** | Non | fichier global `~/.netlab/baseline_whitelist.yaml`, non indexé par `network_id` |

### 1.4 Verdict anticipé

**Défaut réel confirmé au niveau du code**, de sévérité **moyenne** : intermittent (dépend de l'état du cache ARP au moment exact du démarrage), sans corruption, mais avec fragmentation et ambiguïté opérationnelle. Voir §9.

---

## 2. État Git initial et final

| Élément | Valeur |
|---|---|
| Branche | `a4-arena` (devant `origin/a4-arena` de 5 commits) |
| HEAD | `163a73ceb9d20bc295b1f7f4a27169c0081ea7a3` |
| Index | vide |
| Stash | `stash@{0}` intact |
| Modifications préexistantes | `M docs/IMPLEMENTATION-TRACKING.md`, `M docs/MASTER-REFERENCE.md` — **non touchées** |
| Non suivi préexistant | `agent-exchange/` |
| Rapport TOOL-01 initial | **conservé**, SHA-256 `0b2247034e55d1920765000b1d3885fb9cc19e853e7240317e6ad9ffc0cb71d8` |
| SCAN-01 | **non touché** |
| Modifications de cette mission | **uniquement ce fichier** |
| Commit / push / merge / rebase / reset | **aucun** |

---

## 3. Algorithme actuel de calcul de `network_id`

### 3.1 Type d'identité

`NetworkIdentity` est un dataclass gelé à trois champs (`sentinel/baseline.py:120-146`) :

| Champ | Origine | Normalisation |
|---|---|---|
| `target_network` | argument CLI `--target` (CIDR) | **aucune** (chaîne brute, seul `.lower()` global au hash) |
| `gateway_ip` | `ip route show <cidr>` (puis route par défaut) | aucune |
| `gateway_mac` | cache ARP uniquement | minuscules ; `""` si inconnu |

### 3.2 Détection

```text
detect_network_identity(target_network):            # sentinel/baseline.py:155-175
    gateway_ip = _get_gateway_ip(target_network)     # :192-285
    gateway_mac = ""
    if gateway_ip:
        gateway_mac = _get_arp_mac(gateway_ip)       # :343-377
    return NetworkIdentity(target_network, gateway_ip, gateway_mac)
```

`_get_arp_mac` **ne sonde jamais le réseau** : elle lit `arp -n`, puis `ip -4 neigh` seulement si `arp` est absent/inutilisable. Elle renvoie `""` dans quatre cas :

1. aucun outil ARP utilisable ;
2. aucune entrée pour l'IP ;
3. plusieurs MAC contradictoires ;
4. entrée dans un état inutilisable (`_NEIGH_UNUSABLE_STATES`).

### 3.3 Calcul

```python
# sentinel/baseline.py:58-79
raw = f"{identity.target_network}|{identity.gateway_ip}|{identity.gateway_mac}".lower()
return hashlib.sha256(raw.encode()).hexdigest()[:12]
```

- 12 caractères hexadécimaux = 48 bits.
- **Aucune canonicalisation du CIDR** (`192.168.1.1/24` ≠ `192.168.1.0/24`).
- `""` est une valeur comme une autre : `…|192.168.1.1|` ≠ `…|192.168.1.1|aa:bb:…`.

### 3.4 Chemins Scanner vs Sentinel Monitor

| Chemin | Utilise `network_id` ? | Référence |
|---|---|---|
| `netlab scan` (pipeline DISCOVER → TCP → UDP → CVE → misconfig) | **Non** — `session_id` uniquement | `cli.py:905-1180` |
| `netlab findings list/show/rescan`, rapports | **Non** — `session_id` | `cli.py:1415-1720`, `reports/generator.py` |
| `sentinel start` | **Oui** — clé du fichier de base | `sentinel/sentinel_manager.py:140-300` |
| `sentinel status` / `stop` | **Oui** | `sentinel/sentinel_manager.py:863-877`, `sentinel/lifecycle.py:212-231` |
| `sentinel findings list` | Indirect — session → réseau | `core/database.py:2241-2262` |

**Conclusion [F] :** le problème est **spécifique à Sentinel** ; le scanner d'audit n'est pas concerné.

---

## 4. Cartographie des consommateurs de `network_id`

| Consommateur | Usage | Effet d'un `network_id` instable |
|---|---|---|
| `get_sentinel_db_path(network_id)` (`core/database.py:1222-1240`) | chemin `~/.netlab/sentinel/<id>.db` | nouvelle base |
| `baseline_exists(network_id, identity)` (`sentinel/baseline.py:382-397`) | existence d'une baseline **dans cette base** | fausse absence |
| `get_baseline(network_id, identity)` (`:404-437`) | chargement filtré par triplet exact | baseline vide |
| `sentinel_has_conflicting_baseline(network_id, cidr, gw_ip, gw_mac)` (`core/database.py:1833-1854`) | conflit **dans la base courante uniquement** | **aucun conflit détecté** (autre base) |
| `start()` → `network_lock(network_id)` (`sentinel/lifecycle.py:160-190`) | verrou par réseau | verrou distinct → deux instances possibles sur le même réseau physique |
| `status()` / `_resolve_status_network_id` (`sentinel_manager.py:863-877`) | liste `*.db` | > 1 base → `ValueError: Multiple Sentinel networks…` |
| `stop()` → `resolve_owner` (`lifecycle.py:212-231`) | résolution réseau/session | ambiguïté possible |
| `sentinel_find_network_for_session` (`core/database.py:2241-2262`) | balaye les bases | premier match ; fonctionne mais dépend de l'ordre |
| `list_sentinel_network_ids` (`:1814-1830`) | inventaire des `*.db` | expose les doublons |

**Point clé [F] :** `sentinel_has_conflicting_baseline` **ne peut pas** détecter le conflit entre l'ancienne base (MAC connue) et la nouvelle (MAC vide), car elle interroge uniquement la base du `network_id` courant (`core/database.py:1837-1850`, commentaire inclus dans le code).

---

## 5. Analyse des huit scénarios

| # | Scénario | `gateway_ip` | `gateway_mac` | `network_id` | Verdict |
|---|---|---|---|---|---|
| 1 | Même réseau, même passerelle, MAC connue | `192.168.1.1` | `aa:bb:…` | **ID-A** | stable |
| 2 | Même réseau, cache ARP vide | `192.168.1.1` | `""` | **ID-B ≠ ID-A** | **[F] changement artificiel** |
| 3 | MAC temporairement indisponible (outil absent / entrée inutilisable) | `192.168.1.1` | `""` | **ID-B** | **[F] changement artificiel** |
| 4 | Erreur de résolution ARP (conflit, outil en erreur) | `192.168.1.1` | `""` | **ID-B** | **[F] changement artificiel** |
| 5 | MAC retrouvée après une observation sans MAC | `192.168.1.1` | `aa:bb:…` | **retour ID-A** | deux bases possibles (A et B) |
| 6 | Véritable changement de passerelle | `192.168.1.254` (ou MAC différente) | nouvelle MAC | **ID-C** | **attendu** (décision propriétaire) |
| 7 | Même passerelle, changement de privilèges du processus | inchangé | inchangé **si le cache est stable** | **ID-A** | stable ; **[H]** instable si le cache dépend du mode |
| 8 | Deux exécutions successives, visibilité ARP différente | inchangé | `""` puis MAC (ou inverse) | **ID-B puis ID-A** | **[F] alternance → deux bases** |

### 5.1 Cas aggravant : `gateway_ip` vide

`detect_network_identity` met aussi `gateway_mac=""` **si `gateway_ip` est vide** (`:170-173`). Une indisponibilité temporaire de `ip route` (ou un CIDR sans route au moment du démarrage) produit donc également un ID différent. `start()` affiche un avertissement (`sentinel_manager.py:147-151`) mais **poursuit** avec l'identité partielle.

### 5.2 Ce qui n'est pas un changement d'identité

- Une variation du **nombre d'hôtes découverts** (privilèges) : la découverte n'entre pas dans le hash.
- Une variation des **ports observés** : n'entre pas dans le hash.
- Un **échec ARP sur un hôte** (≠ passerelle) : n'entre pas dans le hash.

---

## 6. Conséquences sur les bases et historiques

### 6.1 Séquence concrète

1. Exécution 1 (MAC connue) → `ID-A`, base `ID-A.db`, baseline A, événements A.
2. Exécution 2 (cache ARP vide) → `ID-B`, **création** de `ID-B.db`.
   - `baseline_exists(ID-B, identity_B)` → faux.
   - `sentinel_has_conflicting_baseline(ID-B, …)` → faux (la base B est vide).
   - Invitation « Démarrer la surveillance… apprendre une baseline » → nouvelle baseline B.
3. `sentinel status` sans `--network` → plusieurs bases → `Multiple Sentinel networks are available; use --network <network_id>` (affiché comme « indisponible »).
4. `sentinel stop` sans `--network` → résolution par base ; l'instance courante est retrouvée si une seule correspondance, sinon ambiguïté.
5. L'historique A reste sur disque, intact, mais n'est plus consulté par défaut.

### 6.2 Distinctions à conserver

| Notion | Ce qui change | Ce qui ne change pas |
|---|---|---|
| **Identité réseau** | `network_id` si un champ du triplet change | la formule |
| **Identité de passerelle** | `gateway_ip` / `gateway_mac` | l'IP de la passerelle si seule la MAC manque |
| **Disponibilité ARP** | `""` transitoire | l'existence réelle de la passerelle |

### 6.3 Nature du problème

- **Pas une perte de données** : aucun `DELETE`, aucune migration, aucun écrasement.
- **Pas une mauvaise attribution** : chaque base reste cohérente avec son propre triplet.
- **Oui, une fragmentation** : deux historiques pour un même réseau physique.
- **Oui, une ambiguïté opérationnelle** : `status`/`stop` sans `--network` peuvent devenir ambigus ; l'utilisateur peut croire avoir « perdu » ses événements.

### 6.4 Interaction avec les privilèges (rappel TOOL-01)

Un scan privilégié peut **peupler le cache ARP** (ARP local), un scan non privilégié non. Le mode d'exécution peut donc **indirectement** influencer la présence de la MAC au moment du calcul — sans que le réseau ait changé. C'est le lien avec l'audit TOOL-01.

---

## 7. Tests existants et lacunes

### 7.1 Tests existants

| Sujet | Test | Référence |
|---|---|---|
| Déterminisme du hash | `test_deterministic_same_identity` | `tests/test_sentinel_baseline.py:351-355` |
| MAC différente → ID différent | `test_different_mac_produces_different_id` | `:357-360` |
| **MAC vide → ID différent** | `test_empty_mac_produces_different_id_from_known_mac` | `:362-365` |
| Format 12 hex | `test_result_is_12_hex_chars` | `:367-370` |
| Persistance après redémarrage | `test_baseline_persists_across_restart_simulation` | `:372-397` |
| `baseline_exists` : MAC vide ≠ MAC connue | `test_empty_mac_does_not_match_known_mac` / `test_known_mac_does_not_match_empty_mac` | `:194-202` |
| `get_baseline` : MAC vide ne récupère pas la baseline connue | `test_empty_mac_identity_not_matched_by_known_mac` | `:240-243` |
| Identité vide valide (route/ARP indisponible) | `test_empty_gateway_values_are_a_valid_identity` | `tests/test_sentinel_baseline_reliability.py:776-785` |
| Passerelle : route absente → identité partielle | `test_unavailable_route_keeps_gateway_unknown` | `tests/test_sentinel_baseline.py:98-104` |

### 7.2 Lacunes identifiées

1. **Aucun test de bout en bout** « deux `start()` successifs, cache ARP vide puis peuplé → deux bases distinctes ». Le comportement est déduit des tests unitaires, pas exercé au niveau manager.
2. **Aucun test** de `sentinel_has_conflicting_baseline` entre deux bases (il est structurellement impossible avec l'implémentation actuelle).
3. **Aucun test** de la conséquence `status` → « Multiple Sentinel networks » après fragmentation.
4. **Aucun test** de la normalisation du CIDR (`192.168.1.1/24` vs `192.168.1.0/24`).
5. **Aucun test** d'un `gateway_ip` vide suivi d'un `gateway_ip` renseigné (deux IDs).

### 7.3 Tests exécutés (locaux, sans réseau)

```bash
PYTHONDONTWRITEBYTECODE=1 venv/bin/python -m pytest -q -p no:cacheprovider \
  tests/test_sentinel_baseline.py \
  -k "ComputeNetworkId or NetworkIdentity or baseline_exists or get_baseline or detect_network"
```

**Résultat : 9 passed, 29 deselected, 9,57 s.** Aucune action réseau ; aucune écriture de cache ; aucun fichier du dépôt modifié.

---

## 8. Solutions possibles et comparatif

> Toutes les options ci-dessous sont des **propositions**. Aucune n'est retenue ici.

### Option 1 — Identité « collante » (sticky) quand la MAC est inconnue

Si `gateway_ip` est connu mais `gateway_mac` vide, rechercher une identité existante pour le même couple `(CIDR, gateway_ip)` dans les bases Sentinel et **réutiliser son `network_id`**. Ne créer une nouvelle identité que si la MAC est **connue et différente**, ou si `gateway_ip` change.

### Option 2 — Distinguer `UNKNOWN` de `CHANGED`

Refuser de créer une nouvelle identité quand l'information est insuffisante :
- MAC inconnue + identité existante → réutiliser + avertir ;
- MAC inconnue + aucune identité → démarrer en mode « identité partielle » explicite, ou différer avec confirmation.

### Option 3 — Identité fondée sur des éléments plus stables (CIDR + gateway IP)

Retirer la MAC du hash. Très stable, mais **fusionne** deux réseaux distincts partageant le même CIDR et la même IP de passerelle (deux labos isolés, deux VM Host-only). Nécessiterait une **migration** des IDs existants → contraire à la décision « pas de migration ».

### Option 4 — Séparer l'identité réseau de la dernière MAC observée

`network_id` = hash(CIDR, gateway_ip) ; la MAC devient une **observation** stockée (`gateway_mac_last_seen`) et un éventuel signal `gateway_mac_changed`. Un vrai changement de passerelle produirait un **nouvel ID** seulement si l'IP change, ou un événement dédié si seule la MAC change. À confronter à la décision propriétaire (un vrai changement de passerelle **peut** conduire à un nouvel ID).

### Option 5 — Différer la création d'identité

Si les informations sont insuffisantes (MAC inconnue et aucune identité existante), **ne pas créer** de base : demander confirmation explicite ou réessayer après peuplement du cache. Le plus sûr, mais dégrade l'expérience de démarrage.

### 8.1 Comparatif

| Critère | Option 1 (sticky) | Option 2 (UNKNOWN/CHANGED) | Option 3 (CIDR+IP) | Option 4 (MAC séparée) | Option 5 (différer) |
|---|---|---|---|---|---|
| **Stabilité** | **élevée** | **élevée** | maximale | élevée | élevée |
| **Risque de collision** (deux réseaux → un ID) | faible (CIDR+IP+MAC connue) | faible | **élevé** | **élevé** si l'IP seule | nul |
| **Compatibilité bases existantes** | **bonne** (réutilise l'ID connu) | bonne | **mauvaise** (migration) | moyenne (changement d'algorithme) | bonne |
| **Compatibilité Scanner** | sans objet | sans objet | sans objet | sans objet | sans objet |
| **Historique** | préservé | préservé | **scindé/fusionné** | à définir | préservé |
| **Migration nécessaire** | non | non | **oui** | probable | non |
| **Risque de rattacher deux réseaux au même ID** | faible | faible | **élevé** | **élevé** | nul |
| **Respect de la décision « vrai changement de passerelle → nouvel ID »** | oui (si MAC connue) | oui | **non** | à préciser | oui |
| **Complexité** | moyenne (lecture des bases) | moyenne | faible | moyenne | faible |

### 8.2 Contraintes transverses

- Toute solution doit rester **read-only** tant que le propriétaire n'a pas approuvé un contrat.
- Toute solution qui **change le hash** pour les bases existantes crée une rupture d'identité : elle exige une migration ou un mécanisme d'alias (contraire à la décision « aucune migration »).
- La solution doit distinguer explicitement **MAC inconnue** de **passerelle changée**.

---

## 9. Verdict

| Question | Verdict | Confiance |
|---|---|---|
| Le même réseau peut-il produire deux `network_id` à cause d'une MAC absente ? | **OUI — défaut réel confirmé dans le code** | **haute** |
| Est-ce une perte/corruption de données ? | **NON** — fragmentation d'historique | haute |
| Est-ce systématique ? | **NON** — dépend de l'état du cache ARP au démarrage | moyenne |
| Le scanner d'audit est-il affecté ? | **NON** | haute |
| Sentinel Monitor est-il affecté ? | **OUI** | haute |
| Une correction est-elle nécessaire ? | **OUI, souhaitable** (sévérité moyenne) | moyenne-haute |

**Classification : défaut réel, intermittent, à impact de fragmentation — pas un risque purement théorique**, car les tests actuels **entérinent** explicitement le comportement (`MAC vide → ID différent`) sans mécanisme de continuité.

---

## 10. Réponses explicites et recommandation motivée

### 10.1 Les cinq questions

1. **Le problème de MAC absente peut-il réellement produire un nouveau `network_id` pour le même réseau ?**
   **Oui.** `gateway_mac=""` est haché comme une valeur distincte ; les tests le confirment (`test_empty_mac_produces_different_id_from_known_mac`). Un `gateway_ip` vide produit le même effet.

2. **Ce risque affecte-t-il uniquement Sentinel Monitor ou également le scanner ?**
   **Sentinel Monitor uniquement** (et les commandes Sentinel qui manipulent `network_id`). Le scanner, les rapports et VERIFY utilisent `session_id` et ne calculent jamais `network_id`.

3. **Existe-t-il un problème concret de fragmentation des historiques ?**
   **Oui.** Une seconde base est créée, une nouvelle baseline est apprise, les événements antérieurs restent dans l'ancienne base, et `sentinel status` sans `--network` devient ambigu. Pas de perte de données, mais une **perte apparente** pour l'utilisateur.

4. **Une correction est-elle nécessaire ?**
   **Oui, souhaitable.** Le comportement actuel est dangereux dès qu'un démarrage survient avec un cache ARP incomplet (redémarrage, réseau Host-only, outil ARP absent). Une correction **sans migration** est possible (Option 1 ou 2).

5. **Faut-il un ticket distinct, une extension d'un ticket existant ou une clarification documentaire ?**
   La fragmentation est un **défaut fonctionnel** de Sentinel, distinct de TOOL-01 (privilèges) et de SCAN-01 (fiabilité des scans). Une **clarification documentaire seule serait insuffisante**. La décision recommandée est un **ticket distinct** (identité réseau / continuité de baseline), ou une **extension explicite** d'un ticket Sentinel existant si le propriétaire préfère regrouper. **Aucun ticket n'est créé ni modifié ici.**

### 10.2 Recommandation motivée

**[R] Recommandation principale : Option 2 (UNKNOWN vs CHANGED) enrichie de l'Option 1 (réutilisation de l'identité connue).**

Pourquoi :
- elle **préserve** les bases existantes (aucune migration) ;
- elle **respecte** la décision propriétaire (un vrai changement de passerelle, observé de façon fiable, peut créer un nouvel ID) ;
- elle **empêche** une MAC transitoirement absente de créer une identité ;
- elle réduit le risque de collision (contrairement à l'Option 3) ;
- elle s'intègre naturellement au futur `ScanContext` de TOOL-01 (mode, provenance, complétude).

Mise en œuvre cible (non contractuelle) :
1. si `gateway_mac` connue → comportement actuel ;
2. si `gateway_mac` inconnue **et** identité existante pour `(CIDR, gateway_ip)` → réutiliser l'ID + avertir « MAC indisponible, identité réutilisée » ;
3. si `gateway_mac` inconnue **et** aucune identité → ne pas créer silencieusement : confirmation explicite ou mode « identité partielle » ;
4. si MAC connue et différente → nouvelle identité (décision propriétaire respectée).

---

## 11. Conséquences éventuelles sur les tickets existants

> Aucun ticket n'est rouvert, créé ou modifié par cette investigation.

| Ticket | Conséquence potentielle |
|---|---|
| **TOOL-01** (privilèges/capacités) | Le `ScanContext` prévu doit inclure la provenance de l'identité (MAC connue/inconnue) ; le lien privilèges → cache ARP → identité doit être documenté. |
| **SCAN-01** (fiabilité des scans) | Non affecté directement : pas de `network_id`. |
| **SENTINEL-MONITOR** (R1–R4) | La fragmentation d'identité peut produire des états `degraded`/`absent` trompeurs et des `status` ambigus. |
| **SENTINEL-LIST-01** (accès aux Findings masqués) | La résolution session → réseau (`sentinel_find_network_for_session`) reste fonctionnelle, mais dépend de l'ordre des bases ; à vérifier si plusieurs bases existent. |
| **D6 / A1** | La continuité de baseline et l'absence d'hôte supposent une identité stable ; une fragmentation peut fausser la reconstruction d'état. |

---

## 12. SHA-256 du rapport

Ce rapport a été écrit en une passe, puis son empreinte SHA-256 a été calculée **sans modification ultérieure**. La valeur exacte est reportée dans le compte rendu de mission.

Vérification :

```bash
sha256sum agent-exchange/tool-01/TOOL-01-NETWORK-ID-STABILITY-ADDENDUM.md
```

---

## Annexe A — Références précises

| Sujet | Référence |
|---|---|
| `compute_network_id` | `sentinel/baseline.py:58-79` |
| `NetworkIdentity` | `sentinel/baseline.py:120-146` |
| `detect_network_identity` | `sentinel/baseline.py:155-175` |
| `_get_gateway_ip` | `sentinel/baseline.py:192-285` |
| `_get_arp_mac` | `sentinel/baseline.py:343-377` |
| `baseline_exists` / `get_baseline` | `sentinel/baseline.py:382-437` |
| `sentinel_has_conflicting_baseline` | `core/database.py:1833-1854` |
| `get_sentinel_db_path` | `core/database.py:1222-1240` |
| `list_sentinel_network_ids` | `core/database.py:1814-1830` |
| `sentinel_find_network_for_session` | `core/database.py:2241-2262` |
| `start()` / `_start_owned()` | `sentinel/sentinel_manager.py:140-300` |
| `status()` / `_resolve_status_network_id` | `sentinel/sentinel_manager.py:863-915` |
| `resolve_owner` | `sentinel/lifecycle.py:212-231` |
| Tests d'identité | `tests/test_sentinel_baseline.py:194-243, 346-397` |
| Identité vide valide | `tests/test_sentinel_baseline_reliability.py:776-785` |

## Annexe B — Commandes exécutées (lecture seule)

```text
git status --short --branch
git rev-parse HEAD
git diff --cached --name-only
git stash list
sha256sum agent-exchange/tool-01/TOOL-01-PRIVILEGE-LAUNCH-AUDIT.md
grep / sed sur sentinel/baseline.py, core/database.py, sentinel/sentinel_manager.py,
         sentinel/lifecycle.py, tests/test_sentinel_baseline.py
PYTHONDONTWRITEBYTECODE=1 venv/bin/python -m pytest -q -p no:cacheprovider \
  tests/test_sentinel_baseline.py -k "ComputeNetworkId or NetworkIdentity or baseline_exists or get_baseline or detect_network"
```

**Aucun scan réseau, aucun changement de privilèges, aucun `setcap`, aucune modification de base, aucun commit.**
