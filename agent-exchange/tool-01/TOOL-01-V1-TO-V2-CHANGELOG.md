# TOOL-01 — Changelog V1 → V2

**Date :** 2026-11-27
**V1 :** `agent-exchange/tool-01/TOOL-01-ARCHITECTURE-PROPOSAL.md` — SHA `0b0ad993bc10cf00f6f4e977867167e0efc845b0b4a1f93c89e09db52e779929` (**intacte**)
**V2 :** `agent-exchange/tool-01/TOOL-01-ARCHITECTURE-PROPOSAL-V2.md`
**Nature :** révision documentaire. Aucun code, schéma, config système, commit.

## Synthèse

| Axe | Changement majeur |
|---|---|
| Windows | **Rétabli dans le périmètre V1** (la V1 l'excluait à tort) ; couche plateforme et statuts `UNDETERMINED`/`LIMITED`. |
| Privilèges | **Deux moteurs distincts** (Nmap et Scapy), profils D1/D2 détaillés, `sudo -n`, `exec`, groupe de processus, environnement contrôlé. |
| Contexte | `ScanContext` v2 : `scope`, `platform`, `PrivilegeProfile` à deux moteurs, `Completeness` avec `TIMEOUT`, provenance **par port**. |
| Comparabilité | `compare()` et `enrich()` **séparés** ; rangs **par protocole** ; règles de scope (FULL/TARGETED/SINGLE_PORT) ; VERIFY borné. |
| Baseline | Fusion monotone par port, `origin_json`, **UPSERT explicite** (plus de `INSERT OR REPLACE` déstructurant). |
| UDP | **Aucun `COMPLETE` sans gate de complétude** ; sinon `INCOMPLETE`. |
| Doctor | Périmètre conservé (dont `enum4linux-ng`), options réelles vérifiées, **lecture seule** (fin de la sonde implicite), `os.access` indicatif. |
| Identité | Alignement strict SENTINEL-NETID-01 : `IdentityResolution` avant toute écriture, UNKNOWN ≠ CHANGED, pas de réutilisation sur CIDR+IP seul. |
| Environnement | Correction de l'analyse `LD_LIBRARY_PATH` ; allowlist d'environnement de sous-processus. |
| Root direct | Politique proposée (refus par défaut + option explicite) — arbitrage propriétaire. |

## Détail par section

| Section V1 | Section V2 | Changement | Justification |
|---|---|---|---|
| §1 Décisions | §1 | Ajout D13 (Windows conservé) et D14 (règles NETID). | B-01, M-04 |
| §2 Constats | §2 | Ajout F13 (Scapy), F14 (UPSERT), F15 (gardes Windows), F16 (enum4linux-ng) ; ajout C-01…C-12. | B-02, B-04, B-05, M-02, M-05 |
| §3 Comparatif | §3 | Colonne Windows ; B explicitement non retenue ; D1/D2 séparés. | B-01, B-03 |
| §4 Architecture | §4 | Ajout couche plateforme, `PrivilegeProfile` deux moteurs, `ScanRunner`, suppression de l'exclusion Windows. | B-01, B-02, B-03 |
| §5 Privilèges | §5 | Détection par plateforme, D2 détaillé (`exec`, `sudo -n`, groupe), env contrôlé, détection enfant, politique root, interface NETID. | B-02, B-03, M-01, M-04, M-05 |
| §6 Contexte | §6 | `scope`, `platform`, `PrivilegeProfile`, `Completeness.TIMEOUT`, provenance par port, dérivation honnête, gate UDP. | B-04, M-02, M-03 |
| §7 Comparabilité | §7 | `compare`/`enrich` séparés, rangs par protocole, scopes, VERIFY, 7 cas enrichis. | Critique ChatGPT |
| §8 Baseline | §8 | Rangs par protocole, origine par port, **UPSERT explicite**, `relearn`. | F14, critique ChatGPT |
| §9 Doctor | §9 | `enum4linux-ng` conservé (`-A/-oJ`), lecture seule, `os.access` indicatif, Windows. | B-05, C-02, critique ChatGPT |
| §10 SQLite | §10 | Colonnes additives, UPSERT, tests contractuels, alternative écartée. | Critique ChatGPT |
| §11 Lots | §11 | Ajout **L0 plateforme/env** et **L8 NETID (hors périmètre)** ; réordonnancement. | B-01, M-05 |
| §12 Tests | §12 | Ajout cas Windows, UDP incomplet, UPSERT, scopes, root, `os.access`. | B/M/ChatGPT |
| §13 Risques | §13 | Ajout limite de source (Antigravity/ChatGPT), gate UDP, root policy. | Mission |
| §14 Arbitrages | §14 | Liste enrichie (10 points). | Mission |

## Corrections de fond (V1 → V2)

1. **Windows** : la V1 écrivait « Windows hors V1 » / « non supporté ». La V2 **rétablit Windows** (décision D13) : détection Npcap/Admin, statuts `UNDETERMINED`/`LIMITED`, aucun crash.
2. **Scapy** : la V1 traitait « les privilèges Nmap » globalement. La V2 distingue **Nmap** et **Scapy** (`sentinel/arp_probe.py`), avec deux statuts.
3. **`LD_LIBRARY_PATH`** : la V1 en faisait une cause. La V2 corrige : c'est un **symptôme** d'une résolution de bibliothèque héritée ; remède = environnement contrôlé + diagnostic.
4. **`doctor`** : la V1 supposait la lecture seule ; le code écrit une sonde. La V2 impose la lecture seule par défaut et `os.access` **indicatif**.
5. **UDP** : la V1 laissait entendre qu'un XML valide pouvait être `COMPLETE`. La V2 exige un **gate** complet ; sinon `INCOMPLETE`.
6. **UPSERT** : la V1 ne traitait pas `INSERT OR REPLACE`. La V2 impose `ON CONFLICT … DO UPDATE` (sinon `services`/`context_json` réinitialisés).
7. **Rang global** : la V1 suggérait un rang unique. La V2 le **rejette** : rangs par protocole.
8. **Provenance** : la V1 la portait au scan. La V2 la porte **par port**.
9. **Comparabilité/enrichissement** : la V1 les mélangeait dans `merge`. La V2 les **sépare**.
10. **Identité** : la V1 restait générique. La V2 s'aligne **strictement** sur les règles approuvées de SENTINEL-NETID-01 et interdit la réutilisation sur CIDR+IP seul.
11. **Root direct** : absent de la V1. La V2 propose une politique explicite.
12. **`enum4linux-ng`** : absent du diagnostic V1. La V2 le conserve et vérifie `-A`/`-oJ`.

## Éléments V1 conservés sans changement

- Rejet de l'option A (application entière root).
- Non-retenue de B par défaut (incompatibilité démontrée avec `process_control`).
- C comme mécanisme D1.
- D comme orientation recommandée.
- Aucun changement du contrat `Finding`, aucune migration, aucun daemon.
- Aucun privilège dans `network_id`.
