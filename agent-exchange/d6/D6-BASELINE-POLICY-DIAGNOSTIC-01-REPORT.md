# D6-BASELINE-POLICY-DIAGNOSTIC-01 — Rapport de diagnostic

## Métadonnées

| Champ | Valeur |
|-------|--------|
| Référence | D6-BASELINE-POLICY-DIAGNOSTIC-01-REPORT |
| Ticket | D6 (décision DEC-04 : politique des ports `filtered` à l'apprentissage initial de la baseline) |
| Branche de travail | `d6/baseline-policy-diagnostic-01` (créée depuis `origin/a4-arena`, HEAD `b7add939ec5583292e8a87c4f56a82bb651ba794`) |
| Référence upstream | `GedeonTch/sentinelX` `origin/a4-arena` |
| Nature du travail | **Lecture seule** — aucun code, test ou configuration modifié ; DEC-04 non appliquée ; aucune branche fusionnée |
| Verdict | `DIAGNOSTIC COMPLETE` |
| Auteur | Kilo (agent logiciel) |
| Date | 2026-12-24 |

---

## 1. Contexte et objectif

D6 est un ticket indépendant, hors A1, dont le périmètre est approuvé mais dont la politique est ouverte (DEC-04). L'objectif de ce diagnostic est de mesurer l'impact du traitement actuel des ports `filtered` sur l'apprentissage initial de la baseline, afin d'alimenter le choix entre C2 (exclusion par hôte) et C3 (drapeau d'incertitude), ou le statu quo C1/D6-A.

La décision propriétaire stipule que D6 ne bloque pas A1 : A1 garde la politique C1 (statu quo). Le choix C2/C3 est à soumettre (Nova → propriétaire) au moment du ticket D6.

Références documentaires :
- `docs/project-reference/roadmap-v2.2-final/SPEC-A1-consolidee.md` §11 (D6 — politique des ports filtrés)
- `docs/project-reference/roadmap-v2.2-final/PROPOSITION-A1-formalisation-TCP.md` §11 (modèle D6 ≠ production)
- `docs/project-reference/roadmap-v2.2-final/docs-proposees/PLAN-tickets-global.md` (DEC-04, D6 indépendant)

---

## 2. Méthode

Le diagnostic est exclusivement read-only :

1. Lecture du flux d'apprentissage de la baseline (`learn_baseline`, `_run_nmap_tcp`, `parse_sentinel_open_ports`, `_parse_host_tcp_states`).
2. Lecture du schéma et de l'écriture de la baseline (`sentinel_replace_baseline`, colonne `services`).
3. Lecture des définitions d'états (`ObservedPortState`, `HostTcpObservation`, `PortState`).
4. Lecture des options et constats mesurés (SPEC §11.1, §11.2).
5. Exécution de la suite de tests existante liée à la baseline et au scan TCP pour vérifier qu'aucun comportement n'est altéré par ce diagnostic (aucun changement de code n'a été apporté).

Aucune modification n'a été apportée au code, aux tests ni à la configuration. Aucune implémentation de DEC-04 n'a été réalisée. Aucune branche n'a été fusionnée.

---

## 3. État actuel du comportement (statu quo C1 / D6-A)

### 3.1 Flux d'apprentissage

`learn_baseline()` (`sentinel/baseline.py:901`) :

1. **Découverte des hôtes actifs** — ping scan (`_run_nmap_ping`, l.951). Un échec ou un réseau vide retourne `False` sans modifier la baseline (l.954-961).
2. **Observation TCP par hôte** — pour chaque IP active, `_run_nmap_tcp(ip, "normal", SENTINEL_TCP_PORTS)` puis `parse_sentinel_open_ports(...)` (`sentinel/baseline.py:973-975`).
3. **Stockage** — seuls les ports retournés par `parse_sentinel_open_ports` sont persistés (`sentinel/baseline.py:977-982`). Les hôtes dont l'observation TCP est incomplète conservent leur baseline antérieure (`retained_entries`, l.986-993) ou sont différés (`deferred_ips`, l.998-999).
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

Conséquence : un port `filtered` à l'apprentissage est **absent de la baseline**. Il n'est pas distingué d'un port `closed` ou simplement non observé. Aucun drapeau n'est stocké.

### 3.3 Persistance de la baseline

- `baseline.services` est toujours écrit `"{}"` (`core/database.py:1543`, seul écrivain actif). Aucun lecteur logique trouvé (grep, non exhaustif).
- L'entrée d'un hôte stocke uniquement sa liste de `ports` (ouverts) ; il n'existe pas de champ dédié aux ports filtrés/incertains.

### 3.4 Détection des transitions (impact aval)

`sentinel/sentinel_manager.py` — `_compute_port_transitions()` / `_rebuild_transition_state()` : un port présent dans l'observation courante mais absent de la baseline est signalé `new_port` (gravité HIGH par défaut via A1-7). Puisqu'un port `filtered` à l'apprentissage n'est pas dans la baseline, son ouverture ultérieure génère un `new_port` HIGH, alors que le port n'était pas réellement "nouveau" au sens d'un service apparaissant ex nihilo.

---

## 4. Constats mesurés (L1, L2)

Extraits de `SPEC-A1-consolidee.md` §11.1, vérifiés par lecture de la chaîne de production (partie C du harnais A1) :

| Cas | Scénario | Résultat production | Référence |
|-----|----------|---------------------|-----------|
| **L1** | 80 ports `filtered` à l'apprentissage, puis le port 80 passe `open` | `learn_baseline` True ; baseline `{192.0.2.10: [22]}` ; `new_port(80)` | `a1_chain_verify.log` |
| **L2** | Hôte entièrement `filtered` à l'apprentissage, puis 22 et 80 `open` | `learn_baseline` True ; baseline `{192.0.2.10: []}` ; `new_port(22)` et `new_port(80)` | idem |
| Modèle `a1_model_spec.py` (cas b) | — | **Refus** (« aucune observation open ni closed ») | **Divergence** : la production accepte l'hôte entièrement filtré avec une baseline vide |

**Constat clé** (`SPEC §11.1` l.313) : un port `filtered` au moment de l'apprentissage est absent de la baseline (`parse_sentinel_open_ports` ne renvoie que les `open`). S'il s'ouvre plus tard, `new_port` HIGH (A1-7, confirmé L1).

**Constat secondaire** (`SPEC §11.1` l.314-315) : `baseline.services` est toujours `"{}"` (inerte). L'apprentissage est tout-ou-rien : un hôte sans TCP complet fait refuser tout le réseau (`learn_baseline` l.966-1010, mesuré par lecture seulement).

---

## 5. Options DEC-04 : C2 vs C3 (et statu quo C1/D6-A)

Résumé des options tel que documenté dans `SPEC-A1-consolidee.md` §11.2 :

| Option | Description | Conséquence vérifiée | Statut |
|--------|-------------|----------------------|--------|
| **C1 / D6-A** (statu quo) | Seuls les `open` vont en baseline | L1, L2 : `new_port` pour chaque port ouvert ensuite, y compris un port simplement non observé | Comportement actuel, bruyant mais simple ; recommandé pour A1 |
| **C2** (exclusion par hôte) | Hôte entièrement filtré exclu de la baseline et signalé ; son apparition ultérieure est un `new_host` (MEDIUM) et non `new_port` | Réduit le bruit ; change la sévérité (`new_port` HIGH → `new_host` MEDIUM) | À arbitrer (ticket D6 séparé) |
| **C3** (drapeau, D6-B) | Ports incertains stockés avec un drapeau ; le drapeau figure dans la preuve du `new_port` | Contexte visible sur l'incertitude ; `services` inerte aujourd'hui, sans contrat ; migration à concevoir | À arbitrer après contrat |
| **D6-C** (refus si aucun open/closed) | Refuse tout le réseau si implémenté comme l'apprentissage actuel (tout-ou-rien) | Un seul hôte toujours filtré bloquerait la surveillance de tous les hôtes | Coût élevé ; recommandation précédente retirée |

### 5.1 Analyse comparative

**Critère — Bruit (faux positifs `new_port` HIGH) :**
- C1/D6-A : élevé. Tout port `filtered` à l'apprentissage qui s'ouvre ensuite génère `new_port` HIGH (L1, L2).
- C2 : réduit pour les hôtes entièrement filtrés (basés sur l'hôte, pas le port). L'apparition de l'hôte est `new_host` MEDIUM.
- C3 : réduit sur le plan contextuel (le drapeau indique l'incertitude), mais le `new_port` peut subsister selon la règle de détection.

**Critère — Complexité d'implémentation :**
- C1/D6-A : nulle (déjà en place).
- C2 : moyenne. Nécessite de détecter l'hôte "entièrement filtré" (aucun port open/closed), de l'exclure de la baseline, et de le signaler ; l'apparition ultérieure doit être classée `new_host` MEDIUM plutôt que `new_port`.
- C3 : élevée. Nécessite un contrat pour `services` (actuellement `"{}"`, inerte, sans lecteur), une migration, le stockage des ports filtrés/incertains avec drapeau, et l'utilisation du drapeau dans la preuve du `new_port`.

**Critère — Impact sur A1 :**
- Aucun pour les trois options : D6 est hors A1 et A1 garde C1 (SPEC §11.2, décision propriétaire).

**Critère — Réversibilité / risque :**
- C1 : aucun changement.
- C2 : réversible (règlement de sévérité et d'exclusion d'hôte).
- C3 : plus risqué (contrat de données, migration, compatibilité ascendante des lecteurs de `services`).

---

## 6. Preuves de tests (read-only)

La suite de tests existante a été exécutée sans modification de code :

- 22 tests passés : `TestLearnBaseline`, `TestStoreRecoveredHostBaseline`, `TestParseSentinelOpenPortsCompat`, `TestParseHostTcpStates` (`tests/test_sentinel_baseline.py`, `tests/test_sentinel_baseline_reliability.py`, `tests/test_tcp_scan.py`).
- Aucun test ne couvre actuellement le cas d'un hôte entièrement filtré à l'apprentissage avec réapparition de ports ouverts (L1/L2 sont des constats de production, pas des tests unitaires).

Ces tests confirment que le comportement actuel est stable et qu'aucune régression n'est introduite par le diagnostic (aucun changement n'a été appliqué).

---

## 7. Recommandation argumentée pour DEC-04

**Recommandation : C2 (exclusion par hôte), avec C3 comme fallback si le propriétaire souhaite conserver la visibilité des ports filtrés par port.**

### Justification

1. **Découplage de A1** : D6 est un ticket indépendant hors A1. Adopter C2 n'affecte pas A1, qui garde C1. C2 peut donc être tranché et implémenté dans le ticket D6 sans bloquer la chaîne A1.

2. **Réduction directe du bruit mesuré (L1/L2)** : C2 élimine les `new_port` HIGH parasites sur les hôtes entièrement filtrés en les remplaçant par un `new_host` MEDIUM à l'apparition. C'est le gain le plus immédiat et le plus facile à mesurer sur les cas L1 et L2.

3. **Complexité maîtrisée** : C2 ne requiert pas de nouveau contrat de données (`services` reste `"{}"`), ni de migration, ni de changement de schéma. Il agit sur la logique d'exclusion/signalement d'hôte et sur la règle de classification de l'apparition d'hôte (`new_host` MEDIUM vs `new_port` HIGH).

4. **Sécurité préservée** : un hôte entièrement filtré n'est pas oublié ; il est signalé (`new_host` MEDIUM) et sa réapparition reste tracée, mais avec une sévérité adaptée au fait qu'aucun service n'était connu.

5. **C3 en réserve** : si le propriétaire juge qu'il faut conserver, port par port, la preuve que des ports étaient filtrés à l'apprentissage (pour affiner ultérieurement les seuils d'alerte "filtré"), C3 est la direction cohérente. Elle exige toutefois de concevoir d'abord le contrat de `services` (`core/database.py:1543` est inerte aujourd'hui, sans lecteur), puis une migration — travail à planifier après DEC-04.

6. **D6-C écarté** : refusé, conformément à SPEC §11.2 (coût élevé, tout-ou-rien bloquant le réseau sur un seul hôte toujours filtré).

### Conditions de succès pour C2 (à définir dans le ticket D6)

- Détecter, dans `learn_baseline()` (`sentinel/baseline.py:901`), l'hôte dont l'observation TCP est complète mais ne contient aucun port `open` ni `closed` (tous `filtered`/`uncertain`) → l'exclure de la baseline et le signaler.
- À l'observation cyclique suivante (`sentinel/monitor.py` : `_get_host_tcp_observation()` / `HostTcpObservation`), classer l'apparition d'un tel hôte comme `new_host` MEDIUM et non comme une série de `new_port` HIGH.
- Conserver la possibilité de réintégrer l'hôte si un port devient `open` (baseline mise à jour, `new_host` ne se répète pas).

---

## 8. Références précises (fichier / fonction / ligne)

| Élément | Référence |
|---------|-----------|
| `learn_baseline()` | `sentinel/baseline.py:901` |
| Stockage des ports ouverts uniquement | `sentinel/baseline.py:973-982` |
| Rétention baseline antérieure (hôte incomplet) | `sentinel/baseline.py:986-993` |
| Différé (hôte sans baseline antérieure) | `sentinel/baseline.py:998-999` |
| Transaction de remplacement de la baseline | `sentinel/baseline.py:1080-1094` |
| `baseline.services` toujours `"{}"` | `core/database.py:1543` |
| `parse_sentinel_open_ports()` | `detect/tcp_scan.py:1073` |
| Retour `obs.ports` (ouverts uniquement) | `detect/tcp_scan.py:1117-1120` |
| `_parse_host_tcp_states()` — classification OPEN/CLOSED/FILTERED/UNCERTAIN | `detect/tcp_scan.py:150-194` |
| `ObservedPortState` (inclut FILTERED, UNCERTAIN) | `core/scan_context.py:58-64` |
| `_compute_port_transitions()` / détection `new_port` | `sentinel/sentinel_manager.py` |
| Observation cyclique de l'hôte | `sentinel/monitor.py` : `_get_host_tcp_observation()`, `HostTcpObservation` |
| `build_host_observations()` | `sentinel/baseline_evidence.py` |
| Constats L1/L2, options C1/C2/C3/D6-C, décision propriétaire | `docs/project-reference/roadmap-v2.2-final/SPEC-A1-consolidee.md` §11 (l.300-328) |
| Modèle D6 ≠ production (divergence cas b) | `docs/project-reference/roadmap-v2.2-final/PROPOSITION-A1-formalisation-TCP.md` §11 |
| DEC-04 ouverte, D6 indépendant hors A1 | `docs/project-reference/roadmap-v2.2-final/docs-proposees/PLAN-tickets-global.md` |

---

## 9. Conclusion

Le diagnostic est complet. Le comportement actuel (statu quo C1 / D6-A) stocke uniquement les ports `open` dans la baseline ; les ports `filtered` sont absents, non distingués des ports `closed`/non observés, et aucun drapeau n'est conservé. Cela produit des `new_port` HIGH parasites lorsqu'un port filtré à l'apprentissage s'ouvre ultérieurement (cas mesurés L1 et L2).

Entre les deux options ouvertes de DEC-04, **C2 (exclusion par hôte)** est recommandée : elle réduit directement le bruit mesuré (L1/L2), change `new_port` HIGH en `new_host` MEDIUM pour les hôtes entièrement filtrés, n'exige ni nouveau contrat de données ni migration, et ne bloque pas A1. **C3 (drapeau)** reste une alternative valable si le propriétaire souhaite une visibilité port-par-port de l'incertitude, à condition de concevoir d'abord le contrat de `services`.

**Verdict : `DIAGNOSTIC COMPLETE`**. Aucune modification de code n'a été apportée ; ce rapport est livrable en l'état pour alimenter la décision DEC-04 au moment du ticket D6.

---

*Fin du rapport.*
