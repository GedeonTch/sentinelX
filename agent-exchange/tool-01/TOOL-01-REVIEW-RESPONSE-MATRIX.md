# TOOL-01 — Matrice de réponse au contre-audit et arbitrages restants

**Date :** 2026-11-27
**Référence :** `TOOL-01-ARCHITECTURE-PROPOSAL-V2.md`
**Portée :** réponse point par point aux constats Antigravity (B/M/Mod/Min) et aux critiques ChatGPT.

## 0. Disponibilité des sources

| Source | Présence dans le workspace | Conséquence |
|---|---|---|
| Rapport Antigravity TOOL-01 | **absent** (seul `agent-exchange/scan-01/ANTIGRAVITY-REVIEW.md` existe, pour SCAN-01) | B-01…B-05 et M-01…M-05 traités depuis l'énumération de la mission |
| Revue ChatGPT | **absente** sous forme de fichier | critiques traitées depuis l'énumération de la mission |
| **Mod-01…Mod-03 / Min-01** | **contenu non fourni** | **non évaluables en détail** ; engagement de reprise dès transmission — aucune réponse inventée |

Cette limite est explicite : la matrice est **complète pour B/M/ChatGPT**, **partielle pour Mod/Min**.

## 1. Matrice Antigravity — blocages

| ID | Constat | Verdict | Justification technique | V2 | Défaut / hypothèse | Arbitrage |
|---|---|---|---|---|---|---|
| **B-01** | Portabilité Windows/Linux ; aucun appel POSIX non protégé | **Accepté** | Des gardes existent déjà (`pwd` sous `try`, `geteuid` via `getattr`, branches `win32`) mais `/proc/self/status`, `getxattr`, `getcap`, `os.access` et Scapy ne sont pas abstraits. V2 impose une couche plateforme avec statuts `UNDETERMINED`. | §4.1, §5.2, §11 L0, §12 | **Défaut partiellement démontré** (gardes existantes) + **hypothèse** pour Npcap/Admin | Non (technique) |
| **B-02** | Distinguer privilèges Nmap et raw sockets Scapy | **Accepté** | `sentinel/arp_probe.py` fait de l'ARP raw via Scapy, indépendamment de Nmap ; un utilisateur peut avoir l'un sans l'autre. V2 introduit `PrivilegeProfile` à **deux moteurs**. | §5.1, §6.3, §9.4 | **Défaut démontré** (F13) | Non |
| **B-03** | Cohérence D1/D2 : `--privileged`, `NMAP_PRIVILEGED`, wrapper, processus | **Accepté** | `--privileged`/`NMAP_PRIVILEGED` requis avec caps si `euid != 0` ; D2 exige `exec`, `sudo -n`, allowlist d'arguments, groupe de processus, flux XML propres. | §5.3, §5.4, §5.5 | **Défaut démontré** (`man nmap`, `process_control`) | Oui : D1 vs D2 |
| **B-04** | Cohérence `ScanContext`/`ObservationOrigin`/`compare()`/`merge()`/baseline/persistance | **Accepté partiellement** | La V1 mélangeait comparabilité et fusion, portait l'origine au scan, et ignorait `INSERT OR REPLACE`. V2 sépare, granularise par port et impose UPSERT ; la persistance reste **proposée**, pas décidée. | §6, §7, §8, §10 | **Défaut démontré** dans la V1 | Oui : schéma vs mémoire |
| **B-05** | Conserver `netlab doctor` : enum4linux-ng et options réellement utilisées | **Accepté** | `detect/smb_enum.py:227` utilise `-A -oJ` ; V2 conserve `enum4linux-ng` (venv séparé, `--help`) et vérifie `-A`/`-oJ`, en plus des options Nmap. | §9.1, §9.2, §9.4 | **Défaut démontré** (V1 l'omettait) | Oui : absence bloquante globale ou SMB seulement |

## 2. Matrice Antigravity — problèmes majeurs

| ID | Constat | Verdict | Justification technique | V2 | Défaut / hypothèse | Arbitrage |
|---|---|---|---|---|---|---|
| **M-01** | Politique uniforme chemins / permissions / ownership / lancement root | **Accepté partiellement** | Les chemins divergent encore (`_real_user_home` vs `Path.home`). V2 propose une politique centralisée + détection d'incohérence ; la **sanction** (refus vs avertissement) reste une décision produit. | §5.7, §9.3, §10, §14 | **Défaut démontré** (F4/F5/F6) | Oui : refus root / `--allow-root` |
| **M-02** | Ne jamais marquer `COMPLETE` un scan UDP sans preuve | **Accepté** | `_parse_udp_xml` n'a aucune validation de complétude. V2 interdit `COMPLETE` sans gate (7 conditions) ; l'implémentation du gate relève de SCAN-01. | §6.6, §12 | **Défaut démontré** (code) | Non |
| **M-03** | Dérivation honnête des techniques effectives (`-sn`, timeout, interruption) | **Accepté** | La V1 déduisait trop des profils. V2 s'appuie sur `scaninfo type`, rc, XML ; `-sn` reste `arp_used=None` ; timeout `TIMEOUT`, interruption `CANCELLED`. | §6.4, §12 | **Défaut démontré** (V1) | Non |
| **M-04** | Alignement strict SENTINEL-NETID-01 | **Accepté** | V2 reprend les règles approuvées : UNKNOWN ≠ CHANGED ; réutilisation seulement sur correspondance fiable et non ambiguë ; **jamais CIDR+IP seul** ; résolution **avant** toute écriture ; `UNKNOWN`/`AMBIGUOUS` → aucune baseline. | §5.8, §6.7, §1 D14 | **Défaut démontré** (V1 générique) | Non (règles déjà approuvées) |
| **M-05** | Corriger l'analyse `LD_LIBRARY_PATH` + environnement contrôlé | **Accepté** | La V1 en faisait une cause ; c'est un **symptôme** d'une résolution de bibliothèque héritée (GLIBCXX). V2 définit une allowlist d'environnement et un diagnostic. | §2.2 C-01, §5.5 | **Correction démontrée** (docs SCAN-01) | Non |

## 3. Matrice Antigravity — compléments (source absente)

| ID | Constat | Verdict | Justification | V2 | Défaut / hypothèse | Arbitrage |
|---|---|---|---|---|---|---|
| **Mod-01** | Contenu non fourni | **Non évaluable** | Le rapport Antigravity n'est pas dans le workspace ; aucune réponse inventée. | — | Inconnu | **Transmission requise** |
| **Mod-02** | Contenu non fourni | **Non évaluable** | Idem. | — | Inconnu | **Transmission requise** |
| **Mod-03** | Contenu non fourni | **Non évaluable** | Idem. | — | Inconnu | **Transmission requise** |
| **Min-01** | Contenu non fourni | **Non évaluable** | Idem. | — | Inconnu | **Transmission requise** |

> Engagement : dès réception, ces quatre points seront traités dans une révision V2.1 de la matrice, sans modifier la V2 déjà livrée.

## 4. Matrice ChatGPT — critiques

| # | Critique | Verdict | Justification / correction | V2 |
|---|---|---|---|---|
| C1 | Séparation comparabilité / enrichissement | **Accepté** | `compare()` décide ; `enrich()` fusionne ; jamais l'inverse. | §7.1 |
| C2 | Absence de rang global de couverture entre protocoles | **Accepté** | Rangs **par `(protocole, technique)`** ; TCP et UDP ne se comparent jamais. | §7.2, §8.1 |
| C3 | Granularité de provenance par observation/port | **Accepté** | `ObservationOrigin` porté par chaque observation ; `origin_json` par port. | §6.3, §8.4 |
| C4 | Sémantique exacte des UPSERT | **Accepté** | `ON CONFLICT … DO UPDATE` ; `INSERT OR REPLACE` interdit pour ces tables (réinitialise `services`/`context_json`). | §8.3, §10.2 |
| C5 | Cohérence des scopes scan / VERIFY | **Accepté** | `scope` explicite ; VERIFY `SINGLE_PORT`/`TARGETED` ne conclut que sur son périmètre. | §6.2, §7.5 |
| C6 | Détection réelle des privilèges du processus enfant | **Accepté** | Le parent ne prouve rien ; preuve post-lancement (`scaninfo type`, rc) sinon `UNKNOWN`. | §5.6 |
| C7 | Politique de lancement direct sous root | **Accepté partiellement** | V2 propose refus par défaut + option explicite ; la sanction finale est une décision propriétaire. | §5.7, §14 |
| C8 | `os.access()` seulement indicatif | **Accepté** | Affichage prudent ; jamais une garantie d'écriture (ACL, Windows). | §9.2 |
| C9 | Migration additive et compatibilité des tests contractuels | **Accepté** | `PRAGMA table_info`, `NULL` = inconnu, aucun backfill, tests existants inchangés. | §10.1-§10.3 |

## 5. Arbitrages encore nécessaires (liste concise)

1. **Persistance du contexte** : colonnes JSON additives (recommandé) / table `scan_contexts` / mémoire seule.
2. **Backend privilégié** : aucun en V1 / D1 (caps) / D2 (wrapper sudoers) — et qui l'installe.
3. **Lancement root direct** : refus par défaut + `--allow-root` (recommandé) / avertissement seul.
4. **Sonde d'écriture `doctor`** : supprimée par défaut (recommandé) / conservée derrière `--write-probe`.
5. **`enum4linux-ng` absent** : bloquant global (actuel) / limité à SMB (recommandé, cohérent avec D5).
6. **`--relearn`** : confirmation systématique en changement de contexte/identité / blocage.
7. **Version Nmap dans la clé de comparabilité** : non (recommandé) + avertissement séparé.
8. **Libellés/statuts** du diagnostic.
9. **Transmission du rapport Antigravity complet** (Mod/Min) pour clore la matrice.
10. **Windows** : fonctionnalités annoncées `LIMITED` avec Npcap/Admin en V1.

## 6. Ce qui reste démontré vs hypothèse

| Type | Éléments |
|---|---|
| **Défauts démontrés** | chemins divergents ; `doctor` non read-only ; UDP sans gate ; Scapy séparé ; `INSERT OR REPLACE` destructif ; `-sn` non prouvable ; identité fragmentée (NETID) ; caps + `--privileged` |
| **Hypothèses à tester** | comportement réel caps/wrapper ; Npcap/Admin Windows ; fréquence du cache ARP vide ; impact réel SYN vs connect sur les états |
| **Décisions produit** | root direct ; D1/D2 ; persistance ; enum4linux-ng bloquant ; `--relearn` |
