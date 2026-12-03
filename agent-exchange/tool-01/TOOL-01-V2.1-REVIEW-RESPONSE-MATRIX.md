# TOOL-01 — Matrice de réponse V2.1 au contre-audit final

**Référence :** `TOOL-01-ANTIGRAVITY-REVIEW-V2.md` et les neuf critiques ChatGPT telles qu'elles figurent dans ce rapport (§4).
**Proposition :** `TOOL-01-ARCHITECTURE-PROPOSAL-V2.1.md`.
**Verdicts :** `CORRIGÉ DANS LA PROPOSITION`, `CORRIGÉ PARTIELLEMENT / ARBITRAGE`, `NON APPLICABLE AU V1 PROPOSÉ`.

## 1. Matrice Antigravity B-01…B-05 / M-01…M-05 / Mod-01…Mod-03 / Min-01

| ID | Verdict V2.1 | Réponse ciblée | Section(s) V2.1 | Reste / décision |
|---|---|---|---|---|
| **B-01** Windows/Linux, POSIX protégé | **Corrigé partiellement / décision de support requise** | PATH multiplateforme; préservation `SystemRoot`, `WINDIR`, `SystemDrive`, `COMSPEC`, `PATHEXT`, `TEMP/TMP`, `USERPROFILE`; résolution Nmap; `os.getuid/geteuid`, `effective_ids`, `/proc`, getxattr gardés; `ip route`/`arp -n` signalés Linux-only; Npcap + accès driver (Admin selon policy) conjoint. | §0, §3, §10.1, §10.3, §10.4, §12 L0/L2 | Owner doit décider quels éléments Sentinel Monitor Windows sont supportés vs `LIMITED/UNAVAILABLE`; aucun portage global implicite. |
| **B-02** Nmap vs raw Scapy | **Corrigé** | Distingue le Python/Scapy du binaire Nmap ; D1 Nmap ne rend pas Scapy privilégié ; détaille reprise ARP, mac-change, erreurs et absence de preuve ; interdit setcap Python partagé ; granularité import/permission/interface. | §3.2, §10.3–10.4, §12 T21 | Disponibilité réelle Npcap/interface reste `[LAB]`, doctor n'envoie pas de paquet. |
| **B-03** D1/D2/arrêt et allowlist | **D2 exclu du V1 recommandé ; D1 diagnostic seulement** | Retire l'affirmation fausse sur `exec`/groupe ; aucun signal user→root garanti. Liste les flags utilisés (`-T2/3/4`, `--version-intensity`, `--osscan-guess`) et exclusions de fichiers/scripts/options; précise que l'allowlist n'est pas preuve de sûreté. | §0, §3.1–3.4, §12 L7 | Support D1 actif requiert décision Owner + essai labo `NoNewPrivs/CapBnd/nosuid`. D2 futur requiert proposition distincte. |
| **B-04** compare/enrich/persistance/baseline | **Corrigé dans le modèle proposé, persistance OWNER** | Relation porte compatibilité, scope, technique, complétude et dominance séparément ; contexte hôte y compris ports vides ; vraie table baseline et tous les chemins DELETE+INSERT recensés ; pas d'ON CONFLICT fictif ; nouvelles tables append-only proposées. | §4, §5.1–5.2, §7, §11 | Choix table séparée vs autre persistance requis avant L4 ; les règles finales d'enrichissement exigent revue du ticket. |
| **B-05** doctor / outils/retours/options | **Corrigé dans les exigences V2.1** | Doctor inclut Nmap, enum4linux-ng `-A/-oJ`, options slashées, returncode 0 et stdout version, stderr diagnostics, caps Linux complètes, Scapy/modules, read-only sans mkdir/probe par défaut. | §10 | Absence enum4linux-ng bloquante globale vs SMB seulement : arbitrage Owner; contrat tests existants doit être révisé si changé. |
| **M-01** chemins/ownership/root | **Corrigé dans le plan ; politique root OWNER** | Lot L0 nomme `_real_user_home`, `user_paths.py`, dependencies, whitelist dynamique, reports, cleanup, sessions, Sentinel, lifecycle, WAL/SHM et ownership ; valide SUDO vars seulement sous euid root ; diagnostique sans auto-chown. | §9, §12 L0 | Choix refus/avertissement/autorisation non-creds requis avant opérations persistantes. DEC-05 creds reste absolu. |
| **M-02** UDP COMPLETE | **Corrigé avec limites explicites** | Pas de COMPLETE avant gate de SCAN-01 ; correction hostname (résolution/IP XML) et extraports conforme DTD : compte exact, `extrareasons`/`ports` facultatifs, aucun OPEN déduit d'agrégat. | §6.3, §13 T09 | Jusqu'au gate SCAN-01, UDP reste UNKNOWN/INCOMPLETE ; ne pas bloquer le chantier TCP. |
| **M-03** techniques, timeout, empty, OS | **Corrigé dans le contrat** | Enums cohérents avec UNKNOWN ; RawNmapResult proposé ; rc, timeout, cancellation, XML incomplete séparés ; `-sn` 0 host complete distinct ; OS rc≠0/timeout vs rc0 sans match ; `arp-response` preuve positive seulement. | §6 | Adaptation interne nécessaire, sans changer le contrat public `List[Finding]` par accident. |
| **M-04** NETID | **Conservé, conforme aux règles approuvées** | Identité résolue avant lock/base/session/baseline ; pas de réutilisation CIDR+IP seul ; aucun choix arbitraire ; aucune création sur UNKNOWN/AMBIGUOUS ; hash indépendant privilège. | §0, §1 O-09/O-10/O-13, §5.1, §16 | Logique de résolution appartient à SENTINEL-NETID-01 ; TOOL-01 n'en invente pas. |
| **M-05** environnement enfant/LD_LIBRARY_PATH | **Corrigé dans les exigences** | Env multi-plateforme ; Linux filtre LD/Python/SUDO vars, conserve chemins sûrs/customisés, TMPDIR et HOME résolu ; Windows préserve variables système ; s'applique à Nmap, doctor, enum4linux-ng et outils passifs. | §10.1, §12 L1/L2 | Les règles finales d'environnement et chemin Nmap installé doivent être validées par tests plateforme. |
| **Mod-01** taille port ranges | **Corrigé** | Canonicalisation par plages triées/fusionnées; inclusion sans expansion; scopes Sentinel ≈38 o et full range 7 o; observations d'états clairsemées, contexte hôte partagé. | §5.2–5.3, §8.5 | Les mesures de taille sont estimatives et n'incluent pas JSON périphérique. |
| **Mod-02** session_id / network_id | **Corrigé** | `AuditSessionContext` et `SentinelCycleContext` distincts; `run_session_id` optionnel; `cycle_id` Sentinel; identity_status nul pour scanner; espaces DB séparés. | §0, §5.1, §11.1–11.2 | Alignement précis avec interface NETID-01 requis au moment du ticket, sans dépendance technique TOOL-01. |
| **Mod-03** privilèges ambiants/modules | **Corrigé dans les exigences** | CapEff/Prm/Bnd/Inh/Amb, NoNewPrivs, ping_group_range indicatif, Scapy distinct, Nmap, enum4linux, default_creds, DNS, passive recon par fonction. | §3.2, §10.3–10.4 | Capacités enfant/Npcap exactes non prouvées par doctor ; statuts UNKNOWN et `[LAB]`. |
| **Min-01** modes DB, ARP fallback, confidentialité | **Corrigé** | Documente `sentinel-run` DB `0600` séparément des DB SQLite ordinaires ; fallback ARP exact; rapports reçoivent une projection allowlist, UID/caps/paths/env/evidence exclus, T20 JSON inchangé. | §2, §9.2, §14 | Permissions effectives dépendent OS, umask et WAL ; doctor inspecte ce qui existe sans écriture. |

## 2. Matrice des neuf critiques ChatGPT

| ID | Critique | Verdict V2.1 | Correction | Section(s) |
|---|---|---|---|---|
| **C1** | Séparer comparabilité et enrichissement | **Corrigé et précisé** | `compare` produit une relation multidimensionnelle ; `enrich` consomme la relation, sans la recalculer. | §4.1–4.2, §7 |
| **C2** | Pas de rang global inter-protocoles | **Corrigé/conservé** | Aucun rang TCP↔UDP/OS/discovery ; dominance par sujet, protocole et technique. | §4, §7.3 |
| **C3** | Provenance par observation | **Corrigé** | ObservationOrigin est liée au port/état; contexte hôte requis même quand ports ouverts vides. | §5.2, §11.2 |
| **C4** | UPSERT/NULL/clé réelle | **Corrigé** | Pas d'ON CONFLICT sur baseline; append tables avec PK/UNIQUE propres; `scan_outcomes` inchangé; `COALESCE` seulement si l'option colonne était décidée. | §11 |
| **C5** | Scopes scan et VERIFY | **Corrigé** | Inclusion sur le port concerné, pas égalité des listes globales; FULL→SINGLE_PORT couvert; VERIFY porte sur Finding de session, pas baseline Sentinel. | §4.3–4.4 |
| **C6** | Privilèges enfant | **Corrigé** | Parent snapshot est indicatif ; technique effective post-run via XML/rc, sinon UNKNOWN. | §3.1, §6.1–6.2, §10.3 |
| **C7** | Root direct et DEC-05 | **Corrigé** | DEC-05 interdit creds sous euid 0 sans exception ; politique autres opérations séparée, non décidée. `SUDO_USER=root` traité comme root direct. | §1 O-12, §9.1/9.3, §15 D |
| **C8** | `os.access()` indicatif | **Corrigé** | `os.access` ne prouve pas écriture ; doctor n'écrit pas par défaut ; `stat` prudent. | §10.5 |
| **C9** | Migration/contrat tests | **Corrigé** | Table scan_outcomes/API restent exactement quatre colonnes; tables append-only additive; tests contractuels inchangés. | §11.1–11.5, §13 T12–T15 |

## 3. Vérification de couverture des demandes ciblées

| Demande | Présence |
|---|---|
| C1 VERIFY par port, 5 cas concrets et traitement FULL→SINGLE_PORT | §4.3–4.4 |
| C2 D2 arrêté root non garanti; wrapper hors V1; flags réels et interdictions | §3.3–3.4 |
| C3 compare→enrich info, NULL non effaçant, vraie baseline sans UNIQUE, vrais writers, ports=[], scope, relearn, test contractuel | §4, §5, §7, §8, §11 |
| C4 tous chemins, modes permissions/ownership, SUDO vars, DEC-05, options root | §9, §12 L0, §15 |
| C5 PATH Windows/personnalisé, version rc/stdout, help grouped, NoNewPrivs/Bnd/Amb, doctor read-only et modules | §10 |
| C6 plage compacte et tailles Sentinel/full range | §5.3 |
| C7 contextes Audit/Sentinel, session/network distincts, deux DB | §5.1, §11 |
| C8 capabilities ambient/bounding, ping_group, Scapy, SMB/default_creds/DNS/passive | §3.2, §10.3–10.4 |
| C9 mode `0600` ciblé, fallback arp exact, confidentialité report | §2, §9.2, §14 |

## 4. Éléments bloquants fermés pour la revue suivante

La revue V2.1 doit se limiter à ces critères, pas à un nouvel audit général :

1. **VERIFY** : port ciblé initial FULL→VERIFY single port n'est pas systématiquement `NOT_COMPARABLE`; relation et dominance distinctes.
2. **D2** : explicitement non supporté V1 ; aucune affirmation que groupe/exec permet signal à enfant root.
3. **SQLite** : aucun conflit inexistant; pas de changement contractuel scan_outcomes; vrais writers de baseline listés; `ports=[]` et scopes persistés dans le modèle proposé.
4. **Root/DEC-05** : creds exclus sans exception; policy root non-creds clairement OWNER; L0 couvre tous chemins réels.
5. **Doctor/env** : Windows/custom PATH, rc/stdout stderr, help slash groups, capability limits, aucun mkdir/probe par défaut.
6. **Scopes** : plages compactes, session/network distincts, reports allowlist.

Ces critères documentaires sont présents dans V2.1 ; ils ne remplacent pas les décisions Owner ni les critères fonctionnels des futurs tickets.
