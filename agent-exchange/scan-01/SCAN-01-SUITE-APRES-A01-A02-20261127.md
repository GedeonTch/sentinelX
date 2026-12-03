# SCAN-01 — Évaluation du prochain scénario après A01/A02

**Date de vérification :** 2026-11-27T10:07:25+02:00
**Environnement de référence :** LAN physique `192.168.1.0/24`
**Cible autorisée :** `192.168.1.213`
**Branche / HEAD :** `a4-arena` / `163a73ceb9d20bc295b1f7f4a27169c0081ea7a3`
**Type d'activité :** examen du plan et des ressources existantes ; aucun scan ni test exécuté dans ce rapport.

## Ordre et décision sur le prochain scénario

Le plan propriétaire ordonne le groupe UDP ainsi : A01, A02, A03, A04, puis les scénarios locaux A05–A10. A01 et A02 ont été tentés via SentinelX sur un seul port de la cible désignée ; les deux sont **BLOCKED** par le refus de privilèges raw-socket de Nmap. Les preuves sont consignées dans [SCAN-01-A01-A02-SENTINELX-192.168.1.213-20261127.md](./SCAN-01-A01-A02-SENTINELX-192.168.1.213-20261127.md).

Le prochain scénario dans l'ordre est A03. Il exige, selon le plan, une cible avec règle pare-feu DROP temporaire, un backend disponible et un snapshot. Le plan prescrit l'ajout puis la suppression de cette règle. La limite actuelle interdit toute modification du firewall : **A03 est BLOCKED, non exécuté**. A04 vient ensuite et nécessite également une règle firewall temporaire (REJECT ICMP) ; **A04 est BLOCKED, non exécuté**. Aucun essai réseau de substitution n'a été lancé : les résultats `open|filtered` antérieurs ne démontrent pas à eux seuls la précondition contrôlée DROP d'A03.

## Vérification des scénarios locaux A05–A10

- **A05 — PARTIAL déjà établi.** Le test inline sans `<runstats>` a été exécuté le 26 novembre et documenté dans [SCAN-01-A05-REASSESS-20261126.md](./SCAN-01-A05-REASSESS-20261126.md). Il établit le comportement du parseur seulement, pas le statut de complétude du pipeline ; il n'a pas été relancé.
- **A06 — NOT RUN.** Aucune fixture UDP `udp_timedout.xml` n'est présente. Le test existant `test_timeout_raises_udp_scan_failed` vérifie un timeout du sous-processus, pas un XML UDP avec `<host timedout="true">`; il ne satisfait donc pas A06.
- **A07 — NOT RUN.** Aucune fixture UDP `udp_no_ports.xml` ni cas existant d'un hôte UDP sans élément `<ports>` trouvé. `UDP_XML_EMPTY` est une racine sans hôte, cas différent.
- **A08 — NOT RUN.** Aucune fixture UDP `udp_partial.xml` ni cas UDP existant avec `numservices=2` et un port observé trouvé.
- **A09 — NOT RUN.** Aucune fixture UDP `udp_bad_scaninfo.xml` ou `udp_bad_scanjson.xml`, ni test UDP existant couvrant l'incohérence de `scaninfo`. Les tests `scaninfo` repérés concernent TCP ou Sentinel Monitor et ne constituent pas A09.
- **A10 — NOT RUN.** Aucune fixture UDP `udp_multi_host.xml` ni cas existant multi-hôtes pour le parseur UDP trouvé.

La recherche dans le dépôt n'a trouvé aucun des fichiers de fixture ci-dessus. Les ressources et résultats antérieurement recherchés dans le laboratoire sont consignés dans les rapports A05. Le plan contient le texte d'un générateur, mais aucun de ces artefacts n'a été produit ou reconstitué ; aucune fixture ne sera créée dans le cadre de cette reprise.

## Résultat opérationnel

À cet instant, aucun scénario suivant n'est exécutable avec les ressources existantes et les autorisations inchangées :

1. A03 et A04 requièrent des modifications firewall interdites.
2. A05 est déjà partiellement exercé et ne doit pas être répété sans raison technique.
3. A06–A10 ne disposent pas des fixtures UDP exactes requises ; les tests voisins ne satisfont pas leurs critères.

La campagne s'arrête donc ici sans passer au groupe B. Pas de scan, de test, de fixture, de changement de code, d'architecture, de base SQLite, de baseline ou de configuration système dans ce rapport. Aucun changement de firewall, sudoers ou capability ; aucun commit ou push.
