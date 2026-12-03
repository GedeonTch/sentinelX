# SCAN-01 — Bilan des scénarios INV et A–H

**Rapport assemblé le :** `2026-11-27` (relevé de contrôle final : `10:31:03+02:00`)

**Plan de référence :** [SCAN-01-OWNER-VALIDATION-PLAN.md](./SCAN-01-OWNER-VALIDATION-PLAN.md)

**Environnement terrain de référence :** LAN physique `192.168.1.0/24`

**Cible physique déjà sélectionnée :** `192.168.1.213`

**Branche / HEAD au relevé :** `a4-arena` / `163a73ceb9d20bc295b1f7f4a27169c0081ea7a3`

## 1. Portée et interprétation

Le plan contient **79 scénarios** : INV-01–08 (8), A01–A10 (10), B01–B10 (10), C01–C12 (12), D01–D07 (7), E01–E07 (7), F01–F08 (8), G01–G11 (11) et H01–H06 (6).

Les résultats sont séparés entre le LAN physique, les tests locaux déterministes et les cas qui n'ont pas été testés. Aucun nouveau scan réseau n'a été exécuté pour établir ce bilan. Les tests A03–A10, B, C, G et H signalés « locaux » sont des contrôles XML, des faux Nmap, des simulations du pipeline ou des bases SQLite temporaires ; ils ne valent pas validation terrain.

**PASS** signifie que le critère du scénario a été vérifié dans le périmètre indiqué ; cela ne signifie pas que tout le groupe est accepté. **FAIL** signifie que le comportement observé ne satisfait pas la cible du plan. **PARTIAL** indique une couverture locale, partielle ou insuffisamment probante. **BLOCKED** signifie qu'une précondition ou une limite explicite interdit l'essai. **NOT RUN** signifie qu'aucun essai du scénario n'a été réalisé. Les verdicts ne remplacent pas la décision finale du propriétaire.

Les rapports historiques et leurs preuves ne sont pas réécrits :

- [SCAN-01-REPRISE-192.168.1.0-20261127.md](./SCAN-01-REPRISE-192.168.1.0-20261127.md)
- [SCAN-01-ARP-DISCOVERY-192.168.1.0-20261127.md](./SCAN-01-ARP-DISCOVERY-192.168.1.0-20261127.md)
- [SCAN-01-UDP-DISCOVERY-192.168.1.213-20261127.md](./SCAN-01-UDP-DISCOVERY-192.168.1.213-20261127.md)
- [SCAN-01-A01-A02-SENTINELX-192.168.1.213-20261127.md](./SCAN-01-A01-A02-SENTINELX-192.168.1.213-20261127.md)
- [SCAN-01-A05-REASSESS-20261126.md](./SCAN-01-A05-REASSESS-20261126.md)
- [SCAN-01-PRIVILEGE-FIREWALL-REVIEW.md](./SCAN-01-PRIVILEGE-FIREWALL-REVIEW.md)

## 2. Environnement observé et limites terrain

Le relevé réseau du 2026-11-27 a observé Ubuntu sur l'hôte physique, `enp0s25` UP avec `192.168.1.126/24`, route par défaut via `192.168.1.1`, et un ping ponctuel réussi vers cette passerelle. Le relevé suivant a également identifié `enp0s25` comme interface connectée au réseau de référence. L'adresse `192.168.1.213` a été sélectionnée à partir des découvertes antérieures ; les rapports de découverte conservent les commandes et résultats.

Les tentatives A01/A02 par SentinelX non-root ont réellement échoué avant d'obtenir un XML : Nmap a retourné « You requested a scan type which requires root privileges ». Aucun contournement n'a été tenté. A03/A04 ne peuvent pas reproduire leurs conditions contrôlées sans règle de pare-feu, modification exclue par les limites de mission.

**Aucun scan massif, aucune nouvelle cible, aucune modification firewall et aucun test intrusif** ne sont inclus dans le présent bilan. Les observations du réseau `192.168.3.0/24` restent séparées dans leur rapport historique et ne sont pas fusionnées ici.

## 3. Registre des preuves et commandes

| Réf. | Commande / preuve | Résultat conservé |
|---|---|---|
| E1 | Relevé environnemental : `ip -br addr`, `ip route`, `nmcli device status`, détection de virtualisation et ping ponctuel de la passerelle ; détails dans le rapport de reprise ci-dessus. | Ubuntu hôte physique observé ; `enp0s25`, `192.168.1.126/24`, route via `192.168.1.1`. Le ping de passerelle a retourné 0. |
| E2 | `env -u LD_LIBRARY_PATH venv/bin/python -m pytest -q tests/test_tcp_scan.py tests/test_udp_scan.py tests/test_scan_outcomes.py` | Code 0 ; 194 tests passés. Tests locaux, Nmap simulé ou entrées contrôlées selon le test. |
| E3 | `env -u LD_LIBRARY_PATH venv/bin/python -m pytest -q tests/test_verify.py tests/test_service_detection.py tests/test_device_fingerprint.py tests/test_misconfig_detection.py tests/test_cli_coherence.py tests/test_scan_confirmations.py` | Code 0 ; 254 tests passés. Bases temporaires/mocks selon le test. |
| E4 | `env -u LD_LIBRARY_PATH venv/bin/python -m pytest -q tests/test_pipeline_integration.py::test_a4_pipeline_persists_real_findings_and_closes_session` | Code 0 ; 1 test passé ; Nmap simulé, SQLite temporaire. |
| E5 | Harness XML UDP, `detect.udp_scan` appelé avec `_run_nmap_udp` remplacé ; A05–A10 ont aussi été passés par le pipeline avec Nmap simulé et SQLite temporaire. | Les résultats sont résumés dans les lignes A03–A10. Le texte exact du heredoc initial ainsi que les flux stdout/stderr individuels ne sont pas conservés dans le contexte transféré ; ils ne sont pas reconstitués ici. |
| E6 | Simulations VERIFY avec entrées locales/mock et bases SQLite temporaires. La suite E3 a aussi été exécutée. | Résultats B01–B10 résumés ci-dessous. Le transcript brut par scénario n'a pas été conservé ; ne pas les confondre avec des vérifications terrain. |
| E7 | Faux Nmap local : journalisation des arguments et retour non nul avec XML valide. | H03/H04 ; aucun Nmap réel ni trafic réseau. Le détail du script temporaire et les sorties individuelles ne sont pas conservés. |
| E8 | Appels locaux aux parseurs TCP/à la découverte IPv4 avec entrées XML contrôlées. | G01–G06 ; résultats résumés ci-dessous. Les scripts ad hoc initiaux et leurs flux bruts ne sont pas conservés. |
| E9 | Contrôles supplémentaires exécutés pendant la rédaction : C12, G08, G10 et G11. | Commandes, sorties et limites détaillées en annexe. Code retour du harness : 0 pour chacun ; aucun appel réseau. |

**Limite de provenance :** les résultats de suites pytest possèdent leur commande et leur résultat agrégé E2–E4. Pour certaines simulations ad hoc déjà exécutées avant le transfert de contexte (E5–E8), ni le heredoc exact ni stdout/stderr bruts n'ont été préservés. Les comportements résumés sont rapportés comme observations antérieures, avec cette limite explicite ; ils ne sont pas présentés comme une transcription complète.

## 4. Matrice des 79 scénarios

`RC` désigne le code retour du test/harness s'il est conservé. `n/c` signifie que le code retour ou le transcript individuel n'a pas été conservé ; ce n'est pas un succès supposé. Pour les scénarios non lancés, aucune commande n'a été exécutée.

### INV — Inventaire préalable

| ID | Préconditions / cible | Commande et observation (attendu → observé ; RC) | Verdict |
|---|---|---|---|
| INV-01 | Kali sur réseau Host-only/Internal. | E1 observe l'hôte Ubuntu physique sur le LAN Ethernet, pas une Kali ; identité réseau de Kali non recueillie. | **PARTIAL** |
| INV-02 | Accès console/SSH à une cible physique unique. | Non exécutée ; OS/nom de `.213` non vérifiés sur la cible. RC : n/a. | **NOT RUN** |
| INV-03 | Vérifier les outils et versions sur Kali. | E1 et rapports d'environnement ; Nmap 7.94SVN a été vérifié dans l'environnement local, mais inventaire complet des outils de Kali non réalisé. | **PARTIAL** |
| INV-04 | Inventaire `ss -lntup` sur la cible. | Pas d'accès `ss` à la cible ; les découvertes UDP antérieures ne sont pas un inventaire de listeners. | **PARTIAL** |
| INV-05 | Capacités nécessaires aux scans `-sS`, `-sU`, `-O`. | Commandes SentinelX A01/A02 du rapport dédié ; Nmap refuse les raw sockets, processus Python code 1 pour chaque essai. | **PARTIAL** |
| INV-06 | Règles pare-feu et capacité à les modifier. | Examen antérieur en lecture seule consigné dans le rapport privilèges/firewall ; aucun état complet du pare-feu de la cible ni aucune règle modifiée. | **PARTIAL** |
| INV-07 | Inventaire VirtualBox, aucune interface Bridged. | Non exécutée ; cette campagne utilise l'hôte physique et exclut les VM comme cibles. RC : n/a. | **NOT RUN** |
| INV-08 | Snapshots des VM et état initial des services. | Non exécutée ; pas de VM utilisée dans la campagne physique. RC : n/a. | **NOT RUN** |

### A — UDP

| ID | Préconditions / cible | Commande et observation (attendu → observé ; RC) | Verdict |
|---|---|---|---|
| A01 | Service UDP répondant, `192.168.1.213:137/udp`. | Commande exacte et stdout/stderr dans le rapport A01/A02 ; le processus non-root échoue sur les raw sockets, aucun XML/Finding SentinelX ; Python 1, Nmap 1. | **BLOCKED** |
| A02 | UDP fermé avec ICMP port-unreachable, `192.168.1.213:161/udp`. | Commande exacte et stdout/stderr dans le rapport A01/A02 ; même refus de privilèges, donc aucun état CLOSED établi par SentinelX ; Python 1, Nmap 1. | **BLOCKED** |
| A03 | UDP silencieux contrôlé par DROP, une cible. | Pas de règle pare-feu autorisée. E5 teste seulement une entrée XML `open|filtered` : le parseur ne retourne pas de Finding ouvert. Pas de preuve réseau ; RC brut n/c. | **PARTIAL** |
| A04 | Rejet UDP par ICMP filtré, une cible. | Pas de règle pare-feu autorisée. E5 teste seulement une entrée XML `filtered` : le parseur ne retourne pas de Finding ouvert. Pas de preuve réseau ; RC brut n/c. | **PARTIAL** |
| A05 | XML UDP valide sans `<runstats>`. | E5 ; pipeline simulé a indiqué `SUCCESS` et outcome UDP `completed`, alors que la cible du plan demande `INCOMPLETE/FAILED`. XML local, aucun réseau ; RC/transcript brut n/c. | **FAIL** |
| A06 | XML UDP avec hôte `timedout`. | E5 ; pipeline simulé a indiqué `SUCCESS`/`completed` au lieu de TIMEOUT/FAILED. Entrée locale ; RC/transcript brut n/c. | **FAIL** |
| A07 | XML UDP avec hôte sans `<ports>`. | E5 ; pipeline simulé a indiqué `SUCCESS`/`completed` au lieu de INCOMPLETE. Entrée locale ; RC/transcript brut n/c. | **FAIL** |
| A08 | XML UDP planifiant deux services mais n'en rapportant qu'un. | E5 ; pipeline simulé a indiqué `SUCCESS`/`completed` malgré la table partielle. Entrée locale ; RC/transcript brut n/c. | **FAIL** |
| A09 | `scaninfo` incohérent avec ports/états. | E5 ; pipeline simulé a indiqué `SUCCESS`/`completed` au lieu de rejeter l'incohérence. Entrée locale ; RC/transcript brut n/c. | **FAIL** |
| A10 | XML UDP multi-hôtes ; cible attendue `.10`. | E5 ; le pipeline a persisté un Finding supplémentaire pour `192.0.2.11` alors que la découverte simulée ne contenait que `192.0.2.10`. L'attribution par adresse existe, mais le pipeline a accepté un hôte hors de la découverte ; RC/transcript brut n/c. | **PARTIAL** |

### B — VERIFY

| ID | Préconditions / cible | Commande et observation (attendu → observé ; RC) | Verdict |
|---|---|---|---|
| B01 | Finding UDP initial puis port toujours ouvert. | E6 ; simulation temporaire : Finding reste OPEN, VERIFY SUCCESS. Conforme au cas local ; pas une cible terrain. RC brut n/c. | **PASS** |
| B02 | Finding UDP initial puis `open|filtered`. | E6 ; `udp_scan` rend `[]`, VERIFY SUCCESS et ancien Finding VERIFIED ; le plan exige PARTIAL et maintien OPEN. RC brut n/c. | **FAIL** |
| B03 | UDP explicitement fermé avec ICMP port-unreachable. | E6 ; le Finding devient VERIFIED, mais le chemin `[]` est identique à B02 et ne prouve pas que CLOSED a été distingué. RC brut n/c. | **PARTIAL** |
| B04 | Timeout du scan de contrôle UDP. | E6 / tests locaux : timeout → FAILED, Finding OPEN conservé. Simulation, pas attente réseau. RC du groupe E3 : 0 ; transcript individuel n/c. | **PASS** |
| B05 | Port TCP devient filtré. | E3 : cas local VERIFY filtré → PARTIAL, Finding conservé OPEN. Aucune règle réelle ajoutée. Code du groupe : 0. | **PASS** |
| B06 | Port TCP explicitement fermé. | E3 : cas local VERIFY CLOSED → SUCCESS et Finding VERIFIED. Aucune cible terrain. Code du groupe : 0. | **PASS** |
| B07 | Version SSH change ; recalcul des CVE/risque attendu. | E6 ; la version fraîche coexiste avec les anciennes CVE/sévérité/métadonnées. Le comportement observé ne réalise pas la réévaluation attendue ; RC brut n/c. | **FAIL** |
| B08 | Service devient inconnu ou change de nom sur le même port. | E6 ; ancien Finding devient VERIFIED et un nouveau Finding OPEN est créé, au lieu de conserver l'identité stable prévue. RC brut n/c. | **FAIL** |
| B09 | Nouvelle version ne correspondant plus à l'ancienne CVE. | E6 ; l'ancienne CVE/sévérité restent attachées malgré la version fraîche. Cible non satisfaite ; RC brut n/c. | **FAIL** |
| B10 | Finding de misconfiguration SNMP UDP 161. | E6 ; le cas positif simulé reste présent. Les chemins CLOSED/`open|filtered` et la preuve stricte COMPLETE+CLOSED ne sont pas validés. RC brut n/c. | **PARTIAL** |

### C — TCP

| ID | Préconditions / cible | Commande et observation (attendu → observé ; RC) | Verdict |
|---|---|---|---|
| C01 | Port TCP ouvert sur cible contrôlée. | E2 teste le parsing local OPEN ; aucun nouveau port physique TCP n'a été vérifié. Code du groupe : 0 (194 tests). | **PARTIAL** |
| C02 | Port TCP fermé, sans DROP. | E2 teste le parsing/état CLOSED local ; aucune validation terrain. Code du groupe : 0. | **PARTIAL** |
| C03 | Port TCP filtré. | E2 teste le parsing/état FILTERED local ; aucune règle firewall réelle. Code du groupe : 0. | **PARTIAL** |
| C04 | Fixture `open|filtered`. | E2 couvre l'état/parser local ; le pipeline ne conserve pas nécessairement cet état comme résultat distinct. Aucun test terrain. Code du groupe : 0. | **PARTIAL** |
| C05 | TCP XML sans `<runstats>`. | E2 ; scanner TCP rejette le XML incomplet (`TcpScanFailed`) comme attendu. Code du groupe : 0. | **PASS** |
| C06 | Hôte TCP `timedout`. | E2 ; le scanner rejette l'hôte expiré sans le traiter comme un résultat complet. Code du groupe : 0. | **PASS** |
| C07 | Table TCP partielle. | E2 ; validation de complétude refuse la table partielle. Code du groupe : 0. | **PASS** |
| C08 | XML inclut un port non planifié. | E2 couvre des contrôles parser/compatibilité, mais pas la garantie de bout en bout que le pipeline refuse tout port hors plan ; preuve insuffisante. Code du groupe : 0. | **PARTIAL** |
| C09 | Ports regroupés dans `<extraports>`. | E2 vérifie des états regroupés localement ; le statut reste partiel car les états ne sont pas prouvés conservés dans un résultat pipeline terrain. Code du groupe : 0. | **PARTIAL** |
| C10 | `portid="x"`. | E8 ; la conversion lève une `ValueError` non capturée au lieu d'une erreur typée limitée à l'hôte. RC/transcript ad hoc n/c. | **FAIL** |
| C11 | Adresse XML différente de la cible demandée. | E8 ; le Finding est attribué à l'adresse XML différente (`192.0.2.99`) au lieu d'être refusé/attribué à la cible demandée. RC/transcript ad hoc n/c. | **FAIL** |
| C12 | XML TCP avec deux hôtes. | E9 ; parsing local produit deux Findings correctement attribués, `.10:22` et `.11:80`, et états `22=open`, `80=open`. Le pipeline/découverte n'a pas été exercé pour ce contrôle. Harness 0. | **PARTIAL** |

### D — Détection service/version

| ID | Préconditions / cible | Commande et observation (attendu → observé ; RC) | Verdict |
|---|---|---|---|
| D01 | Service réel connu, version identifiable. | E3 teste des fonctions d'identification/enrichissement ; aucun service TCP réel observé sur une cible de campagne. Code du groupe : 0. | **PARTIAL** |
| D02 | Service connu sans version. | E3 tests locaux ; absence de version terrain non établie. Code du groupe : 0. | **PARTIAL** |
| D03 | Bannière masquée/service inconnu. | E3 tests locaux ; aucun serveur silencieux réel utilisé. Code du groupe : 0. | **PARTIAL** |
| D04 | Réponse de version lente, délai borné. | Non exécuté ; aucun serveur `slow` ou cible de laboratoire préparé. RC : n/a. | **NOT RUN** |
| D05 | Service change de version sur la même cible/port. | Non exécuté en scan TCP de service ; B07 est une simulation VERIFY distincte. RC : n/a. | **NOT RUN** |
| D06 | Même numéro TCP et UDP, protocole conservé partout. | E3/E8 montre une collision de misconfiguration possible ; les deux scans réseau TCP/UDP correspondants n'ont pas été exécutés. | **PARTIAL** |
| D07 | Mesurer Nmap UDP avec et sans `-sV`. | **BLOCKED** par la précondition de scan UDP privilégié non satisfaite ; pas de comparaison de durée/XML lancée. | **BLOCKED** |

### E — OS detection

| ID | Préconditions / cible | Commande et observation (attendu → observé ; RC) | Verdict |
|---|---|---|---|
| E01 | Cible avec au moins un port TCP ouvert et un fermé. | Aucun scan `-O` sur cible ; conditions TCP non établies et privilèges raw-socket non résolus. | **BLOCKED** |
| E02 | Hôte entièrement filtré. | Requiert DROP global ou équivalent sur la cible ; aucune règle firewall autorisée. | **BLOCKED** |
| E03 | Aucun port fermé, conditions contrôlées par firewall. | Requiert une modification de firewall interdite ; pas de scan `-O`. | **BLOCKED** |
| E04 | Fingerprint incertain/near-match. | Pas de cible OS de laboratoire ni scan `-O` privilégié. | **BLOCKED** |
| E05 | Timeout OS simulé. | E3, test local de timeout/failure OS ; l'hôte est conservé sans inventer d'OS. Code du groupe : 0. | **PASS** |
| E06 | TCP réussi et OS en échec. | E3 exerce une simulation locale de l'échec OS ; pas de capture TCP terrain ni pipeline physique correspondant. Code du groupe : 0. | **PARTIAL** |
| E07 | Réexécution OS indépendante. | Pas de commande CLI OS-only et privilèges Nmap non résolus ; aucun harnais séparé exécuté. | **BLOCKED** |

### F — Timeouts et interruptions

| ID | Préconditions / cible | Commande et observation (attendu → observé ; RC) | Verdict |
|---|---|---|---|
| F01 | Timeout de processus TCP simulé. | E2 ; cas local timeout TCP échoue explicitement, sans Finding fabriqué. Code du groupe : 0. | **PASS** |
| F02 | Timeout de processus UDP simulé. | E2 ; cas local timeout UDP produit l'échec prévu, pas un succès vide. Code du groupe : 0. | **PASS** |
| F03 | Option Nmap `--host-timeout` et XML réel. | Pas de commande Nmap réelle supplémentaire ; contexte terrain/privilèges et cible filtrée contrôlée manquants. | **BLOCKED** |
| F04 | SIGINT/Ctrl+C, conservation des résultats partiels. | E2/E3 simulent les interruptions et outcomes ; le processus Nmap réel et son arrêt enfant n'ont pas été vérifiés. | **PARTIAL** |
| F05 | Échec d'un hôte, poursuite sur un second. | E2 et E4 exercent le pipeline avec Nmap simulé/temp DB ; pas deux hôtes physiques scannés. Code E2 : 0 ; E4 : 0. | **PASS** |
| F06 | Nmap absent/erreur de lancement. | E2 teste le chemin Nmap manquant/erreur locale ; échec explicite, aucun résultat de scan inventé. Code du groupe : 0. | **PASS** |
| F07 | Code Nmap non nul avec XML valide. | E7 : faux Nmap retourne un code non nul avec XML, les scanners le rejettent. Pas de Nmap réel ; détail stdout brut non conservé. | **PASS** |
| F08 | XML partiel au moment d'un timeout. | E2 couvre le timeout sans attente longue ; le traitement/perte de stdout réellement partiel n'a pas été démontré. | **PARTIAL** |

### G — Validation et intégrité

| ID | Préconditions / cible | Commande et observation (attendu → observé ; RC) | Verdict |
|---|---|---|---|
| G01 | XML TCP `portid="x"`. | E8 ; `ValueError` non capturée, pas d'erreur typée par hôte. RC/transcript ad hoc n/c. | **FAIL** |
| G02 | XML TCP port 0. | E8 ; parser accepte le port 0, alors que le plan exige 1–65535. RC/transcript ad hoc n/c. | **FAIL** |
| G03 | XML TCP port 70000. | E8 ; parser accepte une valeur supérieure à 65535. RC/transcript ad hoc n/c. | **FAIL** |
| G04 | Adresse XML différente. | E8 ; parser produit un Finding attribué à l'adresse XML au lieu de la cible attendue. RC/transcript ad hoc n/c. | **FAIL** |
| G05 | IPv4 nominal en scan TCP réel. | E2 vérifie des chemins IPv4 locaux, mais aucun scan TCP réel n'a validé la référence terrain. Code du groupe : 0. | **PARTIAL** |
| G06 | IPv6 si autorisé dans le périmètre. | E8 ; la découverte XML IPv6 seule ne retourne pas d'hôte IPv4. Décision de périmètre IPv6 non prise. | **PARTIAL** |
| G07 | Hostname et CIDR via CLI/découverte. | Non exécuté avec un faux Nmap journalisant les deux formes. RC : n/a. | **NOT RUN** |
| G08 | `--target` commence par `-`, aucun réseau. | E9 ; Click accepte `-sV`, et le constructeur TCP place `-sV` à la fin de l'argv Nmap sans terminateur d'options. Nmap a été mocké ; CLI/harness 0. | **FAIL** |
| G09 | Collision protocole dans les misconfigurations. | E8/E3 ; une observation TCP sur le port 161 peut produire une preuve `snmp_exposed` disant `161/udp`. Le protocole n'est pas correctement isolé. | **FAIL** |
| G10 | UTF-8 et octet invalide sous locales C/C.UTF-8. | E9 ; UTF-8 `café` retourné intact ; octet `0xff` donne une erreur explicite « output unreadable » et `None`, sans corruption silencieuse. Harness 0. Contrat de décodage robuste complet non démontré. | **PARTIAL** |
| G11 (optionnel) | Deux processus écrivent la même session SQLite. | E9 ; 2 processus ont chacun effectué 20 `save_scan_outcome` dans une DB temporaire ; 40 écritures réussies, 2 lignes finales, aucun verrou/erreur. Ce n'est pas une course complète de `findings rescan`. Harness 0. | **PARTIAL** |

### H — Automatisation et faux exécutables

| ID | Préconditions / cible | Commande et observation (attendu → observé ; RC) | Verdict |
|---|---|---|---|
| H01 | Suites existantes, aucun réseau. | E2 exactement ; 194 passed, code 0. | **PASS** |
| H02 | Générateur de fixtures et validation des fichiers générés. | Aucun générateur `make_fixtures.py` n'a été exécuté ; fixtures temporaires des tests précédents ont été nettoyées. Certaines entrées inline existent, mais le critère de génération/hash n'est pas satisfait. | **PARTIAL** |
| H03 | Faux Nmap journalise argv. | E7 ; argv journalisé par faux exécutable local ; aucun Nmap réel. Transcript et code individuels non conservés. | **PASS** |
| H04 | Faux Nmap rc ≠ 0 et XML valide. | E7 ; rc non nul rejeté malgré XML fourni. Aucun réseau ; sortie brute individuelle non conservée. | **PASS** |
| H05 | Simulation instantanée du timeout. | E2 couvre les chemins TimeoutExpired TCP/UDP sans attendre le délai réel ; code du groupe : 0. | **PASS** |
| H06 | Collision TCP/UDP et seuils OS. | E3/E8 ; la collision `161/tcp`→preuve `161/udp` et les mappings accuracy 90→PROBABLE, 60→POSSIBLE ont été observés localement. Pas de scan terrain ; les écarts produits restent à corriger/décider. | **PASS** |

## 5. Décompte vérifié

Les comptes sont calculés sur les 79 lignes de la matrice ci-dessus :

| Verdict | Nombre |
|---|---:|
| PASS | 18 |
| FAIL | 17 |
| PARTIAL | 29 |
| BLOCKED | 9 |
| NOT RUN | 6 |
| **Total** | **79** |

Il y a **35 scénarios exécutés** au sens strict des verdicts PASS + FAIL ; 29 sont partiels, 9 bloqués et 6 non exécutés. Ne pas additionner PARTIAL aux essais complets ni présenter les PASS locaux comme une réception terrain.

## 6. Commandes et sorties des vérifications complémentaires E9

Les commandes ci-dessous ont exécuté du code local seulement. Les XML utilisent des adresses de documentation `192.0.2.0/24`. Les appels au pipeline, subprocess ou Nmap étaient simulés lorsque précisé ; aucun trafic réseau n'a été généré.

### C12 — parser TCP multi-hôtes

Commande exécutée :

```bash
env -u LD_LIBRARY_PATH venv/bin/python - <<'PY'
import json
from detect.tcp_scan import _parse_tcp_xml_with_states
xml='''<nmaprun><scaninfo type="connect" protocol="tcp" numservices="2" services="22,80"/><host><status state="up"/><address addr="192.0.2.10" addrtype="ipv4"/><ports><port protocol="tcp" portid="22"><state state="open"/></port></ports></host><host><status state="up"/><address addr="192.0.2.11" addrtype="ipv4"/><ports><port protocol="tcp" portid="80"><state state="open"/></port></ports></host><runstats><finished exit="success"/></runstats></nmaprun>'''
findings,states=_parse_tcp_xml_with_states(xml,"192.0.2.10","scan01-c12")
print(json.dumps({"scenario":"C12","return_code":0,"findings":[{"ip":f.target_ip,"port":f.target_port} for f in findings],"states":states},indent=2))
PY
```

Sortie observée : code 0 ; Findings `.10:22` et `.11:80`; états `22=open`, `80=open`. stderr : aucun rapporté. Ce test n'exerce ni la découverte ni la persistance du pipeline.

### G08 — cible commençant par un tiret

Commande exécutée avec `_run_pipeline`, `_render_scan_summary` et le runner Nmap remplacés par des doubles locaux :

```bash
env -u LD_LIBRARY_PATH venv/bin/python - <<'PY'
import json, subprocess
from unittest.mock import patch
import cli
from typer.testing import CliRunner
from detect.tcp_scan import _run_nmap_tcp
seen={}
def fake_pipeline(target, profile, session, auto_confirm, result):
    seen["cli_target"]=target
    return []
runner=CliRunner()
with patch.object(cli,"_run_pipeline",side_effect=fake_pipeline), patch.object(cli,"_render_scan_summary",return_value=None):
    result=runner.invoke(cli.app,["scan","--target=-sV","--yes"])
xml='<nmaprun><scaninfo type="connect" protocol="tcp" numservices="1" services="22"/><host><status state="up"/><address addr="192.0.2.10" addrtype="ipv4"/><ports><port protocol="tcp" portid="22"><state state="open"/></port></ports></host><runstats><finished exit="success"/></runstats></nmaprun>'
with patch("detect.tcp_scan.run_process",return_value=subprocess.CompletedProcess(["nmap"],0,xml,"")) as fake_run:
    _run_nmap_tcp("-sV","normal","22")
print(json.dumps({"cli_exit_code":result.exit_code,"cli_target_received":seen.get("cli_target"),"scanner_argv":fake_run.call_args.args[0],"network_calls":0},indent=2))
PY
```

Sortie observée : CLI code 0 ; cible reçue `-sV`; argv construit : `["nmap","-sV","--version-intensity","5","-T3","-oX","-","-p","22","-sV"]`; aucun processus Nmap réel. Le comportement attendu de validation/fin des options n'est pas satisfait.

### G10 — UTF-8 et octets invalides

Commande exécutée ; le faux `nmap` temporaire émet soit `café` encodé en UTF-8, soit `0xff`. Le binaire temporaire a été supprimé à la fin du `TemporaryDirectory`.

```bash
env -u LD_LIBRARY_PATH venv/bin/python - <<'PY'
import os, pathlib, tempfile
from unittest.mock import patch
from detect.tcp_scan import _run_nmap_tcp
with tempfile.TemporaryDirectory(prefix="scan01-g10-") as temp:
    fake=pathlib.Path(temp)/"nmap"
    fake.write_text("#!/bin/sh\nif [ \"$FAKE_MODE\" = badbytes ]; then printf '\\377'; else printf '<nmaprun>caf\\303\\251</nmaprun>'; fi\n",encoding="ascii")
    fake.chmod(0o755)
    results=[]
    for loc in ("C","C.UTF-8"):
        for mode in ("nonascii","badbytes"):
            env=os.environ.copy()
            env.update(PATH=f"{temp}:{env['PATH']}",LC_ALL=loc,FAKE_MODE=mode)
            with patch.dict(os.environ,env,clear=True):
                value=_run_nmap_tcp("192.0.2.10","normal","22",strict=True)
            results.append({"LC_ALL":loc,"mode":mode,"output":value})
print({"scenario":"G10","return_code":0,"network_calls":0,"results":results})
PY
```

Sortie observée : `nonascii` retourne `<nmaprun>café</nmaprun>` sous C et C.UTF-8 ; `badbytes` retourne `None` sous les deux locales et affiche une erreur de décodage explicite (`utf-8 codec can't decode byte 0xff`). Code du harness 0 ; stderr séparé non rapporté. Le faux exécutable n'a pas appelé Nmap.

### G11 — écritures concurrentes isolées

Commande exécutée : deux processus écrivent simultanément via `core.database.save_scan_outcome`; le HOME logique est remplacé par un dossier temporaire, supprimé ensuite.

```bash
env -u LD_LIBRARY_PATH venv/bin/python - <<'PY'
import multiprocessing as mp
import tempfile
from pathlib import Path
import core.database as db
SESSION="scan01-g11-local"
TARGET="192.0.2.10"
def worker(home,module,barrier,queue):
    import core.database as worker_db
    worker_db._real_user_home=lambda:Path(home)
    barrier.wait()
    try:
        for i in range(20):
            worker_db.save_scan_outcome(SESSION,TARGET,module,"completed",i%4)
        queue.put({"module":module,"writes":20,"error":None})
    except Exception as exc:
        queue.put({"module":module,"writes":0,"error":f"{type(exc).__name__}: {exc}"})
with tempfile.TemporaryDirectory(prefix="scan01-g11-") as temp:
    db._real_user_home=lambda:Path(temp)
    db.init_db(SESSION)
    db.save_session(SESSION,target=TARGET)
    ctx=mp.get_context("fork")
    barrier=ctx.Barrier(2)
    queue=ctx.Queue()
    workers=[ctx.Process(target=worker,args=(temp,module,barrier,queue)) for module in ("tcp_scan","udp_scan")]
    for process in workers:
        process.start()
    for process in workers:
        process.join(15)
    alive=[process.pid for process in workers if process.is_alive()]
    for process in workers:
        if process.is_alive():
            process.terminate()
            process.join()
    results=[queue.get(timeout=2) for _ in workers] if not alive else []
    rows=db.get_scan_outcomes(SESSION)
    print({"scenario":"G11","return_code":0 if not alive and all(not row["error"] for row in results) and len(rows or [])==2 else 1,"workers":[process.exitcode for process in workers],"results":results,"rows":rows,"db_path_under_temp":db.get_db_path(SESSION).is_relative_to(Path(temp))})
PY
```

Sortie observée : deux processus code 0, chacun 20 écritures réussies ; deux outcomes finaux, aucune erreur SQLite ; chemin DB situé sous le dossier temporaire. Le test ne prouve pas l'absence de course lors d'un `findings rescan` complet.

## 7. Conclusion et modifications

- **Le groupe A n'est pas validé** : A01/A02 restent bloqués par les privilèges ; A03/A04 ne sont que partiellement caractérisés localement ; A05–A09 échouent aux attentes de complétude ; A10 reste partiel.
- Des comportements VERIFY et d'intégrité ne satisfont pas le plan (notamment B02, B07–B09, C10–C11 et G01–G04/G08/G09).
- Les tests locaux PASS ne certifient pas les scénarios réseau. Aucun groupe B–H ne doit être déclaré accepté sur la seule base de ce bilan.
- Aucun code SentinelX, fixture suivie, base existante, baseline, configuration système, règle firewall, sudoers ou capability n'a été modifié. Les seuls artefacts créés par les contrôles supplémentaires étaient temporaires et ont été nettoyés automatiquement.
- Aucun commit, push, changement de branche ou modification de l'historique Git n'a été effectué.
- Le propriétaire conserve l'autorité finale sur l'interprétation, les corrections et l'acceptation.
