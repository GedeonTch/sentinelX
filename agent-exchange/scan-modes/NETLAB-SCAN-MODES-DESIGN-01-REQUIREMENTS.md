# NETLAB-SCAN-MODES-DESIGN-01 — Exigences détaillées

**Ticket :** NETLAB-SCAN-MODES-IMPL-01  
**Branche :** `feature/scan-modes-01`  
**Base de référence :** `origin/a4-arena` HEAD `b7add93`  
**Date :** 2026-12-25  
**Autorité :** Décisions propriétaire D-SCAN-MODES-01 à 04 (message du propriétaire, session courante)

---

## Résumé

Ce document dérive les exigences d'implémentation des quatre décisions propriétaires approuvées. L'objectif est de rendre `-sV` et `-O` optionnels dans `netlab scan`, et d'introduire une commande `netlab auto_scan` qui orchestre ces options de façon interactive en préservant à chaque étape les résultats déjà obtenus.

**Hypothèses de conception notées ici :**

- A1 : Le scan standard `netlab scan` sans aucun flag devient un scan TCP sans `-sV` (Option A de l'étude STUDY-01). C'est la lecture directe de D-SCAN-MODES-01 : « Scan standard TCP : sans `-sV`, sans `-O`. »
- A2 : L'enrichissement CVE (`enrich_findings`) reste appelé sur les findings TCP, même sans `-sV`. Les versions de services seront absentes ou `Confidence.POSSIBLE`, ce qui est acceptable et documenté dans les critères d'acceptance.
- A3 : Pour `--os` sur `netlab scan`, la détection OS est une passe Nmap supplémentaire sur `active_ips` en plus du DISCOVER déjà effectué. Elle n'est pas un remplacement de `device_fingerprint.fingerprint()`.
- A4 : `auto_scan` propose `-O` même si DISCOVER a réussi la détection OS pour tous les hôtes (l'utilisateur peut vouloir un re-scan avec `--osscan-guess` plus approfondi). Ce choix correspond à la lettre de D-SCAN-MODES-03.
- A5 : La certification SCAN-01 (`certify_tcp_run`, `ScanPhaseResult`) s'applique au scan standard. Le re-scan `-sV` supplémentaire dans `auto_scan` ou via `--services` produit sa propre `ScanPhaseResult` avec un `phase` distinct (`services_detection`).

---

## 1. Cas d'usage

### UC-01 — Scan standard sans détection de services

**Acteur :** utilisateur  
**Commande :** `netlab scan --target 192.168.1.0/24`  
**Résultat attendu :** découverte d'hôtes + scan TCP sans `-sV` + scan UDP + enrichissement CVE + scoring + rapport partiel. Les `Finding` TCP ont `service_version = ""` ou valeur extraite du banner par nmap sans `-sV` (port-based guess), `confidence = Confidence.POSSIBLE`.

### UC-02 — Scan avec détection de services

**Acteur :** utilisateur  
**Commande :** `netlab scan --target 192.168.1.1 --services`  
**Résultat attendu :** pipeline UC-01, puis passe `-sV` supplémentaire sur les hôtes actifs, limitée aux ports TCP ouverts déjà découverts. Les `Finding` existants sont mis à jour avec `service_version` et `confidence` issus de `-sV`. L'enrichissement CVE est re-appliqué sur les findings enrichis.

### UC-03 — Scan avec détection OS

**Acteur :** utilisateur  
**Commande :** `netlab scan --target 192.168.1.1 --os`  
**Résultat attendu :** pipeline UC-01, puis passe `-O --osscan-guess` supplémentaire sur les hôtes actifs. Les findings `device_fingerprint` existants sont mis à jour avec l'OS détecté. Si la passe OS échoue (timeout 60 s, sudo absent), les résultats TCP/UDP du scan standard sont préservés intacts.

### UC-04 — Scan combiné services + OS

**Acteur :** utilisateur  
**Commande :** `netlab scan --target 192.168.1.1 --services --os`  
**Résultat attendu :** pipeline UC-01, puis passe `-sV` sur ports ouverts connus, puis passe `-O`. L'ordre est : `-sV` d'abord, `-O` ensuite. Chaque étape préserve les résultats précédents si elle échoue.

### UC-05 — Mode auto interactif

**Acteur :** utilisateur  
**Commande :** `netlab auto_scan --target 192.168.1.0/24`  
**Résultat attendu :** scan standard complet (UC-01), affichage des résultats, proposition interactive `-sV`, proposition interactive `-O` indépendamment de la réponse à `-sV`. Résultats préservés à chaque étape.

### UC-06 — Mode auto non-interactif

**Acteur :** système automatisé / CI  
**Commande :** `netlab auto_scan --target 192.168.1.1 --yes`  
**Résultat attendu :** toutes les étapes exécutées sans prompt. Équivaut à `netlab scan --target ... --services --os --yes`.

### UC-07 — Interruption Ctrl-C pendant auto_scan

**Acteur :** utilisateur  
**Action :** Ctrl-C pendant la proposition `-sV` ou pendant la passe `-O`  
**Résultat attendu :** les findings déjà persistés sont conservés, session fermée en statut `partial`, résumé affiché, exit code 130.

### UC-08 — Échec de la passe `-sV`

**Acteur :** utilisateur  
**Trigger :** nmap retourne une erreur ou timeout pendant la passe `-sV` supplémentaire  
**Résultat attendu :** `StepResult("services_detection", "failed")`, résultats du scan standard conservés, pipeline continue vers l'étape `-O` si applicable (auto_scan) ou termine normalement (scan --services).

### UC-09 — Échec de la passe `-O` (timeout 60 s)

**Acteur :** utilisateur  
**Trigger :** timeout OS (60 secondes fixe, D-SCAN-MODES-04)  
**Résultat attendu :** message d'erreur clair indiquant l'échec de l'identification OS. XML tronqué jamais parsé. Hôte conservé avec ses résultats de scan standard. `StepResult("os_detection", "failed")`.

### UC-10 — Refus de `-sV` dans auto_scan

**Acteur :** utilisateur  
**Action :** réponse `n` au prompt `-sV`  
**Résultat attendu :** `StepResult("services_detection", "cancelled")`, proposition `-O` affichée quand même.

### UC-11 — Refus de `-O` dans auto_scan

**Acteur :** utilisateur  
**Action :** réponse `n` au prompt `-O`  
**Résultat attendu :** `StepResult("os_detection", "cancelled")`, pipeline se termine normalement avec les résultats du scan standard.

### UC-12 — `active_ips` vide après DISCOVER

**Acteur :** utilisateur  
**Trigger :** découverte réussie mais 0 hôtes actifs  
**Résultat attendu :** les étapes `-sV` et `-O` ne sont pas proposées. Comportement identique à `netlab scan` actuel.

---

## 2. Exigences fonctionnelles

### EF-01 — Scan standard sans `-sV` (D-SCAN-MODES-01)

`netlab scan` sans `--services` ne passe pas le flag `-sV` à nmap dans la passe TCP. Les profils `PROFILE_FLAGS` de `detect/tcp_scan.py` ne contiennent plus `-sV` par défaut.

### EF-02 — Option `--services` sur `netlab scan` (D-SCAN-MODES-01, D-SCAN-MODES-02)

L'option `--services` est un `typer.Option(False, "--services")` attaché exclusivement à la commande `scan()`. Lorsqu'elle est active, une passe `-sV` est effectuée après le scan TCP standard, limitée aux ports TCP ouverts découverts (liste déduite des `findings` TCP, format `"-p 22,80,443"`). Si aucun port n'est ouvert, la passe `-sV` n'est pas lancée et `StepResult("services_detection", "empty")` est enregistré.

### EF-03 — Option `--os` sur `netlab scan` (D-SCAN-MODES-01, D-SCAN-MODES-02)

L'option `--os` est un `typer.Option(False, "--os")` attaché exclusivement à la commande `scan()`. Lorsqu'elle est active, une passe `-O --osscan-guess` est effectuée sur `active_ips` après le scan TCP (et après la passe `-sV` si `--services` est aussi actif). Le contexte des hôtes déjà découverts (liste `active_ips`) est réutilisé, sans nouvelle découverte.

### EF-04 — Combinaison `--services --os` (D-SCAN-MODES-01, D-SCAN-MODES-02)

Les deux options sont indépendantes et combinables. L'ordre d'exécution dans le pipeline est : scan standard → `--services` si actif → `--os` si actif.

### EF-05 — Commande `netlab auto_scan` (D-SCAN-MODES-03)

Une nouvelle commande `@app.command("auto_scan")` est ajoutée à `cli.py`. Son workflow obligatoire :

1. Validation et affichage panneau (identique à `scan`)
2. Consentement DISCOVER + création session
3. Scan standard complet (DISCOVER + TCP + UDP + CVE + misconfig + explanation + scoring + persist)
4. Affichage des résultats du scan standard
5. Proposition `-sV` : prompt interactif (sauf `--yes`)
6. Si accepté : passe `-sV` sur ports ouverts, persist, re-scoring
7. Proposition `-O` : prompt interactif (sauf `--yes`), indépendamment du résultat de l'étape 5
8. Si accepté : passe `-O` sur `active_ips`, persist
9. Affichage résumé final avec toutes les étapes

### EF-06 — Indépendance des étapes `-sV` et `-O` dans auto_scan (D-SCAN-MODES-03)

Si `-sV` est refusé, échoue ou est interrompu, la proposition `-O` est quand même affichée.

### EF-07 — Préservation des résultats précédents (D-SCAN-MODES-03, D-SCAN-MODES-04)

Les findings du scan standard sont persistés en base avant toute proposition d'étape approfondie. Un échec, refus ou interruption à une étape approfondie ne peut pas modifier les findings déjà persistés.

### EF-08 — Timeout OS fixe à 60 secondes (D-SCAN-MODES-04)

La passe `-O` dans `netlab scan --os` et dans `auto_scan` utilise le timeout fixe de 60 secondes. Ce timeout n'est pas configurable. En cas de timeout, le XML tronqué n'est pas parsé, un message clair est affiché, et les résultats précédents sont conservés.

### EF-09 — Mode non-interactif `--yes` sur auto_scan

Avec `--yes`, toutes les étapes sont exécutées sans prompt. L'exécution est équivalente à `netlab scan --target <t> --profile <p> --services --os --yes`.

### EF-10 — Réutilisation des ports ouverts découverts pour `-sV`

La liste des ports TCP ouverts extraite des findings TCP du scan standard est passée directement à la passe `-sV`. Le format est une chaîne nmap : `"22,80,443"`. Si la liste est vide, la passe `-sV` n'est pas lancée.

### EF-11 — Comportement Ctrl-C

Ctrl-C à n'importe quelle étape de `auto_scan` (y compris pendant un prompt) déclenche le même comportement que dans `_run_pipeline` existant : session fermée en `partial`, résumé des étapes effectuées affiché, exit code 130. Les findings déjà persistés sont conservés.

### EF-12 — Pas de syntaxe `netlab --os <target>` (D-SCAN-MODES-02)

L'option `--os` n'est pas ajoutée au callback global `app.callback()`. Elle est définie exclusivement sur `scan()` et n'existe pas sur d'autres commandes.

---

## 3. Exigences non-fonctionnelles

### ENF-01 — Zéro régression sur les commandes existantes

`netlab scan --target <t>` sans `--services` ni `--os` doit produire des résultats fonctionnellement équivalents au comportement précédent, à l'exception du fait que les `Finding` TCP n'auront plus `service_version` remplie par `-sV` par défaut. Les tests existants de `test_cli.py` et `test_pipeline_integration.py` doivent passer.

### ENF-02 — Profils `normal`, `stealth`, `aggressive` préservés hors `-sV`

La modification de `PROFILE_FLAGS` retire uniquement `-sV` et `--version-intensity`. Les flags de timing (`-T2`, `-T3`, `-T4`) et de technique (`-sS`) sont inchangés.

### ENF-03 — Contrat `List[Finding]` préservé

Toutes les fonctions de scan retournent `List[Finding]`. La passe `-sV` supplémentaire retourne `List[Finding]` avec `service_version` rempli.

### ENF-04 — Règles architecturales SentinelX

- `ZERO print()` dans les modules — uniquement `display()` via `core/logger.py`
- `ZERO import sqlite3` hors de `core/database.py`
- `ZERO calcul risk_score` hors de `core/risk_scorer.py`
- Toutes les fonctions typées (paramètres + retour)
- Confirmation `(y/n)` avant toute action réseau

### ENF-05 — Contrat SCAN-01 préservé sauf changements explicitement approuvés

La certification TCP (`certify_tcp_run`, `ScanPhaseResult`, `scan_run_details`) continue de s'appliquer au scan TCP standard. Le `phase` de la passe `-sV` supplémentaire est `"services_detection"` (distinct de `"tcp_scan"`) pour éviter toute collision dans `scan_run_details`.

### ENF-06 — Performance : re-scan `-sV` limité aux ports ouverts

La passe `-sV` supplémentaire cible uniquement les ports TCP ouverts découverts, jamais la plage complète `DEFAULT_PORTS`. Cela réduit la durée du re-scan.

---

## 4. Critères d'acceptation

### CA-01 — Scan standard sans `-sV`

`netlab scan --target <ip>` : vérifier par `ps` ou log nmap que la commande TCP ne contient pas `-sV`. Vérifier que le Finding TCP résultant a `confidence = Confidence.POSSIBLE` (service deviné sans banner) ou `confidence = Confidence.CONFIRMED` (port ouvert confirmé) mais `service_version = ""` ou valeur minimale.

### CA-02 — `--services` active `-sV` ciblé

`netlab scan --target <ip> --services` : vérifier que la commande `-sV` cible uniquement les ports ouverts détectés (ex. `-p 22,80`) et non `DEFAULT_PORTS`. Vérifier que les `Finding` TCP résultants ont `service_version` non vide pour les services identifiables.

### CA-03 — `--os` active la passe OS supplémentaire

`netlab scan --target <ip> --os` : vérifier qu'une commande `nmap -O --osscan-guess` est lancée après la passe TCP. En cas de timeout (60 s), vérifier le message d'erreur clair et l'absence de parsing XML tronqué.

### CA-04 — `--services --os` combinés

`netlab scan --target <ip> --services --os` : vérifier que les deux passes supplémentaires sont exécutées, dans l'ordre `-sV` d'abord, `-O` ensuite. Vérifier que l'échec de `-sV` n'empêche pas l'exécution de `-O`.

### CA-05 — Préservation des résultats en cas d'échec d'une étape approfondie

Simuler un échec de la passe `-sV` (en mockant nmap) : les findings TCP du scan standard sont présents en base. Simuler un timeout OS : les findings TCP sont présents en base.

### CA-06 — `auto_scan` workflow séquentiel

`netlab auto_scan --target <ip>` (interactif) : vérifier l'ordre des prompts : (1) découverte, (2) TCP consent, (3) UDP consent, (4) proposition `-sV`, (5) proposition `-O`. Vérifier que refus de `-sV` → proposition `-O` quand même. Vérifier que refus de `-O` → résumé final avec résultats du scan standard.

### CA-07 — `auto_scan --yes` exécute tout

`netlab auto_scan --target <ip> --yes` : aucun prompt affiché. Résultat : tous les findings TCP avec `service_version`, OS détecté (ou tentative documentée). Exit code 0.

### CA-08 — Ctrl-C dans auto_scan

Ctrl-C simulé pendant le prompt `-sV` : exit code 130, session `partial`, findings du scan standard persistés.

### CA-09 — `active_ips` vide → pas de propositions

Si la découverte retourne 0 hôtes, `auto_scan` se termine sans proposer `-sV` ni `-O`.

### CA-10 — Profils existants inchangés (hors `-sV`)

`netlab scan --target <ip> --profile stealth` : vérifier que la commande TCP contient `-sS -T2` mais pas `-sV`.

### CA-11 — `--os` absent du callback global

Vérifier que `netlab --os <cible>` retourne une erreur Typer (option inconnue), pas un scan.

### CA-12 — Zéro régression tests existants

`pytest tests/test_cli.py tests/test_pipeline_integration.py tests/test_tcp_scan.py` : tous les tests existants passent après modification de `PROFILE_FLAGS`.

### CA-13 — Timeout OS : message clair, no XML tronqué

Simuler un timeout nmap OS : vérifier que le message affiché mentionne explicitement « identification OS » et « timeout » ou « échoué », et que l'exception remontée ne contient pas de données XML.

### CA-14 — `scan_run_details` : phase distincte pour `-sV` supplémentaire

Vérifier en base (`scan_run_details`) que les lignes de la passe `-sV` supplémentaire ont `phase = "services_detection"` et non `phase = "tcp_scan"`.

---

## 5. Cas limites

### CL-01 — Passe `-sV` sur 0 ports ouverts

Si la passe TCP standard ne détecte aucun port ouvert, la passe `-sV` n'est pas lancée. `StepResult("services_detection", "empty", "no open ports to rescan")` est enregistré.

### CL-02 — Passe `-O` sur hôte sans réponse ICMP

Nmap `-O` peut échouer sur des hôtes qui filtrent ICMP. Le résultat est `DiscoveryFailed` ou XML sans `<os>`. Comportement : `StepResult("os_detection", "partial", "no OS fingerprint")`, résultats précédents préservés.

### CL-03 — Sudo absent pour `-O`

Si `SudoUnavailable` est levé lors de la construction de la commande `-O`, le message affiché est explicite et `StepResult("os_detection", "failed", "sudo unavailable")` est enregistré. Pas de crash.

### CL-04 — `-sV` sur un seul port ouvert

Format de la commande : `-p 22` (un seul port). Vérifier que nmap accepte ce format et que le résultat est correct.

### CL-05 — Mode non-interactif sans `--yes` (stdin non-TTY)

`typer.confirm()` lève `typer.Abort` si stdin n'est pas un TTY. Le pattern existant `except (KeyboardInterrupt, typer.Abort)` gère ce cas. Vérifier que `auto_scan` sans `--yes` dans un pipe retourne exit code 130 (ou 1 selon la convention Typer).

### CL-06 — Session `--session` existante

Avec `--session <id>` existant, les findings supplémentaires des passes `-sV` et `-O` s'ajoutent à la session. Le verrou `fcntl` est acquis dès le début.

### CL-07 — `auto_scan` sur cible CIDR avec plusieurs hôtes

La passe `-sV` cible les ports ouverts agrégés par hôte. Pour chaque hôte de `active_ips`, la liste de ports est calculée indépendamment depuis les findings TCP de cet hôte.

### CL-08 — `--services` sans port ouvert sur une cible multi-hôtes

Hôte A : 2 ports ouverts. Hôte B : 0 ports ouverts. La passe `-sV` est lancée pour A (sur ses 2 ports), et non pour B. `scan_outcomes` pour B : `services_detection = EMPTY`.

---

## 6. Non-régressions obligatoires

### NR-01 — `netlab scan` sans nouveaux flags

Comportement observable identique à l'actuel, sauf `service_version` vide dans les `Finding` TCP (changement intentionnel approuvé par D-SCAN-MODES-01).

### NR-02 — Profil stealth

`-sS` et les flags de timing sont préservés. Le comportement sudo pour profil stealth est inchangé.

### NR-03 — Contrat `TcpScanFindings`

`TcpScanFindings` porte toujours `states`, `phase_result`, `run_ref`, `argv`. Les appelants de `tcp_scan()` qui vérifient `isinstance(findings, TcpScanFindings)` continuent de fonctionner.

### NR-04 — `tcp_scan_port_state` pour VERIFY

La fonction `tcp_scan_port_state` est inchangée. VERIFY continue de fonctionner.

### NR-05 — `enrich_findings` sur findings sans service_version

`enrich_findings` accepte des findings avec `service_version = ""`. Les entrées CVE qui requièrent une version (`version_gte`/`version_lte`) ne matcheront pas, ce qui est le comportement correct.

### NR-06 — Sentinel et `build_tcp_command`

`build_tcp_command` est utilisé par Sentinel. La suppression de `-sV` de `PROFILE_FLAGS` se propage à `build_tcp_command`. Vérifier que les tests Sentinel passent.

### NR-07 — `tcp_scan_with_context` pour TOOL-01

`tcp_scan_with_context` utilise `PROFILE_FLAGS` via `build_tcp_command`. Le changement est compatible : la certification porte sur la technique (SYN/CONNECT) et le port scope, pas sur la présence de `-sV`.

---

## 7. Hors périmètre

- Correction du bug OS-01 (timeout hardcodé 60 s) : le timeout reste à 60 s, traitement sécurisé des sorties partielles déjà implémenté dans `_run_nmap_os`.
- Adaptation du rapport HTML/JSON au nouveau mode de scan : les rapports consomment des `Finding` existants, le contrat `Finding` est inchangé.
- Introduction d'un profil "minimal" ou d'un quatrième profil nommé.
- Option `--services` ou `--os` sur des commandes autres que `scan` et `auto_scan`.
- Persistance des arguments CLI dans les métadonnées de session (`sessions` table).
- README pédagogique (français) : livré en même temps que l'implémentation (exigence SentinelX §O), hors périmètre de ce document d'exigences.
- Merge vers `a4-arena` ou `main` : non autorisé par les décisions D-SCAN-MODES-01 à 04.

---

## 8. Réponses aux findings de la revue NETLAB-SCAN-MODES-DESIGN-01-REVIEW.md

Findings adressés dans les documents de conception (DESIGN.md, TASKS.md). Notes spécifiques à REQUIREMENTS.md :

| ID | Sévérité | Traitement |
|---|---|---|
| F-03 | HIGH | EF-07 reste inchangé. La fenêtre d'état partiel entre persist intermédiaire (step 4b) et persist final (step 9) est documentée dans DESIGN.md §5 comme comportement acceptable. EF-07 porte sur l'invariant de non-destruction (findings du scan standard préservés avant toute étape approfondie), ce qui reste correct. |
| F-10 | NIT | Hypothèse A4 : inchangée. La décision de proposer `-O` même si DISCOVER a déjà détecté l'OS est intentionnelle (D-SCAN-MODES-03). Le test correspondant a été ajouté dans TASKS.md T08. |
| NF-01 | MEDIUM | EF-07 (invariant de non-destruction) est pleinement respecté par la correction NF-01 : ne pas persister `svc_findings` (UUIDs orphelins) et enrichir `all_tcp_findings` en mémoire via `_merge_service_versions`. Les findings du scan standard restent intacts en base avec leurs IDs originaux. Détail technique dans DESIGN.md §5 et §12. |
| NF-02 | NIT | Pas d'impact sur les exigences fonctionnelles. EF-11 (Ctrl-C préserve les findings persistés) reste satisfait. L'amélioration du label Ctrl-C est un détail d'implémentation adressé dans DESIGN.md §3 et TASKS.md T05. |
