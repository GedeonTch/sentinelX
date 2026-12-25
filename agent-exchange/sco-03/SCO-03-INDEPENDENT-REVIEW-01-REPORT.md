# SCO-03-INDEPENDENT-REVIEW-01 — Rapport de contre-revue technique

**Verdict : PASS WITH RESERVATIONS**

## 0. Synthèse et recommandation

| Champ | Valeur |
|-------|--------|
| ID | SCO-03-INDEPENDENT-REVIEW-01 |
| Dépôt | `GedeonTch/sentinelX` |
| Branche examinée (implémentation) | `sco-03/ports-kb-coverage-cleanup-01` |
| HEAD de référence | `3f4977b2aeb8ee1447f5d84cc6decd3ce019d7e8` |
| Base | `b7add939ec5583292e8a87c4f56a82bb651ba794` (`origin/a4-arena`) |
| Branche reviewer | `sco-03/independent-review-01` |
| Type | Contre-revue technique indépendante, lecture seule sur l'implémentation |
| Reviewer | Agent différent de l'implémenteur SCO-03 |
| Verdict | **PASS WITH RESERVATIONS** |

**Recommandation.** L'implémentation est techniquement acceptable comme Knowledge Base statique et comme module de lookup, à condition de traiter les constats R-01 à R-08. En particulier, les trois entrées historiques `993` (imaps), `995` (pop3s) et `5432` (postgresql) ont été perdues sans que le rapport de livraison le mentionne, alors que le rapport affirme qu'aucune entrée existante n'a été modifiée. Cette perte doit être corrigée avant toute acceptance fondée sur l'exactitude du catalogue. Les défauts d'ambiguïté, de validation des arguments et d'entrées malformées sont latents aujourd'hui (aucun consommateur de production) mais doivent être corrigés avant tout branchement dans le pipeline. Si le propriétaire considère « aucune entrée existante supprimée ou modifiée » comme un critère d'acceptation, la livraison actuelle est **BLOCKED sur ce critère** jusqu'au restauration des trois entrées. Sinon, le verdict global est **PASS WITH RESERVATIONS**.

L'intégration de `ports.json` dans le pipeline de détection n'a **pas** été implémentée : elle relève d'un ticket et d'une autorisation séparés, hors du contrat de SCO-03. L'absence de consommateur respecte le périmètre littéral (aucune intégration n'a été demandée), mais limite fortement l'utilité opérationnelle immédiate : la base et le module ne peuvent pas encore modifier un scan ou un Finding. C'est une **RESERVATION**, pas un défaut de code.

**Provenance et indépendance.** La branche reviewer contenait déjà le commit `911872a` (« add independent review report »), autorisé par `GedeonTch` (le propriétaire/implémenteur), et non par un revisor indépendant. Ce rapport le **supersede** : il est produit par un agent différent, en lecture seule, sur une archive propre de `3f4977b`. Le commit de ce rapport sera le HEAD final de `sco-03/independent-review-01` (fast-forward, sans `--force`). Le rapport précédent reste dans l'historique pour traçabilité, mais il n'est pas l'artefact de revue indépendant.

**Note d'environnement.** Le travail principal partagé a été déplacé sur `feature/scan-modes-01` par le coordinateur pendant la revue (reflog : checkout à `11:36 +0200`). Pour ne pas perturber ce travail concurrent, la rédaction, la validation et le push du rapport ont été faits depuis un worktree dédié `/tmp/sx-review-wt` basé sur `sco-03/independent-review-01`. Le working tree principal n'a pas été modifié par cette revue.

## 1. Périmètre, méthode et environnement

### 1.1 Documents et éléments examinés

- `AGENTS.md`, `docs/project-reference/README.md`, `docs/MASTER-REFERENCE.md`, `docs/IMPLEMENTATION-TRACKING.md`, `sxag/AGENT-ROUTING.md` (protocole de checkpoints et routage).
- Ticket V2.2 `SCO-03 — Ports 512, 513, 514 sans règle` et `DEC-08` dans `docs/project-reference/roadmap-v2.2-final/docs-proposees/PLAN-tickets-global.md`.
- `knowledge/ports.json`, `knowledge/ports_lookup.py`, `knowledge/ports_README.md`, `tests/test_ports_json.py`.
- `agent-exchange/sco-03/SCO-03-PORTS-KB-COVERAGE-IMPROVEMENT-01-REPORT.md` (rapport de livraison).
- `agent-exchange/sco-03/SCO-03-INDEPENDENT-REVIEW-01-REPORT.md` (rapport préexistant `911872a`, supersedé).
- Consommateurs et pipeline : `cli.py`, `detect/service_detection.py`, `detect/tcp_scan.py`, `knowledge/knowledge_base.py`, `pyproject.toml`.

### 1.2 État Git et historique

Branche de livraison propre, historique linéaire :

```text
b7add939  base (origin/a4-arena)
  └─ bbc54d4  feat(ports): SCO-03 extend ... (cherry-pick de 9e7106d ; 3 fichiers)
       └─ ac34964  feat(ports): SCO-03 clean delivery ... (rapport de livraison)
            └─ 3f4977b  docs(ports): SCO-03 report — declare security-review not executed (HEAD de référence)
```

Branche source d'implémentation (conservée, non modifiée) : `sco-03/ports-kb-coverage-improvement-01` @ `9e7106d`. Le commit `9e7106d` a été replayé/cherry-pické en `bbc54d4` sur la base propre ; `9e7106d` n'est pas un ancêtre de la branche de livraison propre.

Branche reviewer :

```text
3f4977b  HEAD de référence (implémentation)
  └─ 911872a  docs(sco-03): add independent review report (auteur: GedeonTch — non indépendant)
       └─ <commit de ce rapport>  contre-revue indépendante (à venir)
```

`git diff b7add93 3f4977b --name-status` :

```text
A  agent-exchange/sco-03/SCO-03-PORTS-KB-COVERAGE-IMPROVEMENT-01-REPORT.md
M  knowledge/ports.json
A  knowledge/ports_lookup.py
M  tests/test_ports_json.py
```

`git diff b7add93 3f4977b --stat` : 4 fichiers, 1079 insertions, 48 suppressions. Le rapport de livraison est le seul document ajouté ; `knowledge/ports_README.md` est ignoré par Git (`.gitignore:17` : `*_README.md`) et n'est pas dans le commit.

**Branche d'implémentation non modifiée.** Aucun fichier de code ou de test n'a été changé sur `sco-03/ports-kb-coverage-cleanup-01`. Les tests et l'analyse ont été exécutés sur une archive propre (`git archive 3f4977b`) et/ou un worktree dédié, pas sur le working tree principal qui contient des modifications preexistantes non liées (`cli.py`, `detect/tcp_scan.py`, `recon/device_fingerprint.py`).

### 1.3 Environnement isolé et limites

- Archive propre : `/tmp/sx-review-3f4977b` (`git archive 3f4977b | tar -x`).
- Exécution : `venv/bin/python -m pytest` avec `HOME` temporaire et `umask 022`, conformément au `MASTER-REFERENCE.md`.
- Pytest 9.1.1, Python 3.12.3.
- **Non exécuté :** suite complète du dépôt (la livraison l'exclait aussi, durée contrainte) ; scan réel nmap ; labo banner/nmap manuel ; skill `security-review` (rejet d'environnement déclaré par l'implémenteur ; cette revue est technique, pas une revue de sécurité formelle). Ces limites sont des **RESERVATIONS**, pas des constats bloquants.

## 2. Preuves d'exécution

| Vérification | Commande / méthode | Résultat |
|---|---|---|
| Tests dédiés | `pytest tests/test_ports_json.py` (archive propre) | **20 passed** (0.41–0.68 s) |
| Non-régression 4 suites | `pytest tests/test_service_detection.py tests/test_tcp_scan.py tests/test_udp_scan.py tests/test_knowledge_base.py` | **357 passed** (8.03 s) |
| Total combiné | les 5 fichiers ci-dessus ensemble | **377 passed** (25.92 s) |
| Ancien fichier de tests | ancien `tests/test_ports_json.py` (64 lignes, base `b7add93`) contre les nouvelles données | **1 failed, 5 passed** : `port 512 missing fields: {'common_products','protocol','service','description'}` (le nouveau format `entries` n'est pas lu par l'ancien test) |
| Suppressions de ports | comparaison sémantique `b7add93` vs `3f4977b` | anciens : 29 ; nouveaux : 69 ; **absents : 993, 995, 5432** ; ajoutés : 43 ; entrées anciennes restantes sémantiquement identiques |
| Ambiguïté | `lookup_port(port)` pour les ports `both` | 11 ports à service unique renvoient `ambiguous=True` : 53, 88, 111, 464, 500, 2049, 11211, 1434, 5060, 5061, 5631 ; seuls 512/513/514 ont des services distincts |
| Arguments invalides | `lookup_port` avec 0, -1, 70000, `"80"`, `"sctp"`, `""`, `"BOTH"`, `80.0` | port hors plage/chaine → `found=False` ; protocole inconnu → `found=True, matches=(), ambiguous=False` (indistinguable d'une absence de binding) ; `80.0` accepté |
| Entrées malformées | `entries: ['not-an-object']` et `entries: [5]` | `validate_ports` lève `ValueError` / `TypeError` au lieu de renvoyer une liste d'erreurs |
| Doublons de binding | `entries` avec deux `tcp`, ou `both` + `tcp` | `validate_ports` et `build_index` renvoient bien `PortsJsonError` (`duplicate protocol binding`) |
| Consommateurs | `git grep` sur `3f4977b` pour `ports.json`, `ports_lookup`, `lookup_port`, `build_index`, `validate_ports`, `load_ports` | uniquement le rapport, `knowledge/ports_lookup.py`, `knowledge/ports.json` et `tests/test_ports_json.py` ; aucun consommateur dans `cli.py`, `detect/`, `recon/`, `knowledge/knowledge_base.py` |
| Packaging | `pyproject.toml` | `knowledge = ["*.json"]` : `ports.json` est bien inclus dans le paquet, mais aucun code ne le lit |
| Protocoles vs nmap | comparaison avec `/usr/share/nmap/nmap-services` | aucun protocole du tableau absent de nmap ; nmap contient des protocoles supplémentaires (udp/sctp) qui n'invalident pas le tableau |
| Protocoles vs IANA | CSV `service-names-port-numbers.csv` | 500 et 5061 sont bien `tcp`+`udp` (5061 aussi sctp) ; 6000 est la plage `6000-6063` ; `5800`, `6667`, `9042` ne sont pas dans l'enregistrement IANA (voir R-10) |

Les compteurs de tests sont reproductibles : 20 + 357 = 377. Le rapport de livraison annonce 377 pour les 4 seules suites, ce qui est un libellé incorrect (voir R-07).

## 3. Constats détaillés

### A. `knowledge/ports.json` — cohérence, validité, régression

#### A.1 Structure et couverture — NOT AN ISSUE

| Vérification | Résultat | Preuve |
|---|---|---|
| Nombre d'entrées | **69** | `len(ports) == 69` |
| Clés numériques, plage 1–65535 | Oui | `all(k.isdigit())`, `1 <= int(k) <= 65535` |
| Distribution | 48 TCP-only, 7 UDP-only, 11 legacy `both`, 3 `entries` | 48 + 7 + 11 + 3 = 69 ; les 14 multi-protocoles = 11 legacy + 3 `entries` |
| 512/513/514 TCP/UDP | Correct : 512 exec/biff, 513 login/who, 514 shell/syslog | `tests/test_ports_json.py::test_512_513_514_tcp_and_udp_services` |
| Doublons de binding (port, protocole) | Aucun | `build_index` + test `test_no_duplicate_or_conflicting_port_protocol_bindings` |
| Champs CVE/interdits absents | Oui (`cve_refs`, `cvss_score`, `what`, `attack`, `defense`, `severity`) | test `test_identification_only_no_cve_fields` |
| Noms de service | Alignés nmap/IANA pour les ports assignés ; voir A.3 pour les cas non IANA | comparaisons |
| Déterminisme de l'index | Oui (ordre d'insertion Python 3.7+) | `build_index(ports) == build_index(ports)` |

#### A.2 Régression non déclarée : trois entrées historiques supprimées — REQUIRED IMPROVEMENT (priorité haute)

**Constat.** Le nouveau `ports.json` contient 69 entrées, mais pas `993`, `995` ni `5432`, qui existaient dans la base `b7add93`. Le rapport de livraison affirme au contraire : « Aucune des 29 entrées existantes n'a dû être corrigée » (§3) et présente un passage de 29 à 69 avec « +40 entrées » (§2) sans mentionner les suppressions.

**Preuve.**

```text
$ git diff b7add93 3f4977b -- knowledge/ports.json
-    "993": {
-      "protocol": "tcp",
-      "service": "imaps",
-      "common_products": ["Dovecot"],
-      "description": "IMAP over TLS"
-    },
-    "995": {
-      "protocol": "tcp",
-      "service": "pop3s",
-      "common_products": ["Dovecot"],
-      "description": "POP3 over TLS"
-    },
-    "5432": {
-      "protocol": "tcp",
-      "service": "postgresql",
-      "common_products": ["PostgreSQL"],
-      "description": "PostgreSQL database"
-    },
```

Comptage exact : 29 anciennes − 3 supprimées + 43 ajoutées = 69. Les 43 ajoutées incluent 512/513/514 (absents de la base, désormais représentés) et les 40 nouvelles correspondances du §4 du rapport. Le « +40 » du rapport est le solde net (69 − 29), pas le nombre d'entrées ajoutées ; la composition réelle est 43 ajoutées / 3 retirées, ce que le rapport ne dit pas.

La régression existe dans les deux branches d'implémentation : `9e7106d` (branche source), `bbc54d4` et `ac34964`/`3f4977b` (livraison propre) ne contiennent pas ces trois clés. Ce n'est donc pas un artefact du nettoyage Git.

**Impact.** Perte de trois correspondances valides et courantes (IMAPS 993, POP3S 995, PostgreSQL 5432) dans la KB. Aucun consommateur de production ne lit le fichier aujourd'hui, donc aucun impact immédiat sur un scan ; mais la KB est moins complète et le rapport de livraison est inexact sur sa non-régression. Si l'acceptation porte sur « aucune entrée existante modifiée/supprimée », la livraison échoue à ce critère.

**Correction proposée.** Restaurer exactement les trois entrées (mêmes protocoles, services, `common_products`, descriptions) dans `knowledge/ports.json`, mettre à jour le §2/§3/§4 du rapport de livraison pour expliquer 43 ajoutées / 3 retirées (ou déclarer une décision produit de suppression, ce qui n'est pas le cas actuel), et ajouter un test de préservation des clés de la base (voir R-05). Ne pas rejouer le nettoyage Git.

**Classification : REQUIRED IMPROVEMENT** (priorité haute). **Si** le critère d'acceptation est l'absence de toute suppression/modification d'entrée existante, la classification applicable est **BLOCKED** sur ce critère.

#### A.3 Validité des ports et protocoles — NOT AN ISSUE / RESERVATION (précisions)

- Tous les numéros sont dans 1–65535 et les protocoles sont `tcp`, `udp` ou `both` (ou `entries` avec `tcp`/`udp`).
- Comparaison nmap : aucun protocole du tableau n'est absent de `nmap-services`. nmap connaît des protocoles supplémentaires (ex. `udp` pour des ports TCP-only, `sctp`) ; cela n'invalide pas le choix du tableau.
- Comparaison IANA : `500` (isakmp) et `5061` (sips) sont bien `tcp` + `udp` (5061 aussi `sctp`) ; `6000` est la plage IANA `6000-6063` (tcp/udp) ; `11211`, `1434`, `2049`, `111`, `88`, `464`, `5631`, `5060` sont `tcp`/`udp` dans IANA.
- **R-10 (RESERVATION)** : `5800` (vnc-http), `6667` (irc, alternatif à 194) et `9042` (cassandra) ne figurent pas dans l'enregistrement IANA. Ce sont des ports établis/défaut nmap ou éditeur, pas des affectations IANA. Ce n'est pas un défaut fonctionnel (la table est une table d'identification, pas un registre IANA), mais le rapport ne précise pas que IANA n'est pas la seule source. Correction documentaire mineure : préciser « IANA pour les affectations, nmap/éditeur pour les alternatifs et ports de facto ». `6000` est couvert par la plage IANA, pas par une ligne exacte.
- Le port `5061` en `both` est défendable : IANA liste `sips` en tcp/udp/sctp, même si le UDP est nominal (TLS sur UDP n'est pas utilisables en pratique). Le tableau ne mentionne pas SCTP, ce qui est acceptable pour un catalogue tcp/udp.

#### A.4 Port 512/513/514 — NOT AN ISSUE

Les trois ports utilisent le format `entries`, avec TCP et UDP distincts et des descriptions non vides. Le test dédié passe. Aucun conflit avec les autres entrées.

### B. `knowledge/ports_lookup.py` — lookup, ambiguïté, validation

#### B.1 Comportement conforme — NOT AN ISSUE

| Scénario | Comportement observé | Test |
|---|---|---|
| Protocole explicite tcp/udp | Retourne le bon service/protocole | `test_lookup_tcp`, `test_lookup_udp` |
| Port multi-protocoles avec protocole explicite | 53/tcp et 53/udp → `domain` ; 512/tcp → `exec`, 512/udp → `biff` | `test_lookup_both_protocols`, `test_lookup_different_services_tcp_vs_udp` |
| Jamais de TCP pour un appel UDP | Vérifié (514/udp → syslog) | `test_lookup_never_returns_tcp_for_udp_call` |
| Port inconnu (dans la plage) | `found=False`, `matches=()` | logique ; le test utilise 99999 (hors plage) — voir R-05 |
| Port existant mais protocole absent | 161/tcp → `found=True`, `matches=()` | `test_lookup_port_exists_but_not_for_requested_protocol` |
| Format legacy et nouveau | 443 legacy et 512 `entries` | `test_lookup_legacy_format_entry`, `test_lookup_new_format_entry` |
| Résultat candidat uniquement | Aucun champ severity/CVE/confidence | `test_lookup_result_is_candidate_only` |
| Déterminisme | `build_index` deux fois identique | test/ad-hoc |
| Doublons de binding | `validate_ports`/`build_index` renvoient `PortsJsonError` | ad-hoc |

#### B.2 Ambiguïté sur les ports à service unique — REQUIRED IMPROVEMENT

**Constat.** `lookup_port(port)` sans protocole renvoie `ambiguous=True` dès qu'il y a plus d'une correspondance, y compris lorsque le service est le même sur TCP et UDP. Onze ports à service unique sont donc marqués ambigus : `53` (domain), `88` (kerberos), `111` (rpcbind), `464` (kpasswd), `500` (isakmp), `2049` (nfs), `11211` (memcached), `1434` (ms-sql-m), `5060` (sip), `5061` (sips), `5631` (pcanywhere). Seuls `512`, `513`, `514` ont des services distincts selon le protocole.

**Preuve.**

```text
lookup_port(53)  -> ambiguous=True, matches=[('tcp','domain'), ('udp','domain')]
lookup_port(88)  -> ambiguous=True, matches=[('tcp','kerberos'), ('udp','kerberos')]
...
lookup_port(512) -> ambiguous=True, matches=[('tcp','exec'), ('udp','biff')]   # seul vrai cas ambigu
```

Le docstring (`ports_lookup.py` §13-14) dit : ambiguïté quand « un port plusieurs services selon le protocole ». L'implémentation (`ambiguous = len(matches) > 1`, lignes ~221-223) ne teste que le nombre de correspondances, pas l'unicité du service. Le test `test_lookup_ambiguous_without_protocol` ne couvre que 512.

**Impact.** Un consommateur utilisant `ambiguous` pour décider d'afficher ou de rejeter une réponse traiterait à tort 53/88/111/2049/etc. comme ambigus, alors que le service est identique. Aucun consommateur de production n'existe aujourd'hui, donc l'impact est latent ; il deviendra réel au branchement. C'est aussi une incohérence entre le contrat documenté et le comportement.

**Correction proposée.** Définir l'ambiguïté sur l'unicité du service (ou sur des couples service/protocole dont les services diffèrent) :

```python
services = {m.service for m in matches}
ambiguous = len(services) > 1
```

Conserver `ambiguous=True` pour 512/513/514 et le passer à `False` pour 53/88/111/etc. Ajouter des tests : 53 sans protocole → `ambiguous=False`, 2 correspondances même service ; 512 sans protocole → `ambiguous=True`, 2 services. Si la sémantique voulue est « plusieurs protocoles » plutôt que « plusieurs services », mettre à jour le docstring et le contrat explicitement — mais ne pas laisser le docstring et le code divergents.

**Classification : REQUIRED IMPROVEMENT** (latent, mais defect du contrat).

#### B.3 Paramètres invalides non validés — REQUIRED IMPROVEMENT

**Constat.** `lookup_port` ne valide ni le type/plage de `port` ni la valeur de `protocol`. Comportements observés :

```text
lookup_port(0, 'tcp')     -> found=False, matches=()
lookup_port(-1, 'tcp')    -> found=False, matches=()
lookup_port(70000, 'tcp') -> found=False, matches=()
lookup_port('80', 'tcp')  -> found=False, matches=()      # chaîne, pas int
lookup_port(80, 'sctp')   -> found=True, ambiguous=False, matches=()
lookup_port(80, '')       -> found=True, ambiguous=False, matches=()
lookup_port(80, 'BOTH')   -> found=True, ambiguous=False, matches=()
lookup_port(80.0, 'tcp')  -> found=True, matches=[('tcp','http')]   # float accepté
```

Un protocole inconnu (`sctp`, ``, `BOTH`) renvoie `found=True` avec zéro correspondance, exactement comme un port existant sans binding pour ce protocole (161/tcp). L'appelant ne peut donc pas distinguer « protocole invalide » de « port existe, pas pour ce protocole ». Un port hors plage ou non entier renvoie `found=False`, ce qui confond invalide et inconnu. Le docstring indique `port` 1–65535 et `protocol` `tcp`/`udp`/`None`, mais ce contrat n'est pas appliqué.

**Impact.** Utilisation silencieuse en erreur : un appel avec un protocole mal orthographié peut être traité comme « aucun service » plutôt que comme une erreur. Aucun consommateur de production aujourd'hui ; impact latent sur la robustesse de l'API. Le test `test_lookup_unknown_port` utilise `99999` (hors plage) comme « port inconnu », ce qui mélange invalide et inconnu.

**Correction proposée.** Valider en tête de `lookup_port` :

- `port` : `int` (pas `bool`), `1 <= port <= 65535`, sinon `ValueError` (ou un résultat d'erreur explicite si le contrat le prévoit) ;
- `protocol` : `None`, `'tcp'` ou `'udp'` uniquement (le docstring ne prévoit pas `both` comme filtre ; décider explicitement et documenter) ; sinon `ValueError`.

Utiliser un port inconnu dans la plage (ex. `59999`) pour le test « inconnu », et ajouter des tests séparés pour `0`, `-1`, `70000`, `'80'`, `'sctp'`, `''`, `'BOTH'` et `80.0`. Définir si `bool` doit être refusé (bool est une sous-classe de int).

**Classification : REQUIRED IMPROVEMENT** (latent, mais robustesse/contracte).

#### B.4 Entrées malformées dans `entries` — REQUIRED IMPROVEMENT

**Constat.** `_flatten_entry` fait `[dict(item) for item in entries]` sans vérifier que chaque élément est un mapping. `validate_ports` n'attrape que `PortsJsonError`, pas le `ValueError`/`TypeError` produit. Résultat : sur une entrée `entries` contenant un non-objet, la validation plante au lieu de renvoyer une erreur.

**Preuve.**

```text
validate_ports({'512': {'entries': ['not-an-object']}, ...})
  -> ValueError: dictionary update sequence element #0 has length 1; 2 is required

validate_ports({'512': {'entries': [5]}, ...})
  -> TypeError: 'int' object is not iterable
```

`build_index` propagera la même exception au lieu de `PortsJsonError`. Le contrat de `validate_ports` (liste d'erreurs, collecte exhaustive) n'est pas respecté pour ce cas. Les données réelles sont valides, donc l'impact est latent, mais un `ports.json` corrompu provoquerait un plantage peu claire dans `lookup_port` (qui appelle `build_index`).

**Correction proposée.** Dans `_flatten_entry`, vérifier `isinstance(item, dict)` et lever `PortsJsonError` avec le port/indice concerné ; s'assurer que `validate_ports` ne laisse pas échapper `ValueError`/`TypeError` (ou que la construction ne peut plus les produire). Ajouter un test avec `entries: ['x']` et `entries: [5]` assertant `PortsJsonError` (ou une entrée d'erreurs) et non une exception.

**Classification : REQUIRED IMPROVEMENT** (latent, robustesse).

#### B.5 Déterminisme, rétrocompatibilité, séparation des responsabilités — NOT AN ISSUE

- `build_index` est déterministe et ordonné ; `lookup_port` ne cache pas, mais le coût est négligeable pour 69 entrées.
- Le format legacy (`protocol`/`service`/`common_products`/`description`) et le nouveau (`entries`) sont lus ; 53/111 restent legacy `both`, 512-514 utilisent `entries`.
- Aucun champ CVE/severity/confidence/risk dans le résultat ; aucune interprétation de vulnérabilité ; aucune hypothèse « port ouvert = service actif » ; le résultat est un candidat et le docstring dit que nmap/banner garde la priorité.
- Ces propriétés sont conformes ; les lacunes restent les R-02/R-03/R-04 ci-dessus.

### C. Compatibilité SentinelX, consommateurs et pipeline

#### C.1 Aucun consommateur réel de `ports.json` — constat vérifié

`git grep` sur `3f4977b` pour `ports.json`, `ports_lookup`, `lookup_port`, `build_index`, `validate_ports`, `load_ports` ne retourne que :

- `knowledge/ports.json` (données),
- `knowledge/ports_lookup.py` (définition),
- `tests/test_ports_json.py` (test),
- le rapport de livraison (documentation).

Aucun import dans `cli.py`, `detect/service_detection.py`, `detect/tcp_scan.py`, `recon/`, ni lecture dans `knowledge/knowledge_base.py` (qui charge `cve_db.json`/`vulnerabilities.json`). `pyproject.toml` inclut `knowledge = ["*.json"]` dans le paquet, donc la donnée est distribuable, mais rien ne la consomme.

**Le rapport de livraison a raison** sur ce point (§1, §11). La conclusion « aucun consommateur de production ne lit actuellement `ports.json` » est exacte.

#### C.2 Nmap `-sV` et banners : priorité conservée par non-intégration — NOT AN ISSUE (état actuel)

`detect/tcp_scan.py` construit les Findings à partir de nmap/banner (`target_service=service_name`, PROBABLE/POSSIBLE selon banner/version), et `detect/service_detection.py` enrichit ensuite CVE/versions à partir de `target_service`/`service_version`. Aucun appel à `ports_lookup` ou lecture de `ports.json` n'intervient. La priorité nmap/banner est donc conservée par construction : il n'y a pas de mécanisme de remplacement. Le module `ports_lookup` est un simple fournisseur de candidats, sans priorité automatique.

Si une intégration est faite plus tard, le contrat doit être : le lookup ne peut jamais écraser un service nmap/banner fiable ; il ne fournit que des indices ; il doit utiliser le protocole explicite, signaler l'ambiguïté, et ne pas conclure qu'un port ouvert prouve qu'un service fonctionne. Ce n'est pas implémenté ici (hors périmètre).

#### C.3 Périmètre fonctionnel et utilité — RESERVATION

Le ticket V2.2 SCO-03 est détaillé « Ports 512, 513, 514 sans règle » (produit, P3, DEC-08). La livraison délivre davantage : 69 entrées, 40 nouvelles correspondances, un module de lookup et des tests. Le rapport de livraison caractérise l'œuvre comme « Amélioration de la Knowledge Base — identification port → service uniquement ». Le propriétaire doit confirmer que l'extension à 69 entrées était autorisée ; à défaut, les 40 entrées supplémentaires sortent du ticket original. C'est une **RESERVATION de périmètre/gouvernance**, pas un défaut de code.

L'absence de consommateur respecte le périmètre littéral (aucune intégration n'a été demandée), mais limite significativement l'utilité opérationnelle : la KB et le module ne changent aucun résultat de scan aujourd'hui. La valeur est latente (préparation/intégration future). Le propriétaire peut :

- accepter SCO-03 comme livraison de données/contrat de lookup, avec cette réservation explicite ;
- ouvrir un ticket séparé d'intégration (ex. enrichissement des Findings sans banner, avec priorité nmap/banner et pas de sévérité/CVE), sous sa propre autorisation.

Je n'ai **pas** intégré `ports.json` dans le pipeline, conformément à la consigne de ne pas dépasser le contrat autorisé. Les défauts R-01/R-02/R-03/R-04 seraient d'autant plus importants qu'aucun correctif n'est masqué par un consommateur aujourd'hui.

**Classification : RESERVATION** (utilité/périmètre). Pas de **BLOCKING** pour la fonctionnalité existante, car il n'y a pas de consommateur à régression.

### D. Séparation des responsabilités — NOT AN ISSUE

| Règle | Respect | Preuve |
|---|---|---|
| Aucune modification de CVE | Oui | `git diff --name-status` ne touche pas `cve_db.json` ; `FORBIDDEN_FIELDS` inclut `cve_refs`/`cvss_score` |
| Aucune modification de severity/confidence/risk | Oui | Aucun champ `severity`/`confidence` dans `ports.json` ; `PortServiceMatch` n'en a pas ; `core/risk_scorer.py` non modifié |
| Aucune interprétation de vulnérabilité | Oui | Docstring : pas de scoring/CVE/règle de vulnérabilité ; résultat = candidat |
| Aucune supposition port ouvert = service actif | Oui | Le résultat est un indice ; nmap/banner prioritaire ; docstring |
| Aucun ajout de CVE/règle de détection | Oui | Seuls `ports.json`, `ports_lookup.py`, le test et le rapport changent |

Le respect est full. Aucun constat bloquant dans ce domaine.

### E. Tests — qualité, cas limites, couverture

#### E.1 Inventaire des 20 tests — NOT AN ISSUE (avec gaps)

| Classe | Nombre | Tests |
|---|---|---|
| `TestPortsJsonLoads` | 3 | fichier existant, JSON avec clé `ports`, validation de toutes les entrées |
| `TestPortsJsonSchema` | 6 | champs requis/plage/formats, ports bien connus, alignement noms, absence de champs CVE, pas de doublon de binding, 512/513/514 TCP/UDP |
| `TestPortLookup` | 11 | tcp, udp, both, services distincts TCP/UDP, ambiguïté 512, port inconnu (99999), port existant/hors protocole (161/tcp), jamais TCP pour UDP, legacy 443, nouveau 512, résultat candidat |

Les 20 tests passent (20 passed, 0.41–0.68 s). Ils couvrent correctement les cas principaux et la rétrocompatibilité legacy/nouveau. L'ancien fichier de tests (64 lignes, base `b7add93`) était remplacé ; ses assertions sont conservées/generalized, mais il échoue sur le nouveau format 512-514 (1 failed, 5 passed) : le remplacement est nécessaire, et le nouveau fichier est cohérent avec les données.

#### E.2 Lacunes de couverture — REQUIRED IMPROVEMENT (R-05)

Les lacunes observées :

- **Pas de test de préservation des entrées existantes** : c'est ce qui a laissé passer la suppression de 993/995/5432. Ajouter un test comparant l'ensemble des clés de `b7add93` (ou une liste explicite de ports historiques) au fichier courant, ou au moins 993/995/5432.
- **Pas de test de port/protocole invalide** : 0, -1, 70000, `'80'`, `'sctp'`, `''`, `'BOTH'`, `80.0`. Le « port inconnu » utilise 99999 (hors plage) ; utiliser 59999 pour l'inconnu et tester séparément les invalides.
- **Pas de test d'ambiguïté sur service unique** : 53/88/111/etc. doivent être `ambiguous=False` avec 2 correspondances ; 512/513/514 `ambiguous=True`.
- **Pas de test d'entrée malformée** dans `entries` (non-dict) : vérifier que `validate_ports`/`build_index` renvoient `PortsJsonError` et ne plantent pas.
- **Pas de tests synthétiques de `validate_ports`** pour champ manquant, protocole invalide, plage, clé non numérique, doublon, champ interdit : les tests n'expriment ces cas que sur les données réelles (qui sont valides). Des tests avec `copy.deepcopy` et mutations ciblées rendaient la validation vérifiable.
- L'ancien test file n'est pas rétrocompatible avec le nouveau format (échec sur 512) ; ce n'est pas un défaut du nouveau fichier, mais le remplacement doit être assumé dans le rapport (il l'est partiellement : « Modifié »).

Ces lacunes expliquent pourquoi les constats R-01/R-02/R-03/R-04 n'ont pas été détectés par la suite. Ce sont des **REQUIRED IMPROVEMENT** de test, pas des échecs des tests existants (qui passent).

## 4. Audit documentaire

### 4.1 Rapport de livraison — exactitude

Le rapport de livraison décrit correctement la branche source (`improvement-01` @ `9e7106d`) et la branche propre (`cleanup-01` @ `bbc54d4`/`ac34964`/`3f4977b`), le format, le traitement 512-514, l'absence de consommateur, la séparation des responsabilités et le caractère candidat du résultat. Il contient néanmoins les inexactitudes suivantes :

- **§2/§3 — omissions des suppressions.** Le passage 29 → 69 avec « +40 » et l'affirmation « aucune des 29 entrées existantes n'a dû être corrigée » sont incomplets/faux : 993/995/5432 ont été retirés (43 ajoutées, 3 retirées). C'est R-01, avec un défaut documentaire associé.
- **§5 — liste UDP-only erronée.** Le rapport liste « 123, 137, 138, 162, 1194, 4500, 514-udp syslog ». La liste réelle est « 123, 137, 138, 161, 162, 1194, 4500 ». Le rapport omet 161 (SNMP UDP) et inclut `514-udp syslog`, qui fait partie de l'entrée multi-protocoles 514, pas d'un port UDP-only. Le compteur 7 est correct, la liste ne l'est pas. **R-06.**
- **§10 — 377 mal attribué.** Le rapport annonce 377 passés pour les 4 suites de non-régression. Le résultat réel est 357 pour ces 4 suites ; 377 = 357 + les 20 tests dédiés. Le total combiné est correct, le libellé ne l'est pas. **R-07.**
- **§12 — SHA final obsolète.** Le rapport donne `ac34964` comme « SHA final (branche propre, rapport inclus) ». Le HEAD final est `3f4977b`, qui ajoute la §13 (security-review non exécutée) et est le HEAD de référence de la mission. `ac34964` est le commit de livraison propre avant la mise à jour du rapport. Le rapport ne mentionne pas `3f4977b` ni la chaîne complète `bbc54d4 → ac34964 → 3f4977b`. **R-08.**
- **§9 — README non committé.** Le rapport dit que `knowledge/ports_README.md` a été mis à jour localement et est gitignoré/non committé. C'est exact (`.gitignore:17`, `*_README.md`), mais la documentation de format n'est donc pas dans le livrable Git ; elle existe dans le docstring de `ports_lookup.py` et dans le rapport. Ce n'est pas un défaut si le projet accepte ce genre de README ignoré, mais à connaître. **NOT AN ISSUE / note.**
- **Périmètre V2.2 vs 69 entrées.** Le ticket V2.2 ne décrit que 512-514 ; la livraison livre 69 entrées et un module. Le rapport ne discute pas cette éxtension. **R-09 (RESERVATION de gouvernance)** : le propriétaire doit confirmer l'autorisation de l'extension.

### 4.2 Distinction des branches/commits et rapport préexistant

La distinction exigée par la mission est partiellement respectée :

- `9e7106d` = commit d'implémentation sur `sco-03/ports-kb-coverage-improvement-01` (branche source conservée) ;
- `bbc54d4` = replay/cherry-pick sur la base propre `b7add93` (3 fichiers : `ports.json`, `ports_lookup.py`, `test_ports_json.py`) ;
- `ac34964` = commit de livraison propre ajoutant le rapport ;
- `3f4977b` = HEAD final, qui ne modifie que le rapport de livraison (§13 : security-review non exécutée) ;
- `911872a` = commit du rapport de revue préexistant sur la branche reviewer, **auteur GedeonTch** (propriétaire/implémenteur), donc **non indépendant**.

Le rapport de livraison ne mentionne pas `3f4977b` et donne `ac34964` comme final (R-08). Le rapport préexistant `911872a` contient des erreurs/complétions : il cite 20 passés et 357 non-régression (chiffres corrects), mais il passe sous silence les suppressions 993/995/5432, le défaut d'ambiguïté, l'absence de validation des arguments, les entrées malformées, les erreurs §5/§10/§12 du rapport de livraison, et l'écart de périmètre V2.2. Il utilise 99999 comme « port inconnu » (hors plage) et conclut que le rapport de livraison est exact, ce qui n'est pas vrai. Ce rapport le **supersede** ; le commit `911872a` reste dans l'historique mais n'est pas l'artefact de revue indépendant.

**Classification : R-08 (REQUIRED IMPROVEMENT, documentation/provenance)** pour le SHA obsolète et l'absence de `3f4977b`/§13 ; **R-09 (RESERVATION)** pour le périmètre ; le rapport préexistant non indépendant est un constat de processus, traité par le superseding de ce rapport.

## 5. Classification synthétique

| ID | Domaine | Classification | Fichier / emplacement | Preuve | Impact | Correction proposée |
|---|---|---|---|---|---|---|
| R-01 | Régression données : 993/995/5432 supprimés, non mentionnée | **REQUIRED IMPROVEMENT** (priorité haute) | `knowledge/ports.json` ; `git diff b7add93 3f4977b` | 29 − 3 + 43 = 69 ; valeurs anciennes imaps/pop3s/postgresql ; rapport §2/§3 affirme l'inverse | Perte de 3 correspondances valides; rapport inexact; si le critère d'acceptation est l'absence de toute suppression/modification d'entrée existante, **BLOCKED** sur ce critère | Restaurer les 3 entrées; corriger le rapport; ajouter un test de préservation (R-05) |
| R-02 | Ambiguïté signalée pour 11 ports à service unique (53, 88, 111, 464, 500, 2049, 11211, 1434, 5060, 5061, 5631) | **REQUIRED IMPROVEMENT** (latent) | `knowledge/ports_lookup.py` (~l.13-14 docstring, ~l.221-223 implémentation) | `lookup_port(53)` → ambiguous=True, 2 matchs même service ; seul 512/513/514 a des services distincts | Un consommateur peut rejeter/afficher à tort une réponse valide; incohérence contrat/code | Ambiguïté sur l'unicité du service; tests 53 vs 512 |
| R-03 | Aucune validation de port/protocole ; protocole invalide confondu avec absence de binding | **REQUIRED IMPROVEMENT** (latent) | `knowledge/ports_lookup.py` `lookup_port` (~l.179-231) | 0/-1/70000/`'80'` → found=False ; `'sctp'`/`''`/`'BOTH'` → found=True, matches=() ; indistinguable de 161/tcp | Utilisation silencieuse en erreur; API robustesse | Valider int 1–65535 et protocol ∈ {None,tcp,udp}; tests séparés; inconnu dans la plage (59999) |
| R-04 | `validate_ports`/`build_index` plantent sur `entries` non-dict (ValueError/TypeError) | **REQUIRED IMPROVEMENT** (latent) | `knowledge/ports_lookup.py` `_flatten_entry` (~l.74-78), `validate_ports` (~l.143-176) | `entries: ['x']` → ValueError; `entries: [5]` → TypeError; au lieu de PortsJsonError | Corrompre `ports.json` provoque un échec peu clair; contrat de validation non respecté | Vérifier isinstance(item, dict) et lever PortsJsonError; test |
| R-05 | Couverture de tests insuffisante : pas de préservation, pas d'invalides, pas de malformé, pas d'ambiguïté service unique, inconnu = 99999 | **REQUIRED IMPROVEMENT** | `tests/test_ports_json.py` (20 tests) | Ancien test 64 lignes échoue sur 512; aucun test ne détecte R-01/R-02/R-03/R-04 | Les régressions/defauts passent à travers la CI | Ajouter tests de préservation, invalides, malformés, ambiguïté, validation synthétique |
| R-06 | Documentation : §5 liste UDP-only erronée (omet 161, inclut 514-udp) | **REQUIRED IMPROVEMENT** (documentation) | Rapport de livraison §5 | 7 ports UDP-only réels : 123, 137, 138, 161, 162, 1194, 4500 | Informations fausses dans le livrable | Corriger la liste |
| R-07 | Documentation/évidence : §10 annonce 377 pour les 4 seules suites (réel 357) | **REQUIRED IMPROVEMENT** (documentation/évidence) | Rapport de livraison §10 | 357 pour les 4 suites; 377 = 357 + 20 dédiés | Compteur mal attribué; confusion sur la non-régression | Corriger le libellé (20 + 357 = 377) |
| R-08 | Documentation/provenance : §12 donne ac34964 comme SHA final; HEAD = 3f4977b; 3f4977b/§13 non mentionnés; rapport préexistant 911872a non indépendant | **REQUIRED IMPROVEMENT** (documentation/provenance) | Rapport de livraison §12; commit 911872a | `git log`: 3f4977b est HEAD et ne modifie que le rapport (§13); 911872a auteur GedeonTch | Références obsolètes; revue préexistante non indépendante | Mettre à jour §12 avec 3f4977b/chaîne; ce rapport supersede 911872a |
| R-09 | Aucun consommateur de production de `ports.json`/`ports_lookup.py`; utilité opérationnelle limitée; extension V2.2 512-514 vs 69 entrées non justifiée dans le rapport | **RESERVATION** | `cli.py`, `detect/`, `knowledge/knowledge_base.py`, `pyproject.toml`; ticket V2.2 | `git grep` : aucun consommateur; packaging inclut le JSON; pipeline nmap/banner; ticket V2.2 = 512-514 | Amélioration technique valide mais non branchée; extension de périmètre à confirmer | Accepter comme KB/contrat de lookup avec réservation; ticket d'intégration séparé si souhaité; confirmer l'autorisation des 40 entrées |
| R-10 | `5800`, `6667`, `9042` non dans IANA (ports établis/défaut nmap/éditeur) ; `6000` est une plage IANA | **RESERVATION** (précision documentaire) | `knowledge/ports.json` ; CSV IANA ; `nmap-services` | IANA : pas de ligne exacte pour 5800/6667/9042; 6000-6063 tcp/udp | Aucun défaut fonctionnel; le rapport ne précise pas les sources | Préciser IANA + nmap/éditeur dans le rapport/README |
| R-11 | Séparation des responsabilités, candidat-only, pas de TCP pour UDP, déterminisme, 512-514, pas de doublons, packaging | **NOT AN ISSUE** | `ports.json`, `ports_lookup.py`, tests, diff | Vérifications §3/B.5/D/E.1 | Aucun | Aucune |
| R-12 | Rapport de livraison : absence de consommateur, 512-514, format legacy/nouveau, 20 tests passent | **NOT AN ISSUE** | Rapport de livraison §1/§8/§11, tests | `git grep`, exécutions | Aucun | Aucune |

## 6. Recommandation et verdict

**Verdict : PASS WITH RESERVATIONS.**

**Acceptabilité technique.** SCO-03 est acceptable comme livraison de Knowledge Base statique et de module de lookup, avec les réservations suivantes :

1. **R-01 (bloquant pour le critère de préservation)** : restaurer `993` (imaps), `995` (pop3s) et `5432` (postgresql) dans `knowledge/ports.json`, et corriger le §2/§3/§4 du rapport de livraison. Si le propriétaire exige « aucune entrée existante supprimée ou modifiée », la livraison est **BLOCKED** jusqu'à cette restauration.
2. **R-02/R-03/R-04** : corriger l'ambiguïté (unicité du service), valider port/protocole, et faire échouer proprement les `entries` non-dict. Ce sont des correctifs de robustesse/contracte, latents aujourd'hui mais nécessaires avant tout branchement.
3. **R-05** : ajouter les tests de préservation, d'invalides, de malformés, d'ambiguïté service unique et de validation synthétique.
4. **R-06/R-07/R-08** : corriger le §5, le §10 et le §12 du rapport de livraison, et remplacer le rapport préexistant non indépendant par ce rapport (déjà fait par ce commit).
5. **R-09/R-10** : accepter la réservation « aucun consommateur / utilité latente », confirmer l'autorisation de l'extension à 69 entrées, et préciser les sources IANA/nmap pour 5800/6667/9042.

**Intégration pipeline.** Aucune intégration n'a été implémentée. Elle relève d'un ticket et d'une autorisation séparés. Si le propriétaire souhaite l'intégrer, le contrat doit conserver la priorité nmap `-sV`/banners, n'ajouter que des indices, utiliser le protocole explicite, signaler l'ambiguïté, et ne jamais déduire d'un port ouvert qu'un service fonctionne ni de sévérité/CVE. Ce n'est pas dans le périmètre de cette revue.

**Acceptation finale.** L'acceptation appartient au propriétaire SentinelX. Ce rapport donne une recommandation technique, pas un feu vert définitif. Si les critères d'acceptation sont « pas de suppression d'entrée existante » et « rapport exact », la livraison actuelle ne peut pas être acceptée en l'état (R-01/R-06/R-07/R-08). Si le propriétaire accepte une livraison de données avec réservations documentées et corrige R-01/R-02/R-03/R-04 avant intégration, le verdict **PASS WITH RESERVATIONS** est approprié.

## 7. Annexes

### 7.1 Commades et sorties clés

```text
$ pytest tests/test_ports_json.py
20 passed in 0.41s (ou 0.68s selon la charge)

$ pytest tests/test_service_detection.py tests/test_tcp_scan.py tests/test_udp_scan.py tests/test_knowledge_base.py
357 passed in 8.03s

$ pytest tests/test_ports_json.py tests/test_service_detection.py tests/test_tcp_scan.py tests/test_udp_scan.py tests/test_knowledge_base.py
377 passed in 25.92s

$ pytest tests/_old_test_ports_json.py   # ancien test de b7add93, nouvelles donnees
1 failed, 5 passed
E AssertionError: port 512 missing fields: {'common_products', 'protocol', 'service', 'description'}
```

```text
$ git diff b7add93 3f4977b --name-status
A  agent-exchange/sco-03/SCO-03-PORTS-KB-COVERAGE-IMPROVEMENT-01-REPORT.md
M  knowledge/ports.json
A  knowledge/ports_lookup.py
M  tests/test_ports_json.py

$ git diff b7add93 3f4977b --stat
4 fichiers, 1079 insertions(+), 48 suppressions(-)
```

Ad-hoc (extraits) :

```text
ambiguous=True pour: 53 domain, 88 kerberos, 111 rpcbind, 464 kpasswd,
500 isakmp, 2049 nfs, 11211 memcached, 1434 ms-sql-m, 5060 sip, 5061 sips, 5631 pcanywhere
512/513/514: services distincts TCP/UDP

lookup_port(80,'sctp') -> found=True, ambiguous=False, matches=[]
lookup_port(161,'tcp') -> found=True, ambiguous=False, matches=()
lookup_port(0,'tcp')/lookup_port(-1,'tcp')/lookup_port(70000,'tcp')/lookup_port('80','tcp')
  -> found=False

validate_ports({'512': {'entries': ['not-an-object']}}) -> ValueError
validate_ports({'512': {'entries': [5]}}) -> TypeError
validate_ports doublon tcp -> ['port 22: duplicate protocol binding tcp']
```

### 7.2 Historique du rapport reviewer

- `911872a` : rapport préexistant, auteur `GedeonTch` (propriétaire/implémenteur), non indépendant ; contient 20 passés/357 non-régression (chiffres corrects) mais passe sous silence R-01/R-02/R-03/R-04 et les erreurs §5/§10/§12 ; utilise 99999 comme inconnu. **Superseded par ce rapport.**
- Ce rapport : produit par un agent différent, sur archive propre de `3f4977b`, en lecture seule sur l'implémentation. Commit à venir sur `sco-03/independent-review-01` (fast-forward depuis `911872a`, sans `--force`).

### 7.3 Checkpoints Shared Memory

- START : `e945c13f-2a13-4965-8972-58995e1f0d8b`
- STEP : `ed763d40-92d4-4c13-bc10-03f2edd0e375`
- END : consigné après le commit/push (checkpoint local, non committé sur la branche de revue).

Les checkpoints sont de la mémoire locale Shared Memory ; ils ne modifient pas le code ni les tests. Le rapport et les éventuels commits autorisés sont sur la brancher reviewer.

### 7.4 Limites de cette revue

- Une seule passe de revue, pas de révision complète du dépôt.
- Suite complète non exécutée (le rapport de livraison l'exclait aussi) ; les suites ciblées et les 4 suites de non-régression ont été exécutées.
- Aucun scan réel nmap ni labo banner ; la priorité nmap/banner est vérifiée par l'absence de consommateur et par le code, pas par un test d'intégration réel.
- Le skill `security-review` n'a pas été exécuté (rejet d'environnement déclaré par l'implémenteur) ; cette revue est technique et n'est pas une revue de sécurité formelle.
- Les comparaisons IANA/nmap sont basées sur les CSV/fichiers locaux disponibles, pas sur un crawl en ligne de tous les ports.
- Le working tree principal était sur `feature/scan-modes-01` (coordinateur) ; la revue et le livrable ont été faits depuis un worktree dédié pour éviter toute interaction.

---

*Rapport de contre-revue indépendante généré dans le cadre de la mission SCO-03-INDEPENDENT-REVIEW-01. Aucune modification de code ni de test sur la branche d'implémentation. L'acceptation finale appartient au propriétaire SentinelX.*
