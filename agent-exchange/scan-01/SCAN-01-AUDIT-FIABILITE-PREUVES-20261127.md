# SCAN-01 — Addendum d'audit de fiabilité des preuves

**Date :** 2026-11-27

**Objet :** G08, B04, sorties pytest, probes PASS et classification des 17 FAIL du bilan.

**Rapport parent préservé :** [SCAN-01-BILAN-SCENARIOS-A-H-20261127.md](./SCAN-01-BILAN-SCENARIOS-A-H-20261127.md)
**Plan de référence :** [SCAN-01-OWNER-VALIDATION-PLAN.md](./SCAN-01-OWNER-VALIDATION-PLAN.md)

Cet addendum complète le rapport parent sans le réécrire. Aucun verdict de sa matrice n'est modifié ici. Tous les essais supplémentaires décrits ci-dessous sont locaux : entrées XML contrôlées, faux Nmap, mocks au point de lancement réel ou bases SQLite temporaires. Aucun scan réseau n'a été exécuté pendant cet audit.

## 1. Environnement et limites

- Branche `a4-arena`, HEAD `163a73ceb9d20bc295b1f7f4a27169c0081ea7a3`.
- Environnement observé lors de la capture : Linux Mint 22.1, Python 3.12.3, pytest 9.1.1.
- Les commandes de test retirent `LD_LIBRARY_PATH` et utilisent `venv/bin/python`.
- **Distinction importante :** l'environnement shell observé pendant cet audit est Linux Mint, pas la machine Ubuntu décrite dans les anciennes preuves terrain. Aucun résultat de cette session n'est présenté comme un nouveau test terrain.
- État Git initial et final avant création de cet addendum : modifications préexistantes `M docs/IMPLEMENTATION-TRACKING.md`, `M docs/MASTER-REFERENCE.md` et répertoire non suivi `?? agent-exchange/`. Le répertoire contenait déjà les rapports SCAN-01 antérieurs.
- Les modifications de code, tests permanents, configurations système, bases utilisateur et baselines sont hors périmètre et n'ont pas été changées. Aucun commit, push ou changement de branche.

Les dates et heures ci-dessous sont celles conservées dans les sorties. Les probes exécutées avant la rédaction n'ont pas toutes un horodatage individuel enregistré ; aucun horaire précis n'est inventé.

## 2. G08 — `--target` commençant par un tiret

### Chemin de production vérifié

La commande CLI réelle `scan --target=-sV --yes` a traversé le parseur CLI puis le pipeline. Les appels Nmap étaient remplacés par un exécutable temporaire qui journalisait ses arguments et renvoyait des données synthétiques ; aucun socket ni trafic n'était possible par ce faux exécutable.

Pour le premier appel de découverte, l'argv observé était :

```text
["-sn", "-oX", "-", "-sV"]
```

Le pipeline a continué sur les données synthétiques et a atteint les étapes suivantes. Une probe complémentaire du constructeur TCP réel avait déjà enregistré la cible `-sV` à la fin de l'argv, sans séparateur `--` :

```text
["nmap", "-sV", "--version-intensity", "5", "-T3", "-oX", "-", "-p", "22", "-sV"]
```

Cela prouve que cette chaîne n'est pas protégée comme une cible positionnelle. Cela **ne prouve pas** qu'une cible arbitraire a été scannée ; aucun payload de scan ni exemple d'hôte tiers n'est testé ou fourni.

### Vérification du parseur Nmap sans cible

Commande exacte, exécutée le 2026-11-27 à 10:56:08 :

```bash
env -u LD_LIBRARY_PATH /usr/bin/nmap -sn -oX - -sV
```

Sortie observée (résumé XML et avertissement) :

```text
<nmaprun scanner="nmap" args="/usr/bin/nmap -sn -oX - -sV" ...>
<runstats><finished ... summary="Nmap done ...; 0 IP addresses (0 hosts up) scanned in 0.00 seconds" ... exit="success"/><hosts up="0" down="0" total="0"/>
...
WARNING: No targets were specified, so 0 hosts scanned.
```

Code retour : **0**. Aucun hôte cible n'était fourni ; zéro adresse a été scannée. Ce lancement a servi à constater l'interprétation de l'argument, pas à effectuer un scan.

**Attendu du plan :** valider ou terminer les options et obtenir un traitement déterministe/rejet d'une cible invalide.

**Observé :** `-sV` est transmis comme option Nmap et n'est pas traité comme une cible.

**Conclusion probante :** G08 reste **FAIL** vis-à-vis du contrat de validation. L'effet observé est une interprétation d'option et l'absence de cible, pas la preuve d'un scan de tiers.

**Correction de harness :** une première assertion attendait un code Nmap non nul en l'absence de cible. Nmap retourne en réalité 0 avec `0 hosts scanned` et un avertissement. Cette assertion était erronée ; elle a été remplacée par une vérification de l'avertissement et du nombre d'hôtes nul. L'erreur de harness ne constitue pas un résultat produit.

## 3. B04 — Timeout UDP pendant VERIFY

### Mécanisme effectivement utilisé

`detect/udp_scan.py::_run_nmap_udp` lance Nmap par `subprocess.run(..., timeout=600, capture_output=True, text=True)`. Il ne passe pas par `core.process_control.run_process`.

Le test permanent `tests/test_udp_scan.py::test_timeout_raises_udp_scan_failed` patche bien `detect.udp_scan.subprocess.run`, donc intercepte le mécanisme correct, mais ne couvre que l'appel direct à `udp_scan`. La probe complémentaire décrite ici traverse le chemin VERIFY complet.

### Probe VERIFY de bout en bout

- **Commande CLI exercée :** `findings rescan --session <session-temporaire> --finding <finding-temporaire>`, via le vrai Typer CLI.
- **Cible synthétique :** `192.0.2.10`, UDP/161. Cette adresse de documentation n'a pas été contactée.
- **Chaîne traversée :** `findings_rescan` → `_run_verify` → `_verify_control` → `udp_scan` → `_run_nmap_udp`.
- **Interception :** `patch("detect.udp_scan.subprocess.run", side_effect=subprocess.TimeoutExpired(...))`.
- **argv observé :** `["nmap", "-sU", "--version-intensity", "5", "-T3", "-oX", "-", "-p", "161", "192.0.2.10"]`.
- **Timeout transmis :** `600` secondes.
- **Code CLI :** `1`.
- **Sortie pertinente :** `VERIFY: FAILED`; le Finding initial reste `OPEN`.
- **Assertions :** exception de timeout interceptée par la dépendance réellement appelée, argv contient UDP/161 et la cible contrôlée, timeout vaut 600, code CLI non nul, statut persistant toujours `OPEN`.
- **Résultat attendu du plan :** échec/timeout explicite, aucun passage à `VERIFIED`.
- **Résultat observé :** conforme à l'attendu.
- **Verdict :** **PASS** pour cette simulation locale, non une validation de timeout terrain.

## 4. Résultats pytest — commandes et sorties complètes conservées

Environnement commun : Linux Mint 22.1, Python 3.12.3, pytest 9.1.1, `LD_LIBRARY_PATH` retiré. E2 et E4 ont été relancées uniquement afin de conserver leur sortie complète. E3 correspond à la sortie complète du run terminé précédemment.

### E2 — TCP, UDP et outcomes

Commande :

```bash
env -u LD_LIBRARY_PATH venv/bin/python -m pytest -q tests/test_tcp_scan.py tests/test_udp_scan.py tests/test_scan_outcomes.py
```

Sortie complète :

```text
........................................................................ [ 37%]
........................................................................ [ 74%]
..................................................                       [100%]
194 passed in 45.36s
```

Code retour : **0**. Résumé : 194 PASS, 0 FAIL, 0 SKIPPED, 0 erreurs.

### E3 — VERIFY, services, OS, misconfigurations, CLI et confirmations

Commande :

```bash
env -u LD_LIBRARY_PATH venv/bin/python -m pytest -q tests/test_verify.py tests/test_service_detection.py tests/test_device_fingerprint.py tests/test_misconfig_detection.py tests/test_cli_coherence.py tests/test_scan_confirmations.py
```

Sortie complète :

```text
........................................................................ [ 28%]
........................................................................ [ 56%]
........................................................................ [ 85%]
......................................                                   [100%]
254 passed in 300.90s (0:05:00)
```

Code retour : **0**. Résumé : 254 PASS, 0 FAIL, 0 SKIPPED, 0 erreurs.

### E4 — intégration pipeline

Commande :

```bash
env -u LD_LIBRARY_PATH venv/bin/python -m pytest -q tests/test_pipeline_integration.py::test_a4_pipeline_persists_real_findings_and_closes_session
```

Sortie complète :

```text
.                                                                        [100%]
1 passed in 3.30s
```

Code retour : **0**. Résumé : 1 PASS, 0 FAIL, 0 SKIPPED, 0 erreurs. Le test utilise un Nmap simulé et une base SQLite temporaire ; il ne valide pas le réseau terrain.

**Comptes des trois exécutions ci-dessus :** 449 exécutions de tests, 449 PASS, 0 FAIL, 0 SKIPPED et 0 erreurs. Ce total compte les exécutions de ces trois commandes, pas un nombre dédupliqué de tests de dépôt.

## 5. Probes classées PASS — attendu, observation et assertion

Les commandes de probes ad hoc étaient des blocs Python lancés via `env -u LD_LIBRARY_PATH venv/bin/python - <<'PY'`. Les extraits d'assertion ci-dessous décrivent les vérifications réellement effectuées ; les fichiers exécutables et DB étaient temporaires et supprimés automatiquement.

| Probe | Attendu | Observé | Assertion exécutée et portée |
|---|---|---|---|
| B01 — VERIFY UDP toujours ouvert | VERIFY `SUCCESS`; Finding original `OPEN`. | Code CLI 0, `VERIFY: SUCCESS`, `Findings VERIFIED: 0`, Finding persistant `OPEN`; argv UDP/161, timeout 600. | `assert result.exit_code == 0 and "VERIFY: SUCCESS" in result.output`; `assert stored.status == FindingStatus.OPEN`; comparaison structurée attendu/observé égale. XML fourni à `subprocess.run` patché ; pas de réseau. |
| B04 — VERIFY timeout UDP | VERIFY non-SUCCESS; Finding reste `OPEN`. | `VERIFY: FAILED`, code CLI 1, Finding `OPEN`; `TimeoutExpired` injectée à la primitive réellement utilisée puis convertie en échec de scan. | Assertions sur `run.call_args` (argv/timeout), code CLI et statut DB. Chemin CLI/VERIFY réel avec DB temporaire ; pas de réseau. |
| H03 — faux Nmap, argv | L'exécutable factice doit journaliser exactement les arguments reçus. | Log : `["-sV", "-p", "22", "192.0.2.10"]`, rc 0. | `assert direct.returncode == 0 and calls == [["-sV", "-p", "22", "192.0.2.10"]]`. Appel direct au faux binaire temporaire ; pas de vrai Nmap. |
| H04 — rc Nmap non nul malgré XML valide | TCP et UDP rejettent le processus avec rc 2, même si stdout contient du XML valide. | `TcpScanFailed` et `UdpScanFailed`; les argv contiennent respectivement `-sV` et `-sU`, avec ports 22 et 161. | `assert tcp_rejected and udp_rejected`; `assert len(calls) == 3 and "-sU" in calls[2]`. Vrais scanners, faux exécutable via `PATH`, pas de réseau. |
| H06 — OS accuracy | 90 → `PROBABLE`; 60 → `POSSIBLE`. | 90 → `("Linux", PROBABLE)`; 60 → `("Linux", POSSIBLE)`. | `assert os90 == ("Linux", Confidence.PROBABLE) and os60 == ("Linux", Confidence.POSSIBLE)`. Parseur local. |
| H06 / G09 — collision protocole | Une observation TCP/161 seule ne doit pas produire de preuve SNMP/UDP. | `detect_misconfigs` produit `snmp_exposed` avec texte `Port 161/udp open`. | `assert len(snmp) == 1 and "161/udp" in snmp[0].evidence.raw`. Entrée TCP construite localement, fonction réelle appelée ; pas de réseau. |

Les autres PASS des lignes H01, H05 et des suites E2/E3 sont des tests pytest permanents, avec assertions exécutées par ces tests ; ils ne sont pas des probes exploratoires sans assertion. Les simulations B05/B06 proviennent également des cas de test de la suite E3, et non d'une validation terrain.

### B02 — assertion corrigée, scénario FAIL

Le premier harness B02 avait pris à tort le comportement observé `VERIFIED` comme résultat attendu. Le scénario a été rejoué avec l'attendu contractuel du plan :

```text
attendu : VERIFY PARTIAL + Finding OPEN
observé : VERIFY SUCCESS + Finding VERIFIED
CLI rc : 0
assertions : l'observation diffère de l'attendu et le Finding est VERIFIED
```

La sortie CLI contient `UDP scan complete — no confirmed open UDP ports on 192.0.2.10.` puis `VERIFY: SUCCESS` et `Findings VERIFIED: 1`. Le subprocess UDP était contrôlé et la DB temporaire. Cette correction confirme l'écart de SentinelX ; l'erreur précédente était dans l'oracle du harness, pas dans la preuve observée.

## 6. Classification des 17 FAIL du bilan parent

La classification porte sur le comportement mesuré relativement aux critères du plan. « Défaut confirmé » ne constitue pas une autorisation de correction ni une décision d'architecture. Pour B07–B09, le propriétaire demeure l'autorité d'acceptation.

| Scénario | Classification du problème | Éléments probants et réserve |
|---|---|---|
| A05 | **Défaut confirmé de SentinelX** | Pipeline réel + faux Nmap accepte XML sans `runstats` comme `SUCCESS/completed`. XML contrôlé conforme au cas planifié ; aucune fixture suivie n'a été modifiée. |
| A06 | **Défaut confirmé de SentinelX** | Un hôte XML `timedout` est compté comme UDP `SUCCESS/completed`, au lieu de TIMEOUT/FAILED. Entrée contrôlée et pipeline réel ; pas de test réseau. |
| A07 | **Défaut confirmé de SentinelX** | XML sans table `<ports>` aboutit à `SUCCESS/completed`, au lieu de `INCOMPLETE`. |
| A08 | **Défaut confirmé de SentinelX** | Une table ne contenant qu'une partie des ports planifiés aboutit à `SUCCESS/completed`. |
| A09 | **Défaut confirmé de SentinelX** | Incohérence `scaninfo`/ports ignorée et résultat marqué `SUCCESS/completed`. |
| B02 | **Défaut confirmé de SentinelX** | XML `open|filtered` produit `[]`, VERIFY `SUCCESS`, Finding `VERIFIED`, contrairement à `PARTIAL` + `OPEN`. Harness corrigé et assertion contractuelle vérifiée. |
| B07 | **Comportement contraire au critère; acceptation produit réservée au propriétaire** | Version fraîche et anciennes CVE/sévérité/métadonnées coexistent. Le comportement de conservation est établi par simulation ; la validité réelle des CVE et la règle finale de réévaluation ne sont pas arbitrées ici. |
| B08 | **Défaut confirmé au regard du contrat d'identité du plan** | Service modifié sur le même port : ancien Finding `VERIFIED` et nouveau Finding `OPEN`, au lieu de préserver l'identité stable prévue. Simulation locale du chemin VERIFY. |
| B09 | **Conservation des métadonnées confirmée; applicabilité CVE exacte non établie** | Version fraîche OpenSSH 8.9 coexiste avec l'ancienne CVE dans le chemin simulé. Le cas est un Finding synthétique comme le prévoit le plan ; cette probe ne démontre pas indépendamment l'applicabilité réelle de cette CVE à une version externe. L'écart de réévaluation demeure, mais ne pas affirmer que la CVE est certainement invalide sur la seule base de ce test. |
| C10 | **Défaut confirmé de validation/parsing** | XML `portid="x"` provoque une `ValueError` non capturée dans `tcp_scan`; le test contrôlé traverse le parseur de production avec la seule primitive subprocess substituée. |
| C11 | **Défaut confirmé de validation/adressage** | XML `192.0.2.99` demandé pour `192.0.2.10` entraîne un Finding attribué à `.99`. Entrée XML contrôlée, fonction de scan réelle. |
| G01 | **Même défaut confirmé que C10** | La probe d'intégrité reproduit `ValueError` pour `portid="x"` ; doublon de scénario fonctionnel, compté séparément dans le total du plan. |
| G02 | **Défaut confirmé de validation** | Le parser de production accepte et retourne un Finding au port 0 alors que l'intervalle attendu est 1–65535. |
| G03 | **Défaut confirmé de validation** | Le parser de production accepte et retourne un Finding au port 70000. |
| G04 | **Même défaut confirmé que C11** | XML d'adresse différente attribué à `192.0.2.99` plutôt que refusé/attribué à la cible `.10`. Doublon fonctionnel compté séparément. |
| G08 | **Défaut confirmé d'interprétation/validation d'argument** | La CLI et le pipeline transmettent `-sV` comme option Nmap, et le binaire réel sans cible retourne rc 0 avec zéro hôte et avertissement. Pas de preuve de scan d'un hôte tiers. |
| G09 | **Défaut confirmé de séparation protocolaire** | Un Finding TCP/161 peut être converti par la fonction réelle en preuve `snmp_exposed` mentionnant `161/udp`. Entrée locale contrôlée. |

**Erreurs de dispositif de test identifiées, sans invalider les constats :**

1. Une assertion G08 initiale attendait rc non nul pour Nmap sans cible. L'observation réelle est rc 0, zéro hôte et avertissement. L'assertion a été corrigée ; le FAIL G08 repose sur l'argv et l'interprétation d'option, pas sur un code retour supposé.
2. Un premier comparateur B01 utilisait deux libellés de statut différents (« original OPEN » contre « OPEN ») et échouait sur la comparaison de chaînes. Le probe a été rejoué avec champs structurés et assertions d'état ; B01 passe.
3. Le premier oracle B02 prenait à tort `VERIFIED` pour attendu. Il a été corrigé pour attendre `PARTIAL`/`OPEN`; le comportement actuel `SUCCESS`/`VERIFIED` est alors prouvé comme écart.

Ces erreurs initiales relèvent des assertions/harness, pas de fixtures permanentes. Elles sont explicitement séparées des 17 résultats de comportement ci-dessus.

## 7. Conclusion et statut

- G08 reste **FAIL** ; preuve renforcée par le chemin CLI/pipeline avec faux Nmap et par la sortie du Nmap réel sans cible. Aucun trafic réseau.
- B04 reste **PASS** pour le scénario simulé ; le patch intercepte `subprocess.run`, le mécanisme utilisé par `_run_nmap_udp`.
- Les tests pytest listés passent, mais leurs succès ne valident pas à eux seuls les scénarios terrain.
- Les 17 FAIL du rapport parent restent inchangés. B07/B09 conservent les réserves d'interprétation et d'applicabilité indiquées.
- SCAN-01 n'est pas déclaré terminé. Aucun code, test permanent, configuration système, règle firewall, base utilisateur ou baseline n'a été modifié.
