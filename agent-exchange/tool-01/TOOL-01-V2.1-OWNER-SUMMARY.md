# TOOL-01 V2.1 — Synthèse ciblée pour revue propriétaire

**Destinataires :** propriétaire SentinelX et ChatGPT  
**Nature :** synthèse décisionnelle des trois documents V2.1 ; **aucun nouvel audit technique**.  
**Sources lues intégralement :**
1. `TOOL-01-ARCHITECTURE-PROPOSAL-V2.1.md` (sections 0–17)
2. `TOOL-01-V2-TO-V2.1-CHANGELOG.md`
3. `TOOL-01-V2.1-REVIEW-RESPONSE-MATRIX.md`

Les références de section ci-dessous pointent principalement sur la **proposition V2.1** ; les statuts d'audit sont ceux de la matrice. Une correction documentaire ne constitue ni implémentation ni validation d'exécution.

---

## 1. Changements essentiels V2 → V2.1

| Sujet | Correction apportée | Référence V2.1 |
|---|---|---|
| **VERIFY et scopes** | La décision porte sur le port du Finding, pas sur l'égalité des listes globales. Un scan initial de 1 030 ports suivi d'un contrôle `SINGLE_PORT` peut comparer ce port si sa couverture et sa complétude sont établies. VERIFY ne met pas à jour les autres ports et reste dans l'espace de la session d'audit. | §4.1–4.4, §7.4, critères §13 T04–T08 |
| **Comparabilité vs enrichissement** | Comparaison et fusion restent séparées, mais `compare()` fournit maintenant plusieurs dimensions : compatibilité, couverture du port, relation de scope, technique, complétude et dominance. `enrich()` reçoit la relation complète. Cela permet de distinguer upgrade (CONNECT→SYN) et downgrade (SYN→CONNECT), contrairement à un unique `NOT_COMPARABLE`. | §4.1–4.3, §7.1–7.3 |
| **D2 (wrapper sudo)** | D2 est exclu du périmètre V1 proposé. `exec`, pty ou groupe de processus ne prouvent pas qu'un parent non privilégié peut arrêter Nmap exécuté root. Une allowlist seule ne règle pas ce problème. D2 demanderait une proposition future avec supervision et arrêt root démontrés. | §0, §3.3–3.4, §12 L7 |
| **SQLite et persistance** | Le schéma/API contractuels `scan_outcomes` reste inchangé par défaut. Une table de contexte séparée par session est proposée. Côté Sentinel, des tables append-only de contextes et observations sont proposées ; aucun `ON CONFLICT` n'est supposé sur une clé naturelle inexistante de `baseline`. Les chemins réels `learn_baseline`, `sentinel_replace_baseline`, `sentinel_upsert_baseline_entries` et `store_recovered_host_baseline` doivent tous préserver la fusion et la provenance. | §8.1–8.3, §11.1–11.5 |
| **Provenance et baseline** | Contexte hôte requis même si le scan complet retourne `ports=[]`; observations d'état par port séparées. L'observation immuable, la projection courante de baseline et les événements historiques ont des rôles distincts. `--relearn` à couverture réduite doit préserver les hôtes/ports plus fiables non observés. | §5.1–5.2, §8.4, §11.2–11.3 |
| **Chemins utilisateur et root** | Le lot L0 nomme les consommateurs à unifier : DB sessions/Sentinel, `user_paths.py`, doctor, whitelist, rapports, cleanup, lifecycle et sidecars WAL/SHM. `SUDO_USER`/`SUDO_UID` ne sont pris en compte que sous euid root et doivent être cohérents. Pas de `chown`/`chmod` ou réparation automatique. DEC-05 continue d'interdire `creds check/list/show` sous root sans exception. | §9.1–9.3, §12 L0, §15 D |
| **Windows/Linux et doctor** | Le PATH et les variables système nécessaires sont préservés par plateforme. Doctor vérifie le retour de version (rc 0, stdout seulement), reconnaît les options groupées slashées, distingue les moteurs Nmap/Scapy et les modules SMB, credentials, DNS et reconnaissance passive. Son mode par défaut n'écrit pas et ne crée pas `.netlab`; `os.access()` reste indicatif. | §10.1–10.6, §12 L1–L2 |
| **Couverture compacte** | Les ports demandés sont représentés par plages normalisées, triées, fusionnées et compactes ; comparaisons par inclusion d'intervalles, sans expansion en 65 535 entiers. Les états observés restent clairsemés. | §5.3, §8.5, §13 T03 |
| **`session_id` / `network_id`** | Contextes d'audit et de Sentinel séparés : le scanner porte `session_id`, Sentinel porte `network_id`, avec `run_session_id` optionnel et `cycle_id` pour un cycle. Aucun identifiant fictif n'est imposé ; les deux DB restent distinctes. | §0, §5.1, §11.1–11.2 |

Autres corrections conservées : gate UDP dépendant de SCAN-01 (§6.3) ; techniques effectives et causes timeout/interruption/échec distinguées (§6) ; Nmap ne partage pas ses privilèges avec Scapy (§3.2) ; données locales sensibles exclues des rapports (§14). Le changelog V2→V2.1 en donne la vue compacte.

---

## 2. État synthétique des constats des audits

### B-01 à B-05 et M-01 à M-05

- **Corrigés dans la proposition, mais non implémentés :** B-02 (séparation Nmap/Scapy), B-05 (périmètre doctor incluant `enum4linux-ng` et `-A/-oJ`), M-02 (aucun UDP `COMPLETE` sans gate), M-03 (états d'exécution distincts), M-04 (respect des règles NETID), M-05 (environnement contrôlé et diagnostic des erreurs de version).
- **Partiellement corrigés / assortis de conditions :** B-01 (Windows et gardes de plateforme précisés ; support réel de Sentinel Monitor Windows reste à arbitrer), B-04 (modèle compare/enrich et persistance append-only proposés ; choix de persistance et règles produit restent ouverts), M-01 (les chemins et ownership sont maintenant inclus dans L0 ; politique root non décidée), B-03 (D2 retiré du V1 proposé ; D1 reste une option système/diagnostic à arbitrer).
- **Non résolu comme décision d'architecture :** aucun défaut documenté n'est laissé sous silence, mais la V2.1 ne clôt pas les arbitrages propriétaires de §15. En particulier, le backend privilégié actif, la politique root non-credentials et le stockage doivent être décidés avant les lots qui en dépendent.

### Mod-01 à Mod-03 et Min-01

La matrice classe les quatre constats comme **corrigés dans la proposition**, sous réserves explicites : plages compactes (Mod-01), contextes audit/Sentinel distincts (Mod-02), privilèges ambiants et disponibilité des modules (Mod-03), modes SQLite/fallback ARP/confidentialité des rapports (Min-01). La validation multiplateforme, les permissions réelles et les conditions d'exécution restent à couvrir lors de l'implémentation/tests ciblés.

### Neuf critiques complémentaires de ChatGPT

La matrice les marque **corrigées dans la proposition** : C1 compare/enrich distincts ; C2 pas de rang inter-protocoles ; C3 provenance par observation ; C4 persistance/NULL/clé réelle ; C5 scopes VERIFY ; C6 privilèges enfant ; C7 cohérence DEC-05/root ; C8 `os.access()` indicatif ; C9 contrat des tests `scan_outcomes` préservé par défaut. Cela ne signifie pas que ces contrats ont été réalisés dans le code.

**Références :** matrice §1–3 ; critères documentaires récapitulés en §4 de la matrice et §13 de la proposition.

---

## 3. Décisions attendues du propriétaire

Les options/recommandations ci-dessous reprennent la proposition ; elles ne sont pas des décisions prises par Arena.

### A. Indispensables avant les lots concernés

| Décision | Options | Conséquence principale | Recommandation d'Arena | Référence |
|---|---|---|---|---|
| **Persistance du contexte** | Tables append-only distinctes (proposition par défaut) ; ou colonne avec autorisation explicite d'évolution du contrat T20. | Sans choix, L4 ne peut fixer les API et transactions. La table séparée préserve le contrat `scan_outcomes` à quatre colonnes. | Tables distinctes, sans backfill ni purge. | §8.1–8.2, §11.1–11.5, §15 A.1 |
| **Politique des opérations persistantes sous root** | Refus par défaut ; avertissement ; autorisation explicite avec chemins/ownership définis. | Nécessaire pour éviter création root-owned et split-brain lors du lot L0. `creds` reste refusé sous root quelle que soit l'option. | Refus par défaut techniquement ; décision Owner requise. | §9.2–9.3, §15 A.2 et D |
| **Sonde/`mkdir` de `doctor`** | Strict read-only (pas de mkdir/probe) ; ou probe explicite `--write-probe`. | Le comportement existant crée le répertoire/probe ; le mode annoncé sans écriture requiert de choisir ce contrat et d'ajuster les tests concernés. | Read-only strict par défaut, probe optionnel explicite. | §10.5, §12 L2, §15 A.4 |
| **Absence d'`enum4linux-ng`** | Bloquante globalement ; ou indisponible pour SMB seulement. | Détermine l'état global et les assertions actuelles de `doctor`. | Statut SMB seulement, pour laisser les fonctions Nmap disponibles ; décision Owner. | §10.4, §12 L2, §15 A.5 |
| **Règle VERIFY CONNECT→SYN** | Permettre au contrôle ciblé supérieur de conclure `VERIFIED` sous conditions ; ou conserver un résultat non concluant/`PARTIAL`. | Change le statut d'un Finding ; la seule proposition n'a pas autorité produit. | Décider explicitement avant la partie VERIFY de L3. | §4.4, §12 L3, §15 A.6 |
| **Contrat fonctionnel Windows Sentinel Monitor** | Porter les outils/voies manquantes ; ou annoncer les fonctions concernées limitées/indisponibles en V1. | Fixe le périmètre et les critères d'acceptation Windows ; n'empêche pas de préparer les abstractions multiplateformes. | Décider avant d'annoncer le support Monitor Windows. | §3.1, §10.3–10.4, §15 A.7 |

### B. Décisions pouvant être différées

| Décision | Options | Conséquence | Recommandation d'Arena | Référence |
|---|---|---|---|---|
| Version Nmap dans la clé de comparabilité | Inclure ; ou exclure avec avertissement. | L'inclusion rendrait les runs non comparables après mise à jour ; l'exclusion garde la comparaison technique stable. | Exclure de la clé, avertir séparément. | §15 B.8 |
| Libellés/format final de doctor | Valider les libellés maintenant ; ou garder les messages existants pendant les lots fonctionnels. | Affecte l'UX, pas les invariants de données. | Différer au lot L2, préserver les codes synthèse actuels en attendant. | §10.6, §15 B.9 |
| Rétention des nouvelles tables d'observations | Politique décidée maintenant ; ou conserver append-only sans purge automatique jusqu'à décision. | Impacte le volume à long terme, pas l'intégrité immédiate. | Différer ; aucune suppression automatique. | §8.5, §15 B.10 |

### C. Choix techniques déléguables dans le ticket autorisé

| Choix | Options / garde-fous | Recommandation d'Arena | Référence |
|---|---|---|---|
| Noms exacts des tables/index et forme JSON | Choix d'implémentation si PK/UNIQUE explicites, append-only, idempotence, confidentialité et compatibilité T20 sont respectées. | Délégable après décision de persistance ; suivre le modèle proposé. | §11.1–11.5, §15 C.11 |
| Implémentation du parseur `--help` et du normaliseur de plages | Parser les groupes exacts slashés ; normaliser plages sans expansion ; couverture de tests multiplateforme. | Délégable sous invariants et critères T03/T17. | §5.3, §10.2, §15 C.12 |
| Adaptateur Windows de détection Admin/Npcap | Choix de primitive/support, sans promettre une fonction non testée et après décision de périmètre Windows. | Délégable au lot plateforme dans le cadre du contrat Owner. | §10.3, §15 C.13 |

---

## 4. Séquence logique des lots

Les chemins sont ceux proposés dans V2.1 ; le nouveau helper de plateforme ou certains noms de tables sont **indicatifs** (§12, §11). Ordre logique :

| Lot | But et zones concernées | Dépendances / sortie essentielle | Arbitrage bloquant |
|---|---|---|---|
| **L0 — chemins/root** | Unifier chemins non-credentials : `core/user_paths.py`, `core/database.py`, `core/dependencies.py`, `sentinel/whitelist.py`, `cli.py` rapports, `cleanup/*`, `sentinel/lifecycle.py`. | Refuser les redirections silencieuses ; diagnostiquer fichiers/sidecars existants ; aucune réparation automatique. | Politique root et stratégie résolveur (A.2). |
| **L1 — plateforme/exécution locale** | Helper plateforme proposé, `core/process_control.py`, `core/dependencies.py`; capacités Linux/Windows, environnement contrôlé, résultat Nmap brut interne. | Pas de POSIX non gardé ; conserver PATH personnalisé/variables Windows ; distinguer rc/timeout/cancel/XML. | Backend actif : D1 reste à autoriser séparément ; D2 hors V1. |
| **L2 — doctor** | `core/dependencies.py`, `cli.py`. | Diagnostic six couches, read-only, version rc/stdout fiable, options groupées, fonctions par module. | Sonde/mkdir (A.3), enum4linux (A.4), périmètre Windows (A.6). |
| **L3 — contexte et relations** | `core/scan_context.py`, `core/scan_comparability.py` (noms indicatifs), scanners et VERIFY. | Contextes audit/Sentinel séparés ; relation compatibilité/scope/direction/dominance ; cas VERIFY du §4.4. | Règle de statut VERIFY CONNECT→SYN (A.5) ; gate UDP livré/dépendant de SCAN-01. |
| **L4 — persistance append-only** | `core/database.py`, chemins de lecture/écriture contextes session et Sentinel. | Tables nouvelles idempotentes, `scan_outcomes` inchangé, contexte hôte conservé même à zéro port. | Choix table vs évolution T20 (A.1). |
| **L5 — fusion baseline/relearn** | `sentinel/baseline.py`, `sentinel/sentinel_manager.py`, tous chemins de remplacement/récupération. | Fusion avant projection ; aucune dégradation ni purge d'hôtes/ports plus fiables ; reprise après redémarrage. | Décision de persistance (A.1) et politique root (A.2); coordonner SENTINEL-NETID-01 sans l'absorber. |
| **L6 — rapports** | `reports/generator.py`, template et CLI. | Projection minimisée, pas d'UID/caps/chemins/env ; clés JSON T20 intactes. | Éventuelle exposition publique supplémentaire soumise au propriétaire. |
| **L7 — documentation D1** | Documentation/configuration et doctor. | Détection file caps seulement ; aucun `setcap` exécuté ; aucun D2. | Support D1 actif et validation système : décision + essais labo. |

`SENTINEL-NETID-01` reste un ticket distinct, après TOOL-01 dans la séquence approuvée ; aucune dépendance technique n'est imposée par cette synthèse.

---

## 5. Risques et réserves déjà consignés

- **Techniques :** relations CONNECT/SYN et comportement de VERIFY doivent être spécifiés/testés ; D2 peut laisser un processus root actif et est donc exclu du V1 proposé ; tables de contexte/projection demandent transactions atomiques ; `--relearn` doit préserver les observations d'hôtes non redécouverts sous couverture réduite. Références : proposition §§3.3, 4, 8, 11.
- **SCAN-01 :** gate de complétude UDP et retours distincts timeout/interruption/XML relèvent de SCAN-01. Jusque-là, la V2.1 ne doit pas déclarer UDP complet sur simple XML bien formé. Références : §§0, 6.3, 12 L3.
- **SENTINEL-NETID-01 :** résolution fiable avant lock/DB/baseline ; UNKNOWN/AMBIGUOUS ne crée pas de nouvelle baseline. Le hash reste indépendant des privilèges. Références : §§0, 1, 16.
- **Décisions système :** support D1 optionnel, politique des autres opérations sous root, Npcap/Admin Windows et éventuel `--write-probe` restent propriétaires ; aucun D2 automatique. Références : §§3, 9.3, 15.
- **Limites de validation labo :** Npcap/admin, file capabilities sous `NoNewPrivs`/CapBnd/nosuid, et résultats exacts d'exécution restent des preuves futures. Doctor ne lance aucun scan ni sonde réseau et marque l'inconnu. Références : §§3.1–3.2, 10.3–10.4, 13.
- **Confidentialité :** rapports externes limités à une projection fonctionnelle ; pas d'UID, capacités détaillées, chemins, variables ou evidence locale. Référence : §14.

Aucune de ces réserves ne signifie qu'une implémentation ou validation existe déjà.

---

## 6. Verdict documentaire proposé

# **APPROUVABLE SOUS RÉSERVES**

La V2.1 est une base documentaire cohérente pour cadrer les lots : elle corrige la comparaison VERIFY à l'échelle du port, écarte D2 du V1 sans prétendre résoudre l'arrêt d'un enfant root, préserve les contrats SQLite existants par défaut, décrit les vrais chemins d'écriture de baseline, sépare les identifiants de session et réseau, et précise les limites de `doctor` et de la plateforme Windows. La matrice et le changelog rendent les corrections et leur traçabilité lisibles.

Cette approbation est **documentaire seulement**. Elle ne ferme pas les arbitrages préalables listés en §3A, en particulier le format de persistance, la politique root non-credentials, le comportement doctor et la règle VERIFY CONNECT→SYN. Les lots correspondants ne devraient pas commencer avant ces décisions ciblées ; les arbitrages différables et les détails techniques déléguables ne doivent pas bloquer les lots indépendants.

Enfin, les contrats proposés devront être vérifiés par les tests ciblés prévus dans V2.1, notamment sur la compatibilité T20, les transactions DELETE+INSERT, `--relearn`, Windows et les environnements de privilèges. Cette validation future relève de l'implémentation autorisée ; elle n'est ni réalisée ni anticipée par la présente synthèse.
