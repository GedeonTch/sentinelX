# SCAN-01 — Consolidation des défauts et arbitrages

**Date :** 2026-11-27

**Mode :** consolidation documentaire READ-ONLY ; aucun code ni test permanent modifié.

Ce document complète, sans les réécrire, le [bilan des scénarios](./SCAN-01-BILAN-SCENARIOS-A-H-20261127.md) et l'[audit de fiabilité des preuves](./SCAN-01-AUDIT-FIABILITE-PREUVES-20261127.md). Il distingue le comportement directement constaté, sa conformité au plan de test et la décision produit encore réservée au propriétaire.

## 1. G08 — la valeur `--target=-sV` est interprétée comme option Nmap

**Commande/probe.** Un bloc `env -u LD_LIBRARY_PATH venv/bin/python - <<'PY'` a invoqué le vrai CLI avec `CliRunner().invoke(app, ["scan", "--target=-sV", "--yes"])`. Le pipeline réel a utilisé un faux Nmap temporaire via `PATH`, qui journalisait les arguments et renvoyait des données synthétiques. Le premier argv observé était `["-sn", "-oX", "-", "-sV"]`. Une probe du constructeur TCP réel a aussi observé `["nmap", "-sV", "--version-intensity", "5", "-T3", "-oX", "-", "-p", "22", "-sV"]`. Enfin, la commande exacte `/usr/bin/nmap -sn -oX - -sV`, sans cible, a retourné 0, zéro hôte scanné et `WARNING: No targets were specified`.

**Attendu.** Une valeur de cible invalide ou commençant par un tiret doit être rejetée ou transmise de façon à rester une cible, jamais réinterprétée comme option.

**Observé et preuve.** Le CLI accepte `-sV`, le pipeline le transmet dans les argv et Nmap le parse comme option. Les assertions portent sur la cible reçue par le pipeline et l'argv consigné par le faux binaire. Le lancement du vrai Nmap n'avait aucune cible et n'a donc scanné aucun hôte. Le transcript et les assertions sont détaillés dans la section G08 de l'[audit précédent](./SCAN-01-AUDIT-FIABILITE-PREUVES-20261127.md).

**Production concernée.** [`cli.py`](../../cli.py) : `scan`, `_run_pipeline`; [`detect/tcp_scan.py`](../../detect/tcp_scan.py) : construction argv TCP; étape de découverte du pipeline.

**Impact fonctionnel.** L'opérateur ne peut pas supposer que la valeur fournie comme cible est traitée comme telle. Un argument mal formé peut modifier les options effectives et produire une exécution sans cible, plutôt qu'une erreur de validation explicite. Aucun scan d'un hôte tiers n'a été démontré.

**Proposition, sans implémentation.** Valider explicitement les formes de cible admises et rejeter les valeurs ambiguës. Si un terminateur d'options est envisagé, valider son comportement avec Nmap. Ajouter un test de bout en bout CLI→pipeline→faux Nmap vérifiant la séparation options/cible et le rejet des valeurs invalides.

**État consolidé :** défaut de validation/interprétation confirmé ; verdict G08 du bilan parent inchangé (FAIL).

## 2. A05–A09 — XML UDP incomplets/incohérents comptés comme SUCCESS

**Commande/probe.** Pour chacun des cas A05–A09, un bloc `env -u LD_LIBRARY_PATH venv/bin/python - <<'PY'` a fourni l'XML contrôlé au pipeline de production via un faux Nmap et une base SQLite temporaire. Appel CLI exercé : `CliRunner().invoke(app, ["scan", "--target", "192.0.2.10", "--yes"])`. Les cinq entrées couvrent :

| ID | Entrée injectée |
|---|---|
| A05 | XML sans `<runstats>` |
| A06 | hôte marqué `timedout` |
| A07 | hôte sans table `<ports>` |
| A08 | table ne contenant qu'une partie des ports planifiés |
| A09 | incohérence entre `scaninfo`/`numservices` et les états retournés |

Le corps exact du heredoc de ce harnais n'a pas été conservé dans les rapports précédents ; il n'est pas reconstitué ici. Les types d'entrée, le chemin de production exercé et les résultats sont consignés dans les rapports antérieurs.

**Attendu.** Respectivement `INCOMPLETE`, `TIMEOUT` ou `FAILED`, sans transformer une sortie incomplète en scan complet sans ports ouverts.

**Observé et preuve.** Dans les cinq cas, le pipeline réel a retourné le statut global `SUCCESS` avec l'outcome UDP marqué `completed`; l'assertion du harnais vérifiait que ce statut n'était pas la cible du plan. Aucune fixture suivie n'a été créée ou modifiée, aucun réseau n'a été contacté. Les sorties détaillées disponibles et leurs limites sont dans la matrice A05–A09 du [bilan parent](./SCAN-01-BILAN-SCENARIOS-A-H-20261127.md).

**Production concernée.** [`detect/udp_scan.py`](../../detect/udp_scan.py) : `_run_nmap_udp`, `_parse_udp_xml`, `udp_scan`; [`cli.py`](../../cli.py) : `_run_pipeline` et l'enregistrement des outcomes.

**Impact fonctionnel.** Un XML qui ne prouve pas l'achèvement peut être interprété comme une absence de ports ouverts. L'outcome `completed` peut contaminer les résumés et les contrôles VERIFY qui consomment une liste de Findings vide.

**Proposition, sans implémentation.** Valider la racine, la fin de run, les états d'hôtes (dont `timedout`), la présence des tables et la cohérence du nombre de ports planifiés/enregistrés. Faire remonter un état structuré `COMPLETE`/`INCOMPLETE`/`TIMEOUT`/`FAILED` au pipeline ; ne jamais déduire une absence d'un XML qui ne prouve pas un scan complet.

**État consolidé :** défaut de gestion de complétude confirmé pour les cinq entrées contrôlées ; verdicts A05–A09 du bilan parent inchangés (FAIL).

## 3. B02 — `open|filtered` mène à VERIFIED

**Commande/probe.** Bloc `env -u LD_LIBRARY_PATH venv/bin/python - <<'PY'`; appel `CliRunner().invoke(app, ["findings", "rescan", "--session", session, "--finding", finding.id], input="y\n")`. XML UDP contrôlé avec `state="open|filtered"` fourni au vrai CLI; `detect.udp_scan.subprocess.run` renvoyait un `CompletedProcess` rc 0 contenant ce XML. Base et Finding temporaires, cible documentaire `192.0.2.10:161`; aucun accès réseau.

**Attendu.** VERIFY `PARTIAL` et Finding original maintenu `OPEN`; `open|filtered` ne prouve ni ouverture ni fermeture.

**Observé et preuve.** Le parseur UDP ne crée un Finding que pour `state == "open"`; les autres états sont omis et produisent `[]`. La commande a retourné rc 0, `VERIFY: SUCCESS`, `Findings VERIFIED: 1`; le Finding a été persisté `VERIFIED`. Les assertions vérifiaient séparément l'attendu contractuel (`PARTIAL`/`OPEN`) et l'observation (`SUCCESS`/`VERIFIED`). La commande, la sortie pertinente et l'oracle corrigé figurent dans l'[audit de fiabilité](./SCAN-01-AUDIT-FIABILITE-PREUVES-20261127.md).

**Production concernée.** [`detect/udp_scan.py`](../../detect/udp_scan.py) : `_parse_udp_xml` et `udp_scan`; [`cli.py`](../../cli.py) : `_verify_control`, `_finding_fingerprint`, `_run_verify`.

**Impact fonctionnel.** Une absence de Finding issue d'un état incertain est traitée comme disparition confirmée; VERIFY peut fermer à tort un Finding encore indéterminé.

**Proposition, sans implémentation.** Conserver les états UDP et leur complétude au lieu de réduire tous les états non-open à `[]`. N'autoriser VERIFIED pour une disparition que sur un contrôle complet et une preuve explicite de fermeture; conserver `OPEN`/`PARTIAL` pour `open|filtered`.

**État consolidé :** défaut confirmé ; verdict B02 du bilan parent inchangé (FAIL).

## 4. B07 et B09 — anciennes références CVE conservées après évolution de version

### B07 — version SSH modifiée

**Commande/probe.** Bloc `env -u LD_LIBRARY_PATH venv/bin/python - <<'PY'`; appel direct à `_run_verify(session_id, finding.id)` dans une DB temporaire. Finding SSH antérieur, puis Finding de contrôle portant une version SSH fraîche injectée par le scanner contrôlé. Pas de réseau.

**Attendu.** Conserver l'identité choisie pour le Finding, mais réévaluer les CVE, sévérité et explication à partir de la version fraîche.

**Observé et preuve.** La version fraîche peut être conservée, mais `_run_verify` copie depuis le Finding original `severity`, `cvss_score`, `cve_refs`, `evidence` et `explanation`. La probe assertion-based a constaté que les métadonnées antérieures persistaient. Le plan B07 prévoit de comparer la version et les métadonnées avant/après et réserve la décision finale au propriétaire.

### B09 — Finding synthétique OpenSSH 7.4 vers 8.9

**Commande/probe.** Même bloc Python local et appel `_run_verify(session_id, finding.id)` avec DB temporaire, Finding synthétique `OpenSSH 7.4` contenant `CVE-2018-15473`, et résultat de scan contrôlé `OpenSSH 8.9`. Aucun hôte externe ni base utilisateur.

**Attendu.** Selon le plan, réévaluer la KB et retirer, déclasser ou historiser une référence qui ne s'applique plus.

**Observé et preuve.** Lors de la fusion d'un fingerprint correspondant, le code recopie `original.cve_refs` ainsi que sévérité, CVSS, preuve et explication. La version fraîche ne suffit donc pas à remplacer l'ancienne liste CVE. Les assertions de la probe vérifiaient la persistance des anciennes références.

**Production concernée pour les deux scénarios.** [`cli.py`](../../cli.py) : `_finding_fingerprint`, `_run_verify` et la fusion `dataclasses.replace`; le contrat de données est [`core/finding.py`](../../core/finding.py). Le plan est explicite aux sections B07/B09.

**Impact fonctionnel.** L'état courant peut présenter une version récente avec des références CVE et une sévérité calculées pour l'observation antérieure. La preuve confirme la conservation des métadonnées, mais ne démontre pas à elle seule l'applicabilité réelle de chaque CVE à chaque version.

**Proposition, sans implémentation.** Faire décider au propriétaire le modèle d'historique et de réévaluation. Si le contrat approuvé exige des données courantes, relancer l'enrichissement à partir de la version fraîche et remplacer les champs dérivés; préserver séparément la provenance historique. Ajouter des tests avec un couple version/CVE dont l'applicabilité est vérifiée dans la KB, pas seulement une chaîne CVE synthétique.

**État consolidé :** comportement de conservation confirmé pour B07 et B09; qualification comme défaut produit confirmée pour B07 relativement au plan, sous réserve d'acceptation. Pour B09, le défaut de rafraîchissement est établi, mais l'inapplicabilité réelle de la CVE synthétique reste à prouver indépendamment. Verdicts du bilan parent inchangés (FAIL).

## 5. G09 — TCP/161 déclenche SNMP UDP

**Commande/probe.** Bloc `env -u LD_LIBRARY_PATH venv/bin/python - <<'PY'` : construire un Finding `module="tcp_scan"`, `target_port=161`, puis appeler `detect_misconfigs([finding], session_id)`. Assertion vérifiée : la sortie contient un unique Finding `snmp_exposed` dont la preuve affirme `Port 161/udp open`. Aucun réseau.

**Attendu.** Une observation TCP/161 seule ne doit pas satisfaire une règle exigeant SNMP/161 UDP.

**Observé et preuve.** La fonction `detect_misconfigs` construit un index `by_port` sans protocole; `_check_snmp_exposed` teste seulement `161 in by_port` et génère une preuve UDP. L'assertion ci-dessus a passé.

**Production concernée.** [`detect/misconfig_detection.py`](../../detect/misconfig_detection.py) : `detect_misconfigs`, `_check_snmp_exposed`.

**Impact fonctionnel.** Faux positif SNMP et preuve `evidence.command`/`evidence.raw` qui ne correspond pas au protocole effectivement observé.

**Proposition, sans implémentation.** Indexer par protocole et port, puis faire exiger explicitement une observation UDP/161 par la règle SNMP. Ajouter des tests positifs UDP/161 et négatifs TCP/161, y compris les collisions d'autres règles.

**État consolidé :** défaut de séparation protocolaire confirmé ; verdict G09 du bilan parent inchangé (FAIL).

## 6. B08 — ancien SSH VERIFIED et nouveau HTTP OPEN : arbitrage requis

Le bilan parent classe B08 FAIL contre la cible du plan, qui demande une identité stable fondée sur le port lors d'un changement de nom de service. Cette classification ne suffit toutefois pas à conclure à un défaut produit sans arrêter la sémantique voulue pour l'identité d'un Finding.

**Contrat observé dans le code.** [`cli.py`](../../cli.py) : `_finding_fingerprint` inclut `module`, `category`, `target_ip`, `target_port` **et `target_service`** dans l'identité. Pendant `_run_verify`, un original sans fingerprint correspondant est marqué `VERIFIED`; une observation courante dont le fingerprint ne correspond à aucun original est persistée comme nouveau Finding `OPEN`. Le résultat SSH→HTTP découle donc de la règle actuelle : service différent = fingerprint différent. Dans [`core/finding.py`](../../core/finding.py), `FindingStatus.VERIFIED` est décrit seulement comme « confirmed by a rescan »; cette documentation ne précise pas si un changement de service sur le même port conserve ou remplace l'identité.

**Preuve/test.** Bloc Python local invoquant `_run_verify(session_id, finding.id)` avec DB temporaire : même IP/port, ancienne observation `ssh`, résultat contrôlé `http`; l'ancien Finding devient `VERIFIED`, le nouveau reste `OPEN`. La comparaison est cohérente avec l'implémentation actuelle, qui inclut `target_service` dans le fingerprint.

**Attendu du plan.** L'identité stable par port maintient le même Finding et met à jour son service, sans faux « disparu + nouveau ». Cet attendu contredit la clé d'identité actuelle. Les tests permanents de fingerprint vérifient stabilité pour des données identiques et différenciation par module/contexte, mais ne tranchent pas explicitement l'évolution de `target_service`.

**Impact/proposition.** Si l'identité métier est `(session, module, category, IP, port)`, le changement de service devrait mettre à jour le Finding existant. Si chaque service détecté est une identité distincte, l'ancien VERIFIED et le nouveau OPEN sont cohérents, et le critère B08 doit être reformulé pour expliciter cet historique. Le propriétaire doit arbitrer cette identité et le sens de VERIFIED avant toute correction.

**Conclusion B08.** Pas de défaut SentinelX confirmé indépendamment de ce choix. **Arbitrage produit requis.** Le verdict historique B08=FAIL du bilan parent n'est pas modifié dans ce document; il reste le verdict par rapport au critère tel qu'écrit, non une qualification définitive de bug.

## 7. B04 — portée exacte du PASS

Le PASS B04 est conservé pour vérifier que le patch vise bien `detect.udp_scan.subprocess.run` et que `TimeoutExpired` est convertie en échec VERIFY, avec Finding toujours `OPEN`. Le test de régression est inclus dans `env -u LD_LIBRARY_PATH venv/bin/python -m pytest -q tests/test_tcp_scan.py tests/test_udp_scan.py tests/test_scan_outcomes.py`; la probe ciblée a invoqué `findings rescan --session <session-temporaire> --finding <finding-temporaire>` par `CliRunner` et injecté l'exception dans `subprocess.run`.

**Limite explicite :** la probe injecte directement `subprocess.TimeoutExpired`. Elle ne lance pas un enfant réel bloqué et ne vérifie donc pas la terminaison effective de ce processus enfant, ni l'absence de processus résiduel. Cette question n'est pas couverte par le PASS actuel. Un futur test dédié pourrait employer un faux exécutable local qui se bloque et vérifier le comportement de `subprocess.run`/SentinelX à l'expiration, sans réseau.

## 8. Résultats pytest et probes : séparation sans double comptage

### Suites de régression existantes

Les trois lignes suivantes sont des commandes pytest exécutées; chacune est comptée une seule fois. Elles ne constituent pas les probes ciblées des sections 1–7.

| Commande | Résultat capturé | Portée |
|---|---|---|
| `env -u LD_LIBRARY_PATH venv/bin/python -m pytest -q tests/test_tcp_scan.py tests/test_udp_scan.py tests/test_scan_outcomes.py` | 194 passed, rc 0; sortie complète dans l'audit précédent. | Tests existants TCP/UDP/outcomes; contrôles locaux, Nmap simulé ou entrées contrôlées selon le test. |
| `env -u LD_LIBRARY_PATH venv/bin/python -m pytest -q tests/test_verify.py tests/test_service_detection.py tests/test_device_fingerprint.py tests/test_misconfig_detection.py tests/test_cli_coherence.py tests/test_scan_confirmations.py` | 254 passed, rc 0; sortie complète dans l'audit précédent. | Tests existants VERIFY/services/OS/misconfig/CLI; aucune validation terrain. |
| `env -u LD_LIBRARY_PATH venv/bin/python -m pytest -q tests/test_pipeline_integration.py::test_a4_pipeline_persists_real_findings_and_closes_session` | 1 passed, rc 0; sortie complète dans l'audit précédent. | Test d'intégration existant; faux Nmap et SQLite temporaire. |

Ces comptes sont rapportés par commande, sans les additionner en un total présenté comme unique. Les probes personnalisées ci-dessous ne sont pas incluses dans ces nombres.

### Probes ciblées de l'audit (hors comptage pytest)

| Cas | Dispositif ciblé |
|---|---|
| G08 | CLI réel + pipeline réel + faux Nmap qui journalise argv; vérification secondaire du Nmap réel sans cible. |
| A05–A09 | Pipeline réel, cinq XML contrôlés, faux Nmap et DB temporaire; heredoc complet non conservé. |
| B02 | CLI VERIFY réel, XML contrôlé via patch à `detect.udp_scan.subprocess.run`, DB temporaire. |
| B07/B09 | `_run_verify` réel, version/service scanner contrôlé, DB temporaire. |
| G09 | `detect_misconfigs` réel avec Finding TCP/161 construit en mémoire. |
| B08 | `_run_verify` réel avec SSH initial et HTTP courant contrôlés, DB temporaire; interprété ici comme question d'identité, non bug confirmé. |
| B04 | CLI VERIFY réel avec `TimeoutExpired` injectée dans `subprocess.run`; ne teste pas la mort d'un enfant réel. |

Les premiers oracles erronés de G08/B01/B02 et leurs corrections sont consignés dans l'audit précédent. Ils ne sont ni des échecs pytest ni des défauts SentinelX.

## 9. À soumettre au propriétaire

### Comportements confirmés à examiner

- **G08 :** valider la cible avant toute construction de commande et empêcher que sa valeur soit prise pour une option.
- **A05–A09 :** traiter les XML UDP incomplets, expirés ou incohérents comme incomplets/échoués, jamais comme succès vide.
- **B02 :** ne pas vérifier une disparition sur `open|filtered`; exiger une preuve complète et explicite de fermeture.
- **B07/B09 :** les métadonnées CVE restent attachées lors d'une évolution de version; décider si VERIFY doit réévaluer les champs dérivés et selon quelle KB.
- **G09 :** exiger le protocole UDP avant de déclarer SNMP exposé.

### Arbitrages / preuves complémentaires encore requis

- **B08 :** identité d'un Finding lors d'un changement de service sur le même port; le plan demande une identité stable par port, le fingerprint actuel inclut le service.
- **B07/B09 :** sémantique exacte du maintien de preuves historiques contre métadonnées courantes; vérifier l'applicabilité CVE sur une source/KB déterminée avant d'affirmer qu'une CVE précise est devenue invalide.
- **B04 :** test ultérieur avec faux processus enfant réellement bloqué pour mesurer sa terminaison; le PASS actuel couvre uniquement l'injection/propagation de `TimeoutExpired`.

Aucune implémentation ni modification de verdict du bilan parent n'est effectuée. SCAN-01 n'est pas déclaré terminé.
