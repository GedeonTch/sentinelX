# TOOL-01 — Changelog V2 → V2.1

**Date :** 2026-11-27
**V2 :** `agent-exchange/tool-01/TOOL-01-ARCHITECTURE-PROPOSAL-V2.md` — conservée intacte.
**Contre-audit intégré :** `TOOL-01-ANTIGRAVITY-REVIEW-V2.md` — conservé intact.
**V2.1 :** `agent-exchange/tool-01/TOOL-01-ARCHITECTURE-PROPOSAL-V2.1.md`
**Nature :** révision documentaire ciblée, aucune implémentation.

## Modifications ciblées

| Sujet | V2 | V2.1 | Sections V2.1 |
|---|---|---|---|
| VERIFY / scope | Égalité des `scope_signature`, ce qui rendait FULL→SINGLE_PORT incomparable | Relation par sujet/port : inclusion du port, couverture, compatibilité de technique, dominance ; VERIFY ne porte que sur le Finding de session | §4 |
| Comparabilité et enrichissement | Statut `NOT_COMPARABLE` ambigu pour upgrade et downgrade | Relation structurée en dimensions indépendantes ; `compare()` fournit à `enrich()` compatibilité, scope, technique, complétude, dominance | §4, §7 |
| D2 | `exec`/groupe supposé permettre à un parent user d'arrêter Nmap root | D2 explicitement exclu du V1 recommandé ; `exec`, groupe ou sudo ne prouvent pas l'arrêt root | §0, §3.3, §3.4 |
| Allowlist D2 future | Options réellement utilisées omises | Énumération des flags actuels à considérer, des chemins/sorties/scripts/interpréteurs interdits ; liste explicitement non preuve de sécurité | §3.3 |
| Persistance session | `context_json` dans `scan_outcomes` casserait le test contractuel ; `NULL` pouvait écraser | Table de contexte séparée recommandée ; contrat 4 colonnes intact ; append-only par context_id | §11.1 |
| Baseline | Faux `ON CONFLICT` sur clé naturelle inexistante ; chemins DELETE+INSERT ignorés | Pas de `ON CONFLICT` sur baseline ; description des quatre chemins réels ; fusion avant projection et contexte/observations append-only transactionnels | §2, §11.2–11.4 |
| Provenance zéro-port | Map indexée uniquement par ports ouverts = vide sans provenance | Contexte hôte obligatoire, counts/scope persistés même si `ports=[]`; ports individuels séparés | §5.2, §11.2, §11.4 |
| Scope / volume | Entiers portés dans tuples et JSON | Plages triées, dédupliquées, fusionnées ; normalisation et inclusion sans expansion ; taille estimative Sentinel 38 octets, full-range 7 octets | §5.3 |
| Session / réseau | `session_id` obligatoire, `network_id` absent du contexte | Types séparés AuditSessionContext / SentinelCycleContext ; identifiants pertinents optionnels/required explicitement ; deux espaces DB préservés | §5.1, §11 |
| Root / DEC-05 | `creds` incluses dans le périmètre d'un `--allow-root` proposé | DEC-05 explicitement immuable : `creds check/list/show` refusées sans exception ; politique root des autres opérations demeure OWNER | §1 O-12, §9.3 |
| Chemins (M-01) | Pas de lot réel d'unification | Lot L0 liste les vrais chemins/fonctions, SUDO_USER/SUDO_UID validés, fichiers/sidecars préexistants et absence d'auto-chown | §9, §12 L0 |
| Doctor/version | Parse naïf help/version, `mkdir` oublié | rc 0 + stdout pour version ; stderr diagnostic seul ; options groupées slashées ; aucune écriture/mkdir par défaut ; `os.access` indicatif | §10 |
| Capacités | `CapEff`/file caps seules | `Uid`, CapEff/Prm/Bnd/Inh/Amb, NoNewPrivs, nosuid si prouvable, ping_group_range indicatif ; aucune capability disque n'est présentée effective sans preuve | §3, §10.3 |
| Windows | PATH POSIX codé en dur, disponibilité Npcap/Admin vague | PATH et vars système Windows préservés ; résolution exécutable ; Npcap + accès au driver ; pas de promesse de Monitor passif non porté | §3, §10.1 |
| Scapy / autres modules | Nmap, Scapy, SMB incomplets | Scapy, `smb_enum`, `default_creds`, `dns_enum`, `passive_recon` diagnostiqués séparément | §3.2, §10.4 |
| Confidentialité | `evidence` de privilège pourrait fuiter dans rapports | allowlist de projection publique ; UID/cap sets/digest, chemins, environnement et preuves locales exclus ; T20 JSON inchangé | §14 |
| Découverte et UDP | enums incohérents, hôtes vides/timeout confondus | enums cohérents, RawNmapResult proposé ; 0 hôte, rc, timeout, cancel, XML partial, OS sans match distingués ; gate UDP hostname/extraports conforme DTD | §6 |
| `--relearn` | affirmation générale de non-suppression non reliée au chemin réel | fusion/protection avant le DELETE+INSERT ; couverture réduite ne purge pas les hôtes absents de découverte | §11.3, §12 L5 |

## Défauts démontrés vs choix restant

- **Défauts corrigés dans la proposition :** VERIFY globalement bloqué, signal root supposé fonctionnel, SQL baseline invalide, écrasement de contexte par NULL, perte de contexte `ports=[]`, rupture possible de `tests/test_scan_outcomes.py`, champs session/network confondus, PATH Windows invalide, doctor faussement vert à partir de stderr, `mkdir()` caché, coûts de ports volumineux, affirmation de mode DB imprécise, fallback ARP décrit trop largement, fuite potentielle de métadonnées.
- **Aucune décision produit ajoutée :** persistance et schéma, politique root pour non-creds, sonde doctor, blocage enum4linux global/SMB, sévérité de VERIFY CONNECT→SYN, et support Monitor Windows restent à la décision propriétaire.
- **D2 :** exclu du V1 recommandé ; il ne devient pas supporté par la seule présence d'une allowlist.

## V1 et V2 préservées

Les fichiers V1, V2, leurs changelogs/matrices, audits initiaux et rapport Antigravity ne sont pas réécrits. V2.1 conserve les corrections V2 valides : Windows dans la V1, Nmap/Scapy distincts, aucun privilège dans network_id, UNKNOWN ≠ CHANGED, identité résolue avant écriture, `compare` séparé de `enrich`, provenance par observation, enum4linux-ng dans doctor, environnement contrôlé, gate UDP dépendant de SCAN-01, distinction `session_id`/`network_id`.
