# SCO-03-REVIEW-CORRECTIONS-01 — Rapport de corrections ciblées

## En-tête de mission

| Élément | Valeur |
|---|---|
| Repository | `GedeonTch/sentinelX` |
| Branche de départ | `sco-03/ports-kb-coverage-cleanup-01` |
| HEAD de départ | `3f4977b2aeb8ee1447f5d84cc6decd3ce019d7e8` |
| Branche de correction | `sco-03/review-corrections-01` |
| Rapport reviewer | `agent-exchange/sco-03/SCO-03-INDEPENDENT-REVIEW-01-REPORT.md` |
| Rapport de livraison actualisé | `agent-exchange/sco-03/SCO-03-PORTS-KB-COVERAGE-IMPROVEMENT-01-REPORT.md` |
| Rapport de correction | `agent-exchange/sco-03/SCO-03-REVIEW-CORRECTIONS-01-REPORT.md` |
| Date | 2026-12-25 |
| Objectif | Traiter les constats R-01 à R-08 et la précision documentaire R-10. R-09 conservé comme réservation. |

---

## 1. R-01 — Restaurer les entrées historiques (993, 995, 5432)

### Constat initial
Trois entrées présentes dans la base `b7add939` avaient été supprimées dans la livraison SCO-03 : 993/tcp (imaps), 995/tcp (pop3s), 5432/tcp (postgresql).

### Action réalisée
Restauré les trois entrées dans `knowledge/ports.json` avec exactement les valeurs historiques de `b7add939` (champs `protocol`, `service`, `common_products`, `description`).

### Fichiers concernés
- `knowledge/ports.json`

### Preuve
- `993` : `{"protocol": "tcp", "service": "imaps", "common_products": ["Dovecot"], "description": "IMAP over TLS"}`
- `995` : `{"protocol": "tcp", "service": "pop3s", "common_products": ["Dovecot"], "description": "POP3 over TLS"}`
- `5432` : `{"protocol": "tcp", "service": "postgresql", "common_products": ["PostgreSQL"], "description": "PostgreSQL database"}`
- `git diff` sur `knowledge/ports.json` : **24 insertions, 0 suppression** (ajout pur des 3 entrées).
- Nombre d'entrées : 29 (historique) + 43 (nouvelles) = **72 au total**, zéro suppression historique.
- `validate_ports()` : aucune erreur.

### Tests
`tests/test_ports_json.py` :
- `test_all_29_historical_keys_preserved`
- `test_exactly_72_entries_after_restoration`
- `test_993_imaps_preserved_exactly`
- `test_995_pop3s_preserved_exactly`
- `test_5432_postgresql_preserved_exactly`

### Limites
Aucune.

---

## 2. R-02 — Corriger la détection d'ambiguïté

### Constat initial
`lookup_port()` marquait `ambiguous=True` dès qu'il y avait plusieurs correspondances protocole/service, même quand le service était identique (ex. port 53 : `domain` sur tcp et udp → `ambiguous=True` à tort).

### Action réalisée
Dans `knowledge/ports_lookup.py::lookup_port()`, l'ambiguïté est désormais fondée sur l'ensemble des **services distincts** (`{m.service for m in matches}`), pas sur le nombre de correspondances. Plusieurs protocoles avec le même service ne sont pas ambigus.

### Fichiers concernés
- `knowledge/ports_lookup.py`

### Preuve
- `lookup_port(53)` : 2 correspondances (domain/tcp, domain/udp), `ambiguous=False`.
- `lookup_port(512)` : services {exec, biff}, `ambiguous=True`.
- `lookup_port(513)` : services {login, who}, `ambiguous=True`.
- `lookup_port(514)` : services {shell, syslog}, `ambiguous=True`.
- `lookup_port(88)` : services {kerberos}, `ambiguous=False`.

### Tests
- `test_same_service_on_tcp_and_udp_is_not_ambiguous` (port 53)
- `test_distinct_services_are_ambiguous` (ports 512, 513, 514)
- `test_explicit_protocol_never_ambiguous`

### Limites
Aucune.

---

## 3. R-03 — Valider les arguments de lookup

### Constat initial
`lookup_port()` ne validait pas ses arguments : un port non entier, hors plage, ou un protocole non supporté (`"sctp"`, `""`, `"BOTH"`, `"both"`) n'était pas rejeté avec le contrat attendu.

### Action réalisée
Ajout d'un contrat d'entrée en début de `lookup_port()` :
- `port` : entier strict (`bool` exclu), plage 1–65535 → `TypeError` si mauvais type, `ValueError` si hors plage.
- `protocol` : `None`, `"tcp"`, `"udp"` uniquement → `TypeError` si mauvais type, `ValueError` si valeur non supportée.
- Une entrée utilisateur invalide est distincte d'un port connu sans binding pour le protocole demandé (ex. 161/tcp → `found=True, matches=[]`, pas d'erreur).

### Fichiers concernés
- `knowledge/ports_lookup.py`

### Preuve
- `lookup_port(True)`, `lookup_port("22")`, `lookup_port(3.5)` → `TypeError`.
- `lookup_port(0)`, `lookup_port(65536)`, `lookup_port(-1)` → `ValueError`.
- `lookup_port(22, "sctp")`, `lookup_port(22, "")`, `lookup_port(22, "BOTH")`, `lookup_port(22, "both")` → `ValueError`.
- `lookup_port(22, 123)` → `TypeError`.
- `lookup_port(161, "tcp")` → `found=True, matches=[]` (port connu, aucun binding tcp).

### Tests
- `test_lookup_out_of_range_port_is_rejected`
- `test_lookup_invalid_port_type_is_rejected`
- `test_lookup_invalid_protocol_is_rejected`

### Limites
Aucune.

---

## 4. R-04 — Sécuriser la validation du nouveau format

### Constat initial
`_flatten_entry()` pouvait laisser remonter une `TypeError` brute (`dict(5)` sur `entries: [5]`). `build_index()` et `validate_ports()` ne gardaient pas `ports` non dictionnaire.

### Action réalisée
- `_flatten_entry()` : chaque élément de `entries` est vérifié comme dictionnaire ; les types incorrects sont rejetés avec `PortsJsonError`.
- `build_index()` : rejette explicitement `ports` non dictionnaire avec `PortsJsonError`.
- `validate_ports()` : retourne une erreur exploitable (pas de plantage) pour `ports` non dictionnaire.
- Jamais de `TypeError`/`ValueError` brute pour une structure JSON malformée.

### Fichiers concernés
- `knowledge/ports_lookup.py`

### Preuve
- `entries: ["not-an-object"]` → `PortsJsonError` / erreur de validation.
- `entries: [5]` → `PortsJsonError` / erreur de validation.
- Dictionnaire vide, champs manquants, protocole invalide, doublons, ports hors plage → erreurs exploitables.
- `validate_ports([1,2,3])` → `['ports must be an object, got list']`.

### Tests
- `test_entries_not_a_list_of_objects_is_rejected`
- `test_entries_containing_non_dict_is_rejected`
- `test_build_index_rejects_entries_containing_non_dict`
- `test_missing_required_field_is_rejected`
- `test_duplicate_port_protocol_binding_is_rejected`
- `test_invalid_protocol_in_entry_is_rejected`
- `test_port_out_of_range_is_rejected`

### Limites
Aucune.

---

## 5. R-05 — Compléter les tests

### Constat initial
`tests/test_ports_json.py` ne couvrait pas les défauts R-01 à R-04 (pas de régression possible).

### Action réalisée
Ajout de 19 nouveaux tests (20 → 39 tests au total), sans diminuer les assertions existantes :
1. Préservation des 29 clés historiques.
2. Préservation exacte des trois entrées 993, 995, 5432.
3. Ambiguïté sur services identiques (53 → non ambigu) et distincts (512/513/514 → ambigu).
4. Ports valides inconnus (59999) et ports invalides (0, 65536, -1).
5. Protocoles invalides ("sctp", "", "BOTH", "both") et mauvais types.
6. Entrées `entries` malformées (`["not-an-object"]`, `[5]`).
7. Validation des champs manquants, doublons, ports hors plage.
8. Compatibilité du format legacy et du format `entries`.

### Fichiers concernés
- `tests/test_ports_json.py`

### Preuve
- 39 tests passés, 0 échec.
- Les tests reproduisent les défauts R-01 à R-04 et empêchent leur réapparition.

### Limites
Aucune.

---

## 6. R-06 à R-08 — Rapport de livraison actualisé

### Constat initial
Le rapport de livraison contenait des compteurs obsolètes (69 entrées, +40, liste UDP-only incluant 514, total 377 tests) et une historique Git incomplète.

### Action réalisée
Actualisation de `SCO-03-PORTS-KB-COVERAGE-IMPROVEMENT-01-REPORT.md` :

- **§2, §3, §4 — Comptage :** 29 anciennes entrées ; 43 ajouts (40 couverture générale + 3 ports 512–514 obligatoires) ; 0 suppression ; 72 entrées finales.
- **§5 — UDP-only :** liste exacte `123, 137, 138, 161, 162, 1194, 4500` (514/udp exclu, entrée multi-protocole).
- **§10 — Tests :** tests dédiés (39) ; quatre suites de non-régression (357) ; total combiné après corrections (396). Compteur initial (377) conservé comme référence.
- **§12 — Git :** commit source `9e7106d` ; replay propre `bbc54d4` ; rapport `ac34964` ; HEAD propre initial `3f4977b` ; branche de correction `sco-03/review-corrections-01` et ses nouveaux commits. `3f4977b` n'est pas présenté comme HEAD final.

### Fichiers concernés
- `agent-exchange/sco-03/SCO-03-PORTS-KB-COVERAGE-IMPROVEMENT-01-REPORT.md`

### Preuve
- Rapport actualisé et relu ; cohérent avec l'état réel du code et des tests.

### Limites
Aucune.

---

## 7. R-10 — Préciser les sources

### Constat initial
Le rapport présentait les correspondances sans distinguer clairement IANA des sources de facto (nmap-services / éditeurs), et ne précisait pas le cas des ports sans enregistrement IANA.

### Action réalisée
Dans `SCO-03-PORTS-KB-COVERAGE-IMPROVEMENT-01-REPORT.md` §7 :
- Distinction IANA (affectations officiellement enregistrées) vs nmap-services/documentation éditeur (services et ports alternatifs/de facto).
- Précision du cas 5800, 6667, 9042 : leur absence de l'enregistrement IANA ne signifie pas qu'ils sont des associations inventées ou inutilisables (services de facto établis).
- Toutes les correspondances ne sont pas présentées comme des affectations IANA.

### Fichiers concernés
- `agent-exchange/sco-03/SCO-03-PORTS-KB-COVERAGE-IMPROVEMENT-01-REPORT.md`

### Limites
Aucune.

---

## 8. R-09 — Réservation conservée

### Constat initial
Aucun consommateur de production n'utilise actuellement `knowledge/ports.json` ou `knowledge/ports_lookup.py`.

### Action réalisée
**Aucune intégration dans le pipeline de production.** Aucune modification de `cli.py`, `detect/`, `core/`, les scanners ou le pipeline de détection. L'intégration éventuelle fera l'objet d'une mission distincte, avec autorisation propriétaire.

### Limites
`knowledge/ports_lookup.py` fournit le contrat de lookup, mais le pipeline n'est pas branché dessus.

---

## 9. Validation et tests

| Suite | Résultat |
|---|---|
| `tests/test_ports_json.py` | **39 passed** |
| `tests/test_service_detection.py` | passé (dans les 357) |
| `tests/test_tcp_scan.py` | passé (dans les 357) |
| `tests/test_udp_scan.py` | passé (dans les 357) |
| `tests/test_knowledge_base.py` | passé (dans les 357) |
| Quatre suites de non-régression | **357 passed**, 0 échec |
| **Total combiné** | **396 passed** |
| `git diff --check` | propre |

Exécution isolée (`HOME` temporaire, `umask 022`, `venv/bin/python -m pytest --tb=short -q`). Aucun scan Nmap réel, aucun `sudo`.

---

## 10. Résumé des fichiers modifiés

| Fichier | Action |
|---|---|
| `knowledge/ports.json` | + 3 entrées historiques (993/imaps, 995/pop3s, 5432/postgresql) ; 72 entrées totales |
| `knowledge/ports_lookup.py` | Ambiguïté sur services distincts ; validation arguments lookup ; sécurisation validation JSON |
| `tests/test_ports_json.py` | + 19 tests (39 totaux) couvrant R-01 à R-05 |
| `agent-exchange/sco-03/SCO-03-PORTS-KB-COVERAGE-IMPROVEMENT-01-REPORT.md` | Actualisé (R-06 à R-10) |
| `agent-exchange/sco-03/SCO-03-REVIEW-CORRECTIONS-01-REPORT.md` | Créé (ce rapport) |

Aucune modification de `cli.py`, `detect/`, `core/`, des scanners, du pipeline de détection, du scoring, des CVE ou du modèle `Finding` (réservation R-09).
