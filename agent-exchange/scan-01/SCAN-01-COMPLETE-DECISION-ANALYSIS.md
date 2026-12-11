# SENTINELX — SCAN-01 — ANALYSE TECHNIQUE COMPLÈTE ET ARBITRAGE DES 14 DÉCISIONS

**Statut : ANALYSE TERMINÉE — RECOMMANDATIONS NON APPROUVÉES — AUCUN CODE IMPLÉMENTÉ**

**Date :** 2026-12-07
**Responsable de l'analyse :** Claude Opus 4.8 (architecte principal — niveau 1 de `docs/SENTINELX-AGENT-ROUTING-ARCHITECTURE.md`)
**Mission :** analyse, recherche technique externe et recommandations décisionnelles. Aucune implémentation.

**Base de code réellement examinée :**

```
Branche : a4-arena — HEAD b763ca1 (2026-12-08, vérifié via `git rev-parse HEAD`)
  (HEAD a avancé pendant la mission : 7614476 → b763ca1, travail credentials ;
   `detect/` et `core/process_control.py` sont identiques depuis 97fe2ca —
   toutes les vérifications de code ci-dessous restent valides)
Modifications locales non commitées (autres agents, préservées, non touchées) :
  agent-exchange/PROJECT-DOCUMENTATION-GOVERNANCE-RESOLUTION-PLAN.md,
  agent-exchange/tool-01/TOOL-01-L3-LOT-2-IMPLEMENTATION-SPEC.md,
  sentinel/README_sentinel_spec.md, tests/test_sentinel_baseline.py
  → aucune ne touche le périmètre SCAN-01
  Attention `cli.py` : le travail credentials y a été commité (7188c62, b763ca1) ;
  tout lot SCAN-01 touchant `cli.py` doit partir de ce HEAD et préserver
  `tests/test_creds_cli.py` / `tests/test_credential_vault.py` (§9.4)
```

**Écarts avec la spécification SCAN-01 existante** (entérinés ici, pas reproposés) :

| Fait | Portée |
|---|---|
| Le HEAD a avancé (`97fe2ca` → `7614476`) : T25 clôturé (consentement DISCOVER dédié, `34a9149`) ; TOOL-01 L3 lot 3 livré (`22f6b7a`, accepté individuellement 2026-12-06) | Le consentement global unique est remplacé par un consentement DISCOVER avant création de session ; TCP/UDP conservent leurs consentements par module (lignes 876-901 de `cli.py` au HEAD). Le « committer `cli.py` « non tracée » n'est plus conjoncturel : c'est désormais un **chevauchement structurel** à gérer (voir §9.4) |
| Le document `SCAN-01-D12-D14-DECISION-RECOMMENDATION.md` mentionné dans la mission | **Non disponible** dans `agent-exchange/scan-01/` (vérifié par inventaire du répertoire). Non reconstitué silencieusement |
| Défaut **VERIFY-2** de la spec (`strict=False` tolère rc=1 sur VERIFY) | **Périmé au HEAD** : `tcp_scan()` appelle `_run_nmap_tcp(strict=True)` (l. 343) et `tcp_scan_port_state` (l. 362-388) passe par `tcp_scan()`. La tolérance rc=0/1 (`strict=False`) n'existe plus que sur le chemin Sentinel Monitor (`sentinel/baseline.py:101`), hors périmètre SCAN-01. La « correctif `strict=True` au chemin VERIFY » du lot 1 Kiro est donc **inutile** — à retirer du lot |
| Défaut **EVID-1** | Confirmé des deux côtés : `tcp_scan.py:709` et `udp_scan.py:261` reconstruisent une commande synthétique (`nmap -sV -oX - -p {port} {ip}`) jamais exécutée telle quelle |

---

## 1. Synthèse exécutive

### 1.1 Le défaut central

Le défaut central de SCAN-01 n'est pas un bug de parsing : c'est une **chaîne de confiance rompue dans un seul sens**. `detect/udp_scan.py` accepte tout XML syntaxiquement parsable, ne crée un Finding que sur `state="open"` (l. 241-242), et retourne `[]` dans tous les autres cas — y compris quand le XML est tronqué, sans `<runstats>`, avec un hôte `timedout`, ou avec une table partielle (défauts A05-A09 confirmés). En aval, `_run_verify` (`cli.py`) conclut « disparition confirmée » dès qu'aucune Finding courante ne correspond à l'empreinte (l. 1752-1757) : **l'absence de résultat est lue comme preuve d'absence**. La fermeture B02 (Finding `VERIFIED` sur `open|filtered`) et la fermeture B03 (correcte par accident) partagent le même chemin de code.

Le reste des 14 décisions découle de cette même confusion entre **quatre faits distincts** que le produit mélange aujourd'hui :

1. *le processus nmap s'est terminé* (code retour) ;
2. *le run a couvert son périmètre* (complétude) ;
3. *tel port présente tel état* (observation attribuée) ;
4. *cette observation justifie de modifier l'état d'un Finding* (autorisation).

La garantie TCP partielle de `_check_tcp_xml` (`detect/tcp_scan.py:550-633`) montre que la distinction est déjà possible : elle valide `runstats/finished`, l'hôte `up` non `timedout`, et l'égalité entre ports planifiés (`scaninfo/@numservices`) et ports enregistrés. Le certificat `certify_tcp_run` (LOT 2, accepté) généralise cette logique. Le travail SCAN-01 consiste à **propager cette distinction jusqu'aux consommateurs** — outcomes, VERIFY, rapports, exit codes — et à la mirrorer côté UDP.

### 1.2 Regroupement des 14 décisions

| Groupe | Décisions | Nature |
|---|---|---|
| **A — Contrats de fiabilité** (transverses, lot 2) | D-1, D-3(a), D-7, D-8, D-13, D-2 | Définissent le vocabulaire et les preuves ; impactent stockage, rapports, VERIFY |
| **B — Sémantique produit** (lot 3) | D-6 (B08), D-2 | Changent le comportement observable de VERIFY ; B08 est l'arbitrage le plus lourd |
| **C — Durcissement local** (lot 1) | D-12, D-4 + corrections sans arbitrage (G09/G10, OS-1, UDP-1, TCP-2) | Aucune dépendance produit ; testable hors réseau par fixtures |
| **D — Reportables sans dette** (lot 4, post-labo) | D-5, D-10, D-11 | Toute décision prise avant les mesures E/F/D07 serait un arbitraire de plus |
| **E — Découpage** | D-14 | Conditionne tout le reste |

### 1.3 Position d'Opus en 10 lignes

1. Réutiliser `Completeness` (LOT 1) — aucun enum dupliqué (D-1a).
2. Toute fermeture = run **certifié complet** + état **CLOSED explicite** + **attribution EXPLICIT_PORT_ELEMENT** ; jamais une absence de Finding (D-2a).
3. UDP : conserver les états par port, `OPEN_OR_FILTERED` indéterminé, et **définir la gate UDP** (seul point où SCAN-01 peut étendre le contrat LOT 1, soumis au labo) (D-3a).
4. Confiances séparées : port / service / OS ; corriger l'écrasement OS-1 immédiatement (D-4a).
5. Retirer le flag `--version-intensity` inerte maintenant ; `-sV` UDP en opt-in **après D07** (D-5).
6. Identité d'un Finding par (session, module/protocole, IP, port) ; service mutable ; CVE et sévérité recalculées depuis la version fraîche (D-6a).
7. Evidence = argv réel expurgé + fragment `<port>` + `run_ref` opaque joignant `scan_run_details` (D-7a + D-8a).
8. `scan_outcomes` reste à 4 colonnes (D-02 verrouillée) ; détail dans une table append-only distincte (D-8a).
9. Exit codes distincts **sous flag de compatibilité** ; les valeurs par défaut préservent l'existant (D-9).
10. Découpage en 4 lots confirmé, avec une correction structurante : **le lot 3 de SCAN-01 n'attend pas TOOL-01 LOT 4** (il consomme les certificats LOT 2 et l'évaluateur LOT 3 désormais livré) ; LOT 4 reste interdit en parallèle sur `detect/*`.

### 1.4 Les trois désaccords avec la spécification Kiro

| # | Spec Kiro | Position Opus |
|---|---|---|
| 1 | Lot 3 SCAN-01 « prérequis : TOOL-01 LOT 4 livré ; sans LOT 4 les observations certifiées n'existent pas » | **Faux au HEAD** : `certify_tcp_run` (LOT 2) produit déjà les observations certifiées. LOT 4 branche les *adaptateurs* ; il n'est pas requis pour poser les conditions de fermeture. Le lot 3 SCAN-01 attend D-2/D-6, pas LOT 4 |
| 2 | « `certify_udp_run` sans condition de COMPLETE (gate absente) : COMPLETE impossible » | La gate UDP **est du ressort de SCAN-01** (cf. `C.8` : « Sans SCAN-01 jamais COMPLETE »). Recommandation : la définir au lot 2, **soumis à validation labo** (groupe A), pour que LOT 4 puisse enfin certifier l'UDP |
| 3 | Codes de sortie distincts par défaut + flag temporaire `--exit-ok-on-partial` | Compatibilité d'abord : défaut inchangé (PARTIAL → 0), flag `--strict-exit` opt-in (2=EMPTY, 3=PARTIAL), suppression du flag sur décision ultérieure. Aucune automatisation cassée sans décision explicite |

---

---

## 2. Analyse détaillée des 14 décisions

### D-1 — Sémantique des statuts de scan (COMPLETE / PARTIAL / FAILED / CANCELLED / NOT_RUN / UNKNOWN)

**Constat vérifié au HEAD.** Le pipeline mélange trois registres : des chaînes ad hoc dans `PipelineResult` (`"ok"`, `"partial"`, `"failed"`, `"cancelled"`, `"empty"`), des constantes session (`completed`/`failed`/`partial`), et l'enum `Completeness` livré par LOT 1 (`core/scan_context.py:49-55` : COMPLETE / INCOMPLETE / FAILED / TIMEOUT / CANCELLED / UNKNOWN) qu'**aucun scanner ne consomme**. `overall_status` (`cli.py:107-118`) agrège par le pire état mais sans raison par cible : un UDP « completed » au contenu incomplet et un TCP validé sont indiscernables en aval.

**Distinction structurante à acter.** Trois niveaux, souvent confondus dans les discussions :

- **Complétude** (voyage : l'instrument est fiable) : propriété d'un *run*, par (cible, protocole, phase). C'est `Completeness`.
- **Statut de phase** (le module a fait son travail sur toutes les cibles) : propriété d'une *phase* agrégée. `NOT_RUN` (phase non lancée — ex. TCP refusé au prompt, UDP jamais démarré) et `PARTIAL` (certaines cibles manquent) vivent **ici**, pas dans l'enum LOT 1.
- **Verdict de session** (ce que l'utilisateur retient) : `SUCCESS` / `PARTIAL` / `FAILED` / `CANCELLED` / `EMPTY` / `NOT_RUN`. Le mapping vers `close_session()` (l. 1309-1320) et vers les codes de sortie (D-9) en découle.

**Recommandation.** (a) : réutiliser `Completeness` inchangé. `INCOMPLETE` remplace « PARTIAL » au niveau run — un run terminé mais non couvert est `INCOMPLETE`, jamais « PARTIAL » (PARTIAL est un état de phase, pas de run). Ajouter `NOT_RUN` au niveau phase pipeline uniquement. `UNKNOWN` couvre les sessions anciennes et les données sans preuve : **jamais lu comme zéro** (cohérent avec le contrat existant `get_findings` → `result.session_findings = None`, l. 1328-1332).

**Conséquence UDP.** `Completeness` n'a pas de `PARTIAL` : c'est cohérent. Un run UDP qui a répondu pour 3 ports sur 5 sans complétude prouvée est `INCOMPLETE` ; un run UDP couvert est `COMPLETE` (si la gate est définie, voir D-3). Un run qui n'a jamais démarré (erreur de lancement) est `FAILED` avec `launch_error` — pas `NOT_RUN`.

### D-2 — Niveau de preuve pour une fermeture (VERIFY vs Sentinel Monitor)

**Constat vérifié.** `_run_verify` (`cli.py:1747-1757`) marque `VERIFIED` tout Finding dont l'empreinte est absente des résultats courants, sans condition de complétude côté UDP. Côté TCP, `run_tcp_control` (l. 1600-1619) distingue déjà `filtered` → PARTIAL et état inconnu → PARTIAL, et `closed` → SUCCESS : la **complétude du run sous-jacent n'est aujourd'hui pas exigée** — `_check_tcp_xml` valide la structure, mais rien ne vérifie que le port contrôlé était dans le périmètre demandé (défaut ATTR-1/C08).

**Tableau comparatif des trois niveaux de référence :**

| Niveau de preuve | Définition | Disponible |
|---|---|---|
| **N1 — Observation certifiée** | `certify_tcp_run` : `coverage_certified`, port `ATTRIBUTED` + `EXPLICIT_PORT_ELEMENT` + état `CLOSED` | Livré (LOT 2) pour TCP |
| **N2 — Port dans le scope effectif** | Le port contrôlé ∈ périmètre du run certifié | Vérifiable dès SCAN-01 lot 2 (via `certify_udp_run` + contrôle du port) |
| **N3 — Autorisation de changer le statut** | Décision C26 + évaluateur LOT 3 | Décision propriétaire non tranchée (hors SCAN-01) |

**Incohérence avec Sentinel Monitor.** Le Monitor exige **2 observations complètes consécutives** (`docs/SENTINEL-TCP-STATES.md` R2) parce qu'il est continu, persistant et qu'une fermeture y est destructive (retrait de `known_open`). VERIFY est un contrôle ponctuel à la demande ; y exiger deux cycles supposerait une persistance d'état inter-exécutions qui n'existe pas dans les sessions. Position Opus : **(a) plancher immédiat** — N1+N2 par protocole, TCP et (si gate) UDP — et acter explicitement la divergence avec R2 comme **réserve documentée**, à réaligner en cible (persistance des certificats dans `scan_run_details`, ce que D-8 rend possible) sans la déclarer obligatoire maintenant. La règle CORE reste commune : `[]` n'est jamais une fermeture (CA-9 du Monitor, INV-2 ci-dessous).

**Cas particulier UDP.** Tant que la gate UDP n'existe pas, un run UDP ne peut pas être `COMPLETE` (R2.2 §C.8) : donc **aucune fermeture VERIFY sur UDP n'est possible** — pas même sur `closed` ICMP explicite. C'est une conséquence mécanique honnête, pas un affaiblissement.

### D-3 — États UDP, `open|filtered`, réponses ICMP

**Constat vérifié.** `_parse_udp_xml` (`udp_scan.py:197-268`) : `if state != "open": continue` (l. 241-242) — `closed`, `filtered`, `open|filtered` disparaissent silencieusement. `_run_nmap_udp` (`l. 156-190`) rejette rc≠0 mais **ne valide rien** : pas de racine `nmaprun`, pas de `runstats/finished`, pas de `timedout`, pas de correspondance planifié/enregistré. Message de fin « UDP scan complete — no confirmed open UDP ports » (l. 147) non prouvé.

**Recommandation.** (a) immédiat + définition de la gate :

1. Conserver une carte `states: Dict[int, ObservedPortState]` par hôte (l'enum LOT 1 dispose déjà `OPEN_OR_FILTERED`, `FILTERED`, `NOT_OBSERVED`).
2. `certify_udp_run(raw, invocation)` — miroir structurel de `certify_tcp_run` : racine, `runstats/finished exit=success`, hôte unique `up` non `timedout`, `scaninfo[@protocol='udp']`, `numservices` = ports demandés, somme des états enregistrés (ports explicites + agrégats `extraports`) = planifiés. **Si et seulement si cette gate est définie par SCAN-01**, un run UDP complet peut être `COMPLETE` ; sinon `INCOMPLETE` (C.8 maintenu).
3. Réponses ICMP : `reason`/`reason_ttl` conservés dans le fragment, **jamais interprétés en état additionnel**. Un `closed` ICMP sur run non complet reste `NOT_OBSERVED`-anologue indéterminé.
4. `OPEN_OR_FILTERED` : jamais `open`, jamais absence. VERIFY → PARTIAL si le Finding original était un port `open` et que l'observation courante est `OPEN_OR_FILTERED` (corrige B02).

**Vérification externe.** Nmap documente que `open|filtered` signifie « incapacité à déterminer si le port est ouvert ou filtré » (Reference Guide, Description) et que le `closed` UDP dérive d'un ICMP port-unreachable (type 3 code 3), `filtered` d'autres codes (1, 2, 9, 10, 13 — table « IP Protocol Scan »). Le `timedout="true"` sur `<host>` et l'attribut `exit` de `<finished>` sont documentés (Nmap Output Formats, changelog). **Limite de transposition** : la structure réelle des `extrareasons` UDP hors fixtures n'est pas vérifiée — le repli `UNCERTAIN`/`INCOMPLETE` du Monitor s'applique.

### D-4 — Séparation des niveaux de confiance (port / service / version / OS)

**Constat vérifié.** Deux défauts distincts :

- **OS-1** : `recon/device_fingerprint.py` — `_detect_os` calcule correctement PROBABLE (≥85 %) ou POSSIBLE (l. 387-430), puis `_parse_host` l. 302 force `host_confidence = Confidence.CONFIRMED` (l. 302, après l. 288) : la confiance OS calculée est écrasée. Le `Finding.confidence` porte donc une **confiance de présence d'hôte** là où le consommateur (`enrich_findings(asset_context=...)`, `cli.py:1180-1185`) croit lire une confiance d'OS.
- **Service** : `_extract_service` (`tcp_scan.py:804-840`) mêle déjà méthode (`probed`/`table`) et version dans `Confidence` (CONFIRMED/PROBABLE/POSSIBLE) — sémantique de service, pas de port.

**Recommandation.** (a) : trois axes séparés, sans toucher `Finding` :

| Axe | Porteur | Valeurs |
|---|---|---|
| Certitude d'observation du sujet | `Finding.confidence` | hôte up (`device_fingerprint`) / port ouvert (`tcp_scan`, `udp_scan`) — inchangé |
| Méthode d'identification service | `evidence.raw` (l'attribut `method` est dans le fragment `<port>` conservé) | `probed` / `table` + `conf` XML |
| Confiance OS | `evidence` + `service_version` de la Finding `device_fingerprint` | `os_confidence` de `_detect_os` (PROBABLE/POSSIBLE) |

**Correction OS-1 sans arbitrage** : utiliser `os_confidence` là où la certitude OS est exposée (Finding fingerprint : confiance = présence d'hôte ; la confiance OS va dans `evidence`). Le message de découverte reste « trouvé » ≠ « OS identifié ».

### D-5 — Détection de version UDP (`-sV`, `--version-intensity`)

**Constat vérifié.** `PROFILE_FLAGS` UDP (`udp_scan.py:57-61`) passe `--version-intensity 5` **sans `-sV`** : l'option est documentée comme « intensity du scan de version, lors d'un scan de version (`-sV`) » (Reference Guide, Service and Version Detection) — donc **inerte**. `PROFILE_FLAGS` TCP (l. 59-63) inclut bien `-sV`.

**Recommandation.** Scinder :

1. **Immédiat, sans décision produit** : retirer `--version-intensity` des profils UDP (flag inerte = dette documentaire trompeuse).
2. **Après mesure D07** (labo) : `-sV` UDP en **opt-in explicite** (option CLI ou profil dédié). La doc Nmap indique que `-sV` peut résoudre certains `open|filtered` ; le coût (UDP `-sV` × probes sur ports silencieux) n'est pas mesuré — le budget UDP de 600 s le rend déjà risqué. **Ne rien activer par défaut sans la mesure.**

### D-6 — Identité des Findings et recalcul CVE (arbitrage B08)

**Constat vérifié.** `_finding_fingerprint` (`cli.py:1567-1583`) inclut `module`, `category`, `target_ip`, `target_port` **et `target_service`**. Conséquences en chaîne dans `_run_verify` :

- changement de service sur le même port (SSH → HTTP) : empreinte absente → ancien `VERIFIED` + nouveau `OPEN` (B08) ;
- même service, version différente : empreinte identique → fusion par `dataclasses.replace` (l. 1766-1780) qui **recopie `severity`, `cvss_score`, `cve_refs`, `evidence`, `explanation` de l'original** et ne conserve que `service_version` frais (B07/B09) : l'état affiche une version récente avec la sévérité et les CVE de l'ancienne.

**Analyse.** Un port est un **sujet stable** ; le nom de service et la version sont des **observations muables**. L'identité par service crée les trois défauts ci-dessus plus un quatrième : un service renommé par nmap (`httpd` → `Apache httpd`) fabrique artificiellement un cycle VERIFIED/NEW sans aucun changement réel sur la cible.

**Recommandation.** (a) : identité = (session, module/protocole, IP, port). Le service devient une donnée mutable du même Finding ; sur changement de version : réévaluation KB (`enrich_findings`), recalcul sévérité/CVSS/explication, rescoring (`score_findings` — déjà appelé en fin de VERIFY, l. 1786), et conservation de la provenance dans `evidence` (l'ancienne observation reste dans `evidence.raw` du Finding fusionné, la fraîche remplace `Evidence.command`/`raw` — à trancher finement : garder les deux, datés).

**Portée exacte du changement.** `_finding_fingerprint` est utilisé **uniquement par VERIFY** : l'identité des Findings (UUID) et le schéma ne bougent pas. Les contrats T21 (groupement par machine) et le scoring ne sont pas affectés structurellement. C'est donc un arbitrage produit lourd de sens mais **peu coûteux mécaniquement** — à condition de trancher aussi la recalculabilité CVE (voir §10).

### D-7 — Evidence et provenance

**Constat vérifié.** `Evidence.command` est synthétique (`tcp_scan.py:709`, `udp_scan.py:261`) ; aucun argv, aucun contexte de run. `RawNmapResult.argv_redacted` existe (LOT 1) et porte déjà l'argv réel expurgé. Côté OS, la commande annoncée mentionne `-O` même quand la passe OS a échoué (N9).

**Recommandation.** (a) : `Evidence.command` = `argv_redacted` réellement exécuté ; `Evidence.raw` = fragment `<port>` inchangé + clé `run_ref` (hash stable du run) ajoutée dans le contexte de session. **Jamais de XML dupliqué par Finding.** `run_ref` pointe vers une ligne de `scan_run_details` (D-8) : le lien DNS de la traçabilité. Conservation de l'option (b) (artifact store XML complet) comme extension ultérieure, non retenue pour V1 (rétention = coût + décision séparée).

**Vérification externe.** Python `subprocess` : `TimeoutExpired` porte la sortie partielle dans `stdout`/`stderr` quand la capture passe par des PIPE (`subprocess.run(capture_output=True)`) ; en revanche `core/process_control.py` (`_run_interruptible`, l. 98-124) écrit dans des fichiers temporaires et l'exception de `proc.wait()` ne porte aucune sortie — la sortie partielle y est **structurellement perdue**. Distinguer les deux chemins est nécessaire pour D-11 (ne pas promettre une conservation impossible sur le chemin interruptible).

### D-8 — Stockage et historique (`scan_outcomes`)

**Constat vérifié.** `scan_outcomes` a exactement 4 colonnes `(target_ip, module, outcome, open_ports)` (PRIMARY KEY (target_ip, module), `database.py:305-312`), verrouillée par **D-02** (« scan_outcomes reste strictement à quatre colonnes », LOT 1/L2/L3) ; `tests/test_scan_outcomes.py:71` assertent exactement ces 4 colonnes. Écriture par `INSERT OR REPLACE` (l. 816).

**Recommandation.** (a) : table append-only distincte `scan_run_details`, une ligne par (session, phase, cible, protocole, run_ref), avec : argv expurgé, code retour, `Completeness`, raisons/défauts, timestamps, durées. Conforme à **D-01** (tables append-only) et à D-02. Aucune migration : `CREATE TABLE IF NOT EXISTS`, idempotent (`get_scan_outcomes` inchangé). Les rapports lisent les deux tables ; `open_ports` reste le décompte public par compatibilité T20.

**Point de conception.** Ne pas stocker les listes de ports en JSON lourd (analyse V2.1 Antigravity : 746 Ko par ligne sur un scan 1-65535) : stocker la signature de scope + un résumé compact (plages).

### D-9 — Codes de sortie CLI

**Constat vérifié.** `cli.py:917-918` : seul `FAILED` sort en 1 ; PARTIAL et EMPTY sortent en 0 ; l'annulation sort en 130 (l. 898). La découverte vide crée un statut `EMPTY` (l. 1010-1012) mais **retourne `[]`** → `SUCCESS` → exit 0. Le statut `EMPTY` existe dans `PipelineResult` mais n'a aucun code.

**Recommandation.** Codes distincts, **sous flag de compatibilité** :

| Situation | Défaut (aujourd'hui) | `--strict-exit` |
|---|---|---|
| SUCCESS | 0 | 0 |
| FAILED | 1 | 1 |
| Discovery vide (EMPTY) | 0 | 2 |
| PARTIAL | 0 | 3 |
| CANCELLED / interrompu | 130 | 130 |

Justification du désaccord avec Kiro : basculer PARTIAL à 1 par défaut casserait toutes les automatisations existantes qui testent `$?` (le README décrit des usages scriptés). Un flag opt-in documenté, avec suppression annoncée après un cycle de release, donne le bénéfice sans la casse. Le flag est une décision de compatibilité, pas une nouvelle politique de statut.

### D-10 — Interface de scan et OS detection

**Constat vérifié.** `fingerprint()` (`recon/device_fingerprint.py:64`) fait `-sn` puis `-O --osscan-guess` par hôte (l. 133, 181-196), timeout 60 s, **avant** le TCP du pipeline (l. 1000). Pas d'option pour désactiver ou isoler l'OS. Le consentement DISCOVER est désormais dédié (T25, `34a9149`).

**Recommandation.** (a) conservatrice : garder la forme pipeline `discovery → TCP → UDP`, avec options **additives** (`--skip-os`, `--os-only`) introduites **après** les essais E01-E07, et inversion de l'ordre OS/TS **seulement si le labo mesure un gain réel** (hypothèse du double scan à vérifier : `-O` sur un hôte bouclé relance les ports ouverts/fermés connus — N6 non mesuré). `--os-only` doit réutiliser le contrat de consentement DISCOVER (un consentement par opération, T25) et ne jamais toucher aux Findings TCP existants.

### D-11 — Timeouts, retries et budgets

**Constat vérifié.** Budgets globaux codés en dur : TCP 300 s (`tcp_scan.py:431`, `462`), UDP 600 s (`udp_scan.py:174`), OS 60 s (`device_fingerprint.py:196`). `run_process` tue l'enfant à l'expiration. `--host-timeout` n'est pas transmis. Aucun retry applicatif. Deux pertes distinctes sur timeout : (i) chemin interruptible — sortie partielle structurellement perdue (fichiers temporaires, exception sans sortie, `process_control.py:98-124`) ; (ii) chemin standard — la sortie partielle existe (`TimeoutExpired.stdout`) mais `_run_nmap_tcp_strict` (`l. 466-468`) la jette et rend `None`.

**Vérification externe.** Nmap documente `--host-timeout` (« Give up on target after this long », Options Summary) ; un hôte expiré porte `timedout="true"` et n'a pas de table de ports complète (changelog / Output Formats). Nmap possède déjà ses propres retransmissions internes : un retry applicatif est un **choix** (prolongation du temps de scan), pas une sécurité — à ne pas ajouter sans mesure.

**Recommandation.** Ne fixer **aucune valeur chiffrée** avant le labo (D04/D07/F03/F04) : paramétrer (budget par phase en constantes de configuration), transmettre `--host-timeout` nmap lorsque le labo montre des cibles lentes, et corriger la perte de sortie partielle (au moins la documenter comme perte contractuelle ; idéalement persister le fragment du run courant dans `scan_run_details` même en TIMEOUT). Deadline de session : optionnelle, à mesurer.

### D-12 — Grammaire et validation des cibles

**Constat vérifié (G08, reproduction Antigravity).** `--target=-sV` : le pipeline transmet la chaîne `-sV` comme cible ; nmap l'interprète comme option, s'exécute **sans cible**, rend rc 0 avec `WARNING: No targets were specified`. Aucune validation avant construction d'argv. Pas d'injection shell (argv en liste), mais **injection d'options nmap** : les options nmap peuvent écrire des fichiers (`-oN chemin`, `-oX`, `-oG`, `-oA`) et charger des scripts NSE (`--script`) — la portée du risque dépasse la sémantique.

**Vérification externe.** La doc officielle : « Everything on the Nmap command-line that isn't an option (or option argument) is treated as a target host specification » (Reference Guide, Target Specification) — donc un jeton commençant par `-` est *toujours* consommé comme option. Aucun terminateur `--` n'est documenté pour nmap : **ne pas l'utiliser avant validation labo** (test G08 deuxième volet).

**Recommandation.** (a) : validation stricte à la frontière CLI (`netlab scan` et tout point d'entrée cible), avant toute construction d'argv :

| Forme | Admise ? |
|---|---|
| IPv4 simple / plage / CIDR `192.168.56.0/24` | oui |
| IPv6 / CIDR IPv6 | oui (module `ipaddress`, bornes /8../64 ou plages courtes) |
| Hostname RFC 1123 | oui, mais transmis à nmap en dernier argument, après validation stricte |
| Valeur commençant par `-` | **rejet explicite** |
| Autre (URL, liste vierge, guillemets) | rejet |

Une seule fonction de grammaire partagée (cli + pipeline + harnais de test), test G08 en faux-exécutable : `--target=-sV` rejeté avec code explicite et message, aucun argv construit.

### D-13 — Concurrence SQLite des scans

**Constat vérifié.** `sqlite3.connect()` sans `busy_timeout` explicite (défaut Python 5 s), `journal_mode=WAL` réappliqué par connexion, `INSERT OR REPLACE` sur `scan_outcomes` (l. 816). Deux processus sur la même session peuvent courir (workflows plausibles : pipeline + VERIFY, deux terminaux).

**Vérification externe.** SQLite : le WAL n'autorise qu'un seul écrivain ; les autres attendent le `busy_handler` (défaut Python 5 000 ms) puis retournent `database is locked` (SQLITE_BUSY) ; le WAL est persistant dans le fichier. `fcntl.flock` (POSIX) donne un verrou consultatif inter-processus relâché automatiquement à la mort du processus.

**Reconciliation avec N7.** La cross-review note que la corruption n'est pas « prouvée fréquente » : position Opus — **interdire** (verrou advisory `~/.netlab/sessions/<id>.lock` par `fcntl.flock`, refus clair d'un second pipeline sur la même session), + `busy_timeout` explicite + WAL posé une fois au bootstrap. Coût quasi nul, supprime la classe entière. Support du parallélisme réel = hors périmètre SCAN-01 (décision ultérieure).

### D-14 — Découpage et ordre des lots

La proposition Kiro en 4 lots est conservée **avec deux corrections** (désaccords §1.4) : le lot 3 n'attend pas TOOL-01 LOT 4, et la gate UDP est définie au lot 2 conditionnée au labo. Le découpage révisé est en §7. Ce que D-14 soumet au propriétaire : l'ordre et le contenu des lots — pas les valeurs techniques.

---

## 3. Tableau comparatif des options

| # | Décision | Option A (recommandée sauf mention) | Option B | Option C | Labo requis | Lot | Bloquant si différé |
|---|---|---|---|---|---|---|---|
| **D-1** | Statuts | Réutiliser `Completeness` + `PARTIAL`/`NOT_RUN` au niveau phase | Enum ad hoc SCAN-01 | Statuts chaînes ad hoc (statu quo) | Non | 2 | Oui |
| **D-2** | Fermeture | 1 observation certifiée complète + CLOSED explicite + attribution (plancher) | 2 observations complètes consécutives (R2 Monitor) | Statu quo (VERIFY sur absence) | Non (N1 déjà livré) | 3 | Oui (VERIFY faux) |
| **D-3** | UDP / ICMP | États par port + `OPEN_OR_FILTERED` indéterminé + définition de la gate UDP | États sans gate, UDP jamais COMPLETE | Ignorer les états (statu quo) | **Oui (groupe A)** pour la gate | 2 | Oui |
| **D-4** | Confiances | Axes séparés, `Finding` intact | Restructurer `Finding` (exclus périmètre) | Statu quo (écrasement OS) | Non | 1 | Non |
| **D-5** | UDP `-sV` | Retirer flag inerte maintenant ; `-sV` opt-in après D07 | `-sV` par défaut | Aucun `-sV` jamais | **Oui (D07)** | 4 | Non |
| **D-6** | Identité / CVE | Identité par port, service mutable, recalcul CVE | Identité par service (statu quo : B08/B07/B09) | Identité par port sans recalcul CVE | Non (mesure KB B09 souhaitable) | 3 | **Oui** |
| **D-7** | Evidence | argv réel + fragment + `run_ref` | Artifact store XML complet | Synthétique (statu quo) | Non | 2 | Non |
| **D-8** | Stockage | `scan_run_details` append-only (D-02 intact) | Évolution `scan_outcomes` (lève D-02) | Aucun détail | Non | 2 | Non |
| **D-9** | Exit codes | Codes distincts sous `--strict-exit` (défaut compatible) | Codes distincts par défaut | Statu quo (tout en 0) | Non | 2 | Non |
| **D-10** | Interface OS | Pipeline conservé + options additives post-labo | Sous-commandes séparées | Inversion TCP→OS immédiate | **Oui (E01-E07)** | 4 | Non |
| **D-11** | Budgets | Paramétrer sans valeurs ; fixer après F/D07/D04 | Valeurs immédiates (arbitraires) | Budgets fixes actuels | **Oui (F01-F08, D04, D07)** | 4 | Non |
| **D-12** | Cibles | Validation stricte CLI, rejet préfixe `-` | Terminateur `--` nmap | Aucune validation (statu quo) | Non pour (a) ; **G08 volet 2** pour (b) | 1 | **Oui (G08)** |
| **D-13** | Concurrence | Interdire par verrou advisory | Sérialiser (`busy_timeout` seul) | Supporter (deux écrivains) | Non | 2 | Non |
| **D-14** | Lots | 4 lots (révisés §7) | Tout-en-un | 5 lots | Non | Immédiat | **Oui** |

---

## 4. Recommandation d'Opus pour chaque décision

| # | Recommandation | Justification en une phrase | Changement de comportement observable |
|---|---|---|---|
| **D-1** | **A** — `Completeness` réutilisé ; `PARTIAL`/`NOT_RUN`/`EMPTY` au niveau phase/session ; `UNKNOWN` jamais lu comme zéro | Les états existent déjà, testés (125+257 tests LOT 1/2) ; dupliquer garantit la divergence | UDP « completed » incomplet devient `INCOMPLETE` ; messages changent |
| **D-2** | **A** — fermeture = run certifié + CLOSED explicite + attribution, par protocole ; divergence avec R2 documentée en réserve ; alignement 2 observations en cible | N1+N2 suffisent à empêcher les VERIFIED faux ; N3 relève de C26 hors SCAN-01 | UDP : plus aucune fermeture VERIFY ; TCP fermé sans couverture = PARTIAL |
| **D-3** | **A + gate** — états par port conservés, `OPEN_OR_FILTERED` indéterminé, ICMP en `reason` ; gate UDP définie par SCAN-01 si labo A validé | C.8 confie explicitement la gate à SCAN-01 | UDP peut devenir `COMPLETE` (si gate actée) ; B02/B03 tranchés |
| **D-4** | **A** — confiance port / méthode service / confiance OS séparées, sans toucher `Finding` ; correction OS-1 au lot 1 | L'information existe déjà (`@method`, `@conf`, `os_confidence`) ; aucun consommateur n'est cassé | Confiance OS affichée honnête ; `enrich_findings` contexte fiable |
| **D-5** | **A** — retrait `--version-intensity` inerte maintenant ; `-sV` UDP opt-in après D07 ; aucune activation par défaut | Décider sans mesure = même arbitraire que les budgets actuels | Aucun à court terme (le flag était inerte) |
| **D-6** | **A** — identité (session, module/protocole, IP, port) ; service/version mutables ; CVE/sévérité/explication recalculées et rescorées ; ancienne observation conservée dans `evidence` | Un port est stable ; le nom de service est une observation ; supprime B08/B07/B09 d'un coup | Changement de service = Finding mis à jour (plus de VERIFIED/NEW artificiel) |
| **D-7** | **A** — `Evidence.command` = argv réel ; `run_ref` → `scan_run_details` ; pas d'artifact store en V1 | La provenance réelle est possible immédiatement (`argv_redacted` LOT 1) | `evidence.command` cesse d'être fictif |
| **D-8** | **A** — table append-only `scan_run_details` ; `scan_outcomes` 4 colonnes intacte (D-02) | D-01/D-02 verrouillées ; les tests T20 assertent les 4 colonnes | Rapports peuvent détailler par cible/phase |
| **D-9** | **A** — codes distincts sous `--strict-exit` ; défauts actuels préservés ; suppression du flag sur décision ultérieure | Casser `$?` existants sans décision explicite est un risque produit inutile | Aucun par défaut ; opt-in donne 2=EMPTY, 3=PARTIAL |
| **D-10** | **A** — pipeline conservé ; `--skip-os`/`--os-only` additifs après E01-E07 ; inversion OS↔TCP seulement si mesurée | Le coût `-O` est inconnu ; l'UX existante est stable et testée (T25) | Options nouvelles, comportement existant inchangé |
| **D-11** | **A** — paramétrer, mesurer (F/D04/D07), puis fixer ; documenter la perte de sortie partielle comme contrat ; `--host-timeout` seulement si utile démontré | Nmap a ses propres retransmissions ; toute valeur sans mesure est un arbitraire | Aucun à court terme (constantes de configuration) |
| **D-12** | **A** — grammaire stricte à la frontière CLI ; rejet de tout préfixe `-` ; pas de `--` avant validation | La doc nmap rend le terminateur non fiable ; l'injection d'options nmap inclut l'écriture de fichiers | `--target=-sV` refusé explicitement |
| **D-13** | **A** — verrou advisory + `busy_timeout` explicite + WAL au bootstrap ; second pipeline refusé | Supprime la classe de risque entière pour un coût nul | Deux pipelines simultanés sur une session = refus clair |
| **D-14** | **A** — 4 lots révisés (§7) ; lot 3 non bloqué par LOT 4 ; gate UDP au lot 2 conditionnée au labo | Les certificats existent déjà (LOT 2) ; l'évaluateur pur aussi (LOT 3 livré) | Ordre : D-14/D-12 d'abord, puis chantiers |

---

## 5. Dépendances entre décisions

### 5.1 Arcs principaux

- **D-12 → tout.** La validation de cible doit précéder toute construction d'argv : elle conditionne le lot 1 et les tests G08 de tous les lots suivants.
- **D-1 → D-9.** Les codes de sortie n'ont de sens que si les statuts qu'ils encodent sont définis ; EMPTY doit être un statut de session de premier plan pour mériter son code.
- **D-1 → D-3(réciproque).** Les états UDP par port n'ont de valeur que si la complétude existe ; la complétude UDP n'existe que si la gate est définie. Décider D-3 sans D-1 produit une carte d'états non certifiés.
- **D-3 (gate) → D-2 (UDP).** Aucune fermeture UDP n'est possible sans gate ; avec gate, D-2 s'applique à l'UDP par le même mécanisme que TCP.
- **D-2 × D-6.** D-6 choisit ce que « le même Finding » veut dire ; D-2 choisit quand il se ferme. Incohérents si : identité par service (D-6b) + fermetures strictes (D-2a) — un changement de service produirait un VERIFIED sur un port **toujours ouvert**, ce que D-2 interdit. Les deux doivent être (a) ensemble, ou (b) ensemble.
- **D-7 × D-8.** `run_ref` est la clé de jointure : la décider seule d'un côté casse la traçabilité de l'autre.
- **D-9 × D-10.** Les budgets/options par phase ne sont cohérents qu'une fois l'interface explicite (`--os-only` = code de sortie propre).
- **D-13 × D-8.** L'append-only multi-processus est exactement ce que le verrou de session doit rendre impossible ; écrire les deux ensemble.
- **D-5 → D-11** (sens inverse faible) : si `-sV` UDP est activé un jour, le budget UDP doit être revu en conséquence.
- **D-14 = gate de tout le reste** : sans découpage approuvé, aucun lot ne démarre.

### 5.2 Contradictions apparantes résolues

| Tension | Résolution recommandée |
|---|---|
| VERIFY strict (D-2a) vs MonitorR2 (2 observations) | Acter la divergence comme réserve ; cible d'alignement via persistance des certificats (D-8), pas comme exigence immédiate |
| « UDP jamais COMPLETE » (C.8, LOT 1-3) vs D-3 (fermeture UDP un jour) | La gate est du ressort SCAN-01 ; tant qu'elle n'est pas actée après labo, C.8 tient |
| `scan_outcomes` figée (D-02) vs besoin de détail (D-1/D-9) | Table append-only distincte (D-8a), lecture jointe |
| Messages UDP actuels (« complete ») vs D-1/D-3 | Message exact R2.2 conservé jusqu'à l'acte de la gate ; ensuite message de complétude réelle |

---

## 6. Architecture et invariants transversaux recommandés

### 6.1 Invariants communs à TCP et UDP (grep-ables, à encoder en tests)

| INV | Énoncé | Vérification |
|---|---|---|
| **INV-1** | Aucune absence de résultat n'est une preuve d'absence : une conclusion de fermeture exige `completeness == COMPLETE` **et** état `CLOSED` **et** `Attribution.ATTRIBUTED` + `StateOrigin.EXPLICIT_PORT_ELEMENT` | Test invariant : grep sur les chemins de fermeture |
| **INV-2** | `[]` sur un run non complet = « non prouvé », jamais « aucun port ouvert » (CA-9 Monitor) | Fixtures A05-A09 |
| **INV-3** | `OPEN_OR_FILTERED` ne conclut jamais rien (ni ouvert ni fermé) | Fixture port 161 silencieux |
| **INV-4** | UDP non certifiable sans gate actée ; message R2.2 exact tant que la gate n'est pas actée | Test d'égalité stricte du message |
| **INV-5** | Une seule exécution nmap par (cible, protocole, phase) ; aucun second run pour « récupérer » des preuves | Compteur d'appels (faux nmap) |
| **INV-6** | Tout défaut local isole sa cible ; jamais de réparation d'XML ; `ScanInterrupted` se propage sans jamais fabriquer de `RawNmapResult` | Tests existants L1 |
| **INV-7** | Les index de règles et de rapports sont `(ip, protocole, port)` — jamais le port seul | Test G09 négatif (TCP/161 seul) |
| **INV-8** | Provenance : `Finding.evidence.run_ref` → ligne `scan_run_details` (argv, rc, complétude) ; aucun Finding sans run_ref vérifiable | Test de jointure |
| **INV-9** | Données anciennes / absentes = `UNKNOWN`, jamais 0 ni CLOSED | Test de lecture de session ancienne |
| **INV-10** | Aucun statut de phase n'est déduit d'une phase non exécutée (`NOT_RUN` explicite) | Test prompt refusé |

### 6.2 Forme cible de la chaîne

```
cli.py  (validation cible D-12, exit codes D-9, consentements T25)
  └─ _run_pipeline  — phases : DISCOVER → TCP → UDP → (OS optionnel D-10)
       └─ par cible, par protocole, par phase :
            run_process_raw        → RawNmapResult (UNE exécution, INV-5)
            certify_tcp_run / certify_udp_run → RunCertificate (complétude)
            ScanPhaseResult        { protocol, target, completeness, rc,
                                     port_states, findings, defects, run_ref }
       └─ Outils : `(ip, protocol, port)`, enrich (service_detection)
       └─ VERIFY  : PARTIAL par défaut ; VERIFIED seulement si
                    (certification COMPLETE + CLOSED explicite + attribution)
       └─ Persistance : scan_outcomes (4 col, inchangé) + scan_run_details
                         (append-only, jointe par run_ref)
       └─ Rapports : phases avec complétude par cible ;
                     `open|filtered` listé indéterminé ;
                     « 0 finding + INCOMPLETE » = « non prouvé »
```

### 6.2bis Cohérence VERIFY ↔ Sentinel Monitor

- **Partagé** : le vocabulaire d'états (`Closed`, `Filtered`, `OpenOrFiltered`), le refus de déduire d'une absence, l'attribution `extraports` (le parser Monitor `_parse_host_tcp_states`/`HostTcpObservation`, `tcp_scan.py:130-263`, est **le** parser de référence — le pipeline doit le réutiliser au lieu de son `states` actuel qui ignore `extraports`, défaut TCP-1).
- **Divergent, acté** : nombre d'observations (1 certifiée vs 2 consécutives), justifié par la nature ponctuelle de VERIFY ; divergence à réduire en cible par la persistance des certificats (D-8), pas par un durcissement immédiat.
- **Non partagé (frontière) : `A1` (Monitor) ne change pas de sémantique du fait de SCAN-01 ; `test_sentinel_monitor.py` est une régression obligatoire de chaque lot.

---

## 7. Répartition proposée en lots

### Lot 1 — Invariants locaux (décisions : D-12, D-4 ; corrections sans arbitrage)

| Élément | Fichier | Décision |
|---|---|---|
| G08/G10 — validation cible avant argv | `cli.py` (+harnais) | **D-12** |
| G09/G10 — index règles `(ip, protocol, port)` | `detect/misconfig_detection.py` | aucune |
| OS-1 — confiance OS non écrasée | `recon/device_fingerprint.py` | **D-4** |
| UDP-1 — message + refus XML invalide | `detect/udp_scan.py` | aucune |
| TCP-2/G01 — `portid` typé par hôte | `detect/tcp_scan.py`, `detect/udp_scan.py` | aucune |

**Retiré du lot 1 par rapport à la spec Kiro** : le « `strict=True` au chemin VERIFY » (déjà effectif au HEAD, §1). **Aucune** modification de `cli.py` VERIFY ici : uniquement validation d'entrée.

**Critères d'acceptation** : (1) `--target=-sV` rejeté avec message explicite, aucun argv construit (faux nmap) ; (2) TCP/161 seul → aucun `snmp_exposed` ; (3) Finding device_fingerprint : confiance = présence, certitude OS exposée ; (4) XML UDP invalide/tronqué → échec typé + message R2.2 ; (5) `portid` invalide → erreur typée de l'hôte, hôtes suivants traités.
**Non-régression** : `test_tcp_scan.py`, `test_udp_scan.py`, `test_misconfig_detection.py`, `test_device_fingerprint.py`, `test_cli.py`, `test_sentinel_manager.py`, `test_scan_outcomes.py`, `test_cli_coherence.py`.
**Risque** : faible. Aucun contrat public touché.

### Lot 2 — Chaîne d'états et preuves (décisions : D-1, D-3(a + gate si labo A acté), D-7, D-8, D-9, D-13, D-5 retrait flag)

| Élément | Fichier |
|---|---|
| `ScanPhaseResult`, consommation `Completeness`/`RunCertificate` | `core/` (nouvelle unité interne) + `detect/tcp_scan.py`, `detect/udp_scan.py` |
| `certify_udp_run` (gate, miroir TCP) + états UDP par port | `core/scan_context.py` (extension de certification UDP — à acter, cf. §9.2), `detect/udp_scan.py` |
| Réutilisation du parser Monitor `_parse_host_tcp_states` dans le pipeline | `detect/tcp_scan.py` |
| `scan_run_details` append-only + API lecture jointe | `core/database.py` |
| `Evidence.command` = argv réel + `run_ref` | `detect/tcp_scan.py`, `detect/udp_scan.py` |
| Session lock (`fcntl`), `busy_timeout`, WAL bootstrap | `core/database.py` (connexion) |
| Exit codes `--strict-exit` | `cli.py` |
| Retrait `--version-intensity` UDP | `detect/udp_scan.py` |

**Critères d'acceptation** : s1-s9, s18 de la spec (statuts, états, attribution, exit, lock) + INV-1/2/3/5/7/8/10.
**Non-régression** : `test_scan_context.py`, `test_tcp_scan.py`, `test_udp_scan.py`, `test_scan_outcomes.py`, `test_pipeline_integration.py`, `test_process_control.py`, `test_sentinel_monitor.py`, `test_cli_coherence.py`, `test_verify.py` (non modifié à ce stade).
**Risque** : moyen. Touche `detect/*` — **jamais en parallèle avec TOOL-01 LOT 4** (§9.4).
**Condition** : si la gate UDP n'est pas validée par le labo groupe A, le lot est scindé : 2a (TCP + stockage + exit + lock, sans acte de gate) puis 2b (gate + fermetures UDP) après labo.

### Lot 3 — VERIFY et identité (décisions : D-2, D-6)

| Élément | Fichier |
|---|---|
| Conditions de fermeture (certification + CLOSED + attribution) | `cli.py::_verify_control`, `_run_verify` |
| Identité par port, service mutable, recalcul CVE/sévérité/explication + rescor | `cli.py::_finding_fingerprint`, `_run_verify` |
| `verify` PARTIAL sur `open|filtered` (B02 corrigé), B07/B09 corrigés | idem |

**Ne dépend pas de TOOL-01 LOT 4** (désaccord §1.4) : consomme `certify_tcp_run` (LOT 2) et, si actée, `certify_udp_run`. L'évaluateur LOT 3 (`scan_comparability.assess_verify_closure`) pourra être branché **après** les décisions C26/C28, sans bloquer ce lot : SCAN-01 livre les *préconditions*, l'évaluateur livre la *politique de transition* proprement dite.
**Critères d'acceptation** : s11, s14, s15 + B02/B07/B08/B09 rejoués en fixtures ; INV-1/2/3.
**Non-régression** : `test_verify.py` (sera modifié — c'est le but), `test_cli_coherence.py`, `test_sentinel_*` non impactés.

### Lot 4 — Budgets et interface (décisions : D-5, D-10, D-11 — post-labo)

Constantes paramétrées, `--host-timeout` si justifié, `--skip-os`/`--os-only`, `-sV` UDP opt-in si D07 le justifie, perte de sortie partielle documentée ou résorbée.
**Critères** : mesures F/D04/D07/E jointes ; INV conservés.

### Synthèse de séquencement

```
D-14 + D-12 arbitrés ──► LOT 1 ──► [labo A/C] ──► LOT 2 ──► LOT 3 ──► LOT 4
                                   (TOOL-01 LOT 3 = parallèle possible,
                                    LOT 4 = jamais en parallèle sur detect/*)
```

---

## 8. Décisions nécessitant impérativement le laboratoire

| Décision | Essais requis | Ce qui doit être mesuré | Décider à l'aveugle = |
|---|---|---|---|
| **D-3 (gate UDP)** | A01-A09 (+ besoins réels) | XML UDP réel : `runstats/finished`, `timedout`, tables, `scaninfo`, comparaison planifié/enregistré, structure `extrareasons` UDP | Certifier à tort un run incomplet (faux `COMPLETE`) |
| **D-5** | D07 | Durée `-sU` ± `-sV` sur port silencieux et répondant ; nombre d'`open\|filtered` résolus | Budget 600 s gonflé sans bénéfice mesuré |
| **D-10** | E01-E07 | Coût `-O`, ordre, host sans port fermé, ports réellement scannés par `-O` | Inversion coûteuse, régression UDP/TCP |
| **D-11** | F01-F08, D04 | Durées réelles, perte de sortie partielle, arrêt enfant sur Ctrl+C | Nouveaux arbitraires (300/600/60 s sont déjà le problème) |
| **D-12 (terminateur)** | G08 volet 2 | Nmap accepte-t-il `--` ? | Terminateur non fiable si supposé |
| **D-6 (support KB)** | B07/B09 | Applicabilité CVE par version dans la KB réelle (une CVE synthétique ne prouve rien) | Retrait/downgrade injustifié de CVE |
| **D-13 (si doute)** | G11 | `database is locked` reproductible ? | Décision au doigt mouillé (recommandation perdurante : interdire) |

---

## 9. Points de coordination TOOL-01

### 9.1 Contrats TOOL-01 consommés, jamais redéfinis (LOT 1-3 livrés et acceptés individuellement)

- LOT 1 (`095f023`) : `RawNmapResult` (`core/process_control.py`), `Completeness`, enums immuables de `core/scan_context.py`.
- LOT 2 (`98f6992`) : `InvocationEvidence`, `RunCertificate`, `certify_tcp_run` — **seule autorité de complétude TCP**.
- LOT 3 (`22f6b7a`, accepté 2026-12-06, contre-revue Copilot PASS_WITH_RESERVATIONS) : `core/scan_comparability.py` — évaluateur **pur** `compare` / `enrich` / `assess_verify_closure` (122 tests). C26/C28 restent représentés `OWNER_DECISION_REQUIRED`, `status_effect=NONE`.

**Règle** : SCAN-01 consomme ces contrats en lecture ; aucune modification de `core/scan_context.py`, `core/process_control.py`, `core/scan_comparability.py` par SCAN-01 — sauf l'**unique extension actée** : la définition de la gate UDP (D-3), qui est le seul point où SCAN-01 peut compléter le contrat de complétude, et qui doit être soumise au propriétaire comme telle.

### 9.2 Frontières de tickets

| Responsabilité | Ticket |
|---|---|
| Types, enums, certificats TCP, comparabilité pure | **TOOL-01** (livré L1-L3) |
| Adaptateurs scanners → observations certifiées, transport unique, branchement réel | **TOOL-01 LOT 4** (non livré, non autorisé) |
| Chaîne de fiabilité SCAN-01 (statuts, états, stockage, exit, verrous, cible, consommateurs CLI/rapports) | **SCAN-01** |
| Politique de transition VERIFY (C26/C28, règles produit VERIFIED) | **Décisions propriétaire**, hors SCAN-01 |

### 9.3 Ce qui change avec l'arrivée du LOT 3

La spec SCAN-01 (rédigée quand LOT 3 était en cours chez Sol) disait « lot 3 attend LOT 4 ». Au HEAD courant, l'évaluateur pur existe : SCAN-01 lot 3 peut donc livrer des **préconditions de fermeture certifiées** consommables par `assess_verify_closure` dès que C26/C28 seront tranchées. Pas de réécriture : SCAN-01 lot 3 fixe `VERIFIED` uniquement sur (certification + CLOSED + attribution) — exactement l'entrée que LOT 3 évalue.

### 9.4 Chevauchement de fichiers (matrice)

| Fichier | SCAN-01 | TOOL-01 L4 | Règle |
|---|---|---|---|
| `detect/tcp_scan.py`, `detect/udp_scan.py` | lots 1-3 | oui | **jamais deux lots actifs en parallèle** |
| `core/scan_context.py`, `core/scan_comparability.py` | lecture seule (+ gate UDP si actée) | oui | SCAN-01 ne touche pas (hors gate actée) |
| `core/process_control.py` | lecture seule | oui | inchangé par SCAN-01 |
| `core/database.py` | lot 2 (scan_run_details, lock, busy_timeout) | oui (persistance contextes) | risque de conflit : séquencer, pas paralléliser |
| `cli.py` | lots 1-3 (validation, exit, VERIFY) | VERIFY branches | **modifié par le travail credentials commité (`7188c62`, `b763ca1`)** : tout lot SCAN-01 sur `cli.py` doit partir du HEAD + ces modifications, et préserver leurs tests (`test_creds_cli.py`, `test_credential_vault.py`) |
| `recon/device_fingerprint.py` | lot 1 (OS-1), lot 4 (interface) | oui (OS) | séquencer |
| `detect/misconfig_detection.py` | lot 1 | non | — |
| `tests/test_scan_context.py`, `test_scan_comparability.py` | non modifiés par SCAN-01 | oui | — |

### 9.5 Message UDP et C.8

Tant que la gate n'est pas actée : message exact unique aux deux sites de fin : `UDP scan finished — SCAN-01 gate unavailable; coverage not certified.` (R2.2 §C.8). Aucun `COMPLETE` UDP. Si la gate est actée après labo, le message devient celui de la complétude réelle et C.8 est mis à jour **par décision propriétaire explicite**, pas par le code.

---

## 10. Risques, incertitudes et questions restant à résoudre

| # | Risque / incertitude | Niveau | Mitigation / décision requise |
|---|---|---|---|
| R-1 | Divergence VERIFY (1 obs certifiée) vs Monitor (2 obs) actée : un faux positif de fermeture reste possible si un run COMPLETE certifie à tort | Moyen | Gate validée par labo ; INV-1 grep-able ; réalignement cible via persistance certificats |
| R-2 | Gate UDP actée sur fixtures seules → faux COMPLETE en prod | **Élevé** | Labo groupe A obligatoire avant l'acte de gate (scindage 2a/2b) |
| R-3 | Recalcul CVE (D-6a) : applicabilité CVE/version dans la KB incertaine (B09 non prouvé) | Moyen | Vérifier dans la KB réelle avant retrait ; sinon garder CVE + marquer historique |
| R-4 | `--strict-exit` jamais adopté → PARTIAL reste invisible des scripts | Faible | Documentation ; décision de sunrise du flag |
| R-5 | Lot 3 SCAN-01 + LOT 4 sur `detect/*` en parallèle → conflits | Moyen | §9.4 verrouillé par processus, pas par bonne volonté |
| R-6 | `cli.py` modifié localement par d'autres agents : merge conflict futur | Faible | SCAN-01 part du HEAD courant ; ne pas toucher aux zones vault/creds |
| R-7 | Perte de sortie partielle sur timeout interruptible : contrat à documenter ou à résorber | Faible | D-11 ; documenter « TIMEOUT = fragment perdu » si non résolu |
| R-8 | Verrou de session : fichier `.lock` orphelin après SIGKILL | Nul | `flock` advisory : relâché à la mort du processus, le fichier restant est inerte |
| R-9 | Hostnames transmis à nmap : résolution DNS externe au moment du scan (comportement nmap documenté) | Faible | Documenter ; cible résolue affichée dans les rapports |
| R-10 | `extraports` UDP réel non vérifié hors fixtures | Moyen | Repli `UNCERTAIN`/`INCOMPLETE` (déjà le comportement Monitor) |
| R-11 | Valeur de la preuve DTD (lot 2, NON PROUVÉ maintenu) : la certification TCP repose sur la validation sémantique, pas sur la DTD | Acté | Maintenir la réserve ; ne pas revendiquer DTD-PASS |

**Questions ouvertes pour le propriétaire** (hors des 14, à ne pas confondre) :

1. C26/C28 (VERIFY) : statut — bloquent le branchement de l'évaluateur LOT 3, pas SCAN-01 lot 3.
2. Période de compatibilité de `--strict-exit` (un cycle de release ? deux ?) et date de suppression du flag.
3. Rétention des XML de run (artifact store) : V1 = non ; à réexaminer quand ?
4. IPv6 : périmètre V1 confirmé ou reporté ? (G06 : la découverte actuelle ne garde que l'IPv4 — `_parse_active_hosts`).
5. Alignement Monitor/VERIFY à 2 observations : cible L4 ? avec persistance des certificats ?

---

## 11. Formulations précises des décisions à soumettre au propriétaire

Chaque formulation est rédigée pour être arbitrée telle quelle. « Si refusée » indique le repli que SCAN-01 appliquera — jamais un contournement silencieux.

**D-14 — Découpage.** « SCAN-01 est exécuté en quatre lots séquentiels : (1) invariants locaux, (2) chaîne d'états et preuves, (3) VERIFY et identité, (4) budgets et interface. Le lot 3 ne dépend pas de TOOL-01 LOT 4. TOOL-01 LOT 4 n'est jamais actif en parallèle avec les lots 2 et 3 de SCAN-01 sur `detect/`. » *Si refusée* : tout-en-un = risque de réécriture, déconseillé.

**D-12 — Cibles.** « La cible est validée à la frontière CLI avant toute construction d'argv. Formes admises : IPv4 (adresse, plage, CIDR borné), IPv6 équivalent, hostname RFC 1123. Toute valeur commençant par `-` est rejetée avec un message explicite. Le terminateur `--` de nmap n'est pas utilisé avant validation laboratoire (G08 volet 2). » *Si refusée* : G08 reste ouvert = faux négatifs silencieux, statu quo déconseillé.

**D-4 — Confiances.** « `Finding.confidence` désigne uniquement la certitude du sujet observé (présence d'hôte pour la découverte, port ouvert pour les scans). La méthode d'identification de service (`probed`/`table`) reste portée par le fragment XML dans `evidence.raw`. La confiance OS calculée par `_detect_os` est exposée dans l'evidence de la Finding `device_fingerprint` et n'est plus écrasée par une confiance d'hôte. Le contrat `Finding` n'est pas modifié. »

**D-1 — Statuts.** « La complétude d'un run est exprimée par l'enum `Completeness` existante (COMPLETE/INCOMPLETE/FAILED/TIMEOUT/CANCELLED/UNKNOWN). PARTIAL et NOT_RUN sont des états de phase et de session, pas de run. EMPTY est un état de session de premier plan (découverte sans hôte). Aucune donnée ancienne ou absente n'est lue comme zéro ou comme fermée. »

**D-3 — États UDP et gate.** « Les états UDP par port sont conservés (`OPEN`, `CLOSED`, `FILTERED`, `OPEN_OR_FILTERED`, indéterminé). `OPEN_OR_FILTERED` ne permet aucune conclusion. Les indications ICMP (`reason`) sont conservées sans être interprétées en état additionnel. La gate de complétude UDP est définie par SCAN-01 en miroir structurel de `certify_tcp_run`, **conditionnée à la validation laboratoire du groupe A** ; avant cette validation, UDP reste non certifiable et le message R2.2 §C.8 exact s'applique. »

**D-2 — Fermeture.** « Une fermeture VERIFY (Finding → VERIFIED) exige, par protocole : un run certifié COMPLETE, un état explicitement CLOSED et une attribution EXPLICIT_PORT_ELEMENT sur le port du Finding. L'absence d'une Finding courante ne suffit jamais. UDP ne peut pas être fermé avant l'acte de la gate. La divergence avec la règle R2 de Sentinel Monitor (2 observations consécutives) est enregistrée comme réserve ; l'alignement est un objectif de cible, pas une exigence immédiate. »

**D-5 — UDP `-sV`.** « Le flag `--version-intensity` inerte (sans `-sV`) est retiré des profils UDP dès le lot 2. L'activation de `-sV` sur UDP, en opt-in explicite, est décidée après la mesure labo D07 ; aucune activation par défaut sans mesure. »

**D-6 — Identité et CVE.** « L'identité d'un Finding pour VERIFY est (session, module/protocole, IP, port). Le nom de service et la version sont des données muables : un changement met à jour le même Finding. Sur changement de version, la sévérité, les CVE, l'explication et le score sont réévalués depuis l'observation fraîche, puis rescorés ; l'observation antérieure reste conservée dans l'evidence. »

**D-7 — Evidence.** « `Evidence.command` porte l'argv réellement exécuté, expurgé (`argv_redacted`). `Evidence.raw` porte le fragment `<port>` du run. Une référence opaque `run_ref` jointe la Finding à sa ligne `scan_run_details`. Le XML complet n'est pas persisté par Finding en V1 ; l'artifact store est reporté. »

**D-8 — Stockage.** « `scan_outcomes` conserve exactement ses quatre colonnes (D-02 verrouillée). Un détail d'exécution par run est écrit dans une nouvelle table append-only `scan_run_details` (une ligne par session/phase/cible/protocole/run), créée de façon idempotente, sans migration ni backfill. Les rapports lisent les deux tables ; aucun contenu JSON lourd de listes de ports. »

**D-9 — Sorties.** « Les codes de sortie restent compatibles par défaut : SUCCESS 0, FAILED 1, PARTIAL 0, EMPTY 0, interruption 130. Un flag `--strict-exit` opt-in introduit : EMPTY 2, PARTIAL 3. La suppression du flag après sa période de compatibilité est une décision ultérieure. »

**D-10 — Interface OS.** « La forme pipeline `discovery → TCP → UDP` est conservée. Des options additives (`--skip-os`, `--os-only`) seront proposées après les essais E01-E07, avec inversion de l'ordre OS/TCP seulement si le labo la justifie. Aucune nouvelle commande de premier niveau. »

**D-11 — Budgets.** « Aucune valeur de budget n'est fixée maintenant. Les budgets sont paramétrés par phase ; `--host-timeout` n'est transmis que si le labo le justifie ; la perte de sortie partielle sur timeout est documentée comme contrat. Les valeurs seront fixées après les mesures F01-F08, D04 et D07. »

**D-13 — Concurrence.** « Deux opérations de scan simultanées sur la même session sont interdites par un verrou consultatif (`~/.netlab/sessions/<id>.lock`), avec refus explicite. `busy_timeout` est configuré explicitement et le mode WAL est posé au bootstrap. Le support d'écrivains parallèles est hors périmètre SCAN-01. »

---

## 12. Passation à Kiro

### 12.1 Ce que Kiro doit faire

1. Examiner chaque recommandation §11 et vérifier sa cohérence avec l'architecture SentinelX (MASTER-REFERENCE, SENTINEL-TCP-STATES, protocole de routage).
2. Proposer la stratégie d'implémentation étape par étape du **premier lot autorisé uniquement** (lot 1 : D-12 + D-4 + corrections locales), fichiers, tests, critères de réception.
3. Préparer les lots 2 et 3 en dépendances explicites — pas en code.
4. Détailler les fixtures permanentes qui remplacent le harnais heredoc perdu de A05-A09 (constat de la spec, §12).
5. Distinguer ce qui est parallélisable (SCAN-01 lot 1-2 vs TOOL-01 LOT 3 = aucun conflit de fichiers) de ce qui doit rester séquentiel (LOT 4 vs SCAN-01 lots 2-3).

### 12.2 Ce que Kiro ne doit pas faire

- Réécrire une décision produit ou « clarifier » une formulation §11 en la modifiant.
- Interpréter l'acceptation d'un lot TOOL-01 comme acceptation de TOOL-01 global.
- Travailler sur `detect/` en parallèle d'un LOT 4 actif.
- Toucher `core/scan_context.py`, `core/scan_comparability.py`, `core/process_control.py` (sauf extension de gate UDP préalablement arbitrée).
- Committer, pusher ou modifier le tracking, le suivi, les documents canoniques ou les modifications locales d'autres agents (`cli.py` zone vault/creds, `core/credential_vault.py`, `tests/test_creds_cli.py`, `tests/test_credential_vault.py`, `docs/*`).
- Inventer des valeurs de budget, activer `-sV` UDP, ou déclarer COMPLETE un run UDP avant l'acte de gate.

### 12.3 Invariants à encoder comme tests permanents

INV-1 à INV-10 (§6.1) + oracles s1-s18 de la spec. Les tests négatifs (refus de fermeture) valent plus que les tests positifs dans ce ticket : chaque invariant a son test de non-conclusion.

### 12.4 État

`ANALYSE TERMINÉE — RECOMMANDATIONS NON APPROUVÉES — AUCUN CODE IMPLÉMENTÉ`

Toute la mission Opus est en lecture/analyse. Aucun fichier produit n'a été modifié : ni code, ni documents canoniques (`docs/`), ni suivi, ni les modifications locales d'autres agents ; aucun scan réseau, aucun essai laboratoire, aucun commit. Le seul fichier créé est le présent rapport, dans `agent-exchange/scan-01/`.

---

*Rédaction : Claude Opus 4.8 — analyse intégrale des 14 décisions SCAN-01, recherche externe (documentation officielle nmap, Python, SQLite ; cf. sources citées dans le corps du texte), vérification du code au HEAD `b763ca1`. Ce document ne vaut approbation d'aucune décision.*

