# SENTINELX — Document de référence maître

**Révision : 2026-11-10 — Synchronisé avec ARENA.md révision 13.**
**Autorité : ce document est la référence officielle du produit pour tous les agents.**
**Pour les décisions de conception détaillées et spécifications complètes de T23-B : voir `ARENA.md` (révision 13) disponible dans les téléchargements du propriétaire.**
**Réconciliation finale V1 (2027-01-02, mission SENTINELX-V1-FINAL-RECONCILIATION-AND-TEST-01) :** branche candidate `final/sentinelx-v1-reconciliation-01`, basée sur `origin/integrate/ci-green-remediation-01` = `01c93d2753df6582a0a6a7db3c3a612b48a4159a` (vérifié le 2027-01-02). La remédiation CI est intégrée au candidat : les commits `96c07b7`, `69716cf` et `01c93d2` sont équivalents par patch-id aux commits requis `f4615ff07389ddf7a6ab69693bc24e3d01a8fccf`, `ef751087d0369499aafd995451c6136a836104d5` et `71797201fce7e399b3484041bf2b8e84a2c830d8` ; ces trois SHA exacts ne sont **pas** ancêtres du candidat et le rapport formel `SENTINELX-CI-GREEN-INTEGRATION-01` est absent du dépôt (écart documenté dans le rapport final). Cette réconciliation consigne les preuves Git vérifiées, la politique définitive du timer Update Checker (principal lundi 09:00 CAT, secours conditionnel lundi 22:00 CAT), le traitement documenté de CVE-SAFETY-01 Phase 2B et l'état des réserves ; aucune acceptation propriétaire ni aucun risque CVE résiduel n'est accepté par la présente réconciliation (voir §14).
**Note de correction Packaging (2027-01-02) :** le merge `5ee0c53` (parents `3cfde57` et `18abefc`) a un arbre identique à `3cfde57` ; `git diff 3cfde57 5ee0c53` est vide. Les statistiques « 18 files, +2553/-45 » attribuées à `3cfde57..5ee0c53` décrivent en réalité `9b2f9e9..18abefc`. Les changements fonctionnels étaient déjà présents dans `a4-arena` via `52f6aa6`, `2603ad8` et `eb91cff` ; le merge a apporté la lignée Git et les rapports. Les rapports historiques sont conservés sans modification.
**Réconciliation documentaire : 2026-12-26 (mission NETLAB-DOCUMENTATION-RECONCILIATION-01) — statuts de tickets et identifiants DEC-xx réconciliés avec `origin/a4-arena` HEAD `982a7fd` (référence historique de cette mission, remplacée depuis par l'état vérifié au §2) et rapports livrés ; aucune décision n'est créée ni réouverte par cette réconciliation.**
**Clôture T22 (2026-12-26, mission T22-CREDENTIALS-V1-INTEGRATION-CLOSURE-01) : décision propriétaire APPROVED — INTEGRATE AND CLOSE ; correctif `54f475f` intégré à `a4-arena` par le merge `b46811d` ; verdict final `T22 — CLOSED — PASS` (voir §6.1 et §6.2).**
**Intégration NETLAB-SCAN-VALIDATION-DEFECTS-FIX-01 (2026-12-26, mission NETLAB-SCAN-VALIDATION-DEFECTS-INTEGRATION-AND-CLOSURE-01) : décision propriétaire APPROVED — INTEGRATE AND CLOSE ; correctifs D-01 à D-05 (`4e3a741`) et preuves de validation intégrés dans `origin/a4-arena` (HEAD cible `dad635a0`) par le merge non-fast-forward `39b6df43cc6edbdb9e4cc6ecab6787da6cbc6497`, sans conflit ; verdict final `NETLAB-SCAN-VALIDATION-DEFECTS-FIX-01 — INTEGRATED — PASS WITH RESERVATIONS` (voir §6.1).**
**Livraison NETLAB-DISCOVER-ARP-AND-OS-SEPARATION-01 (2026-12-26, mise à jour 2027-01-02) :** branche isolée `netlab/discover-arp-os-separation-01` (base `070e778`) ; correction D1 (ARP privilégié local IPv4) et D2 (séparation DISCOVER / OS) livrée et testée. **Intégration code : `f2e10be` intégré à `origin/a4-arena` via le merge `9a65168` (2026-12-29, vérifié ancêtre du candidat)** ; validation réelle sudo/ARP interactive sur `192.168.1.0/24` toujours `NOT VERIFIED` ; acceptation propriétaire non consignée ; `main` inchangée — voir rapports `agent-exchange/netlab-scan/NETLAB-DISCOVER-ARP-AND-OS-SEPARATION-01-REPORT.md` et `agent-exchange/SENTINELX-NMAP-PRODUCT-VERSION-AND-ARP-INTEGRATION-01-REPORT.md`, et `docs/IMPLEMENTATION-TRACKING.md`.

**Intégration et vérification hebdomadaire SENTINELX-REPOSITORY-UPDATE-CHECKER-INTEGRATION-AND-WEEKLY-SCHEDULE-01 (2026-12-30) :** Repository Update Checker (`feature/sentinelx-repository-update-checker-01`, HEAD `31c4b02`) intégré à `origin/a4-arena` (`9af2a87`, puis `140fc76` pour la vérification hebdomadaire) après clôture de la synchronisation locale DeepSeek (`9cf7416`) ; travaux locaux non commités préservés (7 fichiers suivis) ; ajout de la vérification hebdomadaire non destructive `netlab update schedule enable|disable|status` (timer `systemd --user` `sentinelx-update-check.timer`, service exécutant uniquement `update check --scheduled` en lecture seule) ; rapports `agent-exchange/SENTINELX-REPOSITORY-UPDATE-CHECKER-INTEGRATION-01-REPORT.md` et `agent-exchange/SENTINELX-REPOSITORY-UPDATE-WEEKLY-SCHEDULE-01-REPORT.md` ; doc `docs/REPOSITORY-UPDATE-CHECKER.md`. **Politique définitive du timer (2027-01-02, mission de réconciliation finale) :** exécution principale le lundi à 09:00 CAT et secours conditionnel le lundi à 22:00 CAT uniquement si la semaine locale n'a pas déjà enregistré de complétion valide (`weekly_state.json`, verrou `flock` partagé avec le sondage réseau, `Persistent=true`, aucune duplication/concurrence) ; le code, les tests et la documentation sont mis à jour dans le candidat final. Réserves : revues indépendantes Kiro ciblées du timer et du rattrapage non réalisées, politique tags/releases/signatures/checksums hors périmètre, mise à jour pipx distincte non implémentée.

**Extension SENTINELX-UPDATE-CHECK-NETWORK-RECOVERY-01 (2026-12-30) :** ajout du rattrapage réseau unique de la vérification hebdomadaire (`core/update_recovery.py`, option interne `update check --scheduled --retry-probe`, états `CHECKED_SUCCESS`/`RETRY_PENDING`/`RETRY_RUNNING`/`RETRY_COMPLETED`/`RETRY_FAILED`/`RETRY_EXHAUSTED` dans `~/.netlab/update_check/retry_state.json`, sondage TCP/local toutes les 5 minutes sans `git ls-remote`, verrou `flock`, tentative marquée consommée avant exécution, aucune deuxième tentative, aucune erreur d'authentification rattrapée, `disable` annule le rattrapage) ; 28 tests dédiés PASS ; rapport `agent-exchange/SENTINELX-UPDATE-CHECK-NETWORK-RECOVERY-01-REPORT.md` ; doc `docs/REPOSITORY-UPDATE-CHECKER.md`. Intégré à `origin/a4-arena` (`071249b`, `c6e9e45`/`8b149a7`). Aucune décision existante modifiée ; réserve : revue indépendante Kiro ciblée du nouveau mécanisme non réalisée.

**Livraison historique SENTINELX-REPOSITORY-UPDATE-CHECKER-01 (2026-12-29) :** implémentation initiale du Repository Update Checker (`netlab update check|fetch|apply`) sur la branche isolée `feature/sentinelx-repository-update-checker-01`, base `origin/a4-arena` = `ddd1fa414813516b7bcfbaf63de61697796f9bfd`, commit d'implémentation `19942b2` ; **non intégrée à `a4-arena` à la date de cette livraison** (depuis intégrée, voir ci-dessus) ; rapport `agent-exchange/SENTINELX-REPOSITORY-UPDATE-CHECKER-01-REPORT.md` ; documentation `docs/REPOSITORY-UPDATE-CHECKER.md`. Réserves : politiques tags/releases/signatures/checksums non définies et hors périmètre, mise à jour pipx distincte non implémentée.

---

## 1. Contexte produit

**SentinelX** est une plateforme open-source d'audit cybersécurité en Python. Le produit V1, **NetLab**, est un outil CLI d'audit réseau cross-platform (Windows + Linux).

**Principe fondateur :** comprendre une attaque est le prérequis pour s'en défendre. Chaque fonctionnalité offensive est associée à sa contrepartie défensive — commande d'attaque, technique de détection, méthode de remédiation.

**Pipeline central :** `DISCOVER → DETECT → ASSESS → EXPLAIN → LEARN → REMEDIATE → VERIFY`

**Stack technique :** Python 3.11+, Typer (CLI), Rich (affichage), SQLite (stdlib `sqlite3`), nmap + enum4linux-ng (outils externes, venv séparé), Jinja2 (rapports).

**Avis légal :** SentinelX est conçu exclusivement pour les réseaux et systèmes que vous possédez ou avez autorisation écrite explicite de tester.

---

## 2. État réel du dépôt

```
Dépôt    : $SENTINELX_REPO
Branche  : a4-arena (développement) ; branche candidate finale : final/sentinelx-v1-reconciliation-01
HEAD     : candidat final basé sur 01c93d2753df6582a0a6a7db3c3a612b48a4159a
           (origin/integrate/ci-green-remediation-01, vérifié le 2027-01-02 ; HEAD final = commit de publication de la branche)
           origin/a4-arena = c7258f52c7018255d18f3e3d79f3ee7bc414ec5a (vérifié le 2027-01-02)
           origin/main     = 8366722f742fcab0c76881b3b74629025b84eb44 (vérifié le 2027-01-02)
Tests    : CI GitHub Actions run 52942818441 sur 01c93d2 (2026-12-31) : success, 4868 passed, 2 skipped, 0 failed.
           Mesures historiques conservées : 2024–2026 passed à HEAD 3657498 ; 2083 passed à HEAD 9034f01
           (mesures d'agents, non revues par tiers). Campagne locale complète du candidat final :
           voir rapport agent-exchange/SENTINELX-V1-FINAL-RECONCILIATION-AND-TEST-01-REPORT.md §8.
Deps     : paramiko 5.1.0, smbprotocol 1.17.0 (installés dans venv principal)
```

**État courant (réconciliation finale V1 du 2027-01-02, base candidate `01c93d2`, `origin/a4-arena` = `c7258f5`) :**

- **Intégrations récentes sur `a4-arena` (merges/commits vérifiés jusqu'au 2026-12-30) :** CONFIDENCE-CLI (`85870ac`/`7fe08ed`, acceptée 2026-12-17, voir §6.4) ; T20 (`23a8d04`) ; FINDINGS-LIST-ENRICHMENT-01 (`70fcf95`) ; REP-01 (`8ea9ffb`) ; CLI-01 (`5f21969`) ; SCAN-SUDO-01 (`6c0b746`) ; SCAN-01 Lots 1–3 (`8ae0a85`) ; T24 (`c7ed823`) ; TOOL-01 complet + correction R-1 (`a76d9e8`, sous réserves — §6.6) ; SCO-03 (`3621e35`) ; NETLAB-SCAN-MODES-01 (`02666af`) ; D6-C3 (`1a63663`) ; T23-B état `silent` (`d9509ab`) ; A2-01/DEC-11 (`02591f1`) ; T22 (`b46811d`, CLOSED — PASS, 2026-12-26) ; NETLAB-SCAN-VALIDATION-DEFECTS-FIX-01 (`39b6df4`, INTEGRATED — PASS WITH RESERVATIONS, 2026-12-26) ; AUTO-SCAN-SCORING-CVE-FIX-01 (`feb888b`/`febc002`/`c292123`, rapport d'intégration `3cfde57`, INTEGRATED — PASS) ; Packaging/Interactive CLI (`5ee0c53`, changements déjà présents via `52f6aa6`/`2603ad8`/`eb91cff`, note de correction ci-dessus) ; ARP/OS separation (`f2e10be` via merge `9a65168`, validation réelle `NOT VERIFIED`) ; TOOL-01 enum4linux user path (`04f87b0`–`87410c7`, intégré) ; Repository Update Checker + timer + rattrapage réseau (`19942b2`–`071249b`, `8b149a7`/`c6e9e45`, intégré à `origin/a4-arena`) ; docs validation opérationnelle (`d52c99f`–`c7258f5`).
- **Remédiation CI (`SENTINELX-CI-GREEN-REMEDIATION-01`) :** branche `fix/ci-green-remediation-01` (`7179720`, CI run `52936165558` success, 4868 passed / 2 skipped) non intégrée telle quelle ; intégrée au candidat via `origin/integrate/ci-green-remediation-01` (`96c07b7`, `69716cf`, `01c93d2`, patch-id équivalents aux trois commits requis ; CI run `52942818441` success sur `01c93d2`). La CI de `origin/a4-arena` reste rouge avant intégration (dernier run connu `52778801129`).
- **Sentinel :** T23-B clôturé (état `silent` pour `host_ports_initialized`, `state="whitelisted"` conservé pour les événements whitelist légitimes) ; SENTINEL-NOTIF-01 livré (`9321143`, accepté 2026-12-05) ; SENTINEL-NETID-01 intégré (`c2f6f4b`, réserves acceptées) ; VERIFY-01 clos avec réserves. **SENTINEL-NETID-PROVISIONAL-BASELINE-01** : travail local non commité dans le workspace principal (7 fichiers suivis modifiés) — **non intégré**, décision de report en VNext consignée dans le rapport final (Lot B), modifications originales préservées.
- **TOOL-01 :** lots L0–L7 livrés et intégrés (`a76d9e8`) sous réserves explicites (DTD lot 2 NON PROUVÉ, C26/C28 `OWNER_DECISION_REQUIRED`, D1/Windows `[LAB]/[DEFERRED]`) ; correctif enum4linux-ng user path intégré (`04f87b0`–`87410c7`) avec revue Kiro sans anomalie bloquante et rapport de validation SMB réel ; acceptation de TOOL-01 global non prononcée ; C26/C28 toujours non tranchées (aucune preuve de décision propriétaire dans le dépôt).
- **CVE-SAFETY-01 :** Phase 2B clôturée par le propriétaire le 2026-12-17 en `CLOSED WITH RESERVATIONS` ; 7 entrées CONDITIONAL dans `knowledge/cve_db.json` (6 actives + ProFTPD documentaire inactive) ; la mention « 5 CVE CONDITIONAL » du préflight n'a pas de liste nominative vérifiable dans le dépôt ; aucun nouveau statut résolu, aucune acceptation de risque résiduel prononcée (voir §6.1 et `docs/CVE-SAFETY-01-PHASE2B-RECONCILIATION.md`).
- **Décisions DEC-xx instruites ou clôturées depuis l'audit du 2026-12-03** : DEC-11 (approuvée, 2026-12-25), DEC-07 (Option A, 2026-12-25), DEC-09 (approuvée, 2026-12-25), DEC-12 (clôturée, 2026-12-24) — enregistrées sur des branches de clôture du propriétaire non intégrées à `a4-arena` et reprises dans §5bis ; DEC-04 tranchée de fait par la clôture D6-C3 (2026-12-25, entérinement formel non consigné). Les rapports correspondants existent sur ces branches et sont absents de `origin/a4-arena` (références annotées en §5bis et §6.1).

**Fichiers non suivis (observés, non attribués à la réconciliation) :** le workspace principal contient des fichiers non suivis préexistants (ex. `.vscode/`, `opencode.json`, rapports `agent-exchange/` de missions en cours) ; ils ne font pas partie de cette livraison. `cli.py.rej` n'existe plus à cette base.

**Sauvegardes Git conservées :**
```
refs/tags/backup/pre-centralisation-verified         → d2aa8a2
refs/tags/backup/pre-centralisation-20261031-121431  → d2aa8a2
refs/heads/backup-a4-arena-d2aa8a2                   → d2aa8a2
```

**Note SSH (mise à jour 2026-12-26) :** les fixtures de `test_ssh_creds.py` sont indépendantes de l'umask depuis le correctif intégré par le merge `b46811d` (T22). Les 58 tests SSH passent sous `umask 022` et sous `umask 002` ; les contrôles de sécurité de production sur le trust store sont inchangés.

---

## 3. Bases SQLite — distinction critique

| Base | Chemin | Identifiant | Rôle |
|---|---|---|---|
| Sessions NetLab | `~/.netlab/sessions/<session_id>.db` | `session_id` (ex. `session-79adb9b2`) | Findings d'audit, assets, session d'audit |
| Sentinel | `~/.netlab/sentinel/<network_id>.db` | `network_id` (hash 12 chars, ex. `4e62187d8d56`) | Baseline, events, sentinel_state, control |

🔒 `session_id` ≠ `network_id`. Les fonctions `sentinel_*` dans `core/database.py` utilisent `network_id` ; les autres utilisent `session_id`. Ne jamais confondre.

---

## 4. Règles architecturales non négociables

1. `ZERO print()` dans les modules → `core/logger.py::display()`
2. `ZERO import sqlite3` hors `core/database.py`
3. `ZERO calcul risk_score` hors `core/risk_scorer.py`
4. Confirmation `(y/n)` avant toute action réseau active
5. `List[Finding]` en retour des modules scanners
6. Toujours typer les fonctions (paramètres + retour)
7. README pédagogique par module (français)
8. `Finding` est le contrat central — tout module produit des `Finding`

---

## 5. Décisions verrouillées

Ces décisions sont closes et ne peuvent être remises en question sans autorisation explicite du propriétaire.

| Décision | Statut |
|---|---|
| DQ-01 : VERIFIED exclu du score courant | Fermée (steering §H, aucun code) |
| DQ-02 : `device_fingerprint` hors VERIFY/scoring | Implémentée (T09) |
| DQ-SMB : enum4linux-ng venv séparé | Implémentée (T14) |
| DQ-SMB-share : writable HIGH/PROBABLE (anon), MEDIUM/PROBABLE (auth) | Implémentée (T19) |
| T23-B : 5 nouveaux types sans Finding (4 observations + 1 interne) | Verrouillée |
| T23-B : ICMP seul jamais preuve d'absence | Verrouillée |
| T23-B : `SERVICE_CHANGED` exclu | Verrouillée |
| T23-B : `new_port` HIGH provisoire | Verrouillée |
| T22 scope V1 : FTP, SNMP, SSH-password, SMB | Verrouillée |
| T21 critère 7 : colonne `Target` → `Port`, IP portée par l'en-tête de groupe | Déviation acceptée (2026-11-08) |

**Décisions A1 approuvées par le propriétaire** (inscription à l'Étape 0 ; plan V2.2 approuvé, DEC-02, 2026-11-13) :

| Décision | Statut |
|---|---|
| A1 : hôte absent du cycle → remise à zéro des compteurs de ses ports (V4) | Approuvée |
| A1 : fermeture individuelle après deux observations `closed` explicites consécutives, pour chaque port connu ; aucun seuil global (G-b écartée ; G-c reportée) | Approuvée |
| A1 : aucune fermeture confirmée sur passage `closed` → `filtered` | Approuvée (réserve à consigner) |
| A1 : validation XML commune au monitor et à l'apprentissage de baseline | Approuvée |
| A1 : compteurs intermédiaires non restaurés après redémarrage (R7) ; redémarrages répétés = conséquence documentée | Approuvée |
| D5-B : preuve de fermeture dans `events.details` | Conception approuvée (2026-11-13) ; implémentation non autorisée à cette date — **état courant : implémenté (commit `3d17dd7`), accepté avec réserves (Arena : PASS WITH RESERVATIONS)** |
| D1 : distinction preuve / historique | Approuvée ; DEC-03 Option A approuvée (libellés exacts dans `docs/SENTINEL-TCP-STATES.md` §7.3) ; **implémentée et acceptée le 2026-11-26 (commit `163a73c`)** |
| D6 : ticket indépendant hors A1 | Approuvé ; clôturé avec l'option C3 — D6-C3 intégré à `a4-arena` le 2026-12-25 (merge `1a63663`, acceptation propriétaire approuvée le 2026-12-25) ; DEC-04 tranchée de fait, entérinement formel non consigné |
| CRED-02 : absence de candidats SSH génériques | Conforme à `docs/T22-CREDENTIALS.md` ; sans ticket |
| NET-01 : réseau `192.168.57.0/24` | Non reproduit ; `--target` obligatoire ; sans ticket de code |
| ARENA §9.6 | Supersédée par la politique A1 approuvée ; `docs/MASTER-REFERENCE.md` est le document maître officiel |
| D3 : `runtime_id = opencode-desktop-2.5.1`, `adapter_id = opencode-desktop` | Gelée — approbation propriétaire 2026-12-14 (trace historique conservée) |
| D3 — révision du contrat : `runtime_id = opencode-desktop` stable et contrat fonctionnel version-neutre ; versions observées service/API/CLI enregistrées par tuple ; preuves historiques `desktop-2.5.1` intactes | Approuvée — avenant propriétaire 2026-12-22 (`agent-exchange/ecc-core-editor-adapters/D3-DESKTOP-FREEZE-2.5.1-ADDENDUM-2026-12-22.md`), mission `SXAG-FINAL-UNBLOCK-AND-ACTIVATION-02` |

**Décision DEC-05 — exécution privilégiée des commandes credentials** (décision propriétaire du 2026-11-21) :

| Élément | Décision |
|---|---|
| Décision initiale (Option B) | Refus de `creds_check` lorsque l'effective UID est 0 (via `sudo` ou exécution directe en root). Le credential testing s'exécute depuis la session normale de l'utilisateur, sans élévation de privilèges. |
| Décision complémentaire | Le refus est étendu à `creds list` et `creds show`, y compris en lecture seule. |
| Condition de référence | `os.geteuid() == 0` (POSIX). La détection ne repose pas uniquement sur `SUDO_USER`/`SUDO_UID`. |
| Effet du refus | Aucun accès, lecture, déchiffrement, création ou initialisation du vault ; aucune session de credential testing ; aucune transmission de credential ; aucun accès réseau ; aucune écriture persistante ; aucune modification de baseline ou d'état. |
| Message | « Les commandes creds ne peuvent pas être exécutées avec les privilèges root. Relancez SentinelX sans sudo. » (code de sortie à préciser dans les critères d'acceptation de CRED-01). |
| Portée | Uniquement les trois commandes `creds`. `scan`, `monitor`, rapports, cleanup et autres commandes réseau restent à examiner séparément. |
| Windows | Règle POSIX uniquement ; aucune politique Administrator n'est définie par cette décision. |
| Exception root interactive | Aucune exception implicite ; toute exception nécessiterait une décision distincte. |
| Migration / stockage | Aucune migration automatique ; `NETLAB_HOME` hors V1 ; aucun changement de schéma SQLite, de format du vault, de KDF ni de verrou. |

**DEC-05 — état et questions encore ouvertes.** DEC-05 n'est **pas entièrement clôturée**. **CRED-01 est implémenté et accepté par le propriétaire avec réserves explicites** ; l'audit Arena a exécuté **533 tests ciblés réussis** (`umask 022`). **Réserves non corrigées** : tests symlink dédiés à `validate_vault_location()`, interruption/création partielle du vault, garde de `open_vault()` bas niveau, coexistence de deux résolveurs, différence `uid`/`euid` dans `_private`, suite complète du dépôt non exécutée. Aucune migration automatique ; aucun changement de schéma, KDF ou format. Points non tranchés : validation de `SUDO_USER`/`SUDO_UID` ; détection d'un ancien `/root/.netlab` sans création silencieuse d'un second vault ; comportement des autres commandes SentinelX sous `sudo` ; propriété et permissions des fichiers créés dans le home utilisateur par des commandes privilégiées ; périmètre exact du résolveur `core/user_paths.py` ; procédure manuelle de récupération d'un ancien coffre ; compatibilité Windows et éventuelle politique Administrator.

---


## 5bis. Index des identifiants de décision

### Décisions externes au registre

Ces identifiants sont cités dans le suivi et les plans TOOL-01. Ils sont **indexés sans être promus** : leur statut réel est indiqué ; aucune décision n'est créée ici.

**D-01 à D-12** (TOOL-01) : décisions d'implémentation acquises lors du plan L1. Source : `agent-exchange/tool-01/TOOL-01-L1-IMPLEMENTATION-PLAN.md` §1 ; réitérées dans L2/L3. Statut : **acquises, non rouvertes**.

**A.1–A.7** : arbitrages soumis lors du plan L1. Source : `agent-exchange/tool-01/TOOL-01-L1-OWNER-DECISIONS.md`. Statut : A.2 et A.4 couverts par L0 ; A.1, A.3, A.5, A.6, A.7 — **ouverts**.

**O-01–O-14** : identifiants du paquet V2.2 (document sans autorité actuelle). Statut : **non instruites**.

### Identifiants non instruits — cités comme dépendances dans TRACKING

| Identifiant | Tickets dépendants | Statut | Source (sans autorité) |
|---|---|---|---|
| **DEC-04** | D6 | non instruite formellement ; tranchée de fait par la clôture D6-C3 (option C3 acceptée le 2026-12-25) | paquet V2.2 `PLAN-tickets-global.md` |
| **DEC-08** | SCO-03 | non instruite (SCO-03 clôturé avec réserves le 2026-12-25 indépendamment de DEC-08) | paquet V2.2 |
| **DEC-14** | (plan TOOL-01) | non instruite | paquet V2.2 |
| **DEC-16** | REP-01 | non instruite (REP-01 intégrée à `a4-arena` le 2026-12-20, merge `8ea9ffb`) | paquet V2.2 |
| **DEC-17** | (plan TOOL-01) | non instruite | paquet V2.2 |

### Décisions instruites par le propriétaire (réconciliation du 2026-12-26)

Ces décisions ont été prononcées par le propriétaire. Les décisions DEC-07, DEC-09 et DEC-12, et la clôture documentaire de DEC-11/A2-01, sont enregistrées sur des **branches de clôture du propriétaire non intégrées** à `a4-arena` au moment de cette réconciliation ; les rapports cités résident sur ces branches (voir les chemins relatifs indiqués). L'état opérationnel fait foi dans `docs/IMPLEMENTATION-TRACKING.md`.

| Identifiant | Tickets | Statut | Date | Référence (branche / commit) |
|---|---|---|---|---|
| **DEC-07** | SCO-02 | approuvée — Option A (statu quo) | 2026-12-25 | branche `sco-02/dec-07-closure-01` (`89cd894`) ; rapport `agent-exchange/sco-02/SCO-02-DEC-07-CLOSURE-01-REPORT.md` — **présent uniquement sur cette branche, absent de `origin/a4-arena` et du candidat final** |
| **DEC-09** | SCO-01 | approuvée (distinction stricte CVSS / `risk_score` interne ; aucun correctif requis) | 2026-12-25 | branche `sco-01/dec-09-final-closure-01` (`32cc5b6`) ; rapport `agent-exchange/sco-01/SCO-01-DEC-09-FINAL-CLOSURE-01-REPORT.md` — **présent uniquement sur cette branche, absent de `origin/a4-arena` et du candidat final** |
| **DEC-11** | A2-01 | approuvée — Option 1 | 2026-12-25 | implémentation `9c8953b` (branche `a2-01/dec-11-implementation-01`) ; revue `7fab22a` (branche `a2-01/dec-11-review-01`) ; clôture `ec10707` (branche `a2-01/dec-11-final-closure-01`, non intégrée) ; **code intégré à `a4-arena` par le merge `02591f1` (2026-12-26)** ; rapport `agent-exchange/a2-01/A2-01-DEC-11-IMPLEMENTATION-01-REPORT.md` |
| **DEC-12** | OS-01 | clôturée — timeout OS Nmap fixe à 60 s pour V1 (pas de 120 s, non configurable) ; réouverture conditionnelle | 2026-12-24 | branche `docs/dec-12-closure` (`6bd97d3`) ; rapports `agent-exchange/os-01/OS-01-MEASUREMENT-01-REPORT.md` (`os-01/measurement-01` @ `860494e`), `OS-01-REAL-VM-MEASUREMENT-02-REPORT.md` (`os-01/real-vm-measurement-02` @ `f805554`), `OS-01-TIMEOUT-HANDLING-01-REPORT.md` (`os-01/timeout-handling-01` @ `30439f6`) — **présents uniquement sur leurs branches respectives, absents de `origin/a4-arena` et du candidat final** |

#### Détail des décisions

**DEC-07 — SCO-02 : port `info` CONFIRMÉ dans le score global** (approuvée le 2026-12-25, Option A — statu quo).
Les Findings `severity = INFO`, `confidence = CONFIRMED`, `status = OPEN` **restent inclus** dans le calcul du global risk score (`core/risk_scorer.py::get_global_score()`). Le score individuel correspondant reste `5.0` selon les règles actuelles. Aucun filtre d'exclusion sur `severity = INFO` n'est défini. Note terminologique : `CONFIRMED` est une valeur de l'enum `Confidence`, pas de `FindingStatus` ; le statut concerné est `OPEN`.

**DEC-09 — SCO-01 : distinction stricte CVSS / score de risque interne** (approuvée le 2026-12-25).
Verdict du diagnostic : `NOT REPRODUCED` — aucune confusion entre `cvss_score` et `risk_score` n'a été reproduite. Décision : (1) le libellé `CVSS` est exclusivement réservé à `Finding.cvss_score` (données CVE) ; (2) le `risk_score` interne reste présenté sous le libellé `Current risk`, avec la clé JSON `current_risk_score` ; (3) le champ `risk_scope` conserve sa sémantique actuelle (`current` / `historical_only`) ; (4) aucune confusion entre CVSS et score de risque interne n'est autorisée. **Aucun correctif de code n'est requis.**

**DEC-11 — A2-01 : support des identifiants courts `FD-XXXXXXXX` pour Findings** (approuvée le 2026-12-25, Option 1).
Les commandes `netlab findings show` et `netlab sentinel findings show` acceptent les identifiants courts `FD-XXXXXXXX` (8 hexadécimaux après le préfixe `FD-`, insensible à la casse) en plus de l'UUID complet. Implémentation : `core/database.py` (`sentinel_read_finding()` étendu) et `cli.py` (aide de `sentinel_findings_show`), commit `9c8953b`, intégré à `a4-arena` par le merge `02591f1`. **Contrôles de sécurité conservés** : SQLite lecture seule (`mode=ro`, `PRAGMA query_only=ON`), profil `sentinel`, filtre `sentinel.*`, exclusion des `scan_outcomes`, sessions mixtes refusées, aucun appel au résolveur générique `resolve_finding_id()` pour Sentinel, contrôles UUID intacts, aucune écriture SQLite. Tests : 121 passés (31 `test_sentinel_consultation.py` + 20 `test_sentinel_findings_list.py` + 70 `test_cli.py -k findings`). **Verdict : `PASS WITH RESERVATIONS`** — acceptation du propriétaire consignée sur la branche de clôture `a2-01/dec-11-final-closure-01` (commit `ec10707`, non intégrée à `a4-arena`). **Réserve conservée :** collision de préfixe `FD-XXXXXXXX` statistiquement improbable (8 hexadécimaux sur 16⁸ combinaisons) ; en cas de collision, le resolver exige l'UUID complet.

**DEC-12 — OS-01 : délai OS Nmap** (clôturée le 2026-12-24).
Le timeout de l'identification OS Nmap est **fixé à 60 secondes** pour SentinelX V1 ; il n'est ni porté à 120 secondes, ni rendu configurable pour le moment. Justification : mesure réelle sur `VM-LAB-A` — identification OS terminée en **9,10 s**, timeout de 60 s non atteint, XML valide, OS identifié (`Microsoft Windows Server 2022`, précision 96, `os_detection_failures=0`). **Limite :** une seule VM testée ; le résultat ne se généralise pas à tous les réseaux. **Sorties partielles** : traitées séparément par les tests synthétiques et le correctif ciblé OS-01 (`os-01/timeout-handling-01`), qui ne modifie pas le timeout de 60 s. **Condition de réouverture :** disponibilité d'un autre réseau de test autorisé et mesure réelle démontrant qu'un timeout de 60 s est insuffisant ou régulièrement atteint. **Note :** la clôture de DEC-12 ne vaut pas acceptation globale d'OS-01 ; les branches OS-01 ne sont pas fusionnées et l'acceptation propriétaire d'OS-01 reste requise.

Une dépendance vers un identifiant « non instruit » reste un **blocage explicite** : le ticket concerné ne peut avancer sans décision propriétaire sur cet identifiant. Pour DEC-07, DEC-09, DEC-11 et DEC-12, le blocage est levé par la décision propriétaire référencée ci-dessus.

## 6. Feuille de route — statuts

### 6.1 Tickets livrés

Les statuts ci-dessous sont établis à partir de `git log`, `git show --stat`, et tests exécutés. Une validation indépendante critère par critère n'a pas été effectuée par un tiers sauf mention contraire.

| Ticket | Commit(s) | Contenu | Preuves |
|---|---|---|---|
| T17 | `1bcb25e` | README `netlab findings rescan` | git show --stat |
| T16 | `97f644b` | KB lookup CVE-specific | git show --stat |
| P2-3 + T12 | `3a5ef3a` | CLI standalone + suggestions | git show --stat |
| T14 | `e6ff855` | Migration smb_enum → enum4linux-ng | git show --stat |
| T18 | `545708d` | OS device_fingerprint → CVE matching | git show --stat |
| T19 | `9a5dbbf` | SMB enrichment (writable/users/policy) | git show --stat |
| fix | `1de5cd7` | CLI "Global score" → "Worst Current Threat" | git show --stat |
| logo | `fb42dae` | Rapport logo SentinelleX.png | git show --stat |
| T23-A | `d5459d3`, `a4ee6a6`, `016df75` | Monitor UX plain-log + progress line | git show --stat |
| D1–D4 | `d2aa8a2` | Event persistence reliable | git show --stat |
| B1–B7/C1 | `c80acf6`, `4bc4d5a`, `1ee02c9` | Baseline learning/relearn reliable | git show --stat |
| T26 | `ec1d6a2`, `8288cee` | python-whois 0.9.6 + WHOIS/RDAP structuré | git show --stat |
| T21 | `5e2be6b` | `findings list` groupé par machine (déviation critère 7 acceptée, voir §5) | git show --stat, tests `test_cli.py` section T21 |
| T23-B | `3657498` | Extension détections Sentinel (spec ARENA.md §9, révision 12) | Commit + push + revue Kiro. Tests : 2024–2026 passed. Non re-vérifié par tiers. |
| T23-B-SILENT-EVENT-STATE-01 | `08ee34a` (implémentation), merge `d9509ab` | État `silent` pour `host_ports_initialized` (remplace le contournement de quota par `state="whitelisted"` ; événements whitelist légitimes conservés) | `INTEGRATED — PASS` (rapport `agent-exchange/t23-b-silent-event-state/T23-B-SILENT-EVENT-STATE-REPORT.md`) ; réserve `_classify_host`/champ `dev` conservée |
| CONFIDENCE-CLI | `85870ac` (initial), `7fe08ed` (contre-revue + corrections) | Colonne `Confidence` dans les tables de findings | §6.4 — accepté par le propriétaire le 2026-17 (2026-12-17) |
| CVE-SAFETY-01 | `caf1078` (merge) | Sécurité de la base CVE locale (Phases 1, 2A, 2B, 3) | **CLOSED WITH RESERVATIONS** — décision propriétaire du 2026-12-17 ; contre-revue `PASS WITH RESERVATIONS` (`agent-exchange/CVE-SAFETY-01-GLOBAL-COUNTER-REVIEW-DEEPSEEK.md`) ; clôture `agent-exchange/CVE-SAFETY-01-OWNER-CLOSURE.md` |
| T20 | `0f723a9` (implémentation), merge `23a8d04` | Rapport HTML — refonte présentation (§7) | Intégré à `a4-arena` le 2026-12-20 ; contre-revue `PASS` (`agent-exchange/t20/T20-INDEPENDENT-REVIEW-AND-FINALIZATION.md`) ; acceptation propriétaire non consignée séparément |
| T25 | `f87b140` (initial), correctif `34a9149` | 1 confirmation par opération réseau | Validé et accepté par le propriétaire le 2026-12-06 (`PASS WITH RESERVATIONS` — `agent-exchange/t25/T25-VALIDATION-REPORT.md`) |
| T24 | `cf5d821` (code), validation `c7ed823` (merge) | `dns_enum` + `passive_recon` corrections | Validé techniquement — **PASS WITH RESERVATIONS** (`agent-exchange/t24/T24-VALIDATION-REPORT.md`, 177 tests) ; intégré à `a4-arena` le 2026-12-21 (`c7ed823`) ; **acceptation propriétaire non prononcée** ; réserve ouverte : `Exposure.UNKNOWN` (contrat `Finding`) à trancher |
| SCAN-01 | Lots 1 `98179fb`/`c7489e6`, lot 2 `98132c2`, lot 3 `aaad4a6` | Fiabilité des scans TCP/UDP et service/version detection | **LIVRÉ — `OWNER ACCEPTED WITH RESERVATIONS` (2026-12-17)** ; contre-revue GLM-5.3 `PASS WITH RESERVATIONS` ; réserves maintenues (C26/C28, gate UDP, divergence Monitor R2, R-3/B09, `fcntl` POSIX) ; rapports : `agent-exchange/scan-01/SCAN-01-LOT-3-IMPLEMENTATION-REPORT.md`, `agent-exchange/scan-01/SCAN-01-GLOBAL-INDEPENDENT-REVIEW-GLM53.md` |
| SENTINEL-NOTIF-01 | `9321143` | Rendre les notifications masquées de Sentinel Monitor consultables | **Implémenté et accepté par le propriétaire le 2026-12-05** ; contre-revue indépendante `PASS` ; specs `agent-exchange/sentinel-notif-01/SENTINEL-NOTIF-01-IMPLEMENTATION-SPEC.md` |
| SENTINEL-NETID-01 | implémentation `2fc09b3`, tests `735cb3b`, merge `c2f6f4b` | Stabiliser l'identité réseau Sentinel Monitor (MAC passerelle) | **Intégré à `a4-arena` (merge `c2f6f4b`) avec trois réserves acceptées par le propriétaire** ; verdict technique initial `PARTIAL` conservé ; rapports : `agent-exchange/sentinel-netid-01/SENTINEL-NETID-01-IMPLEMENTATION-REPORT.md`, `agent-exchange/integration/A4-ARENA-NETID-CLIUX-INTEGRATION-REPORT.md` |
| CLI-UX-01-B | merge `6d051a4`, correctif `87f42bc` | Localisation du refus de découverte et alignement des tests CLI | **CLOSED** — intégrée ; réserves préexistantes (2 tests Rich progress sous Rich 15.0.0, prouvés sur baseline `7525cdf`) |
| D6 / D6-C3 | `1a63663` (merge) | Politique des ports filtrés à l'apprentissage baseline — option C3 | **CLOSED — PASS** ; option C3 acceptée par le propriétaire le 2026-12-25 et intégrée (merge `1a63663`) ; DEC-04 tranchée de fait ; rapport `agent-exchange/d6/D6-C3-FINAL-INTEGRATION-REPORT.md` |
| SCO-03 | code `2134ed8`, corrections, merge `3621e35` | Ports 512–514 sans règle | **CLOSED — PASS WITH RESERVATIONS** (intégré le 2026-12-25, `3621e35`) ; réserve R-09 maintenue ; rapport `agent-exchange/sco-03/SCO-03-FINAL-CLOSURE-REPORT.md` |
| A2-01 / DEC-11 | implémentation `9c8953b`, merge `02591f1` | Résolution d'identifiants incohérente (IDs courts `FD-XXXXXXXX`) | **CLOSED — PASS WITH RESERVATIONS** ; décision DEC-11 Option 1 approuvée le 2026-12-25 ; intégrée à `a4-arena` le 2026-12-26 (merge `02591f1`) ; rapport `agent-exchange/a2-01/A2-01-DEC-11-IMPLEMENTATION-01-REPORT.md` (voir §5bis) |
| NETLAB-SCAN-MODES-01 | 9 commits, merge `02666af` | Modes `--services` / `--os` et `auto_scan` (T01–T10) | **CLOSED — PASS WITH RESERVATIONS** ; intégré à `a4-arena` le 2026-12-25 (merge `02666af`) ; revue de code `APPROVED` ; rapports : `agent-exchange/scan-modes/NETLAB-SCAN-MODES-FINAL-INTEGRATION-REPORT.md`, `agent-exchange/scan-modes/NETLAB-SCAN-MODES-IMPL-01-CODE-REVIEW.md` |
| REP-01 | `c04ed50`, merge `8ea9ffb` | « 0 » du rapport = quota de notification 60 min | **Passage en PASS** et **intégration à `a4-arena` le 2026-12-20** (merge `8ea9ffb`) ; verdict de l'intégration consigné dans `agent-exchange/integration/A4-ARENA-PASS-BRANCHES-INTEGRATION-REPORT.md` ; **acceptation propriétaire non prononcée** ; DEC-16 reste non instruite ; **référence `agent-exchange/rep-01/REP-01-REPORT.md` : absente de tous les refs et de l'historique — référence obsolète, rapport jamais publié** |
| CLI-01 | `38fa60d`, merge `5f21969` | Annulation SMB confondue avec « aucun résultat » | **Intégré à `a4-arena` le 2026-12-20** (merge `5f21969`) — **PASS WITH RESERVATIONS** ; option B (confirmation unique côté CLI) conservée ; réserves R1/R2 conservées (`agent-exchange/integration/A4-ARENA-PASS-BRANCHES-INTEGRATION-REPORT.md`) ; **acceptation propriétaire non prononcée** ; **référence `agent-exchange/cli-01/CLI-01-REPORT.md` : absente de tous les refs et de l'historique — référence obsolète ; seul `CLI-01-CANCELLATION-DIAGNOSTIC-01-REPORT.md` existe sur la branche `cli-01/cancellation-diagnostic-01` @ `5a7516b`** |
| SCAN-SUDO-01 | `faa31cd`, merge `6c0b746` | Élévation de privilèges ciblée pour `nmap` sous `sudo` | **Intégré à `a4-arena` le 2026-12-20** (merge `6c0b746`) — **PASS** (validation réelle Linux/Tty) ; réserves conservées (3e passe Copilot non rejouée) ; rapports `agent-exchange/scan-sudo/` ; **acceptation propriétaire non prononcée** |
| FINDINGS-LIST-ENRICHMENT-01 | `e15a008` (correction), `4cf6a80`, merge `70fcf95` | Colonnes Version, CVE(s), CVSS max dans les tables de findings | **Intégré à `a4-arena` le 2026-12-20** (merge `70fcf95`) — **PASS** (revue finale `agent-exchange/findings-list-enrichment-01/FINDINGS-LIST-ENRICHMENT-01-FINAL-REVIEW.md`) ; réserves non bloquantes (rendu en mémoire, pas terminal réel) ; **acceptation propriétaire non prononcée** |
| TOOL-01 | voir §6.6 | `netlab doctor` et lots L0–L7 | **Livré et intégré à `a4-arena` le 2026-12-22** (merge `a76d9e8`) **sous réserves** ; acceptation de TOOL-01 global non prononcée |
| VERIFY-01 | correction intégrée | Findings `sentinel.*` en PARTIAL « Unsupported module » | **CLOSED — PASS WITH RESERVATIONS** (rapport `agent-exchange/verify-01/VERIFY-01-FINAL-CLOSURE-REPORT.md`) ; réserve acceptée : absence de validation avec un véritable `sentinel.*` |
| T22 | correctif `54f475f`, merge `b46811d` | Credentials V1 — FTP, SNMP, SSH-password, SMB | **CLOSED — PASS** (décision propriétaire APPROVED — INTEGRATE AND CLOSE, 2026-12-26) ; intégré à `a4-arena` par le merge `b46811d` ; suite T22 327 passed (358 avec `test_credential_vault.py`), SSH 58 passed sous `umask 022` et `002` ; rapports `agent-exchange/t22/T22-CREDENTIALS-V1-CLOSURE-FIX-01-REPORT.md`, `agent-exchange/t22/T22-CREDENTIALS-V1-INTEGRATION-CLOSURE-01-REPORT.md` |
| SENTINEL-MONITOR-DISCOVERY-SUDO-DESIGN-01 | étude, aucun code | Conception de l'usage de `sudo` par Sentinel Monitor pour sa découverte réseau | **Étude de conception livrée** (read-only, 2026-12-23) ; aucun code, aucune décision approuvée ; rapport `agent-exchange/sentinel-monitor/SENTINEL-MONITOR-DISCOVERY-SUDO-DESIGN-01-REPORT.md` |
| SENTINEL-MONITOR-SUDO-REAL-VALIDATION-AND-CLOSURE-01 | `2856215`, merge `f7a3dd0` | Validation reelle de `sudo` pour la decouverte ARP de Sentinel Monitor sur `192.168.1.0/24` | **Intégre à `a4-arena`** (merge `f7a3dd0d5c0a9bd4e94fa2eeef0d7fd830749231`) — **PASS WITH RESERVATIONS** ; Tests A, C, D, 5, 6 PASS ; Test B reserve PTY ; 263 tests automatises PASS après integration ; defaut d'interruption corrige (`core/process_control.py`) + test de regression ; rapport `agent-exchange/sentinel-monitor/SENTINEL-MONITOR-SUDO-REAL-VALIDATION-AND-CLOSURE-01-REPORT.md` ; reserves R1, R2, R3 conservees |
| NETLAB-SCAN-VALIDATION-DEFECTS-FIX-01 | correctifs `4e3a741`, source `6dc8cb6`, merge `39b6df4` | Correction des défauts D-01 à D-05 (preuves services, outcomes EMPTY/cancelled, base SQLite vide, exemple `auto_scan`) | **INTEGRATED — PASS WITH RESERVATIONS** (décision propriétaire APPROVED — INTEGRATE AND CLOSE, 2026-12-26) ; intégré à `origin/a4-arena` (base `dad635a0`) par le merge non-fast-forward `39b6df4` ; 18 tests dédiés PASS, suites ciblées post-intégration PASS ; réserves : Ctrl-C réel pendant Nmap, timeout OS réel, expiration naturelle du cache sudo, multi-plateforme, 2 échecs SXAG/C06 préexistants ; rapport `agent-exchange/netlab-scan/NETLAB-SCAN-VALIDATION-DEFECTS-FIX-01-REPORT.md` |
| SENTINELX-REPOSITORY-UPDATE-CHECKER-01 | `19942b2` (implémentation), HEAD `31c4b02` sur `feature/sentinelx-repository-update-checker-01` | Vérification Git non destructive (`ls-remote` sans fetch), `fetch` explicite, `apply` strictement fast-forward avec préconditions, vérification hebdomadaire non destructive (timer `systemd --user`), rattrapage réseau unique | **INTÉGRÉ à `origin/a4-arena`** (`9af2a87`, `140fc76`, `071249b`, `8b149a7`/`c6e9e45` ; `origin/a4-arena` = `c7258f5` vérifié le 2027-01-02) ; **politique définitive du timer dans le candidat final** : principal lundi 09:00 CAT + secours conditionnel lundi 22:00 CAT seulement si aucune complétion valide de la semaine (`weekly_state.json`, verrou `flock` partagé, `Persistent=true`) ; 35 tests checker + 71 tests schedule/recovery/fallback PASS ; rapports `agent-exchange/SENTINELX-REPOSITORY-UPDATE-CHECKER-INTEGRATION-01-REPORT.md`, `agent-exchange/SENTINELX-REPOSITORY-UPDATE-WEEKLY-SCHEDULE-01-REPORT.md`, `agent-exchange/SENTINELX-UPDATE-CHECK-NETWORK-RECOVERY-01-REPORT.md`, `agent-exchange/SENTINELX-UPDATE-RECOVERY-IDEMPOTENCY-AND-CRASH-RECOVERY-01-REPORT.md` ; doc `docs/REPOSITORY-UPDATE-CHECKER.md` ; réserves : revues indépendantes Kiro du timer/rattrapage non réalisées, tags/releases/signatures/checksums non définis (hors périmètre), mise à jour pipx distincte non implémentée |
| SENTINELX-AUTO-SCAN-SCORING-CVE-FIX-01 | `feb888b` (code/tests), `febc002` (rapport), `c292123` (clôture), `3cfde57` (rapport d'intégration) | Reconstruction du score `auto_scan` après `-sV` ; applicabilité CVE inconnue laissée `POSSIBLE` | **INTEGRATED — PASS** (intégration fast-forward dans `origin/a4-arena`, vérifiée ancêtre du candidat) ; rapport `agent-exchange/SENTINELX-AUTO-SCAN-SCORING-CVE-FIX-01-OFFICIAL-INTEGRATION-REPORT.md` ; suites ciblées et non-régression consignées au rapport (817 tests uniques) |
| Packaging / Interactive CLI | `52f6aa6` (packaging, équiv. `734040f`), `2603ad8` (CLI interactive, équiv. `2ea5d76`), `eb91cff` (`terminal_state_guard`), `18abefc`, merge `5ee0c53` | Package installable `sentinelx-netlab`, CLI interactive `netlab`, restauration termios | **INTEGRATED — PASS WITH RESERVATIONS** (code déjà présent dans `a4-arena` avant le merge ; diff `3cfde57..5ee0c53` vide ; statistiques `18 files, +2553/-45` = `9b2f9e9..18abefc` ; audit indépendant `PASS WITH RESERVATIONS`) ; **acceptation propriétaire non consignée** ; réserves A9/A12 (Ubuntu 22.04/Python 3.11) et désinstallation pipx `NOT RUN` ; rapports `agent-exchange/SENTINELX-V1-PACKAGING-INTERACTIVE-CLI-A4-ARENA-INTEGRATION-01-REPORT.md`, `SENTINELX-V1-PACKAGING-INSTALLATION-01-IMPLEMENTATION-REPORT.md`, `SENTINELX-V1-INTERACTIVE-CLI-01-IMPLEMENTATION-REPORT.md`, `SENTINELX-V1-POST-REVIEW-RESERVATIONS-VALIDATION-01-REPORT.md` |
| NETLAB-DISCOVER-ARP-AND-OS-SEPARATION-01 | `f2e10be` (code/tests), merge `9a65168` (avec correctifs Nmap service version) | Découverte ARP privilégiée locale IPv4 et séparation DISCOVER / OS (timeout OS fixe 60 s conservé) | **INTEGRATED** (code et tests, via merge `9a65168` dans `origin/a4-arena`, vérifié ancêtre du candidat) — **validation réelle sudo/ARP sur `192.168.1.0/24` `NOT VERIFIED`** ; acceptation propriétaire non consignée ; rapports `agent-exchange/SENTINELX-NMAP-PRODUCT-VERSION-AND-ARP-INTEGRATION-01-REPORT.md` et `agent-exchange/netlab-scan/NETLAB-DISCOVER-ARP-AND-OS-SEPARATION-01-REPORT.md` (présent sur la branche `netlab/discover-arp-os-separation-01`, absent du candidat) ; doc `docs/IMPLEMENTATION-TRACKING.md` |
| TOOL-01-ENUM4LINUX-NG-USER-PATH-CONFIG-01 | `04f87b0`, `4a26461`, `3ddeed7`, `87410c7` | Résolveur unique enum4linux-ng path, `netlab tools set-path/show`, guidage `doctor` | **INTEGRATED** dans `origin/a4-arena` (via `9a65168`) ; revue indépendante Kiro cycle 1 sans anomalie bloquante ; rapport de validation SMB réel publié ; **acceptation propriétaire non consignée** ; rapports `agent-exchange/TOOL-01-ENUM4LINUX-NG-USER-PATH-01-REPORT.md`, `TOOL-01-ENUM4LINUX-NG-USER-PATH-INDEPENDENT-REVIEW-01-REPORT.md`, `TOOL-01-REAL-SMB-ENUM-VALIDATION-01-REPORT.md` |
| CI GREEN REMEDIATION | `f4615ff`, `ef75108`, `7179720` (branche `fix/ci-green-remediation-01`, CI run `52936165558` success) ; équivalents `96c07b7`, `69716cf`, `01c93d2` (branche `integrate/ci-green-remediation-01`, CI run `52942818441` success) | Workflow CI (historique complet, venv actif, `pip install ".[dev]"`), tests UID/Typer, alignement C06/T23-B | **INTEGRATED dans le candidat final `final/sentinelx-v1-reconciliation-01`** via `01c93d2` (patch-id équivalents) ; **non intégré à `origin/a4-arena` ni `main`** ; rapport formel `SENTINELX-CI-GREEN-INTEGRATION-01` absent (écart documenté) |
| SENTINELX-V1-FINAL-RECONCILIATION-AND-TEST-01 | Réconciliation documentaire, Lot B/C/D/E/F | Politique timer, réconciliation docs/statuts, rapport final | **PASS WITH RESERVATIONS — PRÉPARATION À L'INTÉGRATION OFFICIELLE** (branche candidate `final/sentinelx-v1-reconciliation-01`) ; rapport `agent-exchange/SENTINELX-V1-FINAL-RECONCILIATION-AND-TEST-01-REPORT.md` ; intégration officielle non effectuée |

### 6.2 Tickets partiellement livrés — validation critère par critère nécessaire

#### T22 — Credentials (périmètre V1 approuvé) — CLOSED — PASS

**Statut :** `[x]` **CLOSED — PASS** (décision propriétaire APPROVED — INTEGRATE AND CLOSE, 2026-12-26) ; correctif `54f475f` intégré à `a4-arena` par le merge non-fast-forward `b46811d` ; rapport de clôture `agent-exchange/t22/T22-CREDENTIALS-V1-INTEGRATION-CLOSURE-01-REPORT.md`.

**Périmètre V1 approuvé :** FTP, SNMP, SSH (mot de passe uniquement), SMB.

| Protocole | Commit | Implémentation | Tests |
|---|---|---|---|
| FTP | pré-existant | `_check_ftp_defaults` via `ftplib` | `test_default_creds.py` |
| SNMP | pré-existant | `_check_snmp_defaults` via SNMPv1 GET raw | `test_default_creds.py` |
| SSH (password only) | `fafd5ff` | `_ssh_session` via `paramiko` | `test_ssh_creds.py` (893 lignes) |
| SMB | `6ad9a86` | session auth via `smbprotocol` | `test_smb_creds.py` (624 lignes) |
| Correctif clôture T22 | `54f475f` (merge `b46811d`) | SNMP une seule tentative par communauté/endpoint ; fixtures SSH indépendantes de l'umask | suite T22 327 passed (358 avec `test_credential_vault.py`) ; SSH 58 passed sous `umask 022` et `002` |

**Hors périmètre V1 (volontairement non implémentés) :** Telnet, HTTP/HTTPS, RDP, clés SSH.

**Résolu (2026-12-26, T22-CREDENTIALS-V1-INTEGRATION-CLOSURE-01) :** le correctif SNMP garantit exactement une requête par communauté/endpoint en cas de `SNMP_NO_RESPONSE` (`SNMP_NO_RESPONSE` retiré de `RETRIABLE_TIMEOUTS`, `TIMEOUT_BEFORE_PASSWORD` FTP conservé) ; les fixtures SSH sont indépendantes de l'umask (58 tests passent sous `umask 022` et `002`) ; les tests négatifs de sécurité SSH restent présents et passent ; aucun changement de comportement hors périmètre.

**Note T22 (réconciliation du 2026-12-26) :** la politique de la phrase de passe du coffre a été assouplie à **4–1024 caractères** (aucune exigence de diversité), sans changement du KDF, du salt, d'AES-GCM, de la clé enveloppée ni du format v1 ; aucune réouverture de DEC-05. Voir `docs/T22-CREDENTIALS.md` et le bloc T22 de `docs/IMPLEMENTATION-TRACKING.md`.

### 6.3 Tickets non implémentés

*À la date de la réconciliation finale (2027-01-02), il ne subsiste aucun ticket V1 **non implémenté** parmi ceux suivis ici.* T20, SCAN-01, SENTINEL-NOTIF-01, SENTINEL-NETID-01, Packaging/Interactive CLI, AUTO-SCAN-SCORING-CVE-FIX-01, ARP/OS separation et TOOL-01 enum4linux user path ont été livrés et intégrés à `a4-arena` (statuts complets en §6.1). Les tickets restants ouverts sont des **décisions et réserves à trancher** (DEC-04, DEC-08, DEC-14, DEC-16, DEC-17, T24 `Exposure.UNKNOWN`, réserves C26/C28 de SCAN-01 et TOOL-01, CVE-SAFETY-01 Phase 2B réserves acceptées) et des **validations/acceptations propriétaires non prononcées** (T24, CLI-01, REP-01, SCAN-SUDO-01, FINDINGS-LIST-ENRICHMENT-01, TOOL-01 global, Packaging/Interactive CLI, ARP/OS separation, TOOL-01 enum4linux user path) — voir §5bis, §14 et `docs/IMPLEMENTATION-TRACKING.md`.

### 6.4 Confidence CLI — acceptée par le propriétaire (2026-12-17)

| Tâche | Fichiers | État |
|---|---|---|
| CONFIDENCE-CLI | `cli.py`, `tests/test_cli.py` | Implémenté et accepté par le propriétaire le 2026-12-17 ; intégré dans `a4-arena` (commit initial `85870ac`, contre-revue `PASS` et corrections `7fe08ed`). Preuves : `agent-exchange/confidence-cli/CONFIDENCE-CLI-FINAL-REVIEW.md`, `agent-exchange/confidence-cli/CONFIDENCE-CLI-INTEGRATION-REPORT.md` |

### 6.4bis Commits de `origin/a4-arena` non consignés (audit 2026-11-12)

| Commit | Date (git) | Sujet (git) | État consigné |
|---|---|---|---|
| `85870ac` | 2026-11-10 | feat(cli): add confidence column to findings tables | Consigné en 6.4 (CONFIDENCE-CLI) |
| `7ff3d89` | 2026-11-10 | docs: add master reference, implementation tracking and agent skill | Ajoute le document maître (version antérieure) |
| `13e7849` | 2026-11-10 | fix Commit 3657498 (`requirements.txt`, 1 ligne) | Non consigné |
| `63e1a7b` | 2026-11-10 | feat(sentinel): interrupt nmap on stop request (point 1) | Non consigné |
| `b1ab727` | 2026-11-11 | fix(sentinel): detect gateway on connected routes (point 2) | Non consigné |
| `e4f3f9e` | 2026-11-11 | feat(sentinel): colour event types and label closed ports (ticket 3) | Non consigné |
| `9034f01` | 2026-11-11 | feat(sentinel): number hosts in monitor table (ticket 4) | Non consigné (historique — le HEAD de référence de la réconciliation du 2026-12-26 était `982a7fd` ; l'état courant vérifié au 2027-01-02 est au §2) |

Dates git (2026-11-10 et 2026-11-11) antérieures à la date de référence de la mission (2026-11-12). Date de rédaction de cette proposition : 2026-11-12. (Note de réconciliation : cette section 6.4bis est conservée comme audit historique ; le HEAD de référence du 2026-12-26 était `982a7fd`, dont les commits y compris `9034f01` sont ancêtres ; l'état Git vérifié au 2027-01-02 figure au §2.)

### 6.5 Proposition d'ordre de la feuille de route

```
Confidence CLI (intégré et accepté : `85870ac`, `7fe08ed`) → T20
```

Ordre approuvé (plan v2.2, `docs-proposees/PLAN-tickets-global.md` §5, DEC-02) : Étape 0 (documentation préalable, §5.0) → SMB-01 → A1 (ticket parent unique) → CRED-01 → D5 (après A1) → D1 (après D5) ; autres tickets selon dépendances et priorité ; D6 indépendant.

🔒 Ordre validé. **Chaque ticket reste soumis à une autorisation d'implémentation explicite du propriétaire** (consignée dans `docs/IMPLEMENTATION-TRACKING.md`) ; la présence d'un ticket dans cet ordre ne vaut pas autorisation. Aucune réorganisation de l'ordre sans autorisation explicite.

**État au 2026-12-26 (réconciliation) :** T24 (validé techniquement, intégré, acceptation propriétaire non prononcée) et T25 (validé et accepté par le propriétaire le 2026-12-06, intégré) sont désormais traités en §6.1 ; SCAN-01 (ajouté le 2026-11-26) a été livré après A2-02 sous forme de trois lots sur la branche `scan-01/lot3` et **accepté par le propriétaire avec réserves le 2026-12-17** (intégration `8ae0a85`). Les réserves (C26/C28, gate UDP, divergence Monitor R2, dépendance KB R-3/B09, `fcntl` POSIX) restent ouvertes et documentées dans `docs/IMPLEMENTATION-TRACKING.md` ; elles ne sont ni corrigées ni closes par cette acceptation.

---


### 6.6 TOOL-01 — État des lots

| Lot | Commit | Contenu | Statut |
|---|---|---|---|
| L0 | `43fea29` | chemins/root policy | implémenté |
| L1 | `095f023` | plateforme/`RawNmapResult` | implémenté |
| L2 | `f0baff3` | doctor par fonction, D-06 | implémenté |
| L3 lot 1 | `db3c25a` | types `scan_context`, 125 tests | implémenté — ratifié 2026-12-04 |
| L3 lot 2 | `98f6992` | certification TCP | implémenté — accepté 2026-12-05 (contre-revue Antigravity : PASS) |
| L3 lot 3 | `22f6b7a` | comparabilité | implémenté — accepté 2026-12-06 (contre-revue Copilot : PASS WITH RESERVATIONS) |
| L3 lots 4-5 | `528c95f` | adaptateurs, coordinateur, garde D-07 additive | livré sur `tool-01/completion` |
| L4 | `449a635` | persistance append-only | livré sur `tool-01/completion` |
| L5 | `a3bf636` + `162173c` | evidence baseline, fusion `--relearn` D-11/T16 | livré sur `tool-01/completion` |
| L6 | `23a772f` | projection technique HTML | livré sur `tool-01/completion` |
| L7 | `9670041` | documentation D1 / capacités Nmap | livré sur `tool-01/completion` |

**Intégration finale (2026-12-22) :** TOOL-01 complet (lots L0–L7 + portabilité enum4linux-ng `79ef193`) et la correction R-1 (`58db5e4`) ont été **intégrés à `a4-arena`** par le merge `a76d9e8` (parents `ea1d2ae` et `29adbb7`) — rapport `agent-exchange/integration/TOOL-01-FINAL-INTEGRATION-REPORT.md`. Les ratifications A, B et C (écarts des lots 4-5, colonne additive `observation_json`, renommage de tests legacy) ont été acceptées par le propriétaire le 2026-12-22.

**Correction ciblée TOOL-01 — chemin utilisateur enum4linux-ng (2026-12-28, statut réconcilié 2027-01-02) :** mission `TOOL-01-ENUM4LINUX-NG-USER-PATH-CONFIG-01` sur la branche dédiée `feature/tool-01-enum4linux-user-path-01` (base `origin/a4-arena` = `48e78c3`). Ajoute `netlab tools set-path enum4linux-ng <chemin>` et `netlab tools show`, stockés dans `~/.netlab/lab_config.yaml` (`tools.enum4linux-ng.path`), et étend le résolveur unique TOOL-01 (`core/dependencies.py`) partagé par `doctor` et `smb_enum`. Commits `04f87b0`, `4a26461`, `3ddeed7`, `87410c7` : **INTEGRATED** dans `origin/a4-arena` via le merge `9a65168` (vérifié ancêtre du candidat, 2027-01-02) ; revue indépendante Kiro cycle 1 terminée sans anomalie bloquante (`agent-exchange/TOOL-01-ENUM4LINUX-NG-USER-PATH-INDEPENDENT-REVIEW-01-REPORT.md`) et rapport de validation SMB réel publié (`agent-exchange/TOOL-01-REAL-SMB-ENUM-VALIDATION-01-REPORT.md`) ; **acceptation propriétaire non consignée**. Rapport `agent-exchange/TOOL-01-ENUM4LINUX-NG-USER-PATH-01-REPORT.md`. Aucune décision propriétaire nouvelle n'est créée par cette note.

**Réserves maintenues (non levées par l'intégration) :**
- Réserve DTD du lot 2 : **NON PROUVÉ** (maintenue).
- **C26/C28 : `OWNER_DECISION_REQUIRED`** — décisions non prononcées. Évaluation 2027-01-02 : aucune preuve de décision propriétaire dans le dépôt, les refs ou les rapports accessibles ; le code expose `OWNER_DECISION_REQUIRED` / `C26_NO_PERSISTED_PREVIOUS` / `C28_TARGETED_VERIFIED_RULE` sans décision inventée ; C26/C28 restent ouvertes (SCAN-01 et TOOL-01).
- D1 et Windows : non validés en laboratoire (`[LAB]`/`[DEFERRED]`).
- Écart B : pas de migration défensive pour `observation_json`.
- Revue indépendante externe non réalisée (Copilot reviewRequests vides ; GLM/DeepSeek indisponibles) ; validation SMB réelle autorisée documentée pour le correctif enum4linux-ng (`192.168.57.3`, rapport dédié), aucun autre scan réseau réel généralisé.

Décisions propriétaire en attente : C26-C28 et limitation VERIFY (mandat L3). Acceptation de TOOL-01 global : **non prononcée** ; acceptation du correctif enum4linux user path : **non consignée**. D7 retiré (lot ratifié).

## 7. T20 — Spécification détaillée (approuvée)

### 7.1 Objectif

Refonte du rapport HTML comme vraie interface de restitution, groupée par machine, pas simple liste plate.

### 7.2 Fichiers concernés

| Fichier | Modification |
|---|---|
| `reports/templates/report.html` | Structure réorganisée, CSS palette rouge/noir/blanc, JS Top 5 + Voir plus, dark/light |
| `reports/generator.py` | Calcul nouveaux indicateurs, `findings_by_host` passé au template |

### 7.3 Structure HTML cible

```
SYNTHÈSE (Section 01)
  Worst Current Threat (existant, gauge SVG)
  Bloc indicateurs :
    Highest Severity | Targets with open findings | Assessment Completeness
    Discovery State  | Priority Target            | Main Open Problems
  Summary cards (existant)

SESSION (Section 02) — inchangé
NETWORK OVERVIEW (Section 03) — inchangé

PAR MACHINE (Section 04)
  Pour chaque IP :
    Security Findings (Top 5 + Voir plus)
    Inventory Observations
    Recommendations (Top 5 + Voir plus)

SCORING FORMULA (bas de page, inchangé)
```

### 7.4 Indicateurs à calculer dans `generator.py`

```
highest_severity
targets_with_open_findings
assessment_completeness
discovery_state
priority_target
main_open_problems
findings_by_host   # Dict[ip → List[Finding]] trié sévérité décroissante
```

Contrat existant préservé : `worst_current_threat`, `summary`, `formula`, `logo_filename`, `host_map` inchangés.

### 7.5 CSS et branding

- `--accent` : `#e02020` (rouge SentinelX, couleur d'identité)
- Badges severity : Critical garde `#ff3b3b`, séparé de l'accent branding
- `SENTINEL` taille normale, `X` : `font-size: 1.2em`, couleur rouge
- Logo existant conservé

### 7.6 Critères d'acceptation T20

| # | Critère |
|---|---|
| 1 | Findings groupés par machine (séparation visuelle nette) |
| 2 | 7 indicateurs synthèse visibles sans scrolling excessif |
| 3 | `Main Open Problems` présent dans la synthèse |
| 4 | Top 5 Findings + "Voir plus" par machine |
| 5 | Top 5 Recommendations + "Voir plus" par machine |
| 6 | Ligne Finding cliquable → détails inline |
| 7 | `SENTINEL X` avec X plus grand et rouge |
| 8 | Palette rouge/noir/blanc, rouge = couleur d'identité |
| 9 | Dark/light : basculer, contraste vérifié dans Firefox |
| 10 | Rouge = identité branding, badges severity indépendants |
| 11 | JSON report inchangé (mêmes clés) |
| 12 | `worst_current_threat`, `scoring_formula`, `logo` toujours présents |
| 13 | T10 (Worst Current Threat) préservé |

### 7.7 Exclusions T20

- ❌ Modification du contrat de données JSON
- ❌ PDF (hors scope V1)
- ❌ Nouvelle page ou navigation externe

### 7.8 Vérification T20

```bash
venv/bin/python cli.py report generate --session <id> --format html
grep -c "priority_target|main_open_problems|Inventory Observations" rapport.html
venv/bin/python cli.py report generate --session <id> --format json  # inchangé
venv/bin/python -m pytest tests/test_reports.py
# Visuel Firefox : dark/light, rouge, X, sections par machine, Top 5 + Voir plus
```

---

## 8. T21 — Implémenté (commit `5e2be6b`)

Statut : **implémenté**. Déviation du critère 7 acceptée par le propriétaire (2026-11-08) — voir §5.

`findings list` groupé par machine dans le terminal, avec blocs Security Findings / Inventory Observations séparés. `device_fingerprint` dans Inventory Observations uniquement, jamais dans Security Findings, jamais présenté comme problème.

Colonnes Security Findings : `ID | Severity | Confidence | Module | Port | Service | Status | Score`.
Colonnes Inventory Observations : `ID | Observation | Detail | Confidence` (sans sévérité, score, statut).

---

## 9. T23-B — Implémenté (commit `3657498`)

Statut : **implémenté et clôturé** (commit Arena `3657498`, revue Kiro, 2026-11-10).

Spécification complète, critères d'acceptation et décisions de révision 12 (B1/B2/B3) : voir `ARENA.md` révision 13 (disponible dans les téléchargements du propriétaire), §9.

**Résumé :** extension de Sentinel avec 5 nouveaux types sans Finding (4 observations + 1 interne), correction des types `new_host` et `new_port`. Horodatage strictement croissant par réseau (B1). Notifications sans Finding avec identité `event_id` (B2). `scan_degraded` à portée réseau (B3).

**Réserves acceptées :**
- ~~`host_ports_initialized` utilise `state="whitelisted"` pour contourner le quota~~ — **superseded** : le contournement par `state="whitelisted"` a été remplacé par l'implémentation approuvée `state="silent"` (ticket T23-B-SILENT-EVENT-STATE-01, commit `08ee34a`, intégré par le merge `d9509ab` le 2026-12-24 — rapport `agent-exchange/t23-b-silent-event-state/T23-B-SILENT-EVENT-STATE-REPORT.md`) ; les événements whitelist légitimes conservent `state="whitelisted"`.
- `_classify_host` ne vérifie pas le champ `dev` explicitement (amélioration secondaire différée, non bloquante)

---

## 10. Périmètre V1 — ce que V1 N'EST PAS

- ❌ Imports AI (`openai`, `groq`, `anthropic`) — V2
- ❌ REST API — V2
- ❌ Auto-fix / fermeture de port — V2
- ❌ GUI — V3
- ❌ Comptes utilisateurs — V3
- ❌ Agents distribués — V4
- ❌ SIEM, EDR, machine learning, cloud
- ❌ PDF export — V2 (utiliser HTML + impression navigateur)
- ❌ Global Risk Score composite réseau — hors V1 (steering §H)

---

## 11. Procédure de validation standard

```bash
TESTHOME=$(mktemp -d /tmp/sentinelx-test-XXXXXX)
cd $SENTINELX_REPO
HOME=$TESTHOME SENTINEL_TEST_EXECUTABLE=$SENTINELX_REPO/venv/bin/sentinel \
  bash -c "umask 022 && venv/bin/python -m pytest --tb=short -q"
git diff --check
git rev-parse HEAD
git status --porcelain=v1 | grep -v "^??"
```

---

## 12. Autorité et provenance

**Autorité finale sur le produit et la feuille de route : le propriétaire.**

Les agents peuvent examiner le dépôt, implémenter une tâche autorisée, vérifier les tests, actualiser les preuves. Ils ne peuvent pas décider seuls de modifier le périmètre V1, changer l'architecture, modifier une décision approuvée, changer l'ordre de la feuille de route, ou ajouter / supprimer / annuler une tâche.

**Provenance des vérifications :** `git rev-parse HEAD`, `git log`, `git show --stat`, `grep -n` sur les sources, `pytest` (HOME isolé, umask 022). Ces vérifications ne constituent pas une validation indépendante. Présence d'un commit ≠ ticket terminé — il faut comparer au critères d'acceptation. C'est particulièrement important pour T22 (périmètre V1 approuvé, validation critique par critère nécessaire), et pour les tickets intégrés dont l'acceptation propriétaire reste non prononcée (T24, CLI-01, REP-01, SCAN-SUDO-01, FINDINGS-LIST-ENRICHMENT-01, TOOL-01 global).

**Suivi opérationnel des tâches :** voir `docs/IMPLEMENTATION-TRACKING.md`.

## 13. Validation opérationnelle indépendante V1 — SENTINELX-V1-OPERATIONAL-VALIDATION-01

**Mission :** validation opérationnelle indépendante des comportements opérationnels de SentinelX NetLab V1 qui ne peuvent pas être suffisamment établis par les seuls tests unitaires (Lot A : timer hebdomadaire et Repository Update Checker ; Lot B : B22/B35 sous UID 0 ; Lot C : protocoles V1 en laboratoire).

**Verdict propriétaire :** `CLOSED — PASS WITH RESERVATIONS`.

**Références :**
- Dépôt testé : `a4-arena @ 3cfde57` (branches features examinées : Packaging/Interactive CLI `18abefc0a`, Repository Update Checker `31c4b02c`, rattrapage réseau `28db129f`, intégration hebdomadaire `140fc76`).
- Rapport : `agent-exchange/SENTINELX-V1-OPERATIONAL-VALIDATION-01-REPORT.md`.

**Résultat par lot :**
- Lot A — Timer et rattrapage : timer réel inspecté et actif (`enabled`/`active`, `OnCalendar=Mon 09:00:00`, `Persistent=true`, commande `update check --scheduled` en lecture seule) ; `update check` exécuté pour de bon (`UP TO DATE`, RC=0) ; états JSON vérifiés ; comportement de rattrapage vérifié par inspection du code. Horaire installé lundi 09:00 CAT (écart vs 22:00 CAT attendu documenté, réserve R-1). Scénarios de panne réelle et simulation isolée non exécutés (réserve R-2).
- Lot B — B22/B35 sous UID 0 : `PASS — REAL`. Preuves réelles (exécution par le propriétaire via `sudo` natif). B22 : aucun `~/.netlab/cli_history` créé sous root. B35 : bannière `Storage Mode : VOLATILE`, `Storage Access : RESTRICTED`, `Data Directory : N/A — root`.
- Lot C — Laboratoire protocoles V1 : `NOT RUN — lab endpoint unavailable` pour FTP, SNMPv1, SSH password et SMB 2/3 (aucun endpoint de laboratoire, réserve R-4).

**Réserves (R-1 à R-5) :** R-1 timer à 09:00 CAT (ouverte, aucune autorisation de modification à 22:00) ; R-2 panne réseau réelle non exécutée ; R-3 résolution du HOME sous `sudo` documentée ; R-4 endpoints de laboratoire indisponibles ; R-5 unités retry non installées (aucun rattrapage en attente).

**Précision :** les tests ont été exécutés sur les références indiquées dans le rapport (notamment `a4-arena @ 3cfde57`) ; ils ne sont pas présentés rétrospectivement comme réalisés sur `5ee0c53`.

**Note :** cette mission ne clôture pas officiellement SentinelX NetLab V1 et n'autorise aucune intégration dans `main`.

**Actualisation des réserves au 2027-01-02 (mission finale, sans clore indûment) :**
- **R-1 (timer 09:00 / 22:00)** — politique résolue dans le code et la documentation du candidat final : principal lundi 09:00 CAT + secours conditionnel 22:00 CAT, état hebdomadaire persistant, verrou partagé ; le timer réellement installé sur le poste reste l'ancienne unité `OnCalendar=Mon *-*-* 09:00:00` (non remplacée tant que le candidat n'est pas intégré/réinstallé, afin d'éviter un second déclenchement inconditionnel avec l'ancien binaire) ; après intégration : `sentinelx-netlab update schedule disable` puis `enable`. Réserve opérationnelle de déploiement maintenue visible.
- **R-2 (pannes réseau / redémarrage / rattrapage)** — tests contrôlés en HOME isolé exécutés (succès 09:00 → 22:00 ignoré sans appel réseau, absence 09:00, échec réseau 09:00 → succès 22:00, échec du secours, redémarrage, concurrence via verrou, persistance hebdomadaire) ; panne réseau réelle non provoquée : `NOT RUN` en conditions réelles.
- **R-3 (HOME sous sudo)** — comportement documenté conservé, aucune anomalie nouvelle constatée (`PASS — REAL` B22/B35 conservé).
- **R-4 (endpoints laboratoire FTP/SNMP/SSH/SMB)** — `NOT RUN`, aucun endpoint labo disponible.
- **R-5 (unités retry)** — vérifié le 2027-01-02 : aucune unité `sentinelx-update-check-retry.*` installée (`systemctl --user is-enabled/is-active` → `not-found`/`inactive`) ; `~/.netlab/update_check/retry_state.json` = `CHECKED_SUCCESS` (aucun rattrapage en attente) ; réserve maintenue sur l'installation réelle des unités retry.

## 14. Gouvernance de la réconciliation finale V1 (2027-01-02)

### 14.1 Décisions déléguées appliquées

| Décision | Politique retenue | Preuve / statut |
|---|---|---|
| Timer Update Checker | Exécution principale lundi 09:00 CAT ; secours conditionnel lundi 22:00 CAT uniquement si aucune complétion valide de la semaine locale | Implémenté et testé dans le candidat (`core/update_schedule.py`, `core/update_recovery.py`, `cli.py`, 71 tests ciblés) — `IMPLEMENTED` / `VALIDATED` sur branche candidate |
| Modifications locales du workspace principal | Intégrer seulement les changements importants et absents de V1 | 7 fichiers examinés ; NETID-PROVISIONAL-BASELINE-01 reporté en VNext (travail incomplet, branche non publiée, aucun commit d'implémentation) ; originaux préservés (diff SHA-256 `cee8334d…`) |
| CVE CONDITIONAL Phase 2B | Traiter selon applicabilité, preuves et risque réel ; ne jamais déclarer résolue sans preuve | 7 entrées KB CONDITIONAL documentées (6 actives + ProFTPD inactive) ; aucune nouvelle CVE résolue ; aucune acceptation de risque au nom du propriétaire ; mention « 5 CONDITIONAL » non identifiable (écart documenté) |
| CI | Remédiation GREEN intégrée au candidat et validée | `01c93d2` (run `52942818441` `success`) ; équivalence patch-id avec `f4615ff`/`ef75108`/`7179720` ; rapport formel `SENTINELX-CI-GREEN-INTEGRATION-01` absent (écart documenté) |
| Intégration officielle | Après test général et autorisation propriétaire | Non effectuée dans cette mission ; `origin/a4-arena`, `a4-arena` locale et `main` inchangées |
| Clôture V1 | Après intégration et validation post-intégration | Non effectuée ; statut `V1` non clos officiellement |

### 14.2 Décisions réservées exclusivement au propriétaire

- Acceptation d'un risque CVE résiduel confirmé (y compris l'applicabilité non observable des 7 entrées CONDITIONAL et la réserve ProFTPD) ;
- Autorisation d'intégration officielle du candidat final (merge vers `a4-arena` / `main`, publication de version/tag) ;
- Acceptation finale du produit et de ses éventuelles réserves (dont réserves R-1 à R-5, C26/C28, DTD lot 2, GPL v3 / merge `main` le cas échéant) ;
- Identification éventuelle d'un périmètre nominatif des « 5 CVE CONDITIONAL » si une décision antérieure non consignée existait.
