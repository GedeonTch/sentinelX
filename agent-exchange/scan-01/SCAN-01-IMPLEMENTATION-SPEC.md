# SENTINELX — SCAN-01 — Spécification technique d'implémentation

**PROPOSITION — NON APPROUVÉE — AUCUN CODE IMPLÉMENTÉ**

**Date :** 2026-12-05
**Agent / modèle :** Kiro (Auto, sélection dynamique)
**Ticket :** SCAN-01 — fiabilité des scans TCP/UDP et gestion des résultats incomplets
**Statut :** OPEN — spécification soumise à examen indépendant puis au propriétaire
**Autorité :** aucune. Toutes les recommandations ci-dessous attendent une décision propriétaire.

**Base vérifiée :** branche `a4-arena`, HEAD `97fe2ca` (2026-12-05). Code lu : `detect/tcp_scan.py`,
`detect/udp_scan.py`, `core/process_control.py`, `core/scan_context.py` (LOT 1+2 acceptés, commit
`98f6992`), `cli.py` (VERIFY), `detect/misconfig_detection.py`. `core/scan_comparability.py`
(LOT 3) **non encore livré** — cette spécification en tient compte.

---

## 1. Contexte et problèmes confirmés

### 1.1 Origine

SCAN-01 a été ouvert par décision propriétaire du 2026-11-26 après les campagnes de scans
labo du 2026-11-26/27. Les constats sont consolidés dans quatre documents d'`agent-exchange/scan-01/` :
bilan des 79 scénarios (A–H), audit de fiabilité des preuves, consolidation des défauts confirmés,
et cross-review DeepSeek/Antigravity. Le plan de validation laboratoire du propriétaire décrit les
essais à exécuter.

### 1.2 Défauts confirmés (vérifiés dans le code au HEAD 97fe2ca)

| ID | Défaut | Preuve |
|---|---|---|
| **UDP-1** | XML UDP invalide → `[]` sans erreur de parsing distinguée (`_parse_udp_xml` retourne liste vide sur `ParseError`) | `udp_scan.py:197-215` |
| **UDP-2** | Aucune validation de complétude : `runstats`, `timedout`, `numservices`, tables absentes — tout XML parsable produit des Findings ou `[]` | `udp_scan.py` entier ; A05–A09 confirmés FAIL |
| **UDP-3** | `open\|filtered` et `closed` omis → `[]` ; message « UDP scan complete — no confirmed open UDP ports » sur un run non prouvé complet | `udp_scan.py:145-147` |
| **VERIFY-1** | `open\|filtered` UDP → disparition d'empreinte → Finding `VERIFIED` (B02, FAIL confirmé) | `cli.py` `_run_verify` |
| **VERIFY-2** | TCP `closed` explicite unique → `VERIFIED`, codes retour 0 **et 1** tolérés (`strict=False`) | `tcp_scan.py::_run_nmap_tcp` |
| **TCP-1** | `states` ignore `<extraports>` ; pipeline jette `states` (D5/N5) | `detect/tcp_scan.py::_parse_host_tcp_states` |
| **TCP-2** | `int(portid, 0)` : port invalide → 0, ou `ValueError` non capturée (D12) | `udp_scan.py:240`, `tcp_scan.py` |
| **ATTR-1** | `_check_tcp_xml` (l. 550) valide `up_hosts[0]` (l. 596-599) ; le parser `_parse_tcp_xml_with_states` traite tous les hôtes ; attribution non vérifiée par cible (D11, C11/C12) | `detect/tcp_scan.py:550-640` |
| **MIS-1** | `misconfig_detection` indexe par port seul : TCP/161 déclenche SNMP UDP (G09, FAIL confirmé) | `misconfig_detection.py` |
| **TARGET-1** | `--target=-sV` transmis tel quel → interprété comme option nmap (G08, FAIL confirmé) | `cli.py` → pipeline → argv |
| **CVE-1** | VERIFY recopie `cve_refs`, `severity`, `cvss`, `evidence`, `explanation` de l'original ; version fraîche sans réévaluation (B07/B09, FAIL) | `cli.py` fusion `dataclasses.replace` |
| **IDENT-1** | Fingerprint inclut `target_service` : SSH→HTTP = ancien `VERIFIED` + nouveau `OPEN` (B08, **arbitrage requis**) | `cli.py::_finding_fingerprint` |
| **OS-1** | `os_confidence` calculé par `_detect_os` puis ignoré : `host_confidence = Confidence.CONFIRMED` forcé inconditionnellement (N1) | `recon/device_fingerprint.py::_parse_host` l. 288/301-302 |
| **EXIT-1** | Pipeline `PARTIAL` → exit 0 ; découverte vide → `SUCCESS` exit 0 (D7/D8) | `cli.py::_run_pipeline` |
| **EVID-1** | `Evidence.command` synthétique ; pas d'argv ni de contexte de run (D9/D16, N9) | `udp_scan.py:246-249` et TCP |

### 1.3 Ce qui fonctionne et doit être préservé

- TCP : validation stricte existante (refus XML partiel), Findings persistés au fil de l'eau,
  hôtes terminés survivant à la défaillance d'un hôte ultérieur.
- `run_process`/`run_process_raw` (L1) : interruption propre, `ScanInterrupted` propagée,
  `RawNmapResult` structuré.
- `certify_tcp_run` (LOT 2 accepté) : `process_finished`/`coverage_certified` distincts,
  `per_target`, 257 tests.
- Découverte `-sn` et OS : XML distincts, `DiscoveryFailed`/`_has_os_match` distingués.

---

## 2. Périmètre et exclusions

### 2.1 Inclus (périmètre ticket : `detect/tcp_scan.py`, `detect/udp_scan.py`, `core/process_control.py`, plus consommateurs directs)

- Fiabilité des scans TCP et UDP du pipeline `netlab scan` : validation, complétude,
  états par port, attribution par cible, codes retour, timeouts, interruptions.
- Propagation des états vers : outcomes, VERIFY (consommation, pas refonte — voir §6),
  misconfig detection (index protocole), rapports, messages CLI.
- Validation des cibles et sécurisation des argv.
- Evidence et provenance (argv, fragment, contexte de run).
- Concurrence et persistance des résultats (couches scanner/outcomes).

### 2.2 Exclus

- **Sentinel Monitor** : cycle, notifications, événements, lifecycle (périmètre A1 distinct,
  déjà spécifié dans `docs/SENTINEL-TCP-STATES.md`).
- **TOOL-01 LOT 3** (comparabilité/évaluateur pur — `core/scan_comparability.py`) et
  **LOT 4** (adaptateurs, transport, branchement réel) : voir §6.
- Refonte de `Finding`, du schéma des sessions, de l'identité `session_id`.
- Les décisions C26/C28 du VERIFY (reportées, hors SCAN-01).
- Toute exécution d'essai laboratoire (autorisation + disponibilité du labo requises).

---

## 3. Les quatorze décisions propriétaire

Les 14 décisions listées par la cross-review (§9, D1–D14 de son registre) sont reprises ici
avec l'état vérifié du code, les options, les conséquences et une recommandation de Kiro.
**Aucune recommandation ci-dessous ne vaut approbation.** Pour chaque décision, le tableau
final §12 récapitule ce qui doit être tranché avant chaque lot.

### Décision 1 — Sémantique des statuts de scan

- **Problème** : le pipeline ne distingue pas achèvement, complétude, échec, annulation et
  inconnu. Un XML UDP partiel devient « completed/0 » ; un TCP partiel est refusé mais
  sans typage lisible en aval.
- **Comportement actuel vérifié** : chaînes ad hoc (« completed », exit 0 partout, messages
  « complete » non prouvés) ; `Completeness` existe dans `scan_context.py` (LOT 1) mais
  n'est consommé par aucun scanner.
- **Options** : (a) réutiliser l'enum `Completeness` du LOT 1 (COMPLETE/INCOMPLETE/FAILED/
  TIMEOUT/CANCELLED/UNKNOWN) pour chaque sous-scan, en ajoutant `NOT_RUN` au niveau phase
  pipeline ; (b) enum ad hoc SCAN-01.
- **Conséquences** : (a) cohérence TOOL-01, zéro duplication, mais couple SCAN-01 au
  calendrier L3 ; (b) indépendance totale mais duplication garantie et divergence future.
- **Recommandation Kiro** : **(a)** — `Completeness` est livré, testé (125+257 tests) et
  représente exactement ces états ; `NOT_RUN` reste un état de **phase pipeline**, pas de
  scanner, donc sans toucher au LOT 1.
- **Risques** : (a) dépendance de version au LOT 1 (déjà accepté, risque faible) ;
  (b) deux enums concurrents pour le même concept.
- **Décision propriétaire** : statuer sur l'ensemble {COMPLETE, PARTIAL (agrégat pipeline),
  FAILED, CANCELLED, NOT_RUN, UNKNOWN} et leurs raisons distinctes (par phase, par cible).

### Décision 2 — Conditions d'une conclusion d'absence / VERIFIED

- **Problème** : VERIFY conclut une disparition sur une absence de Finding, y compris issue
  d'un état incertain (`open|filtered`) ou d'un run non complet (A05–A09, B02, B04) ;
  TCP conclut sur un `closed` unique avec rc 0/1 toléré.
- **Actuel vérifié** : `cli.py:1756` — fingerprint absent → `VERIFIED` ; `strict=False`
  tolère rc 1 ; UDP `[]` sur XML invalide.
- **Options** : (a) exiger pour toute fermeture : certification de complétude du contrôle
  (périmètre LOT 2 déjà livré pour TCP) + état explicitement `closed` attribué + scope
  couvert ; (b) règle des 2 observations complètes consécutives (transposition du R2 Monitor) ;
  (c) statu quo (une observation, sans certification).
- **Conséquences** : (a) aligne le CLI sur le standard du Monitor sans exiger L4 ; (b)
  plus sûr mais exige une persistance inter-exécutions (proche L4) ; (c) conserve les
  faux VERIFIED démontrés.
- **Recommandation Kiro** : **(a)** pour le plancher minimal — la certification LOT 2
  rend (a) implémentable immédiatement pour TCP ; (b) comme cible dès L4.
- **Risques** : (a) un run complet avec `closed` reste une seule observation — si le
  propriétaire veut la double confirmation, (a) ne suffit pas ; (b) change l'usage CLI
  (fermetures plus rares).
- **Décision propriétaire** : le niveau de preuve d'une fermeture (une observation certifiée
  complète vs deux consécutives) et son applicabilité par protocole.

### Décision 3 — États UDP, `open|filtered`, réponses ICMP

- **Problème** : UDP réduit tout non-`open` à rien ; `open|filtered` n'est ni un open ni
  une absence ; les réponses ICMP port-unreachable (closed) et admin-prohibited
  (filtered) ne sont pas distinguées.
- **Actuel vérifié** : `_parse_udp_xml` ne crée un Finding que pour `state == "open"`.
- **Options** : (a) conserver les états par port (map états, comme `TcpScanFindings.states`)
  et ne jamais déduire d'absence sans run complet ; (b) ajouter `-sV` pour résoudre une
  partie des `open|filtered` (mesure D07 requise) ; (a+b) combinés.
- **Conséquences** : (a) sans `-sV`, les `open|filtered` restent indéterminés — honnête ;
  (b) coût de durée à mesurer (D07 : mesure labo prévue).
- **Recommandation Kiro** : **(a) immédiatement**, (b) **après mesure D07**, en opt-in.
- **Risques** : (b) allonge le scan UDP (600 s de budget déjà élevé).
- **Décision propriétaire** : politique `open|filtered` (indéterminé par défaut, opt-in
  `-sV`), interprétation des réponses ICMP third-party.

### Décision 4 — Certitude de port vs service/version vs OS

- **Problème** : `Finding.confidence` mélange certitude de port (CONFIRMED pour un
  handshake TCP) et identification de service (POSSIBLE sur bannière) ; la confiance OS
  calculée est écrasée (N1).
- **Actuel vérifié** : `_detect_os` retourne PROBABLE/POSSIBLE selon accuracy, puis
  `recon/device_fingerprint.py::_parse_host` (l. 302) force `host_confidence = Confidence.CONFIRMED` inconditionnellement ; D10 confirmé.
- **Options** : (a) trois axes séparés — certitude d'observation (port), méthode
  d'identification (table/probed/exact — déjà dans `@method`/`conf` XML), confiance OS
  (accuracy) ; les exposer séparément sans changer `Finding` (dans `evidence`/metadata) ;
  (b) restructurer `Finding` (exclu par périmètre).
- **Recommandation Kiro** : **(a)** — consommer `@method`/`@conf` existants dans le XML,
  corriger l'écrasement OS, sans toucher au contrat `Finding` (protégé).
- **Risques** : (a) l'information reste partiellement dans `evidence.raw` (à documenter).
- **Décision propriétaire** : sémantique exacte de `confidence` (port) et de la
  représentation service/version (méthode + confiance), et séparation hôte/OS.

### Décision 5 — UDP `-sV` et intensité

- **Problème** : `--version-intensity` transmis sans `-sV` (inerte, D3) ; la résolution
  des `open|filtered` UDP exigerait des sondes de version.
- **Actuel vérifié** : profils UDP sans `-sV`, intensité sans effet.
- **Options** : supprimer le flag inerte ; activer `-sV` par défaut ; opt-in par option.
- **Recommandation Kiro** : supprimer le flag inerte maintenant (lot 1, sans décision de
  produit) ; activer `-sV` **seulement** opt-in et après la mesure D07 du labo.
- **Décision propriétaire** : activation par défaut/opt-in/absence, après résultats D07.

### Décision 6 — Identité stable et recalcul CVE

- **Problème** : B07/B09 (CVE figées) et B08 (identité incluant `target_service`) —
  l'arbitrage B08 détermine la clé d'identité.
- **Actuel vérifié** : fingerprint = module+category+IP+port+service ; fusion recopiant
  les métadonnées antérieures.
- **Options** (B08) : (a) identité = (session, module/protocole, IP, port) — le service
  devient une donnée mutable mise à jour ; (b) identité incluant le service — SSH VERIFIED
  + HTTP OPEN est alors cohérent, B08 reformulé.
- **Recommandation Kiro** : **(a)** — un port est un sujet stable ; le changement de
  service est une évolution du même Finding (mise à jour + réévaluation CVE/sévérité depuis
  la version fraîche), ce qui résout B07/B09 dans le même mouvement.
- **Risques** : (a) perte de l'historique « ancien service » si non persisté séparément
  (conserver la provenance dans `evidence`) ; (b) fermeture par disparition confirmée (B08).
- **Décision propriétaire** : **B08 est un arbitrage produit explicite** — clé d'identité
  d'un Finding et sémantique de VERIFIED sur changement de service.

### Décision 7 — Evidence, argv, provenance, rétention

- **Problème** : `Evidence.command` synthétique (commandes jamais exécutées, N9) ;
  aucun argv ni contexte de run ; fragment `<port>` sans référence au run.
- **Actuel vérifié** : `command=f"nmap -sU -oX - -p {port} {host_ip}"` reconstruit.
- **Options** : (a) Evidence = argv réel (expurgé) + fragment + référence opaque au
  run (id/hash) sans dupliquer le XML ; (b) artifact store complet (XML persisté par run).
- **Recommandation Kiro** : (a) d'abord (le `RawNmapResult.argv_redacted` existe déjà) ;
  (b) différable (rétention à décider).
- **Décision propriétaire** : format, stockage, rétention (a minima la politique de
  conservation des XML de run).

### Décision 8 — `scan_outcomes` : migration ou non

- **Problème** : le suivi par phase exige plus que les 4 colonnes actuelles ; D-02
  verrouille `scan_outcomes` à 4 colonnes.
- **Options** : (a) garder 4 colonnes et stocker le détail (états par cible/phase) en
  JSON dans une colonne existante ou une table append-only distincte ; (b) évoluer le
  schéma (requiert une décision explicite levant D-02 pour cette table).
- **Recommandation Kiro** : **(a)** — table append-only `scan_run_details` distincte
  (cohérente avec l'esprit D-01/D-02 : pas de migration, pas de colonnes modifiées).
- **Risques** : (a) double lecture au rapport (outcomes + détails).
- **Décision propriétaire** : schéma exact (nouvelle table vs évolution), après proposition
  de l'implémenteur.

### Décision 9 — Politique de sortie CLI

- **Problème** : PARTIAL → exit 0 ; découverte vide → SUCCESS exit 0 (D7/D8).
- **Options** : exit 0 partout avec statut lisible ; codes distincts (1=PARTIAL,
  2=FAILED, 3=EMPTY) ; variable d'environnement de compatibilité.
- **Recommandation Kiro** : codes distincts avec un flag de compatibilité `--exit-ok-on-partial`
  temporaire, suppression après un cycle de release.
- **Risques** : casse d'automatisations existantes (d'où le flag).
- **Décision propriétaire** : codes de sortie et période de compatibilité.

### Décision 10 — Interface de scan et découplage OS

- **Problème** : `-O` s'exécute dans le pipeline avant TCP (coût, couplage N6) ;
  pas de commande OS seule.
- **Options** : garder le pipeline (statu quo, `-O` conservé) ; sous-commandes séparées ;
  options additives (`--with-os`, `--os-only`) sans nouvelle commande.
- **Recommandation Kiro** : options additives, ordre TCP→OS inversé (OS après TCP, en
  réutilisant les ports ouverts connus), après mesure E01-E07 du labo.
- **Risques** : changement d'UX ; coût réel du `-O` non mesuré avant le labo.
- **Décision propriétaire** : forme de l'interface et ordre des passes.

### Décision 11 — Timeouts, retries, budgets

- **Problème** : budgets globaux arbitraires (TCP 300 s, UDP 600 s, OS 60 s), aucun retry
  applicatif, timeout perd la sortie du run courant.
- **Actuel vérifié** : `run_process` kill l'enfant à l'expiration ; fragment courant perdu.
- **Options** : conserver les globaux ; budgets par phase + `--host-timeout` nmap
  transmis ; deadline de session. Toute décision chiffrée **après les mesures F/D07/E du labo**.
- **Recommandation Kiro** : paramétrer (constantes de configuration) sans fixer de
  valeurs ; mesurer au labo ; fixer ensuite.
- **Risques** : valeurs choisies sans mesure = même arbitraire qu'aujourd'hui.
- **Décision propriétaire** : valeurs et structure des budgets, après labo.

### Décision 12 — Formats de cible et sécurité argv

- **Problème** : G08 — `--target=-sV` interprété comme option nmap ; pas de grammaire
  de cible ; IPv6/hostname non spécifiés.
- **Options** : validation stricte (IP v4/v6, CIDR, hostname RFC) + rejet de toute valeur
  commençant par `-` ; terminateur `--` (comportement nmap à valider).
- **Recommandation Kiro** : validation stricte au CLI **avant** toute construction
  d'argv (rejet explicite), sans terminateur tant que non prouvé contre nmap.
- **Risques** : cibles légitimes exotiques rejetées (documenter les formes admises).
- **Décision propriétaire** : grammaire des cibles admises (IPv6 ? hostnames ? bornes CIDR).

### Décision 13 — Concurrence SQLite

- **Problème** : deux processus sur la même session (N7) — non reproduit comme défaillance
  fréquente, mais plausible.
- **Options** : interdire + verrou advisory ; sérialiser ; supporter.
- **Recommandation Kiro** : interdire (verrou de session au démarrage du pipeline,
  message d'erreur clair), support complet hors périmètre.
- **Risques** : usage légitime parallèle improbable ; coût faible.
- **Décision propriétaire** : politique (interdit/sérialisé/supporté).

### Décision 14 — Découpage et ordre SCAN-01

- **Problème** : un seul bloc SCAN-01 mélangerait corrections triviales (G08, G09) et
  refonte de la chaîne de résultats.
- **Options** : découpage en lots (voir §7) ; tout-en-un.
- **Recommandation Kiro** : découpage en 4 lots (§7), calé sur les décisions 1–13.
- **Décision propriétaire** : approuver le découpage et l'ordre.

---

## 4. Contrats fonctionnels et techniques

### 4.1 Contrat d'état d'un sous-scan (par cible, par protocole)

```text
ScanPhaseResult (nouveau, interne) :
  protocol           : tcp | udp
  target             : adresse demandée
  completeness       : Completeness (LOT 1)          # COMPLETE … UNKNOWN
  process_rc         : int | None
  timed_out / cancelled / launch_error : miroir RawNmapResult
  port_states        : Map[port, PortPhaseState]      # voir 4.2
  findings           : List[Finding]                   # inchangé, open seulement
  defects            : tuple[str, ...]                  # codes réutilisés du LOT 2
```

Règles :
- `completeness` provient **exclusivement** de `certify_tcp_run` (TCP, LOT 2 livré) ou
  de son équivalent UDP à créer (`certify_udp_run`, même forme, gate SCAN-01 exclue :
  UDP ne peut jamais être COMPLETE tant que la gate n'est pas définie — il est INCOMPLETE
  par construction, comme le prescrit le plan L3 §6.5/C.8 ; à distinguer de FAILED).
- Aucune fonction ne déduit une absence d'un état non `COMPLETE` — invariant grep-vable :
  toute lecture de `port_states` pour conclure « fermé » exige `completeness == COMPLETE`
  et `state == CLOSED` et `attribution == EXPLICIT`.
- `NOT_RUN` n'existe qu'au niveau phase pipeline (découverte refusée, phase non lancée).

### 4.2 États par port

Réutiliser le triplet livré (Attribution, StateOrigin, ObservedPortState) **en lecture**
depuis `scan_context` — SCAN-01 n'en redéfinit aucun. `open|filtered` →
`OPEN_OR_FILTERED` (indéterminé, jamais open, jamais absence). Les réponses ICMP
(`reason`/`reason_ttl` du XML) sont conservées dans le fragment, pas interprétées en
état additionnel.

### 4.3 Validation XML

- **TCP** : `certify_tcp_run` (livré) devient l'unique autorité. `_check_tcp_xml` est
  conservé pour la compatibilité scanner (refus d'un run), mais toute décision de
  complétude passe par le certificat.
- **UDP (nouveau)** : `certify_udp_run(raw, invocation)` — mêmes critères structurels
  (racine, runstats, hosts, scaninfo udp), **sans** `numservices == |scope|` comme
  condition de COMPLETE (gate absente) : COMPLETE impossible ; retourne
  `INCOMPLETE` + défauts, ou `FAILED`/`TIMEOUT`. Message unique exact :
  `UDP scan finished — SCAN-01 gate unavailable; coverage not certified.` (R2.2 §C.8).
- **Découverte/OS** : sous-runs distincts (LOT 2 les qualifie déjà) ; aucun n'est sommé
  avec TCP/UDP.

### 4.4 Codes retour Nmap

| rc | Interprétation |
|---|---|
| 0 | terminaison normale (ne prouve pas la complétude) |
| 1 | erreur nmap — **n'est plus toléré** pour TCP (`strict=True` dans les chemins scan/VERIFY) |
| autre/None | FAILED/UNKNOWN selon `launch_error`/`timed_out` |

`stderr` : diagnostic seulement, jamais parsé.

### 4.5 Cibles et argv

- Validation en entrée de `netlab scan` : IPv4, IPv6, CIDR (bornes /8../64), hostname
  RFC 1123 ; rejet de toute valeur préfixée `-` avec message explicite. Aucun
  assemblage shell — argv déjà en liste ; le terminateur `--` nmap n'est pas utilisé
  tant que non prouvé au labo.

### 4.6 Timeouts et budgets

Constantes de configuration (pas de valeurs figées avant labo) : budget par phase,
`--host-timeout` nmap transmis pour les cibles lentes, deadline de session optionnelle.
`ScanInterrupted` propagée sans conversion (contrat L1 inchangé, FU-4 résolu).

### 4.7 Evidence et provenance

`Evidence.command` = `RawNmapResult.argv_redacted` joint (réel, expurgé) ;
`Evidence.raw` = fragment `<port>` (inchangé) + clé `run_ref` (hash du run) ajoutée
dans `evidence` du contexte de session, sans duplication du XML par Finding.

### 4.8 Concurrence

Verrou de session (fichier advisory lock `~/.netlab/sessions/<id>.lock`) au démarrage
du pipeline ; deuxième processus refusé avec message. SQLite : `busy_timeout` explicite,
WAL une seule fois au bootstrap (N7).

### 4.9 Consommateurs

- **VERIFY** : `PARTIAL` par défaut ; `VERIFIED` uniquement sur décision 2 approuvée
  (certification + CLOSED explicite) ; disparition d'empreinte seule **jamais**
  suffisante.
- **Rapports** : affichage des phases avec complétude par cible ; `open|filtered`
  listés comme indéterminés ; `0 findings` + `INCOMPLETE` = « non prouvé », jamais
  « aucun port ouvert ».
- **Misconfig** : index `(ip, protocol, port)` ; SNMP exige UDP/161 observé.

---

## 5. Architecture proposée

```
cli.py (validation cible, exit codes)
  └─ _run_pipeline (phases : DISCOVER → TCP → UDP → OS optionnel)
       └─ par cible, par protocole :
            run_process_raw (UNE exécution) ──► RawNmapResult
            InvocationEvidence (au point d'appel)
            certify_tcp_run / certify_udp_run ──► RunCertificate
            ScanPhaseResult (états + findings + complétude)
       └─ agrégation : StatutPipeline {SUCCESS, PARTIAL(reasons), FAILED, CANCELLED, EMPTY}
       └─ outcomes 4 colonnes (inchangé) + scan_run_details (append-only, décision 8)
```

Principes :
1. **Une seule exécution nmap par (cible, protocole, phase)** — jamais de second run
   pour récupérer des preuves (contrat TOOL-01 §6/3).
2. Le certificat (LOT 2) est l'unique source de complétude ; SCAN-01 ajoute
   `certify_udp_run` en miroir, sans dupliquer la logique TCP.
3. Aucun enum nouveau là où `scan_context` en fournit un.
4. Les scanners publics (`tcp_scan`, `udp_scan`, `fingerprint`) conservent signatures
   et retours ; les états étendus transitent par un résultat interne (`*_with_phase`),
   même pattern que `tcp_scan_port_state`.

---

## 6. Répartition des responsabilités avec TOOL-01 L3

### 6.1 Découpage des tickets

| Responsabilité | Ticket | Contenu |
|---|---|---|
| Types, invariants, certification TCP | **TOOL-01 L3 LOT 1-2** (livré, accepté) | `scan_context.py`, `certify_tcp_run` |
| Comparaison/consolidation/évaluateur pur | **TOOL-01 LOT 3** (à venir) | `scan_comparability.py` : `compare`, `enrich`, `assess_verify_closure` — purs, fakes |
| Adaptateurs scanners → observations | **TOOL-01 LOT 4** (à venir) | branchement `run_process_raw`+certificats dans tcp/udp/discovery/OS, production d'`Observation`/handles, transport unique |
| Fiabilité de la chaîne scan (états, validation, propagation) | **SCAN-01** (présente spec) | `ScanPhaseResult`, `certify_udp_run`, cibles, budgets, evidence, concurrence, consommateurs |

### 6.2 Anti-duplication et anti-contradiction

- SCAN-01 **consomme** `Completeness`, `Attribution`, `StateOrigin`,
  `ObservedPortState`, `RunCertificate`, `InvocationEvidence` — jamais redéfinis.
- `certify_udp_run` (SCAN-01) et les adaptateurs UDP (LOT 4) partagent la même
  fonction : SCAN-01 la crée, LOT 4 la réutilise. Le LOT 4 ne réécrit pas
  `_run_nmap_udp` : il branchera sur l'exécution unique déjà en place.
- **Ordre d'intégration réaliste** :
  1. SCAN-01 lot 1 (invariants locaux) — indépendant, peut précéder LOT 3 ;
  2. TOOL-01 LOT 3 (évaluateur pur) — indépendant de SCAN-01 ;
  3. SCAN-01 lot 2 (chaîne d'états) — consomme LOT 2, prépare le terrain du LOT 4 ;
  4. TOOL-01 LOT 4 (adaptateurs) — s'appuie sur la chaîne SCAN-01 ;
  5. SCAN-01 lot 3 (CLI/UX/budgets mesurés) — après labo ;
  6. Intégration VERIFY réelle — après C26/C28, consomme LOT 3 + LOT 4 + SCAN-01.
- **Fichiers** : SCAN-01 touche `detect/tcp_scan.py`, `detect/udp_scan.py`,
  `core/process_control.py` (budgets), `cli.py` (validation cible, exit, messages),
  `detect/misconfig_detection.py` (index), `core/database.py` (nouvelle table,
  décision 8), `reports/` (affichage). Le LOT 3 ne touche **aucun** de ces fichiers
  (deux fichiers créés) — aucun conflit d'édition concurrente. Le LOT 4 touchera les
  mêmes scanners que SCAN-01 : **jamais en parallèle** avec les lots 2-3 de SCAN-01.
- **Une seule invocation nmap** : le contrat LOT 4 (transport unique) et le principe
  SCAN-01 5.1 sont le même invariant ; tout non-respect est un défaut bloquant des
  deux tickets.
- **Jamais d'incomplet promu complet** : l'invariant C.8 (UDP jamais COMPLETE sans
  gate) est partagé ; SCAN-01 l'applique au message, LOT 4 à l'observation.

---

## 7. Découpage en lots d'implémentation

| Lot | Contenu | Prérequis (décisions) | Risque |
|---|---|---|---|
| **1 — invariants locaux** | G08 (validation cible), G09 (index protocole misconfig), OS-1 (confiance OS — `recon/device_fingerprint.py::_parse_host`), UDP-1 (message + refus XML invalide), suppression flag `-sV` inerte, TCP-2 (portid typé par hôte), `strict=True` au chemin VERIFY | D12 (grammaire cible) seule ; le reste sans décision produit | faible |
| **2 — chaîne d'états** | `ScanPhaseResult`, `certify_udp_run`, états UDP par port, consommation `certify_tcp_run`, `scan_run_details` (append-only), Evidence argv+run_ref, propagation rapports/exit | D1, D3(a), D7, D8, D9 | moyen |
| **3 — VERIFY et identité** | conditions de fermeture (D2), identité B08 (D6), recalcul CVE (D6), fusion réévaluée | D2, D6, D13 | moyen-haut (touche `cli.py` VERIFY) |
| **4 — budgets et interface** | budgets paramétrés post-labo, options OS, deadline session | D5, D10, D11 (après labo) | moyen |

L'intégration VERIFY réelle avec l'évaluateur LOT 3 (branches C26/C28) reste un
chantier post-LOT 4, hors découpage ci-dessus.

---

## 8. Critères d'acceptation

Chaque critère est mesurable ; s1–s11 reprennent les scénarios exigés.

| # | Scénario | Attendu | Preuve |
|---|---|---|---|
| s1 | XML nominal TCP (une cible, ports planifiés, runstats success) | `COMPLETE`, findings open, états par port, certification | test unitaire + `certify_tcp_run` |
| s2 | XML tronqué / malformé (TCP et UDP) | `INCOMPLETE`/`FAILED`, message d'erreur, aucun « complete », aucune absence déduite | fixture |
| s3 | Timeout (TCP 300 s simulé) | `TIMEOUT`, findings des hôtes déjà terminés persistés, fragment courant perdu documenté | harnais `timeout_sim.py` |
| s4 | Annulation (`ScanInterrupted`) | `CANCELLED`, aucun raw fabriqué, exception propagée à la frontière | test L1 existant |
| s5 | rc inattendu (1, 2, None) | `FAILED`/`UNKNOWN`, jamais certification ni « complete » | fixture |
| s6 | UDP `open\|filtered` (port 161 silencieux) | état `OPEN_OR_FILTERED`, Finding absent, message « coverage not certified », VERIFY `PARTIAL` | fixture + test CLI |
| s7 | Réponse ICMP port-unreachable | état `CLOSED` attribué si et seulement si run complet ; sinon indéterminé | fixture `reason="port-unreachable"` |
| s8 | Cible partiellement analysée (2 cibles, 1 down) | `PARTIAL` avec raisons par cible, findings de la cible saine conservés | fixture multi-hôtes |
| s9 | Plusieurs cibles, complétudes différentes | statut agrégé = pire état, détail par cible dans `scan_run_details` | fixture |
| s10 | Absence de preuve suffisante (XML vide de ports, run incomplet) | aucun Finding fermé, aucun VERIFIED, rapport « non prouvé » | fixture |
| s11 | Propagation vers Findings et VERIFY | VERIFY ne prononce `VERIFIED` que sur (certification + CLOSED explicite) — la décision 2 approuvée ; sinon `PARTIAL` | test CLI de bout en bout |
| s12 | G08 : `--target=-sV` | rejet explicite avant construction d'argv | test CLI |
| s13 | G09 : TCP/161 seul | aucun Finding `snmp_exposed` | test misconfig |
| s14 | B02 rejoué : UDP `open\|filtered` en rescan | Finding maintenu `OPEN`, `PARTIAL` | test CLI (oracle corrigé) |
| s15 | B07/B09 : version fraîche | CVE/sévérité réévaluées selon la clé d'identité approuvée (D6) | test fusion |
| s16 | Sorties : PARTIAL/EMPTY | codes de sortie approuvés (D9), message de découverte vide sans preuve d'absence | test CLI |
| s17 | Concurrence : 2 pipelines même session | refus propre, verrou libéré | test intégration |
| s18 | Une seule exécution nmap par (cible, protocole) | compteur d'appels == 1 (fake) | espion |

**Invariant transversal (grep et test)** : aucune absence de résultat n'est interprétée
comme preuve de fermeture — vérifié par s2, s5, s6, s10, s11.

---

## 9. Plan de tests ciblés et de non-régression

- **Ciblés** (par lot) : `tests/test_scan_phase.py`, `tests/test_certify_udp.py`,
  extensions `tests/test_udp_scan.py`, `tests/test_tcp_scan.py`,
  `tests/test_misconfig_detection.py`, `tests/test_cli_scan_targets.py`,
  `tests/test_verify.py` **inchangé jusqu'au lot 3** (régression seule).
- **Régression obligatoire** à chaque lot :
  `tests/test_scan_context.py` (LOT 1+2), `tests/test_tcp_scan.py`,
  `tests/test_udp_scan.py`, `tests/test_scan_outcomes.py`,
  `tests/test_pipeline_integration.py`, `tests/test_process_control.py`,
  `tests/test_sentinel_monitor.py` (A1).
- **Aucune suite générale TOOL-01** (règle : campagne unique après tous les lots).
- Oracles : les scénarios s1–s18, plus les fixtures existantes des plans L3 (réutilisables).

---

## 10. Plan de validation laboratoire (VirtualBox — non exécuté)

Reprend le plan propriétaire existant (groupes INV/A–H, D01–D07, E01–E07, F, G).
Priorités pour les décisions pendantes :

| Essai | Objectif | Décision alimentée | Critère PASS |
|---|---|---|---|
| A03/A04 | UDP long + firewall DROP | D3, D11 | états et complétude conformes au contrat |
| A05–A10 | fixtures UDP incomplets | D1, D3 | plus aucun « completed/0 » |
| B01–B09 | VERIFY (notamment B02, B07, B08) | D2, D6 | oracles s11, s14, s15 |
| C04–C08 | `extraports`, multi-hôtes, adresse erronée | D1 (attribution) | états/attributions conformes |
| D07 | mesure `-sV` UDP (avec/sans) | D5 | durées comparées, états résolus |
| E01–E07 | OS, `-O` | D4, D10 | confiance OS séparée ; coût `-O` mesuré |
| F03/F04 | host-timeout, Ctrl+C réel | D11 | enfant terminé, statut `TIMEOUT`/`CANCELLED` |
| G08 | fake nmap (cible `-sV`) | D12 | rejet propre |

Chaque essai : XML + stdout + code retour + notes.md (ACTUEL/OBSERVÉ/CIBLE/VERDICT),
captures pcap limitées à la cible. Durée totale estimée : 4–6 h sur 2–3 sessions.
**Nécessite : autorisation propriétaire, labo disponible, snapshots préalables.**

---

## 11. Risques et dépendances

| Risque | Mitigation |
|---|---|
| Parallélisme SCAN-01 / LOT 4 sur les mêmes scanners | ordre d'intégration §6.2 verrouillé ; jamais deux lots actifs sur `detect/*` |
| Décision 6 (B08) différée | lot 3 de SCAN-01 retenu ; les lots 1-2 indépendants |
| Valeurs de budget arbitraires | aucune valeur figée avant labo (D11) |
| Compatibilité exit codes | flag temporaire (D9) |
| `scan_comparability` (LOT 3) non livré | SCAN-01 lots 1-2 n'en dépendent pas ; lot 3 dépend seulement de ses propres décisions |
| Régression A1 Monitor | suite `test_sentinel_monitor.py` obligatoire à chaque lot |
| Gate UDP absente | UDP jamais COMPLETE (invariant C.8) — documenté, pas contourné |

---

## 12. Décisions propriétaires à soumettre (récapitulatif)

| # | Décision | Avant quel lot | Recommandation Kiro |
|---|---|---|---|
| D-1 | Sémantique des statuts (réutiliser `Completeness` + `NOT_RUN` phase) | lot 2 | (a) réutilisation |
| D-2 | Niveau de preuve d'une fermeture (1 observation certifiée vs 2 consécutives) | lot 3 | (a) 1 certifiée maintenant, 2 en cible L4 |
| D-3 | `open\|filtered`/ICMP : indéterminé + opt-in `-sV` après D07 | lot 2 (a), lot 4 (b) | (a) immédiat |
| D-4 | Certitudes séparées (port/service/OS) | lot 1 | (a) sans toucher `Finding` |
| D-5 | UDP `-sV` | après labo | opt-in |
| D-6 | **B08** : clé d'identité + réévaluation CVE | lot 3 | (a) identité par port, service mutable |
| D-7 | Evidence : argv + run_ref (rétention à part) | lot 2 | (a) |
| D-8 | `scan_run_details` append-only | lot 2 | (a) nouvelle table |
| D-9 | Exit codes + compatibilité | lot 2 | codes distincts + flag |
| D-10 | Interface OS | après labo | options additives |
| D-11 | Budgets | après labo | paramétrer, mesurer, fixer |
| D-12 | Grammaire des cibles | lot 1 | validation stricte |
| D-13 | Concurrence session | lot 2 | interdire (verrou) |
| D-14 | Découpage 4 lots | immédiat | approuver §7 |

**Contradictions documentaires relevées** : (1) le plan de validation propriétaire
prévoyait des essais A05–A09 dont le harnasse heredoc n'a pas été conservé — les
oracles doivent être reconstruits en fixtures permanentes ; (2) le bilan classe B08
FAIL contre un critère (identité par port) que le fingerprint actuel contredit par
conception — arbitrage D-6 requis avant toute « correction » ; (3) le message UDP
« complete » actuel contredit R2.2 §C.8 — le remplacement (message exact) est déjà
prescrit et figure au lot 1.

---

*Spécification PROPOSITION — NON APPROUVÉE — AUCUN CODE IMPLÉMENTÉ. Le propriétaire
conserve toutes les décisions produit. Examen indépendant requis avant approbation.*
