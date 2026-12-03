# SENTINELX — SCAN-01 : Revue contradictoire indépendante (Antigravity)

**Mode : READ-ONLY — analyse indépendante sans modification de code, sans modification des documents canoniques, sans migration, sans commit/push et sans scan réseau.**

- **Modèle utilisé** : `Gemini 4 Hydrogen`
- **Dépôt vérifié** : `/home/anonymous/sentinelX`
- **Branche / HEAD vérifiés** : `a4-arena` @ `163a73ceb9d20bc295b1f7f4a27169c0081ea7a3` (`feat(sentinel): add D1 proof-aware port labels`)
- **Modifications préexistantes préservées** : `docs/IMPLEMENTATION-TRACKING.md` et `docs/MASTER-REFERENCE.md` (inchangés)
- **Référence analysée** : rapport DeepSeek (`SCAN-01-DEEPSEEK-ANALYSIS.md`), traité comme une hypothèse technique à challenger.
- **Note de provenance** : le texte détaillé initial de **D1–D10** n’étant pas inclus dans le document transmis (seuls leurs résumés aux §§ 2.1–2.2 y figurent, tandis que **D11–D17** sont détaillés au § 1), la vérification ci-dessous audite D1–D10 à partir des constats résumés dans `SCAN-01-DEEPSEEK-ANALYSIS.md` et des parcours d’exécution réels du code.

---

## 1. Verdict global sur le rapport DeepSeek

Le rapport DeepSeek identifie correctement le symptôme central de SCAN-01 : **l’absence de distinction entre « port prouvé fermé » et « scan incomplet / réponse absente »**, particulièrement critique sur UDP (`detect/udp_scan.py`) et sur `findings rescan` (VERIFY). Ses nouveaux constats D11–D17 sont globalement fondés dans le code.

En revanche, l’analyse de DeepSeek présente **six faiblesses majeures** qui empêchent de l’adopter telle quelle :

1. **Plusieurs erreurs factuelles ou angles morts sur le code réel** :
   - DeepSeek affirme l’absence de `-sV` en UDP (D3), mais n’a pas vu que `detect/udp_scan.py:58-60` passe déjà `--version-intensity` **à vide sans `-sV`** — une contradiction interne directe avec `_extract_udp_service` (`method == "probed"`).
   - DeepSeek affirme que les partiels sont perdus (D4) sans distinguer la perte intra-sous-processus (confirmée) de la persistance inter-hôtes déjà en place dans `_run_pipeline` (`cli.py:1040-1044`, `1108-1113`).
   - DeepSeek n’a pas vu que même `TcpScanFindings.states` (`detect/tcp_scan.py:673-691`) ignore `<extraports>` et n’est donc pas un relevé complet des ports sur un scan de plage.
   - DeepSeek a manqué des bugs critiques directement liés à SCAN-01 : `os_confidence` calculée puis jetée dans `recon/device_fingerprint.py:288,302,319` ; collision TCP/UDP dans `detect/misconfig_detection.py:87-88` ; VERIFY conservant les anciennes CVE/sévérités même si la version du service a changé (`cli.py:1726-1746`) ; injection possible d’options Nmap via `--target` non validé (`cli.py:819`) ; et conflit du flag court `-p` déjà occupé par `--profile` (`cli.py:820`).
2. **Contrat à 3 dimensions incomplet et non orthogonal** : mélanger une cause (`TIMEOUT`) avec un niveau de complétude (`PARTIAL`) dans la dimension A, oublier `CANCELLED` (pourtant déjà en DB), et mélanger méthode de détection (`table` vs `probed`) et présence de version dans la dimension C crée des trous de modélisation.
3. **Illusion sur `--host-timeout` et XML finalisé** : en architecture **1 hôte par sous-processus Nmap** (architecture actuelle), `--host-timeout` produit certes un XML syntaxiquement fermé, mais **avec zéro résultat de ports, de service ni d’OS** pour cet hôte (ce que la doc Nmap confirme et que DeepSeek cite lui-même au § 2.3 avant d’en surestimer le bénéfice au § 4).
4. **Analyse insuffisante de l’OS indépendante** : prétendre que D5 bloque l’OS indépendante ignore que `nmap -O` effectue lui-même son propre scan TCP (top 1000 ports) et que le vrai blocage vient plutôt du couplage actuel `DISCOVER (-O) → TCP → service_detection.enrich_findings(asset_context=...)` (`cli.py:960,1140-1145`).
5. **Trajectoire « A → B → C » génératrice de double travail** : corriger UDP, VERIFY et les codes de sortie en phase A *avant* de fixer le contrat de fiabilité unifié (B) oblige à recoder deux fois `udp_scan.py`, `_run_pipeline`, `VERIFY` et leurs tests.
6. **Biais réseau et plateforme sous-estimés** : `nmap -sU -sV` sur des ports `open|filtered` peut exploser en latence ; le décodage `locale.getpreferredencoding(False)` (`core/process_control.py:86`) et `text=True` (`detect/udp_scan.py:173`) expose Windows (`cp1252`) et les conteneurs minimaux (`ASCII`) à des corruptions ou `UnicodeDecodeError` sur des bannières UTF-8 ; SQLite n’a pas de `busy_timeout` explicite.

---

## 2. Audit indépendant D1 à D17

| ID | Constat résumé (DeepSeek) | Verdict | Fichiers, fonctions et lignes vérifiés | Analyse du parcours d’exécution réel |
|---|---|---|---|---|
| **D1** | XML UDP incomplet / invalide traité comme `completed/0` | **Confirmé** | `detect/udp_scan.py` : `udp_scan` (136-149), `_parse_udp_xml` (197-268) ; `cli.py` : `_run_pipeline` (1091, 1112-1113) | `udp_scan` vérifie uniquement `ET.fromstring` (137), sans contrôle `<nmaprun>`, `runstats/finished`, `host/status`, `timedout`, `<scaninfo>` ni `<ports>`. `_parse_udp_xml` retourne `[]` si aucun port `open`, puis `cli.py:1112` enregistre `SCAN_OUTCOME_COMPLETED` avec `open_ports=0`. |
| **D2** | Pas d’état UDP (seul `open` existe, reste = rien) | **Confirmé** | `detect/udp_scan.py` : `_parse_udp_xml` (240-242) ; `detect/tcp_scan.py` : `TcpScanFindings` (274-279), `tcp_scan_port_state` (362-388) | `_parse_udp_xml` filtre strictement `if state != "open": continue` (241) et ignore `<extraports>`. Aucun équivalent à `TcpScanFindings` ou `tcp_scan_port_state` n’existe en UDP. |
| **D3** | Pas de `-sV` en UDP | **Confirmé** (aggravé par contradiction interne) | `detect/udp_scan.py` : `PROFILE_FLAGS` (57-61), `_extract_udp_service` (271-303) | `PROFILE_FLAGS` passe `--version-intensity 3/5/7` **sans `-sV`**. Dans Nmap, `--version-intensity` seul est sans effet, alors que `_extract_udp_service:296` teste `method == "probed"`. En revanche, activer `-sV` en UDP sur des ports `open|filtered` a un coût temps très élevé (à mesurer avant décision). |
| **D4** | Résultats partiels perdus sur timeout / interruption | **Partiellement confirmé** | `detect/tcp_scan.py` (439-441, 466-468) ; `detect/udp_scan.py` (185-187) ; `core/process_control.py` (66-89) ; `recon/device_fingerprint.py` (134, 224-226) ; `cli.py` (1018-1045, 1088-1113, 1248-1285) | **Vrai** au niveau d’un sous-processus Nmap : `TimeoutExpired` retourne `None` (et `run_process` ne lit pas `out` avant de lever à la ligne 75). **Faux/nuancé** au niveau multi-hôtes dans `_run_pipeline` : chaque hôte terminé est persisté immédiatement (`persist_findings` + `record_outcome`), et `Ctrl+C` clôture la session en `partial` en conservant les hôtes déjà acquis. En revanche, une exception non `TcpScanFailed`/`UdpScanFailed` (ex. D12) interrompt l’enrichissement/scoring des Findings déjà persistés. |
| **D5** | États TCP produits puis jetés | **Confirmé** (avec nuance sur l’incomplétude de `states`) | `detect/tcp_scan.py` : `_parse_tcp_xml_with_states` (640-716), `tcp_scan` (351-352) ; `cli.py` : `_run_pipeline` (1021, 1040-1045) | `_run_pipeline` reçoit `TcpScanFindings(findings, states)` à `cli.py:1021`, persiste uniquement les `Finding` (`open`) et le compte `open_ports`, puis jette `states`. **Nuance non vue par DeepSeek** : `_parse_tcp_xml_with_states:682` ne lit que `<port>`, ignorant `<extraports>`, contrairement à `_parse_host_tcp_states:179-257` ! |
| **D6** | VERIFY UDP conclut à tort `VERIFIED` | **Confirmé** (aggravé par `snmp_exposed`) | `cli.py` : `_verify_control` (1587-1594, 1600-1604), `_run_verify` (1709-1717) | Pour `udp_scan` (1587-1594) **et** pour `misconfig_detection.snmp_exposed` (1600-1604), `_verify_control` appelle `udp_scan(...)` et retourne `state="SUCCESS"`. Tout `open|filtered`, `closed` sans preuve ou XML vide/incomplet retournant `[]` déclenche `FindingStatus.VERIFIED` à la ligne 1716. |
| **D7** | Code retour `0` sur `PARTIAL` | **Confirmé** (et pire si 100% TCP/UDP échouent) | `cli.py` : `PipelineResult.overall_status` (106-116), `scan` (877-878), `findings_rescan` (1523-1524) | `scan` et `findings_rescan` ne lèvent `typer.Exit(code=1)` que sur `== "FAILED"`. Plus grave : à `cli.py:107-111`, `critical_failed` ne vérifie que `"session"` et `"discover"` ; si 100 % des scans TCP et UDP échouent après une découverte OK, `overall_status` vaut `"PARTIAL"` et retourne `0`. |
| **D8** | Découverte vide = `SUCCESS` | **Confirmé** | `cli.py` : `_run_pipeline` (969-972), `PipelineResult.overall_status` (106-116), `finally` (1269-1274) ; `core/assessment.py` (48-55) | `result.add("discover", "empty", ...)` suivi de `return []` laisse `overall_status == "SUCCESS"`, `sessions.status == "completed"`, et exit `0`. Le rapport HTML distingue `NO_HOSTS_OBSERVED` via `discover_status="EMPTY"` (`core/assessment.py:48`), mais la CLI affiche `RÉSULTAT : SUCCESS`. |
| **D9** | Évidence synthétique | **Confirmé** (plus étendu que cité) | `detect/tcp_scan.py` (707-710) ; `detect/udp_scan.py` (259-262) ; `recon/device_fingerprint.py` (295-298) ; `detect/misconfig_detection.py` (150, 179, 213, 243, 272, 306, 335) | `evidence.command` est reconstruit en dur en omettant profil, `-Pn`, `--version-intensity`, plage réelle. Pire : `device_fingerprint.py:297` écrit `&& nmap -O --osscan-guess -oX - {ip}` **même quand `_run_nmap_os` a échoué (`os_xml is None`)**, et `misconfig_detection.py` fabrique des commandes `nmap` fictives qu’il n’exécute pas. |
| **D10** | Confiance service et port mélangée | **Confirmé** | `detect/tcp_scan.py` : `_extract_service` (804-840) ; `detect/udp_scan.py` : `_extract_udp_service` (271-303) ; `detect/service_detection.py` (448-451) ; `core/risk_scorer.py` (228) | Si `<service>` est absent, `CONFIRMED` (1.0) est attribué à un service vide (certitude du port). À l’inverse, si `<service method="table">` n’a pas de version, `POSSIBLE` (0.60) est attribué — **ce qui exclut un port pourtant confirmé `OPEN` du `Worst Current Threat`** (`risk_scorer.py:228` exige `confidence >= 0.7`). De plus, `service/@conf` (1–10) est ignoré. |
| **D11** | XML multi-hôtes / adresse non vérifiée côté pipeline | **Confirmé** | `detect/tcp_scan.py` : `_check_tcp_xml` (550-633, `up_hosts[0]` aux l. 587-600), `_parse_tcp_xml_with_states` (673-676), `parse_sentinel_open_ports` (754-801) ; `detect/udp_scan.py` : `_parse_udp_xml` (223-225) | `_check_tcp_xml` ne vérifie que `up_hosts[0]` (sans vérifier `len(hosts)==1` ni l’égalité IP/target) tandis que `_parse_tcp_xml_with_states` et `_parse_udp_xml` parcourent **tous** les `<host>` (y compris des hôtes non validés, `down`, ou `timedout`). Contraste net avec `parse_sentinel_open_ports` (783, 796). |
| **D12** | `int(portid)` non protégé + absence de validation `1–65535` | **Confirmé** | `detect/tcp_scan.py` : `_check_tcp_xml` (607-615), `_parse_tcp_xml_with_states` (687) ; `detect/udp_scan.py` : `_parse_udp_xml` (244) ; `cli.py` (1033-1036, 1103-1106) | `_check_tcp_xml` contrôle l’unicité des chaînes `portid`, pas leur validité numérique ni la plage `1..65535`. Les parseurs font `int(port_elem.get("portid", 0))` sans `try/except ValueError`. En pipeline, `ValueError` tombe dans `except Exception:` et interrompt le scan global (contrairement à `_parse_host_tcp_states:156-161`). |
| **D13** | Fingerprint VERIFY instable sur `target_service` | **Confirmé** (avec bug connexe caché) | `cli.py` : `_finding_fingerprint` (1527-1543), `_run_verify` (1688-1751) | Si `target_service` change entre deux scans (ex. `table` → `probed`), l’ancien Finding passe `VERIFIED` et un nouveau Finding `OPEN` est créé. **Bug connexe manqué par DeepSeek** : lorsque le fingerprint matche malgré un changement de `service_version`, `cli.py:1726-1740` conserve `original.severity/cve_refs/cvss_score/evidence` sans relancer `enrich_findings()`. |
| **D14** | `finished/@exit` absent accepté comme succès | **Confirmé** | `detect/tcp_scan.py` : `_check_tcp_xml` (583-585) | `finished.get("exit", "success") != "success"` accepte `<finished/>` sans attribut `exit` (comportement volontairement décrit dans le docstring l. 555, mais incohérent avec une validation stricte). Gravité faible confirmée. |
| **D15** | Découverte `-sn` non validée + `--target` non validé + `empty` → `SUCCESS` | **Confirmé** | `recon/device_fingerprint.py` : `_parse_active_hosts` (236-260) ; `cli.py` : `scan` (818-826), `PipelineResult.overall_status` (106-116), `_run_pipeline` (969-972) | `_parse_active_hosts` ne vérifie ni `nmaprun`, ni `runstats/finished`, ni `timedout`, et ignore `addrtype="ipv6"`. `--target` accepte n’importe quelle chaîne (risque d’injection de flags Nmap si préfixé par `-`). `discover="empty"` donne `overall_status="SUCCESS"` (lignes exactes `cli.py:106-116`, pas `108-118`). |
| **D16** | Évidence incomplète alors que Nmap fournit mieux | **Confirmé** (nuance sur `evidence.raw`) | `detect/tcp_scan.py` (707-710, 823-827) ; `detect/udp_scan.py` (259-262, 287-291) | `evidence.command` ignore `nmaprun/@args` et fabrique une commande synthétique inexacte. `service/@conf` (1–10) n’est pas exploité dans le code, bien qu’il reste conservé dans `evidence.raw` (qui sérialise `<port>`). |
| **D17** | VERIFY conclut sur une seule observation | **Confirmé** (décision de conception) | `cli.py` : `_run_verify` (1692-1717) ; `README.md` (162) | `_run_verify` marque `VERIFIED` dès la première absence lors d’un contrôle `state == "SUCCESS"`, conformément au contrat actuel de `README.md:162`. La pertinence d’exiger 1 ou 2 observations relève bien d’une décision produit (cf. § 4). |

---

## 3. Analyse critique des contrats de fiabilité (3 dimensions)

DeepSeek propose :
- **A. Exécution** : `COMPLETE`, `PARTIAL`, `TIMEOUT`, `FAILED`, `UNKNOWN`
- **B. État du port** : `OPEN`, `CLOSED`, `FILTERED`, `OPEN|FILTERED`, `UNKNOWN`
- **C. Service/version** : `CONFIRMED`, `PROBABLE`, `POSSIBLE`, `UNKNOWN`

### 3.1 Défauts logiques du modèle proposé

1. **Dimension A mélange complétude et cause (`TIMEOUT` vs `PARTIAL` vs `CANCELLED`)** :
   - `TIMEOUT` est une **cause**, pas un état de complétude. Si un scan multi-hôtes expire sur l’hôte 2 alors que l’hôte 1 est complet, est-ce `TIMEOUT` ou `PARTIAL` ? Un seul champ ne peut pas exprimer à la fois *« des résultats partiels fiables existent »* et *« la cause d’arrêt est un timeout »*.
   - **États manquants** : `CANCELLED` (déjà présent dans `core/database.py:761` et testé dans `tests/test_scan_outcomes.py`) et `SKIPPED` / `NOT_RUN` (ex. étape OS non lancée faute de privilèges ou d’hôtes).
   - **Proposition plus propre** : séparer :
     - `execution_status` (complétude) : `COMPLETE` | `PARTIAL` | `FAILED` | `CANCELLED` | `NOT_RUN` | `UNKNOWN`
     - `degradation_reason` (cause factuelle optionnelle) : `none` | `host_timeout` | `process_timeout` | `interrupted` | `xml_incomplete` | `privilege_required` | `host_down` | `os_unmatched` | `tool_error`.
2. **Dimension B : couverture des 6 états Nmap** :
   - Nmap peut émettre `unfiltered` et `closed|filtered` en plus des 4 états cités. Le contrat doit explicitement mapper tout état hors `{open, closed, filtered, open|filtered}` vers `UNKNOWN` (comme `PortState.UNCERTAIN` dans `detect/tcp_scan.py:173`).
3. **Dimension C surcharge deux notions orthogonales** :
   - DeepSeek lie `CONFIRMED` à `method="probed"` + version obtenue, et `POSSIBLE` à `method="table"`. Mais **où classe-t-on un service identifié par sonde (`method="probed"`, ex. bannière SSH/HTTP ou TLS) dont le numéro de version est masqué/absent ?** Ce cas tombe entre `CONFIRMED` et `POSSIBLE`.
   - De plus, `detect/service_detection.py:246-271` possède déjà `_qualify_version()` (`exact`, `ambiguous`, `incomplete`, `missing`).
   - **Proposition plus propre** : distinguer explicitement :
     - `service_certainty` (origine du nom de service) : `PROBED` (sonde active) | `TABLE` (déduit du port) | `UNKNOWN`
     - `version_certainty` (précision de version) : `EXACT` | `PARTIAL` (inclut `incomplete`/`ambiguous`) | `NONE`
     - Et dissocier `Finding.confidence` du port (`CONFIRMED` dès que le port est `OPEN`) de la certitude service/CVE (ou clarifier comment `risk_scorer.py:228` traite un port `OPEN` sans version, afin qu’un port ouvert réel ne soit plus exclu du `Worst Current Threat` simplement parce qu’aucune bannière n’a répondu).

### 3.2 Vérification des 7 cas limites du cahier des charges

| Cas limite | Évaluation avec le modèle corrigé |
|---|---|
| **Scan global terminé, mais un hôte a expiré** | Hôte réussi = `COMPLETE` ; hôte expiré = `FAILED` (`reason=host_timeout`) car Nmap n’imprime aucune table de ports/OS sur `--host-timeout` ; session/étape = `PARTIAL`. |
| **Scan terminé, mais plusieurs ports sont `OPEN\|FILTERED`** | Exécution hôte = `COMPLETE` (chaque port prévu est comptabilisé sans troncature XML) ; état des ports concernés = `OPEN|FILTERED` (ambigu). L’affichage doit dire explicitement *« X confirmés ouverts, Y open\|filtered (non concluants) »*, jamais *« aucun port ouvert »*. |
| **Scan interrompu après réception de résultats exploitables** | En multi-hôtes : hôtes terminés et validés restent `COMPLETE` + persistés ; hôte en cours = `CANCELLED` ; hôtes non atteints = `NOT_RUN` (ou `CANCELLED` si refus de lot) ; session = `PARTIAL`. Pas de reparsage heuristique d’un XML tronqué. |
| **Port fermé selon Nmap, mais réponse ICMP émise par équipement intermédiaire** | Nmap rapporte `state="closed"` (`reason="port-unreach"` en UDP ou `reason="reset"` si RST forgé en TCP). L’état observé reste `CLOSED` (le signal le plus fort disponible côté scanner), mais le contrat doit documenter que `CLOSED` signifie *« signal de fermeture observé sur le réseau »*, et conserver `reason` (+ `reason_ttl` dans `evidence.raw`) pour audit humain. |
| **Port ouvert confirmé, service inconnu** | Port = `OPEN` (`port_certainty=CONFIRMED`) ; `service_certainty=UNKNOWN` ; `version_certainty=NONE`. Ne doit plus avoir la même `Confidence` qu’une table devinée ni être confondu avec une version confirmée. |
| **Service identifié, version inconnue** | Port = `OPEN` ; `service_certainty=PROBED` (si bannière/sonde) ou `TABLE` (si port seul) ; `version_certainty=NONE` (ex. `method="table"` ne doit jamais être présenté comme version connue). Pas de matching CVE exigeant `requires_version_confirmation` comme `CONFIRMED`. |
| **Version différente entre deux scans** | L’identité du Finding port ne doit pas casser, mais VERIFY doit **réévaluer `enrich_findings()` et `explanation`** lorsque `service_version` ou `target_service` change, au lieu de recopier les anciennes CVE/sévérités comme le fait `cli.py:1726-1740`. |

---

## 4. Analyse critique de VERIFY (`findings rescan`)

1. **Une observation ou deux observations successives ?**
   - Ne pas transposer mécaniquement la règle R2 de Sentinel Monitor (`2` `CLOSED` consécutifs). Sentinel Monitor tourne en boucle automatique continue sans interaction humaine, là où les pertes transitoires sont fréquentes. `netlab findings rescan` est une commande manuelle lancée par l’opérateur après correction.
   - Exiger 2 exécutions manuelles consécutives de `rescan` sans état persisté dans la base `findings` casserait l’ergonomie ; de plus, contrairement à Sentinel Monitor (qui garde ses compteurs en mémoire), deux appels CLI séparés ne partagent aucun compteur de streak sans modification du schéma SQLite.
   - **Recommandation** : **1 observation suffit pour VERIFY manuel**, à condition qu’elle soit **strictement prouvée** (`COMPLETE` + `CLOSED` explicite + `--max-retries >= 1`).

2. **Preuve suffisante de disparition** :
   - Exécution `COMPLETE` (XML valide, `runstats/finished[@exit='success']`, hôte unique `up` correspondant à `target_ip`, `timedout != "true"`, `planned == recorded`).
   - État explicite du port cible == **`CLOSED`** (que ce soit en TCP via `tcp_scan_port_state` ou en UDP via un futur `udp_scan_port_state` — y compris pour `misconfig_detection.snmp_exposed` à `cli.py:1600`).
   - Tout autre état (`FILTERED`, `OPEN|FILTERED`, `UNKNOWN`, hôte `down`, timeout, erreur outil) → VERIFY **`PARTIAL` ou `FAILED`**, le Finding reste **`OPEN`**.

3. **Différences TCP vs UDP** :
   - Sur le principe : même règle formelle (`COMPLETE` + `CLOSED`).
   - Sur la mécanique réseau : en UDP, `CLOSED` exige un ICMP *Port Unreachable* (Type 3, Code 3), sujet au rate-limiting ICMP du noyau cible (ex. ~1/s sous Linux) si plusieurs ports UDP sont scannés simultanément, et au blocage pare-feu silencieux (`open|filtered`). Lors de VERIFY ciblé (1 port), le rate-limiting inter-ports ne joue pas et un paquet perdu retombe en `open|filtered` (conservé `OPEN`, donc sans faux `VERIFIED`). La vraie différence à imposer est : **en UDP, la tolérance à l’absence de réponse est nulle** (`open|filtered` ne ferme jamais un Finding), et `--max-retries` ne doit jamais valoir `0`.

4. **Éviter les transitions incorrectes et les faux nouveaux Findings (D13)** :
   - Pour `tcp_scan` et `udp_scan`, retirer `target_service` de `_finding_fingerprint` (`cli.py:1539`) : l’identité logique d’un port ouvert dans une session est `(session_id, target, module, category, target_ip, target_port)`. Pour `misconfig_detection.*`, `module` identifie déjà la règle (`target_service` y est redondant).
   - **Correction indispensable associée** : dans `_run_verify` (`cli.py:1726-1746`), si un Finding matche sur `(ip, port)` mais que `target_service` ou `service_version` a changé, il faut **recalculer** `enrich_findings()` et `get_explanation_for_finding()` plutôt que de figer `original.severity`, `original.cve_refs`, `original.cvss_score` et `original.evidence`.

---

## 5. Analyse critique de l’architecture CLI

### 5.1 Conflits de syntaxe vérifiés dans `cli.py`

- `-t` est déjà `--target` (`cli.py:819`) — `--t` est invalide/ambigu.
- **`-p` est déjà `--profile` (`cli.py:820`)** — angle mort majeur de DeepSeek ! Toute option `-p` façon `nmap -p` entrerait en collision immédiate avec `--profile`.
- `-s` est déjà `--session` (`cli.py:821`) ; `-y` est `--yes` (`cli.py:822`) ; `-v` au niveau racine est `--version` (`cli.py:224`).
- L’exemple DeepSeek `--ports tcp|udp|both` crée une collision sémantique avec le concept de liste de ports (`DEFAULT_PORTS`, `DEFAULT_UDP_PORTS`). Il faut distinguer `--protocols` (sélection de protocoles) et `--tcp-ports` / `--udp-ports` (plages numériques).

### 5.2 Comparaison des approches

| Critère | Options explicites sur `netlab scan` | Sous-commandes `ports`, `os`, `full` | Hybride progressive (recommandée) |
|---|---|---|---|
| **Compatibilité** | Totale (`netlab scan -t ...` inchangé) | Rupture sauf routage `invoke_without_command=True` (fragile avec `-t` en Typer/Click) | Totale |
| **Clarté UX** | Risque de combinaisons invalides si mal cadrées | Excellente séparation d’options par opération | Bonne si guidée par un `--mode` ou options dédiées propres |
| **Coût de maintenance** | Faible | Moyen (duplication d’options communes `--target`, `--session`, `--yes`) | Faible à moyen |

### 5.3 OS detection indépendante sans perte des résultats de ports

- **Observation critique du code actuel** : aujourd’hui, `fingerprint()` (`recon/device_fingerprint.py:64-157`) exécute `nmap -sn` **puis** `nmap -O --osscan-guess -oX - <ip>` (sans `-p` !) **avant** `tcp_scan` (`cli.py:960`). Conséquence : Nmap exécute un scan TCP implicite de 1000 ports dans `-O`, puis `tcp_scan` rescanne les ports TCP avec `-sV` !
- **Faisabilité d’une OS detection indépendante** :
  1. Elle ne dépend pas nécessairement de la persistance de 65535 états en DB : si l’on attache la passe OS à une `--session <id>` existante (ou si l’on ajoute un module `os_detection` dans `scan_outcomes` sans toucher aux `Finding` de `tcp_scan`/`udp_scan`), relancer l’OS ne détruit **aucun** résultat de ports déjà acquis (`findings` utilise `INSERT OR REPLACE` par `id`, et `scan_outcomes` a pour clé `(target_ip, module)`).
  2. Pour accélérer une passe OS ciblée (`-p <open>,<closed>`), il suffit au minimum de connaître 1 port ouvert et 1 port fermé — sinon Nmap `-O` effectue de toute façon sa propre découverte de ports (au prix d’un budget temps plus élevé).
  3. **Couplage à préserver** : `cli.py:1140-1145` passe l’OS détecté (`_asset_context`) à `enrich_findings()` pour les CVE `requires_version_confirmation`. Si l’OS est détaché de `DISCOVER` ou exécuté après `TCP`, l’orchestrateur `full` doit exécuter `DISCOVER (ping) → TCP/UDP → OS → CVE enrichment`, ou prévoir une ré-évaluation si l’OS est ajouté ensuite.

---

## 6. Analyse critique des politiques de timeout

### 6.1 Distinction des 6 couches

1. **Timeout processus Python** (`run_process(..., timeout)` / `subprocess.run`) : filet de sécurité dur (`terminate` puis `kill` après 5s dans `core/process_control.py:92-98`). Actuellement 300 s (TCP, `-sn`), 600 s (UDP), 60 s (`-O`).
2. **`--host-timeout` Nmap** : limite interne par hôte gérée par Nmap lui-même.
3. **Retransmissions / RTT Nmap** : `--max-retries`, `--max-rtt-timeout`, `--max-scan-delay` (aucun n’est borné aujourd’hui).
4. **Délais des probes `-sV`** : contrôlés indirectement par `--version-intensity` et bornés par `--host-timeout` (pas de flag `--version-timeout` dédié dans Nmap).
5. **Tentatives OS** : `--max-os-tries`, `--osscan-limit`.
6. **Deadline globale CLI** : absente aujourd’hui ; sur un `/24` à 50 hôtes, la boucle séquentielle (`cli.py:1018,1088`) peut dépasser plusieurs heures.

### 6.2 Réfutation partielle de l’hypothèse DeepSeek sur `--host-timeout` + XML finalisé

- DeepSeek affirme que `process_timeout > host_timeout` permet de « conserver des résultats partiels prouvables » dans un XML syntaxiquement complet.
- **Vérification technique** :
  - **En mono-hôte par sous-processus** (mode actuel de `tcp_scan`, `udp_scan` et `_run_nmap_os`) : lorsque `--host-timeout` expire, Nmap produit un XML syntaxiquement valide avec `<host timedout="true">` et `<runstats><finished/>`, **mais sans aucune table `<ports>`, `<service>` ni `<os>` pour cet hôte**. Aucun résultat de port n’est donc récupéré pour l’hôte expiré ! Le seul gain est de distinguer proprement un `host_timeout` d’un crash ou d’un `TimeoutExpired` Python.
  - **En multi-hôtes** (ex. `nmap -sn <cidr>`) : `--host-timeout` protège effectivement les *autres* hôtes du même processus Nmap en permettant à Nmap de terminer et d’écrire les résultats des hôtes non expirés. Mais attention : `_check_tcp_xml` (`detect/tcp_scan.py:596`) ne vérifie actuellement que `up_hosts[0]`, ce qui serait faux en multi-hôtes.
  - **Conservation réelle des partiels** : dans le pipeline actuel, la meilleure conservation des partiels est déjà la granularité **1 hôte = 1 unité persistée en SQLite au fil de l’eau** (`cli.py:1040-1044`). Lire un `stdout` tronqué après `TimeoutExpired` (`core/process_control.py:75`) est fragile : Nmap n’émet pas un XML valide avant de clore `<runstats>`, et tenter de réparer un XML tronqué est dangereux pour l’intégrité des preuves.
- **Aucune valeur arbitraire** (300 s, 600 s, retries, etc.) ne doit être figée avant exécution des scénarios de mesure en labo VM (hôte réactif vs hôte DROP total vs UDP `-sV` vs `-O`).

---

## 7. Comparaison des séquences de développement (A / B / C / D)

| Trajectoire | Risques principaux |
|---|---|
| **A → B → C** (recommandée par DeepSeek) | Corriger UDP, VERIFY UDP et les codes de sortie **avant** le contrat B force à inventer des statuts provisoires (ex. comment enregistrer `open\|filtered` dans `scan_outcomes` limité à `completed/failed/cancelled` ?) puis à réécrire `udp_scan.py`, `cli.py` et leurs tests en phase B. |
| **B → A → C** | Si B inclut d’emblée des migrations SQLite lourdes, des refontes de `Finding` et des changements HTML complets, le ticket initial devient trop gros et risque des régressions transverses avant même de corriger la faille critique UDP/VERIFY. |
| **D (hybride progressif)** | Tel que défini par DeepSeek (« A puis B, puis C »), D hérite exactement des risques de A → B → C. |

### Trajectoire recommandée (indépendante) : **Contrat minimal B0 + fixes purs → Propagation fiabilité (A+B1) → CLI & Timeouts mesurés (C)**

1. **Lot 1 — B0 (décisions de contrat verrouillées) + correctifs locaux sans changement de contrat** :
   - Valider D11 (mono-hôte/IP dans `_check_tcp_xml` + parsing), D12 (`int(portid)` + `1..65535`), validation `--target` (anti-injection d’options), correction de `os_confidence` jetée (`device_fingerprint.py:288-319`), correction de la collision TCP/UDP dans `misconfig_detection.py:87-88`, suppression de la contradiction `--version-intensity` sans `-sV` dans `udp_scan.py`.
2. **Lot 2 — Fiabilité unifiée de bout en bout (A + B1 fusionnés)** :
   - Contrat unique d’observation de scan (`PortScanResult` commun TCP/UDP : `execution_status`, `degradation_reason`, `port_states` incluant `<extraports>`, `findings`, `command_args`), validation stricte UDP (miroir de TCP adapté à UDP), propagation vers `scan_outcomes` (extension de `SCAN_OUTCOMES` sans casser le schéma T20 testé dans `tests/test_scan_outcomes.py:60-80`), VERIFY TCP/UDP/SNMP strict, identité VERIFY stable (D13 + ré-enrichissement CVE si version changée), et politique d’exit code `PARTIAL`.
3. **Lot 3 — Séparation CLI, découplage OS et budgets de temps (C)** :
   - Après mesures en labo VM uniquement : séparation explicite `--protocols` / `--os` / `--full` (sans conflit avec `-p/--profile`), découplage `DISCOVER (ping)` vs `OS`, `--host-timeout` / `process_timeout` / deadline globale calibrés sur mesures.

---

## 8. Autres défauts découverts dans le code (absents du rapport DeepSeek)

1. **`os_confidence` calculée puis ignorée (`recon/device_fingerprint.py:288, 302, 319`)** : `_detect_os()` renvoie `PROBABLE` ou `POSSIBLE`, mais `_parse_host()` affecte `host_confidence = Confidence.CONFIRMED` (1.00) au Finding `device_fingerprint`, en contradiction avec le commentaire de `detect/service_detection.py:373`.
2. **Contradiction `--version-intensity` sans `-sV` (`detect/udp_scan.py:57-61, 296`)** : `--version-intensity` est passé à Nmap sans `-sV` (sans effet côté Nmap), alors que `_extract_udp_service` attend `method == "probed"`.
3. **Collision TCP/UDP dans `detect/misconfig_detection.py:87-88, 195-197, 228`** : `by_port` et `ports_open` indexent par `target_port` sans vérifier `finding.module` (`tcp_scan` vs `udp_scan`). Un port `161/tcp` ouvert déclenche `_check_snmp_exposed` avec la preuve fictive `"Port 161/udp open"` !
4. **VERIFY fige les CVE/sévérités après mise à jour d’un service (`cli.py:1726-1746`)** : si `OpenSSH 7.4` passe à `OpenSSH 8.9` sur le port 22, `_finding_fingerprint` matche et `_run_verify` conserve l’ancienne `severity`, les anciens `cve_refs` et l’ancienne `evidence`, sans relancer `enrich_findings()`. De plus, tout nouveau Finding détecté pendant VERIFY (`persisted_new`) est scoré sans enrichissement CVE ni explication KB.
5. **Injection possible d’options Nmap via `--target` (`cli.py:819`, `detect/tcp_scan.py:427`, `detect/udp_scan.py:168`, `recon/device_fingerprint.py:177`)** : aucune validation syntaxique de `target` ni séparateur `--` avant `target`.
6. **Concurrence SQLite fragile (`core/database.py:151-156, 334, 803`)** : aucun `PRAGMA busy_timeout` ni timeout explicite > 5 s ; `PRAGMA journal_mode=WAL` est réexécuté à chaque `get_connection()`, exposant deux opérations concurrentes sur une même session à `database is locked`, et `INSERT OR REPLACE` sur `sessions` / `scan_outcomes` peut écraser des états si deux exécutions ciblent la même session.
7. **`TcpScanFindings.states` incomplet (`detect/tcp_scan.py:673-691`)** : `_parse_tcp_xml_with_states` ignore `<extraports>`, contrairement à `_parse_host_tcp_states` (`179-257`). Sur un scan de plage, les états des ports `closed`/`filtered` résumés par `<extraports>` sont donc perdus.
8. **Double scan TCP implicite + couplage OS → CVE (`cli.py:960, 1140-1145`)** : `fingerprint()` exécute `nmap -O` (qui scanne les 1000 ports TCP par défaut) *avant* `tcp_scan`, puis `service_detection.enrich_findings()` dépend de l’OS trouvé par `device_fingerprint` (`_asset_context`).
9. **Multi-hôtes : UDP tenté même si l’hôte est tombé en TCP (`cli.py:1018-1113`), et `Assessment Completeness` aveugle à UDP (`core/assessment.py:77-124`, `reports/generator.py:385-393`)** : l’indicateur de complétude HTML ne vérifie que `tcp_scan == "completed"`, et `_build_host_map()` (`reports/generator.py:357`) mélange ports TCP et UDP dans une même liste d’entiers sans protocole.
10. **Décodage locale dépendant de l’OS (`core/process_control.py:86`, `detect/udp_scan.py:173`)** : `locale.getpreferredencoding(False)` / `text=True` sur Windows (`cp1252`) ou conteneur Linux (`ASCII`) risque de corrompre ou faire échouer (`UnicodeDecodeError`) des XML Nmap contenant des bannières UTF-8.
11. **Perte de contexte d’audit dans `Evidence.raw` (`detect/tcp_scan.py:708`, `detect/udp_scan.py:260`)** : seul `<port>` est stocké ; `nmaprun/@args`, `<scaninfo>`, `<host><status>` et `<runstats>` ne sont pas rattachés à la session ni aux outcomes, empêchant de vérifier a posteriori si un résultat provenait d’un scan complet ou partiel.

---

## 9. Synthèse de collaboration inter-agents (réponse structurée)

### Points d’accord avec DeepSeek
- La faille critique D1/D2/D6 (UDP non validé + `open|filtered` indiscernable d’une absence + VERIFY UDP marquant à tort `VERIFIED`) est réelle et prioritaire.
- Les nouveaux constats D11–D17 sont confirmés dans le code (avec nuances de parcours sur D13 et D15).
- L’extension de `SCAN_OUTCOMES` sans modifier les colonnes de `scan_outcomes` évite une migration SQLite (et préserve `tests/test_scan_outcomes.py:60-80`).
- Aucun timeout ne doit être augmenté ou fixé arbitrairement sans campagne de mesure en labo VM.

### Désaccords techniques avec DeepSeek
1. **Validation UDP « miroir exact » de TCP** : **Non** pour la sémantique finale, **Oui** pour la validation structurelle XML (`nmaprun`, `runstats/finished`, `host up`, `timedout`, `scaninfo`, compte des ports `planned == recorded`). En UDP, `open|filtered` est un état normal et fréquent d’un scan pourtant `COMPLETE`, contrairement à TCP où l’ambiguïté reste exceptionnelle.
2. **Une ou deux observations pour VERIFY** : **Une seule observation complète avec `CLOSED` explicite** suffit pour un `rescan` manuel (contrairement à Sentinel Monitor qui est continu et automatique), à condition de ne jamais accepter `open|filtered` ou `filtered`.
3. **Activation de `-sV` par défaut en UDP** : **Réserve forte** — `-sV` sur `open|filtered` multiplie fortement la durée d’un scan UDP sur des hôtes filtrés. À décider après mesure (ou en opt-in / intensité légère ciblée uniquement si besoin).
4. **3 dimensions proposées** : la dimension A mélange complétude et cause (`TIMEOUT` vs `PARTIAL` + oubli de `CANCELLED`), et la dimension C mélange méthode (`table`/`probed`) et version (`known`/`none`). Il faut séparer complétude / raison d’arrêt / certitude port / certitude service / précision version.
5. **CLI `-p` / `--ports`** : DeepSeek a manqué la collision directe de `-p` avec `--profile` (`cli.py:820`) et l’ambiguïté entre `--ports tcp|udp|both` et les plages de ports.
6. **`--host-timeout` pour conserver les partiels** : en mono-hôte par sous-processus, `--host-timeout` ne conserve aucun port de l’hôte expiré. La conservation inter-hôtes existe déjà dans `_run_pipeline`.
7. **Séquence A → B → C** : préférer **B0 (contrat minimal) + fixes purs → A+B1 (propagation unifiée) → C (CLI/timeouts mesurés)** pour éviter de modifier deux fois UDP, VERIFY et `cli.py`.

### Hypothèses non démontrées (à vérifier en labo VM)
- Comportement exact de Nmap (`7.95` ou version installée en labo) sur `-sU` avec et sans `-sV` : durée réelle, contenu XML `<extraports>` sur 1 port vs 17 ports, `exit code` et `reason` sous Linux (root / non-root) et Windows (Npcap).
- Temps réel d’exécution de `nmap -O --osscan-guess` (avec 1000 ports implicites vs `-p <open>,<closed>`) sous le timeout actuel de 60 s (`recon/device_fingerprint.py:196`).
- Impact réel de `-sV` sur `DEFAULT_PORTS` et `DEFAULT_UDP_PORTS` face à un pare-feu `DROP` (scénarios 3, 8, 13 de la matrice VM DeepSeek).

### Tests nécessaires pour départager les propositions
En complément de la matrice VM DeepSeek (§ 9), ajouter impérativement :
1. **Test labo `-sU` vs `-sU -sV --version-intensity 3/5/7`** sur cible `DROP` (mesure durée + résolution réelle `open|filtered` → `open`).
2. **Test labo `nmap -O` (60 s)** sans `-p` vs avec `-p <open>,<closed>` sur hôte filtré / lent.
3. **Test unitaire VERIFY changement de version** (`OpenSSH 7.4` → `OpenSSH 8.9`) pour vérifier l’actualisation (et non la conservation figée) des CVE/sévérités.
4. **Test unitaire collision TCP/UDP dans `misconfig_detection`** (port 161/tcp ouvert sans 161/udp).
5. **Test unitaire `TcpScanFindings.states` avec `<extraports>`** et validation `portid` invalide / hors plage `1..65535`.
6. **Test multi-hôtes avec `--host-timeout` réel Nmap** (vérification du XML produit en mono-hôte vs multi-hôtes).

---

## 10. Décisions exactes à réserver au propriétaire

1. **Contrat de fiabilité** : validation du modèle corrigé (séparation `execution_status` + `degradation_reason`, états port Nmap complets, séparation `service_certainty` / `version_certainty`).
2. **`scan_outcomes`** : extension des valeurs de `outcome` sans changement de schéma (`completed`, `partial`, `failed`, `cancelled`, `not_run`, `unknown`) vs ajout de colonnes (`reason`, `udp_open_filtered_count`…) impliquant une migration et la mise à jour de `tests/test_scan_outcomes.py`.
3. **Politique `-sV` en UDP** : activé par défaut (coût latence après mesure VM), ou opt-in / réservé à certains profils, et correction immédiate du `--version-intensity` actuellement sans effet.
4. **Règle VERIFY** : confirmation qu’une seule observation `COMPLETE` + `CLOSED` explicite suffit pour `rescan` manuel (TCP et UDP), et comportement attendu lorsque la version d’un service change entre scan initial et VERIFY.
5. **Politique de code retour (`exit code`) sur `PARTIAL`** : `0` (compatibilité) vs code non-zéro distinct (ex. `2` ou `1`) pour `netlab scan` et `netlab findings rescan` (sans oublier le cas où 100 % des scans TCP/UDP échouent après une découverte réussie).
6. **Interface CLI** : options additives sur `netlab scan` (sans conflit avec `-p/--profile` ni `--ports`) vs sous-commandes, et autorisation de découpler `OS detection` de `DISCOVER` (impact sur `enrich_findings`).
7. **Politique de timeouts** : n’arrêter aucune valeur numérique avant les mesures labo VM ; valider le principe `process_timeout > host_timeout` + deadline globale multi-hôtes.
8. **Périmètre IPv6 et privilèges Windows/Linux** : traiter IPv6 en V1 dans SCAN-01 ou le maintenir hors périmètre V1 ; coordination avec `TOOL-01` pour le diagnostic de privilèges (`-sS`/`-sU`/`-O`).
9. **Découpage et ordre d’exécution** : validation de la trajectoire recommandée (Lot 1 B0+fixes purs → Lot 2 fiabilité unifiée → Lot 3 CLI/timeouts mesurés).
