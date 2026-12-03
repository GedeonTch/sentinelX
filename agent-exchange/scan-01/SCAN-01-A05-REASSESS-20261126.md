# SCAN-01 — Réévaluation locale d'A05 et examen A06–A10

**Date :** 2026-11-26
**Exécution du test :** `2026-11-26T13:59:43+02:00`
**Branche / HEAD :** `a4-arena` / `163a73ceb9d20bc295b1f7f4a27169c0081ea7a3`
**Périmètre :** code de test et XML inline uniquement ; aucun accès réseau, aucune base écrite.

## 1. Réévaluation d'A05

Le rapport [SCAN-01-A05-LOCAL-20261126.md](./SCAN-01-A05-LOCAL-20261126.md) avait classé A05 `BLOCKED` parce que les fichiers générés prévus par le plan (`udp_no_runstats.xml` et `parse_fixture.py`) ne sont pas présents aux chemins cherchés. Cette conclusion ne tenait pas compte du XML inline déjà inclus dans les tests existants.

Dans [tests/test_udp_scan.py](../../tests/test_udp_scan.py) :

- `UDP_XML_ONE_OPEN` (ligne 55) est un XML bien formé avec une racine `<nmaprun>`, un hôte et un port UDP ouvert, **sans élément `<runstats>`**.
- `TestParseUdpXml.test_open_port_returns_one_finding` (ligne 123) passe cette chaîne directement à `_parse_udp_xml` et vérifie qu'un Finding pour le port 53 est produit.
- Le test est local et n'appelle ni Nmap ni la base de données.

Un autre XML UDP inline existe dans `tests/test_pipeline_integration.py`, lui aussi sans `runstats`, mais le test d'intégration n'a pas été lancé, car il met en jeu la persistance SQLite. `tests/test_scan_outcomes.py::udp_open_port_xml` contient à l'inverse `RUN_OK` et ne constitue pas un cas A05.

### Exécution locale A05

| Champ | Résultat |
|---|---|
| Objectif | Vérifier le traitement par le parseur UDP d'un XML valide sans `<runstats>`. |
| Préconditions | XML inline déjà présent dans le test ; aucune cible réseau ; aucun changement de fixture. |
| Commande exacte | `env -u LD_LIBRARY_PATH venv/bin/python -m pytest -q tests/test_udp_scan.py::TestParseUdpXml::test_open_port_returns_one_finding` |
| Heure de début rapportée | `2026-11-26T13:59:43+02:00` |
| Cible | Aucune. L'adresse incluse dans l'XML de test est une donnée de fixture et n'est pas contactée. |
| Code retour | `0` |
| stdout | `.` puis `[100%]`, `1 passed in 0.51s`. |
| stderr | Aucun stderr rapporté. |
| Observé | Le parseur accepte l'XML sans `runstats` et retourne un Finding pour le port UDP 53, selon les assertions du test. |
| Comparaison | Conforme au comportement actuel décrit en A05 (`_parse_udp_xml` ne valide pas `runstats`; un port ouvert présent peut produire un Finding). Le test ne valide pas l'état d'exécution ou le statut global d'un scan SentinelX. |
| Verdict | **PARTIAL** — la branche de parsing A05 est exercée avec une ressource existante ; l'issue de complétude du pipeline (`INCOMPLETE/FAILED` vs succès) n'est pas testée par ce test direct du parseur. |
| Limites | Aucun fichier de fixture externe ou `result.json` n'est produit ; aucune preuve de scan Nmap/SentinelX de bout en bout. |

La conclusion précédente `BLOCKED` est ainsi précisée : **le fichier standalone manque, mais le cas de parsing A05 existe et est exécutable via le test inline**. Les deux rapports précédents restent inchangés comme enregistrements de leur état au moment de leur rédaction.

## 2. Recherche des ressources A06–A10

Les scénarios suivants ont été examinés dans l'ordre après A05. Recherche effectuée dans `tests/` pour les fixtures nommées dans le plan et pour des cas UDP correspondants ; aucun fichier fixture dédié ni test UDP exact n'a été trouvé.

| Scénario | Ressource requise selon le plan | Résultat de la recherche dans les tests | Verdict |
|---|---|---|---|
| A06 | XML UDP avec `host timedout="true"` (`udp_timedout.xml`). | Aucun fichier ou test UDP portant ce cas trouvé. Les cas `timedout` existants repérés concernent le scanner TCP/Sentinel, pas le parseur UDP. | **NOT RUN** |
| A07 | Hôte UDP sans élément `<ports>` (`udp_no_ports.xml`). | Aucun fichier ou test UDP dédié trouvé. `UDP_XML_EMPTY` n'est qu'une racine vide et ne représente pas ce cas. | **NOT RUN** |
| A08 | `scaninfo numservices="2"` avec un seul port (`udp_partial.xml`). | Aucun fichier ou test UDP dédié trouvé. | **NOT RUN** |
| A09 | Comptage `scaninfo` incohérent (`udp_bad_scaninfo.xml` dans le générateur de l'annexe). | Aucun fichier ou test UDP dédié trouvé. Le texte A09 décrit ailleurs le nom `udp_bad_scanjson.xml`, tandis que le générateur de l'annexe écrit `udp_bad_scaninfo.xml`; aucun des deux noms n'existe dans `tests/`. | **NOT RUN** |
| A10 | Deux hôtes UDP et des ports ouverts (`udp_multi_host.xml`). | Aucun fichier ou test UDP multi-hôtes dédié trouvé. Les fixtures UDP de `test_udp_scan.py` n'ont qu'un hôte. | **NOT RUN** |

Les recherches n'ont pas révélé de ressource A06–A10 prête à exécuter. Comme A05 est réalisable et a été le premier scénario sélectionné, aucun de ces scénarios suivants n'a été exécuté. Aucune fixture n'a été créée ou modifiée.

## 3. État de la mission après cette réévaluation

- **A05 : PARTIAL**, test local inline exécuté avec succès pour le comportement du parseur.
- **A06–A10 : NOT RUN**, aucune ressource existante spécifique exploitable ; aucun autre scénario exécuté.
- **Groupe A : non terminé.**
- **Groupe B : non commencé.**
- Aucun scan réseau, aucune modification de code, fixture, SQLite, baseline ou configuration.
