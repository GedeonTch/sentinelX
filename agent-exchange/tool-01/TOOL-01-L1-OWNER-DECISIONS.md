# SENTINELX — TOOL-01 — Préparation des arbitrages A.1 à A.7 avant L1

**Destinataires :** propriétaire SentinelX et ChatGPT
**Nature :** note documentaire et analytique — **aucune implémentation, aucune décision produit prise à la place du propriétaire**.
**Date :** 2026-11-28
**Branche / HEAD de référence :** `a4-arena` / `163a73ceb9d20bc295b1f7f4a27169c0081ea7a3`
**Contexte :** livraison L0 acceptée par le propriétaire ; L1 non commencé.

## Sources examinées et empreintes SHA-256

| Document | SHA-256 |
|---|---|
| `TOOL-01-ARCHITECTURE-PROPOSAL-V2.1.md` | `27105adbdfb782935a8d59cce91882f1b426620cbe5cb29ece1dfb02d29bda5a` |
| `TOOL-01-V2-TO-V2.1-CHANGELOG.md` | `e74b89ea7f788f1d76d17d34d2a8cf44637a3e10b21032c81f698a0ba3d838bd` |
| `TOOL-01-V2.1-REVIEW-RESPONSE-MATRIX.md` | `18a4ac4e3833930160f57b550a084f6aa250110b8c75426f0d7bc9f0050bb7d6` |
| `TOOL-01-ANTIGRAVITY-REVIEW-V2.md` | `ac2ae6da62c2da891db464f7f1b1d6278e5f3525acc4270350bf7708884db2e7` |
| `TOOL-01-V2.1-OWNER-SUMMARY.md` | `013e2f3725634caed7f0907b0e45fb4d40f7d321419b6855a225ab734b137768` |
| `TOOL-01-L0-IMPLEMENTATION-STATE.md` | `bc98472ab7a880c0cfad8fb056e441e02ae7e03680b2bdf008e36b2024145b9c` |
| `TOOL-01-L0-HANDOFF-DELIVERY.md` | `6bf95be439cad8a7444fc14f9a2249f83da6cb79ea48ee476877b0a5a880defa` |

**Documents canoniques :** `docs/MASTER-REFERENCE.md` §5 (décisions approuvées, DEC-05) ; `docs/IMPLEMENTATION-TRACKING.md` (statuts TOOL-01, SCAN-01, SENTINEL-NETID-01).

> **Note sur « les 12 décisions propriétaire approuvées ».** Les sources ne contiennent pas de liste intitulée exactement « 12 décisions ». Pour éviter toute réouverture, la présente note traite comme **acquises** toutes les décisions propriétaire vérifiables : O-01 à O-14 (V2.1 §1), DEC-03, DEC-05, ainsi que les règles L0 acceptées. Les points couverts sont listés en §4 et ne sont pas reformulés comme des questions.

---

## 1. Synthèse exécutive

Sur les sept points A.1 à A.7 de la V2.1 :

- **2 points sont déjà couverts par des décisions propriétaires et par L0 :** A.2 (refus par défaut des opérations persistantes sous root) et A.4 (doctor strictement read-only). Ils ne doivent pas être rouverts ; seul le complément optionnel de A.4 (`--write-probe`) reste ouvert et différable.
- **A.7 est partiellement couvert :** L0 a rendu les chemins de stockage multi-plateformes, mais le **périmètre fonctionnel** de Sentinel Monitor sous Windows n'est pas décidé.
- **4 points restent ouverts :** A.1 (persistance des contextes), A.3 (portée des privilèges Nmap/D1), A.5 (absence d'`enum4linux-ng`), A.6 (règle VERIFY CONNECT→SYN).
- **Aucun conflit bloquant** n'a été identifié avec les décisions acquises. Trois précisions doivent être signalées : l'option « autorisation explicite » de A.2 n'est pas acquise ; `--write-probe` de A.4 n'est pas acquis ; la modification du test `test_environment_not_ready_when_enum4linux_missing` (A.5) requiert une autorisation explicite.

**Lecture recommandée :** les cinq décisions restantes (A.1, A.3, A.5, A.6, A.7) peuvent être prises dans l'ordre **A.3 → A.7 → A.5 → A.6 → A.1**, ce qui permet d'ouvrir L1 puis L2 sans attendre les décisions de persistance et de VERIFY.

---

## 2. Tableau récapitulatif A.1 à A.7

| # | Intitulé (V2.1 §15A) | Alternatives réellement proposées | Statut | Bloque | Recommandation d'Arena |
|---|---|---|---|---|---|
| **A.1** | Persistance des contextes | Tables append-only séparées / colonne `context_json` avec autorisation T20 | **Ouvert** | L4, L5 | Tables append-only séparées |
| **A.2** | Politique des opérations persistantes sous root | Refus par défaut / avertissement / autorisation explicite | **Couvert (L0)** | — | Confirmer le refus par défaut déjà implémenté |
| **A.3** | Portée des privilèges Nmap en V1 | Détection seule / D1 file capabilities après essais ; D2 exclu V1 | **Ouvert** | L1, L2, L7 | Détection seule ; D1 actif = décision ultérieure |
| **A.4** | Doctor sans mkdir/probe | Lecture strictement seule / `--write-probe` explicite | **Couvert pour le défaut (L0) ; option ouverte** | L2 (comportement par défaut déjà fixé) | Read-only strict ; `--write-probe` différé |
| **A.5** | `enum4linux-ng` absent | Blocage SMB uniquement / blocage global historique | **Ouvert** | L2 (et tests) | Blocage SMB uniquement |
| **A.6** | Règle VERIFY CONNECT→SYN | Autoriser le passage à VERIFIED sous conditions / rester non concluant/PARTIAL | **Ouvert** | L3 (partie VERIFY) | VERIFIED ciblé et borné ; sinon PARTIAL |
| **A.7** | Portabilité Sentinel Monitor Windows | Contrat par fonction DISPONIBLE/LIMITÉ/INDISPONIBLE | **Partiellement couvert (chemins L0) ; périmètre ouvert** | L1, L2 (promesse Windows) | Contrat restrictif ; Monitor passif = LIMITED/indisponible |

---

## 3. Analyse détaillée de chaque point

### A.1 — Persistance des contextes

**Formulation V2.1 (§15A.1) :** « Persistance contextes : tables append-only séparées (recommandées pour conserver le contrat `scan_outcomes`) ou option colonne avec autorisation explicite de modifier tests/API T20. »

**Problème.** Il faut conserver, par exécution, le contexte (protocole, technique effective, scope compact, complétude, provenance, `session_id`/`network_id`, `cycle_id`) sans casser le contrat public de `scan_outcomes` : quatre colonnes exactes et `get_scan_outcomes()` à quatre clés (§8.1, §11.1 ; contrat vérifié dans `tests/test_scan_outcomes.py:60-100`, matrice C9). La V2.1 propose deux voies seulement.

**Alternatives réellement prévues.**
1. **Tables append-only séparées** : `scan_contexts` dans la base de session ; `sentinel_scan_contexts` et `sentinel_observations` dans la base Sentinel (§8.1-8.2, §11.1-11.2). `scan_outcomes` et son API restent inchangés ; écriture `INSERT OR IGNORE` par `context_id`, sans UPSERT destructif ; aucune contrainte `UNIQUE` ajoutée à `baseline` ; contexte hôte conservé même avec `ports=[]` (§8.4).
2. **Colonne `context_json`** (sur `scan_outcomes`, voire `baseline`) : nécessite l'autorisation explicite de modifier `tests/test_scan_outcomes.py` et l'API T20 ; la projection historique à quatre colonnes devrait être maintenue par défaut (§8.1, §11.4). Cette option n'est **pas** proposée par défaut.

*Note :* l'option « mémoire seule » figure dans le contre-audit V2 (§5.1, option C) mais **n'est pas reprise par la V2.1** ; elle ne doit pas être présentée comme une alternative de la proposition actuelle.

**Conséquences.**
- *Architecture :* tables séparées = modèle additif et idempotent, une ligne de contexte par invocation, observations clairsemées par port ; nécessite helpers et jointures (L4). L'option colonne mélange provenance et résultat agrégé dans une table à clé `(target_ip, module)`.
- *Sécurité / intégrité :* les tables séparées préservent les historiques et évitent les `DELETE+INSERT` destructifs ; l'option colonne exige un `COALESCE` prudent et une migration additive.
- *Tests :* les tables séparées laissent `tests/test_scan_outcomes.py` inchangé (T12, §13) ; l'option colonne casse `test_schema_matches_the_imposed_definition` et exige une mise à jour coordonnée (matrice C9).
- *Maintenance :* surface de schéma supplémentaire et question de rétention (§8.5, §15B.10), mais cycle de vie clair et contrat public stable.

**Recommandation d'Arena.** Retenir les **tables append-only séparées**, sans backfill, sans purge automatique, avec `scan_outcomes` strictement inchangé. C'est la seule option qui préserve le contrat T20 et la provenance `ports=[]`.

**Dépendances.** L3 (types de contexte), L4 (persistance), L5 (fusion baseline), L6 (projection rapports) ; décision B.10 (rétention) différable ; A.2 déjà couvert (écritures DB sous root déjà refusées en L0).

**Statut.** **Ouvert** — aucune décision propriétaire ne tranche la persistance ; L0 n'a pas implémenté ces tables. Références : V2.1 §8.1-8.5, §11.1-11.5, §13 T12-T15 ; matrice B-04, C4, C9 ; Antigravity §5.1.

---

### A.2 — Politique des opérations persistantes sous root

**Formulation V2.1 (§15A.2) :** « Politique des opérations persistantes sous root : refus par défaut, avertissement, ou autorisation explicite. DEC-05 credentials restent refusés dans tous les cas. »

**Problème.** Une exécution root peut créer des bases, répertoires de contrôle, verrous ou rapports `root-owned`, puis bloquer l'utilisateur normal (split-brain, WAL/SHM inaccessibles). La V2.1 présente trois options (§9.3) et recommande le refus par défaut.

**Alternatives réellement prévues (§9.3).**
1. **Refus par défaut** des opérations persistantes non-creds sous root sans contexte sudo valide (recommandée techniquement).
2. **Avertissement seul** : préserve la souplesse mais laisse créer des fichiers root-owned (risque élevé, non recommandée).
3. **Autorisation explicite** pour opérations non-creds : option future, exige option/UX et définition ownership/chemins ; **aucun `--allow-root` n'est une décision approuvée** (§9.3).

**Conséquences.** Le refus évite toute création root-owned et rend le comportement déterministe ; l'avertissement seul ne protège pas ; l'autorisation explicite ajoute une surface de configuration et ne règle pas l'accès ultérieur de l'utilisateur. Tests : simulations d'euid root et de métadonnées sudo (§12 L0). DEC-05 reste absolu dans tous les cas (§9.3, §15D).

**Recommandation d'Arena.** **Confirmer le refus par défaut déjà implémenté en L0** (`require_persistent_operation`, `require_readable_storage`) ; ne pas ajouter d'autorisation explicite en V1 ; maintenir DEC-05 sans exception.

**Dépendances.** L0 (fait), DEC-05, `core/storage_paths.py`, `core/user_paths.py` (contrat séparé).

**Statut.** **Déjà couvert** — règle propriétaire L0 n° 1 (« opérations persistantes sous root refusées par défaut »), confirmée par la livraison L0 (handoff §Exigences R1, R3 ; état L0 R1-R3). L'option « autorisation explicite » **n'est pas acquise** : la signaler comme non couverte, sans la rouvrir comme question. Références : V2.1 §9.1-9.3, §15D ; `docs/MASTER-REFERENCE.md` §5 DEC-05 ; matrice M-01, C7 ; Antigravity §5.3.

---

### A.3 — Portée des privilèges Nmap en V1 (D1)

**Formulation V2.1 (§15A.3) :** « Portée Nmap privilèges V1 : détection seule (recommandée), ou D1 file capabilities supportées après essais. D2 exclu V1. »

**Problème.** Les techniques SYN, UDP et OS de Nmap nécessitent des privilèges raw. Deux backends sont distingués : **D1** = file capabilities sur le binaire Nmap (`setcap`), **D2** = wrapper `sudo -n` borné. La V2.1 exclut D2 du V1 et propose soit la détection seule, soit le support D1 après essais.

**Alternatives réellement prévues (§3.1, §3.3, §12 L7).**
1. **Détection seule** : `doctor` observe les file capabilities et les limites (`NoNewPrivs`, `CapBnd`, `CapInh`, `CapAmb`, montage `nosuid`), mais SentinelX n'applique ni ne suppose aucun privilège ; résultat non prouvé = `INDÉTERMINÉ`.
2. **Support D1 après essais** : documenter et détecter les file capabilities, avec validation labo réelle ; `setcap` jamais exécuté par SentinelX ; interdiction de `setcap` sur le Python système partagé (§3.2) ; `NMAP_PRIVILEGED=1` seulement si la configuration et les limites le permettent (§10.1).
3. **D2** : **hors V1** ; `exec`/pty/groupe ne permettent pas à un parent non privilégié d'arrêter un enfant root ; un futur ticket distinct devrait prouver un watchdog root borné, l'arrêt et la collecte atomiques (§3.3).

**Conséquences.**
- *Architecture :* la détection seule limite L1/L2 à un diagnostic et à l'exécution non privilégiée ; le support D1 ajoute une documentation d'installation et des critères de détection, sans automatiser `setcap`.
- *Sécurité :* D1 ouvre le scan raw à tout utilisateur local pouvant exécuter Nmap et peut être neutralisé par `NoNewPrivs`/`CapBnd`/`nosuid` ; Scapy ne bénéficie pas des caps Nmap (§3.2).
- *Tests :* mocks de capacités et de limites ; la validation réelle D1 reste `[LAB]` avant toute promesse (V2.1 §12 L7, §13 T19-T21).
- *Maintenance :* D1 est Linux-only et peut être perdu à la mise à jour de Nmap ; D2 exigerait une installation `root:root` hors dépôt et une allowlist exhaustive.

**Recommandation d'Arena.** **Détection seule en V1** ; ne pas annoncer D1 comme supporté sans essais labo ; D2 hors V1. Si le propriétaire souhaite D1 actif, le traiter comme décision distincte conditionnée à `[LAB]`.

**Dépendances.** L1 (plateforme/exécution), L2 (doctor), L7 (documentation D1) ; A.7 (Windows/Npcap) ; SCAN-01 (gate UDP) ; O-05 (couvertures non équivalentes).

**Statut.** **Ouvert** — aucune décision propriétaire n'établit le support D1 ; L0 n'a pas traité les privilèges Nmap. Références : V2.1 §3.1-3.3, §10.3, §12 L7, §15A.3 ; matrice B-02, B-03 ; Antigravity §5.2, §7.1.

---

### A.4 — Politique `doctor` sans mkdir/probe

**Formulation V2.1 (§15A.4) :** « Politique `doctor` sans mkdir/probe : lecture strictement seule (recommandée) et éventuel `--write-probe` explicite. »

**Problème.** Le `doctor` historique créait `~/.netlab` et écrivait un fichier sonde (`.doctor_write_probe`) pour tester l'écriture. Cela produit des effets de bord et fausse la lecture d'un environnement non initialisé.

**Alternatives réellement prévues (§10.5, §12 L2).**
1. **Lecture strictement seule par défaut** : aucun `mkdir`, aucune sonde, aucun open SQLite ; `stat`/inspection des chemins existants ; `os.access()` seulement indicatif ; absence de `.netlab` = « pas encore créé », pas échec.
2. **`--write-probe` explicite** : option séparée, limitée au répertoire utilisateur résolu, à arbitrer.

**Conséquences.** Le mode read-only rend `doctor` non destructif et cohérent avec un diagnostic ; il peut exposer des faux positifs d'ACL/Windows, que `--write-probe` permettrait de lever. Les tests `TestNetlabDir` doivent refléter le mode retenu (V2.1 §12 L2 ; test `test_missing_directory_is_created_when_possible` à adapter).

**Recommandation d'Arena.** **Read-only strict par défaut** (déjà implémenté en L0) ; ne pas ajouter `--write-probe` en V1 ; le cas échéant, le différer à L2.

**Dépendances.** L0 (fait), L2 (doctor), A.5 (statuts par fonction), A.7 (Windows).

**Statut.** **Déjà couvert pour le comportement par défaut** — règle propriétaire L0 n° 9 (« doctor strictement read-only : aucun mkdir ou fichier sonde automatique »), confirmée par L0 (handoff R2 ; état L0 R4). **L'option `--write-probe` reste ouverte et différable** : le mot « automatique » ne vaut pas approbation d'une sonde explicite. Références : V2.1 §10.5, §12 L2 ; matrice B-05, C8 ; Antigravity §5.4.

---

### A.5 — `enum4linux-ng` absent

**Formulation V2.1 (§15A.5) :** « `enum4linux-ng` absent : bloque uniquement SMB ou garde le blocage global historique ; tests existants devront être ajustés après décision. »

**Problème.** Aujourd'hui `enum4linux-ng` figure dans `EXTERNAL_TOOLS` et `environment_ready()` renvoie faux si l'outil manque (`core/dependencies.py:34, 242-294`) : tout l'environnement est déclaré non prêt, y compris pour Nmap/TCP/DNS. Le test `tests/test_dependencies.py:91` (`test_environment_not_ready_when_enum4linux_missing`) entérine ce comportement. La V2.1 recommande un statut par fonctionnalité (§10.4).

**Alternatives réellement prévues.**
1. **Blocage SMB uniquement** : `enum4linux-ng` indisponible = statut SMB `INDISPONIBLE`, sans invalider Nmap/TCP/DNS ; `doctor` reste `exit 0` pour les fonctions disponibles (recommandée V2.1 §10.4, matrice B-05).
2. **Blocage global historique** : statu quo ; `environment_ready()` faux et `doctor` en échec si l'outil manque.

**Conséquences.**
- *Architecture :* le statut par fonctionnalité exige de séparer les vérifications requises des vérifications SMB et d'ajuster `check_status`/`environment_ready`.
- *Sécurité :* sans impact direct.
- *Tests :* le test `test_environment_not_ready_when_enum4linux_missing` doit être **modifié**, ce qui requiert l'accord explicite du propriétaire (V2.1 §15A.5).
- *Maintenance :* rend `doctor` utilisable sur une machine sans `enum4linux-ng` (Windows, poste sans venv dédié) ; les chemins par défaut codés en dur (`/home/anonymous/enum4linux-ng/...`, `core/dependencies.py:49-50`) restent à traiter dans A.7/L2.

**Recommandation d'Arena.** **Blocage SMB uniquement**, avec statut `DISPONIBLE`/`INDISPONIBLE` par fonction et conservation des messages de synthèse actuels ; si le propriétaire refuse la modification du test, conserver le blocage global et le documenter comme limite V1.

**Dépendances.** L2 (doctor), A.4 (read-only), A.7 (Windows), SMB-01/SMB-02 (contexte SMB) ; `tests/test_dependencies.py:91`.

**Statut.** **Ouvert** — L0 n'a pas modifié ce comportement. Références : V2.1 §10.4, §12 L2, §15A.5 ; matrice B-05 ; Antigravity §5.5.

---

### A.6 — Règle VERIFY pour upgrade CONNECT→SYN

**Formulation V2.1 (§15A.6) :** « Règle de VERIFY pour upgrade CONNECT→SYN : quand un contrôle ciblé plus fort peut terminer le Finding en VERIFIED. »

**Problème.** VERIFY porte sur un Finding de session et peut contrôler un sous-ensemble de ports. Un contrôle ciblé SYN (plus fort qu'un scan CONNECT initial) peut observer un `closed` explicite. La question est de savoir si cette observation supérieure peut faire passer le Finding à `VERIFIED`, ou si le résultat doit rester non concluant/`PARTIAL`.

**Alternatives réellement prévues (§4.4, §7.4, §13 T05-T06).**
1. **Autoriser le passage à VERIFIED sous conditions** : même cible et même port, observation SYN complète, état `closed` explicite, contrôle ciblé ; les autres ports et Findings ne sont pas modifiés ; la règle exacte doit être spécifiée dans le contrat VERIFY existant (§4.4 cas 3, §7.4).
2. **Rester non concluant / `PARTIAL`** : le contrôle inférieur (SYN→CONNECT) ne dégrade jamais la provenance supérieure ; par symétrie, le contrôle supérieur peut enrichir mais le statut VERIFIED n'est pas automatique sans règle produit (§4.4 cas 2, §7.4).

**Conséquences.**
- *Produit :* `VERIFIED` a un sens utilisateur fort ; DQ-01 indique que VERIFIED est exclu du score courant (`docs/MASTER-REFERENCE.md:82`), donc la règle doit être cohérente avec le scoring.
- *Architecture :* la décision conditionne la partie VERIFY de L3 (comparabilité par port), sans changer la persistance.
- *Tests :* cas T04-T06 de V2.1 §13 ; tests VERIFY existants (`cli.py:1555-1788`).
- *Maintenance :* éviter toute règle implicite qui marquerait VERIFIED sur une simple absence de réponse.

**Recommandation d'Arena.** Autoriser **un VERIFIED ciblé et borné** : même cible/port, SYN complet, `closed` explicite, aucun autre port modifié ; sinon `PARTIAL`/non concluant. La règle doit être figée avant la partie VERIFY de L3.

**Dépendances.** L3 (VERIFY), A.1 (contexte/comparabilité), SCAN-01 (complétude et retours structurés), D5/D1 Sentinel (libellés de preuve, **tickets distincts** — ne pas confondre avec le VERIFY d'audit).

**Statut.** **Ouvert** — V2.1 §4.4 indique explicitement qu'un arbitrage propriétaire est requis avant que `CURRENT_UPGRADE` modifie le statut VERIFY. Références : V2.1 §4.3-4.4, §7.4, §13 T04-T06 ; matrice C5 ; Antigravity NC-01.

---

### A.7 — Portabilité Sentinel Monitor Windows

**Formulation V2.1 (§15A.7) :** « Portabilité Sentinel Monitor Windows : quelles fonctions sont supportées et lesquelles restent indisponibles (les `ip route`/`arp -n` actuels sont Linux-specific). »

**Problème.** Sentinel Monitor s'appuie sur `ip route` et `arp -n` (Linux) pour l'identité réseau et la découverte ARP ; Npcap/Admin conditionnent les techniques raw sous Windows. Sans contrat par fonction, l'implémenteur ne sait pas s'il doit porter ces fonctions ou les déclarer indisponibles.

**Alternatives réellement prévues (§3.1, §10.3-10.4, §12 L0/L2 ; Antigravity §5.10).**
1. **Contrat restrictif par fonction** : sous Windows, `tcp_connect`, découverte connect, `default_creds`, `dns_enum` = `DISPONIBLE` ; SYN/UDP/OS/Scapy sans preuve Npcap+Admin = `INDÉTERMINÉ`/`INDISPONIBLE` ; `enum4linux-ng` = `INDISPONIBLE` sauf override ; Sentinel Monitor passif Windows = `LIMITED`/indisponible ou ticket séparé si `ip route`/`arp -n` ne sont pas portés (recommandé par le contre-audit §5.10).
2. **Porter les fonctions manquantes** : adapter `ip route`/`arp -n` (par ex. `route`/`arp -a`) et Npcap/Admin ; cela élargit le périmètre et exige des tests Windows réels.

**Conséquences.**
- *Architecture :* le contrat restrictif n'exige que le helper plateforme et les gardes ; le portage ajoute des modules et des dépendances Windows.
- *Sécurité :* Npcap et l'accès au pilote peuvent dépendre d'Admin ; aucune promesse ne doit être faite sans preuve.
- *Tests :* mocks Windows/Linux et validation `[LAB]` (Npcap/Admin) ; L0 a déjà rendu les chemins de stockage multi-plateformes (`os.geteuid` absent → `Path.home()`).
- *Maintenance :* un contrat restrictif documenté est plus sûr qu'un portage partiel non testé.

**Recommandation d'Arena.** Adopter le **contrat restrictif par fonction** ; déclarer Sentinel Monitor passif Windows `LIMITED`/indisponible en V1, sauf ticket séparé ; ne pas promettre Npcap/Admin sans essais.

**Dépendances.** L1 (plateforme), L2 (doctor), A.3 (privilèges raw), A.5 (enum4linux), O-11 (Windows dans V1, disponibilité par fonction), SENTINEL-NETID-01 (identité réseau, ticket distinct).

**Statut.** **Partiellement couvert** — L0 a traité la portabilité des chemins de stockage, mais le **périmètre fonctionnel Monitor Windows** reste ouvert. Références : V2.1 §3.1, §10.3-10.4, §12 L0/L2, §15A.7 ; matrice B-01 ; Antigravity §5.10, §7.5.

---

## 4. Décisions déjà couvertes (non rouvertes)

| Décision | Source | Portée pour A.1–A.7 |
|---|---|---|
| **O-01 à O-14** | V2.1 §1 (lignes 25-40) | Cadre général : Nmap moteur, doctor par fonction, privilèges non équivalents, baseline unique, provenance, NETID, Windows V1, DEC-05, ordre TOOL-01→NETID-01 |
| **DEC-03 Option A** | `docs/MASTER-REFERENCE.md` §5 (ligne 103) ; `docs/IMPLEMENTATION-TRACKING.md` (ligne 296) | Libellés de preuve de fermeture — pertinent pour A.6 mais **tickets Sentinel distincts** |
| **DEC-05** | `docs/MASTER-REFERENCE.md` §5 (lignes 109-123) ; tracking (lignes 349-356) | A.2 : `creds check/list/show` refusés sous `euid==0`, sans exception |
| **Règles L0 acceptées (1 à 9)** | Mission L0 §4 ; `TOOL-01-L0-HANDOFF-DELIVERY.md` (Exigences R1-R6, lignes 347-356) | A.2 (refus root), A.4 (doctor read-only), SUDO validé, résolveur unique, aucun chown/chmod, données SQLite intactes, `session_id` ≠ `network_id`, aucun probe |
| **D5-B / D1 Sentinel** | `docs/MASTER-REFERENCE.md` §5 (lignes 102-103) | Preuve de fermeture et libellés Monitor — **ne pas confondre** avec TOOL-01 A.6 (VERIFY d'audit) |

**Conflits / précisions signalés (non résolus ici) :**
1. **A.2** — l'option « autorisation explicite » n'est **pas** acquise ; V2.1 §9.3 précise qu'aucun `--allow-root` n'est approuvé. Le refus par défaut L0 est la décision acquise.
2. **A.4** — le mot « automatique » dans la règle L0 n'autorise pas implicitement `--write-probe` ; cette option reste non décidée.
3. **A.5** — passer au blocage SMB-only exige de modifier `tests/test_dependencies.py:91` ; cette modification de test requiert l'accord explicite du propriétaire (V2.1 §15A.5).
4. **A.6** — DQ-01 exclut VERIFIED du score courant ; toute règle d'upgrade doit rester cohérente avec cette décision, sans la rouvrir.
5. **A.7** — O-11 maintient Windows dans V1 mais impose une disponibilité **par fonction** ; aucun portage global implicite n'est autorisé.

---

## 5. Décisions restant ouvertes

| # | Décision ouverte | Nature |
|---|---|---|
| A.1 | Tables append-only vs colonne `context_json` | Choix de persistance et de contrat T20 |
| A.3 | Détection seule vs support D1 actif (D2 hors V1) | Périmètre des privilèges Nmap |
| A.5 | Blocage SMB uniquement vs blocage global | Contrat `doctor`/`environment_ready` |
| A.6 | VERIFIED ciblé vs `PARTIAL` pour CONNECT→SYN | Sémantique produit VERIFY |
| A.7 | Contrat fonctionnel Windows (dont Monitor passif) | Périmètre produit Windows |
| A.4 (option) | `--write-probe` explicite | Option différée, non requise pour L1/L2 |

---

## 6. Dépendances et ordre de résolution recommandé

```text
A.3 (privilèges) ──► A.7 (Windows/Npcap) ──► A.5 (enum4linux) ──► L1/L2
                                                        │
A.6 (VERIFY) ───────────────────────────────────────────┴──► L3 (partie VERIFY)
A.1 (persistance) ──────────────────────────────────────────► L4 ──► L5
```

**Ordre recommandé :**

1. **A.3** — conditionne L1 (exécution/plateforme) et la partie privilèges de L2/L7.
2. **A.7** — conditionne le contrat Windows de L1/L2 et la promesse produit.
3. **A.5** — conditionne L2 (doctor) et la mise à jour du test `test_environment_not_ready_when_enum4linux_missing`.
4. **A.6** — doit être figé avant la partie VERIFY de L3.
5. **A.1** — doit être figé avant L4 (et L5).

A.2 et A.4 (défaut) ne nécessitent aucune nouvelle décision : ils sont déjà couverts et implémentés en L0.

---

## 7. Recommandations d'Arena

| # | Recommandation | Justification |
|---|---|---|
| A.1 | Tables append-only séparées ; `scan_outcomes` inchangé | Préserve le contrat T20 et la provenance `ports=[]` (V2.1 §8.1, §11.1 ; matrice C9) |
| A.2 | Confirmer le refus par défaut ; pas d'autorisation explicite en V1 | Décision L0 acquise ; évite les fichiers root-owned (V2.1 §9.3) |
| A.3 | Détection seule ; D1 actif = décision ultérieure après `[LAB]` ; D2 hors V1 | Sécurité et incertitude des caps/NoNewPrivs (V2.1 §3.1-3.3) |
| A.4 | Read-only strict par défaut ; `--write-probe` différé | Non destructif ; déjà implémenté en L0 (V2.1 §10.5) |
| A.5 | Blocage SMB uniquement | `doctor` utilisable sans enum4linux ; nécessaire sous Windows (V2.1 §10.4) |
| A.6 | VERIFIED ciblé et borné (même port, SYN complet, `closed` explicite) ; sinon `PARTIAL` | Évite les faux VERIFIED ; cohérent avec DQ-01 (V2.1 §4.4, §7.4) |
| A.7 | Contrat Windows restrictif ; Monitor passif = `LIMITED`/indisponible sauf ticket séparé | Évite un portage non testé ; cohérent avec O-11 (V2.1 §3.1, §10.3) |

Ces recommandations sont des **propositions d'Arena** ; elles ne remplacent aucune décision propriétaire.

---

## 8. Conditions nécessaires pour ouvrir L1

1. **A.3 tranché** (détection seule ou D1 actif) — L1 doit connaître le périmètre d'exécution et de diagnostic des privilèges.
2. **A.7 tranché** (contrat Windows par fonction) — L1 doit connaître les gardes plateforme et la promesse produit.
3. **A.5 tranché avant L2** (blocage SMB uniquement ou global) — pour ajuster `doctor` et ses tests.
4. **A.6 tranché avant la partie VERIFY de L3** ; **A.1 tranché avant L4**.
5. **Autorisation explicite du propriétaire** de démarrer L1, sans élargir le périmètre et sans rouvrir les décisions acquises (O-01…O-14, DEC-03, DEC-05, règles L0).
6. **Référence de tests maintenue :** la suite L0 est à **2495 passed / 1 échec environnemental préexistant** (`test_installed_standalone_command_exact_session`), selon le rapport de livraison L0 §6 ; aucune régression L1 ne doit être acceptée au-delà de ce connu.
7. **Aucune décision de persistance, de schéma ou de contrat VERIFY n'est prise par l'implémenteur** : A.1 et A.6 doivent être explicitement tranchés avant leurs lots respectifs.

---

*Aucun code, test, schéma ou document canonique n'a été modifié par cette mission. Aucun commit, push, merge, rebase, reset ou changement de branche n'a été effectué. L1 n'a pas été commencé.*
