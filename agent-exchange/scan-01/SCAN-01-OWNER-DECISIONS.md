# SCAN-01 — Fiche de décisions propriétaire

**Date :** 2026-12-05 — **Statut :** PROPOSITION — NON APPROUVÉE — AUCUN CODE IMPLÉMENTÉ  
**Objet :** permettre au propriétaire de statuer sur les 14 décisions SCAN-01.

> *Recommandation Kiro ≠ décision approuvée. Toute décision appartient au propriétaire.*

---

## Résumé exécutif

Quinze défauts ont été confirmés (vérifiés au HEAD 97fe2ca). Les plus critiques : un XML
UDP incomplet est transformé silencieusement en « aucun port ouvert », ce qui permet à
VERIFY de fermer à tort un Finding sans preuve ; `--target=-sV` est interprété comme
option nmap sans erreur visible ; TCP/161 déclenche une alerte SNMP UDP (faux positif).

**D-14 (découpage en lots) est la seule décision indispensable avant tout démarrage.**

---

## D-14 — Découpage en lots

| | |
|---|---|
| **Problème** | SCAN-01 mélange corrections simples (cible, faux positif) et refonte profonde (chaîne d'états, VERIFY, budgets). |
| **Option A** | 4 lots séquencés (recommandé). |
| **Option B** | Tout-en-un (risque élevé). |
| **Reco Kiro** | **(A)** — le lot 1 peut démarrer sans TOOL-01 L3/L4. |
| **Dépendances TOOL-01** | Lots 1-2 : indépendants. Lot 3 : attend TOOL-01 LOT 4. `core/scan_comparability.py` (Sol en cours) : jamais touché par SCAN-01. |
| **Décision attendue** | Approuver les 4 lots et leur ordre. |

---

## LOT 1 — Invariants locaux

### D-12 — Grammaire et validation des cibles

| | |
|---|---|
| **Problème** | `--target=-sV` transmis à nmap comme option ; Nmap s'exécute sans cible, retourne 0, aucune erreur visible. (G08, vérifié) |
| **Actuel** | Aucune validation de `--target` avant argv. |
| **Option A** | Validation stricte : IPv4, IPv6, CIDR, hostname RFC 1123 ; rejeter toute valeur commençant par `-`. |
| **Option B** | Terminateur `--` nmap (comportement à valider en labo). |
| **Reco Kiro** | **(A)** — validation côté CLI, sans dépendre de nmap. |
| **Décision attendue** | Quelles formes de cible sont admises (IPv6, hostnames, plages CIDR) ? |

### D-4 — Certitudes séparées : port / service / OS

| | |
|---|---|
| **Problème** | `Finding.confidence` mélange certitude de port et identification de service. `os_confidence` calculé par `_detect_os` est écrasé inconditionnellement par `Confidence.CONFIRMED` dans `recon/device_fingerprint.py::_parse_host` l.302 (OS-1, vérifié). |
| **Actuel** | `host_confidence = Confidence.CONFIRMED` même si OS détecté à 60 % de certitude. |
| **Option A** | Trois axes séparés (certitude port, méthode service, confiance OS) dans `evidence` ou metadata — sans modifier le contrat `Finding`. |
| **Reco Kiro** | **(A)** — corriger l'écrasement ; consommer `@method`/`@conf` XML existants. |
| **Décision attendue** | Sémantique exacte de `confidence` (port seul) et représentation service/OS. |

### Corrections sans décision propriétaire (lot 1)

| Correction | Défaut | Fichier | Décision requise |
|---|---|---|---|
| G08 | Validation cible avant argv | `cli.py` | D-12 |
| G09 | Index misconfig par `(ip, protocol, port)` | `detect/misconfig_detection.py` | aucune |
| OS-1 | `recon/device_fingerprint.py::_parse_host` l.302 : utiliser `os_confidence` | `recon/device_fingerprint.py` | aucune |
| UDP-1 | Message UDP « complete » → message exact R2.2 | `detect/udp_scan.py` | aucune |
| TCP-2 | `int(portid)` protégé, erreur typée par hôte | `detect/tcp_scan.py`, `detect/udp_scan.py` | aucune |
| `strict=True` | Retirer tolérance rc=1 dans le chemin VERIFY | `detect/tcp_scan.py` | aucune |

---

## LOT 2 — Chaîne d'états et preuves

### D-1 — Sémantique des statuts

| | |
|---|---|
| **Problème** | XML UDP invalide ou partiel → `completed/0` indiscernable d'un scan réussi. VERIFY et les rapports ne peuvent pas distinguer un run complet d'un run échoué. (A05–A09, vérifiés FAIL) |
| **Actuel** | Chaînes ad hoc (`"completed"`, `"partial"`) ; `Completeness` du LOT 1 (`scan_context.py`) existe mais n'est utilisé par aucun scanner. |
| **Option A** | Réutiliser `Completeness` (COMPLETE/INCOMPLETE/FAILED/TIMEOUT/CANCELLED/UNKNOWN) du LOT 1, plus `NOT_RUN` au niveau phase pipeline. |
| **Option B** | Enum SCAN-01 indépendant (duplication garantie et divergence future). |
| **Reco Kiro** | **(A)** — LOT 1 livré et accepté (commit 98f6992). |
| **Décision attendue** | Approuver la réutilisation de `Completeness` et les raisons distinctes par phase et par cible. |

### D-3(a) — États UDP et représentation de `open|filtered`

| | |
|---|---|
| **Problème** | UDP filtre tout état non `open` → `[]` indiscernable d'un scan complet. `open|filtered`, `closed`, `filtered` sont silencieusement omis. VERIFY traite la disparition comme une fermeture confirmée. (B02, vérifié FAIL) |
| **Actuel** | `detect/udp_scan.py::_parse_udp_xml` : `if state != "open": continue`. |
| **Option A (immédiate)** | Conserver les états UDP par port ; `open|filtered` → état explicite `OPEN_OR_FILTERED`, jamais absent. |
| **Option B (post-labo)** | Activer `-sV` opt-in pour résoudre une partie des `open|filtered` (voir D-5). |
| **Reco Kiro** | **(A) immédiatement** ; (B) après mesure D07. |
| **Décision attendue** | Approuver `OPEN_OR_FILTERED` comme état explicite non concluant, et l'interprétation des réponses ICMP. |

### D-7 — Evidence : argv réel et provenance

| | |
|---|---|
| **Problème** | `Evidence.command` est reconstruit synthétiquement après coup — pas la commande réellement exécutée. `RawNmapResult.argv_redacted` (livré LOT 1) contient l'argv réel. |
| **Option A** | Evidence = argv réel expurgé + fragment `<port>` + référence opaque au run. |
| **Option B** | Artifact store complet (XML entier persisté par run, rétention à décider). |
| **Reco Kiro** | **(A)** immédiatement ; **(B)** différable. |
| **Décision attendue** | Approuver (A) ; décider si le XML complet doit être persisté. |

### D-8 — `scan_run_details` : stockage append-only

| | |
|---|---|
| **Problème** | `scan_outcomes` (4 colonnes, verrouillé D-02) ne peut pas stocker le détail par cible et par phase. Les consommateurs ne distinguent pas « cible A COMPLETE, cible B FAILED ». |
| **Option A** | Table append-only distincte `scan_run_details` (respecte D-01/D-02). |
| **Option B** | Évoluer `scan_outcomes` (nécessite une décision levant D-02 pour cette table). |
| **Reco Kiro** | **(A)** — nouvelle table, compatible avec l'esprit des décisions TOOL-01. |
| **Décision attendue** | Approuver (A) ou trancher (B). |

### D-9 — Codes de sortie CLI

| | |
|---|---|
| **Problème** | `netlab scan` retourne exit 0 pour PARTIAL (vérifié : aucun `raise typer.Exit` sur PARTIAL). Un script ne peut pas distinguer un scan partiel d'un succès. Découverte vide → SUCCESS exit 0. |
| **Option A** | Codes distincts : 0=SUCCESS, 1=PARTIAL, 2=FAILED, 3=EMPTY, 130=CANCELLED. |
| **Option B** | Flag `--strict` : 0 par défaut, 1=PARTIAL en mode strict. |
| **Reco Kiro** | **(A)** avec flag de compatibilité temporaire `--exit-ok-on-partial`. |
| **Décision attendue** | Codes de sortie et période de compatibilité. |

### D-13 — Concurrence SQLite

| | |
|---|---|
| **Problème** | Deux processus sur la même session peuvent entrer en conflit. `busy_timeout` non configuré, WAL réactivé à chaque connexion. |
| **Option A** | Interdire : verrou de fichier advisory, message d'erreur clair. |
| **Option B** | Sérialiser avec `busy_timeout`. |
| **Reco Kiro** | **(A)** — simple, sûr, coût quasi nul. |
| **Décision attendue** | Politique de concurrence (interdit / sérialisé / supporté). |

---

## LOT 3 — VERIFY et identité des Findings

> **Prérequis** : TOOL-01 LOT 4 livré. Sans LOT 4, les observations certifiées
> n'existent pas et ces décisions ne peuvent pas être implémentées.

### D-2 — Niveau de preuve requis pour fermer un Finding

**Trois niveaux à ne pas confondre :**

| Niveau | Définition | Existe aujourd'hui |
|---|---|---|
| Observation certifiée | `certify_tcp_run` : `coverage_certified=True`, port `ATTRIBUTED`, état `CLOSED` depuis `EXPLICIT_PORT_ELEMENT` | Livré LOT 2 pour TCP |
| Preuve suffisante | Observation certifiée + port dans le scope effectif | Vérifiable après TOOL-01 LOT 4 |
| Autorisation de changer le statut | Décision C26 + évaluateur LOT 3 branché | Non implémenté |

**Comparaison avec Sentinel Monitor (R2, vérifié dans `docs/SENTINEL-TCP-STATES.md`) :**

| Critère | Monitor R2 | VERIFY actuel | VERIFY cible SCAN-01 |
|---|---|---|---|
| Nb d'observations | 2 consécutives | 1 | décision ci-dessous |
| Complétude | COMPLETE (scan entier) | rc 0/1 toléré | COMPLETE (LOT 2) |
| État | CLOSED explicite | CLOSED ou `[]` | CLOSED explicite |
| Attribution | `<port>` explicite | `open` absent | ATTRIBUTED + EXPLICIT |

| | |
|---|---|
| **Problème** | VERIFY ferme un Finding sur une seule observation sans preuve de complétude (rc 1 toléré, `open|filtered` → `[]` → VERIFIED). Incohérence avec le Monitor. |
| **Option A** | 1 observation certifiée complète (LOT 2 + LOT 4). Plus fort qu'aujourd'hui, plus léger que le Monitor. |
| **Option B** | 2 observations complètes consécutives (alignement Monitor R2). Exige persistance inter-exécutions (L4). |
| **Reco Kiro** | **(A) plancher immédiat**, **(B) cible dès L4**. |
| **Décision attendue** | Niveau de preuve par protocole et nombre d'observations minimum. |

### D-6 / B08 — Identité stable des Findings et recalcul CVE

**Problème central** : le fingerprint actuel inclut `target_service`. Si SSH → HTTP sur
le même port, l'ancien Finding devient VERIFIED (disparu) et un nouveau Finding OPEN
est créé. Les CVE et la sévérité calculées pour SSH ne sont pas réévaluées. C'est
l'arbitrage **B08** : il détermine la clé d'identité de tout Finding.

| | |
|---|---|
| **Option A** | Identité = (session, module/protocole, IP, port). Le service est mutable, mis à jour sur le même Finding. CVE/sévérité réévalués depuis la version fraîche. |
| **Option B** | Identité incluant le service (comportement actuel). Double entrée en cas de changement. CVE non recalculées. |
| **Conséquences A** | Un seul Finding par port, historique cohérent, sévérité toujours à jour. Exige un mécanisme de mise à jour KB. |
| **Conséquences B** | Comportement actuel préservé, plus simple. CVE peuvent rester attachées à une version obsolète. |
| **Reco Kiro** | **(A)** — un port est un sujet stable ; le service est une observation. Ce choix modifie un comportement existant : arbitrage propriétaire explicite. |
| **Décision attendue** | **B08 : identité d'un Finding lors d'un changement de service ou de version sur le même port.** C'est l'arbitrage le plus important du lot 3. |

---

## LOT 4 — Budgets et interface (après laboratoire)

> Les décisions D-5, D-10, D-11 **ne peuvent pas être prises sans les mesures labo**.
> Résultats requis : D07, E01-E07, F03/F04 du plan de validation propriétaire.

### D-5 — UDP `-sV` et intensité

| | |
|---|---|
| **Problème** | `--version-intensity` passé sans `-sV` (flag inerte, vérifié). Avec `-sV`, nmap peut résoudre une partie des `open|filtered` UDP mais allonge la durée. |
| **Mesure labo** | Essai D07 : scan UDP avec/sans `-sV` sur port silencieux et port répondant. |
| **Décision attendue** | Après D07 : absent / opt-in / activation par profil. |

### D-10 — Interface de scan et options OS

| | |
|---|---|
| **Problème** | `-O` s'exécute dans le pipeline avant TCP, sans option pour le désactiver. Coût et couplage non mesurés. |
| **Mesure labo** | Essais E01-E07 : coût de `-O`, cas sans port disponible pour osscan. |
| **Décision attendue** | Après E : forme de l'interface OS et ordre des passes. |

### D-11 — Timeouts, retries et budgets

| | |
|---|---|
| **Problème** | Budgets arbitraires (TCP 300 s, UDP 600 s, OS 60 s), aucun retry, `--host-timeout` non transmis. Fragment du run courant perdu sur timeout. |
| **Mesure labo** | Essais F03/F04, D04, D07. |
| **Décision attendue** | Après labo : valeurs et structure des budgets. |

---

## Coordination avec TOOL-01 L3/L4

| Question | Réponse |
|---|---|
| Ce que SCAN-01 peut préparer **indépendamment** | Lots 1 et 2 (aucune dépendance de LOT 3/4 de TOOL-01) |
| Ce qui dépend de **TOOL-01 LOT 3** | Rien directement |
| Ce qui dépend de **TOOL-01 LOT 4** | Lot 3 de SCAN-01 (VERIFY/identité) |
| Fichiers **non modifiables simultanément** | `detect/tcp_scan.py`, `detect/udp_scan.py` : jamais en parallèle avec TOOL-01 LOT 4 |
| `core/scan_comparability.py` | Sol en cours — **aucune modification par SCAN-01** |
| `core/scan_context.py` | SCAN-01 consomme uniquement |
| **Ordre d'intégration** | SCAN-01 lot 1 → TOOL-01 LOT 3 (parallèle possible) → SCAN-01 lot 2 → TOOL-01 LOT 4 → SCAN-01 lot 3 → intégration VERIFY réelle |

---

## Tableau récapitulatif des 14 décisions

| # | Décision | Avant lot | Labo requis | Bloquant si différé |
|---|---|---|---|---|
| **D-14** | Découpage en 4 lots | Tout démarrage | Non | **Oui** |
| **D-12** | Grammaire des cibles | Lot 1 | Non | **Oui (G08)** |
| **D-4** | Certitudes port/service/OS | Lot 1 | Non | Non |
| **D-1** | Sémantique des statuts | Lot 2 | Non | **Oui** |
| **D-3(a)** | États UDP / `open\|filtered` / ICMP | Lot 2 | Non | **Oui** |
| **D-7** | Evidence argv réel | Lot 2 | Non | Non |
| **D-8** | `scan_run_details` append-only | Lot 2 | Non | Non |
| **D-9** | Codes de sortie CLI | Lot 2 | Non | Non |
| **D-13** | Concurrence SQLite | Lot 2 | Non | Non |
| **D-2** | Niveau de preuve fermeture | Lot 3 | Non (après LOT 4) | **Oui** |
| **D-6 / B08** | Identité Finding + CVE | Lot 3 | Non | **Oui — B08 arbitrage** |
| **D-5** | UDP `-sV` | Lot 4 | **Oui (D07)** | Non |
| **D-10** | Interface OS | Lot 4 | **Oui (E01-E07)** | Non |
| **D-11** | Budgets / timeouts | Lot 4 | **Oui (F, D07)** | Non |

*Indispensables avant tout démarrage : **D-14** et **D-12**.*
*Arbitrages critiques pour le lot 3 : **D-2** et **D-6 / B08**.*

---

*SCAN-01 n'est pas déclaré approuvé. Examen indépendant requis avant toute approbation.*
*La décision finale appartient au propriétaire.*
